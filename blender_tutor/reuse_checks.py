"""Read only already-loaded Blender datablocks for a bounded practice import."""
from os.path import normcase,normpath

import bpy

from .validators import ValidationResult

KEYS={"reuse_append","reuse_link"}


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _scene_collection(context,collection):
    layer=context.view_layer
    # An Append without Instance Collections may attach the member objects
    # independently of its stored Collection datablock; both contribute.
    def visible(o):
        return layer.objects.get(o.name)==o and o.visible_get(view_layer=layer) if not o.library else (
            o in layer.objects[:] and o.visible_get(view_layer=layer))
    active=context.active_object
    if active and active.instance_type=="COLLECTION" and active.instance_collection==collection and visible(active):
        return True
    return all(visible(o) for o in collection.all_objects)


def _get_candidates(context,linked):
    active=context.active_object
    if not active:
        return ()
    if active.instance_type=="COLLECTION" and active.instance_collection:
        candidates=(active.instance_collection,)
    elif active.type=="MESH":
        candidates=active.users_collection
    else:
        return ()
    return tuple(c for c in candidates if bool(c.library)==linked)


def _same_library_scope(collection,linked):
    if getattr(collection,"is_missing",False) or len(collection.all_objects)!=2:
        return False
    lib=collection.library
    return all(o.type=="MESH" and o.data and o.library==lib and o.data.library==lib
               and not o.override_library and not o.data.override_library
               and not getattr(o,"is_missing",False) and not getattr(o.data,"is_missing",False)
               and 8<=len(o.data.vertices)<=128 and 6<=len(o.data.polygons)<=128
               for o in collection.all_objects) and not collection.override_library and (lib is not None)==linked


def _distinct_practice(collection):
    a,b=collection.all_objects
    if a.data==b.data:
        return False
    # Check the design is two visibly separate parts, not two overlapping copies.
    shift=(a.location-b.location).length
    if shift<.20 and a.parent==b.parent:
        # Also accept a component positioned directly in its mesh geometry.
        centers=[sum((v.co for v in o.data.vertices),o.location.copy()*0)/len(o.data.vertices)+o.location
                 for o in (a,b)]
        if (centers[0]-centers[1]).length<.20:
            return False
    return True


def _origin(collection):
    weak=collection.library_weak_reference
    if weak is None or not weak.filepath or not weak.id_name.startswith("GR"):
        return None
    return weak.filepath,weak.id_name[2:]


def _canonical(path):
    # Normalize strings, do not stat/open anything (including network shares).
    return normcase(normpath(bpy.path.abspath(path)))


def _signature(collection):
    return sorted((tuple(sorted(tuple(round(float(c),4) for c in v.co) for v in o.data.vertices)),
                   tuple(sorted(len(p.vertices) for p in o.data.polygons))) for o in collection.all_objects)


def check_reuse(context,state,key):
    if context.mode!="OBJECT":
        return _no("請回物件模式，選 Append 的零件或 Link 的集合實例。")
    if not bpy.data.filepath:
        return _no("請先把目前的空白練習檔另存為不同名稱，再匯入。",
                   suggestion="先保存來源，例如 Parts.blend，再另開練習檔 Layout.blend；不要覆寫原件。")
    linked=key=="reuse_link"
    candidates=_get_candidates(context,linked)
    if not linked:
        local=next((c for c in candidates if _origin(c) and _same_library_scope(c,False)
                    and _scene_collection(context,c) and _distinct_practice(c)),None)
        if local is None:
            return _no("沒有找到已 Append、兩個物件與網格都在本檔的練習集合。",
                       suggestion="用 File → Append → 來源 .blend → Collection 選兩件式集合，不要只開來源檔或匯入單一 Object。選其中一個零件或集合實例。")
        source,_=_origin(local)
        if _canonical(source)==_canonical(bpy.data.filepath):
            return _no("目前檔案不能是來源本身；要在另一個練習檔做 Append。")
        return ValidationResult(True,"找到 Append 的兩件式本機集合：物件與網格都可在這份檔編輯。",payload=(local,))
    local=state.reuse_local
    origin=_origin(local) if local else None
    if (not origin or not _same_library_scope(local,False)
            or not any(c==local for c in context.scene.collection.children_recursive) and
               not any(o.instance_type=="COLLECTION" and o.instance_collection==local for o in context.scene.objects) and
               not all(o in context.view_layer.objects[:] for o in local.all_objects)):
        return _no("第一步的本機 Append 集合不在本場景了，或原始記錄不再可讀；請先回第一步。")
    if not candidates:
        return _no("選到的是本機物件或本機集合實例，不是外部 Link。",
                   suggestion="用 File → Link 指向同一來源的 Collection；選新出現的實例 Empty。不要 Make Local／Override。")
    _,original_name=origin
    chosen=next((c for c in candidates if c.name==original_name),None)
    if chosen is None:
        return _no("Link 的不是第一步 Append 的那個來源集合。選同一個 Collection，不要求本機副本同名。")
    if not _same_library_scope(chosen,True):
        return _no("Linked 集合的物件或網格缺失／不屬於同一外部來源。",
                   suggestion="確認來源 .blend 還在相對位置；修正後重新開啟本檔。不要把外部集合 Make Local。")
    if not _scene_collection(context,chosen):
        return _no("此 Linked 集合沒有實際出現在目前場景。",
                   suggestion="Link 時開啟 Instance Collections，或確認原集合的兩件物件都加入此場景。")
    rel=chosen.library.filepath
    if not rel.startswith("//"):
        return _no("外部 Link 目前用絕對路徑。",
                   suggestion="已儲存練習檔後，可重 Link 並開 Relative Path，或 File → External Data → Make Paths Relative。")
    linked_path=_canonical(rel)
    if linked_path==_canonical(bpy.data.filepath):
        return _no("來源檔與目前的練習檔需要是兩個不同的 .blend。")
    if _canonical(origin[0])!=linked_path:
        # Append provenance stores its original absolute path, even when the
        # whole folder moved. Permit a conservative same-relative-tail match
        # only when both pieces' intrinsic mesh signatures still agree.
        tail=normcase(normpath(rel[2:])).replace("\\","/")
        original=_canonical(origin[0]).replace("\\","/")
        if state.reuse_linked!=chosen or tail.startswith("../") or tail in {".",".."} or not original.endswith("/"+tail) or _signature(local)!=_signature(chosen):
            return _no("Link 和 Append 來自不同來源檔，或搬移後兩份原始網格不符。",
                       suggestion="對同一份練習來源做兩次匯入。搬檔時把來源和練習檔一起移動、保留相對位置。")
    return ValidationResult(True,"同一來源已比較：Append 是本機獨立網格；Link 保留外部集合與相對路徑。沒有重新儲存你的檔案。",payload=(chosen,))
