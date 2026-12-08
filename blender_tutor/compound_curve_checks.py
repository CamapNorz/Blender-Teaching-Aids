"""Validate actual material and through-hole in a native editable 2D curve."""
from math import hypot,isfinite

import bmesh
from mathutils.bvhtree import BVHTree
from mathutils.geometry import interpolate_bezier

from .controller_checks import _valid_body
from .validators import ValidationResult

KEY="compound_curve_badge"
_EPS=1e-7


def _no(text,actual="",hint=""):
    return ValidationResult(False,text,actual,hint)


def _loop(s):
    if s.type=="POLY" and 3<=len(s.points)<=64:
        return tuple((p.co.x,p.co.y) for p in s.points)
    if s.type=="BEZIER" and 3<=len(s.bezier_points)<=24:
        pts=tuple(s.bezier_points)
        return tuple((p.x,p.y) for a,b in zip(pts,pts[1:]+pts[:1])
                     for p in interpolate_bezier(a.co,a.handle_right,b.handle_left,b.co,13)[:-1])
    return ()


def _edges(points):
    return tuple(zip(points,points[1:]+points[:1]))


def _area(points):
    return .5*sum(a[0]*b[1]-a[1]*b[0] for a,b in _edges(points))


def _cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _intersects(ab,cd):
    a,b=ab;c,d=cd
    if any(max(a[i],b[i])<min(c[i],d[i])-_EPS or max(c[i],d[i])<min(a[i],b[i])-_EPS for i in (0,1)):
        return False
    def side(a,b,c):
        k=_cross(a,b,c)
        return 0 if abs(k)<_EPS else (1 if k>0 else -1)
    return side(a,b,c)*side(a,b,d)<=0 and side(c,d,a)*side(c,d,b)<=0


def _simple(loop):
    edges=_edges(loop)
    return (all(hypot(a[0]-b[0],a[1]-b[1])>1e-5 for a,b in edges)
            and all(not _intersects(a,b) for i,a in enumerate(edges)
                    for j,b in enumerate(edges[i+2:],i+2) if i!=0 or j!=len(edges)-1))


def _inside(point,poly):
    x,y=point
    return bool(sum((a[1]>y)!=(b[1]>y) and x<a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
                    for a,b in _edges(poly))%2)


def _distance(p,edges):
    def segment(a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
        return hypot(a[0]+t*dx-p[0],a[1]+t*dy-p[1])
    return min(segment(a,b) for a,b in edges)


def _bounds(loop):
    return tuple(min(p[i] for p in loop) for i in (0,1)),tuple(max(p[i] for p in loop) for i in (0,1))


def _probe_grid(bounds,n):
    lo,hi=bounds
    return tuple((lo[0]+(i+.5)/n*(hi[0]-lo[0]),lo[1]+(j+.5)/n*(hi[1]-lo[1]))
                 for i in range(n) for j in range(n))


def _check_surface(mesh,outer,inner,expected):
    if not mesh or not 10<=len(mesh.vertices)<=24000 or not 10<=len(mesh.polygons)<=27000 or len(mesh.edges)>71000:
        return _no("沒有可驗收的立體填色網格，或結果過密。")
    loop_edges=_edges(outer)+_edges(inner)
    # Keep probe centers well away from borders so small design/offset differences
    # do not accidentally mark a near-border point as failed.
    holes=[p for p in _probe_grid(_bounds(inner),7) if _inside(p,inner) and _distance(p,loop_edges)>.105]
    solids=[p for p in _probe_grid(_bounds(outer),9)
            if _inside(p,outer) and not _inside(p,inner) and _distance(p,loop_edges)>.105]
    if len(holes)<4 or len(solids)<8:
        return _no("孔口或周圍留肉太窄，這個徽章無法穩定驗收。",
                   hint="稍微放大孔或外輪廓，保留清楚的邊距再測。")
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if any(not isfinite(c) for v in bm.verts for c in v.co):
            return _no("輸出含無效座標。")
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-5)  # temporary only
        bm.normal_update()
        lo=min(v.co.z for v in bm.verts); hi=max(v.co.z for v in bm.verts)
        thickness=hi-lo
        if not .10<=thickness<=.78:
            return _no("厚度不足或太厚。Offset 不是厚度。",
                       f"實際 Z 厚度 {thickness:.2f}。","用 Geometry → Extrude；0.12 像從 XY 平面往兩側各出 0.12。")
        tree=BVHTree.FromBMesh(bm)
        def ray(p,side):
            return tree.ray_cast((*p,(hi+1) if side>0 else (lo-1)),(0,0,-side),thickness+2)
        if any(ray(p,side)[0] is not None for p in holes for side in (-1,1)):
            return _no("內輪廓裡有面擋住；孔沒有真正穿透前後。",
                       hint="確認內圈與外圈是同一 2D Curve 物件裡兩條閉合曲線，禁止把孔另封面。")
        for side,z in ((1,hi),(-1,lo)):
            for p in solids:
                hit,n,_,_=ray(p,side)
                if hit is None or abs(hit.z-z)>.014 or n.z*side<.94:
                    return _no("外圈的材質區沒有完整的前後蓋面。",hint="Fill Mode 用 Both，檢查輪廓有沒有切過自己。")
        euler=len(bm.verts)-len(bm.edges)+len(bm.faces)
        if not _valid_body(bm) or euler!=0:
            return _no("結果不是一個有單一貫穿孔的封閉立體。檢查重面、分離面和漏掉的側壁。")
        area=bm.calc_volume(signed=True)/thickness
        if abs(area-expected)>max(.28,expected*.20):
            return _no("實際填色面積和內外輪廓差太多。",f"厚度 {thickness:.2f}；截面積約 {area:.2f}。",
                       "把 Offset 調回接近 0，確定只有兩條輪廓，且內圈沒越過外圈。")
        return ValidationResult(True,f"徽章有完整前後蓋面和真正通孔；實測厚度 {thickness:.2f}、截面積約 {area:.2f}。原曲線可編輯。")
    finally:
        bm.free()


