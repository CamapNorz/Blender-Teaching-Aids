"""Actual Selected-to-Active CPU Cycles bake with no external image loading."""
from importlib import import_module
from math import exp
import os
from pathlib import Path
import sys

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
assert len(import_module(base+".lessons").COURSE_ORDER)>=49
assert import_module(base+".catalog").track_for("normal_bake_tile")=="UV"
assert import_module(base+".lesson_search").results("法線烘焙")==("normal_bake_tile",)
s=bpy.context.scene
state=s.bt_normal_bake_tile

def check(ok,term):
    bpy.context.view_layer.update()
    m=tuple((o.name,len(o.data.vertices)) for o in s.objects if o.type=="MESH")
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),(state.feedback,state.inspection_actual)
    assert term in state.feedback,state.feedback
    assert m==tuple((o.name,len(o.data.vertices)) for o in s.objects if o.type=="MESH")

bpy.ops.mesh.primitive_plane_add()
low=bpy.context.object
low.name="Tile_Low"
bpy.ops.bt.start_lesson(lesson_key="normal_bake_tile")
check(False,"先選高模")
bpy.ops.object.duplicate(linked=False)
high=bpy.context.object
high.name="Tile_High"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.subdivide(number_cuts=14)
bpy.ops.object.mode_set(mode="OBJECT")
for v in high.data.vertices:
    x,y,z=v.co
    v.co.z=.245*exp(-((x-.12)**2+(y+.06)**2)/.19)
high.data.update()
low.select_set(True)
bpy.context.view_layer.objects.active=low
high.location.x=.2
check(False,"外框未對齊")
high.location.x=0
check(True,"同位置")
assert state.target==low and state.practice_target==high
check(False,"沒有用 Principled")
mat=bpy.data.materials.new("Tile Surface")
low.data.materials.append(mat)
mat.use_nodes=True
n=mat.node_tree.nodes
n.clear()
ln=mat.node_tree.links.new
out=n.new("ShaderNodeOutputMaterial")
bsdf=n.new("ShaderNodeBsdfPrincipled")
ln(bsdf.outputs["BSDF"],out.inputs["Surface"])
check(False,"沒有經過")
nm=n.new("ShaderNodeNormalMap")
ln(nm.outputs["Normal"],bsdf.inputs["Normal"])
tex=n.new("ShaderNodeTexImage")
ln(tex.outputs["Color"],nm.inputs["Color"])
check(False,"有圖的 Image")
tex.image=bpy.data.images.new("Tile real normal bake",width=96,height=96,alpha=True)
im=tex.image
assert len(im.pixels)==96*96*4
check(False,"Non-Color")
im.colorspace_settings.name="Non-Color"
assert len(im.pixels)==96*96*4
im.pixels.foreach_set((.5,.5,1.,1.)*(96*96))
check(False,"接近空白")
before=tuple(im.pixels[:])
mat.node_tree.links.remove(nm.inputs["Color"].links[0])
for node in n:
    node.select=False
n.active=tex
tex.select=True
s.render.engine="CYCLES"
s.cycles.device="CPU"
s.cycles.samples=1
s.render.threads_mode="FIXED"
s.render.threads=1
assert bpy.context.view_layer.objects.active==low and high.select_get() and low.select_get()
assert bpy.ops.object.bake(type="NORMAL",normal_space="TANGENT",use_selected_to_active=True,
                          cage_extrusion=.35,max_ray_distance=.55,margin=4)=={"FINISHED"}
assert tuple(im.pixels[:])!=before
ln(tex.outputs["Color"],nm.inputs["Color"])
check(True,"樣本有方向變化")
assert state.completed
bpy.ops.bt.go_to_step(step_index=1)
wrong=n.new("ShaderNodeOutputMaterial")
wrong.is_active_output=True
check(False,"沒有用 Principled")
out.is_active_output=True
nm.space="OBJECT"
check(False,"切線空間")
nm.space="TANGENT"
uv=n.new("ShaderNodeTexCoord")
ln(uv.outputs["Generated"],tex.inputs["Vector"])
check(False,"不是用低模自己的 UV")
ln(uv.outputs["UV"],tex.inputs["Vector"])
check(True,"樣本有方向變化")
print("BLENDER_TUTOR_V0550_NATIVE_NORMAL_BAKE_OK",bpy.app.version_string)
