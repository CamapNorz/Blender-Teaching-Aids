"""Cross-course navigation: scene flags and local verified work stay separate."""

from dataclasses import dataclass
from textwrap import wrap

import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty, IntProperty
from bpy.types import Operator, Panel

from . import localization, route_transfer, xp
from .catalog import TRACKS, track_for
from .lessons import COURSE_ORDER, LESSONS
from .properties import lesson_id, lesson_state
from .textlayout import wrap_tokens

PANEL_ID="BT_PT_skill_map"
PAGE_SIZE=5
_LOCAL_NAMES={"NEW":"未練","DOING":"進行中","DONE":"已完成"}
_FOUNDATION=tuple((*TRACKS["WARM"][2],*TRACKS["FOUND"][2]))
ROUTE_PROP="bt_goal_route"
GOALS={
    "BEGINNER":("從零開始","從看懂尺寸和座標，到完成低多邊形桌子，再試做一件自己的層架。",
                ("warmup_dimensions","warmup_axes","table_basics","mesh_basics","mesh_repair","transfer_shelf")),
    "GAME":("遊戲可用道具","從乾淨網格、UV 到低面數副本，練習檢查可交付的即時道具。",
            ("mesh_basics","bevel_block","unwrap_carton","pack_checker","lod_rock","realtime_prop")),
    "PRINT":("3D 列印小樣","練公制、封閉網格與壁厚，最後做能實體試插的插銷和孔板。",
             ("warmup_dimensions","mesh_repair","solidify_tray","print_tray","print_fit_coupon")),
    "PROCEDURAL":("程序化排列","從曲線排列到可調幾何節點，做沿曲面法線重新散布的立體記號。",
                  ("curve_cable","curve_repeat","nodes_row","nodes_railing","nodes_scatter")),
}
_ROUTE_ITEMS=(("ALL","所有課程與篩選","保持原本的技能地圖與篩選"),)+tuple(
    (k,label,description) for k,(label,description,_) in GOALS.items())


@dataclass(frozen=True)
class Course:
    key: str
    local: str
    steps: int
    step_total: int
    verified: bool
    verified_steps: int
    eligible_steps: int

    @property
    def action(self):
        return {"NEW":"開始","DOING":"繼續","DONE":"複習"}[self.local]


@dataclass(frozen=True)
class Map:
    all_courses: tuple
    matches: tuple
    page: int
    pages: int
    resume: Course | None
    recommended: Course | None
    why_recommended: str
    profile_status: str
    ignore_filter: bool

    @property
    def visible(self):
        start=(self.page-1)*PAGE_SIZE
        return self.matches[start:start+PAGE_SIZE]


def _course(scene,key,stats=None):
    lesson=LESSONS[key]
    state=lesson_state(scene,key)
    size=len(lesson["steps"])
    steps=sum(bool(state.step_done[i]) for i in range(size))
    local="DONE" if state.completed else ("DOING" if state.started else "NEW")
    if stats is None:
        return Course(key,local,steps,size,False,0,0)
    keys=xp.required_keys(key)
    verified=(stats.status=="ok" and xp.lesson_id(key) in stats.keys and keys.issubset(stats.keys))
    measured=len(keys.intersection(stats.keys)) if stats.status=="ok" else 0
    return Course(key,local,steps,size,verified,measured,len(keys))


