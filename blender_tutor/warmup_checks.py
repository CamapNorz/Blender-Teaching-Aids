"""Validate visible beginner outcomes; input gestures are never inferred."""

from itertools import product
from math import isclose

from .validators import ValidationResult

WARMUP_KEYS = {"warm_dimensions_ref", "warm_object_scale", "warm_edit_scale",
               "warm_axes_ref", "warm_axes_move", "warm_snap", "warm_origin", "warm_pivot"}

UNIT = ((1,0,0),(0,1,0),(0,0,1))
TURN = ((0,1,0),(-1,0,0),(0,0,1))
BACK = ((0,-1,0),(1,0,0),(0,0,1))
TOL = .003


def _result(ok, message, actual="", suggestion=""):
    return ValidationResult(ok, message, actual, suggestion)


def _numbers(values):
    return ", ".join(f"{v:.2f}" for v in values)


def _near(actual, desired):
    return all(isclose(a,b,rel_tol=0,abs_tol=TOL) for a,b in zip(actual,desired))


def _step_matrix(obj, cols):
    actual = obj.matrix_world.to_3x3().col
    return all(_near(a,b) for a,b in zip(actual,cols))


def _shape(obj, size, center=(0,0,0)):
    if len(obj.data.vertices)!=8 or len(obj.data.edges)!=12 or len(obj.data.polygons)!=6:
        return False
    allowed = [tuple(c+s*n*.5 for c,s,n in zip(center,signs,size))
               for signs in product((-1,1),repeat=3)]
    for v in obj.data.vertices:
        idx = next((i for i,co in enumerate(allowed) if _near(v.co,co)),None)
        if idx is None:
            return False
        allowed.pop(idx)
    planes = set()
    for face in obj.data.polygons:
        coords = [obj.data.vertices[i].co for i in face.vertices]
        if len(coords)!=4:
            return False
        key = next(((axis,sign) for axis in range(3) for sign in (-1,1)
                    if all(abs(p[axis]-(center[axis]+sign*size[axis]*.5)) < TOL for p in coords)),None)
        if key is None or key in planes:
            return False
        planes.add(key)
    return True


def check_warmup(context, state, key):
    active = context.active_object
    if not active or active.type != "MESH" or context.mode != "OBJECT":
        return _result(False, "按 Tab 回 Object Mode（物件模式），再選練習網格。")
    if active.modifiers or active.parent or active.constraints or active.data.shape_keys:
        return _result(False, "請用單純的練習積木，不帶修改器、父物件、拘束或形態鍵。")
    start = active.matrix_world.translation
    dims = active.dimensions
    if key in {"warm_dimensions_ref", "warm_axes_ref"}:
        target = (2,2,2) if key == "warm_dimensions_ref" else (2,1,1)
        if not _step_matrix(active, UNIT) or not _near(start,(0,0,0)) or not _shape(active,target):
            text = ("請選在世界原點、未改動的 2 × 2 × 2 預設立方體。"
                    if key == "warm_dimensions_ref" else
                    "新積木應在世界原點、旋轉 0、Scale 1，網格尺寸 2 × 1 × 1。請在編輯模式縮 Y 和 Z。")
            return _result(False, text)
        return _result(True, "已指定練習網格。請用同一個網格做後續步驟。")
    if active != state.target:
        return _result(False, "請選回第一步指定的練習網格。若已刪除，回第一步指定新的。")
    if key in {"warm_object_scale","warm_edit_scale"}:
        if not _near(start,(0,0,0)):
            return _result(False, "位置變了。只改目前這堂的縮放或網格，不移動原點。")
        if not _near(dims,(2,2,1)):
            return _result(False, "尺寸還不是 2 × 2 × 1。",
                           f"Dimensions ({_numbers(dims)})，Scale ({_numbers(active.scale)})。",
                           "若高度是 0.5，可能兩處都縮到了。先檢查物件 Scale Z，再看網格。")
        if key == "warm_object_scale":
            if not _step_matrix(active,((1,0,0),(0,1,0),(0,0,.5))) or not _shape(active,(2,2,2)):
                return _result(False, "外形對了，但這一步要保留原始八個點，只在物件模式把 Scale Z 設為 0.5。")
            return _result(True, "外觀 2 × 2 × 1，網格仍是原立方體，外層 Scale Z=0.5。")
        if not _step_matrix(active,UNIT) or not _shape(active,(2,2,1)):
            return _result(False, "外形對了，但網格的八個點應在高度 1 的位置，外層 Scale 保持 1、1、1。")
        return _result(True, "同樣是 2 × 2 × 1，現在尺寸寫在網格，外層 Scale 都是 1。")

    cursor = context.scene.cursor.location
    if key == "warm_axes_move":
        if not _step_matrix(active, TURN):
            return _result(False, "旋轉還不對：Z 應正轉 90°，所以積木的局部 +X 指向世界 +Y。")
        if not _near(start,(-1,2,0)) or not _shape(active,(2,1,1)):
            return _result(False, "最後位置應是 (-1, 2, 0)。在 Global 時 G X X 沿局部 X，G X 沿世界 X。")
        return _result(True, "局部 +X 指向世界 +Y；積木的位置到了 (-1, 2, 0)。")
    if key == "warm_snap":
        if not _near(cursor,(3,2,0)):
            return _result(False, "先在 N → View 設 3D 游標 (3, 2, 0)，不是 Item → Location。")
        if not _near(start,cursor) or not _shape(active,(2,1,1)) or not _step_matrix(active,TURN):
            return _result(False, "積木原點還沒到游標，或積木被縮放／轉向。只選積木再用 Selection to Cursor。")
        return _result(True, "游標與積木原點重合；網格沒有變形。")
    if key == "warm_origin":
        if not _near(cursor,(3,2,-.5)) or not _near(start,cursor):
            return _result(False, "3D 游標與物件原點都應在 (3, 2, -0.5)。",
                           f"游標 ({_numbers(cursor)})；原點 ({_numbers(start)})。",
                           "先輸入 3D Cursor，再用 Origin to 3D Cursor；不是 Selection to Cursor。")
        if not _shape(active,(2,1,1),(0,0,.5)) or not _step_matrix(active,TURN):
            return _result(False, "原點到了，但積木也被搬動了。復原，再用 Origin to 3D Cursor，不是 Selection to Cursor。")
        return _result(True, "原點已在底部中央，網格仍停在原來位置。")
    if not _near(cursor,(0,2,-.5)) or context.scene.tool_settings.transform_pivot_point != "CURSOR":
        return _result(False, "確認 3D 游標在 (0, 2, -0.5)，而 Transform Pivot Point 是 3D Cursor。")
    if not _near(start,(-3,2,-.5)) or not _step_matrix(active,BACK) or not _shape(active,(2,1,1),(0,0,.5)):
        return _result(False, "積木沒有繞游標半圈抵達 (-3, 2, -0.5)。若只原地轉，先復原再改為 3D Cursor 樞紐。")
    return _result(True, "積木繞游標半圈，原點仍在積木底部。現在可把樞紐切回 Median Point。")
