"""Read the actual edit cage of a small proportional bulge exercise."""

from bisect import bisect_right
from math import isfinite, sqrt

import bmesh

from .validators import ValidationResult

FALLOFF_KEYS={"falloff_grid","falloff_bulge"}
_FRACTIONS=(.28,.52,.76)
_D=sqrt(.5)
_DIRECTIONS=((1,0,"+X"),(-1,0,"−X"),(0,1,"+Y"),(0,-1,"−Y"),
             (_D,_D,"+X/+Y"),(-_D,_D,"−X/+Y"),(_D,-_D,"+X/−Y"),(-_D,-_D,"−X/−Y"))


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


def _measure(bm):
    if not 64<=len(bm.verts)<=729 or len(bm.faces)>676:
        return _no("請用規則的低面數板，X、Y 至少各 7 段。",
                   f"目前 {len(bm.verts)} 點、{len(bm.faces)} 面。",
                   "Plane → 編輯模式 A 全選 → Subdivide，F9 後把 Number of Cuts 設 7。"),None
    if not all(isfinite(a) for v in bm.verts for a in v.co):
        return _no("板面有無法讀取的座標。"),None
    cells={(round(v.co.x,4),round(v.co.y,4)):v for v in bm.verts}
    xs=sorted({x for x,_ in cells})
    ys=sorted({y for _,y in cells})
    w,d=xs[-1]-xs[0],ys[-1]-ys[0]
    actual=f"板面寬 {w:.2f}、深 {d:.2f}；X／Y {len(xs)-1}／{len(ys)-1} 段。"
    if min(w,d)<.5 or max(w,d)>30 or not .65<=w/d<=1.54:
        return _no("這堂使用接近正方形的練習板。",actual,
                   "例如編輯模式把預設平面放大成 4 × 4。不用在物件模式縮放。"),None
    if (not all(8<=len(axis)<=27 for axis in (xs,ys))
            or len(cells)!=len(bm.verts) or len(cells)!=len(xs)*len(ys)):
        return _no("板面格線不完整，或頂點在 X／Y 被拉歪。",actual,
                   "本題只沿 Z 調高。先還原側向位移，保留完整規則格線。"),None
    for coords,length in ((xs,w),(ys,d)):
        intervals=[b-a for a,b in zip(coords,coords[1:])]
        if min(intervals)<.017*length or max(intervals)>.23*length:
            return _no("格線疏密差太多，難以讀出連續形狀。",actual,
                       "細分整片平面，不要只在中間加線或留下很大的一格。"),None
    expected={frozenset((cells[x,y],cells[x1,y],cells[x1,y1],cells[x,y1]))
              for x,x1 in zip(xs,xs[1:]) for y,y1 in zip(ys,ys[1:])}
    for face in bm.faces:
        verts=frozenset(face.verts)
        if (len(verts)!=4 or verts not in expected or
                any(abs(e.verts[0].co.x-e.verts[1].co.x)>.0001 and
                    abs(e.verts[0].co.y-e.verts[1].co.y)>.0001 for e in face.edges)):
            return _no("板面有重疊、非預期面或破洞。",actual,"保留一整張相接的四邊面，不用挖孔。"),None
        expected.remove(verts)
    if expected or any(not e.link_faces for e in bm.edges):
        return _no("有缺面或游離邊，外框需維持完整。",actual,
                   "讓每格都保留面，先補好缺處再拉起。"),None
    return None,(cells,xs,ys,w,d,actual)


def _height(x,y,cells,xs,ys):
    i=max(0,min(len(xs)-2,bisect_right(xs,x)-1))
    j=max(0,min(len(ys)-2,bisect_right(ys,y)-1))
    a,b=xs[i:i+2]
    c,d=ys[j:j+2]
    u,v=(x-a)/(b-a),(y-c)/(d-c)
    # Interpolate only the four corners of the measured grid cell; this is
    # a course-friendly profile sample, not a rendered limit-surface guarantee.
    return (cells[a,c].co.z*(1-u)*(1-v)+cells[b,c].co.z*u*(1-v)
            +cells[a,d].co.z*(1-u)*v+cells[b,d].co.z*u*v)


