"""Verify old and new saved progress via separate Blender processes."""
import importlib
import os
import sys
from pathlib import Path

import bpy

old = os.environ.get("BT_QA_LEGACY_SOURCE")
scene = bpy.context.scene
if old:
    sys.path.insert(0, old)
    tutor = importlib.import_module("blender_tutor")
    tutor.register()
    bpy.ops.bt.start_lesson()
    bpy.ops.bt.check_step()
    scene.bt_lesson.step_index = 3
    scene.bt_lesson.step_done[1] = True
    bpy.ops.wm.save_as_mainfile(filepath=os.environ["BT_QA_SAVE"])
    print("BLENDER_TUTOR_V022_PROGRESS_WRITTEN")
else:
    importlib.import_module(os.environ["BT_INSTALLED_MODULE"])
    assert hasattr(scene, "bt_lesson") and scene.bt_lesson.started
    kind = os.environ["BT_EXPECT"]
    if kind == "old":
        assert scene.bt_active_lesson == "table_basics"
        assert scene.bt_lesson.step_index == 3 and scene.bt_lesson.step_done[0] and scene.bt_lesson.step_done[1]
        assert not scene.bt_mesh_basics.started and not scene.bt_crate.started
        bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
        bpy.ops.bt.start_lesson(lesson_key="table_basics")
        assert scene.bt_lesson.step_index == 3
    if kind == "new":
        assert scene.bt_active_lesson == "crate"
        assert not scene.bt_crate.started
        assert scene.bt_lesson.step_index == 1 and scene.bt_lesson.step_done[0]
        assert scene.bt_mesh_basics.completed and scene.bt_mesh_basics.target is not None
        assert scene.bt_mesh_basics.target.name in scene.objects
    print("BLENDER_TUTOR_PROGRESS_PERSIST_OK",kind)
