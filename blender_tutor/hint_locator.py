"""Temporary drawing-only UI landmarks. Never guess a native button's bounds."""

from dataclasses import dataclass
from time import monotonic

import bpy
import gpu
from bpy.app.handlers import persistent
from bpy.types import Operator

from . import cards, modifier_help, overlay
from .lessons import get_steps
from .properties import lesson_id, lesson_state

DURATION=18.0
OVERLAY_TARGETS={
    "select_vertex":("GENERAL","重疊雙圓","顯示疊層（Show Overlays）"),
    "select_edge":("GENERAL","重疊雙圓","顯示疊層（Show Overlays）"),
    "select_face":("EDIT_FACES","重疊雙圓，再找旁邊的網格圖示","Mesh Edit Mode Overlays → Faces / Center"),
    "select_top":("EDIT_FACES","重疊雙圓，再找旁邊的網格圖示","Mesh Edit Mode Overlays → Faces / Center"),
    "repair_flipped":("FACE_ORIENTATION","重疊雙圓旁的小箭頭","視圖疊層 → 幾何 → 面向（Face Orientation）"),
    "knob_shape":("FACE_ORIENTATION","重疊雙圓旁的小箭頭","視圖疊層 → 幾何 → 面向（Face Orientation）"),
    "repair_final":("FACE_ORIENTATION","重疊雙圓旁的小箭頭","視圖疊層 → 幾何 → 面向（Face Orientation）"),
    "sculpt_mask":("SCULPT_MASK","重疊雙圓旁的雕刻圖示","Sculpt Mode Overlays → Mask"),
    "sculpt_notch":("SCULPT_MASK","重疊雙圓旁的雕刻圖示","Sculpt Mode Overlays → Mask"),
    "warm_snap":("CURSOR","重疊雙圓旁的小箭頭","Guides → 3D Cursor"),
    "warm_origin":("CURSOR","重疊雙圓旁的小箭頭","Guides → 3D Cursor"),
    "warm_pivot":("CURSOR","重疊雙圓旁的小箭頭","Guides → 3D Cursor"),
}


from . import localization

@dataclass(frozen=True)
class Target:
    kind: str
    option: str
    title: str
    path: str
    icon: str


@dataclass(frozen=True)
class Session:
    window: int
    screen: int
    workspace: int
    scene: int
    viewport: int
    key: str
    step: int
    expires: float
    target: Target


_SESSIONS={}
_HANDLES=[]
_RENDER_FAILURES=set()


def _ptr(item):
    return item.as_pointer() if item is not None else 0


def target_for(validator):
    route=modifier_help.STEP_ROUTES.get(validator)
    if route:
        return Target("MODIFIER","MODIFIER",f"扳手：{route.label_zh}",
                      f"Add Modifier → {route.family} → {route.label}","MODIFIER")
    lead=OVERLAY_TARGETS.get(validator)
    if lead:
        option,title,path=lead
        return Target("OVERLAY",option,title,path,"OVERLAY")
    return None


def _match(win, session):
    if (_ptr(win) != session.window or _ptr(win.screen)!=session.screen
            or _ptr(win.workspace)!=session.workspace or _ptr(win.scene)!=session.scene):
        return False
    scene=win.scene
    state=lesson_state(scene)
    return (state.started and state.step_index==session.step and lesson_id(scene)==session.key
            and any(a.type=="VIEW_3D" and _ptr(a)==session.viewport for a in win.screen.areas))


def current(context, viewport_only=True):
    win=getattr(context,"window",None)
    session=_SESSIONS.get(_ptr(win))
    if not session or monotonic()>=session.expires or not _match(win,session):
        return None
    if _ptr(getattr(context,"scene",None))!=session.scene:
        return None
    if viewport_only and _ptr(getattr(context,"area",None))!=session.viewport:
        return None
    return session


