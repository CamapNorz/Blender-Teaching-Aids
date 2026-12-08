"""Real Blender Boolean and Bevel stack, including actual wrong-order geometry."""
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
assert len(import_module(base+".lessons").COURSE_ORDER)>=42
assert import_module(base+".catalog").track_for("paired_panel")=="PANEL"
assert import_module(base+".lesson_search").results("修改器順序")==("paired_panel",)
sc=bpy.context.scene
state=sc.bt_paired_panel
bpy.ops.mesh.primitive_cube_add()
panel=bpy.context.object
for v in panel.data.vertices:
    v.co.x*=2
    v.co.z*=.15
panel.data.update()
bpy.ops.bt.start_lesson(lesson_key="paired_panel")

def cutter(x):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.32,depth=1,location=(x,0,0))
    o=bpy.context.object
    o.hide_set(True)
    return o

left,right=cutter(-.9),cutter(.9)
panel.select_set(True)
bpy.context.view_layer.objects.active=panel

def difference(o):
    m=panel.modifiers.new("Difference", "BOOLEAN")
    m.operation="DIFFERENCE"
    m.solver="EXACT"
    m.object=o
    return m

def check(ok,phrase):
    bpy.context.view_layer.update()
    snap=lambda: (tuple(tuple(v.co) for v in panel.data.vertices),
                  tuple((m.name,m.type,m.show_viewport) for m in panel.modifiers),
                  tuple(tuple(o.location) for o in (left,right)))
    before=snap()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert phrase in state.feedback,state.feedback
    assert before==snap()

a=difference(left)
b=difference(right)
right.scale.z=.23
right.location.z=.15
check(False,"第 2 個孔還沒")
right.scale.z=1
right.location.z=0
right.location.y=.6
check(False,"第 2 個孔還沒")
right.location.y=0
check(True,"兩個分立圓孔")
assert state.target==panel
check(False,"Bevel")
rim=panel.modifiers.new("Rim","BEVEL")
rim.affect="EDGES"; rim.offset_type="OFFSET"; rim.width=.045
rim.segments=1; rim.limit_method="ANGLE"; rim.angle_limit=radians(30)
bpy.ops.object.modifier_move_to_index(modifier=rim.name,index=0)
check(False,"孔緣沒有")
# The wrong order really has an outside chamfer, despite the square new holes.
qa=import_module(base+".panel_stack_checks")
ev=panel.evaluated_get(bpy.context.evaluated_depsgraph_get())
m=ev.to_mesh()
try:
    from mathutils.bvhtree import BVHTree
    geo=BVHTree.FromPolygons([v.co for v in m.vertices],[p.vertices[:] for p in m.polygons])
    assert qa._chamfer(geo,[(2.45,0,-1,0),(0,1.45,0,-1)])[0]
    assert not qa._chamfer(geo,[(-.9,0,*qa._VECTORS[0])])[0]
finally:
    ev.to_mesh_clear()
assert "Boolean 下方" in state.inspection_suggestion
bpy.ops.object.modifier_move_to_index(modifier=rim.name,index=2)
rim.width=.008
check(False,"孔緣沒有")
rim.width=.045
check(True,"孔緣及面板外緣")
assert state.completed and len(panel.data.vertices)==8

bpy.ops.bt.go_to_step(step_index=1)
cutters=bpy.data.collections.new("Independent cutter group")
sc.collection.children.link(cutters)
for o in (left,right):
    cutters.objects.link(o)
panel.modifiers.remove(b)
a.operand_type="COLLECTION"
a.collection=cutters
rim.segments=2
check(True,"孔緣及面板外緣")
print("BLENDER_TUTOR_V0450_PANEL_STACK_OK",bpy.app.version_string)
