"""Test native Circle/extrude and live Simple Deform against geometric checks."""
from importlib import import_module
from math import radians
import os
from pathlib import Path
import sys

import bmesh
import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
assert len(import_module(base+".lessons").COURSE_ORDER)==43
assert import_module(base+".catalog").track_for("elbow_sleeve")=="ORGANIC"
assert import_module(base+".lesson_search").results("手肘")==("elbow_sleeve",)
sc=bpy.context.scene
s=sc.bt_elbow_sleeve

def sleeve(steps,sides=8,radius=.25):
    bpy.ops.mesh.primitive_circle_add(vertices=sides,radius=radius,fill_type="NOTHING")
    o=bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.transform.translate(value=(0,0,-sum(steps)/2))
    for dz in steps:
        bpy.ops.mesh.extrude_edges_move(TRANSFORM_OT_translate={"value":(0,0,dz)})
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bm=bmesh.from_edit_mesh(o.data)
    if sum(f.normal.xy.dot(f.calc_center_median().xy) for f in bm.faces)<0:
        bpy.ops.mesh.flip_normals()
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    return o

def check(o,ok,term):
    bpy.context.view_layer.update()
    before=(tuple(tuple(v.co) for v in o.data.vertices),
            tuple(tuple(f.vertices) for f in o.data.polygons))
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),(s.feedback,s.inspection_actual)
    assert term in s.feedback,s.feedback
    assert before==(tuple(tuple(v.co) for v in o.data.vertices),
                    tuple(tuple(f.vertices) for f in o.data.polygons))

bpy.ops.bt.start_lesson(lesson_key="elbow_sleeve")
o=sleeve([3])
check(o,False,"只有兩個端環")
o=sleeve([.3,.25,.2,1.5,.2,.25,.3],sides=8)
check(o,False,"缺少置中環")
o=sleeve([.7,.45,.35,.35,.45,.7])
check(o,True,"兩端開口")
assert s.target==o
check(o,False,"保留一個")
m=o.modifiers.new("Practice elbow bend","SIMPLE_DEFORM")
m.deform_method="BEND"
m.deform_axis="Z"; m.angle=radians(65); m.limits=(.16,.84)
check(o,False,"首尾沒有")
m.deform_axis="X"
check(o,True,"共同分攤")
assert s.completed
bpy.ops.bt.go_to_step(step_index=1)
m.deform_axis="Y"
m.angle=radians(-63)
m.limits=(.15,.85)
check(o,True,"共同分攤")
bpy.ops.bt.go_to_step(step_index=1)
m.angle=radians(15)
check(o,False,"首尾沒有")
m.angle=radians(78)
m.limits=(.39,.61)
check(o,False,"不夠集中")
for v in o.data.vertices:
    v.co.x*=1.57
    v.co.y*=1.57
o.data.update()
m.angle=radians(65)
m.limits=(.38,.62)
check(o,False,"內側被壓扁")
assert "38%" in s.inspection_actual

assert bpy.ops.bt.reset_lesson()=={"FINISHED"}
assert bpy.ops.bt.start_lesson(lesson_key="elbow_sleeve")=={"FINISHED"}
o=sleeve([.55,.42,.28,.25,.25,.28,.42,.55],sides=10,radius=.28)
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(o.data)
bmesh.ops.triangulate(bm,faces=[next(iter(bm.faces))])
bmesh.update_edit_mesh(o.data)
bpy.ops.object.mode_set(mode="OBJECT")
check(o,False,"四邊面")
o=sleeve([.55,.42,.28,.25,.25,.28,.42,.55],sides=10,radius=.28)
check(o,True,"9 個截環")
m=o.modifiers.new("Alternative round sleeve","SIMPLE_DEFORM")
m.deform_method="BEND"
m.deform_axis="Y"
m.angle=radians(-60)
m.limits=(.16,.84)
check(o,True,"共同分攤")
print("BLENDER_TUTOR_V0470_ELBOW_SLEEVE_OK",bpy.app.version_string)
