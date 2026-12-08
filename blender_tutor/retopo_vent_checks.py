"""Read-only geometry check: a circular open band covered by matched quad rings."""
from math import atan2, hypot, isfinite, pi, tau

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .validators import ValidationResult

KEY="retopo_vent_ring"


def _no(text,actual="",hint=""):
    return ValidationResult(False,text,actual,hint)


def _edge(a,b):
    return frozenset((a,b))


def _cycles(edges):
    graph={}
    for a,b in edges:
        graph.setdefault(a,[]).append(b)
        graph.setdefault(b,[]).append(a)
    if not graph or any(len(ns)!=2 for ns in graph.values()):
        return None
    todo=set(graph)
    rings=[]
    while todo:
        start=next(iter(todo)); q=start; prev=None; ring=[]
        while q in todo:
            todo.remove(q); ring.append(q)
            nxt=next(v for v in graph[q] if v!=prev)
            prev,q=q,nxt
        if q!=start or len(ring)<3:
            return None
        rings.append(tuple(ring))
    return tuple(rings)


def _read(context,obj,ref=False):
    e=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=e.data
    limit=10000 if ref else 3500
    if (not mesh or not 24<=len(mesh.vertices)<=limit or not 12<=len(mesh.polygons)<=limit
            or len(mesh.edges)>limit*3 or len(mesh.loops)>limit*8):
        return None
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        if (any(not v.link_faces for v in bm.verts)
                or any(not e.link_faces or len(e.link_faces)>2 or len(e.link_faces)==2 and not e.is_contiguous for e in bm.edges)
                or len(bm.verts)-len(bm.edges)+len(bm.faces)!=0):
            return None
        bm.verts.index_update()
        bm.faces.index_update()
        points=[e.matrix_world@v.co for v in bm.verts]
        if any(not isfinite(c) for v in points for c in v):
            return None
        polys=[tuple(v.index for v in f.verts) for f in bm.faces]
        ring=_cycles(tuple(tuple(v.index for v in edge.verts) for edge in bm.edges if edge.is_boundary))
        if not ring or len(ring)!=2:
            return None
        edge_faces={_edge(*(v.index for v in edge.verts)):tuple(f.index for f in edge.link_faces) for edge in bm.edges}
        visited={0}; stack=[0]
        while stack:
            p=polys[stack.pop()]
            for a,b in zip(p,p[1:]+p[:1]):
                for i in edge_faces[_edge(a,b)]:
                    if i not in visited:
                        stack.append(i); visited.add(i)
        if len(visited)!=len(polys):
            return None
        return points,polys,ring,edge_faces
    finally:
        bm.free()


def _center(points):
    return tuple((min(p[i] for p in points)+max(p[i] for p in points))*.5 for i in (0,1))


def _radius(p,c):
    return hypot(p.x-c[0],p.y-c[1])


def _ring_spec(points,ring,center):
    r=[_radius(points[i],center) for i in ring]
    z=[points[i].z for i in ring]
    angles=[atan2(points[i].y-center[1],points[i].x-center[0]) for i in ring]
    gaps=[(b-a+pi)%tau-pi for a,b in zip(angles,angles[1:]+angles[:1])]
    if (min(r)<.005 or max(r)>1.28*min(r) or abs(abs(sum(gaps))-tau)>.07
            or not (all(.016<g<.78 for g in gaps) or all(-.78<g<-.016 for g in gaps))):
        return None
    return sum(r)/len(r), sum(z)/len(z)


def _sleeve(polys,inner,outer,edge_faces):
    edges=lambda ring: {_edge(a,b) for a,b in zip(ring,ring[1:]+ring[:1])}
    current=edges(inner)
    end=edges(outer)
    visited=set()
    levels=0
    while current!=end and levels<6:
        advance=set(); used=set()
        for shared in current:
            faces=[i for i in edge_faces[shared] if i not in visited]
            if len(faces)!=1 or faces[0] in used:
                return False
            i=faces[0]; used.add(i)
            p=polys[i]
            rest=tuple(v for v in p if v not in shared)
            opposite=_edge(*rest)
            if opposite not in edge_faces:
                return False
            advance.add(opposite)
        ring=_cycles(tuple(tuple(k) for k in advance))
        if len(advance)!=len(current) or not ring or len(ring)!=1:
            return False
        visited.update(used); current=advance; levels+=1
    return current==end and 1<=levels<=6 and len(visited)==len(polys)


def _opening(base,center,r,zmin,zmax):
    probes=((0,0),(.45,0),(-.45,0),(0,.45),(0,-.45))
    return all(base.ray_cast((center[0]+r*x,center[1]+r*y,zmax+1),(0,0,-1),zmax-zmin+2)[0] is None
               for x,y in probes)


