"""Persistent per-course state stored inside the .blend scene."""

import bpy
from bpy.props import BoolProperty, BoolVectorProperty, EnumProperty, IntProperty, FloatProperty, FloatVectorProperty, CollectionProperty, PointerProperty, StringProperty
from bpy.types import PropertyGroup

from .catalog import TRACK_ITEMS

LESSON_STATES = {"table_basics": "bt_lesson", "mesh_basics": "bt_mesh_basics", "crate": "bt_crate", "mesh_repair": "bt_mesh_repair", "mirror": "bt_mirror", "bevel_block": "bt_bevel_block", "subdivision": "bt_subdivision", "cable_panel": "bt_cable_panel", "bake_panel": "bt_bake_panel", "unwrap_carton": "bt_unwrap_carton", "pack_checker": "bt_pack_checker", "curve_cable": "bt_curve_cable", "curve_repeat": "bt_curve_repeat", "organic_seed": "bt_organic_seed", "retopo_patch": "bt_retopo_patch", "nodes_row": "bt_nodes_row", "nodes_realize": "bt_nodes_realize", "organizer_form": "bt_organizer_form", "organizer_delivery": "bt_organizer_delivery", "sculpt_base": "bt_sculpt_base", "sculpt_detail": "bt_sculpt_detail", "realtime_prop": "bt_realtime_prop", "print_tray": "bt_print_tray", "warmup_dimensions": "bt_warmup_dimensions", "warmup_axes": "bt_warmup_axes", "transfer_shelf": "bt_transfer_shelf", "solidify_tray": "bt_solidify_tray", "reference_stand": "bt_reference_stand", "topology_hinge": "bt_topology_hinge", "shading_knob": "bt_shading_knob", "modular_assembly": "bt_modular_assembly", "lattice_canopy": "bt_lattice_canopy", "lathe_vase": "bt_lathe_vase", "figure_blockout": "bt_figure_blockout", "proportional_bulge": "bt_proportional_bulge", "surface_fit_label": "bt_surface_fit_label", "bridge_duct": "bt_bridge_duct", "knife_score_panel": "bt_knife_score_panel", "uv_shared_atlas": "bt_uv_shared_atlas", "radial_dial": "bt_radial_dial", "nodes_railing": "bt_nodes_railing", "paired_panel": "bt_paired_panel", "elbow_sleeve": "bt_elbow_sleeve", "collection_reuse": "bt_collection_reuse", "texture_handoff": "bt_texture_handoff", "grid_fill_cap": "bt_grid_fill_cap", "lod_rock": "bt_lod_rock", "multires_plaque": "bt_multires_plaque", "normal_bake_tile": "bt_normal_bake_tile", "desktop_controller": "bt_desktop_controller", "print_fit_coupon": "bt_print_fit_coupon", "nodes_scatter": "bt_nodes_scatter", "curve_trim": "bt_curve_trim", "focused_lid_rim": "bt_focused_lid_rim", "retopo_vent": "bt_retopo_vent", "compound_curve_badge": "bt_compound_curve_badge"}


class BT_AssemblyMember(PropertyGroup):
    object: PointerProperty(type=bpy.types.Object)
    world_matrix: FloatVectorProperty(size=16)


