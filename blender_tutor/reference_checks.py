"""Controlled, world-space orthographic reference for a small display block."""

from math import isfinite

import bmesh
from mathutils.bvhtree import BVHTree

from .capstone_checks import _closed_connected
from .validators import ValidationResult

REFERENCE_KEYS={"stand_footprint","stand_silhouette"}
DIM_TOL=.12
ALIGN_TOL=.10
FACE_LIMIT=12_000


def _no(reason,actual="",suggestion=""):
    return ValidationResult(False,reason,actual,suggestion)


def _orthographic(bm, measurement):
    if not _closed_connected(bm):
        return _no("結果不是單一連續、封閉且朝外的外殼。",measurement,
                   "相交的兩顆方塊不是一體。可用布林合併，或由連續的網格擠出；再檢查面朝向。")
    tree=BVHTree.FromBMesh(bm)
    # Front looks from -Y, so its visible horizontal axis is +X.
    for x in (-2.24,-1.75,-.83,0,.88,1.74,2.24):
        for z in (-.24,.27,.70,1.27,1.72,2.24):
            expected=abs(x)<2 and 0<z<2
            hit=tree.ray_cast((x,-4,z),(0,1,0),8)[0] is not None
            if hit!=expected:
                change="缺少實體" if expected else "超出參考"
                return _no("正視 Front（X–Z）輪廓不合。",f"正視取樣 X {x:+.2f}、Z {z:+.2f}：{change}。",
                           "Front（小鍵盤 1）：後方高台也要延伸到整個寬度；正視看起來應是寬 4、高 2 的矩形。")
    # Right looks from +X; right side of the diagram is +Y (back).
    for y in (-1.74,-1.24,-.76,-.27,.27,.76,1.24,1.74):
        for z in (-.24,.27,.70,1.27,1.72,2.24):
            expected=abs(y)<1.5 and 0<z<(1 if y<0 else 2)
            hit=tree.ray_cast((4,y,z),(-1,0,0),8)[0] is not None
            if hit!=expected:
                change="缺少實體" if expected else "超出參考"
                return _no("右視 Right（Y–Z）輪廓不合。",f"右視取樣 Y {y:+.2f}、Z {z:+.2f}：{change}。",
                           "Right（小鍵盤 3）：畫面左半是 −Y（前，平台高 1）；右半是 +Y（後，高台高 2）。階在 Y 0。")
    # Silhouettes can hide cutouts along a viewing direction. A modest
    # interior grid checks the expected height and thickness, not all points.
    for x in (-1.73,-.86,0,.86,1.73):
        for y in (-1.21,-.54,-.16,.16,.54,1.21):
            h=1 if y<0 else 2
            top=tree.ray_cast((x,y,4),(0,0,-1),6)[0]
            bottom=tree.ray_cast((x,y,-2),(0,0,1),6)[0]
            if top is None or bottom is None or abs(top.z-h)>DIM_TOL or abs(bottom.z)>ALIGN_TOL:
                height="沒有表面" if top is None else f"Z {top.z:.2f}"
                floor="沒有表面" if bottom is None else f"Z {bottom.z:.2f}"
                return _no("正、右視接近，但兩級平台的表面不完整或高度不對。",
                           f"俯看 X {x:+.2f}、Y {y:+.2f}：頂部 {height}、底部 {floor}；預期頂 Z {h}、底 Z 0。",
                           "到 Top（頂視）看是否有凹槽、局部凸起或階線斜掉。右視再確認階線在 Y 0。")
    return ValidationResult(True,"正視全寬、右視階形和頂視高度取樣均通過。",measurement,
                            "這是教學取樣，不保證每一處都吻合；轉到透視視角自行找缺面與小凹洞。")


def check_reference(context, state, key):
    active=context.active_object
    if context.mode!="OBJECT" or active is None or active.type!="MESH":
        return _no("請在物件模式選取自己的展示台網格。","","按 Tab 切到物件模式，選整件；不用選切割輔助物。")
    if key=="stand_silhouette" and active!=state.target:
        return _no("請選回第一步指定的展示台本體。","","切割用的物件不接受檢查。若重做一件，回第一步重新指定。")
    if len(active.data.polygons)>FACE_LIMIT:
        return _no("這堂先練低面數的大形。",f"基礎網格超過 {FACE_LIMIT:,} 面。","不需要細分；用簡單盒形構成兩級。")
    evaluation=active.evaluated_get(context.evaluated_depsgraph_get())
    mesh=evaluation.to_mesh()
    bm=None
    try:
        if (mesh is None or not mesh.polygons or len(mesh.polygons)>FACE_LIMIT
                or len(mesh.vertices)>FACE_LIMIT*3 or len(mesh.loops)>FACE_LIMIT*8):
            return _no("視窗結果沒有可檢查的面，或太密。","","先用有厚度的簡單網格，關掉不必要的高面數修改器。")
        matrix=evaluation.matrix_world
        if key=="stand_silhouette":
            bm=bmesh.new(use_operators=False)
            bm.from_mesh(mesh)
            bm.transform(matrix)
            bm.normal_update()
            # Apply-or-not is not the goal: a mirror object transform is
            # acceptable if the physical outward source orientation is valid.
            if matrix.to_3x3().determinant()<0:
                # The check owns this disposable BMesh only, not the scene.
                for f in bm.faces:
                    f.normal_flip()
                bm.normal_update()
            points=[v.co for v in bm.verts]
        else:
            points=[matrix @ v.co for v in mesh.vertices]
        if not all(isfinite(a) for p in points for a in p):
            return _no("頂點座標無法比對。","","先排除網格的異常值，再檢查。")
        xs,ys,zs=tuple(zip(*points))
        lo=(min(xs),min(ys),min(zs))
        hi=(max(xs),max(ys),max(zs))
        dims=tuple(b-a for a,b in zip(lo,hi))
        cx,cy=((lo[i]+hi[i])*.5 for i in (0,1))
        actual=(f"世界尺寸 X {dims[0]:.2f}、Y {dims[1]:.2f}、Z {dims[2]:.2f} BU。"
                f" 中心 X {cx:+.2f}、Y {cy:+.2f}；底部 Z {lo[2]:+.2f}。")
        if abs(dims[0]-4)>DIM_TOL or abs(dims[1]-3)>DIM_TOL:
            return _no("基準外框要寬 4、深 3 BU。",actual,
                       "X 是正視的寬、Y 是右視的深；填 Dimensions（尺寸），不要填 Scale（倍率）。")
        if max(abs(cx),abs(cy),abs(lo[2]))>ALIGN_TOL:
            return _no("大小接近，但外框沒有對準世界座標。",actual,
                       "讓左右各到 X ±2、前後各到 Y ±1.5，底部 Z 0。檢查實際網格位置，不必移動物件原點。")
        if key=="stand_footprint":
            return ValidationResult(True,"寬、深和基準位置已對好；下一步做兩級。",actual,subject=active)
        if abs(hi[2]-2)>DIM_TOL:
            return _no("高台的頂部要到 Z 2。",actual,
                       "不要放大整個物件。只調高後半台階，前半頂面維持 Z 1。")
        return _orthographic(bm,actual)
    finally:
        if bm is not None:
            bm.free()
        if mesh is not None:
            evaluation.to_mesh_clear()
