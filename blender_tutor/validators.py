"""Read-only, result-based inspection for the first table lesson."""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose

import bpy
from mathutils import Vector


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    message: str
    actual: str = ""
    suggestion: str = ""
    subject: bpy.types.Object | None = None
    payload: tuple = ()


WORLD = (Vector((1,0,0)), Vector((0,1,0)), Vector((0,0,1)))
CORNER_LABELS = {(-1,-1):"−X/−Y", (-1,1):"−X/+Y", (1,-1):"+X/−Y", (1,1):"+X/+Y"}


@dataclass(frozen=True)
class Bounds:
    lo: tuple
    hi: tuple

    @property
    def dims(self):
        return tuple(b-a for a,b in zip(self.lo,self.hi))

    @property
    def center(self):
        return tuple((a+b)*.5 for a,b in zip(self.lo,self.hi))


def _mesh_objects(scene):
    return [o for o in scene.objects if o.type=="MESH" and not o.hide_get() and not o.hide_viewport]


def _frame(obj):
    axis = obj.matrix_world.to_3x3().col
    if any(v.length < 1e-6 for v in axis):
        return None
    a,b,up = (v.normalized() for v in axis)
    if abs(up.z)<.985 or abs(a.dot(b))>.02:
        return None
    # Use tabletop own horizontal axes, but measure height against world Z.
    flat = [Vector((v.x,v.y,0)).normalized() for v in (a,b)]
    return (*flat,WORLD[2])


def _bounds(obj, frame, origin):
    # Object bound-box includes the current visible shape; scope is teaching
    # blocks, not geometric certification of the way a decorative leg joins.
    if obj is None or obj.type!="MESH" or not obj.data.polygons:
        return None
    points = [obj.matrix_world @ Vector(p) - origin for p in obj.bound_box]
    projected = [tuple(p.dot(v) for v in frame) for p in points]
    cols=tuple(zip(*projected))
    return Bounds(tuple(min(c) for c in cols), tuple(max(c) for c in cols))


def _slab(b):
    if b is None:
        return False
    short,long=sorted(b.dims[:2])
    return long >= 4.5 and short >= 2.2 and .12 <= b.dims[2] <= .65


def _find_tabletop(scene):
    found=[]
    for obj in _mesh_objects(scene):
        axes=_frame(obj)
        b=_bounds(obj,axes,obj.matrix_world.translation) if axes else None
        if not _slab(b):
            continue
        short,long=sorted(b.dims[:2])
        score = abs(6-long)/6+abs(3.2-short)/3.2+abs(.3-b.dims[2])
        height=abs(obj.matrix_world.translation.z + b.center[2] - 2.15)
        found.append((height>.80,score+height*.3,obj.name,obj))
    return min(found)[-1] if found else None


def _report_dims(b):
    return " × ".join(f"{d:.2f}" for d in b.dims)


def _tabletop(scene, active=None, locked=None):
    obj = locked or active or _find_tabletop(scene)
    if obj is None:
        return ValidationResult(False, "還找不到桌面。", "目標：約 6 × 3.2 × 0.30。",
                                "選取當作桌面的網格，按 N → Item 查看 Dimensions。")
    if (scene.objects.get(obj.name)!=obj or obj.type!="MESH" or obj.hide_get() or obj.hide_viewport):
        return ValidationResult(False, "桌面不在目前可見的練習場景。",
                                "目前指定物件：" + obj.name,
                                "在 Outliner 顯示桌面，或回「建立桌面」重新選取。")
    frame = _frame(obj)
    origin = obj.matrix_world.translation
    b = _bounds(obj,frame or WORLD,origin)
    if frame is None or b is None:
        return ValidationResult(False, "讓桌面保持水平，並確認它有實際網格面。", f"物件：{obj.name}",
                                "切到正視，確認桌面上方為世界 Z；水平轉動不會扣分。")
    z = origin.z + b.center[2]
    actual = f"{obj.name}　尺寸 {_report_dims(b)}，中心高度 Z {z:.2f}。"
    if not _slab(b):
        return ValidationResult(False, "目前選的物件還不是寬而薄的桌面。", actual,
                                "N → Item：長邊約 6、短邊約 3.2、厚度約 0.30，允許水平轉向。")
    if abs(z-2.15)>.80:
        return ValidationResult(False, "桌面形狀已接近，現在差高度。", actual,
                                "用 G Z 調整；建議桌面幾何的中心約 Z 2.15。")
    return ValidationResult(True, "找到桌面了。下一步要確認縮放，讓倒角保持一致。", actual, subject=obj)


