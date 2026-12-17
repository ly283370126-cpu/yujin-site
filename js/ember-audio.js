/* ============================================================================
 * 《雨烬 RAIN EMBER》三区自适应空间声场引擎 (js/ember-audio.js)
 * ----------------------------------------------------------------------------
 * 纯 WebAudio 实时合成，零外部音频文件依赖：
 * - 总览态：末日低频闷雷 + 细胞生物电嗡鸣 + 怪物撕裂低频冲击
 * - 贫民区：高密暴雨冲刷卷帘门 + 燃烧余烬噼啪
 * - 富人区（载歌载舞）：隔绝暴雨的奢华暗黑 3/4 拍大提琴/圆舞曲弦乐律动！
 * ============================================================================ */

window.EmberAudio = (function () {
  let ctx = null;
  let playing = false;
  let zone = "overview";

  let masterGain = null;
  let rainGain = null;
  let rainFilter = null;
  let droneGain = null;
  let waltzGain = null;
  let waltzTimer = null;
  let waltzStep = 0;

  // D 小调暗黑奢华华尔兹和弦进行（3/4 拍：重 - 轻 - 轻）
  const WALTZ_PROGRESSION = [
    [146.83, 220.00, 293.66, 349.23], // Dm
    [130.81, 196.00, 261.63, 329.63], // C
    [116.54, 174.61, 233.08, 293.66], // Bb
    [110.00, 164.81, 220.00, 277.18]  // A7
  ];

  function setupGraph() {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return false;
    ctx = new AudioCtx();

    masterGain = ctx.createGain();
    masterGain.gain.value = 0.0001;
    masterGain.connect(ctx.destination);

    // 1. 暴雨白噪声 + 滤波器（随区域动态开关隔音）
    const bufLen = ctx.sampleRate * 3;
    const noiseBuf = ctx.createBuffer(1, bufLen, ctx.sampleRate);
    const ch = noiseBuf.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < bufLen; i++) {
      const w = Math.random() * 2 - 1;
      b0 = 0.997 * b0 + w * 0.029;
      b1 = 0.985 * b1 + w * 0.032;
      b2 = 0.950 * b2 + w * 0.048;
      ch[i] = (b0 + b1 + b2 + w * 0.14) * 0.48;
    }
    const noiseSrc = ctx.createBufferSource();
    noiseSrc.buffer = noiseBuf;
    noiseSrc.loop = true;

    rainFilter = ctx.createBiquadFilter();
    rainFilter.type = "bandpass";
    rainFilter.frequency.value = 1100;
    rainFilter.Q.value = 0.55;

    rainGain = ctx.createGain();
    rainGain.gain.value = 0.28;

    noiseSrc.connect(rainFilter);
    rainFilter.connect(rainGain);
    rainGain.connect(masterGain);
    noiseSrc.start();

    // 2. 细胞生物电与末日深渊低频持续音
    const osc1 = ctx.createOscillator();
    osc1.type = "sine";
    osc1.frequency.value = 54;
    const osc2 = ctx.createOscillator();
    osc2.type = "triangle";
    osc2.frequency.value = 108.5;
    const droneFilter = ctx.createBiquadFilter();
    droneFilter.type = "lowpass";
    droneFilter.frequency.value = 180;

    droneGain = ctx.createGain();
    droneGain.gain.value = 0.18;

    osc1.connect(droneFilter);
    osc2.connect(droneFilter);
    droneFilter.connect(droneGain);
    droneGain.connect(masterGain);
    osc1.start();
    osc2.start();

    // 3. 富人区暗黑华尔兹母线
    waltzGain = ctx.createGain();
    waltzGain.gain.value = 0.001;
    waltzGain.connect(masterGain);

    startWaltzSequencer();
    return true;
  }

  function playWaltzNote(freq, dur, vol, type = "triangle") {
    if (!ctx || !playing) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const flt = ctx.createBiquadFilter();
    const g = ctx.createGain();

    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    flt.type = "lowpass";
    flt.frequency.setValueAtTime(1400, now);

    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(vol, now + 0.045);
    g.gain.exponentialRampToValueAtTime(0.0001, now + dur);

    osc.connect(flt);
    flt.connect(g);
    g.connect(waltzGain);

    osc.start(now);
    osc.stop(now + dur + 0.05);
  }

  function startWaltzSequencer() {
    if (waltzTimer) clearInterval(waltzTimer);
    waltzTimer = setInterval(() => {
      if (!playing || !ctx) return;
      const bar = Math.floor(waltzStep / 3) % WALTZ_PROGRESSION.length;
      const beat = waltzStep % 3; // 0 = 重拍低音, 1/2 = 轻盈和弦
      const chord = WALTZ_PROGRESSION[bar];
      if (beat === 0) {
        playWaltzNote(chord[0], 0.95, 0.22, "sawtooth");
        playWaltzNote(chord[3] * 2, 0.65, 0.09, "sine");
      } else {
        playWaltzNote(chord[1], 0.42, 0.11, "triangle");
        playWaltzNote(chord[2], 0.42, 0.11, "triangle");
      }
      waltzStep++;
    }, 460);
  }

  function applyZoneMix() {
    if (!ctx || !playing) return;
    const now = ctx.currentTime;
    if (zone === "slum") {
      rainFilter.frequency.setTargetAtTime(1650, now, 0.4);
      rainGain.gain.setTargetAtTime(0.46, now, 0.4);
      droneGain.gain.setTargetAtTime(0.16, now, 0.4);
      waltzGain.gain.setTargetAtTime(0.001, now, 0.35);
    } else if (zone === "rich" || zone === "rich_window") {
      // 富人区室内：大幅隔绝暴雨，奏响奢华暗黑圆舞曲！
      rainFilter.frequency.setTargetAtTime(340, now, 0.5);
      rainGain.gain.setTargetAtTime(0.06, now, 0.5);
      droneGain.gain.setTargetAtTime(0.05, now, 0.5);
      waltzGain.gain.setTargetAtTime(0.42, now, 0.45);
    } else {
      // 总览 / 母体：深沉低频压迫 + 暴雨 + 隐约远方富人区舞乐回声
      rainFilter.frequency.setTargetAtTime(980, now, 0.4);
      rainGain.gain.setTargetAtTime(0.28, now, 0.4);
      droneGain.gain.setTargetAtTime(0.22, now, 0.4);
      waltzGain.gain.setTargetAtTime(0.055, now, 0.45);
    }
  }

  function triggerTearImpact() {
    if (!ctx || !playing) return;
    if (zone === "rich") return; // 富人区双层隔音屏蔽下城轰鸣！
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(98, now);
    osc.frequency.exponentialRampToValueAtTime(28, now + 0.55);
    g.gain.setValueAtTime(zone === "slum" ? 0.36 : 0.22, now);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.65);
    osc.connect(g);
    g.connect(masterGain);
    osc.start(now);
    osc.stop(now + 0.7);
  }

  function toggle() {
    if (!ctx) {
      if (!setupGraph()) return false;
    }
    if (ctx.state === "suspended") ctx.resume();
    playing = !playing;
    const now = ctx.currentTime;
    masterGain.gain.setTargetAtTime(playing ? 0.85 : 0.0001, now, 0.25);
    if (playing) applyZoneMix();
    return playing;
  }

  function setZone(z) {
    zone = z;
    applyZoneMix();
  }

  return {
    toggle,
    setZone,
    triggerTearImpact,
    isPlaying: () => playing
  };
})();
