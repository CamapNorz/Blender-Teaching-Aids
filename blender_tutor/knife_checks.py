"""Read the connected top seam of a shallow panel, not the tool history."""

from math import isfinite

import bmesh

from .mesh_health import _face_components
from .validators import ValidationResult

KNIFE_KEYS={"knife_panel","knife_seam"}


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


def _note(bounds):
    lo,hi=bounds[:3],bounds[3:]
    return "局部外框："+" × ".join(f"{b-a:.2f}" for a,b in zip(lo,hi))+" BU。"


def _box(bm):
    if not bm.faces or len(bm.verts)>90 or len(bm.edges)>160 or len(bm.faces)>24:
        return _no("請先用低面數的薄盒；不必新增細分或外框。"),None
    if not all(isfinite(a) for v in bm.verts for a in v.co):
        return _no("板件網格座標不正常。"),None
    if any(not e.link_faces for e in bm.edges) or any(not v.link_faces for v in bm.verts):
        return _no("畫出相同形狀的游離線還不算切面。",
                   "有邊或點沒有連到板件的面。",
                   "端點要吸附在上面原有邊；確認切線成為兩片面的共用邊，不是加了獨立線。"),None
    if (any(not e.is_manifold or not e.is_contiguous for e in bm.edges)
            or any(f.calc_area()<1e-9 for f in bm.faces) or _face_components(bm)!=1):
        return _no("板件不是單一封閉且方向一致的網格。",
                   "找到破邊、非流形邊、反向接邊或分離面。",
                   "先復原孔洞、重疊或多餘的切線。這課只在原本的薄盒上切頂面。"),None
    axis=tuple(zip(*(v.co for v in bm.verts)))
    lo=tuple(min(c) for c in axis)
    hi=tuple(max(c) for c in axis)
    w,d,h=(b-a for a,b in zip(lo,hi))
    bounds=(*lo,*hi)
    if min(w,d)<.5 or not .65<=w/d<=2.2 or not .028<=h/min(w,d)<=.19:
        return _no("請用有厚度、近矩形的薄盒。",_note(bounds),
                   "用 Cube，在編輯模式 S X 2、S Y 1.5、S Z 0.15，做約 4 × 3 × 0.30。"),None
    tol=min(w,d)*.011
    groups={}
    for f in bm.faces:
        matches=[(i,sign) for i in range(3) for sign,b in ((-1,lo[i]),(1,hi[i]))
                 if all(abs(v.co[i]-b)<=tol for v in f.verts)]
        if len(matches)!=1:
            return _no("板件出現不在原外表面的面或退化面。",_note(bounds),
                       "這是切頂面導線，不是擠出、挖洞或斜切整個板件。"),None
        groups.setdefault(matches[0],[]).append(f)
    if len(groups)!=6:
        return _no("薄盒的上、下和四側要保留。",_note(bounds)),None
    return None,(bounds,groups)


def _tight_corner_face(f,bounds,side):
    lo,hi=bounds[:3],bounds[3:]
    axis,sign=side
    axes=[i for i in range(3) if i!=axis]
    tol=.012*min(hi[0]-lo[0],hi[1]-lo[1])
    corners={(a,b) for a in (lo[axes[0]],hi[axes[0]]) for b in (lo[axes[1]],hi[axes[1]])}
    return all(any(abs(v.co[axes[0]]-a)<=tol and abs(v.co[axes[1]]-b)<=tol for v in f.verts)
               for a,b in corners)


