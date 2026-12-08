"""Check actual paired through-holes and their chamfers, not modifier settings alone."""
from math import cos, sin, tau

import bmesh
from mathutils.bvhtree import BVHTree

from .panel_checks import _bounds, _closed, _is_plate, _near
from .validators import ValidationResult

KEYS={"pair_cut","pair_rims"}
_CENTERS=(-.9,.9)
_VECTORS=tuple((cos(tau*(i/8+.013)),sin(tau*(i/8+.013))) for i in range(8))


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _connected(bm):
    f=next(iter(bm.faces))
    seen={f}; stack=[f]
    while stack:
        for e in stack.pop().edges:
            for face in e.link_faces:
                if face not in seen:
                    seen.add(face); stack.append(face)
    return len(seen)==len(bm.faces)


def _get(geo,x,y,z,dx,dy):
    _,normal,_,distance=geo.ray_cast((x,y,z),(dx,dy,0),.82)
    return (distance,normal.z) if distance is not None else None


def _chamfer(geo,probes):
    measured=[]
    for x,y,dx,dy in probes:
        mid=_get(geo,x,y,0,dx,dy)
        if not mid:
            return None,measured
        for side in (1,-1):
            near=_get(geo,x,y,side*.144,dx,dy)
            if not near:
                return None,measured
            change=near[0]-mid[0]
            measured.append(change)
            # The sample just inside the top/bottom plane has both horizontal
            # and vertical normal components: a flat wall or flat cap cannot pass.
            if not .016<=change<=.075 or not .23<=near[1]*side<=.97:
                return False,measured
    return True,measured


def check_panel_stack(context,state,key):
    obj=context.active_object
    first=key=="pair_cut"
    if context.mode!="OBJECT" or not obj or obj.type!="MESH" or (not first and obj!=state.target):
        return _no("回物件模式並選取指定面板，不要選圓柱刀具。")
    if not _is_plate(obj):
        return _no("基礎須保留未開孔的 4 × 2 × 0.30 薄板，Scale 為 1。",
                   suggestion="在編輯模式縮放立方體，或確認尺寸後 Ctrl + A → Scale。")
    mods=[m for m in obj.modifiers if m.show_viewport]
    cuts=[m for m in mods if m.type=="BOOLEAN"]
    bevels=[m for m in mods if m.type=="BEVEL"]
    if any(m.type not in {"BOOLEAN","BEVEL"} for m in mods) or not 1<=len(cuts)<=3:
        return _no("保留一至三個啟用的 Boolean，及最後的 Bevel；請先關掉本題不需的其他修改器。")
    for m in cuts:
        if m.operation!="DIFFERENCE":
            return _no("開孔用 Boolean → Difference（差集），不要用 Union 或 Intersect。")
        if m.operand_type=="OBJECT":
            if not m.object or m.object.type!="MESH" or m.object==obj or context.scene.objects.get(m.object.name)!=m.object:
                return _no("差集 Object 欄需指向場景內可編輯的網格刀具。")
        else:
            members=tuple(m.collection.all_objects) if m.collection else ()
            if not members or any(o==obj or o.type!="MESH" or context.scene.objects.get(o.name)!=o for o in members):
                return _no("差集 Collection 應只含可編輯刀具，不能包含面板本身。")
    if len(bevels)>1 or (not first and len(bevels)!=1):
        return _no("保留一個啟用的 Bevel 修改器做最終孔緣／外緣；不要 Apply。")

    ev=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    bm=bmesh.new()
    try:
        if len(mesh.vertices)>16000:
            return _no("面板輸出太複雜；兩孔用約 32 邊圓柱、倒角先用 1 段。")
        bm.from_mesh(mesh)
        lo,hi=_bounds(bm)
        if not (_near(lo,(-2,-1,-.15),.025) and _near(hi,(2,1,.15),.025) and _closed(bm) and _connected(bm)):
            return _no("結果應是一塊保持原外框的封閉面板，不能有破裂、游離片或反向接邊。")
        geo=BVHTree.FromBMesh(bm)
        for i,c in enumerate(_CENTERS,1):
            for px,py in [(c,0)]+[(c+x*.22,y*.22) for x,y in _VECTORS]:
                if any(geo.ray_cast((px,py,z),(0,0,d),2)[0] is not None for z,d in ((-1,1),(1,-1))):
                    return _no(f"第 {i} 個孔還沒真正貫穿，或位置偏了。",
                               suggestion=f"刀具中心約 X {c:+.2f}、Y 0，半徑約 0.32，兩端都超過板面。")
            walls=[_get(geo,c,0,0,x,y) for x,y in _VECTORS]
            if any(w is None or not .26<=w[0]<=.38 for w in walls):
                return _no(f"第 {i} 個孔的孔腹不是預期半徑約 0.32 的獨立圓孔。",
                           suggestion="軸對 Z，確認 X/Y 縮放一致、兩孔沒挖成同一條槽。")
        if len(bm.verts)-len(bm.edges)+len(bm.faces)!=-2 or not 2.08<=bm.calc_volume(signed=True)<=2.29:
            return _no("面板不只兩個通孔，或還有內部碎面／過量切除。")
        if first:
            return ValidationResult(True,"兩個分立圓孔都貫穿，板仍完整；接著比較 Bevel 位置。",subject=obj)
        holes=[(c,0,x,y) for c in _CENTERS for x,y in _VECTORS]
        outer=[(2.45,0,-1,0),(-2.45,0,1,0),(0,1.45,0,-1),(0,-1.45,0,1)]
        for label,probes in (("孔緣",holes),("面板外緣",outer)):
            ok,widths=_chamfer(geo,probes)
            if not ok:
                wrong_order=any(mods.index(c)>mods.index(bevels[0]) for c in cuts)
                remedy=("把 Bevel 拉到開孔的 Boolean 下方；先切孔才有孔緣可以倒角。" if wrong_order
                        else "Bevel 用 Edges、Limit Method: Angle，Amount 可先用 0.045、Segments 1。檢查 Clamp Overlap 是否因刀具網格不乾淨而把倒角壓成零。")
                actual=f"有一處近表面的斜口退讓約 {widths[-1]:.3f} 單位。" if widths else ""
                return _no(f"{label}沒有形成適當寬度的斜面。",actual,remedy)
        return ValidationResult(True,"兩孔貫穿且保持可編輯；已量到上下孔緣及面板外緣的斜面。")
    finally:
        bm.free()
        ev.to_mesh_clear()
