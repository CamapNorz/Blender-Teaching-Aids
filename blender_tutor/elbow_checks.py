"""Read-only topology and actual deformation checks for a practice sleeve."""
from math import atan2, degrees, isfinite, pi, tau

from mathutils import Vector

from .validators import ValidationResult

KEYS={"elbow_base","elbow_bent"}


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _center(coords):
    return sum(coords,Vector((0,0,0)))/len(coords)


def _angle(co):
    return atan2(co.y,co.x)


def _phase(a,b):
    return abs((a-b+pi)%tau-pi)


def _rings(mesh):
    coords=tuple(v.co.copy() for v in mesh.vertices)
    if not 36<=len(coords)<=384 or any(not isfinite(c) for v in coords for c in v):
        return _no("需要少量頂點組成多圈袖管；只有兩個端環不夠。")
    bins=[]
    for v in sorted(range(len(coords)),key=lambda i:coords[i].z):
        if not bins or coords[v].z-coords[bins[-1][0]].z>.018:
            bins.append([])
        bins[-1].append(v)
    n=len(bins[0])
    if not 6<=len(bins)<=18 or not 6<=n<=24 or any(len(r)!=n for r in bins):
        return _no("需要等點數的連續截環，彎區附近要有支撐環。",
                   f"找到 {len(bins)} 層；最下層有 {n} 點。",
                   "可從 8 點圓環開始，每次只擠出一整圈，不要封端或任意多擠一點。")
    zs=[sum(coords[i].z for i in ring)/n for ring in bins]
    length=zs[-1]-zs[0]
    if not 2.4<=length<=3.8 or abs(zs[-1]+zs[0])>.18:
        return _no("袖管的長軸應沿本體局部 Z，彎區原點要在中段。",
                   f"端環 Z {zs[0]:+.2f} 至 {zs[-1]:+.2f}。",
                   "在編輯模式以本體原點為中心，向上下各做約 1.5 單位。")
    local=[z for z in zs if abs(z)<.34*length]
    if (min(abs(z) for z in zs)>.12 or not any(-.22*length<z<-.08 for z in local)
            or not any(.08<z<.22*length for z in local)
            or max(b-a for a,b in zip(local,local[1:]))>.22*length):
        return _no("彎區缺少置中環或靠近它的上下支撐環。",
                   "目前環高（Z）：" + "、".join(f"{z:+.2f}" for z in zs),
                   "保留 Z≈0 的中環，再於約 ±0.35 各放一環；彎曲區需要多個短網格段。")
    ref=sorted(bins[0],key=lambda i:_angle(coords[i]))
    angles=[_angle(coords[i]) for i in ref]
    gaps=[(angles[(i+1)%n]-a)%tau for i,a in enumerate(angles)]
    if any(not .62*tau/n<=a<=1.38*tau/n for a in gaps):
        return _no("每個截環需要均勻且能辨認的圓周點。")
    rings=[]
    for ring in bins:
        pts=tuple(coords[i] for i in ring)
        center=_center(pts)
        radii=[(p.xy-center.xy).length for p in pts]
        if center.xy.length>.045 or min(radii)<.16 or max(radii)>.40 or max(radii)/min(radii)>1.28:
            return _no("基礎截環應對準本體 Z 軸，形狀接近圓，不可擠扁。",
                       "截環半徑須大致在 0.16–0.40。")
        mapped=[min(ring,key=lambda i:_phase(_angle(coords[i]),a)) for a in angles]
        if len(set(mapped))!=n or any(_phase(_angle(coords[i]),a)>.19 for a,i in zip(angles,mapped)):
            return _no("截環之間的點位錯位；把相鄰環上的對應點保持同一方向再接面。")
        rings.append(mapped)
    expect={frozenset((a[j],a[(j+1)%n],b[(j+1)%n],b[j]))
            for a,b in zip(rings,rings[1:]) for j in range(n)}
    found={frozenset(f.vertices) for f in mesh.polygons}
    if len(mesh.polygons)!=len(expect) or found!=expect or any(len(f.vertices)!=4 for f in mesh.polygons):
        return _no("袖管沒有保持從一端接到另一端的四邊面。",
                   suggestion="每兩環對接一圈四邊面；兩端保留開口，彎區不要三角化、封面或錯接。")
    expected_edges={frozenset((r[j],r[(j+1)%n])) for r in rings for j in range(n)}
    expected_edges.update(frozenset((a[j],b[j])) for a,b in zip(rings,rings[1:]) for j in range(n))
    if len(mesh.edges)!=len(expected_edges) or {frozenset(e.vertices) for e in mesh.edges}!=expected_edges:
        return _no("找到額外游離線或缺少連接邊，不是一片連續的袖管。")
    if any(f.normal.xy.dot(f.center.xy)<.025 or f.area<1e-6 for f in mesh.polygons):
        return _no("有面朝向袖管內側或塌縮；先修正基礎網格。",
                   suggestion="全選後用 Shift + N；若整片仍朝內，以 Alt + N → Flip 整片翻到朝外。")
    return rings,coords,zs,length


