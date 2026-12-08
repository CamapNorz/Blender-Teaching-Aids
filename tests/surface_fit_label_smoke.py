"""Real Blender mesh/shrinkwrap evaluation and clearance through course operators."""
from importlib import import_module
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
checks=import_module(base+".surface_fit_checks")
sc=bpy.context.scene
state=sc.bt_surface_fit_label


def check(expected,word):
    bpy.context.view_layer.update()
    def model():
        return tuple((o.name,tuple(o.location),tuple(o.data.vertices[0].co) if o.data.vertices else (),
                      len(o.data.polygons),tuple(m.name for m in o.modifiers))
                     for o in sc.objects if o.type=="MESH")
    before=model()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if expected else {"CANCELLED"}), state.feedback
    assert word in state.feedback,state.feedback
    assert model()==before


assert len(lessons.COURSE_ORDER)==36 and cat.track_for("surface_fit_label")=="ORGANIC"
assert helpers.STEP_ROUTES["surface_fit_patch"].type=="SHRINKWRAP"
assert "FACE_PROJECT" in bpy.types.ToolSettings.bl_rna.properties["snap_elements"].enum_items.keys()
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="surface_fit_label")
bpy.ops.mesh.primitive_cube_add()
check(False,"頂部有弧度")
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5,segments=32,ring_count=16)
target=bpy.context.object
target.name="Curved example housing"
check(True,"記錄圓弧目標")
assert state.target==target
frame=checks._frame(bpy.context,target)
bpy.ops.mesh.primitive_cube_add()
guide=bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.merge(type="CENTER")
bpy.ops.transform.translate(value=(.55,.1,1.95))
check(False,"略偏一側")
bpy.ops.object.mode_set(mode="OBJECT")
# Measure the actual point that native mouse Face Project is meant to hit.
# This does not simulate foreground mouse snapping or claim to check its key.
guide.location=frame.vertical(.55,.10)-guide.data.vertices[0].co
check(True,"定位點貼住")
assert state.practice_target==guide

bpy.ops.mesh.primitive_plane_add(location=(.55,.10,1.72))
panel=bpy.context.object
panel.dimensions=(.90,.72,0)
bpy.context.view_layer.update()
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.subdivide(number_cuts=3)
bpy.ops.object.mode_set(mode="OBJECT")
assert len(panel.data.vertices)==25 and len(panel.data.polygons)==16

panel.location.x-=.65
check(False,"沒有擺在")
panel.location.x+=.65
check(False,"需要一個啟用的 Shrinkwrap")
m=panel.modifiers.new("Valid without canned label","SHRINKWRAP")
m.wrap_method="PROJECT"
m.wrap_mode="ABOVE_SURFACE"
m.use_project_z=True
m.use_negative_direction=False
m.use_positive_direction=True
m.target=target
m.offset=.025
check(False,"仍太平")

m.use_negative_direction=True
m.use_positive_direction=False
m.offset=0
check(False,"小間隙")
assert "太貼或穿入" in state.inspection_actual
# All vertices can clear the minimum by themselves while tessellated
# face interiors still approach the curved target too closely.
m.offset=.008
bpy.context.view_layer.update()
evolved=panel.evaluated_get(bpy.context.evaluated_depsgraph_get())
points=[evolved.matrix_world @ v.co for v in evolved.data.vertices]
assert all((p-n).dot(norm)>.0035*frame.radius for p in points
           for n,norm,_,_ in [frame.tree.find_nearest(p,frame.radius)])
check(False,"小間隙")
m.offset=.24
check(False,"小間隙")
assert "太遠" in state.inspection_actual
m.offset=.025
check(True,"基礎仍是平板")
assert state.completed and sc.bt_lesson.started
assert all(abs(v.co.z)<1e-6 for v in panel.data.vertices) and m.target==target and m.show_viewport

assert bpy.ops.bt.go_to_step(step_index=2)=={"FINISHED"}
m.wrap_method="NEAREST_SURFACEPOINT"
panel.location.z=1.58
check(True,"基礎仍是平板")
print("BLENDER_TUTOR_V0370_SURFACE_FIT_OK",bpy.app.version_string)
