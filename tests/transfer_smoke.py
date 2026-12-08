"""Verify two real shelf constructions and reject geometric lookalikes."""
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


from math import radians
import bmesh

xp=importlib.import_module(base+".xp")


def choose(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj


def snapshot():
    return tuple((o.name,tuple(o.location),tuple(o.rotation_euler),tuple(o.scale),
                  tuple(tuple(v.co) for v in o.data.vertices),tuple(m.name for m in o.modifiers))
                 for o in sc.objects if o.type=="MESH")


def check(ok, text=None):
    bpy.context.view_layer.update()
    prior=snapshot()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"})
    state=props.lesson_state(sc)
    assert snapshot()==prior
    if text:
        assert text in state.feedback,(state.feedback,state.inspection_actual)
    return state


def box(name,loc,dims):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o=bpy.context.active_object
    o.name=name
    for v in o.data.vertices:
        v.co=tuple(a*b*.5 for a,b in zip(v.co,dims))
    o.data.update()
    return o


def extruded_shelf():
    # Direct edit-style extrusion of a closed six-point YZ profile across X.
    outline=[(-.8,0),(1.15,0),(1.15,.29),(-.46,.29),(-.46,1.26),(-.8,1.26)]
    verts=[(x,*yz) for x in (-1.5,1.5) for yz in outline]
    n=len(outline)
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    mesh=bpy.data.meshes.new("Extruded closed L")
    mesh.from_pydata(verts,[],faces)
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    o=bpy.data.objects.new("First solution: extruded profile",mesh)
    sc.collection.objects.link(o)
    o.location=(4,2,1)
    o.rotation_euler.z=radians(38)
    o.scale=(1.2, .85, 1.1)
    choose(o)
    return o


bpy.ops.bt.start_lesson(lesson_key="transfer_shelf")
baseline=xp.profile().points
manual=extruded_shelf()
check(True,"已指定")
assert xp.profile().points==baseline,"Planning isn't a scored validation"
loose=bmesh.new()
loose.from_mesh(manual.data)
bmesh.ops.create_cube(loose,size=.10)
loose.to_mesh(manual.data); loose.free()
manual.data.update()
check(False,"封閉、連續")
manual.data=extruded_shelf().data.copy()
# use the original designated object even if a different object looks correct
check(False,"指定的本體")
choose(manual)
check(True,"平坦前托板")
assert sc.bt_transfer_shelf.completed

bpy.ops.bt.reset_lesson()
bpy.ops.bt.start_lesson(lesson_key="transfer_shelf")
live=box("Second solution: Boolean shelf",(0,0,0),(3.2,2,1.4))
check(True,"已指定")
check(False,"開口")  # solid colored box resembles the source, but is not a shelf
cut=box("Shelf cutter",(0,.75,.10),(4.6,2.8,2))
m=live.modifiers.new("Remove front upper material","BOOLEAN")
m.operation="DIFFERENCE"
m.solver="EXACT"
m.object=cut
cut.hide_set(True)
choose(live)
check(False,"比例")  # cuts through the bottom
cut.location.z=.60
cut.location.y=.42  # only 0.02 units of wall left
check(False,"後板")
cut.location.y=.75
bevel=live.modifiers.new("Optional edge softness","BEVEL")
bevel.segments=2; bevel.width=.045
check(True,"平坦前托板")
assert sc.bt_transfer_shelf.completed and sc.bt_transfer_shelf.target==live
assert {m.type for m in live.modifiers}=={"BOOLEAN","BEVEL"}
assert xp.profile().points in (baseline,baseline+35)  # no repeat XP from second design
out=os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
print("BLENDER_TUTOR_V0210_TRANSFER_OK",bpy.app.version_string)
