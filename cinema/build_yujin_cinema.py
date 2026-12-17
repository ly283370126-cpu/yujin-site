# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》Blender 5.2 Cycles OptiX 电影级高模与光线追踪工程脚本
(cinema/build_yujin_cinema.py)
---------------------------------------------------------------------------
完全对齐电影商业大片工作流：
1. 真实 2K Poly Haven CC0 扫描 PBR 贴图（湿沥青/斑驳红砖/破损混凝土/黑金大理石/锈蚀铁卷帘/炭黑岩肌）
2. 真实 2K 夜景 HDRI + 有限边界 3D 物理体积雨雾（真实丁达尔光束与空气透视）
3. 导入 5 套 Poly Haven 写实高精 3D 道具（路灯/水泥防撞墩/燃烧铁桶/垃圾桶/奢华多面体水晶吊灯）
4. Metaball 融球有机雕塑 + Voxel Remesh 体素重拓扑 + 3D 置换 + Voronoi 熔岩裂纹 Shader 打造 5 万+面猩红母体巨兽与 3 只游荡尸
5. 6 颗 Subdivision 高精 Evans-Fung 双凹红细胞（真实次表面散射 + 透射生物膜 + 冰蓝边缘发光）
6. 32 栋江南写实玻璃幕墙摩天楼 + 载歌载舞黑金大理石双旋楼梯宴会大厅（16 位华尔兹舞者 + 真实探照光束 + 6 组高空烟花）
7. 5 大好莱坞电影级机位（低机位仰拍/贴地积水倒影/大厅推轨/二层露台回望/巨兽微距特写）+ 浅景深 DOF + AgX 电影校色 + 合成器物理辉光
8. 内置 highpoly_import/ 自动热加载接口：放入混元 3D / Tripo 导出高模 .glb 即可一键替换场景主角并自动重渲！
"""

import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

random.seed(20261217)

ROOT_DIR      = r"E:\Desktop\雨烬网站"
CINEMA_DIR    = os.path.join(ROOT_DIR, "cinema")
PH_DIR        = os.path.join(CINEMA_DIR, "assets_ph")
CUSTOM_TEX    = os.path.join(CINEMA_DIR, "textures_custom")
HIGHPOLY_DIR  = os.path.join(CINEMA_DIR, "highpoly_import")
PREVIEW_DIR   = os.path.join(CINEMA_DIR, "previews")
OUT_BLEND     = os.path.join(CINEMA_DIR, "yujin_cinema_master.blend")

os.makedirs(PREVIEW_DIR, exist_ok=True)
os.makedirs(HIGHPOLY_DIR, exist_ok=True)

FRAME_START = 1
FRAME_END   = 120
FPS         = 24


# =============================================================================
# 0. 基础场景重置、Cycles OptiX 硬件光追、AgX 电影色彩与合成器配置
# =============================================================================
def reset_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)
    for lt in list(bpy.data.lights):
        bpy.data.lights.remove(lt)
    for mb in list(bpy.data.metaballs):
        bpy.data.metaballs.remove(mb)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)
    for crv in list(bpy.data.curves):
        bpy.data.curves.remove(crv)


def configure_cycles_cinema(samples=64, res_x=1280, res_y=720):
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.fps = FPS

    # 启用 Cycles + RTX 3050 OptiX 硬件光追
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        gpu_found = False
        for d in prefs.devices:
            if d.type == 'OPTIX':
                d.use = True
                gpu_found = True
            else:
                d.use = False
        if not gpu_found:
            prefs.compute_device_type = 'CUDA'
            prefs.refresh_devices()
            for d in prefs.devices:
                d.use = (d.type == 'CUDA')
        scene.cycles.device = 'GPU'
    except Exception as e:
        print("[WARN] GPU init fallback:", e)
        scene.cycles.device = 'CPU'

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.032
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPTIX'
    except Exception:
        try:
            scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass

    # 防爆 4GB 显存且保持高质量光追反射与体积雾散射
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.6
    scene.cycles.volume_max_steps = 96
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 8.0

    # 电影分辨率与色彩管理（AgX Punchy）
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35

    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    try:
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        try:
            scene.view_settings.look = 'AgX - Medium High Contrast'
        except Exception:
            pass
    scene.view_settings.exposure = -0.58

    # 配置真实夜景 HDRI 环境反射 + Camera Ray 独立深邃暴风雨暗夜苍穹（彻底消除天空火车站白灯条！）
    if not scene.world:
        scene.world = bpy.data.worlds.new("YujinCinemaWorld")
    w = scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    n_out   = nt.nodes.new("ShaderNodeOutputWorld")
    n_mixs  = nt.nodes.new("ShaderNodeMixShader")
    n_lp    = nt.nodes.new("ShaderNodeLightPath")
    n_bg_e  = nt.nodes.new("ShaderNodeBackground")  # 提供真实物理夜景反射与照明
    n_bg_c  = nt.nodes.new("ShaderNodeBackground")  # 摄像机直视的纯净暴风雨冷夜渐变苍穹
    n_env   = nt.nodes.new("ShaderNodeTexEnvironment")
    n_map   = nt.nodes.new("ShaderNodeMapping")
    n_tc    = nt.nodes.new("ShaderNodeTexCoord")

    hdri_path = os.path.join(PH_DIR, "hdri", "dresden_station_night_2k.hdr")
    if os.path.exists(hdri_path):
        n_env.image = bpy.data.images.load(hdri_path, check_existing=True)
    n_map.inputs["Rotation"].default_value = (0.0, 0.0, 1.25)
    n_bg_e.inputs["Strength"].default_value = 0.14

    n_tint = nt.nodes.new("ShaderNodeMix")
    n_tint.data_type = 'RGBA'
    n_tint.blend_type = 'MULTIPLY'
    n_tint.inputs["Factor"].default_value = 0.80
    n_tint.inputs["B"].default_value = (0.22, 0.40, 0.78, 1.0)

    # 摄像机直视夜空：地平线隐约深蓝雨霾 -> 天顶墨蓝深渊（干净如好莱坞电影！）
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_cr_sky = nt.nodes.new("ShaderNodeValToRGB")
    n_cr_sky.color_ramp.elements[0].position = 0.0
    n_cr_sky.color_ramp.elements[0].color = (0.012, 0.022, 0.042, 1.0)
    e_h = n_cr_sky.color_ramp.elements.new(0.18)
    e_h.color = (0.008, 0.015, 0.032, 1.0)
    n_cr_sky.color_ramp.elements[-1].position = 0.65
    n_cr_sky.color_ramp.elements[-1].color = (0.002, 0.004, 0.010, 1.0)
    n_bg_c.inputs["Strength"].default_value = 1.0

    nt.links.new(n_tc.outputs["Generated"], n_map.inputs["Vector"])
    nt.links.new(n_map.outputs["Vector"], n_env.inputs["Vector"])
    nt.links.new(n_env.outputs["Color"], n_tint.inputs["A"])
    nt.links.new(n_tint.outputs["Result"], n_bg_e.inputs["Color"])

    nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_cr_sky.inputs["Fac"])
    nt.links.new(n_cr_sky.outputs["Color"], n_bg_c.inputs["Color"])

    nt.links.new(n_lp.outputs["Is Camera Ray"], n_mixs.inputs["Fac"])
    nt.links.new(n_bg_e.outputs["Background"], n_mixs.inputs[1])
    nt.links.new(n_bg_c.outputs["Background"], n_mixs.inputs[2])
    nt.links.new(n_mixs.outputs["Shader"], n_out.inputs["Surface"])

    # Blender 5.2 Compositor 物理辉光（Fog Glow）+ 极轻微色散电影母带后期
    setup_compositor_v52(scene)


def setup_compositor_v52(scene):
    """兼容 Blender 5.2 (compositing_node_group) 电影物理 Bloom / Fog Glow 合成管线"""
    try:
        if hasattr(scene, "compositing_node_group"):
            ng = bpy.data.node_groups.new("YujinCinemaComp", "CompositorNodeTree")
            ng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
            n_rl  = ng.nodes.new("CompositorNodeRLayers")
            n_gl  = ng.nodes.new("CompositorNodeGlare")
            # Blender 5.2 新版全节点化 Glare 输入接口（克制锐利电影辉光，绝不泛白！）
            for k, val in [("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.85), ("Strength", 0.36), ("Size", 0.58)]:
                if k in n_gl.inputs:
                    try:
                        n_gl.inputs[k].default_value = val
                    except Exception:
                        if k == "Type":
                            try:
                                n_gl.inputs[k].default_value = "Fog Glow"
                            except Exception:
                                pass
            n_out = ng.nodes.new("NodeGroupOutput")
            ng.links.new(n_rl.outputs["Image"], n_gl.inputs["Image"])
            ng.links.new(n_gl.outputs["Image"], n_out.inputs["Image"])
            scene.compositing_node_group = ng
            print("[COMP] Blender 5.2 Compositor Bloom/FogGlow configured cleanly.")
    except Exception as e:
        if hasattr(scene, "compositing_node_group"):
            scene.compositing_node_group = None
        print("[WARN] Compositor fallback to raw AgX:", e)


# =============================================================================
# 1. 工具函数与集合管理
# =============================================================================
def new_col(name, parent=None):
    c = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(c)
    else:
        parent.children.link(c)
    return c


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, col=None):
    o = bpy.data.objects.new(name, None)
    o.location = Vector(loc)
    o.rotation_euler = Euler(rot, 'XYZ')
    (col or bpy.context.scene.collection).objects.link(o)
    if parent:
        o.parent = parent
    return o


def finish_bmesh(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=True, bevel=0.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, 'XYZ')
    if mat:
        obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent:
        obj.parent = parent
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
    return obj


def add_box(bm, center, size, rot_euler=(0, 0, 0)):
    sx, sy, sz = size
    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def catmull(ctrl_pts, steps=5):
    pts = [Vector(p) for p in ctrl_pts]
    if len(pts) < 2:
        return pts
    ext = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(steps):
            t = k / float(steps)
            t2, t3 = t * t, t * t * t
            p = 0.5 * ((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t2 + (-p0+3*p1-3*p2+p3)*t3)
            out.append(p)
    out.append(pts[-1])
    return out


def add_tube(bm, pts, radii, segs=10, noise_amp=0.0):
    if len(pts) < 2:
        return
    rings = []
    prev_n = None
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            t = (p - Vector(pts[i - 1])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            n = t.cross(ref).normalized()
        else:
            n = prev_n - t * prev_n.dot(t)
            n = (t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)))).normalized() if n.length < 1e-5 else n.normalized()
        prev_n = n
        b = t.cross(n).normalized()
        r = radii[min(i, len(radii) - 1)]
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            rr = r * (1.0 + noise_amp * math.sin(ang * 3.0 + i * 1.1) * math.cos(i * 0.8 - ang * 2.0)) if noise_amp > 0 else r
            ring.append(bm.verts.new(p + (n * math.cos(ang) + b * math.sin(ang)) * rr))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            try:
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            except ValueError:
                pass
    try:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    except ValueError:
        pass


# =============================================================================
# 2. 电影级 Cycles 物理扫描 PBR 材质节点工厂（2K 真实法线 + 积水镜面 + 次表面散射！）
# =============================================================================
def load_img(path, colorspace='sRGB'):
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_pbr_box_mat(name, ph_id, scale=(0.25, 0.25, 0.25), tint=(1.0, 1.0, 1.0),
                     rough_mult=1.0, normal_str=1.2, coat=0.0, coat_rough=0.08,
                     wet_puddles=False, metallic=0.0):
    """使用 Poly Haven 2K 真实扫描 Diffuse + Normal GL + Roughness 构建电影级 Box-Projection 材质"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_out  = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_tc   = nt.nodes.new("ShaderNodeTexCoord")
    n_map  = nt.nodes.new("ShaderNodeMapping")
    n_map.inputs["Scale"].default_value = scale
    nt.links.new(n_tc.outputs["Object"], n_map.inputs["Vector"])

    tdir = os.path.join(PH_DIR, "textures", ph_id)
    p_diff  = os.path.join(tdir, f"{ph_id}_Diffuse_2k.jpg")
    p_nor   = os.path.join(tdir, f"{ph_id}_nor_gl_2k.jpg")
    p_rough = os.path.join(tdir, f"{ph_id}_Rough_2k.jpg")

    # Diffuse + 色调压暗/润色
    if os.path.exists(p_diff):
        n_diff = nt.nodes.new("ShaderNodeTexImage")
        n_diff.image = load_img(p_diff, 'sRGB')
        n_diff.projection = 'BOX'
        n_diff.projection_blend = 0.22
        nt.links.new(n_map.outputs["Vector"], n_diff.inputs["Vector"])

        n_mix = nt.nodes.new("ShaderNodeMix")
        n_mix.data_type = 'RGBA'
        n_mix.blend_type = 'MULTIPLY'
        n_mix.inputs["Factor"].default_value = 1.0
        n_mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(n_diff.outputs["Color"], n_mix.inputs["A"])
        nt.links.new(n_mix.outputs["Result"], n_bsdf.inputs["Base Color"])
    else:
        n_bsdf.inputs["Base Color"].default_value = (tint[0]*0.3, tint[1]*0.3, tint[2]*0.3, 1.0)

    # Roughness + 可选雨夜积水洼镜面反光（电影级湿路灵魂！）
    if wet_puddles:
        # 用多层 Noise 刻画大面积不规则积水洼：水洼处 roughness = 0.015（清晰镜像反射 S2A 与火光！）
        n_wn = nt.nodes.new("ShaderNodeTexNoise")
        n_wn.inputs["Scale"].default_value = 0.22
        n_wn.inputs["Detail"].default_value = 6.0
        n_wn.inputs["Roughness"].default_value = 0.58
        nt.links.new(n_tc.outputs["Object"], n_wn.inputs["Vector"])

        n_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_ramp.color_ramp.elements[0].position = 0.42
        n_ramp.color_ramp.elements[0].color = (0.012, 0.012, 0.012, 1.0)  # 镜面积水
        n_ramp.color_ramp.elements[1].position = 0.60
        n_ramp.color_ramp.elements[1].color = (0.36, 0.36, 0.36, 1.0)    # 潮湿粗沥青
        nt.links.new(n_wn.outputs["Fac"], n_ramp.inputs["Fac"])
        nt.links.new(n_ramp.outputs["Color"], n_bsdf.inputs["Roughness"])

        # 水洼处压暗反照率并减弱法线凹凸，让镜面平滑如真水！
        if "Coat Weight" in n_bsdf.inputs:
            n_bsdf.inputs["Coat Weight"].default_value = 1.0
            n_bsdf.inputs["Coat Roughness"].default_value = 0.025
    elif os.path.exists(p_rough):
        n_r = nt.nodes.new("ShaderNodeTexImage")
        n_r.image = load_img(p_rough, 'Non-Color')
        n_r.projection = 'BOX'
        n_r.projection_blend = 0.22
        nt.links.new(n_map.outputs["Vector"], n_r.inputs["Vector"])
        n_rm = nt.nodes.new("ShaderNodeMath")
        n_rm.operation = 'MULTIPLY'
        n_rm.use_clamp = True
        n_rm.inputs[1].default_value = rough_mult
        nt.links.new(n_r.outputs["Color"], n_rm.inputs[0])
        nt.links.new(n_rm.outputs["Value"], n_bsdf.inputs["Roughness"])
    else:
        n_bsdf.inputs["Roughness"].default_value = 0.45 * rough_mult

    # Normal Map
    if os.path.exists(p_nor):
        n_ni = nt.nodes.new("ShaderNodeTexImage")
        n_ni.image = load_img(p_nor, 'Non-Color')
        n_ni.projection = 'BOX'
        n_ni.projection_blend = 0.22
        nt.links.new(n_map.outputs["Vector"], n_ni.inputs["Vector"])
        n_nm = nt.nodes.new("ShaderNodeNormalMap")
        n_nm.inputs["Strength"].default_value = normal_str if not wet_puddles else 0.38
        nt.links.new(n_ni.outputs["Color"], n_nm.inputs["Color"])
        nt.links.new(n_nm.outputs["Normal"], n_bsdf.inputs["Normal"])

    n_bsdf.inputs["Metallic"].default_value = metallic
    if not wet_puddles and coat > 0 and "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = coat
        n_bsdf.inputs["Coat Roughness"].default_value = coat_rough

    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    return mat


