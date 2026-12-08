"""Native Blender sidebar UI for the lesson catalogue."""

from __future__ import annotations

import bpy
from bpy.types import Panel

from .catalog import TRACKS, track_for
from .english_feature_text import SELF_CHECK as EN_SELF_CHECK, TOPICS as EN_SHORTCUTS
from .lessons import COURSE_ORDER, LESSONS, get_steps
from .properties import lesson_id, lesson_state, feedback_is_previous_success
from .textlayout import wrap_tokens
from . import assessment_guidance, cards, hint_locator, history_feedback, lesson_search, localization, mesh_health, modifier_help, practice_scene, shortcut_help, skill_map, table_units, viewport_tools, visual_refs, xp


def _wrapped_labels(layout, text: str, width: int = 34, icon: str = "NONE"):
    if isinstance(layout,localization.Layout): text=localization.en(text)
    lines = wrap_tokens(text, width*2)
    for index, line in enumerate(lines):
        layout.label(text=line, icon=icon if index == 0 else "NONE")


def _panel_wrap_width(context) -> int:
    return max(12, min(32, int(context.region.width / 14)))


def _feedback_icon(kind: str) -> str:
    return {
        "SUCCESS": "CHECKMARK",
        "ERROR": "ERROR",
        "HINT": "LIGHT",
        "INFO": "INFO",
    }.get(kind, "INFO")


def _hint_button(layout, state, step):
    row = layout.row(align=True)
    total = len(step.hints)
    more=state.hint_level < total
    visual=bool(total and hint_locator.target_for(step.validator))
    row.enabled=bool(more or visual)
    title = "範例／提示" if step.validator in assessment_guidance.CHOICE_STEPS else "提示"
    label=(f"{title} {state.hint_level + 1}/{total}" if more else
           ("再看圖示定位" if visual else ("已顯示全部提示" if total else "這一步沒有提示")))
    row.operator("bt.show_hint", text=label, icon="LIGHT")


def _has_current_failure(state):
    return state.inspection_step == state.step_index and bool(state.inspection_reason)


def _failure_lines(layout, text, columns):
    # Leave space for nested box borders and the left label inset; native
    # labels do not wrap and clip content silently when they overflow.
    if isinstance(layout,localization.Layout): text=localization.en(text)
    for line in wrap_tokens(text,columns):
        layout.label(text=line)


def _failure_details(layout, state, columns, internal_units=False):
    if internal_units:
        _failure_lines(layout,"以下是 Blender 內部長度；請依步驟給的單位輸入。",columns)
    _failure_lines(layout,state.inspection_reason,columns)
    if state.inspection_actual:
        _failure_lines(layout,("Measured: "+localization.en(state.inspection_actual)) if isinstance(layout,localization.Layout) else "量到："+state.inspection_actual,columns)
    if state.inspection_suggestion:
        _failure_lines(layout,("Try first: "+localization.en(state.inspection_suggestion)) if isinstance(layout,localization.Layout) else "先改："+state.inspection_suggestion,columns)
    _failure_lines(layout,"修改後再檢查；數值不會自動刷新。",columns)


class BT_OT_read_check_details(bpy.types.Operator):
    bl_idname="bt.read_check_details"
    bl_label="完整檢查結果"
    bl_description="用較寬的視窗閱讀本步檢查結果；不重新檢查或修改模型"

    @classmethod
    def poll(cls,context):
        return (context.scene is not None and not history_feedback.current(context.scene)
                and _has_current_failure(lesson_state(context.scene)))

    def invoke(self,context,event):
        return context.window_manager.invoke_popup(self,width=480)

    def draw(self,context):
        state=lesson_state(context.scene)
        root=localization.layout_for(self.layout,context)
        root.label(text="完整檢查結果｜這一步還沒通過",icon="ERROR")
        if not history_feedback.current(context.scene) and _has_current_failure(state):
            step = get_steps(lesson_id(context.scene))[state.step_index]
        _failure_details(root.box(),state,54,table_units.display_step(context.scene, step) is not step)

    def execute(self,context):
        return {"FINISHED"}