def _bulge(values,footprint):
    cells,xs,ys,w,d,actual=values
    unit=min(w,d)
    frame=(xs[0],xs[-1],ys[0],ys[-1])
    extent_error=max(abs(a-b) for a,b in zip(frame,footprint))
    boundary=[v.co.z for (x,y),v in cells.items()
              if x==xs[0] or x==xs[-1] or y==ys[0] or y==ys[-1]]
    boundary_error=max(abs(z) for z in boundary)
    if max(extent_error,boundary_error)>.012*unit:
        return _no("外框移動了；這題只抬中間，周圍應留在原位。",
                   f"外框 X／Y 最大位移 {extent_error:.2f} BU、邊界最大高低移動 {boundary_error:.2f} BU。",
                   "復原後縮小影響圓。不要全選；用 G → Z 拉單一中央點，讓整個外圈不在影響範圍內。")
    cx,cy=((lo+hi)*.5 for lo,hi in ((xs[0],xs[-1]),(ys[0],ys[-1])))
    peak=max(v.co.z for v in cells.values())
    center=_height(cx,cy,cells,xs,ys)
    trough=min(v.co.z for v in cells.values())
    details=f"中心高 {center:.2f} BU，最高 {peak:.2f} BU；邊界最大偏移 {boundary_error:.2f} BU。"
    if not .095*unit<=peak<=.40*unit or center<.78*peak or trough<-.028*unit:
        return _no("需要看得出的中央凸起，不是平板、偏一側或下凹。",
                   details,"沿 Z 向上調中央。4 × 4 板先試中心高度約 0.8，並讓最高處靠近幾何中心。")
    for dx,dy,label in _DIRECTIONS:
        samples=[_height(cx+dx*w*.5*f,cy+dy*d*.5*f,cells,xs,ys) for f in _FRACTIONS]
        a,b,c=[z/peak for z in samples]
        measured=f"{label} 三段高度：{'／'.join(f'{z:.2f}' for z in samples)} BU（由內到外）。"
        if a<.31 or b<.073:
            return _no("凸起掉得太快，像只拉一根尖點。",measured,
                       "移動中稍微加大影響半徑；或先確認比例編輯已開。中心之外至少兩層要逐漸升高。")
        if a>1.03 or b>a+.10 or c>b+.10 or b>.78 or c>.55 or a-b>.70 or b-c>.64:
            return _no("中央到邊緣要順勢降低，不要平臺、凹溝或突然折下。",
                       measured,"用 Smooth（平滑）做一次比較。若外圈也抬高，縮小影響圈；有偏高的一側則從頂視找選錯的點。")
    return ValidationResult(True,"外框保持原位，八個方向都有可辨識的柔和高度過渡。",details)


def check_falloff(context,state,key):
    obj=context.active_object
    if (obj is None or obj.type!="MESH" or context.mode not in {"OBJECT","EDIT_MESH"}
            or (context.mode=="EDIT_MESH" and len(context.objects_in_mode)!=1)):
        return _no("只選一片板網格；可在物件模式或這片板的編輯模式檢查。")
    if key=="falloff_bulge" and obj!=state.target:
        return _no("請選回第一步記錄的同一片練習板。")
    own=context.mode=="OBJECT"
    if own and (len(obj.data.vertices)>729 or len(obj.data.polygons)>676 or len(obj.data.loops)>2704):
        return _no("格線太密；這堂先用低面數板練習。")
    bm=bmesh.new(use_operators=False) if own else bmesh.from_edit_mesh(obj.data)
    try:
        if own:
            bm.from_mesh(obj.data)
        issue,values=_measure(bm)
        if issue is not None:
            return issue
        if key=="falloff_grid":
            cells,xs,ys,w,d,actual=values
            if max(abs(v.co.z) for v in cells.values())>.008*min(w,d):
                return _no("請先記錄還沒拉起的平板，局部 Z 約 0。",actual,
                           "這一步只建立格線。如果已經隆起，復原後先按檢查。")
            return ValidationResult(True,"已記錄平板外框，下一步只抬中央。",actual,
                                    subject=obj,payload=(xs[0],xs[-1],ys[0],ys[-1]))
        return _bulge(values,tuple(state.falloff_footprint))
    finally:
        if own:
            bm.free()
