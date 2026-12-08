"""Read-only sculpt exercise checks. They evaluate results, not stroke history."""

from math import hypot, isclose

import bmesh
from mathutils.bvhtree import BVHTree

from .capstone_checks import _closed_connected
from .panel_checks import _bounds
from .properties import lesson_state
from .validators import ValidationResult

SCULPT_KEYS = {"sculpt_source", "sculpt_copy", "sculpt_resolution", "sculpt_flatten",
               "sculpt_detail_reference", "sculpt_mask", "sculpt_notch"}


def _answer(ok, text):
    return ValidationResult(ok, text)


def _source(obj):
    if (obj.type != "MESH" or obj.modifiers or len(obj.data.vertices) != 482
            or len(obj.data.polygons) != 512 or any(abs(s-1) > .001 for s in obj.scale)):
        return False
    coords = [v.co for v in obj.data.vertices]
    return (all(abs(hypot(hypot(v.x, v.y), v.z/.58)-1) < .012 for v in coords)
            and abs(max(v.z for v in coords)-.58) < .012
            and abs(min(v.z for v in coords)+.58) < .012
            and abs(max(v.x for v in coords)-1) < .012
            and abs(max(v.y for v in coords)-1) < .012)


def _core(bm):
    if not (900 <= len(bm.verts) <= 14000):
        return _answer(False, "目前網格太疏或太密。確認只在練習副本用 Voxel Size 0.075 重網格，不是只改欄位。")
    if not _closed_connected(bm):
        return _answer(False, "網格有破邊、方向不一致或分離面塊。請確認原始體閉合，必要時回到副本重試。")
    lo, hi = _bounds(bm)
    if not (all(.88 <= abs(n) <= 1.12 for n in (lo[0], lo[1], hi[0], hi[1]))
            and -.66 <= lo[2] <= -.49):
        return _answer(False, "輪廓或底部變化太大。請保留圓形外緣和約 -0.58 的底，不要把整顆縮小。")
    return _answer(True, f"找到 {len(bm.verts)} 個頂點的封閉練習網格。")


def _height(tree, x, y, from_above=True):
    start, direction = (2,-1) if from_above else (-2,1)
    p = tree.ray_cast((x,y,start), (0,0,direction), 4)[0]
    return None if p is None else p.z


def _wide_top(tree):
    footprint = [(0,0),(.20,0),(-.20,0),(0,.20),(0,-.20),
                 (.12,.12),(-.12,-.12),(.12,-.12),(-.12,.12)]
    heights = [_height(tree,x,y) for x,y in footprint]
    if (None in heights or any(not .32 <= h <= .49 for h in heights)
            or max(heights)-min(heights) > .083):
        return _answer(False, "頂部中央還沒有較寬的平面。讓中央這一圈約高 0.40–0.47，輕刷過渡，不只壓一個點。")
    underside = [_height(tree,x,y,False) for x,y in footprint[:5]]
    if None in underside or any(not -.65 <= h <= -.49 for h in underside):
        return _answer(False, "底部也被壓扁了。請復原，這次只刷頂面，底部保留原來的曲線。")
    return _answer(True, "找到寬頂和未被一起壓扁的底面；請再由側面看過渡是否平順。")


def _mask(obj):
    attr = obj.data.attributes.get(".sculpt_mask")
    if attr is None or attr.domain != "POINT" or attr.data_type != "FLOAT":
        return _answer(False, "找不到 Sculpt Mask（雕刻遮罩）；不是在 Texture Paint 畫顏色。")
    top, side = [], []
    for v in obj.data.vertices:
        x,y,z = v.co
        if z > .24 and hypot(x,y) < .27:
            top.append(attr.data[v.index].value)
        if x > .69 and hypot(y,z) < .15:
            side.append(attr.data[v.index].value)
    if not top or sum(n >= .65 for n in top) < .65*len(top):
        return _answer(False, "頂面中央遮罩不夠。從頂視把頂面中央刷成深色，再檢查。")
    if not side or sum(n <= .20 for n in side) < .80*len(side):
        return _answer(False, "右側中央也被遮罩或已被刻太深。請保留一塊未遮罩的右側，別遮住整件。")
    return _answer(True, "頂面中央受到遮罩保護，右側中央仍可雕。")


