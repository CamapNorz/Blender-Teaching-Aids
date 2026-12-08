"""Distinguish a snapped guide from a flat editable patch conformed with Shrinkwrap."""

from dataclasses import dataclass
from math import hypot, isfinite

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .capstone_checks import _closed_connected
from .mesh_health import _face_components
from .validators import ValidationResult

SURFACE_FIT_KEYS={"surface_fit_target","surface_fit_anchor","surface_fit_patch"}


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


@dataclass(frozen=True)
class Frame:
    tree: object
    center: tuple
    dims: tuple
    radius: float
    zmax: float

    def vertical(self,x,y):
        w,d,h=self.dims
        return self.tree.ray_cast((x,y,self.zmax+h),(0,0,-1),3*h)[0]


def _frame(context,o):
    if len(o.data.polygons)>15000 or len(o.data.vertices)>28000:
        return None
    evaluation=o.evaluated_get(context.evaluated_depsgraph_get())
    data=evaluation.to_mesh()
    bm=None
    try:
        if (data is None or not data.polygons or len(data.polygons)>15000
                or len(data.vertices)>28000 or len(data.loops)>95000):
            return None
        bm=bmesh.new(use_operators=False)
        bm.from_mesh(data)
        bm.transform(evaluation.matrix_world)
        bm.normal_update()
        if not all(isfinite(a) for v in bm.verts for a in v.co) or not _closed_connected(bm):
            return None
        axis=tuple(zip(*(v.co for v in bm.verts)))
        lo=tuple(min(c) for c in axis)
        hi=tuple(max(c) for c in axis)
        dims=tuple(b-a for a,b in zip(lo,hi))
        c=tuple((a+b)*.5 for a,b in zip(lo,hi))
        w,d,h=dims
        radius=.5*min(w,d)
        if radius<.10 or max(dims)>80 or max(dims)/min(dims)>2.15:
            return None
        frame=Frame(BVHTree.FromBMesh(bm),c,dims,radius,hi[2])
        peak=frame.vertical(*c[:2])
        slopes=[frame.vertical(x,y) for x,y in ((c[0]-.28*w,c[1]),(c[0]+.28*w,c[1]),
                                              (c[0],c[1]-.28*d),(c[0],c[1]+.28*d))]
        if peak is None or any(p is None or not .045*h<=peak.z-p.z<=.40*h for p in slopes):
            return None
        return frame
    finally:
        if bm is not None:
            bm.free()
        if data is not None:
            evaluation.to_mesh_clear()


def _marker(context,o,frame):
    if o is None or o.type!="MESH":
        return _no("請選取做標記的單點網格，不是曲面本體。"),None
    if o.mode=="EDIT":
        if len(context.objects_in_mode)!=1:
            return _no("請只編輯標記那一件網格。"),None
        bm=bmesh.from_edit_mesh(o.data)
        coords=bm.verts
    else:
        coords=o.data.vertices
    if len(coords)!=1:
        return _no("定位用的標記只需要一個頂點。",f"目前 {len(coords)} 點。",
                   "用第二顆 Cube，在編輯模式 A 全選 → M → At Center，不要合併到曲面本體。"),None
    point=o.matrix_world @ next(iter(coords)).co
    x,y,z=point
    if not all(isfinite(a) for a in point):
        return _no("標記座標無法讀取。"),None
    nearest,n,_,distance=frame.tree.find_nearest(point,frame.radius*2)
    relative=hypot(x-frame.center[0],y-frame.center[1])/frame.radius
    if (nearest is None or distance>.018*frame.radius or
            z-frame.center[2]<.265*frame.dims[2] or not .24<=relative<=.63):
        detail=("標記未靠近曲面。" if nearest is None
                else f"到表面 {distance:.3f} BU；離頂部中心 {relative:.0%} 半徑。")
        return _no("標記要貼在頂部略偏一側，不要懸空或落在正中央。",detail,
                   "用頂視、吸附選單的 Face Project（面投影），將這一點移到球面內側、約半個半徑處。右視確認高度也有變。"),None
    return None,point


