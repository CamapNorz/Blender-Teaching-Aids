"""Build a two-view lesson result via two actual workflows and run sidebar checks."""
import importlib
import os
from pathlib import Path
import sys

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
lessons=importlib.import_module(base+".lessons")
refs=importlib.import_module(base+".visual_refs")
catalog=importlib.import_module(base+".catalog")
sc=bpy.context.scene


def check(passes,word):
    bpy.context.view_layer.update()
    before=tuple((o.name,tuple(o.matrix_world.translation),tuple(tuple(v.co) for v in o.data.vertices),
                  tuple(m.name for m in o.modifiers)) for o in sc.objects if o.type=="MESH")
    expected={"FINISHED"} if passes else {"CANCELLED"}
    assert bpy.ops.bt.check_step()==expected,sc.bt_reference_stand.feedback
    assert word in sc.bt_reference_stand.feedback,sc.bt_reference_stand.feedback
    after=tuple((o.name,tuple(o.matrix_world.translation),tuple(tuple(v.co) for v in o.data.vertices),
                 tuple(m.name for m in o.modifiers)) for o in sc.objects if o.type=="MESH")
    assert before==after


def select(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active=o


def raw_stand():
    section=[(-1.5,0),(1.5,0),(1.5,2),(0,2),(0,1),(-1.5,1)]
    vertices=[(x-5,y-3,z-1) for x in (-2,2) for y,z in section]
    faces=[tuple(reversed(range(6))),tuple(range(6,12))]
    faces.extend((i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6))
    mesh=bpy.data.meshes.new("Extruded section")
    mesh.from_pydata(vertices,[],faces)
    o=bpy.data.objects.new("Offset pivot stand",mesh)
    sc.collection.objects.link(o)
    o.location=(5,3,1)
    select(o)
    return o


def cube(name,center,dims):
    bpy.ops.mesh.primitive_cube_add(location=center)
    o=bpy.context.object
    o.name=name
    o.dimensions=dims
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return o


def cut(o,tool,name):
    cutter=o.modifiers.new(name,"BOOLEAN")
    cutter.operation="DIFFERENCE"
    cutter.object=tool
    tool.hide_set(True)
    select(o)
    return cutter


assert catalog.track_for("reference_stand")=="FOUND" and len(lessons.COURSE_ORDER)>=28
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert sc.bt_lesson.started
bpy.ops.bt.start_lesson(lesson_key="reference_stand")
base_block=cube("Stock cube",(0,0,0),(2,2,2))
check(False,"寬 4、深 3")
base_block.dimensions=(4,3,1)
check(False,"對準世界座標")
base_block.location.z=.5
check(True,"基準位置")
assert sc.bt_reference_stand.target==base_block
check(False,"頂部要到 Z 2")
base_block.dimensions.z=2
base_block.location.z=1
check(False,"右視")
assert "Y -" in sc.bt_reference_stand.inspection_actual

tool=cube("Boolean cutter",(0,-1,2),(5,2,2))
cut(base_block,tool,"Cut step from block")
hole=cube("Small notch hidden in silhouettes",(0,.54,2.1),(.5,.5,.65))
notch=cut(base_block,hole,"Local notch behind silhouette")
check(False,"兩級平台的表面")
assert "Z 2" in sc.bt_reference_stand.inspection_actual
base_block.modifiers.remove(notch)
check(True,"均通過")
assert sc.bt_reference_stand.completed and sc.bt_lesson.started

bpy.ops.bt.reset_lesson()
bpy.ops.bt.start_lesson(lesson_key="reference_stand")
o=raw_stand()
check(True,"基準位置")
# A transform mirrored along X changes winding mathematically, not the
# physical shape. Maintain the displaced pivot and keep all signs deliberate.
o.scale.x=-1
o.location.x=-5
check(True,"均通過")
o.scale.x=1
o.location.x=5
o.scale.y=-1
o.location.y=-3
check(False,"右視")

key="STAND_REFERENCE"
assert all(refs.for_step(k)==key for k in ("stand_footprint","stand_silhouette"))
pre=refs._preview(key)
assert pre is not None and min(pre.image_size)>=128
assert "0" in " ".join(refs.CARDS[key].what_to_look_for)
print("BLENDER_TUTOR_V0290_REFERENCE_STAND_OK",bpy.app.version_string)
