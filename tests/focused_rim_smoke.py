"""Genuine localized Bevel modifier output with multiple native limit methods."""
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
assert len(import_module(base+".lessons").COURSE_ORDER)>=54
assert import_module(base+".catalog").track_for("focused_lid_rim")=="HARD"
c=bpy.context
bpy.ops.mesh.primitive_cube_add(size=1)
obj=c.active_object
obj.dimensions=(4,3,.72)
c.view_layer.update()
bpy.ops.bt.start_lesson(lesson_key="focused_lid_rim")
state=c.scene.bt_focused_lid_rim
mod=obj.modifiers.new("Beginner live upper rim","BEVEL")
mod.affect="EDGES"
mod.limit_method="ANGLE"
mod.width=.1
mod.segments=3


def verify(ok,term):
    obj.data.update()
    obj.update_tag()
    c.view_layer.update()
    before=(tuple(v.co[:] for v in obj.data.vertices),tuple(obj.scale[:]),tuple(c.selected_objects),
            tuple((m.name,m.type,m.show_viewport) for m in obj.modifiers))
    ret=bpy.ops.bt.check_step()
    assert ret==({"FINISHED"} if ok else {"CANCELLED"}) and term in state.feedback,(ret,state.feedback,state.inspection_actual)
    assert before==(tuple(v.co[:] for v in obj.data.vertices),tuple(obj.scale[:]),tuple(c.selected_objects),
                    tuple((m.name,m.type,m.show_viewport) for m in obj.modifiers))


verify(False,"Scale")
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
verify(False,"下緣")
attr=obj.data.attributes.new(name="bevel_weight_edge",type="FLOAT",domain="EDGE")
mod.limit_method="WEIGHT"

def weight(sign,omit=False):
    values=[]
    for e in obj.data.edges:
        endpoints=[obj.data.vertices[i].co for i in e.vertices]
        desired=all(sign*v.z>.25 for v in endpoints)
        if omit and desired and all(v.x>0 for v in endpoints):
            desired=False
        values.append(1. if desired else 0.)
    attr.data.foreach_set("value",values)

weight(-1)
verify(False,"下緣")
weight(1,omit=True)
verify(False,"上緣至少")
weight(1)
mod.width=.008
verify(False,"上緣至少")
mod.width=.10
# Use Blender’s actual Edit Mode edge-weight operation as the positive route.
attr.data.foreach_set("value",[0.]*len(obj.data.edges))
for e in obj.data.edges: e.select=False
for v in obj.data.vertices: v.select=False
for f in obj.data.polygons: f.select=False
c.scene.tool_settings.mesh_select_mode=(False,True,False)
bpy.ops.object.mode_set(mode="EDIT")
import bmesh
bm=bmesh.from_edit_mesh(obj.data)
for e in bm.edges:
    e.select_set(all(v.co.z>.25 for v in e.verts))
bmesh.update_edit_mesh(obj.data)
assert bpy.ops.transform.edge_bevelweight(value=1)=={"FINISHED"}
bpy.ops.object.mode_set(mode="OBJECT")
verify(True,"四角仍平直")
print("EDGE WEIGHT:",state.feedback)
assert state.completed

group=obj.vertex_groups.new(name="Alternate learner selection")
group.add([v.index for v in obj.data.vertices if v.co.z>0],1,"REPLACE")
mod.limit_method="VGROUP"
mod.vertex_group=group.name
mod.segments=1
obj.rotation_euler=(.26,.46,.72)
verify(True,"四角仍平直")
print("VERTEX GROUP:",state.feedback)
mod.show_viewport=False
verify(False,"保留啟用")
print("BLENDER_TUTOR_V0620_FOCUSED_RIM_OK",bpy.app.version_string)
