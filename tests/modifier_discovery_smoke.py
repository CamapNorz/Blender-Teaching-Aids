"""Native modifier routing and primary check button placement in Blender 5.3."""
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

from pathlib import Path
from gettext import GNUTranslations
from types import SimpleNamespace as NS

import bmesh
from bl_ui import properties_data_modifier as native
from bl_ui import space_view3d as view3d

ui=importlib.import_module(base+".ui")
guide=importlib.import_module(base+".modifier_help")
xp=importlib.import_module(base+".xp")
area=next(a for a in bpy.context.screen.areas if a.type=="VIEW_3D")
region=next(r for r in area.regions if r.type=="WINDOW")
panel=next(a for a in bpy.context.screen.areas if a.type=="PROPERTIES")
other=next(a for s in bpy.data.screens if s!=bpy.context.screen for a in s.areas if a.type=="PROPERTIES")
other_tab=other.spaces.active.context
space=panel.spaces.active


class Log:
    def __init__(self, events=None):
        self.events=[] if events is None else events
        self.scale_y=1.
        self.operator_context="EXEC_REGION_WIN"
    def box(self):
        return Log(self.events)
    row=column=split=box_for_args=lambda self,*args,**kwargs:Log(self.events)
    def separator(self):
        pass
    def label(self,text="",**kw):
        self.events.append(NS(kind="label",text=text))
    def progress(self,**kw):
        self.label(kw.get("text",""))
    def operator(self,key,**kw):
        item=NS(kind="operator",key=key,text=kw.get("text",""),scale=self.scale_y)
        self.events.append(item)
        return item
    def prop(self,*args,**kw):
        self.events.append(NS(kind="prop",text=kw.get("text","")))
    def menu(self,name,**kw):
        self.events.append(NS(kind="menu",name=name,text=kw.get("text","")))
    menu_contents=menu
    def template_modifier_asset_menu_items(self,*args,**kw):
        pass
    def template_modifiers(self):
        pass


def menu(cls):
    instance=NS(bl_label=cls.bl_label)
    for name in ("operator_modifier_add","operator_modifier_add_asset"):
        if hasattr(cls,name):
            setattr(instance,name,getattr(cls,name))
    log=Log()
    instance.layout=log
    cls.draw(instance,bpy.context)
    return log.events


search=menu(native.DATA_PT_modifiers)
assert any(a.key=="wm.call_menu" and a.name=="OBJECT_MT_modifier_add" and a.text=="Add Modifier" for a in search)
scene_menu=menu(view3d.VIEW3D_MT_object_modifiers)
assert any(a.name=="OBJECT_MT_modifier_add" for a in scene_menu if a.kind=="menu")
items=menu(native.OBJECT_MT_modifier_add)
assert any(a.name=="OBJECT_MT_modifier_add_generate" for a in items if a.kind=="menu")
assert any(a.name=="OBJECT_MT_modifier_add_deform" for a in items if a.kind=="menu")
for cls in (native.OBJECT_MT_modifier_add_generate,native.OBJECT_MT_modifier_add_deform):
    items=menu(cls)
    for route in set(guide.STEP_ROUTES.values()):
        if route.family==cls.bl_label:
            assert any(a.key=="object.modifier_add" and a.type==route.type and a.text==route.label for a in items)
    if cls.bl_label=="Generate":
        assert any(a.key=="object.modifier_add_node_group" and a.text=="Array" for a in items)
catalog=Path(bpy.utils.system_resource("DATAFILES",path="locale"))/"zh_HANT/LC_MESSAGES/blender.mo"
with catalog.open("rb") as f:
    zh=GNUTranslations(f)
for route in set(guide.STEP_ROUTES.values()):
    assert zh.gettext(route.label)==route.label_zh and zh.gettext(route.family)==route.family_zh
assert zh.gettext("Add Modifier")=="新增修改器"


def check(want=True):
    bpy.context.view_layer.update()
    actual=bpy.ops.bt.check_step()
    assert actual==({"FINISHED"} if want else {"CANCELLED"}),sc.bt_mirror.feedback


