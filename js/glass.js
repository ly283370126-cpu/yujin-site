/* 《雨烬》双开玻璃门推门引擎 + 深景视差 + 纯重绘分镜/壁纸/互动 */

(function () {
  const CFG = window.YUJIN_CONFIG || {};
  const DATA = window.YUJIN_DATA || {};
  const API = window.YUJIN_API;
  const POSTER = window.YUJIN_POSTER;

  function escapeHtml(s) {
    return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  const toastEl = document.getElementById("toast");
  let toastTimer = null;
  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add("is-show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("is-show"), 2200);
  }

  /* ------------------------------------------------------------------------
   * 1. 双开玻璃门推门引擎（点击推开 / 拖拽手推 / 滚轮直接推开！）
   * ------------------------------------------------------------------------ */
  const doorStage = document.getElementById("door-stage");
  const pushBtn = document.getElementById("push-btn");
  const closeDoorsBtn = document.getElementById("close-doors-btn");

  let openVal = 0;       // 实际渲染值 0..1
  let openTarget = 0;    // 目标值 0..1
  let entered = false;
  let dragging = false;
  let dragStartX = 0;
  let dragStartOpen = 0;
  let doorRaf = null;

  function applyDoor() {
    if (!doorStage) return;
    openVal += (openTarget - openVal) * 0.14;
    if (Math.abs(openTarget - openVal) < 0.002) openVal = openTarget;
    doorStage.style.setProperty("--open", openVal.toFixed(4));

    if (openVal >= 0.96 && !entered) {
      entered = true;
      doorStage.classList.add("is-entered");
      document.body.classList.remove("doors-locked");
      window.scrollTo({ top: 0, behavior: "instant" });
      updateScroll();
    }

    if (Math.abs(openTarget - openVal) > 0.002) {
      doorRaf = requestAnimationFrame(applyDoor);
    } else {
      doorRaf = null;
    }
  }

  function kickDoor() {
    if (!doorRaf) doorRaf = requestAnimationFrame(applyDoor);
  }

  function openDoorsFull() {
    openTarget = 1;
    kickDoor();
  }

  function closeDoorsFull() {
    entered = false;
    window.scrollTo({ top: 0, behavior: "instant" });
    document.body.classList.add("doors-locked");
    doorStage.classList.remove("is-entered");
    openTarget = 0;
    openVal = Math.max(0.85, openVal);
    kickDoor();
  }

  if (doorStage) {
    document.body.classList.add("doors-locked");
    doorStage.style.setProperty("--open", "0");

    // 滚轮向下推开门
    window.addEventListener("wheel", (e) => {
      if (entered) {
        // 已进门且位于最顶继续向上滚 -> 重新轻轻合拢玻璃门
        if (window.scrollY <= 0 && e.deltaY < -35) {
          closeDoorsFull();
        }
        return;
      }
      e.preventDefault();
      openTarget = Math.max(0, Math.min(1, openTarget + e.deltaY * 0.0018));
      if (openTarget > 0.56) openTarget = 1;
      kickDoor();
    }, { passive: false });

    // 按住鼠标向两侧推拉玻璃门
    doorStage.addEventListener("pointerdown", (e) => {
      if (e.target.closest("#push-btn") || e.target.closest(".corner-icons")) return;
      dragging = true;
      dragStartX = e.clientX;
      dragStartOpen = openTarget;
    });
    window.addEventListener("pointermove", (e) => {
      if (!dragging || entered) return;
      const dist = Math.abs(e.clientX - dragStartX);
      openTarget = Math.max(0, Math.min(1, dragStartOpen + dist / (window.innerWidth * 0.34)));
      kickDoor();
    });
    window.addEventListener("pointerup", () => {
      if (!dragging) return;
      dragging = false;
      if (openTarget > 0.28) openDoorsFull();
      else { openTarget = 0; kickDoor(); }
    });

    if (pushBtn) {
      pushBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        openDoorsFull();
      });
    }

    // 轻点玻璃门也直接推开
    doorStage.addEventListener("click", (e) => {
      if (Math.abs(e.clientX - dragStartX) < 8 && !entered) {
        openDoorsFull();
      }
    });
  }

  if (closeDoorsBtn) {
    closeDoorsBtn.addEventListener("click", closeDoorsFull);
  }

  /* ------------------------------------------------------------------------
   * 2. 角落纯图标雨声 / 雨势开关
   * ------------------------------------------------------------------------ */
  const rainBtn = document.getElementById("rain-toggle");
  if (rainBtn && window.SiteRain) {
    const sync = (m) => {
      const on = m !== "off";
      rainBtn.classList.toggle("is-active", on);
      rainBtn.setAttribute("aria-pressed", String(on));
      if (window.RainAmbience && window.RainAmbience.setIntensity) window.RainAmbience.setIntensity(m);
    };
    sync(window.SiteRain.getMode());
    rainBtn.addEventListener("click", () => {
      const next = window.SiteRain.cycle();
      sync(next);
      showToast(next === "off" ? "已停雨" : window.SiteRain.getLabel(next));
    });
  }

  const audioBtn = document.getElementById("audio-toggle");
  if (audioBtn && window.RainAmbience) {
    audioBtn.addEventListener("click", () => {
      const playing = window.RainAmbience.toggle();
      audioBtn.classList.toggle("is-blue", playing);
      audioBtn.setAttribute("aria-pressed", String(playing));
    });
  }

  /* ------------------------------------------------------------------------
   * 3. 门后世界滚动视差与撕裂展开
   * ------------------------------------------------------------------------ */
  const parallaxEls = Array.from(document.querySelectorAll("[data-parallax]"));
  const wipeEls = Array.from(document.querySelectorAll("[data-wipe-expand]"));
  let ticking = false;

  function updateScroll() {
    ticking = false;
    const vh = window.innerHeight;
    for (let i = 0; i < parallaxEls.length; i++) {
      const el = parallaxEls[i];
      const r = el.getBoundingClientRect();
      if (r.bottom < -120 || r.top > vh + 120) continue;
      const p = (r.top + r.height * 0.5 - vh * 0.5) / vh;
      el.style.setProperty("--py", `${(p * -48).toFixed(1)}px`);
      el.style.setProperty("--ps", (1.04 + Math.max(0, 0.04 - Math.abs(p) * 0.03)).toFixed(3));
    }
    for (let i = 0; i < wipeEls.length; i++) {
      const el = wipeEls[i];
      const r = el.getBoundingClientRect();
      const t = Math.max(0, Math.min(1, (vh - r.top) / (vh * 0.9)));
      const eased = 1 - Math.pow(1 - t, 3);
      el.style.setProperty("--wx", `${((1 - eased) * 18).toFixed(2)}%`);
    }
  }
  window.addEventListener("scroll", () => {
    if (!ticking) { ticking = true; requestAnimationFrame(updateScroll); }
  }, { passive: true });
  updateScroll();

  if ("IntersectionObserver" in window) {
    const obs = new IntersectionObserver((entries, o) => {
      entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); o.unobserve(e.target); } });
    }, { threshold: 0.14 });
    document.querySelectorAll(".rise").forEach((el) => obs.observe(el));
  } else {
    document.querySelectorAll(".rise").forEach((el) => el.classList.add("in"));
  }

  /* ------------------------------------------------------------------------
   * 4. 抽屉：壁纸 / 海报生成 / 投票 / 留言
   * ------------------------------------------------------------------------ */
  const drawerMasks = Array.from(document.querySelectorAll(".drawer-mask"));
  let posterInit = false;
  function openDrawer(id) {
    drawerMasks.forEach((m) => m.classList.toggle("is-open", m.id === id));
    document.body.style.overflow = "hidden";
    if (id === "drawer-media" && !posterInit) { posterInit = true; refreshPoster(); }
  }
  function closeDrawers() {
    drawerMasks.forEach((m) => m.classList.remove("is-open"));
    if (entered && (!playerModal || !playerModal.classList.contains("is-open"))) document.body.style.overflow = "";
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-open-drawer]");
    if (b) { e.preventDefault(); openDrawer(b.dataset.openDrawer); return; }
    if (e.target.closest("[data-close-drawer]") || e.target.classList.contains("drawer-mask")) closeDrawers();
  });
  document.querySelectorAll(".d-tabs").forEach((g) => {
    g.addEventListener("click", (e) => {
      const b = e.target.closest(".d-tab");
      if (!b) return;
      g.querySelectorAll(".d-tab").forEach((t) => t.classList.toggle("is-active", t === b));
      g.closest(".drawer-body").querySelectorAll(".d-panel").forEach((p) => { p.hidden = p.id !== b.dataset.dTab; });
      if (b.dataset.dTab === "panel-poster") refreshPoster();
    });
  });

  const wpDesk = [
    { file: "assets/regen/corridor_window.jpg", title: "窗后走廊" },
    { file: "assets/regen/corridor_alt.jpg", title: "暗角窥视" },
    { file: "assets/regen/hero_street.jpg", title: "暴雨长街" },
    { file: "assets/regen/scene_heroine.jpg", title: "操控金属" },
    { file: "assets/regen/scene_mutant.jpg", title: "破门失控" },
    { file: "assets/regen/scene_shutter.jpg", title: "铁皮裂隙" }
  ];
  const wpMob = [
    { file: "assets/regen/portrait_heroine.jpg", title: "姜彩杉" },
    { file: "assets/regen/portrait_hero.jpg", title: "白宥默" },
    { file: "assets/regen/portrait_mutant.jpg", title: "异变体" }
  ];
  const deskEl = document.getElementById("d-wp-desktop");
  if (deskEl) deskEl.innerHTML = wpDesk.map((w) => `<div class="d-wp-card"><img src="${w.file}" alt="${w.title}" loading="lazy" /><div class="d-wp-foot"><span>${w.title}</span><a href="${w.file}" download="雨烬-${w.title}.jpg">下载</a></div></div>`).join("");
  const mobEl = document.getElementById("d-wp-mobile");
  if (mobEl) mobEl.innerHTML = wpMob.map((w) => `<div class="d-wp-card is-mobile"><img src="${w.file}" alt="${w.title}" loading="lazy" /><div class="d-wp-foot"><span>${w.title}</span><a href="${w.file}" download="雨烬-${w.title}.jpg">下载</a></div></div>`).join("");

  const pCanvas = document.getElementById("poster-canvas");
  const pSel = document.getElementById("poster-bg-sel");
  const pNick = document.getElementById("poster-nick");
  function refreshPoster() {
    if (!POSTER || !pCanvas) return;
    POSTER.render(pCanvas, { bgSrc: pSel ? pSel.value : "assets/regen/corridor_window.jpg", label: "档案 01", quote: "“这雨连下好几天了。”", nickname: pNick ? pNick.value : "" });
  }
  if (pSel) pSel.addEventListener("change", refreshPoster);
  if (pNick) pNick.addEventListener("input", refreshPoster);
  if (document.getElementById("poster-dl")) document.getElementById("poster-dl").addEventListener("click", () => {
    refreshPoster();
    setTimeout(() => { const a = document.createElement("a"); a.download = "雨烬-海报.png"; a.href = pCanvas.toDataURL("image/png"); a.click(); showToast("已下载海报"); }, 80);
  });

  const pollBox = document.getElementById("d-poll-box");
  if (pollBox && API && DATA.polls && DATA.polls[0]) {
    const poll = DATA.polls[0]; let vs = {};
    const paint = () => {
      const rec = vs[poll.id] || { counts: {}, myChoice: null };
      const tot = poll.options.reduce((s, o) => s + (rec.counts[o.id] || 0), 0);
      pollBox.innerHTML = `<p style="margin:0 0 12px;font-size:0.92rem;">${escapeHtml(poll.question)}</p>` +
        poll.options.map((o) => {
          const c = rec.counts[o.id] || 0; const pct = tot > 0 ? Math.round((c / tot) * 100) : 0;
          return `<button type="button" class="poll-opt${rec.myChoice === o.id ? " is-picked" : ""}" data-opt="${o.id}"><span class="poll-bar" style="width:${pct}%"></span><span class="poll-opt-inner"><span>${escapeHtml(o.text)}</span><span class="mono" style="font-size:0.72rem;color:var(--text-3);">${tot > 0 ? `${pct}% · ${c}` : "投票"}</span></span></button>`;
        }).join("");
    };
    pollBox.addEventListener("click", async (e) => { const b = e.target.closest("[data-opt]"); if (!b) return; vs = await API.castVote(poll.id, b.dataset.opt); paint(); showToast("已记录投票"); });
    API.getVotes().then((r) => { vs = r || {}; paint(); });
  }

  const cForm = document.getElementById("d-comment-form");
  const cList = document.getElementById("d-comment-list");
  if (cForm && cList && API) {
    const paint = (arr) => { cList.innerHTML = arr.map((c) => `<li class="c-item"><div class="c-meta"><span>${escapeHtml(c.nick)}</span><span class="mono">${escapeHtml(c.time)}</span></div><p class="c-text">${escapeHtml(c.text)}</p></li>`).join(""); };
    cForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = document.getElementById("d-text").value.trim(); if (!text) return;
      const list = await API.addComment({ nick: document.getElementById("d-nick").value, tag: "雨烬", text });
      document.getElementById("d-text").value = ""; paint(list); showToast("已发布（本地演示）");
    });
    API.getComments().then(paint);
  }

  /* ------------------------------------------------------------------------
   * 5. 纯重绘概念分镜放映室
   * ------------------------------------------------------------------------ */
  const playerModal = document.getElementById("player-modal");
  const videoStage = document.getElementById("video-stage");
  const seekInput = document.getElementById("seek-input");
  const seekFill = document.getElementById("seek-fill");
  const ctrlTime = document.getElementById("ctrl-time");
  const ctrlPlay = document.getElementById("ctrl-play");
  const frames = [
    { src: "assets/regen/corridor_window.jpg", title: "窗后走廊", sub: "01 / 06" },
    { src: "assets/regen/scene_micro.jpg", title: "黑雨蚀变", sub: "02 / 06" },
    { src: "assets/regen/portrait_hero.jpg", title: "白宥默", sub: "03 / 06" },
    { src: "assets/regen/scene_heroine.jpg", title: "姜彩杉", sub: "04 / 06" },
    { src: "assets/regen/scene_mutant.jpg", title: "门外失控", sub: "05 / 06" },
    { src: "assets/regen/scene_shutter.jpg", title: "铁皮裂隙", sub: "06 / 06" }
  ];
  let sbTimer = null, sbIdx = 0, sbPlaying = false;
  function showSb(i) {
    sbIdx = (i + frames.length) % frames.length;
    videoStage.querySelectorAll(".sb-img").forEach((im, idx) => im.classList.toggle("is-show", idx === sbIdx));
    const t = videoStage.querySelector(".sb-title"); const s = videoStage.querySelector(".sb-sub");
    if (t) t.textContent = frames[sbIdx].title; if (s) s.textContent = frames[sbIdx].sub;
    if (seekFill) seekFill.style.width = `${((sbIdx + 1) / frames.length) * 100}%`;
    if (seekInput) seekInput.value = String(sbIdx);
    if (ctrlTime) ctrlTime.textContent = `0${sbIdx + 1} / 0${frames.length}`;
  }
  function openPlayer(i = 0) {
    closeDrawers();
    playerModal.classList.add("is-open");
    document.body.style.overflow = "hidden";
    videoStage.innerHTML = `<div class="sb-stage">${frames.map((f, idx) => `<img class="sb-img${idx === 0 ? " is-show" : ""}" src="${f.src}" alt="${f.title}" />`).join("")}<div class="sb-caption"><div class="sb-title"></div><div class="sb-sub"></div></div></div>`;
    sbPlaying = true; if (ctrlPlay) ctrlPlay.textContent = "暂停";
    showSb(i);
    clearInterval(sbTimer); sbTimer = setInterval(() => showSb(sbIdx + 1), 4600);
  }
  function closePlayer() {
    clearInterval(sbTimer); sbPlaying = false; videoStage.innerHTML = "";
    playerModal.classList.remove("is-open");
    if (entered) document.body.style.overflow = "";
  }
  document.addEventListener("click", (e) => { const p = e.target.closest("[data-play]"); if (p) { e.preventDefault(); openPlayer(Number(p.dataset.play || 0)); } });
  if (document.getElementById("player-close")) document.getElementById("player-close").addEventListener("click", closePlayer);
  if (playerModal) playerModal.addEventListener("click", (e) => { if (e.target === playerModal) closePlayer(); });
  if (ctrlPlay) ctrlPlay.addEventListener("click", () => {
    sbPlaying = !sbPlaying; ctrlPlay.textContent = sbPlaying ? "暂停" : "播放";
    clearInterval(sbTimer); if (sbPlaying) sbTimer = setInterval(() => showSb(sbIdx + 1), 4600);
  });
  if (seekInput) seekInput.addEventListener("input", () => showSb(Number(seekInput.value)));
  if (document.getElementById("ctrl-fs")) document.getElementById("ctrl-fs").addEventListener("click", () => {
    if (!document.fullscreenElement) videoStage.requestFullscreen && videoStage.requestFullscreen();
    else document.exitFullscreen && document.exitFullscreen();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { if (playerModal.classList.contains("is-open")) closePlayer(); else closeDrawers(); } });
})();
