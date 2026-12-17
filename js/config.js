/* ============================================================================
 * 《雨烬》五重无缝连通空间官网 — 全局叙事与海拔坐标配置 (js/config.js)
 * ============================================================================ */

window.YUJIN_CONFIG = {
  site: {
    title: "雨烬",
    subtitle: "首尔微雨夜 · 连续三维空间档案",
    shareTagline: "雨烬 · 首尔微雨夜三维空间",
    shareUrl: "https://ly283370126-cpu.github.io/yujin-site/"
  },

  video: {
    mode: "storyboard",
    cdnSrc: "",
    embedUrl: ""
  },

  backend: {
    mode: "local",
    apiBase: ""
  },

  // 严格对应单根 10 控制点闭合 Catmull-Rom 样条曲线 u = z / 5000 (k = z / 500) 的五个无缝空间区段
  rings: [
    {
      id: "ring-1",
      zStart: 0,
      zFocus: 150,
      zEnd: 620,
      elevation: 28.4,
      floor: "高层 · 玄关",
      title: "门缝之后",
      line: "私享黑金石材电梯门厅尽头，高定胡桃木与香槟古铜大门留着一道暖光。",
      hint: "滚动滚轮顺滑推门步入顶层奢华观景厅"
    },
    {
      id: "ring-2",
      zStart: 620,
      zFocus: 1000,
      zEnd: 1750,
      elevation: 28.0,
      floor: "高层 · 临窗",
      title: "雨烬",
      line: "威士忌与黑金大理石映着窗外热闹的首尔夜街，里里拉拉的小雨里，左墙古铜阳角后正探出窥视的暗影。",
      hint: "左侧墙角潜伏个体正在窥视窗外 · 滚动滚轮滑出落地窗掠向韩国热闹街面"
    },
    {
      id: "ring-3",
      zStart: 1750,
      zFocus: 2500,
      zEnd: 3150,
      elevation: 14.5,
      floor: "街景 · 滑降",
      title: "微雨人间",
      line: "淅淅沥沥的夜雨洗亮了韩文店招与透明雨伞，镜头顺着街楼暖光滑向一楼街角。",
      hint: "一镜到底摇臂滑降 · 衔接大楼底层 24 小时便利店"
    },
    {
      id: "ring-4",
      zStart: 3150,
      zFocus: 3500,
      zEnd: 4150,
      elevation: 1.2,
      floor: "1F · 街口",
      title: "隔窗双生",
      line: "一扇通透的便利店落地玻璃，隔开了门外雨中的悬浮硬币与门内的守夜店员。",
      hint: "左右移动视线切换店外微雨与店内声场 · 点击人物查阅档案"
    },
    {
      id: "ring-5",
      zStart: 4150,
      zFocus: 4500,
      zEnd: 5000,
      elevation: 0.8,
      floor: "侧巷 · 裂隙",
      title: "暗巷回环",
      line: "绕过便利店石墙转进侧巷，撕裂的金属卷帘门深处无缝通回顶层私享玄关。",
      hint: "查阅分镜与原画壁纸 · 继续滚动推进穿入暗场无缝回环至高层玄关"
    }
  ],

  characters: {
    entity: {
      code: "个体 X-01",
      status: "墙角趴伏 · 窥视窗外",
      ability: "暗影贴附 / 异常感知",
      name: "异变体",
      role: "高层室内左墙角潜伏个体（待三视图升级高精模型）",
      portrait: "assets/regen/portrait_mutant.jpg",
      fullPage: "character-entity.html",
      ringTarget: 1000,
      playIndex: 1,
      summary: "紧贴高层室内左侧墙壁转角暗影趴伏，利爪扣扶在墙沿棱线上，仅从墙后探出半颗头颅死死窥视窗外热闹的首尔夜街。",
      nodes: "00:35 · 02:16 · 03:20",
      trait: "避开窗外街市投射进室内的暖光区，始终藏身于内墙背光侧。"
    },
    jiang: {
      code: "档案 C-01",
      status: "已淋雨 · 街头觉醒",
      ability: "局部磁场与金属操控",
      name: "姜彩杉",
      role: "首尔街口便利店外目击者",
      portrait: "assets/regen/portrait_heroine.jpg",
      fullPage: "character-jiang.html",
      ringTarget: 3500,
      playIndex: 3,
      summary: "站在街角便利店外的微雨夜色里，指尖上方五枚韩元银色硬币违背重力静静悬停自转。",
      nodes: "00:10 · 01:00 · 02:23",
      trait: "淋雨后体温骤降但意识清醒，前臂浮现极细微的冷白生物电脉络。"
    },
    bai: {
      code: "档案 S-02",
      status: "未淋雨 · 室内幸存",
      ability: "高频异常感知 / 守夜记录",
      name: "白宥默",
      role: "24 小时便利店夜班店员",
      portrait: "assets/regen/portrait_hero.jpg",
      fullPage: "character-bai.html",
      ringTarget: 3500,
      playIndex: 4,
      summary: "守在街角便利店明亮冷白灯光下的未淋雨者，隔着通透的玻璃门注视着门外操控硬币的少女。",
      nodes: "00:18 · 01:42 · 03:05",
      trait: "右颊留有一道旧浅伤痕，对玻璃外侧的微弱异动极度警觉。"
    }
  },

  storyboardFrames: [
    { src: "assets/regen/seoul_lively_drizzle.jpg",    title: "序 · 微雨首尔", sub: "窗外全景 · 热闹街市与南山塔夜色" },
    { src: "assets/regen/penthouse_macro.jpg",         title: "壹 · 墙角窥伺", sub: "高层暗室 · 隔窗凝视繁华人间" },
    { src: "assets/regen/store_confrontation.jpg",     title: "贰 · 隔窗双生", sub: "1F 便利店 · 悬浮硬币与守夜人" },
    { src: "assets/regen/scene_heroine.jpg",           title: "叁 · 金属磁浮", sub: "姜彩杉 · 微雨觉醒记录" },
    { src: "assets/regen/scene_micro.jpg",             title: "肆 · 雨滴样本", sub: "微观记录 · 异常因子" },
    { src: "assets/regen/scene_shutter.jpg",           title: "伍 · 侧巷裂隙", sub: "便利店侧巷 · 扭曲卷帘门回环" }
  ],

  wallpapers: {
    desktop: [
      { file: "assets/regen/seoul_lively_drizzle.jpg",    title: "首尔热闹街市微雨全景", res: "16:9 超清无雾" },
      { file: "assets/regen/store_confrontation.jpg",     title: "便利店隔窗双生对峙", res: "16:9 院线宽画幅" },
      { file: "assets/regen/penthouse_wide.jpg",          title: "汉江高空雨夜剧照", res: "16:9 院线宽画幅" },
      { file: "assets/regen/penthouse_macro.jpg",         title: "落地窗水滴近景剧照", res: "16:9 院线宽画幅" },
      { file: "assets/regen/seoul_plunge.jpg",            title: "首尔十字街口俯瞰", res: "16:9 院线宽画幅" },
      { file: "assets/regen/scene_shutter.jpg",           title: "侧巷卷帘门裂隙", res: "16:9 院线宽画幅" }
    ],
    mobile: [
      { file: "assets/regen/portrait_heroine.jpg",        title: "姜彩杉 · 悬浮硬币", res: "3:4 竖版立绘" },
      { file: "assets/regen/portrait_hero.jpg",           title: "白宥默 · 便利店夜班", res: "3:4 竖版立绘" },
      { file: "assets/regen/portrait_mutant.jpg",         title: "异变体 · 雨巷暗影", res: "3:4 竖版档案" }
    ]
  },

  socials: [
    { id: "bilibili", name: "B 站", desc: "正片与空间幕后", url: "" },
    { id: "douyin", name: "抖音", desc: "高光分镜切片", url: "" },
    { id: "xiaohongshu", name: "小红书", desc: "高清剧照与设定", url: "" },
    { id: "weibo", name: "微博", desc: "连载动态与讨论", url: "" },
    { id: "group", name: "观众交流群", desc: "抢先体验后续章节", url: "" }
  ]
};
