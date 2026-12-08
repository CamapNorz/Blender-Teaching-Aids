"""Native target scoping, visible-only caps, and edit/undo invalidation."""
from importlib import import_module
import os
from pathlib import Path
import sys

import bmesh
import bpy
import gpu

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
h=import_module(base+".mesh_health")
assert len(import_module(base+".lessons").COURSE_ORDER)>=52
assert all(hasattr(gpu.state,k) for k in ("depth_test_get","depth_mask_get","viewport_get"))
c=bpy.context
area=next(a for a in c.screen.areas if a.type=="VIEW_3D")
mesh=bpy.data.meshes.new("Mesh with known faults")
coords=[(0,0,0),(1,0,0),(0,1,0),(0,-1,0),(0,0,1),
        (4,0,0),(5,0,0),(4,1,0),(4,-1,0)]
faces=[(0,1,2),(1,0,3),(0,1,4),(5,6,7),(5,6,8)]
edges=[]
for i in range(h.MARK_LIMIT+4):
    n=len(coords)
    coords.extend([(i,3,0),(i+.5,3,0)])
    edges.append((n,n+1))
mesh.from_pydata(coords,edges,faces)
mesh.update()
o=bpy.data.objects.new("Known problem edges",mesh)
c.scene.collection.objects.link(o)
bpy.ops.object.select_all(action="DESELECT")
o.select_set(True)
c.view_layer.objects.active=o
c.view_layer.update()
xp=import_module(base+".xp")
points=xp.profile().points
probe=lambda:tuple((v.co[:],v.select) for v in mesh.vertices)
before=probe()
with c.temp_override(area=area):
    assert bpy.ops.bt.mesh_health()=={"FINISHED"}
    assert h.marker_state(c) is None
    assert h._mark(c,lambda *a:None)=={"FINISHED"}
    m=h.marker_state(c)
    r=h.last_report(c)
    assert m and r.wire==h.MARK_LIMIT+4 and r.branches==1 and r.winding==1 and r.border>0
    assert len(m.marks["wire"])==h.MARK_LIMIT and len(m.marks["winding"])==len(m.marks["branches"])==1
    assert before==probe() and xp.profile().points==points
    assert bpy.ops.bt.clear_mesh_marks()=={"FINISHED"} and h.marker_state(c) is None and h.last_report(c) is r
    assert h._mark(c,lambda *a:None)=={"FINISHED"}
    h.marker_state(c).expires=0
    assert h.marker_state(c) is None and h._tick() is None
    assert h._mark(c,lambda *a:None)=={"FINISHED"}
    mesh.vertices[0].co.x-=.2
    mesh.update()
    c.view_layer.update()
    assert h.marker_state(c) is None
    assert h._mark(c,lambda *a:None)=={"FINISHED"}
    o.hide_set(True)
    assert h.marker_state(c) is None and h._tick() is None
    o.hide_set(False)
    o.select_set(True)
    c.view_layer.objects.active=o
    assert h._mark(c,lambda *a:None)=={"FINISHED"} and h.marker_state(c)
    bpy.ops.object.mode_set(mode="EDIT")
    assert h.marker_state(c) is None
    bm=bmesh.from_edit_mesh(mesh)
    for edge in bm.edges:
        if not edge.link_faces: edge.hide_set(True)
    bmesh.update_edit_mesh(mesh)
    c.view_layer.update()
    assert h._mark(c,lambda *a:None)=={"FINISHED"}
    assert not h.marker_state(c).marks["wire"] and h.last_report(c).wire==h.MARK_LIMIT+4
    h._discard_reports(None)
    assert h.marker_state(c) is None
    bpy.ops.object.mode_set(mode="OBJECT")
    o.modifiers.new("Visual divergence", "SOLIDIFY")
    assert h._mark(c,lambda *a:None)=={"CANCELLED"} and h.marker_state(c) is None
    # An unscanned oversize mesh is never reported as having no issues.
    o.modifiers.clear()
    limits=h.ELEMENT_LIMITS
    feedback=[]
    try:
        h.ELEMENT_LIMITS=(len(mesh.vertices)-1, *limits[1:])
        assert h._mark(c,lambda *a:feedback.append(a))=={"FINISHED"}
        assert h.marker_state(c) is None and "沒有掃描" in h.last_report(c).issue
        assert feedback==[({"WARNING"},h.last_report(c).issue)]
    finally:
        h.ELEMENT_LIMITS=limits
print("BLENDER_TUTOR_V0600_MESH_MARKER_OK",bpy.app.version_string)
