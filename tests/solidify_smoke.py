"""Native Solidify shell thickness and deliberate visibility mismatch/recovery."""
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

import bmesh
from math import radians

xp=importlib.import_module(base+".xp")
guides=importlib.import_module(base+".modifier_help")


def picture():
    return tuple((o.name,tuple(o.location),tuple(o.rotation_euler),tuple(o.scale),
                  tuple(tuple(v.co) for v in o.data.vertices),tuple(tuple(p.vertices) for p in o.data.polygons),
                  tuple((m.name,m.type,m.show_viewport,m.show_render,m.thickness,m.use_rim,m.use_rim_only)
                        for m in o.modifiers if m.type=="SOLIDIFY"))
                 for o in sc.objects if o.type=="MESH")


def check(want=True,text=None,actual=None):
    bpy.context.view_layer.update()
    before=picture()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if want else {"CANCELLED"}),sc.bt_solidify_tray.feedback
    state=sc.bt_solidify_tray
    assert before==picture()
    if text:
        assert text in state.feedback,state.feedback
    if actual:
        assert actual in state.inspection_actual,state.inspection_actual


def create(taper=1.):
    bpy.ops.mesh.primitive_cube_add()
    o=bpy.context.active_object
    bm=bmesh.new()
    try:
        bm.from_mesh(o.data)
        top=next(f for f in bm.faces if all(v.co.z>.99 for v in f.verts))
        for v in bm.verts:
            x,y,z=v.co
            factor=taper if z>0 else 1.
            v.co=(1.4*x*factor,y*factor,.45*z)
        bmesh.ops.delete(bm,geom=[top],context="FACES_ONLY")
        bm.normal_update()
        bm.to_mesh(o.data)
    finally:
        bm.free()
    o.data.update()
    return o


def reverse(o):
    bm=bmesh.new()
    try:
        bm.from_mesh(o.data)
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.to_mesh(o.data)
    finally:
        bm.free()
    o.data.update()


assert guides.STEP_ROUTES["solidify_mismatch"].label=="Solidify"
initial=xp.profile().points
bpy.ops.bt.start_lesson(lesson_key="solidify_tray")
check(False,"低邊")
tray=create()
reverse(tray)
check(False,"法線方向")
reverse(tray)
check(True,"外向法線")
assert sc.bt_solidify_tray.target==tray
check(False,"即時 Solidify")
assert bpy.ops.object.modifier_add(type="SOLIDIFY")=={"FINISHED"}
m=tray.modifiers[-1]
m.thickness=.01
m.offset=-1
check(False,"太薄","取樣厚度")
m.thickness=.12
m.use_rim=False
check(False,"接合","Fill")
m.use_rim=True
m.use_rim_only=True
check(False,"接合","Only Rim")
m.use_rim_only=False
m.show_viewport=False
check(False,"視窗","螢幕）關")
m.show_viewport=True
tray.scale.x=1.8
check(False,"厚度差太大","取樣厚度")
tray.scale.x=1
check(True,"頂部仍開放")

# Flag changes are the learner's actions; lesson never moves a switch for them.
check(False,"故意","相機）開")
dg=bpy.context.evaluated_depsgraph_get()
before=tuple(tuple(v.co) for v in tray.evaluated_get(dg).data.vertices)
m.show_render=False
check(True,"渲染會跳過")
dg=bpy.context.evaluated_depsgraph_get()
assert before==tuple(tuple(v.co) for v in tray.evaluated_get(dg).data.vertices)
check(False,"恢復","相機）關")
m.show_viewport=False
check(False,"視窗","螢幕）關")
m.show_viewport=True
m.show_render=True
check(True,"開關都開啟")
assert sc.bt_solidify_tray.completed and len(tray.data.polygons)==5
assert xp.profile().points in (initial,initial+65)

# A tapered shell at a different location/orientation with centered thickness
# uses the same evidence and is not forced to copy the nominal sample.
bpy.ops.bt.reset_lesson()
bpy.ops.bt.start_lesson(lesson_key="solidify_tray")
alt=create(1.10)
alt.location=(6,-2,1)
alt.rotation_euler.z=radians(32)
alt.scale=(1.1,1.1,1.1)
check(True,"外向法線")
m2=alt.modifiers.new("Centered Solidify","SOLIDIFY")
m2.thickness=.13
m2.offset=0
m2.use_even_offset=True
m2.use_rim=True
bevel=alt.modifiers.new("Friendly edges","BEVEL")
bevel.width=.012
bevel.segments=2
check(True,"頂部仍開放")
m2.show_render=False
check(True,"渲染會跳過")
m2.show_render=True
check(True,"開關都開啟")
assert len(alt.data.polygons)==5 and sc.bt_solidify_tray.completed
assert xp.profile().points in (initial,initial+65)
out=os.environ.get("BT_QA_SOLIDIFY_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
print("BLENDER_TUTOR_V0250_SOLIDIFY_OK",bpy.app.version_string)
