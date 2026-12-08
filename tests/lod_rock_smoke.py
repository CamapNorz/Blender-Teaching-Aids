"""Use real Decimate Collapse and an independent UV-sphere low-detail proxy."""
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
assert len(import_module(base+".lessons").COURSE_ORDER)>=47
assert import_module(base+".catalog").track_for("lod_rock")=="OUTPUT"
assert import_module(base+".lesson_search").results("Decimate")==("lod_rock",)
state=bpy.context.scene.bt_lod_rock

def check(ok,phrase):
    bpy.context.view_layer.update()
    before=tuple((o.name,tuple(o.location),len(o.data.vertices),tuple(m.type for m in o.modifiers))
                 for o in bpy.context.scene.objects if o.type=="MESH")
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),(state.feedback,state.inspection_actual)
    assert phrase in state.feedback,(state.feedback,state.inspection_actual)
    assert before==tuple((o.name,tuple(o.location),len(o.data.vertices),tuple(m.type for m in o.modifiers))
                         for o in bpy.context.scene.objects if o.type=="MESH")

def shape(o):
    for v in o.data.vertices:
        v.co.x*=1.25
        v.co.y*=.85
        v.co.z*=.72
    o.data.update()

bpy.ops.bt.start_lesson(lesson_key="lod_rock")
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2)
check(False,"三角面不夠")
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4)
hi=bpy.context.object
shape(hi)
check(True,"1280 三角面")
assert state.target==hi
check(False,"獨立的物件和網格")
bpy.ops.object.duplicate(linked=True)
check(False,"獨立的物件和網格")
lod=bpy.context.object
lod.data=lod.data.copy()
lod.location.x+=4
m=lod.modifiers.new("LOD Collapse","DECIMATE")
m.decimate_type="COLLAPSE"
m.ratio=.60
check(False,"沒有落在")
m.ratio=.22
lod.scale=(.8,.8,.8)
check(False,"外框比原件")
lod.scale=(1,1,.74)
check(False,"外框比原件")
lod.scale=(1,1,1)
m.ratio=.013
check(False,"沒有落在")
m.ratio=.22
check(True,"1280 →")
assert state.completed and len(hi.data.polygons)==1280 and not hi.modifiers and lod.modifiers[0]==m
bpy.ops.bt.go_to_step(step_index=1)
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=9,location=(-4,0,0))
alternate=bpy.context.object
shape(alternate)
check(True,"1280 →")
bpy.ops.bt.go_to_step(step_index=1)
for v in alternate.data.vertices:
    if v.co.x>.38 and v.co.y>.32 and abs(v.co.z)<.35:
        v.co*=.45
alternate.data.update()
check(False,"有區域離開")
assert "%" in state.inspection_actual
bm=bmesh.new()
bm.from_mesh(alternate.data)
bmesh.ops.delete(bm,geom=[next(iter(bm.faces))],context="FACES_ONLY")
bm.to_mesh(alternate.data)
bm.free()
alternate.data.update()
check(False,"封閉外殼")
print("BLENDER_TUTOR_V0530_LOD_ROCK_OK",bpy.app.version_string)
