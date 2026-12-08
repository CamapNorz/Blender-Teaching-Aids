"""Read-only organic cage and local retopology exercise validators."""

from math import hypot, sqrt

import bmesh
from mathutils.bvhtree import BVHTree

from .validators import ValidationResult

KEYS={"organic_reference","organic_stretch","organic_taper","organic_smooth",
      "retopo_reference","retopo_grid","retopo_project"}


def _no(text):
    return ValidationResult(False,text)


def _ok(text):
    return ValidationResult(True,text)


def _near(a,b,tol=.03):
    return all(abs(x-y)<=tol for x,y in zip(a,b))


def _origin(obj):
    basis=obj.matrix_world.to_3x3()
    return (_near(obj.matrix_world.translation,(0,0,0))
            and all(_near(row,tuple(float(i==j) for j in range(3))) for i,row in enumerate(basis)))


def _inspect(context,obj,solved,check):
    ev=None
    bm=bmesh.new()
    try:
        if solved:
            ev=obj.evaluated_get(context.evaluated_depsgraph_get())
        bm.from_mesh(ev.to_mesh() if ev else obj.data)
        return check(bm)
    finally:
        bm.free()
        if ev:
            ev.to_mesh_clear()


def _sealed(bm):
    return len(bm.faces)>0 and all(v.link_faces for v in bm.verts) and all(e.is_manifold and e.is_contiguous for e in bm.edges)


def _shape(bm,height):
    if len(bm.verts)!=114 or len(bm.faces)!=128 or not _sealed(bm):
        return False
    counts=[len(f.verts) for f in bm.faces]
    if counts.count(3)!=32 or counts.count(4)!=96:
        return False
    z=[v.co.z for v in bm.verts]
    return _near((min(z),max(z)),(-height,height),.06)


def _at_height(bm,z):
    return [hypot(v.co.x,v.co.y) for v in bm.verts if abs(v.co.z-z)<.04]


def _round_bands(bm,scale,top,bottom):
    for h in (.382683432,.707106781,.923879532):
        radius=sqrt(1-h*h)
        up,down=_at_height(bm,h*scale),_at_height(bm,-h*scale)
        if len(up)!=16 or len(down)!=16:
            return False
        if not all(abs(r-radius*top/.924)<.055 for r in up):
            return False
        if not all(abs(r-radius*bottom/.924)<.055 for r in down):
            return False
    middle=_at_height(bm,0)
    return len(middle)==16 and all(abs(r-1)<.055 for r in middle)


def _seed(context,seed,key):
    if not _origin(seed):
        return _no("物件原點、旋轉與縮放要保持初始狀態，形變請在編輯模式完成。")
    mods=[m for m in seed.modifiers if m.show_viewport]
    if key=="organic_reference":
        good=_inspect(context,seed,False,lambda m:_shape(m,1) and _round_bands(m,1,.924,.924))
        return _ok("低面數球已指定。") if good and not mods else _no("需用未修改的 UV Sphere：16 Segments、8 Rings、Radius 1。")
    if key=="organic_stretch":
        good=_inspect(context,seed,False,lambda m:_shape(m,1.35) and _round_bands(m,1.35,.924,.924))
        return _ok("高度已拉到約 2.70，橫向比例保留。") if good else _no("在編輯模式沿 Z 拉長 1.35 倍，保持赤道與原始控制籠。")
    cage=_inspect(context,seed,False,lambda m:_shape(m,1.35) and _round_bands(m,1.35,.60,.924))
    if not cage:
        return _no("上半部應沿 XY 同時收窄而不改高度；請檢查背面是否選到、赤道與下半是否保留。")
    if key=="organic_taper":
        return _ok("上半部收窄、下半部與高度保留。")
    if len(mods)!=1 or mods[0].type!="SUBSURF" or mods[0].subdivision_type!="CATMULL_CLARK" or mods[0].levels!=2:
        return _no("需要保留 Catmull-Clark Subdivision Surface，Viewport Levels 2，不能先套用。")
    def solved(bm):
        zb=[v.co.z for v in bm.verts]
        upper=[hypot(v.co.x,v.co.y) for v in bm.verts if .62<v.co.z<.78]
        lower=[hypot(v.co.x,v.co.y) for v in bm.verts if -.78<v.co.z<-.62]
        if not (_sealed(bm) and len(bm.faces)>128 and max(zb)>1.14 and min(zb)<-1.14 and upper and lower
                and max(upper)<.88*max(lower)):
            return _no("計算後應保留平滑的上窄下寬輪廓。確認細分模式和控制籠沒有被誤改。")
        return _ok("有機輪廓通過：保留低面數控制籠，細分表面封閉且上窄下寬。")
    return _inspect(context,seed,True,solved)


