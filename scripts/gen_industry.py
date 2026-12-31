"""Industry research section: /industry/ hub and /industry/memory/ (+ /zh/), whose page is memory_page.py.

    python scripts/gen_industry.py

Prices come from content/memory_prices.json (monthly contracts kept by hand,
spot filled daily by update_memory_spot.py); memory stocks and earnings from
data/memory_stocks.json (update_memory_stocks.py). "Latest developments" mixes
the hand-written news in memory_prices.json with items written from that data. Photos and their credits
are in assets/industry/.
"""
import json
import datetime
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_industry"]
import gen_home as gh  # noqa: E402
import memory_deep  # noqa: E402
import seo  # noqa: E402
import tools_ui as ui  # noqa: E402
import zx_read  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc


def T(zh, a, b):
    return a if zh else b


CSS = """
.mm-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:6px 0 10px}
.mm-card{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.mm-card figure{margin:0;background:#fff;aspect-ratio:16/10;overflow:hidden}
.mm-card figure img{width:100%;height:100%;object-fit:cover;display:block;max-width:none}
.mm-card .bd{padding:16px 18px 18px;display:flex;flex-direction:column;gap:9px;flex:1}
.mm-card h3{margin:0;font-size:18px;color:#f1f5f9}
.mm-card h3 small{font-size:12px;color:#64748b;font-weight:500;margin-left:8px}
.mm-card p{margin:0;font-size:13.5px;line-height:1.75;color:#94a3b8}
.mm-card dl{margin:4px 0 0;display:grid;grid-template-columns:auto 1fr;gap:6px 12px;font-size:12.5px}
.mm-card dt{color:#64748b;white-space:nowrap}
.mm-card dd{margin:0;color:#cbd5e1;line-height:1.6}
.mm-card .px{margin-top:auto;padding-top:10px;border-top:1px solid #161d2a;font-size:12.5px;color:#94a3b8}
.mm-card .px b{font-family:'Space Mono',monospace;color:#00dc82;font-size:15px}
.mm-note{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:16px 18px;margin:6px 0 16px;font-size:13.5px;line-height:1.8;color:#94a3b8}
.mm-note b{color:#e2e8f0}
.mm-news{list-style:none;margin:6px 0 18px;padding:0;display:flex;flex-direction:column;gap:10px}
.mm-news li{background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:12px 16px;font-size:13.5px;line-height:1.8;color:#94a3b8}
.mm-news time{display:inline-block;min-width:92px;color:#00dc82;font-weight:600;font-size:12.5px}
.mm-news li.soon time{color:#f59e0b}
.mm-auto{display:inline-block;font-size:11px;color:#a78bfa;border:1px solid rgba(167,139,250,.4);border-radius:6px;padding:0 6px;margin-right:8px;line-height:18px}
.mm-lead{color:#cbd5e1;font-size:14.5px;line-height:1.85;margin:4px 2px 12px}
.mm-biz{display:block;font-size:11.5px;color:#64748b;margin-top:2px}
.ut td.l,.ut th.l{text-align:left}
.mm-news a{color:#64748b;font-size:12px;margin-left:6px;white-space:nowrap}
.mm-src{font-size:12px;line-height:1.9;color:#64748b;margin:8px 2px 0;padding-left:18px}
.mm-src a{color:#94a3b8}.mm-src a:hover{color:#00dc82}
.mm-tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:6px;border:1px solid #334155;color:#94a3b8;font-family:inherit}
.mm-tag.f{border-color:#f0a050;color:#f0a050}.mm-tag.a{border-color:#a78bfa;color:#a78bfa}
.ind-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:8px 0 40px}
.ind-card{display:block;background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;transition:border-color .2s}
.ind-card:hover{border-color:#00dc82}
.ind-grid{align-items:start}.ind-card img{width:100%;height:200px;object-fit:cover;display:block;background:#fff}
.ind-card div{padding:14px 16px 16px}
.ind-card b{display:block;color:#f1f5f9;font-size:17px;margin-bottom:6px}
.ind-card span{display:block;color:#94a3b8;font-size:13px;line-height:1.7}
.ind-grid.g2{grid-template-columns:repeat(2,minmax(0,1fr))}.ind-fig{position:relative;height:200px;background:radial-gradient(120% 90% at 100% 0,rgba(167,139,250,.10),transparent 60%),#070a10;border-bottom:1px solid #161d2a;padding:0!important}.ind-fig svg{position:absolute;left:0;right:0;bottom:0;width:100%;height:120px}.ind-fig p{position:relative;margin:0;padding:18px 18px 0}.ind-fig strong{display:block;font-family:'Space Mono',monospace;font-size:34px;line-height:1.1}.ind-fig small{display:block;color:#94a3b8;font-size:12.5px;margin-top:4px}.ind-card.soon{opacity:.55;pointer-events:none;border-style:dashed}
.ind-card.soon div{padding:22px 16px}
#mm-nand .s3,#mm-idx .s3,#mm-daily .s3{stroke-dasharray:none;stroke-width:2.2}#mm-nand .s4{stroke-width:1.9}
.zx-hero{position:relative;border:1px solid #1d2a3a;border-radius:20px;padding:22px 22px 12px;margin:4px 0 18px;overflow:hidden;
 background:radial-gradient(120% 90% at 100% 0%,rgba(0,220,130,.10),transparent 55%),radial-gradient(90% 80% at 0% 100%,rgba(96,165,250,.08),transparent 60%),linear-gradient(180deg,#0d131c,#0a0e14)}
.zx-top{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px 24px;margin-bottom:6px}
.zx-name{font-size:13px;letter-spacing:.08em;color:#00dc82;font-weight:600;text-transform:uppercase}
.zx-name span{color:#64748b;font-weight:500;letter-spacing:0;text-transform:none;margin-left:8px}
.zx-val{display:flex;align-items:baseline;gap:14px;margin-top:6px;flex-wrap:wrap}
.zx-val b{font-family:'Space Mono',monospace;font-size:clamp(38px,6vw,56px);line-height:1;color:#f8fafc;letter-spacing:-.03em}
.zx-val em{font-style:normal;font-family:'Space Mono',monospace;font-size:17px;font-weight:700}
.zx-val small{font-size:12px;color:#64748b}
.zx-chips{display:flex;flex-wrap:wrap;gap:8px}
.zx-chips div{background:rgba(6,8,13,.6);border:1px solid #1c2433;border-radius:12px;padding:8px 12px;min-width:92px}
.zx-chips small{display:block;font-size:11px;color:#64748b;margin-bottom:3px}
.zx-chips b{font-family:'Space Mono',monospace;font-size:14.5px}
.zx-ctl{display:flex;flex-wrap:wrap;align-items:center;gap:4px 0;margin:10px 0 2px}
.zx-ctl .lg{margin:0 0 10px auto}
#zx-ix .zxa{fill:url(#zxg);stroke:none}#zx-ix .s1{stroke-width:2.8;filter:drop-shadow(0 0 6px rgba(0,220,130,.45))}
#zx-ix .s2,#zx-ix .s3{stroke-width:1.5;stroke-dasharray:none;opacity:.9}
#mm-dram .zxa{fill:url(#zxg);stroke:none}#mm-nand .zxo{fill:url(#zxo);stroke:none}#mm-dram .s1{stroke-width:2.4}
#zx-ix .rf{stroke:#475569}#zx-ix .rft{fill:#64748b}
.zx-meth{font-size:12px;color:#64748b;line-height:1.75;margin:4px 2px 6px}
.zx-tb td.nm{font-family:inherit;text-align:left;color:#e2e8f0;white-space:nowrap}
.zx-tb td.nm small{display:block;color:#64748b;font-size:11px}
.zx-tb td.sp{padding:4px 10px;width:110px}
.zx-tb .spk{fill:none;stroke-width:1.6;stroke-linejoin:round}
html[lang=zh] .zx-tb .spk.up{stroke:#f04a5a}html[lang=zh] .zx-tb .spk.dn{stroke:#16c784}
html[lang=en] .zx-tb .spk.up{stroke:#16c784}html[lang=en] .zx-tb .spk.dn{stroke:#f04a5a}
.zx-tb .spk.fl{stroke:#94a3b8}
.zx-tb tr.gp td{background:#0d1219;color:#94a3b8;font-family:inherit;text-align:left;font-size:12px;letter-spacing:.04em}
@media(max-width:860px){.mm-cards,.ind-grid,.ind-grid.g2{grid-template-columns:1fr}}
@media(max-width:640px){.zx-hero{padding:16px 12px 8px;border-radius:16px}.zx-chips div{min-width:0;flex:1 1 40%}.zx-ctl .lg{margin:0 0 8px}}
"""

