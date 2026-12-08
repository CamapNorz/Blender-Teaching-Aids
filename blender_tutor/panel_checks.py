"""Verify a functional through-hole and preserve editable provenance."""
from math import hypot

import bmesh
from mathutils.bvhtree import BVHTree

from .validators import ValidationResult

KEYS={"panel_block","panel_cutter","panel_difference","handoff_reference","handoff_duplicate","handoff_bake"}


def _no(t):
    return ValidationResult(False,t)


def _ok(t):
    return ValidationResult(True,t)


def _near(v,expected,tol=.025):
    return all(abs(a-b)<=tol for a,b in zip(v,expected))


def _closed(bm):
    return (len(bm.faces)>0 and all(v.link_faces for v in bm.verts)
            and all(e.is_manifold and e.is_contiguous for e in bm.edges))


def _bounds(bm):
    verts=[tuple(v.co) for v in bm.verts]
    return tuple(min((v[i] for v in verts),default=0) for i in range(3)),tuple(max((v[i] for v in verts),default=0) for i in range(3))


def _plate_geometry(bm):
    low,high=_bounds(bm)
    if not (_near(low,(-2,-1,-.15)) and _near(high,(2,1,.15))):
        return False
    if len(bm.verts)!=8 or len(bm.faces)!=6 or not _closed(bm):
        return False
    corners = {(v.co.x>0,v.co.y>0,v.co.z>0) for v in bm.verts
               if _near(tuple(abs(p) for p in v.co),(2,1,.15))}
    return len(corners)==8


def _is_plate(target):
    mesh=bmesh.new()
    try:
        mesh.from_mesh(target.data)
        return _near(target.scale,(1,1,1),.02) and _plate_geometry(mesh)
    finally:
        mesh.free()


def _cutter(panel,cutter):
    if cutter is None or cutter.type!="MESH" or cutter==panel:
        return False
    transform=panel.matrix_world.inverted_safe() @ cutter.matrix_world
    points=[transform @ v.co for v in cutter.data.vertices]
    if not (24<=len(points)<=256 and all(abs(hypot(p.x,p.y)-.4)<.033 for p in points)):
        return False
    below=[p for p in points if p.z<-.2]
    above=[p for p in points if p.z>.2]
    if len(below)<12 or len(above)<12 or len(below)+len(above)!=len(points):
        return False
    # Require a nearly level pair of rings, not just a random cloud with the same radius.
    return max(p.z for p in below)-min(p.z for p in below)<.035 and max(p.z for p in above)-min(p.z for p in above)<.035


def _hole(bm):
    low,high=_bounds(bm)
    if not (_near(low,(-2,-1,-.15)) and _near(high,(2,1,.15)) and _closed(bm)):
        return False
    # Euler characteristic zero plus one connected component matches a single through-hole.
    if len(bm.verts)-len(bm.edges)+len(bm.faces)!=0:
        return False
    first=next(iter(bm.faces))
    found={first}
    stack=[first]
    while stack:
        for edge in stack.pop().edges:
            for face in edge.link_faces:
                if face not in found:
                    found.add(face)
                    stack.append(face)
    if len(found)!=len(bm.faces) or not 2.225<bm.calc_volume(signed=True)<2.275:
        return False
    bv=BVHTree.FromBMesh(bm)
    # Probe actual empty clearance, not just visual appearance, from both sides.
    for direction in (-1,1):
        z=-2*direction
        for x,y in ((0,0),(.30,0),(-.30,0),(0,.30),(0,-.30)):
            if bv.ray_cast((x,y,z),(0,0,direction),4)[0] is not None:
                return False
        for x,y in ((.50,0),(-.50,0),(0,.50),(0,-.50),(1.5,.7)):
            if bv.ray_cast((x,y,z),(0,0,direction),4)[0] is None:
                return False
    return True


def _visible_boolean(target):
    mods=[m for m in target.modifiers if m.show_viewport]
    if len(mods)!=1 or mods[0].type!="BOOLEAN":
        return None
    m=mods[0]
    if m.operation!="DIFFERENCE" or m.solver!="EXACT" or m.operand_type!="OBJECT":
        return None
    return m


