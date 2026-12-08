"""Read-only contextual explanations for the checked Blender 5.3 menus."""

from dataclasses import dataclass
from textwrap import wrap

import bpy
from bpy.props import EnumProperty
from bpy.types import Operator
from . import localization
from .english_feature_text import TOPICS as EN_TOPICS


@dataclass(frozen=True)
class Topic:
    title: str
    mode: str
    brief: str
    shortcut: str
    menu: str
    recovery: str


TOPICS = {
    "SEARCH": Topic(
        "搜尋指令 / Menu Search", "先把滑鼠放進 3D 視窗，再確認物件／編輯模式。",
        "找不到指令時，先確認滑鼠在哪個編輯器、目前在哪個模式。",
        "F3 開啟選單搜尋；部分筆電的 F3 要加 Fn。",
        "上方主選單 Edit（編輯）→ Menu Search（選單搜尋）。",
        "若搜不到，回 3D 視窗、切到該步驟指定模式再搜尋。英文搜尋詞以英文介面為準；中文介面可用對應選單。"),
    "SELECT": Topic(
        "選點、邊、面 / Select Mode", "選中 Mesh 網格，Tab 進 Edit Mode（編輯模式）。",
        "上排 1／2／3 若只切視角，點 3D 視窗頂列左側的點／邊／面圖示。",
        "鍵盤上排 1／2／3 切換點／邊／面。不是數字小鍵盤。",
        "3D 視窗頂列左側、Edit Mode 旁的三個選取圖示。左起是 Vertex、Edge、Face（點／邊／面）。",
        "若 Emulate Numpad（模擬小鍵盤）開著，上排數字可能改為切視角；不用改偏好設定，直接點圖示。圖示只切換選取類型，不會幫你選到面。"),
    "VIEW": Topic(
        "沒有小鍵盤 / Viewpoint", "在 3D 視窗操作；物件與編輯模式都能切視角。",
        "3D 視窗左上「檢視 → 視點」→ 選方向（View → Viewpoint）。",
        "小鍵盤 1 正視、3 右視、7 頂視。上排數字在網格編輯時通常是選取模式。",
        "3D 視窗左上「檢視 → 視點 → 前／右／左／上」。英文是 View → Viewpoint → Front / Right / Left / Top。",
        "切視角不等於旋轉物件。如果做的是上視選頂面，仍要切面選取，再點上方那一面。"),
    "TRANSFORM": Topic(
        "移動、旋轉、縮放 / Transform", "先確認要變形的是整個物件，還是編輯模式選到的點／邊／面。",
        "像 S → Z → 0.5 這種是依序輸入，不是同時按下。",
        "G 移動、R 旋轉、S 縮放。開始後再按軸 X／Y／Z，輸入數字，Enter 確認。在 Global 時兩按同一軸（例如 G → X → X）切該物件的 Local 軸。",
        "Object（物件）或 Mesh（網格）→ Transform（變換）→ Move（移動）、Rotate（旋轉）、Scale（縮放）。物件精確數值也可用 N → Item。",
        "還沒確認時 Esc 取消；已確認再用 Ctrl + Z。若沿錯方向，先查頂列的 Transform Orientation（變換方向）是 Global 還是 Local。"),
    "LOOP": Topic(
        "環切與滑移 / Loop Cut and Slide", "須在 Mesh 的 Edit Mode，滑鼠靠近要穿過的邊。",
        "環切也可在編輯模式用 Edge（邊）→ Loop Cut and Slide。",
        "Ctrl + R 是先預覽環切。左鍵確認切線後才進入滑移；此時按右鍵只取消滑移，切線會留在中央。",
        "Edge（邊）→ Loop Cut and Slide（環切與滑移）；英文介面也可在 3D 視窗 F3 搜尋 Loop Cut and Slide。",
        "若還沒確認切線，用 Esc 取消預覽；若已切錯，用 Ctrl + Z 復原。要切水平環時，把滑鼠移近一條垂直邊。想切正視，可用「檢視 → 視點 → 前」（View → Viewpoint → Front）；不一定要在正視切。"),
    "NORMALS": Topic(
        "修復面朝向 / Normals", "Mesh 的 Edit Mode 中先選要修理的面；整件都要修用 A 全選。",
        "Shift + N 找不到時：Mesh（網格）→ Normals（法線）→ Recalculate Outside。",
        "Shift + N 重算朝外；Alt + N 開的是法線選單，不會替你選重算朝外。",
        "Mesh（網格）→ Normals（法線）→ Recalculate Outside（重算外側），或在英文介面 F3 搜相同名稱。",
        "先確認不是 Object Mode、不小心選到 Recalculate Inside，或只修了部分面。要看顏色是另一個功能：視圖疊層（Viewport Overlays）→ 幾何 → 面向（Face Orientation）。"),
    "UNDO": Topic(
        "取消或復原 / Cancel & Undo", "游標放在你剛操作的編輯器；文字欄位還在輸入時先結束輸入。",
        "還沒確認按 Esc；做完才發現錯，用 Ctrl + Z 或 Edit → Undo。",
        "Esc 取消正在進行的變換；Ctrl + Z 復原已確認的操作。",
        "上方主選單 Edit（編輯）→ Undo（復原）；不是教練的「上一步」或「重設教學」。",
        "教練的上一步和重設只改教學狀態，不會還原網格。若不知道是否已確認，先看 3D 視窗是否還顯示正在變換的數值。"),
}

