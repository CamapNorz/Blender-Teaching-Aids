"""Validate UI wiring and both curve courses using the sidebar operators."""
import importlib
import os
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
scene=bpy.context.scene
props=importlib.import_module(base+".properties")
ui=importlib.import_module(base+".ui")
catalog=importlib.import_module(base+".catalog")
lessons=importlib.import_module(base+".lessons")
cv=importlib.import_module(base+".curve_checks")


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


def draw():
    lay=LayoutLog()
    ui.BT_PT_lesson.draw(NS(layout=lay),NS(scene=scene,region=NS(width=370)))
    return lay


def check(ok=True,msg=None):
    bpy.context.view_layer.update()
    r=bpy.ops.bt.check_step()
    feedback=props.lesson_state(scene).feedback
    assert r==({"FINISHED"} if ok else {"CANCELLED"}),feedback
    if msg:
        assert msg in feedback,feedback


def select(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active=o


assert {a for _,_,ids in catalog.TRACKS.values() for a in ids}==set(lessons.LESSONS)
first=draw()
assert "課程選單" in first.labels and "bt_catalog_track" in first.fields
assert any(getattr(x,"lesson_key",None)=="mesh_basics" and x.text.startswith("開始") for x in first.actions)
bpy.ops.bt.start_lesson(lesson_key="table_basics")
check()
scene.bt_catalog_track="CURVE"
assert scene.bt_active_lesson=="table_basics" and scene.bt_lesson.step_index==1
nav=draw()
assert any(getattr(x,"lesson_key",None)=="curve_cable" for x in nav.actions)
assert any("目前：低多邊形桌子" in x for x in nav.labels)

bpy.ops.bt.start_lesson(lesson_key="curve_cable")
check(False,"Curve 路線")
bpy.ops.curve.primitive_bezier_curve_add()
path=bpy.context.active_object
check(True,"已指定")
check(False,"三點")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.curve.select_all(action="SELECT")
assert bpy.ops.curve.subdivide(number_cuts=1)=={"FINISHED"}
bpy.ops.object.mode_set(mode="OBJECT")
for p,co in zip(path.data.splines[0].bezier_points,cv.ROUTE):
    p.co=co
    p.handle_left_type=p.handle_right_type="AUTO"
path.location.x=1
check(False,"原點")
path.location.x=0
check(True,"平緩")
check(False,"獨立")
bpy.ops.curve.primitive_bezier_circle_add()
circle=bpy.context.active_object
circle.location.x=0
path.data.bevel_mode="OBJECT"
path.data.bevel_object=circle
select(path)
check(False,"0.12")
for p in circle.data.splines[0].bezier_points:
    p.co *= .12
    p.handle_left *= .12
    p.handle_right *= .12
check(False,"Fill Caps")
path.data.use_fill_caps=True
check(True,"閉合端蓋")
assert scene.bt_curve_cable.completed
assert len(path.data.splines[0].bezier_points)==3 and path.data.bevel_object==circle
nav=draw()
assert any(getattr(x,"lesson_key",None)=="curve_repeat" and x.text.startswith("下一堂") for x in nav.actions)
assert any(getattr(x,"lesson_key",None)=="curve_cable" and x.text.startswith("複習") for x in nav.actions)
bpy.ops.bt.start_lesson(lesson_key="curve_repeat")
check(True,"閉合")
bpy.ops.mesh.primitive_cube_add()
o=bpy.context.active_object
check(False,"原始尺寸")
for v in o.data.vertices:
    v.co.x *= .07
    v.co.y *= .19
    v.co.z *= .19
o.data.update()
o.location.z=.3
check(False,"同原點")
o.location.z=0
check(True,"原點對齊")
check(False,"Array")
a=o.modifiers.new("Five markers","ARRAY")
a.count=5
a.use_relative_offset=False
a.use_constant_offset=True
a.constant_offset_displace=(0,1.45,0)
check(False,"+X")
a.constant_offset_displace=(1.45,0,0)
check(True,"均勻排列")
check(False,"堆疊順序")
m=o.modifiers.new("Route","CURVE")
m.object=circle
m.deform_axis="POS_X"
check(False,"指定的線材")
m.object=path
m.deform_axis="NEG_X"
check(False,"+X")
m.deform_axis="POS_X"
bpy.ops.object.modifier_move_up(modifier=m.name)
check(False,"第一個")
bpy.ops.object.modifier_move_down(modifier=m.name)
check(True,"沿彎曲路線")
assert scene.bt_curve_repeat.completed and scene.bt_curve_cable.completed
assert len(o.data.vertices)==8 and [x.type for x in o.modifiers]==["ARRAY","CURVE"]
file=os.environ.get("BT_QA_SAVE")
if file:
    bpy.ops.wm.save_as_mainfile(filepath=file)
bpy.ops.bt.reset_lesson()
assert not scene.bt_curve_repeat.started and scene.bt_curve_cable.completed and scene.bt_lesson.step_index==1
assert len(o.data.vertices)==8 and len(o.modifiers)==2
print("BLENDER_TUTOR_V080_CURVE_CATALOG_OK",bpy.app.version_string)
