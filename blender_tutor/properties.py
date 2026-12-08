"""Persistent per-course state stored inside the .blend scene."""

import bpy
from bpy.props import BoolProperty, BoolVectorProperty, EnumProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import PropertyGroup

from .catalog import TRACK_ITEMS

LESSON_STATES = {"table_basics": "bt_lesson", "mesh_basics": "bt_mesh_basics", "crate": "bt_crate", "mesh_repair": "bt_mesh_repair", "mirror": "bt_mirror", "bevel_block": "bt_bevel_block", "subdivision": "bt_subdivision", "cable_panel": "bt_cable_panel", "bake_panel": "bt_bake_panel", "unwrap_carton": "bt_unwrap_carton", "pack_checker": "bt_pack_checker", "curve_cable": "bt_curve_cable", "curve_repeat": "bt_curve_repeat", "organic_seed": "bt_organic_seed", "retopo_patch": "bt_retopo_patch", "nodes_row": "bt_nodes_row", "nodes_realize": "bt_nodes_realize", "organizer_form": "bt_organizer_form", "organizer_delivery": "bt_organizer_delivery", "sculpt_base": "bt_sculpt_base", "sculpt_detail": "bt_sculpt_detail", "realtime_prop": "bt_realtime_prop", "print_tray": "bt_print_tray", "warmup_dimensions": "bt_warmup_dimensions", "warmup_axes": "bt_warmup_axes", "transfer_shelf": "bt_transfer_shelf"}


class BT_LessonState(PropertyGroup):
    started: BoolProperty(name="課程進行中", default=False)
    completed: BoolProperty(name="課程已完成", default=False)
    overlay_visible: BoolProperty(name="在 3D 視窗顯示教學卡", default=True)
    step_index: IntProperty(name="目前步驟", default=0, min=0, max=15)
    hint_level: IntProperty(name="提示層級", default=0, min=0, max=3)
    step_done: BoolVectorProperty(name="完成步驟", size=16, default=(False,) * 16)
    feedback: StringProperty(name="檢查結果", default="")
    feedback_kind: StringProperty(name="結果類型", default="INFO")
    inspection_step: IntProperty(default=-1, min=-1, max=15)
    inspection_reason: StringProperty(default="")
    inspection_actual: StringProperty(default="")
    inspection_suggestion: StringProperty(default="")
    show_instructions: BoolProperty(name="展開完整步驟", default=False)
    target: PointerProperty(name="練習網格", type=bpy.types.Object)
    practice_target: PointerProperty(name="指定練習副本", type=bpy.types.Object)


def lesson_id(scene):
    key = scene.bt_active_lesson
    return key if key in LESSON_STATES else "table_basics"


def lesson_state(scene, key=None):
    return getattr(scene, LESSON_STATES[key or lesson_id(scene)])


CLASSES = (BT_LessonState,)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    for state in LESSON_STATES.values():
        setattr(bpy.types.Scene, state, PointerProperty(type=BT_LessonState))
    bpy.types.Scene.bt_catalog_track = EnumProperty(name="學習路線", items=TRACK_ITEMS, default="FOUND")
    bpy.types.Scene.bt_active_lesson = StringProperty(name="目前課程", default="table_basics")


def unregister():
    for key in ("bt_catalog_track", "bt_active_lesson", *LESSON_STATES.values()):
        if hasattr(bpy.types.Scene, key):
            delattr(bpy.types.Scene, key)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
