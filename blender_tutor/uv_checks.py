"""UV-specific checks for the carton and atlas exercises."""

from itertools import combinations

import bmesh

from .validators import ValidationResult

KEYS={"uv_shape","uv_seams","uv_unwrap","uv_pack_reference","uv_pack","uv_checker"}


def _no(t):
    return ValidationResult(False,t)


def _ok(t):
    return ValidationResult(True,t)


def _cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _area(poly):
    return .5*sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))


def _near_uv(a,b,tol=1e-5):
    return max(abs(a[0]-b[0]),abs(a[1]-b[1]))<=tol


def _convex(poly):
    turns=[_cross(poly[i-1],p,poly[(i+1)%len(poly)]) for i,p in enumerate(poly)]
    return (all(a>1e-8 for a in turns) or all(a< -1e-8 for a in turns))


def _intersection_area(subject,clip):
    """Sutherland–Hodgman convex clipping in UV space, treating edge contact as zero area."""
    output=list(subject)
    winding=1 if _area(clip)>0 else -1
    for a,b in zip(clip,clip[1:]+clip[:1]):
        incoming,output=output,[]
        if not incoming:
            break
        start=incoming[-1]
        for end in incoming:
            ds=winding*_cross(a,b,start)
            de=winding*_cross(a,b,end)
            if (ds>=0)!=(de>=0):
                t=ds/(ds-de)
                output.append((start[0]+t*(end[0]-start[0]),start[1]+t*(end[1]-start[1])))
            if de>=0:
                output.append(end)
            start=end
    return abs(_area(output))


def _is_carton(bm):
    dims=(1.5,1,.5)
    if len(bm.verts)!=8 or len(bm.faces)!=6 or len(bm.edges)!=12:
        return False
    corners={tuple(a>0 for a in v.co) for v in bm.verts
             if all(abs(abs(a)-b)<.025 for a,b in zip(v.co,dims))}
    return (len(corners)==8 and all(len(f.verts)==4 for f in bm.faces)
            and all(e.is_manifold and e.is_contiguous for e in bm.edges))


def _polygons(bm):
    layer=bm.loops.layers.uv.active
    if layer is None:
        return _no("目前沒有作用中的 UV Map，請重新選取盒子、全選面再 Unwrap。")
    polys=[tuple(tuple(loop[layer].uv) for loop in face.loops) for face in bm.faces]
    if any(not _convex(p) for p in polys):
        return _no("找到塌縮或自交的 UV 面板；請重做 Unwrap，不要把 UV 縮成一點。")
    for e in bm.edges:
        l,r=e.link_loops
        endpoints=lambda loop:{loop.vert:tuple(loop[layer].uv),
                               loop.link_loop_next.vert:tuple(loop.link_loop_next[layer].uv)}
        a,b=endpoints(l),endpoints(r)
        if all(_near_uv(a[v],b[v]) for v in e.verts):
            return _no("仍有相鄰面板黏合。標好全部接縫後，再全選並執行一次 Unwrap。")
    densities=[abs(_area(p))/f.calc_area() for p,f in zip(polys,bm.faces)]
    if min(densities)<=1e-8 or max(densities)/min(densities)>1.30:
        return _no("面板的 UV 與表面面積比例差太多。全選島並用 Average Islands Scale 校正。")
    return polys


def _atlas(polys):
    if any(not (-1e-5<=a<=1.00001) for p in polys for v in p for a in v):
        return _no("有島超出 0–1 方框。全選後重新 Pack Islands，保留 Scale。")
    if any(_intersection_area(a,b)>1e-6 for a,b in combinations(polys,2)):
        return _no("兩個以上的島有實際面積重疊。請分開排，或重新 Pack Islands。")
    coverage=sum(abs(_area(p)) for p in polys)
    if coverage<.38:
        return _no(f"目前只用到約 {coverage:.0%} 的貼圖。全選島，開啟 Scale 後重新排列。")
    return _ok(f"排版通過：沒有面積重疊或越界，約使用 {coverage:.0%} 的貼圖。")