def _draw_feedback(layout, state, step, width, expand_failure=False, history="", internal_units=False):
    if history:
        box=layout.box()
        box.label(text=history,icon="INFO")
        _failure_lines(box,history_feedback.GUIDE,max(14,width*2-12))
        return
    current_failure = _has_current_failure(state)
    if current_failure:
        box = layout.box()
        box.label(text="上次檢查：這一步還沒通過", icon="ERROR")
        if expand_failure:
            box.operator("bt.read_check_details",text="完整檢查結果",icon="INFO")
        if expand_failure and isinstance(layout,localization.Layout):
            summary=box.column(align=True)
            columns=max(18,width*2-8)
            _failure_lines(summary,state.inspection_reason,columns)
            if state.inspection_actual:
                _failure_lines(summary,"Measured: "+localization.en(state.inspection_actual),columns)
        else:
            _failure_details(box,state,max(14,width*2-12),internal_units)
    if feedback_is_previous_success(state):
        layout.label(text="上一步已通過",icon="CHECKMARK")
        return
    if state.feedback and (not current_failure or state.feedback_kind != "ERROR"):
        box = layout.box()
        label = (f"提示 {state.hint_level}/{len(step.hints)}"
                 if state.feedback_kind == "HINT" else "檢查結果")
        box.label(text=label, icon=_feedback_icon(state.feedback_kind))
        _wrapped_labels(box, localization.feedback(state,step) if isinstance(layout,localization.Layout) else state.feedback, width)


def _draw_xp(layout, scene, state, key, step, width):
    stats = xp.profile()
    if stats.status == "disabled":
        return
    box = layout.box()
    notice = xp.recent_notice(scene, key)
    if notice:
        _wrapped_labels(box, notice, width, icon="INFO")
    if stats.status != "ok":
        if not notice:
            _wrapped_labels(box, "本機 XP 目前無法讀取；可照常練習。", width, icon="INFO")
        return
    box.label(text=f"等級 {stats.level}　・　{stats.points} XP")
    box.progress(factor=stats.in_level/xp.LEVEL_XP, type="BAR",
                 text=f"距下一級 {stats.to_next} XP")
    if not state.started:
        _wrapped_labels(box, "第一次通過實作可得 10 XP；錯誤和提示不扣分。", width)
    elif state.completed and xp.lesson_id(key) in stats.keys:
        _wrapped_labels(box, "本課已領完課 XP；複習可強化技巧。", width)
    else:
        reward_id = xp.step_id(key, step.validator)
        if reward_id is None:
            advice = "這一步是準備；進到實作再開始累積。"
        elif reward_id in stats.keys:
            advice = ("複習不重複給分。若是舊進度，可重驗還沒記到的步驟。"
                      if state.completed else "這一步已記 XP，仍能重新檢查。")
        else:
            advice = f"這一步首次通過可得 {xp.STEP_XP} XP。"
        _wrapped_labels(box, advice, width)


def _draw_shortcut_link(layout, validator, width, show_brief=True):
    topic = shortcut_help.topic_for(validator)
    if show_brief and topic != "SEARCH":
        brief=EN_SHORTCUTS[topic][2] if isinstance(layout,localization.Layout) else shortcut_help.TOPICS[topic].brief
        _wrapped_labels(layout, brief, width, icon="INFO")
    guide = layout.operator("bt.shortcut_guide",text="快捷鍵與選單",icon="QUESTION")
    guide.topic = topic


def _draw_hint_locator(layout, context, width):
    session=hint_locator.current(context)
    if session is None:
        return
    target=session.target
    box=layout.box()
    box.label(text="按下提示後：UI 定位中",icon="LIGHT")
    row=box.row(align=True)
    row.alert=True
    row.label(text="",icon=target.icon)
    if target.option in {"FACE_ORIENTATION","CURSOR"}:
        row.label(text="",icon="DOWNARROW_HLT")
    elif target.option=="EDIT_FACES":
        row.label(text="",icon="EDITMODE_HLT")
    elif target.option=="SCULPT_MASK":
        row.label(text="",icon="SCULPTMODE_HLT")
    if isinstance(layout,localization.Layout):
        name=("Properties → Modifiers (wrench)" if target.kind=="MODIFIER" else
              "3D Viewport header → Show Overlays (overlapping circles)")
        _wrapped_labels(box,name,width)
    else:
        _wrapped_labels(box,"圖示示意：" + target.title,width)
        _wrapped_labels(box,target.path,width)
    present=hint_locator.available_region(context,session)
    if target.kind=="MODIFIER":
        note=("看此工作區的 Properties（屬性編輯器）；醒目區域並非單一按鈕的精確位置。"
              if present else "看不到可用的屬性編輯器？先回物件模式，或從 3D 視窗 Object → Modifiers 找。")
    else:
        note=("看 3D 視窗頂列；用示意圖認出原生圖示。"
              if present else "頂列已隱藏或太窄，請用下方的「找不到 Overlays？」按鈕，不會替你顯示頂列。")
    _wrapped_labels(box,note,width)
    box.operator("bt.dismiss_hint_locator",text="關閉定位框（保留文字提示）",icon="X")


