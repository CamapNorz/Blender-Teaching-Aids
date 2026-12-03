"""Persistent course state stored inside the .blend scene."""

import bpy
from bpy.props import BoolProperty, BoolVectorProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import PropertyGroup

from .lessons import TABLE_STEPS


class BT_LessonState(PropertyGroup):
    started: BoolProperty(name="課程進行中", default=False)
    completed: BoolProperty(name="課程已完成", default=False)
    overlay_visible: BoolProperty(name="在 3D 視窗顯示教學卡", default=True)
    step_index: IntProperty(
        name="目前步驟",
        default=0,
        min=0,
        max=max(0, len(TABLE_STEPS) - 1),
    )
    hint_level: IntProperty(name="提示層級", default=0, min=0, max=3)
    step_done: BoolVectorProperty(name="完成步驟", size=16, default=(False,) * 16)
    feedback: StringProperty(name="檢查結果", default="")
    feedback_kind: StringProperty(name="結果類型", default="INFO")


CLASSES = (BT_LessonState,)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.bt_lesson = PointerProperty(type=BT_LessonState)


def unregister():
    if hasattr(bpy.types.Scene, "bt_lesson"):
        del bpy.types.Scene.bt_lesson
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
