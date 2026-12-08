"""Use actual Blender append/link/save/reopen, then move the disposable exercise folder."""
from importlib import import_module
import os
from pathlib import Path
import shutil
import sys
import tempfile

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
assert len(import_module(base+".lessons").COURSE_ORDER)>=44
assert import_module(base+".catalog").track_for("collection_reuse")=="PANEL"
assert import_module(base+".lesson_search").results("Append")==("collection_reuse",)
root=Path(tempfile.mkdtemp(prefix="bt-reuse-"))
local=root/"original"
local.mkdir()
moved=root/"moved"
src=local/"Parts.blend"
dst=local/"Layout.blend"
orig_name="Practice Parts"

def scene_state():
    return bpy.context.scene.bt_collection_reuse

def select(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active=o

def assert_check(ok,word):
    s=scene_state()
    before=tuple((id.name,id.users) for id in bpy.data.libraries)
    assert bpy.ops.bt.check_step()==({"FINISHED"} if ok else {"CANCELLED"}),s.feedback
    assert word in s.feedback,s.feedback
    assert before==tuple((id.name,id.users) for id in bpy.data.libraries)

def fileop(op, filepath, **kw):
    return op(directory=str(filepath)+"/Collection/",filename=orig_name,**kw)

def instance(c):
    return next(o for o in bpy.context.scene.objects if o.instance_collection==c)

try:
    assert bpy.ops.bt.start_lesson(lesson_key="collection_reuse")=={"FINISHED"}
    assert_check(False,"先把目前")
    c=bpy.data.collections.new(orig_name)
    bpy.context.scene.collection.children.link(c)
    for i in (0,1):
        bpy.ops.mesh.primitive_cube_add(location=(i*.6,0,i*.6))
        o=bpy.context.object
        o.name=("Stand Base","Stand Post")[i]
        for v in o.data.vertices:
            v.co.x*=(1,.2)[i]
            v.co.y*=(.5,.2)[i]
            v.co.z*=(.1,.5)[i]
        o.data.update()
        for old in tuple(o.users_collection):
            old.objects.unlink(o)
        c.objects.link(o)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(src))=={"FINISHED"}
    assert bpy.ops.wm.read_homefile(use_factory_startup=True)=={"FINISHED"}
    if not os.getenv("BT_INSTALLED_MODULE"):
        assert hasattr(bpy.context.scene,"bt_collection_reuse")
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dst))=={"FINISHED"}
    assert bpy.ops.bt.start_lesson(lesson_key="collection_reuse")=={"FINISHED"}
    assert_check(False,"沒有找到已 Append")
    bpy.data.collections.new(orig_name)
    assert fileop(bpy.ops.wm.append,src,instance_collections=False)=={"FINISHED"}
    append=next(x for x in bpy.data.collections if not x.library and x.library_weak_reference)
    assert append.name!=orig_name
    select(append.all_objects[0])
    assert_check(True,"本機集合")
    assert scene_state().reuse_local==append
    assert_check(False,"不是外部 Link")
    assert fileop(bpy.ops.wm.link,src,relative_path=False,instance_collections=True)=={"FINISHED"}
    link=next(x for x in bpy.data.collections if x.library)
    other_path=local/"other"
    other_path.mkdir()
    shutil.copyfile(src,other_path/src.name)
    assert fileop(bpy.ops.wm.link,other_path/src.name,relative_path=True,instance_collections=True)=={"FINISHED"}
    other_link=next(x for x in bpy.data.collections if x.library and x!=link)
    select(instance(other_link))
    assert_check(False,"不同來源檔")
    local_mesh=append.all_objects[0].data
    foreign=next(o.data for o in link.all_objects if o.name==append.all_objects[0].name)
    local_point=local_mesh.vertices[0]
    start=local_point.co.x
    before=tuple(foreign.vertices[0].co)
    local_point.co.x+=.123
    assert tuple(foreign.vertices[0].co)==before and local_mesh!=foreign
    local_point.co.x=start
    assert link.library.filepath==str(src)
    select(instance(link))
    assert_check(False,"絕對路徑")
    bpy.ops.file.make_paths_relative()
    assert link.library.filepath=="//Parts.blend"
    assert_check(True,"相對路徑")
    assert scene_state().completed
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dst))=={"FINISHED"}
    shutil.move(str(local),str(moved))
    assert bpy.ops.wm.open_mainfile(filepath=str(moved/dst.name))=={"FINISHED"}
    limited=next(x for x in bpy.data.collections if x.library and x.library.filepath=="//Parts.blend")
    select(instance(limited))
    assert scene_state().reuse_local and scene_state().completed
    assert_check(True,"相對路徑")
    bpy.ops.wm.save_as_mainfile(filepath=str(moved/dst.name))
    (moved/src.name).rename(moved/"unavailable.blend")
    assert bpy.ops.wm.open_mainfile(filepath=str(moved/dst.name))=={"FINISHED"}
    select(instance(scene_state().reuse_linked))
    assert_check(False,"缺失")
finally:
    shutil.rmtree(root)
print("BLENDER_TUTOR_V0480_REUSE_COLLECTIONS_OK",bpy.app.version_string)
