"""Exercise Blender's actual live Empty-offset Array, not synthetic sampled circles."""
from importlib import import_module
from math import radians
import os
from pathlib import Path
import sys

import bmesh
import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
assert len(import_module(base+".lessons").COURSE_ORDER)>=40
assert import_module(base+".catalog").track_for("radial_dial")=="CURVE"
state=bpy.context.scene.bt_radial_dial
bpy.ops.mesh.primitive_plane_add(location=(.5,-.25,0))
obj=bpy.context.object
bpy.ops.bt.start_lesson(lesson_key="radial_dial")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.transform.resize(value=(.35,.30,1))
bm=bmesh.from_edit_mesh(obj.data)
for v in bm.verts:
    if v.co.x>0:
        v.co.y*=.45
bmesh.update_edit_mesh(obj.data)
bpy.ops.object.mode_set(mode="OBJECT")
assert bpy.ops.bt.check_step()=={"CANCELLED"} and "本體原點" in state.feedback
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.transform.translate(value=(3,0,0))
bpy.ops.object.mode_set(mode="OBJECT")
assert bpy.ops.bt.check_step()=={"FINISHED"},state.feedback
assert state.target==obj

bpy.ops.object.empty_add(type="PLAIN_AXES",location=obj.location)
empty=bpy.context.object
empty.rotation_euler.z=radians(30)
empty.select_set(False)
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
assert bpy.ops.object.modifier_add(type="ARRAY")=={"FINISHED"}
arr=obj.modifiers[-1]
arr.use_relative_offset=False
arr.use_constant_offset=False
arr.use_object_offset=True
arr.offset_object=empty
arr.count=12

def check(passed,term):
    bpy.context.view_layer.update()
    verts=tuple(tuple(v.co) for v in obj.data.vertices)
    tr=empty.matrix_world.copy()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if passed else {"CANCELLED"}),state.feedback
    assert term in state.feedback,state.feedback
    assert tuple(tuple(v.co) for v in obj.data.vertices)==verts and tr==empty.matrix_world

check(True,"窄端都朝外")
assert state.completed
bpy.ops.bt.go_to_step(step_index=1)
empty.location.x+=.5
check(False,"半徑不一致")
empty.location=obj.location
empty.rotation_euler.z=radians(29)
check(False,"角度未等分")
empty.rotation_euler.z=radians(-30)
check(True,"角距約 30°")
bpy.ops.bt.go_to_step(step_index=1)
# Rotate around the wrong axis; the output no longer has a flat ring centered on local Z.
empty.rotation_euler=(0,radians(30),0)
check(False,"半徑不一致")
empty.rotation_euler=(0,0,radians(30))
empty.scale.z=1.2  # planar marks stay in the plane, so this does not hurt the modeled result
check(True,"錶盤通過")
bpy.ops.bt.go_to_step(step_index=1)
empty.scale=(1.04,1.04,1)
check(False,"半徑不一致")
empty.scale=(1,1,1)
for v in obj.data.vertices:
    v.co.y=.25 if v.co.y>0 else -.25
obj.data.update()
check(False,"可辨方向")
print("BLENDER_TUTOR_V0420_RADIAL_DIAL_OK",bpy.app.version_string)
