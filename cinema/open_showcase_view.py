# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》Blender 5.2 电影级成果展示启动脚本
- 自动将视口切换至最佳电影监视器状态（Cam_Hero 主机位、第 50 帧高燃瞬间、材质真实光影实时预览）
- 绝不与后台 RTX 3050 Cycles 电影大片渲染抢占显存，同时保留一键切白模/实时光追能力
- 在 3D 视口右侧侧边栏注册纯中文「雨烬电影展示台」，一键切换 5 大机位、360° 自由漫游、播放动画、赏析光追成片
"""
import os
import ctypes
import bpy

PREVIEW_DIR = r"E:\Desktop\雨烬网站\cinema\previews_v2"

CAMERA_ITEMS = [
    ("Cam_Hero",    "1. 总览·主视觉（低仰角广角）"),
    ("Cam_Slum",    "2. 贫民区·贴地实景（S2A与游荡尸）"),
    ("Cam_Rich",    "3. 富人区·水晶大厅（载歌载舞）"),
    ("Cam_Window",  "4. 落地窗·隔江俯瞰灾变"),
    ("Cam_Monster", "5. 猩红母体·超低微距特写"),
]


def _get_3d_areas():
    wm = bpy.context.window_manager
    res = []
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                res.append((win, area))
    return res


def _apply_camera_view(cam_name):
    cam = bpy.data.objects.get(cam_name)
    if not cam:
        return False
    bpy.context.scene.camera = cam
    for win, area in _get_3d_areas():
        space = area.spaces.active
        r3d = space.region_3d
        r3d.view_perspective = 'CAMERA'
        r3d.view_camera_zoom = 8.0
        r3d.view_camera_offset = (0.0, 0.0)
        area.tag_redraw()
    return True


class YUJIN_OT_SwitchCamera(bpy.types.Operator):
    bl_idname = "yujin.switch_camera"
    bl_label = "切换电影机位"
    bl_description = "立即切换至指定电影机位并锁定到摄影机取景框"

    cam_name: bpy.props.StringProperty()

    def execute(self, context):
        if _apply_camera_view(self.cam_name):
            self.report({'INFO'}, f"已切换至机位：{self.cam_name}")
            return {'FINISHED'}
        self.report({'WARNING'}, f"未找到摄影机：{self.cam_name}")
        return {'CANCELLED'}


class YUJIN_OT_FreeOrbit(bpy.types.Operator):
    bl_idname = "yujin.free_orbit"
    bl_label = "退出机位 · 360° 自由观察模型"
    bl_description = "退出摄影机框，按住鼠标中键即可 360° 任意旋转、滚轮拉近查看 60 万面雕刻细节"

    def execute(self, context):
        for win, area in _get_3d_areas():
            r3d = area.spaces.active.region_3d
            r3d.view_perspective = 'PERSP'
            area.tag_redraw()
        self.report({'INFO'}, "已切入 360° 自由观察模式（鼠标中键旋转，Shift+中键平移，滚轮缩放）")
        return {'FINISHED'}


class YUJIN_OT_SetShading(bpy.types.Operator):
    bl_idname = "yujin.set_shading"
    bl_label = "切换视口着色模式"

    mode: bpy.props.StringProperty(default="MATERIAL")

    def execute(self, context):
        is_rendered = (self.mode == "RENDERED")
        for obj in bpy.data.objects:
            nm_low = obj.name.lower()
            if "fog" in nm_low or "vol" in nm_low:
                obj.hide_viewport = not is_rendered

        for win, area in _get_3d_areas():
            shading = area.spaces.active.shading
            if self.mode == "MATERIAL":
                shading.type = 'MATERIAL'
                shading.use_scene_lights = True
                shading.use_scene_world = True
            elif self.mode == "SOLID":
                shading.type = 'SOLID'
                shading.light = 'STUDIO'
                shading.color_type = 'MATERIAL'
                shading.show_cavity = True
                shading.cavity_type = 'BOTH'
            elif self.mode == "RENDERED":
                shading.type = 'RENDERED'
            area.tag_redraw()
        label_map = {
            "MATERIAL": "材质与场景灯光实时预览（流畅）",
            "SOLID": "高模雕刻结构检视（白模凹槽增强）",
            "RENDERED": "Cycles 实时光线追踪预览",
        }
        self.report({'INFO'}, f"视口模式已切换：{label_map.get(self.mode, self.mode)}")
        return {'FINISHED'}


class YUJIN_OT_ToggleOverlays(bpy.types.Operator):
    bl_idname = "yujin.toggle_overlays"
    bl_label = "切换纯净电影模式（隐藏/显示辅助线）"

    def execute(self, context):
        for win, area in _get_3d_areas():
            ov = area.spaces.active.overlay
            ov.show_overlays = not ov.show_overlays
            area.tag_redraw()
        return {'FINISHED'}


class YUJIN_OT_PlayAnim(bpy.types.Operator):
    bl_idname = "yujin.play_anim"
    bl_label = "播放 / 暂停 120 帧动态场景"

    def execute(self, context):
        bpy.ops.screen.animation_play()
        return {'FINISHED'}


class YUJIN_OT_OpenPreviewImage(bpy.types.Operator):
    bl_idname = "yujin.open_preview_image"
    bl_label = "打开光追电影成片静帧"
    bl_description = "使用系统看图器高清预览该机位 RTX 3050 Cycles 光追成片"

    cam_name: bpy.props.StringProperty()

    def execute(self, context):
        img_path = os.path.join(PREVIEW_DIR, f"v2_{self.cam_name}.png")
        if not os.path.exists(img_path):
            img_path = os.path.join(r"E:\Desktop\雨烬网站\cinema\previews", f"preview_{self.cam_name}.png")
        if not os.path.exists(img_path):
            self.report({'WARNING'}, f"未找到成片图：{img_path}")
            return {'CANCELLED'}
        try:
            os.startfile(img_path)
            self.report({'INFO'}, f"已打开高清光追静帧：{os.path.basename(img_path)}")
        except Exception as e:
            self.report({'ERROR'}, str(e))
        return {'FINISHED'}


class YUJIN_PT_ShowcasePanel(bpy.types.Panel):
    bl_label = "雨烬 · 电影级展示台"
    bl_idname = "YUJIN_PT_showcase_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "雨烬展示"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        box_info = layout.box()
        box_info.label(text="《雨烬 RAIN EMBER》电影级总工程", icon='SCENE_DATA')
        box_info.label(text=f"{len(bpy.data.objects)} 个对象 · 混元3D+真影视高模")
        box_info.label(text=f"当前帧：{scene.frame_current} / {scene.frame_end}")

        box_cam = layout.box()
        box_cam.label(text="一键切换五大电影机位", icon='CAMERA_DATA')
        cur_cam = scene.camera.name if scene.camera else ""
        for cname, label in CAMERA_ITEMS:
            row = box_cam.row(align=True)
            op = row.operator("yujin.switch_camera", text=label, depress=(cur_cam == cname))
            op.cam_name = cname
            op_img = row.operator("yujin.open_preview_image", text="", icon='IMAGE_DATA')
            op_img.cam_name = cname

        box_cam.separator()
        box_cam.operator("yujin.free_orbit", icon='ORIENTATION_GIMBAL')

        box_mode = layout.box()
        box_mode.label(text="视口检视模式", icon='SHADING_RENDERED')
        op1 = box_mode.operator("yujin.set_shading", text="材质实时光影（流畅推荐）", icon='SHADING_TEXTURE')
        op1.mode = "MATERIAL"
        op2 = box_mode.operator("yujin.set_shading", text="高模雕刻白模检视（看细节）", icon='SHADING_SOLID')
        op2.mode = "SOLID"
        op3 = box_mode.operator("yujin.set_shading", text="Cycles 光追预览（需空闲显存）", icon='SHADING_RENDERED')
        op3.mode = "RENDERED"
        box_mode.operator("yujin.toggle_overlays", icon='OVERLAY')

        box_anim = layout.box()
        box_anim.label(text="动态场景控制", icon='PLAY')
        box_anim.operator("yujin.play_anim", icon='PLAY')


CLASSES = (
    YUJIN_OT_SwitchCamera,
    YUJIN_OT_FreeOrbit,
    YUJIN_OT_SetShading,
    YUJIN_OT_ToggleOverlays,
    YUJIN_OT_PlayAnim,
    YUJIN_OT_OpenPreviewImage,
    YUJIN_PT_ShowcasePanel,
)


def _bring_window_front():
    try:
        user32 = ctypes.windll.user32
        target_hwnd = [0]

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def enum_cb(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(512)
                user32.GetWindowTextW(hwnd, buf, 512)
                title = buf.value
                if "yujin_cinema_master" in title and "Blender" in title:
                    target_hwnd[0] = hwnd
                    return False
            return True

        user32.EnumWindows(enum_cb, 0)
        if target_hwnd[0]:
            SW_MAXIMIZE = 3
            user32.ShowWindow(target_hwnd[0], SW_MAXIMIZE)
            user32.SetForegroundWindow(target_hwnd[0])
    except Exception:
        pass


def _init_showcase_ui():
    scene = bpy.context.scene
    scene.frame_set(50)

    # 隐藏体积雾容器外框以免遮挡材质预览视线与鼠标选中，同时不影响 Cycles 渲染
    for obj in bpy.data.objects:
        nm_low = obj.name.lower()
        if "fog" in nm_low or "vol" in nm_low:
            obj.display_type = 'WIRE'
            obj.hide_select = True
            obj.hide_viewport = True  # 视口材质预览时关闭大雾盒，画面极度通透！Cycles 渲染依然开启

    # 将 3D 视口配置为电影级监视器视角 + 材质实时灯光预览
    for win, area in _get_3d_areas():
        space = area.spaces.active
        space.show_region_ui = True
        space.clip_end = 500.0

        shading = space.shading
        shading.type = 'MATERIAL'
        shading.use_scene_lights = True
        shading.use_scene_world = True

        ov = space.overlay
        ov.show_relationship_lines = False
        ov.show_extras = False
        ov.show_floor = False
        ov.show_axis_x = False
        ov.show_axis_y = False

        # 切换到我们专属的「雨烬展示」侧边栏标签页
        try:
            for region in area.regions:
                if region.type == 'UI':
                    region.active_panel_category = "雨烬展示"
        except Exception:
            pass

        area.tag_redraw()

    _apply_camera_view("Cam_Hero")
    _bring_window_front()
    return None  # 只执行一次


def register():
    for cls in CLASSES:
        try:
            bpy.utils.register_class(cls)
        except Exception:
            pass
    bpy.app.timers.register(_init_showcase_ui, first_interval=0.5)


if __name__ == "__main__":
    register()