def _patch_base(o,frame,guide):
    mesh=o.data
    if not 16<=len(mesh.vertices)<=900 or not 9<=len(mesh.polygons)<=850 or len(mesh.loops)>3600:
        return _no("標籤片需要一片可編輯的低面數格線。",
                   f"基礎 {len(mesh.vertices)} 點、{len(mesh.polygons)} 面。",
                   "用一片 Plane，在編輯模式 Subdivide 3 cuts（4 × 4 格），不要先加成高面數網格。"),None
    bm=bmesh.new(use_operators=False)
    try:
        bm.from_mesh(mesh)
        boundary=[e for e in bm.edges if e.is_boundary]
        if (not boundary or any(not e.is_boundary and (not e.is_manifold or not e.is_contiguous) for e in bm.edges)
                or any(not v.link_faces for v in bm.verts) or any(len(f.verts)!=4 or f.calc_area()<1e-8 for f in bm.faces)
                or _face_components(bm)!=1):
            return _no("標籤基礎需要一片連續的四邊面，保留它的外圈。","","不要把標籤結合到球體，也不要留游離點。"),None
        graph={}
        for e in boundary:
            a,b=e.verts
            graph.setdefault(a,set()).add(b)
            graph.setdefault(b,set()).add(a)
        if any(len(items)!=2 for items in graph.values()):
            return _no("標籤外圈有斷點或分岔。"),None
        remaining=set(graph)
        frontier=[remaining.pop()]
        while frontier:
            more=graph[frontier.pop()] & remaining
            remaining.difference_update(more)
            frontier.extend(more)
        if remaining:
            return _no("標籤外圈之外還有孔洞。","","這堂先用完整的矩形格。"),None
        pts=[o.matrix_world @ v.co for v in mesh.vertices]
    finally:
        bm.free()
    if not all(isfinite(a) for p in pts for a in p):
        return _no("標籤座標無法讀取。"),None
    x,y,z=tuple(zip(*pts))
    lo=(min(x),min(y),min(z))
    hi=(max(x),max(y),max(z))
    w,d,h=tuple(b-a for a,b in zip(lo,hi))
    r=frame.radius
    if not .36*r<=w<=1.02*r or not .31*r<=d<=.92*r or h>.032*r:
        return _no("基礎標籤應是一張小而平的格線。",
                   f"基礎寬 {w:.2f}、深 {d:.2f}，基礎 Z 高低差 {h:.2f}。",
                   "用小於球直徑一半的薄片（範例 0.9 × 0.72）。不要套用 Shrinkwrap；在原始網格應仍然平坦。"),None
    cx,cy=((lo[i]+hi[i])*.5 for i in (0,1))
    if hypot(cx-guide.x,cy-guide.y)>.26*r:
        return _no("標籤沒有擺在上一步標記周圍。",
                   f"標籤基礎中心 X {cx:+.2f}／Y {cy:+.2f}，標記 X {guide.x:+.2f}／Y {guide.y:+.2f}。",
                   "從頂視把標籤移到標記上方；物件模式可用 N → Item 的 Location。"),None
    for p in pts:
        on_surface=frame.vertical(p.x,p.y)
        if on_surface is None or on_surface.z<frame.center[2]+.15*frame.dims[2] or p.z-on_surface.z<.040*r:
            return _no("原板要在球面上方，不能塞進球內或跨出頂部。",
                       f"一處原始格點 X {p.x:+.2f}、Y {p.y:+.2f}、Z {p.z:+.2f}。",
                       "先讓原板平坦且整片在曲面上方。若延伸到球邊緣，縮小標籤或把位置移回靠頂。"),None
    return None,(pts,w,d)