def _curvature(evaluated,rings,base,zs,length):
    coords=tuple(v.co.copy() for v in evaluated.vertices)
    centers=[_center(tuple(coords[i] for i in r)) for r in rings]
    if not all(isfinite(c) for v in coords for c in v):
        return _no("變形後有無法讀取的位置；先檢查修改器範圍。")
    steps=[b-a for a,b in zip(centers,centers[1:])]
    if any(s.length<.03 for s in steps):
        return _no("變形後有截環疊到一起，請降低彎角或拉寬彎曲區。")
    n=steps[0].cross(steps[-1])
    endturn=degrees(steps[0].angle(steps[-1]))
    if not 25<=endturn<=105 or n.length<1e-6:
        return _no("首尾沒有形成清楚的手肘彎折。",
                   f"用首末段中心線量得 {endturn:.1f}°；此題接受 25–105°。",
                   "沿本體 Z 做袖管時，試 Bend 的 X 軸、Angle 65°，Limits 0.16–0.84；不是 Twist、不是沿 Z 拉長。")
    normal=n.normalized()
    bends=[]
    for i,(a,b) in enumerate(zip(steps,steps[1:]),1):
        amount=degrees(a.angle(b))
        bends.append(amount if a.cross(b).dot(normal)>=0 else -amount)
    if (any(abs((p-centers[0]).dot(normal))>.05*length for p in centers)
            or any(a< -5 or a>37 for a in bends)
            or sum(a>=5 for a in bends)<2
            or sum(a for a,z in zip(bends,zs[1:-1]) if abs(z)<.30*length)<.58*endturn):
        return _no("彎曲不夠集中在中段，或折成單一尖角／反折。",
                   "各截環轉角：" + "、".join(f"{a:+.0f}°" for a in bends),
                   "讓中間幾環分攤彎曲，調整環距、原點或 Limits；不要只讓單一大面硬折。")
    shift=(centers[-1]-centers[0]).normalized()
    if any(s.dot(shift)<.035 for s in steps):
        return _no("中心線有回折重疊，先減少彎角。")
    rail_ratios=[(coords[b]-coords[a]).length/(base[b]-base[a]).length
                 for l,r in zip(rings,rings[1:]) for a,b in zip(l,r)]
    radii=[(coords[i]-new).length/(base[i]-old).length
           for ring,new,old in zip(rings,centers,[_center(tuple(base[i] for i in r)) for r in rings])
           for i in ring]
    low,high=min(rail_ratios),max(rail_ratios)
    if not (.44<=low and high<=1.70 and min(radii)>=.62 and max(radii)<=1.35):
        return _no("彎曲後內側被壓扁或外側被拉得太長。",
                   f"縱向邊長是原來的 {low:.0%}–{high:.0%}；最小截環半徑比 {min(radii):.0%}。",
                   "減少彎角、讓 Limits 範圍寬一點，或減小袖管半徑後再檢查。")
    return ValidationResult(True,f"肘彎約 {endturn:.0f}°，多圈共同分攤；縱向邊長保留 {low:.0%}–{high:.0%}。")


def check_elbow(context,state,key):
    obj=context.active_object
    first=key=="elbow_base"
    if context.mode!="OBJECT" or not obj or obj.type!="MESH" or (not first and obj!=state.target):
        return _no("請回物件模式，選取本課的袖管。")
    base=_rings(obj.data)
    if isinstance(base,ValidationResult):
        return base
    rings,coords,zs,length=base
    if first:
        return ValidationResult(True,f"基礎袖管有 {len(rings)} 個截環，兩端開口，中段四邊面連續。",subject=obj)
    mods=[m for m in obj.modifiers if m.show_viewport]
    if len(mods)!=1 or mods[0].type not in {"SIMPLE_DEFORM","LATTICE"}:
        return _no("要保留一個會變形的 Simple Deform 或 Lattice 修改器；不要 Apply。")
    ev=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        if (len(mesh.vertices)!=len(coords) or len(mesh.polygons)!=len(obj.data.polygons)
                or any(tuple(a.vertices)!=tuple(b.vertices) for a,b in zip(mesh.polygons,obj.data.polygons))):
            return _no("變形預覽應保持原始四邊面與頂點對應，不用細分或套用修改器。")
        return _curvature(mesh,rings,coords,zs,length)
    finally:
        ev.to_mesh_clear()
