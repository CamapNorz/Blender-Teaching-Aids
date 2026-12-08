"""Assisted preflight, not automatic exporting or certification for any device."""

from math import isfinite

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .capstone_checks import _closed_connected, _surface, _uv
from .panel_checks import _bounds
from .validators import ValidationResult

OUTPUT_KEYS = {"realtime_source", "realtime_copy", "realtime_ready",
               "print_source", "print_wall", "print_release"}
GAME_LIMIT = 2000
PRINT_LIMIT = 16000


def _result(ok, message):
    return ValidationResult(ok, message)


def _transforms_clean(obj, require_rotation=True):
    """Use matrix bases, so parent scale or rotation cannot hide behind Apply."""
    matrix = obj.matrix_world.to_3x3()
    axes = tuple(matrix.col)
    if (any(abs(a.length-1) > .002 for a in axes)
            or any(abs(axes[i].dot(axes[j])) > .002 for i,j in ((0,1),(0,2),(1,2)))
            or matrix.determinant() < 0):
        return False
    return (not require_rotation or all(abs(matrix[i][j] - (i==j)) < .002
                                        for i in range(3) for j in range(3)))


def _basic_surface(bm, max_faces):
    return (0 < len(bm.faces) <= max_faces
            and all(v.link_faces and all(isfinite(x) for x in v.co) for v in bm.verts)
            and all(f.calc_area() > 1e-14 for f in bm.faces))


def _surface_matches(context, source, candidate):
    with _surface(context, source) as original, _surface(context, candidate) as final:
        if not _basic_surface(original,40000) or not _basic_surface(final,GAME_LIMIT):
            return False
        # Compare in a shared coordinate system: an allowed origin move must not
        # move any part of the model in the scene.
        shift = source.matrix_world.translation
        for bm,obj in ((original,source),(final,candidate)):
            mat = obj.matrix_world.copy()
            mat.translation -= shift
            for v in bm.verts:
                v.co = mat @ v.co
            bm.normal_update()
        lo,hi = _bounds(original)
        qlo,qhi = _bounds(final)
        span = max(y-x for x,y in zip(lo,hi))
        if span <= 1e-7:
            return False
        tol = span*.035
        if any(abs(a-b) > tol for a,b in zip(lo+hi,qlo+qhi)):
            return False
        for sample,target in ((original,final),(final,original)):
            tree = BVHTree.FromBMesh(target)
            tests = [v.co for v in sample.verts] + [
                (a.vert.co+b.vert.co+c.vert.co)/3 for a,b,c in sample.calc_loop_triangles()]
            if any(tree.find_nearest(v,tol)[0] is None for v in tests):
                return False
    return True


def _realtime(context, state, active, key):
    if key == "realtime_source":
        with _surface(context, active) as bm:
            if not _basic_surface(bm,40000):
                return _result(False, "請選一個有有效表面的原件；此小道具練習不接受空網格、游離點或超過四萬個面的原件。")
        return _result(True, "已指定可編輯原件。保留它，再建立交付副本。")
    source = state.target
    if source is None or source.type != "MESH" or context.scene.objects.get(source.name) != source:
        return _result(False, "找不到課程原件；回第一步重新指定。")
    if (active == source or active.data == source.data or active.modifiers or active.data.shape_keys
            or active.parent or active.constraints):
        return _result(False, "要交付獨立、無修改器／形態鍵、非父子綁定的網格。只在副本整理，不選原件。")
    if key == "realtime_ready" and active != state.practice_target:
        return _result(False, "請選上一個步驟通過的同一個遊戲網格副本。")
    active.data.calc_loop_triangles()
    count = len(active.data.loop_triangles)
    if not (0 < count <= GAME_LIMIT):
        return _result(False, f"目前 {count} 三角面；這個小道具練習需要 1–{GAME_LIMIT} 三角面。降低細分或整理看不出的面。")
    if not _surface_matches(context,source,active):
        return _result(False, "副本位置或外形變動太多，或有游離／退化元素。先保住原件的輪廓和擺放，再減面。")
    if key == "realtime_copy":
        return _result(True, f"已指定獨立交付件；實際 {count} 三角面，外形仍符合原件。")
    if not _transforms_clean(active):
        return _result(False, "只在副本 Apply Rotation & Scale，讓旋轉為 0、Scale 為 1，物件外形仍留在原位置。")
    verts = [v.co for v in active.data.vertices]
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    span = max(b-a for a,b in zip(lo,hi))
    # Tight enough to teach a useful pivot, not exact centering.
    if max(abs((lo[0]+hi[0])*.5),abs((lo[1]+hi[1])*.5),abs(lo[2])) > .035*span:
        return _result(False, "原點還不在底部中央。從側面確認底面 Z，並從頂視將原點對到邊界盒中心。")
    uv = _uv(active.data)
    if not uv.ok:
        return uv
    return _result(True, f"{count} 三角面、底部中央原點與變換通過。{uv.message} GLB 請自行匯出並重匯入驗收。")


