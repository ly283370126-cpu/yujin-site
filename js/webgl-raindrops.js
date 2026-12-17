/* ============================================================================
 * 《雨烬》清透微雨与零星玻璃存留水珠引擎 (js/webgl-raindrops.js)
 * ----------------------------------------------------------------------------
 * 严格遵循「窗外景色清清楚楚 + 里里拉拉的小雨」：
 * 1. PenthouseGlassGL：0% 白雾遮挡（超白水晶级清透玻璃），仅在右侧落地窗上零星存留 ~36 颗
 *    小巧晶莹的水珠，偶尔 3~4 颗细小水滴缓慢粘滑走走停停（里里拉拉的微雨质感）
 * 2. SpatialAtmosphereCanvas：仅 ~42 根极纤细、轻柔断续飘落的微雨细丝，绝不糊挡窗外韩国热闹街市
 * ============================================================================ */

window.PenthouseGlassGL = (function () {
  let canvas = null;
  let gl = null;
  let program = null;
  let bgTexture = null;
  let dropTexture = null;
  let dropCanvas = null;
  let dropCtx = null;

  let width = 0;
  let height = 0;
  let bgReady = false;
  let activeWeight = 1;
  let lightningFlash = 0;

  const DROP_W = 512;
  const DROP_H = 288;

  const staticDrops = [];
  const slidingDrops = [];
  const trails = [];

  let lastPtrX = -1;
  let lastPtrY = -1;

  const VERT_SRC = `
    attribute vec2 a_pos;
    varying vec2 v_uv;
    void main() {
      v_uv = vec2(a_pos.x * 0.5 + 0.5, 0.5 - a_pos.y * 0.5);
      gl_Position = vec4(a_pos, 0.0, 1.0);
    }
  `;

  const FRAG_SRC = `
    precision highp float;
    varying vec2 v_uv;
    uniform sampler2D u_bg;
    uniform sampler2D u_drops;
    uniform vec2 u_res;
    uniform float u_flash;

    vec2 toCoverUV(vec2 uv, vec2 res, float targetAspect) {
      float screenAspect = res.x / max(1.0, res.y);
      vec2 outUV = uv;
      if (screenAspect > targetAspect) {
        outUV.y = (uv.y - 0.5) * (targetAspect / screenAspect) + 0.5;
      } else {
        outUV.x = (uv.x - 0.5) * (screenAspect / targetAspect) + 0.5;
      }
      return outUV;
    }

    // 仅在右侧落地玻璃窗净空区 (x > 0.29, y: 0.04..0.71) 允许零星小水珠存在，左侧护墙怪物与下方室内大理石茶几区 100% 干燥
    float windowPaneMask(vec2 p) {
      if (p.x < 0.29 || p.y < 0.03 || p.y > 0.71) return 0.0;
      float ex = smoothstep(0.29, 0.32, p.x);
      float ey = smoothstep(0.03, 0.06, p.y) * smoothstep(0.71, 0.67, p.y);
      return ex * ey;
    }

    void main() {
      vec2 imgUV = toCoverUV(v_uv, u_res, 16.0 / 9.0);
      float pane = windowPaneMask(imgUV);
      if (pane <= 0.002) {
        gl_FragColor = vec4(0.0);
        return;
      }

      vec4 dSample = texture2D(u_drops, imgUV);
      vec2 normal = (dSample.rg - 0.5) * 2.0;
      float mass = dSample.b;

      // 关键：无水珠的 97% 玻璃区域完全透明 (alpha = 0.0)，绝不产生任何白雾遮挡窗外热闹韩国景色！
      if (mass < 0.045) {
        gl_FragColor = vec4(0.0);
        return;
      }

      vec2 refractedUV = clamp(imgUV - normal * 0.032 * mass, vec2(0.002), vec2(0.998));
      vec3 refractedCol = texture2D(u_bg, refractedUV).rgb;

      vec2 lightWarm = normalize(vec2(0.32, 0.78));
      vec2 lightSky  = normalize(vec2(-0.35, -0.82));
      float specWarm = pow(max(0.0, dot(normal, lightWarm)), 8.0) * mass;
      float specCold = pow(max(0.0, dot(normal, lightSky)), 6.0) * mass;

      vec3 dropCol = refractedCol * 1.08;
      dropCol += vec3(1.0, 0.82, 0.56) * specWarm * 0.42;
      dropCol += vec3(0.84, 0.92, 1.0) * specCold * 0.28 + u_flash * 0.12 * mass;

      float alphaDrop = smoothstep(0.05, 0.24, mass) * 0.88 * pane;
      gl_FragColor = vec4(dropCol, alphaDrop);
    }
  `;

  function compileShader(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      gl.deleteShader(sh);
      return null;
    }
    return sh;
  }

  function seedDrops() {
    staticDrops.length = 0;
    slidingDrops.length = 0;
    trails.length = 0;

    // 仅零星疏朗的 36 颗小巧晶莹存留水珠（里里拉拉小雨，绝不糊满玻璃！）
    for (let i = 0; i < 36; i++) {
      staticDrops.push({
        x: (0.31 + Math.random() * 0.66) * DROP_W,
        y: (0.07 + Math.random() * 0.60) * DROP_H,
        r: 0.9 + Math.pow(Math.random(), 2.2) * 1.8,
        grow: 0.0003 + Math.random() * 0.0007
      });
    }

    // 仅 4 颗断断续续、走走停停的小滑落水珠
    for (let i = 0; i < 4; i++) {
      slidingDrops.push({
        x: (0.32 + Math.random() * 0.64) * DROP_W,
        y: (0.07 + Math.random() * 0.48) * DROP_H,
        r: 1.7 + Math.random() * 1.1,
        vy: 0,
        holdTimer: 25 + Math.random() * 95,
        wiggleSeed: Math.random() * Math.PI * 2,
        lastTrailY: 0
      });
      slidingDrops[i].lastTrailY = slidingDrops[i].y;
    }
  }

  let imgData = null;
  function stampBead(data, cx, cy, r, strength, stretchY) {
    const ir = Math.max(1.0, r);
    const x0 = Math.max(0, Math.floor(cx - ir));
    const x1 = Math.min(DROP_W - 1, Math.ceil(cx + ir));
    const y0 = Math.max(0, Math.floor(cy - ir * stretchY));
    const y1 = Math.min(DROP_H - 1, Math.ceil(cy + ir * stretchY));
    const invR = 1 / ir;
    const invRY = 1 / (ir * stretchY);

    for (let py = y0; py <= y1; py++) {
      const ny = (py - cy) * invRY;
      const ny2 = ny * ny;
      if (ny2 >= 1) continue;
      const rowOffset = py * DROP_W;
      for (let px = x0; px <= x1; px++) {
        const nx = (px - cx) * invR;
        const r2 = nx * nx + ny2;
        if (r2 >= 1) continue;
        const nz = Math.sqrt(1 - r2);
        const mass = Math.min(255, Math.floor(nz * 255 * strength));
        const idx = (rowOffset + px) * 4;
        if (mass > data[idx + 2]) {
          const gBias = ny > 0 ? ny * 0.14 : ny * 0.05;
          data[idx] = Math.max(0, Math.min(255, Math.floor((nx * 0.5 + 0.5) * 255)));
          data[idx + 1] = Math.max(0, Math.min(255, Math.floor(((ny + gBias) * 0.5 + 0.5) * 255)));
          data[idx + 2] = mass;
          data[idx + 3] = 0;
        }
      }
    }
  }

  function updateDropField() {
    if (!dropCtx) return;
    if (!imgData) imgData = dropCtx.createImageData(DROP_W, DROP_H);
    const data = imgData.data;

    // 100% 无雾清透基底
    for (let i = 0; i < data.length; i += 4) {
      data[i] = 128;
      data[i + 1] = 128;
      data[i + 2] = 0;
      data[i + 3] = 0;
    }

    for (let i = 0; i < slidingDrops.length; i++) {
      const s = slidingDrops[i];
      if (s.holdTimer > 0) {
        s.holdTimer -= 1;
        s.vy *= 0.80;
      } else {
        s.vy = Math.min(0.75, s.vy + 0.024);
        if (Math.random() < 0.045) {
          s.holdTimer = 35 + Math.random() * 110; // 里里拉拉：滑一小段就停住许久
        }
      }

      if (s.vy > 0.04) {
        s.wiggleSeed += 0.12;
        s.x += Math.sin(s.wiggleSeed) * 0.15;
        s.y += s.vy;
        if (s.y - s.lastTrailY > 2.6) {
          trails.push({ x: s.x, y: s.y - s.r * 0.5, r: Math.max(0.7, s.r * 0.32), life: 0.85 });
          s.lastTrailY = s.y;
        }
      }

      if (s.y > DROP_H * 0.69) {
        s.x = (0.32 + Math.random() * 0.64) * DROP_W;
        s.y = (0.05 + Math.random() * 0.16) * DROP_H;
        s.vy = 0;
        s.holdTimer = 40 + Math.random() * 90;
        s.lastTrailY = s.y;
      }
    }

    for (let i = trails.length - 1; i >= 0; i--) {
      const tr = trails[i];
      tr.life -= 0.012;
      if (tr.life <= 0) {
        trails.splice(i, 1);
        continue;
      }
      stampBead(data, tr.x, tr.y, tr.r, tr.life * 0.45, 1.25);
    }

    for (let i = 0; i < staticDrops.length; i++) {
      const st = staticDrops[i];
      st.r += st.grow;
      if (st.r > 2.9) st.r = 0.85 + Math.random() * 0.6;
      stampBead(data, st.x, st.y, st.r, 0.85, 1.06);
    }

    for (let i = 0; i < slidingDrops.length; i++) {
      const s = slidingDrops[i];
      stampBead(data, s.x, s.y, s.r, 0.95, 1.18);
    }

    dropCtx.putImageData(imgData, 0, 0);
    if (gl && dropTexture) {
      gl.bindTexture(gl.TEXTURE_2D, dropTexture);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, dropCanvas);
    }
  }

  function pointerWipe(clientX, clientY) {
    if (!width || !height || activeWeight < 0.15) return;
    const gx = (clientX / width) * DROP_W;
    const gy = (clientY / height) * DROP_H;
    if (lastPtrX >= 0) {
      const dx = gx - lastPtrX;
      const dy = gy - lastPtrY;
      for (let i = 0; i < staticDrops.length; i++) {
        const st = staticDrops[i];
        const ddx = st.x - gx;
        const ddy = st.y - gy;
        if (ddx * ddx + ddy * ddy < 120) {
          st.x += dx * 0.22;
          st.y += Math.max(0.3, dy * 0.22);
        }
      }
    }
    lastPtrX = gx;
    lastPtrY = gy;
  }

  function resize() {
    if (!canvas) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.75);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    if (gl) gl.viewport(0, 0, canvas.width, canvas.height);
  }

  function init(canvasId, bgSrc) {
    canvas = document.getElementById(canvasId);
    if (!canvas) return;

    dropCanvas = document.createElement("canvas");
    dropCanvas.width = DROP_W;
    dropCanvas.height = DROP_H;
    dropCtx = dropCanvas.getContext("2d", { willReadFrequently: true });
    seedDrops();

    gl = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: false, antialias: false });
    if (!gl) return;

    const vs = compileShader(gl.VERTEX_SHADER, VERT_SRC);
    const fs = compileShader(gl.FRAGMENT_SHADER, FRAG_SRC);
    if (!vs || !fs) {
      gl = null;
      return;
    }

    program = gl.createProgram();
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      gl = null;
      return;
    }

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
    const posLoc = gl.getAttribLocation(program, "a_pos");
    gl.enableVertexAttribArray(posLoc);
    gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0);

    dropTexture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, dropTexture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

    bgTexture = gl.createTexture();
    const img = new Image();
    img.onload = () => {
      if (!gl) return;
      gl.bindTexture(gl.TEXTURE_2D, bgTexture);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      bgReady = true;
    };
    img.src = bgSrc || "assets/regen/seoul_lively_drizzle.jpg";

    resize();
    window.addEventListener("resize", resize, { passive: true });
    window.addEventListener("pointermove", (e) => pointerWipe(e.clientX, e.clientY), { passive: true });
  }

  let frameSkip = 0;
  function render() {
    if (!gl || !bgReady || activeWeight <= 0.01) return;
    frameSkip = (frameSkip + 1) % 2;
    if (frameSkip === 0) updateDropField();
    if (lightningFlash > 0.001) lightningFlash *= 0.92;

    gl.useProgram(program);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);

    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, bgTexture);
    gl.uniform1i(gl.getUniformLocation(program, "u_bg"), 0);

    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, dropTexture);
    gl.uniform1i(gl.getUniformLocation(program, "u_drops"), 1);

    gl.uniform2f(gl.getUniformLocation(program, "u_res"), canvas.width, canvas.height);
    gl.uniform1f(gl.getUniformLocation(program, "u_flash"), lightningFlash);
    gl.drawArrays(gl.TRIANGLES, 0, 6);
  }

  return {
    init,
    render,
    setState({ weight = 1 } = {}) {
      activeWeight = weight;
    },
    triggerFlash(power = 1) {
      lightningFlash = Math.min(1, power);
    }
  };
})();

