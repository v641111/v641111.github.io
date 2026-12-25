// Generative background music, made with Web Audio (no audio files). The mood
// is an old temple at dusk with something not quite right in it: a low drone
// that beats against a semitone, wind that whispers through the eaves, sparse
// detuned pipa notes on a dark scale, a dongxiao that sags off pitch, a wooden
// fish knocking out of time and a distant bell. The altar scene is slower and
// adds a faint heartbeat.
let ctx, master, verb, dry, on = false, timer = null, mood = "plaza";
// D in-scale (D Eb G A Bb): a semitone at the bottom and one up top
const SCALE = [146.83, 155.56, 196.0, 220.0, 233.08, 293.66, 311.13, 392.0, 440.0, 466.16, 587.33];

function impulse(sec = 6.5) {
  const n = ctx.sampleRate * sec, b = ctx.createBuffer(2, n, ctx.sampleRate);
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 3.2); }
  return b;
}
function out(node, wet = .45, pan = 0) {
  let src = node;
  if (pan && ctx.createStereoPanner) { const p = ctx.createStereoPanner(); p.pan.value = pan; node.connect(p); src = p; }
  const d = ctx.createGain(); d.gain.value = 1 - wet * .6; src.connect(d); d.connect(dry);
  const w = ctx.createGain(); w.gain.value = wet; src.connect(w); w.connect(verb);
}
function noiseBuf() {
  const b = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return b;
}
let NB;
const rnd = (a, b) => a + Math.random() * (b - a);

function pluck(f, t, v = .18, len = 2.4, pan = 0) {
  const o = ctx.createOscillator(), o2 = ctx.createOscillator(), g = ctx.createGain(), lp = ctx.createBiquadFilter();
  o.type = "triangle"; o2.type = "sawtooth";
  // pitch droops a little after the attack: an old, slack string
  o.frequency.setValueAtTime(f * 1.02, t); o.frequency.exponentialRampToValueAtTime(f * .992, t + len);
  o2.frequency.value = f * 2.006;
  lp.type = "lowpass"; lp.frequency.setValueAtTime(f * 7, t); lp.frequency.exponentialRampToValueAtTime(f * 1.5, t + len * .5); lp.Q.value = 3;
  const g2 = ctx.createGain(); g2.gain.value = .14;
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .005); g.gain.exponentialRampToValueAtTime(.001, t + len);
  o.connect(lp); o2.connect(g2); g2.connect(lp); lp.connect(g); out(g, .5, pan);
  o.start(t); o2.start(t); o.stop(t + len + .05); o2.stop(t + len + .05);
}
function tremolo(f, t, dur) { for (let k = 0; k < dur / .08; k++) pluck(f, t + k * .08, .05 + .04 * Math.sin(k / 2.5), .4, -.3); }

