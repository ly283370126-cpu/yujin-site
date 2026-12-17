/* ============================================================================
 * 《雨烬 RAIN EMBER》全局三维空间坐标、好坏阵营对立角色与怪物数据配置
 * (js/world-config.js)
 * ============================================================================ */

window.YUJIN_WORLD_CONFIG = {
  site: {
    title: "雨烬",
    enTitle: "RAIN EMBER",
    subtitle: "贫富撕裂 · 母体降临 · 全三维沉浸官网"
  },

  // 三大主空间 + 扩展机位（Three.js 坐标系：tx = bx, ty = bz, tz = -by）
  zones: {
    overview: {
      id: "overview",
      name: "雨烬总览",
      tag: "主视觉 · 四维拆解",
      subtitle: "母体巨兽正在撕裂右下贫民区，隔江高处富人区仍在载歌载舞。",
      hint: "直接点击画面的「贫民区」或「富人区」即可 3D 穿梭进入 · 拖动画面可环视",
      camPos: [1.0, 11.8, 27.2],
      camTarget: [2.2, 8.6, -4.0],
      fov: 46
    },
    slum: {
      id: "slum",
      name: "贫民区 · 断桥雨巷",
      tag: "下城废墟 · 暴雨失控",
      subtitle: "高架桥在巨兽利爪下折断，老旧居民楼与 S2A 便利店外，游荡尸正从暴雨积水中起身。",
      hint: "点击场景中的游荡尸或善阵营角色锚点查阅档案 · 拖动环视雨夜街巷",
      camPos: [12.0, 2.45, 14.2],
      camTarget: [11.4, 2.85, 2.0],
      fov: 52
    },
    rich: {
      id: "rich",
      name: "富人区 · 门生黑金庄园",
      tag: "山顶穹顶 · 载歌载舞",
      subtitle: "隔绝酸雨的黑金大理石双旋楼梯宴会大厅内，十六位假面权贵正随华尔兹旋转举杯，对岸火光只是佐酒背景。",
      hint: "点击「落地窗回望」可从豪宅二层露台俯瞰对岸燃烧的贫民区与巨兽 · 拖动环视舞池",
      camPos: [18.5, 14.7, -28.4],
      camTarget: [18.5, 15.8, -44.2],
      fov: 55
    },
    rich_window: {
      id: "rich_window",
      name: "富人区 · 观景落地窗",
      tag: "二层露台 · 俯瞰下城",
      subtitle: "立于门生庄园二层挑空黑金露台，隔汉江无遮挡俯瞰对岸被母体撕裂的贫民区。",
      hint: "点击返回舞池大厅，或一键隔江俯冲穿梭进入贫民区街巷",
      camPos: [18.5, 18.4, -29.8],
      camTarget: [2.5, 8.8, 2.5],
      fov: 52
    },
    monster: {
      id: "monster",
      name: "猩红母体 · 细胞溯源",
      tag: "高危零号 · 近距观测",
      subtitle: "巨型双凹红细胞在背后释放冰蓝生物电弧，二十二条猩红神经触须随脉搏狂舞，利爪持续撕裂高架桥。",
      hint: "点击「查阅母体档案」进入深渊 3D 强力检视台 · 拖动可多角度观测母体",
      camPos: [3.2, 12.2, 14.4],
      camTarget: [-3.2, 10.6, 1.4],
      fov: 48
    }
  },

  // 阵营定义（鲜明好坏对立 + 失控深渊怪物）
  factions: {
    good: {
      id: "good",
      name: "破雨守望",
      badge: "善阵营 · 贫民区幸存与觉醒者",
      color: "#68B8FF",
      glow: "rgba(104, 184, 255, 0.42)",
      zone: "slum",
      motto: "在黑雨吞没下城之前，守住最后一道微光。"
    },
    evil: {
      id: "evil",
      name: "门生永生会",
      badge: "恶阵营 · 富人区财阀与武装爪牙",
      color: "#E8B866",
      glow: "rgba(232, 184, 102, 0.45)",
      zone: "rich",
      motto: "下城在暴雨中焚毁，山顶的香槟与圆舞曲永不落幕。"
    },
    monster: {
      id: "monster",
      name: "失控深渊",
      badge: "母体与病毒异变体 · 撕裂贫民区",
      color: "#FF2A45",
      glow: "rgba(255, 42, 69, 0.48)",
      zone: "monster",
      motto: "从微观红细胞裂变而出的猩红灾厄，吞噬一切失序血肉。"
    }
  },

  // 全员强力渲染角色与怪物数据库（全部源自即梦画布无损 4K/5K 原图精修）
  characters: [
    // ======================== 善阵营（破雨守望 · 贫民区） ========================
    {
      id: "bai_youmo",
      name: "白宥默",
      enName: "BAI YOUMO",
      faction: "good",
      zone: "slum",
      role: "未淋雨守夜人 · S2A 便利店夜班店员",
      power: "高频异常感知 / 避雨求生直觉",
      status: "坚守贫民区便利店",
      threat: 78,
      stats: { 生存: 92, 意志: 95, 异能: 48, 机动: 84 },
      summary: "栖身在首尔老旧居民楼四层的普通青年，右颊留着一道旧伤痕。黑雨倾盆第五夜，他守在 S2A 便利店冷白灯光下，成为隔窗见证姜彩衫觉醒与贫民区沦陷的唯一未淋雨者。",
      quote: "「把门锁死……外面的雨，根本不是从天上落下来的。」",
      outfits: [
        {
          label: "S2A 便利店工服",
          front: "assets/characters/bai_store_front.webp",
          side:  "assets/characters/bai_store_side.webp",
          back:  "assets/characters/bai_store_back.webp",
          face:  "assets/characters/bai_store_face.webp",
          sheet: "assets/characters/bai_store_sheet.webp"
        },
        {
          label: "暴雨黑雨衣",
          front: "assets/characters/bai_raincoat_front.webp",
          side:  "assets/characters/bai_raincoat_side.webp",
          back:  "assets/characters/bai_raincoat_back.webp",
          face:  "assets/characters/bai_raincoat_face.webp",
          sheet: "assets/characters/bai_raincoat_sheet.webp"
        },
        {
          label: "出租屋睡衣",
          front: "assets/characters/bai_pajama_front.webp",
          side:  "assets/characters/bai_pajama_side.webp",
          back:  "assets/characters/bai_pajama_back.webp",
          face:  "assets/characters/bai_pajama_face.webp",
          sheet: "assets/characters/bai_pajama_sheet.webp"
        }
      ],
      worldAnchor: [15.6, 4.1, 4.4]
    },
    {
      id: "jiang_caishan",
      name: "姜彩衫",
      enName: "JIANG CAISHAN",
      faction: "good",
      zone: "slum",
      role: "黑雨觉醒者 · 破局核心",
      power: "局部磁场畸变 / 金属悬停操控",
      status: "已淋雨 · 意识清醒",
      threat: 91,
      stats: { 生存: 86, 意志: 96, 异能: 94, 机动: 88 },
      summary: "在暴雨夜从财阀晚宴逃出的 23 岁女孩，淋入异变黑雨后非但未沦为游荡尸，反而在指尖唤醒掌控金属磁场的异能。她执意逆流而上，直指山顶门生会的永生黑幕。",
      quote: "「池旷，别来救我……这场雨是他们亲手放下来的。」",
      outfits: [
        {
          label: "暗夜黑绸晚裙",
          front: "assets/characters/jiang_caishan_front.webp",
          side:  "assets/characters/jiang_caishan_side.webp",
          back:  "assets/characters/jiang_caishan_back.webp",
          face:  "assets/characters/jiang_caishan_face.webp",
          sheet: "assets/characters/jiang_caishan_sheet.webp"
        }
      ],
      worldAnchor: [14.1, 2.1, 7.6]
    },
    {
      id: "chi_kuang",
      name: "池旷",
      enName: "CHI KUANG",
      faction: "good",
      zone: "slum",
      role: "财阀叛逆少年 · 潜行反叛者",
      power: "内线情报密钥 / 门生权限破解",
      status: "倒戈潜入下城",
      threat: 84,
      stats: { 生存: 80, 意志: 91, 异能: 72, 机动: 90 },
      summary: "出身清潭顶层财阀家族的冷冽少年，本应待在山顶黑金庄园举杯狂欢，却因目睹永生计划拿贫民区做活体试验而彻底决裂，冒死冲入暴雨寻找姜彩衫。",
      quote: "「你答应过我的……绝不会死在这场雨里。」",
      outfits: [
        {
          label: "清潭财阀校服",
          front: "assets/characters/chi_kuang_front.webp",
          side:  "assets/characters/chi_kuang_side.webp",
          back:  "assets/characters/chi_kuang_back.webp",
          face:  "assets/characters/chi_kuang_face.webp",
          sheet: "assets/characters/chi_kuang_sheet.webp"
        },
        {
          label: "5K 面部四视角",
          front: "assets/characters/chi_kuang_face_front.webp",
          side:  "assets/characters/chi_kuang_face_side.webp",
          back:  "assets/characters/chi_kuang_face_back.webp",
          face:  "assets/characters/chi_kuang_face_face.webp",
          sheet: "assets/characters/chi_kuang_face_sheet.webp"
        }
      ],
      worldAnchor: [8.2, 4.2, 2.6]
    },
    {
      id: "slum_grandma",
      name: "坡巷老奶奶",
      enName: "HILLSIDE ELDER",
      faction: "good",
      zone: "slum",
      role: "贫民区老居民 · 活体见证者",
      power: "老巷避难暗道记忆",
      status: "困守红砖棚户",
      threat: 35,
      stats: { 生存: 68, 意志: 94, 异能: 15, 机动: 40 },
      summary: "一生居住在首尔山坡红砖老屋的底层老人。每次抬头都能望见山顶富人区通明的金光，而今夜黑雨倾泻、巨兽撕裂高架桥，她是下城万千无辜平民最真实的缩影。",
      quote: "「山顶上的灯越亮，咱们坡底下的雨就下得越黑啊……」",
      outfits: [
        {
          label: "蓝灰旧棉袄",
          front: "assets/characters/slum_grandma_front.webp",
          side:  "assets/characters/slum_grandma_side.webp",
          back:  "assets/characters/slum_grandma_back.webp",
          face:  "assets/characters/slum_grandma_face.webp",
          sheet: "assets/characters/slum_grandma_sheet.webp"
        }
      ],
      worldAnchor: [7.2, 2.2, 7.8]
    },

    // ======================== 恶阵营（门生永生会 · 富人区） ========================
    {
      id: "mask_leader",
      name: "黑金面具领袖",
      enName: "THE SOVEREIGN",
      faction: "evil",
      zone: "rich",
      role: "门生会最高主宰 · 「永生计划」发起人",
      power: "人工降雨气象控制 / MAX 基因原液垄断",
      status: "坐镇富人区二层露台",
      threat: 99,
      stats: { 权势: 100, 谋略: 99, 武力: 88, 冷酷: 100 },
      summary: "站在山顶黑金大理石露台正中的幕后统治者。身披定制黑色长礼服大衣，摘下黑金竖纹面具后露出冷峻优雅的中年真容。正是他下令启动人工降雨车，以整座贫民区为培养皿筛选永生基因。",
      quote: "「The Immortality Project commences now. 下城的痛苦，是进化的门票。」",
      outfits: [
        {
          label: "黑金面具 · 领袖全装",
          front: "assets/characters/mask_leader_front.webp",
          side:  "assets/characters/mask_leader_side.webp",
          back:  "assets/characters/mask_leader_back.webp",
          face:  "assets/characters/mask_leader_face.webp",
          sheet: "assets/characters/mask_leader_sheet.webp"
        }
      ],
      worldAnchor: [18.5, 19.1, -42.3]
    },
    {
      id: "gold_crack_exec",
      name: "金裂面具执政官",
      enName: "KINTSUGI ARCHON",
      faction: "evil",
      zone: "rich",
      role: "门生核心执政官 · 晚宴总控",
      power: "财阀资本调度 / 生物舱权限",
      status: "主持黑金假面晚宴",
      threat: 93,
      stats: { 权势: 95, 谋略: 94, 武力: 76, 冷酷: 96 },
      summary: "佩戴金缮裂纹黑面具的高阶执政官，眉心烙印立体门生金徽。当巨兽在江对面掀翻高架桥时，他仍在双旋转楼梯大厅内举起香槟，指挥乐队将圆舞曲奏得更响。",
      quote: "「不必看窗外，各位贵宾——今晚的烟花与哀嚎，都已计入入场券。」",
      outfits: [
        {
          label: "黑丝绒金裂礼服",
          front: "assets/characters/gold_crack_exec_front.webp",
          side:  "assets/characters/gold_crack_exec_side.webp",
          back:  "assets/characters/gold_crack_exec_back.webp",
          face:  "assets/characters/gold_crack_exec_face.webp",
          sheet: "assets/characters/gold_crack_exec_sheet.webp"
        }
      ],
      worldAnchor: [22.4, 13.3, -36.8]
    },
    {
      id: "mensheng_guard",
      name: "门生 · 重装武装卫队",
      enName: "AEGIS ENFORCER",
      faction: "evil",
      zone: "rich",
      role: "黑金庄园特级肃清部队",
      power: "碳纤战术护甲 / 消音突击火力",
      status: "封锁山顶防线",
      threat: 90,
      stats: { 权势: 72, 谋略: 78, 武力: 96, 冷酷: 95 },
      summary: "全副武装的门生私兵精锐，头戴封闭式黑金徽记战术头盔与防弹插板，负责在山顶大门与封锁线上格杀任何试图逃出贫民区的感染者或幸存者。",
      quote: "「封锁线越界者，无论是否感染，一律就地清除。」",
      outfits: [
        {
          label: "重装战术护甲",
          front: "assets/characters/mensheng_guard_front.webp",
          side:  "assets/characters/mensheng_guard_side.webp",
          back:  "assets/characters/mensheng_guard_back.webp",
          face:  "assets/characters/mensheng_guard_face.webp",
          sheet: "assets/characters/mensheng_guard_sheet.webp"
        }
      ],
      worldAnchor: [14.4, 17.3, -42.5]
    },
    {
      id: "mensheng_tactical",
      name: "暗金门生 · 战术特勤",
      enName: "GILDED OPERATIVE",
      faction: "evil",
      zone: "rich",
      role: "人工降雨车护航与外勤清道夫",
      power: "气象扩散投放 / 现场样本回收",
      status: "外勤机动巡逻",
      threat: 86,
      stats: { 权势: 74, 谋略: 82, 武力: 89, 冷酷: 92 },
      summary: "身穿暗金门生徽记防雨战术夹克的秘密外勤特工，驾驶人工降雨气象车潜伏于雨云边缘，负责回收高阶异变体样本与拦截目击者。",
      quote: "「气象投放完成，下城污染度已达阈值，开始回收样本。」",
      outfits: [
        {
          label: "暗金战术夹克",
          front: "assets/characters/mensheng_tactical_front.webp",
          side:  "assets/characters/mensheng_tactical_side.webp",
          back:  "assets/characters/mensheng_tactical_back.webp",
          face:  "assets/characters/mensheng_tactical_face.webp",
          sheet: "assets/characters/mensheng_tactical_sheet.webp"
        }
      ],
      worldAnchor: [22.6, 17.3, -42.5]
    },
    {
      id: "mensheng_suit",
      name: "门生 · 假面权贵宾客",
      enName: "VIP MASQUERADE",
      faction: "evil",
      zone: "rich",
      role: "山顶晚宴投资人与永生席位竞拍者",
      power: "巨额资本 / VIP 黑金通行卡",
      status: "舞池载歌载舞中",
      threat: 70,
      stats: { 权势: 90, 谋略: 80, 武力: 42, 冷酷: 91 },
      summary: "凭黑金邀请函乘防弹轿车抵达庄园的匿名顶层富豪。戴上漆黑金徽面具后彻底抛弃道德束缚，在水晶吊灯下优雅起舞，把下城的灾变当作一场盛大演出。",
      quote: "「干杯，敬我们即将买下的下一个百年。」",
      outfits: [
        {
          label: "定制黑西装面具",
          front: "assets/characters/mensheng_suit_front.webp",
          side:  "assets/characters/mensheng_suit_side.webp",
          back:  "assets/characters/mensheng_suit_back.webp",
          face:  "assets/characters/mensheng_suit_face.webp",
          sheet: "assets/characters/mensheng_suit_sheet.webp"
        }
      ],
      worldAnchor: [14.4, 13.3, -36.8]
    },
    {
      id: "bully_girl",
      name: "校园霸凌女反派",
      enName: "RECKLESS BULLY",
      faction: "evil",
      zone: "slum",
      role: "恶劣施暴者 · 危机引爆导火索",
      power: "暴力欺凌 / 极端利己",
      status: "游走于雨夜街头",
      threat: 62,
      stats: { 权势: 58, 谋略: 48, 武力: 66, 冷酷: 85 },
      summary: "身着黑机车皮衣与链条破洞牛仔裤的傲慢高中女生，在灾变降临前就肆意践踏弱者；黑雨来袭后为了自保不择手段，将他人推入致命雨幕。",
      quote: "「哭什么哭？谁让你站得离门那么近。」",
      outfits: [
        {
          label: "黑皮衣破洞丹宁",
          front: "assets/characters/bully_girl_front.webp",
          side:  "assets/characters/bully_girl_side.webp",
          back:  "assets/characters/bully_girl_back.webp",
          face:  "assets/characters/bully_girl_face.webp",
          sheet: "assets/characters/bully_girl_sheet.webp"
        }
      ],
      worldAnchor: [9.4, 1.8, 9.6]
    },

    // ======================== 失控深渊（病毒异变怪物 · 撕裂贫民区） ========================
    {
      id: "rain_ember_titan",
      name: "雨烬母体巨兽",
      enName: "RAIN EMBER TITAN",
      faction: "monster",
      zone: "monster",
      role: "零号灾害母体 · 贫民区撕裂者",
      power: "细胞生物电共振 / 猩红熔岩触须 / 建筑撕裂",
      status: "正在撕裂贫民区高架桥",
      threat: 100,
      stats: { 破坏: 100, 再生: 98, 感染: 100, 压迫: 100 },
      summary: "从微观变异红细胞剧烈增殖诞生的十八米猩红灾厄。漆黑炭化躯壳内部流淌着灼热熔岩脉络，背后连接着悬浮的发光红细胞母体，正挥舞巨爪将下城高架桥与老楼撕成燃烧废墟。",
      quote: "「轰鸣撕裂高架桥的瞬间，整片天空的雨都烧成了绯红色。」",
      outfits: [
        {
          label: "参考主海报 · 母体降临",
          front: "assets/scenes/ref_poster.webp",
          side:  "assets/scenes/ref_poster.webp",
          back:  "assets/scenes/ref_poster.webp",
          face:  "assets/scenes/ref_poster.webp",
          sheet: "assets/scenes/ref_poster.webp"
        }
      ],
      worldAnchor: [-2.8, 12.2, 2.0]
    },
    {
      id: "wandering_zombie",
      name: "游荡尸 · 全三阶演化体",
      enName: "WANDERING INFECTED",
      faction: "monster",
      zone: "slum",
      role: "黑雨感染集群 · 贫民区猎杀者",
      power: "骨刺增生 / 晶化甲壳 / 群体狂暴",
      status: "三只已侵入贫民区街巷",
      threat: 94,
      stats: { 破坏: 92, 再生: 89, 感染: 97, 压迫: 95 },
      summary: "接触黑雨后迅速异变的平民宿主，随体内红细胞畸变呈现三阶段恐怖演化：从一阶灰败丧尸，到二阶血肉多眼骨刺狂暴体，最终蜕变为刀枪不入的三阶冰蓝晶化机甲异化体。",
      quote: "「第一步是幻觉与呕吐，第三十分钟后，他们不再是人类。」",
      outfits: [
        {
          label: "三阶 · 晶化异化体",
          front: "assets/characters/zombie_stage3_front.webp",
          side:  "assets/characters/zombie_stage3_side.webp",
          back:  "assets/characters/zombie_stage3_back.webp",
          face:  "assets/characters/zombie_stage3_face.webp",
          sheet: "assets/characters/zombie_stage3_sheet.webp"
        },
        {
          label: "二阶 · 血肉骨刺变异体",
          front: "assets/characters/zombie_stage2_front.webp",
          side:  "assets/characters/zombie_stage2_side.webp",
          back:  "assets/characters/zombie_stage2_back.webp",
          face:  "assets/characters/zombie_stage2_face.webp",
          sheet: "assets/characters/zombie_stage2_sheet.webp"
        },
        {
          label: "一阶 · 基础感染丧尸",
          front: "assets/characters/zombie_stage1_front.webp",
          side:  "assets/characters/zombie_stage1_side.webp",
          back:  "assets/characters/zombie_stage1_back.webp",
          face:  "assets/characters/zombie_stage1_face.webp",
          sheet: "assets/characters/zombie_stage1_sheet.webp"
        }
      ],
      worldAnchor: [11.8, 2.3, 6.2]
    }
  ],

  // 电影光追成片剧照 + 即梦原画画廊
  gallery: [
    { src: "assets/cinema/hero_poster.webp",       title: "【光追大片】总览 · 23.9万面猩红母体与双城撕裂", zone: "overview" },
    { src: "assets/cinema/monster_poster.webp",    title: "【光追大片】猩红母体 · 混元雕刻超低微距特写",   zone: "monster" },
    { src: "assets/cinema/slum_poster.webp",       title: "【光追大片】贫民区 · 湿滑街景与三阶游荡尸实拍", zone: "slum" },
    { src: "assets/cinema/rich_poster.webp",       title: "【光追大片】富人区 · 镀金水晶吊灯与真人华尔兹", zone: "rich" },
    { src: "assets/cinema/window_poster.webp",     title: "【光追大片】落地窗 · 隔江高空俯瞰燃烧下城",     zone: "rich_window" },
    { src: "assets/scenes/ref_poster.webp",        title: "《雨烬 RAIN EMBER》主题概念原图", zone: "overview" },
    { src: "assets/scenes/slum_hillside.webp",     title: "贫民区棚户远眺山顶富人区豪宅",     zone: "slum" },
    { src: "assets/scenes/rich_manor_gate.webp",   title: "富人区 · 门生山顶黑金庄园大门",     zone: "rich" },
    { src: "assets/scenes/rich_ballroom_stair.webp", title: "富人区 · 黑金大理石双旋楼梯大厅", zone: "rich" },
    { src: "assets/scenes/rich_ballroom_party.webp", title: "富人区 · 假面权贵载歌载舞晚宴",   zone: "rich" },
    { src: "assets/scenes/slum_apartment.webp",    title: "贫民区 · 暴雨老旧韩国居民楼",       zone: "slum" },
    { src: "assets/scenes/slum_store_front.webp",  title: "贫民区 · S2A 便利店雨夜卷帘门",     zone: "slum" },
    { src: "assets/scenes/rich_car_mask.webp",     title: "门生豪车 · 黑金面具与邀请函",       zone: "rich" },
    { src: "assets/scenes/mensheng_truck.webp",    title: "门生黑科技 · 人工降雨气象车",       zone: "rich" }
  ]
};
