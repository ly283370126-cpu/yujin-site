/* 《雨烬》极简电影主站交互引擎 v3
 * 1. 首屏「左侧潜伏怪物 + 右侧阴暗撑伞女生」鼠标「咔刷」双层显影与准星坐标
 * 2. Scroll-driven 滚动视差景深与幕次高亮
 * 3. 雨势 / 雨声联动控制
 * 4. 正片播放器、壁纸/海报工坊抽屉、互动投票/留言/社媒抽屉（零主画卷文字污染）
 */

(function () {
  const CFG = window.YUJIN_CONFIG || {};
  const DATA = window.YUJIN_DATA || {};
  const API = window.YUJIN_API;
  const POSTER = window.YUJIN_POSTER;

  function escapeHtml(s) {
    return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function formatTime(sec) {
    const t = Math.max(0, Math.floor(sec));
    return String(Math.floor(t / 60)).padStart(2, "0") + ":" + String(t % 60).padStart(2, "0");
  }

  const toastEl = document.getElementById("toast");
  let toastTimer = null;
  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add("is-show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("is-show"), 2400);
  }

  /* ------------------------------------------------------------------------
   * 1. 全站雨势与雨声联动
   * ------------------------------------------------------------------------ */
  const rainBtn = document.getElementById("rain-toggle");
  const rainText = document.getElementById("rain-label");
  if (rainBtn && window.SiteRain) {
    const syncRain = (m) => {
      const active = m !== "off";
      rainBtn.classList.toggle("is-on", active);
      rainBtn.setAttribute("aria-pressed", String(active));
      if (rainText) rainText.textContent = window.SiteRain.getLabel(m);
      if (window.RainAmbience && window.RainAmbience.setIntensity) {
        window.RainAmbience.setIntensity(m);
      }
    };
    syncRain(window.SiteRain.getMode());
    rainBtn.addEventListener("click", () => {
      const next = window.SiteRain.cycle();
      syncRain(next);
      showToast(next === "off" ? "已停雨" : `雨势：${window.SiteRain.getLabel(next)}`);
    });
  }

  const audioBtn = document.getElementById("audio-toggle");
  const audioText = document.getElementById("audio-label");
  if (audioBtn && window.RainAmbience) {
    audioBtn.addEventListener("click", () => {
      const playing = window.RainAmbience.toggle();
      audioBtn.classList.toggle("is-blue", playing);
      audioBtn.setAttribute("aria-pressed", String(playing));
      if (audioText) audioText.textContent = playing ? "雨声开" : "雨声";
    });
  }

  /* ------------------------------------------------------------------------
   * 2. 首屏「左侧怪物暗影 + 右侧阴暗撑伞女生」鼠标咔刷显影与绯红光刃
   * ------------------------------------------------------------------------ */
  const heroSplit = document.getElementById("hero-split");
  const monsterReveal = document.getElementById("hero-monster-reveal");
  const swipeBlade = document.getElementById("swipe-blade");

  if (heroSplit && monsterReveal) {
    let enteredOnce = false;
    let curX = -400, curY = -400, curR = 0;
    let tgtX = -400, tgtY = -400, tgtR = 0;
    let active = false;
    let raf = null;

    function fireBlade() {
      if (!swipeBlade) return;
      swipeBlade.classList.remove("is-firing");
      void swipeBlade.offsetWidth;
      swipeBlade.classList.add("is-firing");
    }

    function stepReveal() {
      curX += (tgtX - curX) * 0.2;
      curY += (tgtY - curY) * 0.2;
      curR += (tgtR - curR) * 0.16;

      monsterReveal.style.setProperty("--mx", `${curX.toFixed(1)}px`);
      monsterReveal.style.setProperty("--my", `${curY.toFixed(1)}px`);
      monsterReveal.style.setProperty("--mr", `${curR.toFixed(1)}px`);

      if (active || curR > 2) {
        raf = requestAnimationFrame(stepReveal);
      } else {
        monsterReveal.classList.remove("is-active");
        raf = null;
      }
    }

    heroSplit.addEventListener("pointermove", (e) => {
      const rect = heroSplit.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      tgtX = x;
      tgtY = y;
      const inLeftZone = x < rect.width * 0.58;
      tgtR = inLeftZone ? 260 : 120;

      if (!active) {
        active = true;
        curX = x;
        curY = y;
        monsterReveal.classList.add("is-active");
        if (!enteredOnce) {
          enteredOnce = true;
          fireBlade();
        }
      }
      if (inLeftZone && Math.random() < 0.006) {
        fireBlade();
      }
      if (!raf) raf = requestAnimationFrame(stepReveal);
    }, { passive: true });

    heroSplit.addEventListener("pointerleave", () => {
      active = false;
      tgtR = 0;
      enteredOnce = false;
      if (!raf) raf = requestAnimationFrame(stepReveal);
    });
  }

  /* ------------------------------------------------------------------------
   * 3. 顶部毛玻璃、滚动进度细线、幕次视差与入场动画
   * ------------------------------------------------------------------------ */
  const topbar = document.getElementById("topbar");
  const rail = document.getElementById("scroll-rail");
  const parallaxEls = Array.from(document.querySelectorAll("[data-parallax]"));
  const clipExpandEls = Array.from(document.querySelectorAll("[data-clip-expand]"));
  const wipeFrames = Array.from(document.querySelectorAll("[data-wipe]"));
  const dotLinks = Array.from(document.querySelectorAll(".chapter-dot-link, .reel-item"));
  const actSections = Array.from(new Set(dotLinks.map((a) => a.dataset.act).filter(Boolean))).map((id) => document.getElementById(id)).filter(Boolean);

  let scrollTicking = false;
  function updateScrollEffects() {
    scrollTicking = false;
    const sy = window.scrollY;
    if (topbar) topbar.classList.toggle("is-scrolled", sy > 30);

    const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    if (rail) rail.style.width = `${Math.min(100, (sy / maxScroll) * 100).toFixed(2)}%`;

    const vh = window.innerHeight;
    for (let i = 0; i < parallaxEls.length; i++) {
      const el = parallaxEls[i];
      const r = el.getBoundingClientRect();
      if (r.bottom < -120 || r.top > vh + 120) continue;
      const progress = (r.top + r.height * 0.5 - vh * 0.5) / vh;
      const shift = progress * -54;
      const scale = 1.04 + Math.max(0, 0.045 - Math.abs(progress) * 0.035);
      el.style.setProperty("--py", `${shift.toFixed(1)}px`);
      el.style.setProperty("--ps", scale.toFixed(3));
    }

    // 滚轮驱动第 04 幕宽银幕缝隙撕开效果
    for (let i = 0; i < clipExpandEls.length; i++) {
      const el = clipExpandEls[i];
      const r = el.getBoundingClientRect();
      const t = Math.max(0, Math.min(1, (vh - r.top) / (vh * 0.92)));
      const eased = 1 - Math.pow(1 - t, 3);
      const insetX = (1 - eased) * 18;
      el.style.setProperty("--clip-x", `${insetX.toFixed(2)}%`);
    }

    for (let i = 0; i < wipeFrames.length; i++) {
      const el = wipeFrames[i];
      const r = el.getBoundingClientRect();
      el.classList.toggle("in-view", r.top < vh * 0.78 && r.bottom > 80);
    }
  }

  window.addEventListener("scroll", () => {
    if (!scrollTicking) {
      scrollTicking = true;
      requestAnimationFrame(updateScrollEffects);
    }
  }, { passive: true });
  updateScrollEffects();

  if ("IntersectionObserver" in window) {
    const riseObs = new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add("in");
            obs.unobserve(e.target);
          }
        });
      },
      { threshold: 0.14 }
    );
    document.querySelectorAll(".rise").forEach((el) => riseObs.observe(el));

    const actObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            dotLinks.forEach((d) => d.classList.toggle("is-active", d.dataset.act === e.target.id));
          }
        });
      },
      { rootMargin: "-40% 0px -45% 0px" }
    );
    actSections.forEach((s) => actObs.observe(s));
  } else {
    document.querySelectorAll(".rise").forEach((el) => el.classList.add("in"));
  }

  /* ------------------------------------------------------------------------
   * 4. 侧滑抽屉系统（壁纸与海报 / 互动与留言 / 关注与后台）
   * ------------------------------------------------------------------------ */
  const drawerMasks = Array.from(document.querySelectorAll(".drawer-mask"));
  let posterInited = false;

  function openDrawer(id) {
    drawerMasks.forEach((m) => m.classList.toggle("is-open", m.id === id));
    document.body.style.overflow = "hidden";
    if (id === "drawer-media" && !posterInited) {
      posterInited = true;
      refreshPoster();
    }
  }

  function closeDrawers() {
    drawerMasks.forEach((m) => m.classList.remove("is-open"));
    if (!playerModal || !playerModal.classList.contains("is-open")) {
      document.body.style.overflow = "";
    }
  }

  document.addEventListener("click", (e) => {
    const openBtn = e.target.closest("[data-open-drawer]");
    if (openBtn) {
      e.preventDefault();
      openDrawer(openBtn.dataset.openDrawer);
      return;
    }
    if (e.target.closest("[data-close-drawer]") || e.target.classList.contains("drawer-mask")) {
      closeDrawers();
    }
  });

  // 抽屉内标签切换
  document.querySelectorAll(".d-tabs").forEach((group) => {
    group.addEventListener("click", (e) => {
      const btn = e.target.closest(".d-tab");
      if (!btn) return;
      const target = btn.dataset.dTab;
      group.querySelectorAll(".d-tab").forEach((t) => t.classList.toggle("is-active", t === btn));
      const host = group.closest(".drawer-body");
      host.querySelectorAll(".d-panel").forEach((p) => {
        p.hidden = p.id !== target;
      });
      if (target === "panel-poster") refreshPoster();
    });
  });

  // 渲染壁纸（优先展示全新重绘电影大片！）
  const regenWallpapers = [
    { file: "assets/regen/hero_street.jpg", title: "末日暴雨街", res: "重绘高清 16:9" },
    { file: "assets/regen/scene_heroine.jpg", title: "姜彩杉 · 念力", res: "重绘高清 16:9" },
    { file: "assets/regen/scene_hero.jpg", title: "白宥默 · 夜班", res: "重绘高清 16:9" },
    { file: "assets/regen/scene_mutant.jpg", title: "异变破门", res: "重绘高清 16:9" },
    { file: "assets/regen/scene_shutter.jpg", title: "铁皮裂隙", res: "重绘高清 16:9" },
    { file: "assets/regen/scene_micro.jpg", title: "蓝核异变", res: "重绘高清 16:9" }
  ];
  const portraitWallpapers = [
    { file: "assets/regen/portrait_heroine.jpg", title: "姜彩杉 立绘", res: "3:4 竖版" },
    { file: "assets/regen/portrait_hero.jpg", title: "白宥默 立绘", res: "3:4 竖版" },
    { file: "assets/regen/portrait_mutant.jpg", title: "异变体 档案", res: "3:4 竖版" }
  ];

  const wpDeskEl = document.getElementById("d-wp-desktop");
  if (wpDeskEl) {
    wpDeskEl.innerHTML = regenWallpapers
      .map((w) => `<div class="d-wp-card"><img src="${w.file}" alt="${w.title}" loading="lazy" /><div class="d-wp-foot"><span>${w.title}</span><a href="${w.file}" download="雨烬-${w.title}.jpg">下载</a></div></div>`)
      .join("");
  }
  const wpMobEl = document.getElementById("d-wp-mobile");
  if (wpMobEl) {
    wpMobEl.innerHTML = portraitWallpapers
      .map((w) => `<div class="d-wp-card is-mobile"><img src="${w.file}" alt="${w.title}" loading="lazy" /><div class="d-wp-foot"><span>${w.title}</span><a href="${w.file}" download="雨烬-${w.title}.jpg">下载</a></div></div>`)
      .join("");
  }

  // 海报工坊
  const posterCanvas = document.getElementById("poster-canvas");
  const posterNick = document.getElementById("poster-nick");
  const posterSel = document.getElementById("poster-bg-sel");
  function refreshPoster() {
    if (!POSTER || !posterCanvas) return;
    const bgSrc = posterSel ? posterSel.value : "assets/regen/portrait_mutant.jpg";
    POSTER.render(posterCanvas, {
      bgSrc,
      label: "档案 EP.01 · 03:26",
      quote: "“这雨连下好几天了，到底什么时候才停。”",
      nickname: posterNick ? posterNick.value : ""
    });
  }
  if (posterSel) posterSel.addEventListener("change", refreshPoster);
  if (posterNick) posterNick.addEventListener("input", refreshPoster);
  const posterDl = document.getElementById("poster-dl");
  if (posterDl) {
    posterDl.addEventListener("click", () => {
      refreshPoster();
      setTimeout(() => {
        const a = document.createElement("a");
        a.download = "雨烬-官方分享海报.png";
        a.href = posterCanvas.toDataURL("image/png");
        a.click();
        showToast("已下载高清分享海报");
      }, 90);
    });
  }

  // 投票与留言板（抽屉内保持简洁真实，无假票数）
  const pollBox = document.getElementById("d-poll-box");
  if (pollBox && API && DATA.polls && DATA.polls[0]) {
    const poll = DATA.polls[0];
    let vs = {};
    const paintPoll = () => {
      const rec = vs[poll.id] || { counts: {}, myChoice: null };
      const total = poll.options.reduce((s, o) => s + (rec.counts[o.id] || 0), 0);
      pollBox.innerHTML =
        `<p style="margin:0 0 12px;font-size:0.94rem;">${escapeHtml(poll.question)}</p>` +
        poll.options
          .map((o) => {
            const c = rec.counts[o.id] || 0;
            const pct = total > 0 ? Math.round((c / total) * 100) : 0;
            return `<button type="button" class="poll-opt${rec.myChoice === o.id ? " is-picked" : ""}" data-opt="${o.id}"><span class="poll-bar" style="width:${pct}%"></span><span class="poll-opt-inner"><span>${escapeHtml(o.text)}</span><span class="mono" style="font-size:0.74rem;color:var(--text-3);">${total > 0 ? `${pct}% · ${c}` : "投票"}</span></span></button>`;
          })
          .join("") +
        `<div style="margin-top:8px;font-size:0.72rem;color:var(--text-3);">当前为本地演示模式 · 预留云端 API</div>`;
    };
    pollBox.addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-opt]");
      if (!btn) return;
      vs = await API.castVote(poll.id, btn.dataset.opt);
      paintPoll();
      showToast("已记录投票");
    });
    API.getVotes().then((r) => {
      vs = r || {};
      paintPoll();
    });
  }

  const cForm = document.getElementById("d-comment-form");
  const cList = document.getElementById("d-comment-list");
  if (cForm && cList && API) {
    const paintComments = (items) => {
      cList.innerHTML = items
        .map((c) => `<li class="c-item"><div class="c-meta"><span>${escapeHtml(c.nick)}</span><span class="mono">${escapeHtml(c.time)}</span></div><p class="c-text">${escapeHtml(c.text)}</p></li>`)
        .join("");
    };
    cForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const nick = document.getElementById("d-nick").value;
      const text = document.getElementById("d-text").value.trim();
      if (!text) return;
      const list = await API.addComment({ nick, tag: "雨烬观众", text });
      document.getElementById("d-text").value = "";
      paintComments(list);
      showToast("留言已存入本地演示板");
    });
    API.getComments().then(paintComments);
  }

  // 关注入口（读 js/config.js）
  const sList = document.getElementById("d-social-list");
  if (sList) {
    sList.innerHTML = (CFG.socials || [])
      .map((s) =>
        s.url
          ? `<a class="social-row" href="${escapeHtml(s.url)}" target="_blank" rel="noopener"><span>${escapeHtml(s.name)}</span><span style="color:var(--accent-blue);">前往 →</span></a>`
          : `<button type="button" class="social-row" data-pending="${escapeHtml(s.name)}"><span>${escapeHtml(s.name)}</span><span>待配置</span></button>`
      )
      .join("");
    sList.addEventListener("click", (e) => {
      const b = e.target.closest("[data-pending]");
      if (b) showToast(`请在 js/config.js 填入「${b.dataset.pending}」地址`);
    });
  }

  /* ------------------------------------------------------------------------
   * 5. 正片 / 纯重绘概念分镜放映室（零原视频画面；支持后续一键切换 cdn / embed）
   * ------------------------------------------------------------------------ */
  const playerModal = document.getElementById("player-modal");
  const videoStage = document.getElementById("video-stage");
  const ctrlWrap = document.getElementById("player-ctrl");
  const seekInput = document.getElementById("seek-input");
  const seekFill = document.getElementById("seek-fill");
  const ctrlTime = document.getElementById("ctrl-time");
  const ctrlPlay = document.getElementById("ctrl-play");
  const ctrlMute = document.getElementById("ctrl-mute");
  const ctrlFs = document.getElementById("ctrl-fs");

  const vCfg = CFG.video || { mode: "storyboard" };
  const isEmbed = vCfg.mode === "embed" && Boolean(vCfg.embedUrl);
  const isCdnVideo = vCfg.mode === "cdn" && Boolean(vCfg.cdnSrc);
  const sbFrames = CFG.storyboardFrames || [];
  let sbTimer = null;
  let sbIdx = 0;
  let sbPlaying = false;
  let activeVideo = null;

  function showSbFrame(idx) {
    if (!videoStage || !sbFrames.length) return;
    sbIdx = (idx + sbFrames.length) % sbFrames.length;
    const f = sbFrames[sbIdx];
    const imgs = videoStage.querySelectorAll(".sb-img");
    imgs.forEach((im, i) => im.classList.toggle("is-show", i === sbIdx));
    const titleEl = videoStage.querySelector(".sb-title");
    const subEl = videoStage.querySelector(".sb-sub");
    if (titleEl) titleEl.textContent = f.title;
    if (subEl) subEl.textContent = f.sub;
    if (seekFill) seekFill.style.width = `${((sbIdx + 1) / sbFrames.length) * 100}%`;
    if (seekInput) { seekInput.max = String(sbFrames.length - 1); seekInput.value = String(sbIdx); }
    if (ctrlTime) ctrlTime.textContent = `幕 0${sbIdx + 1} / 0${sbFrames.length}`;
    if (ctrlPlay) ctrlPlay.textContent = sbPlaying ? "暂停" : "播放";
  }

  function startSbLoop() {
    clearInterval(sbTimer);
    sbPlaying = true;
    if (ctrlPlay) ctrlPlay.textContent = "暂停";
    sbTimer = setInterval(() => showSbFrame(sbIdx + 1), 4600);
  }

  function stopSbLoop() {
    clearInterval(sbTimer);
    sbPlaying = false;
    if (ctrlPlay) ctrlPlay.textContent = "播放";
  }

  function openPlayer(startHint = 0) {
    if (!playerModal || !videoStage) return;
    closeDrawers();
    playerModal.classList.add("is-open");
    document.body.style.overflow = "hidden";

    if (isEmbed) {
      if (ctrlWrap) ctrlWrap.hidden = true;
      videoStage.innerHTML = `<iframe src="${escapeHtml(vCfg.embedUrl)}" allowfullscreen allow="autoplay; fullscreen"></iframe>`;
      return;
    }

    if (isCdnVideo) {
      if (ctrlWrap) ctrlWrap.hidden = false;
      if (window.RainAmbience) window.RainAmbience.duckForVideo(true);
      videoStage.innerHTML = `<video id="feature-video" src="${escapeHtml(vCfg.cdnSrc)}" playsinline controls></video>`;
      activeVideo = videoStage.querySelector("video");
      if (activeVideo) {
        activeVideo.addEventListener("loadedmetadata", () => {
          try { activeVideo.currentTime = Math.max(0, startHint); } catch (_) {}
          activeVideo.play().catch(() => {});
        }, { once: true });
      }
      return;
    }

    // 默认模式：100% 纯重绘电影分镜概念放映室（零原视频画面）
    if (ctrlWrap) ctrlWrap.hidden = false;
    if (ctrlMute) ctrlMute.hidden = true;
    videoStage.innerHTML = `<div class="sb-stage">${sbFrames
      .map((f, i) => `<img class="sb-img${i === 0 ? " is-show" : ""}" src="${escapeHtml(f.src)}" alt="${escapeHtml(f.title)}" />`)
      .join("")}<div class="sb-caption"><div class="sb-title"></div><div class="sb-sub"></div></div></div>`;
    const initialIdx = Math.max(0, Math.min(sbFrames.length - 1, Number(startHint) || 0));
    startSbLoop();
    showSbFrame(initialIdx);
  }

  function closePlayer() {
    if (!playerModal) return;
    stopSbLoop();
    if (activeVideo) { activeVideo.pause(); activeVideo = null; }
    if (videoStage) videoStage.innerHTML = "";
    playerModal.classList.remove("is-open");
    document.body.style.overflow = "";
    if (window.RainAmbience) window.RainAmbience.duckForVideo(false);
  }

  document.addEventListener("click", (e) => {
    const p = e.target.closest("[data-play]");
    if (p) {
      e.preventDefault();
      openPlayer(Number(p.dataset.play || 0));
    }
  });
  if (document.getElementById("player-close")) document.getElementById("player-close").addEventListener("click", closePlayer);
  if (playerModal) playerModal.addEventListener("click", (e) => { if (e.target === playerModal) closePlayer(); });
  if (ctrlPlay) ctrlPlay.addEventListener("click", () => {
    if (isCdnVideo && activeVideo) {
      activeVideo.paused ? activeVideo.play() : activeVideo.pause();
    } else if (sbFrames.length) {
      sbPlaying ? stopSbLoop() : startSbLoop();
    }
  });
  if (seekInput) seekInput.addEventListener("input", () => {
    if (!isCdnVideo && !isEmbed && sbFrames.length) {
      showSbFrame(Number(seekInput.value));
    }
  });
  if (ctrlFs && videoStage) ctrlFs.addEventListener("click", () => {
    if (!document.fullscreenElement) videoStage.requestFullscreen && videoStage.requestFullscreen();
    else document.exitFullscreen && document.exitFullscreen();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (playerModal && playerModal.classList.contains("is-open")) closePlayer();
      else closeDrawers();
    }
  });
})();
