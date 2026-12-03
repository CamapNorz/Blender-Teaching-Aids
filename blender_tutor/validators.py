"""Result-based scene validation for the table lesson."""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose

import bpy


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    message: str


def _mesh_objects(scene: bpy.types.Scene) -> list[bpy.types.Object]:
    return [obj for obj in scene.objects if obj.type == "MESH" and not obj.hide_get()]


def _near(value: float, target: float, tolerance: float) -> bool:
    return abs(float(value) - target) <= tolerance


def _tabletop_shape(obj: bpy.types.Object) -> bool:
    dims = obj.dimensions
    return dims.x >= 4.5 and dims.y >= 2.2 and 0.12 <= dims.z <= 0.65


def _leg_shape(obj: bpy.types.Object) -> bool:
    dims = obj.dimensions
    return 0.15 <= dims.x <= 0.8 and 0.15 <= dims.y <= 0.8 and 1.3 <= dims.z <= 2.6


def find_tabletop(scene: bpy.types.Scene) -> bpy.types.Object | None:
    candidates = [obj for obj in _mesh_objects(scene) if _tabletop_shape(obj)]
    if not candidates:
        return None
    return max(candidates, key=lambda obj: obj.dimensions.x * obj.dimensions.y)


def find_legs(scene: bpy.types.Scene, tabletop: bpy.types.Object | None = None) -> list[bpy.types.Object]:
    tabletop = tabletop or find_tabletop(scene)
    if tabletop is None:
        return []
    legs = []
    for obj in _mesh_objects(scene):
        if obj == tabletop or not _leg_shape(obj):
            continue
        if obj.location.z > tabletop.location.z:
            continue
        legs.append(obj)
    return legs


def validate_workspace_ready(scene: bpy.types.Scene) -> ValidationResult:
    return ValidationResult(True, "教學場景已準備好。先試著旋轉視角，再開始建立桌面。")


def validate_tabletop(scene: bpy.types.Scene) -> ValidationResult:
    tabletop = find_tabletop(scene)
    if tabletop is None:
        return ValidationResult(False, "還找不到桌面。請把一個立方體縮放成寬而薄的長方體。")
    if not _near(tabletop.location.z, 2.15, 0.8):
        return ValidationResult(False, "桌面的形狀正確，但高度不對。請用 G Z 將中心移到約 Z = 2.15。")
    return ValidationResult(True, "找到桌面了。下一步要套用縮放，讓倒角保持一致。")


def validate_tabletop_scale(scene: bpy.types.Scene) -> ValidationResult:
    tabletop = find_tabletop(scene)
    if tabletop is None:
        return ValidationResult(False, "找不到桌面，請先回到上一步完成桌面。")
    if not all(isclose(float(value), 1.0, abs_tol=0.02) for value in tabletop.scale):
        return ValidationResult(False, "桌面的 Scale 還不是 1、1、1。請在 Object Mode 使用 Ctrl + A > Scale。")
    return ValidationResult(True, "縮放已套用。現在可以建立第一條桌腳。")


def validate_first_leg(scene: bpy.types.Scene) -> ValidationResult:
    tabletop = find_tabletop(scene)
    if tabletop is None:
        return ValidationResult(False, "找不到桌面。")
    legs = find_legs(scene, tabletop)
    if not legs:
        return ValidationResult(False, "還找不到桌腳。它應該是桌面下方細長的立方體，底部接近地面。")
    leg = legs[0]
    if abs(leg.location.x) < tabletop.dimensions.x * 0.25 or abs(leg.location.y) < tabletop.dimensions.y * 0.25:
        return ValidationResult(False, "桌腳尺寸接近了，但還在桌面中央附近。請把它移到一個角落。")
    return ValidationResult(True, "第一條桌腳完成。接著把它複製到另外三個角落。")


def _has_four_quadrants(legs: list[bpy.types.Object]) -> bool:
    quadrants = {(1 if obj.location.x >= 0 else -1, 1 if obj.location.y >= 0 else -1) for obj in legs}
    return len(quadrants) == 4


def validate_four_legs(scene: bpy.types.Scene) -> ValidationResult:
    tabletop = find_tabletop(scene)
    legs = find_legs(scene, tabletop)
    if len(legs) < 4:
        return ValidationResult(False, f"目前只找到 {len(legs)} 條桌腳。請複製到四個角落。")
    if not _has_four_quadrants(legs):
        return ValidationResult(False, "已找到四條桌腳，但它們沒有分布在桌面的四個角落。請檢查 X、Y 位置。")
    return ValidationResult(True, "四條桌腳的位置正確，而且使用哪種複製方法都可以。")


def _bevel_modifier(obj: bpy.types.Object):
    return next((modifier for modifier in obj.modifiers if modifier.type == "BEVEL"), None)


def validate_bevel(scene: bpy.types.Scene) -> ValidationResult:
    tabletop = find_tabletop(scene)
    if tabletop is None:
        return ValidationResult(False, "找不到桌面。")
    modifier = _bevel_modifier(tabletop)
    if modifier is None:
        return ValidationResult(False, "桌面還沒有 Bevel Modifier。請在右側扳手圖示中加入 Bevel。")
    if float(modifier.width) <= 0.001:
        return ValidationResult(False, "Bevel 已加入，但 Amount 幾乎是 0。請調整到約 0.05。")
    return ValidationResult(True, "倒角已加入，桌面的邊緣不再完全銳利。")


def validate_final_table(scene: bpy.types.Scene) -> ValidationResult:
    checks = (
        validate_tabletop(scene),
        validate_tabletop_scale(scene),
        validate_four_legs(scene),
        validate_bevel(scene),
    )
    failure = next((result for result in checks if not result.ok), None)
    if failure:
        return ValidationResult(False, f"最後檢查尚未通過：{failure.message}")
    return ValidationResult(True, "恭喜！你完成了第一張低多邊形桌子，也走完了第一堂建模課。")


VALIDATORS = {
    "workspace_ready": validate_workspace_ready,
    "tabletop": validate_tabletop,
    "tabletop_scale": validate_tabletop_scale,
    "first_leg": validate_first_leg,
    "four_legs": validate_four_legs,
    "bevel": validate_bevel,
    "final_table": validate_final_table,
}


def validate(scene: bpy.types.Scene, validator_name: str) -> ValidationResult:
    validator = VALIDATORS.get(validator_name)
    if validator is None:
        return ValidationResult(False, "這個步驟缺少檢查規則，請回報此問題。")
    return validator(scene)