// dongxiao that slides down at the end of each long note
function flute(f, t, dur, v = .06) {
  const o = ctx.createOscillator(), g = ctx.createGain(), vib = ctx.createOscillator(), vg = ctx.createGain();
  o.type = "sine"; o.frequency.setValueAtTime(f, t);
  o.frequency.setValueAtTime(f, t + dur * .6); o.frequency.exponentialRampToValueAtTime(f * .93, t + dur);
  vib.frequency.value = 4.1; vg.gain.setValueAtTime(0, t); vg.gain.linearRampToValueAtTime(f * .012, t + dur * .7);
  vib.connect(vg); vg.connect(o.frequency);
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .6); g.gain.setValueAtTime(v, t + dur - .8); g.gain.linearRampToValueAtTime(0, t + dur);
  o.connect(g); out(g, .75, .35);
  const n = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), ng = ctx.createGain();
  n.buffer = NB; n.loop = true; bp.type = "bandpass"; bp.frequency.value = f * 2; bp.Q.value = 5;
  ng.gain.setValueAtTime(0, t); ng.gain.linearRampToValueAtTime(v * .5, t + .3); ng.gain.linearRampToValueAtTime(v * .2, t + dur * .6); ng.gain.linearRampToValueAtTime(0, t + dur);
  n.connect(bp); bp.connect(ng); out(ng, .8, .35);
  o.start(t); vib.start(t); n.start(t); o.stop(t + dur + .1); vib.stop(t + dur + .1); n.stop(t + dur + .1);
}
// muyu, the wooden fish: hollow knock
function knock(t, v = .22, f = 520) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = "sine"; o.frequency.setValueAtTime(f * 1.4, t); o.frequency.exponentialRampToValueAtTime(f, t + .03);
  g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.001, t + .18);
  o.connect(g); out(g, .6, -.5); o.start(t); o.stop(t + .2);
}
// big temple bell far away: inharmonic partials, slow decay
function farBell(t, f = 98, v = .12) {
  [[1, 1], [2.32, .5], [2.98, .35], [4.17, .2], [5.43, .12]].forEach(([m, a]) => {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.value = f * m * rnd(.998, 1.002);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v * a, t + .02); g.gain.exponentialRampToValueAtTime(.0005, t + 9 / Math.sqrt(m));
    o.connect(g); out(g, .85, .6); o.start(t); o.stop(t + 9.5);
  });
}
// something breathing in: a swell of filtered noise that cuts off
function swell(t, dur = 3.5, v = .08) {
  const n = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = NB; n.loop = true; bp.type = "bandpass"; bp.Q.value = 8;
  bp.frequency.setValueAtTime(300, t); bp.frequency.exponentialRampToValueAtTime(1400, t + dur);
  g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(v, t + dur); g.gain.linearRampToValueAtTime(0, t + dur + .08);
  n.connect(bp); bp.connect(g); out(g, .9, rnd(-.7, .7)); n.start(t); n.stop(t + dur + .1);
}
function heartbeat(t, v = .3) {
  for (const [dt, a] of [[0, 1], [.28, .7]]) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.setValueAtTime(62, t + dt); o.frequency.exponentialRampToValueAtTime(38, t + dt + .2);
    g.gain.setValueAtTime(0, t + dt); g.gain.linearRampToValueAtTime(v * a, t + dt + .01); g.gain.exponentialRampToValueAtTime(.001, t + dt + .3);
    o.connect(g); out(g, .2); o.start(t + dt); o.stop(t + dt + .32);
  }
}

export function bell(f = 392, v = .25) {
  if (!ctx || !on) return;
  const t = ctx.currentTime;
  // a qing (bowl bell), slightly out of tune with itself so it beats
  [[1, 1], [1.007, .7], [2.71, .4], [5.2, .15]].forEach(([m, a]) => {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.value = f * m; g.gain.setValueAtTime(v * a, t); g.gain.exponentialRampToValueAtTime(.0008, t + 6 / Math.sqrt(m));
    o.connect(g); out(g, .7); o.start(t); o.stop(t + 6.2);
  });
}
export function clack() {
  if (!ctx || !on) return;
  const t = ctx.currentTime;
  for (const [dt, f] of [[0, 1700], [.07, 2100], [.16, 1900]]) {
    const n = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), g = ctx.createGain();
    n.buffer = NB; bp.type = "bandpass"; bp.frequency.value = f; bp.Q.value = 9;
    g.gain.setValueAtTime(.5, t + dt); g.gain.exponentialRampToValueAtTime(.001, t + dt + .06);
    n.connect(bp); bp.connect(g); out(g, .35); n.start(t + dt); n.stop(t + dt + .08);
  }
}
export function rattle() {
  if (!ctx || !on) return;
  const t = ctx.currentTime;
  for (let k = 0; k < 5; k++) knock(t + k * .045 + Math.random() * .02, .06, 900 + Math.random() * 500);
}