def _side(tree, side, y, z):
    p = tree.ray_cast((2*side,y,z), (-side,0,0), 4)[0]
    return None if p is None else side*p.x


def _notch(tree):
    center = [_side(tree,1,y,z) for y,z in ((0,0),(-.08,0),(.08,0),(0,.055),(0,-.055))]
    opposite = [_side(tree,-1,y,z) for y,z in ((0,0),(-.08,0),(.08,0))]
    shoulders = [_side(tree,1,y,0) for y in (-.30,.30)]
    if None in center+opposite+shoulders or any(x < .91 for x in opposite):
        return _answer(False, "另一側也變形了，或輪廓不完整。復原並關閉鏡射，只雕右側。")
    if any(not .70 <= x <= .92 for x in center) or max(center)-min(center) > .16:
        return _answer(False, "右側還沒形成足夠寬且深的凹點。從正右側看，只在側面中央做短而淺的凹痕。")
    if any(x < .86 for x in shoulders):
        return _answer(False, "凹痕太寬，側面外緣也被削掉。縮小筆刷再從中央刻起。")
    return _answer(True, "確認頂面仍平整、右側有局部凹點，另一側沒有同步凹陷。曲面細節請自行轉視角確認。")


def _same_transform(a, b):
    return all(isclose(x,y,rel_tol=0,abs_tol=.0002)
               for u,v in zip(a.matrix_world,b.matrix_world) for x,y in zip(u,v))


def _original(context, obj):
    return obj is not None and context.scene.objects.get(obj.name) == obj and _source(obj)


def check_sculpt(context, state, key):
    active = context.active_object
    if active is None or active.type != "MESH" or context.mode != "OBJECT":
        return _answer(False, "先從雕刻模式回到物件模式，再選取指定練習網格並檢查。")
    if key == "sculpt_source":
        if not _source(active):
            return _answer(False, "請選 32 × 16 的 UV Sphere，僅在編輯模式用 S Z 0.58 做原件。")
        return _answer(True, "已指定低面數原件，現在請複製；不要直接在原件雕刻。")
    intro = lesson_state(context.scene, "sculpt_base")
    original = intro.target
    if not _original(context, original):
        return _answer(False, "找不到完整低面數原件，或原件已改動。請還原或在上一課重新指定原件。")
    if (active == original or active.data == original.data or not _same_transform(active, original)
            or active.modifiers or active.data.shape_keys):
        return _answer(False, "請選同位置、無修改器的獨立副本（Shift + D → Esc），不要選原件或 Alt + D。")
    if key == "sculpt_copy":
        if not _source(active):
            return _answer(False, "請先指定形狀未改的低面數副本，下一步才進行重網格。")
        return _answer(True, "已指定獨立副本；重網格只在這個副本上執行。")
    if key == "sculpt_detail_reference" and not intro.completed:
        return _answer(False, "請先完成上一堂的黏土紙鎮寬頂。")
    if active != intro.practice_target or (key in {"sculpt_mask","sculpt_notch"} and active != state.target):
        return _answer(False, "請選上一堂指定的同一個雕刻副本；其他網格不會算進度。")
    bm = bmesh.new()
    try:
        bm.from_mesh(active.data)
        core = _core(bm)
        if not core.ok:
            return core
        tree = BVHTree.FromBMesh(bm)
        if key == "sculpt_resolution":
            center = _height(tree,0,0)
            if center is None or not .49 <= center <= .66:
                return _answer(False, "重網格應保留原本凸圓頂，這一步先確認網格密度；下一步才壓平。")
            return core
        top = _wide_top(tree)
        if key in {"sculpt_flatten","sculpt_detail_reference"} or not top.ok:
            return top
        mask = _mask(active)
        if key == "sculpt_mask" or not mask.ok:
            return mask
        return _notch(tree)
    finally:
        bm.free()
