"""Read-only validators for the cube repair and welded Mirror courses."""
import bmesh

from .validators import ValidationResult

CUBE = {(x,y,z) for x in (-1,1) for y in (-1,1) for z in (-1,1)}
HALF = {(x,y,z) for x in (0,1) for y in (-1,1) for z in (-1,1)}
FULL = {(x,y,z) for x in (-1,0,1) for y in (-1,1) for z in (-1,1)}


def _no(text):
    return ValidationResult(False,text)


def _yes(text):
    return ValidationResult(True,text)


def _points(bm,wanted):
    remaining=set(wanted)
    for v in bm.verts:
        hit=[p for p in remaining if all(abs(a-b)<.025 for a,b in zip(p,v.co))]
        if len(hit)!=1:
            return False
        remaining.remove(hit[0])
    return not remaining


def _quads(bm,count):
    return len(bm.faces)==count and all(len(f.verts)==4 and f.calc_area()>1e-6 for f in bm.faces)


def _sealed(bm):
    return all(e.is_manifold and e.is_contiguous for e in bm.edges)


def check_repair(bm,key):
    if key=="repair_duplicate":
        loose = [f for f in bm.faces if all(len(v.link_faces)==1 for v in f.verts)]
        if len(bm.verts)!=12 or not _quads(bm,7) or len(loose)!=1:
            return _no("找不到完全重疊的複製面。只選一面，Shift + D 後按 Esc。")
        if any(not e.link_faces for e in bm.edges):
            return ValidationResult(False,"找到額外的游離邊，不是單純的一片重疊面。",
                                    suggestion="只移除沒有連到面的游離邊，保留真正複製的四邊面。")
        def corner(v):
            return tuple(1 if p>0 else -1 for p in v.co) if all(abs(abs(p)-1)<.025 for p in v.co) else None
        corners=lambda face: frozenset(corner(v) for v in face.verts)
        expected={frozenset(p for p in CUBE if p[axis]==sign) for axis in range(3) for sign in (-1,1)}
        originals=[f for f in bm.faces if f!=loose[0]]
        if ({corners(f) for f in originals}!=expected
                or any(not e.is_manifold for f in originals for e in f.edges)
                or any(not e.is_boundary for e in loose[0].edges)):
            return _no("原本的方塊還應保留六片外側面；先恢復完整方塊。")
        reference=next((f for f in originals if corners(f)==corners(loose[0])),None)
        if reference is None:
            return ValidationResult(False,"多了一片分離面，但它並沒有蓋在方塊外側的原面上。",
                                    "分離面的四角沒有對準同一片外側面。",
                                    "刪除多出的斜面，只選現有的一片外側面，Shift + D 後按 Esc，留下原地副本。")
        originals_by_corner={corner(v):v.co for v in reference.verts}
        # Match the actual approved base, not rounded ideal stock coordinates.
        delta=max((v.co-originals_by_corner[corner(v)]).length for v in loose[0].verts)
        if delta>.0001:
            return ValidationResult(False,"複製面沒有完全貼回原面。",
                                    f"對應角落最遠相差 {delta:.4f} 單位。",
                                    "復原移動，或重做 Shift + D 後直接按 Esc，取消位移而不取消副本。")
        return _yes("找到重疊的複製面：新的四角與同一片原外側面重合。")
    if not (_points(bm,CUBE) and _quads(bm,6) and len(bm.edges)==12 and all(e.is_manifold for e in bm.edges)):
        return _no("方塊應恢復為封閉的 8 點、12 邊、6 面。請全選再依距離合併。")
    # Only this centered, convex exercise cube permits the radial normal test.
    inward=sum(f.normal.dot(f.calc_center_median())<-.25 for f in bm.faces)
    if key=="repair_flipped":
        if inward!=1:
            return _no(f"目前找到 {inward} 個朝內的面；請只選一面，Alt + N → Flip。")
        return _yes("找到一個反向面。下一步修復它。")
    if inward or not _sealed(bm) or bm.calc_volume(signed=True)<=1e-7:
        return ValidationResult(False,
                                "六個面都朝內，還沒有重算成朝外。" if inward==6 else "面方向還不一致。",
                                f"{inward}／6 個面朝內。",
                                "編輯模式全選（A）→ Shift + N（Recalculate Outside／重算外側）。")
    if key=="repair_weld":
        return _yes("已清除重疊頂點與面，回復封閉的方塊。")
    return _yes("修復通過：網格封閉，六個面方向都朝外。")


def _half(bm,open_seam):
    if not (_points(bm,HALF) and len(bm.edges)==12 and _quads(bm,5 if open_seam else 6)):
        return False
    if not open_seam:
        return _sealed(bm)
    seam=[e for e in bm.edges if e.is_boundary]
    return (len(seam)==4 and all(all(abs(v.co.x)<.025 for v in e.verts) for e in seam)
            and all(e.is_manifold and e.is_contiguous for e in bm.edges if not e.is_boundary))


def check_mirror(context,target,bm,key):
    if key!="mirror_half" and _half(bm,False):
        return _no("X = 0 的隔板仍在。從左側選這一面，用「僅面」刪除。")
    if not _half(bm,key!="mirror_half"):
        return _no("半邊需要落在 X = 0 到 1；若正在開中線，只移除 X = 0 的面。")
    if key=="mirror_half":
        return _yes("右半邊已就位，左側面正好位於 X = 0。")
    if key=="mirror_open":
        return _yes("中間隔板已移除，四條中線邊保留。")
    mods=[m for m in target.modifiers if m.type=="MIRROR" and m.show_viewport]
    if len(mods)!=1 or tuple(mods[0].use_axis)!=(True,False,False):
        return _no("需要啟用的 Mirror（鏡像）且只勾 X。右側扳手 → 新增修改器 → 生成 → 鏡像；不要套用。")
    if mods[0].mirror_object is not None:
        return _no("此題用物件自己的原點，請清空 Mirror Object。")
    if not mods[0].use_mirror_merge:
        return _no("打開 Merge（合併），讓兩側共用四個中線點。")
    obj=target.evaluated_get(context.evaluated_depsgraph_get())
    data=obj.to_mesh()
    evaluated=bmesh.new()
    try:
        evaluated.from_mesh(data)
        if not (_points(evaluated,FULL) and _quads(evaluated,10) and len(evaluated.edges)==20 and _sealed(evaluated)):
            return _no("鏡射結果應封閉並共用中線。檢查原點、中線與其他修改器。")
        return _yes("鏡射完成：原始網格保留半邊，生成的兩側對稱且中線已接合。")
    finally:
        evaluated.free()
        obj.to_mesh_clear()
