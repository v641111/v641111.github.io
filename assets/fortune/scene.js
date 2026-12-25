// Procedural art and animation for 蚶江问卜. Everything is drawn into the SVG in
// template.html; no image files.
const NS = "http://www.w3.org/2000/svg";
export const $ = id => document.getElementById(id);
export function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const lerp = (a, b, t) => a + (b - a) * t;
const VPX = 800, VPY = 300;

/* ---------- Minnan roof with swallowtail ridge, front view ---------- */
function roof(g, x, w, yR, yE, o = {}) {
  const h = yE - yR, sag = o.sag ?? 0.07 * h;
  const fill = o.fill || "url(#tileLines)";
  const r0 = x + 0.07 * w, r1 = x + 0.93 * w;
  // roof face
  el("path", { d: `M${x} ${yE} L${x + w} ${yE} L${r1} ${yR} Q${x + w / 2} ${yR + sag * 2} ${r0} ${yR} Z`, fill }, g);
  // eave shadow + tile ends
  el("path", { d: `M${x} ${yE} L${x + w} ${yE} L${x + w - 6} ${yE + 9} L${x + 6} ${yE + 9}Z`, fill: "#3b130b", opacity: .75 }, g);
  if (!o.sil) {
    const n = Math.floor(w / 11);
    for (let i = 0; i <= n; i++) el("circle", { cx: x + 4 + i * (w - 8) / n, cy: yE + 1.5, r: 2.6, fill: "#c9603d", stroke: "#5a1c10", "stroke-width": .8 }, g);
  }
  // ridge band
  const rc = o.ridge || "#8e3220", th = o.th ?? Math.max(6, h * 0.11);
  el("path", { d: `M${r0} ${yR} Q${x + w / 2} ${yR + sag * 2} ${r1} ${yR} L${r1} ${yR - th} Q${x + w / 2} ${yR + sag * 2 - th} ${r0} ${yR - th}Z`, fill: rc }, g);
  if (!o.sil) el("path", { d: `M${r0} ${yR - th} Q${x + w / 2} ${yR + sag * 2 - th} ${r1} ${yR - th}`, stroke: o.trim || "#e7c07a", "stroke-width": 1.6, fill: "none", opacity: .8 }, g);
  // swallowtails
  const tail = (sx, dir) => {
    const L = (o.tail ?? 0.13) * w, H = (o.tailH ?? 0.75) * h;
    el("path", {
      d: `M${sx} ${yR} C${sx - dir * L * .35} ${yR - th * .2} ${sx - dir * L * .8} ${yR - H * .35} ${sx - dir * L} ${yR - H}
          L${sx - dir * L * 1.07} ${yR - H * 1.08} L${sx - dir * L * .96} ${yR - H * .9} L${sx - dir * L * 1.12} ${yR - H * .93}
          C${sx - dir * L * .7} ${yR - H * .5} ${sx - dir * L * .2} ${yR - th * 1.2} ${sx + dir * 8} ${yR - th}Z`, fill: rc
    }, g);
  };
  tail(r0, 1); tail(r1, -1);
}

/* ---------- INTRO ---------- */
function intro() {
  const stars = $("stars");
  for (let i = 0; i < 90; i++) {
    const c = el("circle", { cx: rnd() * 1600, cy: rnd() * 330, r: rnd() * 1.3 + .3, fill: "#fff8e6", opacity: rnd() * .7 + .2 }, stars);
    c.style.animation = `tw ${2 + rnd() * 4}s ${rnd() * 4}s ease-in-out infinite alternate`;
  }
  const sh = $("shimmer");
  for (let i = 0; i < 70; i++) {
    const y = 575 + Math.pow(rnd(), 1.6) * 320, w = 6 + (y - 560) * .18 * rnd();
    const x = 1040 + (rnd() - .5) * (80 + (y - 560) * 1.6);
    const l = el("line", { x1: x - w, x2: x + w, y1: y, y2: y, "stroke-width": 1 + (y - 560) / 160, opacity: .2 + rnd() * .6 }, sh);
    l.style.animation = `tw ${1.2 + rnd() * 2.5}s ${rnd() * 2}s ease-in-out infinite alternate`;
  }
  // town on the shore: a cluster of red-brick houses with swallowtail roofs
  const t = $("townSil"), lt = $("townLights");
  const houses = [[60, 150, 500], [190, 120, 520], [290, 190, 488], [455, 130, 512], [560, 210, 470], [740, 140, 505], [860, 120, 528], [960, 90, 540]];
  for (const [x, w, top] of houses) {
    const yE = top + 34;
    el("rect", { x: x + 6, y: yE, width: w - 12, height: 600 - yE, fill: "#24182c" }, t);
    roof(t, x, w, top, yE, { fill: "#1d1426", ridge: "#1d1426", sil: true, th: 5, tail: .1, tailH: .9 });
    for (let k = 0; k < Math.floor(w / 46); k++) {
      if (rnd() < .35) continue;
      const wx = x + 18 + k * 46, wy = yE + 16 + rnd() * 12;
      const win = el("rect", { x: wx, y: wy, width: 9, height: 12, fill: "#ffcf7a", opacity: .9 }, lt);
      win.style.animation = `tw ${3 + rnd() * 5}s ${rnd() * 3}s ease-in-out infinite alternate`;
      el("circle", { cx: wx + 4.5, cy: wy + 6, r: 16, fill: "url(#glow)", opacity: .6 }, lt);
    }
  }
  // a pagoda (姑嫂塔 on the hill to the north, simplified)
  const p = el("g", { fill: "#1d1426" }, t);
  for (let i = 0; i < 5; i++) {
    const w = 34 - i * 5, y = 520 - i * 24;
    el("rect", { x: 1460 - w / 2, y: y - 18, width: w, height: 18 }, p);
    el("path", { d: `M${1460 - w / 2 - 10} ${y - 16} Q1460 ${y - 24} ${1460 + w / 2 + 10} ${y - 16} L${1460 + w / 2 + 4} ${y - 20} L${1460 - w / 2 - 4} ${y - 20}Z` }, p);
  }
  el("path", { d: "M1380 600 C1410 545 1440 530 1460 528 C1490 530 1520 560 1560 600Z" }, p);
  el("rect", { x: 0, y: 597, width: 1000, height: 8, fill: "#1d1426" }, t);
}