def _draw_modifier_route(layout, context, validator, width):
    route=modifier_help.STEP_ROUTES.get(validator)
    if route is None:
        return
    box=layout.box()
    box.label(text="找不到修改器？",icon="MODIFIER")
    _wrapped_labels(box, "回 Object Mode（繁中：物體模式）選網格；右側屬性扳手頁。", width)
    if isinstance(layout,localization.Layout) and validator in {"bevel","final_table"}:
        _wrapped_labels(box,"Properties → Modifiers → Add Modifier → Generate → Bevel.",width)
    else:
        _wrapped_labels(box, route.path, width)
        if route.note:
            _wrapped_labels(box, route.note, width)
    props, error=modifier_help.target_properties(context)
    if props:
        row=box.row()
        is_open=props.spaces.active.context=="MODIFIER"
        row.enabled=not is_open
        marker=hint_locator.current(context)
        row.alert=bool(marker and marker.target.kind=="MODIFIER") and not is_open
        row.operator("bt.show_modifier_tab",text="已在修改器頁" if is_open else "切到右側修改器頁",
                     icon="CHECKMARK" if is_open else "MODIFIER")
    elif getattr(context,"mode",None):
        _wrapped_labels(box,error,width)
    _wrapped_labels(box, "在「新增修改器」裡直接搜尋名稱，比 3D 視窗 F3 更容易分辨。", width)


def _draw_native_overlays(layout, context, course, validator, width):
    basic = course == "mesh_basics"
    options = []
    note = ""
    if basic or validator == "select_top":
        note = "先看 3D 視窗頂列右側的兩個重疊圓。Tab 進編輯模式；上排 1／2／3 是點／邊／面，不是小鍵盤。"
        if validator in {"select_face","select_top"}:
            options.append("EDIT_FACES")
            note = "頂列右側先開兩個重疊圓。Tab 進編輯模式後，旁邊的網格圖示是 Mesh Edit Mode Overlays，裡面有 Faces（面）、Center（中心）。"
    elif validator in {"repair_flipped","repair_final","knob_shape"}:
        options.append("FACE_ORIENTATION")
        note = "3D 視窗頂列：兩個重疊圓旁的小箭頭 → 視圖疊層 → 幾何 → 面向。英文顯示為 Viewport Overlays → Geometry → Face Orientation。"
    elif validator in {"sculpt_mask","sculpt_notch"}:
        options.append("SCULPT_MASK")
        note = "進 Sculpt Mode（雕刻模式），先開兩個重疊圓；旁邊的雕刻圖示 → Sculpt Mode Overlays → Mask（遮罩）。"
    elif validator in {"realtime_copy","realtime_ready"}:
        options.append("STATISTICS")
        note = "3D 視窗頂列右側：兩個重疊圓旁的小箭頭 → Text（文字）→ Statistics（統計）。"
    elif validator in {"warm_snap","warm_origin","warm_pivot"}:
        options.append("CURSOR")
        note = "游標不見時，先開頂列兩個重疊圓；旁邊的小箭頭 → Guides（導引）→ 3D Cursor（3D 游標）。"
    if not note:
        return
    box = layout.box()
    box.label(text="找不到 Overlays？",icon="OVERLAY")
    _wrapped_labels(box, note, width)
    _wrapped_labels(box, "這是 Blender 原生的「視圖疊層」，不是教練的教學卡。", width)
    for key in ("GENERAL", *options):
        title, done, mode, _ = viewport_tools.OPTIONS[key]
        ready, active, error = viewport_tools.option_state(context,key)
        if ready:
            row = box.row()
            row.enabled = not active
            marker=hint_locator.current(context)
            row.alert=bool(marker and marker.target.kind=="OVERLAY"
                           and marker.target.option==key) and not active
            button = row.operator("bt.enable_viewport_display", text=done if active else title,
                                  icon="CHECKMARK" if active else "OVERLAY")
            button.option = key
        elif mode and getattr(context,"mode",None):
            _wrapped_labels(box,error,width)


