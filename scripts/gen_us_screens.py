# -*- coding: utf-8 -*-
"""US stock screens: /us/screens/ and one page per screen, in both languages.

    python scripts/gen_us_screens.py             # after gen_us_stocks.py, once per trading day
    python scripts/gen_us_screens.py --offline   # pages again from data/us_screen.json, nothing downloaded

us_factors.py works out the figures, us_rules.py holds the screens. data/us_screen.json keeps the figures of the day so
that the next day can say why a stock came in or left; data/us_picks.json keeps those changes for eight trading days.
Nothing is written when the day and the scripts are the same as last time.
"""
import datetime as dt
import json
import os
import re
import statistics
import sys

import fresh
import gen_us_stocks as us
import seo
import us_factors
import zx_ui as ui
from us_rules import RULES, f, peg, r40

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://zxcapitalgroup.com"
DATA, PICKS = os.path.join(ROOT, "data", "us_screen.json"), os.path.join(ROOT, "data", "us_picks.json")
esc = ui.esc
KEEP = 8
CARD = {"buyback": (0, 1, 4), "cash-flow": (3, 9), "quality": (0, 1, 2), "garp": (0, 1, 5), "rule-of-40": (0, 3), "low-pe": (0, 1, 3), "dividend": (0, 1, 3), "momentum": (1, 2, 9)}   # conditions named on the card; 9 = the ranking
YEARS = (1, 3, 5, 10)
SINCE = {"SPGP": "2019-06-21"}       # the fund followed another index before that day
FUND = {"PKW": ("Invesco BuyBack Achievers", "一年里股本净减少 5% 以上的公司", "companies whose share count fell 5% or more in a year"),
        "COWZ": ("Pacer US Cash Cows 100", "罗素 1000 里自由现金流收益率最高的 100 家", "the 100 highest free cash flow yields in the Russell 1000"),
        "QUAL": ("iShares MSCI USA Quality Factor", "ROE 高、利润稳、负债低的公司", "high return on equity, steady profits and low debt"),
        "SPGP": ("Invesco S&P 500 GARP", "标普 500 里增长快、估值和质量合格的约 75 家", "about 75 growing S&P 500 companies that pass a value and quality test"),
        "NOBL": ("ProShares S&P 500 Dividend Aristocrats", "连续 25 年以上涨分红的标普 500 公司", "S&P 500 companies with 25 years or more of rising dividends"),
        "MTUM": ("iShares MSCI USA Momentum Factor", "过去半年到一年涨势最强的大中型公司", "large and mid-sized companies with the strongest gains over 6 and 12 months"),
        "SPY": ("SPDR S&P 500", "标普 500 指数", "the S&P 500 index")}


# ---------------------------------------------------------------- download
def prices(tick, asof):
    """({ticker: (days, adjusted, closes)}, {fund: [% a year over 1, 3, 5, 10 years]}, {ticker: splits}) up to asof."""
    import yfinance as yf
    today, out, sp = dt.date.fromisoformat(asof), {}, {}
    syms = [us.yahoo(t) for t in tick]
    for i in range(0, len(syms), 120):
        df = yf.download(syms[i:i + 120], start=(today - dt.timedelta(days=4 * 366)).isoformat(), auto_adjust=False, actions=True, progress=False, group_by="ticker")
        for s, t in zip(syms[i:i + 120], tick[i:i + 120]):
            try:
                p = df[s][["Close", "Adj Close", "Stock Splits"]].dropna(subset=["Close", "Adj Close"])
            except KeyError:
                continue
            p = p[p.index <= asof]
            if len(p) < 15:
                continue
            sp[t] = [(k.strftime("%Y-%m-%d"), float(v)) for k, v in p["Stock Splits"].items() if v and v == v]
            p = p.iloc[-270:]
            out[t] = ([k.strftime("%Y-%m-%d") for k in p.index], [float(v) for v in p["Adj Close"]], [float(v) for v in p["Close"]])
    df = yf.download(list(FUND), start=today.replace(year=today.year - 10, day=1).isoformat() if today.month > 1 else f"{today.year - 11}-12-01",
                     auto_adjust=True, progress=False)["Close"]
    ret = {}
    for t in FUND:
        s = df[t].dropna()
        s = s[s.index <= asof]
        row = []
        for y in YEARS:
            day = us.stock_page._minus(today, y).isoformat()
            b = s[s.index <= day]
            row.append(round(((float(s.iloc[-1]) / float(b.iloc[-1])) ** (1 / y) - 1) * 100, 1) if len(b) and day >= SINCE.get(t, "") and (dt.date.fromisoformat(day) - b.index[-1].date()).days < 8 else None)
        ret[t] = row
    return out, ret, sp


# ---------------------------------------------------------------- the lists and what changed
def pick(r, F):
    """(stocks in order, [(condition number, how many are left)])"""
    left, n = F, []
    for _name, test, _fig, _v in r["steps"]:
        left = [x for x in left if test(x)]
        n.append(len(left))
    return sorted(left, key=r["key"]), n


