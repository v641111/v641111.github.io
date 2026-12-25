# -*- coding: utf-8 -*-
"""The Tesla section: /industry/tesla/ (overview) and its seven pages, + /zh/.

    python scripts/gen_industry_tesla.py

Reads data/tesla.json (update_tesla.py and tesla_more.py, refreshed daily) and content/tesla.json (kept by hand:
deliveries, segment figures, the CEO award, FSD markets, estimates, news; its _doc keys say what to add each quarter).
Charts are described as data here and drawn by assets/zx/plot.js; the two calculators are in assets/zx/tesla.js.
industry_loop.py runs this file, so every page of the section is written from main().
"""
import datetime as dt
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
_argv, sys.argv = sys.argv, ["gen_industry_tesla"]
import generate_site as g  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
esc = html.escape
BASE = "/industry/tesla/"
DOMAIN = "https://zxcapitalgroup.com"
# [(path, English, Chinese)]; the menu's third level has the same list (THIRD in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "robotaxi.html", "Robotaxi", "Robotaxi"), (BASE + "valuation.html", "Valuation", "估值拆解"), (BASE + "musk-pay.html", "Musk's Pay", "马斯克薪酬"),
         (BASE + "sales.html", "Sales", "销量"), (BASE + "fsd.html", "FSD", "FSD"), (BASE + "earnings.html", "Results", "财报"), (BASE + "stock.html", "Shares", "股价与大事")]


# ---------------------------------------------------------------- words and numbers
def pct(v, d=1):
    v = 0 if abs(v) < .5 / 10 ** d else v
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):,.{d}f}%"


def cls(v):
    return "up" if v > 0 else "dn" if v < 0 else ""


def day(s, zh, year=True):
    d = dt.date.fromisoformat(s)
    return (f"{d.year} 年 " if year else "") + f"{d.month} 月 {d.day} 日" if zh else f"{d:%b} {d.day}" + (f", {d.year}" if year else "")


def month(s, zh):
    y, m = map(int, s.split("-")[:2])
    return f"{y} 年 {m} 月" if zh else f"{dt.date(y, m, 1):%B %Y}"


def qn(q, zh):
    return f"{q[:4]} 年{'一二三四'[int(q[5]) - 1]}季度" if zh else f"Q{q[5]} {q[:4]}"


def big(v, zh, d=1):
    """A count, in the units a reader of that language uses."""
    if zh:
        return f"{v / 1e4:,.{d}f} 万" if v >= 1e4 else f"{v:,.0f}"
    return f"{v / 1e6:,.2f} million" if v >= 1e6 else f"{v:,.0f}"


def usd(m, zh, d=None):
    """Millions of dollars."""
    s, a = "−" if m < 0 else "", abs(m)
    if zh:
        y = a / 100
        return s + (f"{y / 1e4:.2f} 万亿" if y >= 1e4 else f"{y:,.{0 if y >= 100 else 1}f} 亿") + "美元"
    return s + (f"${a / 1e6:.2f} trillion" if a >= 1e6 else f"${a / 1e3:,.{1 if d is None else d}f} billion" if a >= 1e3 else f"${a:,.0f} million")


def jr(v):
    return None if v is None else round(v, 2)


# ---------------------------------------------------------------- figures used on more than one page
def figures(D, C):
    B, S, R, FL = D["books"], D["stock"], D["robotaxi"], D["fleet"]
    seg = {}
    for r in C["segments"]:
        seg[r[0]] = r[1:]
    for y in {k[:4] for k in seg if k.endswith("FY")}:
        if all(f"{y}Q{i}" in seg for i in (1, 2, 3)):
            seg[y + "Q4"] = [t - sum(seg[f"{y}Q{i}"][j] for i in (1, 2, 3)) for j, t in enumerate(seg[y + "FY"])]
    Q = sorted(k for k in seg if "FY" not in k)
    M = dict(B=B, S=S, R=R, FL=FL, seg=seg, sq=Q)
    M["auto"] = [sum(seg[q][:3]) for q in Q]
    M["energy"] = [seg[q][3] for q in Q]
    M["serv"] = [seg[q][4] for q in Q]
    M["g_auto"] = [sum(seg[q][:3]) - sum(seg[q][5:7]) for q in Q]
    M["g_energy"] = [seg[q][3] - seg[q][7] for q in Q]
    M["g_serv"] = [seg[q][4] - seg[q][8] for q in Q]
    # vehicle margin without credits: sales and leasing over their own cost
    M["am"] = [(seg[q][0] + seg[q][2] - seg[q][5] - seg[q][6]) / (seg[q][0] + seg[q][2]) * 100 for q in Q]
    dl = C["deliveries"]
    M["dl"], M["q"] = dl, dl[-1][0]
    M["ttm_cars"] = sum(r[1] for r in dl[-4:])
    M["cum"] = C["cum_before_2023"] + sum(r[1] for r in dl)
    M["price"], M["pday"] = S["last"][1], S["last"][0]
    M["shares"] = S["info"]["shares"]
    M["cap"] = M["price"] * M["shares"]
    M["ytd"] = S["years"][-1][1]
    n = len(B["q"])
    ttm = lambda k, e=n: sum(B[k][e - 4:e])  # noqa: E731
    M["rev"], M["ni"], M["op"] = ttm("rev"), ttm("ni"), ttm("op")
    M["fcf"] = [a - b for a, b in zip(B["ocf"], B["capex"])]
    # the CEO award's own measure, a rolling year
    nc = {r[0]: r[1:] for r in C["noncash"]}
    M["eb"] = []
    for i in range(3, n):
        qs = B["q"][i - 3:i + 1]
        if all(q in nc for q in qs):
            M["eb"].append([B["q"][i], sum(B[k][j] for k in ("ni", "int", "tax", "sbc") for j in range(i - 3, i + 1)) + sum(sum(nc[q]) for q in qs)])
    aw = C["award"]
    M["unvested"] = aw["shares"] / 1e6 + aw["unvested2018"]
    M["vcap"] = M["price"] * (M["shares"] - M["unvested"] * 1e6)
    lf = FL["fares"]["long"]["tesla"][-1]
    M["permile"] = lf[1] / FL["fares"]["miles"]["long"]
    # miles a day since Tesla's last report, by the log's own estimate
    mi = R["miles"]
    gap = (dt.date.fromisoformat(R["day"]) - dt.date.fromisoformat(mi["day"])).days
    M["mday"] = (mi["estimate"] - mi["reported"]) / gap if gap >= 3 and mi.get("estimate") else mi["pace"]
    M["taxi_rev"] = M["mday"] * 365 * M["permile"] / 1e6
    M["fsd"] = C["fsd"][-1]
    M["fsd_rev"] = M["fsd"][1] / 2 * 99 * 12
    M["sum_peers"] = sum(p[3] for p in S["peers"])
    return M


# ---------------------------------------------------------------- page parts
def tabs(cur, zh):
    p = "/zh" if zh else ""
    name = next(c if zh else e for u, e, c in PAGES if u == cur)
    bc = f'<a href="{p}/">{"首页" if zh else "Home"}</a><span>/</span><a href="{p}/industry/">{"行业研究" if zh else "Industry"}</a><span>/</span>' + (
        f'<a href="{p}{BASE}">{"特斯拉" if zh else "Tesla"}</a><span>/</span>{name}' if cur != BASE else ("特斯拉" if zh else "Tesla"))
    return (f'<div class="bar1"><div class="cr">{bc}</div><nav class="btb" aria-label="{"特斯拉板块" if zh else "Tesla section"}">'
            + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{c if zh else e}</a>' for u, e, c in PAGES) + "</nav></div>"
            "<script>(function(n){var a=n.querySelector('[aria-current]');n.scrollLeft=a.offsetLeft-n.offsetLeft-(n.clientWidth-a.offsetWidth)/2})(document.querySelector('.btb'))</script>")


def head(h1, sub, num, small):
    return f'<header class="ph"><div><h1>{h1}</h1><p class="sub">{sub}</p></div><div class="pf"><b class="n">{num}</b><small>{small}</small></div></header>'


def ctl(cid, opts, on=0):
    return f'<div class="cts"><div class="sg" data-for="{cid}">' + "".join(f'<button type="button" data-v="{v}"{" class=on" if i == on else ""}>{t}</button>' for i, (v, t) in enumerate(opts)) + "</div></div>"


def sec(title, sub="", body="", cid=None, light=False, tag="h2"):
    return (f'<section{" class=light" if light else ""}><{tag}{f" data-s={cid}" if cid else ""}>{title}</{tag}>' + (f'<p class="sub"{f" id={cid}-t" if cid else ""}>{sub}</p>' if sub else "") + body + "</section>")


def svg(cid, label, lg=False, tall=""):
    return (f'<div class="lg" id="{cid}-l"></div>' if lg else "") + f'<svg class="ch{tall}" id="{cid}" role="img" aria-label="{esc(label)}"></svg>'


def tiles(rows):
    """Figures in a row: (label, number, line under it, class)."""
    return '<div class="nw">' + "".join(f'<div><small>{a}</small><b class="{c}">{b}</b><p>{t}</p></div>' for a, b, t, c in rows) + "</div>"


def bars(rows, hd=None):
    """Named bars: (name, small line, share 0..1, figure, colour letter, figure 2)."""
    two = any(len(r) > 5 for r in rows)
    h = f'<div class="bk{" b2" if two else ""}">' + ("<div class=h>" + "".join(f"<span>{x}</span>" for x in hd) + "</div>" if hd else "")
    for r in rows:
        h += f'<div><span>{r[0]}{f"<small>{r[1]}</small>" if r[1] else ""}</span><i class="b c-{r[4]}" style="width:{max(.3, min(1, r[2]) * 100):.2f}%"></i><b>{r[3]}</b>{f"<span class=n>{r[5]}</span>" if len(r) > 5 else ""}</div>'
    return h + "</div>"


