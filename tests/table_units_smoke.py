"""Native explicit length parsing and bench checks in independent unit setups."""
from importlib import import_module
from math import isclose
import os
from pathlib import Path
import sys

import bpy

base = os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base = "blender_tutor"
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
helper = import_module(base + ".table_units")
steps = import_module(base + ".lessons").TABLE_STEPS
scene = bpy.context.scene
unit = scene.unit_settings
units_examples = (
    ("NONE", 1, "ADAPTIVE"),
    ("METRIC", .1, "CENTIMETERS"),
    ("METRIC", .025, "METERS"),
    ("IMPERIAL", .1, "FEET"),
)

for system, scale, length_unit in units_examples:
    unit.system=system
    unit.scale_length=scale
    unit.length_unit=length_unit
    settings=(unit.system,unit.scale_length,unit.length_unit)
    desk_step, leg_step = [helper.display_step(scene,steps[i]) for i in (1,3)]
    if system == "NONE":
        assert desk_step is steps[1] and leg_step is steps[3]
        def parsed(v):
            return v
    else:
        def parsed(v):
            typed=helper.enterable_length(unit,v)
            return bpy.utils.units.to_value(system,"LENGTH",typed) / unit.scale_length
        assert helper.display_step(scene,steps[4]) is steps[4]
        for value in (6,3.2,.30,2.15):
            assert helper.enterable_length(unit,value) in desk_step.goal
        for value in (.35,2):
            assert helper.enterable_length(unit,value) in leg_step.goal
        for value in (2.6,1.2,1.0):
            assert helper.enterable_length(unit,value) in leg_step.instructions[0]
        assert "Scale Z 保持 1" in leg_step.goal
        for value in (0,.30,.35,1,1.2,2,2.15,2.6,3.2,6):
            assert isclose(parsed(value),value,rel_tol=1e-5,abs_tol=1e-7),(system,value,helper.enterable_length(unit,value),parsed(value))
    bpy.ops.bt.reset_lesson()
    assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
    assert bpy.ops.bt.check_step()=={"FINISHED"}
    bpy.ops.mesh.primitive_cube_add(location=(0,0,parsed(2.15)))
    desk=bpy.context.object
    desk.dimensions=tuple(map(parsed,(6,3.2,.30)))
    bpy.context.view_layer.update()
    assert bpy.ops.bt.check_step()=={"FINISHED"},scene.bt_lesson.feedback
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    assert bpy.ops.bt.check_step()=={"FINISHED"},scene.bt_lesson.feedback
    bpy.ops.mesh.primitive_cube_add(location=tuple(map(parsed,(2.6,1.2,1))))
    leg=bpy.context.object
    leg.dimensions=tuple(map(parsed,(.35,.35,2)))
    bpy.context.view_layer.update()
    assert isclose(leg.scale.z,1,abs_tol=1e-6)
    assert bpy.ops.bt.check_step()=={"FINISHED"},scene.bt_lesson.feedback
    assert (unit.system,unit.scale_length,unit.length_unit)==settings
    bpy.data.objects.remove(desk,do_unlink=True)
    bpy.data.objects.remove(leg,do_unlink=True)
print("BLENDER_TUTOR_V0720_DESK_UNITS_OK",bpy.app.version_string)
