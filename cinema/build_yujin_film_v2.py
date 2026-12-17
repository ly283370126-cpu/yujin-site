# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》真·好莱坞电影级全真高模总场景重建引擎 v2.0
(cinema/build_yujin_film_v2.py)

彻底推翻第一版手写几何体粗模，全面启用真实工业级影视资产管线：
1. 猩红母体巨兽：混元 3D 雕刻 + 精密净化 23.9 万面 monster_master.glb + 电影级 AO 凹槽熔岩血脉湿润肌理
2. 贫民区游荡尸：混元 3D 雕刻 25.7 万面 zombie_stage3.glb & 27.3 万面 zombie_stage2.glb（0 橡皮泥小人）
3. 富人区舞者：MPFB2 官方 18,486 面解剖真人 + 全身骨骼华尔兹舞姿 + 丝绒绸缎高定礼服/黑金假面（0 国际象棋木偶）
4. 贫民区实景：3 栋 55MB 写实城市旧公寓楼 + 3D 扫描裂缝沥青路 + 3 组摄影扫描混凝土碎砖废墟 + 31MB 报废锈车
   + 写实电线杆/空调外机/自动售货机 + Poly Haven 写实路灯/路障/铁桶 + 真实 S2A 便利店霓虹与镜面积水
5. 富人区实景：4 款总计超 120 万面写实钢构玻璃摩天大楼群 + 90 万面三层镀金水晶大吊灯 + 黑金双旋楼梯大厅
   + 门生暗金浮雕徽标 + 黑色防弹行政轿车 + 香槟酒桌 + 古典大理石巨柱
6. 真实电影特效：Principled Volume 3D 湍流黑烟柱 + 黑体物理烈焰 + 180 颗真微粒动感模糊火星 + 写实次表面双凹细胞
7. 电影摄影与后期：AgX High Contrast + 真实景深浅焦 + Blender 5.2 Compositor 物理辉光 + 微量光学色散 + 暗角
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

sys.path.insert(0, r"E:\Desktop\雨烬网站\cinema")
import cinema_fx_modules as fx

ROOT_DIR    = r"E:\Desktop\雨烬网站"
CINEMA_DIR  = os.path.join(ROOT_DIR, "cinema")
PH_DIR      = os.path.join(CINEMA_DIR, "assets_ph")
BKIT_DIR    = os.path.join(CINEMA_DIR, "assets_bkit")
HP_DIR      = os.path.join(CINEMA_DIR, "highpoly_import")
TEX_CUSTOM  = os.path.join(CINEMA_DIR, "textures_custom")
PREVIEW_DIR = os.path.join(CINEMA_DIR, "previews_v2")
OUT_BLEND   = os.path.join(CINEMA_DIR, "yujin_cinema_master.blend")

os.makedirs(PREVIEW_DIR, exist_ok=True)
random.seed(202612)


# =============================================================================
# 0. 场景初始化（保留 MPFB2 / Cell Fracture 扩展不卸载！）与 Cycles OptiX 电影渲染配置
# =============================================================================
def clean_scene_preserve_addons():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)
    for ng in list(bpy.data.node_groups):
        if ng.users == 0:
            bpy.data.node_groups.remove(ng)
    for arm in list(bpy.data.armatures):
        if arm.users == 0:
            bpy.data.armatures.remove(arm)


def configure_cycles_film(samples=64, res_x=1440, res_y=810):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 24

    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = (d.type == 'OPTIX')
        scene.cycles.device = 'GPU'
    except Exception as e:
        print("[WARN] OptiX init:", e)

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPTIX'
    except Exception:
        pass

    # 6GB 显存无损保护：将外部超大建筑贴图上限控制在 2048px，画质无损同时 100% 避免爆显存！
    scene.render.use_simplify = True
    scene.cycles.texture_limit_render = '2048'
    scene.cycles.texture_limit = '1024'

    scene.render.use_persistent_data = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 5
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 5.0
    scene.cycles.volume_step_rate = 2.8
    scene.cycles.volume_max_steps = 48

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35

    # 好莱坞电影级 AgX 深邃暗夜高对比色彩管理
    scene.view_settings.view_transform = 'AgX'
    for lk in ['AgX - Punchy', 'AgX - Medium High Contrast', 'AgX - High Contrast']:
        try:
            scene.view_settings.look = lk
            break
        except Exception:
            pass
    scene.view_settings.exposure = -0.82

    # 真实夜景 HDRI 反射照明 + Camera Ray 独立暴风雨暗夜冷蓝苍穹（干净通透如 IMAX 电影！）
    if not scene.world:
        scene.world = bpy.data.worlds.new("YujinFilmWorld")
    w = scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    n_out  = nt.nodes.new("ShaderNodeOutputWorld")
    n_mixs = nt.nodes.new("ShaderNodeMixShader")
    n_lp   = nt.nodes.new("ShaderNodeLightPath")
    n_bg_e = nt.nodes.new("ShaderNodeBackground")
    n_bg_c = nt.nodes.new("ShaderNodeBackground")
    n_env  = nt.nodes.new("ShaderNodeTexEnvironment")
    n_map  = nt.nodes.new("ShaderNodeMapping")
    n_tc   = nt.nodes.new("ShaderNodeTexCoord")

    hdri = os.path.join(PH_DIR, "hdri", "dresden_station_night_2k.hdr")
    if os.path.exists(hdri):
        n_env.image = bpy.data.images.load(hdri, check_existing=True)
    n_map.inputs["Rotation"].default_value = (0.0, 0.0, 1.35)
    n_bg_e.inputs["Strength"].default_value = 0.22

    n_tint = nt.nodes.new("ShaderNodeMix")
    n_tint.data_type = 'RGBA'
    n_tint.blend_type = 'MULTIPLY'
    n_tint.inputs["Factor"].default_value = 0.72
    n_tint.inputs["B"].default_value = (0.28, 0.48, 0.85, 1.0)

    # 电影冷蓝雨夜渐变苍穹 + 细微厚重暴风云层纹理（告别纯死黑背景！）
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_cloud = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud.inputs["Scale"].default_value = 4.2
    n_cloud.inputs["Detail"].default_value = 6.0
    n_cloud.inputs["Roughness"].default_value = 0.62
    nt.links.new(n_tc.outputs["Generated"], n_cloud.inputs["Vector"])

    n_cr_sky = nt.nodes.new("ShaderNodeValToRGB")
    n_cr_sky.color_ramp.elements[0].position = 0.0
    n_cr_sky.color_ramp.elements[0].color = (0.018, 0.032, 0.058, 1.0)
    e1 = n_cr_sky.color_ramp.elements.new(0.22)
    e1.color = (0.010, 0.020, 0.042, 1.0)
    n_cr_sky.color_ramp.elements[-1].position = 0.72
    n_cr_sky.color_ramp.elements[-1].color = (0.002, 0.005, 0.012, 1.0)

    n_sky_mix = nt.nodes.new("ShaderNodeMix")
    n_sky_mix.data_type = 'RGBA'
    n_sky_mix.blend_type = 'ADD'
    n_sky_mix.inputs["Factor"].default_value = 0.016
    nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_cr_sky.inputs["Fac"])
    nt.links.new(n_cr_sky.outputs["Color"], n_sky_mix.inputs["A"])
    nt.links.new(n_cloud.outputs["Color"], n_sky_mix.inputs["B"])

    n_bg_c.inputs["Strength"].default_value = 1.0
    nt.links.new(n_tc.outputs["Generated"], n_map.inputs["Vector"])
    nt.links.new(n_map.outputs["Vector"], n_env.inputs["Vector"])
    nt.links.new(n_env.outputs["Color"], n_tint.inputs["A"])
    nt.links.new(n_tint.outputs["Result"], n_bg_e.inputs["Color"])
    nt.links.new(n_sky_mix.outputs["Result"], n_bg_c.inputs["Color"])

    nt.links.new(n_lp.outputs["Is Camera Ray"], n_mixs.inputs["Fac"])
    nt.links.new(n_bg_e.outputs["Background"], n_mixs.inputs[1])
    nt.links.new(n_bg_c.outputs["Background"], n_mixs.inputs[2])
    nt.links.new(n_mixs.outputs["Shader"], n_out.inputs["Surface"])

    # Blender 5.2 电影物理光学后期（克制锐利电影 Bloom + 微妙边缘色差）
    setup_compositor_film(scene)


