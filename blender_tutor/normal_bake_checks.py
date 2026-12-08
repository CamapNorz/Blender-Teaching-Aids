"""Read-only proof of an active, non-flat tangent normal map; never bakes."""
from math import isfinite

from .texture_handoff_checks import _active_output, _source
from .validators import ValidationResult

KEYS={"normal_bake_pair","normal_bake_wired"}


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _bounds(points):
    return tuple(f(p[i] for p in points) for f in (min,max) for i in range(3))


def _own_uv(mesh,name=""):
    return mesh.uv_layers.get(name) if name else next((l for l in mesh.uv_layers if l.active_render),None)


def _uv_polygons(mesh,layer):
    if layer is None:
        return None
    result=[]
    for poly in mesh.polygons:
        u=[tuple(layer.uv[i].vector) for i in poly.loop_indices]
        if any(not isfinite(c) or not -.001<=c<=1.001 for p in u for c in p):
            return None
        area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(u,u[1:]+u[:1])))*.5
        if area<.0001:
            return None
        result.append((u,area))
    if not .45<=sum(a for _,a in result)<=1.002:
        return None
    return tuple(p for p,_ in result)


def _pair(context,low,high):
    if (not low or not high or low==high or low.type!="MESH" or high.type!="MESH"
            or low.data==high.data or context.scene.objects.get(high.name)!=high):
        return _no("選兩件不同網格：細節高模和貼了 UV 的低模，低模最後選為作用中。")
    mesh=low.data
    if not 1<=len(mesh.polygons)<=16 or not 4<=len(mesh.vertices)<=64 or any(m.show_viewport for m in low.modifiers):
        return _no("低模用簡單單片標牌（1–16 面），無啟用中的修改器。")
    if not _uv_polygons(mesh,_own_uv(mesh)):
        return _no("低模還沒有有效且利用至少 45% 方框的渲染 UV。",
                   suggestion="預設 Plane 已有合用 UV；低模展開需在同一 0–1 範圍。")
    world=low.matrix_world
    pts=[world @ v.co for v in mesh.vertices]
    if any(not isfinite(a) for p in pts for a in p):
        return _no("無法讀取低模尺寸。")
    lx,ly,lz,hx,hy,hz=_bounds(pts)
    if hz-lz>.014 or not (1.2<=hx-lx<=4.0 and 1.2<=hy-ly<=4.0) or any(
            (world.to_3x3() @ p.normal).z<.5 for p in mesh.polygons):
        return _no("低模要是面朝 +Z 的平坦方牌，寬深約 1.2–4.0。")
    evaluated=high.evaluated_get(context.evaluated_depsgraph_get())
    hmesh=evaluated.data
    if not hmesh or not 25<=len(hmesh.vertices)<=6200 or not 16<=len(hmesh.polygons)<=6000:
        return _no("高模需用較多面形成小浮雕，不是零件或預設低模。")
    hpts=[evaluated.matrix_world @ v.co for v in hmesh.vertices]
    if any(not isfinite(a) for p in hpts for a in p):
        return _no("無法讀取高模尺寸。")
    hx0,hy0,hz0,hx1,hy1,hz1=_bounds(hpts)
    if any(abs(a-b)>.055 for a,b in zip((lx,ly,hx,hy),(hx0,hy0,hx1,hy1))):
        return _no("高低模的投影外框未對齊。",
                   suggestion="複製後先取消位移，在同位置製作高模。頂視兩張應重合。")
    if not (.075<=hz1-hz0<=.30 and -.05<=hz0-lz<=.10 and .07<=hz1-hz<=.34):
        return _no("高模還沒有合宜的浮雕高度，或浮離低模太遠。",
                   f"高模起伏 {hz1-hz0:.3f}，最高處離低模 {hz1-hz:.3f}。",
                   "可用比例編輯將中間微抬約 0.18；邊框仍貼近低模，避免超出烘焙射線。")
    return None


def _inside(poly,x,y):
    inside=False
    for (u,v),(w,z) in zip(poly,poly[1:]+poly[:1]):
        if (v>y)!=(z>y) and x<(w-u)*(y-v)/(z-v)+u:
            inside=not inside
    return inside