/* ---------- PLAZA ---------- */
const GROUND = 500; // where the plaza meets the Ou hall
function ground() {
  const g = $("ground");
  el("rect", { x: 0, y: GROUND - 40, width: 1600, height: 440, fill: "#b9ab95" }, g);
  const rows = [];
  for (let k = 0; k <= 15; k++) rows.push(GROUND + 400 * Math.pow(k / 15, 1.55));
  const cols = [];
  for (let xb = -2400; xb <= 4000; xb += 130) cols.push(xb);
  const X = (xb, y) => VPX + (xb - VPX) * (y - VPY) / (900 - VPY);
  for (let r = 0; r < rows.length - 1; r++) {
    const y0 = rows[r], y1 = rows[r + 1], off = (r % 2) * 65;
    for (let c = 0; c < cols.length - 1; c++) {
      const a = cols[c] + off, b = cols[c + 1] + off;
      const x00 = X(a, y0), x01 = X(b, y0), x10 = X(a, y1), x11 = X(b, y1);
      if (x01 < -50 || x00 > 1650) continue;
      const l = 64 + rnd() * 9 + (x00 > 800 ? 3 : 0), hue = 30 + rnd() * 8, s = 10 + rnd() * 8;
      el("path", { d: `M${x00} ${y0}L${x01} ${y0}L${x11} ${y1}L${x10} ${y1}Z`, fill: `hsl(${hue} ${s}% ${l}%)`, stroke: "#6f6354", "stroke-width": .5 + (y0 - GROUND) / 260, "stroke-opacity": .7 }, g);
      if (rnd() < .18) el("ellipse", { cx: (x00 + x11) / 2 + (rnd() - .5) * 20, cy: (y0 + y1) / 2, rx: 4 + rnd() * 10, ry: 1 + rnd() * 2, fill: "#5b4e40", opacity: .18 }, g);
    }
  }
  // worn path to the steps, the hall's evening shadow, warm light from the right
  el("path", { d: `M700 ${GROUND} L900 ${GROUND} L1120 900 L470 900Z`, fill: "#fff3dc", opacity: .1 }, g);
  el("path", { d: `M470 ${GROUND + 2} L1130 ${GROUND + 2} L760 640 L180 640Z`, fill: "#2b1a12", opacity: .22, filter: "url(#blur6)" }, g);
  const lg = el("linearGradient", { id: "gshade", x1: 0, y1: 0, x2: 1, y2: 0 }, g);
  el("stop", { offset: 0, "stop-color": "#2b170d", "stop-opacity": .45 }, lg);
  el("stop", { offset: .55, "stop-color": "#2b170d", "stop-opacity": 0 }, lg);
  el("stop", { offset: 1, "stop-color": "#ffd59a", "stop-opacity": .18 }, lg);
  el("rect", { x: 0, y: GROUND, width: 1600, height: 400, fill: "url(#gshade)" }, g);
}

function farRoofs() {
  const g = $("farRoofs");
  [[180, 180, 352], [360, 150, 380], [1150, 170, 360], [1330, 200, 340], [1010, 120, 392]].forEach(([x, w, y]) => {
    el("rect", { x: x + 8, y: y + 30, width: w - 16, height: GROUND - y - 30 }, g);
    roof(g, x, w, y, y + 30, { fill: "#7a5568", ridge: "#7a5568", sil: true, th: 4, tail: .1, tailH: .9 });
  });
}

function lantern(g, x, y, txt, s = 1, cls = "sway") {
  const L = el("g", { class: cls, style: `transform-origin:${x}px ${y}px` }, g);
  el("line", { x1: x, y1: y, x2: x, y2: y + 16 * s, stroke: "#2a120a", "stroke-width": 1.5 * s }, L);
  el("circle", { cx: x, cy: y + 42 * s, r: 42 * s, fill: "url(#glow)" }, L);
  el("rect", { x: x - 11 * s, y: y + 14 * s, width: 22 * s, height: 6 * s, rx: 2 * s, fill: "#c48a2c" }, L);
  el("ellipse", { cx: x, cy: y + 42 * s, rx: 21 * s, ry: 24 * s, fill: "url(#lantern)" }, L);
  for (const dx of [-11, 0, 11]) el("path", { d: `M${x + dx * s * .2} ${y + 19 * s} Q${x + dx * s * 1.25} ${y + 42 * s} ${x + dx * s * .2} ${y + 65 * s}`, stroke: "#7a170d", "stroke-width": .9 * s, fill: "none", opacity: .7 }, L);
  el("rect", { x: x - 11 * s, y: y + 63 * s, width: 22 * s, height: 6 * s, rx: 2 * s, fill: "#c48a2c" }, L);
  el("path", { d: `M${x - 4 * s} ${y + 69 * s}h${8 * s}l${-1 * s} ${16 * s}h${-6 * s}Z`, fill: "#d9a441" }, L);
  const t = el("text", { x, y: y + 49 * s, "text-anchor": "middle", "font-size": 19 * s, "font-family": "'Noto Serif SC',serif", "font-weight": 600, fill: "#2a0c06" }, L);
  t.textContent = txt;
  return L;
}

function stoneLion(g, x, y, dir, s = 1) {
  const L = el("g", { transform: `translate(${x} ${y}) scale(${dir * s} ${s})` }, g);
  el("rect", { x: -20, y: -14, width: 40, height: 14, fill: "#cfc3ae", stroke: "#8f846f" }, L);
  el("path", { d: "M-16 -14 L-16 -42 C-16 -58 -4 -66 8 -62 C18 -60 20 -50 16 -42 L16 -14Z", fill: "#d8ccb6", stroke: "#8f846f" }, L);
  el("circle", { cx: 2, cy: -52, r: 13, fill: "#d1c4ad", stroke: "#8f846f" }, L);
  for (let i = 0; i < 6; i++) el("circle", { cx: -6 + (i % 3) * 7, cy: -60 + Math.floor(i / 3) * 6, r: 2.6, fill: "#b8ab94" }, L);
  el("circle", { cx: 8, cy: -52, r: 1.6, fill: "#5d5244" }, L);
  el("circle", { cx: -10, cy: -20, r: 6, fill: "#c4b79f", stroke: "#8f846f" }, L);
}

