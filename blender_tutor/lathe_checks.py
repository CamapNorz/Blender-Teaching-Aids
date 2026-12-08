"""Read the learner's radial edge path and measure a live Screw result."""

from math import atan2, cos, hypot, isfinite, pi, sin, tau

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .mesh_health import _face_components
from .validators import ValidationResult

LATHE_KEYS={"lathe_profile","lathe_shell"}
AXIS_EPS=.012


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


def _profile(mesh):
    n=len(mesh.vertices)
    if mesh.polygons:
        return _no("基礎網格只需一條側面輪廓線，不先做面。",f"找到 {len(mesh.polygons)} 個基礎面。",
                   "用單一頂點開始擠出，不要新增整顆圓柱或填成一片面。"),None
    if not 5<=n<=12 or len(mesh.edges)!=n-1:
        return _no("需要 5 到 12 個串成單一路徑的頂點。",f"目前 {n} 點、{len(mesh.edges)} 條邊。",
                   "從一個軸心點開始逐段 E 擠出到瓶口，別把兩端封回去。"),None
    positions=[v.co for v in mesh.vertices]
    if not all(isfinite(a) for p in positions for a in p):
        return _no("輪廓含有無法讀取的座標。"),None
    neighbours=[[] for _ in positions]
    for edge in mesh.edges:
        a,b=edge.vertices
        neighbours[a].append(b)
        neighbours[b].append(a)
    ends=[i for i,nb in enumerate(neighbours) if len(nb)==1]
    if len(ends)!=2 or any(len(nb) not in (1,2) for nb in neighbours):
        return _no("輪廓有分岔或封成一圈。","","只留一條由瓶底到瓶口的不閉合路徑。"),None
    i=min(ends,key=lambda i:abs(positions[i].x))
    ordered=[]
    seen=set()
    while i is not None and i not in seen:
        seen.add(i)
        ordered.append(positions[i])
        i=next((j for j in neighbours[i] if j not in seen),None)
    if len(ordered)!=n:
        return _no("有點或線是沒有接上的其他部件。","","輪廓需從底部一路共用端點到開口。"),None
    sign=1 if ordered[1].x>=0 else -1
    if (any(abs(v.y)>AXIS_EPS for v in ordered) or abs(ordered[0].x)>AXIS_EPS or
            any(sign*v.x<.10 for v in ordered[1:])):
        return _no("輪廓第一點要落在 Z 軸，其餘在 X–Z 平面同一側。",
                   f"靠軸端 X {ordered[0].x:+.2f}、Y {ordered[0].y:+.2f}。",
                   "正視看只畫半邊，不畫另一側；頂視確認全部局部 Y 0，瓶底中心點局部 X 0。"),None
    rz=tuple((abs(v.x),v.z) for v in ordered)
    r_max=max(r for r,_ in rz)
    z0=rz[0][1]
    h=rz[-1][1]-z0
    report=f"局部高度 {h:.2f}，最寬半徑 {r_max:.2f}，口半徑 {rz[-1][0]:.2f}。"
    if (abs(rz[1][1]-z0)>.022 or r_max<.25 or not .65<=h/r_max<=4.8 or
            any(b[1]-a[1]<.055 for a,b in zip(rz[1:],rz[2:]))):
        return _no("先向外做一片平底，再讓其餘輪廓一路向上。",report,
                   "前兩點同高；從第二點往上有瓶腹、瓶頸和瓶口。每段留有效高度，不折回向下。"),None
    if max(r for r,_ in rz[2:-1])-rz[-1][0]<.13*r_max:
        return _no("側面還看不出瓶腹和縮小的瓶口。",report,
                   "讓中間有一點往外、口部收窄。尺寸不必和範例相同。"),None
    return None,(rz,report,max(h,r_max))


def _mod(obj):
    screws=[m for m in obj.modifiers if m.type=="SCREW" and m.show_viewport]
    if len(screws)!=1:
        return _no("需保留一個啟用的 Screw／螺旋修改器。","","扳手 → Add Modifier → Generate（生成）→ Screw（螺旋）。不要套用；基礎還是一條線。")
    m=screws[0]
    if m.axis!="Z" or m.object is not None:
        return _no("旋轉軸需用本體原點的局部 Z。",f"軸：{m.axis}。{'已指定軸物件。' if m.object else '未指定軸物件。'}",
                   "把 Axis 設 Z，軸的 Object 欄留空。不是繞 3D 游標或世界 Z；正視先看基礎線與本體原點。")
    if abs(abs(m.angle)-tau)>.007 or abs(m.screw_offset)>.003 or m.iterations!=1 or m.use_object_screw_offset:
        return _no("要轉滿一圈且沒有螺旋升距。",
                   f"角度 {m.angle*180/pi:+.1f}°、Screw {m.screw_offset:+.3f}、迭代 {m.iterations}。",
                   "Angle 360°、Screw（升距）0、Iterations 1；不要讓輪廓沿 Z 邊轉邊上移。")
    return None