def _image_stats(image,polys):
    if image is None or image.source not in {"GENERATED","FILE"} or not image.has_data:
        return None
    w,h=image.size
    if not (32<=w<=512 and 32<=h<=512):
        return None
    px=image.pixels
    if len(px)!=w*h*4:
        return None
    good=[]
    total=0
    for row in range(18):
        for col in range(18):
            x,y=(col+.5)/18,(row+.5)/18
            if not any(_inside(poly,x,y) for poly in polys):
                continue
            index=4*(min(h-1,int(y*h))*w+min(w-1,int(x*w)))
            rgb=tuple(px[index:index+3])
            total+=1
            if all(isfinite(v) for v in rgb) and rgb[2]>.64 and .70<=sum((v*2-1)**2 for v in rgb)<=1.43:
                good.append(rgb)
    if total<30 or len(good)<.66*total:
        return False
    normal_variation=max(max(p[i] for p in good)-min(p[i] for p in good) for i in (0,1))
    slopes=sum(max(abs(p[0]-.5),abs(p[1]-.5))>=.047 for p in good)
    return (len(good),slopes,normal_variation) if slopes>=8 and normal_variation>=.095 else False


def check_normal_bake(context,state,key):
    low=context.active_object
    first=key=="normal_bake_pair"
    if context.mode!="OBJECT" or not low or low.type!="MESH" or (not first and low!=state.target):
        return _no("請回物件模式並選取本課的 UV 低模。")
    if first:
        selected=context.selected_objects
        if len(selected)!=2 or low not in selected:
            return _no("先選高模，再 Shift 選低模（亮橘色），只保留這兩件選取。")
        high=next(o for o in selected if o!=low)
    else:
        high=state.practice_target
    failure=_pair(context,low,high)
    if failure:
        return failure
    if first:
        return ValidationResult(True,"已指定同位置的獨立高低模和有效 UV；接著用 Cycles 手動烘焙。",subject=low,payload=(high,))
    ids={p.material_index for p in low.data.polygons}
    if len(ids)!=1:
        return _no("低模所有面使用同一個練習材質，方便找到實際輸出。")
    i=ids.pop()
    mat=low.material_slots[i].material if i<len(low.material_slots) else None
    out=_active_output(mat.node_tree,context.scene.render.engine) if mat and mat.node_tree else None
    bsdf=_source(out.inputs.get("Surface")) if out else None
    if not bsdf or bsdf[0].bl_idname!="ShaderNodeBsdfPrincipled" or bsdf[1]!="BSDF":
        return _no("目前啟用的材質輸出沒有用 Principled BSDF。")
    normal=_source(bsdf[0].inputs["Normal"])
    if not normal or normal[0].bl_idname!="ShaderNodeNormalMap" or normal[1]!="Normal":
        return _no("目前 Surface 的法線沒有經過 Normal Map。",
                   suggestion="把 Normal Map 的 Normal 接到目前 Principled 的 Normal，不要接 Base Color。")
    node=normal[0]
    if node.space!="TANGENT" or node.inputs["Strength"].is_linked or node.inputs["Strength"].default_value<.04:
        return _no("使用 Tangent Space（切線空間）且強度不為 0。")
    color=_source(node.inputs["Color"])
    if not color or color[0].bl_idname!="ShaderNodeTexImage" or color[1]!="Color" or not color[0].image:
        return _no("正在使用的 Normal Map 需要接到有圖的 Image Texture Color。")
    tex=color[0]
    image=tex.image
    if image.colorspace_settings.name!="Non-Color":
        return _no("法線圖的 Color Space 要設 Non-Color，不是 sRGB。",
                   suggestion="這張圖的 RGB 是方向資料，不是表面顏色。")
    normal_uv=_own_uv(low.data,node.uv_map)
    sample_uv=_own_uv(low.data)
    if tex.inputs["Vector"].is_linked:
        src=_source(tex.inputs["Vector"])
        if src and src[0].bl_idname=="ShaderNodeUVMap" and src[1]=="UV" and not src[0].from_instancer:
            sample_uv=_own_uv(low.data,src[0].uv_map)
        elif not (src and src[0].bl_idname=="ShaderNodeTexCoord" and src[1]=="UV" and not src[0].from_instancer):
            return _no("法線圖目前不是用低模自己的 UV。")
    polys=_uv_polygons(low.data,sample_uv)
    if not polys or sample_uv!=normal_uv:
        return _no("Image Texture 與 Tangent Normal Map 必須用同一張有效 UV。")
    stats=_image_stats(image,polys)
    if stats is None:
        return _no("沒有可讀的已載入法線圖；這堂用 32–512 px 的單張圖片。",
                   suggestion="在 Image Editor 查看實際接線的圖片；教練不會讀取檔案路徑。")
    if not stats:
        return _no("法線圖仍接近空白、只有平面色，或沒有足夠有效的方向變化。",
                   suggestion="檢查高低模選取順序、作用中 Image Texture、Normal/Tangent 類型及射線距離，再手動烘焙。")
    return ValidationResult(True,f"低模目前使用 Non-Color 切線法線圖；{stats[1]} 個樣本有方向變化。像素無法證明烘焙來源；仍要目視對照接縫與射線漏點。")
