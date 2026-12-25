"""LLM development page of the industry section: /industry/llm/ (+ /zh/).

    python scripts/gen_industry_llm.py

How a large language model is built: what it takes (compute, data, code),
each step from data to pre-training, post-training and safety, how models are
evaluated and watched, what training costs and how serving works.

Reads data/llm_dev.json (update_llm_dev.py: Epoch AI models, chips and
benchmarks, OpenRouter prices) and content/llm_dev.json (hand-kept
explanations, each linked to its source).
"""
import datetime
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_industry_llm"]
import gen_industry as gi  # noqa: E402
import zx_read  # noqa: E402
import zx_ui  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
gh, ui, g, esc, T = gi.gh, gi.ui, gi.g, gi.esc, gi.T
h2 = gi.h2

URL = "/industry/llm/"
SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
CONF = {"Confident": ("确定", "confident"), "Likely": ("较可能", "likely"), "Speculative": ("推测", "speculative")}
BCOL = {"gpqa": "#22d3ee", "swe": "#00dc82", "fm": "#a78bfa", "arc": "#f0a050"}

CSS = """
.lm-lede{color:#cbd5e1;font-size:15px;line-height:1.9;margin:0 0 20px;max-width:900px}
.lm-kpi{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:0 0 22px}
.lm-kpi div{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:14px 16px}
.lm-kpi small{display:block;color:#64748b;font-size:12px;margin-bottom:6px}
.lm-kpi b{display:block;font-family:'Space Mono',monospace;font-size:25px;color:#f1f5f9;line-height:1.15;letter-spacing:-.02em}
.lm-kpi b s{text-decoration:none;color:#64748b;font-size:16px}
.lm-kpi em{display:block;font-style:normal;color:#94a3b8;font-size:12px;margin-top:5px;line-height:1.5}
.lm-flow{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));gap:6px;margin:0 0 8px}
.lm-flow a{display:flex;flex-direction:column;justify-content:center;background:#0b0f16;border:1px solid #161d2a;border-radius:10px;padding:9px 10px;color:#e2e8f0;font-size:13px;text-align:center;line-height:1.35}
.lm-flow a:hover{border-color:#00dc82;color:#00dc82}
.lm-flow a small{display:block;color:#64748b;font-size:11px;margin-bottom:2px}
.lm-flow a.pre{background:linear-gradient(180deg,rgba(167,139,250,.10),#0b0f16)}
.lm-flow a.post{background:linear-gradient(180deg,rgba(0,220,130,.08),#0b0f16)}
.lm-flow a.ship{background:linear-gradient(180deg,rgba(240,160,80,.09),#0b0f16)}
.lm-3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:4px 0 18px}
.lm-card{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:16px 18px}
.lm-card h3{margin:0 0 8px;font-size:16px;color:#f1f5f9}
.lm-card p{margin:0;color:#cbd5e1;font-size:13.5px;line-height:1.85}
.lm-src{display:inline;color:#64748b;font-size:12px;margin-left:4px;white-space:nowrap}
.lm-src a{color:#64748b;border-bottom:1px dotted #334155}.lm-src a:hover{color:#00dc82}
.lm-tb{border:1px solid #161d2a;border-radius:14px;background:#0b0f16;overflow:auto;margin:6px 0 8px}
.lm-tb table{width:100%;border-collapse:collapse;font-size:13px;min-width:720px}
.lm-tb th{text-align:left;font-weight:500;color:#64748b;font-size:12px;padding:10px 12px;border-bottom:1px solid #1c2433;white-space:nowrap;background:#0e131b}
.lm-tb td{padding:9px 12px;border-bottom:1px solid rgba(28,36,51,.6);color:#cbd5e1;vertical-align:top;line-height:1.6}
.lm-tb tr:last-child td{border-bottom:0}
.lm-tb td.m{font-family:'Space Mono',monospace;color:#e2e8f0;white-space:nowrap}
.lm-tb td b{color:#f1f5f9;font-weight:600}
.lm-tb td small{display:block;color:#64748b;font-size:11px}
.lm-tb td.lm-nw{white-space:nowrap}
.lm-tag{display:inline-block;font-size:10.5px;color:#94a3b8;border:1px solid #1c2433;border-radius:999px;padding:0 6px;margin-left:5px;vertical-align:1px}
.lm-tag.o{color:#00dc82;border-color:rgba(0,220,130,.35)}
.lm-st{display:grid;grid-template-columns:44px minmax(0,1fr);gap:0 14px;margin:0 0 14px;scroll-margin-top:80px}
.lm-st .n{width:36px;height:36px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-family:'Space Mono',monospace;font-size:14px;color:#0b0f16;font-weight:700;margin-top:2px}
.lm-st h3{margin:4px 0 6px;font-size:17px;color:#f1f5f9}
.lm-st p{margin:0;color:#cbd5e1;font-size:14px;line-height:1.9}
.lm-st .bd{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:14px 18px}
.lm-ch{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:14px 16px 10px;margin:8px 0 10px}
.lm-ch h4{margin:0 0 2px;color:#e2e8f0;font-size:14px;font-weight:600}
.lm-ch p.c{margin:0 0 6px;color:#64748b;font-size:12px}
.lm-ch svg{width:100%;height:auto;display:block;overflow:visible}
.lm-ch svg text{font-family:'Space Mono',monospace;font-size:10px;fill:#64748b}
.lm-ch svg text.l{fill:#cbd5e1;font-family:inherit;font-size:10.5px}
.lm-ch svg .g{stroke:#1c2433;stroke-width:1}
.lm-ch svg circle:hover{stroke:#fff;stroke-width:1.5}
.lm-ch .lg{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:#94a3b8;margin:6px 0 0}
.lm-ch .lg i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;vertical-align:0}
.lm-2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.lm-2 .lm-ch{margin:0}
.lm-bm b{font-family:'Space Mono',monospace;font-size:20px;color:#f1f5f9}
.lm-mon{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:6px 0 14px}
.lm-cost{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;align-items:center}
.lm-bar{display:grid;grid-template-columns:84px minmax(0,1fr) auto;gap:10px;align-items:center;font-size:13px;color:#cbd5e1;margin:7px 0}
.lm-bar span.t{height:10px;background:#111827;border-radius:5px;overflow:hidden}
.lm-bar span.t i{display:block;height:100%;background:#a78bfa;border-radius:5px}
.lm-bar b{font-family:'Space Mono',monospace;font-weight:400;color:#e2e8f0;font-size:12px;text-align:right;white-space:nowrap}
@media(max-width:860px){.lm-flow{grid-template-columns:repeat(3,minmax(0,1fr))}.lm-kpi{grid-template-columns:repeat(2,minmax(0,1fr))}.lm-3,.lm-2,.lm-mon,.lm-cost{grid-template-columns:1fr}.lm-kpi b{font-size:21px}.lm-st{grid-template-columns:36px minmax(0,1fr);gap:0 10px}.lm-st .n{width:30px;height:30px;font-size:12px}}
"""


