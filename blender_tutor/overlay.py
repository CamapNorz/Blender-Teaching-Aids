"""Non-blocking lesson card drawn directly over the 3D Viewport."""

from __future__ import annotations

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader

from . import cards, localization, xp
from .lessons import get_steps
from . import history_feedback
from .properties import lesson_id, lesson_state, feedback_is_previous_success
from .textlayout import wrap_tokens


_DRAW_HANDLE = None
_FONT_ID = 0


def _draw_rect(x: float, y: float, width: float, height: float, color):
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    vertices = (
        (x, y),
        (x + width, y),
        (x + width, y + height),
        (x, y + height),
    )
    batch = batch_for_shader(shader, "TRI_FAN", {"pos": vertices})
    shader.uniform_float("color", color)
    batch.draw(shader)


def _set_font(size: float, color, weight: str = "normal"):
    blf.size(_FONT_ID, size)
    blf.color(_FONT_ID, *color)
    if weight == "bold":
        blf.enable(_FONT_ID, blf.SHADOW)
        blf.shadow(_FONT_ID, 3, 0.0, 0.0, 0.0, 0.55)
        blf.shadow_offset(_FONT_ID, 1, -1)
    else:
        blf.disable(_FONT_ID, blf.SHADOW)


def _wrap_pixels(text: str, max_width: float, size: float) -> list[str]:
    blf.size(_FONT_ID, size)
    return wrap_tokens(text,max_width,lambda part:blf.dimensions(_FONT_ID,part)[0])


def _draw_text_line(text: str, x: float, y: float, size: float, color, weight: str = "normal"):
    _set_font(size, color, weight)
    blf.position(_FONT_ID, x, y, 0)
    blf.draw(_FONT_ID, text)


def _lesson_lines(step, text_width: float, scale: float):
    body_size = 15 * scale
    lines: list[tuple[str, str]] = []
    for instruction in step.instructions:
        wrapped = _wrap_pixels(instruction, text_width - 18 * scale, body_size)
        for index, line in enumerate(wrapped):
            lines.append(("• " + line if index == 0 else "  " + line, "body"))
    return lines


def _draw_frame(layout, state, accent, name):
    box=layout.card
    x,y,w,h=box.x,box.y,box.w,box.h
    _draw_rect(x,y,w,h,(.055,.072,.09,.94))
    _draw_rect(x,y+h-4,w,4,accent)
    lock=layout.lock
    _draw_rect(lock.x,lock.y,lock.w,lock.h,(.24,.29,.36,.95) if state.locked else accent)
    # ASCII affordances remain readable even where the system CJK font isn't available.
    _draw_text_line("LOCK" if state.locked else "OPEN",lock.x+5,lock.y+6,10.,(1.,1.,1.,1.) if state.locked else (.12,.15,.19,1.))
    grip=layout.grip
    if not state.locked:
        _draw_rect(grip.x,grip.y,grip.w,grip.h,accent)
        _draw_text_line(":: "+name,grip.x+7,grip.y+6,12.,(.10,.13,.17,1.),"bold")
    else:
        _draw_text_line(name,grip.x+2,grip.y+6,13.,accent,"bold")


def _teach_content(context,canvas,scale):
    state=lesson_state(context.scene)
    key=lesson_id(context.scene)
    steps=get_steps(key)
    index=min(state.step_index,len(steps)-1)
    step=localization.display_step(context.scene,key,index,steps[index],context)
    if step is None:
        return None
    w=min(canvas.w,510*scale,max(215*scale,canvas.w*.41))
    if w<170 or canvas.h<cards.TEACH_MIN_HEIGHT:
        return None
    padding=14*scale
    text_w=w-padding*2
    lines=[(line,17*scale,19*scale,(1.,1.,1.,1.)) for line in _wrap_pixels(step.title,text_w,17*scale)[:2]]
    lines.extend((line,14*scale,17*scale,(.89,.92,.96,1.)) for line in _wrap_pixels(step.goal,text_w,14*scale))
    # Feedback from the current step should stay visible even if a narrow
    # screen clips the lower teaching paragraphs. Prior successes aren't
    # current instructions (e.g. tabletop Scale 1 vs. the new leg).
    notice=history_feedback.current(context.scene)
    shown="" if notice or feedback_is_previous_success(state) else (localization.feedback(state,step) if localization.english(context) else state.feedback)
    if notice:
        lines.extend((line,13*scale,17*scale,(.97,.82,.58,1.))
                     for line in _wrap_pixels(localization.tr(notice,context)+localization.tr("；請重查目前模型。",context),text_w,13*scale))
    if shown and state.feedback_kind=="ERROR":
        lines.extend((line,13*scale,17*scale,(1.,.53,.48,1.))
                     for line in _wrap_pixels(shown,text_w,13*scale))
    if step.shortcuts:
        lines.extend((line,12*scale,16*scale,(.98,.79,.53,1.)) for line in _wrap_pixels(" / ".join(step.shortcuts[:3]),text_w,12*scale))
    lines.extend((line,13*scale,17*scale,(.77,.82,.88,1.)) for line,_ in _lesson_lines(step,text_w,scale))
    if shown and state.feedback_kind!="ERROR":
        lines.extend((line,13*scale,17*scale,(.97,.82,.58,1.))
                     for line in _wrap_pixels(shown,text_w,13*scale))
    # Leave a little vertical travel even when long instructions fill the screen.
    h=min(46+sum(row[2] for row in lines)+10,max(cards.TEACH_MIN_HEIGHT,canvas.h-44.))
    return state,steps,padding,lines,(w,h)


