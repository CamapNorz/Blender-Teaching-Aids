"""Read-only checks of the cage and evaluated hard-surface exercises."""
import bmesh

from .validators import ValidationResult

OBJECT_KEYS={"block_scale","block_apply","block_bevel","subdiv_round","subdiv_support"}


def _ok(message):
    return ValidationResult(True,message)


def _no(message):
    return ValidationResult(False,message)


def _near(values,target,tolerance=.035):
    return all(abs(a-b)<=tolerance for a,b in zip(values,target))


def _vertices(bm):
    return [tuple(v.co) for v in bm.verts]


def _is_box(bm,halves):
    wanted={(x*halves[0],y*halves[1],z*halves[2]) for x in (-1,1) for y in (-1,1) for z in (-1,1)}
    if len(bm.verts)!=8 or len(bm.edges)!=12 or len(bm.faces)!=6:
        return False
    for p in _vertices(bm):
        q=next((q for q in wanted if _near(p,q)),None)
        if q is None:
            return False
        wanted.remove(q)
    return not wanted and all(len(f.verts)==4 for f in bm.faces) and _closed(bm)


def _closed(bm):
    return (len(bm.faces)>0 and all(v.link_faces for v in bm.verts)
            and all(e.is_manifold and e.is_contiguous for e in bm.edges))


def _bounds(bm):
    coords=_vertices(bm)
    return tuple(max((abs(p[i]) for p in coords),default=0) for i in range(3))


def _corner_score(bm):
    # The closest surface sample to a cube's diagonal corner, where larger means sharper.
    return max((min(abs(x) for x in v.co) for v in bm.verts),default=0)


def _evaluated(context,target,check):
    evaluated=target.evaluated_get(context.evaluated_depsgraph_get())
    data=evaluated.to_mesh()
    bm=bmesh.new()
    try:
        bm.from_mesh(data)
        return check(bm)
    finally:
        bm.free()
        evaluated.to_mesh_clear()


def _block(context,target,bm,key):
    if key=="block_scale":
        if not _is_box(bm,(1,1,1)) or not _near(target.scale,(2,1,1)):
            return _no("在物件模式把 X 縮放成 2；基礎網格仍應是原本的立方體。")
        return _ok("外形已拉長，縮放值仍是 2、1、1。")
    if not _near(target.scale,(1,1,1),.02):
        return _no("物件縮放還沒套用：在物件模式用 Ctrl + A → Scale，保留原有長度。")
    if not _is_box(bm,(2,1,1)):
        return _no("套用後外形仍須是 4 × 2 × 2、原始六面。請不要把 Scale 直接改回 1。")
    if key=="block_apply":
        return _ok("外形仍是 4 × 2 × 2，Scale 已回到 1、1、1。")
    visible=[m for m in target.modifiers if m.show_viewport]
    if len(visible)!=1 or visible[0].type!="BEVEL":
        return _no("需要保留一個啟用的 Bevel Modifier。不要把它套用到原始網格。")
    mod=visible[0]
    if mod.affect!="EDGES" or mod.offset_type!="OFFSET" or abs(mod.width-.12)>.04 or mod.segments!=3:
        return _no("用 Edges / Offset 倒角，Amount 設 0.12、Segments 設 3。")
    def verify(result):
        corners=lambda v: _near(tuple(abs(x) for x in v.co),(2,1,1),.015)
        if (len(result.verts)<=8 or not _near(_bounds(result),(2,1,1)) or not _closed(result)
                or any(corners(v) for v in result.verts)):
            return _no("計算後還保留尖角或錯誤的外框。確認限制模式允許所有直角邊倒角。")
        return _ok("倒角通過：原始六面保留，計算結果已修圓且外框尺寸不變。")
    return _evaluated(context,target,verify)


def _subdiv(context,target,bm,key):
    visible=[m for m in target.modifiers if m.show_viewport]
    if len(visible)!=1 or visible[0].type!="SUBSURF":
        return _no("需要一個有啟用視窗顯示的 Subdivision Surface 修改器；不要套用。")
    mod=visible[0]
    if mod.subdivision_type!="CATMULL_CLARK" or mod.levels!=2:
        return _no("選 Catmull-Clark，並把 Viewport Levels（不是 Render）設為 2。")
    if key=="subdiv_round" and not _is_box(bm,(1,1,1)):
        return _no("先用原本六面方塊對比沒有支撐邊的結果，不要先細分或倒角。")
    if key=="subdiv_support":
        if len(bm.verts)==8:
            return _no("基礎網格還只有 8 點。進編輯模式全選邊，以 Ctrl + B 加窄倒角。")
        if (len(bm.verts)!=24 or len(bm.faces)!=26 or not _closed(bm)
                or any(not _near(sorted(abs(x) for x in p),(.9,.9,1),.06) for p in _vertices(bm))):
            return _no("應全選原始邊，做一次寬 0.10、單一 Segments 的窄倒角；不要把修改器套用。")
    def verify(result):
        corner=_corner_score(result)
        if not _closed(result) or len(result.verts)<=len(bm.verts):
            return _no("視窗計算沒有得到封閉的細分結果。確認修改器仍開著。")
        if key=="subdiv_round":
            if corner>.8:
                return _no("目前角落還太尖。確認沒有手動銳摺、支撐邊或 Simple 模式。")
            return _ok("已看到平滑後的圓化；底層網格仍是六面方塊。")
        if corner<.83:
            return _no("窄倒角仍沒保住輪廓；確認在所有原始邊上加入接近外角的支撐邊。")
        return _ok("支撐邊通過：同樣的細分層級保住方塊輪廓，而且修改器未套用。")
    return _evaluated(context,target,verify)


def check_surface(context,target,bm,key):
    return _block(context,target,bm,key) if key.startswith("block_") else _subdiv(context,target,bm,key)
