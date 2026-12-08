"""Non-destructive canopy exercise: a flat grid, a cage, and a measured arch."""

from math import isfinite

from .validators import ValidationResult

LATTICE_KEYS={"lattice_grid","lattice_arch"}
LIMIT=6000


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


def _grid(mesh):
    if len(mesh.vertices)>LIMIT or len(mesh.polygons)>LIMIT:
        return _no("練習網格太密。","","不用高階細分；先用一片規則低密度格。"),None
    if not mesh.vertices or not mesh.polygons:
        return _no("找不到可編輯的板網格。","","先新增 Plane 並細分，不要用空物件。"),None
    positions=tuple(tuple(v.co) for v in mesh.vertices)
    if not all(isfinite(a) for p in positions for a in p):
        return _no("板面含有不正常的座標。"),None
    z_min,z_max=min(p[2] for p in positions),max(p[2] for p in positions)
    if max(abs(z_min),abs(z_max))>.022:
        return _no("基礎板應保持原本的平面，不要把彎曲套用到原網格。",
                   f"基礎頂點局部 Z：{z_min:+.2f} 到 {z_max:+.2f}。",
                   "編輯模式應仍能看到局部 Z 0 的網格。把彎曲留給 Lattice 修改器。"),None
    nodes={(round(x,4),round(y,4)):i for i,(x,y,z) in enumerate(positions)}
    xs=sorted({x for x,_ in nodes})
    ys=sorted({y for _,y in nodes})
    x_span,y_span=xs[-1]-xs[0],ys[-1]-ys[0]
    actual=f"沿 X {len(xs)-1} 段，沿 Y {len(ys)-1} 段；寬 {x_span:.2f}、深 {y_span:.2f}。"
    if (not 7<=len(xs)-1<=48 or not 1<=len(ys)-1<=32 or
            min(x_span,y_span)<.1 or not 2<=x_span/y_span<=5.5):
        return _no("請做沿 X 較長的薄片，彎曲方向至少分 7 段。",actual,
                   "Plane → 編輯模式 S X 3（寬 6、深 2）→ Subdivide，F9 把 Number of Cuts 設 7。分段是為了讓弧有足夠的點，不必高面數。"),None
    if len(nodes)!=len(positions) or len(nodes)!=len(xs)*len(ys):
        return _no("這張平面不是一個連續的矩形格。",actual,
                   "保留每一排接點，不要分離重疊的頂點或做缺口。"),None
    strips=tuple(tuple(nodes[(x,y)] for y in ys) for x in xs)
    expected={}
    for xi,(a,b) in enumerate(zip(strips,strips[1:])):
        dx=xs[xi+1]-xs[xi]
        for yi,(a0,a1,b0,b1) in enumerate(zip(a,a[1:],b,b[1:])):
            expected[frozenset((a0,a1,b1,b0))]=dx*(ys[yi+1]-ys[yi])
    for f in mesh.polygons:
        target=expected.pop(frozenset(f.vertices),None)
        if len(f.vertices)!=4 or target is None or abs(target-f.area)>max(1e-5,.025*target):
            return _no("格線缺面、面有重疊，或四角沒有依序接好。",actual,
                       "用同一張完整的 Plane 細分；讓相鄰四邊面共用同一條邊。"),None
    if expected or max(b-a for a,b in zip(xs,xs[1:]))>.29*x_span:
        return _no("有缺面，或有一段特別大而容易折出尖角。",actual,
                   "保留完整面。沿 X 至少 7 段，盡量平均分，避免全部細分集中在同一端。"),None
    return None,(actual,positions,strips,x_span,y_span)


def _cage(context,obj):
    mods=[m for m in obj.modifiers if m.type=="LATTICE" and m.show_viewport]
    if len(mods)!=1 or mods[0].object is None:
        return _no("板件需要一個啟用的 Lattice 修改器，並指定實際晶格。","","扳手 → Add Modifier → Deform（變形）→ Lattice（晶格）。在 Object 欄用滴管選晶格，保留螢幕圖示開啟。"),None
    cage=mods[0].object
    if cage.type!="LATTICE" or context.scene.objects.get(cage.name)!=cage:
        return _no("修改器指向的晶格不在目前場景。","","請指定包住這片板的晶格物件。"),None
    data=cage.data
    counts=(data.points_u,data.points_v,data.points_w)
    if not 4<=counts[0]<=12 or len(data.points)>512:
        return _no("這堂需要沿長邊有幾列可控制的晶格點。",f"晶格 U／V／W：{counts[0]}／{counts[1]}／{counts[2]}。",
                   "選晶格 → 晶格資料屬性 → Resolution（解析度）：U 5、V 2、W 2。修改器本身的欄位不是晶格解析度。"),None
    if abs(cage.matrix_world.to_3x3().determinant())<1e-6:
        return _no("晶格被壓扁，不能包住板件。","","物件模式把晶格 Z 高度維持非零；不要把晶格用編輯模式壓平成板。"),None
    object_to_cage=cage.matrix_world.inverted() @ obj.matrix_world
    rest=list(zip(*(p.co for p in data.points)))
    bounds=tuple((min(c),max(c)) for c in rest)
    axes=tuple(tuple(v) for v in object_to_cage.to_3x3().col)
    if abs(axes[0][0])<max(abs(axes[0][1]),abs(axes[0][2])):
        return _no("晶格的 U 軸沒有沿板的長邊。",
                   "板件本地 X 對到晶格的另一條方向。",
                   "新晶格先不要旋轉。讓晶格 U 沿板的長邊；只抬中央那一列控制點。"),None
    return None,(object_to_cage,bounds)


