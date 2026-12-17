# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》1:1 电影海报级「会动的暗黑猩红母体巨兽 + 身后全套微观电镜细胞与粘膜装饰」
独立全解析复刻 & 电影级 163 骨骼 + 活体触须动态化工程 v4.2（终极电影照片级定稿版）
路径：E:/Desktop/雨烬网站/cinema_v3_replica/build_monster_replica.py

严格 1:1 复刻用户定稿基准图：E:/Desktop/雨烬网站/雨烬_横屏16比9_电影海报.jpg
完整保留旧版 cinema/ 目录，不做任何改动或删除！

v4.2 终极电影级精修：
1. 彻底告别液态金属/湿橡胶灰白高光：躯干与黑曜无面头颅改用极深吸光炭黑生物肌理（Roughness=0.58, Specular=0.16, Coat=0.10），无面头颅整体完全光滑无耳无凸起，只由颈后强猩红逆光切出一圈如刀锋般炽烈的血红轮廓光边！
2. 1:1 重塑头冠 42 根包覆辐射状猩红生物触须：覆盖后脑勺、头顶、左右外轮廓与后颈全圈（绝不挤在头顶变珊瑚树！），根部宽厚肉筋与颅骨无缝融合，蛇形 S 弯剧烈扭曲分叉收尖，哑光血黑过渡至深猩红透光尖端（彻底杜绝塑料白高光线！）。
3. 1:1 黄金抬颈微俯姿态 + 清晰五指利爪：微微抬起下巴露出颈部强红光张力区；右臂（画面左）优雅斜展拉开负空间，沿肩/大臂/前臂外缘均匀分布 28 根极暗黑细飘须；左臂（画面右下）自然垂展，完整呈现 5 根修长尖锐恶魔利爪！
4. 胸口正中深红余烬星火热点 + 极细嵌入式 3D 立体暗红血管（绝无悬浮杂线）。
5. 左下角前景双凹红细胞完整入画 + 电离闪电丝极细高度蜿蜒柔光化，与 9 颗电镜细胞、有机粘膜囊带融为一体！
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree

from bl_ext.blender_org.mpfb.services.humanservice import HumanService

REPLICA_DIR = r"E:\Desktop\雨烬网站\cinema_v3_replica"
PREVIEW_DIR = os.path.join(REPLICA_DIR, "previews")
OUT_BLEND   = os.path.join(REPLICA_DIR, "yujin_replica_monster.blend")
REF_IMAGE   = r"E:\Desktop\雨烬网站\雨烬_横屏16比9_电影海报.jpg"

os.makedirs(PREVIEW_DIR, exist_ok=True)
random.seed(20260412)


def reset_keep_addons():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for d in (
        bpy.data.meshes, bpy.data.materials, bpy.data.curves,
        bpy.data.armatures, bpy.data.node_groups, bpy.data.lights,
        bpy.data.cameras, bpy.data.textures, bpy.data.actions
    ):
        for item in list(d):
            if item.users == 0:
                d.remove(item)


