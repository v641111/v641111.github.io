# -*- coding: utf-8 -*-
"""Written analysis for the template ETF / stock / crypto pages.

Google crawled most of those pages and declined to index them: each carried a
one-line profile, a grid of figures and nothing else, and several hundred of
them read alike. This turns the figures in data/market.json (refreshed daily by
refresh_market.py, including the history statistics it computes) into a few
paragraphs that are specific to each ticker: how it did against a benchmark,
how rough the ride was, how it is priced next to the companies or funds it sits
with, plus a calendar-year table, links to its peers and a short FAQ.

Nothing here is opinion: every sentence is a measured number with its date,
and the wording avoids buy/sell language.

generate_site.py calls render(kind, item, lang) through its EXTRA hook, which
refresh_market.py sets before rebuilding the pages.
"""
import html
import json
import os
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATA = None

SECTOR_ZH = {"Technology": "科技", "Financial Services": "金融", "Healthcare": "医疗保健",
             "Consumer Cyclical": "可选消费", "Communication Services": "通信服务",
             "Industrials": "工业", "Consumer Defensive": "必需消费", "Energy": "能源",
             "Utilities": "公用事业", "Real Estate": "房地产", "Basic Materials": "原材料"}

ETF_GROUP = {
    "us": ("Large Blend", "Large Value", "Large Growth", "Small Blend", "Mid-Cap Blend"),
    "sector": ("Technology", "Health", "Healthcare", "Financials", "Real Estate", "Energy",
               "Industrials", "Consumer Staples", "Utilities", "Materials", "Communication",
               "Equity Precious Metals"),
    "intl": ("Foreign Large Blend", "China", "Diversified Emerging", "India", "Japan",
             "Brazil", "Germany", "UK"),
    "bond": ("Intermediate Core Bond", "Corporate Bond", "Long Government", "Short-Term Bond",
             "Inflation-Protected", "High Yield Bond", "World Bond", "Emerging Markets Bond",
             "Preferred Stock"),
    "alt": ("Commodities", "Digital Assets"),
}
GROUP_NAME = {"us": ("US stock", "美股宽基"), "sector": ("sector", "行业"),
              "intl": ("international", "海外市场"), "bond": ("bond and income", "债券与收益"),
              "alt": ("commodity and digital-asset", "商品与数字资产")}


def e(s):
    return html.escape(str(s))


def data():
    global _DATA
    if _DATA is None:
        d = json.load(open(os.path.join(ROOT, "data", "market.json"), encoding="utf-8"))
        _DATA = {"etf": {r["t"]: r for r in d.get("etfs", []) if "err" not in r},
                 "stock": {r["t"]: r for r in d.get("stocks", []) if "err" not in r},
                 "crypto": {r["s"]: r for r in d.get("cryptos", [])},
                 "asof": d.get("asof")}
    return _DATA


def reset():
    global _DATA
    _DATA = None


# ------------------------------------------------------------------ wording
def sg(v, dp=1):
    return f"{v:+.{dp}f}%"


def ab(v, dp=1):
    return f"{abs(v):.{dp}f}%"


def usd(v):
    if v is None:
        return "N/A"
    if v >= 1000:
        return f"${v:,.0f}"
    return f"${v:,.2f}" if v >= 1 else f"${v:.4f}"


def big(v, zh=False):
    if zh:
        return f"{v / 1e12:.2f}万亿美元" if v >= 1e12 else f"{v / 1e8:,.0f}亿美元"
    for cut, suf in ((1e12, " trillion"), (1e9, " billion"), (1e6, " million")):
        if v >= cut:
            return f"${v / cut:.1f}{suf}"
    return usd(v)


def zh_date(s):
    y, m, d = s.split("-")
    return f"{y}年{int(m)}月{int(d)}日"


def en_date(s):
    import datetime
    return datetime.date.fromisoformat(s).strftime("%b %-d, %Y") if os.name != "nt" else \
        datetime.date.fromisoformat(s).strftime("%b %#d, %Y")


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def rank_of(v, xs, high_first=True):
    xs = sorted([x for x in xs if x is not None], reverse=high_first)
    return xs.index(v) + 1 if v in xs else None


