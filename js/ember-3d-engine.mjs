/* ============================================================================
 * 《雨烬 RAIN EMBER》WebGL2 强力三维渲染引擎 (js/ember-3d-engine.mjs)
 * ----------------------------------------------------------------------------
 * 核心技术特性（零外部 CDN 依赖，基于本地 Three.js r160）：
 * 1. 自研双通道 HDR Selective Bloom 后处理管线（RGBA16F + 高光提取 + 4级可分离高斯模糊
 *    + ACES Filmic 色调映射 + 电影暗角与边缘微色散），强力渲染所有发光细胞、猩红血脉、
 *    燃烧火花、水晶吊灯与高空礼花！
 * 2. 自定义 GLSL 着色器升级 Blender 5.2 GLB 模型：
 *    - 5 颗 Evans-Fung 双凹红细胞：冰蓝 Fresnel 次表面生物发光 + 膜面波动
 *    - 16 条电弧神经膜丝：动态电流脉冲流向怪物脊背
 *    - 汉江水面：实时雨滴涟漪 + 贫民区火光与富人区金光双色倒影
 *    - 富人区探照灯与舞池光束：柔边体积光锥着色器
 * 3. 60fps 全动态活体动画：
 *    - 猩红母体巨兽：18 根触须独立狂舞 + 胸腔呼吸 + 周期性高举利爪猛砸撕裂贫民区高架桥，
 *      撞击瞬间喷发 3D 飞溅碎石块 + 180 粒火星 + 猩红冲击波 + 镜头微震！
 *    - 富人区载歌载舞：16 位 3D 面具权贵华尔兹双人旋转起舞 + 旋转探照光柱 + 高空金色礼花绽放！
 *    - 贫民区实景：3 只可动 3D 游荡尸抽搐徘徊 + 暴雨斜线 + 火焰余烬 + S2A 韩文霓虹灯箱！
 * 4. 一键丝滑 3D 空间穿梭（总览 ⇄ 贫民区 ⇄ 富人区 ⇄ 富人区观景窗 ⇄ 母体近距）
 * ============================================================================ */

import * as THREE from "./vendor/three.module.min.js";
import { GLTFLoader } from "./vendor/GLTFLoader.js";

