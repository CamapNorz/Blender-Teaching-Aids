"""Read-only checks on the explicitly designated exercise mesh."""

import bmesh

from .compound_curve_checks import KEY as COMPOUND_CURVE_KEY, check_compound_curve

from .retopo_vent_checks import KEY as RETOPO_VENT_KEY, check_vent

from .focused_rim_checks import KEY as FOCUSED_RIM_KEY, check_focused_rim

from .trim_checks import KEY as TRIM_KEY, check_trim

from .scatter_checks import KEYS as SCATTER_KEYS, check_scatter

from .print_fit_checks import KEY as PRINT_FIT_KEY, check_print_fit

from .validators import ValidationResult
from .repair_mirror_checks import check_repair, check_mirror
from .surface_checks import OBJECT_KEYS, check_surface
from .panel_stack_checks import KEYS as PANEL_STACK_KEYS, check_panel_stack
from .panel_checks import KEYS as PANEL_KEYS, check_panel
from .uv_shared_checks import KEYS as UV_SHARED_KEYS, check_uv_shared
from .uv_checks import KEYS as UV_KEYS, check_uv
from .curve_checks import KEYS as CURVE_KEYS, check_curves
from .organic_checks import KEYS as ORGANIC_KEYS, check_organic
from .nodes_checks import NODES_KEYS, check_nodes
from .capstone_checks import CAPSTONE_KEYS, check_capstone
from .sculpt_checks import SCULPT_KEYS, check_sculpt
from .output_checks import OUTPUT_KEYS, check_output
from .warmup_checks import WARMUP_KEYS, check_warmup
from .transfer_checks import TRANSFER_KEYS, check_transfer
from .solidify_checks import SOLIDIFY_KEYS, check_solidify
from .reference_checks import REFERENCE_KEYS, check_reference
from .topology_checks import TOPOLOGY_KEYS, check_topology
from .shading_checks import SHADING_KEYS, check_shading
from .assembly_checks import ASSEMBLY_KEYS, check_assembly
from .lattice_checks import LATTICE_KEYS, check_lattice
from .railing_checks import KEYS as RAILING_KEYS, check_railing
from .texture_handoff_checks import KEYS as TEXTURE_HANDOFF_KEYS, check_texture_handoff
from .reuse_checks import KEYS as REUSE_KEYS, check_reuse
from .controller_checks import KEYS as CONTROLLER_KEYS, check_controller
from .normal_bake_checks import KEYS as NORMAL_BAKE_KEYS, check_normal_bake
from .multires_checks import KEYS as MULTIRES_KEYS, check_multires
from .lod_checks import KEYS as LOD_KEYS, check_lod
from .grid_fill_checks import KEYS as GRID_FILL_KEYS, check_grid_fill
from .elbow_checks import KEYS as ELBOW_KEYS, check_elbow
from .radial_checks import KEYS as RADIAL_KEYS, check_radial
from .lathe_checks import LATHE_KEYS, check_lathe
from .figure_checks import FIGURE_KEYS, check_figure
from .falloff_checks import FALLOFF_KEYS, check_falloff
from .surface_fit_checks import SURFACE_FIT_KEYS, check_surface_fit
from .bridge_checks import BRIDGE_KEYS, check_bridge
from .knife_checks import KNIFE_KEYS, check_knife


def _ok(message):
    return ValidationResult(True, message)


def _no(message):
    return ValidationResult(False, message)


def _near(val, expected, tolerance=.08):
    return abs(val - expected) <= tolerance


def _cube(bm):
    return (
        len(bm.verts) == 8 and len(bm.faces) == 6
        and all(len(face.verts) == 4 for face in bm.faces)
        and all(all(_near(abs(axis), 1, .02) for axis in vert.co) for vert in bm.verts)
        and _outer_cube_present(bm)
        and all(edge.is_manifold and edge.is_contiguous for edge in bm.edges)
    )


def _plane_face(face, z, radius):
    coords = [v.co for v in face.verts]
    return len(coords) == 4 and all(
        _near(v.z, z) and _near(abs(v.x), radius) and _near(abs(v.y), radius) for v in coords
    ) and len({(v.x > 0, v.y > 0) for v in coords}) == 4


