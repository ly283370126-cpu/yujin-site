# -*- coding: utf-8 -*-
"""
《雨烬 RAIN EMBER》高精图生 3D 模型一键同步与 Cycles 重渲脚本
放入混元 3D / Tripo / Meshy 导出的 .glb 到 cinema/highpoly_import/ 后运行本脚本即可：
1. 自动将角色/怪物 .glb 同步复制到网站 assets/models/characters/（网站 3D 检视台立即解锁真 360° 高精模型！）
2. 自动重建 Blender Cycles 电影总工程并按需重渲 5 大电影机位预览图
"""
import os
import shutil
import subprocess
import sys

ROOT = r"E:\Desktop\雨烬网站"
MIRROR = r"C:\Users\Administrator\.gemini\antigravity\scratch\yujin-site"
HP_DIR = os.path.join(ROOT, "cinema", "highpoly_import")
WEB_CHAR_GLB = os.path.join(ROOT, "assets", "models", "characters")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
BUILD_SCRIPT = os.path.join(ROOT, "cinema", "build_yujin_cinema.py")

os.makedirs(WEB_CHAR_GLB, exist_ok=True)

glbs = [f for f in os.listdir(HP_DIR) if f.lower().endswith(".glb")]
print(f"[高精导入] 检测到 {len(glbs)} 个自定义高精 .glb 模型: {glbs}")

for f in glbs:
    src = os.path.join(HP_DIR, f)
    dst = os.path.join(WEB_CHAR_GLB, f)
    shutil.copy2(src, dst)
    if os.path.exists(MIRROR):
        mdst = os.path.join(MIRROR, "assets", "models", "characters")
        os.makedirs(mdst, exist_ok=True)
        shutil.copy2(src, os.path.join(mdst, f))
    print(f"  -> 已同步至网页 3D 角色舞台: {f}")

if "--skip-render" not in sys.argv:
    print("[高精导入] 正在调用 Blender 5.2 + RTX 3050 OptiX 自动装配并重新渲染五机位电影试片...")
    subprocess.run([BLENDER, "--background", "--python", BUILD_SCRIPT, "--", "--preview"], check=True)
    print("[高精导入] 重渲完成！预览图位于 cinema/previews/")
