"""Separate face orientation from real corner shading on a simple knob."""

from math import hypot, isfinite, pi

import bmesh

from .capstone_checks import _closed_connected
from .validators import ValidationResult

SHADING_KEYS={"knob_shape","knob_shading"}
LIMIT=9000


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


def _geometry(mesh):
    if not all(isfinite(a) for v in mesh.vertices for a in v.co):
        return _no("有不能讀取的頂點座標。"),None
    bm=bmesh.new(use_operators=False)
    try:
        bm.from_mesh(mesh)
        if not _closed_connected(bm):
            return _no("旋鈕網格還不是單一封閉、面朝外的實體。",
                       "這是幾何面向，不是平滑著色問題。",
                       "先查缺面或反向面；封閉後可在編輯模式 A 全選 → Shift + N 重算外側。"),None
        lo=tuple(min(v.co[i] for v in bm.verts) for i in range(3))
        hi=tuple(max(v.co[i] for v in bm.verts) for i in range(3))
    finally:
        bm.free()
    width,depth,height=(b-a for a,b in zip(lo,hi))
    actual=f"局部寬 {width:.2f}、深 {depth:.2f}、高 {height:.2f}。"
    radius=(width+depth)*.25
    if (min(width,depth,height)<1e-5 or abs(width-depth)>.14*radius or not .20<=height/(2*radius)<=1.7):
        return _no("請用直立的圓柱旋鈕：俯看近圓，仍有清楚的側壁。",actual,
                   "新增 Cylinder（圓柱），長軸用局部 Z。可在編輯模式 S Z 0.6；不用先加工把手或刻紋。"),None
    z_pad=height*.016
    groups=[[],[]]
    wall=[]
    for f in mesh.polygons:
        zs=tuple(mesh.vertices[i].co.z for i in f.vertices)
        if f.normal.z>.98 and min(zs)>=hi[2]-z_pad:
            groups[0].append(f)
        elif f.normal.z<-.98 and max(zs)<=lo[2]+z_pad:
            groups[1].append(f)
        elif abs(f.normal.z)<.13 and max(zs)-min(zs)>=height*.43:
            wall.append(f)
    if (any(sum(f.area for f in cap)<.60*pi*radius**2 for cap in groups) or len(wall)<12):
        return _no("請保留兩片平端蓋與一圈至少 12 段的主要側壁。",
                   f"{actual} 上／下端蓋 {len(groups[0])}／{len(groups[1])} 片；主要側壁 {len(wall)} 面。",
                   "預設 32 點圓柱可直接使用。端蓋可以分面，但別挖孔；倒角很寬時先縮小。"),None
    # On this controlled primitive, a lateral side's vertices follow the
    # same radius. Avoid accepting an arbitrary faceted box with extra faces.
    cx,cy=((lo[i]+hi[i])*.5 for i in (0,1))
    if any(abs(((mesh.vertices[v].co.x-cx)**2+(mesh.vertices[v].co.y-cy)**2)**.5-radius)>.13*radius
           for f in wall for v in f.vertices):
        return _no("主要側壁還沒有形成近圓輪廓。",actual,
                   "從 Top（頂視）看輪廓；先做一個圓柱，不要先壓扁成橢圓或切凹槽。"),None
    return None,(groups,wall,cx,cy)


