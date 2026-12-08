"""The lesson's own Edit Mode commands and realistic quad-flow failures."""
from importlib import import_module
import os
from pathlib import Path
import sys

import bmesh
import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
topo=import_module(base+".topology_checks")
catalog=import_module(base+".catalog")
lessons=import_module(base+".lessons")
sc=bpy.context.scene


def snapshot(bm):
    return (tuple((tuple(v.co),v.select,v.hide) for v in bm.verts),
            tuple((tuple(tuple(v.co) for v in e.verts),e.select,e.hide) for e in bm.edges),
            tuple((tuple(tuple(v.co) for v in f.verts),f.select,f.hide) for f in bm.faces),
            tuple((type(e).__name__,e.index) for e in bm.select_history))


def check(ok,message):
    old=snapshot(bm)
    want={"FINISHED"} if ok else {"CANCELLED"}
    assert bpy.ops.bt.check_step()==want,sc.bt_topology_hinge.feedback
    assert message in sc.bt_topology_hinge.feedback,sc.bt_topology_hinge.feedback
    assert snapshot(bm)==old
    assert bpy.context.active_object==o and o.mode=="EDIT"


assert catalog.track_for("topology_hinge")=="REPAIR"
assert len(lessons.COURSE_ORDER)>=29
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="topology_hinge")
bpy.ops.mesh.primitive_plane_add()
o=bpy.context.active_object
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(o.data)
check(False,"沒有對準")
bpy.ops.transform.resize(value=(3,2,1))
check(True,"完整的 6 × 4")
assert sc.bt_topology_hinge.target==o
check(False,"中央折帶")

bpy.ops.mesh.subdivide(number_cuts=5)
check(False,"尚未簡化")
assert "左帶" not in sc.bt_topology_hinge.inspection_actual
for x in (-2,2):
    bpy.ops.mesh.select_mode(type="EDGE")
    bpy.ops.mesh.select_all(action="DESELECT")
    for e in bm.edges:
        if all(abs(v.co.x-x)<.001 for v in e.verts):
            e.select_set(True)
    bpy.ops.mesh.dissolve_edges(use_verts=True)

assert topo._outline(bm) is None
assert topo._strip(bm).ok
# Deliberate six-sided static polygon made by dissolving one horizontal edge
# (keeping boundary vertices), not a blanket requirement to make all quads.
static_edge=next(e for e in bm.edges if len(e.link_faces)==2 and
                 max(v.co.x for v in e.verts)<-0.9 and max(v.co.x for v in e.verts)-min(v.co.x for v in e.verts)>1.8)
bmesh.ops.dissolve_edges(bm,edges=[static_edge],use_verts=False)
outside=next(f for f in bm.faces if all(v.co.x>=.99 for v in f.verts) and len(f.verts)==4)
bmesh.ops.triangulate(bm,faces=[outside])
bmesh.update_edit_mesh(o.data)
good=topo._strip(bm)
assert good.ok and "三角 2" in good.actual and "n-gon 1" in good.actual,good

# Triangles only become an error when they cut the central intended flow.
hinge=next(f for f in bm.faces if len(f.verts)==4 and all(-.01<=v.co.x<=1.01 for v in f.verts))
sandbox=bm.copy()
mapped=next(f for f in sandbox.faces if {tuple(v.co) for v in f.verts}=={tuple(v.co) for v in hinge.verts})
bmesh.ops.triangulate(sandbox,faces=[mapped])
assert topo._outline(sandbox) is None
assert not topo._strip(sandbox).ok and "不是四邊面" in topo._strip(sandbox).message
sandbox.free()
# An interior hole in otherwise rectangular outline must be rejected.
sandbox=bm.copy()
interior=next(f for f in sandbox.faces if all(abs(v.co.x)<1.05 and abs(v.co.y)<1.5 for v in f.verts))
bmesh.ops.delete(sandbox,geom=[interior],context="FACES_ONLY")
assert topo._outline(sandbox) is not None
sandbox.free()
# Shift one row on a guide without making a hole; areas/counts alone cannot pass.
sandbox=bm.copy()
rail=next(v for v in sandbox.verts if abs(v.co.x)<.01 and abs(v.co.y)<.01)
rail.co.y+=.18
assert topo._outline(sandbox) is None and "斜掉" in topo._strip(sandbox).message
sandbox.free()

check(True,"中央折帶連續")
assert sc.bt_topology_hinge.completed and sc.bt_lesson.started
print("BLENDER_TUTOR_V0300_TOPOLOGY_HINGE_OK",bpy.app.version_string)
