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
        goal="桌面的 Dimensions（尺寸）約為 6 × 3.2 × 0.30。這些是長、深、厚，不是 Scale 倍率。",
        instructions=(
            "在新練習檔的物件模式選立方體。按 N → Item（項目）→ Dimensions（尺寸），填 X=6、Y=3.2、Z=0.30；再把 Location（位置）的 Z 設 2.15。",
            "本課用 Blender 內部長度。沒有顯示 m、cm 等單位時，直接填上述數字；Scale（倍率）不受 Unit Scale 影響。",
            "只在未改過的預設 2 × 2 × 2 立方體，可用 S X 3、S Y 1.6、S Z 0.15 得到相同尺寸。若立方體已改過，直接填 Dimensions，別照抄倍率。",
        ),
        shortcuts=("N → Item → Dimensions", "Location Z = 2.15", "S X 3（只適用預設立方體）"),
        hints=(
            "找 Dimensions（尺寸），不要把 6、3.2、0.30 填進 Scale（縮放倍率）。",
            "預設立方體的邊長是 2：2×3=6、2×1.6=3.2、2×0.15=0.30。已修改的物件直接填尺寸最穩。",
        ),
        validator="tabletop",
    ),
    LessonStep(
        title="套用桌面縮放",
        goal="套用 Scale（縮放倍率）：0.30 的桌面仍是 0.30 厚，倍率改回 1、1、1。",
        instructions=(
            "在 Object Mode（物件模式）只選剛做好的桌面。先在 N → Item 記下 Dimensions（尺寸）和 Scale（縮放倍率）。",
            "按 Ctrl + A → Scale（套用縮放），或選 Object（物件）→ Apply（套用）→ Scale（縮放）。不要手動把 Scale 欄改成 1。",
            "完成後表面和 Dimensions 仍約 6 × 3.2 × 0.30，只是 Scale 變 1、1、1。若早就在編輯模式做出正確尺寸、Scale 已經是 1，也可以直接檢查。",
        ),
        shortcuts=("物件模式 → Ctrl + A → Scale", "核對尺寸不變、倍率成 1"),
        hints=(
            "Ctrl + A 要在物件模式按。若用選單，只選 Scale，不用套用位置或旋轉。",
            "手填 Scale=1 會改外形；Apply Scale 把目前大小寫進網格，外形與尺寸不動。按錯可 Ctrl + Z。",
        ),
        validator="tabletop_scale",
    ),
    LessonStep(
        title="建立第一條桌腳",
        goal="桌腳高度 Dimensions Z＝2.00；新方塊 Scale Z 保持 1.00，不要再放大。",
        instructions=(
            "物件模式新增一顆 Cube，選這顆桌腳。在 N → Item → Dimensions（尺寸）填 X 0.35、Y 0.35、Z 2.00。寬和深都是 0.35（不是 0.035）；新立方體的 Scale Z 已是 1.00，不要填 2。",
            "再在 Location（位置）輸入 X +2.60、Y +1.20、Z 1.00，就會到參考桌面的其中一角。這是位置欄的絕對座標，不是 G 移動的距離。",
            "參考桌面中心在 (0, 0, 2.15)，厚 0.30，所以桌面底在 Z 2；高度 2、中心 Z 1 的腳會剛好從地面 Z 0 接到桌面底。若你移動或轉過桌面，請改為對準自己的角落。",
        ),
        shortcuts=("Dimensions Z 2.00", "Scale Z 1.00", "Location Z 1.00"),
        hints=(
            "先從頂視確認腳在桌面內的角落，再從側視確認腳頂貼桌面底、腳底貼地。單純把腳放在桌子下方不一定會通過。",
            "原始 2 × 2 × 2 立方體只需 S X 0.175、S Y 0.175，Z 不縮放（倍率 1）。如果用了 S Z 2，腳會變 4 高；到 N → Item 把 Dimensions Z、Location Z 改回步驟給的高度和位置。",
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
            "在物件模式選桌面，到 Properties（屬性）的扳手頁：Add Modifier（新增修改器）→ Generate（生成）→ Bevel（倒角）。",
            "將 Amount 設為約 0.05，Segments 設為 2 或 3。",
        ),
        shortcuts=("扳手 → 新增修改器 → Bevel", "Amount 約 0.05"),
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


def exercise(title, goal, validator, instructions, shortcuts, hints):
    return LessonStep(title, goal, tuple(instructions), tuple(shortcuts), tuple(hints), validator)


_READY = exercise(
    "指定一顆新的立方體", "這堂課只檢查你指定的網格。", "exercise_cube",
    ["建議開新檔，或新增一顆未編輯的立方體。", "在物件模式選取立方體，再按「檢查並繼續」。"],
    ["Shift + A > Mesh > Cube"], ["若找不到目標，確認目前選取的是立方體，而不是攝影機。"],
)

EDIT_STEPS = (
    _READY,
    exercise("點：選一個頂點", "頂點是網格的位置，連起來才會形成邊。", "select_vertex",
             ["Tab 進 Edit Mode（編輯模式）。按鍵盤上排 1，或點 3D 視窗頂列左側的點選取圖示。Alt + A 清選，再左鍵點一個角。",
              "看不到點？先找 3D 視窗頂列右側的兩個重疊圓，打開 Show Overlays（繁中：顯示疊層）。也可在本步 N 側欄按「開啟 Blender 疊層」。"],
             ["Tab → 上排 1", "Show Overlays（重疊雙圓）"], ["只留一個頂點亮起。小鍵盤 1 是切到正視，不是頂點選取。"]),
    exercise("邊：選取一條邊", "邊連接兩個頂點，是做環切的起點。", "select_edge",
             ["留在 Edit Mode（編輯模式）。上排 2 或頂列左側的邊圖示切到邊選取，Alt + A 清選。",
              "用中鍵稍微轉視角，再左鍵點一條垂直邊。要看到選取的邊，頂列右側兩個重疊圓的 Show Overlays 要開著。"],
             ["上排 2（不是小鍵盤）", "Alt + A"], ["不要找 Face Orientation 或 Wireframe。這題是選一條邊，不需改著色模式。"]),
    exercise("面：選取單一面", "一個四邊面由四條邊包圍。", "select_face",
             ["留在 Edit Mode，按上排 3 或頂列左側的面圖示，Alt + A 清選後點一面。",
              "看不到橘色面或中心點？先開右上兩個重疊圓，再開旁邊的網格圖示 Mesh Edit Mode Overlays（網格編輯模式疊加），勾 Faces（面）與 Center（中心）。也可用 N 側欄的「顯示網格面與中心點」。"],
             ["上排 3（不是小鍵盤）", "Mesh Edit Mode Overlays → Faces / Center"],
             ["只選一面。若開了 X-Ray（透視選取）或線框，中心選項會變灰；回 Solid（實體）並把 X-Ray 關掉。"]),
    exercise("環切：加一圈置中邊線", "用環切分割連續四邊面，不移動立方體的外形。", "center_loop",
             ["在編輯模式，把滑鼠放在垂直邊附近，再按 Ctrl + R。", "看到水平預覽線後左鍵一次，再按右鍵讓新環線置中。", "想看清垂直邊，可用 3D 視窗左上「檢視 → 視點 → 前」（View → Viewpoint → Front）。正視不是通過條件。"], ["Ctrl + R", "左鍵確認", "右鍵置中"], ["若線是直的，游標靠錯邊了。移到垂直邊旁再試。", "完成時四個側面都一分為二，頂面與底面不變。從正面或背面操作都可以；以立方體自己的 Z 軸為準。"]),
)

CRATE_STEPS = (
    _READY,
    exercise("只選箱子的頂面", "先限定要加工的區域，避免縮進所有面。", "select_top",
             ["Tab 進編輯模式，按上排 3 切面選取、Alt + A 取消全選。", "Numpad 7 切到正上方，再點方塊頂面。"], ["Tab", "上排 3", "Numpad 7"], ["沒有數字小鍵盤：3D 視窗 View > Viewpoint > Top。"]),
    exercise("內插：留出箱口邊框", "內插在現有面裡新增一圈邊，不改箱子外寬。", "crate_inset",
             ["在選好的頂面按 I，輸入 0.25，再 Enter。", "保留中間小方形的面選取，準備向下擠出。"], ["I → 0.25 → Enter"], ["從上面看，外框仍在原位，內面邊緣距外框約 0.25。", "若只縮小整顆方塊，請復原；這一步要用 I，不是 S。"]),
    exercise("擠出：挖出有底凹槽", "擠出會建立連接內壁；直接移動面做不出垂直內壁。", "crate_recess",
             ["只選內面，按 E，輸入 -0.6，再 Enter。", "用中鍵轉視角，檢查內壁與箱底。"], ["E → -0.6 → Enter", "中鍵轉視角"], ["中間的面需比箱口低，其他外框保持原高度。", "若只用 G 把中間面下移，斜坡不算完成；復原，用 E 重新做。"]),
    exercise("驗收：檢查內壁和封閉網格", "確認箱子不是只有外觀相似，而是有連續側壁與箱底。", "crate_final",
             ["用中鍵轉視角，確認內壁和底面都在。", "按完成最後檢查；教練會檢查封閉邊、退化面與面繞向。"], ["中鍵轉視角"], ["若看到破面，先 Ctrl + Z 還原誤刪，不要直接把箱口填滿。", "面方向異常時，編輯模式全選後使用 Shift + N 重算外側。"]),
)

LESSONS.update({
    "mesh_basics": {"title": "第二課：點、邊、面與環切", "short": "網格入門", "steps": EDIT_STEPS},
    "crate": {"title": "第三課：內插與擠出，做一個收納箱", "short": "凹槽收納箱", "steps": CRATE_STEPS},
})
LESSONS["table_basics"]["short"] = "低多邊形桌子"


def get_steps(lesson_id: str = "table_basics") -> tuple[LessonStep, ...]:
    return LESSONS[lesson_id]["steps"]


REPAIR_STEPS = (
    _READY,
    exercise("認出重疊的面", "重疊的面看起來像一片，實際上是兩片。", "repair_duplicate",
             ["Tab 進編輯模式，上排 3 切面選取。按 Alt + A 後只選一面。",
              "按 Shift + D，再按 Esc；取消的是位移，複製面仍留在原位。"],
             ["上排 3", "Shift + D", "Esc"], ["不要在物件模式複製整顆方塊。"]),
    exercise("依距離合併重疊頂點", "合併重疊頂點，讓重複面消失。", "repair_weld",
             ["按 A 全選，F3 搜尋 Merge by Distance（依距離合併）。",
              "保留預設的小距離，讓方塊回到 8 點、12 邊、6 面。"],
             ["A", "F3 → Merge by Distance"], ["若整顆方塊合成一點，復原並改選 Merge by Distance。"]),
    exercise("辨認一個反向面", "法線代表面朝向，反轉一面會破壞外殼的一致性。", "repair_flipped",
             ["按 Alt + A 清選，只選一面，再按 Alt + N 選 Flip（翻轉）。",
              "3D 視窗頂列右側，先開兩個重疊圓；點旁邊的小箭頭 → 「視圖疊層（Viewport Overlays）」→「幾何」→「面向（Face Orientation）」。不要選旁邊的網格圖示。"],
             ["Alt + N → Flip"], ["只翻一面，不要全選翻轉。"]),
    exercise("重算法線並驗收", "讓封閉外殼的六個面都朝外。", "repair_final",
             ["在編輯模式按 A 全選，再按 Shift + N 重算外側。",
              "若已勾「面向（Face Orientation）」，觀察原本朝外卻標紅的面。修好後，可到「視圖疊層 → 幾何」取消勾選。再按「完成最後檢查」。"],
             ["A", "Shift + N"], ["用 Alt + N 選單也可找到 Recalculate Outside；不要選 Inside。"]),
)

MIRROR_STEPS = (
    _READY,
    exercise("做出止於原點的右半邊", "只修改網格，不移動用來鏡射的物件原點。", "mirror_half",
             ["Tab 進編輯模式，保持 Global 與 Median Point，按 A 全選。",
              "依序 S X 0.5 Enter，再 G X 0.5 Enter；把網格的 X 範圍改為 0 到 1。"],
             ["A", "S X 0.5", "G X 0.5"], ["必須在編輯模式操作，物件原點留在原位。"]),
    exercise("移除中間隔板", "打開 X = 0 那面，避免鏡像後把一片面夾在中間。", "mirror_open",
             ["上排 3 切面選取，Alt + A 清選。Ctrl + Numpad 3 從左側看，選正對你的面。",
              "按 X，選 Only Faces（僅面），保留四條邊界。"],
             ["Ctrl + Numpad 3", "X → Only Faces"], ["沒有數字小鍵盤：View → Viewpoint → Left。", "只刪 X = 0，不要刪 X = 1 的外側面。"]),
    exercise("加上 X 鏡射並合併中線", "保留一半作為編輯來源，讓修改器生成另一半。", "mirror_live",
             ["Tab 回 Object Mode（Blender 繁中：物體模式），選剛修好的半邊網格。到右側 Properties（屬性）：扳手 Modifiers（修改器）→ Add Modifier（新增修改器）→ Generate（生成）→ Mirror（鏡像）。",
              "如果右側扳手頁不在眼前，可以按教練的「切到右側修改器頁」。這只切分頁；仍需自己選 Mirror。",
              "只勾 X 軸，勾選 Merge（合併），不要按 Apply（套用）。"],
             ["Tab 回物件模式", "扳手 → 新增修改器 → 生成 → 鏡像"],
             ["也可把滑鼠放進 3D 視窗再按 F3，英文搜 Mirror、繁中搜「鏡像」；辨認「物體 → 修改器 → 新增修改器 → 生成 → 鏡像」，不要選 X 全域等變換項目。找不到就用扳手選單內的搜尋。",
              "兩側看似正常卻未通過：先確認只有 X 軸及 Merge 開啟，沒有套用修改器。"]),
)

LESSONS.update({
    "mesh_repair": {"title": "第四課：清理網格與修復法線", "short": "網格清理與法線", "steps": REPAIR_STEPS},
    "mirror": {"title": "第五課：半邊模型與非破壞鏡射", "short": "鏡射修改器", "steps": MIRROR_STEPS},
})


BEVEL_STEPS = (
    _READY,
    exercise("在物件模式做長方體", "先刻意製造非等比縮放，觀察外形與 Scale 的差別。", "block_scale",
             ["留在物件模式。選課程立方體，依序按 S X 2 Enter。",
              "尺寸應是 X 4、Y 2、Z 2，但 Item → Scale 是 2、1、1。"],
             ["S X 2", "N → Item"], ["如果 Scale 還是 1，可能在編輯模式改了網格。復原後切回物件模式。"]),
    exercise("套用縮放但不改外形", "把比例寫進網格，倒角寬度就不會被 X 軸拉長。", "block_apply",
             ["在物件模式按 Ctrl + A，選 Scale（縮放）。",
              "核對 Scale 變成 1、1、1，Dimensions 仍是 4、2、2。"],
             ["Ctrl + A → Scale"], ["不要手動把 Scale 的 X 改回 1，那會把長方體縮回去。"]),
    exercise("用修改器倒角", "檢查計算後的邊真的變圓，原始方塊仍只有六面。", "block_bevel",
             ["物件模式選積木，扳手 → Add Modifier → Generate → Bevel（倒角）。Affect 用 Edges，Width Type 用 Offset。",
              "Amount 設 0.12，Segments 設 3。保留修改器，不要按 Apply。"],
             ["扳手 → 生成 → Bevel"], ["到扳手頁找 Bevel，不是編輯模式的 Ctrl + B。", "若使用 Angle 限制，保持預設 30°；Limit Method 設 None 也可。"]),
)

SUBDIV_STEPS = (
    _READY,
    exercise("先看沒有支撐邊的圓化", "同一顆立方體，Catmull-Clark 會平滑稜角，簡單細分不會。", "subdiv_round",
             ["在物件模式選立方體，扳手 → Add Modifier → Generate → Subdivision Surface（細分表面），選 Catmull-Clark。",
              "Viewport Levels 設 2。旋轉視角看立方體稜角收縮，不要套用修改器。"],
             ["Ctrl + 2", "Catmull-Clark"], ["也可用扳手頁 Add Modifier 新增，別選 Simple 或只調 Render Levels。"]),
    exercise("在控制網格加入窄支撐邊", "保持同一個細分層級，讓密集的邊限制平滑。", "subdiv_support",
             ["Tab 進基礎網格，按上排 2 切邊選取並按 A 全選。",
              "Ctrl + B 倒角寬度 0.10，Segments 只用 1；完成後 Tab 回物件模式。",
              "保留 Catmull-Clark 的 Viewport Levels = 2，再比較形狀。"],
             ["Tab", "上排 2 → A", "Ctrl + B"], ["需要修正數值時，確認倒角後按 F9，Width 0.10、Segments 1。",
                                                         "此題以窄倒角產生支撐邊；它不是手動環切，也不代表所有面都必須是四邊面。"]),
)

LESSONS.update({
    "bevel_block": {"title":"第六課：長方塊的縮放與非破壞倒角","short":"硬表面倒角","steps":BEVEL_STEPS},
    "subdivision": {"title":"第七課：細分曲面與支撐邊","short":"細分與支撐邊","steps":SUBDIV_STEPS},
})


PANEL_STEPS=(
    _READY,
    exercise("做出走線面板", "先做一塊 4 × 2 × 0.30 的薄板。網格中心是孔的定位基準。", "panel_block",
             ["Tab 進立方體的編輯模式，A 全選。依序 S X 2 Enter、S Z 0.15 Enter。",
              "Tab 回物件模式；Item → Scale 應仍是 1、1、1。"], ["Tab → A", "S X 2", "S Z 0.15"],
             ["不要把板移開，保留它和 3D 游標在世界原點。"]),
    exercise("製作穿過板的圓柱刀具", "圓柱要置中，且兩端都超過板的上下表面。", "panel_cutter",
             ["物件模式確認 3D 游標在原點。Shift + A → Mesh → Cylinder，保留預設 32 邊。",
              "用 S X 0.4 Enter、S Y 0.4 Enter；Z 深度保留 2。選取圓柱再按檢查。"],
             ["Shift + A → Cylinder", "S X 0.4", "S Y 0.4"],
             ["游標不在原點可先用 Shift + S → Cursor to World Origin。", "差集須有交集，保持圓柱穿過板的兩面。"]),
    exercise("以差集開出通孔", "保留原始板、圓柱與可回頭修改的 Boolean。", "panel_difference",
             ["重新選取面板，加 Boolean。選 Difference（差集）、Exact，把 Object 指向剛做的圓柱。",
              "在 Outliner 只把圓柱的眼睛關掉，不要刪除；從正面和反面查看圓孔，再確認。"],
             ["扳手 → 生成 → Boolean（布林）", "Difference → Exact"],
             ["如果看到整顆圓柱，可用 Outliner 眼睛把圓柱隱藏。", "如果前面像凹槽但背面沒穿出，圓柱可能太短或移偏了。"]),
)

HANDOFF_STEPS=(
    exercise("指定可編輯的走線面板", "先確認原件有可調整的差集與真通孔。", "handoff_reference",
             ["開啟完成上一課的同一份場景。選做好的面板，不要選圓柱。",
              "按檢查；這個物件會保留作為可編輯原件。"], ["物件模式", "檢查並繼續"],
             ["這堂需要上一課的真通孔和還沒套用的 Boolean。"]),
    exercise("在原位製作獨立副本", "兩份物件應分開編輯，不要共用同一份網格資料。", "handoff_duplicate",
             ["選原件，按 Shift + D，再按 Esc 停在原位。保持選取副本。",
              "可按 F2 改名為 CablePanel_Final，方便在 Outliner 分辨。先別移動。"],
             ["Shift + D → Esc", "F2"], ["不要用 Alt + D；它會共用原件的網格資料。"]),
    exercise("只套用副本並做交件自查", "留下可編輯原件，旁邊放一份可獨立使用、真正穿孔的乾淨網格。", "handoff_bake",
             ["保持選取副本，在其 Boolean 下拉選單選 Apply；切勿在原件套用。",
              "副本按 G X 5 Enter 移開，再按完成最後檢查。",
              "自行從前後看邊緣、確認實際尺寸與線材間隙，另存一份 .blend。教練不驗證列印強度或實際配合。"],
             ["Apply Boolean（只在副本）", "G X 5"],
             ["先套用再移開：若先移走，固定不動的圓柱會失去交集。", "原件如已誤套用，用復原找回，再選工作副本。"]),
)

LESSONS.update({
    "cable_panel":{"title":"第八課：差集開孔，做走線面板","short":"差集通孔面板","steps":PANEL_STEPS},
    "bake_panel":{"title":"第九課：保留原件，交付獨立網格","short":"乾淨網格交件","steps":HANDOFF_STEPS},
})


UNWRAP_STEPS=(
    _READY,
    exercise("做出準備貼標的紙盒", "用不同面積的紙盒，觀察 UV 面積與 3D 面積的關聯。","uv_shape",
             ["Tab 進編輯模式，按 A 全選。依序 S X 1.5 Enter、S Z 0.5 Enter。",
              "外形應是 3 × 2 × 1；物件 Scale 保留 1。"],["Tab → A","S X 1.5","S Z 0.5"],
             ["在編輯模式改網格，不要在物件模式把比例拉長。"]),
    exercise("把盒子的稜設成接縫", "把每個硬邊視為紙盒切開的邊，練習把六塊版面分開。","uv_seams",
             ["編輯模式按上排 2 切到邊選取，A 全選。",
              "Ctrl + E → Mark Seam（標記接縫）。六面全部分開是此入門練習的取捨，不適用於所有模型。"],
             ["上排 2 → A","Ctrl + E → Mark Seam"],["接縫只畫切線，不會自己更新舊的 UV，下一步才要攤開。"]),
    exercise("依接縫展開六個面板", "讓六組 UV 各自獨立，且相同面積的 3D 表面有類似的 UV 比例。","uv_unwrap",
             ["在 3D 視窗編輯模式按 A，按 U 選 Unwrap Angle Based（基於角度）。",
              "可開 UV Editing 工作區，在畫面右邊的 3D 視窗 N 側欄回到教練。"],
             ["A","U → Unwrap Angle Based"],["只有 Mark Seam 還不夠；預設方塊的舊 UV 可能仍黏在一起。", "若比例不均，UV 編輯器 A 全選後可使用 UV → Average Islands Scale。"]),
)

CHECKER_STEPS=(
    exercise("載入上課完成的展開", "沿用同一份盒子，保留六個獨立面板。","uv_pack_reference",
             ["開啟上一課的檔案。選取紙盒，或留在該盒的編輯模式。",
              "按檢查，將它指定為這堂要排列的網格。"],["檢查並繼續"],
             ["這堂需要尚未合併、且比例一致的六個面板。"]),
    exercise("排列到同一張不重疊的貼圖","確認 UV 在 0–1 方框內、沒有相疊並有效利用空間。","uv_pack",
             ["在 UV Editing 的 3D 視窗編輯模式按 A，再把滑鼠移到 UV 編輯器也按 A。",
              "選 UV → Pack Islands（排列島嶼）。保留 Scale，Margin Method 選 Fraction、Margin 設 0.01 當作起點。",
              "可先故意在 UV 編輯器把所有島 S 2 再按檢查，觀察超出後，以 Pack Islands 修復。"],
             ["A → UV → Pack Islands","F9 調整"],["重疊或太小時重新 Pack，別把島疊成一堆。", "留白與印刷裁切要依實際貼圖尺寸目視確認；教練不評估輸出畫素的安全邊距。"]),
    exercise("接上 UV 測試格並檢查","用棋盤格判讀伸縮和方向；教練確認貼圖確實使用 UV。","uv_checker",
             ["Tab 回物件模式。在 Shading 幫盒子建立材質；新增 Image Texture 並按 New。",
              "Generated Type 選 UV Grid、尺寸 512 × 512。Color 接 Principled BSDF 的 Base Color，Vector 保持未連接（使用作用中的 UV）。",
              "切到 Material Preview 從各方向看方格：同一面方格應近正方形且比例相近，貼標方向和接縫另作目視檢查。"],
             ["F3 → Image Texture","New → UV Grid"],["如果所有面都沒看到棋盤，確認材質已指派、Color 已連接，而且不是 Solid 模式。", "不要把 Texture Coordinate 的 Generated 接進 Vector，否則棋盤不會驗證你的 UV。"]),
)

LESSONS.update({
    "unwrap_carton":{"title":"第十課：紙盒接縫與 UV 展開","short":"紙盒 UV 展開","steps":UNWRAP_STEPS},
    "pack_checker":{"title":"第十一課：排版與 UV 棋盤驗收","short":"UV 排版與棋盤格","steps":CHECKER_STEPS},
})


CURVE_STEPS=(
    exercise("建立 Bézier 曲線", "線材路線和截面分開，後面可以各自改形。","curve_reference",
             ["請另開一般場景。Shift + A → Curve → Bézier；保留曲線物件的原點、旋轉與縮放。",
              "選取這條曲線，按檢查。"],["Shift + A → Curve → Bézier"],["要新增 Curve，不是 Mesh。"]),
    exercise("用三個控制點做一個平緩彎道", "自動握柄提供連續轉折，控制點只決定路線。","curve_route",
             ["Tab 進編輯模式，A 全選，右鍵選 Subdivide 一次，留下三個控制點。",
              "由左到右選單一控制點，在 N → Item 設 XYZ：(-3, 0, 0)、(0, 1.5, 0)、(3, 0, 0)。",
              "A 全選，按 V 選 Automatic（自動），Tab 回物件模式。"],
             ["Tab → A → Subdivide","N → Item","V → Automatic"],["Numpad 7 可從上方看。點中間的控制點，別點到握柄。", "如路線折返，按 N 逐點確認 X 由 -3 增加到 3。"]),
    exercise("用另一個圓當截面", "用 Bevel Object 讓幾何跟著路徑，粗細由另一物件控制。","curve_section",
             ["物件模式新增 Curve → Circle（Bezier Circle）。進圓的編輯模式，用 A → S → 0.12 → Enter 縮小，外層物件 Scale 留 1。",
              "選回原路線。在曲線資料 Geometry → Bevel 選 Object，指定這個小圓。",
              "打開 Fill Caps（填充端點）。請自己轉視角確認彎道圓滑及端部沒有視覺破口。"],
             ["Curve → Circle","S 0.12（編輯模式）","Bevel → Object"],["若看不到線材粗細，別把 Circle 變成 Mesh；回路線的資料面板確認 Bevel Object。", "為了降低干擾，可在 Outliner 隱藏截面小圓，但不要刪除。"]),
)

CURVE_ARRAY_STEPS=(
    exercise("指定上一課的線材", "把同一個已完成的 Bézier 曲線當作陣列導引。","repeat_reference",
             ["沿用上一課場景。選有圓截面的線材，不要選作截面的小圓。"],
             ["選線材 → 檢查"],["先完成上一課的路線和獨立截面。"]),
    exercise("建立一個可重複的線扣標記", "標記的長度沿 X。它與線材的物件原點應重合。","repeat_block",
             ["將 3D 游標設為世界原點（Shift + S → Cursor to World Origin），新增 Mesh → Cube。",
              "在編輯模式全選，依序 S X 0.07、S Y 0.19、S Z 0.19，各自 Enter，再 Tab 回物件模式。"],
             ["S X 0.07","S Y 0.19","S Z 0.19"],["尺寸應約 0.14 × 0.38 × 0.38。不要在物件模式搬動標記或線材。"]),
    exercise("先排五個直線標記", "陣列先產生沿 X 的獨立齊距標記。","repeat_array",
             ["物件模式選標記，扳手 → Add Modifier → Generate → Array (Legacy)（陣列 (舊版)）。本課不用同名的幾何節點 Array。Count 5、關閉 Relative Offset、開啟 Constant Offset。",
              "Constant Offset 設 X 1.45、Y 0、Z 0，Merge 保留關閉。"],
             ["扳手 → 生成 → Array (Legacy)","Count 5"],["查看仍然只有一個基礎網格，另外四個是陣列產生。"]),
    exercise("用 Curve 讓標記沿線轉彎", "先排，再彎；檢查計算後五個標記是否真的沿著指定路線。","repeat_deform",
             ["在舊版 Array 下方加入 Curve（扳手 → Add Modifier → Deform → Curve）。Curve Object 選原線材，Deform Axis 選 +X。",
              "保留兩個修改器，不要套用。由側面觀察標記是否反向、偏移或互相穿過。"],
             ["Array → Curve","+X"],["若標記飛出去，先查物件原點是否重合，再確認 Curve 引用的是線材而非截面圓。", "標記是概念示範；鬆緊、安裝方式需要用實際零件另外檢查。"]),
)

LESSONS.update({
    "curve_cable":{"title":"第十二課：Bézier 線材與獨立截面","short":"Bézier 線材","steps":CURVE_STEPS},
    "curve_repeat":{"title":"第十三課：陣列沿曲線排列","short":"沿線排列標記","steps":CURVE_ARRAY_STEPS},
})


ORGANIC_STEPS=(
    exercise("建立低面數有機控制籠","用較少的點做輪廓，讓每次形變都容易看清。","organic_reference",
             ["新開一般場景，新增 Mesh → UV Sphere；立刻用 F9 把 Segments 設 16、Ring Count 設 8、Radius 設 1。",
              "保留物件在世界原點、Scale 為 1，接著按檢查。"],
             ["Shift + A → UV Sphere","F9：16 × 8"],["若已錯過 F9，刪掉這顆練習球，再新增一顆。"]),
    exercise("在編輯模式拉出長形輪廓","改網格而不是物件縮放，讓控制籠的尺寸可直接使用。","organic_stretch",
             ["Tab 進編輯模式，A 全選，依序 S Z 1.35 Enter，Tab 回物件模式。",
              "保留約 2 × 2 × 2.70 的尺寸。"],["Tab → A","S Z 1.35"],["不要把物件 Scale 的 Z 拉高。按 N 應仍看到 Scale 1、1、1。"]),
    exercise("收窄上半部，做卵石輪廓","上窄下寬，比等寬橢圓多一個有機輪廓轉折。","organic_taper",
             ["Tab 進編輯模式，上排 1 切點選取。Numpad 1 正面，Alt + Z 開 X-Ray，Alt + A 清選。",
              "B 框選赤道上方所有頂點，不要框到赤道那一排。以 Median Point 為樞紐。",
              "按 S、Shift + Z、0.65、Enter，只有 XY 收窄。保留球高，Tab 回物件模式。"],
             ["上排 1","Alt + Z","S → Shift + Z → 0.65"],
             ["上半若只變扁了，復原：這題不縮 Z。", "側面也應同步縮窄；X-Ray 能選到背面。"]),
    exercise("平滑輪廓但保留控制籠","觀察細分前後，而不是把高面數直接套用。","organic_smooth",
             ["加 Subdivision Surface：Catmull-Clark、Viewport Levels 2，不套用。",
              "從正面與側面目視檢查上窄下寬，轉折不要突然凹凸。"],
             ["Ctrl + 2","Catmull-Clark"],["若修改後丟失上窄下寬，檢查有沒有誤選赤道或下方的點。"]),
)

RETOPO_STEPS=(
    exercise("指定有機投影參考","保留上一課完成的卵石，重拓樸另用一個物件。","retopo_reference",
             ["沿用上一課場景，在物件模式選擇完成細分的卵石。"],["選卵石 → 檢查"],
             ["不要套用或刪除原來的 Subdivision Surface。"]),
    exercise("做一片 4×4 四邊面網格","先布出簡單的均勻網格，接著貼到有機表面。","retopo_grid",
             ["Shift + S → Cursor to World Origin，新增 Plane；在編輯模式 A 全選。",
              "右鍵 Subdivide，立刻 F9 設 Number of Cuts = 3，得到 4×4 格。",
              "仍在編輯模式，全選後依序 R X 90 Enter、S 0.48 Enter、G Y -1.40 Enter，再 Tab 回物件模式。"],
             ["Subdivide（3 cuts）","R X 90","S 0.48 → G Y -1.40"],
             ["正面 Numpad 1 應看見一片方格。投影從 Y = -1.40 向 +Y，原點不必移動。"]),
    exercise("用 Shrinkwrap 貼覆有機表面","保留可編輯四邊面網格，驗證面片真的落在表面。","retopo_project",
             ["物件模式選方格，扳手 → Add Modifier → Deform → Shrinkwrap（緊縮包覆）。Target 指定卵石，Wrap Method 選 Project。",
              "Axis 只勾 Y，Direction 只勾 Positive；Limit 2、Offset 0.025、Cull Faces 保留 Off。",
              "保留修改器不套用。自行目視檢查邊界與流向；此題只是局部貼覆，不等於完整角色重拓樸。"],
             ["Shrinkwrap → Project","+Y","Limit 2 / Offset 0.025"],
             ["如果網格沒貼上，先查 Y 方向及 Target，不要改成讓它看似貼合的其他模式。", "可在物件 Viewport Display 勾 Wire 或開啟 Wireframe 檢查；請從側面看是否穿入。"]),
)

LESSONS.update({
    "organic_seed":{"title":"第十四課：控制籠與有機卵石輪廓","short":"有機卵石輪廓","steps":ORGANIC_STEPS},
    "retopo_patch":{"title":"第十五課：四邊面局部重拓樸","short":"四邊面貼覆","steps":RETOPO_STEPS},
})


NODES_ROW = (
    exercise("指定幾何節點的載體", "在一個可還原的物件上建立程序化造型。", "nodes_reference",
             ["在物件模式新增 Mesh → Cube，保留未編輯的立方體，將它留在選取狀態。"],
             ["Shift + A → Mesh → Cube"], ["這顆立方體只是容器，後面顯示的是節點輸出。"]),
    exercise("在四個點上放方塊", "一份方塊幾何由四個實例共用，而非複製四份網格。", "nodes_four",
             ["開啟 Geometry Nodes 工作區，點 New。用 Shift + A 搜尋 Mesh Line、Cube、Instance on Points。",
              "Mesh Line 用 Offset 模式：Count 4、Start Location (0, 0, 0)、Offset (0.8, 0, 0)。Cube 的 Size 設 (0.3, 0.3, 0.3)。",
              "Mesh Line → Points，Cube → Instance，Instances → Group Output 的 Geometry（取代舊連線）。不要加 Realize Instances。"],
             ["Geometry Nodes → New", "Mesh Line → Points", "Cube → Instance"],
             ["回 3D Viewport，按 N → 建模教練 → 檢查。方塊疊在一起時先確認 Mesh Line 的 X Offset。"]),
    exercise("把數量變成修改器參數", "不進節點就能把四個方塊變成七個。", "nodes_seven",
             ["從 Group Input 底部的空白輸出圓點拖到 Mesh Line 的 Count，建立名為 Count 的整數輸入。",
              "到右側扳手（Modifiers），把 Count 改成 7，看到七個方塊後檢查。"],
             ["Group Input → Count", "Modifiers → Count = 7"],
             ["若修改器沒有 Count，確認拉的是 Group Input 的空白插口，不是 Geometry。"]),
)

NODES_REALIZE = (
    exercise("指定仍可改數量的陣列", "留一份不破壞、可重用的參數來源。", "realize_reference",
             ["沿用上一課，在 3D 視窗物件模式選取七個方塊的節點物件。"],
             ["選取原陣列 → 檢查"], ["Count 應仍為 7；別套用修改器。"]),
    exercise("把一排方塊改成五個長形格塊", "在修改器調整數量、位移向量及方塊尺寸，不需重新拉線。", "nodes_adjust",
             ["再從 Group Input 的空白輸出分別拉到 Mesh Line 的 Offset、Cube 的 Size，保留名稱 Offset、Size。",
              "只到扳手的修改器調整 Count 5、Offset (0.65, 0, 0)、Size (0.45, 0.35, 0.25)。"],
             ["Count 5", "Offset (0.65, 0, 0)", "Size (0.45, 0.35, 0.25)"],
             ["Offset 是相鄰中心的位移，不是每格的寬；0.65 - 0.45 = 0.20 是 X 向的空隙。"]),
    exercise("只在獨立副本實體化", "可編輯網格與可調參數來源分開，並比較實例和實體網格的差異。", "nodes_realized",
             ["物件模式選原件，Shift + D 複製，按 Esc 取消移動（勿用 Alt + D）。保持選副本。",
              "在 Geometry Nodes 編輯器上方，點節點群組名稱旁的使用者數字（通常是 2），讓副本用獨立節點群組。確認兩者不是同一個群組後再改線。",
              "在副本插入 Realize Instances：Instance on Points → Realize Instances → Group Output。保留修改器，檢查後如要手動改點，再另存副本並套用該副本的修改器。"],
             ["Shift + D → Esc", "Make Single User", "Realize Instances"],
             ["副本保留原地便於比對；可先在 Outliner 暫時隱藏其中一個避免重疊顯示。", "本題只驗證網格就緒，沒有輸出檔案，也不等於已驗收特定格式。"]),
)

LESSONS.update({
    "nodes_row":{"title":"第十六課：幾何節點可調式方塊陣列","short":"可調式方塊陣列","steps":NODES_ROW},
    "nodes_realize":{"title":"第十七課：調整陣列並實體化獨立副本","short":"參數調整與實體化","steps":NODES_REALIZE},
})


ORGANIZER_FORM = (
    exercise("先定用途，再指定本體", "用一張比例草圖，把物件和工具分開想。", "organizer_reference",
             ["自選兩種桌面小物，例如迴紋針和橡皮擦。量一下或寫下大概尺寸，畫頂視與側視小草圖。規劃兩格的開口、深度、隔牆與平底。",
              "在新的練習檔案新增本體，或選取已開始建的 Mesh 本體。兩格朝本體局部 +Z 開口；收納盤平放。草圖自行保留，不上傳。"],
             ["用途 → 草圖 → 本體 → 檢查"],
             ["可以選盒形、圓角，也可兩格不同大小。想好手指從哪邊進，別只看渲染角度。"]),
    exercise("做出能用的雙格收納盤", "先自己試：做出兩個從上方可取物的有底凹槽，隔牆要連續。", "organizer_shape",
             ["先依草圖選一種方法，自己做一版。兩格尺寸可以不同；原件可保留即時修改器。",
              "主要本體做成一個封閉網格，不能只把牆片與平面鬆散組合。兩格要有足夠寬度與深度，以便取物。做完選本體檢查。",
              "自行比對草圖與實物尺寸，旋轉模型看底、內角及隔牆。若需要，回到較早版本找出造成破洞的那一道步驟。"],
             ["視圖：上方／側面／底部"],
             ["先自己試過再看：可從頂面用 Inset / Extrude 做兩格，或用 Boolean Difference 挖出兩格。兩種方法都要保留連續底部與隔牆。",
              "若格子太窄、太淺或隔牆薄到取樣分不開，先看截面，再試加寬、加深或加厚。"]),
)

ORGANIZER_DELIVERY = (
    exercise("指定保留的製作原件", "交付時仍能回去修改需求，不把唯一原件套用。", "delivery_reference",
             ["沿用上課場景。選完成的收納盤本體並檢查；先另存工作檔。"],
             ["原件 → 檢查"], ["用了切割物的話，保留它們及修改器；不要刪除還被原件引用的物件。"]),
    exercise("做獨立的交付網格", "成品保留相同輪廓，原件與交付網格不共用資料。", "delivery_mesh",
             ["物件模式 Shift + D → Esc，保留同一位置；不要 Alt + D。只在副本套用造型修改器，或用 Object → Convert → Mesh 轉成網格。原件不變更。",
              "完成後選取交付副本。可在 Outliner 分清原件和交付件；檢查時兩個都要留在目前場景。"],
             ["Shift + D → Esc", "只在副本套用或轉網格"],
             ["如果檢查顯示輪廓不同，先看副本是否移動、是否漏了套用某個修改器。名稱可自行命名。"]),
    exercise("整理 UV，再自行驗證交件", "教練檢查 0–1 UV。請另外驗證存檔、棋盤拉伸及成品比例。", "delivery_uv",
             ["只選交付副本，編輯模式全選後自行標接縫並 Unwrap，或試 Smart UV Project。回 UV Editor 全選 Pack Islands，保留小間距。",
              "用棋盤檢查兩個格底及側壁是否拉伸；自行確認底部法線、比例和命名。另存交件版，至少準備一張看清兩格與隔牆的斜上方截圖。",
              "作品頁放草圖、交件畫面及一個你解決過的問題。依用途決定是否另匯出並重新匯入驗證；教練不會寫檔或自動判定美感。"],
             ["UV → Unwrap → Pack Islands", "棋盤 / 比例 / 命名 / 截圖"],
             ["如果只看起來有 UV，但檢查是塌縮，可能沒選到全部面；若重疊，先拆開共用 UV 再 Pack。白邊是否足夠由貼圖尺寸與用途決定。"]),
)

LESSONS.update({
    "organizer_form":{"title":"第十八課：規劃並建出桌上雙格收納盤","short":"桌上收納盤：規劃與建模","steps":ORGANIZER_FORM},
    "organizer_delivery":{"title":"第十九課：收納盤網格、UV 與作品交付","short":"桌上收納盤：UV 與交付","steps":ORGANIZER_DELIVERY},
})


SCULPT_BASE = (
    exercise("準備低面數原件", "先保留可以回到的原始輪廓，再用另一個物件練雕刻。", "sculpt_source",
             ["另存練習檔。新增 Mesh → UV Sphere，F9 設 Radius 1、Segments 32、Ring Count 16。",
              "Tab 進編輯模式，全選執行 S Z 0.58，回物件模式。可命名「原件」，暫時保留選取並檢查。"],
             ["UV Sphere 32 × 16", "Tab → A → S Z 0.58"],
             ["請在編輯模式縮放，物件 Scale 仍為 1。之後只動副本。"]),
    exercise("指定獨立副本", "體素重網格會重建拓樸，只在選定的練習副本做。", "sculpt_copy",
             ["物件模式 Shift + D 接著 Esc，選取複製品並檢查；不要 Alt + D。可把原件在 Outliner 用眼睛隱藏，不刪除。",
              "原件與副本保留同位置、同旋轉。可以先將副本命名「雕刻練習」，方便回到原件。"],
             ["Shift + D → Esc"],
             ["這一步先指定副本，還不要雕刻或重網格。"]),
    exercise("體素重網格，建立可雕的密度", "從疏的控制形變成較均勻的網格，先做大形再考慮細節。", "sculpt_resolution",
             ["選指定副本，進 Sculpt Mode（雕刻模式）；先關閉 Dyntopo。開頂部工具列的 Remesh，將 Voxel Size 設 0.075、Adaptivity 0，打開 Preserve Volume。",
              "按 Voxel Remesh（也可在 3D 視窗 Ctrl + R）。回物件模式檢查；教練不會自己重網格。"],
             ["Sculpt Mode → Remesh", "Voxel Size 0.075"],
             ["保護原件：重新網格可能丟失原 UV 或細節，這堂請不要讓筆刷、重網格碰到原件。"]),
    exercise("壓出黏土紙鎮的寬頂", "先雕大形，讓頂部有一片較平的區域，側面與底部仍保有厚度。", "sculpt_flatten",
             ["回雕刻模式，數字鍵盤 7 看頂面。用大筆刷以低強度在頂部中央做短筆觸，可先在下方 Essentials 筆刷資產架選 Scrape/Fill 刷平，再用 Shift 暫時 Smooth 柔化過渡。",
              "側視比較上次輪廓：原頂部高約 0.58，這次中央約 0.40–0.47；不是把整顆沿 Z 縮短。回物件模式檢查。"],
             ["Numpad 7", "Scrape/Fill", "Shift 暫時平滑"],
             ["若中央有尖點，先放大筆刷減少小筆觸；若底面也變薄，復原並只刷上面。"]),
)

SCULPT_DETAIL = (
    exercise("回到剛完成的雕刻副本", "在同一作品練習用遮罩隔離影響，不另動原件。", "sculpt_detail_reference",
             ["選上一課完成寬頂的指定副本，不選低面數原件。若還未完成上一課，先回去完成再開始。"],
             ["選雕刻副本 → 檢查"],
             ["此處要沿用上課同一物件；別先清除或重新網格。"]),
    exercise("遮罩保護頂面，留側面可雕", "黑色遮罩區不易被刷動，右側仍保持可編輯。", "sculpt_mask",
             ["進雕刻模式，關閉 X/Y/Z 鏡射與其他對稱；Numpad 7 看頂部。使用 Mask 筆刷把頂面中央塗黑。",
              "用 Numpad 3 看右側（+X）。側面正中央應留未遮罩，別把整件全罩。回物件模式，按檢查。"],
             ["Mask Brush", "頂視上色，右側留白"],
             ["遮罩不是材質。看不見時留在 Sculpt Mode，開頂列雙圓，再點旁邊的雕刻圖示 → Sculpt Mode Overlays → Mask（遮罩）。可從 N 側欄直接開啟。"]),
    exercise("刻一個偏右的拇指凹點", "只雕右側的小範圍：辨認凹點、保護頂面、避免左右一起變形。", "sculpt_notch",
             ["從右側（Numpad 3）看紙鎮。用尺寸偏小的 Draw，按住 Ctrl 在側面中心短刷，做寬約 0.35–0.5、深約 0.12–0.20 的凹點。",
              "用 Shift 輕掃凹點邊緣讓過渡自然。維持遮罩直到回物件模式檢查，通過後才清掉遮罩、另存。",
              "從側面和斜上方自行確認筆觸不鋸齒、手指位置合理；教練只比對表面形狀和遮罩，不評分手感。"],
             ["Numpad 3", "Ctrl + Draw", "Shift 平滑邊緣"],
             ["如果左右一起凹，關閉鏡射後復原重做；若側面沒反應，確認該區沒有遮罩。"]),
)

LESSONS.update({
    "sculpt_base":{"title":"第二十課：安全重網格與黏土紙鎮大形","short":"雕刻紙鎮：重網格與大形","steps":SCULPT_BASE},
    "sculpt_detail":{"title":"第二十一課：遮罩與單側局部雕刻","short":"雕刻紙鎮：遮罩與凹點","steps":SCULPT_DETAIL},
})


REALTIME_PROP = (
    exercise("指定可回去改的製作原件", "把製作檔與即時引擎用的輸出版本分開。", "realtime_source",
             ["用你做過的收納盤、線材面板或另一件剛性小道具。選一個主要 Mesh 物件（可帶造型修改器，副本需移除父子綁定並保持變換）。",
              "另存工作檔，保留原件及切割參照。這堂針對小道具，並不是角色、植被或大型場景的交件規格。"],
             ["選原件 → 檢查"],
             ["先確認你選的是物件，不是切割器。若道具由很多物件組成，先選一個主要零件練習。"]),
    exercise("製作輕量的獨立遊戲網格", "比較真正三角面數與外形，而不是只看四邊面數或是否用了某個修改器。", "realtime_copy",
             ["Shift + D → Esc，只在副本轉成 Mesh 或套用必要的幾何修改器。視情況減少無意義的細分，目標最多 2,000 三角面。",
              "副本保留原件的擺放與造型，可另外整理物件名稱。選交付副本檢查。"],
             ["Shift + D", "頂列重疊雙圓旁小箭頭 → Text → Statistics（統計）"],
             ["2,000 是本練習給小道具的預算，不是引擎通用標準。優先減看不出的面，外輪廓別削壞。"]),
    exercise("整理樞紐、變換和 UV", "物件在引擎裡容易放置，且有一套可交付的 0–1 UV。", "realtime_ready",
             ["在副本 Ctrl + A → Rotation & Scale。要把原點放在底部中央：先 Object → Set Origin → Origin to Geometry（F9 選 Bounds Center）；記下 N 面板物件位置的 X/Y；進編輯模式只選一個最低點，Shift + S → Cursor to Selected 取得底面 Z。",
              "用 N 面板 View → 3D Cursor 只把 X/Y 改成剛才記下的數字，Z 保持不動，回物件模式後 Set Origin → Origin to 3D Cursor。物件外形保持原位置。",
              "檢查副本有一套不重疊、沒越界的 UV。若要交 GLB，只選副本、Export glTF 2.0 勾 Selected Objects，再選一個資料夾存檔；另開空白檔手動匯回，目視方向、材質和比例。"],
             ["Ctrl + A → Rotation & Scale", "底部中央原點", "GLB 選取物件匯出（自行選檔）"],
             ["樞紐貼地是這個桌上道具的交件約定。重新匯入是自檢；教練不會自動寫檔，也無法替你驗收目標引擎或著色器。"]),
)

PRINT_TRAY = (
    exercise("讓毫米是實際比例，不只是文字", "做一個小樣，先理解 Metric、Unit Scale 和物件縮放的關係。", "print_source",
             ["新增一個練習立方體。Scene Properties → Units 選 Metric、Length 可選 Millimeters、Unit Scale 設 0.001；這時 1 Blender Unit = 1 mm。",
              "以 N 面板 Dimensions 做約 30 × 20 × 6 mm 的小盒坯。Ctrl + A → Scale，確認 Scale 回到 1。保持開口將朝局部 +Z，先檢查。"],
             ["Metric / Unit Scale 0.001", "30 × 20 × 6 mm", "Apply Scale"],
             ["若既有場景有其他比例設定，建議另開檔；教練也接受其他正確換算到毫米的 Metric Unit Scale。"]),
    exercise("挖一格不貫穿，留材料當底和牆", "比較有底凹槽與通孔；薄處靠實際剖面量，而不是只看物件尺寸。", "print_wall",
             ["在指定樣本挖一個大致置中的開口，例如約 18 × 11 mm、深約 3.5 mm；可用編輯模式或布林。保留平底及四周牆，頂部不封住。",
              "用剖面或 Measure 自行確認你最薄的地方。教練沿幾個固定位置測量，練習目標至少 1.5 mm，不代表任何機型都適用。"],
             ["開口朝 +Z", "練習最低 1.5 mm"],
             ["先留 2 mm 以上比較容易通過。若厚度在邊角突然變薄，教練可能取不到；仍要自行旋轉看內部與底。"]),
    exercise("檢查封閉外殼，自己做切片驗收", "幾何通過只是預檢；真正可印還需要切片、材料與設備判斷。", "print_release",
             ["若保留布林，確認用的是目前可見結果。另存列印用副本，在副本整理網格。回來選原本指定的樣本檢查。",
              "自行匯出切片器接受的格式，在切片器回讀約 30 × 20 × 6 mm；特別看底層是否連續、薄處、擺放及支撐。若是光固化，另看是否有會積存未固化樹脂的封閉空間。",
              "教練只做連通封閉與數點剖面快篩；不輸出檔案，不保證沒有任意位置的自交或薄點，也不認證可列印。"],
             ["檢查樣本", "自行匯入切片器 → 回讀尺寸與逐層預覽"],
             ["STL 通常不自帶單位資訊。匯出後以切片器實際顯示的毫米尺寸判斷，別假設所有工具採同一單位。"]),
)

LESSONS.update({
    "realtime_prop":{"title":"第二十二課：小道具的即時網格與 GLB 自檢","short":"小道具：即時網格交付","steps":REALTIME_PROP},
    "print_tray":{"title":"第二十三課：毫米、留肉與列印小樣","short":"列印小樣：單位與壁厚","steps":PRINT_TRAY},
})


WARMUP_DIMENSIONS = (
    exercise("從未改動的立方體開始", "辨認物件模式的整件物件，與編輯模式的頂點。", "warm_dimensions_ref",
             ["先用新檔。把滑鼠放在 3D 視窗，左上角應顯示 Object Mode（物件模式）。選預設立方體；沒有就 Shift + A → Mesh → Cube。",
              "按 N，在 Item（項目）查看 Location、Rotation、Scale 與 Dimensions（尺寸）。預設立方體是 2 × 2 × 2，Scale 是 1、1、1。"],
             ["N → Item", "選立方體 → 檢查"],
             ["按錯 Tab 進了編輯模式？再按 Tab 回來。不要選到相機。"]),
    exercise("只改物件縮放，讓高度變 1", "成品高度與 Scale 都會變，但立方體本身的八個點還沒被改。", "warm_object_scale",
             ["留在物件模式，確認上方 Transform Orientation 是 Global，樞紐是 Median Point（中點），只選練習立方體。",
              "按 S → Z → 0.5 → Enter；或在 N → Item 直接把 Scale Z 輸入 0.5。外觀是 2 × 2 × 1。"],
             ["S Z 0.5", "數值替代：Scale Z = 0.5"],
             ["按 Esc 取消還沒確認的動作；按過 Enter 再用 Ctrl + Z。不要把 Dimensions 的高度誤輸成 Scale。"]),
    exercise("換一種做法：編頂點，尺寸照樣準", "得到同一外形，但這次尺寸記在網格，物件 Scale 不變。", "warm_edit_scale",
             ["先在 N → Item 將 Scale Z 改回 1，回到原立方體。按 Tab 進編輯模式，A 全選頂點，S → Z → 0.5 → Enter，再 Tab 回物件模式檢查。",
              "此時 Dimensions 仍是 2 × 2 × 1，Scale 卻是 1、1、1。若模型已做好且只想保留外觀，也可以在物件模式 Ctrl + A → Scale；這是另一種得到相同結果的方法。"],
             ["Tab → A → S Z 0.5 → Tab", "比較 Scale 與 Dimensions"],
             ["若高度變成 0.5，通常是還沒把物件 Scale Z 改回 1。Ctrl + Z 復原，再核對 N 面板。"]),
)

WARMUP_AXES = (
    exercise("做一支有方向的練習積木", "細長邊讓你看得出物件局部 X 與世界 X 的不同。", "warm_axes_ref",
             ["這堂另用新檔（或把上課練習物件先隱藏）。Shift + S → Cursor to World Origin，新增預設 Cube。",
              "保持物件位置、旋轉均為 0，Scale 為 1。Tab → A，按 S Y 0.5、S Z 0.5（每次 Enter），再 Tab 回物件模式。"],
             ["編輯模式 S Y 0.5 → S Z 0.5", "尺寸約 2 × 1 × 1"],
             ["長邊應沿著世界 X。若上課改過樞紐或方向，先切回 Median Point、Global。"]),
    exercise("比較局部 X 和世界 X", "先轉積木，讓局部 X 朝世界 Y，再沿兩種不同方向移動。", "warm_axes_move",
             ["物件模式、Global、Median Point，只選積木。R Z 90 → Enter。G X X 2 → Enter 沿積木的局部 X；此時世界 Y 變成 2。",
              "再 G X -1 → Enter 沿世界 X；最後 N → Item 的 Location 應為 (-1, 2, 0)，Rotation Z 為 90°。"],
             ["R Z 90", "G X X 2（局部 X）", "G X -1（世界 X）"],
             ["鍵盤不好操作時，先轉 90°觀察長邊，再用 N 面板直接填 Rotation 和 Location。教練檢查最後狀態，不會推測你按了什麼。"]),
    exercise("把積木原點吸附到指定位置", "3D 游標是可精確定位的參考點，不是滑鼠指標。", "warm_snap",
             ["在 N → View（視圖）→ 3D Cursor（3D 游標）把 Location 設為 (3, 2, 0)。保持只選積木。",
              "滑鼠回 3D 視窗，Shift + S → Selection to Cursor（選取項至游標，不選 Keep Offset）。看積木整件移到新位置。"],
             ["N → View → 3D Cursor", "Shift + S → Selection to Cursor"],
             ["游標不見：頂列雙圓開啟，旁邊小箭頭 → Guides（導引）→ 3D Cursor；或按本課的顯示按鈕。", "改到物件的 Location 不會移游標。用 Ctrl + Z 復原，再在 View 面板重填。"]),
    exercise("把物件原點放在底部，但不搬積木", "前一步移了模型；這一步只改旋轉和擺放時使用的原點。", "warm_origin",
             ["在 N → View → 3D Cursor，保留 X=3、Y=2，把 Z 改成 -0.5。",
              "只選積木，物件模式用 Object → Set Origin → Origin to 3D Cursor（也可 F3 搜尋）。請留意積木沒有跟著向下移。"],
             ["游標 (3, 2, -0.5)", "Origin to 3D Cursor"],
             ["若你再次使用 Selection to Cursor，積木會整件往下。請 Ctrl + Z，再用 Set Origin。"]),
    exercise("改樞紐，讓積木繞游標走半圈", "原點屬於物件；旋轉樞紐可以改成場景裡另外一點。", "warm_pivot",
             ["把 3D 游標 Location 改成 (0, 2, -0.5)。在上方 Transform Pivot Point 選 3D Cursor（也可按句點鍵開選單）。",
              "保持 Global，按 R Z 180 → Enter。積木原點應變成 (-3, 2, -0.5)，底部高度不變。先保留游標樞紐接受檢查。",
              "練習通過後，把樞紐切回 Median Point，Shift + S → Cursor to World Origin，避免影響接下來的新物件。"],
             ["Pivot Point → 3D Cursor", "R Z 180", "通過後切回 Median Point"],
             ["如果只停在原地轉，是樞紐沒切。用 Ctrl + Z 復原後再轉。完成後不用改動其他課程。"]),
)

LESSONS.update({
    "warmup_dimensions":{"title":"建模暖身 A：物件／編輯模式與精確尺寸","short":"暖身 A：模式與尺寸","steps":WARMUP_DIMENSIONS},
    "warmup_axes":{"title":"建模暖身 B：軸向、吸附、原點與樞紐","short":"暖身 B：軸向與樞紐","steps":WARMUP_AXES},
})

SHELF_TRANSFER = (
    exercise("讀需求，先選一個建模起點", "設計一個放便條或小物的壁面層架造型，不按固定配方重做。", "shelf_reference",
             ["先想你想放哪樣小物，畫出簡單側視：前方有平板，後方靠牆有向上背板；留一個能從上放東西的開口。",
              "用新檔或獨立練習場景。物件模式選你的新練習網格，局部 X 是左右寬度，+Y 朝前，+Z 朝上。先選定本體才開始動手。",
              "這題是低面數造型練習，不是安裝、螺絲或承重設計；尺寸與倒角由你決定。"],
             ["需求 → 側視草圖 → 選本體"],
             ["建議先用筆畫出 L 形側面；你不用交草圖，教練也不會替你評草圖。"]),
    exercise("自己把需求變成一體成形的層架", "先自己試：保留水平托板、向上背板和中間連續實體；方法自己選。", "shelf_result",
             ["先試你想到的建模方法。寬、深、高可自選；造型以 L 形為主，前方能從上方放東西。可保留即時修改器或使用純網格。",
              "完成後從側面檢查像不像 L、頂視確認前方有一片可放小物的區域。回物件模式選同一個本體，按檢查。",
              "檢查通過後，自己想一句：為什麼選這做法？什麼下次會改？"],
             ["自己選工具", "側視看 L 形", "頂視看托板"],
             ["先試過再看：如果喜歡編輯網格，可讓 L 形側面在 YZ 平面形成一片，沿 X 擠出成封閉一體，再驗證法線。",
              "另一條路：用密閉盒坯，再用一個盒形刀具從前上方挖去材料；讓切割器穿過上面、前面與左右，但留後壁和底板。",
              "若檢查說平台阻塞，從頂視找卡住的厚塊。若說背板太薄，從側視測後壁和托板的厚度，別只把兩片板相互貼住。"]),
)
LESSONS["transfer_shelf"] = {
    "title":"第二十四課：獨立建模挑戰：壁面層架",
    "short":"獨立挑戰：壁面層架",
    "steps":SHELF_TRANSFER,
}


SOLIDIFY_TRAY = (
    exercise("做出開放薄殼，確認法線方向", "先做一個頂部開放、底部和側面連續的托盤表面，不先做雙層網格。", "solidify_reference",
             ["在新練習場景新增 Cube；Tab 進編輯模式後全選，S X 1.4、S Z 0.45，得到約 2.8 × 2 × 0.9。",
              "上排 3 切面選取，Alt + A 清選；View → Viewpoint → Top（或小鍵盤 7），只選最上面那片。X → Only Faces（僅面）刪掉頂面。",
              "全選剩下的面，Shift + N 重算外側。轉看外側與底部，回物件模式選本體。想做略微外張的盤壁也可以，請保留一個連續頂口。"],
             ["Tab → A → S X 1.4、S Z 0.45", "X → Only Faces", "Shift + N"],
             ["一般 Overlays → Geometry → Face Orientation 可看法線；從盤底外側看，不該整個是反向色。若工具翻錯，只選失誤的面修正。"]),
    exercise("給托盤加厚，讓內外層在盤口接上", "Solidify 保留可編輯的原殼，實際生成有厚度的底與四側。", "solidify_shape",
             ["物件模式選原本盤殼。扳手 → Add Modifier → Generate → Solidify（實體化）。",
              "Thickness 可從 0.12 開始，Offset 先用 -1（朝內），或比較 0（兩側各一半）；打開 Rim 的 Fill（填補邊框），Only Rim 先不要勾。",
              "別套用修改器。由側視看盤口有沒有接邊，頂視仍看得到盤底。若四側厚度不一致，核對物件 Scale，再對照面向。"],
             ["Solidify", "Thickness 約 0.12", "Rim → Fill"],
             ["只填邊是連接內外層，不是把整個頂口封死。若看似已加厚仍失敗，先確認有勾 Fill、沒勾 Only Rim。"]),
    exercise("故意做一次視窗有、渲染沒有", "辨認修改器標題列兩個不同的開關，不用實際渲染也能找到問題。", "solidify_mismatch",
             ["先確認盤殼仍有厚度。到這個 Solidify 修改器標題列，保留螢幕圖示（Realtime：視窗）開啟，只關相機圖示（Render：渲染）。",
              "視窗外觀看起來沒變，但最後渲染不會套用這一個 Solidify。選本體檢查，下一步會把它打開。"],
             ["螢幕：開", "相機：關"],
             ["要按修改器標題的圖示，不是 Outliner 的物件眼睛或相機。把滑鼠停在圖示上確認 Realtime / Render。"]),
    exercise("同步這個 Solidify 的視窗與渲染", "恢復成視窗、渲染都會使用同一個有厚度與封邊的薄殼。", "solidify_sync",
             ["在同一個 Solidify 把相機圖示（Render）打開，螢幕圖示（Realtime）也保持開。",
              "按最後檢查。若日後正式渲染還是和視窗不同，先逐一查其他修改器的螢幕／相機開關。若是 Subdivision，再比對 Viewport Levels 和 Render Levels；不同簡化設定不一定是錯。"],
             ["螢幕：開", "相機：開"],
             ["教練驗證的是這個修改器的開關與視窗計算的實體厚度，沒有啟動渲染，也不保證全場景視窗和成片一致。"]),
)

LESSONS["solidify_tray"] = {
    "title":"第二十五課：Solidify 薄殼、封邊與視窗／渲染",
    "short":"薄殼厚度與渲染開關",
    "steps":SOLIDIFY_TRAY,
}


REFERENCE_STAND = (
    exercise("讀正視與右視，先對齊底座", "用兩張無透視的工程式示意，比對世界軸向與尺寸。", "stand_footprint",
             ["不用小鍵盤：3D 視窗左上「檢視 → 視點 → 前／右」（View → Viewpoint → Front / Right）。只切視角，不旋轉物件。",
              "按「看結果示意」。正視看 X 寬 × Z 高，右視看 Y 深 × Z 高；兩張圖共用 Z，只有右視看得到階梯。",
              "用新檔或獨立練習場景。預設立方體在物件模式 N → Item，把 Dimensions（尺寸）設 X 4、Y 3、Z 1；若是預設居中原點，Location 設 X 0、Y 0、Z 0.5。",
              "圖上 1 單位＝1 BU（Blender 場景單位）；數字用 Blender 內部單位。練習時可用新場景的標準 Unit Scale 1。底座應跨過世界原點的左右／前後一半，貼地 Z 0。"],
             ["Front：X/Z", "Right：Y/Z", "底座寬 4・深 3・貼地 Z 0"],
             ["正視用小鍵盤 1；右視用小鍵盤 3。沒有小鍵盤：從 3D 視窗左上「檢視 → 視點 → 前／右」。英介面是 View → Viewpoint → Front / Right。",
              "若一開始就做完兩級也可以：這步只驗證底座外框和對齊，不要求按特定方法。"]),
    exercise("讓兩個視角都吻合兩級展示台", "前半頂 Z 1，後半頂 Z 2；從側面能看出階梯，正視仍是矩形。", "stand_silhouette",
             ["做法 A：保留高度 1 的底座，在編輯模式用單一環切沿 Y 深度分半（Y 0）。在頂視與右視確認切線位置，選後半的頂面（+Y），向上 E 1；保持前半頂面在 Z 1。",
              "做法 B：用 4 × 3 × 2 的盒子貼地，新增切割盒覆蓋前半的上部（讓它穿過前、左、右、頂，內邊到 Y 0，底到 Z 1）。本體用 Boolean → Difference，保留或套用修改器。隱藏切割盒以便觀察，最後選本體。",
              "回物件模式，用「檢視 → 視點 → 前／右」切換兩個方向（View → Viewpoint → Front / Right）。正視應是 4 × 2 矩形；右視左邊（−Y）低、右邊（+Y）高；頂視確認階線沒有斜掉且平台橫跨整個寬度。"],
             ["前 −Y：Z 1", "後 +Y：Z 2", "階線 Y 0"],
             ["若低高相反，先確認是原生 Right 而不是 Left。仍相反時再看兩側的世界 Y，不是看你的螢幕左右猜方向。",
              "只是兩盒相交會留下內部面；用連續網格或布林。教練依視窗結果採樣，不能保證找出任意小凹洞。"]),
)
LESSONS["reference_stand"] = {
    "title":"第二十六課：兩視圖讀尺寸與展示台",
    "short":"兩視圖與階梯展示台",
    "steps":REFERENCE_STAND,
}


TOPOLOGY_HINGE = (
    exercise("先保留完整板面，找出未來要彎的區域", "先分清會變形的中央，以及只需維持平整的外側。", "flow_outline",
             ["用新檔或獨立練習場景。新增 Plane（平面），Tab 進編輯模式，A 全選，依序 S → X → 3，再 S → Y → 2。這是一張局部寬 6、深 4 的平面，不用加厚。",
              "到 View → Viewpoint → Top（頂視，小鍵盤 7），按「看結果示意」。X 左右、Y 上下；未來折線是沿 Y 的 X 0；兩側 X −1 和 +1 圍出中央折帶。",
              "先保留一整片平面，四周外框不用封起來。這題讀原始網格或即時編輯網格，不檢查修改器結果。"],
             ["編輯模式縮放", "頂視 X/Y", "只檢查原始板面"],
             ["N → Item 的物件 Scale 是倍率。這題採用局部頂點座標，先在編輯模式縮放；可以把整塊板放到世界別處。"]),
    exercise("中央保留連續四邊流向，外側去掉多餘邊", "四邊面用在未來需要規律彎折的區域，不是全模型只能有四邊面。", "flow_hinge",
             ["Tab 回編輯模式，A 全選；右鍵 → Subdivide（細分），不是修改器。用 F9（Adjust Last Operation）把 Number of Cuts 設為 5：X 就有 −3、−2、−1、0、1、2、3 七列。中央的 −1／0／+1 三條線不刪。",
              "在頂視按上排 2（或點頂列邊圖示）。Alt + 左鍵點 X −2 或 +2 上的縱向邊，選同一條線；確認沒有選到外框。按 X → Dissolve Edges（溶解邊）把至少一側那道多餘分隔合掉。若 Alt 被系統攔截，可 Shift 逐段選同一列。",
              "這題靜態外側是平坦的，留三角面、長四邊面或 n-gon 都可以；中央四邊面要接成兩條相鄰的連續帶。驗收時保持平面，不真的彎。"],
             ["Subdivide：5 cuts", "中央 −1／0／+1 保留", "外側溶解 −2 或 +2"],
             ["Dissolve Edges 合併兩側面；Delete Edges 直接刪邊會挖出孔。若看見中央也少一條線，Ctrl + Z，從頂視重新選。",
              "如果想比較，另存副本再試彎折。這題不評變形、三角化品質或自相交；只驗證練習板的局部連接與完整外框。"]),
)
LESSONS["topology_hinge"] = {
    "title":"第二十七課：面類型與連續折帶",
    "short":"面類型與四邊折帶",
    "steps":TOPOLOGY_HINGE,
}


SHADING_KNOB = (
    exercise("做一顆旋鈕，先確定面向正確", "分清面朝外（幾何方向）和平滑著色（光怎麼跨面）。", "knob_shape",
             ["用新檔或獨立練習場景。在物件模式 Add（新增）→ Mesh（網格）→ Cylinder（圓柱），可保留預設 32 點與上下端蓋。",
              "想讓它更像旋鈕，在編輯模式 A 全選，S → Z → 0.6。可保留原樣。回物件模式，仍用同一件本體。",
              "確認面向：3D 視窗頂列 Overlays（疊加顯示）→ Geometry（幾何）→ Face Orientation（面朝向）。有反向面先修；這個顏色不是平滑程度。"],
             ["Cylinder", "閉合端蓋", "Face Orientation ≠ 平滑著色"],
             ["若找不到疊加顯示，點本步驟的「找不到 Overlays？」說明。面朝向有問題時，編輯模式 A 全選 → Shift + N 重算外側。"]),
    exercise("側面光滑，但上下端蓋保持平面", "比較平面著色、全部平滑與有選擇的邊緣；驗證實際面角法線，不綁定某個指令。", "knob_shading",
             ["先比對：物件模式 Object（物件）→ Shade Flat（平面著色），轉視角看側壁一格一格；再用 Shade Smooth（著色平滑），看端蓋邊緣會不會被拉圓。關掉 Face Orientation 顏色比較更容易。",
              "做法 A：Object（物件）→ Shade Auto Smooth（自動平滑著色；英文選單就是這個名稱）。在角度設定先試 30°；若生成「依角度平滑／Smooth by Angle」修改器，到扳手看 Angle。不要把側壁縱向邊也切成硬邊。",
              "做法 B：全物件 Shade Smooth 後進編輯模式，上排 3 或點面選取圖示。Alt + A 清選，只選上下平端蓋（多片就全選該端面）；Face（面）→ Shade Flat。另一選擇是只將端蓋與側壁交界的上下環 Edge（邊）→ Mark Sharp（標記銳利）。",
              "可選：先用小倒角試高光。轉視角用 Material Preview／Rendered（材質預覽／算繪）看光帶有沒有連續、端蓋反光有沒有被拉向側壁。不需要為這堂輸出圖片。"],
             ["側壁連續", "兩端保持平坦", "只有該硬的接縫才硬"],
             ["檢查說「幾何是平的，但著色法線被拉向側壁」：不是把頂面壓扁，而是重查著色／銳利接邊。較低角度會把連續的側壁也切碎。",
              "教練讀視窗計算的面角法線，不會替你渲染，不能評估材質、高光位置或渲染專用修改器。"]),
)
LESSONS["shading_knob"] = {
    "title":"第二十八課：旋鈕的平滑著色與硬邊",
    "short":"旋鈕著色與硬邊",
    "steps":SHADING_KNOB,
}


MODULAR_ASSEMBLY = (
    exercise("排出三格桌面模組，記下原始擺位", "組裝電線收納座的四個基本塊：底座一片、三個可替換模組。", "assembly_layout",
             ["在新檔或獨立練習場景新增底座。預設立方體的 N → Item → Dimensions（尺寸）：約 6 × 2.4 × 0.30；Location (0, 0, 0.15)。也可以先用自己的底座尺寸。",
              "做左側模組：新的 Cube，尺寸約 0.90 × 1.30 × 0.64；參考位置 (−1.7, 0, 0.62)。Alt + D → X → 3.4 放到右邊（連結複製）；用 Shift + D → X 從任一側複製中間模組（要獨立，放到 X 0）。",
              "用頂視看三件分開排在底座上，側視確認都有坐在上面。選三個模組，Shift 最後選底座讓它成為活動件，按檢查記住實際擺位。不要先做 Parent。"],
             ["一片底座＋三件模組", "左／右連結，中間獨立", "先檢查，再設父級"],
             ["若 Alt + D 被系統攔截：物件模式 Object → Duplicate Linked。Shift + D 的對應指令是 Object → Duplicate Objects。",
              "把三件小盒想成可替換的收納格；本課練組裝關係，不要求先做凹槽或倒角。"]),
    exercise("把模組連到底座，但不要讓它們跳位", "底座成為父級；以後搬動整組，只要移底座。", "assembly_parent",
             ["確認底座最後被選，在物件模式用 Object（物件）→ Parent（父級）→ Object (Keep Transform)（物件，保留變換）。也可以 Ctrl + P 再選同名項目。",
              "先看三件模組有沒有跳位置或轉向；保留原地直接檢查，先不要搬整組。只需要讓底座成為活動件，不必重新選三個模組。"],
             ["模組先選、底座最後選", "Object (Keep Transform)"],
             ["若按完跳位，Ctrl + Z 復原，確認選的是 Keep Transform，不是其他 Parent 項目。不必照指令歷史作答；教練只比對關係和實際變換。"]),
    exercise("驗證兩側可一起改、中間能單獨改", "差異在 Mesh 資料，不是外觀、物件名或它是否有父級。", "assembly_data",
             ["在右側 Object Data Properties（物件資料屬性，綠色三角）各看一次三件模組的 Mesh 資料名稱。左右可以共用同一份；中間應不同。",
              "若兩側沒有共用：先選接收那件，再 Shift 選正確來源；Object → Link/Transfer Data → Link Object Data。中間若也共用，選它後點 Mesh 資料名稱旁的使用者數字複製。不要刪掉原物件。",
              "想感受差異可先存副本。編輯左側的一個面，應只影響左右；復原後回物件模式再檢查。從這一步開始可移動整組，只要相對擺位不變。"],
             ["Mesh 名稱與使用者數", "Alt + D 共用", "Shift + D 獨立"],
             ["同一個名稱看起來很像並不等於共用；教練實際比較 Blender 的資料關係。兩側的物件位置仍是互相獨立的。"]),
    exercise("把四件放進可單獨交接的集合", "整理到同一個專用集合，就能單獨顯示、選取或準備交件。", "assembly_collection",
             ["選底座與三件模組，底座最後選。按 M → New Collection（新增集合）；名稱由你決定。可在 Outliner（大綱）展開確認只有這四件網格。",
              "可自選是否加子集合。不要把相機、燈光或旁邊的作品放進此交接集合。檢查不會改動物件名稱或替你輸出。",
              "通過後可以自己移動底座試一次：三個子件要一起走。未來交件再依格式決定要不要保留共享網格和階層。"],
             ["M → New Collection", "集合只含這套的四件"],
             ["Collection（集合）分類與 Parent（父級）跟隨是不同功能。移到集合不會自動親子連動，也不代表任何格式都會保留關係。"]),
)
LESSONS["modular_assembly"] = {
    "title":"第二十九課：模組組裝、共用資料與交接集合",
    "short":"模組組裝與集合",
    "steps":MODULAR_ASSEMBLY,
}


LATTICE_CANOPY = (
    exercise("先做有足夠分段的平板", "搭一面小展示棚的弧頂；網格要能接成弧，但原板先維持平直。", "lattice_grid",
             ["用新檔或獨立練習場景。預設 Plane 在世界原點，Tab 進編輯模式，A 全選，S → X → 3（讓板寬 6、深 2）。",
              "右鍵 → Subdivide（細分），用 F9 開 Adjust Last Operation，Number of Cuts 設 7；沿 X 變成 8 段。用頂視確認格線均勻、沒有切掉任何面。",
              "回物件模式選平板，按檢查。不要直接扯幾個頂點做彎曲：這堂保留平坦的編輯基底。"],
             ["Plane 6 × 2", "編輯模式 Subdivide", "長向至少 7 段"],
             ["如果右鍵沒有 Subdivide，先在編輯模式切到上排 2 的邊選取，再全選；Edge（邊）選單也有 Subdivide。"]),
    exercise("用晶格抬起中間，原板保持可編輯", "用外部晶格控制弧頂，理解控制軸、包覆和插補如何改變結果。", "lattice_arch",
             ["先讓 3D 游標在世界原點（Shift + S → Cursor to World Origin）。物件模式 Add（新增）→ Lattice（晶格，預設中心在游標）。對齊板：S → X → 6.4，再 S → Y → 2.4，Z 保持 1。若板不在原點，用物件模式把晶格移至板中央。",
              "晶格的資料屬性 → Resolution（解析度）設 U 5、V 2、W 2；Interpolation（插補法）用 B-Spline（B 雲形線）。在板的扳手 → Add Modifier → Deform（變形）→ Lattice（晶格），Object 欄用滴管選晶格。",
              "改選晶格，Tab 進編輯模式。View → Viewpoint → Front（正視，小鍵盤 1），開 X-Ray（透視選取，Alt + Z），Alt + A 清選。B 框選 X 中間那一列、上下兩排都框到（也會選背後重疊點），G → Z → 2。其他列不動。",
              "Tab 回物件模式，再選板件本體。正視應是一座連續上拱；轉視角確認前後邊等高。修改器保持啟用，不要套用。可比較較低的格線或 Linear（線性）插補，再復原。"],
             ["Lattice 5 / 2 / 2", "Deform → Lattice", "前後同列一起抬"],
             ["兩個視圖定位：正視看晶格有沒有包住板的寬度和高度，頂視看有沒有包住深度。若只看到半片彎，先確認晶格置中。",
              "若抬一角後板扭轉：從正視開 X-Ray 再框同一列。這課的插補和幾何取樣不保證算繪、實際受力或任意形狀。"]),
)
LESSONS["lattice_canopy"] = {
    "title":"第三十課：晶格變形與順接弧頂",
    "short":"晶格變形與弧頂",
    "steps":LATTICE_CANOPY,
}


LATHE_VASE = (
    exercise("先畫半邊瓶形：一條線，不是一個面", "用局部 X 決定半徑，局部 Z 決定高度；Z 軸會成為旋轉中心。", "lathe_profile",
             ["用新檔或獨立練習場景。在預設原點的新 Cube 按 Tab，A 全選，M → At Center（合併至中心）。選頂點模式（上排 1 或頂列點圖示），只會剩一個在本體原點的頂點。",
              "從正視 Front（小鍵盤 1，或 View → Viewpoint → Front）操作。依序 E → X → 0.75（平底）；E → Z → 0.70，再 G → X → 0.35（瓶腹）；E → Z → 0.95，再 G → X → -0.40（瓶頸）；E → Z → 0.20，再 G → X → 0.08（瓶口）。每次輸入數值按 Enter。",
              "保持所有點的局部 Y 0，線的下端先碰局部 Z 軸；上端停在瓶口，不要封回軸線或按 F 填面。回物件模式選本體檢查。"],
             ["M → At Center", "正視畫半邊 X/Z", "由軸心平底開始"],
             ["不要把原點移到瓶腹。檢查用的是物件本地 Z 軸；3D 游標位置不是螺旋的旋轉中心。",
              "可以調瓶腹、瓶頸比例，但要保持底部平、口比瓶腹小、側面一路向上。"]),
    exercise("旋轉完整一圈，底部合軸、瓶口保留", "用 Screw 保持輪廓可編輯，把平面側線轉成圓形外殼。", "lathe_shell",
             ["物件模式選輪廓，扳手 → Add Modifier → Generate（生成）→ Screw（螺旋）。Axis Z，軸物件欄留空。Angle 360°，Screw（升距）0，Iterations 1。Steps 用 24 或 32。",
              "打開 Merge Vertices／Merge（合併頂點），讓底部軸心成為一點。從 Top（頂視）看圓形瓶口，從 Bottom 或斜下方看平底沒有洞。若 Overlays → Face Orientation 顯示外側翻向內，在修改器 Normals → Flip。如果軸心還沒合併，確認第一點真的在軸上。",
              "要再次看一條截面，暫關這個修改器的螢幕圖示，回正視看原輪廓，再打開接受檢查。不要套用。想練瓶壁厚度，先完成這堂再加 Solidify。"],
             ["Screw 360°／升距 0", "Z 軸／步數 24+", "首尾接合、瓶口開放"],
             ["Screw 欄的升距不是 Angle；有升距會變成螺旋。Spin（旋繞）也可做旋轉成形，但會直接改網格，本課驗證可即時回編輯的 Screw 流程。"]),
)
LESSONS["lathe_vase"] = {
    "title":"第三十一課：Screw 旋轉輪廓與開口花瓶",
    "short":"旋轉輪廓與花瓶",
    "steps":LATHE_VASE,
}


FIGURE_BLOCKOUT = (
    exercise("先放頭與身體，讀得出角色大形", "以兩個可單獨調整的立體，先建立一個不帶細節的卡通站姿。", "figure_core",
             ["在新檔或獨立練習場景，用兩個 UV Sphere 或 Cube 做頭與身體，不要 Join。這課世界 X 左右、Y 前後、Z 高度。",
              "先用正視看頭是否在身體之上、大小有辨識度；再用右視看前後位置。想照數值開始：身體 Dimensions (1.40, 0.78, 1.85)、Location (0,0,2.35)；頭可用 (1.08, 0.92, 1.18)、Location (0,0,3.80)。尺寸是起點，不是唯一答案。",
              "只選頭與身體，最後 Shift 選身體讓它成為活動件，按檢查。"],
             ["兩個封閉立體", "用 Front 看比例", "用 Right 看前後"],
             ["看結果示意只畫比例關係，不是造型限制。N → Item 的 Dimensions 是外框尺寸，別填到 Scale。沒有小鍵盤：View → Viewpoint → Front 或 Right。"]),
    exercise("用四個獨立部件排出成對站姿", "先從左右平衡和角色外形開始，暫不做手指、臉或骨架。", "figure_limbs",
             ["做兩件手臂、兩件腿，各自保留網格。手臂頂靠肩側，腿頂靠髖下；小幅相交可接受。可複製後沿 X 移到對側，不必連結資料。",
              "可參考：手臂尺寸約 0.53 × 0.58 × 1.40，中心 X ±0.89、Y 0、Z 2.36；腿約 0.56 × 0.65 × 1.44，中心 X ±0.39、Y 0、Z 0.72。保留可見的手臂和腿間距，雙腳近同一水平。",
              "目視自檢：正視縮小，看看頭、手臂、雙腿的外形能否一眼辨認；右視確認頭和腿沒有離開身體、站姿沒有向前倒。視圖是自檢，不是系統評審。",
              "只選這六件，再 Shift 最後選身體，按最後檢查。這只是造型大形練習，完成不表示已可綁定或做動畫。"],
             ["兩臂＋兩腿", "左右對稱、保留間隙", "前後位置自己看"],
             ["若教練找出某側缺件，確認你沿世界 X 而不是 Y 做了複製。若想做不對稱角色，可先過中立站姿，再另存版本做姿勢。"]),
)
LESSONS["figure_blockout"] = {
    "title":"第三十二課：角色大形與雙視角站姿",
    "short":"角色大形與站姿",
    "steps":FIGURE_BLOCKOUT,
}


PROPORTIONAL_BULGE = (
    exercise("先做平面格線，記住不動的外框", "做一片靠墊的上表面；只練從中間到邊緣的高度過渡。", "falloff_grid",
             ["在新檔或獨立練習場景新增 Plane。Tab 進編輯模式，A 全選，S → 2（預設平面變成 4 × 4）。保持局部 Z 0。",
              "右鍵 → Subdivide（細分），F9 把 Number of Cuts 設成 7，得到 8 × 8 格。保留一整片，先不要移點。用頂視能看到中央有一個頂點。",
              "按檢查記錄外框。之後外圍整圈保持原位，中間才抬高；無需加厚或封成實體。"],
             ["Plane", "編輯模式細分 7 cuts", "記錄外框"],
             ["細分是編輯模式右鍵或 Edge（邊）選單的 Subdivide，不是 Subdivision Surface 修改器。"]),
    exercise("用影響圈做柔和的凸面，不拉尖點", "看實際高度怎麼衰減，同一件作品可以用不同方式達成。", "falloff_bulge",
             ["在編輯模式點頂點選取（上排 1 或頂列點圖示）。頂視 Alt + A 清選，只選正中央那一點。按 O，或點 3D 視窗頂列的 Proportional Editing（比例編輯）圓圈圖示，確認亮起。",
              "圓圈旁的選單先選 Smooth（平滑）。Connected Only（僅相連）只影響和所選點沿邊相連的網格；對這張完整板面開或關都行。若旁邊有同一網格的分離部件，才特別留意這個開關。",
              "把滑鼠移回視窗，按 G → Z。還在移動預覽、尚未確認時，滾滑鼠滾輪改半徑，看到影響圈比板寬小、但覆蓋中央好幾格（4 × 4 的板可先試半徑約 1.6）。輸入 0.8，Enter 確認。",
              "從正視及斜視看：中央最高，往前後左右都逐漸降低，外圈仍平。若半徑不對，可 Ctrl + Z 重做，或 F9 重新調 Proportional Size（影響大小）。做完可按 O 關掉，不要帶去下個工具。"],
             ["只選中央點", "G Z 時調影響圈", "中心高、外圈不動"],
             ["只有尖點：可能比例編輯未開、影響圈太小或只抬到一格。整片一起上升：先取消全選，縮小影響圈，確認外框不在圈內。",
              "教練查實際網格，不會檢查快捷鍵紀錄。也可手動逐圈調高度；此課不驗證布料、厚度、算繪或自相交。"]),
)
LESSONS["proportional_bulge"] = {
    "title":"第三十三課：比例編輯與柔和凸面",
    "short":"比例編輯與柔和凸面",
    "steps":PROPORTIONAL_BULGE,
}


SURFACE_FIT_LABEL = (
    exercise("先選要貼標籤的曲面", "定位一個點和讓整片網格沿曲面變形，是兩件不同的事。", "surface_fit_target",
             ["用新檔或獨立練習場景。Object Mode 新增 UV Sphere（UV 球體）。若在世界原點，Tab 進編輯模式，A 全選，S → 1.5，讓展示外殼半徑約 1.5。",
              "回物件模式，選球體按檢查。先保留球體獨立，不和定位點或薄片合併。"],
             ["半徑約 1.5", "封閉圓弧", "選曲面本體"],
             ["本課用近球形外殼；不是平板、凹槽或概括任何曲面。可沿世界 X/Y/Z 平移整個練習。"]),
    exercise("用面吸附只定位一個點", "面投影在移動當下改一點的位置，不會讓整片日後跟著變形。", "surface_fit_anchor",
             ["另新增 Cube，進編輯模式全選，M → At Center（合併至中心）。頂視 Top（小鍵盤 7 或 View → Viewpoint → Top），只選留下的一點。",
              "點頂列磁鐵旁下拉，在 Snap To（吸附至）選 Face Project（面投影、英文介面同名），開啟磁鐵。按 G，不鎖軸，讓滑鼠指在球頂偏左或右約半個半徑，點一下確認；不點球邊緣，也不放在正中心。",
              "用 Right（右視）看這點的 Z 真的在球頂弧面，不只在頂視看起來重疊。選單中的 Face Nearest（面最近）是另一種參考，不一定等於依螢幕方向投影。留住標記，按檢查；通過後關掉磁鐵再做板。"],
             ["編輯模式只留一個點", "磁鐵 → Face Project", "頂視定位、右視查高度"],
             ["若點還在球裡：先用 G → Z 把點拉到球頂上方，再回頂視用 G 不鎖軸做面投影；不要讓磁鐵只有頂點吸附。"]),
    exercise("用 Shrinkwrap 讓整片標籤貼合，原板還能編輯", "保留單一連續平板；由修改器持續把每個頂點投到曲面附近。", "surface_fit_patch",
             ["選擇球之外的第三件網格：Plane，約 0.90 × 0.72。編輯模式 Subdivide 3 cuts 成 4 × 4 格，回物件模式。從頂視把板中心移到標記上方；從右視把原平板放到球頂之上（範例 Z 約 1.70）。",
              "選標籤板，扳手 → Add Modifier → Deform（變形）→ Shrinkwrap（緊縮包覆），Target 選球。Wrap Method 選 Project（投影），只勾 Z 和 Negative（負方向），先不要勾 Positive。Snap Mode 選 Above Surface（在表面上方），Offset 先試 0.025。",
              "另一做法可選 Nearest Surface Point（最近的表面點）；原板仍在上方但比較靠近球頂。若標籤滑向側面或擠得太窄，就改回 Z 投影。",
              "斜視檢查有沒有穿入或浮太遠。可暫關修改器的螢幕圖示比較原板與貼合結果，再打開驗證。不要套用修改器，也不用做貼圖。"],
             ["標籤是獨立平板", "Project：Z Negative", "Above Surface＋小偏移"],
             ["若整片沒變，確認 Target 指向球而不是標記點，以及投影方向朝下。若格點貼但面中穿入，用一點偏移或增加局部分段。",
              "教練檢查的是樣本距離，不開啟算繪，也不保證任意角度、極近距離或視差下都不相交。"]),
)
LESSONS["surface_fit_label"] = {
    "title":"第三十四課：面吸附與曲面標籤貼合",
    "short":"面吸附與曲面貼合",
    "steps":SURFACE_FIT_LABEL,
}


BRIDGE_DUCT = (
    exercise("排兩圈等點數的截面，先保留開口", "用八邊形作為接管範例：一圈大、一圈略小，接管從同方向通過。", "bridge_sections",
             ["在新檔或獨立練習場景新增 Mesh → Circle（圓環網格），不要選 Curve。按 F9，把 Vertices（頂點數）設為 8、Fill Type（填充）設 Nothing（不填充）。半徑 1 可以沿用。",
              "在同一物件 Tab 進 Edit Mode，選整圈。Shift + D → Z → 2 → Enter，再 S → 0.65 → Enter。兩輪廓分離，不要把任何一圈填成面；用 Top 看兩圈都是八個等間距的點。",
              "現在按檢查記錄兩圈。這一步先練截面等點數、軸向與位置，不要 Bridge。"],
             ["Mesh Circle", "兩圈同點數", "Z 方向先拉開"],
             ["如果第二圈被縮到一側，確認頂列 Pivot Point 不是 3D Cursor，先用 Median Point（中值點）。"]),
    exercise("用四邊面接起兩圈，檢查有沒有扭轉", "接管要保留兩端通口，側面走線應從一圈對應到另一圈同方向。", "bridge_strip",
             ["在編輯模式切邊選取（上排 2 或頂列邊圖示），A 選這個接管的兩圈。用 Edge（邊）→ Bridge Edge Loops（橋接環邊）；英文介面 F3 也可以搜 Bridge Edge Loops。",
              "按 F9 檢查 Twist（扭轉）先用 0，Merge（合併）不要勾，Number of Cuts 先 0。若對應不對，從側視追一條線看移到哪個角；調 Twist 直到最接近直連，而不是只看外框。",
              "Bridge 在兩圈之間加側壁；Merge 把點併在一起；Grid Fill 填的是開口內部。這題不要封端也不要合併。如果自己用四邊面逐段手接，合乎條件也能通過。",
              "正視看走線，轉到斜上方兩端都應能看進去。可留少量中間截面，只要接到相鄰截面、保持順直和原本端口。"],
             ["Edge → Bridge Edge Loops", "Twist 比對走線", "兩端不封口"],
             ["側面螺旋但大小沒變，通常是錯接一格。別刪掉整件，從 F9 改 Twist 或復原後重新橋接。",
              "多了一個端蓋：面選取模式只選該端，用 X → Only Faces（僅面），保留原來的端邊。"]),
)
LESSONS["bridge_duct"] = {
    "title":"第三十五課：橋接環邊與接管走線",
    "short":"橋接環邊與接管",
    "steps":BRIDGE_DUCT,
}


KNIFE_PANEL = (
    exercise("準備要刻導線的薄盒", "在頂面留一條斜折導線，隔開外殼上的兩塊區域；先保留完整薄盒。", "knife_panel",
             ["新檔或獨立練習場景新增 Cube，Tab 進編輯模式，A 全選，依序 S X 2、S Y 1.5、S Z 0.15，做約 4 × 3 × 0.30。",
              "到 Top（頂視，小鍵盤 7 或 View → Viewpoint → Top）。確認上下各一片、四側也有面；先按檢查記住原外框。"],
             ["Cube 做薄盒", "頂視準備", "先不切"],
             ["Loop Cut 適合沿四邊面繞一圈，Bisect 適合用直平面切過數個面。這次只想在一片頂面畫兩段折線，選 Knife。"]),
    exercise("用 Knife 只在頂面刻一條折線", "兩端吸到邊界，板內轉一次方向；底面與四側不多切。", "knife_seam",
             ["在編輯模式保持 Top（頂視）。按 K（或左側 Knife、Mesh → Knife Topology Tool）。留意底部的 Cut Through（切穿）是關閉；C 會切換，這題不要讓刀穿過看不見的底。",
              "左端：滑鼠靠近左側邊界的中間，按住 Shift 找到中點吸附，點一下。放開 Shift。折點：在頂面內，橫向約 45%、由下往上約 73% 的位置點一下。右端：在右側邊界由下往上約 25% 的位置，確認游標吸到原邊再點。",
              "按 Enter 確認。從頂視應是一條先向上再折向低右端的連續線；從下方看原底面未被切。檢查只認實際共用邊，不限定按鍵或建模方式。",
              "如果滑鼠不易精準，放大頂視，或將「端點容許差 %」從預設 10 稍微加大。這只容許端點上下位置差；端點還是必須在左右外邊。"],
             ["K → 左中點 → 面內轉折 → 右下四分之一", "Cut Through 關", "Enter 確認"],
             ["只點了薄盒外的一條游離邊不算切線；刀線必須分開兩片頂面。按 Esc 可取消未完成的切割；已確認用 Ctrl + Z 復原。",
              "不是每一段都有必要用 Knife。需要全周規律環切用 Loop Cut；希望連底或多個面的半平面截斷才用 Bisect 或開 Cut Through。"]),
)
LESSONS["knife_score_panel"] = {
    "title":"第三十六課：Knife 局部斜切與保留外殼",
    "short":"Knife 局部斜切",
    "steps":KNIFE_PANEL,
}


LESSONS["uv_shared_atlas"] = {
    "title":"第三十七課：多物件 UV 共用貼圖與密度",
    "short":"共用貼圖與密度",
    "steps":(
        exercise("準備大小不同的兩塊牌面", "做一塊 2 × 1 長牌面和一塊 1 × 1 方牌面，作為共用一張貼圖的模組。", "atlas_pair",
                 ["從兩個不同的 Plane 開始（Add → Mesh → Plane）；在編輯模式縮放各自網格，或在物件模式設好尺寸，再 Ctrl + A → Scale（套用縮放）。",
                  "平面預設是 2 × 2。長牌面在編輯模式用 S Y 0.5；方牌面用 S 0.5。移開其中一塊，留成兩個物件，各一個四邊面。",
                  "回物件模式，Shift 同時選兩塊（不要選相機或其他物件），檢查記住對象。"],
                 ["兩個獨立 Plane", "3D 面積約 2：1", "同時選取"],
                 ["套用 Scale 不會改畫面形狀；可讓後續 UV 工具用正確面積。教練檢查的是世界空間的實際面積，不是 Scale 欄位數值。"]),
        exercise("讓兩塊使用同一張 0–1 貼圖", "使每世界單位有近似的像素數，再確認沒有跨物件重疊。", "atlas_shared",
                 ["切到 UV Editing（UV 編輯）工作區。確認兩塊都在同一個編輯模式：若只有一個，Tab 回物件模式，Shift 選齊再 Tab；3D 視窗 A 選全兩個面，U → Unwrap（展開）。",
                  "移到 UV Editor，A 選全部。先用 UV → Average Islands Scale（平均島縮放），再 UV → Pack Islands（排列島）。保留 Scale；用 Fraction（比例）模式，Margin 先試 0.01，再確認。不要把兩個物件分開排。",
                  "大牌面面積兩倍，UV 面積也應約兩倍，不是兩片都填滿一樣大的方格。此題以 1024² 為例，島間與外框都至少 4 px；正式專案的解析度、縮圖和濾波可能需要更多。",
                  "可用手動縮放、移動等做出合格結果；仍要用同一張棋盤格目視看兩塊的格子大小和拉伸。教練不檢查材質、UV 方向或匯出。"],
                 ["多物件 Edit", "Average Islands Scale", "一起 Pack Islands"],
                 ["UV Editor 只看到一塊？把滑鼠移回 3D 視窗，A 選兩個面，再回 UV Editor。若大牌面的方格看起來比較大，先確認兩塊都被選入同一次平均。"]),
    ),
}

LESSONS["radial_dial"] = {
    "title":"第三十八課：用 Empty 做錶盤徑向陣列",
    "short":"錶盤徑向陣列",
    "steps":(
        exercise("做一個偏離原點的梯形刻度", "讓刻度內側寬、外側窄，先做一塊；把物件原點留在錶盤中心。", "dial_marker",
                 ["新增 Plane（平面），保持物件旋轉 0、Scale 1。到頂視（小鍵盤 7 或 View → Viewpoint → Top），按 Tab 進編輯模式，先全選，S X 0.35、S Y 0.3。",
                  "切到頂點選取（鍵盤上排 1），只選 +X 側（頂視右側）兩點，用 S Y 0.45 讓外端變窄；Pivot 用 Median Point（中點）。",
                  "A 全選，G X 3：只把網格往外移，原點留著。Tab 回物件模式，選刻度本體，按檢查。尺寸不必跟範例完全相同。"],
                 ["頂視", "內端寬、外端窄", "Edit Mode 移網格"],
                 ["物件模式 G 會把原點也帶走；若位置錯，先復原，再進編輯模式移刻度。頂視的右邊是 +X；橘色原點要留在中心。"]),
        exercise("保留一個 Array，得到十二個朝外刻度", "以本體原點為圓心，每隔 30° 一格；不手動複製、不要套用修改器。", "dial_ring",
                 ["在物件模式只選刻度，Shift + S → Cursor to Selected（游標到選取項），把游標放到物件原點。Add → Empty → Plain Axes（空物件 → 純軸）；本體與 Empty 的 Location 應相同，兩者 Scale 1。",
                  "選回刻度本體。Properties（屬性）扳手 → Add Modifier → Generate（生成）→ Array（陣列）。Count 12，關 Relative Offset 和 Constant Offset；啟用 Object Offset，把物件欄設成 Empty；Merge 關。",
                  "選 Empty，在 3D 視窗 R Z 30（或在 N → Item 設 Rotation Z = 30°）。360° ÷ 12 = 30°；第 12 塊轉到 330°，和第 1 塊也差 30°，不要加第 13 塊。",
                  "回頂視，應看到 12 個窄端朝外的刻度，中間不黏也沒有缺口。選回刻度按檢查；順時針 −30° 也可，修改基礎梯形時十二個刻度應一起更新。"],
                 ["同原點", "Object Offset 指向 Empty", "12 × 30°"],
                 ["看起來疊成一塊？先看 Empty 的旋轉。變螺旋？核對兩者 Location、Empty Scale 和 Relative/Constant Offset。變成一串直線？常是 Relative Offset 沒關。",
                  "這堂不是 Screw 或 Spin。它會重複完整的獨立刻度，測的是保留一塊基礎網格及實際陣列結果。"]),
    ),
}

LESSONS["nodes_railing"] = {
    "title":"第三十九課：幾何節點模組欄杆與交錯高度",
    "short":"可調欄杆與交錯高度",
    "steps":(
        exercise("做出短、高輪流的六根欄柱", "用同一根柱子做出交錯高度，共用一條線上的點，保留可調節點。", "railing_first",
                 ["建議先練過「可調式方塊陣列」。開新的練習網格，在 Geometry Nodes 工作區按 New。Mesh Line 用 Offset 模式，起點 (0, 0, 0)；把它的 Mesh 接 Instance on Points 的 Points，再接 Group Output。",
                  "用 Cube 節點，Size (0.22, 0.22, 1.0)。接 Transform Geometry，Translation (0, 0, 0.5)，再接 Instance on Points 的 Instance。這讓柱底貼 Z=0，而不是往上下兩側加高。",
                  "把 Group Input 空白插口拉到 Mesh Line 的 Count。另一個空白插口拉到第一個 Combine XYZ 的 X，在節點群組介面把新輸入 X 改名為 Spacing（或「間距」）；Y/Z 都留 0，Vector 接 Mesh Line 的 Offset。Count 可命名 Count 或「數量」。",
                  "用 Index → Math（Floored Modulo／向下取整取餘數，除數 2）→ Math（Multiply Add／乘加，乘 0.5、加 1）→ 第二個 Combine XYZ 的 Z；其 X/Y 設 1，再接 Instance on Points 的 Scale。",
                  "扳手把 Count 設 6、Spacing 0.80。從前視看 6 根同底欄柱，左邊第一根是短柱；回物件模式選欄杆本體檢查。"],
                 ["Mesh Line → Points", "Index % 2", "Count 6 / Spacing 0.80"],
                 ["Index 從 0 起算：0 % 2 為 0，1 % 2 為 1。乘加後 Z 比例依序是 1、1.5；X/Y 一定維持 1。全部一樣高時，先看 Index 是否接到餘數節點的第一個輸入。"]),
        exercise("只改兩個參數，觀察密度與跨度", "相同的節點群組調成九根、間距 0.60；不改線、不套用修改器。", "railing_second",
                 ["選同一件欄杆，到 Properties 扳手，只把 Count 改成 9、Spacing 改成 0.60。不用重新接線，奇偶規則應自行作用在新增的柱。",
                  "Count 決定根數；Spacing 是兩根中心距，不是縫寬。首尾中心跨度 = (Count − 1) × Spacing，因此第一步是 4.00，第二步是 4.80。想固定跨度，應用跨度 ÷ (Count − 1) 反算間距。",
                  "保持欄柱底部共平面、首根和第九根皆為短柱。可用其他節點做出同樣結果，但仍要留著同一個群組和兩個可調輸入；教練只讀，不會替你改值。"],
                 ["Count 9", "Spacing 0.60", "首尾中心跨度 4.80"],
                 ["不要把 Count × Spacing 當作總跨度。若要量外緣到外緣，再加一個柱寬；真實工程的承重或安全不在此建模練習的驗收內。"]),
    ),
}

LESSONS["paired_panel"] = {
    "title":"第四十課：雙孔面板與修改器順序",
    "short":"雙孔面板：先切再倒角",
    "steps":(
        exercise("留兩個可調的貫穿孔", "做一塊仍能調孔位的板，而不是把兩個孔直接烘焙到原網格。", "pair_cut",
                 ["建議完成「差集通孔面板」後再做。新增未旋轉的立方體置中；在編輯模式全選，S X 2、S Z 0.15，得到 4 × 2 × 0.30，物件 Scale 維持 1。",
                  "做兩個 32 邊圓柱，半徑約 0.32，軸向 Z，中心相對板原點分別是 X −0.90、+0.90、Y 0。若用預設圓柱，在編輯模式全選後 S X 0.32、S Y 0.32，Z 不動就足夠穿過板。",
                  "選面板，到屬性扳手 → Add Modifier → Generate → Boolean。Difference（差集）、Exact（精確），Object 各指定一個圓柱；兩個 Boolean 都保留不套用。也可用一個專用刀具集合做差集。",
                  "在 Outliner 隱藏兩個刀具的眼睛（不要刪除）。確認從正上、正下都看得穿，選面板按檢查。"],
                 ["2 個刀具", "Boolean／Difference", "保留可編輯"],
                 ["只挖出凹坑不是通孔；從側視看，圓柱必須同時超過面板上、下兩面。若做成集合，面板不要放入刀具集合。"]),
        exercise("比較倒角放在差集前後", "先切出的孔緣，才能和外緣一起接到最後的斜面。", "pair_rims",
                 ["選擇面板，屬性扳手 → Add Modifier → Generate → Bevel（倒角）。Edges；Width Type 選 Offset，Amount 先試 0.045、Segments 1、Limit Method：Angle 約 30°。",
                  "把 Bevel 拖到所有 Boolean 的下方。修改器由上往下：差集先生成新的孔緣，倒角才有新稜可處理。從斜上和斜下看孔口及面板外沿。",
                  "想比較可暫移 Bevel 到 Boolean 上方再檢查：外邊可以有斜面，新切的孔口通常仍銳利。最後把 Bevel 拖回下方，按完成；保留刀具與兩種修改器。"],
                 ["Boolean 在上", "Bevel 在下", "Offset 約 0.045"],
                 ["Amount 太小就看不到斜面；太寬會吃掉薄板。不要把倒角套用，也不要用平滑著色假裝有斜面；教練真的量了孔緣和外緣。高光仍與材質、光線和觀看角度有關。"]),
    ),
}

LESSONS["elbow_sleeve"] = {
    "title":"第四十一課：手肘袖管與彎曲拓樸",
    "short":"手肘袖管與彎曲",
    "steps":(
        exercise("準備一支中間有支撐環的袖管", "讓角色接近關節的區域比兩端有更多短四邊面。兩端先開口，不做手臂或骨架。", "elbow_base",
                 ["新增 Mesh → Circle（網格圓環，不是 Curve）；在上一步操作面板（F9）設 Vertices 8、Radius 0.25、Fill Type Nothing。保持物件旋轉 0、Scale 1，原點在中心。",
                  "進編輯模式，把圓環網格 G Z −1.5。接著每次只讓新環保持選取，用 E 擠出、沿 Z 移動，距離依序 0.70、0.45、0.35、0.35、0.45、0.70。側視會看到 7 個環，Z 約 −1.5、−0.8、−0.35、0、+0.35、+0.8、+1.5。",
                  "兩端不要填面。全選後 Shift + N；若整個開口袖管朝內，可 Alt + N → Flip 翻到朝外。回物件模式按檢查。也可用上下端環加環切，只要中間有一圈、兩邊有近環且外殼用連續四邊面。"],
                 ["8 點圓環", "編輯模式沿 Z 擠出", "中央有短面"],
                 ["只用兩個端環時，中間只有一排長面，沒有中間點可以彎；多加中間環可讓轉角攤開。不要只在兩端加密。"]),
        exercise("用非破壞 Bend 檢查內外側", "讓袖管形成看得出的肘彎，而不是尖折；內側會縮短，但不壓到疊合。", "elbow_bent",
                 ["選袖管，右側扳手 → Add Modifier → Deform（變形）→ Simple Deform（簡易變形）。選 Bend（彎曲），Axis X、Angle 65°，Limits 初試 Lower 0.16、Upper 0.84（可能顯示為百分比）。Origin 先留空。",
                  "從右側看 Y–Z 平面（小鍵盤 3 或 View → Viewpoint → Right）。輪廓應在中段平順轉彎。X 讓沿本體 Z 的管子在 Y–Z 平面彎，若改 Axis Y，改從前或後方看另一個彎曲平面。",
                  "先暫關修改器的螢幕圖示，對照原本環距，再開回去。可在另一個棄用副本溶解中間環做比較，不要改掉要驗收的版本。教練量實際中心線轉角和縱向邊長，並不把建模練習當作動畫或骨架驗收。"],
                 ["Simple Deform → Bend", "Axis X、65°", "Limits 0.16–0.84"],
                 ["內側有一點變短正常；若疊在一起，先減小角度、加寬彎曲範圍，或減小袖管半徑。加環並不能單獨解決過度擠壓。",
                  "中段多幾環能分散彎曲，但每處都加密會讓角色變重又難調；等練骨架和權重時，仍要針對多個姿勢測試。"]),
    ),
}

LESSONS["collection_reuse"] = {
    "title":"第四十二課：跨檔重用集合，Append 與 Link",
    "short":"跨檔重用：Append／Link",
    "steps":(
        exercise("在另一份檔附加一組可編輯零件", "用自己做的兩件練習集合，確認 Append 是本機獨立副本。", "reuse_append",
                 ["先用空白練習檔做兩個簡單網格，例如矮底座加高支柱。零件在空間可辨認且不完全重疊，不要讓相機、燈光或第三件留在要匯入的集合。選兩件按 M → New Collection，命名例如 Reuse Parts。",
                  "把來源存成新練習檔 Parts.blend。另開乾淨檔，存成同資料夾但不同名稱 Layout.blend，別覆蓋原件。老師或客戶專案不必拿來試。",
                  "在 Layout 裡 File → Append（附加），進 Parts.blend → Collection → Reuse Parts。可關掉 Instance Collections，讓兩件可直接選取；保留預設的 Reuse Data／重用本機資料。只選匯入的任一零件（或它的集合實例）後檢查。"],
                 ["Parts.blend", "Layout.blend", "File → Append → Collection"],
                 ["Append 進來的物件和網格可單獨編輯，不會回寫來源。先別把集合改成 Override，也不要只匯入一個 Object。"]),
        exercise("連結同一集合，保留相對路徑", "對照一份本機副本與一份外部引用，知道搬動專案時要一起帶什麼。", "reuse_link",
                 ["留在 Layout，File → Link（連結），同樣進 Parts.blend → Collection → Reuse Parts。開 Relative Path（相對路徑），也可開 Instance Collections，讓它顯示為一個可移動的集合實例。",
                  "選新連結的集合實例 Empty（或直接匯入的任一連結零件），不要選剛才 Append 的本機版。若兩份重疊，可暫時只移動 Linked 實例的 Empty，看清楚哪份是哪份；移動 Empty 不會改來源網格。",
                  "按檢查。要搬專案，把 Layout 和 Parts 一起搬，保留彼此資料夾位置。相對路徑不是打包；如果只搬 Layout，重新開檔可能缺來源。",
                  "Linked 資料由來源 .blend 管理；修改來源後儲存並在目標檔重開或重新載入才看得到更新，並非兩個視窗即時同步。Append 的本機副本不會自動變。"],
                 ["File → Link → Collection", "Relative Path", "來源檔一起帶"],
                 ["若已用絕對路徑，可在這兩份練習檔使用 File → External Data → Make Paths Relative，或重 Link 時開相對路徑。教練不會掃描、開啟或替你存任何檔案。"]),
    ),
}

LESSONS["texture_handoff"] = {
    "title":"第四十三課：UV 標牌與可攜 PNG 交件",
    "short":"UV 標牌與打包貼圖",
    "steps":(
        exercise("讓標牌真正讀取一張外部 PNG", "連到面實際使用的材質，確認圖片是靠 UV 放在標牌上。", "texture_source",
                 ["另開練習檔，做一片帶 UV 的平面或小標牌；預設 Mesh → Plane 已有 UV，也可在編輯模式全選後 U → Unwrap。用自己的單張小 PNG，例如含文字或不對稱色塊，避免不容易看出方向的純色圖。",
                  "選標牌，到 Shading 工作區按 New。加入 Image Texture，用 Open 選 PNG；把 Color 接到 Principled BSDF 的 Base Color，Principled 接到目前 Material Output 的 Surface。",
                  "Image Texture 的 Vector 不接線時會用網格的預設渲染 UV；也可接 Texture Coordinate 的 UV，或用 UV Map 明確選一張。不要接 Generated 或 Object。切 Material Preview 看得到圖，再回物件模式選標牌按檢查。"],
                 ["Image Texture → Base Color", "UV", "Material Preview"],
                 ["拖 PNG 進工作區只會建立或載入節點，不代表材質正在使用。要追到真正的 Surface，也要確認材質有指派到標牌上。"]),
        exercise("把材質使用的 PNG 內嵌進 .blend", "讓接收者就算沒有原本的 PNG 資料夾，也能從這份存過的 .blend 開到貼圖。", "texture_packed",
                 ["在 Image Editor 的圖片清單選同一張 PNG，選 Image → Pack（影像 → 打包）。只打包本圖即可；File → External Data → Pack Resources 會影響本檔所有可打包資料，此練習不必用到。",
                  "選回標牌按完成檢查：教練確認材質讀到的那張 PNG 確實有內嵌內容，而不是另一張閒置的圖片。只用相對路徑，原始 PNG 仍須一起帶，和打包不同。",
                  "自己另存新的交件 .blend，不覆蓋原本。可把這份交件副本放到只有它的資料夾再重開檢查 Material Preview；不要刪除原圖。這驗證的是 Blender 交件，不等於 FBX 或 glTF 已包含貼圖。"],
                 ["Image → Pack", "另存新的 .blend", "重開檢視"],
                 ["練習用單張 PNG、最大 4096² 與 8 MiB。教練不讀外部目錄或替你存檔，也不檢查材質外觀是否好看。"]),
    ),
}

LESSONS["grid_fill_cap"] = {
    "title":"第四十四課：Grid Fill 封出四邊面上蓋",
    "short":"Grid Fill 四邊面上蓋",
    "steps":(
        exercise("做出一個八點開口的淺盒", "先留下單一完整上緣，底面與外壁保留。", "grid_rim",
                 ["Add → Mesh → Plane 新增平面。進 Edit Mode 全選 S X 1.5，得到約 3 × 2。右鍵 → Subdivide（細分），Cuts 1，底面應成 2 × 2 格。",
                  "切到邊選取（鍵盤上排 2），Alt + A 取消選取；選 Select → Select All by Trait → Non-Manifold（非流形），可在 F3 搜尋同名。此時只有八條外邊界會選到。",
                  "E 再 Z，移動 0.30，從原邊界向上擠出八片外壁；保留底面、讓上方開口。新上緣仍選著，按檢查。若已封上方先復原封面。"],
                 ["平面細分一次", "選外邊界", "E Z 0.30"],
                 ["由斜上看，當前只有上緣是開口。如果整片底面一起被擠出，復原後改用邊選取，只選外圈。"]),
        exercise("直接用原上緣填出一片四邊面網格", "與 F 的單一 n-gon 對照，再讓格線沿四個角對齊。", "grid_cap",
                 ["確認只選上緣八邊。可以先按 F 看一片八邊面長什麼樣，然後 Ctrl + Z 回到開口。平坦、不變形的面有時適合 n-gon，但這題需要連續四邊面。",
                  "從 Face（面）→ Grid Fill（網格填補），或在 3D 視窗按 F3 搜尋 Grid Fill。F9 開啟「調整上一步」，Span（跨度）先用 2，Offset（偏移）微調直到兩條格線對齊矩形四角。",
                  "從頂視確認上蓋通常為 2 × 2；新面必須和原上緣共用頂點、沒有第二層浮蓋或尖長面。最後 A 全選、Shift + N 重算外側，再檢查。手動接成合理四邊面也可以。"],
                 ["Grid Fill", "Span 2、Offset 對齊", "Shift + N"],
                 ["Span 決定格線分配，Offset 轉動沿邊界的對應起點。Bridge Edge Loops 主要連兩圈；這裡只有一圈開口，所以用 Grid Fill。"]),
    ),
}

LESSONS["lod_rock"] = {
    "title":"第四十五課：遊戲石頭的 LOD 減面與輪廓比對",
    "short":"遊戲石頭 LOD 減面",
    "steps":(
        exercise("留下可編輯的高細節來源", "做一塊單純圓角石頭，先確認高細節版本的三角面數。", "lod_source",
                 ["在新的練習檔 Add → Mesh → Icosphere（多面球）。F9 把 Subdivisions 設 4（約 1,280 三角面）。到編輯模式把它拉成略扁的小石頭，例如 S X 1.25、S Y 0.85、S Z 0.72。可微調輪廓，但先不要挖洞或做突刺。",
                  "回物件模式選原件，按檢查。面數是網格的多邊面數；引擎最終以三角形繪製，一個四邊面通常是 2 個三角面。可從 Overlays → Statistics（統計）或 Modifier 結果核對。"],
                 ["Icosphere Subdivisions 4", "多邊面 ≠ 三角面", "保留可編輯原件"],
                 ["用預設比例可以先完成練習，不要求美術成品。這題是閉合的圓角小道具，不用角色或特殊高密度雕刻。"]),
        exercise("做獨立低細節版本，從多角度驗收", "大幅降低三角面，同時保留原來的尺寸與輪廓。只在副本減面。", "lod_reduced",
                 ["在物件模式選原件，Shift + D 複製（不要用 Alt + D），Esc 可取消移動，或沿 X 把副本移到旁邊。給原件和副本不同名字，避免交件弄反；教練不靠名稱判斷。",
                  "副本到右側扳手 → Add Modifier → Generate → Decimate（減面／簡化），選 Collapse。Ratio 先試 0.20，保留修改器別套用。原件不加這個減面。Ratio 是起點，不是驗收答案。",
                  "從頂、正、側三視角看輪廓；若掉了重要轉折或變成扁片，調高 Ratio 或重做局部。驗收允許合格獨立手工低模，不要求使用特定按鍵或固定比例。",
                  "選副本按檢查。教練會算實際三角面預算，並從兩份網格雙向取樣比對表面距離。這不驗收 UV、法線貼圖、材質接縫或引擎裡的 LOD 切換。"],
                 ["Shift + D 獨立副本", "Decimate → Collapse", "保留剪影"],
                 ["以本課 1,280 三角面原件為例，Ratio 0.20 大約是 256，但不要只看數字。若比例降得再低時仍維持剪影，可以通過；如果把副本縮小或弄破，不會通過。"]),
    ),
}

LESSONS["multires_plaque"] = {
    "title":"第四十六課：Multires 多級雕刻練習牌",
    "short":"Multires 多級雕刻",
    "steps":(
        exercise("保留低面底層，建立三個雕刻層級", "用一塊封閉淺牌練習；保留可編輯底層和獨立的顯示層級。", "multi_levels",
                 ["用新立方體，進編輯模式全選 S X 1.5、S Z 0.35，得到約 3 × 2 × 0.70。回物件模式，維持封閉四邊面和 Scale 1。",
                  "右側扳手 → Add Modifier → Generate → Multiresolution。按三次 Subdivide（一般平滑細分）建立三層；不要 Apply。",
                  "將 Level Viewport（視窗）和 Sculpt（雕刻）各設 1，Render（渲染）設 3，保留修改器渲染開關。Viewport 影響物件模式的顯示，Sculpt 影響雕刻密度，Render 是渲染使用的等級。選牌面按檢查，記錄現在的低階形狀。"],
                 ["三次 Subdivide", "Viewport 1 / Sculpt 1 / Render 3", "保留底層"],
                 ["這一步先不要雕刻；要比較粗形，需要留一個未雕刻的低階起點。"]),
        exercise("在第 1 層先雕出大形", "用低階做整體起伏，而不是第一筆就刻細紋。", "multi_coarse",
                 ["切到 Sculpt Mode，確認 Multires 的 Sculpt Level 是 1。從斜上觀察，用大畫筆 Grab（抓取）輕輕抬起一角，或用 Sculpt Draw（雕刻筆）在正面加一片廣而低的起伏。",
                  "保持淺牌形狀，不要整片拖走。回 Object Mode，確認 Viewport 仍是 1，選原物件檢查；教練量低階幾何有沒有真的變化。"],
                 ["Sculpt 1", "大畫筆、低強度", "回物件模式檢查"],
                 ["手感變重或細節太粗，先確認所處層級。一開始別用 Voxel Remesh：它會重新鋪網格，破壞既有 Multires 的頂點對應；若要重網格，放到另一個可丟棄副本先做。"]),
        exercise("切到第 3 層看細節，自己做一條小刻線", "保留粗形，學會何時提高顯示層級；細節筆畫另外目視驗收。", "multi_preview",
                 ["Sculpt 提到 3，在 Sculpt Mode 用小畫筆或 Crease（皺褶）在一角做短刻線；別再用整張牌大小的筆刷。沒有碰到畫面就先放大再刻。",
                  "回物件模式，Viewport 設 3、Sculpt 3、Render 3，按檢查。教練會驗收細分後真的有高階四邊面且底層仍在，不會把能顯示第 3 層誤認成有刻線。",
                  "自己來回切 Viewport 1 與 3：粗輪廓應還在，小刻線在 3 較清楚。檢查後可把 Viewport 降回 1 讓操作輕一些，但保留 Sculpt 與 Render 3。"],
                 ["Sculpt 3", "小筆刷刻線", "自己比較 Viewport 1 與 3"],
                 ["Blender 不提供可可靠驗證本課筆畫來源或細節品質的紀錄。教練只驗收低階形狀變化與高階幾何，最後的刻線需要你自己看。"]),
    ),
}

LESSONS["normal_bake_tile"] = {
    "title":"第四十七課：高模轉低模的切線法線烘焙",
    "short":"高轉低切線法線",
    "steps":(
        exercise("準備同位置的 UV 低模與高模浮雕", "保留兩件獨立網格；只有低模使用少量面，高模做淺起伏。", "normal_bake_pair",
                 ["在新練習檔新增預設 Plane 當低模（有一張可用 UV、面朝上）。物件模式 Shift + D，再按 Esc，確保複製品維持原位置，別用 Alt + D。給兩件易辨識的名稱，例如 Tile_Low、Tile_High。",
                  "只編輯高模：細分平面（右鍵 Subdivide，F9 的 Number of Cuts 試 10），在頂視選中央附近的點，用比例編輯（O）沿 Z 抬起約 0.18；調整影響半徑使外框保持原樣。也可手動整理成低矮浮雕。",
                  "回物件模式，先選高模，再 Shift 選低模為作用中（亮橘色）。兩張俯視應重合，高模像貼在低模上的淺浮雕。按檢查。"],
                 ["UV 低模", "Shift + D 獨立高模", "低模最後選"],
                 ["如果兩張重疊很難選，從 Outliner 選物件或暫時用局部視圖做高模；正式烘焙前確定兩件都參與。"]),
        exercise("手動烘焙，再用 Non-Color 切線法線圖", "用 Cycles 烘焙高模方向，再讓低模的實際材質讀取法線圖。", "normal_bake_wired",
                 ["給低模一個 Principled BSDF 材質。新增 Image Texture 並按 New，尺寸 128 × 128（驗收 32–512）；Color Space 選 Non-Color，點選該 Image Texture 成為作用中節點。此時先不要把該貼圖接到材質輸出；烘焙後再接 Normal Map，避免循環參照。",
                  "Render Properties（渲染屬性）選 Cycles，Device 可用 CPU；Bake（烘焙）設 Type Normal、Space Tangent，開 Selected to Active。保持高模先選、低模最後選。Cage Extrusion 先試 0.35、Max Ray Distance 試 0.55；這是本練習尺寸的起點，不是通用值。確認作用中圖片再按 Bake。",
                  "將該 Image Texture 的 Color 接 Normal Map 的 Color，Normal Map 選 Tangent、Strength 1，Normal 輸出接目前 Principled BSDF 的 Normal。不要接到 Base Color；兩個節點要使用同一張低模 UV。選低模按檢查。",
                  "可暫時隱藏高模，以 Material Preview 轉動燈光或視角確認低模看得出起伏，並在 Image Editor 檢查射線漏點、接縫和外緣。要交件請手動 Pack 或儲存圖片再另存 .blend；不要做完就刪掉高模。"],
                 ["Cycles CPU", "Normal · Tangent · Selected to Active", "Non-Color → Normal Map"],
                 ["圖是一片平、邊緣缺塊或發黑？先確認高低模和作用中圖片，再小幅調 Cage Extrusion / Ray Distance。教練不會代烘焙，也不會從像素推斷來源或美感；漏點和接縫要自己實看。"]),
    ),
}

LESSONS["desktop_controller"] = {
    "title":"第四十八課：桌上控制器整合挑戰",
    "short":"桌上控制器與交件",
    "steps":(
        exercise("依設計需求做出外殼、圓旋鈕和方按鍵", "先自己試：為桌上小工具做一組控制器模型。看一眼能分出旋轉與按壓，不做真實電路。", "control_panel_build",
                 ["先想操作面從哪邊看。讓外殼貼在桌面附近，操作面朝 Blender 的 +Z；尺寸在 X 3.5–5.5、Y 2.1–3.4、Z 0.35–0.90。留一件封閉且可編輯的殼，形狀與做法自己選。",
                  "做兩個獨立控制件：圓形旋鈕與沿外殼軸的矩形按鍵（可做圓角）。各約 0.38–1.55 寬深，底貼近操作面，至少露出 0.12。留至少 0.12 的邊距及兩件間隙，避免互相穿插。",
                  "換頂視和側視看輪廓，把外殼最後選為作用中，三件一起選取並檢查。以上是設計目標，不是逐鍵照抄；可用自己的尺寸、輪廓細節、材質或小幅斜面。"],
                 ["外殼可編輯", "一圓一方", "兩件都看得見、碰不到彼此"],
                 ["試過再看範例：立方體加倒角，或從自己的矩形輪廓擠出後做斜面。不同做法都可以。",
                  "外殼上表面是操作面；若旋鈕看不見，先從側視比對它底部和上蓋的高度。用色彩強調用途是加分的目視項，不會影響幾何評分。"]),
        exercise("整理一個可以搬到另一個 .blend 的交件集合", "交付目標是一個具三件本地可編輯網格的 Blender 集合，不是自動匯出檔。", "control_panel_handoff",
                 ["只選外殼、旋鈕及按鍵，M → New Collection（新增集合），例如 Controller_Deliver。集合內只留這三件；燈光、相機、參考板和備份留在外面。",
                  "用本機獨立網格和簡單材質。倒角等可留修改器；不要依賴集合外的父物件、刀具或 Geometry Nodes。若用外部單張圖片，先手動 Pack，避免搬檔後遺失。外殼選作用中，再檢查。",
                  "自己另存交件 .blend，不覆蓋原檔。到另一個空白 .blend 用 File → Append 選這個集合；從斜上與側面確認輪廓、按鍵分辨度、材質及修改器仍正確。這次不驗收工程強度、實際按鍵功能或 GLB 渲染。"],
                 ["一個集合、三個網格", "不依賴外部物件", "另存後空檔 Append 自查"],
                 ["想保留其他過程物件，可以留在交件集合外，不需要刪除。教練只驗收這三件的結構與可攜準備，不會替你存檔或匯出。"]),
    ),
}

LESSONS["print_fit_coupon"] = {
    "title":"第四十九課：毫米公差與插銷驗配",
    "short":"列印小樣：插銷與裝配間隙",
    "steps":(
        exercise("做一組直孔與圓銷，量出真正的裝配間隙",
                 "小樣任務：做一塊可用手試插的孔板與直圓銷，理解名義直徑不等於實際最窄孔徑。", "print_fit_pair",
                 ["Scene Properties → Units：Unit System 選 Metric（公制），Length 可選 Millimeters。N → Item → Dimensions 直接輸入帶 mm 的尺寸；Unit Scale 不必改成某個固定值。",
                  "孔板本體可用 24 × 24 × 5 mm 的方塊，驗收平面尺寸 18–35 mm、厚 3–8 mm。新增 32 段以上的圓柱刀具，在局部 Z 沿板中心，直徑可先試 10.4 mm，高度要穿過整板。孔板加 Boolean（布林）→ Difference（差集），指定圓柱；做完先隱藏刀具，不要把刀具當插銷。也可從環形剖面擠出孔板，只要是連成單一封閉網格的真通孔。",
                  "另做獨立插銷，名義 Ø 10.0 mm（接受 9.7–10.3）、比板至少長 2 mm 且不超過 18 mm。兩件可分開擺，小導角可保留；兩件各以物件局部 Z 為插合軸。",
                  "物件模式先選插銷、再 Shift 選孔板，讓孔板為作用中（亮橘色）。讀檢查結果：孔徑減插銷直徑是總間隙；同心時再除以二才是單側。例如 10.40 − 10.00 = 0.40 mm，單側約 0.20 mm。本題只驗收 0.12–0.85 mm 的數位總間隙。",
                  "自己在切片預覽從兩面檢查開孔與支撐。用實際設備印這一小樣，清理後量測，輕試插、不強壓，記下哪個方向與尺寸能順利裝配。不同機器、材料、列印方向會改變實際配合，這不是通用公差。"],
                 ["Metric：輸入 mm", "Boolean Difference 或直接做環形剖面", "間隙 = 孔 − 銷；單側再除以二"],
                 ["數字太緊，先找是否有盲孔、孔壁凸片或偏心，而不是只放大其中一個入口。教練不移動、匯出或列印兩件，只做局部 Z 同心直插的保守數位量測。"]),
    ),
}

LESSONS["nodes_scatter"] = {
    "title":"第五十課：讓幾何節點沿曲面法線散布",
    "short":"幾何節點：曲面散布與法線",
    "steps":(
        exercise("讓立體記號貼著弧面並沿外法線站立",
                 "練習做一件帶凸起記號的小型展示模型。記號應像貼著曲面長出來，不是整排朝世界 Z。", "scatter_first",
                 ["新增預設 UV Sphere 或有明顯曲度的小型底件；建議局部 X/Y/Z 尺寸 1.5–8 左右。進 Geometry Nodes 工作區，選底件並新增一個節點群組，保留修改器不要套用。",
                  "Group Input 的 Geometry → Distribute Points on Faces（在面上散布點，Random）→ Instance on Points 的 Points。把 Distribute 的 Rotation 也接到 Instance on Points 的 Rotation；這會把記號的局部 +Z 對準該處曲面外法線。進階可用 Normal → Align Rotation to Vector，Axis 選 Z。",
                  "用 Geometry Nodes 的 Cube 做記號（Size .10 × .10 × .28），再串 Transform Geometry，Translation Z +.14。這樣底在局部 Z=0，上端朝 +Z。把它接到 Instance 插槽。最後用 Join Geometry 合併原曲面和實例，接回 Group Output，方便比較兩件的貼合。",
                  "把 Distribute 的 Density 與 Seed 各拖線到 Group Input 的空白插槽，使它們在扳手的修改器欄位可調。預設球可從 Density 4 試起；本題要有 12–180 顆。轉動視角看不同方向，用物件模式選底件檢查。"],
                 ["實例底 Z=0／長軸 +Z", "Rotation 接到 Rotation", "可調 Density、Seed"],
                 ["記號都朝天？檢查 Rotation 是否連接。記號一半埋在球內？先把記號底調到局部 Z=0，別整批把散布點抬高。"]),
        exercise("只換 Seed，觀察同密度的不同排列",
                 "Density 主要影響整體數量，Seed 改變隨機排列；固定密度換種子，不保證顆數完全相同。", "scatter_seed",
                 ["不移動底件、不更改節點群組。到 Modifiers（扳手），保持第一步確認的 Density，只把 Seed 換成另一個值，例如 0 改 17。",
                  "轉動到同一個視角比較，記號應換位置但仍貼住曲面朝外。回到同一物件按檢查。之後可自行試 Density 2、4、8 比較數量，再換回想保留的外觀。",
                  "自己看有沒有明顯互相擠疊或視覺空洞；Random 有時會局部成團，可試 Poisson Disk 控制最小間距。本課核對實例位置、朝向及新排列，不用固定某個種子判最好看。"],
                 ["改 Seed 不改 Density", "同一件曲面與節點群組", "保留實例，不 Realize"],
                 ["如果數字改了但位置不變，確認扳手的 Seed 真的連到散布節點，而不是一個無關輸入。"]),
    ),
}

LESSONS["curve_trim"] = {
    "title":"第五十一課：曲線裝飾條的漸細與滾轉",
    "short":"曲線裝飾條：Radius 與 Tilt",
    "steps":(
        exercise("用控制點調半徑與傾斜，不要縮放整支裝飾條",
                 "做一段可編輯的小裝飾條。沿同一條路徑，截面從粗變細，並逐段滾轉。用窄長或不對稱輪廓，才看得出截面的轉向。", "trim_taper_roll",
                 ["用一條開放的 3D Bézier 做路徑，編輯模式做三點，局部 XY 平面從左往右，例如 (-3,0,0)、(0,0.8,0)、(3,0,0)。全選點，V → Automatic（自動握柄）。不要讓路徑回折。這題只量局部平面路徑，物件擺到場景其他位置沒關係。",
                  "另做一個閉合的 2D Curve 截面，例如窄長矩形（寬 0.65、高 0.24）或低扁三角形，中心靠局部原點，別用圓。可由 Bézier Circle 開始，把四點調成長方形並用 V → Vector（向量握柄）；保留閉合。物件縮放可以先維持 1，以免截面難預測。",
                  "選路徑，Object Data Properties（曲線資料）→ Geometry → Bevel 選 Object，再指定截面。只在路徑的 Edit Mode 選中點和末端，Alt+S 改控制點 Radius。初始值 1 時，中點可試 0.72、末端 0.46。若已改過，用 N → Item 的 Radius 輸入目標值，別再乘一次。",
                  "仍在路徑編輯模式，Ctrl+T 調 Tilt；起點 0°、中點 +45°、末端 +90°，整體負方向也可。N → Item 可用數字確認 Tilt。從斜上及側面看截面的窄面是否逐段轉向；Tab 回物件模式選路徑按檢查。"],
                 ["Alt+S：控制點 Radius", "Ctrl+T：控制點 Tilt", "Bevel Object 保留獨立輪廓"],
                 ["只看到整條跟著旋轉？你可能在物件模式旋轉了路徑。只看見粗細變化沒有滾轉？先改用窄長截面，再確認各點的 Tilt 不一樣。"]),
    ),
}

LESSONS["focused_lid_rim"] = {
    "title":"第五十二課：用權重只倒角蓋子的上緣",
    "short":"局部倒角：上緣與接合面",
    "steps":(
        exercise("只讓上緣吃光，保留下緣的接合平面",
                 "做一塊小型收納盒蓋的外形樣板。上緣倒角能接到亮邊，下緣仍保持平、直、方。這不是要求整件一起變圓。", "focused_lid_rim",
                 ["做一塊矩形實心樣板，局部 X 約 4、Y 約 3、Z 約 0.70。確認上表面朝局部 +Z。物件模式 Ctrl+A → Scale（套用縮放）：尺寸不變，Scale 回到 1。也可直接在編輯模式縮放。",
                  "Tab 到網格編輯模式，按主鍵盤 2 切邊選取，從斜上方選上表面外圍四條水平邊；不要一起選垂直邊或底邊。用視窗上方 Edge（邊）→ Bevel Weight（倒角權重），或把游標放在 3D 視窗按 F3 搜尋 Bevel Weight；不要選直接切網格的 Bevel Edges。拖到權重 1，或輸入 1 再 Enter。其他邊維持 0。",
                  "回物件模式，屬性扳手 → Add Modifier → Generate → Bevel。Affect 選 Edges；Limit Method 選 Weight，Amount 可先用 0.10、Segments 2–3，保留修改器。也可以在頂點選取模式將四個上方頂點指定到單獨的 Vertex Group（頂點群組），修改器用 Limit Method: Vertex Group。",
                  "從斜上、斜下各看一次：上面四邊有連續的亮邊，底部四邊和四角仍能貼平。選蓋子按檢查，別套用 Bevel。概念可用於接合外觀，但這題不保證真實組裝公差。"],
                 ["選上緣四邊", "Bevel Weight 或 Vertex Group", "保留修改器，底緣不削"],
                 ["如果底面也有亮邊，檢查是不是誤用 Angle 或把底邊權重也設成 1。只有一邊沒有效果時，切回邊選取看看那一邊的權重。"]),
    ),
}

LESSONS["retopo_vent"] = {
    "title":"第五十三課：沿彎曲通風口重作四邊面環線",
    "short":"孔口重拓樸：曲面環線",
    "steps":(
        exercise("用相同點數做內外環，留住通風口",
                 "重作一件微彎的通風口外圈。鎖住洞口輪廓，讓四邊面沿內外環一圈一圈流動，不要把中央補成平面。", "retopo_vent_ring",
                 ["先做參考：在世界原點新增半徑 2 的 UV Sphere，建議 Segments 48、Ring Count 24。從前／右正視，在 Edit Mode 開 X-Ray，刪掉最上端和下半部等頂點，只留約 Z 1.0–1.85 的上半球緯線環帶（至少數圈）。俯視要看到中央通孔，不要重填它。可把參考設 Wire 顯示方便對照。",
                  "另做低模：在原點附近做 16 點的未填面 Mesh Circle；兩路都可：複製成相同點數的內外環，再 Bridge Edge Loops，或從內環 Extrude 一圈圈擴大，保持四邊面。可用 12–32 點；點數相同能避免錯位。每圈半徑／Z 高度可從 0.77／1.85、1.34／1.48、1.73／1.00 試起，再按自己參考面的輪廓調。",
                  "從側視調各圈高度以貼弧面；或給低模加 Shrinkwrap，Target 指向參考，Wrap Method 選 Nearest Surface Point（最近表面點），Offset 可從 0.01 試起。別把孔蓋住，也別套用後刪掉原參考。",
                  "回物件模式，只選參考與低模，低模最後選。頂視確認孔通透，斜視檢查環線向前走、沒有繞反或漏接，再按檢查。教練抽樣貼合與連續性，不評外觀或每一處高光。"],
                 ["相同點數的內／外環", "Bridge 相鄰圈，不填洞", "側視看弧面；可用 Shrinkwrap"],
                 ["若正上方看起來對、卻被判離得太遠，從側視檢查 Z 高度與 Shrinkwrap Target。若四邊面扭折，打開線框看兩條環的點是否轉錯一格。"]),
    ),
}

LESSONS["compound_curve_badge"] = {
    "title":"第五十四課：2D 曲線的內外輪廓與中空徽章",
    "short":"2D 曲線填色：中空徽章",
    "steps":(
        exercise("不用布林或轉網格，做有真正通孔的曲線徽章",
                 "用一個 2D Curve 裡的兩條閉合輪廓，填出外框內的面，保留中央開口，再擠出厚度。", "compound_curve_badge",
                 ["新增 Bézier Circle 當外框。在 Object Data Properties（曲線資料）→ Shape 把 Dimensions 設 2D，Fill Mode 選 Both（兩側）。外框寬高各約 2.4–7，例如直徑 4；可保留圓形，也可做橢圓或圓角外形。",
                  "在同一物件的 Edit Mode，滑鼠指著外框按 L 選一圈，Shift+D 後 Esc，將複製的圈 S 縮小，例如 0.45。內外不要碰到。這是同一物件的兩條閉合曲線，不是兩個物件。若某圈是開的，單獨選它，再找 Toggle Cyclic（切換循環）。",
                  "練習讓內外方向相反：滑鼠指著內圈按 L（若外圈還選著，先取消選取），F3 → Switch Direction（切換方向），只翻內圈。此機制因填色方式而異：即使 Blender 同向時也正確挖孔，反向仍是清楚的內孔標記。教練會另外回報，真通孔不會因同向被判不存在。",
                  "曲線資料 → Geometry：Offset 保持 0（它推移 2D 輪廓，不增加厚度），Extrude 試 0.12（由中間往兩側出厚，總厚約 0.24），這題先不加 Bevel。從正上方與斜下方檢查前後被填色、中央都透得過去。Tab 回物件模式，保留 Curve 原件再檢查；若以後要做網格交件，先複製再轉換。"],
                 ["同一 2D 物件：兩條閉合輪廓", "Switch Direction 只翻內圈", "Offset 是平面偏移，Extrude 才是厚度"],
                 ["線看得到但沒有蓋面？先看兩圈是否閉合、Fill Mode 是否 Both。內孔塌掉時先把 Offset 還原 0，再檢查內外圈重疊與是否仍在同一 2D 物件。"]),
    ),
}

_WARMUP_ORDER = ("warmup_dimensions", "warmup_axes")
COURSE_ORDER = _WARMUP_ORDER + tuple(key for key in LESSONS if key not in _WARMUP_ORDER)
