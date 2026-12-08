"""Geometry Nodes parameter changes and isolated realization via lesson operators."""
import importlib
import os
import sys
from pathlib import Path

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
sc=bpy.context.scene


def input_snapshot(mod):
    if hasattr(mod, "properties"):
        inputs = mod.properties.inputs
        return tuple((p.identifier, str(getattr(inputs, p.identifier).value))
                     for p in inputs.bl_rna.properties if p.identifier.startswith("Socket_")
                     and hasattr(getattr(inputs, p.identifier), "value"))
    return tuple(sorted((key, str(mod[key])) for key in mod.keys()))


def snapshot():
    return tuple((o.name, o.data.name, tuple(o.location), tuple(
        (m.name, m.node_group.name, input_snapshot(m),
         tuple((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
               for l in m.node_group.links)) for m in o.modifiers if m.type == "NODES"))
                 for o in sc.objects if o.type == "MESH")


def check(expect=True, contains=None):
    bpy.context.view_layer.update()
    before = snapshot()
    status = bpy.ops.bt.check_step()
    feedback = props.lesson_state(sc).feedback
    assert status == ({"FINISHED"} if expect else {"CANCELLED"}), feedback
    assert snapshot() == before
    if contains:
        assert contains in feedback, feedback


def modifier_ui_set(obj, mod, key, value):
    # Simulate setting an input; the dependency graph must see the object tagged.
    if hasattr(mod, "properties"):
        getattr(mod.properties.inputs, key).value = value
    else:
        mod[key] = value
    obj.update_tag()
    bpy.context.view_layer.update()


bpy.ops.bt.start_lesson(lesson_key="nodes_row")
bpy.ops.mesh.primitive_plane_add()
check(False, "預設立方體")
bpy.ops.mesh.primitive_cube_add()
obj = bpy.context.active_object
check()
check(False, "修改器")
mod = obj.modifiers.new("Strip authoring", "NODES")
tree = mod.node_group = bpy.data.node_groups.new("Reusable blocks", "GeometryNodeTree")
tree.is_modifier = True
iface = tree.interface
iface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
iface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
inp = tree.nodes.new("NodeGroupInput")
out = tree.nodes.new("NodeGroupOutput")
line = tree.nodes.new("GeometryNodeMeshLine")
line.inputs["Count"].default_value = 4
line.inputs["Offset"].default_value = (.8, 0, 0)
cube = tree.nodes.new("GeometryNodeMeshCube")
cube.inputs["Size"].default_value = (.3,.3,.3)
inst = tree.nodes.new("GeometryNodeInstanceOnPoints")
tree.links.new(line.outputs["Mesh"], inst.inputs["Points"])
tree.links.new(cube.outputs["Mesh"], inst.inputs["Instance"])
tree.links.new(inst.outputs["Instances"], out.inputs["Geometry"])
line.inputs["Offset"].default_value = (0, .8, 0)
check(False, "間距")
line.inputs["Offset"].default_value = (.8, 0, 0)
# Deliberately misleading placement: local positions right, scale wrong.
inst.inputs["Scale"].default_value = (1,1,1.3)
check(False, "尺寸")
inst.inputs["Scale"].default_value = (1,1,1)
# Valid on Blender 5.2 and 5.3: inspect evaluated instance transforms.
check(True, "4 個")
count = iface.new_socket(name="Count", in_out="INPUT", socket_type="NodeSocketInt")
count.default_value = 4
modifier_ui_set(obj, mod, count.identifier, 7)
line.inputs["Count"].default_value = 7
check(False, "Count") # exact-looking result, but not driven by the named input
line.inputs["Count"].default_value = 4
tree.links.new(inp.outputs["Count"], line.inputs["Count"])
modifier_ui_set(obj, mod, count.identifier, 6)
check(False, "Count")
modifier_ui_set(obj, mod, count.identifier, 7)
check(True, "7 個")
assert sc.bt_nodes_row.completed

bpy.ops.bt.start_lesson(lesson_key="nodes_realize")
check(True, "7 個")
check(False, "Count")
offset = iface.new_socket(name="Offset", in_out="INPUT", socket_type="NodeSocketVector")
size = iface.new_socket(name="Size", in_out="INPUT", socket_type="NodeSocketVector")
tree.links.new(inp.outputs["Offset"], line.inputs["Offset"])
tree.links.new(inp.outputs["Size"], cube.inputs["Size"])
modifier_ui_set(obj, mod, count.identifier, 5)
modifier_ui_set(obj, mod, offset.identifier, (.65, 0, 0))
modifier_ui_set(obj, mod, size.identifier, (.25, .45, .35))
check(False, "Size")
modifier_ui_set(obj, mod, size.identifier, (.45,.35,.25))
check(True, "5 個")
check(False, "獨立副本")

bpy.ops.object.duplicate()
dup = bpy.context.active_object
dmod = dup.modifiers[0]
check(False, "自己的節點群組")
dmod.node_group = dup_tree = tree.copy()
check(False, "實體方塊")
real = dup_tree.nodes.new("GeometryNodeRealizeInstances")
dup_tree.links.new(dup_tree.nodes[inst.name].outputs["Instances"], real.inputs["Geometry"])
dup_tree.links.new(real.outputs["Geometry"], dup_tree.nodes[out.name].inputs["Geometry"])
dup.location.y = .3
check(False, "相同的位置")
dup.location.y = 0
modifier_ui_set(obj, mod, count.identifier, 4)
check(False, "原件必須保留")
modifier_ui_set(obj, mod, count.identifier, 5)
check(True, "40 個頂點")
assert sc.bt_nodes_row.completed and sc.bt_nodes_realize.completed
out_file = os.environ.get("BT_QA_SAVE")
if out_file:
    bpy.ops.wm.save_as_mainfile(filepath=out_file)
before = snapshot()
bpy.ops.bt.reset_lesson()
assert before == snapshot() and sc.bt_nodes_row.completed and not sc.bt_nodes_realize.started
print("BLENDER_TUTOR_V0100_NODES_OK", bpy.app.version_string)