def seg(id_, opts, on):
    return (f'<div class="seg" id="{id_}" style="display:inline-flex;margin:0 8px 10px 0">' +
            "".join(f'<button type="button" data-v="{v}" class="{"on" if v == on else ""}">{t}</button>' for v, t in opts) + "</div>")


def chart(title, id_, cap="", extra=""):
    c = f'<p class="tcap">{cap}</p>' if cap else ""
    return f'<div class="uch"><h4>{title}</h4>{c}{extra}<div class="ct" id="{id_}"></div></div>'


def lg(items):
    return '<div class="lg">' + "".join(f'<span><i class="{c}"></i>{t}</span>' for c, t in items) + "</div>"


def h2(t, sub=""):
    s = f'<p class="tcap" style="margin:0 2px 10px">{sub}</p>' if sub else ""
    return f'<h2 style="font-size:21px;color:#f1f5f9;margin:38px 2px 6px">{t}</h2>{s}'


def kpis(items):
    return '<div class="ukp">' + "".join(f'<div><small>{a}</small><b class="{c}">{b}</b><em>{e}</em></div>' for a, b, e, c in items) + "</div>"


def mom(a, i):
    if i == 0 or a[i] is None or a[i - 1] is None:
        return None
    return (a[i] / a[i - 1] - 1) * 100


def pc(v):
    if v is None:
        return '<td class="mut">—</td>'
    c = "up" if v > 0 else "dn" if v < 0 else ""
    return f'<td class="{c}">{"+" if v > 0 else ""}{v:.1f}%</td>'


def first(a):
    return next(i for i, v in enumerate(a) if v is not None)


def money2(v):
    return "—" if v is None else f"${v:.2f}"


