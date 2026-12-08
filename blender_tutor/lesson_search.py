"""Curated bilingual lesson search, with no stored queries or lesson mutations."""
import re
import unicodedata

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty

from .lessons import COURSE_ORDER, LESSONS
from . import localization

QUERY = "bt_lesson_search"
MAX_RESULTS = 6
ALIASES = {
    "warmup_dimensions": ("物件模式", "編輯模式", "尺寸", "Dimensions", "Object Mode", "Edit Mode", "精準縮放"),
    "warmup_axes": ("Snap", "吸附", "Pivot", "樞紐", "Local Global", "局部 世界軸", "原點"),
    "table_basics": ("桌腳", "桌面", "桌腿", "Table", "Table Legs", "Tabletop", "Apply Scale", "套用縮放"),
    "mesh_basics": ("Loop Cut", "環切", "網格疊加", "Overlays", "疊加顯示", "疊層", "視圖疊層", "頂點", "Vertex Edge Face"),
    "crate": ("Inset", "內插", "內縮", "Extrude", "擠出"),
    "mesh_repair": ("Overlays", "疊加顯示", "疊層", "視圖疊層", "Face Orientation", "面朝向", "面向", "法線", "Normals", "Merge by Distance", "依距離合併"),
    "mirror": ("Mirror Modifier", "鏡像", "鏡射", "對稱", "Clipping", "中線焊接"),
    "focused_lid_rim": ("Bevel Weight", "Weight Limit", "Vertex Group Bevel", "局部倒角", "倒角權重", "上緣", "接合邊"),
    "bevel_block": ("Bevel Modifier", "倒角", "Apply Scale", "套用縮放"),
    "subdivision": ("Subdivision Surface", "細分曲面", "支撐線", "Support Loops"),
    "paired_panel": ("Boolean Bevel", "Modifier Order", "修改器順序", "雙孔", "孔緣", "差集倒角"),
    "cable_panel": ("Boolean", "Difference", "布林", "布林差集"),
    "bake_panel": ("Apply Modifier", "套用修改器", "清理網格", "備份"),
    "unwrap_carton": ("Unwrap", "UV", "Seams", "接縫"),
    "pack_checker": ("UV", "Pack Islands", "棋盤格", "UV Grid", "排列島"),
    "compound_curve_badge": ("2D Curve Fill", "Compound Contour", "Switch Direction", "曲線填色", "徽章", "內外輪廓"),
    "curve_trim": ("Taper", "Tilt", "Curve Radius", "Bevel Object", "截面", "漸細", "滾轉", "曲線傾斜"),
    "curve_cable": ("Bezier", "曲線線材", "Bevel Depth", "截面"),
    "curve_repeat": ("Array Curve", "陣列曲線", "Curve Modifier", "沿曲線排列"),
    "organic_seed": ("Organic", "控制籠", "輪廓"),
    "retopo_vent": ("Vent Retopo", "Opening Retopology", "Annular Quad Flow", "孔口重拓樸", "環形四邊面", "通風口"),
    "retopo_patch": ("Retopology", "重拓撲", "重拓樸", "Shrinkwrap", "縮裹", "收縮包裹"),
    "nodes_row": ("Geometry Nodes", "幾何節點", "Instances", "實例"),
    "nodes_scatter": ("Scatter", "Distribute Points on Faces", "Instance on Points", "Density", "Seed", "曲面散布", "法線對齊", "種子"),
    "nodes_railing": ("Geometry Nodes", "幾何節點", "欄杆", "柵欄", "Railing", "Fence", "Index", "Modulo", "交錯高度"),
    "nodes_realize": ("Geometry Nodes", "幾何節點", "Realize Instances", "實例實體化"),
    "desktop_controller": ("Control Panel", "Controller", "Capstone", "控制器", "控制面板", "旋鈕", "按鍵", "作品交件"),
    "organizer_form": ("Capstone", "整合實作", "收納盤"),
    "organizer_delivery": ("Capstone", "整合實作", "UV", "交付"),
    "sculpt_base": ("Sculpt", "Voxel Remesh", "雕刻", "體素重網格"),
    "multires_plaque": ("Multires", "Multiresolution", "多重解析度", "多級雕刻", "雕刻層級", "Viewport Sculpt Render"),
    "sculpt_detail": ("Sculpt Mask", "Overlays", "疊加顯示", "遮罩"),
    "lod_rock": ("Decimate", "LOD", "Collapse", "減面", "簡化", "三角面預算", "低細節"),
    "realtime_prop": ("GLB", "glTF", "即時資產", "遊戲網格", "匯出"),
    "print_fit_coupon": ("Fit", "Tolerance", "Clearance", "Press Fit", "孔徑", "公差", "間隙", "試插", "列印"),
    "print_tray": ("3D Print", "列印", "STL", "壁厚"),
    "transfer_shelf": ("Shelf", "層架", "層板", "獨立挑戰"),
    "solidify_tray": ("Solidify", "實體化", "加厚", "薄殼", "Face Orientation", "面朝向"),
    "reference_stand": ("Orthographic", "正交視圖", "參考圖", "兩視圖"),
    "topology_hinge": ("Topology", "拓撲", "拓樸", "四邊面", "N-gon", "三角面"),
    "shading_knob": ("Shade Smooth", "Auto Smooth", "平滑著色", "銳邊", "面朝向"),
    "collection_reuse": ("Append", "Link", "Library", "Collection", "相對路徑", "跨檔", "附加", "連結", "外部資料庫"),
    "modular_assembly": ("Keep Transform", "Parent", "Linked Duplicate", "父子層級", "連結複製", "集合"),
    "lattice_canopy": ("Lattice Modifier", "晶格", "格點變形"),
    "lathe_vase": ("Screw Modifier", "螺旋", "旋轉成形", "花瓶"),
    "elbow_sleeve": ("Elbow Bend", "Simple Deform", "Bend", "手肘", "袖管", "彎曲", "角色變形拓樸"),
    "figure_blockout": ("Character Blockout", "角色建模", "角色大形", "比例"),
    "proportional_bulge": ("Proportional Editing", "比例編輯", "衰減"),
    "surface_fit_label": ("Face Project", "面吸附", "Shrinkwrap", "縮裹", "收縮包裹", "曲面貼合"),
    "grid_fill_cap": ("Grid Fill", "網格填補", "格線填補", "填補", "Span Offset", "封口", "封蓋"),
    "bridge_duct": ("Bridge Edge Loops", "橋接環邊", "橋接邊循環", "橋接環線"),
    "knife_score_panel": ("Knife Tool", "切刀", "刀具", "切割", "割刀"),
    "normal_bake_tile": ("Normal Bake", "Tangent Space", "Selected to Active", "法線烘焙", "法線圖", "切線法線", "高模低模", "高轉低"),
    "texture_handoff": ("Pack Image", "Pack Resources", "PNG", "打包貼圖", "內嵌圖片", "相對路徑", "貼圖交件", "Image Texture"),
    "uv_shared_atlas": ("UV Atlas", "Average Islands Scale", "Pack Islands", "共用貼圖", "貼圖密度", "Texel Density", "平均島縮放"),
    "radial_dial": ("Radial Array", "Object Offset", "Empty", "放射狀陣列", "徑向陣列", "空物件", "錶盤"),
}


