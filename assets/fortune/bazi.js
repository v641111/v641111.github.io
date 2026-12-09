// Four pillars (八字) from a Gregorian birth time. Shared by the page and the
// Cloudflare Worker, so the server builds its prompt from raw birth data only.
//
// Year and month pillars switch on the solar terms (立春 starts the year), using
// the sun's apparent longitude (Meeus, low precision: ~0.01°, about 15 minutes).
// The day changes at 23:00 local time (子初换日).

export const STEMS = "甲乙丙丁戊己庚辛壬癸";
export const BRANCHES = "子丑寅卯辰巳午未申酉戌亥";
export const ELEM = "木火土金水";
const STEM_EL = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4];
const BR_EL = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4];
// hidden stems, main qi first
const HIDDEN = ["癸", "己癸辛", "甲丙戊", "乙", "戊乙癸", "丙戊庚", "丁己", "己丁乙", "庚壬戊", "辛", "戊辛丁", "壬甲"];
const JIE = ["立春", "惊蛰", "清明", "立夏", "芒种", "小暑", "立秋", "白露", "寒露", "立冬", "大雪", "小寒"];
const ZODIAC = "鼠牛虎兔龙蛇马羊猴鸡狗猪";
export const HOUR_NAMES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"];

const rad = Math.PI / 180;
const mod = (a, n) => ((a % n) + n) % n;

function jdn(y, m, d) { // Julian day number of a Gregorian date (noon)
  const a = Math.floor((14 - m) / 12), yy = y + 4800 - a, mm = m + 12 * a - 3;
  return d + Math.floor((153 * mm + 2) / 5) + 365 * yy + Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400) - 32045;
}

export function sunLongitude(jdUT) {
  const T = (jdUT + 69 / 86400 - 2451545) / 36525; // ΔT ≈ 69 s
  const L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T;
  const M = (357.52911 + 35999.05029 * T - 0.0001537 * T * T) * rad;
  const C = (1.914602 - 0.004817 * T - 0.000014 * T * T) * Math.sin(M) + (0.019993 - 0.000101 * T) * Math.sin(2 * M) + 0.000289 * Math.sin(3 * M);
  const om = (125.04 - 1934.136 * T) * rad;
  return mod(L0 + C - 0.00569 - 0.00478 * Math.sin(om), 360);
}

function tenGod(dayStem, s) {
  const a = STEM_EL[dayStem], b = STEM_EL[s], same = dayStem % 2 === s % 2;
  const rel = mod(b - a, 5); // 0 same, 1 I produce, 2 I control, 3 controls me, 4 produces me
  return [["比肩", "劫财"], ["食神", "伤官"], ["偏财", "正财"], ["七杀", "正官"], ["偏印", "正印"]][rel][same ? 0 : 1];
}

/**
 * @param {object} b {y, m, d, hour (0-23 or null if unknown), minute, tz (hours east of UTC), gender 'm'|'f'}
 */
export function computeBazi(b) {
  const { y, m, d } = b;
  const known = b.hour !== null && b.hour !== undefined && b.hour !== "";
  const hour = known ? +b.hour : 12, minute = known ? +(b.minute || 0) : 0, tz = +(b.tz ?? 8);
  if (!(y >= 1900 && y <= 2100) || !(m >= 1 && m <= 12) || !(d >= 1 && d <= 31)) throw new Error("date out of range");
  const dim = new Date(Date.UTC(y, m, 0)).getUTCDate();
  if (d > dim || hour < 0 || hour > 23 || minute < 0 || minute > 59 || tz < -12 || tz > 14) throw new Error("bad date");

  // instant of birth in UT -> sun longitude
  const jdUT = jdn(y, m, d) - 0.5 + (hour + minute / 60 - tz) / 24;
  const lam = sunLongitude(jdUT);
  const mIdx = Math.floor(mod(lam - 315, 360) / 30); // 0 = 寅月
  const off = mod(lam - 315, 30);
  const nearTerm = Math.min(off, 30 - off) < 0.06; // within ~1.5 h of a 节

  let ly = y;
  if (m <= 2 && mIdx >= 10) ly = y - 1; // before 立春: previous year's pillar
  const yIdx = mod(ly - 4, 60);
  const yStem = yIdx % 10, yBr = yIdx % 12;
  const mStem = mod((yStem % 5) * 2 + 2 + mIdx, 10), mBr = mod(mIdx + 2, 12);

  // day pillar: 23:00 and later belongs to the next day
  let dj = jdn(y, m, d);
  if (known && hour >= 23) dj += 1;
  const dIdx = mod(dj + 49, 60);
  const dStem = dIdx % 10, dBr = dIdx % 12;

  const pillars = [
    { k: "年", s: yStem, b: yBr },
    { k: "月", s: mStem, b: mBr },
    { k: "日", s: dStem, b: dBr },
  ];
  let hBr = null;
  if (known) {
    hBr = Math.floor((hour + 1) / 2) % 12;
    pillars.push({ k: "时", s: mod((dStem % 5) * 2 + hBr, 10), b: hBr });
  }

  // five-element tally: stems 1, branch main qi 1, other hidden stems 0.3; month branch counts double
  const el = [0, 0, 0, 0, 0];
  pillars.forEach((p, i) => {
    el[STEM_EL[p.s]] += 1;
    const w = i === 1 ? 2 : 1;
    const h = HIDDEN[p.b];
    el[STEM_EL[STEMS.indexOf(h[0])]] += w;
    for (const c of h.slice(1)) el[STEM_EL[STEMS.indexOf(c)]] += 0.3 * w;
  });
  const me = STEM_EL[dStem];
  const support = el[me] + el[mod(me - 1, 5)];
  const total = el.reduce((a, c) => a + c, 0);
  const ratio = support / total;
  const strength = ratio > 0.55 ? "偏强" : ratio < 0.4 ? "偏弱" : "中和";

  const out = pillars.map(p => ({
    k: p.k,
    gz: STEMS[p.s] + BRANCHES[p.b],
    stemEl: ELEM[STEM_EL[p.s]],
    brEl: ELEM[BR_EL[p.b]],
    hidden: HIDDEN[p.b],
    god: p.k === "日" ? "日主" : tenGod(dStem, p.s),
    hiddenGods: [...HIDDEN[p.b]].map(c => tenGod(dStem, STEMS.indexOf(c))),
  }));

  return {
    pillars: out,
    dayMaster: STEMS[dStem] + ELEM[me],
    strength,
    elements: Object.fromEntries([...ELEM].map((e, i) => [e, Math.round(el[i] * 10) / 10])),
    missing: [...ELEM].filter((e, i) => el[i] < 0.3),
    zodiac: ZODIAC[yBr],
    hourKnown: known,
    hourName: known ? HOUR_NAMES[hBr] + "时" : null,
    nearTerm,
    term: JIE[mIdx],
    gender: b.gender === "f" ? "f" : "m",
  };
}

/** Stable key for caching one reading: chart + gender + topic + language. */
export function chartKey(c, topic, lang) {
  return [c.pillars.map(p => p.gz).join(""), c.gender, topic, lang].join("|");
}
