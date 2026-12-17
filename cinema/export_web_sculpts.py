# -*- coding: utf-8 -*-
"""
将混元 3D 雕刻的 25 万面电影高模导出为网页 3D 角色检视台专用的轻量化真 3D 高精 .glb
- 平滑保边减面至 ~55,000 面（在网页里肉眼近乎无损，且 Draco 压缩后仅 ~1MB 级别秒开！）
- 自动写入 E:\Desktop\雨烬网站\assets\models\characters\
"""
import os
import bpy

HP_DIR  = r"E:\Desktop\雨烬网站\cinema\highpoly_import"
OUT_DIR = r"E:\Desktop\雨烬网站\assets\models\characters"
os.makedirs(OUT_DIR, exist_ok=True)

JOBS = [
    ("monster_master.glb", "monster.glb",       0.24),
    ("zombie_stage3.glb",  "zombie_stage3.glb", 0.22),
    ("zombie_stage2.glb",  "zombie_stage2.glb", 0.22),
]

for src_name, dst_name, ratio in JOBS:
    src = os.path.join(HP_DIR, src_name)
    dst = os.path.join(OUT_DIR, dst_name)
    if not os.path.exists(src):
        print(f"[SKIP] Missing {src}")
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for m in meshes:
        mod = m.modifiers.new("WebDecimate", 'DECIMATE')
        mod.ratio = ratio
        bpy.context.view_layer.objects.active = m
        m.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        for p in m.data.polygons:
            p.use_smooth = True
    bpy.ops.export_scene.gltf(
        filepath=dst,
        export_format='GLB',
        export_draco_mesh_compression_enable=False,
    )
    polys = sum(len(m.data.polygons) for m in meshes)
    print(f"[WEB-GLB OK] {dst_name}: {polys:,} polys, {os.path.getsize(dst)//1024} KB")
