"""Measure an actually chamfered upper rim and untreated lower mating face."""
from math import isfinite

import bmesh
from mathutils.bvhtree import BVHTree

from .controller_checks import _valid_body
from .output_checks import _transforms_clean
from .validators import ValidationResult

KEY="focused_lid_rim"


def _no(text,actual="",hint=""):
    return ValidationResult(False,text,actual,hint)


def _surface(mesh):
    if (mesh is None or not 8<=len(mesh.vertices)<=12000 or not 6<=len(mesh.polygons)<=12000
            or len(mesh.edges)>26000):
        return None
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if any(not isfinite(c) for v in bm.verts for c in v.co) or not _valid_body(bm):
            return None
        lo=tuple(min(v.co[i] for v in bm.verts) for i in range(3))
        hi=tuple(max(v.co[i] for v in bm.verts) for i in range(3))
        return lo,hi,BVHTree.FromBMesh(bm)
    finally:
        bm.free()


def _sides(lo,hi):
    for axis in (0,1):
        which=1-axis
        for sign in (-1,1):
            for f in (.25,.50,.75):
                point=[0.,0.]
                point[axis]=(hi if sign>0 else lo)[axis]
                point[which]=lo[which]+f*(hi[which]-lo[which])
                yield point,axis,sign


def _ray(tree,x,y,z,side):
    hit,n,_,_=tree.ray_cast((x,y,z+side*1.5),(0,0,-side),3)
    return (hit.z,n) if hit is not None else None


def _side_ray(tree,probe,inset,z,side):
    point,axis,sign=probe
    xy=list(point); xy[axis]-=sign*inset
    return _ray(tree,*xy,z,side)


def _plane(ray,z,side,tol=.013):
    return bool(ray and abs(ray[0]-z)<=tol and ray[1].z*side>=.97)


def check_focused_rim(context):
    obj=context.active_object
    if context.mode!="OBJECT" or obj is None or obj.type!="MESH":
        return _no("請回物件模式並選取練習用的矩形蓋。")
    if not _transforms_clean(obj,require_rotation=False):
        return _no("先把蓋子的 Scale 套用到網格；不要用非等比物件縮放假裝調整倒角寬度。",
                   hint="物件模式 Ctrl+A → Scale（套用縮放）；實際尺寸不變，Scale 回到 1。")
    live=[m for m in obj.modifiers if m.show_viewport]
    if not any(m.type=="BEVEL" for m in live) or any(m.type not in {"BEVEL","WEIGHTED_NORMAL","TRIANGULATE"} for m in live):
        return _no("保留啟用的 Bevel（倒角）修改器；這題不驗收把倒角 Apply 到基礎網格的版本。")
    base=_surface(obj.data)
    ev=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        final=_surface(mesh)
    finally:
        ev.to_mesh_clear()
    if not base or not final:
        return _no("基礎和結果都要是單一、方向一致的封閉網格。先檢查孔洞、重面與游離邊。")
    lo,hi,tree=final
    base_lo,base_hi,source=base
    dims=tuple(b-a for a,b in zip(lo,hi))
    if (not (3<=dims[0]<=6 and 2<=dims[1]<=4.5 and .42<=dims[2]<=1.2)
            or max(abs(a-b) for a,b in zip(lo+hi,base_lo+base_hi))>.035):
        return _no("局部 XYZ 外框不符小蓋子範圍，或倒角把外框切掉太多。",
                   f"實測 XYZ {dims[0]:.2f} × {dims[1]:.2f} × {dims[2]:.2f}。",
                   "以 4 × 3 × 0.7 的方塊為起點，朝局部 +Z 的面是上蓋。")
    sides=list(_sides(lo,hi))
    corners=[(x,y) for x in (lo[0]+.023,hi[0]-.023) for y in (lo[1]+.023,hi[1]-.023)]
    bottom_probes=[_side_ray(tree,p,.023,lo[2],-1) for p in sides]+[_ray(tree,x,y,lo[2],-1) for x,y in corners]
    if not all(_plane(test,lo[2],-1) for test in bottom_probes):
        errors=[(test[0]-lo[2]) for test in bottom_probes if test]
        return _no("下緣或角落被倒圓、縮進或缺角，接合底面不再完整。",
                   f"底緣抽查：最多抬離底面 {max(errors):.3f}。" if errors else "",
                   "只為上緣四邊給權重，避免 Angle 或全邊倒角把下緣一起削掉。從底部斜著查看四角。")
    cx,cy=( (a+b)*.5 for a,b in zip(lo[:2],hi[:2]) )
    if not (_plane(_ray(tree,cx,cy,hi[2],1),hi[2],1) and _plane(_ray(tree,cx,cy,lo[2],-1),lo[2],-1)):
        return _no("蓋子中央應保有平的上下表面。這一課只處理上緣，不做挖槽。")
    widths=[]
    for p in sides:
        if not _plane(_side_ray(source,p,.026,base_hi[2],1),base_hi[2],1):
            return _no("基礎上緣不是清楚的未倒角外框；須保留原始銳邊，讓即時修改器形成斜面。")
        inner=_side_ray(tree,p,.024,hi[2],1)
        outer=_side_ray(tree,p,.24,hi[2],1)
        if (not inner or not .009<=hi[2]-inner[0]<=.21 or inner[1].z<.12 or inner[1][p[1]]*p[2]<.15
                or not _plane(outer,hi[2],1)):
            return _no("上緣至少有一段沒有形成適當的斜面：可能沒倒角、太小或把上蓋切太深。",
                       f"靠外 0.024 處的高度差：{hi[2]-inner[0]:.3f}。" if inner else "",
                       "比對頂面四邊；Bevel Amount 先試 0.10，Segments 用 2–3 比較容易看。")
        width=next((d for d in (.040,.060,.080,.100,.120,.150,.180,.215,.240)
                    if _plane(_side_ray(tree,p,d,hi[2],1),hi[2],1,.004)),.24)
        widths.append(width)
    if max(widths)>min(widths)*2.1+.02:
        return _no("四邊的轉折寬度差距太大。",f"抽樣約 {min(widths):.2f}–{max(widths):.2f}。")
    return ValidationResult(True,f"上緣四邊有局部倒角（抽樣寬約 {min(widths):.2f}–{max(widths):.2f}）；底面四邊與四角仍平直。")
