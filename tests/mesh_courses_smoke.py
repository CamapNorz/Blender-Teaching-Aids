"""Run from source or installed extension; verifies behavior through panel operators."""
import importlib
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
INSTALLED = os.environ.get("BT_INSTALLED_MODULE")
if not INSTALLED:
    sys.path.insert(0, str(ROOT))
mod = importlib.import_module(INSTALLED or "blender_tutor")
checks = importlib.import_module(mod.__name__ + ".exercise_checks")
if not INSTALLED:
    mod.register()
assert hasattr(bpy.context.scene, "bt_mesh_basics"), "Extension did not enable"
sc = bpy.context.scene


def add_cube():
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.mesh.primitive_cube_add()
    return bpy.context.object


def edit_bm(obj):
    return bmesh.from_edit_mesh(obj.data)


def select(bm, obj, mode, part):
    mode_keys = {"VERT": (True, False, False), "EDGE": (False, True, False), "FACE": (False, False, True)}
    bpy.context.scene.tool_settings.mesh_select_mode = mode_keys[mode]
    bm.select_mode = {mode}
    for seq in (bm.faces, bm.edges, bm.verts):
        for element in seq:
            element.select = False
    if part is not None:
        part.select_set(True)
        bm.select_flush_mode()
    bmesh.update_edit_mesh(obj.data)


def top_face(bm):
    return next(face for face in bm.faces if all(v.co.z > .98 for v in face.verts))


def active_check(expected=True, phrase=None):
    target = bpy.context.active_object
    before = None
    if target and target.type == "MESH" and target.mode == "EDIT":
        before = tuple(tuple(v.co) for v in edit_bm(target).verts)
    result = bpy.ops.bt.check_step()
    assert result == ({"FINISHED"} if expected else {"CANCELLED"}), result
    key = sc.bt_active_lesson
    state = {"table_basics":sc.bt_lesson,"mesh_basics":sc.bt_mesh_basics,"crate":sc.bt_crate}[key]
    if phrase:
        assert phrase in state.feedback, state.feedback
    if before is not None:
        assert before == tuple(tuple(v.co) for v in edit_bm(target).verts), "check altered geometry"
    return state


# Existing table selection and progress must survive switching courses.
bpy.ops.bt.start_lesson(lesson_key="table_basics")
active_check()
table = sc.bt_lesson
assert table.step_index == 1 and table.step_done[0]

bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
bpy.ops.mesh.primitive_plane_add()
active_check(False,"不是未編輯")
cube = add_cube()
active_check(True,"已指定")
assert sc.bt_mesh_basics.target == cube
assert bpy.ops.bt.go_to_step(step_index=4) == {"CANCELLED"}
active_check(False,"編輯模式")
bpy.ops.object.mode_set(mode="EDIT")
bm = edit_bm(cube)
select(bm,cube,"EDGE",None)
active_check(False,"上排 1")
assert bpy.ops.bt.show_hint() == {"FINISHED"} and sc.bt_mesh_basics.feedback_kind == "HINT"
select(bm,cube,"VERT",next(iter(bm.verts)))
active_check(True,"頂點")
edge = next(e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z) > 1.5)
select(bm,cube,"EDGE",edge)
active_check(True,"邊")
select(bm,cube,"FACE",top_face(bm))
active_check(True,"面")
active_check(False,"環切")
fake=bm.copy()
bmesh.ops.subdivide_edges(fake,edges=list(fake.edges),cuts=1,use_grid_fill=True)
assert not checks._center_loop(fake).ok
fake.free()
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.0001,plane_co=(0,0,.35),plane_no=(0,0,1))
bmesh.update_edit_mesh(cube.data)
active_check(False,"沒有水平置中")
for v in bm.verts:
    if abs(v.co.z-.35) < .001:
        v.co.z=0
bmesh.update_edit_mesh(cube.data)
for f in bm.faces:
    f.normal_flip()
bmesh.update_edit_mesh(cube.data)
active_check(False,"面全部朝內")
assert "+8" not in sc.bt_mesh_basics.inspection_actual and "−8" in sc.bt_mesh_basics.inspection_actual.replace("-", "−")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
active_check(True,"水平環切通過")
assert sc.bt_mesh_basics.completed

# Switching back without modifying the table state.
bpy.ops.bt.start_lesson(lesson_key="table_basics")
assert sc.bt_lesson.step_index == 1 and sc.bt_lesson.step_done[0] and not sc.bt_lesson.completed
bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
assert sc.bt_mesh_basics.completed

# Crate must keep the outer rim and extrude connected vertical inner walls.
bpy.ops.bt.start_lesson(lesson_key="crate")
crate = add_cube()
active_check()
bpy.ops.object.mode_set(mode="EDIT")
bm = edit_bm(crate)
side = next(f for f in bm.faces if abs(f.normal.x) > .9)
select(bm,crate,"FACE",side)
active_check(False,"側面或底面")
face = top_face(bm)
select(bm,crate,"FACE",face)
active_check()
active_check(False,"內插面")
bmesh.ops.inset_region(bm,faces=[face],thickness=.25,use_even_offset=True)
bm.normal_update()
bmesh.update_edit_mesh(crate.data)
active_check(True,"邊框")
inner = next(f for f in bm.faces if checks._plane_face(f,1,.75))
for v in inner.verts:
    v.co.z -= .6
bmesh.update_edit_mesh(crate.data)
active_check(False,"垂直內壁")
for v in inner.verts:
    v.co.z += .6
new_faces=bmesh.ops.extrude_discrete_faces(bm,faces=[inner])["faces"]
floor=new_faces[0]
for v in floor.verts:
    v.co.z -= .6
bm.normal_update()
bmesh.update_edit_mesh(crate.data)
active_check(True,"四片內壁")
loose=bm.verts.new((9,9,9))
bmesh.update_edit_mesh(crate.data)
active_check(False,"游離點")
bm.verts.remove(loose)
fake=bm.copy()
bmesh.ops.create_cube(fake,size=.1,matrix=Matrix.Translation((0,0,4)))
fake.normal_update()
assert not checks._crate_recess(fake,True).ok
fake.free()
bmesh.update_edit_mesh(crate.data)
active_check(True,"收納箱完成")
assert sc.bt_crate.completed

bpy.ops.object.mode_set(mode="OBJECT")
objects_before = set(sc.objects.keys())
bpy.ops.bt.reset_lesson()
assert set(sc.objects.keys()) == objects_before and not sc.bt_crate.started and sc.bt_crate.target is None
assert sc.bt_mesh_basics.completed and sc.bt_mesh_basics.target==cube
assert sc.bt_lesson.step_index == 1
outfile = os.environ.get("BT_QA_SAVE")
if outfile:
    bpy.ops.wm.save_as_mainfile(filepath=outfile)
if not INSTALLED:
    mod.unregister()
print("BLENDER_TUTOR_V030_COURSES_OK",bpy.app.version_string)
