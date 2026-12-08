"""Native voxel remesh and deterministic sculpt-result fixtures via coach operators."""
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


from math import exp, hypot


def select(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def snapshot():
    return tuple((o.name, o.data.name, tuple(tuple(v.co) for v in o.data.vertices),
                  tuple(tuple(p.vertices) for p in o.data.polygons),
                  tuple((a.name, a.domain, a.data_type) for a in o.data.attributes),
                  tuple(a.value for a in o.data.attributes[".sculpt_mask"].data)
                  if ".sculpt_mask" in o.data.attributes else (),
                  tuple(tuple(x) for x in o.matrix_world), o.hide_get())
                 for o in sc.objects if o.type == "MESH")


def check(expect=True, text=None):
    bpy.context.view_layer.update()
    before = snapshot()
    r = bpy.ops.bt.check_step()
    msg = props.lesson_state(sc).feedback
    assert r == ({"FINISHED"} if expect else {"CANCELLED"}), msg
    assert before == snapshot(), "Lesson check edited a real learner datablock"
    if text:
        assert text in msg, msg


def change(obj, coords, fn):
    for v, coord in zip(obj.data.vertices, coords):
        v.co = fn(*coord)
    obj.data.update()


bpy.ops.bt.start_lesson(lesson_key="sculpt_base")
check(False,"32 × 16")
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
source = bpy.context.active_object
source.name = "Low-poly original, keep intact"
source.scale.z = .58
check(False,"編輯模式")
source.scale.z = 1
for v in source.data.vertices:
    v.co.z *= .58
source.data.update()
source_coords = [tuple(v.co) for v in source.data.vertices]
check(True,"已指定低面數")
check(False,"獨立副本")
bpy.ops.object.duplicate(linked=True)
linked = bpy.context.active_object
check(False,"獨立副本")
bpy.data.objects.remove(linked, do_unlink=True)
select(source)
bpy.ops.object.duplicate(linked=False)
work = bpy.context.active_object
work.name = "Designated paperweight practice"
work.location.x = .25
check(False,"同位置")
work.location.x = 0
check(True,"已指定獨立副本")
assert sc.bt_sculpt_base.practice_target == work
source.hide_set(True)

work.data.remesh_voxel_size = .075
check(False,"太疏")
assert bpy.ops.object.voxel_remesh() == {"FINISHED"}
remeshed = [tuple(v.co) for v in work.data.vertices]
assert len(remeshed) > 900
check(True,"封閉練習網格")
check(False,"頂部中央")
change(work,remeshed,lambda x,y,z:(x,y,z*.73))
check(False,"底部")
change(work,remeshed,lambda x,y,z:(x,y,min(z,.425)))
check(True,"找到寬頂")
assert sc.bt_sculpt_base.completed
wide_top = [tuple(v.co) for v in work.data.vertices]

bpy.ops.bt.start_lesson(lesson_key="sculpt_detail")
bpy.ops.object.duplicate()
wrong_work = bpy.context.active_object
check(False,"同一個雕刻副本")
bpy.data.objects.remove(wrong_work, do_unlink=True)
select(work)
check(True,"找到寬頂")
assert sc.bt_sculpt_detail.target == work
check(False,"找不到 Sculpt Mask")
work.data.attributes.new(".sculpt_mask","FLOAT","POINT")

def mask_values(fn):
    attr = work.data.attributes[".sculpt_mask"]
    for i,co in enumerate(wide_top):
        attr.data[i].value = fn(*co)
    work.data.update()

mask_values(lambda *_: .95)
check(False,"右側中央")
mask_values(lambda x,y,z: .92 if z>.23 and hypot(x,y)<.32 else 0)
check(True,"右側中央仍可雕")
check(False,"右側還沒形成")

def side_notch(x,y,z, mirror):
    rem = .157 * exp(-((y/.17)**2+(z/.16)**2))
    if x>.55:
        x -= rem
    if mirror and x<-.55:
        x += rem
    return x,y,z

change(work,wide_top,lambda x,y,z:side_notch(x,y,z,True))
check(False,"另一側也變形")
change(work,wide_top,lambda x,y,z:side_notch(x,y,z,False))
check(True,"局部凹點")
assert sc.bt_sculpt_detail.completed and sc.bt_sculpt_base.completed
assert source_coords == [tuple(v.co) for v in source.data.vertices]
out = os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
before = snapshot()
bpy.ops.bt.reset_lesson()
assert before == snapshot() and sc.bt_sculpt_base.completed and not sc.bt_sculpt_detail.started
print("BLENDER_TUTOR_V0120_SCULPT_OK", bpy.app.version_string)
