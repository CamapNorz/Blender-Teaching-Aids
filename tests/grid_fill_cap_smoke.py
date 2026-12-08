"""Use real Blender Grid Fill, an editable alternate, and real topology negatives."""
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
assert len(import_module(base+".lessons").COURSE_ORDER)==46
assert import_module(base+".catalog").track_for("grid_fill_cap")=="REPAIR"
assert import_module(base+".lesson_search").results("Grid Fill")==("grid_fill_cap",)
sc=bpy.context.scene
state=sc.bt_grid_fill_cap

def prepare():
    if bpy.context.mode=="EDIT_MESH":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.mesh.primitive_plane_add()
    o=bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.transform.resize(value=(1.5,1,1))
    bpy.ops.mesh.subdivide(number_cuts=1)
    bpy.ops.mesh.select_mode(type="EDGE")
    bpy.ops.mesh.select_all(action="DESELECT")
    r=bpy.ops.mesh.select_non_manifold(use_boundary=True,use_wire=False,use_multi_face=False,use_non_contiguous=False,use_verts=False)
    assert r=={"FINISHED"}
    assert sum(e.select for e in bmesh.from_edit_mesh(o.data).edges)==8
    bpy.ops.mesh.extrude_edges_move(TRANSFORM_OT_translate={"value":(0,0,.3)})
    return o

def check(obj,ok,phrase):
    own=obj.mode=="EDIT"
    bm=bmesh.from_edit_mesh(obj.data) if own else None
    snap=lambda: tuple((tuple(v.co),v.select) for v in bm.verts) if bm else tuple(tuple(v.co) for v in obj.data.vertices)
    before=snap()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert phrase in state.feedback,(state.feedback,state.inspection_actual)
    assert snap()==before

def top_faces(bm):
    return [f for f in bm.faces if all(v.co.z>.28 for v in f.verts)]

def select_rim(o):
    bm=bmesh.from_edit_mesh(o.data)
    for seq in (bm.faces,bm.edges,bm.verts):
        for item in seq:
            item.select_set(False)
    for e in bm.edges:
        if e.is_boundary and all(v.co.z>.28 for v in e.verts):
            e.select_set(True)
    bm.select_flush_mode()
    bmesh.update_edit_mesh(o.data)
    return bm

bpy.ops.bt.start_lesson(lesson_key="grid_fill_cap")
o=prepare()
check(o,True,"8 點開放")
assert state.target==o
check(o,False,"沒有接滿")
select_rim(o)
assert bpy.ops.mesh.edge_face_add()=={"FINISHED"}
check(o,False,"n-gon")
bm=bmesh.from_edit_mesh(o.data)
bmesh.ops.delete(bm,geom=top_faces(bm),context="FACES_ONLY")
bmesh.update_edit_mesh(o.data)
select_rim(o)
assert bpy.ops.mesh.fill_grid(span=2,offset=0,use_interp_simple=False)=={"FINISHED"}
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
check(o,True,"4 片連續四邊面")
assert state.completed
bpy.ops.bt.go_to_step(step_index=1)
bm=bmesh.from_edit_mesh(o.data)
faces=top_faces(bm)
faces[0].normal_flip()
bmesh.update_edit_mesh(o.data)
check(o,False,"面朝向")
faces[0].normal_flip()
bmesh.update_edit_mesh(o.data)
center=next(v for v in bm.verts if v.co.z>.28 and abs(v.co.x)<.03 and abs(v.co.y)<.03)
center.co.y=.97
bmesh.update_edit_mesh(o.data)
check(o,False,"太窄")
center.co.y=.18
center.co.x=.22
bmesh.update_edit_mesh(o.data)
check(o,True,"4 片")
bpy.ops.bt.go_to_step(step_index=1)
faces=top_faces(bm)
f=faces[0]
bmesh.ops.delete(bm,geom=[f],context="FACES_ONLY")
bmesh.update_edit_mesh(o.data)
check(o,False,"沒有接滿")

# Manual topology uses exactly the existing eight rim vertices and a different center.
bmesh.ops.delete(bm,geom=top_faces(bm),context="FACES_ONLY")
for e in tuple(bm.edges):
    if not e.link_faces:
        bm.edges.remove(e)
for v in tuple(bm.verts):
    if not v.link_edges:
        bm.verts.remove(v)
rim=sorted([v for v in bm.verts if v.co.z>.28],key=lambda v:__import__("math").atan2(v.co.y,v.co.x))
while sum(abs(a)> .1 for a in rim[0].co[:2])!=2:
    rim=rim[1:]+rim[:1]
center=bm.verts.new((.28,-.22,.3))
for i in (0,2,4,6):
    bm.faces.new((rim[(i-1)%8],rim[i],rim[(i+1)%8],center))
bm.normal_update()
bmesh.update_edit_mesh(o.data)
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
check(o,True,"4 片")
bpy.ops.bt.go_to_step(step_index=1)
f=top_faces(bm)[0]
bm.faces.new(tuple(bm.verts.new(v.co.copy()) for v in f.verts))
bmesh.update_edit_mesh(o.data)
check(o,False,"浮蓋")
print("BLENDER_TUTOR_V0520_GRID_FILL_OK",bpy.app.version_string)
