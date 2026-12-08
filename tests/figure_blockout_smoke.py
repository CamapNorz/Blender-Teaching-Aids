"""Native object editing tests for both round and boxy six-volume figures."""
from importlib import import_module
import os
from pathlib import Path
import sys

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
lessons=import_module(base+".lessons")
cat=import_module(base+".catalog")
sc=bpy.context.scene


def shape(name,pos,dims,rounded):
    if rounded:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=pos)
    else:
        bpy.ops.mesh.primitive_cube_add(location=pos)
    o=bpy.context.object
    o.name=name
    o.dimensions=dims
    bpy.context.view_layer.update()
    return o


def select(body,*members):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (*members,body):
        o.select_set(True)
    bpy.context.view_layer.objects.active=body


def check(expected,word):
    bpy.context.view_layer.update()
    selected=tuple(bpy.context.selected_objects)
    def model():
        return tuple((o.name,tuple(o.matrix_world.translation),tuple(o.dimensions),o.data,
                      tuple(tuple(v.co) for v in o.data.vertices)) for o in selected)
    before=model()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if expected else {"CANCELLED"}),sc.bt_figure_blockout.feedback
    assert word in sc.bt_figure_blockout.feedback,sc.bt_figure_blockout.feedback
    assert model()==before and tuple(bpy.context.selected_objects)==selected


assert cat.track_for("figure_blockout")=="ORGANIC" and len(lessons.COURSE_ORDER)==34
bpy.ops.bt.start_lesson(lesson_key="table_basics")
bpy.ops.bt.start_lesson(lesson_key="figure_blockout")
state=sc.bt_figure_blockout
body=shape("One",(0,0,2.35),(1.4,.78,1.85),True)
head=shape("Two",(0,0,3.80),(1.08,.92,1.18),True)
select(body,head)
head.location.x=.6
check(False,"上方中央")
head.location.x=0
check(True,"接著排四肢")
assert state.target==body and state.practice_target==head

al=shape("Unnumbered arm",(-.89,0,2.36),(.53,.58,1.4),True)
# Use native linked duplication for one body pair; no "independent data" rule here.
bpy.ops.object.duplicate(linked=True)
ar=bpy.context.object
ar.location.x=.89
ll=shape("Other left",(-.39,0,.72),(.56,.65,1.44),True)
lr=shape("Other right",(.39,0,.72),(.56,.65,1.44),True)
select(body,head,al,ar,ll)
check(False,"只選 6")
bpy.ops.mesh.primitive_plane_add(location=lr.location)
plane=bpy.context.object
select(body,head,al,ar,ll,plane)
check(False,"封閉立體")
select(body,head,al,ar,ll,lr)
ar.location.x=-.95
check(False,"同一側")
ar.location.x=.89
ar.location.y=.30
check(False,"差太多")
assert "前後差 0.30" in state.inspection_actual
ar.location.y=0
lr.location.z+=.17
check(False,"同一水平")
lr.location.z-=.17
al.location.x=-1.13
check(False,"差太多")
al.location.x=-.89
head.name="Named any way"
check(True,"六件大形可分辨")
assert state.completed and sc.bt_lesson.started and al.data==ar.data

# The same blockout can have very different shapes and total scale.
bpy.ops.bt.reset_lesson()
bpy.ops.bt.start_lesson(lesson_key="figure_blockout")
offset=(3.0,2.0,1.5)
def alt(name,loc,dims):
    return shape(name,tuple(x+y*.85 for x,y in zip(offset,loc)),tuple(d*.85 for d in dims),False)
body=alt("Block A",(0,0,2.18),(1.5,.92,1.7))
head=alt("Block B",(0,.13,3.50),(1.34,1.02,.95))
select(body,head)
check(True,"接著排四肢")
arms=[alt(f"Block arm {sign}",(sign*.89,.11,2.22),(.45,.55,1.1)) for sign in (-1,1)]
legs=[alt(f"Block leg {sign}",(sign*.40,.01,.69),(.60,.78,1.38)) for sign in (-1,1)]
select(body,head,*arms,*legs)
check(True,"六件大形可分辨")
print("BLENDER_TUTOR_V0350_FIGURE_BLOCKOUT_OK",bpy.app.version_string)
