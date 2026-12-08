"""Opt-in, read-only snapshot of the active base mesh or unsaved edit cage."""

from collections import OrderedDict
from dataclasses import dataclass
from math import isfinite
from time import monotonic

import bmesh
import bpy
import gpu
from gpu_extras.batch import batch_for_shader
from bpy.app.handlers import persistent
from bpy.types import Operator
from . import localization

# The tool is single-threaded and never runs from Panel.draw.
ELEMENT_LIMITS = (75_000, 130_000, 75_000)
LOOP_LIMIT = 240_000
AREA_EPSILON = 1e-10
_REPORTS = OrderedDict()
_MARKERS = OrderedDict()
_MARKER_HANDLE = None
MARK_SECONDS = 22
MARK_LIMIT = 80  # per category; total at most 240 segments
MARK_STYLE = {"wire":(1.0,.62,.05,1.), "branches":(1.0,.12,.40,1.), "winding":(.07,.81,1.0,1.)}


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


def _inspect(bm, name, scope, marks=None):
    size = (len(bm.verts), len(bm.edges), len(bm.faces))
    if _oversize(size) or sum(len(f.verts) for f in bm.faces) > LOOP_LIMIT:
        return Report(name, scope, size, "超過快速健檢上限；沒有掃描。可另存副本，分成較小部件再查。")
    isolated = sum(not v.link_edges for v in bm.verts)
    wire = border = branches = winding = 0
    # Intern exact coordinate tuples once, then build each unoriented
    # coordinate edge once. Neighbouring faces reuse the edge key instead of
    # sorting two coordinate vectors and allocating another tuple per face-edge.
    vertex_positions = {}
    position_ids = {}
    for vertex in bm.verts:
        vertex_positions[vertex] = position_ids.setdefault(tuple(vertex.co), len(position_ids))
    edge_keys = {}
    for edge in bm.edges:
        n = len(edge.link_faces)
        if n:
            v0, v1 = edge.verts
            a, b = vertex_positions[v0], vertex_positions[v1]
            edge_keys[edge] = (a, b) if a <= b else (b, a)
        kind = None
        if n == 0:
            wire += 1
            kind = "wire"
        elif n == 1:
            border += 1
        elif n > 2:
            branches += 1
            kind = "branches"
        elif not edge.is_contiguous:
            winding += 1
            kind = "winding"
        if marks is not None and kind and not edge.hide and len(marks[kind])<MARK_LIMIT:
            coords=tuple(tuple(v.co) for v in edge.verts)
            if coords[0]!=coords[1] and all(not v.hide for v in edge.verts) and all(isfinite(c) for pt in coords for c in pt):
                marks[kind].append(coords)

    outlines = set()
    collapsed = duplicates = 0
    for face in bm.faces:
        if face.calc_area() <= AREA_EPSILON:
            collapsed += 1
        # Compare coincident polygon outlines without caring about winding or
        # whether a duplicate uses independent vertices. Not a near-overlap test.
        boundary = frozenset(edge_keys[e] for e in face.edges)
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


def inspect(context, marks=None):
    obj = _target(context)
    if obj is None:
        return None
    mesh = obj.data
    if context.mode == "EDIT_MESH":
        return _inspect(bmesh.from_edit_mesh(mesh), obj.name, "編輯模式：目前活動物件的即時編輯網格", marks)
    scope = "物件模式：原始網格（未含修改器）"
    size = (len(mesh.vertices), len(mesh.edges), len(mesh.polygons))
    if _oversize(size) or len(mesh.loops) > LOOP_LIMIT:
        return Report(obj.name, scope, size, "超過快速健檢上限；沒有掃描。可另存副本，分成較小部件再查。")
    bm = bmesh.new(use_operators=False)
    try:
        bm.from_mesh(mesh)
        return _inspect(bm,obj.name,scope,marks)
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
        _drop_marker(key)
        _save_report(context,result)
        if context.area:
            context.area.tag_redraw()
        return {"FINISHED"}


