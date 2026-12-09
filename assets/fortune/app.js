import { computeBazi } from "./bazi.js";
import * as S from "./scene.js";
import * as M from "./music.js";

const { $ } = S;
const CFG = window.FORTUNE;
const ZH = CFG.lang === "zh";
const T = ZH ? {
  topics: { career: "事业", wealth: "财富", love: "姻缘" },
  chosen: t => `所问：${t}`,
  year: "年", month: "月", day: "日",
  unknownHour: "时辰不详", minute: m => `${m} 分`, hourOpt: (h, n) => `${String(h).padStart(2, "0")} 时（${n}时）`,
  tzs: [[8, "北京时间 UTC+8（中国大陆、港澳台、新马）"], [9, "UTC+9（日本、韩国）"], [7, "UTC+7（泰国、越南）"], [0, "UTC+0（英国冬令时）"], [1, "UTC+1"], [-5, "UTC−5（美东冬令时）"], [-4, "UTC−4（美东夏令时）"], [-8, "UTC−8（美西冬令时）"], [-7, "UTC−7（美西夏令时）"], [10, "UTC+10（澳东）"]],
  pray: "诚心默念所问之事", praySub: "跋桮问神，得圣杯方可求签",
  cups: { holy: "圣杯 · 神明应允", laugh: "笑杯 · 再跋一次", yin: "阴杯 · 再跋一次" },
  shake: "摇签筒", shakeSub: "签落即是缘",
  wait: "解签先生正在看你的八字", waitSub: "请稍候片刻",
  lotNo: n => `第${n}签`, grade: g => `${g}签`,
  pill: ["年柱", "月柱", "日柱", "时柱"],
  secChart: "命盘", secTiming: "二〇二七 · 丁未流年", yi: "宜", ji: "忌",
  lucky: l => [`幸运色 ${l.color}`, `方位 ${l.direction}`, `数字 ${l.number}`],
  hourUnknownNote: "时辰不详，以年月日三柱论。",
  disc: "签文与解读由 AI 根据你输入的公历生辰排出的八字生成，仅供娱乐与文化体验，不构成任何人生、婚恋或投资建议。本站不保存你的生日；相同的八字与问题会得到相同的签文。",
  again: "再问一事", plaza: "回到广场",
  err: {
    slow_down: ["稍候片刻", "求签太急了。喝口茶，一分钟后再来。"],
    ip_daily: ["今日签已足", "今天已经问了好几件事了。签不宜多求，明天再来。"],
    site_daily: ["先生歇息了", "今天来求签的人太多，解签先生已经收摊，明天请早。"],
    site_monthly: ["签筒已空", "这个月的签已经求完了，下个月初一再来。"],
    bad_date: ["生辰有误", "请检查出生日期是否填写正确。"],
    other: ["先生暂时不在", "签摊这会儿没人，可能是网络不通。稍后再试一次。"],
  },
  missing: "请选择完整的出生日期",
} : {
  topics: { career: "Career", wealth: "Wealth", love: "Love" },
  chosen: t => `Asking about: ${t}`,
  year: "", month: "", day: "",
  unknownHour: "Hour unknown", minute: m => `:${String(m).padStart(2, "0")}`, hourOpt: (h, n) => `${String(h).padStart(2, "0")}:00 (${n} hour)`,
  tzs: [[8, "UTC+8 (China, HK, Taiwan, Singapore)"], [9, "UTC+9 (Japan, Korea)"], [7, "UTC+7"], [0, "UTC+0 (UK winter)"], [1, "UTC+1 (UK summer, CET)"], [-5, "UTC−5 (US Eastern winter)"], [-4, "UTC−4 (US Eastern summer)"], [-8, "UTC−8 (US Pacific winter)"], [-7, "UTC−7 (US Pacific summer)"], [10, "UTC+10 (Sydney)"]],
  pray: "Hold your question in mind", praySub: "Cast the moon blocks; a yes lets you draw a lot",
  cups: { holy: "Holy cup · the answer is yes", laugh: "Laughing cup · cast again", yin: "Silent cup · cast again" },
  shake: "Shake the lot tube", shakeSub: "Whichever falls is yours",
  wait: "The reader is studying your chart", waitSub: "One moment",
  lotNo: n => `Lot ${n}`, grade: g => ({ "上上": "Supreme", "上吉": "Very good", "中吉": "Good", "中平": "Even", "中下": "Mixed" }[g] || g),
  pill: ["Year", "Month", "Day", "Hour"],
  secChart: "Your chart", secTiming: "2027 · the Ding-Wei year", yi: "Do", ji: "Avoid",
  lucky: l => [`Colour: ${l.color}`, `Direction: ${l.direction}`, `Number: ${l.number}`],
  hourUnknownNote: "Hour unknown: read from three pillars.",
  disc: "The lot and reading are written by AI from the Four Pillars chart of the birth date you entered. For fun and culture only; not life, relationship or financial advice. Your birth date is not stored; the same chart and question always get the same lot.",
  again: "Ask another", plaza: "Back to the square",
  err: {
    slow_down: ["Slow down", "That was quick. Have some tea and try again in a minute."],
    ip_daily: ["Enough for today", "You have asked several questions today. Lots should not be drawn too often; come back tomorrow."],
    site_daily: ["The stall is closed", "Many visitors today and the reader has packed up. Please come back tomorrow."],
    site_monthly: ["The lot tube is empty", "This month's lots have all been drawn. Please come back next month."],
    bad_date: ["Check the date", "Please check the birth date."],
    other: ["Nobody at the stall", "The reader is away, or the connection failed. Please try again shortly."],
  },
  missing: "Please choose a full birth date",
};
const sleep = ms => new Promise(r => setTimeout(r, ms));
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let state = "intro", topic = null, gender = "m";

