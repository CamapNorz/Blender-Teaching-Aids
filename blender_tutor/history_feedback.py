"""Keep native Undo/Redo separate from the last teaching check and its XP."""

from collections import OrderedDict

import bpy
from bpy.app.handlers import persistent

from .properties import lesson_id, lesson_state

_NOTICES=OrderedDict()
UNDO_TEXT="復原後尚未重驗"
REDO_TEXT="重做後尚未重驗"
GUIDE="先前結果是當時的紀錄。確認目前模型後按檢查；可用「上一步」回頭重驗。"


def _key(scene):
    return (getattr(scene,"session_uid",0) or scene.as_pointer(),lesson_id(scene))


def current(scene):
    if scene is None or not hasattr(scene,"bt_lesson"):
        return ""
    return _NOTICES.get(_key(scene),"")


def clear(scene):
    _NOTICES.pop(_key(scene),None)


def _mark(scene,text):
    if scene is None or not hasattr(scene,"bt_lesson"):
        return
    state=lesson_state(scene)
    # An unopened lesson has no feedback to distinguish from live geometry.
    # Clear any notice for a course that was itself restored to unstarted.
    if not state.started:
        clear(scene)
        return
    if state.feedback_step<0 and not any(state.step_done) and not state.completed:
        return
    key=_key(scene)
    _NOTICES[key]=text
    _NOTICES.move_to_end(key)
    while len(_NOTICES)>16:
        _NOTICES.popitem(last=False)


def _from_handler(scene,text):
    # Blender supplies a scene to these callbacks; use the current viewport
    # scene when present because a context switch can restore an undo snapshot.
    actual=getattr(bpy.context,"scene",None)
    _mark(actual if actual is not None else scene,text)
    wm=bpy.context.window_manager
    if wm is not None:
        for window in wm.windows:
            for area in window.screen.areas if window.screen else ():
                if area.type=="VIEW_3D":
                    area.tag_redraw()


@persistent
def _on_undo(scene=None,*_args):
    _from_handler(scene,UNDO_TEXT)


@persistent
def _on_redo(scene=None,*_args):
    _from_handler(scene,REDO_TEXT)


@persistent
def _on_load(*_args):
    _NOTICES.clear()


def register():
    bpy.app.handlers.undo_post.append(_on_undo)
    bpy.app.handlers.redo_post.append(_on_redo)
    bpy.app.handlers.load_pre.append(_on_load)


def unregister():
    bpy.app.handlers.undo_post.remove(_on_undo)
    bpy.app.handlers.redo_post.remove(_on_redo)
    bpy.app.handlers.load_pre.remove(_on_load)
    _on_load()
