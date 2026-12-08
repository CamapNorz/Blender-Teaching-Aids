"""Genuine native curve bevel meshes, control-point radius, and per-point roll."""
from importlib import import_module
from math import radians
import os
from pathlib import Path
import sys

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
assert len(import_module(base+".lessons").COURSE_ORDER)>=53
assert import_module(base+".catalog").track_for("curve_trim")==import_module(base+".catalog").track_for("curve_cable")
c=bpy.context


def curve(name,dim,coords,kind,close=False):
    d=bpy.data.curves.new(name,"CURVE")
    d.dimensions=dim
    d.resolution_u=20
    s=d.splines.new(kind)
    s.use_cyclic_u=close
    if kind=="BEZIER":
        s.bezier_points.add(len(coords)-1)
        for p,q in zip(s.bezier_points,coords):
            p.co=q
            p.handle_left_type=p.handle_right_type="VECTOR" if close else "AUTO"
    else:
        s.points.add(len(coords)-1)
        for p,q in zip(s.points,coords): p.co=(*q,1)
    ob=bpy.data.objects.new(name,d)
    c.scene.collection.objects.link(ob)
    return ob,s

obj,path=curve("Decorative trim","3D",[(-3,0,0),(0,.8,0),(3,0,0)],"BEZIER")
rect,_=curve("Narrow section","2D",[(-.325,-.12,0),(.325,-.12,0),(.325,.12,0),(-.325,.12,0)],"BEZIER",True)
tri,_=curve("Alternative profile","2D",[(-.31,-.09,0),(.31,-.1,0),(.02,.15,0)],"POLY",True)
obj.data.bevel_mode="OBJECT"
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
c.view_layer.objects.active=obj
bpy.ops.bt.start_lesson(lesson_key="curve_trim")
state=c.scene.bt_curve_trim
pts=path.bezier_points

def verify(ok,term):
    obj.data.update_tag()
    c.view_layer.update()
    snapshot=tuple((p.co[:],p.radius,p.tilt) for p in pts),obj.rotation_euler[:],obj.data.bevel_object,tuple(c.selected_objects)
    ret=bpy.ops.bt.check_step()
    assert ret==({"FINISHED"} if ok else {"CANCELLED"}) and term in state.feedback,(ret,state.feedback,state.inspection_actual)
    assert snapshot==(tuple((p.co[:],p.radius,p.tilt) for p in pts),obj.rotation_euler[:],obj.data.bevel_object,tuple(c.selected_objects))

verify(False,"獨立、閉合")
obj.data.bevel_object=rect
verify(False,"沒有從粗到細")
pts[1].radius=.72; pts[2].radius=.46
verify(False,"沒有沿路徑")
obj.rotation_euler=(.32,.7,1.1)
verify(False,"沒有沿路徑")
pts[1].tilt=radians(40); pts[2].tilt=radians(-10)
verify(False,"沒有沿路徑")
pts[1].tilt=radians(45); pts[2].tilt=radians(90)
verify(True,"順向滾轉")
print("RECT:",state.feedback)
obj.data.bevel_object=tri
pts[1].tilt=radians(-44); pts[2].tilt=radians(-84)
verify(True,"順向滾轉")
print("TRIANGLE:",state.feedback)
bpy.ops.curve.primitive_bezier_circle_add(radius=.30)
round_profile=c.active_object
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
c.view_layer.objects.active=obj
obj.data.bevel_object=round_profile
verify(False,"方向不夠好辨認")
obj.data.bevel_mode="ROUND"
verify(False,"獨立、閉合")
print("BLENDER_TUTOR_V0610_CURVE_TRIM_OK",bpy.app.version_string)
