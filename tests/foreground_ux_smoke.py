"""Native contexts plus deterministic renderer recording for foreground UX fixes."""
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
cards=import_module(base+".cards")
overlay=import_module(base+".overlay")
ui=import_module(base+".ui")
text=import_module(base+".textlayout")
props=import_module(base+".properties")
locator=import_module(base+".hint_locator")

# Preserve numeric values, English modifier labels, mixed Traditional Chinese
# punctuation, and handle arbitrarily long identifiers without overflow.
lines=text.wrap_tokens("測量 X 0.35、Y +1.20、Z 2.00；Mirror／Properties",17)
assert all(text.columns(line)<=17 for line in lines)
assert all(any(token in line for line in lines) for token in ("0.35","+1.20","2.00","Mirror","Properties")),lines
assert text.wrap_tokens("abcdefghijklmnopqrstuvwxyz",6)==["abcdef","ghijkl","mnopqr","stuvwx","yz"]

a=NS(regions=[NS(type="HEADER",x=0,y=510,width=900,height=23),
              NS(type="TOOL_HEADER",x=0,y=482,width=900,height=28),
              NS(type="UI",x=690,y=0,width=210,height=482),
              NS(type="ASSET_SHELF",x=0,y=0,width=900,height=46)])
r=NS(x=0,y=0,width=900,height=533)
canvas=cards.canvas_for(a,r)
assert canvas.x+canvas.w==678 and canvas.y==58 and canvas.y+canvas.h==470,canvas
a.spaces=NS(active=NS(overlay=NS(show_overlays=True,show_text=True)))
assert cards.canvas_for(a,r).y+cards.canvas_for(a,r).h==436
box=cards.Rect(70,50,300,260)
xp_box=cards.Rect(204,60,162,85)
canvas=cards.Rect(70,50,296,420)
assert locator._clear_card_position(canvas,220,90,(box,xp_box))==(70,315)
assert locator._clear_card_position(cards.Rect(70,50,296,250),220,90,(box,xp_box)) is None

class Labels:
    def __init__(self):
        self.lines=[]
    def box(self):
        return self
    def label(self,text,**kwargs):
        self.lines.append(text)


bpy.context.scene.unit_settings.system="NONE"
bpy.ops.bt.start_lesson(lesson_key="table_basics")
state=bpy.context.scene.bt_lesson
state.step_index=3
state.feedback="桌面 Scale 已是 1、1、1。"
state.feedback_step=2
state.feedback_kind="SUCCESS"
state.completed=True  # Revisiting an old finished lesson still advances.
log=Labels()
ui._draw_feedback(log,state,None,18)
assert log.lines==["上一步已通過"],log.lines

v=cards.View()
cv=cards.Rect(12,12,316,235)
notes=[]
initial=(overlay._draw_frame,overlay._draw_rect,overlay._draw_text_line,overlay._wrap_pixels)
try:
    overlay._draw_frame=lambda *_: None
    overlay._draw_rect=lambda *_: None
    overlay._draw_text_line=lambda value,*args: notes.append(value)
    overlay._wrap_pixels=lambda value,width,size:text.wrap_tokens(value,max(12,int(width/(size*.49))))
    overlay._teach(bpy.context,v,cv,1,also_xp=False)
    joined="".join(notes)
    assert "Dimensions Z＝2.00" in joined and "Scale Z 保持 1.00" in joined,notes
    assert "桌面 Scale 已是" not in joined,notes

    notes.clear()
    state.feedback="目前腳高 4.00。請改回 2.00。"
    state.feedback_step=3
    state.feedback_kind="ERROR"
    overlay._teach(bpy.context,v,cv,1,also_xp=False)
    joined="".join(notes)
    assert "目前腳高 4.00" in joined
    assert joined.index("目前腳高")<joined.index("物件模式新增"),notes
    notes.clear()
    units=bpy.context.scene.unit_settings
    units.system="METRIC"; units.scale_length=.1; units.length_unit="CENTIMETERS"
    overlay._teach(bpy.context,v,cv,1,also_xp=False)
    joined="".join(notes).replace(" ","")
    assert "X3.5cm、Y3.5cm、Z20cm" in joined and "ScaleZ保持1" in joined,notes
finally:
    overlay._draw_frame,overlay._draw_rect,overlay._draw_text_line,overlay._wrap_pixels=initial
print("BLENDER_TUTOR_V0380_FOREGROUND_UX_OK",bpy.app.version_string)