def _one_shell(bm,rz,extent):
    tol=max(.013,.006*extent)
    rings=[set() for _ in rz]
    for v in bm.verts:
        r=hypot(v.co.x,v.co.y)
        z=v.co.z
        matches=[i for i,(rad,height) in enumerate(rz) if abs(r-rad)<=tol and abs(z-height)<=tol]
        if len(matches)!=1:
            return _no("旋轉後頂點的半徑／高度不像原輪廓。",
                       f"一個頂點半徑 {r:.2f}、局部 Z {z:+.2f}。",
                       "先確認軸和原點，再停用會偏移結果的其他修改器；這課不先加厚。")
        rings[matches[0]].add(v)
    if len(rings[0])!=1:
        return _no("軸心沒有焊成一個頂點。",f"瓶底軸心目前找到 {len(rings[0])} 個點，預期 1 個。",
                   "在 Screw 勾 Merge Vertices／Merge；若軸心偏離 Z 軸，回原輪廓把第一點放回 X 0、Y 0。")
    num=len(rings[-1])
    if not 16<=num<=256 or any(len(g)!=num for g in rings[1:]):
        return _no("旋轉截面分段太少或各環沒有完整接一圈。",f"瓶口 {num} 段；各環應有相同分段。",
                   "提高 Steps（步數）到 24 或 32，再從頂視確認完整一圈。")
    for ring in rings[1:]:
        angles=sorted(atan2(v.co.y,v.co.x) for v in ring)
        gaps=[b-a for a,b in zip(angles,angles[1:])]+[tau+angles[0]-angles[-1]]
        target=tau/num
        if any(not .68*target<d<1.32*target for d in gaps):
            return _no("有角度缺段、重疊，或截面不圓。","","確認完整 360° 且只有一圈；不要用額外變形修改器扭曲各環。")
    boundary=tuple(e for e in bm.edges if e.is_boundary)
    rim={v for e in boundary for v in e.verts}
    if (len(boundary)!=num or rim!=rings[-1] or
            any(sum(e.is_boundary for e in v.link_edges)!=2 for v in rim)
            or len(next(iter(rings[0])).link_edges)!=num
            or any(not v.link_faces for v in bm.verts)
            or any(not e.is_boundary and (not e.is_manifold or not e.is_contiguous) for e in bm.edges)
            or any(f.calc_area()<1e-8 for f in bm.faces) or _face_components(bm)!=1):
        return _no("旋轉後還有破邊、退化面、未接縫或多個開口。",
                   f"目前 {len(boundary)} 條開放邊；這題只留 {num} 條瓶口邊。",
                   "先查軸心合併與首尾接縫，底面不能漏，開口只在瓶口。")
    tree=BVHTree.FromBMesh(bm)
    rz0=rz[0][1]
    r_outer=max(r for r,_ in rz)
    foot=tree.ray_cast((rz[1][0]*.40,0,rz0-extent),(0,0,1),extent*2)
    if foot[0] is None or abs(foot[0].z-rz0)>tol:
        return _no("從底視沒有找到連續平底。","","第一段要由軸心水平到外輪廓，並合併軸心。")
    if foot[1].z>-.6:
        return _no("底面方向朝內，先修正幾何法線。","","從外部看 Face Orientation。試 Screw 修改器內 Normals → Flip（翻轉）再重新檢查。")
    for a,b in zip(rz[1:],rz[2:]):
        for t in (.31,.67):
            radius=a[0]+t*(b[0]-a[0])
            height=a[1]+t*(b[1]-a[1])
            for angle in (.17,1.07,1.91,2.83,3.71,4.42,5.58):
                outward=Vector((cos(angle),sin(angle),0))
                start=outward*(r_outer+extent)
                start.z=height
                hit,normal,_,_=tree.ray_cast(start,-outward,r_outer+extent)
                if hit is None or abs(hypot(hit.x,hit.y)-radius)>.019*extent+radius*.024:
                    return _no("有表面沒有沿輪廓半徑形成一圈。",
                               f"局部 Z {height:+.2f} 的預期半徑約 {radius:.2f}。",
                               "從頂視與斜視比較，先確認軸、無升距和環形分段。")
                if normal.dot(outward)<=0:
                    return _no("外壁的幾何面朝內。","","從外查看 Face Orientation，必要時按修改器 Normals → Flip。")
    return ValidationResult(True,"旋轉外殼與原輪廓吻合；平底合軸，只留一圈瓶口。",
                            f"{num} 段，每層半徑已取樣；瓶底軸心 1 點。")


def check_lathe(context,state,key):
    obj=context.active_object
    if obj is None or obj.type!="MESH" or context.mode!="OBJECT":
        return _no("請回物件模式選輪廓或花瓶本體。")
    if key=="lathe_shell" and obj!=state.target:
        return _no("請選第一步指定的同一個輪廓。")
    error,data=_profile(obj.data)
    if error is not None:
        return error
    rz,note,extent=data
    if key=="lathe_profile":
        return ValidationResult(True,"側面輪廓從軸心到瓶口，保留可編輯的線。",note,subject=obj)
    error=_mod(obj)
    if error is not None:
        return error
    evaluation=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluation.to_mesh()
    bm=None
    try:
        if mesh is None or not mesh.polygons or len(mesh.vertices)>4000 or len(mesh.polygons)>4000:
            return _no("視窗結果沒有面或分段太密。","","練習用 Steps 24 或 32 即可。")
        bm=bmesh.new(use_operators=False)
        bm.from_mesh(mesh)
        return _one_shell(bm,rz,extent)
    finally:
        if bm is not None:
            bm.free()
        if mesh is not None:
            evaluation.to_mesh_clear()
