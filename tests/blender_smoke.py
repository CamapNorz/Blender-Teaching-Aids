"""Run with Blender in background mode to validate registration and lesson rules."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import bpy

import blender_tutor
from blender_tutor.lessons import TABLE_STEPS
from blender_tutor.validators import validate


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def add_cube(name, location, dimensions, apply_scale=True):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if apply_scale:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def run():
    clear_scene()
    blender_tutor.register()

    scene = bpy.context.scene
    assert hasattr(scene, "bt_lesson")
    assert bpy.ops.bt.start_lesson() == {"FINISHED"}
    assert scene.bt_lesson.started
    assert scene.bt_lesson.overlay_visible
    assert bpy.ops.bt.toggle_overlay() == {"FINISHED"}
    assert not scene.bt_lesson.overlay_visible
    assert bpy.ops.bt.toggle_overlay() == {"FINISHED"}
    assert scene.bt_lesson.overlay_visible
    assert validate(scene, TABLE_STEPS[0].validator).ok
    assert not validate(scene, "tabletop").ok

    tabletop = add_cube("Lesson tabletop", (0.0, 0.0, 2.15), (6.0, 3.2, 0.3), apply_scale=False)
    assert validate(scene, "tabletop").ok
    assert not validate(scene, "tabletop_scale").ok
    bpy.context.view_layer.objects.active = tabletop
    tabletop.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assert validate(scene, "tabletop_scale").ok

    first_leg = add_cube("Lesson leg 1", (0.0, 0.0, 1.0), (0.35, 0.35, 2.0), apply_scale=False)
    assert not validate(scene, "first_leg").ok
    first_leg.location.x = 2.6
    first_leg.location.y = 1.2
    first_leg.scale.z = 2
    bpy.context.view_layer.update()
    wrong = validate(scene, "first_leg", active=first_leg)
    assert not wrong.ok and "0.35 × 0.35 × 4.00" in wrong.actual
    first_leg.scale.z = 1
    bpy.context.view_layer.update()
    assert abs(first_leg.dimensions.z-2)<1e-6 and validate(scene, "first_leg").ok
    assert not validate(scene, "four_legs").ok

    for index, (x, y) in enumerate(((-2.6, 1.2), (2.6, -1.2), (-2.6, -1.2)), start=2):
        add_cube(f"Lesson leg {index}", (x, y, 1.0), (0.35, 0.35, 2.0))

    assert validate(scene, "four_legs").ok

    bevel = tabletop.modifiers.new(name="Lesson bevel", type="BEVEL")
    bevel.width = 0.0
    assert not validate(scene, "bevel").ok
    bevel.width = 0.05
    bevel.segments = 3
    assert validate(scene, "bevel").ok
    assert validate(scene, "final_table").ok

    scene.bt_lesson.step_index = len(TABLE_STEPS) - 1
    assert bpy.ops.bt.check_step() == {"FINISHED"}
    assert scene.bt_lesson.completed

    # Existing geometry can match the lesson without being adopted or renamed.
    assert tabletop.name == "Lesson tabletop"
    assert "bt_lesson_role" not in tabletop
    assert not any("bt_lesson_owned" in obj for obj in scene.objects)

    # Reset must also preserve meshes previously tagged by the old add-on.
    other = bpy.data.scenes.new("Other scene")
    other.collection.objects.link(tabletop)
    tabletop["bt_lesson_role"] = "tabletop"
    tabletop["bt_lesson_owned"] = True
    before = {obj.name for obj in scene.objects}
    assert bpy.ops.bt.reset_lesson() == {"FINISHED"}
    assert {obj.name for obj in scene.objects} == before
    assert tabletop.name in other.objects
    assert not scene.bt_lesson.started
    assert not scene.bt_lesson.completed
    assert scene.bt_lesson.step_index == 0
    assert not any(scene.bt_lesson.step_done)

    blender_tutor.unregister()
    print("BLENDER_TUTOR_SMOKE_OK")


if __name__ == "__main__":
    run()
