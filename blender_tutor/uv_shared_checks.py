"""Read-only two-panel atlas exercise: genuine world area, not object Scale fields."""
from math import isfinite, sqrt

import bmesh

from .uv_checks import _area, _convex, _intersection_area
from .validators import ValidationResult

KEYS = {"atlas_pair", "atlas_shared"}
MIN_PADDING = 4 / 1024


def _no(message, actual="", suggestion=""):
    return ValidationResult(False, message, actual=actual, suggestion=suggestion)


def _dist2(p, a, b):
    x, y = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((p[0]-a[0])*x+(p[1]-a[1])*y)/(x*x+y*y)))
    return (p[0]-a[0]-t*x)**2 + (p[1]-a[1]-t*y)**2


def _gap(a,b):
    def nearest(p,q):
        return min(_dist2(point,u,v) for point in p for u,v in zip(q,q[1:]+q[:1]))
    return sqrt(min(nearest(a,b),nearest(b,a)))


def _panel(obj, read_uv):
    own = obj.mode != "EDIT"
    bm = bmesh.new() if own else bmesh.from_edit_mesh(obj.data)
    try:
        if own:
            bm.from_mesh(obj.data)
        if len(bm.verts)!=4 or len(bm.edges)!=4 or len(bm.faces)!=1:
            return None
        f = next(iter(bm.faces))
        coords = [obj.matrix_world @ v.co for v in f.verts]
        origin, b, c, d = coords
        ab, ad, ac = b-origin, d-origin, c-origin
        u, v = ab.length, ad.length
        if (min(u,v)<.05 or abs(ab.dot(ad))>u*v*.015
                or (ac-ab-ad).length>max(u,v)*.015):
            return None
        layer = bm.loops.layers.uv.active if read_uv else None
        uv = tuple(tuple(loop[layer].uv) for loop in f.loops) if layer else None
        return ab.cross(ad).length, uv
    finally:
        if own:
            bm.free()


def check_uv_shared(context,state,key):
    if context.mode not in {"OBJECT", "EDIT_MESH"}:
        return _no("請回物件模式或多物件編輯模式，再檢查兩塊牌面。")
    selected = context.objects_in_mode if context.mode=="EDIT_MESH" else context.selected_objects
    if (len(selected)!=2 or any(o.type!="MESH" for o in selected)
            or selected[0].data==selected[1].data
            or any(any(m.show_viewport for m in o.modifiers) for o in selected)):
        return _no("只選兩個獨立的網格牌面；不要連結複製、不要加有作用的修改器。")
    setup = key=="atlas_pair"
    if not setup and set(selected)!={state.target,state.practice_target}:
        return _no("請選回第一步指定的兩塊牌面；要換對象可回第一步。")
    pairs = [_panel(o, not setup) for o in selected]
    if any(p is None for p in pairs):
        return _no("每塊應是單一長方形面，不需要厚度或額外邊。")
    (a,p),(b,q) = pairs
    ratio = max(a,b)/min(a,b)
    if not 1.65<=ratio<=2.4:
        return _no("大牌面的 3D 面積要約為小牌面兩倍。",
                   f"目前世界面積比 {ratio:.2f}×。",
                   "例：2 × 1 與 1 × 1。把兩塊錯開能看得更清楚。")
    if setup:
        return ValidationResult(True,f"已記錄兩塊牌面，世界面積比 {ratio:.2f}×。",
                                subject=selected[0],payload=(selected[1],))
    if any(not uv or any(not isfinite(x) for xy in uv for x in xy) or not _convex(uv) for uv in (p,q)):
        return _no("兩塊都需要作用中的 UV；不能塌縮或自交。先展開再排版。")
    pa,qa = abs(_area(p)),abs(_area(q))
    if min(pa,qa)<1e-7:
        return _no("有一塊 UV 接近零面積。請重新展開。")
    dp,dq = sqrt(pa/a),sqrt(qa/b)
    spread = max(dp,dq)/min(dp,dq)
    if spread>1.12:
        return _no("兩塊牌面的貼圖密度不一致。",
                   f"3D 面積比 {ratio:.2f}×；UV 面積比 {max(pa,qa)/min(pa,qa):.2f}×；每單位線性密度差 {(spread-1):.0%}。",
                   "在同一個 UV Editor 全選兩塊的 UV，再 Average Islands Scale。")
    if any(not (-1e-6<=x<=1.000001) for uv in (p,q) for xy in uv for x in xy):
        return _no("有牌面 UV 超出同一張 0–1 貼圖。請一起 Pack Islands。")
    if _intersection_area(p,q)>1e-8:
        return _no("兩個物件的 UV 有實際面積重疊。",
                   suggestion="別分開 Pack：讓兩塊都在多物件編輯模式並全選，再一起排列。")
    if pa+qa<.25:
        return _no("兩塊加起來用不到四分之一張貼圖；請一起放大，或 Pack Islands 開啟 Scale。",
                   f"目前覆蓋約 {pa+qa:.0%}。")
    edge = min(min(x,1-x) for uv in (p,q) for xy in uv for x in xy)
    gap = _gap(p,q)
    if min(gap,edge)<MIN_PADDING-1e-6:
        return _no("留白不夠：島與島、島與方框邊緣都要留空。",
                   f"換算到 1024 貼圖：最近島距 {gap*1024:.1f} px、方框距 {edge*1024:.1f} px；此題都至少 4 px。",
                   "一起 Pack Islands；Margin Method 用 Fraction，Margin 從 0.01 試起。")
    return ValidationResult(True,f"共用貼圖通過：線性密度差 {(spread-1):.0%}，無重疊，最近留白 {min(gap,edge)*1024:.1f} px（以 1024 計）。仍需看棋盤格是否拉長。")
