"""Unmodified exact-hit floating card drag, independent XP and viewport cleanup."""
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

cards=importlib.import_module(base+".cards")
overlay=importlib.import_module(base+".overlay")
ui=importlib.import_module(base+".ui")
xp=importlib.import_module(base+".xp")
w=bpy.context.window
area=next(a for a in w.screen.areas if a.type=="VIEW_3D")
region=next(r for r in area.regions if r.type=="WINDOW")
orig_object=bpy.context.active_object
orig_coords=tuple(tuple(v.co) for v in orig_object.data.vertices)
orig_xp=xp.profile().points

bpy.ops.bt.start_lesson(lesson_key="table_basics")
assert bpy.ops.bt.check_step()=={"FINISHED"}
state=props.lesson_state(sc)
before_progress=(state.step_index,tuple(state.step_done))


def drawn(view_area=area, width=420):
    out=LayoutLog()
    ctx=NS(scene=sc,window=w,screen=w.screen,area=view_area,region=NS(width=width),
           active_object=orig_object,mode=bpy.context.mode)
    ui.BT_PT_lesson.draw(NS(layout=out),ctx)
    return out


def fake_draw():
    old=(overlay.gpu,overlay.blf,overlay._draw_rect,overlay._draw_text_line,overlay._wrap_pixels)
    notes=[]
    try:
        overlay.gpu=NS(state=NS(blend_set=lambda _ : None))
        overlay.blf=NS(SHADOW=0,disable=lambda *_:None)
        overlay._draw_rect=lambda x,y,wd,ht,c: notes.append(("rect",x,y,wd,ht))
        overlay._draw_text_line=lambda s,x,y,*_:notes.append(("text",s,x,y))
        overlay._wrap_pixels=lambda s,*_:[s]
        with bpy.context.temp_override(area=area,region=region):
            overlay._draw_lesson_card_impl()
    finally:
        (overlay.gpu,overlay.blf,overlay._draw_rect,overlay._draw_text_line,overlay._wrap_pixels)=old
    return notes


notes=fake_draw()
with bpy.context.temp_override(area=area,region=region):
    view=cards.view(bpy.context)
    key=cards.binding(bpy.context)
    assert view is not None
assert list(view.layouts)==["TEACH","XP"]
assert all(c.locked for c in view.cards.values())
assert any(a[0]=="text" and f"{orig_xp} XP" in a[1] for a in notes)
assert not cards._LISTENERS
for row in (drawn(width=174),drawn(width=500)):
    assert any(a.key=="bt.viewport_card" and a.card=="TEACH" and a.action=="LOCK" for a in row.actions)
    assert any(a.key=="bt.viewport_card" and a.card=="XP" and a.action=="HIDE_XP" for a in row.actions)
    assert any(a.key=="bt.check_step" for a in row.actions)

# Standalone deterministic hit test: real draw geometry, exact half-open rectangles.
def midpoint(r):
    return (r.x+r.w/2,r.y+r.h/2)

base_anchor=view.cards["TEACH"].anchor
xp_anchor=view.cards["XP"].anchor
teach=view.layouts["TEACH"]
assert not cards.route_event(view,"LEFTMOUSE","PRESS",midpoint(teach.grip),view.layouts)
view.cards["TEACH"].locked=False
assert not cards.route_event(view,"LEFTMOUSE","PRESS",midpoint(teach.grip),view.layouts,modified=True)
assert not cards.route_event(view,"MIDDLEMOUSE","PRESS",midpoint(teach.grip),view.layouts)
assert not cards.route_event(view,"LEFTMOUSE","PRESS",midpoint(teach.card),view.layouts)
assert not cards.route_event(view,"LEFTMOUSE","PRESS",(-100,-100),view.layouts)
assert cards.route_event(view,"LEFTMOUSE","PRESS",midpoint(teach.grip),view.layouts)
assert view.drag.name=="TEACH"
assert cards.route_event(view,"MOUSEMOVE","NOTHING",(200,180),view.layouts)
assert view.cards["TEACH"].anchor!=base_anchor and view.cards["XP"].anchor==xp_anchor
assert cards.route_event(view,"ESC","PRESS",(200,180),view.layouts)
assert view.drag is None and view.cards["TEACH"].anchor==base_anchor
assert cards.route_event(view,"LEFTMOUSE","PRESS",midpoint(teach.grip),view.layouts)
assert cards.route_event(view,"LEFTMOUSE","RELEASE",(-500,-500),view.layouts)
assert view.cards["TEACH"].anchor==(0.,0.) and view.cards["XP"].anchor==xp_anchor
assert view.drag is None
assert cards.route_event(view,"LEFTMOUSE","PRESS",midpoint(teach.lock),view.layouts)
assert view.cards["TEACH"].locked and view.cards["XP"].locked

