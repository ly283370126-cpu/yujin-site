# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFilter

src = r"C:\Users\Administrator\.gemini\antigravity\brain\257eb59b-e656-4ba6-84aa-9f14c12e5b56\.user_uploaded\media_1797487106904_f18571d6.jpg"
im = Image.open(src).convert("RGB")
w, h = im.size
crop = im.crop((int(w * 0.02), int(h * 0.07), int(w * 0.92), int(h * 0.97)))
cw, ch = crop.size

# 1. 自然暗夜底 (9, 13, 19)，用大羽化多边形柔和分离巨兽本体（无任何方框！）
bg = Image.new("RGB", (cw, ch), (9, 13, 19))
mask = Image.new("L", (cw, ch), 0)
draw = ImageDraw.Draw(mask)
draw.ellipse([int(cw * 0.30), int(ch * 0.00), int(cw * 0.95), int(ch * 0.36)], fill=255)
draw.polygon([
    (int(cw * 0.24), int(ch * 0.28)),
    (int(cw * 0.74), int(ch * 0.24)),
    (int(cw * 0.72), int(ch * 0.64)),
    (int(cw * 0.84), int(ch * 0.99)),
    (int(cw * 0.18), int(ch * 0.99)),
    (int(cw * 0.01), int(ch * 0.74)),
    (int(cw * 0.14), int(ch * 0.44)),
], fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(34))
comp = Image.composite(crop, bg, mask)

# 2. 用大羽化椭圆柔化腰间「雨烬」两字银白金属笔画，绝不留直角黑框
txt_mask = Image.new("L", (cw, ch), 0)
td = ImageDraw.Draw(txt_mask)
td.ellipse([int(cw * 0.15), int(ch * 0.54), int(cw * 0.92), int(ch * 0.88)], fill=255)
txt_mask = txt_mask.filter(ImageFilter.GaussianBlur(30))

blur_dark = comp.filter(ImageFilter.GaussianBlur(20))
px = comp.load()
bpx = blur_dark.load()
tpx = txt_mask.load()
for y in range(ch):
    for x in range(cw):
        tw = tpx[x, y] / 255.0
        if tw <= 0.02:
            continue
        r, g, b = px[x, y]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        mx, mn = max(r, g, b), min(r, g, b)
        sat = (mx - mn) / (mx + 1e-5)
        if (lum > 74 and sat < 0.36) or (b > r + 4 and lum > 60):
            br, bgc, bb = bpx[x, y]
            px[x, y] = (
                int(r * (1 - tw) + (br * 0.28 + 9) * tw),
                int(g * (1 - tw) + (bgc * 0.18 + 6) * tw),
                int(b * (1 - tw) + (bb * 0.22 + 8) * tw),
            )

out_path = r"E:\Desktop\雨烬网站\cinema\highpoly_import\monster_clean_ref_v2.png"
comp.save(out_path)
print("OK saved:", out_path, comp.size)
