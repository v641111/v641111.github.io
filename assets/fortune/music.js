// Generative background music in a Minnan / Nanyin mood, made with Web Audio:
// a low drone, a breathy dongxiao-like flute, plucked pipa notes with the
// occasional tremolo, and the paiban clapper marking phrases. No audio files.
let ctx, master, verb, dry, on = false, timer = null, mood = "plaza";
// D gong pentatonic (D E F# A B) across three octaves
const SCALE = [146.83, 164.81, 185.0, 220.0, 246.94, 293.66, 329.63, 369.99, 440.0, 493.88, 587.33, 659.25];

function impulse(sec = 3.2) {
  const n = ctx.sampleRate * sec, b = ctx.createBuffer(2, n, ctx.sampleRate);
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 2.6); }
  return b;
}
function out(node, wet = .35) {
  const d = ctx.createGain(); d.gain.value = 1 - wet * .5; node.connect(d); d.connect(dry);
  const w = ctx.createGain(); w.gain.value = wet; node.connect(w); w.connect(verb);
}
function noiseBuf() {
  const b = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return b;
}
let NB;

function pluck(f, t, v = .22, len = 1.6) {
  const o = ctx.createOscillator(), o2 = ctx.createOscillator(), g = ctx.createGain(), lp = ctx.createBiquadFilter();
  o.type = "triangle"; o2.type = "sawtooth";
  o.frequency.setValueAtTime(f * 1.012, t); o.frequency.exponentialRampToValueAtTime(f, t + .04);
  o2.frequency.value = f * 2.001;
  lp.type = "lowpass"; lp.frequency.setValueAtTime(f * 9, t); lp.frequency.exponentialRampToValueAtTime(f * 2, t + len * .6); lp.Q.value = 2;
  const g2 = ctx.createGain(); g2.gain.value = .18;
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .004); g.gain.exponentialRampToValueAtTime(.001, t + len);
  o.connect(lp); o2.connect(g2); g2.connect(lp); lp.connect(g); out(g, .3);
  o.start(t); o2.start(t); o.stop(t + len + .05); o2.stop(t + len + .05);
}
function tremolo(f, t, dur) { for (let k = 0; k < dur / .07; k++) pluck(f, t + k * .07, .07 + .05 * Math.sin(k / 3), .35); }

function flute(f, t, dur, v = .07) {
  const o = ctx.createOscillator(), g = ctx.createGain(), vib = ctx.createOscillator(), vg = ctx.createGain();
  o.type = "sine"; o.frequency.value = f;
  vib.frequency.value = 5.2; vg.gain.setValueAtTime(0, t); vg.gain.linearRampToValueAtTime(f * .008, t + dur * .5);
  vib.connect(vg); vg.connect(o.frequency);
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .25); g.gain.setValueAtTime(v, t + dur - .4); g.gain.linearRampToValueAtTime(0, t + dur);
  o.connect(g); out(g, .55);
  // breath
  const n = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), ng = ctx.createGain();
  n.buffer = NB; n.loop = true; bp.type = "bandpass"; bp.frequency.value = f * 2; bp.Q.value = 6;
  ng.gain.setValueAtTime(0, t); ng.gain.linearRampToValueAtTime(v * .35, t + .15); ng.gain.linearRampToValueAtTime(v * .12, t + dur * .6); ng.gain.linearRampToValueAtTime(0, t + dur);
  n.connect(bp); bp.connect(ng); out(ng, .6);
  o.start(t); vib.start(t); n.start(t); o.stop(t + dur + .1); vib.stop(t + dur + .1); n.stop(t + dur + .1);
}
function clap(t, v = .25) {
  const n = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = NB; bp.type = "bandpass"; bp.frequency.value = 2400; bp.Q.value = 3;
  g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.001, t + .09);
  n.connect(bp); bp.connect(g); out(g, .4); n.start(t); n.stop(t + .1);
}
export function bell(f = 392, v = .25) {
  if (!ctx || !on) return;
  const t = ctx.currentTime;
  [1, 2.76, 5.4].forEach((m, i) => {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.value = f * m; g.gain.setValueAtTime(v / (i + 1), t); g.gain.exponentialRampToValueAtTime(.0008, t + 4 / (i + 1));
    o.connect(g); out(g, .6); o.start(t); o.stop(t + 4.2);
  });
}
export function clack() {
  if (!ctx || !on) return;
  const t = ctx.currentTime;
  for (const [dt, f] of [[0, 1700], [.07, 2100], [.16, 1900]]) {
    const n = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), g = ctx.createGain();
    n.buffer = NB; bp.type = "bandpass"; bp.frequency.value = f; bp.Q.value = 9;
    g.gain.setValueAtTime(.5, t + dt); g.gain.exponentialRampToValueAtTime(.001, t + dt + .06);
    n.connect(bp); bp.connect(g); out(g, .25); n.start(t + dt); n.stop(t + dt + .08);
  }
}
export function rattle() { if (ctx && on) clap(ctx.currentTime, .12); }

