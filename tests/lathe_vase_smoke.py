"""Native mesh extrusion and live Screw cases through the course's sidebar operator."""
from importlib import import_module
from math import radians
import os
from pathlib import Path
import sys

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
lessons=import_module(base+".lessons")
cat=import_module(base+".catalog")
helpers=import_module(base+".modifier_help")
sc=bpy.context.scene


def snapshot():
    return (
        tuple(tuple(v.co) for v in o.data.vertices),tuple(tuple(e.vertices) for e in o.data.edges),
        tuple(tuple(p.vertices) for p in o.data.polygons),tuple(m.name for m in o.modifiers),
        tuple(x.name for x in bpy.context.selected_objects),
    )


def check(ok,word):
    bpy.context.view_layer.update()
    before=snapshot()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),sc.bt_lathe_vase.feedback
    assert word in sc.bt_lathe_vase.feedback,sc.bt_lathe_vase.feedback
    assert snapshot()==before


assert cat.track_for("lathe_vase")=="HARD" and len(lessons.COURSE_ORDER)>=33
assert "生成（Generate）→ 螺旋（Screw）" in helpers.STEP_ROUTES["lathe_shell"].path
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="lathe_vase")
bpy.ops.mesh.primitive_cylinder_add()
o=bpy.context.object
check(False,"不先做面")
bpy.ops.mesh.primitive_cube_add()
o=bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_mode(type="VERT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.merge(type="CENTER")
for vector in ((.75,0,0),(.35,0,.7),(-.40,0,.95),(.08,0,.20)):
    bpy.ops.mesh.extrude_verts_indiv()
    bpy.ops.transform.translate(value=vector,orient_type="GLOBAL")
bpy.ops.object.mode_set(mode="OBJECT")
assert len(o.data.vertices)==5 and len(o.data.edges)==4 and not o.data.polygons
coords=tuple(tuple(v.co) for v in o.data.vertices)
check(True,"保留可編輯")
check(False,"保留一個啟用")
mod=o.modifiers.new("World's nicest vase","SCREW")
mod.axis="X"
check(False,"局部 Z")
mod.axis="Z"
mod.steps=24
mod.screw_offset=.2
check(False,"沒有螺旋升距")
mod.screw_offset=0
mod.angle=radians(275)
check(False,"沒有螺旋升距")
mod.angle=radians(360)
mod.use_merge_vertices=False
check(False,"沒有焊成")
assert "24 個點" in sc.bt_lathe_vase.inspection_actual
mod.use_merge_vertices=True
mod.steps=8
check(False,"分段太少")
mod.steps=24
# There are two consistently wound variants; exactly one has the outside out.
mod.use_normal_flip=False
bpy.context.view_layer.update()
first=bpy.ops.bt.check_step()
if first=={"FINISHED"}:
    bpy.ops.bt.go_to_step(step_index=1)
    mod.use_normal_flip=True
    check(False,"方向朝內")
    mod.use_normal_flip=False
else:
    assert "方向朝內" in sc.bt_lathe_vase.feedback
    mod.use_normal_flip=True
check(True,"只留一圈瓶口")
assert coords==tuple(tuple(v.co) for v in o.data.vertices) and not o.data.polygons
assert sc.bt_lesson.started and sc.bt_lathe_vase.completed

# A genuine alternate silhouette with the same editable recipe should pass:
# widen only the abdominal ring; change the steps and do
# not rely on a canned expected radius or visible modifier label.
bpy.ops.bt.go_to_step(step_index=1)
belly=max(o.data.vertices,key=lambda v:v.co.x)
belly.co.x+=.18
o.data.update()
o.update_tag(refresh={"DATA"})
mod.steps=32
check(True,"只留一圈瓶口")
bpy.ops.bt.go_to_step(step_index=1)
inner=min(o.data.vertices,key=lambda v:abs(v.co.x)).index
o.data.vertices[inner].co.x=.010
o.data.update()
o.update_tag(refresh={"DATA"})
mod.merge_threshold=.001
check(False,"沒有焊成")
assert "32 個點" in sc.bt_lathe_vase.inspection_actual
o.data.vertices[inner].co.x=0
o.data.update()
o.update_tag(refresh={"DATA"})
check(True,"只留一圈瓶口")
print("BLENDER_TUTOR_V0340_LATHE_VASE_OK",bpy.app.version_string)
