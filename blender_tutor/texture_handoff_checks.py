"""Inspect the active face material and already-loaded packed data. No file I/O."""
from math import isfinite
from struct import unpack_from

from .validators import ValidationResult

KEYS={"texture_source","texture_packed"}
PNG_SIGNATURE=b"\x89PNG\r\n\x1a\n"


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _source(socket):
    """Trace only a single effective input; allow reroutes, not arbitrary shading."""
    seen=set()
    while socket is not None and socket.is_linked and len(socket.links)==1:
        link=socket.links[0]
        node=link.from_node
        if not link.is_valid or link.is_muted or node in seen:
            return None
        seen.add(node)
        if node.bl_idname!="NodeReroute":
            return (node,link.from_socket.name) if not node.mute else None
        socket=node.inputs[0]
    return None


def _active_output(tree,engine):
    target={"CYCLES":"CYCLES","BLENDER_EEVEE":"EEVEE","BLENDER_EEVEE_NEXT":"EEVEE"}.get(engine,"ALL")
    return tree.get_output_node(target)


def _used_image(context,obj):
    mesh=obj.data
    if not 1<=len(mesh.polygons)<=2000:
        return _no("這堂只檢查一件小型網格（最多 2,000 面）的標牌。")
    ids={p.material_index for p in mesh.polygons}
    if len(ids)!=1:
        return _no("此題請讓標牌全部可見面共用一個測試材質，方便確認來源。")
    i=ids.pop()
    mat=obj.material_slots[i].material if len(obj.material_slots)>i else None
    if mat is None or not mat.node_tree:
        return _no("網格面尚未指派有節點的材質；新增材質或選取網格面按 Assign。")
    out=_active_output(mat.node_tree,context.scene.render.engine)
    shader=_source(out.inputs.get("Surface")) if out else None
    if not shader or shader[0].bl_idname!="ShaderNodeBsdfPrincipled" or shader[1]!="BSDF":
        return _no("目前啟用的材質輸出沒有使用 Principled BSDF。",
                   suggestion="這堂是簡單交件：把 Principled BSDF 接到作用中 Material Output 的 Surface。")
    color=_source(shader[0].inputs.get("Base Color"))
    if not color or color[0].bl_idname!="ShaderNodeTexImage" or color[1]!="Color":
        return _no("實際表面的底色沒有用到圖片。",
                   suggestion="把有圖的 Image Texture 的 Color 接到正在使用的 Principled BSDF 的 Base Color；不要只把圖片留在旁邊。")
    tex=color[0]
    image=tex.image
    if image is None or image.source!="FILE" or not image.filepath.lower().endswith(".png"):
        return _no("請在實際接到材質的 Image Texture 選一張外部 PNG。",
                   suggestion="使用自己的小型單張 PNG；此題不接受 Generated、影片或 UDIM。")
    layer=next((u for u in mesh.uv_layers if u.active_render),None)
    socket=tex.inputs["Vector"]
    if socket.is_linked:
        uv=_source(socket)
        if uv and uv[0].bl_idname=="ShaderNodeMapping" and uv[1]=="Vector":
            node=uv[0]
            scale=node.inputs.get("Scale")
            if scale and (scale.is_linked or any(abs(x)<1e-5 for x in scale.default_value[:2])):
                return _no("Mapping 的縮放使 UV 失去可驗收的二維變化。",
                           suggestion="這堂先用 X/Y 非零的固定縮放，或讓 UV 直接接 Vector。")
            uv=_source(node.inputs.get("Vector"))
        if uv and uv[0].bl_idname=="ShaderNodeUVMap" and uv[1]=="UV" and not uv[0].from_instancer:
            name=uv[0].uv_map
            if name:
                layer=mesh.uv_layers.get(name)
        elif not (uv and uv[0].bl_idname=="ShaderNodeTexCoord" and uv[1]=="UV" and not uv[0].from_instancer):
            return _no("貼圖目前沒有使用標牌自己的 UV。",
                       suggestion="用 Texture Coordinate 的 UV 或 UV Map 接到 Vector；不要用 Generated、Object 或 Procedural 座標。")
    if layer is None:
        return _no("找不到這個材質實際讀取的 UV Map。先展開，或在 UV Map 節點改選存在的名稱。")
    data=layer.uv
    for face in mesh.polygons:
        coords=[tuple(data[i].vector) for i in face.loop_indices]
        if (any(not isfinite(c) for p in coords for c in p) or
                abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(coords,coords[1:]+coords[:1])))<1e-8):
            return _no("材質使用的 UV 有面塌成一條線或一個點。",
                       suggestion="在 UV Editing 檢查每個面有面積；如果選了具名 UV Map，請編輯同一張。")
    return image


def _packed_png(image):
    files=image.packed_files
    if len(files)!=1:
        return None
    blob=files[0].packed_file
    if blob is None or not 45<=blob.size<=8*1024*1024:
        return None
    data=blob.data
    if not data.startswith(PNG_SIGNATURE) or len(data)!=blob.size:
        return None
    size,kind,w,h=unpack_from(">I4sII",data,8)
    if size!=13 or kind!=b"IHDR" or not (0<w<=4096 and 0<h<=4096):
        return None
    pos=8
    got_image=False
    while pos+12<=len(data):
        size,kind=unpack_from(">I4s",data,pos)
        end=pos+12+size
        if end>len(data):
            return None
        if kind==b"IDAT" and size>0:
            got_image=True
        if kind==b"IEND":
            return (w,h,blob.size) if not size and got_image and end==len(data) else None
        pos=end
    return None


def check_texture_handoff(context,state,key):
    obj=context.active_object
    first=key=="texture_source"
    if context.mode!="OBJECT" or not obj or obj.type!="MESH" or (not first and obj!=state.target):
        return _no("請回物件模式，選取本堂檢查的 UV 標牌。")
    image=_used_image(context,obj)
    if isinstance(image,ValidationResult):
        return image
    if first:
        if not image.has_data and not image.packed_files:
            return _no("圖片資料尚未在 Blender 載入。",
                       suggestion="從 Image Editor 或 Image Texture 的 Open 選取 PNG，並切 Material Preview 看見它。教練不會替你讀取路徑。")
        return ValidationResult(True,"標牌材質確實用有效 UV 讀取這張外部 PNG；接著把同一張圖打包。",subject=obj,payload=(image,))
    if image!=state.handoff_image:
        return _no("作用中的圖片不是第一步指定的那一張；改回原圖，或回第一步重新驗證。")
    if not image.packed_files:
        return _no("這張材質實際使用的 PNG 沒有打包。",
                   suggestion="到 Image Editor 顯示同一張圖，Image → Pack（打包），再按檢查。只是改成相對路徑、打包另一張閒置圖片都不算。")
    size=_packed_png(image)
    if size is None:
        return _no("沒有找到有效的單張 PNG 打包資料，或圖片超出此題上限（4096²／8 MiB）。")
    w,h,n=size
    return ValidationResult(True,f"本材質使用的 UV PNG 已內嵌：{w} × {h}、{n:,} 位元組。請另外儲存交件 .blend；教練沒有替你存檔。")
