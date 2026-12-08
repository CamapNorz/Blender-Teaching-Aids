"""Verify real thickness of an open rectangular tray and one modifier's flags."""

from math import isfinite

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .capstone_checks import _closed_connected, _surface
from .panel_checks import _bounds
from .transfer_checks import _hits
from .validators import ValidationResult

SOLIDIFY_KEYS={"solidify_reference","solidify_shape","solidify_mismatch","solidify_sync"}
UP=Vector((0,0,1))


def _no(reason,actual="",next_step=""):
    return ValidationResult(False,reason,actual,next_step)


def _reframe(bm, axes):
    for v in bm.verts:
        v.co=tuple(a*b for a,b in zip(v.co,axes))
    bm.normal_update()
    return _bounds(bm)


def _connected(bm):
    faces=set(bm.faces)
    if not faces:
        return False
    frontier=[faces.pop()]
    while frontier:
        for e in frontier.pop().edges:
            linked=set(e.link_faces).intersection(faces)
            frontier.extend(linked)
            faces.difference_update(linked)
    return not faces


def _rim_one_loop(boundary):
    graph={}
    for e in boundary:
        a,b=e.verts
        graph.setdefault(a,set()).add(b)
        graph.setdefault(b,set()).add(a)
    if not graph or any(len(n)!=2 for n in graph.values()):
        return False
    remaining=set(graph)
    todo=[remaining.pop()]
    while todo:
        for v in graph[todo.pop()].intersection(remaining):
            remaining.remove(v)
            todo.append(v)
    return not remaining


def _dimensions(lo,hi):
    return " × ".join(f"{b-a:.2f}" for a,b in zip(lo,hi))


def _base(active,scale):
    if len(active.data.polygons)>4000:
        return _no("這堂先練低面數薄殼。","原始網格超過 4,000 面。","用較簡單的盤形測試，不必先細分。")
    bm=bmesh.new()
    try:
        bm.from_mesh(active.data)
        lo,hi=_reframe(bm,scale)
        w,d,h=(b-a for a,b in zip(lo,hi))
        if min(w,d,h)<1e-6 or not .18*min(w,d)<=h<=.74*min(w,d):
            return _no("請做低邊托盤，不要用平面或太深的盒。",
                       f"目前局部尺寸 {_dimensions(lo,hi)}。","例：寬 2.8、深 2、高 0.9；厚度由下一步的修改器來做。")
        boundary=[e for e in bm.edges if e.is_boundary]
        if (any(not v.link_faces for v in bm.verts)
                or any(not e.is_boundary and (not e.is_manifold or not e.is_contiguous) for e in bm.edges)
                or not _connected(bm)):
            return _no("網格有分離、破裂或面向不一致。","","確認只有一層盤殼；必要時檢查法線與重疊頂點。")
        if (not _rim_one_loop(boundary)
                or any(v.co.z<hi[2]-.13*h for e in boundary for v in e.verts)):
            return _no("只需要一個位於上端的連續開口。",f"找到 {len(boundary)} 條開口邊。",
                       "從頂視只刪最上面那片；底面、側面和盤口邊保留。")
        tree=BVHTree.FromBMesh(bm)
        x,y=((lo[a]+hi[a])*.5 for a in (0,1))  # measured local center
        bottom,n,_,_=tree.ray_cast((x,y,lo[2]-h*.2),UP,1.5*h)
        if bottom is None or n.z>-.60:
            return _no("盤底外側的法線方向不對，或盤底不完整。","由下往上取樣沒有看到朝外的底。",
                       "用 Face Orientation 查看外側，必要時在編輯模式修正／重算法線。")
        for axis,sign in ((0,-1),(0,1),(1,-1),(1,1)):
            outer=hi[axis] if sign>0 else lo[axis]
            start=[x,y,lo[2]+h*.6]
            start[axis]=outer+sign*min(w,d)*.18
            into=Vector(tuple(-sign if i==axis else 0 for i in range(3)))
            hit,n,_,_=tree.ray_cast(start,into,2*max(w,d))
            if hit is None or n.dot(into)>-.55:
                return _no("有側面沒有朝外，或缺了側邊。","需有連續的四側朝外表面。",
                           "看盤的側面和外側；這題暫不用旋轉或移動整片面來遮住缺口。")
        return ValidationResult(True,"開口、連續側面與外向法線確認了。",f"局部尺寸 {_dimensions(lo,hi)}。")
    finally:
        bm.free()


