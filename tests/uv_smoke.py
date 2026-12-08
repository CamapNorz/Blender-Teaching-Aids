"""Native unwrap/pack, real overlap and generated checker QA."""
import importlib
import os
import sys
from pathlib import Path

import bmesh
import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
uvchecks=importlib.import_module(base+".uv_checks")
sc=bpy.context.scene


def check(ok=True,phrase=None):
    r=bpy.ops.bt.check_step()
    feedback=props.lesson_state(sc).feedback
    assert r==({"FINISHED"} if ok else {"CANCELLED"}),feedback
    if phrase:
        assert phrase in feedback,feedback


def pack():
    return bpy.ops.uv.pack_islands(rotate=False,scale=True,shape_method="AABB",margin_method="FRACTION",margin=.01)


def snapshot(bm,layer):
    return [tuple(l[layer].uv) for f in bm.faces for l in f.loops]


bpy.ops.mesh.primitive_cube_add()
o=bpy.context.active_object
bpy.ops.bt.start_lesson(lesson_key="unwrap_carton")
check()
check(False,"六面網格")
bpy.ops.object.mode_set(mode="EDIT")
bm=bmesh.from_edit_mesh(o.data)
for v in bm.verts:
    v.co.x*=1.5
    v.co.z*=.5
bmesh.update_edit_mesh(o.data)
check()
check(False,"12 條")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.mark_seam(clear=False)
check()
layer=bm.loops.layers.uv.active
before=snapshot(bm,layer)
check(False,"黏合")
assert before==snapshot(bm,layer),"Bad UV overwritten"
assert bpy.ops.uv.unwrap(method="ANGLE_BASED",margin=.01)=={"FINISHED"}
before=snapshot(bm,layer)
check(True,"六個獨立")
assert before==snapshot(bm,layer),"UV overwritten"

sc.tool_settings.use_uv_select_sync=True
bpy.ops.bt.start_lesson(lesson_key="pack_checker")
check()
assert sc.bt_pack_checker.target==o
orig=snapshot(bm,layer)
for f in bm.faces:
    for l in f.loops:
        l[layer].uv.x+=2
bmesh.update_edit_mesh(o.data)
check(False,"超出")

for f in bm.faces:
    for l in f.loops:
        l[layer].uv.x-=2
bmesh.update_edit_mesh(o.data)
assert pack()=={"FINISHED"}
pairs=[(f,g) for f in bm.faces for g in bm.faces if f.normal.dot(g.normal)<-.99 and abs(f.calc_area()-g.calc_area())<1e-6]
assert pairs
f,g=pairs[0]
s=[tuple(l[layer].uv) for l in g.loops]
original=[tuple(l[layer].uv) for l in f.loops]
for l,uv in zip(f.loops,s):
    l[layer].uv=uv
bmesh.update_edit_mesh(o.data)
check(False,"實際面積重疊")
for l,uv in zip(f.loops,original):
    l[layer].uv=uv
bmesh.update_edit_mesh(o.data)
for f in bm.faces:
    for l in f.loops:
        l[layer].uv *= .2
bmesh.update_edit_mesh(o.data)
check(False,"只用到")
for f in bm.faces:
    for l in f.loops:
        l[layer].uv *= 5
bmesh.update_edit_mesh(o.data)
check(True,"排版通過")
check(False,"物件模式")
bpy.ops.object.mode_set(mode="OBJECT")
check(False,"材質")
mat=bpy.data.materials.new("Carton Checker")
mat.use_nodes=True
o.data.materials.append(mat)
nodes=mat.node_tree.nodes
links=mat.node_tree.links
tex=nodes.new("ShaderNodeTexImage")
im=bpy.data.images.new("Native Grid",512,512)
tex.image=im
principled=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
links.new(tex.outputs["Color"],principled.inputs["Base Color"])
check(False,"UV Grid")
im.generated_type="UV_GRID"
coord=nodes.new("ShaderNodeTexCoord")
bad=links.new(coord.outputs["Generated"],tex.inputs["Vector"])
check(False,"Generated")
links.remove(bad)
assert uvchecks._checker(o).ok, "Unlinked Vector must accept the correct render-active layer"
layer=o.data.uv_layers.active
other=o.data.uv_layers.new(name="Different render map",do_init=True)
o.data.uv_layers.active=layer
other.active_render=True
check(False,"作用中的 UV")
correct=nodes.new("ShaderNodeUVMap")
correct.uv_map=layer.name
links.new(correct.outputs["UV"],tex.inputs["Vector"])
check(True,"技術驗收通過")
assert sc.bt_unwrap_carton.completed and sc.bt_pack_checker.completed
raw=[tuple(uv.uv) for uv in layer.data]
file=os.environ.get("BT_QA_SAVE")
if file:
    bpy.ops.wm.save_as_mainfile(filepath=file)
bpy.ops.bt.reset_lesson()
assert raw==[tuple(uv.uv) for uv in layer.data] and sc.bt_unwrap_carton.completed and not sc.bt_pack_checker.started
assert uvchecks._intersection_area([(0,0),(1,0),(1,1),(0,1)],[(1,0),(2,0),(2,1),(1,1)])==0
assert .24 < uvchecks._intersection_area([(0,0),(1,0),(1,1),(0,1)],[(.5,.5),(1.5,.5),(1.5,1.5),(.5,1.5)]) < .26
print("BLENDER_TUTOR_V070_UV_OK",bpy.app.version_string)
