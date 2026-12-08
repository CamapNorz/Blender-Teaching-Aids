"""Verify independent, read-only diagnostics through the native sidebar operator."""
from importlib import import_module
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import bmesh
import bpy

base = os.environ.get("BT_INSTALLED_MODULE")
if not base:
    base = "blender_tutor"
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
health = import_module(base+".mesh_health")
ui = import_module(base+".ui")
xp = import_module(base+".xp")
sc = bpy.context.scene


class Layout:
    def __init__(self):
        self.labels = []
        self.ops = {}
    def box(self):
        return self
    def row(self, **kw):
        return self
    def label(self, *, text, **kw):
        self.labels.append(text)
    def operator(self, key, **kw):
        self.ops[key] = SimpleNamespace(**kw)
        return self.ops[key]


def panel():
    layout = Layout()
    ui.BT_PT_mesh_health.draw(SimpleNamespace(layout=layout), SimpleNamespace(
        active_object=bpy.context.active_object, mode=bpy.context.mode, region=SimpleNamespace(width=420),
        scene=sc, window=bpy.context.window, screen=bpy.context.screen, area=bpy.context.area))
    return layout, "".join(layout.labels)


def cube(name):
    bpy.ops.mesh.primitive_cube_add()
    o=bpy.context.active_object
    o.name=name
    return o


def verify_no_core_edit(obj):
    original=(obj.name,obj.data.name,obj.mode,tuple(e.name for e in bpy.context.selected_objects),
              tuple(obj.matrix_world.translation),tuple(m.name for m in obj.modifiers))
    state=(sc.bt_active_lesson,str(dict(sc.bt_lesson.items())),xp.profile())
    def geometry():
        if obj.mode=="EDIT":
            bm=bmesh.from_edit_mesh(obj.data)
            return (tuple((tuple(v.co),v.select,v.hide) for v in bm.verts),
                    tuple((tuple(tuple(v.co) for v in e.verts),e.select,e.hide) for e in bm.edges),
                    tuple((tuple(tuple(v.co) for v in f.verts),f.select,f.hide) for f in bm.faces),
                    tuple((type(e).__name__,e.index) for e in bm.select_history))
        return (tuple((tuple(v.co),v.select,v.hide) for v in obj.data.vertices),
                tuple((tuple(e.vertices),e.select,e.hide) for e in obj.data.edges),
                tuple((tuple(f.vertices),f.select,f.hide) for f in obj.data.polygons))
    model=geometry()
    assert bpy.ops.bt.mesh_health() == {"FINISHED"}
    assert model==geometry()
    assert original==(obj.name,obj.data.name,obj.mode,tuple(e.name for e in bpy.context.selected_objects),
                      tuple(obj.matrix_world.translation),tuple(m.name for m in obj.modifiers))
    assert state==(sc.bt_active_lesson,str(dict(sc.bt_lesson.items())),xp.profile())
    return health.last_report(bpy.context)


assert bpy.ops.bt.start_lesson(lesson_key="table_basics")=={"FINISHED"}
before_lesson=sc.bt_active_lesson
layout, labels=panel()
assert "bt.mesh_health" in layout.ops and "支援物件與網格編輯模式" in labels
bpy.ops.mesh.primitive_plane_add()
sheet=bpy.context.object
sheet.name="Intentional sheet"
sheet.modifiers.new("Real generated shell", "SOLIDIFY").thickness=.15
r=verify_no_core_edit(sheet)
assert r.size==(4,4,1) and r.border==4 and r.components==1 and not r.branches and r.volume is None
layout, labels=panel()
assert "開放邊界不一定是破洞" in labels and "未含修改器" in labels and "修改後請重掃" in labels
assert layout.ops["bt.start_lesson"].lesson_key=="mesh_repair" and sc.bt_active_lesson==before_lesson
assert bpy.ops.bt.clear_mesh_health()=={"FINISHED"} and health.last_report(bpy.context) is None

