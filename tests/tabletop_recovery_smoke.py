"""Save/reopen a real desk identity, then delete and recover it explicitly."""
from importlib import import_module
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
c=bpy.context
xp=import_module(base+".xp")
ui=import_module(base+".ui")


def box(name):
    bpy.ops.mesh.primitive_cube_add(location=(0,0,2.15));o=c.active_object
    o.name=name;o.dimensions=(6,3.2,.3);c.view_layer.update()
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return o


def examine(ok):
    c.view_layer.update()
    state=c.scene.bt_lesson
    scene_snapshot=lambda:tuple((o.name,o.location[:],o.scale[:],len(o.modifiers))
                                for o in c.scene.objects if o.type=="MESH")
    model=scene_snapshot()
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),state.feedback
    assert scene_snapshot()==model
    return state


bpy.ops.bt.start_lesson(lesson_key="table_basics")
examine(True)
original=box("Table original")
examine(True)
assert c.scene.bt_lesson.target==original
original.name="Renamed tabletop"
duplicate=box("Table original")
original.location.z=0

with TemporaryDirectory() as tmp:
    def save_reopen(name):
        path=str(Path(tmp)/(name+".blend"))
        assert bpy.ops.wm.save_as_mainfile(filepath=path)=={"FINISHED"}
        assert bpy.ops.wm.open_mainfile(filepath=path)=={"FINISHED"}

    save_reopen("rename")
    st=examine(False)
    assert st.target==bpy.data.objects["Renamed tabletop"]
    assert "Renamed tabletop" in st.inspection_actual and "Table original" not in st.inspection_actual

    original=st.target
    other=bpy.data.scenes.new("The other scene")
    other.collection.objects.link(original)
    for col in tuple(original.users_collection):
        if col!=other.collection:
            col.objects.unlink(original)
    save_reopen("unlink")
    st=examine(False)
    assert st.target.name=="Renamed tabletop" and "目前可見的練習場景" in st.feedback
    assert "Renamed tabletop" in st.inspection_actual

    xp_before=xp.profile().points
    bpy.data.objects.remove(st.target,do_unlink=True)
    assert st.target is None and st.step_done[1] and st.step_index==2
    save_reopen("delete")
    st=c.scene.bt_lesson
    flags=tuple(st.step_done)
    st=examine(False)
    assert st.target is None and tuple(st.step_done)==flags and st.step_index==2 and xp.profile().points==xp_before
    assert "不會自動改用" in st.feedback and c.scene.name in st.inspection_actual
    assert "建立桌面" in st.inspection_suggestion and "重新指定" in st.inspection_suggestion
    assert ui.BT_OT_read_check_details.poll(c)

    # Normal explicit rebind, even when the replacement uses the original name.
    assert bpy.ops.bt.previous_step()=={"FINISHED"} and st.step_index==1
    candidate=bpy.data.objects["Table original"]
    c.view_layer.objects.active=candidate
    candidate.select_set(True)
    st=examine(True)
    assert st.target==candidate and st.step_index==2 and xp.profile().points==xp_before
    st=examine(True)
    assert st.step_index==3 and st.target==candidate
    assert tuple(st.step_done)[:3]==(True,True,True)
    before=set(c.scene.objects)
    assert bpy.ops.bt.reset_lesson()=={"FINISHED"} and set(c.scene.objects)==before
    assert st.target is None and not st.started
print("BLENDER_TUTOR_V0700_TABLETOP_RECOVERY_OK",bpy.app.version_string)
