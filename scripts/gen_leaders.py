# -*- coding: utf-8 -*-
"""Sector leaders: /us/leaders/ and one page per sector, in both languages (called by gen_us_stocks.main).

content/us_leaders.json holds the sectors, their sub-sectors, a few candidates for each and how they are ranked:
  "cap"  by the company's market value
  "rev"  by what that one business brings in a year = revenue over four quarters x the share of the named segments in
         the latest report; without named segments, the whole company's revenue.
         ["-"] = nothing sold yet, listed last. "fixed": {ticker: [dollars, zh label, en label]} for a figure kept by hand.
The first three are the leaders, so the order changes by itself. Texts on companies: content/us_companies.json.
"""
import datetime as dt
import json
import os
import re

import seo
import us_segments
import zx_ui as ui

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://zxcapitalgroup.com"
esc = ui.esc
SHORT = {"ASML": "ASML", "DIS": "Walt Disney", "LLY": "Eli Lilly", "KO": "Coca-Cola", "SPCX": "SpaceX", "META": "Meta", "DE": "John Deere", "HPE": "HPE", "AMD": "AMD", "ARM": "Arm", "GRMN": "Garmin"}
RANK = ("龙一", "龙二", "龙三")


def rank(info, seg, st):
    """The sectors with each sub-sector's candidates in order: [{t, v, own (share of company revenue), yoy, fix}]."""
    L = json.load(open(os.path.join(ROOT, "content", "us_leaders.json"), encoding="utf-8"))
    kept = us_segments.load().setdefault("share", {})
    for sec in L:
        for s in sec["subs"]:
            out = []
            for t, raws in s["pool"]:
                inf = info.get(t) or {}
                if t not in st or not inf.get("marketCap"):
                    print(f"  leaders: no data for {t} in {s['id']}")
                    continue
                r = dict(t=t, v=inf["marketCap"], own=None, yoy=None, fix=None)
                if s["by"] == "rev":
                    fix = s.get("fixed", {}).get(t)
                    rev = inf.get("totalRevenue") or 0
                    if fix:
                        r.update(v=fix[0], own=fix[0] / rev if rev else None, fix=fix[1:])
                    elif raws == ["-"]:
                        r.update(v=0)
                    elif raws:
                        o = seg.get(t)
                        f = us_segments.share(o, raws) if o else None
                        if f is None:          # the company renamed its divisions: last known share, until the file is corrected
                            f = kept.get(f"{t}:{s['id']}")
                            print(f"::warning::leaders: {t} no longer reports {'+'.join(raws)}")
                            if f is None:
                                continue
                        else:
                            kept[f"{t}:{s['id']}"] = round(f, 5)
                            a = [x for x in o["seg"] if x[0] in raws]
                            p = sum(x[2] or 0 for x in a)
                            whole = all(x[2] or x[1] < .05 * sum(y[1] for y in a) for x in a)     # every part existed a year ago
                            r["yoy"] = (sum(x[1] for x in a) / p - 1) * 100 if p > 0 and whole else None
                        r.update(v=rev * f, own=f)
                    else:
                        o = seg.get(t) or {}
                        r.update(v=rev, yoy=(o["tot"] / o["ptot"] - 1) * 100 if o.get("ptot") and o["ptot"] > 0 else None)
                out.append(r)
            s["r"] = sorted(out, key=lambda x: -x["v"])
        sec["subs"] = [s for s in sec["subs"] if len(s["r"]) >= 3]
    us_segments.save()
    return L


def places(L, t):
    """Where a stock is among the first three: [(sector id, sub-sector id, its names, 0..2)]."""
    return [(sec["id"], s["id"], s["n"], i) for sec in L for s in sec["subs"] for i, r in enumerate(s["r"][:3]) if r["t"] == t]


def mv(v, d=1):
    return "—" if v is None else f"{v:+.{d}f}%".replace("-", "−")


def sp(s):
    """A space between Chinese and Latin letters, as the site sets them."""
    return re.sub(r"(?<=[\u4e00-\u9fff])(?=[A-Za-z0-9])|(?<=[A-Za-z0-9])(?=[\u4e00-\u9fff])", " ", s)


