"""Verify actual native shade commands and evaluated corner normals in Blender."""
from importlib import import_module
from math import radians
import os
from pathlib import Path
import sys

import bmesh
import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
lessons=import_module(base+".lessons")
cat=import_module(base+".catalog")
sc=bpy.context.scene


def snapshot(obj):
    return (obj.name,tuple(tuple(v.co) for v in obj.data.vertices),
            tuple((tuple(f.vertices),f.use_smooth,f.select) for f in obj.data.polygons),
            tuple((tuple(e.vertices),e.use_edge_sharp,e.select) for e in obj.data.edges),
            tuple((m.name,m.type) for m in obj.modifiers),
            tuple(o.name for o in bpy.context.selected_objects))


def check(ok,word):
    obj=bpy.context.active_object
    bpy.context.view_layer.update()
    prior=snapshot(obj)
    expected={"FINISHED"} if ok else {"CANCELLED"}
    assert bpy.ops.bt.check_step()==expected,sc.bt_shading_knob.feedback
    assert word in sc.bt_shading_knob.feedback,sc.bt_shading_knob.feedback
    assert snapshot(obj)==prior


def knob():
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,depth=1.2,end_fill_type="NGON")
    return bpy.context.object


assert len(lessons.COURSE_ORDER)>=30 and cat.track_for("shading_knob")=="HARD"
assert bpy.ops.object.shade_auto_smooth.get_rna_type().name=="Shade Auto Smooth"
assert bpy.ops.mesh.faces_shade_flat.get_rna_type().name=="Shade Flat"
assert bpy.ops.mesh.mark_sharp.get_rna_type().name=="Mark Sharp"
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="shading_knob")
bpy.ops.mesh.primitive_cylinder_add(vertices=32,end_fill_type="NOTHING")
check(False,"面朝外")
o=knob()
check(True,"面朝外")
assert sc.bt_shading_knob.target==o
check(False,"一格一格")
assert "32／32" in sc.bt_shading_knob.inspection_actual
bpy.ops.object.shade_smooth()
check(False,"被拉向側壁")
assert "上 32、下 32" in sc.bt_shading_knob.inspection_actual

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_mode(type="FACE")
bpy.ops.mesh.select_all(action="DESELECT")
bm=bmesh.from_edit_mesh(o.data)
for f in bm.faces:
    if abs(f.normal.z)>.99:
        f.select_set(True)
bmesh.update_edit_mesh(o.data)
bpy.ops.mesh.faces_shade_flat()
bpy.ops.object.mode_set(mode="OBJECT")
check(True,"保持平坦")

# A fabricated constant normal field can be continuous but is not radial.
assert bpy.ops.bt.go_to_step(step_index=1)=={"FINISHED"}
original=[tuple(n.vector) for n in o.data.corner_normals]
corrupt=original.copy()
for f in o.data.polygons:
    if abs(f.normal.z)<.1:
        for i in f.loop_indices:
            corrupt[i]=(0,0,1)
o.data.normals_split_custom_set(corrupt)
check(False,"沒有朝向圓柱外側")
o.data.normals_split_custom_set(original)
check(True,"保持平坦")

# Start a fresh target without deleting the learner's completed model.
bpy.ops.bt.reset_lesson()
bpy.ops.bt.start_lesson(lesson_key="shading_knob")
new=knob()
check(True,"面朝外")
bpy.ops.object.shade_auto_smooth(angle=radians(5))
check(False,"側壁有銳利分裂")
assert "32／32" in sc.bt_shading_knob.inspection_actual
bpy.ops.object.shade_auto_smooth(use_auto_smooth=False)
bpy.ops.object.shade_auto_smooth(angle=radians(30))
check(True,"保持平坦")
assert any(m.type=="NODES" for m in new.modifiers)
bpy.ops.bt.go_to_step(step_index=1)
# The safe optional bevel is a real modifier shape: apply it in viewport
# before the angle assessment so the node sees the beveled edges.
bevel=new.modifiers.new("Optional rim highlight","BEVEL")
bevel.limit_method="ANGLE"
bevel.width=.035
bevel.segments=2
new.modifiers.move(len(new.modifiers)-1,0)
# The conventional 30° cutoff may smooth the smaller bevel steps. If the
# cap leans, mark the cap faces flat; test preserving both via that route.
check(False,"被拉向側壁")
bpy.ops.object.shade_auto_smooth(use_auto_smooth=False)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_mode(type="FACE")
bpy.ops.mesh.select_all(action="DESELECT")
bm=bmesh.from_edit_mesh(new.data)
for f in bm.faces:
    if abs(f.normal.z)>.99:
        f.select_set(True)
bmesh.update_edit_mesh(new.data)
bpy.ops.mesh.faces_shade_flat()
bpy.ops.object.mode_set(mode="OBJECT")
check(True,"保持平坦")
assert sc.bt_lesson.started and sc.bt_shading_knob.completed
print("BLENDER_TUTOR_V0310_SHADING_KNOB_OK",bpy.app.version_string)
