"""Ensure measured feedback survives compact line layout and the wider reader."""
from importlib import import_module
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
ui=import_module(base+".ui")
columns=import_module(base+".textlayout").columns
sc=bpy.context.scene


class Log:
    def __init__(self): self.lines=[];self.ops=[]
    def box(self): return self
    def label(self,text,**kw): self.lines.append(text)
    def operator(self,key,**kw):self.ops.append(key)


def verify(st,step,width):
    before=st.inspection_actual, st.inspection_suggestion,st.step_index
    layout=Log()
    ui._draw_feedback(layout,st,step,width,expand_failure=True)
    compact="".join(layout.lines).replace(" ","")
    for t in (st.inspection_actual,st.inspection_suggestion):
        assert t.replace(" ","") in compact,(t,layout.lines)
    assert all(columns(s)<=max(14,width*2-12) for s in layout.lines[1:])
    assert layout.ops==["bt.read_check_details"]
    expanded=Log()
    ui.BT_OT_read_check_details.draw(NS(layout=expanded),bpy.context)
    assert st.inspection_actual.replace(" ","") in "".join(expanded.lines).replace(" ","")
    assert max(columns(s) for s in expanded.lines[1:])<=54
    assert (st.inspection_actual, st.inspection_suggestion,st.step_index)==before


bpy.ops.bt.start_lesson(lesson_key="table_basics")
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"CANCELLED"}
st=sc.bt_lesson
step=import_module(base+".lessons").get_steps("table_basics")[1]
for width in (12,19,31):
    verify(st,step,width)
# Preserve the original source data also for a terminal-size actual failure.
cube=bpy.context.active_object
cube.dimensions=(6,3.2,.3);cube.location.z=2.15
bpy.context.view_layer.update()
assert bpy.ops.bt.check_step()=={"FINISHED"}
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
assert bpy.ops.bt.check_step()=={"FINISHED"}
bpy.ops.mesh.primitive_cube_add(location=(2.6,1.2,1.))
leg=bpy.context.active_object
leg.scale=(.175,.175,2.)
bpy.context.view_layer.update()
assert bpy.ops.bt.check_step()=={"CANCELLED"}
step=import_module(base+".lessons").get_steps("table_basics")[3]
for width in (12,19):
    verify(st,step,width)
assert ui.BT_OT_read_check_details.poll(bpy.context)
assert bpy.ops.bt.go_to_step(step_index=0)=={"FINISHED"}
assert not ui.BT_OT_read_check_details.poll(bpy.context)
print("BLENDER_TUTOR_V0660_CHECK_DETAILS_OK",bpy.app.version_string)