# The index's twelve products: id -> (group, kind, zh, en, where the monthly values live)
BASE = [("ddr4_8g_contract", "DRAM", "contract", "DDR4 8Gb 合约", "DDR4 8Gb contract", "dram_contract", "美元/颗", "$ per chip"),
        ("ddr4_8g_spot", "DRAM", "spot", "DDR4 8Gb 现货", "DDR4 8Gb spot", "dram_spot", "美元/颗", "$ per chip"),
        ("nand_128_contract", "NAND", "contract", "NAND 128Gb MLC 合约", "NAND 128Gb MLC contract", "nand_contract", "美元/颗", "$ per chip"),
        ("wafer_512_spot", "NAND", "spot", "512Gb TLC 晶圆现货", "512Gb TLC wafer spot", "nand_spot", "美元/片当量", "$ per 512Gb unit")]
ORDER = ["ddr4_8g_contract", "ddr4_16g_contract", "ddr5_8gb_sodimm_contract", "ddr4_8g_spot", "ddr4_16g_spot", "ddr5_16g_spot", "gddr6_8g_spot",
         "nand_128_contract", "nand_64_contract", "wafer_512_spot", "wafer_256_spot", "mlc_64g_spot"]


def products(M, H, S):
    """Each index product with its monthly values and its newest print (date, value)."""
    out = {}
    for k, grp, kind, zh, en, key, uz, ue in BASE:
        out[k] = {"group": grp, "kind": kind, "zh": zh, "en": en, "unit_zh": uz, "unit_en": ue, "values": M[key]}
    for k, it in M.get("items", {}).items():
        out[k] = dict(it)
    ms = M["months"]
    hi = H.get("items", {})
    for k, p in out.items():
        v = p["values"]
        li = max(i for i in range(len(v)) if v[i] is not None)
        p["last"] = (ms[li], v[li])
        newer = None
        if k == "ddr4_8g_spot":
            newer = (S["date"], next(r[1] for r in S["rows"] if r[0].startswith("DDR4 8Gb (1Gx8) 3200")))
        elif k == "wafer_512_spot" and S.get("wafer_date"):
            newer = (S["wafer_date"], next(r[1] for r in S["wafer"] if r[0] == "512Gb TLC"))
        elif p["kind"] == "spot":
            ds = sorted(d for d in hi if k in hi[d])
            newer = (ds[-1], hi[ds[-1]][k]) if ds else None
        p["now"] = newer if newer and newer[0][:7] > ms[li] else None
        p["asof"] = newer[0] if newer and newer[0][:7] >= ms[li] else ms[li]
    return {k: out[k] for k in ORDER if k in out}


def filled(v):
    """Interior gaps filled geometrically, for the index only; leading and trailing gaps stay empty."""
    v = list(v)
    idx = [i for i, x in enumerate(v) if x is not None]
    for a, b in zip(idx, idx[1:]):
        for j in range(a + 1, b):
            v[j] = v[a] * (v[b] / v[a]) ** ((j - a) / (b - a))
    return v


def chain(P, ids, n):
    """Equal-weight geometric mean of month-on-month changes, chained; first month = 100.
    A product joins from its first month and sits out any month it has no print for."""
    F = {k: filled(P[k]["values"]) for k in ids}
    out = [100.0]
    for t in range(1, n):
        r = [math.log(F[k][t] / F[k][t - 1]) for k in ids if F[k][t] is not None and F[k][t - 1] is not None]
        out.append(out[-1] * math.exp(sum(r) / len(r)) if r else out[-1])
    return out


def chain_now(P, ids, last):
    """The month-to-date point: products with a newer print move, the rest are carried flat."""
    r = []
    for k in ids:
        p, base = P[k], P[k]["values"][-1]
        r.append(math.log(p["now"][1] / base) if p["now"] and base else 0.0)
    return last * math.exp(sum(r) / len(r))


def zx_index(M, H):
    P = products(M, H, M["spot_now"])
    n = len(M["months"])
    groups = {"all": list(P), "dram": [k for k in P if P[k]["group"] == "DRAM"], "nand": [k for k in P if P[k]["group"] == "NAND"]}
    X = {g: chain(P, ids, n) for g, ids in groups.items()}
    nows = [p["now"][0] for p in P.values() if p["now"]]
    if nows:
        X["now_date"] = max(nows)
        for g, ids in groups.items():
            X[g + "_now"] = chain_now(P, ids, X[g][-1])
    return P, X


def ym(s, zh):
    return f"{s[:4]}年{int(s[5:])}月" if zh else s


def spark(v, m=None):
    pts = [(i, x) for i, x in enumerate(v) if x is not None]
    if len(pts) < 2:
        return ""
    lo, hi = min(math.log(x) for _, x in pts), max(math.log(x) for _, x in pts)
    n = len(v) - 1
    d = " ".join(f"{i / n * 96 + 2:.1f},{24 - (math.log(x) - lo) / ((hi - lo) or 1) * 20:.1f}" for i, x in pts)
    m = (pts[-1][1] / pts[-2][1] - 1) if m is None else m / 100
    c = "up" if m > 0.0005 else "dn" if m < -0.0005 else "fl"
    return f'<svg width="100" height="28" viewBox="0 0 100 28" aria-hidden="true"><polyline class="spk {c}" points="{d}"/></svg>'