def _outer_cube_present(bm):
    coords = {
        tuple(axis > 0 for axis in v.co)
        for v in bm.verts if all(_near(abs(axis), 1, .04) for axis in v.co)
    }
    return len(coords) == 8


def _selection(context, bm, key):
    modes = {"select_vertex":(0, "上排 1", "頂點", bm.verts),
             "select_edge":(1, "上排 2", "邊", bm.edges),
             "select_face":(2, "上排 3", "面", bm.faces),
             "select_top":(2, "上排 3", "面", bm.faces)}
    i, key_name, word, elements = modes[key]
    mode = tuple(context.scene.tool_settings.mesh_select_mode)
    if mode != tuple(n == i for n in range(3)):
        return _no(f"請先按 {key_name} 切換成單一{word}選取模式。")
    selected = [e for e in elements if e.select and not e.hide]
    if len(selected) != 1:
        return _no(f"目前選了 {len(selected)} 個{word}；先 Alt + A，再只點選一個。")
    if key == "select_edge":
        a, b = (v.co for v in selected[0].verts)
        if not (_near(a.x,b.x,.04) and _near(a.y,b.y,.04) and abs(a.z-b.z) > 1.5):
            return _no("這不是垂直邊，轉一下視角，選擇沿 Z 軸的一條邊。")
    if key == "select_top" and not _plane_face(selected[0], 1, 1):
        return _no("目前選的是側面或底面。切到正上方，再選高度 Z = 1 的頂面。")
    return _ok(f"已正確選取一個{word}。")


def _center_loop(bm):
    if not _outer_cube_present(bm) or len(bm.verts) != 12 or len(bm.faces) != 10:
        return _no("尚未找到把四個側面各分成兩片的單一環切；請在垂直邊附近按 Ctrl + R。")
    cut = [v for v in bm.verts if not all(_near(abs(axis),1,.04) for axis in v.co)]
    if len(cut) != 4 or any(not (_near(v.co.z,0) and _near(abs(v.co.x),1) and _near(abs(v.co.y),1)) for v in cut):
        return _no("新環線沒有水平置中。重新環切，左鍵建立後按右鍵，取消位移。")
    corners = {(v.co.x>0,v.co.y>0) for v in cut}
    if len(corners)!=4:
        return ValidationResult(False,"環線雖然在中間，但有角落的頂點疊在一起或移錯位置。",
                                f"中間四點只占到 {len(corners)}／4 個側面交角。",
                                "由頂視看，中間四點要各自對齊原方塊的一根垂直稜；復原錯移，再讓環線置中。")
    points = {v:(v.co.x>0,v.co.y>0,0 if v in cut else (1 if v.co.z>0 else -1))
              for v in bm.verts}
    expected = {frozenset((x,y,z) for x in (False,True) for y in (False,True))
                for z in (-1,1)}
    for fixed in (0,1):
        for side in (False,True):
            for levels in ((-1,0),(0,1)):
                expected.add(frozenset(p for p in points.values() if p[fixed]==side and p[2] in levels))
    actual={frozenset(points[v] for v in f.verts) for f in bm.faces}
    if actual!=expected or any(len(f.verts)!=4 or f.calc_area()<=1e-7 for f in bm.faces):
        return ValidationResult(False,"環線沒有把原來的四個側面各切成上下兩片。",
                                f"符合原側面或上下蓋的面：{len(actual & expected)}／10。",
                                "頂面與底面各留一片；每一個側面只應出現一條水平中線，不要接到斜對角。")
    if any(not e.is_manifold for e in bm.edges):
        return _no("環線有破口或游離線。四個側面和原本的上下蓋，應共用原來的邊。")
    if any(not e.is_contiguous for e in bm.edges):
        return ValidationResult(False,"水平環線已找到，但有些面方向不同。",
                                suggestion="編輯模式全選（A）→ Shift + N（重算外側），不必重做環切。")
    volume=bm.calc_volume(signed=True)
    if volume<=1e-7:
        return ValidationResult(False,"環切置中，但這個封閉方塊的面全部朝內。",
                                f"有向體積 {volume:+.2f}；這顆方塊朝外時應為正值。",
                                "編輯模式全選（A）→ Shift + N（Recalculate Outside／重算外側），不用重做環切。")
    return _ok("水平環切通過：四個側面各分成兩片，外形維持不變。")


