"""Read practical volume relationships, never judge a figure's style."""

from math import isfinite

import bmesh

from .mesh_health import _face_components
from .validators import ValidationResult

FIGURE_KEYS={"figure_core","figure_limbs"}
LIMIT=7500


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


def _volume(context,obj):
    if len(obj.data.polygons)>LIMIT or len(obj.data.vertices)>LIMIT*2:
        return None
    evaluated=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    bm=None
    try:
        if (mesh is None or not mesh.polygons or len(mesh.polygons)>LIMIT or
                len(mesh.vertices)>LIMIT*2 or len(mesh.loops)>LIMIT*7):
            return None
        bm=bmesh.new(use_operators=False)
        bm.from_mesh(mesh)
        if (any(not v.link_faces for v in bm.verts) or any(not e.is_manifold for e in bm.edges)
                or _face_components(bm)!=1 or abs(bm.calc_volume(signed=True))<1e-7):
            return None
        coordinates=[evaluated.matrix_world @ v.co for v in bm.verts]
        if not all(isfinite(a) for p in coordinates for a in p):
            return None
        columns=tuple(zip(*coordinates))
        lower=tuple(min(c) for c in columns)
        upper=tuple(max(c) for c in columns)
        dims=tuple(b-a for a,b in zip(lower,upper))
        if min(dims)<1e-4:
            return None
        center=tuple((a+b)*.5 for a,b in zip(lower,upper))
        return lower,upper,dims,center
    finally:
        if bm is not None:
            bm.free()
        if mesh is not None:
            evaluated.to_mesh_clear()


def _core(torso,head):
    lo,hi,dims,c=torso
    hlo,_,size,hc=head
    w,d,h=dims
    report=f"身體寬／深／高 {w:.2f}／{d:.2f}／{h:.2f}；頭寬／高 {size[0]:.2f}／{size[2]:.2f}。"
    if not .92<=h/w<=2.8 or not .7<=w/d<=2.6:
        return _no("活動件還不像直立的身體大形。",report,
                   "這課以世界 Z 站直，X 左右、Y 前後。可用橢球或盒形；最後選身體，不選頭。")
    if not .56<=size[0]/w<=1.51 or not .37<=size[2]/h<=.98 or not .47<=size[1]/d<=1.75:
        return _no("頭和身體的比例需要調整。",report,
                   "先做可辨識的大形，頭高約身體的一半到八成。可自行決定偏方或偏圓；不用照範例的精確尺寸。")
    gap=hlo[2]-hi[2]
    dx,dy=hc[0]-c[0],hc[1]-c[1]
    if abs(dx)>.15*w or abs(dy)>.37*d or not -.17*h<=gap<=.17*h:
        return _no("頭需要位在身體上方中央、接近肩頸。",
                   f"頭偏移 X {dx:+.2f}、Y {dy:+.2f}；頭底與身體頂落差 {gap:+.2f}。",
                   "Front 對齊左右，Right 看頭是否太往前或後；允許輕微疊入，不要插進半個身體。")
    return None


