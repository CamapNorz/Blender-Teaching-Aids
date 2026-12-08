"""Native Multires subdivide and reshape; the deterministic fixture is not a brush stroke."""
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
assert len(import_module(base+".lessons").COURSE_ORDER)==48
assert import_module(base+".catalog").track_for("multires_plaque")=="SCULPT"
assert import_module(base+".lesson_search").results("Multires")==("multires_plaque",)
sc=bpy.context.scene
state=sc.bt_multires_plaque

def active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active=o

def check(ok,phrase):
    bpy.context.view_layer.update()
    before=tuple(tuple(v.co) for v in o.data.vertices), (m.levels,m.sculpt_levels,m.render_levels)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),(state.feedback,state.inspection_actual)
    assert phrase in state.feedback,(state.feedback,state.inspection_actual)
    assert before==(tuple(tuple(v.co) for v in o.data.vertices),(m.levels,m.sculpt_levels,m.render_levels))


bpy.ops.mesh.primitive_cube_add()
o=bpy.context.object
for v in o.data.vertices:
    v.co.x*=1.5
    v.co.z*=.35
o.data.update()
bpy.ops.bt.start_lesson(lesson_key="multires_plaque")
m=o.modifiers.new("Practice levels", "MULTIRES")
check(False,"建 3 層")
for _ in range(3):
    assert bpy.ops.object.multires_subdivide(modifier=m.name,mode="CATMULL_CLARK")=={"FINISHED"}
m.levels=m.sculpt_levels=1
m.render_levels=2
check(False,"Render 保持 3")
m.render_levels=3
check(True,"24 片四邊面")
assert state.target==o and state.multires_profile
check(False,"沒有清楚的粗形")
m.levels=3
bpy.context.view_layer.update()
ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
mesh=bpy.data.meshes.new_from_object(ev)
donor=bpy.data.objects.new("Deterministic coarse displacement",mesh)
sc.collection.objects.link(donor)
for v in mesh.vertices:
    x,y,z=v.co
    v.co.z+=.18*(max(0,x+.55)/1.8)**2*(.5+.4*z)
mesh.update()
donor.select_set(True)
o.select_set(True)
bpy.context.view_layer.objects.active=o
assert bpy.ops.object.multires_reshape(modifier=m.name)=={"FINISHED"}
active(o)
m.levels=1
check(True,"低階粗形確實改變")
check(False,"Viewport 與 Sculpt 都設 3")
m.levels=m.sculpt_levels=3
check(True,"384 片四邊面")
assert state.completed and "細節筆畫" in state.feedback and len(o.data.polygons)==6
bpy.ops.bt.go_to_step(step_index=2)
original=o.data.vertices[0].co.copy()
o.data.vertices[0].co.x+=.02
o.data.update()
check(False,"低階網格在記錄後被改動")
o.data.vertices[0].co=original
o.data.update()
check(True,"第 3 層")
assert bpy.ops.bt.reset_lesson()=={"FINISHED"}
assert not state.multires_profile and not state.started and len(o.data.polygons)==6 and m.total_levels==3
print("BLENDER_TUTOR_V0540_MULTIRES_OK",bpy.app.version_string)
