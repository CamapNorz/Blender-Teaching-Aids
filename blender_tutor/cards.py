"""Explicitly unlocked per-view card drag, without a Blender keymap."""

from collections import OrderedDict
from dataclasses import dataclass, field

import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty
from bpy.types import Operator

from . import xp
from .properties import lesson_state

DEFAULTS={"TEACH":(0.,1.),"XP":(1.,0.)}
_CARD_ITEMS=(("TEACH","教學卡",""),("XP","XP 卡",""))
_ACTIONS=(("LOCK","切換鎖定",""),("RESET","歸位",""),("HIDE_XP","切換 XP 卡顯示",""))
_STATES=OrderedDict()
_LISTENERS={}
_LIMIT=24


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    def contains(self,x,y):
        return self.x<=x<self.x+self.w and self.y<=y<self.y+self.h


@dataclass(frozen=True)
class Layout:
    card: Rect
    grip: Rect
    lock: Rect
    canvas: Rect


@dataclass
class Card:
    anchor: tuple
    locked: bool=True
    visible: bool=True


@dataclass
class Drag:
    name: str
    dx: float
    dy: float
    before: tuple
    canvas: Rect


@dataclass
class View:
    cards: dict=field(default_factory=lambda:{k:Card(v) for k,v in DEFAULTS.items()})
    layouts: dict=field(default_factory=dict)
    stamp: tuple|None=None
    drag: Drag|None=None


def _clamp(p):
    return max(0.,min(1.,p))


def _ptr(a):
    return a.as_pointer() if a is not None else 0


def binding(context):
    win=getattr(context,"window",None)
    area=getattr(context,"area",None)
    scene=getattr(context,"scene",None)
    if not win or not area or area.type!="VIEW_3D" or not scene or scene!=win.scene:
        return None
    screen=win.screen
    if screen is None or not any(a==area for a in screen.areas):
        return None
    return (_ptr(win),_ptr(screen),_ptr(win.workspace),_ptr(scene),_ptr(area))


def view(context,create=False):
    key=binding(context)
    if key is None:
        return None
    state=_STATES.get(key)
    if state is not None:
        _STATES.move_to_end(key)
    if state is None and create:
        state=View()
        _STATES[key]=state
        if len(_STATES)>_LIMIT:
            prior=next((k for k in _STATES if k not in _LISTENERS and k!=key),None)
            if prior is not None:
                del _STATES[prior]
    return state


def is_visible(context,state,name):
    if name=="XP":
        return state.cards[name].visible and xp.enabled()
    session=lesson_state(context.scene)
    return session.started and session.overlay_visible


def canvas_for(area,region):
    """Use WINDOW coordinates; honor overlapping sidebar/tool strips."""
    left,bottom,right,top=0.,0.,float(region.width),float(region.height)
    for child in area.regions:
        typ=child.type
        if typ not in {"UI","TOOLS","HEADER","TOOL_HEADER","ASSET_SHELF","ASSET_SHELF_HEADER"} or child.width<=4 or child.height<=4:
            continue
        x1=max(0,child.x-region.x)
        x2=min(region.width,child.x+child.width-region.x)
        y1=max(0,child.y-region.y)
        y2=min(region.height,child.y+child.height-region.y)
        if x2<=x1 or y2<=y1:
            continue
        if typ=="UI" and x2>region.width*.5:
            right=min(right,x1)
        elif typ=="TOOLS" and x1<region.width*.5:
            left=max(left,x2)
        elif typ in {"HEADER","TOOL_HEADER","ASSET_SHELF","ASSET_SHELF_HEADER"}:
            if (y1+y2)*.5>region.height*.5:
                top=min(top,y1)
            else:
                bottom=max(bottom,y2)
    overlay=getattr(getattr(getattr(area,"spaces",None),"active",None),"overlay",None)
    # Native view/object labels occupy the top-left even below the tool header.
    if getattr(overlay,"show_overlays",False) and getattr(overlay,"show_text",False):
        top=max(bottom,top-34.)
    pad=12.
    return Rect(left+pad,bottom+pad,max(0.,right-left-2*pad),max(0.,top-bottom-2*pad))


