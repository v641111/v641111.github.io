# -*- coding: utf-8 -*-
"""The individual US stock page in the new design (assets/zx/stock.css, stock.js).

gen_us_stocks.py calls write() per ticker and language. Every sentence and figure
is written into the HTML here; the script only draws the charts, from the compact
series pack() makes: ten years of weekly closes plus one year of daily ones.
"""
import bisect
import datetime as dt
import math
import re
import statistics

import zx_ui as ui
import seo
import us_segments

g, esc = ui.g, ui.esc
DOMAIN = "https://zxcapitalgroup.com"
SPAN = {"zh": {1: "一年", 2: "两年", 3: "三年", 4: "四年", 5: "五年", 6: "六年", 7: "七年", 8: "八年", 9: "九年", 10: "十年"},
        "en": {1: "one year", 2: "two years", 3: "three years", 4: "four years", 5: "five years", 6: "six years", 7: "seven years", 8: "eight years", 9: "nine years", 10: "ten years"}}


def _iso(d):
    return d.strftime("%Y-%m-%d")


def _minus(d, y=0, m=0):
    k = d.year * 12 + d.month - 1 - y * 12 - m
    for day in range(d.day, 27, -1):
        try:
            return dt.date(k // 12, k % 12 + 1, day)
        except ValueError:
            pass
    return dt.date(k // 12, k % 12 + 1, min(d.day, 28))


def sig(v):
    """Five significant digits: enough for a chart, short in the file."""
    v = float(f"{v:.5g}")
    return int(v) if v == int(v) else v


def history(df, spy, per=252):
    """Every figure that needs the daily series, once per ticker (both languages use it)."""
    c = [float(x) for x in df["Close"]]
    a = [float(x) for x in df["Adj Close"]]
    D = [_iso(x) for x in df.index]
    sd = [_iso(x) for x in spy.index]
    sv = [float(x) for x in spy["Adj Close"]]
    b = [sv[max(0, bisect.bisect_right(sd, d) - 1)] for d in D]
    n, end = len(D), dt.date.fromisoformat(D[-1])

    def base(day):
        """Index of the last close on or before `day`; None when the stock is younger."""
        i = bisect.bisect_right(D, day.isoformat()) - 1
        return i if i >= 0 else None
    at = {"1m": base(_minus(end, m=1)), "6m": base(_minus(end, m=6)), "1y": base(_minus(end, 1)), "3y": base(_minus(end, 3)),
          "5y": base(_minus(end, 5)), "10y": base(_minus(end, 10)), "ytd": base(dt.date(end.year - 1, 12, 31))}
    if at["10y"] is None and (end - dt.date.fromisoformat(D[0])).days > 3630:
        at["10y"] = 0        # the download starts on the first trading day inside the ten years
    st = dict(end=D[-1], price=c[-1], chg=(c[-1] / c[-2] - 1) * 100, n=n, start=D[0], at=at,
              yrs=(end - dt.date.fromisoformat(D[0])).days / 365.25)
    for k, i in at.items():
        st["r" + k] = None if i is None else (a[-1] / a[i] - 1) * 100
        st["s" + k] = None if i is None else (b[-1] / b[i] - 1) * 100
    k = at["5y"]
    st["cagr"] = ((a[-1] / a[k]) ** .2 - 1) * 100 if k is not None else None
    i1 = at["1y"] or 0
    st["hi"], st["lo"] = max(c[i1:]), min(c[i1:])
    lr = [math.log(y / x) for x, y in zip(a[max(1, n - per) - 1:], a[max(1, n - per):])]
    st["vol"] = statistics.pstdev(lr) * math.sqrt(per) * 100 if len(lr) > 60 else None
    pk, pi, mdd = 0, 0, (0, 0, 0)
    for i, v in enumerate(a):
        if v > pk:
            pk, pi = v, i
        if v / pk - 1 < mdd[0]:
            mdd = (v / pk - 1, pi, i)
    rec = next((D[i] for i in range(mdd[2], n) if a[i] >= a[mdd[1]]), None)
    st.update(mdd=mdd[0] * 100, mdd_peak=D[mdd[1]], mdd_trough=D[mdd[2]], mdd_rec=rec, dd_now=(a[-1] / max(a) - 1) * 100)
    yl, ml = {}, {}
    for i, d in enumerate(D):
        yl[d[:4]] = i
        ml[d[:7]] = i
    ys, ms = sorted(yl), sorted(ml)
    st["years"] = [[y, round((a[yl[y]] / a[yl[p]] - 1) * 100, 1), round((b[yl[y]] / b[yl[p]] - 1) * 100, 1)] for p, y in zip(ys, ys[1:])][-10:]
    mr = [a[ml[y]] / a[ml[p]] - 1 for p, y in zip(ms, ms[1:])]
    st["up_m"], st["n_m"] = sum(x > 0 for x in mr), len(mr)

    # ---- chart series
    def ser(idx):
        ds = [dt.date.fromisoformat(D[i]) for i in idx]
        gaps, keep = [], [idx[0]]
        last = ds[0]
        for i, d in zip(idx[1:], ds[1:]):
            k = (d - last).days
            if k > 9:                      # one digit per gap; a halt longer than that is left out of the drawing
                raise ValueError(f"gap of {k} days before {d}")
            gaps.append(str(k))
            keep.append(i)
            last = d
        o = dict(s=D[idx[0]], k="".join(gaps), a=[sig(a[i] * c[-1] / a[-1]) for i in keep], b=[sig(b[i]) for i in keep])
        pr = [sig(c[i]) for i in keep]
        if pr != o["a"]:
            o["p"] = pr
        return o
    wk = {}
    for i, d in enumerate(D):
        wk[dt.date.fromisoformat(d).isocalendar()[:2]] = i
    keep = sorted(set(wk.values()) | {0} | {at[k] for k in ("3y", "5y", "10y") if at[k] is not None})
    st["w"] = ser(keep)
    st["d"] = ser(list(range(i1, n)))
    st["ix"] = {"3y": keep.index(at["3y"]) if at["3y"] is not None else None, "5y": keep.index(at["5y"]) if at["5y"] is not None else None}
    st["_"], st["_a"] = (D, c), a
    return st


def pe_history(st, q, splits, pe_now):
    """Daily price over the EPS public that day: percentile, median, extremes."""
    e = (q or {}).get("e")
    if not e:
        return None
    f = 1.0
    for d, r in splits:                    # splits since the filings were last read
        if d > q["s"]:
            f *= r
    e = [[d, round(v / f, 4)] for d, v in e]
    D, c = st["_"]
    k = [x[0] for x in e]
    vals, loss, n = [], 0, 0
    first = None
    for d, p in zip(D, c):
        i = bisect.bisect_right(k, d) - 1
        if i < 0 or (dt.date.fromisoformat(d) - dt.date.fromisoformat(k[i])).days > 200:
            continue
        first = first or d
        n += 1
        if e[i][1] > 0:
            vals.append(p / e[i][1])
        else:
            loss += 1
    i = bisect.bisect_right(k, D[-1]) - 1
    now = c[-1] / e[i][1] if i >= 0 and e[i][1] > 0 else None
    if len(vals) < 500 or n < .8 * (bisect.bisect_right(D, D[-1]) - bisect.bisect_left(D, first)):
        return None
    if (now is None) != (not pe_now) or (now and abs(now / pe_now - 1) > .25):
        return None                        # disagrees with the quoted figure: show neither guess
    v = sorted(vals)
    span = max(1, min(10, round((dt.date.fromisoformat(D[-1]) - dt.date.fromisoformat(first)).days / 365.25)))
    start = max(0, bisect.bisect_right(k, D[0]) - 1)
    return dict(e=e[start:], now=round(now, 1) if now else None, md=round(v[len(v) // 2], 1), lo=round(v[0], 1), hi=round(v[-1], 1),
                below=bisect.bisect_left(v, now) / len(v) * 100 if now else None, span=span, loss=loss / n * 100)


def _num(v, d=0):
    return f"{v:,.{d}f}"


def _ym(s, zh):
    d = dt.date.fromisoformat(s)
    return f"{d.year} 年 {d.month} 月" if zh else f"{d:%B %Y}"


def _bar(title, text, at, tick, ends):
    at = max(0, min(100, at))
    return (f'<div><h2>{title}</h2><p>{text}</p><div class="bar">' + (f'<u style="left:{tick:.1f}%"></u>' if tick is not None else "")
            + f'<i style="left:{at:.1f}%"></i></div><div class="en n">' + "".join(f"<em>{x}</em>" for x in ends) + "</div></div>")


def ranges(st, T, since=None):
    """The time spans the price chart offers: what stock.js needs, the buttons, the one to open with."""
    since = since or T("上市以来", "since listing")
    rg = [("1m", T("1 月", "1M"), T("近一个月", "past month")), ("6m", T("半年", "6M"), T("近半年", "past six months")), ("1y", T("1 年", "1Y"), T("近一年", "past year")),
          ("3y", T("3 年", "3Y"), T("近三年", "past three years")), ("5y", T("5 年", "5Y"), T("近五年", "past five years"))]
    R, btn = {}, []
    i1 = st["at"]["1y"] or 0
    for k, lab, words in rg:
        i = st["at"][k]
        if i is None:
            continue
        R[k] = [words, "d", i - i1] if k in ("1m", "6m", "1y") else [words, "w", st["ix"][k]]
        btn.append((k, lab))
    n10 = round(st["yrs"])
    if st["at"]["10y"] is not None:
        R["10y"] = [T("近十年", "past ten years"), "w", 0]
        btn.append(("10y", T("10 年", "10Y")))
    elif st["yrs"] > .6 and not (st["at"]["5y"] is not None and st["yrs"] < 5.3):
        R["all"] = [since, "w", 0]
        btn.append(("all", since[:1].upper() + since[1:]))
    if not R:
        R["all"] = [since, "d", 0]
        btn.append(("all", since[:1].upper() + since[1:]))
    r0 = "1y" if "1y" in R else btn[-1][0]
    return R, btn, r0


def risk(st, nm, T, cls, pcm, bn=None, proxy=("标普 500 用 SPY 代表。", " SPY stands in for the S&P 500."), income=("回报都含股息，", "Returns include dividends; data start")):
    """The worst fall, the distance from the high and the calendar years, against the benchmark bn."""
    if st["yrs"] <= .5:
        return ""
    bn = bn or T("标普 500", "the S&P 500")
    mdd = abs(st["mdd"])
    if st["mdd_rec"]:
        m = max(1, round((dt.date.fromisoformat(st["mdd_rec"]) - dt.date.fromisoformat(st["mdd_peak"])).days / 30.44))
        h2 = T(f"最惨的一次跌了 {mdd:.0f}%，{m} 个月才回到原位", f"The worst fall was {mdd:.0f}%, and it took {m} month{'s' if m > 1 else ''} to get back")
    else:
        h2 = T(f"最惨的一次跌了 {mdd:.0f}%，到现在还没回到原位", f"The worst fall was {mdd:.0f}%, not yet recovered")
    same = st["mdd_peak"][:7] == st["mdd_trough"][:7]
    if same:
        sub = T(f"高点和低点都在 {_ym(st['mdd_peak'], True)}。", f"Peak and trough both came in {_ym(st['mdd_peak'], False)}.")
    else:
        sub = T(f"从 {_ym(st['mdd_peak'], True)}跌到 {_ym(st['mdd_trough'], True)}。", f"From {_ym(st['mdd_peak'], False)} to {_ym(st['mdd_trough'], False)}.")
    sub += T("现在就在最高点。", " It is at its high now.") if st["dd_now"] > -.05 else T(f"现在离前高 <b class=\"n {cls(st['dd_now'])}\">{pcm(st['dd_now'])}</b>。", f" Now <b class=\"n {cls(st['dd_now'])}\">{pcm(st['dd_now'])}</b> from the high.")
    if st["vol"]:
        sub += T(f"近一年的波动率是 {st['vol']:.0f}%，", f" One-year volatility is {st['vol']:.0f}%; ") + T(f"过去 {st['n_m']} 个月里有 {st['up_m']} 个月上涨。", f"it rose in {st['up_m']} of the past {st['n_m']} months.")
    yrs = (f'<div><h3>{T("每年的回报", "Return by year")}</h3><p>{T(f"彩色是{nm}，灰线是{bn}。", f"Bars are {esc(nm)}, pale lines {bn}.")}</p><svg class="c" id="yr" role="img" aria-label="{T(f"每年回报，与{bn}对比", f"Return by year against {bn}")}"></svg></div>') if st["years"] else ""
    out = (f'<section style="padding-top:0"><h2>{h2}</h2><p class="sub">{sub}</p><div class="two"><div><h3>{T("离前高有多远", "Distance from the high")}</h3><p>{T(f"0% 表示正在创新高，蓝线是{bn}。", f"0% is a new high; the blue line is {bn}.")}</p>'
             f'<svg class="c" id="dd" role="img" aria-label="{T("距历史高点的跌幅", "Fall from the high")}"></svg></div>{yrs}</div><p class="nt">'
             + T(f"{income[0]}数据从 {_ym(st['start'], True)}开始。{proxy[0]}曲线按周收盘价画。过去的表现不代表未来。", f"{income[1]} in {_ym(st['start'], False)}.{proxy[1]} Lines use weekly closes. Past results do not predict future ones.") + "</p></section>")
    return out


def period(a, b, zh):
    """"2026 年 1–9 月": fiscal periods start and end near a month's edge, so days round to the nearer month."""
    a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    a += dt.timedelta(days=16 if a.day > 15 else 0)
    b -= dt.timedelta(days=10 if b.day < 10 else 0)
    if zh:
        return f"{a.year} 年 {a.month}–{b.month} 月" if a.year == b.year and a.month != b.month else f"{b.year} 年 {b.month} 月" if a.year == b.year else f"{a.year} 年 {a.month} 月到 {b.year} 年 {b.month} 月"
    return f"{a:%b}–{b:%b %Y}" if a.year == b.year and a.month != b.month else f"{b:%b %Y}" if a.year == b.year else f"{a:%b %Y}–{b:%b %Y}"


def growth(v, zh):
    """A change in words short enough for a table cell; beyond +300% as a multiple."""
    return "—" if v is None else (f"{v / 100 + 1:.0f} 倍" if zh else f"{v / 100 + 1:.0f}×") if v > 300 else f"{v:+.0f}%".replace("-", "−")


def business(seg, what, spot, t, T, zh, us, p):
    """Where the revenue comes from, and for followed companies the case for and against. -> (html, sentence)"""
    R = us_segments.rows(seg, zh, t) if seg else []
    R = R if len(R) > 1 else []
    say, left = "", ""
    if R:
        top = next(x for x in R if x[0] not in ("其他", "Other"))
        fx = us_segments.load()["fx"]
        rate = 1 if seg["cur"] == "USD" else fx[seg["cur"]][-1][1] if seg["cur"] in fx else None
        up = (seg["tot"] / seg["ptot"] - 1) * 100 if seg.get("ptot") and seg["ptot"] > 0 else None
        fast = max((x for x in R if x[2] is not None and x[1] >= 5 and x[0] not in ("其他", "Other")), key=lambda x: x[2], default=None)
        h2 = (T(f"{top[1]:.0f}% 的收入来自{top[0]}", f"{top[1]:.0f}% of revenue comes from {top[0]}") if top[1] >= 50 else
              T(f"最大的收入来源是{top[0]}，占 {top[1]:.0f}%", f"The largest source of revenue is {top[0]}, at {top[1]:.0f}%"))
        if not zh:           # "comes from online marketing services", but "from iPhone" and "from Google Search"
            w = top[0].split()
            if len(w) > 1 and w[0][1:].islower() and all(x.islower() or not x[0].isalpha() for x in w[1:]):
                h2 = h2.replace(top[0], top[0][0].lower() + top[0][1:])
        pe = period(seg["start"], seg["end"], zh)
        sub = T(f"{pe}", f"{pe}: ") + (T(f"收入 {us.money(seg['tot'] / rate, True)}", f"revenue of {us.money(seg['tot'] / rate, False)}") if rate else T("收入", "revenue"))
        if up is not None and abs(up) < 300:
            sub += T(f"，比一年前{'多' if up >= 0 else '少'} {abs(up):.0f}%", f", {'up' if up >= 0 else 'down'} {abs(up):.0f}% on a year earlier")
        sub += T("。", ".")
        if sum(x[2] is not None for x in R) > 1 and fast and fast[2] > 5 and (up is None or fast[2] > up + 5):
            sub += T(f"长得最快的是{fast[0]}，" + (f"是一年前的 {fast[2] / 100 + 1:.0f} 倍。" if fast[2] > 300 else f"多了 {fast[2]:.0f}%。"),
                     f" The fastest growth is in {fast[0]}, " + (f"{fast[2] / 100 + 1:.0f} times a year ago." if fast[2] > 300 else f"up {fast[2]:.0f}%."))
        say = h2 + T("。", ". ") + sub
        mx = max(x[1] for x in R)
        left = (f'<div><h2>{esc(h2)}</h2><p class="sub">{esc(sub)}</p><div class="mo n"><div class="h"><span>{T("业务", "Business")}</span><u></u><b>{T("占收入", "Share")}</b><em>{T("比一年前", "YoY")}</em></div>'
                + "".join(f'<div><span>{esc(a)}</span><u><i style="width:{max(1, v / mx * 100):.0f}%"></i></u><b>{v:.0f}%</b><em class="{us.cls(c) if c is not None and abs(c) >= .5 else ""}">{growth(c, zh)}</em></div>' for a, v, c, _ in R)
                + "</div>")
        nt = [T("来自公司最新一期财报。", "From the company's latest report.")]
        if sum(x[1] for x in R) > 102.5:
            nt.append(T("各项加起来超过 100%，因为没有扣掉部门之间的内部交易或返利。", " Shares pass 100% because sales between divisions, or rebates, are not taken off."))
        if seg["cur"] != "USD" and rate:
            nt.append(T(f"原始货币是{us.CUR_ZH.get(seg['cur'], seg['cur'])}，按最新汇率折成美元。", f" Reported in {seg['cur']}, converted at the latest rate."))
        left += f'<p class="nt">{"".join(nt)}</p></div>'
    right = ""
    if what and len(what) == 6:
        k = 0 if zh else 1
        chips = "".join(f'<a href="{p}/us/leaders/{a}.html#{b}">{esc(n)}<b>{T("龙" + "一二三"[i], f"No. {i + 1}")}</b></a>' for a, b, n, i in ((a, b, n[k], i) for a, b, n, i in spot))
        right = (f'<div class="er"><h3>{T("优势", "Strengths")}</h3><p>{esc(what[2 + k])}</p><h3>{T("风险", "Risks")}</h3><p>{esc(what[4 + k])}</p>'
                 + (f'<h3>{T("所在龙头榜", "Where it ranks")}</h3><div class="ch">{chips}</div>' if chips else "") + "</div>")
    if not left and not right:
        return "", ""
    if not left:
        left = f'<div><h2>{T("优势和风险", "Strengths and risks")}</h2></div>'
    return f'<section class="biz{"" if right else " one"}" id="biz">{left}{right}</section>', say


def write(lang, u, z, inf, st, peers, d, names, pe, qtr, coin, extra, us, by_pe, seg=None, what=None, spot=()):
    """us is gen_us_stocks (its formatters and labels); by_pe the sector's price-earnings ratios, sorted."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    t, show = u["t"], u.get("show") or u["t"]
    path = f"{p}/stock/{t}.html"
    nm = us.name_of(u, z, zh)
    pc, money, cls = us.pc, us.money, us.cls
    pcm = lambda v, k=1: pc(v, k).replace("-", "−")  # noqa: E731
    sec = u["sec"]
    secl = (us.SEC_ZH.get(sec, sec) if zh else sec) if sec else None
    ind = (z or {}).get("ind") if zh else (u.get("sub") or inf.get("industry"))
    price, mcap = st["price"], inf.get("marketCap")
    tpe, fpe = inf.get("trailingPE"), inf.get("forwardPE")
    dy = inf["dividendRate"] / price * 100 if inf.get("dividendRate") else None
    tgt, nan = inf.get("targetMeanPrice"), inf.get("numberOfAnalystOpinions")
    up = (tgt / price - 1) * 100 if tgt else None
    emp = inf.get("fullTimeEmployees") or (z or {}).get("emp")
    founded = str(u.get("founded") or (z or {}).get("found") or extra.get("founded") or "")[:4]
    founded = founded if re.fullmatch(r"\d{4}", founded) else None
    hq = u.get("hq") or ", ".join(x for x in (inf.get("city"), inf.get("state") or inf.get("country")) if x)
    idx = [x for x in (T("标普 500", "S&P 500") if "sp" in u["idx"] else None, T("纳斯达克 100", "Nasdaq-100") if "ndx" in u["idx"] else None) if x]
    stale = inf.get("_d") and inf["_d"] < d["today"]
    when = st["end"]
    asof = dt.date.fromisoformat(when)
    r1, s1 = st["r1y"], st["s1y"]

    # ---- company paragraph, also the search description
    bits = []
    if zh:
        s = f"{nm}（{show}）" + (f"是{'和'.join(idx)} 成分股" if idx else "是美股上市公司") + (f"，属于{secl}板块" + (f"（{ind}）" if ind else "") if secl else "")
        if hq:
            bits.append(f"总部位于 {hq}")
        if founded:
            bits.append(f"成立于 {founded} 年")
        if emp:
            bits.append(f"员工约 {emp / 1e4:.1f} 万人" if emp >= 1e4 else f"员工约 {emp:,} 人")
        s += "".join("，" + x for x in bits) + f"。最近收盘价 {price:,.2f} 美元" + (f"，市值约 {money(mcap, True)}" if mcap else "")
        if tpe:
            s += f"，过去 12 个月市盈率 {tpe:.1f} 倍" + (f"、预期市盈率 {fpe:.1f} 倍" if fpe and fpe > 0 else "")
        s += "。"
        if r1 is not None:
            s += f"近一年股价{'涨' if r1 >= 0 else '跌'} {abs(r1):.1f}%（含分红），同期标普 500 {'涨' if s1 >= 0 else '跌'} {abs(s1):.1f}%。"
        if tgt and nan:
            s += f"{nan} 位分析师的平均目标价 {tgt:,.2f} 美元，较现价{'高' if up >= 0 else '低'} {abs(up):.1f}%。"
        if dy:
            s += f"按过去一年的派息，股息率约 {dy:.2f}%。"
    else:
        s = f"{nm} ({show}) is " + (f"in the {' and '.join(idx)}" if idx else "a US-listed company") + (f", in the {secl} sector" + (f" ({ind})" if ind else "") if secl else "")
        if hq:
            bits.append(f"headquartered in {hq}")
        if founded:
            bits.append(f"founded in {founded}")
        if emp:
            bits.append(f"about {emp:,} employees")
        s += "".join(", " + x for x in bits) + f". Last close ${price:,.2f}" + (f", market cap about {money(mcap, False)}" if mcap else "")
        if tpe:
            s += f", trailing P/E {tpe:.1f}" + (f", forward P/E {fpe:.1f}" if fpe and fpe > 0 else "")
        s += ". "
        if r1 is not None:
            s += f"Over the past year the stock returned {r1:+.1f}% with dividends, against {s1:+.1f}% for the S&P 500. "
        if tgt and nan:
            s += f"The average target of {nan} analysts is ${tgt:,.2f}, {abs(up):.1f}% {'above' if up >= 0 else 'below'} the price. "
        if dy:
            s += f"On the last year's dividends it yields about {dy:.2f}%."
    story = s.strip()
    one = what[0 if zh else 1] if what else ""
    biz, earns = business(seg, what, spot, t, T, zh, us, p)
    title = T(f"{nm}（{show}）美股股价、市盈率、股息率与分析师目标价 | 珍兴资本", f"{nm} ({show}) Stock Price, P/E Ratio, Dividend Yield & Analyst Targets | ZX Capital")

    # ---- first screen
    H = [f'<header><div class="bcr"><a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/us/">{T("美股", "US")}</a><span>/</span><a href="{p}/stock/list/">{T("全部个股", "All stocks")}</a></div>']
    R, btn, r0 = ranges(st, T)
    H.append(f'<div class="top"><div><h1>{esc(nm)}<span>{show}</span></h1>' + (f'<p class="wt">{esc(one)}</p>' if one else "") + f'<div class="pr n"><b>${price:,.2f}</b><span class="{cls(st["chg"])}">{pcm(st["chg"], 2)}</span></div>'
             f'<p class="ah" id="ah">{T(f"{asof.month} 月 {asof.day} 日收盘价", f"Close of {asof:%b} {asof.day}, {asof.year}")}</p></div>'
             f'<div class="cx"><div class="lg n" id="lg"></div><div class="sg n" id="sg">' + "".join(f'<button data-v="{k}"{" class=on" if k == r0 else ""}>{x}</button>' for k, x in btn) + "</div></div></div>"
             f'<svg class="c" id="pc" role="img" aria-label="{esc(T(f"{nm}股价走势，与标普 500 对比", f"{nm} share price against the S&P 500"))}"></svg><div class="rl">')
    lo, hi = st["lo"], st["hi"]
    H.append(_bar(T("过去一年的价格区间" if st["at"]["1y"] is not None else "上市以来的价格区间", "52-week range" if st["at"]["1y"] is not None else "Range since listing"),
                  T(f"离最高点 {pcm((price / hi - 1) * 100)}，离最低点 {pcm((price / lo - 1) * 100)}", f"{pcm((price / hi - 1) * 100)} from the high, {pcm((price / lo - 1) * 100)} from the low"),
                  (price - lo) / ((hi - lo) or 1) * 100, None, [T(f"最低 {lo:,.2f}", f"Low {lo:,.2f}"), "", T(f"最高 {hi:,.2f}", f"High {hi:,.2f}")]))
    x_ = lambda v: f"{v:.1f}" if v < 1000 else f"{v:,.0f}"  # noqa: E731
    if pe and pe["now"]:
        sp = SPAN[lang][pe["span"]]
        b = pe["below"]
        H.append(_bar(T(f"过去{sp}的市盈率", f"P/E over {sp}"),
                      T(f"现在 {pe['now']} 倍，" + (f"{b:.{1 if b < 10 else 0}f}% 的日子比现在低" if b < 50 else f"{100 - b:.{1 if b > 90 else 0}f}% 的日子比现在高"),
                        f"Now {pe['now']}, " + (f"lower on {b:.{1 if b < 10 else 0}f}% of days" if b < 50 else f"higher on {100 - b:.{1 if b > 90 else 0}f}% of days")),
                      b, 50, [T("最低 ", "Low ") + x_(pe["lo"]), T("中位数 ", "Median ") + x_(pe["md"]), T("最高 ", "High ") + x_(pe["hi"])]))
    elif tpe and tpe > 0 and len(by_pe) >= 8 and secl:
        k = bisect.bisect_left(by_pe, tpe) / len(by_pe) * 100
        md = statistics.median(by_pe)
        H.append(_bar(T(f"市盈率在{secl}板块里的位置", f"P/E within {secl}"),
                      T(f"现在 {tpe:.1f} 倍，板块里 {k:.0f}% 的公司比它低", f"Now {tpe:.1f}; {k:.0f}% of the sector is lower"), k, 50,
                      [T("最低 ", "Low ") + x_(by_pe[0]), T("中位数 ", "Median ") + x_(md), T("最高 ", "High ") + x_(by_pe[-1])]))
    if tgt and nan:
        tl, th = inf.get("targetLowPrice") or tgt, inf.get("targetHighPrice") or tgt
        a, b = min(tl, price), max(th, price)
        w = (b - a) or 1
        H.append(_bar(T(f"{nan} 位分析师的目标价", f"Targets of {nan} analyst{'s' if nan > 1 else ''}"),
                      T(f"平均 {tgt:,.0f} 美元，比现价{'高' if up >= 0 else '低'} {abs(up):.0f}%", f"Average ${tgt:,.0f}, {abs(up):.0f}% {'above' if up >= 0 else 'below'} the price"),
                      (price - a) / w * 100, (tgt - a) / w * 100, [T("最低 ", "Low ") + f"{tl:,.0f}", "", T("最高 ", "High ") + f"{th:,.0f}"]))
    H.append("</div></header>" + biz)

    # ---- price-earnings history
    if pe:
        sp, now, md = SPAN[lang][pe["span"]], pe["now"], pe["md"]
        if now is None:
            h2 = T("过去四个季度合计亏损，现在没有市盈率", "A loss over the past four quarters, so no P/E today")
            sub = T(f"过去{sp}里有盈利的日子，市盈率中位数是 {x_(md)} 倍。", f"On the profitable days of the past {sp} the median P/E was {x_(md)}.")
        else:
            b = pe["below"]
            if b < .05:
                h2 = T(f"按市盈率看，现在是{sp}里最便宜的时候", f"By P/E, this is the cheapest in {sp}")
            elif b > 99.95:
                h2 = T(f"按市盈率看，现在是{sp}里最贵的时候", f"By P/E, this is the most expensive in {sp}")
            elif b < 30:
                h2 = T(f"按市盈率看，{sp}里只有 {b:.{1 if b < 10 else 0}f}% 的日子比现在便宜", f"By P/E, only {b:.{1 if b < 10 else 0}f}% of days in {sp} were cheaper")
            else:
                h2 = T(f"按市盈率看，{sp}里有 {b:.{1 if b > 90 else 0}f}% 的日子比现在便宜", f"By P/E, {b:.{1 if b > 90 else 0}f}% of days in {sp} were cheaper")
            sub = T(f"现在 {now} 倍，{sp}中位数 {x_(md)} 倍，最高到过 {x_(pe['hi'])} 倍。", f"Now {now}, against a median of {x_(md)} and a high of {x_(pe['hi'])}.")
            if b < 20:
                sub += T("市盈率低，也可能是市场不相信现在的利润能一直保持下去。", " A low ratio can also mean the market doubts today's profits will last.")
            elif b > 90:
                sub += T("市盈率高，可能是市场看好以后的增长，也可能只是最近利润偏低。", " A high ratio can mean growth is expected, or just that recent profits are thin.")
        if pe["loss"] > 1:
            sub += T(f"图上断开的地方是亏损期，占 {pe['loss']:.0f}% 的日子。", f" Gaps are loss-making periods, {pe['loss']:.0f}% of days.")
        H.append(f'<section class="light"><h2>{h2}</h2><p class="sub">{sub}</p><div class="fig"><svg class="c" id="pe" role="img" aria-label="{T(f"{nm}过去{sp}的市盈率", f"{esc(nm)} P/E over {sp}")}"></svg></div><p class="nt">'
                 + (T("市盈率 = 收盘价 ÷ 最近四个季度的每股收益。利润取自公司财报，按季度结束后 45 天计入，按当时汇率折成美元，拆股已调整。纵轴每格翻倍。",
                      "P/E = close ÷ earnings per share over the latest four quarters, from company reports, counted 45 days after each quarter, converted at the rate of the time and adjusted for splits. Each gridline is double the one below.") if (qtr or {}).get("src") == "em" else
                    T("市盈率 = 收盘价 ÷ 最近四个季度的摊薄每股收益。利润取自公司提交给 SEC 的财报，从提交当天起才计入，拆股已调整。纵轴每格翻倍。",
                      "P/E = close ÷ diluted earnings per share over the latest four quarters, counted from the day each report was filed with the SEC and adjusted for splits. Each gridline is double the one below.")) + "</p></section>")

    # ---- peers
    if len(peers) >= 4:
        me = next(x for x in peers if x["t"] == t)
        rows = sorted(peers, key=lambda x: (not (x["pe"] and x["pe"] > 0), x["pe"] or 0, -(x["mcap"] or 0)))
        pos = [x for x in rows if x["pe"] and x["pe"] > 0]
        N = len(rows)
        if me in pos:
            k = pos.index(me) + 1
            h2 = (T(f"{N} 家同行里，它的市盈率最低", f"The lowest P/E of {N} peers") if k == 1 else
                  T(f"{N} 家同行里，它的市盈率最高", f"The highest P/E of {N} peers") if k == len(pos) and len(pos) == N else
                  T(f"{N} 家同行里，它的市盈率从低到高排第 {k}", f"Number {k} of {N} peers by P/E, lowest first"))
        else:
            h2 = T(f"{N} 家同行里，有 {N - len(pos)} 家没有盈利，它是其中之一", f"{N - len(pos)} of {N} peers {'are' if N - len(pos) > 1 else 'is'} losing money, this one included") if N - len(pos) > 1 else \
                T(f"{N} 家同行里，只有它在亏损", f"The only one of {N} peers losing money")
        gs = [x["g"] for x in rows if x["g"] is not None]
        sub = []
        if me["g"] is not None:
            k = sum(v > me["g"] for v in gs) + 1
            sub.append(T(f"营收增长排第 {k}。", f"Revenue growth ranks {k} of {len(gs)}."))
        if by_pe and secl:
            sub.append(T(f"{secl}板块市盈率的中位数是 {statistics.median(by_pe):.1f} 倍（{len(by_pe)} 家）。", f"The median P/E in {secl} is {statistics.median(by_pe):.1f} ({len(by_pe)} companies)."))
        cap = min(150, max([x["pe"] for x in pos] or [1]))
        mx = {k: max([x[k] for x in rows if x[k] and x[k] > 0] or [1]) for k in ("ps", "g", "m")}

        def cell(v, m, txt):
            return f'<td><div><i style="width:{max(1, min(100, v / m * 100)) if v and v > 0 else 0:.0f}%"></i><span>{txt}</span></div></td>'
        body = ""
        for x in rows:
            qn = names[x["t"]][0 if zh else 1]
            body += (f'<tr{" class=me" if x is me else ""}><td><a href="{p}/stock/{x["t"]}.html">{esc(qn)}</a>' + (f'<span>{x["t"]}</span>' if qn != x["t"] else "") + "</td>"
                     + cell(x["pe"], cap, f'{x["pe"]:.1f}' if x["pe"] and x["pe"] > 0 else T("亏损", "Loss"))
                     + cell(x["ps"], mx["ps"], f'{x["ps"]:.1f}' if x["ps"] else "—") + cell(x["g"], mx["g"], pcm(x["g"], 0) if x["g"] is not None else "—")
                     + cell(x["m"], mx["m"], f'{x["m"]:.0f}%'.replace("-", "−") if x["m"] is not None else "—") + "</tr>")
        nt = [T("数据来自雅虎财经。", "Figures from Yahoo Finance.")]
        if pe and pe["now"] and tpe and round(pe["now"], 1) != round(tpe, 1):
            nt.append(T("它的口径和上图略有不同，市盈率会差一点。", " Its definition differs slightly from the chart above, so the P/E can too."))
        if any(x["pe"] > 150 for x in pos):
            nt.append(T("市盈率超过 150 倍的，色条画到头为止。", " Bars stop at a P/E of 150."))
        H.append(f'<section{"" if pe else " style=padding-top:0"}><h2>{h2}</h2><p class="sub">{"".join(sub) if zh else " ".join(sub)}</p><div class="pt n" tabindex="0" role="region" aria-label="{T("同行对比表", "Peer comparison")}"><table><tr><th>{T("公司", "Company")}</th>'
                 f'<th>{T("市盈率（低到高）", "P/E, low to high")}</th><th>{T("市销率", "Price/sales")}</th><th>{T("营收同比", "Revenue y/y")}</th><th>{T("净利率", "Net margin")}</th></tr>{body}</table></div><p class="nt">{"".join(nt)}</p></section>')

    # ---- quarters
    q = (qtr or {}).get("q")
    if q:
        q1, q0, qy = q[-1], q[0], q[-5]
        bl = lambda v: (f"{v / 100:,.{0 if abs(v) >= 1e4 else 1 if abs(v) >= 1e3 else 2}f} 亿" if zh else f"${v / 1000:,.{0 if abs(v) >= 1e5 else 1 if abs(v) >= 1e3 else 2}f}B")  # noqa: E731
        ch = (q1[1] / qy[1] - 1) * 100 if qy[1] > 0 else None
        mg = q1[2] / q1[1] * 100 if q1[1] else 0
        h2 = T(f"一个季度收入 {bl(q1[1])}美元，{_ym(q0[0], True)}那季是 {bl(q0[1])}", f"{bl(q1[1])} of revenue last quarter, against {bl(q0[1])} in the quarter to {_ym(q0[0], False)}")
        sub = (T(f"最近一季比一年前{'多' if ch >= 0 else '少'} {abs(ch):.0f}%。", f"The latest quarter is {'up' if ch >= 0 else 'down'} {abs(ch):.0f}% on a year earlier. ") if ch is not None else "")
        if abs(mg) > 100:       # one-off items or a holding company: a margin would mean nothing
            sub += T(f"同一季净{'赚' if mg > 0 else '亏'} {bl(abs(q1[2]))}美元，比收入还多，主要不是来自日常经营。", f"Net {'income' if mg > 0 else 'loss'} was {bl(abs(q1[2]))}, more than revenue, so most of it came from outside day-to-day business.")
        else:
            sub += (T(f"每收入 100 美元，净赚 {mg:.0f} 美元。", f"Of every $100 taken in, ${mg:.0f} was profit.") if mg >= .5 else
                    T(f"每收入 100 美元，亏 {-mg:.0f} 美元。", f"It lost ${-mg:.0f} for every $100 taken in.") if mg <= -.5 else T("这一季基本不赚不亏。", "It roughly broke even."))
        em, cur = qtr.get("src") == "em", qtr.get("cur", "USD")
        src = (T("来源：公司提交给 SEC 的财报。", " Source: company filings with the SEC.") if not em else T("来源：公司财报。", " Source: company reports.") if cur == "USD" else
               T(f"原始财报用{us.CUR_ZH.get(cur, cur)}，这里全部按最新汇率（1 美元兑 {qtr['rate']:,.4g}）折算，涨跌不受汇率影响。", f" Reported in {cur}; every quarter is converted at the latest rate ({qtr['rate']:,.4g} per dollar), so growth is free of currency moves."))
        H.append(f'<section style="padding-top:0"><div class="hd"><div><h2>{h2}</h2><p class="sub">{sub}</p></div><div class="lg n"><span><i style="background:var(--violet);height:10px;vertical-align:-1px"></i>{T("营收", "Revenue")}</span>'
                 f'<span><i style="background:var(--sky);height:10px;vertical-align:-1px"></i>{T("其中净利润", "Of which net income")}</span></div></div><div class="fig"><svg class="c" id="rv" role="img" aria-label="{T("季度营收与净利润", "Quarterly revenue and net income")}"></svg></div>'
                 f'<p class="nt">{T("单位：亿美元。横轴是季度结束的月份。", "Billions of US dollars, by the month each quarter ended.")}{src}</p></section>')

    H.append(risk(st, nm, T, cls, pcm))

    # ---- company
    prof = "" if one else extra.get("desc_zh" if zh else "desc") or ""
    if "leading company in" in prof or "领域的领先企业" in prof:
        prof = ""
    if prof and extra.get("ceo"):
        prof += T(f"CEO 是 {extra['ceo']}。", f" The chief executive is {extra['ceo']}.")
    fx = [(T("市值", "Market cap"), money(mcap, zh) if mcap else None), (T("近四季营收", "Revenue, 4 quarters"), money(inf.get("totalRevenue"), zh) if inf.get("totalRevenue") else None),
          (T("近四季自由现金流", "Free cash flow, 4 quarters"), money(inf.get("freeCashflow"), zh) if inf.get("freeCashflow") else None)]
    for lab, k in ((T("毛利率", "Gross margin"), "grossMargins"), (T("营业利润率", "Operating margin"), "operatingMargins"), (T("净利率", "Net margin"), "profitMargins"), (T("净资产收益率", "Return on equity"), "returnOnEquity")):
        fx.append((lab, f"{inf[k] * 100:.1f}%" if inf.get(k) else None))
    f2 = lambda k: f"${inf[k]:,.2f}".replace("$-", "-$") if inf.get(k) is not None else None  # noqa: E731
    fx += [(T("市盈率", "P/E"), us.x_(tpe) if tpe else T("亏损", "Loss") if (inf.get("trailingEps") or 0) < 0 else None), (T("预期市盈率", "Forward P/E"), us.x_(fpe) if fpe and fpe > 0 else None),
           (T("市净率", "Price/book"), us.x_(inf.get("priceToBook")) if 0 < (inf.get("priceToBook") or 0) < 300 else None), (T("市销率", "Price/sales"), us.x_(inf.get("priceToSalesTrailing12Months")) if inf.get("priceToSalesTrailing12Months") else None),
           (T("每股收益", "EPS"), f2("trailingEps")), (T("预期每股收益", "Forward EPS"), f2("forwardEps")), (T("股息率", "Dividend yield"), f"{dy:.2f}%" if dy else T("不派息", "None")),
           (T("负债/权益", "Debt/equity"), f'{inf["debtToEquity"]:.0f}%' if inf.get("debtToEquity") is not None else None), ("Beta", f'{inf["beta"]:.2f}' if inf.get("beta") is not None else None)]
    fx = [x for x in fx if x[1] and x[1] != "—"]
    tags = [f"<span>{x}</span>" for x in idx]
    if secl:
        tags.append(f'<a href="{p}/stock/list/#s-{re.sub(r"[^a-z]", "", sec.lower())}">{esc(secl)}</a>')
    if ind:
        tags.append(f"<span>{esc(ind)}</span>")
    if u.get("added") and "sp" in u["idx"] and re.match(r"\d{4}-\d\d-\d\d", u["added"]):
        tags.append(f'<span>{T("纳入标普 500：", "In the S&P 500 since ")}{u["added"]}</span>')
    if u.get("was"):
        tags.append(f'<span>{T("原代码 ", "Formerly ")}{u["was"]}</span>')
    H.append(f'<section class="light fx"><h2>{T("公司", "Company")}</h2><div>' + (f"<p>{esc(prof)}</p>" if prof else "") + f'<p>{esc(story)}</p><div class="tags">{"".join(tags)}</div><dl>'
             + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in fx) + "</dl>" + (f'<p class="nt">{T(f"财务数据是 {inf["_d"]} 的。", f"Financials as of {inf["_d"]}.")}</p>' if stale else "") + "</div></section>")

    # ---- questions
    qas = []
    if one:
        qas.append((T(f"{nm}（{show}）是做什么的？", f"What does {nm} ({show}) do?"), one + (T("", " ") + earns if earns else "")))
    if tpe or fpe:
        zp = ([f"市盈率（TTM）为 {us.x_(tpe)} 倍"] if tpe else []) + ([f"按分析师预期盈利计算的预期市盈率为 {us.x_(fpe)} 倍"] if fpe and fpe > 0 else [])
        ep = ([f"{us.x_(tpe)} times trailing earnings"] if tpe else []) + ([f"{us.x_(fpe)} times forward earnings"] if fpe and fpe > 0 else [])
        if zp:
            qas.append((T(f"{nm}（{show}）的市盈率是多少？", f"What is the P/E ratio of {nm} ({show})?"),
                        T(f"截至 {when}，{nm}" + ("的" if tpe else "过去 12 个月没有盈利，") + "，".join(zp) + "。", f"As of {when}, {nm} " + ("" if tpe else "had no trailing profit and ") + "trades at " + " and ".join(ep) + ".")))
    if r1 is not None:
        c5 = st["cagr"]
        qas.append((T(f"{nm}过去一年跑赢标普 500 了吗？", f"Did {nm} ({show}) beat the S&P 500 over the past year?"),
                    T(f"{'跑赢了' if r1 > s1 else '没有'}。截至 {when} 的一年，{nm}含股息回报 {pc(r1)}，标普 500 是 {pc(s1)}。" + (f"近 5 年年化 {pc(c5)}。" if c5 is not None else ""),
                      f"{'Yes' if r1 > s1 else 'No'}. In the year to {when} it returned {pc(r1)} with dividends, against {pc(s1)} for the S&P 500." + (f" Over five years it returned {pc(c5)} a year." if c5 is not None else ""))))
    qas.append((T(f"{nm}分红吗？股息率多少？", f"Does {nm} ({show}) pay a dividend?"),
                T(f"分红，按过去一年的派息计算，股息率约 {dy:.2f}%。" if dy else f"{nm}目前不派发现金股息。", f"Yes. On the last year's dividends it yields about {dy:.2f}%." if dy else f"{nm} does not currently pay a cash dividend.")))
    if tgt and nan:
        rec = inf.get("recommendationKey") or "none"
        qas.append((T(f"分析师对{nm}的目标价是多少？", f"What is the analyst price target for {nm} ({show})?"),
                    T(f"{nan} 位分析师的平均目标价为 ${tgt:,.2f}，比现价 ${price:,.2f} {'高' if up >= 0 else '低'} {abs(up):.1f}%" + (f"，综合评级是{us.REC_ZH[rec]}" if rec in us.REC_ZH and rec != "none" else "") + "。",
                      f"The average target of {nan} analysts is ${tgt:,.2f}, {abs(up):.1f}% {'above' if up >= 0 else 'below'} the ${price:,.2f} price" + (f"; the consensus rating is {us.REC_EN[rec]}" if rec in us.REC_EN and rec != "none" else "") + ".")))
    H.append(f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details{'' if i else ' open'}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>" for i, (a, b) in enumerate(qas)) + "</div></section>")
    H.append(f'<section class="cl"><div class="lk"><a class="go" href="{p}/stock/list/">{T("全部个股", "All stocks")}</a><a class="go" href="{p}/valuation/">{T("美股估值看板", "Valuation dashboard")}</a><a class="go" href="{p}/us-stock/">{T("技术面筛选", "Technical screener")}</a>'
             f'<a class="go" href="https://finance.yahoo.com/quote/{us.yahoo(u.get("y") or t)}" target="_blank" rel="noopener nofollow">Yahoo Finance</a></div><p class="nt">'
             + T(f"数据截至 {when}，每个交易日收盘后更新。股价、估值和目标价来自雅虎财经，财报来自公司公告和 SEC，标普 500 成分和总部来自维基百科，纳斯达克 100 成分来自纳斯达克官网，中文名来自东方财富" + ("，暗盘价格来自 Hyperliquid" if coin else "") + "。仅供研究参考，不构成投资建议。",
                 f"Data to {when}, updated after each US close. Prices, valuation and targets from Yahoo Finance; results from company reports and SEC filings; S&P 500 membership and headquarters from Wikipedia; Nasdaq-100 membership from Nasdaq" + ("; off-hours price from Hyperliquid" if coin else "") + ". For research, not investment advice.") + "</p></section>")

    D = dict(nm=nm if zh else show, cur="$", bn=T("标普 500", "S&P 500"), asof=when, price=round(price, 4), rg=R, r0=r0, w=st["w"], d=st["d"], mdd=round(st["mdd"], 1), yr=st["years"])
    if coin:
        D["coin"] = coin
    if pe:
        D.update(e=pe["e"], md=pe["md"], pn=pe["now"])
    if q:
        D["q"] = q
    crumbs = [(T("首页", "Home"), f"{p}/"), (T("美股", "US"), f"{p}/us/"), (T("全部个股", "All stocks"), f"{p}/stock/list/"), (nm, path)]
    ld = seo.ld({"@type": "Corporation", "name": inf.get("longName") or u["n"], "tickerSymbol": show, "url": DOMAIN + path, "description": (one + T("", " ") + story).strip()[:300]}, crumbs, qas, when)
    ui.page(lang, title, (one + T("", " ") + story).strip()[:155], path, "".join(H), "stock", D, "/stock/list/", ld)
    return path
