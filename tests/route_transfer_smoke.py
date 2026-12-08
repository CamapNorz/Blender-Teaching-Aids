"""All route briefs available without XP or progress; no model/lesson actions."""
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace as NS
import os,sys

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
m=import_module(base+".skill_map")
t=import_module(base+".route_transfer")
xp=import_module(base+".xp")
assert len(m.COURSE_ORDER)==56
assert tuple(t.BRIEFS)==tuple(m.GOALS)==("BEGINNER","GAME","PRINT","PROCEDURAL")
assert tuple(i[0] for i in m._ROUTE_ITEMS)==("ALL","BEGINNER","GAME","PRINT","PROCEDURAL")

class Layout:
    def __init__(self): self.labels=[];self.ops=[];self.props=[]
    def box(self): return self
    def row(self,**kw): return self
    def label(self,*,text,**kw): self.labels.append(text)
    def prop(self,*a,**kw): self.props.append(a)
    def prop_enum(self,*a,**kw): self.props.append(a)
    def operator(self,idname,**kw):
        item=NS(idname=idname);self.ops.append(item);return item

c=bpy.context
scene=c.scene
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"FINISHED"}
points=xp.profile().points
if base.startswith("bl_ext."):
    prefs=c.preferences.addons[base].preferences
    prefs.xp_enabled=False
    assert xp.profile().status=="disabled"
else:
    prefs=None

def state():
    return (
        scene.bt_active_lesson, scene.bt_lesson.step_index,
        tuple(scene.bt_lesson.step_done),scene.bt_lesson.completed,
        scene.bt_skill_scope,scene.bt_skill_filter,scene.bt_skill_page,
        bpy.data.filepath,tuple(o.as_pointer() for o in scene.objects),
    )

before=state()
wm=c.window_manager
xp_read=xp.profile
try:
    xp.profile=lambda: (_ for _ in ()).throw(AssertionError("optional card cannot read XP"))
    for route in t.BRIEFS:
        wm.bt_goal_route=route
        assert m.build_goal(scene,route).done==0
        nav=Layout()
        m.BT_PT_skill_map.draw(NS(layout=nav),NS(scene=scene,window_manager=wm))
        choices=[op for op in nav.ops if op.idname=="bt.route_transfer"]
        assert len(choices)==1 and choices[0].route==route
        layout=Layout()
        t.BT_OT_route_transfer.draw(NS(layout=layout,route=route,show_compare=False),c)
        assert not layout.ops # no grading, lesson-switch, export or file action
        assert "先自己試" in layout.labels and "可以自己留下的證據" in layout.labels
        assert "目視／量測對照（由你自己確認）" not in layout.labels
        assert any(field=="show_compare" for _,field in layout.props)
        confirmed=Layout()
        t.BT_OT_route_transfer.draw(NS(layout=confirmed,route=route,show_compare=True),c)
        assert "目視／量測對照（由你自己確認）" in confirmed.labels
        assert all(x in confirmed.labels for x in layout.labels)
        assert bpy.ops.bt.route_transfer(route=route,show_compare=True)=={"FINISHED"}
        assert wm.bt_goal_route==route and state()==before
    m._on_load(None)
    assert wm.bt_goal_route=="ALL" and state()==before
finally:
    xp.profile=xp_read
    if prefs: prefs.xp_enabled=True
assert xp.profile().points==points
print("BLENDER_TUTOR_V0750_ROUTE_TRANSFER_OK",bpy.app.version_string)
