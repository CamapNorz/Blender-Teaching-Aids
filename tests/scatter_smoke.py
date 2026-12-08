"""Native Distribute-on-Faces output, orientation, and seed behavior."""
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
assert len(import_module(base+".lessons").COURSE_ORDER)>=52
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20)
obj=bpy.context.object
bpy.ops.bt.start_lesson(lesson_key="nodes_scatter")
state=bpy.context.scene.bt_nodes_scatter
mod=obj.modifiers.new("Native normals practice","NODES")
tree=bpy.data.node_groups.new("User editable","GeometryNodeTree")
tree.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
tree.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
density=tree.interface.new_socket(name="Density",in_out="INPUT",socket_type="NodeSocketFloat")
density.default_value=4
seed=tree.interface.new_socket(name="Seed",in_out="INPUT",socket_type="NodeSocketInt")
seed.default_value=0
mod.node_group=tree
n,l=tree.nodes.new,tree.links.new
gi,go=n("NodeGroupInput"),n("NodeGroupOutput")
dist=n("GeometryNodeDistributePointsOnFaces")
inst=n("GeometryNodeInstanceOnPoints")
cube=n("GeometryNodeMeshCube")
cube.inputs["Size"].default_value=(.1,.1,.28)
mount=n("GeometryNodeTransform")
mount.inputs["Translation"].default_value=(0,0,.14)
join=n("GeometryNodeJoinGeometry")
l(gi.outputs["Density"],dist.inputs["Density"])
seed_link=l(gi.outputs["Seed"],dist.inputs["Seed"])
l(gi.outputs["Geometry"],dist.inputs["Mesh"])
l(dist.outputs["Points"],inst.inputs["Points"])
rotation=l(dist.outputs["Rotation"],inst.inputs["Rotation"])
l(cube.outputs["Mesh"],mount.inputs["Geometry"])
l(mount.outputs["Geometry"],inst.inputs["Instance"])
l(gi.outputs["Geometry"],join.inputs["Geometry"])
l(inst.outputs["Instances"],join.inputs["Geometry"])
l(join.outputs["Geometry"],go.inputs["Geometry"])

def value(sock,v=None):
    if hasattr(mod,"properties"):
        slot=getattr(mod.properties.inputs,sock.identifier)
        if v is not None: slot.value=v
        return slot.value
    if v is not None: mod[sock.identifier]=v
    return mod[sock.identifier]

def check(ok,term):
    tree.update_tag(); obj.update_tag(); bpy.context.view_layer.update()
    before=(value(density),value(seed),len(tree.links),len(obj.data.vertices),tuple(obj.location))
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert term in state.feedback,state.feedback
    assert (value(density),value(seed),len(tree.links),len(obj.data.vertices),tuple(obj.location))==before

tree.links.remove(rotation)
check(False,"仍直立")
# Genuine direct rotation is the primary documented route.
l(dist.outputs["Rotation"],inst.inputs["Rotation"])
offset=n("GeometryNodeTranslateInstances")
offset.inputs["Local Space"].default_value=False
offset.inputs["Translation"].default_value=(0,0,.2)
l(inst.outputs["Instances"],offset.inputs["Instances"])
l(offset.outputs["Instances"],go.inputs["Geometry"])
check(False,"飄離")
l(join.outputs["Geometry"],go.inputs["Geometry"])
mount.inputs["Translation"].default_value=(0,0,0)
check(False,"局部 +Z 長出")
mount.inputs["Translation"].default_value=(0,0,.14)
check(True,"底部貼合")
assert state.scatter_tree==tree and state.target==obj and state.scatter_positions
print("BASE:",state.feedback)
check(False,"只改 Seed")

# Decoy: Seed socket is graph-reachable, but multiplied by zero.
tree.links.remove(seed_link)
nop=n("ShaderNodeMath"); nop.operation="MULTIPLY"; nop.inputs[1].default_value=0.
l(gi.outputs["Seed"],nop.inputs[0])
l(nop.outputs[0],dist.inputs["Seed"])
value(seed,17)
check(False,"大多放置位置仍相同")
l(gi.outputs["Seed"],dist.inputs["Seed"])
value(density,4.2)
check(False,"只改 Seed")
value(density,4.)
# Equivalent normal-to-rotation route independent of the Rotation output.
align=n("FunctionNodeAlignRotationToVector")
align.axis="Z"
l(dist.outputs["Normal"],align.inputs["Vector"])
l(align.outputs["Rotation"],inst.inputs["Rotation"])
check(True,"位置已重新散布")
assert state.completed
bpy.ops.bt.reset_lesson()
assert not state.scatter_positions and state.scatter_tree is None and mod.node_group==tree
print("BLENDER_TUTOR_V0590_SCATTER_OK",bpy.app.version_string)
