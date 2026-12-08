"""Non-blocking lesson card drawn directly over the 3D Viewport."""

from __future__ import annotations

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader

from .lessons import get_steps
from .properties import lesson_id, lesson_state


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
    lines: list[str] = []
    current = ""
    for char in text:
        candidate = current + char
        if current and blf.dimensions(_FONT_ID, candidate)[0] > max_width:
            lines.append(current.rstrip())
            current = char.lstrip()
        else:
            current = candidate
    if current:
        lines.append(current.rstrip())
    return lines or [""]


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


def _draw_lesson_card_impl():
    context = bpy.context
    if context.area is None or context.area.type != "VIEW_3D" or context.region is None:
        return
    scene = context.scene
    if scene is None or not hasattr(scene, "bt_lesson"):
        return
    state = lesson_state(scene)
    if not state.started or not state.overlay_visible:
        return

    region = context.region
    if region.width < 360 or region.height < 300:
        return

    scale = max(0.85, min(1.35, context.preferences.system.ui_scale))
    margin = 24 * scale
    card_width = min(520 * scale, max(330 * scale, region.width * 0.38))
    card_width = min(card_width, region.width - margin * 2)
    padding = 22 * scale
    text_width = card_width - padding * 2
    steps = get_steps(lesson_id(scene))
    step = steps[min(state.step_index, len(steps) - 1)]
    body_lines = _lesson_lines(step, text_width, scale)

    goal_lines = _wrap_pixels(step.goal, text_width, 17 * scale)
    feedback_lines = _wrap_pixels(state.feedback, text_width, 14 * scale) if state.feedback else []
    shortcut_text = "　".join(step.shortcuts[:3])
    shortcut_lines = _wrap_pixels(shortcut_text, text_width, 13 * scale)

    line_height = 23 * scale
    content_height = (
        82 * scale
        + len(goal_lines) * 24 * scale
        + len(body_lines) * line_height
        + len(shortcut_lines) * 20 * scale
        + (len(feedback_lines) * 20 * scale + 34 * scale if feedback_lines else 0)
    )
    card_height = min(content_height + padding * 2, region.height - margin * 2)
    x = margin
    top = region.height - margin
    y = top - card_height

    gpu.state.blend_set("ALPHA")
    _draw_rect(x + 5 * scale, y - 5 * scale, card_width, card_height, (0.0, 0.0, 0.0, 0.28))
    _draw_rect(x, y, card_width, card_height, (0.055, 0.065, 0.078, 0.94))
    _draw_rect(x, top - 5 * scale, card_width, 5 * scale, (0.94, 0.36, 0.08, 1.0))

    cursor_y = top - padding - 17 * scale
    _draw_text_line(
        f"步驟 {state.step_index + 1} / {len(steps)}",
        x + padding,
        cursor_y,
        13 * scale,
        (1.0, 0.58, 0.25, 1.0),
        "bold",
    )
    cursor_y -= 31 * scale
    _draw_text_line(step.title, x + padding, cursor_y, 22 * scale, (1.0, 1.0, 1.0, 1.0), "bold")
    cursor_y -= 32 * scale

    for line in goal_lines:
        _draw_text_line(line, x + padding, cursor_y, 17 * scale, (0.9, 0.92, 0.95, 1.0))
        cursor_y -= 24 * scale

    cursor_y -= 8 * scale
    for line, _kind in body_lines:
        if cursor_y < y + padding + 90 * scale:
            break
        _draw_text_line(line, x + padding, cursor_y, 15 * scale, (0.78, 0.81, 0.86, 1.0))
        cursor_y -= line_height

    cursor_y -= 6 * scale
    _draw_text_line("快捷鍵", x + padding, cursor_y, 12 * scale, (1.0, 0.58, 0.25, 1.0), "bold")
    cursor_y -= 21 * scale
    for line in shortcut_lines:
        _draw_text_line(line, x + padding, cursor_y, 13 * scale, (0.95, 0.95, 0.95, 1.0))
        cursor_y -= 20 * scale

    if feedback_lines and cursor_y > y + padding + 28 * scale:
        cursor_y -= 8 * scale
        feedback_color = (1.0, 0.73, 0.35, 1.0) if state.feedback_kind != "ERROR" else (1.0, 0.42, 0.38, 1.0)
        _draw_text_line("提示" if state.feedback_kind == "HINT" else "檢查結果", x + padding, cursor_y, 12 * scale, feedback_color, "bold")
        cursor_y -= 20 * scale
        for line in feedback_lines:
            if cursor_y < y + padding:
                break
            _draw_text_line(line, x + padding, cursor_y, 14 * scale, (0.9, 0.9, 0.92, 1.0))
            cursor_y -= 20 * scale

    progress = (sum(bool(state.step_done[index]) for index in range(len(steps))) / len(steps))
    _draw_rect(x, y, card_width, 3 * scale, (0.2, 0.22, 0.26, 1.0))
    _draw_rect(x, y, card_width * progress, 3 * scale, (0.94, 0.36, 0.08, 1.0))
    gpu.state.blend_set("NONE")
    blf.disable(_FONT_ID, blf.SHADOW)


def draw_lesson_card():
    try:
        _draw_lesson_card_impl()
    except Exception as error:
        scene = getattr(bpy.context, "scene", None)
        if scene is not None and hasattr(scene, "bt_lesson"):
            state = lesson_state(scene)
            state.overlay_visible = False
            state.feedback_kind = "ERROR"
            state.feedback = "視窗教學卡發生繪圖錯誤，已自動關閉。請使用頂部的教練控制，並回報此問題。"
        print(f"[Blender 建模教練] 視窗教學卡已安全關閉：{error!r}")


def register():
    global _DRAW_HANDLE
    if _DRAW_HANDLE is None:
        _DRAW_HANDLE = bpy.types.SpaceView3D.draw_handler_add(draw_lesson_card, (), "WINDOW", "POST_PIXEL")


def unregister():
    global _DRAW_HANDLE
    if _DRAW_HANDLE is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW_HANDLE, "WINDOW")
        _DRAW_HANDLE = None
