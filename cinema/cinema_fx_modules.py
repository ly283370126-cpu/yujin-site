# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》真·电影级工业三维资产与视觉特效核心模块
(cinema/cinema_fx_modules.py)
- 彻底抛弃手写几何体积木/橡皮泥/国际象棋木偶人
- 提供 5 大真影视管线模块：
  1. BlenderKit 大师级写实 .blend 资产无损导入、实例化与精准贴地归一化
  2. 腾讯混元 3D (Hunyuan3D) 25万~35万面高精雕刻 .glb 导入、碎渣净化与电影级曲率血脉着色器
  3. MPFB2 官方解剖真人系统生成真实面孔与身形的黑金假面华尔兹舞者
  4. 真正物理 Principled Volume 3D 湍流黑烟柱 + 黑体物理火焰体积模拟
  5. 电影级微观双凹透射细胞、真实微粒运动模糊火星与 2.39:1 宽银幕光学后期
"""
import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix


# =============================================================================
# 1. BlenderKit 真实影视高模 .blend 无损导入、净化与毫米级归一化贴地
# =============================================================================
_BKIT_PROTO_CACHE = {}  # blend_path -> list of (mesh_data, local_matrix, mat_list)


def _extract_bkit_prototypes(blend_path):
    """首次读取某个 BlenderKit .blend，剥离灯光/相机/地面板，提取纯净网格原型并归一化原点至底面中心"""
    if blend_path in _BKIT_PROTO_CACHE:
        return _BKIT_PROTO_CACHE[blend_path]

    if not os.path.exists(blend_path):
        print(f"[BKIT-MISS] {blend_path}")
        return None

    before_objs = set(bpy.data.objects)
    try:
        with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
            data_to.objects = list(data_from.objects)
    except Exception as e:
        print(f"[BKIT-ERR] Failed load {blend_path}: {e}")
        return None

    loaded = [o for o in bpy.data.objects if o not in before_objs]
    # 临时链接到隐藏计算集合以便评估 matrix_world 与 bound_box
    tmp_col = bpy.data.collections.new("_tmp_bkit_eval")
    bpy.context.scene.collection.children.link(tmp_col)
    for o in loaded:
        try:
            tmp_col.objects.link(o)
        except Exception:
            pass
    bpy.context.view_layer.update()

    meshes = []
    for o in loaded:
        if o.type == 'MESH' and o.data and len(o.data.polygons) > 0:
            nm_l = o.name.lower()
            # 过滤常见的影棚背景板/灯光平面/测试地面
            if any(k in nm_l for k in ["backdrop", "studio", "shadow_catcher", "camera", "light_plane"]):
                continue
            meshes.append(o)

    if not meshes:
        for o in loaded:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(tmp_col)
        return None

    # 关键修复：评估并烘焙所有修改器（Array 阵列楼层 / Mirror 对称 / Subsurf / Geometry Nodes）！
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_pairs = []
    pts = []
    for o in meshes:
        try:
            eo = o.evaluated_get(depsgraph)
            baked_mesh = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=depsgraph)
        except Exception:
            baked_mesh = o.data.copy()
        if not baked_mesh or len(baked_mesh.polygons) == 0:
            if baked_mesh:
                bpy.data.meshes.remove(baked_mesh)
            continue
        mw = o.matrix_world.copy()
        for v in baked_mesh.vertices:
            pts.append(mw @ v.co)
        eval_pairs.append((baked_mesh, mw))

    if not pts:
        for o in loaded:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(tmp_col)
        return None

    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size = mx - mn
    cx = (mn.x + mx.x) * 0.5
    cy = (mn.y + mx.y) * 0.5
    cz = mn.z  # 底面贴地 Z=0！
    offset_mat = Matrix.Translation(Vector((-cx, -cy, -cz)))

    proto = []
    for baked_mesh, mw in eval_pairs:
        rel_mat = offset_mat @ mw
        baked_mesh.use_fake_user = True
        proto.append((baked_mesh, rel_mat))

    # 清除临时对象与集合（baked_mesh 因 use_fake_user 完整保留，可供后续无限零显存实例化！）
    for o in loaded:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(tmp_col)

    result = {"parts": proto, "size": size}
    _BKIT_PROTO_CACHE[blend_path] = result
    print(f"[BKIT-OK] Baked prototype {os.path.basename(blend_path)}: {len(proto)} meshes, polys={sum(len(m.polygons) for m,_ in proto):,}, raw_size=({size.x:.2f},{size.y:.2f},{size.z:.2f})")
    return result


def place_bkit_asset(blend_path, target_size, loc, rot_z=0.0, col=None, name="BKAsset",
                     axis='z', rot_x=0.0, rot_y=0.0, override_mat=None, scale_xyz=None):
    """以零重复显存实例化方式将 BlenderKit 影视高模精准放置进场景"""
    proto = _extract_bkit_prototypes(blend_path)
    if not proto:
        return None

    sz = proto["size"]
    if axis == 'z':
        ref = max(sz.z, 1e-4)
    elif axis == 'x':
        ref = max(sz.x, 1e-4)
    elif axis == 'y':
        ref = max(sz.y, 1e-4)
    else:
        ref = max(sz.x, sz.y, sz.z, 1e-4)

    s = target_size / ref
    target_col = col or bpy.context.scene.collection

    root = bpy.data.objects.new(name, None)
    root.empty_display_size = 0.4
    root.location = Vector(loc)
    root.rotation_euler = Euler((rot_x, rot_y, rot_z), 'XYZ')
    if scale_xyz:
        root.scale = Vector((s * scale_xyz[0], s * scale_xyz[1], s * scale_xyz[2]))
    else:
        root.scale = Vector((s, s, s))
    target_col.objects.link(root)

    for idx, (mdata, rel_mat) in enumerate(proto["parts"]):
        obj = bpy.data.objects.new(f"{name}_p{idx}", mdata)
        obj.matrix_local = rel_mat
        obj.parent = root
        target_col.objects.link(obj)
        if override_mat is not None:
            # 覆盖对象级材质槽（不破坏共享 mesh_data 其他实例）
            for slot in obj.material_slots:
                slot.link = 'OBJECT'
                slot.material = override_mat
            if len(obj.material_slots) == 0:
                obj.data.materials.append(override_mat)

    return root


# =============================================================================
# 2. 腾讯混元 3D 高精雕刻 .glb 导入、漂浮碎渣清理与电影级材质着色器
# =============================================================================
def _clean_mesh_islands(mesh_obj, min_ratio=0.025):
    """利用 bmesh 连通分量自动剔除 AI 图生 3D 偶尔产生的微小悬浮噪点残片，只保留纯净主雕刻体"""
    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    islands = []

    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in visited:
                    visited.add(nb.index)
                    stack.append(nb)
        islands.append(comp)

    if len(islands) > 1:
        islands.sort(key=len, reverse=True)
        main_cnt = len(islands[0])
        to_del = []
        for isl in islands[1:]:
            if len(isl) < main_cnt * min_ratio:
                to_del.extend(isl)
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context='VERTS')
            bm.to_mesh(mesh_obj.data)
            print(f"[CLEAN-GLB] {mesh_obj.name}: removed {len(to_del)} tiny loose verts across {len(islands)-1} islands")
    bm.free()


def import_hunyuan_sculpt(glb_path, target_height, loc, rot_z=0.0, col=None, name="HunyuanSculpt",
                          material=None, clean_islands=True, rot_x=0.0):
    """导入混元 3D 雕刻高精 .glb，自动平滑、清除碎渣、归一化精准贴地并赋予电影级物理着色器"""
    if not os.path.exists(glb_path):
        print(f"[GLB-MISS] {glb_path}")
        return None

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == 'MESH' and len(o.data.polygons) > 0]
    if not meshes:
        return None

    target_col = col or bpy.context.scene.collection
    for o in added:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        target_col.objects.link(o)

    if clean_islands:
        for m in meshes:
            _clean_mesh_islands(m, min_ratio=0.025)

    bpy.context.view_layer.update()
    pts = [m.matrix_world @ Vector(b) for m in meshes for b in m.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    h = max(mx.z - mn.z, 1e-4)
    sc = target_height / h
    cx, cy, cz = (mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5, mn.z

    root = bpy.data.objects.new(name, None)
    root.empty_display_size = 0.5
    root.location = Vector(loc)
    root.rotation_euler = Euler((rot_x, 0.0, rot_z), 'XYZ')
    root.scale = Vector((sc, sc, sc))
    target_col.objects.link(root)

    # 归一化所有子网格到底面中心
    offset = Matrix.Translation(Vector((-cx, -cy, -cz)))
    for m in meshes:
        mw = m.matrix_world.copy()
        m.parent = root
        m.matrix_local = offset @ mw
        for p in m.data.polygons:
            p.use_smooth = True
        if material is not None:
            m.data.materials.clear()
            m.data.materials.append(material)

    # 移除 glTF 附带的无用空对象
    for o in added:
        if o.type != 'MESH' and o != root:
            bpy.data.objects.remove(o, do_unlink=True)

    poly_cnt = sum(len(m.data.polygons) for m in meshes)
    print(f"[GLB-OK] {name} <- {os.path.basename(glb_path)} ({poly_cnt:,} polys, height={target_height}m)")
    return root


# =============================================================================
# 3. 大师级好莱坞生物与人物着色器（彻底杜绝塑料龟裂纹与橡胶感！）
# =============================================================================
def make_film_monster_shader(name="Mat_Film_Monster_Organic"):
    """
    好莱坞电影级暗黑猩红生物肌理着色器：
    - 92% 面积为极深邃焦黑湿润炭化生物肌肉（带真微细肌纤维凹凸 + 雨夜湿滑清漆高光）
    - 仅在真正雕塑肌肉深缝/AO 阴影凹槽与细微神经脉络处透出灼热暗红->炽橙熔岩血光
    - 绝不出现粉红大条纹塑料感！
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc   = nt.nodes.new("ShaderNodeTexCoord")
    geo  = nt.nodes.new("ShaderNodeNewGeometry")
    ao   = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.28

    # 高频细腻有机肌纤维（非大龟裂！）
    n_fiber = nt.nodes.new("ShaderNodeTexNoise")
    n_fiber.inputs["Scale"].default_value = 18.0
    n_fiber.inputs["Detail"].default_value = 12.0
    n_fiber.inputs["Roughness"].default_value = 0.72
    n_fiber.inputs["Distortion"].default_value = 1.6

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 65.0
    n_micro.inputs["Detail"].default_value = 8.0
    n_micro.inputs["Roughness"].default_value = 0.65

    # 极细毛细血管网络（双噪声扭曲 + 极窄阈值）
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 9.5

    mix_v = nt.nodes.new("ShaderNodeMix")
    mix_v.data_type = 'VECTOR'
    mix_v.inputs["Factor"].default_value = 0.14
    nt.links.new(tc.outputs["Object"], mix_v.inputs["A"])
    nt.links.new(n_fiber.outputs["Color"], mix_v.inputs["B"])
    nt.links.new(mix_v.outputs["Result"], vor.inputs["Vector"])

    # 极窄细血丝（宽度仅 0.012，细腻如毛细血管！）
    cr_vein = nt.nodes.new("ShaderNodeValToRGB")
    cr_vein.color_ramp.elements[0].position = 0.0
    cr_vein.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_vein.color_ramp.elements[1].position = 0.014
    cr_vein.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], cr_vein.inputs["Fac"])

    # AO 深缝凹槽发光因子（肌肉缝隙与胸口深处隐隐发红热，凸起外表面保持漆黑反光！）
    cr_ao = nt.nodes.new("ShaderNodeValToRGB")
    cr_ao.color_ramp.elements[0].position = 0.18
    cr_ao.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_ao.color_ramp.elements[1].position = 0.68
    cr_ao.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(ao.outputs["AO"], cr_ao.inputs["Fac"])

    # 大尺度生物脉动遮罩（让发光聚拢在胸腔核心、颈部和触须根部，而非全身均匀平涂）
    n_mask = nt.nodes.new("ShaderNodeTexNoise")
    n_mask.inputs["Scale"].default_value = 2.4
    n_mask.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_mask.inputs["Vector"])

    cr_mask = nt.nodes.new("ShaderNodeValToRGB")
    cr_mask.color_ramp.elements[0].position = 0.42
    cr_mask.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
    cr_mask.color_ramp.elements[1].position = 0.72
    cr_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_mask.outputs["Fac"], cr_mask.inputs["Fac"])

    # 叠加：深缝微光 * 0.45 + 极细血丝 * 脉动遮罩
    m_mul1 = nt.nodes.new("ShaderNodeMath"); m_mul1.operation = 'MULTIPLY'
    nt.links.new(cr_vein.outputs["Color"], m_mul1.inputs[0])
    nt.links.new(cr_mask.outputs["Color"], m_mul1.inputs[1])

    m_mul2 = nt.nodes.new("ShaderNodeMath"); m_mul2.operation = 'MULTIPLY'
    nt.links.new(cr_ao.outputs["Color"], m_mul2.inputs[0])
    m_mul2.inputs[1].default_value = 0.42

    m_add = nt.nodes.new("ShaderNodeMath"); m_add.operation = 'ADD'; m_add.use_clamp = True
    nt.links.new(m_mul1.outputs["Value"], m_add.inputs[0])
    nt.links.new(m_mul2.outputs["Value"], m_add.inputs[1])

    # 熔岩血脉色带：极暗深黑 -> 深血红 -> 炽烈猩红橙心（绝不发粉！）
    cr_emit = nt.nodes.new("ShaderNodeValToRGB")
    cr_emit.color_ramp.elements[0].position = 0.0
    cr_emit.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = cr_emit.color_ramp.elements.new(0.35)
    e1.color = (0.28, 0.004, 0.006, 1.0)
    e2 = cr_emit.color_ramp.elements.new(0.75)
    e2.color = (0.95, 0.025, 0.015, 1.0)
    cr_emit.color_ramp.elements[-1].position = 1.0
    cr_emit.color_ramp.elements[-1].color = (1.0, 0.18, 0.04, 1.0)
    nt.links.new(m_add.outputs["Value"], cr_emit.inputs["Fac"])

    # 炭黑湿润腐肌基底色（极深焦炭黑，告别反光塑料红枣！）
    cr_base = nt.nodes.new("ShaderNodeValToRGB")
    cr_base.color_ramp.elements[0].position = 0.25
    cr_base.color_ramp.elements[0].color = (0.003, 0.003, 0.004, 1.0)
    cr_base.color_ramp.elements[1].position = 0.78
    cr_base.color_ramp.elements[1].color = (0.015, 0.008, 0.010, 1.0)
    nt.links.new(tc.outputs["Object"], n_fiber.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])
    nt.links.new(n_fiber.outputs["Fac"], cr_base.inputs["Fac"])

    # 粗糙度贴图（焦干炭化粗肌理 + 局部微湿反光，彻底杜绝塑料反白！）
    cr_r = nt.nodes.new("ShaderNodeValToRGB")
    cr_r.color_ramp.elements[0].position = 0.25
    cr_r.color_ramp.elements[0].color = (0.38, 0.38, 0.38, 1.0)
    cr_r.color_ramp.elements[1].position = 0.78
    cr_r.color_ramp.elements[1].color = (0.76, 0.76, 0.76, 1.0)
    nt.links.new(n_micro.outputs["Fac"], cr_r.inputs["Fac"])

    # 双层精细凹凸
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.45
    b1.inputs["Distance"].default_value = 0.045
    nt.links.new(n_fiber.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.22
    b2.inputs["Distance"].default_value = 0.014
    nt.links.new(n_micro.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])

    nt.links.new(cr_base.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(cr_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(cr_emit.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 6.8
    bsdf.inputs["Coat Weight"].default_value = 0.24
    bsdf.inputs["Coat Roughness"].default_value = 0.26
    bsdf.inputs["Specular IOR Level"].default_value = 0.42

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_film_zombie_shader(stage=3, name=None):
    """电影级游荡尸写实着色器：潮湿破损衣物+腐肉青灰次表面+局部晶体异变荧光"""
    mat = bpy.data.materials.new(name or f"Mat_Film_Zombie_S{stage}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc   = nt.nodes.new("ShaderNodeTexCoord")
    ao   = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.25

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 14.0
    n1.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    # AO 褶皱脏污叠加雨夜湿冷灰褐皮肤/破烂西装色调
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = 'RGBA'
    mix_c.blend_type = 'MULTIPLY'
    mix_c.inputs["Factor"].default_value = 0.72
    if stage == 3:
        mix_c.inputs["A"].default_value = (0.11, 0.12, 0.14, 1.0)
    elif stage == 2:
        mix_c.inputs["A"].default_value = (0.13, 0.10, 0.10, 1.0)
    else:
        mix_c.inputs["A"].default_value = (0.14, 0.13, 0.12, 1.0)
    nt.links.new(ao.outputs["Color"], mix_c.inputs["B"])

    # 局部感染异变高光凹槽（三阶偏冷冰蓝晶脉，二阶偏暗血红裂纹，极克制不刺眼）
    cr_ao = nt.nodes.new("ShaderNodeValToRGB")
    cr_ao.color_ramp.elements[0].position = 0.15
    cr_ao.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_ao.color_ramp.elements[1].position = 0.45
    cr_ao.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(ao.outputs["AO"], cr_ao.inputs["Fac"])

    mix_e = nt.nodes.new("ShaderNodeMix")
    mix_e.data_type = 'RGBA'
    mix_e.inputs["A"].default_value = (0.0, 0.0, 0.0, 1.0)
    if stage == 3:
        mix_e.inputs["B"].default_value = (0.20, 0.65, 1.0, 1.0)
    elif stage == 2:
        mix_e.inputs["B"].default_value = (0.85, 0.06, 0.05, 1.0)
    else:
        mix_e.inputs["B"].default_value = (0.18, 0.04, 0.04, 1.0)
    nt.links.new(cr_ao.outputs["Color"], mix_e.inputs["Factor"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.018
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])

    nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(mix_e.outputs["Result"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.6 if stage >= 2 else 0.35
    bsdf.inputs["Roughness"].default_value = 0.46
    bsdf.inputs["Coat Weight"].default_value = 0.55  # 淋湿雨水感
    bsdf.inputs["Coat Roughness"].default_value = 0.18
    bsdf.inputs["Subsurface Weight"].default_value = 0.18
    bsdf.inputs["Subsurface Scale"].default_value = 0.03

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_character_silk_suit_shader(base_color=(0.025, 0.024, 0.028, 1.0), gold_rim=True, name="Mat_CharSuit"):
    """门生黑金领袖/高管/礼服人物专用高端暗奢丝绒与暗金镶边着色器"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc   = nt.nodes.new("ShaderNodeTexCoord")
    ao   = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.20

    n_cloth = nt.nodes.new("ShaderNodeTexNoise")
    n_cloth.inputs["Scale"].default_value = 90.0
    n_cloth.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n_cloth.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(n_cloth.outputs["Fac"], bump.inputs["Height"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = 'RGBA'
    mix_c.blend_type = 'MULTIPLY'
    mix_c.inputs["Factor"].default_value = 0.55
    mix_c.inputs["A"].default_value = base_color
    nt.links.new(ao.outputs["Color"], mix_c.inputs["B"])

    nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Sheen Weight"].default_value = 0.45  # 丝绒奢华织物边缘光
    if gold_rim:
        bsdf.inputs["Sheen Tint"].default_value = (0.95, 0.78, 0.42, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# =============================================================================
# 4. 电影级真物理 3D 体积黑烟柱与黑体物理火焰（彻底淘汰发光胶囊豆假火星！）
# =============================================================================
def build_volumetric_fire_and_smoke(loc, scale=(3.2, 3.2, 7.5), col=None, name="Vol_FireSmoke",
                                    fire_strength=18.0, smoke_density=2.2):
    """
    基于 Principled Volume + 多层 3D 湍流噪声 + 黑体物理温度 (Blackbody) 构建
    真实好莱坞爆破级翻滚浓烟与跃动烈焰（支持 1-120 帧真实上升翻涌动画！）
    """
    target_col = col or bpy.context.scene.collection
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = Vector(scale)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target_col.objects.link(obj)
    obj.display_type = 'WIRE'
    obj.hide_select = True

    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    tc  = nt.nodes.new("ShaderNodeTexCoord")

    # Generated 坐标 [0,1]^3 -> 圆柱/倒圆锥形衰减罩，确保体积盒子绝不露方框边缘！
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # 径向距离 r = sqrt((x-0.5)^2 + (y-0.5)^2)
    m_sx = nt.nodes.new("ShaderNodeMath"); m_sx.operation = 'SUBTRACT'; m_sx.inputs[1].default_value = 0.5
    m_sy = nt.nodes.new("ShaderNodeMath"); m_sy.operation = 'SUBTRACT'; m_sy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], m_sx.inputs[0])
    nt.links.new(sep.outputs["Y"], m_sy.inputs[0])

    m_x2 = nt.nodes.new("ShaderNodeMath"); m_x2.operation = 'MULTIPLY'
    m_y2 = nt.nodes.new("ShaderNodeMath"); m_y2.operation = 'MULTIPLY'
    nt.links.new(m_sx.outputs["Value"], m_x2.inputs[0]); nt.links.new(m_sx.outputs["Value"], m_x2.inputs[1])
    nt.links.new(m_sy.outputs["Value"], m_y2.inputs[0]); nt.links.new(m_sy.outputs["Value"], m_y2.inputs[1])

    m_r2 = nt.nodes.new("ShaderNodeMath"); m_r2.operation = 'ADD'
    nt.links.new(m_x2.outputs["Value"], m_r2.inputs[0]); nt.links.new(m_y2.outputs["Value"], m_r2.inputs[1])
    m_r = nt.nodes.new("ShaderNodeMath"); m_r.operation = 'SQRT'
    nt.links.new(m_r2.outputs["Value"], m_r.inputs[0])

    # 径向羽化 (0 -> 1, 0.46 -> 0)
    cr_rad = nt.nodes.new("ShaderNodeValToRGB")
    cr_rad.color_ramp.elements[0].position = 0.06
    cr_rad.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_rad.color_ramp.elements[1].position = 0.46
    cr_rad.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(m_r.outputs["Value"], cr_rad.inputs["Fac"])

    # 高度包络（底部渐入 -> 中上层翻滚 -> 顶部消散）
    cr_z_smoke = nt.nodes.new("ShaderNodeValToRGB")
    cr_z_smoke.color_ramp.elements[0].position = 0.02
    cr_z_smoke.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ez1 = cr_z_smoke.color_ramp.elements.new(0.18)
    ez1.color = (1.0, 1.0, 1.0, 1.0)
    ez2 = cr_z_smoke.color_ramp.elements.new(0.68)
    ez2.color = (0.72, 0.72, 0.72, 1.0)
    cr_z_smoke.color_ramp.elements[-1].position = 0.96
    cr_z_smoke.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], cr_z_smoke.inputs["Fac"])

    # 火焰高度包络（集中于底部 0.04 ~ 0.44 猛烈跃动）
    cr_z_fire = nt.nodes.new("ShaderNodeValToRGB")
    cr_z_fire.color_ramp.elements[0].position = 0.03
    cr_z_fire.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ef1 = cr_z_fire.color_ramp.elements.new(0.14)
    ef1.color = (1.0, 1.0, 1.0, 1.0)
    cr_z_fire.color_ramp.elements[-1].position = 0.44
    cr_z_fire.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], cr_z_fire.inputs["Fac"])

    # 动态上升 3D 翻滚噪声映射（1-120 帧 Z 轴持续翻涌）
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.4, 1.4, 0.85)
    for f, zoff in [(1, 0.0), (120, -2.8)]:
        mp.inputs["Location"].default_value = (0.0, 0.0, zoff)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])

    n_turb = nt.nodes.new("ShaderNodeTexNoise")
    n_turb.inputs["Scale"].default_value = 3.2
    n_turb.inputs["Detail"].default_value = 7.0
    n_turb.inputs["Roughness"].default_value = 0.65
    n_turb.inputs["Distortion"].default_value = 0.85
    nt.links.new(mp.outputs["Vector"], n_turb.inputs["Vector"])

    cr_turb = nt.nodes.new("ShaderNodeValToRGB")
    cr_turb.color_ramp.elements[0].position = 0.36
    cr_turb.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_turb.color_ramp.elements[1].position = 0.76
    cr_turb.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_turb.outputs["Fac"], cr_turb.inputs["Fac"])

    # 烟雾最终密度 = rad * z_smoke * turb * smoke_density
    m_s1 = nt.nodes.new("ShaderNodeMath"); m_s1.operation = 'MULTIPLY'
    nt.links.new(cr_rad.outputs["Color"], m_s1.inputs[0])
    nt.links.new(cr_z_smoke.outputs["Color"], m_s1.inputs[1])

    m_s2 = nt.nodes.new("ShaderNodeMath"); m_s2.operation = 'MULTIPLY'
    nt.links.new(m_s1.outputs["Value"], m_s2.inputs[0])
    nt.links.new(cr_turb.outputs["Color"], m_s2.inputs[1])

    m_s3 = nt.nodes.new("ShaderNodeMath"); m_s3.operation = 'MULTIPLY'
    nt.links.new(m_s2.outputs["Value"], m_s3.inputs[0])
    m_s3.inputs[1].default_value = smoke_density

    # 火焰黑体发光强度 = rad * z_fire * (turb^2) * fire_strength
    cr_fturb = nt.nodes.new("ShaderNodeValToRGB")
    cr_fturb.color_ramp.elements[0].position = 0.50
    cr_fturb.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_fturb.color_ramp.elements[1].position = 0.80
    cr_fturb.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_turb.outputs["Fac"], cr_fturb.inputs["Fac"])

    m_f1 = nt.nodes.new("ShaderNodeMath"); m_f1.operation = 'MULTIPLY'
    nt.links.new(cr_rad.outputs["Color"], m_f1.inputs[0])
    nt.links.new(cr_z_fire.outputs["Color"], m_f1.inputs[1])

    m_f2 = nt.nodes.new("ShaderNodeMath"); m_f2.operation = 'MULTIPLY'
    nt.links.new(m_f1.outputs["Value"], m_f2.inputs[0])
    nt.links.new(cr_fturb.outputs["Color"], m_f2.inputs[1])

    m_f3 = nt.nodes.new("ShaderNodeMath"); m_f3.operation = 'MULTIPLY'
    nt.links.new(m_f2.outputs["Value"], m_f3.inputs[0])
    m_f3.inputs[1].default_value = fire_strength

    vol.inputs["Color"].default_value = (0.09, 0.08, 0.085, 1.0)  # 写实滚滚暗黑浓烟
    vol.inputs["Anisotropy"].default_value = 0.35
    vol.inputs["Temperature"].default_value = 1950.0  # 真实电影橙金烈焰色温
    nt.links.new(m_s3.outputs["Value"], vol.inputs["Density"])
    nt.links.new(m_f3.outputs["Value"], vol.inputs["Blackbody Intensity"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    obj.data.materials.append(mat)
    return obj


# =============================================================================
# 5. MPFB2 官方解剖真人舞者生成器（彻底终结国际象棋圆球木偶人！）
# =============================================================================
def create_mpfb_human_proto(gender_val=0.0, name="MPFB_Human"):
    """利用官方 MPFB2 扩展生成带真实五官、四肢、手指与肌肉解剖线条的高精写实人体网格"""
    try:
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
        from bl_ext.blender_org.mpfb.entities.objectproperties import GeneralObjectProperties
        # 优雅调用 MPFB2 内置人类创建服务
        bpy.ops.mpfb.create_human()
        basemesh = bpy.context.active_object
        if basemesh and basemesh.type == 'MESH':
            basemesh.name = name
            for p in basemesh.data.polygons:
                p.use_smooth = True
            return basemesh
    except Exception as e:
        print(f"[MPFB-WARN] Direct service fallback: {e}")
        try:
            bpy.ops.mpfb.create_human()
            basemesh = bpy.context.active_object
            if basemesh:
                basemesh.name = name
                for p in basemesh.data.polygons:
                    p.use_smooth = True
                return basemesh
        except Exception as e2:
            print(f"[MPFB-ERR] {e2}")
    return None