# Only steps where a particular recovery is likely necessary. Other steps
# retain the same compact open-guide button with no extra recovery paragraph.
STEP_TOPICS = {
    "select_vertex":"SELECT", "select_edge":"SELECT", "select_face":"SELECT",
    "center_loop":"LOOP", "select_top":"VIEW", "mirror_open":"VIEW",
    "stand_footprint":"VIEW", "stand_silhouette":"VIEW",
    "retopo_grid":"VIEW", "sculpt_flatten":"VIEW", "sculpt_mask":"VIEW", "sculpt_notch":"VIEW",
    "tabletop":"TRANSFORM", "warm_object_scale":"TRANSFORM", "warm_axes_move":"TRANSFORM",
    "repair_flipped":"NORMALS", "repair_final":"NORMALS", "knob_shape":"NORMALS",
    "crate_recess":"UNDO", "crate_final":"NORMALS", "subdiv_support":"UNDO",
}
_ITEMS = tuple((key,item.title,item.mode) for key,item in TOPICS.items())


def topic_for(validator):
    return STEP_TOPICS.get(validator,"SEARCH")


def content(layout, context, topic):
    if localization.english(context):
        layout=localization.layout_for(layout,context)
        guide=Topic(*EN_TOPICS.get(topic,EN_TOPICS["SEARCH"]))
    else:
        guide=TOPICS.get(topic, TOPICS["SEARCH"])
    for title, body in (("先確認",guide.mode),("快捷鍵",guide.shortcut),
                        ("不用快捷鍵",guide.menu),("如果不行",guide.recovery)):
        box=layout.box()
        box.label(text=title)
        for line in wrap(body,width=34,break_long_words=True):
            box.label(text=line)
    if topic=="SELECT":
        prefs=getattr(context,"preferences",None)
        if getattr(getattr(prefs,"inputs",None),"use_emulate_numpad",False):
            layout.label(text="目前已開 Emulate Numpad；建議點選取圖示。",icon="INFO")


class BT_OT_shortcut_guide(Operator):
    bl_idname = "bt.shortcut_guide"
    bl_label = "快捷鍵與選單"
    bl_description = "查看操作的模式、選單路徑與不用小鍵盤的做法；不執行建模操作"

    topic: EnumProperty(name="主題",items=_ITEMS,default="SEARCH")

    def invoke(self,context,event):
        return context.window_manager.invoke_popup(self,width=415)

    def draw(self,context):
        if localization.english(context):
            localization.enum_choices(self.layout,self,"topic",{key:values[0] for key,values in EN_TOPICS.items()},1)
        else:
            self.layout.prop(self,"topic",text="主題")
        content(self.layout,context,self.topic)

    def execute(self,context):
        return {"FINISHED"}


def register():
    bpy.utils.register_class(BT_OT_shortcut_guide)


def unregister():
    bpy.utils.unregister_class(BT_OT_shortcut_guide)
