"""Outcome checks for a modest L-section shelf, not engineering certification."""

from math import isfinite

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .capstone_checks import _closed_connected, _surface
from .panel_checks import _bounds
from .validators import ValidationResult

TRANSFER_KEYS={"shelf_reference","shelf_result"}
DOWN=Vector((0,0,-1))
UP=Vector((0,0,1))
FORWARD=Vector((0,1,0))
BACKWARD=Vector((0,-1,0))


def _missing(reason,actual,suggestion):
    return ValidationResult(False,reason,actual,suggestion)


def _hits(tree, from_start, forward, distance, epsilon):
    """Enter and leave a continuous material band, as sampled by one ray."""
    first,n1,_,_=tree.ray_cast(from_start,forward,distance)
    if first is None or n1.dot(forward)>-.53:
        return None
    second,n2,_,_=tree.ray_cast(first+forward*epsilon,forward,distance)
    if second is None or n2.dot(forward)<.53:
        return None
    return first, second


def _inspect_shelf(bm):
    if not len(bm.faces) or len(bm.faces)>6000:
        return _missing("本體沒有實體面，或太密而超出這堂的檢查範圍。",
                        f"目前 {len(bm.faces)} 面。","先用容易看清側面的單一網格，少用不必要的細分。")
    if not _closed_connected(bm):
        return _missing("本體不是一個封閉、連續且朝外的網格。",
                        "有破口、分離件或面向／體積異常。",
                        "貼在一起不等於連成一體；檢查重疊、游離元素，或在封閉網格上重算法線。")
    if not all(isfinite(a) for v in bm.verts for a in v.co):
        return _missing("網格數值不正常。","找到無法比較的頂點。","復原異常操作，再檢查。")
    lo,hi=_bounds(bm)
    w,d,h=(b-a for a,b in zip(lo,hi))
    span=f"局部寬、深、高：{w:.2f} × {d:.2f} × {h:.2f}。"
    if min(w,d,h) < 1e-5 or w < .75*d or h<.23*d or h>2.2*d:
        return _missing("目前比例不適合這個層架練習。",span,
                        "確認局部 X 左右、+Y 朝前、+Z 朝上；平板需要足夠深度，背板高度不可太小或太高。")
    tree=BVHTree.FromBMesh(bm)
    eps=min(w,d,h)*.002
    xs=[lo[0]+w*f for f in (.20,.50,.80)]
    z_layers={}
    decks=[]
    for x in xs:
        for sample in (.43,.61,.79):
            y=lo[1]+d*sample
            hit=_hits(tree,(x,y,hi[2]+.1*h),DOWN,h*1.3,eps)
            if hit is None:
                return _missing("前方沒有連續可承放東西的平台。",f"{span} 前向 {sample:.0%} 處未找到成對的上／下表面。",
                                "從頂視檢查是不是挖穿了平台；從側面確認平台上、下表面仍在。")
            top,bottom=hit
            height=(top.z-lo[2])/h
            solid=(top.z-bottom.z)/h
            if not .065<=solid<=.48 or not .09<=height<=.50 or bottom.z>lo[2]+.12*h:
                return _missing("平台太薄、太高，或前上方還沒留下開口。",
                                f"{span} 一處實體厚 {solid:.0%}、平台頂高 {height:.0%}（相對總高）。",
                                "從側面要看出 L：下方留托板，拿掉前上方多餘的材料。")
            decks.append((top.z,bottom.z))
            if sample==.61:
                z_layers[x]=(top.z+bottom.z)*.5
    if max(z for z,_ in decks)-min(z for z,_ in decks) > .09*h:
        return _missing("平台上的幾個取樣高度差太大。",span,
                        "本題要放小物，請保留大致平坦的托板，不要做成斜坡。")
    backs=[]
    for x in xs:
        for sample in (.67,.81):
            z=lo[2]+h*sample
            hit=_hits(tree,(x,lo[1]-.1*d,z),FORWARD,d*1.3,eps)
            if hit is None:
                return _missing("沒有找到向上延伸的連續後板。",f"{span} 背面高度 {sample:.0%} 處缺少實體。",
                                "從左或右看，確認後方（−Y）有一道向上且有厚度的背板，而不是只留平板。")
            rear,inner=hit
            thickness=(inner.y-rear.y)/d
            if rear.y>lo[1]+.12*d or not .055<=thickness<=.42:
                return _missing("後板沒有留足厚度，或幾乎填滿前後深度。",
                                f"{span} 一處背板厚 {thickness:.0%}（相對總深）。",
                                "確認切除的是前上方，後板仍在背面，而且前方有空間。")
            backs.append(inner.y-rear.y)
    for x,z in z_layers.items():
        hit=_hits(tree,(x,hi[1]+.1*d,z),BACKWARD,d*1.3,eps)
        if hit is None or hit[0].y<hi[1]-.12*d or hit[1].y>lo[1]+.12*d:
            return _missing("平台與後板之間有材料中斷。",span,
                            "從側面檢查 L 形內角與底部，不能只用外觀上碰到但未接合的兩件。")
    deck=min(a-b for a,b in decks)
    return ValidationResult(True,"找到平坦前托板、直立後板與連續的一體式結構。",
                            f"{span} 取樣最薄：托板 {deck:.2f}、後板 {min(backs):.2f}。",
                            "自行檢查邊角與使用空間；這不是承重或製造認證。")


def check_transfer(context,state,key):
    active=context.active_object
    if not active or active.type!="MESH" or context.mode!="OBJECT":
        return _missing("請回物件模式並選練習網格。","目前不是可檢查的 Mesh。",
                        "不要選切割器；要檢查的是真正放小物的層架本體。")
    if key=="shelf_reference":
        if not active.data.polygons:
            return _missing("請選有網格面的建模起點。","目前沒有面。","從一顆新立方體或你的初步網格開始。")
        return ValidationResult(True,"已指定本體。先自己試，再視需要開提示。")
    if active!=state.target:
        return _missing("請選回這堂指定的本體。","目前選的是不同物件。",
                        "如已另建本體，可回第一步重新指定，不必刪除舊物件。")
    scale=tuple(v.length for v in active.matrix_world.to_3x3().col)
    if not all(isfinite(a) and a>1e-6 for a in scale):
        return _missing("物件縮放過小或有異常。","找不到三個有效局部軸。","復原縮放或在 N → Item 核對。")
    with _surface(context,active) as bm:
        # Work on a private evaluated BMesh. World rotation or translation
        # should not change how the shelf behaves in its own frame.
        for v in bm.verts:
            v.co=tuple(a*b for a,b in zip(v.co,scale))
        bm.normal_update()
        return _inspect_shelf(bm)