/* ---------- scenes ---------- */
function show(id) {
  for (const s of ["s-intro", "s-plaza", "s-altar"]) $(s).classList.toggle("on", s === id);
  S.setRunning("plaza", id === "s-plaza");
  S.setRunning("interior", id === "s-altar");
}
function caption(txt, sub) {
  const c = $("cap");
  if (!txt) { c.classList.remove("on"); return; }
  c.innerHTML = esc(txt) + (sub ? `<small>${esc(sub)}</small>` : "");
  c.classList.add("on");
}
function veil(id, on) { $(id).classList.toggle("on", on); }

async function enter() {
  M.start().catch(() => {});
  setMuteIcon();
  $("intro").classList.add("off");
  const intro = $("s-intro");
  intro.style.transition = "opacity 1.6s ease 2.2s, transform 3.8s cubic-bezier(.55,0,.25,1)";
  intro.style.transform = "scale(3.2)";
  const plaza = $("s-plaza");
  plaza.style.transform = "scale(1.22)";
  await sleep(2300);
  S.setRunning("plaza", true);
  plaza.style.transition = "opacity 1.6s ease, transform 5s cubic-bezier(.2,.7,.2,1)";
  plaza.classList.add("on");
  intro.classList.remove("on");
  requestAnimationFrame(() => { plaza.style.transform = "scale(1)"; });
  await sleep(3200);
  state = "plaza";
  $("hint").classList.add("on");
}