def card(title, body):
    return (f'<div class="card" style="margin-top:24px"><h2 style="font-size:18px;margin-bottom:12px">'
            f'{e(title)}</h2>{body}</div>')


def para(t):
    return f'<p style="color:var(--tm);font-size:14px;line-height:1.8;margin-bottom:12px">{t}</p>'


def years_table(rows, lang):
    """rows: [(label, {year: ret})]; years are the union, oldest first."""
    ys = sorted({y for _, d in rows for y in d})[-6:]
    if len(ys) < 2:
        return ""
    h = '<div class="tw" style="margin:6px 0 14px"><table><thead><tr><th></th>'
    h += "".join(f'<th style="text-align:center">{y}</th>' for y in ys) + "</tr></thead><tbody>"
    for lab, d in rows:
        h += f'<tr><td class="mono" style="font-weight:600">{e(lab)}</td>'
        for y in ys:
            v = d.get(y)
            cls = "" if v is None else ("pos" if v >= 0 else "neg")
            h += (f'<td class="mono {cls}" style="text-align:center">'
                  f'{"—" if v is None else sg(v)}</td>')
        h += "</tr>"
    cap = "日历年总回报（含分红再投资）" if lang == "zh" else "Calendar-year total return, dividends reinvested"
    return h + f'</tbody></table><div style="font-size:11px;color:var(--td);margin-top:6px">{cap}</div></div>'