def make_cinema_materials():
    M = {}

    # 1. 电影级电镜红细胞（物理透明次表面胶质 + 极锐冰蓝 Fresnel 光膜 + 内部微纤维）
    mat_cell = bpy.data.materials.new("Cinema_Cell_IceBlue")
    mat_cell.use_nodes = True
    nt = mat_cell.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_add = nt.nodes.new("ShaderNodeAddShader")
    n_emi = nt.nodes.new("ShaderNodeEmission")
    n_lw  = nt.nodes.new("ShaderNodeLayerWeight")
    n_lw.inputs["Blend"].default_value = 0.42
    n_pow = nt.nodes.new("ShaderNodeMath"); n_pow.operation = 'POWER'; n_pow.inputs[1].default_value = 2.1
    n_cr  = nt.nodes.new("ShaderNodeValToRGB")
    n_cr.color_ramp.elements[0].position = 0.08
    n_cr.color_ramp.elements[0].color = (0.04, 0.22, 0.52, 1.0)
    e1 = n_cr.color_ramp.elements.new(0.55)
    e1.color = (0.28, 0.78, 1.0, 1.0)
    n_cr.color_ramp.elements[-1].position = 0.94
    n_cr.color_ramp.elements[-1].color = (0.85, 0.98, 1.0, 1.0)

    n_noise = nt.nodes.new("ShaderNodeTexNoise")
    n_noise.inputs["Scale"].default_value = 6.5
    n_noise.inputs["Detail"].default_value = 8.0
    n_bump = nt.nodes.new("ShaderNodeBump")
    n_bump.inputs["Strength"].default_value = 0.35
    n_bump.inputs["Distance"].default_value = 0.08
    nt.links.new(n_noise.outputs["Fac"], n_bump.inputs["Height"])

    n_bsdf.inputs["Base Color"].default_value = (0.14, 0.48, 0.88, 1.0)
    n_bsdf.inputs["Roughness"].default_value = 0.16
    if "Transmission Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Transmission Weight"].default_value = 0.62
    if "Subsurface Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Subsurface Weight"].default_value = 0.55
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = 0.9
        n_bsdf.inputs["Coat Roughness"].default_value = 0.06
    nt.links.new(n_bump.outputs["Normal"], n_bsdf.inputs["Normal"])

    nt.links.new(n_lw.outputs["Facing"], n_pow.inputs[0])
    nt.links.new(n_pow.outputs["Value"], n_cr.inputs["Fac"])
    nt.links.new(n_cr.outputs["Color"], n_emi.inputs["Color"])
    n_es = nt.nodes.new("ShaderNodeMath"); n_es.operation = 'MULTIPLY'; n_es.inputs[1].default_value = 6.2
    nt.links.new(n_pow.outputs["Value"], n_es.inputs[0])
    nt.links.new(n_es.outputs["Value"], n_emi.inputs["Strength"])

    nt.links.new(n_bsdf.outputs["BSDF"], n_add.inputs[0])
    nt.links.new(n_emi.outputs["Emission"], n_add.inputs[1])
    nt.links.new(n_add.outputs["Shader"], n_out.inputs["Surface"])
    M['cell_outer'] = mat_cell

    # 冰蓝生物电神经膜丝（精致纤细冷蓝电流光，告别粗白管！）
    mat_ten = bpy.data.materials.new("Cinema_Cell_Tendril")
    mat_ten.use_nodes = True
    nt = mat_ten.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_mix = nt.nodes.new("ShaderNodeMixShader")
    n_tr  = nt.nodes.new("ShaderNodeBsdfTransparent")
    n_emi = nt.nodes.new("ShaderNodeEmission")
    n_lw  = nt.nodes.new("ShaderNodeLayerWeight"); n_lw.inputs["Blend"].default_value = 0.35
    n_emi.inputs["Color"].default_value = (0.28, 0.76, 1.0, 1.0)
    n_emi.inputs["Strength"].default_value = 5.2
    nt.links.new(n_lw.outputs["Facing"], n_mix.inputs["Fac"])
    nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[1])
    nt.links.new(n_emi.outputs["Emission"], n_mix.inputs[2])
    nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
    M['cell_tendril'] = mat_ten

    # 2. 电影怪兽级猩红母体炭黑湿润角质 + 极细暗红熔岩毛细血脉（严格还原参考图漆黑压迫感！）
    mat_mf = bpy.data.materials.new("Cinema_Monster_Flesh")
    mat_mf.use_nodes = True
    nt = mat_mf.node_tree; nt.nodes.clear()
    n_out  = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_tc   = nt.nodes.new("ShaderNodeTexCoord")

    # 极深炭黑湿润反光几丁质皮肤（靠冰蓝细胞逆光 + 湿清漆勾勒恐怖雕塑肌肉！）
    n_bsdf.inputs["Base Color"].default_value = (0.010, 0.005, 0.008, 1.0)
    n_bsdf.inputs["Metallic"].default_value = 0.16
    n_bsdf.inputs["Roughness"].default_value = 0.22
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = 0.95
        n_bsdf.inputs["Coat Roughness"].default_value = 0.06

    # 真实扫描 dark_rock 法线叠加有机粗糙肌肉表皮
    p_dr_nor = os.path.join(PH_DIR, "textures", "dark_rock", "dark_rock_nor_gl_2k.jpg")
    if os.path.exists(p_dr_nor):
        n_mp = nt.nodes.new("ShaderNodeMapping")
        n_mp.inputs["Scale"].default_value = (0.65, 0.65, 0.65)
        nt.links.new(n_tc.outputs["Object"], n_mp.inputs["Vector"])
        n_ni = nt.nodes.new("ShaderNodeTexImage")
        n_ni.image = load_img(p_dr_nor, 'Non-Color')
        n_ni.projection = 'BOX'; n_ni.projection_blend = 0.25
        nt.links.new(n_mp.outputs["Vector"], n_ni.inputs["Vector"])
        n_nm = nt.nodes.new("ShaderNodeNormalMap")
        n_nm.inputs["Strength"].default_value = 1.85
        nt.links.new(n_ni.outputs["Color"], n_nm.inputs["Color"])
        nt.links.new(n_nm.outputs["Normal"], n_bsdf.inputs["Normal"])

    # 极细高频有机裂隙毛细血脉（大幅缩小宽度并强噪声扭曲，彻底消灭足球网格感！）
    n_distort = nt.nodes.new("ShaderNodeTexNoise")
    n_distort.inputs["Scale"].default_value = 3.2
    n_distort.inputs["Detail"].default_value = 8.0
    n_distort.inputs["Roughness"].default_value = 0.65
    n_vmix = nt.nodes.new("ShaderNodeMix")
    n_vmix.data_type = 'VECTOR'
    n_vmix.inputs["Factor"].default_value = 0.55
    nt.links.new(n_tc.outputs["Object"], n_vmix.inputs["A"])
    nt.links.new(n_distort.outputs["Color"], n_vmix.inputs["B"])

    n_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    n_vor.feature = 'DISTANCE_TO_EDGE'
    n_vor.inputs["Scale"].default_value = 3.8
    nt.links.new(n_vmix.outputs["Result"], n_vor.inputs["Vector"])

    # 噪声调制遮罩：只让局部胸腹/缝隙渗出深猩红岩浆细纹，其余 90% 保持深黑炭化皮肉！
    n_mask_n = nt.nodes.new("ShaderNodeTexNoise")
    n_mask_n.inputs["Scale"].default_value = 0.9
    n_mask_n.inputs["Detail"].default_value = 4.0
    nt.links.new(n_tc.outputs["Object"], n_mask_n.inputs["Vector"])

    n_cr_v = nt.nodes.new("ShaderNodeValToRGB")
    n_cr_v.color_ramp.elements[0].position = 0.0
    n_cr_v.color_ramp.elements[0].color = (1.0, 0.015, 0.035, 1.0)
    e_mid = n_cr_v.color_ramp.elements.new(0.018)
    e_mid.color = (0.18, 0.002, 0.006, 1.0)
    n_cr_v.color_ramp.elements[-1].position = 0.042
    n_cr_v.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(n_vor.outputs["Distance"], n_cr_v.inputs["Fac"])

    n_cr_m = nt.nodes.new("ShaderNodeValToRGB")
    n_cr_m.color_ramp.elements[0].position = 0.42
    n_cr_m.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
    n_cr_m.color_ramp.elements[1].position = 0.68
    n_cr_m.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_mask_n.outputs["Fac"], n_cr_m.inputs["Fac"])

    n_em_mul = nt.nodes.new("ShaderNodeMix")
    n_em_mul.data_type = 'RGBA'; n_em_mul.blend_type = 'MULTIPLY'; n_em_mul.inputs["Factor"].default_value = 1.0
    nt.links.new(n_cr_v.outputs["Color"], n_em_mul.inputs["A"])
    nt.links.new(n_cr_m.outputs["Color"], n_em_mul.inputs["B"])

    nt.links.new(n_em_mul.outputs["Result"], n_bsdf.inputs["Emission Color"])
    n_bsdf.inputs["Emission Strength"].default_value = 14.0
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    M['monster_flesh'] = mat_mf

    # 无面漆黑异形头颅专用（更纯净深黑炭化甲壳 + 微弱边缘血丝，还原参考图死神般压迫脸！）
    mat_skull = bpy.data.materials.new("Cinema_Monster_Skull")
    mat_skull.use_nodes = True
    nt = mat_skull.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = (0.008, 0.004, 0.006, 1.0)
    n_bsdf.inputs["Metallic"].default_value = 0.22
    n_bsdf.inputs["Roughness"].default_value = 0.16
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = 1.0
        n_bsdf.inputs["Coat Roughness"].default_value = 0.05
    n_lw = nt.nodes.new("ShaderNodeLayerWeight"); n_lw.inputs["Blend"].default_value = 0.28
    n_cr_s = nt.nodes.new("ShaderNodeValToRGB")
    n_cr_s.color_ramp.elements[0].position = 0.58
    n_cr_s.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    n_cr_s.color_ramp.elements[1].position = 0.96
    n_cr_s.color_ramp.elements[1].color = (0.95, 0.02, 0.05, 1.0)
    nt.links.new(n_lw.outputs["Facing"], n_cr_s.inputs["Fac"])
    nt.links.new(n_cr_s.outputs["Color"], n_bsdf.inputs["Emission Color"])
    n_bsdf.inputs["Emission Strength"].default_value = 5.5
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    M['monster_skull'] = mat_skull

    # 猩红发光血管与燃烧珊瑚触须（深暗血红向炽红过渡，不再泛粉白！）
    mat_mv = bpy.data.materials.new("Cinema_Monster_Vein")
    mat_mv.use_nodes = True
    nt = mat_mv.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = (0.06, 0.005, 0.01, 1.0)
    n_bsdf.inputs["Roughness"].default_value = 0.22
    n_bsdf.inputs["Emission Color"].default_value = (0.95, 0.018, 0.045, 1.0)
    n_bsdf.inputs["Emission Strength"].default_value = 6.2
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    M['monster_vein'] = mat_mv

    mat_mc = bpy.data.materials.new("Cinema_Monster_Claw")
    mat_mc.use_nodes = True
    nt = mat_mc.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = (0.015, 0.005, 0.008, 1.0)
    n_bsdf.inputs["Metallic"].default_value = 0.55
    n_bsdf.inputs["Roughness"].default_value = 0.18
    n_bsdf.inputs["Emission Color"].default_value = (0.85, 0.02, 0.04, 1.0)
    n_bsdf.inputs["Emission Strength"].default_value = 0.85
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    M['monster_claw'] = mat_mc

    # 3. 真实扫描 PBR 贫民区材质
    M['asphalt_wet']   = make_pbr_box_mat("Cinema_Asphalt_Wet", "asphalt_04", scale=(0.14, 0.14, 0.14), tint=(0.38, 0.42, 0.48), wet_puddles=True)
    M['brick_slum']    = make_pbr_box_mat("Cinema_Brick_Wet", "brick_4", scale=(0.35, 0.35, 0.35), tint=(0.48, 0.36, 0.34), rough_mult=0.68, normal_str=1.55, coat=0.45, coat_rough=0.14)
    M['concrete_dark'] = make_pbr_box_mat("Cinema_Concrete_Ruin", "chipped_concrete", scale=(0.24, 0.24, 0.24), tint=(0.44, 0.47, 0.52), rough_mult=0.72, normal_str=1.5, coat=0.35, coat_rough=0.18)
    M['rust_metal']    = make_pbr_box_mat("Cinema_Rust_Metal", "rusty_metal_02", scale=(0.45, 0.45, 0.45), tint=(0.55, 0.50, 0.48), rough_mult=0.75, normal_str=1.4, metallic=0.78)
    M['shutter_steel'] = make_pbr_box_mat("Cinema_Rusted_Shutter", "rusted_shutter", scale=(0.55, 0.55, 0.55), tint=(0.68, 0.72, 0.78), rough_mult=0.52, normal_str=1.4, metallic=0.82)

    # 绿色老楼屋顶防水涂料
    def simple_mat(nm, col, met=0.0, rgh=0.4, emi=None, estr=0.0, coat=0.0, trans=0.0):
        m = bpy.data.materials.new(nm)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs["Base Color"].default_value = (*col, 1.0)
        b.inputs["Metallic"].default_value = met
        b.inputs["Roughness"].default_value = rgh
        if emi and estr > 0:
            b.inputs["Emission Color"].default_value = (*emi, 1.0)
            b.inputs["Emission Strength"].default_value = estr
        if coat > 0 and "Coat Weight" in b.inputs:
            b.inputs["Coat Weight"].default_value = coat
            b.inputs["Coat Roughness"].default_value = 0.08
        if trans > 0 and "Transmission Weight" in b.inputs:
            b.inputs["Transmission Weight"].default_value = trans
        return m

    M['roof_green']    = simple_mat("Cinema_Roof_Green", (0.04, 0.12, 0.08), rgh=0.35, coat=0.6)
    M['win_cyan']      = simple_mat("Cinema_Win_Cyan", (0.28, 0.78, 1.0), rgh=0.08, emi=(0.24, 0.76, 1.0), estr=6.5)
    M['win_amber_dim'] = simple_mat("Cinema_Win_Amber", (0.95, 0.58, 0.22), rgh=0.10, emi=(1.0, 0.56, 0.18), estr=4.8)
    M['win_dark_glass']= simple_mat("Cinema_Win_DarkGlass", (0.02, 0.03, 0.05), met=0.1, rgh=0.04, coat=1.0)
    M['store_inside']  = simple_mat("Cinema_Store_Glow", (0.58, 0.78, 0.94), rgh=0.35, emi=(0.52, 0.76, 0.96), estr=1.45)
    M['fire_ember']    = simple_mat("Cinema_Fire_Ember", (1.0, 0.24, 0.03), rgh=0.3, emi=(1.0, 0.26, 0.04), estr=18.0)
    M['claw_scar']     = simple_mat("Cinema_Claw_Scar", (1.0, 0.05, 0.07), rgh=0.2, emi=(1.0, 0.07, 0.07), estr=15.0)

    # S2A 便利店超清韩文霓虹灯箱（真实 UV 图像自发光）
    mat_s2a = bpy.data.materials.new("Cinema_S2A_NeonSign")
    mat_s2a.use_nodes = True
    nt = mat_s2a.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_img = nt.nodes.new("ShaderNodeTexImage")
    s2a_p = os.path.join(CUSTOM_TEX, "s2a_sign_neon.png")
    if os.path.exists(s2a_p):
        n_img.image = load_img(s2a_p, 'sRGB')
    n_bsdf.inputs["Roughness"].default_value = 0.12
    nt.links.new(n_img.outputs["Color"], n_bsdf.inputs["Base Color"])
    nt.links.new(n_img.outputs["Color"], n_bsdf.inputs["Emission Color"])
    n_bsdf.inputs["Emission Strength"].default_value = 3.8
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    M['store_sign'] = mat_s2a

    # 游荡尸材质（粗糙腐败尸皮 + 阴冷泥污湿斑，彻底告别橡胶玩具反光！）
    M['zombie_skin']    = make_pbr_box_mat("Cinema_Zombie_Skin", "dark_rock", scale=(1.8, 1.8, 1.8), tint=(0.24, 0.29, 0.27), rough_mult=0.88, normal_str=1.9, coat=0.22, coat_rough=0.38)
    M['zombie_crystal'] = simple_mat("Cinema_Zombie_Crystal", (0.36, 0.76, 1.0), met=0.25, rgh=0.10, emi=(0.28, 0.74, 1.0), estr=5.5, trans=0.6)
    M['zombie_eye']     = simple_mat("Cinema_Zombie_Eye", (0.95, 0.98, 1.0), rgh=0.05, emi=(0.88, 0.96, 1.0), estr=12.0)

    # 4. 物理镜面汉江水面（真凹凸水波 + IOR 1.333 反射对岸摩天楼灯火与巨兽火光！）
    mat_han = bpy.data.materials.new("Cinema_Han_Water")
    mat_han.use_nodes = True
    nt = mat_han.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_tc = nt.nodes.new("ShaderNodeTexCoord")
    n_mp = nt.nodes.new("ShaderNodeMapping"); n_mp.inputs["Scale"].default_value = (0.35, 1.15, 1.0)
    nt.links.new(n_tc.outputs["Object"], n_mp.inputs["Vector"])
    n_wn = nt.nodes.new("ShaderNodeTexNoise"); n_wn.inputs["Scale"].default_value = 3.2; n_wn.inputs["Detail"].default_value = 8.0
    nt.links.new(n_mp.outputs["Vector"], n_wn.inputs["Vector"])
    n_bp = nt.nodes.new("ShaderNodeBump"); n_bp.inputs["Strength"].default_value = 0.22; n_bp.inputs["Distance"].default_value = 0.06
    nt.links.new(n_wn.outputs["Fac"], n_bp.inputs["Height"])

    n_bsdf.inputs["Base Color"].default_value = (0.008, 0.015, 0.026, 1.0)
    n_bsdf.inputs["Roughness"].default_value = 0.032
    n_bsdf.inputs["IOR"].default_value = 1.333
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = 1.0
        n_bsdf.inputs["Coat Roughness"].default_value = 0.02
    nt.links.new(n_bp.outputs["Normal"], n_bsdf.inputs["Normal"])
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    M['han_water'] = mat_han

    M['hill_dark'] = make_pbr_box_mat("Cinema_Hill_Dark", "dark_rock", scale=(0.08, 0.08, 0.08), tint=(0.14, 0.16, 0.18), rough_mult=0.9, normal_str=1.2)

    # 5. 江南写实玻璃幕墙摩天大楼（使用定制 1024 窗格贴图 + 镜面物理反射！）
    mat_sky = bpy.data.materials.new("Cinema_Skyline_Glass")
    mat_sky.use_nodes = True
    nt = mat_sky.node_tree; nt.nodes.clear()
    n_out  = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_tc   = nt.nodes.new("ShaderNodeTexCoord")
    n_mp   = nt.nodes.new("ShaderNodeMapping"); n_mp.inputs["Scale"].default_value = (0.075, 0.075, 0.065)
    nt.links.new(n_tc.outputs["Object"], n_mp.inputs["Vector"])

    for key, fname, cspace in [("col", "skyline_facade_color.png", 'sRGB'),
                               ("emi", "skyline_facade_emit.png",  'sRGB'),
                               ("rgh", "skyline_facade_rough.png", 'Non-Color')]:
        ni = nt.nodes.new("ShaderNodeTexImage")
        ni.image = load_img(os.path.join(CUSTOM_TEX, fname), cspace)
        ni.projection = 'BOX'; ni.projection_blend = 0.02
        nt.links.new(n_mp.outputs["Vector"], ni.inputs["Vector"])
        if key == "col": nt.links.new(ni.outputs["Color"], n_bsdf.inputs["Base Color"])
        elif key == "emi": nt.links.new(ni.outputs["Color"], n_bsdf.inputs["Emission Color"])
        elif key == "rgh": nt.links.new(ni.outputs["Color"], n_bsdf.inputs["Roughness"])

    n_bsdf.inputs["Metallic"].default_value = 0.55
    n_bsdf.inputs["Emission Strength"].default_value = 4.2
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    M['tower_glass']    = mat_sky
    M['tower_lit_gold'] = simple_mat("Cinema_Tower_CrownGold", (1.0, 0.78, 0.36), met=0.2, rgh=0.15, emi=(1.0, 0.74, 0.32), estr=8.0)
    M['tower_lit_cool'] = simple_mat("Cinema_Tower_CrownCool", (0.55, 0.82, 1.0), met=0.2, rgh=0.15, emi=(0.48, 0.78, 1.0), estr=7.0)
    M['beacon_red']     = simple_mat("Cinema_Roof_RedBeacon", (1.0, 0.06, 0.08), rgh=0.1, emi=(1.0, 0.06, 0.08), estr=16.0)

    # 6. 富人区黑金奢华卡拉拉镜面大理石（基于真实扫描 marble_01 反相淬炼鎏金矿脉！）
    def make_blackgold_marble(nm, rough=0.045, scale=0.22):
        m = bpy.data.materials.new(nm)
        m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_mp = nt.nodes.new("ShaderNodeMapping"); n_mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(n_tc.outputs["Object"], n_mp.inputs["Vector"])

        p_m = os.path.join(PH_DIR, "textures", "marble_01", "marble_01_Diffuse_2k.jpg")
        if os.path.exists(p_m):
            n_img = nt.nodes.new("ShaderNodeTexImage")
            n_img.image = load_img(p_m, 'sRGB')
            n_img.projection = 'BOX'; n_img.projection_blend = 0.25
            nt.links.new(n_mp.outputs["Vector"], n_img.inputs["Vector"])

            # 映射为极深黑曜石基底 + 淡金大理石细纹
            n_ramp = nt.nodes.new("ShaderNodeValToRGB")
            n_ramp.color_ramp.elements[0].position = 0.18
            n_ramp.color_ramp.elements[0].color = (0.34, 0.24, 0.10, 1.0)  # 隐约金脉
            e1 = n_ramp.color_ramp.elements.new(0.45)
            e1.color = (0.032, 0.028, 0.032, 1.0)
            n_ramp.color_ramp.elements[-1].position = 0.85
            n_ramp.color_ramp.elements[-1].color = (0.012, 0.011, 0.015, 1.0)
            nt.links.new(n_img.outputs["Color"], n_ramp.inputs["Fac"])
            nt.links.new(n_ramp.outputs["Color"], n_bsdf.inputs["Base Color"])
        else:
            n_bsdf.inputs["Base Color"].default_value = (0.018, 0.016, 0.020, 1.0)

        n_bsdf.inputs["Metallic"].default_value = 0.12
        n_bsdf.inputs["Roughness"].default_value = rough
        if "Coat Weight" in n_bsdf.inputs:
            n_bsdf.inputs["Coat Weight"].default_value = 1.0
            n_bsdf.inputs["Coat Roughness"].default_value = rough * 0.7
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        return m

    M['marble_black']  = make_blackgold_marble("Cinema_Marble_Floor", rough=0.028, scale=0.20)
    M['marble_wall']   = make_blackgold_marble("Cinema_Marble_Wall",  rough=0.12,  scale=0.25)
    M['gold_brushed']  = simple_mat("Cinema_Gold_Brushed", (0.92, 0.68, 0.26), met=0.98, rgh=0.16, emi=(0.88, 0.62, 0.20), estr=0.28, coat=0.6)
    M['gold_led']      = simple_mat("Cinema_Gold_LED", (1.0, 0.78, 0.36), rgh=0.12, emi=(1.0, 0.72, 0.28), estr=4.2)
    M['crystal_drop']  = simple_mat("Cinema_Crystal_Glass", (1.0, 0.88, 0.66), met=0.1, rgh=0.03, emi=(1.0, 0.76, 0.36), estr=4.5, trans=0.88)
    M['glass_clear']   = simple_mat("Cinema_Glass_Clear", (0.85, 0.93, 1.0), rgh=0.02, trans=0.95)
    M['car_paint']     = simple_mat("Cinema_Car_Obsidian", (0.015, 0.018, 0.024), met=0.85, rgh=0.08, coat=1.0)
    M['car_headlight'] = simple_mat("Cinema_Car_Head", (1.0, 0.96, 0.86), rgh=0.08, emi=(1.0, 0.92, 0.78), estr=10.0)
    M['car_taillight'] = simple_mat("Cinema_Car_Tail", (1.0, 0.08, 0.08), rgh=0.08, emi=(1.0, 0.08, 0.06), estr=9.0)

    # 舞池权贵与礼服材质（深丝绒礼服 + 自然深褐发色 + 哑金假面，彻底消灭大白灯泡头！）
    M['suit_velvet']    = simple_mat("Cinema_Suit_Velvet", (0.018, 0.018, 0.024), met=0.08, rgh=0.45)
    M['gown_crimson']   = simple_mat("Cinema_Gown_Crimson", (0.42, 0.02, 0.055), met=0.22, rgh=0.22, coat=0.7)
    M['gown_navy']      = simple_mat("Cinema_Gown_Navy", (0.03, 0.055, 0.20), met=0.28, rgh=0.22, coat=0.7)
    M['gown_champagne'] = simple_mat("Cinema_Gown_Champagne", (0.76, 0.58, 0.28), met=0.68, rgh=0.20, coat=0.6)
    M['mask_gold']      = simple_mat("Cinema_Mask_Gold", (0.92, 0.70, 0.28), met=0.98, rgh=0.18, emi=(0.85, 0.60, 0.20), estr=0.35)
    M['skin_pale']      = simple_mat("Cinema_Skin_Pale", (0.46, 0.34, 0.28), rgh=0.48)
    M['hair_dark']      = simple_mat("Cinema_Hair_Dark", (0.022, 0.018, 0.020), rgh=0.38)

    # 高空礼花发光星点 & 极细自然 3D 暴雨雨丝 & 精致低密度体积雨雾
    M['fw_gold']        = simple_mat("Cinema_FW_Gold", (1.0, 0.80, 0.32), rgh=0.1, emi=(1.0, 0.74, 0.24), estr=28.0)
    M['fw_rose']        = simple_mat("Cinema_FW_Rose", (1.0, 0.42, 0.55), rgh=0.1, emi=(1.0, 0.35, 0.48), estr=25.0)
    M['fw_ice']         = simple_mat("Cinema_FW_Ice",  (0.60, 0.88, 1.0), rgh=0.1, emi=(0.50, 0.86, 1.0), estr=24.0)
    M['rain_drop']      = simple_mat("Cinema_Rain_Streak", (0.68, 0.84, 1.0), rgh=0.05, emi=(0.32, 0.56, 0.82), estr=0.45, trans=0.90)

    # 3D 体积雨雾盒（克制极薄 0.0014 密度：保留深黑电影反差同时透出真实丁达尔神光！）
    mat_vol = bpy.data.materials.new("Cinema_Volume_RainMist")
    mat_vol.use_nodes = True
    nt = mat_vol.node_tree; nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    n_vol.inputs["Color"].default_value = (0.38, 0.54, 0.82, 1.0)
    n_vol.inputs["Density"].default_value = 0.0014
    n_vol.inputs["Anisotropy"].default_value = 0.72
    nt.links.new(n_vol.outputs["Volume"], n_out.inputs["Volume"])
    M['volume_mist'] = mat_vol

    return M