def chg(a, b):
    return None if a is None or b is None else (a / b - 1) * 100


def shell(lang, title, desc, path):
    h = gh.shell(lang, f"{title} | ZX Capital", desc[:155], path, "industry")
    return h.replace("</head>", f"<style>{ui.CSS}{CSS}</style></head>") + '<div class="hx zt">'


def crumbs(zh, p, items):
    out = [f'<a href="{p}/">{T(zh, "首页", "Home")}</a>']
    for href, name in items:
        out.append(f'<a href="{p}{href}">{esc(name)}</a>' if href else f'<span style="color:var(--t)">{esc(name)}</span>')
    return '<div class="bc" style="margin:0">' + " <span>/</span> ".join(out) + "</div>"



# ---------------------------------------------------------------- news written from the data
CUR = {"USD": "$", "KRW": "₩", "JPY": "JP¥", "CNY": "CN¥"}


def dkey(d):
    return d if len(d) >= 10 and d[4] == "-" and d[7] == "-" else d[:7] + "-01"


def md(d, zh):
    y, m, dd = d[:10].split("-")
    return f"{int(m)}月{int(dd)}日" if zh else datetime.date(int(y), int(m), int(dd)).strftime("%b %-d" if os.name != "nt" else "%b %#d")


def big(v, cur, zh):
    """Revenue-sized amounts in the company's own currency."""
    if v is None:
        return "—"
    a = abs(v)
    if cur == "USD":
        return f"${v / 1e8:,.0f} 亿" if zh else (f"${v / 1e9:,.1f}B" if a < 1e12 else f"${v / 1e12:,.2f}T")
    unit = {"KRW": ("韩元", "KRW"), "JPY": ("日元", "JPY"), "CNY": ("元", "CNY")}.get(cur, (cur, cur))
    if zh:
        return f"{v / 1e12:,.1f} 万亿{unit[0]}" if a >= 1e12 else f"{v / 1e8:,.0f} 亿{unit[0]}"
    return f"{unit[1]} {v / 1e12:,.1f}tn" if a >= 1e12 else f"{unit[1]} {v / 1e9:,.1f}bn"


def sgn(v, d=1):
    return f"{'+' if v > 0 else ''}{v:.{d}f}%"


def streak(a, i):
    m = mom(a, i)
    if not m:
        return 0
    n = 0
    while i - n >= 1 and mom(a, i - n) is not None and (mom(a, i - n) > 0) == (m > 0) and mom(a, i - n) != 0:
        n += 1
    return n


