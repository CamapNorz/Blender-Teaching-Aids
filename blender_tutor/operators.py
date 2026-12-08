"""Blender operators for lesson control and safe recovery."""

import bpy
from bpy.props import IntProperty, StringProperty
from bpy.types import Operator

from . import assembly_checks, hint_locator, history_feedback, lesson_search, localization
from .catalog import track_for
from .exercise_checks import check_exercise
from .lessons import LESSONS, get_steps
from .properties import lesson_id, lesson_state
from .validators import ValidationResult, validate
from .xp import announce, award_verified, clear_notice


def _state(context):
    return lesson_state(context.scene)


def _clear_inspection(state):
    state.inspection_step = -1
    state.inspection_reason = ""
    state.inspection_actual = ""
    state.inspection_suggestion = ""


def _redraw_viewports(context):
    if context.screen is None:
        return
    for area in context.screen.areas:
        if area.type == "VIEW_3D":
            area.tag_redraw()


class BT_OT_start_lesson(Operator):
    bl_idname = "bt.start_lesson"
    bl_label = "開始或切換課程"
    bl_description = "開始或回到之前的課程，不會修改已建好的模型"
    bl_options = {"REGISTER", "UNDO"}

    lesson_key: StringProperty(default="")

    def execute(self, context):
        scene = context.scene
        key = self.lesson_key or lesson_id(scene)
        if key not in LESSONS:
            return {"CANCELLED"}
        hint_locator.stop(context)
        clear_notice()
        lesson_search.clear(context)
        scene.bt_active_lesson = key
        scene.bt_catalog_track = track_for(key)
        state = _state(context)
        if not state.started:
            history_feedback.clear(scene)
            state.started = True
            state.completed = False
            state.overlay_visible = True
            state.step_index = 0
            state.hint_level = 0
            _clear_inspection(state)
            state.feedback_kind = "INFO"
            state.feedback = "課程已開始。你的場景不會被自動清空或覆寫。"
        _redraw_viewports(context)
        return {"FINISHED"}