def _crate_inset(bm):
    if not _outer_cube_present(bm) or not any(_plane_face(f,1,.75) for f in bm.faces):
        return _no("找不到 Z = 1 的內插面。保留外框，用 I 內插約 0.25。")
    if len(bm.verts) != 12 or len(bm.faces) != 10:
        return _no("箱口需要一圈新邊形成四個邊框面，先確認只對頂面做一次內插。")
    return _ok("箱口邊框與中間內面已就緒。")


def _side_for(face, axis, sign):
    verts = [v.co for v in face.verts]
    other = 1 - axis
    return (len(verts) == 4 and all(_near(p[axis], sign*.75) and _near(abs(p[other]), .75) for p in verts)
            and sum(_near(p.z, 1) for p in verts) == 2 and sum(_near(p.z, .4) for p in verts) == 2)


def _crate_recess(bm, final):
    if not _outer_cube_present(bm) or not any(_plane_face(f,.4,.75) for f in bm.faces):
        return _no("找不到比箱口低約 0.60 的內底。只選內插小面，再使用 E 輸入 -0.6。")
    if not all(any(_side_for(f, a, sign) for f in bm.faces) for a in (0,1) for sign in (-1,1)):
        return _no("內底找到了，但沒有四片連接箱口的垂直內壁；請用擠出 E，不是直接移動 G。")
    if final:
        if any(not v.link_faces for v in bm.verts) or any(not e.is_manifold or not e.is_contiguous for e in bm.edges):
            return _no("找到破邊、游離點或面方向不一致；先恢復缺面，必要時全選後 Shift + N。")
        if any(f.calc_area() < 1e-7 for f in bm.faces) or bm.calc_volume(signed=True) <= 1e-7:
            return _no("存在退化面或整體方向反了；檢查重疊面，必要時 Shift + N。")
        reached = {next(iter(bm.faces))}
        frontier = list(reached)
        while frontier:
            for edge in frontier.pop().edges:
                for face in edge.link_faces:
                    if face not in reached:
                        reached.add(face)
                        frontier.append(face)
        if len(reached) != len(bm.faces):
            return _no("網格內有分離的面塊；箱子應該只有一個連續的外殼。")
    return _ok("收納箱完成：內底、四片內壁及封閉網格皆通過。" if final else "凹槽正確，找到內底與四片內壁。")



