"""Translate only the first desk lesson's typed lengths, not its geometry rules."""
from dataclasses import replace

import bpy


def enterable_length(units, value):
    # Blender's formatter works in physical meters. Explicit suffixes avoid
    # ambiguous bare input and work even with a fixed display length unit.
    return bpy.utils.units.to_string(
        units.system, "LENGTH", value * units.scale_length,
        precision=7, compatible_unit=True,
    )


def display_step(scene, step):
    units = scene.unit_settings
    if units.system not in {"METRIC", "IMPERIAL"}:
        return step
    if step.validator not in {"tabletop", "tabletop_scale", "first_leg"}:
        return step

    def length(value):
        return enterable_length(units, value)

    def dimensions(values):
        return "、".join(f"{axis} {length(value)}" for axis, value in zip("XYZ", values))

    tabletop = dimensions((6, 3.2, .30))
    if step.validator == "tabletop":
        height = "Z " + length(2.15)
        return replace(step,
            goal=f"依這個場景的單位，Dimensions（尺寸）填 {tabletop}；Location（位置）{height}。",
            instructions=(
                "物件模式選立方體：N → Item（項目）。輸入上方數字和單位後按 Enter，不要填進 Scale（倍率）。",
                "教學圖與檢查數字用 Blender 內部長度；上方已依目前 Unit Scale 換算，不必改場景。",
                step.instructions[-1],
            ),
            shortcuts=("N → Item → Dimensions", "Scale 倍率不換算"),
        )
    if step.validator == "tabletop_scale":
        return replace(step,
            goal="套用縮放，保持目前 Dimensions（尺寸）不變；只有 Scale（倍率）變為 1、1、1。",
            instructions=(*step.instructions[:2],
                          f"參考桌面仍是 {tabletop}。若已在編輯模式做成這個大小，Scale 已是 1 就可直接檢查。"),
        )
    leg = dimensions((.35, .35, 2))
    position = dimensions((2.60, 1.20, 1.00))
    return replace(step,
        goal=f"Dimensions（尺寸）填 {leg}。新方塊的 Scale Z 保持 1。",
        instructions=(
            f"物件模式新增桌腳立方體。在 N → Item 輸入尺寸，含上方單位。Location（位置）填 {position}。",
            "位置是參考角落的絕對座標，不是 G 的移動距離。若桌面移動或旋轉過，對準自己的角落。",
            "教學圖與檢查數字用 Blender 內部長度；上方已依目前 Unit Scale 換算，不必改場景。",
        ),
        shortcuts=("N → Item → Dimensions / Location", "Scale Z 1（倍率，不換算）"),
    )