def _limbs(torso,pieces):
    lo,hi,dims,c=torso
    w,d,h=dims
    cx,cy,_=c
    groups={"arm":{},"leg":{}}
    seen=[]
    for name,measured in pieces:
        lower,upper,size,center=measured
        dx,dy,dz=center[0]-cx,center[1]-cy,center[2]-lo[2]
        bw,bd,bh=size
        report=f"{name}：相對身體 X {dx:+.2f}、Y {dy:+.2f}；中點距身體底 {dz:+.2f}。"
        kind="leg" if dz<.06*h else "arm"
        sign=1 if dx>=0 else -1
        within_depth=abs(dy)<=.68*d and .23*d<=bd<=1.45*d
        if kind=="leg":
            contact=upper[2]-lo[2]
            reach=(.13*w<=abs(dx)<=.55*w and .17*w<=bw<=.64*w and .32*h<=bh<=1.41*h
                   and -.12*h<=contact<=.31*h and abs(dx)+bw*.5<=.77*w)
            if not reach or not within_depth:
                return _no("下方有一件不像放在髖下的腿部大形。",report,
                           "左右腿位於身體下方兩側，腿的上端靠近髖。從 Front 看腿間距，再從 Right 看腿是否偏離身體太多。")
        else:
            inner=abs(dx)-bw*.5
            if (not (.38*w<=abs(dx)<=.95*w and .13*w<=bw<=.62*w and .28*h<=bh<=1.03*h)
                    or not (.14*h<=dz<=.82*h and lo[2]+.37*h<=upper[2]<=hi[2]+.18*h)
                    or inner>.64*w or not within_depth):
                return _no("上方有一件不像靠近肩膀的手臂大形。",report,
                           "手臂分在身體左右，頂端靠近肩，不要插到頭或漂浮在外面。從 Right 核對前後位置。")
        if sign in groups[kind]:
            same=groups[kind][sign][0]
            return _no("同一側出現兩個手臂或兩個腿部，另一側缺件。",
                       f"目前「{name}」和「{same}」都在同一側。",
                       "用 Front 確認左右各一臂、一腿；不要只沿 Y 複製。")
        groups[kind][sign]=(name,measured)
        seen.append(kind)
    if any(len(pair)!=2 for pair in groups.values()):
        return _no("需要左右手臂和左右腿各一件。",f"目前辨認到手臂 {seen.count('arm')}，腿 {seen.count('leg')}。")
    for kind,group in groups.items():
        name="手臂" if kind=="arm" else "腿"
        (_,left),(_,right)=group[-1],group[1]
        ll,lh,ld,lc=left
        rl,rh,rd,rc=right
        symmetry=abs((lc[0]+rc[0])*.5-cx)
        yd=abs(lc[1]-rc[1])
        zd=abs(lc[2]-rc[2])
        relative=tuple(abs(a-b)/max(a,b) for a,b in zip(ld,rd))
        report=f"{name}對中心線偏差 {symmetry:.2f}、前後差 {yd:.2f}、中心高低差 {zd:.2f}。"
        if symmetry>.075*w or yd>.20*d or zd>.11*h or max(relative)>.22:
            return _no(f"左右{name}的相對位置或大小差太多。",report,
                       "用 Front 看兩側距中心線、形狀和高度，用 Right 看前後位置。這是站姿基準，先不要做不對稱動作。")
        if kind=="leg":
            if abs(ll[2]-rl[2])>.085*h:
                return _no("雙腳還沒有接近同一水平。",f"左／右最低點 Z {ll[2]:+.2f}／{rl[2]:+.2f}。",
                           "從側視看落地線，調整腿的長度或高度，不必把原點搬到地板。")
            if left[1][0]>right[0][0]+.05*w:
                return _no("兩腿重疊太多，正視讀不出左右。",report,
                           "保留一點分隔空間；可以接近，但不要疊成同一根柱子。")
    return ValidationResult(True,"六件大形可分辨，左右肢體配對與站姿比例通過。",
                            "從 Front 看頭、雙臂及雙腿間的空隙；從 Right 看頭、胸和腿的前後重心。一眼能否讀出站姿，由你目視確認。")


def check_figure(context,state,key):
    body=context.active_object
    selected=tuple(context.selected_objects)
    count=2 if key=="figure_core" else 6
    if (context.mode!="OBJECT" or body is None or body not in selected
            or len(selected)!=count or any(o.type!="MESH" for o in selected)):
        return _no(f"在物件模式只選 {count} 個練習網格，最後選身體。",
                   f"目前選到 {len(selected)} 件。",
                   "第一步只選頭和身體，第二步加選兩臂兩腿。別把相機、燈光或輔助物一起選進去。")
    if key=="figure_core":
        head=next(o for o in selected if o!=body)
    else:
        head=state.practice_target
        if body!=state.target or head not in selected:
            return _no("請選回記錄的身體與頭，再加選四肢。","","若改做另一個角色，回第一步重新指定。物件可改名，不用固定名稱。")
    measures={}
    for o in selected:
        measured=_volume(context,o)
        if measured is None:
            return _no("每個部位先做一件低面數的封閉立體。",
                       f"「{o.name}」沒有一個可量的單一體積。",
                       "從 UV Sphere 或 Cube 拉出大形；不用高階細分。請不要把多個部件 Join 成一件或用只有一個面的平面。")
        measures[o]=measured
    failure=_core(measures[body],measures[head])
    if failure:
        return failure
    if key=="figure_core":
        return ValidationResult(True,"頭與身體的比例和相對位置合理；接著排四肢。",subject=body,payload=(head,))
    return _limbs(measures[body],tuple((o.name,measures[o]) for o in selected if o not in (body,head)))
