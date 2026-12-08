"""Read-measure a small editable controller and its portable collection."""
from math import isfinite

import bmesh
from mathutils.bvhtree import BVHTree

from .uv_checks import _area
from .validators import ValidationResult

KEYS={"control_panel_build","control_panel_handoff"}
_SAFE_MODS={"BEVEL","SUBSURF","SOLIDIFY","MIRROR","TRIANGULATE","WEIGHTED_NORMAL","EDGE_SPLIT","WELD","DECIMATE"}


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _valid_body(bm):
    if (any(not v.link_faces for v in bm.verts) or any(not e.is_manifold or not e.is_contiguous for e in bm.edges)
            or any(f.calc_area()<1e-8 for f in bm.faces) or bm.calc_volume(signed=True)<=1e-7):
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


def _hull(points):
    p=sorted(set((round(v.x,5),round(v.y,5)) for v in points))
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def build(order):
        out=[]
        for q in order:
            while len(out)>=2 and cross(out[-2],out[-1],q)<=1e-8:
                out.pop()
            out.append(q)
        return out[:-1]
    return build(p)+build(reversed(p))


def _measure(context,obj,deck=False):
    ev=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=ev.data
    if not mesh or not 8<=len(mesh.vertices)<=5000 or not 6<=len(mesh.polygons)<=5000 or len(mesh.edges)>14000:
        return None
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if not _valid_body(bm):
            return None
        world=ev.matrix_world
        for v in bm.verts:
            v.co=world @ v.co
        points=[v.co for v in bm.verts]
        if any(not isfinite(a) for p in points for a in p):
            return None
        lo=tuple(min(p[i] for p in points) for i in range(3))
        hi=tuple(max(p[i] for p in points) for i in range(3))
        dims=tuple(b-a for a,b in zip(lo,hi))
        if min(dims)<.05:
            return None
        if deck:
            return lo,hi,dims,BVHTree.FromBMesh(bm)
        hull=_hull(points)
        return lo,hi,dims,(len(hull),abs(_area(hull))/(dims[0]*dims[1]))
    finally:
        bm.free()


def _control_type(info):
    d=info[2]
    edges,fill=info[3]
    if not (.38<=d[0]<=1.55 and .38<=d[1]<=1.55 and .15<=d[2]<=.68):
        return ""
    if edges>=8 and max(d[:2])/min(d[:2])<=1.28 and .68<=fill<=.87:
        return "dial"
    if fill>=.88:
        return "pad"
    return ""


def _seat(shell,control):
    lo,hi,_,bvh=shell
    cl,ch,dim,_=control
    min_margin=min(cl[0]-lo[0],cl[1]-lo[1],hi[0]-ch[0],hi[1]-ch[1])
    if min_margin<.12:
        return _no("有控制件靠邊太近或超出殼的上蓋。",
                   f"最小外框邊距 {min_margin:.2f}；至少 0.12。")
    x,y=((a+b)*.5 for a,b in zip(cl[:2],ch[:2]))
    samples=((x,y),(x+dim[0]*.27,y),(x-dim[0]*.27,y),(x,y+dim[1]*.27),(x,y-dim[1]*.27))
    heights=[]
    for qx,qy in samples:
        hit,normal,_,_=bvh.ray_cast((qx,qy,hi[2]+.8),(0,0,-1),hi[2]-lo[2]+1.6)
        if hit is None or normal.z<.58:
            return _no("控制件下方沒有可承托的外殼上蓋。")
        heights.append(hit.z)
    z=sum(heights)/len(heights)
    if cl[2]-max(heights)>.075 or cl[2]-min(heights)<-.14 or ch[2]-max(heights)<.12:
        return _no("有控制件浮在外殼上方，埋太深或露出的高度不足。",
                   f"控制件底相對上蓋 {cl[2]-z:+.2f}、最高露出約 {ch[2]-max(heights):.2f}。",
                   "上蓋即朝 +Z 的操作面。從側視讓底部貼近上蓋，至少露出約 0.12。")
    return None


def _local(id):
    return id is not None and not id.library and not id.override_library