/* ---------- forms ---------- */
function fillSelects() {
  const opt = (sel, v, t, on) => { const o = document.createElement("option"); o.value = v; o.textContent = t; if (on) o.selected = true; sel.appendChild(o); };
  const by = $("by"), bm = $("bm"), bd = $("bd"), bh = $("bh"), bmin = $("bmin"), tz = $("btz");
  const yNow = new Date().getFullYear();
  for (let y = yNow; y >= 1920; y--) opt(by, y, y + T.year, y === 1990);
  for (let m = 1; m <= 12; m++) opt(bm, m, m + T.month, m === 1);
  const days = () => {
    const keep = +bd.value || 1; bd.innerHTML = "";
    const n = new Date(+by.value, +bm.value, 0).getDate();
    for (let d = 1; d <= n; d++) opt(bd, d, d + T.day, d === Math.min(keep, n));
  };
  by.onchange = bm.onchange = days; days();
  opt(bh, "", T.unknownHour, false);
  const names = "子丑丑寅寅卯卯辰辰巳巳午午未未申申酉酉戌戌亥亥子";
  for (let h = 0; h < 24; h++) opt(bh, h, T.hourOpt(h, names[h]), h === 12);
  for (let m = 0; m < 60; m += 5) opt(bmin, m, T.minute(m), m === 0);
  bh.onchange = () => { bmin.disabled = bh.value === ""; };
  let guess = -new Date().getTimezoneOffset() / 60;
  if (!T.tzs.some(([v]) => v === guess)) guess = 8;
  for (const [v, t] of T.tzs) opt(tz, v, t, v === (ZH ? 8 : guess));
  document.querySelectorAll("#bg button").forEach(b => b.onclick = () => {
    gender = b.dataset.g;
    document.querySelectorAll("#bg button").forEach(x => x.classList.toggle("on", x === b));
  });
}
function birth() {
  return { y: +$("by").value, m: +$("bm").value, d: +$("bd").value, hour: $("bh").value === "" ? null : +$("bh").value, minute: +$("bmin").value, tz: +$("btz").value, gender };
}

/* ---------- reading request ---------- */
async function request(b) {
  if (location.hostname === "localhost" && new URLSearchParams(location.search).has("mock")) {
    await sleep(5000);
    return { ok: true, data: { chart: computeBazi(b), reading: MOCK } };
  }
  try {
    const r = await fetch(CFG.api, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...b, topic, lang: CFG.lang }) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) return { ok: false, code: j.error || "other" };
    return { ok: true, data: j };
  } catch { return { ok: false, code: "other" }; }
}

async function divine() {
  const b = birth();
  let chart;
  try { chart = computeBazi(b); } catch { alert(T.missing); return; }
  veil("v-birth", false);
  $("hint").classList.remove("on");
  state = "altar";
  const pending = request(b);
  M.setMood("altar");
  show("s-altar");
  $("bueys").innerHTML = ""; $("tube").innerHTML = "";
  await sleep(1200);
  caption(T.pray, T.praySub);
  await sleep(2600);
  caption("");
  // cast until a holy cup (at most three)
  const first = Math.random();
  const casts = first < .55 ? [[true, false]] : first < .8 ? [[true, true], [false, true]] : [[false, false], [true, false]];
  for (const res of casts) {
    await S.throwBlocks(res, () => M.clack());
    const kind = res[0] !== res[1] ? "holy" : res[0] ? "laugh" : "yin";
    caption(T.cups[kind]);
    if (kind === "holy") M.bell(392, .3);
    await sleep(1700);
  }
  caption(T.shake, T.shakeSub);
  await sleep(800);
  $("bueys").innerHTML = "";
  await S.shakeTube(() => M.rattle());
  M.bell(523, .2);
  caption("");
  let done = false;
  const slow = setTimeout(() => { if (!done) caption(T.wait, T.waitSub); }, 400);
  const r = await pending;
  done = true; clearTimeout(slow);
  caption("");
  renderResult(r, chart);
}

