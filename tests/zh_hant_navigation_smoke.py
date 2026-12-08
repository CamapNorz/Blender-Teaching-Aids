"""Native bundle labels match early instructions without changing course behavior."""
from gettext import GNUTranslations
from importlib import import_module
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import_module(base).register()
lessons=import_module(base+".lessons")
search=import_module(base+".lesson_search")
helper=import_module(base+".hint_locator")
options=import_module(base+".viewport_tools")
c=bpy.context
root=Path(bpy.utils.system_resource("DATAFILES",path="locale"))
with (root/"zh_HANT/LC_MESSAGES/blender.mo").open("rb") as src: zh=GNUTranslations(src)
items={k:zh.gettext(k) for k in ("Show Overlays","Viewport Overlays","Geometry","Face Orientation","Object Mode","Add Modifier","Generate","Mirror")}
assert items==dict(zip(items,("顯示疊層","視圖疊層","幾何","面向","物體模式","新增修改器","生成","鏡像"))),items
repair=lessons.get_steps("mesh_repair")[3]
text="".join(repair.instructions)
assert all(items[k] in text for k in ("Viewport Overlays","Geometry","Face Orientation"))
assert helper.target_for(repair.validator).path=="視圖疊層 → 幾何 → 面向（Face Orientation）"
assert options.OPTIONS["FACE_ORIENTATION"][0]=="開啟面向色彩"
assert "mesh_repair" in search.results("視圖疊層") and "mesh_basics" in search.results("疊層")
assert "mesh_repair" in search.results("面向")
assert search.results("鏡像")==("mirror",)
assert search.results("Overlays")==search.results("疊加")
mirror=lessons.get_steps("mirror")[-1]
assert all(items[k] in "".join(mirror.instructions) for k in ("Object Mode","Add Modifier","Generate","Mirror"))
assert "X 全域" in "".join(mirror.hints) and "Mirror" in "".join(mirror.hints)
assert "顯示疊層" in "".join(lessons.get_steps("mesh_basics")[1].instructions)
print("BLENDER_TUTOR_V0670_ZH_HANT_NAVIGATION_OK",bpy.app.version_string)
