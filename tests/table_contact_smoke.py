"""A real modifier hole must not pass the sidebar check from bounding boxes."""
import importlib
import os
import sys
from pathlib import Path

import bpy

base = os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base = "blender_tutor"
    sys.path.insert(0, str(Path(os.environ.get("BT_SOURCE_ROOT", Path(__file__).resolve().parents[1]))))
    importlib.import_module(base).register()
sc = bpy.context.scene


def cube(name, loc, dim):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dim
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


def check(expected):
    before = tuple((o.name, tuple(o.matrix_world.translation), len(o.data.vertices),
                    tuple(m.name for m in o.modifiers)) for o in sc.objects if o.type == "MESH")
    bpy.context.view_layer.update()
    assert bpy.ops.bt.check_step() == ({"FINISHED"} if expected else {"CANCELLED"}), sc.bt_lesson.feedback
    after = tuple((o.name, tuple(o.matrix_world.translation), len(o.data.vertices),
                   tuple(m.name for m in o.modifiers)) for o in sc.objects if o.type == "MESH")
    assert before == after


bpy.ops.bt.start_lesson(lesson_key="table_basics")
check(True)
top = cube("Table", (0,0,2.15), (6,3.2,.3))
check(True)
check(True)
cube("First", (-2.5,-1.1,1), (.35,.35,2))
check(True)
cube("Second", (2.5,-1.1,1), (.35,.35,2))
cube("Third", (-2.5,1.1,1), (.35,.35,2))
leg = cube("Fourth", (2.5,1.1,1), (.35,.35,2))
leg.rotation_euler.z=.45
hole = cube("Cutout", (2.5,1.1,2.15), (.60,.60,1))
hole.hide_set(True)
mod = top.modifiers.new("Hole over fourth leg", "BOOLEAN")
mod.object = hole
mod.operation = "DIFFERENCE"

if os.environ.get("BT_EXPECT_LEGACY_BUG"):
    check(True)
    print("TABLE_CONTACT_LEGACY_FALSE_PASS_REPRODUCED")
    sys.exit(0)

check(False)
assert "有效角落 3／4" in sc.bt_lesson.feedback
assert "0／9" in sc.bt_lesson.inspection_actual and "孔洞" in sc.bt_lesson.inspection_suggestion
mod.show_viewport = False
leg.dimensions.z = 1.89
leg.location.z = .945
bpy.context.view_layer.update()
check(False)
assert "+0.11" in sc.bt_lesson.inspection_actual and "空隙" in sc.bt_lesson.inspection_suggestion
leg.location.z = 1.055
bpy.context.view_layer.update()
check(False)
assert "腳底高度" in sc.bt_lesson.inspection_actual
leg.dimensions.z = 2
leg.location.z = 1
bpy.context.view_layer.update()
check(True)
bevel = top.modifiers.new("Bevel", "BEVEL")
bevel.width = .05
check(True)
mod.show_viewport = True
check(False)
assert "最後檢查" in sc.bt_lesson.feedback and "0／9" in sc.bt_lesson.inspection_actual
mod.show_viewport = False
check(True)
assert sc.bt_lesson.completed
print("TABLE_CONTACT_SMOKE_OK")