function ouHall() {
  const g = $("ou");
  const x0 = 470, x1 = 1130, top = 335, base = GROUND;
  // platform and steps
  el("rect", { x: x0 - 30, y: base - 6, width: x1 - x0 + 60, height: 44, fill: "url(#granite)" }, g);
  el("rect", { x: x0 - 30, y: base - 6, width: x1 - x0 + 60, height: 4, fill: "#f2e7d2" }, g);
  for (let i = 0; i < 3; i++) el("rect", { x: 712 - i * 16, y: base + 38 + i * 13, width: 176 + i * 32, height: 13, fill: i % 2 ? "#cdbfa7" : "#d9ccb5", stroke: "#9c8e78", "stroke-width": .8 }, g);
  // side roofs (lower), then walls, then central roof
  roof(g, x0 - 10, 280, 288, 348, { tail: .12, tailH: .85 });
  roof(g, x1 - 270, 280, 288, 348, { tail: .12, tailH: .85 });
  // walls
  el("rect", { x: x0, y: top + 10, width: x1 - x0, height: base - top - 10, fill: "url(#brick)" }, g);
  el("rect", { x: x0, y: base - 52, width: x1 - x0, height: 46, fill: "url(#granite)" }, g);
  // 水车堵 decorative band
  el("rect", { x: x0, y: 356, width: x1 - x0, height: 16, fill: "#1f4a52" }, g);
  for (let i = 0; i < 52; i++) {
    const c = ["#e7c07a", "#d8573e", "#4f9a8a", "#f2e7d2"][i % 4];
    el("rect", { x: x0 + 6 + i * 12.5, y: 360, width: 6, height: 8, rx: 2, fill: c, opacity: .85 }, g);
  }
  // recessed central bay
  el("rect", { x: 680, y: 372, width: 240, height: base - 378, fill: "#3a160d" }, g);
  el("rect", { x: 680, y: 372, width: 240, height: 30, fill: "#4a2a1a" }, g);
  // carved beams
  for (let i = 0; i < 2; i++) el("rect", { x: 690, y: 374 + i * 6, width: 220, height: 3, fill: i ? "#d9a441" : "#7a3a1e" }, g);
  // columns
  for (const cx of [684, 916]) {
    el("rect", { x: cx - 9, y: 372, width: 18, height: base - 378, fill: "#e3d8c4" }, g);
    el("rect", { x: cx - 9, y: 372, width: 5, height: base - 378, fill: "#fff8ea", opacity: .6 }, g);
    el("rect", { x: cx - 12, y: base - 16, width: 24, height: 10, fill: "#cfc2ab" }, g);
  }
  // main door with door gods
  el("rect", { x: 735, y: 416, width: 130, height: base - 422, fill: "url(#door)", stroke: "#2a0c06", "stroke-width": 2 }, g);
  el("line", { x1: 800, y1: 416, x2: 800, y2: base - 6, stroke: "#2a0c06", "stroke-width": 2 }, g);
  for (const dx of [0, 65]) {
    const gx = 742 + dx;
    el("rect", { x: gx, y: 424, width: 51, height: 62, rx: 3, fill: "#b4472a", opacity: .9 }, g);
    el("circle", { cx: gx + 25, cy: 432, r: 9, fill: "#e6b98d" }, g);
    el("path", { d: `M${gx + 9} ${484}L${gx + 15} 444L${gx + 36} 444L${gx + 42} 484Z`, fill: dx ? "#2f5a7a" : "#2e6b4c" }, g);
    el("path", { d: `M${gx + 14} 426 Q${gx + 25} 414 ${gx + 36} 426`, fill: "#1b0d08" }, g);
    el("rect", { x: gx + 3, y: 441, width: 45, height: 4, fill: "#d9a441" }, g);
  }
  // plaque
  el("rect", { x: 722, y: 383, width: 156, height: 28, rx: 2, fill: "#1d120c", stroke: "#d9a441", "stroke-width": 2 }, g);
  const pt = el("text", { x: 800, y: 403, "text-anchor": "middle", "font-size": 18, "letter-spacing": 6, "font-family": "'Ma Shan Zheng','Noto Serif SC',serif", fill: "#f1cf7a" }, g);
  pt.textContent = "欧氏宗祠";
  // side doors and stone windows
  for (const dx of [585, 955]) {
    el("rect", { x: dx, y: 420, width: 60, height: base - 426, fill: "url(#door)", stroke: "#2a0c06", "stroke-width": 1.5 }, g);
    el("rect", { x: dx + 4, y: 424, width: 52, height: 14, fill: "#d9a441", opacity: .35 }, g);
  }
  for (const wx of [492, 1058]) {
    el("rect", { x: wx, y: 392, width: 50, height: 50, fill: "#d8ccb6", stroke: "#8f846f" }, g);
    for (let i = 1; i < 5; i++) el("rect", { x: wx + i * 10 - 2, y: 396, width: 4, height: 42, fill: "#7f735f" }, g);
    el("circle", { cx: wx + 25, cy: 417, r: 9, fill: "#d8ccb6", stroke: "#8f846f" }, g);
  }
  // central roof, bigger and higher
  roof(g, 640, 320, 250, 336, { tail: .15, tailH: .95 });
  // ridge ornament: pearl and two small dragons in cut-porcelain colours
  const o = el("g", {}, g);
  el("circle", { cx: 800, cy: 229, r: 8, fill: "#f1cf7a", stroke: "#c8392b", "stroke-width": 2 }, o);
  el("path", { d: "M800 221 q-4 -10 0 -16 q4 6 0 16", fill: "#e2452c" }, o);
  for (const d of [-1, 1]) el("path", { d: `M${800 + d * 14} 234 q${d * 18} -14 ${d * 36} -4 q${d * 12} 6 ${d * 24} -4 q${d * 4} 8 ${d * -6} 12 q${d * -22} 6 ${d * -54} 0Z`, fill: d < 0 ? "#3f8f7a" : "#2f6fa0", stroke: "#e7c07a", "stroke-width": 1 }, o);
  // shading toward the left (sun from the right)
  // flag-pole stones
  for (const fx of [520, 1080]) {
    el("rect", { x: fx - 3, y: 250, width: 6, height: GROUND + 60 - 250, fill: "#5b2a18" }, g);
    el("path", { d: `M${fx - 12} 300 h24 l-4 14 h-16Z`, fill: "#7a3a1e" }, g);
    for (const s of [-1, 1]) el("rect", { x: fx + s * 9 - 4, y: GROUND + 20, width: 8, height: 42, fill: "#d8ccb6", stroke: "#8f846f" }, g);
  }
  // lanterns, lions, incense burner
  lantern(g, 712, 372, "欧", .95);
  lantern(g, 888, 372, "欧", .95);
  stoneLion(g, 690, GROUND + 40, 1, 1);
  stoneLion(g, 910, GROUND + 40, -1, 1);
  const b = el("g", {}, g);
  el("ellipse", { cx: 800, cy: 640, rx: 46, ry: 9, fill: "#2b1a12", opacity: .35 }, b);
  el("path", { d: "M766 600 h68 l-6 30 h-56Z", fill: "#5a3b22" }, b);
  el("path", { d: "M760 596 h80 v8 h-80Z", fill: "#8a6233" }, b);
  for (const lx of [774, 826]) el("rect", { x: lx - 3, y: 628, width: 6, height: 12, fill: "#4a2f1a" }, b);
  el("rect", { x: 794, y: 610, width: 12, height: 8, fill: "#d9a441", opacity: .7 }, b);
  for (const ix of [-8, 0, 8]) el("line", { x1: 800 + ix, y1: 597, x2: 800 + ix * 1.4, y2: 572, stroke: "#6b2a14", "stroke-width": 1.6 }, b);
  for (const ix of [-8, 0, 8]) el("circle", { cx: 800 + ix * 1.4, cy: 572, r: 1.8, fill: "#ff8a3a" }, b);
}