let drone, windF;
function startDrone() {
  drone = [];
  // D against Eb an octave apart, plus a quiet tritone: they beat slowly
  for (const [f, v] of [[36.71, .07], [73.42, .05], [77.78, .022], [103.83, .012], [146.83, .012]]) {
    const o = ctx.createOscillator(), g = ctx.createGain(), l = ctx.createOscillator(), lg = ctx.createGain();
    o.type = f < 40 ? "triangle" : "sine"; o.frequency.value = f; o.detune.value = rnd(-6, 6);
    l.frequency.value = .03 + Math.random() * .05; lg.gain.value = v * .6;
    l.connect(lg); lg.connect(g.gain); g.gain.value = v; o.connect(g); out(g, .6); o.start(); l.start(); drone.push(o, l);
  }
  // wind through the eaves: bandpassed noise whose pitch wanders
  const n = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), g = ctx.createGain(), l = ctx.createOscillator(), lg = ctx.createGain();
  n.buffer = NB; n.loop = true; bp.type = "bandpass"; bp.frequency.value = 700; bp.Q.value = 12; g.gain.value = .05;
  l.frequency.value = .05; lg.gain.value = .035; l.connect(lg); lg.connect(g.gain);
  n.connect(bp); bp.connect(g); out(g, .7, -.2); n.start(); l.start(); drone.push(n, l);
  windF = bp.frequency;
  // sea, low and far
  const s = ctx.createBufferSource(), lp = ctx.createBiquadFilter(), sg = ctx.createGain(), sl = ctx.createOscillator(), slg = ctx.createGain();
  s.buffer = NB; s.loop = true; lp.type = "lowpass"; lp.frequency.value = 320; sg.gain.value = .03;
  sl.frequency.value = .08; slg.gain.value = .022; sl.connect(slg); slg.connect(sg.gain);
  s.connect(lp); lp.connect(sg); out(sg, .4); s.start(); sl.start(); drone.push(s, sl);
}

let next = 0, phrase = 0, note = 4, nextBell = 0, nextSwell = 0;
function schedule() {
  const now = ctx.currentTime, ahead = now + .8;
  if (windF) windF.setTargetAtTime(rnd(450, 1300), now, 2.5);
  while (next < ahead) {
    const altar = mood === "altar", beat = altar ? 1.6 : 1.15, t = next;
    // the wooden fish, steady but now and then a beat late
    if (phrase % 2 === 0) knock(t + (Math.random() < .2 ? beat * .3 : 0), altar ? .16 : .1);
    if (altar && phrase % 3 === 0) heartbeat(t + beat * .5, .28);
    // pipa: few notes, lots of silence, leaning on the semitones
    note = Math.max(1, Math.min(9, note + [-2, -1, -1, 0, 1, 1, 2][Math.floor(Math.random() * 7)]));
    const r = Math.random();
    if (r < .07) tremolo(SCALE[note], t, beat * 1.6);
    else if (r < .5) {
      pluck(SCALE[note], t, .17, 2.6, rnd(-.4, .2));
      if (Math.random() < .35) pluck(SCALE[note] * (Math.random() < .5 ? 1.0595 : .9439), t + beat * .5, .08, 2, .3); // a semitone rub
    }
    if (phrase % 6 === 2 && Math.random() < .6) flute(SCALE[Math.min(10, note + 3)], t + beat * .4, beat * 4.5, altar ? .045 : .055);
    if (t > nextBell) { farBell(t, Math.random() < .5 ? 98 : 73.42, altar ? .1 : .08); nextBell = t + rnd(18, 32); }
    if (t > nextSwell) { swell(t, rnd(2.5, 4.5), .06); nextSwell = t + rnd(14, 26); }
    if (phrase % 12 === 11) next += beat * 2; // long silence
    next += beat * (Math.random() < .3 ? 2 : 1);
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
  master.gain.setTargetAtTime(.95, ctx.currentTime, 1.6);
  next = ctx.currentTime + .4; nextBell = ctx.currentTime + 2; nextSwell = ctx.currentTime + 9;
  clearInterval(timer); timer = setInterval(schedule, 200);
}
export function stop() {
  if (!ctx) return;
  on = false; clearInterval(timer);
  master.gain.setTargetAtTime(0, ctx.currentTime, .3);
}
export const isOn = () => on;
