"""Native editable controller with live bevel, varied slopes, and a portable collection."""
from importlib import import_module
import os
from pathlib import Path
import shutil
import sys
import tempfile

import bmesh
import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
assert len(import_module(base+".lessons").COURSE_ORDER)==50
assert import_module(base+".catalog").track_for("desktop_controller")=="CAPSTONE"
assert import_module(base+".lesson_search").results("控制器")==("desktop_controller",)
scene=bpy.context.scene
state=scene.bt_desktop_controller

def cube(scale,location=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj=bpy.context.object
    for v in obj.data.vertices:
        for i in range(3):
            v.co[i]*=scale[i]
    obj.data.update()
    return obj


def choose(shell,objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=shell


def check(ok,term):
    bpy.context.view_layer.update()
    before=tuple((o.name,tuple(o.location),tuple(m.type for m in o.modifiers)) for o in scene.objects)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),(state.feedback,state.inspection_actual)
    assert term in state.feedback,state.feedback
    assert before==tuple((o.name,tuple(o.location),tuple(m.type for m in o.modifiers)) for o in scene.objects)


bpy.ops.bt.start_lesson(lesson_key="desktop_controller")
shell=cube((2.2,1.35,.32))
assert shell
bevel=shell.modifiers.new("Live case edges","BEVEL")
bevel.width=.10
bevel.segments=2
check(False,"請只選")
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.49,depth=.46,location=(-.93,.22,.51))
dial=bpy.context.object
pad=cube((.45,.35,.16),(.86,-.18,.455))
pad_bevel=pad.modifiers.new("Soft touch","BEVEL")
pad_bevel.width=.055
pad_bevel.segments=2
bad=cube((2.2,1.35,.32))
bm=bmesh.new()
bm.from_mesh(bad.data)
bmesh.ops.delete(bm,geom=[next(iter(bm.faces))],context="FACES_ONLY")
bm.to_mesh(bad.data)
bm.free()
bad.data.update()
choose(bad,(bad,dial,pad))
check(False,"法線一致")
choose(shell,(shell,dial,pad))
pad.location.z+=.32
check(False,"浮在外殼")
pad.location.z-=.32
pad.location=(dial.location.x,dial.location.y,.455)
check(False,"穿插")
pad.location=(.86,-.18,.455)
dial.scale.x=1.47
check(False,"不夠容易區分")
dial.scale.x=1
shell.scale.x=.55
check(False,"不符桌上")
shell.scale.x=1
check(True,"封閉外殼就緒")
assert state.target==shell and state.practice_target==dial and state.panel_button==pad
check(False,"獨立交件集合")
group=bpy.data.collections.new("Control Panel Delivery")
scene.collection.children.link(group)
for o in (shell,dial,pad):
    for c in tuple(o.users_collection):
        c.objects.unlink(o)
    group.objects.link(o)
choose(shell,(shell,dial,pad))
parent=bpy.data.objects.new("External helper",None)
scene.collection.objects.link(parent)
pad.parent=parent
check(False,"外部依賴")
pad.parent=None
extra=bpy.data.objects.new("Do not place this helper in the bundle",None)
group.objects.link(extra)
check(False,"獨立交件集合")
group.objects.unlink(extra)
check(True,"可攜集合就緒")
assert state.completed
bpy.ops.bt.go_to_step(step_index=1)
# Alternative angled deck with the same two clearly aligned controls.
for v in shell.data.vertices:
    if v.co.z>0:
        v.co.z+=.035*v.co.x
shell.data.update()
dial.location.z+=.035*dial.location.x
pad.location.z+=.035*pad.location.x
check(True,"可攜集合就緒")
if os.environ.get("BT_QA_CONTROLLER_SAVE"):
    bpy.ops.wm.save_as_mainfile(filepath=os.environ["BT_QA_CONTROLLER_SAVE"])
print("BLENDER_TUTOR_V0560_CONTROLLER_CAPSTONE_OK",bpy.app.version_string)
