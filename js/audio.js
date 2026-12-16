/* Web Audio 实时合成雨夜环境白噪音（轻柔低通滤波雨声 + 极远暗雷起伏，零外链依赖） */

window.RainAmbience = (function () {
  let ctx = null;
  let lpFilter = null;
  let masterGain = null;
  let playing = false;
  let pausedForVideo = false;
  let thunderTimer = null;
  let intensity = "night";

  const LEVEL = {
    off: { gain: 0.0001, freq: 600 },
    drizzle: { gain: 0.14, freq: 880 },
    night: { gain: 0.28, freq: 1180 },
    storm: { gain: 0.44, freq: 1680 }
  };

  function buildGraph() {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return false;
    ctx = new AudioCtx();

    const bufferSize = ctx.sampleRate * 3;
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);

    // 粉红噪声近似，避免刺耳高频嘶声
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    for (let i = 0; i < bufferSize; i++) {
      const white = Math.random() * 2 - 1;
      b0 = 0.99886 * b0 + white * 0.0555179;
      b1 = 0.99332 * b1 + white * 0.0750759;
      b2 = 0.96900 * b2 + white * 0.1538520;
      b3 = 0.86650 * b3 + white * 0.3104856;
      b4 = 0.55000 * b4 + white * 0.5329522;
      b5 = -0.7616 * b5 - white * 0.0168980;
      data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.08;
      b6 = white * 0.115926;
    }

    const noise = ctx.createBufferSource();
    noise.buffer = buffer;
    noise.loop = true;

    const lp = ctx.createBiquadFilter();
    lp.type = "lowpass";
    lp.frequency.value = LEVEL[intensity].freq;
    lp.Q.value = 0.45;
    lpFilter = lp;

    const hp = ctx.createBiquadFilter();
    hp.type = "highpass";
    hp.frequency.value = 190;

    // 轻微慢速风声调制
    const lfo = ctx.createOscillator();
    const lfoGain = ctx.createGain();
    lfo.type = "sine";
    lfo.frequency.value = 0.085;
    lfoGain.gain.value = 220;
    lfo.connect(lfoGain);
    lfoGain.connect(lp.frequency);

    masterGain = ctx.createGain();
    masterGain.gain.value = 0.0001;

    noise.connect(hp);
    hp.connect(lp);
    lp.connect(masterGain);
    masterGain.connect(ctx.destination);

    noise.start();
    lfo.start();
    return true;
  }

  function fadeTo(target, sec) {
    if (!ctx || !masterGain) return;
    const now = ctx.currentTime;
    masterGain.gain.cancelScheduledValues(now);
    masterGain.gain.setValueAtTime(Math.max(0.0001, masterGain.gain.value), now);
    masterGain.gain.exponentialRampToValueAtTime(Math.max(0.0001, target), now + sec);
  }

  function scheduleThunder() {
    clearTimeout(thunderTimer);
    thunderTimer = setTimeout(() => {
      if (playing && !pausedForVideo && ctx && masterGain) {
        const rumble = ctx.createOscillator();
        const g = ctx.createGain();
        const f = ctx.createBiquadFilter();
        rumble.type = "triangle";
        rumble.frequency.value = 44 + Math.random() * 14;
        f.type = "lowpass";
        f.frequency.value = 110;
        g.gain.setValueAtTime(0.0001, ctx.currentTime);
        g.gain.exponentialRampToValueAtTime(0.045, ctx.currentTime + 0.8);
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 4.2);
        rumble.connect(f);
        f.connect(g);
        g.connect(ctx.destination);
        rumble.start();
        rumble.stop(ctx.currentTime + 4.4);
      }
      if (playing) scheduleThunder();
    }, 16000 + Math.random() * 14000);
  }

  return {
    isPlaying: () => playing,
    toggle() {
      if (!ctx) {
        const ok = buildGraph();
        if (!ok) return false;
      }
      if (ctx.state === "suspended") ctx.resume();
      playing = !playing;
      if (playing && !pausedForVideo) {
        fadeTo(LEVEL[intensity].gain, 1.1);
        scheduleThunder();
      } else {
        fadeTo(0.0001, 0.5);
        clearTimeout(thunderTimer);
      }
      return playing;
    },
    setIntensity(mode) {
      if (!LEVEL[mode]) return;
      intensity = mode;
      if (lpFilter && ctx) {
        lpFilter.frequency.setTargetAtTime(LEVEL[mode].freq, ctx.currentTime, 0.35);
      }
      if (playing && !pausedForVideo) {
        fadeTo(LEVEL[mode].gain, 0.65);
      }
    },
    duckForVideo(shouldDuck) {
      pausedForVideo = shouldDuck;
      if (!ctx || !playing) return;
      if (shouldDuck) {
        fadeTo(0.0001, 0.35);
      } else {
        fadeTo(LEVEL[intensity].gain, 0.9);
      }
    }
  };
})();