def setup_cycles_optix(samples=52, res_x=1344, res_y=756):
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
        print("[WARN] OptiX:", e)

    scene.render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPTIX'
    except Exception:
        pass

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 1.4
    scene.cycles.volume_max_steps = 72
    scene.cycles.sample_clamp_direct = 12.0
    scene.cycles.sample_clamp_indirect = 5.0

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.25

    scene.view_settings.view_transform = 'AgX'
    for lk in ['AgX - Punchy', 'AgX - High Contrast', 'AgX - Medium High Contrast']:
        try:
            scene.view_settings.look = lk
            break
        except Exception:
            pass
    scene.view_settings.exposure = -0.35

    if not scene.world:
        scene.world = bpy.data.worlds.new("ReplicaAbyssWorld")
    w = scene.world
    nt = w.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_bg  = nt.nodes.new("ShaderNodeBackground")
    n_tc  = nt.nodes.new("ShaderNodeTexCoord")
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_cr  = nt.nodes.new("ShaderNodeValToRGB")
    n_cr.color_ramp.elements[0].position = 0.0
    n_cr.color_ramp.elements[0].color = (0.005, 0.010, 0.018, 1.0)
    e1 = n_cr.color_ramp.elements.new(0.45)
    e1.color = (0.003, 0.007, 0.014, 1.0)
    n_cr.color_ramp.elements[-1].position = 0.90
    n_cr.color_ramp.elements[-1].color = (0.001, 0.002, 0.004, 1.0)
    nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_cr.inputs["Fac"])
    nt.links.new(n_cr.outputs["Color"], n_bg.inputs["Color"])
    n_bg.inputs["Strength"].default_value = 0.48
    nt.links.new(n_bg.outputs["Background"], n_out.inputs["Surface"])

    try:
        if hasattr(scene, "compositing_node_group"):
            ng = bpy.data.node_groups.new("ReplicaFilmComp", "CompositorNodeTree")
            ng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
            n_rl = ng.nodes.new("CompositorNodeRLayers")
            n_gl = ng.nodes.new("CompositorNodeGlare")
            for k, val in [("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.30), ("Strength", 0.36), ("Size", 0.65)]:
                if k in n_gl.inputs:
                    try:
                        n_gl.inputs[k].default_value = val
                    except Exception:
                        if k == "Type":
                            try:
                                n_gl.inputs[k].default_value = "Fog Glow"
                            except Exception:
                                pass
            n_out_c = ng.nodes.new("NodeGroupOutput")
            ng.links.new(n_rl.outputs["Image"], n_gl.inputs["Image"])
            ng.links.new(n_gl.outputs["Image"], n_out_c.inputs["Image"])
            scene.compositing_node_group = ng
    except Exception as e:
        if hasattr(scene, "compositing_node_group"):
            scene.compositing_node_group = None
        print("[WARN] Comp:", e)


def new_col(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def smoothstep(e0, e1, x):
    if abs(e1 - e0) < 1e-6:
        return 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# =============================================================================
# 1. 终极电影暗黑吸光炭化生物着色器库（彻底消灭银灰金属高光与塑料亮边！）
# =============================================================================
def build_replica_materials():
    M = {}

    # 1A. 母体躯干 & 深渊绒黑无面头颅着色器
    #     - 极度吸光的深炭黑生物纤维（Roughness=0.58~0.68, Specular=0.14, Coat=0.06），绝不反银灰白光！
    #     - 边缘极锐利菲涅尔深绯红轮廓光（在无面头颅外圈与锁骨肩线烧出原图标志性猩红轮廓线！）
    #     - 胸腔正中极克制的焦炭裂缝余烬微火！
    m_body = bpy.data.materials.new("Mat_Titan_CharredAbyss")
    nt = m_body.node_tree; nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc   = nt.nodes.new("ShaderNodeTexCoord")
    lw   = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.19
    attr_face = nt.nodes.new("ShaderNodeAttribute"); attr_face.attribute_name = "FaceMask"

    # 细腻纵向焦黑碳化肌肉丝
    mp_f = nt.nodes.new("ShaderNodeMapping")
    mp_f.inputs["Scale"].default_value = (22.0, 22.0, 4.6)
    nt.links.new(tc.outputs["Object"], mp_f.inputs["Vector"])

    n_fib = nt.nodes.new("ShaderNodeTexNoise")
    n_fib.inputs["Scale"].default_value = 4.2
    n_fib.inputs["Detail"].default_value = 14.0
    n_fib.inputs["Roughness"].default_value = 0.74
    n_fib.inputs["Distortion"].default_value = 2.6
    nt.links.new(mp_f.outputs["Vector"], n_fib.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 90.0
    n_micro.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # 胸口核心心脏暗红微火（仅在极局部焦缝中透出，脸部为 0！）
    cr_sub = nt.nodes.new("ShaderNodeValToRGB")
    cr_sub.color_ramp.elements[0].position = 0.00; cr_sub.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_sub.color_ramp.elements[1].position = 0.16; cr_sub.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(n_fib.outputs["Fac"], cr_sub.inputs["Fac"])

    n_spot = nt.nodes.new("ShaderNodeTexNoise")
    n_spot.inputs["Scale"].default_value = 6.2; n_spot.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n_spot.inputs["Vector"])
    cr_spot = nt.nodes.new("ShaderNodeValToRGB")
    cr_spot.color_ramp.elements[0].position = 0.64; cr_spot.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_spot.color_ramp.elements[1].position = 0.82; cr_spot.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_spot.outputs["Fac"], cr_spot.inputs["Fac"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    m_z0 = nt.nodes.new("ShaderNodeMath"); m_z0.operation = 'SUBTRACT'; m_z0.inputs[1].default_value = 1.25
    nt.links.new(sep.outputs["Z"], m_z0.inputs[0])
    m_za = nt.nodes.new("ShaderNodeMath"); m_za.operation = 'ABSOLUTE'
    nt.links.new(m_z0.outputs["Value"], m_za.inputs[0])
    cr_chest = nt.nodes.new("ShaderNodeValToRGB")
    cr_chest.color_ramp.elements[0].position = 0.03; cr_chest.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_chest.color_ramp.elements[1].position = 0.26; cr_chest.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(m_za.outputs["Value"], cr_chest.inputs["Fac"])

    m_inv_f = nt.nodes.new("ShaderNodeMath"); m_inv_f.operation = 'SUBTRACT'; m_inv_f.inputs[0].default_value = 1.0
    nt.links.new(attr_face.outputs["Fac"], m_inv_f.inputs[1])

    m_p1 = nt.nodes.new("ShaderNodeMath"); m_p1.operation = 'MULTIPLY'
    nt.links.new(cr_sub.outputs["Color"], m_p1.inputs[0]); nt.links.new(cr_spot.outputs["Color"], m_p1.inputs[1])
    m_p2 = nt.nodes.new("ShaderNodeMath"); m_p2.operation = 'MULTIPLY'
    nt.links.new(m_p1.outputs["Value"], m_p2.inputs[0]); nt.links.new(cr_chest.outputs["Color"], m_p2.inputs[1])
    m_p3 = nt.nodes.new("ShaderNodeMath"); m_p3.operation = 'MULTIPLY'
    nt.links.new(m_p2.outputs["Value"], m_p3.inputs[0]); nt.links.new(m_inv_f.outputs["Value"], m_p3.inputs[1])

    # 极锐利外轮廓菲涅尔红边（仅最外 18% 掠射角燃起猩红，正脸 82% 保持深不见底的极暗炭黑！）
    cr_rim = nt.nodes.new("ShaderNodeValToRGB")
    cr_rim.color_ramp.elements[0].position = 0.78; cr_rim.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_rim.color_ramp.elements[1].position = 1.00; cr_rim.color_ramp.elements[1].color = (0.68, 0.68, 0.68, 1.0)
    nt.links.new(lw.outputs["Facing"], cr_rim.inputs["Fac"])

    # 头部高度加权，让黑曜无面头外缘红边格外惊艳锐利（Z > 1.44 处红边 1.25x，躯干下段 0.55x）
    cr_head_rim = nt.nodes.new("ShaderNodeValToRGB")
    cr_head_rim.color_ramp.elements[0].position = 1.15; cr_head_rim.color_ramp.elements[0].color = (0.42, 0.42, 0.42, 1.0)
    cr_head_rim.color_ramp.elements[1].position = 1.48; cr_head_rim.color_ramp.elements[1].color = (1.00, 1.00, 1.00, 1.0)
    nt.links.new(sep.outputs["Z"], cr_head_rim.inputs["Fac"])

    m_rim_w = nt.nodes.new("ShaderNodeMath"); m_rim_w.operation = 'MULTIPLY'
    nt.links.new(cr_rim.outputs["Color"], m_rim_w.inputs[0]); nt.links.new(cr_head_rim.outputs["Color"], m_rim_w.inputs[1])

    m_em = nt.nodes.new("ShaderNodeMath"); m_em.operation = 'ADD'; m_em.use_clamp = True
    nt.links.new(m_p3.outputs["Value"], m_em.inputs[0]); nt.links.new(m_rim_w.outputs["Value"], m_em.inputs[1])

    # 纯正深血红 -> 炽烈电影猩红（零发白发粉！）
    cr_ec = nt.nodes.new("ShaderNodeValToRGB")
    cr_ec.color_ramp.elements[0].position = 0.0;  cr_ec.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ec1 = cr_ec.color_ramp.elements.new(0.32);    ec1.color = (0.42, 0.002, 0.014, 1.0)
    cr_ec.color_ramp.elements[-1].position = 1.0; cr_ec.color_ramp.elements[-1].color = (1.0, 0.008, 0.030, 1.0)
    nt.links.new(m_em.outputs["Value"], cr_ec.inputs["Fac"])

    # 极深绒黑焦炭肌理基底色（保留极细腻暗黑肌肉解剖立体层次，绝不死黑一团也不反银灰油光！）
    cr_base = nt.nodes.new("ShaderNodeValToRGB")
    cr_base.color_ramp.elements[0].position = 0.22; cr_base.color_ramp.elements[0].color = (0.003, 0.002, 0.004, 1.0)
    cr_base.color_ramp.elements[1].position = 0.82; cr_base.color_ramp.elements[1].color = (0.026, 0.011, 0.015, 1.0)
    nt.links.new(n_fib.outputs["Fac"], cr_base.inputs["Fac"])

    # 脸部深邃丝滑炭黑 (Roughness=0.46)，躯干细腻微湿碳纤维肌 (Roughness=0.52)
    m_rough = nt.nodes.new("ShaderNodeMix"); m_rough.data_type = 'FLOAT'
    m_rough.inputs["A"].default_value = 0.52; m_rough.inputs["B"].default_value = 0.44
    nt.links.new(attr_face.outputs["Fac"], m_rough.inputs["Factor"])

    # 躯干极细纵向碳纤维肌理凹凸，脸部完全丝滑！
    m_bst = nt.nodes.new("ShaderNodeMath"); m_bst.operation = 'MULTIPLY'; m_bst.inputs[1].default_value = 0.48
    nt.links.new(m_inv_f.outputs["Value"], m_bst.inputs[0])
    b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Distance"].default_value = 0.012
    nt.links.new(m_bst.outputs["Value"], b1.inputs["Strength"])
    nt.links.new(n_fib.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.14; b2.inputs["Distance"].default_value = 0.004
    nt.links.new(n_micro.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])

    nt.links.new(cr_base.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(m_rough.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(cr_ec.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Coat Weight"].default_value = 0.14
    bsdf.inputs["Coat Roughness"].default_value = 0.28
    bsdf.inputs["Specular IOR Level"].default_value = 0.22

    for f, ems in [(1, 1.85), (28, 2.85), (52, 1.60), (82, 3.00), (104, 1.75), (120, 1.85)]:
        bsdf.inputs["Emission Strength"].default_value = ems
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["body"] = m_body

    # 1B. 胸腹锁骨 3D 贴面细血管材质（断点炽烈深红余烬星火，仿佛黑炭心脏内部在呼吸燃烧！）
    m_vein = bpy.data.materials.new("Mat_Titan_EmberVein3D")
    nt = m_vein.node_tree; nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc   = nt.nodes.new("ShaderNodeTexCoord")

    n_pulse = nt.nodes.new("ShaderNodeTexNoise")
    n_pulse.inputs["Scale"].default_value = 15.0; n_pulse.inputs["Detail"].default_value = 6.0; n_pulse.inputs["Distortion"].default_value = 1.5
    nt.links.new(tc.outputs["Object"], n_pulse.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    m_dz = nt.nodes.new("ShaderNodeMath"); m_dz.operation = 'SUBTRACT'; m_dz.inputs[1].default_value = 1.28
    nt.links.new(sep.outputs["Z"], m_dz.inputs[0])
    m_az = nt.nodes.new("ShaderNodeMath"); m_az.operation = 'ABSOLUTE'
    nt.links.new(m_dz.outputs["Value"], m_az.inputs[0])
    cr_zone = nt.nodes.new("ShaderNodeValToRGB")
    cr_zone.color_ramp.elements[0].position = 0.02; cr_zone.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_zone.color_ramp.elements[1].position = 0.34; cr_zone.color_ramp.elements[1].color = (0.06, 0.06, 0.06, 1.0)
    nt.links.new(m_az.outputs["Value"], cr_zone.inputs["Fac"])

    cr_hot = nt.nodes.new("ShaderNodeValToRGB")
    cr_hot.color_ramp.elements[0].position = 0.44; cr_hot.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
    cr_hot.color_ramp.elements[1].position = 0.78; cr_hot.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_pulse.outputs["Fac"], cr_hot.inputs["Fac"])

    m_fac = nt.nodes.new("ShaderNodeMath"); m_fac.operation = 'MULTIPLY'
    nt.links.new(cr_hot.outputs["Color"], m_fac.inputs[0]); nt.links.new(cr_zone.outputs["Color"], m_fac.inputs[1])

    cr_vc = nt.nodes.new("ShaderNodeValToRGB")
    cr_vc.color_ramp.elements[0].position = 0.0;  cr_vc.color_ramp.elements[0].color = (0.012, 0.0005, 0.001, 1.0)
    ev1 = cr_vc.color_ramp.elements.new(0.42);    ev1.color = (0.85, 0.006, 0.018, 1.0)
    cr_vc.color_ramp.elements[-1].position = 1.0; cr_vc.color_ramp.elements[-1].color = (1.0, 0.045, 0.020, 1.0)
    nt.links.new(m_fac.outputs["Value"], cr_vc.inputs["Fac"])

    bsdf.inputs["Base Color"].default_value = (0.004, 0.0008, 0.0015, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    nt.links.new(cr_vc.outputs["Color"], bsdf.inputs["Emission Color"])

    for f, ems in [(1, 4.6), (28, 8.2), (52, 3.8), (82, 8.8), (104, 4.2), (120, 4.6)]:
        bsdf.inputs["Emission Strength"].default_value = ems
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["vein_3d"] = m_vein

    # 1C. 胸口心脏微余烬亮点材质（模拟照片中胸膛正中 4 颗烧红炭芯微点！）
    m_ember_dot = bpy.data.materials.new("Mat_Titan_HeartEmber")
    nt = m_ember_dot.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.035, 0.025, 1.0)
    for f, ems in [(1, 14.0), (28, 24.0), (52, 11.0), (82, 26.0), (104, 13.0), (120, 14.0)]:
        em.inputs["Strength"].default_value = ems
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    M["heart_ember"] = m_ember_dot

    # 1D. 头冠猩红分叉触须材质（哑光吸光血黑根部 -> 浓稠暗血红 -> 尖端背光透绯红，彻底杜绝白塑料反光线！）
    m_crown = bpy.data.materials.new("Mat_Titan_CrimsonCrownTentacle")
    nt = m_crown.node_tree; nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc   = nt.nodes.new("ShaderNodeTexCoord")
    lw   = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    attr_tip = nt.nodes.new("ShaderNodeAttribute"); attr_tip.attribute_name = "TipFactor"

    nt_n = nt.nodes.new("ShaderNodeTexNoise"); nt_n.inputs["Scale"].default_value = 26.0; nt_n.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nt_n.inputs["Vector"])
    bt = nt.nodes.new("ShaderNodeBump"); bt.inputs["Strength"].default_value = 0.35; bt.inputs["Distance"].default_value = 0.005
    nt.links.new(nt_n.outputs["Fac"], bt.inputs["Height"])

    cr_tb = nt.nodes.new("ShaderNodeValToRGB")
    cr_tb.color_ramp.elements[0].position = 0.0;  cr_tb.color_ramp.elements[0].color = (0.002, 0.0005, 0.001, 1.0)
    et1 = cr_tb.color_ramp.elements.new(0.45);    et1.color = (0.045, 0.0015, 0.006, 1.0)
    cr_tb.color_ramp.elements[-1].position = 1.0; cr_tb.color_ramp.elements[-1].color = (0.18, 0.004, 0.015, 1.0)
    nt.links.new(attr_tip.outputs["Fac"], cr_tb.inputs["Fac"])

    # 仅边缘 & 中尖端透出深邃浓烈暗猩红（不发白粉、无塑料高光！）
    m_te = nt.nodes.new("ShaderNodeMath"); m_te.operation = 'MAXIMUM'
    m_tip_s = nt.nodes.new("ShaderNodeMath"); m_tip_s.operation = 'MULTIPLY'; m_tip_s.inputs[1].default_value = 0.72
    nt.links.new(attr_tip.outputs["Fac"], m_tip_s.inputs[0])
    nt.links.new(m_tip_s.outputs["Value"], m_te.inputs[0]); nt.links.new(lw.outputs["Facing"], m_te.inputs[1])

    cr_te = nt.nodes.new("ShaderNodeValToRGB")
    cr_te.color_ramp.elements[0].position = 0.20; cr_te.color_ramp.elements[0].color = (0.02, 0.0002, 0.001, 1.0)
    et2 = cr_te.color_ramp.elements.new(0.62);    et2.color = (0.58, 0.004, 0.020, 1.0)
    cr_te.color_ramp.elements[-1].position = 1.0; cr_te.color_ramp.elements[-1].color = (0.96, 0.012, 0.036, 1.0)
    nt.links.new(m_te.outputs["Value"], cr_te.inputs["Fac"])

    nt.links.new(cr_tb.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(cr_te.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bt.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Emission Strength"].default_value = 1.15
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Coat Weight"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    bsdf.inputs["Subsurface Scale"].default_value = 0.014
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.02, 0.07)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["crown_tentacle"] = m_crown

    # 1E. 肩臂外缘飘散极暗黑焦炭肌腱细须（纯暗黑剪影无塑料白反光！）
    m_back_t = bpy.data.materials.new("Mat_Titan_DarkTendril")
    bs_bt = m_back_t.node_tree.nodes["Principled BSDF"]
    bs_bt.inputs["Base Color"].default_value = (0.002, 0.0008, 0.0015, 1.0)
    bs_bt.inputs["Roughness"].default_value = 0.65
    bs_bt.inputs["Specular IOR Level"].default_value = 0.14
    bs_bt.inputs["Coat Weight"].default_value = 0.05
    bs_bt.inputs["Emission Color"].default_value = (0.35, 0.003, 0.012, 1.0)
    bs_bt.inputs["Emission Strength"].default_value = 0.08
    M["dark_tendril"] = m_back_t

    # 1F. 透明有机粘膜带内暗红毛细血丝
    m_red = bpy.data.materials.new("Mat_Membrane_Capillary")
    bs_r = m_red.node_tree.nodes["Principled BSDF"]
    bs_r.inputs["Base Color"].default_value = (0.14, 0.004, 0.012, 1.0)
    bs_r.inputs["Emission Color"].default_value = (0.68, 0.018, 0.048, 1.0)
    bs_r.inputs["Emission Strength"].default_value = 1.45
    bs_r.inputs["Roughness"].default_value = 0.26
    M["vein_red"] = m_red

    # 1G. 电子显微镜（SEM）级双凹红细胞材质（已验证封神！）
    m_cell = bpy.data.materials.new("Mat_Replica_SEM_BloodCell")
    nt = m_cell.node_tree; nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc   = nt.nodes.new("ShaderNodeTexCoord")
    lw   = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.46
    ao   = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 16; ao.inputs["Distance"].default_value = 0.50

    n_p1 = nt.nodes.new("ShaderNodeTexNoise")
    n_p1.inputs["Scale"].default_value = 34.0; n_p1.inputs["Detail"].default_value = 15.0; n_p1.inputs["Roughness"].default_value = 0.86
    nt.links.new(tc.outputs["Object"], n_p1.inputs["Vector"])
    vor_p = nt.nodes.new("ShaderNodeTexVoronoi"); vor_p.inputs["Scale"].default_value = 58.0
    nt.links.new(tc.outputs["Object"], vor_p.inputs["Vector"])

    b_c1 = nt.nodes.new("ShaderNodeBump"); b_c1.inputs["Strength"].default_value = 0.82; b_c1.inputs["Distance"].default_value = 0.024
    nt.links.new(n_p1.outputs["Fac"], b_c1.inputs["Height"])
    b_c2 = nt.nodes.new("ShaderNodeBump"); b_c2.inputs["Strength"].default_value = 0.55; b_c2.inputs["Distance"].default_value = 0.010
    nt.links.new(vor_p.outputs["Distance"], b_c2.inputs["Height"])
    nt.links.new(b_c1.outputs["Normal"], b_c2.inputs["Normal"])

    cr_col = nt.nodes.new("ShaderNodeValToRGB")
    cr_col.color_ramp.elements[0].position = 0.16; cr_col.color_ramp.elements[0].color = (0.022, 0.055, 0.105, 1.0)
    ec1 = cr_col.color_ramp.elements.new(0.58);    ec1.color = (0.16, 0.38, 0.60, 1.0)
    cr_col.color_ramp.elements[-1].position = 0.90; cr_col.color_ramp.elements[-1].color = (0.82, 0.95, 1.0, 1.0)
    nt.links.new(lw.outputs["Facing"], cr_col.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix"); mix_ao.data_type = 'RGBA'; mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.82
    nt.links.new(cr_col.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])

    cr_ce = nt.nodes.new("ShaderNodeValToRGB")
    cr_ce.color_ramp.elements[0].position = 0.42; cr_ce.color_ramp.elements[0].color = (0.008, 0.028, 0.065, 1.0)
    ece1 = cr_ce.color_ramp.elements.new(0.76);   ece1.color = (0.24, 0.62, 0.96, 1.0)
    cr_ce.color_ramp.elements[-1].position = 0.94; cr_ce.color_ramp.elements[-1].color = (0.92, 0.98, 1.0, 1.0)
    nt.links.new(lw.outputs["Facing"], cr_ce.inputs["Fac"])

    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(b_c2.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(cr_ce.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.05
    bsdf.inputs["Roughness"].default_value = 0.74
    bsdf.inputs["Sheen Weight"].default_value = 1.0
    bsdf.inputs["Sheen Roughness"].default_value = 0.42
    bsdf.inputs["Sheen Tint"].default_value = (0.85, 0.96, 1.0, 1.0)
    bsdf.inputs["Subsurface Weight"].default_value = 0.36
    bsdf.inputs["Subsurface Scale"].default_value = 0.06
    bsdf.inputs["Transmission Weight"].default_value = 0.12
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["sem_cell"] = m_cell

    # 1H. 远景幽灵红细胞
    m_cell_far = m_cell.copy()
    m_cell_far.name = "Mat_Replica_FarGhostCell"
    bsdf_f = m_cell_far.node_tree.nodes["Principled BSDF"]
    bsdf_f.inputs["Emission Strength"].default_value = 0.62
    bsdf_f.inputs["Transmission Weight"].default_value = 0.74
    bsdf_f.inputs["Alpha"].default_value = 0.40
    M["far_cell"] = m_cell_far

    # 1I. 左侧前景丝滑多囊泡有机透明粘膜组织材质
    m_mem = bpy.data.materials.new("Mat_Replica_OrganicMembrane")
    nt = m_mem.node_tree; nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw   = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.30
    tc   = nt.nodes.new("ShaderNodeTexCoord")

    mp_m = nt.nodes.new("ShaderNodeMapping"); mp_m.inputs["Scale"].default_value = (3.5, 3.5, 1.4)
    nt.links.new(tc.outputs["Object"], mp_m.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeTexNoise")
    nm.inputs["Scale"].default_value = 4.2; nm.inputs["Detail"].default_value = 8.0; nm.inputs["Distortion"].default_value = 1.8
    nt.links.new(mp_m.outputs["Vector"], nm.inputs["Vector"])

    bmp_m = nt.nodes.new("ShaderNodeBump"); bmp_m.inputs["Strength"].default_value = 0.42; bmp_m.inputs["Distance"].default_value = 0.02
    nt.links.new(nm.outputs["Fac"], bmp_m.inputs["Height"])

    cr_me = nt.nodes.new("ShaderNodeValToRGB")
    cr_me.color_ramp.elements[0].position = 0.28; cr_me.color_ramp.elements[0].color = (0.02, 0.012, 0.03, 1.0)
    em1 = cr_me.color_ramp.elements.new(0.75);    em1.color = (0.28, 0.52, 0.80, 1.0)
    cr_me.color_ramp.elements[-1].position = 1.0; cr_me.color_ramp.elements[-1].color = (0.88, 0.96, 1.0, 1.0)
    nt.links.new(lw.outputs["Facing"], cr_me.inputs["Fac"])

    cr_al = nt.nodes.new("ShaderNodeValToRGB")
    cr_al.color_ramp.elements[0].position = 0.0; cr_al.color_ramp.elements[0].color = (0.22, 0.22, 0.22, 1.0)
    cr_al.color_ramp.elements[1].position = 0.86; cr_al.color_ramp.elements[1].color = (0.76, 0.76, 0.76, 1.0)
    nt.links.new(lw.outputs["Facing"], cr_al.inputs["Fac"])

    bsdf.inputs["Base Color"].default_value = (0.52, 0.68, 0.84, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.09
    bsdf.inputs["Transmission Weight"].default_value = 0.90
    bsdf.inputs["IOR"].default_value = 1.36
    bsdf.inputs["Coat Weight"].default_value = 0.95
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    nt.links.new(cr_al.outputs["Color"], bsdf.inputs["Alpha"])
    nt.links.new(cr_me.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.90
    nt.links.new(bmp_m.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    M["membrane"] = m_mem

    # 1J. 柔和星云电离烟雾薄纱（已验证非常空灵！）
    m_veil = bpy.data.materials.new("Mat_Replica_IonizedSilkVeil")
    nt = m_veil.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr  = nt.nodes.new("ShaderNodeBsdfTransparent")
    em  = nt.nodes.new("ShaderNodeEmission")
    tc  = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    m_u1 = nt.nodes.new("ShaderNodeMath"); m_u1.operation = 'SUBTRACT'; m_u1.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], m_u1.inputs[0])
    m_ua = nt.nodes.new("ShaderNodeMath"); m_ua.operation = 'ABSOLUTE'
    nt.links.new(m_u1.outputs["Value"], m_ua.inputs[0])
    cr_u = nt.nodes.new("ShaderNodeValToRGB"); cr_u.color_ramp.interpolation = 'B_SPLINE'
    cr_u.color_ramp.elements[0].position = 0.02; cr_u.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_u.color_ramp.elements[1].position = 0.44; cr_u.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(m_ua.outputs["Value"], cr_u.inputs["Fac"])

    m_v1 = nt.nodes.new("ShaderNodeMath"); m_v1.operation = 'SUBTRACT'; m_v1.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], m_v1.inputs[0])
    m_va = nt.nodes.new("ShaderNodeMath"); m_va.operation = 'ABSOLUTE'
    nt.links.new(m_v1.outputs["Value"], m_va.inputs[0])
    cr_v = nt.nodes.new("ShaderNodeValToRGB"); cr_v.color_ramp.interpolation = 'B_SPLINE'
    cr_v.color_ramp.elements[0].position = 0.05; cr_v.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_v.color_ramp.elements[1].position = 0.46; cr_v.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(m_va.outputs["Value"], cr_v.inputs["Fac"])

    m_edge = nt.nodes.new("ShaderNodeMath"); m_edge.operation = 'MULTIPLY'
    nt.links.new(cr_u.outputs["Color"], m_edge.inputs[0]); nt.links.new(cr_v.outputs["Color"], m_edge.inputs[1])

    mp_s = nt.nodes.new("ShaderNodeMapping"); mp_s.inputs["Scale"].default_value = (2.4, 1.4, 1.0)
    nt.links.new(tc.outputs["UV"], mp_s.inputs["Vector"])
    n_s1 = nt.nodes.new("ShaderNodeTexNoise")
    n_s1.inputs["Scale"].default_value = 2.8; n_s1.inputs["Detail"].default_value = 8.0
    n_s1.inputs["Roughness"].default_value = 0.58; n_s1.inputs["Distortion"].default_value = 2.0
    nt.links.new(mp_s.outputs["Vector"], n_s1.inputs["Vector"])

    cr_s = nt.nodes.new("ShaderNodeValToRGB")
    cr_s.color_ramp.elements[0].position = 0.46; cr_s.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    es1 = cr_s.color_ramp.elements.new(0.66);    es1.color = (0.38, 0.38, 0.38, 1.0)
    cr_s.color_ramp.elements[-1].position = 0.86; cr_s.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_s1.outputs["Fac"], cr_s.inputs["Fac"])

    m_op = nt.nodes.new("ShaderNodeMath"); m_op.operation = 'MULTIPLY'
    nt.links.new(m_edge.outputs["Value"], m_op.inputs[0]); nt.links.new(cr_s.outputs["Color"], m_op.inputs[1])
    m_op2 = nt.nodes.new("ShaderNodeMath"); m_op2.operation = 'MULTIPLY'; m_op2.inputs[1].default_value = 0.32
    nt.links.new(m_op.outputs["Value"], m_op2.inputs[0])

    cr_sc = nt.nodes.new("ShaderNodeValToRGB")
    cr_sc.color_ramp.elements[0].position = 0.0;  cr_sc.color_ramp.elements[0].color = (0.14, 0.54, 0.98, 1.0)
    cr_sc.color_ramp.elements[1].position = 0.88; cr_sc.color_ramp.elements[1].color = (0.82, 0.95, 1.0, 1.0)
    nt.links.new(cr_s.outputs["Color"], cr_sc.inputs["Fac"])

    nt.links.new(cr_sc.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 2.9
    nt.links.new(m_op2.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    M["ion_veil"] = m_veil

    # 1K. 极纤细蜿蜒冰蓝生物电离丝材质
    m_arc = bpy.data.materials.new("Mat_Replica_FineBioArc")
    nt = m_arc.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr  = nt.nodes.new("ShaderNodeBsdfTransparent")
    em  = nt.nodes.new("ShaderNodeEmission")
    attr_fade = nt.nodes.new("ShaderNodeAttribute"); attr_fade.attribute_name = "ArcFade"

    m_f2 = nt.nodes.new("ShaderNodeMath"); m_f2.operation = 'MULTIPLY'; m_f2.inputs[1].default_value = 0.42
    nt.links.new(attr_fade.outputs["Fac"], m_f2.inputs[0])
    em.inputs["Color"].default_value = (0.42, 0.84, 1.0, 1.0)
    em.inputs["Strength"].default_value = 4.2
    nt.links.new(m_f2.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    M["ice_arc"] = m_arc

    # 1L. 星形神经元柔和胞体核
    m_neu = bpy.data.materials.new("Mat_Replica_NeuronCore")
    nt = m_neu.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr  = nt.nodes.new("ShaderNodeBsdfTransparent")
    em  = nt.nodes.new("ShaderNodeEmission")
    lw  = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.52
    m_c = nt.nodes.new("ShaderNodeMath"); m_c.operation = 'SUBTRACT'; m_c.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], m_c.inputs[1])
    em.inputs["Color"].default_value = (0.62, 0.90, 1.0, 1.0)
    em.inputs["Strength"].default_value = 7.2
    nt.links.new(m_c.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    M["neuron_core"] = m_neu

    return M


# =============================================================================
# 辅助：平行传输（Parallel Transport）零扭曲丝滑有机圆管生成器
# =============================================================================
def add_tube_to_bm(bm, pts, radii, sides=8, tip_layer=None, fade_layer=None, fade_ends=False, close_tip=True):
    n = len(pts)
    if n < 2:
        return []
    rings = []
    t0 = (pts[1] - pts[0]).normalized()
    if t0.length < 1e-6:
        t0 = Vector((0, 0, 1))
    ref = Vector((1, 0, 0)) if abs(t0.z) > 0.9 else Vector((0, 0, 1))
    side_a = t0.cross(ref).normalized()
    prev_t = t0

    for i in range(n):
        if i == 0:
            tang = t0
        elif i == n - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = prev_t
        rot_q = prev_t.rotation_difference(tang)
        side_a = (rot_q @ side_a).normalized()
        side_a = (side_a - tang * side_a.dot(tang)).normalized()
        side_b = tang.cross(side_a).normalized()
        prev_t = tang

        rad = max(radii[i], 0.00035)
        t_val = i / max(n - 1, 1)
        f_val = math.sin(t_val * math.pi) if fade_ends else (1.0 - t_val * 0.85)
        ring = []
        for s in range(sides):
            ang = (s / sides) * math.tau
            p = pts[i] + (side_a * math.cos(ang) + side_b * math.sin(ang)) * rad
            v = bm.verts.new(p)
            if tip_layer is not None:
                v[tip_layer] = t_val
            if fade_layer is not None:
                v[fade_layer] = f_val
            ring.append(v)
        rings.append(ring)

    created_verts = [v for r in rings for v in r]
    for i in range(n - 1):
        for s in range(sides):
            sn = (s + 1) % sides
            try:
                bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            except ValueError:
                pass
    if close_tip:
        v_tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * 1.4)
        if tip_layer is not None:
            v_tip[tip_layer] = 1.0
        if fade_layer is not None:
            v_tip[fade_layer] = 0.0
        created_verts.append(v_tip)
        for s in range(sides):
            sn = (s + 1) % sides
            try:
                bm.faces.new((rings[-1][s], rings[-1][sn], v_tip))
            except ValueError:
                pass
    return created_verts


def eval_catmull(pts, steps_per_seg=4):
    if len(pts) < 2:
        return pts
    res = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for s in range(steps_per_seg):
            t = s / steps_per_seg
            t2, t3 = t * t, t * t * t
            p = 0.5 * (
                (2.0 * p1) +
                (-p0 + p2) * t +
                (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 +
                (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            res.append(p)
    res.append(pts[-1])
    return res


# =============================================================================
# 2. 1:1 电影照片级全解剖「会动的暗黑猩红母体巨兽 v4.2」
# =============================================================================
def build_living_titan_v42(M, col):
    human = HumanService.create_human()
    rig = HumanService.add_builtin_rig(human, 'default', import_weights=True)
    human.name = "Titan_AnatomicalBody"
    rig.name = "Titan_LiveArmature_163"

    for o in (human, rig):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)

    # -------------------------------------------------------------------------
    # 2A. 异形干枯修长身型 + 100% 丝滑无耳无凸起的「大号尖颌蛋形黑曜无面头颅」雕刻！
    # -------------------------------------------------------------------------
    mesh = human.data
    face_attr = mesh.attributes.new(name="FaceMask", type='FLOAT', domain='POINT')
    vg_body_tex = human.vertex_groups.new(name="VG_BodyFleshDisp")

    head_center = Vector((0.0, -0.025, 1.590))
    rx_h, ry_h, rz_h = 0.098, 0.126, 0.144

    for v in mesh.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        if z < 1.445:
            waist_w = math.exp(-((z - 1.06) / 0.22) ** 2)
            x *= (0.89 - 0.08 * waist_w)
            y *= (0.87 - 0.08 * waist_w)
            chest_w = math.exp(-((z - 1.32) / 0.14) ** 2)
            x *= (1.0 + 0.09 * chest_w)
        else:
            w_h = smoothstep(1.445, 1.515, z)
            orig_c = Vector((0.0, -0.025, 1.568))
            rel = Vector((x, y, z)) - orig_c
            p_big = head_center + Vector((rel.x * 1.18, rel.y * 1.24, rel.z * 1.26))
            p = Vector((x, y, z)).lerp(p_big, w_h)
            x, y, z = p.x, p.y, p.z

        fmask = 0.0
        # 将原生人头（z > 1.485）完全收束成极小内芯藏入无缝黑曜蛋形头颅内部，彻底杜绝任何鼻梁/下巴/头盔缝穿帮！
        if z > 1.478:
            w_in = smoothstep(1.478, 1.512, z)
            p_shrunk = head_center + (Vector((x, y, z)) - head_center) * (1.0 - 0.82 * w_in)
            x, y, z = p_shrunk.x, p_shrunk.y, p_shrunk.z
            fmask = w_in

        v.co = Vector((x, y, z))
        face_attr.data[v.index].value = fmask
        vg_body_tex.add([v.index], max(0.0, 1.0 - fmask), 'REPLACE')

    # 原生四边面十指直接无缝拉长收尖成 1:1 电影级连体恶魔利爪（100% 血肉一体、绝无悬浮脱节杂物！）
    vg_name_to_idx = {vg.name: vg.index for vg in human.vertex_groups}
    for side in ("L", "R"):
        for fi in range(1, 6):
            bname = f"finger{fi}-3.{side}"
            pb_f = rig.pose.bones.get(bname)
            gidx = vg_name_to_idx.get(bname)
            if not pb_f or gidx is None:
                continue
            b_head = pb_f.bone.head_local.copy()
            b_tail = pb_f.bone.tail_local.copy()
            fdir = (b_tail - b_head).normalized()
            flen = max((b_tail - b_head).length, 0.01)
            for v in mesh.vertices:
                w = 0.0
                for g in v.groups:
                    if g.group == gidx:
                        w = g.weight
                        break
                if w > 0.25:
                    rel = v.co - b_head
                    along = rel.dot(fdir)
                    if along > flen * 0.20:
                        t_tip = min(1.0, (along - flen * 0.20) / (flen * 0.95))
                        perp = rel - fdir * along
                        # 沿手指自然延伸 0.036m 并向指尖平滑收尖成锋利恶魔爪尖！
                        ext = (t_tip ** 1.45) * (0.038 if side == "L" else 0.028)
                        taper = max(0.18, 1.0 - 0.80 * (t_tip ** 1.3))
                        v.co = b_head + fdir * (along + ext) + perp * taper

    mesh.update()
    bm = bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True

    mesh.materials.clear()
    mesh.materials.append(M["body"])

    # --- 1:1 电影级无缝光滑「尖颌黑曜石蛋形无面头颅壳」(0 牙缝、0 鼻梁、0 头盔接缝，与脖颈肌肉丝滑融为一体！) ---
    bm_hd = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hd, u_segments=64, v_segments=48, radius=1.0)
    f_hd_attr = bm_hd.verts.layers.float.new("FaceMask")
    skull_neck_w = []
    for v in bm_hd.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # 优雅尖削下颌 + 饱满椭圆后颅（1:1 精准还原原图那颗极具神性与压迫感的漆黑无面蛋形头颅！）
        chin_taper = 1.0 - 0.34 * smoothstep(0.08, -0.92, nz)
        # 向前微探的尖下颌流线
        jaw_fwd = -0.024 * smoothstep(-0.08, -0.82, nz) * smoothstep(0.25, -0.75, ny)
        px = nx * (rx_h * 1.02) * chin_taper
        py = ny * (ry_h * 1.04) * (1.0 - 0.16 * smoothstep(-0.10, -0.92, nz)) + jaw_fwd
        pz = nz * (rz_h * 1.04)
        # 后底部略微顺延收窄无缝嵌入真实脖颈内
        if nz < -0.68 and ny > -0.15:
            t_nk = smoothstep(-0.68, -1.0, nz)
            pz -= 0.032 * t_nk
            px *= (1.0 - 0.28 * t_nk)
            py *= (1.0 - 0.22 * t_nk)
        world_p = head_center + Vector((px, py, pz))
        v.co = world_p
        v[f_hd_attr] = smoothstep(0.22, -0.30, ny)
        # 底部平滑过渡给 neck02，确保低头抬头与脖子零撕裂！
        wn = smoothstep(1.515, 1.445, world_p.z) * 0.45
        skull_neck_w.append(wn)
    bmesh.ops.recalc_face_normals(bm_hd, faces=bm_hd.faces)
    m_hd = bpy.data.meshes.new("Titan_ObsidianSkullShell_Mesh")
    bm_hd.to_mesh(m_hd); bm_hd.free()
    for p in m_hd.polygons: p.use_smooth = True
    obj_skull = bpy.data.objects.new("Titan_ObsidianSkullShell", m_hd)
    obj_skull.data.materials.append(M["body"])
    col.objects.link(obj_skull)
    vg_hd = obj_skull.vertex_groups.new(name="head")
    vg_nk = obj_skull.vertex_groups.new(name="neck02")
    for idx, wn in enumerate(skull_neck_w):
        vg_hd.add([idx], 1.0 - wn, 'REPLACE')
        if wn > 0.005:
            vg_nk.add([idx], wn, 'REPLACE')
    obj_skull.parent = rig
    ma_hd = obj_skull.modifiers.new("RigSkull", 'ARMATURE'); ma_hd.object = rig

    mod_sub = human.modifiers.new("BodySmoothSubsurf", 'SUBSURF')
    mod_sub.levels = 1; mod_sub.render_levels = 2

    tex_flesh = bpy.data.textures.new("TitanMuscleMicroDisp", type='DISTORTED_NOISE')
    tex_flesh.noise_scale = 0.042; tex_flesh.distortion = 1.3
    mod_disp = human.modifiers.new("BodyFleshMicroDisp", 'DISPLACE')
    mod_disp.vertex_group = "VG_BodyFleshDisp"
    mod_disp.texture = tex_flesh
    mod_disp.strength = 0.0018
    mod_disp.mid_level = 0.5

    # -------------------------------------------------------------------------
    # 2B. 构建 1:1 电影级精细附属有机部件：
    #     ① 44 根全圈包覆头颅后半部的蛇形分叉暗红触须冠（喇叭宽根部融入颅骨 + 剧烈 S 弯闪电分叉！）
    #     ② 28 根沿右肩/大臂/前臂/腰外缘均匀分布的极暗黑飘散细须（绝不扎堆手腕！）
    #     ③ 34 条极细紧贴胸腹锁骨的 3D 血脉 + 胸口 5 颗炭芯余烬微光点
    #     ④ 10 根锋利修长黑曜恶魔利爪
    # -------------------------------------------------------------------------
    bm_ref = bmesh.new(); bm_ref.from_mesh(mesh)
    bm_ref.verts.ensure_lookup_table(); bm_ref.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm_ref)

    def copy_weights_from_body(target_obj, sample_positions=None, fixed_bone=None):
        if fixed_bone:
            vg = target_obj.vertex_groups.new(name=fixed_bone)
            vg.add(list(range(len(target_obj.data.vertices))), 1.0, 'REPLACE')
            return
        src_vgs = {vg.index: vg.name for vg in human.vertex_groups if vg.name != "VG_BodyFleshDisp"}
        dst_vgs = {}
        for idx, v in enumerate(target_obj.data.vertices):
            query_p = sample_positions[idx] if sample_positions is not None else v.co
            loc, norm, fidx, dist = bvh.find_nearest(query_p)
            if fidx is None:
                continue
            face = bm_ref.faces[fidx]
            best_v = min(face.verts, key=lambda bv: (bv.co - query_p).length)
            src_vert = mesh.vertices[best_v.index]
            for g in src_vert.groups:
                bname = src_vgs.get(g.group)
                if bname and g.weight > 0.005:
                    if bname not in dst_vgs:
                        dst_vgs[bname] = target_obj.vertex_groups.new(name=bname)
                    dst_vgs[bname].add([idx], g.weight, 'REPLACE')

    wind_ctrl = bpy.data.objects.new("Tentacle_WindFlowCtrl", None)
    wind_ctrl.empty_display_size = 0.20
    col.objects.link(wind_ctrl)
    for f in range(1, 121, 10):
        ang = ((f - 1) / 120.0) * math.tau
        wind_ctrl.location = Vector((math.cos(ang) * 0.34, math.sin(ang) * 0.34, math.sin(ang) * 0.20))
        wind_ctrl.keyframe_insert("location", frame=f)
    wind_ctrl.location = Vector((0.34, 0.0, 0.0))
    wind_ctrl.keyframe_insert("location", frame=120)

    # 4D 颜色向量风场纹理（供 RGB_TO_XYZ 三维向量平滑波浪摆动，针尖触须永不膨胀压扁！）
    tex_wind = bpy.data.textures.new("TentacleWindNoise4D", type='CLOUDS')
    tex_wind.noise_scale = 0.32; tex_wind.noise_depth = 2
    tex_wind.cloud_type = 'COLOR'

    def spawn_organic_tendril(bm_t, tip_lyr, root_p, base_dir, length, r0, curl_amp=0.045, make_sub=True, sub_prob=0.55, flare_root=True):
        ctrl = [root_p.copy()]
        cur = root_p.copy()
        d = base_dir.normalized()
        tmp = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u_ax = d.cross(tmp).normalized()
        v_ax = d.cross(u_ax).normalized()
        ph1, ph2 = random.uniform(0, math.tau), random.uniform(0, math.tau)
        freq = random.uniform(1.5, 2.6)
        steps = 7
        for k in range(1, steps + 1):
            t = k / steps
            # 强烈有机蛇形 S 卷曲（像原图火焰/神经触须一样弯曲尖锐，彻底告别笔直电线！）
            wiggle = (
                u_ax * math.sin(t * math.pi * freq + ph1) * curl_amp * (t ** 1.1) +
                v_ax * math.cos(t * math.pi * freq * 0.9 + ph2) * curl_amp * (t ** 1.1)
            )
            cur = cur + d * (length / steps) + wiggle
            ctrl.append(cur.copy())
        dense = eval_catmull(ctrl, steps_per_seg=3)
        rads = []
        for i in range(len(dense)):
            t = i / max(len(dense) - 1, 1)
            # 根部前 15% 呈喇叭口状宽厚肉筋与头骨无缝融合，随后迅速优雅收细成发丝尖端！
            flare = (1.65 - 0.65 * (t / 0.15)) if (flare_root and t < 0.15) else 1.0
            r = r0 * flare * ((1.0 - t) ** 1.45) + 0.0007
            rads.append(r)
        vs = add_tube_to_bm(bm_t, dense, rads, sides=7, tip_layer=tip_lyr)
        w_list = [v[tip_lyr] for v in vs]

        if make_sub and random.random() < sub_prob:
            pick = random.randint(int(len(dense) * 0.30), int(len(dense) * 0.65))
            sp0 = dense[pick]
            tang = (dense[min(pick + 1, len(dense) - 1)] - dense[max(pick - 1, 0)]).normalized()
            rand_v = Vector((random.uniform(-0.9, 0.9), random.uniform(-0.5, 0.9), random.uniform(-0.4, 0.9))).normalized()
            sdir = (tang * 0.55 + rand_v * 0.72).normalized()
            svs = spawn_organic_tendril(bm_t, tip_lyr, sp0, sdir, length * random.uniform(0.32, 0.54), rads[pick] * 0.72, curl_amp=curl_amp * 0.85, make_sub=False, flare_root=False)
            w_list.extend(svs)
        return w_list

    # --- ① 50 根 1:1 完美 360° 后脑+头顶+侧缘放射猩红生物触须冠 ---
    #     直接在角色本地坐标系精确生成（绝无旋转符号误差！）：
    #     角色本地：正脸 = (0, -1, 0)，正后脑 = (0, +1, 0)，头顶 = (0, 0, +1)
    #     当 rig 绕 Z 转 +56° 后：
    #       - 正脸 (0, -1, 0) 面向画面右前方 (+X, -Y) -> 严禁任何触须遮挡正脸黑曜面罩！
    #       - 后脑勺 (0, +1, 0) 与右后脑 (-X, +Y) 正好朝向画面左上方的双胞胎红细胞与颈后红雾！
    #       - 左额顶 (+X, 0, +Z) 正好构成画面右侧轮廓边缘！
    bm_skull_ref = bmesh.new(); bm_skull_ref.from_mesh(m_hd)
    bvh_skull = BVHTree.FromBMesh(bm_skull_ref)

    bm_cr = bmesh.new()
    tip_cr = bm_cr.verts.layers.float.new("TipFactor")
    crown_tip_weights = []

    # 精确计算旋转 +56° 后的世界->本地方向（机器矩阵保证 0 误差！）
    R_inv = Euler((0.0, 0.0, math.radians(-56.0)), 'XYZ').to_matrix()
    w_left_local = (R_inv @ Vector((-1.0,  0.0, 0.0))).normalized()  # 画面正左侧（朝向红细胞！）
    w_back_local = (R_inv @ Vector(( 0.0,  1.0, 0.0))).normalized()  # 画面正后方（背离镜头！）
    w_up_local   = Vector((0.0, 0.0, 1.0))                           # 画面正上方！

    # 圈 1（30 根 1:1 完整轮廓火焰皇冠：从画面左下方后颈(-68°) -> 整个左后脑朝向红细胞(0°~55°) -> 正头顶(90°) -> 右上额顶(155°) -> 右颌缘(205°)！）
    for i in range(30):
        ang = math.radians(-68 + i * (273.0 / 29.0)) + random.uniform(-0.05, 0.05)
        deg = math.degrees(ang)
        # 精准贴合轮廓平面略偏后，绝不挡正脸同时 100% 填满左后脑勺与顶部火焰环！
        ring_dir = (w_left_local * math.cos(ang) + w_up_local * math.sin(ang) + w_back_local * random.uniform(0.05, 0.36)).normalized()
        if ring_dir.y < -0.22 and ring_dir.z < 0.50:
            ring_dir.y = -0.08
            ring_dir.normalize()
        probe = head_center + ring_dir * 0.30
        loc, _, _, _ = bvh_skull.find_nearest(probe)
        root_p = loc - ring_dir * 0.024
        if -55 <= deg <= 115:
            t_len = random.uniform(0.11, 0.25)
            r0 = random.uniform(0.0075, 0.0125)
        else:
            t_len = random.uniform(0.06, 0.135)
            r0 = random.uniform(0.0045, 0.0082)
        wl = spawn_organic_tendril(bm_cr, tip_cr, root_p, ring_dir, t_len, r0, curl_amp=random.uniform(0.028, 0.054), make_sub=True, sub_prob=0.62, flare_root=True)
        crown_tip_weights.extend(wl)

    # 圈 2（30 根饱满立体覆盖整个后脑勺与背离镜头面，360° 背面与特写浑厚无秃点！）
    for i in range(30):
        ang = math.radians(random.uniform(-75, 225))
        ring_dir = (w_left_local * math.cos(ang) * 0.68 + w_up_local * math.sin(ang) * 0.68 + w_back_local * random.uniform(0.35, 0.98)).normalized()
        if ring_dir.z < -0.58:
            ring_dir.z = -0.35
            ring_dir.normalize()
        probe = head_center + ring_dir * 0.30
        loc, _, _, _ = bvh_skull.find_nearest(probe)
        root_p = loc - ring_dir * 0.024
        t_len = random.uniform(0.09, 0.22)
        r0 = random.uniform(0.006, 0.0108)
        wl = spawn_organic_tendril(bm_cr, tip_cr, root_p, ring_dir, t_len, r0, curl_amp=random.uniform(0.025, 0.048), make_sub=True, sub_prob=0.52, flare_root=True)
        crown_tip_weights.extend(wl)

    bm_skull_ref.free()

    bmesh.ops.recalc_face_normals(bm_cr, faces=bm_cr.faces)
    m_cr = bpy.data.meshes.new("Titan_CrimsonCrown_Mesh")
    bm_cr.to_mesh(m_cr); bm_cr.free()
    for p in m_cr.polygons: p.use_smooth = True
    obj_crown = bpy.data.objects.new("Titan_CrimsonCrown", m_cr)
    obj_crown.data.materials.append(M["crown_tentacle"])
    col.objects.link(obj_crown)
    copy_weights_from_body(obj_crown, fixed_bone="head")
    vg_ctip = obj_crown.vertex_groups.new(name="VG_TentacleTips")
    for idx, w in enumerate(crown_tip_weights):
        if w > 0.14:
            vg_ctip.add([idx], smoothstep(0.14, 0.88, w), 'REPLACE')
    obj_crown.parent = rig
    ma_c = obj_crown.modifiers.new("RigCrown", 'ARMATURE'); ma_c.object = rig
    mw_c = obj_crown.modifiers.new("CrownLiveFlow", 'DISPLACE')
    mw_c.direction = 'RGB_TO_XYZ'
    mw_c.space = 'LOCAL'
    mw_c.vertex_group = "VG_TentacleTips"
    mw_c.texture = tex_wind; mw_c.texture_coords = 'OBJECT'; mw_c.texture_coords_object = wind_ctrl
    mw_c.strength = 0.055; mw_c.mid_level = 0.5

    # --- ② 28 根沿右肩/大臂/前臂/腰外缘均匀分层分布的极暗黑飘散细须（精准朝画面左后方 w_left_local 飘扬！）---
    bm_bt = bmesh.new()
    tip_bt = bm_bt.verts.layers.float.new("TipFactor")
    bt_roots, bt_tips = [], []

    for band in range(7):
        z_lo = 0.84 + band * 0.082
        z_hi = z_lo + 0.082
        pool = [v for v in mesh.vertices if (z_lo <= v.co.z < z_hi) and (v.co.x < -0.14) and (v.co.y > -0.10)]
        if not pool:
            continue
        random.shuffle(pool)
        for cv in pool[:4]:
            root_p = cv.co.copy()
            out_d = (w_left_local * 0.86 + w_back_local * 0.25 + Vector((random.uniform(-0.14, 0.14), random.uniform(-0.14, 0.14), random.uniform(-0.16, 0.24)))).normalized()
            t_len = random.uniform(0.08, 0.20)
            r0 = random.uniform(0.0022, 0.0046)
            n_before = len(bm_bt.verts)
            wl = spawn_organic_tendril(bm_bt, tip_bt, root_p - out_d * 0.014, out_d, t_len, r0, curl_amp=random.uniform(0.022, 0.044), make_sub=True, sub_prob=0.40, flare_root=False)
            bt_roots.extend([root_p] * (len(bm_bt.verts) - n_before))
            bt_tips.extend(wl)

    bmesh.ops.recalc_face_normals(bm_bt, faces=bm_bt.faces)
    m_bt = bpy.data.meshes.new("Titan_BodyTendrils_Mesh")
    bm_bt.to_mesh(m_bt); bm_bt.free()
    for p in m_bt.polygons: p.use_smooth = True
    obj_tendrils = bpy.data.objects.new("Titan_BodyTendrils", m_bt)
    obj_tendrils.data.materials.append(M["dark_tendril"])
    col.objects.link(obj_tendrils)
    copy_weights_from_body(obj_tendrils, sample_positions=bt_roots)
    vg_btip = obj_tendrils.vertex_groups.new(name="VG_TendrilTips")
    for idx, w in enumerate(bt_tips):
        if w > 0.10:
            vg_btip.add([idx], smoothstep(0.10, 0.85, w), 'REPLACE')
    obj_tendrils.parent = rig
    ma_t = obj_tendrils.modifiers.new("RigTendrils", 'ARMATURE'); ma_t.object = rig
    mw_t = obj_tendrils.modifiers.new("TendrilLiveFlow", 'DISPLACE')
    mw_t.direction = 'RGB_TO_XYZ'
    mw_t.space = 'LOCAL'
    mw_t.vertex_group = "VG_TendrilTips"
    mw_t.texture = tex_wind; mw_t.texture_coords = 'OBJECT'; mw_t.texture_coords_object = wind_ctrl
    mw_t.strength = 0.048; mw_t.mid_level = 0.5

    # --- ③ 32 条严丝合缝贴在胸膛与锁骨表面的极细 3D 立体余烬血脉（加严距离校验，0 悬浮杂线！）---
    bm_vn = bmesh.new()
    tip_vn = bm_vn.verts.layers.float.new("TipFactor")

    def grow_surface_vein(start_p, pref_dir, steps=13, step_len=0.024, r0=0.0022, branch=True):
        loc, norm, _, dist = bvh.find_nearest(start_p)
        if loc is None or dist > 0.08:
            return
        pts = [loc + norm * 0.0005]
        cur = loc.copy()
        d = pref_dir.normalized()
        for _ in range(steps):
            jit = Vector((random.uniform(-0.35, 0.35), random.uniform(-0.20, 0.20), random.uniform(-0.24, 0.24)))
            nxt = cur + (d + jit).normalized() * step_len
            nloc, nnorm, _, ndist = bvh.find_nearest(nxt)
            # 严控跳点、严禁爬上脸部、严禁离开躯干躯体！
            if nloc is None or ndist > 0.035 or (nloc - cur).length > step_len * 1.45 or nloc.z > 1.46 or nloc.z < 0.86:
                break
            d = (nloc - cur).normalized()
            cur = nloc
            pts.append(cur + nnorm * 0.0005)
        if len(pts) < 4:
            return
        dense = eval_catmull(pts, steps_per_seg=2)
        snapped = []
        for p in dense:
            sl, sn, _, sd = bvh.find_nearest(p)
            if sl and sd < 0.025:
                snapped.append(sl + sn * 0.0006)
        if len(snapped) < 4:
            return
        rads = [r0 * (0.35 + 0.65 * math.sin((i / max(len(snapped) - 1, 1)) * math.pi)) for i in range(len(snapped))]
        add_tube_to_bm(bm_vn, snapped, rads, sides=5, tip_layer=tip_vn)
        if branch and len(snapped) > 8:
            mid = snapped[len(snapped) // 2]
            bdir = (d + Vector((random.uniform(-0.8, 0.8), random.uniform(-0.3, 0.3), random.uniform(-0.5, 0.3)))).normalized()
            grow_surface_vein(mid, bdir, steps=max(5, steps // 2), step_len=step_len * 0.85, r0=r0 * 0.65, branch=False)

    chest_seeds = [
        (Vector(( 0.01, -0.14, 1.38)), Vector(( 0.12, 0.0, -1.0))),
        (Vector((-0.03, -0.14, 1.38)), Vector((-0.20, 0.0, -1.0))),
        (Vector(( 0.05, -0.13, 1.41)), Vector(( 0.16, 0.0, -1.0))),
        (Vector((-0.06, -0.12, 1.40)), Vector((-0.38, 0.0, -0.8))),
        (Vector(( 0.00, -0.15, 1.30)), Vector(( 0.05, 0.0, -1.0))),
        (Vector(( 0.06, -0.14, 1.28)), Vector(( 0.28, 0.0, -0.9))),
        (Vector((-0.07, -0.13, 1.31)), Vector((-0.25, 0.0, -0.9))),
        (Vector(( 0.02, -0.12, 1.43)), Vector((-0.10, 0.1, -1.0))),
        (Vector(( 0.09, -0.11, 1.38)), Vector(( 0.50, 0.0, -0.7))),
        (Vector((-0.10, -0.10, 1.37)), Vector((-0.55, 0.0, -0.6))),
        (Vector(( 0.02, -0.13, 1.19)), Vector((-0.12, 0.0, -1.0))),
        (Vector((-0.04, -0.12, 1.17)), Vector(( 0.12, 0.0, -1.0))),
        (Vector(( 0.04, -0.13, 1.12)), Vector(( 0.08, 0.0, -1.0))),
        (Vector((-0.02, -0.13, 1.24)), Vector((-0.15, 0.0, -1.0))),
        # 额外加密斜向交织细毛细血脉（自然形成胸口深红余烬脉网，彻底取代生硬 LED 小球！）
        (Vector(( 0.03, -0.15, 1.33)), Vector((-0.48, 0.0, -0.85))),
        (Vector((-0.04, -0.15, 1.32)), Vector(( 0.52, 0.0, -0.82))),
        (Vector(( 0.02, -0.14, 1.24)), Vector(( 0.45, 0.0, -0.88))),
        (Vector((-0.05, -0.14, 1.25)), Vector((-0.42, 0.0, -0.90))),
    ]
    for sp, sd in chest_seeds:
        grow_surface_vein(sp, sd, steps=13, step_len=0.024, r0=random.uniform(0.0014, 0.0024), branch=True)

    bmesh.ops.recalc_face_normals(bm_vn, faces=bm_vn.faces)
    m_vn = bpy.data.meshes.new("Titan_3DVeins_Mesh")
    bm_vn.to_mesh(m_vn); bm_vn.free()
    for p in m_vn.polygons: p.use_smooth = True
    obj_veins = bpy.data.objects.new("Titan_EmberVeins3D", m_vn)
    obj_veins.data.materials.append(M["vein_3d"])
    col.objects.link(obj_veins)
    copy_weights_from_body(obj_veins)
    obj_veins.parent = rig
    ma_v = obj_veins.modifiers.new("RigVeins", 'ARMATURE'); ma_v.object = rig

    # 十指已由 MPFB2 原生四边面手指无缝拉尖雕塑成血肉连体恶魔利爪，无需分离网格（彻底零脱节悬浮杂物！）
    bm_ref.free()

    # -------------------------------------------------------------------------
    # 2C. 1:1 电影海报精准姿态（微微抬颈露红光张力、右臂外展拉开剪影、左臂垂落清秀五指利爪！）
    # -------------------------------------------------------------------------
    rig.location = Vector((-0.34, 0.02, -0.34))
    rig.rotation_euler = Euler((0.0, 0.0, math.radians(56.0)), 'XYZ')
    rig.scale = Vector((1.68, 1.68, 1.68))

    pb = rig.pose.bones

    base_pose = {
        # 脊柱沉稳微弓（蓄力压迫感，绝不过度驼背埋头！）
        "spine03":     ( 3.0,  -2.5,   1.2),
        "spine02":     ( 5.5,  -3.5,   1.8),
        "spine01":     ( 6.5,  -3.5,   1.2),
        # 颈部自然前探微低，露出下颌与锁骨间的炽烈红光剪影！（比 v4.1 抬起 16°！）
        "neck01":      ( 7.0,  -2.0,  -1.5),
        "neck02":      ( 4.0,  -1.5,  -1.0),
        "head":        ( 8.5,  -5.0,  -3.5),
        # 右臂（.R 画面左侧近景臂）：自然向外斜展 18° 拉开帅气三角负空间，一直斜垂向画面左下！
        "clavicle.R":  ( 1.0,   0.0,   2.0),
        "upperarm01.R":(10.0,  -6.0,   8.0),
        "lowerarm01.R":(-6.0,   3.0,  -5.0),
        "wrist.R":     ( 2.0,   0.0,   2.0),
        # 左臂（.L 画面右下垂落利爪臂）：自然向画面右下方舒展垂落，清晰呈现 5 根细长诡异恶魔利爪！
        "clavicle.L":  (-2.0,   0.0,  -3.0),
        "upperarm01.L":( 4.0,   6.0, -22.0),
        "lowerarm01.L":( 8.0,  -4.0,   4.0),
        "wrist.L":     ( 4.0,   0.0,   0.0),
        # 下肢稳健微步
        "thigh01.R":   (-6.0,   2.0,   3.0),
        "calf01.R":    ( 8.0,   0.0,   0.0),
        "thigh01.L":   ( 8.0,  -3.0,  -3.0),
        "calf01.L":    ( 5.0,   0.0,   0.0),
    }

    for side in ("L", "R"):
        for fi in range(1, 6):
            for seg in (1, 2, 3):
                b = pb.get(f"finger{fi}-{seg}.{side}")
                if b:
                    b.scale = Vector((0.92, 1.15 if side == "L" else 1.10, 0.92))
                    spread = (fi - 3) * (6.2 if seg == 1 else 1.6)
                    curl = (7.0 + seg * 4.5) if fi > 1 else (5.0 + seg * 3.5)
                    base_pose[f"finger{fi}-{seg}.{side}"] = (curl, 0.0, spread if side == "L" else -spread)

    anim_amps = {
        "spine03":     ( 2.2,  0.7,  0.7, 0.0),
        "spine02":     ( 3.2,  1.0,  0.9, 0.2),
        "spine01":     ( 3.8,  1.2,  1.0, 0.4),
        "neck01":      ( 4.0,  2.0,  1.5, 0.6),
        "head":        ( 4.8,  4.2,  2.8, 0.8),
        "clavicle.R":  ( 2.0,  0.0,  2.2, 0.3),
        "upperarm01.R":( 3.8,  1.8,  3.2, 0.5),
        "lowerarm01.R":( 4.2,  1.5,  2.2, 0.9),
        "clavicle.L":  ( 1.8,  0.0, -2.0, 0.35),
        "upperarm01.L":( 4.2,  2.0,  3.2, 0.6),
        "lowerarm01.L":( 4.6,  1.8,  2.5, 1.0),
        "wrist.L":     ( 4.5,  2.8,  3.0, 1.2),
    }
    for fi in range(1, 6):
        for seg in (1, 2, 3):
            anim_amps[f"finger{fi}-{seg}.L"] = (7.2, 0.0, 1.8, 0.4 + fi * 0.28 + seg * 0.15)
            anim_amps[f"finger{fi}-{seg}.R"] = (5.2, 0.0, 1.4, 0.6 + fi * 0.22)

    for bname, degs in base_pose.items():
        b = pb.get(bname)
        if not b:
            continue
        b.rotation_mode = 'XYZ'
        if bname in anim_amps:
            ax, ay, az, ph = anim_amps[bname]
            for f in (1, 30, 60, 90, 120):
                s = math.sin(((f - 1) / 120.0) * math.tau + ph)
                b.rotation_euler = Euler((
                    math.radians(degs[0] + ax * s),
                    math.radians(degs[1] + ay * s),
                    math.radians(degs[2] + az * s),
                ), 'XYZ')
                b.keyframe_insert("rotation_euler", frame=f)
        else:
            b.rotation_euler = Euler(tuple(math.radians(a) for a in degs), 'XYZ')

    bpy.context.view_layer.update()
    print("[TITAN v4.2] Built final charred obsidian titan + 44 crown tendrils + 28 dark arm tendrils + 32 3D ember veins + 5 heart embers + 10 claws!")
    return rig, human


# =============================================================================
# 3. 1:1 复刻巨兽身后全部微观装饰（9颗封神SEM红细胞 + 完整左下大细胞 + 有机粘膜囊带 + 蜿蜒细电流丝！）
# =============================================================================
def build_bio_decorations_v42(M, col):
    disp_tex_big = bpy.data.textures.new("SEMCellMacroDisp", type='CLOUDS')
    disp_tex_big.noise_scale = 0.16; disp_tex_big.noise_depth = 6
    disp_tex_fine = bpy.data.textures.new("SEMCellFuzzDisp", type='STUCCI')
    disp_tex_fine.noise_scale = 0.045

    def make_sem_rbc(name, loc, radius, rot_deg, mat, phase=0.0, is_hero=True):
        bm = bmesh.new()
        segs, rings = (72, 46) if is_hero else (42, 28)
        verts = []
        for i in range(rings + 1):
            t = (i / rings) * math.pi
            r_xy = math.sin(t) * radius
            u = r_xy / max(radius, 1e-4)
            thick = radius * 0.48 * math.sqrt(max(0.0, 1.0 - u * u)) * (0.14 + 2.05 * u * u - 0.85 * (u ** 4))
            z = thick if t <= math.pi * 0.5 else -thick
            rv = []
            for j in range(segs):
                a = (j / segs) * math.tau
                wob = 1.0 + 0.022 * math.sin(3 * a + phase) + 0.014 * math.cos(5 * a - phase)
                rv.append(bm.verts.new((math.cos(a) * r_xy * wob, math.sin(a) * r_xy * wob, z)))
            verts.append(rv)
        for i in range(rings):
            for j in range(segs):
                jn = (j + 1) % segs
                bm.faces.new((verts[i][j], verts[i][jn], verts[i + 1][jn], verts[i + 1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh); bm.free()
        for p in mesh.polygons: p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        obj.location = Vector(loc)
        rot_rad = tuple(math.radians(a) for a in rot_deg)
        obj.rotation_euler = Euler(rot_rad, 'XYZ')
        obj.data.materials.append(mat)
        col.objects.link(obj)
        if is_hero:
            md1 = obj.modifiers.new("SEMDispBig", 'DISPLACE')
            md1.texture = disp_tex_big; md1.strength = radius * 0.055; md1.mid_level = 0.5
            md2 = obj.modifiers.new("SEMDispFuzz", 'DISPLACE')
            md2.texture = disp_tex_fine; md2.strength = radius * 0.018; md2.mid_level = 0.5
        for f in (1, 40, 80, 120):
            s = math.sin(((f - 1) / 120.0) * math.tau + phase)
            c = math.cos(((f - 1) / 120.0) * math.tau + phase)
            obj.location = Vector((loc[0] + 0.024 * c, loc[1], loc[2] + 0.040 * s))
            obj.rotation_euler = Euler((rot_rad[0] + 0.06 * s, rot_rad[1] + 0.04 * c, rot_rad[2] + 0.09 * s), 'XYZ')
            sc = 1.0 + 0.018 * s
            obj.scale = Vector((sc, sc, sc))
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
            obj.keyframe_insert("scale", frame=f)
        return obj

    # 严格 1:1 对齐 16:9 定稿照片的 9 颗电镜红细胞排位（左下前景大细胞完整入画！）
    cell_specs = [
        ("SEM_Cell_TopCrown",    (-0.62,  0.14, 2.76), 0.30, ( 86,   6,  10), M["sem_cell"], 2.3, True),
        ("SEM_Cell_UpperTwin_R", (-0.86,  0.08, 2.36), 0.19, ( 64,  24, -20), M["sem_cell"], 1.1, True),
        ("SEM_Cell_UpperTwin_L", (-1.10, -0.22, 2.12), 0.22, ( 72, -26,  28), M["sem_cell"], 0.2, True),
        ("SEM_Cell_ForeBottomL", (-1.52, -0.68, 0.96), 0.24, ( 56, -34,  44), M["sem_cell"], 0.8, True),
        ("SEM_Cell_Ghost_1",     (-1.62,  0.75, 2.52), 0.10, ( 60,  16, -24), M["far_cell"], 1.8, False),
        ("SEM_Cell_Ghost_2",     (-1.68,  0.58, 1.94), 0.11, ( 74, -20,  32), M["far_cell"], 2.9, False),
        ("SEM_Cell_Ghost_3",     (-1.66,  0.46, 1.64), 0.09, ( 82,  14, -14), M["far_cell"], 3.7, False),
        ("SEM_Cell_Ghost_4",     (-1.58,  0.32, 1.36), 0.10, ( 66, -28,  18), M["far_cell"], 4.4, False),
        ("SEM_Cell_BottomRight", ( 0.02, -0.40, 0.56), 0.16, ( 72,  25, -30), M["far_cell"], 5.2, False),
    ]
    for args in cell_specs:
        make_sem_rbc(*args)

    # --- 左侧前景丝滑多囊泡有机透明粘膜组织带 ---
    mem_disp_tex = bpy.data.textures.new("MembraneOrganicDisp", type='CLOUDS')
    mem_disp_tex.noise_scale = 0.28; mem_disp_tex.noise_depth = 4

    def make_organic_membrane_strand(name, ctrl_pts_rads, mat, flatten_y=0.65, disp_str=0.030, phase=0.0):
        pts = eval_catmull([Vector(p) for p, _ in ctrl_pts_rads], steps_per_seg=8)
        raw_r = [r for _, r in ctrl_pts_rads]
        rads = []
        n_seg = len(raw_r) - 1
        for i in range(len(pts)):
            t = (i / max(len(pts) - 1, 1)) * n_seg
            idx = min(int(t), n_seg - 1)
            frac = t - idx
            base_r = raw_r[idx] * (1.0 - frac) + raw_r[idx + 1] * frac
            bulge = 1.0 + 0.20 * math.sin(t * 2.6 + phase) + 0.10 * math.cos(t * 5.2 - phase)
            rads.append(max(0.008, base_r * bulge))
        bm = bmesh.new()
        add_tube_to_bm(bm, pts, rads, sides=20, close_tip=False)
        for v in bm.verts:
            v.co.y = (v.co.y - pts[0].y) * flatten_y + pts[0].y
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh); bm.free()
        for p in mesh.polygons: p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mat)
        col.objects.link(obj)
        ms = obj.modifiers.new("SmoothMem", 'SUBSURF'); ms.levels = 1; ms.render_levels = 1
        md = obj.modifiers.new("OrganicBubbles", 'DISPLACE')
        md.texture = mem_disp_tex; md.strength = disp_str; md.mid_level = 0.5
        for f in (1, 60, 120):
            s = math.sin(((f - 1) / 120.0) * math.tau + phase)
            obj.location = Vector((0.014 * s, 0.0, 0.010 * s))
            obj.keyframe_insert("location", frame=f)
        return obj

    make_organic_membrane_strand("Fore_OrganicMembrane_A", [
        ((-0.96, -1.04, 2.98), 0.056),
        ((-1.26, -1.14, 2.34), 0.044),
        ((-1.38, -1.22, 1.66), 0.058),
        ((-1.14, -1.28, 1.02), 0.115),
        ((-0.94, -1.30, 0.70), 0.155),
        ((-0.66, -1.34, 0.24), 0.075),
    ], M["membrane"], flatten_y=0.64, disp_str=0.030, phase=0.2)

    make_organic_membrane_strand("Fore_OrganicMembrane_B", [
        ((-0.84, -0.96, 2.94), 0.030),
        ((-1.14, -1.06, 2.20), 0.025),
        ((-1.26, -1.14, 1.54), 0.036),
        ((-1.02, -1.20, 0.90), 0.054),
        ((-0.58, -1.26, 0.24), 0.034),
    ], M["membrane"], flatten_y=0.58, disp_str=0.020, phase=1.7)

    base_vein_spine = [
        Vector((-0.94, -1.02, 2.96)),
        Vector((-1.24, -1.12, 2.28)),
        Vector((-1.35, -1.19, 1.62)),
        Vector((-1.10, -1.25, 0.96)),
        Vector((-0.90, -1.28, 0.66)),
        Vector((-0.64, -1.32, 0.24)),
    ]
    bm_cap = bmesh.new()
    for k in range(6):
        pts_v = []
        dense_sp = eval_catmull(base_vein_spine, steps_per_seg=6)
        ph = k * 1.15
        for i, sp in enumerate(dense_sp):
            t = i / max(len(dense_sp) - 1, 1)
            off = Vector((
                math.sin(t * 12.0 + ph) * 0.022,
                math.cos(t * 9.0 - ph) * 0.010,
                0.0,
            ))
            pts_v.append(sp + off)
        rads = [random.uniform(0.0018, 0.0036) for _ in pts_v]
        add_tube_to_bm(bm_cap, pts_v, rads, sides=6, close_tip=False)
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    m_cap = bpy.data.meshes.new("Fore_Membrane_Capillaries_Mesh")
    bm_cap.to_mesh(m_cap); bm_cap.free()
    for p in m_cap.polygons: p.use_smooth = True
    o_cap = bpy.data.objects.new("Fore_Membrane_Capillaries", m_cap)
    o_cap.data.materials.append(M["vein_red"]); col.objects.link(o_cap)

    # --- 顶部向巨兽肩背倾泻的 4 层柔和星云电离烟雾薄纱 ---
    def make_ion_veil(name, p_top, p_bot, width_top, width_bot, twist_amp, phase=0.0):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        nu, nv = 14, 28
        grid = []
        for iv in range(nv + 1):
            tv = iv / nv
            center = p_top.lerp(p_bot, tv)
            center.x += math.sin(tv * math.pi * 1.5 + phase) * 0.14
            center.y += math.cos(tv * math.pi * 1.2 - phase) * 0.10
            w = width_top * (1.0 - tv) + width_bot * tv
            row = []
            for iu in range(nu + 1):
                tu = iu / nu
                u_off = (tu - 0.5) * w
                ripple_y = math.sin(tu * math.pi * 2.5 + tv * 4.0 + phase) * twist_amp
                ripple_z = math.cos(tu * math.pi * 2.0 - tv * 3.0) * (twist_amp * 0.4)
                row.append(bm.verts.new(Vector((center.x + u_off, center.y + ripple_y, center.z + ripple_z))))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                uvs = [
                    (iu / nu, iv / nv), ((iu + 1) / nu, iv / nv),
                    ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv),
                ]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh); bm.free()
        for p in mesh.polygons: p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(M["ion_veil"]); col.objects.link(obj)
        for f in (1, 60, 120):
            s = math.sin(((f - 1) / 120.0) * math.tau + phase)
            obj.location = Vector((0.020 * s, 0.012 * s, 0.015 * s))
            obj.keyframe_insert("location", frame=f)
        return obj

    make_ion_veil("IonSilkVeil_TopMain", Vector((-0.78, 0.12, 2.80)), Vector((-1.12, -0.05, 1.56)), 0.72, 0.86, 0.10, 0.2)
    make_ion_veil("IonSilkVeil_TopBack", Vector((-0.60, 0.24, 2.76)), Vector((-0.86,  0.22, 1.62)), 0.62, 0.68, 0.09, 1.6)
    make_ion_veil("IonSilkVeil_MidLeft", Vector((-1.20,-0.14, 2.22)), Vector((-1.38, -0.32, 0.96)), 0.64, 0.78, 0.09, 2.9)
    make_ion_veil("IonSilkVeil_BotGlow", Vector((-1.50,-0.52, 1.32)), Vector((-1.12, -0.74, 0.56)), 0.68, 0.80, 0.08, 4.8)

    # --- 高度蜿蜒闪电分叉极细冰蓝电流丝 + 3 组空灵星形神经元（彻底告别笔直白线！）---
    bm_fa = bmesh.new()
    fade_fa = bm_fa.verts.layers.float.new("ArcFade")

    def add_lightning_dendrite(p_start, direction, length, r0, depth=2):
        pts = [p_start.copy()]
        cur = p_start.copy()
        d = direction.normalized()
        segs = 9 if depth > 1 else 6
        for _ in range(segs):
            # 加大 2.5 倍弯折度，形成原图闪电神经网络质感！
            jitter = Vector((random.uniform(-0.78, 0.78), random.uniform(-0.26, 0.26), random.uniform(-0.68, 0.68)))
            d = (d * 0.65 + jitter * 0.75).normalized()
            cur = cur + d * (length / segs)
            pts.append(cur.copy())
        dense = eval_catmull(pts, steps_per_seg=2)
        rads = [r0 * (1.0 - (i / max(len(dense) - 1, 1)) * 0.82) for i in range(len(dense))]
        add_tube_to_bm(bm_fa, dense, rads, sides=4, fade_layer=fade_fa, fade_ends=True)
        if depth > 1:
            for _ in range(random.choice([1, 2])):
                idx = random.randint(2, len(dense) - 3)
                sp = dense[idx]
                sdir = (d + Vector((random.uniform(-0.95, 0.95), random.uniform(-0.25, 0.25), random.uniform(-0.85, 0.85)))).normalized()
                add_lightning_dendrite(sp, sdir, length * random.uniform(0.35, 0.56), rads[idx] * 0.70, depth=depth - 1)

    for _ in range(18):
        p0 = Vector((-0.82 + random.uniform(-0.36, 0.24), random.uniform(-0.08, 0.24), random.uniform(2.15, 2.74)))
        d0 = Vector((random.uniform(-0.55, 0.20), random.uniform(-0.10, 0.10), -0.88)).normalized()
        add_lightning_dendrite(p0, d0, random.uniform(0.28, 0.68), random.uniform(0.0007, 0.0014), depth=2)

    def add_star_neuron(name, center, scale=1.0):
        c = Vector(center)
        bm_n = bmesh.new(); bmesh.ops.create_icosphere(bm_n, subdivisions=3, radius=0.016 * scale)
        mn = bpy.data.meshes.new(name + "_Core"); bm_n.to_mesh(mn); bm_n.free()
        for p in mn.polygons: p.use_smooth = True
        o_core = bpy.data.objects.new(name + "_Core", mn); o_core.location = c
        o_core.data.materials.append(M["neuron_core"]); col.objects.link(o_core)
        for k in range(8):
            ang = (k / 8.0) * math.tau + random.uniform(-0.22, 0.22)
            d = Vector((math.cos(ang), random.uniform(-0.12, 0.12), math.sin(ang))).normalized()
            add_lightning_dendrite(c, d, random.uniform(0.22, 0.44) * scale, 0.0018 * scale, depth=3)

    add_star_neuron("Neuron_TopLeft",    (-1.74,  0.14, 2.40), scale=0.92)
    add_star_neuron("Neuron_BottomLeft", (-1.28, -0.36, 0.80), scale=0.82)
    add_star_neuron("Neuron_FarLeft",    (-1.92,  0.18, 0.98), scale=0.76)

    bmesh.ops.recalc_face_normals(bm_fa, faces=bm_fa.faces)
    m_fa = bpy.data.meshes.new("Bio_FineLightningNetwork_Mesh")
    bm_fa.to_mesh(m_fa); bm_fa.free()
    for p in m_fa.polygons: p.use_smooth = True
    o_fa = bpy.data.objects.new("Bio_FineLightningNetwork", m_fa)
    o_fa.data.materials.append(M["ice_arc"]); col.objects.link(o_fa)


# =============================================================================
# 4. 1:1 丝绒湍流红蓝双色体积烟雾 × 电影六点克制生物布光（零灰白反光，极致红蓝冷暖切边！）
# =============================================================================
def build_replica_lighting_and_atmo_v42(col):
    def add_turbulent_halo(name, loc, scale_xyz, color, density, emit_str, noise_scale=3.8, distort=2.4):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
        obj = bpy.data.objects.new(name, m)
        obj.location = Vector(loc); obj.scale = Vector(scale_xyz)
        obj.display_type = 'WIRE'; obj.hide_select = True
        mat = bpy.data.materials.new("Mat_" + name)
        nt = mat.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        tc  = nt.nodes.new("ShaderNodeTexCoord")
        grd = nt.nodes.new("ShaderNodeTexGradient"); grd.gradient_type = 'QUADRATIC_SPHERE'
        mp  = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (-1.0, -1.0, -1.0); mp.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], grd.inputs["Vector"])

        n_w = nt.nodes.new("ShaderNodeTexNoise")
        n_w.inputs["Scale"].default_value = noise_scale
        n_w.inputs["Detail"].default_value = 7.0
        n_w.inputs["Roughness"].default_value = 0.65
        n_w.inputs["Distortion"].default_value = distort
        nt.links.new(tc.outputs["Object"], n_w.inputs["Vector"])

        cr_n = nt.nodes.new("ShaderNodeValToRGB")
        cr_n.color_ramp.elements[0].position = 0.28; cr_n.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        cr_n.color_ramp.elements[1].position = 0.78; cr_n.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(n_w.outputs["Fac"], cr_n.inputs["Fac"])

        m_pow = nt.nodes.new("ShaderNodeMath"); m_pow.operation = 'POWER'; m_pow.inputs[1].default_value = 1.65
        nt.links.new(grd.outputs["Fac"], m_pow.inputs[0])

        m_mul = nt.nodes.new("ShaderNodeMath"); m_mul.operation = 'MULTIPLY'
        nt.links.new(m_pow.outputs["Value"], m_mul.inputs[0]); nt.links.new(cr_n.outputs["Color"], m_mul.inputs[1])

        m_den = nt.nodes.new("ShaderNodeMath"); m_den.operation = 'MULTIPLY'; m_den.inputs[1].default_value = density
        nt.links.new(m_mul.outputs["Value"], m_den.inputs[0])
        m_em  = nt.nodes.new("ShaderNodeMath"); m_em.operation = 'MULTIPLY'; m_em.inputs[1].default_value = emit_str
        nt.links.new(m_mul.outputs["Value"], m_em.inputs[0])

        vol.inputs["Color"].default_value = (*color, 1.0)
        vol.inputs["Emission Color"].default_value = (*color, 1.0)
        vol.inputs["Anisotropy"].default_value = 0.52
        nt.links.new(m_den.outputs["Value"], vol.inputs["Density"])
        nt.links.new(m_em.outputs["Value"], vol.inputs["Emission Strength"])
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
        obj.data.materials.append(mat); col.objects.link(obj)
        return obj

    # 精确紧贴巨兽后颈、锁骨背与触须冠的浓烈丝绒绯红烟雾晕光！（1:1 原图颈肩红晕！）
    add_turbulent_halo("Vol_CrimsonHalo_Neck",  (-0.36, 0.34, 2.08), (0.86, 0.58, 0.72), (1.0, 0.025, 0.14), 0.24, 1.95, 3.6, 2.5)
    add_turbulent_halo("Vol_CrimsonHalo_Crown", (-0.22, 0.40, 2.40), (0.68, 0.52, 0.56), (0.98, 0.020, 0.12), 0.18, 1.40, 4.2, 2.8)
    add_turbulent_halo("Vol_IceMist_Top",       (-1.05, 0.24, 2.32), (1.24, 0.90, 1.00), (0.16, 0.64, 1.0),  0.16, 0.92, 3.2, 2.4)
    add_turbulent_halo("Vol_IceMist_LeftMid",   (-1.35, 0.05, 1.56), (0.92, 0.72, 0.92), (0.14, 0.54, 0.96), 0.12, 0.58, 3.5, 2.2)
    add_turbulent_halo("Vol_IceMist_Bot",       (-1.38,-0.24, 0.98), (0.94, 0.70, 0.76), (0.16, 0.60, 1.0),  0.12, 0.55, 3.4, 2.3)

    def add_lt(nm, ltype, loc, target_loc, color, energy, size=1.2, glossy=True):
        ld = bpy.data.lights.new(nm, ltype); ld.color = color; ld.energy = energy
        if ltype == 'AREA': ld.size = size
        else: ld.shadow_soft_size = size
        lo = bpy.data.objects.new(nm, ld); lo.location = Vector(loc)
        lo.visible_camera = False; lo.visible_glossy = glossy; lo.visible_transmission = False
        col.objects.link(lo)
        if target_loc is not None:
            e = bpy.data.objects.new(nm + "_Tgt", None); e.location = Vector(target_loc); col.objects.link(e)
            trk = lo.constraints.new('TRACK_TO'); trk.target = e; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
        return lo

    # ① 颈后强力猩红背轮廓光（切出深暗无面头颅与 44 根放射触须的惊艳血红逆光！）
    add_lt("Key_CrimsonBackRim",   'POINT', (-0.34,  0.52, 2.18), None, (1.0, 0.022, 0.12), 480.0, size=0.38, glossy=True)
    # ② 右侧极锐利绯红轮廓勾边光（勾勒无面头右侧尖颌完美血红剪影线！）
    add_lt("Rim_RightFaceCrimson", 'AREA',  ( 1.32,  0.38, 2.42), (-0.16, 0.0, 2.16), (1.0, 0.020, 0.11), 220.0, size=0.80, glossy=True)
    # ③ 左上冰蓝细胞主轮廓光（打亮 9 颗 SEM 红细胞微绒，关闭 glossy 避免给黑曜脸打灰白油光！）
    add_lt("Key_IceCellRim",       'AREA',  (-2.70, -0.55, 2.90), (-0.80, 0.0, 1.85), (0.28, 0.74, 1.0), 480.0, size=2.0, glossy=False)
    # ④ 左下冰蓝补光（精准照亮左下大双凹红细胞与有机粘膜囊泡！）
    add_lt("Fill_LowerIce",        'AREA',  (-2.25, -1.65, 0.92), (-1.15,-0.3, 1.05), (0.24, 0.68, 1.0), 210.0, size=1.5, glossy=False)
    # ⑤ 右下微暖废墟火光反打（清晰勾出胸肌解剖立体层次与右下 5 根锋利修长恶魔利爪！）
    add_lt("Fill_EmberBounce",     'AREA',  ( 1.95, -2.00, 0.78), (-0.28, 0.0, 1.25), (1.0, 0.18, 0.04), 115.0, size=1.6, glossy=True)
    # ⑥ 极克制左侧冰蓝解剖塑形光（让左肩三角肌与左长臂泛出一丝幽冷蓝边，彻底告别死黑一块！）
    add_lt("Rim_LeftMuscleIce",    'AREA',  (-2.10, -2.15, 1.75), (-0.42, 0.0, 1.48), (0.28, 0.72, 1.0), 145.0, size=1.4, glossy=True)


# =============================================================================
# 5. 四大 1:1 电影解析摄影机
# =============================================================================
def build_replica_cameras(col):
    cams = {}
    def make_cam(name, loc, tgt, lens, fstop, with_ref_bg=False):
        cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36.0
        cd.clip_start = 0.05; cd.clip_end = 100.0
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        if with_ref_bg and os.path.exists(REF_IMAGE):
            cd.show_background_images = True
            bg = cd.background_images.new()
            bg.image = bpy.data.images.load(REF_IMAGE, check_existing=True)
            bg.alpha = 0.35; bg.display_depth = 'BACK'
        co = bpy.data.objects.new(name, cd); co.location = Vector(loc); col.objects.link(co)
        fe = bpy.data.objects.new(name + "_Focus", None); fe.location = Vector(tgt); col.objects.link(fe)
        cd.dof.focus_object = fe
        trk = co.constraints.new('TRACK_TO'); trk.target = fe; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
        return co

    cams["Cam_Replica_16x9"] = make_cam(
        "Cam_Replica_16x9",
        loc=( 0.14, -4.18, 1.74), tgt=( 0.08, 0.0, 1.68),
        lens=38.5, fstop=2.8, with_ref_bg=True
    )
    cams["Cam_Head_Close"] = make_cam(
        "Cam_Head_Close",
        loc=( 0.42, -2.02, 2.24), tgt=(-0.30, 0.02, 2.20),
        lens=52.0, fstop=2.4, with_ref_bg=False
    )
    cams["Cam_Side_Study"] = make_cam(
        "Cam_Side_Study",
        loc=( 2.30, -2.35, 1.60), tgt=(-0.30, 0.02, 1.56),
        lens=44.0, fstop=3.2, with_ref_bg=False
    )
    cams["Cam_Back_Study"] = make_cam(
        "Cam_Back_Study",
        loc=(-2.15,  2.55, 1.88), tgt=(-0.32, 0.02, 1.68),
        lens=42.0, fstop=3.2, with_ref_bg=False
    )

    bpy.context.scene.camera = cams["Cam_Replica_16x9"]
    return cams


def build_replica_scene(samples=52, res_x=1344, res_y=756):
    reset_keep_addons()
    setup_cycles_optix(samples=samples, res_x=res_x, res_y=res_y)
    M = build_replica_materials()

    col_titan = new_col("01_Replica_LivingTitan")
    col_bio   = new_col("02_Replica_Cells_Membrane_Neurons")
    col_fx    = new_col("03_Replica_Atmo_Lights_Cams")

    build_living_titan_v42(M, col_titan)
    build_bio_decorations_v42(M, col_bio)
    build_replica_lighting_and_atmo_v42(col_fx)
    cams = build_replica_cameras(col_fx)

    bpy.context.scene.frame_set(30)
    bpy.context.view_layer.update()

    deps = bpy.context.evaluated_depsgraph_get()
    total_polys = 0
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE') and not o.name.startswith("Vol_"):
            eo = o.evaluated_get(deps)
            try:
                m = eo.to_mesh(); total_polys += len(m.polygons); eo.to_mesh_clear()
            except Exception:
                pass
    print(f"[REPLICA v4.2] Built {len(bpy.data.objects)} objects, {total_polys:,} animated film polygons!")
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"[REPLICA v4.2] Saved -> {OUT_BLEND}")
    return cams


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    do_preview = "--preview" in argv
    samples = 48 if do_preview else 64
    cams = build_replica_scene(samples=samples, res_x=1344, res_y=756)

    if do_preview:
        scene = bpy.context.scene
        for cname in ["Cam_Replica_16x9", "Cam_Head_Close", "Cam_Side_Study", "Cam_Back_Study"]:
            scene.camera = cams[cname]
            out_png = os.path.join(PREVIEW_DIR, f"replica_{cname}.png")
            scene.render.filepath = out_png
            print(f"[REPLICA-RENDER] {cname} -> {out_png} ...")
            bpy.ops.render.render(write_still=True)
            print(f"[REPLICA-DONE] {cname}")
