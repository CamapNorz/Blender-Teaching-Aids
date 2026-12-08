"""Read two learner-selected parameter settings of a live modular railing."""
from math import isfinite

from .nodes_checks import _active_geometry, _module, _output
from .radial_checks import _parts
from .validators import ValidationResult

KEYS={"railing_first","railing_second"}
CONFIG={"railing_first":(6,.8),"railing_second":(9,.6)}
CONTROL=({"count","數量"}, {"spacing","間距"})


def _no(message, actual="", suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _reachable(tree,item):
    out=_output(tree)
    if not out:
        return False
    links=[l for l in tree.links if l.is_valid and not l.is_muted]
    nodes=[l.to_node for l in links if l.from_node.bl_idname=="NodeGroupInput"
           and l.from_socket.identifier==item.identifier]
    visited=set()
    while nodes:
        node=nodes.pop()
        if node==out:
            return True
        if node in visited or node.mute:
            continue
        visited.add(node)
        nodes.extend(l.to_node for l in links if l.from_node==node)
    return False


def _control(mod,names,socket_type):
    sockets=[i for i in mod.node_group.interface.items_tree if i.item_type=="SOCKET"
             and i.in_out=="INPUT" and i.name.strip().casefold() in names
             and i.socket_type==socket_type]
    if len(sockets)!=1 or not _reachable(mod.node_group,sockets[0]):
        return None
    item=sockets[0]
    if hasattr(mod,"properties"):
        slot=getattr(mod.properties.inputs,item.identifier,None)
        return slot.value if slot is not None and slot.type=="VALUE" else None
    if mod.get(item.identifier+"_use_attribute",False):
        return None
    return mod.get(item.identifier,item.default_value)


def _bounds(points):
    points=tuple(points)
    if len(points)<8 or any(not isfinite(a) for p in points for a in p):
        return None
    return tuple(min(p[i] for p in points) for i in range(3)),tuple(max(p[i] for p in points) for i in range(3))


def _output_parts(context,obj):
    geo=_active_geometry(context,obj)
    if geo.curves or geo.pointcloud or geo.volume or geo.grease_pencil:
        return None
    instances=geo.instances_pointcloud()
    mesh=geo.mesh
    if instances and len(instances.points):
        if len(instances.points)>20 or (mesh and len(mesh.vertices)):
            return None
        refs=geo.instance_references()
        tx=instances.attributes.get("instance_transform")
        indices=instances.attributes.get(".reference_index")
        if not tx or not indices or len(tx.data)!=len(instances.points) or len(indices.data)!=len(tx.data):
            return None
        result=[]
        for i,index in enumerate(indices.data):
            if not 0<=index.value<len(refs):
                return None
            ref=refs[index.value]
            if not hasattr(ref,"mesh") or not ref.mesh or not 8<=len(ref.mesh.vertices)<=128:
                return None
            # Each module must be one genuine mesh component, not a bounding-box decoy.
            parts=_parts(ref.mesh)
            if not parts or len(parts)!=1:
                return None
            mat=tx.data[i].value
            result.append(_bounds(mat @ v.co for v in ref.mesh.vertices))
        return result
    if mesh and 8<=len(mesh.vertices)<=2560:
        return [_bounds(part) for part in (_parts(mesh) or ())]
    return None


def check_railing(context,state,key):
    obj=context.active_object
    first=key=="railing_first"
    if context.mode!="OBJECT" or not obj or obj.type!="MESH" or (not first and obj!=state.target):
        return _no("回物件模式並選取本課的幾何節點欄杆。")
    mod=_module(obj)
    if not mod:
        return _no("保留一個啟用的 Geometry Nodes 修改器及可編輯節點群組；不要套用。")
    if not first and state.railing_tree!=mod.node_group:
        return _no("第二步仍要使用第一步通過的欄杆和節點群組；只改扳手的輸入。")
    n,gap=CONFIG[key]
    count=_control(mod,CONTROL[0],"NodeSocketInt")
    spacing=_control(mod,CONTROL[1],"NodeSocketFloat")
    if count is None or spacing is None:
        return _no("找不到已接入輸出的數量或間距控制。",
                   suggestion="建立整數 Count（數量）與浮點 Spacing（間距）；Count 接 Mesh Line，Spacing 接 Combine XYZ 的 X。")
    if count!=n or not isinstance(spacing,(float,int)) or abs(spacing-gap)>.005:
        return _no(f"這一步在修改器設 Count {n}、Spacing {gap:.2f}。",
                   f"目前數量 {count}、間距 {spacing}。")
    parts=_output_parts(context,obj)
    if not parts or len(parts)!=n or any(not p for p in parts):
        return _no("實際輸出的柱數不對，或有多餘幾何。",
                   f"量到 {len(parts) if parts else 0} 個分離網格；此設定需要 {n} 根。",
                   "確認 Count 真的連到 Mesh Line、每點只生成一根柱，並移除多餘底網格。")
    parts.sort(key=lambda p:p[0][0]+p[1][0])
    xs=[(lo[0]+hi[0])*.5 for lo,hi in parts]
    gaps=[b-a for a,b in zip(xs,xs[1:])]
    if any(abs(d-gap)>.014 for d in gaps):
        return _no("實際 X 間距沒有跟著修改器的 Spacing 變化。",
                   f"最小–最大中心距 {min(gaps):.2f}–{max(gaps):.2f}；應為 {gap:.2f}。",
                   "Spacing 接到 Offset 的 X；不要接入 Start Location 或柱寬。")
    for i,(lo,hi) in enumerate(parts):
        w,d,h=(b-a for a,b in zip(lo,hi))
        if not .12<=w<=.32 or not .12<=d<=.32 or abs((lo[1]+hi[1])*.5)>.04:
            return _no("所有柱應沿 X 單排，Y 置中且柱寬保留約 0.12–0.32。")
        if abs(lo[2])>.025:
            return _no("柱底沒有全部對齊本體 Z = 0。",
                       f"第 {i+1} 根底部 Z = {lo[2]:+.2f}。",
                       "先把來源立方體抬高半個高度再實例化，讓縮放以平底為基準。")
        target=1.0 if i%2==0 else 1.5
        if abs(h-target)>.075:
            return _no("高度應是短、高、短、高，左端第一根（Index 0）為短。",
                       f"第 {i+1} 根高 {h:.2f}；這根應約 {target:.2f}。",
                       "Index → Modulo 2 → Multiply Add（× 0.5、+ 1）→ Z 縮放。")
    span=xs[-1]-xs[0]
    return ValidationResult(True,f"{n} 根交替欄柱通過，中心距 {gap:.2f}，首尾中心跨度 {span:.2f}。",
                            subject=obj,payload=(mod.node_group,))