class BT_OT_clear_mesh_health(Operator):
    bl_idname = "bt.clear_mesh_health"
    bl_label = "收起健檢結果"

    def execute(self, context):
        _drop_marker(_key(context))
        _REPORTS.pop(_key(context),None)
        if context.area:
            context.area.tag_redraw()
        return {"FINISHED"}


def _save_report(context,result):
    key=_key(context)
    _REPORTS[key]=(_signature(context),result)
    _REPORTS.move_to_end(key)
    while len(_REPORTS)>8:
        _REPORTS.popitem(last=False)


@dataclass
class MarkSession:
    key: tuple
    signature: tuple
    workspace: int
    layer: int
    space: int
    expires: float
    marks: dict
    batches: dict


def _find_view(key):
    for wm in bpy.data.window_managers:
        for w in wm.windows:
            if (_ptr(w),_ptr(w.screen),_ptr(w.scene))!=(key[0],key[1],key[3]):
                continue
            a=next((a for a in w.screen.areas if _ptr(a)==key[2] and a.type=="VIEW_3D"),None)
            if a:
                return w,a
    return None,None


def _drop_marker(key):
    if _MARKERS.pop(key,None) is not None:
        _,a=_find_view(key)
        if a:
            a.tag_redraw()


def _marker_scope(context):
    a=getattr(context,"area",None)
    obj=_target(context)
    if not obj or not a or a.type!="VIEW_3D" or not context.window:
        return None,"請從目標 3D 視窗的健檢面板操作。"
    space=a.spaces.active
    if not obj.visible_get(view_layer=context.view_layer,viewport=space):
        return None,"活動網格在這個視窗中不可見。"
    if any(m.show_viewport and (context.mode!="EDIT_MESH" or m.show_in_editmode) for m in obj.modifiers):
        return None,"目前畫面含可見修改器；定位只畫基礎網格。可暫時關該修改器的視窗顯示再查。"
    return obj,""


def _valid_marker(context,session):
    if (monotonic()>=session.expires or _key(context)!=session.key
            or _ptr(context.workspace)!=session.workspace or _ptr(context.view_layer)!=session.layer
            or _ptr(context.area.spaces.active)!=session.space or _signature(context)!=session.signature):
        return False
    return _marker_scope(context)[0] is not None


def marker_state(context):
    key=_key(context)
    session=_MARKERS.get(key)
    return session if session and _valid_marker(context,session) else None


def _tick():
    for key,session in tuple(_MARKERS.items()):
        w,a=_find_view(key)
        keep=False
        if w and a:
            with bpy.context.temp_override(window=w,area=a):
                keep=_valid_marker(bpy.context,session)
        if not keep:
            _drop_marker(key)
    return .17 if _MARKERS else None


@persistent
def _mesh_changed(_scene,depsgraph):
    if not _MARKERS:
        return
    # A Blender edit can change topology without changing element counts.
    # Invalidate immediately, never try to correlate old edge indexes.
    changed=set()
    for update in depsgraph.updates:
        id_=update.id.original
        if isinstance(id_,(bpy.types.Mesh,bpy.types.Object)):
            changed.add(_ptr(id_))
    for key,session in tuple(_MARKERS.items()):
        if changed.intersection(session.signature[:2]):
            _drop_marker(key)


