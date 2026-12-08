"""Native sphere-strip reference and independent manual/Shrinkwrap retopo."""
from importlib import import_module
from math import cos,sin,tau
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
assert len(import_module(base+".lessons").COURSE_ORDER)>=55
assert import_module(base+".catalog").track_for("retopo_vent")=="ORGANIC"
c=bpy.context
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=2.)
ref=c.active_object
bm=bmesh.new()
bm.from_mesh(ref.data)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<.97 or v.co.z>1.87],context="VERTS")
bm.to_mesh(ref.data); bm.free(); ref.data.update()

def create(n=16,cap=False,twisted=False,shift=0):
    coords=[]
    rings=((.765,1.848),(1.30,1.51),(1.732,1.))
    for j,(r,z) in enumerate(rings):
        for k in range(n):
            i=k
            if j==1 and twisted and k in (0,1): i=1-k
            a=tau*i/n
            coords.append((r*cos(a),r*sin(a),z+shift))
    m=bpy.data.meshes.new("Low annular band")
    m.from_pydata(coords,[],[
        (j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n)
        for j in range(2) for i in range(n)] + ([tuple(range(n))] if cap else []))
    m.update()
    o=bpy.data.objects.new("Low",m)
    c.scene.collection.objects.link(o)
    return o

def native_bridge():
    n=24
    bm=bmesh.new()
    ring_edges=[]
    for r,z in ((.765,1.898),(1.30,1.56),(1.732,1.05)):
        verts=[bm.verts.new((r*cos(tau*i/n),r*sin(tau*i/n),z)) for i in range(n)]
        ring_edges.append([bm.edges.new((a,b)) for a,b in zip(verts,verts[1:]+verts[:1])])
    for a,b in zip(ring_edges,ring_edges[1:]):
        out=bmesh.ops.bridge_loops(bm,edges=a+b)
        assert len(out["faces"])==n
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    mesh=bpy.data.meshes.new("Native Bridge Edge Loops output")
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj=bpy.data.objects.new("Bridged low trim",mesh)
    c.scene.collection.objects.link(obj)
    return obj

def choose(o):
    bpy.ops.object.select_all(action="DESELECT")
    ref.select_set(True);o.select_set(True);c.view_layer.objects.active=o;c.view_layer.update()

def verify(ok,term):
    o=c.active_object
    snap=lambda:(tuple(v.co[:] for v in o.data.vertices),tuple(v.co[:] for v in ref.data.vertices),len(o.modifiers),
                 tuple(c.selected_objects),o.location[:],ref.location[:])
    before=snap()
    ret=bpy.ops.bt.check_step()
    assert ret==({"FINISHED"} if ok else {"CANCELLED"}) and term in state.feedback,(ret,state.feedback,state.inspection_actual)
    assert before==snap()

bpy.ops.bt.start_lesson(lesson_key="retopo_vent")
state=c.scene.bt_retopo_vent
choose(create(n=8))
verify(False,"12–32")
choose(create(cap=True))
verify(False,"兩圈")
choose(create(twisted=True))
verify(False,"摺回")
choose(create(shift=.27))
verify(False,"離弧面太遠")
manual=create()
choose(manual)
verify(True,"內外各 16")
print("MANUAL:",state.feedback)
assert state.completed
assisted=native_bridge()
choose(assisted)
sh=assisted.modifiers.new("Trace actual opening","SHRINKWRAP")
sh.target=ref;sh.wrap_method="NEAREST_SURFACEPOINT";sh.offset=.018
c.view_layer.update()
verify(True,"內外各 24")
print("SHRINKWRAP:",state.feedback)
# The same planar silhouette is insufficient to replace a truly curved reference.
for v in ref.data.vertices: v.co.z=1.5
ref.data.update(); c.view_layer.update()
verify(False,"須夠彎")
print("BLENDER_TUTOR_V0640_RETOPO_VENT_OK",bpy.app.version_string)
