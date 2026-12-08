"""Independent model briefs plus honest record of automated vs manual checks."""
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace as NS
import os
import runpy
import sys

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()

lessons=import_module(base+".lessons")
ui=import_module(base+".ui")
a=import_module(base+".assessment_guidance")
assert len(lessons.COURSE_ORDER)==56
for key in ("organizer_form","desktop_controller","transfer_shelf"):
    step=next(s for s in lessons.LESSONS[key]["steps"] if s.validator in a.CHOICE_STEPS)
    initial=" ".join((step.goal,*step.instructions,*step.shortcuts))
    assert "先自己試" in initial
    assert not any(word in initial for word in ("Boolean","Inset","Extrude","立方體加倒角","挖去材料"))
    examples=" ".join(step.hints)
    assert ("再看" in examples and ("Boolean" in examples or "側面" in examples or "立方體" in examples))
assert "Pack Islands" in " ".join(lessons.ORGANIZER_DELIVERY[-1].instructions) # legitimate guided handoff remains

class Layout:
    def __init__(self): self.text=[]
    def __getattr__(self,name): return lambda *a,**kw:self
    def label(self,*,text,**kw): self.text.append(text)
    def progress(self,*,text,**kw): self.text.append(text)
    def operator(self,idname,**kw):
        self.text.append(kw.get("text",""))
        return NS(idname=idname)

scene=bpy.context.scene
def draw():
    l=Layout()
    ui.BT_PT_lesson.draw(NS(layout=l),NS(scene=scene,region=NS(width=206)))
    return "".join(l.text).replace(" ","")

bpy.ops.bt.start_lesson(lesson_key="desktop_controller")
assert "範例／提示1/2" in draw() and "還要自己確認" not in draw()
assert bpy.ops.bt.show_hint()=={"FINISHED"}
assert "立方體加倒角" in scene.bt_desktop_controller.feedback
assert not scene.bt_desktop_controller.completed

# The exact native fixture visibly passes while the .blend remains unsaved.
assert not bpy.data.is_saved and not bpy.data.filepath
assert "BT_QA_CONTROLLER_SAVE" not in os.environ
os.environ["BT_INSTALLED_MODULE"]=base
runpy.run_path(str(Path(__file__).with_name("controller_capstone_smoke.py")),run_name="__main__")
assert scene.bt_desktop_controller.completed and not bpy.data.is_saved and not bpy.data.filepath
text=draw()
assert "教練檢查曾通過" in text and "還要自己確認" in text and "空白檔Append" in text
assert "教練未驗證檔案" in text and "可留：" in text
print("BLENDER_TUTOR_V0740_ASSESSMENT_GUIDANCE_OK",bpy.app.version_string)