def ui_order(width, button, step, instructions=None, needs_fail=False, header=False):
    log=Log()
    ctx=NS(scene=sc,area=area,screen=bpy.context.screen,mode=bpy.context.mode,
           active_object=bpy.context.active_object,region=NS(width=width))
    cls=ui.BT_PT_quick_controls if header else ui.BT_PT_lesson
    cls.draw(NS(layout=log),ctx)
    ops=[(i,x) for i,x in enumerate(log.events) if x.kind=="operator" and x.key=="bt.check_step"]
    assert len(ops)==1
    n,op=ops[0]
    assert op.text==button and op.scale>=1.5
    labels=lambda places:"".join(x.text for x in places if x.kind=="label").replace(" ","")
    assert step in labels(log.events[:n]),labels(log.events[:n])
    if needs_fail:
        assert "上次檢查" in labels(log.events[n+1:n+5])
    if instructions:
        assert instructions.replace(" ","") in labels(log.events[n+1:])
    next_ops={x.key:i for i,x in enumerate(log.events) if x.kind=="operator"}
    assert n<next_ops.get("bt.previous_step",999) and n<next_ops.get("bt.show_hint",999)
    return log.events


mesh=bpy.context.active_object
bpy.ops.bt.start_lesson(lesson_key="mirror")
ui_order(185,"檢查並繼續","指定一顆新的立方體")
check()
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(mesh.data)
for v in bm.verts:
    v.co.x=v.co.x*.5+.5
bmesh.update_edit_mesh(mesh.data)
check()
seam=next(f for f in bm.faces if all(abs(v.co.x)<.001 for v in f.verts))
bmesh.ops.delete(bm,geom=[seam],context="FACES_ONLY")
bmesh.update_edit_mesh(mesh.data)
check()
assert sc.bt_mirror.step_index==3
sc.bt_mirror.show_instructions=True

with bpy.context.temp_override(area=area,region=region):
    assert bpy.ops.bt.show_modifier_tab()=={"CANCELLED"}  # wrong mode
    bpy.ops.object.mode_set(mode="OBJECT")
check(False)
assert "生成 → 鏡像" in sc.bt_mirror.feedback
for width in (180,520):
    ev=ui_order(width,"完成最後檢查","加上X鏡射並合併中線","只勾 X 軸",needs_fail=True)
    assert any(x.kind=="operator" and x.key=="bt.show_modifier_tab" for x in ev)
ui_order(250,"完成最後檢查","加上X鏡射並合併中線",needs_fail=True,header=True)
bpy.ops.bt.toggle_overlay()
ui_order(180,"完成最後檢查","加上X鏡射並合併中線","仍需自己選 Mirror",needs_fail=True)

def snapshot():
    return (tuple(mesh.modifiers),tuple(tuple(v.co) for v in mesh.data.vertices),
            sc.bt_active_lesson,sc.bt_mirror.step_index,tuple(sc.bt_mirror.step_done),
            bpy.context.active_object.name,xp.profile().points)

space.context="OBJECT"
before=snapshot()
with bpy.context.temp_override(area=area,region=region):
    space.pin_id=mesh
    space.use_pin_id=True
    assert bpy.ops.bt.show_modifier_tab()=={"CANCELLED"}
    assert space.context=="OBJECT" and space.use_pin_id
    space.use_pin_id=False
    assert bpy.ops.bt.show_modifier_tab()=={"FINISHED"}
    assert space.context=="MODIFIER" and other.spaces.active.context==other_tab
    assert snapshot()==before
    assert bpy.ops.object.modifier_add(type="MIRROR")=={"FINISHED"}
m=mesh.modifiers[-1]
m.use_axis=(True,False,False)
m.use_mirror_merge=True
check()
assert sc.bt_mirror.completed and len(mesh.data.polygons)==5
assert not any("Add Mirror Modifier" in x for item in importlib.import_module(base+".lessons").LESSONS["mirror"]["steps"] for x in (*item.instructions,*item.hints,*item.shortcuts))
print("BLENDER_TUTOR_V0190_MODIFIER_DISCOVERY_OK", bpy.app.version_string)