let drone;
function startDrone() {
  drone = [];
  for (const [f, v] of [[73.42, .05], [110, .035], [146.83, .02]]) {
    const o = ctx.createOscillator(), g = ctx.createGain(), l = ctx.createOscillator(), lg = ctx.createGain();
    o.type = "sine"; o.frequency.value = f; l.frequency.value = .07 + Math.random() * .05; lg.gain.value = v * .4;
    l.connect(lg); lg.connect(g.gain); g.gain.value = v; o.connect(g); out(g, .5); o.start(); l.start(); drone.push(o, l);
  }
  // sea wash
  const n = ctx.createBufferSource(), lp = ctx.createBiquadFilter(), g = ctx.createGain(), l = ctx.createOscillator(), lg = ctx.createGain();
  n.buffer = NB; n.loop = true; lp.type = "lowpass"; lp.frequency.value = 500; g.gain.value = .025;
  l.frequency.value = .09; lg.gain.value = .02; l.connect(lg); lg.connect(g.gain);
  n.connect(lp); lp.connect(g); out(g, .3); n.start(); l.start(); drone.push(n, l);
}

let next = 0, phrase = 0, note = 5;
function schedule() {
  const ahead = ctx.currentTime + .6;
  while (next < ahead) {
    const beat = mood === "altar" ? 1.1 : .78;
    const t = next;
    if (phrase % 8 === 0) clap(t, .22);
    // pipa line: a slow walk on the pentatonic with held notes
    note = Math.max(3, Math.min(10, note + [-2, -1, -1, 0, 1, 1, 2][Math.floor(Math.random() * 7)]));
    const r = Math.random();
    if (r < .12) tremolo(SCALE[note], t, beat * 1.8);
    else if (r < .85) { pluck(SCALE[note], t, .2, 1.8); if (Math.random() < .3) pluck(SCALE[note - 1] || SCALE[note], t + beat * .5, .12, 1.2); }
    if (phrase % 4 === 0 && Math.random() < .7) flute(SCALE[Math.min(11, note + (Math.random() < .5 ? 2 : 0))] , t + beat * .3, beat * 3.6, mood === "altar" ? .05 : .065);
    if (phrase % 16 === 15) next += beat; // breathing room
    next += beat * (Math.random() < .25 ? 2 : 1);
    phrase++;
  }
}
export function setMood(m) { mood = m; }
export async function start() {
  if (!ctx) {
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    NB = noiseBuf();
    master = ctx.createGain(); master.gain.value = 0; master.connect(ctx.destination);
    const comp = ctx.createDynamicsCompressor(); comp.connect(master);
    dry = ctx.createGain(); dry.connect(comp);
    verb = ctx.createConvolver(); verb.buffer = impulse(); verb.connect(comp);
    startDrone();
  }
  await ctx.resume();
  on = true;
  master.gain.cancelScheduledValues(ctx.currentTime);
  master.gain.setTargetAtTime(.9, ctx.currentTime, 1.2);
  next = ctx.currentTime + .3;
  clearInterval(timer); timer = setInterval(schedule, 200);
}
export function stop() {
  if (!ctx) return;
  on = false; clearInterval(timer);
  master.gain.setTargetAtTime(0, ctx.currentTime, .3);
}
export const isOn = () => on;