def lead_line(s, nm, zh):
    """One sentence on how far ahead the first is."""
    a, b = s["r"][0], s["r"][1]
    x = a["v"] / b["v"] if b["v"] else None
    what = ("市值", "market value") if s["by"] == "cap" else ("这块业务的收入", "revenue from this business")
    if x is None:
        return ""
    if zh:
        return sp(f"龙一{nm(a['t'])}，{what[0]}" + (f"是龙二{nm(b['t'])}的 {x:.1f} 倍。" if x >= 1.15 else f"和龙二{nm(b['t'])}很接近，只多 {max(1, (x - 1) * 100):.0f}%。"))
    return f"{nm(a['t'])} leads: its {what[1]} is " + (f"{x:.1f} times that of {nm(b['t'])}, the runner-up." if x >= 1.15 else f"only {max(1, (x - 1) * 100):.0f}% above {nm(b['t'])}, the runner-up.")


def write(L, info, seg, st, names, what, asof, us):
    ui.g.OUT = ROOT
    for lang in ("en", "zh"):
        overview(lang, L, info, st, names, what, asof, us)
        for sec in L:
            sector(lang, L, sec, info, st, names, what, asof, us)


def _kit(lang, names, st):
    zh = lang == "zh"
    show = {"GOLD": "B"}
    strip = lambda s: re.sub(r",? (Inc\.?|Corp\.?|Corporation|plc|N\.V\.)$| \(The\)$|-[AB]$", "", re.sub(r" \(Class [ABC]\)", "", s))  # noqa: E731
    return zh, (lambda a, b: a if zh else b), "/zh" if zh else "", lambda t: not zh and SHORT.get(t) or strip(names[t][0 if zh else 1]), lambda t: show.get(t, t)


def markets(on, zh):
    """The switch between the three markets; the other two are written by leaders_cn.py."""
    p = "/zh" if zh else ""
    sw = (("us", "美股" if zh else "US", f"{p}/us/leaders/"), ("a", "A股" if zh else "A-shares (Chinese)", "/zh/a-share/leaders/"), ("hk", "港股" if zh else "Hong Kong", f"{p}/hk/leaders/"))
    return f'<nav class="mks" aria-label="{"市场" if zh else "Markets"}">' + "".join(f'<a href="{u}"{" aria-current=page" if k == on else ""}>{n}</a>' for k, n, u in sw) + "</nav>"


def chips(L, p, k, on=None):
    return (markets("us", k == 0) + '<nav class="sc" aria-label="' + ("板块" if k == 0 else "Sectors") + '">'
            + "".join(f'<a href="{p}/us/leaders/{x["id"]}.html"{" aria-current=page" if x["id"] == on else ""}>{esc(x["n"][k])}</a>' for x in L) + "</nav>")


def on(asof, zh):
    """The session the day's move belongs to: "today" is wrong at weekends, and from the next opening on."""
    m, d = int(asof[5:7]), int(asof[8:10])
    return f"{m} 月 {d} 日" if zh else "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[m - 1] + f" {d}"