function renderResult(r, chart) {
  const box = $("resIn");
  if (!r.ok) {
    const [h, p] = T.err[r.code] || T.err.other;
    box.innerHTML = `<div class="slip"><div class="err"><h3>${esc(h)}</h3><p>${esc(p)}</p></div></div>
      <div class="acts"><button class="p" data-a="again">${T.again}</button><button data-a="plaza">${T.plaza}</button></div>`;
  } else {
    const R = r.data.reading, c = r.data.chart || chart, sg = R.sign || {};
    const poem = (sg.poem || []).map(l => `<span>${esc(l)}</span>`).join("");
    const pills = c.pillars.map((p, i) => `<div><small>${T.pill[["年", "月", "日", "时"].indexOf(p.k)] || T.pill[i]}</small><b>${esc(p.gz)}</b><i>${esc(p.god)}</i></div>`).join("")
      + (c.pillars.length < 4 ? `<div><small>${T.pill[3]}</small><b>—</b><i>${esc(T.unknownHour)}</i></div>` : "");
    box.innerHTML = `<div class="slip">
      <div class="stamp">蚶江<br>问卜</div>
      <div class="slip-h">
        <div class="lot"><small>${ZH ? "蚶江古地" : "Hanjiang"}</small><b>${esc(ZH ? "第" + sg.no + "签" : "No. " + sg.no)}</b><em>${esc(T.grade(sg.grade))}</em></div>
        <div class="poem-w"><h3>${esc(sg.title)}</h3><div class="poem${ZH ? "" : " en"}">${poem}</div></div>
      </div>
      <div class="slip-b">
        <p class="judg">${esc(R.summary)}</p>
        <div class="pill">${pills}</div>
        <div class="sec"><h4>${T.secChart}</h4><p>${esc(R.chart_reading)}</p></div>
        <div class="sec"><h4>${esc(T.topics[topic])}</h4><p>${esc(R.reading)}</p></div>
        <div class="sec"><h4>${T.secTiming}</h4><p>${esc(R.timing)}</p></div>
        <div class="yj"><div class="y"><h5>${T.yi}</h5><ul>${(R.advice || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div><div class="j"><h5>${T.ji}</h5><ul>${(R.avoid || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div></div>
        <div class="lucky">${R.lucky ? T.lucky(R.lucky).map(x => `<span>${esc(x)}</span>`).join("") : ""}</div>
        <p class="disc">${T.disc}</p>
      </div></div>
      <div class="acts"><button class="p" data-a="again">${T.again}</button><button data-a="plaza">${T.plaza}</button></div>`;
  }
  $("res").scrollTop = 0;
  $("res").classList.add("on");
  box.querySelectorAll("[data-a]").forEach(b => b.onclick = () => {
    $("res").classList.remove("on");
    backToPlaza(b.dataset.a === "again");
  });
}

function backToPlaza(ask) {
  M.setMood("plaza");
  show("s-plaza");
  state = "plaza";
  if (ask) setTimeout(() => veil("v-ask", true), 900);
  else setTimeout(() => $("hint").classList.add("on"), 1200);
}

/* ---------- wiring ---------- */
function setMuteIcon() { document.querySelector("#mute .x").style.display = M.isOn() ? "none" : ""; }
function wire() {
  $("go").onclick = enter;
  $("stage").addEventListener("click", e => {
    if (state !== "plaza" || e.target.closest("button")) return;
    $("hint").classList.remove("on");
    veil("v-ask", true);
  });
  document.querySelectorAll(".topic").forEach(b => b.onclick = () => {
    topic = b.dataset.t;
    $("chosen").textContent = T.chosen(T.topics[topic]);
    veil("v-ask", false);
    veil("v-birth", true);
  });
  document.querySelectorAll("[data-close]").forEach(b => b.onclick = () => {
    b.closest(".veil").classList.remove("on");
    setTimeout(() => state === "plaza" && $("hint").classList.add("on"), 400);
  });
  $("ask").onclick = divine;
  $("mute").onclick = () => { M.isOn() ? M.stop() : M.start(); setMuteIcon(); };
  document.addEventListener("keydown", e => { if (e.key === "Escape") document.querySelectorAll(".veil.on").forEach(v => v.classList.remove("on")); });
  // portrait phones: keep the hall and the children in frame
  const fit = () => {
    const a = innerWidth / innerHeight;
    $("svg").setAttribute("preserveAspectRatio", a < .9 ? "xMidYMax slice" : "xMidYMid slice");
  };
  addEventListener("resize", fit); fit();
}