def words(value):
    decomposed=unicodedata.normalize("NFKD",value.casefold())
    normalized="".join(c for c in decomposed if not unicodedata.combining(c))
    return tuple(re.findall(r"[^\W_]+",normalized))


def _form(value):
    return " ".join(words(value))


_INDEX = tuple((key,tuple(_form(LESSONS[key][field]) for field in ("title","short")),
                tuple(map(_form,ALIASES.get(key,())))) for key in COURSE_ORDER)


def results(query):
    tokens=tuple(dict.fromkeys(words(query)))
    if not tokens:
        return ()
    hits=[]
    english_titles=localization.lesson_catalogue()[1]
    for i,(key,titles,aliases) in enumerate(_INDEX):
        titles=(*titles,*(_form(v) for v in english_titles.get(key,())))
        parts=tuple(max((c for group,c in ((titles,4),(aliases,2))
                         if any(token in field for field in group)),default=0) for token in tokens)
        if all(parts):
            exact=3 if " ".join(tokens) in titles else 0
            hits.append((-(sum(parts)+exact),i,key))
    return tuple(key for _,_,key in sorted(hits))


def clear(context):
    wm=getattr(context,"window_manager",None)
    if wm is not None and getattr(wm,QUERY,""):
        setattr(wm,QUERY,"")


@persistent
def on_load(_):
    # A WindowManager may survive a file opening; never retain the prior query.
    for wm in bpy.data.window_managers:
        if getattr(wm,QUERY,""):
            setattr(wm,QUERY,"")


def register():
    setattr(bpy.types.WindowManager,QUERY,StringProperty(
        name="搜尋課程",description="搜尋中英文課名或工具，例如桌腳、Mirror、Overlays",
        maxlen=96,options={"SKIP_SAVE","TEXTEDIT_UPDATE"}))
    bpy.app.handlers.load_post.append(on_load)


def unregister():
    if on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load)
    delattr(bpy.types.WindowManager,QUERY)
