"""Real Geometry Nodes graphs, evaluated after two manually chosen parameter settings."""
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
assert len(import_module(base+".lessons").COURSE_ORDER)==41
assert import_module(base+".catalog").track_for("nodes_railing")=="NODES"
assert import_module(base+".lesson_search").results("欄杆")==("nodes_railing",)

bpy.ops.mesh.primitive_cube_add()
obj=bpy.context.object
bpy.ops.bt.start_lesson(lesson_key="nodes_railing")
state=bpy.context.scene.bt_nodes_railing
mod=obj.modifiers.new("Railing", "NODES")
tree=bpy.data.node_groups.new("Editable modular railing", "GeometryNodeTree")
tree.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
count=tree.interface.new_socket(name="Count",in_out="INPUT",socket_type="NodeSocketInt")
count.default_value=6
spacing=tree.interface.new_socket(name="Spacing",in_out="INPUT",socket_type="NodeSocketFloat")
spacing.default_value=.8
mod.node_group=tree
n=tree.nodes.new
ln=tree.links.new
gi=n("NodeGroupInput")
go=n("NodeGroupOutput")
line=n("GeometryNodeMeshLine")
line.mode="OFFSET"
horizontal=n("ShaderNodeCombineXYZ")
cube=n("GeometryNodeMeshCube")
cube.inputs["Size"].default_value=(.22,.22,1)
lift=n("GeometryNodeTransform")
lift.inputs["Translation"].default_value=(0,0,.5)
inst=n("GeometryNodeInstanceOnPoints")
index=n("GeometryNodeInputIndex")
rem=n("ShaderNodeMath"); rem.operation="FLOORED_MODULO"; rem.inputs[1].default_value=2
madd=n("ShaderNodeMath"); madd.operation="MULTIPLY_ADD"; madd.inputs[1].default_value=.5; madd.inputs[2].default_value=1
scale=n("ShaderNodeCombineXYZ"); scale.inputs["X"].default_value=scale.inputs["Y"].default_value=1
ln(gi.outputs["Count"],line.inputs["Count"])
sx=ln(gi.outputs["Spacing"],horizontal.inputs["X"])
ln(horizontal.outputs[0],line.inputs["Offset"])
ln(line.outputs[0],inst.inputs["Points"])
ln(cube.outputs[0],lift.inputs["Geometry"])
ln(lift.outputs[0],inst.inputs["Instance"])
ln(index.outputs[0],rem.inputs[0])
ln(rem.outputs[0],madd.inputs[0])
ln(madd.outputs[0],scale.inputs["Z"])
sz=ln(scale.outputs[0],inst.inputs["Scale"])
ln(inst.outputs[0],go.inputs["Geometry"])

def value(socket,v=None):
    if hasattr(mod,"properties"):
        slot=getattr(mod.properties.inputs,socket.identifier)
        if v is not None:
            slot.value=v
        return slot.value
    if v is not None:
        mod[socket.identifier]=v
    return mod[socket.identifier]

def check(ok,term):
    tree.update_tag()
    obj.update_tag()
    bpy.context.view_layer.update()
    before=(value(count),value(spacing),tuple((l.from_socket.identifier,l.to_socket.identifier) for l in tree.links))
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert term in state.feedback,state.feedback
    assert before==(value(count),value(spacing),tuple((l.from_socket.identifier,l.to_socket.identifier) for l in tree.links))

tree.links.remove(sx)
horizontal.inputs["X"].default_value=.8
check(False,"找不到已接入")
ln(gi.outputs["Spacing"],horizontal.inputs["X"])
tree.links.remove(sz)
check(False,"高度應是")
ln(scale.outputs[0],inst.inputs["Scale"])
lift.inputs["Translation"].default_value=(0,0,0)
check(False,"柱底")
lift.inputs["Translation"].default_value=(0,0,.5)
check(True,"跨度 4.00")
assert state.target==obj and state.railing_tree==tree
check(False,"Count 9")
value(count,9)
value(spacing,.6)
# A reachable Spacing that actually drives the wrong axis must still fail.
ln(gi.outputs["Spacing"],horizontal.inputs["Y"])
for link in tuple(horizontal.inputs["X"].links):
    tree.links.remove(link)
check(False,"實際 X 間距")
for link in tuple(horizontal.inputs["Y"].links):
    tree.links.remove(link)
ln(gi.outputs["Spacing"],horizontal.inputs["X"])
rem.inputs[1].default_value=3
check(False,"高度應是")
rem.inputs[1].default_value=2
check(True,"跨度 4.80")
assert state.completed
bpy.ops.bt.go_to_step(step_index=1)
realize=n("GeometryNodeRealizeInstances")
ln(inst.outputs[0],realize.inputs[0])
ln(realize.outputs[0],go.inputs[0])
check(True,"跨度 4.80")
points=import_module(base+".xp").profile().points
assert bpy.ops.bt.reset_lesson()=={"FINISHED"}
assert state.railing_tree is None and state.target is None and not state.started
assert obj.modifiers[0].node_group==tree and value(count)==9
assert import_module(base+".xp").profile().points==points
print("BLENDER_TUTOR_V0440_RAILING_OK",bpy.app.version_string)
