"""Skill map separates scene flags from the verified Blender-profile record."""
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

m=importlib.import_module(base+".skill_map")
ui=importlib.import_module(base+".ui")
xp=importlib.import_module(base+".xp")
view_state=importlib.import_module(base+".properties")


class PopoverLog(LayoutLog):
    def popover(self,**kwargs):
        self.actions.append(NS(key="popover",**kwargs))


def panel(which, scene):
    layout=PopoverLog()
    which.draw(NS(layout=layout),NS(scene=scene,region=NS(width=430)))
    return layout


def lookup(state,key):
    return next(z for z in state.all_courses if z.key==key)


def score_scene():
    bpy.context.view_layer.update()
    assert bpy.ops.bt.check_step()=={"FINISHED"}


sc.bt_skill_scope="ALL"
empty=m.build(sc,xp.Profile())
assert len(empty.all_courses)==len(m.COURSE_ORDER) and empty.recommended.key=="warmup_dimensions"
assert len(empty.visible)==m.PAGE_SIZE and empty.pages==(len(m.COURSE_ORDER)+m.PAGE_SIZE-1)//m.PAGE_SIZE
assert empty.resume is None
xp_before=xp.profile().points
raw_button=panel(ui.BT_PT_lesson,sc)
assert any(x.key=="popover" and x.panel==m.PANEL_ID for x in raw_button.actions)
assert not sc.bt_lesson.started and xp.profile().points==xp_before

# An older .blend completion flag doesn't imply its XP achievement.
sc.bt_lesson.completed=True
sc.bt_lesson.started=True
assert lookup(m.build(sc,xp.Profile()),"table_basics").local=="DONE"
assert not lookup(m.build(sc,xp.Profile()),"table_basics").verified
# Points alone are never a provenance signal.
fake=xp.Profile("ok",9000,frozenset({xp.lesson_id("table_basics")}))
assert not lookup(m.build(sc,fake),"table_basics").verified
sc.bt_skill_filter="VERIFIED"
assert not m.build(sc,xp.Profile()).matches

# Generate genuine verified progress with the existing warmup operators.
bpy.ops.bt.start_lesson(lesson_key="warmup_dimensions")
bpy.ops.mesh.primitive_cube_add()
o=bpy.context.active_object
score_scene()
o.scale.z=.5
score_scene()
o.scale.z=1
for v in o.data.vertices:
    v.co.z*=.5
o.data.update()
score_scene()
profile=xp.profile()
assert xp.lesson_id("warmup_dimensions") in profile.keys
assert lookup(m.build(sc),"warmup_dimensions").verified and sc.bt_warmup_dimensions.completed
assert "本機" in "".join(panel(m.BT_PT_skill_map,sc).labels)

# Another real Blender scene has independent practice flags but the same profile.
origin=sc
sc=bpy.data.scenes.new("Other learning scene")
bpy.context.window.scene=sc
assert sc==bpy.context.scene
assert lookup(m.build(sc),"warmup_dimensions").verified
assert lookup(m.build(sc),"warmup_dimensions").local=="NEW"
sc.bt_skill_scope="ALL"
sc.bt_skill_filter="VERIFIED"
assert [x.key for x in m.build(sc).matches]==["warmup_dimensions"]
assert m.build(sc).recommended.key=="warmup_axes"
assert m.build(sc).resume is None

sc.bt_skill_filter="NEW"
assert "warmup_dimensions" in {x.key for x in m.build(sc).matches}
assert bpy.ops.bt.skill_page(direction=1)=={"FINISHED"} and sc.bt_skill_page==2
assert sc.bt_active_lesson=="table_basics" and not sc.bt_lesson.started
sc.bt_skill_filter="DOING"
assert sc.bt_skill_page==1 and not m.build(sc).matches
bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
assert [x.key for x in m.build(sc).matches]==["mesh_basics"]
assert m.build(sc).resume.key=="mesh_basics"
# Browsing the capstone does not replace the active beginner lesson.
sc.bt_catalog_track="CAPSTONE"
sc.bt_skill_scope="TRACK"
state=m.build(sc)
assert sc.bt_active_lesson=="mesh_basics" and state.resume.key=="mesh_basics"
assert state.recommended.key=="organizer_form" and not state.matches
sc.bt_skill_filter="ALL"
assert any(x.key=="transfer_shelf" for x in m.build(sc).matches)
assert any(x.lesson_key=="transfer_shelf" for x in panel(m.BT_PT_skill_map,sc).actions
           if x.key=="bt.start_lesson")
bpy.ops.bt.start_lesson(lesson_key="transfer_shelf")
assert sc.bt_transfer_shelf.started and sc.bt_active_lesson=="transfer_shelf"
assert m.build(sc).resume.key=="transfer_shelf"

sc.bt_skill_scope="ALL"
sc.bt_skill_filter="VERIFIED"
if base.startswith("bl_ext."):
    prefs=bpy.context.preferences.addons[base].preferences
    prefs.xp_enabled=False
    state=m.build(sc)
    assert state.profile_status=="disabled" and state.ignore_filter and not any(c.verified for c in state.all_courses)
    assert state.resume.key=="transfer_shelf"
    assert "本機驗證目前不適用" in "".join(panel(m.BT_PT_skill_map,sc).labels)
    prefs.xp_enabled=True
    assert lookup(m.build(sc),"warmup_dimensions").verified
else:
    disabled=m.build(sc,xp.Profile("disabled",9999,profile.keys))
    assert disabled.ignore_filter and not any(c.verified for c in disabled.all_courses)

# Save a specific browse state, but only to an explicitly named QA fixture.
sc.bt_skill_filter="ALL"
sc.bt_skill_scope="ALL"
bpy.ops.bt.skill_page(direction=1)
assert sc.bt_skill_page==2
assert sc.bt_transfer_shelf.started and sc.bt_active_lesson=="transfer_shelf"
assert origin.bt_warmup_dimensions.completed
out=os.environ.get("BT_QA_MAP_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
print("BLENDER_TUTOR_V0230_SKILL_MAP_OK",bpy.app.version_string)