def why(r, c, A, B, ranks):
    """What changed for stock c between the figures A (before) and B, as (zh, en)."""
    a, b = A.get(c), B.get(c)
    if not a:
        return "新加入股票池", "new to the pool"
    if not b:
        return "移出股票池", "left the pool"
    for _name, test, nm, v in r["steps"]:
        if bool(test(a)) != bool(test(b)):
            for n in (0, 1, 2):      # more decimals when the two would print the same
                p, q = v(a, n), v(b, n)
                if p != q:
                    break
            return f"{nm[0]} {p} → {q}", f"{nm[1]} {p} → {q}"
    p, q = (x.get(c, "—") for x in ranks)
    return f"排名 {p} → {q}", f"rank {p} → {q}"


def record(asof, full, F, F0, d0):
    """Put today's lists into data/us_picks.json and return the days kept, newest first."""
    st = json.load(open(PICKS, encoding="utf-8")) if os.path.exists(PICKS) else {"last": None, "prev": None, "days": []}
    if st["last"] and asof < st["last"]["d"]:
        return st["days"]
    L = {r["id"]: [x["c"] for x in full[r["id"]][:r.get("top")]] for r in RULES}
    new = not st["last"] or asof > st["last"]["d"]
    base = st["last"] if new else st["prev"]
    st["last"], st["prev"] = {"d": asof, "lists": L}, base
    if base:
        A, B = ({x["c"]: x for x in G or ()} for G in (F0 if d0 == base["d"] else None, F))
        nm = {**{c: (x["zh"], x["en"]) for c, x in A.items()}, **{c: (x["zh"], x["en"]) for c, x in B.items()}}
        kept = {} if new else {(k, x[0]): x for d in st["days"][:1] for box in ("in", "out") for k, xs in d[box].items() for x in xs}
        day = {"d": asof, "p": base["d"], "in": {}, "out": {}}
        for r in RULES:
            k, o, n = r["id"], base["lists"].get(r["id"]), L[r["id"]]
            if o is None:
                continue
            ranks = [{x["c"]: i for i, x in enumerate(pick(r, list(G.values()))[0], 1)} for G in (A, B)]
            for box, cs in (("in", [c for c in n if c not in o]), ("out", [c for c in o if c not in n])):
                day[box][k] = [kept.get((k, c)) or [c, *nm.get(c, (c, c)), *(why(r, c, A, B, ranks) if A else ("", ""))] for c in cs]
        st["days"] = ([day] + [d for d in st["days"] if d["d"] != asof])[:KEEP]
    json.dump(st, open(PICKS, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return st["days"]


# ---------------------------------------------------------------- figures and names
COL = {"cut": ("股本减少", "Shares retired"), "sh3": ("三年股本变化", "Shares, 3 yrs"), "by": ("回购占市值", "Buyback yield"), "bo": ("回购占所赚现金", "Buyback / cash earned"),
       "rg": ("收入增速", "Revenue growth"), "rg3": ("三年收入年均", "Revenue, 3 yrs a year"), "ng": ("利润增速", "Profit growth"), "ng3": ("三年利润年均", "Profit, 3 yrs a year"),
       "pe": ("市盈率", "P/E"), "fpe": ("预期市盈率", "Forward P/E"), "r1y": ("近一年", "1 year"), "fy": ("现金流收益率", "FCF yield"), "fm": ("现金流占收入", "FCF margin"),
       "mc": ("市值", "Market value"), "nm": ("净利率", "Net margin"), "roe": ("ROE", "ROE"), "de": ("负债/净资产", "Debt / equity"), "peg": ("PEG", "PEG"),
       "r40": ("两项相加", "Total"), "pep": ("市盈率分位", "P/E percentile"), "yrs": ("连涨年数", "Years raised"), "dy": ("股息率", "Yield"),
       "payout": ("分红占利润", "Payout"), "mom": ("动量", "Momentum"), "hi": ("离一年高点", "From 1-yr high"), "ma": ("离 200 日线", "From 200-day")}
FMT = {"cut": (1, "%"), "sh3": (1, "%"), "by": (1, "%"), "bo": (0, "%"), "pe": (1, ""), "fpe": (1, ""), "fy": (1, "%"), "fm": (0, "%"), "nm": (1, "%"), "roe": (0, "%"), "de": (0, "%"), "peg": (2, ""),
       "r40": (0, "%"), "pep": (0, "%"), "dy": (1, "%"), "payout": (0, "%")}


def money(v, zh):
    """Market value given in millions of dollars."""
    if zh:
        return f"{v / 1e6:.2f} 万亿" if v >= 1e6 else f"{v / 100:,.0f} 亿"
    return f"${v / 1e6:.2f}T" if v >= 1e6 else f"${v / 1e3:.0f}B" if v >= 1e4 else f"${v / 1e3:.1f}B"


def value(k, x, zh):
    """(number to sort by, text)"""
    v = {"cut": lambda: -x["sh1"], "peg": lambda: peg(x), "r40": lambda: r40(x)}.get(k, lambda: x[k])()
    if v is None:
        return None, "—"
    if k == "yrs":
        n = f"{v}+" if v >= 40 else str(v)           # the price feed goes back about forty years
        return v, n + (" 年" if zh else "")
    if k == "mc":
        return v, money(v, zh)
    d, u = FMT.get(k, (0 if abs(v) >= 100 else 1, "%"))
    return v, f(v, d, u, k not in FMT)


def name(x, zh):
    if zh:
        return us.gen_leaders.sp(x["zh"])
    return us.gen_leaders.SHORT.get(x["c"]) or re.sub(r",? (Inc\.?|Corp\.?|Corporation|plc|N\.V\.)$| \(The\)$|-[AB]$", "", re.sub(r" \(Class [ABC]\)", "", x["en"]))


def sector(x, zh):
    return us.SEC_ZH.get(x["sec"], "其他") if zh else x["sec"] or "Other"


def day_name(d, zh):
    return f"{int(d[5:7])} 月 {int(d[8:])} 日" if zh else "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(d[5:7]) - 1] + f" {int(d[8:])}"


def median(xs, k):
    v = [x[k] for x in xs if x[k] is not None]
    return statistics.median(v) if v else None


# ---------------------------------------------------------------- pieces of a page
def tabs(cur, C, k):
    p = "/zh" if k == 0 else ""
    return (f'<nav class="sg st" aria-label="{("选股策略", "Screens")[k]}"><a href="{p}/us/screens/"{"" if cur else " class=on aria-current=page"}>{("全部策略", "All screens")[k]}</a>'
            + "".join(f'<a href="{p}/us/screens/{r["id"]}.html"{" class=on aria-current=page" if r["id"] == cur else ""}>{r["n"][k]}<span class="n">{C[r["id"]]}</span></a>' for r in RULES) + "</nav>")


def moved(day, rid, k):
    """The newest day's changes as one sentence for the opening."""
    a, b = day["in"][rid], day["out"][rid]
    d = day_name(day["p"], k == 0)
    if not a and not b:
        return (f"和 {d}相比，名单没有变化。", f"No change since {d}.")[k]
    if k == 0:
        s = lambda v, xs: f"{v} {len(xs)} 只（{'、'.join(x[1] for x in xs[:3])}{'等' if len(xs) > 3 else ''}）" if xs else f"没有{v}"  # noqa: E731
        return f"和 {d}相比，{s('新进', a)}，{s('调出', b)}。"
    s = lambda v, xs: f"{len(xs)} {v} ({', '.join(x[0] for x in xs[:3])}{' and others' if len(xs) > 3 else ''})" if xs else f"none {v}"  # noqa: E731
    return f"Since {d}, {s('came in', a)} and {s('left', b)}."


def change(rid, days, k):
    """One panel per trading day, the newest open."""
    days = [d for d in days if rid in d["in"]]
    if not days:
        return ""
    zh, p = k == 0, "/zh" if k == 0 else ""

    def col(cap, xs, c):
        li = "".join(f'<li><a href="{p}/stock/{x[0]}.html"><b>{esc(x[1] if zh else x[0])}</b></a><span>{esc(x[3 + k])}</span></li>' for x in xs)
        return f'<div class="{c}"><h3>{cap}<b class="n">{len(xs)}</b></h3>' + (f"<ul>{li}</ul>" if xs else f'<p>{("没有", "None")[k]}</p>') + "</div>"
    btn = pan = ""
    for i, d in enumerate(days):
        a, b = d["in"][rid], d["out"][rid]
        n = " ".join(filter(None, (f"+{len(a)}" if a else "", f"−{len(b)}" if b else ""))) or "0"
        btn += f'<button type="button"{" class=on" if i == 0 else ""} data-v="{i}">{day_name(d["d"], False) if k else d["d"][5:]}<span class="n">{n}</span></button>'
        body = (f'<div class="io">{col(("新进", "Came in")[k], a, "i")}{col(("调出", "Left")[k], b, "o")}</div>' if a or b
                else f'<p class="none">{(day_name(d["d"], True) + "名单没有变化。", "No change on " + day_name(d["d"], False) + ".")[k]}</p>')
        pan += f'<div class="pn"{" hidden" if i else ""}>{body}</div>'
    return (f'<section class="chg" id="chg"><div class="hd"><div><h2>{("名单变动", "What changed")[k]}</h2><p class="sub">{("每天和前一个交易日比，写着是哪一项条件变了。", "Each day against the trading day before, with the condition that changed.")[k]}</p></div>'
            f'<div class="sg" id="dy">{btn}</div></div>{pan}</section>')


def spark(c, r1y):
    q = [v for v in c[-253:]][::-10][::-1]
    if len(q) < 8:
        return ""
    lo, hi = min(q), max(q)
    d = "L".join(f"{i * 100 / (len(q) - 1):.0f} {25 - (v - lo) / ((hi - lo) or 1) * 22:.0f}" for i, v in enumerate(q))
    return f'<svg class="{us.cls(r1y) or ""}" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true"><path d="M{d}"/></svg>'


def table(r, rows, line, new, k):
    zh, p, bar = k == 0, "/zh" if k == 0 else "", r["cols"][0]
    top = max(value(bar, x, zh)[0] or 0 for x in rows) or 1
    th = "".join(f'<th{" class=k" if c == bar else ""}><button type="button">{COL[c][k]}</button></th>' for c in r["cols"] if c != "r1y")
    out = (f'<thead><tr><th>#</th><th>{("公司", "Company")[k]}</th>{th}<th class="s">{("近一年走势", "Past year")[k]}</th><th><button type="button">{COL["r1y"][k]}</button></th></tr></thead><tbody>')
    for i, x in enumerate(rows, 1):
        tds = ""
        for c in r["cols"]:
            if c == "r1y":
                tds += f'<td class="s">{line.get(x["c"], "")}</td>'
            v, t = value(c, x, zh)
            num = "" if v is None else f"{v:.6g}"
            if c == bar:
                tds += f'<td class="k" data-v="{num}"><i style="width:{max(v or 0, 0) / top * 100:.0f}%"></i><b>{t}</b></td>'
            else:
                cl = us.cls(v) if c == "r1y" else ""
                tds += f'<td data-v="{num}"{f" class={cl}" if cl else ""}>{t}</td>'
        s = sector(x, zh)
        out += (f'<tr data-i="{esc(s)}"><td>{i}</td><td><a href="{p}/stock/{x["c"]}.html"><b>{esc(name(x, zh))}{f"<em>{('新进', 'New')[k]}</em>" if x["c"] in new else ""}</b><small>{x["c"]}　{esc(s)}</small></a></td>{tds}</tr>')
    return f'<div class="tw"><table id="ls">{out}</tbody></table></div>'


def points(r, rows, F, k):
    """Every stock on the map: [ticker, label, x, y, value in $100m, picked, name]; the picked last, best on top."""
    m, on = r["map"], {x["c"]: i for i, x in enumerate(rows)}
    out = []
    for x in F:
        a, b = m["x"](x), m["y"](x)
        if a is None or b is None or m.get("pool") and not m["pool"](x):
            continue
        if x["c"] in on or m["xd"][0] <= a <= m["xd"][1] and m["yd"][0] <= b <= m["yd"][1]:
            out.append([x["c"], name(x, True) if k == 0 else x["c"], round(a, 2), round(b, 2), round(x["mc"] / 100), int(x["c"] in on), name(x, k == 0)])
    return sorted(out, key=lambda q: (q[5], -on.get(q[0], 0), -q[4]))


def shape(r, rows, k):
    """The map's axes, area and lines in one language."""
    m, L = r["map"], lambda t: t if isinstance(t, str) else t[k]
    z, th = m["zone"], [[t[0], L(t[1]), *t[2:]] if t[0] == "l" else [t[0], t[1], L(t[2])] for t in m["th"]]
    if z == "cut":                                 # the cut is a rank, so the edge moves with the day
        if r["id"] == "momentum":
            c = min(x["mom"] for x in rows)
            z = [[-25, c], [None, c], [None, None], [-25, None]]
            th.append(["y", c, (f"第 {len(rows)} 名 {c:.0f}%", f"No. {len(rows)}: {c:.0f}%")[k]])
        else:
            c = min(x["fy"] for x in rows)
            z = [[c, 0], [None, 0], [None, None], [c, None]]
            th.append(["x", c, (f"第 {len(rows)} 名 {c:.1f}%", f"No. {len(rows)}: {c:.1f}%")[k]])
    return dict(xd=m["xd"], yd=m["yd"], xlog=m.get("xlog", 0), xl=m["xl"][k], yl=m["yl"][k], xu=m["xu"], yu=m["yu"], zone=z, th=th)


def funds(ids, ret, k):
    """Yearly returns of the funds that follow the same idea, next to the S&P 500. ids: [(fund, screen or None)]"""
    zh, p = k == 0, "/zh" if k == 0 else ""
    spy = ret["SPY"]
    th = "".join(f"<th>{(f'近 {y} 年' if y > 1 else '近一年', f'{y} years' if y > 1 else '1 year')[k]}</th>" for y in YEARS)
    tr = ""
    for t, r in ids:
        v = "".join(f'<td class="n{" w" if t != "SPY" and x is not None and s is not None and x > s else ""}">{f(x, 1, "%", True)}</td>' for x, s in zip(ret[t], spy))
        lab = f'<a href="{p}/us/screens/{r["id"]}.html"><b>{r["n"][k]}</b></a>' if r else f'<b>{("标普 500", "S&amp;P 500")[k] if t == "SPY" else t}</b>'
        tr += f'<tr{" class=spy" if t == "SPY" else ""}><th>{lab}<small>{t if r or t == "SPY" else ""}{"" if t == "SPY" else us.gen_leaders.sp(("，买" if r else "买") + FUND[t][1]) if zh else (": " if r else "") + FUND[t][2]}</small></th>{v}</tr>'
    return f'<div class="tw"><table class="fd"><thead><tr><td></td>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


# ---------------------------------------------------------------- one screen
def page(r, k, S):
    lang, zh, p, rid = ("zh", "en")[k], k == 0, ("/zh", "")[k], r["id"]
    T = lambda a, b: a if zh else b  # noqa: E731
    F, asof, C, days = S["F"], S["asof"], S["counts"], S["days"]
    rows, left = S["lists"][rid], S["left"][rid]
    n, pool, path, full = len(rows), len(F), f"{p}/us/screens/{rid}.html", r["full"][k]
    val = lambda x: v if isinstance(v := r["val"](x), str) else v[k]  # noqa: E731
    top3 = T("、", ", ").join(f"{name(x, zh)}{T('（', ' (')}{val(x)}{T('）', ')')}" for x in rows[:3])
    if r.get("top"):
        first = T(f"截至 {asof} 收盘，{pool} 只美股里有 {left[-1]} 只满足基本条件，这里列出排名最前的 {n} 只。{r['by'][0]}的三只是{top3}。",
                  f"At the {asof} close, {left[-1]} of {pool} US stocks met the basic conditions; these are the first {n}. {r['by'][1]}: {top3}.")
    else:
        first = T(f"截至 {asof} 收盘，{pool} 只美股里有 {n} 只符合全部条件。" + (f"{r['by'][0]}的三只是{top3}。" if n >= 3 else ""),
                  f"At the {asof} close, {n} of {pool} US stocks met every condition. " + (f"{r['by'][1]}: {top3}." if n >= 3 else ""))
    rules = T("；", "; ").join(s[0][k] for s in r["steps"])
    desc = first + T(f"条件：{rules}。", f" Conditions: {rules}.")
    today = days[0] if days and days[0]["d"] == asof and rid in days[0]["in"] else None
    if today:
        first += T("", " ") + moved(today, rid, k)
    title = T(f"美股{full}选股：{n} 只，每个交易日更新 | 珍兴资本", f"{full}: {n} US stocks, updated daily | ZX Capital")
    m = shape(r, rows, k)
    b = (f'<main class="scn us"><header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T("美股", "US")}</a> <span>/</span> '
         f'<a href="{p}/us/screens/">{T("选股策略", "Stock screens")}</a> <span>/</span> <span>{esc(full)}</span></div>'
         f'<div class="ht"><div><h1>{esc(full)}</h1><p class="sub">{esc(first)}</p></div>'
         f'<p class="big"><b class="n">{n}</b><span>{T(f"只入选<br>{pool} 只里选出", f"stocks picked<br>from {pool}")}</span></p></div>{tabs(rid, C, k)}</header>')
    b += change(rid, days, k)
    b += (f'<section class="mp"><div class="lgd"><span><i class="p1"></i>{T("入选", "Picked")}</span><span><i class="p0"></i>{T("没入选", "Not picked")}</span><span>{T("圆越大，市值越大", "Larger circle, larger company")}</span></div>'
          f'<div id="mp" role="img" aria-label="{esc(m["xl"])}{T("与", " and ")}{esc(m["yl"])}"><canvas></canvas></div>'
          f'<p class="nt">{T("每个圆是一只股票，点圆看数据和个股页。没入选又超出坐标范围的不画，超出范围的入选股画在边上。", "Each circle is a stock; click one for its figures and page. Picked stocks beyond the axes are drawn on the edge, others beyond them are left out.")}</p></section>')
    steps = [(T("股票池", "The pool"), pool)] + [(s[0][k], c) for s, c in zip(r["steps"], left)] + ([(r["rank"][k], n)] if r.get("top") else [])
    ol = "".join(f'<li{" class=z" if i == len(steps) - 1 else ""}><span>{esc(t)}</span><i style="width:{max(c / pool * 100, .4):.1f}%"></i><b class="n">{c}</b></li>' for i, (t, c) in enumerate(steps))
    b += (f'<section class="fn"><div><h2>{T(f"{pool} 只怎么剩下 {n} 只", f"How {pool} became {n}")}</h2><p class="sub">{T("条件从上到下逐条加上，右边是还剩几只。", "Conditions are added from top to bottom; on the right, how many are left.")}</p><ol>{ol}</ol></div>'
          f'<div class="hw"><h3>{T("怎么用", "The idea")}</h3><p>{esc(r["how"][k])}</p><h3>{T("要注意", "Take care")}</h3><p>{esc(r["warn"][k])}</p></div></section>')
    if r["etf"]:
        e = S["ret"][r["etf"]]
        got = [(y, x, s) for y, x, s in zip(YEARS, e, S["ret"]["SPY"]) if x is not None]
        win = [y for y, x, s in got if x > s]
        yy = lambda ys: T("、", ", ").join(map(str, ys))  # noqa: E731
        say = (T("这几段时间都没有跑赢标普 500。", "It trailed the S&P 500 over every one of these periods.") if not win else
               T("这几段时间都跑赢了标普 500。", "It beat the S&P 500 over every one of these periods.") if len(win) == len(got) else
               T(f"其中近 {yy(win)} 年跑赢标普 500，其余没有跑赢。", f"It beat the S&P 500 over {yy(win)} year{'s' if win != [1] else ''} and trailed over the rest."))
        b += (f'<section class="fds"><h2>{T("用这个思路的基金，成绩怎么样", "How a fund with the same idea has done")}</h2><p class="sub">'
              + T(f"{r['etf']}（{FUND[r['etf']][0]}）的思路相近，但规则和本页不完全一样。{say}", f"{r['etf']} ({FUND[r['etf']][0]}) follows a similar idea, though not the same rules as this page. {say}")
              + f'</p>{funds([(r["etf"], None), ("SPY", None)], S["ret"], k)}<p class="nt">{T("年均回报，含分红再投资，已扣基金费用。", "Return a year with dividends reinvested, after fund fees.")}'
              + (T(" SPGP 从 2019 年 6 月起才用现在的指数，更早的不列。", " SPGP has followed its present index since June 2019; earlier years are left out.") if r["etf"] == "SPGP" else "") + "</p></section>")
    if rows:
        vs = ""
        for lab, key, d, u, sg in ((T("市盈率", "P/E"), "pe", 1, "", 0), (T("收入增速", "Revenue growth"), "rg", 1, "%", 1), (T("净利率", "Net margin"), "nm", 1, "%", 0), (T("股息率", "Yield"), "dy", 1, "%", 0), (T("近一年涨跌", "Past year"), "r1y", 1, "%", 1)):
            vs += f'<tr><th>{lab}</th><td class="n">{f(median(rows, key), d, u, sg)}</td><td class="n">{f(median(F, key), d, u, sg)}</td></tr>'
        cnt = {}
        for x in rows:
            cnt[sector(x, zh)] = cnt.get(sector(x, zh), 0) + 1
        cnt = sorted(cnt.items(), key=lambda t: (-t[1], t[0]))
        bars = "".join(f'<div><span>{esc(a)}</span><i style="width:{c / cnt[0][1] * 100:.0f}%"></i><b class="n">{c}</b></div>' for a, c in cnt)
        b += (f'<section class="light cmp"><div><h2>{T("入选股和全部比", "Picked against the pool")}</h2><p class="sub">{T("都是中位数，一半公司比它高，一半比它低。", "Medians: half the companies are above, half below.")}</p>'
              f'<table class="vs"><thead><tr><td></td><td>{T("入选", "Picked")}</td><td>{T("全部", "Pool")}</td></tr></thead><tbody>{vs}</tbody></table></div>'
              + (f'<div><h2>{T("集中在哪些行业", "Which sectors")}</h2><p class="sub">{T("入选公司的行业分布。", "Picked companies by sector.")}</p><div class="ib">{bars}</div></div>' if len(cnt) > 1 else "") + '</section>')
        chips = "".join(f'<button type="button" data-v="{esc(a)}">{esc(a)} {c}</button>' for a, c in cnt[:7] if c > 1 and len(cnt) > 1)
        b += (f'<section class="lst"><div class="hd"><div><h2>{T("入选名单", "The list")}</h2><p class="sub">{T(r["by"][0] + "的排在前面，点表头可以换排序。", r["by"][1] + " first; click a heading to sort by it.")}</p></div>'
              + (f'<div class="sg" id="ig"><button type="button" class="on" data-v="">{T("全部", "All")} {n}</button>{chips}</div>' if chips else "") + '</div>'
              + table(r, rows, S["line"], {x[0] for x in today["in"][rid]} if today else (), k) + '<button type="button" class="more" id="more" hidden></button>')
    else:
        b += f'<section class="lst"><p class="none">{T("这一天没有符合条件的股票。", "No stock met the conditions on this day.")}</p>'
    b += (f'<p class="nt">{note(asof, pool, zh)}</p></section></main>')
    ld = seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path},
                [(T("首页", "Home"), f"{p}/"), (T("美股", "US"), f"{p}/us/"), (T("选股策略", "Stock screens"), f"{p}/us/screens/"), (full, path)], (), asof)
    ui.page(lang, title, desc[:150] if zh else desc if len(desc) < 160 else desc[:157] + "…", path, b, "uscreen", dict(m, p=points(r, rows, F, k)), current="/us/", ld=ld, css=("screen.css",))