def prepare_layout(state,name,bounds,width,height):
    w,h=min(width,bounds.w),min(height,bounds.h)
    ax,ay=state.cards[name].anchor
    x=bounds.x+(bounds.w-w)*_clamp(ax)
    y=bounds.y+(bounds.h-h)*_clamp(ay)
    card=Rect(x,y,w,h)
    # Both zones are strictly inside the actual drawn rectangle.
    grip=Rect(x+8,y+h-31,max(0,min(98,w-69)),23)
    lock=Rect(x+w-48,y+h-31,39,23)
    return Layout(card,grip,lock,bounds)


def native_stamp(area,region,canvas):
    return (region.x,region.y,region.width,region.height,canvas)


def _round_drag(state,point,layout):
    card,bounds=layout.card,layout.canvas
    drag=state.drag
    xx=point[0]-drag.dx-bounds.x
    yy=point[1]-drag.dy-bounds.y
    wr=bounds.w-card.w
    hr=bounds.h-card.h
    ax,ay=state.cards[drag.name].anchor
    state.cards[drag.name].anchor=(_clamp(xx/wr) if wr>0 else ax,
                                  _clamp(yy/hr) if hr>0 else ay)


def cancel_drag(state):
    if state.drag:
        state.cards[state.drag.name].anchor=state.drag.before
        state.drag=None


def relock(state):
    cancel_drag(state)
    for card in state.cards.values():
        card.locked=True
    state.layouts.clear()
    state.stamp=None


def route_event(state,kind,value,point,usable,modified=False):
    """Return captured only for a valid grip/lock hit or active drag's own events."""
    drag=state.drag
    if drag:
        layout=usable.get(drag.name)
        if modified or layout is None or layout.canvas!=drag.canvas or state.cards[drag.name].locked:
            cancel_drag(state)
            return False
        if kind=="ESC" and value=="PRESS":
            cancel_drag(state)
            return True
        if kind=="LEFTMOUSE" and value=="RELEASE":
            _round_drag(state,point,layout)
            state.drag=None
            return True
        if kind=="MOUSEMOVE":
            _round_drag(state,point,layout)
            return True
        # Don't trap modeling events or other mouse buttons while arranging a card.
        if kind not in {"TIMER","INBETWEEN_MOUSEMOVE","NONE"} and value=="PRESS":
            cancel_drag(state)
        return False

    if kind!="LEFTMOUSE" or value!="PRESS" or modified:
        return False
    # XP is drawn second, so an overlapping upper card masks lower hitboxes.
    for name,layout in reversed(tuple(usable.items())):
        if not layout.card.contains(*point):
            continue
        card=state.cards[name]
        if card.locked:
            return False
        if layout.lock.contains(*point):
            card.locked=True
            return True
        if layout.grip.contains(*point):
            state.drag=Drag(name,point[0]-layout.card.x,point[1]-layout.card.y,card.anchor,layout.canvas)
            return True
        return False
    return False


def _region(area):
    return next((r for r in area.regions if r.type=="WINDOW"),None)


def _another_modal(context,owner=None):
    # Blender 5.3 exposes this list. Yield to transforms/navigation/modal tools
    # rather than consuming their confirm click if it lands on a card.
    owner_ptr=_ptr(owner) if hasattr(owner,"as_pointer") else None
    return any((owner_ptr is None or _ptr(op)!=owner_ptr)
               and getattr(op,"bl_idname","") not in {"BT_OT_viewport_card","bt.viewport_card"}
               for op in getattr(context.window,"modal_operators",()))


