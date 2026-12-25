// Contact form of zxcapitalgroup.com: POST /api/contact
//
// A message is stored first and mailed second. If the mail does not go out, the Durable
// Object tries again after 2, 8 and 32 minutes and then every hour, so nothing a visitor sent is lost. Mailed messages are
// deleted after 90 days.
import { DurableObject } from "cloudflare:workers";

export const TOPICS = { business: "商务合作", license: "数据授权", bug: "数据有误或页面问题", other: "其他" };
const LIMITS = { name: 60, company: 100, contact: 120, message: 3000 };
const EMAIL = /^[^\s@<>",;:]+@[^\s@<>",;:]+\.[^\s@<>",;:]{2,}$/;
const HOUR = 3600e3, KEEP = 90 * 24 * HOUR;

const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });

async function sha(s) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 32);
}

// One visitor on IPv6 holds a whole /64.
export const ipKey = ip => (ip.includes(":") ? ip.split(":").slice(0, 4).join(":") : ip);

// Control characters out; line breaks stay only where `lines` allows them.
export function clean(v, max, lines) {
  let s = typeof v === "string" ? v : "";
  s = s.replace(/\r\n?/g, "\n").replace(lines ? /[\u0000-\u0009\u000b-\u001f\u007f]/g : /[\u0000-\u001f\u007f\u2028\u2029]/g, " ").trim();
  return [...s].slice(0, max).join("");
}

export function read(q) {
  const m = { topic: Object.hasOwn(TOPICS, q.topic) ? q.topic : "other", lang: q.lang === "en" ? "en" : "zh", page: clean(q.page, 200) };
  for (const k in LIMITS) m[k] = clean(q[k], LIMITS[k], k === "message");
  const missing = ["name", "contact", "message"].filter(k => !m[k]);
  return missing.length ? { missing } : { m };
}

export function mail(m, env) {
  const when = new Date(m.ts + 8 * HOUR).toISOString().slice(0, 16).replace("T", " ");
  return {
    to: env.CONTACT_TO,
    from: { email: env.MAIL_FROM, name: "珍兴资本网站留言" },
    ...(EMAIL.test(m.contact) ? { replyTo: m.contact } : {}),
    subject: `[网站留言] ${TOPICS[m.topic]} - ${m.company || m.name}`,
    // plain text only: what a visitor typed is never treated as markup
    text: [`类型：${TOPICS[m.topic]}`, `称呼：${m.name}`, `公司：${m.company || "未填"}`, `联系方式：${m.contact}`, "", m.message, "",
      "----", `时间：${when}（北京时间）`, `从哪一页来：${m.page || "未知"}`, `语言：${m.lang === "en" ? "英文页" : "中文页"}　地区：${m.country || "未知"}`,
      EMAIL.test(m.contact) ? "直接回复这封邮件，就会发给对方。" : "对方没有留邮箱，请用上面的联系方式回复。",
      "内容由访客填写，请留意其中的链接和付款要求。"].join("\n"),
  };
}

export class Inbox extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec("CREATE TABLE IF NOT EXISTS msg (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, sent INTEGER DEFAULT 0, body TEXT)");
    this.sql.exec("CREATE TABLE IF NOT EXISTS hits (day TEXT, ip TEXT, n INTEGER, PRIMARY KEY (day, ip))");
  }

  // Returns null when stored, else the reason it was refused.
  async add(m, ip, caps) {
    const day = new Date(m.ts + 8 * HOUR).toISOString().slice(0, 10);
    this.sql.exec("DELETE FROM hits WHERE day <> ?", day);
    const mine = this.sql.exec("SELECT n FROM hits WHERE ip = ?", ip).toArray()[0]?.n || 0;
    const all = this.sql.exec("SELECT COALESCE(SUM(n), 0) AS n FROM hits").one().n;
    if (mine >= caps.ip || all >= caps.day) return "too_many";
    this.sql.exec("INSERT INTO hits VALUES (?, ?, 1) ON CONFLICT (day, ip) DO UPDATE SET n = n + 1", day, ip);
    this.sql.exec("INSERT INTO msg (ts, body) VALUES (?, ?)", m.ts, JSON.stringify(m));
    // mailed from the alarm, so the visitor does not wait for it
    await this.ctx.storage.setAlarm(Date.now());
    return null;
  }

  async alarm() {
    this.sql.exec("DELETE FROM msg WHERE sent = 1 AND ts < ?", Date.now() - KEEP);
    let left = 0;
    for (const r of this.sql.exec("SELECT id, body FROM msg WHERE sent = 0 ORDER BY id LIMIT 20").toArray()) {
      try {
        await this.env.EMAIL.send(mail(JSON.parse(r.body), this.env));
        this.sql.exec("UPDATE msg SET sent = 1 WHERE id = ?", r.id);
      } catch (e) {
        left++;
        console.error("mail not sent", r.id, e?.code, e?.message);
      }
    }
    const waiting = this.sql.exec("SELECT COUNT(*) AS n FROM msg WHERE sent = 0").one().n;
    const fails = left ? ((await this.ctx.storage.get("fails")) || 0) + 1 : 0;
    await this.ctx.storage.put("fails", fails);
    if (waiting) await this.ctx.storage.setAlarm(Date.now() + (left ? Math.min(HOUR, 2 * 60e3 * 4 ** (fails - 1)) : 1000));
    else if (this.sql.exec("SELECT COUNT(*) AS n FROM msg").one().n) await this.ctx.storage.setAlarm(Date.now() + 24 * HOUR);
  }
}

export default {
  async fetch(req, env) {
    if (req.method !== "POST") return json({ error: "method" }, 405);
    if (!env.ALLOWED_ORIGINS.split(",").includes(req.headers.get("Origin") || "")) return json({ error: "origin" }, 403);
    const raw = await req.text();
    if (raw.length > 12000) return json({ error: "too_long" }, 413);
    let q;
    try { q = JSON.parse(raw); } catch { return json({ error: "bad_json" }, 400); }
    if (!q || typeof q !== "object") return json({ error: "bad_json" }, 400);
    // a hidden field people never see, and a form nobody can fill in under two seconds
    if (q.website || !(+q.took >= 2000)) return json({ ok: true });
    const { m, missing } = read(q);
    if (missing) return json({ error: "missing", fields: missing }, 400);
    const ip = ipKey(req.headers.get("CF-Connecting-IP") || "unknown");
    if (!(await env.PER_IP.limit({ key: ip })).success) return json({ error: "too_many" }, 429);
    const refused = await env.INBOX.get(env.INBOX.idFromName("main"))
      .add({ ...m, ts: Date.now(), country: req.cf?.country || "" }, await sha(ip), { ip: +env.PER_IP_PER_DAY, day: +env.DAILY_CAP });
    return refused ? json({ error: refused }, 429) : json({ ok: true });
  },
};