def overview(lang, L, info, st, names, what, asof, us):
    zh, T, p, nm, sh = _kit(lang, names, st)
    k = 0 if zh else 1
    n = sum(len(s["subs"]) for s in L)
    path = f"{p}/us/leaders/"
    top = {}
    for sec in L:
        for s in sec["subs"]:
            top.setdefault(s["r"][0]["t"], []).append(s["n"][k])
    multi = sorted(((t, v) for t, v in top.items() if len(v) >= 2), key=lambda x: (-len(x[1]), -(info[x[0]].get("marketCap") or 0)))
    avg = sorted(((sum(st[r["t"]]["chg"] for r in s["r"][:3]) / 3, s, sec) for sec in L for s in sec["subs"]), key=lambda x: -x[0])
    title = T(f"美股板块龙头：{len(L)} 个板块、{n} 个子板块的龙一、龙二、龙三 | 珍兴资本", f"US sector leaders: the top three stocks in {n} industries | ZX Capital")
    desc = T(f"美股 {len(L)} 个板块、{n} 个子板块，每个选出龙一、龙二、龙三：" + "，".join(f"{s['n'][0]}是{'、'.join(nm(r['t']) for r in s['r'][:3])}" for s in L[0]["subs"][:3]) + "。附公司介绍、优势和风险，排名随市值和财报自动更新。",
             f"The first, second and third stock in {n} US industries: " + "; ".join(f"{s['n'][1]}: {', '.join(nm(r['t']) for r in s['r'][:3])}" for s in L[0]["subs"][:3]) + ". With what each does, its strengths and risks.")
    b = (f'<main class="ldr"><header class="lh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T("美股", "US")}</a> <span>/</span> <span>{T("板块龙头", "Leaders")}</span></div>'
         f'<h1>{T("板块龙头", "Sector leaders")}</h1><p class="sub">' + T(f"{len(L)} 个板块、{n} 个子板块，每个选出龙一、龙二、龙三。多数按市值排，芯片、云这些一家公司做很多生意的，只按这块业务的年收入排。",
                                                                              f"{len(L)} sectors, {n} industries, three leaders each. Most are ranked by market value; where companies do many things, only the revenue from that business counts.") + "</p>"
         + chips(L, p, k) + "</header>"
         f'<section class="map" id="map"><div class="hd"><h2>{T("谁是龙头", "Who leads")}</h2><div class="sg" id="per"><button type="button" class="on" data-v="0">{on(asof, zh)}</button><button type="button" data-v="1">{T("今年以来", "This year")}</button><button type="button" data-v="2">{T("近一年", "1 year")}</button></div></div><p class="sub" id="say"></p>')
    for sec in L:
        b += f'<div class="sr" id="{sec["id"]}"><h3><a href="{p}/us/leaders/{sec["id"]}.html">{esc(sec["n"][k])}</a></h3><div class="lt">'
        for s in sec["subs"]:
            b += f'<a class="s" href="{p}/us/leaders/{sec["id"]}.html#{s["id"]}">{esc(s["n"][k])}</a>'
            for r in s["r"][:3]:
                t = r["t"]
                b += f'<a class="c" href="{p}/stock/{t}.html" data-t="{t}"><b>{esc(nm(t))}</b><span class="n">{mv(st[t]["chg"])}</span></a>'
        b += "</div></div>"
    b += f'<p class="nt">{T(f"{asof} 收盘，每个交易日更新。颜色是涨跌。仅供研究参考，不构成投资建议。", f"As of the {asof} close, updated every trading day. Colours show price moves. For research, not investment advice.")}</p></section>'
    if multi:
        m = "".join(f'<li><a href="{p}/stock/{t}.html"><b>{esc(nm(t))}</b><span class="n">{sh(t)}</span></a><i>{T(f"{len(v)} 个第一", f"first in {len(v)}")}</i><p>{esc(T("、", ", ").join(v))}</p></li>' for t, v in multi)
        b += f'<section class="light mu"><h2>{T("一家公司，几个第一", "First in more than one")}</h2><ul>{m}</ul></section>'
    qa = [(T("什么是龙一、龙二、龙三？", "How are the three leaders chosen?"),
           T("同一门生意里规模排前三的公司。多数子板块按市值排；像云计算、AI 芯片、广告这种大公司的一块业务，只比这块业务的年收入，这样亚马逊排第一靠的是 AWS，不是卖货。",
             "They are the three largest in one line of business. Most are ranked by market value; for businesses inside larger companies, such as cloud, AI chips or ads, only that business's annual revenue counts.")),
          (T("排名多久变一次？", "How often does the order change?"), T("市值每个交易日更新，业务收入在公司发新财报后更新，名次跟着自动调整。", "Market values update every trading day and business revenue after each new report, and the order follows.")),
          (T("为什么没有三星、台湾和大陆的一些龙头？", "Why are some global leaders missing?"), T("这里只收在美国主要交易所上市的股票。三星、腾讯、比亚迪、宁德时代没有在美股主板上市，所以不参加排名。", "Only shares listed on the main US exchanges are included, so Samsung, Tencent, BYD and CATL are not ranked.")),
          (T("龙头就值得买吗？", "Is a leader a good buy?"), T("不一定。龙头说明生意做得大，不说明股价便宜。每只股票的估值历史、业绩和风险在它自己的页面里。", "Not necessarily. Size says nothing about price. Each stock's valuation history, results and risks are on its own page."))]
    b += f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in qa) + "</div></section></main>"
    D = dict(asof=asof, sec=[[x["n"][k], [[s["n"][k], [r["t"] for r in s["r"][:3]]] for s in x["subs"]]] for x in L],
             s={t: [nm(t), sh(t), *[None if st[t][f] is None else round(st[t][f], 1) for f in ("chg", "rytd", "r1y")]] for t in {r["t"] for x in L for s in x["subs"] for r in s["r"][:3]}})
    ld = seo.ld({"@type": "CollectionPage", "name": title, "description": desc, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("美股", "US"), f"{p}/us/"), (T("板块龙头", "Sector leaders"), path)], qa, asof)
    ui.page(lang, title, desc, path, b, "leaders", D, current="/us/", ld=ld)


