"""Measure a live object-offset radial array, including the shape of each tick."""
from math import atan2, cos, degrees, hypot, sin, tau

import bmesh

from .validators import ValidationResult

KEYS = {"dial_marker", "dial_ring"}
TICKS = 12


def _no(message, actual="", suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _parts(mesh):
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if not bm.faces or any(f.calc_area()<1e-7 for f in bm.faces) or any(not v.link_faces for v in bm.verts) or any(
                not e.link_faces or len(e.link_faces)>2 for e in bm.edges):
            return None
        seen=set()
        result=[]
        for start in bm.verts:
            if start in seen:
                continue
            stack=[start]
            seen.add(start)
            coords=[]
            while stack:
                v=stack.pop()
                coords.append(tuple(v.co))
                for e in v.link_edges:
                    u=e.other_vert(v)
                    if u not in seen:
                        seen.add(u)
                        stack.append(u)
            result.append(coords)
        return result
    finally:
        bm.free()


def _radial(coords):
    n=len(coords)
    cx,cy=(sum(v[i] for v in coords)/n for i in (0,1))
    a=atan2(cy,cx)
    c,s=cos(a),sin(a)
    # Express the marker in the axis-aligned frame of its ray; keep absolute radius and height.
    return a,hypot(cx,cy),[(x*c+y*s,y*c-x*s,z) for x,y,z in coords]


def _asymmetric(profile):
    lo=min(p[0] for p in profile)
    hi=max(p[0] for p in profile)
    length=hi-lo
    if length<.10:
        return False
    bands=([y for x,y,z in profile if x<lo+.22*length],
           [y for x,y,z in profile if x>hi-.22*length])
    a,b=(max(band)-min(band) for band in bands)
    return lo>0 and a>.08 and b>=.015 and b<=.70*a and a<=1.5*length


def _sweep(coords):
    return [atan2(y,x) for x,y,z in coords]


def _match(a,b,tol):
    t=tol*tol
    def covers(left,right):
        return all(any(sum((u-v)**2 for u,v in zip(p,q))<=t for q in right) for p in left)
    return len(a)==len(b) and covers(a,b) and covers(b,a)


def check_radial(context,state,key):
    setup=key=="dial_marker"
    obj=context.active_object
    if context.mode!="OBJECT" or obj is None or obj.type!="MESH" or (not setup and obj!=state.target):
        return _no("回物件模式並選回刻度本體；不要選 Empty。")
    if not 4<=len(obj.data.vertices)<=40 or len(obj.data.polygons)>80:
        return _no("基礎網格只需一個可編輯的低面數刻度（4–40 點），不要先排一圈。")
    parts=_parts(obj.data)
    if not parts or len(parts)!=1:
        return _no("基礎只需一塊有面的刻度，不要留游離線或多個零件。")
    _,radius,ref=_radial(parts[0])
    if not 1.2<=radius<=6:
        return _no("刻度沒有離開本體原點適當距離。",
                   f"本體局部半徑 {radius:.2f}。",
                   "在 Edit Mode 移動網格（範例 G X 3），不要在 Object Mode 把原點也一起搬走。")
    if not _asymmetric(ref):
        return _no("刻度需要可辨方向：靠圓心寬、外端窄。",
                   suggestion="頂視做梯形；內端兩點的寬至少約 0.1，外端保留約一半。不要用圓、方塊或純箭頭線。")
    sector=max(abs(x) for x in _sweep(ref))
    step=tau/TICKS
    if sector>=.44*step:
        return _no("單塊刻度太寬，放成 12 塊會擠在一起。",
                   f"最大偏離刻度中心線 {degrees(sector):.1f}°。",
                   "縮窄切向寬度，或把網格再往外移一點。")
    if setup:
        return ValidationResult(True,"刻度基礎外寬關係與半徑已確認：內寬、外窄。",subject=obj)
    arr=[m for m in obj.modifiers if m.type=="ARRAY" and m.show_viewport]
    if len(arr)!=1 or arr[0].offset_object is None or arr[0].offset_object.type!="EMPTY" or not arr[0].use_object_offset:
        return _no("保留一個啟用的 Array，並把 Object Offset 指向 Empty。",
                   suggestion="關閉 Relative Offset 和 Constant Offset；不要 Apply。")
    m=arr[0]
    if m.count>32 or any(x!=m and x.show_viewport for x in obj.modifiers):
        return _no("這一題只量單一 Array，請先關閉其他修改器；Count 用 12。")
    world=obj.matrix_world.to_3x3()
    x,y=world.col[0],world.col[1]
    if (min(x.length,y.length)<1e-6 or abs(x.length/y.length-1)>.015
            or abs(x.dot(y))>.015*x.length*y.length):
        return _no("本體的 X/Y 縮放不同，世界空間看到的圓會被壓成橢圓。",
                   suggestion="回物件模式檢查 Scale。先做好基礎形狀再套用 Scale；再確認 Empty 和本體同原點。")
    evaluated=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:
        if len(mesh.vertices)>1280:
            return _no("輸出太大；此題應是 12 個可辨認的刻度。")
        shapes=_parts(mesh)
    finally:
        evaluated.to_mesh_clear()
    if not shapes or len(shapes)!=TICKS:
        return _no("輸出沒有 12 個分離、各自有面的刻度。",
                   f"找到 {len(shapes) if shapes else 0} 塊；需要 {TICKS} 塊。",
                   "Count 用 12、Merge 關閉；若看起來只有一塊，也檢查 Empty 是否有旋轉。")
    ticks=sorted((_radial(p) for p in shapes),key=lambda t:t[0])
    tol=max(.012,.008*radius)
    radii=[r for _,r,_ in ticks]
    if max(abs(r-radius) for r in radii)>tol:
        return _no("刻度沒有繞同一個中心；到本體原點的半徑不一致。",
                   f"半徑 {min(radii):.2f}–{max(radii):.2f}，基礎刻度半徑 {radius:.2f}。",
                   "Empty 和刻度本體的 Location 要相同；Relative/Constant Offset 要關。")
    angles=[a for a,_,_ in ticks]
    gaps=[b-a for a,b in zip(angles,angles[1:])]+[tau+angles[0]-angles[-1]]
    if any(abs(d-step)>.035 for d in gaps):
        return _no("角度未等分，最後一格也必須和其他格一樣寬。",
                   f"相鄰角距 {degrees(min(gaps)):.1f}°–{degrees(max(gaps)):.1f}°；目標 30°。",
                   "Empty 以自己的 Z 軸轉 360° ÷ 12 = 30°，不是讓刻度本體轉。")
    if any(not _match(ref,profile,tol) for _,_,profile in ticks):
        return _no("有刻度被縮放、抬高，或窄端沒朝向外。",
                   suggestion="清除 Empty 的額外 X/Y 旋轉與縮放，只轉 Z；由頂視確認每個窄端都朝外。")
    arcs=[_sweep(p) for _,_,p in ticks]
    clear=min(d+min(arcs[(i+1)%TICKS])-max(arcs[i]) for i,d in enumerate(gaps))
    if clear<.02:
        return _no("相鄰刻度的角度範圍太接近或重疊。",
                   suggestion="回編輯模式縮窄基礎刻度；Array 仍會更新。")
    return ValidationResult(True,f"錶盤通過：{TICKS} 個不重疊刻度，角距約 30°，窄端都朝外；最近角度留白 {degrees(clear):.1f}°。")
