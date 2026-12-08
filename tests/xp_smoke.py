"""Verify profile XP through the native coach operator, not progress flags."""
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

class LayoutLog:
    def __init__(self):
        self.labels=[]
        self.actions=[]
        self.fields=[]
    def box(self):
        return self
    def row(self,*args,**kw):
        return self
    def column(self,*args,**kw):
        return self
    def separator(self):
        pass
    def progress(self,**kw):
        pass
    def label(self,**kw):
        self.labels.append(kw["text"])
    def prop(self,obj,key,**kw):
        self.fields.append(key)
    def operator(self,key,**kw):
        info=NS(key=key,text=kw.get("text"))
        self.actions.append(info)
        return info


from types import SimpleNamespace as NS

xp=importlib.import_module(base+".xp")
ui=importlib.import_module(base+".ui")
lessons=importlib.import_module(base+".lessons")

# Stable IDs are unique within every course even when UI sort/labels change.
for key,lesson in lessons.LESSONS.items():
    ids=[xp.step_id(key,step.validator) for step in lesson["steps"]]
    verify=[i for i in ids if i]
    assert len(set(verify))==len(verify),key


def panel():
    lay=LayoutLog()
    ui.BT_PT_lesson.draw(NS(layout=lay), NS(scene=bpy.context.scene,region=NS(width=410)))
    return "".join(lay.labels)


def check(ok, points, token=None):
    bpy.context.view_layer.update()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"})
    assert xp.profile().points==points
    scene=bpy.context.scene
    feedback=props.lesson_state(scene).feedback
    assert " XP" not in feedback, ".blend must not store learner XP"
    msg=xp.recent_notice(scene,props.lesson_id(scene))
    if token:
        assert token in msg,msg
    return msg


def fresh_block(key):
    bpy.ops.mesh.primitive_cube_add(location=(0,0,0))
    obj=bpy.context.active_object
    if key=="warmup_axes":
        for v in obj.data.vertices:
            v.co.y *= .5
            v.co.z *= .5
        obj.data.update()
    bpy.ops.bt.start_lesson(lesson_key=key)
    return obj


assert xp.profile().points==0 and "等級 1" in panel()
assert not xp._database().exists(), "Drawing created a ledger"
bpy.ops.bt.start_lesson(lesson_key="table_basics")
check(True,0)  # Welcome is not a scored exercise.
assert bpy.ops.bt.show_hint()=={"FINISHED"}
check(False,0)
assert not xp._database().exists(), "Hints or failed validation wrote XP"

bpy.ops.bt.start_lesson(lesson_key="warmup_dimensions")
bpy.ops.mesh.primitive_plane_add()
check(False,0)
obj=fresh_block("warmup_dimensions")
check(True,10,"+10 XP")
assert "10 XP" in panel()
bpy.ops.bt.show_hint()
assert xp.profile().points==10
obj.scale.z=.5
check(True,20,"+10 XP")
obj.scale.z=1
for v in obj.data.vertices:
    v.co.z *= .5
obj.data.update()
check(True,55,"+35 XP（含完課獎勵）")
assert "+35 XP" not in check(True,55)
assert "本課已領完課 XP" in panel()
assert bpy.ops.bt.reset_lesson()=={"FINISHED"}
assert xp.profile().points==55

# Model and progress can be reset or opened in a new .blend, but XP is profile-level.
if os.environ.get("BT_XP_ALTERNATE"):
    file=os.environ["BT_XP_ALTERNATE"]
    bpy.ops.wm.save_as_mainfile(filepath=file)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.context.scene,"bt_warmup_dimensions"):
        bpy.ops.preferences.addon_enable(module=base)
    assert xp.profile().points==55
    fresh_block("warmup_dimensions")
    assert "+10 XP" not in check(True,55)

# Progress flags are not evidence. One real B check earns only its own step,
# not all the XP or completion bonus described by the fake old flags.
fresh_block("warmup_axes")
s=bpy.context.scene.bt_warmup_axes
s.completed=True
for i in range(5):
    s.step_done[i]=True
assert xp.lesson_id("warmup_axes") not in xp.profile().keys
check(True,65,"+10 XP")
assert xp.lesson_id("warmup_axes") not in xp.profile().keys

if base.startswith("bl_ext."):
    prefs=bpy.context.preferences.addons[base].preferences
    prefs.xp_enabled=False
    assert xp.profile().status=="disabled" and "距下一級" not in panel()
    bpy.ops.bt.reset_lesson()
    fresh_block("warmup_axes")
    assert "XP" not in check(True,0)
    prefs.xp_enabled=True
    assert xp.profile().points==65

# Simulate an unavailable storage path without confusing math learning.
saved=xp._database
def unavailable(create=False):
    raise PermissionError("controlled QA fixture: read-only path")
xp._database=unavailable
obj=fresh_block("warmup_axes")
bpy.ops.bt.go_to_step(step_index=0)
check(True,0,"課程仍通過")
assert props.lesson_state(bpy.context.scene).step_index==1
xp._database=saved
xp._CACHE=None
assert xp.profile().points==65
print("BLENDER_TUTOR_V0160_XP_OK",bpy.app.version_string)