def note(asof, pool, zh):
    return (f"按 {asof} 收盘价计算，每个交易日更新。股票池是标普 500 和纳斯达克 100 的成分股，加上台积电、阿里巴巴等常被关注的公司，共 {pool} 只，同一家公司的两类股票只算一次。收入、利润、现金流和股本取自公司提交给美国证监会的财报，按最近四个季度合计，现金流再和雅虎财经核对；市盈率、ROE、负债和分析师预期来自雅虎财经。不提交季报的外国公司缺少部分数据，有些策略选不到它们。名单只是候选，仅供研究参考，不构成投资建议。"
            if zh else f"As of the {asof} close, updated every trading day. The pool is the S&amp;P 500 and Nasdaq-100 plus others people follow, such as TSMC and Alibaba: {pool} companies, each counted once whatever its share classes. Revenue, profit, cash flow and share counts come from company filings with the SEC, over the last four quarters, with cash flow checked against Yahoo Finance; P/E, return on equity, debt and estimates also come from Yahoo Finance. Foreign companies that file no quarterly reports lack some figures and are missing from some screens. The lists are starting points for research, not investment advice.")


# ---------------------------------------------------------------- all screens together
def overview(k, S):
    lang, zh, p = ("zh", "en")[k], k == 0, ("/zh", "")[k]
    T = lambda a, b: a if zh else b  # noqa: E731
    F, asof, C, path = S["F"], S["asof"], S["counts"], f"{p}/us/screens/"
    hit = {}
    for i, r in enumerate(RULES):
        for x in S["lists"][r["id"]]:
            hit[x["c"]] = hit.get(x["c"], 0) | 1 << i
    X = {x["c"]: x for x in F}
    order = sorted(hit, key=lambda c: (-bin(hit[c]).count("1"), -X[c]["mc"]))
    best = [X[c] for c in order[:3]]
    say = T("、", ", ").join(f"{name(x, zh)}{T('（', ' (')}{bin(hit[x['c']]).count('1')}{T(' 个）', ')')}" for x in best)
    multi = sum(bin(v).count("1") >= 3 for v in hit.values())
    lede = T(f"截至 {asof} 收盘，{len(F)} 只美股里有 {len(hit)} 只至少入选一个策略，{multi} 只同时入选三个以上。入选最多的是{say}。",
             f"At the {asof} close, {len(hit)} of {len(F)} US stocks passed at least one of eight screens and {multi} passed three or more. Most often picked: {say}.")
    title = T("美股选股策略：回购、现金流、高质量、动量等 8 种，每个交易日更新 | 珍兴资本", "US stock screener: 8 strategies from buybacks to momentum, updated daily | ZX Capital")
    b = (f'<main class="scn us ov"><header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T("美股", "US")}</a> <span>/</span> <span>{T("选股策略", "Stock screens")}</span></div>'
         f'<div class="ht"><div><h1>{T("美股选股策略", "US stock screens")}</h1><p class="sub">{esc(lede)}</p></div>'
         f'<p class="big"><b class="n">{len(RULES)}</b><span>{T(f"个策略<br>{len(F)} 只股票", f"strategies<br>{len(F)} stocks")}</span></p></div>{tabs("", C, k)}</header>')
    today = S["days"][0] if S["days"] and S["days"][0]["d"] == asof else None
    b += '<section class="light cds" data-noshare><div class="stg">'
    for r in RULES:
        up, dn = (len(today[x].get(r["id"], [])) for x in ("in", "out")) if today else (0, 0)
        mv = " ".join(filter(None, (T(f"新进 {up}", f"+{up}") if up else "", T(f"调出 {dn}", f"−{dn}") if dn else "")))
        cond = T("，", "; ").join(r["rank"][k] if i == 9 else r["steps"][i][0][k] for i in CARD[r["id"]])
        b += (f'<a href="{p}/us/screens/{r["id"]}.html"><b>{C[r["id"]]}<small>{T("只", "stocks")}</small>{f"<small>{mv}</small>" if mv else ""}</b><h3>{r["full"][k]}</h3><p>{esc(cond)}</p>'
              f'<p class="ex">{esc(T("、", ", ").join(name(x, zh) for x in S["lists"][r["id"]][:3]))}</p></a>')
    b += "</div></section>"
    b += (f'<section class="mix"><div class="hd"><div><h2>{T("把策略叠加起来", "Combine the screens")}</h2><p class="sub">{T("点下面的策略，只留下同时入选的股票。不点的时候，按入选的策略数量排。", "Pick screens to keep only the stocks that passed all of them. With none picked, stocks passing the most come first.")}</p></div></div>'
          '<div class="mk" id="mk">' + "".join(f'<button type="button" data-v="{i}" aria-pressed="false">{r["n"][k]}</button>' for i, r in enumerate(RULES)) + "</div>"
          '<p class="ct" id="ct" aria-live="polite"></p>'
          f'<div class="tw"><table id="mx"><thead><tr><th>{T("公司", "Company")}</th>' + "".join(f"<th>{r['n'][k]}</th>" for r in RULES)
          + f'<th>{T("市盈率", "P/E")}</th><th>{T("近一年", "1 year")}</th></tr></thead><tbody></tbody></table></div><button type="button" class="more" id="more" hidden></button></section>')
    ids = [(r["etf"], r) for r in RULES if r["etf"]] + [("SPY", None)]
    ten = [(ret, r) for t, r in ids[:-1] for ret in [S["ret"][t]] if ret[3] is not None]
    beat = [r["n"][k] for ret, r in ten if ret[3] > S["ret"]["SPY"][3]]
    say = T(f"有十年数据的 {len(ten)} 只里，" + (f"跑赢标普 500 的有 {len(beat)} 只：{'、'.join(beat)}。" if beat else "没有一只跑赢标普 500。"),
            f"Of the {len(ten)} with ten years behind them, " + (f"{len(beat)} beat the S&P 500: {', '.join(beat)}." if beat else "none beat the S&P 500."))
    b += (f'<section class="fds"><h2>{T("同类基金过去的成绩", "How funds with the same ideas have done")}</h2><p class="sub">{T("每个思路都有基金在做，规则和本站不完全一样，但能看出这类方法长期管不管用。", "Funds run most of these ideas. Their rules differ from ours, but they show how each approach has worked over time. ")}{esc(say)}</p>'
          f'{funds(ids, S["ret"], k)}<p class="nt">{T("年均回报，含分红再投资，已扣基金费用。标亮的是跑赢标普 500 的。SPGP 从 2019 年 6 月起才用现在的指数，更早的不列。40 法则和估值低位没有规则相近的基金。", "Return a year with dividends reinvested, after fund fees. Highlighted figures beat the S&amp;P 500. SPGP has followed its present index since June 2019; earlier years are left out. No fund comes close to the rule of 40 or low-against-history screens.")}</p></section>')
    qa = [(T("这些策略能直接照着买吗？", "Can I simply buy what a screen picks?"),
           T("不能。它们是把几千条财务数据按固定条件过滤一遍，得到一份值得细看的名单。上面的基金成绩说明，同样的思路长期也不一定跑赢标普 500。", "No. A screen filters financial figures by fixed conditions and leaves a list worth a closer look. The fund returns above show that the same ideas do not always beat the S&P 500 over time.")),
          (T("哪个策略最好？", "Which screen is best?"),
           T("要看你想要什么。想要现金回报，看分红连涨和回购大户；想要便宜，看现金牛和估值低位；想要成长，看合理价成长和 40 法则；愿意频繁调仓，看动量。", "It depends on what you want. For cash returned to holders, dividend growth and buybacks; for low prices, cash cows and low against history; for growth, GARP and the rule of 40; for those willing to trade often, momentum.")),
          (T("名单多久更新一次？", "How often do the lists change?"), T("每个交易日收盘后重算一遍。股价和估值每天变，收入、现金流和股本在公司发新财报后更新。每个策略页都写着哪些股票新进、哪些调出，是哪一项条件变了。", "They are worked out again after every trading day. Prices and valuations move daily; revenue, cash flow and share counts change when a company reports. Each page shows which stocks came in, which left, and the condition that changed.")),
          (T("为什么有些公司没有数据？", "Why do some companies lack figures?"), T("台积电、阿里巴巴这类外国公司在美国不提交季报，查不到按季度的现金流和股本，所以进不了回购大户、现金牛这些策略。", "Foreign companies such as TSMC and Alibaba file no quarterly reports in the US, so their quarterly cash flow and share counts are not available and they cannot enter screens such as buybacks or cash cows."))]
    b += f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in qa) + f'</div><p class="nt">{note(asof, len(F), zh)}</p></section></main>'
    D = dict(m=[[c, name(X[c], zh), sector(X[c], zh), hit[c], X[c]["pe"], X[c]["r1y"]] for c in order], n=[r["n"][k] for r in RULES])
    ld = seo.ld({"@type": "CollectionPage", "name": title.split(" | ")[0], "description": lede, "url": DOMAIN + path},
                [(T("首页", "Home"), f"{p}/"), (T("美股", "US"), f"{p}/us/"), (T("选股策略", "Stock screens"), path)], qa, asof)
    ui.page(lang, title, lede[:150] if zh else lede if len(lede) < 160 else lede[:157] + "…", path, b, "uscreen", D, current="/us/", ld=ld, css=("screen.css",))


