"""One practical open transition duct: two section loops and real quad rails."""

from dataclasses import dataclass
from math import atan2, cos, hypot, isfinite, pi, sin, tau

import bmesh

from .mesh_health import _face_components
from .validators import ValidationResult

BRIDGE_KEYS={"bridge_sections","bridge_strip"}


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


@dataclass(frozen=True)
class Ring:
    z: float
    x: float
    y: float
    radius: float
    ordered: tuple
    angles: dict

    @property
    def cycle(self):
        return {frozenset((a,b)) for a,b in zip(self.ordered,self.ordered[1:]+self.ordered[:1])}


def _wrap(angle):
    return atan2(sin(angle),cos(angle))


def _sections(bm):
    rows={}
    for v in bm.verts:
        if not all(isfinite(a) for a in v.co):
            return None
        rows.setdefault(round(v.co.z,4),[]).append(v)
    if not 2<=len(rows)<=10:
        return None
    rings=[]
    for z,verts in sorted(rows.items()):
        if not 6<=len(verts)<=32:
            return None
        x=sum(v.co.x for v in verts)/len(verts)
        y=sum(v.co.y for v in verts)/len(verts)
        rs=[hypot(v.co.x-x,v.co.y-y) for v in verts]
        radius=sum(rs)/len(verts)
        if radius<.10 or max(abs(r-radius) for r in rs)>.16*radius:
            return None
        angles={v:atan2(v.co.y-y,v.co.x-x) for v in verts}
        order=tuple(sorted(verts,key=angles.__getitem__))
        delta=[(angles[b]-angles[a])%tau for a,b in zip(order,order[1:]+order[:1])]
        tick=tau/len(order)
        if any(not .60*tick<=s<=1.42*tick for s in delta):
            return None
        rings.append(Ring(z,x,y,radius,order,angles))
    return rings


def _meta(lo,hi):
    return (lo.z,hi.z,lo.x,lo.y,hi.x,hi.y,lo.radius,hi.radius,len(lo.ordered))


def _note(lo,hi):
    return (f"底／頂各 {len(lo.ordered)}／{len(hi.ordered)} 點，高差 {hi.z-lo.z:.2f}；"
            f"半徑 {lo.radius:.2f}／{hi.radius:.2f}。")


def _start(bm,rings):
    if bm.faces or len(rings)!=2:
        return _no("第一步先留兩個分離的開放截面，不要做端蓋。","","請用無填充的 Circle，在同一網格編輯模式複製並沿 Z 移開。")
    lo,hi=rings
    n=len(lo.ordered)
    h=hi.z-lo.z
    r=(lo.radius+hi.radius)*.5
    offset=hypot(lo.x-hi.x,lo.y-hi.y)
    if n!=len(hi.ordered):
        return _no("兩圈的點數需要相同。",_note(lo,hi),"回新增時把兩個圓設成相同 Vertices（頂點數），或直接用 Shift + D 複製。")
    if not .65*r<=h<=4.2*r or not .46<=hi.radius/lo.radius<=1.35 or offset>.46*r:
        return _no("兩圈太近、太遠或偏離過多，不是這個短接管練習。",_note(lo,hi),
                   "可由 8 點、半徑 1 的 Circle 開始，複製後沿 Z 2，第二圈 S 0.65；略微偏心也可。")
    actual={frozenset(edge.verts) for edge in bm.edges}
    if actual!=lo.cycle | hi.cycle:
        return _no("兩圈應各自閉合並保持分離，沒有跨接邊或孤立點。","","在 Top（頂視）看一圈各自相接，先不要跨圈連邊。")
    return ValidationResult(True,"已記錄兩個開放截面，接著用四邊面連接。",_note(lo,hi),payload=_meta(lo,hi))


