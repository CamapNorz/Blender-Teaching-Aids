"""Use native exact Boolean and alternative closed mesh; inspect complete channel."""
from importlib import import_module
from math import cos,pi,sin
import os
from pathlib import Path
import sys

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
m=import_module(base+".print_fit_checks")
assert len(import_module(base+".lessons").COURSE_ORDER)>=51
c=bpy.context
s=c.scene
s.unit_settings.system="METRIC"
s.unit_settings.scale_length=.001
s.unit_settings.length_unit="MILLIMETERS"


def box():
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob=c.object
    ob.dimensions=(24,23,5)
    c.view_layer.update()
    return ob


def cylinder(radius,depth,xyz=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=radius,depth=depth,location=xyz)
    return c.object


def choose(plate,pin):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (plate,pin):
        o.select_set(True)
    c.view_layer.objects.active=plate
    c.view_layer.update()


def check(ok,contains):
    r=m.check_print_fit(c)
    assert r.ok==ok and contains in r.message, r
    return r

plate=box()
pin=cylinder(5,11,(23,0,0))
bit=cylinder(5.2,14)
bit.hide_set(True)
b=plate.modifiers.new("Actual native Boolean","BOOLEAN")
b.operation="DIFFERENCE"
b.solver="EXACT"
b.object=bit
choose(plate,pin)
model=lambda: tuple((o.name,tuple(v.co[:] for v in o.data.vertices),tuple(o.scale[:]),len(o.modifiers))
                    for o in (plate,pin,bit))
before=model()
bpy.ops.bt.start_lesson(lesson_key="print_fit_coupon")
r=check(True,"單側 +0.19")
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert s.bt_print_fit_coupon.completed and model()==before
s.unit_settings.system="NONE"
check(False,"公制")
s.unit_settings.system="METRIC"
s.unit_settings.scale_length=1
check(False,"大小")
s.unit_settings.scale_length=.001
bit.scale.xy=(.97,.97)
c.view_layer.update()
check(False,"太緊")
bit.scale.xy=(1.13,1.13)
c.view_layer.update()
check(False,"太鬆")
bit.scale.xy=(1.,1.)
bit.scale.z=.35
bit.location.z=1.25
c.view_layer.update()
check(False,"沒有真正貫穿")
bit.scale.z=1.
bit.location.x=1.35
c.view_layer.update()
check(False,"太緊")

def direct(inner):
    # Outer wall + top/bottom annulus + inside rings. No Boolean dependency.
    n=48
    rings=[(r,z) for z,r in inner]+[(0,inner[-1][0]),(0,inner[0][0])]
    verts=[]
    for r,z in rings:
        for i in range(n):
            a=2*pi*i/n
            verts.append((cos(a)*(r or 12),sin(a)*(r or 11),z))
    faces=[]
    for j in range(len(rings)):
        k=(j+1)%len(rings)
        for i in range(n):
            ii=(i+1)%n
            faces.append((j*n+i,k*n+i,k*n+ii,j*n+ii))
    mesh=bpy.data.meshes.new("Built rim")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    # Normalize winding the same way as a learner's Recalculate Outside.
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    ob=bpy.data.objects.new("Manual coupon",mesh)
    s.collection.objects.link(ob)
    return ob

manual=direct([(-2.5,5.42),(-2.2,5.22),(2.2,5.22),(2.5,5.42)])
manual.rotation_euler=(.4,-.7,.2)
pin.rotation_euler=(-.2,.35,.75)
choose(manual,pin)
r=check(True,"單側 +0.21")
# Very thin internal ring midway between sample planes would fool sampled slices alone.
obstruction=direct([(-2.5,5.22),(.08,5.22),(.10,4.93),(.12,5.22),(2.5,5.22)])
choose(obstruction,pin)
check(False,"局部凸出")
print("BLENDER_TUTOR_V0580_PRINT_FIT_OK",bpy.app.version_string, r.message)
