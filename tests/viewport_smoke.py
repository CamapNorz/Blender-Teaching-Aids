"""Verify real mode-specific viewport display settings and their native sidebar actions."""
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

import bmesh
from bl_ui import space_view3d as native

ui=importlib.import_module(base+".ui")
view_tools=importlib.import_module(base+".viewport_tools")
xp=importlib.import_module(base+".xp")
area=next(a for a in bpy.context.screen.areas if a.type=="VIEW_3D")
region=next(r for r in area.regions if r.type=="WINDOW")
second=next(a for s in bpy.data.screens if s!=bpy.context.screen for a in s.areas if a.type=="VIEW_3D")
a_overlay=area.spaces.active.overlay
b_overlay=second.spaces.active.overlay
fields=("show_overlays","show_faces","show_face_center","show_face_orientation",
        "show_stats","show_sculpt_mask","sculpt_mode_mask_opacity","show_cursor")
for name in fields:
    assert hasattr(a_overlay,name),name


def view_tuple(overlay):
    return tuple(getattr(overlay,k) for k in fields)


b_initial=view_tuple(b_overlay)
mesh=bpy.context.active_object
mesh_data=[tuple(v.co) for v in mesh.data.vertices]
score=xp.profile().points
all_fields=[p.identifier for p in a_overlay.bl_rna.properties if p.type in {"BOOLEAN","FLOAT","INT"}
            and not p.is_array]


def invoke(key, want=True):
    snapshot={k:getattr(a_overlay,k) for k in all_fields}
    scene=bpy.context.scene
    state=props.lesson_state(scene)
    original=(mesh.name,tuple(mesh.location),str(mesh.mode),scene.bt_active_lesson,
              state.step_index,tuple(state.step_done),state.overlay_visible,
              tuple(scene.cursor.location),xp.profile().points)
    with bpy.context.temp_override(area=area,region=region):
        status=bpy.ops.bt.enable_viewport_display(option=key)
    assert status==({"FINISHED"} if want else {"CANCELLED"})
    now={k:getattr(a_overlay,k) for k in all_fields}
    changed={p for p in now if now[p]!=snapshot[p]}
    expected={"show_overlays",*view_tools.OPTIONS[key][3]}
    if key=="SCULPT_MASK":
        expected.add("sculpt_mode_mask_opacity")
    assert changed.issubset(expected if want else set()),changed
    assert tuple((mesh.name,tuple(mesh.location),str(mesh.mode),scene.bt_active_lesson,
                  state.step_index,tuple(state.step_done),state.overlay_visible,
                  tuple(scene.cursor.location),xp.profile().points))==original
    assert view_tuple(b_overlay)==b_initial


def sidebar(want=None, text=None):
    layout=LayoutLog()
    ctx=NS(scene=bpy.context.scene,region=NS(width=460),area=area,mode=bpy.context.mode)
    ui.BT_PT_lesson.draw(NS(layout=layout),ctx)
    if want:
        assert any(x.key=="bt.enable_viewport_display" and x.option==want for x in layout.actions)
    if text:
        assert text in "".join(layout.labels),layout.labels
    return layout


bpy.ops.bt.start_lesson(lesson_key="mesh_basics")
a_overlay.show_overlays=False
sidebar("GENERAL", "找不到 Overlays？")
assert not a_overlay.show_overlays, "Sidebar rendering must not auto-enable overlays"
invoke("EDIT_FACES",False)
with bpy.context.temp_override(area=area,region=region):
    assert not native.VIEW3D_PT_overlay_edit_mesh.poll(bpy.context)
    assert not native.VIEW3D_PT_overlay_sculpt.poll(bpy.context)
invoke("GENERAL")
assert a_overlay.show_overlays
bpy.ops.bt.toggle_overlay()
assert not bpy.context.scene.bt_mesh_basics.overlay_visible and a_overlay.show_overlays
bpy.ops.bt.check_step()
bpy.ops.object.mode_set(mode="EDIT")
with bpy.context.temp_override(area=area,region=region):
    assert native.VIEW3D_PT_overlay_edit_mesh.poll(bpy.context)
bpy.ops.mesh.select_mode(type="VERT")
bpy.ops.mesh.select_all(action="DESELECT")
bm=bmesh.from_edit_mesh(mesh.data)
bm.verts.ensure_lookup_table()
bm.verts[0].select_set(True)
bmesh.update_edit_mesh(mesh.data,loop_triangles=False,destructive=False)
bpy.ops.bt.check_step()
assert bpy.context.scene.bt_mesh_basics.step_index==2
bpy.ops.mesh.select_mode(type="EDGE")
bpy.ops.mesh.select_all(action="DESELECT")
bm.edges.ensure_lookup_table()
next(e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z)>1.9).select_set(True)
bmesh.update_edit_mesh(mesh.data,loop_triangles=False,destructive=False)
bpy.ops.bt.check_step()
assert bpy.context.scene.bt_mesh_basics.step_index==3
a_overlay.show_faces=a_overlay.show_face_center=False
sidebar("EDIT_FACES", "Mesh Edit Mode Overlays")
invoke("EDIT_FACES")
assert a_overlay.show_faces and a_overlay.show_face_center
a_overlay.show_face_orientation=False
invoke("FACE_ORIENTATION")
assert a_overlay.show_face_orientation
a_overlay.show_stats=False
invoke("STATISTICS")
assert a_overlay.show_stats
bpy.ops.object.mode_set(mode="OBJECT")

# Warm-up B points to the native cursor-display control, not moving the cursor.
bpy.ops.bt.start_lesson(lesson_key="warmup_axes")
s=bpy.context.scene.bt_warmup_axes
s.step_index=2
a_overlay.show_cursor=False
sidebar("CURSOR", "Guides")
invoke("CURSOR")
assert a_overlay.show_cursor
assert xp.profile().points>=score

# Another mode's control is absent/not executable; it appears in real Sculpt.
bpy.ops.bt.start_lesson(lesson_key="sculpt_detail")
s=bpy.context.scene.bt_sculpt_detail
s.step_index=1
a_overlay.show_sculpt_mask=False
a_overlay.sculpt_mode_mask_opacity=0
assert not any(getattr(x,"option",None)=="SCULPT_MASK" for x in sidebar(text="Sculpt Mode Overlays").actions)
invoke("SCULPT_MASK",False)
bpy.ops.object.mode_set(mode="SCULPT")
with bpy.context.temp_override(area=area,region=region):
    assert native.VIEW3D_PT_overlay_sculpt.poll(bpy.context)
    assert not native.VIEW3D_PT_overlay_edit_mesh.poll(bpy.context)
sidebar("SCULPT_MASK", "Sculpt Mode Overlays")
invoke("SCULPT_MASK")
assert a_overlay.show_sculpt_mask and .74<a_overlay.sculpt_mode_mask_opacity<.76
a_overlay.sculpt_mode_mask_opacity=.37
invoke("SCULPT_MASK")
assert abs(a_overlay.sculpt_mode_mask_opacity-.37)<.001
bpy.ops.object.mode_set(mode="OBJECT")
assert mesh_data==[tuple(v.co) for v in mesh.data.vertices]
assert view_tuple(b_overlay)==b_initial
print("BLENDER_TUTOR_V0170_VIEWPORT_OK",bpy.app.version_string)