def _seam(bm,bounds,groups,original,endpoint_tolerance):
    lo,hi=bounds[:3],bounds[3:]
    w,d=hi[0]-lo[0],hi[1]-lo[1]
    if max(abs(a-b) for a,b in zip(bounds,original))>.017*min(w,d):
        return _no("板件外框位置或厚度變了。",_note(bounds),
                   "復原縮放、搬點或擠出，只需要在頂面新增切線。")
    bottom=groups[2,-1]
    if len(bottom)!=1 or len(bottom[0].verts)!=4 or not _tight_corner_face(bottom[0],bounds,(2,-1)):
        return _no("底面也被切到了；這堂只切看得到的頂面。",
                   f"底面有 {len(bottom)} 片；原底應只保留一片四邊面。",
                   "Ctrl + Z 復原。在 Knife 模式看狀態列，確認 Cut Through（切穿）關閉；C 可切換。")
    for axis in (0,1):
        for sign in (-1,1):
            side=groups[axis,sign]
            if len(side)!=1 or not _tight_corner_face(side[0],bounds,(axis,sign)):
                return _no("附近側面被多切了一道或沒有保留原四角。","","保留四片原側面；刀線只在頂面跨過，兩端吸在頂面的邊上。")
            if any(v.co.z<hi[2]-.008*min(w,d) and abs(v.co.z-lo[2])>.008*min(w,d) for v in side[0].verts):
                return _no("側面有額外切點。","","從 Top 做表面切線，不要從斜視切進立面。")
    top=groups[2,1]
    if len(top)!=2:
        return _no("頂面應由同一條折線分成兩片面。",
                   f"量到 {len(top)} 片頂面。",
                   "從左邊界開始、點一次中間轉折、從右邊界出去。Enter 確認，不要再切第二條。")
    shared=tuple(e for e in bm.edges if len(e.link_faces)==2 and all(f in top for f in e.link_faces))
    if len(shared)<2:
        return _no("這是直線或沒有連續成一條頂面折線。","","要有兩段連起來，在板內點一個方向轉折後再接右邊界。")
    graph={}
    for e in shared:
        a,b=e.verts
        graph.setdefault(a,set()).add(b)
        graph.setdefault(b,set()).add(a)
    ends=[v for v,near in graph.items() if len(near)==1]
    if len(ends)!=2 or any(len(near) not in {1,2} for near in graph.values()):
        return _no("頂面的共用線分岔、斷開或形成封閉圈。","","保留一條從左到右的連續折線；不要另切分支。")
    start,end=sorted(ends,key=lambda v:v.co.x)
    order=[]
    visited=set()
    p=start
    while p is not None and p not in visited:
        order.append(p)
        visited.add(p)
        p=next((q for q in graph[p] if q not in visited),None)
    if len(order)!=len(graph) or order[-1]!=end:
        return _no("看到兩個端點，但共用線沒有接成同一條。","","確認轉折處是同一個頂點，不是兩條線看起來貼在一起。")
    uvs=[((v.co.x-lo[0])/w,(v.co.y-lo[1])/d) for v in order]
    head,tail=uvs[0],uvs[-1]
    note=f"左端距下邊 {head[1]:.0%}、右端 {tail[1]:.0%}（頂視）；端點容許差 {endpoint_tolerance:.0%}。"
    if (abs(head[0])>.012 or abs(tail[0]-1)>.012 or abs(head[1]-.50)>endpoint_tolerance
            or abs(tail[1]-.25)>endpoint_tolerance):
        return _no("兩端還沒接到指定的邊界位置。",note,
                   "頂視左端找邊的中點；右端在接近下方四分之一的位置。端點要確實吸在原邊上。")
    if any(b[0]-a[0]<.012 for a,b in zip(uvs,uvs[1:])):
        return _no("折線有向回走或重疊的小段。",note,"每段都從左往右，不要點回已切過的地方。")
    if any(not .08<=y<=.90 for _,y in uvs[1:-1]):
        return _no("轉折太靠近其他外邊。",note,"轉折要在面內，約橫向 45%、從下邊起 73% 高。")
    profile=[v-(head[1]+u*(tail[1]-head[1])) for u,v in uvs]
    k=max(range(len(uvs)),key=profile.__getitem__)
    bx,by=uvs[k]
    if not .24<=bx<=.67 or not .60<=by<=.86 or profile[k]<.14:
        return _no("折線轉折方向或位置還不對。",
                   f"最高轉折位於寬 {bx:.0%}、由下往上 {by:.0%}。",
                   "把折點放在頂視的中央偏上；前半往上，後半回到右邊較低的位置。")
    for u,v in uvs[1:-1]:
        expected=(head[1]+u/bx*(by-head[1]) if u<=bx else by+(u-bx)/(1-bx)*(tail[1]-by))
        if abs(v-expected)>.10:
            return _no("折線有多餘的鋸齒或第二個大轉折。","","這題只畫兩段；中間多點可以，但要沿這兩段平順接合。")
    return ValidationResult(True,"頂面折線已接成共用邊，底面與四側保持完整。",
                            f"{len(shared)} 段共用邊。{note}")


def check_knife(context,state,key):
    o=context.active_object
    if (o is None or o.type!="MESH" or context.mode not in {"OBJECT","EDIT_MESH"}
            or (context.mode=="EDIT_MESH" and len(context.objects_in_mode)!=1)):
        return _no("請只選一個薄板網格，可在編輯模式原地檢查。")
    if key=="knife_seam" and o!=state.target:
        return _no("請選回第一步記錄的原薄板。")
    own=context.mode=="OBJECT"
    if own and (len(o.data.vertices)>90 or len(o.data.polygons)>24 or len(o.data.loops)>400):
        return _no("板件面數太多；這堂先用簡單薄盒。")
    bm=bmesh.new(use_operators=False) if own else bmesh.from_edit_mesh(o.data)
    try:
        if own:
            bm.from_mesh(o.data)
        issue,data=_box(bm)
        if issue is not None:
            return issue
        bounds,groups=data
        if key=="knife_panel":
            if (len(bm.verts)!=8 or len(bm.edges)!=12 or len(bm.faces)!=6
                    or any(len(f.verts)!=4 for f in bm.faces)):
                return _no("第一步先記錄還沒下刀的薄盒。",_note(bounds),
                           "從一顆縮成薄板的 Cube 開始，保留原本的 6 面。")
            return ValidationResult(True,"已記錄未切的薄板；接著只切頂面。",_note(bounds),subject=o,payload=bounds)
        return _seam(bm,bounds,groups,state.knife_frame,state.knife_end_tolerance/100)
    finally:
        if own:
            bm.free()
