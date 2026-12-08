"""Inspect live instances on a curved base without modifying the node graph."""
from math import isfinite

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .nodes_checks import _active_geometry, _module
from .railing_checks import _control
from .validators import ValidationResult

KEYS={"scatter_first","scatter_seed"}


def _no(text,actual="",hint=""):
    return ValidationResult(False,text,actual,hint)


def _read_base(obj):
    mesh=obj.data
    if not 16<=len(mesh.vertices)<=12000 or not 12<=len(mesh.polygons)<=12000:
        return None
    verts=[v.co.copy() for v in mesh.vertices]
    if any(not isfinite(a) for v in verts for a in v):
        return None
    size=max(max(v[axis] for v in verts)-min(v[axis] for v in verts) for axis in range(3))
    if not 1.5<=size<=8:
        return None
    return BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in mesh.polygons]),size


def _mount(mesh):
    if not mesh or not 6<=len(mesh.vertices)<=256 or len(mesh.polygons)<5:
        return None
    vs=[v.co for v in mesh.vertices]
    if any(not isfinite(a) for v in vs for a in v):
        return None
    height=max(v.z for v in vs)
    radius=max(v.xy.length for v in vs)
    if not .11<=height<=.55 or not .035<=radius<=.25 or min(v.z for v in vs)<-.025 or min(v.z for v in vs)>.04:
        return None
    return height,radius


def check_scatter(context,state,key):
    obj=context.active_object
    first=key=="scatter_first"
    if context.mode!="OBJECT" or obj is None or obj.type!="MESH":
        return _no("回物件模式並選擇有幾何節點的曲面物件。")
    mod=_module(obj)
    if not mod:
        return _no("保留一個啟用的 Geometry Nodes 修改器，不要套用。")
    if not first and (state.target!=obj or state.scatter_tree!=mod.node_group or not state.scatter_positions):
        return _no("請用第一步通過的同一件曲面與節點群組；找不到基準時回第一步。")
    density=_control(mod,{"density","密度"},"NodeSocketFloat")
    seed=_control(mod,{"seed","種子"},"NodeSocketInt")
    if (not isinstance(density,(float,int)) or not isfinite(density) or density<=0
            or not isinstance(seed,int)):
        return _no("修改器要有已接入輸出的 Density（浮點數）與 Seed（整數）。",
                   hint="把 Distribute Points on Faces 的 Density、Seed 拉線到 Group Input 的空插槽。")
    base=_read_base(obj)
    if base is None:
        return _no("底件要是小型、清楚彎曲的可編輯網格（局部最大尺寸 1.5–8，最多 1.2 萬面）。",
                   hint="可從預設 UV Sphere 開始；如果縮放，盡量在編輯模式調整。")
    surface,size=base
    geo=_active_geometry(context,obj)
    cloud=geo.instances_pointcloud()
    count=len(cloud.points) if cloud else 0
    if not 12<=count<=180:
        return _no("需要 12–180 顆可單獨辨識的即時實例。",
                   f"目前 {count} 顆。", "調整 Density，不要先 Realize 或 Apply。")
    refs=geo.instance_references()
    matrices=cloud.attributes.get("instance_transform")
    indices=cloud.attributes.get(".reference_index")
    if not matrices or not indices or len(matrices.data)!=count or len(indices.data)!=count:
        return _no("缺少有效的即時實例變換資訊。")
    normal_samples=[]
    anchors=[]
    mount={}
    for index,entry in enumerate(indices.data):
        r=entry.value
        if not 0<=r<len(refs):
            return _no("實例來源不完整。")
        if r not in mount:
            ref=refs[r]
            mount[r]=_mount(getattr(ref,"mesh",None))
        if mount[r] is None:
            return _no("來源記號要從原點沿局部 +Z 長出，底貼 Z=0。",
                       hint="例如 Geometry Nodes Cube 尺寸 .10 × .10 × .28，再用 Transform Geometry 沿 Z +.14。")
        height,radius=mount[r]
        matrix=matrices.data[index].value
        basepoint=matrix.translation  # on 5.2, synthetic cloud Point.co can be invalid.
        axis=matrix.to_3x3() @ Vector((0,0,1))
        bases=matrix.to_3x3()
        if (any(not isfinite(x) for v in (basepoint,axis) for x in v) or not .09<=axis.length*height<=.62
                or not .022<=radius*max(bases.col[0].length,bases.col[1].length)<=.27):
            return _no("有實例過扁、太大或軸向無效。")
        hit,normal,_,distance=surface.find_nearest(basepoint)
        if hit is None or distance>max(.035,size*.015):
            return _no("有實例底部飄離曲面或埋入底件。",
                       f"第 {index+1} 顆到原曲面的距離 {distance:.3f}。" if hit is not None else "",
                       "把散布點直接接 Instance on Points；不要整批平移來補原點，改記號本身的底。")
        dot=axis.normalized().dot(normal)
        if dot<.90:
            return _no("有實例仍直立、倒插，或沒有沿曲面外法線。",
                       f"第 {index+1} 顆的局部 +Z 對外法線：點積 {dot:+.2f}，應至少 0.90。",
                       "把 Distribute Points on Faces 的 Rotation 接到 Instance on Points 的 Rotation，或自行把局部 Z 對齊 Normal。")
        normal_samples.append(normal)
        anchors.append(basepoint.copy())
    if min(a.dot(b) for a in normal_samples for b in normal_samples)>.65:
        return _no("記號都集中在近乎一個平面；請讓它們分布在具有不同朝向的曲面上。")
    # Quantized local positions prevent tiny floating-point changes from looking
    # like a fresh seed. Compare spatial tolerance instead of exact bin equality.
    bins=sorted({tuple(round(x/.055) for x in p) for p in anchors})
    if len(bins)<count*.70:
        return _no("太多實例堆在同一位置；請散布而不是重疊堆疊。")
    if not first:
        if seed==state.scatter_seed or abs(density-state.scatter_density)>max(1e-5,abs(density)*1e-6):
            return _no("第二步只改 Seed，Density 保持第一步的數值。",
                       f"起始 Density {state.scatter_density:.3g}、Seed {state.scatter_seed}；現在 {density:.3g}、{seed}。")
        try:
            tokens=state.scatter_positions.split(";")
            old=[tuple(map(int,t.split(","))) for t in tokens] if len(tokens)<=180 else ()
        except ValueError:
            old=()
        if not old or any(len(p)!=3 for p in old):
            return _no("上一步的散布記錄無法讀取；請回第一步重新檢查。")
        overlap=sum(any(sum((a-b)**2 for a,b in zip(v,w))<=4 for w in old) for v in bins)
        if overlap/max(1,len(bins))>.66:
            return _no("Seed 改了，但大多放置位置仍相同。",
                       f"仍貼近舊位置的記號 {overlap}/{len(bins)}。", "確認 Seed 真的控制散布，而不是接到無關節點。")
    serialized=";".join(",".join(map(str,p)) for p in bins)
    return ValidationResult(True,f"{count} 顆底部貼合且朝外。Density {density:.3g}、Seed {seed}。"+
                            ("保留這份 Density 並換一個 Seed。" if first else "位置已重新散布。"),
                            subject=obj,payload=(mod.node_group,seed,density,serialized))
