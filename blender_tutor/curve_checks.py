"""Read-only path, bevel-object and Array->Curve exercise checks."""
from math import hypot

import bmesh
from mathutils.geometry import interpolate_bezier

from .validators import ValidationResult

KEYS={"curve_reference","curve_route","curve_section","repeat_reference","repeat_block","repeat_array","repeat_deform"}
ROUTE=((-3,0,0),(0,1.5,0),(3,0,0))


def _yes(t):
    return ValidationResult(True,t)


def _no(t):
    return ValidationResult(False,t)


def _near(a,b,t=.03):
    return all(abs(i-j)<=t for i,j in zip(a,b))


def _identity_basis(obj):
    basis=obj.matrix_world.to_3x3()
    return all(_near(row,tuple(float(i==j) for j in range(3))) for i,row in enumerate(basis))


def _spline(obj,closed,count):
    if obj is None or obj.type!="CURVE" or len(obj.data.splines)!=1:
        return None
    spline=obj.data.splines[0]
    return spline if spline.type=="BEZIER" and spline.use_cyclic_u==closed and len(spline.bezier_points)==count else None


def _route(obj):
    path=_spline(obj,False,3)
    if path is None or obj.data.dimensions!="3D" or not _identity_basis(obj) or not _near(obj.matrix_world.translation,(0,0,0)):
        return None
    points=path.bezier_points
    if all(_near(p.co,c,.07) for p,c in zip(points,ROUTE)) and all(p.handle_left_type=="AUTO" and p.handle_right_type=="AUTO" for p in points):
        return path
    return None


def _profile(obj):
    part=_spline(obj,True,4)
    if part is None or not _identity_basis(obj):
        return False
    quadrants=set()
    for point in part.bezier_points:
        x,y,z=point.co
        if abs(hypot(x,y)-.12)>.025 or abs(z)>.02 or min(abs(x),abs(y))>.025:
            return False
        quadrants.add((abs(x)>abs(y),x+y>0))
    return len(quadrants)==4


def _centers(bm):
    remaining=set(bm.verts)
    centers=[]
    while remaining:
        v=remaining.pop()
        group=[v]
        stack=[v]
        while stack:
            current=stack.pop()
            for e in current.link_edges:
                other=e.other_vert(current)
                if other in remaining:
                    remaining.remove(other)
                    stack.append(other)
                    group.append(other)
        centers.append(tuple(sum(v.co[k] for v in group)/len(group) for k in range(3)))
    return sorted(centers)


def _closed(bm):
    return bool(len(bm.faces)) and all(v.link_faces for v in bm.verts) and all(e.is_manifold for e in bm.edges)


def _mesh_result(context,obj,check):
    effective=obj.evaluated_get(context.evaluated_depsgraph_get())
    data=effective.to_mesh()
    bm=bmesh.new()
    try:
        bm.from_mesh(data)
        return check(bm)
    finally:
        bm.free()
        effective.to_mesh_clear()


def _cable(context,obj):
    path=_route(obj)
    if path is None:
        return _no("路線應是一條開放 Bézier：XYZ 從 (-3,0,0) 到 (0,1.5,0) 再到 (3,0,0)，用自動握柄。")
    d=obj.data
    if d.bevel_mode!="OBJECT" or not _profile(d.bevel_object):
        return _no("Bevel 選 Object，指定獨立的閉合 Bézier 圓（半徑約 0.12、物件 Scale 1）。")
    if not d.use_fill_caps:
        return _no("請開啟 Fill Caps（填充端點），線材的兩端才會閉合。")
    def evaluated(bm):
        # Blender may duplicate vertices across caps. Only weld the temporary copy.
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0002)
        points=[v.co for v in bm.verts]
        if not _closed(bm) or len(_centers(bm))!=1 or not points:
            return _no("計算後沒有得到連續、有端蓋的線材。檢查路線、截面和填充。")
        if not (.085<max(abs(p.z) for p in points)<.15 and max(p.y for p in points)>1.55):
            return _no("計算後截面厚度或彎道尺寸不符。確認選到正確截面，且曲線沒有額外縮放。")
        return _yes("線材通過：三點路線、獨立圓截面以及閉合端蓋已驗證。")
    return _mesh_result(context,obj,evaluated)


