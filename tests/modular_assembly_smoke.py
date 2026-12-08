"""Actual parenting, linked data, grouping and save/reopen through Blender."""
from importlib import import_module
from math import radians
import os
from pathlib import Path
import sys

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
lessons=import_module(base+".lessons")
catalog=import_module(base+".catalog")
sc=bpy.context.scene


def select(active,*others):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (*others,active):
        o.select_set(True)
    bpy.context.view_layer.objects.active=active


def cube(name,loc,dims):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o=bpy.context.object
    o.name=name
    o.dimensions=dims
    bpy.context.view_layer.update()
    return o


def snapshot():
    return tuple((o.name,tuple(o.matrix_world.translation),o.parent,o.data,
                  tuple(sorted(c.name for c in o.users_collection)),o.select_get())
                 for o in sc.objects)


def check(ok,word):
    bpy.context.view_layer.update()
    prior=snapshot()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),sc.bt_modular_assembly.feedback
    assert word in sc.bt_modular_assembly.feedback,sc.bt_modular_assembly.feedback
    assert snapshot()==prior


def checkpoint():
    if os.getenv("BT_QA_ASSEMBLY_SAVE"):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["BT_QA_ASSEMBLY_SAVE"])


assert len(lessons.COURSE_ORDER)==31 and catalog.track_for("modular_assembly")=="PANEL"
state=sc.bt_modular_assembly
if os.getenv("BT_QA_ASSEMBLY_REOPEN"):
    assert state.step_index==1 and len(state.assembly_items)==4
    base_obj,left,center,right=(item.object for item in state.assembly_items)
    assert left.name=="Renamed original bay" and left.data==right.data and center.data!=left.data
    select(base_obj,left,center,right)
    bpy.ops.object.parent_set(type="OBJECT",keep_transform=True)
    check(True,"原始擺位保留")
    print("BLENDER_TUTOR_V032_ASSEMBLY_REOPEN_OK")
else:
    bpy.ops.bt.start_lesson(lesson_key="table_basics")
    bpy.ops.bt.start_lesson(lesson_key="modular_assembly")
    tray=cube("A17",(4,-2,.19),(6,2.4,.3))
    tray.rotation_euler.z=radians(26)
    bpy.context.view_layer.update()
    axis=tray.matrix_world.to_3x3().col[0].normalized()
    left=cube("X43",tray.location-axis*1.55,(.9,1.3,.64))
    left.location.z=.66
    left.rotation_euler.z=radians(26)
    bpy.context.view_layer.update()
    bpy.ops.object.duplicate(linked=True)
    right=bpy.context.object
    right.name="R"
    right.location+=axis*3.1
    bpy.context.view_layer.update()
    bpy.ops.object.duplicate(linked=False)
    center=bpy.context.object
    center.name="M"
    center.location-=axis*1.55
    bpy.context.view_layer.update()

    select(tray,right,left)
    check(False,"選 4 件")
    select(tray,right,left,center)
    right.location.z+=.25
    check(False,"沒有坐在")
    right.location.z-=.25
    check(True,"已記錄")
    assert state.target==tray and len(state.assembly_items)==4
    assert tuple(item.object for item in state.assembly_items)==(tray,left,center,right)
    left.name="Renamed original bay"
    checkpoint()
    check(False,"直接以底座")
    for o in (left,center,right):
        o.parent=tray
    check(False,"擺位或朝向變了")
    assert "偏移" in state.inspection_actual
    for o in (left,center,right):
        o.parent=None
    bpy.context.view_layer.update()
    bpy.ops.object.parent_set(type="OBJECT",keep_transform=True)
    check(True,"原始擺位保留")

    saved=right.data
    right.data=right.data.copy()
    select(tray)
    check(False,"沒有共用")
    right.data=saved
    original=center.data
    center.data=left.data
    check(False,"仍與組內")
    center.data=original
    tray.location.x+=1.5
    tray.rotation_euler.z+=.25
    check(True,"在這組中獨立")
    check(False,"專用集合")
    group=bpy.data.collections.new("3 bay kit")
    sub=bpy.data.collections.new("Optional child group")
    sc.collection.children.link(group)
    group.children.link(sub)
    for o in (tray,center):
        group.objects.link(o)
    for o in (left,right):
        sub.objects.link(o)
    camera=next(o for o in sc.objects if o.type=="CAMERA")
    sub.objects.link(camera)
    check(False,"專用集合")
    assert "其他 1 件" in state.inspection_actual
    sub.objects.unlink(camera)
    check(True,"只有底座")
    assert state.completed and sc.bt_lesson.started
    before=snapshot()
    bpy.ops.bt.reset_lesson()
    assert not state.assembly_items and state.target is None and snapshot()==before
    print("BLENDER_TUTOR_V0320_MODULAR_ASSEMBLY_OK",bpy.app.version_string)