def _result(bm,rings,original):
    lo,hi=rings[0],rings[-1]
    n=len(lo.ordered)
    if not bm.faces:
        return _no("兩圈還沒有連成側壁。",_note(lo,hi),
                   "在 Edit Mode 選兩圈邊：Edge → Bridge Edge Loops。不是 Merge 頂點或用 F 封口。")
    if (not all(len(r.ordered)==n for r in rings) or
            any(len(v.link_faces)==0 for v in bm.verts)):
        return _no("截面數量改變或有游離頂點。",_note(lo,hi),
                   "保留兩圈點數一致；每個中間圈的接點也要一致。")
    initial=tuple(original)
    current=_meta(lo,hi)
    if initial[-1]!=n or any(abs(a-b)>.065*max(lo.radius,hi.radius)
                            for a,b in zip(initial[:-1],current[:-1])):
        return _no("接合前記錄的端口大小或位置變了。",_note(lo,hi),
                   "不要把端圈合到一起或手動搬移端圈。若真的要改設計，先回第一步重記。")
    ends=lo.cycle|hi.cycle
    boundary={frozenset(e.verts) for e in bm.edges if e.is_boundary}
    if boundary!=ends:
        return _no("接管應只保留兩個開口；目前有端蓋、破口或多的邊。",
                   f"開放邊 {len(boundary)} 條；預期兩圈共 {2*n} 條。",
                   "刪除填進端口的面（Only Faces），補回側壁缺面。Grid Fill 會填端口，不是跨接。")
    if (any(not e.is_boundary and (not e.is_manifold or not e.is_contiguous) for e in bm.edges)
            or _face_components(bm)!=1 or any(len(f.verts)!=4 or f.calc_area()<1e-9 for f in bm.faces)):
        return _no("側壁不是一整條一致的四邊面帶。","","查有沒有重疊、方向不一致或斜跨錯的面；不要只看輪廓像不像。")
    ring_id={v:i for i,r in enumerate(rings) for v in r.ordered}
    ring_edges=[set() for _ in rings]
    rails=[{} for _ in rings[1:]]
    for e in bm.edges:
        a,b=e.verts
        i,j=ring_id[a],ring_id[b]
        if i==j:
            ring_edges[i].add(frozenset((a,b)))
            continue
        if i>j:
            a,b,i,j=b,a,j,i
        if j!=i+1 or a in rails[i]:
            return _no("側壁有跨錯截面，或一個點接到多個對側點。","","每一圈要對上相鄰圈的同向頂點，不要跳過中間圈。")
        rails[i][a]=b
    if (any(len(mapping)!=n or len(set(mapping.values()))!=n for mapping in rails)
            or any(edges!=ring.cycle for edges,ring in zip(ring_edges,rings))):
        return _no("四邊面走線有漏接或跳過相鄰頂點。","","每圈依序相接，兩圈間每個點應該只接到相鄰圈的一個對應點。")
    expected=set()
    for r,mapping in zip(rings,rails):
        for a,b in zip(r.ordered,r.ordered[1:]+r.ordered[:1]):
            expected.add(frozenset((a,b,mapping[a],mapping[b])))
    if len(bm.faces)!=len(expected) or {frozenset(f.verts) for f in bm.faces}!=expected:
        return _no("四邊面沒有逐片連起兩圈相鄰的邊。","","不要把對角線或對側的頂點當成同一排。")
    max_skew=0.
    for vertex in lo.ordered:
        prev=vertex
        for i,mapping in enumerate(rails):
            new=mapping[prev]
            for delta in (rings[i+1].angles[new]-rings[i].angles[prev],
                          rings[i+1].angles[new]-lo.angles[vertex]):
                max_skew=max(max_skew,abs(_wrap(delta)))
            prev=new
    max_deg=max_skew*180/pi
    if max_skew>.43*tau/n:
        return _no("四邊面雖然接上了，但沿圈次序偏了一格或扭轉過多。",
                   f"走線最大偏角 {max_deg:.1f}°；這個接管應近乎直對。",
                   "在 F9 的 Bridge Edge Loops 調 Twist（扭轉），先試 0。從側視追一條走線，看兩端是否接到同一側。")
    for r in rings[1:-1]:
        t=(r.z-lo.z)/(hi.z-lo.z)
        predicted=(lo.radius*(1-t)+hi.radius*t)
        center_delta=hypot(r.x-(lo.x*(1-t)+hi.x*t),r.y-(lo.y*(1-t)+hi.y*t))
        if abs(r.radius-predicted)>.23*predicted or center_delta>.17*predicted:
            return _no("中間截面的大小或中心偏離過多。",f"局部 Z {r.z:.2f}；半徑 {r.radius:.2f}/{predicted:.2f}。",
                       "這一題做直接過渡；不要把中間圈拉離兩端或故意擠成捏扁的接管。")
    return ValidationResult(True,"兩端保持開口，相鄰四邊面的對應與接管尺寸通過。",
                            f"{len(bm.faces)} 個四邊面、{len(rings)} 圈；最大偏角 {max_deg:.1f}°。")


def check_bridge(context,state,key):
    o=context.active_object
    if (o is None or o.type!="MESH" or context.mode not in {"OBJECT","EDIT_MESH"}
            or (context.mode=="EDIT_MESH" and len(context.objects_in_mode)!=1)):
        return _no("請只選一件接管練習網格，兩圈在同一物件裡。")
    if key=="bridge_strip" and o!=state.target:
        return _no("請回到第一步記錄的那個接管。")
    own=context.mode=="OBJECT"
    if own and (len(o.data.vertices)>400 or len(o.data.edges)>1000 or len(o.data.polygons)>500
                or len(o.data.loops)>2000):
        return _no("接管面數太多，這堂先用簡單的兩圈練習。")
    bm=bmesh.new(use_operators=False) if own else bmesh.from_edit_mesh(o.data)
    try:
        if own:
            bm.from_mesh(o.data)
        if len(bm.verts)>400 or len(bm.edges)>1000 or len(bm.faces)>500:
            return _no("接管面數太多，這堂先用簡單的兩圈練習。")
        if key=="bridge_sections" and bm.faces:
            return _no("第一步只記錄兩個線圈，不要填面。","","用 Add → Mesh → Circle，Fill Type 選 Nothing，再複製一圈。")
        if len(bm.verts)<12:
            return _no("需要兩個各至少 6 點的圓圈。")
        rings=_sections(bm)
        if rings is None:
            return _no("需要沿局部 Z 分開的規則水平圈。","","用 8 點 Circle，沿 Z 複製；選 Top（頂視）看所有點是否沿每圈均勻排列。")
        if key=="bridge_sections":
            return _start(bm,rings)
        return _result(bm,rings,state.bridge_frame)
    finally:
        if own:
            bm.free()
