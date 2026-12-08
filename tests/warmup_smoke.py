"""Beginner transform outcomes through real Blender editing, snapping, and origin operators."""
import importlib
import os
import sys
from pathlib import Path

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
sc=bpy.context.scene


from math import pi
from mathutils import Vector

area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
region = next(r for r in area.regions if r.type == "WINDOW")


def state_of_models():
    return (
        tuple((o.name, tuple(tuple(r) for r in o.matrix_world),
               tuple(tuple(v.co) for v in o.data.vertices))
              for o in sc.objects if o.type == "MESH"),
        tuple(sc.cursor.location),
        sc.tool_settings.transform_pivot_point,
    )


def check(expect=True, text=None):
    bpy.context.view_layer.update()
    before = state_of_models()
    status = bpy.ops.bt.check_step()
    msg = props.lesson_state(sc).feedback
    assert status == ({"FINISHED"} if expect else {"CANCELLED"}), msg
    assert state_of_models() == before
    if text:
        assert text in msg, msg


def geom_scale(xyz):
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    with bpy.context.temp_override(area=area,region=region):
        assert bpy.ops.transform.resize(value=xyz,orient_type="GLOBAL")=={"FINISHED"}
    bpy.ops.object.mode_set(mode="OBJECT")


bpy.ops.bt.start_lesson(lesson_key="warmup_dimensions")
sc.tool_settings.transform_pivot_point="MEDIAN_POINT"
sc.transform_orientation_slots[0].type="GLOBAL"
bpy.ops.mesh.primitive_plane_add()
check(False,"預設")
bpy.ops.mesh.primitive_cube_add()
q=bpy.context.active_object
check(True,"已指定")
geom_scale((1,1,.5))
check(False,"原始八個點")
geom_scale((1,1,2))
q.scale.z=.5
check(True,"外層 Scale Z")
check(False,"外層 Scale 保持")
q.scale.z=1
geom_scale((1,1,.5))
check(True,"尺寸寫在網格")
assert sc.bt_warmup_dimensions.completed
q.hide_set(True)

bpy.ops.bt.start_lesson(lesson_key="warmup_axes")
sc.cursor.location=(0,0,0)
bpy.ops.mesh.primitive_cube_add()
o=bpy.context.active_object
o.scale=(1,.5,.5)
check(False,"編輯模式")
o.scale=(1,1,1)
geom_scale((1,.5,.5))
check(True,"已指定")
o.location=(-1,2,0)
check(False,"正轉 90°")
o.rotation_euler.z=pi/2
o.location=(1,0,0)
check(False,"局部 X")
bpy.context.view_layer.update()
local = o.matrix_world.to_3x3() @ Vector((2,0,0))
o.location = local + Vector((-1,0,0))
check(True,"指向世界 +Y")
check(False,"設 3D 游標")
sc.cursor.location=(3,2,0)
check(False,"還沒到游標")
with bpy.context.temp_override(area=area,region=region):
    assert bpy.ops.view3d.snap_selected_to_cursor(use_offset=False)=={"FINISHED"}
check(True,"游標與積木原點重合")

sc.cursor.location=(3,2,-.5)
with bpy.context.temp_override(area=area,region=region):
    assert bpy.ops.view3d.snap_selected_to_cursor(use_offset=False)=={"FINISHED"}
check(False,"積木也被搬動")
o.location.z=0
assert bpy.ops.object.origin_set(type="ORIGIN_CURSOR")=={"FINISHED"}
check(True,"仍停在原來位置")

sc.cursor.location=(0,2,-.5)
check(False,"Transform Pivot Point")
sc.tool_settings.transform_pivot_point="CURSOR"
check(False,"沒有繞游標")
with bpy.context.temp_override(area=area,region=region):
    assert bpy.ops.transform.rotate(value=pi,orient_axis="Z",orient_type="GLOBAL",
                                    constraint_axis=(False,False,True))=={"FINISHED"}
check(True,"積木繞游標半圈")
assert sc.bt_warmup_dimensions.completed and sc.bt_warmup_axes.completed
assert sc.bt_catalog_track=="WARM"
order=importlib.import_module(base+".lessons").COURSE_ORDER
assert order[:3]==("warmup_dimensions","warmup_axes","table_basics") and len(order)==25
assert len(set(order))==len(order)
out=os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
before=state_of_models()
bpy.ops.bt.reset_lesson()
assert sc.bt_warmup_dimensions.completed and not sc.bt_warmup_axes.started
assert before==state_of_models()
print("BLENDER_TUTOR_V0140_WARMUP_OK",bpy.app.version_string)
