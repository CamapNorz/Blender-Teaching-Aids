"""Verify glossary against native Blender menus, actual modes, and sidebar wiring."""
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

import bmesh
from bl_ui import space_topbar, space_view3d

guide=importlib.import_module(base+".shortcut_help")
ui=importlib.import_module(base+".ui")
xp=importlib.import_module(base+".xp")
area=next(a for a in bpy.context.screen.areas if a.type=="VIEW_3D")
region=next(r for r in area.regions if r.type=="WINDOW")


class NativeMenuLog(LayoutLog):
    def template_node_operator_asset_menu_items(self, **kw):
        pass

    operator_context="INVOKE_REGION_WIN"

    def menu(self,key,**kw):
        self.actions.append(NS(key=key,text=kw.get("text")))

    def operator_menu_enum(self,key,*args,**kw):
        return self.operator(key,**kw)

    def operator_enum(self,key,*args,**kw):
        return self.operator(key,**kw)


def draw_menu(cls):
    layout=NativeMenuLog()
    if cls is space_view3d.VIEW3D_MT_transform_base:
        # Use the actual class instance so the real parent/mode labels execute.
        self=cls()
        self.layout=layout
    else:
        self=NS(layout=layout)
    cls.draw(self,bpy.context)
    return layout.actions


def sidebar(topic, brief=None):
    layout=LayoutLog()
    context=NS(scene=sc,mode=bpy.context.mode,area=area,region=NS(width=450))
    ui.BT_PT_lesson.draw(NS(layout=layout),context)
    action=next(a for a in layout.actions if a.key=="bt.shortcut_guide")
    assert action.topic==topic
    if brief:
        assert brief.replace(" ","") in "".join(layout.labels).replace(" ",""),layout.labels
    return layout


def text_for(topic):
    lay=LayoutLog()
    guide.content(lay,bpy.context,topic)
    return " ".join(lay.labels)


def snapshot():
    obj=bpy.context.active_object
    return (obj.name,tuple(tuple(v.co) for v in obj.data.vertices),
            tuple(obj.location),sc.bt_active_lesson,
            props.lesson_state(sc).step_index,xp.profile().points,
            bpy.context.preferences.inputs.use_emulate_numpad)


sidebar("SEARCH")
menus = draw_menu(space_topbar.TOPBAR_MT_edit)
assert any(a.key=="wm.search_menu" and a.text=="Menu Search..." for a in menus)
assert any(a.key=="ed.undo" for a in menus)
assert "Menu Search" in text_for("SEARCH")
assert "Ctrl + Z" in text_for("UNDO")

m=draw_menu(space_view3d.VIEW3D_MT_view_viewpoint)
for key in ("Front","Top","Right","Left"):
    assert any(a.key=="view3d.view_axis" and a.text==key and a.type==key.upper() for a in m)
assert "Viewpoint" in text_for("VIEW")
x=draw_menu(space_view3d.VIEW3D_MT_transform_base)
for key in ("translate","rotate","resize"):
    assert any(a.key=="transform."+key for a in x)
assert "Global" in text_for("TRANSFORM")
assert bpy.ops.mesh.loopcut_slide.get_rna_type().name=="Loop Cut and Slide"

bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
assert bpy.ops.bt.check_step()=={"FINISHED"}
bpy.ops.object.mode_set(mode="EDIT")
sidebar("SELECT","上排 1／2／3")
assert "Vertex" in text_for("SELECT")
prefs=bpy.context.preferences.inputs
stored=prefs.use_emulate_numpad
try:
    prefs.use_emulate_numpad=True
    assert "目前已開 Emulate Numpad" in text_for("SELECT")
    before=snapshot()
    assert bpy.ops.bt.shortcut_guide(topic="SELECT")=={"FINISHED"}
    assert snapshot()==before
finally:
    prefs.use_emulate_numpad=stored

# Verify no-numpad Viewpoint route invokes its own actual operator.
with bpy.context.temp_override(area=area,region=region):
    mode=bpy.context.mode
    mesh=bpy.context.active_object
    prev=mesh.rotation_euler.copy()
    assert bpy.ops.view3d.view_axis(type="TOP",align_active=False)=={"FINISHED"}
    assert area.spaces.active.region_3d.view_perspective=="ORTHO"
    assert all(abs(x-y)<.00001 for x,y in zip(mesh.rotation_euler,prev)) and bpy.context.mode==mode

# The advertised recovery menu puts the operator in the expected mode.
m=draw_menu(space_view3d.VIEW3D_MT_edit_mesh_normals)
assert any(a.key=="mesh.normals_make_consistent" and a.text=="Recalculate Outside" and not a.inside for a in m)
assert "Recalculate Outside" in text_for("NORMALS")
assert bpy.ops.mesh.normals_make_consistent.poll()
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.flip_normals()
bm=bmesh.from_edit_mesh(mesh.data)
assert bm.calc_volume(signed=True)<0
assert bpy.ops.mesh.normals_make_consistent(inside=False)=={"FINISHED"}
assert bm.calc_volume(signed=True)>0
bpy.ops.object.mode_set(mode="OBJECT")
assert not bpy.ops.mesh.normals_make_consistent.poll()

bpy.ops.bt.start_lesson(lesson_key="crate")
sc.bt_crate.step_index=1
sidebar("VIEW","檢視 → 視點")
sc.bt_crate.step_index=3
sidebar("UNDO","還沒確認")
bpy.ops.bt.start_lesson(lesson_key="table_basics")
sc.bt_lesson.step_index=1
sidebar("TRANSFORM","不是同時按下")
bpy.ops.bt.start_lesson(lesson_key="mesh_repair")
sc.bt_mesh_repair.step_index=4
sidebar("NORMALS","Recalculate Outside")
bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
sc.bt_mesh_basics.step_index=4
sidebar("LOOP","Loop Cut and Slide")
assert "取消滑移" in text_for("LOOP")
assert "上一步" in text_for("UNDO")
print("BLENDER_TUTOR_V0180_SHORTCUT_HELP_OK",bpy.app.version_string)
