"""Organic shape and genuine positive-axis Shrinkwrap through UI operators."""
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


def snapshot():
    return [(o.name,tuple(o.location),tuple(o.scale),tuple(m.name for m in o.modifiers),
             tuple(tuple(v.co) for v in o.data.vertices) if o.type=="MESH" else ()) for o in sc.objects]


def check(good=True,word=None):
    bpy.context.view_layer.update()
    before=snapshot()
    status=bpy.ops.bt.check_step()
    feedback=props.lesson_state(sc).feedback
    assert status==({"FINISHED"} if good else {"CANCELLED"}),feedback
    assert before==snapshot(),"Check mutated geometry"
    if word:
        assert word in feedback,feedback


bpy.ops.bt.start_lesson(lesson_key="organic_seed")
check(False,"16 Segments")
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1)
seed=bpy.context.active_object
check(True,"已指定")
seed.scale.z=1.35
check(False,"縮放")
seed.scale.z=1
for v in seed.data.vertices:
    v.co.z*=1.35
seed.data.update()
check(True,"2.70")
check(False,"收窄")
for v in seed.data.vertices:
    if v.co.z>.4:
        v.co.x*=.65
seed.data.update()
check(False,"背面")
for v in seed.data.vertices:
    if v.co.z>.4:
        v.co.y*=.65
seed.data.update()
check(True,"上半部收窄")
check(False,"Catmull-Clark")
smooth=seed.modifiers.new("Organic cage smooth","SUBSURF")
smooth.subdivision_type="SIMPLE"
smooth.levels=2
check(False,"Catmull-Clark")
smooth.subdivision_type="CATMULL_CLARK"
check(True,"控制籠")
assert sc.bt_organic_seed.completed and len(seed.data.vertices)==114

bpy.ops.bt.start_lesson(lesson_key="retopo_patch")
check(True,"控制籠")
assert sc.bt_retopo_patch.target==seed
check(False,"獨立方格")
bpy.ops.mesh.primitive_plane_add()
patch=bpy.context.active_object
check(False,"25 點")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
assert bpy.ops.mesh.subdivide(number_cuts=3)=={"FINISHED"}
bpy.ops.object.mode_set(mode="OBJECT")
for v in patch.data.vertices:
    x,y,z=v.co
    v.co=(.48*x,-1.4,.48*y)
patch.data.update()
patch.location.x=.25
check(False,"編輯模式")
patch.location.x=0
check(True,"4×4 方格")
check(False,"Shrinkwrap")
m=patch.modifiers.new("Low poly front patch","SHRINKWRAP")
m.target=next(o for o in sc.objects if o.type=="MESH" and o not in (seed,patch))
m.wrap_method="PROJECT"
check(False,"Target")
m.target=seed
m.use_project_y=True
m.use_positive_direction=False
m.use_negative_direction=True
m.offset=.025
m.project_limit=2
check(False,"+Y")
m.use_positive_direction=True
m.use_negative_direction=False
m.project_limit=.03
check(False,"Limit")
m.project_limit=2
mask=patch.vertex_groups.new(name="Empty projection mask")
m.vertex_group=mask.name
check(False,"離開卵石表面")
m.vertex_group=""
patch.vertex_groups.remove(mask)
check(True,"16 個連續四邊面")
assert len(patch.data.vertices)==25 and len(patch.data.polygons)==16 and len(patch.modifiers)==1
assert sc.bt_organic_seed.completed and sc.bt_retopo_patch.completed
out=os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
before=snapshot()
bpy.ops.bt.reset_lesson()
assert not sc.bt_retopo_patch.started and sc.bt_organic_seed.completed and before==snapshot()
print("BLENDER_TUTOR_V090_ORGANIC_OK",bpy.app.version_string)
