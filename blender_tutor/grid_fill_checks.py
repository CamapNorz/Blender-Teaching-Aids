"""Check a real shared-rim quad cap, whether grid-filled or hand built."""
from itertools import combinations
from math import isfinite

import bmesh

from .uv_checks import _area, _intersection_area
from .validators import ValidationResult

KEYS={"grid_rim","grid_cap"}
EPS=.028


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _frame(bm):
    return tuple(f(v.co[i] for v in bm.verts) for f in (min,max) for i in range(3))


def _connected(bm):
    seen={next(iter(bm.verts))}
    open_verts=list(seen)
    while open_verts:
        v=open_verts.pop()
        for e in v.link_edges:
            other=e.other_vert(v)
            if other not in seen:
                seen.add(other); open_verts.append(other)
    return len(seen)==len(bm.verts)


def _rim(edges,lo,hi):
    verts={v for e in edges for v in e.verts}
    if len(edges)!=8 or len(verts)!=8:
        return _no("需要一圈 8 點的上緣，不是兩圈或已封起來的面。",
                   f"上緣找到 {len(edges)} 邊、{len(verts)} 點。",
                   "一個矩形四角各一點、四邊中央各一點；不用在角落重疊加點。")
    x0,y0,_=lo; x1,y1,_=hi
    sx,sy=x1-x0,y1-y0
    def key(v):
        x=(v.co.x-x0)/sx
        y=(v.co.y-y0)/sy
        a=0 if x<.04 else 2 if x>.96 else 1 if .26<x<.74 else None
        b=0 if y<.04 else 2 if y>.96 else 1 if .26<y<.74 else None
        return a,b
    ring={(v):key(v) for v in verts}
    expected=[(0,0),(1,0),(2,0),(2,1),(2,2),(1,2),(0,2),(0,1)]
    if set(ring.values())!=set(expected):
        return _no("上緣四角和四邊的分點沒有對齊矩形邊界。",
                   suggestion="每一邊只留一個中間點，太靠角落會做出狹長面。")
    wanted={frozenset((p,q)) for p,q in zip(expected,expected[1:]+expected[:1])}
    if {frozenset(ring[v] for v in e.verts) for e in edges}!=wanted:
        return _no("上緣沒有沿矩形外框連成單一封閉輪廓。")
    return None


def _quad_shape(face):
    ps=list(v.co.xy for v in face.verts)
    edges=[b-a for a,b in zip(ps,ps[1:]+ps[:1])]
    lengths=[e.length for e in edges]
    if min(lengths)<1e-6 or min(lengths)/max(lengths)<.19:
        return False
    # Convexity and minimum corner sine; nearly collinear/reversed points mean
    # Grid Fill paired the wrong perimeter indices or introduced a skinny fan.
    turns=[a.cross(b) for a,b in zip(edges,edges[1:]+edges[:1])]
    if not (all(t>0 for t in turns) or all(t<0 for t in turns)):
        return False
    return all(abs(t)/(a*b)>=.32 for t,a,b in zip(turns,lengths,lengths[1:]+lengths[:1]))


