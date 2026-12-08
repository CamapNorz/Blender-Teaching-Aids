"""Reproduce v0.45 learner-visible false pass and false fail on native meshes."""
from importlib import import_module
from math import pi
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Quaternion

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
xp=import_module(base+".xp")
sc=bpy.context.scene

def edit_snapshot(bm):
    return (tuple((tuple(v.co),v.select) for v in bm.verts),
            tuple((tuple(tuple(v.co) for v in e.verts),e.select) for e in bm.edges),
            tuple((tuple(tuple(v.co) for v in f.verts),f.select) for f in bm.faces))

def check(state, bm, ok, phrase):
    before=edit_snapshot(bm)
    points=xp.profile().points
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert phrase in state.feedback,state.feedback
    assert before==edit_snapshot(bm)
    if not ok:
        assert points==xp.profile().points

def update(bm,o):
    bm.normal_update()
    bmesh.update_edit_mesh(o.data)

def select(bm,o,mode,part):
    sc.tool_settings.mesh_select_mode=tuple(mode==x for x in ("VERT","EDGE","FACE"))
    bm.select_mode={mode}
    for seq in (bm.faces,bm.edges,bm.verts):
        for e in seq:
            e.select_set(False)
    part.select_set(True)
    bm.select_flush_mode()
    update(bm,o)

bpy.ops.mesh.primitive_cube_add()
o=bpy.context.object
bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
assert bpy.ops.bt.check_step()=={"FINISHED"}
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(o.data)
s=sc.bt_mesh_basics
select(bm,o,"VERT",next(iter(bm.verts)))
check(s,bm,True,"頂點")
select(bm,o,"EDGE",next(e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z)>1.9))
check(s,bm,True,"邊")
select(bm,o,"FACE",next(iter(bm.faces)))
check(s,bm,True,"面")
# Genuine wired-loop mesh, deliberately folding one middle corner onto another.
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                      dist=.0001,plane_co=(0,0,0),plane_no=(0,0,1))
middle=next(v for v in bm.verts if abs(v.co.z)<.001 and v.co.x>0 and v.co.y>0)
middle.co.x=-1
update(bm,o)
assert abs(bm.calc_volume(signed=True)-6)<.01
check(s,bm,False,"頂點疊在一起")
assert "3／4" in s.inspection_actual
middle.co.x=1
f=next(iter(bm.faces))
f.normal_flip()
update(bm,o)
check(s,bm,False,"有些面方向不同")
assert "Shift + N" in s.inspection_suggestion
f.normal_flip()
update(bm,o)

# Rotate the actual Blender region from one side to the other and enter multi-object
# edit, while keeping the course object active. The independent foil is never changed.
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.mesh.primitive_plane_add(location=(8,0,0))
other=bpy.context.object
o.select_set(True)
bpy.context.view_layer.objects.active=o
bpy.ops.object.mode_set(mode="EDIT")
assert len(bpy.context.objects_in_mode)==2
bm=bmesh.from_edit_mesh(o.data)
foil=bmesh.from_edit_mesh(other.data)
other_before=edit_snapshot(foil)
area=next(a for a in bpy.context.screen.areas if a.type=="VIEW_3D")
area.spaces.active.region_3d.view_rotation=Quaternion((0,0,1),pi) @ area.spaces.active.region_3d.view_rotation
check(s,bm,True,"水平環切通過")
assert s.completed and edit_snapshot(foil)==other_before

bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.mesh.primitive_cube_add()
o=bpy.context.object
for v in o.data.vertices:
    v.co.x+=.002
o.data.update()
bpy.ops.bt.start_lesson(lesson_key="mesh_repair")
assert bpy.ops.bt.check_step()=={"FINISHED"}
s=sc.bt_mesh_repair
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(o.data)
face=next(iter(bm.faces))
select(bm,o,"FACE",face)
bpy.ops.mesh.duplicate()
extra=next(f for f in bm.faces if all(len(v.link_faces)==1 for v in f.verts))
wire=bm.edges.new((face.verts[0],extra.verts[2]))
update(bm,o)
check(s,bm,False,"額外的游離邊")
bm.edges.remove(wire)
extra.verts[0].co.y+=.0002
update(bm,o)
check(s,bm,False,"沒有完全貼回")
assert "0.0002" in s.inspection_actual
extra.verts[0].co.y-=.0002
update(bm,o)
check(s,bm,True,"同一片原外側面重合")
assert s.step_index==2
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=.0001)
check(s,bm,True,"清除重疊")
print("BLENDER_TUTOR_V0460_EARLY_MESH_QUALITY_OK",bpy.app.version_string)