def write(asof, F, line, ret, days):
    ui.g.OUT = ROOT
    S = dict(F=F, asof=asof, line=line, ret=ret, days=days, lists={}, left={}, counts={})
    for r in RULES:
        rows, S["left"][r["id"]] = pick(r, F)
        S["lists"][r["id"]] = rows[:r.get("top")]
        S["counts"][r["id"]] = len(S["lists"][r["id"]])
    for k in (0, 1):
        overview(k, S)
        for r in RULES:
            page(r, k, S)
    return S


def main():
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    mark = fresh.look("gen_us_screens.py", "us_rules.py", "us_factors.py", "../assets/zx/uscreen.js", "../assets/zx/uscreen.css")
    if "--offline" in sys.argv:
        days = json.load(open(PICKS, encoding="utf-8"))["days"]
        S = write(old["asof"], old["F"], old["line"], old["ret"], days)
    else:
        d = json.load(open(os.path.join(ROOT, "data", "us_stocks.json"), encoding="utf-8"))
        asof = d["asof"]
        if old and (asof < old["asof"] or asof == old["asof"] and old["look"] == mark and old["src"] == d["fetched_utc"][:10]) and not os.environ.get("REBUILD"):
            print(f"US screens: nothing new after {old['asof']}")
            return
        Q = json.load(open(os.path.join(ROOT, "data", "us_quarters.json"), encoding="utf-8"))
        uni = [dict(u) for u in d["universe"] + us.EXTRA]
        for u in uni:
            u["cik"] = u.get("cik") or us.CIK.get(u["t"])
        px, ret, sp = prices([u["t"] for u in uni], asof)
        F = us_factors.factors(d, Q, us_factors.kept(uni, Q, sp, dt.date.today()), px)
        if len(F) < 500 or sum(x["sh1"] is not None for x in F) < 350:
            sys.exit(f"US screens: only {len(F)} stocks with figures; keeping the old pages")
        full = {r["id"]: pick(r, F)[0] for r in RULES}
        days = record(asof, full, F, old.get("F"), old.get("asof"))
        top = [dict(id=r["id"], n=len(L), name=r["n"], top=[[name(x, z) for x in L[:3]] for z in (True, False)]) for r in RULES for L in [full[r["id"]][:r.get("top")]]]   # for the US hub, zx_hub.py
        used = {x["c"]: x["r1y"] for r in RULES for x in full[r["id"]][:r.get("top")]}
        line = {c: spark(px[c][1], v) for c, v in used.items()}
        json.dump(dict(asof=asof, look=mark, src=d["fetched_utc"][:10], ret=ret, top=top, F=F, line=line, fetched_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")),
                  open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        S = write(asof, F, line, ret, days)
    print(f"US screens ({S['asof']}, {len(S['F'])} stocks): " + ", ".join(f"{k} {v}" for k, v in S["counts"].items()))


if __name__ == "__main__":
    main()
