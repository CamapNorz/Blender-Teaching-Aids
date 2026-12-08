"""User-entry operator tests for hard-surface Bevel and Subdivision."""
import importlib
import os
import sys
from pathlib import Path
import bpy

base = os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base = "blender_tutor"
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
sc=bpy.context.scene


def check(ok=True,word=None):
    o=bpy.context.active_object
    before=(len(o.data.vertices),len(o.data.polygons),tuple(o.scale),tuple(m.name for m in o.modifiers))
    status=bpy.ops.bt.check_step()
    feedback=props.lesson_state(sc).feedback
    assert status==({"FINISHED"} if ok else {"CANCELLED"}),feedback
    if word:
        assert word in feedback,feedback
    assert before==(len(o.data.vertices),len(o.data.polygons),tuple(o.scale),tuple(m.name for m in o.modifiers))


def begin(key):
    bpy.ops.mesh.primitive_cube_add()
    o=bpy.context.active_object
    bpy.ops.bt.start_lesson(lesson_key=key)
    check()
    return o


o=begin("bevel_block")
check(False,"物件模式")
o.scale.x=2
check(True,"拉長")
check(False,"套用")
o.scale.x=1
check(False,"外形")
o.scale.x=2
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
check(True,"4 × 2 × 2")
check(False,"Bevel Modifier")
m=o.modifiers.new("Practice Bevel","BEVEL")
m.width=.12
m.segments=1
check(False,"Segments")
m.segments=3
m.limit_method="ANGLE"
m.angle_limit=2
check(False,"尖角")
m.angle_limit=.52
check(True,"倒角通過")
assert sc.bt_bevel_block.completed and len(o.data.polygons)==6

c=begin("subdivision")
check(False,"Subdivision Surface")
m=c.modifiers.new("Practice Subdivision","SUBSURF")
m.levels=2
m.subdivision_type="SIMPLE"
check(False,"Catmull-Clark")
m.subdivision_type="CATMULL_CLARK"
m.levels=1
check(False,"Viewport Levels")
m.levels=2
check(True,"圓化")
check(False,"還只有 8 點")

def bevel_cage(width):
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="EDGE")
    bpy.ops.mesh.select_all(action="SELECT")
    assert bpy.ops.mesh.bevel(offset=width,segments=1,affect="EDGES")=={"FINISHED"}
    check(False,"物件模式")
    bpy.ops.object.mode_set(mode="OBJECT")

saved=c.data.copy()
bevel_cage(.35)
check(False,"寬 0.10")
c.data=saved
bevel_cage(.10)
check(True,"支撐邊通過")
assert sc.bt_subdivision.completed and sc.bt_bevel_block.completed
assert len(c.data.vertices)==24 and len(c.data.polygons)==26 and c.modifiers[0]==m
path=os.environ.get("BT_QA_SAVE")
if path:
    bpy.ops.wm.save_as_mainfile(filepath=path)
bpy.ops.bt.reset_lesson()
assert not sc.bt_subdivision.started and sc.bt_bevel_block.completed
assert c.modifiers[0]==m and len(c.data.vertices)==24
print("BLENDER_TUTOR_V050_SURFACE_OK",bpy.app.version_string)
