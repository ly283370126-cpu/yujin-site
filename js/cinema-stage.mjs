/* ============================================================================
 * 《雨烬 RAIN EMBER》电影级 Cycles OptiX 光追主舞台引擎 (js/cinema-stage.mjs)
 * ----------------------------------------------------------------------------
 * 将 Blender 5.2 + 混元3D高精雕刻 + BlenderKit真高模 + RTX 3050 Cycles OptiX
 * 渲染出的多机位电影大片无缝融入全屏交互官网：
 * - 秒开海报封面 -> 无缝渐入循环电影 MP4（0 黑屏、0 卡顿）
 * - 丝滑鼠标微视差呼吸运镜 + 电影级 Zoom-Warp 空间穿梭转场
 * - 极克制 2D Canvas 前景氛围粒子（贫民区/主视觉：细雨与柔光星火；富人区：香槟金尘）
 * - 精准按 5 大 Cycles 实拍机位对齐的百分比屏幕空间交互热点，完美兼容 AABB 避让系统
 * ============================================================================ */

const CinemaStage = (function () {
  let hostEl = null;
  let stageWrap = null;
  let videoA = null;
  let videoB = null;
  let activeVidIdx = 0;
  let posterEl = null;
  let fxCanvas = null;
  let fxCtx = null;
  let warpVeil = null;

  let isRunning = false;
  let animId = 0;
  let currentZone = "overview";
  let callbacks = {};

  // 平滑鼠标视差状态
  let targetPx = 0, targetPy = 0;
  let curPx = 0, curPy = 0;
  let particles = [];

  const ZONE_MEDIA = {
    overview:    { mp4: "assets/cinema/hero_cinema.mp4",    poster: "assets/cinema/hero_poster.webp",    fx: "storm" },
    slum:        { mp4: "assets/cinema/slum_cinema.mp4",    poster: "assets/cinema/slum_poster.webp",    fx: "slum" },
    rich:        { mp4: "assets/cinema/rich_cinema.mp4",    poster: "assets/cinema/rich_poster.webp",    fx: "gold" },
    rich_window: { mp4: "assets/cinema/window_cinema.mp4",  poster: "assets/cinema/window_poster.webp",  fx: "storm" },
    monster:     { mp4: "assets/cinema/monster_cinema.mp4", poster: "assets/cinema/monster_poster.webp", fx: "ember" },
  };

  // 按 5 大 Cycles 电影机位精准标定的百分比空间坐标（彻底零漂移、零遮挡）
  const CINEMA_ANCHORS = {
    overview: {
      goto_monster: [0.33, 0.25],
      goto_rich:    [0.68, 0.37],
      goto_slum:    [0.83, 0.72],
    },
    slum: {
      char_bai_youmo:        [0.72, 0.34],
      char_jiang_caishan:    [0.82, 0.62],
      char_wandering_zombie: [0.51, 0.56],
      char_chi_kuang:        [0.34, 0.40],
      char_slum_grandma:     [0.24, 0.58],
      char_bully_girl:       [0.64, 0.74],
    },
    rich: {
      char_mask_leader:      [0.50, 0.38],
      char_gold_crack_exec:  [0.32, 0.47],
      char_mensheng_tactical:[0.68, 0.47],
      char_mensheng_suit:    [0.34, 0.70],
      char_mensheng_guard:   [0.66, 0.70],
    },
    rich_window: {
      win_to_slum:     [0.42, 0.58],
      win_to_ballroom: [0.74, 0.70],
    },
    monster: {
      inspect_titan:         [0.46, 0.36],
      dive_slum_from_monster:[0.74, 0.68],
    }
  };

  function initParticles(mode) {
    particles = [];
    const w = window.innerWidth || 1440;
    const h = window.innerHeight || 810;
    const count = mode === "gold" ? 42 : (mode === "ember" ? 54 : 68);
    for (let i = 0; i < count; i++) {
      particles.push({
        x: Math.random() * w,
        y: Math.random() * h,
        vx: mode === "gold" ? (Math.random() - 0.5) * 0.25 : (mode === "ember" ? 0.45 + Math.random() * 0.7 : -1.4 - Math.random() * 1.1),
        vy: mode === "gold" ? -0.18 - Math.random() * 0.32 : (mode === "ember" ? -0.85 - Math.random() * 1.3 : 8.5 + Math.random() * 6.0),
        sz: mode === "gold" ? 1.2 + Math.random() * 2.1 : (mode === "ember" ? 1.2 + Math.random() * 2.2 : 0.8 + Math.random() * 0.7),
        len: 14 + Math.random() * 18,
        alpha: 0.16 + Math.random() * 0.42,
        isEmber: mode === "ember" || (mode !== "gold" && i % 4 === 0),
        phase: Math.random() * Math.PI * 2,
      });
    }
  }

  function buildDOM(elId) {
    hostEl = document.getElementById(elId);
    if (!hostEl) return false;
    if (stageWrap) return true;

    hostEl.innerHTML = `
      <div class="cinema-viewport" id="cinema-viewport">
        <img class="cinema-poster" id="cinema-poster" alt="" />
        <video class="cinema-video is-live" id="cinema-video-a" autoplay muted loop playsinline preload="auto"></video>
        <video class="cinema-video" id="cinema-video-b" autoplay muted loop playsinline preload="auto"></video>
        <div class="cinema-vignette"></div>
        <canvas class="cinema-fx-canvas" id="cinema-fx-canvas"></canvas>
        <div class="cinema-warp-veil" id="cinema-warp-veil"></div>
      </div>
    `;
    stageWrap = document.getElementById("cinema-viewport");
    posterEl  = document.getElementById("cinema-poster");
    videoA    = document.getElementById("cinema-video-a");
    videoB    = document.getElementById("cinema-video-b");
    fxCanvas  = document.getElementById("cinema-fx-canvas");
    warpVeil  = document.getElementById("cinema-warp-veil");
    fxCtx     = fxCanvas ? fxCanvas.getContext("2d") : null;

    resizeCanvas();

    window.addEventListener("pointermove", (e) => {
      if (!isRunning) return;
      const w = window.innerWidth || 1440;
      const h = window.innerHeight || 810;
      targetPx = (e.clientX / w - 0.5) * 2.0;
      targetPy = (e.clientY / h - 0.5) * 2.0;
    }, { passive: true });

    window.addEventListener("resize", resizeCanvas, { passive: true });
    return true;
  }

  function resizeCanvas() {
    if (!fxCanvas) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    fxCanvas.width = Math.floor(window.innerWidth * dpr);
    fxCanvas.height = Math.floor(window.innerHeight * dpr);
    if (fxCtx) fxCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function loadZoneMedia(zoneId, withWarp = false) {
    const media = ZONE_MEDIA[zoneId] || ZONE_MEDIA.overview;
    currentZone = zoneId;
    initParticles(media.fx);

    if (withWarp && stageWrap && warpVeil) {
      stageWrap.classList.remove("is-warping");
      void stageWrap.offsetWidth;
      stageWrap.classList.add("is-warping");
      warpVeil.classList.remove("is-flash");
      void warpVeil.offsetWidth;
      warpVeil.classList.add("is-flash");
      setTimeout(() => {
        if (stageWrap) stageWrap.classList.remove("is-warping");
      }, 620);
    }

    if (posterEl) {
      posterEl.src = media.poster;
    }

    const nextIdx = activeVidIdx === 0 ? 1 : 0;
    const nextVid = nextIdx === 0 ? videoA : videoB;
    const prevVid = activeVidIdx === 0 ? videoA : videoB;
    if (!nextVid) return;

    nextVid.poster = media.poster;
    nextVid.src = media.mp4;
    nextVid.load();

    const activate = () => {
      nextVid.classList.add("is-live");
      if (prevVid) {
        prevVid.classList.remove("is-live");
        setTimeout(() => {
          if (!prevVid.classList.contains("is-live")) prevVid.pause();
        }, 520);
      }
      activeVidIdx = nextIdx;
    };

    nextVid.oncanplay = () => {
      nextVid.oncanplay = null;
      const p = nextVid.play();
      if (p && p.catch) p.catch(() => {});
      activate();
    };
    // 兜底：若 MP4 尚未完全就绪，封面 WebP 已秒展示零黑屏
    const playPromise = nextVid.play();
    if (playPromise && playPromise.catch) playPromise.catch(() => {});
  }

  function projectBeacon(anchorKeyOrPos) {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const zoneMap = CINEMA_ANCHORS[currentZone] || {};
    let uv = null;
    if (typeof anchorKeyOrPos === "string" && zoneMap[anchorKeyOrPos]) {
      uv = zoneMap[anchorKeyOrPos];
    } else if (Array.isArray(anchorKeyOrPos) && anchorKeyOrPos.length === 2) {
      uv = anchorKeyOrPos;
    }
    if (!uv) return { visible: false, x: -999, y: -999 };
    // 随轻微鼠标视差同步偏移热点，保持锚定真实感！
    const x = uv[0] * w - curPx * 14;
    const y = uv[1] * h - curPy * 8;
    return { visible: true, x, y };
  }

  function renderFX(t) {
    if (!fxCtx || !fxCanvas) return;
    const w = window.innerWidth;
    const h = window.innerHeight;
    fxCtx.clearRect(0, 0, w, h);

    const mode = (ZONE_MEDIA[currentZone] || ZONE_MEDIA.overview).fx;
    for (const p of particles) {
      if (mode === "gold") {
        p.x += p.vx + Math.sin(t * 0.7 + p.phase) * 0.18;
        p.y += p.vy;
        if (p.y < -10) { p.y = h + 10; p.x = Math.random() * w; }
        const tw = 0.55 + 0.45 * Math.sin(t * 2.1 + p.phase);
        fxCtx.fillStyle = `rgba(244, 210, 134, ${(p.alpha * tw).toFixed(3)})`;
        fxCtx.beginPath();
        fxCtx.arc(p.x, p.y, p.sz, 0, Math.PI * 2);
        fxCtx.fill();
      } else if (p.isEmber) {
        p.x += p.vx + Math.sin(t * 1.4 + p.phase) * 0.35;
        p.y += p.vy;
        if (p.y < -12 || p.x > w + 12) {
          p.x = Math.random() * w * 0.85;
          p.y = h + 8;
        }
        const tw = 0.65 + 0.35 * Math.sin(t * 5.0 + p.phase);
        fxCtx.fillStyle = `rgba(255, 118, 48, ${(p.alpha * 1.15 * tw).toFixed(3)})`;
        fxCtx.beginPath();
        fxCtx.arc(p.x, p.y, p.sz, 0, Math.PI * 2);
        fxCtx.fill();
      } else {
        p.x += p.vx;
        p.y += p.vy;
        if (p.y > h + 20) { p.y = -20; p.x = Math.random() * (w + 140); }
        fxCtx.strokeStyle = `rgba(168, 212, 255, ${(p.alpha * 0.45).toFixed(3)})`;
        fxCtx.lineWidth = p.sz;
        fxCtx.beginPath();
        fxCtx.moveTo(p.x, p.y);
        fxCtx.lineTo(p.x - p.vx * 1.6, p.y - p.len);
        fxCtx.stroke();
      }
    }
  }

  function loop(nowMs) {
    if (!isRunning) return;
    animId = requestAnimationFrame(loop);
    const t = nowMs * 0.001;

    curPx += (targetPx - curPx) * 0.06;
    curPy += (targetPy - curPy) * 0.06;

    if (stageWrap) {
      const tx = (-curPx * 14).toFixed(2);
      const ty = (-curPy * 8).toFixed(2);
      const mediaEls = stageWrap.querySelectorAll(".cinema-video, .cinema-poster");
      mediaEls.forEach((el) => {
        el.style.transform = `translate3d(${tx}px, ${ty}px, 0) scale(1.045)`;
      });
    }

    renderFX(t);
    if (callbacks.onFrame) {
      callbacks.onFrame(currentZone, projectBeacon);
    }
  }

  function init(elId, opts = {}) {
    callbacks = opts;
    if (!buildDOM(elId)) return;
    loadZoneMedia("overview", false);
    if (!isRunning) {
      isRunning = true;
      animId = requestAnimationFrame(loop);
    }
    if (callbacks.onReady) {
      setTimeout(() => callbacks.onReady(), 180);
    }
  }

  function flyToZone(zoneId) {
    const z = ZONE_MEDIA[zoneId] ? zoneId : "overview";
    const changed = z !== currentZone;
    loadZoneMedia(z, changed);
    if (callbacks.onZoneChange) callbacks.onZoneChange(z);
  }

  function setVisible(vis) {
    if (hostEl) hostEl.style.display = vis ? "block" : "none";
    if (vis && !isRunning) {
      isRunning = true;
      const curV = activeVidIdx === 0 ? videoA : videoB;
      if (curV && curV.play) curV.play().catch(() => {});
      animId = requestAnimationFrame(loop);
    } else if (!vis && isRunning) {
      isRunning = false;
      if (animId) cancelAnimationFrame(animId);
      if (videoA) videoA.pause();
      if (videoB) videoB.pause();
    }
  }

  function getCurrentZone() {
    return currentZone;
  }

  return { init, flyToZone, setVisible, getCurrentZone, projectBeacon };
})();

window.CinemaStage = CinemaStage;
export default CinemaStage;
