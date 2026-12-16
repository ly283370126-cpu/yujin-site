/* 《雨烬》电影级真实降雨引擎 v2
 * - 三层景深渐变雨丝 + 玻璃微滑落水珠 + 底部水面微涟漪
 * - 核心交互：鼠标周围半径内的雨丝与水花丝滑插值变为绯红/暗烬红（血雨异变场）
 * - 鼠标移动产生极轻柔的空气微扰偏转，60/120fps 零抖动、不拦截任何点击操作
 */

window.SiteRain = (function () {
  const canvas = document.getElementById("site-rain");
  const flashEl = document.getElementById("rain-flash");
  if (!canvas) {
    return { getMode: () => "off", getLabel: () => "停雨", setMode: () => "off", cycle: () => "off" };
  }

  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const ctx = canvas.getContext("2d", { alpha: true });
  if (!ctx) {
    return { getMode: () => "off", getLabel: () => "停雨", setMode: () => "off", cycle: () => "off" };
  }

  const MODES = {
    off:     { label: "停雨", density: 0,   speed: 0,    wind: 0,    alpha: 0,    ripples: 0,    flash: false },
    drizzle: { label: "细雨", density: 105, speed: 0.78, wind: -24,  alpha: 0.78, ripples: 0.65, flash: false },
    night:   { label: "夜雨", density: 215, speed: 1.05, wind: -52,  alpha: 1.0,  ripples: 1.25, flash: false },
    storm:   { label: "暴雨", density: 340, speed: 1.52, wind: -140, alpha: 1.28, ripples: 2.0,  flash: true }
  };
  const ORDER = ["night", "storm", "drizzle", "off"];

  let mode = reduced ? "off" : "night";
  let width = 0;
  let height = 0;
  let drops = [];
  let baseDropCount = 0;
  let splashes = [];
  let streaks = [];
  let rafId = null;
  let last = performance.now();
  let nextFlashAt = performance.now() + 9000;

  // 鼠标丝滑追踪状态（带惯性阻尼与速度感）
  const pointer = {
    targetX: -9999,
    targetY: -9999,
    x: -9999,
    y: -9999,
    vx: 0,
    vy: 0,
    active: 0,       // 0..1 平滑淡入淡出
    inside: false,
    radius: 215,     // 鼠标区域雨滴转红半径
    surge: 0         // 左键点击瞬间放大的雨势与染红范围脉冲 (0..1)
  };

  function smoothstep(edge0, edge1, x) {
    const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
    return t * t * (3 - 2 * t);
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function makeDrop(randomY) {
    const r = Math.random();
    // 0: 远景细密  1: 中景主力  2: 近景清晰
    const layer = r < 0.45 ? 0 : r < 0.84 ? 1 : 2;
    const len = layer === 0 ? 18 + Math.random() * 18 : layer === 1 ? 30 + Math.random() * 28 : 48 + Math.random() * 42;
    const speed = layer === 0 ? 480 + Math.random() * 160 : layer === 1 ? 780 + Math.random() * 260 : 1180 + Math.random() * 380;
    const alpha = layer === 0 ? 0.08 + Math.random() * 0.06 : layer === 1 ? 0.15 + Math.random() * 0.11 : 0.24 + Math.random() * 0.16;
    return {
      layer,
      x: Math.random() * (width + 360) - 90,
      y: randomY ? Math.random() * (height + 120) - 60 : -80 - Math.random() * 240,
      len,
      speed,
      alpha,
      lineW: layer === 0 ? 0.65 : layer === 1 ? 1.0 : 1.55,
      windMul: layer === 0 ? 0.52 : layer === 1 ? 0.92 : 1.25,
      redMix: 0 // 每一根雨丝独立的平滑转红记忆，彻底消除闪烁！
    };
  }

  function makeStreak() {
    return {
      x: Math.random() * width,
      y: Math.random() * height,
      r: 1.0 + Math.random() * 1.45,
      speed: 14 + Math.random() * 26,
      tail: 22 + Math.random() * 52,
      wobble: Math.random() * Math.PI * 2,
      alpha: 0.09 + Math.random() * 0.10,
      redMix: 0
    };
  }

  function rebuild() {
    const cfg = MODES[mode];
    const scale = Math.min(1.4, Math.max(0.65, width / 1440));
    baseDropCount = Math.round(cfg.density * scale);
    drops = Array.from({ length: baseDropCount }, () => makeDrop(true));
    const stCount = mode === "off" ? 0 : Math.min(20, Math.round((mode === "storm" ? 18 : mode === "night" ? 12 : 6) * scale));
    streaks = Array.from({ length: stCount }, makeStreak);
    if (mode === "off") {
      splashes = [];
      ctx.clearRect(0, 0, width, height);
    }
  }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.max(1, Math.floor(width * dpr));
    canvas.height = Math.max(1, Math.floor(height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    pointer.radius = Math.max(165, Math.min(245, width * 0.165));
    rebuild();
  }

  function triggerFlash() {
    if (!flashEl) return;
    flashEl.classList.remove("is-flashing");
    void flashEl.offsetWidth;
    flashEl.classList.add("is-flashing");
  }

  // 根据红蓝混合度生成颜色
  function rainRGB(mix, isTip) {
    // 常态：冷银蓝 (176, 212, 238) / 尖端 (222, 240, 255)
    // 异变：绯红 (218, 44, 52) / 尖端亮绯红 (255, 92, 98)
    const r = Math.round(lerp(isTip ? 222 : 176, isTip ? 255 : 216, mix));
    const g = Math.round(lerp(isTip ? 240 : 212, isTip ? 92 : 42, mix));
    const b = Math.round(lerp(isTip ? 255 : 238, isTip ? 98 : 50, mix));
    return `${r},${g},${b}`;
  }

  function tick(now) {
    if (mode === "off") {
      rafId = null;
      return;
    }

    const dt = Math.min(0.045, Math.max(0.004, (now - last) / 1000));
    last = now;
    const cfg = MODES[mode];

    // 丝滑阻尼更新鼠标场（左键点击时 surge 平滑扩散并回落，加大局部雨滴效应）
    pointer.surge = Math.max(0, pointer.surge - dt * 0.62);
    const surgeEase = pointer.surge * pointer.surge;
    const targetActive = pointer.inside ? 1 : 0;
    pointer.active += (targetActive - pointer.active) * Math.min(1, dt * 8.5);
    if (pointer.active > 0.01) {
      const nx = pointer.x + (pointer.targetX - pointer.x) * Math.min(1, dt * 15);
      const ny = pointer.y + (pointer.targetY - pointer.y) * Math.min(1, dt * 15);
      pointer.vx = (nx - pointer.x) / dt;
      pointer.vy = (ny - pointer.y) / dt;
      pointer.x = nx;
      pointer.y = ny;
    }

    ctx.clearRect(0, 0, width, height);
    ctx.lineCap = "round";

    // 1. 玻璃表面滑落的细小水珠（进入鼠标区域仅水珠自身丝滑变红，绝无土气背景光晕！）
    for (let i = 0; i < streaks.length; i++) {
      const s = streaks[i];
      let targetRed = 0;
      if (pointer.active > 0.02) {
        const dist = Math.hypot(s.x - pointer.x, s.y - pointer.y);
        targetRed = (1 - smoothstep(pointer.radius * 0.18, pointer.radius * 1.05, dist)) * pointer.active;
      }
      s.redMix += (targetRed - s.redMix) * Math.min(1, dt * 10);

      const sway = Math.sin(now * 0.0013 + s.wobble) * 5;
      const midRgb = rainRGB(s.redMix, false);
      const tipRgb = rainRGB(s.redMix, true);
      const g = ctx.createLinearGradient(s.x, s.y - s.tail, s.x, s.y);
      g.addColorStop(0, `rgba(${midRgb}, 0)`);
      g.addColorStop(1, `rgba(${midRgb}, ${s.alpha * (0.65 + s.redMix * 0.45)})`);
      ctx.strokeStyle = g;
      ctx.lineWidth = s.r * (0.85 + s.redMix * 0.25);
      ctx.beginPath();
      ctx.moveTo(s.x - sway * 0.2, s.y - s.tail);
      ctx.lineTo(s.x, s.y);
      ctx.stroke();

      ctx.fillStyle = `rgba(${tipRgb}, ${Math.min(0.85, s.alpha * (1.15 + s.redMix * 0.9))})`;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fill();

      s.y += s.speed * cfg.speed * dt;
      if (s.y - s.tail > height + 24) {
        s.x = Math.random() * width;
        s.y = -24 - Math.random() * 140;
        s.redMix = 0;
      }
    }

    // 2. 三层景深雨丝 + 仅雨滴本身在鼠标与点击波纹范围内平滑染红并微幅偏转
    const rLimit = pointer.radius + surgeEase * 210;
    const rSq = rLimit * rLimit;
    const speedBoost = 1 + surgeEase * 0.55;
    for (let i = 0; i < drops.length; i++) {
      const d = drops[i];
      let targetRed = 0;
      let pushX = 0;

      if (pointer.active > 0.01 || surgeEase > 0.01) {
        const dxp = d.x - pointer.x;
        const dyp = d.y - pointer.y;
        const dSq = dxp * dxp + dyp * dyp;
        if (dSq < rSq * 1.25) {
          const dist = Math.sqrt(dSq);
          const prox = 1 - smoothstep(rLimit * 0.14, rLimit, dist);
          targetRed = prox * Math.max(pointer.active, surgeEase);
          const speedClamp = Math.max(-260, Math.min(260, pointer.vx * 0.18));
          pushX = speedClamp * prox * d.windMul * 0.48 + (dxp / Math.max(dist, 18)) * prox * (24 + surgeEase * 68) * d.windMul;
        }
      }

      d.redMix += (targetRed - d.redMix) * Math.min(1, dt * (targetRed > d.redMix ? 15 : 6.5));

      const vx = cfg.wind * d.windMul + pushX;
      const vy = d.speed * cfg.speed * speedBoost;
      const drawLen = d.len * (1 + d.redMix * 0.18 + surgeEase * 0.25);
      const dx = vx * (drawLen / Math.max(vy, 1));
      const baseA = Math.min(0.58, d.alpha * cfg.alpha);
      const a = Math.min(0.92, baseA + d.redMix * 0.42);

      const midRgb = rainRGB(d.redMix, false);
      const tipRgb = rainRGB(d.redMix, true);

      const grad = ctx.createLinearGradient(d.x - dx, d.y - drawLen, d.x, d.y);
      grad.addColorStop(0, `rgba(${midRgb}, 0)`);
      grad.addColorStop(0.68, `rgba(${midRgb}, ${a * 0.7})`);
      grad.addColorStop(1, `rgba(${tipRgb}, ${a})`);

      ctx.strokeStyle = grad;
      ctx.lineWidth = d.lineW * (1 + d.redMix * 0.42 + surgeEase * 0.28);
      ctx.beginPath();
      ctx.moveTo(d.x - dx, d.y - drawLen);
      ctx.lineTo(d.x, d.y);
      ctx.stroke();

      d.x += vx * dt;
      d.y += vy * dt;

      if (d.y - d.len > height + 26 || d.x < -260 || d.x > width + 260) {
        if (d.layer >= 1 && d.x > 0 && d.x < width && splashes.length < 34 && Math.random() < 0.28 * cfg.ripples) {
          splashes.push({
            x: d.x,
            y: height - 4 - Math.random() * 28,
            r: 1.5,
            maxR: 10 + Math.random() * 15,
            alpha: d.layer === 2 ? 0.38 : 0.24,
            redMix: d.redMix
          });
        }
        if (drops.length > baseDropCount) {
          drops.splice(i, 1);
          i--;
        } else {
          drops[i] = makeDrop(false);
        }
      }
    }

    // 3. 底部溅起的水花椭圆涟漪
    for (let i = splashes.length - 1; i >= 0; i--) {
      const sp = splashes[i];
      sp.r += 46 * dt;
      const ratio = sp.r / sp.maxR;
      if (ratio >= 1) {
        splashes.splice(i, 1);
        continue;
      }
      const rgb = rainRGB(sp.redMix, true);
      ctx.strokeStyle = `rgba(${rgb}, ${sp.alpha * (1 - ratio)})`;
      ctx.lineWidth = 0.9;
      ctx.beginPath();
      ctx.ellipse(sp.x, sp.y, sp.r, sp.r * 0.26, 0, 0, Math.PI * 2);
      ctx.stroke();
    }

    // 4. 仅暴雨模式偶发低频远空微光
    if (cfg.flash && now >= nextFlashAt) {
      triggerFlash();
      nextFlashAt = now + 9500 + Math.random() * 10500;
    }

    rafId = requestAnimationFrame(tick);
  }

  function start() {
    if (!rafId && mode !== "off" && !document.hidden) {
      last = performance.now();
      rafId = requestAnimationFrame(tick);
    }
  }

  function setMode(nextMode) {
    if (!MODES[nextMode]) return mode;
    mode = nextMode;
    document.body.dataset.rainMode = mode;
    rebuild();
    if (mode === "off") {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = null;
      }
    } else {
      nextFlashAt = performance.now() + 7000 + Math.random() * 7000;
      start();
    }
    return mode;
  }

  function cycle() {
    const idx = ORDER.indexOf(mode);
    return setMode(ORDER[(idx + 1) % ORDER.length]);
  }

  // 鼠标 / 触控事件监听（passive 不阻塞滚动！）
  window.addEventListener("pointermove", (e) => {
    if (!pointer.inside) {
      pointer.x = e.clientX;
      pointer.y = e.clientY;
    }
    pointer.targetX = e.clientX;
    pointer.targetY = e.clientY;
    pointer.inside = true;
  }, { passive: true });

  window.addEventListener("pointerdown", (e) => {
    // 左键点击瞬间加大该区域的雨滴染红与雨势脉冲，并激起双层绯红雨滴涟漪
    if (e.button === 0 && mode !== "off") {
      pointer.x = e.clientX;
      pointer.y = e.clientY;
      pointer.targetX = e.clientX;
      pointer.targetY = e.clientY;
      pointer.inside = true;
      pointer.surge = 1;
      for (let i = 0; i < 2; i++) {
        if (splashes.length < 44) {
          splashes.push({
            x: e.clientX,
            y: e.clientY,
            r: 5 + i * 10,
            maxR: 46 + i * 28,
            alpha: i === 0 ? 0.56 : 0.32,
            redMix: 1
          });
        }
      }
      // 同步让周围 16 颗雨滴快速加速溅落增加“雨滴加大”的电影冲击感
      for (let k = 0; k < 16; k++) {
        if (drops.length < 420) {
          const nd = makeDrop(false);
          nd.x = e.clientX + (Math.random() - 0.5) * 340;
          nd.y = Math.max(-60, e.clientY - 120 - Math.random() * 240);
          nd.redMix = 1;
          nd.layer = 2;
          nd.len = 52 + Math.random() * 38;
          nd.lineW = 1.6;
          drops.push(nd);
        }
      }
    }
  }, { passive: true });

  document.addEventListener("pointerleave", () => {
    pointer.inside = false;
  });

  window.addEventListener("blur", () => {
    pointer.inside = false;
  });

  resize();
  document.body.dataset.rainMode = mode;
  start();

  let resizeTimer = null;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(resize, 160);
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = null;
      }
    } else {
      start();
    }
  });

  return {
    getMode: () => mode,
    getLabel: (m) => (MODES[m || mode] ? MODES[m || mode].label : "停雨"),
    setMode,
    cycle
  };
})();
