"""Sidebar feedback through actual Blender operators and a recording layout."""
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
sc.unit_settings.system="NONE"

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


from math import radians
from mathutils import Vector
from types import SimpleNamespace as NS

ui=importlib.import_module(base+".ui")
checks=importlib.import_module(base+".validators")


def draw():
    layout=LayoutLog()
    ui.BT_PT_lesson.draw(NS(layout=layout),NS(scene=sc,region=NS(width=420)))
    return layout,"".join(layout.labels)


def model_snapshot():
    return tuple((o.name,tuple(tuple(v.co) for v in o.data.vertices),tuple(o.matrix_world.translation),
                 tuple(m.name for m in o.modifiers)) for o in sc.objects if o.type=="MESH")


def check(want, message=None, actual=None):
    bpy.context.view_layer.update()
    before=model_snapshot()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if want else {"CANCELLED"})
    assert model_snapshot()==before
    state=props.lesson_state(sc)
    if message:
        assert message in state.feedback,state.feedback
    if actual:
        assert actual in state.inspection_actual,state.inspection_actual


def cube(name,center,dims,scale=True):
    bpy.ops.mesh.primitive_cube_add(location=center)
    o=bpy.context.active_object
    o.name=name
    o.dimensions=dims
    bpy.context.view_layer.update()
    if scale:
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return o


bpy.ops.bt.start_lesson(lesson_key="table_basics")
check(True)
check(False,"寬而薄","2.00 × 2.00 × 2.00")
layout, labels=draw()
assert "上次檢查" in labels and "量到：" in labels and "先改：" in labels
assert "修改後再檢查" in labels and "show_instructions" in layout.fields
state=sc.bt_lesson
assert state.inspection_step==1 and state.overlay_visible
assert bpy.ops.bt.show_hint()=={"FINISHED"}
_, labels=draw()
assert "上次檢查" in labels and "提示 1/2" in labels and "2.00×2.00×2.00" in labels.replace(" ",""),labels
assert bpy.ops.bt.show_hint()=={"FINISHED"}
state.show_instructions=True
lay,labels=draw()
assert "提示 2/2" in labels and "Dimensions" in labels and "Unit Scale" in labels
assert any(a.text=="已顯示全部提示" for a in lay.actions)
assert bpy.ops.bt.go_to_step(step_index=0)=={"FINISHED"}
assert not state.inspection_reason and "上次檢查" not in draw()[1]
check(True)

# Rotated and translated tabletop; local X/Y dimensions intentionally exchanged.
top=cube("Actual assigned table",(4,-3,2.15),(3.2,6,.3),scale=False)
top.rotation_euler.z=radians(35)
check(True,"找到桌面")
assert state.target==top and not state.inspection_actual
decoy=cube("Another unrelated flat block",(14,3,2.15),(6,3.2,.3))
check(False,"Scale","有效縮放")
bpy.context.view_layer.objects.active=top
bpy.ops.object.select_all(action="DESELECT")
top.select_set(True)
before_apply=top.dimensions.copy()
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.context.view_layer.update()
assert (top.dimensions-before_apply).length<1e-6 and tuple(top.scale)==(1,1,1)
check(True,"編輯模式")
bad_scale = cube("Wrong table leg size", (4,-3,1), (0.7,0.7,4))
check(False,"有效角落 0","0.70 × 0.70 × 4.00")
bpy.data.objects.remove(bad_scale,do_unlink=True)

def corner(x,y,z):
    return top.matrix_world @ Vector((x,y,z-top.location.z))

bad=cube("Outside pillar",corner(6,-2.6,1),(.35,.35,2))
check(False,"有效角落 0")
bpy.data.objects.remove(bad,do_unlink=True)
first=cube("Low short leg",corner(-1.18,-2.54,.85),(.35,.35,1.7))
check(False,"有效角落 0","落差 +0.30")
first.dimensions.z=2
first.location.z=1
bpy.context.view_layer.update()
check(True,"接合")
for x,y in ((-1.18,2.54),(1.18,-2.54)):
    cube("Corner post",corner(x,y,1),(.35,.35,2))
check(False,"有效角落 3")
last=cube("Fourth raised post",corner(1.18,2.54,1.35),(.30,.30,2))
check(False,"有效角落 3","落差 -0.35")
last.location.z=1
check(True,"四個不同角落")

bevel=top.modifiers.new("Real tabletop roundover","BEVEL")
bevel.width=.05
bevel.segments=3
bevel.show_viewport=False
check(False,"有效的倒角")
bevel.show_viewport=True
bevel.limit_method="ANGLE"
bevel.angle_limit=radians(120)
check(False,"沒有量到桌面外緣","0.050")
bevel.limit_method="NONE"
check(True,"啟用的倒角")
check(True,"都通過")
assert state.completed and state.target==top and not state.inspection_reason
assert "上次檢查" not in draw()[1]

# A different course shows the same independent feedback loop.
bpy.ops.bt.start_lesson(lesson_key="warmup_dimensions")
cube("Warmup dimensions original",(0,0,0),(2,2,2))
o=bpy.context.active_object
check(True)
o.scale.z=.25
check(False,"尺寸還不是","0.50")
assert bpy.ops.bt.show_hint()=={"FINISHED"}
assert "0.50" in draw()[1]
o.scale.z=.5
check(True)
assert sc.bt_lesson.completed and not sc.bt_warmup_dimensions.inspection_reason
assert sc.bt_lesson.target.name=="Actual assigned table"
out=os.environ.get("BT_QA_SAVE")
if out:
    o.scale.z=.5
    check(False,"外形對了")
    bpy.ops.wm.save_as_mainfile(filepath=out)
print("BLENDER_TUTOR_V0150_FEEDBACK_OK",bpy.app.version_string)