def _measured(context,active,axes):
    with _surface(context,active) as bm:
        if len(bm.faces)>16000 or not _closed_connected(bm):
            return _no("視窗計算的薄殼不是單一封閉實體。","","確認 Fill 開啟、Only Rim 關閉，且不要讓其他修改器切穿盤壁。")
        lo,hi=_reframe(bm,axes)
        w,d,h=(b-a for a,b in zip(lo,hi))
        if min(w,d,h)<=1e-7:
            return _no("視窗的實體退化。","","檢查 Scale 與 Thickness。")
        tree=BVHTree.FromBMesh(bm)
        x,y=(lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5
        eps=min(w,d,h)*.0015
        floors=[]
        for dx,dy in ((0,0),(-.22*w,0),(.22*w,0),(0,-.22*d),(0,.22*d)):
            xx,yy=x+dx,y+dy
            band=_hits(tree,(xx,yy,lo[2]-.2*h),UP,1.6*h,eps)
            top,n,_,_=tree.ray_cast((xx,yy,hi[2]+.2*h),-UP,1.6*h)
            if (band is None or top is None or abs(top.z-band[1].z)>.035*h
                    or top.z>lo[2]+.45*h or n.z<.60):
                return _no("頂部未保持開放，或底部不是連續實體。", "五個取樣位置應能從頂部看到盤底。",
                           "Fill 只連接盤口內外層，不要把頂部整面封起來。")
            floors.append(band[1].z-band[0].z)
        sides=[]
        for axis,sign in ((0,-1),(0,1),(1,-1),(1,1)):
            perp=1-axis
            for off in (-.18,.18):
                start=[x,y,lo[2]+h*.63]
                start[perp]+=off*(d if perp==1 else w)
                start[axis]=(hi[axis] if sign>0 else lo[axis])+sign*min(w,d)*.15
                into=Vector(tuple(-sign if i==axis else 0 for i in range(3)))
                band=_hits(tree,start,into,2*max(w,d),eps)
                if band is None:
                    return _no("有盤壁沒有兩層正常的表面。","從外往內的側面取樣不完整。",
                               "檢查原殼、法線和 Solidify 的 Fill；確認沒有套用錯的修改器。")
                sides.append((band[1]-band[0]).length)
        low,high=min(floors+sides),max(floors+sides)
        measured=f"取樣厚度 {low:.3f}–{high:.3f}；盤底最薄 {min(floors):.3f}、側壁最薄 {min(sides):.3f}。"
        if low<.045*h or high>.31*h or high>low*1.55:
            return _no("托盤太薄、太厚或各側厚度差太大。",measured,
                       "先試 Thickness 約 0.12；檢查非等比 Scale、頂點群組和被壓扁的角落。")
        return ValidationResult(True,"視窗中的盤殼有底、四壁及接合的盤沿，同時頂部仍開放。",measured)


def check_solidify(context,state,key):
    active=context.active_object
    if context.mode!="OBJECT" or not active or active.type!="MESH":
        return _no("請回 Object Mode（物件模式）並選托盤網格。")
    if key!="solidify_reference" and active!=state.target:
        return _no("請選回第一步指定的薄殼托盤。")
    axes=tuple(axis.length for axis in active.matrix_world.to_3x3().col)
    if not all(isfinite(a) and a>1e-8 for a in axes):
        return _no("物件縮放不正常；請在 N → Item 核對 Scale。")
    base=_base(active,axes)
    if key=="solidify_reference" or not base.ok:
        return base
    choices=[m for m in active.modifiers if m.type=="SOLIDIFY"]
    if len(choices)!=1:
        return _no("請保留一個即時 Solidify 修改器。",f"找到 {len(choices)} 個 Solidify。",
                   "扳手 → 新增修改器 → 生成 → Solidify；不要先 Apply。")
    mod=choices[0]
    flags=f"視窗（螢幕）{'開' if mod.show_viewport else '關'}，渲染（相機）{'開' if mod.show_render else '關'}。"
    if not mod.show_viewport:
        return _no("視窗中的 Solidify 被關掉了。",flags,"打開這個修改器的螢幕圖示；不要只打開相機。")
    if not mod.use_rim or mod.use_rim_only:
        return _no("盤口要讓內外層接合。","Rim 的 Fill 沒開，或 Only Rim 開啟。",
                   "勾 Fill（填補邊框），取消 Only Rim。")
    measured=_measured(context,active,axes)
    if key=="solidify_shape" or not measured.ok:
        return measured
    if key=="solidify_mismatch":
        if mod.show_render:
            return _no("這一步要故意做出視窗與渲染不同。",flags,"只關相機圖示，保留螢幕開啟。")
        return ValidationResult(True,"已做出差異：視窗有厚度，渲染會跳過這一個 Solidify。",flags+" "+measured.actual)
    if not mod.show_render:
        return _no("現在請把渲染的 Solidify 恢復。",flags,"打開同一個修改器的相機圖示，保持螢幕也開。")
    return ValidationResult(True,"此 Solidify 的視窗與渲染開關都開啟；視窗實體有厚度。",flags+" "+measured.actual)
