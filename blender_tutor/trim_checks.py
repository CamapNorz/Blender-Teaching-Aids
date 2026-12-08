"""Read actual cross sections of a small editable planar curve trim."""
from math import atan2, degrees, hypot, isfinite, pi

from mathutils import Vector

from .validators import ValidationResult

KEY="trim_taper_roll"


def _no(text,actual="",hint=""):
    return ValidationResult(False,text,actual,hint)


def _spline(curve):
    if curve and curve.type=="CURVE" and curve.data and len(curve.data.splines)==1:
        return curve.data.splines[0]
    return None


def _path(obj):
    s=_spline(obj)
    if (s is None or s.type!="BEZIER" or s.use_cyclic_u or len(s.bezier_points)!=3
            or obj.data.dimensions!="3D" or not 8<=obj.data.resolution_u<=64
            or any(m.show_viewport for m in obj.modifiers)):
        return None
    pts=list(s.bezier_points)
    dimensions=tuple(p.co for p in pts)
    if any(abs(p.z)>.035 for q in pts for p in (q.co,q.handle_left,q.handle_right)):
        return None
    span=dimensions[2].x-dimensions[0].x
    if not 4.5<=span<=8.5 or any(b.x-a.x<1.5 or abs(b.y-a.y)>1.9 for a,b in zip(dimensions,dimensions[1:])):
        return None
    line_y=dimensions[0].y+(dimensions[2].y-dimensions[0].y)*(dimensions[1].x-dimensions[0].x)/span
    if not .20<=abs(dimensions[1].y-line_y)<=1.65:
        return None
    # Fixed modestly bent planar route; reject hard reversals in each section.
    if any(not a.co.x-.01<=a.handle_right.x<=b.handle_left.x+.01 or b.handle_left.x>b.co.x+.01
           for a,b in zip(pts,pts[1:])):
        return None
    return pts


def _frame(a,b,t):
    p0,p1,p2,p3=a.co,a.handle_right,b.handle_left,b.co
    u=1-t
    center=u**3*p0+3*u*u*t*p1+3*u*t*t*p2+t**3*p3
    deriv=u*u*(p1-p0)+2*u*t*(p2-p1)+t*t*(p3-p2)
    if deriv.length<1e-6:
        return None
    tangent=deriv.normalized()
    side=Vector((0,0,1)).cross(tangent).normalized()
    return center,tangent,side


def _section(mesh,verts,frame):
    if frame is None:
        return None
    center,tangent,side=frame
    distances=[(v-center).dot(tangent) for v in verts]
    rings={}
    for edge in mesh.edges:
        i,j=edge.vertices
        a,b=distances[i],distances[j]
        samples=[]
        if abs(a)<1e-6: samples.append(verts[i])
        if abs(b)<1e-6: samples.append(verts[j])
        if a*b<0 and min(abs(a),abs(b))>=1e-6:
            samples.append(verts[i].lerp(verts[j],a/(a-b)))
        for pt in samples:
            rel=pt-center
            q=(rel.dot(side),rel.z)
            if hypot(*q)>.9:
                return None
            rings[tuple(round(x,4) for x in q)]=q
    if not 3<=len(rings)<=160:
        return None
    points=list(rings.values())
    n=len(points)
    x=sum(p[0] for p in points)/n
    y=sum(p[1] for p in points)/n
    if hypot(x,y)>.20:
        return None
    xx=sum((a-x)**2 for a,_ in points)/n
    yy=sum((b-y)**2 for _,b in points)/n
    xy=sum((a-x)*(b-y) for a,b in points)/n
    anisotropy=hypot(xx-yy,2*xy)/max(xx+yy,1e-10)
    angle=.5*atan2(2*xy,xx-yy)
    diameter=max(hypot(a[0]-b[0],a[1]-b[1]) for a in points for b in points)
    return diameter,angle,anisotropy


def check_trim(context):
    obj=context.active_object
    if context.mode!="OBJECT":
        return _no("請 Tab 回物件模式，選裝飾條路徑，而不是截面。")
    points=_path(obj)
    if not points:
        return _no("路徑需為局部 XY 上往 +X 的三點平緩 Bézier，保留可編輯的曲線。",
                   hint="例如 (-3,0,0)、(0,0.8,0)、(3,0,0)，全選控制點 V → Automatic，Resolution 8–64。")
    profile=obj.data.bevel_object
    part=_spline(profile)
    if (obj.data.bevel_mode!="OBJECT" or profile==obj or part is None or not part.use_cyclic_u
            or (len(part.bezier_points) if part.type=="BEZIER" else len(part.points)) not in range(3,13)):
        return _no("Bevel 請選 Object 並指定一個獨立、閉合、不等寬的截面。",
                   hint="可用三角形或窄長矩形；圓形會把滾轉藏起來。")
    ev=obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        if not mesh or not 10<=len(mesh.polygons)<=10000 or not 12<=len(mesh.vertices)<=12000 or len(mesh.edges)>23000:
            return _no("沒有可量測的裝飾條表面，或網格超過這堂練習的上限。")
        verts=[v.co.copy() for v in mesh.vertices]
        if not all(isfinite(c) for v in verts for c in v):
            return _no("計算結果有無效座標。")
        frames=(_frame(points[0],points[1],.11),_frame(points[0],points[1],1.),
                _frame(points[1],points[2],.89))
        sections=[_section(mesh,verts,f) for f in frames]
    finally:
        ev.to_mesh_clear()
    if not all(sections):
        return _no("找不到三個可量測的剖面。確認截面閉合、原點貼路徑，且沒有超寬或回折。")
    d0,d1,d2=(t[0] for t in sections)
    widths=f"粗端／中間／細端實測寬度 {d0:.2f}／{d1:.2f}／{d2:.2f}。"
    if not (.32<=d0<=1.40 and .12<=d2<=.78 and .30<=d2/d0<=.74
            and d0>d1*1.09 and d1>d2*1.09):
        return _no("實際剖面沒有從粗到細持續變窄。",widths,
                   "在路徑編輯模式選中點與末端，用 Alt+S 調控制點 Radius；不要縮放整個物件。")
    if any(t[2]<.28 for t in sections):
        return _no("截面方向不夠好辨認。",widths,"改用窄長、不等寬的截面。圓形旋轉後外觀看不出差異。")
    # Principal axis is undirected: compare shortest change modulo half a turn.
    turns=[degrees((b[1]-a[1]+pi/2)%pi-pi/2) for a,b in zip(sections,sections[1:])]
    total=sum(turns)
    if (min(abs(x) for x in turns)<12 or max(abs(x) for x in turns)>74
            or turns[0]*turns[1]<=0 or not 48<=abs(total)<=115):
        return _no("三個剖面沒有沿路徑順向逐段滾轉。",widths+f" 兩段約 {turns[0]:+.0f}°、{turns[1]:+.0f}°。",
                   "用 Ctrl+T 改中點與末端 Tilt，例如依序 0°、45°、90°；旋轉整支物件不算。")
    return ValidationResult(True,widths+f" 順向滾轉約 {abs(total):.0f}°，路徑及獨立截面仍可編輯。")
