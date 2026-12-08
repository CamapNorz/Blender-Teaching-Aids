from importlib import import_module
import os,re,bpy

base=os.environ["BT_INSTALLED_MODULE"]
loc=import_module(base+".localization")
lesson=import_module(base+".lessons")
en_steps,en_names=loc.lesson_catalogue()
assert set(en_steps)==set(en_names)==set(lesson.COURSE_ORDER)
prefs=loc.preferences();prefs.coach_language="EN"
num=0
for key in lesson.COURSE_ORDER:
    original=lesson.get_steps(key)
    assert len(original)==len(en_steps[key]),key
    assert all(not re.search(r"[\u3400-\u9fff]",v) for v in en_names[key]),key
    for index,step in enumerate(original):
        en=loc.display_step(bpy.context.scene,key,index,step)
        assert en.validator==step.validator,(key,index)
        assert len(en.hints)==len(step.hints),(key,index)
        for line in (en.title,en.goal,*en.instructions,*en.shortcuts,*en.hints):
            assert not re.search(r"[\u3400-\u9fff]",line),(key,index,line)
        num+=1
assert "desktop_controller" in import_module(base+".lesson_search").results("controller")
examples=(
    "右視取樣 Y -1.24、Z +1.27：超出參考。",
    "徽章有完整前後蓋面和真正通孔；實測厚度 0.26、截面積約 8.71。原曲線可編輯。 兩圈同向；交換到其他填色工具前，建議將內圈反向。",
    "桌面附近找到 0 條尺寸接近的腳。目前選取「Cube.002」的尺寸：0.35 × 0.35 × 4.00。 Scale Z 2.00。",
)
for example in examples:
    assert not re.search(r"[㐀-鿿]",loc.en(example)),loc.en(example)
print("ENGLISH_CATALOGUE_TEXT_OK",len(en_names),num,bpy.app.version_string)