def _properties_area(win):
    props=[a for a in win.screen.areas if a.type=="PROPERTIES"]
    selected=win.view_layer.objects.active
    if (len(props)!=1 or props[0].spaces.active.use_pin_id or selected is None
            or selected.type!="MESH" or selected.mode!="OBJECT"):
        return None
    return props[0]


def available_region(context, session):
    win=context.window
    if session.target.kind=="MODIFIER":
        area=_properties_area(win)
        if area and any(r.type=="WINDOW" and r.width>=96 and r.height>=40 for r in area.regions):
            return area
        return None
    area=next((a for a in win.screen.areas if _ptr(a)==session.viewport),None)
    if (area and area.spaces.active.show_region_header
            and any(r.type=="HEADER" and r.width>=150 and r.height>=12 for r in area.regions)):
        return area
    return None


def _redraw_identity(session):
    for screen in bpy.data.screens:
        if _ptr(screen)==session.screen:
            for area in screen.areas:
                if _ptr(area)==session.viewport or (session.target.kind=="MODIFIER" and area.type=="PROPERTIES"):
                    area.tag_redraw()
            break


def _tick():
    windows={_ptr(w):w for w in bpy.context.window_manager.windows} if bpy.context.window_manager else {}
    now=monotonic()
    for key, session in tuple(_SESSIONS.items()):
        win=windows.get(key)
        if win is None or now>=session.expires or not _match(win,session):
            _SESSIONS.pop(key,None)
            _redraw_identity(session)
    return .22 if _SESSIONS else None


def start(context, key, step, validator):
    win=getattr(context,"window",None)
    area=getattr(context,"area",None)
    target=target_for(validator)
    stop(context)
    if (not target or not win or not area or area.type!="VIEW_3D"
            or context.scene!=win.scene or area not in win.screen.areas[:]):
        return False
    session=Session(_ptr(win),_ptr(win.screen),_ptr(win.workspace),_ptr(win.scene),_ptr(area),
                    key,step,monotonic()+DURATION,target)
    _SESSIONS[session.window]=session
    _redraw_identity(session)
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick,first_interval=.22)
    return True


def stop(context):
    session=_SESSIONS.pop(_ptr(getattr(context,"window",None)),None)
    if session:
        _redraw_identity(session)
    if not _SESSIONS and bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)


@persistent
def clear_all(_unused=None):
    old=tuple(_SESSIONS.values())
    _SESSIONS.clear()
    for session in old:
        _redraw_identity(session)
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)


def draw_header_badge(self,context):
    session=current(context)
    if not session or session.target.kind!="OVERLAY" or available_region(context,session)!=context.area:
        return
    row=self.layout.row(align=True)
    row.alert=True
    row.label(text=localization.tr("提示：找重疊雙圓",context),icon="OVERLAY")


def draw_property_badge(self,context):
    session=current(context,viewport_only=False)
    if not session or session.target.kind!="MODIFIER" or available_region(context,session)!=context.area:
        return
    row=self.layout.row(align=True)
    row.alert=True
    row.label(text=localization.tr(session.target.title,context),icon="MODIFIER")


def _outline(region):
    w,h=region.width,region.height
    if w<96 or h<12:
        return
    color=(1.,.68,.16,.94)
    overlay._draw_rect(1,1,w-2,2,color)
    overlay._draw_rect(1,h-3,w-2,2,color)
    overlay._draw_rect(1,1,2,h-2,color)
    overlay._draw_rect(w-3,1,2,h-2,color)


def _clear_card_position(canvas,width,height,occupied):
    left,right=canvas.x,canvas.x+canvas.w-width
    bottom,top=canvas.y+5,canvas.y+canvas.h-height
    levels=sorted({bottom,*(r.y+r.h+5 for r in occupied)})
    for y in levels:
        if not bottom<=y<=top:
            continue
        for x in dict.fromkeys((left,right)):
            if not any(x<r.x+r.w and x+width>r.x and y<r.y+r.h and y+height>r.y
                       for r in occupied):
                return x,y
    return None