def _quad_patch(bm):
    if len(bm.verts)!=25 or len(bm.faces)!=16 or len(bm.edges)!=40:
        return False
    if not all(len(f.verts)==4 and f.calc_area()>1e-6 for f in bm.faces):
        return False
    if sum(e.is_boundary for e in bm.edges)!=16 or any(not(e.is_boundary or (e.is_manifold and e.is_contiguous)) for e in bm.edges):
        return False
    start=next(iter(bm.faces))
    seen={start}
    todo=[start]
    while todo:
        for e in todo.pop().edges:
            for f in e.link_faces:
                if f not in seen:
                    seen.add(f)
                    todo.append(f)
    return len(seen)==16


def _flat_grid(bm):
    if not _quad_patch(bm):
        return False
    lattice={(-.48+.24*i,-1.4,-.48+.24*j) for i in range(5) for j in range(5)}
    for v in bm.verts:
        hit=next((p for p in lattice if _near(v.co,p)),None)
        if hit is None:
            return False
        lattice.remove(hit)
    return not lattice


def _project(context,patch,seed):
    if not _origin(patch) or not _inspect(context,patch,False,_flat_grid):
        return _no("原本應是一片 4×4 正面四邊網格，在 Y = -1.40，物件原點未移動。")
    mods=[m for m in patch.modifiers if m.show_viewport]
    if len(mods)!=1 or mods[0].type!="SHRINKWRAP" or mods[0].target!=seed or mods[0].wrap_method!="PROJECT":
        return _no("請保留一個啟用中的 Shrinkwrap，Target 指定這堂的卵石，模式選 Project。")
    mod=mods[0]
    if (not mod.use_project_y or mod.use_project_x or mod.use_project_z or not mod.use_positive_direction
            or mod.use_negative_direction or mod.cull_face!="OFF" or abs(mod.offset-.025)>.012 or mod.project_limit<1.45):
        return _no("Project 只勾 +Y、關閉 Cull，Limit 設 2、Offset 約 0.025。")
    def compare(base):
        tree=BVHTree.FromBMesh(base)
        def projected(bm):
            if not _quad_patch(bm):
                return _no("投影後須保有一片連續的 4×4 四邊面網格。")
            ys=[]
            for v in bm.verts:
                _,_,_,distance=tree.find_nearest(v.co)
                if distance is None or distance>.065 or v.co.y>=-.30:
                    return _no("有點仍離開卵石表面或投到背面。檢查方向、投影距離和位置。")
                ys.append(v.co.y)
            if max(ys)-min(ys)<.075:
                return _no("面片沒有順著弧面彎曲。檢查 Shrinkwrap 的投影結果。")
            return _ok("貼覆通過：16 個連續四邊面落在卵石前側，保留原網格與修改器。")
        return _inspect(context,patch,True,projected)
    return _inspect(context,seed,True,compare)


def check_organic(context,state,key):
    active=context.active_object
    seed=active if key in {"organic_reference","retopo_reference"} else state.target
    if seed is None or seed.type!="MESH" or context.scene.objects.get(seed.name)!=seed:
        return _no("找不到這堂指定的卵石，請先選取練習球或回第一步指定。")
    if context.mode!="OBJECT":
        return _no("請 Tab 回物件模式，再檢查控制籠與計算結果。")
    if key.startswith("organic_") or key=="retopo_reference":
        if active!=seed:
            return _no("請選回這堂的卵石物件，再按檢查。")
        return _seed(context,seed,key)
    ref=_seed(context,seed,"retopo_reference")
    if not ref.ok:
        return ref
    if active is None or active==seed or active.type!="MESH":
        return _no("請選擇獨立方格，不要選卵石本體。")
    if key=="retopo_grid":
        if not _origin(active) or not _inspect(context,active,False,_flat_grid) or active.modifiers:
            return _no("方格應有 25 點、16 個四邊面，位於 Y = -1.40，且修改發生在編輯模式。")
        return _ok("4×4 方格與起點位置正確，可進行正向投影。")
    return _project(context,active,seed)