def _shading(mesh,caps,wall,cx,cy):
    normals=mesh.corner_normals
    if len(normals)!=len(mesh.loops):
        return _no("目前無法讀取完整的面角法線。","","檢查網格有沒有面；重新選取本體後重試。")
    flat_wall=sum(not f.use_smooth for f in wall)
    if flat_wall:
        return _no("側壁還有平面著色，轉一圈會看到一格一格。",
                   f"{flat_wall}／{len(wall)} 個主要側壁面沒有平滑著色。",
                   "可用 Object → Shade Auto Smooth（約 30°），或在編輯模式選側壁 → Face → Shade Smooth（著色平滑）。")
    signs=(1,-1)
    tilted=tuple(sum(sign*normals[i].vector.z<.995 for f in cap for i in f.loop_indices)
                 for sign,cap in zip(signs,caps))
    if any(tilted):
        return _no("端蓋幾何是平的，但著色法線被拉向側壁。",
                   f"偏離平端方向的面角：上 {tilted[0]}、下 {tilted[1]}。",
                   "用約 30° 的 Shade Auto Smooth，或讓上下端蓋 Shade Flat。也可在編輯模式把端蓋接邊 Mark Sharp，而不要標所有側壁縱向邊。")
    off_radial=0
    for f in wall:
        for idx in f.loop_indices:
            p=mesh.vertices[mesh.loops[idx].vertex_index].co
            dx,dy=p.x-cx,p.y-cy
            n=normals[idx].vector
            if (dx*n.x+dy*n.y)/max(1e-7,hypot(dx,dy))<.82:
                off_radial+=1
    if off_radial:
        return _no("側壁平滑了，但部分著色法線沒有朝向圓柱外側。",
                   f"{off_radial} 個側壁面角偏離向外的圓弧方向。",
                   "若加了自訂法線或法線修改器，先停用測試。這個檢查不同於藍／紅面朝向顯示。")
    shared={}
    for f in wall:
        corners=tuple(f.loop_indices)
        for idx,next_idx in zip(corners,corners[1:]+corners[:1]):
            a,b=mesh.loops[idx],mesh.loops[next_idx]
            shared.setdefault(a.edge_index,[]).append({a.vertex_index:idx,b.vertex_index:next_idx})
    seams=broken=0
    for edge,loops in shared.items():
        if len(loops)!=2:
            continue
        a,b=loops
        seams+=1
        if (mesh.edges[edge].use_edge_sharp
                or any(normals[i].vector.dot(normals[b[v]].vector)<.995 for v,i in a.items())):
            broken+=1
    if seams < 12 or broken:
        return _no("側壁有銳利分裂，或主要側壁沒有連成一圈。",
                   f"{broken}／{seams} 條相鄰側面接邊被標銳利或兩側面角法線不同。",
                   "移除側壁縱向邊的 Mark Sharp（用 Clear Sharp），或把依角度平滑設在約 30°；保留真正需要硬邊的上下環。")
    return ValidationResult(True,"側壁著色連續、兩片端蓋法線保持平坦。",
                            f"{seams} 條側壁接邊；平端面角 {sum(len(f.loop_indices) for cap in caps for f in cap)}。")


def check_shading(context,state,key):
    obj=context.active_object
    if obj is None or obj.type!="MESH" or context.mode!="OBJECT":
        return _no("請在物件模式選取旋鈕本體。","","用 Tab 回物件模式，讓檢查可以讀取視窗計算的網格。")
    if key=="knob_shading" and obj!=state.target:
        return _no("請選第一步指定的同一顆旋鈕。","","若要換模型，回第一步選擇後再檢查。")
    if len(obj.data.polygons)>LIMIT or len(obj.data.vertices)>LIMIT*2:
        return _no("旋鈕面數太多，先用簡單圓柱練習。")
    evaluated=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:
        if (mesh is None or not mesh.polygons or len(mesh.polygons)>LIMIT
                or len(mesh.vertices)>LIMIT*2 or len(mesh.loops)>LIMIT*6):
            return _no("視窗結果沒有可檢查的面，或太密。","","先保留簡單圓柱，不必用高階細分。")
        issue,data=_geometry(mesh)
        if issue is not None:
            return issue
        if key=="knob_shape":
            return ValidationResult(True,"旋鈕封閉且面朝外；接著比較著色。","兩片有效端蓋及一圈主要側壁。",subject=obj)
        return _shading(mesh,*data)
    finally:
        if mesh is not None:
            evaluated.to_mesh_clear()