def sci(v):
    e = int(math.floor(math.log10(v)))
    m = v / 10 ** e
    return f"{m:.1f}×10{str(e).translate(SUP)}"


def big(v, zh, unit=""):
    """1.56e13 -> 15.6 万亿 / 15.6T."""
    if v is None:
        return "—"
    if zh:
        for d, s in ((1e12, "万亿"), (1e8, "亿"), (1e4, "万")):
            if v >= d:
                x = v / d
                return f"{x:,.1f}".rstrip("0").rstrip(".") + " " + s + unit
        return f"{v:,.0f}{unit}"
    for d, s in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if v >= d:
            x = v / d
            return (f"{x:,.1f}".rstrip("0").rstrip(".") if x < 100 else f"{x:,.0f}") + s
    return f"{v:,.0f}"


def usd(v, zh):
    if v is None:
        return "—"
    if zh:
        return f"{v / 1e8:.2f} 亿美元" if v >= 1e8 else f"{v / 1e4:,.0f} 万美元"
    return f"${v / 1e9:.2f}bn" if v >= 1e9 else f"${v / 1e6:,.1f}M"


def yr(d):
    y, m, dd = (int(x) for x in d[:10].split("-"))
    return y + (m - 1) / 12 + (dd - 1) / 365


def fit(pts):
    """Least-squares slope of log10(y) on year; returns growth per year."""
    n = len(pts)
    if n < 5:
        return None
    mx = sum(x for x, _ in pts) / n
    my = sum(math.log10(y) for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    b = sum((x - mx) * (math.log10(y) - my) for x, y in pts) / sxx
    return 10 ** b, b, my - b * mx


def src(C, idx):
    if not idx:
        return ""
    return '<span class="lm-src">' + " · ".join(
        f'<a href="{C["sources"][i][1]}" target="_blank" rel="noopener">{esc(C["sources"][i][0].split(" — ")[0])}</a>' for i in idx) + "</span>"


def short(name):
    """Epoch benchmark model ids: 'gpt-6.2-astra_max' -> 'gpt-6.2-astra (max)'."""
    base, _, eff = name.partition("_")
    return base + (f" ({eff})" if eff and eff != "unknown" else "")


def scatter(zh, rows, key, title, cap, fmt, label_top, gr):
    """Log-scale dot chart over time: frontier models highlighted, fitted trend dashed."""
    W, H, L, R, Tp, B = 860, 330, 58, 16, 14, 26
    pts = [(yr(m["date"]), m[key], m) for m in rows if m.get(key)]
    x0, x1 = math.floor(min(p[0] for p in pts)), max(p[0] for p in pts) + .3
    lo = math.floor(math.log10(min(p[1] for p in pts)))
    hi = math.ceil(math.log10(max(p[1] for p in pts)) + .15)
    X = lambda x: L + (x - x0) / (x1 - x0) * (W - L - R)
    Y = lambda v: Tp + (1 - (math.log10(v) - lo) / (hi - lo)) * (H - Tp - B)
    s = f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">'
    step = 1 if hi - lo <= 7 else 2
    for e in range(lo, hi + 1, step):
        s += f'<line class="g" x1="{L}" x2="{W - R}" y1="{Y(10 ** e):.1f}" y2="{Y(10 ** e):.1f}"/><text x="{L - 6}" y="{Y(10 ** e) + 3:.1f}" text-anchor="end">{fmt(10 ** e)}</text>'
    for y in range(int(x0), int(x1) + 1):
        s += f'<text x="{X(y):.1f}" y="{H - 6}" text-anchor="middle">{y}</text>'
    if gr:
        k, b, a = gr["fit"]
        xa, xb = gr["from"], x1 - .2
        s += (f'<line x1="{X(xa):.1f}" y1="{Y(10 ** (a + b * xa)):.1f}" x2="{X(xb):.1f}" y2="{Y(10 ** (a + b * xb)):.1f}" '
              f'stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5 5" opacity=".8"/>')
    for x, v, m in sorted(pts, key=lambda p: p[2]["frontier"]):
        c = "#00dc82" if m["frontier"] else "#475569"
        tip = f'{m["name"]} · {m["org"]} · {m["date"]} · {fmt(v, True)}'
        s += f'<circle cx="{X(x):.1f}" cy="{Y(v):.1f}" r="{4.2 if m["frontier"] else 3.2}" fill="{c}" fill-opacity="{.9 if m["frontier"] else .6}" stroke="#070a10" stroke-width="1"><title>{esc(tip)}</title></circle>'
    placed = []
    for x, v, m in sorted(label_top(pts), key=lambda p: -p[1]):
        anc = "end" if X(x) > W - 150 else "start"
        dx = -7 if anc == "end" else 7
        w = 6.2 * len(m["name"])
        x_a = X(x) + dx - (w if anc == "end" else 0)
        box = (x_a, Y(v) - 6, x_a + w, Y(v) + 6)
        if any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in placed):
            continue                      # skip a label that would overlap one already drawn
        placed.append(box)
        s += f'<text class="l" x="{X(x) + dx:.1f}" y="{Y(v) + 3.5:.1f}" text-anchor="{anc}">{esc(m["name"])}</text>'
    s += "</svg>"
    lg = (f'<div class="lg"><span><i style="background:#00dc82"></i>{T(zh, "前沿模型（Epoch 标注）", "Frontier models (per Epoch)")}</span>'
          f'<span><i style="background:#475569"></i>{T(zh, "其他知名模型", "Other notable models")}</span>'
          + (f'<span><i style="background:none;border-top:2px dashed #94a3b8;border-radius:0;height:0;width:14px"></i>'
             f'{T(zh, f"前沿模型趋势：每年 ×{gr["fit"][0]:.1f}", f"Frontier trend: ×{gr["fit"][0]:.1f} a year")}</span>' if gr else "") + "</div>")
    return f'<div class="lm-ch"><h4>{title}</h4><p class="c">{cap}</p><div class="lm-sc">{s}</div>{lg}</div>'


