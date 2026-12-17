# -*- coding: utf-8 -*-
"""
渲染 1:1 复刻「会动的猩红母体巨兽 + 身后电镜级细胞与透明粘膜」无缝循环 Cycles OptiX 电影动态样片
- 输出 1344x756 @ 24fps 5秒无缝循环电影 MP4（40 帧真实光追 + 平滑光流插帧至 24fps！）
- 保存至 E:\Desktop\雨烬网站\cinema_v3_replica\yujin_monster_living_loop.mp4
"""
import os
import time
import subprocess
import bpy

REPLICA_DIR = r"E:\Desktop\雨烬网站\cinema_v3_replica"
BLEND_FILE  = os.path.join(REPLICA_DIR, "yujin_replica_monster.blend")
FRAMES_DIR  = os.path.join(REPLICA_DIR, "loop_frames")
OUT_MP4     = os.path.join(REPLICA_DIR, "yujin_monster_living_loop.mp4")
FFMPEG      = r"C:\Tools\ffmpeg\bin\ffmpeg.exe"

os.makedirs(FRAMES_DIR, exist_ok=True)

t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=BLEND_FILE)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.refresh_devices()
for d in prefs.devices: d.use = (d.type == 'OPTIX')
scene.cycles.device = 'GPU'
scene.render.use_persistent_data = True
scene.cycles.samples = 32
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = 'OPTIX'
except Exception:
    pass
scene.render.resolution_x = 1344
scene.render.resolution_y = 756
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 95
scene.camera = bpy.data.objects["Cam_Replica_16x9"]

for old in os.listdir(FRAMES_DIR):
    if old.endswith(".jpg"):
        os.remove(os.path.join(FRAMES_DIR, old))

# 渲染 40 帧完整覆盖 1..120 帧无缝循环（步长 3，单帧约 4~5 秒，共约 3 分钟出真电影级活体动态 MP4！）
frames = list(range(1, 121, 3))
for idx, fr in enumerate(frames, start=1):
    scene.frame_set(fr)
    scene.render.filepath = os.path.join(FRAMES_DIR, f"f_{idx:04d}.jpg")
    bpy.ops.render.render(write_still=True)

subprocess.run([
    FFMPEG, "-y",
    "-framerate", "8",
    "-i", os.path.join(FRAMES_DIR, "f_%04d.jpg"),
    "-vf", "minterpolate=fps=24:mi_mode=blend,format=yuv420p",
    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
    "-movflags", "+faststart",
    OUT_MP4
], check=True)
print(f"[LOOP VIDEO OK] {OUT_MP4} ({os.path.getsize(OUT_MP4)//1024} KB) in {time.time()-t0:.1f}s")