view.cards["XP"].locked=False
xpl=view.layouts["XP"]
assert cards.route_event(view,"LEFTMOUSE","PRESS",midpoint(xpl.grip),view.layouts)
assert cards.route_event(view,"LEFTMOUSE","RELEASE",(10000,10000),view.layouts)
assert view.cards["XP"].anchor==(1.,1.) and view.cards["TEACH"].anchor==(0.,0.)
assert not cards.route_event(view,"G","PRESS",midpoint(xpl.card),view.layouts)
small=cards.Rect(12,12,171,96)
layout=cards.prepare_layout(view,"XP",small,230,100)
assert layout.card==small
for hit in (layout.grip,layout.lock):
    assert small.contains(*midpoint(hit))
assert not cards._another_modal(NS(window=NS(modal_operators=[NS(bl_idname="BT_OT_viewport_card")])))
assert cards._another_modal(NS(window=NS(modal_operators=[NS(bl_idname="TRANSFORM_OT_translate")])))

with bpy.context.temp_override(area=area,region=region):
    # Native sidebar controls change only the current window display, not Blender data.
    assert bpy.ops.bt.viewport_card(card="XP",action="RESET")=={"FINISHED"}
    assert view.cards["XP"].anchor==xp_anchor and view.cards["TEACH"].anchor==(0.,0.)
    assert bpy.ops.bt.viewport_card(card="XP",action="HIDE_XP")=={"FINISHED"}
    assert not view.cards["XP"].visible and state.overlay_visible
    assert bpy.ops.bt.toggle_overlay()=={"FINISHED"}
    assert not state.overlay_visible
    assert bpy.ops.bt.viewport_card(card="XP",action="HIDE_XP")=={"FINISHED"}
fake_draw()
assert list(view.layouts)==["XP"]
with bpy.context.temp_override(area=area,region=region):
    assert bpy.ops.bt.toggle_overlay()=={"FINISHED"}

# Exercise the actual modal adapter with a native window timer and recorded
# input coordinates; Blender background does not receive physical clicks.
fake_draw()
view.cards["TEACH"].locked=False
timer=bpy.context.window_manager.event_timer_add(.28,window=w)
cards._LISTENERS[key]=timer
ctl=NS(_key=key,_mode=bpy.context.mode,_timer=timer)
ctl._finish=lambda ctx:cards.BT_OT_viewport_card._finish(ctl,ctx)
def ev(kind,val,xy):
    return NS(type=kind,value=val,mouse_x=region.x+xy[0],mouse_y=region.y+xy[1],
              shift=False,alt=False,ctrl=False,oskey=False)
with bpy.context.temp_override(area=area,region=region):
    assert cards.BT_OT_viewport_card.modal(ctl,bpy.context,ev("LEFTMOUSE","PRESS",(-400,-400)))=={"RUNNING_MODAL","PASS_THROUGH"}
    teach=view.layouts["TEACH"]
    assert cards.BT_OT_viewport_card.modal(ctl,bpy.context,ev("LEFTMOUSE","PRESS",midpoint(teach.grip)))=={"RUNNING_MODAL"}
    assert view.drag is not None
    assert cards.BT_OT_viewport_card.modal(ctl,bpy.context,ev("LEFTMOUSE","RELEASE",(4000,4000)))=={"RUNNING_MODAL"}
    assert not view.drag and view.cards["TEACH"].anchor==(1.,1.)
    bpy.ops.object.mode_set(mode="EDIT")
    assert cards.BT_OT_viewport_card.modal(ctl,bpy.context,ev("TIMER","NOTHING",(0,0)))=={"FINISHED","PASS_THROUGH"}
    bpy.ops.object.mode_set(mode="OBJECT")
assert not cards._LISTENERS and all(c.locked for c in view.cards.values())

# Real alternate view scopes do not inherit unlocked grips.
other=bpy.data.scenes.new("Other cards test")
w.scene=other
fake_draw()
with bpy.context.temp_override(area=area,region=region):
    next_state=cards.view(bpy.context)
    assert next_state is not view and next_state.cards["TEACH"].locked and next_state.cards["XP"].locked
w.scene=sc

if base.startswith("bl_ext."):
    p=bpy.context.preferences.addons[base].preferences
    p.xp_enabled=False
    fake_draw()
    assert list(view.layouts)==["TEACH"]  # respect prefs; doesn't erase XP
    assert not any(getattr(a,"card",None)=="XP" for a in drawn().actions)
    p.xp_enabled=True

cards.clear_runtime()
assert not cards._STATES and not cards._LISTENERS
assert before_progress==(state.step_index,tuple(state.step_done))
assert tuple(tuple(v.co) for v in orig_object.data.vertices)==orig_coords
assert xp.profile().points==orig_xp
print("BLENDER_TUTOR_V0260_VIEWPORT_CARDS_OK",bpy.app.version_string)
