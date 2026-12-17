/* ============================================================================
 * 《雨烬》五态连续空间声学滤波与隔窗声场引擎 (js/spatial-audio.js)
 * ----------------------------------------------------------------------------
 * 零外部音频文件依赖，基于 Web Audio API 物理合成：
 * - Ring I  (55F 暗廊)   : 230Hz 低通幽闭走廊低频室温
 * - Ring II (55F 静室)   : 500Hz 双层钢化落地玻璃隔音闷雨声 + 玻璃水滴轻敲微脉冲
 *                          (支持右上角「推开窗缝」一键切至 8500Hz 高空真雨声)
 * - Ring III(高空俯冲)   : 13800Hz 全频狂风暴雨呼啸 + 俯冲风压频移
 * - Ring IV (1F 便利店)  : 随鼠标在左侧街头 (9200Hz 大雨) 与右侧店内 (580Hz 隔门闷雨 + 日光灯微鸣) 平滑声像过渡
 * - Ring V  (后巷裂隙)   : 1350Hz 金属屋檐空腔雨响与远空暗雷
 * ============================================================================ */

window.SpatialAudio = (function () {
  let ctx = null;
  let lpFilter = null;
  let hpFilter = null;
  let panner = null;
  let masterGain = null;
  let storeHumGain = null;

  let playing = false;
  let pausedForVideo = false;
  let windowCrackedOpen = false; // 55F 静室通风窗缝是否推开
  let currentRing = 1;
  let pointerRatioX = 0.5; // 0 左 .. 1 右
  let velocityBoost = 0;

  let thunderTimer = null;
  let dropletTimer = null;

  function buildGraph() {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return false;
    ctx = new AudioCtx();

    // 4 秒双声道去相关立体声粉红雨噪，空间包裹感自然不刺耳
    const len = ctx.sampleRate * 4;
    const buf = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const data = buf.getChannelData(ch);
      let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (let i = 0; i < len; i++) {
        const white = Math.random() * 2 - 1;
        b0 = 0.99886 * b0 + white * 0.0555179;
        b1 = 0.99332 * b1 + white * 0.0750759;
        b2 = 0.96900 * b2 + white * 0.1538520;
        b3 = 0.86650 * b3 + white * 0.3104856;
        b4 = 0.55000 * b4 + white * 0.5329522;
        b5 = -0.7616 * b5 - white * 0.0168980;
        data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.072;
        b6 = white * 0.115926;
      }
    }

    const rainSrc = ctx.createBufferSource();
    rainSrc.buffer = buf;
    rainSrc.loop = true;

    hpFilter = ctx.createBiquadFilter();
    hpFilter.type = "highpass";
    hpFilter.frequency.value = 130;

    lpFilter = ctx.createBiquadFilter();
    lpFilter.type = "lowpass";
    lpFilter.frequency.value = 500;
    lpFilter.Q.value = 0.55;

    // 缓慢高空风压呼吸调制
    const windLfo = ctx.createOscillator();
    const windGain = ctx.createGain();
    windLfo.type = "sine";
    windLfo.frequency.value = 0.09;
    windGain.gain.value = 85;
    windLfo.connect(windGain);
    windGain.connect(lpFilter.frequency);

    panner = ctx.createStereoPanner ? ctx.createStereoPanner() : null;

    masterGain = ctx.createGain();
    masterGain.gain.value = 0.0001;

    rainSrc.connect(hpFilter);
    hpFilter.connect(lpFilter);
    if (panner) {
      lpFilter.connect(panner);
      panner.connect(masterGain);
    } else {
      lpFilter.connect(masterGain);
    }
    masterGain.connect(ctx.destination);

    // 第四环便利店室内极轻微日光灯镇流器温暖室温（仅鼠标移入右侧玻璃门内时极低音量浮现）
    const humOsc = ctx.createOscillator();
    const humFilter = ctx.createBiquadFilter();
    storeHumGain = ctx.createGain();
    humOsc.type = "triangle";
    humOsc.frequency.value = 120;
    humFilter.type = "lowpass";
    humFilter.frequency.value = 260;
    storeHumGain.gain.value = 0.0001;
    humOsc.connect(humFilter);
    humFilter.connect(storeHumGain);
    storeHumGain.connect(ctx.destination);

    rainSrc.start();
    windLfo.start();
    humOsc.start();
    return true;
  }

  function applySpatialTargets() {
    if (!ctx || !lpFilter || !masterGain || !playing || pausedForVideo) return;
    const now = ctx.currentTime;

    let targetFreq = 520;
    let targetHp = 130;
    let targetGain = 0.26;
    let targetPan = 0;
    let targetHum = 0.0001;

    if (currentRing === 0) {
      // Ring I: 55F 玄关暗廊（隔着门缝与客厅双层阻隔）
      targetFreq = 250;
      targetHp = 95;
      targetGain = 0.16;
    } else if (currentRing === 1) {
      // Ring II: 55F 高层静室（右侧落地窗隔音闷雨 vs 推开窗缝清脆雨声）
      targetFreq = windowCrackedOpen ? 8400 : 520;
      targetHp = windowCrackedOpen ? 185 : 115;
      targetGain = windowCrackedOpen ? 0.36 : 0.25;
      targetPan = 0.14; // 雨声略偏右侧落地玻璃幕墙方位！
    } else if (currentRing === 2) {
      // Ring III: 首尔摩天楼高空垂直俯冲
      targetFreq = Math.min(15000, 11500 + velocityBoost * 2400);
      targetHp = 240;
      targetGain = 0.42;
      targetPan = 0;
    } else if (currentRing === 3) {
      // Ring IV: 1F 便利店玻璃门内外双生（左街头大雨 <-> 右店内隔门闷雨）
      const indoorFactor = Math.max(0, Math.min(1, (pointerRatioX - 0.35) / 0.38));
      targetFreq = 9200 * (1 - indoorFactor) + 560 * indoorFactor;
      targetHp = 210 * (1 - indoorFactor) + 120 * indoorFactor;
      targetGain = 0.38 * (1 - indoorFactor) + 0.20 * indoorFactor;
      targetPan = -0.22 * (1 - indoorFactor) + 0.12 * indoorFactor;
      targetHum = indoorFactor > 0.3 ? 0.0065 * indoorFactor : 0.0001;
    } else {
      // Ring V: 便利店后巷撕裂卷帘门
      targetFreq = 1480;
      targetHp = 165;
      targetGain = 0.29;
    }

    lpFilter.frequency.setTargetAtTime(targetFreq, now, 0.22);
    hpFilter.frequency.setTargetAtTime(targetHp, now, 0.22);
    masterGain.gain.setTargetAtTime(Math.max(0.0001, targetGain), now, 0.28);
    if (panner) panner.pan.setTargetAtTime(targetPan, now, 0.25);
    if (storeHumGain) storeHumGain.gain.setTargetAtTime(targetHum, now, 0.3);
  }

  // 55F 钢化落地窗偶发大水滴轻敲共振微响
  function scheduleGlassDroplet() {
    clearTimeout(dropletTimer);
    dropletTimer = setTimeout(() => {
      if (playing && !pausedForVideo && ctx && (currentRing === 1 || currentRing === 3)) {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        const now = ctx.currentTime;
        osc.type = "sine";
        const baseF = 620 + Math.random() * 480;
        osc.frequency.setValueAtTime(baseF, now);
        osc.frequency.exponentialRampToValueAtTime(baseF * 0.55, now + 0.055);
        g.gain.setValueAtTime(0.0001, now);
        g.gain.linearRampToValueAtTime(0.016, now + 0.006);
        g.gain.exponentialRampToValueAtTime(0.0001, now + 0.075);
        osc.connect(g);
        g.connect(ctx.destination);
        osc.start(now);
        osc.stop(now + 0.08);
      }
      if (playing) scheduleGlassDroplet();
    }, 900 + Math.random() * 2200);
  }

  // 远空云层沉闷雷鸣（联动画面微闪，照亮 55F 左侧怪物边缘轮廓光）
  function scheduleThunder(onFlashCallback) {
    clearTimeout(thunderTimer);
    thunderTimer = setTimeout(() => {
      if (playing && !pausedForVideo && ctx) {
        const now = ctx.currentTime;
        const rumble = ctx.createOscillator();
        const f = ctx.createBiquadFilter();
        const g = ctx.createGain();
        rumble.type = "triangle";
        rumble.frequency.setValueAtTime(42 + Math.random() * 12, now);
        f.type = "lowpass";
        f.frequency.value = currentRing === 2 ? 155 : 96;
        const peak = currentRing === 2 ? 0.065 : 0.038;
        g.gain.setValueAtTime(0.0001, now);
        g.gain.exponentialRampToValueAtTime(peak, now + 0.65);
        g.gain.exponentialRampToValueAtTime(0.0001, now + 4.4);
        rumble.connect(f);
        f.connect(g);
        g.connect(ctx.destination);
        rumble.start(now);
        rumble.stop(now + 4.6);
        if (typeof onFlashCallback === "function") onFlashCallback();
      }
      if (playing) scheduleThunder(onFlashCallback);
    }, 13000 + Math.random() * 13000);
  }

  let flashCb = null;

  return {
    isPlaying: () => playing,
    isWindowOpen: () => windowCrackedOpen,
    onThunderFlash(cb) {
      flashCb = cb;
    },
    toggle() {
      if (!ctx) {
        if (!buildGraph()) return false;
      }
      if (ctx.state === "suspended") ctx.resume();
      playing = !playing;
      if (playing && !pausedForVideo) {
        applySpatialTargets();
        scheduleGlassDroplet();
        scheduleThunder(flashCb);
      } else if (ctx && masterGain) {
        masterGain.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.2);
        if (storeHumGain) storeHumGain.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.2);
        clearTimeout(dropletTimer);
        clearTimeout(thunderTimer);
      }
      return playing;
    },
    toggleWindowSeam() {
      windowCrackedOpen = !windowCrackedOpen;
      if (!playing) {
        this.toggle();
      } else {
        applySpatialTargets();
      }
      return windowCrackedOpen;
    },
    setSpatialContext({ ringIndex, pointerXRatio, velocity = 0 }) {
      if (typeof ringIndex === "number") currentRing = ringIndex;
      if (typeof pointerXRatio === "number") pointerRatioX = pointerXRatio;
      velocityBoost = Math.min(1.5, Math.abs(velocity) * 0.04);
      applySpatialTargets();
    },
    duckForVideo(shouldDuck) {
      pausedForVideo = shouldDuck;
      if (!ctx || !playing) return;
      if (shouldDuck) {
        masterGain.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.2);
        if (storeHumGain) storeHumGain.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.2);
      } else {
        applySpatialTargets();
      }
    }
  };
})();

// 兼容独立角色档案页的旧接口调用
window.RainAmbience = {
  isPlaying: () => window.SpatialAudio.isPlaying(),
  toggle: () => window.SpatialAudio.toggle(),
  setIntensity: () => {},
  duckForVideo: (d) => window.SpatialAudio.duckForVideo(d)
};
