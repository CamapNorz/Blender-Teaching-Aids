"""Read evaluated source/LOD geometry; use bounded bidirectional BVH samples."""
from math import isfinite

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .validators import ValidationResult

KEYS={"lod_source","lod_reduced"}


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _choose(sequence,limit):
    n=len(sequence)
    return (sequence[i*n//min(n,limit)] for i in range(min(n,limit)))


def _connected(bm):
    seen={next(iter(bm.verts))}
    remaining=list(seen)
    while remaining:
        start=remaining.pop()
        for e in start.link_edges:
            v=e.other_vert(start)
            if v not in seen:
                seen.add(v)
                remaining.append(v)
    return len(seen)==len(bm.verts)


def _model(context,obj):
    evaluated=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluated.data
    if not mesh or not 4<=len(mesh.vertices)<=6200 or len(mesh.polygons)>6200 or len(mesh.edges)>18000:
        return _no("此題只量小道具；網格沒有有效幾何，或超出 6,000 三角面量級。",
                   suggestion="保留簡單的圓角小石頭，不要加入高密度細分或整個場景。")
    tris=sum(len(p.vertices)-2 for p in mesh.polygons)
    if not 4<=tris<=6000:
        return _no("這個版本的三角面超出本課驗收上限，或沒有有效表面。",
                   f"實際 {tris} 三角面。")
    world=evaluated.matrix_world
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if (not bm.faces or any(not v.link_faces for v in bm.verts)
                or any(not e.is_manifold or not e.is_contiguous for e in bm.edges)
                or not _connected(bm) or bm.calc_volume(signed=True)<1e-7):
            return _no("模型不是單一、方向一致的封閉外殼。",
                       suggestion="先修掉破口、反向面、重疊或游離零件，並確認縮減後仍是一整件。")
        # Remove only translation: a copy can be moved aside, while the
        # actual world-space orientation and proportions remain measurable.
        xs=[world.to_3x3() @ v.co for v in bm.verts]
        if any(not isfinite(x) for v in xs for x in v):
            return _no("網格無法量測有效尺寸。")
        lo=Vector(tuple(min(p[j] for p in xs) for j in range(3)))
        hi=Vector(tuple(max(p[j] for p in xs) for j in range(3)))
        dims=hi-lo
        if min(dims)<.22 or max(dims)/min(dims)>3.2:
            return _no("小道具必須是有厚度的圓角石頭，不能是扁片或極細長物件。",
                       f"現在是 {dims.x:.2f} × {dims.y:.2f} × {dims.z:.2f}。")
        mid=(hi+lo)*.5
        for v,co in zip(bm.verts,xs):
            v.co=co-mid
        if any(f.calc_area()<1e-8 for f in bm.faces):
            return _no("模型含有塌成線或點的面。")
        tree=BVHTree.FromBMesh(bm)
        # Samples include corners, face interiors and edge interiors; both
        # directions are checked, so a tiny proxy or deletion cannot win.
        vs=list(bm.verts); fs=list(bm.faces); es=list(bm.edges)
        probes=([v.co.copy() for v in _choose(vs,360)]
                +[f.calc_center_median() for f in _choose(fs,320)]
                +[(e.verts[0].co+e.verts[1].co)*.5 for e in _choose(es,160)])
        return tris,len(fs),dims,tree,probes
    finally:
        bm.free()


def _deviation(samples,tree):
    errors=[]
    for point in samples:
        _,_,_,d=tree.find_nearest(point)
        if d is None:
            return None
        errors.append(d)
    return errors


def check_lod(context,state,key):
    obj=context.active_object
    source=key=="lod_source"
    if context.mode!="OBJECT" or not obj or obj.type!="MESH":
        return _no("請回物件模式，選取本步的石頭網格。")
    high=obj if source else state.target
    if not high or context.scene.objects.get(high.name)!=high:
        return _no("找不到第一步的高細節原件；回第一步重新指定，不要刪掉原件。")
    if not source and (obj==high or obj.data==high.data):
        return _no("LOD 需要獨立的物件和網格；不直接改原件或用 Alt + D。",
                   suggestion="用 Shift + D 取獨立副本，再在副本做縮減。")
    reference=_model(context,high)
    if isinstance(reference,ValidationResult):
        if source:
            return reference
        return _no("高細節原件不再符合第一步。",reference.message,reference.suggestion)
    high_n,high_faces,high_dim,high_bvh,high_samples=reference
    if high_n<320:
        return _no("高細節原件三角面不夠多，或原件已被一起縮減。",
                   f"原件 {high_faces} 多邊面／{high_n} 三角面；至少 320 三角面。",
                   "範例用 Icosphere 的 Subdivisions 4，然後變成略扁的不對稱石頭。")
    if source:
        return ValidationResult(True,f"高細節原件：{high_faces} 多邊面／{high_n} 三角面。保留它，下一步只改獨立副本。",subject=obj)
    reduced=_model(context,obj)
    if isinstance(reduced,ValidationResult):
        return reduced
    low_n,low_faces,low_dim,low_bvh,low_samples=reduced
    budget=min(650,int(high_n*.42))
    if not 36<=low_n<=budget:
        return _no("低細節版本的三角面沒有落在練習預算。",
                   f"LOD {low_faces} 多邊面／{low_n} 三角面；本次允許 36–{budget} 三角面（原件 {high_n}）。",
                   "在副本用 Decimate → Collapse 試 Ratio 0.20，從顯示的 Triangles 和實際輪廓調整。")
    if any(abs(a-b)>.10*a for a,b in zip(high_dim,low_dim)):
        return _no("LOD 外框比原件小太多、被壓扁，或方向不同。",
                   f"原件 {' × '.join(f'{x:.2f}' for x in high_dim)}；LOD {' × '.join(f'{x:.2f}' for x in low_dim)}。",
                   "可以把副本移到旁邊比較，但不要把它縮成小一號，或擠壓、旋轉來假裝減面。")
    a=_deviation(high_samples,low_bvh)
    b=_deviation(low_samples,high_bvh)
    if not a or not b:
        return _no("無法比對兩個有效表面；檢查缺面和破損。")
    size=min(high_dim)
    max_err=max(max(a),max(b))/size
    each95=lambda errors: sorted(errors)[int(.95*(len(errors)-1))]
    p95=max(each95(a),each95(b))/size
    if p95>.055 or max_err>.10:
        return _no("三角面雖少，但有區域離開原件太遠，輪廓或體積明顯失真。",
                   f"雙向表面距離：95% 位置約 ≤ {p95:.1%}、最大樣本 {max_err:.1%}（以原件最短尺寸計）。",
                   "提高 Ratio，或先保留輪廓明顯處。轉幾個角度比對後再檢查。")
    return ValidationResult(True,f"LOD 通過：{high_n} → {low_n} 三角面；雙向表面最大樣本偏差 {max_err:.1%}，兩件仍獨立可編輯。")