def _draw_primary_check(layout, state, steps):
    row=layout.row()
    row.scale_y=1.55
    text="完成最後檢查" if state.step_index==len(steps)-1 else "檢查並繼續"
    row.operator("bt.check_step",text=text,icon="CHECKMARK")


def _draw_secondary_actions(layout, state, step):
    row=layout.row(align=True)
    previous=row.row(align=True)
    previous.enabled=state.step_index>0
    previous.operator("bt.previous_step",text="上一步",icon="BACK")
    _hint_button(row,state,step)
    card=visual_refs.for_step(step.validator)
    if card:
        button=layout.operator("bt.visual_reference",text="看結果示意",icon="IMAGE_DATA")
        button.card=card


def _draw_floating_controls(layout, context, state, width):
    view=cards.view(context)
    box=layout.box()
    box.label(text="3D 視窗浮卡",icon="WINDOW")
    if state.started:
        row=box.row(align=True)
        row.operator("bt.toggle_overlay",text="隱藏教學卡" if state.overlay_visible else "顯示教學卡",
                     icon="HIDE_OFF" if state.overlay_visible else "HIDE_ON")
        if state.overlay_visible:
            draft=view.cards["TEACH"] if view else None
            tool=row.operator("bt.viewport_card",text="鎖定" if draft and not draft.locked else "解鎖拖曳",
                              icon="UNLOCKED" if draft and not draft.locked else "LOCKED")
            tool.card="TEACH"; tool.action="LOCK"
            reset=row.operator("bt.viewport_card",text="",icon="LOOP_BACK")
            reset.card="TEACH"; reset.action="RESET"
    if xp.enabled():
        draft=view.cards["XP"] if view else None
        show=draft is None or draft.visible
        row=box.row(align=True)
        toggle=row.operator("bt.viewport_card",text="隱藏 XP 卡" if show else "顯示 XP 卡",
                            icon="HIDE_OFF" if show else "HIDE_ON")
        toggle.card="XP"; toggle.action="HIDE_XP"
        if show:
            tool=row.operator("bt.viewport_card",text="鎖定" if draft and not draft.locked else "解鎖拖曳",
                              icon="UNLOCKED" if draft and not draft.locked else "LOCKED")
            tool.card="XP"; tool.action="LOCK"
            reset=row.operator("bt.viewport_card",text="",icon="LOOP_BACK")
            reset.card="XP"; reset.action="RESET"
    if view and view.unplaced:
        if "XP" in view.unplaced:
            _wrapped_labels(box,"視窗空間不足，XP 詳情仍可在下方查看。",width,icon="INFO")
        if "TEACH" in view.unplaced:
            _wrapped_labels(box,"視窗空間不足，請使用本側欄的完整步驟。",width,icon="INFO")
    if view and any(not a.locked for k,a in view.cards.items() if k not in view.unplaced):
        _wrapped_labels(box,"在卡片左上角的 :: 握把拖動；右上 OPEN 可鎖回。",width)


def _draw_practice(layout, context, width,hint=False):
    scene=context.scene
    box=layout.box()
    if scene.bt_is_practice_scene:
        box.label(text="獨立練習場景",icon="SCENE_DATA")
        if practice_scene.has_origin(scene):
            box.operator("bt.return_from_practice",text="返回原場景",icon="BACK")
        else:
            _wrapped_labels(box,practice_scene.MISSING_ORIGIN,width)
        if hint:
            _wrapped_labels(box,"這裡與原場景的課程進度分開。找不到立方體時可用 View → Frame Selected。",width)
    else:
        prior=practice_scene.related_practices(scene)
        if len(prior)>1:
            _wrapped_labels(box,practice_scene.AMBIGUOUS,width)
            return
        box.operator("bt.open_practice_scene",text="回到獨立練習場景" if prior else "開啟獨立練習場景",
                     icon="SCENE_DATA")
        if hint:
            _wrapped_labels(box,"同一 .blend 的練習場景；只初次新增立方體，原場景保留，不自動存檔。",width)
    if getattr(context,"mode","OBJECT")!="OBJECT":
        _wrapped_labels(box,practice_scene.MODE_NOTICE,width,icon="INFO")


