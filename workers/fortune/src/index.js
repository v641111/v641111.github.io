// 蚶江问卜 — Cloudflare Worker that turns a birth time into a reading with Claude.
//
// The browser sends only raw birth data (date, hour, timezone, gender, topic,
// language). The chart is computed here and the prompt is built here, so this
// endpoint cannot be used as a general-purpose proxy to the model.
//
// Spend guards, cheapest first:
//   1. identical chart + gender + topic + language -> cached reading, no model call
//   2. per-IP burst limit (rate-limit binding, PER_IP_PER_MIN per minute)
//   3. per-IP daily cap (KV counter, PER_IP_PER_DAY)
//   4. site-wide daily cap (KV counter, DAILY_CAP) -> returns 429 for everyone
// Also set a monthly spend limit on the API key's workspace in the Claude Console.

import Anthropic from "@anthropic-ai/sdk";
import { computeBazi, chartKey } from "../../../assets/fortune/bazi.js";

const TOPICS = { career: ["事业", "career"], wealth: ["财富", "wealth"], love: ["姻缘", "love and marriage"] };

const SCHEMA = {
  type: "object",
  additionalProperties: false,
  required: ["sign", "summary", "chart_reading", "reading", "timing", "advice", "avoid", "lucky"],
  properties: {
    sign: {
      type: "object",
      additionalProperties: false,
      required: ["no", "grade", "title", "poem"],
      properties: {
        no: { type: "integer" },
        grade: { type: "string", enum: ["上上", "上吉", "中吉", "中平", "中下"] },
        title: { type: "string" },
        poem: { type: "array", items: { type: "string" } },
      },
    },
    summary: { type: "string" },
    chart_reading: { type: "string" },
    reading: { type: "string" },
    timing: { type: "string" },
    advice: { type: "array", items: { type: "string" } },
    avoid: { type: "array", items: { type: "string" } },
    lucky: {
      type: "object",
      additionalProperties: false,
      required: ["color", "direction", "number"],
      properties: { color: { type: "string" }, direction: { type: "string" }, number: { type: "string" } },
    },
  },
};

const SYSTEM_ZH = `你是泉州石狮蚶江镇欧氏宗祠旁摆了几十年签摊的解签先生，懂子平八字，说话温和、有分寸，带一点闽南老人的口吻，但文字清楚好读。
来人先在祠堂前跋桮得了圣杯，又抽了一支签。你要根据他的八字和所问之事，为他写这支签和解读。

规则：
- 只依据给出的命盘说话，日主、强弱、五行多寡、十神要与命盘一致，不要编造命盘里没有的字。
- 签诗是你自己新写的七言绝句，四句，每句七个汉字，押韵，意象取自闽南海边、潮水、古厝、榕树、船帆之类。不要抄现成的签诗。
- 签号 1 到 100 之间任选。签等按命盘与所问之事的顺逆来定，大多数人应在中平到上吉之间，上上与中下都少给。
- 解读要具体到这个命盘，避免放之四海皆准的套话；指出长处，也点出要留意的地方，但语气是提醒而不是吓唬。
- 不预言疾病、死亡、灾祸，不给具体的投资标的、买卖时点或金额，不说必然发生的事。
- 流年只谈 2027 丁未年。
- 字数：summary 一句话（不超过 30 字）；chart_reading 约 120 字；reading 约 260 字；timing 约 90 字；advice 三条、avoid 两条，每条不超过 16 字；lucky 给颜色、方位、数字各一。`;

const SYSTEM_EN = `You are an old fortune-teller who has kept a divination stall for decades beside the Ou ancestral hall in Hanjiang, a seaside town in Shishi, Quanzhou. You read Four Pillars (BaZi) charts. You speak gently and plainly.
The visitor cast the moon blocks before the hall, got a yes, and drew a lot. Write the lot and the reading for their chart and question.

Rules:
- Base everything on the chart given; the day master, strength, elements and Ten Gods must match it. Do not invent characters that are not in the chart.
- The poem is your own new four-line verse in English (short lines, gentle rhyme) with seaside imagery: tides, old red-brick houses, banyan trees, sails. Do not copy existing lot poems.
- Lot number: any from 1 to 100. Grade (keep the Chinese value): most people fall between 中平 and 上吉; give 上上 and 中下 rarely.
- Make the reading specific to this chart, not generic. Name strengths and one or two things to watch, as advice, not threats.
- No predictions of illness, death or disaster; no specific investments, trade timing or amounts; nothing stated as certain.
- For timing, talk only about 2027 (the Ding-Wei year).
- Length: summary one sentence (≤ 20 words); chart_reading ~90 words; reading ~190 words; timing ~70 words; three advice and two avoid items, each ≤ 10 words; lucky gives one colour, one direction, one number.`;

