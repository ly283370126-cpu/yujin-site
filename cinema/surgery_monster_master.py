# -*- coding: utf-8 -*-
"""精准外科切除 monster.glb 的两块背景平面残板，导出纯净好莱坞雕刻高模 monster_master.glb 并实拍验货"""
import os
import sys
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, r"E:\Desktop\雨烬网站\cinema")
import cinema_fx_modules as fx

SRC_GLB = r"E:\Desktop\雨烬网站\cinema\highpoly_import\monster.glb"
OUT_GLB = r"E:\Desktop\雨烬网站\cinema\highpoly_import\monster_master.glb"
IMG_MON = r"E:\Desktop\雨烬网站\cinema\previews\inspect_monster_master.png"
IMG_Z2  = r"E:\Desktop\雨烬网站\cinema\previews\inspect_zombie2_glb.png"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC_GLB)
m = [o for o in bpy.data.objects if o.type == 'MESH'][0]

# 注意：glTF 导入带矩阵变换，先将变换烘焙到网格空间再按真实世界坐标精确切除
bpy.context.view_layer.objects.active = m
m.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

bm = bmesh.new()
bm.from_mesh(m.data)
bm.verts.ensure_lookup_table()
bm.normal_update()

xs = [v.co.x for v in bm.verts]
ys = [v.co.y for v in bm.verts]
zs = [v.co.z for v in bm.verts]
print(f"[SURGERY] World BBox X:[{min(xs):.3f},{max(xs):.3f}] Y:[{min(ys):.3f},{max(ys):.3f}] Z:[{min(zs):.3f},{max(zs):.3f}]")

# 先诊断两块大平直板的真实世界坐标（通过密集轴向平坦法线聚类）
import collections
flat_bins = collections.Counter()
for v in bm.verts:
    if abs(v.normal.x) > 0.94 or abs(v.normal.y) > 0.94 or abs(v.normal.z) > 0.94:
        flat_bins[(round(v.co.x, 1), round(v.co.y, 1), round(v.co.z, 1))] += 1
print("[SURGERY] Flat bins after apply:", flat_bins.most_common(20))

# 按实测轴向位置（经过 apply transform 后，Z 为上下，Y 为前后，X 为左右）精准切除：
# 1. 上方背后左侧矩形背景板：x < -0.02 and y > 0.04 and z > 0.25（避开头颅中心与右触须）
# 2. 下方腹前悬空矩形文字板：y < -0.16 and z < -0.02 and z > -0.78 and x > -0.14
# 同时检测法线极度平坦的大片背景板面（保留弯曲有机的身体与触须！）
del_verts = set()
for v in bm.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    # 后背上方平直巨板（紧贴左上背景，y 偏后）
    if (z > 0.16 and x < 0.02 and y > 0.015) or (z > 0.42 and x < -0.04):
        del_verts.add(v)
    # 腹前悬空矩形字板（y 明显突出在胸腹之前，或位于右下角平直竖板）
    elif (y < -0.155 and -0.82 < z < 0.02 and -0.16 < x < 0.34):
        del_verts.add(v)

print(f"[SURGERY] Deleting {len(del_verts)} backdrop plate verts out of {len(bm.verts)} ...")
bmesh.ops.delete(bm, geom=list(del_verts), context='VERTS')

# 清除切除后产生的全部微小孤立碎片（只保留主躯干+相连触须）
bm.verts.ensure_lookup_table()
visited = set()
islands = []
for v in bm.verts:
    if v.index in visited:
        continue
    stk = [v]
    comp = []
    visited.add(v.index)
    while stk:
        cur = stk.pop()
        comp.append(cur)
        for e in cur.link_edges:
            nb = e.other_vert(cur)
            if nb.index not in visited:
                visited.add(nb.index)
                stk.append(nb)
    islands.append(comp)

islands.sort(key=len, reverse=True)
if len(islands) > 1:
    main_n = len(islands[0])
    drop = [v for isl in islands[1:] if len(isl) < main_n * 0.03 for v in isl]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context='VERTS')
        print(f"[SURGERY] Pruned {len(drop)} detached fragments across {len(islands)-1} islands")

# 封口平滑（让切面无缝闭合不露空洞）
open_edges = [e for e in bm.edges if e.is_boundary]
if open_edges:
    try:
        bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)
    except Exception:
        pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(m.data)
bm.free()

for p in m.data.polygons:
    p.use_smooth = True

# 导出纯净好莱坞终极雕刻巨兽 monster_master.glb
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True)
print(f"[SURGERY OK] Saved clean monster_master.glb ({os.path.getsize(OUT_GLB)//1024} KB, {len(m.data.polygons):,} polys)")

# 立刻用新版好莱坞电影生物着色器实拍 Cycles OptiX 验货图！
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.refresh_devices()
for d in prefs.devices: d.use = (d.type == 'OPTIX')
scene.cycles.device = 'GPU'; scene.cycles.samples = 32; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.render.resolution_x = 960; scene.render.resolution_y = 720

# 清理原导入，用 fx.import_hunyuan_sculpt 正式测试导入
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; scene.render.engine = 'CYCLES'; scene.cycles.device = 'GPU'
scene.cycles.samples = 32; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.render.resolution_x = 960; scene.render.resolution_y = 720

mat_mon = fx.make_film_monster_shader()
root = fx.import_hunyuan_sculpt(OUT_GLB, target_height=2.6, loc=(0, 0, 0), rot_z=0.0, name="MonsterTest", material=mat_mon)

for nm, loc, col, eng in [
    ('Key',  (2.4, -3.0, 2.2), (1.0, 0.85, 0.78), 180),
    ('RimB', (-2.4, 2.0, 2.6), (0.28, 0.72, 1.0), 420),
    ('RimR', (2.0,  1.8, 1.4), (1.0, 0.08, 0.10), 260),
]:
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = eng; ld.color = col; ld.size = 1.6
    lo = bpy.data.objects.new(nm, ld); lo.location = loc; scene.collection.objects.link(lo)
    trk = lo.constraints.new('TRACK_TO'); trk.target = root; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'

cd = bpy.data.cameras.new('Cam'); cd.lens = 46
co = bpy.data.objects.new('Cam', cd); co.location = (0.45, -3.7, 1.45); scene.collection.objects.link(co)
tgt = bpy.data.objects.new('Tgt', None); tgt.location = (0, 0, 1.32); scene.collection.objects.link(tgt)
trk = co.constraints.new('TRACK_TO'); trk.target = tgt; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
scene.camera = co
w = bpy.data.worlds.new('W'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.008, 0.014, 0.025, 1)
scene.world = w
scene.render.filepath = IMG_MON
bpy.ops.render.render(write_still=True)

# 顺便拍 zombie_stage2.glb 验货图
bpy.data.objects.remove(root, do_unlink=True)
for o in list(bpy.data.objects):
    if o.type == 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)
mat_z2 = fx.make_film_zombie_shader(stage=2)
rz2 = fx.import_hunyuan_sculpt(r"E:\Desktop\雨烬网站\cinema\highpoly_import\zombie_stage2.glb", target_height=2.2, loc=(0, 0, 0), name="Z2Test", material=mat_z2)
co.location = (0.35, -3.4, 1.15); tgt.location = (0, 0, 1.10)
scene.render.filepath = IMG_Z2
bpy.ops.render.render(write_still=True)
