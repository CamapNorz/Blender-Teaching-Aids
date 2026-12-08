"""Exercise actual Blender proportional editing and an alternate measured result."""
from importlib import import_module
from math import hypot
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
catalog=import_module(base+".catalog")
sc=bpy.context.scene


def snapshot(bm):
    return (tuple((tuple(v.co),v.select,v.hide) for v in bm.verts),
            tuple((tuple(tuple(v.co) for v in f.verts),f.select,f.hide) for f in bm.faces),
            tuple((type(e).__name__,e.index) for e in bm.select_history),
            sc.tool_settings.use_proportional_edit,sc.tool_settings.use_proportional_connected,
            sc.tool_settings.proportional_edit_falloff)


def check(expected,message):
    before=snapshot(bm)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if expected else {"CANCELLED"}),sc.bt_proportional_bulge.feedback
    assert message in sc.bt_proportional_bulge.feedback,sc.bt_proportional_bulge.feedback
    assert snapshot(bm)==before


def height(fn):
    for v in bm.verts:
        v.co.z=fn(v)
    bmesh.update_edit_mesh(o.data)


assert len(lessons.COURSE_ORDER)==35 and catalog.track_for("proportional_bulge")=="FOUND"
props=bpy.ops.transform.translate.get_rna_type().properties
assert {"proportional_size","use_proportional_connected","proportional_edit_falloff"}<=set(props.keys())
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="proportional_bulge")
bpy.ops.mesh.primitive_plane_add()
o=bpy.context.active_object
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(o.data)
check(False,"至少各 7 段")
bpy.ops.transform.resize(value=(2,2,1))
bpy.ops.mesh.subdivide(number_cuts=7)
assert len(bm.verts)==81
check(True,"已記錄平板")
state=sc.bt_proportional_bulge
assert state.target==o and tuple(state.falloff_footprint)==(-2,2,-2,2)
check(False,"中央凸起")

def dist(v):
    return hypot(v.co.x,v.co.y)

height(lambda v:.75)
check(False,"外框移動")
height(lambda v:.8 if dist(v)<.001 else 0)
check(False,"只拉一根尖點")
height(lambda v:0)
bpy.ops.mesh.select_mode(type="VERT")
bpy.ops.mesh.select_all(action="DESELECT")
center=next(v for v in bm.verts if dist(v)<.001)
center.select_set(True)
bm.select_history.add(center)
bmesh.update_edit_mesh(o.data)
bpy.ops.transform.translate(value=(0,0,.8),orient_type="GLOBAL",
                            use_proportional_edit=True,proportional_size=1.6,
                            proportional_edit_falloff="SMOOTH",use_proportional_connected=True)
assert .79<center.co.z<.81 and 15<sum(v.co.z>1e-5 for v in bm.verts)<60
check(True,"八個方向")
assert sc.bt_lesson.started and state.completed

# Alternate result from manual ring heights, with neither proportional
# influence nor any requirement for its keypress or saved setting.
assert bpy.ops.bt.go_to_step(step_index=1)=={"FINISHED"}
sc.tool_settings.use_proportional_edit=False
height(lambda v:.92*max(0,1-(dist(v)/1.95)**2)**2)
check(True,"八個方向")
bpy.ops.bt.go_to_step(step_index=1)
for v in bm.verts:
    v.co.x+=.15
bmesh.update_edit_mesh(o.data)
check(False,"外框移動")
for v in bm.verts:
    v.co.x-=.15
bmesh.update_edit_mesh(o.data)
hole=next(f for f in bm.faces if f.calc_center_median().length>1.6 and not any(e.is_boundary for e in f.edges))
bmesh.ops.delete(bm,geom=[hole],context="FACES_ONLY")
bmesh.update_edit_mesh(o.data)
check(False,"缺面")
print("BLENDER_TUTOR_V0360_PROPORTIONAL_BULGE_OK",bpy.app.version_string)
