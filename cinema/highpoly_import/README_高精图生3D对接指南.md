# 《雨烬 RAIN EMBER》高精人物与怪物 · 在线图生 3D 对接与一键替换指南

由于本机显卡为 RTX 3050（4GB 显存），无法在本地运行动辄需要 12GB~24GB 显存的开源 3D 大模型。为了让你随时把**即梦 5K 人物与怪物设定原图**直接升级为**几十万面带真实 4K 法线贴图的电影级高精 3D 模型**，本管线已经为你做好了**全自动热加载与一键重渲对接**。

---

## 一、推荐在线图生 3D 平台（实测最稳、中文直连友好）
1. **腾讯混元 3D（强烈推荐 · 国内直连，每天送免费生成额度）**：https://3d.hunyuan.tencent.com/
   - 支持**多视角图生 3D**（直接上传正面 + 侧面 + 背面三张图！），导出格式选 **GLB**。
2. **Tripo3D（高精雕刻与怪物肌理极强）**：https://www.tripo3d.ai/
   - 导出格式选 **GLB（PBR 材质）**。
3. **Meshy（支持自动 A-Pose / T-Pose 与骨骼绑定）**：https://www.meshy.ai/

---

## 二、直接可用于上传生成 3D 的高清原图清单（均已为你精裁归档完毕）
请将生成的 `.glb` 模型按以下**对应文件名**放入本目录（`E:\Desktop\雨烬网站\cinema\highpoly_import\`）：

| 目标 GLB 文件名 | 角色 / 怪物 | 推荐上传的现成精裁原图（正/侧/背已切好，直接拖入平台即可） |
| :--- | :--- | :--- |
| **`monster.glb`** | **雨烬猩红母体巨兽**（替换电影场景主巨兽） | `assets\scenes\ref_poster.webp`（主视觉参考图） |
| **`zombie_stage3.glb`** | **游荡尸 · 三阶晶化异化体**（替换贫民区 1 号游荡尸） | `assets\characters\zombie_stage3_front.webp` + `_side.webp` + `_back.webp` |
| **`zombie_stage2.glb`** | **游荡尸 · 二阶骨刺变异体**（替换贫民区 2 号游荡尸） | `assets\characters\zombie_stage2_front.webp` + `_side.webp` + `_back.webp` |
| **`zombie_stage1.glb`** | **游荡尸 · 一阶感染体**（替换贫民区 3 号游荡尸） | `assets\characters\zombie_stage1_front.webp` + `_side.webp` + `_back.webp` |
| **`bai_youmo.glb`** | **白宥默**（善阵营 · 网站 3D 检视台自动解锁真 360° 模型） | `assets\characters\bai_store_front.webp` + `_side.webp` + `_back.webp` |
| **`jiang_caishan.glb`** | **姜彩衫**（善阵营 · 网站 3D 检视台自动解锁真 360° 模型） | `assets\characters\jiang_caishan_front.webp` + `_side.webp` + `_back.webp` |
| **`chi_kuang.glb`** | **池旷**（善阵营 · 网站 3D 检视台自动解锁真 360° 模型） | `assets\characters\chi_kuang_front.webp` + `_side.webp` + `_back.webp` |
| **`mask_leader.glb`** | **黑金面具领袖**（恶阵营 · 替换富人区二层露台 BOSS + 3D 检视台） | `assets\characters\mask_leader_front.webp` + `_side.webp` + `_back.webp` |
| **`gold_crack_exec.glb`** | **金裂面具执政官**（恶阵营 · 网站 3D 检视台自动解锁真 360° 模型） | `assets\characters\gold_crack_exec_front.webp` + `_side.webp` + `_back.webp` |
| **`mensheng_guard.glb`** | **门生 · 重装武装卫队**（恶阵营 · 网站 3D 检视台自动解锁真 360° 模型） | `assets\characters\mensheng_guard_front.webp` + `_side.webp` + `_back.webp` |

---

## 三、放入 `.glb` 后如何一键生效？
1. **网站 3D 角色强力检视台（免重渲，秒生效）**：
   - 将对应角色 `.glb` 同步复制到 `E:\Desktop\雨烬网站\assets\models\characters\`（或运行下方一键脚本），网页中的 `character-stage.mjs` 会自动检测该文件，自动将 2.5D 立绘升级为**真 360° 自由旋转高精 3D 人物模型 + 阵营光环底座**！
2. **Blender Cycles 电影场景自动替换并重渲大片**：
   - 命令行执行：
     ```powershell
     python "E:\Desktop\雨烬网站\cinema\import_and_rerender.py"
     ```
   - 脚本会自动把 `highpoly_import\` 中的 `.glb` 同步给网页，并调用本机 Blender 5.2 + RTX 3050 OptiX 自动对齐模型身高、站位与材质，重新生成电影级大片！
