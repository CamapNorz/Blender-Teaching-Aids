"""Lesson content kept separate from Blender UI and validation code."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LessonStep:
    title: str
    goal: str
    instructions: tuple[str, ...]
    shortcuts: tuple[str, ...]
    hints: tuple[str, ...]
    validator: str


TABLE_STEPS: tuple[LessonStep, ...] = (
    LessonStep(
        title="歡迎來到第一堂建模課",
        goal="先認識教學面板，再開始製作一張低多邊形桌子。",
        instructions=(
            "這堂課不會替你自動建模；你會親手完成每個步驟。",
            "按下「檢查並繼續」，確認教學場景已準備完成。",
        ),
        shortcuts=("MMB 旋轉視角", "Shift + MMB 平移", "滾輪縮放"),
        hints=("先試著旋轉視角，確認你能看見預設立方體。",),
        validator="workspace_ready",
    ),
    LessonStep(
        title="建立桌面",
        goal="把一個立方體變成寬 6、深 3.2、高 0.3 的桌面。",
        instructions=(
            "選取一個立方體；沒有立方體時，用 Shift + A 新增 Mesh > Cube。",
            "先用 S 縮放，再用 G Z 將桌面中心移到約 Z = 2.15。",
            "尺寸不用完全相同，接近目標即可。",
        ),
        shortcuts=("Shift + A 新增", "S 縮放", "G Z 垂直移動", "N 查看尺寸"),
        hints=(
            "可先輸入 S X 3、S Y 1.6、S Z 0.15。",
            "按 N 打開側邊欄，在 Item > Dimensions 與 Location 輸入精確數值。",
        ),
        validator="tabletop",
    ),
    LessonStep(
        title="套用桌面縮放",
        goal="讓桌面的目前尺寸成為新的基準，避免後續倒角變形。",
        instructions=(
            "選取剛完成的桌面。",
            "使用 Ctrl + A，選擇 Scale。",
            "套用後桌面看起來不會改變，但 Scale 會回到 1、1、1。",
        ),
        shortcuts=("Ctrl + A 套用變換",),
        hints=(
            "如果 Ctrl + A 沒反應，確認目前在 Object Mode。",
            "也可以使用 Object > Apply > Scale。",
        ),
        validator="tabletop_scale",
    ),
    LessonStep(
        title="建立第一條桌腳",
        goal="在桌面下方的一個角落建立桌腳。",
        instructions=(
            "新增一個立方體，縮放成約 0.35 × 0.35 × 2 的長方柱。",
            "將它移到桌面下方任一角落，底部接近地面。",
        ),
        shortcuts=("Shift + A 新增", "S 縮放", "G 移動"),
        hints=(
            "桌腳中心高度約為 Z = 1。",
            "桌腳的 X 約為正負 2.6，Y 約為正負 1.2。",
        ),
        validator="first_leg",
    ),
    LessonStep(
        title="複製成四條桌腳",
        goal="把第一條桌腳複製到桌面的另外三個角落。",
        instructions=(
            "使用 Shift + D 複製桌腳，再用 X 或 Y 限制移動軸向。",
            "最後應有四條桌腳，分布在桌面下方四個角落。",
        ),
        shortcuts=("Shift + D 複製", "X / Y 限制軸向", "Shift 精細移動"),
        hints=(
            "先沿 X 複製到另一側，再一次選兩條桌腳沿 Y 複製。",
            "只要四條桌腳的位置形成四個角，檢查不要求完全相同的操作順序。",
        ),
        validator="four_legs",
    ),
    LessonStep(
        title="為桌面加入倒角",
        goal="用非破壞方式讓桌面邊緣不再完全銳利。",
        instructions=(
            "選取桌面，在 Modifiers 中加入 Bevel Modifier。",
            "將 Amount 設為約 0.05，Segments 設為 2 或 3。",
        ),
        shortcuts=("F3 搜尋 Bevel", "Ctrl + 2 加入細分（本步不要使用）"),
        hints=(
            "Modifiers 是右側 Properties 中的扳手圖示。",
            "如果倒角寬度不平均，回到前一步確認 Scale 已套用。",
        ),
        validator="bevel",
    ),
    LessonStep(
        title="桌子完成",
        goal="確認桌面、桌腳、縮放與倒角都符合基本建模要求。",
        instructions=(
            "旋轉視角檢查桌腳是否穿出桌面或浮在空中。",
            "按下檢查，完成第一堂課。",
        ),
        shortcuts=("MMB 旋轉視角", "Numpad 1 / 3 / 7 正交視圖"),
        hints=("若檢查失敗，訊息會指出需要回頭修正的部分。",),
        validator="final_table",
    ),
)


LESSONS = {
    "table_basics": {
        "title": "第一課：做一張低多邊形桌子",
        "steps": TABLE_STEPS,
    }
}


def get_steps() -> tuple[LessonStep, ...]:
    return TABLE_STEPS
