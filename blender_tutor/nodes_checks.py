"""Read evaluated geometry; never change node groups or their modifier inputs."""

from itertools import product
from math import isclose, isfinite

from .validators import ValidationResult

NODES_KEYS = {"nodes_reference", "nodes_four", "nodes_seven", "realize_reference",
              "nodes_adjust", "nodes_realized"}
INITIAL_SIZE = (.3, .3, .3)
FINAL_SIZE = (.45, .35, .25)


def _result(ok, message):
    return ValidationResult(ok, message)


def _same(actual, expected):
    try:
        return len(actual) == len(expected) and all(
            isfinite(a) and isclose(a, b, rel_tol=0, abs_tol=.002)
            for a, b in zip(actual, expected))
    except TypeError:
        return False


def _active_geometry(context, obj):
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    return evaluated.evaluated_geometry()


def _module(obj):
    if len(obj.modifiers) != 1:
        return None
    mod = obj.modifiers[0]
    return mod if mod.type == "NODES" and mod.show_viewport and mod.node_group else None


def _linked_node(node, socket, node_type):
    if node is None:
        return None
    port = node.inputs.get(socket)
    if port is None or len(port.links) != 1:
        return None
    link = port.links[0]
    return (link.from_node if link.is_valid and not link.is_muted
            and link.from_node.bl_idname == node_type and not link.from_node.mute
            else None)


def _output(tree):
    return next((n for n in tree.nodes
                 if n.bl_idname == "NodeGroupOutput" and n.is_active_output), None)


def _input_value(mod, name, socket_type, node):
    matches = [item for item in mod.node_group.interface.items_tree
               if item.item_type == "SOCKET" and item.in_out == "INPUT"
               and item.name == name and item.socket_type == socket_type]
    if len(matches) != 1 or not _linked_node(node, name, "NodeGroupInput"):
        return None
    item = matches[0]
    if node.inputs[name].links[0].from_socket.identifier != item.identifier:
        return None
    if hasattr(mod, "properties"):
        slot = getattr(mod.properties.inputs, item.identifier, None)
        return slot.value if slot is not None and slot.type == "VALUE" else None
    if mod.get(item.identifier + "_use_attribute", False):
        return None
    return mod.get(item.identifier, item.default_value)


def _corners(center, size):
    return [tuple(c + sign * axis * .5 for c, sign, axis in zip(center, signs, size))
            for signs in product((-1, 1), repeat=3)]


def _cube_mesh(mesh, count, gap, size):
    if not mesh or len(mesh.vertices) != count * 8 or len(mesh.polygons) != count * 6:
        return False
    expected = [(i, corner) for i in range(count)
                for corner in _corners((i*gap, 0, 0), size)]
    vertex_parts = [None] * len(mesh.vertices)
    for vert in mesh.vertices:
        matches = [(idx, part) for idx, (part, corner) in enumerate(expected)
                   if _same(vert.co, corner)]
        if len(matches) != 1:
            return False
        idx, vertex_parts[vert.index] = matches[0]
        expected.pop(idx)
    if expected:
        return False
    faces = [set() for _ in range(count)]
    for poly in mesh.polygons:
        if len(poly.vertices) != 4:
            return False
        parts = {vertex_parts[i] for i in poly.vertices}
        if len(parts) != 1:
            return False
        v = [mesh.vertices[i].co for i in poly.vertices]
        part = parts.pop()
        faces[part].add(next(((axis, side) for axis in range(3) for side in (-1, 1)
                              if all(isclose(p[axis], (part * gap if axis == 0 else 0) + side * size[axis] / 2, abs_tol=.002)
                                     for p in v)), None))
    return all(len(keys) == 6 and None not in keys for keys in faces)


def _live(context, obj, amount, gap, size):
    geo = _active_geometry(context, obj)
    mesh = geo.mesh
    if (mesh and len(mesh.vertices)) or geo.curves or geo.pointcloud or geo.volume or geo.grease_pencil:
        return False
    points = geo.instances_pointcloud()
    if not points or len(points.points) != amount:
        return False
    refs = geo.instance_references()
    transforms = points.attributes.get("instance_transform")
    if not transforms or len(transforms.data)!=amount or any(
            not all(_same(row[:3], tuple(int(i == j) for j in range(3)))
                    for i, row in enumerate(v.value) if i < 3)
            for v in transforms.data):
        return False
    attr = points.attributes.get(".reference_index")
    if len(refs) != 1 or not attr or any(value.value != 0 for value in attr.data):
        return False
    # In Blender 5.2 the synthetic instance point cloud's Point.co buffer
    # does not reliably contain placement. The evaluated instance matrix is
    # the actual object-to-geometry transform in both Blender versions.
    positions = sorted(tuple(item.value.translation) for item in transforms.data)
    return (hasattr(refs[0], "mesh") and all(_same(pos, (i*gap, 0, 0)) for i, pos in enumerate(positions))
            and _cube_mesh(refs[0].mesh, 1, gap, size))