def _viewport_card(context,session):
    region=context.region
    canvas=cards.canvas_for(context.area,region)
    if canvas.w<215 or canvas.h<120:
        return
    width=min(420,canvas.w)
    view=cards.view(context)
    current=view and view.stamp==cards.native_stamp(context.area,region,canvas)
    occupied=tuple(v.card for v in view.layouts.values()) if current else ()
    path=overlay._wrap_pixels(session.target.path,width-27,13.)[:2]
    title=overlay._wrap_pixels(session.target.title,width-27,15.)[:2]
    height=56+len(path)*18+len(title)*20
    position=_clear_card_position(canvas,width,height,occupied)
    if position is None:
        return  # Native outline plus the N-panel diagram remain available.
    x,y=position
    overlay._draw_rect(x,y,width,height,(.085,.055,.025,.91))
    overlay._draw_rect(x,y,4,height,(1.,.68,.16,1.))
    cursor=y+height-22
    overlay._draw_text_line("UI 提示｜圖示位置請看 N 側欄",x+13,cursor,12.,(1.,.73,.38,1.))
    cursor-=24
    for line in title:
        overlay._draw_text_line(line,x+13,cursor,15.,(1.,.94,.82,1.))
        cursor-=20
    for line in path:
        overlay._draw_text_line(line,x+13,cursor,13.,(.93,.92,.9,1.))
        cursor-=18


def _draw(kind):
    if kind in _RENDER_FAILURES:
        return
    context=bpy.context
    session=current(context,viewport_only=(kind!="PROPS"))
    if not session or context.region is None:
        return
    if kind=="HEADER" and (session.target.kind!="OVERLAY" or available_region(context,session)!=context.area):
        return
    if kind=="PROPS" and (session.target.kind!="MODIFIER" or available_region(context,session)!=context.area):
        return
    changed=False
    try:
        gpu.state.blend_set("ALPHA")
        changed=True
        if kind=="CARD":
            _viewport_card(context,session)
        else:
            _outline(context.region)
    except Exception as error:
        _RENDER_FAILURES.add(kind)
        print(f"[Blender 建模教練] UI 定位圖形不可用，保留側欄指引：{error!r}")
    finally:
        if changed:
            gpu.state.blend_set("NONE")


class BT_OT_dismiss_hint_locator(Operator):
    bl_idname="bt.dismiss_hint_locator"
    bl_label="關閉定位框"
    bl_description="只關閉暫時的 UI 定位；文字提示仍保留"

    def execute(self,context):
        stop(context)
        return {"FINISHED"}


def register():
    bpy.utils.register_class(BT_OT_dismiss_hint_locator)
    bpy.types.VIEW3D_HT_header.append(draw_header_badge)
    bpy.types.PROPERTIES_HT_header.append(draw_property_badge)
    bpy.app.handlers.load_pre.append(clear_all)
    for space,kind,region in ((bpy.types.SpaceView3D,"CARD","WINDOW"),
                              (bpy.types.SpaceView3D,"HEADER","HEADER"),
                              (bpy.types.SpaceProperties,"PROPS","WINDOW")):
        try:
            handler=space.draw_handler_add(_draw,(kind,),region,"POST_PIXEL")
            _HANDLES.append((space,handler,region))
        except (RuntimeError,TypeError,ValueError):
            _RENDER_FAILURES.add(kind)


def unregister():
    clear_all()
    if clear_all in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(clear_all)
    bpy.types.PROPERTIES_HT_header.remove(draw_property_badge)
    bpy.types.VIEW3D_HT_header.remove(draw_header_badge)
    for space,handler,region in reversed(_HANDLES):
        space.draw_handler_remove(handler,region)
    _HANDLES.clear()
    _RENDER_FAILURES.clear()
    bpy.utils.unregister_class(BT_OT_dismiss_hint_locator)
