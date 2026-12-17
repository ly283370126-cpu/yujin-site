/* ============================================================================
 * 《雨烬 RAIN EMBER》双擎融合主控调度 (js/ember-app.js)
 * - 默认启用「电影光追」引擎 (CinemaStage: Blender 5.2 Cycles OptiX 多机位大片)
 * - 顶栏一键无缝切换「自由 3D」实时探索模式 (按需延迟唤醒 Ember3DEngine，省显存不卡顿)
 * - 集成 IMAX 暗房影院预告片弹窗 + 好坏双阵营对立殿堂 + 真 3D 雕刻高模 360° 检视台
 * ============================================================================ */

import CinemaStage from "./cinema-stage.mjs";
import Ember3DEngine from "./ember-3d-engine.mjs";
import CharacterStage3D from "./character-stage.mjs";

(function () {
  const CFG = window.YUJIN_WORLD_CONFIG;
  if (!CFG) return;

  const bootVeil       = document.getElementById("boot-veil");
  const beaconLayer    = document.getElementById("beacon-layer");
  const zonePillText   = document.getElementById("zone-pill-text");
  const narrTitle      = document.getElementById("narr-title");
  const narrDesc       = document.getElementById("narr-desc");
  const narrHint       = document.getElementById("narr-hint");
  const richWinBtn     = document.getElementById("btn-rich-window");
  const audioBtn       = document.getElementById("btn-toggle-audio");
  const toastEl        = document.getElementById("ember-toast");
  const threeHost      = document.getElementById("three-ember-stage");

  const factionOverlay = document.getElementById("faction-overlay");
  const galleryOverlay = document.getElementById("gallery-overlay");
  const trailerOverlay = document.getElementById("trailer-overlay");
  const trailerVideo   = document.getElementById("trailer-video");
  const glbAngleBtn    = document.getElementById("btn-angle-glb");
  const stageDragTip   = document.getElementById("stage-drag-tip");

  let renderMode = "cinema"; // "cinema" | "webgl"
  let webglInited = false;
  let activeZone = "overview";

  let activeCharId = CFG.characters[0].id;
  let activeOutfitIdx = 0;
  let activeAngle = "front";
  let activeOverlay = null;
  let toastTimer = null;

  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add("is-show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("is-show"), 2400);
  }

  function flyToZone(targetZone) {
    activeZone = targetZone;
    applyZoneUI(targetZone);
    if (renderMode === "cinema") {
      CinemaStage.flyToZone(targetZone);
    } else if (webglInited) {
      Ember3DEngine.flyToZone(targetZone);
    }
  }

  function switchEngineMode(nextMode) {
    if (nextMode === renderMode) return;
    renderMode = nextMode;
    document.querySelectorAll(".eng-btn[data-engine]").forEach((b) => {
      b.classList.toggle("is-active", b.dataset.engine === nextMode);
    });

    if (nextMode === "cinema") {
      if (threeHost) threeHost.style.display = "none";
      CinemaStage.setVisible(true);
      CinemaStage.flyToZone(activeZone);
      showToast("已切换至「电影光追」模式（Cycles OptiX 百万面实景大片）");
    } else {
      CinemaStage.setVisible(false);
      if (threeHost) threeHost.style.display = "block";
      if (!webglInited) {
        webglInited = true;
        Ember3DEngine.init("three-ember-stage", {
          onReady() {
            Ember3DEngine.flyToZone(activeZone);
          },
          onZoneChange(z) {
            activeZone = z;
            applyZoneUI(z);
          },
          onMonsterTear() {
            if (window.EmberAudio) window.EmberAudio.triggerTearImpact();
          },
          onHoverTarget(hitZone) {
            if (hitZone === "slum") showToast("点击即可 3D 穿梭进入「贫民区 · 断桥雨巷」");
            else if (hitZone === "rich") showToast("点击即可 3D 穿梭进入「富人区 · 载歌载舞黑金庄园」");
          },
          onFrame(zoneId, projectFn) {
            if (renderMode === "webgl") syncBeacons(zoneId, projectFn, false);
          }
        });
      } else {
        Ember3DEngine.flyToZone(activeZone);
      }
      showToast("已切换至「自由 3D」实时探索模式（可拖动环视全景）");
    }
  }

  // ==========================================================================
  // 1. 空间交互热点（同时适配电影光追精准百分比锚点 & 自由 3D 实时投影 + AABB 避让）
  // ==========================================================================
  const beaconPool = new Map();

  function getZoneBeacons(zoneId) {
    if (zoneId === "overview") {
      return [
        {
          key: "goto_slum",
          worldPos: [12.4, 5.4, 6.0],
          cls: "beacon-slum",
          main: "穿梭 · 贫民区",
          sub: "断桥废墟 / S2A 便利店 / 游荡尸",
          onClick: () => flyToZone("slum")
        },
        {
          key: "goto_rich",
          worldPos: [18.5, 20.8, -34.0],
          cls: "beacon-rich",
          main: "穿梭 · 富人区",
          sub: "门生黑金庄园 / 水晶吊灯华尔兹",
          onClick: () => flyToZone("rich")
        },
        {
          key: "goto_monster",
          worldPos: [-4.2, 15.8, 1.8],
          cls: "beacon-monster",
          main: "猩红母体 · 细胞溯源",
          sub: "23.9万面雕刻巨兽 · 点击近观",
          onClick: () => flyToZone("monster")
        }
      ];
    }

    if (zoneId === "slum") {
      return CFG.characters.filter((c) => c.zone === "slum").map((c) => ({
        key: "char_" + c.id,
        worldPos: c.worldAnchor,
        cls: c.faction === "monster" ? "beacon-monster" : (c.faction === "evil" ? "beacon-evil" : "beacon-good"),
        main: c.name,
        sub: `${CFG.factions[c.faction].name} · 点击 3D 检视`,
        onClick: () => openCharacterStage(c.id)
      }));
    }

    if (zoneId === "rich") {
      return CFG.characters.filter((c) => c.zone === "rich").map((c) => ({
        key: "char_" + c.id,
        worldPos: c.worldAnchor,
        cls: "beacon-evil",
        main: c.name,
        sub: `${c.status} · 点击检视`,
        onClick: () => openCharacterStage(c.id)
      }));
    }

    if (zoneId === "monster") {
      return [
        {
          key: "inspect_titan",
          worldPos: [-2.6, 13.8, 1.6],
          cls: "beacon-monster",
          main: "360° 检视 · 雨烬母体真 3D 模型",
          sub: "进入深渊怪物强力渲染台",
          onClick: () => openCharacterStage("rain_ember_titan")
        },
        {
          key: "dive_slum_from_monster",
          worldPos: [6.4, 3.8, 6.2],
          cls: "beacon-slum",
          main: "顺爪痕穿梭进贫民区",
          sub: "直入断桥废墟街巷",
          onClick: () => flyToZone("slum")
        }
      ];
    }

    if (zoneId === "rich_window") {
      return [
        {
          key: "win_to_slum",
          worldPos: [9.5, 4.8, 4.8],
          cls: "beacon-slum",
          main: "隔江俯冲 · 穿梭贫民区",
          sub: "对岸正被母体撕裂",
          onClick: () => flyToZone("slum")
        },
        {
          key: "win_to_ballroom",
          worldPos: [14.2, 17.0, -18.5],
          cls: "beacon-rich",
          main: "返回舞池大厅",
          sub: "继续观赏黑金水晶晚宴",
          onClick: () => flyToZone("rich")
        }
      ];
    }
    return [];
  }

  function syncBeacons(zoneId, projectFn, useKeyAnchor = true) {
    if (!beaconLayer) return;
    if (activeOverlay) {
      beaconLayer.style.opacity = "0";
      beaconLayer.style.pointerEvents = "none";
      return;
    }
    beaconLayer.style.opacity = "1";

    const specs = getZoneBeacons(zoneId);
    const wantedKeys = new Set(specs.map((s) => s.key));

    for (const [k, el] of beaconPool.entries()) {
      if (!wantedKeys.has(k)) {
        el.remove();
        beaconPool.delete(k);
      }
    }

    const w = window.innerWidth;
    const h = window.innerHeight;
    const visibleItems = [];

    for (const spec of specs) {
      let el = beaconPool.get(spec.key);
      if (!el) {
        el = document.createElement("button");
        el.type = "button";
        el.className = `spatial-beacon ${spec.cls}`;
        el.innerHTML = `
          <span class="beacon-pulse"></span>
          <span class="beacon-text">
            <span class="beacon-main">${spec.main}</span>
            <span class="beacon-sub">${spec.sub}</span>
          </span>
        `;
        el.addEventListener("click", (e) => {
          e.stopPropagation();
          spec.onClick();
        });
        beaconLayer.appendChild(el);
        beaconPool.set(spec.key, el);
      }

      const pt = projectFn(useKeyAnchor ? spec.key : spec.worldPos);
      if (!pt || !pt.visible || pt.x < -40 || pt.x > w + 40 || pt.y < 60 || pt.y > h - 60) {
        el.style.opacity = "0";
        el.style.pointerEvents = "none";
      } else {
        const bw = Math.max(150, el.offsetWidth || 180);
        const bh = Math.max(44, el.offsetHeight || 48);
        let px = Math.min(w - bw * 0.5 - 16, Math.max(bw * 0.5 + 16, pt.x));
        let py = Math.min(h - 110, Math.max(88, pt.y));

        const narrSafeRight = w > 720 ? 356 : 0;
        const narrSafeTop = h - 224;
        if (narrSafeRight > 0 && px - bw * 0.5 < narrSafeRight && py + bh * 0.5 > narrSafeTop) {
          py = narrSafeTop - bh * 0.5 - 12;
        }
        visibleItems.push({ el, x: px, y: py, hw: bw * 0.5 + 8, hh: bh * 0.5 + 7 });
      }
    }

    // 6 轮 2D AABB 软排斥碰撞避让（彻底消除任何胶囊重叠！）
    for (let iter = 0; iter < 6; iter++) {
      for (let i = 0; i < visibleItems.length; i++) {
        for (let j = i + 1; j < visibleItems.length; j++) {
          const a = visibleItems[i];
          const b = visibleItems[j];
          const dx = b.x - a.x;
          const dy = b.y - a.y;
          const ox = (a.hw + b.hw) - Math.abs(dx);
          const oy = (a.hh + b.hh) - Math.abs(dy);
          if (ox > 0 && oy > 0) {
            if (oy <= ox * 0.85) {
              const sgn = dy >= 0 ? 1 : -1;
              const shift = oy * 0.54;
              a.y -= sgn * shift;
              b.y += sgn * shift;
            } else {
              const sgn = dx >= 0 ? 1 : -1;
              const shift = ox * 0.52;
              a.x -= sgn * shift;
              b.x += sgn * shift;
            }
          }
        }
      }
      const narrSafeRight = w > 720 ? 356 : 0;
      const narrSafeTop = h - 224;
      for (const it of visibleItems) {
        it.x = Math.min(w - it.hw - 8, Math.max(it.hw + 8, it.x));
        it.y = Math.min(h - 104, Math.max(88, it.y));
        if (narrSafeRight > 0 && it.x - it.hw < narrSafeRight && it.y + it.hh > narrSafeTop) {
          it.y = Math.min(it.y, narrSafeTop - it.hh - 6);
        }
      }
    }

    for (const it of visibleItems) {
      it.el.style.opacity = "1";
      it.el.style.pointerEvents = "auto";
      it.el.style.left = it.x.toFixed(1) + "px";
      it.el.style.top = it.y.toFixed(1) + "px";
    }
  }

  // ==========================================================================
  // 2. 空间切换 UI 状态联动
  // ==========================================================================
  function applyZoneUI(zoneId) {
    document.body.dataset.zone = zoneId;
    const z = CFG.zones[zoneId] || CFG.zones.overview;
    if (zonePillText) zonePillText.textContent = z.tag;
    if (narrTitle) narrTitle.textContent = z.name;
    if (narrDesc) narrDesc.textContent = z.subtitle;
    if (narrHint) {
      narrHint.textContent = renderMode === "cinema"
        ? "点击画面热点或底部控制台电影级推镜穿梭 · 顶部可观影院预告片或切自由 3D"
        : z.hint;
    }

    if (richWinBtn) {
      richWinBtn.hidden = !(zoneId === "rich" || zoneId === "rich_window");
    }

    document.querySelectorAll(".dock-btn[data-fly]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.fly === zoneId);
    });

    if (window.EmberAudio) {
      window.EmberAudio.setZone(zoneId);
    }
  }

  // ==========================================================================
  // 3. 好坏阵营对立殿堂 + 真 3D 雕刻高模强力渲染检视台
  // ==========================================================================
  function buildCharacterCardHTML(c) {
    const cover = c.outfits[0].front;
    const multiBadge = c.outfits.length > 1
      ? `<span class="char-badge-multi">${c.outfits.length} 套造型 / 阶段</span>`
      : (c.id === "rain_ember_titan" ? `<span class="char-badge-multi">含真 3D 高精雕刻</span>` : "");
    const extraDesc = c.faction === "monster"
      ? `<p class="char-role" style="opacity:0.85;margin-top:6px;">${c.summary}</p>`
      : "";
    return `
      <button type="button" class="char-card f-${c.faction}" data-open-char="${c.id}">
        <div class="char-card-media">
          ${multiBadge}
          <img src="${cover}" alt="${c.name}" />
        </div>
        <div class="char-card-body">
          <div class="char-name-row">
            <span class="char-name">${c.name}</span>
            <span class="char-threat">战力 ${c.threat}</span>
          </div>
          <div class="char-role">${c.role}</div>
          ${extraDesc}
          <div class="char-cta">点击进入 3D 强力渲染台 →</div>
        </div>
      </button>
    `;
  }

  function renderFactionGrids() {
    const goodEl = document.getElementById("grid-good");
    const evilEl = document.getElementById("grid-evil");
    const monEl  = document.getElementById("grid-monster");

    if (goodEl) goodEl.innerHTML = CFG.characters.filter((c) => c.faction === "good").map(buildCharacterCardHTML).join("");
    if (evilEl) evilEl.innerHTML = CFG.characters.filter((c) => c.faction === "evil").map(buildCharacterCardHTML).join("");
    if (monEl)  monEl.innerHTML  = CFG.characters.filter((c) => c.faction === "monster").map(buildCharacterCardHTML).join("");

    document.querySelectorAll("[data-open-char]").forEach((btn) => {
      btn.addEventListener("click", () => openCharacterStage(btn.dataset.openChar));
    });

    const strip = document.getElementById("stage-roster-strip");
    if (strip) {
      strip.innerHTML = CFG.characters.map((c) => `
        <button type="button" class="roster-chip" data-roster-id="${c.id}">
          <img src="${c.outfits[0].face}" alt="${c.name}" />
          <span>${c.name}</span>
        </button>
      `).join("");
      strip.querySelectorAll("[data-roster-id]").forEach((btn) => {
        btn.addEventListener("click", () => selectCharacterInStage(btn.dataset.rosterId));
      });
    }
  }

  function switchFactionView(viewName) {
    document.querySelectorAll(".mode-tab").forEach((t) => {
      t.classList.toggle("is-active", t.dataset.factionView === viewName);
    });
    document.getElementById("view-clash").hidden    = viewName !== "clash";
    document.getElementById("view-monsters").hidden = viewName !== "monsters";
    document.getElementById("view-stage").hidden    = viewName !== "stage";

    if (viewName === "stage") {
      selectCharacterInStage(activeCharId);
    } else {
      CharacterStage3D.stop();
    }
  }

  function updateStageVisual() {
    const c = CFG.characters.find((x) => x.id === activeCharId) || CFG.characters[0];
    const outfit = c.outfits[activeOutfitIdx] || c.outfits[0];
    const wantGLB = activeAngle === "glb3d";
    const imgUrl = wantGLB ? outfit.front : (outfit[activeAngle] || outfit.front);
    const isWide = activeAngle === "sheet";

    CharacterStage3D.start("char-3d-stage", imgUrl, c.faction, isWide, {
      charId: c.id,
      outfitIdx: activeOutfitIdx,
      preferGLB: wantGLB
    });

    document.querySelectorAll("#stage-angle-pills .angle-btn").forEach((b) => {
      b.classList.toggle("is-active", b.dataset.angle === activeAngle);
    });
    if (stageDragTip) {
      stageDragTip.textContent = wantGLB
        ? "真 3D 雕刻高模 · 拖动可 360° 无死角旋转 · 滚轮微距缩放"
        : "5K 原画影棚卡 · 拖动可 3D 倾斜检视";
    }
  }

  async function selectCharacterInStage(charId) {
    const c = CFG.characters.find((x) => x.id === charId) || CFG.characters[0];
    activeCharId = c.id;
    activeOutfitIdx = 0;

    // 探测该角色是否已有混元 3D 雕刻的真 .glb 模型
    const glbUrl = CharacterStage3D.getModelUrlForChar(c.id, 0);
    const hasGLB = await CharacterStage3D.checkModelExists(glbUrl);
    if (glbAngleBtn) glbAngleBtn.hidden = !hasGLB;
    activeAngle = hasGLB ? "glb3d" : "front";

    const fMeta = CFG.factions[c.faction];
    const barColor = fMeta.color;
    const infoPanel = document.getElementById("stage-info-panel");
    const zoneLabel = (CFG.zones[c.zone] && CFG.zones[c.zone].name) || "三维主世界";

    const outfitHtml = c.outfits.length > 1 ? `
      <div class="st-outfit-box">
        <div class="st-label">造型 / 演化阶段切换（源自即梦无损 4K/5K 原图）</div>
        <div class="outfit-btns">
          ${c.outfits.map((o, idx) => `
            <button type="button" class="outfit-btn ${idx === 0 ? "is-active" : ""}" data-outfit-idx="${idx}">${o.label}</button>
          `).join("")}
        </div>
      </div>
    ` : "";

    const statsHtml = Object.entries(c.stats).map(([k, v]) => `
      <div class="stat-item">
        <div class="stat-top"><span>${k}</span><span>${v}</span></div>
        <div class="stat-track"><div class="stat-fill" style="width:${v}%;background:${barColor};box-shadow:0 0 10px ${barColor};"></div></div>
      </div>
    `).join("");

    if (infoPanel) {
      infoPanel.innerHTML = `
        <span class="st-faction-pill st-faction-${c.faction}">${fMeta.badge}</span>
        <div>
          <h3 class="st-name">${c.name}</h3>
          <div class="st-en">${c.enName}</div>
        </div>
        <div class="st-role">${c.role} · <strong>${c.power}</strong></div>
        <blockquote class="st-quote" style="border-left-color:${barColor};">${c.quote}</blockquote>
        <p class="st-summary">${c.summary}</p>
        ${outfitHtml}
        <div class="stat-bars">${statsHtml}</div>
        <div class="st-actions">
          <button type="button" class="btn-shuttle-char" id="btn-fly-char-zone">穿梭至「${zoneLabel}」</button>
          <button type="button" class="btn-back-clash" id="btn-back-to-clash">返回好坏阵营总览</button>
        </div>
      `;

      infoPanel.querySelectorAll("[data-outfit-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          activeOutfitIdx = Number(btn.dataset.outfitIdx || 0);
          infoPanel.querySelectorAll("[data-outfit-idx]").forEach((x) => x.classList.toggle("is-active", x === btn));
          updateStageVisual();
        });
      });

      const flyBtn = document.getElementById("btn-fly-char-zone");
      if (flyBtn) {
        flyBtn.addEventListener("click", () => {
          closeOverlays();
          flyToZone(c.zone);
          showToast(`正在电影级推镜穿梭前往「${zoneLabel}」`);
        });
      }
      const backBtn = document.getElementById("btn-back-to-clash");
      if (backBtn) {
        backBtn.addEventListener("click", () => switchFactionView(c.faction === "monster" ? "monsters" : "clash"));
      }
    }

    document.querySelectorAll(".roster-chip").forEach((ch) => {
      ch.classList.toggle("is-active", ch.dataset.rosterId === c.id);
    });

    requestAnimationFrame(() => updateStageVisual());
  }

  function openFactionOverlay(defaultView = "clash") {
    closeOverlays();
    activeOverlay = "factions";
    if (factionOverlay) factionOverlay.hidden = false;
    switchFactionView(defaultView);
  }

  function openCharacterStage(charId) {
    activeCharId = charId;
    openFactionOverlay("stage");
  }

  // ==========================================================================
  // 4. 光追剧照画廊 & IMAX 预告片影院
  // ==========================================================================
  function renderGallery() {
    const grid = document.getElementById("gallery-grid");
    if (!grid) return;
    grid.innerHTML = CFG.gallery.map((g) => `
      <article class="gal-card">
        <img src="${g.src}" alt="${g.title}" loading="lazy" />
        <div class="gal-foot">
          <span class="gal-title">${g.title}</span>
          <button type="button" class="gal-go" data-gal-zone="${g.zone}">穿梭此区 →</button>
        </div>
      </article>
    `).join("");

    grid.querySelectorAll("[data-gal-zone]").forEach((btn) => {
      btn.addEventListener("click", () => {
        closeOverlays();
        flyToZone(btn.dataset.galZone);
      });
    });
  }

  function openGalleryOverlay() {
    closeOverlays();
    activeOverlay = "gallery";
    if (galleryOverlay) galleryOverlay.hidden = false;
  }

  function openTrailerOverlay() {
    closeOverlays();
    activeOverlay = "trailer";
    if (trailerOverlay) trailerOverlay.hidden = false;
    if (trailerVideo) {
      trailerVideo.currentTime = 0;
      const p = trailerVideo.play();
      if (p && p.catch) p.catch(() => {});
    }
  }

  function closeOverlays() {
    activeOverlay = null;
    if (factionOverlay) factionOverlay.hidden = true;
    if (galleryOverlay) galleryOverlay.hidden = true;
    if (trailerOverlay) trailerOverlay.hidden = true;
    if (trailerVideo) trailerVideo.pause();
    CharacterStage3D.stop();
  }

  // ==========================================================================
  // 5. 事件绑定与电影光追引擎启动
  // ==========================================================================
  document.querySelectorAll("[data-fly]").forEach((btn) => {
    btn.addEventListener("click", () => {
      closeOverlays();
      const target = btn.dataset.fly;
      flyToZone(target);
      const z = CFG.zones[target];
      if (z) showToast(`正在穿梭 · ${z.name}`);
    });
  });

  document.querySelectorAll(".eng-btn[data-engine]").forEach((btn) => {
    btn.addEventListener("click", () => switchEngineMode(btn.dataset.engine));
  });

  const openFacBtn = document.getElementById("btn-open-factions");
  const dockFacBtn = document.getElementById("btn-dock-factions");
  if (openFacBtn) openFacBtn.addEventListener("click", () => openFactionOverlay("clash"));
  if (dockFacBtn) dockFacBtn.addEventListener("click", () => openFactionOverlay("clash"));

  const openGalBtn = document.getElementById("btn-open-gallery");
  if (openGalBtn) openGalBtn.addEventListener("click", openGalleryOverlay);

  const openTrlBtn = document.getElementById("btn-open-trailer");
  if (openTrlBtn) openTrlBtn.addEventListener("click", openTrailerOverlay);

  document.querySelectorAll("[data-close-overlay]").forEach((el) => {
    el.addEventListener("click", closeOverlays);
  });

  document.querySelectorAll(".mode-tab").forEach((tab) => {
    tab.addEventListener("click", () => switchFactionView(tab.dataset.factionView));
  });

  document.querySelectorAll("#stage-angle-pills .angle-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeAngle = btn.dataset.angle;
      updateStageVisual();
    });
  });

  if (audioBtn && window.EmberAudio) {
    audioBtn.addEventListener("click", () => {
      const on = window.EmberAudio.toggle();
      audioBtn.classList.toggle("is-on", on);
      audioBtn.textContent = on ? "声场 · 开" : "声场 · 关";
      if (on) {
        window.EmberAudio.setZone(activeZone);
        showToast("已开启三区空间声场（贫民区暴雨 / 富人区华尔兹圆舞曲）");
      } else {
        showToast("已关闭空间声场");
      }
    });
  }

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && activeOverlay) closeOverlays();
  });

  renderFactionGrids();
  renderGallery();
  applyZoneUI("overview");

  // 默认秒开 Cycles OptiX 电影光追主舞台！
  CinemaStage.init("cinema-ember-stage", {
    onReady() {
      if (bootVeil) bootVeil.classList.add("is-ready");
    },
    onZoneChange(zoneId) {
      activeZone = zoneId;
      applyZoneUI(zoneId);
    },
    onFrame(zoneId, projectFn) {
      if (renderMode === "cinema") {
        syncBeacons(zoneId, projectFn, true);
      }
    }
  });
})();
