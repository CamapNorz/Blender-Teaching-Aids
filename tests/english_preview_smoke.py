from importlib import import_module
from types import SimpleNamespace as NS
import os,re,bpy

base=os.environ["BT_INSTALLED_MODULE"]
loc,lessons,ui,xp=[import_module(base+"."+key) for key in ("localization","lessons","ui","xp")]
prefs=loc.preferences()
assert prefs.coach_language=="ZH_HANT"
initial_locale=bpy.context.preferences.view.language
scene=bpy.context.scene
prefs.coach_language="EN"
assert len(loc.preview_keys())==5 and len(lessons.COURSE_ORDER)==56
count=0
for key in loc.preview_keys():
    for i,step in enumerate(lessons.get_steps(key)):
        en=loc.display_step(scene,key,i,step)
        count+=1
        assert en.validator==step.validator and len(en.hints)==len(step.hints)
        for text in (en.title,en.goal,*en.instructions,*en.shortcuts,*en.hints):
            assert not re.search(r"[\u3400-\u9fff]",text),(key,i,text)
assert count==25
class Layout:
    def __init__(self): self.labels=[]
    def __getattr__(self,name): return lambda *a,**kw:self
    def label(self,*,text,**kw): self.labels.append(text)
    def progress(self,*,text,**kw): self.labels.append(text)
    def operator(self,key,**kw): self.labels.append(kw.get("text",""));return NS()
def draw():
    layout=Layout()
    ui.BT_PT_lesson.draw(NS(layout=layout),NS(scene=scene,region=NS(width=420),preferences=bpy.context.preferences))
    return " ".join(layout.labels)
assert "Course Catalogue" in draw()
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"CANCELLED"}
assert "The selected object is not wide and thin" in draw(),draw()
assert "Measured: Cube: Dimensions 2.00" in draw(),draw()
assert bpy.ops.bt.show_hint()=={"FINISHED"}
assert "Dimensions" in draw()
o=bpy.context.object;o.dimensions=(6,3.2,.30);o.location.z=2.15
bpy.context.view_layer.update()
assert bpy.ops.bt.check_step()=={"FINISHED"}
s=scene.bt_lesson
before=(scene.bt_active_lesson,s.step_index,tuple(s.step_done),xp.profile().points)
prefs.coach_language="ZH_HANT"
assert "低多邊形桌子" in draw()
assert before==(scene.bt_active_lesson,s.step_index,tuple(s.step_done),xp.profile().points)
assert bpy.context.preferences.view.language==initial_locale
assert bpy.ops.bt.start_lesson(lesson_key="reference_stand")=={"FINISHED"}
prefs.coach_language="EN"
assert "Front" in draw() and scene.bt_active_lesson=="reference_stand"
bpy.ops.wm.save_userpref()
print("ENGLISH_PREVIEW_OK",bpy.app.version_string)
