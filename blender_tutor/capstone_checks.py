"""Outcome-oriented organizer checks; planning and aesthetics remain learner self-checks."""

from collections import deque
from contextlib import contextmanager
from math import isfinite

import bmesh
from mathutils.bvhtree import BVHTree

from .panel_checks import _bounds, _closed
from .uv_checks import _area, _intersection_area
from .validators import ValidationResult


CAPSTONE_KEYS = {"organizer_reference", "organizer_shape", "delivery_reference",
                 "delivery_mesh", "delivery_uv"}
GRID = 39
MAX_TRIANGLES = 12000


def _result(ok, message):
    return ValidationResult(ok, message)


@contextmanager
def _surface(context, obj):
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    try:
        if mesh is not None:
            bm.from_mesh(mesh)
        yield bm
    finally:
        bm.free()
        if mesh is not None:
            evaluated.to_mesh_clear()


def _closed_connected(bm):
    if not _closed(bm) or any(f.calc_area() == 0 for f in bm.faces):
        return False
    seen = {next(iter(bm.faces))}
    frontier = list(seen)
    while frontier:
        for edge in frontier.pop().edges:
            for face in edge.link_faces:
                if face not in seen:
                    seen.add(face)
                    frontier.append(face)
    return len(seen) == len(bm.faces) and bm.calc_volume(signed=True) > 0


def _enclosed_floors(bm, low, high):
    tree = BVHTree.FromBMesh(bm)
    w, d, h = (b-a for a, b in zip(low, high))
    # Include one ring outside the envelope to distinguish passages and missing
    # outer walls from the closed floor basins inside the organizer.
    openings = set()
    floor_band = set()
    rim = high[2] - .16*h
    for i in range(1, GRID - 1):
        x = low[0] + (i-.5)*w/(GRID-2)
        for j in range(1, GRID - 1):
            y = low[1] + (j-.5)*d/(GRID-2)
            top, up, _, _ = tree.ray_cast((x,y,high[2]+.1*h), (0,0,-1), 1.2*h)
            if top is None or top.z < rim:
                openings.add((i,j))
                if top is not None:
                    bottom, n, _, _ = tree.ray_cast((x,y,low[2]-.1*h), (0,0,1), 1.2*h)
                    if (bottom is not None and up.z > .6 and n.z < -.6
                            and bottom.z <= low[2]+.22*h and top.z-bottom.z > .025*h):
                        floor_band.add((i,j))

    remaining = openings
    remaining.update((i,j) for i in range(GRID) for j in range(GRID)
                     if i in (0, GRID-1) or j in (0, GRID-1))
    basin_count = 0
    while remaining:
        start = remaining.pop()
        queue = deque([start])
        component = {start}
        external = False
        while queue:
            i,j = queue.popleft()
            if i in (0, GRID-1) or j in (0, GRID-1):
                external = True
            for n in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
                if n in remaining:
                    remaining.remove(n)
                    component.add(n)
                    queue.append(n)
        if external or len(component) < GRID*GRID*.025:
            continue
        floor_cells = floor_band.intersection(component)
        if len(floor_cells) < .75*len(component):
            continue
        if any(all((i+dx,j+dy) in floor_cells for dx in (-1,0,1) for dy in (-1,0,1))
               for i,j in floor_cells):
            basin_count += 1
    return basin_count


def _form(bm):
    if len(bm.faces) > MAX_TRIANGLES or not _closed_connected(bm):
        return _result(False, "本體應是一個不漏的封閉外殼、法線朝外，不能有遊離面或重疊分件；先修網格再檢查。")
    low, high = _bounds(bm)
    w, d, h = (b-a for a, b in zip(low, high))
    if min(w,d,h) <= 1e-7 or h > max(w,d)*1.8:
        return _result(False, "請讓收納盤的兩格朝本體局部 +Z 開口。若局部軸已偏轉，先調整本體朝向。")
    count = _enclosed_floors(bm, low, high)
    if count < 2:
        return _result(False, f"取樣只找到 {count} 格有底凹槽。從正上方確認格子夠寬、夠深，隔牆將兩格分開，且格底沒有穿透。")
    return _result(True, f"找到 {count} 格分隔且有底的凹槽；本體是單一封閉網格。尺寸、手感與取物空間仍請自行對照。")


