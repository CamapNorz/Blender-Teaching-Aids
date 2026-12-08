"""Read actual transforms, data identity, parenting and collection membership."""

from math import isfinite

from mathutils import Matrix, Vector

from .validators import ValidationResult

ASSEMBLY_KEYS={"assembly_layout","assembly_parent","assembly_data","assembly_collection"}
PLACEMENT_EPS=.045
BASIS_EPS=.035


def _no(message,actual="",suggestion=""):
    return ValidationResult(False,message,actual,suggestion)


def _flat(matrix):
    return tuple(e for row in matrix for e in row)


def _matrix(values):
    return Matrix(tuple(tuple(values[i:i+4]) for i in range(0,16,4)))


def _bounds(obj,axes,origin):
    if not obj.data.polygons:
        return None
    points=tuple(obj.matrix_world @ Vector(v)-origin for v in obj.bound_box)
    measures=tuple(tuple(v.dot(axis) for v in points) for axis in axes)
    if not all(isfinite(p) for axis in measures for p in axis):
        return None
    return tuple(min(axis) for axis in measures),tuple(max(axis) for axis in measures)


def _layout(context,base):
    members=tuple(o for o in context.selected_objects if o!=base)
    if len(members)!=3 or any(o.type!="MESH" for o in members):
        return _no("要選 4 件網格：底座和三個模組，最後選底座。",
                   f"目前選取 {len(context.selected_objects)} 件。",
                   "先排成一列。Shift 加選，讓底座最後被選到（活動件）；不要選相機或其他物件。")
    if any(o.parent is not None for o in (base,*members)):
        return _no("這一步先記錄還沒建立父子關係的擺位。","所選物件已有父級。",
                   "先用一組新的未連結模型。若剛才太早設定：只選模組 → Alt + P → Clear and Keep Transformation。")
    axes=tuple(v.normalized() for v in base.matrix_world.to_3x3().col)
    if any(v.length<.99 for v in axes) or any(abs(axes[i].dot(axes[j]))>.025 for i,j in ((0,1),(0,2),(1,2))):
        return _no("底座的本地軸向需要能分出左右、前後和上下。","","先用一般盒形底座，避免零縮放或歪斜的父級變形。")
    origin=base.matrix_world.translation
    bounds=_bounds(base,axes,origin)
    if bounds is None:
        return _no("底座沒有可用的網格面。")
    lo,hi=bounds
    w,d,h=tuple(b-a for a,b in zip(lo,hi))
    if w<=1e-5 or d<=1e-5 or not .025*w<h<.26*w or not w>=1.35*d or not d>=2*h:
        return _no("活動網格不像長、薄的底座。",f"局部外框寬 {w:.2f}、深 {d:.2f}、厚 {h:.2f}。",
                   "先用約 6 × 2.4 × 0.30 的長盒。Shift 最後再點底座，不要讓某個模組成為活動件。")
    placements=[]
    for o in members:
        bounds=_bounds(o,axes,origin)
        if bounds is None:
            return _no("有模組沒有可用的網格面。",o.name)
        lower,upper=bounds
        ow,od,oh=tuple(b-a for a,b in zip(lower,upper))
        x=(lower[0]+upper[0])*.5
        if not (.06*w<ow<.42*w and .14*d<od<.94*d and .06*d<oh<.85*d):
            return _no("其中一個網格大小不適合作為架上的模組。",
                       f"{o.name}：寬 {ow:.2f}、深 {od:.2f}、高 {oh:.2f}。",
                       "別把第二個底座或平面當模組。例：0.90 × 1.30 × 0.64 的小盒。")
        gap=lower[2]-hi[2]
        if abs(gap)>max(w*.012,.03) or any(lower[i]<lo[i]-.02*w or upper[i]>hi[i]+.02*w for i in (0,1)):
            return _no("有模組沒有坐在底座上，或超出側邊。",
                       f"{o.name}：底部與底座頂落差 {gap:+.2f}（正值＝浮起）。",
                       "從正視對齊兩者底／頂，再從頂視確認模組沒有超出外框。")
        placements.append((x,lower[0],upper[0],o))
    placements.sort(key=lambda t:t[0])
    for left,right in zip(placements,placements[1:]):
        if right[1]-left[2]<w*.015:
            return _no("三個模組需要分開成一列。",
                       f"{left[3].name} 和 {right[3].name} 左右距離不足。",
                       "沿底座的左右軸拉開，不要互相重疊。")
    modules=tuple(t[3] for t in placements)
    label="、".join(o.name for o in modules)
    payload=tuple((o,_flat(o.matrix_world)) for o in (base,*modules))
    return ValidationResult(True,"已記錄底座和左、中、右三個模組的原始擺位。",
                            f"左 → 右：{label}。",subject=base,payload=payload)


