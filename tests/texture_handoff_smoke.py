"""Exercise active material, actual native pack, save, move PNG and reopen."""
from importlib import import_module
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import zlib

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
assert len(import_module(base+".lessons").COURSE_ORDER)>=45
assert import_module(base+".catalog").track_for("texture_handoff")=="UV"
assert import_module(base+".lesson_search").results("打包貼圖")==("texture_handoff",)


def chunk(kind,data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))


def image_file(path,color):
    raw=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",8,8,8,2,0,0,0))
    raw+=chunk(b"IDAT",zlib.compress((b"\x00"+bytes(color)*8)*8))+chunk(b"IEND",b"")
    path.write_bytes(raw)
    im=bpy.data.images.load(str(path))
    assert len(im.pixels)>0
    return im,raw


def check(ok,term):
    state=bpy.context.scene.bt_texture_handoff
    before=tuple((i.name,len(i.packed_files)) for i in bpy.data.images)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert term in state.feedback,state.feedback
    assert tuple((i.name,len(i.packed_files)) for i in bpy.data.images)==before


root=Path(tempfile.mkdtemp(prefix="bt-texture-"))
try:
    images=root/"input"; images.mkdir()
    img,raw=image_file(images/"Sign.png",(210,20,33))
    orphan,_=image_file(images/"Spare.png",(0,240,255))
    orphan.pack()
    bpy.ops.mesh.primitive_plane_add()
    o=bpy.context.object
    assert bpy.ops.bt.start_lesson(lesson_key="texture_handoff")=={"FINISHED"}
    mat=bpy.data.materials.new("UV sign")
    mat.use_nodes=True
    mat.node_tree.nodes.clear()
    n=mat.node_tree.nodes.new
    links=mat.node_tree.links
    shader=n("ShaderNodeBsdfPrincipled")
    out=n("ShaderNodeOutputMaterial")
    tex=n("ShaderNodeTexImage")
    tex.image=img
    links.new(shader.outputs["BSDF"],out.inputs["Surface"])
    check(False,"尚未指派")
    o.data.materials.append(mat)
    check(False,"沒有用到圖片")
    links.new(tex.outputs["Color"],shader.inputs["Base Color"])
    uv=n("ShaderNodeTexCoord")
    links.new(uv.outputs["Generated"],tex.inputs["Vector"])
    check(False,"沒有使用標牌")
    links.remove(tex.inputs["Vector"].links[0])
    lay=o.data.uv_layers.active
    saved=tuple(tuple(x.vector) for x in lay.uv)
    for x in lay.uv:
        x.vector=(.3,.3)
    check(False,"塌成")
    for x,co in zip(lay.uv,saved):
        x.vector=co
    check(True,"確實用有效 UV")
    check(False,"實際使用的 PNG 沒有打包")
    tex.image=orphan
    check(False,"不是第一步")
    tex.image=img
    wrong=n("ShaderNodeOutputMaterial"); wrong.is_active_output=True
    check(False,"沒有使用 Principled")
    out.is_active_output=True
    explicit=n("ShaderNodeUVMap")
    explicit.uv_map="missing"
    mapping=n("ShaderNodeMapping")
    rr=n("NodeReroute")
    links.new(explicit.outputs["UV"],mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"],rr.inputs[0])
    links.new(rr.outputs[0],tex.inputs["Vector"])
    check(False,"找不到")
    explicit.uv_map=lay.name
    mapping.inputs["Scale"].default_value=(0,1,1)
    check(False,"失去可驗收")
    mapping.inputs["Scale"].default_value=(1,1,1)
    check(False,"沒有打包")
    img.pack()
    packed=img.packed_files[0].packed_file
    assert packed.data==raw
    check(True,"8 × 8")
    path=root/"Handoff.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path))=={"FINISHED"}
    images.rename(root/"moved-images")
    assert not (images/"Sign.png").exists()
    assert bpy.ops.wm.open_mainfile(filepath=str(path))=={"FINISHED"}
    state=bpy.context.scene.bt_texture_handoff
    assert state.target==bpy.context.object and state.handoff_image and state.completed
    assert state.handoff_image.packed_files[0].packed_file.data==raw
    assert len(state.handoff_image.pixels)==8*8*4 and state.handoff_image.pixels[0]>.7
    check(True,"已內嵌")
finally:
    shutil.rmtree(root)
print("BLENDER_TUTOR_V0490_TEXTURE_HANDOFF_OK",bpy.app.version_string)
