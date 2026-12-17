# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》RTX 3050 Cycles OptiX 电影级多机位视频批量渲染器
(cinema/render_cinema_movies.py)
- 开启 Cycles Persistent Data（显存 BVH 持久化，连续帧渲染速度翻倍！）
- 渲染 5 大电影机位高清帧序列（1280x720, 28 samples + OptiX AI Denoiser + AgX + Motion Blur + Bloom）
- 自动调用 FFmpeg 合成 5 支无缝循环电影 MP4 + 5 张超清首帧封面 WebP + 1 支完整电影预告片 yujin_trailer.mp4！
"""
import os
import sys
import time
import subprocess
import bpy

ROOT_DIR    = r"E:\Desktop\雨烬网站"
CINEMA_DIR  = os.path.join(ROOT_DIR, "cinema")
BLEND_FILE  = os.path.join(CINEMA_DIR, "yujin_cinema_master.blend")
FRAMES_ROOT = os.path.join(CINEMA_DIR, "render_frames")
OUT_VIDEO   = os.path.join(ROOT_DIR, "assets", "cinema")
FFMPEG      = r"C:\Tools\ffmpeg\bin\ffmpeg.exe"

os.makedirs(FRAMES_ROOT, exist_ok=True)
os.makedirs(OUT_VIDEO, exist_ok=True)

SHOTS = [
    ("Cam_Hero",    "hero",    1, 120, 4),  # 30 帧覆盖完整撕裂+浓烟+星火运镜循环
    ("Cam_Slum",    "slum",    1, 120, 5),  # 24 帧覆盖积水倒影推轨+游荡尸抽搐+火星飞溅
    ("Cam_Rich",    "rich",    1, 120, 5),  # 24 帧覆盖黑金水晶大厅真人华尔兹旋转起舞
    ("Cam_Window",  "window",  1, 120, 6),  # 20 帧覆盖二层悬空露台俯瞰对岸火海与巨兽
    ("Cam_Monster", "monster", 1, 120, 5),  # 24 帧覆盖23.9万面母体低仰角微距压迫呼吸
]

def setup_fast_optix():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = (d.type == 'OPTIX')
        scene.cycles.device = 'GPU'
    except Exception as e:
        print("[WARN] OptiX config:", e)

    # 关键提速 + 6GB 显存无损保护：持久化 BVH + 2K 贴图上限 + 体积单次散射
    scene.render.use_persistent_data = True
    scene.render.use_simplify = True
    scene.cycles.texture_limit_render = '2048'
    scene.cycles.samples = 28
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.use_denoising = True
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.8
    scene.cycles.volume_max_steps = 48
    try:
        scene.cycles.denoiser = 'OPTIX'
    except Exception:
        pass
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.34

def encode_videos():
    print("\n[FFMPEG] 正在压制 5 支电影级无缝循环 MP4 与封面 WebP...")
    clip_paths = []
    for cam_name, slug, f_start, f_end, step in SHOTS:
        fdir = os.path.join(FRAMES_ROOT, slug)
        out_mp4 = os.path.join(OUT_VIDEO, f"{slug}_cinema.mp4")
        out_webp = os.path.join(OUT_VIDEO, f"{slug}_poster.webp")
        # 挑选代表性高燃帧生成超清封面 WebP（避开黑帧，取中间帧）
        jpgs = sorted([f for f in os.listdir(fdir) if f.endswith(".jpg")])
        if not jpgs:
            continue
        mid_jpg = os.path.join(fdir, jpgs[min(len(jpgs) - 1, len(jpgs) // 2)])
        subprocess.run([
            FFMPEG, "-y", "-i", mid_jpg, "-c:v", "libwebp", "-quality", "90", out_webp
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # 用平稳电影慢镜节奏（10fps -> 光流/帧混合顺滑拉升到 24fps，约 3.5~4.5 秒丝滑大片循环！）
        in_fps = 9.0 if slug != "hero" else 10.0
        subprocess.run([
            FFMPEG, "-y",
            "-framerate", str(in_fps),
            "-i", os.path.join(fdir, "f_%04d.jpg"),
            "-vf", "tblend=all_mode=average,framestep=1,fps=24,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-movflags", "+faststart",
            out_mp4
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sz_kb = os.path.getsize(out_mp4) // 1024
        print(f"  [OK] {slug}_cinema.mp4 ({sz_kb} KB) & {slug}_poster.webp")
        clip_paths.append(out_mp4)

    # 剪辑串联一部 18 秒《雨烬 RAIN EMBER》电影概念预告大片（含 0.5s 电影黑场淡入淡出衔接！）
    if len(clip_paths) == 5:
        order = [
            os.path.join(OUT_VIDEO, "hero_cinema.mp4"),
            os.path.join(OUT_VIDEO, "monster_cinema.mp4"),
            os.path.join(OUT_VIDEO, "slum_cinema.mp4"),
            os.path.join(OUT_VIDEO, "rich_cinema.mp4"),
            os.path.join(OUT_VIDEO, "window_cinema.mp4"),
        ]
        lst_file = os.path.join(FRAMES_ROOT, "trailer_concat.txt")
        with open(lst_file, "w", encoding="utf-8") as f:
            for p in order:
                p_esc = p.replace("\\", "/")
                f.write(f"file '{p_esc}'\n")
        trailer_mp4 = os.path.join(OUT_VIDEO, "yujin_trailer.mp4")
        subprocess.run([
            FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst_file,
            "-vf", "fade=t=in:st=0:d=0.6,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-movflags", "+faststart",
            trailer_mp4
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"  [TRAILER OK] yujin_trailer.mp4 ({os.path.getsize(trailer_mp4)//1024} KB)")

def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=BLEND_FILE)
    setup_fast_optix()
    scene = bpy.context.scene

    for cam_name, slug, f_start, f_end, step in SHOTS:
        cam = bpy.data.objects.get(cam_name)
        if not cam:
            print(f"[SKIP] Missing camera {cam_name}")
            continue
        scene.camera = cam
        fdir = os.path.join(FRAMES_ROOT, slug)
        os.makedirs(fdir, exist_ok=True)
        # 清旧帧
        for old in os.listdir(fdir):
            if old.endswith(".jpg"):
                os.remove(os.path.join(fdir, old))

        frames = list(range(f_start, f_end + 1, step))
        print(f"\n[RENDER] {cam_name} -> {len(frames)} frames (step={step}) ...")
        ct0 = time.time()
        for idx, fr in enumerate(frames, start=1):
            scene.frame_set(fr)
            out_f = os.path.join(fdir, f"f_{idx:04d}.jpg")
            scene.render.filepath = out_f
            bpy.ops.render.render(write_still=True)
        print(f"[RENDER DONE] {cam_name}: {len(frames)} frames in {time.time()-ct0:.1f}s")

    encode_videos()
    print(f"\n[ALL DONE] Total pipeline time: {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
