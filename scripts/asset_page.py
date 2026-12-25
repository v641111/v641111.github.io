# -*- coding: utf-8 -*-
"""ETF and crypto pages in the design of the individual stock pages (stock.css, stock.js).

refresh_market.py keeps every price history it downloads in HIST and calls build()
at the end. Nothing is redrawn for a ticker whose download failed: its page stays
as it was, with its own date. Pages in picks_content.ETF_ORDER belong to gen_picks.py.
"""
import bisect
import concurrent.futures as cf
import datetime as dt
import json
import os
import statistics
import urllib.request

import page_analysis as pa
import seo
import stock_page as sp
import zx_ui as ui

g, esc = ui.g, ui.esc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://zxcapitalgroup.com"
HIST = {}                      # ("etf", "XLK") -> DataFrame with Close and Adj Close
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
BENCH = {"SPY": ("标普 500", "the S&P 500", "标普 500 用 SPY 代表。", " SPY stands in for the S&P 500."),
         "QQQ": ("纳斯达克 100", "the Nasdaq-100", "纳斯达克 100 用 QQQ 代表。", " QQQ stands in for the Nasdaq-100."),
         "AGG": ("美国综合债券", "US aggregate bonds", "美国综合债券用 AGG 代表。", " AGG stands in for the US bond market."),
         "TLT": ("长期美债", "long Treasuries", "长期美债用 TLT 代表。", " TLT stands in for long Treasuries.")}
CAT = {"Large Value": "大盘价值", "Diversified Emerging": "新兴市场", "Technology": "科技", "UK": "英国", "Financials": "金融", "Consumer Staples": "必需消费", "Large Blend": "大盘均衡",
       "Large Growth": "大盘成长", "Small Blend": "小盘均衡", "Energy": "能源", "Materials": "原材料", "High Yield Bond": "高收益债", "Health": "医疗健康", "Healthcare": "医疗健康", "Commodities": "大宗商品",
       "Japan": "日本", "Foreign Large Blend": "海外大盘", "Digital Assets": "数字资产", "India": "印度", "China": "中国", "Real Estate": "房地产", "Equity Precious Metals": "贵金属股",
       "Emerging Markets Bond": "新兴市场债", "Preferred Stock": "优先股", "Long Government": "长期国债", "Intermediate Core Bond": "中期核心债", "Inflation-Protected": "通胀保值债", "Industrials": "工业",
       "Mid-Cap Blend": "中盘均衡", "Brazil": "巴西", "Germany": "德国", "Utilities": "公用事业", "World Bond": "全球债券", "Short-Term Bond": "短期债券", "Corporate Bond": "公司债", "Communication": "通信服务"}
SEC = {"Technology": "信息技术", "Financials": "金融", "Healthcare": "医疗健康", "Consumer Disc.": "可选消费", "Communication": "通信服务", "Industrials": "工业",
       "Consumer Stap.": "日常消费", "Energy": "能源", "Utilities": "公用事业", "Real Estate": "房地产", "Materials": "原材料"}
# Yahoo's symbol where the plain one is another coin or missing, and the first day of trading where Yahoo starts too early
COIN = {"UNI": "UNI7083", "SUI": "SUI20947", "APT": "APT21794", "ARB": "ARB11841", "TAO": "TAO22974", "JUP": "JUP29210", "STX": "STX4847", "IMX": "IMX10603"}
TINY = ("PEPE", "SHIB")        # Yahoo rounds these to six decimals, which leaves one digit: Binance has them whole
BORN = {"WLD": "2023-07-25", "OP": "2022-06-01", "ONDO": "2024-01-19", "ARB": "2023-03-24", "SUI": "2023-05-04", "APT": "2022-10-20", "ICP": "2021-05-11", "TAO": "2023-03-07"}


def pc(v, k=1):
    return "—" if v is None else f"{v:+.{k}f}%".replace("-", "−")


def cls(v):
    return "" if v is None or abs(v) < .005 else "up" if v > 0 else "dn"


def px(v):
    """As stock.js writes it: two decimals from a dollar up, enough digits below."""
    if v >= 1e4:
        return f"${v:,.0f}"
    if v >= 1 or not v:
        return f"${v:,.2f}"
    if v >= .01:
        return f"${v:.4f}"
    k = 2
    while v * 10 ** k < 1:
        k += 1
    return f"${v:.{k + 2}f}"


def money(v, zh):
    if not v:
        return "—"
    if zh:
        return f"{v / 1e12:,.2f} 万亿美元" if v >= 1e12 else f"{v / 1e8:,.0f} 亿美元" if v >= 1e9 else f"{v / 1e8:,.1f} 亿美元"
    return f"${v / 1e12:,.2f}T" if v >= 1e12 else f"${v / 1e9:,.1f}B" if v >= 1e9 else f"${v / 1e6:,.0f}M"


def num(v, zh):
    if zh:
        return f"{v / 1e12:,.1f} 万亿" if v >= 1e12 else f"{v / 1e8:,.1f} 亿" if v >= 1e8 else f"{v / 1e4:,.0f} 万"
    return f"{v / 1e12:,.1f}T" if v >= 1e12 else f"{v / 1e9:,.1f}B" if v >= 1e9 else f"{v / 1e6:,.1f}M"


def date(s, zh):
    d = dt.date.fromisoformat(s)
    return f"{d.year} 年 {d.month} 月 {d.day} 日" if zh else f"{MON[d.month - 1]} {d.day}, {d.year}"


