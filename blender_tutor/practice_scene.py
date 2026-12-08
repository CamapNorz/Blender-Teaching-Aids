"""Create a new independent scene on request, never copy or save the project."""

import bmesh
import bpy
from bpy.props import BoolProperty,PointerProperty,StringProperty
from bpy.types import Operator, Scene
from . import localization

from . import hint_locator, lesson_search

PRACTICE_NAME="建模教練｜練習"
MISSING_ORIGIN="找不到原場景。請用 Blender 頂列的 Scene（場景）下拉選單選其他場景；目前練習會保留。"
MODE_NOTICE="可先完成編輯，再切回物件模式（Object Mode）切換場景。外掛不會替你退出編輯。"
LAYER_NOTICE="已回原場景；先前的視圖層找不到或無法切回，請用頂列的 View Layer（視圖層）選單。"
AMBIGUOUS="這個原場景對應到多個練習場景。請用 Blender 頂列的 Scene（場景）下拉選單選擇，不會再建立副本。"


def related_practices(source):
    return tuple(s for s in bpy.data.scenes if s!=source
                 and s.bt_is_practice_scene and s.bt_practice_source==source)


def has_origin(scene):
    origin=scene.bt_practice_source
    return bool(origin and origin!=scene and not origin.bt_is_practice_scene
                and bpy.data.scenes.get(origin.name)==origin)


def _check_window(context):
    win=context.window
    if win is None or win.scene is None or win.scene!=context.scene:
        return None,"請從你要切換的 Blender 視窗操作。"
    if context.mode!="OBJECT":
        return None,"請先完成編輯並回物件模式（Object Mode），再切換場景。"
    return win,""


def _finish_switch(context):
    # Transient controls belong to the viewport/file session, not to a new scene.
    hint_locator.stop(context)
    lesson_search.clear(context)


def _new_cube(scene):
    """Create data and link it only to the new scene; no selection ops."""
    mesh=bpy.data.meshes.new("建模教練｜立方體網格")
    cube=None
    try:
        bm=bmesh.new()
        try:
            bmesh.ops.create_cube(bm,size=2)
            bm.to_mesh(mesh)
        finally:
            bm.free()
        mesh.update()
        cube=bpy.data.objects.new("練習立方體",mesh)
        scene.collection.objects.link(cube)
        return cube,mesh
    except Exception:
        # These are only fresh datablocks from this function, not user objects.
        if cube is not None:
            bpy.data.objects.remove(cube,do_unlink=True)
        bpy.data.meshes.remove(mesh,do_unlink=True)
        raise