def auto_news(zh, M, HJ, S, today):
    """Items written from the data each day: earnings ahead and results, the
    month's contract print, and big weekly spot moves. Hand items of the same
    kind close by in time win, so nothing is said twice."""
    hand = [n for n in (M.get("news") or [])]
    out = []

    def hand_near(kind, d, days=4):
        for n in hand:
            if n.get("kind") == kind:
                try:
                    if abs((datetime.date.fromisoformat(dkey(n["date"])) - datetime.date.fromisoformat(d)).days) <= days:
                        return True
                except ValueError:
                    pass
        return False

    # earnings ahead and results
    st = (S or {}).get("stocks", {})
    t0 = datetime.date.fromisoformat(today)
    for t, e in ((S or {}).get("earn") or {}).items():
        x = st.get(t)
        nd = e.get("next")
        if not x or not nd:
            continue
        dd = (datetime.date.fromisoformat(nd) - t0).days
        if 0 <= dd <= 21 and not any(n.get("upcoming") and n.get("tk") == t for n in hand):
            out.append(dict(date=nd, upcoming=True, auto=True,
                            text=T(zh, f"待看：{x['zh']}预计 {md(nd, True)}公布季度业绩。", f"Ahead: {x['en']} is due to report quarterly results on {md(nd, False)}."),
                            src="Yahoo Finance", url=f"https://finance.yahoo.com/quote/{t}/"))
    for ev in (S or {}).get("events", []):
        x = st.get(ev["tk"])
        if not x or (t0 - datetime.date.fromisoformat(ev["date"])).days > 120:
            continue
        cur = x["cur"]
        q = ev["qend"]
        zh_t = f"{x['zh']}公布截至 {int(q[:4])} 年 {int(q[5:7])} 月的季度业绩：营收 {big(ev['rev'], cur, True)}"
        en_t = f"{x['en']} reported the quarter to {datetime.date.fromisoformat(q):%b %Y}: revenue {big(ev['rev'], cur, False)}"
        if ev.get("yoy") is not None:
            zh_t += f"，同比 {sgn(ev['yoy'], 0)}"
            en_t += f", {sgn(ev['yoy'], 0)} year on year"
        if ev.get("gm") is not None:
            zh_t += f"；毛利率 {ev['gm']:.0f}%"
            en_t += f"; gross margin {ev['gm']:.0f}%"
        if ev.get("ni") is not None:
            zh_t += f"；净利润 {big(ev['ni'], cur, True)}"
            en_t += f"; net income {big(ev['ni'], cur, False)}"
        out.append(dict(date=ev["date"], auto=True, text=T(zh, zh_t + "。", en_t + "."), src="Yahoo Finance",
                        url=f"https://finance.yahoo.com/quote/{ev['tk']}/financials/"))

    # the month's contract print
    ms, dc, nc = M["months"], M["dram_contract"], M["nand_contract"]
    last = len(ms) - 1
    if dc[last] is not None and nc[last] is not None and not any(n.get("contract") == ms[last] for n in hand):
        y, m = int(ms[last][:4]), int(ms[last][5:])
        d = f"{y + m // 12}-{m % 12 + 1:02d}-01"
        parts_zh, parts_en = [], []
        for name, a in (("DDR4 8Gb", dc), ("NAND 128Gb MLC", nc)):
            mm, k = mom(a, last), streak(a, last)
            if mm is None:
                continue
            run_zh = f"，连续 {k} 个月{'上涨' if mm > 0 else '下跌'}" if k >= 2 else ""
            run_en = f", {k} {'rises' if mm > 0 else 'falls'} in a row" if k >= 2 else ""
            parts_zh.append(f"{name} {sgn(mm)} 至 ${a[last]:.2f}{run_zh}")
            parts_en.append(f"{name} {sgn(mm)} to ${a[last]:.2f}{run_en}")
        if parts_zh:
            out.append(dict(date=d, auto=True, text=T(zh, f"{ym(ms[last], True)}合约价：" + "；".join(parts_zh) + "。",
                                                       f"{datetime.date(y, m, 1):%B} contracts: " + "; ".join(parts_en) + "."),
                            src="TrendForce", url="https://www.trendforce.com/price/dram/dram_contract"))

    # big weekly spot moves
    days = (HJ or {}).get("days", {})
    if days:
        dl = max(days)
        base = [d for d in days if d <= (datetime.date.fromisoformat(dl) - datetime.timedelta(days=7)).isoformat()]
        if base and not hand_near("spot", dl):
            b = max(base)
            pz, pe = [], []
            for key, nm in (("DDR4 8Gb (1Gx8) 3200", "DDR4 8Gb"), ("DDR5 16Gb (2Gx8) 4800/5600", "DDR5 16Gb")):
                v, v0 = days[dl].get(key), days[b].get(key)
                if v and v0 and abs(v / v0 - 1) >= 0.05:
                    pz.append(f"{nm} {sgn((v / v0 - 1) * 100)} 至 ${v:.2f}")
                    pe.append(f"{nm} {sgn((v / v0 - 1) * 100)} to ${v:.2f}")
            if pz:
                out.append(dict(date=dl, auto=True, text=T(zh, f"DRAM 现货较 {md(b, True)}：" + "，".join(pz) + "。", f"DRAM spot since {md(b, False)}: " + ", ".join(pe) + "."),
                                src="DRAMeXchange", url="https://www.dramexchange.com/"))
    wf = (HJ or {}).get("wafer", {})
    if len(wf) >= 2:
        w1, w0 = sorted(wf)[-1], sorted(wf)[-2]
        v, v0 = wf[w1].get("512Gb TLC"), wf[w0].get("512Gb TLC")
        if v and v0 and abs(v / v0 - 1) >= 0.05 and not hand_near("spot", w1, 5):
            out.append(dict(date=w1, auto=True, text=T(zh, f"512Gb TLC 晶圆现货一周 {sgn((v / v0 - 1) * 100)}，至 ${v:.3f}。", f"512Gb TLC wafer spot {sgn((v / v0 - 1) * 100)} on the week, to ${v:.3f}."),
                            src="DRAMeXchange", url="https://www.dramexchange.com/"))
    return out


def fig(vals, color, big, small, bars=False, log=False):
    """Card header panel: a big number over a small chart drawn from real series values."""
    vs = [(math.log(v) if log else v) for v in vals if v is not None]
    lo, hi = min(vs + [0 if not log else min(vs)]), max(vs)
    W, H, n = 320, 120, len(vs)
    y = lambda v: H - 6 - (v - lo) / ((hi - lo) or 1) * (H - 18)
    if bars:
        bw = W / n
        body = "".join(f'<rect x="{i * bw + bw * .18:.1f}" y="{y(v):.1f}" width="{bw * .64:.1f}" height="{H - y(v):.1f}" rx="3" fill="{color}" opacity="{.45 + .55 * i / max(n - 1, 1):.2f}"/>' for i, v in enumerate(vs))
    else:
        pts = " ".join(f"{i / (n - 1) * W:.1f},{y(v):.1f}" for i, v in enumerate(vs))
        gid = "fg" + color.strip("#")
        body = (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" stop-opacity=".35"/>'
                f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
                f'<polygon points="0,{H} {pts} {W},{H}" fill="url(#{gid})"/><polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>')
    return (f'<div class="ind-fig"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none">{body}</svg>'
            f'<p><strong style="color:{color}">{big}</strong><small>{small}</small></p></div>')


