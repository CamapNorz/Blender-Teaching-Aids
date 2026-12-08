"""Boolean panel and independent clean handoff via the lesson operators."""
import importlib
import os
import sys

import bpy
from pathlib import Path

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
sc=bpy.context.scene


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj


def snapshot():
    return [(o.name,tuple(o.location),o.data.name if o.data else "",
             tuple((m.name,m.type) for m in o.modifiers)) for o in sc.objects]


def result(good=True,phrase=None):
    bpy.context.view_layer.update()
    before=snapshot()
    r=bpy.ops.bt.check_step()
    assert r==({"FINISHED"} if good else {"CANCELLED"}),props.lesson_state(sc).feedback
    assert before==snapshot(),"Validation changed geometry or source data"
    if phrase:
        assert phrase in props.lesson_state(sc).feedback,props.lesson_state(sc).feedback


bpy.ops.mesh.primitive_cube_add()
plate=bpy.context.active_object
bpy.ops.bt.start_lesson(lesson_key="cable_panel")
result()
result(False,"原板")
for v in plate.data.vertices:
    v.co.x*=2
    v.co.z*=.15
plate.data.update()
result()
result(False,"圓柱")
bpy.ops.mesh.primitive_cylinder_add(vertices=32)
cutter=bpy.context.active_object
cutter.scale=(.4,.4,.04)
result(False,"兩端")
cutter.scale.z=1
cutter.location.x=.31
result(False,"置中")
cutter.location.x=0
result(True,"位置")
result(False,"面板")
activate(plate)
result(False,"Boolean")
m=plate.modifiers.new("Course Difference","BOOLEAN")
m.object=cutter
m.operation="UNION"
result(False,"Difference")
m.operation="DIFFERENCE"
m.solver="EXACT"
cutter.hide_set(True)
result(True,"貫穿")
assert sc.bt_cable_panel.completed and len(plate.data.vertices)==8 and len(plate.modifiers)==1

bpy.ops.bt.start_lesson(lesson_key="bake_panel")
result(True,"貫穿")
assert sc.bt_bake_panel.target==plate
result(False,"工作副本")
bpy.ops.object.duplicate(linked=True)
copy=bpy.context.active_object
result(False,"共用網格")
copy.data=copy.data.copy()
copy.location.x=5
result(False,"原位")
copy.location.x=0
result(True,"副本就緒")
result(False,"還有修改器")
copy.location.x=5
bpy.context.view_layer.update()
bpy.ops.object.modifier_apply(modifier=copy.modifiers[0].name)
result(False,"沒有保留")
# Make a valid independent copy in-place and apply only its Boolean.
activate(plate)
bpy.ops.object.duplicate(linked=False)
copy=bpy.context.active_object
bpy.ops.object.modifier_apply(modifier=copy.modifiers[0].name)
result(False,"太接近")
copy.location.x=5
result(True,"交件網格通過")
assert sc.bt_bake_panel.completed and sc.bt_cable_panel.completed
assert len(copy.modifiers)==0 and len(plate.modifiers)==1 and plate.modifiers[0].object==cutter
out=os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
before=snapshot()
bpy.ops.bt.reset_lesson()
assert not sc.bt_bake_panel.started and sc.bt_cable_panel.completed and before==snapshot()
print("BLENDER_TUTOR_V060_PANEL_OK",bpy.app.version_string)