def _material_uv_grid(material,active_uv,render_matches):
    if material is None or material.node_tree is None:
        return False
    for out in material.node_tree.nodes:
        if out.type!="OUTPUT_MATERIAL" or not out.is_active_output:
            continue
        shader=out.inputs["Surface"].links
        if not shader or shader[0].from_node.type!="BSDF_PRINCIPLED":
            continue
        color=shader[0].from_node.inputs["Base Color"].links
        if not color or color[0].from_node.type!="TEX_IMAGE" or color[0].from_socket.name!="Color":
            continue
        tex=color[0].from_node
        image=tex.image
        if image is None or image.source!="GENERATED" or image.generated_type not in {"UV_GRID","COLOR_GRID"}:
            continue
        if image.size[0]!=image.size[1] or image.size[0]<128:
            continue
        v=tex.inputs["Vector"].links
        if not v:
            return render_matches
        link=v[0]
        if link.from_node.bl_idname=="ShaderNodeUVMap" and link.from_socket.name=="UV" and link.from_node.uv_map in ("",active_uv):
            return True
        if link.from_node.type=="TEX_COORD" and link.from_socket.name=="UV":
            return render_matches
    return False


def _checker(obj):
    layer=obj.data.uv_layers.active
    ids={f.material_index for f in obj.data.polygons}
    if not layer or not ids or not all(i<len(obj.material_slots) and
            _material_uv_grid(obj.material_slots[i].material,layer.name,layer.active_render) for i in ids):
        return _no("盒面的材質尚未以作用中的 UV 讀取方形 UV Grid。確認 Image Texture Color 接 Base Color，Vector 不接 Generated。")
    return _ok("技術驗收通過：UV 無越界、無重疊，材質用 UV 讀取棋盤格。仍請目視確認方格伸縮、方向與接縫。")


def check_uv(context,state,key):
    obj=context.active_object if key=="uv_pack_reference" else state.target
    if obj is None or obj.type!="MESH" or obj!=context.active_object or context.scene.objects.get(obj.name)!=obj:
        return _no("請選回這堂指定的紙盒，或回第一步重新指定。")
    if context.mode not in {"OBJECT","EDIT_MESH"} or (context.mode=="EDIT_MESH" and len(context.objects_in_mode)!=1):
        return _no("請只編輯紙盒一個物件，或回物件模式檢查。")
    if key=="uv_checker" and context.mode!="OBJECT":
        return _no("先用 Tab 回物件模式，讓材質指派與作用中的 UV 更新後再檢查。")
    own=obj.mode!="EDIT"
    bm=bmesh.new() if own else bmesh.from_edit_mesh(obj.data)
    try:
        if own:
            bm.from_mesh(obj.data)
        if (not _is_carton(bm) or any(abs(v-1)>.025 for v in obj.scale)
                or any(m.show_viewport for m in obj.modifiers)):
            return _no("紙盒應是 3 × 2 × 1 的六面網格、物件 Scale 為 1，且未加修改器。")
        if key=="uv_shape":
            return _ok("紙盒外形就緒：接著標記要切開的稜。")
        if not all(e.seam for e in bm.edges):
            return _no("這個練習需標記紙盒全部 12 條稜為接縫，再依接縫展開。")
        if key=="uv_seams":
            return _ok("12 條稜已標為接縫；現在要真正更新 UV。")
        polys=_polygons(bm)
        if isinstance(polys,ValidationResult):
            return polys
        if key in {"uv_unwrap","uv_pack_reference"}:
            return _ok("已找到六個獨立面板，面積比例一致；接著可以排列。")
        packed=_atlas(polys)
        if not packed.ok or key=="uv_pack":
            return packed
        return _checker(obj)
    finally:
        if own:
            bm.free()
