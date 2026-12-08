"""One flat hinge-panel exercise, not a general-purpose quad requirement."""

from math import isfinite

import bmesh
from mathutils.bvhtree import BVHTree

from .mesh_health import _face_components
from .validators import ValidationResult

TOPOLOGY_KEYS={"flow_outline","flow_hinge"}
EPS=.045
PLANAR_EPS=.025
FACE_LIMIT=2400
X_LIMIT=3
Y_LIMIT=2


def _near(a,b):
    return abs(a-b)<=EPS


def _bad(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _outline(bm):
    if not bm.faces:
        return _bad("先建立一片有面的平面。","","新增 Plane（平面），再在編輯模式改尺寸，不要直接檢查線框。")
    if len(bm.faces)>FACE_LIMIT or len(bm.verts)>FACE_LIMIT*3 or len(bm.edges)>FACE_LIMIT*5:
        return _bad("這堂先用簡單的平面網格。",f"目前 {len(bm.faces):,} 面。","用低面數練習；不需要細分修改器。")
    if not all(isfinite(a) for v in bm.verts for a in v.co):
        return _bad("頂點資料不正常。","","先排除異常頂點座標。")
    xy=tuple(zip(*(v.co for v in bm.verts)))
    lo=tuple(min(col) for col in xy)
    hi=tuple(max(col) for col in xy)
    actual=(f"局部 X {lo[0]:+.2f} 到 {hi[0]:+.2f}、Y {lo[1]:+.2f} 到 {hi[1]:+.2f}；"
            f"Z {lo[2]:+.2f} 到 {hi[2]:+.2f}。")
    if max(abs(lo[2]),abs(hi[2]))>PLANAR_EPS:
        return _bad("這一步先保留平面，不做彎折。",actual,
                    "在編輯模式把平面留在局部 Z 0。這課準備拓樸，不檢查已彎曲的模型。")
    if not all(_near(a,b) for a,b in zip((*lo[:2],*hi[:2]),(-X_LIMIT,-Y_LIMIT,X_LIMIT,Y_LIMIT))):
        return _bad("平面外框還沒有對準 6 × 4。",actual,
                    "新 Plane 保留中心，用編輯模式 S X 3、S Y 2。若在物件模式改了 Scale，先套用 Scale 再檢查。")
    border=[edge for edge in bm.edges if edge.is_boundary]
    if (any(not v.link_faces for v in bm.verts)
            or any(not(e.is_boundary or (e.is_manifold and e.is_contiguous)) for e in bm.edges)
            or any(f.calc_area()<1e-7 for f in bm.faces)
            or _face_components(bm)!=1):
        return _bad("需要一片相連的面，不能有游離點、重疊或反向接邊。",
                    f"目前 {len(border)} 條邊界邊。正常開放外框可以保留。",
                    "碎件只貼在一起不會相連。試用頂視與網格健檢找游離元素；有反向接邊時再修正法線。")
    corners=((-X_LIMIT,-Y_LIMIT),(-X_LIMIT,Y_LIMIT),(X_LIMIT,-Y_LIMIT),(X_LIMIT,Y_LIMIT))
    geometric_border=bool(border) and all(
        any(all(_near(v.co[i],sign) for v in e.verts)
            for i,limit in enumerate((X_LIMIT,Y_LIMIT)) for sign in (-limit,limit))
        for e in border)
    edge_map={}
    for e in border:
        a,b=e.verts
        edge_map.setdefault(a,set()).add(b)
        edge_map.setdefault(b,set()).add(a)
    tree=BVHTree.FromBMesh(bm)
    for x,y in corners:
        if not any(_near(v.co.x,x) and _near(v.co.y,y) for v in edge_map):
            geometric_border=False
    if geometric_border and all(len(neighbours)==2 for neighbours in edge_map.values()):
        seen={next(iter(edge_map))}
        pending=list(seen)
        while pending:
            for v in edge_map[pending.pop()]-seen:
                seen.add(v)
                pending.append(v)
        geometric_border=len(seen)==len(edge_map)
    else:
        geometric_border=False
    area=sum(f.calc_area() for f in bm.faces)
    covered=all(tree.ray_cast((x,y,1),(0,0,-1),2)[0] is not None
                for x in (-2.76,-2.22,-1.37,-.61,.47,1.38,2.37,2.79)
                for y in (-1.77,-1.18,-.41,.31,1.12,1.79))
    if not geometric_border or abs(area-24)>.45 or not covered:
        return _bad("外框應完整，內部不能多出孔洞或重疊面。",
                    f"總面積 {area:.2f}；預期約 24。內部與外框另外取樣。",
                    "頂視檢查四角和外邊。有意保留的是外框開口，不是板中央的洞。")
    return None


def _strip(bm):
    spans=[[],[]]
    outside=[]
    for f in bm.faces:
        coords=tuple(v.co for v in f.verts)
        lx,hx=min(p.x for p in coords),max(p.x for p in coords)
        if not (lx < 1-EPS and hx > -1+EPS):
            outside.append(f)
            continue
        band=0 if hx<=EPS else 1
        l,r=((-1,0),(0,1))[band]
        axes=([],[])
        for v in f.verts:
            if _near(v.co.x,l):
                axes[0].append(v)
            elif _near(v.co.x,r):
                axes[1].append(v)
        if len(f.verts)!=4 or tuple(map(len,axes))!=(2,2):
            return _bad("中央折帶有面跨過導線，或不是四邊面。",
                        f"找到一片從 X {lx:+.2f} 跨到 {hx:+.2f} 的面。",
                        "保留 X −1／0／+1 三條線。三角面與 n-gon 可以放在折帶外的平坦區；這題中央不要用它們。")
        a,b=(sorted(verts,key=lambda v:v.co.y) for verts in axes)
        if (not _near(a[0].co.y,b[0].co.y) or not _near(a[1].co.y,b[1].co.y)
                or a[1].co.y-a[0].co.y<.17
                or not all(any(v in e.verts and w in e.verts for e in f.edges) for v,w in
                           ((a[0],a[1]),(b[0],b[1]),(a[0],b[0]),(a[1],b[1])))):
            return _bad("中央折帶有斜掉、交叉、太擠或沒有接上的四邊面。",
                        f"問題面位於 X {lx:+.2f} 到 {hx:+.2f}。",
                        "讓每一排左右端點在相同 Y；不是只數四個點，要檢查邊實際怎麼接。")
        spans[band].append((a,b))
    rows=[]
    for band,quads in enumerate(spans):
        quads.sort(key=lambda ab:ab[0][0].co.y)
        previous=None
        shared=[]
        if (len(quads)<3 or not _near(quads[0][0][0].co.y,-Y_LIMIT)
                or not _near(quads[-1][0][1].co.y,Y_LIMIT)):
            return _bad("中央兩條帶都要從板的一端接到另一端，至少各三排。",
                        f"量到左帶 {len(spans[0])} 排，右帶 {len(spans[1])} 排。",
                        "頂視只看 −1 到 +1 的區域，讓中央折帶沿 Y 從 −2 連到 +2。")
        for a,b in quads:
            if previous is not None and previous!=(a[0],b[0]):
                return _bad("四邊面接成的條帶中間斷了。","","相鄰兩排需要共用同一條邊；點看起來疊在一起不算接上。")
            shared.append(b if band==0 else a)
            previous=(a[1],b[1])
        rows.append(shared)
    if rows[0]!=rows[1]:
        return _bad("左右兩帶沒有共用同一條折線。","","中央 X 0 的每一段邊都要左右共用；留意重疊點或 T 字接法。")
    tri=sum(len(f.verts)==3 for f in outside)
    ngo=sum(len(f.verts)>4 for f in outside)
    quad=len(outside)-tri-ngo
    message=f"中央連續 {len(rows[0])} 排；外區三角 {tri}、四邊 {quad}、n-gon {ngo}。"
    if not any(max(v.co.x for v in f.verts)-min(v.co.x for v in f.verts)>=1.78 for f in outside):
        return _bad("中央折帶已正確，但外側尚未簡化。",message,
                    "在不彎的外區溶解一道多餘分隔（例如 X −2 或 +2）。至少留一張橫跨外側近 2 BU 的面，外框仍要完整。")
    return ValidationResult(True,"中央折帶連續，靜態外區已簡化。",message)


def check_topology(context,state,key):
    active=context.active_object
    if (active is None or active.type!="MESH" or context.mode not in {"OBJECT","EDIT_MESH"}
            or (context.mode=="EDIT_MESH" and len(context.objects_in_mode)!=1)):
        return _bad("請只選一片要練習的板面。","","可在物件模式或單一網格的編輯模式檢查，不含修改器。")
    if key=="flow_hinge" and active!=state.target:
        return _bad("請回到這堂第一步指定的板面。","","如果換了一片板，回第一步重新指定。")
    mesh=active.data
    if context.mode=="OBJECT" and (len(mesh.polygons)>FACE_LIMIT or len(mesh.vertices)>FACE_LIMIT*3
                                  or len(mesh.edges)>FACE_LIMIT*5 or len(mesh.loops)>FACE_LIMIT*12):
        return _bad("這堂先用簡單的板面，不需要細分。")
    own=context.mode=="OBJECT"
    bm=bmesh.new(use_operators=False) if own else bmesh.from_edit_mesh(mesh)
    try:
        if own:
            bm.from_mesh(mesh)
        if len(bm.faces)>FACE_LIMIT or sum(len(f.verts) for f in bm.faces)>FACE_LIMIT*12:
            return _bad("這堂先用簡單的板面，不需要細分。")
        flaw=_outline(bm)
        if flaw:
            return flaw
        if key=="flow_outline":
            return ValidationResult(True,"完整的 6 × 4 開放板面已就位。",subject=active)
        return _strip(bm)
    finally:
        if own:
            bm.free()
