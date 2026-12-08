"""Exercise real transient RNA, bilingual matching and sidebar wiring."""
from importlib import import_module
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
m=import_module(base+".lesson_search")
ui=import_module(base+".ui")
xp=import_module(base+".xp")
course=import_module(base+".lessons").COURSE_ORDER
assert set(m.ALIASES)==set(course) and len(course)>=40
assert m.results("桌腳")==("table_basics",)
assert m.results("ＭｉＲＲＯＲ")==m.results("鏡像")==("mirror",)
assert m.results("uv atlas")==("uv_shared_atlas",)
assert m.results("UV density")==("uv_shared_atlas",)
assert m.results("overlays")==m.results("疊加")
assert m.results("overlays")[0]=="mesh_basics" and "mesh_repair" in m.results("overlays")
assert m.results("knife")==("knife_score_panel",)
assert m.results("Bézier")==m.results("bezier")==("curve_cable",)
assert not m.results("ZXYZZY") and not m.results("　")
assert "table_basics" not in m.results("相機")

sc=bpy.context.scene
wm=bpy.context.window_manager
bpy.ops.bt.start_lesson(lesson_key="table_basics")
state=sc.bt_lesson
state.step_index=3
state.step_done[0]=True
points=xp.profile().points


class Layout:
    def __init__(self):
        self.log=[]
    def box(self):
        return self
    def row(self,**kw):
        return self
    def prop(self,obj,prop,**kw):
        self.log.append(("PROP",prop))
    def label(self,text,**kw):
        self.log.append(("LABEL",text))
    def operator(self,key,**kw):
        result=SimpleNamespace()
        self.log.append((key,result))
        return result


def draw(q):
    wm.bt_lesson_search=q
    layout=Layout()
    active=ui._draw_lesson_search(layout,bpy.context,"table_basics",state,18)
    assert bool(q)==active and layout.log[1]==("PROP","bt_lesson_search")
    assert sc.bt_active_lesson=="table_basics" and state.step_index==3 and state.step_done[0] and xp.profile().points==points
    return layout.log


draw("")
log=draw("Mirror")
assert [x.lesson_key for k,x in log if k=="bt.start_lesson"]==["mirror"]
assert any(k=="LABEL" and "網格修復與鏡射" in x for k,x in log)
log=draw("課")
assert len([k for k,_ in log if k=="bt.start_lesson"])==6
log=draw("ZXYZZY")
assert not any(k=="bt.start_lesson" for k,x in log)
assert any(k=="LABEL" and "找不到" in x for k,x in log)
draw("")
wm.bt_lesson_search="Mirror"
assert bpy.ops.bt.start_lesson(lesson_key="mirror")=={"FINISHED"}
assert not wm.bt_lesson_search and sc.bt_active_lesson=="mirror" and state.step_index==3
assert xp.profile().points==points

path=os.getenv("BT_QA_SEARCH_SAVE")
if path:
    wm.bt_lesson_search="do-not-retain"
    assert bpy.ops.wm.save_as_mainfile(filepath=path)=={"FINISHED"}
    wm.bt_lesson_search="must-be-cleared"
    assert bpy.ops.wm.open_mainfile(filepath=path)=={"FINISHED"}
    assert not bpy.context.window_manager.bt_lesson_search
    assert bpy.context.scene.bt_active_lesson=="mirror" and bpy.context.scene.bt_lesson.step_index==3
print("BLENDER_TUTOR_V0430_LESSON_SEARCH_OK",bpy.app.version_string)