def _portable(obj,group):
    if (not _local(obj) or not _local(obj.data) or obj.constraints or obj.animation_data or obj.data.animation_data
            or obj.parent is not None and obj.parent not in group):
        return False
    for m in obj.modifiers:
        if m.type not in _SAFE_MODS or (m.type=="MIRROR" and m.mirror_object and m.mirror_object not in group):
            return False
    for slot in obj.material_slots:
        mat=slot.material
        if mat is None:
            continue
        if not _local(mat) or mat.animation_data:
            return False
        if mat.node_tree:
            nodes=mat.node_tree.nodes
            if len(nodes)>64 or mat.node_tree.animation_data:
                return False
            for node in nodes:
                if node.type=="GROUP" or node.type=="TEX_IES" and node.mode=="EXTERNAL" or node.type=="SCRIPT":
                    return False
                image=getattr(node,"image",None)
                if image is not None and (not _local(image) or
                        image.source not in {"GENERATED","FILE"} or image.source=="FILE" and not image.packed_files):
                    return False
    return True


def check_controller(context,state,key):
    first=key=="control_panel_build"
    shell=context.active_object
    if context.mode!="OBJECT" or not shell or shell.type!="MESH" or (not first and shell!=state.target):
        return _no("回物件模式，選外殼為作用中物件，再檢查。")
    if first:
        selected=context.selected_objects
        if len(selected)!=3 or shell not in selected or any(o.type!="MESH" for o in selected):
            return _no("請只選外殼、圓旋鈕和矩形按鍵，外殼最後選。")
        candidates=tuple(o for o in selected if o!=shell)
    else:
        candidates=(state.practice_target,state.panel_button)
        if any(not o or context.scene.objects.get(o.name)!=o for o in candidates):
            return _no("找不到第一步的控制件。請選原來三件或回第一步重新指定。")
    if len({o.data for o in (shell,*candidates)})!=3:
        return _no("三件應分別使用獨立網格，不要把一個形狀用 Alt + D 連結複製。")
    a=_measure(context,shell,deck=True)
    if not a:
        return _no("外殼應是一片封閉、法線一致且保持可編輯的網格，不能是平面或漂浮碎片。")
    x,y,z=a[2]
    if not (3.5<=x<=5.5 and 2.1<=y<=3.4 and .35<=z<=.90):
        return _no("外殼不符桌上小控制器的外框範圍。",
                   f"目前約 {x:.2f} × {y:.2f} × {z:.2f}；目標 X 3.5–5.5、Y 2.1–3.4、Z 0.35–0.90。")
    infos=[_measure(context,o) for o in candidates]
    if any(not b for b in infos):
        return _no("圓旋鈕和按鍵都要是可選取的、各自封閉且有厚度的模型。")
    types=[_control_type(b) for b in infos]
    if set(types)!={"dial","pad"}:
        return _no("兩個控制件的輪廓不夠容易區分；需要圓旋鈕和較方正的按鍵。",
                   suggestion="尺寸可以自己定（約 0.38–1.55 寬深），旋鈕用圓或多邊圓，按鍵沿外殼軸保留矩形。")
    for b in infos:
        failure=_seat(a,b)
        if failure:
            return failure
    first_box,second_box=infos
    gap=max(max(first_box[0][i]-second_box[1][i],second_box[0][i]-first_box[1][i]) for i in (0,1))
    if gap<.12:
        return _no("兩個控制件太近或互相穿插。",
                   f"沿水平軸的可辨間隙約 {gap:.2f}；至少 0.12。",
                   "從頂視移開其中一件，保留按壓／旋轉的空間與可讀性。")
    dial=candidates[types.index("dial")]
    pad=candidates[types.index("pad")]
    if first:
        return ValidationResult(True,f"封閉外殼就緒；圓旋鈕和按鍵都貼近上蓋、彼此相隔 {gap:.2f}。",
                                subject=shell,payload=(dial,pad))
    group={shell,dial,pad}
    reachable=context.scene.collection.children_recursive
    bundles=[c for c in shell.users_collection if c in reachable and set(c.objects)==group and not c.children and _local(c)]
    if not bundles:
        return _no("請把三件模型放進一個本場景的獨立交件集合，集合內只有這三件。",
                   suggestion="選三件 → M → New Collection。不要把燈光、相機或其他練習模型搬進去。")
    if any(not _portable(o,group) for o in group):
        return _no("交件集合仍有外部依賴，或含本題未支援的動態來源。",
                   suggestion="三件都應是本機網格；保留簡單修改器與材質。若有單張貼圖需 Pack；勿依賴集合外的父物件／刀具。")
    return ValidationResult(True,"可攜集合就緒：三件本機可編輯網格、無本題的外部依賴。請自己另存 .blend，再測試 Append 和目視效果。")
