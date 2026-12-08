"""Opt-in, read-only snapshot of the active base mesh or unsaved edit cage."""

from collections import OrderedDict
from dataclasses import dataclass

import bmesh
import bpy
from bpy.app.handlers import persistent
from bpy.types import Operator

# The tool is single-threaded and never runs from Panel.draw.
ELEMENT_LIMITS = (75_000, 130_000, 75_000)
LOOP_LIMIT = 240_000
AREA_EPSILON = 1e-10
_REPORTS = OrderedDict()


@dataclass(frozen=True)
class Report:
    name: str
    scope: str
    size: tuple
    issue: str = ""
    isolated: int = 0
    wire: int = 0
    border: int = 0
    branches: int = 0
    winding: int = 0
    collapsed: int = 0
    duplicates: int = 0
    components: int = 0
    orientation: str = ""
    volume: float | None = None


def _oversize(size):
    return any(n > limit for n, limit in zip(size, ELEMENT_LIMITS))


def _face_components(bm):
    unseen = set(bm.faces)
    explored_edges = set()
    count = 0
    while unseen:
        frontier = [unseen.pop()]
        count += 1
        while frontier:
            for edge in frontier.pop().edges:
                if edge in explored_edges:
                    continue
                explored_edges.add(edge)
                for other in edge.link_faces:
                    if other in unseen:
                        unseen.remove(other)
                        frontier.append(other)
    return count


def _inspect(bm, name, scope):
    size = (len(bm.verts), len(bm.edges), len(bm.faces))
    if _oversize(size) or sum(len(f.verts) for f in bm.faces) > LOOP_LIMIT:
        return Report(name, scope, size, "超過快速健檢上限；沒有掃描。可另存副本，分成較小部件再查。")
    isolated = sum(not v.link_edges for v in bm.verts)
    wire = border = branches = winding = 0
    for edge in bm.edges:
        n = len(edge.link_faces)
        if n == 0:
            wire += 1
        elif n == 1:
            border += 1
        elif n > 2:
            branches += 1
        elif not edge.is_contiguous:
            winding += 1

    outlines = set()
    positions = {v: tuple(v.co) for v in bm.verts}
    collapsed = duplicates = 0
    for face in bm.faces:
        if face.calc_area() <= AREA_EPSILON:
            collapsed += 1
        # Compare coincident polygon outlines without caring about winding or
        # whether a duplicate uses independent vertices. Not a near-overlap test.
        boundary = frozenset(tuple(sorted((positions[e.verts[0]], positions[e.verts[1]])))
                             for e in face.edges)
        if boundary in outlines:
            duplicates += 1
        else:
            outlines.add(boundary)
    components = _face_components(bm)
    volume = None
    if components != 1 or border or wire or isolated or branches or winding or collapsed or duplicates:
        orientation = "略過：只對單一封閉、方向一致且沒有上述異常的面殼判讀。"
    else:
        # Translation can hurt precision (especially after moving geometry
        # far away in Edit Mode). Compute the same signed volume about a mesh
        # vertex without editing coordinates, normals, or triangulation.
        reference = next(iter(bm.verts)).co
        v_min = [float("inf")]*3
        v_max = [float("-inf")]*3
        for v in bm.verts:
            for i,c in enumerate(v.co):
                v_min[i] = min(v_min[i],c)
                v_max[i] = max(v_max[i],c)
        from math import fsum
        def tetra_terms():
            for face in bm.faces:
                points = [v.co-reference for v in face.verts]
                a = points[0]
                for i in range(1,len(points)-1):
                    yield a.dot(points[i].cross(points[i+1]))
        volume = fsum(tetra_terms()) / 6
        scale = max(b-a for a,b in zip(v_min,v_max))
        if abs(volume) <= max(1e-15, scale**3*1e-10):
            orientation = "有向體積接近 0，無法判定整體朝向。"
        elif volume < 0:
            orientation = "有向體積為負：此基礎面殼可能整體朝內。"
        else:
            orientation = "有向體積為正：此基礎面殼和整體朝外一致。"
    return Report(name, scope, size, isolated=isolated, wire=wire, border=border,
                  branches=branches, winding=winding, collapsed=collapsed,
                  duplicates=duplicates, components=components, orientation=orientation,
                  volume=volume)


def _target(context):
    obj = context.active_object
    return obj if (obj is not None and obj.type == "MESH" and
                   context.mode in {"OBJECT","EDIT_MESH"} and
                   (context.mode == "EDIT_MESH" or obj.select_get())) else None


def inspect(context):
    obj = _target(context)
    if obj is None:
        return None
    mesh = obj.data
    if context.mode == "EDIT_MESH":
        return _inspect(bmesh.from_edit_mesh(mesh), obj.name, "編輯模式：目前活動物件的即時編輯網格")
    scope = "物件模式：原始網格（未含修改器）"
    size = (len(mesh.vertices), len(mesh.edges), len(mesh.polygons))
    if _oversize(size) or len(mesh.loops) > LOOP_LIMIT:
        return Report(obj.name, scope, size, "超過快速健檢上限；沒有掃描。可另存副本，分成較小部件再查。")
    bm = bmesh.new(use_operators=False)
    try:
        bm.from_mesh(mesh)
        return _inspect(bm,obj.name,scope)
    finally:
        bm.free()


def _ptr(value):
    return value.as_pointer() if value is not None else 0


def _key(context):
    return tuple(_ptr(value) for value in (context.window,context.screen,context.area,context.scene))


def _signature(context):
    obj = _target(context)
    return (_ptr(obj), _ptr(obj.data) if obj else 0, context.mode)


def last_report(context):
    snapshot = _REPORTS.get(_key(context))
    return snapshot[1] if snapshot and snapshot[0]==_signature(context) else None


class BT_OT_mesh_health(Operator):
    bl_idname = "bt.mesh_health"
    bl_label = "掃描目前網格"
    bl_description = "只讀取活動網格，不改幾何、選取或課程進度"

    @classmethod
    def poll(cls, context):
        return _target(context) is not None

    def execute(self, context):
        result = inspect(context)
        if result is None:
            return {"CANCELLED"}
        key = _key(context)
        _REPORTS[key] = (_signature(context), result)
        _REPORTS.move_to_end(key)
        while len(_REPORTS)>8:
            _REPORTS.popitem(last=False)
        if context.area:
            context.area.tag_redraw()
        return {"FINISHED"}


class BT_OT_clear_mesh_health(Operator):
    bl_idname = "bt.clear_mesh_health"
    bl_label = "收起健檢結果"

    def execute(self, context):
        _REPORTS.pop(_key(context),None)
        if context.area:
            context.area.tag_redraw()
        return {"FINISHED"}


@persistent
def _discard_reports(*_args):
    _REPORTS.clear()


def register():
    for cls in (BT_OT_mesh_health,BT_OT_clear_mesh_health):
        bpy.utils.register_class(cls)
    bpy.app.handlers.load_pre.append(_discard_reports)
    bpy.app.handlers.undo_pre.append(_discard_reports)
    bpy.app.handlers.redo_pre.append(_discard_reports)


def unregister():
    for hooks in (bpy.app.handlers.load_pre,bpy.app.handlers.undo_pre,bpy.app.handlers.redo_pre):
        hooks.remove(_discard_reports)
    _discard_reports()
    for cls in (BT_OT_clear_mesh_health,BT_OT_mesh_health):
        bpy.utils.unregister_class(cls)
