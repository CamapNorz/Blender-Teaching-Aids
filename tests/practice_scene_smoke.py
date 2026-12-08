"""Practice-scene creation, switching, and save/reopen in Blender without editing source data."""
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

practice=importlib.import_module(base+".practice_scene")
ui=importlib.import_module(base+".ui")
xp=importlib.import_module(base+".xp")
win=bpy.context.window
source=bpy.context.scene
carried=source.objects.get("Cube")
carried.name="Unsaved learner object"
carried.location=(3,2,1)
carried.data.vertices[0].co.x=-1.73
carried.data.update()
world=source.world
# The practice base name is already used by a totally unrelated valid scene.
collision=bpy.data.scenes.new(practice.PRACTICE_NAME)
assert not collision.bt_is_practice_scene
bpy.ops.bt.start_lesson(lesson_key="table_basics")
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert source.bt_lesson.step_index==1
start_xp=xp.profile().points


def asset_snapshot(scene):
    return tuple((o.name,o.data.name if o.data else None,tuple(o.location),
                  tuple(tuple(v.co) for v in o.data.vertices) if o.type=="MESH" else (),
                  tuple(m.name for m in o.modifiers))
                 for o in scene.objects)


orig=asset_snapshot(source)
before_scenes=set(bpy.data.scenes)
before_objs=set(bpy.data.objects)
before_meshes=set(bpy.data.meshes)
filepath=bpy.data.filepath


def drawn(scene,label):
    layout=LayoutLog()
    ui.BT_PT_lesson.draw(NS(layout=layout),NS(scene=scene,region=NS(width=440)))
    assert any(a.text==label for a in layout.actions)
    return layout


drawn(source,"開啟獨立練習場景")
# Invoke path must only request confirmation: no scene or data yet.
confirm={}
def confirmation(op,event,**args):
    confirm.update(args)
    return {"RUNNING_MODAL"}
fake_context=NS(window=win,scene=source,mode="OBJECT",
                window_manager=NS(invoke_confirm=confirmation))
fake_operator=NS(execute=lambda _: (_ for _ in ()).throw(AssertionError("No confirmed click yet")))
assert practice.BT_OT_open_practice_scene.invoke(fake_operator,fake_context,None)=={"RUNNING_MODAL"}
assert confirm["confirm_text"]=="建立練習場景" and set(bpy.data.scenes)==before_scenes
assert set(bpy.data.objects)==before_objs and set(bpy.data.meshes)==before_meshes

bpy.ops.object.mode_set(mode="EDIT")
assert bpy.ops.bt.open_practice_scene()=={"CANCELLED"}
assert win.scene==source and set(bpy.data.scenes)==before_scenes
bpy.ops.object.mode_set(mode="OBJECT")
assert bpy.ops.bt.open_practice_scene()=={"FINISHED"}
fresh=win.scene
assert fresh==bpy.context.scene and fresh!=source and fresh!=collision
assert fresh.name.startswith(practice.PRACTICE_NAME) and fresh.bt_is_practice_scene
assert fresh.bt_practice_source==source and practice.related_practices(source)==(fresh,)
obj=bpy.context.view_layer.objects.active
assert obj in fresh.objects.values() and obj.select_get() and len(fresh.objects)==1
assert obj not in before_objs and obj.data not in before_meshes and tuple(obj.location)==(0,0,0)
assert len(obj.data.vertices)==8 and len(obj.data.polygons)==6
assert tuple(round(v,6) for v in obj.dimensions)==(2.,2.,2.)
assert set(source.objects).isdisjoint(fresh.objects)
assert fresh.world!=world and not fresh.bt_lesson.started and not fresh.bt_warmup_dimensions.started
assert asset_snapshot(source)==orig and source.bt_lesson.step_index==1
assert bpy.data.filepath==filepath and xp.profile().points==start_xp
drawn(fresh,"返回原場景")

# Explicit repeated opening from the practice never creates a second scene.
assert bpy.ops.bt.open_practice_scene()=={"FINISHED"}
assert win.scene==fresh and len(practice.related_practices(source))==1
bpy.ops.bt.start_lesson(lesson_key="warmup_dimensions")
assert bpy.ops.bt.check_step()=={"FINISHED"}
assert fresh.bt_warmup_dimensions.step_index==1 and not source.bt_warmup_dimensions.started
assert xp.profile().points>=start_xp
obj.location.x=.25
bpy.context.view_layer.update()
bpy.ops.object.mode_set(mode="EDIT")
assert bpy.ops.bt.return_from_practice()=={"CANCELLED"}
bpy.ops.object.mode_set(mode="OBJECT")
assert bpy.ops.bt.return_from_practice()=={"FINISHED"}
assert win.scene==source and bpy.context.view_layer.objects.active==carried
assert asset_snapshot(source)==orig and asset_snapshot(collision)==()
drawn(source,"回到獨立練習場景")

# Ambiguous manually created relations never select arbitrarily or spawn more data.
another=bpy.data.scenes.new("QA duplicate relation")
another.bt_is_practice_scene=True
another.bt_practice_source=source
count=len(bpy.data.scenes)
assert bpy.ops.bt.open_practice_scene()=={"CANCELLED"}
assert win.scene==source and len(bpy.data.scenes)==count
bpy.data.scenes.remove(another)
source.name="Renamed original after practice"
assert bpy.ops.bt.open_practice_scene()=={"FINISHED"} and win.scene==fresh
assert obj.location.x==.25
drawn(fresh,"返回原場景")
assert asset_snapshot(source)==orig and bpy.data.filepath==filepath
out=os.environ.get("BT_QA_SAVE")
if out:
    # The extension does not save. Only this QA fixture chooses an explicit path.
    bpy.ops.wm.save_as_mainfile(filepath=out)
# No original pointer: active practice remains untouched, with manual fallback.
bpy.data.scenes.remove(source,do_unlink=True)
assert not practice.has_origin(fresh) and bpy.ops.bt.return_from_practice()=={"CANCELLED"}
assert win.scene==fresh
print("BLENDER_TUTOR_V0200_PRACTICE_SCENE_OK",bpy.app.version_string)
