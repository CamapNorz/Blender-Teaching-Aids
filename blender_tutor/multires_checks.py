"""Read Multires levels and bounded evaluated geometry; no brush history inference."""
import json
from math import isfinite

import bmesh
from mathutils import Vector

from .validators import ValidationResult

KEYS={"multi_levels","multi_coarse","multi_preview"}


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _size(points):
    return tuple(max(p[i] for p in points)-min(p[i] for p in points) for i in range(3))


def _quad_cage(mesh):
    if not 8<=len(mesh.vertices)<=40 or not 6<=len(mesh.polygons)<=30 or len(mesh.edges)>96:
        return False
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if (any(len(f.verts)!=4 or f.calc_area()<1e-8 for f in bm.faces)
                or any(not v.link_faces for v in bm.verts)
                or any(not e.is_manifold or not e.is_contiguous for e in bm.edges)
                or bm.calc_volume(signed=True)<1e-7):
            return False
        seen={next(iter(bm.verts))}
        todo=list(seen)
        while todo:
            v=todo.pop()
            for e in v.link_edges:
                n=e.other_vert(v)
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        return len(seen)==len(bm.verts)
    finally:
        bm.free()


def _read_profile(state):
    try:
        s=json.loads(state.multires_profile)
        base=tuple(Vector(c) for c in s["base"])
        low=tuple(Vector(c) for c in s["coarse"])
        if (not 8<=len(base)<=40 or not 20<=len(low)<=126
                or any(len(v)!=3 or not all(isfinite(c) for c in v) for v in base+low)):
            return None
        return base,low
    except (KeyError,ValueError,TypeError,OverflowError):
        return None


def check_multires(context,state,key):
    obj=context.active_object
    start=key=="multi_levels"
    preview=key=="multi_preview"
    if context.mode!="OBJECT" or not obj or obj.type!="MESH" or (not start and obj!=state.target):
        return _no("先回物件模式，選原本練習用的圓角牌，不要選其他網格。")
    if not _quad_cage(obj.data):
        return _no("Multires 底層應是可編輯的低面四邊封閉網格。",
                   suggestion="請用練習立方體改尺寸；不要在已掛 Multires 的模型上做 Voxel Remesh 或套用修改器。")
    base=tuple(v.co.copy() for v in obj.data.vertices)
    if any(not isfinite(c) for v in base for c in v):
        return _no("網格座標無法量測。")
    dx,dy,dz=_size(base)
    if min(dx,dy)<1.5 or max(dx,dy)>4.5 or not .26<=dz<=1.25 or dz>=min(dx,dy)*.70:
        return _no("做一塊有厚度的淺牌，保留低面四邊網格。",
                   f"底層局部尺寸 {dx:.2f} × {dy:.2f} × {dz:.2f}。",
                   "範例 3 × 2 × 0.70；在 Edit Mode 修改底層尺寸，物件 Scale 不變。")
    mods=[m for m in obj.modifiers if m.show_viewport]
    if len(mods)!=1 or mods[0].type!="MULTIRES":
        return _no("這堂只保留啟用中的 Multiresolution 修改器，沒有先 Apply、也不加其他變形修改器。")
    m=mods[0]
    actual=f"已細分 {m.total_levels} 層；Viewport {m.levels}／Sculpt {m.sculpt_levels}／Render {m.render_levels}。"
    if not 3<=m.total_levels<=4:
        return _no("先用 Multiresolution 的 Subdivide 建 3 層，最多 4 層。",
                   actual,"編輯模式底層仍維持原四邊面；先回物件模式進入扳手頁。")
    level=3 if preview else 1
    if (m.levels!=level or m.sculpt_levels!=level or m.render_levels!=3
            or not m.show_render):
        return _no(f"這一步把 Viewport 與 Sculpt 都設 {level}，Render 保持 3 並啟用渲染。",
                   actual,"三個欄位各管不同用途；只在需要看高階細節時提高視窗級別。")
    if not start:
        reference=_read_profile(state)
        if reference is None:
            return _no("找不到第一步的原始低階輪廓；請回第一步記錄。")
        src_base,low=reference
        if len(src_base)!=len(base) or any((a-b).length>1e-5 for a,b in zip(base,src_base)):
            return _no("低階網格在記錄後被改動；本關的雕刻要留在 Multires 層。",
                       suggestion="復原底層網格的 Edit Mode 修改；若刻意重做底層，回第一步重記。")
    result=obj.evaluated_get(context.evaluated_depsgraph_get()).data
    expected=len(obj.data.polygons)*4**level
    if (not result or len(result.vertices)>2500 or len(result.polygons)!=expected
            or any(len(p.vertices)!=4 for p in result.polygons)):
        return _no("實際視窗結果不是這一層應有的細分四邊面。",
                   f"預期約 {expected} 片四邊面。","確認 Multires 啟用，沒有套用或和其他修改器混用。")
    shape=tuple(v.co.copy() for v in result.vertices)
    if any(not isfinite(c) for v in shape for c in v):
        return _no("細分後出現無效座標。")
    if start:
        record=json.dumps({"base":[tuple(v) for v in base],"coarse":[tuple(v) for v in shape]},separators=(",",":"))
        return ValidationResult(True,f"已記錄第 1 層的 {len(result.polygons)} 片四邊面；底層網格仍可編輯。",
                                subject=obj,payload=(record,))
    if not preview:
        if len(low)!=len(shape):
            return _no("低階預覽點數不同，請保持原本細分和 Viewport 1。")
        distance=[(a-b).length for a,b in zip(low,shape)]
        largest=max(distance)
        width=max(dx,dy)
        changed=sum(d>=width*.012 for d in distance)
        motion=[a-b for a,b in zip(shape,low)]
        mean=sum(motion,Vector((0,0,0)))/len(motion)
        if largest<width*.026 or changed<3 or max((d-mean).length for d in motion)<width*.021:
            return _no("第 1 層沒有清楚的粗形改變，或只是整片平移。",
                       f"有 {changed} 個低階點移動；最大 {largest:.3f} 單位。",
                       "Sculpt Level 1 用半徑較大的 Grab 或 Sculpt Draw，緩慢調整一角或正面大形。")
        old=_size(low); new=_size(shape)
        if largest>width*.24 or any(abs(a-b)>.28*a for a,b in zip(old,new)):
            return _no("粗雕把輪廓拉得太遠，或牌面厚度被嚴重改變。",
                       f"最大低階點位移 {largest:.3f} 單位。",
                       "減低強度或復原，保留可辨認的淺牌外形。")
        return ValidationResult(True,f"低階粗形確實改變：{changed} 個點有位移，最大 {largest:.3f}；底層四邊網格未改。")
    low_dim=_size(low)
    high_dim=_size(shape)
    if any(abs(a-b)>.35*a for a,b in zip(low_dim,high_dim)):
        return _no("高階預覽和原牌尺寸差太多；檢查細節是否把整個輪廓拉壞。")
    return ValidationResult(True,f"第 3 層已展現 {len(result.polygons)} 片四邊面，原底層保留。細節筆畫需要你自己對照第 1／3 層；本步只驗收層級與有效幾何。")