def _draw_markers():
    context=bpy.context
    session=marker_state(context)
    if session is None:
        return
    obj=context.active_object
    try:
        shader=gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        if not session.batches:
            for kind,segments in session.marks.items():
                if segments:
                    session.batches[kind]=batch_for_shader(shader,"LINES",{"pos":[p for pair in segments for p in pair]})
        size=gpu.state.viewport_get()[2:]
        depth,write=gpu.state.depth_test_get(),gpu.state.depth_mask_get()
        try:
            gpu.state.depth_test_set("LESS_EQUAL")
            gpu.state.depth_mask_set(False)
            with gpu.matrix.push_pop():
                gpu.matrix.multiply_matrix(obj.matrix_world)
                for kind,batch in session.batches.items():
                    shader.bind()
                    shader.uniform_float("viewportSize",size)
                    shader.uniform_float("lineWidth",4.0)
                    shader.uniform_float("color",MARK_STYLE[kind])
                    batch.draw(shader)
        finally:
            gpu.state.depth_mask_set(write)
            gpu.state.depth_test_set(depth)
    except (AttributeError, RuntimeError, ValueError):
        # Don't present an active overlay if this GPU context could not draw.
        _drop_marker(session.key)


class BT_OT_mark_mesh_health(Operator):
    bl_idname="bt.mark_mesh_health"
    bl_label="顯示問題位置"
    bl_description="重掃並在這個視窗暫時標出三類問題邊；不選取也不修改模型"

    @classmethod
    def poll(cls,context):
        if bpy.app.background:
            cls.poll_message_set("問題位置需要有畫面的 3D 視窗；仍可使用數字掃描。")
            return False
        _,error=_marker_scope(context)
        if error:
            cls.poll_message_set(error)
        return not error

    def execute(self,context):
        return _mark(context,self.report)


def _mark(context,report):
    obj,error=_marker_scope(context)
    if error:
        report({"WARNING"},error)
        return {"CANCELLED"}
    key=_key(context)
    _drop_marker(key)
    marks={k:[] for k in MARK_STYLE}
    result=inspect(context,marks)
    _save_report(context,result)
    if result.issue:
        report({"WARNING"}, result.issue)
        context.area.tag_redraw()
        return {"FINISHED"}
    if not any(marks.values()):
        report({"INFO"},"沒有可顯示的三類問題邊；隱藏、零長度與一般開放邊界不標。")
        context.area.tag_redraw()
        return {"FINISHED"}
    _MARKERS[key]=MarkSession(key,_signature(context),_ptr(context.workspace),
                             _ptr(context.view_layer),_ptr(context.area.spaces.active),
                             monotonic()+MARK_SECONDS,marks,{})
    if len(_MARKERS)>8:
        _drop_marker(next(iter(_MARKERS)))
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick,first_interval=.17)
    context.area.tag_redraw()
    return {"FINISHED"}


class BT_OT_clear_mesh_marks(Operator):
    bl_idname="bt.clear_mesh_marks"
    bl_label="清除位置標記"
    bl_description="只關掉這個視窗的線條，保留上次掃描數字"

    def execute(self,context):
        _drop_marker(_key(context))
        return {"FINISHED"}


@persistent
def _discard_reports(*_args):
    for key in tuple(_MARKERS):
        _drop_marker(key)
    _REPORTS.clear()


_CLASSES=(BT_OT_mesh_health,BT_OT_clear_mesh_health,BT_OT_mark_mesh_health,BT_OT_clear_mesh_marks)


def register():
    global _MARKER_HANDLE
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    for hooks in (bpy.app.handlers.load_pre,bpy.app.handlers.undo_pre,bpy.app.handlers.redo_pre):
        hooks.append(_discard_reports)
    bpy.app.handlers.depsgraph_update_post.append(_mesh_changed)
    if not bpy.app.background:
        _MARKER_HANDLE=bpy.types.SpaceView3D.draw_handler_add(_draw_markers,(),"WINDOW","POST_VIEW")


def unregister():
    global _MARKER_HANDLE
    if _MARKER_HANDLE is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_MARKER_HANDLE,"WINDOW")
        _MARKER_HANDLE=None
    bpy.app.handlers.depsgraph_update_post.remove(_mesh_changed)
    for hooks in (bpy.app.handlers.load_pre,bpy.app.handlers.undo_pre,bpy.app.handlers.redo_pre):
        hooks.remove(_discard_reports)
    _discard_reports()
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