def bench_chart(zh, key, B):
    fr = B["front"]
    W, H, L, R, Tp, Bt = 420, 210, 32, 12, 16, 24
    x0, x1 = yr(fr[0][0]) - .1, max(yr(datetime.date.today().isoformat()), yr(fr[-1][0])) + .05
    X = lambda x: L + (x - x0) / (x1 - x0) * (W - L - R)
    Y = lambda v: Tp + (1 - v / 100) * (H - Tp - Bt)
    c = BCOL.get(key, "#22d3ee")
    s = f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(B["label"])}">'
    for v in (0, 25, 50, 75, 100):
        s += f'<line class="g" x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/><text x="{L - 5}" y="{Y(v) + 3:.1f}" text-anchor="end">{v}</text>'
    for y in range(math.ceil(x0), int(x1) + 1):
        s += f'<text x="{X(y):.1f}" y="{H - 5}" text-anchor="middle">{y}</text>'
    d, prev = [], None
    for dt, v, m, o in fr:
        x = X(yr(dt))
        if prev is not None:
            d.append(f"{x:.1f},{Y(prev):.1f}")
        d.append(f"{x:.1f},{Y(v):.1f}")
        prev = v
    d.append(f"{X(x1):.1f},{Y(prev):.1f}")
    s += f'<polyline points="{" ".join(d)}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>'
    for dt, v, m, o in fr:
        s += f'<circle cx="{X(yr(dt)):.1f}" cy="{Y(v):.1f}" r="3.6" fill="{c}" stroke="#070a10" stroke-width="1"><title>{esc(f"{short(m)} · {o} · {dt} · {v:.1f}%")}</title></circle>'
    s += "</svg>"
    last = fr[-1]
    cap = T(zh, f"历来最高分，{fr[0][0][:7]} 起 · 最新纪录 {short(last[2])}（{last[0]}）· Epoch AI 共测 {B['n']} 个模型",
            f"Best score to date since {fr[0][0][:7]} · latest record {short(last[2])} ({last[0]}) · {B['n']} models run by Epoch AI")
    return (f'<div class="lm-ch lm-bm"><h4>{esc(B["label"])} <b style="color:{c}">{last[1]:.1f}%</b></h4>'
            f'<p class="c">{esc(cap)}</p>{s}</div>')


