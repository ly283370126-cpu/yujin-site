# -*- coding: utf-8 -*-
"""
使用纯净四视图资产护照 (front / back / left / right) 自动调用云端多视图 AI 3D 雕塑引擎
优先：tencent/Hunyuan3D-2.1 (四视图 + 完整 PBR 贴图 /generation_all)
备选：tencent/Hunyuan3D-2mv (四视图专精 /generation_all)
输出保存至：E:/Desktop/雨烬网站/cinema_v3_replica/multiview/monster_mv_textured.glb
"""
import os
import sys
import shutil
import traceback
from gradio_client import Client, handle_file

MV_DIR = r"E:\Desktop\雨烬网站\cinema_v3_replica\multiview"
FRONT = os.path.join(MV_DIR, "front.jpg")
BACK  = os.path.join(MV_DIR, "back.jpg")
LEFT  = os.path.join(MV_DIR, "left.jpg")
RIGHT = os.path.join(MV_DIR, "right.jpg")
OUT_GLB = os.path.join(MV_DIR, "monster_mv_textured.glb")
OUT_WHITE = os.path.join(MV_DIR, "monster_mv_white.glb")


def try_hunyuan_21():
    print("[TRY 1] Connecting tencent/Hunyuan3D-2.1 (/generation_all, 4 views + PBR texture)...")
    c = Client("tencent/Hunyuan3D-2.1")
    res = c.predict(
        image=None,
        mv_image_front=handle_file(FRONT),
        mv_image_back=handle_file(BACK),
        mv_image_left=handle_file(LEFT),
        mv_image_right=handle_file(RIGHT),
        steps=30,
        guidance_scale=5.5,
        seed=2026,
        octree_resolution=384,
        check_box_rembg=True,
        num_chunks=8000,
        randomize_seed=False,
        api_name="/generation_all",
    )
    print("[2.1 RAW RES]:", res)
    # 返回 (white_file, textured_file, html, stats, seed)
    f_white = res[0].get("value") if isinstance(res[0], dict) else res[0]
    f_tex   = res[1].get("value") if isinstance(res[1], dict) else res[1]
    if f_white and os.path.exists(f_white):
        shutil.copyfile(f_white, OUT_WHITE)
        print(f"[OK] Saved white mesh -> {OUT_WHITE} ({os.path.getsize(OUT_WHITE)//1024} KB)")
    if f_tex and os.path.exists(f_tex):
        shutil.copyfile(f_tex, OUT_GLB)
        print(f"[OK] Saved PBR textured 3D -> {OUT_GLB} ({os.path.getsize(OUT_GLB)//1024} KB)")
        return True
    return False


def try_hunyuan_2mv():
    print("[TRY 2] Connecting tencent/Hunyuan3D-2mv (/generation_all, 4 views + texture)...")
    c = Client("tencent/Hunyuan3D-2mv")
    res = c.predict(
        caption="",
        image=None,
        mv_image_front=handle_file(FRONT),
        mv_image_back=handle_file(BACK),
        mv_image_left=handle_file(LEFT),
        mv_image_right=handle_file(RIGHT),
        steps=30,
        guidance_scale=5.5,
        seed=2026,
        octree_resolution=384,
        check_box_rembg=True,
        num_chunks=8000,
        randomize_seed=False,
        api_name="/generation_all",
    )
    print("[2mv RAW RES]:", res)
    f_white = res[0].get("value") if isinstance(res[0], dict) else res[0]
    f_tex   = res[1].get("value") if isinstance(res[1], dict) else res[1]
    if f_white and os.path.exists(f_white):
        shutil.copyfile(f_white, OUT_WHITE)
        print(f"[OK] Saved white mesh -> {OUT_WHITE} ({os.path.getsize(OUT_WHITE)//1024} KB)")
    if f_tex and os.path.exists(f_tex):
        shutil.copyfile(f_tex, OUT_GLB)
        print(f"[OK] Saved textured 3D -> {OUT_GLB} ({os.path.getsize(OUT_GLB)//1024} KB)")
        return True
    return False


if __name__ == "__main__":
    for p in (FRONT, BACK, LEFT, RIGHT):
        assert os.path.exists(p), f"Missing {p}"
    try:
        if try_hunyuan_21():
            sys.exit(0)
    except Exception as e:
        print("[2.1 FAILED]:", str(e)[:400])
    try:
        if try_hunyuan_2mv():
            sys.exit(0)
    except Exception as e:
        print("[2mv FAILED]:", str(e)[:400])
    sys.exit(2)
