"""Full repair/Mirror flows through the exact sidebar operators."""
import importlib
import os
import sys
from pathlib import Path

import bmesh
import bpy

base = os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
sc=bpy.context.scene


def check(want=True,word=None):
    s=props.lesson_state(sc)
    o=s.target
    points=lambda: tuple(tuple(v.co) for v in (bmesh.from_edit_mesh(o.data).verts if o.mode=="EDIT" else o.data.vertices))
    old=points() if o else None
    assert bpy.ops.bt.check_step()==({"FINISHED"} if want else {"CANCELLED"}),s.feedback
    if word:
        assert word in s.feedback,s.feedback
    if old is not None:
        assert old==points()


def begin(key):
    if bpy.context.mode!="OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.mesh.primitive_cube_add()
    o=bpy.context.active_object
    bpy.ops.bt.start_lesson(lesson_key=key)
    check()
    bpy.ops.object.mode_set(mode="EDIT")
    return o,bmesh.from_edit_mesh(o.data)


def update(bm,o):
    bm.normal_update()
    bmesh.update_edit_mesh(o.data)


o,bm=begin("mesh_repair")
check(False,"重疊")
diagonal=bm.faces.new([bm.verts.new(co) for co in ((-1,-1,-1),(-1,-1,1),(1,1,1),(1,1,-1))])
update(bm,o)
check(False,"沒有蓋在")
bmesh.ops.delete(bm,geom=list(diagonal.verts),context="VERTS")
update(bm,o)
sc.tool_settings.mesh_select_mode=(False,False,True)
bm.select_mode={"FACE"}
for items in (bm.faces,bm.edges,bm.verts):
    for e in items:
        e.select=False
next(iter(bm.faces)).select_set(True)
bm.select_flush_mode()
update(bm,o)
bpy.ops.mesh.duplicate()
check(True,"複製面")
check(False,"合併")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=.0001)
check()
check(False,"0 個")
next(iter(bm.faces)).normal_flip()
update(bm,o)
check()
check(False,"面方向還不一致")
assert "1／6" in sc.bt_mesh_repair.inspection_actual
for f in bm.faces:
    if f.normal.dot(f.calc_center_median())>0:
        f.normal_flip()
update(bm,o)
check(False,"六個面都朝內")
assert "6／6" in sc.bt_mesh_repair.inspection_actual
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
check(True,"修復通過")

o,bm=begin("mirror")
check(False)
for v in bm.verts:
    v.co.x=v.co.x*.5+.5
update(bm,o)
check()
check(False,"隔板仍在")
checks=importlib.import_module(base+".repair_mirror_checks")
wrong=bm.copy()
wrong_seam=next(f for f in wrong.faces if all(v.co.x>.99 for v in f.verts))
bmesh.ops.delete(wrong,geom=[wrong_seam],context="FACES_ONLY")
assert not checks._half(wrong,True)
wrong.free()
seam=next(f for f in bm.faces if all(abs(v.co.x)<.001 for v in f.verts))
bmesh.ops.delete(bm,geom=[seam],context="FACES_ONLY")
update(bm,o)
check()
check(False,"物件模式")
bpy.ops.object.mode_set(mode="OBJECT")
check(False,"Mirror")
m=o.modifiers.new("Practice Mirror","MIRROR")
m.use_axis=(False,True,False)
check(False,"只勾 X")
m.use_axis=(True,False,False)
m.use_mirror_merge=False
check(False,"Merge")
m.use_mirror_merge=True
wrong_m=o.modifiers.new("Extra geometry","SUBSURF")
check(False,"應封閉")
o.modifiers.remove(wrong_m)
check(True,"中線已接合")
assert sc.bt_mirror.completed and sc.bt_mesh_repair.completed
assert len(o.data.vertices)==8 and len(o.data.polygons)==5 and len(o.modifiers)==1
out=os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
bpy.ops.bt.reset_lesson()
assert len(o.data.vertices)==8 and len(o.modifiers)==1
assert not sc.bt_mirror.started and sc.bt_mesh_repair.completed
print("BLENDER_TUTOR_V040_COURSES_OK",bpy.app.version_string)