class BT_LessonState(PropertyGroup):
    started: BoolProperty(name="課程進行中", default=False)
    completed: BoolProperty(name="課程已完成", default=False)
    overlay_visible: BoolProperty(name="在 3D 視窗顯示教學卡", default=True)
    step_index: IntProperty(name="目前步驟", default=0, min=0, max=15)
    hint_level: IntProperty(name="提示層級", default=0, min=0, max=3)
    step_done: BoolVectorProperty(name="完成步驟", size=16, default=(False,) * 16)
    feedback: StringProperty(name="檢查結果", default="")
    feedback_step: IntProperty(default=-1, min=-1, max=15)
    feedback_kind: StringProperty(name="結果類型", default="INFO")
    inspection_step: IntProperty(default=-1, min=-1, max=15)
    inspection_reason: StringProperty(default="")
    inspection_actual: StringProperty(default="")
    inspection_suggestion: StringProperty(default="")
    show_instructions: BoolProperty(name="展開完整步驟", default=False)
    target: PointerProperty(name="練習網格", type=bpy.types.Object)
    multires_profile: StringProperty(default="")
    panel_button: PointerProperty(type=bpy.types.Object)
    handoff_image: PointerProperty(type=bpy.types.Image)
    reuse_local: PointerProperty(type=bpy.types.Collection)
    reuse_linked: PointerProperty(type=bpy.types.Collection)
    scatter_tree: PointerProperty(type=bpy.types.NodeTree)
    scatter_seed: IntProperty(default=0)
    scatter_density: FloatProperty(default=0)
    scatter_positions: StringProperty(default="")
    railing_tree: PointerProperty(type=bpy.types.NodeTree)
    falloff_footprint: FloatVectorProperty(size=4)
    bridge_frame: FloatVectorProperty(size=9)
    grid_frame: FloatVectorProperty(size=6)
    knife_frame: FloatVectorProperty(size=6)
    knife_end_tolerance: FloatProperty(name="端點容許差 %",default=10,min=6,max=14,precision=0)
    assembly_items: CollectionProperty(type=BT_AssemblyMember)
    practice_target: PointerProperty(name="指定練習副本", type=bpy.types.Object)


def feedback_is_previous_success(state):
    # A passed non-final check advances step_index before the next redraw.
    if state.feedback_kind!="SUCCESS":
        return False
    logged=getattr(state,"feedback_step",-1)
    if logged>=0:
        return logged!=state.step_index
    return not state.completed and state.step_index>0  # pre-v0.38 saved state



def lesson_id(scene):
    key = scene.bt_active_lesson
    return key if key in LESSON_STATES else "table_basics"


def lesson_state(scene, key=None):
    return getattr(scene, LESSON_STATES[key or lesson_id(scene)])


CLASSES = (BT_AssemblyMember,BT_LessonState)


def _map_filters_changed(scene, _context):
    scene.bt_skill_page = 1


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    for state in LESSON_STATES.values():
        setattr(bpy.types.Scene, state, PointerProperty(type=BT_LessonState))
    bpy.types.Scene.bt_skill_page = IntProperty(name="技能頁次",default=1,min=1,max=99)
    bpy.types.Scene.bt_skill_scope = EnumProperty(name="範圍",items=(
        ("ALL","全部路線","跨所有路線瀏覽",0),
        ("TRACK","選定路線","只顯示目前瀏覽的學習路線",1),
    ),default="TRACK",update=_map_filters_changed)
    bpy.types.Scene.bt_skill_filter = EnumProperty(name="進度篩選",items=(
        ("ALL","全部狀態","顯示此範圍所有課程",0),
        ("NEW","未練（此場景）","本場景未開始，其他場景的練習仍可能有本機記錄",1),
        ("DOING","進行中（此場景）","本場景已開始、尚未完成",2),
        ("DONE","已完成（此場景）","按本場景的課程進度篩選",3),
        ("VERIFIED","本機已驗證","本機實際通過完整課程檢查，不看舊場景的完成標記",4),
    ),default="ALL",update=_map_filters_changed)
    bpy.types.Scene.bt_catalog_track = EnumProperty(name="學習路線", items=TRACK_ITEMS, default="FOUND",
                                                     update=_map_filters_changed)
    bpy.types.Scene.bt_active_lesson = StringProperty(name="目前課程", default="table_basics")


def unregister():
    for key in ("bt_catalog_track", "bt_active_lesson", "bt_skill_filter", "bt_skill_scope", "bt_skill_page", *LESSON_STATES.values()):
        if hasattr(bpy.types.Scene, key):
            delattr(bpy.types.Scene, key)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
