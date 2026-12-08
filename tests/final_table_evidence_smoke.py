"""Fresh final desk checks evaluate the current assembly, not previous flags."""
from importlib import import_module
import os
from pathlib import Path
import sys
import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
xp=import_module(base+".xp")
c=bpy.context
bpy.ops.bt.start_lesson(lesson_key="table_basics")
state=c.scene.bt_lesson


def box(name,pos,sizes):
    bpy.ops.mesh.primitive_cube_add(location=pos)
    o=c.active_object; o.name=name; o.dimensions=sizes
    c.view_layer.update()
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return o


def check(ok,term=None):
    c.view_layer.update()
    snap=lambda:tuple((o.name,o.matrix_world.copy(),len(o.data.vertices),tuple(m.name for m in o.modifiers)) for o in c.scene.objects if o.type=="MESH")
    before=snap()
    got=bpy.ops.bt.check_step()
    assert got==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert term is None or term in state.feedback,state.feedback
    assert before==snap()


check(True)
top=box("Audited table",(0,0,2.15),(6,3.2,.3))
check(True);check(True)
legs=[box("First",(-2.5,-1.1,1),(.35,.35,2))]
check(True)
for x,y in ((2.5,-1.1),(-2.5,1.1),(2.5,1.1)):
    legs.append(box("Other",(x,y,1),(.35,.35,2)))
check(True)
bev=top.modifiers.new("Initially real","BEVEL")
bev.width=.05
check(True,"外緣實際")
assert state.step_index==6 and not state.completed
progress=tuple(state.step_done)
points=xp.profile().points
top.location.z=2.38
check(False,"有效角落 0")
top.location.z=2.15
legs[-1].location.x+=.64
extra=box("Spare aligned to an already supported corner",(-2.5,1.1,1),(.35,.35,2))
extra.location.z+=.28
check(False,"有效角落 3")
bpy.data.objects.remove(extra,do_unlink=True)
legs[-1].location.x-=.64
bev.show_viewport=False
check(False,"啟用且有效")
bev.show_viewport=True
group=top.vertex_groups.new(name="Taught limit variation")
bev.limit_method="VGROUP";bev.vertex_group=group.name
decoy=top.modifiers.new("Simple subdivision with no shape change","SUBSURF")
decoy.subdivision_type="SIMPLE";decoy.levels=1
check(False,"外緣真的被倒角")
assert state.step_index==6 and tuple(state.step_done)==progress and state.target==top and xp.profile().points==points
# Valid alternate: only upper tabletop edges have a nonzero bevel group.
group.add([v.index for v in top.data.vertices if v.co.z>0],1.,"REPLACE")
check(True,"四腳接合")
assert state.completed
before=xp.profile().points
assert before>=points and before-points in (0,35)
# A successful final check remains historical after edits. A *new* final
# check returns current failure but does not erase the historic completion.
top.modifiers.remove(bev)
check(False,"啟用且有效")
assert state.completed and xp.profile().points==before
print("BLENDER_TUTOR_V0690_FINAL_TABLE_EVIDENCE_OK",bpy.app.version_string)