def bar(x, m, txt):
    return f'<td><div><i style="width:{max(1, min(100, x / m * 100)) if x and x > 0 and m else 0:.0f}%"></i><span>{txt}</span></div></td>'


def cell(v, k=1):
    return f'<td><b class="n {cls(v)}">{pc(v, k)}</b></td>'


# ---------------------------------------------------------------- the crypto histories
def coins(symbols):
    """Ten years of daily closes per coin from Yahoo, into HIST."""
    import pandas as pd

    def binance(s):
        days, t = {}, 1609459200000
        while True:
            with urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol={s}USDT&interval=1d&limit=1000&startTime={t}", timeout=20) as r:
                k = json.load(r)
            days.update({dt.datetime.fromtimestamp(x[0] / 1000, dt.timezone.utc).date(): float(x[4]) for x in k})
            if len(k) < 1000:
                D = sorted(days)
                return pd.DataFrame({"Close": [days[d] for d in D], "Adj Close": [days[d] for d in D]}, index=pd.to_datetime(D))
            t = k[-1][0] + 1

    def one(s):
        if s in TINY:
            try:
                return binance(s)
            except Exception as e:  # noqa: BLE001
                print(f"    [no history] {s}: {str(e)[:80]}")
                return None
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{COIN.get(s, s)}-USD?range=10y&interval=1d"
        for _ in range(2):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
                    x = json.load(r)["chart"]["result"][0]
                days = {}
                for t, c in zip(x["timestamp"], x["indicators"]["quote"][0]["close"]):
                    d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
                    if c and d.isoformat() >= BORN.get(s, ""):
                        days[d] = float(c)
                D = sorted(days)
                gap = max((i for i in range(1, len(D)) if (D[i] - D[i - 1]).days > 9), default=0)
                D = D[gap:]                              # Yahoo has holes in the first months of a few
                return pd.DataFrame({"Close": [days[k] for k in D], "Adj Close": [days[k] for k in D]}, index=pd.to_datetime(D))
            except Exception as e:  # noqa: BLE001
                err = e
        print(f"    [no history] {s}: {str(err)[:80]}")
    with cf.ThreadPoolExecutor(4) as ex:
        for s, df in zip(symbols, ex.map(one, symbols)):
            if df is not None and len(df) > 60:
                HIST["crypto", s] = df


# ---------------------------------------------------------------- shared pieces
def top(lang, crumbs, nm, code, st, price, chg, when, bn, bars, since=None):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    R, btn, r0 = sp.ranges(st, T, since)
    H = ('<header><div class="bcr">' + "<span>/</span>".join(f'<a href="{p}{u}">{esc(x)}</a>' for x, u in crumbs) + "</div>"
         f'<div class="top"><div><h1>{esc(nm)}<span>{code}</span></h1><div class="pr n"><b>{px(price)}</b><span class="{cls(chg)}">{pc(chg, 2)}</span></div>'
         f'<p class="ah" id="ah">{when}</p></div><div class="cx"><div class="lg n" id="lg"></div><div class="sg n" id="sg">'
         + "".join(f'<button data-v="{k}"{" class=on" if k == r0 else ""}>{x}</button>' for k, x in btn) + "</div></div></div>"
         f'<svg class="c" id="pc" role="img" aria-label="{esc(T(f"{nm}价格走势，与{bn}对比", f"{nm} price against {bn}"))}"></svg><div class="rl">{"".join(bars)}</div></header>')
    return H, R, r0


def year_bar(st, price, T):
    lo, hi = min(st["lo"], price), max(st["hi"], price)
    full = st["at"]["1y"] is not None
    return sp._bar(T("过去一年的价格区间" if full else "上市以来的价格区间", "52-week range" if full else "Range since listing"),
                   T(f"离最高点 {pc((price / hi - 1) * 100)}，离最低点 {pc((price / lo - 1) * 100)}", f"{pc((price / hi - 1) * 100)} from the high, {pc((price / lo - 1) * 100)} from the low"),
                   (price - lo) / ((hi - lo) or 1) * 100, None, [T("最低 ", "Low ") + px(lo), "", T("最高 ", "High ") + px(hi)])


def rank_bar(title, v, pool, text, fmt, T):
    s = sorted(pool)
    return sp._bar(title, text, bisect.bisect_left(s, v) / max(1, len(s) - 1) * 100, 50, [T("最低 ", "Low ") + fmt(s[0]), T("中位数 ", "Median ") + fmt(statistics.median(s)), T("最高 ", "High ") + fmt(s[-1])])


def tail(lang, qas, links, src):
    zh = lang == "zh"
    return (f'<section class="qa"><h2>{"常见问题" if zh else "Questions"}</h2><div>' + "".join(f"<details{'' if i else ' open'}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>" for i, (a, b) in enumerate(qas))
            + '</div></section><section class="cl"><div class="lk">' + "".join(f'<a class="go" href="{u}"{" target=_blank rel=\"noopener nofollow\"" if u.startswith("http") else ""}>{esc(x)}</a>' for x, u in links) + f'</div><p class="nt">{src}</p></section>')


def facts(h2, paras, tags, fx):
    return (f'<section class="light fx"><h2>{h2}</h2><div>' + "".join(f"<p>{esc(x)}</p>" for x in paras if x) + (f'<div class="tags">{"".join(tags)}</div>' if tags else "") + "<dl>"
            + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in fx if b and b != "—") + "</dl></div></section>")


