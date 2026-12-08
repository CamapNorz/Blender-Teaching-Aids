"""Blender 建模教練 — interactive beginner lessons for Blender."""

bl_info = {
    "name": "Blender 建模教練",
    "author": "CamapNorz",
    "version": (0, 72, 0),
    "blender": (5, 2, 0),
    "location": "3D Viewport > Sidebar > 建模教練",
    "description": "在 Blender 裡一步一步完成第一件建模作品",
    "category": "3D View",
}

from . import cards, hint_locator, history_feedback, lesson_search, mesh_health, modifier_help, operators, overlay, practice_scene, properties, shortcut_help, skill_map, ui, viewport_tools, visual_refs, xp


MODULES = (properties, lesson_search, xp, viewport_tools, shortcut_help, modifier_help, practice_scene, cards, hint_locator, history_feedback, operators, overlay, skill_map, visual_refs, mesh_health, ui)


def register():
    for module in MODULES:
        module.register()


def unregister():
    for module in reversed(MODULES):
        module.unregister()
