"""Read the evaluated tabletop rim, comparing it to the editable base mesh."""

import bmesh
from mathutils.bvhtree import BVHTree

_LIMIT=18000


def _xy_hull(points):
    seeds=sorted({(p.x,p.y) for p in points})
    def half(order):
        out=[]
        for q in order:
            while len(out)>1:
                a,b=out[-2:]
                if (b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0])>1e-8:
                    break
                out.pop()
            out.append(q)
        return out[:-1]
    return half(seeds)+half(reversed(seeds))


def _outline_edges(hull):
    segments=[]
    for (x,y),(px,py) in zip(hull,hull[1:]+hull[:1]):
        a,b=px-x,py-y
        sq=a*a+b*b
        if sq>1e-13:
            segments.append((x,y,a,b,sq))
    return segments


def _along_outline(p,lines,limit):
    for x,y,a,b,sq in lines:
        u,v=p.x-x,p.y-y
        t=max(0.,min(1.,(u*a+v*b)/sq))
        if (u-t*a)**2+(v-t*b)**2<=limit**2:
            return True
    return False


def _source(obj):
    if obj.mode=="EDIT":
        bm=bmesh.from_edit_mesh(obj.data)
        if len(bm.verts)>_LIMIT or len(bm.faces)>_LIMIT:
            return None
        index={v:i for i,v in enumerate(bm.verts)}
        return [v.co.copy() for v in bm.verts],[tuple(index[v] for v in f.verts) for f in bm.faces]
    if len(obj.data.vertices)>_LIMIT or len(obj.data.polygons)>_LIMIT:
        return None
    return [v.co.copy() for v in obj.data.vertices],[tuple(p.vertices) for p in obj.data.polygons]


def rim_evidence(obj,graph):
    """Return (observed normal change, distance from original surface), or None.

    A change of tessellation, smooth shading, or a disabled/empty modifier
    cannot create the geometric signature. Work in object-local space so
    rotation and scale do not determine the meaning of a real sloped facet.
    """
    source=_source(obj)
    if source is None:
        return None
    points,polys=source
    outline=_outline_edges(_xy_hull(points))
    if not polys or not 3<=len(outline)<=160:
        return None
    z_span=max(p.z for p in points)-min(p.z for p in points)
    margin=max(.07,min(.28,z_span*.68))
    tree=BVHTree.FromPolygons(points,polys)
    ev=obj.evaluated_get(graph)
    mesh=ev.to_mesh()
    try:
        if not mesh or len(mesh.vertices)>_LIMIT or len(mesh.polygons)>_LIMIT:
            return None
        for face in mesh.polygons:
            if face.area<1e-5:
                continue
            # Require a plane that is neither flat top nor merely an unchanged
            # vertical wall unless it transitioned to a different base wall.
            p=face.center
            if not _along_outline(p,outline,margin):
                continue
            hit,n,_,dist=tree.find_nearest(p,margin)
            if hit is None or dist<.00035 or abs(n.dot(face.normal))>.985:
                continue
            # A pure offset of parallel surfaces doesn't pass, and side walls
            # of an unrelated vertical extrusion must still be based near the rim.
            return abs(n.dot(face.normal)),dist
        return None
    finally:
        ev.to_mesh_clear()
