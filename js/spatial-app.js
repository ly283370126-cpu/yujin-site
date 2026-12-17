/* ============================================================================
 * 《雨烬》无缝样条空间运镜主控编排 (js/spatial-app.js)
 * ============================================================================ */

import Spatial3DEngine from "./spatial-3d-engine.mjs";

(function () {
  const CFG = window.YUJIN_CONFIG || {};
  const DATA = window.YUJIN_DATA || {};
  const API = window.YUJIN_API;
  const POSTER = window.YUJIN_POSTER;
  const RINGS = CFG.rings || [];

  const WORLD_LOOP = 5000;

  let targetZ = resolveInitialZ();
  let currentZ = targetZ;
  let velocityZ = 0;

  let targetTiltX = 0;
  let targetTiltY = 0;
  let currentTiltX = 0;
  let currentTiltY = 0;
  let pointerRatioX = 0.5;

  let isDragging = false;
  let dragLastY = 0;
  let sheetOpen = false;
  let cinemaOpen = false;
  let activeRingIdx = -1;

  const toastEl = document.getElementById("spatial-toast");
  const darkTunnelVeilEl = document.getElementById("dark-tunnel-veil");
  const floorTagEl = document.getElementById("hud-floor-tag");
  const elevReadoutEl = document.getElementById("elevation-readout");
  const railProgressEl = document.getElementById("rail-progress");
  const narrativeWrap = document.getElementById("hud-narrative");
  const narrativeTitle = document.getElementById("narrative-title");
  const narrativeLine = document.getElementById("narrative-line");
  const narrativeHint = document.getElementById("narrative-hint");
  const hoverWhisperEl = document.getElementById("spatial-hover-cue");
  const penthouseCanvasEl = document.getElementById("penthouse-gl-canvas");

  let toastTimer = null;
  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("is-visible"), 2200);
  }

  function escapeHtml(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function resolveInitialZ() {
    const h = (window.location.hash || "").replace("#", "");
    if (h) {
      const found = RINGS.find((r) => r.id === h);
      if (found) return found.zFocus;
    }
    return 1000; // u = 0.20 高层临窗黄金主舞台（左墙边扒墙窥视 + 右清透热闹韩国夜景落地窗）
  }

  function wrapZ(z) {
    return ((z % WORLD_LOOP) + WORLD_LOOP) % WORLD_LOOP;
  }

  function flyToRing(zGoal) {
    // 沿建筑自上而下或自下而上真实空间轨道平滑直飞，不逆穿 5000->0 暗巷地下回环缝
    const curWrapped = wrapZ(currentZ);
    targetZ = currentZ + (wrapZ(zGoal) - curWrapped);
  }

  function getRingIndexForZ(z) {
    for (let i = 0; i < RINGS.length; i++) {
      if (z >= RINGS[i].zStart && z < RINGS[i].zEnd) return i;
    }
    return 0;
  }

  function interpolateElevation(z) {
    if (z < 620) return 28.4 - (z / 620) * 0.4;
    if (z < 1800) return 28.0;
    if (z < 3200) {
      const t = (z - 1800) / (3200 - 1800);
      const s = t * t * (3 - 2 * t);
      return 28.0 - s * (28.0 - 1.0); // z=2500 中点精准对应 +14.5 m！
    }
    if (z < 3320) {
      const t = (z - 3200) / 120;
      return 1.0 + t * 0.2;
    }
    if (z < 4150) return 1.2;
    const t = (z - 4150) / (5000 - 4150);
    return 1.2 - t * 0.4;
  }

  // 1. 初始化三维世界与清透微雨层
  Spatial3DEngine.init("three-world-stage", {
    onReady() {
      const loaderEl = document.getElementById("world-boot-veil");
      if (loaderEl) loaderEl.classList.add("is-ready");
    },
    onCharacterClick(charKey) {
      openCharacterDossier(charKey);
    },
    onHoverChange(charKey) {
      if (!hoverWhisperEl) return;
      if (!charKey || !CFG.characters || !CFG.characters[charKey]) {
        hoverWhisperEl.classList.remove("is-shown");
        return;
      }
      const c = CFG.characters[charKey];
      hoverWhisperEl.textContent = `${c.name} · ${c.status}（点击查阅档案）`;
      hoverWhisperEl.classList.add("is-shown");
    },
    onDarkTunnelFade(darkWeight) {
      if (darkTunnelVeilEl) {
        darkTunnelVeilEl.style.opacity = darkWeight.toFixed(3);
      }
    }
  });

  if (window.PenthouseGlassGL) {
    window.PenthouseGlassGL.init("penthouse-gl-canvas", "assets/regen/seoul_lively_drizzle.jpg");
  }
  if (window.SpatialAtmosphereCanvas) {
    window.SpatialAtmosphereCanvas.init("atmosphere-canvas");
  }

  // 2. 丝滑滚轮、拖拽与海拔标尺导航
  window.addEventListener(
    "wheel",
    (e) => {
      if (sheetOpen || cinemaOpen) return;
      e.preventDefault();
      if (document.activeElement && document.activeElement.classList && document.activeElement.classList.contains("rail-node")) {
        document.activeElement.blur();
      }
      const step = Math.max(-160, Math.min(160, e.deltaY));
      targetZ += step * 0.95;
    },
    { passive: false }
  );

  const stageEl = document.getElementById("spatial-viewport");
  if (stageEl) {
    stageEl.addEventListener("pointerdown", (e) => {
      if (sheetOpen || cinemaOpen) return;
      isDragging = true;
      dragLastY = e.clientY;
    });
  }

  window.addEventListener(
    "pointermove",
    (e) => {
      const w = Math.max(1, window.innerWidth);
      const h = Math.max(1, window.innerHeight);
      pointerRatioX = e.clientX / w;
      targetTiltX = (pointerRatioX - 0.5) * 2;
      targetTiltY = -(e.clientY / h - 0.5) * 2;

      if (hoverWhisperEl) {
        hoverWhisperEl.style.transform = `translate3d(${Math.min(w - 280, e.clientX + 18)}px, ${Math.max(60, e.clientY - 14)}px, 0)`;
      }

      if (isDragging && !sheetOpen && !cinemaOpen) {
        const dy = dragLastY - e.clientY;
        dragLastY = e.clientY;
        targetZ += dy * 2.8;
      }
    },
    { passive: true }
  );

  window.addEventListener("pointerup", () => {
    isDragging = false;
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (cinemaOpen) closeCinema();
      else if (sheetOpen) closeSheets();
      return;
    }
    if (sheetOpen || cinemaOpen) return;
    if (e.key === "ArrowDown" || e.key === "PageDown") targetZ += 240;
    else if (e.key === "ArrowUp" || e.key === "PageUp") targetZ -= 240;
  });

  // 精准绑定右侧 5 个海拔刻度节点（不混入顶栏品牌链接，彻底修复高亮索引对齐！）
  const railNodes = Array.from(document.querySelectorAll(".rail-node[data-fly-z]"));
  document.querySelectorAll("[data-fly-z]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      closeSheets();
      flyToRing(Number(btn.dataset.flyZ || 1000));
    });
  });

  // 3. 顶栏空间声学与微雨开关
  const audioBtn = document.getElementById("btn-audio-toggle");
  const windowSeamBtn = document.getElementById("btn-window-seam");
  const rainToggleBtn = document.getElementById("btn-rain-toggle");

  if (audioBtn && window.SpatialAudio) {
    audioBtn.addEventListener("click", () => {
      const on = window.SpatialAudio.toggle();
      audioBtn.classList.toggle("is-active", on);
      audioBtn.textContent = on ? "听雨 · 开" : "听雨";
      showToast(on ? "已开启空间隔窗微雨声" : "已静音");
    });
  }

  if (windowSeamBtn && window.SpatialAudio) {
    windowSeamBtn.addEventListener("click", () => {
      const opened = window.SpatialAudio.toggleWindowSeam();
      windowSeamBtn.classList.toggle("is-active", opened);
      windowSeamBtn.textContent = opened ? "通风窗 · 已推开" : "推开窗缝";
      if (audioBtn && window.SpatialAudio.isPlaying()) {
        audioBtn.classList.add("is-active");
        audioBtn.textContent = "听雨 · 开";
      }
      showToast(opened ? "已推开窗缝：首尔街市微雨声传入室内" : "已闭合落地玻璃：恢复室内安静隔音态");
    });
  }

  if (rainToggleBtn && window.SpatialAtmosphereCanvas) {
    rainToggleBtn.addEventListener("click", () => {
      const on = window.SpatialAtmosphereCanvas.toggleRain();
      rainToggleBtn.classList.toggle("is-active", !on);
      if (penthouseCanvasEl) penthouseCanvasEl.style.display = on ? "" : "none";
      showToast(on ? "已开启窗外微雨与零星水珠" : "已暂停微雨");
    });
  }

  // 4. 暗熏调光玻璃档案层 / 壁纸海报 / 互动留言
  const sheetMasks = Array.from(document.querySelectorAll(".glass-sheet-mask"));
  let posterRenderedOnce = false;

  function openSheet(sheetId) {
    sheetMasks.forEach((m) => m.classList.toggle("is-open", m.id === sheetId));
    sheetOpen = true;
    if (sheetId === "sheet-media" && !posterRenderedOnce) {
      posterRenderedOnce = true;
      renderPosterNow();
    }
  }

  function closeSheets() {
    sheetMasks.forEach((m) => m.classList.remove("is-open"));
    sheetOpen = false;
  }

  document.addEventListener("click", (e) => {
    const openTrigger = e.target.closest("[data-open-sheet]");
    if (openTrigger) {
      e.preventDefault();
      openSheet(openTrigger.dataset.openSheet);
      return;
    }
    const charTrigger = e.target.closest("[data-open-char]");
    if (charTrigger) {
      e.preventDefault();
      openCharacterDossier(charTrigger.dataset.openChar);
      return;
    }
    if (e.target.closest("[data-close-sheet]") || e.target.classList.contains("glass-sheet-mask")) {
      closeSheets();
    }
  });

  document.querySelectorAll(".sheet-tabs").forEach((bar) => {
    bar.addEventListener("click", (e) => {
      const tab = e.target.closest(".sheet-tab");
      if (!tab) return;
      if (tab.dataset.charTab) {
        renderCharacterCard(tab.dataset.charTab);
        return;
      }
      const targetPanel = tab.dataset.panel;
      bar.querySelectorAll(".sheet-tab").forEach((t) => t.classList.toggle("is-active", t === tab));
      const body = bar.closest(".sheet-body");
      if (body && targetPanel) {
        body.querySelectorAll(".sheet-panel").forEach((p) => {
          p.hidden = p.id !== targetPanel;
        });
      }
      if (targetPanel === "panel-poster") renderPosterNow();
    });
  });

  const charContentEl = document.getElementById("char-dossier-content");
  function renderCharacterCard(charKey) {
    const chars = CFG.characters || {};
    const c = chars[charKey] || chars.entity;
    if (!c || !charContentEl) return;

    document.querySelectorAll("[data-char-tab]").forEach((t) => {
      t.classList.toggle("is-active", t.dataset.charTab === charKey);
    });

    charContentEl.innerHTML = `
      <div class="char-dossier-hero">
        <img src="${escapeHtml(c.portrait)}" alt="${escapeHtml(c.name)}" />
      </div>
      <div class="char-meta-bar">
        <span>${escapeHtml(c.code)}</span>
        <span>${escapeHtml(c.status)}</span>
      </div>
      <h4 class="char-dossier-name">${escapeHtml(c.name)}</h4>
      <p class="char-dossier-role">${escapeHtml(c.role)}</p>
      <p class="char-dossier-desc">${escapeHtml(c.summary)}</p>
      <div class="char-spec-list">
        <div class="char-spec-row">
          <span class="char-spec-k">异常特征</span>
          <span class="char-spec-v">${escapeHtml(c.ability)}</span>
        </div>
        <div class="char-spec-row">
          <span class="char-spec-k">现场观察</span>
          <span class="char-spec-v">${escapeHtml(c.trait)}</span>
        </div>
        <div class="char-spec-row">
          <span class="char-spec-k">时间节点</span>
          <span class="char-spec-v tabular">${escapeHtml(c.nodes)}</span>
        </div>
      </div>
      <div class="sheet-action-row">
        <button type="button" class="line-action is-primary" data-locate-z="${c.ringTarget}">定位三维空间机位</button>
        <button type="button" class="line-action" data-play-frame="${c.playIndex}">放映关联分镜</button>
        <a href="${escapeHtml(c.fullPage)}" class="line-action">独立全屏档案</a>
      </div>
    `;
  }

  function openCharacterDossier(charKey) {
    renderCharacterCard(charKey || "entity");
    openSheet("sheet-characters");
  }
  renderCharacterCard("entity");

  document.addEventListener("click", (e) => {
    const locBtn = e.target.closest("[data-locate-z]");
    if (locBtn) {
      closeSheets();
      flyToRing(Number(locBtn.dataset.locateZ || 1000));
    }
  });

  const wpDeskEl = document.getElementById("wp-grid-desktop");
  const wpMobEl = document.getElementById("wp-grid-mobile");
  if (wpDeskEl && CFG.wallpapers && CFG.wallpapers.desktop) {
    wpDeskEl.innerHTML = CFG.wallpapers.desktop
      .map(
        (w) => `
        <div class="wp-card">
          <img src="${escapeHtml(w.file)}" alt="${escapeHtml(w.title)}" loading="lazy" />
          <div class="wp-foot">
            <span>${escapeHtml(w.title)}</span>
            <a href="${escapeHtml(w.file)}" download="雨烬-${escapeHtml(w.title)}.jpg">保存原画</a>
          </div>
        </div>`
      )
      .join("");
  }
  if (wpMobEl && CFG.wallpapers && CFG.wallpapers.mobile) {
    wpMobEl.innerHTML = CFG.wallpapers.mobile
      .map(
        (w) => `
        <div class="wp-card is-portrait">
          <img src="${escapeHtml(w.file)}" alt="${escapeHtml(w.title)}" loading="lazy" />
          <div class="wp-foot">
            <span>${escapeHtml(w.title)}</span>
            <a href="${escapeHtml(w.file)}" download="雨烬-${escapeHtml(w.title)}.jpg">保存立绘</a>
          </div>
        </div>`
      )
      .join("");
  }

  const posterCanvas = document.getElementById("poster-canvas");
  const posterSelect = document.getElementById("poster-bg-select");
  const posterNick = document.getElementById("poster-nick-input");
  function renderPosterNow() {
    if (!POSTER || !posterCanvas) return;
    POSTER.render(posterCanvas, {
      bgSrc: posterSelect ? posterSelect.value : "assets/regen/seoul_lively_drizzle.jpg",
      label: "首尔微雨夜 · 隔窗窥伺",
      quote: "“窗外首尔的街市正热闹，没人抬头看这扇窗后的墙角。”",
      nickname: posterNick ? posterNick.value : ""
    });
  }
  if (posterSelect) posterSelect.addEventListener("change", renderPosterNow);
  if (posterNick) posterNick.addEventListener("input", renderPosterNow);
  const posterDlBtn = document.getElementById("btn-download-poster");
  if (posterDlBtn && posterCanvas) {
    posterDlBtn.addEventListener("click", () => {
      renderPosterNow();
      setTimeout(() => {
        const a = document.createElement("a");
        a.download = "雨烬-首尔微雨夜海报.png";
        a.href = posterCanvas.toDataURL("image/png");
        a.click();
        showToast("已导出高清分享海报");
      }, 80);
    });
  }

  const pollsContainer = document.getElementById("polls-container");
  if (pollsContainer && API && Array.isArray(DATA.polls)) {
    let voteState = {};
    const paintPolls = () => {
      pollsContainer.innerHTML = DATA.polls
        .map((poll) => {
          const rec = voteState[poll.id] || { counts: {}, myChoice: null };
          const total = poll.options.reduce((s, o) => s + (rec.counts[o.id] || 0), 0);
          return `
            <div class="poll-group" data-poll-id="${escapeHtml(poll.id)}">
              <p class="poll-q">${escapeHtml(poll.question)}</p>
              ${poll.options
                .map((o) => {
                  const c = rec.counts[o.id] || 0;
                  const pct = total > 0 ? Math.round((c / total) * 100) : 0;
                  return `
                    <button type="button" class="poll-btn${rec.myChoice === o.id ? " is-picked" : ""}" data-cast-poll="${escapeHtml(poll.id)}" data-cast-opt="${escapeHtml(o.id)}">
                      <span class="poll-fill" style="width:${pct}%"></span>
                      <span class="poll-row">
                        <span>${escapeHtml(o.text)}</span>
                        <span class="tabular" style="color:var(--ink-3);font-size:0.74rem;">${total > 0 ? `${pct}% · ${c}` : "选择"}</span>
                      </span>
                    </button>`;
                })
                .join("")}
            </div>`;
        })
        .join("");
    };
    pollsContainer.addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-cast-poll]");
      if (!btn) return;
      voteState = await API.castVote(btn.dataset.castPoll, btn.dataset.castOpt);
      paintPolls();
      showToast("已记录你的判断");
    });
    API.getVotes().then((res) => {
      voteState = res || {};
      paintPolls();
    });
  }

  const commentForm = document.getElementById("comment-form");
  const commentList = document.getElementById("comment-list");
  if (commentForm && commentList && API) {
    const paintComments = (arr) => {
      commentList.innerHTML = arr
        .map(
          (c) => `
          <li class="comment-card">
            <div class="comment-head">
              <span>${escapeHtml(c.nick)}</span>
              <span class="tabular">${escapeHtml(c.time)}</span>
            </div>
            <p class="comment-body">${escapeHtml(c.text)}</p>
          </li>`
        )
        .join("");
    };
    commentForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const nickEl = document.getElementById("comment-nick");
      const textEl = document.getElementById("comment-text");
      const text = textEl ? textEl.value.trim() : "";
      if (!text) return;
      const updated = await API.addComment({
        nick: nickEl ? nickEl.value : "",
        tag: "首尔观察员",
        text
      });
      if (textEl) textEl.value = "";
      paintComments(updated);
      showToast("留言已保存");
    });
    API.getComments().then(paintComments);
  }

  // 5. 六幕院线概念分镜放映室
  const cinemaModal = document.getElementById("cinema-modal");
  const cinemaStage = document.getElementById("cinema-stage");
  const timelineFill = document.getElementById("timeline-fill");
  const timelineRange = document.getElementById("timeline-range");
  const btnPlayToggle = document.getElementById("btn-cinema-play");
  const cinemaCounter = document.getElementById("cinema-counter");
  const frames = CFG.storyboardFrames || [];
  let sbIdx = 0;
  let sbTimer = null;
  let sbPlaying = false;

  function showSlide(idx) {
    if (!frames.length || !cinemaStage) return;
    sbIdx = (idx + frames.length) % frames.length;
    const f = frames[sbIdx];
    cinemaStage.querySelectorAll(".sb-slide").forEach((im, i) => im.classList.toggle("is-active", i === sbIdx));
    const tEl = cinemaStage.querySelector(".sb-caption-title");
    const sEl = cinemaStage.querySelector(".sb-caption-sub");
    if (tEl) tEl.textContent = f.title;
    if (sEl) sEl.textContent = f.sub;
    if (timelineFill) timelineFill.style.width = `${((sbIdx + 1) / frames.length) * 100}%`;
    if (timelineRange) {
      timelineRange.max = String(frames.length - 1);
      timelineRange.value = String(sbIdx);
    }
    if (cinemaCounter) cinemaCounter.textContent = `0${sbIdx + 1} / 0${frames.length}`;
  }

  function openCinema(startIdx = 0) {
    if (!cinemaModal || !cinemaStage) return;
    closeSheets();
    cinemaOpen = true;
    cinemaModal.classList.add("is-open");
    if (window.SpatialAudio) window.SpatialAudio.duckForVideo(true);

    cinemaStage.innerHTML =
      frames.map((f, i) => `<img class="sb-slide${i === 0 ? " is-active" : ""}" src="${escapeHtml(f.src)}" alt="${escapeHtml(f.title)}" />`).join("") +
      `<div class="sb-overlay"><div class="sb-caption-title"></div><div class="sb-caption-sub tabular"></div></div>`;

    sbPlaying = true;
    if (btnPlayToggle) btnPlayToggle.textContent = "暂停";
    showSlide(startIdx);
    clearInterval(sbTimer);
    sbTimer = setInterval(() => showSlide(sbIdx + 1), 4600);
  }

  function closeCinema() {
    if (!cinemaModal) return;
    clearInterval(sbTimer);
    sbPlaying = false;
    cinemaOpen = false;
    cinemaModal.classList.remove("is-open");
    if (cinemaStage) cinemaStage.innerHTML = "";
    if (window.SpatialAudio) window.SpatialAudio.duckForVideo(false);
  }

  document.addEventListener("click", (e) => {
    const playBtn = e.target.closest("[data-play-frame]");
    if (playBtn) {
      e.preventDefault();
      openCinema(Number(playBtn.dataset.playFrame || 0));
    }
  });
  const btnCloseCinema = document.getElementById("btn-cinema-close");
  if (btnCloseCinema) btnCloseCinema.addEventListener("click", closeCinema);
  if (cinemaModal) {
    cinemaModal.addEventListener("click", (e) => {
      if (e.target === cinemaModal) closeCinema();
    });
  }
  if (btnPlayToggle) {
    btnPlayToggle.addEventListener("click", () => {
      sbPlaying = !sbPlaying;
      btnPlayToggle.textContent = sbPlaying ? "暂停" : "播放";
      clearInterval(sbTimer);
      if (sbPlaying) sbTimer = setInterval(() => showSlide(sbIdx + 1), 4600);
    });
  }
  if (timelineRange) timelineRange.addEventListener("input", () => showSlide(Number(timelineRange.value)));
  const btnFs = document.getElementById("btn-cinema-fs");
  if (btnFs && cinemaStage) {
    btnFs.addEventListener("click", () => {
      if (!document.fullscreenElement) cinemaStage.requestFullscreen && cinemaStage.requestFullscreen();
      else document.exitFullscreen && document.exitFullscreen();
    });
  }

  // 6. 60fps 丝滑样条阻尼循环
  function updateHudAndAtmosphere(wrappedZ, ringIdx, vel) {
    const elev = interpolateElevation(wrappedZ);
    if (elevReadoutEl) {
      elevReadoutEl.textContent = `+${elev.toFixed(1)} m`;
    }
    if (railProgressEl) {
      railProgressEl.style.height = `${((wrappedZ / WORLD_LOOP) * 100).toFixed(1)}%`;
    }

    if (ringIdx !== activeRingIdx && RINGS[ringIdx]) {
      activeRingIdx = ringIdx;
      const r = RINGS[ringIdx];
      if (floorTagEl) floorTagEl.textContent = r.floor;
      railNodes.forEach((n, idx) => n.classList.toggle("is-current", idx === ringIdx));

      if (narrativeWrap) {
        narrativeWrap.classList.add("is-switching");
        setTimeout(() => {
          if (narrativeTitle) narrativeTitle.textContent = r.title;
          if (narrativeLine) narrativeLine.textContent = r.line;
          if (narrativeHint) narrativeHint.textContent = r.hint;
          narrativeWrap.classList.remove("is-switching");
        }, 120);
      }
    }

    // 零星晶莹小水珠仅在奢华高层落地窗前 (Z: 600..1460) 柔和显影，滑出窗外时自然平滑淡出！
    let glassWeight = 0;
    if (wrappedZ >= 600 && wrappedZ <= 1460) {
      const fi = Math.min(1, (wrappedZ - 600) / 220);
      const fo = Math.min(1, (1460 - wrappedZ) / 220);
      glassWeight = fi * fo * 0.85;
    }
    if (penthouseCanvasEl) penthouseCanvasEl.style.opacity = glassWeight.toFixed(3);
    if (window.PenthouseGlassGL) window.PenthouseGlassGL.setState({ weight: glassWeight });

    if (window.SpatialAtmosphereCanvas) {
      window.SpatialAtmosphereCanvas.updateState({
        indoorClip: wrappedZ < 1520 ? 1 : 0
      });
    }

    if (window.SpatialAudio) {
      window.SpatialAudio.setSpatialContext({
        ringIndex: ringIdx,
        pointerXRatio: pointerRatioX,
        velocity: vel
      });
    }
  }

  function tick(nowMs) {
    const nowSec = nowMs * 0.001;

    // 零超调临界过阻尼电影电子摇臂推进（即便跨五环直飞也平顺掠过每层空间，绝无弹跳或瞬移）
    const diffZ = targetZ - currentZ;
    velocityZ = velocityZ * 0.78 + diffZ * 0.015;
    if (velocityZ > 110) velocityZ = 110;
    if (velocityZ < -110) velocityZ = -110;
    if (Math.abs(diffZ) < 0.35 && Math.abs(velocityZ) < 0.15) {
      currentZ = targetZ;
      velocityZ = 0;
    } else {
      currentZ += velocityZ;
    }

    currentTiltX += (targetTiltX - currentTiltX) * 0.065;
    currentTiltY += (targetTiltY - currentTiltY) * 0.065;

    const wrappedZ = wrapZ(currentZ);
    const ringIdx = getRingIndexForZ(wrappedZ);

    Spatial3DEngine.render(nowSec, {
      z: wrappedZ,
      tiltX: currentTiltX,
      tiltY: currentTiltY
    });

    if (window.PenthouseGlassGL) window.PenthouseGlassGL.render();
    if (window.SpatialAtmosphereCanvas) window.SpatialAtmosphereCanvas.render();

    updateHudAndAtmosphere(wrappedZ, ringIdx, velocityZ);
    requestAnimationFrame(tick);
  }

  requestAnimationFrame(tick);
})();
