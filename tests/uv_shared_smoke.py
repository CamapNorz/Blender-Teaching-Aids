"""Run genuine multi-object UV average/pack and grade manually arranged alternatives."""
from importlib import import_module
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
sm=bpy.context.scene
state=sm.bt_uv_shared_atlas
assert len(import_module(base+".lessons").COURSE_ORDER)>=39
assert import_module(base+".catalog").track_for("uv_shared_atlas")=="UV"

def plane():
    bpy.ops.mesh.primitive_plane_add()
    return bpy.context.object

def uv(obj, coords=None):
    bm=bmesh.from_edit_mesh(obj.data)
    layer=bm.loops.layers.uv.verify()
    loops=list(next(iter(bm.faces)).loops)
    if coords:
        for l,(u,v) in zip(loops,coords):
            l[layer].uv=(u,v)
        bmesh.update_edit_mesh(obj.data)
    return tuple(tuple(l[layer].uv) for l in loops)

def rect(o,x,y,w,h):
    return uv(o,((x,y),(x+w,y),(x+w,y+h),(x,y+h)))

def check(ok,term):
    before=tuple(uv(o) for o in (large,small))
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert term in state.feedback,state.feedback
    assert before==tuple(uv(o) for o in (large,small))

large=plane()
large.scale.y=.5
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
small=plane()
small.location.x=4
small.scale=(.5,.5,1)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
large.select_set(True)
bpy.ops.bt.start_lesson(lesson_key="uv_shared_atlas")
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert {state.target,state.practice_target}=={large,small}
bpy.ops.object.mode_set(mode="EDIT")
assert len(bpy.context.objects_in_mode)==2
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.unwrap(method="ANGLE_BASED")
rect(large,.02,.02,.40,.40)
rect(small,.54,.02,.40,.40)
check(False,"密度不一致")
assert "2.00" in state.inspection_actual and "1.00" in state.inspection_actual
bpy.ops.uv.select_all(action="SELECT")
assert bpy.ops.uv.average_islands_scale()=={"FINISHED"}
assert bpy.ops.uv.pack_islands(rotate=False,scale=True,shape_method="AABB",margin_method="FRACTION",margin=.01)=={"FINISHED"}
check(True,"共用貼圖通過")
assert state.completed
bpy.ops.bt.go_to_step(step_index=1)
rect(large,.05,.05,.60,.40)
rect(small,.38,.20,.40,.30)
check(False,"面積重疊")
rect(small,.651,.05,.30,.40)
check(False,"留白不夠")
rect(small,.655,.05,.35,.12/.35)
check(False,"超出")
rect(small,.66,.05,.30,.40)
check(True,"共用貼圖通過")
# Non-applied scale in the world transform is accepted when the outcome is right.
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.objects.active=large
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(large.data)
for v in bm.verts:
    v.co.x*=.5
bmesh.update_edit_mesh(large.data)
bpy.ops.object.mode_set(mode="OBJECT")
large.scale.x*=2
bpy.context.view_layer.update()
bpy.ops.bt.go_to_step(step_index=1)
assert bpy.ops.bt.check_step()=={"FINISHED"},state.feedback
print("BLENDER_TUTOR_V0410_UV_SHARED_OK",bpy.app.version_string)