def _same_shape(a, b):
    low, high = _bounds(a)
    tol = max(y-x for x,y in zip(low, high))*.003
    lo2, hi2 = _bounds(b)
    if any(abs(x-y) > tol for x,y in zip(low+high, lo2+hi2)):
        return False
    if abs(a.calc_volume() - b.calc_volume()) > abs(a.calc_volume())*.025:
        return False
    for s,t in ((a,b),(b,a)):
        tree = BVHTree.FromBMesh(t)
        # Loop triangles avoid a face median outside a concave N-gon.
        samples = [v.co for v in s.verts] + [
            (tri[0].vert.co + tri[1].vert.co + tri[2].vert.co)/3
            for tri in s.calc_loop_triangles()]
        if any(tree.find_nearest(q, tol)[0] is None for q in samples):
            return False
    return True


def _uv(mesh):
    layer = mesh.uv_layers.active
    if layer is None:
        return _result(False, "交付件沒有作用中的 UV Map。選全部面，再執行 Unwrap 或 Smart UV Project。")
    mesh.calc_loop_triangles()
    if len(mesh.loop_triangles) > MAX_TRIANGLES:
        return _result(False, "本練習的 UV 自檢只接受最多 12,000 三角面；先做一份輕量交付副本。")
    boxes = []
    coverage = 0
    for tri in mesh.loop_triangles:
        poly = [tuple(layer.uv[i].vector) for i in tri.loops]
        if any(not isfinite(v) or v < -1e-6 or v > 1.000001 for pos in poly for v in pos):
            return _result(False, "有 UV 超出 0–1 方框。重新排版，或往內移動越界的島。")
        area = abs(_area(poly))
        if area <= 1e-11:
            return _result(False, "有未展開或塌成線／點的面，請確認全部面都進行 UV 展開。")
        coverage += area
        u,v = zip(*poly)
        boxes.append((min(u),max(u),min(v),max(v),poly))
    active = []
    for x0,x1,y0,y1,poly in sorted(boxes, key=lambda box:box[0]):
        active = [b for b in active if b[1] > x0+1e-7]
        if any(yy1 > y0+1e-7 and y1 > yy0+1e-7
               and _intersection_area(poly, other) > 1e-8
               for _,_,yy0,yy1,other in active):
            return _result(False, "找到面積重疊的 UV 面。先拆開堆疊的島，再重新 Pack Islands。")
        active.append((x0,x1,y0,y1,poly))
    if coverage < .12:
        return _result(False, f"UV 目前約只使用 {coverage:.0%} 的方框。重新排列時開啟 Scale，保留合理餘白。")
    return _result(True, f"交付件 UV 在 0–1 內，未找到面積重疊，使用約 {coverage:.0%}。請再目視確認棋盤拉伸、餘白和交件畫面。")


def check_capstone(context, state, key):
    active = context.active_object
    if active is None or active.type != "MESH" or context.mode != "OBJECT":
        return _result(False, "請按 Tab 回物件模式，再選取本體或交付網格。")
    if key == "organizer_reference":
        return _result(True, "已指定本體。教練不會替你判定草圖；把用途與兩格尺寸留在旁邊供自檢。")
    if key == "delivery_reference":
        with _surface(context, active) as bm:
            return _form(bm)
    source = state.target
    if source is None or source.type != "MESH" or context.scene.objects.get(source.name) != source:
        return _result(False, "找不到原本指定的本體。請回第一步重新指定。")
    if key == "organizer_shape":
        if active != source:
            return _result(False, "請選回這堂指定的本體，不要選切割物。")
        with _surface(context, source) as bm:
            return _form(bm)
    if active == source or active.data == source.data or active.modifiers:
        return _result(False, "請選一個有獨立 Mesh 資料、已整理成純網格的交付副本；不要選原件。")
    if any(abs(a-b) > .0001 for l,r in zip(active.matrix_world, source.matrix_world) for a,b in zip(l,r)):
        return _result(False, "請保留交付副本位置、旋轉與縮放，以便與原件比對。")
    with _surface(context, source) as original, _surface(context, active) as final:
        if len(original.faces) > MAX_TRIANGLES or len(final.faces) > MAX_TRIANGLES:
            return _result(False, "網格過密超出這堂課的檢查範圍，請減少不必要的細分。")
        if not _closed_connected(original) or not _closed_connected(final) or not _same_shape(original, final):
            return _result(False, "交付網格與原件的形狀不一致，或網格不再封閉。檢查是否漏套用修改器或有誤移動。")
    if key == "delivery_uv":
        return _uv(active.data)
    return _result(True, "交付副本是獨立網格，形狀與原件吻合；可在副本展開 UV。")