def _evaluate_hole(context,target):
    eval_obj=target.evaluated_get(context.evaluated_depsgraph_get())
    data=eval_obj.to_mesh()
    bm=bmesh.new()
    try:
        bm.from_mesh(data)
        return _hole(bm)
    finally:
        bm.free()
        eval_obj.to_mesh_clear()


def _source_status(context,origin):
    if not _is_plate(origin):
        return _no("面板原始網格應是規格 4 × 2 × 0.30、Scale 1 的封閉六面板。")
    mod=_visible_boolean(origin)
    if mod is None:
        return _no("原件需要啟用中的 Boolean：Difference、Exact、Object，不能先套用。")
    if mod.object is None or context.scene.objects.get(mod.object.name)!=mod.object or not _cutter(origin,mod.object):
        return _no("差集刀具應是中心半徑約 0.40、穿過上下板面的圓柱。請核對 Object 欄。")
    if not _evaluate_hole(context,origin):
        return _no("計算後沒有通過實際的通孔檢查；確認孔沒有被封住、被挖偏或穿到板外。")
    return _ok("面板已有一個真正貫穿兩面的圓孔，原始板與刀具仍可編輯。")


def check_panel(context,state,key):
    active=context.active_object
    origin=active if key=="handoff_reference" else state.target
    if origin is None or origin.type!="MESH" or context.scene.objects.get(origin.name)!=origin:
        return _no("找不到本課指定的面板。先回第一步指定網格。")
    if context.mode!="OBJECT":
        return _no("請先用 Tab 回物件模式，再按檢查。")
    if key=="panel_block":
        if active!=origin or not _is_plate(origin) or origin.modifiers:
            return _no("選回原板；基礎網格應是 4 × 2 × 0.30，Scale 1，不需修改器。")
        return _ok("原始薄板尺寸已正確，下一步準備切孔。")
    if key=="panel_cutter":
        if not _is_plate(origin) or not _cutter(origin,active):
            return _no("請選取置中的圓柱，半徑約 0.40，兩端都要超過板面。")
        return _ok("圓柱位置與半徑正確，能穿過板的兩面。")
    if key=="panel_difference" and active!=origin:
        return _no("請選回面板而不是圓柱，再按檢查。")
    ready=_source_status(context,origin)
    if not ready.ok or key in {"panel_difference","handoff_reference"}:
        return ready
    mod=_visible_boolean(origin)
    if active is None or active.type!="MESH" or active in (origin,mod.object):
        return _no("請選取獨立的工作副本，不要選原件或圓柱刀具。")
    if active.data==origin.data:
        return _no("副本與原件共用網格。用 Shift + D，而不是 Alt + D。")
    if key=="handoff_duplicate":
        copy_mod=_visible_boolean(active)
        if copy_mod is None or copy_mod.object!=mod.object or not _is_plate(active):
            return _no("副本應保留和原件相同的 live Boolean 和刀具；這步先不要套用。")
        if any(not _near(tuple(a),tuple(b),.015) for a,b in zip(active.matrix_world,origin.matrix_world)):
            return _no("副本先留在原位。Shift + D 後按 Esc，稍後套用差集再移走。")
        if not _evaluate_hole(context,active):
            return _no("副本的差集沒有保住原本通孔；比較位置和刀具設定。")
        return _ok("獨立副本就緒；下一步只套用副本的差集。")
    if active.modifiers:
        return _no("工作副本還有修改器。只在副本套用 Boolean，再移開。")
    if abs((origin.matrix_world.inverted_safe() @ active.matrix_world.translation).x)<4.06:
        return _no("副本和原件太接近。套用後把副本沿 X 移開約 5 單位。")
    if not _near(active.scale,(1,1,1),.02) or not _evaluate_hole(context,active):
        return _no("副本沒有保留封閉通孔或標準尺寸。先讓差集產生孔，套用之後再移開。")
    return _ok("交件網格通過：獨立、閉合、通孔存在；原件與可編輯差集也仍在。")