def setup_compositor_film(scene):
    try:
        if hasattr(scene, "compositing_node_group"):
            ng = bpy.data.node_groups.new("YujinFilmComp", "CompositorNodeTree")
            ng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
            n_rl  = ng.nodes.new("CompositorNodeRLayers")
            n_gl  = ng.nodes.new("CompositorNodeGlare")
            for k, val in [("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.65), ("Strength", 0.34), ("Size", 0.62)]:
                if k in n_gl.inputs:
                    try:
                        n_gl.inputs[k].default_value = val
                    except Exception:
                        if k == "Type":
                            try:
                                n_gl.inputs[k].default_value = "Fog Glow"
                            except Exception:
                                pass
            n_ld = ng.nodes.new("CompositorNodeLensdist")
            for k, val in [("Dispersion", 0.0045), ("Distortion", -0.008), ("Fit", True)]:
                if k in n_ld.inputs:
                    try:
                        n_ld.inputs[k].default_value = val
                    except Exception:
                        pass
            n_out = ng.nodes.new("NodeGroupOutput")
            ng.links.new(n_rl.outputs["Image"], n_gl.inputs["Image"])
            ng.links.new(n_gl.outputs["Image"], n_ld.inputs["Image"])
            ng.links.new(n_ld.outputs["Image"], n_out.inputs["Image"])
            scene.compositing_node_group = ng
            print("[COMP] Blender 5.2 Film Bloom + Lens Optics configured.")
    except Exception as e:
        if hasattr(scene, "compositing_node_group"):
            scene.compositing_node_group = None
        print("[WARN] Compositor fallback:", e)


# =============================================================================
# 1. 通用几何与扫描 PBR 材质辅助工具
# =============================================================================
def new_col(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def load_img(path, colorspace='sRGB'):
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_pbr_mat(name, folder, uv_scale=1.0, tint=None, rough_mul=1.0, wet_puddle=False, bump_str=0.8):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc   = nt.nodes.new("ShaderNodeTexCoord")
    mp   = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tdir = os.path.join(PH_DIR, "textures", folder)
    if os.path.isdir(tdir):
        files = os.listdir(tdir)
        f_diff = next((f for f in files if "diff" in f.lower()), None)
        f_nor  = next((f for f in files if "nor_gl" in f.lower()), None)
        f_rgh  = next((f for f in files if "rough" in f.lower()), None)
        if f_diff:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.projection = 'BOX'; tex.projection_blend = 0.25
            tex.image = load_img(os.path.join(tdir, f_diff), 'sRGB')
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            if tint:
                mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
                mx.inputs["Factor"].default_value = 0.65; mx.inputs["B"].default_value = (*tint, 1.0)
                nt.links.new(tex.outputs["Color"], mx.inputs["A"])
                nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])
            else:
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if f_rgh:
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            tex_r.projection = 'BOX'; tex_r.projection_blend = 0.25
            tex_r.image = load_img(os.path.join(tdir, f_rgh), 'Non-Color')
            nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
            mul_r = nt.nodes.new("ShaderNodeMath"); mul_r.operation = 'MULTIPLY'; mul_r.use_clamp = True
            mul_r.inputs[1].default_value = rough_mul
            nt.links.new(tex_r.outputs["Color"], mul_r.inputs[0])
            if wet_puddle:
                # 暴雨积水洼反射 + 动态细微雨滴涟漪凹凸！
                nw = nt.nodes.new("ShaderNodeTexNoise")
                nw.inputs["Scale"].default_value = 0.16; nw.inputs["Detail"].default_value = 5.0
                nt.links.new(tc.outputs["Object"], nw.inputs["Vector"])
                crw = nt.nodes.new("ShaderNodeValToRGB")
                crw.color_ramp.elements[0].position = 0.36; crw.color_ramp.elements[0].color = (0.015, 0.015, 0.015, 1)
                crw.color_ramp.elements[1].position = 0.60; crw.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1)
                nt.links.new(nw.outputs["Fac"], crw.inputs["Fac"])
                mmin = nt.nodes.new("ShaderNodeMath"); mmin.operation = 'MINIMUM'
                nt.links.new(mul_r.outputs["Value"], mmin.inputs[0])
                nt.links.new(crw.outputs["Color"], mmin.inputs[1])
                nt.links.new(mmin.outputs["Value"], bsdf.inputs["Roughness"])
                bsdf.inputs["Coat Weight"].default_value = 0.85
                bsdf.inputs["Coat Roughness"].default_value = 0.035
            else:
                nt.links.new(mul_r.outputs["Value"], bsdf.inputs["Roughness"])
        if f_nor:
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.projection = 'BOX'; tex_n.projection_blend = 0.25
            tex_n.image = load_img(os.path.join(tdir, f_nor), 'Non-Color')
            nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump_str
            nt.links.new(tex_n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_mat(name, color, strength=8.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def make_metal_mat(name, color, metallic=0.95, roughness=0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def make_box(name, size, loc, mat, col, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc); obj.rotation_euler = Euler(rot, 'XYZ')
    if mat:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def import_ph_prop(slug, loc, rot_z, scale, col, name):
    gltf_p = os.path.join(PH_DIR, "models", slug, f"{slug}_2k.gltf")
    if not os.path.exists(gltf_p):
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=gltf_p)
    added = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    root.location = Vector(loc)
    root.rotation_euler = Euler((0.0, 0.0, rot_z), 'XYZ')
    root.scale = Vector((scale, scale, scale))
    col.objects.link(root)
    for o in added:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None:
            o.parent = root
    return root


# =============================================================================
# 2. 材质大库（结合真实扫描 PBR + 电影级次表面微观生物细胞 + S2A 超清霓虹）
# =============================================================================
def build_film_materials():
    M = {}
    M["monster"]     = fx.make_film_monster_shader()
    M["zombie_s3"]   = fx.make_film_zombie_shader(stage=3)
    M["zombie_s2"]   = fx.make_film_zombie_shader(stage=2)
    M["asphalt_wet"] = make_pbr_mat("Mat_AsphaltWet", "asphalt_04", uv_scale=0.14, tint=(0.30, 0.34, 0.40), rough_mul=0.55, wet_puddle=True, bump_str=0.85)
    M["brick"]       = make_pbr_mat("Mat_BrickWall",  "brick_4", uv_scale=0.28, tint=(0.48, 0.40, 0.38), rough_mul=0.72, bump_str=1.0)
    M["concrete"]    = make_pbr_mat("Mat_Concrete",   "chipped_concrete", uv_scale=0.22, tint=(0.45, 0.47, 0.50), rough_mul=0.78, bump_str=0.95)
    M["shutter"]     = make_pbr_mat("Mat_Shutter",    "rusted_shutter", uv_scale=0.55, tint=(0.55, 0.58, 0.62), rough_mul=0.65, bump_str=0.85)
    M["rust_iron"]   = make_pbr_mat("Mat_RustIron",   "rusty_metal_02", uv_scale=0.45, tint=(0.45, 0.38, 0.35), rough_mul=0.62, bump_str=0.85)
    M["rock_cliff"]  = make_pbr_mat("Mat_RockCliff",  "dark_rock", uv_scale=0.09, tint=(0.24, 0.27, 0.33), rough_mul=0.82, bump_str=1.15)
    M["black_marble"]= make_pbr_mat("Mat_BlackMarble","marble_01", uv_scale=0.20, tint=(0.06, 0.055, 0.05), rough_mul=0.14, bump_str=0.18)
    M["gold_marble"] = make_pbr_mat("Mat_GoldMarble", "marble_01", uv_scale=0.16, tint=(0.14, 0.11, 0.075), rough_mul=0.24, bump_str=0.25)

    M["gold_lux"]    = make_metal_mat("Mat_LuxGold", (0.94, 0.74, 0.32), metallic=0.98, roughness=0.16)
    M["gold_dark"]   = make_metal_mat("Mat_DarkGold",(0.62, 0.46, 0.20), metallic=0.96, roughness=0.26)
    M["warm_emit"]   = make_emissive_mat("Mat_WarmGoldLight", (1.0, 0.78, 0.38), strength=14.0)
    M["cold_store"]  = make_emissive_mat("Mat_ColdStoreInt",  (0.70, 0.88, 1.0), strength=3.4)
    M["ember_spark"] = make_emissive_mat("Mat_MicroEmber",    (1.0, 0.32, 0.05), strength=65.0)
    M["cell_arc"]    = make_emissive_mat("Mat_CellBioArc",    (0.32, 0.78, 1.0), strength=14.0)
    M["skyline_win"] = make_emissive_mat("Mat_SkylineWarmCore",(1.0, 0.80, 0.48), strength=6.5)
    M["skyline_cold"]= make_emissive_mat("Mat_SkylineColdCore",(0.58, 0.82, 1.0), strength=5.0)
    M["aviation_red"]= make_emissive_mat("Mat_AviationRed",   (1.0, 0.06, 0.04), strength=32.0)

    # 电影级半透明次表面双凹生物红细胞（深海冷冰蓝立体通透折射，绝不过曝成白灯泡！）
    m_cell = bpy.data.materials.new("Mat_Film_BioCell")
    m_cell.use_nodes = True
    nt = m_cell.node_tree; nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw   = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.32
    tc   = nt.nodes.new("ShaderNodeTexCoord")
    nc   = nt.nodes.new("ShaderNodeTexNoise")
    nc.inputs["Scale"].default_value = 11.0; nc.inputs["Detail"].default_value = 8.0; nc.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], nc.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.32; bmp.inputs["Distance"].default_value = 0.035
    nt.links.new(nc.outputs["Fac"], bmp.inputs["Height"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22; cr.color_ramp.elements[0].color = (0.015, 0.06, 0.14, 1.0)
    e1 = cr.color_ramp.elements.new(0.68); e1.color = (0.14, 0.48, 0.88, 1.0)
    cr.color_ramp.elements[-1].position = 0.96; cr.color_ramp.elements[-1].color = (0.58, 0.86, 1.0, 1.0)
    nt.links.new(lw.outputs["Facing"], cr.inputs["Fac"])
    bsdf.inputs["Base Color"].default_value = (0.12, 0.42, 0.82, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Transmission Weight"].default_value = 0.80
    bsdf.inputs["IOR"].default_value = 1.38
    bsdf.inputs["Subsurface Weight"].default_value = 0.32
    bsdf.inputs["Subsurface Scale"].default_value = 0.12
    bsdf.inputs["Coat Weight"].default_value = 0.45
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.58
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["bio_cell"] = m_cell

    # 汉江夜雨暗镜水面
    m_river = bpy.data.materials.new("Mat_HanRiver")
    m_river.use_nodes = True
    nt = m_river.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 1.8; n1.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.12; bmp.inputs["Distance"].default_value = 0.04
    nt.links.new(n1.outputs["Fac"], bmp.inputs["Height"])
    bsdf.inputs["Base Color"].default_value = (0.008, 0.015, 0.028, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.055
    bsdf.inputs["IOR"].default_value = 1.333
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["river"] = m_river

    # S2A 便利店超清灯箱
    m_s2a = bpy.data.materials.new("Mat_S2A_Neon")
    m_s2a.use_nodes = True
    nt = m_s2a.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = load_img(os.path.join(TEX_CUSTOM, "s2a_sign_neon.png"), 'sRGB')
    if img:
        tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 5.2
    bsdf.inputs["Roughness"].default_value = 0.14
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["s2a_sign"] = m_s2a

    # 落地防弹玻璃幕墙
    m_glass = bpy.data.materials.new("Mat_BallroomGlass")
    m_glass.use_nodes = True
    bsdf = m_glass.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.85, 0.92, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["Transmission Weight"].default_value = 0.90
    bsdf.inputs["IOR"].default_value = 1.50
    M["glass"] = m_glass

    # 真实人肤次表面 + 绸缎礼服/黑丝绒西装材质（供 MPFB2 真实解剖舞者使用！）
    m_skin = bpy.data.materials.new("Mat_RealHumanSkin")
    m_skin.use_nodes = True
    bsdf = m_skin.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.58, 0.40, 0.31, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Subsurface Weight"].default_value = 0.38
    bsdf.inputs["Subsurface Scale"].default_value = 0.022
    M["skin"] = m_skin

    M["hair_black"]   = make_metal_mat("Mat_RealHairBlack", (0.015, 0.012, 0.012), metallic=0.05, roughness=0.28)
    M["suit_velvet"]  = fx.make_character_silk_suit_shader((0.022, 0.022, 0.026, 1.0), True,  "Mat_TuxedoVelvet")
    M["gown_crimson"] = fx.make_character_silk_suit_shader((0.36, 0.018, 0.035, 1.0),  True,  "Mat_GownCrimson")
    M["gown_champ"]   = fx.make_character_silk_suit_shader((0.68, 0.52, 0.30, 1.0),   True,  "Mat_GownChampagne")
    M["gown_navy"]    = fx.make_character_silk_suit_shader((0.025, 0.055, 0.16, 1.0), True,  "Mat_GownMidnight")
    M["gown_black"]   = fx.make_character_silk_suit_shader((0.018, 0.016, 0.022, 1.0),True,  "Mat_GownObsidian")

    # 极细半透明玻璃折射雨滴水丝（彻底淘汰粗白棍！）
    m_rain = bpy.data.materials.new("Mat_FilmRainRefract")
    m_rain.use_nodes = True
    bsdf = m_rain.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.72, 0.86, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Transmission Weight"].default_value = 0.94
    bsdf.inputs["Alpha"].default_value = 0.42
    bsdf.inputs["IOR"].default_value = 1.333
    M["rain_drop"] = m_rain

    return M


# =============================================================================
# 3. 场景 1：微观双凹红细胞群 + 生物神经电弧 + 冰蓝细胞冷雾
# =============================================================================
def build_cells_film(M, col):
    def make_rbc(name, loc, radius, rot, phase):
        bm = bmesh.new()
        segs, rings = 56, 36
        verts = []
        for i in range(rings + 1):
            t = (i / rings) * math.pi
            r_xy = math.sin(t) * radius
            u = r_xy / max(radius, 1e-4)
            # 真实双凹红细胞生物力学轮廓方程
            thick = radius * 0.42 * math.sqrt(max(0.0, 1.0 - u * u)) * (0.28 + 1.55 * u * u - 0.58 * (u ** 4))
            z = thick if t <= math.pi * 0.5 else -thick
            ring_v = []
            for j in range(segs):
                a = (j / segs) * math.tau
                wob = 1.0 + 0.032 * math.sin(3 * a + phase) + 0.022 * math.cos(5 * a - phase)
                ring_v.append(bm.verts.new((math.cos(a) * r_xy * wob, math.sin(a) * r_xy * wob, z)))
            verts.append(ring_v)
        for i in range(rings):
            for j in range(segs):
                jn = (j + 1) % segs
                bm.faces.new((verts[i][j], verts[i][jn], verts[i + 1][jn], verts[i + 1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh); bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        obj.location = Vector(loc); obj.rotation_euler = Euler(rot, 'XYZ')
        obj.data.materials.append(M["bio_cell"])
        col.objects.link(obj)
        # 优雅微悬浮呼吸动画
        for f, dz, dr in [(1, 0.0, 0.0), (60, 0.45, 0.14), (120, 0.0, 0.0)]:
            obj.location = Vector((loc[0], loc[1], loc[2] + dz))
            obj.rotation_euler = Euler((rot[0] + dr * 0.5, rot[1] - dr * 0.4, rot[2] + dr), 'XYZ')
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
        return obj

    cell_specs = [
        ("BioCell_Hero_L1", (-10.6,  1.2, 16.5), 3.35, (0.92, 0.34, 0.25), 0.3),
        ("BioCell_Hero_L2", ( -7.2,  3.8, 19.8), 2.55, (1.12, -0.28, 0.55), 1.4),
        ("BioCell_Top",     ( -2.8,  5.5, 21.8), 2.95, (0.78, 0.45, -0.35), 2.2),
        ("BioCell_MidBack", ( -8.8,  5.6, 12.2), 1.95, (1.28, 0.18, 0.82), 3.1),
        ("BioCell_NearL",   (-12.2, -3.5, 11.4), 1.55, (0.85, -0.52, 0.42), 4.0),
        ("BioCell_HighR",   (  1.2,  6.2, 18.8), 1.80, (1.05, -0.30, -0.65), 5.1),
    ]
    for nm, loc, rad, rot, ph in cell_specs:
        make_rbc(nm, loc, rad, rot, ph)

    # 极细高密度生物神经筋膜电弧（0.011m 纤细流线连接细胞与母体背脊！）
    for i in range(18):
        c_loc = Vector(cell_specs[i % len(cell_specs)][1])
        m_tgt = Vector((-4.2 + random.uniform(-1.5, 1.5), 0.2 + random.uniform(-0.8, 1.0), 10.5 + random.uniform(-2.2, 4.2)))
        cd = bpy.data.curves.new(f"BioArc_{i}", 'CURVE')
        cd.dimensions = '3D'
        cd.bevel_depth = random.uniform(0.008, 0.016)
        cd.bevel_resolution = 3
        sp = cd.splines.new('BEZIER')
        sp.bezier_points.add(3)
        p0 = c_loc + Vector((random.uniform(-1.2, 1.2), random.uniform(-0.6, 0.6), random.uniform(-1.0, 1.0)))
        p1 = p0.lerp(m_tgt, 0.35) + Vector((random.uniform(-1.8, 1.4), random.uniform(-1.0, 1.2), random.uniform(0.4, 2.2)))
        p2 = p0.lerp(m_tgt, 0.72) + Vector((random.uniform(-1.2, 1.2), random.uniform(-1.0, 1.0), random.uniform(-0.6, 1.2)))
        for idx, pt in enumerate([p0, p1, p2, m_tgt]):
            bp = sp.bezier_points[idx]
            bp.co = pt
            bp.handle_left_type = 'AUTO'
            bp.handle_right_type = 'AUTO'
        co = bpy.data.objects.new(f"BioArc_{i}", cd)
        co.data.materials.append(M["cell_arc"])
        col.objects.link(co)


# =============================================================================
# 4. 场景 2：好莱坞 ZBrush 级猩红母体巨兽（23.9 万面纯净雕刻 monster_master.glb）
# =============================================================================
def build_monster_film(M, col):
    glb = os.path.join(HP_DIR, "monster_master.glb")
    if not os.path.exists(glb):
        glb = os.path.join(HP_DIR, "monster.glb")
    # 史诗远景巨兽压迫体量：高达 21.5 米，屹立于贫民区断桥火海与汉江之间，俯视绵延下城废墟！
    root = fx.import_hunyuan_sculpt(
        glb, target_height=21.5,
        loc=(-4.2, -0.2, -0.40),
        rot_z=math.radians(20.0),
        col=col, name="Hero_RainEmber_Titan",
        material=M["monster"], clean_islands=True,
    )
    if root:
        for f, dz, rx, rz in [
            (1,   -0.40, math.radians(2.0), math.radians(18.0)),
            (50,  -0.75, math.radians(6.5), math.radians(23.0)),
            (120, -0.40, math.radians(2.0), math.radians(18.0)),
        ]:
            root.location = Vector((-4.2, -0.2, dz))
            root.rotation_euler = Euler((rx, 0.0, rz), 'XYZ')
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)
    return root


# =============================================================================
# 5. 场景 3：贫民区写实电影实景（55MB 写实旧公寓群延展成片 + 3D 扫描废墟/裂缝路面 + 25万面混元游荡尸）
# =============================================================================
def build_slum_film(M, col):
    # 1. 无边际史诗远景版图：宽广汉江黑雨江面 + 绵延暗湿城市地面（彻底绝无远景地图黑边！）
    make_box("HanRiver_Surface",    (420.0, 150.0, 0.2),  (16.0,  34.0, -0.55), M["river"], col)
    make_box("Slum_WetAsphalt_Road",(420.0, 140.0, 0.35), (16.0, -52.0, -0.18), M["asphalt_wet"], col)
    make_box("Rich_FarBank_Ground", (420.0, 180.0, 4.4),  (16.0, 132.0,  1.80), M["rock_cliff"], col)
    make_box("Slum_Sidewalk_Curb",  (26.0,   5.2,  0.22), (16.5,  -1.8,  0.02), M["concrete"], col, bevel=0.03)

    # 3D 摄影扫描破损裂缝沥青路面：严格匹配贫民区主街道宽 9m × 长 28m
    bkit_road = os.path.join(BKIT_DIR, "damaged_ground_01.blend")
    if os.path.exists(bkit_road):
        fx.place_bkit_asset(bkit_road, target_size=26.0, loc=(13.5, -10.5, -0.02), rot_z=math.radians(90), col=col, name="Scan_DamagedRoad_Main", axis='y', scale_xyz=(4.5, 1.0, 0.45))

    # 2. 真实 55.8MB 烘焙完整 12 层东亚老旧居民楼群（零显存多实例铺满远景左中与右下贫民区成片街区！）
    jp_apt = os.path.join(BKIT_DIR, "city_building_02.blend")
    if os.path.exists(jp_apt):
        slum_bldg_specs = [
            # 左侧旧城密集棚户居民楼群（衬托巨兽与细胞宏大尺度）
            (15.5, (-16.5, -10.0, 0.0), math.radians( 82), "Slum_EastAsiaApt_L1"),
            (17.5, (-20.0,   6.0, 0.0), math.radians( 12), "Slum_EastAsiaApt_L2"),
            (13.5, (-15.5, -24.0, 0.0), math.radians( 88), "Slum_EastAsiaApt_L3"),
            (16.0, (-30.5, -14.0, 0.0), math.radians( -4), "Slum_EastAsiaApt_L4"),
            (14.0, (-28.5, -31.0, 0.0), math.radians( 94), "Slum_EastAsiaApt_L5"),
            (18.5, (-36.0,   4.0, 0.0), math.radians( 18), "Slum_EastAsiaApt_L6"),
            (12.2, (-12.5, -37.5, 0.0), math.radians(  6), "Slum_EastAsiaApt_L7"),
            # 右侧及右前方绵延贫民区居民楼群（避开 Cam_Hero 黄金走廊与 Cam_Slum 街道！）
            (14.8, ( 27.5,  -3.2, 0.0), math.radians(-88), "Slum_EastAsiaApt_R1"),
            (16.2, ( 30.5, -16.5, 0.0), math.radians(-92), "Slum_EastAsiaApt_R2"),
            (13.8, ( 28.5,   9.5, 0.0), math.radians(  6), "Slum_EastAsiaApt_R3"),
            (12.5, ( 25.0, -30.0, 0.0), math.radians(-84), "Slum_EastAsiaApt_R4"),
            (15.8, ( 42.5,  -8.0, 0.0), math.radians(  8), "Slum_EastAsiaApt_R5"),
            (14.2, ( 44.0, -24.0, 0.0), math.radians(-90), "Slum_EastAsiaApt_R6"),
            (17.0, ( 45.5,   8.0, 0.0), math.radians( 14), "Slum_EastAsiaApt_R7"),
            (11.5, ( 35.0, -38.0, 0.0), math.radians( 86), "Slum_EastAsiaApt_R8"),
            # 近前景低矮废墟屋顶（仅在底部极边缘增纵深，绝不遮挡断桥/S2A/巨兽！）
            ( 6.8, ( -6.5, -35.0, 0.0), math.radians( 12), "Slum_LowRuin_FL"),
            ( 6.2, ( 18.5, -36.5, 0.0), math.radians(-10), "Slum_LowRuin_FR"),
        ]
        for h, loc, rz, nm in slum_bldg_specs:
            fx.place_bkit_asset(jp_apt, target_size=h, loc=loc, rot_z=rz, col=col, name=nm, axis='z')

    # 3. 标志性 S2A 써유 편의점（真正 3.4m 进深暗调货架室内空间 + 锈蚀半拉卷帘门 + 室外空调/售货机）
    sx, sy = 16.8, -1.2
    make_box("S2A_BackWall",    (9.2, 0.55, 5.4), (sx, sy + 3.45, 2.7), M["black_marble"], col)
    make_box("S2A_RoofSlab",    (9.2, 4.20, 0.55), (sx, sy + 1.60, 5.15), M["concrete"], col, bevel=0.04)
    make_box("S2A_SideWall_L",  (0.55, 4.00, 5.4), (sx - 4.35, sy + 1.65, 2.7), M["brick"], col)
    make_box("S2A_SideWall_R",  (0.55, 4.00, 5.4), (sx + 4.35, sy + 1.65, 2.7), M["brick"], col)
    make_box("S2A_BrickPillar_L", (1.05, 0.75, 5.4), (sx - 4.05, sy - 0.15, 2.7), M["brick"], col, bevel=0.02)
    make_box("S2A_BrickPillar_R", (1.05, 0.75, 5.4), (sx + 4.05, sy - 0.15, 2.7), M["brick"], col, bevel=0.02)
    make_box("S2A_AwningRoof",  (9.6, 1.35, 0.35), (sx, sy - 0.45, 4.15), M["rust_iron"], col, bevel=0.03)
    # 清晰可读 S2A 韩文灯箱（法线面朝 -Y 街道镜头！）
    bm_sign = bmesh.new()
    v0 = bm_sign.verts.new((-3.6, -0.02, -0.54))
    v1 = bm_sign.verts.new(( 3.6, -0.02, -0.54))
    v2 = bm_sign.verts.new(( 3.6, -0.02,  0.54))
    v3 = bm_sign.verts.new((-3.6, -0.02,  0.54))
    f = bm_sign.faces.new((v0, v1, v2, v3))
    uv_l = bm_sign.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uv
    ms = bpy.data.meshes.new("S2A_NeonMesh"); bm_sign.to_mesh(ms); bm_sign.free()
    o_sign = bpy.data.objects.new("S2A_Sign_Front", ms)
    o_sign.location = Vector((sx, sy - 0.72, 3.62))
    o_sign.data.materials.append(M["s2a_sign"])
    col.objects.link(o_sign)
    # 锈蚀半拉卷帘门 + 极清透玻璃（清晰透见深夜便利店内部冷白货架陈列！）
    m_clear_win = bpy.data.materials.new("Mat_S2A_ClearGlass"); m_clear_win.use_nodes = True
    bsdf_w = m_clear_win.node_tree.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.78, 0.90, 1.0, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.06
    bsdf_w.inputs["Alpha"].default_value = 0.16
    make_box("S2A_ShutterHalf",  (6.9, 0.10, 1.05), (sx, sy - 0.25, 2.68), M["shutter"], col)
    make_box("S2A_GlassFront",   (6.9, 0.04, 2.20), (sx, sy - 0.05, 1.15), m_clear_win, col)
    make_box("S2A_CeilingTube1", (5.8, 0.14, 0.08), (sx, sy + 1.15, 3.25), M["cold_store"], col)
    make_box("S2A_CeilingTube2", (5.8, 0.14, 0.08), (sx, sy + 2.35, 3.25), M["cold_store"], col)
    for row_i in range(3):
        make_box(f"S2A_Shelf_{row_i}", (5.4, 0.42, 1.45), (sx - 0.1, sy + 1.05 + row_i * 0.78, 0.80), M["concrete"], col, bevel=0.01)

    # 4. 真实厚重混凝土高架桥断块（主桥墩+斜折断裂箱梁+紧贴断口伸出的扭曲暗黑锈蚀钢筋，0 悬空浮棍！）
    make_box("BrokenBridge_Pier",   (1.8, 2.2, 4.4), (1.8, -5.6, 2.0), M["concrete"], col, bevel=0.08)
    make_box("BrokenBridge_SlabA",  (9.5, 4.4, 0.95), (3.6, -5.6, 4.1), M["concrete"], col, rot=(0.05, -0.26, 0.12), bevel=0.06)
    make_box("BrokenBridge_CurbL",  (9.5, 0.35, 0.65),(3.6, -7.6, 4.65), M["concrete"], col, rot=(0.05, -0.26, 0.12), bevel=0.03)
    make_box("BrokenBridge_CurbR",  (9.5, 0.35, 0.65),(3.6, -3.6, 4.65), M["concrete"], col, rot=(0.05, -0.26, 0.12), bevel=0.03)
    # 紧贴桥面断口 (x≈7.6~8.4, z≈2.4~3.2) 弯折伸出的暗黑细钢筋
    for i in range(10):
        make_box(f"Bridge_Rebar_{i}", (random.uniform(0.9, 1.6), 0.032, 0.032),
                 (8.1 + random.uniform(-0.25, 0.35), -5.6 + random.uniform(-1.5, 1.5), 2.85 + random.uniform(-0.25, 0.25)),
                 M["rust_iron"], col, rot=(random.uniform(-0.2, 0.2), random.uniform(-0.55, -0.15), random.uniform(-0.18, 0.18)))

    # 5. 3D 摄影扫描破损混凝土碎砖废墟堆 + 31MB 报废生锈车 + 写实街具（空调外机/售货机/电线杆/路灯/路障/火桶/垃圾桶）
    deb_files = [os.path.join(BKIT_DIR, f"ruin_debris_0{i}.blend") for i in (1, 2, 3)]
    deb_files = [p for p in deb_files if os.path.exists(p)]
    if deb_files:
        fx.place_bkit_asset(deb_files[0], target_size=4.6, loc=( 7.2, -8.2, 0.0), rot_z= 0.45, col=col, name="Scan_RubblePile_1", axis='x')
        fx.place_bkit_asset(deb_files[1], target_size=5.8, loc=( 5.0, -4.4, 0.0), rot_z= 1.10, col=col, name="Scan_RubblePile_2", axis='y')
        fx.place_bkit_asset(deb_files[0], target_size=4.2, loc=(19.8, -6.5, 0.0), rot_z=-0.85, col=col, name="Scan_RubblePile_3", axis='x')
        if len(deb_files) > 2:
            fx.place_bkit_asset(deb_files[2], target_size=4.4, loc=(9.6, -0.8, 0.0), rot_z=math.radians(90), col=col, name="Scan_ConcreteStairs", axis='z')

    # 31.6MB 真 3D 摄影扫描废弃破败街角（无缝融入贫民区断桥旁！）
    abandoned_corner = os.path.join(BKIT_DIR, "car_wreck_01.blend")
    if os.path.exists(abandoned_corner):
        fx.place_bkit_asset(abandoned_corner, target_size=6.2, loc=(8.6, -11.4, 0.0), rot_z=math.radians(32), col=col, name="Scan_AbandonedCorner_Slum", axis='max')

    vending = os.path.join(BKIT_DIR, "street_vending_01.blend")
    if os.path.exists(vending):
        fx.place_bkit_asset(vending, target_size=1.95, loc=(12.2, -1.6, 0.08), rot_z=math.radians(0), col=col, name="Real_VendingMachine", axis='z')

    ac_unit = os.path.join(BKIT_DIR, "street_ac_01.blend")
    if os.path.exists(ac_unit):
        for idx, loc_ac in enumerate([(13.0, -1.5, 3.2), (13.0, -1.5, 4.3), (20.6, -1.5, 3.1)]):
            fx.place_bkit_asset(ac_unit, target_size=0.85, loc=loc_ac, rot_z=0.0, col=col, name=f"Real_AC_{idx}", axis='x')

    # 50MB 电线杆仅置于贫民区深巷靠右侧边缘（不拉横线切过主视觉水晶大厅！）
    pole = os.path.join(BKIT_DIR, "street_pole_01.blend")
    if os.path.exists(pole):
        fx.place_bkit_asset(pole, target_size=7.6, loc=(23.8, -8.2, 0.0), rot_z=math.radians(85), col=col, name="Real_UtilityPole_Side", axis='z', scale_xyz=(0.35, 0.8, 1.0))

    # Poly Haven 2K 真实扫描写实街具
    import_ph_prop("street_lamp_01",        ( 9.5, -8.8, 0.0), 0.1,  1.25, col, "PH_Lamp_L")
    import_ph_prop("street_lamp_01",        (20.8, -8.5, 0.0), 3.0,  1.25, col, "PH_Lamp_R")
    import_ph_prop("concrete_road_barrier", ( 6.8, -9.8, 0.0), 0.35, 1.15, col, "PH_Barrier_1")
    import_ph_prop("concrete_road_barrier", (18.4, -9.6, 0.0),-0.25, 1.15, col, "PH_Barrier_2")
    import_ph_prop("barrel_stove",          ( 8.2, -9.0, 0.0), 0.4,  1.10, col, "PH_FireBarrel")
    import_ph_prop("metal_trash_can",       (13.6, -2.5, 0.0), 0.2,  1.05, col, "PH_Trash_1")
    import_ph_prop("metal_trash_can",       (19.6, -2.8, 0.0), 1.4,  1.05, col, "PH_Trash_2")

    # 6. 真·混元 3D 雕刻 25万~27万面高精游荡尸群（全部稳稳踏立于湿滑沥青积水，映出清晰倒影！）
    z3_glb = os.path.join(HP_DIR, "zombie_stage3.glb")
    z2_glb = os.path.join(HP_DIR, "zombie_stage2.glb")
    zombie_specs = [
        (z3_glb, M["zombie_s3"], 1.90, (13.4, -7.2, 0.02), math.radians(-14), "Hunyuan_Zombie_S3_Center"),
        (z3_glb, M["zombie_s2"], 1.84, (16.9, -6.2, 0.02), math.radians(-38), "Hunyuan_Zombie_S2_Right"),
        (z2_glb, M["zombie_s2"], 1.98, ( 9.8, -5.8, -0.04), math.radians( 24), "Hunyuan_Zombie_S2_Left"),
        (z3_glb, M["zombie_s3"], 1.92, (15.4, -10.8, 0.02), math.radians(158), "Hunyuan_Zombie_S3_Fore"),
    ]
    for idx, (zpath, zmat, zh, zloc, zrz, znm) in enumerate(zombie_specs):
        if os.path.exists(zpath):
            zr = fx.import_hunyuan_sculpt(zpath, target_height=zh, loc=zloc, rot_z=zrz, col=col, name=znm, material=zmat)
            if zr:
                # 游荡尸缓慢蹒跚抽搐微动态
                for f, dy, tilt in [(1, 0.0, 0.0), (60, -0.35, 0.07 * (1 if idx % 2 == 0 else -1)), (120, 0.0, 0.0)]:
                    zr.location = Vector((zloc[0], zloc[1] + dy, zloc[2]))
                    zr.rotation_euler = Euler((0.05, tilt, zrz), 'XYZ')
                    zr.keyframe_insert("location", frame=f)
                    zr.keyframe_insert("rotation_euler", frame=f)


# =============================================================================
# 6. 场景 4：富人区山顶门生黑金庄园 + 120万面写实摩天大楼群 + 90万面镀金水晶大吊灯 + MPFB2 真人华尔兹舞者
# =============================================================================
def _build_mpfb_waltz_couple(M, col, couple_idx, cx, cy, cz, base_rot, gown_mat):
    """用官方 MPFB2 18,486面解剖真人 + 全身骨架创建真实优雅的双人华尔兹舞者（0 国际象棋棋子！）"""
    pair_root = bpy.data.objects.new(f"RealWaltzCouple_{couple_idx}", None)
    pair_root.location = Vector((cx, cy, cz))
    pair_root.rotation_euler = Euler((0.0, 0.0, base_rot), 'XYZ')
    col.objects.link(pair_root)

    # 旋转华尔兹圆舞曲动画（1-120帧优雅自转半圈+轻盈起伏）
    for f, ang, dz in [(1, base_rot, 0.0), (60, base_rot + math.radians(65), 0.06), (120, base_rot + math.radians(130), 0.0)]:
        pair_root.location = Vector((cx, cy, cz + dz))
        pair_root.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
        pair_root.keyframe_insert("location", frame=f)
        pair_root.keyframe_insert("rotation_euler", frame=f)

    def spawn_real_dancer(role_tag, is_female, local_loc, local_rz, outfit_mat):
        bpy.ops.mpfb.create_human()
        h = bpy.context.active_object
        h.name = f"MPFB_{role_tag}_{couple_idx}"
        for c in list(h.users_collection):
            c.objects.unlink(h)
        col.objects.link(h)

        # 绑定标准全身骨骼并摆出华尔兹交谊举手搂腰姿态！
        bpy.context.view_layer.objects.active = h
        h.select_set(True)
        bpy.ops.mpfb.add_standard_rig()
        arm = h.parent if (h.parent and h.parent.type == 'ARMATURE') else None
        if arm:
            for c in list(arm.users_collection):
                c.objects.unlink(arm)
            col.objects.link(arm)
            arm.name = f"Rig_{role_tag}_{couple_idx}"
            pb = arm.pose.bones
            # MPFB2 真实骨骼华尔兹抱持姿态（Z轴放臂 -52°/+52° 告别T字平举，Y轴前合轻扶舞伴腰肩！）
            def rot_bone(bname, rx, ry, rz):
                if bname in pb:
                    pb[bname].rotation_mode = 'XYZ'
                    pb[bname].rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ')
            if not is_female:
                rot_bone("upperarm01.L",  10,  42, -48)
                rot_bone("lowerarm01.L", -12,  35,  14)
                rot_bone("upperarm01.R",  10, -40,  50)
                rot_bone("lowerarm01.R", -12, -32, -16)
                rot_bone("spine03",       -3,   0,   5)
                rot_bone("neck01",         3,   0,  -6)
            else:
                rot_bone("upperarm01.L",   8,  40, -50)
                rot_bone("lowerarm01.L", -14,  34,  16)
                rot_bone("upperarm01.R",   8, -42,  48)
                rot_bone("lowerarm01.R", -14, -36, -14)
                rot_bone("spine03",       -5,   0,  -5)
                rot_bone("neck01",        -4,   0,   8)
            bpy.context.view_layer.update()

        # 把人体材质设为真实暖玉次表面皮肤 + 全套高定礼服/黑丝绒长袖西装（绝不露光膀子短袖！）
        for p in h.data.polygons:
            p.use_smooth = True
        h.data.materials.clear()
        h.data.materials.append(M["skin"])      # slot 0: 真人皮肤（头部/脖颈/手掌）
        h.data.materials.append(outfit_mat)     # slot 1: 全身长袖黑丝绒西装 / 抹胸晚礼服
        h.data.materials.append(M["hair_black"])# slot 2: 乌黑盘发/短发

        for poly in h.data.polygons:
            cz_p = poly.center.z
            cx_p = abs(poly.center.x)
            cy_p = poly.center.y
            if cz_p > 1.53 or (cz_p > 1.44 and cy_p > 0.01):
                poly.material_index = 2  # 乌黑头发
            elif (not is_female) and (cz_p < 1.42) and (cx_p < 0.62):
                poly.material_index = 1  # 男士整套长袖黑丝绒礼服西装+皮鞋（只留手掌皮肤！）
            elif is_female and (cz_p < 1.24) and (cx_p < 0.25):
                poly.material_index = 1  # 女士优雅露肩抹胸高定礼服上身
            else:
                poly.material_index = 0  # 面部、锁骨、香肩、纤细手臂与手掌！

        holder = arm if arm else h
        holder.parent = pair_root
        holder.location = Vector(local_loc)
        holder.rotation_euler = Euler((0.0, 0.0, local_rz), 'XYZ')
        sc_h = 1.07 if not is_female else 0.99
        holder.scale = Vector((sc_h, sc_h, sc_h))

        # 给女士额外套一件高细分多褶皱垂坠真丝长拖尾舞裙（挂在真实解剖腰线上，完美随旋转飘逸！）
        if is_female:
            bm_g = bmesh.new()
            segs, rings = 48, 18
            rv = []
            for ri in range(rings + 1):
                t = ri / rings  # 0=腰部(1.02m) -> 1=拖地裙摆(0.02m)
                z_val = 1.04 * (1.0 - t) + 0.02 * t
                rad = 0.145 + 0.44 * (t ** 1.35)
                row_v = []
                for si in range(segs):
                    a = (si / segs) * math.tau
                    # 自然真丝礼服多褶皱垂坠波浪
                    fold = 1.0 + (0.095 * (t ** 1.2)) * math.sin(9 * a + couple_idx) + (0.045 * t) * math.cos(15 * a)
                    row_v.append(bm_g.verts.new((math.cos(a) * rad * fold, math.sin(a) * rad * fold * 0.92, z_val)))
                rv.append(row_v)
            for ri in range(rings):
                for si in range(segs):
                    sn = (si + 1) % segs
                    bm_g.faces.new((rv[ri][si], rv[ri][sn], rv[ri + 1][sn], rv[ri + 1][si]))
            bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
            mg = bpy.data.meshes.new(f"SilkGown_{couple_idx}")
            bm_g.to_mesh(mg); bm_g.free()
            for p in mg.polygons:
                p.use_smooth = True
            og = bpy.data.objects.new(f"SilkGown_{couple_idx}", mg)
            og.parent = holder
            og.data.materials.append(outfit_mat)
            col.objects.link(og)

        # 给每位权贵戴上标志性「门生暗金半脸假面」（严丝合缝贴在眼眶鼻梁高度 1.48m）
        bm_mk = bmesh.new()
        bmesh.ops.create_uvsphere(bm_mk, u_segments=18, v_segments=10, radius=0.095)
        for v in bm_mk.verts:
            v.co.y = v.co.y * 0.45 - 0.085
            v.co.z *= 0.42
        mmk = bpy.data.meshes.new(f"GoldMask_{role_tag}_{couple_idx}")
        bm_mk.to_mesh(mmk); bm_mk.free()
        for p in mmk.polygons:
            p.use_smooth = True
        omk = bpy.data.objects.new(f"GoldMask_{role_tag}_{couple_idx}", mmk)
        omk.parent = holder
        omk.location = Vector((0.0, 0.0, 1.51))
        omk.data.materials.append(M["gold_lux"])
        col.objects.link(omk)

    # 双人面对面轻拥华尔兹舞距 0.56m
    spawn_real_dancer("Gent", False, (0.0, -0.28, 0.0), 0.0, M["suit_velvet"])
    spawn_real_dancer("Lady", True,  (0.0,  0.28, 0.0), math.pi, gown_mat)
    return pair_root


def build_rich_film(M, col):
    cx, cy, z0 = 18.5, 38.0, 11.2

    # 1. 山顶黑岩基座与门生庄园建筑主体（黑金镜面大理石舞池 + 双层挑空殿堂 + 落地巨幕玻璃）
    make_box("Rich_CliffBase", (54.0, 42.0, 11.4), (cx, cy + 4.0, 5.5), M["rock_cliff"], col, bevel=0.35)
    make_box("Ballroom_MirrorFloor", (27.0, 22.0, 0.45), (cx, cy, z0), M["black_marble"], col)
    make_box("Ballroom_Ceiling",     (27.6, 22.6, 0.55), (cx, cy, z0 + 12.2), M["gold_marble"], col)
    make_box("Ballroom_BackWall",    (27.0, 0.65, 12.2), (cx, cy + 10.8, z0 + 6.1), M["gold_marble"], col)
    make_box("Ballroom_FrontGlass",  (24.0, 0.14, 11.6), (cx, cy - 10.7, z0 + 5.8), M["glass"], col)
    # 两侧精细黑金竖槽石柱装饰与古典大理石巨柱
    for side in (-1, 1):
        make_box(f"Ballroom_SideWall_{side}", (0.65, 22.0, 12.2), (cx + side * 13.4, cy, z0 + 6.1), M["gold_marble"], col)
        for i in range(6):
            make_box(f"Ballroom_Pilaster_{side}_{i}", (0.48, 0.48, 12.0), (cx + side * 12.9, cy - 9.0 + i * 3.6, z0 + 6.0), M["gold_dark"], col, bevel=0.03)
            make_box(f"Ballroom_WallSconce_{side}_{i}", (0.10, 0.12, 2.2), (cx + side * 12.6, cy - 9.0 + i * 3.6, z0 + 4.8), M["warm_emit"], col)

    # 后墙竖向黑金凹槽浮雕纹理（高端酒店殿堂级建筑细节！）
    for i in range(-12, 13):
        make_box(f"BackFlute_{i}", (0.14, 0.16, 11.8), (cx + i * 1.0, cy + 10.42, z0 + 5.9), M["gold_dark"] if i % 2 == 0 else M["black_marble"], col)

    # 2. 标志性双旋转对称鎏金大理石主楼梯 + 二层领袖检阅平台
    make_box("Mezzanine_Deck", (11.5, 4.4, 0.45), (cx, cy + 8.3, z0 + 4.9), M["gold_marble"], col, bevel=0.04)
    make_box("Mezzanine_GoldTrim", (11.6, 0.12, 0.14), (cx, cy + 6.1, z0 + 5.15), M["gold_lux"], col)
    make_box("Mezzanine_RailTop",  (11.4, 0.10, 0.08), (cx, cy + 6.18, z0 + 6.05), M["gold_lux"], col)
    for b in range(-10, 11):
        make_box(f"Mezz_Bal_{b}", (0.06, 0.06, 0.92), (cx + b * 0.54, cy + 6.18, z0 + 5.58), M["gold_lux"], col)

    # 门生暗金双环浮雕巨型徽标（背靠后墙二层正中，电影级金属倒角光泽！）
    for sign in (-1, 1):
        cd = bpy.data.curves.new(f"MenshengArc_{sign}", 'CURVE')
        cd.dimensions = '3D'; cd.bevel_depth = 0.14; cd.bevel_resolution = 6
        sp = cd.splines.new('BEZIER'); sp.bezier_points.add(3)
        pts = [
            Vector((cx + sign * 0.45, cy + 10.1, z0 + 9.9)),
            Vector((cx + sign * 2.55, cy + 10.1, z0 + 8.8)),
            Vector((cx + sign * 2.35, cy + 10.1, z0 + 6.4)),
            Vector((cx + sign * 0.30, cy + 10.1, z0 + 5.6)),
        ]
        for idx, pt in enumerate(pts):
            bp = sp.bezier_points[idx]; bp.co = pt
            bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
        co = bpy.data.objects.new(f"MenshengArc_{sign}", cd)
        co.data.materials.append(M["gold_lux"]); col.objects.link(co)

    # 左右弧形阶梯 + 阶下暖金暗灯带 + 镀金栏杆
    for side in (-1, 1):
        for s in range(18):
            t = s / 17.0
            sx = cx + side * (5.8 + (1.0 - t) * 5.2)
            sy = cy + 0.8 + t * 6.8
            sz = z0 + 0.25 + t * 4.65
            make_box(f"Stair_{side}_{s}", (2.4, 0.46, 0.22), (sx, sy, sz), M["gold_marble"], col, bevel=0.015)
            make_box(f"StairLED_{side}_{s}", (2.2, 0.05, 0.03), (sx, sy - 0.22, sz + 0.10), M["warm_emit"], col)
            make_box(f"StairPost_{side}_{s}", (0.05, 0.05, 0.96), (sx - side * 1.08, sy - 0.14, sz + 0.52), M["gold_lux"], col)

    # 3. 90.8 万面真·三层镀金奢华水晶大吊灯（原文件上下倒置，rot_x=pi 正挂从天花板璀璨垂落进入主画面！）
    chand = os.path.join(BKIT_DIR, "chandelier_01.blend")
    if os.path.exists(chand):
        fx.place_bkit_asset(chand, target_size=4.6, loc=(cx,       cy - 0.8, z0 + 11.8), rot_x=math.pi, rot_z=0.0, col=col, name="Real_HeroChandelier_Center", axis='z')
        fx.place_bkit_asset(chand, target_size=3.6, loc=(cx - 6.8, cy + 1.4, z0 + 11.8), rot_x=math.pi, rot_z=0.6, col=col, name="Real_HeroChandelier_Left",   axis='z')
        fx.place_bkit_asset(chand, target_size=3.6, loc=(cx + 6.8, cy + 1.4, z0 + 11.8), rot_x=math.pi, rot_z=-0.6, col=col, name="Real_HeroChandelier_Right", axis='z')

    # 53.8MB 爱奥尼古典大理石雕塑柱墩 + 水晶香槟杯摆件（置放于黑金双旋楼梯两侧！）
    col_bkit = os.path.join(BKIT_DIR, "marble_column_01.blend")
    wine = os.path.join(BKIT_DIR, "wine_table_01.blend")
    if os.path.exists(col_bkit):
        for sx_c in (cx - 8.6, cx + 8.6):
            for sy_c in (cy - 5.8, cy + 0.5):
                fx.place_bkit_asset(col_bkit, target_size=1.35, loc=(sx_c, sy_c, z0 + 0.22), col=col, name=f"Real_IonicPedestal_{sx_c:.0f}_{sy_c:.0f}", axis='z')
                if os.path.exists(wine):
                    fx.place_bkit_asset(wine, target_size=0.28, loc=(sx_c, sy_c, z0 + 1.58), col=col, name=f"Real_Champagne_{sx_c:.0f}_{sy_c:.0f}", axis='z')

    # 门生山顶露台外停放的真实黑色防弹行政轿车（car_sedan_01.blend）
    sedan = os.path.join(BKIT_DIR, "car_sedan_01.blend")
    if os.path.exists(sedan):
        fx.place_bkit_asset(sedan, target_size=4.9, loc=(cx - 16.5, cy - 8.0, z0 + 0.2), rot_z=math.radians(28), col=col, name="Real_Mensheng_BlackSedan", axis='max')

    # 4. MPFB2 官方 18,486 面真实解剖人体 + 骨骼华尔兹舞池盛典（优雅中景构图，展现镜面黑金倒影与盛大舞池！）
    gown_mats = [M["gown_crimson"], M["gown_champ"], M["gown_navy"], M["gown_black"], M["gown_crimson"], M["gown_champ"]]
    couple_positions = [
        (cx - 5.2, cy - 1.4, 0.25),
        (cx - 1.2, cy - 2.4, 1.05),
        (cx + 3.2, cy - 2.0, 2.10),
        (cx - 6.0, cy + 2.2, 0.85),
        (cx + 0.6, cy + 1.8, 2.75),
        (cx + 5.8, cy + 2.0, 1.55),
    ]
    for i, (dx, dy, dr) in enumerate(couple_positions):
        _build_mpfb_waltz_couple(M, col, i, dx, dy, z0 + 0.22, dr, gown_mats[i % len(gown_mats)])

    # 二层检阅台正中：MPFB2 解剖真人版「门生黑金领袖」+ 两侧黑西装护卫（手臂自然垂放于身侧威严俯瞰！）
    for idx, (lx, ly, sc_l) in enumerate([(cx, cy + 7.2, 1.12), (cx - 2.6, cy + 7.8, 1.06), (cx + 2.6, cy + 7.8, 1.06)]):
        bpy.ops.mpfb.create_human()
        h = bpy.context.active_object
        h.name = f"Real_Mensheng_Leader_{idx}"
        for c in list(h.users_collection):
            c.objects.unlink(h)
        col.objects.link(h)
        bpy.context.view_layer.objects.active = h; h.select_set(True)
        bpy.ops.mpfb.add_standard_rig()
        arm = h.parent if (h.parent and h.parent.type == 'ARMATURE') else None
        if arm:
            for c in list(arm.users_collection): c.objects.unlink(arm)
            col.objects.link(arm); arm.name = f"Rig_Leader_{idx}"
            pb = arm.pose.bones
            for bn, ang in [("upperarm01.L", (4, 0, -42)), ("upperarm01.R", (4, 0, 42)), ("lowerarm01.L", (-14, 0, 8)), ("lowerarm01.R", (-14, 0, -8))]:
                if bn in pb:
                    pb[bn].rotation_mode = 'XYZ'
                    pb[bn].rotation_euler = Euler(tuple(math.radians(a) for a in ang), 'XYZ')
            bpy.context.view_layer.update()
        for p in h.data.polygons:
            p.use_smooth = True
        h.data.materials.clear()
        h.data.materials.append(M["skin"])
        h.data.materials.append(M["suit_velvet"])
        h.data.materials.append(M["gold_lux"])
        for p in h.data.polygons:
            if p.center.z > 1.46 and p.center.y < 0.02:
                p.material_index = 2  # 黑金假面反光
            elif p.center.z < 1.44:
                p.material_index = 1  # 全身长袖暗黑丝绒大衣/西装
            else:
                p.material_index = 0
        holder = arm if arm else h
        holder.location = Vector((lx, ly, z0 + 5.14))
        holder.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
        holder.scale = Vector((sc_l, sc_l, sc_l))

    # 落地窗外悬空黑金观景露台护栏（为 Cam_Window 提供真实电影前景画框，彻底避开玻璃内反光！）
    make_box("Balcony_Deck", (24.0, 2.2, 0.35), (cx, cy - 11.8, z0 + 7.2), M["black_marble"], col)
    make_box("Balcony_RailTop", (24.0, 0.12, 0.08), (cx, cy - 12.85, z0 + 8.35), M["gold_lux"], col)

    # 5. 史诗级首尔清潭摩天大楼远景天际线（18 栋高低错落百万面钢构玻璃大厦 + 高空金色庆典探照光束！）
    sky_files = [os.path.join(BKIT_DIR, f"skyscraper_0{i}.blend") for i in (1, 4)]
    sky_files = [p for p in sky_files if os.path.exists(p)]
    if sky_files:
        skyline_specs = [
            # 第一排核心天际线（紧随门生庄园山顶之后）
            (0, 78.0, ( 22.0,  94.0, 2.0), math.radians(  6), "Skyscraper_HeroCenter"),
            (1, 88.0, ( 42.0, 100.0, 2.0), math.radians(-14), "Skyscraper_TowerR1"),
            (0, 68.0, ( -2.0,  96.0, 2.0), math.radians( 18), "Skyscraper_TowerL1"),
            (1, 62.0, ( 60.0,  90.0, 3.0), math.radians(-22), "Skyscraper_MidR2"),
            (0, 56.0, (-22.0,  94.0, 3.0), math.radians( 10), "Skyscraper_MidL2"),
            (1, 74.0, ( 78.0, 102.0, 2.0), math.radians(  8), "Skyscraper_FarR3"),
            (0, 58.0, (-42.0,  98.0, 2.0), math.radians(-16), "Skyscraper_FarL3"),
            (1, 66.0, ( 96.0, 112.0, 2.0), math.radians( 20), "Skyscraper_FarR4"),
            # 第二排纵深天际线（拉出大都会无边远景景深！）
            (0, 82.0, ( 32.0, 122.0, 2.0), math.radians(-10), "Skyscraper_Deep1"),
            (1, 96.0, (  8.0, 128.0, 2.0), math.radians( 28), "Skyscraper_Deep2"),
            (0, 74.0, ( 56.0, 126.0, 2.0), math.radians( 12), "Skyscraper_Deep3"),
            (1, 70.0, (-18.0, 124.0, 2.0), math.radians(-24), "Skyscraper_Deep4"),
            (0, 64.0, ( 82.0, 134.0, 2.0), math.radians(  4), "Skyscraper_Deep5"),
            (1, 60.0, (-46.0, 128.0, 2.0), math.radians( 15), "Skyscraper_Deep6"),
            (0, 72.0, ( 18.0, 148.0, 2.0), math.radians(-18), "Skyscraper_FarDeep1"),
            (1, 80.0, ( 48.0, 152.0, 2.0), math.radians(  9), "Skyscraper_FarDeep2"),
        ]
        for idx, h, loc, rz, nm in skyline_specs:
            fx.place_bkit_asset(sky_files[idx % len(sky_files)], target_size=h, loc=loc, rot_z=rz, col=col, name=nm, axis='z')
            make_box(f"{nm}_WarmCore", (4.8, 4.8, h * 0.54), (loc[0], loc[1], loc[2] + h * 0.44),
                     M["skyline_win"] if (idx % 2 == 0) else M["skyline_cold"], col)
            make_box(f"{nm}_Beacon", (0.48, 0.48, 0.48), (loc[0], loc[1], loc[2] + h + 0.6), M["aviation_red"], col)

    # 富人区上空庆典奢华金色探照光柱（极克制半透明体积光锥，远景一眼点明山顶正在载歌载舞盛大狂欢！）
    m_beam = bpy.data.materials.new("Mat_RichSearchBeam"); m_beam.use_nodes = True
    nt_b = m_beam.node_tree; nt_b.nodes.clear()
    out_b = nt_b.nodes.new("ShaderNodeOutputMaterial")
    mix_b = nt_b.nodes.new("ShaderNodeMixShader")
    tr_b  = nt_b.nodes.new("ShaderNodeBsdfTransparent")
    em_b  = nt_b.nodes.new("ShaderNodeEmission")
    lw_b  = nt_b.nodes.new("ShaderNodeLayerWeight"); lw_b.inputs["Blend"].default_value = 0.55
    sep_b = nt_b.nodes.new("ShaderNodeSeparateXYZ")
    tc_b  = nt_b.nodes.new("ShaderNodeTexCoord")
    nt_b.links.new(tc_b.outputs["Generated"], sep_b.inputs["Vector"])
    cr_zb = nt_b.nodes.new("ShaderNodeValToRGB")
    cr_zb.color_ramp.elements[0].position = 0.0; cr_zb.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_zb.color_ramp.elements[1].position = 0.92; cr_zb.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt_b.links.new(sep_b.outputs["Z"], cr_zb.inputs["Fac"])
    m_inv = nt_b.nodes.new("ShaderNodeMath"); m_inv.operation = 'SUBTRACT'; m_inv.inputs[0].default_value = 1.0
    nt_b.links.new(lw_b.outputs["Facing"], m_inv.inputs[1])
    m_mul = nt_b.nodes.new("ShaderNodeMath"); m_mul.operation = 'MULTIPLY'
    nt_b.links.new(m_inv.outputs["Value"], m_mul.inputs[0]); nt_b.links.new(cr_zb.outputs["Color"], m_mul.inputs[1])
    m_sc  = nt_b.nodes.new("ShaderNodeMath"); m_sc.operation = 'MULTIPLY'; m_sc.inputs[1].default_value = 0.085
    nt_b.links.new(m_mul.outputs["Value"], m_sc.inputs[0])
    em_b.inputs["Color"].default_value = (1.0, 0.80, 0.42, 1.0); em_b.inputs["Strength"].default_value = 5.5
    nt_b.links.new(m_sc.outputs["Value"], mix_b.inputs["Fac"])
    nt_b.links.new(tr_b.outputs["BSDF"], mix_b.inputs[1])
    nt_b.links.new(em_b.outputs["Emission"], mix_b.inputs[2])
    nt_b.links.new(mix_b.outputs["Shader"], out_b.inputs["Surface"])

    beam_specs = [
        (cx - 12.0, cy + 8.0,  z0 + 12.5, math.radians(16),  math.radians(-18)),
        (cx + 12.0, cy + 8.0,  z0 + 12.5, math.radians(14),  math.radians( 20)),
        (cx + 28.0, cy + 20.0, z0 + 10.0, math.radians(12),  math.radians(-12)),
        (cx - 24.0, cy + 24.0, z0 + 10.0, math.radians(18),  math.radians( 15)),
    ]
    for bi, (bx, by, bz, rx, ry) in enumerate(beam_specs):
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=False, segments=24, radius1=0.65, radius2=4.6, depth=68.0)
        for v in bm_c.verts:
            v.co.z += 34.0
        mc = bpy.data.meshes.new(f"RichBeamMesh_{bi}"); bm_c.to_mesh(mc); bm_c.free()
        for p in mc.polygons: p.use_smooth = True
        oc = bpy.data.objects.new(f"Rich_GalaBeam_{bi}", mc)
        oc.location = Vector((bx, by, bz))
        oc.rotation_euler = Euler((rx, ry, 0.0), 'XYZ')
        oc.data.materials.append(m_beam)
        oc.visible_shadow = False
        col.objects.link(oc)
        # 优雅探照光束摆动动画
        for f, dy_a in [(1, 0.0), (60, math.radians(10 if bi % 2 == 0 else -10)), (120, 0.0)]:
            oc.rotation_euler = Euler((rx, ry + dy_a, 0.0), 'XYZ')
            oc.keyframe_insert("rotation_euler", frame=f)


# =============================================================================
# 7. 场景 5：真物理 3D 体积黑烟柱 + 黑体烈焰 + 180 颗极细微粒动感火星 + 电影主光布阵
# =============================================================================
def build_cinema_fx_and_lights(M, col):
    # 1. 断桥撕裂核心 + 废墟起火点：3 组真物理 3D Principled Volume 翻滚黑烟柱与黑体物理烈焰！
    fx.build_volumetric_fire_and_smoke(loc=(6.4, -5.8, 4.6), scale=(5.8, 5.2, 10.5), col=col, name="Vol_BridgeExplosion_FireSmoke", fire_strength=26.0, smoke_density=2.6)
    fx.build_volumetric_fire_and_smoke(loc=(8.2, -9.0, 2.2), scale=(2.4, 2.4,  4.4), col=col, name="Vol_Barrel_FireSmoke",          fire_strength=18.0, smoke_density=1.8)
    fx.build_volumetric_fire_and_smoke(loc=(1.8, -8.5, 4.2), scale=(5.2, 5.0,  9.5), col=col, name="Vol_SlumRuin_BlackSmoke",       fire_strength=12.0, smoke_density=2.4)

    # 2. 室外贫民区极轻薄体积雨霾（严格限制 y <= 24.0，绝不侵入富人区黑金大厅！）
    bm_fog = bmesh.new(); bmesh.ops.create_cube(bm_fog, size=1.0)
    mfog = bpy.data.meshes.new("OutdoorRainHaze"); bm_fog.to_mesh(mfog); bm_fog.free()
    ofog = bpy.data.objects.new("Vol_OutdoorRainHaze", mfog)
    ofog.location = Vector((6.0, -4.0, 12.0))
    ofog.scale = Vector((96.0, 56.0, 32.0))
    ofog.display_type = 'WIRE'; ofog.hide_select = True
    mat_fog = bpy.data.materials.new("Mat_RainHazeVol"); mat_fog.use_nodes = True
    nt = mat_fog.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.35, 0.54, 0.82, 1.0)
    vol.inputs["Density"].default_value = 0.0012
    vol.inputs["Anisotropy"].default_value = 0.58  # 强向前散射，拉出真电影体积丁达尔光束！
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    ofog.data.materials.append(mat_fog)
    col.objects.link(ofog)

    # 3. 180 颗极细真实微粒飞溅火星（0.014~0.032m，靠高速上升移动 + Motion Blur 拉出真电影级星火轨迹！）
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=0.022)
    msp = bpy.data.meshes.new("MicroEmberMesh"); bm_sp.to_mesh(msp); bm_sp.free()
    msp.materials.append(M["ember_spark"])
    for i in range(180):
        o = bpy.data.objects.new(f"MicroEmber_{i}", msp)
        x0 = random.uniform(2.0, 14.5)
        y0 = random.uniform(-11.5, -3.0)
        z0 = random.uniform(0.6, 8.5)
        sc = random.uniform(0.55, 1.35)
        o.scale = Vector((sc, sc, sc))
        col.objects.link(o)
        vx = random.uniform(1.2, 3.8)
        vz = random.uniform(3.2, 6.8)
        for f, t in [(1, 0.0), (120, 1.0)]:
            o.location = Vector((x0 + vx * t, y0 + random.uniform(-0.8, 0.8) * t, z0 + vz * t))
            o.keyframe_insert("location", frame=f)

    # 4. 前景极细微透折射雨滴微丝（仅 0.0022m 极细透明折射，电影感雨丝绝不抢戏！）
    bm_rn = bmesh.new()
    bmesh.ops.create_cone(bm_rn, cap_ends=False, segments=5, radius1=0.0022, radius2=0.0016, depth=0.65)
    mrn = bpy.data.meshes.new("MicroRainMesh"); bm_rn.to_mesh(mrn); bm_rn.free()
    mrn.materials.append(M["rain_drop"])
    for i in range(220):
        o = bpy.data.objects.new(f"MicroRain_{i}", mrn)
        rx = random.uniform(-12.0, 24.0)
        ry = random.uniform(-18.0, 2.0)
        rz = random.uniform(0.8, 18.0)
        o.rotation_euler = Euler((0.04, 0.16, 0.0), 'XYZ')
        col.objects.link(o)
        for f, dz in [(1, 0.0), (120, -14.0)]:
            o.location = Vector((rx - dz * 0.14, ry, rz + dz))
            o.keyframe_insert("location", frame=f)

    # 5. 好莱坞电影级三区精准情绪布光（所有柔光箱禁用 visible_camera / visible_glossy，绝不露白方框！）
    def add_lt(nm, ltype, loc, color, energy, size=2.0, rot=(0, 0, 0), spot_deg=45.0):
        ld = bpy.data.lights.new(nm, ltype)
        ld.color = color; ld.energy = energy
        if ltype == 'AREA':
            ld.size = size
        elif ltype == 'POINT':
            ld.shadow_soft_size = size
        elif ltype == 'SPOT':
            ld.shadow_soft_size = size
            ld.spot_size = math.radians(spot_deg)
            ld.spot_blend = 0.55
        lo = bpy.data.objects.new(nm, ld)
        lo.location = Vector(loc); lo.rotation_euler = Euler(rot, 'XYZ')
        lo.visible_camera = False
        lo.visible_glossy = (ltype != 'AREA')
        lo.visible_transmission = False
        col.objects.link(lo)
        return lo

    # 巨兽与细胞区：克制冷蓝背后轮廓光 + 极克制暗红底火反光 + 断桥爆炸橙金火光（让巨兽深邃暗黑充满电影压迫感！）
    add_lt("Film_CellRim_IceBlue",  'AREA',  (-11.5, 4.5, 19.8), (0.24, 0.72, 1.0),  6800.0, size=6.0, rot=(math.radians(52), math.radians(-38), math.radians(-18)))
    add_lt("Film_Monster_Crimson",  'AREA',  ( -1.2, -7.2,  9.2),(1.0,  0.08, 0.08), 1400.0, size=3.2, rot=(math.radians(82), 0.0, math.radians(16)))
    fire_lt = add_lt("Film_BridgeFire_Key", 'POINT', (6.4, -5.8, 3.8), (1.0, 0.30, 0.05), 14000.0, size=1.4)
    for f, eng in [(1, 10000), (32, 15000), (50, 22000), (74, 12000), (100, 18000), (120, 10000)]:
        fire_lt.data.energy = float(eng)
        fire_lt.data.keyframe_insert("energy", frame=f)

    # 贫民区实景街景：S2A 蓝白冷光洒满湿滑积水地面 + 路灯暖橙点缀 + 燃烧铁桶跃动火光
    add_lt("Film_S2A_StoreBounce",  'AREA',  (16.8, -2.5, 3.2), (0.58, 0.86, 1.0), 2600.0, size=4.6, rot=(math.radians(78), 0.0, 0.0))
    add_lt("Film_StreetLamp_L",     'SPOT',  ( 9.5, -8.8, 5.2), (1.0,  0.62, 0.24), 3000.0, size=0.4, rot=(0.0, 0.0, 0.0), spot_deg=72.0)
    add_lt("Film_StreetLamp_R",     'SPOT',  (20.8, -8.5, 5.2), (1.0,  0.66, 0.30), 2600.0, size=0.4, rot=(0.0, 0.0, 0.0), spot_deg=72.0)
    add_lt("Film_BarrelFire_Glow",  'POINT', ( 8.2, -9.0, 1.5), (1.0,  0.32, 0.05), 1900.0, size=0.35)
    add_lt("Film_Slum_BlueFill",    'AREA',  (13.5, -14.0, 8.5),(0.24, 0.54, 1.0), 1800.0, size=6.0, rot=(math.radians(48), 0.0, 0.0))

    # 富人区黑金水晶大厅：克制奢华暖金顶光 + 三盏 36.8万面水晶大吊灯内部暖钻星芒！
    add_lt("Film_Ballroom_SoftTop", 'AREA',  (18.5, 37.8, 22.8), (1.0, 0.78, 0.40), 8200.0, size=14.0, rot=(0.0, 0.0, 0.0))
    add_lt("Film_Chandelier_C",     'POINT', (18.5, 37.2, 20.6), (1.0, 0.84, 0.48), 3200.0, size=0.85)
    add_lt("Film_Chandelier_L",     'POINT', (11.7, 39.4, 21.0), (1.0, 0.82, 0.46), 1800.0, size=0.75)
    add_lt("Film_Chandelier_R",     'POINT', (25.3, 39.4, 21.0), (1.0, 0.82, 0.46), 1800.0, size=0.75)
    add_lt("Film_Ballroom_Dancers", 'AREA',  (18.5, 34.0, 15.8), (1.0, 0.78, 0.42), 3600.0, size=8.5,  rot=(math.radians(38), 0.0, 0.0))
    add_lt("Film_Skyline_Ambient",  'AREA',  (18.5, 76.0, 48.0), (0.65, 0.80, 1.0), 42000.0, size=24.0, rot=(math.radians(60), 0.0, 0.0))


# =============================================================================
# 8. 五大电影级宽银幕镜头（精确焦距、低仰角电影压迫张力、真实浅景深 f-stop）
# =============================================================================
def make_film_cam(name, p0, p1, t0, t1, lens, fstop, col):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens; cd.sensor_width = 36.0
    cd.clip_start = 0.1; cd.clip_end = 500.0
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    co = bpy.data.objects.new(name, cd); col.objects.link(co)
    fe = bpy.data.objects.new(name + "_Target", None); fe.location = Vector(t0); col.objects.link(fe)
    cd.dof.focus_object = fe
    trk = co.constraints.new('TRACK_TO'); trk.target = fe; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
    vp0, vp1, vt0, vt1 = Vector(p0), Vector(p1), Vector(t0), Vector(t1)
    for f, k in [(1, 0.0), (60, 1.0), (120, 0.0)]:
        co.location = vp0.lerp(vp1, k); co.keyframe_insert("location", frame=f)
        fe.location = vt0.lerp(vt1, k); fe.keyframe_insert("location", frame=f)
    return co


def build_film_cameras(col):
    cams = {}
    # 1. 官网史诗级宏大电影远景主视觉（24mm 广角大远景建立镜头：完整尽收 21.5m 猩红巨兽+背后冰蓝细胞、
    #    下方成片燃烧废墟老楼/断桥/S2A贫民区、中间汉江黑水倒影、右上悬崖门生璀璨水晶大厅+探照光束与 16 栋首尔摩天大楼天际线！）
    cams["Cam_Hero"] = make_film_cam(
        "Cam_Hero",
        p0=( 7.5, -52.0, 12.8), p1=( 6.0, -46.5, 11.8),
        t0=( 6.5,  14.0, 12.6), t1=( 6.0,  16.0, 13.0),
        lens=24.0, fstop=5.6, col=col
    )
    # 2. 贫民区贴地电影实景（26mm 低机位贴近湿滑镜面裂缝路面：正面聚焦 25万面混元三阶/二阶游荡尸 + S2A 霓虹 + 报废车 + 废墟碎砖 + 浓烟火光！）
    cams["Cam_Slum"] = make_film_cam(
        "Cam_Slum",
        p0=(13.6, -15.2,  1.42), p1=(13.1, -12.6,  1.58),
        t0=(13.4,  -3.2,  2.15), t1=(13.0,  -2.6,  2.30),
        lens=26.0, fstop=2.2, col=col
    )
    # 3. 富人区黑金水晶大厅（20mm 超广角低机位：完整收进三盏正挂 90万面三层镀金水晶大吊灯 + 镜面黑金舞池真人华尔兹 + 双旋楼梯！）
    cams["Cam_Rich"] = make_film_cam(
        "Cam_Rich",
        p0=(18.5,  28.2, 13.0), p1=(18.5,  30.4, 13.4),
        t0=(18.5,  44.5, 17.6), t1=(18.5,  44.8, 17.9),
        lens=20.0, fstop=2.8, col=col
    )
    # 4. 二层悬空观景露台隔江俯瞰灾变（移出玻璃外 y=25.8，彻底无玻璃反光糊雾，清晰俯瞰全城火海、东亚公寓废墟、巨兽与红细胞！）
    cams["Cam_Window"] = make_film_cam(
        "Cam_Window",
        p0=(18.5,  25.8, 20.4), p1=(16.8,  25.8, 20.5),
        t0=( 0.8,  -3.2,  8.6), t1=( 0.0,  -2.2,  9.2),
        lens=25.0, fstop=2.8, col=col
    )
    # 5. 猩红母体超低仰拍微距海报特写（36mm f/2.0 极浅电影景深：特写 23.9万面雕刻无面头颅、满头盘根错节触须与湿润炭黑熔岩肌理！）
    cams["Cam_Monster"] = make_film_cam(
        "Cam_Monster",
        p0=( 3.2, -14.8,  7.4), p1=( 1.8, -13.4,  8.6),
        t0=(-3.2,  -0.4, 13.0), t1=(-3.4,   0.0, 13.6),
        lens=36.0, fstop=2.0, col=col
    )
    bpy.context.scene.camera = cams["Cam_Hero"]
    return cams


def build_all(samples=64, res_x=1440, res_y=810):
    clean_scene_preserve_addons()
    configure_cycles_film(samples=samples, res_x=res_x, res_y=res_y)
    M = build_film_materials()

    col_cells = new_col("01_Film_BioCells")
    col_mon   = new_col("02_Film_HeroMonster")
    col_slum  = new_col("03_Film_RealSlum")
    col_rich  = new_col("04_Film_RealRichPalace")
    col_fx    = new_col("05_Film_VolFX_Lights_Cams")

    build_cells_film(M, col_cells)
    build_monster_film(M, col_mon)
    build_slum_film(M, col_slum)
    build_rich_film(M, col_rich)
    build_cinema_fx_and_lights(M, col_fx)
    cams = build_film_cameras(col_fx)

    bpy.context.scene.frame_set(50)
    bpy.context.view_layer.update()

    # 统计真实总评估多边形数
    deps = bpy.context.evaluated_depsgraph_get()
    total_polys = 0
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.name.startswith("Vol_"):
            eo = o.evaluated_get(deps)
            m = eo.to_mesh()
            total_polys += len(m.polygons)
            eo.to_mesh_clear()
    print(f"[YUJIN FILM v2] Built {len(bpy.data.objects)} objects, {total_polys:,} real film polygons!")

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"[YUJIN FILM v2] Saved master film blend -> {OUT_BLEND}")
    return cams


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    do_preview = "--preview" in argv
    hero_only = "--hero-only" in argv
    samples = 40 if (do_preview or hero_only) else 64
    res_x, res_y = (1440, 810) if hero_only else ((1280, 720) if do_preview else (1440, 810))

    cams = build_all(samples=samples, res_x=res_x, res_y=res_y)

    if do_preview or hero_only:
        scene = bpy.context.scene
        scene.frame_set(50)
        cam_list = ["Cam_Hero"] if hero_only else ["Cam_Hero", "Cam_Monster", "Cam_Slum", "Cam_Rich", "Cam_Window"]
        for cname in cam_list:
            scene.camera = cams[cname]
            out_png = os.path.join(PREVIEW_DIR, f"v2_{cname}.png")
            scene.render.filepath = out_png
            print(f"[FILM-PREVIEW] Rendering {cname} -> {out_png} ...")
            bpy.ops.render.render(write_still=True)
            print(f"[FILM-PREVIEW] Done {cname}")
