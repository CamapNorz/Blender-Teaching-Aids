"""Native decoding plus on-demand schematic wiring; no Blender Image or Mesh datablocks."""
import importlib
import os
import sys
from pathlib import Path

import bpy

base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
props=importlib.import_module(base+".properties")
sc=bpy.context.scene

class LayoutLog:
    def __init__(self):
        self.labels=[]
        self.actions=[]
        self.fields=[]
    def box(self):
        return self
    def row(self,*args,**kw):
        return self
    def column(self,*args,**kw):
        return self
    def separator(self):
        pass
    def progress(self,**kw):
        pass
    def label(self,**kw):
        self.labels.append(kw["text"])
    def prop(self,obj,key,**kw):
        self.fields.append(key)
    def operator(self,key,**kw):
        info=NS(key=key,text=kw.get("text"))
        self.actions.append(info)
        return info


from types import SimpleNamespace as NS

ref=importlib.import_module(base+".visual_refs")
ui=importlib.import_module(base+".ui")
xp=importlib.import_module(base+".xp")


class ArtLog(LayoutLog):
    def __init__(self):
        super().__init__()
        self.drawn=[]

    def template_icon(self,**kwargs):
        self.drawn.append(kwargs)


def panel(lesson,index,expect,cls=ui.BT_PT_lesson):
    bpy.ops.bt.start_lesson(lesson_key=lesson)
    s=props.lesson_state(sc)
    s.step_index=index
    out=ArtLog()
    cls.draw(NS(layout=out),NS(scene=sc,region=NS(width=435)))
    actions=[a for a in out.actions if a.key=="bt.visual_reference"]
    if expect:
        assert len(actions)==1 and actions[0].card==expect
    else:
        assert not actions
    assert not out.drawn, "No previews drawn or loaded before click"
    return s


def snapshot():
    return (tuple(bpy.data.images.keys()),tuple(bpy.data.meshes.keys()),
            tuple(bpy.data.materials.keys()),sc.bt_active_lesson,
            tuple(props.lesson_state(sc).step_done),
            props.lesson_state(sc).step_index,props.lesson_state(sc).hint_level,
            xp.profile().points,tuple(bpy.context.active_object.location))


assert ref._PREVIEWS is None
assert panel("table_basics",0,None)
panel("table_basics",1,"TABLETOP")
panel("table_basics",2,"TABLETOP")
panel("mirror",2,"MIRROR_SEAM")
panel("mirror",3,"MIRROR_SEAM",cls=ui.BT_PT_quick_controls)
panel("mesh_basics",4,"CENTER_LOOP")
panel("reference_stand",0,"STAND_REFERENCE")
panel("reference_stand",1,"STAND_REFERENCE",cls=ui.BT_PT_quick_controls)
panel("topology_hinge",0,"HINGE_FLOW")
panel("topology_hinge",1,"HINGE_FLOW",cls=ui.BT_PT_quick_controls)
panel("figure_blockout",0,"FIGURE_BLOCKOUT")
panel("figure_blockout",1,"FIGURE_BLOCKOUT",cls=ui.BT_PT_quick_controls)
snap=snapshot()
called=[]
mock=NS(window_manager=NS(invoke_popup=lambda obj,width: called.append(width) or {"RUNNING_MODAL"}))
assert ref.BT_OT_visual_reference.invoke(NS(card="CENTER_LOOP"),mock,None)=={"RUNNING_MODAL"}
assert called==[415]
assert ref._PREVIEWS is None and snapshot()==snap
assert bpy.ops.bt.visual_reference(card="CENTER_LOOP")=={"FINISHED"}
assert snapshot()==snap

old=ref._icon
pics=set()
for key,card in ref.CARDS.items():
    picture=ref._preview(key)
    assert picture is not None and min(picture.image_size)>=128
    # Native preview decodes actual content. Different diagrams cannot alias.
    samples=tuple(picture.image_pixels[i] for i in range(0,len(picture.image_pixels),23))
    assert len(set(samples))>12
    pics.add(samples)
    assert ref._preview(key)==picture
    art=ArtLog()
    if not picture.icon_id: # Background has no GUI icon IDs; prove text fallback first.
        ref.draw_card(art,key)
        assert not art.drawn and "圖預覽目前不可用" in "".join(art.labels)
    # Verify the real UILayout function and parameters used when a foreground icon exists.
    template=bpy.types.UILayout.bl_rna.functions["template_icon"]
    assert {"icon_value","scale"}<=set(template.parameters.keys())
    try:
        ref._icon=lambda card_id:71 if card_id==key else 0
        art=ArtLog()
        ref.draw_card(art,key)
        assert art.drawn==[{"icon_value":71,"scale":12.0}]
        assert "不是 Blender 截圖" in "".join(art.labels) and "畫面上要看什麼？" in art.labels
    finally:
        ref._icon=old
assert len(pics)==6 and snapshot()==snap

# Absent packaged file fails closed, retaining guide text and scene state.
old_dir=ref._ASSET_DIR
try:
    ref._ASSET_DIR=old_dir/"does-not-exist"
    fallback=ArtLog()
    ref.draw_card(fallback,"TABLETOP")
    assert not fallback.drawn and "Dimensions" in "".join(fallback.labels)
    assert "圖預覽目前不可用" in "".join(fallback.labels)
finally:
    ref._ASSET_DIR=old_dir
    ref._UNAVAILABLE.clear()
assert snapshot()==snap
print("BLENDER_TUTOR_V0240_VISUAL_REFS_OK",bpy.app.version_string)
