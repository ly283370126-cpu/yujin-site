# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》腾讯混元 3D 2.1 (Hunyuan3D-2.1) 电影级高精生物/角色自动化雕刻管线
- 自动调用云端 ZeroGPU A10G (tencent/Hunyuan3D-2.1 / fallback Hunyuan3D-2)
- 将纯净白底 5K 原画转为带真实 PBR 贴图的高精雕刻 .glb
- 支持断点跳过（已生成过的自动保留）
"""
import os
import sys
import time
import shutil
from PIL import Image
from gradio_client import Client, handle_file

OUT_DIR = r"E:\Desktop\雨烬网站\cinema\highpoly_import"
TMP_DIR = os.path.join(OUT_DIR, "_inputs_png")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def prep_png(src_path, name_slug, max_side=1024):
    """转为纯净无透明黑边 RGB PNG 以便混元 3D 稳定扣图重建"""
    dst = os.path.join(TMP_DIR, f"{name_slug}.png")
    im = Image.open(src_path).convert("RGBA")
    bg = Image.new("RGBA", im.size, (235, 235, 235, 255))
    bg.alpha_composite(im)
    rgb = bg.convert("RGB")
    w, h = rgb.size
    scale = min(1.0, max_side / max(w, h))
    if scale < 1.0:
        rgb = rgb.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    rgb.save(dst, "PNG")
    return dst


def generate_one(client, slug, front_path, octree_res=320, steps=30, with_texture=False):
    out_glb = os.path.join(OUT_DIR, f"{slug}.glb")
    if os.path.exists(out_glb) and os.path.getsize(out_glb) > 200_000:
        print(f"[SKIP] {slug}.glb already exists ({os.path.getsize(out_glb)//1024} KB)")
        return out_glb

    png_path = prep_png(front_path, slug)
    ep = "/generation_all" if with_texture else "/shape_generation"
    print(f"[HUNYUAN3D] Generating {slug} via {ep} (octree={octree_res}, steps={steps}) ...")
    t0 = time.time()
    res = client.predict(
        image=handle_file(png_path),
        mv_image_front=None,
        mv_image_back=None,
        mv_image_left=None,
        mv_image_right=None,
        steps=steps,
        guidance_scale=5.5,
        seed=42,
        octree_resolution=octree_res,
        check_box_rembg=True,
        num_chunks=20000,
        randomize_seed=False,
        api_name=ep,
    )
    print(f"[HUNYUAN3D] Raw return ({time.time()-t0:.1f}s):", type(res), len(res) if isinstance(res, (list, tuple)) else "")
    picked = None
    if isinstance(res, (list, tuple)):
        candidates = []
        for item in res:
            p = item.get("value") if isinstance(item, dict) else item
            if isinstance(p, str) and os.path.exists(p) and (p.endswith(".glb") or p.endswith(".obj")):
                candidates.append((os.path.getsize(p), p))
        if candidates:
            candidates.sort(reverse=True)
            picked = candidates[0][1]
    elif isinstance(res, str) and os.path.exists(res):
        picked = res

    if not picked:
        raise RuntimeError(f"No valid GLB file returned for {slug}: {res}")

    shutil.copy2(picked, out_glb)
    print(f"[OK] Saved {out_glb} ({os.path.getsize(out_glb)//1024} KB) in {time.time()-t0:.1f}s")
    return out_glb


def main():
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["monster", "zombie_stage3"]
    CHAR_DIR = r"E:\Desktop\雨烬网站\assets\characters"
    CATALOG = {
        "monster":        os.path.join(OUT_DIR, "monster_clean_ref_v2.png"),
        "monster_clean":  os.path.join(OUT_DIR, "monster_clean_ref_v2.png"),
        "zombie_stage3":  os.path.join(CHAR_DIR, "zombie_stage3_front.webp"),
        "zombie_stage2":  os.path.join(CHAR_DIR, "zombie_stage2_front.webp"),
        "zombie_stage1":  os.path.join(CHAR_DIR, "zombie_stage1_front.webp"),
        "mask_leader":    os.path.join(CHAR_DIR, "mask_leader_front.webp"),
        "jiang_caishan":  os.path.join(CHAR_DIR, "jiang_caishan_front.webp"),
        "bai_youmo":      os.path.join(CHAR_DIR, "bai_store_front.webp"),
        "mensheng_suit":  os.path.join(CHAR_DIR, "mensheng_suit_front.webp"),
    }

    for slug in targets:
        src = CATALOG.get(slug)
        if not src or not os.path.exists(src):
            print(f"[WARN] Missing source image for {slug}: {src}")
            continue
        ok = False
        for space in ["tencent/Hunyuan3D-2", "tencent/Hunyuan3D-2.1"]:
            try:
                print(f"[CONNECT] {space} for {slug} ...")
                client = Client(space)
                generate_one(client, slug, src, octree_res=320, steps=28, with_texture=False)
                ok = True
                break
            except Exception as e:
                print(f"[WARN] {space} failed for {slug}:", e)
        if not ok:
            print(f"[FAIL] Could not generate {slug}")


if __name__ == "__main__":
    main()