# =============================================================================
# 3. 写实 Poly Haven 3D 高精道具导入器 + 高精主角 GLB 热加载接口
# =============================================================================
def import_gltf_asset(gltf_path, name_prefix, col, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    if not os.path.exists(gltf_path):
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=gltf_path)
    added = [o for o in bpy.data.objects if o not in before]
    if not added:
        return None
    holder = make_empty(name_prefix, loc=loc, rot=rot, parent=parent, col=col)
    holder.scale = (scale, scale, scale)
    for o in added:
        link_obj(o, col)
        if o.parent is None:
            o.parent = holder
    return holder


def check_highpoly_override(filename, target_name, col, loc, rot, target_height, parent=None):
    """若用户在 cinema/highpoly_import/ 放入混元3D/Tripo生成的高精 .glb，自动对齐身高与地面无缝替换！"""
    path = os.path.join(HIGHPOLY_DIR, filename)
    if not os.path.exists(path):
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    if not added:
        return None
    holder = make_empty(target_name + "_HighPolyGLB", loc=loc, rot=rot, parent=parent, col=col)
    min_z, max_z = 1e9, -1e9
    for o in added:
        link_obj(o, col)
        if o.type == 'MESH':
            for v in o.bound_box:
                wv = o.matrix_world @ Vector(v)
                min_z = min(min_z, wv.z)
                max_z = max(max_z, wv.z)
    h = max(0.01, max_z - min_z)
    sc = target_height / h
    for o in added:
        if o.parent is None:
            o.parent = holder
            o.scale = (o.scale.x * sc, o.scale.y * sc, o.scale.z * sc)
            o.location.z -= min_z * sc
    print(f"[HIGHPOLY] Loaded custom high-poly GLB override: {filename} -> height={target_height}m")
    return holder