def _scale(obj, root):
    scale = tuple(obj.matrix_world.to_3x3().col[i].length for i in range(3))
    local = tuple(obj.scale)
    if (not all(isclose(s,1,abs_tol=.02) for s in (*scale,*local))
            or obj.matrix_world.to_3x3().determinant() < 0):
        actual = "Scale " + ", ".join(f"{n:.2f}" for n in local) + "；有效縮放 " + ", ".join(f"{n:.2f}" for n in scale)
        return ValidationResult(False, "桌面的 Scale 還不是 1、1、1。", actual,
                                "選桌面，在物件模式 Ctrl + A → Scale。若仍不通過，檢查父物件縮放。")
    return ValidationResult(True, "桌面 Scale 已是 1、1、1。編輯模式成形也可以。", root.actual, subject=obj)


def _vertical_surface(obj, base, z, direction, depsgraph):
    """Ray-cast the visible mesh in world Z, including unapplied transforms."""
    matrix=obj.matrix_world
    inverse=matrix.inverted_safe()
    start=inverse @ (base + WORLD[2]*z)
    travel=(inverse.to_3x3() @ (WORLD[2]*direction*12))
    if travel.length < 1e-6:
        return None
    hit,position,_,_=obj.ray_cast(start,travel.normalized(),distance=travel.length,
                                 depsgraph=depsgraph)
    return (matrix @ position).z if hit else None


def _corner_contact(top,obj,frame,origin,target,b,graph):
    """Compare actual leg-top and tabletop underside at shared XY samples."""
    top_mesh=top.evaluated_get(graph)
    leg_mesh=obj.evaluated_get(graph)
    width,depth,_=b.dims
    x,y,_=b.center
    start_under=origin.z+min(target.lo[2],b.lo[2])-2
    start_over=origin.z+max(target.hi[2],b.hi[2])+2
    samples=[]
    for dx in (-.22,0,.22):
        for dy in (-.22,0,.22):
            base=origin+frame[0]*(x+dx*width)+frame[1]*(y+dy*depth)
            base.z=0
            underside=_vertical_surface(top_mesh,base,start_under,1,graph)
            tip=_vertical_surface(leg_mesh,base,start_over,-1,graph)
            if underside is not None and tip is not None:
                samples.append(underside-tip)
    touching=sum(-.10 <= g <= .06 for g in samples)
    actual=f"{obj.name}：實際接合點 {touching}／9"
    if samples:
        actual+=f"，有相對表面的位置落差 {min(samples):+.2f} 到 {max(samples):+.2f}"
    actual+="。"
    if not samples:
        return False,actual,"腳頂上方沒有測到桌面底面。從底視檢查是否落在孔洞，或把腳移到有實際桌面的角落。"
    if min(samples)<-.10:
        return False,actual,"負值代表腳穿進桌面。選腳調整 Location Z 或 Dimensions Z，再從側面確認接合。"
    if touching<2:
        return False,actual,"正值代表腳和桌面有空隙。從側面看，讓腳頂靠近實際桌底；不要只對齊外框。"
    return True,actual,""