def check_compound_curve(context):
    obj=context.active_object
    if (context.mode!="OBJECT" or not obj or obj.type!="CURVE" or obj.data.dimensions!="2D"):
        return _no("選 2D Curve 原件再檢查；先 Tab 回物件模式，不要轉成 Mesh。")
    d=obj.data
    if len(d.splines)!=2:
        return _no("同一曲線物件內要有兩條輪廓：一條外框、一條內孔。")
    if any(not s.use_cyclic_u for s in d.splines):
        return _no("至少一條輪廓是開放的。","",
                   "在編輯模式滑鼠移到該輪廓按 L 選一圈，再用 Toggle Cyclic（切換循環）閉合。")
    p,q=(_loop(s) for s in d.splines)
    if not p or not q or any(not isfinite(v) for u in (*p,*q) for v in u):
        return _no("請用閉合的 Bézier 或 Poly 曲線，各保留合理控制點數。")
    if any(not _simple(poly) or abs(_area(poly))<.08 for poly in (p,q)):
        return _no("輪廓有自交、重疊短邊或近零面積，不能當成不重疊的填色路徑。")
    outer,inner=sorted((p,q),key=lambda v:abs(_area(v)),reverse=True)
    ao,ai=_area(outer),_area(inner)
    if any(_intersects(a,b) for a in _edges(outer) for b in _edges(inner)) or not all(_inside(v,outer) for v in inner):
        return _no("內輪廓和外框碰撞、重疊或並未完整包在裡面。",
                   hint="從局部頂視縮小或移回內輪廓，兩條線保持可辨認的間隔。")
    low,high=_bounds(outer)
    xy=(high[0]-low[0],high[1]-low[1])
    if not (all(2.4<=v<=7 for v in xy) and .09<=abs(ai/ao)<=.52):
        return _no("輪廓尺寸或孔比例不符徽章範圍。",f"外框約 {xy[0]:.2f} × {xy[1]:.2f}；孔占輪廓面積 {abs(ai/ao):.0%}。")
    if d.fill_mode!="BOTH":
        return _no("在 2D Shape 把 Fill Mode 設為 Both（兩側），才驗收有前後表面的徽章。")
    if abs(d.offset)>.075 or d.bevel_depth>.005 or any(m.show_viewport for m in obj.modifiers):
        return _no("這題先用原生 2D 填色與 Extrude。Offset 請先設 0，關掉 Bevel 和其他修改器以便比較。")
    ev=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        result=_check_surface(mesh,outer,inner,abs(ao)-abs(ai))
        if ao*ai>0 and result.ok:
            return ValidationResult(True,result.message+" 兩圈同向；交換到其他填色工具前，建議將內圈反向。")
        if ao*ai>0 and "沒有真正穿透" in result.message:
            return _no(result.message,result.actual,
                       "兩圈目前同向。試在 Edit Mode 只選內圈，再用 Switch Direction（切換方向）後重查。")
        return result
    finally:
        ev.to_mesh_clear()
