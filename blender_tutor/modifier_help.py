"""Support native modifier discovery without adding or applying any modifiers."""

from dataclasses import dataclass

import bpy
from bpy.types import Operator
from . import localization


@dataclass(frozen=True)
class Route:
    type: str
    family: str
    family_zh: str
    label: str
    label_zh: str
    note: str = ""

    @property
    def path(self):
        return f"新增修改器 → {self.family_zh}（{self.family}）→ {self.label_zh}（{self.label}）。"


MIRROR=Route("MIRROR","Generate","生成","Mirror","鏡像",
             "F3 英文搜 Mirror、繁中搜「鏡像」。認「新增修改器 → 生成」，不要選 X 全域等變換項目。")
BEVEL=Route("BEVEL","Generate","生成","Bevel","倒角",
            "要加修改器，不是在編輯模式用 Ctrl + B 改網格。")
SUBSURF=Route("SUBSURF","Generate","生成","Subdivision Surface","細分表面")
BOOLEAN=Route("BOOLEAN","Generate","生成","Boolean","布林")
ARRAY=Route("ARRAY","Generate","生成","Array (Legacy)","陣列 (舊版)",
            "本課用傳統陣列，選有「舊版／Legacy」的項目，不選同名的幾何節點資產。")
CURVE=Route("CURVE","Deform","變形","Curve","曲線")
SHRINKWRAP=Route("SHRINKWRAP","Deform","變形","Shrinkwrap","緊縮包覆")
LATTICE=Route("LATTICE","Deform","變形","Lattice","晶格","修改器加在板件；解析度在晶格物件的資料屬性。")
SCREW=Route("SCREW","Generate","生成","Screw","螺旋","Angle 360°、Screw 升距 0。這是修改器，不是編輯模式的 Spin。")

SOLIDIFY=Route("SOLIDIFY","Generate","生成","Solidify","實體化",
               "在修改器內調 Thickness 和 Rim；不是在編輯模式直接實體化面。")

STEP_ROUTES={
    "solidify_shape":SOLIDIFY, "solidify_mismatch":SOLIDIFY, "solidify_sync":SOLIDIFY,
    "mirror_live":MIRROR, "bevel":BEVEL, "block_bevel":BEVEL,
    "subdiv_round":SUBSURF, "organic_smooth":SUBSURF,
    "panel_difference":BOOLEAN,
    "repeat_array":ARRAY, "repeat_deform":CURVE,
    "retopo_project":SHRINKWRAP, "surface_fit_patch":SHRINKWRAP,
    "lattice_arch":LATTICE,
    "lathe_shell":SCREW,
}


def target_properties(context):
    area=getattr(context,"area",None)
    screen=getattr(context,"screen",None)
    if not area or area.type!="VIEW_3D" or screen is None:
        return None, "請從目標 3D 視窗操作。"
    obj=getattr(context,"active_object",None)
    if obj is None or obj.type!="MESH" or context.mode!="OBJECT":
        return None, "先在 Object Mode（繁中：物體模式）選取練習網格。"
    panels=[a for a in screen.areas if a.type=="PROPERTIES"]
    if len(panels)!=1:
        return None, "這個工作區沒有唯一的 Properties 編輯器，請手動找扳手或用 Object → Modifiers。"
    prop=panels[0]
    if prop.spaces.active.use_pin_id:
        return None, "屬性編輯器已釘選，教練不會解除釘選。可手動點選，或用 Object → Modifiers。"
    return prop, ""


class BT_OT_show_modifier_tab(Operator):
    bl_idname = "bt.show_modifier_tab"
    bl_label = "切到右側修改器頁"
    bl_description = "只切換同一工作區未釘選的 Properties 分頁，不會新增修改器或改模型"

    def execute(self,context):
        panel, error=target_properties(context)
        if panel is None:
            self.report({"WARNING"},localization.tr(error,context))
            return {"CANCELLED"}
        try:
            panel.spaces.active.context="MODIFIER"
        except (TypeError, RuntimeError):
            self.report({"WARNING"},localization.tr("目前無法顯示扳手頁。請用 Object → Modifiers → Add Modifier。",context))
            return {"CANCELLED"}
        panel.tag_redraw()
        context.area.tag_redraw()
        return {"FINISHED"}


def register():
    bpy.utils.register_class(BT_OT_show_modifier_tab)


def unregister():
    bpy.utils.unregister_class(BT_OT_show_modifier_tab)