def _block(obj,route):
    if obj is None or obj.type!="MESH" or not _identity_basis(obj) or not _near(obj.matrix_world.translation,route.matrix_world.translation):
        return False
    verts=obj.data.vertices
    half=(.07,.19,.19)
    return (len(verts)==8 and len(obj.data.polygons)==6 and all(_near(tuple(abs(x) for x in v.co),half,.02) for v in verts)
            and len({tuple(x>0 for x in v.co) for v in verts})==8)


def _array(mod):
    return (mod is not None and mod.type=="ARRAY" and mod.fit_type=="FIXED_COUNT" and mod.count==5
            and mod.use_constant_offset and not mod.use_relative_offset and not mod.use_object_offset
            and not mod.use_merge_vertices and _near(mod.constant_offset_displace,(1.45,0,0),.035))


def _path_samples(route):
    pts=_route(route).bezier_points
    return [p for a,b in zip(pts,tuple(pts)[1:]) for p in interpolate_bezier(a.co,a.handle_right,b.handle_left,b.co,45)]


def check_curves(context,state,key):
    active=context.active_object
    route=active if key in {"curve_reference","repeat_reference"} else state.target
    if route is None or route.type!="CURVE" or context.scene.objects.get(route.name)!=route:
        return _no("請選正確的 Curve 路線，或回第一步重新指定。")
    if context.mode!="OBJECT":
        return _no("請 Tab 回物件模式，再檢查計算結果。")
    if key=="curve_reference":
        return _yes("已指定 Bézier 路線。") if _spline(route,False,2) else _no("開始時請新增一條有兩個控制點、開放的 Bézier。")
    if key=="curve_route":
        if active!=route or _route(route) is None:
            return _no("請選回 XYZ 為 (-3,0,0)、(0,1.5,0)、(3,0,0) 的三點路線並設定自動握柄，不要移動物件原點。")
        return _yes("三個控制點已形成正確的平緩彎道。")
    if key in {"curve_section","repeat_reference"}:
        if active!=route:
            return _no("請選線材本身，不要選圓截面物件。")
        return _cable(context,route)
    if _route(route) is None:
        return _no("線材路線已變動；請保留上一課的三個控制點與原點。")
    if not _block(active,route):
        return _no("選取原始尺寸約 0.14 × 0.38 × 0.38、和線材同原點、未旋轉縮放的標記方塊。")
    if key=="repeat_block":
        return _yes("標記基礎網格正確，與線材原點對齊。")
    mods=[m for m in active.modifiers if m.show_viewport]
    if not mods or mods[0].type!="ARRAY":
        return _no("第一個要用 Array (Legacy)（陣列 (舊版)）：扳手 → 新增修改器 → 生成。不要選幾何節點 Array。")
    if not _array(mods[0]):
        return _no("Array (Legacy)：Count 5、只有 Constant Offset +X 1.45、關閉 Merge。")
    if key=="repeat_array":
        if len(mods)!=1:
            return _no("先只保留 Array，確認直線陣列後再加 Curve。")
        return _mesh_result(context,active,lambda bm: _yes("五個標記已沿 +X 均勻排列。") if _closed(bm) and len(c:=_centers(bm))==5 and all(_near(q,(i*1.45,0,0),.07) for i,q in enumerate(c)) else _no("計算結果不是五個沿 X 的獨立標記。"))
    if len(mods)!=2 or mods[1].type!="CURVE":
        return _no("堆疊順序應先 Array、再 Curve；兩個都要保留。")
    if mods[1].deform_axis!="POS_X" or mods[1].object!=route:
        return _no("Curve Object 應指向先前指定的線材路線，Deform Axis 設 +X。")
    path=_path_samples(route)
    def evaluate(bm):
        centers=_centers(bm)
        if len(centers)!=5 or not _closed(bm):
            return _no("五個標記應各自獨立且閉合；不要使用 Merge。")
        times=[]
        for center in centers:
            i=min(range(len(path)),key=lambda j: sum((a-b)**2 for a,b in zip(path[j],center)))
            if sum((a-b)**2 for a,b in zip(path[i],center))>.26**2:
                return _no("至少一個標記沒有落在曲線上。檢查兩個原點、軸向與陣列間距。")
            times.append(i)
        if times!=sorted(times) or len(set(times))!=5 or centers[-1][0]-centers[0][0]<3.6 or max(c[1] for c in centers)<.75:
            return _no("標記沒有由起點走過彎道，請檢查曲線方向與陣列間距。")
        return _yes("驗收通過：五個獨立標記沿彎曲路線排列，兩個修改器都保留。")
    return _mesh_result(context,active,evaluate)