def data(nm, bn, st, price, R, r0):
    return dict(nm=nm, cur="$", bn=bn, asof=st["end"], price=price, rg=R, r0=r0, w=st["w"], d=st["d"], mdd=round(st["mdd"], 1), yr=st["years"])


# ---------------------------------------------------------------- ETF
def etf(lang, x, r, ST, M, names):
    """x: the profile in generate_site.ETFS; r: today's row of data/market.json; M: all rows."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p, t, st = "/zh" if zh else "", x["t"], ST[x["t"]]
    path, nm = f"{p}/etf/{t}.html", x["n_zh"] if zh else x["n"]
    grp = pa.group_of(x.get("cat"))
    gname = pa.GROUP_NAME[grp][1 if zh else 0]
    b = bench(t, grp)
    bn, proxy = BENCH[b][0 if zh else 1], BENCH[b][2:]
    price = st["price"]
    mem = [m for m in g.ETFS if pa.group_of(m.get("cat")) == grp and m["t"] in ST]
    fee = pa.fnum(x.get("exp"))
    fees = [v for v in (pa.fnum(m.get("exp")) for m in mem) if v is not None]
    ann = lambda s: None if s["r5y"] is None else ((1 + s["r5y"] / 100) ** .2 - 1) * 100  # noqa: E731
    a5, pool = ann(st), [v for v in (ann(ST[m["t"]]) for m in mem) if v is not None]
    yld = (r.get("yld") or 0) * 100 or None

    bars = [year_bar(st, price, T)]
    if fee is not None and len(fees) >= 5:
        k = sum(f < fee for f in fees)
        bars.append(rank_bar(T(f"管理费在{gname}ETF 里的位置", f"Fee among {gname} ETFs"), fee, fees,
                             T(f"一年 {fee:.2f}%，1 万美元收 {fee * 100:.0f} 美元", f"{fee:.2f}% a year, ${fee * 100:.0f} on $10,000"), lambda v: f"{v:.2f}%", T))
    if a5 is not None and len(pool) >= 5:
        k = sum(v > a5 for v in pool) + 1
        bars.append(rank_bar(T(f"5 年年化回报，和{gname}ETF 比", f"5-year return among {gname} ETFs"), a5, pool, T(f"每年 {pc(a5)}，{len(pool)} 只里排第 {k}", f"{pc(a5)} a year, number {k} of {len(pool)}"), pc, T))
    end = dt.date.fromisoformat(st["end"])
    H, R, r0 = top(lang, [(T("首页", "Home"), "/"), ("ETF", "/etf/")], nm, t, st, price, st["chg"], T(f"{end.month} 月 {end.day} 日收盘价", f"Close of {date(st['end'], False)}"), bn, bars, T("成立以来", "since launch"))

    # ---- holdings: only what the fund's own filing says, never the old hand-written lists
    hold, sec = r.get("top") or [], r.get("sec") or []
    if len(hold) >= 5:
        lab = lambda s: esc((names.get(s) or (s, s))[0 if zh else 1])  # noqa: E731
        link = lambda s: f'<a href="{p}/stock/{s}.html">{lab(s)}</a>' if s in names else esc(s)  # noqa: E731
        s10, m1 = sum(w for _, w in hold), hold[0][1]
        h2 = T(f"前 {len(hold)} 大持仓占 {s10:.0f}%，第一大是{lab(hold[0][0])}", f"The top {len(hold)} holdings are {s10:.0f}% of the fund, led by {lab(hold[0][0])}")
        L = [f'<div><span>{link(s)}</span><i style="width:{w / m1 * 100:.0f}%"></i><b class="n">{w:.1f}%</b></div>' for s, w in hold]
        S = "".join(f'<div><span>{esc(SEC.get(s, s) if zh else s)}</span><i style="width:{w / sec[0][1] * 100:.0f}%"></i><b class="n">{w:.1f}%</b></div>' for s, w in sec)
        two = (f'<div><h3>{T("持仓", "Holdings")}</h3><div class="mix">{"".join(L)}</div></div><div><h3>{T("行业", "Sectors")}</h3><div class="mix">{S}</div></div>' if sec else
               f'<div><div class="mix">{"".join(L[:5])}</div></div><div><div class="mix">{"".join(L[5:])}</div></div>')
        H += (f'<section class="light"><h2>{h2}</h2><div class="two eq">{two}'
              + f'</div><p class="nt">{T("取自基金最近一次披露的持仓。", "From the fund’s latest published holdings.")}</p></section>')
    H += sp.risk(st, t, T, cls, pc, bn, proxy).replace(' style="padding-top:0"', "", 1)

    # ---- the group
    rel = sorted((m for m in mem if m["t"] != t), key=lambda m: (m.get("cat") != x.get("cat"), -(M[m["t"]].get("aum") or 0)))[:8]
    if len(rel) >= 3:
        rows = sorted(rel + [x], key=lambda m: -(M[m["t"]].get("aum") or 0))
        mf, ma = max(pa.fnum(m.get("exp")) or 0 for m in rows), max(M[m["t"]].get("aum") or 0 for m in rows)
        body = ""
        for m in rows:
            s, f, a = ST[m["t"]], pa.fnum(m.get("exp")), M[m["t"]].get("aum")
            body += (f'<tr{" class=me" if m is x else ""}><td><a href="{p}/etf/{m["t"]}.html">{m["t"]}</a><span>{esc(m["n_zh"] if zh else m["n"])}</span></td>' + bar(f, mf, f"{f:.2f}%" if f is not None else "—") + bar(a, ma, money(a, zh))
                     + cell(s["r1y"]) + cell(ann(s)) + f'<td class="n">{pc(s["mdd"], 0)}</td></tr>')
        H += (f'<section style="padding-top:0"><h2>{T("和同类 ETF 放在一起看", "Next to similar funds")}</h2><p class="sub">{T("按规模从大到小。回报含分红，最大回撤看近十年或成立以来。", "Largest first. Returns include distributions; the worst fall covers ten years or since launch.")}</p><div class="pt n" tabindex="0"><table><tr><th>ETF</th>'
              f'<th>{T("管理费", "Fee")}</th><th>{T("规模", "Assets")}</th><th>{T("近 1 年", "1 year")}</th><th>{T("5 年年化", "5 years, a year")}</th><th>{T("最大回撤", "Worst fall")}</th></tr>{body}</table></div></section>')

    cat = T(CAT.get(x.get("cat"), x.get("cat")), x.get("cat"))
    r1, s1 = st["r1y"], st["s1y"]
    story = T(f"截至 {date(st['end'], 1)}，{t} 收盘价 {price:,.2f} 美元" + (f"，近一年{'涨' if r1 >= 0 else '跌'} {abs(r1):.1f}%（含分红），同期{bn}{'涨' if s1 >= 0 else '跌'} {abs(s1):.1f}%" if r1 is not None else "") + "。",
              f"{t} closed at ${price:,.2f} on {date(st['end'], 0)}" + (f", returning {r1:+.1f}% over the year with distributions against {s1:+.1f}% for {bn}" if r1 is not None else "") + ".")
    H += facts(T("这只基金", "The fund"), [x["desc_zh"] if zh else x["desc"], story], [f"<span>{esc(cat)}</span>"] if cat else [],
               [(T("管理费", "Expense ratio"), f"{fee:.2f}%" if fee is not None else None), (T("规模", "Assets"), money(r.get("aum"), zh)), (T("过去一年分红率", "Yield, 12 months"), f"{yld:.2f}%" if yld else None),
                (T("持仓市盈率", "P/E of holdings"), f'{r["pe"]:.1f}' if r.get("pe") else None), ("Beta", f'{r["beta"]:.2f}' if r.get("beta") else None), (T("近一年波动率", "Volatility, 1 year"), f'{st["vol"]:.0f}%' if st["vol"] else None),
                (T("发行商", "Issuer"), esc(x.get("iss") or "")), (T("成立日期", "Launched"), esc(x.get("inc") or ""))])
    qas = []
    if fee is not None:
        qas.append((T(f"{t} 的管理费是多少？", f"What is {t}'s expense ratio?"), T(f"每年 {fee:.2f}%，投 1 万美元一年约 {fee * 100:.0f} 美元，已经从基金净值里扣掉。", f"{fee:.2f}% a year, about ${fee * 100:.0f} on every $10,000, already taken out of the fund's price.")))
    if r1 is not None:
        qas.append((T(f"{t} 过去一年和{bn}比怎么样？", f"How has {t} done against {bn} over the past year?"),
                    T(f"截至 {st['end']} 的一年，{t} 含分红回报 {pc(r1)}，{bn}是 {pc(s1)}。" + (f"近 5 年每年 {pc(a5)}。" if a5 is not None else ""), f"In the year to {st['end']} {t} returned {pc(r1)} with distributions, against {pc(s1)} for {bn}." + (f" Over five years it returned {pc(a5)} a year." if a5 is not None else ""))))
    qas.append((T(f"{t} 最多跌过多少？", f"What was {t}'s largest fall?"),
                T(f"{abs(st['mdd']):.1f}%，从 {date(st['mdd_peak'], 1)}跌到 {date(st['mdd_trough'], 1)}" + (f"，{date(st['mdd_rec'], 1)}回到原来的高点。" if st["mdd_rec"] else "，到现在还没有回到原来的高点。"),
                  f"{abs(st['mdd']):.1f}%, from {date(st['mdd_peak'], 0)} to {date(st['mdd_trough'], 0)}" + (f"; it was back at the old high on {date(st['mdd_rec'], 0)}." if st["mdd_rec"] else "; it has not recovered yet."))))
    H += tail(lang, qas, [(T("全部 ETF", "All ETFs"), f"{p}/etf/"), (T("美股个股大全", "All US stocks"), f"{p}/stock/list/"), (T("定投计算器", "Compound calculator"), f"{p}/calculator/compound.html"), ("Yahoo Finance", f"https://finance.yahoo.com/quote/{t}")],
              T(f"数据截至 {st['end']}，每个交易日收盘后更新，来自雅虎财经。管理费和基金简介由本站整理。仅供研究参考，不构成投资建议。", f"Data to {st['end']} from Yahoo Finance, updated after each US close. Fees and descriptions compiled by this site. For research, not investment advice."))
    title = T(f"{t} {nm}：费率、持仓与历史回报 | 珍兴资本 ZX Capital", f"{t} ETF: {nm} Returns, Holdings & Fees | ZX Capital")
    charge = "" if fee is None else T(f"，管理费 {fee:.2f}%", f", {fee:.2f}% fee")
    desc = T(f"{nm}（{t}）{charge}。{story}{x['desc_zh']}", f"{nm} ({t}){charge}. {story} {x['desc']}")[:155]
    ld = seo.ld({"@type": "FinancialProduct", "name": f"{t} - {x['n']}", "description": x["desc_zh"] if zh else x["desc"], "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), ("ETF", f"{p}/etf/"), (t, path)], qas, st["end"])
    ui.page(lang, title, desc, path, H, "stock", data(t, bn, st, round(price, 4), R, r0), "/etf/", ld)


def bench(t, grp):
    return {"SPY": "QQQ", "AGG": "TLT"}.get(t) or ("AGG" if grp == "bond" else "SPY")


# ---------------------------------------------------------------- crypto
def coin(lang, x, r, ST, M, when):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p, s, st = "/zh" if zh else "", x["s"], ST[x["s"]]
    path, nm = f"{p}/crypto/{s}.html", x["n_zh"] if zh else x["n"]
    b = "ETH" if s == "BTC" else "BTC"
    bn = {"ETH": T("以太坊", "Ether"), "BTC": T("比特币", "Bitcoin")}[b]
    price, ath = r["price"], r.get("ath")
    vols = [v["vol"] for v in ST.values() if v["vol"]]
    bars = [year_bar(st, price, T)]
    if ath and r.get("athd"):
        bars.append(sp._bar(T("离历史最高价", "Against the all-time high"), T(f"低 {(1 - price / ath) * 100:.0f}%，要涨 {(ath / price - 1) * 100:,.0f}% 才能回去", f"{(1 - price / ath) * 100:.0f}% below; it takes +{(ath / price - 1) * 100:,.0f}% to get back") if price < ath * .999 else T("就在历史最高价", "At its all-time high"),
                            price / ath * 100, None, ["$0", "", T("最高 ", "High ") + px(ath)]))
    if st["vol"]:
        vb = ST[b]["vol"]
        k = st["vol"] / vb
        bars.append(rank_bar(T(f"近一年波动率，和这里 {len(vols)} 个币比", f"One-year volatility among {len(vols)} coins"), st["vol"], vols,
                             T(f"{st['vol']:.0f}%，是{bn}的 {k:.1f} 倍", f"{st['vol']:.0f}%, {k:.1f} times {bn}"), lambda v: f"{v:.0f}%", T))
    H, R, r0 = top(lang, [(T("首页", "Home"), "/"), (T("加密货币", "Crypto"), "/crypto/")], nm, s, st, price, r.get("ch24"), T(f"过去 24 小时。读取时间：北京时间 {when[0]}", f"Past 24 hours. Read {when[1]}"), bn, bars, T("有数据以来", "since data began"))
    H += sp.risk(st, nm if zh else s, T, cls, pc, bn, ("", ""), ("", "Data start")).replace(' style="padding-top:0"', "", 1)

    order = [c for c in sorted(M, key=lambda c: -(M[c].get("mc") or 0)) if c in ST]
    i = order.index(s)
    lo = max(0, min(i - 4, len(order) - 9))
    rows, mc = order[lo:lo + 9], max(M[c].get("mc") or 0 for c in order[lo:lo + 9])
    P = {c["s"]: c for c in g.CRYPTOS}
    body = "".join(f'<tr{" class=me" if c == s else ""}><td><a href="{p}/crypto/{c}.html">{esc(P[c]["n_zh"] if zh else P[c]["n"])}</a><span>{c}</span></td>' + bar(M[c].get("mc"), mc, money(M[c].get("mc"), zh)) + cell(M[c].get("ch7")) + cell(ST[c]["r1y"])
                   + f'<td class="n">{pc((M[c]["price"] / M[c]["ath"] - 1) * 100, 0) if M[c].get("ath") else "—"}</td></tr>' for c in rows)
    H += (f'<section style="padding-top:0"><h2>{T("市值相近的币", "Coins of similar size")}</h2><div class="pt n" tabindex="0"><table><tr><th>{T("币种", "Coin")}</th><th>{T("市值", "Market cap")}</th><th>{T("7 天", "7 days")}</th><th>{T("近 1 年", "1 year")}</th><th>{T("离历史高点", "From the high")}</th></tr>{body}</table></div></section>')

    mc, sup, mx, r1, s1 = r.get("mc"), r.get("supply"), r.get("max"), st["r1y"], st["s1y"]
    story = T(f"{nm}现价 {px(price)[1:]} 美元" + (f"，市值约 {money(mc, 1)}，排第 {r['rank']}" if mc and r.get("rank") else "") + (f"。近一年{'涨' if r1 >= 0 else '跌'} {abs(r1):.1f}%，同期{bn}{'涨' if s1 >= 0 else '跌'} {abs(s1):.1f}%" if r1 is not None else "") + "。",
              f"{nm} trades at {px(price)}" + (f", worth about {money(mc, 0)} in all, rank {r['rank']}" if mc and r.get("rank") else "") + (f". Over the past year it returned {r1:+.1f}%, against {s1:+.1f}% for {bn}" if r1 is not None else "") + ".")
    H += facts(T("这个币", "The coin"), [x["desc_zh"] if zh else x["desc"], story], [],
               [(T("市值", "Market cap"), money(mc, zh)), (T("24 小时成交额", "Volume, 24 hours"), money(r.get("vol"), zh)), (T("成交额占市值", "Volume / market cap"), f"{r['vol'] / mc * 100:.1f}%" if r.get("vol") and mc else None), (T("占加密市场", "Share of all crypto"), f"{r['dom']:.1f}%" if r.get("dom") and r["dom"] >= .05 else None),
                (T("流通量", "In circulation"), num(sup, zh) if sup else None), (T("最大供应量", "Maximum supply"), num(mx, zh) if mx else T("没有上限", "No cap")), (T("已流通", "Issued so far"), f"{min(100, sup / mx * 100):.0f}%" if sup and mx else None),
                (T("历史最高价", "All-time high"), px(ath) if ath else None), (T("最高价日期", "Date of the high"), r.get("athd"))])
    qas = []
    if ath and r.get("athd"):
        qas.append((T(f"{nm}历史最高价是多少？", f"What is the all-time high of {nm} ({s})?"), T(f"{px(ath)}，出现在 {date(r['athd'], 1)}。现在的价格比它低 {(1 - price / ath) * 100:.1f}%。", f"{px(ath)}, on {date(r['athd'], 0)}. The price is now {(1 - price / ath) * 100:.1f}% below it.")))
    qas.append((T(f"{nm}有发行上限吗？", f"Does {nm} have a maximum supply?"), T(f"有，上限 {num(mx, 1)}枚，已经流通 {min(100, sup / mx * 100):.0f}%。" if mx and sup else "没有固定上限。" + (f"目前流通约 {num(sup, 1)}枚。" if sup else ""),
                f"Yes: {num(mx, 0)}, of which {min(100, sup / mx * 100):.0f}% is in circulation." if mx and sup else "There is no fixed cap." + (f" About {num(sup, 0)} are in circulation." if sup else ""))))
    if r1 is not None:
        qas.append((T(f"{nm}过去一年涨了还是跌了？", f"How has {nm} done over the past year?"), T(f"{'涨' if r1 >= 0 else '跌'} {abs(r1):.1f}%，同期{bn}{'涨' if s1 >= 0 else '跌'} {abs(s1):.1f}%。", f"It returned {pc(r1)}, against {pc(s1)} for {bn}.")))
    links = [(T("全部币种", "All coins"), f"{p}/crypto/"), (T("DeFi 收益率", "DeFi yields"), f"{p}/defi/")]
    if s == "BTC":
        links.insert(1, (T("比特币看板", "Bitcoin dashboard"), f"{p}/btc/"))
    H += tail(lang, qas, links, T(f"现价、市值和供应量来自 CoinGecko，每天更新一次，读取时间北京时间 {when[0]}；历史价格来自{"币安" if s in TINY else "雅虎财经"}，按 UTC 每天收盘。仅供研究参考，不构成投资建议。", f"Price, market cap and supply from CoinGecko, refreshed once a day, read {when[1]}; price history from {"Binance" if s in TINY else "Yahoo Finance"}, daily at the UTC close. For research, not investment advice."))
    title = T(f"{nm}（{s}）价格走势、市值与历史最高价 | 珍兴资本 ZX Capital", f"{nm} ({s}) Price, Market Cap & All-Time High | ZX Capital")
    ld = seo.ld({"@type": "WebPage", "name": title, "description": story, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("加密货币", "Crypto"), f"{p}/crypto/"), (nm, path)], qas, st["end"])
    ui.page(lang, title, (story + (x["desc_zh"] if zh else " " + x["desc"]))[:155], path, H, "stock", data(nm if zh else s, bn, st, price, R, r0), "/crypto/", ld)


def board(lang, ST, M, when):
    """/crypto/: every coin on one page, with its year drawn small."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p, P = "/zh" if zh else "", {c["s"]: c for c in g.CRYPTOS}
    path = f"{p}/crypto/"
    order = [c for c in sorted(M, key=lambda c: -(M[c].get("mc") or 0)) if c in P]
    off = {c: (M[c]["price"] / M[c]["ath"] - 1) * 100 for c in order if M[c].get("ath")}
    r1 = {c: ST[c]["r1y"] for c in order if c in ST and ST[c]["r1y"] is not None}
    up = sum(v > 0 for v in r1.values())
    med = statistics.median(off.values())
    beat = sum(v > r1["BTC"] for c, v in r1.items() if c != "BTC") if "BTC" in r1 else None
    body = ""
    for c in order:
        r, st, v = M[c], ST.get(c), []
        if st:
            v = st["d"]["a"][::6][-61:] + st["d"]["a"][-1:]
        lo, hi = (min(v), max(v)) if v else (0, 1)
        pts = " ".join(f"{i / (len(v) - 1) * 120:.1f},{31 - (y - lo) / ((hi - lo) or 1) * 28:.1f}" for i, y in enumerate(v))
        svg = f'<svg viewBox="0 0 120 34" aria-hidden="true"><polyline points="{pts}" class="{"u" if v[-1] >= v[0] else "d"}"/></svg>' if v else "—"
        o = off.get(c)
        cel = lambda q, k=1: f'<td data-v="{"" if q is None else round(q, 2)}" class="{cls(q)}">{pc(q, k)}</td>'  # noqa: E731
        body += (f'<tr><td><a href="{p}/crypto/{c}.html"><b>{esc(P[c]["n_zh"] if zh else P[c]["n"])}</b><small>{c}</small></a></td><td data-v="{r["price"]}">{px(r["price"])}</td>' + cel(r.get("ch24")) + cel(r.get("ch7")) + cel(r1.get(c))
                 + f'<td class="sp">{svg}</td><td data-v="{r.get("mc") or 0}">{money(r.get("mc"), zh)}</td><td data-v="{"" if o is None else round(o, 1)}" class="of"><u><i style="width:{100 + (o or -100):.0f}%"></i></u>{pc(o, 0)}</td></tr>')
    hd = [T("币种", "Coin"), T("价格", "Price"), T("24 小时", "24 hours"), T("7 天", "7 days"), T("近 1 年", "1 year"), T("一年走势", "The year"), T("市值", "Market cap"), T("离历史高点", "From the high")]
    lede = T(f"{len(order)} 个主要加密货币的价格、市值、近一年走势和离历史高点的距离，每个币都有单独页面。", f"Price, market cap, the past year and the distance from the all-time high for {len(order)} major coins, each with its own page.")
    kp = [(T("比特币", "Bitcoin"), px(M["BTC"]["price"]), pc(M["BTC"].get("ch24")) + T("，24 小时", " in 24 hours")),
          (T("比特币占加密市场", "Bitcoin share of crypto"), f'{M["BTC"]["dom"]:.0f}%' if M["BTC"].get("dom") else "—", T("按市值", "by market cap")),
          (T("近一年上涨", "Up over a year"), f"{up} / {len(r1)}", T(f"{beat} 个跑赢比特币", f"{beat} beat Bitcoin") if beat is not None else ""),
          (T("离历史高点的中位数", "Median fall from the high"), pc(med, 0), T(f"{len(off)} 个币", f"{len(off)} coins"))]
    import gen_btc
    X = gen_btc.read("btc_extra.json")
    stb, tvl, fg = X["stable"], X["tvl"], X["fng"]["v"][-1]
    band = next(b for b in gen_btc.BANDS if b[0] <= fg < b[1])
    kp.insert(2, (T("恐惧贪婪指数", "Fear and Greed"), str(fg), T(band[2], band[3])))
    yr = lambda w: (w[-1][1] / w[-53][1] - 1) * 100  # noqa: E731
    peak = lambda w: max(w, key=lambda r: r[1])  # noqa: E731
    bn = lambda v: T(f"{v * 10:,.0f} 亿美元", f"${v:,.0f}B")  # noqa: E731
    ym = lambda t: T(f"{t[:4]} 年 {int(t[5:7])} 月", f"{MON[int(t[5:7]) - 1]} {t[:4]}")  # noqa: E731
    sm = max(r[2] for r in stb["top"])
    H = ('<main class="bt">' + gen_btc.tabs("/crypto/", zh) + f'<header class="ph"><div><h1>{T("加密货币", "Cryptocurrencies")}</h1><p class="sub">{esc(lede)}</p></div></header>'
         f'<section style="padding-top:22px"><div class="cts"><div class="sg" id="cp">' + "".join(f'<button type="button" data-v="{i}"{"" if i else " class=on"}>{t}</button>' for i, t in enumerate((T("24 小时", "24 hours"), T("7 天", "7 days"), T("近 1 年", "1 year"))))
         + f'</div><span class="r" id="cs"></span></div><div class="tm2" id="cmap"></div><p class="nt">{T("方块按市值的平方根画，小币也看得清。颜色是涨跌，点一个看详情。", "Tiles go by the square root of market cap, so small coins stay legible. Colour is the price move; pick one for details.")}</p>'
         '<dl class="kq">' + "".join(f'<div><dt>{a}</dt><dd class="n">{b_}</dd><dd><small>{c}</small></dd></div>' for a, b_, c in kp) + '</dl></section><section class="cb" style="padding-top:0"><div class="tw"><table id="ct"><thead><tr>'
         + "".join(f"<th>{h}</th>" if i in (0, 5) else f'<th><button type="button">{h}</button></th>' for i, h in enumerate(hd)) + f'</tr></thead><tbody>{body}</tbody></table></div><p class="nt">'
         + T(f"默认按市值从大到小，点表头换排序。价格和市值来自 CoinGecko，每天更新一次，读取时间北京时间 {when[0]}；走势来自雅虎财经和币安。仅供研究参考，不构成投资建议。", f"Largest first; click a header to sort. Price and market cap from CoinGecko, refreshed once a day, read {when[1]}; price history from Yahoo Finance and Binance. For research, not investment advice.")
         + f'</p></section><section><div class="tw2"><div><h2 data-s="stb">{T("稳定币总量", "Stablecoins")} {bn(stb["w"][-1][1])}</h2><p class="sub">{T(f"可以看作停在场内的美元，一年来{"增加" if yr(stb["w"]) > 0 else "减少"} {abs(yr(stb["w"])):.0f}%。", f"Roughly the dollars waiting on the sidelines, {"up" if yr(stb["w"]) > 0 else "down"} {abs(yr(stb["w"])):.0f}% over a year.")}</p><svg class="ch" id="stb" style="margin-top:16px"></svg></div>'
         f'<div><h2 data-s="tvl">{T("DeFi 锁仓", "DeFi value locked")} {bn(tvl["w"][-1][1])}</h2><p class="sub">{T(f"存在链上协议里的资产，一年来{"增加" if yr(tvl["w"]) > 0 else "减少"} {abs(yr(tvl["w"])):.0f}%，最高是 {ym(peak(tvl["w"])[0])}的 {bn(peak(tvl["w"])[1])}。", f"Assets deposited in on-chain protocols, {"up" if yr(tvl["w"]) > 0 else "down"} {abs(yr(tvl["w"])):.0f}% over a year; the peak was {bn(peak(tvl["w"])[1])} in {ym(peak(tvl["w"])[0])}.")}</p><svg class="ch" id="tvl" style="margin-top:16px"></svg></div></div>'
         f'<h3 style="margin-top:44px">{T("最大的美元稳定币", "The largest dollar stablecoins")}</h3><div class="fm">' + "".join(f'<div><span class="n">{i + 1}</span><div>{esc(r[0])}<small>{esc(r[1])}</small></div><b>{bn(r[2]) if r[2] >= 10 else T(f"{r[2] * 10:.1f} 亿美元", f"${r[2]:.1f}B")}<small class="{cls(r[3])}">{T("一个月 ", "month ")}{pc(r[3], 1)}</small></b><i><u style="width:{max(.6, r[2] / sm * 100):.1f}%"></u></i></div>' for i, r in enumerate(stb["top"]))
         + f'</div><p class="nt">{T("稳定币和锁仓数据来自 DefiLlama，恐惧贪婪指数来自 alternative.me。", "Stablecoin and DeFi figures from DefiLlama; Fear and Greed from alternative.me.")}</p></section></main>')
    D = dict(base=f"{p}/crypto/", coins=[[c, P[c]["n_zh"] if zh else P[c]["n"], M[c]["mc"], [None if v is None else round(v, 2) for v in (M[c].get("ch24"), M[c].get("ch7"), r1.get(c))]] for c in order if M[c].get("mc")], stb=stb["w"], tvl=tvl["w"])
    title = T(f"加密货币行情：{len(order)} 个主要币种的价格、市值与历史高点 | 珍兴资本", f"Crypto Prices: {len(order)} Major Coins, Market Cap & Distance from the High | ZX Capital")
    ld = seo.ld({"@type": "CollectionPage", "name": title, "description": lede, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("加密货币", "Crypto"), path)], (), ST["BTC"]["end"])
    ui.page(lang, title, lede, path, H, "coins", D, "/crypto/", ld, extra_js=("btc.js",), css=("btabs.css", "shr.css", "btc.css"))