o=cube("Cube used by the learner")
o.scale.x=-1  # Object transform is outside the local mesh orientation test.
r=verify_no_core_edit(o)
assert r.volume==8 and not r.winding and "朝外一致" in r.orientation
bpy.ops.object.mode_set(mode="EDIT")
assert health.last_report(bpy.context) is None
bm=bmesh.from_edit_mesh(o.data)
first=next(iter(bm.faces))
first.normal_flip()
r=verify_no_core_edit(o)
assert r.winding==4 and r.volume is None
for f in bm.faces:
    if f!=first:
        f.normal_flip()
r=verify_no_core_edit(o)
assert r.volume==-8 and "可能整體朝內" in r.orientation and "即時編輯網格" in r.scope
assert r.winding==0 and r.border==0
# Demonstrate state is from the live cage; these edits are not written by the inspector.
bm.verts.new((10,10,10))
wire_verts=[bm.verts.new((11,10,10)),bm.verts.new((12,10,10))]
bm.edges.new(wire_verts)
bm.faces.new([bm.verts.new(v.co) for v in first.verts])
bm.faces.new([bm.verts.new((20+i,0,0)) for i in range(3)])
r=verify_no_core_edit(o)
assert (r.isolated,r.wire,r.duplicates,r.collapsed,r.components)==(1,1,1,1,3),r
assert r.volume is None and "略過" in r.orientation
# Three faces on a shared edge count as a branch, not a winding error.
edge=next(iter(first.edges))
bm.faces.new([*edge.verts,bm.verts.new((22,5,0))])
r=verify_no_core_edit(o)
assert r.branches==1 and r.volume is None
bpy.ops.object.mode_set(mode="OBJECT")
assert health.last_report(bpy.context) is None

# Independent vertices with reversed/cyclic boundaries are exact duplicates;
# a near-copy, or the same vertices connected along different edges, is not.
mesh=bpy.data.meshes.new("Outline parity")
shape=[(0,0,0),(2,0,0),(2,2,0),(0,2,0),(0,3,0)]
shifted=[(x,y,.00001) for x,y,z in shape]
mesh.from_pydata(shape + shape + shifted + shape,[],[
    (0,1,2,3,4), (6,5,9,8,7), (10,11,12,13,14), (15,17,16,18,19)])
pieces=bpy.data.objects.new("Exact and similar outlines",mesh)
sc.collection.objects.link(pieces)
bpy.ops.object.select_all(action="DESELECT")
pieces.select_set(True)
bpy.context.view_layer.objects.active=pieces
r=verify_no_core_edit(pieces)
assert (r.duplicates,r.components,r.border)==(1,4,20),r
bpy.ops.object.mode_set(mode="EDIT")
assert verify_no_core_edit(pieces).duplicates==1
bpy.ops.object.mode_set(mode="OBJECT")

large=bpy.data.meshes.new("Large original mesh")
large.from_pydata([(i,0,0) for i in range(health.ELEMENT_LIMITS[0]+1)],[],[])
obj=bpy.data.objects.new("Guarded model",large)
sc.collection.objects.link(obj)
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
new_bm=bmesh.new
try:
    def unexpected_bmesh_copy(*args,**kw):
        raise AssertionError("oversize guard ran after allocating native mesh")
    bmesh.new=unexpected_bmesh_copy
    r=verify_no_core_edit(obj)
    assert "超過" in r.issue and r.size[0]==health.ELEMENT_LIMITS[0]+1
finally:
    bmesh.new=new_bm

# Edit mode uses the live cage and honors the same size guard.
bpy.ops.object.mode_set(mode="EDIT")
assert "沒有掃描" in verify_no_core_edit(obj).issue
bpy.ops.object.mode_set(mode="OBJECT")
obj.select_set(False)
assert not bpy.ops.bt.mesh_health.poll()
assert "上次掃描" not in panel()[1]
bpy.context.view_layer.objects.active=o
o.select_set(True)
verify_no_core_edit(o)
health._discard_reports(None)
assert health.last_report(bpy.context) is None
assert bpy.ops.bt.start_lesson(lesson_key="mesh_repair")=={"FINISHED"}
assert sc.bt_active_lesson=="mesh_repair" and sc.bt_lesson.started
print("BLENDER_TUTOR_V0280_MESH_HEALTH_OK",bpy.app.version_string)
