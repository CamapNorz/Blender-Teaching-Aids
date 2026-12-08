"""Exercise real Blender edit-mesh topology, not a recorded operator name."""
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
sc=bpy.context.scene
state=sc.bt_knife_score_panel


def snap(o):
    bm=bmesh.from_edit_mesh(o.data)
    return (tuple((tuple(v.co),v.select) for v in bm.verts),
            tuple(tuple(tuple(v.co) for v in e.verts) for e in bm.edges),
            tuple(tuple(tuple(v.co) for v in f.verts) for f in bm.faces))


def check(o,passed,word):
    pre=snap(o)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if passed else {"CANCELLED"}),state.feedback
    assert word in state.feedback,state.feedback
    assert snap(o)==pre


def fixture(*,extra=False,y_left=0,y_right=-.75,knee=.68,through=False):
    outline=[(-2,-1.5),(2,-1.5),(2,1.5),(-2,1.5)]
    verts=[(x,y,z) for z in (-.15,.15) for x,y in outline]
    verts.extend([(-2,y_left,.15),(-.28,knee,.15),(2,y_right,.15)])
    if extra:
        verts.append((.86,(knee+y_right)*.5,.15))
    mid=(11,) if extra else ()
    bottom=(3,2,1,0)
    right=(1,2,6,10,5)
    left=(3,0,4,8,7)
    if through:
        bl,br=len(verts),len(verts)+1
        verts.extend([(-2,y_left,-.15),(2,y_right,-.15)])
        bottom=(3,2,br,bl)
        right=(1,br,2,6,10,5)
        left=(3,bl,0,4,8,7)
    faces=[bottom,(0,1,5,4),right,(2,3,7,6),left,(4,5,10,*mid,9,8),(8,9,*mid,10,6,7)]
    if through:
        faces.append((bl,br,1,0))
    mesh=bpy.data.meshes.new("Constructed surface topology")
    mesh.from_pydata(verts,[],faces)
    return mesh


def use(o,mesh):
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data=mesh
    bpy.ops.object.mode_set(mode="EDIT")


assert len(import_module(base+".lessons").COURSE_ORDER)==38
assert import_module(base+".catalog").track_for("knife_score_panel")=="FOUND"
assert bpy.ops.mesh.knife_tool.get_rna_type().name in {"Knife Topology Tool","Knife"}
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="knife_score_panel")
bpy.ops.mesh.primitive_cube_add()
o=bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.transform.resize(value=(2,1.5,.15))
check(o,True,"記錄未切")
assert state.target==o and len(tuple(state.knife_frame))==6
check(o,False,"兩片面")
bm=bmesh.from_edit_mesh(o.data)
a=bm.verts.new((-2,0,.15)); b=bm.verts.new((-.28,.68,.15)); c=bm.verts.new((2,-.75,.15))
bm.edges.new((a,b)); bm.edges.new((b,c))
bmesh.update_edit_mesh(o.data)
check(o,False,"游離線")
use(o,fixture(through=True))
check(o,False,"底面也被切")
use(o,fixture(knee=-.30))
check(o,False,"轉折方向")
use(o,fixture(y_left=.36,extra=True))
check(o,False,"指定的邊界")
assert "左端距下邊 62%" in state.inspection_actual
state.knife_end_tolerance=14
check(o,True,"共用邊")
assert state.completed and sc.bt_lesson.started
bpy.ops.bt.go_to_step(step_index=1)
use(o,fixture())
bm=bmesh.from_edit_mesh(o.data)
f=next(iter(bm.faces))
f.normal_flip()
bmesh.update_edit_mesh(o.data)
check(o,False,"方向一致")
f.normal_flip()
bmesh.update_edit_mesh(o.data)
check(o,True,"共用邊")
print("BLENDER_TUTOR_V0400_KNIFE_PANEL_OK",bpy.app.version_string)
