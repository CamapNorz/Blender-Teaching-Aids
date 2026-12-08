"""Ordered learning tracks, separate from the scene's active lesson."""

TRACKS = {
    "WARM": ("建模前暖身", "物件與編輯模式、尺寸、軸向、吸附與樞紐", ("warmup_dimensions", "warmup_axes")),
    "FOUND": ("建模基礎", "從物件與編輯模式開始", ("table_basics","mesh_basics","crate","reference_stand","proportional_bulge","knife_score_panel")),
    "REPAIR": ("網格修復與鏡射", "修復法線、合併中線、保留需要的拓樸流向", ("mesh_repair","mirror","topology_hinge","bridge_duct","grid_fill_cap")),
    "HARD": ("硬表面修改器", "倒角、薄殼、著色、非破壞變形與旋轉成形", ("bevel_block","focused_lid_rim","subdivision","solidify_tray","shading_knob","lattice_canopy","lathe_vase")),
    "PANEL": ("功能零件與交件", "孔板、模組交件與跨檔重用", ("cable_panel","bake_panel","modular_assembly","paired_panel","collection_reuse")),
    "UV": ("UV 與貼圖準備", "展開、共用貼圖與可攜交件", ("unwrap_carton","pack_checker","uv_shared_atlas","texture_handoff","normal_bake_tile")),
    "CURVE": ("曲線與排列", "線材、沿線等距、徑向陣列與截面滾轉", ("curve_cable","curve_repeat","radial_dial","curve_trim","compound_curve_badge")),
    "ORGANIC": ("有機建模與重拓樸", "角色大形、表面貼合與變形拓樸", ("organic_seed","retopo_patch","retopo_vent","figure_blockout","surface_fit_label","elbow_sleeve")),
    "NODES": ("幾何節點入門", "實例、可調欄杆、曲面散布與網格交件", ("nodes_row", "nodes_realize", "nodes_railing", "nodes_scatter")),
    "SCULPT": ("雕刻入門", "體素重網格、遮罩與多級雕刻", ("sculpt_base", "sculpt_detail", "multires_plaque")),
    "CAPSTONE": ("整合實作與作品交付", "收納盤、層架挑戰與桌上控制器交件", ("organizer_form", "organizer_delivery", "transfer_shelf", "desktop_controller")),
    "OUTPUT": ("即時資產與列印交付", "遊戲網格、LOD、GLB 自檢、列印壁厚與裝配間隙", ("realtime_prop", "print_tray", "lod_rock", "print_fit_coupon")),
}
# Blender persists enum integers in .blend files, not just the identifiers.
# Keep pre-v0.14 values unchanged even though the new route is displayed first.
_TRACK_NUMBERS = {
    "FOUND": 0, "REPAIR": 1, "HARD": 2, "PANEL": 3, "UV": 4, "CURVE": 5,
    "ORGANIC": 6, "NODES": 7, "SCULPT": 8, "CAPSTONE": 9, "OUTPUT": 10, "WARM": 11,
}
TRACK_ITEMS = tuple((key, name, subtitle, _TRACK_NUMBERS[key])
                    for key, (name, subtitle, _) in TRACKS.items())


def track_for(lesson):
    return next((key for key,(_,_,ids) in TRACKS.items() if lesson in ids),"FOUND")
