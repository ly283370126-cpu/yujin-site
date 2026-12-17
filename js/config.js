/* ============================================================================
 * 《雨烬》全重绘视觉官网 — 集中配置与扩展底座
 * ----------------------------------------------------------------------------
 * 1. 本站 100% 采用生成模型重绘的高清电影资产（assets/regen/），零原视频画面。
 * 2. video.mode 支持：
 *    - "storyboard"：默认播放纯重绘电影概念分镜连播（零原片帧，配合雨声氛围）
 *    - "cdn"       ：填入你新生成的正片 MP4 直链后切换为真实视频播放
 *    - "embed"     ：填入 B 站 / 外部嵌入播放器链接
 * 3. backend.mode 切换 "api" 并填入 apiBase 即可接入真实粉丝投票/留言/内容后端。
 * ============================================================================ */

window.YUJIN_CONFIG = {
  site: {
    title: "雨烬",
    subtitle: "档案 01 · 末日暴雨视觉站",
    shareTagline: "雨烬 · 档案 01",
    shareUrl: "https://ly283370126-cpu.github.io/yujin-site/"
  },

  video: {
    mode: "storyboard", // "storyboard" | "cdn" | "embed"
    cdnSrc: "",         // 填入后续新生成正片的 MP4/CDN 地址
    embedUrl: ""        // 填入后续发布的 B 站 / 平台嵌入链接
  },

  backend: {
    mode: "local", // "local" | "api"
    apiBase: ""
  },

  storyboardFrames: [
    { src: "assets/regen/hero_street.jpg",      title: "序 · 暴雨落城", sub: "档案 01 · S2A 街区" },
    { src: "assets/regen/scene_micro.jpg",      title: "壹 · 黑雨蚀变", sub: "微观异常记录" },
    { src: "assets/regen/portrait_hero.jpg",    title: "贰 · 白宥默",   sub: "未淋雨 · 夜班店员" },
    { src: "assets/regen/scene_heroine.jpg",    title: "叁 · 姜彩杉",   sub: "已淋雨 · 操控金属" },
    { src: "assets/regen/scene_mutant.jpg",     title: "肆 · 门外失控", sub: "高危个体接近" },
    { src: "assets/regen/scene_shutter.jpg",    title: "伍 · 铁皮裂隙", sub: "档案中断" }
  ],

  socials: [
    { id: "bilibili", name: "B 站", desc: "正片与幕后更新", url: "" },
    { id: "douyin", name: "抖音", desc: "高光预告切片", url: "" },
    { id: "xiaohongshu", name: "小红书", desc: "高清海报与设定", url: "" },
    { id: "weibo", name: "微博", desc: "档案讨论与动态", url: "" },
    { id: "group", name: "粉丝交流群", desc: "抢先预览重构进展", url: "" }
  ]
};
