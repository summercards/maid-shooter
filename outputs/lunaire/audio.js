/* Lunaire Audio Engine — 无依赖 Web Audio 音频引擎
 * 单个 AudioContext，全部失败静默不阻塞游戏。
 * 暴露 window.Sound = { init, setMuted, shot, hit, kill, dash, reload,
 *                       nova, hurt, boss, win, click, setIntensity }
 */
(function (global) {
  'use strict';

  var ctx = null;          // 唯一 AudioContext
  var master = null;       // 主增益(兼 mute) -> destination
  var noiseBuf = null;     // 缓存噪声缓冲
  var muted = false;
  var intensity = 0;       // 战斗强度 0..1
  var ambientOn = false;
  var ambientTimer = null;
  var step = 0;

  /* ---------- 基础工具 ---------- */
  function ensureCtx() {
    if (ctx) return ctx;
    try {
      var AC = global.AudioContext || global.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = muted ? 0 : 0.9;
      master.connect(ctx.destination);
      noiseBuf = makeNoise();
    } catch (e) { ctx = null; }
    return ctx;
  }

  function makeNoise() {
    try {
      var len = Math.floor(ctx.sampleRate * 1.0);
      var buf = ctx.createBuffer(1, len, ctx.sampleRate);
      var d = buf.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      return buf;
    } catch (e) { return null; }
  }

  function noiseSource() {
    var s = ctx.createBufferSource();
    if (noiseBuf) { s.buffer = noiseBuf; s.loop = true; }
    return s;
  }

  // 任意 API 调用时若 context 挂起，尝试恢复（非阻塞）
  function wake() {
    if (ctx && ctx.state === 'suspended') {
      try { ctx.resume(); } catch (e) {}
    }
  }

  // 包裹一次性音效：ctx 不存在或异常都静默
  function safe(fn) {
    if (!ctx) return;
    wake();
    try { fn(); } catch (e) {}
  }

  // 通用包络音
  function tone(o) {
    var t = ctx.currentTime;
    var osc = ctx.createOscillator();
    osc.type = o.type || 'sine';
    osc.frequency.setValueAtTime(o.freq, t);
    if (o.freqEnd) osc.frequency.exponentialRampToValueAtTime(Math.max(1, o.freqEnd), t + o.dur);
    var g = ctx.createGain();
    var peak = (o.peak != null) ? o.peak : 0.2;
    var atk = (o.attack != null) ? o.attack : 0.005;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + atk);
    g.gain.exponentialRampToValueAtTime(0.0001, t + o.dur);
    osc.connect(g);
    g.connect(o.dest || master);
    osc.start(t);
    osc.stop(t + o.dur + 0.02);
  }

  // 钟声/泛音（单振荡器，长衰减）
  function bell(freq, dur, peak, delay) {
    var t = ctx.currentTime + (delay || 0);
    var o = ctx.createOscillator();
    o.type = 'sine';
    o.frequency.value = freq;
    var g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, peak), t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g);
    g.connect(master);
    o.start(t);
    o.stop(t + dur + 0.05);
  }

  // 机械短击（噪声带通）
  function clickAt(t, freq, peak, dur) {
    var n = noiseSource();
    var bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = freq;
    bp.Q.value = 3;
    var g = ctx.createGain();
    g.gain.setValueAtTime(peak, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    n.connect(bp);
    bp.connect(g);
    g.connect(master);
    n.start(t);
    n.stop(t + dur + 0.02);
  }

  /* ---------- 公共音效 ---------- */

  // 厚重机枪：低频砰 + 过滤噪声体 + 高频机械瞬态，低增益可承受 14发/秒
  function shot() {
    if (!ctx) return;
    safe(function () {
      var t = ctx.currentTime;
      // 低频砰
      var osc = ctx.createOscillator();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(140, t);
      osc.frequency.exponentialRampToValueAtTime(60, t + 0.08);
      var g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.18, t + 0.005);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.1);
      osc.connect(g); g.connect(master);
      osc.start(t); osc.stop(t + 0.12);
      // 过滤噪声体（厚）
      var n = noiseSource();
      var lp = ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.setValueAtTime(1800, t);
      lp.frequency.exponentialRampToValueAtTime(400, t + 0.09);
      var ng = ctx.createGain();
      ng.gain.setValueAtTime(0.11, t);
      ng.gain.exponentialRampToValueAtTime(0.0001, t + 0.09);
      n.connect(lp); lp.connect(ng); ng.connect(master);
      n.start(t); n.stop(t + 0.1);
      // 高频机械瞬态
      var h = noiseSource();
      var hp = ctx.createBiquadFilter();
      hp.type = 'highpass';
      hp.frequency.value = 3000;
      var hg = ctx.createGain();
      hg.gain.setValueAtTime(0.05, t);
      hg.gain.exponentialRampToValueAtTime(0.0001, t + 0.03);
      h.connect(hp); hp.connect(hg); hg.connect(master);
      h.start(t); h.stop(t + 0.04);
    });
  }

  // 墨水柔脆命中
  function hit() {
    safe(function () {
      var t = ctx.currentTime;
      tone({ type: 'sine', freq: 880, freqEnd: 660, dur: 0.12, peak: 0.11, attack: 0.003 });
      var n = noiseSource();
      var bp = ctx.createBiquadFilter();
      bp.type = 'bandpass'; bp.frequency.value = 2000; bp.Q.value = 2;
      var ng = ctx.createGain();
      ng.gain.setValueAtTime(0.06, t);
      ng.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);
      n.connect(bp); bp.connect(ng); ng.connect(master);
      n.start(t); n.stop(t + 0.06);
    });
  }

  // 墨水脆裂击杀（更亮更大）
  function kill() {
    safe(function () {
      tone({ type: 'sine', freq: 990, freqEnd: 520, dur: 0.22, peak: 0.15, attack: 0.003 });
      tone({ type: 'triangle', freq: 1480, freqEnd: 740, dur: 0.18, peak: 0.07, attack: 0.003 });
    });
  }

  // 冲刺气声扫频
  function dash() {
    safe(function () {
      var t = ctx.currentTime;
      var n = noiseSource();
      var bp = ctx.createBiquadFilter();
      bp.type = 'bandpass';
      bp.frequency.setValueAtTime(300, t);
      bp.frequency.exponentialRampToValueAtTime(2400, t + 0.18);
      bp.Q.value = 1.5;
      var g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.12, t + 0.03);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.22);
      n.connect(bp); bp.connect(g); g.connect(master);
      n.start(t); n.stop(t + 0.24);
    });
  }

  // 换弹双机械声
  function reload() {
    safe(function () {
      var t = ctx.currentTime;
      clickAt(t, 1500, 0.07, 0.04);
      clickAt(t + 0.14, 1100, 0.09, 0.05);
    });
  }

  // 月光技能：渐扩散柔光垫 + 上升滤波 + 高音微光
  function nova() {
    safe(function () {
      var t = ctx.currentTime;
      var dur = 1.6;
      var bus = ctx.createGain();
      bus.gain.setValueAtTime(0.0001, t);
      bus.gain.exponentialRampToValueAtTime(0.18, t + 0.5);
      bus.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      var lp = ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.setValueAtTime(400, t);
      lp.frequency.exponentialRampToValueAtTime(4000, t + dur * 0.7);
      bus.connect(lp); lp.connect(master);
      [220, 277.18, 329.63, 440].forEach(function (f, i) {
        var o = ctx.createOscillator();
        o.type = 'sine';
        o.frequency.value = f;
        o.detune.value = (i - 1.5) * 6;
        o.connect(bus);
        o.start(t); o.stop(t + dur + 0.05);
      });
      var sh = ctx.createOscillator();
      sh.type = 'sine';
      sh.frequency.setValueAtTime(1320, t);
      sh.frequency.exponentialRampToValueAtTime(2640, t + dur * 0.6);
      var shg = ctx.createGain();
      shg.gain.setValueAtTime(0.0001, t);
      shg.gain.exponentialRampToValueAtTime(0.05, t + 0.4);
      shg.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      sh.connect(shg); shg.connect(master);
      sh.start(t); sh.stop(t + dur + 0.05);
    });
  }

  // 受伤：下行锯齿（经低通柔化）
  function hurt() {
    safe(function () {
      var t = ctx.currentTime;
      var o = ctx.createOscillator();
      o.type = 'sawtooth';
      o.frequency.setValueAtTime(320, t);
      o.frequency.exponentialRampToValueAtTime(120, t + 0.25);
      var lp = ctx.createBiquadFilter();
      lp.type = 'lowpass'; lp.frequency.value = 900;
      var g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.13, t + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.25);
      o.connect(lp); lp.connect(g); g.connect(master);
      o.start(t); o.stop(t + 0.27);
    });
  }

  // Boss 低沉钟声（多泛音长衰减）
  function boss() {
    safe(function () {
      bell(110, 1.8, 0.22, 0);
      bell(110 * 2.01, 1.4, 0.08, 0);
      bell(110 * 2.76, 1.0, 0.05, 0);
      bell(110 * 3.9, 0.8, 0.03, 0);
    });
  }

  // 胜利：优雅五音符琶音
  function win() {
    safe(function () {
      var notes = [523.25, 659.25, 783.99, 1046.5, 1318.5];
      notes.forEach(function (f, i) {
        var t = ctx.currentTime + i * 0.16;
        var o = ctx.createOscillator(); o.type = 'sine'; o.frequency.value = f;
        var o2 = ctx.createOscillator(); o2.type = 'triangle'; o2.frequency.value = f * 2;
        var g = ctx.createGain();
        g.gain.setValueAtTime(0.0001, t);
        g.gain.exponentialRampToValueAtTime(0.16, t + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, t + 0.5);
        var g2 = ctx.createGain(); g2.gain.value = 0.04;
        o.connect(g); g.connect(master);
        o2.connect(g2); g2.connect(g);
        o.start(t); o.stop(t + 0.55);
        o2.start(t); o2.stop(t + 0.55);
      });
    });
  }

  // UI 点击
  function click() {
    safe(function () {
      tone({ type: 'square', freq: 1200, dur: 0.04, peak: 0.05, attack: 0.001 });
    });
  }

  /* ---------- 背景：dark gothic 3/4 氛围 ---------- */
  function scheduleAmbient() {
    if (!ambientOn) return;
    var period = 1150 - intensity * 550; // 强度越高节拍越紧
    ambientTimer = global.setTimeout(function () {
      if (ctx && !muted) playAmbientStep(step);
      step++;
      scheduleAmbient();
    }, period);
  }

  function playAmbientStep(s) {
    var beat = s % 3;
    var t = ctx.currentTime;
    if (beat === 0) {
      // 柔和 gothic 和弦钟声
      bell(220, 2.2, 0.05, 0);
      if (Math.floor(s / 3) % 2 === 0) bell(261.63, 2.0, 0.035, 0);
      else bell(329.63, 2.0, 0.035, 0);
    } else if (beat === 2) {
      bell(440, 1.4, 0.03, 0);
    }
    // 战斗心跳：随强度增强
    var ib = intensity;
    if (ib > 0.05) {
      var k = ctx.createOscillator();
      k.type = 'sine';
      k.frequency.setValueAtTime(90, t);
      k.frequency.exponentialRampToValueAtTime(45, t + 0.12);
      var kg = ctx.createGain();
      var kp = 0.04 + ib * 0.10;
      kg.gain.setValueAtTime(0.0001, t);
      kg.gain.exponentialRampToValueAtTime(kp, t + 0.01);
      kg.gain.exponentialRampToValueAtTime(0.0001, t + 0.18);
      k.connect(kg); kg.connect(master);
      k.start(t); k.stop(t + 0.2);
    }
  }

  /* ---------- 公开 API ---------- */
  function init() {
    ensureCtx();
    if (!ctx) return;
    if (ctx.state === 'suspended') { try { ctx.resume(); } catch (e) {} }
    if (!ambientOn) { ambientOn = true; scheduleAmbient(); }
  }

  function setMuted(m) {
    muted = !!m;
    if (master) {
      try {
        master.gain.setTargetAtTime(muted ? 0 : 0.9, ctx.currentTime, 0.02);
      } catch (e) { master.gain.value = muted ? 0 : 0.9; }
    }
  }

  function setIntensity(n) {
    intensity = Math.max(0, Math.min(1, n));
  }

  global.Sound = {
    init: init,
    setMuted: setMuted,
    shot: shot,
    hit: hit,
    kill: kill,
    dash: dash,
    reload: reload,
    nova: nova,
    hurt: hurt,
    boss: boss,
    win: win,
    click: click,
    setIntensity: setIntensity
  };
})(typeof window !== 'undefined' ? window : this);