def _draw_lesson_search(layout,context,key,state,width):
    wm=getattr(context,"window_manager",None)
    if wm is None:
        return False
    query=getattr(wm,lesson_search.QUERY,"")
    box=layout.box()
    box.label(text="搜尋課程",icon="VIEWZOOM")
    row=box.row(align=True)
    row.prop(wm,lesson_search.QUERY,text="")
    if not query:
        _wrapped_labels(box,"例如：桌腳、Mirror、Overlays、UV",width)
        return False
    matches=lesson_search.results(query)
    if not matches:
        _wrapped_labels(box,"找不到符合的課程。試試較短的詞，或按 × 回到路線。",width)
    else:
        _wrapped_labels(box,f"找到 {len(matches)} 堂；點選才切換課程。",width)
        for course in matches[:lesson_search.MAX_RESULTS]:
            lesson=LESSONS[course]
            progress=lesson_state(context.scene,course)
            action="複習" if progress.completed else ("繼續" if progress.started else "開始")
            # Keep the native button compact at the usual N-panel width.
            button=box.operator("bt.start_lesson",text=localization.lesson_name(course,lesson["short"],True,context),
                                depress=course==key and state.started,
                                icon="CHECKMARK" if progress.completed else "PLAY")
            button.lesson_key=course
            track=track_for(course)
            tag=f"{localization.TRACK_NAMES[track]} · {localization.en(action)}" if localization.english(context) else f"{TRACKS[track][0]} · {action}"
            _wrapped_labels(box,tag,width)
        if len(matches)>lesson_search.MAX_RESULTS:
            _wrapped_labels(box,"只顯示前六堂；可再加一個關鍵字。",width)
    return True


def _draw_course_picker(layout, context, key, state, width):
    picker=layout.box()
    picker.label(text="課程選單",icon="BOOKMARKS")
    if hasattr(picker,"popover"):
        picker.popover(panel=skill_map.PANEL_ID,text="技能地圖：續練與選課",icon="BOOKMARKS")
    is_en=localization.english(context)
    if is_en:
        localization.enum_choices(picker,context.scene,"bt_catalog_track",localization.TRACK_CHIPS)
    else:
        picker.prop(context.scene,"bt_catalog_track",text="學習路線")
    track=TRACKS[context.scene.bt_catalog_track]
    if not is_en:
        _wrapped_labels(picker,track[1],width)
    for course in track[2]:
        lesson=LESSONS[course]
        progress=lesson_state(context.scene,course)
        count=sum(bool(progress.step_done[n]) for n in range(len(lesson["steps"])))
        action="複習" if progress.completed else ("繼續" if progress.started else "開始")
        mark="CHECKMARK" if progress.completed else "PLAY"
        button=picker.operator("bt.start_lesson",text=(localization.en(action)+": "+localization.lesson_name(course,lesson["short"],True,context)) if is_en else f"{action}：{lesson['short']}",
                               depress=course==key and state.started,icon=mark)
        button.lesson_key=course
        if progress.started:
            picker.label(text=f"已完成 {count}/{len(lesson['steps'])} 步")
    if state.started:
        active_name=localization.lesson_name(key,LESSONS[key]["short"],True,context)
        _wrapped_labels(picker,f"Current lesson: {active_name}" if is_en else f"目前：{active_name}（只瀏覽不會切換）",width)
    else:
        _wrapped_labels(picker,"第一次用 Blender？先暖身，再做桌子。",width)
        if context.scene.bt_catalog_track!="WARM":
            button=picker.operator("bt.start_lesson",text="從建模暖身開始",icon="PLAY")
            button.lesson_key="warmup_dimensions"