def _parametric(context, obj, amount, gap, size, vector_inputs=False):
    mod = _module(obj)
    if mod is None:
        return _result(False, "請保留一個已開啟的 Geometry Nodes 修改器，以及自己的節點群組。")
    inst = _linked_node(_output(mod.node_group), "Geometry", "GeometryNodeInstanceOnPoints")
    line = _linked_node(inst, "Points", "GeometryNodeMeshLine")
    cube = _linked_node(inst, "Instance", "GeometryNodeMeshCube")
    if not line or not cube:
        return _result(False, "請把 Mesh Line 和 Cube 接到 Instance on Points，再接到作用中的 Group Output。")
    if amount != 4 and _input_value(mod, "Count", "NodeSocketInt", line) != amount:
        return _result(False, f"請把 Group Input 的整數 Count 連到 Mesh Line，並到修改器把 Count 設為 {amount}。")
    if vector_inputs and (not _same(_input_value(mod, "Offset", "NodeSocketVector", line), (gap, 0, 0))
                          or not _same(_input_value(mod, "Size", "NodeSocketVector", cube), size)):
        return _result(False, "請在修改器把向量 Offset 設 (0.65, 0, 0)，並把 Size 設 (0.45, 0.35, 0.25)。")
    if not _live(context, obj, amount, gap, size):
        return _result(False, f"目前輸出不是 {amount} 個共享同一網格的實例，或間距／尺寸不符；檢查節點連線、座標與 Realize Instances 是否提前加入。")
    return _result(True, f"確認為 {amount} 個共享同一網格的實例，X 間距 {gap:.2f}。")


def check_nodes(context, state, key):
    active = context.active_object
    if not active or active.type != "MESH" or context.mode != "OBJECT":
        return _result(False, "請回物件模式，選取這一步的幾何節點網格。")
    if key == "nodes_reference":
        if frozenset(tuple(v.co) for v in active.data.vertices) != {
                v for v in product((-1, 1), repeat=3)} or len(active.data.vertices) != 8 or len(active.modifiers):
            return _result(False, "請新增並選取未編輯、尚無修改器的預設立方體。")
        return _result(True, "已指定練習載體。")
    if key == "realize_reference":
        return _parametric(context, active, 7, .8, INITIAL_SIZE)
    source = state.target
    if source is None or context.scene.objects.get(source.name) != source:
        return _result(False, "找不到這一課原來的練習物件。請回第一步重新指定。")
    if key == "nodes_realized":
        if active == source or active.data == source.data:
            return _result(False, "請選獨立副本（Shift + D），不要直接實體化原件或用 Alt + D。")
        smod, dmod = _module(source), _module(active)
        if not smod or not dmod or smod.node_group == dmod.node_group:
            return _result(False, "請先讓副本有自己的節點群組，避免改到原件。")
        old = _parametric(context, source, 5, .65, FINAL_SIZE, vector_inputs=True)
        if not old.ok:
            return _result(False, "原件必須保留五個可調實例，別在原件加入 Realize Instances。")
        if not all(_same(a, b) for a, b in zip(active.matrix_world, source.matrix_world)):
            return _result(False, "為了便於比對，請保留副本與原件相同的位置、旋轉及縮放。")
        realize = _linked_node(_output(dmod.node_group), "Geometry", "GeometryNodeRealizeInstances")
        if not _linked_node(realize, "Geometry", "GeometryNodeInstanceOnPoints"):
            return _result(False, "副本還沒有五個實體方塊網格。請把 Realize Instances 接在 Instance on Points 和 Group Output 中間。")
        geo = _active_geometry(context, active)
        points = geo.instances_pointcloud()
        if (points and len(points.points)) or not _cube_mesh(geo.mesh, 5, .65, FINAL_SIZE):
            return _result(False, "副本還沒有五個實體方塊網格。請把 Realize Instances 接在 Instance on Points 和 Group Output 中間。")
        return _result(True, "原件保留五個可調實例；獨立副本有 40 個頂點與 30 個四邊面。")
    if active != source:
        return _result(False, "請選回這一課指定的原件。")
    if key == "nodes_four":
        return _parametric(context, source, 4, .8, INITIAL_SIZE)
    if key == "nodes_seven":
        return _parametric(context, source, 7, .8, INITIAL_SIZE)
    return _parametric(context, source, 5, .65, FINAL_SIZE, vector_inputs=True)
