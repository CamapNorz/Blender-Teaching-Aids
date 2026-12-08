"""Test deterministic visible placement, compact fallback and the drag layout contract."""
import importlib
import os
from pathlib import Path
import random
import sys

import bpy

base=os.getenv("BT_INSTALLED_MODULE")
if not base:
    base="blender_tutor"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    importlib.import_module(base).register()
c=importlib.import_module(base+".cards")
view=c.View()
view.cards["TEACH"].anchor=(.52,.57)
view.cards["XP"].anchor=(.54,.63)
original={k:v.anchor for k,v in view.cards.items()}

def pair(canvas,sizes):
    plans=c.plan_layouts(view,canvas,sizes)
    assert list(plans)==["TEACH","XP"],plans
    assert not c.overlap(plans["TEACH"].card,plans["XP"].card)
    for p in plans.values():
        assert p.card.x>=canvas.x-1e-6 and p.card.y>=canvas.y-1e-6
        assert p.card.x+p.card.w<=canvas.x+canvas.w+1e-6
        assert p.card.y+p.card.h<=canvas.y+canvas.h+1e-6
        for r in (p.lock,p.grip):
            assert p.card.contains(r.x+r.w/2,r.y+r.h/2)
    return plans

big=c.Rect(60,20,830,760)
small=c.Rect(60,20,460,490)
sizes={"TEACH":(215,440),"XP":(230,84)}
a=pair(big,sizes)
b=pair(small,sizes)
assert a==pair(big,sizes)  # no in-place anchor updates or animation feedback
assert original=={k:v.anchor for k,v in view.cards.items()}
medium=c.Rect(0,0,393,150)
compact=pair(medium,{"TEACH":(230,150),"XP":(230,84)})
assert compact["XP"].card.h==56
tiny=c.Rect(0,0,300,150)
assert list(c.plan_layouts(view,tiny,{"TEACH":(230,150),"XP":(230,84)}))==["TEACH"]
assert original=={k:v.anchor for k,v in view.cards.items()}

view.cards["XP"].locked=False
xp=b["XP"]
hit=(xp.grip.x+10,xp.grip.y+11)
for _ in range(2):
    assert c.route_event(view,"LEFTMOUSE","PRESS",hit,b)
    assert c.plan_layouts(view,small,sizes)=={"TEACH":b["TEACH"],"XP":b["XP"]}
    assert c.route_event(view,"LEFTMOUSE","RELEASE",hit,b)
    assert original=={k:v.anchor for k,v in view.cards.items()}
    assert view.priority=="TEACH"
assert c.route_event(view,"LEFTMOUSE","PRESS",hit,b)
cursor=(b["TEACH"].grip.x+12,b["TEACH"].grip.y+9)
assert c.route_event(view,"MOUSEMOVE","NOTHING",cursor,b)
# A step redraw supplies other size suggestions, but neither drawn shape flickers.
during=c.plan_layouts(view,small,{"TEACH":(280,230),"XP":(230,84)})
assert during["TEACH"]==b["TEACH"]
assert during["XP"].card.w==b["XP"].card.w and during["XP"].card.h==b["XP"].card.h
assert list(during)[-1]=="XP"
assert c.route_event(view,"LEFTMOUSE","RELEASE",cursor,during)
assert view.priority=="XP"
assert view.cards["TEACH"].anchor==original["TEACH"] and view.cards["XP"].anchor!=original["XP"]
final=pair(small,sizes)
hit=(final["XP"].grip.x+10,final["XP"].grip.y+11)
assert c.route_event(view,"LEFTMOUSE","PRESS",hit,final)
before=view.drag.before
assert c.route_event(view,"MOUSEMOVE","NOTHING",(-300,-300),final)
pair(big,sizes)
assert view.drag is None and view.cards["XP"].anchor==before
assert not c.route_event(view,"LEFTMOUSE","PRESS",(-300,-300),final)
for _ in range(120):
    rr=random.Random(_)
    view.cards["TEACH"].anchor=(rr.random(),rr.random())
    view.cards["XP"].anchor=(rr.random(),rr.random())
    canvas=c.Rect(11,11,rr.uniform(171,750),rr.uniform(105,700))
    dims={"TEACH":(min(canvas.w,235),min(canvas.h,430)),"XP":(min(canvas.w,230),84 if canvas.h>=84 else 56)}
    ls=c.plan_layouts(view,canvas,dims)
    if len(ls)==2:
        assert not c.overlap(ls["TEACH"].card,ls["XP"].card)
print("BLENDER_TUTOR_V0510_CARD_PLACEMENT_OK",bpy.app.version_string)