def ptime(h):
    return None if not h else h / 24


def page(lang, C, D):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = p + URL
    M = D["models"]
    title = T(zh, "大模型开发", "Building large language models")
    desc = T(zh, "大模型是怎么开发出来的：需要的算力、数据和代码，预训练、监督微调、偏好对齐、强化学习和安全对齐各步骤，评估与监测方法，训练成本和推理部署。模型、芯片、基准分数和 API 价格每天自动更新。",
             "How large language models are built: the compute, data and code they need; pre-training, fine-tuning, preference tuning, reinforcement learning and safety; how they are evaluated and watched; training cost, serving and API prices. Models, chips, benchmarks and prices update daily.")
    fx = D.get("fetched", "—")
    meta = T(zh, f"数据：Epoch AI（CC BY 4.0）· OpenRouter，自动更新于 {fx} · 方法说明人工核对至 {C['updated']}",
             f"Data: Epoch AI (CC BY 4.0) · OpenRouter, refreshed {fx} · explanations checked to {C['updated']}")
    h = gi.shell(lang, title, desc, path).replace("</style></head>", CSS + "</style></head>")
    h += (f'<header class="hub-h">{gi.crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, title)])}'
          f'<h1>{esc(title)}</h1><div class="meta">{meta}</div></header>')
    h += f'<p class="lm-lede">{esc(C["intro_zh"] if zh else C["intro_en"])}</p>'

    # ---- headline numbers
    top = max(M, key=lambda m: m["flop"])
    fr = [(yr(m["date"]), m["flop"]) for m in M if m["frontier"] and m["date"] >= "2020"]
    gr = fit(fr)
    cm = [m for m in M if m.get("cost")]
    ctop = max(cm, key=lambda m: m["cost"])
    cfit = fit([(yr(m["date"]), m["cost"]) for m in cm if m["frontier"] and m["date"] >= "2020"])
    gp = D["bench"].get("gpqa", {}).get("front", [[None, None, "", ""]])[-1]
    cz = CONF.get(ctop["conf"], (ctop["conf"], ctop["conf"]))
    tz = CONF.get(top["conf"], (top["conf"], top["conf"]))
    h += ('<div class="lm-kpi">'
          + f'<div><small>{T(zh, "已知最大的训练算力", "Largest known training run")}</small><b>{sci(top["flop"])}<s> FLOP</s></b><em>{esc(top["name"])} · {top["date"][:7]} · {T(zh, "Epoch 估算，" + tz[0], "Epoch estimate, " + tz[1])}</em></div>'
          + f'<div><small>{T(zh, "前沿模型训练算力增速", "Frontier training compute growth")}</small><b>×{gr[0]:.1f}<s>{T(zh, " /年", " /yr")}</s></b><em>{T(zh, f"2020 年以来 {len(fr)} 个前沿模型的对数趋势", f"Log trend of {len(fr)} frontier models since 2020")}</em></div>'
          + f'<div><small>{T(zh, "最贵的一次训练（估算）", "Costliest training run (estimate)")}</small><b>{usd(ctop["cost"], zh)}</b><em>{esc(ctop["name"])} · {T(zh, "Epoch 估算的算力成本，" + cz[0], "Epoch compute-cost estimate, " + cz[1])}</em></div>'
          + f'<div><small>{T(zh, "GPQA Diamond 最高分", "Best GPQA Diamond score")}</small><b>{gp[1]:.1f}<s>%</s></b><em>{esc(short(gp[2]))} · {gp[0]} · {T(zh, "博士专家约 65%", "PhD experts ~65%")}</em></div>'
          + "</div>")

    # ---- the flow
    st = C["stages"]
    cls = {"data": "pre", "pretrain": "pre", "mid": "pre", "sft": "post", "pref": "post", "rl": "post", "safety": "post"}
    flow = []
    for i, s in enumerate(st, 1):
        flow.append(f'<a class="{cls.get(s["id"], "")}" href="#{s["id"]}"><small>{i:02d}</small>{esc(s["zh"] if zh else s["en"])}</a>')
    flow.append(f'<a class="ship" href="#eval"><small>{len(st) + 1:02d}</small>{T(zh, "评估", "Evaluation")}</a>')
    flow.append(f'<a class="ship" href="#serve"><small>{len(st) + 2:02d}</small>{T(zh, "推理部署", "Serving")}</a>')
    h += '<nav class="lm-flow" aria-label="steps">' + "".join(flow) + "</nav>"
    h += '<p class="tcap">' + T(zh, "粉色为预训练阶段，紫色为后训练阶段，橙色为发布前后。点击跳到对应说明。",
                                 "Pink: pre-training. Violet: post-training. Orange: release and after. Click to jump to each step.") + "</p>"

    # ---- what it takes
    h += h2(T(zh, "需要什么：算力、数据、代码", "What it takes: compute, data, code"))
    h += '<div class="lm-3">' + "".join(
        f'<div class="lm-card"><h3>{esc(n["zh"] if zh else n["en"])}</h3><p>{esc(n["zh_b"] if zh else n["en_b"])}{src(C, n["src"])}</p></div>'
        for n in C["needs"]) + "</div>"

    # training runs with known hardware
    runs = sorted((m for m in M if m.get("chips") and m.get("hw") and m["date"] >= "2022"), key=lambda m: -m["flop"])[:12]
    h += f'<h3 style="color:#e2e8f0;font-size:16px;margin:22px 2px 4px">{T(zh, "公开了硬件的大型训练", "Large training runs with disclosed hardware")}</h3>'
    h += '<p class="tcap" style="margin:0 2px 6px">' + T(zh, "按训练算力排序。参数一栏括号内为每个 token 激活的参数（混合专家模型）。数据来自 Epoch AI，未披露的项目留空。",
                                                         "Sorted by training compute. Brackets give parameters active per token (mixture-of-experts models). Data from Epoch AI; blanks were not disclosed.") + "</p>"
    h += '<div class="lm-tb"><table><thead><tr>' + "".join(f"<th>{x}</th>" for x in (
        T(zh, "模型", "Model"), T(zh, "发布", "Released"), T(zh, "训练算力", "Compute"), T(zh, "参数", "Parameters"),
        T(zh, "训练 token", "Tokens"), T(zh, "硬件", "Hardware"), T(zh, "训练时长", "Duration"), T(zh, "Epoch 成本估算", "Epoch cost est."))) + "</tr></thead><tbody>"
    for m in runs:
        pa = big(m["params"], zh) if m["params"] else "—"
        if m.get("active") and m["params"] and m["active"] < m["params"] * .9:
            pa += f' <small>({big(m["active"], zh)})</small>'
        days = ptime(m["hours"])
        cf = "" if m["conf"] in ("Confident", "") else f'<span class="lm-tag">{T(zh, "估算：", "est. ")}{CONF.get(m["conf"], (m["conf"], m["conf"]))[0 if zh else 1]}</span>'
        h += (f'<tr><td><b>{esc(m["name"])}</b>{"<span class=\"lm-tag o\">" + T(zh, "开放权重", "open weights") + "</span>" if m["open"] else ""}{cf}<small>{esc(m["org"])}</small></td>'
              f'<td class="m">{m["date"][:7]}</td><td class="m">{sci(m["flop"])}</td><td class="m">{pa}</td>'
              f'<td class="m">{big(m["tokens"], zh)}</td><td class="lm-nw">{m["chips"]:,.0f} × {esc(m["hw"].replace("NVIDIA ", ""))}</td>'
              f'<td class="m">{T(zh, f"{days:.0f} 天", f"{days:.0f} days") if days else "—"}</td><td class="m">{usd(m["cost"], zh)}</td></tr>')
    h += "</tbody></table></div>"

    # chips
    h += f'<h3 style="color:#e2e8f0;font-size:16px;margin:22px 2px 4px">{T(zh, "训练用的芯片", "The chips")}</h3>'
    h += '<p class="tcap" style="margin:0 2px 6px">' + T(zh, "单芯片规格，稠密运算。BF16 是训练的常用精度，FP8 和 FP4 主要用于推理和新一代训练。H800 是英伟达为中国市场降低互联带宽的 H100 版本。数据来自 Epoch AI。",
                                                         "Per chip, dense operations. BF16 is the usual training precision; FP8 and FP4 serve inference and newer training. The H800 is Nvidia's China-market H100 with reduced interconnect bandwidth. Data from Epoch AI.") + "</p>"
    h += '<div class="lm-tb"><table><thead><tr>' + "".join(f"<th>{x}</th>" for x in (
        T(zh, "芯片", "Chip"), T(zh, "发布", "Released"), "BF16 (TFLOP/s)", "FP8", "FP4", T(zh, "显存", "Memory"),
        T(zh, "显存带宽", "Bandwidth"), T(zh, "功耗", "Power"))) + "</tr></thead><tbody>"
    for c in sorted(D["hardware"], key=lambda c: c["date"]):
        tf = lambda v: f"{v / 1e12:,.0f}" if v else "—"
        h += (f'<tr><td><b>{esc(c["name"].replace("NVIDIA ", "").replace("Google ", "").replace("Amazon ", "").replace("AMD Instinct ", ""))}</b><small>{esc(c["maker"])}</small></td>'
              f'<td class="m">{c["date"][:7]}</td><td class="m">{tf(c["bf16"])}</td><td class="m">{tf(c["fp8"])}</td><td class="m">{tf(c["fp4"])}</td>'
              f'<td class="m">{f"{c["mem"] / 1e9:.0f} GB" if c["mem"] else "—"}</td><td class="m">{f"{c["bw"] / 1e12:.1f} TB/s" if c["bw"] else "—"}</td>'
              f'<td class="m">{f"{c["tdp"]:,.0f} W" if c["tdp"] else "—"}</td></tr>')
    h += "</tbody></table></div>"
    h += '<p class="tcap">' + T(zh, f'集群规模、数据中心和用电见 <a href="{p}/industry/ai/">AI 算力集群</a> 和 <a href="{p}/industry/power/">电力</a> 页。',
                                 f'Cluster sizes, data centres and power: see the <a href="{p}/industry/ai/">AI compute</a> and <a href="{p}/industry/power/">power</a> pages.') + "</p>"

    # code stack
    h += f'<h3 style="color:#e2e8f0;font-size:16px;margin:22px 2px 4px">{T(zh, "用到的代码", "The code")}</h3>'
    h += '<div class="lm-tb"><table><thead><tr>' + "".join(f"<th>{x}</th>" for x in (T(zh, "层次", "Layer"), T(zh, "常用开源代码", "Common open-source code"), T(zh, "做什么", "What it does"))) + "</tr></thead><tbody>"
    for r in C["stack"]:
        h += f'<tr><td class="lm-nw"><b>{esc(r[0] if zh else r[1])}</b></td><td class="lm-nw">{esc(r[2])}</td><td>{esc(r[3] if zh else r[4])}</td></tr>'
    h += "</tbody></table></div>"

    # ---- steps
    h += h2(T(zh, "开发步骤", "The steps"))
    col = {"pre": "#a78bfa", "post": "#00dc82"}
    for i, s in enumerate(st, 1):
        h += (f'<div class="lm-st" id="{s["id"]}"><div class="n" style="background:{col.get(cls.get(s["id"]), "#f0a050")}">{i:02d}</div>'
              f'<div class="bd"><h3>{esc(s["zh"] if zh else s["en"])}</h3><p>{esc(s["zh_b"] if zh else s["en_b"])}{src(C, s["src"])}</p></div></div>')

    # ---- evaluation
    h += f'<div id="eval" style="scroll-margin-top:80px"></div>' + h2(T(zh, "评估与监测", "Evaluation and monitoring"))
    h += '<div class="lm-mon">' + "".join(
        f'<div class="lm-card"><h3>{esc(m[0] if zh else m[1])}</h3><p>{esc(m[2] if zh else m[3])}{src(C, m[4])}</p></div>' for m in C["monitor"]) + "</div>"
    h += '<div class="lm-2">' + "".join(bench_chart(zh, k, D["bench"][k]) for k in ("gpqa", "swe", "fm", "arc") if k in D["bench"]) + "</div>"
    h += '<p class="tcap">' + T(zh, "每张图只画刷新纪录的成绩，阶梯线即当时的最高分。括号里是推理强度设置。Epoch AI 用统一设置独立重测，分数可能与厂商自报不同；SWE-bench 和 FrontierMath 的测试频率较低，最新模型可能尚未收录。",
                                 "Each chart plots only record-setting scores; the step line is the best score at the time. Brackets give the reasoning-effort setting. Epoch AI reruns every model under uniform settings, so scores can differ from vendors' own; SWE-bench and FrontierMath are run less often, so the newest models may be missing.") + "</p>"

    # ---- cost
    h += h2(T(zh, "训练成本", "Training cost"))

    def lbl_c(pts):
        best, out = {}, []
        for x, v, m in pts:
            y = int(x)
            if y >= 2019 and (y not in best or v > best[y][1]):
                best[y] = (x, v, m)
        return list(best.values())

    fmt_f = lambda v, full=False: (sci(v) + " FLOP") if full else f"1e{round(math.log10(v))}"
    h += scatter(zh, [m for m in M], "flop", T(zh, "语言模型的训练算力（FLOP，对数刻度）", "Training compute of language models (FLOP, log scale)"),
                 T(zh, f"Epoch AI 收录的 {len(M)} 个知名语言模型，悬停查看名称。标注的是每年算力最大的模型。", f"{len(M)} notable language models tracked by Epoch AI; hover for names. Labelled: the largest of each year."),
                 fmt_f, lbl_c, {"fit": gr, "from": 2020})
    cg = {"fit": cfit, "from": 2020} if cfit else None
    fmt_c = lambda v, full=False: usd(v, zh) if full else (f"${v / 1e6:g}M" if v >= 1e6 else f"${v / 1e3:g}K" if v >= 1e3 else f"${v:g}")
    h += scatter(zh, cm, "cost", T(zh, "最终训练的算力成本（2023 年美元，对数刻度）", "Compute cost of the final training run (2023 US$, log scale)"),
                 T(zh, f"Epoch AI 对 {len(cm)} 个模型的估算：按硬件摊销和电费计，不含研究实验、失败的训练、数据和人员。", f"Epoch AI's estimates for {len(cm)} models: hardware amortisation plus energy, excluding research, failed runs, data and staff."),
                 fmt_c, lambda pts: sorted(pts, key=lambda p: -p[1])[:4], cg)
    if cfit:
        h += '<p class="tcap">' + T(zh, f"2020 年以来，前沿训练算力每年增长约 {gr[0]:.1f} 倍，单次训练的估算成本每年增长约 {cfit[0]:.1f} 倍；成本涨得慢，是因为同样的钱每年能买到更多算力。",
                                     f"Since 2020 frontier training compute has grown about {gr[0]:.1f}× a year and the estimated cost of a run about {cfit[0]:.1f}× a year; cost rises more slowly because each dollar buys more compute every year.") + "</p>"
    cc = C["cost_case"]
    tot = sum(r[2] for r in cc["rows"])
    bt = T(zh, "一次训练的账单：DeepSeek-V3", "One run itemised: DeepSeek-V3")
    h += zx_read.titled(lang, f'<h3 style="color:#e2e8f0;font-size:16px;margin:0">{bt}</h3>', "bill", bt, "uhd lm-hd") + '<div class="lm-cost"><div class="lm-card">'
    for r in cc["rows"]:
        h += (f'<div class="lm-bar"><span>{esc(r[0] if zh else r[1])}</span><span class="t"><i style="width:{max(r[2] / tot * 100, .8):.1f}%"></i></span>'
              f'<b>{T(zh, f"{r[2] / 10:,.1f} 万小时", f"{r[2]:,}K h")} · ${r[3]:.3g}M</b></div>')
    h += (f'<div class="lm-bar" style="border-top:1px solid #1c2433;padding-top:8px"><span><b style="text-align:left;color:#f1f5f9">{T(zh, "合计", "Total")}</b></span><span></span>'
          f'<b style="color:#f1f5f9">{T(zh, f"{tot / 10:,.1f} 万小时", f"{tot:,}K h")} · ${sum(r[3] for r in cc["rows"]):.3f}M</b></div>'
          f'<p class="tcap" style="margin:8px 0 0">{T(zh, "H800 GPU 小时，按每小时 2 美元计", "H800 GPU hours at $2 an hour")}</p></div>')
    h += f'<div><p class="lm-lede" style="font-size:14px;margin:0">{esc(cc["zh_b"] if zh else cc["en_b"])}{src(C, [7, 9])}</p></div></div>'

    # ---- serving
    h += f'<div id="serve" style="scroll-margin-top:80px"></div>' + h2(T(zh, "推理与部署", "Serving"))
    h += '<div class="lm-mon">' + "".join(
        f'<div class="lm-card"><h3>{esc(m[0] if zh else m[1])}</h3><p>{esc(m[2] if zh else m[3])}{src(C, m[4])}</p></div>' for m in C["infer"]) + "</div>"
    h += f'<h3 style="color:#e2e8f0;font-size:16px;margin:22px 2px 4px">{T(zh, "API 价格（美元 / 百万 token）", "API prices (US$ per million tokens)")}</h3>'
    h += '<p class="tcap" style="margin:0 2px 6px">' + T(zh, "各家近半年发布的通用模型中，标价最高的旗舰和最便宜的一档。价格来自 OpenRouter，部分模型由第三方托管，价格可能与官方略有差异。作为对比：2023 年 3 月 GPT-4 刚推出时，输入 30 美元、输出 60 美元。",
                                                         "From each lab's general-purpose models of the last six months, the top-priced flagship and the cheapest tier. Prices from OpenRouter; some models are hosted by third parties and can differ slightly from the lab's own. For comparison, GPT-4 launched in March 2023 at $30 input and $60 output.") + src(C, [5, 21]) + "</p>"
    h += '<div class="lm-tb"><table><thead><tr>' + "".join(f"<th>{x}</th>" for x in (
        T(zh, "公司", "Lab"), T(zh, "旗舰", "Flagship"), T(zh, "输入", "Input"), T(zh, "输出", "Output"),
        T(zh, "最便宜一档", "Cheapest tier"), T(zh, "输入", "Input"), T(zh, "输出", "Output"))) + "</tr></thead><tbody>"
    pf = lambda v: f"{v:,.2f}" if v >= .995 else f"{v:.3f}".rstrip("0")
    for r in sorted(D["prices"], key=lambda r: -r["top"]["out"]):
        t, lo = r["top"], r["low"]
        if lo and lo["out"] > t["out"] * .5:
            lo = None
        h += (f'<tr><td class="lm-nw"><b>{esc(r["lab_zh"] if zh else r["lab"])}</b></td>'
              f'<td>{esc(t["name"])}{"<span class=\"lm-tag o\">" + T(zh, "开放权重", "open") + "</span>" if t["open"] else ""}<small>{t["date"]}</small></td>'
              f'<td class="m">${pf(t["in"])}</td><td class="m">${pf(t["out"])}</td>'
              + (f'<td>{esc(lo["name"])}{"<span class=\"lm-tag o\">" + T(zh, "开放权重", "open") + "</span>" if lo["open"] else ""}</td><td class="m">${pf(lo["in"])}</td><td class="m">${pf(lo["out"])}</td>'
                 if lo else '<td class="mut">—</td><td></td><td></td>') + "</tr>")
    h += "</tbody></table></div>"

    # ---- sources
    h += h2(T(zh, "数据来源", "Sources"))
    h += '<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in C["sources"]) + "</ul>"
    h += ('<p class="tdisc">' + T(zh, "模型的训练算力、参数、数据量和成本大多由 Epoch AI 根据公开信息估算，闭源模型的数字置信度较低，表中和悬停提示里注明了 Epoch 的置信等级。成本按 2023 年美元计，只含最终一次训练的算力。本页仅供研究参考，不构成投资建议。",
                                  "Training compute, parameters, data and cost are mostly Epoch AI's estimates from public information; figures for closed models carry less confidence, and Epoch's confidence level is shown. Costs are in 2023 dollars and cover only the compute of the final run. For research only; not investment advice.") + "</p></div>")
    h += seo.related(h, lang)
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
                           "url": "https://zxcapitalgroup.com" + path, "dateModified": datetime.date.today().isoformat(),
                           "author": {"@type": "Organization", "name": "ZX Capital"}})
    g.page(path.lstrip("/") + "index.html", zx_ui.reskin(zx_read.report(h, lang, chart=r'<div class="lm-ch">', kpis="lm-kpi", light=(1,)), lang, path, path.replace("/zh/", "/"), css=zx_read.CSS, js=zx_read.JS))
    return path


def main():
    g.OUT = ROOT
    C = json.load(open(os.path.join(ROOT, "content", "llm_dev.json"), encoding="utf-8"))
    D = json.load(open(os.path.join(ROOT, "data", "llm_dev.json"), encoding="utf-8"))
    print("wrote", *[page(lang, C, D) for lang in ("en", "zh")])


if __name__ == "__main__":
    main()
