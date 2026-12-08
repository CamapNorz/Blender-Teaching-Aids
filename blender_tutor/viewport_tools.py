"""Opt-in access to selected native viewport display options only."""

import bpy
from bpy.props import EnumProperty
from bpy.types import Operator
from . import localization

# (button text, status label, required context mode, enabled overlay fields)
OPTIONS = {
    "GENERAL": ("開啟 Blender 疊層", "Blender 疊層已開", None, ()),
    "EDIT_FACES": ("顯示網格面與中心點", "面與中心點選項已開", "EDIT_MESH",
                   ("show_faces", "show_face_center")),
    "FACE_ORIENTATION": ("開啟面向色彩", "面向色彩已開", None, ("show_face_orientation",)),
    "STATISTICS": ("顯示統計數字", "統計已開", None, ("show_stats",)),
    "SCULPT_MASK": ("顯示雕刻遮罩", "遮罩顯示已開", "SCULPT", ("show_sculpt_mask",)),
    "CURSOR": ("顯示 3D 游標", "3D 游標顯示已開", None, ("show_cursor",)),
}
_MENU_ITEMS = tuple((key,title,"只修改目前 3D 視窗的顯示") for key,(title,*_) in OPTIONS.items())
_MODE_NAMES = {"EDIT_MESH":"網格編輯模式（Edit Mode）", "SCULPT":"雕刻模式（Sculpt Mode）"}


def _overlay(context):
    area=getattr(context,"area",None)
    if area is None or area.type!="VIEW_3D":
        return None
    # Do not search the workspace or touch other split views.
    space=area.spaces.active
    return space.overlay if space.type=="VIEW_3D" else None


def _requested(context, key):
    if key not in OPTIONS:
        return None, None, "找不到這項視窗顯示。"
    _,_,mode,fields=OPTIONS[key]
    if mode and getattr(context,"mode",None)!=mode:
        return None,None,"請先切到" + _MODE_NAMES[mode] + "。"
    settings=_overlay(context)
    if settings is None:
        return None,None,"請從目標 3D 視窗的 N 側欄操作。"
    desired={"show_overlays":True, **dict.fromkeys(fields,True)}
    if key=="SCULPT_MASK":
        # Respect the current nonzero custom opacity; solve only fully hidden masks.
        field="sculpt_mode_mask_opacity"
        if not hasattr(settings,field):
            return None,None,"這個 Blender 版本沒有對應的遮罩不透明度控制。"
        if getattr(settings,field)<.01:
            desired[field]=.75
    if any(not hasattr(settings,field) or settings.is_property_readonly(field)
           for field in desired):
        return None,None,"無法寫入目前視窗顯示，請用原生 Overlays 選單。"
    return settings, desired, ""


def option_state(context,key):
    settings, desired, error = _requested(context,key)
    if error:
        return False, False, error
    return True, all(getattr(settings,f)==v for f,v in desired.items()), ""


class BT_OT_enable_viewport_display(Operator):
    bl_idname = "bt.enable_viewport_display"
    bl_label = "開啟目前視窗的 Blender 顯示"
    bl_description = "明確開啟這個視窗的顯示，不改模型、課程進度或其他視窗"

    option: EnumProperty(items=_MENU_ITEMS, default="GENERAL")

    @classmethod
    def poll(cls, context):
        return _overlay(context) is not None

    def execute(self,context):
        settings, desired, error = _requested(context, self.option)
        if error:
            self.report({"WARNING"},localization.tr(error,context))
            return {"CANCELLED"}
        for name,value in desired.items():
            setattr(settings,name,value)
        context.area.tag_redraw()
        return {"FINISHED"}


def register():
    bpy.utils.register_class(BT_OT_enable_viewport_display)


def unregister():
    bpy.utils.unregister_class(BT_OT_enable_viewport_display)