class BT_OT_check_step(Operator):
    bl_idname = "bt.check_step"
    bl_label = "檢查並繼續"
    bl_description = "檢查目前場景是否達成本步驟目標"
    bl_options = {"REGISTER"}

    def execute(self, context):
        state = _state(context)
        if not state.started:
            return {"CANCELLED"}
        history_feedback.clear(context.scene)
        hint_locator.stop(context)
        key = lesson_id(context.scene)
        steps = get_steps(key)
        index = min(state.step_index, len(steps) - 1)
        step = steps[index]
        if key == "table_basics":
            # Once the learner has explicitly designated this table, a null
            # pointer can mean the original was deleted. A same-name or
            # same-shape object must not take ownership as a side effect of Check.
            recorded = any(s.validator=="tabletop" and state.step_done[i] for i,s in enumerate(steps))
            if step.validator not in {"workspace_ready","tabletop"} and recorded and state.target is None:
                result = ValidationResult(
                    False,"原先指定的桌面找不到；不會自動改用其他物件。",
                    f"目前場景「{context.scene.name}」沒有已指定的桌面。先前進度與 XP 保留。",
                    "若還能復原刪除，可先找回原桌面。否則按「上一步」回到「建立桌面」，選要使用的網格，再按檢查重新指定。")
            else:
                result = validate(context.scene, step.validator, active=context.active_object,
                                  locked=state.target, depsgraph=context.evaluated_depsgraph_get())
        else:
            result = check_exercise(context, state, step.validator)
        state.feedback = result.message
        state.feedback_step = index
        state.feedback_kind = "SUCCESS" if result.ok else "ERROR"
        if not result.ok:
            clear_notice()
            state.inspection_step = index
            state.inspection_reason = result.message
            state.inspection_actual = result.actual
            state.inspection_suggestion = result.suggestion
            self.report({"WARNING"}, localization.tr(result.message,context))
            _redraw_viewports(context)
            return {"CANCELLED"}

        _clear_inspection(state)
        if step.validator == "texture_source":
            if state.target!=result.subject or state.handoff_image!=result.payload[0]:
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.handoff_image=result.payload[0]
        if step.validator == "control_panel_build":
            if (state.target,state.practice_target,state.panel_button)!=(result.subject,*result.payload):
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.practice_target,state.panel_button=result.payload
        if step.validator == "normal_bake_pair":
            if state.target!=result.subject or state.practice_target!=result.payload[0]:
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.practice_target=result.payload[0]
        if step.validator == "reuse_append":
            if state.reuse_local!=result.payload[0]:
                state.reuse_linked=None
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.reuse_local=result.payload[0]
        if step.validator == "reuse_link":
            state.reuse_linked=result.payload[0]
        if step.validator == "scatter_first":
            tree,seed,density,positions=result.payload
            if (state.target,state.scatter_tree,state.scatter_seed,state.scatter_density,state.scatter_positions)!=(result.subject,tree,seed,density,positions):
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.scatter_tree=tree
            state.scatter_seed=seed
            state.scatter_density=density
            state.scatter_positions=positions
        if step.validator == "railing_first":
            if state.target!=result.subject or state.railing_tree!=result.payload[0]:
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.railing_tree=result.payload[0]
        if step.validator == "atlas_pair":
            if {state.target,state.practice_target}!={result.subject,*result.payload}:
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.practice_target=result.payload[0]
        if step.validator == "multi_levels":
            state.target=result.subject
            state.multires_profile=result.payload[0]
            for i in range(len(state.step_done)):
                state.step_done[i]=False
            state.completed=False
        if step.validator == "grid_rim":
            if state.target!=result.subject or tuple(state.grid_frame)!=result.payload:
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.grid_frame=result.payload
        if step.validator == "knife_panel":
            state.target=result.subject
            state.knife_frame=result.payload
            for i in range(len(state.step_done)):
                state.step_done[i]=False
            state.completed=False
        if step.validator == "bridge_sections":
            state.target=context.active_object
            state.bridge_frame=result.payload
            for i in range(len(state.step_done)):
                state.step_done[i]=False
            state.completed=False
        if step.validator == "falloff_grid":
            state.target=result.subject
            state.falloff_footprint=result.payload
            for i in range(len(state.step_done)):
                state.step_done[i]=False
            state.completed=False
        if step.validator == "figure_core":
            if state.target!=result.subject or state.practice_target!=result.payload[0]:
                for i in range(len(state.step_done)):
                    state.step_done[i]=False
                state.completed=False
            state.target=result.subject
            state.practice_target=result.payload[0]
        if step.validator == "assembly_layout":
            assembly_checks.capture(state,result)
        if key == "table_basics" and result.subject is not None and (state.target is None or step.validator == "tabletop"):
            if state.target is not None and state.target != result.subject:
                for i in range(index + 1, len(state.step_done)):
                    state.step_done[i] = False
                state.completed = False
            state.target = result.subject

        if step.validator in {"exercise_cube", "handoff_reference", "uv_pack_reference", "curve_reference", "repeat_reference", "organic_reference", "retopo_reference", "nodes_reference", "realize_reference", "organizer_reference", "delivery_reference", "sculpt_source", "sculpt_detail_reference", "realtime_source", "print_source", "warm_dimensions_ref", "warm_axes_ref", "shelf_reference", "solidify_reference", "lod_source", "elbow_base", "pair_cut", "dial_marker", "stand_footprint", "flow_outline", "knob_shape", "lattice_grid", "lathe_profile", "surface_fit_target"}:
            target = context.active_object
            if state.target != target:
                state.practice_target = None
                for i in range(len(state.step_done)):
                    state.step_done[i] = False
                state.completed = False
            state.target = target
        if step.validator in {"sculpt_copy", "realtime_copy", "surface_fit_anchor"}:
            if state.practice_target != context.active_object:
                for i in range(index + 1, len(state.step_done)):
                    state.step_done[i] = False
                state.completed = False
            state.practice_target = context.active_object
        state.step_done[index] = True
        state.hint_level = 0
        if index >= len(steps) - 1:
            state.completed = True
        else:
            state.step_index = index + 1
        reward = announce(context.scene, key, award_verified(key, step.validator))
        if reward:
            self.report({"INFO"}, localization.tr(reward,context))
        _redraw_viewports(context)
        return {"FINISHED"}


class BT_OT_show_hint(Operator):
    bl_idname = "bt.show_hint"
    bl_label = "給我提示"
    bl_description = "逐層顯示提示，不會替你修改場景"

    def execute(self, context):
        state = _state(context)
        if not state.started:
            return {"CANCELLED"}
        steps = get_steps(lesson_id(context.scene))
        step = steps[min(state.step_index, len(steps) - 1)]
        if not step.hints:
            hint_locator.stop(context)
            state.feedback = "這個步驟目前沒有額外提示。"
            state.feedback_kind = "INFO"
            return {"FINISHED"}
        state.hint_level = min(state.hint_level + 1, len(step.hints))
        state.feedback = step.hints[state.hint_level - 1]
        state.feedback_kind = "HINT"
        hint_locator.start(context,lesson_id(context.scene),state.step_index,step.validator)
        _redraw_viewports(context)
        return {"FINISHED"}