def sector(lang, L, sec, info, st, names, what, asof, us):
    zh, T, p, nm, sh = _kit(lang, names, st)
    k = 0 if zh else 1
    path = f"{p}/us/leaders/{sec['id']}.html"
    N = sec["n"][k]
    first = T("；", "; ").join(f"{s['n'][k]}{T('：', ': ')}{T('、', ', ').join(nm(r['t']) for r in s['r'][:3])}" for s in sec["subs"])
    title = T(f"{sp(N + '龙头股')}：{'、'.join(s['n'][0] for s in sec['subs'][:4])}的龙一龙二龙三 | 珍兴资本", f"{N}: the leading US stocks in {', '.join(s['n'][1] for s in sec['subs'][:3])} | ZX Capital")
    desc = T(f"{sp('美股' + N + '板块龙头')}。{first}。", f"US {N} leaders. {first}.")
    b = (f'<main class="ldr one"><header class="lh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/leaders/">{T("板块龙头", "Sector leaders")}</a> <span>/</span> <span>{esc(N)}</span></div>'
         f'<h1>{esc(sp(N + "龙头") if zh else N + " leaders")}</h1><p class="sub">{esc(sec["d"][k])}</p>' + chips(L, p, k, sec["id"])
         + '<div class="toc">' + "".join(f'<a href="#{s["id"]}"><span>{esc(s["n"][k])}</span><b>{esc(nm(s["r"][0]["t"]))}</b></a>' for s in sec["subs"]) + "</div></header>")
    D = dict(asof=asof, sec=N, sub=[])
    faq = []
    for s in sec["subs"]:
        R, rev = s["r"], s["by"] == "rev"
        line = lead_line(s, nm, zh)
        how = T("按这块业务的年收入排", "Ranked by annual revenue from this business") if rev else T("按市值排", "Ranked by market value")
        b += (f'<section class="sb" id="{s["id"]}"><div class="hd"><div><h2>{esc(s["n"][k])}</h2></div></div>'
              f'<div class="in"><p>{esc(s["d"][k])}</p><p><b>{T("看什么", "What to watch")}</b>{esc(s["w"][k])}</p></div><div class="pd">')
        for i, r in enumerate(R[:3]):
            t = r["t"]
            w, inf = what.get(t) or ["", ""], info[t]
            if rev:
                big = (f'<b class="n">{us.money(r["v"], zh)}</b><small>' + (esc(r["fix"][k]) if r["fix"] else T("这块业务一年的收入", "a year from this business") if r["own"] else T("一年的收入", "revenue a year")) + "</small>") if r["v"] else f'<b>{T("还在临床", "In trials")}</b><small>{T("减肥药尚未上市", "no obesity drug on sale yet")}</small>'
                extra = [T(f"占公司收入 {r['own'] * 100:.0f}%", f"{r['own'] * 100:.0f}% of the company") if r["own"] and r["own"] < .995 else "",
                         T(f"最新一期同比 {stock_growth(r['yoy'], zh)}", f"{stock_growth(r['yoy'], zh)} on the year") if r["yoy"] is not None else ""]
            else:
                big = f'<b class="n">{us.money(r["v"], zh)}</b><small>{T("市值", "market value")}</small>'
                extra = []
            extra = "".join(f"<span>{x}</span>" for x in extra if x)
            pe = inf.get("trailingPE")
            b += (f'<article class="k{i}"><div class="rk">{T(RANK[i], f"No. {i + 1}")}</div><h3><a href="{p}/stock/{t}.html">{esc(nm(t))}<span class="n">{sh(t)}</span></a></h3><p class="wt">{esc(w[k])}</p>'
                  f'<div class="bg">{big}{f"<p>{extra}</p>" if extra else ""}</div>'
                  + (f'<dl><dt>{T("优势", "Strength")}</dt><dd>{esc(w[2 + k])}</dd><dt>{T("风险", "Risk")}</dt><dd>{esc(w[4 + k])}</dd></dl>' if len(w) == 6 else "")
                  + f'<div class="ft n"><span><small>{T("股价", "Price")}</small>${st[t]["price"]:,.2f}</span><span><small>{on(asof, zh)}</small><i class="{us.cls(st[t]["chg"])}">{mv(st[t]["chg"])}</i></span>'
                  f'<span><small>{T("近一年", "1 year")}</small><i class="{us.cls(st[t]["r1y"])}">{mv(st[t]["r1y"], 0)}</i></span><span><small>{T("市盈率", "P/E")}</small>{f"{pe:.0f}" if pe and 0 < pe < 1000 else T("亏损", "Loss") if not pe else "—"}</span></div></article>')
        b += '</div>'
        mx = R[0]["v"]
        bars = "".join(f'<div><span>{f"<em>{i + 1}</em>"}<a href="{p}/stock/{r["t"]}.html">{esc(nm(r["t"]))}</a></span><u><i class="k{min(i, 3)}" style="width:{max(.6, r["v"] / mx * 100):.1f}%"></i></u><b class="n">{us.money(r["v"], zh) if r["v"] else T("暂无收入", "none yet")}</b></div>' for i, r in enumerate(R))
        b += (f'<div class="cp"><div><h4>{how}</h4><p class="ll">{esc(line)}</p><div class="br">{bars}</div></div>'
              f'<div><h4>{T("近一年回报，含分红", "One-year return with dividends")}</h4><p class="ll lgs">' + "".join(f'<span><i class="k{i}"></i>{esc(nm(r["t"]))}</span>' for i, r in enumerate(R[:3])) + f'</p><svg class="ln" id="l-{s["id"]}" role="img" aria-label="{T("近一年回报", "One-year return")}"></svg></div></div></section>')
        D["sub"].append(dict(id=s["id"], n=s["n"][k], how=how, line=line,
                             r=[[nm(r["t"]), sh(r["t"]), us.money(r["v"], zh) if r["v"] else T("还在临床", "In trials"), (what.get(r["t"]) or ["", ""])[k], None if st[r["t"]]["r1y"] is None else round(st[r["t"]]["r1y"])] for r in R[:3]],
                             y=year([r["t"] for r in R[:3]], st)))
        faq.append((T(sp(f"{s['n'][0]}的龙头股是哪几只？"), f"Which stocks lead in {s['n'][1][0].lower() + s['n'][1][1:] if not s['n'][1][:2].isupper() else s['n'][1]}?"),
                    T(f"{how}，龙一是{nm(R[0]['t'])}（{sh(R[0]['t'])}），龙二是{nm(R[1]['t'])}（{sh(R[1]['t'])}），龙三是{nm(R[2]['t'])}（{sh(R[2]['t'])}）。{line}",
                      f"{how}: {nm(R[0]['t'])} ({sh(R[0]['t'])}), {nm(R[1]['t'])} ({sh(R[1]['t'])}) and {nm(R[2]['t'])} ({sh(R[2]['t'])}). {line}")))
    i = next(i for i, x in enumerate(L) if x is sec)
    nx = L[(i + 1) % len(L)]
    b += (f'<section class="nx"><a href="{p}/us/leaders/{nx["id"]}.html"><small>{T("下一个板块", "Next sector")}</small><b>{esc(nx["n"][k])}</b><span>{esc(T("、", ", ").join(s["n"][k] for s in nx["subs"]))}</span></a>'
          f'<p class="nt">' + T(f"{asof} 收盘，每个交易日更新。业务收入按最新一期财报里的占比，乘以最近四个季度的总收入估算；外国公司按最新汇率折成美元。仅供研究参考，不构成投资建议。",
                                f"As of the {asof} close, updated every trading day. Revenue of one business is its share in the latest report applied to four quarters of revenue; foreign figures are converted at the latest rate. For research, not investment advice.") + "</p></section></main>")
    ld = seo.ld({"@type": "CollectionPage", "name": title, "description": desc[:300], "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("板块龙头", "Sector leaders"), f"{p}/us/leaders/"), (N, path)], faq, asof)
    ui.page(lang, title, desc if len(desc) < 160 else desc[:157] + "…", path, b, "leaders", D, current="/us/", ld=ld)


def stock_growth(v, zh):
    import stock_page
    return stock_page.growth(v, zh)


def year(ts, st):
    """Weekly closes with dividends over a year on common dates, as multiples of each share's first: {d: [dates], s: [[...]]}."""
    end = dt.date.fromisoformat(max(st[t]["end"] for t in ts))
    import stock_page
    days = [stock_page._minus(end, 1).isoformat()] + [(end - dt.timedelta(days=7 * i)).isoformat() for i in range(51, -1, -1)]
    out = []
    for t in ts:
        D, c = st[t]["_"][0], st[t]["_a"]
        row, j, base = [], 0, None
        for d in days:
            while j < len(D) and D[j] <= d:
                j += 1
            v = c[j - 1] if j and (dt.date.fromisoformat(d) - dt.date.fromisoformat(D[j - 1])).days < 12 else None
            base = base or v
            row.append(round(v / base, 3) if v else None)
        out.append(row)
    return dict(d=days, s=out)


def paths():
    L = json.load(open(os.path.join(ROOT, "content", "us_leaders.json"), encoding="utf-8"))
    return ["/us/leaders/"] + [f"/us/leaders/{s['id']}.html" for s in L]