# ---------------------------------------------------------------- everything
def build(d):
    """d: data/market.json. Returns the number of pages written."""
    from picks_content import ETF_ORDER
    E = {r["t"]: r for r in d["etfs"] if "err" not in r}
    C = {r["s"]: r for r in d["cryptos"] if r.get("price")}
    try:
        with open(os.path.join(ROOT, "data", "us_stocks.json"), encoding="utf-8") as f:
            names = {r["t"]: (r["zh"], r["en"]) for r in json.load(f)["rows"]}
    except (OSError, KeyError, ValueError):
        names = {}
    made, ST = 0, {}

    def study(kind, t, df, b, per):
        try:
            cut = df.index[-1].date()
            df = df[[x.date() >= sp._minus(cut, 10) for x in df.index]]
            return sp.history(df, b, per)
        except Exception as e:  # noqa: BLE001 - one odd series must not stop the rest
            print(f"  [skip] {kind} {t}: {str(e)[:90]}")
    if all(("etf", b) in HIST for b in BENCH):
        for x in g.ETFS:
            t = x["t"]
            if ("etf", t) in HIST and t in E and not E[t].get("carried"):
                st = study("etf", t, HIST["etf", t], HIST["etf", bench(t, pa.group_of(x.get("cat")))], 252)
                if st:
                    ST[t] = st
        for x in g.ETFS:
            if x["t"] in ST and x["t"] not in ETF_ORDER:
                for lang in ("en", "zh"):
                    etf(lang, x, E[x["t"]], ST, E, names)
                    made += 1
    CS = {}
    if ("crypto", "BTC") in HIST and ("crypto", "ETH") in HIST:
        for s, r in C.items():
            df = HIST.get(("crypto", s))
            if df is None:
                continue
            if abs(float(df["Close"].iloc[-1]) / r["price"] - 1) > .12:
                print(f"  [skip] crypto {s}: Yahoo {float(df['Close'].iloc[-1]):.6g}, CoinGecko {r['price']:.6g}")
                continue
            df = df.copy()
            df.iloc[-1] = r["price"]                      # today's bar is still open; the page shows one price
            HIST["crypto", s] = df
        for s in C:
            if ("crypto", s) in HIST:
                st = study("crypto", s, HIST["crypto", s], HIST["crypto", "ETH" if s == "BTC" else "BTC"], 365)
                if st:
                    CS[s] = st
        t = dt.datetime.strptime(d["fetched_utc"], "%Y-%m-%dT%H:%M:%SZ")
        b = t + dt.timedelta(hours=8)
        when = (f"{b.month} 月 {b.day} 日 {b:%H:%M}", f"{MON[t.month - 1]} {t.day}, {t:%H:%M} UTC")
        if "BTC" in CS and "ETH" in CS:
            for x in g.CRYPTOS:
                if x["s"] in CS:
                    for lang in ("en", "zh"):
                        coin(lang, x, C[x["s"]], CS, C, when)
                        made += 1
            for lang in ("en", "zh"):
                board(lang, CS, C, when)
                made += 1
    return made