def draw_header_controls(self, context):
    if not hasattr(context.scene, "bt_lesson"):
        return
    state = lesson_state(context.scene)
    steps = get_steps(lesson_id(context.scene))
    if not state.started:
        return
    self.layout.separator()
    self.layout.popover(
        panel="BT_PT_quick_controls",
        text=localization.tr(f"教練 {state.step_index + 1}/{len(steps)}",context),
        icon="MOD_BUILD",
    )


class BT_PT_quick_controls(Panel):
    bl_label = "建模教練"
    bl_idname = "BT_PT_quick_controls"
    bl_space_type = "VIEW_3D"
    bl_region_type = "HEADER"
    bl_ui_units_x = 24

    def draw(self, context):
        layout = localization.layout_for(self.layout,context)
        state = lesson_state(context.scene)
        key=lesson_id(context.scene)
        steps=get_steps(key)
        index=min(state.step_index,len(steps)-1)
        original_step=steps[index]
        step=localization.display_step(context.scene,key,index,original_step,context)
        if step is None:
            layout.label(text="Switch to Traditional Chinese for this lesson.")
            return

        layout.label(text=f"步驟 {state.step_index + 1} / {len(steps)}　{step.title}", icon="MOD_BUILD")
        _draw_primary_check(layout,state,steps)
        _draw_feedback(layout,state,step,30,history=history_feedback.current(context.scene),internal_units=table_units.display_step(context.scene,original_step) is not original_step)
        _draw_hint_locator(layout,context,30)
        _draw_secondary_actions(layout,state,step)
        _wrapped_labels(layout,step.goal,30)
        layout.operator(
            "bt.toggle_overlay",
            text="隱藏視窗教學卡" if state.overlay_visible else "顯示視窗教學卡",
            icon="HIDE_OFF" if state.overlay_visible else "HIDE_ON",
        )