def build(scene,stats=None):
    if stats is None:
        stats=xp.profile()
    all_courses=tuple(_course(scene,key,stats) for key in COURSE_ORDER)
    by_key={c.key:c for c in all_courses}
    track=TRACKS[scene.bt_catalog_track][2]
    scoped=tuple(by_key[key] for key in track) if scene.bt_skill_scope=="TRACK" else all_courses
    ignored=scene.bt_skill_filter=="VERIFIED" and stats.status!="ok"
    find=scene.bt_skill_filter if not ignored else "ALL"
    if find=="VERIFIED":
        matches=tuple(c for c in scoped if c.verified)
    elif find=="ALL":
        matches=scoped
    else:
        matches=tuple(c for c in scoped if c.local==find)

    current=by_key[lesson_id(scene)]
    resume=(current if current.local=="DOING" else
            next((c for c in all_courses if c.local=="DOING"),None))
    primary=track if scene.bt_skill_scope=="TRACK" else _FOUNDATION
    ordered=tuple(dict.fromkeys((*primary, *track, *(c.key for c in scoped))))
    recommended=next((by_key[key] for key in ordered
                      if by_key[key].local=="NEW" and not by_key[key].verified),None)
    if recommended and scene.bt_skill_scope=="ALL" and recommended.key in _FOUNDATION:
        why="先補一堂尚未練過的基礎；也可直接選其他課。"
    elif recommended:
        why="依你瀏覽的路線找下一個尚未練習的技能；不需要解鎖。"
    else:
        why="這個範圍沒有新的推薦；可複習，或換一條路線。"
    pages=max(1,(len(matches)+PAGE_SIZE-1)//PAGE_SIZE)
    page=max(1,min(scene.bt_skill_page,pages))
    return Map(all_courses,matches,page,pages,resume,recommended,why,stats.status,ignored)


@dataclass(frozen=True)
class GoalView:
    title: str
    endpoint: str
    courses: tuple
    current: str

    @property
    def done(self):
        return sum(c.local=="DONE" for c in self.courses)

    @property
    def next_course(self):
        return next((c for c in self.courses if c.local!="DONE"),None)


def build_goal(scene,key):
    title,endpoint,keys=GOALS[key]
    return GoalView(title,endpoint,tuple(_course(scene,k) for k in keys),lesson_id(scene))


def _goal_labels(layout,text,icon="NONE",width=27):
    if isinstance(layout,localization.Layout): text=localization.en(text)
    for i,line in enumerate(wrap_tokens(text,width)):
        layout.label(text=line,icon=icon if i==0 else "NONE")


def _draw_goal(layout,view,popover=False):
    width=66 if popover else 27
    summary=layout.box()
    is_en=isinstance(layout,localization.Layout)
    route_title=localization.en(view.title) if is_en else view.title
    summary.label(text=f"{route_title} · 本場景 {view.done}/{len(view.courses)}",icon="BOOKMARKS")
    _goal_labels(summary,view.endpoint,width=width)
    _goal_labels(summary,"不用解鎖；只有點課名才切換。",width=width)
    nxt=view.next_course
    if nxt:
        _course_button(summary,nxt,("Next: "+localization.lesson_name(nxt.key,LESSONS[nxt.key]["short"],True)) if is_en else "下一步｜"+LESSONS[nxt.key]["short"])
        _goal_labels(summary,"依本場景找第一堂未完成的課，不看 XP。",width=width)
    else:
        _goal_labels(summary,"這條目標路線已完成，可以複習或選另一個目標。",icon="CHECKMARK",width=width)
    ordered=layout.box()
    for i,c in enumerate(view.courses,1):
        row=ordered.row(align=True)
        line=row.split(factor=.70) if popover else row
        name=localization.lesson_name(c.key,LESSONS[c.key]["short"],True) if is_en else LESSONS[c.key]["short"]
        op=line.operator("bt.start_lesson",text=f"{i}. {name}",
                        icon={"DONE":"CHECKMARK","DOING":"PLAY","NEW":"DOT"}[c.local])
        op.lesson_key=c.key
        note=f"{_LOCAL_NAMES[c.local]} {c.steps}/{c.step_total}"
        if view.current==c.key:
            note+=" · 目前課程"
        if popover:
            line.label(text=note)
        else:
            _goal_labels(ordered,note)


def _label(layout,text,width=29,icon="NONE"):
    if isinstance(layout,localization.Layout): text=localization.en(text)
    for index,line in enumerate(wrap(text,width=width,break_long_words=True) or [""]):
        layout.label(text=line,icon=icon if index==0 else "NONE")


def _course_button(layout, course, label=None):
    if isinstance(layout,localization.Layout):
        text=label or f"{localization.en(course.action)}: {localization.lesson_name(course.key,LESSONS[course.key]['short'],True)}"
    else:
        text=label or f"{course.action}：{LESSONS[course.key]['short']}"
    op=layout.operator("bt.start_lesson",text=text,icon="CHECKMARK" if course.verified else "PLAY")
    op.lesson_key=course.key


class BT_OT_skill_page(Operator):
    bl_idname="bt.skill_page"
    bl_label="切換技能地圖頁次"
    bl_description="只翻技能地圖，不開始或切換課程"

    direction: IntProperty(default=1,min=-1,max=1)

    def execute(self,context):
        view=build(context.scene)
        context.scene.bt_skill_page=max(1,min(view.pages,view.page+self.direction))
        return {"FINISHED"}


class BT_PT_skill_map(Panel):
    bl_idname=PANEL_ID
    bl_label="技能地圖 / Skill Map"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="建模教練 / Coach"
    bl_options={"DEFAULT_CLOSED"}
    bl_ui_units_x=27

    def draw(self,context):
        scene=context.scene
        layout=localization.layout_for(self.layout,context)
        is_en=localization.english(context)
        wm=getattr(context,"window_manager",None)
        if wm is not None:
            nav=layout.box()
            nav.label(text="目標導覽",icon="BOOKMARKS")
            if is_en:
                localization.enum_choices(nav,wm,ROUTE_PROP,localization.GOAL_NAMES)
            else:
                nav.prop(wm,ROUTE_PROP,text="我要學")
            route=getattr(wm,ROUTE_PROP,"ALL")
            if route in GOALS:
                nav.prop_enum(wm,ROUTE_PROP,"ALL",text="返回所有課程與篩選",icon="BACK")
                transfer=nav.operator("bt.route_transfer",text="獨立任務卡",icon="FILE_TEXT")
                transfer.route=route
                _draw_goal(layout,build_goal(scene,route),getattr(self,"is_popover",False))
                return
            _goal_labels(nav,"挑一個實作目標，或往下照原本的範圍和進度找課。",width=66 if getattr(self,"is_popover",False) else 27)
        view=build(scene)

        summary=layout.box()
        total=len(view.all_courses)
        done=sum(c.local=="DONE" for c in view.all_courses)
        summary.label(text=f"本場景完成 {done}/{total}")
        if view.profile_status=="ok":
            verified=sum(c.verified for c in view.all_courses)
            summary.label(text=f"本機完整實作驗證 {verified}/{total}",icon="CHECKMARK")
        else:
            state="已關閉" if view.profile_status=="disabled" else "目前無法讀取"
            summary.label(text=f"本機驗證 {state}；仍可照常選課。")
        _label(summary,"本場景進度與跨檔的本機驗證分開；XP／等級不限制選課。")

        choices=layout.box()
        if view.resume:
            course=view.resume
            _course_button(choices,course,("Resume: "+localization.lesson_name(course.key,LESSONS[course.key]["short"],True)) if is_en else "續練："+LESSONS[course.key]["short"])
            _label(choices,"續練取自這個場景的課程進度。")
        if view.recommended:
            course=view.recommended
            _course_button(choices,course,("Recommended: "+localization.lesson_name(course.key,LESSONS[course.key]["short"],True)) if is_en else "推薦："+LESSONS[course.key]["short"])
        _label(choices,view.why_recommended)

        filters=layout.box()
        if is_en:
            localization.enum_choices(filters,scene,"bt_skill_scope",localization.SCOPE_NAMES)
            if scene.bt_skill_scope=="TRACK":
                localization.enum_choices(filters,scene,"bt_catalog_track",localization.TRACK_CHIPS)
            localization.enum_choices(filters,scene,"bt_skill_filter",localization.FILTER_NAMES)
        else:
            filters.prop(scene,"bt_skill_scope",text="範圍")
            if scene.bt_skill_scope=="TRACK":
                filters.prop(scene,"bt_catalog_track",text="學習路線")
            filters.prop(scene,"bt_skill_filter",text="進度篩選")
        if view.ignore_filter:
            _label(filters,"本機驗證目前不適用；暫顯示全部狀態。")
        if not view.visible:
            _label(layout,"這個條件沒有課程，可以換範圍或篩選。")
        for c in view.visible:
            box=layout.box()
            _course_button(box,c)
            track=track_for(c.key)
            route=localization.TRACK_NAMES[track] if is_en else TRACKS[track][0]
            _label(box,f"{route}｜本場景：{_LOCAL_NAMES[c.local]} {c.steps}/{c.step_total}")
            if view.profile_status=="ok":
                if c.verified:
                    _label(box,"本機：完整實作已驗證",icon="CHECKMARK")
                elif c.verified_steps:
                    _label(box,f"本機：已驗證 {c.verified_steps}/{c.eligible_steps} 個計分步驟")
                elif c.local=="DONE":
                    _label(box,"本場景完成不等於本機驗證；可複習補記。")
        if view.pages>1:
            row=layout.row(align=True)
            prev=row.row(align=True)
            prev.enabled=view.page>1
            prev.operator("bt.skill_page",text="上頁",icon="TRIA_LEFT").direction=-1
            row.label(text=f"{view.page}/{view.pages} 頁")
            nxt=row.row(align=True)
            nxt.enabled=view.page<view.pages
            nxt.operator("bt.skill_page",text="下頁",icon="TRIA_RIGHT").direction=1


@persistent
def _on_load(_unused):
    for wm in bpy.data.window_managers:
        if getattr(wm,ROUTE_PROP,"ALL")!="ALL":
            setattr(wm,ROUTE_PROP,"ALL")


def register():
    setattr(bpy.types.WindowManager,ROUTE_PROP,EnumProperty(
        name="目標導覽",description="只切換瀏覽，不切換課程；進度以本場景為準",
        items=_ROUTE_ITEMS,default="ALL",options={"SKIP_SAVE"}))
    bpy.app.handlers.load_post.append(_on_load)
    bpy.utils.register_class(route_transfer.BT_OT_route_transfer)
    bpy.utils.register_class(BT_OT_skill_page)
    bpy.utils.register_class(BT_PT_skill_map)


def unregister():
    bpy.utils.unregister_class(BT_PT_skill_map)
    bpy.utils.unregister_class(BT_OT_skill_page)
    bpy.utils.unregister_class(route_transfer.BT_OT_route_transfer)
    bpy.app.handlers.load_post.remove(_on_load)
    delattr(bpy.types.WindowManager,ROUTE_PROP)
