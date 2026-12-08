"""Fresh project, actual scene/mode/search actions and native save/reopen."""
from importlib import import_module
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
practice=import_module(base+".practice_scene")
search=import_module(base+".lesson_search")
ui=import_module(base+".ui")
cx=bpy.context
win=cx.window
source=win.scene
wm=cx.window_manager
project=cx.active_object
project.name="Unsaved original mesh"
project.data.vertices[0].co.x=-1.457
work=source.view_layers.new("Learner alternate layer")
win.view_layer=work
work.objects.active=project
project.select_set(True,view_layer=work)
camera=source.objects.get("Camera")
assert camera
source.view_layers[0].objects.active=camera
assert not source.bt_lesson.started
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert source.bt_lesson.step_index==1
wm.bt_lesson_search="Mirror"
assert search.results(wm.bt_lesson_search)==("mirror",)
assert source.bt_active_lesson=="table_basics"
assert bpy.ops.bt.start_lesson(lesson_key="mirror")=={"FINISHED"}
assert not wm.bt_lesson_search and source.bt_lesson.step_index==1

class Layout:
    def __init__(self): self.log=[]
    def label(self,text,**kw): self.log.append(("label",text))
    def operator(self,key,**kw):
        self.log.append((key,kw.get("text","")))
        return NS()
    def prop(self,*a,**kw): pass
    def progress(self,**kw): pass
    def separator(self): pass
    def box(self): return self
    def row(self,**kw): return self
    def column(self,**kw): return self

confirm={}
def ask(op,event,**kw):
    confirm.update(kw)
    return {"RUNNING_MODAL"}
proxy=NS(window=win,scene=source,mode="OBJECT",window_manager=NS(invoke_confirm=ask))
assert practice.BT_OT_open_practice_scene.invoke(NS(),proxy,None)=={"RUNNING_MODAL"}
assert win.scene==source and not practice.related_practices(source)
assert all(k in confirm["message"] for k in (".blend","課程進度","XP","不會自動存檔"))
wm.bt_lesson_search="Knife"
bpy.ops.object.mode_set(mode="EDIT")
assert bpy.ops.bt.open_practice_scene()=={"CANCELLED"}
assert cx.mode=="EDIT_MESH" and cx.active_object==project and wm.bt_lesson_search=="Knife"
bpy.ops.object.mode_set(mode="OBJECT")
filepath=bpy.data.filepath
assert bpy.ops.bt.open_practice_scene()=={"FINISHED"}
fresh=win.scene
assert not wm.bt_lesson_search and fresh!=source and bpy.data.filepath==filepath
assert fresh.bt_practice_source_layer==work.name
assert cx.active_object!=project and cx.active_object.data!=project.data
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert fresh.bt_lesson.step_index==1 and source.bt_active_lesson=="mirror"
assert fresh.bt_lesson.started and not import_module(base+".properties").lesson_state(fresh,"mirror").started

layout=Layout()
ui.BT_PT_lesson.draw(NS(layout=layout),NS(scene=fresh,region=NS(width=440),window_manager=wm,mode=cx.mode))
badge=next(i for i,(key,txt) in enumerate(layout.log) if key=="label" and "在練習場景檢查" in txt)
grade=next(i for i,(key,_) in enumerate(layout.log) if key=="bt.check_step")
back=next(i for i,(key,_) in enumerate(layout.log) if key=="bt.return_from_practice")
assert badge<grade<back

bpy.ops.object.mode_set(mode="EDIT")
layout=Layout()
ui._draw_practice(layout,cx,36)
assert any(key=="label" and "Object Mode" in txt for key,txt in layout.log)
assert bpy.ops.bt.return_from_practice()=={"CANCELLED"} and cx.mode=="EDIT_MESH"
bpy.ops.object.mode_set(mode="OBJECT")
assert bpy.ops.bt.return_from_practice()=={"FINISHED"}
assert win.scene==source and win.view_layer==work and cx.active_object==project and project.select_get(view_layer=work)
assert source.bt_active_lesson=="mirror" and source.bt_lesson.step_index==1

# Enter from another original view layer; this entry, not the first, is restored.
win.view_layer=source.view_layers[0]
assert bpy.ops.bt.open_practice_scene()=={"FINISHED"} and win.scene==fresh
assert fresh.bt_practice_source_layer==source.view_layers[0].name
assert bpy.ops.bt.return_from_practice()=={"FINISHED"} and cx.active_object==camera
win.view_layer=work
assert bpy.ops.bt.open_practice_scene()=={"FINISHED"}
fixture=os.getenv("BT_QA_RECOVERY_SAVE")
if fixture:
    # Explicit write/reopen in fixture only. The extension performs neither.
    assert bpy.ops.wm.save_as_mainfile(filepath=fixture)=={"FINISHED"}
    assert bpy.ops.wm.open_mainfile(filepath=fixture)=={"FINISHED"}
    win=cx.window
    fresh=win.scene
    source=fresh.bt_practice_source
    assert fresh.bt_is_practice_scene and fresh.bt_lesson.step_index==1
    assert source.bt_active_lesson=="mirror" and source.bt_lesson.step_index==1
    assert bpy.ops.bt.return_from_practice()=={"FINISHED"}
    assert win.scene==source and win.view_layer.name=="Learner alternate layer"
    assert cx.active_object.name=="Unsaved original mesh" and abs(cx.active_object.data.vertices[0].co.x+1.457)<1e-6
    assert bpy.ops.bt.open_practice_scene()=={"FINISHED"}

# Renamed/deleted layer: recover the scene itself; don't fake a matching layer.
previous=fresh.bt_practice_source_layer
source.view_layers[previous].name="Renamed while practicing"
assert bpy.ops.bt.return_from_practice()=={"FINISHED"} and win.scene==source
assert bpy.ops.bt.open_practice_scene()=={"FINISHED"}
fresh.property_unset("bt_practice_source_layer") # mimic a practice made in <=0.56
assert not fresh.bt_practice_source_layer
assert bpy.ops.bt.return_from_practice()=={"FINISHED"} and win.scene==source
print("BLENDER_TUTOR_V0570_PRACTICE_RECOVERY_OK",bpy.app.version_string)