def _patch_result(context,o,target,frame,base):
    mods=[m for m in o.modifiers if m.type=="SHRINKWRAP" and m.show_viewport]
    if len(mods)!=1 or mods[0].target!=target:
        return _no("需要一個啟用的 Shrinkwrap，並指向本課記錄的曲面。",
                   f"配對目標應是「{target.name}」。",
                   "板件扳手 → Add Modifier → Deform → Shrinkwrap；Target 用滴管選曲面，不要選標記點。")
    points0,w,d=base
    evaluation=o.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluation.to_mesh()
    try:
        if mesh is None or len(mesh.vertices)!=len(points0) or len(mesh.polygons)!=len(o.data.polygons):
            return _no("視窗結果改變了網格數量，無法追蹤原始格點。","","先停用其他會增減面數的修改器；保留 Shrinkwrap 即可。")
        points=[evaluation.matrix_world @ v.co for v in mesh.vertices]
        columns=tuple(zip(*points))
        dims=tuple(max(c)-min(c) for c in columns)
        r=frame.radius
        if not all(isfinite(a) for p in points for a in p):
            return _no("結果有不能讀取的座標。")
        if dims[0]<.55*w or dims[1]<.55*d or dims[2]<.025*r:
            return _no("結果仍太平，或標籤的覆蓋範圍被擠成一小片。",
                       f"原寬／深 {w:.2f}／{d:.2f}；結果 {dims[0]:.2f}／{dims[1]:.2f}；高低差 {dims[2]:.2f}。",
                       "Project 時勾 Z 和 Negative（向下），取消 Positive；Nearest Surface Point 時讓基礎靠近但仍高於表面。")
        mesh.calc_loop_triangles()
        samples=list(points)
        for tri in mesh.loop_triangles:
            p,q,s=(points[i] for i in tri.vertices)
            samples.extend(((p+q+s)/3,(p+q)*.5,(q+s)*.5,(s+p)*.5))
        clearances=[]
        bad_far=bad_below=bad_side=0
        for p in samples:
            near,n,_,dist=frame.tree.find_nearest(p,r)
            if near is None or dist>.068*r:
                bad_far+=1
                continue
            signed=(p-near).dot(n)
            clearances.append(signed)
            if signed<.0035*r:
                bad_below+=1
            if near.z<frame.center[2]+.175*frame.dims[2]:
                bad_side+=1
        if bad_far or bad_below or bad_side:
            actual=f"共取樣 {len(samples)} 點：太遠 {bad_far}、太貼或穿入 {bad_below}、滑到側面 {bad_side}。"
            return _no("標籤沒有整片沿曲面留出可見的小間隙。",actual,
                       "用 Snap Mode → Above Surface，Offset 先試 0.025。高低不均時從側視查漏投影；若只有面中央穿入，增加一點偏移或分段。")
        return ValidationResult(True,"基礎仍是平板，視窗標籤沿曲面且保留間隙。",
                                f"頂點、面中和邊共 {len(samples)} 點；外側間隙約 {min(clearances):.3f} 到 {max(clearances):.3f} BU。")
    finally:
        if mesh is not None:
            evaluation.to_mesh_clear()


def check_surface_fit(context,state,key):
    active=context.active_object
    target=active if key=="surface_fit_target" else state.target
    if target is None or target.type!="MESH" or context.scene.objects.get(target.name)!=target:
        return _no("找不到第一步記錄的曲面目標。")
    if key!="surface_fit_anchor" and context.mode!="OBJECT":
        return _no("請切回物件模式，選曲面或標籤片本體。")
    if key=="surface_fit_anchor" and context.mode not in {"OBJECT","EDIT_MESH"}:
        return _no("只在物件模式或單點的網格編輯模式檢查。")
    frame=_frame(context,target)
    if frame is None:
        return _no("曲面應是一個封閉、頂部有弧度的練習本體。","","用預設 UV Sphere，在編輯模式放大約 1.5 倍；不必高階細分。")
    if key=="surface_fit_target":
        return ValidationResult(True,"已記錄圓弧目標，接著用單點練表面定位。",subject=target)
    if key=="surface_fit_anchor":
        if active==target:
            return _no("改選單點標記，不選原本的曲面。")
        issue,_=_marker(context,active,frame)
        return issue if issue is not None else ValidationResult(True,"定位點貼住頂部曲面；接著做可編輯的標籤片。",subject=active)
    if active is None or active.type!="MESH" or active==target or active==state.practice_target:
        return _no("選單獨的標籤片網格，不是曲面或定位點。")
    marker=state.practice_target
    if marker is None or context.scene.objects.get(marker.name)!=marker:
        return _no("定位點不在這個場景。","","回第二步指定新定位點；不要在完成前刪掉它。")
    issue,guide=_marker(context,marker,frame)
    if issue is not None:
        return issue
    issue,base=_patch_base(active,frame,guide)
    return issue if issue is not None else _patch_result(context,active,target,frame,base)