def _dimensions_mm(context):
    settings = context.scene.unit_settings
    units = float(settings.scale_length)
    return units*1000 if settings.system == "METRIC" and isfinite(units) and units>0 else None


def _measure_print(context, active, key):
    mm = _dimensions_mm(context)
    if mm is None:
        return _result(False, "請把 Scene → Units 設為 Metric，並設定適合的 Unit Scale。只改畫面標示，不會改實際比例。")
    if not _transforms_clean(active, require_rotation=False):
        return _result(False, "請套用 Scale，使物件比例為 1；不要依賴父物件縮放或負縮放。")
    with _surface(context, active) as bm:
        if len(bm.faces) > PRINT_LIMIT:
            return _result(False, "這是輕量小樣；細分後的面過多，請保留不超過 16,000 個面的測試物件。")
        if not _closed_connected(bm):
            return _result(False, "找到孔洞邊、方向不一致或未連成一體的外殼。先查 Non-Manifold、重算法線，並檢查分離零件。")
        # In millimeters so hit and tolerance values never depend on Blender units.
        for vert in bm.verts:
            vert.co *= mm
        bm.normal_update()
        lo,hi = _bounds(bm)
        w,d,h = (b-a for a,b in zip(lo,hi))
        if not (24 <= w <= 38 and 16 <= d <= 28 and 5 <= h <= 9):
            return _result(False, f"目前約 {w:.1f} × {d:.1f} × {h:.1f} mm。這堂小樣約 30 × 20 × 6 mm；請查 Unit Scale 與 Dimensions，別只換顯示單位。")
        if key == "print_source":
            return _result(True, f"已指定小樣，實際約 {w:.1f} × {d:.1f} × {h:.1f} mm。")
        return _probe_print(bm, lo, hi, key)


def _probe_print(bm, lo, hi, key):
    tree = BVHTree.FromBMesh(bm)
    center = Vector(tuple((a+b)*.5 for a,b in zip(lo,hi)))
    down,up = (0,0,-1),(0,0,1)
    floors, depths, sides = [], [], []
    for dx,dy in ((0,0),(-2.5,0),(2.5,0),(0,-2),(0,2)):
        x,y = center.x+dx,center.y+dy
        top,n1,_,_ = tree.ray_cast((x,y,hi[2]+1),down,12)
        bottom,n2,_,_ = tree.ray_cast((x,y,lo[2]-1),up,12)
        if (top is None or bottom is None or n1.z < .65 or n2.z > -.65
                or hi[2]-top.z < 1.6 or bottom.z > lo[2]+.5):
            return _result(False, "中央幾處找不到開口及有底的凹槽。確認凹槽大致置中、沒有穿到底，也沒有封住頂。")
        other,_,_,_ = tree.ray_cast(bottom+Vector((0,0,.01)),up,12)
        if other is None or abs(other.z-top.z) > .12:
            return _result(False, "取樣發現底部不是連續材料；請檢查夾層、孔洞或重疊面。")
        floors.append(top.z-bottom.z)
        depths.append(hi[2]-top.z)
    z = hi[2] - min(depths)*.48
    for axis in (0,1):
        left_right = 1-axis
        for sign in (-1,1):
            direction = Vector(tuple(sign if i==axis else 0 for i in range(3)))
            for offset in (-2.,0.,2.):
                start = Vector((center.x,center.y,z))
                start[left_right] += offset
                inside,n1,_,_ = tree.ray_cast(start,direction,40)
                if inside is None or n1.dot(direction) > -.55:
                    return _result(False, "有一道側牆沒有從凹槽內側取到；轉看頂面與剖面，確認凹槽與外側沒有相通。")
                outside,n2,_,_ = tree.ray_cast(inside+direction*.01,direction,40)
                if (outside is None or n2.dot(direction) < .55
                        or abs(outside[axis] - (hi[axis] if sign>0 else lo[axis])) > 1):
                    return _result(False, "側牆材料不連續，或外壁沒有落在小樣外緣附近。請從側面看一遍。")
                sides.append((outside-inside).length)
    floor, wall = min(floors),min(sides)
    if floor < 1.48 or wall < 1.48:
        return _result(False, f"取樣最薄：底 {floor:.2f} mm、牆 {wall:.2f} mm。調整到練習目標 1.5 mm 以上。")
    final = " 仍請用切片器回讀尺寸、逐層確認及檢查未取樣處。" if key=="print_release" else ""
    return _result(True, f"取樣最薄：底 {floor:.2f} mm、牆 {wall:.2f} mm，達到小樣目標。{final}")


def check_output(context, state, key):
    active = context.active_object
    if active is None or active.type != "MESH" or context.mode != "OBJECT":
        return _result(False, "請回物件模式，選取本課要檢查的網格。")
    if key.startswith("realtime_"):
        return _realtime(context,state,active,key)
    if key != "print_source" and active != state.target:
        return _result(False, "請選回第一步指定的列印小樣；切割器或其他零件不算。")
    return _measure_print(context,active,key)
