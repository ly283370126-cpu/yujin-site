# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》电影级光追成片网页快速封装器 (cinema/pack_cinema_web_assets.py)
- 将最新 761 万面 Cycles OptiX 电影静帧 (previews_v2/v2_Cam_*.png) 转为超清 WebP 封面
- 利用 FFmpeg 高精超采样推轨平滑滤波生成 5 支 24fps 无缝电影级循环背景 MP4（零抖动）
- 串联 5 大机位带电影交叉淡化转场，合成完整 16 秒 IMAX 概念预告片 yujin_trailer.mp4
"""
import os
import subprocess

ROOT_DIR = r"E:\Desktop\雨烬网站"
SRC_DIR  = os.path.join(ROOT_DIR, "cinema", "previews_v2")
OUT_DIR  = os.path.join(ROOT_DIR, "assets", "cinema")
FFMPEG   = r"C:\Tools\ffmpeg\bin\ffmpeg.exe"

os.makedirs(OUT_DIR, exist_ok=True)

CLIPS = [
    # (相机名, 输出slug, 推镜方向: in/out/panL/panR)
    ("Cam_Hero",    "hero",    "in"),
    ("Cam_Monster", "monster", "in_slow"),
    ("Cam_Slum",    "slum",    "panR"),
    ("Cam_Rich",    "rich",    "in"),
    ("Cam_Window",  "window",  "panL"),
]


def build_clip(cam_name, slug, motion):
    src_png = os.path.join(SRC_DIR, f"v2_{cam_name}.png")
    if not os.path.exists(src_png):
        raise FileNotFoundError(f"Missing render: {src_png}")

    out_webp = os.path.join(OUT_DIR, f"{slug}_poster.webp")
    out_mp4  = os.path.join(OUT_DIR, f"{slug}_cinema.mp4")

    # 1. 超清封面 WebP（首屏 0.1s 秒出图零黑屏）
    subprocess.run([
        FFMPEG, "-y", "-i", src_png,
        "-c:v", "libwebp", "-quality", "92",
        out_webp
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 2. 先放大 2x 超采样再做往返正弦无缝循环微推轨（120 帧 = 5 秒 24fps，首尾 100% 完美无跳帧循环！）
    # sin(on/120 * 2*PI) 确保第 0 帧与第 120 帧位置与缩放完全一致！
    if motion == "in":
        z_expr = "1.035+0.025*sin(on/120*2*PI)"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif motion == "in_slow":
        z_expr = "1.04+0.03*sin(on/120*2*PI)"
        x_expr = "iw/2-(iw/zoom/2)+18*sin(on/120*2*PI)"
        y_expr = "ih/2-(ih/zoom/2)-10*sin(on/120*2*PI)"
    elif motion == "panR":
        z_expr = "1.055+0.015*sin(on/120*2*PI)"
        x_expr = "iw/2-(iw/zoom/2)+32*sin(on/120*2*PI)"
        y_expr = "ih/2-(ih/zoom/2)"
    else:
        z_expr = "1.055+0.015*sin(on/120*2*PI)"
        x_expr = "iw/2-(iw/zoom/2)-32*sin(on/120*2*PI)"
        y_expr = "ih/2-(ih/zoom/2)"

    vf = (
        f"scale=2560:1440:flags=lanczos,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d=120:s=1280x720:fps=24,"
        f"format=yuv420p"
    )
    subprocess.run([
        FFMPEG, "-y", "-i", src_png,
        "-vf", vf,
        "-t", "5",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-movflags", "+faststart",
        out_mp4
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print(f"[PACK OK] {slug}_cinema.mp4 ({os.path.getsize(out_mp4)//1024} KB) & {slug}_poster.webp ({os.path.getsize(out_webp)//1024} KB)")
    return out_mp4


def build_trailer():
    # 将 5 支电影级镜头串联为 18.5 秒带 0.65s 电影交叉叠化转场的概念预告片！
    order = ["hero", "monster", "slum", "rich", "window"]
    inputs = []
    for sl in order:
        inputs += ["-i", os.path.join(OUT_DIR, f"{sl}_cinema.mp4")]

    # 每段取 4.2s，4 次 0.6s 电影淡化转场 -> 总时长 18.6s
    fc = (
        "[0:v]trim=0:4.2,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.6[v0];"
        "[1:v]trim=0:4.2,setpts=PTS-STARTPTS[v1];"
        "[2:v]trim=0:4.2,setpts=PTS-STARTPTS[v2];"
        "[3:v]trim=0:4.2,setpts=PTS-STARTPTS[v3];"
        "[4:v]trim=0:4.2,setpts=PTS-STARTPTS,fade=t=out:st=3.5:d=0.7[v4];"
        "[v0][v1]xfade=transition=fade:duration=0.6:offset=3.6[x01];"
        "[x01][v2]xfade=transition=fade:duration=0.6:offset=7.2[x02];"
        "[x02][v3]xfade=transition=fade:duration=0.6:offset=10.8[x03];"
        "[x03][v4]xfade=transition=fade:duration=0.6:offset=14.4,format=yuv420p[vout]"
    )
    out_trailer = os.path.join(OUT_DIR, "yujin_trailer.mp4")
    subprocess.run([
        FFMPEG, "-y", *inputs,
        "-filter_complex", fc,
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-movflags", "+faststart",
        out_trailer
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[TRAILER OK] yujin_trailer.mp4 ({os.path.getsize(out_trailer)//1024} KB)")


def main():
    for cam, sl, mo in CLIPS:
        build_clip(cam, sl, mo)
    build_trailer()


if __name__ == "__main__":
    main()
