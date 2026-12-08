"""Render translated coaching text without changing saved modelling state."""

from dataclasses import replace
from functools import lru_cache
import json
from pathlib import Path
import re

import bpy

LANGUAGES=(("ZH_HANT","繁體中文","完整的繁體中文課程"),
           ("EN","English (preview)","English starter lessons; Blender's language is unchanged"))
_ORDER=("warmup_dimensions","warmup_axes","table_basics","mesh_basics","crate")
_TOKEN=re.compile(r"\{(\d+)\}")
_CJK=re.compile(r"[\u3400-\u9fff]")


def preferences(context=None):
    preference=getattr(context or bpy.context,"preferences",None)
    addon=preference.addons.get(__package__) if preference else None
    return addon.preferences if addon else None


def english(context=None):
    return getattr(preferences(context) or preferences(),"coach_language","ZH_HANT")=="EN"


def draw_language(layout,context):
    if (prefs:=preferences(context) or preferences()) is not None:
        layout.prop(prefs,"coach_language",text="Language / 語言")


def preview_keys():
    lessons, names = lesson_catalogue()
    return tuple(key for key in _ORDER if key in lessons and key in names)


@lru_cache
def lesson_catalogue():
    try:
        from .english_lessons import LESSON_TEXT, NAMES
    except ModuleNotFoundError as exc:
        if exc.name!=__package__+".english_lessons":
            raise
        return {},{}
    from . import english_lessons_batch2, english_lessons_batch3, english_lessons_batch4
    text=dict(LESSON_TEXT); names=dict(NAMES)
    for batch in (english_lessons_batch2, english_lessons_batch3, english_lessons_batch4):
        if set(batch.LESSON_TEXT).intersection(text):
            raise ValueError("Overlapping English lesson batches")
        text.update(batch.LESSON_TEXT)
        names.update(batch.NAMES)
    return text,names


@lru_cache
def catalogue():
    entries={}
    for path in sorted(Path(__file__).parent.glob("english_*.json")):
        entries.update(json.loads(path.read_text(encoding="utf-8")))
    exact={}
    patterns=[]
    for source,target in entries.items():
        if not _TOKEN.search(source):
            exact[source]=target
            continue
        parts=re.split(r"(\{\d+\})",source)
        groups=set()
        chunks=[]
        for part in parts:
            m=_TOKEN.fullmatch(part)
            if m:
                key="n"+m[1]
                chunks.append(rf"(?P={key})" if key in groups else rf"(?P<{key}>.+?)")
                groups.add(key)
            else:
                chunks.append(re.escape(part))
        specificity=len(_TOKEN.sub("",source))
        patterns.append((specificity,re.compile("".join(chunks),re.DOTALL),target))
    return exact,sorted(patterns,key=lambda item:item[0],reverse=True)


def en(text):
    if not isinstance(text,str) or not _CJK.search(text):
        return text
    exact,patterns=catalogue()
    if text in exact:
        return exact[text]
    for _,pattern,target in patterns:
        if (match:=pattern.fullmatch(text)) is not None:
            return _TOKEN.sub(lambda m:match.group("n"+m[1]),target)
    return text


def tr(text,context=None):
    return en(text) if english(context) else text


class Layout:
    def __init__(self,native):
        object.__setattr__(self,"native",native)

    def __setattr__(self,name,value):
        setattr(self.native,name,value)

    def __getattr__(self,name):
        original=getattr(self.native,name)
        if name in {"row","box","column","split","grid_flow","column_flow"}:
            return lambda *a,**kw:Layout(original(*a,**kw))
        if not callable(original):
            return original
        def call(*args,**kw):
            if "text" in kw:
                kw["text"]=en(kw["text"])
            return original(*args,**kw)
        return call


def layout_for(layout,context):
    return Layout(layout) if english(context) else layout


TRACK_NAMES = {
    "WARM":"Modeling Warm-ups", "FOUND":"Modeling Basics", "REPAIR":"Mesh Repair and Mirror",
    "HARD":"Hard-Surface Modifiers", "PANEL":"Functional Parts and Handoff", "UV":"UVs and Texturing",
    "CURVE":"Curves and Arrays", "ORGANIC":"Organic Modeling and Retopology", "NODES":"Geometry Nodes",
    "SCULPT":"Sculpting Basics", "CAPSTONE":"Projects and Handoff", "OUTPUT":"Game and Print Delivery",
}
TRACK_CHIPS = dict(zip(TRACK_NAMES,("Warm-ups","Basics","Mesh Repair","Hard Surface","Parts & Files","UVs & Textures","Curves","Organic","Geometry Nodes","Sculpting","Projects","Game & Print")))
SCOPE_NAMES={"ALL":"All Lessons","TRACK":"By Track"}
FILTER_NAMES={"ALL":"All","NEW":"Not Started","DOING":"In Progress","DONE":"Completed",
              "VERIFIED":"Verified"}
GOAL_NAMES={"ALL":"All Lessons and Filters","BEGINNER":"Start from Scratch","GAME":"Game Props",
            "PRINT":"3D Print Samples","PROCEDURAL":"Procedural Patterns"}


def enum_choices(layout, owner, field, choices, width=2):
    col=layout.column(align=True)
    row=None
    for i,(value,label) in enumerate(choices.items()):
        if not i%width:
            row=col.row(align=True)
        row.prop_enum(owner,field,value,text=label)


def lesson_name(key,native,short=False,context=None):
    return lesson_catalogue()[1].get(key,(native,native))[int(short)] if english(context) else native


def display_step(scene,key,index,step,context=None):
    from . import table_units
    if not english(context):
        return table_units.display_step(scene,step)
    entries=lesson_catalogue()[0].get(key)
    if not entries or index>=len(entries):
        return None
    title,goal,instructions,shortcuts,hints=entries[index]
    unit=scene.unit_settings
    if key=="table_basics" and unit.system in {"METRIC","IMPERIAL"}:
        def length(value):
            return table_units.enterable_length(unit,value)
        def xyz(values):
            return ", ".join(f"{axis} {length(v)}" for axis,v in zip("XYZ",values))
        if step.validator=="tabletop":
            goal=f"Set Dimensions to {xyz((6,3.2,.30))}; set Location Z to {length(2.15)}."
            instructions=("In Object Mode open N → Item. Enter the values with their units under Dimensions and Location, not Scale.",
                          "The coach's checks use internal lengths. The lesson converts the numbers for this scene; do not change Unit Scale.",instructions[-1])
            shortcuts=("N → Item → Dimensions","Scale is a multiplier")
        elif step.validator=="first_leg":
            goal=f"Set Dimensions to {xyz((.35,.35,2))}. A new cube's Scale Z stays at 1."
            instructions=(f"In Object Mode add a cube. Enter the dimensions with units, then set Location to {xyz((2.6,1.2,1))}.",
                          "These are coordinates, not G move distances. If you changed the tabletop, aim for its actual corner.",
                          "Use the displayed units; do not change Unit Scale.")
            shortcuts=("N → Item → Dimensions / Location","Scale Z stays 1")
    return replace(step,title=title,goal=goal,instructions=instructions,shortcuts=shortcuts,hints=hints)


def feedback(state,step):
    if state.feedback_kind=="HINT" and 0<state.hint_level<=len(step.hints):
        return step.hints[state.hint_level-1]
    return en(state.feedback)