const Ember3DEngine = (function () {
  let renderer = null;
  let scene = null;
  let camera = null;
  let worldRoot = null;
  let loaded = false;

  // HDR Selective Bloom 后处理管线对象
  let rtScene = null;
  let rtBright = null;
  let rtBlurA = null;
  let rtBlurB = null;
  let postCam = null;
  let postQuad = null;
  let matExtract = null;
  let matBlur = null;
  let matComposite = null;
  const postScene = new THREE.Scene();

  // 自定义 GLSL Uniforms
  const shaderUniforms = {
    uTime: { value: 0 },
    uPulse: { value: 0 },
    uStrike: { value: 0 }
  };

  // Blender 导出节点动画引用
  const rbcCells = [];
  let monsterSpine = null;
  let monsterHead = null;
  let monsterArmR = null;
  let monsterForearmR = null;
  let monsterClawR = null;
  let monsterArmL = null;
  const monsterTentacles = [];
  const monsterVeinMats = [];

  const slumZombies = [];
  const richCouples = [];
  const richSearchlights = [];
  const richPartyBeams = [];
  let richChandelierL = null;
  let richChandelierR = null;

  // 射线点击拾取分组
  const slumPickMeshes = [];
  const richPickMeshes = [];
  const monsterPickMeshes = [];
  const raycaster = new THREE.Raycaster();
  const ptrNDC = new THREE.Vector2(99, 99);

  // 动态光照
  let strikeLight = null;
  let slumFireLightA = null;
  let slumFireLightB = null;
  let ballroomWarmLight = null;
  let ballroomPartyLight = null;
  let monsterRimLight = null;

  // 粒子与特效系统
  let rainPoints = null;
  let emberPoints = null;
  let champagnePoints = null;
  let shockwaveMesh = null;
  let debrisMesh = null;
  const debrisData = [];
  let burstPoints = null;
  const burstData = [];
  let fireworkPoints = null;
  const fireworkData = [];
  let lastStrikeCycle = -1;
  let cameraShake = 0;

  // 穿梭相机状态
  let currentZone = "overview";
  let camPos = new THREE.Vector3(1.0, 11.8, 27.2);
  let camTarget = new THREE.Vector3(2.2, 8.6, -4.0);
  let camFov = 46;
  let flight = null; // { curvePos, curveTarget, startFov, endFov, startTime, duration, targetZone }

  // 鼠标拖拽环视 & 视差偏移
  let isDragging = false;
  let dragStartX = 0;
  let dragStartY = 0;
  let dragMoved = false;
  let orbitYaw = 0;
  let orbitPitch = 0;
  let targetOrbitYaw = 0;
  let targetOrbitPitch = 0;
  let mouseTiltX = 0;
  let mouseTiltY = 0;
  let hoveredTarget = null;

  // 外部回调
  let callbacks = {};

  // ==========================================================================
  // 1. 自研 WebGL2 HDR Selective Bloom 后处理管线
  // ==========================================================================
  function initPostProcessing(w, h) {
    const rtOpts = {
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      format: THREE.RGBAFormat
    };
    const pr = Math.min(window.devicePixelRatio || 1, 1.75);
    const rw = Math.max(2, Math.floor(w * pr));
    const rh = Math.max(2, Math.floor(h * pr));
    const bw = Math.max(2, Math.floor(rw * 0.5));
    const bh = Math.max(2, Math.floor(rh * 0.5));

    if (rtScene) rtScene.dispose();
    if (rtBright) rtBright.dispose();
    if (rtBlurA) rtBlurA.dispose();
    if (rtBlurB) rtBlurB.dispose();

    rtScene = new THREE.WebGLRenderTarget(rw, rh, { ...rtOpts, samples: 4 });
    rtBright = new THREE.WebGLRenderTarget(bw, bh, rtOpts);
    rtBlurA = new THREE.WebGLRenderTarget(bw, bh, rtOpts);
    rtBlurB = new THREE.WebGLRenderTarget(bw, bh, rtOpts);

    if (!postCam) {
      postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
      const quadGeo = new THREE.PlaneGeometry(2, 2);

      const baseVert = `
        varying vec2 vUv;
        void main() {
          vUv = uv;
          gl_Position = vec4(position.xy, 0.0, 1.0);
        }
      `;

      matExtract = new THREE.ShaderMaterial({
        uniforms: {
          tDiffuse: { value: null },
          uThreshold: { value: 0.98 }
        },
        vertexShader: baseVert,
        fragmentShader: `
          uniform sampler2D tDiffuse;
          uniform float uThreshold;
          varying vec2 vUv;
          void main() {
            vec3 c = texture2D(tDiffuse, vUv).rgb;
            float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
            float soft = smoothstep(uThreshold - 0.12, uThreshold + 0.42, lum);
            vec3 bright = c * soft * 0.95;
            gl_FragColor = vec4(bright, 1.0);
          }
        `,
        depthTest: false,
        depthWrite: false
      });

      matBlur = new THREE.ShaderMaterial({
        uniforms: {
          tDiffuse: { value: null },
          uDir: { value: new THREE.Vector2(1, 0) },
          uTexel: { value: new THREE.Vector2(1 / bw, 1 / bh) },
          uRadius: { value: 1.8 }
        },
        vertexShader: baseVert,
        fragmentShader: `
          uniform sampler2D tDiffuse;
          uniform vec2 uDir;
          uniform vec2 uTexel;
          uniform float uRadius;
          varying vec2 vUv;
          void main() {
            vec2 off = uDir * uTexel * uRadius;
            vec3 sum = texture2D(tDiffuse, vUv).rgb * 0.227027;
            sum += texture2D(tDiffuse, vUv + off * 1.384615).rgb * 0.316216;
            sum += texture2D(tDiffuse, vUv - off * 1.384615).rgb * 0.316216;
            sum += texture2D(tDiffuse, vUv + off * 3.230769).rgb * 0.070270;
            sum += texture2D(tDiffuse, vUv - off * 3.230769).rgb * 0.070270;
            gl_FragColor = vec4(sum, 1.0);
          }
        `,
        depthTest: false,
        depthWrite: false
      });

      matComposite = new THREE.ShaderMaterial({
        uniforms: {
          tScene: { value: null },
          tBloom: { value: null },
          uBloomStrength: { value: 0.58 },
          uExposure: { value: 1.08 },
          uTime: shaderUniforms.uTime,
          uStrike: shaderUniforms.uStrike
        },
        vertexShader: baseVert,
        fragmentShader: `
          uniform sampler2D tScene;
          uniform sampler2D tBloom;
          uniform float uBloomStrength;
          uniform float uExposure;
          uniform float uTime;
          uniform float uStrike;
          varying vec2 vUv;

          vec3 acesToneMap(vec3 x) {
            const float a = 2.51;
            const float b = 0.03;
            const float c = 2.43;
            const float d = 0.59;
            const float e = 0.14;
            return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
          }

          void main() {
            vec2 centered = vUv - 0.5;
            float dist = length(centered);
            // 极轻微电影边缘色散，在怪物撕裂瞬间略微增强张力
            float ca = (0.0008 + uStrike * 0.0018) * dist * dist;
            vec3 col;
            col.r = texture2D(tScene, vUv + centered * ca).r;
            col.g = texture2D(tScene, vUv).g;
            col.b = texture2D(tScene, vUv - centered * ca).b;

            vec3 bloom = texture2D(tBloom, vUv).rgb;
            vec3 hdr = col + bloom * (uBloomStrength + uStrike * 0.22);

            // ACES 电影胶片色调映射
            vec3 mapped = acesToneMap(hdr * uExposure);

            // 柔和电影暗角 + 极低精细胶片质感（绝不脏噪！）
            float vig = 1.0 - smoothstep(0.50, 1.06, dist) * 0.34;
            mapped *= vig;

            float grain = fract(sin(dot(vUv * 920.0 + uTime * 11.7, vec2(12.9898, 78.233))) * 43758.5453);
            mapped += (grain - 0.5) * 0.0045;

            // Linear -> sRGB
            mapped = pow(max(mapped, 0.0), vec3(1.0 / 2.2));
            gl_FragColor = vec4(mapped, 1.0);
          }
        `,
        depthTest: false,
        depthWrite: false
      });

      postQuad = new THREE.Mesh(quadGeo, matComposite);
      postScene.add(postQuad);
    } else {
      matBlur.uniforms.uTexel.value.set(1 / bw, 1 / bh);
    }
  }

  // ==========================================================================
  // 2. 自定义强力 GLSL 材质 & 高清韩文霓虹 Canvas 贴图
  // ==========================================================================
  function createIceCellShader() {
    return new THREE.ShaderMaterial({
      uniforms: {
        uTime: shaderUniforms.uTime,
        uPulse: shaderUniforms.uPulse
      },
      vertexShader: `
        uniform float uTime;
        varying vec3 vNormalW;
        varying vec3 vViewDir;
        varying vec3 vLocalPos;
        void main() {
          vec3 p = position;
          // 轻微活体细胞膜呼吸起伏
          float wave = sin(p.x * 1.9 + uTime * 1.6) * cos(p.y * 1.9 - uTime * 1.3) * 0.045;
          p += normal * wave;
          vLocalPos = p;
          vec4 wp = modelMatrix * vec4(p, 1.0);
          vNormalW = normalize(mat3(modelMatrix) * normal);
          vViewDir = normalize(cameraPosition - wp.xyz);
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform float uPulse;
        varying vec3 vNormalW;
        varying vec3 vViewDir;
        varying vec3 vLocalPos;
        void main() {
          vec3 N = normalize(vNormalW);
          vec3 V = normalize(vViewDir);
          float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
          float fresnel = pow(1.0 - ndv, 2.15);

          // 有机细腻细胞膜柔皱（彻底告别棋盘格子感，还原水母/电镜冰蓝通透质感！）
          float f1 = sin(vLocalPos.x * 2.3 + vLocalPos.y * 1.7 + uTime * 0.9);
          float f2 = cos(vLocalPos.y * 3.1 - vLocalPos.z * 2.4 - uTime * 0.7);
          float f3 = sin((vLocalPos.z + vLocalPos.x) * 4.2 + uTime * 0.5);
          float organic = 0.5 + 0.5 * (f1 * 0.45 + f2 * 0.35 + f3 * 0.20);

          vec3 coreCol = vec3(0.05, 0.18, 0.34);
          vec3 midCol  = vec3(0.20, 0.62, 0.96);
          vec3 rimCol  = vec3(0.95, 1.65, 2.35);

          vec3 col = mix(coreCol, midCol, smoothstep(0.08, 0.74, fresnel));
          col += rimCol * pow(fresnel, 1.85) * (0.92 + 0.25 * uPulse);
          col += vec3(0.10, 0.30, 0.52) * organic * (0.35 + 0.35 * fresnel);

          float alpha = clamp(0.48 + fresnel * 0.48, 0.0, 0.96);
          gl_FragColor = vec4(col, alpha);
        }
      `,
      transparent: true,
      depthWrite: true,
      side: THREE.DoubleSide
    });
  }

  function createBioTendrilShader() {
    return new THREE.ShaderMaterial({
      uniforms: {
        uTime: shaderUniforms.uTime,
        uPulse: shaderUniforms.uPulse
      },
      vertexShader: `
        varying vec3 vWorldPos;
        varying vec3 vNormalW;
        varying vec3 vViewDir;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          vNormalW = normalize(mat3(modelMatrix) * normal);
          vViewDir = normalize(cameraPosition - wp.xyz);
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform float uPulse;
        varying vec3 vWorldPos;
        varying vec3 vNormalW;
        varying vec3 vViewDir;
        void main() {
          float flow = 0.5 + 0.5 * sin(vWorldPos.y * 1.4 - vWorldPos.x * 0.8 + uTime * 4.2);
          float spark = pow(flow, 3.0);
          float rim = pow(1.0 - abs(dot(normalize(vNormalW), normalize(vViewDir))), 1.5);
          vec3 col = vec3(0.22, 0.65, 1.15) * (0.65 + rim * 0.9) + vec3(0.9, 1.7, 2.6) * spark * (0.9 + 0.4 * uPulse);
          gl_FragColor = vec4(col, 0.86);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    });
  }

  function createHanRiverShader() {
    return new THREE.ShaderMaterial({
      uniforms: {
        uTime: shaderUniforms.uTime,
        uStrike: shaderUniforms.uStrike
      },
      vertexShader: `
        varying vec3 vWorldPos;
        varying vec3 vViewDir;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          vViewDir = normalize(cameraPosition - wp.xyz);
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform float uStrike;
        varying vec3 vWorldPos;
        varying vec3 vViewDir;
        void main() {
          vec2 p = vWorldPos.xz;
          // 多向丝滑江面微澜（彻底去除同心斑马纹，还原深邃暗夜汉江拉丝倒影！）
          float w1 = sin(p.x * 0.45 + p.y * 1.15 + uTime * 1.35);
          float w2 = cos(p.x * 0.92 - p.y * 1.85 - uTime * 1.10);
          float w3 = sin(p.x * 2.10 + p.y * 3.40 + uTime * 2.25);
          float wave = 0.5 + 0.5 * (w1 * 0.45 + w2 * 0.35 + w3 * 0.20);
          float streak = pow(clamp(wave, 0.0, 1.0), 3.2);

          float fresnel = pow(1.0 - clamp(abs(vViewDir.y), 0.0, 1.0), 2.4);
          // 富人区金色天际线在水面投下垂直柔和拉丝倒影（集中于 x∈[6, 36]）
          float richSpan = exp(-pow((p.x - 20.0) / 16.0, 2.0));
          float richSide = smoothstep(-10.0, -26.0, p.y);
          // 贫民区火光倒影集中于 x∈[-2, 18]
          float fireSpan = exp(-pow((p.x - 8.0) / 14.0, 2.0));

          vec3 baseWater = vec3(0.012, 0.020, 0.036);
          vec3 skyRefl   = vec3(0.04, 0.08, 0.14) * fresnel;
          vec3 goldRefl  = vec3(0.95, 0.68, 0.28) * richSpan * (0.28 + richSide * 0.55) * streak * 0.65;
          vec3 fireRefl  = vec3(0.95, 0.24, 0.08) * fireSpan * (1.0 - richSide * 0.65) * streak * (0.24 + uStrike * 0.40);
          vec3 blueRefl  = vec3(0.18, 0.46, 0.78) * streak * fresnel * 0.22;

          gl_FragColor = vec4(baseWater + skyRefl + goldRefl + fireRefl + blueRefl, 1.0);
        }
      `
    });
  }

  function createVolumetricBeamShader(colorHex = 0xffcf7a, opacity = 0.20) {
    const c = new THREE.Color(colorHex);
    return new THREE.ShaderMaterial({
      uniforms: {
        uColor: { value: c },
        uOpacity: { value: opacity },
        uTime: shaderUniforms.uTime
      },
      vertexShader: `
        varying vec3 vNormalV;
        varying vec3 vViewDir;
        varying vec3 vLocal;
        void main() {
          vLocal = position;
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          vNormalV = normalize(normalMatrix * normal);
          vViewDir = normalize(-mv.xyz);
          gl_Position = projectionMatrix * mv;
        }
      `,
      fragmentShader: `
        uniform vec3 uColor;
        uniform float uOpacity;
        uniform float uTime;
        varying vec3 vNormalV;
        varying vec3 vViewDir;
        varying vec3 vLocal;
        void main() {
          float edge = pow(abs(dot(normalize(vNormalV), normalize(vViewDir))), 1.75);
          float hFade = smoothstep(26.0, 1.0, abs(vLocal.y)) * smoothstep(0.0, 2.2, abs(vLocal.y));
          float pulse = 0.82 + 0.18 * sin(uTime * 2.4 + vLocal.y * 0.35);
          gl_FragColor = vec4(uColor * 1.8 * pulse, edge * hFade * uOpacity);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.DoubleSide
    });
  }

  function makeS2ASignTexture() {
    const cv = document.createElement("canvas");
    cv.width = 1024;
    cv.height = 192;
    const ctx = cv.getContext("2d");
    const grad = ctx.createLinearGradient(0, 0, 1024, 0);
    grad.addColorStop(0, "#0b2447");
    grad.addColorStop(0.5, "#155799");
    grad.addColorStop(1, "#0a1c36");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1024, 192);

    // 亮青霓虹顶底边线
    ctx.fillStyle = "#5ee7ff";
    ctx.fillRect(0, 0, 1024, 14);
    ctx.fillStyle = "#ff5b3b";
    ctx.fillRect(0, 174, 1024, 18);

    // 主标识 S2A 써유 24H
    ctx.font = "900 108px 'Segoe UI', Arial, sans-serif";
    ctx.fillStyle = "#ffffff";
    ctx.shadowColor = "#75e3ff";
    ctx.shadowBlur = 24;
    ctx.fillText("S2A", 54, 132);

    ctx.font = "700 84px 'Malgun Gothic', 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#d9f6ff";
    ctx.fillText("써유 편의점", 320, 128);

    ctx.font = "800 54px 'Segoe UI', Arial, sans-serif";
    ctx.fillStyle = "#ffd166";
    ctx.fillText("24H", 848, 122);

    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // 为 Blender create_cube 导出的几何体自动生成精准世界尺度三平面 Box-Projection UV
  function applyBoxUVs(geometry, tileSize = 4.0) {
    if (!geometry || !geometry.attributes || !geometry.attributes.position) return;
    const pos = geometry.attributes.position;
    const norm = geometry.attributes.normal;
    if (!norm) geometry.computeVertexNormals();
    const nAttr = geometry.attributes.normal;
    const uvs = new Float32Array(pos.count * 2);
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      const nx = Math.abs(nAttr.getX(i)), ny = Math.abs(nAttr.getY(i)), nz = Math.abs(nAttr.getZ(i));
      if (ny >= nx && ny >= nz) {
        uvs[i * 2] = x / tileSize;
        uvs[i * 2 + 1] = z / tileSize;
      } else if (nx >= ny && nx >= nz) {
        uvs[i * 2] = z / tileSize;
        uvs[i * 2 + 1] = y / tileSize;
      } else {
        uvs[i * 2] = x / tileSize;
        uvs[i * 2 + 1] = y / tileSize;
      }
    }
    geometry.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
    geometry.attributes.uv.needsUpdate = true;
  }

  // 电影级圆形柔光粒子贴图（彻底消灭硬边正方形粒子！）
  let cachedGlowTex = null;
  function makeGlowSpriteTexture() {
    if (cachedGlowTex) return cachedGlowTex;
    const cv = document.createElement("canvas");
    cv.width = 128;
    cv.height = 128;
    const ctx = cv.getContext("2d");
    const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0.0, "rgba(255,255,255,1.0)");
    g.addColorStop(0.24, "rgba(255,255,255,0.88)");
    g.addColorStop(0.55, "rgba(255,255,255,0.26)");
    g.addColorStop(1.0, "rgba(255,255,255,0.0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 128, 128);
    cachedGlowTex = new THREE.CanvasTexture(cv);
    return cachedGlowTex;
  }

  // 江南摩天楼高清夜景玻璃幕墙贴图（细密有明有暗的真实城市窗格，告别大白光砖！）
  function makeSkylineFacadeTextures() {
    const w = 512, h = 512;
    const cMap = document.createElement("canvas");
    const cEmi = document.createElement("canvas");
    cMap.width = cEmi.width = w;
    cMap.height = cEmi.height = h;
    const mCtx = cMap.getContext("2d");
    const eCtx = cEmi.getContext("2d");

    mCtx.fillStyle = "#0a111c";
    mCtx.fillRect(0, 0, w, h);
    eCtx.fillStyle = "#000000";
    eCtx.fillRect(0, 0, w, h);

    // 细密幕墙框架线
    mCtx.strokeStyle = "#142033";
    mCtx.lineWidth = 2;
    const cols = 16, rows = 32;
    const cw = w / cols, ch = h / rows;
    let seed = 1337;
    const rand = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

    for (let r = 0; r < rows; r++) {
      const floorLitBias = rand() < 0.22 ? 0.62 : 0.26;
      for (let c = 0; c < cols; c++) {
        const x = c * cw + 3;
        const y = r * ch + 3;
        const ww = cw - 6;
        const wh = ch - 6;
        mCtx.fillStyle = "#0d1726";
        mCtx.fillRect(x, y, ww, wh);
        const p = rand();
        if (p < floorLitBias) {
          const isWarm = rand() < 0.68;
          const bri = 0.45 + rand() * 0.55;
          const col = isWarm
            ? `rgba(${Math.floor(255 * bri)}, ${Math.floor(205 * bri)}, ${Math.floor(125 * bri)}, 1)`
            : `rgba(${Math.floor(150 * bri)}, ${Math.floor(215 * bri)}, ${Math.floor(255 * bri)}, 1)`;
          mCtx.fillStyle = col;
          mCtx.fillRect(x, y, ww, wh);
          eCtx.fillStyle = col;
          eCtx.fillRect(x, y, ww, wh);
        }
      }
    }
    const mapTex = new THREE.CanvasTexture(cMap);
    const emiTex = new THREE.CanvasTexture(cEmi);
    [mapTex, emiTex].forEach((t) => {
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(1.5, 2.5);
      t.colorSpace = THREE.SRGBColorSpace;
    });
    return { mapTex, emiTex };
  }

  // 贫民区潮湿红砖/水泥斑驳立面贴图（告别纯色红墙！）
  function makeSlumWallTexture(isBrick = true) {
    const cv = document.createElement("canvas");
    cv.width = 512;
    cv.height = 512;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = isBrick ? "#2a1614" : "#22262e";
    ctx.fillRect(0, 0, 512, 512);

    let seed = isBrick ? 4201 : 8819;
    const rand = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

    if (isBrick) {
      const bw = 32, bh = 16;
      for (let y = 0; y < 512; y += bh) {
        const off = ((y / bh) % 2) * (bw * 0.5);
        for (let x = -bw; x < 512 + bw; x += bw) {
          const v = 0.72 + rand() * 0.52;
          ctx.fillStyle = `rgb(${Math.floor(66 * v)}, ${Math.floor(33 * v)}, ${Math.floor(28 * v)})`;
          ctx.fillRect(x + off + 1, y + 1, bw - 2, bh - 2);
        }
      }
    } else {
      // 老旧韩国水泥砖缝与混凝土块
      for (let y = 0; y < 512; y += 32) {
        for (let x = 0; x < 512; x += 64) {
          const v = 0.78 + rand() * 0.42;
          ctx.fillStyle = `rgb(${Math.floor(42 * v)}, ${Math.floor(46 * v)}, ${Math.floor(54 * v)})`;
          ctx.fillRect(x + 1, y + 1, 62, 30);
        }
      }
    }

    // 暴雨垂直水渍与烟熏污痕
    for (let i = 0; i < 65; i++) {
      const sx = rand() * 512;
      const sy = rand() * 340;
      const sw = 4 + rand() * 18;
      const sh = 60 + rand() * 220;
      const g = ctx.createLinearGradient(0, sy, 0, sy + sh);
      g.addColorStop(0, "rgba(6,8,12,0.52)");
      g.addColorStop(1, "rgba(6,8,12,0.0)");
      ctx.fillStyle = g;
      ctx.fillRect(sx, sy, sw, sh);
    }

    const tex = new THREE.CanvasTexture(cv);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(2.5, 2.5);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // 猩红母体炭黑生物筋膜+暗红毛细血管贴图（告别红塑料！）
  function makeMonsterFleshTexture() {
    const cv = document.createElement("canvas");
    cv.width = 512;
    cv.height = 512;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = "#0a0508";
    ctx.fillRect(0, 0, 512, 512);

    let seed = 9901;
    const rand = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

    // 炭化生物角质暗纹
    for (let i = 0; i < 160; i++) {
      ctx.strokeStyle = `rgba(${26 + Math.floor(rand() * 22)}, ${8 + Math.floor(rand() * 10)}, ${14 + Math.floor(rand() * 12)}, 0.65)`;
      ctx.lineWidth = 1.5 + rand() * 4;
      ctx.beginPath();
      const x = rand() * 512, y = rand() * 512;
      ctx.moveTo(x, y);
      ctx.bezierCurveTo(x + (rand() - 0.5) * 90, y + rand() * 60, x + (rand() - 0.5) * 90, y + rand() * 120, x + (rand() - 0.5) * 50, y + 140);
      ctx.stroke();
    }
    // 暗红发光熔岩细裂隙
    for (let i = 0; i < 55; i++) {
      ctx.strokeStyle = `rgba(210, 18, 36, ${0.28 + rand() * 0.48})`;
      ctx.lineWidth = 0.8 + rand() * 2.0;
      ctx.beginPath();
      let x = rand() * 512, y = rand() * 512;
      ctx.moveTo(x, y);
      for (let s = 0; s < 5; s++) {
        x += (rand() - 0.5) * 42;
        y += 12 + rand() * 28;
        ctx.lineTo(x, y);
      }
      ctx.stroke();
    }

    const tex = new THREE.CanvasTexture(cv);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(2, 2);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // 富人区黑金卡拉拉大理石舞池地面贴图
  function makeMarbleFloorTexture() {
    const cv = document.createElement("canvas");
    cv.width = 512;
    cv.height = 512;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = "#09080c";
    ctx.fillRect(0, 0, 512, 512);

    let seed = 7711;
    const rand = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

    // 淡金色大理石天然丝纹
    for (let i = 0; i < 42; i++) {
      ctx.strokeStyle = `rgba(218, 174, 92, ${0.07 + rand() * 0.14})`;
      ctx.lineWidth = 0.8 + rand() * 2.2;
      ctx.beginPath();
      let x = rand() * 512, y = 0;
      ctx.moveTo(x, y);
      for (let s = 0; s < 8; s++) {
        x += (rand() - 0.5) * 70;
        y += 64;
        ctx.lineTo(x, y);
      }
      ctx.stroke();
    }
    // 舞池中心双环香槟金镶嵌框线
    ctx.strokeStyle = "rgba(232, 184, 102, 0.36)";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(256, 256, 175, 0, Math.PI * 2);
    ctx.stroke();
    ctx.strokeStyle = "rgba(232, 184, 102, 0.22)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(256, 256, 118, 0, Math.PI * 2);
    ctx.stroke();

    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // 为 Blender create_cube 导出的几何体自动生成精准世界尺度三平面 Box-Projection UV
  function applyBoxUVs(geometry, tileSize = 4.0) {
    if (!geometry || !geometry.attributes || !geometry.attributes.position) return;
    const pos = geometry.attributes.position;
    const norm = geometry.attributes.normal;
    if (!norm) geometry.computeVertexNormals();
    const nAttr = geometry.attributes.normal;
    const uvs = new Float32Array(pos.count * 2);
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      const nx = Math.abs(nAttr.getX(i)), ny = Math.abs(nAttr.getY(i)), nz = Math.abs(nAttr.getZ(i));
      if (ny >= nx && ny >= nz) {
        uvs[i * 2] = x / tileSize;
        uvs[i * 2 + 1] = z / tileSize;
      } else if (nx >= ny && nx >= nz) {
        uvs[i * 2] = z / tileSize;
        uvs[i * 2 + 1] = y / tileSize;
      } else {
        uvs[i * 2] = x / tileSize;
        uvs[i * 2 + 1] = y / tileSize;
      }
    }
    geometry.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
    geometry.attributes.uv.needsUpdate = true;
  }

  // 贫民区潮湿柏油积水路面贴图
  function makeWetAsphaltTexture() {
    const cv = document.createElement("canvas");
    cv.width = 512;
    cv.height = 512;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = "#10141c";
    ctx.fillRect(0, 0, 512, 512);

    let seed = 3141;
    const rand = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

    for (let i = 0; i < 1800; i++) {
      const g = 18 + Math.floor(rand() * 26);
      ctx.fillStyle = `rgba(${g}, ${g + 4}, ${g + 10}, 0.32)`;
      ctx.fillRect(rand() * 512, rand() * 512, 2 + rand() * 4, 2 + rand() * 4);
    }
    // 雨水深色反光积水洼
    for (let i = 0; i < 18; i++) {
      const rx = rand() * 512, ry = rand() * 512, rr = 24 + rand() * 56;
      const g = ctx.createRadialGradient(rx, ry, 2, rx, ry, rr);
      g.addColorStop(0, "rgba(70, 120, 175, 0.20)");
      g.addColorStop(1, "rgba(10, 14, 22, 0.0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(rx, ry, rr, 0, Math.PI * 2);
      ctx.fill();
    }
    const tex = new THREE.CanvasTexture(cv);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(6, 5);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // ==========================================================================
  // 3. PMREM 环境反射与三区强力电影布光
  // ==========================================================================
  function buildEnvironment() {
    const pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    const env = new THREE.Scene();
    env.background = new THREE.Color(0x060912);

    const addPanel = (hex, w, h, pos) => {
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(w, h),
        new THREE.MeshBasicMaterial({ color: hex, side: THREE.DoubleSide })
      );
      m.position.set(pos[0], pos[1], pos[2]);
      m.lookAt(0, 0, 0);
      env.add(m);
    };
    addPanel(0x6ec6ff, 18, 12, [-14, 16, 4]);   // 左上冷蓝细胞反射源
    addPanel(0xff2040, 16, 12, [-4, 10, 10]);   // 中央猩红巨兽反射源
    addPanel(0xffcf78, 22, 12, [18, 18, -28]);  // 右上富人区暖金反射源
    addPanel(0xff6b28, 16, 8,  [12, 3,  8]);    // 右下贫民区余烬反射源

    scene.environment = pmrem.fromScene(env, 0.04).texture;
    pmrem.dispose();
  }

  function setupLighting() {
    // 1. 整体冷夜微光基调（绝不死黑）
    const hemi = new THREE.HemisphereLight(0x3a5c88, 0x160a0d, 0.85);
    scene.add(hemi);

    // 2. 左后冰蓝细胞辉光主灯（照亮巨兽后背与肩部冰蓝轮廓！）
    const cellBlueLight = new THREE.PointLight(0x68c4ff, 48, 36, 1.45);
    cellBlueLight.position.set(-9.5, 17.5, -3.5);
    scene.add(cellBlueLight);

    // 3. 猩红母体巨兽内燃轮廓光
    monsterRimLight = new THREE.PointLight(0xff1e3c, 60, 28, 1.35);
    monsterRimLight.position.set(-2.2, 12.0, 4.5);
    scene.add(monsterRimLight);

    // 4. 贫民区断桥撕裂冲击动态火光（随怪物撕裂爆发闪烁！）
    strikeLight = new THREE.PointLight(0xff381c, 32, 24, 1.4);
    strikeLight.position.set(5.8, 4.2, 5.8);
    scene.add(strikeLight);

    // 5. 贫民区街巷余烬火光 & S2A 便利店冷白强光
    slumFireLightA = new THREE.PointLight(0xff621e, 26, 22, 1.5);
    slumFireLightA.position.set(7.6, 2.2, 11.2);
    scene.add(slumFireLightA);

    slumFireLightB = new THREE.PointLight(0xff5518, 22, 20, 1.5);
    slumFireLightB.position.set(14.5, 2.4, 12.2);
    scene.add(slumFireLightB);

    const storeNeon = new THREE.PointLight(0x9ee6ff, 44, 24, 1.35);
    storeNeon.position.set(15.6, 3.6, 4.8);
    scene.add(storeNeon);

    const baiWinLight = new THREE.PointLight(0x46b8ff, 18, 15, 1.5);
    baiWinLight.position.set(6.4, 4.4, 3.2);
    scene.add(baiWinLight);

    // 6. 富人区山顶庄园 & 黑金双旋楼梯宴会大厅 2700K 极奢华暖金照明（克制光强，显黑金层次不糊白！）
    ballroomWarmLight = new THREE.PointLight(0xffc974, 72, 42, 1.32);
    ballroomWarmLight.position.set(18.5, 20.0, -38.0);
    scene.add(ballroomWarmLight);

    ballroomPartyLight = new THREE.PointLight(0xffa458, 46, 32, 1.38);
    ballroomPartyLight.position.set(18.5, 15.0, -36.5);
    scene.add(ballroomPartyLight);

    const manorGateLight = new THREE.PointLight(0xffc970, 38, 30, 1.40);
    manorGateLight.position.set(18.5, 15.2, -24.5);
    scene.add(manorGateLight);

    const skylineGlow = new THREE.DirectionalLight(0xffd28a, 0.65);
    skylineGlow.position.set(32, 38, -48);
    scene.add(skylineGlow);
  }

  // ==========================================================================
  // 4. 电影级 3D 动态粒子：暴雨 / 余烬 / 撕裂碎石火花冲击波 / 富人区礼花与香槟金粉
  // ==========================================================================
  function initParticleSystems() {
    // (A) 3D 暴雨雨丝（覆盖总览与贫民区，避开富人区玻璃大厅内部）
    const rainCount = 1300;
    const rainPos = new Float32Array(rainCount * 6);
    for (let i = 0; i < rainCount; i++) {
      const rx = -18 + Math.random() * 48;
      const ry = Math.random() * 28;
      const rz = -16 + Math.random() * 42;
      const len = 0.55 + Math.random() * 0.65;
      rainPos[i * 6 + 0] = rx;
      rainPos[i * 6 + 1] = ry;
      rainPos[i * 6 + 2] = rz;
      rainPos[i * 6 + 3] = rx - 0.14;
      rainPos[i * 6 + 4] = ry - len;
      rainPos[i * 6 + 5] = rz + 0.08;
    }
    const rainGeo = new THREE.BufferGeometry();
    rainGeo.setAttribute("position", new THREE.BufferAttribute(rainPos, 3));
    rainPoints = new THREE.LineSegments(
      rainGeo,
      new THREE.LineBasicMaterial({ color: 0x8cc8ff, transparent: true, opacity: 0.24 })
    );
    scene.add(rainPoints);

    const glowSprite = makeGlowSpriteTexture();

    // (B) 贫民区上升燃烧余烬火星（柔光圆形星芒粒子！）
    const embCount = 260;
    const embPos = new Float32Array(embCount * 3);
    const embCol = new Float32Array(embCount * 3);
    for (let i = 0; i < embCount; i++) {
      embPos[i * 3 + 0] = -2 + Math.random() * 26;
      embPos[i * 3 + 1] = 0.2 + Math.random() * 14;
      embPos[i * 3 + 2] = -6 + Math.random() * 22;
      const hot = Math.random();
      embCol[i * 3 + 0] = 1.45;
      embCol[i * 3 + 1] = 0.24 + hot * 0.56;
      embCol[i * 3 + 2] = 0.08;
    }
    const embGeo = new THREE.BufferGeometry();
    embGeo.setAttribute("position", new THREE.BufferAttribute(embPos, 3));
    embGeo.setAttribute("color", new THREE.BufferAttribute(embCol, 3));
    emberPoints = new THREE.Points(
      embGeo,
      new THREE.PointsMaterial({
        size: 0.42,
        map: glowSprite,
        vertexColors: true,
        transparent: true,
        opacity: 0.90,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      })
    );
    scene.add(emberPoints);

    // (C) 富人区大厅漂浮香槟金粉粒子（柔光星尘，载歌载舞奢华氛围！）
    const chCount = 220;
    const chPos = new Float32Array(chCount * 3);
    for (let i = 0; i < chCount; i++) {
      chPos[i * 3 + 0] = 18.5 + (Math.random() - 0.5) * 19;
      chPos[i * 3 + 1] = 11.8 + Math.random() * 10.6;
      chPos[i * 3 + 2] = -36.5 + (Math.random() - 0.5) * 16;
    }
    const chGeo = new THREE.BufferGeometry();
    chGeo.setAttribute("position", new THREE.BufferAttribute(chPos, 3));
    champagnePoints = new THREE.Points(
      chGeo,
      new THREE.PointsMaterial({
        color: 0xffdf94,
        size: 0.28,
        map: glowSprite,
        transparent: true,
        opacity: 0.80,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      })
    );
    scene.add(champagnePoints);

    // (D) 怪物撕裂贫民区高架桥：3D 飞溅混凝土碎石 InstancedMesh + 180 粒爆裂火星 + 猩红冲击波环！
    const debCount = 52;
    const debGeo = new THREE.DodecahedronGeometry(0.26, 0);
    const debMat = new THREE.MeshStandardMaterial({
      color: 0x26282e,
      roughness: 0.85,
      emissive: 0xff2810,
      emissiveIntensity: 0.45
    });
    debrisMesh = new THREE.InstancedMesh(debGeo, debMat, debCount);
    debrisMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    const dummy = new THREE.Object3D();
    for (let i = 0; i < debCount; i++) {
      debrisData.push({
        pos: new THREE.Vector3(6.2, -5, 5.8),
        vel: new THREE.Vector3(),
        rot: new THREE.Euler(),
        rvel: new THREE.Vector3(),
        scale: 0.4 + Math.random() * 1.15,
        life: 0
      });
      dummy.position.set(0, -100, 0);
      dummy.updateMatrix();
      debrisMesh.setMatrixAt(i, dummy.matrix);
    }
    scene.add(debrisMesh);

    const bCount = 180;
    const bPos = new Float32Array(bCount * 3);
    const bCol = new Float32Array(bCount * 3);
    for (let i = 0; i < bCount; i++) {
      bPos[i * 3 + 1] = -100;
      const isCrimson = Math.random() < 0.45;
      bCol[i * 3 + 0] = isCrimson ? 2.2 : 2.0;
      bCol[i * 3 + 1] = isCrimson ? 0.18 : 0.72;
      bCol[i * 3 + 2] = isCrimson ? 0.28 : 0.15;
      burstData.push({ vel: new THREE.Vector3(), life: 0 });
    }
    const bGeo = new THREE.BufferGeometry();
    bGeo.setAttribute("position", new THREE.BufferAttribute(bPos, 3));
    bGeo.setAttribute("color", new THREE.BufferAttribute(bCol, 3));
    burstPoints = new THREE.Points(
      bGeo,
      new THREE.PointsMaterial({
        size: 0.64,
        map: glowSprite,
        vertexColors: true,
        transparent: true,
        opacity: 0.95,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      })
    );
    scene.add(burstPoints);

    // 猩红撕裂冲击波圆环
    const ringGeo = new THREE.RingGeometry(0.4, 1.05, 42);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xff223c,
      transparent: true,
      opacity: 0.0,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    });
    shockwaveMesh = new THREE.Mesh(ringGeo, ringMat);
    shockwaveMesh.rotation.x = -Math.PI * 0.42;
    shockwaveMesh.position.set(6.8, 3.8, 5.4);
    scene.add(shockwaveMesh);

    // (E) 大后方富人区高空庆典多色礼花系统（6 组圆润星芒错峰绽放！）
    const fwCount = 360;
    const fwPos = new Float32Array(fwCount * 3);
    const fwCol = new Float32Array(fwCount * 3);
    const centers = [
      new THREE.Vector3(12.5, 29.0, -48.0),
      new THREE.Vector3(24.5, 32.5, -52.0),
      new THREE.Vector3(33.5, 27.5, -45.0),
      new THREE.Vector3(18.5, 34.0, -56.0),
      new THREE.Vector3( 7.5, 26.5, -46.0),
      new THREE.Vector3(29.0, 31.0, -54.0)
    ];
    const palettes = [
      [2.0, 1.52, 0.55], // 香槟金
      [2.0, 0.85, 1.05], // 玫瑰金
      [1.3, 1.85, 2.30], // 冰钻白
      [2.1, 1.25, 0.45]  // 琥珀焰
    ];
    for (let i = 0; i < fwCount; i++) {
      const grp = i % 6;
      const th = Math.random() * Math.PI * 2;
      const ph = Math.acos(2 * Math.random() - 1);
      const spd = 2.8 + Math.random() * 5.2;
      const dir = new THREE.Vector3(
        Math.sin(ph) * Math.cos(th) * spd,
        Math.cos(ph) * spd,
        Math.sin(ph) * Math.sin(th) * spd
      );
      fireworkData.push({
        origin: centers[grp],
        dir,
        phase: grp * 0.72
      });
      const palette = palettes[grp % palettes.length];
      fwCol[i * 3 + 0] = palette[0];
      fwCol[i * 3 + 1] = palette[1];
      fwCol[i * 3 + 2] = palette[2];
    }
    const fwGeo = new THREE.BufferGeometry();
    fwGeo.setAttribute("position", new THREE.BufferAttribute(fwPos, 3));
    fwGeo.setAttribute("color", new THREE.BufferAttribute(fwCol, 3));
    fireworkPoints = new THREE.Points(
      fwGeo,
      new THREE.PointsMaterial({
        size: 0.92,
        map: glowSprite,
        vertexColors: true,
        transparent: true,
        opacity: 0.96,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      })
    );
    scene.add(fireworkPoints);
  }

  function triggerMonsterTearBurst() {
    // 撞击点位于新断桥爪痕中心：Three.js (6.8, 3.7, 5.4)
    const origin = new THREE.Vector3(6.8, 3.7, 5.4);
    for (let i = 0; i < debrisData.length; i++) {
      const d = debrisData[i];
      d.pos.copy(origin).add(new THREE.Vector3((Math.random() - 0.5) * 2.2, (Math.random() - 0.3) * 0.8, (Math.random() - 0.5) * 2.0));
      d.vel.set((Math.random() - 0.3) * 8.5, 4.5 + Math.random() * 8.5, (Math.random() - 0.4) * 7.5);
      d.rot.set(Math.random() * 6, Math.random() * 6, Math.random() * 6);
      d.rvel.set((Math.random() - 0.5) * 9, (Math.random() - 0.5) * 9, (Math.random() - 0.5) * 9);
      d.life = 1.6 + Math.random() * 1.1;
    }
    const posArr = burstPoints.geometry.attributes.position.array;
    for (let i = 0; i < burstData.length; i++) {
      const b = burstData[i];
      posArr[i * 3 + 0] = origin.x + (Math.random() - 0.5) * 1.8;
      posArr[i * 3 + 1] = origin.y + (Math.random() - 0.2) * 0.8;
      posArr[i * 3 + 2] = origin.z + (Math.random() - 0.5) * 1.8;
      b.vel.set((Math.random() - 0.35) * 13.0, 3.5 + Math.random() * 11.0, (Math.random() - 0.4) * 11.0);
      b.life = 0.85 + Math.random() * 0.85;
    }
    burstPoints.geometry.attributes.position.needsUpdate = true;

    if (currentZone === "overview" || currentZone === "slum" || currentZone === "monster") {
      cameraShake = currentZone === "slum" ? 0.26 : 0.16;
    }
    if (typeof callbacks.onMonsterTear === "function") {
      callbacks.onMonsterTear();
    }
  }

  // ==========================================================================
  // 5. GLB 加载、材质着色器升级与可动骨骼绑定
  // ==========================================================================
  function bindLoadedWorld(gltfScene) {
    worldRoot = gltfScene;
    scene.add(worldRoot);

    const cellShader = createIceCellShader();
    const tendrilShader = createBioTendrilShader();
    const hanShader = createHanRiverShader();
    const searchBeamShader = createVolumetricBeamShader(0xffd27a, 0.16);
    const partyBeamShader = createVolumetricBeamShader(0xffb866, 0.20);
    const s2aTex = makeS2ASignTexture();
    const skylineTex = makeSkylineFacadeTextures();
    const brickTex = makeSlumWallTexture(true);
    const concreteTex = makeSlumWallTexture(false);
    const monsterFleshTex = makeMonsterFleshTexture();
    const marbleFloorTex = makeMarbleFloorTexture();
    const wetAsphaltTex = makeWetAsphaltTexture();

    worldRoot.traverse((node) => {
      const nm = node.name || "";

      // 绑定动画枢轴
      if (nm.startsWith("Cell_RBC_")) {
        rbcCells.push({
          obj: node,
          basePos: node.position.clone(),
          baseRot: node.rotation.clone(),
          phase: rbcCells.length * 1.37
        });
      }
      if (nm === "Monster_Spine_Pivot") monsterSpine = node;
      if (nm === "Monster_Head_Pivot") monsterHead = node;
      if (nm === "Monster_ArmR_Pivot") monsterArmR = node;
      if (nm === "Monster_ForearmR_Pivot") monsterForearmR = node;
      if (nm === "Monster_ClawR_Pivot") monsterClawR = node;
      if (nm === "Monster_ArmL_Pivot") monsterArmL = node;

      if (nm.startsWith("Monster_Tentacle_")) {
        monsterTentacles.push({
          obj: node,
          baseRot: node.rotation.clone(),
          phase: monsterTentacles.length * 0.71,
          speed: 2.1 + (monsterTentacles.length % 5) * 0.38
        });
      }

      if (/^Slum_Zombie_0\d$/.test(nm)) {
        const zEntry = {
          root: node,
          basePos: node.position.clone(),
          baseYaw: node.rotation.y,
          torso: null,
          head: null,
          phase: slumZombies.length * 2.15
        };
        node.traverse((c) => {
          if (c.name.endsWith("_TorsoPivot")) zEntry.torso = c;
          if (c.name.endsWith("_HeadPivot")) zEntry.head = c;
        });
        slumZombies.push(zEntry);
      }

      if (/^Rich_Couple_0\d$/.test(nm)) {
        richCouples.push({
          obj: node,
          basePos: node.position.clone(),
          baseYaw: node.rotation.y,
          phase: richCouples.length * 0.92,
          radius: 0.42 + (richCouples.length % 3) * 0.22,
          dir: richCouples.length % 2 === 0 ? 1 : -1
        });
      }

      if (/^Rich_Searchlight_0\d$/.test(nm)) {
        richSearchlights.push({
          obj: node,
          baseRot: node.rotation.clone(),
          phase: richSearchlights.length * 1.55
        });
      }

      if (/^Rich_PartyBeam_0\d$/.test(nm)) {
        richPartyBeams.push({
          obj: node,
          phase: richPartyBeams.length * 2.1
        });
      }

      if (nm === "Rich_Chandelier_Left") richChandelierL = node;
      if (nm === "Rich_Chandelier_Right") richChandelierR = node;

      // Mesh 材质升级 & 点击区域收集
      if (node.isMesh) {
        if (nm.startsWith("Cell_RBC_")) {
          node.material = cellShader;
        } else if (nm === "Cell_BioElectric_Tendrils") {
          node.material = tendrilShader;
        } else if (nm === "Han_River_Water") {
          node.material = hanShader;
        } else if (nm.includes("Searchlight") && nm.endsWith("_Cone")) {
          node.material = searchBeamShader;
        } else if (nm.includes("PartyBeam") && nm.endsWith("_Cone")) {
          node.material = partyBeamShader;
        } else if (nm === "Slum_Store_S2A_Sign") {
          // 为 S2A 便利店横招套用标准发光底盒 + 正面自带精确 UV 的高清韩文霓虹灯箱面板！
          node.material = new THREE.MeshStandardMaterial({
            color: 0x0b203f,
            roughness: 0.3,
            metalness: 0.4,
            emissive: 0x0c3466,
            emissiveIntensity: 0.55
          });
          const signPlane = new THREE.Mesh(
            new THREE.PlaneGeometry(6.18, 0.86),
            new THREE.MeshBasicMaterial({ map: s2aTex, toneMapped: true })
          );
          // 便利店横招位于 Blender (15.6, -5.08, 3.45) -> Three.js (15.6, 3.45, 5.08)，朝向 +Z 面对相机！
          signPlane.position.set(15.6, 3.45, 5.22);
          worldRoot.add(signPlane);
        } else if (nm === "Slum_Store_S2A_Interior") {
          node.material = new THREE.MeshStandardMaterial({
            color: 0xb6dcff,
            emissive: 0x6cb8ff,
            emissiveIntensity: 0.58,
            roughness: 0.35
          });
        } else if (nm === "Rich_Ballroom_Glass") {
          node.material = new THREE.MeshPhysicalMaterial({
            color: 0xbadcff,
            transparent: true,
            opacity: 0.08,
            roughness: 0.04,
            metalness: 0.12,
            depthWrite: false
          });
        } else if (node.material && node.material.isMeshStandardMaterial) {
          node.material = node.material.clone();
          node.material.envMapIntensity = 1.35;

          // 江南摩天楼群：自动生成三平面 Box UV + 高清细密夜景窗格幕墙贴图！
          if (nm === "Rich_Skyline_Towers") {
            applyBoxUVs(node.geometry, 14.0);
            node.material.map = skylineTex.mapTex;
            node.material.emissive = new THREE.Color(0xffffff);
            node.material.emissiveMap = skylineTex.emiTex;
            node.material.emissiveIntensity = 0.72;
            node.material.roughness = 0.24;
            node.material.metalness = 0.62;
          }
          // 贫民区潮湿红砖/老居民楼/断桥：自动补全 Box UV 呈现斑驳雨水砖石肌理！
          if (nm === "Slum_Brick_Shacks") {
            applyBoxUVs(node.geometry, 5.5);
            node.material.map = brickTex;
            node.material.roughness = 0.88;
            node.material.color.setHex(0xffffff);
          }
          if (nm === "Slum_Apt_Bai" || nm === "Slum_Store_S2A_Shell" || nm === "Slum_Overpass_Broken") {
            applyBoxUVs(node.geometry, 6.0);
            node.material.map = concreteTex;
            node.material.roughness = 0.82;
            node.material.color.setHex(0xd8dde6);
          }
          if (nm === "Slum_Ground_WetAsphalt") {
            applyBoxUVs(node.geometry, 12.0);
            node.material.map = wetAsphaltTex;
            node.material.roughness = 0.15;
            node.material.metalness = 0.20;
            node.material.color.setHex(0xffffff);
          }
          // 猩红母体炭黑角质躯壳：自动补全 UV + 暗红微裂纹筋膜肌理（彻底告别红塑料！）
          if (nm === "Monster_Torso_Flesh" || nm === "Monster_LowerBody" || nm === "Monster_Skull_Dark" ||
              nm === "Monster_UpperArmR" || nm === "Monster_ForearmR" || nm === "Monster_ArmL") {
            applyBoxUVs(node.geometry, 4.5);
            node.material.map = monsterFleshTex;
            node.material.emissiveMap = monsterFleshTex;
            node.material.emissive = new THREE.Color(0xff1428);
            node.material.emissiveIntensity = 0.48;
            node.material.roughness = 0.44;
            node.material.metalness = 0.14;
            node.material.color.setHex(0xffffff);
          }
          if (nm.includes("Vein") || nm.startsWith("Monster_Tentacle_") || nm.includes("Claw") || nm === "Slum_TearSite_Scars") {
            node.material.emissiveIntensity = nm.startsWith("Monster_Tentacle_") ? 1.85 : 2.55;
            monsterVeinMats.push(node.material);
          }
          if (nm === "Rich_Ballroom_Floor") {
            applyBoxUVs(node.geometry, 22.0);
            node.material.map = marbleFloorTex;
            node.material.roughness = 0.08;
            node.material.metalness = 0.28;
            node.material.envMapIntensity = 2.0;
            node.material.color.setHex(0xffffff);
          }
          if (nm.includes("Emblem") || nm === "Rich_Ballroom_GoldTrim") {
            node.material.metalness = 0.96;
            node.material.roughness = 0.18;
            node.material.envMapIntensity = 2.2;
          }
          node.material.needsUpdate = true;
        }

        // 射线点击穿梭热区归类
        if (nm.startsWith("Slum_")) slumPickMeshes.push(node);
        else if (nm.startsWith("Rich_")) richPickMeshes.push(node);
        else if (nm.startsWith("Monster_") || nm.startsWith("Cell_")) monsterPickMeshes.push(node);
      }
    });
  }

  // ==========================================================================
  // 6. 一键丝滑 3D 空间穿梭相机轨道
  // ==========================================================================
  function flyToZone(zoneId, durationSec = 2.35) {
    const cfgZones = (window.YUJIN_WORLD_CONFIG && window.YUJIN_WORLD_CONFIG.zones) || {};
    const dest = cfgZones[zoneId];
    if (!dest) return;

    const endPos = new THREE.Vector3(...dest.camPos);
    const endTarget = new THREE.Vector3(...dest.camTarget);
    const startPos = camPos.clone();
    const startTarget = camTarget.clone();

    // 针对不同空间穿梭设计电影级一镜到底弧线中继点！
    const posPts = [startPos];
    const tgtPts = [startTarget];

    if (currentZone === "overview" && zoneId === "slum") {
      // 从总览俯冲掠过巨兽利爪与断裂高架桥缺口，沿着无障碍主街滑入暴雨贫民区！
      posPts.push(new THREE.Vector3(7.4, 8.0, 20.5));
      posPts.push(new THREE.Vector3(11.6, 4.0, 17.0));
      tgtPts.push(new THREE.Vector3(9.5, 4.2, 5.2));
      tgtPts.push(new THREE.Vector3(11.4, 3.0, 2.8));
    } else if ((currentZone === "overview" || currentZone === "slum") && zoneId === "rich") {
      // 跨过汉江拉升攀高，穿过敞开的黑金门生铁艺大门，丝滑滑入无柱双旋楼梯晚宴大厅！
      posPts.push(new THREE.Vector3(13.2, 16.5, -2.0));
      posPts.push(new THREE.Vector3(18.5, 15.0, -18.0));
      tgtPts.push(new THREE.Vector3(18.5, 15.4, -33.0));
      tgtPts.push(new THREE.Vector3(18.5, 15.8, -42.5));
    } else if ((currentZone === "rich" || currentZone === "rich_window") && zoneId === "slum") {
      // 从富人区露台俯冲跨江直降贫民区主大道！
      posPts.push(new THREE.Vector3(18.5, 16.0, -14.0));
      posPts.push(new THREE.Vector3(14.0, 8.5, 6.5));
      tgtPts.push(new THREE.Vector3(11.8, 5.0, 4.5));
      tgtPts.push(new THREE.Vector3(11.4, 2.8, 2.2));
    } else {
      const midPos = startPos.clone().lerp(endPos, 0.5);
      midPos.y += 1.6;
      posPts.push(midPos);
      tgtPts.push(startTarget.clone().lerp(endTarget, 0.5));
    }

    posPts.push(endPos);
    tgtPts.push(endTarget);

    targetOrbitYaw = 0;
    targetOrbitPitch = 0;
    orbitYaw = 0;
    orbitPitch = 0;

    flight = {
      curvePos: new THREE.CatmullRomCurve3(posPts, false, "centripetal"),
      curveTarget: new THREE.CatmullRomCurve3(tgtPts, false, "centripetal"),
      startFov: camFov,
      endFov: dest.fov || 48,
      startTime: performance.now() * 0.001,
      duration: durationSec,
      targetZone: zoneId
    };

    currentZone = zoneId;
    if (typeof callbacks.onZoneChange === "function") {
      callbacks.onZoneChange(zoneId);
    }
  }

  // ==========================================================================
  // 7. 每帧实时更新：怪物撕裂 / 细胞浮游 / 富人区载歌载舞 / 贫民区游荡尸 / 粒子
  // ==========================================================================
  const tmpDummy = new THREE.Object3D();
  const tmpVec = new THREE.Vector3();
  const tmpRight = new THREE.Vector3();
  const tmpUp = new THREE.Vector3(0, 1, 0);
  const tmpFwd = new THREE.Vector3();
  let lastFrameTime = 0;

  function updateAnimations(nowSec, dt) {
    shaderUniforms.uTime.value = nowSec;
    const heartbeat = Math.pow(0.5 + 0.5 * Math.sin(nowSec * 2.8), 2.0);
    shaderUniforms.uPulse.value = heartbeat;

    // 1. 巨型双凹红细胞缓慢失重浮游自转
    for (let i = 0; i < rbcCells.length; i++) {
      const c = rbcCells[i];
      c.obj.position.y = c.basePos.y + Math.sin(nowSec * 0.85 + c.phase) * 0.55;
      c.obj.position.x = c.basePos.x + Math.cos(nowSec * 0.62 + c.phase) * 0.32;
      c.obj.rotation.y = c.baseRot.y + nowSec * 0.16 * (i % 2 === 0 ? 1 : -1);
      c.obj.rotation.z = c.baseRot.z + Math.sin(nowSec * 0.5 + c.phase) * 0.12;
    }

    // 2. 猩红母体巨兽 4.2 秒活灵活现「撕裂贫民区」动态周期！
    const CYCLE = 4.2;
    const cycIdx = Math.floor(nowSec / CYCLE);
    const phase = (nowSec % CYCLE) / CYCLE; // 0..1

    // 蓄力(0..0.36) -> 暴烈猛砸撕裂(0.36..0.46) -> 抓扯回拉(0.46..0.72) -> 咆哮呼吸(0.72..1.0)
    let raiseAmt = 0;
    let slamAmt = 0;
    let rakeAmt = 0;
    let strikeFlash = 0;

    if (phase < 0.36) {
      const t = phase / 0.36;
      raiseAmt = Math.sin(t * Math.PI * 0.5);
    } else if (phase < 0.46) {
      const t = (phase - 0.36) / 0.10;
      const ease = t * t * (3 - 2 * t);
      raiseAmt = 1.0 - ease;
      slamAmt = ease;
      if (phase >= 0.41 && cycIdx !== lastStrikeCycle) {
        lastStrikeCycle = cycIdx;
        triggerMonsterTearBurst();
      }
    } else if (phase < 0.72) {
      const t = (phase - 0.46) / 0.26;
      slamAmt = 1.0 - t * 0.72;
      rakeAmt = Math.sin(t * Math.PI);
      strikeFlash = Math.max(0, 1.0 - t * 2.2);
    } else {
      const t = (phase - 0.72) / 0.28;
      slamAmt = 0.28 * (1.0 - t);
    }

    shaderUniforms.uStrike.value = strikeFlash;

    if (monsterSpine) {
      const breath = Math.sin(nowSec * 2.1) * 0.045;
      monsterSpine.rotation.x = breath - raiseAmt * 0.16 + slamAmt * 0.24;
      monsterSpine.rotation.y = -0.05 + raiseAmt * 0.14 - slamAmt * 0.22 + rakeAmt * 0.12;
      monsterSpine.rotation.z = Math.sin(nowSec * 1.1) * 0.03;
    }
    if (monsterHead) {
      monsterHead.rotation.x = 0.20 - raiseAmt * 0.24 + slamAmt * 0.26 + Math.sin(nowSec * 1.9) * 0.05;
      monsterHead.rotation.y = 0.22 + mouseTiltX * 0.18 + Math.sin(nowSec * 1.15) * 0.08;
    }
    if (monsterArmR) {
      // Three.js 中 X/Z 轴控制巨臂蓄力弯肘抬起 -> 猛砸向右下贫民区高架桥并横向撕扯！（克制幅度保持威猛构图不出框）
      monsterArmR.rotation.z = raiseAmt * 0.36 - slamAmt * 0.34;
      monsterArmR.rotation.x = -raiseAmt * 0.32 + slamAmt * 0.30;
      monsterArmR.rotation.y = -raiseAmt * 0.20 + rakeAmt * 0.38;
    }
    if (monsterForearmR) {
      monsterForearmR.rotation.z = raiseAmt * 0.48 - slamAmt * 0.26;
      monsterForearmR.rotation.x = -raiseAmt * 0.38 + slamAmt * 0.24;
    }
    if (monsterClawR) {
      monsterClawR.rotation.x = -raiseAmt * 0.45 + slamAmt * 0.55 + rakeAmt * 0.30;
    }
    if (monsterArmL) {
      monsterArmL.rotation.x = Math.sin(nowSec * 1.55) * 0.14 + slamAmt * 0.16;
      monsterArmL.rotation.z = Math.cos(nowSec * 1.2) * 0.08 - raiseAmt * 0.12;
    }

    // 18 根珊瑚猩红触须独立波浪狂舞
    for (let i = 0; i < monsterTentacles.length; i++) {
      const t = monsterTentacles[i];
      const amp = 0.16 + strikeFlash * 0.16;
      t.obj.rotation.x = t.baseRot.x + Math.sin(nowSec * t.speed + t.phase) * amp;
      t.obj.rotation.z = t.baseRot.z + Math.cos(nowSec * (t.speed * 0.85) + t.phase * 1.3) * amp;
    }

    // 怪物猩红血管熔岩脉冲呼吸（克制不过曝，显出暗红骨肉层次！）
    const veinIntensity = 1.9 + heartbeat * 1.15 + strikeFlash * 2.4;
    for (let i = 0; i < monsterVeinMats.length; i++) {
      monsterVeinMats[i].emissiveIntensity = veinIntensity;
    }
    if (monsterRimLight) {
      monsterRimLight.intensity = 42 + heartbeat * 18 + strikeFlash * 36;
    }
    if (strikeLight) {
      strikeLight.intensity = 20 + Math.sin(nowSec * 14.0) * 5 + strikeFlash * 72;
    }
    // 按空间动态调节 Bloom 强度：富人区精细透亮不泛白，母体区更具张力
    if (matComposite) {
      const targetBloom = currentZone === "rich" ? 0.44 : (currentZone === "rich_window" ? 0.48 : (currentZone === "monster" ? 0.66 : 0.56));
      matComposite.uniforms.uBloomStrength.value += (targetBloom - matComposite.uniforms.uBloomStrength.value) * Math.min(1, dt * 4.0);
    }

    // 冲击波扩散动画
    if (shockwaveMesh) {
      if (phase >= 0.41 && phase < 0.68) {
        const st = (phase - 0.41) / 0.27;
        const sc = 0.6 + st * 7.8;
        shockwaveMesh.scale.set(sc, sc, 1);
        shockwaveMesh.material.opacity = (1.0 - st) * 0.78;
      } else {
        shockwaveMesh.material.opacity = 0.0;
      }
    }

    // 3. 贫民区 3 只 3D 游荡尸抽搐徘徊动画
    for (let i = 0; i < slumZombies.length; i++) {
      const z = slumZombies[i];
      const walk = Math.sin(nowSec * 1.35 + z.phase);
      z.root.position.x = z.basePos.x + Math.sin(nowSec * 0.48 + z.phase) * 0.65;
      z.root.position.z = z.basePos.z + Math.cos(nowSec * 0.42 + z.phase) * 0.55;
      z.root.rotation.y = z.baseYaw + Math.sin(nowSec * 0.55 + z.phase) * 0.35;
      if (z.torso) {
        z.torso.rotation.x = 0.26 + walk * 0.09;
        z.torso.rotation.z = Math.sin(nowSec * 2.1 + z.phase) * 0.08;
      }
      if (z.head) {
        // 诡异神经质抽搐甩头
        const twitch = Math.pow(Math.max(0, Math.sin(nowSec * 6.8 + z.phase * 3.0)), 6.0);
        z.head.rotation.z = Math.sin(nowSec * 2.4 + z.phase) * 0.14 + twitch * 0.32;
        z.head.rotation.y = Math.cos(nowSec * 1.8 + z.phase) * 0.22;
      }
    }

    // 贫民区余烬火光闪烁
    if (slumFireLightA) slumFireLightA.intensity = 22 + Math.sin(nowSec * 11.3) * 6 + Math.cos(nowSec * 19.1) * 4;
    if (slumFireLightB) slumFireLightB.intensity = 20 + Math.cos(nowSec * 13.7) * 6;

    // 4. 大后方富人区：载歌载舞动态！（16 位舞者华尔兹 + 探照灯扫射 + 吊灯脉动 + 高空礼花！）
    const waltzBeat = Math.sin(nowSec * 3.2);
    for (let i = 0; i < richCouples.length; i++) {
      const cp = richCouples[i];
      const ang = nowSec * 0.72 * cp.dir + cp.phase;
      cp.obj.position.x = cp.basePos.x + Math.cos(ang) * cp.radius;
      cp.obj.position.z = cp.basePos.z + Math.sin(ang) * cp.radius * 0.85;
      cp.obj.position.y = cp.basePos.y + Math.abs(Math.sin(nowSec * 3.2 + cp.phase)) * 0.065;
      cp.obj.rotation.y = cp.baseYaw + nowSec * 0.95 * cp.dir;
    }

    for (let i = 0; i < richSearchlights.length; i++) {
      const sl = richSearchlights[i];
      sl.obj.rotation.z = sl.baseRot.z + Math.sin(nowSec * 0.65 + sl.phase) * 0.48;
      sl.obj.rotation.x = sl.baseRot.x + Math.cos(nowSec * 0.52 + sl.phase) * 0.32;
    }

    for (let i = 0; i < richPartyBeams.length; i++) {
      const pb = richPartyBeams[i];
      pb.obj.rotation.z = Math.sin(nowSec * 0.95 + pb.phase) * 0.38;
      pb.obj.rotation.x = Math.cos(nowSec * 0.78 + pb.phase) * 0.28;
    }

    if (ballroomPartyLight) {
      ballroomPartyLight.position.x = 18.5 + Math.sin(nowSec * 1.1) * 5.2;
      ballroomPartyLight.position.z = -36.5 + Math.cos(nowSec * 1.1) * 4.2;
      ballroomPartyLight.intensity = 44 + waltzBeat * 10;
    }
    if (richChandelierL && richChandelierL.material) {
      richChandelierL.material.emissiveIntensity = 1.65 + waltzBeat * 0.35;
    }
    if (richChandelierR && richChandelierR.material) {
      richChandelierR.material.emissiveIntensity = 1.65 - waltzBeat * 0.35;
    }

    // 5. 更新 3D 暴雨、上升余烬、香槟金粉、飞溅碎石、撕裂火星与高空金色礼花
    updateParticles(nowSec, dt);
  }

  function updateParticles(nowSec, dt) {
    const safeDt = Math.min(dt, 0.05);

    // 暴雨下落
    if (rainPoints) {
      const arr = rainPoints.geometry.attributes.position.array;
      const fallY = 26.0 * safeDt;
      const driftX = -3.8 * safeDt;
      for (let i = 0; i < arr.length; i += 6) {
        arr[i + 0] += driftX;
        arr[i + 1] -= fallY;
        arr[i + 3] += driftX;
        arr[i + 4] -= fallY;
        if (arr[i + 1] < 0.0) {
          const rx = -18 + Math.random() * 48;
          const ry = 24 + Math.random() * 6;
          const rz = -16 + Math.random() * 42;
          const len = 0.55 + Math.random() * 0.65;
          arr[i + 0] = rx; arr[i + 1] = ry; arr[i + 2] = rz;
          arr[i + 3] = rx - 0.14; arr[i + 4] = ry - len; arr[i + 5] = rz + 0.08;
        }
      }
      rainPoints.geometry.attributes.position.needsUpdate = true;
    }

    // 贫民区余烬飘升
    if (emberPoints) {
      const arr = emberPoints.geometry.attributes.position.array;
      for (let i = 0; i < arr.length; i += 3) {
        arr[i + 0] += Math.sin(nowSec * 1.4 + i) * 0.55 * safeDt;
        arr[i + 1] += (1.1 + (i % 5) * 0.25) * safeDt;
        arr[i + 2] += Math.cos(nowSec * 1.2 + i) * 0.45 * safeDt;
        if (arr[i + 1] > 16.5) {
          arr[i + 0] = -1 + Math.random() * 24;
          arr[i + 1] = 0.2 + Math.random() * 1.5;
          arr[i + 2] = -4 + Math.random() * 20;
        }
      }
      emberPoints.geometry.attributes.position.needsUpdate = true;
    }

    // 富人区大厅香槟金粉缓慢旋转漂浮
    if (champagnePoints) {
      const arr = champagnePoints.geometry.attributes.position.array;
      for (let i = 0; i < arr.length; i += 3) {
        arr[i + 0] += Math.sin(nowSec * 0.9 + i) * 0.22 * safeDt;
        arr[i + 1] += (0.28 + (i % 4) * 0.08) * safeDt;
        if (arr[i + 1] > 23.2) {
          arr[i + 1] = 11.8 + Math.random() * 1.2;
        }
      }
      champagnePoints.geometry.attributes.position.needsUpdate = true;
    }

    // 怪物撕裂飞溅 3D 碎石块物理重力抛物线
    if (debrisMesh) {
      for (let i = 0; i < debrisData.length; i++) {
        const d = debrisData[i];
        if (d.life > 0) {
          d.life -= safeDt;
          d.vel.y -= 16.5 * safeDt;
          d.pos.addScaledVector(d.vel, safeDt);
          if (d.pos.y < 0.22) {
            d.pos.y = 0.22;
            d.vel.y *= -0.35;
            d.vel.x *= 0.65;
            d.vel.z *= 0.65;
          }
          d.rot.x += d.rvel.x * safeDt;
          d.rot.y += d.rvel.y * safeDt;
          d.rot.z += d.rvel.z * safeDt;
          const sc = d.scale * Math.min(1, d.life * 1.8);
          tmpDummy.position.copy(d.pos);
          tmpDummy.rotation.copy(d.rot);
          tmpDummy.scale.setScalar(sc);
        } else {
          tmpDummy.position.set(0, -100, 0);
          tmpDummy.scale.setScalar(0.001);
        }
        tmpDummy.updateMatrix();
        debrisMesh.setMatrixAt(i, tmpDummy.matrix);
      }
      debrisMesh.instanceMatrix.needsUpdate = true;
    }

    // 怪物撕裂 180 粒爆裂火花
    if (burstPoints) {
      const arr = burstPoints.geometry.attributes.position.array;
      for (let i = 0; i < burstData.length; i++) {
        const b = burstData[i];
        if (b.life > 0) {
          b.life -= safeDt;
          b.vel.y -= 10.5 * safeDt;
          arr[i * 3 + 0] += b.vel.x * safeDt;
          arr[i * 3 + 1] += b.vel.y * safeDt;
          arr[i * 3 + 2] += b.vel.z * safeDt;
        } else {
          arr[i * 3 + 1] = -100;
        }
      }
      burstPoints.geometry.attributes.position.needsUpdate = true;
    }

    // 富人区大后方高空礼花循环绽放
    if (fireworkPoints) {
      const arr = fireworkPoints.geometry.attributes.position.array;
      for (let i = 0; i < fireworkData.length; i++) {
        const f = fireworkData[i];
        const t = ((nowSec + f.phase) % 3.6) / 3.6; // 0..1
        if (t < 0.78) {
          const et = t / 0.78;
          const ease = 1.0 - Math.pow(1.0 - et, 2.2);
          arr[i * 3 + 0] = f.origin.x + f.dir.x * ease * 1.45;
          arr[i * 3 + 1] = f.origin.y + f.dir.y * ease * 1.35 - et * et * 2.6;
          arr[i * 3 + 2] = f.origin.z + f.dir.z * ease * 1.45;
        } else {
          arr[i * 3 + 1] = -200;
        }
      }
      fireworkPoints.geometry.attributes.position.needsUpdate = true;
    }
  }

  // ==========================================================================
  // 8. 相机更新 + 拖拽环视 + 视差 + 镜头震动
  // ==========================================================================
  function updateCamera(nowSec, dt) {
    const safeDt = Math.min(dt, 0.05);

    if (flight) {
      const elapsed = nowSec - flight.startTime;
      const tRaw = Math.min(1, elapsed / Math.max(0.01, flight.duration));
      // 电影级平滑缓入缓出 S-curve
      const t = tRaw < 0.5 ? 4 * tRaw * tRaw * tRaw : 1 - Math.pow(-2 * tRaw + 2, 3) / 2;
      flight.curvePos.getPoint(t, camPos);
      flight.curveTarget.getPoint(t, camTarget);
      camFov = THREE.MathUtils.lerp(flight.startFov, flight.endFov, t);
      if (tRaw >= 1) flight = null;
    }

    orbitYaw += (targetOrbitYaw - orbitYaw) * Math.min(1, safeDt * 6.5);
    orbitPitch += (targetOrbitPitch - orbitPitch) * Math.min(1, safeDt * 6.5);

    // 根据当前区域施加自然视差与拖拽环视
    const posFinal = camPos.clone();
    const tgtFinal = camTarget.clone();

    tmpFwd.subVectors(tgtFinal, posFinal).normalize();
    tmpRight.crossVectors(tmpFwd, tmpUp).normalize();

    const parallaxAmp = currentZone === "overview" ? 0.65 : 0.32;
    posFinal.addScaledVector(tmpRight, mouseTiltX * parallaxAmp);
    posFinal.y += mouseTiltY * (parallaxAmp * 0.45);

    // 拖拽环视偏航/俯仰
    const dist = posFinal.distanceTo(tgtFinal);
    if (Math.abs(orbitYaw) > 0.0005 || Math.abs(orbitPitch) > 0.0005) {
      const offset = tgtFinal.clone().sub(posFinal);
      offset.applyAxisAngle(tmpUp, orbitYaw);
      const pitchAxis = new THREE.Vector3().crossVectors(offset, tmpUp).normalize();
      offset.applyAxisAngle(pitchAxis, orbitPitch);
      tgtFinal.copy(posFinal).add(offset.normalize().multiplyScalar(dist));
    }

    // 怪物撕裂高架桥瞬间微震
    if (cameraShake > 0.002) {
      posFinal.x += (Math.random() - 0.5) * cameraShake;
      posFinal.y += (Math.random() - 0.5) * cameraShake;
      cameraShake *= Math.pow(0.06, safeDt);
    } else {
      cameraShake = 0;
    }

    // 响应式竖屏 FOV 补偿：让手机竖屏也能看全细胞+怪物+贫民区+富人区！
    const aspect = window.innerWidth / Math.max(1, window.innerHeight);
    const responsiveFov = aspect < 1.1 ? Math.min(72, camFov + (1.1 - aspect) * 34) : camFov;
    if (Math.abs(camera.fov - responsiveFov) > 0.05) {
      camera.fov = responsiveFov;
      camera.updateProjectionMatrix();
    }

    camera.position.copy(posFinal);
    camera.lookAt(tgtFinal);
  }

  // ==========================================================================
  // 9. 屏幕投影热点坐标 + 射线拾取（总览直接点贫民区/富人区即可穿梭！）
  // ==========================================================================
  function projectWorldPoint(vec3Arr) {
    if (!camera) return null;
    tmpVec.set(vec3Arr[0], vec3Arr[1], vec3Arr[2]);
    tmpVec.project(camera);
    if (tmpVec.z > 1.0 || tmpVec.z < -1.0) return null;
    return {
      x: (tmpVec.x * 0.5 + 0.5) * window.innerWidth,
      y: (-tmpVec.y * 0.5 + 0.5) * window.innerHeight,
      visible: tmpVec.x > -1.05 && tmpVec.x < 1.05 && tmpVec.y > -1.05 && tmpVec.y < 1.05
    };
  }

  function updateRaycastHover() {
    if (!loaded || flight || isDragging) return;
    if (currentZone !== "overview") {
      if (hoveredTarget !== null) {
        hoveredTarget = null;
        renderer.domElement.style.cursor = "grab";
        if (typeof callbacks.onHoverTarget === "function") callbacks.onHoverTarget(null);
      }
      return;
    }

    raycaster.setFromCamera(ptrNDC, camera);
    let hitZone = null;
    if (raycaster.intersectObjects(slumPickMeshes, false).length > 0) hitZone = "slum";
    else if (raycaster.intersectObjects(richPickMeshes, false).length > 0) hitZone = "rich";
    else if (raycaster.intersectObjects(monsterPickMeshes, false).length > 0) hitZone = "monster";

    if (hitZone !== hoveredTarget) {
      hoveredTarget = hitZone;
      renderer.domElement.style.cursor = hitZone ? "pointer" : "grab";
      if (typeof callbacks.onHoverTarget === "function") callbacks.onHoverTarget(hitZone);
    }
  }

  // ==========================================================================
  // 10. 渲染循环（HDR Scene -> Bright Extract -> Dual Blur -> ACES Composite）
  // ==========================================================================
  function renderFrame(nowMs) {
    requestAnimationFrame(renderFrame);
    if (!renderer || !scene || !camera) return;

    const nowSec = nowMs * 0.001;
    const dt = lastFrameTime ? Math.min(0.05, nowSec - lastFrameTime) : 0.016;
    lastFrameTime = nowSec;

    if (loaded) {
      updateAnimations(nowSec, dt);
      updateCamera(nowSec, dt);
      updateRaycastHover();
      if (typeof callbacks.onFrame === "function") {
        callbacks.onFrame(currentZone, projectWorldPoint);
      }
    }

    // Pass 0: 主三维世界 HDR 渲染到离屏浮点缓冲
    renderer.setRenderTarget(rtScene);
    renderer.clear();
    renderer.render(scene, camera);

    // Pass 1: 高光提取
    postQuad.material = matExtract;
    matExtract.uniforms.tDiffuse.value = rtScene.texture;
    renderer.setRenderTarget(rtBright);
    renderer.render(postScene, postCam);

    // Pass 2 & 3: 两轮宽半径可分离高斯模糊（营造柔顺电影级强力光晕）
    postQuad.material = matBlur;
    const radii = [1.6, 3.2];
    let srcTex = rtBright.texture;
    for (let p = 0; p < radii.length; p++) {
      matBlur.uniforms.uRadius.value = radii[p];

      matBlur.uniforms.tDiffuse.value = srcTex;
      matBlur.uniforms.uDir.value.set(1, 0);
      renderer.setRenderTarget(rtBlurA);
      renderer.render(postScene, postCam);

      matBlur.uniforms.tDiffuse.value = rtBlurA.texture;
      matBlur.uniforms.uDir.value.set(0, 1);
      renderer.setRenderTarget(rtBlurB);
      renderer.render(postScene, postCam);

      srcTex = rtBlurB.texture;
    }

    // Pass 4: 最终 ACES Filmic + Bloom + 色散 + 暗角合成输出至屏幕
    postQuad.material = matComposite;
    matComposite.uniforms.tScene.value = rtScene.texture;
    matComposite.uniforms.tBloom.value = rtBlurB.texture;
    renderer.setRenderTarget(null);
    renderer.render(postScene, postCam);
  }

  // ==========================================================================
  // 11. 初始化与事件绑定
  // ==========================================================================
  function onResize() {
    if (!renderer || !camera) return;
    const w = window.innerWidth;
    const h = Math.max(1, window.innerHeight);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    initPostProcessing(w, h);
  }

  function init(containerId, cbs = {}) {
    callbacks = cbs;
    const container = document.getElementById(containerId);
    if (!container) return;

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x050810);
    scene.fog = new THREE.FogExp2(0x070c16, 0.0085);

    const w = window.innerWidth;
    const h = Math.max(1, window.innerHeight);
    camera = new THREE.PerspectiveCamera(46, w / h, 0.12, 260);
    camera.position.copy(camPos);
    camera.lookAt(camTarget);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: "high-performance",
      alpha: false
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.setSize(w, h);
    renderer.toneMapping = THREE.NoToneMapping; // 交由自定义 HDR Composite Shader 统一 ACES 映射
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace;

    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    initPostProcessing(w, h);
    buildEnvironment();
    setupLighting();
    initParticleSystems();

    // 载入 Blender 5.2 全三维世界 GLB
    const loader = new GLTFLoader();
    loader.load(
      "assets/models/yujin_world_v2.glb?v=" + Date.now(),
      (gltf) => {
        bindLoadedWorld(gltf.scene);
        loaded = true;
        if (typeof callbacks.onReady === "function") callbacks.onReady();
      },
      undefined,
      (err) => console.error("[Ember3DEngine] 载入 GLB 失败:", err)
    );

    const dom = renderer.domElement;
    dom.style.cursor = "grab";

    dom.addEventListener("pointerdown", (e) => {
      isDragging = true;
      dragMoved = false;
      dragStartX = e.clientX;
      dragStartY = e.clientY;
      dom.style.cursor = "grabbing";
    });

    window.addEventListener("pointermove", (e) => {
      const ww = Math.max(1, window.innerWidth);
      const hh = Math.max(1, window.innerHeight);
      ptrNDC.x = (e.clientX / ww) * 2 - 1;
      ptrNDC.y = -(e.clientY / hh) * 2 + 1;
      mouseTiltX = (e.clientX / ww - 0.5) * 2;
      mouseTiltY = -(e.clientY / hh - 0.5) * 2;

      if (isDragging) {
        const dx = e.clientX - dragStartX;
        const dy = e.clientY - dragStartY;
        if (Math.hypot(dx, dy) > 6) dragMoved = true;
        dragStartX = e.clientX;
        dragStartY = e.clientY;
        const maxYaw = currentZone === "overview" ? 0.55 : 1.15;
        targetOrbitYaw = THREE.MathUtils.clamp(targetOrbitYaw - dx * 0.0026, -maxYaw, maxYaw);
        targetOrbitPitch = THREE.MathUtils.clamp(targetOrbitPitch - dy * 0.0020, -0.35, 0.42);
      }
    }, { passive: true });

    window.addEventListener("pointerup", () => {
      if (isDragging && !dragMoved && hoveredTarget && currentZone === "overview") {
        flyToZone(hoveredTarget);
      }
      isDragging = false;
      dom.style.cursor = hoveredTarget ? "pointer" : "grab";
    });

    window.addEventListener("resize", onResize, { passive: true });
    requestAnimationFrame(renderFrame);
  }

  return {
    init,
    flyToZone,
    getCurrentZone: () => currentZone,
    isLoaded: () => loaded,
    projectWorldPoint
  };
})();

window.Ember3DEngine = Ember3DEngine;
export default Ember3DEngine;