/* ============================================================================
 * 稀疏清透「里里拉拉小雨」环境微雨丝层 (SpatialAtmosphereCanvas)
 * ============================================================================ */
window.SpatialAtmosphereCanvas = (function () {
  let canvas = null;
  let ctx = null;
  let w = 0;
  let h = 0;
  let dpr = 1;

  let state = {
    indoorClip: 1, // 1: 在 8F 室内仅裁剪于右侧落地窗区域；0: 已滑出窗外全视口轻柔微雨
    rainEnabled: true
  };

  const drizzle = [];

  function initParticles() {
    drizzle.length = 0;
    // 仅 44 根极纤细、轻柔、断断续续的里里拉拉小雨丝，丝毫不遮挡韩国街景！
    for (let i = 0; i < 44; i++) {
      drizzle.push({
        x: Math.random(),
        y: Math.random(),
        len: 9 + Math.random() * 14,
        speed: 0.0055 + Math.random() * 0.0075,
        alpha: 0.08 + Math.random() * 0.14,
        drift: -0.0005 - Math.random() * 0.0006
      });
    }
  }

  function resize() {
    if (!canvas) return;
    dpr = Math.min(window.devicePixelRatio || 1, 1.75);
    w = window.innerWidth;
    h = window.innerHeight;
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    if (ctx) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function init(canvasId) {
    canvas = document.getElementById(canvasId);
    if (!canvas) return;
    ctx = canvas.getContext("2d");
    initParticles();
    resize();
    window.addEventListener("resize", resize, { passive: true });
  }

  function render() {
    if (!ctx) return;
    ctx.clearRect(0, 0, w, h);
    if (!state.rainEnabled) return;

    ctx.save();
    if (state.indoorClip > 0.5) {
      // 在奢华高层室内时，左 29% 护墙怪物区与下方 29% 室内大理石茶几区绝对干燥不下雨
      ctx.beginPath();
      ctx.rect(w * 0.29, 0, w * 0.71, h * 0.71);
      ctx.clip();
    }

    ctx.lineWidth = 0.85;
    for (let i = 0; i < drizzle.length; i++) {
      const p = drizzle[i];
      p.y += p.speed;
      p.x += p.drift;
      if (p.y > 1.04) {
        p.y = -0.06 - Math.random() * 0.15; // 断断续续的间隔感
        p.x = Math.random();
      }
      if (p.x < 0) p.x = 1;
      const sx = p.x * w;
      const sy = p.y * h;
      ctx.strokeStyle = `rgba(226, 236, 246, ${p.alpha.toFixed(3)})`;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(sx + p.drift * w * 1.4, sy + p.len);
      ctx.stroke();
    }
    ctx.restore();
  }

  return {
    init,
    render,
    updateState(patch) {
      Object.assign(state, patch);
    },
    toggleRain() {
      state.rainEnabled = !state.rainEnabled;
      return state.rainEnabled;
    }
  };
})();
