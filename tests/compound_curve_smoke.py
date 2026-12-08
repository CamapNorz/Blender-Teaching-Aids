"""Measure genuine parity fill, direction guidance, and solid/open evaluations."""
from importlib import import_module
from math import cos,sin,tau
import os
from pathlib import Path
import sys

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
validator=import_module(base+".compound_curve_checks")
assert len(import_module(base+".lessons").COURSE_ORDER)>=56
assert import_module(base+".catalog").track_for("compound_curve_badge")=="CURVE"
c=bpy.context


def native(coords_outer,coords_inner,kind="POLY"):
    d=bpy.data.curves.new("Native compound curve","CURVE")
    d.dimensions="2D";d.fill_mode="BOTH";d.extrude=.13;d.resolution_u=20
    for coords in (coords_outer,coords_inner):
        s=d.splines.new(kind);s.use_cyclic_u=True
        if kind=="POLY":
            s.points.add(len(coords)-1)
            for p,(x,y) in zip(s.points,coords): p.co=(x,y,0,1)
        else:
            s.bezier_points.add(len(coords)-1)
            for p,(x,y) in zip(s.bezier_points,coords):
                p.co=(x,y,0)
                p.handle_left_type=p.handle_right_type="AUTO"
    ob=bpy.data.objects.new("Badge editable",d)
    c.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    c.view_layer.objects.active=ob
    c.view_layer.update()
    return ob


def ring(n,x,y,rev=False):
    return tuple((x*cos(tau*i/n),y*sin(tau*i/n)) for i in (range(n-1,-1,-1) if rev else range(n)))


o=native(ring(32,2.,1.75),ring(24,.87,.82))
d=o.data
s=d.splines[1]
bpy.ops.bt.start_lesson(lesson_key="compound_curve_badge")
state=c.scene.bt_compound_curve_badge

def verify(ok,term):
    o=c.active_object;d=o.data
    d.update_tag();o.update_tag();c.view_layer.update()
    snap=lambda:(tuple((p.co[:] for s in d.splines for p in (s.points if s.type=="POLY" else s.bezier_points))),
                 d.extrude,d.offset,d.fill_mode,d.dimensions,tuple(s.use_cyclic_u for s in d.splines),tuple(c.selected_objects))
    before=snap()
    ret=bpy.ops.bt.check_step()
    assert ret==({"FINISHED"} if ok else {"CANCELLED"}) and term in state.feedback,(ret,state.feedback,state.inspection_actual)
    assert before==snap()

verify(True,"兩圈同向")
print("PARITY SAME:",state.feedback)
s.use_cyclic_u=False
verify(False,"開放")
s.use_cyclic_u=True
d.extrude=0
verify(False,"厚度")
d.extrude=.13
d.fill_mode="FRONT"
verify(False,"Both")
d.fill_mode="BOTH"
base_points=[p.co.copy() for p in s.points]
for p in s.points: p.co.x+=1.3
verify(False,"碰撞")
for p,b in zip(s.points,base_points): p.co=b

# Use the same native Edit Mode operator taught by the lesson.
for seq in d.splines:
    for p in seq.points: p.select=(seq==s)
bpy.ops.object.mode_set(mode="EDIT")
assert bpy.ops.curve.switch_direction()=={"FINISHED"}
bpy.ops.object.mode_set(mode="OBJECT")
verify(True,"真正通孔")
assert "兩圈同向" not in state.feedback
print("OPPOSITE:",state.feedback)
assert state.completed

alt=native(ring(4,2.15,1.95),tuple((x+.25,y-.08) for x,y in ring(4,.85,.83,True)),"BEZIER")
alt.data.extrude=.18
alt.data.offset=.022
verify(True,"真正通孔")
print("BEZIER OFFSET:",state.feedback)

# Exercise the independent geometry gate with a closed plug whose cap covers
# the declared inner contour: topology/controls alone do not certify the hole.
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=2.,depth=.26)
plug=c.active_object
result=validator._check_surface(plug.data,ring(32,2,2),ring(24,.87,.82),10)
assert not result.ok and "沒有真正穿透" in result.message,result
print("BLENDER_TUTOR_V0650_COMPOUND_CURVE_OK",bpy.app.version_string)