# =============================================================================
# 4. 模块 A：6 颗高精 Subdivision + Displace 双凹红细胞 + 28 条生物电神经膜丝
# =============================================================================
def build_biconcave_rbc_cinema(name, radius, loc, rot, mat, col, parent):
    bm = bmesh.new()
    n_u, n_v = 48, 28
    rings = []
    top_z = radius * 0.5 * 0.207
    v_top = bm.verts.new(Vector((0, 0, top_z)))
    v_bot = bm.verts.new(Vector((0, 0, -top_z)))
    for iv in range(1, n_v):
        th = math.pi * iv / float(n_v)
        r_norm = math.sin(th)
        r2 = r_norm * r_norm
        half_z = 0.5 * math.sqrt(max(0.0, 1.0 - r2)) * (0.207 + 2.003 * r2 - 1.123 * r2 * r2)
        z_base = (1.0 if th <= math.pi * 0.5 else -1.0) * half_z * radius * 1.22
        r_base = r_norm * radius
        ring = []
        for iu in range(n_u):
            phi = 2.0 * math.pi * iu / float(n_u)
            bump = 1.0 + 0.036 * math.sin(phi * 5.0 + th * 4.0) * math.cos(phi * 3.0 - th * 6.0)
            ring.append(bm.verts.new(Vector((
                r_base * math.cos(phi) * bump,
                r_base * math.sin(phi) * bump,
                z_base * (1.0 + 0.045 * math.sin(phi * 7.0 + r_norm * 5.0))
            ))))
        rings.append(ring)
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        bm.faces.new((v_top, rings[0][iu], rings[0][iun]))
        bm.faces.new((v_bot, rings[-1][iun], rings[-1][iu]))
    for ir in range(len(rings) - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
    obj = finish_bmesh(name, bm, mat, col, loc=loc, rot=rot, parent=parent, smooth=True)
    sub = obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 2
    return obj


def build_cells_cinema(M, col):
    root = make_empty("Cells_Group", loc=(0, 0, 0), col=col)
    specs = [
        ("Cell_RBC_01", 3.8, (-11.6,  2.2, 16.0), (0.68,  0.52, -0.32)),
        ("Cell_RBC_02", 3.1, ( -7.8,  5.2, 19.8), (0.95, -0.45,  0.42)),
        ("Cell_RBC_03", 3.9, ( -4.6,  8.6, 23.6), (1.12,  0.22, -0.25)),
        ("Cell_RBC_04", 2.2, (-13.8,  7.4, 11.2), (0.42,  0.88,  0.28)),
        ("Cell_RBC_05", 1.9, ( -2.4, 10.6, 21.0), (0.78, -0.62,  0.70)),
        ("Cell_RBC_06", 1.5, (-10.0, -2.5, 22.0), (0.35,  0.45,  0.90)),
    ]
    cell_objs = []
    for i, (nm, rad, loc, rot) in enumerate(specs):
        cobj = build_biconcave_rbc_cinema(nm, rad, loc, rot, M['cell_outer'], col, root)
        # 缓慢失重浮游关键帧（1-120帧完美首尾循环）
        for f in (1, 60, 120):
            phase = 0.0 if f in (1, 120) else 1.0
            cobj.location = Vector(loc) + Vector((0.35 * phase * (1 if i % 2 == 0 else -1), 0.0, 0.65 * phase))
            cobj.keyframe_insert("location", frame=f)
            cobj.rotation_euler = Euler((rot[0], rot[1] + 0.18 * phase, rot[2] + 0.12 * phase), 'XYZ')
            cobj.keyframe_insert("rotation_euler", frame=f)
        cell_objs.append(cobj)

    # 16 条精致纤细冰蓝生物电神经丝（优雅流向巨兽脊背，不乱绕成毛线团！）
    bm_t = bmesh.new()
    anchors = [Vector(s[2]) for s in specs]
    targets = [
        Vector((-4.6, -0.8, 14.8)), Vector((-5.2, -0.4, 12.6)),
        Vector((-4.0,  0.2, 11.2)), Vector((-6.0, -1.2,  9.8)),
        Vector((-3.4, -0.5, 16.4)), Vector((-5.6, -1.6,  8.0)),
    ]
    for idx in range(16):
        c_pos = anchors[idx % len(anchors)]
        t_pos = targets[idx % len(targets)]
        m1 = c_pos.lerp(t_pos, 0.35) + Vector((math.sin(idx*1.4)*0.8, math.cos(idx*1.2)*0.6, math.sin(idx*1.9)*0.7))
        m2 = c_pos.lerp(t_pos, 0.70) + Vector((math.cos(idx*1.8)*0.6, math.sin(idx*1.6)*0.5, -0.4 + math.cos(idx)*0.5))
        pts = catmull([c_pos, m1, m2, t_pos], steps=6)
        rads = [0.016 + 0.014 * math.sin(math.pi * k / (len(pts) - 1)) for k in range(len(pts))]
        add_tube(bm_t, pts, rads, segs=6, noise_amp=0.14)

    finish_bmesh("Cell_BioElectric_Tendrils", bm_t, M['cell_tendril'], col, parent=root, smooth=True)
    return root


# =============================================================================
# 5. 模块 B：无缝连续体素雕刻猩红母体巨兽（100% 连贯解剖肌肉 + 3D 裂隙置换，永不断节！）
# =============================================================================
def sculpt_mesh_remesh(name, bm, mat, col, parent=None, voxel_size=0.09, displace_str=0.075):
    """将连续多段解剖几何转换为 Voxel Remesh 无缝生物体素雕塑 + 肌肉筋膜真实凹凸置换！"""
    obj = finish_bmesh(name, bm, mat, col, parent=parent, smooth=True)
    rem = obj.modifiers.new("VoxelRemesh", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = voxel_size
    rem.use_smooth_shade = True

    if displace_str > 0:
        tex = bpy.data.textures.new(name + "_DispTex", type='CLOUDS')
        tex.noise_scale = 0.38
        tex.noise_depth = 3
        disp = obj.modifiers.new("MuscleDisplace", 'DISPLACE')
        disp.texture = tex
        disp.strength = displace_str
        disp.mid_level = 0.5
    return obj


def build_monster_cinema(M, col):
    root = make_empty("Monster_Root", loc=(-3.6, -1.2, 0.0), rot=(0.0, 0.0, -0.36), col=col)

    override = check_highpoly_override("monster.glb", "Monster_Hero", col, (0, 0, 0), (0, 0, 0), 19.2, parent=root)
    if override:
        return root

    # --- 1. 下肢与骨盆（无缝连续体素肌肉雕塑，绝不断节！）---
    bm_low = bmesh.new()
    leg_l = catmull([(-1.45, 0.65, 0.0), (-1.58, 0.25, 2.4), (-1.48, -0.25, 4.9), (-1.08, -0.05, 7.2)], 6)
    leg_r = catmull([( 1.65,-1.35, 0.0), ( 1.72,-0.95, 2.3), ( 1.52, -0.45, 4.8), ( 1.05, -0.08, 7.2)], 6)
    l_rads = [0.68, 0.56, 0.62, 0.68, 0.66, 0.72, 0.80, 0.88, 0.94, 0.96, 1.02, 1.08, 1.12, 1.10, 1.05, 1.02, 0.98, 0.96, 0.95]
    add_tube(bm_low, leg_l, l_rads, segs=14, noise_amp=0.14)
    add_tube(bm_low, leg_r, l_rads, segs=14, noise_amp=0.14)
    add_tube(bm_low, catmull([(-1.05, -0.05, 6.9), (0.0, -0.08, 7.35), (1.05, -0.08, 6.9)], 5), [1.08]*11, segs=14, noise_amp=0.10)
    sculpt_mesh_remesh("Monster_LowerBody_Sculpt", bm_low, M['monster_flesh'], col, parent=root, voxel_size=0.12, displace_str=0.08)

    # --- 2. 脊柱与胸廓（枢轴驱动强力呼吸与俯冲撕裂！）---
    spine_piv = make_empty("Monster_Spine_Pivot", loc=(0.0, 0.0, 7.2), col=col, parent=root)
    bm_torso = bmesh.new()
    t_pts = catmull([(0.0, 0.0, -0.2), (0.1, -0.22, 1.6), (0.3, -0.60, 3.3), (0.62, -1.08, 4.9), (1.02, -1.62, 6.1)], 6)
    t_rads = [max(0.72, 1.12 + 1.22*math.sin((k/(len(t_pts)-1))*math.pi*0.86) - 0.52*((k/(len(t_pts)-1))**3)) for k in range(len(t_pts))]
    add_tube(bm_torso, t_pts, t_rads, segs=18, noise_amp=0.12)
    sh_pts = catmull([(-2.55, -0.25, 4.65), (-1.30, -0.72, 5.15), (0.60, -1.02, 5.05), (1.90, -1.08, 5.15), (2.75, -0.92, 4.65)], 5)
    add_tube(bm_torso, sh_pts, [0.98 + 0.28*math.sin(math.pi*k/(len(sh_pts)-1)) for k in range(len(sh_pts))], segs=14, noise_amp=0.14)
    sculpt_mesh_remesh("Monster_Torso_Sculpt", bm_torso, M['monster_flesh'], col, parent=spine_piv, voxel_size=0.11, displace_str=0.09)

    # 胸口与躯干纤细猩红熔岩血脉 + 暗黑血肉丝缕
    bm_veins = bmesh.new()
    bm_wisps = bmesh.new()
    for r_i in range(7):
        zh = 1.0 + r_i * 0.58
        w_s = 1.10 + 0.44 * math.sin(r_i * 0.52)
        for sgn in (-1, 1):
            pts = catmull([
                (0.45, -1.76 - 0.12*math.sin(r_i), zh - 0.10),
                (0.45 + sgn*w_s*0.64, -1.46, zh + 0.14),
                (0.45 + sgn*w_s*1.08, -0.60, zh + 0.25),
            ], 4)
            add_tube(bm_veins, pts, [0.055 - 0.028*(k/len(pts)) for k in range(len(pts))], segs=6, noise_amp=0.18)
    core_pts = catmull([(0.34, -1.68, 1.4), (0.54, -1.94, 2.9), (0.74, -1.88, 4.3), (0.94, -1.68, 5.5)], 5)
    add_tube(bm_veins, core_pts, [0.09 + 0.04*math.sin(k*0.6) for k in range(len(core_pts))], segs=7, noise_amp=0.22)

    for wi in range(14):
        sgn = -1 if wi % 2 == 0 else 1
        zh = 1.0 + (wi // 2) * 0.62
        p0 = Vector((sgn * 1.45, -0.65, zh))
        p1 = Vector((sgn * 2.55, -0.15 + math.sin(wi)*0.5, zh - 0.55))
        p2 = Vector((sgn * 3.65,  0.55 + math.cos(wi)*0.6, zh - 1.45))
        pts_w = catmull([p0, p1, p2], 4)
        add_tube(bm_wisps, pts_w, [0.09*(1.0 - 0.85*k/len(pts_w)) for k in range(len(pts_w))], segs=6, noise_amp=0.2)

    finish_bmesh("Monster_Torso_Veins", bm_veins, M['monster_vein'], col, parent=spine_piv)
    finish_bmesh("Monster_Torso_Wisps", bm_wisps, M['monster_flesh'], col, parent=spine_piv)

    # --- 3. 漆黑死神光滑无面异形头颅 + 32 根有机分叉燃烧珊瑚触须 ---
    head_piv = make_empty("Monster_Head_Pivot", loc=(1.05, -1.75, 6.05), rot=(0.24, 0.0, 0.28), col=col, parent=spine_piv)
    bm_hd = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hd, u_segments=32, v_segments=22, radius=1.0)
    for v in bm_hd.verts:
        v.co.x *= 1.42; v.co.y *= 1.72; v.co.z *= 1.92
        if v.co.z < 0:
            t = abs(v.co.z) / 1.92
            v.co.x *= (1.0 - 0.38 * t); v.co.y -= 0.36 * t
        v.co.z += 1.65
    finish_bmesh("Monster_Skull_Sculpt", bm_hd, M['monster_skull'], col, parent=head_piv, smooth=True)

    # 32 根独立动态珊瑚触须（纤细火焰珊瑚感！）
    tent_objs = []
    for ti in range(32):
        az = (ti / 32.0) * math.pi * 2.0
        elev = 0.14 + 0.78 * ((ti * 7) % 13) / 12.0
        if math.sin(az) < -0.50 and elev < 0.60:
            az += math.pi * 0.82
        rdir = Vector((math.cos(az)*math.cos(elev), math.sin(az)*math.cos(elev) + 0.25, math.sin(elev))).normalized()
        rpos = Vector((rdir.x * 1.30, rdir.y * 1.52, 1.65 + rdir.z * 1.75))
        bm_t = bmesh.new()
        length = 2.0 + (ti % 5) * 0.58
        side_v = rdir.cross(Vector((0, 0, 1)))
        side_v = Vector((1, 0, 0)) if side_v.length < 0.05 else side_v.normalized()
        up_v = side_v.cross(rdir).normalized()
        pts, rads = [], []
        for k in range(14):
            f = k / 13.0
            w1 = math.sin(f * math.pi * 2.4 + ti * 0.9) * 0.48 * f
            w2 = math.cos(f * math.pi * 1.8 + ti * 1.3) * 0.38 * f
            pts.append(rdir * (length * f) + side_v * w1 + up_v * (w2 + 0.42 * f * f))
            rads.append(0.16 * ((1.0 - f) ** 1.35) + 0.014)
        add_tube(bm_t, pts, rads, segs=7, noise_amp=0.18)
        if ti % 2 == 0:
            bs = pts[5]
            bdir = (rdir + side_v * (0.75 if ti % 4 == 0 else -0.75) + up_v * 0.4).normalized()
            bpts = [bs + bdir * (1.25 * j / 6.0) + up_v * (0.20 * math.sin(j)) for j in range(7)]
            add_tube(bm_t, bpts, [0.075*(1.0 - j/6.5) + 0.012 for j in range(7)], segs=6)
        tobj = finish_bmesh(f"Monster_Tentacle_{ti+1:02d}", bm_t, M['monster_vein'], col, loc=rpos, parent=head_piv)
        tent_objs.append((tobj, ti))

    # --- 4. 右臂撕裂巨爪（完整连续无缝雕塑，健壮前伸猛劈高架桥！）---
    arm_r_piv = make_empty("Monster_ArmR_Pivot", loc=(2.45, -0.75, 4.75), col=col, parent=spine_piv)
    bm_uar = bmesh.new()
    uar_pts = catmull([(0, 0, 0), (1.15, -0.58, -1.08), (2.30, -1.15, -2.30), (3.35, -1.58, -3.48)], 5)
    add_tube(bm_uar, uar_pts, [0.88 - 0.36*(k/len(uar_pts)) for k in range(len(uar_pts))], segs=12, noise_amp=0.14)
    sculpt_mesh_remesh("Monster_UpperArmR_Sculpt", bm_uar, M['monster_flesh'], col, parent=arm_r_piv, voxel_size=0.09, displace_str=0.05)

    far_piv = make_empty("Monster_ForearmR_Pivot", loc=(3.35, -1.58, -3.48), col=col, parent=arm_r_piv)
    bm_far = bmesh.new()
    far_pts = catmull([(0, 0, 0), (1.10, -0.68, -0.96), (2.25, -1.32, -1.98), (3.25, -1.85, -2.88)], 5)
    add_tube(bm_far, far_pts, [0.54 - 0.16*(k/len(far_pts)) for k in range(len(far_pts))], segs=12, noise_amp=0.14)
    sculpt_mesh_remesh("Monster_ForearmR_Sculpt", bm_far, M['monster_flesh'], col, parent=far_piv, voxel_size=0.08, displace_str=0.045)

    claw_r_piv = make_empty("Monster_ClawR_Pivot", loc=(3.25, -1.85, -2.88), col=col, parent=far_piv)
    bm_cr = bmesh.new()
    for fi in range(5):
        sp = (fi - 2) * 0.36
        cpts = catmull([
            (0, 0, 0),
            (0.80, -0.45 + sp*0.65, -0.35),
            (1.65, -0.95 + sp*1.05, -1.20),
            (2.15, -1.15 + sp*1.20, -2.35),
        ], 4)
        add_tube(bm_cr, cpts, [0.15*(1.0 - 0.88*k/len(cpts)) + 0.016 for k in range(len(cpts))], segs=7)
    finish_bmesh("Monster_ClawR_Talons", bm_cr, M['monster_claw'], col, parent=claw_r_piv)

    # --- 5. 左臂垂挂利爪（无缝连续雕塑！）---
    arm_l_piv = make_empty("Monster_ArmL_Pivot", loc=(-2.35, -0.25, 4.70), col=col, parent=spine_piv)
    bm_ual = bmesh.new()
    ual_pts = catmull([(0, 0, 0), (-0.75, -0.30, -1.8), (-1.38, -0.78, -3.8), (-1.15, -1.38, -6.1), (-0.45, -1.85, -7.7)], 5)
    add_tube(bm_ual, ual_pts, [0.80 - 0.42*(k/len(ual_pts)) for k in range(len(ual_pts))], segs=12, noise_amp=0.14)
    sculpt_mesh_remesh("Monster_ArmL_Sculpt", bm_ual, M['monster_flesh'], col, parent=arm_l_piv, voxel_size=0.09, displace_str=0.05)

    bm_cl = bmesh.new()
    hl = Vector((-0.45, -1.85, -7.7))
    for fi in range(5):
        sp = (fi - 2) * 0.28
        cp = catmull([hl, hl + Vector((sp*0.7, -0.35, -0.8)), hl + Vector((sp*1.1 + 0.25, -0.68, -1.85))], 3)
        add_tube(bm_cl, cp, [0.12*(1.0 - 0.85*k/len(cp)) + 0.014 for k in range(len(cp))], segs=6)
    finish_bmesh("Monster_ClawL_Talons", bm_cl, M['monster_claw'], col, parent=arm_l_piv)

    # --- 6. 120 帧电影级撕裂动作关键帧 ---
    kf_spine = [(1, (0.04, 0.0, 0.0)), (34, (-0.10, 0.0, 0.12)), (50, (0.20, 0.0, -0.16)), (80, (0.09, 0.0, 0.05)), (120, (0.04, 0.0, 0.0))]
    for f, r in kf_spine:
        spine_piv.rotation_euler = Euler(r, 'XYZ'); spine_piv.keyframe_insert("rotation_euler", frame=f)

    kf_arm = [(1, (0.08, -0.08, 0.10)), (34, (-0.22, -0.28, -0.18)), (50, (0.26, 0.28, 0.22)), (76, (0.16, 0.12, 0.34)), (120, (0.08, -0.08, 0.10))]
    for f, r in kf_arm:
        arm_r_piv.rotation_euler = Euler(r, 'XYZ'); arm_r_piv.keyframe_insert("rotation_euler", frame=f)

    kf_far = [(1, (0.0, 0.0, 0.0)), (34, (-0.26, -0.34, 0.0)), (50, (0.22, 0.22, 0.0)), (120, (0.0, 0.0, 0.0))]
    for f, r in kf_far:
        far_piv.rotation_euler = Euler(r, 'XYZ'); far_piv.keyframe_insert("rotation_euler", frame=f)

    kf_head = [(1, (0.22, 0.0, 0.26)), (34, (0.08, 0.04, 0.16)), (50, (0.34, -0.04, 0.32)), (120, (0.22, 0.0, 0.26))]
    for f, r in kf_head:
        head_piv.rotation_euler = Euler(r, 'XYZ'); head_piv.keyframe_insert("rotation_euler", frame=f)

    for tobj, ti in tent_objs:
        base_r = tobj.rotation_euler.copy()
        for f, amp in [(1, 0.0), (40, 0.20), (80, -0.18), (120, 0.0)]:
            sgn = 1.0 if ti % 2 == 0 else -1.0
            tobj.rotation_euler = Euler((base_r.x + amp*sgn, base_r.y, base_r.z + amp*0.8*(-sgn)), 'XYZ')
            tobj.keyframe_insert("rotation_euler", frame=f)

    return root


# =============================================================================
# 6. 模块 C：右下方写实暴雨贫民区 + 高精断桥 + 写实 Poly Haven 道具 + 3 只实心体素游荡尸
# =============================================================================
def build_zombie_cinema(name, loc, rot_z, stage, M, col, parent):
    z_root = make_empty(name, loc=loc, rot=(0.0, 0.0, rot_z), col=col, parent=parent)
    override = check_highpoly_override(f"zombie_stage{stage}.glb", name, col, (0, 0, 0), (0, 0, 0), 1.82, parent=z_root)
    if override:
        return z_root

    # 实心连续解剖体素雕塑游荡尸（100% 完整显现，绝不隐身！）
    bm_z = bmesh.new()
    for sx in (-0.17, 0.17):
        lpts = catmull([(sx*1.05, 0.05, 0.0), (sx*1.02, -0.14, 0.48), (sx*0.85, 0.04, 0.94)], 4)
        add_tube(bm_z, lpts, [0.09, 0.08, 0.095, 0.09, 0.105, 0.115, 0.125, 0.12, 0.12], segs=9, noise_amp=0.14)
    # 骨盆 + 佝偻枯瘦胸腔 + 宽肩
    tpts = catmull([(0, 0.04, 0.88), (0, -0.06, 1.24), (0, -0.22, 1.56)], 4)
    add_tube(bm_z, tpts, [0.22, 0.20, 0.21, 0.23, 0.24, 0.23, 0.22, 0.19, 0.15], segs=12, noise_amp=0.15)
    add_tube(bm_z, [(-0.30, -0.20, 1.50), (0.0, -0.22, 1.54), (0.30, -0.20, 1.50)], [0.12, 0.15, 0.12], segs=10)
    # 歪垂长臂 + 爪指
    for sgn in (-1, 1):
        ap = catmull([(sgn*0.28, -0.20, 1.50), (sgn*0.36, -0.40, 1.18), (sgn*0.26, -0.68, 0.92)], 4)
        add_tube(bm_z, ap, [0.09, 0.08, 0.072, 0.068, 0.064, 0.06, 0.056, 0.052, 0.048], segs=8, noise_amp=0.14)
    # 歪斜恐怖头颅
    bmesh.ops.create_uvsphere(bm_z, u_segments=16, v_segments=12, radius=0.15,
                              matrix=Matrix.Translation(Vector((0.0, -0.32, 1.74))) @ Matrix.Diagonal((0.92, 1.08, 1.22, 1.0)))
    sculpt_mesh_remesh(name + "_BodySculpt", bm_z, M['zombie_skin'], col, parent=z_root, voxel_size=0.032, displace_str=0.015)

    # 晶化冰蓝/猩红骨刺集群 + 发光复眼（精致比例，不过曝！）
    bm_sp = bmesh.new()
    for si in range(9):
        ang = -0.7 + si * 0.22
        is_back = si >= 6
        p0 = Vector((-0.24 if not is_back else 0.0, -0.20 + (0.14 if is_back else 0.0), 1.34 + (si % 3) * 0.09))
        p1 = p0 + Vector((-0.24 if not is_back else (si-7)*0.07, -0.06 + math.sin(ang)*0.15, 0.22 + math.cos(ang)*0.14))
        add_tube(bm_sp, [p0, p1], [0.042, 0.008], segs=5)
    finish_bmesh(name + "_Spikes", bm_sp, M['zombie_crystal'] if stage >= 3 else M['monster_vein'], col, parent=z_root)

    bm_e = bmesh.new()
    for sx in (-0.046, 0.046):
        bmesh.ops.create_icosphere(bm_e, subdivisions=2, radius=0.020, matrix=Matrix.Translation(Vector((sx, -0.455, 1.76))))
    finish_bmesh(name + "_Eyes", bm_e, M['zombie_eye'], col, parent=z_root)

    for f, dz, dyaw in [(1, 0.0, 0.0), (40, 0.14, 0.16), (80, -0.10, -0.14), (120, 0.0, 0.0)]:
        z_root.location = Vector(loc) + Vector((dz, 0.0, 0.0))
        z_root.rotation_euler = Euler((0.0, 0.0, rot_z + dyaw), 'XYZ')
        z_root.keyframe_insert("location", frame=f)
        z_root.keyframe_insert("rotation_euler", frame=f)
    return z_root


def build_slum_cinema(M, col):
    root = make_empty("Slum_Zone_Root", loc=(0, 0, 0), col=col)

    # 1. 潮湿暴雨积水镜面沥青地面（Poly Haven asphalt_04 + 真实积水洼反射！）
    bm_g = bmesh.new()
    add_box(bm_g, (8.0, -4.0, -0.35), (68.0, 48.0, 0.70))
    finish_bmesh("Slum_Ground_WetAsphalt", bm_g, M['asphalt_wet'], col, parent=root, smooth=False)

    # 2. 断裂混凝土高架桥（清出 9m 宽主街通道，真实倒角+双护栏+30根钢筋+燃烧裂口！）
    bm_ov = bmesh.new()
    bm_rb = bmesh.new()
    bm_sc = bmesh.new()

    # 左段倾斜坍塌断桥（带倒角护栏与腹板梁）
    add_box(bm_ov, (3.2, -4.6, 4.20), (8.8, 3.6, 0.65), rot_euler=(0.06, 0.18, -0.24))
    add_box(bm_ov, (3.2, -3.0, 4.78), (8.8, 0.28, 0.56), rot_euler=(0.06, 0.18, -0.24))
    add_box(bm_ov, (3.2, -6.2, 4.78), (8.8, 0.28, 0.56), rot_euler=(0.06, 0.18, -0.24))
    add_box(bm_ov, (0.4, -3.9, 2.0),  (1.2, 1.6, 4.2))
    add_box(bm_ov, (6.1, -5.2, 1.85), (1.1, 1.5, 3.7), rot_euler=(0.06, 0.12, -0.24))

    # 右段断裂高架桥（外移避让 S2A 招牌视角，露出完整韩文霓虹灯箱与中间大豁口）
    add_box(bm_ov, (21.6, -7.8, 4.70), (10.6, 3.4, 0.65), rot_euler=(-0.03, -0.07, -0.24))
    add_box(bm_ov, (21.6, -6.2, 5.25), (10.6, 0.28, 0.56), rot_euler=(-0.03, -0.07, -0.24))
    add_box(bm_ov, (21.6, -9.4, 5.25), (10.6, 0.28, 0.56), rot_euler=(-0.03, -0.07, -0.24))
    add_box(bm_ov, (18.8, -7.0, 2.3),  (1.2, 1.6, 4.6))
    add_box(bm_ov, (24.8, -8.8, 2.3),  (1.2, 1.6, 4.6))

    # 22 根写实纤细弯曲生锈钢筋 + 满地碎裂混凝土残块
    for ri in range(22):
        rx = 6.2 + (ri % 6) * 0.36
        ry = -4.6 - (ri % 4) * 0.42
        rz = 3.2 + (ri % 3) * 0.38
        p0 = Vector((rx, ry, rz))
        p1 = p0 + Vector((0.65 + (ri % 3)*0.25, -0.25 + (ri%2)*0.15, -0.45 - (ri%4)*0.22))
        add_tube(bm_rb, [p0, p1], [0.022, 0.015], segs=6)
    for ci in range(26):
        ang = ci * 0.72
        cx = 6.8 + math.cos(ang) * (1.0 + (ci % 5) * 0.58)
        cy = -5.6 + math.sin(ang) * (0.8 + (ci % 4) * 0.55)
        cs = 0.28 + (ci % 4) * 0.20
        add_box(bm_ov, (cx, cy, cs * 0.38), (cs * 1.45, cs, cs * 0.68), rot_euler=(ci*0.4, ci*0.7, ci))

    # 炽红撕裂爪痕 + 飞溅燃烧火星块（配合关键帧在巨兽劈砸第 50 帧爆发喷射！）
    for gi in range(3):
        add_box(bm_sc, (6.8 + gi*0.52, -5.3 - gi*0.24, 3.65 - gi*0.14), (2.5, 0.16, 0.18), rot_euler=(0.12, 0.15, -0.45))

    finish_bmesh("Slum_Overpass_Broken", bm_ov, M['concrete_dark'], col, parent=root, smooth=False, bevel=0.04)
    finish_bmesh("Slum_Overpass_Rebar",  bm_rb, M['rust_metal'],    col, parent=root, smooth=True)
    finish_bmesh("Slum_TearSite_Scars",  bm_sc, M['claw_scar'],     col, parent=root, smooth=False)

    # 动态飞溅细碎火星与碎石群（48 颗细腻电影级飞溅火星，告别白方砖块！）
    bm_fire_chunks = bmesh.new()
    for fi in range(48):
        ang = fi * 2.39996
        r = 0.4 + (fi % 7) * 0.42
        sz = 0.045 + (fi % 4) * 0.018
        bmesh.ops.create_icosphere(bm_fire_chunks, subdivisions=1, radius=sz,
                                   matrix=Matrix.Translation(Vector((math.cos(ang)*r, math.sin(ang)*r, 0.1 + (fi%6)*0.36))))
    burst_obj = finish_bmesh("Slum_TearBurst_Embers", bm_fire_chunks, M['fire_ember'], col, loc=(6.8, -5.4, 3.6), parent=root, smooth=True)
    for f, sc, dz in [(1, 0.35, 0.0), (46, 0.45, 0.0), (54, 1.75, 1.3), (82, 2.2, -1.8), (120, 0.35, 0.0)]:
        burst_obj.scale = (sc, sc, sc)
        burst_obj.location = Vector((6.8, -5.4, 3.6 + dz))
        burst_obj.keyframe_insert("scale", frame=f)
        burst_obj.keyframe_insert("location", frame=f)

    # 3. 写实首尔老居民楼（真 Bevel 建筑轮廓 + 窗台遮雨沿 + 玻璃反光 + 外挂空调机与排水管）
    bm_apt = bmesh.new()
    bm_metal = bmesh.new()
    bm_cyan = bmesh.new()
    bm_warm = bmesh.new()
    bm_glass = bmesh.new()
    bm_roofs = bmesh.new()

    ax, ay = 3.2, 4.2
    add_box(bm_apt, (ax, ay, 4.4), (5.4, 5.0, 8.8))
    add_box(bm_roofs, (ax, ay, 8.92), (5.1, 4.7, 0.24))
    # 女儿墙边沿与屋顶水箱
    for dx in (-2.6, 2.6):
        add_box(bm_apt, (ax + dx, ay, 9.2), (0.22, 5.0, 0.60))
    add_box(bm_metal, (ax - 1.4, ay + 1.0, 9.75), (1.1, 1.1, 1.2))
    # 入口门廊与台阶
    add_box(bm_apt, (ax + 0.4, ay - 2.95, 2.70), (2.6, 1.1, 0.22))
    add_box(bm_apt, (ax + 0.4, ay - 3.05, 0.20), (2.6, 1.2, 0.40))
    add_box(bm_metal, (ax + 0.4, ay - 2.62, 1.42), (1.9, 0.14, 2.15))

    for fl in range(4):
        zf = 1.6 + fl * 2.25
        for col_i in (-1.6, 0.2, 1.8):
            if fl == 0 and abs(col_i - 0.2) < 0.5:
                continue
            # 窗框外挑混凝土窗台（大幅增强建筑立体阴影层次！）
            add_box(bm_apt, (ax + col_i, ay - 2.66, zf - 0.58), (1.30, 0.26, 0.10))
            add_box(bm_metal, (ax + col_i, ay - 2.60, zf), (1.22, 0.14, 1.10))
            if fl == 1 and abs(col_i - 0.2) < 0.5:
                add_box(bm_cyan, (ax + col_i, ay - 2.63, zf), (1.06, 0.08, 0.94))
            elif (fl + int(col_i + 2)) % 3 == 0:
                add_box(bm_warm, (ax + col_i, ay - 2.63, zf), (1.06, 0.08, 0.94))
            else:
                add_box(bm_glass, (ax + col_i, ay - 2.63, zf), (1.06, 0.08, 0.94))
        add_box(bm_metal, (ax + 2.92, ay - 1.2 + fl*0.45, zf - 0.25), (0.46, 0.72, 0.52))
    # 垂直外墙排水管
    add_tube(bm_metal, [(ax + 2.65, ay - 2.66, 0.0), (ax + 2.65, ay - 2.66, 9.8)], [0.065, 0.065], segs=8)

    finish_bmesh("Slum_Apt_Bai",         bm_apt,   M['concrete_dark'],  col, parent=root, smooth=False, bevel=0.03)
    finish_bmesh("Slum_Apt_MetalAC",     bm_metal, M['rust_metal'],     col, parent=root, smooth=False, bevel=0.015)
    finish_bmesh("Slum_Apt_BaiWindow",   bm_cyan,  M['win_cyan'],       col, parent=root, smooth=False)
    finish_bmesh("Slum_Apt_WarmWindows", bm_warm,  M['win_amber_dim'],  col, parent=root, smooth=False)
    finish_bmesh("Slum_Apt_DarkGlass",   bm_glass, M['win_dark_glass'], col, parent=root, smooth=False)

    # 4. S2A 써유 편의점 24H 写实便利店（清晰 2K 韩文霓虹灯箱 + 真物理透明玻璃橱窗 + 立体货架 + 锈蚀铁卷帘！）
    bm_st = bmesh.new()
    bm_st_in = bmesh.new()
    bm_st_sh = bmesh.new()
    bm_st_gl = bmesh.new()

    sx, sy = 15.6, -2.4
    add_box(bm_st, (sx, sy + 1.8, 3.3), (6.6, 2.6, 6.6))
    add_box(bm_st, (sx - 3.0, sy - 0.5, 3.3), (0.58, 4.0, 6.6))
    add_box(bm_st, (sx + 3.0, sy - 0.5, 3.3), (0.58, 4.0, 6.6))
    add_box(bm_st, (sx, sy - 0.5, 5.05), (6.6, 4.0, 3.1))
    add_box(bm_st, (sx, sy - 2.75, 0.16), (6.4, 1.3, 0.32))
    add_box(bm_roofs, (sx, sy, 6.72), (6.3, 4.2, 0.22))
    # 室内柔和发光冷柜 + 多排暗色货架层板与收银台（呈现真实韩国深夜便利店层次！）
    add_box(bm_st_in, (sx, sy + 0.42, 1.55), (4.8, 0.16, 2.25))
    add_box(bm_st_in, (sx - 1.25, sy - 0.9, 2.92), (0.20, 2.2, 0.08))
    add_box(bm_st_in, (sx + 1.25, sy - 0.9, 2.92), (0.20, 2.2, 0.08))
    for sh_x in (-1.7, 0.0, 1.7):
        add_box(bm_st, (sx + sh_x, sy - 0.85, 0.95), (0.52, 1.85, 1.55))
    for shelf_z in (0.55, 1.05, 1.55, 2.05):
        add_box(bm_st, (sx, sy + 0.30, shelf_z), (4.8, 0.24, 0.06))
    add_box(bm_st_gl, (sx, sy - 2.38, 1.50), (5.4, 0.04, 2.65))
    for rib in range(7):
        tilt = 0.04 if rib > 3 else 0.0
        add_box(bm_st_sh, (sx, sy - 2.50, 2.94 - rib * 0.13), (5.4, 0.08, 0.10), rot_euler=(0, tilt, 0))

    finish_bmesh("Slum_Store_S2A_Shell",    bm_st,    M['concrete_dark'], col, parent=root, smooth=False, bevel=0.03)
    finish_bmesh("Slum_Store_S2A_Interior", bm_st_in, M['store_inside'],  col, parent=root, smooth=False)
    finish_bmesh("Slum_Store_S2A_Shutter",  bm_st_sh, M['shutter_steel'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Store_S2A_Glass",    bm_st_gl, M['glass_clear'],   col, parent=root, smooth=False)

    # 独立带精确 [0,1] UV 的 S2A 超清韩文霓虹灯箱面板（直接用 Plane 保证文字 100% 锐利无变形！）
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(sx, sy - 2.74, 3.48), rotation=(math.pi * 0.5, 0.0, 0.0))
    sign_obj = bpy.context.active_object
    sign_obj.name = "Slum_Store_S2A_NeonFace"
    sign_obj.scale = (6.2, 0.92, 1.0)
    sign_obj.data.materials.append(M['store_sign'])
    link_obj(sign_obj, col)
    sign_obj.parent = root

    # 5. 周边潮湿红砖棚户区 + 韩国街头电线杆与杂乱架空电线 + 燃烧废墟火堆
    bm_br = bmesh.new()
    bm_rw = bmesh.new()
    bm_fi = bmesh.new()
    bm_pl = bmesh.new()
    shacks = [
        ( 1.0, -10.5, 4.2, 3.6, 3.1,  0.12, True,  True),
        ( 4.6, -11.6, 3.5, 3.0, 2.3, -0.14, False, True),
        (19.8, -11.6, 4.8, 3.8, 3.8,  0.08, True,  True),
        (22.4,  -5.5, 5.4, 4.4, 5.4, -0.10, True,  False),
        (23.2,   2.2, 5.8, 4.6, 6.4,  0.05, True,  True),
        (19.8,   8.2, 5.4, 4.6, 5.0, -0.15, True,  False),
        (11.6,   7.8, 5.0, 4.4, 5.8,  0.06, True,  True),
        ( 3.2,   8.5, 4.6, 4.0, 5.2, -0.08, True,  True),
        (-6.2,   6.5, 5.2, 4.4, 5.4,  0.14, True,  False),
        (-9.5,  -7.5, 4.4, 3.8, 3.8, -0.12, False, True),
        (20.6, -16.4, 4.6, 3.6, 2.8,  0.20, False, True),
        (26.5, -10.5, 5.2, 4.4, 4.6, -0.06, True,  False),
    ]
    for idx, (bx, by, bw, bd, bh, rz, groof, fon) in enumerate(shacks):
        add_box(bm_br, (bx, by, bh * 0.5), (bw, bd, bh), rot_euler=(0, 0, rz))
        if groof:
            add_box(bm_roofs, (bx, by, bh + 0.11), (bw * 0.94, bd * 0.94, 0.20), rot_euler=(0, 0, rz))
        if idx % 2 == 0:
            add_box(bm_rw, (bx, by - bd * 0.51, bh * 0.56), (bw * 0.22, 0.10, 0.62), rot_euler=(0, 0, rz))
        if fon:
            fx = bx + (0.6 if idx % 2 == 0 else -0.7)
            fy = by - bd * 0.42
            add_box(bm_fi, (fx, fy, 0.40), (0.85, 0.85, 0.65), rot_euler=(0.3, 0.4, idx))

    poles = [(7.5, -9.2), (17.4, -9.6), (7.8, 3.2), (18.8, -3.5)]
    for px, py in poles:
        add_tube(bm_pl, [(px, py, 0.0), (px + 0.10, py, 7.6)], [0.13, 0.095], segs=8)
        add_box(bm_pl, (px + 0.10, py, 7.1), (1.7, 0.11, 0.11))
    for i in range(len(poles) - 1):
        p0 = Vector((poles[i][0], poles[i][1], 7.0))
        p1 = Vector((poles[i+1][0], poles[i+1][1], 7.0))
        mid = p0.lerp(p1, 0.5) - Vector((0, 0, 1.05))
        add_tube(bm_pl, catmull([p0, mid, p1], 5), [0.022] * 11, segs=5)

    finish_bmesh("Slum_Brick_Shacks",  bm_br,    M['brick_slum'],    col, parent=root, smooth=False, bevel=0.03)
    finish_bmesh("Slum_Green_Roofs",   bm_roofs, M['roof_green'],    col, parent=root, smooth=False)
    finish_bmesh("Slum_Ruin_Windows",  bm_rw,    M['win_amber_dim'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Fire_Cores",    bm_fi,    M['fire_ember'],    col, parent=root, smooth=False)
    finish_bmesh("Slum_Utility_Poles", bm_pl,    M['rust_metal'],    col, parent=root, smooth=True)

    # 6. 导入真实 Poly Haven 写实高精 3D 街头道具（一秒注入好莱坞写实质感！）
    p_lamp    = os.path.join(PH_DIR, "models", "street_lamp_01", "street_lamp_01_2k.gltf")
    p_barrier = os.path.join(PH_DIR, "models", "concrete_road_barrier", "concrete_road_barrier_2k.gltf")
    p_barrel  = os.path.join(PH_DIR, "models", "barrel_stove", "barrel_stove_2k.gltf")
    p_trash   = os.path.join(PH_DIR, "models", "metal_trash_can", "metal_trash_can_2k.gltf")

    for i, (lx, ly, rz) in enumerate([(8.0, -10.8, 0.1), (16.6, -8.2, -3.0), (8.2, -2.6, 0.2)]):
        import_gltf_asset(p_lamp, f"PH_StreetLamp_{i+1}", col, loc=(lx, ly, 0.0), rot=(0, 0, rz), scale=1.15, parent=root)
        # 在每盏写实路灯灯头挂一盏真实物理聚光灯穿过雨雾形成丁达尔光锥！
        ld = bpy.data.lights.new(f"StreetLamp_Spot_{i+1}", type='SPOT')
        ld.color = (1.0, 0.72, 0.36) if i != 1 else (0.55, 0.85, 1.0)
        ld.energy = 1400.0
        ld.spot_size = math.radians(78)
        ld.spot_blend = 0.65
        ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(f"StreetLamp_Spot_{i+1}", ld)
        lo.location = Vector((lx + (0.6 if rz > -1 else -0.6), ly, 4.6))
        lo.rotation_euler = Euler((0.08, 0.0, 0.0), 'XYZ')
        col.objects.link(lo)
        lo.parent = root

    for i, (bx, by, rz) in enumerate([(8.8, -8.4, 0.45), (15.0, -9.8, -0.35), (7.4, -5.8, 1.1), (13.6, -11.4, 0.15)]):
        import_gltf_asset(p_barrier, f"PH_Barrier_{i+1}", col, loc=(bx, by, 0.0), rot=(0, 0, rz), scale=1.05, parent=root)

    for i, (bx, by) in enumerate([(8.5, -7.2), (16.4, -10.2)]):
        import_gltf_asset(p_barrel, f"PH_FireBarrel_{i+1}", col, loc=(bx, by, 0.0), rot=(0, 0, i*0.8), scale=1.25, parent=root)
        # 铁桶内橙红真实火光点光源
        fd = bpy.data.lights.new(f"FireBarrel_Pt_{i+1}", type='POINT')
        fd.color = (1.0, 0.32, 0.05)
        fd.energy = 750.0
        fd.shadow_soft_size = 0.22
        fo = bpy.data.objects.new(f"FireBarrel_Pt_{i+1}", fd)
        fo.location = Vector((bx, by, 1.15))
        col.objects.link(fo)
        fo.parent = root

    for i, (tx, ty) in enumerate([(12.6, -4.6), (17.2, -5.8)]):
        import_gltf_asset(p_trash, f"PH_TrashCan_{i+1}", col, loc=(tx, ty, 0.0), rot=(0, 0, i*1.1), scale=1.1, parent=root)

    # 7. 3 只体素雕刻高精 3D 游荡尸（全部站立于湿滑积水主街道，不再踩上便利店台阶！）
    build_zombie_cinema("Slum_Zombie_01", (11.8, -6.4, 0.0),  0.32, stage=3, M=M, col=col, parent=root)
    build_zombie_cinema("Slum_Zombie_02", ( 9.6, -3.8, 0.0), -0.58, stage=2, M=M, col=col, parent=root)
    build_zombie_cinema("Slum_Zombie_03", (14.4, -7.2, 0.0),  0.88, stage=1, M=M, col=col, parent=root)

    return root


# =============================================================================
# 7. 模块 D：右上方大后方 · 物理镜面汉江 + 32 栋写实江南摩天楼 + 载歌载舞黑金庄园
# =============================================================================
def build_mensheng_emblem_cinema(name, scale, loc, rot, mat, col, parent):
    bm = bmesh.new()
    for sgn in (-1, 1):
        arc_pts = catmull([
            (sgn*0.24*scale, 0,  0.95*scale), (sgn*0.78*scale, 0,  0.58*scale),
            (sgn*0.92*scale, 0, -0.08*scale), (sgn*0.56*scale, 0, -0.68*scale),
            (sgn*0.98*scale, 0, -0.92*scale),
        ], 5)
        add_tube(bm, arc_pts, [0.095*scale*(0.65 + 0.45*math.sin(math.pi*k/len(arc_pts))) for k in range(len(arc_pts))], segs=10)
        spear_pts = catmull([
            (sgn*0.16*scale, 0, 1.05*scale), (sgn*0.18*scale, 0, 0.30*scale),
            (sgn*0.52*scale, 0, -0.25*scale), (0.0, 0, -0.98*scale),
        ], 4)
        add_tube(bm, spear_pts, [0.085*scale]*len(spear_pts), segs=9)
        inner_pts = catmull([
            (sgn*0.15*scale, 0, 0.15*scale), (sgn*0.48*scale, 0, -0.35*scale), (-sgn*0.58*scale, 0, -0.72*scale),
        ], 4)
        add_tube(bm, inner_pts, [0.065*scale]*len(inner_pts), segs=8)
    return finish_bmesh(name, bm, mat, col, loc=loc, rot=rot, parent=parent, smooth=True)


def build_dancing_couple_cinema(name, loc, yaw, gown_mat, M, col, parent, idx=0):
    piv = make_empty(name, loc=loc, rot=(0.0, 0.0, yaw), col=col, parent=parent)

    # 男士（修长燕尾服）
    bm_m = bmesh.new()
    for sx in (-0.42, -0.24):
        add_tube(bm_m, [(sx, 0, 0.0), (sx, 0, 0.94)], [0.075, 0.098], segs=10)
    add_tube(bm_m, [(-0.33, 0, 0.90), (-0.33, 0, 1.24), (-0.33, 0, 1.52)], [0.16, 0.21, 0.24], segs=12)
    add_tube(bm_m, [(-0.14, 0.08, 1.42), (0.08, 0.16, 1.26), (0.28, 0.06, 1.14)], [0.056, 0.050, 0.042], segs=8)
    add_tube(bm_m, [(-0.52, -0.05, 1.42), (-0.32, -0.36, 1.40), (0.04, -0.38, 1.48)], [0.056, 0.050, 0.042], segs=8)
    finish_bmesh(f"{name}_ManSuit", bm_m, M['suit_velvet'], col, parent=piv)

    # 女士（高细分褶皱鱼尾晚礼服 + 优雅舞姿）
    bm_w = bmesh.new()
    skirt_pts = [(0.34, 0, 0.02), (0.34, 0, 0.36), (0.34, 0, 0.76), (0.34, 0, 1.06), (0.34, 0, 1.40)]
    add_tube(bm_w, skirt_pts, [0.50, 0.36, 0.22, 0.135, 0.175], segs=18, noise_amp=0.07)
    add_tube(bm_w, [(0.18, -0.06, 1.36), (-0.02, -0.14, 1.40), (-0.20, -0.04, 1.46)], [0.045, 0.042, 0.036], segs=8)
    add_tube(bm_w, [(0.50, -0.06, 1.36), (0.30, -0.32, 1.42), (0.06, -0.38, 1.48)], [0.045, 0.042, 0.036], segs=8)
    wobj = finish_bmesh(f"{name}_WomanGown", bm_w, gown_mat, col, parent=piv)
    sub = wobj.modifiers.new("Subsurf", 'SUBSURF'); sub.levels = 1; sub.render_levels = 1

    # 头部（深色盘发/短发包裹 + 哑金假面，彻底告别白灯泡头！）
    bm_hd = bmesh.new(); bm_hr = bmesh.new(); bm_mk = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hd, u_segments=14, v_segments=10, radius=0.105, matrix=Matrix.Translation(Vector((-0.33, 0, 1.67))))
    bmesh.ops.create_uvsphere(bm_hd, u_segments=14, v_segments=10, radius=0.098, matrix=Matrix.Translation(Vector(( 0.34, 0, 1.57))))
    # 深黑优雅发型与晚宴盘发
    bmesh.ops.create_uvsphere(bm_hr, u_segments=12, v_segments=10, radius=0.112, matrix=Matrix.Translation(Vector((-0.34, 0.02, 1.71))))
    bmesh.ops.create_uvsphere(bm_hr, u_segments=12, v_segments=10, radius=0.106, matrix=Matrix.Translation(Vector(( 0.36, 0.02, 1.61))))
    bmesh.ops.create_uvsphere(bm_hr, u_segments=10, v_segments=8,  radius=0.055, matrix=Matrix.Translation(Vector(( 0.44, 0.05, 1.64)))) # 女士优雅发髻
    add_box(bm_mk, (-0.23, 0, 1.67), (0.03, 0.14, 0.085))
    add_box(bm_mk, ( 0.24, 0, 1.57), (0.03, 0.13, 0.080))
    finish_bmesh(f"{name}_Heads", bm_hd, M['skin_pale'], col, parent=piv)
    finish_bmesh(f"{name}_Hair",  bm_hr, M['hair_dark'], col, parent=piv)
    finish_bmesh(f"{name}_GoldMasks", bm_mk, M['mask_gold'], col, parent=piv)

    # 华尔兹 120 帧优美旋转起舞关键帧（完整 360° 旋转 + 轻盈起伏！）
    sgn = 1.0 if idx % 2 == 0 else -1.0
    rad = 0.55 + (idx % 3) * 0.22
    for f in (1, 31, 61, 91, 120):
        t = (f - 1) / 119.0
        ang = t * math.pi * 2.0 * sgn
        piv.location = Vector(loc) + Vector((math.cos(ang)*rad - rad, math.sin(ang)*rad, abs(math.sin(t*math.pi*6))*0.06))
        piv.rotation_euler = Euler((0.0, 0.0, yaw + ang), 'XYZ')
        piv.keyframe_insert("location", frame=f)
        piv.keyframe_insert("rotation_euler", frame=f)
    return piv


def build_rich_cinema(M, col):
    root = make_empty("Rich_Zone_Root", loc=(0, 0, 0), col=col)

    # 1. 物理镜面汉江水面（完整倒映对岸摩天楼灯火、高空礼花与巨兽红光！）
    bm_w = bmesh.new()
    add_box(bm_w, (16.0, 20.0, -0.25), (110.0, 18.0, 0.50))
    finish_bmesh("Han_River_Water", bm_w, M['han_water'], col, parent=root, smooth=True)

    # 2. 对岸山丘
    bm_hill = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hill, u_segments=32, v_segments=16, radius=1.0)
    for v in bm_hill.verts:
        v.co.x = v.co.x * 44.0 + 22.0
        v.co.y = v.co.y * 24.0 + 47.0
        v.co.z = max(-0.5, v.co.z * 12.2)
    finish_bmesh("Rich_Hilltop_Terrain", bm_hill, M['hill_dark'], col, parent=root, smooth=True)

    # 3. 20 栋高精收分江南摩天大楼群（严格环绕山顶庄园后方与两侧远景，绝不穿进大厅落地窗！）
    bm_tg = bmesh.new()
    bm_gd = bmesh.new()
    bm_cl = bmesh.new()
    bm_rd = bmesh.new()
    towers = [
        ( 0.5, 45.0, 4.4, 4.2, 23.0, 'cool'), ( 5.5, 52.0, 5.4, 4.8, 30.0, 'gold'),
        (-4.5, 49.0, 4.2, 4.0, 19.5, 'cool'), (12.5, 58.0, 5.8, 5.4, 36.0, 'gold'),
        (21.5, 60.0, 6.4, 5.6, 41.0, 'gold'), (31.5, 56.0, 5.6, 5.0, 34.0, 'cool'),
        (37.5, 49.0, 6.0, 4.8, 31.0, 'gold'), (36.5, 40.0, 4.8, 4.6, 25.0, 'gold'),
        (42.5, 38.0, 5.0, 4.4, 22.5, 'cool'), (46.0, 46.0, 5.6, 5.2, 29.0, 'gold'),
        (35.0, 52.0, 4.6, 4.2, 26.0, 'cool'), ( 2.5, 38.0, 4.0, 3.8, 19.0, 'cool'),
        (-1.5, 36.0, 3.8, 3.6, 16.5, 'gold'), (38.0, 61.0, 6.2, 5.8, 37.0, 'gold'),
        (17.5, 66.0, 6.8, 6.0, 45.0, 'gold'), (27.5, 68.0, 6.0, 5.6, 39.0, 'cool'),
        (-9.5, 52.0, 4.8, 4.6, 22.0, 'cool'), (49.0, 54.0, 5.8, 5.2, 32.0, 'gold'),
        ( 4.0, 62.0, 5.4, 5.0, 33.0, 'cool'), (42.0, 64.0, 6.4, 5.6, 38.0, 'gold'),
    ]
    for tid, (tx, ty, tw, td, th, sty) in enumerate(towers):
        z0 = 5.0
        # 阶梯收分塔身（比直筒盒子更有真实超高层地标感！）
        add_box(bm_tg, (tx, ty, z0 + th * 0.42), (tw, td, th * 0.84))
        add_box(bm_tg, (tx, ty, z0 + th * 0.92), (tw * 0.78, td * 0.78, th * 0.16))
        t_bm = bm_gd if sty == 'gold' else bm_cl
        add_box(t_bm, (tx, ty, z0 + th + 0.12), (tw * 0.76, td * 0.76, 0.22))
        add_box(t_bm, (tx, ty, z0 + th * 0.84), (tw * 0.98, td * 0.98, 0.18))
        # 屋顶避雷天线与红色航空障碍警示灯
        if tid % 2 == 0:
            add_tube(bm_tg, [(tx, ty, z0 + th), (tx, ty, z0 + th + 4.5)], [0.10, 0.03], segs=6)
            bmesh.ops.create_icosphere(bm_rd, subdivisions=1, radius=0.22, matrix=Matrix.Translation(Vector((tx, ty, z0 + th + 4.6))))

    # 南山首尔塔
    ntx, nty, ntz = 39.5, 61.0, 12.0
    add_tube(bm_tg, [(ntx, nty, ntz), (ntx, nty, ntz + 25.0)], [0.9, 0.55], segs=12)
    add_tube(bm_tg, [(ntx, nty, ntz + 28.5), (ntx, nty, ntz + 38.0)], [0.35, 0.08], segs=8)
    add_tube(bm_cl, [(ntx, nty, ntz + 24.8), (ntx, nty, ntz + 28.5)], [2.4, 2.1], segs=16)
    add_tube(bm_gd, [(ntx, nty, ntz + 26.0), (ntx, nty, ntz + 27.2)], [2.5, 2.5], segs=16)

    finish_bmesh("Rich_Skyline_Towers",     bm_tg, M['tower_glass'],    col, parent=root, smooth=False, bevel=0.04)
    finish_bmesh("Rich_Skyline_LightsGold", bm_gd, M['tower_lit_gold'], col, parent=root, smooth=False)
    finish_bmesh("Rich_Skyline_LightsCool", bm_cl, M['tower_lit_cool'], col, parent=root, smooth=False)
    finish_bmesh("Rich_Skyline_RedBeacons", bm_rd, M['beacon_red'],     col, parent=root, smooth=True)

    # 4. 山顶核心：门生黑金大理石双旋楼梯宴会大厅（载歌载舞！）
    manor = make_empty("Rich_Manor_Root", loc=(18.5, 36.5, 11.4), col=col, parent=root)
    bm_mf = bmesh.new(); bm_mw = bmesh.new(); bm_mg = bmesh.new(); bm_ml = bmesh.new(); bm_mgl = bmesh.new()

    # 镜面黑金大理石地面（前庭 + 大厅）
    add_box(bm_mf, (0.0, -4.5, -0.35), (27.0, 27.0, 0.70))
    # 敞开的黑金大理石大门柱（宽距 ±9.8m 矮柱 3.0m，绝不入二层落地窗俯瞰镜头！）
    for sgn in (-1, 1):
        add_box(bm_mw, (sgn * 9.8, -14.0, 1.5), (1.5, 1.5, 3.0))
        add_box(bm_ml, (sgn * 9.8, -14.78, 2.4), (0.60, 0.12, 0.22))
        gx, gy = sgn * 8.4, -12.6
        add_box(bm_mg, (gx, gy, 1.45), (0.14, 2.8, 2.8), rot_euler=(0, 0, sgn * 0.35))
        for bi in range(4):
            add_box(bm_ml, (sgn * 5.2, -13.2 + bi * 2.4, 0.38), (0.18, 0.18, 0.68))
    build_mensheng_emblem_cinema("Rich_Gate_Emblem_R", 0.55, ( 9.8, -14.85, 1.65), (0, 0, 0), M['gold_brushed'], col, manor)
    build_mensheng_emblem_cinema("Rich_Gate_Emblem_L", 0.55, (-9.8, -14.85, 1.65), (0, 0, 0), M['gold_brushed'], col, manor)

    # 竖向护墙凹槽后墙 + 无柱挑高两侧结构 + 二层挑空全景落地观景露台
    add_box(bm_mw, (0.0, 10.2, 6.2), (22.8, 0.8, 12.4))
    for fl in range(-18, 19):
        add_box(bm_mw, (fl * 0.58, 9.72, 6.2), (0.26, 0.24, 12.0))
    for sgn in (-1, 1):
        for py in (-5.2, -1.2, 2.8, 6.8, 10.0):
            add_box(bm_mw, (sgn * 11.2, py, 6.2), (0.68, 0.68, 12.4))
            add_box(bm_ml, (sgn * 10.76, py, 3.6), (0.12, 0.12, 1.65))
        add_box(bm_mgl, (sgn * 11.2, 2.4, 6.2), (0.08, 15.2, 12.0))

    # 二层临江悬挑全景露台（供「落地窗回望下城」机位！无任何遮挡！）
    add_box(bm_mw,  (0.0, -6.3, 5.25), (14.6, 2.6, 0.34))
    add_box(bm_mg,  (0.0, -7.52, 6.22), (14.6, 0.08, 0.08))
    for rx in (-6.8, -3.4, 0.0, 3.4, 6.8):
        add_box(bm_mg, (rx, -7.52, 5.75), (0.05, 0.05, 0.90))
    add_box(bm_mgl, (0.0, -7.52, 5.75), (14.4, 0.04, 0.88))

    # 叠级挑高金框吊顶
    add_box(bm_mw, (0.0, 2.5, 12.6), (24.0, 17.0, 0.8))
    add_box(bm_ml, (0.0, -5.4, 12.25), (22.8, 0.24, 0.20))
    add_box(bm_mg, (0.0,  2.5, 12.12), (16.4, 10.4, 0.14))

    # 舞池地面黑金几何拉丝圆环
    for seg in range(36):
        a = seg * math.pi * 2 / 36
        add_box(bm_mg, (math.cos(a)*4.6, 0.8 + math.sin(a)*3.8, 0.015), (0.82, 0.07, 0.02), rot_euler=(0, 0, a + math.pi/2))

    # 二层弧形露台与左右对称双旋转发光大理石楼梯
    for seg in range(18):
        ang = -math.pi * 0.42 + (math.pi * 0.84) * (seg / 17.0)
        bx, by = math.sin(ang) * 5.8, 9.4 - math.cos(ang) * 4.4
        add_box(bm_mw, (bx, by, 4.45), (1.35, 1.85, 0.55), rot_euler=(0, 0, -ang))
        add_box(bm_mg, (bx, by - 0.85, 5.42), (1.28, 0.09, 0.09), rot_euler=(0, 0, -ang))
        add_box(bm_mg, (bx, by - 0.85, 4.95), (0.055, 0.055, 0.95))
    add_box(bm_mw, (0.0, 7.6, 4.45), (10.6, 4.6, 0.55))

    for sgn in (-1, 1):
        rail_pts = []
        for step in range(20):
            t = step / 19.0
            ang = t * math.pi * 0.62
            sx = sgn * (9.1 - 3.6*t - 1.1*math.sin(ang))
            sy = -0.2 + 7.2*t + 0.8*math.sin(ang)
            sz = 0.12 + 4.42*t
            yaw = sgn * (0.35 - 0.85*t)
            add_box(bm_mw, (sx, sy, sz), (2.48, 0.56, 0.22), rot_euler=(0, 0, yaw))
            add_box(bm_ml, (sx, sy - 0.27, sz + 0.04), (2.44, 0.055, 0.055), rot_euler=(0, 0, yaw))
            rx, ry = sx - sgn*1.12*math.cos(yaw), sy - sgn*1.12*math.sin(yaw)
            add_box(bm_mg, (rx, ry, sz + 0.55), (0.055, 0.055, 0.98))
            rail_pts.append(Vector((rx, ry, sz + 1.04)))
        add_tube(bm_mg, rail_pts, [0.068]*len(rail_pts), segs=10)

    finish_bmesh("Rich_Ballroom_Floor",    bm_mf,  M['marble_black'], col, parent=manor, smooth=False)
    finish_bmesh("Rich_Ballroom_Walls",    bm_mw,  M['marble_wall'],  col, parent=manor, smooth=False, bevel=0.025)
    finish_bmesh("Rich_Ballroom_GoldTrim", bm_mg,  M['gold_brushed'], col, parent=manor, smooth=True)
    finish_bmesh("Rich_Ballroom_GoldLED",  bm_ml,  M['gold_led'],     col, parent=manor, smooth=False)
    finish_bmesh("Rich_Ballroom_Glass",    bm_mgl, M['glass_clear'],  col, parent=manor, smooth=False)

    # 后墙中央巨型 3D 精雕暗金「门生」徽标
    build_mensheng_emblem_cinema("Rich_Mensheng_Emblem_Main", 2.40, (0.0, 9.36, 8.40), (0, 0, 0), M['gold_brushed'], col, manor)

    # 导入真实 Poly Haven Chandelier_01 奢华多面体水晶吊灯 × 3 + 120 根光学玻璃水晶雨帘！
    p_chand = os.path.join(PH_DIR, "models", "Chandelier_01", "Chandelier_01_2k.gltf")
    for ci, (cx, cy, sc) in enumerate([(0.0, 1.5, 2.3), (-5.8, 1.2, 1.65), (5.8, 1.2, 1.65)]):
        import_gltf_asset(p_chand, f"PH_Chandelier_{ci+1}", col, loc=(cx, cy, 11.85), scale=sc, parent=manor)

    bm_ch = bmesh.new()
    for cx_c in (-5.4, 5.4):
        for ci in range(60):
            a = ci * 2.39996
            r = 0.40 + math.sqrt(ci / 60.0) * 3.4
            lx, ly = cx_c + math.cos(a)*r, 1.5 + math.sin(a)*r*1.05
            drop = 1.4 + 2.3 * (1.0 - r/3.8) + (ci % 4)*0.22
            add_tube(bm_ch, [(lx, ly, 12.0), (lx, ly, 12.0 - drop)], [0.015, 0.026], segs=6)
    finish_bmesh("Rich_Crystal_RainDrops", bm_ch, M['crystal_drop'], col, parent=manor, smooth=True)

    # 8 组（16 位）高精旋转华尔兹面具宾客（载歌载舞！）
    couples = [
        ("Rich_Couple_01", (-2.6,  0.6, 0.0),  0.4, M['gown_crimson']),
        ("Rich_Couple_02", ( 2.5,  0.9, 0.0), -0.8, M['gown_champagne']),
        ("Rich_Couple_03", ( 0.0,  2.8, 0.0),  1.2, M['gown_navy']),
        ("Rich_Couple_04", (-4.8,  2.6, 0.0), -0.3, M['gown_champagne']),
        ("Rich_Couple_05", ( 4.7,  2.9, 0.0),  2.1, M['gown_crimson']),
        ("Rich_Couple_06", (-1.9, -2.1, 0.0),  0.9, M['gown_navy']),
        ("Rich_Couple_07", ( 2.2, -2.0, 0.0), -1.4, M['gown_crimson']),
        ("Rich_Couple_08", ( 0.1, -0.3, 0.0),  2.6, M['gown_champagne']),
    ]
    for idx, (cnm, cloc, cyaw, gmat) in enumerate(couples):
        build_dancing_couple_cinema(cnm, cloc, cyaw, gmat, M, col, manor, idx=idx)

    # 二层露台中央：黑金面具领袖与护卫
    boss = make_empty("Rich_Boss_Leader", loc=(0.0, 5.8, 4.72), col=col, parent=manor)
    bm_b = bmesh.new(); bm_bm = bmesh.new()
    add_tube(bm_b, [(0, 0, 0.06), (0, 0, 0.65), (0, 0, 1.15), (0, 0, 1.56)], [0.38, 0.27, 0.20, 0.29], segs=14)
    bmesh.ops.create_uvsphere(bm_b, u_segments=14, v_segments=10, radius=0.125, matrix=Matrix.Translation(Vector((0, 0, 1.76))))
    add_box(bm_bm, (0.0, -0.115, 1.77), (0.16, 0.04, 0.20))
    finish_bmesh("Rich_Boss_Coat", bm_b, M['suit_velvet'], col, parent=boss)
    finish_bmesh("Rich_Boss_GoldMask", bm_bm, M['mask_gold'], col, parent=boss)

    # 二层前露台精致香槟酒杯（为落地窗回望提供极电影感微虚化前景！）
    bm_cup = bmesh.new()
    add_tube(bm_cup, [(1.35, -7.25, 6.26), (1.35, -7.25, 6.38), (1.35, -7.25, 6.56)], [0.055, 0.012, 0.052], segs=12)
    finish_bmesh("Rich_Balcony_ChampagneFlute", bm_cup, M['gold_brushed'], col, parent=manor, smooth=True)

    # 5. 大后方载歌载舞的真实物理探照光柱（6 盏高能 Spot Light 穿透体积雨雾形成真实丁达尔光束！）
    sl_specs = [
        ("Rich_Spot_Sky_01", (-10.2, -4.5, 12.8), (-2.35, -0.35, 0.0), (1.0, 0.78, 0.38), 180000.0),
        ("Rich_Spot_Sky_02", ( 10.2, -4.5, 12.8), (-2.35,  0.35, 0.0), (1.0, 0.80, 0.42), 180000.0),
        ("Rich_Spot_Sky_03", ( -4.2,  8.5, 12.8), (-2.55, -0.25, 0.0), (1.0, 0.72, 0.48), 150000.0),
        ("Rich_Spot_Sky_04", (  5.8,  8.5, 12.8), (-2.55,  0.25, 0.0), (0.68, 0.88, 1.0), 140000.0),
        # 大厅内斜射舞池的 2 盏暖金舞台聚光灯
        ("Rich_Spot_Ball_01", (-5.2, 0.5, 11.4), (0.18, -0.38, 0.0), (1.0, 0.76, 0.36), 8500.0),
        ("Rich_Spot_Ball_02", ( 5.2, 0.5, 11.4), (0.18,  0.38, 0.0), (1.0, 0.76, 0.36), 8500.0),
    ]
    for si, (snm, sloc, srot, scol, seng) in enumerate(sl_specs):
        sd = bpy.data.lights.new(snm, type='SPOT')
        sd.color = scol
        sd.energy = seng
        sd.spot_size = math.radians(24 if si < 4 else 48)
        sd.spot_blend = 0.65
        sd.shadow_soft_size = 0.4
        so = bpy.data.objects.new(snm, sd)
        so.location = Vector(sloc)
        so.rotation_euler = Euler(srot, 'XYZ')
        col.objects.link(so)
        so.parent = manor
        # 动态左右交叉扫射夜空关键帧！
        for f, sw in [(1, -0.32), (60, 0.32), (120, -0.32)]:
            sgn = 1.0 if si % 2 == 0 else -1.0
            so.rotation_euler = Euler((srot[0], srot[1] + sw * sgn, srot[2]), 'XYZ')
            so.keyframe_insert("rotation_euler", frame=f)

    # 6. 大后方高空庆典多色礼花群（6 组 3D 发光礼花星团随关键帧绚丽绽放！）
    fw_centers = [
        (11.5, 48.0, 30.0, M['fw_gold']),
        (25.5, 52.0, 33.5, M['fw_rose']),
        (34.5, 46.0, 28.0, M['fw_gold']),
        (19.0, 56.0, 35.5, M['fw_ice']),
        ( 6.5, 46.0, 27.0, M['fw_rose']),
        (30.0, 54.0, 32.0, M['fw_gold']),
    ]
    for fi, (fx, fy, fz, fmat) in enumerate(fw_centers):
        bm_fw = bmesh.new()
        for pi in range(52):
            th = (pi * 2.39996)
            z_u = 1.0 - 2.0 * (pi + 0.5) / 52.0
            rr = math.sqrt(max(0.0, 1.0 - z_u * z_u))
            rad = 2.6 + (pi % 4) * 0.95
            pos = Vector((rr * math.cos(th) * rad, rr * math.sin(th) * rad, z_u * rad))
            bmesh.ops.create_icosphere(bm_fw, subdivisions=1, radius=0.14, matrix=Matrix.Translation(pos))
        fw_obj = finish_bmesh(f"Rich_Firework_{fi+1:02d}", bm_fw, fmat, col, loc=(fx, fy, fz), parent=root, smooth=True)
        for f, sc in [(1, 0.55 + (fi%3)*0.22), (45, 1.35), (85, 0.85), (120, 0.55 + (fi%3)*0.22)]:
            fw_obj.scale = (sc, sc, sc)
            fw_obj.keyframe_insert("scale", frame=f)

    return root


# =============================================================================
# 8. 全局电影布光、3D 体积雨雾盒、动态 3D 暴雨雨丝与五大电影机位摄像机
# =============================================================================
def build_cinema_atmosphere_and_lights(M, col):
    # 1. 室外专属 3D 体积雨雾盒（严格止步于 y = 26.5 门生大门之前！富人区隔音黑金大厅内 100% 净透无雾！）
    bm_v = bmesh.new()
    add_box(bm_v, (10.0, 1.0, 18.0), (96.0, 52.0, 38.0))
    finish_bmesh("Cinema_Volume_MistBox", bm_v, M['volume_mist'], col, smooth=False)

    # 2. 极细自然 3D 暴雨雨丝（仅 0.0035m 纤细微透水丝，绝不成白牙签！）
    bm_r = bmesh.new()
    rng = random.Random(9981)
    for _ in range(900):
        rx = rng.uniform(-16.0, 26.0)
        ry = rng.uniform(-22.0, 12.0)
        rz = rng.uniform(0.5, 24.0)
        ln = rng.uniform(0.55, 1.05)
        add_tube(bm_r, [(rx, ry, rz), (rx - 0.12, ry + 0.06, rz - ln)], [0.0038, 0.0025], segs=4)
    rain_obj = finish_bmesh("Cinema_3D_RainStreaks", bm_r, M['rain_drop'], col, smooth=False)
    for f in (1, 120):
        rain_obj.location = Vector((0.0, 0.0, 0.0 if f == 1 else -4.5))
        rain_obj.keyframe_insert("location", frame=f)

    # 3. 电影三区戏剧化物理主光（强反差深黑基底，绝不泛白！）
    def add_area_or_point(nm, ltype, loc, col_rgb, energy, size=1.5, rot=(0, 0, 0)):
        ld = bpy.data.lights.new(nm, type=ltype)
        ld.color = col_rgb
        ld.energy = energy
        if ltype == 'AREA':
            ld.size = size
        else:
            ld.shadow_soft_size = size
        lo = bpy.data.objects.new(nm, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler(rot, 'XYZ')
        col.objects.link(lo)
        return lo

    add_area_or_point("Key_CellIceBlue", 'POINT', (-9.5, 3.2, 17.5), (0.32, 0.76, 1.0), 34000.0, size=2.4)
    add_area_or_point("Key_MonsterCrimson", 'POINT', (-2.4, -4.2, 11.2), (1.0, 0.05, 0.10), 22000.0, size=1.6)
    st_lt = add_area_or_point("Key_TearFire", 'POINT', (6.8, -5.6, 4.0), (1.0, 0.24, 0.04), 12000.0, size=1.1)
    for f, eng in [(1, 7000.0), (46, 9000.0), (50, 26000.0), (65, 13000.0), (120, 7000.0)]:
        st_lt.data.energy = eng
        st_lt.data.keyframe_insert("energy", frame=f)
    add_area_or_point("Key_S2A_StoreGlow", 'AREA', (15.6, -5.4, 3.0), (0.52, 0.84, 1.0), 2200.0, size=4.0, rot=(math.radians(82), 0.0, 0.0))
    add_area_or_point("Key_BaiWindow", 'POINT', (4.8, -1.6, 4.0), (0.28, 0.76, 1.0), 1100.0, size=0.8)
    # 富人区黑金大厅改用超大柔光 AREA 顶灯均匀洒落舞池，彻底消除后墙圆形光斑！
    add_area_or_point("Key_Ballroom_Main",  'AREA',  (18.5, 37.5, 22.4), (1.0, 0.78, 0.40), 12000.0, size=10.5, rot=(0.0, 0.0, 0.0))
    add_area_or_point("Key_Ballroom_Floor", 'AREA',  (18.5, 34.5, 16.5), (1.0, 0.74, 0.36), 4500.0,  size=6.5,  rot=(math.radians(48), 0.0, 0.0))
    add_area_or_point("Key_Manor_Gate",     'POINT', (18.5, 24.5, 15.2), (1.0, 0.76, 0.38), 5500.0,  size=2.2)


def make_cinema_camera(name, pos_start, pos_end, tgt_start, tgt_end, lens, fstop, col):
    """创建带平滑电影推轨运镜 + 真实物理浅景深（DOF）的电影摄影机"""
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.1
    cd.clip_end = 400.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop

    co = bpy.data.objects.new(name, cd)
    col.objects.link(co)

    # 焦点锚点 Empty
    focus_e = make_empty(name + "_FocusTarget", loc=tgt_start, col=col)
    cd.dof.focus_object = focus_e

    trk = co.constraints.new('TRACK_TO')
    trk.target = focus_e
    trk.track_axis = 'TRACK_NEGATIVE_Z'
    trk.up_axis = 'UP_Y'

    # 流畅呼吸式电影推轨关键帧（1 -> 60 -> 120 无缝循环，适合网页高清循环电影背景！）
    p0, p1 = Vector(pos_start), Vector(pos_end)
    t0, t1 = Vector(tgt_start), Vector(tgt_end)
    for f, k in [(1, 0.0), (60, 1.0), (120, 0.0)]:
        co.location = p0.lerp(p1, k)
        co.keyframe_insert("location", frame=f)
        focus_e.location = t0.lerp(t1, k)
        focus_e.keyframe_insert("location", frame=f)
    return co


def build_cinema_cameras(col):
    cams = {}
    # 1. 电影主视觉（低机位广角仰拍 22mm！完整收入冰蓝细胞+炭黑猩红巨兽劈裂断桥+S2A霓虹+右上载歌载舞摩天楼！）
    cams["Cam_Hero"] = make_cinema_camera(
        "Cam_Hero",
        pos_start=( 3.0, -25.8,  6.2), pos_end=( 1.8, -23.4,  7.0),
        tgt_start=( 2.2,   4.0, 10.2), tgt_end=( 1.6,   5.2, 10.8),
        lens=22.0, fstop=3.5, col=col
    )
    # 2. 穿梭 · 贫民区雨夜主街（贴近湿滑镜面积水柏油路 24mm 广角，完整拍进 S2A 招牌+3只高精游荡尸+路灯火桶+断桥！）
    cams["Cam_Slum"] = make_cinema_camera(
        "Cam_Slum",
        pos_start=(12.2, -15.6,  1.55), pos_end=(11.9, -12.6,  1.80),
        tgt_start=(12.0,  -2.4,  2.35), tgt_end=(11.8,  -2.0,  2.55),
        lens=24.0, fstop=2.5, col=col
    )
    # 3. 穿梭 · 富人区黑金双旋楼梯宴会大厅（20mm 超广角低机位，同时收进顶上奢华水晶吊灯+双旋楼梯+门生徽标+镜面舞池倒影！）
    cams["Cam_Rich"] = make_cinema_camera(
        "Cam_Rich",
        pos_start=(18.5,  27.2, 13.0), pos_end=(18.5,  30.2, 13.5),
        tgt_start=(18.5,  44.8, 16.8), tgt_end=(18.5,  45.0, 17.1),
        lens=20.0, fstop=2.8, col=col
    )
    # 4. 落地窗回望下城（二层挑空黑金露台无遮挡高空俯瞰对岸炼狱与巨兽！）
    cams["Cam_Window"] = make_cinema_camera(
        "Cam_Window",
        pos_start=(18.5,  29.0, 19.6), pos_end=(17.2,  28.8, 19.7),
        tgt_start=( 0.2,  -2.2,  9.8), tgt_end=(-0.4,  -1.8, 10.2),
        lens=25.0, fstop=3.2, col=col
    )
    # 5. 超低仰拍特写：猩红母体漆黑无面异形头颅、胸口暗红熔岩血脉与背后晶莹冰蓝红细胞！
    cams["Cam_Monster"] = make_cinema_camera(
        "Cam_Monster",
        pos_start=( 3.4, -15.8,  7.6), pos_end=( 1.8, -14.2,  9.0),
        tgt_start=(-3.6,  -0.8, 12.4), tgt_end=(-3.8,   0.0, 13.2),
        lens=32.0, fstop=2.2, col=col
    )
    bpy.context.scene.camera = cams["Cam_Hero"]
    return cams


# =============================================================================
# 9. 主构建流程 + 试片模式 (--preview) + 单机位渲染模式 (--render-cam)
# =============================================================================
def build_master_scene(samples=64, res_x=1280, res_y=720):
    reset_scene()
    configure_cycles_cinema(samples=samples, res_x=res_x, res_y=res_y)
    M = make_cinema_materials()

    col_cells = new_col("01_Cinema_Cells")
    col_mon   = new_col("02_Cinema_Monster")
    col_slum  = new_col("03_Cinema_Slum")
    col_rich  = new_col("04_Cinema_Rich")
    col_atmo  = new_col("05_Cinema_Atmo_Lights_Cams")

    build_cells_cinema(M, col_cells)
    build_monster_cinema(M, col_mon)
    build_slum_cinema(M, col_slum)
    build_rich_cinema(M, col_rich)
    build_cinema_atmosphere_and_lights(M, col_atmo)
    cams = build_cinema_cameras(col_atmo)

    bpy.context.scene.frame_set(50)  # 默认停在第 50 帧（巨兽猛劈断桥火光最燃一帧！）
    bpy.context.view_layer.update()

    # 统计应用修改器后的真实面数
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_polys = 0
    for o in bpy.data.objects:
        if o.type == 'MESH':
            eo = o.evaluated_get(depsgraph)
            m = eo.to_mesh()
            total_polys += len(m.polygons)
            eo.to_mesh_clear()
    print(f"[YUJIN CINEMA] Built {len(bpy.data.objects)} objects, {total_polys:,} evaluated polygons!")

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"[YUJIN CINEMA] Saved master blend -> {OUT_BLEND}")
    return cams


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    do_preview = "--preview" in argv
    samples = 48 if do_preview else 64
    res_x, res_y = (1280, 720) if do_preview else (1600, 900)

    cams = build_master_scene(samples=samples, res_x=res_x, res_y=res_y)

    if do_preview:
        scene = bpy.context.scene
        scene.frame_set(50)
        for cname in ["Cam_Hero", "Cam_Slum", "Cam_Rich", "Cam_Window", "Cam_Monster"]:
            scene.camera = cams[cname]
            out_png = os.path.join(PREVIEW_DIR, f"preview_{cname}.png")
            scene.render.filepath = out_png
            print(f"[PREVIEW] Rendering {cname} -> {out_png} ...")
            bpy.ops.render.render(write_still=True)
            print(f"[PREVIEW] Done {cname}")
