"""Native area scoping, expiry and portable UI locator fallback without foreground GPU."""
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
from dataclasses import replace

import bpy

ui=importlib.import_module(base+".ui")
loc=importlib.import_module(base+".hint_locator")
xp=importlib.import_module(base+".xp")
w=bpy.context.window
screen=w.screen
area=next(a for a in screen.areas if a.type=="VIEW_3D")
region=next(r for r in area.regions if r.type=="WINDOW")
props_area=next(a for a in screen.areas if a.type=="PROPERTIES")
props_region=next(r for r in props_area.regions if r.type=="WINDOW")
other_area=next(a for a in screen.areas if a.type!="VIEW_3D" and a.type!="PROPERTIES")
other_region=next(r for r in other_area.regions if r.type=="WINDOW")
win_ptr=w.as_pointer()
assert len(loc._HANDLES)==3 and not loc._RENDER_FAILURES


class AlertLog(LayoutLog):
    alert=False

    def __init__(self, source=None):
        if source is None:
            super().__init__()
            self.alert_labels=[]
        else:
            self.labels=source.labels
            self.actions=source.actions
            self.fields=source.fields
            self.alert_labels=source.alert_labels

    def row(self,*args,**kwargs):
        return AlertLog(self)

    box=row
    column=row

    def operator(self,key,**kw):
        result=super().operator(key,**kw)
        result.alert=self.alert
        return result

    def label(self,**kw):
        super().label(**kw)
        if self.alert:
            self.alert_labels.append((kw["text"],kw.get("icon")))


def draw():
    layout=AlertLog()
    ctx=NS(scene=sc,window=w,screen=screen,area=area,region=NS(width=420),
           mode=bpy.context.mode,active_object=bpy.context.active_object)
    ui.BT_PT_lesson.draw(NS(layout=layout),ctx)
    return layout


def hint():
    with bpy.context.temp_override(area=area,region=region):
        assert bpy.ops.bt.show_hint()=={"FINISHED"}
        return loc.current(bpy.context)


def headline(where, region, method):
    with bpy.context.temp_override(area=where,region=region):
        box=AlertLog()
        method(NS(layout=box),bpy.context)
        return box


bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
sc.bt_mesh_basics.step_index=1
a=area.spaces.active.overlay
a.show_overlays=False
stock=[tuple(v.co) for v in bpy.context.active_object.data.vertices]
points=xp.profile().points
assert not loc._SESSIONS and "UI 定位中" not in "".join(draw().labels)
session=hint()
assert session and session.target.option=="GENERAL"
assert not a.show_overlays and xp.profile().points==points
visible=draw()
assert "UI 定位中" in "".join(visible.labels)
assert any(a.key=="bt.enable_viewport_display" and a.option=="GENERAL" and a.alert for a in visible.actions)
assert any(a.key=="bt.dismiss_hint_locator" for a in visible.actions)
assert any(a.text=="再看圖示定位" for a in visible.actions)
assert headline(area,region,loc.draw_header_badge).alert_labels==[("提示：找重疊雙圓","OVERLAY")]
with bpy.context.temp_override(area=other_area,region=other_region):
    assert loc.current(bpy.context) is None
with bpy.context.temp_override(area=area,region=region):
    assert bpy.app.timers.is_registered(loc._tick)
    assert bpy.ops.bt.dismiss_hint_locator()=={"FINISHED"}
    assert loc.current(bpy.context) is None and not bpy.app.timers.is_registered(loc._tick)
assert sc.bt_mesh_basics.feedback_kind=="HINT"
assert "UI 定位中" not in "".join(draw().labels)
assert any(a.text=="再看圖示定位" for a in draw().actions)

# Hidden header must not be restored automatically; use the N panel diagram.
area.spaces.active.show_region_header=False
assert hint()
assert "頂列已隱藏" in "".join(draw().labels) and not area.spaces.active.show_region_header
assert not headline(area,region,loc.draw_header_badge).alert_labels
area.spaces.active.show_region_header=True
bpy.ops.bt.previous_step()
assert not loc._SESSIONS

bpy.ops.bt.start_lesson(lesson_key="mirror")
sc.bt_mirror.step_index=3
props_area.spaces.active.context="OBJECT"
session=hint()
assert session.target.kind=="MODIFIER"
assert "Mirror" in "".join(draw().labels)
assert props_area.spaces.active.context=="OBJECT"  # Hint did not switch it.
assert headline(props_area,props_region,loc.draw_property_badge).alert_labels==[("扳手：鏡像","MODIFIER")]
assert any(a.key=="bt.show_modifier_tab" and a.alert for a in draw().actions)
with bpy.context.temp_override(area=area,region=region):
    # The same current Blender 3D view and Properties region are bound.
    assert loc.available_region(bpy.context,session)==props_area
# Exercise the registered draw callback's region routing without a GL surface.
overlay=importlib.import_module(base+".overlay")
gpu_api=loc.gpu
real_draw=overlay._draw_rect
commands=[]
try:
    loc.gpu=NS(state=NS(blend_set=lambda mode: commands.append(mode)))
    overlay._draw_rect=lambda x,y,width,height,color: commands.append((x,y,width,height))
    with bpy.context.temp_override(area=props_area,region=props_region):
        loc._draw("PROPS")
    assert commands[0]=="ALPHA" and commands[-1]=="NONE"
    assert all(0<=x and 0<=y and x+width<=props_region.width and y+height<=props_region.height
               for x,y,width,height in commands[1:-1])
    commands.clear()
    with bpy.context.temp_override(area=other_area,region=other_region):
        loc._draw("PROPS")
    assert not commands
finally:
    loc.gpu=gpu_api
    overlay._draw_rect=real_draw
props_area.spaces.active.use_pin_id=True
assert "看不到可用的屬性編輯器" in "".join(draw().labels)
assert not headline(props_area,props_region,loc.draw_property_badge).alert_labels
props_area.spaces.active.use_pin_id=False
assert tuple(stock)==tuple(tuple(v.co) for v in bpy.context.active_object.data.vertices)
assert len(bpy.context.active_object.modifiers)==0 and xp.profile().points==points

# Absolute expiry and invalid workspace drop the transient guide.
clock=loc.monotonic
try:
    loc.monotonic=lambda:session.expires+.001
    assert loc._tick() is None
    assert "UI 定位中" not in "".join(draw().labels)
finally:
    loc.monotonic=clock
    loc.clear_all()
session=hint()
loc._SESSIONS[win_ptr]=replace(session,workspace=-1)
assert loc._tick() is None and not loc._SESSIONS
loc.clear_all()
assert hint()
second=bpy.data.scenes.new("Another scene")
w.scene=second
assert loc._tick() is None
w.scene=sc
loc.clear_all()
assert hint()
# Simulated file-load precedes any attempt to draw an old region.
loc.clear_all()
assert not loc._SESSIONS and not bpy.app.timers.is_registered(loc._tick)

# Region outline geometry: thin perimeter inside measured rect, never button guesses.
overlay=importlib.import_module(base+".overlay")
draw_rect=overlay._draw_rect
rect=[]
try:
    overlay._draw_rect=lambda x,y,width,height,color:rect.append((x,y,width,height))
    loc._outline(NS(width=300,height=40))
    assert len(rect)==4 and all(min(x,y)>=0 and x+width<=300 and y+height<=40
                               and min(width,height)==2 for x,y,width,height in rect)
finally:
    overlay._draw_rect=draw_rect
print("BLENDER_TUTOR_V0220_HINT_LOCATOR_OK",bpy.app.version_string)