def _legs(scene, top, needed, selected=None, depsgraph=None):
    frame=_frame(top)
    origin=top.matrix_world.translation
    target=_bounds(top,frame,origin)
    graph=depsgraph or bpy.context.evaluated_depsgraph_get()
    tx,ty,_=target.center
    w,d,_=target.dims
    accepted={}
    hints=[]
    shaped=0
    for obj in _mesh_objects(scene):
        if obj==top:
            continue
        b=_bounds(obj,frame,origin)
        if b is None:
            continue
        # Measure columns in their own lateral frame so rotating a square leg
        # 45 degrees does not falsely make it too wide.
        own=_bounds(obj,_frame(obj) or WORLD,obj.matrix_world.translation)
        lx,ly,h=own.dims
        if not (.12 <= lx <= .87 and .12 <= ly <= .87 and 1.25 <= h <= 2.65):
            continue
        x,y,_=b.center
        x-=tx; y-=ty
        # Ignore unrelated columns well outside the tabletop neighborhood.
        if abs(x) > .80*w or abs(y) > .80*d:
            continue
        shaped+=1
        gap=target.lo[2]-b.hi[2]
        ground=b.lo[2]+origin.z
        if not (.23*w <= abs(x) <= .51*w and .23*d <= abs(y) <= .51*d
                and b.lo[0]>=target.lo[0]-.075 and b.hi[0]<=target.hi[0]+.075
                and b.lo[1]>=target.lo[1]-.075 and b.hi[1]<=target.hi[1]+.075):
            hints.append((1, f"{obj.name}：相對桌面中心 X {x:+.2f}、Y {y:+.2f}。",
                          "先從頂視將腳移到桌面內的一個角，別放在中心或伸出桌緣。"))
        elif gap>.16 or gap<-.16:
            hints.append((0, f"{obj.name}：腳頂到桌面底的落差 {gap:+.2f}。",
                          "正值代表分離、負值代表穿入。調桌腳高度或位置，使落差接近 0。"))
        elif abs(ground)>.08:
            hints.append((0, f"{obj.name}：腳底高度 Z {ground:+.2f}。",
                          "請從側面確認腳底接近地面 Z 0。"))
        else:
            ok,actual,suggestion=_corner_contact(top,obj,frame,origin,target,b,graph)
            if not ok:
                hints.append((0,actual,suggestion))
                continue
            accepted[(1 if x>=0 else -1,1 if y>=0 else -1)] = obj
    count=len(accepted)
    if count>=needed:
        return ValidationResult(True, "找到符合位置與接合的桌腳。" if needed==1
                                else "四個不同角落都有接近桌面底部且落地的桌腳。",
                                f"目前 {count}／{needed} 個有效角落（取樣確認腳頂與桌底在同一位置）。",subject=top)
    missing="、".join(CORNER_LABELS[k] for k in CORNER_LABELS if k not in accepted)
    if hints:
        _,actual,suggestion=min(hints)
        return ValidationResult(False, f"有效角落 {count}／{needed}；缺：{missing}。", actual, suggestion)
    actual=f"桌面附近找到 {shaped} 條尺寸接近的腳。"
    if (needed==1 and selected is not None and selected!=top and selected.type=="MESH"
            and selected.data.polygons):
        own=_bounds(selected,_frame(selected) or WORLD,selected.matrix_world.translation)
        actual+=f"目前選取「{selected.name}」的尺寸：{_report_dims(own)}。"
        if (all(isclose(d,.35,abs_tol=.12) for d in own.dims[:2])
                and isclose(own.dims[2],4,abs_tol=.15) and isclose(selected.scale.z,2,abs_tol=.05)):
            return ValidationResult(False,"這條腳的 Scale Z 2 把預設高度 2 加倍成 4。",
                                    actual + f" Scale Z {selected.scale.z:.2f}。",
                                    "把 N → Item → Dimensions Z 改回 2.00；新方塊回到 Scale Z 1.00。另將 Location Z 設為 1.00。")
    return ValidationResult(False, f"有效角落 {count}／{needed}；缺：{missing}。",actual,
                            "先在 N → Item → Dimensions 輸入約 0.35 × 0.35 × 2，再用 Location 放到桌面內的角。參考例 (+2.60, +1.20, 1.00)。")


def _bevel(obj, depsgraph):
    mod=next((m for m in obj.modifiers if m.type=="BEVEL" and m.show_viewport and float(m.width)>.001),None)
    if mod is None:
        return ValidationResult(False,"桌面還沒看到啟用且有效的倒角。",
                                "需有顯示在視窗的 Bevel 修改器，Amount 大於 0。",
                                "看扳手與螢幕圖示；Amount 建議約 0.05。")
    if depsgraph is not None:
        # On this small learning block, processing must add real geometry.
        evaluated=obj.evaluated_get(depsgraph)
        mesh=evaluated.to_mesh()
        try:
            if mesh is None or len(mesh.vertices)<=len(obj.data.vertices):
                return ValidationResult(False,"Bevel 有設定，但實際可見網格沒有增加頂點。",
                                        f"Amount {mod.width:.3f}，Segments {mod.segments}。",
                                        "檢查作用範圍。初學可用 Affect Edges、Limit Method 選 None，再試小 Amount。")
        finally:
            if mesh is not None:
                evaluated.to_mesh_clear()
    return ValidationResult(True,"桌面保留啟用的倒角。", f"Amount {mod.width:.3f}，Segments {mod.segments}。",subject=obj)


def validate(scene, validator_name, *, active=None, locked=None, depsgraph=None):
    if validator_name=="workspace_ready":
        return ValidationResult(True,"教學場景已準備好。先轉視角，再做桌面。")
    # Only the first designation requires an active selection; older saves
    # without a designated target may discover an existing valid tabletop.
    top=_tabletop(scene,active if validator_name=="tabletop" else None,
                  None if validator_name=="tabletop" else locked)
    if validator_name=="tabletop" or not top.ok:
        return top
    obj=top.subject
    if validator_name=="tabletop_scale":
        return _scale(obj,top)
    if validator_name=="first_leg":
        return _legs(scene,obj,1,active,depsgraph)
    if validator_name=="four_legs":
        return _legs(scene,obj,4,depsgraph=depsgraph)
    if validator_name=="bevel":
        return _bevel(obj,depsgraph)
    if validator_name=="final_table":
        for step in (lambda:_scale(obj,top),lambda:_legs(scene,obj,4,depsgraph=depsgraph),lambda:_bevel(obj,depsgraph)):
            result=step()
            if not result.ok:
                return ValidationResult(False,"最後檢查：" + result.message,result.actual,result.suggestion)
        return ValidationResult(True,"完成：桌面、四腳接合、縮放、倒角都通過。再轉視角做自己的外觀檢查。",
                                "四個角落、桌面有效倒角。",subject=obj)
    return ValidationResult(False,"這個步驟缺少檢查規則，請回報此問題。")
