# 《雨烬》粉丝向官方站 — 配置与公网部署指南

本网站当前为**纯前端零依赖静态站点**（总体积约 7 MB），已预留好后续公网上线所需的全部配置位。

## 1. 上线前只需改动 `js/config.js`

打开 [config.js](js/config.js) 按需修改以下四处：

1. **社媒与粉丝群链接 (`socials`)**：将 `url: ""` 填入你的 B 站、抖音、小红书、微博、粉丝群链接，保存后按钮会自动从「待配置链接」变为可跳转的「前往关注 →」。
2. **站点信息与分享地址 (`site`)**：上线后将 `shareUrl` 填入正式域名（如 `https://yujin.example.com`），站内复制分享链接会优先使用正式地址。
3. **正片视频源 (`video`)**：
   - 默认模式：`mode: "storyboard"`（播放 `assets/regen/` 下 6 幕纯重绘概念分镜连播，配合雨声氛围，零原视频依赖）。
   - 接入新正片后推荐切换：
     - `mode: "cdn"` + 填入 `cdnSrc`（Cloudflare R2 / 阿里云 OSS / 腾讯云 COS 直链 MP4，保障高并发秒播）。
     - 或 `mode: "embed"` + 填入 `embedUrl`（B 站 / 视频平台嵌入播放器地址，免视频流量成本）。
4. **概念分镜清单 (`storyboardFrames`)**：可随时增删或替换为后续新生成的电影级画面。

## 2. 免费静态托管建议（推荐 Cloudflare Pages / Vercel / GitHub Pages）

- 仓库已通过 `.gitignore` 排除历史弃用大视频与未引用旧资源，整站极度轻量，打开迅速。
- 无需构建命令，直接把仓库根目录作为静态站点根目录部署即可。

## 3. 让投票与留言板实现「全网粉丝互通」

当前 `js/api.js` 默认运行在 **`local` 本地演示模式**（使用浏览器 `localStorage`，不造假票数，但仅访客本人设备可见）。

后续接入真实数据库时，只需提供以下 REST 接口（例如用 Cloudflare Workers + D1 或 Supabase Edge Functions），再将 `js/config.js` 中的 `backend.mode` 改为 `"api"`、`apiBase` 填入接口根路径：

- `GET  /votes`  → 返回各题票数与当前用户选择
- `POST /votes`  → 请求体 `{ pollId, optionId }`，写入后返回最新票数
- `GET  /comments` → 返回审核通过的留言列表
- `POST /comments` → 请求体 `{ nick, tag, text }`，入库并返回最新列表