def hub_page(lang, M, HI):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/"
    title = T(zh, "行业研究", "Industry research")
    lede = T(zh, "沿着 AI 的产业链往上游走：算力集群要芯片和存储，芯片之间要光模块连接，整座数据中心最后要电。每个环节都用真实价格、财报和建设数据跟踪。“大模型”板块讲各家模型谁最强、怎样训练出来、花多少钱。特斯拉和 SpaceX 各有一组专页，“大宗商品”板块跟踪白银、石油、铜和粮食；“稀土”板块讲十七种元素、出口管制、磁铁和海外供应链；“创新药”板块画出全球在研新药的版图，并跟踪重磅药、减肥药、中国创新药出海和癌症疫苗；“宏观经济”板块讲印钱、利率、通胀、国债和衰退。",
             "Following AI up its supply chain: compute clusters need chips and memory, the chips need optical links, and the whole data centre needs power. Each link is tracked with real prices, filings and build-out data. A page on building LLMs covers how the models themselves are trained and what that costs. Tesla and SpaceX each have a set of pages, the commodities section follows silver, oil, copper and grains, the rare-earths section covers the 17 elements, export controls, magnets and supply outside China, and the new-drugs section maps every medicine in trials and follows best sellers, weight-loss drugs, China and cancer vaccines. The macro section covers money, rates, inflation, debt and recessions.")
    h = shell(lang, title, lede, path)
    h += f'<header class="hub-h">{crumbs(zh, p, [(None, title)])}<h1>{esc(title)}</h1><p>{esc(lede)}</p></header>'
    P, X = zx_index(M, {"items": HI})
    xv = X.get("all_now") or X["all"][-1]
    ap = os.path.join(ROOT, "data", "industry_ai.json")
    D = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else None
    cards = []
    kp = os.path.join(ROOT, "data", "compute.json")
    if os.path.exists(kp):
        KE = json.load(open(kp, encoding="utf-8"))["epoch"]
        # the newest quarters hold only the makers that have already reported; stop where the total still grows
        ck = [(q, sum(v[0] for v in m.values())) for q, m in sorted(KE["cum"].items())]
        while len(ck) > 2 and ck[-1][1] < ck[-2][1]:
            ck.pop()
        n_ = ck[-1][1] * 1000
        cards.append((f"{p}/industry/ai/", fig([v for _, v in ck], "#a78bfa", T(zh, f"{n_ / 1e4:,.0f} 万", f"{n_ / 1e6:.1f}M"), T(zh, f"累计售出，折算成 H100 块数 · 到 {ck[-1][0][:4]} 年 {int(ck[-1][0][5]) * 3} 月", f"H100 equivalents sold so far · {ck[-1][0][4:]} {ck[-1][0][:4]}")),
                      T(zh, "AI 算力", "AI compute"),
                      T(zh, "谁拥有最多算力、云厂商花了多少钱、芯片卖了多少、GPU 租金、大合同、供应链和中国算力。十个页面，每日更新。",
                        "Who owns the most computing, what the clouds spend, chips sold, GPU rents, big contracts, the supply chain and China. Ten pages, updated daily.")))
    lp = os.path.join(ROOT, "data", "llm_dev.json")
    if os.path.exists(lp):
        LM = json.load(open(lp, encoding="utf-8"))["models"]
        ym_ = {}
        for m in LM:
            if m["date"] >= "2018":
                ym_[m["date"][:4]] = max(ym_.get(m["date"][:4], 0), m["flop"])
        tm = max(LM, key=lambda m: m["flop"])
        e = int(math.floor(math.log10(tm["flop"])))
        cards.append((f"{p}/industry/llm/", fig([ym_[k] for k in sorted(ym_)], "#22d3ee", f"{tm['flop'] / 10 ** e:.1f}e{e} FLOP",
                      T(zh, f"已知最大训练算力 · {tm['name']}", f"Largest known training run · {tm['name']}"), bars=True, log=True),
                      T(zh, "大模型", "Large Models"),
                      T(zh, "模型排名、更新速度、旗舰和开源模型，训练、微调、数据、推理、多模态、安全与隐私，最新技术。",
                        "Rankings, release pace, flagship and open models; training, fine-tuning, data, inference, multimodal, safety and privacy; new techniques.")))
    cards.append((f"{p}/industry/memory/", fig(X["all"], "#00dc82", f"{xv:,.0f}", T(zh, f"珍兴资本存储价格指数 · {ym(M['months'][0], zh)} = 100", f"ZX Memory Price Index · {M['months'][0]} = 100"), log=True),
                  T(zh, "存储芯片", "Memory chips"),
                  T(zh, f"DRAM、NAND、HBM 三类产品，{len(P)} 个品项近两年逐月价格。", f"DRAM, NAND and HBM, with two years of monthly prices for {len(P)} products.")))
    if os.path.exists(os.path.join(ROOT, "data", "tw_revenue.json")):
        import gen_tw_revenue
        vals, big, small = gen_tw_revenue.card(lang)
        cards.append((f"{p}/industry/taiwan-revenue/", fig(vals, "#22d3ee", big, small, bars=True),
                      T(zh, "台湾 AI 供应链月营收", "Taiwan AI supply chain"),
                      T(zh, "台积电、鸿海、广达等 32 家芯片和 AI 服务器公司，每月 10 日前公布上月营收，比季报早一两个月。",
                        "TSMC, Foxconn, Quanta and 29 more chip and AI-server makers, which report revenue every month, well ahead of quarterly results.")))
    if D:
        cn = D["cn_optical"]["300308"]["q"]
        qs = sorted(k for k in cn if k >= "2022Q1")
        cards.append((f"{p}/industry/optical/", fig([cn[k][0] for k in qs], "#60a5fa", T(zh, f"{cn[qs[-1]][0]:.0f} 亿元", f"¥{cn[qs[-1]][0] / 10:.1f}bn"),
                      T(zh, f"中际旭创 {qs[-1]} 单季营收", f"Innolight revenue, {qs[-1]}")),
                      T(zh, "光模块", "Optical modules"),
                      T(zh, "800G 到 1.6T 的换代、A 股与美股龙头逐季收入、产业链与股价。", "The 800G-to-1.6T upgrade, leaders' quarterly revenue in China and the US, the supply chain and share prices.")))
    pp = os.path.join(ROOT, "data", "power.json")
    if os.path.exists(pp):
        us = json.load(open(pp, encoding="utf-8"))["fred"]["us"]
        m = list(us)[-1]
        v = [x * 100 for x in us.values()][-120:]
        cards.append((f"{p}/industry/power/", fig(v[::3] + [v[-1]], "#f0a050", f"{v[-1]:.1f}¢",
                      T(zh, f"美国居民一度电，{int(m[5:])} 月", f"a kWh for US homes, {m}")),
                      T(zh, "电力", "Power"),
                      T(zh, "美国电厂和 AI 数据中心地图，各州电价、发电结构、数据中心用电、新增供给和电力股，七个板块。", "A map of US power plants and AI data centres, plus prices by state, the energy mix, demand, new supply and power stocks.")))
    tp = os.path.join(ROOT, "data", "tesla.json")
    TR = (json.load(open(tp, encoding="utf-8")).get("robotaxi") or {}) if os.path.exists(tp) else {}
    ta = [v for v in (TR.get("series") or {}).get("active", []) if v]
    if ta:
        cards.append((f"{p}/industry/tesla/", fig(ta[::max(1, len(ta) // 40)] + [ta[-1]], "#f472b6", f"{TR['active']:,}",
                      T(zh, f"Robotaxi 在运营车队 · {TR['day']}", f"Robotaxis in service · {TR['day']}"), log=True),
                      T(zh, "特斯拉", "Tesla"),
                      T(zh, "Robotaxi 车队逐日规模、FSD 付费客户和各市场开通情况、全球与中欧美销量。", "The robotaxi fleet day by day, paying FSD customers by market, and sales worldwide, in China, Europe and the US.")))
    sp = os.path.join(ROOT, "data", "spacex.json")
    if os.path.exists(sp):
        SX = json.load(open(sp, encoding="utf-8"))["px"]
        v = SX["y"]
        cards.append((f"{p}/industry/spacex/", fig(v[::max(1, len(v) // 40)] + [v[-1]], "#a684e6", f"${v[-1]:,.2f}", T(zh, f"SPCX 收盘价 · {SX['day']}", f"SPCX close · {SX['day']}")),
                      "SpaceX", T(zh, "火箭发射、星舰、星链、AI 算力、财报、估值拆解、解禁时间表和太空概念股。", "Launches, Starship, Starlink, AI computing, results, valuation, the unlock calendar and space stocks.")))
    mp = os.path.join(ROOT, "data", "macro.json")
    if os.path.exists(mp):
        MA = json.load(open(mp, encoding="utf-8"))["fred"]["M2SL"]
        v = [x for x in MA["v"][-240:] if x]
        m_ = int(MA["s"][:4]) * 12 + int(MA["s"][5:7]) - 1 + len(MA["v"]) - 1
        cards.append((f"{p}/industry/macro/", fig(v[::6] + [v[-1]], "#f2b56b", T(zh, f"{v[-1] / 1000:.1f} 万亿美元", f"${v[-1] / 1000:.1f}T"), T(zh, f"美国 M2 · {m_ // 12} 年 {m_ % 12 + 1} 月", f"US money supply (M2) · {m_ // 12}-{m_ % 12 + 1:02d}")),
                      T(zh, "宏观经济", "Macro economy"),
                      T(zh, "M2 和印钱、利率周期、各国央行、通胀、GDP、政府债务、衰退信号、资产表现和中国宏观。十一个页面，每日更新。",
                        "Money supply, rate cycles, central banks, inflation, GDP, debt, recession signals, how assets did, and China. Eleven pages, updated daily.")))
    cp = os.path.join(ROOT, "data", "commodities.json")
    if os.path.exists(cp):
        CM = json.load(open(cp, encoding="utf-8"))["px"]
        v = [x for x in CM["d"]["silver"] if x]
        cards.append((f"{p}/industry/commodities/", fig(v[::max(1, len(v) // 40)] + [v[-1]], "#7cd6f0", f"${CM['rows']['silver']['last']:,.2f}", T(zh, "白银，每盎司", "Silver, an ounce")),
                      T(zh, "大宗商品", "Commodities"), T(zh, "白银、石油、天然气、铜、其他金属、粮食、咖啡等软商品，23 种商品的涨跌、历史位置和供需。", "Silver, oil, natural gas, copper, other metals, grains and softs: price moves, history and supply for 23 commodities.")))
    rp = os.path.join(ROOT, "data", "rare_earths.json")
    if os.path.exists(rp):
        RE = json.load(open(os.path.join(ROOT, "content", "rare_earths.json"), encoding="utf-8"))["mag"]
        cards.append((f"{p}/industry/rare-earths/", fig([v for _, v in RE], "#f2b56b", T(zh, f"{RE[-1][1]:,} 吨", f"{RE[-1][1]:,} t"), T(zh, f"中国磁铁出口 · {RE[-1][0]}", f"China’s magnet exports · {RE[-1][0]}")),
                      T(zh, "稀土", "Rare earths"), T(zh, "十七种元素、产量和储量、价格、出口管制、磁铁和需求、海外供应链、龙头财报和稀土股。", "The 17 elements, output, prices, export controls, magnets, supply outside China, company results and stocks.")))
    if os.path.exists(os.path.join(ROOT, "data", "creators.json")):
        import gen_industry_creators
        v, n, s = gen_industry_creators.card("zh" if zh else "en")
        cards.append((f"{p}/industry/creators/", fig(v, "#b292f0", n, s, bars=True), T(zh, "自媒体", "Creators"),
                      T(zh, "YouTube 和 X 博主的粉丝、播放量和估算收入，按财经、时政、科技等类别排行，可以只看中文区。", "YouTube and X creators ranked by estimated income, by kind (finance, politics, tech and more), with a Chinese-language list.")))
    h += '<div class="ind-grid g2">'
    for href, f, t, d in cards:
        h += f'<a class="ind-card" href="{href}">{f}<div><b>{t}</b><span>{d}</span></div></a>'
    h += "</div>"
    cp = os.path.join(ROOT, "content", "oncology.json")
    if os.path.exists(cp):
        OC = json.load(open(cp, encoding="utf-8"))
        sp = os.path.join(ROOT, "data", "cancer_stats.json")
        if os.path.exists(sp):
            import gen_industry_onco
            gen_industry_onco.merge(OC, json.load(open(sp, encoding="utf-8")))
        sv = sorted(c["surv"][2] for c in OC["cancers"] if c["surv"][2] is not None)
        nc = len(OC["cancers"])
        us = OC["overall"]["us_surv"]
        h += h2(T(zh, "创新药", "New drugs"), T(zh, "全球在研新药版图，和癌症疫苗的最新试验结果。不是医疗建议。",
                                              "The world's new drugs on one map, and the latest cancer vaccine results. Not medical advice."))
        bp = os.path.join(ROOT, "data", "biotech.json")
        h += f'<div class="ind-grid g2{"" if os.path.exists(bp) else " one"}">'
        if os.path.exists(bp):
            B = json.load(open(bp, encoding="utf-8"))
            Y = B["starts"]["years"]
            h += (f'<a class="ind-card" href="{p}/industry/biotech/">'
                  + fig([Y[y]["k"]["adc"] for y in sorted(Y)], "#a684e6", f"{B['trials']['n']:,}", T(zh, "项在研新药试验 · 下方为每年新开的 ADC 试验", "drug trials under way · bars: new ADC trials a year"), bars=True)
                  + "<div><b>" + T(zh, "创新药版图", "The new-drug map") + "</b><span>"
                  + T(zh, "疾病和技术一张图，重磅药、减肥药、技术路线、中国创新药、FDA 审批、并购与授权、CRO/CDMO 和创新药股票。",
                      "Diseases by technology on one map, plus best sellers, weight-loss drugs, China, FDA approvals, deals and drug stocks.") + "</span></div></a>")
        h += (f'<a class="ind-card" href="{p}/industry/cancer-vaccine/">'
              + fig(sv, "#22d3ee", f"{us[0]}% → {us[2]}%", T(zh, f"美国癌症五年生存率，1975–77 → {OC['overall'].get('s_per', '2016–22')} · 下方为 {len(sv)} 个癌种", f"US five-year cancer survival, 1975–77 → {OC['overall'].get('s_per', '2016–22')} · bars: {len(sv)} cancers"), bars=True)
              + "<div><b>" + T(zh, "癌症疫苗", "Cancer vaccines") + "</b><span>"
              + T(zh, f"{nc} 个主要癌种按致死程度排序，死亡人数、五年生存率和几十年来的变化；各癌种疫苗和新药（含胰腺癌 RAS 抑制剂）的最新结果。",
                  f"{nc} major cancers ranked by how deadly they are, with deaths, five-year survival and decades of change; the latest results for vaccines and new drugs in each, including a RAS inhibitor for pancreatic cancer.")
              + "</span></div></a></div>")
    h += "</div>"
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": lede,
                           "url": "https://zxcapitalgroup.com" + path})
    g.page(path.lstrip("/") + "index.html", zx_ui.reskin(h, lang, path, path.replace("/zh/", "/"), css=("read.css",), js=("read.js",)))
    return path


def main():
    g.OUT = ROOT
    M = json.load(open(os.path.join(ROOT, "content", "memory_prices.json"), encoding="utf-8"))
    C = json.load(open(os.path.join(ROOT, "assets", "industry", "credits.json"), encoding="utf-8"))
    hp = os.path.join(ROOT, "data", "memory_spot.json")
    HJ = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
    H, HI = HJ.get("days", {}), HJ.get("items", {})
    sp = os.path.join(ROOT, "data", "memory_stocks.json")
    S = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else None
    out = []
    for lang in ("en", "zh"):
        out += [hub_page(lang, M, HI), *memory_deep.write(sys.modules[__name__], lang, M, C, H, HI, HJ, S)]
    print("wrote", *out)


if __name__ == "__main__":
    main()
