# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》Blender 5.2 全 3D 连续世界建模脚本
拆解参考图四大核心 3D 元素 + 贫民区/富人区可穿梭内部实景：
  1. 左后上空：5 颗 Evans-Fung 精确双凹红细胞 + 16 条发光生物电神经膜丝
  2. 视觉中心偏左：18.5m 分关节可动猩红母体巨兽（18 根独立摆动珊瑚触须 + 双臂利爪撕裂贫民区 + 发光血管网）
  3. 右下方：断裂高架桥、红砖棚户废墟 + 可穿梭 3D 贫民区实景街巷（老旧居民楼、S2A 便利店、3 只可动 3D 游荡尸）
  4. 右上方大后方：汉江倒影、江南摩天楼、南山塔 + 可穿梭 3D 门生黑金双旋楼梯宴会大厅（120 根水晶吊灯、3D 门生徽标、16 人载歌载舞舞池、防弹车/气象车、二层黑金领袖）
"""

import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler

random.seed(20261217)

OUT_BLEND = r"E:\Desktop\雨烬网站\blender\yujin_world_v2.blend"
OUT_GLB   = r"E:\Desktop\雨烬网站\assets\models\yujin_world_v2.glb"


# =============================================================================
# 0. 工具与 PBR 材质工厂（兼容 Blender 5.2）
# =============================================================================
def reset_scene():
    # 安全清空当前场景（不调用 read_factory_settings，避免卸载实时 MCP 插件）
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
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    if not scene.world:
        scene.world = bpy.data.worlds.new("YujinWorld")
    world = scene.world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.012, 0.018, 0.032, 1.0)
        bg.inputs[1].default_value = 0.4


def make_mat(name, color=(0.5, 0.5, 0.5), metallic=0.0, roughness=0.5,
             emission=None, emission_strength=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        if alpha < 0.999:
            bsdf.inputs["Alpha"].default_value = alpha
            mat.blend_method = 'BLEND' if hasattr(mat, 'blend_method') else None
    return mat


def new_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, col=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, 'XYZ')
    if col:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def set_smooth(mesh, smooth=True):
    for p in mesh.polygons:
        p.use_smooth = smooth


def finish_bmesh(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, 'XYZ')
    if mat:
        obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent:
        obj.parent = parent
    return obj


def add_box(bm, center, size, rot_euler=(0, 0, 0)):
    sx, sy, sz = size
    m_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
    m_rot = Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    m_trans = Matrix.Translation(Vector(center))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m_trans @ m_rot @ m_scale)


def add_tube_along_points(bm, pts, radii, segs=10, cap_start=True, cap_end=True, noise_amp=0.0):
    """沿 3D 空间点列扫掠有机平滑管状几何，用于触须、肢体、血管、楼梯扶手与生物膜丝"""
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
            n = (prev_n - t * prev_n.dot(t))
            if n.length < 1e-5:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                n = t.cross(ref).normalized()
            else:
                n.normalize()
        prev_n = n
        b = t.cross(n).normalized()

        r = radii[i]
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            rr = r
            if noise_amp > 0.0:
                rr *= (1.0 + noise_amp * math.sin(ang * 3.0 + i * 1.1) * math.cos(i * 0.7 - ang * 2.0))
            pos = p + (n * math.cos(ang) + b * math.sin(ang)) * rr
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            try:
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            except ValueError:
                pass

    if cap_start and len(rings[0]) >= 3:
        try:
            bm.faces.new(list(reversed(rings[0])))
        except ValueError:
            pass
    if cap_end and len(rings[-1]) >= 3:
        try:
            bm.faces.new(rings[-1])
        except ValueError:
            pass


def catmull_sample(ctrl_pts, steps_per_seg=4):
    pts = [Vector(p) for p in ctrl_pts]
    if len(pts) < 2:
        return pts
    ext = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(steps_per_seg):
            t = k / float(steps_per_seg)
            t2 = t * t
            t3 = t2 * t
            p = 0.5 * (
                (2.0 * p1) +
                (-p0 + p2) * t +
                (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 +
                (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(p)
    out.append(pts[-1])
    return out


# =============================================================================
# 1. 全局 PBR 材质库
# =============================================================================
def create_materials():
    M = {}
    # 细胞与电弧
    M['cell_outer']   = make_mat("Cell_Mat_IceBlue",    color=(0.24, 0.66, 0.98), metallic=0.05, roughness=0.22, emission=(0.30, 0.72, 1.00), emission_strength=1.1)
    M['cell_tendril'] = make_mat("Cell_Mat_Tendril",    color=(0.45, 0.84, 1.00), metallic=0.0,  roughness=0.20, emission=(0.35, 0.80, 1.00), emission_strength=2.2)

    # 猩红母体巨兽（炭黑烧焦角质 + 内部高能猩红裂隙血脉）
    M['monster_flesh'] = make_mat("Monster_Mat_Flesh",  color=(0.025, 0.014, 0.020), metallic=0.12, roughness=0.46, emission=(0.14, 0.01, 0.02), emission_strength=0.10)
    M['monster_vein']  = make_mat("Monster_Mat_Vein",   color=(0.95, 0.06, 0.12), metallic=0.04, roughness=0.20, emission=(1.00, 0.07, 0.15), emission_strength=3.6)
    M['monster_claw']  = make_mat("Monster_Mat_Claw",   color=(0.07, 0.02, 0.03), metallic=0.42, roughness=0.24, emission=(0.95, 0.10, 0.14), emission_strength=1.9)

    # 贫民区材质（压暗克制，细节由高清程序化 PBR 纹理驱动，杜绝泛白！）
    M['asphalt_wet']   = make_mat("Slum_Mat_AsphaltWet", color=(0.045, 0.052, 0.065), metallic=0.10, roughness=0.16)
    M['concrete_dark'] = make_mat("Slum_Mat_Concrete",   color=(0.13, 0.14, 0.16),   metallic=0.02, roughness=0.80)
    M['brick_slum']    = make_mat("Slum_Mat_Brick",      color=(0.18, 0.10, 0.088),  metallic=0.0,  roughness=0.86)
    M['roof_green']    = make_mat("Slum_Mat_RoofGreen",  color=(0.06, 0.15, 0.11),   metallic=0.04, roughness=0.52)
    M['rust_metal']    = make_mat("Slum_Mat_RustMetal",  color=(0.12, 0.11, 0.10),   metallic=0.65, roughness=0.56)
    M['shutter_steel'] = make_mat("Slum_Mat_Shutter",    color=(0.18, 0.21, 0.26),   metallic=0.76, roughness=0.36)
    M['win_cyan']      = make_mat("Slum_Mat_WinCyan",    color=(0.30, 0.78, 1.00),   metallic=0.0,  roughness=0.18, emission=(0.24, 0.72, 0.98), emission_strength=1.35)
    M['win_amber_dim'] = make_mat("Slum_Mat_WinAmber",   color=(0.92, 0.58, 0.24),   metallic=0.0,  roughness=0.22, emission=(0.95, 0.54, 0.18), emission_strength=1.05)
    M['store_sign']    = make_mat("Slum_Mat_S2ASign",    color=(0.12, 0.56, 0.95),   metallic=0.0,  roughness=0.14, emission=(0.18, 0.62, 0.95), emission_strength=1.6)
    M['store_inside']  = make_mat("Slum_Mat_StoreGlow",  color=(0.76, 0.90, 0.98),   metallic=0.0,  roughness=0.22, emission=(0.68, 0.86, 0.98), emission_strength=1.05)
    M['fire_ember']    = make_mat("Slum_Mat_FireEmber",  color=(1.00, 0.28, 0.04),   metallic=0.0,  roughness=0.25, emission=(1.00, 0.30, 0.05), emission_strength=4.2)
    M['claw_scar']     = make_mat("Slum_Mat_ClawScar",   color=(1.00, 0.08, 0.10),   metallic=0.0,  roughness=0.20, emission=(1.00, 0.12, 0.12), emission_strength=4.0)

    # 游荡尸材质
    M['zombie_skin']   = make_mat("Zombie_Mat_Skin",     color=(0.13, 0.16, 0.18),   metallic=0.14, roughness=0.52)
    M['zombie_crystal']= make_mat("Zombie_Mat_Crystal",  color=(0.45, 0.78, 1.00),   metallic=0.68, roughness=0.14, emission=(0.35, 0.78, 1.00), emission_strength=2.2)
    M['zombie_eye']    = make_mat("Zombie_Mat_Eye",      color=(0.95, 0.98, 1.00),   metallic=0.0,  roughness=0.10, emission=(0.82, 0.94, 1.00), emission_strength=3.8)

    # 汉江与富人区材质（黑金高级感，严控自发光上限防白糊！）
    M['han_water']     = make_mat("Rich_Mat_HanWater",   color=(0.015, 0.024, 0.042), metallic=0.12, roughness=0.06)
    M['hill_dark']     = make_mat("Rich_Mat_HillDark",   color=(0.024, 0.032, 0.038), metallic=0.0,  roughness=0.92)
    M['tower_glass']   = make_mat("Rich_Mat_TowerGlass", color=(0.055, 0.085, 0.135), metallic=0.72, roughness=0.18)
    M['tower_lit_gold']= make_mat("Rich_Mat_TowerGold",  color=(0.98, 0.76, 0.38),    metallic=0.15, roughness=0.22, emission=(0.96, 0.72, 0.32), emission_strength=1.15)
    M['tower_lit_cool']= make_mat("Rich_Mat_TowerCool",  color=(0.56, 0.80, 0.98),    metallic=0.15, roughness=0.22, emission=(0.48, 0.74, 0.96), emission_strength=1.05)
    M['marble_black']  = make_mat("Rich_Mat_MarbleBlack",color=(0.028, 0.026, 0.032), metallic=0.22, roughness=0.09)
    M['marble_wall']   = make_mat("Rich_Mat_MarbleWall", color=(0.045, 0.042, 0.048), metallic=0.18, roughness=0.24)
    M['gold_brushed']  = make_mat("Rich_Mat_GoldBrushed",color=(0.88, 0.68, 0.30),    metallic=0.95, roughness=0.20, emission=(0.82, 0.58, 0.22), emission_strength=0.35)
    M['gold_led']      = make_mat("Rich_Mat_GoldLED",    color=(1.00, 0.80, 0.42),    metallic=0.15, roughness=0.16, emission=(0.98, 0.74, 0.32), emission_strength=1.75)
    M['crystal_drop']  = make_mat("Rich_Mat_CrystalDrop",color=(1.00, 0.88, 0.64),    metallic=0.35, roughness=0.08, emission=(0.98, 0.76, 0.38), emission_strength=1.90)
    M['glass_clear']   = make_mat("Rich_Mat_GlassClear", color=(0.75, 0.88, 1.00),    metallic=0.10, roughness=0.04, alpha=0.08)
    M['party_beam']    = make_mat("Rich_Mat_PartyBeam",  color=(1.00, 0.80, 0.42),    metallic=0.0,  roughness=0.20, emission=(1.00, 0.76, 0.34), emission_strength=1.8, alpha=0.14)
    M['car_paint']     = make_mat("Rich_Mat_CarPaint",   color=(0.024, 0.028, 0.036), metallic=0.88, roughness=0.10)
    M['car_headlight'] = make_mat("Rich_Mat_CarLight",   color=(1.00, 0.94, 0.82),    metallic=0.0,  roughness=0.10, emission=(1.00, 0.90, 0.72), emission_strength=2.2)
    M['car_taillight'] = make_mat("Rich_Mat_CarTail",    color=(1.00, 0.12, 0.10),    metallic=0.0,  roughness=0.10, emission=(1.00, 0.10, 0.08), emission_strength=2.2)

    # 舞池权贵与反派材质
    M['suit_velvet']   = make_mat("Guest_Mat_Suit",      color=(0.035, 0.035, 0.045), metallic=0.14, roughness=0.48)
    M['gown_crimson']  = make_mat("Guest_Mat_GownRed",   color=(0.52, 0.045, 0.10),   metallic=0.26, roughness=0.30, emission=(0.38, 0.025, 0.06), emission_strength=0.22)
    M['gown_navy']     = make_mat("Guest_Mat_GownNavy",  color=(0.07, 0.11, 0.30),    metallic=0.28, roughness=0.28)
    M['gown_champagne']= make_mat("Guest_Mat_GownGold",  color=(0.78, 0.62, 0.34),    metallic=0.52, roughness=0.24, emission=(0.55, 0.40, 0.16), emission_strength=0.20)
    M['mask_gold']     = make_mat("Guest_Mat_MaskGold",  color=(0.94, 0.74, 0.34),    metallic=0.95, roughness=0.18, emission=(0.92, 0.68, 0.24), emission_strength=0.85)
    M['skin_pale']     = make_mat("Guest_Mat_Skin",      color=(0.74, 0.62, 0.55),    metallic=0.0,  roughness=0.55)
    return M


# =============================================================================
# 2. 模块 A：左后上空 · 5 颗高精度 Evans-Fung 双凹红细胞 + 16 条发光生物电膜丝
# =============================================================================
def build_biconcave_rbc(name, radius, loc, rot, mat, col, parent):
    """精确 Evans-Fung 双凹红细胞三维曲面 + 有机细胞膜微凹凸"""
    bm = bmesh.new()
    n_u = 36   # 周向细分
    n_v = 22   # 从上中心 -> 外缘 -> 下中心
    rings = []

    top_z = radius * 0.5 * 0.207
    v_top = bm.verts.new(Vector((0, 0, top_z)))
    v_bot = bm.verts.new(Vector((0, 0, -top_z)))

    for iv in range(1, n_v):
        # theta from 0 (top center) to pi (bottom center)
        th = math.pi * iv / float(n_v)
        # r_norm goes 0 -> 1 -> 0
        r_norm = math.sin(th)
        r2 = r_norm * r_norm
        r4 = r2 * r2
        # Evans-Fung exact biconcave thickness equation
        half_z = 0.5 * math.sqrt(max(0.0, 1.0 - r2)) * (0.207 + 2.003 * r2 - 1.123 * r4)
        z_sign = 1.0 if th <= math.pi * 0.5 else -1.0
        z_base = z_sign * half_z * radius * 1.18
        r_base = r_norm * radius

        ring = []
        for iu in range(n_u):
            phi = 2.0 * math.pi * iu / float(n_u)
            # Subtle biological cellular membrane micro-undulation
            bump = 1.0 + 0.032 * math.sin(phi * 5.0 + th * 4.0) * math.cos(phi * 3.0 - th * 6.0)
            x = r_base * math.cos(phi) * bump
            y = r_base * math.sin(phi) * bump
            z = z_base * (1.0 + 0.04 * math.sin(phi * 7.0 + r_norm * 5.0))
            ring.append(bm.verts.new(Vector((x, y, z))))
        rings.append(ring)

    # Top cap fan
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        bm.faces.new((v_top, rings[0][iu], rings[0][iun]))
    # Body quads
    for ir in range(len(rings) - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
    # Bottom cap fan
    last = rings[-1]
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        bm.faces.new((v_bot, last[iun], last[iu]))

    return finish_bmesh(name, bm, mat, col, loc=loc, rot=rot, parent=parent, smooth=True)


def build_cells_and_tendrils(M, col):
    root = make_empty("Cells_Group", loc=(0, 0, 0), col=col)

    # 精确呼应参考图左上角：巨型冰蓝发光双凹红细胞群悬浮在怪物左后上方
    cell_specs = [
        ("Cell_RBC_01", 3.4, (-11.8,  2.5, 16.2), (0.68,  0.52, -0.35)),  # 左中最大主细胞
        ("Cell_RBC_02", 2.8, ( -8.2,  5.5, 19.6), (0.95, -0.45,  0.42)),  # 左上偏中双凹大细胞
        ("Cell_RBC_03", 3.6, ( -5.2,  8.5, 23.2), (1.12,  0.22, -0.25)),  # 顶部半入画巨型母体细胞
        ("Cell_RBC_04", 2.0, (-13.6,  8.0, 11.4), (0.42,  0.88,  0.28)),  # 左下远景漂浮细胞
        ("Cell_RBC_05", 1.7, ( -2.8, 10.5, 20.8), (0.78, -0.62,  0.70)),  # 怪物头后方辅助细胞
    ]
    for nm, rad, loc, rot in cell_specs:
        build_biconcave_rbc(nm, rad, loc, rot, M['cell_outer'], col, root)

    # 16 根发光冰蓝生物电膜丝（连接红细胞到怪物脊背与左肩）
    bm_t = bmesh.new()
    anchor_cells = [Vector(c[2]) for c in cell_specs]
    monster_targets = [
        Vector((-4.8, -0.8, 14.5)),
        Vector((-5.2, -0.4, 12.6)),
        Vector((-4.2,  0.2, 11.2)),
        Vector((-6.0, -1.2, 10.0)),
        Vector((-3.6, -0.5, 16.0)),
        Vector((-5.8, -1.8,  8.2)),
        Vector((-2.6,  0.4, 13.8)),
        Vector((-6.8, -1.4,  6.5)),
    ]
    for idx in range(16):
        c_pos = anchor_cells[idx % len(anchor_cells)]
        t_pos = monster_targets[idx % len(monster_targets)]
        mid1 = c_pos.lerp(t_pos, 0.33) + Vector((math.sin(idx * 1.7) * 1.4, math.cos(idx * 1.3) * 1.1, math.sin(idx * 2.1) * 1.2))
        mid2 = c_pos.lerp(t_pos, 0.68) + Vector((math.cos(idx * 2.3) * 1.1, math.sin(idx * 1.9) * 0.9, -0.6 + math.cos(idx) * 0.8))
        pts = catmull_sample([c_pos, mid1, mid2, t_pos], steps_per_seg=6)
        rads = [0.055 + 0.045 * math.sin(math.pi * k / (len(pts) - 1)) * (0.7 + 0.3 * math.sin(k * 0.8 + idx)) for k in range(len(pts))]
        add_tube_along_points(bm_t, pts, rads, segs=7, noise_amp=0.18)

    # 前景左下侧缠绕生物膜丝（呼应参考图左下前景景深感）
    for idx in range(4):
        p0 = Vector((-12.5 + idx * 0.8, -13.5, 1.5 + idx * 1.2))
        p1 = Vector((-9.8 + idx * 0.5,  -11.0, 5.2 + idx * 1.4))
        p2 = Vector((-11.2 + idx * 0.4, -10.5, 9.8 + idx * 1.1))
        pts = catmull_sample([p0, p1, p2], steps_per_seg=6)
        rads = [0.10 - 0.05 * (k / len(pts)) for k in range(len(pts))]
        add_tube_along_points(bm_t, pts, rads, segs=7, noise_amp=0.22)

    finish_bmesh("Cell_BioElectric_Tendrils", bm_t, M['cell_tendril'], col, parent=root, smooth=True)
    return root


# =============================================================================
# 3. 模块 B：视觉中心偏左 · 18.5m 活灵活现猩红母体巨兽（分关节可动 + 18 根触须 + 撕裂利爪）
# =============================================================================
def build_crimson_monster(M, col):
    root = make_empty("Monster_Root", loc=(-3.6, -1.5, 0.0), rot=(0.0, 0.0, -0.32), col=col)

    # --- 下肢与骨盆（稳扎废墟地面 z=0..7.2）---
    bm_low = bmesh.new()
    bm_low_v = bmesh.new()

    # 左腿 (稍微后撑发力)
    leg_l_pts = catmull_sample([(-1.4, 0.6, 0.0), (-1.6, 0.2, 2.4), (-1.5, -0.3, 4.8), (-1.1, 0.0, 7.2)], 5)
    leg_l_rad = [0.68, 0.58, 0.64, 0.72, 0.66, 0.76, 0.86, 0.94, 1.02, 0.98, 1.06, 1.12, 1.08, 1.02, 0.98, 0.95]
    add_tube_along_points(bm_low, leg_l_pts, leg_l_rad[:len(leg_l_pts)], segs=12, noise_amp=0.14)

    # 右腿 (前迈踏向贫民区废墟)
    leg_r_pts = catmull_sample([(1.6, -1.4, 0.0), (1.7, -1.0, 2.3), (1.5, -0.5, 4.7), (1.1, -0.1, 7.2)], 5)
    add_tube_along_points(bm_low, leg_r_pts, leg_l_rad[:len(leg_r_pts)], segs=12, noise_amp=0.14)

    # 骨盆核心连接
    pelvis_pts = catmull_sample([(-1.0, 0.0, 6.8), (0.0, -0.1, 7.3), (1.0, -0.1, 6.9)], 4)
    add_tube_along_points(bm_low, pelvis_pts, [1.05] * len(pelvis_pts), segs=12, noise_amp=0.12)

    # 腿部盘绕猩红血管纹
    for side, base_pts in [(-1, leg_l_pts), (1, leg_r_pts)]:
        for vi in range(3):
            vpts = []
            for k, pt in enumerate(base_pts):
                ang = k * 0.65 + vi * 2.1
                rr = 0.78 + 0.14 * (k / len(base_pts))
                vpts.append(pt + Vector((math.cos(ang) * rr, math.sin(ang) * rr, 0.0)))
            add_tube_along_points(bm_low_v, vpts, [0.075] * len(vpts), segs=6, noise_amp=0.1)

    finish_bmesh("Monster_LowerBody", bm_low, M['monster_flesh'], col, parent=root)
    finish_bmesh("Monster_LowerVeins", bm_low_v, M['monster_vein'], col, parent=root)

    # --- 脊柱躯干枢轴（Three.js 驱动强力呼吸起伏 + 俯冲撕裂动作）---
    spine_pivot = make_empty("Monster_Spine_Pivot", loc=(0.0, 0.0, 7.2), col=col, parent=root)

    bm_torso = bmesh.new()
    bm_veins = bmesh.new()

    # 强壮微弓躯干（腰细肩宽，前倾压迫感极强）
    torso_pts = catmull_sample([
        (0.0,  0.0, 0.0),
        (0.1, -0.2, 1.6),
        (0.3, -0.6, 3.3),
        (0.6, -1.1, 4.9),
        (1.0, -1.6, 6.0),
    ], 5)
    torso_rads = []
    for k in range(len(torso_pts)):
        t = k / float(len(torso_pts) - 1)
        # 细腰 -> 宽厚胸廓 -> 颈部收束
        r = 1.15 + 1.15 * math.sin(t * math.pi * 0.88) - 0.55 * (t ** 3)
        torso_rads.append(max(0.68, r))
    add_tube_along_points(bm_torso, torso_pts, torso_rads, segs=16, noise_amp=0.13)

    # 左右宽厚三角肌肩胛
    sh_pts = catmull_sample([(-2.5, -0.2, 4.7), (-1.3, -0.7, 5.1), (0.6, -1.0, 5.0), (1.9, -1.1, 5.1), (2.7, -1.0, 4.6)], 4)
    sh_rads = [0.95 + 0.25 * math.sin(math.pi * k / (len(sh_pts) - 1)) for k in range(len(sh_pts))]
    add_tube_along_points(bm_torso, sh_pts, sh_rads, segs=12, noise_amp=0.16)

    # 胸腹发光猩红肋骨/熔岩裂隙血管网（严格还原参考图胸口剧烈红脉！）
    for r_idx in range(7):
        z_h = 1.1 + r_idx * 0.62
        width = 1.15 + 0.45 * math.sin(r_idx * 0.5)
        for sgn in (-1, 1):
            pts_r = catmull_sample([
                (0.45, -1.75 - 0.15 * math.sin(r_idx * 0.6), z_h - 0.15),
                (0.45 + sgn * width * 0.65, -1.45, z_h + 0.10),
                (0.45 + sgn * width * 1.10, -0.60, z_h + 0.25),
                (0.45 + sgn * width * 0.70,  0.40, z_h + 0.05),
            ], 4)
            rads_r = [0.11 - 0.05 * (k / len(pts_r)) for k in range(len(pts_r))]
            add_tube_along_points(bm_veins, pts_r, rads_r, segs=6, noise_amp=0.15)

    # 胸口中央核心猩红裂心（高亮度心脏源）
    core_pts = catmull_sample([(0.35, -1.65, 1.5), (0.55, -1.88, 3.0), (0.75, -1.85, 4.4), (0.95, -1.72, 5.6)], 5)
    add_tube_along_points(bm_veins, core_pts, [0.18 + 0.09 * math.sin(k * 0.5) for k in range(len(core_pts))], segs=7, noise_amp=0.2)

    # 躯干两侧飘散的暗黑血肉丝缕（呼应参考图飘动生物触丝）
    for wi in range(10):
        sgn = -1 if wi % 2 == 0 else 1
        zh = 1.4 + (wi // 2) * 0.85
        p0 = Vector((sgn * 1.4, -0.7, zh))
        p1 = Vector((sgn * 2.5, -0.3 + math.sin(wi) * 0.5, zh - 0.6))
        p2 = Vector((sgn * 3.4,  0.4 + math.cos(wi) * 0.6, zh - 1.5))
        pts_w = catmull_sample([p0, p1, p2], 4)
        rads_w = [0.13 * (1.0 - 0.8 * k / len(pts_w)) for k in range(len(pts_w))]
        add_tube_along_points(bm_torso, pts_w, rads_w, segs=6, noise_amp=0.12)

    finish_bmesh("Monster_Torso_Flesh", bm_torso, M['monster_flesh'], col, parent=spine_pivot)
    finish_bmesh("Monster_Torso_Veins", bm_veins, M['monster_vein'], col, parent=spine_pivot)

    # --- 头部枢轴 + 18 根独立可动猩红珊瑚触须 ---
    head_pivot = make_empty("Monster_Head_Pivot", loc=(1.1, -1.8, 6.2), rot=(0.24, 0.0, 0.25), col=col, parent=spine_pivot)

    # 无面光滑炭黑异形头颅（略椭圆前伸，严格还原参考图压迫感剪影）
    bm_head = bmesh.new()
    bmesh.ops.create_uvsphere(bm_head, u_segments=24, v_segments=16, radius=1.0)
    for v in bm_head.verts:
        # 塑形：前后稍长、下巴略收尖、面部略凹滑
        v.co.x *= 1.45
        v.co.y *= 1.75
        v.co.z *= 1.95
        if v.co.z < 0:
            t = abs(v.co.z) / 1.95
            v.co.x *= (1.0 - 0.36 * t)
            v.co.y -= 0.35 * t
        # 后脑微鼓 + 有机肌理
        if v.co.y > 0:
            v.co.x *= 1.0 + 0.08 * math.sin(v.co.z * 3.0 + v.co.x * 3.0)
        v.co.z += 1.65
    finish_bmesh("Monster_Skull_Dark", bm_head, M['monster_flesh'], col, parent=head_pivot)

    # 头颅轮廓猩红能量冠环
    bm_hvein = bmesh.new()
    for ring_i in range(5):
        ang_off = (ring_i - 2) * 0.48
        vpts = []
        for k in range(10):
            th = -0.3 + k * 0.36
            vx = math.sin(ang_off) * 1.48 * math.sin(th) + 0.1 * math.sin(k * 2.0)
            vy = math.cos(ang_off) * 1.76 * math.sin(th) + 0.25
            vz = 1.65 + 1.96 * math.cos(th)
            vpts.append(Vector((vx, vy, vz)))
        add_tube_along_points(bm_hvein, vpts, [0.085] * len(vpts), segs=6, noise_amp=0.18)
    finish_bmesh("Monster_Head_Veins", bm_hvein, M['monster_vein'], col, parent=head_pivot)

    # 22 根独立可动珊瑚/神经猩红触须（长短错落分叉，塑造参考图活灵活现的燃烧血肉冠冕！）
    for ti in range(22):
        az = (ti / 22.0) * math.pi * 2.0
        elev = 0.18 + 0.72 * ((ti * 7) % 11) / 10.0
        if math.sin(az) < -0.52 and elev < 0.62:
            az += math.pi * 0.78

        root_dir = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev) + 0.24, math.sin(elev))).normalized()
        root_pos = Vector((root_dir.x * 1.32, root_dir.y * 1.55, 1.65 + root_dir.z * 1.78))

        bm_ten = bmesh.new()
        length = 2.2 + (ti % 4) * 0.75
        pts = []
        rads = []
        side_v = root_dir.cross(Vector((0, 0, 1)))
        if side_v.length < 0.05:
            side_v = Vector((1, 0, 0))
        else:
            side_v.normalize()
        up_v = side_v.cross(root_dir).normalized()

        for k in range(13):
            f = k / 12.0
            wave1 = math.sin(f * math.pi * 2.3 + ti * 0.9) * 0.48 * f
            wave2 = math.cos(f * math.pi * 1.8 + ti * 1.3) * 0.38 * f
            p = root_dir * (length * f) + side_v * wave1 + up_v * (wave2 + 0.42 * f * f)
            pts.append(p)
            rads.append(0.22 * ((1.0 - f) ** 1.25) + 0.022)
        add_tube_along_points(bm_ten, pts, rads, segs=7, noise_amp=0.16)

        if ti % 2 == 0:
            b_start = pts[5]
            b_dir = (root_dir + side_v * (0.72 if ti % 4 == 0 else -0.72) + up_v * 0.38).normalized()
            b_pts = [b_start + b_dir * (1.35 * (j / 6.0)) + up_v * (0.22 * math.sin(j)) for j in range(7)]
            b_rads = [0.10 * (1.0 - j / 6.5) + 0.015 for j in range(7)]
            add_tube_along_points(bm_ten, b_pts, b_rads, segs=6)

        finish_bmesh(f"Monster_Tentacle_{ti+1:02d}", bm_ten, M['monster_vein'], col, loc=root_pos, parent=head_pivot)

    # --- 右臂主撕裂爪（向右下贫民区高架桥猛力伸爪撕裂！）---
    arm_r_pivot = make_empty("Monster_ArmR_Pivot", loc=(2.4, -0.7, 4.9), rot=(0.0, 0.0, 0.0), col=col, parent=spine_pivot)
    bm_uar = bmesh.new()
    bm_uar_v = bmesh.new()
    uar_pts = catmull_sample([(0, 0, 0), (1.2, -0.6, -1.1), (2.4, -1.2, -2.5), (3.4, -1.6, -3.6)], 4)
    uar_rads = [0.85, 0.80, 0.72, 0.65, 0.60, 0.56, 0.52, 0.50, 0.48, 0.46, 0.45, 0.44, 0.43]
    add_tube_along_points(bm_uar, uar_pts, uar_rads[:len(uar_pts)], segs=10, noise_amp=0.14)
    add_tube_along_points(bm_uar_v, [p + Vector((0, -0.45, 0.15)) for p in uar_pts], [0.08] * len(uar_pts), segs=6)
    finish_bmesh("Monster_UpperArmR", bm_uar, M['monster_flesh'], col, parent=arm_r_pivot)
    finish_bmesh("Monster_UpperArmR_Vein", bm_uar_v, M['monster_vein'], col, parent=arm_r_pivot)

    forearm_r_pivot = make_empty("Monster_ForearmR_Pivot", loc=(3.4, -1.6, -3.6), col=col, parent=arm_r_pivot)
    bm_far = bmesh.new()
    far_pts = catmull_sample([(0, 0, 0), (1.1, -0.7, -1.0), (2.3, -1.4, -2.1), (3.3, -1.9, -2.9)], 4)
    far_rads = [0.46, 0.45, 0.43, 0.40, 0.38, 0.36, 0.35, 0.34, 0.33, 0.32, 0.32, 0.33, 0.36]
    add_tube_along_points(bm_far, far_pts, far_rads[:len(far_pts)], segs=10, noise_amp=0.15)
    finish_bmesh("Monster_ForearmR", bm_far, M['monster_flesh'], col, parent=forearm_r_pivot)

    claw_r_pivot = make_empty("Monster_ClawR_Pivot", loc=(3.3, -1.9, -2.9), col=col, parent=forearm_r_pivot)
    bm_claw_r = bmesh.new()
    # 5 根修长锋利弯曲血红巨爪
    for fi in range(5):
        spread = (fi - 2) * 0.36
        c_pts = catmull_sample([
            (0.0, 0.0, 0.0),
            (0.75 + abs(spread) * 0.1, -0.45 + spread * 0.65, -0.35),
            (1.55, -0.95 + spread * 1.05, -1.15),
            (1.95, -1.10 + spread * 1.15, -2.15),
        ], 4)
        c_rads = [0.16 * (1.0 - 0.85 * k / len(c_pts)) + 0.02 for k in range(len(c_pts))]
        add_tube_along_points(bm_claw_r, c_pts, c_rads, segs=7)
    finish_bmesh("Monster_ClawR_Talons", bm_claw_r, M['monster_claw'], col, parent=claw_r_pivot)

    # --- 左臂辅助抓扯爪（垂直垂挂暗红血丝，抓向下方街区）---
    arm_l_pivot = make_empty("Monster_ArmL_Pivot", loc=(-2.3, -0.2, 4.8), col=col, parent=spine_pivot)
    bm_ual = bmesh.new()
    bm_cll = bmesh.new()
    ual_pts = catmull_sample([(0, 0, 0), (-0.8, -0.3, -1.8), (-1.4, -0.8, -3.8), (-1.2, -1.4, -6.2), (-0.5, -1.9, -7.8)], 4)
    ual_rads = [0.78 - 0.42 * (k / len(ual_pts)) for k in range(len(ual_pts))]
    add_tube_along_points(bm_ual, ual_pts, ual_rads, segs=10, noise_amp=0.15)
    # 左侧 5 爪
    hand_l = ual_pts[-1]
    for fi in range(5):
        sp = (fi - 2) * 0.28
        cp = catmull_sample([
            hand_l,
            hand_l + Vector((sp * 0.7, -0.35, -0.75)),
            hand_l + Vector((sp * 1.1 + 0.25, -0.65, -1.75)),
        ], 3)
        add_tube_along_points(bm_cll, cp, [0.13 * (1.0 - 0.8 * k / len(cp)) + 0.015 for k in range(len(cp))], segs=6)
    finish_bmesh("Monster_ArmL", bm_ual, M['monster_flesh'], col, parent=arm_l_pivot)
    finish_bmesh("Monster_ClawL_Talons", bm_cll, M['monster_claw'], col, parent=arm_l_pivot)

    return root


# =============================================================================
# 4. 模块 C：右下方 · 燃烧断桥废墟贫民区 + 可穿梭 3D 贫民区实景街巷 & 3 只可动游荡尸
# =============================================================================
def build_3d_zombie(name, loc, rot_z, stage, M, col, parent):
    """构建带独立头部/上身/利爪枢轴的精细 3D 游荡尸怪物实体（支持抽搐/徘徊动画）"""
    z_root = make_empty(name, loc=loc, rot=(0.0, 0.0, rot_z), col=col, parent=parent)

    bm_body = bmesh.new()
    # 微曲畸变双腿与膝关节
    for sx in (-0.17, 0.17):
        pts = catmull_sample([(sx * 1.1, 0.05, 0.0), (sx * 1.05, -0.14, 0.46), (sx * 0.85, 0.06, 0.94)], 3)
        add_tube_along_points(bm_body, pts, [0.08, 0.075, 0.088, 0.082, 0.095, 0.105, 0.11], segs=8, noise_amp=0.12)
    # 骨盆与破衣摆
    add_tube_along_points(bm_body, [(0, 0.04, 0.82), (0, 0.02, 1.02)], [0.22, 0.19], segs=10, noise_amp=0.15)
    finish_bmesh(f"{name}_Legs", bm_body, M['zombie_skin'], col, parent=z_root)

    torso_piv = make_empty(f"{name}_TorsoPivot", loc=(0.0, 0.02, 0.96), rot=(0.30, 0.0, 0.0), col=col, parent=z_root)
    bm_t = bmesh.new()
    # 佝偻干瘪胸腔与宽肩
    add_tube_along_points(bm_t, [(0, 0, 0), (0, -0.06, 0.28), (0, -0.16, 0.56), (0, -0.22, 0.72)], [0.16, 0.21, 0.24, 0.14], segs=10, noise_amp=0.16)
    add_tube_along_points(bm_t, [(-0.28, -0.14, 0.58), (0.0, -0.16, 0.62), (0.28, -0.14, 0.58)], [0.10, 0.14, 0.10], segs=8)
    # 扭曲垂伸双臂 + 锋利爪指
    for sgn in (-1, 1):
        ap = catmull_sample([(sgn * 0.26, -0.14, 0.58), (sgn * 0.34, -0.34, 0.32), (sgn * 0.26, -0.62, 0.14)], 3)
        add_tube_along_points(bm_t, ap, [0.078, 0.068, 0.062, 0.056, 0.052, 0.048, 0.045], segs=7, noise_amp=0.14)
        tip = ap[-1]
        for fi in (-1, 0, 1):
            add_tube_along_points(bm_t, [tip, tip + Vector((fi * 0.045, -0.13, -0.08))], [0.022, 0.008], segs=5)
    finish_bmesh(f"{name}_Torso", bm_t, M['zombie_skin'], col, parent=torso_piv)

    # 晶化/骨刺变异肩甲与脊骨刺（呼应即梦 5K 游荡尸全三阶设定图！）
    bm_sp = bmesh.new()
    for si in range(8):
        ang = -0.7 + si * 0.26
        p0 = Vector((-0.24 if si < 5 else 0.0, -0.14 + (0.14 if si >= 5 else 0.0), 0.38 + (si % 4) * 0.10))
        p1 = p0 + Vector((-0.26 if si < 5 else 0.0, -0.08 + math.sin(ang) * 0.16, 0.24 + math.cos(ang) * 0.15))
        add_tube_along_points(bm_sp, [p0, p1], [0.062, 0.012], segs=5)
    finish_bmesh(f"{name}_Spikes", bm_sp, M['zombie_crystal'] if stage >= 3 else M['monster_vein'], col, parent=torso_piv)

    # 独立抽搐头部 + 发光双目
    head_piv = make_empty(f"{name}_HeadPivot", loc=(0.0, -0.24, 0.72), col=col, parent=torso_piv)
    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=12, v_segments=10, radius=0.135)
    for v in bm_h.verts:
        v.co.z *= 1.22
        v.co.y *= 1.08
        v.co.z += 0.14
    finish_bmesh(f"{name}_Head", bm_h, M['zombie_skin'], col, parent=head_piv)

    bm_e = bmesh.new()
    for sx in (-0.046, 0.046):
        bmesh.ops.create_icosphere(bm_e, subdivisions=1, radius=0.022, matrix=Matrix.Translation(Vector((sx, -0.132, 0.165))))
    finish_bmesh(f"{name}_Eyes", bm_e, M['zombie_eye'], col, parent=head_piv)
    return z_root


def build_slum_district(M, col):
    root = make_empty("Slum_Zone_Root", loc=(0, 0, 0), col=col)

    # 1. 湿润暴雨沥青主大道与废墟基底地面
    bm_g = bmesh.new()
    add_box(bm_g, (8.0, -4.0, -0.35), (62.0, 44.0, 0.70))
    finish_bmesh("Slum_Ground_WetAsphalt", bm_g, M['asphalt_wet'], col, parent=root, smooth=False)

    # 2. 断裂混凝土高架桥（清出中间 9 米宽无障碍雨夜大街通道 x∈[7.5,16.5]，桥墩立在道路两侧绝不挡相机！）
    bm_ov = bmesh.new()
    bm_rebar = bmesh.new()
    bm_scar = bmesh.new()

    # 左段被巨兽右爪狠狠压塌的倾斜断桥（位于 x=0..8.4, y=-4.6, z=4.0）
    add_box(bm_ov, (3.2, -4.6, 4.15), (8.6, 3.3, 0.60), rot_euler=(0.06, 0.18, -0.24))
    add_box(bm_ov, (3.2, -4.6, 4.62), (8.6, 0.24, 0.42), rot_euler=(0.06, 0.18, -0.24))
    # 左桥墩（位于大道左侧外缘 x=0.4 和 x=6.2，彻底避开主街视野！）
    add_box(bm_ov, (0.4, -3.9, 2.0), (1.1, 1.5, 4.1))
    add_box(bm_ov, (6.2, -5.2, 1.8), (1.05, 1.4, 3.6), rot_euler=(0.06, 0.12, -0.24))

    # 右段断裂高架桥（从大道右侧 x=16.5 向右延伸至 x=25，中间留出惊心动魄的断裂豁口！）
    add_box(bm_ov, (19.6, -7.8, 4.45), (11.2, 3.3, 0.60), rot_euler=(-0.03, -0.07, -0.24))
    add_box(bm_ov, (16.8, -7.0, 2.2), (1.1, 1.5, 4.4))
    add_box(bm_ov, (23.2, -8.8, 2.2), (1.1, 1.5, 4.4))

    # 断口裸露弯曲钢筋与砸落的混凝土残块（围绕撕裂点 x=6.8, y=-5.4，不堵主街视线）
    for ri in range(14):
        rx = 6.4 + (ri % 6) * 0.45
        ry = -5.0 - (ri % 4) * 0.45
        rz = 3.2 + (ri % 3) * 0.42
        p0 = Vector((rx, ry, rz))
        p1 = p0 + Vector((0.85 + (ri % 3) * 0.3, -0.30, -0.65 - (ri % 4) * 0.25))
        add_tube_along_points(bm_rebar, [p0, p1], [0.055, 0.035], segs=5)
    for ci in range(16):
        ang = ci * 0.9
        cx = 6.8 + math.cos(ang) * (1.2 + (ci % 4) * 0.65)
        cy = -5.6 + math.sin(ang) * (0.9 + (ci % 3) * 0.65)
        cs = 0.38 + (ci % 4) * 0.22
        add_box(bm_ov, (cx, cy, cs * 0.42), (cs * 1.4, cs, cs * 0.72), rot_euler=(ci * 0.4, ci * 0.7, ci))

    # 怪物利爪在断桥处撕裂留下的炽红爪痕裂口（视觉焦点的火红伤痕！）
    for gi in range(3):
        add_box(bm_scar, (6.8 + gi * 0.50, -5.3 - gi * 0.22, 3.65 - gi * 0.14), (2.4, 0.16, 0.18), rot_euler=(0.12, 0.15, -0.45))

    finish_bmesh("Slum_Overpass_Broken", bm_ov, M['concrete_dark'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Overpass_Rebar", bm_rebar, M['rust_metal'], col, parent=root, smooth=False)
    finish_bmesh("Slum_TearSite_Scars", bm_scar, M['claw_scar'], col, parent=root, smooth=False)

    # 3. 贫民区实景内部核心（宽阔通透雨夜大道：x ∈ [7.8, 15.8], y ∈ [-14.5, +4.0]）
    # (A) 大道左侧：白宥默所在的斑驳老旧 4 层韩国居民楼（略斜面向街道，层次丰富不遮挡总览断桥！）
    bm_apt = bmesh.new()
    bm_apt_metal = bmesh.new()
    bm_apt_cyan = bmesh.new()
    bm_apt_warm = bmesh.new()
    bm_roofs = bmesh.new()

    ax, ay = 4.6, 1.4
    add_box(bm_apt, (ax, ay, 4.8), (5.4, 5.0, 9.6))
    add_box(bm_roofs, (ax, ay, 9.72), (5.2, 4.8, 0.22))
    # 入口混凝土雨棚与台阶
    add_box(bm_apt, (ax + 0.4, ay - 2.85, 2.65), (2.5, 1.0, 0.22))
    add_box(bm_apt, (ax + 0.4, ay - 2.95, 0.20), (2.5, 1.1, 0.40))
    add_box(bm_apt_metal, (ax + 0.4, ay - 2.55, 1.40), (1.9, 0.14, 2.15))
    # 4 层窗户与外挂空调外机
    for fl in range(4):
        zf = 1.6 + fl * 2.25
        for col_i in (-1.55, 0.2, 1.75):
            if fl == 0 and abs(col_i - 0.2) < 0.5:
                continue
            if fl == 1 and abs(col_i - 0.2) < 0.5:
                add_box(bm_apt_cyan, (ax + col_i, ay - 2.53, zf), (1.15, 0.12, 1.05))
            elif (fl + int(col_i + 2)) % 3 == 0:
                add_box(bm_apt_warm, (ax + col_i, ay - 2.53, zf), (1.05, 0.12, 0.95))
            else:
                add_box(bm_apt_metal, (ax + col_i, ay - 2.53, zf), (1.05, 0.12, 0.95))
        add_box(bm_apt_metal, (ax + 2.82, ay - 1.2 + fl * 0.5, zf - 0.25), (0.44, 0.68, 0.48))

    finish_bmesh("Slum_Apt_Bai", bm_apt, M['concrete_dark'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Apt_MetalAC", bm_apt_metal, M['rust_metal'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Apt_BaiWindow", bm_apt_cyan, M['win_cyan'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Apt_WarmWindows", bm_apt_warm, M['win_amber_dim'], col, parent=root, smooth=False)

    # (B) 大道右侧中景：24 小时韩国社区便利店 S2A（完整面朝大道与相机，招牌文字清晰可读！）
    bm_st = bmesh.new()
    bm_st_sign = bmesh.new()
    bm_st_in = bmesh.new()
    bm_st_shut = bmesh.new()

    sx, sy = 15.6, -2.4
    add_box(bm_st, (sx, sy + 1.8, 3.3), (6.6, 2.6, 6.6))        # 后墙及二层
    add_box(bm_st, (sx - 3.0, sy - 0.5, 3.3), (0.55, 4.0, 6.6)) # 左柱墙
    add_box(bm_st, (sx + 3.0, sy - 0.5, 3.3), (0.55, 4.0, 6.6)) # 右柱墙
    add_box(bm_st, (sx, sy - 0.5, 5.0), (6.6, 4.0, 3.2))        # 二层楼体
    add_box(bm_st, (sx, sy - 2.75, 0.16), (6.2, 1.2, 0.32))     # 湿滑花岗岩台阶
    add_box(bm_roofs, (sx, sy, 6.72), (6.2, 4.2, 0.22))

    # 标志性蓝白发光 S2A 24H 便利店横招灯箱（面朝 -Y 正对贫民区大道相机！）
    add_box(bm_st_sign, (sx, sy - 2.68, 3.45), (6.2, 0.24, 0.88))
    # 店内明亮冷白货架与饮料冷藏柜（柔和克制不糊白！）
    add_box(bm_st_in, (sx, sy + 0.38, 1.60), (4.8, 0.22, 2.35))
    add_box(bm_st_in, (sx - 1.2, sy - 0.9, 2.90), (0.28, 2.2, 0.10))
    add_box(bm_st_in, (sx + 1.2, sy - 0.9, 2.90), (0.28, 2.2, 0.10))
    add_box(bm_st, (sx - 1.55, sy - 0.9, 0.92), (0.60, 2.0, 1.65))
    add_box(bm_st, (sx + 1.55, sy - 0.9, 0.92), (0.60, 2.0, 1.65))
    # 半拉波纹铁卷帘门
    for rib in range(7):
        tilt = 0.05 if rib > 3 else 0.0
        add_box(bm_st_shut, (sx, sy - 2.48, 2.92 - rib * 0.14), (5.3, 0.08, 0.10), rot_euler=(0, tilt, 0))

    finish_bmesh("Slum_Store_S2A_Shell", bm_st, M['concrete_dark'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Store_S2A_Sign", bm_st_sign, M['store_sign'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Store_S2A_Interior", bm_st_in, M['store_inside'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Store_S2A_Shutter", bm_st_shut, M['shutter_steel'], col, parent=root, smooth=False)

    # 4. 周边坍塌红砖贫民棚户群、电线杆与燃烧火堆（严格避开大道中轴 x∈[7.6,16.2] 与总览视线的遮挡区！）
    bm_bricks = bmesh.new()
    bm_ruin_win = bmesh.new()
    bm_fires = bmesh.new()
    bm_poles = bmesh.new()

    shacks = [
        # (x, y, w, d, h, rot_z, has_green_roof, fire_on)
        ( 1.2, -10.5, 4.2, 3.6, 3.1,  0.12, True,  True),
        ( 4.8, -11.4, 3.6, 3.2, 2.4, -0.14, False, True),   # 矮塌断墙，不挡贫民区相机！
        (19.6, -11.8, 4.8, 3.8, 3.6,  0.08, True,  True),   # 右侧外沿棚户，留出宽阔大道！
        (22.2,  -5.5, 5.4, 4.4, 5.2, -0.10, True,  False),
        (23.0,   2.2, 5.8, 4.6, 6.2,  0.05, True,  True),
        (19.8,   8.2, 5.4, 4.6, 4.8, -0.15, True,  False),
        (11.6,   7.8, 5.0, 4.4, 5.6,  0.06, True,  True),
        ( 3.2,   8.5, 4.6, 4.0, 5.2, -0.08, True,  True),
        (-6.2,   6.5, 5.2, 4.4, 5.4,  0.14, True,  False),
        (-9.5,  -7.5, 4.4, 3.8, 3.8, -0.12, False, True),
        (20.5, -16.2, 4.6, 3.6, 2.8,  0.20, False, True),
        (26.5, -10.5, 5.2, 4.4, 4.5, -0.06, True,  False),
    ]
    for idx, (bx, by, bw, bd, bh, rz, groof, fon) in enumerate(shacks):
        add_box(bm_bricks, (bx, by, bh * 0.5), (bw, bd, bh), rot_euler=(0, 0, rz))
        if groof:
            add_box(bm_roofs, (bx, by, bh + 0.11), (bw * 0.94, bd * 0.94, 0.20), rot_euler=(0, 0, rz))
        if idx % 2 == 0:
            add_box(bm_ruin_win, (bx, by - bd * 0.51, bh * 0.56), (bw * 0.22, 0.10, 0.62), rot_euler=(0, 0, rz))
        if fon:
            fx = bx + (0.6 if idx % 2 == 0 else -0.7)
            fy = by - bd * 0.42
            add_box(bm_fires, (fx, fy, 0.42), (0.88, 0.88, 0.68), rot_euler=(0.3, 0.4, idx))
            add_box(bm_fires, (fx + 0.32, fy - 0.22, 0.28), (0.58, 0.58, 0.48), rot_euler=(-0.2, 0.5, idx))

    # 街边韩国电线杆与凌乱架空电线（紧贴道路两侧，营造电影纵深感！）
    pole_locs = [(7.6, -9.2), (17.2, -9.6), (7.8, 3.2), (18.6, -3.5)]
    for px, py in pole_locs:
        add_tube_along_points(bm_poles, [(px, py, 0.0), (px + 0.10, py, 7.6)], [0.13, 0.095], segs=7)
        add_box(bm_poles, (px + 0.10, py, 7.1), (1.7, 0.11, 0.11))
    for i in range(len(pole_locs) - 1):
        p0 = Vector((pole_locs[i][0], pole_locs[i][1], 7.0))
        p1 = Vector((pole_locs[i+1][0], pole_locs[i+1][1], 7.0))
        mid = p0.lerp(p1, 0.5) - Vector((0, 0, 1.05))
        add_tube_along_points(bm_poles, catmull_sample([p0, mid, p1], 5), [0.024] * 11, segs=4)

    finish_bmesh("Slum_Brick_Shacks", bm_bricks, M['brick_slum'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Green_Roofs", bm_roofs, M['roof_green'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Ruin_Windows", bm_ruin_win, M['win_amber_dim'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Fire_Cores", bm_fires, M['fire_ember'], col, parent=root, smooth=False)
    finish_bmesh("Slum_Utility_Poles", bm_poles, M['rust_metal'], col, parent=root, smooth=False)

    # 5. 3 只活体 3D 游荡尸潜伏在宽阔雨夜主街中段（完全无遮挡，清晰可见抽搐与晶化骨刺！）
    build_3d_zombie("Slum_Zombie_01", (11.8, -6.2, 0.0),  0.35, stage=3, M=M, col=col, parent=root)
    build_3d_zombie("Slum_Zombie_02", ( 9.8, -3.2, 0.0), -0.62, stage=2, M=M, col=col, parent=root)
    build_3d_zombie("Slum_Zombie_03", (14.2, -5.0, 0.0),  0.92, stage=1, M=M, col=col, parent=root)

    return root


# =============================================================================
# 5. 模块 D：右上方大后方 · 汉江、江南摩天楼群、载歌载舞富人区与黑金双旋楼梯宴会大厅
# =============================================================================
def build_mensheng_emblem_3d(name, scale, loc, rot, mat, col, parent):
    """精准构建 3D 立体暗金「门生」徽标（双竖尖锐柱 + 左右对称外弧翼 + 底部交叉菱形矛）"""
    bm = bmesh.new()
    # 1. 左右外侧优雅对称弧翼
    for sgn in (-1, 1):
        arc_pts = catmull_sample([
            (sgn * 0.24 * scale, 0,  0.95 * scale),
            (sgn * 0.78 * scale, 0,  0.58 * scale),
            (sgn * 0.92 * scale, 0, -0.08 * scale),
            (sgn * 0.56 * scale, 0, -0.68 * scale),
            (sgn * 0.98 * scale, 0, -0.92 * scale),
        ], 5)
        rads = [0.095 * scale * (0.65 + 0.45 * math.sin(math.pi * k / len(arc_pts))) for k in range(len(arc_pts))]
        add_tube_along_points(bm, arc_pts, rads, segs=8)

        # 中央双竖向锋利支柱 + 底部交叉菱形尖矛
        spear_pts = catmull_sample([
            (sgn * 0.16 * scale, 0,  1.05 * scale),
            (sgn * 0.18 * scale, 0,  0.30 * scale),
            (sgn * 0.52 * scale, 0, -0.25 * scale),
            (0.0,                0, -0.98 * scale),
        ], 4)
        add_tube_along_points(bm, spear_pts, [0.085 * scale] * len(spear_pts), segs=7)

        # 内侧交叉棱刺
        inner_pts = catmull_sample([
            (sgn * 0.15 * scale, 0,  0.15 * scale),
            (sgn * 0.48 * scale, 0, -0.35 * scale),
            (-sgn * 0.58 * scale, 0, -0.72 * scale),
        ], 4)
        add_tube_along_points(bm, inner_pts, [0.065 * scale] * len(inner_pts), segs=6)

    return finish_bmesh(name, bm, mat, col, loc=loc, rot=rot, parent=parent, smooth=True)


def build_luxury_vehicles(M, col, manor_root):
    """在门生山顶庄园前庭停放 3D 黑色防弹行政轿车与人工降雨气象科研车"""
    # 1. 黑色防弹行政轿车（左前庭）
    bm_c = bmesh.new()
    bm_l = bmesh.new()
    bm_t = bmesh.new()
    cx, cy, cz = -6.2, -9.8, 0.0
    add_box(bm_c, (cx, cy, cz + 0.65), (2.05, 5.10, 0.72), rot_euler=(0, 0, 0.25))  # 车体
    add_box(bm_c, (cx - 0.06, cy + 0.25, cz + 1.24), (1.76, 2.55, 0.56), rot_euler=(0, 0, 0.25))  # 座舱
    for wx in (-0.95, 0.95):
        for wy in (-1.55, 1.55):
            rx = cx + wx * math.cos(0.25) - wy * math.sin(0.25)
            ry = cy + wx * math.sin(0.25) + wy * math.cos(0.25)
            bmesh.ops.create_cone(bm_c, cap_ends=True, segments=14, radius1=0.38, radius2=0.38, depth=0.28,
                                  matrix=Matrix.Translation(Vector((rx, ry, cz + 0.38))) @ Euler((0, math.pi/2, 0.25), 'XYZ').to_matrix().to_4x4())
    # 前大灯与红尾灯
    add_box(bm_l, (cx - 0.45, cy - 2.48, cz + 0.72), (1.6, 0.12, 0.16), rot_euler=(0, 0, 0.25))
    add_box(bm_t, (cx + 0.65, cy + 2.48, cz + 0.78), (1.6, 0.12, 0.16), rot_euler=(0, 0, 0.25))
    finish_bmesh("Rich_Vehicle_Sedan", bm_c, M['car_paint'], col, parent=manor_root, smooth=True)
    finish_bmesh("Rich_Sedan_Lights", bm_l, M['car_headlight'], col, parent=manor_root, smooth=False)
    finish_bmesh("Rich_Sedan_Tail", bm_t, M['car_taillight'], col, parent=manor_root, smooth=False)

    # 2. 门生人工降雨气象科研车（右前庭，顶置雷达天线与冷蓝能量罐）
    bm_tr = bmesh.new()
    bm_tr_glow = bmesh.new()
    tx, ty = 7.6, -10.5
    add_box(bm_tr, (tx, ty, 1.45), (2.6, 7.2, 2.2), rot_euler=(0, 0, -0.30))
    add_box(bm_tr, (tx + 0.7, ty - 4.0, 1.25), (2.45, 2.0, 1.8), rot_euler=(0, 0, -0.30))
    # 车顶气象炮/人工降雨喷射阵列
    add_box(bm_tr, (tx - 0.1, ty + 0.6, 2.85), (1.6, 3.2, 0.65), rot_euler=(0, 0, -0.30))
    add_tube_along_points(bm_tr_glow, [(tx - 0.2, ty + 0.8, 3.1), (tx - 0.6, ty + 0.2, 4.4)], [0.22, 0.16], segs=10)
    finish_bmesh("Rich_Vehicle_WeatherTruck", bm_tr, M['car_paint'], col, parent=manor_root, smooth=False)
    finish_bmesh("Rich_WeatherTruck_Core", bm_tr_glow, M['cell_tendril'], col, parent=manor_root, smooth=True)


def build_dancing_couple(name, loc, yaw, gown_mat, M, col, parent):
    """构建一对 3D 华尔兹起舞面具权贵（黑丝绒西装男士 + 曳地晚礼服女士 + 金面具）"""
    piv = make_empty(name, loc=loc, rot=(0.0, 0.0, yaw), col=col, parent=parent)

    # 男士（x = -0.34）
    bm_m = bmesh.new()
    add_tube_along_points(bm_m, [(-0.42, 0, 0.0), (-0.42, 0, 0.92)], [0.08, 0.10], segs=8)
    add_tube_along_points(bm_m, [(-0.24, 0, 0.0), (-0.24, 0, 0.92)], [0.08, 0.10], segs=8)
    add_tube_along_points(bm_m, [(-0.33, 0, 0.88), (-0.33, 0, 1.48)], [0.18, 0.23], segs=10)
    # 扶腰舞臂
    add_tube_along_points(bm_m, [(-0.14, 0.08, 1.40), (0.08, 0.16, 1.24), (0.28, 0.06, 1.12)], [0.06, 0.055, 0.045], segs=6)
    add_tube_along_points(bm_m, [(-0.52, -0.05, 1.40), (-0.32, -0.36, 1.38), (0.04, -0.38, 1.46)], [0.06, 0.055, 0.045], segs=6)
    finish_bmesh(f"{name}_ManSuit", bm_m, M['suit_velvet'], col, parent=piv)

    # 女士（x = +0.34，流畅鱼尾/蓬裙曳地晚礼服！）
    bm_w = bmesh.new()
    skirt_pts = [(0.34, 0, 0.02), (0.34, 0, 0.38), (0.34, 0, 0.78), (0.34, 0, 1.05), (0.34, 0, 1.38)]
    skirt_rads = [0.46, 0.34, 0.22, 0.14, 0.18]
    add_tube_along_points(bm_w, skirt_pts, skirt_rads, segs=14, noise_amp=0.05)
    # 女士优美搭肩舞臂
    add_tube_along_points(bm_w, [(0.18, -0.06, 1.34), (-0.02, -0.14, 1.38), (-0.20, -0.04, 1.44)], [0.048, 0.045, 0.038], segs=6)
    add_tube_along_points(bm_w, [(0.50, -0.06, 1.34), (0.30, -0.32, 1.40), (0.06, -0.38, 1.46)], [0.048, 0.045, 0.038], segs=6)
    finish_bmesh(f"{name}_WomanGown", bm_w, gown_mat, col, parent=piv)

    # 双人头部与鎏金假面面具
    bm_hd = bmesh.new()
    bm_mk = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hd, u_segments=10, v_segments=8, radius=0.115, matrix=Matrix.Translation(Vector((-0.33, 0, 1.66))))
    bmesh.ops.create_uvsphere(bm_hd, u_segments=10, v_segments=8, radius=0.105, matrix=Matrix.Translation(Vector(( 0.34, 0, 1.56))))
    add_box(bm_mk, (-0.21, 0, 1.67), (0.04, 0.16, 0.10))
    add_box(bm_mk, ( 0.23, 0, 1.57), (0.04, 0.15, 0.09))
    finish_bmesh(f"{name}_Heads", bm_hd, M['skin_pale'], col, parent=piv)
    finish_bmesh(f"{name}_GoldMasks", bm_mk, M['mask_gold'], col, parent=piv)
    return piv


def build_rich_district(M, col):
    root = make_empty("Rich_Zone_Root", loc=(0, 0, 0), col=col)

    # 1. 汉江暗夜反光水面（分隔贫民区与对岸富人区）
    bm_w = bmesh.new()
    add_box(bm_w, (16.0, 20.0, -0.25), (95.0, 16.0, 0.50))
    finish_bmesh("Han_River_Water", bm_w, M['han_water'], col, parent=root, smooth=False)

    # 2. 对岸富人区山丘高台（承托门生黑金庄园与江南摩天群）
    bm_hill = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hill, u_segments=28, v_segments=14, radius=1.0)
    for v in bm_hill.verts:
        v.co.x = v.co.x * 38.0 + 22.0
        v.co.y = v.co.y * 22.0 + 46.0
        v.co.z = max(-0.5, v.co.z * 12.2)
    finish_bmesh("Rich_Hilltop_Terrain", bm_hill, M['hill_dark'], col, parent=root, smooth=True)

    # 3. 右上方江南奢华摩天大楼群（呼应参考图右上灯火辉煌的城市天际线！）
    bm_tglass = bmesh.new()
    bm_tgold = bmesh.new()
    bm_tcool = bmesh.new()

    towers = [
        # (x, y, w, d, h, style)
        ( 4.5, 42.0, 4.2, 4.2, 22.0, 'cool'),
        ( 9.5, 48.0, 5.2, 4.6, 28.0, 'gold'),
        ( 0.5, 46.0, 3.8, 3.8, 17.5, 'cool'),
        (14.0, 56.0, 5.6, 5.2, 34.0, 'gold'),
        (22.5, 58.0, 6.2, 5.5, 38.5, 'gold'),
        (29.5, 52.0, 5.4, 5.0, 32.0, 'cool'),
        (35.5, 46.0, 5.8, 4.8, 29.0, 'gold'),
        (32.5, 38.0, 4.6, 4.6, 23.5, 'gold'),
        (39.0, 36.0, 4.8, 4.4, 21.0, 'cool'),
        (43.0, 44.0, 5.4, 5.2, 27.0, 'gold'),
        (27.0, 44.0, 4.4, 4.2, 24.5, 'cool'),
        (11.0, 36.0, 3.8, 3.6, 18.0, 'cool'),
        ( 6.8, 34.0, 3.6, 3.6, 15.5, 'gold'),
        (36.5, 58.0, 6.0, 5.8, 35.0, 'gold'),
        (18.5, 64.0, 6.5, 6.0, 42.0, 'gold'),
        (28.0, 66.0, 5.8, 5.4, 36.0, 'cool'),
    ]
    for tid, (tx, ty, tw, td, th, sty) in enumerate(towers):
        z0 = 5.0
        add_box(bm_tglass, (tx, ty, z0 + th * 0.5), (tw, td, th))
        # 顶冠精致发光灯带与少量建筑腰线（主体细密夜景窗格由 Three.js 程序化幕墙贴图精准渲染，绝不泛白糊成块！）
        target_bm = bm_tgold if sty == 'gold' else bm_tcool
        add_box(target_bm, (tx, ty, z0 + th + 0.14), (tw * 0.90, td * 0.90, 0.24))
        add_box(target_bm, (tx, ty - td * 0.506, z0 + th * 0.72), (tw * 0.72, 0.08, 0.16))
        if tid % 2 == 0:
            add_box(target_bm, (tx, ty - td * 0.506, z0 + th * 0.42), (tw * 0.64, 0.08, 0.14))

    # 标志性南山首尔塔（远右高耸，发光观景舱）
    ntx, nty, ntz = 38.5, 60.0, 12.0
    add_tube_along_points(bm_tglass, [(ntx, nty, ntz), (ntx, nty, ntz + 24.0)], [0.85, 0.55], segs=12)
    add_tube_along_points(bm_tglass, [(ntx, nty, ntz + 27.5), (ntx, nty, ntz + 36.0)], [0.35, 0.08], segs=8)
    add_tube_along_points(bm_tcool,  [(ntx, nty, ntz + 23.8), (ntx, nty, ntz + 27.5)], [2.35, 2.05], segs=14)
    add_tube_along_points(bm_tgold,  [(ntx, nty, ntz + 25.0), (ntx, nty, ntz + 26.2)], [2.45, 2.45], segs=14)

    finish_bmesh("Rich_Skyline_Towers", bm_tglass, M['tower_glass'], col, parent=root, smooth=False)
    finish_bmesh("Rich_Skyline_LightsGold", bm_tgold, M['tower_lit_gold'], col, parent=root, smooth=False)
    finish_bmesh("Rich_Skyline_LightsCool", bm_tcool, M['tower_lit_cool'], col, parent=root, smooth=False)

    # 4. 山顶核心：门生黑金庄园与可穿梭进入的 3D 双旋转楼梯宴会大厅！
    #    坐落于高地 (18.5, 36.5, 11.4)，正面面向 -Y（面向汉江、贫民区与怪物！）
    manor = make_empty("Rich_Manor_Root", loc=(18.5, 36.5, 11.4), col=col, parent=root)

    bm_mfloor = bmesh.new()
    bm_mwall  = bmesh.new()
    bm_mgold  = bmesh.new()
    bm_mled   = bmesh.new()
    bm_mglass = bmesh.new()

    # (A) 前庭迎宾石材广场 + 敞开的黑金铁艺门生大门（y = -13.5 .. -5.5）
    add_box(bm_mfloor, (0.0, -4.5, -0.35), (26.0, 26.0, 0.70))
    # 大门两侧黑金大理石门柱（y = -14.0, x = ±6.8）
    for sgn in (-1, 1):
        add_box(bm_mwall, (sgn * 6.8, -14.0, 2.4), (1.8, 1.8, 4.8))
        add_box(bm_mled,  (sgn * 6.8, -14.92, 3.6), (0.65, 0.12, 0.32))
        # 向内敞开的黑金铁艺大门扇
        gx = sgn * 5.6
        gy = -12.6
        add_box(bm_mgold, (gx, gy, 2.1), (0.14, 3.2, 4.0), rot_euler=(0, 0, sgn * 0.35))
        for bar in range(5):
            add_box(bm_mwall, (gx - sgn * 0.05, gy - 1.2 + bar * 0.6, 2.1), (0.10, 0.08, 3.9), rot_euler=(0, 0, sgn * 0.35))
        # 车道暖金地灯柱
        for bi in range(4):
            add_box(bm_mled, (sgn * 4.2, -13.2 + bi * 2.4, 0.45), (0.22, 0.22, 0.85))
    # 大门柱上的立体金色门生徽标
    build_mensheng_emblem_3d("Rich_Gate_Emblem_R", 0.65, (6.8, -15.0, 2.35), (0, 0, 0), M['gold_brushed'], col, manor)
    build_mensheng_emblem_3d("Rich_Gate_Emblem_L", 0.65, (-6.8, -15.0, 2.35), (0, 0, 0), M['gold_brushed'], col, manor)

    # 前庭停放防弹轿车 + 气象车
    build_luxury_vehicles(M, col, manor)

    # (B) 双层高挑黑金宴会大厅建筑外壳（x ∈ [-11, +11], y ∈ [-5.5, +10.5], z ∈ [0, 12.2]）
    # 后墙（带垂直竖向大理石凹槽护墙板，承载巨型门生徽标！）
    add_box(bm_mwall, (0.0, 10.2, 6.1), (22.4, 0.8, 12.2))
    for flute in range(-18, 19):
        add_box(bm_mwall, (flute * 0.56, 9.72, 6.1), (0.26, 0.24, 11.8))
    # 两侧黑金窗框立柱（留出大片全景落地玻璃俯瞰外部夜色与贫民区！）
    for sgn in (-1, 1):
        for py in (-5.2, -1.2, 2.8, 6.8, 10.0):
            add_box(bm_mwall, (sgn * 11.0, py, 6.1), (0.65, 0.65, 12.2))
            add_box(bm_mled,  (sgn * 10.58, py, 3.6), (0.14, 0.14, 1.55))  # 柱面壁灯
        add_box(bm_mglass, (sgn * 11.0, 2.4, 6.1), (0.10, 15.0, 11.8))
    # 正面超大 21 米无柱全景落地玻璃幕墙（仅保留最外侧主柱，彻底零柱挡大厅与双旋转楼梯！）
    for px in (-10.8, 10.8):
        add_box(bm_mwall, (px, -5.2, 6.1), (0.58, 0.58, 12.2))
    # 二层临江悬挑全景观景露台（z = 5.4, y = -5.2..-7.6，供「落地窗回望下城」180° 无遮挡俯瞰贫民区与巨兽！）
    add_box(bm_mwall, (0.0, -6.3, 5.25), (14.4, 2.6, 0.34))
    add_box(bm_mgold, (0.0, -7.52, 6.22), (14.4, 0.08, 0.08)) # 极细黑金观景扶手
    for rx in (-6.8, -3.4, 0.0, 3.4, 6.8):
        add_box(bm_mgold, (rx, -7.52, 5.75), (0.05, 0.05, 0.90))
    add_box(bm_mglass, (0.0, -7.52, 5.75), (14.2, 0.04, 0.88))

    # 奢华叠级挑高金框吊顶
    add_box(bm_mwall, (0.0, 2.5, 12.4), (23.6, 16.8, 0.8))
    add_box(bm_mled,  (0.0, -5.4, 12.1), (22.4, 0.24, 0.20))  # 屋檐外圈克制暖金灯带
    add_box(bm_mgold, (0.0,  2.5, 11.96), (16.2, 10.2, 0.14)) # 天花板黑金拉丝线条（不再整面糊白！）

    # 地面黑金拉丝装饰框线
    add_box(bm_mgold, (0.0, 1.5, 0.02), (10.5, 0.12, 0.04))
    add_box(bm_mgold, (0.0, 1.5, 0.02), (0.12, 8.5, 0.04))

    # (C) 左右对称「黑金大理石双旋转发光楼梯」+ 二层弧形露台！（精确还原即梦画布！）
    # 二层弧形露台 (z = 4.6, y = 4.5..9.8)
    for seg in range(18):
        ang = -math.pi * 0.42 + (math.pi * 0.84) * (seg / 17.0)
        bx = math.sin(ang) * 5.8
        by = 9.4 - math.cos(ang) * 4.4
        add_box(bm_mwall, (bx, by, 4.45), (1.35, 1.85, 0.55), rot_euler=(0, 0, -ang))
        add_box(bm_mgold, (bx, by - 0.85, 5.42), (1.28, 0.10, 0.10), rot_euler=(0, 0, -ang))
        add_box(bm_mgold, (bx, by - 0.85, 4.95), (0.06, 0.06, 0.95))
    add_box(bm_mwall, (0.0, 7.6, 4.45), (10.6, 4.6, 0.55))

    # 左右双侧旋转发光楼梯（每侧 20 级黑大理石踏步 + 耀眼金色 LED 踏步前缘灯条 + 弧形金扶手！）
    for sgn in (-1, 1):
        rail_pts = []
        for step in range(20):
            t = step / 19.0
            # 从前侧 (x=±9.2, y=0.2, z=0.12) 优雅弧旋上升至二层露台两侧 (x=±5.4, y=6.6, z=4.55)
            ang = t * math.pi * 0.62
            sx = sgn * (9.0 - 3.6 * t - 1.1 * math.sin(ang))
            sy = -0.2 + 7.2 * t + 0.8 * math.sin(ang)
            sz = 0.12 + 4.42 * t
            yaw = sgn * (0.35 - 0.85 * t)
            add_box(bm_mwall, (sx, sy, sz), (2.45, 0.56, 0.22), rot_euler=(0, 0, yaw))
            # 踏步下沿发光暖金灯带（还原参考大厅标志性阶梯金光！）
            add_box(bm_mled,  (sx, sy - 0.27, sz + 0.04), (2.42, 0.06, 0.06), rot_euler=(0, 0, yaw))
            # 内侧栏杆立柱与弧形金扶手轨迹
            rx = sx - sgn * 1.12 * math.cos(yaw)
            ry = sy - sgn * 1.12 * math.sin(yaw)
            add_box(bm_mgold, (rx, ry, sz + 0.55), (0.055, 0.055, 0.98))
            rail_pts.append(Vector((rx, ry, sz + 1.04)))
        add_tube_along_points(bm_mgold, rail_pts, [0.065] * len(rail_pts), segs=8)

    finish_bmesh("Rich_Ballroom_Floor", bm_mfloor, M['marble_black'], col, parent=manor, smooth=False)
    finish_bmesh("Rich_Ballroom_Walls", bm_mwall, M['marble_wall'], col, parent=manor, smooth=False)
    finish_bmesh("Rich_Ballroom_GoldTrim", bm_mgold, M['gold_brushed'], col, parent=manor, smooth=True)
    finish_bmesh("Rich_Ballroom_GoldLED", bm_mled, M['gold_led'], col, parent=manor, smooth=False)
    finish_bmesh("Rich_Ballroom_Glass", bm_mglass, M['glass_clear'], col, parent=manor, smooth=False)

    # (D) 后墙中央巨型 3D 立体暗金「门生」浮雕徽标（z = 8.4, y = 9.4）
    build_mensheng_emblem_3d("Rich_Mensheng_Emblem_Main", 2.35, (0.0, 9.38, 8.35), (0, 0, 0), M['gold_brushed'], col, manor)

    # (E) 112 根精致垂坠香槟水晶雨帘吊灯（收细水晶丝、提亮下端菱珠，根根分明绝不糊白！）
    bm_ch1 = bmesh.new()
    bm_ch2 = bmesh.new()
    for side_idx, cx_center in enumerate([-5.2, 5.2]):
        bm_t = bm_ch1 if side_idx == 0 else bm_ch2
        for ci in range(56):
            a = ci * 2.39996
            r = 0.40 + math.sqrt(ci / 56.0) * 3.45
            lx = cx_center + math.cos(a) * r
            ly = 1.6 + math.sin(a) * r * 1.05
            drop_len = 1.5 + 2.4 * (1.0 - r / 3.9) + (ci % 5) * 0.24
            z_top = 11.95
            z_bot = z_top - drop_len
            add_tube_along_points(bm_t, [(lx, ly, z_top), (lx, ly, z_bot)], [0.018, 0.030], segs=5)
    finish_bmesh("Rich_Chandelier_Left", bm_ch1, M['crystal_drop'], col, parent=manor, smooth=True)
    finish_bmesh("Rich_Chandelier_Right", bm_ch2, M['crystal_drop'], col, parent=manor, smooth=True)

    # (F) 8 组（16 位）3D 华尔兹起舞面具宾客（真正载歌载舞的富人区晚宴舞池！）
    couple_specs = [
        ("Rich_Couple_01", (-2.6,  0.6, 0.0),  0.4, M['gown_crimson']),
        ("Rich_Couple_02", ( 2.5,  0.9, 0.0), -0.8, M['gown_champagne']),
        ("Rich_Couple_03", ( 0.0,  2.8, 0.0),  1.2, M['gown_navy']),
        ("Rich_Couple_04", (-4.8,  2.6, 0.0), -0.3, M['gown_champagne']),
        ("Rich_Couple_05", ( 4.7,  2.9, 0.0),  2.1, M['gown_crimson']),
        ("Rich_Couple_06", (-1.8, -2.2, 0.0),  0.9, M['gown_navy']),
        ("Rich_Couple_07", ( 2.1, -2.1, 0.0), -1.4, M['gown_crimson']),
        ("Rich_Couple_08", ( 0.1, -0.4, 0.0),  2.6, M['gown_champagne']),
    ]
    for cname, cloc, cyaw, gmat in couple_specs:
        build_dancing_couple(cname, cloc, cyaw, gmat, M, col, manor)

    # 宴会大厅香槟圆桌与金色烛光
    bm_tbl = bmesh.new()
    bm_cnd = bmesh.new()
    for tx, ty in [(-8.2, -2.2), (8.2, -2.2), (-8.4, 2.2), (8.4, 2.2)]:
        add_tube_along_points(bm_tbl, [(tx, ty, 0.0), (tx, ty, 1.02)], [0.42, 0.56], segs=12)
        add_box(bm_cnd, (tx, ty, 1.15), (0.16, 0.16, 0.24))
    finish_bmesh("Rich_Cocktail_Tables", bm_tbl, M['suit_velvet'], col, parent=manor)
    finish_bmesh("Rich_Table_Candles", bm_cnd, M['gold_led'], col, parent=manor)

    # (G) 二层露台中央：3D 黑金面具领袖（幕后 BOSS）与左右武装门生卫队！
    boss_piv = make_empty("Rich_Boss_Leader", loc=(0.0, 5.8, 4.72), col=col, parent=manor)
    bm_boss = bmesh.new()
    bm_bmask = bmesh.new()
    # 长款定制黑色大衣廓形
    add_tube_along_points(bm_boss, [(0, 0, 0.08), (0, 0, 0.65), (0, 0, 1.15), (0, 0, 1.56)], [0.36, 0.26, 0.20, 0.28], segs=12)
    bmesh.ops.create_uvsphere(bm_boss, u_segments=12, v_segments=10, radius=0.125, matrix=Matrix.Translation(Vector((0, 0, 1.76))))
    add_box(bm_bmask, (0.0, -0.115, 1.77), (0.16, 0.04, 0.20))
    finish_bmesh("Rich_Boss_Coat", bm_boss, M['suit_velvet'], col, parent=boss_piv)
    finish_bmesh("Rich_Boss_GoldMask", bm_bmask, M['mask_gold'], col, parent=boss_piv)

    for sgn, nm in [(-1, "Rich_Guard_L"), (1, "Rich_Guard_R")]:
        gp = make_empty(nm, loc=(sgn * 2.4, 6.2, 4.72), col=col, parent=manor)
        bm_gd = bmesh.new()
        add_tube_along_points(bm_gd, [(0, 0, 0.0), (0, 0, 0.95), (0, 0, 1.54)], [0.22, 0.19, 0.27], segs=10)
        bmesh.ops.create_uvsphere(bm_gd, u_segments=10, v_segments=8, radius=0.12, matrix=Matrix.Translation(Vector((0, 0, 1.74))))
        finish_bmesh(f"{nm}_Armor", bm_gd, M['suit_velvet'], col, parent=gp)

    # (H) 载歌载舞动态探照光束与大厅舞池旋转金光柱（Three.js 实时旋转扫射！）
    # 屋顶 4 道高空庆典探照光束（在总览视角极其抢眼！）
    beam_origins = [
        ("Rich_Searchlight_01", (-10.5, -4.5, 12.6), (0.35, -0.25, 0.0)),
        ("Rich_Searchlight_02", ( 10.5, -4.5, 12.6), (0.30,  0.28, 0.0)),
        ("Rich_Searchlight_03", ( -4.0,  8.5, 12.6), (-0.28, -0.20, 0.0)),
        ("Rich_Searchlight_04", (  6.5,  8.5, 12.6), (-0.32,  0.24, 0.0)),
    ]
    for bnm, bloc, brot in beam_origins:
        bpiv = make_empty(bnm, loc=bloc, rot=brot, col=col, parent=manor)
        bm_b = bmesh.new()
        bmesh.ops.create_cone(bm_b, cap_ends=False, segments=14, radius1=0.32, radius2=2.8, depth=26.0,
                              matrix=Matrix.Translation(Vector((0, 0, 13.0))))
        finish_bmesh(f"{bnm}_Cone", bm_b, M['party_beam'], col, parent=bpiv, smooth=True)

    # 宴会厅内部 2 道从吊顶斜射舞池的金色聚光束
    for idx, (px, py) in enumerate([(-4.5, 0.8), (4.5, 0.8)]):
        ppiv = make_empty(f"Rich_PartyBeam_{idx+1:02d}", loc=(px, py, 11.6), col=col, parent=manor)
        bm_pb = bmesh.new()
        bmesh.ops.create_cone(bm_pb, cap_ends=False, segments=14, radius1=2.4, radius2=0.35, depth=11.4,
                              matrix=Matrix.Translation(Vector((0, 0, -5.7))))
        finish_bmesh(f"Rich_PartyBeam_{idx+1:02d}_Cone", bm_pb, M['party_beam'], col, parent=ppiv, smooth=True)

    return root


# =============================================================================
# 6. 装配主流程 + 预览摄像机/布光 + 导出 .blend & .glb
# =============================================================================
def build_all():
    reset_scene()
    M = create_materials()

    col_cells   = new_collection("01_Cells_And_Tendrils")
    col_monster = new_collection("02_Crimson_Monster")
    col_slum    = new_collection("03_Slum_District")
    col_rich    = new_collection("04_Rich_District")
    col_cam     = new_collection("05_Camera_Lights")

    build_cells_and_tendrils(M, col_cells)
    build_crimson_monster(M, col_monster)
    build_slum_district(M, col_slum)
    build_rich_district(M, col_rich)

    # 设置 Blender 内置预览相机（方便我们在 Blender 中也直接确认主视觉构图！）
    cam_data = bpy.data.cameras.new("OverviewCam")
    cam_data.lens = 30.0
    cam_data.clip_end = 300.0
    cam_obj = bpy.data.objects.new("OverviewCam", cam_data)
    col_cam.objects.link(cam_obj)
    cam_pos = Vector((0.0, -24.5, 11.8))
    cam_tgt = Vector((1.6,   4.0,  9.2))
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (cam_tgt - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_obj

    # 统计面数
    total_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    total_objs  = len(bpy.data.objects)
    print(f"[YUJIN v2] Built {total_objs} objects, {total_polys} polygons.")

    # 保存 .blend
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"[YUJIN v2] Saved blend -> {OUT_BLEND}")

    # 导出标准 glTF Binary (.glb) 供 Three.js 加载
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format='GLB',
        use_selection=False,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_lights=False,
        export_cameras=False,
        export_yup=True,
    )
    print(f"[YUJIN v2] Exported GLB -> {OUT_GLB}")


if __name__ == "__main__":
    build_all()