class BT_PT_lesson(Panel):
    bl_label = "Blender 建模教練 / Modeling Coach"
    bl_idname = "BT_PT_lesson"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "建模教練 / Coach"

    def draw(self, context):
        layout = localization.layout_for(self.layout,context)
        is_en=localization.english(context)
        state = lesson_state(context.scene)
        steps = get_steps(lesson_id(context.scene))
        wrap_width = _panel_wrap_width(context)

        key = lesson_id(context.scene)
        index=min(state.step_index,len(steps)-1)
        current=steps[index]
        if is_en:
            localization.draw_language(layout,context)
        if is_en and key not in localization.lesson_catalogue()[0] and state.started:
            _wrapped_labels(layout,"This lesson has not been translated. Switch back to resume it with progress unchanged.",wrap_width)
            return
        if not state.started:
            _draw_practice(layout,context,wrap_width,hint=True)
            searching=_draw_lesson_search(layout,context,key,state,wrap_width)
            if not searching:
                _draw_course_picker(layout,context,key,state,wrap_width)
            _draw_xp(layout,context.scene,state,key,current,wrap_width)
            _draw_floating_controls(layout,context,state,wrap_width)
            intro = layout.box()
            intro.label(text="從零開始做出第一件作品", icon="OUTLINER_OB_MESH")
            _wrapped_labels(intro, "選上方課程開始；不會清空或自動改造你的場景。", wrap_width)
            layout.separator()
            notice = layout.box()
            notice.label(text="開始前", icon="INFO")
            _wrapped_labels(notice, "建議使用新的 Blender 檔案。", wrap_width)
            _wrapped_labels(notice, "課程進度會跟著 .blend 檔保存。", wrap_width)
            _draw_shortcut_link(notice, "", wrap_width)
            return

        lesson = LESSONS[key]
        original_step = steps[min(state.step_index, len(steps) - 1)]
        step = localization.display_step(context.scene,key,index,original_step,context)
        completed_count = sum(1 for index in range(len(steps)) if state.step_done[index])
        self_check = (EN_SELF_CHECK if is_en else assessment_guidance.SELF_CHECK).get(key)

        early_view_guide = step.validator in {"stand_footprint", "stand_silhouette"}
        header=layout.box()
        _wrapped_labels(header, localization.lesson_name(key,lesson["title"],context=context), wrap_width, icon="MOD_BUILD")
        _wrapped_labels(header, f"{state.step_index + 1}/{len(steps)}　{step.title}", wrap_width,
                        icon="CHECKBOX_HLT" if state.step_done[state.step_index] else "DOT")
        if context.scene.bt_is_practice_scene:
            header.label(text="在練習場景檢查 · 進度分開",icon="SCENE_DATA")
        _draw_primary_check(header,state,steps)
        if early_view_guide:
            # Keep native terms intact even when Blender clips single labels.
            if not is_en:
                header.label(text="檢視 → 視點 → 前／右")
            header.label(text="View → Viewpoint")
            header.label(text="Front / Right")
        _draw_feedback(header,state,step,wrap_width,expand_failure=True,history=history_feedback.current(context.scene),internal_units=table_units.display_step(context.scene,original_step) is not original_step)
        _draw_hint_locator(header,context,wrap_width)
        if context.scene.bt_is_practice_scene:
            _draw_practice(layout,context,wrap_width)
        progress=header.row()
        progress.progress(factor=completed_count/len(steps),type="BAR",
                          text=("教練檢查曾通過" if self_check else "已完成") if state.completed else f"進度 {completed_count}/{len(steps)}")
        if self_check and (state.completed or state.step_index == len(steps)-1):
            manual=header.box()
            manual.label(text="還要自己確認", icon="INFO")
            for item in self_check:
                _failure_lines(manual,item,max(12,wrap_width*2-14))
        _draw_secondary_actions(header,state,step)
        if hasattr(header,"popover"):
            header.popover(panel=skill_map.PANEL_ID,text="技能地圖：續練與選課",icon="BOOKMARKS")

        if not context.scene.bt_is_practice_scene:
            _draw_practice(layout,context,wrap_width)
        searching=_draw_lesson_search(layout,context,key,state,wrap_width)
        task=layout.box()
        _wrapped_labels(task,step.goal,wrap_width)
        if early_view_guide:
            _draw_shortcut_link(task, step.validator, wrap_width, show_brief=False)
        if step.validator=="knife_seam":
            task.prop(state,"knife_end_tolerance")
            _wrapped_labels(task,"只放寬端點上下位置，仍須落在左右邊界。",wrap_width)
        _draw_modifier_route(task, context, step.validator, wrap_width)
        if state.target is not None:
            _wrapped_labels(task,f"練習網格：{state.target.name}",wrap_width)
        overlay_row = task.row(align=True)
        overlay_row.operator(
            "bt.toggle_overlay",
            text="隱藏視窗教學卡" if state.overlay_visible else "顯示視窗教學卡",
            icon="HIDE_OFF" if state.overlay_visible else "HIDE_ON",
        )

        if state.overlay_visible:
            task.prop(state, "show_instructions", text="展開完整步驟", toggle=True)
        if state.show_instructions or not state.overlay_visible:
            task.separator()
            for instruction in step.instructions:
                _wrapped_labels(task, instruction, wrap_width, icon="TRIA_RIGHT")

            shortcuts = layout.box()
            shortcuts.label(text="這一步會用到", icon="EVENT_K")
            for shortcut in step.shortcuts:
                _wrapped_labels(shortcuts, shortcut, wrap_width)

        if not early_view_guide:
            _draw_shortcut_link(task, step.validator, wrap_width)
        _draw_floating_controls(layout,context,state,wrap_width)
        _draw_native_overlays(layout, context, key, step.validator, wrap_width)
        _draw_xp(layout,context.scene,state,key,current,wrap_width)
        if not searching:
            _draw_course_picker(layout,context,key,state,wrap_width)
        layout.separator()
        if state.completed:
            keys = COURSE_ORDER
            position = keys.index(key)
            if position + 1 < len(keys):
                nxt = keys[position + 1]
                goto = layout.operator("bt.start_lesson", text=("Next: "+localization.lesson_name(nxt,LESSONS[nxt]["short"],True,context)) if is_en else "下一堂：" + LESSONS[nxt]["short"], icon="FORWARD")
                goto.lesson_key = nxt
        footer = layout.row()
        footer.operator("bt.reset_lesson", text="重設教學", icon="FILE_REFRESH")


