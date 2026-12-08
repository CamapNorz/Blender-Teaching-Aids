"""Profile-local learning rewards. No telemetry, project identifiers, or network."""

from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty
from bpy.types import AddonPreferences

try:
    import sqlite3
except ImportError:
    sqlite3 = None

from .lessons import LESSONS

STEP_XP = 10
LESSON_XP = 25
LEVEL_XP = 100
_DB_FILENAME = "learning_xp.sqlite3"
_IGNORED_STEPS = {"workspace_ready","organizer_reference","shelf_reference"}
_CACHE = None
_NOTICE = None

# These IDs are independent of course order and translations. If a course
# validator is ever renamed, preserve its old ID through this alias map.
_REWARD_ALIASES = {}


@dataclass(frozen=True)
class Profile:
    status: str = "ok"
    points: int = 0
    keys: frozenset = frozenset()

    @property
    def level(self):
        return 1 + self.points // LEVEL_XP

    @property
    def in_level(self):
        return self.points % LEVEL_XP

    @property
    def to_next(self):
        return LEVEL_XP - self.in_level


@dataclass(frozen=True)
class Award:
    status: str = "ok"
    points: int = 0
    lesson_completed: bool = False
    level_up: bool = False
    level: int = 1


from . import localization

class BT_XPPreferences(AddonPreferences):
    bl_idname = __package__

    xp_enabled: BoolProperty(name="記錄本機學習 XP", default=True,
                             description="只記錄通過的練習，把它關掉不會刪除既有 XP 或影響學習")

    coach_language: EnumProperty(items=localization.LANGUAGES,default="ZH_HANT",name="Language / 語言")

    def draw(self, context):
        localization.draw_language(self.layout,context)
        layout=localization.layout_for(self.layout,context)
        layout.prop(self,"xp_enabled",text="記錄本機學習 XP")
        layout.label(text="XP 只存本機，無帳號、不連線。")
        if self.coach_language=="EN":
            layout.label(text="Save Preferences to keep this choice if Auto-Save Preferences is off.")


def enabled():
    addon = bpy.context.preferences.addons.get(__package__)
    prefs = addon.preferences if addon else None
    return getattr(prefs, "xp_enabled", True)


def step_id(lesson, validator):
    if validator in _IGNORED_STEPS:
        return None
    stable = _REWARD_ALIASES.get((lesson,validator), validator)
    return f"step:{lesson}:{stable}"


def lesson_id(lesson):
    return f"lesson:{lesson}"


def required_keys(lesson):
    return frozenset(key for step in LESSONS[lesson]["steps"]
                     if (key := step_id(lesson,step.validator)))


def _database(create=False):
    # Keep rewards in extension-owned user data, not installation files or .blend.
    if __package__.startswith("bl_ext."):
        root = bpy.utils.extension_path_user(__package__, path="", create=create)
    else:  # Running as a standalone legacy add-on or from its QA source.
        root = bpy.utils.user_resource("CONFIG", path="blender_tutor", create=create)
    if not root:
        raise OSError("No Blender user path")
    path = Path(root) / _DB_FILENAME
    if not path.is_absolute():
        raise OSError("No absolute Blender user path")
    return path


def _load_rows(db):
    return {key:int(points) for key,points in
            db.execute("SELECT reward_id, points FROM xp_awards")}


def profile():
    """Read-only, cached briefly so panel redraws never become a write loop."""
    global _CACHE
    if not enabled():
        return Profile("disabled")
    if sqlite3 is None:
        return Profile("unavailable")
    now = monotonic()
    if _CACHE is not None and now < _CACHE[0]:
        return _CACHE[1]
    try:
        path = _database()
        if path.exists():
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=.05)) as db:
                rows = _load_rows(db)
            result = Profile("ok",sum(rows.values()),frozenset(rows))
        else:
            result = Profile()
    except (OSError,RuntimeError,ValueError,sqlite3.Error):
        result = Profile("unavailable")
    _CACHE = (now + .75, result)
    return result


def _insert(db,key,points):
    cur = db.execute("INSERT INTO xp_awards(reward_id,points) VALUES(?,?) "
                     "ON CONFLICT(reward_id) DO NOTHING",(key,points))
    return cur.rowcount > 0


def award_verified(lesson, validator):
    """Call only following a successful native validator. Never trust scene flags."""
    global _CACHE
    if not enabled():
        return Award("disabled")
    if lesson not in LESSONS or not any(step.validator==validator for step in LESSONS[lesson]["steps"]):
        return Award("ignored")
    key=step_id(lesson,validator)
    if not key:
        return Award("ignored")
    if sqlite3 is None:
        return Award("unavailable")
    try:
        path=_database(create=True)
        with closing(sqlite3.connect(path,timeout=.15)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS xp_awards ("
                           "reward_id TEXT PRIMARY KEY NOT NULL, "
                           "points INTEGER NOT NULL CHECK(points>0))")
                rows=_load_rows(db)
                before=sum(rows.values())
                scored_step=_insert(db,key,STEP_XP)
                if scored_step:
                    rows[key]=STEP_XP
                lesson_key=lesson_id(lesson)
                finish=(lesson_key not in rows and required_keys(lesson).issubset(rows)
                        and _insert(db,lesson_key,LESSON_XP))
                if finish:
                    rows[lesson_key]=LESSON_XP
                after=sum(rows.values())
        state=Profile("ok",after,frozenset(rows))
        _CACHE=(monotonic()+.75,state)
        return Award("ok",after-before,finish,state.level>1+before//LEVEL_XP,state.level)
    except (OSError,RuntimeError,ValueError,sqlite3.Error):
        _CACHE=None
        return Award("unavailable")


def show_award(award):
    if award.status=="unavailable":
        return "｜本機 XP 暫時無法儲存；課程仍通過，稍後可複習補記。"
    if award.points:
        result=f"｜+{award.points} XP"
        if award.lesson_completed:
            result+="（含完課獎勵）"
        if award.level_up:
            result+=f"・升到等級 {award.level}"
        return result
    return ""


def announce(scene, key, award):
    global _NOTICE
    content=show_award(award).lstrip("｜")
    _NOTICE=(scene.as_pointer(),key,content) if content else None
    return content


def recent_notice(scene,key):
    if _NOTICE and enabled() and _NOTICE[:2]==(scene.as_pointer(),key):
        return _NOTICE[2]
    return ""


@persistent
def clear_notice(_unused=None):
    global _NOTICE
    _NOTICE=None


def register():
    bpy.utils.register_class(BT_XPPreferences)
    bpy.app.handlers.load_pre.append(clear_notice)


def unregister():
    global _CACHE
    _CACHE=None
    clear_notice()
    if clear_notice in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(clear_notice)
    bpy.utils.unregister_class(BT_XPPreferences)
