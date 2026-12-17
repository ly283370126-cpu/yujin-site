/* ============================================================================
 * 《雨烬 RAIN EMBER》3D 角色强力渲染检视舞台 v2.0 (js/character-stage.mjs)
 * ----------------------------------------------------------------------------
 * 双引擎融合强力检视台：
 * 1. 真 3D 雕刻高模模式（自动探测 assets/models/characters/<id>.glb，含混元 3D
 *    雕刻的雨烬母体巨兽、三阶晶化游荡尸、二阶骨刺游荡尸及后续导入的全部角色 .glb）：
 *    - 360° 无死角鼠标拖拽任意旋转 + 滚轮微距缩放 + 电影影棚三点光照 + 阵营发光底座
 * 2. 5K 原画悬浮影棚模式（所有角色的正面/45°侧面/背面/特写/完整四视图无缝切换）：
 *    - 高对比电影调色 + 边缘阵营微光扫描 Shader + 实时 3D 动态粒子场
 * ============================================================================ */

import * as THREE from "./vendor/three.module.min.js";
import { GLTFLoader } from "./vendor/GLTFLoader.js";

const CharacterStage3D = (function () {
  let container = null;
  let renderer = null;
  let scene = null;
  let camera = null;
  let active = false;
  let animId = 0;

  let pedestalGroup = null;
  let ringOuter = null;
  let ringInner = null;
  let cardGroup = null;
  let cardMesh = null;
  let cardMat = null;
  let glbPivot = null;
  let activeGlbModel = null;
  let rimLightA = null;
  let rimLightB = null;
  let keyLight = null;
  let particles = null;
  let factionMode = "good";
  let displayMode = "card"; // "card" | "glb"

  const texLoader = new THREE.TextureLoader();
  const gltfLoader = new GLTFLoader();
  const glbCache = new Map();       // url -> THREE.Object3D (normalized prototype)
  const glbExistsCache = new Map(); // url -> boolean

  let targetRotY = 0;
  let targetRotX = 0;
  let curRotY = 0;
  let curRotX = 0;
  let targetZoom = 5.45;
  let curZoom = 5.45;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let loadSeq = 0;

  // 角色 ID -> 真 3D 高精模型映射（支持一键扩展任意后续混元/Tripo 导出的 .glb！）
  const MODEL_MAP = {
    rain_ember_titan: "assets/models/characters/monster.glb",
    wandering_zombie: "assets/models/characters/zombie_stage3.glb",
  };

  const FACTION_THEMES = {
    good: {
      bg: 0x050a14,
      primary: 0x68b8ff,
      secondary: 0xbce6ff,
      rimA: 0x50b4ff,
      rimB: 0x2060aa
    },
    evil: {
      bg: 0x0b0805,
      primary: 0xe8b866,
      secondary: 0xfff0c2,
      rimA: 0xffc668,
      rimB: 0x9c2032
    },
    monster: {
      bg: 0x0d0407,
      primary: 0xff2440,
      secondary: 0x68b8ff,
      rimA: 0xff1e3c,
      rimB: 0x4ca8ff
    }
  };

  function getModelUrlForChar(charId, outfitIdx = 0) {
    if (charId === "wandering_zombie") {
      if (outfitIdx === 1) return "assets/models/characters/zombie_stage2.glb";
      if (outfitIdx === 2) return "assets/models/characters/zombie_stage3.glb";
      return "assets/models/characters/zombie_stage3.glb";
    }
    return MODEL_MAP[charId] || `assets/models/characters/${charId}.glb`;
  }

  async function checkModelExists(url) {
    if (glbExistsCache.has(url)) return glbExistsCache.get(url);
    try {
      const resp = await fetch(url, { method: "HEAD" });
      const ok = resp.ok;
      glbExistsCache.set(url, ok);
      return ok;
    } catch {
      glbExistsCache.set(url, false);
      return false;
    }
  }

  function styleSculptMaterial(root, charId, faction, outfitIdx) {
    const isTitan = charId === "rain_ember_titan";
    const isZ3 = charId === "wandering_zombie" && outfitIdx !== 1;
    root.traverse((node) => {
      if (!node.isMesh) return;
      node.castShadow = true;
      node.receiveShadow = true;
      // 若原始 GLB 无贴图（纯混元几何雕刻），赋予高质感影棚雕塑材质
      const oldMat = node.material;
      const hasTex = oldMat && (oldMat.map || oldMat.normalMap);
      if (!hasTex) {
        if (isTitan) {
          node.material = new THREE.MeshPhysicalMaterial({
            color: new THREE.Color(0x140a0d),
            emissive: new THREE.Color(0x880b16),
            emissiveIntensity: 0.65,
            roughness: 0.28,
            metalness: 0.22,
            clearcoat: 0.85,
            clearcoatRoughness: 0.14
          });
        } else if (faction === "monster") {
          node.material = new THREE.MeshPhysicalMaterial({
            color: new THREE.Color(isZ3 ? 0x20242c : 0x2a1f20),
            emissive: new THREE.Color(isZ3 ? 0x0b3556 : 0x4e0c0d),
            emissiveIntensity: 0.42,
            roughness: 0.42,
            metalness: 0.16,
            clearcoat: 0.52,
            clearcoatRoughness: 0.22
          });
        } else {
          node.material = new THREE.MeshStandardMaterial({
            color: new THREE.Color(faction === "evil" ? 0x241e18 : 0x1d2532),
            roughness: 0.36,
            metalness: 0.24
          });
        }
      }
    });
  }

  function ensureInit(elId) {
    container = document.getElementById(elId);
    if (!container) return false;
    if (renderer) return true;

    const w = Math.max(320, container.clientWidth || 560);
    const h = Math.max(380, container.clientHeight || 560);

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x050912);
    scene.fog = new THREE.FogExp2(0x050912, 0.055);

    camera = new THREE.PerspectiveCamera(38, w / h, 0.1, 45);
    camera.position.set(0, 0.26, 5.45);
    camera.lookAt(0, 0.06, 0);

    renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance", alpha: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.24;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    // 电影级三点影棚主光 + 双阵营轮廓边光
    scene.add(new THREE.HemisphereLight(0x88b4e6, 0x120c14, 0.95));
    keyLight = new THREE.DirectionalLight(0xfff5ea, 2.8);
    keyLight.position.set(2.4, 4.2, 4.6);
    scene.add(keyLight);

    rimLightA = new THREE.PointLight(0x68b8ff, 48, 16, 1.35);
    rimLightA.position.set(-3.0, 2.0, 1.6);
    scene.add(rimLightA);

    rimLightB = new THREE.PointLight(0xe8b866, 38, 16, 1.35);
    rimLightB.position.set(3.0, -0.4, 2.0);
    scene.add(rimLightB);

    // 3D 发光阵营机械底座
    pedestalGroup = new THREE.Group();
    pedestalGroup.position.set(0, -1.78, 0);
    scene.add(pedestalGroup);

    const baseDisk = new THREE.Mesh(
      new THREE.CylinderGeometry(1.55, 1.78, 0.24, 48),
      new THREE.MeshStandardMaterial({ color: 0x0b0e14, metalness: 0.85, roughness: 0.18 })
    );
    pedestalGroup.add(baseDisk);

    ringOuter = new THREE.Mesh(
      new THREE.TorusGeometry(1.66, 0.032, 16, 64),
      new THREE.MeshBasicMaterial({ color: 0x68b8ff })
    );
    ringOuter.rotation.x = Math.PI / 2;
    ringOuter.position.y = 0.14;
    pedestalGroup.add(ringOuter);

    ringInner = new THREE.Mesh(
      new THREE.TorusGeometry(1.22, 0.018, 12, 6),
      new THREE.MeshBasicMaterial({ color: 0xbce6ff, transparent: true, opacity: 0.78 })
    );
    ringInner.rotation.x = Math.PI / 2;
    ringInner.position.y = 0.16;
    pedestalGroup.add(ringInner);

    // 真 3D 高精雕刻模型旋转容器（直接立于发光底座中心！）
    glbPivot = new THREE.Group();
    glbPivot.position.set(0, -1.64, 0);
    glbPivot.visible = false;
    scene.add(glbPivot);

    // 角色立绘悬浮 3D 强力渲染卡面
    cardGroup = new THREE.Group();
    cardGroup.position.set(0, 0.14, 0);
    scene.add(cardGroup);

    cardMat = new THREE.ShaderMaterial({
      uniforms: {
        uMap: { value: null },
        uTime: { value: 0 },
        uRimColor: { value: new THREE.Color(0x68b8ff) },
        uHasMap: { value: 0 }
      },
      vertexShader: `
        varying vec2 vUv;
        varying vec3 vNormalV;
        varying vec3 vViewDir;
        void main() {
          vUv = uv;
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          vNormalV = normalize(normalMatrix * normal);
          vViewDir = normalize(-mv.xyz);
          gl_Position = projectionMatrix * mv;
        }
      `,
      fragmentShader: `
        uniform sampler2D uMap;
        uniform float uTime;
        uniform vec3 uRimColor;
        uniform float uHasMap;
        varying vec2 vUv;
        varying vec3 vNormalV;
        varying vec3 vViewDir;
        void main() {
          if (uHasMap < 0.5) {
            gl_FragColor = vec4(0.05, 0.07, 0.11, 1.0);
            return;
          }
          vec3 tex = texture2D(uMap, vUv).rgb;
          vec2 edge = abs(vUv - 0.5) * 2.0;
          float border = smoothstep(0.84, 1.0, max(edge.x, edge.y));
          float bottomFade = smoothstep(0.0, 0.16, vUv.y);
          float topRim = smoothstep(0.75, 1.0, vUv.y) * 0.22;
          float scan = exp(-pow((vUv.y - fract(uTime * 0.22)) * 12.0, 2.0)) * 0.16;
          float fresnel = pow(1.0 - abs(dot(normalize(vNormalV), normalize(vViewDir))), 2.2);
          vec3 graded = pow(max(tex, 0.0), vec3(1.06)) * 1.08;
          graded *= mix(0.28, 1.0, bottomFade);
          graded += uRimColor * (border * 0.72 + fresnel * 0.45 + topRim + scan);
          gl_FragColor = vec4(graded, 1.0);
        }
      `,
      side: THREE.DoubleSide
    });

    cardMesh = new THREE.Mesh(new THREE.PlaneGeometry(2.05, 3.15), cardMat);
    cardGroup.add(cardMesh);

    const frameMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(2.11, 3.21),
      new THREE.MeshBasicMaterial({ color: 0x68b8ff, transparent: true, opacity: 0.28, side: THREE.DoubleSide })
    );
    frameMesh.position.z = -0.025;
    frameMesh.name = "CardRimBack";
    cardGroup.add(frameMesh);

    // 220 粒柔光圆形粒子场
    const pCv = document.createElement("canvas");
    pCv.width = 64; pCv.height = 64;
    const pCtx = pCv.getContext("2d");
    const pg = pCtx.createRadialGradient(32, 32, 0, 32, 32, 32);
    pg.addColorStop(0, "rgba(255,255,255,1)");
    pg.addColorStop(0.35, "rgba(255,255,255,0.65)");
    pg.addColorStop(1, "rgba(255,255,255,0)");
    pCtx.fillStyle = pg;
    pCtx.fillRect(0, 0, 64, 64);
    const pSprite = new THREE.CanvasTexture(pCv);

    const pCount = 220;
    const pPos = new Float32Array(pCount * 3);
    for (let i = 0; i < pCount; i++) {
      const a = Math.random() * Math.PI * 2;
      const r = 1.25 + Math.random() * 2.4;
      pPos[i * 3 + 0] = Math.cos(a) * r;
      pPos[i * 3 + 1] = -2.0 + Math.random() * 4.4;
      pPos[i * 3 + 2] = Math.sin(a) * r;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
    particles = new THREE.Points(
      pGeo,
      new THREE.PointsMaterial({
        color: 0x68b8ff,
        size: 0.14,
        map: pSprite,
        transparent: true,
        opacity: 0.88,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      })
    );
    scene.add(particles);

    // 拖拽 360° 转动 + 滚轮缩放检视
    const dom = renderer.domElement;
    dom.style.cursor = "grab";
    dom.addEventListener("pointerdown", (e) => {
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
      dom.style.cursor = "grabbing";
    });
    dom.addEventListener("wheel", (e) => {
      e.preventDefault();
      targetZoom = THREE.MathUtils.clamp(targetZoom + e.deltaY * 0.0028, 3.1, 7.2);
    }, { passive: false });
    window.addEventListener("pointermove", (e) => {
      if (!active) return;
      if (dragging) {
        const dx = e.clientX - lastX;
        const dy = e.clientY - lastY;
        lastX = e.clientX;
        lastY = e.clientY;
        if (displayMode === "glb") {
          targetRotY += dx * 0.011;
          targetRotX = THREE.MathUtils.clamp(targetRotX + dy * 0.006, -0.45, 0.45);
        } else {
          targetRotY = THREE.MathUtils.clamp(targetRotY + dx * 0.008, -0.78, 0.78);
          targetRotX = THREE.MathUtils.clamp(targetRotX + dy * 0.005, -0.28, 0.28);
        }
      } else if (displayMode === "card" && container) {
        const rect = container.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
          const nx = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
          const ny = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
          if (Math.abs(nx) <= 1.2 && Math.abs(ny) <= 1.2) {
            targetRotY = nx * 0.24;
            targetRotX = ny * 0.10;
          }
        }
      }
    }, { passive: true });
    window.addEventListener("pointerup", () => {
      dragging = false;
      if (renderer) renderer.domElement.style.cursor = "grab";
    });

    return true;
  }

  function resize() {
    if (!renderer || !camera || !container) return;
    const w = Math.max(260, container.clientWidth || 520);
    const h = Math.max(300, container.clientHeight || 520);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }

  function applyTheme(faction) {
    factionMode = faction;
    const theme = FACTION_THEMES[faction] || FACTION_THEMES.good;
    if (scene) {
      scene.background.setHex(theme.bg);
      scene.fog.color.setHex(theme.bg);
    }
    if (ringOuter) ringOuter.material.color.setHex(theme.primary);
    if (ringInner) ringInner.material.color.setHex(theme.secondary);
    if (rimLightA) rimLightA.color.setHex(theme.rimA);
    if (rimLightB) rimLightB.color.setHex(theme.rimB);
    if (particles) particles.material.color.setHex(theme.primary);
    if (cardMat) cardMat.uniforms.uRimColor.value.setHex(theme.primary);
    const frameBack = cardGroup && cardGroup.getObjectByName("CardRimBack");
    if (frameBack) frameBack.material.color.setHex(theme.primary);
  }

  function showCardVisual(imageUrl, faction = "good", isWideSheet = false) {
    displayMode = "card";
    if (glbPivot) glbPivot.visible = false;
    if (cardGroup) cardGroup.visible = true;
    targetZoom = 5.45;
    applyTheme(faction);

    const frameBack = cardGroup && cardGroup.getObjectByName("CardRimBack");
    texLoader.load(imageUrl, (tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = renderer ? renderer.capabilities.getMaxAnisotropy() : 4;
      const img = tex.image;
      const aspect = img && img.height ? img.width / img.height : (isWideSheet ? 1.77 : 0.65);

      let cardW, cardH;
      if (aspect > 1.25) {
        cardW = 3.45;
        cardH = cardW / aspect;
      } else {
        cardH = 2.98;
        cardW = Math.min(2.55, cardH * aspect);
      }

      if (cardMesh) {
        cardMesh.geometry.dispose();
        cardMesh.geometry = new THREE.PlaneGeometry(cardW, cardH);
      }
      if (frameBack) {
        frameBack.geometry.dispose();
        frameBack.geometry = new THREE.PlaneGeometry(cardW + 0.08, cardH + 0.08);
      }
      if (cardMat) {
        cardMat.uniforms.uMap.value = tex;
        cardMat.uniforms.uHasMap.value = 1;
      }
    });
  }

  async function tryShowRealGLB(charId, faction, outfitIdx, fallbackImageUrl, isWideSheet) {
    const seq = ++loadSeq;
    const url = getModelUrlForChar(charId, outfitIdx);
    const exists = await checkModelExists(url);
    if (seq !== loadSeq) return false;

    if (!exists) {
      showCardVisual(fallbackImageUrl, faction, isWideSheet);
      return false;
    }

    applyTheme(faction);
    if (glbCache.has(url)) {
      mountGlb(glbCache.get(url).clone(), charId, faction, outfitIdx);
      return true;
    }

    // 先显示原画卡占位避免空白等待，加载完即无缝切换为 360° 真高模！
    showCardVisual(fallbackImageUrl, faction, isWideSheet);
    return new Promise((resolve) => {
      gltfLoader.load(
        url,
        (gltf) => {
          if (seq !== loadSeq) return resolve(false);
          const root = gltf.scene;
          const box = new THREE.Box3().setFromObject(root);
          const size = new THREE.Vector3();
          const center = new THREE.Vector3();
          box.getSize(size);
          box.getCenter(center);
          const scale = 3.25 / Math.max(size.y, 0.01);
          const wrap = new THREE.Group();
          root.scale.setScalar(scale);
          root.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
          wrap.add(root);
          glbCache.set(url, wrap);
          mountGlb(wrap.clone(), charId, faction, outfitIdx);
          resolve(true);
        },
        undefined,
        () => resolve(false)
      );
    });
  }

  function mountGlb(modelObj, charId, faction, outfitIdx) {
    if (!glbPivot) return;
    while (glbPivot.children.length > 0) {
      glbPivot.remove(glbPivot.children[0]);
    }
    styleSculptMaterial(modelObj, charId, faction, outfitIdx);
    activeGlbModel = modelObj;
    glbPivot.add(modelObj);
    glbPivot.visible = true;
    if (cardGroup) cardGroup.visible = false;
    displayMode = "glb";
    targetRotY = 0.25;
    targetRotX = 0.04;
    targetZoom = 4.95;
  }

  function setCharacterVisual(imageUrl, faction = "good", isWideSheet = false, opts = {}) {
    const { charId = "", outfitIdx = 0, preferGLB = false } = opts;
    if (preferGLB && charId) {
      return tryShowRealGLB(charId, faction, outfitIdx, imageUrl, isWideSheet);
    }
    showCardVisual(imageUrl, faction, isWideSheet);
    return Promise.resolve(false);
  }

  function loop(nowMs) {
    if (!active) return;
    animId = requestAnimationFrame(loop);
    const t = nowMs * 0.001;

    if (cardMat) cardMat.uniforms.uTime.value = t;
    if (ringOuter) ringOuter.rotation.z = t * 0.42;
    if (ringInner) ringInner.rotation.z = -t * 0.68;

    if (displayMode === "glb" && !dragging) {
      targetRotY += 0.0055; // 真 3D 雕刻高模优雅缓慢 360° 展示旋转！
    }

    curRotY += (targetRotY - curRotY) * 0.09;
    curRotX += (targetRotX - curRotX) * 0.09;
    curZoom += (targetZoom - curZoom) * 0.1;

    if (camera) {
      camera.position.z = curZoom;
    }

    if (cardGroup && cardGroup.visible) {
      cardGroup.rotation.y = curRotY;
      cardGroup.rotation.x = curRotX;
      cardGroup.position.y = 0.14 + Math.sin(t * 1.65) * 0.055;
    }

    if (glbPivot && glbPivot.visible) {
      glbPivot.rotation.y = curRotY;
      glbPivot.rotation.x = curRotX;
      glbPivot.position.y = -1.64 + Math.sin(t * 1.4) * 0.035;
    }

    if (particles) {
      particles.rotation.y = t * (factionMode === "evil" ? 0.18 : -0.22);
      const arr = particles.geometry.attributes.position.array;
      const spd = factionMode === "good" ? -0.012 : 0.009;
      for (let i = 1; i < arr.length; i += 3) {
        arr[i] += spd;
        if (arr[i] > 2.4) arr[i] = -1.9;
        if (arr[i] < -2.0) arr[i] = 2.3;
      }
      particles.geometry.attributes.position.needsUpdate = true;
    }

    if (renderer && scene && camera) {
      renderer.render(scene, camera);
    }
  }

  function start(elId, imageUrl, faction, isWideSheet = false, opts = {}) {
    if (!ensureInit(elId)) return Promise.resolve(false);
    resize();
    const res = setCharacterVisual(imageUrl, faction, isWideSheet, opts);
    if (!active) {
      active = true;
      animId = requestAnimationFrame(loop);
    }
    return res;
  }

  function stop() {
    active = false;
    if (animId) cancelAnimationFrame(animId);
    animId = 0;
  }

  window.addEventListener("resize", () => {
    if (active) resize();
  }, { passive: true });

  return { start, stop, setCharacterVisual, checkModelExists, getModelUrlForChar, resize };
})();

window.CharacterStage3D = CharacterStage3D;
export default CharacterStage3D;