class BT_PT_mesh_health(Panel):
    bl_label = "網格健檢 / Mesh Health"
    bl_idname = "BT_PT_mesh_health"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "建模教練 / Coach"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = localization.layout_for(self.layout,context)
        width = _panel_wrap_width(context)
        _wrapped_labels(layout,"選取自己的網格；只檢查活動物件，不改模型、選取或 XP。",width)
        row=layout.row()
        row.scale_y=1.2
        row.operator("bt.mesh_health",text="掃描目前網格",icon="VIEWZOOM")
        marks=mesh_health.marker_state(context)
        if marks is None:
            layout.operator("bt.mark_mesh_health",text="顯示問題位置",icon="HIDE_OFF")
        else:
            layout.operator("bt.clear_mesh_marks",text="清除位置標記",icon="X")
            legend="橙：無面邊　粉：接超過兩面　青：繞向不一致"
            _wrapped_labels(layout,legend,width)
            count=sum(len(v) for v in marks.marks.values())
            _wrapped_labels(layout,f"最多顯示 {count} 條（每類至多 {mesh_health.MARK_LIMIT}）；遮住、畫面外、網格隱藏或零長度的邊可能看不到。",width)
            _wrapped_labels(layout,"約 22 秒自動清除；可轉動視角查找。一般開放邊界不標。",width)
        result=mesh_health.last_report(context)
        if result is None:
            _wrapped_labels(layout,"支援物件與網格編輯模式；不含修改器結果。",width)
            return
        box=layout.box()
        _wrapped_labels(box,f"上次掃描：{result.name}",width)
        _wrapped_labels(box,result.scope,width)
        _wrapped_labels(box,"修改後請重掃；數字不會自動更新。",width)
        _wrapped_labels(box,f"{result.size[0]:,} 頂點／{result.size[1]:,} 邊／{result.size[2]:,} 面。",width)
        if result.issue:
            _wrapped_labels(box,result.issue,width,icon="INFO")
        else:
            _wrapped_labels(box,f"開放邊界 {result.border:,}；面區塊 {result.components:,}（依共用邊分組）。",width)
            _wrapped_labels(box,"開放邊界不一定是破洞；單層平面和預留開口本來就會有邊界。",width)
            _wrapped_labels(box,f"孤點 {result.isolated:,}、無面的邊 {result.wire:,}。",width)
            _wrapped_labels(box,f"接超過兩面的邊 {result.branches:,}、相鄰面繞向不一致的邊 {result.winding:,}。",width)
            _wrapped_labels(box,f"近零面積 {result.collapsed:,}、完全同輪廓的額外面 {result.duplicates:,}。",width)
            _wrapped_labels(box,result.orientation,width)
            if result.volume is not None:
                _wrapped_labels(box,f"有向體積 {result.volume:+.4g}（物件局部）。",width)
            _wrapped_labels(box,"未查相交、近似重疊或修改器結果；數字全零也不等於可列印。",width)
        box.operator("bt.clear_mesh_health",text="收起健檢結果",icon="X")
        _wrapped_labels(layout,"若想練修法，另開練習場景；下面只切換課程，不替你修模型。",width)
        button=layout.operator("bt.start_lesson",text="開啟「清理網格與修復法線」練習",icon="MOD_BUILD")
        button.lesson_key="mesh_repair"


class BT_PT_roadmap(Panel):
    bl_label = "課程地圖 / Step List"
    bl_idname = "BT_PT_roadmap"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "建模教練 / Coach"
    bl_parent_id = "BT_PT_lesson"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = localization.layout_for(self.layout,context)
        state = lesson_state(context.scene)
        key=lesson_id(context.scene)
        steps=get_steps(key)
        if not state.started:
            layout.label(text="先選擇一堂課再開始。")
            return
        for index, step in enumerate(steps):
            step=localization.display_step(context.scene,key,index,step,context) or step
            row = layout.row(align=True)
            icon = "CHECKMARK" if state.step_done[index] else ("RIGHTARROW" if index == state.step_index else "DOT")
            operator = row.operator("bt.go_to_step", text=f"{index + 1}. {step.title}", icon=icon)
            operator.step_index = index
            row.enabled = index <= state.step_index or state.step_done[index] or (index > 0 and state.step_done[index - 1])


CLASSES = (BT_OT_read_check_details, BT_PT_quick_controls, BT_PT_lesson, BT_PT_mesh_health, BT_PT_roadmap)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_HT_header.append(draw_header_controls)


def unregister():
    bpy.types.VIEW3D_HT_header.remove(draw_header_controls)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