const MOCK = ZH ? {
  sign: { no: 37, grade: "上吉", title: "潮回蚶江", poem: ["晚潮初涨过沙头", "红瓦燕尾映渔舟", "莫嫌前路风波急", "一帆自有好时候"] },
  summary: "根基厚实，宜守中求进，明年下半年见转机。",
  chart_reading: "日主戊土生于子月，水旺而土略显单薄，好在年柱己卯、时柱戊午有火土相扶，属中和略偏弱之局。命中财星透出，是肯做事、也看得见机会的人；缺的是金，表达与收尾稍弱，做事容易想得多、说得少。",
  reading: "（示例文字，正式版由 AI 生成）你的事业运走的是厚积薄发的路子。财星明显，说明你对机会和资源很敏感，适合做需要判断与统筹的事情；但日主不算太强，同时揽太多事会分散精力。眼下不急着换跑道，把手头最有分量的一件事做深做透，比四处开花更容易被人看见。与长辈或上级的关系是你的助力，遇到卡住的地方，不妨多请教一句。",
  timing: "二〇二七丁未年，火土当令，对戊土日主是扶身之年。上半年宜蓄力、补技能，下半年有贵人引荐或新的位置可以争取，把握秋季前后的机会。",
  advice: ["专注一件要事做深", "多向前辈请教", "下半年主动争取"],
  avoid: ["同时揽太多事", "因一时意气换跑道"],
  lucky: { color: "赭红", direction: "南方", number: "9" },
} : {
  sign: { no: 37, grade: "上吉", title: "The Tide Returns to Hanjiang", poem: ["The evening tide comes over the sand,", "red roofs curve where the fishing boats land;", "fear not the wind that troubles the bay,", "a sail will find its proper day."] },
  summary: "(Sample text; the live version is written by AI.) Solid ground; steady progress brings a turn in late 2027.",
  chart_reading: "A Wu Earth day master born in the Zi month: water is strong and the earth a little thin, steadied by fire and earth in the year and hour pillars.",
  reading: "Your career builds slowly and then shows. You read opportunities well, but taking on too much at once will scatter you. Go deep on the one thing that matters most.",
  timing: "2027 brings fire and earth, which support you. Build skills in the first half; the second half brings an introduction or an opening worth pursuing.",
  advice: ["Go deep on one priority", "Ask mentors for advice", "Step forward in autumn"],
  avoid: ["Taking on too much", "Switching tracks on impulse"],
  lucky: { color: "Ochre red", direction: "South", number: "9" },
};

S.init();
fillSelects();
wire();

// local preview shortcuts: ?scene=plaza|ask|birth|altar|cast|tube|result
const dbg = location.hostname === "localhost" && new URLSearchParams(location.search).get("scene");
if (dbg) {
  $("intro").classList.add("off");
  topic = "career";
  const at = { plaza: "s-plaza", ask: "s-plaza", birth: "s-plaza", altar: "s-altar", cast: "s-altar", tube: "s-altar", result: "s-plaza" }[dbg];
  $("s-plaza").style.transition = $("s-intro").style.transition = "none";
  show(at); state = "plaza";
  if (dbg === "ask") veil("v-ask", true);
  if (dbg === "birth") { $("chosen").textContent = T.chosen(T.topics.career); veil("v-birth", true); }
  if (dbg === "cast") setTimeout(() => S.throwBlocks([true, false]), 100);
  if (dbg === "tube") setTimeout(() => S.shakeTube(), 100);
  if (dbg === "result") renderResult({ ok: true, data: { chart: computeBazi({ y: 1990, m: 1, d: 1, hour: 12, minute: 0, tz: 8 }), reading: MOCK } });
}
