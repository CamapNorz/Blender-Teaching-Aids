"""Actual Blender bridge operators, manual strips and mismatch regressions."""
from importlib import import_module
from math import cos, sin, tau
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
lessons=import_module(base+".lessons")
cat=import_module(base+".catalog")
sc=bpy.context.scene
state=sc.bt_bridge_duct


def model(o):
    bm=bmesh.from_edit_mesh(o.data)
    return (tuple((tuple(v.co),v.select) for v in bm.verts),
            tuple(tuple(tuple(v.co) for v in e.verts) for e in bm.edges),
            tuple(tuple(tuple(v.co) for v in f.verts) for f in bm.faces))


def check(o,passed,word):
    before=model(o)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if passed else {"CANCELLED"}),state.feedback
    assert word in state.feedback,state.feedback
    assert before==model(o)


def action_native(twist=0):
    assert bpy.ops.mesh.bridge_edge_loops(type="SINGLE",use_merge=False,
                                         number_cuts=0,twist_offset=twist)=={"FINISHED"}


assert cat.track_for("bridge_duct")=="REPAIR" and len(lessons.COURSE_ORDER)>=37
op=bpy.ops.mesh.bridge_edge_loops.get_rna_type()
assert op.name=="Bridge Edge Loops" and {"use_merge","twist_offset"}<=set(op.properties.keys())
if os.getenv("BT_QA_BRIDGE_REOPEN"):
    o=state.target
    assert state.step_index==1 and tuple(state.bridge_frame)[-1]==8 and o.name=="Duct user choice"
    bpy.context.view_layer.objects.active=o
    if bpy.context.mode=="OBJECT":
        bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    action_native()
    check(o,True,"兩端保持開口")
    print("BLENDER_TUTOR_V039_BRIDGE_REOPEN_OK")
else:
    bpy.ops.bt.start_lesson(lesson_key="table_basics")
    bpy.ops.bt.start_lesson(lesson_key="bridge_duct")
    bpy.ops.mesh.primitive_circle_add(vertices=8,radius=1,fill_type="NOTHING")
    o=bpy.context.object
    o.name="Duct user choice"
    bpy.ops.object.mode_set(mode="EDIT")
    check(o,False,"兩個各至少")
    bpy.ops.mesh.duplicate()
    bpy.ops.transform.translate(value=(0,0,2))
    bpy.ops.transform.resize(value=(.65,.65,.65))
    bpy.ops.mesh.select_mode(type="EDGE")
    bpy.ops.mesh.select_all(action="SELECT")
    check(o,True,"兩個開放截面")
    assert state.target==o and tuple(state.bridge_frame)[-1]==8
    check(o,False,"還沒有連成側壁")
    bpy.ops.object.mode_set(mode="OBJECT")
    original=o.data.copy()
    out=os.getenv("BT_QA_BRIDGE_SAVE")
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=out)
    bpy.ops.object.mode_set(mode="EDIT")
    action_native(1)
    check(o,False,"扭轉過多")
    assert float(state.inspection_actual.split("偏角 ")[1].split("°")[0])>=30, state.inspection_actual
    print("NATIVE_TWIST_DIAG",state.inspection_actual)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data=original.copy()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    action_native()
    check(o,True,"兩端保持開口")
    assert state.completed and sc.bt_lesson.started
    bpy.ops.bt.go_to_step(step_index=1)
    bm=bmesh.from_edit_mesh(o.data)
    ring=tuple(v for v in bm.verts if abs(v.co.z-2)<1e-4)
    from math import atan2
    cap=bm.faces.new(tuple(sorted(ring,key=lambda v:atan2(v.co.y,v.co.x))))
    bmesh.update_edit_mesh(o.data)
    check(o,False,"端蓋、破口")
    bmesh.ops.delete(bm,geom=[cap],context="FACES_ONLY")
    bmesh.update_edit_mesh(o.data)
    check(o,True,"兩端保持開口")
    bpy.ops.bt.go_to_step(step_index=1)
    flipped=next(iter(bm.faces))
    flipped.normal_flip()
    bmesh.update_edit_mesh(o.data)
    check(o,False,"一致的四邊面帶")
    flipped.normal_flip()
    bmesh.update_edit_mesh(o.data)
    bmesh.ops.delete(bm,geom=[next(iter(bm.faces))],context="FACES_ONLY")
    bmesh.update_edit_mesh(o.data)
    check(o,False,"端蓋、破口")

    # A manual three-station strip uses identical endpoint bounds and sane
    # correspondence without ever invoking Bridge Edge Loops for this mesh.
    bpy.ops.object.mode_set(mode="OBJECT")
    verts=[(r*cos(tau*i/8),r*sin(tau*i/8),z) for z,r in ((0,1),(1,.84),(2,.65)) for i in range(8)]
    faces=[(j*8+i,j*8+(i+1)%8,(j+1)*8+(i+1)%8,(j+1)*8+i) for j in range(2) for i in range(8)]
    manual=bpy.data.meshes.new("Independent manual topology")
    manual.from_pydata(verts,[],faces)
    o.data=manual
    bpy.ops.object.mode_set(mode="EDIT")
    check(o,True,"兩端保持開口")
    bpy.ops.bt.go_to_step(step_index=1)
    bm=bmesh.from_edit_mesh(o.data)
    for v in bm.verts:
        if v.co.z>1.9:
            v.co.z+=.25
    bmesh.update_edit_mesh(o.data)
    check(o,False,"端口大小或位置變了")
    print("BLENDER_TUTOR_V0390_BRIDGE_DUCT_OK",bpy.app.version_string)