class BT_OT_open_practice_scene(Operator):
    bl_idname="bt.open_practice_scene"
    bl_label="開啟獨立練習場景"
    bl_description="切到從本場景另建的練習場景；初次只新增立方體，不會改原場景或儲存檔案"

    def invoke(self,context,event):
        win,error=_check_window(context)
        if win is None:
            self.report({"WARNING"},localization.tr(error,context))
            return {"CANCELLED"}
        source=win.scene
        if source.bt_is_practice_scene or related_practices(source):
            return self.execute(context)
        return context.window_manager.invoke_confirm(
            self,event,title=localization.tr("建立獨立練習場景？",context),
            message=localization.tr("在同一 .blend 另建立方體。兩個場景的課程進度各自保留；XP 仍共用。原場景不改動，外掛不會自動存檔。",context),
            confirm_text=localization.tr("建立練習場景",context),icon="QUESTION",
        )

    def execute(self,context):
        win,error=_check_window(context)
        if win is None:
            self.report({"WARNING"},localization.tr(error,context))
            return {"CANCELLED"}
        source=win.scene
        if source.bt_is_practice_scene:
            self.report({"INFO"},localization.tr("你已經在練習場景，可以在教練側欄返回原場景。",context))
            return {"FINISHED"}
        source_layer=win.view_layer.name
        previous=related_practices(source)
        if len(previous)>1:
            self.report({"WARNING"},localization.tr(AMBIGUOUS,context))
            return {"CANCELLED"}
        if previous:
            try:
                win.scene=previous[0]
            except (RuntimeError,TypeError):
                self.report({"WARNING"},localization.tr("暫時無法切換。請用 Blender 頂列的 Scene（場景）選單。",context))
                return {"CANCELLED"}
            previous[0].bt_practice_source_layer=source_layer
            _finish_switch(context)
            return {"FINISHED"}

        fresh=None
        cube=None
        mesh=None
        try:
            fresh=bpy.data.scenes.new(PRACTICE_NAME)
            fresh.bt_is_practice_scene=True
            fresh.bt_practice_source=source
            fresh.bt_practice_source_layer=source_layer
            cube,mesh=_new_cube(fresh)
            win.scene=fresh
            layer=win.view_layer
            cube.select_set(True,view_layer=layer)
            layer.objects.active=cube
        except Exception as error:
            # Roll back only our uncommitted new data. If a host error prevents
            # switching back, keep the new scene usable rather than removing it.
            if fresh and win.scene==fresh:
                try:
                    win.scene=source
                    former=source.view_layers.get(source_layer)
                    if former is not None:
                        win.view_layer=former
                except (RuntimeError,TypeError):
                    self.report({"WARNING"},localization.tr("已建練習場景，但切換未完成。請用頂列 Scene 選單返回。",context))
                    return {"CANCELLED"}
            if cube:
                bpy.data.objects.remove(cube,do_unlink=True)
            if mesh:
                bpy.data.meshes.remove(mesh,do_unlink=True)
            if fresh:
                bpy.data.scenes.remove(fresh,do_unlink=True)
            print(f"[Blender 建模教練] 練習場景建立失敗：{error!r}")
            self.report({"WARNING"},localization.tr("無法建立練習場景；原場景保留。",context))
            return {"CANCELLED"}
        _finish_switch(context)
        self.report({"INFO"},localization.tr("練習場景已開啟。課程進度分開，原場景保留；沒有自動存檔。",context))
        return {"FINISHED"}


class BT_OT_return_from_practice(Operator):
    bl_idname="bt.return_from_practice"
    bl_label="返回原場景"
    bl_description="返回原場景；練習場景與所有模型仍保留，不會自動存檔"

    def execute(self,context):
        win,error=_check_window(context)
        if win is None:
            self.report({"WARNING"},localization.tr(error,context))
            return {"CANCELLED"}
        current=win.scene
        if not current.bt_is_practice_scene or not has_origin(current):
            self.report({"WARNING"},localization.tr(MISSING_ORIGIN,context))
            return {"CANCELLED"}
        origin=current.bt_practice_source
        layer_name=current.bt_practice_source_layer
        try:
            win.scene=origin
        except (TypeError,RuntimeError):
            self.report({"WARNING"},localization.tr(MISSING_ORIGIN,context))
            return {"CANCELLED"}
        _finish_switch(context)
        if layer_name:
            former=origin.view_layers.get(layer_name)
            if former is None:
                self.report({"WARNING"},LAYER_NOTICE)
            else:
                try:
                    win.view_layer=former
                except (TypeError,RuntimeError):
                    self.report({"WARNING"},LAYER_NOTICE)
        return {"FINISHED"}


CLASSES=(BT_OT_open_practice_scene,BT_OT_return_from_practice)


def register():
    Scene.bt_is_practice_scene=BoolProperty(default=False,description="由建模教練建立的獨立練習場景")
    Scene.bt_practice_source=PointerProperty(type=Scene,description="練習場景的來源場景")
    Scene.bt_practice_source_layer=StringProperty(default="",description="練習前原場景的視圖層名稱")
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    del Scene.bt_practice_source_layer
    del Scene.bt_practice_source
    del Scene.bt_is_practice_scene
