"""Use real model checks, and verify native history callbacks' scope and UI."""
from importlib import import_module
import os
from pathlib import Path
import sys

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
h=import_module(base+".history_feedback")
ui=import_module(base+".ui")
xp=import_module(base+".xp")
lessons=import_module(base+".lessons")
c=bpy.context
scene=c.scene
assert not h.current(scene)
assert h._on_undo in bpy.app.handlers.undo_post and h._on_redo in bpy.app.handlers.redo_post


class Log:
    def __init__(self): self.labels=[];self.ops=[]
    def box(self): return self
    def label(self,text,**kw): self.labels.append(text)
    def operator(self,key,**kw): self.ops.append(key)


def drawn():
    l=Log()
    step=lessons.get_steps("table_basics")[scene.bt_lesson.step_index]
    ui._draw_feedback(l,scene.bt_lesson,step,18,expand_failure=True,history=h.current(scene))
    return "".join(l.labels).replace(" ",""),l.ops


assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"FINISHED"}
cube=c.active_object
cube.dimensions=(6,3.2,.3);cube.location.z=2.15
c.view_layer.update()
assert bpy.ops.bt.check_step()=={"FINISHED"}
st=scene.bt_lesson
assert st.step_index==2 and st.target==cube and not st.completed
points=xp.profile().points
assert "上一步已通過" in drawn()[0]
before=tuple(st.step_done),st.target,st.step_index,st.feedback

# Feed the same snapshot that native history produced in the foreground QA.
cube.location.z=0
c.view_layer.update()
h._on_undo(scene)
notes,ops=drawn()
assert h.current(scene)==h.UNDO_TEXT and "復原後尚未重驗" in notes and "上一步已通過" not in notes
assert "當時的紀錄" in notes and "回頭重驗" in notes and not ops
assert (tuple(st.step_done),st.target,st.step_index,st.feedback)==before and xp.profile().points==points

other=bpy.data.scenes.new("Separate scene")
c.window.scene=other
assert not h.current(other)
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert not h.current(other)
c.window.scene=scene
assert h.current(scene)==h.UNDO_TEXT and st.target==cube
cube.location.z=2.15
h._on_redo(scene)
assert "重做後尚未重驗" in drawn()[0] and xp.profile().points==points

# An explicit check is always live: a real scaling error is shown, then
# a subsequent undo blocks the stale wider failure view.
c.view_layer.update()
assert bpy.ops.bt.check_step()=={"CANCELLED"}
assert not h.current(scene) and ui.BT_OT_read_check_details.poll(c)
h._on_undo(scene)
assert not ui.BT_OT_read_check_details.poll(c)
assert "上次檢查" not in drawn()[0] and xp.profile().points==points

# Going back and checking previously passed geometry does not double the XP.
assert bpy.ops.bt.go_to_step(step_index=1)=={"FINISHED"}
assert h.current(scene)==h.UNDO_TEXT
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert not h.current(scene) and st.target==cube and xp.profile().points==points
h._on_undo(scene)
h._on_load(None)
assert not h.current(scene) and st.target==cube and st.step_done[1]
print("BLENDER_TUTOR_V0680_HISTORY_FEEDBACK_OK",bpy.app.version_string)