def faq(qas, lang):
    if not qas:
        return ""
    body = ""
    for q, a in qas:
        body += (f'<h3 style="font-size:15px;margin:14px 0 6px;color:var(--t)">{e(q)}</h3>'
                 + para(e(a)))
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q,
                          "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qas]}
    return (card("常见问题" if lang == "zh" else "Frequently asked", body)
            + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')


def links(items, lang, kind):
    if not items:
        return ""
    pre = "/zh" if lang == "zh" else ""
    a = " · ".join(f'<a href="{pre}/{kind}/{e(t)}.html" style="color:var(--g)">{e(t)}</a>'
                   f'<span style="color:var(--td)"> {e(n)}</span>' for t, n in items)
    return f'<p style="font-size:13px;line-height:2">{a}</p>'


# ------------------------------------------------------------------ shared prose
def perf_text(t, st, b_t, bst, lang, b_short=None):
    b_short = b_short or b_t
    """Returns vs a benchmark, then the calendar-year record."""
    r, br = st.get("r", {}), (bst or {}).get("r", {})
    out = []
    if r.get("1y") is not None:
        if b_t and br.get("1y") is not None:
            d = r["1y"] - br["1y"]
            if lang == "zh":
                out.append(f"过去12个月，{t}的总回报为{sg(r['1y'])}，同期{b_t}为{sg(br['1y'])}，"
                           f"{'跑赢' if d >= 0 else '落后'}{abs(d):.1f}个百分点。")
            else:
                out.append(f"Over the past 12 months {t} returned {sg(r['1y'])}, against {sg(br['1y'])} "
                           f"for {b_t}, {'ahead' if d >= 0 else 'behind'} by {abs(d):.1f} percentage points.")
        else:
            out.append(f"过去12个月，{t}的总回报为{sg(r['1y'])}。" if lang == "zh"
                       else f"Over the past 12 months {t} returned {sg(r['1y'])}.")
    multi = [(k, r[k], br.get(k)) for k in ("3y", "5y", "10y") if r.get(k) is not None]
    if multi:
        if lang == "zh":
            seg = []
            for k, v, bv in multi:
                yrs = k[:-1]
                seg.append(f"{yrs}年年化{sg(v)}" + (f"（{b_short} {sg(bv)}）" if b_t and bv is not None else ""))
            out.append("拉长来看，" + "，".join(seg) + "。")
        else:
            seg = []
            for k, v, bv in multi:
                seg.append(f"{sg(v)} a year over {k[:-1]} years"
                           + (f" ({b_short}: {sg(bv)})" if b_t and bv is not None else ""))
            out.append("Annualised, it returned " + ", ".join(seg) + ".")
    if "10y" not in r and st.get("start"):
        out.append(f"本页价格数据从{zh_date(st['start'])}开始，更长的区间不作统计。" if lang == "zh"
                   else f"Price history here begins on {en_date(st['start'])}, so longer windows are not shown.")
    if st.get("n_y", 0) >= 3:
        b, w = st["best_y"], st["worst_y"]
        if lang == "zh":
            out.append(f"在有完整数据的{st['n_y']}个日历年里，有{st['up_y']}年收涨；"
                       f"表现最好的是{b[0]}年（{sg(b[1])}），最差的是{w[0]}年（{sg(w[1])}）。")
        else:
            out.append(f"It finished higher in {st['up_y']} of the {st['n_y']} full calendar years on record; "
                       f"the best was {b[0]} ({sg(b[1])}) and the worst {w[0]} ({sg(w[1])}).")
    return "".join(out) if lang == "zh" else " ".join(out)


def risk_text(t, st, b_t, bst, beta, lang):
    out = []
    v, bv = st.get("vol1y"), (bst or {}).get("vol1y")
    if v is not None:
        if lang == "zh":
            s = f"过去一年，{t}日涨跌幅折算的年化波动率为{v:.1f}%"
            if b_t and bv:
                s += f"，是{b_t}（{bv:.1f}%）的{v / bv:.1f}倍"
            if beta:
                s += f"，Beta为{beta}"
            out.append(s + "。")
        else:
            s = f"Over the past year {t}'s daily moves annualise to a volatility of {v:.1f}%"
            if b_t and bv:
                s += f", {v / bv:.1f} times {b_t}'s {bv:.1f}%"
            if beta:
                s += f"; its beta is {beta}"
            out.append(s + ".")
    if st.get("mdd") is not None:
        span10 = st.get("n", 0) >= 2400
        if lang == "zh":
            s = (f"{'近十年' if span10 else '有数据以来'}最深的一次回撤是{st['mdd']:.1f}%，"
                 f"从{zh_date(st['mdd_peak'])}的高点跌到{zh_date(st['mdd_trough'])}")
            s += (f"，{zh_date(st['mdd_rec'])}收复前高。" if st.get("mdd_rec")
                  else "，至今尚未回到那个高点。")
        else:
            s = (f"Its deepest fall {'in the past ten years' if span10 else 'on record'} was {st['mdd']:.1f}%, "
                 f"from {en_date(st['mdd_peak'])} to {en_date(st['mdd_trough'])}")
            s += (f"; it regained that peak on {en_date(st['mdd_rec'])}." if st.get("mdd_rec")
                  else ", and it has not yet regained that peak.")
        out.append(s)
    if st.get("hi52"):
        ma = st.get("vs_ma200")
        if lang == "zh":
            s = (f"目前价格比52周高点{usd(st['hi52'])}低{ab(st['off_hi52'])}，"
                 f"比52周低点{usd(st['lo52'])}高{ab(st['over_lo52'])}")
            if ma is not None:
                s += f"，{'高于' if ma >= 0 else '低于'}200日均线{ab(ma)}"
            out.append(s + "。")
        else:
            s = (f"It now trades {ab(st['off_hi52'])} below its 52-week high of {usd(st['hi52'])} "
                 f"and {ab(st['over_lo52'])} above its 52-week low of {usd(st['lo52'])}")
            if ma is not None:
                s += f", {ab(ma)} {'above' if ma >= 0 else 'below'} its 200-day average"
            out.append(s + ".")
    if st.get("up_m"):
        out.append(f"按月统计，{st['n_m']}个月中有{st['up_m']}%的月份上涨。" if lang == "zh"
                   else f"{st['up_m']}% of the last {st['n_m']} months closed higher.")
    return "".join(out) if lang == "zh" else " ".join(out)


def method_note(st, lang):
    if lang == "zh":
        return (f'<p style="font-size:11px;color:var(--td);margin-top:4px">口径：雅虎财经复权日收盘价（含分红），'
                f'截至{zh_date(st["end"])}；三年以上回报为年化值。仅供研究参考，不构成投资建议。</p>')
    return (f'<p style="font-size:11px;color:var(--td);margin-top:4px">Method: dividend-adjusted daily closes '
            f'from Yahoo Finance through {en_date(st["end"])}; returns over three years and longer are '
            f'annualised. For research only, not investment advice.</p>')


# ------------------------------------------------------------------ stocks
def render_stock(item, lang):
    D = data()
    t = item["t"]
    r = D["stock"].get(t)
    st = (r or {}).get("stats")
    if not st:
        return ""
    zh = lang == "zh"
    name = item["n_zh"] if zh else item["n"]
    spy = (D["etf"].get("SPY") or {}).get("stats")
    b_t = "标普500（SPY）" if zh else "the S&P 500 (SPY)"
    beta = item.get("beta") if item.get("beta") not in (None, "", "N/A") else None
    h = para(e(perf_text(t, st, b_t, spy, lang, "SPY")))
    h += years_table([(t, st.get("years", {})), ("SPY", (spy or {}).get("years", {}))], lang)
    h += para(e(risk_text(t, st, "标普500" if zh else "the S&P 500", spy, beta, lang)))
    body1 = h

    # valuation against the same Yahoo sector among stocks this site tracks
    sec = r.get("sec")
    peers = [x for x in D["stock"].values() if x.get("sec") == sec] if sec else []
    scope_all = len(peers) < 4
    if scope_all:
        peers = list(D["stock"].values())
    n = len(peers)
    secn = (SECTOR_ZH.get(sec, sec) if zh else sec) if sec else ""
    grp = (f"本站跟踪的{n}家{secn}公司" if not scope_all else f"本站跟踪的{n}只美股") if zh else \
          (f"the {n} {secn} companies tracked on this site" if not scope_all
           else f"the {n} US stocks tracked on this site")
    out = []
    pe, ps, rg, dy = r.get("pe"), r.get("ps"), r.get("rg"), r.get("dy")
    mpe = med([x.get("pe") for x in peers if (x.get("pe") or 0) > 0])
    mps = med([x.get("ps") for x in peers])
    if pe and pe > 0 and mpe:
        rel = pe / mpe
        if zh:
            out.append(f"在{grp}中，{t}的滚动市盈率为{pe:.1f}倍，中位数为{mpe:.1f}倍，"
                       f"约为中位数的{rel:.1f}倍。")
        else:
            out.append(f"Among {grp}, {t} trades at {pe:.1f} times trailing earnings against a median of "
                       f"{mpe:.1f}, or {rel:.1f} times the median.")
    else:
        eps = r.get("eps")
        if zh:
            out.append(f"{t}过去十二个月每股收益为{'负' if (eps or 0) < 0 else '不可用'}"
                       f"{f'（{eps:.2f}美元）' if eps is not None else ''}，因此没有有效的滚动市盈率；{grp}的市盈率中位数为"
                       f"{mpe:.1f}倍。" if mpe else f"{t}目前没有有效的滚动市盈率。")
        else:
            out.append((f"{t} has no meaningful trailing P/E because its earnings over the last twelve months "
                        f"were {'negative' if (eps or 0) < 0 else 'unavailable'}"
                        f"{f' (EPS {"-" if eps < 0 else ""}${abs(eps):.2f})' if eps is not None else ''}; the median among {grp} is {mpe:.1f}.")
                       if mpe else f"{t} has no meaningful trailing P/E.")
    if ps and mps:
        out.append(f"市销率{ps:.1f}倍，同组中位数{mps:.1f}倍。" if zh
                   else f"Its price-to-sales ratio is {ps:.1f}, against a group median of {mps:.1f}.")
    if rg is not None:
        k = rank_of(rg, [x.get("rg") for x in peers])
        g = rg * 100
        if zh:
            out.append(f"最近一个季度营收同比{'增长' if g >= 0 else '下降'}{abs(g):.1f}%"
                       + (f"，在同组{n}家中排第{k}。" if k else "。"))
        else:
            out.append(f"Revenue {'grew' if g >= 0 else 'fell'} {abs(g):.1f}% year over year in the latest quarter"
                       + (f", ranking {k} of {n}." if k else "."))
    if dy and dy > 0:
        md = med([x.get("dy") for x in peers if (x.get("dy") or 0) > 0])
        out.append((f"按过去十二个月派息计算，股息率为{dy * 100:.2f}%" +
                    (f"，同组派息公司的中位数为{md * 100:.2f}%。" if md else "。")) if zh else
                   (f"Trailing twelve-month dividends give a yield of {dy * 100:.2f}%" +
                    (f", against a median of {md * 100:.2f}% among the dividend payers in the group." if md else ".")))
    else:
        out.append(f"{t}过去十二个月没有派发现金股息。" if zh
                   else f"{t} paid no cash dividend over the past twelve months.")
    body2 = para(e(("" if zh else " ").join(out)))
    peers_l = sorted([x for x in peers if x["t"] != t], key=lambda x: -(x.get("mcap") or 0))[:8]
    names = {s["t"]: (s["n_zh"] if zh else s["n"]) for s in _all_stocks()}
    if peers_l:
        body2 += (f'<div style="font-size:12px;color:var(--td);margin-top:4px">'
                  f'{"同组公司" if zh else "Peers on this site"}</div>')
        body2 += links([(x["t"], names.get(x["t"], "")) for x in peers_l], lang, "stock")

    qas = []
    r1, s1 = st.get("r", {}).get("1y"), (spy or {}).get("r", {}).get("1y")
    if r1 is not None and s1 is not None:
        qas.append((f"{t}过去一年跑赢标普500了吗？" if zh else f"Has {t} beaten the S&P 500 over the past year?",
                    (f"{'跑赢了' if r1 >= s1 else '没有'}。截至{zh_date(st['end'])}的12个月里，{t}总回报{sg(r1)}，"
                     f"SPY为{sg(s1)}。" if zh else
                     f"{'Yes' if r1 >= s1 else 'No'}. In the 12 months to {en_date(st['end'])} {t} returned "
                     f"{sg(r1)} including dividends, against {sg(s1)} for SPY.")))
    if st.get("mdd") is not None:
        qas.append((f"{t}历史上最大跌幅有多大？" if zh else f"What was {t}'s largest drawdown?",
                    (f"{'近十年' if st.get('n', 0) >= 2400 else '有数据以来'}最大回撤为{st['mdd']:.1f}%，"
                     f"发生在{zh_date(st['mdd_peak'])}至{zh_date(st['mdd_trough'])}之间。" if zh else
                     f"{st['mdd']:.1f}%, from {en_date(st['mdd_peak'])} to {en_date(st['mdd_trough'])}"
                     f"{' (largest in ten years)' if st.get('n', 0) >= 2400 else ' (largest on record)'}.")))
    qas.append((f"{t}分红吗？" if zh else f"Does {t} pay a dividend?",
                (f"分红，过去十二个月股息率约{dy * 100:.2f}%。" if dy and dy > 0 else "过去十二个月没有派发现金股息。")
                if zh else (f"Yes, trailing twelve-month yield is about {dy * 100:.2f}%." if dy and dy > 0
                            else "It paid no cash dividend over the past twelve months.")))

    title1 = f"{name}的走势与风险" if zh else f"{t} performance and risk"
    title2 = (f"估值与同组比较" if zh else "Valuation against its peers")
    return (card(title1, body1 + method_note(st, lang)) + card(title2, body2) + faq(qas, lang))


_STOCKS = None


def _all_stocks():
    global _STOCKS
    if _STOCKS is None:
        import generate_site as g
        _STOCKS = list(g.STOCKS)
    return _STOCKS


# ------------------------------------------------------------------ ETFs
def group_of(cat):
    for k, cats in ETF_GROUP.items():
        if cat in cats:
            return k
    return "us"


def fnum(s):
    try:
        return float(str(s).replace("%", "").replace("$", "").replace(",", ""))
    except (TypeError, ValueError):
        return None


def render_etf(item, lang):
    import generate_site as g
    D = data()
    t = item["t"]
    r = D["etf"].get(t)
    st = (r or {}).get("stats")
    if not st:
        return ""
    zh = lang == "zh"
    name = item["n_zh"] if zh else item["n"]
    grp = group_of(item.get("cat"))
    bench = "AGG" if grp == "bond" else "SPY"
    if bench == t:
        bench = "SPY" if t == "AGG" else None
    bst = (D["etf"].get(bench) or {}).get("stats") if bench else None
    b_lab = bench
    beta = item.get("beta") if item.get("beta") not in (None, "", "N/A") else None

    h = para(e(perf_text(t, st, b_lab, bst, lang)))
    rows = [(t, st.get("years", {}))]
    if bst:
        rows.append((bench, bst.get("years", {})))
    h += years_table(rows, lang)
    h += para(e(risk_text(t, st, b_lab, bst, beta, lang)))
    body1 = h

    members = [x for x in g.ETFS if group_of(x.get("cat")) == grp]
    n = len(members)
    gname = GROUP_NAME[grp][1 if zh else 0]
    out = []
    exp = fnum(item.get("exp"))
    mexp = med([fnum(x.get("exp")) for x in members])
    if exp is not None:
        cost = exp * 100  # dollars per $10,000
        if zh:
            out.append(f"{t}的管理费率为{exp:.2f}%，即每投入1万美元每年约{cost:.0f}美元费用"
                       + (f"；本站跟踪的{n}只{gname}ETF费率中位数为{mexp:.2f}%。" if mexp is not None else "。"))
        else:
            out.append(f"{t} charges {exp:.2f}% a year, about ${cost:.0f} on every $10,000 invested"
                       + (f"; the median among the {n} {gname} ETFs tracked here is {mexp:.2f}%." if mexp is not None else "."))
    r5 = st.get("r", {}).get("5y")
    if r5 is not None:
        pool = [((D["etf"].get(x["t"]) or {}).get("stats") or {}).get("r", {}).get("5y") for x in members]
        k = rank_of(r5, pool)
        m = len([p for p in pool if p is not None])
        if k and m >= 3:
            out.append(f"五年年化回报在同组{m}只中排第{k}。" if zh
                       else f"Its five-year annualised return ranks {k} of {m} in that group.")
    yld = r.get("yld")
    if yld:
        out.append(f"过去十二个月分派收益率为{yld * 100:.2f}%。" if zh
                   else f"Its trailing twelve-month distribution yield is {yld * 100:.2f}%.")
    if r.get("aum"):
        a = r["aum"]
        out.append((f"基金规模约{a / 1e8:,.0f}亿美元。" if zh else
                    f"Assets under management are about ${a / 1e9:,.1f} billion."))
    top = item.get("top") or []
    if top and len(top) >= 5:
        s10 = sum(w for _, w in top[:10])
        first = top[0]
        if zh:
            out.append(f"前十大持仓合计占{s10:.1f}%，第一大是{first[0]}（{first[1]}%）。")
        else:
            out.append(f"The ten largest holdings make up {s10:.1f}% of the fund, led by {first[0]} at {first[1]}%.")
    sec = item.get("sec") or []
    if sec:
        sn, sp = sec[0]
        snl = g.SECTOR_ZH.get(sn) if zh else sn
        if snl:
            out.append(f"行业上以{snl}为主，占{sp}%。" if zh else f"Its largest sector is {snl} at {sp}%.")
    body2 = para(e(("" if zh else " ").join(out)))
    rel = sorted([x for x in members if x["t"] != t],
                 key=lambda x: -((D["etf"].get(x["t"]) or {}).get("aum") or 0))[:8]
    if rel:
        body2 += (f'<div style="font-size:12px;color:var(--td);margin-top:4px">'
                  f'{"同组ETF" if zh else "Related ETFs on this site"}</div>')
        body2 += links([(x["t"], x["n_zh"] if zh else x["n"]) for x in rel], lang, "etf")

    qas = []
    if exp is not None:
        qas.append((f"{t}的费率是多少？" if zh else f"What is {t}'s expense ratio?",
                    (f"{exp:.2f}%，每投入1万美元每年约{exp * 100:.0f}美元。" if zh else
                     f"{exp:.2f}% a year, roughly ${exp * 100:.0f} for every $10,000 invested.")))
    r1 = st.get("r", {}).get("1y")
    b1 = (bst or {}).get("r", {}).get("1y")
    if r1 is not None and b1 is not None:
        qas.append((f"{t}过去一年和{bench}比表现如何？" if zh else f"How has {t} done against {bench} over the past year?",
                    (f"截至{zh_date(st['end'])}的12个月，{t}总回报{sg(r1)}，{bench}为{sg(b1)}。" if zh else
                     f"In the 12 months to {en_date(st['end'])} {t} returned {sg(r1)} including distributions, "
                     f"against {sg(b1)} for {bench}.")))
    if st.get("mdd") is not None:
        qas.append((f"{t}最大回撤是多少？" if zh else f"What was {t}'s largest drawdown?",
                    (f"{st['mdd']:.1f}%，从{zh_date(st['mdd_peak'])}跌到{zh_date(st['mdd_trough'])}。" if zh else
                     f"{st['mdd']:.1f}%, from {en_date(st['mdd_peak'])} to {en_date(st['mdd_trough'])}.")))

    title1 = f"{name}的走势与风险" if zh else f"{t} performance and risk"
    title2 = "成本、持仓与同类比较" if zh else "Costs, holdings and similar funds"
    return card(title1, body1 + method_note(st, lang)) + card(title2, body2) + faq(qas, lang)


# ------------------------------------------------------------------ crypto
def render_crypto(item, lang):
    D = data()
    s = item["s"]
    r = D["crypto"].get(s)
    if not r or not r.get("price"):
        return ""
    zh = lang == "zh"
    name = item["n_zh"] if zh else item["n"]
    p, ath, mc = r.get("price"), r.get("ath"), r.get("mc")
    out = []
    if ath and r.get("athd"):
        off = (p / ath - 1) * 100
        out.append(f"{name}现价{usd(p)}，比{zh_date(r['athd'])}创下的历史高点{usd(ath)}低{abs(off):.1f}%。" if zh
                   else f"{name} trades at {usd(p)}, {abs(off):.1f}% below the all-time high of {usd(ath)} "
                        f"set on {en_date(r['athd'])}.")
    if mc and r.get("rank"):
        out.append(f"总市值约{big(mc, True)}，按市值排名第{r['rank']}。" if zh
                   else f"Its market value of about {big(mc)} ranks #{r['rank']}.")
    sup, mx = r.get("supply"), r.get("max")
    if sup and mx:
        out.append(f"流通量占最大供应量的{sup / mx * 100:.1f}%。" if zh
                   else f"{sup / mx * 100:.1f}% of its maximum supply is in circulation.")
    elif sup:
        out.append("该币没有设定最大供应量上限。" if zh else "It has no fixed maximum supply.")
    if r.get("ch7") is not None:
        out.append(f"过去7天涨跌{sg(r['ch7'])}。" if zh else f"It moved {sg(r['ch7'])} over the past seven days.")
    if r.get("vol") and mc:
        out.append(f"24小时成交额相当于市值的{r['vol'] / mc * 100:.1f}%。" if zh
                   else f"Trading volume over 24 hours came to {r['vol'] / mc * 100:.1f}% of its market value.")
    if not out:
        return ""
    return card("数据解读" if zh else "What the figures say", para(e(("" if zh else " ").join(out))))


def render(kind, item, lang):
    try:
        return {"stock": render_stock, "etf": render_etf, "crypto": render_crypto}[kind](item, lang)
    except Exception as ex:  # noqa: BLE001 - a page without analysis beats no page
        print(f"  [analysis] {kind} {item.get('t') or item.get('s')}: {ex}")
        return ""