def _convex_xy(pts):
    turns=[]
    for a,b,c in zip(pts,pts[1:]+pts[:1],pts[2:]+pts[:2]):
        v=b-a; w=c-b
        if min(v.xy.length,w.xy.length)<1e-8:
            return False
        turns.append((v.x*w.y-v.y*w.x)/(v.xy.length*w.xy.length))
    return all(x>.12 for x in turns) or all(x<-.12 for x in turns)


def check_vent(context):
    patch=context.active_object
    picked=context.selected_objects
    if (context.mode!="OBJECT" or len(picked)!=2 or not patch or patch not in picked
            or any(o.type!="MESH" for o in picked)):
        return _no("物件模式只選參考網格與重拓樸外圈。最後選重拓樸外圈（亮橘色）。")
    ref=next(o for o in picked if o!=patch)
    if ref.data==patch.data:
        return _no("外圈要是另一份可編輯的低面數網格，不要共用參考網格資料。")
    source=_read(context,ref,ref=True)
    if not source:
        return _no("參考面不是單一有內外開口的彎曲帶，或面數過多。",
                   hint="用 UV Sphere 的上半球緯線，移除最頂中央與下半部，只留一段環帶。")
    p0,f0,r0,_=source
    c=_center(p0)
    specs=[_ring_spec(p0,r,c) for r in r0]
    if not all(specs):
        return _no("參考面的內外輪廓應接近同心圓，從頂視看才能量孔。")
    (ri,zi),(ro,zo)=sorted(specs)
    zmin,zmax=min(v.z for v in p0),max(v.z for v in p0)
    tree=BVHTree.FromPolygons(p0,f0)
    if not (1.05<=ro<=3.5 and .35<=ri/ro<=.72 and .14<=abs(zi-zo)/ro<=.75
            and _opening(tree,c,ri,zmin,zmax)):
        return _no("參考帶須夠彎、中心實際開孔；不能用平面環或未挖開的球面。",
                   f"參考內／外平均半徑 {ri:.2f}／{ro:.2f}；內外高差 {abs(zi-zo):.2f}。")
    out=_read(context,patch)
    if not out:
        return _no("重拓樸必須是單一連通環帶，恰有兩圈簡單開放邊界。可能封孔、斷開或重疊接邊。",
                   hint="保留內圈和外圈；Bridge 只接相鄰兩圈，不要填中間孔。")
    points,faces,rings,links=out
    if (any(len(p)!=4 for p in faces) or len(patch.data.polygons)!=len(faces)
            or len(patch.data.vertices)!=len(points) or any(len(p.vertices)!=4 for p in patch.data.polygons)):
        return _no("這堂課要保留可編輯的四邊面環帶；不是以修改器額外生成所有面。")
    ordered=sorted(rings,key=lambda r:sum(_radius(points[i],c) for i in r)/len(r))
    a,b=ordered
    if len(a)!=len(b) or not 12<=len(a)<=32:
        return _no("內外圈需同樣點數，每圈 12–32 點。",
                   f"實際內圈 {len(a)} 點，外圈 {len(b)} 點。", "可由同一個 Circle 複製後改大小；先找出相對應的點。")
    if not _sleeve(faces,a,b,links):
        return _no("四邊面沒有一圈一圈順著開口連續流動。",
                   hint="內外圈應透過一到六圈對應的四邊面環帶連接，不要漏接或讓兩圈搶用同一塊面。")
    sample=[_ring_spec(points,r,c) for r in ordered]
    if not all(sample) or any(abs(t[0]-r)>.09*ro for t,r in zip(sample,(ri,ro))):
        return _no("內外邊界偏移太大、繞向折返，或局部環線過於稀疏。要沿參考孔徑和外框。")
    if not _opening(BVHTree.FromPolygons(points,faces),c,ri,zmin,zmax):
        return _no("有面跨過開口；中心透不過去。請保留真正通孔。")
    face_points=[[points[i] for i in f] for f in faces]
    if any(not _convex_xy(f) or min((a-b).length for a,b in zip(f,f[1:]+f[:1]))<.026*ro for f in face_points):
        return _no("有摺回、極短邊或退化四邊面。",
                   hint="核對內外圈頂點對應，必要時重做橋接，不要留下細長扭折的面。")
    probes=points+[sum(f,Vector((0,0,0)))*.25 for f in face_points]
    distances=[tree.find_nearest(p)[3] for p in probes]
    max_gap=max(d if d is not None else float("inf") for d in distances)
    if max_gap>.075*ro:
        return _no("有點或面中心離弧面太遠，外圈不只是俯視輪廓對齊。",
                   f"最遠約 {max_gap:.3f}；本題允許約 {.075*ro:.3f}。", "從側面調整高度，或給低模用 Shrinkwrap（Nearest Surface Point）。")
    return ValidationResult(True,f"開口保留，內外各 {len(a)} 點、{len(faces)} 個連續四邊面；與參考弧面最大抽樣距離 {max_gap:.3f}。")