class BT_OT_viewport_card(Operator):
    bl_idname="bt.viewport_card"
    bl_label="調整視窗浮卡"
    bl_description="只調整目前 3D 視窗的卡片顯示與拖曳，不改模型及 XP"

    card: EnumProperty(items=_CARD_ITEMS,default="TEACH")
    action: EnumProperty(items=_ACTIONS,default="LOCK")

    def invoke(self,context,event):
        return self.execute(context)

    def execute(self,context):
        state=view(context,create=True)
        key=binding(context)
        if state is None:
            self.report({"WARNING"},"請從要調整的 3D 視窗 N 側欄操作。")
            return {"CANCELLED"}
        card=state.cards[self.card]
        if self.action=="HIDE_XP":
            if self.card!="XP" or not xp.enabled():
                return {"CANCELLED"}
            card.visible=not card.visible
            if not card.visible:
                card.locked=True
                if state.drag and state.drag.name=="XP":
                    cancel_drag(state)
            context.area.tag_redraw()
            return {"FINISHED"}
        if self.action=="RESET":
            if state.drag and state.drag.name==self.card:
                cancel_drag(state)
            card.anchor=DEFAULTS[self.card]
            context.area.tag_redraw()
            return {"FINISHED"}
        if not is_visible(context,state,self.card):
            self.report({"WARNING"},"先顯示這張卡，再解鎖拖曳。")
            return {"CANCELLED"}
        card.locked=not card.locked
        if card.locked and state.drag and state.drag.name==self.card:
            cancel_drag(state)
        context.area.tag_redraw()
        if card.locked or key in _LISTENERS:
            return {"FINISHED"}
        if bpy.app.background:
            card.locked=True
            return {"CANCELLED"}
        self._key=key
        self._mode=context.mode
        self._timer=None
        try:
            self._timer=context.window_manager.event_timer_add(.28,window=context.window)
            context.window_manager.modal_handler_add(self)
            _LISTENERS[key]=self._timer
        except (RuntimeError,TypeError):
            if self._timer is not None:
                context.window_manager.event_timer_remove(self._timer)
            card.locked=True
            self.report({"WARNING"},"目前這個視窗無法啟動滑鼠拖曳。")
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _finish(self,context):
        if _LISTENERS.get(self._key) is not self._timer:
            return {"FINISHED","PASS_THROUGH"}
        state=_STATES.get(self._key)
        if state is not None:
            relock(state)
        timer=_LISTENERS.pop(self._key,None)
        if timer is not None:
            try:
                context.window_manager.event_timer_remove(timer)
            except (ReferenceError,RuntimeError):
                pass
        for a in getattr(context.screen,"areas",()) if context.screen else ():
            if _ptr(a)==self._key[-1]:
                a.tag_redraw()
        return {"FINISHED","PASS_THROUGH"}

    def modal(self,context,event):
        if (_LISTENERS.get(self._key) is not self._timer or binding(context)!=self._key
                or context.mode!=self._mode):
            return self._finish(context)
        state=_STATES[self._key]
        if (_another_modal(context,self)
                or not any(not c.locked and is_visible(context,state,k) for k,c in state.cards.items())):
            return self._finish(context)
        reg=_region(context.area)
        if reg is None:
            return self._finish(context)
        canvas=canvas_for(context.area,reg)
        use_shapes=state.stamp==native_stamp(context.area,reg,canvas)
        usable={k:s for k,s in state.layouts.items() if use_shapes and is_visible(context,state,k)}
        point=(event.mouse_x-reg.x,event.mouse_y-reg.y)
        modified=event.shift or event.ctrl or event.alt or event.oskey
        before=state.drag
        capture=route_event(state,event.type,event.value,point,usable,modified)
        if capture or before!=state.drag:
            context.area.tag_redraw()
        # Consume only the explicit lock click or in-progress dragging event.
        if capture:
            return {"RUNNING_MODAL"}
        return {"RUNNING_MODAL","PASS_THROUGH"}

    def cancel(self,context):
        if hasattr(self,"_key"):
            self._finish(context)


@persistent
def clear_runtime(_unused=None):
    wm=bpy.context.window_manager
    for timer in tuple(_LISTENERS.values()):
        if wm:
            try:
                wm.event_timer_remove(timer)
            except (ReferenceError,RuntimeError):
                pass
    _LISTENERS.clear()
    _STATES.clear()


def register():
    bpy.utils.register_class(BT_OT_viewport_card)
    bpy.app.handlers.load_pre.append(clear_runtime)


def unregister():
    clear_runtime()
    if clear_runtime in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(clear_runtime)
    bpy.utils.unregister_class(BT_OT_viewport_card)
