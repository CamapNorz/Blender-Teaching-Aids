"""Check our scoped guidance against native 3D viewport menu definitions."""
from importlib import import_module
from types import SimpleNamespace as NS
import os,sys
from pathlib import Path
import bpy
from bl_ui import space_view3d

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
guide=import_module(base+".shortcut_help")
lessons=import_module(base+".lessons")
ui=import_module(base+".ui")
scene=bpy.context.scene
prefs=bpy.context.preferences
original=(prefs.view.language,prefs.view.use_translate_interface,prefs.inputs.use_emulate_numpad)
prefs.view.language="zh_HANT"
prefs.view.use_translate_interface=True
native=bpy.app.translations.pgettext_iface
assert native(space_view3d.VIEW3D_MT_view.bl_label)=="檢視"
assert native(space_view3d.VIEW3D_MT_view_viewpoint.bl_label)=="視點"

rows=[]
class MenuLayout:
    def operator(self,idname,**kw):
        if idname!="view3d.view_axis":
            return NS()
        item=NS()
        rows.append((native(kw["text"],kw["text_ctxt"]),item))
        return item
    def separator(self):
        pass

space_view3d.VIEW3D_MT_view_viewpoint.draw(NS(layout=MenuLayout()),bpy.context)
assert {item.type: label for label,item in rows}=={
    "TOP":"上", "BOTTOM":"下", "FRONT":"前", "BACK":"後", "RIGHT":"右", "LEFT":"左"
}
assert "檢視 → 視點 → 前／右／左／上" in guide.TOPICS["VIEW"].menu
assert "View → Viewpoint → Front / Right" in guide.TOPICS["VIEW"].menu
assert "檢視 → 視點 → 前" in guide.TOPICS["LOOP"].recovery

class PanelLayout:
    def __init__(self):
        self.log=[]
    def __getattr__(self,name):
        return lambda *a,**kw: self
    def label(self,*,text,**kw):
        self.log.append(text)
    def operator(self,idname,**kw):
        item=NS(idname=idname)
        self.log.append(item)
        return item

bpy.ops.bt.start_lesson(lesson_key="reference_stand")
state=scene.bt_reference_stand
for i in (0,1):
    state.step_index=i
    state.show_instructions=False
    layout=PanelLayout()
    ui.BT_PT_lesson.draw(NS(layout=layout),NS(scene=scene,region=NS(width=180)))
    strings="".join(x for x in layout.log if isinstance(x,str)).replace(" ","")
    topics=[x.topic for x in layout.log if getattr(x,"idname",None)=="bt.shortcut_guide"]
    assert "檢視→視點→前／右" in strings and "View→Viewpoint" in strings,strings
    assert topics==["VIEW"],topics
    assert "檢視 → 視點 → 前／右" in " ".join(lessons.REFERENCE_STAND[i].instructions)
center=next(s for s in lessons.EDIT_STEPS if s.validator=="center_loop")
assert "正視不是通過條件" in " ".join(center.instructions)
assert prefs.inputs.use_emulate_numpad==original[2]
prefs.view.language,prefs.view.use_translate_interface=original[:2]
print("BLENDER_TUTOR_V0730_NO_NUMPAD_OK",bpy.app.version_string)