def capture(state, result):
    """Commit only the explicit, successful lesson checkpoint (not model edits)."""
    state.assembly_items.clear()
    state.target=result.subject
    for obj,values in result.payload:
        item=state.assembly_items.add()
        item.object=obj
        item.world_matrix=values
    for i in range(len(state.step_done)):
        state.step_done[i]=False
    state.completed=False


def _relations(context,state,key):
    saved=tuple((item.object,_matrix(tuple(item.world_matrix))) for item in state.assembly_items)
    if (len(saved)!=4 or saved[0][0]!=state.target or
            any(o is None or o.type!="MESH" or context.scene.objects.get(o.name)!=o for o,_ in saved)):
        return _no("記錄的底座或模組已不在目前場景。","","回第一步重新選擇並記錄；改名沒關係，但刪除後重做是另一個物件。")
    (base,base_before),*modules=saved
    if context.active_object!=base:
        return _no("請選回第一步記錄的底座，讓它成為活動件。",f"記錄：{base.name}。")
    if base.parent is not None or any(o.parent!=base or o.parent_type!="OBJECT" for o,_ in modules):
        return _no("三件模組都需要直接以底座為物件父級。",
                   f"目前 {sum(o.parent==base and o.parent_type=='OBJECT' for o,_ in modules)}／3 件直接連到底座。",
                   "選三個模組，最後 Shift 選底座。Object → Parent → Object (Keep Transform)。")
    current=base.matrix_world
    for obj,prior in saved:
        if key=="assembly_parent":
            expected=prior
        else:
            if obj==base:
                continue
            expected=current @ base_before.inverted_safe() @ prior
        actual=obj.matrix_world
        dist=(actual.translation-expected.translation).length
        delta=max((actual.to_3x3().col[i]-expected.to_3x3().col[i]).length /
                  max(.01,expected.to_3x3().col[i].length) for i in range(3))
        if dist>PLACEMENT_EPS or delta>BASIS_EPS:
            return _no("父子關係有了，但擺位或朝向變了。",
                       f"{obj.name}：偏移 {dist:.2f} BU；方向／縮放差異指標 {delta:.0%}。",
                       "若剛設父級就跳位，先復原再選 Keep Transform，不要手動拖回大約位置。這步驗證記錄時的實際擺位。")
    if key=="assembly_parent":
        return ValidationResult(True,"三件模組都已連到底座，原始擺位保留。")
    left,center,right=(o for o,_ in modules)
    if left.data!=right.data:
        return _no("左右模組目前沒有共用 Mesh 網格資料。",
                   f"左用「{left.data.name}」，右用「{right.data.name}」。",
                   "必須保留原件身分。選要接收的外側模組，再 Shift 選來源；Object → Link/Transfer Data → Link Object Data。")
    if center.data==left.data or center.data==base.data or left.data==base.data:
        linked=center if center.data in (left.data,base.data) else base
        return _no(f"「{linked.name}」仍與組內其他件共用網格，編輯會一起變。",
                   f"左「{left.data.name}」、中「{center.data.name}」、右「{right.data.name}」、底座「{base.data.name}」。",
                   f"只選「{linked.name}」；在 Mesh 資料名稱旁按多使用者數字，或 Object → Relations → Make Single User → Object Data。")
    if key=="assembly_data":
        return ValidationResult(True,"左右共用網格；中央和底座在這組中獨立。")
    intended={base,left,center,right}
    pending=list(context.scene.collection.children)
    traversed=set()
    best=None
    while pending:
        collection=pending.pop()
        if collection in traversed:
            continue
        traversed.add(collection)
        pending.extend(collection.children)
        grouped=set(collection.all_objects)
        if grouped==intended:
            return ValidationResult(True,"專用集合內只有底座與三個模組，可單獨交接。",
                                    f"集合：{collection.name}。沒有輸出或修改任何檔案。")
        candidate=(len(intended&grouped),-len(grouped-intended),collection.name)
        best=max(best,candidate) if best else candidate
    actual=f"最接近的集合「{best[2]}」：目標 {best[0]}／4 件、其他 {-best[1]} 件。" if best else "場景下沒有獨立集合。"
    return _no("還沒有能單獨交接的四件套專用集合。",actual,
               "選底座與三件模組，M → New Collection。每個物件可有其他集合連結，但這個交接集合不能包含相機、燈光或其他作品。")


def check_assembly(context,state,key):
    active=context.active_object
    if context.mode!="OBJECT" or active is None or active.type!="MESH" or not active.select_get():
        return _no("請在物件模式選擇這件組裝件的底座。")
    return _layout(context,active) if key=="assembly_layout" else _relations(context,state,key)