def check_exercise(context, state, key):
    if key in KNIFE_KEYS:
        return check_knife(context, state, key)
    if key in BRIDGE_KEYS:
        return check_bridge(context, state, key)
    if key==FOCUSED_RIM_KEY:
        return check_focused_rim(context)
    if key in SURFACE_FIT_KEYS:
        return check_surface_fit(context, state, key)
    if key in FALLOFF_KEYS:
        return check_falloff(context, state, key)
    if key in FIGURE_KEYS:
        return check_figure(context, state, key)
    if key in RAILING_KEYS:
        return check_railing(context,state,key)
    if key in TEXTURE_HANDOFF_KEYS:
        return check_texture_handoff(context,state,key)
    if key in REUSE_KEYS:
        return check_reuse(context,state,key)
    if key in CONTROLLER_KEYS:
        return check_controller(context,state,key)
    if key in NORMAL_BAKE_KEYS:
        return check_normal_bake(context,state,key)
    if key in MULTIRES_KEYS:
        return check_multires(context,state,key)
    if key in LOD_KEYS:
        return check_lod(context,state,key)
    if key in GRID_FILL_KEYS:
        return check_grid_fill(context,state,key)
    if key in ELBOW_KEYS:
        return check_elbow(context,state,key)
    if key in RADIAL_KEYS:
        return check_radial(context,state,key)
    if key in LATHE_KEYS:
        return check_lathe(context, state, key)
    if key in LATTICE_KEYS:
        return check_lattice(context, state, key)
    if key in ASSEMBLY_KEYS:
        return check_assembly(context, state, key)
    if key in SHADING_KEYS:
        return check_shading(context, state, key)
    if key in TOPOLOGY_KEYS:
        return check_topology(context, state, key)
    if key in REFERENCE_KEYS:
        return check_reference(context, state, key)
    if key in SOLIDIFY_KEYS:
        return check_solidify(context, state, key)
    if key in TRANSFER_KEYS:
        return check_transfer(context, state, key)
    if key in WARMUP_KEYS:
        return check_warmup(context, state, key)
    if key==PRINT_FIT_KEY:
        return check_print_fit(context)
    if key in OUTPUT_KEYS:
        return check_output(context, state, key)
    if key in SCULPT_KEYS:
        return check_sculpt(context, state, key)
    if key in CAPSTONE_KEYS:
        return check_capstone(context, state, key)
    if key in SCATTER_KEYS:
        return check_scatter(context,state,key)
    if key in NODES_KEYS:
        return check_nodes(context, state, key)
    if key==RETOPO_VENT_KEY:
        return check_vent(context)
    if key in ORGANIC_KEYS:
        return check_organic(context,state,key)
    if key==TRIM_KEY:
        return check_trim(context)
    if key==COMPOUND_CURVE_KEY:
        return check_compound_curve(context)
    if key in CURVE_KEYS:
        return check_curves(context,state,key)
    if key in UV_SHARED_KEYS:
        return check_uv_shared(context,state,key)
    if key in UV_KEYS:
        return check_uv(context,state,key)
    if key in PANEL_STACK_KEYS:
        return check_panel_stack(context,state,key)
    if key in PANEL_KEYS:
        return check_panel(context,state,key)
    target = context.active_object if key == "exercise_cube" else state.target
    if target is None or target.type != "MESH" or context.scene.objects.get(target.name) != target:
        return _no("找不到練習網格。選取新的立方體，回第一步重新指定。")
    if key == "exercise_cube" and context.mode != "OBJECT":
        return _no("請先在物件模式選取一顆預設尺寸、還沒編輯過的立方體。")
    if key == "mirror_live" and (context.mode != "OBJECT" or context.active_object != target):
        return _no(f"請回到物件模式並選取「{target.name}」，再檢查修改器。")
    if key in OBJECT_KEYS and (context.mode != "OBJECT" or context.active_object != target):
        return _no(f"請用 Tab 回物件模式並選回「{target.name}」，再檢查。")
    if key not in ({"exercise_cube", "mirror_live"} | OBJECT_KEYS) and (context.mode != "EDIT_MESH" or context.active_object != target):
        return _no(f"請選回「{target.name}」，再按 Tab 進入網格編輯模式。")
    if key not in ({"exercise_cube", "mirror_live", "center_loop"} | OBJECT_KEYS) and len(context.objects_in_mode) != 1:
        return _no("目前有多個物件一起進入編輯模式。Tab 退出，只選練習網格再重進。")
    own = target.mode != "EDIT"
    bm = bmesh.new() if own else bmesh.from_edit_mesh(target.data)
    try:
        if own:
            bm.from_mesh(target.data)
        bm.faces.ensure_lookup_table()
        if key == "exercise_cube":
            return _ok(f"已指定練習網格「{target.name}」。") if _cube(bm) else _no("這顆網格不是未編輯的預設立方體。請新增一顆，再重試。")
        if key.startswith("select_"):
            return _selection(context, bm, key)
        if key == "center_loop":
            return _center_loop(bm)
        if key == "crate_inset":
            return _crate_inset(bm)
        if key in {"crate_recess", "crate_final"}:
            return _crate_recess(bm, key == "crate_final")
        if key.startswith("repair_"):
            return check_repair(bm,key)
        if key.startswith("mirror_"):
            return check_mirror(context,target,bm,key)
        if key in OBJECT_KEYS:
            return check_surface(context,target,bm,key)
        return _no("找不到本步驟的檢查規則。")
    finally:
        if own:
            bm.free()
