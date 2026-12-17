# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》1:1 复刻动态巨兽与细胞全解析 Blender 展示台
(cinema_v3_replica/open_replica_showcase.py)
- 自动切至 Cam_Replica_16x9 1:1 基准重合机位，按空格直接观看巨兽呼吸、转头、触须狂舞、利爪微动与细胞悬浮动画
- 右侧面板「雨烬1:1复刻」提供：4 大解析机位一键切换、1:1 原图半透明叠底对比开关、360°自由观察、实时播放/暂停、1:1 高清光追图赏析
"""
import os
import ctypes
import bpy

PREVIEW_DIR = r"E:\Desktop\雨烬网站\cinema_v3_replica\previews"
CAMS = [
    ("Cam_Replica_16x9", "1. 1:1 官网主视觉基准机位"),
    ("Cam_Head_Close",   "2. 头冠触须与双胞胎细胞微距"),
    ("Cam_Side_Study",   "3. 3/4 侧身全肌肉与利爪解析"),
    ("Cam_Back_Study",   "4. 背面神经电弧与触须冠解析"),
]


def _areas_3d():
    return [(w, a) for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == 'VIEW_3D']


def _go_cam(cam_name):
    cam = bpy.data.objects.get(cam_name)
    if not cam:
        return False
    bpy.context.scene.camera = cam
    for w, a in _areas_3d():
        r3d = a.spaces.active.region_3d
        r3d.view_perspective = 'CAMERA'
        r3d.view_camera_zoom = 10.0
        r3d.view_camera_offset = (0.0, 0.0)
        a.tag_redraw()
    return True


class REP_OT_SwitchCam(bpy.types.Operator):
    bl_idname = "rep.switch_cam"
    bl_label = "切换解析机位"
    cam_name: bpy.props.StringProperty()
    def execute(self, context):
        _go_cam(self.cam_name)
        return {'FINISHED'}


class REP_OT_ToggleRefBg(bpy.types.Operator):
    bl_idname = "rep.toggle_ref_bg"
    bl_label = "开关 1:1 原图半透明叠底对照"
    def execute(self, context):
        cam = bpy.data.objects.get("Cam_Replica_16x9")
        if cam and cam.data:
            cam.data.show_background_images = not cam.data.show_background_images
        return {'FINISHED'}


class REP_OT_FreeOrbit(bpy.types.Operator):
    bl_idname = "rep.free_orbit"
    bl_label = "退出机位 · 360° 自由解析模型"
    def execute(self, context):
        for w, a in _areas_3d():
            a.spaces.active.region_3d.view_perspective = 'PERSP'
            a.tag_redraw()
        return {'FINISHED'}


class REP_OT_Shading(bpy.types.Operator):
    bl_idname = "rep.shading"
    bl_label = "切换视口模式"
    mode: bpy.props.StringProperty(default="MATERIAL")
    def execute(self, context):
        is_rend = (self.mode == "RENDERED")
        for o in bpy.data.objects:
            if o.name.startswith("Vol_"):
                o.hide_viewport = not is_rend
        for w, a in _areas_3d():
            sh = a.spaces.active.shading
            if self.mode == "MATERIAL":
                sh.type = 'MATERIAL'; sh.use_scene_lights = True; sh.use_scene_world = True
            elif self.mode == "SOLID":
                sh.type = 'SOLID'; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
            elif self.mode == "RENDERED":
                sh.type = 'RENDERED'
            a.tag_redraw()
        return {'FINISHED'}


class REP_OT_Play(bpy.types.Operator):
    bl_idname = "rep.play"
    bl_label = "播放 / 暂停 巨兽活体动态（1-120帧）"
    def execute(self, context):
        bpy.ops.screen.animation_play()
        return {'FINISHED'}


class REP_OT_ToggleRig(bpy.types.Operator):
    bl_idname = "rep.toggle_rig"
    bl_label = "显示 / 隐藏 163 根解剖驱动骨骼"
    def execute(self, context):
        for o in bpy.data.objects:
            if o.type == 'ARMATURE':
                o.hide_viewport = not o.hide_viewport
                o.show_in_front = not o.hide_viewport
        return {'FINISHED'}


class REP_OT_OpenVideo(bpy.types.Operator):
    bl_idname = "rep.open_video"
    bl_label = "播放 Cycles 电影循环动态样片 (MP4)"
    def execute(self, context):
        p = r"E:\Desktop\雨烬网站\cinema_v3_replica\yujin_monster_living_loop.mp4"
        if os.path.exists(p):
            os.startfile(p)
        return {'FINISHED'}


class REP_OT_OpenImg(bpy.types.Operator):
    bl_idname = "rep.open_img"
    bl_label = "查看该机位光追解析成片"
    cam_name: bpy.props.StringProperty()
    def execute(self, context):
        p = os.path.join(PREVIEW_DIR, f"replica_{self.cam_name}.png")
        if os.path.exists(p):
            os.startfile(p)
        return {'FINISHED'}


class REP_PT_Panel(bpy.types.Panel):
    bl_label = "雨烬 · 1:1 怪物与细胞解析台"
    bl_idname = "REP_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "雨烬1:1复刻"

    def draw(self, context):
        layout = self.layout
        sc = context.scene
        b1 = layout.box()
        b1.label(text="全骨骼可动猩红母体 + 9颗电镜细胞", icon='ARMATURE_DATA')
        b1.label(text=f"对象数：{len(bpy.data.objects)} · 当前帧：{sc.frame_current}/120")

        b2 = layout.box()
        b2.label(text="四大全解析机位（右侧图标赏光追图）", icon='CAMERA_DATA')
        cur = sc.camera.name if sc.camera else ""
        for cn, lbl in CAMS:
            r = b2.row(align=True)
            op = r.operator("rep.switch_cam", text=lbl, depress=(cur == cn))
            op.cam_name = cn
            oi = r.operator("rep.open_img", text="", icon='IMAGE_DATA')
            oi.cam_name = cn
        b2.operator("rep.toggle_ref_bg", icon='IMAGE_REFERENCE')
        b2.operator("rep.free_orbit", icon='ORIENTATION_GIMBAL')

        b3 = layout.box()
        b3.label(text="动态演示与渲染检视", icon='PLAY')
        b3.operator("rep.play", icon='PLAY')
        b3.operator("rep.toggle_rig", icon='BONE_DATA')
        b3.operator("rep.open_video", icon='SEQUENCE')
        o1 = b3.operator("rep.shading", text="材质实时光影（流畅播动画）", icon='SHADING_TEXTURE'); o1.mode = "MATERIAL"
        o2 = b3.operator("rep.shading", text="白模雕刻结构（细看触须与肌理）", icon='SHADING_SOLID'); o2.mode = "SOLID"
        o3 = b3.operator("rep.shading", text="Cycles OptiX 实时光追预览", icon='SHADING_RENDERED'); o3.mode = "RENDERED"


CLASSES = (REP_OT_SwitchCam, REP_OT_ToggleRefBg, REP_OT_FreeOrbit, REP_OT_Shading, REP_OT_Play, REP_OT_ToggleRig, REP_OT_OpenVideo, REP_OT_OpenImg, REP_PT_Panel)


def _bring_front():
    try:
        u32 = ctypes.windll.user32
        hit = [0]
        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def cb(hwnd, _):
            if u32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(512)
                u32.GetWindowTextW(hwnd, buf, 512)
                if "yujin_replica_monster" in buf.value and "Blender" in buf.value:
                    hit[0] = hwnd; return False
            return True
        u32.EnumWindows(cb, 0)
        if hit[0]:
            u32.ShowWindow(hit[0], 3)
            u32.SetForegroundWindow(hit[0])
    except Exception:
        pass


def _init_ui():
    bpy.context.scene.frame_set(30)
    for o in bpy.data.objects:
        if o.name.startswith("Vol_") or o.type == 'ARMATURE':
            o.hide_viewport = True
    for w, a in _areas_3d():
        sp = a.spaces.active
        sp.show_region_ui = True
        sp.shading.type = 'MATERIAL'
        sp.shading.use_scene_lights = True
        sp.shading.use_scene_world = True
        sp.overlay.show_floor = False
        sp.overlay.show_axis_x = False
        sp.overlay.show_axis_y = False
        sp.overlay.show_relationship_lines = False
        sp.overlay.show_extras = False
        try:
            for reg in a.regions:
                if reg.type == 'UI':
                    reg.active_panel_category = "雨烬1:1复刻"
        except Exception:
            pass
        a.tag_redraw()
    _go_cam("Cam_Replica_16x9")
    _bring_front()
    return None


def register():
    for cls in CLASSES:
        try: bpy.utils.register_class(cls)
        except Exception: pass
    bpy.app.timers.register(_init_ui, first_interval=0.5)


if __name__ == "__main__":
    register()
