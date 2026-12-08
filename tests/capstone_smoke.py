"""Integrated capstone via distinct modeling paths and real Blender UV operators."""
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



def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def picture():
    return tuple((o.name, tuple(o.location), tuple(o.scale), tuple(o.rotation_euler),
                  o.data.name, tuple(tuple(v.co) for v in o.data.vertices),
                  tuple(tuple(p.vertices) for p in o.data.polygons),
                  tuple((m.name, m.type) for m in o.modifiers))
                 for o in sc.objects if o.type == "MESH")


def check(expect=True, text=None):
    bpy.context.view_layer.update()
    snap = picture()
    status = bpy.ops.bt.check_step()
    msg = props.lesson_state(sc).feedback
    assert status == ({"FINISHED"} if expect else {"CANCELLED"}), msg
    assert snap == picture(), "Validator changed original mesh or model setup"
    if text:
        assert text in msg, msg


def cube(name, center, size):
    bpy.ops.mesh.primitive_cube_add(location=center)
    obj = bpy.context.active_object
    obj.name = name
    for v in obj.data.vertices:
        v.co = [v.co[i]*size[i]*.5 for i in range(3)]
    obj.data.update()
    return obj


def cavity(base, name, center, size):
    c = cube(name, center, size)
    c.display_type = "WIRE"
    c.hide_render = True
    c.hide_set(True)
    mod = base.modifiers.new(name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = c
    return c


def manual_surface():
    # Mesh-only alternative, built from boundary quads of solid cells, with asymmetric
    # recesses, different floor depths and different dimensions from the Boolean asset.
    from itertools import product
    xyz = ((-1.8,-1.55,-.30,.05,1.45,1.7),
           (-1.25,-.92,.85,1.13), (0,.18,.29,.8))
    cells = set(product(*(range(len(edge)-1) for edge in xyz)))
    for x,start in ((1,1),(3,2)):
        cells.difference_update((x,1,z) for z in range(start,3))
    verts, faces, ind = [], [], {}
    for block in sorted(cells):
        for axis in range(3):
            for direction in (-1,1):
                nb = tuple(x + (direction if i == axis else 0) for i,x in enumerate(block))
                if nb in cells:
                    continue
                a,b = (axis+1)%3, (axis+2)%3
                face = []
                order = [(0,0),(1,0),(1,1),(0,1)]
                if direction < 0:
                    order.reverse()
                for u,v in order:
                    pos = list(block)
                    pos[axis] += direction > 0
                    pos[a] += u
                    pos[b] += v
                    co = tuple(xyz[i][k] for i,k in enumerate(pos))
                    if co not in ind:
                        ind[co] = len(verts)
                        verts.append(co)
                    face.append(ind[co])
                faces.append(face)
    me = bpy.data.meshes.new("Modeling from surface quads")
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new("Mesh-only organizer", me)
    sc.collection.objects.link(obj)
    obj.location = (7, 0, 0)
    activate(obj)
    return obj


bpy.ops.bt.start_lesson(lesson_key="organizer_form")
base = cube("Organizer editable original", (0,0,0), (3.6,2,1))
check(True, "草圖")
check(False, "0 格")
first = cavity(base, "Left open pocket", (-.80,0,.35), (1.35,1.5,1))
activate(base)
check(False, "1 格")
second = cavity(base, "Right open pocket", (.82,0,.30), (1.25,1.45,1.9))
activate(base)
check(False, "1 格")   # the second pocket is a through-hole, not a recess
second.scale.z = .47
second.location.x = .40
second.scale.x = 1.45
check(False, "1 格")   # overlapping cutters wipe out the internal divider
second.location.x = .82
second.scale.x = 1
bevel = base.modifiers.new("Optional roundover", "BEVEL")
bevel.width = .028
bevel.segments = 2
check(True, "2 格")  # same lesson accepts a live roundover
assert sc.bt_organizer_form.completed
base.modifiers.remove(bevel)
assert len(base.modifiers) == 2

bpy.ops.bt.reset_lesson()
bpy.ops.bt.start_lesson(lesson_key="organizer_form")
alternate = manual_surface()
check()
check(True, "2 格")
assert sc.bt_organizer_form.completed and not alternate.modifiers

activate(base)
bpy.ops.bt.start_lesson(lesson_key="organizer_delivery")
check(True, "2 格")
assert sc.bt_organizer_delivery.target == base
check(False, "獨立 Mesh")
bpy.ops.object.duplicate(linked=True)
linked = bpy.context.active_object
check(False, "獨立 Mesh")
bpy.data.objects.remove(linked, do_unlink=True)
activate(base)
bpy.ops.object.duplicate()
copy = bpy.context.active_object
check(False, "純網格")
assert bpy.ops.object.convert(target="MESH") == {"FINISHED"}
copy = bpy.context.active_object
copy.name = "Organizer UV-ready delivery"
copy.location.x += .3
check(False, "位置")
copy.location.x -= .3
idx = max(copy.data.vertices, key=lambda v: v.co.z).index
old_z = copy.data.vertices[idx].co.z
copy.data.vertices[idx].co.z = old_z + .21
copy.data.update()
check(False, "形狀不一致")
copy.data.vertices[idx].co.z = old_z
copy.data.update()
check(True, "獨立網格")
check(False, "重疊")
# Rebuild a clean UV map using actual Blender Edit Mode operators.
for layer in list(copy.data.uv_layers):
    copy.data.uv_layers.remove(layer)
check(False, "沒有")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
assert bpy.ops.uv.smart_project(island_margin=.03) == {"FINISHED"}
assert bpy.ops.uv.pack_islands(rotate=False, scale=True, shape_method="AABB",
                               margin_method="FRACTION", margin=.01) == {"FINISHED"}
bpy.ops.object.mode_set(mode="OBJECT")
layer = copy.data.uv_layers.active
uv = layer.uv[0].vector.copy()
layer.uv[0].vector = (1.1,0)
check(False, "超出")
layer.uv[0].vector = uv
tri = copy.data.polygons[0]
old = [layer.uv[i].vector.copy() for i in tri.loop_indices]
for i in tri.loop_indices:
    layer.uv[i].vector = (0,0)
check(False, "塌成線")
for i,x in zip(tri.loop_indices,old):
    layer.uv[i].vector = x
check(True, "未找到面積重疊")
assert sc.bt_organizer_form.completed and sc.bt_organizer_delivery.completed
assert len(base.modifiers) == 2 and not copy.modifiers
out = os.environ.get("BT_QA_SAVE")
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
before = picture()
bpy.ops.bt.reset_lesson()
assert before == picture() and sc.bt_organizer_form.completed and not sc.bt_organizer_delivery.started
print("BLENDER_TUTOR_V0110_CAPSTONE_OK", bpy.app.version_string)
