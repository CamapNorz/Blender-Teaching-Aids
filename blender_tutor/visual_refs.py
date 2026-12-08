"""Bundled static diagrams loaded into Blender UI previews, not into .blend data."""

from dataclasses import dataclass
from pathlib import Path
from textwrap import wrap

import bpy
from bpy.props import EnumProperty
from bpy.types import Operator
from . import localization

try:
    from bpy.utils import previews
except ImportError:
    previews=None


@dataclass(frozen=True)
class Card:
    title: str
    filename: str
    what_to_look_for: tuple[str,...]
    compare: str


CARDS={
    "TABLETOP":Card("桌面：長、深、厚的位置","tabletop.png",(
        "圖上的 6、3.2、0.30 是 Dimensions（尺寸），不是 Scale（縮放倍率）。",
        "最短的 0.30 是上下表面間距；6 與 3.2 都沿著平面。",
    ),"這是教程的一組例子。從側視核對薄厚；套用 Scale 前後，桌面外形和 Dimensions 都要保留。"),
    "MIRROR_SEAM":Card("鏡射：原件半邊和接合中線","mirror_seam.png",(
        "正視圖中，綠色 SOURCE 是你做的 +X 半邊，虛線橘色 MIRROR 是修改器生成的另一半。",
        "中央 X=0 是接合處；先移除原件中線那片隔板，X 軸開啟、Merge（合併）保持開啟。",
    ),"圖上的虛線是示意，不是 Blender 選取顏色。從正視看中線是否有縫或內部隔板；修改器仍要保留。"),
    "CENTER_LOOP":Card("環切：位於立方體中段的一圈","center_loop.png",(
        "橘色是同一條水平環切：前側實線、背後以虛線表示。它不是四段獨立切線。",
        "從側面看，切線上下各約一半。四個側面各分成上下兩片，頂面與底面不切。",
    ),"角度與顏色只是示意。確認外形沒改，切線沒有斜掉或只出現在一個面上。"),
    "STAND_REFERENCE":Card("展示台：正視與右視","stand_reference.png",(
        "正視（X–Z）為寬 4、高 2 的矩形；虛線標前台頂 Z 1。高台在前台後面，所以整體外輪廓沒有階梯。",
        "右視（Y–Z）左側為前（−Y）、右側為後（+Y）。全深 3；階線在 Y 0，前頂 Z 1、後頂 Z 2。",
    ),"這是本課的尺寸標靶（1 格＝1 BU），不是指定做法。底部 Z 0；外框左右與前後各跨原點一半。"),
    "HINGE_FLOW":Card("折帶：只在中央保留規律的面","hinge_flow.png",(
        "頂視示意：X 橫向、Y 縱向。中央三條線在 X −1、0、+1，沿整片板的 Y 方向連續。",
        "外區的藍色區塊是靜態面。溶解外側多餘的線後，可以是長四邊面、三角或 n-gon，重點是外框仍完整。",
    ),"本課檢查平面的連接和局部流向；圖上畫四排只是例子，中央至少要有三排，左右在中線共用每段邊。"),
    "FIGURE_BLOCKOUT":Card("角色大形：正視配對、右視看前後","figure_blockout.png",(
        "正視可看清頭、身體、兩臂、兩腿的相對位置，中心線是左右比較的基準。兩腳接近同一高度。",
        "右視時左右成對部件可能互相重疊，這很正常。此時看頭有沒有向前太多，腿有沒有承在身體下。",
    ),"圖只示範站姿比例，不規定形狀、顏色、名稱或精確尺寸。轉回三分之四角度，看大形和空隙是否清楚。"),
}
STEP_CARDS={
    "tabletop":"TABLETOP",
    "tabletop_scale":"TABLETOP",
    "mirror_open":"MIRROR_SEAM",
    "mirror_live":"MIRROR_SEAM",
    "center_loop":"CENTER_LOOP",
    "stand_footprint":"STAND_REFERENCE",
    "stand_silhouette":"STAND_REFERENCE",
    "flow_outline":"HINGE_FLOW",
    "flow_hinge":"HINGE_FLOW",
    "figure_core":"FIGURE_BLOCKOUT",
    "figure_limbs":"FIGURE_BLOCKOUT",
}
_ITEMS=tuple((key,card.title,"只顯示結果示意") for key,card in CARDS.items())
_ASSET_DIR=Path(__file__).resolve().parent/"visual_refs"
_PREVIEWS=None
_UNAVAILABLE=set()


def for_step(validator):
    return STEP_CARDS.get(validator)


def _preview(key):
    global _PREVIEWS
    if key not in CARDS or previews is None or key in _UNAVAILABLE:
        return None
    file=_ASSET_DIR/CARDS[key].filename
    try:
        if not file.is_file():
            _UNAVAILABLE.add(key)
            return None
        if _PREVIEWS is None:
            _PREVIEWS=previews.new()
        pic=_PREVIEWS.get(key)
        if pic is None:
            pic=_PREVIEWS.load(key,str(file),"IMAGE")
        if min(pic.image_size)<64:
            _UNAVAILABLE.add(key)
            return None
        return pic
    except (OSError,RuntimeError,ValueError,KeyError):
        _UNAVAILABLE.add(key)
        return None


def _icon(key):
    img=_preview(key)
    return img.icon_id if img is not None else 0


def _label(layout,message,width=29):
    if isinstance(layout,localization.Layout): message=localization.en(message)
    for line in wrap(message,width=width,break_long_words=True):
        layout.label(text=line)


def draw_card(layout,key):
    card=CARDS[key]
    layout.label(text=card.title,icon="IMAGE_DATA")
    _label(layout,"示意圖，不是 Blender 截圖或固定解法。")
    icon=_icon(key)
    if icon:
        row=layout.row(align=True)
        row.alignment="CENTER"
        row.template_icon(icon_value=icon,scale=12.0)
    else:
        _label(layout,"圖預覽目前不可用；可以用下面的文字比對。")
    box=layout.box()
    box.label(text="畫面上要看什麼？")
    for item in card.what_to_look_for:
        _label(box,item)
    _label(layout,card.compare)


class BT_OT_visual_reference(Operator):
    bl_idname="bt.visual_reference"
    bl_label="看結果示意"
    bl_description="開啟原創參考圖；不替你建立、修改、匯入或檢查任何模型"

    card: EnumProperty(items=_ITEMS,default="TABLETOP")

    def invoke(self,context,event):
        return context.window_manager.invoke_popup(self,width=415)

    def draw(self,context):
        draw_card(localization.layout_for(self.layout,context),self.card)

    def execute(self,context):
        return {"FINISHED"}


def register():
    bpy.utils.register_class(BT_OT_visual_reference)


def unregister():
    global _PREVIEWS
    if _PREVIEWS is not None:
        previews.remove(_PREVIEWS)
        _PREVIEWS=None
    _UNAVAILABLE.clear()
    bpy.utils.unregister_class(BT_OT_visual_reference)