def _arch(context,obj,data,cage):
    from mathutils import Vector
    actual,positions,strips,x_span,y_span=data
    matrix,bounds=cage
    for source in positions:
        point=matrix @ Vector(source)
        if any(v<a-.08*(b-a) or v>b+.08*(b-a) for v,(a,b) in zip(point,bounds)):
            return _no("有板件頂點在晶格的原始範圍外。",actual,
                       "從正視加頂視確認晶格包住長、深、高。要調位置和外框，用晶格物件模式；不要拖一個控制點來搬整個晶格。")
    evaluation=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluation.to_mesh()
    try:
        if (mesh is None or len(mesh.vertices)!=len(positions) or
                len(mesh.polygons)!=len(obj.data.polygons)):
            return _no("視窗網格的格線數量變了，無法與原板逐列比對。",actual,
                       "這堂只讓晶格改變位置。先關掉其他會新增／刪除面數的修改器，再重新檢查。")
        rows=[]
        max_twist=0
        for strip in strips:
            points=tuple(mesh.vertices[i].co for i in strip)
            if not all(isfinite(a) for p in points for a in p):
                return _no("視窗形狀有不能比較的數值。","","先還原異常的晶格變換。")
            width=abs(points[-1].y-points[0].y)
            if abs(width-y_span)>.14*y_span or max(p.x for p in points)-min(p.x for p in points)>.045*x_span:
                return _no("板面被拉扭或主要變形沒有沿 X。",f"一排深度 {width:.2f}，原深 {y_span:.2f}。",
                           "在正視只沿 Z 抬控制點。若不小心拖到 X／Y，用 Ctrl + Z，再用 G → Z。")
            twist=max(p.z for p in points)-min(p.z for p in points)
            max_twist=max(max_twist,twist)
            rows.append((sum(p.x for p in points)/len(points),sum(p.z for p in points)/len(points)))
        if max_twist>.033*x_span:
            return _no("板件同一排的近端和遠端高度不一致。",f"沿 Y 的單排最大高低差 {max_twist:.2f} BU。",
                       "選整列（含前後、上下）一起抬。用 Front（正視）加 X-Ray（透視選取），框選中央那一列。")
        x0,z0=rows[0]
        x1,z1=rows[-1]
        length=x1-x0
        if (length<.85*x_span or length>1.15*x_span or
                any(b[0]-a[0]<x_span*.005 for a,b in zip(rows,rows[1:]))):
            return _no("板面沿 X 有摺回、擠成一條線，或被拉伸太多。","","復原橫向移動，保留依序排列的截面。")
        if abs(z1-z0)>.09*x_span:
            return _no("兩端高度差太大，不像把中間抬成弧。",
                       f"左端 Z {z0:+.2f}、右端 Z {z1:+.2f}。",
                       "保留兩端，從正視只框選晶格中間一列並沿 Z 抬高。")
        heights=[z-(z0+(x-x0)/length*(z1-z0)) for x,z in rows]
        peak=max(heights)
        peak_i=heights.index(peak)
        fraction=(rows[peak_i][0]-x0)/length
        dims=f"離兩端連線最高 {peak:+.2f} BU，距左端 {fraction:.0%}。"
        if peak<.105*x_span or peak>.40*x_span or not .32<=fraction<=.68:
            return _no("需要看得出居中的上拱，而不是平板、下凹或單側偏高。",
                       dims,"在晶格編輯模式抬高中央一列；例如寬 6 的練習板可先將那列 G Z 2。")
        if (any(b-a<-.018*x_span for a,b in zip(heights[:peak_i],heights[1:peak_i+1])) or
                any(b-a>.018*x_span for a,b in zip(heights[peak_i:],heights[peak_i+1:]))):
            return _no("截面高低中途反向，不是往中央連續形成一個弧。",dims,
                       "復原誤動的控制列；不要讓相鄰列輪流升降。")
        slopes=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(rows,rows[1:])]
        if max(abs(b-a) for a,b in zip(slopes,slopes[1:]))>1.2:
            return _no("板件有明顯尖折，尚未形成順暢弧線。",dims,
                       "晶格資料 → Interpolation（插補法）先試 B-Spline，或增加沿 X 的均勻格線後再調。")
        return ValidationResult(True,"晶格保留可編輯平板，視窗結果為沿 X 順接的上拱。",
                                f"{dims} 最大橫向高低差 {max_twist:.2f} BU。")
    finally:
        if mesh is not None:
            evaluation.to_mesh_clear()


def check_lattice(context,state,key):
    obj=context.active_object
    if obj is None or obj.type!="MESH" or context.mode!="OBJECT":
        return _no("請在物件模式選回板件網格，不是晶格。","","Tab 離開晶格編輯模式，再選板本體。")
    if key=="lattice_arch" and obj!=state.target:
        return _no("請選第一步指定的同一片板。")
    issue,data=_grid(obj.data)
    if issue is not None:
        return issue
    if key=="lattice_grid":
        return ValidationResult(True,"原始平板是完整格線，可以交由晶格變形。",data[0],subject=obj)
    issue,cage=_cage(context,obj)
    if issue is not None:
        return issue
    return _arch(context,obj,data,cage)
