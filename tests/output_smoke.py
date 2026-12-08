"""Realtime source/pivot/UV and print DFM; native GLB exercise uses an explicit QA-only path."""
import importlib
import os
import sys
from pathlib import Path

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
sc=bpy.context.scene


from math import radians
from mathutils import Matrix, Vector


def select(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def mesh_snapshot():
    return tuple((o.name, o.data.name, tuple(tuple(v.co) for v in o.data.vertices),
                  tuple(tuple(p.vertices) for p in o.data.polygons),
                  tuple(m.name for m in o.modifiers), tuple(tuple(r) for r in o.matrix_world),
                  tuple(tuple(v.vector) for v in o.data.uv_layers.active.uv)
                  if o.data.uv_layers.active else ()) for o in sc.objects if o.type == "MESH")


def check(expect=True, text=None):
    bpy.context.view_layer.update()
    before = mesh_snapshot()
    status = bpy.ops.bt.check_step()
    msg = props.lesson_state(sc).feedback
    assert status == ({"FINISHED"} if expect else {"CANCELLED"}), msg
    assert before == mesh_snapshot()
    if text:
        assert text in msg, msg


def cube(name, loc, xyz):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name=name
    for v in obj.data.vertices:
        v.co = [a*b*.5 for a,b in zip(v.co,xyz)]
    obj.data.update()
    return obj


def pack(obj):
    select(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=.025)
    bpy.ops.uv.pack_islands(rotate=False, scale=True, shape_method="AABB",
                           margin_method="FRACTION", margin=.01)
    bpy.ops.object.mode_set(mode="OBJECT")


bpy.ops.bt.start_lesson(lesson_key="realtime_prop")
source = cube("QA real-time editable", (3,4,2), (3,2,1))
source.rotation_euler.z = radians(22)
source.scale = (1.2,.8,1.1)
bevel = source.modifiers.new("Editable bevel", "BEVEL")
bevel.width = .075
bevel.segments = 3
check(True,"已指定")
check(False,"獨立")
bpy.ops.object.duplicate()
active = bpy.context.active_object
check(False,"獨立")
bpy.ops.object.convert(target="MESH")
active = bpy.context.active_object
active.name="QA realtime export candidate"
# Test budget first, even with identical geometric surfaces.
dense = active.copy()
dense.data = active.data.copy()
sc.collection.objects.link(dense)
select(dense)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.subdivide(number_cuts=8)
bpy.ops.object.mode_set(mode="OBJECT")
check(False,"2000")  # over the 2000 triangular face cap
bpy.data.objects.remove(dense,do_unlink=True)
select(active)
old_x = active.location.x
active.location.x = old_x + .8
check(False,"外形")
active.location.x = old_x
check(True,"三角面")
check(False,"Apply Rotation")
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
check(False,"底部中央")
lo = Vector(tuple(min(v.co[i] for v in active.data.vertices) for i in range(3)))
hi = Vector(tuple(max(v.co[i] for v in active.data.vertices) for i in range(3)))
pivot = Vector(((hi.x+lo.x)/2,(hi.y+lo.y)/2,lo.z))
active.data.transform(Matrix.Translation(-pivot))
active.location += pivot
active.data.update()
for uv in list(active.data.uv_layers):
    active.data.uv_layers.remove(uv)
check(False,"UV Map")
pack(active)
check(True,"原點與變換")
assert sc.bt_realtime_prop.completed and len(source.modifiers)==1
qa_glb = os.environ.get("BT_QA_GLB")
if qa_glb:
    select(active)
    bpy.context.view_layer.update()
    expect_size = active.dimensions.copy()
    expect_position = active.matrix_world.translation.copy()
    active.data.calc_loop_triangles()
    expected_triangles = len(active.data.loop_triangles)
    assert bpy.ops.export_scene.gltf(filepath=qa_glb, export_format="GLB",
                                     use_selection=True) == {"FINISHED"}
    objs = set(sc.objects)
    assert bpy.ops.import_scene.gltf(filepath=qa_glb) == {"FINISHED"}
    imported = set(sc.objects) - objs
    assert len(imported) == 1
    item = imported.pop()
    bpy.context.view_layer.update()
    item.data.calc_loop_triangles()
    assert item.type=="MESH" and len(item.data.loop_triangles) == expected_triangles
    assert item.data.uv_layers.active and (item.dimensions-expect_size).length<.0001
    assert (item.matrix_world.translation-expect_position).length<.0001
    bpy.data.objects.remove(item, do_unlink=True)
    print("BLENDER_TUTOR_V013_ACTUAL_GLB_ROUNDTRIP_OK")

bpy.ops.bt.start_lesson(lesson_key="print_tray")
base = cube("Centered print tray test", (0,0,0), (30,20,6))
sc.unit_settings.system = "NONE"
check(False,"Metric")
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 1.0
check(False,"Unit Scale")
sc.unit_settings.scale_length = .001
base.scale.x=1.3
check(False,"套用")
base.scale.x=1
check(True,"30.0")
check(False,"找不到開口")
cut = cube("Editable tray pocket", (0,0,2), (18,11,7.1))
mod = base.modifiers.new("Independent pocket", "BOOLEAN")
mod.solver="EXACT"
mod.operation="DIFFERENCE"
mod.object=cut
cut.hide_set(True)
select(base)
check(False,"最薄")  # 1.45 mm floor rejects
cut.location.z=.2
check(False,"找不到開口")  # actual through-hole
cut.location.z=2.7
cut.scale.x=1.56
check(False,"最薄")  # side close to 0.96 mm
cut.scale.x=1
check(True,"達到小樣目標")
# Same physical dimensions encoded as half-size geometry in a .002-m unit scene.
old_coords = [v.co.copy() for v in base.data.vertices]
old_cutter = [v.co.copy() for v in cut.data.vertices]
cut.location *= .5
for v,co in zip(base.data.vertices, old_coords):
    v.co=co*.5
for v,co in zip(cut.data.vertices,old_cutter):
    v.co=co*.5
base.data.update(); cut.data.update()
sc.unit_settings.scale_length=.002
check(True,"切片器回讀")
assert sc.bt_print_tray.completed
out = os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
before=mesh_snapshot()
bpy.ops.bt.reset_lesson()
assert sc.bt_realtime_prop.completed and not sc.bt_print_tray.started and before==mesh_snapshot()
print("BLENDER_TUTOR_V0130_OUTPUT_OK", bpy.app.version_string)
