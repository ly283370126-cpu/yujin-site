/* ============================================================================
 * 《雨烬》Blender 5.2 顶尖奢华高层豪宅 × 热闹韩国街区 + 单根 10 点精准 C2 连续摇臂引擎
 * (js/spatial-3d-engine.mjs)
 * ----------------------------------------------------------------------------
 * 核心架构：
 * 1. 10 控制点闭合向心三次样条 CatmullRomCurve3(..., true, "centripetal")：
 *    k = 0..9 严格对应 u = k * 0.10 (z = k * 500)，五环节点零偏移、零跳变、一镜到底！
 * 2. PMREM 建筑级实时环境反射贴图：激活高定黑金大理石地台、拉丝香槟古铜收边、
 *    意式烟熏胡桃木格栅、悬浮线性吊灯、水晶威士忌酒樽与干邑真皮低榻的真实金属/石材光泽。
 * 3. 超白无雾落地玻璃 + 正向高锐度韩国热闹街市与南山首尔塔全景。
 * ============================================================================ */

import * as THREE from "./vendor/three.module.min.js";
import { GLTFLoader } from "./vendor/GLTFLoader.js";

const Spatial3DEngine = (function () {
  let renderer = null;
  let scene = null;
  let camera = null;
  let worldRoot = null;
  let loaded = false;

  // Blender 3D 可动建筑机关与角色引用
  let doorLeftPivot = null;
  let doorRightPivot = null;
  let windowWingPivot = null;
  let entityHeadMesh = null;
  let entityHeadBaseX = 0;
  const floatingCoins = [];
  let shutterLeft = null;
  let shutterRight = null;
  let shutterLeftBaseX = 0;
  let shutterRightBaseX = 0;

  let peekRimLight = null;
  const raycaster = new THREE.Raycaster();
  const ptrNDC = new THREE.Vector2(99, 99);
  const entityMeshes = [];
  let hoveredCharacter = null;
  let onCharacterClickCb = null;
  let onHoverChangeCb = null;
  let darkVeilCallback = null;

  // ==========================================================================
  // 单根 10 控制点闭合向心三次样条导轨 (k = 0..9 严格对应 u = k / 10, z = k * 500)
  // Blender (bx, by, bz) -> Three.js (tx = bx, ty = bz, tz = -by)
  // ==========================================================================
  const cameraSpline = new THREE.CatmullRomCurve3(
    [
      new THREE.Vector3(-0.35, 12.42,  3.95), // k=0 (u=0.00, z=0)    : [环1] 私享顶层黑金石材电梯玄关深处
      new THREE.Vector3(-0.26, 12.40,  1.15), // k=1 (u=0.10, z=500)  : 顺滑推开双扇高定胡桃木镶古铜大门
      new THREE.Vector3(-0.15, 12.38,  0.45), // k=2 (u=0.20, z=1000) : [环2 主舞台] 顶尖奢华高层观景厅 + 左墙角窥视 + 右热闹韩街与南山塔
      new THREE.Vector3( 2.35, 12.26, -4.65), // k=3 (u=0.30, z=1500) : 掠过黑金大理石茶几威士忌酒樽，穿出敞开的落地玻璃扇
      new THREE.Vector3( 5.05, 10.15, -6.55), // k=4 (u=0.40, z=2000) : 滑出奢华高层窗沿绕至大楼转角外侧微雨夜空
      new THREE.Vector3( 6.25,  7.50, -3.60), // k=5 (u=0.50, z=2500) : [环3] 街景滑降黄金机位（左立体韩式店招近景视差 + 右满幅繁华十字街口）
      new THREE.Vector3( 5.15,  2.75, -9.35), // k=6 (u=0.60, z=3000) : 摇臂绕过大楼转角向湿润柏油街面优雅收平，锁定一楼便利店
      new THREE.Vector3( 2.40,  1.64, -9.65), // k=7 (u=0.70, z=3500) : [环4] 1F 街口 24h 便利店正前方（悬浮 3D 硬币与门内店员隔窗双生）
      new THREE.Vector3(-1.35,  1.64, -9.55), // k=8 (u=0.80, z=4000) : 沿街角人行道宽弧线圆润绕过三维石墙拐入侧巷
      new THREE.Vector3(-2.40,  1.62, -6.85)  // k=9 (u=0.90, z=4500) : [环5] 侧巷三维波纹撕裂金属卷帘门正前方 3.1m 黄金对位
    ],
    true,
    "centripetal",
    0.5
  );

  const lookAtSpline = new THREE.CatmullRomCurve3(
    [
      new THREE.Vector3(-0.33, 12.38, -0.40), // k=0 (u=0.00) : 凝视玄关胡桃木古铜大门门缝暖光
      new THREE.Vector3( 0.45, 12.26, -3.90), // k=1 (u=0.10) : 步入奢华顶层客厅，视野自然舒展
      new THREE.Vector3( 1.15, 12.18, -5.20), // k=2 (u=0.20) : 黄金构图：左木格栅古铜墙角窥视怪物 + 中下奢华大理石茶几真皮榻 + 右热闹韩街与南山塔
      new THREE.Vector3( 2.75, 11.10, -20.50),// k=3 (u=0.30) : 穿窗平眺热闹韩国十字街口与南山首尔塔
      new THREE.Vector3( 2.55, 10.20, -24.50),// k=4 (u=0.40) : 摇臂出窗平眺整片韩国商业街灯火与深邃夜空
      new THREE.Vector3( 2.35,  9.45, -24.50),// k=5 (u=0.50) : 左掠本栋三维韩式发光店招，右揽满幅热闹街市与深邃夜空（零黑边断层）
      new THREE.Vector3( 2.45,  1.80, -6.28), // k=6 (u=0.60) : 视线丝滑回带锁定底层 24 小时便利店
      new THREE.Vector3( 2.40,  1.64, -6.28), // k=7 (u=0.70) : 正对便利店外姜彩杉悬浮硬币与门内白宥默
      new THREE.Vector3(-2.35,  1.62, -5.60), // k=8 (u=0.80) : 顺着石墙街角左转望向侧巷深处
      new THREE.Vector3(-2.40,  1.62, -3.75)  // k=9 (u=0.90) : 凝视三维正弦波纹撕裂金属卷帘门裂隙
    ],
    true,
    "centripetal",
    0.5
  );

  function smoothstep(e0, e1, x) {
    const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0)));
    return t * t * (3 - 2 * t);
  }

  // 构建建筑级室内暖金 + 首尔夜色实时 PMREM 环境反射贴图，赋予大理石与拉丝古铜真实高定光泽
  function buildLuxuryEnvironment() {
    const pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();

    const envScene = new THREE.Scene();
    envScene.background = new THREE.Color(0x090d14);

    const addPanel = (color, w, h, pos, look) => {
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(w, h),
        new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide })
      );
      m.position.set(pos[0], pos[1], pos[2]);
      m.lookAt(look[0], look[1], look[2]);
      envScene.add(m);
    };

    // 2700K 顶面与地台香槟暖光反射源
    addPanel(0xffcf92, 10, 4, [2, 6, -3], [0, 0, 0]);
    addPanel(0xe6a862, 8, 2.5, [-4, 2, 1], [0, 0, 0]);
    // 窗外热闹韩国街市暖橙与首尔夜空冷蓝环境反射源
    addPanel(0xffb46e, 14, 6, [3, 1, -10], [0, 0, 0]);
    addPanel(0x5278a8, 14, 7, [2, 7, -10], [0, 0, 0]);
    addPanel(0x2a394d, 10, 6, [8, 2, 0], [0, 0, 0]);

    const envRT = pmrem.fromScene(envScene, 0.045);
    scene.environment = envRT.texture;
    pmrem.dispose();
  }

  function setupLighting() {
    // 零雾气遮挡，确保 26m 外韩国十字街口与南山首尔塔纤毫毕现
    const ambient = new THREE.AmbientLight(0x222b38, 0.92);
    scene.add(ambient);

    // 奢华高层茶几、威士忌水晶樽、黑金大理石地台与 Minotti 真皮贵妃榻 2700K 暖珀主光
    const penthouseTableWarm = new THREE.PointLight(0xffc682, 11.5, 11.0, 1.45);
    penthouseTableWarm.position.set(2.35, 12.15, -3.25);
    scene.add(penthouseTableWarm);

    // 左侧意式烟熏胡桃木竖向格栅护墙板洗墙暖光（凸显豪宅木作肌理，同时保留墙角背光戏剧张力）
    const walnutSlatGrazing = new THREE.PointLight(0xffb96e, 5.4, 6.5, 1.55);
    walnutSlatGrazing.position.set(-1.45, 12.68, -1.42);
    scene.add(walnutSlatGrazing);

    // 墙角拉丝香槟古铜阳角与扒墙窥视怪物的窗外冷蓝轮廓光
    peekRimLight = new THREE.PointLight(0x9ecaff, 10.5, 7.5, 1.4);
    peekRimLight.position.set(0.28, 12.78, -2.68);
    scene.add(peekRimLight);

    // 私享顶层电梯玄关暗藏古铜灯槽暖光
    const foyerWarm = new THREE.PointLight(0xffc27a, 5.8, 8.0, 1.5);
    foyerWarm.position.set(-0.35, 12.95, 3.15);
    scene.add(foyerWarm);

    // 1F 街角 24 小时便利店冷白通透照明与韩国街面暖光
    const storeColdLight = new THREE.PointLight(0xe4f3ff, 14.0, 14.0, 1.35);
    storeColdLight.position.set(2.40, 2.75, -7.55);
    scene.add(storeColdLight);

    const streetWarmLight = new THREE.PointLight(0xffb86c, 11.0, 18.0, 1.4);
    streetWarmLight.position.set(5.40, 4.10, -10.20);
    scene.add(streetWarmLight);

    // 1F 侧巷三维波纹撕裂金属卷帘门聚光灯
    const alleySpot = new THREE.SpotLight(0xb8d4f2, 26.0, 14.0, Math.PI / 2.5, 0.52, 1.2);
    alleySpot.position.set(-2.40, 3.35, -7.20);
    alleySpot.target.position.set(-2.40, 1.35, -3.75);
    scene.add(alleySpot);
    scene.add(alleySpot.target);
  }

  function init(containerId, { onReady, onCharacterClick, onHoverChange, onDarkTunnelFade } = {}) {
    const container = document.getElementById(containerId);
    if (!container) return;

    onCharacterClickCb = onCharacterClick || null;
    onHoverChangeCb = onHoverChange || null;
    darkVeilCallback = onDarkTunnelFade || null;

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x06080d);

    camera = new THREE.PerspectiveCamera(48, window.innerWidth / Math.max(1, window.innerHeight), 0.08, 160);

    renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: "high-performance",
      alpha: false
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2.0));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    buildLuxuryEnvironment();
    setupLighting();

    const loader = new GLTFLoader();
    loader.load(
      "assets/models/yujin_world.glb?v=" + Date.now(),
      (gltf) => {
        worldRoot = gltf.scene;
        scene.add(worldRoot);

        worldRoot.traverse((node) => {
          if (!node.name) return;

          if (node.name === "Door_55F_Left_Pivot") doorLeftPivot = node;
          if (node.name === "Door_55F_Right_Pivot") doorRightPivot = node;
          if (node.name === "Window_Portal_Wing_Pivot") windowWingPivot = node;
          if (node.name === "R2_Entity_Cracked_Head") {
            entityHeadMesh = node;
            entityHeadBaseX = node.position.x;
          }

          if (node.name.startsWith("R4_Floating_Coin_")) {
            floatingCoins.push({
              mesh: node,
              baseY: node.position.y,
              spinX: (Math.random() - 0.5) * 0.85,
              spinY: 0.45 + Math.random() * 0.65,
              phase: Math.random() * Math.PI * 2
            });
          }
          if (node.name === "R5_Torn_Shutter_Left") {
            shutterLeft = node;
            shutterLeftBaseX = node.position.x;
          }
          if (node.name === "R5_Torn_Shutter_Right") {
            shutterRight = node;
            shutterRightBaseX = node.position.x;
          }

          if (node.isMesh) {
            if (node.name.startsWith("R2_Entity_")) {
              entityMeshes.push(node);
            }

            // 窗外热闹韩国首尔微雨全景幕、1F 便利店双生画幅与外立面真实韩式发光窗/招牌：无雾原色 + 最大各向异性过滤锐化
            if (
              node.name === "R2_Seoul_Skyline_Arc" ||
              node.name === "R4_Store_Diorama_Plane" ||
              node.name.startsWith("Ext_WarmFloorWindow_") ||
              node.name.startsWith("Ext_RightSide_WarmWin_") ||
              node.name.startsWith("Ext_Korean_Signboard_") ||
              node.name.startsWith("Ext_RightSide_CornerSign_")
            ) {
              const map = node.material && (node.material.map || node.material.emissiveMap);
              if (map) {
                map.colorSpace = THREE.SRGBColorSpace;
                map.anisotropy = renderer.capabilities.getMaxAnisotropy();
                map.needsUpdate = true;
                node.material = new THREE.MeshBasicMaterial({
                  map,
                  side: THREE.DoubleSide
                });
              }
            } else if (node.name.includes("Glass") && !node.name.includes("Whiskey")) {
              // 超白水晶建筑落地玻璃（极高通透率，绝不发灰发雾遮挡窗外韩国热闹街景）
              node.material = new THREE.MeshBasicMaterial({
                color: 0xd8ecff,
                transparent: true,
                opacity: 0.04,
                depthWrite: false
              });
            } else if (node.material && node.material.isMeshStandardMaterial) {
              node.material.envMapIntensity = 1.25;
              node.material.needsUpdate = true;
            }
          }
        });

        loaded = true;
        if (typeof onReady === "function") onReady();
      },
      undefined,
      (err) => console.error("加载三维世界失败:", err)
    );

    window.addEventListener("resize", onResize, { passive: true });
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    renderer.domElement.addEventListener("click", onCanvasClick);
  }

  function onResize() {
    if (!renderer || !camera) return;
    const w = window.innerWidth;
    const h = Math.max(1, window.innerHeight);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }

  function onPointerMove(e) {
    ptrNDC.x = (e.clientX / Math.max(1, window.innerWidth)) * 2 - 1;
    ptrNDC.y = -(e.clientY / Math.max(1, window.innerHeight)) * 2 + 1;
  }

  function onCanvasClick() {
    if (hoveredCharacter && typeof onCharacterClickCb === "function") {
      onCharacterClickCb(hoveredCharacter);
    }
  }

  const posOut = new THREE.Vector3();
  const lookOut = new THREE.Vector3();
  const rightVec = new THREE.Vector3();
  const upVec = new THREE.Vector3(0, 1, 0);
  const fwdVec = new THREE.Vector3();

  function evaluateSplineCamera(zProgress, tiltX, tiltY) {
    const u = ((zProgress % 5000) + 5000) % 5000 / 5000;

    // 1. 10 点精准对齐闭合向心样条插值：u = k * 0.10 严格命中第 k 号控制点！
    cameraSpline.getPoint(u, posOut);
    lookAtSpline.getPoint(u, lookOut);

    fwdVec.subVectors(lookOut, posOut).normalize();
    rightVec.crossVectors(fwdVec, upVec).normalize();

    posOut.addScaledVector(rightVec, tiltX * 0.20);
    posOut.y += tiltY * 0.08;
    lookOut.addScaledVector(rightVec, tiltX * 0.12);
    lookOut.y += tiltY * 0.09;

    camera.position.copy(posOut);
    camera.lookAt(lookOut);

    // 2. 联动三维建筑机关：
    // (a) 私享玄关双扇高定胡桃木镶古铜大门顺滑推开
    const doorOpen = u < 0.50 ? smoothstep(0.025, 0.13, u) : 1.0 - smoothstep(0.95, 0.99, u);
    if (doorLeftPivot) doorLeftPivot.rotation.y = THREE.MathUtils.degToRad(16 + doorOpen * 74);
    if (doorRightPivot) doorRightPivot.rotation.y = THREE.MathUtils.degToRad(-20 - doorOpen * 72);

    // (b) 奢华客厅右侧电动落地玻璃扇在滑出窗外 (u: 0.22 -> 0.44) 时向外优雅敞开
    if (windowWingPivot) {
      const winOpen = smoothstep(0.22, 0.30, u) * (1.0 - smoothstep(0.45, 0.56, u));
      windowWingPivot.rotation.y = THREE.MathUtils.degToRad(-winOpen * 74);
    }

    // (c) 1F 侧巷三维波纹撕裂卷帘门在滚轮继续推进穿过裂隙 (u: 0.905 -> 0.955) 时向两侧撑开
    const tearP = smoothstep(0.905, 0.955, u);
    if (shutterLeft) shutterLeft.position.x = shutterLeftBaseX - tearP * 0.58;
    if (shutterRight) shutterRight.position.x = shutterRightBaseX + tearP * 0.58;

    // (d) 暗场无缝一镜到底回环遮罩：在环 5 观察点 (u=0.90, z=4500) 完全清透 (0.0)，
    //     继续推进至 u > 0.922 时柔和渐黑并于 u = 0.942 达到全黑，彻底遮蔽 1F->8F 抬升回环段，至 u = 0.024 渐显玄关！
    let tunnelDarkness = 0;
    if (u > 0.922) {
      tunnelDarkness = smoothstep(0.922, 0.942, u);
    } else if (u < 0.024) {
      tunnelDarkness = 1.0 - smoothstep(0.006, 0.024, u);
    }
    if (typeof darkVeilCallback === "function") {
      darkVeilCallback(tunnelDarkness);
    }
  }

  function updateCharacterHover(z) {
    let nextHover = null;
    const u = ((z % 5000) + 5000) % 5000 / 5000;

    if (u >= 0.14 && u <= 0.28 && entityMeshes.length > 0) {
      raycaster.setFromCamera(ptrNDC, camera);
      const hits = raycaster.intersectObjects(entityMeshes, false);
      if (hits.length > 0) nextHover = "entity";
    } else if (u >= 0.64 && u <= 0.77) {
      if (ptrNDC.y > -0.75 && ptrNDC.y < 0.72) {
        if (ptrNDC.x >= -0.60 && ptrNDC.x <= -0.05) nextHover = "jiang";
        else if (ptrNDC.x >= 0.12 && ptrNDC.x <= 0.70) nextHover = "bai";
      }
    }

    if (nextHover !== hoveredCharacter) {
      hoveredCharacter = nextHover;
      if (renderer && renderer.domElement) {
        renderer.domElement.style.cursor = hoveredCharacter ? "pointer" : "";
      }
      if (typeof onHoverChangeCb === "function") onHoverChangeCb(hoveredCharacter);
    }
  }

  function render(nowSec, { z = 1000, tiltX = 0, tiltY = 0 } = {}) {
    if (!renderer || !scene || !camera) return;

    if (loaded) {
      // 左墙古铜阳角后方窥视怪物的微弱探头呼吸感
      if (entityHeadMesh) {
        entityHeadMesh.position.x = entityHeadBaseX + Math.sin(nowSec * 0.92) * 0.014;
      }
      if (peekRimLight) {
        peekRimLight.intensity = hoveredCharacter === "entity" ? 20.0 : 10.5;
      }

      // 1F 便利店外 5 枚真 3D 韩元银色硬币缓慢反重力自转
      for (let i = 0; i < floatingCoins.length; i++) {
        const c = floatingCoins[i];
        c.mesh.rotation.x += c.spinX * 0.014;
        c.mesh.rotation.y += c.spinY * 0.018;
        c.mesh.position.y = c.baseY + Math.sin(nowSec * 1.85 + c.phase) * 0.016;
      }

      evaluateSplineCamera(z, tiltX, tiltY);
      updateCharacterHover(z);
    }

    renderer.render(scene, camera);
  }

  return {
    init,
    render,
    isLoaded: () => loaded,
    triggerThunderFlash() {}
  };
})();

window.Spatial3DEngine = Spatial3DEngine;
export default Spatial3DEngine;