// perspective helper for the west (Xie) hall, whose facade faces east
function xieHall() {
  const g = $("xie");
  const sNear = 1, sFar = 0.5;
  const S = u => 1 / lerp(1 / sNear, 1 / sFar, u);
  const P = (u, h) => { const s = S(u); return [VPX - 860 * s, VPY + 396 * s - h * s]; };
  const poly = (pts, attrs) => el("path", { d: "M" + pts.map(p => p.join(" ")).join("L") + "Z", ...attrs }, g);
  const quad = (u0, u1, h0, h1, attrs) => poly([P(u0, h0), P(u1, h0), P(u1, h1), P(u0, h1)], attrs);
  const Hw = 250, Hr = 360;
  // roof slope seen from below-front, then ridge
  quad(0, 1, Hw, Hr - 10, { fill: "#8f3622" });
  for (let i = 0; i <= 40; i++) { const u = i / 40; const a = P(u, Hw), b = P(u, Hr - 10); el("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "#5a1c10", "stroke-width": 1.4 * S(u), opacity: .5 }, g); }
  // walls
  quad(0, 1, 0, Hw, { fill: "url(#brick)" });
  quad(0, 1, 0, 55, { fill: "#d3c7b1" });
  for (let i = 0; i <= 12; i++) { const a = P(i / 12, 0), b = P(i / 12, 55); el("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "#9c8e78", "stroke-width": .8 }, g); }
  quad(0, 1, Hw - 26, Hw - 12, { fill: "#1f4a52" });
  // recessed entrance with door
  quad(.42, .62, 0, Hw - 30, { fill: "#3a160d" });
  quad(.46, .58, 0, 165, { fill: "url(#door)", stroke: "#2a0c06", "stroke-width": 1.5 });
  quad(.15, .25, 0, 140, { fill: "url(#door)", stroke: "#2a0c06" });
  quad(.78, .86, 0, 140, { fill: "url(#door)", stroke: "#2a0c06" });
  // plaque (text skewed with the wall)
  const a = P(.455, 205), b = P(.585, 205), c = P(.455, 180);
  quad(.455, .585, 180, 205, { fill: "#1d120c", stroke: "#d9a441", "stroke-width": 1.5 });
  const t = el("text", { "font-size": 16, "letter-spacing": 4, "font-family": "'Ma Shan Zheng','Noto Serif SC',serif", fill: "#f1cf7a", "text-anchor": "middle" }, g);
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI, sc = Math.hypot(b[0] - a[0], b[1] - a[1]) / 96;
  t.setAttribute("transform", `translate(${(a[0] + b[0]) / 2} ${(a[1] + b[1]) / 2 + (c[1] - a[1]) * .2}) rotate(${ang}) scale(${sc} ${Math.min(1, sc * 1.2)})`);
  t.textContent = "谢氏宗祠";
  // ridge with swallowtails at both ends
  const r0 = P(-.02, Hr), r1 = P(1, Hr), mid = P(.5, Hr + 12);
  el("path", { d: `M${r0[0]} ${r0[1]} Q${mid[0]} ${mid[1] + 18} ${r1[0]} ${r1[1]} L${r1[0]} ${r1[1] - 7} Q${mid[0]} ${mid[1] + 10} ${r0[0]} ${r0[1] - 14}Z`, fill: "#8e3220" }, g);
  el("path", { d: `M${r1[0]} ${r1[1] - 2} C${r1[0] + 10} ${r1[1] - 6} ${r1[0] + 22} ${r1[1] - 22} ${r1[0] + 30} ${r1[1] - 44} l4 -4 l-2 8 l6 -2 C${r1[0] + 24} ${r1[1] - 16} ${r1[0] + 14} ${r1[1] - 4} ${r1[0]} ${r1[1] - 7}Z`, fill: "#8e3220" }, g);
  // eave line shadow
  const e0 = P(0, Hw), e1 = P(1, Hw);
  el("line", { x1: e0[0], y1: e0[1] + 3, x2: e1[0], y2: e1[1] + 2, stroke: "#3b130b", "stroke-width": 7, opacity: .7 }, g);
  // shade: the wall faces east, lit by the low sun
  quad(0, 1, 0, Hw, { fill: "#ffcf8a", opacity: .08 });
  const l1 = P(.4, Hw - 4), l2 = P(.64, Hw - 4);
  lantern(g, l1[0], l1[1], "谢", S(.4) * .9);
  lantern(g, l2[0], l2[1], "谢", S(.64) * .9);
}

function banyan() {
  const g = $("banyan");
  el("path", { d: "M1330 640 C1336 560 1318 470 1290 420 L1318 418 C1350 470 1368 540 1372 600 C1390 520 1430 470 1470 450 L1480 462 C1440 490 1405 560 1398 640Z", fill: "#4a3326" }, g);
  for (let i = 0; i < 14; i++) { const x = 1300 + rnd() * 200; el("path", { d: `M${x} ${400 + rnd() * 40} q${(rnd() - .5) * 10} 90 ${(rnd() - .5) * 8} ${160 + rnd() * 70}`, stroke: "#5d4232", "stroke-width": 1 + rnd(), fill: "none", opacity: .7 }, g); }
  const greens = ["#24402a", "#2f5233", "#3d6a3c", "#4f7f44"];
  for (let i = 0; i < 46; i++) {
    const x = 1180 + rnd() * 460, y = 250 + rnd() * 200 - (Math.abs(x - 1400) < 150 ? 40 : 0);
    el("ellipse", { cx: x, cy: y, rx: 50 + rnd() * 60, ry: 30 + rnd() * 30, fill: greens[Math.floor(rnd() * 4)], opacity: .95 }, g);
  }
  for (let i = 0; i < 26; i++) el("ellipse", { cx: 1250 + rnd() * 360, cy: 230 + rnd() * 150, rx: 18 + rnd() * 26, ry: 10 + rnd() * 14, fill: "#8fae5c", opacity: .35 }, g);
  // low house behind, east side
  el("rect", { x: 1150, y: 430, width: 120, height: 75, fill: "url(#brick)" }, g);
  roof(g, 1140, 140, 404, 432, { tail: .12, tailH: .8, th: 5 });
}

function stall() {
  const g = $("stall");
  g.setAttribute("style", "cursor:pointer");
  el("ellipse", { cx: 1255, cy: 700, rx: 110, ry: 14, fill: "#2b1a12", opacity: .3 }, g);
  // bench and table
  el("rect", { x: 1170, y: 628, width: 170, height: 12, fill: "#6b3a22" }, g);
  el("path", { d: "M1172 640 h166 l-8 54 h-150Z", fill: "#a8281e" }, g);
  el("path", { d: "M1180 650 h150", stroke: "#e7c07a", "stroke-width": 2 }, g);
  el("circle", { cx: 1255, cy: 670, r: 13, fill: "none", stroke: "#e7c07a", "stroke-width": 1.5 }, g);
  const k = el("text", { x: 1255, y: 676, "text-anchor": "middle", "font-size": 15, "font-family": "'Ma Shan Zheng',serif", fill: "#f1cf7a" }, g); k.textContent = "卜";
  // lot tube and moon blocks on the table
  el("rect", { x: 1196, y: 590, width: 24, height: 40, rx: 3, fill: "#c99a52", stroke: "#7a5a2a" }, g);
  el("rect", { x: 1196, y: 600, width: 24, height: 6, fill: "#a8281e" }, g);
  for (let i = 0; i < 7; i++) el("rect", { x: 1199 + i * 3, y: 572 + (i % 3) * 4, width: 2, height: 22, fill: "#e8c98d" }, g);
  el("path", { d: "M1290 626 q10 -12 22 0 q-11 5 -22 0Z", fill: "url(#bueyRound)" }, g);
  el("path", { d: "M1316 627 q10 -12 22 0 q-11 4 -22 0Z", fill: "url(#bueyFlat)" }, g);
  // the old fortune-teller
  const m = el("g", { transform: "translate(1300 628)" }, g);
  el("path", { d: "M-22 0 C-24 -30 -16 -52 0 -54 C16 -52 24 -30 22 0Z", fill: "#3e4b5a" }, m);
  el("circle", { cx: 0, cy: -64, r: 11, fill: "#e2b58a" }, m);
  el("path", { d: "M-12 -68 q12 -14 24 0 q-2 -6 -12 -8 q-10 2 -12 8Z", fill: "#d9d4cc" }, m);
  el("path", { d: "M-6 -56 q6 10 12 0 q-6 18 -12 0Z", fill: "#e8e3db" }, m);
  el("path", { d: "M-20 -68 h40 l-6 -6 h-28Z", fill: "#2a2420" }, m);
  // banner
  el("rect", { x: 1342, y: 520, width: 4, height: 175, fill: "#5b2a18" }, g);
  const f = el("g", { class: "flag", style: "transform-origin:1346px 528px" }, g);
  el("path", { d: "M1346 528 h46 v96 l-23 -10 l-23 10Z", fill: "#f2e3c2", stroke: "#a8281e", "stroke-width": 2 }, f);
  const ft = el("text", { x: 1369, y: 562, "text-anchor": "middle", "font-size": 24, "font-family": "'Ma Shan Zheng',serif", fill: "#a8281e" }, f); ft.textContent = "问";
  const ft2 = el("text", { x: 1369, y: 592, "text-anchor": "middle", "font-size": 24, "font-family": "'Ma Shan Zheng',serif", fill: "#a8281e" }, f); ft2.textContent = "卜";
}

/* ---------- children playing eagle-and-chicks ---------- */
const KIDS = [];
function kid(parent, o) {
  const g = el("g", {}, parent);
  const sh = el("ellipse", { cx: 0, cy: 0, rx: 15, ry: 3.5, fill: "#2b1a12", opacity: .35 }, g);
  const body = el("g", {}, g);
  const legL = el("line", { x1: -4, y1: -30, x2: -5, y2: -1, stroke: o.pants, "stroke-width": 5, "stroke-linecap": "round" }, body);
  const legR = el("line", { x1: 4, y1: -30, x2: 5, y2: -1, stroke: o.pants, "stroke-width": 5, "stroke-linecap": "round" }, body);
  el("path", { d: "M-10 -36 h20 l1 10 h-22Z", fill: o.pants }, body);
  el("path", { d: "M-11 -62 q11 -5 22 0 l2 28 h-26Z", fill: o.shirt }, body);
  const armL = el("line", { x1: -10, y1: -58, x2: -18, y2: -40, stroke: o.shirt, "stroke-width": 5, "stroke-linecap": "round" }, body);
  const armR = el("line", { x1: 10, y1: -58, x2: 18, y2: -40, stroke: o.shirt, "stroke-width": 5, "stroke-linecap": "round" }, body);
  el("circle", { cx: 0, cy: -72, r: 10, fill: "#f0c69c" }, body);
  el("path", { d: o.girl ? "M-11 -72 q0 -14 11 -14 q11 0 11 14 q-3 -8 -11 -8 q-8 0 -11 8Z" : "M-10 -73 q1 -12 10 -12 q10 0 10 12 q-4 -6 -10 -6 q-6 0 -10 6Z", fill: "#2a1a12" }, body);
  if (o.girl) { el("circle", { cx: -11, cy: -68, r: 3.5, fill: "#2a1a12" }, body); el("circle", { cx: 11, cy: -68, r: 3.5, fill: "#2a1a12" }, body); }
  return { g, sh, body, legL, legR, armL, armR, phase: rnd() * 6, x: 0, y: 0, px: 0, role: o.role };
}
function kids() {
  const p = $("kids");
  const cols = [["#d8573e", "#2f4a6b"], ["#f2c14e", "#5b3b2a"], ["#4f9a8a", "#2a2a3a"], ["#e98aa0", "#3a3a5a"], ["#6aa0d8", "#4a3020"], ["#f2e7d2", "#a8281e"], ["#9a6ad8", "#2f4a3a"]];
  // back to front: five chicks, the hen, the eagle
  for (let i = 4; i >= 0; i--) KIDS.push(kid(p, { shirt: cols[i][0], pants: cols[i][1], girl: i % 2 === 0, role: "chick", idx: i + 1 }));
  KIDS.push(kid(p, { shirt: cols[5][0], pants: cols[5][1], girl: true, role: "hen" }));
  KIDS.push(kid(p, { shirt: cols[6][0], pants: cols[6][1], role: "eagle" }));
  KIDS.forEach((k, i) => (k.idx = k.role === "chick" ? 5 - i : 0));
}
function placeKid(k, x, y, dt, t) {
  const s = (y - VPY) / (900 - VPY) * 1.35;
  const vx = (x - k.px) / Math.max(dt, 1e-3);
  k.px = x;
  const sp = Math.min(Math.abs(vx) / 60, 3);
  k.phase += dt * (4 + sp * 5);
  const sw = Math.sin(k.phase) * (8 + sp * 7);
  const bob = -Math.abs(Math.sin(k.phase)) * (1.5 + sp);
  k.g.setAttribute("transform", `translate(${x} ${y}) scale(${s})`);
  k.body.setAttribute("transform", `translate(0 ${bob}) rotate(${Math.max(-12, Math.min(12, vx / 25))} 0 -30)`);
  const r = a => [Math.sin(a * Math.PI / 180) * 29, Math.cos(a * Math.PI / 180) * 29];
  const [lx, ly] = r(sw), [rx, ry] = r(-sw);
  k.legL.setAttribute("x2", -4 + lx); k.legL.setAttribute("y2", -30 + ly);
  k.legR.setAttribute("x2", 4 + rx); k.legR.setAttribute("y2", -30 + ry);
  if (k.role === "hen") { k.armL.setAttribute("x2", -38); k.armL.setAttribute("y2", -64 + Math.sin(t * 6) * 4); k.armR.setAttribute("x2", 38); k.armR.setAttribute("y2", -64 - Math.sin(t * 6) * 4); }
  else if (k.role === "eagle") { const f = Math.sin(t * 9) * 10; k.armL.setAttribute("x2", -30); k.armL.setAttribute("y2", -70 + f); k.armR.setAttribute("x2", 30); k.armR.setAttribute("y2", -70 - f); }
  else { k.armL.setAttribute("x2", -6); k.armL.setAttribute("y2", -48); k.armR.setAttribute("x2", 6); k.armR.setAttribute("y2", -48); }
}
const hist = [];
function animKids(t, dt) {
  const cx = innerWidth / innerHeight < .9 ? 690 : 560;
  const ex = cx + 150 * Math.sin(t * .85) + 40 * Math.sin(t * 2.1 + 1);
  const hx = cx + 120 * Math.sin(t * .85 - .3) + 25 * Math.sin(t * 2.1 + .4);
  hist.push(hx); if (hist.length > 400) hist.shift();
  const at = lag => hist[Math.max(0, hist.length - 1 - lag)];
  for (const k of KIDS) {
    if (k.role === "eagle") placeKid(k, ex, 815, dt, t);
    else if (k.role === "hen") placeKid(k, hx, 752, dt, t);
    else {
      const lagged = at(k.idx * 10), sw = (lagged - cx) * (1 + k.idx * .22);
      placeKid(k, cx + sw * .9 + k.idx * 30 + Math.sin(t * 3 + k.idx) * 3, 752 - k.idx * 13, dt, t);
    }
  }
}

/* ---------- small life: clouds, pigeons, smoke, light motes ---------- */
function plazaLife() {
  const c = $("clouds");
  for (let i = 0; i < 7; i++) {
    const g = el("g", {}, c), x = rnd() * 1600, y = 70 + rnd() * 170;
    g.setAttribute("filter", "url(#blur6)");
    for (let j = 0; j < 4; j++) el("ellipse", { cx: x + j * 40 - 60, cy: y + (j % 2) * 8, rx: 60 + rnd() * 40, ry: 12 + rnd() * 8, fill: j % 2 ? "#ffd9b0" : "#f7c6a8" }, g);
    g.style.animation = `drift ${120 + rnd() * 80}s ${-rnd() * 120}s linear infinite`;
  }
  const m = $("motes");
  for (let i = 0; i < 40; i++) {
    const d = el("circle", { cx: 900 + rnd() * 700, cy: 120 + rnd() * 600, r: .8 + rnd() * 1.8, fill: "#fff1cf", opacity: .5 }, m);
    d.style.animation = `mote ${8 + rnd() * 10}s ${-rnd() * 10}s ease-in-out infinite`;
  }
  const s = $("smoke");
  s.setAttribute("filter", "url(#soft)");
  for (let i = 0; i < 3; i++) {
    const p = el("path", { d: "", "stroke-width": 5 - i, opacity: .22, stroke: "url(#smokeG)" }, s);
    p.dataset.i = i;
  }
  const pg = $("pigeons");
  for (let i = 0; i < 4; i++) {
    const b = el("g", {}, pg);
    el("path", { d: "M-8 0 q8 -7 8 0 q0 -7 8 0", stroke: "#3b2a2a", "stroke-width": 1.8, fill: "none", class: "wing" }, b);
    b.dataset.o = rnd() * 30; b.dataset.y = 120 + rnd() * 120; b.dataset.s = 60 + rnd() * 40;
  }
}
function animLife(t) {
  document.querySelectorAll("#smoke path").forEach(p => {
    const i = +p.dataset.i; let d = "";
    for (let k = 0; k <= 9; k++) {
      const y = 570 - k * 15, x = 800 + (i - 1) * 6 + Math.sin(t * 1.3 + k * .55 + i * 2) * (2 + k * 1.6) + k * 1.5;
      d += (k ? "L" : "M") + x.toFixed(1) + " " + y;
    }
    p.setAttribute("d", d);
  });
  document.querySelectorAll("#pigeons g").forEach(b => {
    const s = +b.dataset.s, ph = ((t + +b.dataset.o) * s) % 2400 - 300;
    b.setAttribute("transform", `translate(${ph} ${+b.dataset.y + Math.sin(t * 2 + +b.dataset.o) * 8}) scale(1 ${Math.sin(t * 14 + +b.dataset.o) > 0 ? 1 : -.4})`);
  });
  document.querySelectorAll(".sway").forEach((L, i) => { L.style.transform = `rotate(${Math.sin(t * 1.3 + i) * 3}deg)`; });
  const f = document.querySelector(".flag"); if (f) f.style.transform = `skewY(${Math.sin(t * 2.2) * 3}deg)`;
  const boat = $("boat"); if (boat) boat.setAttribute("transform", `translate(${1250 - (t * 4) % 400} ${640 + Math.sin(t * 1.4) * 3}) rotate(${Math.sin(t * 1.1) * 2})`);
}

/* ---------- hall interior ---------- */
function interior() {
  const g = $("interior");
  // wooden back wall
  el("rect", { width: 1600, height: 560, fill: "url(#wood)" }, g);
  for (let x = 0; x < 1600; x += 64) el("line", { x1: x, y1: 0, x2: x, y2: 560, stroke: "#120804", "stroke-width": 2, opacity: .6 }, g);
  // beams
  el("rect", { y: 40, width: 1600, height: 26, fill: "#2a120a" }, g);
  el("rect", { y: 66, width: 1600, height: 6, fill: "#a8781e", opacity: .6 }, g);
  // couplets
  for (const [x, txt] of [[300, "心诚签自灵"], [1250, "事定杯先知"]]) {
    el("rect", { x, y: 110, width: 50, height: 330, fill: "#8d2116", stroke: "#d9a441", "stroke-width": 1.5 }, g);
    [...txt].forEach((ch, i) => { const t = el("text", { x: x + 25, y: 160 + i * 58, "text-anchor": "middle", "font-size": 34, "font-family": "'Ma Shan Zheng',serif", fill: "#f1cf7a" }, g); t.textContent = ch; });
  }
  // shrine: a veiled seated deity in the gloom (蚶江古地 small temple, not an ancestral hall)
  el("rect", { x: 520, y: 110, width: 560, height: 360, fill: "#240905" }, g);
  el("rect", { x: 520, y: 110, width: 560, height: 360, fill: "url(#glow)", opacity: .35 }, g);
  el("path", { d: "M510 130 Q800 60 1090 130 L1090 112 Q800 40 510 112Z", fill: "#b8862c" }, g);
  for (let i = 0; i < 18; i++) el("circle", { cx: 530 + i * 31, cy: 124 - Math.sin(i / 17 * Math.PI) * 34, r: 4, fill: "#f1cf7a" }, g);
  for (const sx of [510, 1072]) el("rect", { x: sx, y: 112, width: 18, height: 360, fill: "#b8862c" }, g);
  const god = el("g", { id: "deity" }, g);
  el("circle", { cx: 800, cy: 215, r: 92, fill: "none", stroke: "#d9a441", "stroke-width": 2, opacity: .35 }, god);
  el("circle", { cx: 800, cy: 215, r: 78, fill: "url(#candle)", opacity: .18 }, god);
  el("path", { d: "M800 150 l-34 18 l6 -30 l14 10 l14 -22 l14 22 l14 -10 l6 30Z", fill: "#b8862c" }, god);
  el("ellipse", { cx: 800, cy: 200, rx: 34, ry: 40, fill: "#140604" }, god);
  el("path", { d: "M766 236 Q800 252 834 236 L900 330 Q912 420 870 456 L730 456 Q688 420 700 330Z", fill: "#3b0c06" }, god);
  el("path", { d: "M766 236 Q800 252 834 236 L820 456 L780 456Z", fill: "#5a140a" }, god);
  el("path", { d: "M720 360 Q800 392 880 360", stroke: "#d9a441", "stroke-width": 2.5, fill: "none", opacity: .7 }, god);
  el("path", { d: "M776 330 q24 18 48 0 l-6 22 q-18 10 -36 0Z", fill: "#2a0905" }, god);
  el("path", { d: "M796 316 v-22 q4 -6 8 0 v22Z", fill: "#d9a441", opacity: .8 }, god);
  // yellow silk veil half-drawn across the deity
  for (const [x0, dir] of [[536, 1], [1064, -1]]) {
    let d = `M${x0} 132`;
    for (let k = 0; k <= 8; k++) d += ` L${x0 + dir * (120 + Math.sin(k) * 10 + k * 6)} ${132 + k * 40}`;
    d += ` L${x0} 452Z`;
    el("path", { d, fill: "#c9a24a", opacity: .26, class: "veilsilk" }, g);
    for (let k = 1; k < 5; k++) el("line", { x1: x0 + dir * k * 26, y1: 132, x2: x0 + dir * (k * 30 + 10), y2: 452, stroke: "#f1cf7a", "stroke-width": 1, opacity: .15 }, g);
  }
  // hall plaque above the shrine, lanterns
  lantern(g, 450, 72, "卜", 1.5); lantern(g, 1150, 72, "卜", 1.5);
  // altar table
  el("rect", { x: 360, y: 468, width: 880, height: 18, fill: "#2a120a" }, g);
  el("rect", { x: 380, y: 486, width: 840, height: 120, fill: "url(#altar)" }, g);
  el("path", { d: "M380 500 h840 M380 592 h840", stroke: "#d9a441", "stroke-width": 3 }, g);
  for (let i = 0; i < 20; i++) el("path", { d: `M${380 + i * 42} 592 l21 14 l21 -14`, fill: "#6e150c", stroke: "#d9a441", "stroke-width": 1 }, g);
  const ou = el("text", { x: 800, y: 560, "text-anchor": "middle", "font-size": 38, "letter-spacing": 18, "font-family": "'Ma Shan Zheng',serif", fill: "#f1cf7a" }, g); ou.textContent = "蚶江古地";
  // candles and burner
  for (const cx of [620, 980]) {
    el("rect", { x: cx - 13, y: 360, width: 26, height: 108, fill: "#c1271a" }, g);
    el("rect", { x: cx - 13, y: 360, width: 6, height: 108, fill: "#e8644a", opacity: .5 }, g);
    el("rect", { x: cx - 20, y: 452, width: 40, height: 16, fill: "#b8862c" }, g);
    const fl = el("g", { class: "flame", style: `transform-origin:${cx}px 358px` }, g);
    el("circle", { cx, cy: 330, r: 70, fill: "url(#candle)", opacity: .55 }, fl);
    el("path", { d: `M${cx} 318 q-9 22 0 40 q9 -18 0 -40Z`, fill: "#ffd77a" }, fl);
    el("path", { d: `M${cx} 330 q-4 14 0 26 q4 -12 0 -26Z`, fill: "#fff7dc" }, fl);
  }
  el("path", { d: "M760 432 h80 l-8 36 h-64Z", fill: "#7a5a2a" }, g);
  el("rect", { x: 752, y: 426, width: 96, height: 8, fill: "#b8862c" }, g);
  for (const ix of [-10, 0, 10]) { el("line", { x1: 800 + ix, y1: 427, x2: 800 + ix * 1.5, y2: 380, stroke: "#6b2a14", "stroke-width": 2 }, g); el("circle", { cx: 800 + ix * 1.5, cy: 380, r: 2.2, fill: "#ff8a3a" }, g); }
  const sm = el("g", { id: "smoke2", fill: "none", stroke: "#e8dccb", "stroke-linecap": "round" }, g);
  for (let i = 0; i < 3; i++) { const p = el("path", { d: "", "stroke-width": 2.4, opacity: .3 }, sm); p.dataset.i = i; }
  // floor: dark red tiles in perspective, with warm reflection
  el("rect", { y: 606, width: 1600, height: 294, fill: "#2a0e08" }, g);
  for (let k = 0; k < 9; k++) { const y = 606 + 294 * Math.pow(k / 8, 1.5); el("line", { x1: 0, y1: y, x2: 1600, y2: y, stroke: "#14060366", "stroke-width": 1.5 }, g); }
  for (let xb = -2000; xb <= 3600; xb += 160) el("line", { x1: 800 + (xb - 800) * .2, y1: 606, x2: xb, y2: 900, stroke: "#14060366", "stroke-width": 1.5 }, g);
  el("ellipse", { cx: 800, cy: 720, rx: 560, ry: 150, fill: "url(#glow)", opacity: .45 }, g);
  for (const cx of [620, 980]) el("ellipse", { cx, cy: 640, rx: 26, ry: 70, fill: "url(#candle)", opacity: .22 }, g);
  el("rect", { width: 1600, height: 900, fill: "url(#glow)", opacity: .12 }, g);
}
function animInterior(t) {
  document.querySelectorAll("#smoke2 path").forEach(p => {
    const i = +p.dataset.i; let d = "";
    for (let k = 0; k <= 12; k++) { const y = 378 - k * 22, x = 800 + (i - 1) * 15 + Math.sin(t * 1.1 + k * .5 + i * 2) * (2 + k * 2.2); d += (k ? "L" : "M") + x.toFixed(1) + " " + y; }
    p.setAttribute("d", d);
  });
  document.querySelectorAll(".flame").forEach((f, i) => { f.style.transform = `scale(${1 + Math.sin(t * 13 + i) * .04 + Math.sin(t * 7.3 + i * 2) * .03}) rotate(${Math.sin(t * 5 + i) * 2}deg)`; });
}

/* ---------- moon blocks (跋桮) ---------- */
function buey(parent) {
  const g = el("g", {}, parent);
  const flat = el("g", {}, g), round = el("g", {}, g);
  const d = "M-46 6 C-40 -22 40 -22 46 6 C30 -6 -30 -6 -46 6Z";
  el("path", { d, fill: "url(#bueyFlat)", stroke: "#6a3a1c", "stroke-width": 1.5 }, flat);
  for (let i = 0; i < 4; i++) el("path", { d: `M${-32 + i * 6} ${-2 - i} Q0 ${-12 - i * 2} ${32 - i * 6} ${-2 - i}`, stroke: "#8a5530", "stroke-width": .8, fill: "none", opacity: .5 }, flat);
  el("path", { d, fill: "url(#bueyRound)", stroke: "#4a0a06", "stroke-width": 1.5 }, round);
  el("path", { d: "M-30 -6 C-18 -16 10 -17 24 -12", stroke: "#ffb09a", "stroke-width": 3, fill: "none", opacity: .5, "stroke-linecap": "round" }, round);
  const sh = el("ellipse", { cx: 0, cy: 10, rx: 44, ry: 6, fill: "#000", opacity: .4 }, parent);
  parent.insertBefore(sh, g);
  return { g, flat, round, sh };
}
export function throwBlocks(results, onLand) {
  // results: [faceA, faceB] where true = flat side up
  const p = $("bueys"); p.innerHTML = "";
  const A = buey(p), B = buey(p);
  const land = [[730, 760], [880, 778]], T = 1.35;
  const t0 = performance.now();
  let landed = false;
  return new Promise(res => {
    const step = now => {
      const t = (now - t0) / 1000;
      [A, B].forEach((b, i) => {
        const u = Math.min(1, t / T);
        const sx = 800 + (i ? 60 : -60), sy = 980;
        const x = lerp(sx, land[i][0], u), y = lerp(sy, land[i][1], u) - Math.sin(Math.PI * u) * 440;
        let spin = (1 - u) * (i ? 5 : 6) * Math.PI * 2;
        let flip = Math.cos(spin);
        let bounce = 0;
        if (t > T) { const k = t - T; bounce = Math.abs(Math.sin(k * 14)) * Math.exp(-k * 7) * 16; flip = 1; }
        const up = t > T ? results[i] : flip > 0;
        b.flat.style.display = up ? "" : "none"; b.round.style.display = up ? "none" : "";
        b.g.setAttribute("transform", `translate(${x} ${y - bounce}) rotate(${(1 - u) * (i ? -540 : 620) + (i ? 12 : -8)}) scale(1 ${t > T ? 1 : Math.max(.15, Math.abs(flip))})`);
        b.sh.setAttribute("cx", x); b.sh.setAttribute("cy", land[i][1] + 10); b.sh.setAttribute("opacity", .4 * Math.min(1, u * u));
      });
      if (t > T && !landed) { landed = true; onLand && onLand(); }
      if (t < T + .8) requestAnimationFrame(step); else res();
    };
    requestAnimationFrame(step);
  });
}

/* ---------- lot tube (签筒) ---------- */
export function shakeTube(onRattle) {
  const p = $("tube"); p.innerHTML = "";
  const g = el("g", {}, p);
  el("ellipse", { cx: 800, cy: 832, rx: 80, ry: 12, fill: "#000", opacity: .45 }, p);
  p.insertBefore(p.lastChild, g);
  const sticks = el("g", {}, g);
  for (let i = 0; i < 26; i++) el("rect", { x: 752 + (i % 13) * 7.5, y: 520 + (i % 5) * 6 - (i > 12 ? 10 : 0), width: 5, height: 150, rx: 1.5, fill: i % 3 ? "#e4c48a" : "#d6b06d", stroke: "#8a6a3a", "stroke-width": .6 }, sticks);
  const one = el("rect", { x: 797, y: 540, width: 7, height: 150, rx: 2, fill: "#f0d29a", stroke: "#8a6a3a", "stroke-width": .8 }, g);
  el("path", { d: "M740 600 h120 l-6 230 h-108Z", fill: "#c08a42", stroke: "#6a4a1e", "stroke-width": 2 }, g);
  for (let i = 0; i < 7; i++) el("line", { x1: 752 + i * 16, y1: 602, x2: 754 + i * 15.4, y2: 828, stroke: "#9a6a2e", "stroke-width": 1, opacity: .6 }, g);
  el("rect", { x: 738, y: 640, width: 124, height: 22, fill: "#a8281e" }, g);
  el("rect", { x: 740, y: 780, width: 118, height: 16, fill: "#a8281e" }, g);
  const tt = el("text", { x: 800, y: 735, "text-anchor": "middle", "font-size": 44, "font-family": "'Ma Shan Zheng',serif", fill: "#5a1c10" }, g); tt.textContent = "签";
  el("ellipse", { cx: 800, cy: 600, rx: 60, ry: 10, fill: "#3a2410" }, g);
  const t0 = performance.now();
  return new Promise(res => {
    const step = now => {
      const t = (now - t0) / 1000;
      if (t < 2.4) {
        const a = Math.sin(t * 22) * 9 * Math.min(1, t * 2);
        g.setAttribute("transform", `rotate(${a} 800 830) translate(0 ${Math.abs(Math.sin(t * 22)) * -6})`);
        if (Math.floor(t * 11) !== Math.floor((t - 1 / 60) * 11)) onRattle && onRattle();
        one.setAttribute("y", 540 - Math.min(1, Math.max(0, t - 1) / 1.2) * 70);
        requestAnimationFrame(step);
      } else if (t < 3.4) {
        g.setAttribute("transform", "");
        const u = (t - 2.4) / 1;
        one.setAttribute("y", 470 - u * 40);
        one.setAttribute("transform", `rotate(${u * 70} 800 ${520})`);
        one.setAttribute("opacity", 1 - u * .6);
        requestAnimationFrame(step);
      } else res();
    };
    requestAnimationFrame(step);
  });
}

/* ---------- main loop ---------- */
let running = { plaza: false, interior: false, intro: true };
export function setRunning(k, v) { running[k] = v; }
export function init() {
  intro(); farRoofs(); banyan(); ground(); xieHall(); ouHall(); stall(); kids(); plazaLife(); interior();
  const css = document.createElement("style");
  css.textContent = "@keyframes tw{from{opacity:.15}to{opacity:1}}@keyframes drift{from{transform:translateX(-300px)}to{transform:translateX(1900px)}}@keyframes mote{0%,100%{transform:translate(0,0);opacity:.1}50%{transform:translate(-40px,-30px);opacity:.8}}";
  document.head.appendChild(css);
  let last = performance.now();
  const loop = now => {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    const t = now / 1000;
    if (running.plaza) { animKids(t, dt); }
    animLife(t);
    if (running.interior) animInterior(t);
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}