class BT_OT_previous_step(Operator):
    bl_idname = "bt.previous_step"
    bl_label = "上一步"
    bl_description = "回到上一個教學步驟"

    def execute(self, context):
        state = _state(context)
        hint_locator.stop(context)
        clear_notice()
        state.step_index = max(0, state.step_index - 1)
        state.hint_level = 0
        _clear_inspection(state)
        state.feedback = "已回到上一個步驟。"
        state.feedback_kind = "INFO"
        _redraw_viewports(context)
        return {"FINISHED"}


class BT_OT_go_to_step(Operator):
    bl_idname = "bt.go_to_step"
    bl_label = "前往步驟"
    bl_description = "開啟已完成或目前所在的步驟"

    step_index: IntProperty(default=0, min=0, max=15)

    def execute(self, context):
        state = _state(context)
        steps = get_steps(lesson_id(context.scene))
        if self.step_index >= len(steps) or not state.started:
            return {"CANCELLED"}
        allowed = self.step_index <= state.step_index or state.step_done[self.step_index] or (self.step_index > 0 and state.step_done[self.step_index - 1])
        if not allowed:
            self.report({"WARNING"}, localization.tr("請先完成前面的步驟。",context))
            return {"CANCELLED"}
        if self.step_index != state.step_index:
            hint_locator.stop(context)
            clear_notice()
            _clear_inspection(state)
            state.feedback = ""
            state.feedback_kind = "INFO"
            state.hint_level = 0
        state.step_index = self.step_index
        _redraw_viewports(context)
        return {"FINISHED"}


class BT_OT_toggle_overlay(Operator):
    bl_idname = "bt.toggle_overlay"
    bl_label = "切換視窗教學卡"
    bl_description = "在 3D 視窗顯示或隱藏可讀的教學內容；不會攔截操作"

    def execute(self, context):
        state = _state(context)
        state.overlay_visible = not state.overlay_visible
        _redraw_viewports(context)
        return {"FINISHED"}


class BT_OT_reset_lesson(Operator):
    bl_idname = "bt.reset_lesson"
    bl_label = "重設本課程"
    bl_description = "只清除本場景的教學進度；保留所有物件及檔案"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self,
            event,
            title=localization.tr("重設本課程？",context),
            message=localization.tr("只清除目前課程的進度；模型與其他課程的進度都會保留。",context),
            confirm_text=localization.tr("重設教學",context),
            icon="QUESTION",
        )

    def execute(self, context):
        state = _state(context)
        history_feedback.clear(context.scene)
        hint_locator.stop(context)
        clear_notice()
        state.started = False
        state.completed = False
        state.overlay_visible = True
        state.step_index = 0
        state.hint_level = 0
        state.target = None
        state.practice_target = None
        if lesson_id(context.scene) == "desktop_controller":
            state.panel_button = None
        if lesson_id(context.scene) == "multires_plaque":
            state.multires_profile=""
        if lesson_id(context.scene) == "texture_handoff":
            state.handoff_image = None
        if lesson_id(context.scene) == "collection_reuse":
            state.reuse_local = None
            state.reuse_linked = None
        if lesson_id(context.scene) == "nodes_railing":
            state.railing_tree = None
        if lesson_id(context.scene) == "nodes_scatter":
            state.scatter_tree = None
            state.scatter_seed = 0
            state.scatter_density = 0
            state.scatter_positions = ""
        if lesson_id(context.scene) == "modular_assembly":
            state.assembly_items.clear()
        if lesson_id(context.scene) == "proportional_bulge":
            state.falloff_footprint=(0,0,0,0)
        if lesson_id(context.scene) == "bridge_duct":
            state.bridge_frame=(0,)*9
        if lesson_id(context.scene) == "grid_fill_cap":
            state.grid_frame=(0,)*6
        if lesson_id(context.scene) == "knife_score_panel":
            state.knife_frame=(0,)*6
        state.show_instructions = False
        _clear_inspection(state)
        state.feedback_step = -1
        state.feedback = "教學進度已重設。"
        state.feedback_kind = "INFO"
        for index in range(len(state.step_done)):
            state.step_done[index] = False
        _redraw_viewports(context)
        return {"FINISHED"}


CLASSES = (
    BT_OT_start_lesson,
    BT_OT_check_step,
    BT_OT_show_hint,
    BT_OT_previous_step,
    BT_OT_go_to_step,
    BT_OT_toggle_overlay,
    BT_OT_reset_lesson,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