def table(hd, rows, left=1):
    return ('<div class="tw"><table class="tb"><thead><tr>' + "".join(f'<th{" class=l" if i < left else ""}>{x}</th>' for i, x in enumerate(hd)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f'<td{" class=l" if i < left else ""}>{x}</td>' for i, x in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>")


def faq(qas, zh):
    return (f'<section class="qa"><h2>{"常见问题" if zh else "Questions"}</h2><div>' + "".join(f'<details{"" if i else " open"}><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for i, (q, a) in enumerate(qas)) + "</div></section>")


def foot(note, links, zh):
    p = "/zh" if zh else ""
    return (f'<section class="ftn"><p class="nt">{note}{"仅供研究参考，不构成投资建议。" if zh else " For research only, not investment advice."}</p><p class="lk">'
            + "".join(f'<a class="go" href="{u if u.startswith("http") else p + u}">{t}</a>' for u, t in links) + "</p></section>")


def write(lang, cur, title, desc, body, ch, qas, asof, js=None, alt=None):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = p + cur
    name = next(c if zh else e for u, e, c in PAGES if u == cur)
    trail = [("首页" if zh else "Home", p + "/"), ("行业研究" if zh else "Industry", p + "/industry/"), ("特斯拉" if zh else "Tesla", p + BASE)] + ([(name, path)] if cur != BASE else [])
    ld = seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path, "isAccessibleForFree": True,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}}, trail, qas, asof)
    data = dict(ch=ch, file="zx-tesla", **(js or {}))
    if alt:
        data["alt"] = alt
    zx_ui.page(lang, title, desc if zh else desc[:300], path, f'<main class="tl">{tabs(cur, zh)}{body}</main>', "tesla", data, cur if cur == BASE else "industry", ld, extra_js=("plot.js",), css=("btabs.css", "shr.css"))
    return path


def L(q):
    return q[2:]


# ---------------------------------------------------------------- what each page says in one line; the overview and the pages share it
def says(M, C, zh):
    T = lambda a, b: a if zh else b  # noqa: E731
    R, S, FL, B = M["R"], M["S"], M["FL"], M["B"]
    ago = FL["ago30_all"]
    # today's business at 25 times its profit, plus cash less debt
    w = M["ni"] * 25 / 1e6 * 1e6 + (B["cash"][-1] + B["sti"][-1]) - S["info"].get("debt", 0) / 1e6
    M["today"] = w
    cn, eu = M["CN"], M["EU"]
    dl = M["dl"]
    yo = (dl[-1][1] / dl[-5][1] - 1) * 100
    q = B["q"][-1]
    e = S["earn"][-1]
    out = {
        "robotaxi": (f"{R['active']:,}", T("辆在运营", "cars in service"),
                     T(f"Robotaxi 有 {R['active']:,} 辆在跑，一个月前是 {ago:,} 辆，其中 {R['cybercab'] / R['active'] * 100:.0f}% 是没有方向盘的 Cybercab。",
                       f"{R['active']:,} robotaxis are in service, against {ago:,} a month ago; {R['cybercab'] / R['active'] * 100:.0f}% are Cybercabs, which have no steering wheel.")),
        "valuation": (f"{w * 1e6 / M['cap'] * 100:.0f}%", T("市值有现有利润支撑", "of the price is today's profit"),
                      T(f"市值 {usd(M['cap'] / 1e6, 1)}。按 25 倍利润算，现有业务加净现金约值 {usd(w, 1)}，其余都是对未来的预期。",
                        f"The company is priced at {usd(M['cap'] / 1e6, 0)}. At 25 times profit, today's business plus net cash is worth about {usd(w, 0)}; the rest is expectation.")),
        "musk-pay": (T("0 / 12", "0 of 12"), T("批股票已达标", "tranches earned"),
                     T(f"马斯克的薪酬方案分 12 批。第一批要求市值到 2 万亿美元，按六个月均价算现在是 {usd(S['avg6'] * M['shares'] / 1e6, 1)}。",
                       f"Musk's award comes in 12 tranches. The first needs a $2 trillion value; the six-month average is {usd(S['avg6'] * M['shares'] / 1e6, 0)}.")),
        "sales": (big(dl[-1][1], zh), T(f"辆，{qn(dl[-1][0], 1)}交付", f"delivered in {qn(dl[-1][0], 0)}"),
                  T(f"{qn(dl[-1][0], 1)}全球交付 {dl[-1][1]:,} 辆，同比 {pct(yo)}。今年前 {eu['n']} 个月欧洲 {pct(eu['g'], 0)}，中国批发 {pct(cn['g'], 0)}；美国三季度 {pct((C['us']['total'] / C['us']['prev'] - 1) * 100, 0)}。",
                    f"{dl[-1][1]:,} cars were delivered in {qn(dl[-1][0], 0)}, {pct(yo)} on the year. Europe is {pct(eu['g'], 0)} so far this year and China wholesale {pct(cn['g'], 0)}; the US fell {abs(C['us']['total'] / C['us']['prev'] - 1) * 100:.0f}% in the third quarter.")),
        "fsd": (T(f"{M['fsd'][1] * 100:.0f} 万", f"{M['fsd'][1]:.2f}M"), T("付费客户", "paying customers"),
                T(f"FSD 有 {M['fsd'][1] * 100:.0f} 万付费客户，一年增加 {(M['fsd'][1] / C['fsd'][-5][1] - 1) * 100:.0f}%。欧盟成员国委员会已投票通过，等欧盟委员会正式决定。",
                  f"FSD has {M['fsd'][1]:.2f} million paying customers, {(M['fsd'][1] / C['fsd'][-5][1] - 1) * 100:.0f}% more than a year ago. EU member states have voted in favour; the Commission's decision is next.")),
        "earnings": (f"{B['op'][-1] / B['rev'][-1] * 100:.1f}%", T("营业利润率", "operating margin"),
                     T(f"{qn(q, 1)}收入 {usd(B['rev'][-1], 1)}，净利润 {usd(B['ni'][-1], 1)}，营业利润率 {B['op'][-1] / B['rev'][-1] * 100:.1f}%。2022 年同期是 {B['op'][-17] / B['rev'][-17] * 100:.1f}%。",
                       f"Revenue was {usd(B['rev'][-1], 0)} in {qn(q, 0)} and net profit {usd(B['ni'][-1], 0)}, an operating margin of {B['op'][-1] / B['rev'][-1] * 100:.1f}%, against {B['op'][-17] / B['rev'][-17] * 100:.1f}% in the same quarter of 2022.")),
        "stock": (f"${M['price']:,.2f}", T(f"今年 {pct(M['ytd'])}", f"{pct(M['ytd'])} this year"),
                  T(f"{day(M['pday'], 1, False)}收盘 {M['price']:.2f} 美元，比历史最高收盘价低 {(1 - M['price'] / S['top'][1]) * 100:.0f}%。最近一次财报后一天{'涨' if e[2] > 0 else '跌'}了 {abs(e[2]):.1f}%。",
                    f"The shares closed at ${M['price']:.2f} on {day(M['pday'], 0, False)}, {(1 - M['price'] / S['top'][1]) * 100:.0f}% below their record close. They {'rose' if e[2] > 0 else 'fell'} {abs(e[2]):.1f}% the day after the last results.")),
    }
    return out


# ---------------------------------------------------------------- overview
def overview(lang, M, C, cr):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    S, B, R = M["S"], M["B"], M["R"]
    W = says(M, C, zh)
    H = (f'<header class="hero"><img src="/assets/industry/cybercab.jpg" alt="{T("特斯拉 Cybercab", "Tesla Cybercab")}" fetchpriority="high"><div><h1>{T("特斯拉", "Tesla")}</h1>'
         f'<p class="sub">{T(f"车卖得慢了，利润薄了，股价却还在高位。市场买的是 Robotaxi、FSD 和机器人。这里用每天更新的数据，看这些预期兑现到了哪一步。", "Margins are thin and car sales have slowed, yet the shares stay high. Investors are paying for robotaxis, self-driving and robots. These pages track, with figures updated daily, how much of that has arrived.")}</p>'
         f'<p class="hn"><b class="n">${M["price"]:,.2f}</b><span class="n {cls(M["ytd"])}">{T("今年 ", "")}{pct(M["ytd"])}{T("", " this year")}</span><span>{T("市值 ", "Worth ")}{usd(M["cap"] / 1e6, zh)}</span></p></div>'
         f'<a class="crd" href="{cr["page"]}" target="_blank" rel="noopener">{T("照片", "Photo")}: {esc(cr["artist"])}, {esc(cr["license"])}</a></header>')
    ent = ""
    for u, e, c in PAGES[1:]:
        k = u.split("/")[-1][:-5]
        n, s, t = W[k]
        ent += f'<a href="{p}{u}"><h3>{c if zh else e}</h3><p>{t}</p><span><b class="n">{n}</b><small>{s}</small></span></a>'
    H += f'<section class="es"><h2>{T("先看结论", "The short version")}</h2><div class="ent">{ent}</div></section>'

    rev = M["rev"]
    a, e_, s_ = (sum(M[k][-4:]) for k in ("auto", "energy", "serv"))
    ga, ge, gs = (sum(M[k][-4:]) for k in ("g_auto", "g_energy", "g_serv"))
    tot, gt = a + e_ + s_, ga + ge + gs
    tx = M["taxi_rev"]
    names = [T("汽车", "Cars"), T("储能和太阳能", "Energy"), T("服务和其他", "Services")]
    H += sec(T(f"今天的钱从哪来：{a / tot * 100:.0f}% 还是卖车", f"Where the money comes from: still {a / tot * 100:.0f}% cars"),
             T(f"过去四个季度收入 {usd(rev, 1)}，毛利 {usd(gt, 1)}。储能只占收入的 {e_ / tot * 100:.0f}%，却贡献了 {ge / gt * 100:.0f}% 的毛利。",
               f"Four quarters brought {usd(rev, 0)} of revenue and {usd(gt, 0)} of gross profit. Energy is {e_ / tot * 100:.0f}% of revenue but {ge / gt * 100:.0f}% of gross profit."),
             bars([(n, T(f"占毛利 {y / gt * 100:.0f}%", f"{y / gt * 100:.0f}% of gross profit"), x / max(a, 1), usd(x, zh), k) for n, x, y, k in zip(names, (a, e_, s_), (ga, ge, gs), "vas")]
                  + [(T("Robotaxi 车费（估算上限）", "Robotaxi fares (upper estimate)"), T(f"每天约 {big(M['mday'], 1, 0)}英里，每英里 {M['permile']:.2f} 美元，假设全程载客", f"about {M['mday']:,.0f} miles a day at ${M['permile']:.2f}, as if never empty"), tx / a, usd(tx, zh), "p")])
             + f'<p class="nt">{T(f"就算每一英里都载着付费乘客，Robotaxi 一年的车费也只有约 {usd(tx, 1)}，是总收入的 {tx / rev * 100:.1f}%。", f"Even if every mile carried a paying rider, a year of robotaxi fares would be about {usd(tx, 0)}, or {tx / rev * 100:.1f}% of revenue.")}</p>', "mix", True)

    st = [r[2] for r in M["dl"][-4:]]
    H += sec(T("另外两块业务", "Two more businesses"), "", '<div class="tw2"><div><h3>' + T("储能：已经在赚钱", "Energy: already profitable") + "</h3><p>"
             + T(f"过去四个季度部署 {sum(st):.1f} GWh，收入 {usd(e_, 1)}，毛利率 {ge / e_ * 100:.0f}%，比卖车高得多。休斯敦的 Megapack 工厂三季度投产。大客户里有 SpaceX，今年前九个月买了 6.26 亿美元的产品。",
                 f"{sum(st):.1f} GWh went in over four quarters, for {usd(e_, 0)} of revenue at a {ge / e_ * 100:.0f}% gross margin, well above cars. The Houston Megapack plant started in the third quarter. SpaceX was a customer, buying $626 million of it in nine months.")
             + f'</p></div><div><h3>{T("Optimus 机器人：还没有销量", "Optimus: nothing sold yet")}</h3><p>'
             + T("特斯拉说弗里蒙特的第一条生产线已经开始生产，设计年产 100 万台。产量没有公布，第三代也没有正式亮相，对外交付据报道要到 2027 年底。马斯克的薪酬方案里有一项目标是交付 100 万台，目前从零算起。",
                 "Tesla says production has begun on a first line in Fremont designed for a million a year. It has given no output figures, the third version has not been formally shown, and outside deliveries are reported for late 2027. One of the goals in Musk's award is a million delivered, starting from zero.") + "</p></div></div>")

    nx = C.get("next") or {}
    up = []
    if nx and nx["q"] not in [r[0] for r in M["dl"]]:
        up.append((nx["due"], T(f"{qn(nx['q'], 1)}交付量，机构预估 {min(x[1] for x in nx['est']) / 1e4:.1f} 万到 {max(x[1] for x in nx['est']) / 1e4:.1f} 万辆", f"{qn(nx['q'], 0)} deliveries; estimates run from {min(x[1] for x in nx['est']):,} to {max(x[1] for x in nx['est']):,}")))
    im = S.get("implied") or {}
    if im.get("earn", "") > M["pday"]:
        up.append((im["earn"], T(f"下一次财报，期权价格显示到 {day(im['exp'], 1, False)}的波动约 {im['move']:.0f}%", f"next results; options price in a move of about {im['move']:.0f}% by {day(im['exp'], 0, False)}")))
    H += '<section class="light"><div class="tw2"><div><h2>' + T("最近发生的事", "What just happened") + '</h2><ul class="nws">' + "".join(
        f'<li><time>{n["date"]}</time><p>{esc(n["zh"] if zh else n["en"])} <a href="{n["url"]}" target="_blank" rel="noopener">{esc(n["src"])}</a></p></li>' for n in C["news"][:7]) + "</ul></div>"
    H += "<div><h2>" + T("接下来看什么", "What comes next") + '</h2><ul class="nws">' + "".join(f"<li><time>{d}</time><p>{t}</p></li>" for d, t in up) + (
        f'<li><time>2027-01</time><p>{T("欧盟委员会对特斯拉辅助驾驶作出正式决定（计划时间）", "European Commission decision on Tesla’s assisted driving (planned)")}</p></li>'
        f'<li><time>2027</time><p>{T("Robotaxi 扩到拉斯维加斯和凤凰城，日期没有公布", "Robotaxi in Las Vegas and Phoenix, no dates given")}</p></li>') + "</ul></div></div></section>"
    f = M["fsd"]
    qas = [(T("特斯拉现在有多少辆 Robotaxi？", "How many robotaxis does Tesla have?"), T(f"截至 {day(R['day'], 1)}，社区按车牌记录到 {R['active']:,} 辆在运营，其中 Cybercab {R['cybercab']:,} 辆、Model Y {R['modelY']:,} 辆，分布在得州和佛州的 {len(R['cities'])} 个城市。这是 The Robotaxi Log 的统计，不是特斯拉官方数字。",
                                                                                                             f"The Robotaxi Log, a community record by licence plate, counted {R['active']:,} in service on {day(R['day'], 0)}: {R['cybercab']:,} Cybercabs and {R['modelY']:,} Model Ys in {len(R['cities'])} cities in Texas and Florida. It is not an official Tesla figure.")),
           (T("特斯拉靠什么赚钱？", "How does Tesla make money?"), T(f"过去四个季度，汽车占收入的 {a / tot * 100:.0f}%，服务和其他占 {s_ / tot * 100:.0f}%，储能占 {e_ / tot * 100:.0f}%。储能的毛利率约 {ge / e_ * 100:.0f}%，是三块里最高的。",
                                                                                           f"Over four quarters cars were {a / tot * 100:.0f}% of revenue, services {s_ / tot * 100:.0f}% and energy {e_ / tot * 100:.0f}%. Energy had the highest gross margin, about {ge / e_ * 100:.0f}%.")),
           (T("特斯拉的市值为什么这么高？", "Why is Tesla worth so much?"), W["valuation"][2]),
           (T("FSD 有多少付费用户？", "How many people pay for FSD?"), T(f"特斯拉公布 {qn(f[0], 1)}有 {f[1] * 100:.0f} 万名有效客户，包括买断和订阅，约一半是月度订阅。", f"Tesla reported {f[1]:.2f} million active customers in {qn(f[0], 0)}, purchases and subscriptions together; about half pay monthly.")),
           (T("特斯拉下一次财报是什么时候？", "When are Tesla's next results?"), T(f"预计 {day(im['earn'], 1)}美股收盘后。" if im else "日期还没有公布。", f"Expected after the close on {day(im['earn'], 0)}." if im else "No date has been set."))]
    H += faq(qas, zh)
    H += foot(T(f"股价截至 {day(M['pday'], 1)}，车队数据截至 {day(R['day'], 1)}，财务数据截至 {qn(M['sq'][-1], 1)}。来源：特斯拉提交给美国证监会的文件、The Robotaxi Log（robotaxilog.com，Abhimanyu Yadav）、乘联会、欧洲汽车制造商协会、雅虎财经。",
                f"Share price to {day(M['pday'], 0)}, fleet to {day(R['day'], 0)}, accounts to {qn(M['sq'][-1], 0)}. Sources: Tesla's SEC filings, The Robotaxi Log (robotaxilog.com, Abhimanyu Yadav), CPCA, ACEA, Yahoo Finance."),
              [("/stock/TSLA.html", T("TSLA 个股页", "TSLA stock page")), ("/industry/", T("其他行业", "Other industries"))], zh)
    ch = {"mix": dict(t="rows", sub=T("过去四个季度的收入", "Revenue over four quarters"), r=[dict(n=n, v=x / a, t=usd(x, zh), c=k) for n, x, k in zip(names + [T("Robotaxi 车费上限", "Robotaxi fares, at most")], (a, e_, s_, tx), "vasp")], o=dict(val=130, lab=200))}
    return write(lang, BASE, T("特斯拉数据总览：Robotaxi、FSD、销量、财报、估值和马斯克薪酬 | 珍兴资本", "Tesla in numbers: robotaxis, FSD, sales, results, valuation and Musk's pay | ZX Capital"),
                 T(f"特斯拉七个看点一页看完：Robotaxi {R['active']:,} 辆在运营，FSD 付费客户 {f[1] * 100:.0f} 万，{qn(M['q'], 1)}交付 {M['dl'][-1][1] / 1e4:.1f} 万辆，市值 {usd(M['cap'] / 1e6, 1)}。每天更新。",
                   f"Tesla on one page: {R['active']:,} robotaxis in service, {f[1]:.2f} million paying FSD customers, {M['dl'][-1][1]:,} cars delivered in {qn(M['q'], 0)}, a {usd(M['cap'] / 1e6, 0)} valuation. Updated daily."), H, ch, qas, M["pday"])


# ---------------------------------------------------------------- robotaxi
CITY = {"Austin": "奥斯汀", "Dallas": "达拉斯", "Houston": "休斯敦", "Miami": "迈阿密", "San Antonio": "圣安东尼奥", "Jacksonville": "杰克逊维尔", "Orlando": "奥兰多", "Tampa": "坦帕", "Fort Worth": "沃思堡", "Phoenix": "凤凰城", "Las Vegas": "拉斯维加斯"}
HIT = {"Other Fixed Object": ("固定物体", "Fixed object"), "SUV": ("SUV", "SUV"), "Pickup Truck": ("皮卡", "Pickup"), "Passenger Car": ("轿车", "Car"), "Heavy Truck": ("重型卡车", "Heavy truck"), "Pole / Tree": ("电线杆或树", "Pole or tree"), "Bus": ("公交车", "Bus"), "Animal": ("动物", "Animal"),
       "Non-Motorist: Cyclist": ("骑车人", "Cyclist"), "Non-Motorist: Pedestrian": ("行人", "Pedestrian")}
DOING = {"Stopped": ("停着", "Stopped"), "Proceeding Straight": ("直行", "Going straight"), "Making Left Turn": ("左转", "Turning left"), "Making Right Turn": ("右转", "Turning right"), "Backing": ("倒车", "Reversing"), "Parked": ("停车位上", "Parked")}


def robotaxi(lang, M, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    R, FL, X = M["R"], M["FL"], M["X"]
    s = R["series"]
    ago = FL["ago30_all"]
    act, cy = R["active"], R["cybercab"]
    H = head("Robotaxi", T(f"特斯拉有 <b>{act:,}</b> 辆 Robotaxi 在运营，一个月前是 {ago:,} 辆。新增的几乎都是 Cybercab，现在占车队的 <b>{cy / act * 100:.0f}%</b>。", f"Tesla has <b>{act:,}</b> robotaxis in service, against {ago:,} a month ago. Almost all the new ones are Cybercabs, now <b>{cy / act * 100:.0f}%</b> of the fleet."),
             f"{act:,}", T(f"辆在运营，{day(R['day'], 1, False)}", f"cars in service, {day(R['day'], 0, False)}"))
    mi = R["miles"]
    ch = {}
    a, c = s["active"], s["cybercab"]
    first = next(i for i, v in enumerate(c) if v)
    ch["fleet"] = dict(t="line", x=s["days"], s=[dict(n="Cybercab", c="a", y=[None if i < first else v for i, v in enumerate(c)], w=2.6), dict(n="Model Y", c="s", y=[v - w for v, w in zip(a, c)], w=2.6)], f="n", lo=0, rg=183,
                       num=[f"{act:,}", T("辆", "cars"), day(R["day"], zh)], sub=T("每天在运营的车，按车牌记录", "Cars in service each day, counted by licence plate"))
    H += (f'<section class="tp">{ctl("fleet", [("r183", T("近半年", "6 months")), ("r999", T("2025 年 6 月以来", "Since June 2025"))])}<h2 data-s="fleet">{T("车队每天有多少辆", "The fleet, day by day")}</h2>' + svg("fleet", T("车队规模", "Fleet size"), True, " tall")
          + tiles([(T("登记在册", "Registered"), f"{R['registry']['total']:,}", T("得州和佛州允许上路的车，比在运营的多", "cleared for the road in Texas and Florida, more than are running"), ""),
                   (T("累计里程", "Miles so far"), big(mi["estimate"], zh, 0) if zh else f"{mi['estimate'] / 1e6:.1f}M", T(f"英里，按特斯拉 {day(mi['day'], 1, False)}公布的 {mi['reported'] / 1e4:,.0f} 万推算", f"estimated from the {mi['reported'] / 1e6:.2f}M Tesla gave on {day(mi['day'], 0, False)}"), ""),
                   (T("本周新增", "New this week"), f"{R['newThisWeek']:,}", T("辆第一次被记录到", "cars seen for the first time"), ""),
                   (T("已退出", "Retired"), f"{R['retired']:,}", T(f"辆不再运营，累计见过 {R['everSpotted']:,} 辆", f"no longer running, of {R['everSpotted']:,} ever seen"), "")]) + "</section>")

    wk = FL["weeks"][-26:]
    lab = [f"{int(w[5:7])}/{int(w[8:])}" for w in wk]
    lastw = FL["new_y"][-2] + FL["new_c"][-2]
    m4 = sum(FL["new_y"][-5:-1]) + sum(FL["new_c"][-5:-1])
    ch["new"] = dict(t="cols", l=lab, s=[dict(n="Cybercab", c="a", y=FL["new_c"][-26:]), dict(n="Model Y", c="s", y=FL["new_y"][-26:])], stack=1, f="n", hot=25,
                     sub=T("每周第一次被记录到的车，最后一周还没过完", "Cars seen for the first time each week; the last week is not over"), num=[f"{m4:,}", T("辆", "cars"), T("最近四个完整星期", "last four full weeks")])
    H += sec(T(f"每周新增：最近四周加了 {m4:,} 辆", f"New cars a week: {m4:,} in the last four"), T(f"上周新增 {lastw} 辆。横轴是每周一的日期，最后一根还没过完。照最近四周的速度，要到 100 万辆还得 {(1e6 - act) / (m4 / 4) / 52:.0f} 年，所以关键看产能能不能再放大。",
             f"Last week added {lastw}. Dates are Mondays and the last bar is unfinished. At the pace of these four weeks a million cars would take {(1e6 - act) / (m4 / 4) / 52:.0f} years, so what matters is whether production steps up."), svg("new", T("每周新增", "New a week"), True), "new", True)

    mx = R["cities"][0][2]
    rows, sh = [], []
    for n, st, tot, cb, _y in R["cities"]:
        d = tot - FL["ago30"].get(n, 0)
        f0 = FL["first"].get(n)
        nm = CITY.get(n, n) if zh else n
        rows.append((nm, T(f"{st}，{month(f0, 1) if f0 else ''}起", f"{st}, from {dt.date.fromisoformat(f0):%b %Y}" if f0 else st), tot / mx, f"{tot:,}", "a", f"{'+' if d >= 0 else '−'}{abs(d):,}"))
        sh.append(dict(n=nm, v=tot / mx, t=f"{tot:,}", c="a", s=T(f"30 天 {'+' if d >= 0 else '−'}{abs(d):,}", f"{'+' if d >= 0 else '−'}{abs(d):,} in 30 days")))
    ch["city"] = dict(t="rows", r=sh, sub=T(f"截至 {day(R['day'], 1)}", f"As of {day(R['day'], 0)}"), o=dict(val=90, lab=220))
    c0 = R["cities"][0]
    H += sec(T(f"{len(rows)} 座城市，{CITY.get(c0[0], c0[0])}一城占 {c0[2] / act * 100:.0f}%", f"{len(rows)} cities, with {c0[2] / act * 100:.0f}% of the cars in {c0[0]}"),
             T("起始月份是社区第一次在当地记录到车的时间。加州湾区的服务每辆车都有人开，不算在内；拉斯维加斯和凤凰城已宣布，还没有日期。", "The month is when the log first saw a car there. The Bay Area service has a human driver in every car and is not counted; Las Vegas and Phoenix are announced without dates."),
             bars(rows, (T("城市", "City"), "", T("在运营", "In service"), T("近 30 天", "30 days"))), "city")

    rg = []
    for r in FL["registry"]:
        if rg and r[0] > rg[-1][0]:
            rg.append([(dt.date.fromisoformat(r[0]) - dt.timedelta(days=1)).isoformat(), *rg[-1][1:]])
        rg.append(r)
    rg = [r for i, r in enumerate(rg) if not i or r[0] > rg[i - 1][0]]
    ch["reg"] = dict(t="line", x=[r[0] for r in rg], s=[dict(n="Cybercab", c="a", y=[r[2] for r in rg], w=2.6), dict(n="Model Y", c="s", y=[r[1] for r in rg], w=2.6)], f="n", lo=0, num=[f"{R['registry']['total']:,}", T("辆", "cars"), day(rg[-1][0], zh)],
                     sub=T("得州和佛州登记名单上的车辆", "Vehicles on the Texas and Florida registries"))
    H += sec(T(f"登记的有 {R['registry']['total']:,} 辆，比在跑的多 {R['registry']['total'] - act:,} 辆", f"{R['registry']['total']:,} are registered, {R['registry']['total'] - act:,} more than are running"),
             T("车要先登记才能上路，登记数往往比运营数早走几周，可以当先行指标看。名单是成批更新的，所以线是一级一级的。", "A car is registered before it runs, so this list tends to lead the fleet by weeks. It is updated in batches, hence the steps."), svg("reg", T("登记数", "Registered"), True), "reg", True)

    F = FL["fares"]
    alt = {"fare": {}}
    for k, zn, en in (("long", "14 英里", "14 miles"), ("usual", "1 英里", "1 mile")):
        tw = {r[0]: r for r in F[k]["tesla"]}
        uw = {r[0]: r for r in F[k]["uber"]}
        x = [w for w in sorted(tw) if w in uw]
        t_, u_ = tw[x[-1]], uw[x[-1]]
        df = (t_[1] / u_[1] - 1) * 100
        alt["fare"][k] = dict(x=x, s=[dict(n=T("特斯拉", "Tesla"), c="a", y=[tw[w][1] for w in x], w=2.6), dict(n="UberX", c="s", y=[uw[w][1] for w in x], w=2.6)], num=[f"${t_[1]:.2f}", f"UberX ${u_[1]:.2f}", T(f"{zn}，{day(x[-1], 1, False)}那周", f"{en}, week of {day(x[-1], 0, False)}")],
                              sub=T(f"{zn}的行程，每周报价的中位数。{day(x[-1], 1, False)}那周特斯拉 {t_[1]:.2f} 美元，UberX {u_[1]:.2f} 美元，{'贵' if df > 0 else '便宜'} {abs(df):.0f}%；等车时间分别是 {t_[2]:.0f} 分钟和 {u_[2]:.0f} 分钟。",
                                    f"A {en.replace('miles', 'mile')} trip, median quote each week. In the week of {day(x[-1], 0, False)} Tesla asked ${t_[1]:.2f} and UberX ${u_[1]:.2f}, {abs(df):.0f}% {'more' if df > 0 else 'less'}; the wait was {t_[2]:.0f} minutes against {u_[2]:.0f}."))
    ch["fare"] = dict(t="line", f="d", lo=0, **alt["fare"]["long"])
    lo, l0 = F["long"]["tesla"][-1], F["long"]["tesla"][0]
    H += sec(T(f"车费：长途两个多月降了 {(1 - lo[1] / l0[1]) * 100:.0f}%", f"Fares: long trips are {(1 - lo[1] / l0[1]) * 100:.0f}% cheaper than in {dt.date.fromisoformat(l0[0]):%B}") if lo[1] < l0[1] else T("车费：和 UberX 比", "Fares against UberX"),
             ch["fare"]["sub"], ctl("fare", [("long", T("14 英里", "14 miles")), ("usual", T("1 英里", "1 mile"))]) + svg("fare", T("车费", "Fares"), True), "fare")

    ml = list(X["months"])
    y0, m0 = map(int, ml[0].split("-"))
    yy, mm = map(int, X["last"].split("-"))
    al = []
    while (y0, m0) <= (yy, mm):
        al.append(f"{y0}-{m0:02d}")
        y0, m0 = (y0, m0 + 1) if m0 < 12 else (y0 + 1, 1)
    ch["crash"] = dict(t="cols", l=[f"{int(k[5:])} 月" if zh else dt.date(int(k[:4]), int(k[5:]), 1).strftime("%b") for k in al], s=[dict(n=T("起事故", "crashes"), c="p", y=[X["months"].get(k, 0) for k in al])], f="n", lab=22, hot=len(al) - 1,
                       num=[str(X["n"]), T("起", "crashes"), T(f"{month(al[0], 1)}至 {month(al[-1], 1)}", f"{month(al[0], 0)} to {month(al[-1], 0)}")], sub=T("向美国交通安全局报告的无人驾驶事故，按发生月份", "Driverless crashes reported to NHTSA, by month"))
    still = sum(n for k, n in X["doing"] if k in ("Stopped", "Parked"))
    slow = sum(1 for v in X["speed"] if v <= 5)
    hits = [(HIT[k][0 if zh else 1], n) for k, n in X["with"] if k in HIT][:6]
    does = [(DOING[k][0 if zh else 1], n) for k, n in X["doing"] if k in DOING][:6]
    H += sec(T(f"事故：累计上报 {X['n']} 起，{X['hurt']} 起有人受伤", f"Crashes: {X['n']} reported, {X['hurt']} with an injury"),
             T(f"美国要求自动驾驶公司上报事故。{X['n']} 起里有 {still} 起发生时特斯拉是停着的，{slow} 起车速不超过每小时 5 英里。最后一个月还没报全。", f"US rules require self-driving companies to report crashes. The Tesla was standing still in {still} of the {X['n']}, and moving at 5 mph or less in {slow}. The last month is incomplete."),
             svg("crash", T("每月事故", "Crashes a month")) + '<div class="tw2 mt"><div><h3>' + T("撞上了什么", "What was hit") + "</h3>" + bars([(n, "", v / hits[0][1], v, "p") for n, v in hits]) + "</div><div><h3>" + T("当时特斯拉在做什么", "What the Tesla was doing") + "</h3>" + bars([(n, "", v / does[0][1], v, "v") for n, v in does]) + "</div></div>"
             + f'<p class="nt">{T(f"同一份文件里 Waymo 有 {X["others"]["Waymo"]:,} 起，但它从 2021 年报起，里程也多得多，两个数字不能直接比谁更安全。特斯拉隐去了事故经过的文字描述。", f"The same file has {X["others"]["Waymo"]:,} for Waymo, which has been reporting since 2021 over far more miles, so the two counts do not say who is safer. Tesla withholds its descriptions of what happened.")}</p>', "crash", True)

    w = C["waymo"]
    H += sec(T("和 Waymo 比：车和城市都少", "Against Waymo: fewer cars, fewer cities"), T(f"Waymo 的数字来自它 2026 年底的总结，按 <a href=\"{w['url']}\" target=\"_blank\" rel=\"noopener\">EVXL</a> 的报道。车辆的统计口径双方不一样。", f"Waymo's figures are from its year-end summary, reported by <a href=\"{w['url']}\" target=\"_blank\" rel=\"noopener\">EVXL</a>. The two do not count cars in the same way."),
             table(["", "Tesla", "Waymo"], [[T("车辆", "Cars"), f"{act:,}", T(f"超过 {w['cars']:,}", f"over {w['cars']:,}")], [T("城市", "Cities"), len(rows), w["cities"]], [T("每周付费订单", "Paid rides a week"), T("没有公布", "not disclosed"), T(f"超过 {w['rides'] / 1e4:.1f} 万", f"over {w['rides']:,}")],
                                           [T("传感器", "Sensors"), T("只用摄像头", "cameras only"), T("摄像头、激光雷达、雷达", "cameras, lidar and radar")], [T("车", "Vehicle"), "Cybercab, Model Y", T("捷豹 I-PACE、极氪平台车型等", "Jaguar I-PACE, Zeekr-built van and others")]]))
    qas = [(T("Robotaxi 现在哪些城市能坐？", "Which cities have Tesla robotaxis?"), T("、".join(CITY.get(r[0], r[0]) for r in R["cities"]) + "，都在得州和佛州。", ", ".join(r[0] for r in R["cities"]) + ", all in Texas and Florida.")),
           (T("Robotaxi 贵不贵？", "What does a ride cost?"), alt["fare"]["long"]["sub"]),
           (T("Cybercab 多少钱，能买吗？", "Can you buy a Cybercab?"), T("能。第一辆卖给个人的 Cybercab 2026 年 12 月 23 日在奥斯汀交付，售价 29,990 美元。", "Yes. The first sold to a private buyer was handed over in Austin on December 23, 2026, at $29,990.")),
           (T("这些数字是官方的吗？", "Are these official figures?"), T("车队规模不是。它来自 The Robotaxi Log，由社区按车牌逐辆记录；里程以特斯拉公布的数字为基础推算；事故来自美国交通安全局。", "The fleet size is not: The Robotaxi Log records each car by plate. Miles are estimated from Tesla's own reports, and crashes come from NHTSA."))]
    H += faq(qas, zh)
    H += foot(T(f"车队、登记、里程和报价来自 The Robotaxi Log（robotaxilog.com，Abhimanyu Yadav 整理），每天更新；事故来自美国交通安全局的上报文件，截至 {month(X['last'], 1)}，每周更新。", f"Fleet, registries, miles and quotes from The Robotaxi Log (robotaxilog.com, kept by Abhimanyu Yadav), updated daily; crashes from NHTSA's Standing General Order file to {month(X['last'], 0)}, updated weekly."),
              [("/industry/tesla/valuation.html", T("Robotaxi 值多少钱，自己算", "What would they be worth? Work it out")), ("/industry/tesla/fsd.html", "FSD")], zh)
    return write(lang, BASE + "robotaxi.html", T(f"特斯拉 Robotaxi 有多少辆：{act:,} 辆在运营，城市、车费和事故 | 珍兴资本", f"How many Tesla robotaxis are there? {act:,}, by city, with fares and crashes | ZX Capital"),
                 T(f"截至 {day(R['day'], 1)}，特斯拉 Robotaxi 有 {act:,} 辆在运营，其中 Cybercab {cy:,} 辆。每天更新车队规模、每周新增、{len(rows)} 座城市分布、和 Uber 的车费对比、事故统计。", f"{act:,} Tesla robotaxis in service on {day(R['day'], 0)}, {cy:,} of them Cybercabs. Fleet size, weekly additions, {len(rows)} cities, fares against Uber, and crash reports, updated daily."), H, ch, qas, R["day"], alt=alt)


# ---------------------------------------------------------------- valuation
def valuation(lang, M, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    S, B, R = M["S"], M["B"], M["R"]
    cap, inf = M["cap"], S["info"]
    W = says(M, C, zh)
    cash, debt = B["cash"][-1] + B["sti"][-1], inf.get("debt", 0) / 1e6
    ex = 100 - M["today"] * 1e6 / cap * 100
    H = head(T("估值拆解", "What the price assumes"), T(f"特斯拉市值 <b>{usd(cap / 1e6, 1)}</b>。现有业务按 25 倍利润算，加上净现金，只撑得起其中的 <b>{100 - ex:.0f}%</b>。剩下的要靠还没发生的事。下面的每个假设都可以改。",
             f"Tesla is worth <b>{usd(cap / 1e6, 0)}</b>. At 25 times profit, the business of today plus net cash supports <b>{100 - ex:.0f}%</b> of that. The rest rests on things that have not happened yet. Every assumption below is yours to change."), f"{ex:.0f}%", T("市值来自对未来的预期", "of the price is expectation"))
    # today's scale, from the accounts
    auto = sum(M["auto"][-4:]) + sum(M["serv"][-4:])
    en = sum(M["energy"][-4:])
    per = M["taxi_rev"] * 1e3 / R["active"]
    nm = M["ni"] / M["rev"] * 100
    car_p = (auto - M["fsd_rev"] - M["taxi_rev"]) * 1e3 / (M["ttm_cars"] / 1e3) / 1e3
    today = dict(car=[round(M["ttm_cars"] / 1e6, 3), round(car_p, 1), round(nm, 2), 25], fsd=[round(M["fsd"][1] / 2, 2), 99, round(nm, 2), 25], taxi=[round(R["active"] / 1e3, 2), round(per), round(nm, 2), 25], en=[round(en / 1e3, 1), round(nm, 2), 25], bot=[0, 25, 10, 25], yr=0, r=10)
    goal = dict(car=[2, round(car_p, 1), 8, 25], fsd=[10, 99, 50, 25], taxi=[1000, round(per), 25, 25], en=[40, 12, 25], bot=[200, 25, 15, 25], yr=10, r=10)
    P = lambda k, i, label, unit, lo, hi, st, pre="", lg=0: (f'<div class="kn"><label for="{k}{i}">{label}</label><span class="mo">{f"<i class=cy>{pre}</i>" if pre else ""}<input id="{k}{i}n" inputmode="decimal" size="6" aria-label="{label}">{f"<i>{unit}</i>" if unit else ""}</span>'  # noqa: E731
                                                              f'<input class="rg" type="range" id="{k}{i}" min="0" max="1000" data-k="{k}" data-i="{i}" data-lo="{lo}" data-hi="{hi}" data-st="{st}" data-lg="{lg}"></div>')
    mg, pe = T("税后利润率", "Net margin"), T("市盈率", "Times profit")
    G = [("car", "v", T("汽车和服务", "Cars and services"), [P("car", 0, T("每年卖", "Sold a year"), T("百万辆", "M"), 0, 20, .01, lg=1), P("car", 1, T("每辆带来收入", "Revenue per car"), T("千美元", "k"), 10, 100, .1, T("", "$")), P("car", 2, mg, "%", 0, 30, .1), P("car", 3, pe, T("倍", "x"), 1, 100, 1)]),
         ("fsd", "s", T("FSD 订阅", "FSD subscriptions"), [P("fsd", 0, T("订阅人数", "Subscribers"), T("百万", "M"), 0, 100, .01, lg=1), P("fsd", 1, T("每月", "A month"), T("美元", ""), 0, 300, 1, T("", "$")), P("fsd", 2, mg, "%", 0, 80, .1), P("fsd", 3, pe, T("倍", "x"), 1, 100, 1)]),
         ("taxi", "a", "Robotaxi", [P("taxi", 0, T("车队", "Fleet"), T("千辆", "k"), 0, 10000, .01, lg=1), P("taxi", 1, T("每辆每年收车费", "Fares per car a year"), T("千美元", "k"), 0, 200, 1, T("", "$")), P("taxi", 2, mg, "%", 0, 60, .1), P("taxi", 3, pe, T("倍", "x"), 1, 100, 1)]),
         ("en", "g", T("储能", "Energy"), [P("en", 0, T("年收入", "Revenue a year"), T("十亿美元", "B"), 0, 300, .1, T("", "$"), lg=1), P("en", 1, mg, "%", 0, 40, .1), P("en", 2, pe, T("倍", "x"), 1, 100, 1)]),
         ("bot", "p", T("Optimus 机器人", "Optimus robots"), [P("bot", 0, T("每年卖", "Sold a year"), T("千台", "k"), 0, 10000, 1, lg=1), P("bot", 1, T("每台售价", "Price each"), T("千美元", "k"), 1, 100, 1, T("", "$")), P("bot", 2, mg, "%", 0, 60, .1), P("bot", 3, pe, T("倍", "x"), 1, 100, 1)])]
    H += (f'<section class="tp" id="cal"><div class="cts"><div class="sg" id="pre"><button type="button" class="on" data-v="today">{T("今天的规模", "Today")}</button><button type="button" data-v="goal">{T("薪酬方案的产品目标", "Musk award goals")}</button></div></div>'
          f'<h2 data-s="val">{T("把你的假设拖进去", "Put in your own assumptions")}</h2><div class="res"><div><small>{T("按这些假设，合计值", "On these assumptions it adds up to")}</small><b class="n" id="vt"></b></div><p id="vs"></p></div>'
          f'<div class="stk"><div id="vb"></div><i id="vm"></i><span id="vl"></span></div><div class="lg" id="vlg"></div>'
          '<div class="kgs">' + "".join(f'<fieldset class="kg c-{c}"><legend>{n}<b class="n" id="v-{k}"></b></legend>{"".join(x)}</fieldset>' for k, c, n, x in G)
          + f'<fieldset class="kg c-t"><legend>{T("什么时候做到", "When it happens")}<b class="n" id="v-yr"></b></legend>{P("yr", 0, T("几年后达到", "Years from now"), T("年", ""), 0, 20, 1)}{P("r", 0, T("每年折价", "Discount a year"), "%", 0, 25, .5)}<p class="nt">{T(f"越晚做到，今天值得越少。另加净现金 {usd(cash - debt, 1)}。", f"The later it comes, the less it is worth now. Net cash of {usd(cash - debt, 0)} is added.")}</p></fieldset></div>'
          f'<p class="nt">{T(f"“今天的规模”用过去四个季度的真实销量、收入和公司整体净利润率 {nm:.1f}%；25 倍市盈率只是起点。“薪酬方案的产品目标”里，1,000 万订阅、100 万辆 Robotaxi 来自方案原文，利润率、机器人年销量和倍数没有公开数据，是占位的假设。Robotaxi 每辆车的车费按现在的里程和票价估算，算的是上限。", f"“Today” uses the last four quarters of sales and revenue and the company-wide net margin of {nm:.1f}%; 25 times profit is only a starting point. In “Musk award goals” the 10 million subscriptions and 1 million robotaxis are from the award itself, while margins, robot sales and multiples are placeholders with no published basis. Fares per robotaxi are an upper estimate from current miles and prices.")}</p></section>')
    H += sec(T("只靠 Robotaxi，要多少辆才撑得起现在的市值", "How many robotaxis would fill the gap alone"), "", '<p class="ask" id="ask"></p><div class="nw n3" id="ask3"></div>', None, True)

    # ---- how the price compares
    ch = {}
    ps = []
    sh = [r for r in S["shares_q"]]
    for i in range(3, len(B["q"])):
        q = B["q"][i]
        if q in sh_map(sh):
            pr, n = sh_map(sh)[q]
            ps.append([q, pr * n / 1e6 / sum(B["rev"][i - 3:i + 1]), pr * n / 1e6 / sum(B["ni"][i - 3:i + 1])])
    ch["ps"] = dict(t="cols", l=[L(r[0]) for r in ps], s=[dict(n=T("市销率", "price to sales"), c="v", y=[round(r[1], 1) for r in ps])], f="x", lab=30, lf="x", num=[f"{cap / 1e6 / M['rev']:.1f}", T("倍收入", "times sales"), day(M["pday"], zh)], sub=T("每个季度末的市值，除以之前四个季度的收入。2025 年底起股数包含马斯克的限制性股票", "Value at each quarter’s end over the revenue of the four quarters before; from late 2025 the share count includes Musk’s restricted stock"))
    pe_, fpe = inf["pe"], inf["fpe"]
    H += sec(T(f"股价是年收入的 {cap / 1e6 / M['rev']:.0f} 倍，是明年预期利润的 {fpe:.0f} 倍", f"The price is {cap / 1e6 / M['rev']:.0f} times sales and {fpe:.0f} times next year's expected profit"),
             T(f"图里是每个季度末的市销率。按过去一年的利润算，市盈率是 {pe_:.0f} 倍。", f"The chart is price to sales at each quarter's end. On last year's profit the multiple is {pe_:.0f}."), svg("ps", T("市销率", "Price to sales")), "ps")
    pr = S["peers"]
    rows = [(T("特斯拉", "Tesla"), T(f"预期市盈率 {fpe:.0f} 倍", f"{fpe:.0f}x expected profit"), 1, usd(cap / 1e6, zh), "v")] + [(z if zh else e, T(f"预期市盈率 {f:.0f} 倍", f"{f:.0f}x expected profit") if f else "", v / cap, usd(v / 1e6, zh), "g") for _s, z, e, v, f in pr]
    ch["peer"] = dict(t="rows", r=[dict(n=r[0], s=r[1], v=r[2], t=r[3], c=r[4]) for r in rows], sub=T(f"在美国上市的六家车企加起来 {usd(M['sum_peers'] / 1e6, 1)}", f"The six add up to {usd(M['sum_peers'] / 1e6, 0)}"), o=dict(val=140, lab=200))
    H += sec(T(f"市值是六家大车企总和的 {cap / M['sum_peers']:.1f} 倍", f"Worth {cap / M['sum_peers']:.1f} times six big carmakers together"), T("丰田、通用、法拉利、福特、本田、Stellantis，按在美国交易的股价算。", "Toyota, GM, Ferrari, Ford, Honda and Stellantis, at their US-traded prices."), bars(rows), "peer", True)
    H += sec(T(f"市值里有 {M['unvested'] / 100:.1f} 亿股还没真正归属", f"The market value counts {M['unvested']:.0f} million shares nobody owns outright yet"),
             T(f"网上常见的 {usd(cap / 1e6, 1)}，用的是 {M['shares'] / 1e8:.1f} 亿股。里面有 {M['unvested'] / 100:.1f} 亿股是给马斯克的限制性股票：2025 年方案的 {C['award']['shares'] / 1e8:.2f} 亿股要达标才归他，2018 年方案行权得到的约 {C['award']['unvested2018'] / 100:.2f} 亿股要到 2028 年 1 月才归属。财报算每股利润时，基本股数是 {[v for v in B['basic'] if v][-1] / 100:.1f} 亿股。扣掉这些，市值约 {usd(M['vcap'] / 1e6, 1)}。",
               f"The usual {usd(cap / 1e6, 0)} uses {M['shares'] / 1e9:.2f} billion shares. Of those, {M['unvested']:.0f} million are Musk's restricted stock: {C['award']['shares'] / 1e6:.0f} million from the 2025 award that he must still earn, and about {C['award']['unvested2018']:.0f} million from exercising the 2018 award that vest in January 2028. The basic share count in the accounts is {[v for v in B['basic'] if v][-1] / 1e3:.2f} billion. Without them the company is worth about {usd(M['vcap'] / 1e6, 0)}."),
             tiles([(T("常用口径", "As usually quoted"), usd(cap / 1e6, zh).replace("美元", ""), T(f"{M['shares'] / 1e8:.2f} 亿股", f"{M['shares'] / 1e9:.2f}bn shares"), ""), (T("只算已归属的股票", "Vested shares only"), usd(M["vcap"] / 1e6, zh).replace("美元", ""), T(f"{(M['shares'] / 1e6 - M['unvested']) / 100:.2f} 亿股", f"{(M['shares'] / 1e9 - M['unvested'] / 1e3):.2f}bn shares"), "")]))
    qas = [(T("特斯拉的市盈率是多少？", "What is Tesla's P/E ratio?"), T(f"按过去一年利润是 {pe_:.0f} 倍，按分析师对未来一年的预期是 {fpe:.0f} 倍（{day(M['pday'], 1)}）。", f"{pe_:.0f} on the past year's profit and {fpe:.0f} on what analysts expect for the next, as of {day(M['pday'], 0)}.")),
           (T("特斯拉的估值合理吗？", "Is Tesla fairly valued?"), T(f"这取决于你相信什么。{W['valuation'][2]}这个页面只帮你把假设算成数字，不给目标价。", f"That depends on what you believe. {W['valuation'][2]} This page turns assumptions into numbers and gives no target price.")),
           (T("为什么要除以折价？", "Why discount?"), T("十年后才能赚到的钱，今天不值那么多。每年折价 10% 的话，十年后的 100 元约等于今天的 39 元。", "Money earned ten years from now is worth less today. At 10% a year, 100 in ten years is about 39 now."))]
    H += faq(qas, zh)
    H += foot(T(f"股价和市盈率来自雅虎财经，截至 {day(M['pday'], 1)}；收入和利润来自特斯拉财报，截至 {qn(M['sq'][-1], 1)}。", f"Prices and multiples from Yahoo Finance to {day(M['pday'], 0)}; revenue and profit from Tesla's filings to {qn(M['sq'][-1], 0)}."),
              [("/industry/tesla/musk-pay.html", T("马斯克薪酬进度", "Musk's pay")), ("/industry/tesla/earnings.html", T("财报", "Results"))], zh)
    ch["val"] = dict(t="rows", r=[])
    js = dict(v=dict(today=today, goal=goal, cash=round((cash - debt) / 1e3, 1), cap=round(cap / 1e9, 1), sh=round(M["shares"] / 1e9, 3), n={k: n for k, _c, n, _x in G}, c={k: c for k, c, _n, _x in G}, now=R["active"]))
    return write(lang, BASE + "valuation.html", T("特斯拉估值计算器：市值里有多少是 Robotaxi、FSD 和机器人的预期 | 珍兴资本", "Tesla valuation calculator: how much rests on robotaxis, FSD and robots | ZX Capital"),
                 T(f"特斯拉市值 {usd(cap / 1e6, 1)}，现有业务只撑得起约 {100 - ex:.0f}%。拖动销量、FSD 订阅、Robotaxi 数量、利润率和市盈率，看要做到多少才撑得起现在的股价。", f"Tesla is worth {usd(cap / 1e6, 0)}, of which today's business supports about {100 - ex:.0f}%. Set car sales, FSD subscribers, robotaxis, margins and multiples, and see what the price requires."), H, ch, qas, M["pday"], js=js)


def sh_map(rows):
    return {q: (p, n) for q, p, n in rows}


# ---------------------------------------------------------------- Musk's award
def pay(lang, M, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    S, B, R, A = M["S"], M["B"], M["R"], C["award"]
    n = M["shares"]
    c6, c1 = S["avg6"] * n / 1e12, S["avg30"] * n / 1e12
    first = A["caps"][0]
    need = first * 1e12 / n
    eb = M["eb"][-1]
    tr = A["tranche"]
    H = head(T("马斯克薪酬进度", "Musk's pay, so far"), T(f"2025 年 11 月股东批准的方案，最多给马斯克 <b>{A['shares'] / 1e8:.2f} 亿股</b>，分 12 批。每批要同时过一道市值关和一道经营关。目前<b>一批都没有达标</b>。",
             f"The award shareholders approved in November 2025 gives Musk up to <b>{A['shares'] / 1e6:.0f} million shares</b> in 12 tranches. Each needs one market-value goal and one operating goal. <b>None has been met.</b>"), T("0 / 12", "0 of 12"), T("批已达标", "tranches earned"))
    ch = {}
    cur = min(c6, c1)
    rows, sh = [], []
    for i, c in enumerate(A["caps"]):
        nm = T(f"第 {i + 1} 批", f"Tranche {i + 1}")
        rows.append((nm, T(f"股价约 {c * 1e12 / n:,.0f} 美元", f"about ${c * 1e12 / n:,.0f} a share"), min(1, cur / c), T(f"{c:g} 万亿", f"${c:g}T"), "v" if cur < c else "s", f"{min(100, cur / c * 100):.0f}%"))
        sh.append(dict(n=nm, s=rows[-1][1], v=min(1, cur / c), t=rows[-1][3], c="v"))
    ch["cap"] = dict(t="rows", r=sh, sub=T(f"现在的均值：六个月 {c6:.2f} 万亿，30 天 {c1:.2f} 万亿美元", f"Averages now: ${c6:.2f}T over six months, ${c1:.2f}T over 30 days"), o=dict(val=90, lab=200))
    H += (f'<section class="tp"><h2 data-s="cap">{T(f"市值关：第一道是 {first} 万亿，现在 {cur:.2f} 万亿", f"Market value: the first goal is ${first} trillion, now ${cur:.2f} trillion")}</h2><p class="sub">{T(f"看的不是当天股价，而是六个月和 30 天两个平均市值，都要达到。六个月平均是 {c6:.2f} 万亿美元，30 天平均是 {c1:.2f} 万亿。按现在的股数，{first} 万亿对应股价约 {need:,.0f} 美元，历史最高收盘价是 {S["top"][1]:.0f} 美元。", f"The test is not one day’s price but two averages, over six months and over 30 days, and both must pass. They stand at ${c6:.2f} trillion and ${c1:.2f} trillion. With today’s share count ${first} trillion means about ${need:,.0f} a share; the record close is ${S["top"][1]:.0f}.")}</p>'
          + bars(rows, (T("批次", "Tranche"), "", T("市值目标", "Goal"), T("进度", "Progress"))) + "</section>")

    pg = [(T("累计交付 2,000 万辆车", "20 million cars delivered"), T("从第一辆特斯拉算起", "counting from the first Tesla"), M["cum"], 20e6, big(M["cum"], zh, 0), "v"),
          (T("1,000 万个 FSD 有效订阅", "10 million active FSD subscriptions"), T("三个月平均，买断的也算", "three-month average; purchases count"), M["fsd"][1] * 1e6, 10e6, big(M["fsd"][1] * 1e6, zh, 0), "s"),
          (T("交付 100 万台机器人", "1 million robots delivered"), T("从 2025 年 9 月 3 日算起，特斯拉没有公布交付", "from 3 September 2025; Tesla has reported none"), 0, 1e6, "0", "p"),
          (T("100 万辆 Robotaxi 在运营", "1 million robotaxis in service"), T("三个月平均，车上不能有司机", "three-month average, no human driver"), R["active"], 1e6, f"{R['active']:,}", "a")]
    ch["prod"] = dict(t="rows", r=[dict(n=a, s=b, v=min(1, v / g_), t=f"{v / g_ * 100:.{0 if v / g_ > .1 or not v else 1}f}%", c=c) for a, b, v, g_, _t, c in pg], sub=T("四个产品目标的进度", "Progress on the four product goals"), o=dict(val=80, lab=310))
    H += sec(T(f"经营关之一：四个产品目标，最近的完成了 {M['cum'] / 20e6 * 100:.0f}%", f"Operating goals: four on products, the closest {M['cum'] / 20e6 * 100:.0f}% done"), T(f"交付目标最容易，照过去一年 {big(M['ttm_cars'], 1, 0)}辆的速度，还要 {(20e6 - M['cum']) / M['ttm_cars']:.1f} 年。FSD 过去一年多了 {(M['fsd'][1] - C['fsd'][-5][1]) * 100:.0f} 万，照这个速度要 {(10 - M['fsd'][1]) / (M['fsd'][1] - C['fsd'][-5][1]):.0f} 年。", f"Deliveries are the easiest: at last year's {M['ttm_cars'] / 1e6:.2f} million they need {(20e6 - M['cum']) / M['ttm_cars']:.1f} more years. FSD added {(M['fsd'][1] - C['fsd'][-5][1]) * 1e3:.0f} thousand in a year; at that rate it needs {(10 - M['fsd'][1]) / (M['fsd'][1] - C['fsd'][-5][1]):.0f}."),
             bars([(a, b, v / g_, t, c, f"{v / g_ * 100:.{0 if v / g_ > .1 or not v else 1}f}%") for a, b, v, g_, t, c in pg], (T("目标", "Goal"), "", T("现在", "Now"), T("进度", "Progress"))).replace('class="bk', 'class="bk wide'), "prod", True)

    ch["eb"] = dict(t="cols", l=[L(r[0]) for r in M["eb"]], s=[dict(n=T("四个季度合计", "four quarters"), c="a", y=[r[1] for r in M["eb"]])], f="m", lab=40, lf="m", num=[usd(eb[1], zh).replace("美元", ""), T("第一关 500 亿美元", "first goal $50bn"), qn(eb[0], zh)],
                    sub=T("按方案的定义：净利润加回利息、税、折旧摊销减值、股权激励和数字资产损益", "As the award defines it: net income before interest, tax, depreciation, stock pay and digital-asset gains"))
    H += sec(T(f"经营关之二：八个利润目标，第一个完成了 {eb[1] / A['ebitda'][0] / 10:.0f}%", f"And eight on profit, the first {eb[1] / A['ebitda'][0] / 10:.0f}% done"), T(f"看的是连续四个季度的调整后 EBITDA，大致是利息、税、折旧和股权激励之前的利润。到 {qn(eb[0], 1)}是 {usd(eb[1], 1)}，第一关要 500 亿美元。后面依次是 {'、'.join(f'{v * 10:,}' for v in A['ebitda'][1:5])} 亿，最后三关都是 4,000 亿，三次不能重叠。",
             f"The measure is adjusted EBITDA over four quarters, roughly profit before interest, tax, depreciation and stock pay. It was {usd(eb[1], 0)} to {qn(eb[0], 0)}; the first goal is $50 billion. Then come {', '.join(f'${v}' for v in A['ebitda'][1:5])} billion, and $400 billion three times over without overlap."), svg("eb", T("调整后 EBITDA", "Adjusted EBITDA")), "eb")

    H += (f'<section class="light" id="pay"><h2 data-s="get">{T("市值涨到多少，他能拿多少", "What he gets at each value")}</h2><p class="sub">{T("拖动市值。假设经营目标也同时达到。", "Move the market value; the operating goals are taken as met.")}</p>'
          f'<div class="res"><div><small>{T("拿到的股票值", "Shares earned are worth")}</small><b class="n" id="pt"></b></div><p id="ps"></p></div><input class="rg c-v" type="range" id="pc" min="1.5" max="9" step="0.1" value="8.5" aria-label="{T("市值，万亿美元", "Market value, $ trillion")}"><div class="tk" id="pk"></div>'
          f'<p class="nt">{T(f"每批 {tr / 1e4:,.0f} 万股。已扣除方案规定的每股 {A["offset"]} 美元。按现在 {n / 1e8:.1f} 亿股折算股价，没有考虑以后增发。拿到的股票最早要到 7.5 年和 10 年后才归属，最后两批还要求他参与制定接班安排。", f"Each tranche is {tr / 1e6:.1f} million shares. The award’s ${A["offset"]} a share offset is deducted. Share prices assume today’s {n / 1e9:.2f} billion shares. Earned shares vest only after 7.5 and 10 years, and the last two tranches also need a succession plan.")}</p></section>')
    H += sec(T("规则", "The rules"), "", table([T("条款", "Term"), T("内容", "What it says")], [
        [T("批准", "Approved"), T(f"{day(A['approved'], 1)}股东大会，授予日 2025 年 9 月 3 日", f"By shareholders on {day(A['approved'], 0)}, granted 3 September 2025")],
        [T("期限", "Term"), T("10 年，到 2035 年", "Ten years, to 2035")],
        [T("怎么配对", "Pairing"), T("任意一个市值目标加任意一个经营目标，换一批股票；经营目标一共 12 个，不分先后", "Any market-value goal with any operating goal earns one tranche; the 12 operating goals can come in any order")],
        [T("归属", "Vesting"), T("达标后先拿到投票权，股票在第 7.5 年和第 10 年归属，期间要继续担任高管", "Voting rights come first; the shares vest at 7.5 and 10 years if he stays in an executive role")],
        [T("现金工资", "Salary"), T("没有", "None")],
        [T("会计估值", "Accounting value"), T("批准前的初步估计是 877.5 亿美元", "$87.75 billion, estimated before the vote")],
        [T("2018 年的旧方案", "The 2018 award"), T("法院终审后恢复有效，马斯克 2026 年二季度行权约 3.04 亿份期权，扣掉行权价后约 2.865 亿股，2028 年 1 月归属；9,600 万股的临时补偿同时作废", "Restored by the final court ruling. Musk exercised about 304 million options in the second quarter of 2026, some 286.5 million shares net, which vest in January 2028; a 96 million share interim award was cancelled")]], 2))
    qas = [(T("马斯克的一万亿美元薪酬是真的吗？", "Is Musk's pay really a trillion dollars?"), T(f"只有全部达标才有。{A['shares'] / 1e8:.2f} 亿股在市值 8.5 万亿美元时，扣掉每股 {A['offset']} 美元后约值 {(8.5e12 / n - A['offset']) * A['shares'] / 1e12:.2f} 万亿美元。现在一批都没有达标。", f"Only if every goal is met. At $8.5 trillion the {A['shares'] / 1e6:.0f} million shares would be worth about ${(8.5e12 / n - A['offset']) * A['shares'] / 1e12:.2f} trillion after the ${A['offset']} offset. No tranche has been earned.")),
           (T("第一批什么时候能拿到？", "When could the first tranche be earned?"), T(f"要市值的六个月和 30 天平均都到 2 万亿美元，约合股价 {need:,.0f} 美元，同时完成任意一个经营目标。最接近的经营目标是交付 2,000 万辆车，完成了 {M['cum'] / 20e6 * 100:.0f}%。", f"When both averages of the market value reach $2 trillion, about ${need:,.0f} a share, and any one operating goal is met. The closest is 20 million cars, {M['cum'] / 20e6 * 100:.0f}% done.")),
           (T("特斯拉累计交付了多少辆车？", "How many cars has Tesla delivered in total?"), T(f"到 {qn(M['q'], 1)}约 {M['cum'] / 1e4:,.0f} 万辆，由历年公布的交付量相加得到。", f"About {M['cum'] / 1e6:.2f} million to {qn(M['q'], 0)}, adding up its published deliveries."))]
    H += faq(qas, zh)
    H += foot(T(f"方案条款来自特斯拉提交给美国证监会的<a href=\"{A['url']}\" target=\"_blank\" rel=\"noopener\">文件</a>。市值按雅虎的股数估算，特斯拉自己的计算可能略有不同；Robotaxi 数量是社区统计。", f"Terms are from Tesla's <a href=\"{A['url']}\" target=\"_blank\" rel=\"noopener\">SEC filing</a>. Market value uses Yahoo's share count and may differ a little from Tesla's own; the robotaxi count is a community record."),
              [("/industry/tesla/valuation.html", T("估值拆解", "What the price assumes")), ("/industry/tesla/robotaxi.html", "Robotaxi")], zh)
    ch["get"] = dict(t="rows", r=[])
    js = dict(pay=dict(caps=A["caps"], tr=tr / 1e6, off=A["offset"], sh=round(n / 1e9, 4), now=round(M["cap"] / 1e12, 2)))
    return write(lang, BASE + "musk-pay.html", T("马斯克薪酬方案进度：12 批股票，现在达标几批 | 珍兴资本", "Musk's Tesla pay package tracker: 12 tranches, how many earned | ZX Capital"),
                 T(f"马斯克 {A['shares'] / 1e8:.2f} 亿股薪酬方案的实时进度：市值目标 2 万亿到 8.5 万亿美元，现在 {cur:.2f} 万亿；累计交付 {M['cum'] / 1e4:,.0f} 万辆，FSD {M['fsd'][1] * 100:.0f} 万，Robotaxi {R['active']:,} 辆。", f"Live progress on Musk's {A['shares'] / 1e6:.0f} million share award: market value ${cur:.2f}T against goals from $2T to $8.5T, {M['cum'] / 1e6:.1f}M cars, {M['fsd'][1]:.2f}M FSD customers, {R['active']:,} robotaxis."), H, ch, qas, M["pday"], js=js)


# ---------------------------------------------------------------- sales
def year_lines(months, vals, zh, cols="gsa"):
    """Monthly figures as one line a year, over the calendar months of the latest year."""
    ys = sorted({m[:4] for m in months})[-3:]
    d = dict(zip(months, vals))
    return [dict(n=y, c=c, y=[d.get(f"{y}-{i:02d}") for i in range(1, 13)]) for y, c in zip(ys, cols[3 - len(ys):])]


def sales(lang, M, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    dl, CN, EU, U = M["dl"], M["CN"], M["EU"], C["us"]
    q, v = dl[-1][0], dl[-1][1]
    yo = (v / dl[-5][1] - 1) * 100
    ys = {}
    for r in dl:
        ys.setdefault(r[0][:4], []).append(r[1])
    y1, y0 = q[:4], str(int(q[:4]) - 1)
    sofar, prev = sum(ys[y1]), sum(ys[y0])
    H = head(T("销量", "Sales"), T(f"{qn(q, 1)}全球交付 <b>{v:,}</b> 辆，同比 <b>{pct(yo)}</b>。今年前 {EU['n']} 个月欧洲 {pct(EU['g'], 0)}，中国工厂 {pct(CN['g'], 0)}；美国{qn(U['q'], 1)[7:]} {pct((U['total'] / U['prev'] - 1) * 100, 0)}，去年同期有补贴到期前的抢购。", f"<b>{v:,}</b> cars were delivered in {qn(q, 0)}, <b>{pct(yo)}</b> on the year. Over {EU['n']} months Europe is {pct(EU['g'], 0)} and the China plant {pct(CN['g'], 0)}. The US was {pct((U['total'] / U['prev'] - 1) * 100, 0)} in {qn(U['q'], 0)}, against buyers rushing in a year earlier before the tax credit ended."),
             big(M["ttm_cars"], zh, 0) if zh else f"{M['ttm_cars'] / 1e6:.2f}M", T("辆，过去四个季度", "cars in four quarters"))
    ch = {}
    ql = [r[0] for r in dl]
    md = {r[0]: r[1:] for r in C["models"]}
    ch["dl"] = dict(t="cols", l=[L(x) for x in ql], s=[dict(n="Model 3/Y", c="v", y=[md[x][1] for x in ql]), dict(n=T("其他车型", "Other models"), c="a", y=[md[x][3] for x in ql])], stack=1, f="k",
                    notes=[""] * 4 + [T("同比 ", "On the year ") + pct((dl[i][1] / dl[i - 4][1] - 1) * 100) for i in range(4, len(dl))], num=[f"{v:,}", pct(yo), qn(q, zh), "#b3b6da"], sub=T("全球季度交付，辆", "Deliveries a quarter, worldwide"))
    nx = C.get("next") or {}
    extra = ""
    if nx and nx["q"] not in ql:
        es = [e[1] for e in nx["est"]]
        md_ = sorted(es)[len(es) // 2]
        full = sofar + md_
        extra = tiles([(T(f"{qn(nx['q'], 1)}预估", f"{qn(nx['q'], 0)} estimates"), f"{md_:,}", T(f"七家的中位数，{min(es) / 1e4:.1f} 万到 {max(es) / 1e4:.1f} 万；约 {day(nx['due'], 1, False)}公布", f"median of {len(es)}, from {min(es):,} to {max(es):,}; due about {day(nx['due'], 0, False)}"), ""),
                       (T(f"{y1} 年全年会是", f"That would make {y1}"), big(full, zh) if zh else f"{full / 1e6:.2f}M", T(f"比 {y0} 年的 {prev / 1e4:.1f} 万{'多' if full > prev else '少'} {abs(full / prev - 1) * 100:.1f}%", f"{abs(full / prev - 1) * 100:.1f}% {'above' if full > prev else 'below'} the {prev / 1e6:.2f}M of {y0}"), ""),
                       (T("历史最高季度", "Best quarter so far"), f"{max(r[1] for r in dl):,}", qn(max(dl, key=lambda r: r[1])[0], zh), ""),
                       (T("累计交付", "Delivered to date"), big(M["cum"], zh, 0) if zh else f"{M['cum'] / 1e6:.2f}M", T("从第一辆特斯拉算起", "since the first Tesla"), "")])
    H += f'<section class="tp"><h2 data-s="dl">{T("全球季度交付", "Deliveries by quarter")}</h2>' + svg("dl", T("季度交付", "Deliveries"), True, " tall") + extra + "</section>"

    mon = [f"{i} 月" if zh else dt.date(2020, i, 1).strftime("%b") for i in range(1, 13)]
    eu, cn = EU["o"], CN["o"]
    ch["eu"] = dict(t="cols", l=mon, s=year_lines(eu["months"], eu["units"], zh), f="k", num=[f"{eu['units'][-1]:,}", "", month(eu["months"][-1], zh)], sub=T("欧盟、欧洲自由贸易联盟和英国，每月新注册", "New registrations a month in the EU, EFTA and UK"))
    ch["cn"] = dict(t="cols", l=mon, s=year_lines(cn["months"], cn["wholesale"], zh), f="k", num=[f"{cn['wholesale'][-1]:,}", "", month(cn["months"][-1], zh)], sub=T("上海工厂每月批发，包括出口", "Shanghai plant wholesale a month, exports included"))
    H += '<section class="light"><div class="tw2"><div>' + f'<h2 data-s="eu">{T("欧洲", "Europe")}{T("：", ": ")}{T(f"前 {EU["n"]} 个月 {pct(EU["g"], 0)}", f"{pct(EU["g"], 0)} in {EU["n"]} months")}</h2><p class="sub">{T(f"{month(eu["months"][-1], 1)}注册 {eu["units"][-1]:,} 辆，今年累计 {EU["ytd"]:,} 辆，去年同期 {EU["ytd0"]:,} 辆。", f"{eu["units"][-1]:,} registered in {month(eu["months"][-1], 0)}; {EU["ytd"]:,} this year against {EU["ytd0"]:,}.")}</p>' + svg("eu", T("欧洲每月注册", "Europe a month"), True)
    H += f'</div><div><h2 data-s="cn">{T("中国工厂", "China plant")}{T("：", ": ")}{T(f"前 {CN["n"]} 个月 {pct(CN["g"], 0)}", f"{pct(CN["g"], 0)} in {CN["n"]} months")}</h2><p class="sub">{T(f"{month(cn["months"][-1], 1)}批发 {cn["wholesale"][-1]:,} 辆，今年累计 {CN["ytd"]:,} 辆。这是上海工厂的出货，包括出口，不等于国内销量。", f"{cn["wholesale"][-1]:,} shipped in {month(cn["months"][-1], 0)}, {CN["ytd"]:,} this year. This is what leaves the Shanghai plant, exports included, not sales in China.")}</p>' + svg("cn", T("中国每月批发", "China a month"), True) + "</div></div></section>"

    us = U["total"]
    rest = us - sum(m[1] for m in U["models"])
    rows = [(n, "", x / U["models"][0][1], f"{x:,}", c) for (n, x), c in zip(U["models"] + [[T("其他车型", "Other models"), rest]], "vsa")]
    ch["us"] = dict(t="rows", r=[dict(n=r[0], v=r[2], t=r[3], c=r[4]) for r in rows], num=[f"{us:,}", pct((us / U["prev"] - 1) * 100), qn(U["q"], zh)], sub=T("美国季度销量估算", "Estimated US sales in the quarter"), o=dict(val=90, lab=170))
    H += sec(T(f"美国：{qn(U['q'], 1)}卖了 {us:,} 辆，同比 {pct((us / U['prev'] - 1) * 100)}", f"United States: {us:,} in {qn(U['q'], 0)}, {pct((us / U['prev'] - 1) * 100)}"), T(f"占美国电动车市场的 {us / U['market'] * 100:.0f}%。特斯拉不公布分国家销量，这是 Cox Automotive 的估算。Model S 和 Model X 2026 年年中停产。", f"That is {us / U['market'] * 100:.0f}% of the US electric market. Tesla gives no country figures; this is Cox Automotive's estimate. Models S and X ended in mid-2026."), bars(rows), "us")

    inv = [md[x][0] + md[x][2] - md[x][1] - md[x][3] for x in ql]
    l4 = sum(inv[-4:])
    ch["inv"] = dict(t="cols", l=[L(x) for x in ql], s=[dict(n=T("产量减交付", "built less delivered"), c="s", y=inv)], f="k", num=[f"{'+' if l4 > 0 else '−'}{abs(l4):,}", T("辆", "cars"), T("过去四个季度合计", "over four quarters")], sub=T("产量减去交付量：高于零是库存增加", "Built less delivered: above zero, stock is building up"))
    H += sec(T(f"库存：{qn(q, 1)}{'多卖' if inv[-1] < 0 else '多造'}了 {abs(inv[-1]):,} 辆", f"Stock: {abs(inv[-1]):,} {'more sold than built' if inv[-1] < 0 else 'more built than sold'} in {qn(q, 0)}"), T(f"产量减交付。高于零说明车在积压，低于零说明在消化库存。过去四个季度合计{'增加' if l4 > 0 else '减少'} {abs(l4):,} 辆。", f"Built less delivered. Above zero cars pile up; below, stock is run down. Over four quarters it {'rose' if l4 > 0 else 'fell'} by {abs(l4):,}."), svg("inv", T("库存变化", "Change in stock")), "inv", True)
    ch["ess"] = dict(t="cols", l=[L(x) for x in ql], s=[dict(n="GWh", c="a", y=[r[2] for r in dl])], f="g", lf="g", lab=60, num=[f"{dl[-1][2]:g}", "GWh", qn(q, zh)], sub=T("Megapack 和 Powerwall 季度部署", "Megapack and Powerwall put in place each quarter"))
    s4, s8 = sum(r[2] for r in dl[-4:]), sum(r[2] for r in dl[-8:-4])
    H += sec(T(f"储能：一年部署 {s4:.1f} GWh，同比 {pct((s4 / s8 - 1) * 100, 0)}", f"Energy storage: {s4:.1f} GWh in a year, {pct((s4 / s8 - 1) * 100, 0)}"), T("大项目什么时候交付会让单个季度大起大落，看四个季度合计更准。", "Large projects make single quarters jump about; four quarters together say more."), svg("ess", T("储能部署", "Storage")), "ess")
    qas = [(T(f"特斯拉 {y1} 年卖了多少辆车？", f"How many cars has Tesla sold in {y1}?"), T(f"前{'一二三四'[len(ys[y1]) - 1]}个季度交付 {sofar:,} 辆。{y0} 年全年是 {prev:,} 辆。", f"{sofar:,} in the first {len(ys[y1])} quarters. The whole of {y0} was {prev:,}.")),
           (T("特斯拉在欧洲卖得怎么样？", "How is Tesla doing in Europe?"), T(f"{y1} 年前 {EU['n']} 个月注册 {EU['ytd']:,} 辆，同比 {pct(EU['g'])}。", f"{EU['ytd']:,} registrations in the first {EU['n']} months of {y1}, {pct(EU['g'])}.")),
           (T("特斯拉在中国卖了多少？", "And in China?"), T(f"上海工厂 {y1} 年前 {CN['n']} 个月批发 {CN['ytd']:,} 辆，同比 {pct(CN['g'])}，其中包括出口。", f"The Shanghai plant shipped {CN['ytd']:,} in the first {CN['n']} months of {y1}, {pct(CN['g'])}, exports included.")),
           (T("下一次交付数据什么时候公布？", "When are the next figures?"), T("每个季度结束后的头两三天，一月、四月、七月和十月初。", "Two or three days after each quarter ends, early in January, April, July and October."))]
    H += faq(qas, zh)
    dv = EU["o"].get("derived") or []
    H += foot(T(f"全球交付来自特斯拉公告；欧洲来自欧洲汽车制造商协会（ACEA）" + (f"，{month(dv[0], 1)}的数字由累计值倒推" if dv else "") + "；中国来自乘联会，经 CnEVPost；美国来自 Cox Automotive。", "Worldwide figures from Tesla's releases; Europe from ACEA" + (f" ({month(dv[0], 0)} worked back from year-to-date totals)" if dv else "") + "; China from CPCA via CnEVPost; the US from Cox Automotive."),
              [("/industry/tesla/earnings.html", T("财报", "Results")), ("/industry/tesla/stock.html", T("交付公布当天股价怎么走", "How the shares react to deliveries"))], zh)
    return write(lang, BASE + "sales.html", T(f"特斯拉销量：全球、中国、欧洲、美国（{qn(q, 1)} {v / 1e4:.1f} 万辆） | 珍兴资本", f"Tesla sales: worldwide, Europe, China and the US ({v:,} in {qn(q, 0)}) | ZX Capital"),
                 T(f"特斯拉{qn(q, 1)}交付 {v:,} 辆，同比 {pct(yo)}。欧洲今年 {pct(EU['g'], 0)}，中国工厂批发 {pct(CN['g'], 0)}。每月更新，附库存变化、储能部署和下季度预估。", f"Tesla delivered {v:,} cars in {qn(q, 0)}, {pct(yo)}. Europe is {pct(EU['g'], 0)} this year, China wholesale {pct(CN['g'], 0)}. Monthly figures, inventory, storage and next-quarter estimates."), H, ch, qas, M["pday"])


# ---------------------------------------------------------------- FSD
def fsd(lang, M, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    F = C["fsd"]
    q, v = F[-1]
    yo = (v / F[-5][1] - 1) * 100
    add = [round((F[i][1] - F[i - 1][1]) * 100) for i in range(1, len(F))]
    H = head("FSD", T(f"特斯拉的辅助驾驶有 <b>{v * 100:.0f} 万</b>付费客户，一年多了 <b>{yo:.0f}%</b>。它仍然要求司机盯着路，和没有司机的 Robotaxi 是两回事。", f"Tesla's driver assistance has <b>{v:.2f} million</b> paying customers, <b>{yo:.0f}%</b> more than a year ago. The driver must still watch the road; that is not the same as a robotaxi with no driver."), T(f"{v * 100:.0f} 万", f"{v:.2f}M"), T(f"付费客户，{qn(q, 1)}", f"paying customers, {qn(q, 0)}"))
    ch = {"cust": dict(t="cols", l=[L(r[0]) for r in F], s=[dict(n=T("付费客户", "paying customers"), c="s", y=[round(r[1] * 1e6) for r in F])], f="k", lab=30, lf="k", num=[T(f"{v * 100:.0f} 万", f"{v:.2f}M"), pct(yo, 0), qn(q, zh)], sub=T("买断和订阅合计，特斯拉公布", "Purchases and subscriptions together, as reported by Tesla"))}
    share = v * 1e6 / M["cum"] * 100
    H += (f'<section class="tp"><h2 data-s="cust">{T("付费客户增长在加快" if add[-1] > add[-2] else "付费客户", "Paying customers, growing faster" if add[-1] > add[-2] else "Paying customers")}</h2><p class="sub">{T(f"最近四个季度分别增加 {"、".join(str(a) for a in add[-4:])} 万。特斯拉从 2026 年初才开始公布这个数字，所以图只有这么长。", f"The last four quarters added {", ".join(str(a * 10) for a in add[-4:])} thousand. Tesla began giving this figure only in early 2026.")}</p>' + svg("cust", T("FSD 付费客户", "FSD customers"))
          + tiles([(T("占累计交付", "Of all Teslas delivered"), f"{share:.0f}%", T(f"累计交付 {M['cum'] / 1e4:,.0f} 万辆，不少旧车硬件跑不了", f"{M['cum'] / 1e6:.1f}M delivered; many older cars lack the hardware"), ""),
                   (T("订阅收入估算", "Subscription revenue"), usd(M["fsd_rev"], zh).replace("美元", ""), T("美元一年，按一半客户每月付 99 美元算", "a year, if half the customers pay $99 a month"), ""),
                   (T("占总收入", "Of total revenue"), f"{M['fsd_rev'] / M['rev'] * 100:.1f}%", T("利润率高，但体量还小", "high margin, but still small"), ""),
                   (T("离 1,000 万还差", "Short of 10 million"), T(f"{(10 - v) * 100:.0f} 万", f"{10 - v:.2f}M"), T("这是马斯克薪酬方案的一个目标", "a goal in Musk's pay award"), "")]) + "</section>")
    st = {"on": ("可用", "Open"), "mid": ("部分", "Partly"), "soon": ("已宣布", "Announced")}
    H += sec(T("哪些地方能用", "Where it can be used"), T("各地叫法和功能不完全一样，欧洲和中国叫“特斯拉辅助驾驶”。", "Names and features vary; in Europe and China it is called Tesla Assisted Driving."),
             '<div class="mk">' + "".join(f'<div><h3>{esc(r["zh"] if zh else r["en"])}<em class="{r["st"]}">{esc(r["s_zh"] if zh else r["s_en"])}</em></h3><p>{esc(r["n_zh"] if zh else r["n_en"])}</p></div>' for r in C["fsd_markets"]) + "</div>", None, True)
    H += sec(T("多少钱", "What it costs"), "", table([T("地区", "Region"), T("价格", "Price"), T("说明", "Notes")], [[esc(r["zh"] if zh else r["en"]), esc(r["p_zh"] if zh else r["p_en"]), esc(r["n_zh"] if zh else r["n_en"])] for r in C["fsd_price"]], 3))
    H += '<section class="light"><div class="tw2"><div><h2>' + T("一路走来", "The road so far") + '</h2><ul class="nws">' + "".join(f'<li><time>{d}</time><p>{esc(a if zh else b)}</p></li>' for d, a, b in reversed(C["fsd_steps"])) + "</ul></div><div><h2>" + T("有人看着和没人看着，差在哪", "Supervised and unsupervised") + "</h2>" + table(["", T("FSD（监督版）", "FSD (Supervised)"), "Robotaxi"], [
        [T("谁负责", "Who is responsible"), T("司机", "the driver"), T("特斯拉", "Tesla")], [T("能不看路吗", "Eyes off the road"), T("不能", "no"), T("可以，乘客不用管", "yes, you are a passenger")], [T("在哪能用", "Where"), T("上面这些国家", "the countries above"), T(f"得州、佛州 {len(M['R']['cities'])} 城", f"{len(M['R']['cities'])} cities in Texas and Florida")], [T("怎么收费", "How you pay"), T("按月订阅", "monthly"), T("按次付车费", "per ride")]]) \
         + f'<p class="nt">{T("私人车主的无监督版 FSD 还没有开放。", "An unsupervised version for private owners has not been released.")}</p></div></div></section>'
    qas = [(T("FSD 多少钱一个月？", "How much is FSD a month?"), T("美国每月 99 美元，欧元区每月 99 欧元，两地都已取消买断。中国是一次性 64,000 元。", "$99 in the US and €99 in the euro area; neither sells it outright any more. In China it is a one-off CN¥64,000.")),
           (T("FSD 在中国能用吗？", "Is FSD available in China?"), T("2026 年 12 月 4 日起分批推送，名称是特斯拉辅助驾驶，支持 AI4 硬件的 10 种配置。可以脱手，但必须随时准备接管。", "A staged rollout began on 4 December 2026 as Tesla Assisted Driving, for ten configurations with AI4 hardware. Hands may come off the wheel, but the driver must be ready to take over.")),
           (T("FSD 在欧洲获批了吗？", "Is FSD approved in Europe?"), T("荷兰 2026 年 4 月先批准，约 12 个国家承认。欧盟成员国委员会 12 月 15 日投票通过，欧盟委员会预计 2027 年 1 月作正式决定。", "The Netherlands approved it in April 2026 and about 12 countries recognise that. An EU committee of member states voted in favour on 15 December; the Commission's formal decision is expected in January 2027.")),
           (T("FSD 等于无人驾驶吗？", "Is FSD driverless?"), T("不等于。卖给车主的版本要求司机全程监督，出了事故由司机负责。没有司机的只有 Robotaxi。", "No. The version sold to owners needs constant supervision and the driver is responsible. Only the robotaxis run without a driver."))]
    H += faq(qas, zh)
    H += foot(T(f"客户数来自特斯拉财报；各地开通情况和价格由人工整理，截至 {day(C['updated'], 1)}，来源有特斯拉网站、Electrek、FSD Tracker。", f"Customer numbers from Tesla's results; markets and prices compiled by hand to {day(C['updated'], 0)} from Tesla's website, Electrek and FSD Tracker."), [("/industry/tesla/robotaxi.html", "Robotaxi"), ("/industry/tesla/musk-pay.html", T("马斯克薪酬进度", "Musk's pay"))], zh)
    return write(lang, BASE + "fsd.html", T(f"特斯拉 FSD：{v * 100:.0f} 万付费客户，哪些国家能用，多少钱 | 珍兴资本", f"Tesla FSD: {v:.2f} million customers, where it works and what it costs | ZX Capital"),
                 T(f"特斯拉 FSD {qn(q, 1)}有 {v * 100:.0f} 万付费客户，同比 {pct(yo, 0)}。美国、欧洲、中国的开通进度和价格，订阅收入估算，和 Robotaxi 的区别。", f"Tesla FSD had {v:.2f} million paying customers in {qn(q, 0)}, {pct(yo, 0)}. Progress and prices in the US, Europe and China, estimated revenue, and how it differs from the robotaxis."), H, ch, qas, C["updated"])


# ---------------------------------------------------------------- results
def earnings(lang, M, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    B, S, sg_, Q = M["B"], M["S"], M["seg"], M["sq"]
    q, i = B["q"][-1], -1
    om = B["op"][i] / B["rev"][i] * 100
    ry = (B["rev"][i] / B["rev"][-5] - 1) * 100
    H = head(T("财报", "Results"), T(f"{qn(q, 1)}收入 <b>{usd(B['rev'][i], 1)}</b>，同比 {pct(ry)}；净利润 <b>{usd(B['ni'][i], 1)}</b>，同比 {pct((B['ni'][i] / B['ni'][-5] - 1) * 100, 0)}。收入稳住了，利润被研发和建厂的开支吃掉。", f"Revenue was <b>{usd(B['rev'][i], 0)}</b> in {qn(q, 0)}, {pct(ry)} on the year, and net profit <b>{usd(B['ni'][i], 0)}</b>, {pct((B['ni'][i] / B['ni'][-5] - 1) * 100, 0)}. Sales have steadied; research and new plants are eating the profit."), f"{om:.1f}%", T("营业利润率", "operating margin"))
    ch = {}
    lb = [L(x) for x in Q]
    ch["rev"] = dict(t="cols", l=lb, s=[dict(n=T("汽车", "Cars"), c="v", y=M["auto"]), dict(n=T("储能", "Energy"), c="a", y=M["energy"]), dict(n=T("服务", "Services"), c="s", y=M["serv"])], stack=1, f="m", num=[usd(B["rev"][i], zh).replace("美元", ""), pct(ry), qn(q, zh)], sub=T("季度收入，按业务", "Revenue a quarter, by business"))
    alt = {"rev": {"a": dict(s=ch["rev"]["s"], sub=ch["rev"]["sub"], num=ch["rev"]["num"]),
                   "b": dict(s=[dict(n=T("汽车", "Cars"), c="v", y=M["g_auto"]), dict(n=T("储能", "Energy"), c="a", y=M["g_energy"]), dict(n=T("服务", "Services"), c="s", y=M["g_serv"])], sub=T("季度毛利，按业务", "Gross profit a quarter, by business"), num=[usd(B["gp"][i], zh).replace("美元", ""), T("毛利", "gross profit"), qn(q, zh)])}}
    gm = lambda a, b: a / b * 100  # noqa: E731
    H += (f'<section class="tp">{ctl("rev", [("a", T("收入", "Revenue")), ("b", T("毛利", "Gross profit"))])}<h2 data-s="rev">{T("钱从哪块业务来", "Which business brings it in")}</h2>' + svg("rev", T("季度收入", "Revenue"), True, " tall")
          + tiles([(T("汽车毛利率", "Car gross margin"), f"{M['am'][-1]:.1f}%", T(f"不算卖积分，一年前 {M['am'][-5]:.1f}%", f"without credits; {M['am'][-5]:.1f}% a year ago"), ""),
                   (T("储能毛利率", "Energy gross margin"), f"{gm(M['g_energy'][-1], M['energy'][-1]):.1f}%", T(f"一年前 {gm(M['g_energy'][-5], M['energy'][-5]):.1f}%", f"{gm(M['g_energy'][-5], M['energy'][-5]):.1f}% a year ago"), ""),
                   (T("服务毛利率", "Services gross margin"), f"{gm(M['g_serv'][-1], M['serv'][-1]):.1f}%", T("维修、超充、二手车、保险", "repairs, charging, used cars, insurance"), ""),
                   (T("卖碳积分", "Regulatory credits"), usd(sg_[Q[-1]][1], zh).replace("美元", ""), T(f"一年前 {usd(sg_[Q[-5]][1], 1)}，美国取消罚款后快没了", f"{usd(sg_[Q[-5]][1], 0)} a year ago; US rule changes have all but ended them"), "")]) + "</section>")

    oms = [a / b * 100 for a, b in zip(B["op"], B["rev"])]
    gms = [a / b * 100 for a, b in zip(B["gp"], B["rev"])]
    ends = [f"{x[:4]}-{int(x[5]) * 3:02d}-{'31' if x[5] in '14' else '30'}" for x in B["q"]]
    ch["mar"] = dict(t="line", x=ends, s=[dict(n=T("毛利率", "Gross margin"), c="s", y=[jr(v) for v in gms], w=2.6), dict(n=T("营业利润率", "Operating margin"), c="a", y=[jr(v) for v in oms], w=2.6)], f="p", lo=0, num=[f"{om:.1f}%", T("营业利润率", "operating margin"), qn(q, zh)], sub=T("每季度的毛利率和营业利润率", "Gross and operating margin each quarter"))
    pk = max(range(len(oms)), key=lambda k: oms[k])
    H += sec(T(f"利润率：从 {oms[pk]:.0f}% 掉到 {om:.1f}%", f"Margins: from {oms[pk]:.0f}% to {om:.1f}%"), T(f"{qn(B['q'][pk], 1)}营业利润率是 {oms[pk]:.1f}%。之后降价、积分收入消失、研发开支翻了几倍，毛利率还有 {gms[-1]:.1f}%，但大部分花在了研发和管理上。", f"The operating margin was {oms[pk]:.1f}% in {qn(B['q'][pk], 0)}. Since then prices were cut, credits dried up and research spending multiplied. Gross margin is still {gms[-1]:.1f}%, most of it now spent below that line."), svg("mar", T("利润率", "Margins"), True), "mar", True)
    ch["ni"] = dict(t="cols", l=[L(x) for x in B["q"]], s=[dict(n=T("研发", "Research"), c="v", y=B["rd"]), dict(n=T("净利润", "Net profit"), c="a", y=B["ni"])], f="m", num=[usd(B["rd"][i], zh).replace("美元", ""), T("研发", "on research"), qn(q, zh)], sub=T("每季度研发开支和净利润", "Research spending and net profit each quarter"))
    H += sec(T(f"研发一个季度花 {usd(B['rd'][i], 1)}，是净利润的 {B['rd'][i] / B['ni'][i]:.1f} 倍", f"Research cost {usd(B['rd'][i], 0)} in the quarter, {B['rd'][i] / B['ni'][i]:.1f} times net profit"), T(f"比一年前多 {(B['rd'][i] / B['rd'][-5] - 1) * 100:.0f}%。2023 年四季度的高利润是一次性的税收入账，不是经营赚来的。", f"That is {(B['rd'][i] / B['rd'][-5] - 1) * 100:.0f}% more than a year earlier. The tall profit bar of Q4 2023 was a one-off tax gain."), svg("ni", T("研发和净利润", "Research and profit"), True), "ni")
    ch["cf"] = dict(t="cols", l=[L(x) for x in B["q"]], s=[dict(n=T("经营现金流", "Cash from operations"), c="s", y=B["ocf"]), dict(n=T("资本开支", "Capital spending"), c="p", y=B["capex"])], f="m", num=[usd(M["fcf"][i], zh).replace("美元", ""), T("自由现金流", "free cash flow"), qn(q, zh)], sub=T("每季度经营现金流和资本开支", "Cash from operations and capital spending each quarter"))
    cs = B["cash"][i] + B["sti"][i]
    H += sec(T(f"现金：一年花 {usd(sum(B['capex'][-4:]), 1)}建厂，手里还有 {usd(cs, 1)}", f"Cash: {usd(sum(B['capex'][-4:]), 0)} on plants in a year, {usd(cs, 0)} in hand"), T(f"经营现金流减去资本开支就是自由现金流，{qn(q, 1)}是 {usd(M['fcf'][i], 1)}，过去四个季度合计 {usd(sum(M['fcf'][-4:]), 1)}。公司说 2026 年全年资本开支超过 200 亿美元。", f"Cash from operations less capital spending is free cash flow: {usd(M['fcf'][i], 0)} in {qn(q, 0)} and {usd(sum(M['fcf'][-4:]), 0)} over four quarters. Tesla guides to more than $20 billion of capital spending in 2026."), svg("cf", T("现金流", "Cash flow"), True), "cf", True)

    k = range(len(B["q"]) - 1, len(B["q"]) - 9, -1)
    m = (lambda v: f"{v / 100:,.1f}") if zh else (lambda v: f"{v / 1e3:,.2f}" if abs(v) >= 100 else f"{v / 1e3:.3f}")
    H += sec(T("八个季度一览", "Eight quarters"), T("单位：亿美元", "$ billion"), table([T("季度", "Quarter"), T("收入", "Revenue"), T("毛利", "Gross"), T("营业利润", "Operating"), T("净利润", "Net"), T("每股收益", "EPS"), T("自由现金流", "Free cash flow"), T("交付", "Deliveries")],
             [[qn(B["q"][j], zh), m(B["rev"][j]), m(B["gp"][j]), m(B["op"][j]), m(B["ni"][j]), f"${B['eps'][j]:.2f}" if B["eps"][j] is not None else "—", m(M["fcf"][j]).replace("-", "−"), f"{dict((r[0], r[1]) for r in M['dl']).get(B['q'][j], 0):,}"] for j in k]))
    es, im = S.get("est") or {}, S.get("implied") or {}
    tl = []
    if es:
        a, b, c = es["0q"], es["0y"], es["+1y"]
        eq = B["q"][-1]
        nq = f"{eq[:4]}Q{int(eq[5]) + 1}" if eq[5] < "4" else f"{int(eq[:4]) + 1}Q1"
        tl = [(T(f"{qn(nq, 1)}收入", f"Revenue, {qn(nq, 0)}"), usd(a["rev"] / 1e6, zh).replace("美元", ""), T(f"{a['n']} 位分析师平均", f"average of {a['n']} analysts"), ""), (T(f"{qn(nq, 1)}每股收益", f"EPS, {qn(nq, 0)}"), f"${a['eps']:.2f}", T(f"最低 {a['eps_low']:.2f}，最高 {a['eps_high']:.2f}", f"from {a['eps_low']:.2f} to {a['eps_high']:.2f}"), ""),
              (T(f"{eq[:4]} 全年每股收益", f"EPS, {eq[:4]}"), f"${b['eps']:.2f}", T("不含股权激励等", "before stock pay and one-offs"), ""), (T(f"{int(eq[:4]) + 1} 全年每股收益", f"EPS, {int(eq[:4]) + 1}"), f"${c['eps']:.2f}", T(f"最低 {c['eps_low']:.2f}，最高 {c['eps_high']:.2f}", f"from {c['eps_low']:.2f} to {c['eps_high']:.2f}"), "")]
        H += sec(T("下一次财报：" + (day(im["earn"], 1) if im else "日期未定"), "Next results: " + (day(im["earn"], 0) if im else "no date yet")), T("分析师现在的预期。最高和最低差得很远，说明大家对特斯拉的利润没有共识。", "What analysts expect. The spread between high and low shows how little agreement there is on Tesla's profit."), tiles(tl), None, True)
    qas = [(T("特斯拉最近一季赚了多少钱？", "How much did Tesla earn last quarter?"), T(f"{qn(q, 1)}净利润 {usd(B['ni'][i], 1)}，收入 {usd(B['rev'][i], 1)}，营业利润率 {om:.1f}%。", f"{usd(B['ni'][i], 0)} of net profit on {usd(B['rev'][i], 0)} of revenue in {qn(q, 0)}, an operating margin of {om:.1f}%.")),
           (T("特斯拉哪块业务最赚钱？", "Which business is most profitable?"), T(f"按毛利率是储能，{qn(Q[-1], 1)} {gm(M['g_energy'][-1], M['energy'][-1]):.0f}%；按毛利金额还是汽车，占 {M['g_auto'][-1] / B['gp'][i] * 100:.0f}%。", f"By margin, energy, at {gm(M['g_energy'][-1], M['energy'][-1]):.0f}% in {qn(Q[-1], 0)}; by amount, cars, with {M['g_auto'][-1] / B['gp'][i] * 100:.0f}% of gross profit.")),
           (T("特斯拉有多少现金？", "How much cash does Tesla have?"), T(f"现金和短期投资合计 {usd(cs, 1)}（{qn(q, 1)}末）。", f"{usd(cs, 0)} in cash and short-term investments at the end of {qn(q, 0)}.")),
           (T("特斯拉还持有比特币吗？", "Does Tesla still hold bitcoin?"), T(f"持有。{qn(q, 1)}末账面上的数字资产是 {usd([v for v in B['btc'] if v][-1], 1)}。", f"Yes. Digital assets were on the books at {usd([v for v in B['btc'] if v][-1], 0)} at the end of {qn(q, 0)}."))]
    H += faq(qas, zh)
    H += foot(T("数据来自特斯拉提交给美国证监会的季报和年报，四季度由全年减去前三季度得到；预期来自雅虎财经。", "From Tesla's quarterly and annual reports to the SEC, with fourth quarters worked out as the year less nine months; estimates from Yahoo Finance."), [("/industry/tesla/stock.html", T("财报后股价怎么走", "How the shares react")), ("/industry/tesla/valuation.html", T("估值拆解", "What the price assumes"))], zh)
    return write(lang, BASE + "earnings.html", T(f"特斯拉财报：{qn(q, 1)}收入、利润率、各业务毛利和现金流 | 珍兴资本", f"Tesla results: {qn(q, 0)} revenue, margins, business lines and cash flow | ZX Capital"),
                 T(f"特斯拉{qn(q, 1)}收入 {usd(B['rev'][i], 1)}，净利润 {usd(B['ni'][i], 1)}，营业利润率 {om:.1f}%。{len(B['q'])} 个季度的收入、毛利、研发、现金流图表和下一次财报预期。", f"Tesla made {usd(B['ni'][i], 0)} on revenue of {usd(B['rev'][i], 0)} in {qn(q, 0)}, an operating margin of {om:.1f}%. {len(B['q'])} quarters of revenue, profit, research and cash flow, and what is expected next."), H, ch, qas, M["pday"], alt=alt)


# ---------------------------------------------------------------- the share
def stock(lang, M, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    S = M["S"]
    pr, top = M["price"], S["top"]
    H = head(T("股价与大事", "The shares"), T(f"特斯拉收在 <b>{pr:.2f} 美元</b>，今年 <b class='{cls(M['ytd'])}'>{pct(M['ytd'])}</b>，比 {day(top[0], 1)}的历史最高收盘价低 <b>{(1 - pr / top[1]) * 100:.0f}%</b>。上市以来涨了 {pr / S['weekly'][0][1]:.0f} 倍，中间有 {len(S['falls'])} 次跌掉四成以上。",
             f"Tesla closed at <b>${pr:.2f}</b>, <b class='{cls(M['ytd'])}'>{pct(M['ytd'])}</b> this year and <b>{(1 - pr / top[1]) * 100:.0f}%</b> below the record close of {day(top[0], 0)}. It has risen {pr / S['weekly'][0][1]:.0f}-fold since listing, with {len(S['falls'])} falls of more than 40% on the way."), f"${pr:,.0f}", day(M["pday"], zh))
    ch = {"px": dict(t="line", x=[r[0] for r in S["weekly"]], s=[dict(n="TSLA", c="v", y=[r[1] for r in S["weekly"]], fill=1)], f="d0", rg=1826, num=[f"${pr:,.2f}", pct(M["ytd"]), T("今年，", "this year, ") + day(M["pday"], zh)], sub=T("每周收盘价，已按拆股调整", "Weekly closes, adjusted for splits"))}
    H += f'<section class="tp">{ctl("px", [("r365", T("1 年", "1 year")), ("r1826", T("5 年", "5 years")), ("r9999", T("2010 年以来", "Since 2010")), ("log", T("对数", "Log scale"))], 1)}<h2 data-s="px">{T("股价走势", "Share price")}</h2>' + svg("px", T("股价", "Price"), False, " tall") + "</section>"

    def react(rows, cid, nm, light, ti, su):
        r = rows[-20:]
        ch[cid] = dict(t="cols", l=[L(x[0]) for x in r], s=[dict(n=T("次日涨跌", "next-day move") if cid == "er" else T("当日涨跌", "same-day move"), c="v", y=[x[2] for x in r])], f="p", lf="pc", lab=52, neg=1, notes=[day(x[1], zh) for x in r], num=[pct(r[-1][2]), "", nm + T("，", ", ") + qn(r[-1][0], zh)], sub=su)
        return sec(ti, su, svg(cid, ti), cid, light)
    E, Dl = S["earn"], S["deliv"]
    e20 = E[-20:]
    av = sum(abs(x[2]) for x in e20) / len(e20)
    dn = sum(x[2] < 0 for x in e20)
    im = S.get("implied") or {}
    w, b = min(e20, key=lambda x: x[2]), max(e20, key=lambda x: x[2])
    H += react(E, "er", T("财报后一天", "day after results"), True, T(f"财报后一天：平均波动 {av:.1f}%，{len(e20)} 次里跌了 {dn} 次", f"The day after results: {av:.1f}% on average, down {dn} times in {len(e20)}"),
               T(f"特斯拉在收盘后发财报，这里看第二天。最好的一次是 {qn(b[0], 1)}，涨 {b[2]:.1f}%；最差的是 {qn(w[0], 1)}，跌 {abs(w[2]):.1f}%。", f"Tesla reports after the close, so this is the next day. The best was {pct(b[2])} for {qn(b[0], 0)}, the worst {pct(w[2])} for {qn(w[0], 0)}.") + (T(f"下一次在 {day(im['earn'], 1, False)}前后，期权价格显示到 {day(im['exp'], 1, False)}的波动约 {im['move']:.0f}%。", f" The next is around {day(im['earn'], 0, False)}; options price in a move of about {im['move']:.0f}% by {day(im['exp'], 0, False)}.") if im else ""))
    d20 = Dl[-20:]
    H += react(Dl, "dr", T("交付数据公布", "delivery report"), False, T(f"交付数据公布：{len(d20)} 次里跌了 {sum(x[2] < 0 for x in d20)} 次", f"Delivery reports: down {sum(x[2] < 0 for x in d20)} times in {len(d20)}"), T(f"每季度头几天公布，通常在开盘前。平均波动 {sum(abs(x[2]) for x in d20) / len(d20):.1f}%。", f"They come in the first days of a quarter, usually before the open. The average move is {sum(abs(x[2]) for x in d20) / len(d20):.1f}%."))

    ys = S["years"]
    ch["yr"] = dict(t="cols", l=[y[0] if i % 1 == 0 else "" for i, y in enumerate(ys)], s=[dict(n=T("全年涨跌", "change in the year"), c="v", y=[min(y[1], 200) for y in ys])], f="p", neg=1, notes=[T(f"实际 {pct(y[1], 0)}", f"in full {pct(y[1], 0)}") if y[1] > 200 else "" for y in ys], num=[pct(M["ytd"]), "", T("今年到现在", "this year to date")],
                    sub=T("每年涨跌。2013 年涨 344%、2020 年涨 743%，图上只画到 200%", "Change each year; 2013 (+344%) and 2020 (+743%) are cut off at 200%"))
    up = sum(y[1] > 0 for y in ys)
    fl = "".join(f'<div><b class="dn">{pct(f[2], 0)}</b><p>{T(f"{month(f[0], 1)}到 {month(f[1], 1)}，", f"{month(f[0], 0)} to {month(f[1], 0)}, ")}{T(f"{month(f[3], 1)}创出新高。", f"new high in {month(f[3], 0)}.") if f[3] else T("还没有收复。", "not recovered yet.")}</p></div>' for f in sorted(S["falls"], key=lambda f: f[2]))
    H += sec(T(f"{len(ys)} 年里 {up} 年上涨，但中间很难拿住", f"Up in {up} of {len(ys)} years, but hard to hold"), ch["yr"]["sub"] + T("。", "."), svg("yr", T("年度涨跌", "Annual change")) + f'<h3 class="mt">{T("从高点跌掉四成以上的几次", "Falls of more than 40% from a high")}</h3><div class="fl">{fl}</div>', "yr", True)

    t, rt, n = S.get("target"), S.get("rating"), S["info"]
    if t and rt:
        lo, hi = t["low"], max(t["high"], pr)
        x = lambda v: (v - lo) / (hi - lo) * 100  # noqa: E731
        tot = sum(rt)
        nm = [T("强力买入", "Strong buy"), T("买入", "Buy"), T("持有", "Hold"), T("卖出", "Sell"), T("强力卖出", "Strong sell")]
        ch["tg"] = dict(t="rows", r=[dict(n=a, v=v / max(rt), t=str(v), c=c) for a, v, c in zip(nm, rt, "ssgpp")], num=[f"${t['median']:.0f}", T("目标价中位数", "median target"), T(f"最低 {lo:.0f}，最高 {t['high']:.0f} 美元", f"from ${lo:.0f} to ${t['high']:.0f}")], sub=T("分析师评级分布", "Analyst ratings"), o=dict(val=60, lab=140))
        H += sec(T(f"分析师：最低看 {lo:.0f}，最高看 {t['high']:.0f}", f"Analysts: from ${lo:.0f} to ${t['high']:.0f}"), T(f"目标价中位数 {t['median']:.0f} 美元，平均 {t['mean']:.0f} 美元。{tot} 位里 {rt[2]} 位给持有。高低差了 {t['high'] / lo:.1f} 倍，在大公司里很少见。", f"The median target is ${t['median']:.0f} and the mean ${t['mean']:.0f}. {rt[2]} of {tot} say hold. The highest is {t['high'] / lo:.1f} times the lowest, rare for a company this size."),
                 f'<div class="rng"><i style="left:{x(t["median"]):.1f}%"><span>{T("中位数", "Median")}<b>${t["median"]:.0f}</b></span></i><i class="me" style="left:{x(pr):.1f}%"><span>{T("现价", "Price")}<b>${pr:.0f}</b></span></i><em>${lo:.0f}</em><em>${hi:.0f}</em></div>' + bars([(a, "", v / max(rt), v, c) for a, v, c in zip(nm, rt, "ssgpp")]), "tg")
    ds = (n["short"] / n["short_prev"] - 1) * 100
    H += sec(T("谁拿着特斯拉", "Who holds it"), "", tiles([(T("内部人", "Insiders"), f"{n['insider'] * 100:.1f}%", T("主要是马斯克", "mostly Musk"), ""), (T("机构", "Institutions"), f"{n['inst'] * 100:.0f}%", T("多数大公司在七成以上，特斯拉散户多", "most big companies are above 70%; Tesla has many small holders"), ""),
             (T("做空", "Sold short"), f"{n['short_pct'] * 100:.1f}%", T(f"{n['short'] / 1e4:,.0f} 万股，比上月{'多' if ds > 0 else '少'} {abs(ds):.0f}%（{day(n['short_day'], 1, False)}）", f"{n['short'] / 1e6:.1f}M shares, {abs(ds):.0f}% {'more' if ds > 0 else 'fewer'} than the month before ({day(n['short_day'], 0, False)})"), ""), (T("总股数", "Shares"), f"{n['shares'] / 1e8:.1f} 亿" if zh else f"{n['shares'] / 1e9:.2f}bn", T("包括马斯克还没归属的限制性股票", "including Musk's unvested restricted stock"), "")]), None, True)
    qas = [(T("特斯拉历史最高价是多少？", "What is Tesla's all-time high?"), T(f"收盘价最高是 {top[1]:.2f} 美元，{day(top[0], 1)}。现在比它低 {(1 - pr / top[1]) * 100:.0f}%。", f"The highest close is ${top[1]:.2f}, on {day(top[0], 0)}. The price is {(1 - pr / top[1]) * 100:.0f}% below it.")),
           (T("财报后特斯拉一般涨还是跌？", "Does Tesla rise or fall after results?"), T(f"最近 {len(e20)} 次里涨 {len(e20) - dn} 次、跌 {dn} 次，平均波动 {av:.1f}%，方向没有规律。", f"It rose {len(e20) - dn} times and fell {dn} in the last {len(e20)}, moving {av:.1f}% on average, with no reliable direction.")),
           (T("特斯拉分红吗？", "Does Tesla pay a dividend?"), T("不分红，上市以来没有派过息。", "No. It has never paid one."))]
    H += faq(qas, zh)
    H += foot(T(f"股价、分析师和持股数据来自雅虎财经，截至 {day(M['pday'], 1)}；财报和交付日期来自美国证监会文件；预期波动按本站期权数据算。", f"Prices, analysts and holdings from Yahoo Finance to {day(M['pday'], 0)}; report dates from SEC filings; the implied move from our own options data."),
              [("/stock/TSLA.html", T("技术指标和更多数据", "Technical indicators and more")), ("https://usoption.zxcapitalgroup.com/", T("TSLA 期权收益率", "TSLA option yields"))], zh)
    return write(lang, BASE + "stock.html", T("特斯拉股价：财报后涨跌、历年表现、分析师目标价 | 珍兴资本", "Tesla shares: moves after results, year by year, analyst targets | ZX Capital"),
                 T(f"特斯拉 TSLA 收 {pr:.2f} 美元，今年 {pct(M['ytd'])}。最近 {len(e20)} 次财报后平均波动 {av:.1f}%，历年涨跌、大跌记录、分析师目标价和做空比例。", f"TSLA closed at ${pr:.2f}, {pct(M['ytd'])} this year. It moved {av:.1f}% on average after its last {len(e20)} results. Annual returns, big falls, analyst targets and short interest."), H, ch, qas, M["pday"])


# ----------------------------------------------------------------
def markets(D, M):
    """China and Europe: months so far this year and the change on the same months of last year."""
    c, e = D["china"], D["europe"]
    y = c["months"][-1][:4]
    d = dict(zip(c["months"], c["wholesale"]))
    ms = [m for m in c["months"] if m[:4] == y]
    now, was = sum(d[m] for m in ms), sum(d.get(f"{int(y) - 1}{m[4:]}", 0) for m in ms)
    M["CN"] = dict(o=c, n=len(ms), ytd=now, g=(now / was - 1) * 100)
    M["EU"] = dict(o=e, n=int(e["months"][-1][5:]), ytd=e["ytd"], ytd0=e["ytd_prev"], g=(e["ytd"] / e["ytd_prev"] - 1) * 100)


def main():
    g.OUT = ROOT
    rd = lambda *a: json.load(open(os.path.join(ROOT, *a), encoding="utf-8"))  # noqa: E731
    D, C = rd("data", "tesla.json"), rd("content", "tesla.json")
    cr = rd("assets", "industry", "credits.json")["cybercab"]
    M = figures(D, C)
    M["X"] = D["crash"]
    markets(D, M)
    out = []
    for lang in ("en", "zh"):
        out.append(overview(lang, M, C, cr))
        out += [f(lang, M, C) for f in (robotaxi, valuation, pay, sales, fsd, earnings, stock)]
    print("wrote", len(out), "Tesla pages")


if __name__ == "__main__":
    main()