function chartText(c, topic, lang) {
  const zh = lang === "zh";
  const lines = c.pillars.map(p => `${p.k}柱 ${p.gz}（天干${p.stemEl}，地支${p.brEl}，藏干${p.hidden}；十神 ${p.god}，藏干十神 ${p.hiddenGods.join("、")}）`);
  return [
    zh ? "命盘：" : "Chart (Chinese terms kept as given):",
    ...lines,
    `日主：${c.dayMaster}，${c.strength}`,
    `五行分布（加权）：${Object.entries(c.elements).map(([k, v]) => k + v).join(" ")}${c.missing.length ? "；缺" + c.missing.join("") : ""}`,
    `生肖：${c.zodiac}；性别：${c.gender === "f" ? "女（坤造）" : "男（乾造）"}`,
    c.hourKnown ? "" : (zh ? "注意：出生时辰不详，只有年月日三柱。" : "Note: birth hour unknown, three pillars only."),
    c.nearTerm ? (zh ? `注意：出生时刻离节气「${c.term}」交接很近，月柱可能有一字之差，请在解读中轻轻带一句。` : `Note: birth was very close to the solar-term change (${c.term}); the month pillar may be off by one. Mention this briefly.`) : "",
    "",
    zh ? `所问之事：${TOPICS[topic][0]}` : `Question: ${TOPICS[topic][1]}`,
  ].filter(Boolean).join("\n");
}

function cors(origin, env) {
  const allowed = (env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim());
  return {
    "Access-Control-Allow-Origin": allowed.includes(origin) ? origin : allowed[0] || "",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
}

function json(body, status, headers) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...headers } });
}

async function sha(s) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 32);
}

async function bump(kv, key, ttl) {
  const n = (+(await kv.get(key)) || 0) + 1;
  await kv.put(key, String(n), { expirationTtl: ttl });
  return n;
}

export default {
  async fetch(req, env) {
    const origin = req.headers.get("Origin") || "";
    const h = cors(origin, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    if (req.method !== "POST") return json({ error: "method" }, 405, h);
    const allowed = (env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim());
    if (!allowed.includes(origin)) return json({ error: "origin" }, 403, h);

    const raw = await req.text();
    if (raw.length > 1000) return json({ error: "too_large" }, 413, h);
    let q;
    try { q = JSON.parse(raw); } catch { return json({ error: "bad_json" }, 400, h); }
    const topic = q.topic, lang = q.lang === "en" ? "en" : "zh";
    if (!TOPICS[topic]) return json({ error: "bad_topic" }, 400, h);
    let chart;
    try {
      chart = computeBazi({
        y: Math.trunc(+q.y), m: Math.trunc(+q.m), d: Math.trunc(+q.d),
        hour: q.hour === null || q.hour === undefined || q.hour === "" ? null : Math.trunc(+q.hour),
        minute: Math.trunc(+q.minute || 0), tz: +q.tz, gender: q.gender,
      });
    } catch { return json({ error: "bad_date" }, 400, h); }

    const kv = env.FORTUNE_KV;
    const ck = "r:" + await sha(chartKey(chart, topic, lang));
    const cached = await kv.get(ck);
    if (cached) return json({ chart, reading: JSON.parse(cached), cached: true }, 200, h);

    const ip = req.headers.get("CF-Connecting-IP") || "unknown";
    const { success } = await env.PER_IP.limit({ key: ip });
    if (!success) return json({ error: "slow_down" }, 429, h);
    const day = new Date().toISOString().slice(0, 10);
    const ipKey = `ip:${day}:${await sha(ip)}`;
    if ((+(await kv.get(ipKey)) || 0) >= +env.PER_IP_PER_DAY) return json({ error: "ip_daily" }, 429, h);
    const gKey = `g:${day}`;
    if ((+(await kv.get(gKey)) || 0) >= +env.DAILY_CAP) return json({ error: "site_daily" }, 429, h);
    await bump(kv, ipKey, 172800);
    await bump(kv, gKey, 172800);

    const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY });
    let msg;
    try {
      msg = await client.beta.messages.create({
        model: "claude-opus-5-5",
        max_tokens: 8000,
        betas: ["server-side-fallback-2026-07-01"],
        fallbacks: "default",
        output_config: { effort: "low", format: { type: "json_schema", schema: SCHEMA } },
        system: lang === "zh" ? SYSTEM_ZH : SYSTEM_EN,
        messages: [{ role: "user", content: chartText(chart, topic, lang) }],
      });
    } catch (e) {
      console.log("anthropic error", e?.status, e?.message);
      return json({ error: "upstream" }, 502, h);
    }
    if (msg.stop_reason === "refusal" || msg.stop_reason === "max_tokens") return json({ error: "upstream" }, 502, h);
    const text = msg.content.filter(b => b.type === "text").map(b => b.text).join("");
    let reading;
    try { reading = JSON.parse(text); } catch { return json({ error: "upstream" }, 502, h); }
    await kv.put(ck, JSON.stringify(reading));
    return json({ chart, reading, cached: false }, 200, h);
  },
};
