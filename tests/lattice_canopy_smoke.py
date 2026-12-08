"""Exercise actual Blender Lattice evaluation and reject failed control patterns."""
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
help_=import_module(base+".modifier_help")
sc=bpy.context.scene


def snapshot(obj,cage=None):
    return (obj.name,tuple(tuple(v.co) for v in obj.data.vertices),
            tuple(tuple(f.vertices) for f in obj.data.polygons),
            tuple((m.name,m.type,m.show_viewport) for m in obj.modifiers),
            None if cage is None else tuple(tuple(v.co_deform) for v in cage.data.points),
            tuple(o.name for o in bpy.context.selected_objects))


def check(ok,message):
    bpy.context.view_layer.update()
    before=snapshot(panel,cage)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),sc.bt_lattice_canopy.feedback
    assert message in sc.bt_lattice_canopy.feedback,sc.bt_lattice_canopy.feedback
    assert before==snapshot(panel,cage)


def select(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj


def control(fn):
    for p in cage.data.points:
        p.co_deform=(p.co.x,p.co.y,p.co.z+fn(p))
    cage.data.update_tag()
    bpy.context.view_layer.update()


assert cat.track_for("lattice_canopy")=="HARD" and len(lessons.COURSE_ORDER)>=32
assert "變形（Deform）→ 晶格（Lattice）" in help_.STEP_ROUTES["lattice_arch"].path
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="lattice_canopy")
bpy.ops.mesh.primitive_plane_add()
panel=bpy.context.active_object
cage=None
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.transform.resize(value=(3,1,1))
bpy.ops.object.mode_set(mode="OBJECT")
check(False,"至少分 7 段")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.subdivide(number_cuts=7)
bpy.ops.object.mode_set(mode="OBJECT")
assert len(panel.data.vertices)==81
check(True,"完整格線")
check(False,"需要一個啟用的 Lattice")
bpy.ops.object.add(type="LATTICE")
cage=bpy.context.active_object
cage.scale=(6.4,2.4,1)
cage.data.points_u=5
cage.data.interpolation_type_u="KEY_BSPLINE"
mod=panel.modifiers.new("Untitled deformation","LATTICE")
mod.object=cage
select(panel)
check(False,"居中的上拱")
cage.location.x=2
check(False,"原始範圍外")
cage.location.x=0
cage.rotation_euler.z=radians(90)
check(False,"U 軸沒有沿")
cage.rotation_euler.z=0

control(lambda p:2 if abs(p.co.x)<.001 and p.co.y<0 else 0)
check(False,"同一排")
assert "單排最大高低差" in sc.bt_lattice_canopy.inspection_actual
control(lambda p:.05 if abs(p.co.x)<.001 else 0)
check(False,"居中的上拱")
control(lambda p:-2 if abs(p.co.x)<.001 else 0)
check(False,"居中的上拱")
cage.data.interpolation_type_u="KEY_LINEAR"
control(lambda p:2 if abs(p.co.x)<.001 else 0)
check(False,"明顯尖折")
cage.data.interpolation_type_u="KEY_BSPLINE"
control(lambda p:0)
# Replay the actual beginner action in the cage's Edit Mode. Native
# B/Alt+Z require a foreground mouse, so use equivalent exact point selection.
select(cage)
for p in cage.data.points:
    p.select=abs(p.co.x)<.001
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.transform.translate(value=(0,0,2),orient_type="GLOBAL")
bpy.ops.object.mode_set(mode="OBJECT")
assert sum(p.co_deform.z-p.co.z>1.9 for p in cage.data.points)==4
select(panel)
check(True,"順接的上拱")
assert max(abs(v.co.z) for v in panel.data.vertices)<1e-7
assert mod.show_viewport and mod.object==cage and sc.bt_lattice_canopy.completed
assert sc.bt_lesson.started
bpy.ops.bt.go_to_step(step_index=1)
mod.show_viewport=False
check(False,"需要一個啟用的 Lattice")
mod.show_viewport=True
# Rotate and translate both objects together: results are local to the work, not
# a requirement that the instructor's world-origin pose be preserved.
panel.rotation_euler.z=cage.rotation_euler.z=radians(23)
panel.location=cage.location=(5,-3,2)
check(True,"順接的上拱")
# Removing one face preserves the outside dimensions and vert count, but
# the training grid must remain complete underneath the live modifier.
import bmesh
bpy.ops.bt.go_to_step(step_index=1)
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(panel.data)
hole=next(f for f in bm.faces if abs(f.calc_center_median().x)<.6 and abs(f.calc_center_median().y)<.6)
bmesh.ops.delete(bm,geom=[hole],context="FACES_ONLY")
bmesh.update_edit_mesh(panel.data)
bpy.ops.object.mode_set(mode="OBJECT")
check(False,"有缺面")
print("BLENDER_TUTOR_V0330_LATTICE_CANOPY_OK",bpy.app.version_string)
