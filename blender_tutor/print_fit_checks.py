"""Measure an aligned peg and coupon in millimeters; never stage or export them."""
from math import cos, isfinite, pi, sin

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .controller_checks import _valid_body
from .validators import ValidationResult

KEY = "print_fit_pair"
_LIMIT = 10000


def _frame(context, obj, factor):
    ev = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = ev.data
    if (not mesh or not 8 <= len(mesh.vertices) <= _LIMIT or not 6 <= len(mesh.polygons) <= _LIMIT
            or len(mesh.edges) > 3*_LIMIT):
        return None
    # Keep the object's modeling axes (tilted parts are fine). Transform into
    # an orthonormal frame measured in physical mm, not unscaled local units.
    world=ev.matrix_world.to_3x3()
    z=world.col[2].normalized()
    x=world.col[0]-z*world.col[0].dot(z)
    if min(x.length,z.length)<1e-10:
        return None
    x.normalize()
    y=z.cross(x)
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        for v in bm.verts:
            p=world @ v.co
            v.co=(factor*p.dot(x),factor*p.dot(y),factor*p.dot(z))
        if any(not isfinite(a) for v in bm.verts for a in v.co) or not _valid_body(bm):
            return None
        lo=tuple(min(v.co[i] for v in bm.verts) for i in range(3))
        hi=tuple(max(v.co[i] for v in bm.verts) for i in range(3))
        center=Vector(((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,lo[2]))
        for v in bm.verts:
            v.co-=center
        bm.normal_update()
        triangles=[tuple(tuple(loop.vert.co.xy) for loop in tri) for tri in bm.calc_loop_triangles()]
        radius=max(v.co.xy.length for v in bm.verts)
        return tuple(b-a for a,b in zip(lo,hi)),radius,BVHTree.FromBMesh(bm),triangles
    finally:
        bm.free()


def _cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def _segment_dist(a,b):
    x,y=b[0]-a[0],b[1]-a[1]
    sq=x*x+y*y
    t=max(0.,min(1.,-(a[0]*x+a[1]*y)/sq)) if sq>1e-18 else 0.
    return ((a[0]+t*x)**2+(a[1]+t*y)**2)**.5


def _axis_dist(tri):
    # Project the complete wall to the plane normal to local Z; distance
    # to the 2D triangle is the minimum radial distance anywhere on it.
    a,b,c=tri
    area=_cross((b[0]-a[0],b[1]-a[1]),(c[0]-a[0],c[1]-a[1]))
    signs=(_cross(a,b),_cross(b,c),_cross(c,a))
    if abs(area)>1e-12 and (min(signs)>=-1e-10 or max(signs)<=1e-10):
        return 0.
    return min(_segment_dist(a,b),_segment_dist(b,c),_segment_dist(c,a))


def _radii(tree,depth,outer=False):
    radii=[]
    for f in (.19,.41,.63,.81):
        for i in range(24):
            a=2*pi*i/24
            direction=Vector((cos(a),sin(a),0))
            z=Vector((0,0,depth*f))
            if outer:
                hit,normal,_,_=tree.ray_cast(z+direction*22,-direction,22)
            else:
                hit,normal,_,_=tree.ray_cast(z,direction,22)
            if hit is None or normal.dot(direction)*(1 if outer else -1)<.35:
                return ()
            radii.append(hit.xy.length)
    return radii


def check_print_fit(context):
    def no(msg,actual="",hint=""):
        return ValidationResult(False,msg,actual,hint)
    u=context.scene.unit_settings
    factor=u.scale_length*1000
    if u.system!="METRIC" or not isfinite(factor) or factor<=0:
        return no("先用公制單位確認實際毫米比例。",hint="Scene Properties → Units → Metric；Length 可選 Millimeters。")
    coupon=context.active_object
    selected=context.selected_objects
    if (context.mode!="OBJECT" or coupon not in selected or len(selected)!=2
            or any(o.type!="MESH" for o in selected)):
        return no("只選兩件網格；先選插銷，再 Shift 選孔板（作用中）。")
    peg=next(o for o in selected if o!=coupon)
    if peg.data==coupon.data:
        return no("請使用兩件各自可編輯的網格，不要共用同一份網格資料。")
    hole,pin=(_frame(context,o,factor) for o in (coupon,peg))
    if hole is None or pin is None:
        return no("兩件都應是單一、封閉、向外、無游離元素的小網格（每件最多一萬面）。",
                  hint="選孔板本身，不選 Boolean 刀具。側邊與孔壁要接成同一個網格。")
    hd,_,hb,triangles=hole
    pd,pin_radius,pb,_=pin
    nominal=2*pin_radius
    if (not all(18<=d<=35 for d in hd[:2]) or not 3<=hd[2]<=8
            or not 9.7<=nominal<=10.3 or not hd[2]+2<=pd[2]<=18):
        fmt=lambda t:" × ".join(f"{d:.2f}" for d in t)
        return no("量出的孔板或插銷大小不符毫米小樣範圍。",
                  f"孔板 XYZ：{fmt(hd)} mm；插銷 XYZ：{fmt(pd)} mm，外包絡 Ø {nominal:.2f} mm。",
                  "N → Item → Dimensions 可直接輸入 24 mm、5 mm 等。確認兩件的局部 Z 沿插合方向。")
    shaft=_radii(pb,pd[2],outer=True)
    if not shaft or pin_radius-min(shaft)>.38:
        return no("插銷本體不是足夠接近圓柱的直桿。",hint="可以只在兩端做小倒角，圓柱建議 32 段以上，不要用方柱。")
    throat=min(_axis_dist(tri) for tri in triangles)
    if throat<.25 or hb.ray_cast((0,0,-1),(0,0,1),hd[2]+2)[0] is not None:
        return no("孔沒有真正貫穿，或偏離孔板中央裝配軸。",
                  hint="從局部 Z 的兩面看；讓切孔刀具長過孔板，檢查孔內無蓋面或凸片。")
    sections=_radii(hb,hd[2])
    gap=2*(throat-pin_radius)
    report=(f"插銷 Ø {nominal:.2f} mm；孔道最窄包絡 Ø {2*throat:.2f} mm；"
            f"直徑間隙 {gap:+.2f} mm／單側 {gap/2:+.2f} mm。")
    if not .12<=gap<=.85:
        return no("孔道太緊或有局部凸出。" if gap<.12 else "孔道太鬆，已超過本練習範圍。",
                  report,"直徑間隙 = 孔徑 − 插銷直徑；同心時單側是它的一半。")
    if not sections or max(sections)-throat>.65:
        return no("孔道不是接近同心的直圓孔，或中段開得太大。",report,
                  "可以保留小導角；不要用同面積但橢圓、偏心或有很大空腔的孔代替。")
    return ValidationResult(True,report+" 這是數位預檢；請切片及用實體小樣驗配。")
