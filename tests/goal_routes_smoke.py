"""Curated navigation is never an XP gate or an automatic course switch."""
from importlib import import_module
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
m=import_module(base+".skill_map")
xp=import_module(base+".xp")
c=bpy.context
s=c.scene
wm=c.window_manager
assert len(m.COURSE_ORDER)==54
assert len(m.GOALS)==4 and len({p[0] for p in m.GOALS.values()})==4
for _,_,keys in m.GOALS.values():
    assert 4<=len(keys)<=7 and len(set(keys))==len(keys) and set(keys)<=set(m.COURSE_ORDER)
    assert len({m.track_for(k) for k in keys})>=2


class Layout:
    def __init__(self): self.fields=[]; self.actions=[]; self.labels=[]
    def box(self): return self
    def row(self,**kwargs): return self
    def label(self,**kw): self.labels.append(kw["text"])
    def prop(self,owner,field,**kw): self.fields.append((owner,field))
    def prop_enum(self,owner,field,value,**kw): self.fields.append((owner,field,value))
    def operator(self,key,**kw):
        op=NS(key=key,text=kw.get("text",""))
        self.actions.append(op)
        return op


def draw(scene):
    layout=Layout()
    m.BT_PT_skill_map.draw(NS(layout=layout),NS(scene=scene,window_manager=c.window_manager))
    return layout


s.bt_skill_scope="ALL"
s.bt_skill_filter="DONE"
s.bt_skill_page=3
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"FINISHED"}
s.bt_lesson.step_index=1
xp_before=xp.profile().points
before=(s.bt_skill_scope,s.bt_skill_filter,s.bt_skill_page,s.bt_active_lesson,s.bt_lesson.step_index)
# A real scene completion may not have a local XP record, and vice versa.
s.bt_warmup_dimensions.started=True
s.bt_warmup_dimensions.completed=True
for i in range(len(m.LESSONS["warmup_dimensions"]["steps"])): s.bt_warmup_dimensions.step_done[i]=True
s.bt_lesson.started=True
wm.bt_goal_route="BEGINNER"
g=m.build_goal(s,"BEGINNER")
assert g.done==1 and g.next_course.key=="warmup_axes" and g.current=="table_basics"
assert any(t.local=="DOING" and t.key=="table_basics" for t in g.courses)
prefs=None
if base.startswith("bl_ext."):
    prefs=c.preferences.addons[base].preferences
    prefs.xp_enabled=False
    assert xp.profile().status=="disabled"
# In a route, no profile read is performed at all.
old=xp.profile
try:
    xp.profile=lambda: (_ for _ in ()).throw(AssertionError("Goal view must not read XP"))
    for key in m.GOALS:
        wm.bt_goal_route=key
        layout=draw(s)
        assert (wm,m.ROUTE_PROP,"ALL") in layout.fields
        assert any("本場景" in line for line in layout.labels)
        buttons=[x.lesson_key for x in layout.actions if x.key=="bt.start_lesson"]
        assert buttons[1:]==list(m.GOALS[key][2])
    wm.bt_goal_route="BEGINNER"
    assert any("目前課程" in x for x in draw(s).labels)
finally:
    xp.profile=old
wm.bt_goal_route="ALL"
assert (s.bt_skill_scope,s.bt_skill_filter,s.bt_skill_page,s.bt_active_lesson,s.bt_lesson.step_index)==before
assert (s,"bt_skill_filter") in draw(s).fields
if prefs: prefs.xp_enabled=True
assert xp.profile().points==xp_before

# A different active scene uses its own progress even in the same Goal view.
second=bpy.data.scenes.new("Independent classroom")
c.window.scene=second
wm.bt_goal_route="BEGINNER"
assert m.build_goal(second,"BEGINNER").next_course.key=="warmup_dimensions"
c.window.scene=s
assert m.build_goal(s,"BEGINNER").next_course.key=="warmup_axes"
for course in m.build_goal(s,"BEGINNER").courses:
    st=m.lesson_state(s,course.key)
    st.started=True; st.completed=True
assert m.build_goal(s,"BEGINNER").next_course is None and m.build_goal(s,"BEGINNER").done==6
assert any("路線已完成" in x for x in draw(s).labels)
f=os.environ.get("BT_QA_GOAL_SAVE")
if f:
    bpy.ops.wm.save_as_mainfile(filepath=f)
    assert bpy.ops.wm.open_mainfile(filepath=f)=={"FINISHED"}
    assert c.window_manager.bt_goal_route=="ALL"
    s=c.scene
    assert (s.bt_skill_scope,s.bt_skill_filter,s.bt_skill_page,s.bt_active_lesson,s.bt_lesson.step_index)==before
    assert m.build_goal(s,"BEGINNER").done==6
else:
    m._on_load(None)
    assert wm.bt_goal_route=="ALL"
print("BLENDER_TUTOR_V0630_GOAL_ROUTES_OK",bpy.app.version_string)
