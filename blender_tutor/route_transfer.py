"""Optional, independent route briefs. Not lessons, scoring, or progress."""

from dataclasses import dataclass

from bpy.props import BoolProperty, EnumProperty
from bpy.types import Operator

from .textlayout import wrap_tokens
from . import localization
from .english_feature_text import BRIEFS as EN_BRIEFS


@dataclass(frozen=True)
class Brief:
    name: str
    goal: str
    limits: str
    evidence: str
    compare: str


BRIEFS = {
    "BEGINNER": Brief(
        "同一座層架，換一個位置",
        "拿你原本的壁面層架。新的位置比原本窄 15%，要放的東西也換了。選一件仍可能放得下、但需要改開口或深度的小物，重新調整層架。",
        "保留原版。新外寬不超過原版的 85%，托板有厚度，後板與托板連續，新物品能從上方拿放。只做造型，不是承重或安裝設計。",
        "記原版、新版外寬與新物品尺寸，留同角度截圖一組。寫一句你先改了什麼、為什麼。",
        "從側面比對外形，再從頂部看取物空間。若外寬合格卻不好拿，可重新分配托板深度與開口；不能把影響取物的地方藏在取景外。",
    ),
    "GAME": Brief(
        "同一件道具，換到低效能場景",
        "保留一件自己做的低面數道具。新用途改為較遠處反覆擺放，要交一份輪廓仍易辨認、更省三角面的版本。",
        "讓可編輯原件保留。新版最多 500 個三角面，交付件仍需有同樣的比例、底部原點和可用的 UV（若原件本來已低於 500 面，盡量再省無用面，但不要為省面破壞輪廓）。",
        "記兩版三角面數、同視角的正／右視圖。若選 GLB 交付，重匯到新檔，再留比例和方向的比對圖；沒做就記未驗證。",
        "比較遠視剪影是否少了能辨認用途的形狀；近看再查 UV 和材質。比對原件與交件的尺寸和方向，不把 Blender 重開當成目標遊戲引擎驗收。",
    ),
    "PRINT": Brief(
        "同一根插銷，換一片孔板",
        "沿用同一根練習插銷。原孔板是較緊配合；現在做一片留更多活動縫的孔板，讓插銷完整穿過，同時保留原孔板作比較。",
        "新版孔與原本插銷的直徑差，比原組多 0.20 mm。保持穿入軸與孔深，檢查全段沒有窄點或阻塞。這是數字練習，不是通用的機器設定。",
        "記插銷直徑、兩版孔最窄處直徑、直徑差與每側間隙（mm）。若真有試印，另記實體結果；未印就保留未驗證。",
        "若中心對齊，直徑差多 0.20 mm 意味每側多 0.10 mm。要量整段最窄處，不只量孔口。數字合格不保證任何機器都能順利插配。",
    ),
    "PROCEDURAL": Brief(
        "同一組節點，換曲面和留空區",
        "保留原本的曲面標記，改給一張不同彎向的新支承表面，並讓中央的一條區域留白。標記仍要貼著新表面朝外。",
        "同一可編輯節點設定應能用低、高兩種密度，不必改圖重做；每次都要保持中央留白與標記方向。別把全部標記手移到新位置。",
        "留兩張同角度的低／高密度圖，圈出留白擋住的區域與兩個斜面標記。記兩種輸入、輸出數量及一次修正理由。",
        "改密度時，允許的區域數量要變，而留白區仍為零。側視檢查邊緣標記是否浮空或穿進表面，對比兩個斜面上的局部朝向。",
    ),
}

_ITEMS=tuple((key, brief.name, "") for key,brief in BRIEFS.items())


def draw_brief(layout, key, show_compare=False):
    brief=Brief(*EN_BRIEFS[key]) if isinstance(layout,localization.Layout) else BRIEFS[key]
    layout.label(text=brief.name,icon="FILE_TEXT")
    for label,text in (
        ("先自己試",brief.goal),("這次的限制",brief.limits),("可以自己留下的證據",brief.evidence),
    ):
        section=layout.box()
        section.label(text=label)
        for line in wrap_tokens(text,58):
            section.label(text=line)
    layout.label(text="可隨時開啟；不評分、不給 XP、也不讀你的作業。",icon="INFO")
    if show_compare:
        block=layout.box()
        block.label(text="目視／量測對照（由你自己確認）",icon="CHECKMARK")
        for line in wrap_tokens(brief.compare,58):
            block.label(text=line)
    return brief


class BT_OT_route_transfer(Operator):
    bl_idname="bt.route_transfer"
    bl_label="獨立任務卡"
    bl_description="閱讀新的設計需求，不會切換課程、改模型或記進度"

    route: EnumProperty(items=_ITEMS,options={"SKIP_SAVE"})
    show_compare: BoolProperty(name="試過再看自查對照", default=False,options={"SKIP_SAVE"})

    def invoke(self,context,event):
        self.show_compare=False
        return context.window_manager.invoke_popup(self,width=470)

    def draw(self,context):
        layout=localization.layout_for(self.layout,context)
        draw_brief(layout,self.route,self.show_compare)
        layout.prop(self,"show_compare",toggle=True,text="試過再看自查對照")

    def execute(self,context):
        return {"FINISHED"}