def _paint_teach(view,layout,content):
    state,steps,padding,lines,_=content
    r=layout.card
    _draw_frame(layout,view.cards["TEACH"],(.98,.59,.30,1.),f"{state.step_index+1}/{len(steps)}")
    yy=r.y+r.h-48
    for line,size,advance,color in lines:
        if yy<r.y+14:
            _draw_text_line(localization.tr("N > 教練：完整步驟"),r.x+padding,r.y+8,11.,(.96,.76,.49,1.))
            break
        _draw_text_line(line,r.x+padding,yy,size,color)
        yy-=advance
    progress=sum(bool(state.step_done[i]) for i in range(len(steps)))/len(steps)
    _draw_rect(r.x,r.y,r.w,3,(.23,.30,.38,1.))
    _draw_rect(r.x,r.y,r.w*progress,3,(.98,.59,.30,1.))


def _teach(context,view,canvas,scale,also_xp=False):
    # Draw a standalone teaching card (also used by the text-rendering harness).
    content=_teach_content(context,canvas,scale)
    if content:
        layout=cards.prepare_layout(view,"TEACH",canvas,*content[-1])
        view.layouts["TEACH"]=layout
        _paint_teach(view,layout,content)


def _draw_xp_card(view,layout):
    stats=xp.profile()
    r=layout.card
    _draw_frame(layout,view.cards["XP"],(.36,.88,.76,1.),"XP")
    if r.h<=cards.COMPACT_XP[1]:
        message=f"Lv {stats.level} / {stats.points} XP" if stats.status=="ok" else "XP: --"
        _draw_text_line(message,r.x+11,r.y+9,13.,(.93,.99,.98,1.),"bold")
        return
    if stats.status!="ok":
        _draw_text_line("XP: --",r.x+13,r.y+18,17.,(.93,.99,.98,1.))
        return
    _draw_text_line(f"Lv {stats.level}  /  {stats.points} XP",r.x+13,r.y+26,17.,(.93,.99,.98,1.),"bold")
    bar=r.w-26
    _draw_rect(r.x+13,r.y+12,bar,4,(.22,.34,.38,1.))
    _draw_rect(r.x+13,r.y+12,bar*stats.in_level/xp.LEVEL_XP,4,(.36,.88,.76,1.))


def _draw_lesson_card_impl():
    context=bpy.context
    reg=context.region
    if reg is None or reg.type!="WINDOW" or not context.scene or not hasattr(context.scene,"bt_lesson"):
        return
    view=cards.view(context,create=True)
    if view is None:
        return
    canvas=cards.canvas_for(context.area,reg)
    view.layouts.clear()
    view.stamp=cards.native_stamp(context.area,reg,canvas)
    teach=cards.is_visible(context,view,"TEACH")
    xp_visible=cards.is_visible(context,view,"XP")
    scale=max(.85,min(1.35,context.preferences.system.ui_scale))
    content=_teach_content(context,canvas,scale) if teach else None
    sizes={}
    if content:
        sizes["TEACH"]=content[-1]
    if xp_visible and canvas.w>=cards.COMPACT_XP[0] and canvas.h>=cards.COMPACT_XP[1]:
        sizes["XP"]=(min(230*scale,canvas.w),84.) if canvas.h>=84 else cards.COMPACT_XP
    view.layouts.update(cards.plan_layouts(view,canvas,sizes))
    view.unplaced=tuple(k for k,visible in (("TEACH",teach),("XP",xp_visible))
                        if visible and k not in view.layouts)
    if not view.layouts:
        return
    gpu.state.blend_set("ALPHA")
    try:
        for name,layout in view.layouts.items():
            if name=="TEACH":
                _paint_teach(view,layout,content)
            else:
                _draw_xp_card(view,layout)
    finally:
        gpu.state.blend_set("NONE")
        blf.disable(_FONT_ID,blf.SHADOW)


_DRAW_WARNED=False


def draw_lesson_card():
    global _DRAW_WARNED
    try:
        _draw_lesson_card_impl()
    except Exception as error:
        view=cards.view(bpy.context)
        if view:
            view.layouts.clear()
            view.stamp=None
        if not _DRAW_WARNED:
            _DRAW_WARNED=True
            print(f"[Blender 建模教練] 浮卡圖形不可用，請用 N 側欄：{error!r}")


def register():
    global _DRAW_HANDLE
    if _DRAW_HANDLE is None:
        _DRAW_HANDLE = bpy.types.SpaceView3D.draw_handler_add(draw_lesson_card, (), "WINDOW", "POST_PIXEL")


def unregister():
    global _DRAW_HANDLE
    if _DRAW_HANDLE is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW_HANDLE, "WINDOW")
        _DRAW_HANDLE = None
