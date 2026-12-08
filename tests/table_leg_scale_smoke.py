"""The brief visible goal, diagnostic and native check for a fresh table leg."""
from importlib import import_module
import os
from pathlib import Path
import sys

import bpy
base=os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
lessons=import_module(base+".lessons")
sc=bpy.context.scene
lesson=next(step for step in lessons.TABLE_STEPS if step.validator=="first_leg")
assert "Dimensions Z＝2.00" in lesson.goal and "Scale Z 保持 1.00" in lesson.goal
assert "0.35（不是 0.035）" in lesson.instructions[0] and "Location Z 1.00" in lesson.shortcuts
assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
assert bpy.ops.bt.check_step()=={"FINISHED"}
bpy.ops.mesh.primitive_cube_add(location=(0,0,2.15))
bpy.context.object.dimensions=(6,3.2,.30)
bpy.context.view_layer.update()
assert bpy.ops.bt.check_step()=={"FINISHED"}
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
assert bpy.ops.bt.check_step()=={"FINISHED"}
bpy.ops.mesh.primitive_cube_add(location=(2.6,1.2,1))
leg=bpy.context.object
assert tuple(leg.dimensions)==(2,2,2) and tuple(leg.scale)==(1,1,1)
leg.scale=(.175,.175,2)
bpy.context.view_layer.update()
assert bpy.ops.bt.check_step()=={"CANCELLED"}
assert "加倍成 4" in sc.bt_lesson.feedback
assert "0.35 × 0.35 × 4.00" in sc.bt_lesson.inspection_actual and "Scale Z 2.00" in sc.bt_lesson.inspection_actual
assert "Dimensions Z 改回 2.00" in sc.bt_lesson.inspection_suggestion and "Location Z 設為 1.00" in sc.bt_lesson.inspection_suggestion
assert bpy.ops.bt.show_hint()=={"FINISHED"} and bpy.ops.bt.show_hint()=={"FINISHED"}
assert "Z 不縮放（倍率 1）" in sc.bt_lesson.feedback
leg.scale.z=1
bpy.context.view_layer.update()
assert leg.dimensions.z==2 and bpy.ops.bt.check_step()=={"FINISHED"}
print("BLENDER_TUTOR_V0360_FIRST_LEG_SCALE_OK",bpy.app.version_string)