def check_grid_fill(context,state,key):
    obj=context.active_object
    first=key=="grid_rim"
    if not obj or obj.type!="MESH" or context.mode not in {"OBJECT","EDIT_MESH"} or (not first and obj!=state.target):
        return _no("選取本課的淺盒網格，使用物件或網格編輯模式。")
    own=obj.mode!="EDIT"
    bm=bmesh.new() if own else bmesh.from_edit_mesh(obj.data)
    try:
        if own:
            bm.from_mesh(obj.data)
        if not 12<=len(bm.verts)<=160 or not bm.faces or any(not isfinite(c) for v in bm.verts for c in v.co):
            return _no("需要一件簡單的淺盒網格（12–160 點）。")
        if (not _connected(bm) or any(not v.link_faces for v in bm.verts)
                or any(not e.link_faces or len(e.link_faces)>2 for e in bm.edges)):
            return _no("有游離件、浮蓋、重疊接邊或破壞外殼的網格。",
                       suggestion="只編輯同一件淺盒；封面要使用原上緣的點，不要另建一片放上去。")
        frame=_frame(bm)
        lo,hi=frame[:3],frame[3:]
        w,h,t=(b-a for a,b in zip(lo,hi))
        if not (1.6<=min(w,h)<=3.1 and max(w,h)<=4.5 and max(w,h)/min(w,h)<=2 and .18<=t<=.55):
            return _no("基礎應為淺矩形盒，而不是一條線或實心方塊。",
                       f"局部外框 {w:.2f} × {h:.2f}，高 {t:.2f}。",
                       "範例：寬 3、深 2、高 0.30；在編輯模式製作，不靠物件模式縮放。")
        if not first and any(abs(a-b)>EPS for a,b in zip(frame,state.grid_frame)):
            return _no("封面後外框尺寸或位置變了；保留第一步的淺盒外形。")
        top={f for f in bm.faces if all(abs(v.co.z-hi[2])<=EPS for v in f.verts)}
        body=[f for f in bm.faces if f not in top]
        if any(not (all(abs(v.co.z-lo[2])<=EPS for v in f.verts)
                    or any(all(abs(v.co[i]-limit)<=EPS for v in f.verts)
                           for i in (0,1) for limit in (lo[i],hi[i]))) for f in body):
            return _no("底面或外壁不再沿原淺盒外框；這題只封頂，不移動側面。")
        boundary=[e for e in bm.edges if e.is_boundary]
        if first:
            if top or any(any(abs(v.co.z-hi[2])>EPS for v in e.verts) for e in boundary):
                return _no("上方應是唯一開口；先不要封頂，底面也不要挖開。")
            failure=_rim(boundary,lo,hi)
            return failure or ValidationResult(True,"找到 8 點開放上緣，外壁和底面已連在一起。",subject=obj,payload=frame)
        if not top or boundary:
            return _no("上蓋沒有接滿，或邊界仍有孔。",
                       f"上蓋面 {len(top)}，仍未接合的邊 {len(boundary)}。",
                       "使用原本的上緣點做 Grid Fill；如果另做了蓋子，刪掉浮蓋並在上緣原邊填補。")
        rim=[e for e in bm.edges if sum(f in top for f in e.link_faces)==1]
        failure=_rim(rim,lo,hi)
        if failure:
            return failure
        if any(len(f.verts)!=4 for f in top):
            return _no("上蓋仍包含 n-gon 或三角面，不是四邊面網格。",
                       suggestion="F 可以做單一 n-gon，平面模型中有時適用；這題要 Grid Fill 或手動四邊面。")
        if any(not _quad_shape(f) for f in top):
            return _no("有一塊上蓋太窄、錯接、凹折或接近退化。",
                       suggestion="8 邊矩形先用 Span 2；調 Offset 讓格線對齊四角，不要從太靠近角落的點扇開。")
        if any(not e.is_contiguous for e in bm.edges) or bm.calc_volume(signed=True)<=0:
            return _no("盒子雖已封閉，但面朝向互相衝突或朝內。",
                       suggestion="編輯模式 A 全選 → Shift + N（重算外側）。")
        polys=[tuple((v.co.x,v.co.y) for v in f.verts) for f in top]
        expected=w*h
        area=sum(abs(_area(poly)) for poly in polys)
        if abs(area-expected)>.055*expected or any(_intersection_area(a,b)>expected*.001 for a,b in combinations(polys,2)):
            return _no("上蓋沒有完整覆蓋外框，或四邊面互相重疊。",
                       f"上蓋面積約 {area:.2f}，外框 {expected:.2f}。")
        if abs(bm.calc_volume(signed=True)-expected*t)>.10*expected*t:
            return _no("淺盒內部仍有錯接或外壁未保留。請只在原上緣補面。")
        return ValidationResult(True,f"上蓋 {len(top)} 片連續四邊面，共用 8 條原上緣；淺盒完整封閉。")
    finally:
        if own:
            bm.free()
