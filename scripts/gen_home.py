#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build the portal pages: the homepage, the three market hubs, About, and the
sitemap — each in English and under /zh/.

    /    /a-share/    /hk/    /us/    /about.html    sitemap.xml

The homepage used to be generate_site.gen_homepage(): a generic hero, a stats
row counting pages, and an ETF table typed in by hand in March that nobody
ever refreshed. It said nothing about the A-share or Hong Kong sections. Now
every number on it is read from the same data files the section pages use,
and it is rebuilt by the same daily workflow.

How fresh each tool is gets shown in the browser instead of baked in: every
tool row fetches that tool's own data file (they are all 3–20 KB gzipped, and
GitHub Pages sends Access-Control-Allow-Origin: *, so the sub-domains work
too) and prints when it last updated, amber if it has gone quiet.

    python scripts/gen_home.py
"""
import datetime
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_argv, sys.argv = sys.argv, ["gen_home"]
os.chdir(ROOT)
import generate_site as g  # noqa: E402
sys.argv = _argv


def esc(s):
    return g.e(str(s))


def load(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- tool catalogue
# Every tool in the nav, with what it is for and where its freshness comes
# from. `src` is fetched by the browser; `ts` is the dotted path to the
# timestamp inside it; `stale` is how many hours of silence before the chip
# turns amber (generous, because weekends are quiet). `src=None` means the page
# pulls its numbers live in the browser, so there is no file to date.
LOF = "https://lof.zxcapitalgroup.com/"
OPT = "https://options.zxcapitalgroup.com/"
USO = "https://usoption.zxcapitalgroup.com/"

TOOLS = {
    "/a-share/unlock/": dict(
        en=("Lockup Expiries", "Restricted stock coming free, month by month and by board, "
                               "against each board's float."),
        zh=("解禁日历", "前后各 12 个月的限售解禁规模，按板块拆分，并对照各板块流通市值。"),
        src="/data/unlock.json", ts="fetched_utc", stale=80),
    "/a-share/stock/": dict(
        en=("Stocks", "A page for each of 1,500 larger A-shares: PE and PB against their own five years, results, dividends, lockups."),
        zh=("A股个股与选股", "约 1500 只大中盘股的单独页面，加上高股息、三年高 ROE、神奇公式、格雷厄姆、PEG、估值低位、红利低波 7 个经典选股策略，按最新财报每日重算。"),
        src="/data/a_stocks.json", ts="fetched_utc", stale=80),
    "/a-share/futures/": dict(
        en=("Index Futures", "Rolling, hedging, spreads and option overlays with China's index futures, tested on every contract (Chinese)."),
        zh=("股指期货", "滚 IC、滚 IM、对冲、跨期和期权增强，每种做法的历年收益和具体操作；今日贴水实时更新。"),
        src="/data/ixf/meta.json", ts="fetched_utc", stale=80),
    "/a-share/new-funds/": dict(
        en=("New Fund Issuance", "How much new Chinese mutual funds raise each month, equity split from bonds, "
                                 "against the CSI 300."),
        zh=("新发基金", "每月新基金募集规模，权益与债券分开，对照沪深 300，看场外增量资金。"),
        src="/data/newfunds.json", ts="fetched_utc", stale=80),
    LOF: dict(
        en=("LOF Arbitrage", "Premium and discount to NAV across 350 listed funds, "
                             "with subscription limits."),
        zh=("LOF 套利", "350 只 LOF 的场内溢价与折价，附申购限额与净值日期。"),
        src=LOF + "data/limits.json", ts="_meta.updated", stale=80),
    OPT: dict(
        en=("ETF Options", "Seller yields on the nine A-share ETF option chains."),
        zh=("A股期权", "九条 A 股 ETF 期权链的卖方年化收益率与隐含波动率。"),
        src=OPT + "data/index.json", ts="updated", stale=80),
    "/cb/": dict(
        en=("Convertible Bonds", "Price, premium and yield to maturity for every listed convertible, "
                                 "with seven common screens."),
        zh=("可转债", "全市场转债的价格、转股溢价率与到期收益率，附双低、强赎、下修等七种筛选。"),
        src="/data/cb.json", ts="fetched_utc", stale=80),
    "/hk/": dict(
        en=("Hong Kong Market", "The Hang Seng and tech indexes, a map of 150 shares, 14 sectors and the shares people watch, side by side."),
        zh=("港股大盘", "恒指和恒生科技走势、150 只港股热力图、14 个板块涨跌，腾讯、阿里、智谱、MiniMax 等明星股对比，南向资金。"),
        src="/data/hk_market.json", ts="updated", stale=120),
    "/hk/stock/": dict(
        en=("Hong Kong Stocks", "A page each for the most followed Hong Kong shares: today's chart, P/E against its past, results, dividends, mainland holdings."),
        zh=("港股个股", "港股通持有的全部股票和热门公司，每只一页：当天和十年走势、市盈率历史、业绩、分红、内地资金持股、同行对比。"),
        src="/data/hk_stocks.json", ts="fetched_utc", stale=120),
    "/hk/ipo/": dict(
        en=("IPO Calendar", "What is open now, entry cost and dates, and how the last three "
                            "months of listings traded."),
        zh=("打新日历", "正在招股的新股与入场费，以及近三个月上市新股的超购、中签与首日表现。"),
        src="/data/hkipo.json", ts="fetched_utc", stale=80),
    "/hk/ipo-grey/": dict(
        en=("IPO Grey Market", "Grey-market prices of this year's Hong Kong IPOs against their first day."),
        zh=("新股暗盘", "今年港股新股的暗盘盘初价和收盘价，和首日表现的对比，单只新股从暗盘到上市的走势。"),
        src=None, static=True),
    "/hk/bank-cards/": dict(
        en=("Hong Kong Bank Cards", "Opening an account with a mainland ID, monthly fees and use in the mainland. In Chinese."),
        zh=("香港银行卡", "15 家香港银行：内地身份证怎么开户、月费怎么免、在内地取现和消费收多少钱。"),
        src=None, static=True),
    "/valuation/": dict(
        en=("Valuation Dashboard", "PE, forward PE, PEG, PB, ROE, yield and leverage for "
                                   "138 large caps in nine sectors."),
        zh=("估值看板", "138 只大盘股、九个板块的 PE、远期 PE、PEG、PB、ROE、股息与负债率。"),
        src="/valuation/data.json", ts="updated", stale=80),
    USO: dict(
        en=("Options Yield", "Seller yields across 60 US names, every expiry, with IV history."),
        zh=("美股期权", "60 只美股、全部到期日的期权卖方收益率，附隐含波动率历史。"),
        src=USO + "data/index.json", ts="updated", stale=80),
    "/us-stock/": dict(
        en=("Technical Screener", "13 technical patterns on 105 US large caps, each backtested over 3 months and a year."),
        zh=("技术面筛选", "105 只美股、13 种技术形态，逐一回测近三个月和一年的真实胜率。"),
        src="/us-stock/data.json", ts="fetched_utc", stale=80),
    "/realestate/": dict(
        en=("US House Prices", "The Case-Shiller index nationally and for 20 cities since 1987, after inflation, mortgage rates and affordability."),
        zh=("美国房价指数", "Case-Shiller 全美与 20 城房价指数（1987 年起）、扣除通胀的实际房价、房贷利率与购房负担。"),
        src="/data/re-meta.json", ts="updated", stale=24 * 45),
    "/realestate/zx-index/": dict(
        en=("ZX Home-Buying Index", "House prices and mortgage rates in one 0-100 score for buying a rental home with 20% down, backtested since 1987, by metro."),
        zh=("珍兴买房指数", "把房价和房贷利率合成 0–100 的买房时机分（首付两成、独立屋），1987 年以来回测，分城市给分。"),
        src="/data/re-meta.json", ts="updated", stale=24 * 45),
    "/realestate/map/": dict(
        en=("For-Sale Price Map", "Median listing price, price per square foot and price cuts for every US county and 28,000 ZIP codes, zoomable."),
        zh=("在售房价地图", "全美各县与 2.8 万个邮编的在售挂牌中位价、每平方英尺价格、涨跌与降价占比，可缩放。"),
        src="/data/re-meta.json", ts="updated", stale=24 * 45),
    "/realestate/metros/": dict(
        en=("Metro Ranking", "900+ US metro areas by listing price, year-on-year change, homes for sale and days on market."),
        zh=("城市房价排行", "全美 900 多个都市区按挂牌价、同比涨跌、在售房源和在售天数排序。"),
        src="/data/re-meta.json", ts="updated", stale=24 * 45),
    "/us/after-hours/": dict(
        en=("After Hours", "S&P 500, Nasdaq-100, the Magnificent 7 and chip stocks from the last close to the latest 24/7 Hyperliquid price, nights and weekends."),
        zh=("美股暗盘", "收盘后和周末，标普、纳指、七姐妹、存储芯片和热门股相对上一个收盘的涨跌，来自 Hyperliquid 7×24 小时美股合约。"),
        src="/data/afterhours.json", ts="updated", stale=80),
    "/us/fear-index/": dict(
        en=("ZX Fear Index", "Six measures from the VIX to Treasuries on one 0 to 100 scale, with what the S&P 500 did after every panic since 2008."),
        zh=("珍兴恐慌指数", "VIX、股价走势、板块、国债等六项合成 0 到 100 分，附 2008 年以来每次恐慌之后标普 500 的涨跌。"),
        src="/data/fear.json", ts="updated", stale=100),
    "/returns/": dict(
        en=("Asset Returns", "Gold, bitcoin, oil, stock indexes, Moutai, LVMH and more, ranked over this year, 3 and 10 years."),
        zh=("大类资产排行", "黄金、比特币、石油、全球股指、贵州茅台、LV 等 40 多种资产，按今年、近三年、近十年涨跌排名。"),
        src="/data/returns.json", ts="updated", stale=100),
    "/green-card/": dict(
        en=("Green Card Dates", "Visa Bulletin charts A and B for every category. Enter your priority date for a rough estimate of the wait."),
        zh=("绿卡排期", "职业类和亲属类最新的表 A、表 B 日期。填上优先日和类别，看大约还要等多久。"),
        src="/data/visa.json", ts="updated", stale=24 * 45),
    "/etf/": dict(
        en=("ETFs", "81 ETFs: expense, yield, size and returns from one month to ten years."),
        zh=("ETF", "81 只 ETF 的费率、股息、规模，以及 1 个月到 10 年的回报。"),
        src="/data/market.json", ts="fetched_utc", stale=80),
    "/stock/": dict(
        en=("Stocks", "63 US companies: multiples, margins, growth and quarterly revenue."),
        zh=("个股", "63 家美国公司的估值倍数、利润率、增速与季度营收。"),
        src="/data/market.json", ts="fetched_utc", stale=80),
    "/stock/list/": dict(
        en=("All Stocks", "Every S&P 500 and Nasdaq-100 stock: price, P/E, yield, analyst targets, sector peers."),
        zh=("全部个股", "标普 500 与纳斯达克 100 全部成分股：股价、市盈率、股息、分析师目标价与同板块对比。"),
        src="/data/us_stocks.json", ts="fetched_utc", stale=80),
    "/gold/": dict(
        en=("Gold Dashboard", "Gold in dollars and yuan, drawdowns, real rates, the silver ratio, against stocks and bitcoin."),
        zh=("金价看板", "国际金价与人民币克价、历次回撤、实际利率、金银比，和股票、比特币对比。"),
        src="/gold/data.json", ts="fetched_utc", stale=80),
    "/gold/etf.html": dict(
        en=("Gold ETFs", "Gold and miner ETFs in New York, Hong Kong and China: fees, size, returns."),
        zh=("黄金 ETF", "美股、港股、A股黄金 ETF 和金矿股 ETF 的费率、规模与收益。"),
        src="/gold/data.json", ts="fetched_utc", stale=80),
    "/btc/": dict(
        en=("Bitcoin Dashboard", "Price, fear and greed, halving cycles, monthly returns, drawdowns, hashrate."),
        zh=("比特币看板", "价格、恐惧贪婪指数、减半周期、每月涨跌、历次回撤和算力。"),
        src="/btc/data.json", ts="fetched_utc", stale=80),
    "/btc/etf.html": dict(
        en=("Bitcoin ETFs", "Size, fees, turnover and coins held, plus companies that own bitcoin."),
        zh=("比特币 ETF", "基金规模、费率、成交额和持币数，还有上市公司持币排名。"),
        src="/btc/data.json", ts="fetched_utc", stale=80),
    "/btc/exchanges.html": dict(
        en=("Exchange Ranking", "Perpetual and spot volume by exchange, with Hyperliquid against Binance."),
        zh=("交易所排行", "各交易所合约和现货成交额，Hyperliquid 和币安对比。"),
        src="/data/exchanges.json", ts="updated", stale=30),
    "/btc/arbitrage.html": dict(
        en=("Funding Arbitrage", "Spot plus a short perpetual: what funding paid on BTC, ETH and others over a week to three years."),
        zh=("资金费率套利", "买现货、做空等量合约，BTC、ETH 等币种一周到三年的资金费回测。"),
        src="/data/crypto_arb.json", ts="updated", stale=30),
    "/btc/arbitrage-cross.html": dict(
        en=("Cross-Exchange Arbitrage", "Bitcoin and ether price gaps and funding gaps between the large exchanges, after fees."),
        zh=("跨交易所套利", "比特币、以太坊在各大交易所的价差和资金费率差，扣掉手续费还剩多少。"),
        src="/data/crypto_cross.json", ts="updated", stale=12),
    "/btc/stablecoin.html": dict(
        en=("Stablecoin Yields", "What USDG, USDC and USDT earn on Robinhood, Coinbase, Kraken and on chain, interest and rewards apart."),
        zh=("稳定币收益", "USDG、USDC、USDT 放在 Robinhood、Coinbase、Kraken 和链上的年化，利息和奖励分开列。"),
        src="/data/stable.json", ts="updated", stale=30),
    "/crypto/": dict(
        en=("Crypto Prices", "35 assets: price, market cap and returns."),
        zh=("加密行情", "35 种加密资产的价格、市值与区间回报。"),
        src="/data/market.json", ts="fetched_utc", stale=80),
    "/defi/": dict(
        en=("DeFi Yields", "Pool APYs across chains and protocols, live from DeFiLlama."),
        zh=("DeFi 收益", "各链、各协议的流动性池年化收益，DeFiLlama 实时数据。"),
        src=None),
    "/calculator/freedom.html": dict(
        en=("Money Runway", "What you have against what you spend a year, in one table: how many years the money lasts."),
        zh=("财富自由计算器", "有多少钱、每年花多少，一张表看可以用多少年。收益率和花费涨幅可调。"),
        src=None, static=True),
    "/calculator/": dict(
        en=("Calculators", "Compounding, portfolio backtests on real returns, FIRE and cost of living."),
        zh=("计算器", "复利、真实数据组合回测、FIRE与各地生活成本。"),
        src=None, static=True),
}

MARKETS = {k: (en, zh, [h for h, *_ in items if h != "/hk/"])
           for k, en, zh, items in g.SECTIONS}
MARKETS["ashare"][2].insert(1, "/a-share/futures/")


def href(h, p):
    return g.loc(h, p)


def fresh_chip(h, zh):
    t = TOOLS[h]
    if t.get("static"):
        return ''
    if not t.get("src"):
        return f'<span class="fr live">{"实时" if zh else "Live"}</span>'
    return (f'<span class="fr" data-fresh="{t["src"]}" data-ts="{t["ts"]}" '
            f'data-stale="{t["stale"]}">{"更新时间…" if zh else "Updated…"}</span>')


def tool_row(h, p, zh):
    name, desc = TOOLS[h]["zh" if zh else "en"]
    ext = '' if h.startswith('/') else ' <span class="ext">↗</span>'
    return (f'<a class="tl" href="{href(h, p)}"><div class="tx">'
            f'<div class="n">{esc(name)}{ext}{fresh_chip(h, zh)}</div>'
            f'<div class="d">{esc(desc)}</div></div><span class="ar">→</span></a>')


# ---------------------------------------------------------------- numbers
def yi(v, zh):
    """Amounts in 亿元 (1e8 RMB)."""
    if v is None:
        return "—"
    if zh:
        return f"{v / 1e4:.2f} 万亿" if v >= 1e4 else f"{v:,.0f} 亿"
    bn = v / 10
    return f"RMB {bn / 1000:.2f}tn" if bn >= 1000 else f"RMB {bn:,.0f}bn"


def unlock_facts():
    d = load("data/unlock.json")
    if not d:
        return None
    this_m = d["window"]["this_month"]
    months = sorted(m for m in d["month_total"] if m >= this_m)[:12]
    vals = [d["month_total"][m] for m in months]
    peak = max(range(len(vals)), key=lambda i: vals[i]) if vals else 0
    return dict(asof=d["asof"], months=months, vals=vals, peak=peak,
                this_month=d["month_total"].get(this_m), fwd=d["grand_total"],
                past=d["past_total"], board_share=d["board_share"],
                float_ratio=d["float_ratio"], boards_en=d["boards_en"])


def hk_date(s):
    try:
        return datetime.date(*map(int, s.split("/")))
    except Exception:  # noqa: BLE001
        return None


def hk_facts(today):
    d = load("data/hkipo.json")
    if not d:
        return None
    rows = []
    for r in d.get("upcoming", []):
        c, l_ = hk_date(r.get("close_date") or ""), hk_date(r.get("list_date") or "")
        if l_ and l_ < today:
            continue                      # already trading; it is in "listed" now
        rows.append(dict(r, _close=c, _list=l_, _open=bool(c and c >= today)))
    rows.sort(key=lambda r: (not r["_open"], r["_close"] or datetime.date.max))
    listed = sorted((r for r in d.get("listed", []) if r.get("day1") is not None),
                    key=lambda r: r.get("list_date") or "")
    return dict(asof=d["asof"], rows=rows, stats=d.get("stats", {}), listed=listed,
                n_open=sum(r["_open"] for r in rows))


def day1_strip(hk, zh):
    """First-day move of every recent listing, oldest first. One linear scale
    for gains and losses; the few that more than doubled are capped at +100%
    and carry their real figure, or they would flatten everything else."""
    rows = hk.get("listed") or []
    if not rows:
        return ''
    up_px, cap = 56, 100.0
    cols = []
    for r in rows:
        v = r["day1"]
        tip = (f'{r["name"]} {r["code"]} · {r.get("list_date", "")} · '
               f'{"首日" if zh else "day one"} {v:+.1f}%'
               + (f' · {"超购" if zh else "book"} {r["oversub"]:,.0f}x' if r.get("oversub") else ''))
        if v >= 0:
            hpx = min(v, cap) / cap * up_px
            lab = f'<em>{v:+.0f}%</em>' if v > cap else ''
            cols.append(f'<span class="d1" title="{esc(tip)}"><span class="u">'
                        f'<i style="height:{max(hpx, 1.5):.1f}px">{lab}</i></span><span class="dn"></span></span>')
        else:
            hpx = min(-v / cap * up_px, 16)
            cols.append(f'<span class="d1" title="{esc(tip)}"><span class="u"></span>'
                        f'<span class="dn"><i style="height:{max(hpx, 1.5):.1f}px"></i></span></span>')
    cap_txt = ("近三个月上市首日涨跌，按上市日期" if zh else "Day-one move, last three months, by listing date")
    note = ("超过 +100% 截顶" if zh else "capped at +100%")
    return (f'<div class="cap" style="margin-top:4px"><span>{cap_txt}</span><span>{note}</span></div>'
            f'<div class="d1s">{"".join(cols)}</div>')


def us_facts():
    d = load("valuation/data.json")
    if not d:
        return None
    out, allf = [], []
    for s in d["sectors"]:
        f = [r["fpe"] for r in s["rows"] if r.get("fpe") and r["fpe"] > 0]
        allf += f
        if s["key"] == "reit" or not f:
            continue                      # REITs are priced on P/FFO, not earnings
        out.append(dict(key=s["key"], en=s["en"], zh=s["zh"].split("·")[0],
                        med=statistics.median(f)))
    out.sort(key=lambda x: -x["med"])
    n = sum(len(s["rows"]) for s in d["sectors"])
    return dict(updated=d["updated"], sectors=out, n=n,
                med=statistics.median(allf) if allf else None)


# ---------------------------------------------------------------- mini charts
def viz_unlock(u, zh, big=False):
    if not u:
        return ''
    top = max(u["vals"]) or 1
    bars = []
    for i, (m, v) in enumerate(zip(u["months"], u["vals"])):
        cls = "b cur" if i == 0 else ("b pk" if i == u["peak"] else "b")
        tip = f'{m} · {yi(v, zh)}'
        lab = ''
        if i == u["peak"]:
            lab = f'<em>{esc(yi(v, zh))}</em>'
        bars.append(f'<div class="{cls}" title="{esc(tip)}" style="--h:{max(v / top * 100, 2):.1f}%">'
                    f'{lab}</div>')
    cap = ("未来 12 个月每月解禁市值" if zh else "Lockup expiries, next 12 months")
    m0, m1 = u["months"][0], u["months"][-1]
    return (f'<div class="cap"><span>{cap}</span><span class="mono">{esc(yi(u["fwd"], zh))}</span></div>'
            f'<div class="vbars{" big" if big else ""}">{"".join(bars)}</div>'
            f'<div class="vlab mono"><span>{m0}</span><span>{m1}</span></div>')


def viz_hk(hk, zh, limit=6):
    if not hk:
        return ''
    rows = hk["rows"][:limit]
    if rows:
        body = []
        for r in rows:
            st_open = ("招股中" if zh else "Open")
            st_wait = ("待上市" if zh else "Listing")
            close = r["_close"].strftime("%m/%d") if r["_close"] else ""
            lst = r["_list"].strftime("%m/%d") if r["_list"] else ""
            chip = (f'<span class="st on">{st_open} · {"截止" if zh else "to"} {close}</span>'
                    if r["_open"] else f'<span class="st">{st_wait} {lst}</span>')
            fee = f'HK${r["entry_fee"]:,.0f}' if r.get("entry_fee") else "—"
            body.append(f'<div class="ipo" data-close="{r["_close"] or ""}" data-list="{r["_list"] or ""}">'
                        f'<span class="nm">{esc(r["name"])} <i class="mono">{r["code"]}</i></span>'
                        f'{chip}<span class="fee mono">{fee}</span></div>')
        listing = ''.join(body)
    else:
        listing = (f'<p class="empty">{"眼下没有正在招股的新股。" if zh else "Nothing is open for subscription right now."}</p>')
    s = hk["stats"]
    foot = ''
    if s.get("scored_n"):
        foot = (f'<p class="hkst">{"近三个月" if zh else "Last three months"}: '
                f'<b class="mono">{s["scored_n"]}</b> {"只" if zh else "listings"} · '
                f'{"首日上涨" if zh else "up on day one"} <b class="mono">{s["win_rate"]:.0f}%</b> · '
                f'{"超购≥100倍的平均首日" if zh else "books ≥100x averaged"} '
                f'<b class="mono">{s["hot_avg_day1"]:+.0f}%</b></p>')
    cap = "正在招股与待上市" if zh else "Open and about to list"
    feeh = "入场费" if zh else "Entry"
    return (f'<div class="cap"><span>{cap}</span><span>{feeh}</span></div>'
            f'<div class="ipos">{listing}</div>{day1_strip(hk, zh)}{foot}{recent_hk(hk, zh)}')


def recent_hk(hk, zh, n=6):
    """The latest listings: oversubscription, day one and since listing."""
    rows = sorted(hk.get("listed") or [], key=lambda r: r.get("list_date") or "", reverse=True)[:n]
    if not rows:
        return ''
    up, dn = ("#f04a5a", "#16c784") if zh else ("#16c784", "#f04a5a")

    def pc(v):
        if v is None:
            return '<td>—</td>'
        return f'<td class="{"u" if v > 0 else "d" if v < 0 else ""}">{v:+.1f}%</td>'
    body = "".join(
        f'<tr><td title="{esc(r["name"])} {r["code"]}">{esc(r["name"])}</td><td>{(r.get("list_date") or "")[5:]}</td>'
        f'<td>{f"{r["oversub"]:,.0f}x" if r.get("oversub") else "—"}</td>{pc(r.get("day1"))}{pc(r.get("cum"))}</tr>'
        for r in rows)
    th = ("<th>近期上市</th><th>上市日</th><th>超购</th><th>首日</th><th>至今</th>" if zh else
          "<th>Recent listings</th><th>Listed</th><th>Book</th><th>Day 1</th><th>Since</th>")
    return f'<table class="hkl" style="--hk-up:{up};--hk-dn:{dn}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def viz_float(u, zh):
    """The measure that matters on the lockup page: next-12-month expiries as a
    share of each board's own float. Beijing has no float figure (its site's
    certificate chain does not verify), so it is left out rather than guessed."""
    if not u:
        return ''
    rows = [(b, r) for b, r in u["float_ratio"].items() if r is not None]
    if not rows:
        return ''
    rows.sort(key=lambda x: -x[1])
    top = rows[0][1] or 1
    body = ''.join(
        f'<div class="hb"><span class="k">{esc(b if zh else u["boards_en"].get(b, b))}</span>'
        f'<span class="t"><i style="width:{r / top * 100:.1f}%"></i></span>'
        f'<span class="v mono">{r:.1f}%</span></div>' for b, r in rows)
    cap = "未来 12 个月解禁占本板块流通市值" if zh else "Next 12 months as a share of the board's float"
    note = "北交所暂缺" if zh else "Beijing n/a"
    return (f'<div class="cap" style="margin-top:26px"><span>{cap}</span><span>{note}</span></div>'
            f'<div class="hbars">{body}</div>')


def viz_us(us, zh):
    if not us:
        return ''
    top = max(x["med"] for x in us["sectors"])
    rows = ''.join(
        f'<div class="hb"><span class="k">{esc(x["zh"] if zh else x["en"])}</span>'
        f'<span class="t"><i style="width:{x["med"] / top * 100:.1f}%"></i></span>'
        f'<span class="v mono">{x["med"]:.1f}x</span></div>' for x in us["sectors"])
    cap = "各板块远期 PE 中位数" if zh else "Median forward PE by sector"
    note = "不含 REITs" if zh else "excl. REITs"
    return (f'<div class="cap"><span>{cap}</span><span>{note}</span></div>'
            f'<div class="hbars">{rows}</div>')


# ---------------------------------------------------------------- styles + script
HOME_CSS = """
body{overflow-x:clip}
.hx{max-width:1160px;margin:0 auto;padding:0 24px}
.hhero{position:relative;padding:72px 0 56px;display:grid;grid-template-columns:1.1fr .9fr;gap:56px;align-items:center}
.hhero>.hglow{position:absolute;z-index:0;left:50%;top:0;width:100vw;transform:translateX(-50%);height:640px;pointer-events:none;
 background:radial-gradient(560px 320px at 24% 36%,rgba(0,220,130,.10),transparent 70%),
 radial-gradient(420px 260px at 80% 20%,rgba(95,240,180,.05),transparent 70%),
 radial-gradient(circle at 1px 1px,rgba(255,255,255,.035) 1px,transparent 0) 0 0/36px 36px;
 -webkit-mask-image:linear-gradient(180deg,#000 40%,transparent);mask-image:linear-gradient(180deg,#000 40%,transparent)}
.hhero>div:not(.hglow){position:relative}
.eyebrow{display:inline-flex;gap:9px;align-items:center;font-size:12px;color:#5ff0b4;background:rgba(0,220,130,.07);
 border:1px solid rgba(0,220,130,.22);padding:6px 13px;border-radius:999px;font-weight:600;letter-spacing:.06em}
.eyebrow i{width:6px;height:6px;border-radius:50%;background:#00dc82;box-shadow:0 0 0 3px rgba(0,220,130,.18);animation:zp 2.4s infinite}
@keyframes zp{0%,100%{box-shadow:0 0 0 3px rgba(0,220,130,.18)}50%{box-shadow:0 0 0 6px rgba(0,220,130,.04)}}
.hhero h1{font-size:clamp(38px,5.6vw,66px);line-height:1.06;letter-spacing:-.04em;font-weight:700;margin:22px 0 20px;color:#f1f5f9}
.hhero h1 b{font-weight:700;background:linear-gradient(120deg,#00dc82 10%,#5ff0b4 90%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.hhero .lede{color:#94a3b8;font-size:16px;line-height:1.85;max-width:540px}
.hcta{display:flex;gap:12px;margin-top:30px;flex-wrap:wrap}
.hq{position:relative;margin:48px 0 0;padding:4px 0 0 30px;max-width:560px;border-left:2px solid;border-image:linear-gradient(180deg,#00dc82,rgba(0,220,130,0)) 1}
.hq::before{content:"“";position:absolute;left:-6px;top:-58px;font:700 110px/1 'Playfair Display',Georgia,serif;color:#00dc82;opacity:.22;pointer-events:none}
.hq blockquote{margin:0;font:italic 400 19px/1.75 'Playfair Display',Georgia,'Times New Roman',serif;color:#cbd5e1;letter-spacing:.005em}
.hq blockquote em{font-style:italic;font-weight:700;color:#f1f5f9;background:linear-gradient(120deg,#00dc82,#5ff0b4);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.hq figcaption{display:flex;align-items:center;gap:12px;margin-top:18px;font:700 11.5px 'Space Mono',monospace;letter-spacing:.22em;text-transform:uppercase;color:#64748b}
.hq-zh blockquote{font:500 20px/1.9 'Noto Serif SC','Songti SC',SimSun,serif;letter-spacing:.04em;color:#cbd5e1}
.hq-zh blockquote em{font-style:normal}
.hq figcaption::before{content:"";width:28px;height:1px;background:#00dc82}
.hcta .bp,.hcta .bo{padding:12px 24px}
.shd{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;margin:8px 0 22px;flex-wrap:wrap}
.shd h2{font-size:28px;font-weight:700;letter-spacing:-.03em;color:#f1f5f9}
.shd p{color:#64748b;font-size:13.5px;margin-top:6px}
.mkts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-bottom:64px}
.mk{background:linear-gradient(180deg,#0e131b,#0b0f16);border:1px solid #161d2a;border-radius:18px;display:flex;flex-direction:column;
 overflow:hidden;transition:border-color .2s,box-shadow .2s}
.mk:hover{border-color:#223049;box-shadow:0 24px 60px -30px rgba(0,220,130,.18)}
.mk-h{padding:22px 22px 4px;display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.mk-h .en{font-size:10.5px;color:#64748b;letter-spacing:.12em;text-transform:uppercase;font-weight:600}
.mk-h h3{font-size:24px;font-weight:700;letter-spacing:-.02em;color:#f1f5f9;margin-top:2px}
.mk-go{font-size:12px;color:#94a3b8;border:1px solid #1e2636;padding:6px 12px;border-radius:999px;white-space:nowrap;transition:all .15s}
.mk-go:hover{color:#00dc82;border-color:rgba(0,220,130,.45)}
.mk-viz{padding:14px 22px 20px;min-height:196px;flex:1;display:flex;flex-direction:column}
.cap{display:flex;justify-content:space-between;gap:10px;font-size:11px;color:#64748b;margin-bottom:12px}
.cap .mono{color:#94a3b8;font-weight:700}
.vbars{display:flex;align-items:flex-end;gap:5px;flex:1;min-height:118px;padding-top:18px}
.vbars.big{height:220px;flex:none}
.vbars .b{flex:1;height:var(--h);background:rgba(0,220,130,.30);border-radius:3px 3px 1px 1px;position:relative;min-height:2px;transition:background .15s}
.vbars .b:hover{background:rgba(0,220,130,.6)}
.vbars .b.cur{background:#00dc82}
.vbars .b.pk{background:rgba(0,220,130,.62)}
.vbars .b em{position:absolute;bottom:100%;left:50%;transform:translateX(-50%);margin-bottom:4px;font-style:normal;font-size:10px;
 color:#e2e8f0;white-space:nowrap;font-family:'Space Mono',monospace}
.vbars .b:last-child em,.vbars .b:nth-last-child(2) em{left:auto;right:0;transform:none}
.vlab{display:flex;justify-content:space-between;font-size:10px;color:#64748b;margin-top:7px}
.ipos{display:flex;flex-direction:column;margin-bottom:14px}
.ipo{display:grid;grid-template-columns:minmax(0,1fr) auto 76px;gap:10px;align-items:center;padding:8px 0;border-top:1px solid rgba(22,29,42,.7);font-size:13px}
.ipo:first-child{border-top:none;padding-top:2px}
.ipo .nm{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#e2e8f0;font-weight:600}
.ipo .nm i{font-style:normal;color:#64748b;font-weight:400;font-size:11px;margin-left:3px}
.ipo .fee{text-align:right;color:#94a3b8;font-size:12px}
.st{font-size:10.5px;padding:3px 8px;border-radius:999px;background:#161d2a;color:#94a3b8;white-space:nowrap}
.st.on{background:rgba(0,220,130,.12);color:#5ff0b4}
.hkst{font-size:11.5px;color:#64748b;line-height:1.7;margin-top:auto;padding-top:11px;border-top:1px dashed #1e2636}
.hkst b{color:#e2e8f0}
.empty{color:#64748b;font-size:13px;padding:24px 0}
.d1s{display:flex;gap:3px;align-items:stretch;margin-bottom:6px;padding-top:14px}
.d1{flex:1;display:flex;flex-direction:column;cursor:default}
.d1 .u{height:56px;display:flex;align-items:flex-end;border-bottom:1px solid #2a3446}
.d1 .dn{height:16px;display:flex;align-items:flex-start}
.d1 i{display:block;width:100%;border-radius:2px 2px 0 0;background:rgba(95,240,180,.75);position:relative}
.d1 .dn i{background:rgba(244,92,116,.8);border-radius:0 0 2px 2px}
.d1:hover i{filter:brightness(1.25)}
.d1 em{position:absolute;bottom:100%;left:50%;transform:translateX(-50%);margin-bottom:2px;font-style:normal;font-size:9px;color:#5ff0b4;font-family:'Space Mono',monospace;white-space:nowrap}
.hbars{display:flex;flex-direction:column;gap:7px}
.hb{display:grid;grid-template-columns:88px minmax(0,1fr) 46px;gap:10px;align-items:center;font-size:11.5px}
.hb .k{color:#94a3b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hb .t{height:9px;background:rgba(255,255,255,.03);border-radius:3px;overflow:hidden}
.hb .t i{display:block;height:100%;background:rgba(0,220,130,.55);border-radius:3px}
.hb:first-child .t i{background:#00dc82}
.hb .v{color:#e2e8f0;text-align:right;font-size:11px}
.tools{border-top:1px solid #161d2a;margin-top:auto;background:rgba(0,0,0,.12)}
.tl{display:flex;align-items:center;gap:14px;padding:14px 22px;border-top:1px solid rgba(22,29,42,.75);transition:background .15s;color:inherit}
.tl:first-child{border-top:none}
.tl:hover{background:rgba(0,220,130,.045)}
.tl .tx{min-width:0}
.tl .n{font-size:14px;font-weight:600;color:#e2e8f0;display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.tl .ext{color:#64748b;font-size:11px;font-weight:400}
.tl .d{font-size:12px;color:#64748b;line-height:1.55;margin-top:3px}
.tl .ar{margin-left:auto;color:#3a4556;transition:transform .15s,color .15s;flex-shrink:0}
.tl:hover .ar{color:#00dc82;transform:translateX(3px)}
.fr{font-size:10px;font-family:'Space Mono',monospace;font-weight:400;color:#64748b;white-space:nowrap;display:inline-flex;align-items:center;gap:5px;
 border:1px solid #1b2333;border-radius:999px;padding:1px 8px 1px 7px}
.fr::before{content:"";width:5px;height:5px;border-radius:50%;background:#3a4556}
.fr.ok::before,.fr.live::before{background:#00dc82}
.fr.live::before{animation:zp 2.4s infinite}
.fr.old{color:#f0a050;border-color:rgba(240,160,80,.3)}
.fr.old::before{background:#f0a050}
.more{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:56px}
.mo{background:#0d1117;border:1px solid #161d2a;border-radius:14px;padding:18px 20px;transition:border-color .2s,transform .2s;color:inherit;display:block}
.mo:hover{border-color:rgba(0,220,130,.4);transform:translateY(-2px)}
.mo .n{font-size:14.5px;font-weight:700;color:#e2e8f0;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.mo .d{font-size:12px;color:#64748b;line-height:1.6;margin-top:6px}
.wxs{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:28px}
.wxc{display:flex;flex-direction:column;border:1px solid #1c2433;border-radius:14px;overflow:hidden;background:#0b0f16;color:inherit;transition:border-color .2s,transform .2s}
.wxc:hover{border-color:#00dc82;transform:translateY(-2px)}
.wxc img{width:100%;aspect-ratio:2.35/1;object-fit:cover;display:block;background:#111827}
.wxc div{padding:14px 16px 16px;display:flex;flex-direction:column;gap:6px;flex:1}
.wxc small{font-size:11.5px;color:#64748b;font-family:'Space Mono',monospace}
.wxc h3{font-size:16px;color:#f1f5f9;margin:0;line-height:1.45}
.wxc p{font-size:13px;color:#94a3b8;line-height:1.7;margin:0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.wxc span{font-size:12.5px;color:#00dc82;margin-top:auto}
.shd .sub a{color:#00dc82;margin-left:6px}
.hbook{position:relative;display:grid;grid-template-columns:150px minmax(0,1fr);gap:24px;align-items:center;padding:26px;border:1px solid #1b2333;border-radius:20px;background:radial-gradient(120% 120% at 0% 0%,rgba(0,220,130,.09),transparent 60%),linear-gradient(180deg,#0e131b,#0a0e15);box-shadow:0 30px 60px -30px rgba(0,0,0,.6)}
.hb-cover{display:block;transform:perspective(900px) rotateY(-9deg);transition:transform .35s}
.hb-cover:hover{transform:perspective(900px) rotateY(0)}
.hb-cover img{display:block;width:150px;height:240px;object-fit:cover;border-radius:4px 8px 8px 4px;box-shadow:-2px 0 0 rgba(255,255,255,.06) inset,0 24px 40px -12px rgba(0,0,0,.8),18px 18px 40px -20px rgba(0,220,130,.25)}
.hb-t h2{font-size:22px;color:#f1f5f9;margin:8px 0 4px;letter-spacing:-.01em}
.hb-t p{font-size:13px;color:#94a3b8;line-height:1.8;margin:12px 0 16px}
.hb-t .bk-c{display:inline-block}.hb-t .bk-c:hover{background:#5ff0b4}
.hb-alt{font-size:12.5px;color:#94a3b8}.hb-alt:hover{color:#00dc82}
.hb-t .bk-m{margin-top:12px}
.bookband{display:grid;grid-template-columns:120px 1fr;gap:28px;align-items:center;margin-bottom:28px;padding:26px 30px;border:1px solid #1c2433;border-radius:16px;color:inherit;background:radial-gradient(120% 140% at 0% 0%,rgba(0,220,130,.07),transparent 55%),#0b0f16;transition:border-color .2s}
.bookband:hover{border-color:#00dc82}
.bookband.hub{margin-top:22px}
.bookband img{width:120px;height:192px;object-fit:cover;border-radius:5px;box-shadow:0 14px 30px -8px rgba(0,0,0,.7)}
.bk-e{font-size:11.5px;letter-spacing:.08em;color:#00dc82;font-weight:700}
.bookband h3{font-size:22px;color:#f1f5f9;margin:6px 0 2px}
.bk-s{font-size:13px;color:#94a3b8}
.bookband p{font-size:13.5px;color:#94a3b8;line-height:1.8;margin:12px 0 16px;max-width:640px}
.bk-f{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.bk-c{background:#00dc82;color:#04120b;font-weight:700;font-size:13.5px;padding:9px 18px;border-radius:9px}
.bk-m{font-size:12px;color:#64748b}
.fine{font-size:11.5px;color:#4b5567;line-height:1.7;margin-bottom:60px}
.fine a{color:#64748b;text-decoration:underline;text-underline-offset:2px}
.hub-h{padding:44px 0 26px}
.hub-h h1{font-size:clamp(30px,4.4vw,46px);font-weight:700;letter-spacing:-.035em;color:#f1f5f9;margin:14px 0 12px}
.hub-h p{color:#94a3b8;font-size:15px;line-height:1.8;max-width:720px}
.hubgrid{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:18px;margin-bottom:56px;align-items:start}
.panel{background:linear-gradient(180deg,#0e131b,#0b0f16);border:1px solid #161d2a;border-radius:18px;overflow:hidden}
.panel .mk-viz{min-height:0;padding:22px}
.plan{padding:18px 22px;border-top:1px solid #161d2a}
.plan h4{font-size:12px;color:#f0a050;margin-bottom:8px;letter-spacing:.04em}
.plan li{font-size:12.5px;color:#64748b;line-height:1.9;margin-left:16px}
.src{width:100%;border-collapse:collapse;font-size:13px}
.src th{text-align:left;font-size:10.5px;color:#64748b;letter-spacing:.06em;text-transform:uppercase;padding:11px 14px;border-bottom:1px solid #161d2a;background:#0a0e15;white-space:nowrap}
.src td{padding:12px 14px;border-bottom:1px solid rgba(22,29,42,.7);vertical-align:top;white-space:normal;color:#94a3b8;line-height:1.6}
.src td:first-child{color:#e2e8f0;font-weight:600;white-space:nowrap}
.src tr:hover td{background:transparent}
.prose{max-width:760px}
.prose p{color:#94a3b8;font-size:14.5px;line-height:1.9;margin-bottom:14px}
.prose h2{font-size:20px;color:#f1f5f9;margin:36px 0 12px;letter-spacing:-.02em}
.nws{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:64px}
.nw{display:flex;flex-direction:column;gap:8px;padding:16px 18px;border:1px solid #161d2a;border-radius:14px;background:#0b0f16;color:inherit;transition:border-color .15s}
.nw:hover{border-color:#00dc82}
.nw-t{font-size:15px;font-weight:700;color:#f1f5f9;display:flex;align-items:center;gap:8px}
.nw-t i{font-style:normal;font-size:10px;font-weight:700;color:#04120b;background:#00dc82;border-radius:999px;padding:1px 7px}
.nw-d{font-size:12.5px;color:#94a3b8;line-height:1.7}
.hkl{width:100%;border-collapse:collapse;margin-top:14px;font-size:12px}
.hkl th{font-weight:500;color:#64748b;text-align:right;padding:6px 0;border-bottom:1px solid #161d2a;text-transform:none;letter-spacing:0}
.hkl td{text-align:right;padding:7px 0;border-bottom:1px solid rgba(22,29,42,.7);color:#cbd5e1;font-family:'Space Mono',monospace;white-space:nowrap}
.hkl th:first-child,.hkl td:first-child{text-align:left;font-family:inherit;max-width:120px;overflow:hidden;text-overflow:ellipsis}
.hkl td.u{color:var(--hk-up)}.hkl td.d{color:var(--hk-dn)}
.qs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-bottom:64px}
.qc{position:relative;background:linear-gradient(180deg,#0e131b,#0b0f16);border:1px solid #161d2a;border-radius:18px;padding:24px 24px 20px;
 display:flex;flex-direction:column;overflow:hidden;transition:border-color .2s,box-shadow .2s}
.qc:hover{border-color:#223049;box-shadow:0 24px 60px -30px rgba(0,220,130,.18)}
.qc::before{content:"";position:absolute;left:0;right:0;top:0;height:2px;background:linear-gradient(90deg,#00dc82,rgba(0,220,130,0))}
.qc-h{display:flex;justify-content:space-between;align-items:center;font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:#64748b;font-weight:600}
.qc-h b{font:700 12px 'Space Mono',monospace;color:#334155;letter-spacing:0}
.qc h3{font-size:22px;font-weight:700;letter-spacing:-.02em;color:#f1f5f9;margin:6px 0 16px}
.qc-y{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.qc-y span{font-size:12px;color:#94a3b8}
.qc-y strong{font:700 40px/1 'Space Mono',monospace;letter-spacing:-.04em;background:linear-gradient(120deg,#00dc82 10%,#5ff0b4 90%);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.qc-ys{font-size:11.5px;color:#64748b;margin-top:6px;line-height:1.6}
.qc-c{color:#94a3b8;font-size:13.5px;line-height:1.85;margin:16px 0 0;flex:1}
.qc-k{display:grid;grid-template-columns:1fr auto;gap:6px 12px;margin-top:16px;padding-top:14px;border-top:1px dashed #1e2636;font-size:12px;color:#64748b}
.qc-k em{font-style:normal;font-family:'Space Mono',monospace;color:#cbd5e1;text-align:right;white-space:nowrap}
.qc-k em.hi{color:#5ff0b4}
.qc-k small{display:block;font-size:11px;color:#4b5567;line-height:1.4}
.qc-s{margin-top:16px;padding:10px 12px;border-radius:10px;font-size:12.5px;line-height:1.6;background:#111824;color:#cbd5e1;border:1px solid #1b2333}
.qc-s i{font-style:normal;display:inline-block;font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:999px;margin-right:6px;vertical-align:1px}
.qc-s i.on{background:rgba(0,220,130,.14);color:#5ff0b4}.qc-s i.off{background:rgba(148,163,184,.12);color:#94a3b8}
.qc-s i.amb{background:rgba(245,158,11,.14);color:#fbbf24}
.qc-a{margin-top:12px;font-size:12px;color:#64748b}.qc-a:hover{color:#00dc82}
.qnote{font-size:11.5px;color:#64748b;line-height:1.7;margin:-48px 0 64px}
@media(max-width:980px){
 .qs{grid-template-columns:1fr}.qnote{margin-top:-46px}
 .nws{grid-template-columns:repeat(2,minmax(0,1fr))}
 .hhero{grid-template-columns:1fr;gap:36px;padding:48px 0 40px}
 .mkts{grid-template-columns:1fr}
 .more{grid-template-columns:repeat(2,minmax(0,1fr))}
 .hubgrid{grid-template-columns:1fr}
}
@media(max-width:620px){
 .hx{padding:0 16px}
 .more{grid-template-columns:1fr}
 .nws{grid-template-columns:1fr}
 .wxs{grid-template-columns:1fr}
 .bookband{grid-template-columns:84px 1fr;gap:16px;padding:18px}.bookband img{width:84px;height:134px}.bookband h3{font-size:18px}.bookband p{display:none}
 .hbook{grid-template-columns:110px 1fr;gap:18px;padding:18px}.hb-cover{transform:none}.hb-cover img{width:110px;height:176px}.hb-t h2{font-size:19px}.hb-t p{display:none}
 .tl .d{display:none}
 .src td:first-child{white-space:normal}
}
"""

# Freshness chips and IPO status are worked out in the browser: the page is
# rebuilt once a day, but "3 hours ago" and "closes today" go stale by the hour.
HOME_JS = r"""
(function(){
var zh=document.documentElement.lang==='zh',cache={};
function pick(o,p){return p.split('.').reduce(function(a,k){return a&&a[k]},o)}
function ago(ms){var m=Math.max(1,Math.round(ms/6e4));
 if(m<60)return zh?m+' 分钟前':m+'m ago';var h=Math.round(m/60);
 if(h<48)return zh?h+' 小时前':h+'h ago';var d=Math.round(h/24);return zh?d+' 天前':d+'d ago'}
document.querySelectorAll('[data-fresh]').forEach(function(el){
 var u=el.getAttribute('data-fresh');
 cache[u]=cache[u]||fetch(u,{cache:'no-cache'}).then(function(r){return r.ok?r.json():null});
 cache[u].then(function(j){if(!j)throw 0;var t=Date.parse(pick(j,el.getAttribute('data-ts')));if(!t)throw 0;
  var age=Date.now()-t;el.textContent=(zh?'更新于 ':'updated ')+ago(age);
  el.classList.add(age>(+el.getAttribute('data-stale'))*3.6e6?'old':'ok');
  el.title=new Date(t).toLocaleString(zh?'zh-CN':'en-US')}).catch(function(){
  el.textContent=zh?'未取到':'unavailable';el.classList.add('old')})});
// Hong Kong date, so an offer closing "today" stays open until HK midnight
var hk=new Date(Date.now()+8*3.6e6).toISOString().slice(0,10),open=0;
document.querySelectorAll('.ipo[data-close]').forEach(function(r){
 var c=r.getAttribute('data-close'),l=r.getAttribute('data-list');
 if(l&&l<hk){r.style.display='none';return}
 var st=r.querySelector('.st');if(!st)return;
 if(c&&c>=hk){open++;}else if(st.classList.contains('on')){st.classList.remove('on');
  st.textContent=(zh?'待上市 ':'Listing ')+(l?l.slice(5).replace('-','/'):'')}});
var n=document.getElementById('hk-open');if(n)n.textContent=open;
})();
"""


def shell(lang, title, desc, path, current=None):
    h = g.head(title, desc, path, lang)
    h = h.replace("</head>", f"<style>{HOME_CSS}</style></head>")
    h += g.nav(lang, current=current, path=path)
    return h


def close(h, lang, ld=None):
    h += g.footer(lang)
    h += f'<script>{HOME_JS}</script>'
    if ld:
        import seo  # Dataset nodes need a 50+ character description, creator and license
        h += '<script type="application/ld+json">' + json.dumps(seo.dataset_fix(ld, lang), ensure_ascii=False) + '</script>'
    return h + '</body></html>'


def market_panel(key, p, zh, u, hk, us):
    en, zhn, items = MARKETS[key]
    hub = {"ashare": "/a-share/", "hk": "/hk/", "us": "/us/"}[key]
    viz = {"ashare": lambda: viz_unlock(u, zh), "hk": lambda: viz_hk(hk, zh),
           "us": lambda: viz_us(us, zh)}[key]()
    rows = ''.join(tool_row(h, p, zh) for h in items)
    tag = {"ashare": "Shanghai · Shenzhen · Beijing", "hk": "HKEX",
           "us": "NYSE · Nasdaq"}[key]
    return (f'<article class="mk"><div class="mk-h"><div><div class="en">{tag}</div>'
            f'<h3>{zhn if zh else en}</h3></div>'
            f'<a class="mk-go" href="{href(hub, p)}">{"板块首页" if zh else "Overview"} →</a></div>'
            f'<div class="mk-viz">{viz}</div><div class="tools">{rows}</div></article>')


# ---------------------------------------------------------------- homepage
def gen_home(lang, today):
    zh = lang == 'zh'
    path = '/zh/' if zh else '/'
    title = ("ZX Capital 珍兴资本 - 全球市场数据与量化策略：美股、A股、港股、黄金、比特币" if zh else
             "ZX Capital - Market Data and Rules-Based Strategies: US, China, Hong Kong, Gold, Bitcoin")
    desc = ("今日行情看板，美股估值与暗盘，A股经典选股策略、解禁日历与可转债，港股打新，美国房价与行业研究。数据取自交易所与一手来源，每个交易日自动更新。"
            if zh else
            "Live market board, US valuations and after-hours moves, Hong Kong IPOs, China screens and "
            "convertibles, US house prices and industry research. Primary-source data, rebuilt every trading day.")
    import zx_home  # page body, data and look: scripts/zx_home.py, assets/zx/home.*
    zx_home.render(lang, title, desc, path, {
        "@context": "https://schema.org", "@type": "WebSite", "name": "ZX Capital",
        "url": "https://zxcapitalgroup.com" + path, "description": desc, "inLanguage": "zh-CN" if zh else "en"})
    return path


# ---------------------------------------------------------------- new
NEW = {
    "zh": [("/zh/calculator/options/", "期权教学", "18 种期权策略的盈亏图，适合什么行情、什么阶段的投资者，优点和缺点。"),
           ("/zh/industry/llm/", "大模型", "模型排名、更新速度、旗舰和开源模型，训练、微调、数据、推理、多模态、安全与隐私，最新技术。"),
           ("/zh/a-share/stock/", "A股选股策略", "高股息、三年高 ROE、神奇公式、格雷厄姆等 7 个经典策略，按最新财报每日重算。"),
           ("/zh/industry/cancer-vaccine/", "癌症疫苗", "主要癌症按致死程度排序，生存率趋势，以及各癌种疫苗和新药的最新试验结果。"),
],
    "en": [("/calculator/options/", "Options strategies", "Payoff charts for 18 option strategies, the market view and investor level each suits, pros and cons."),
           ("/industry/llm/", "Large Models", "Rankings, release pace, flagship and open models; training, fine-tuning, data, inference, multimodal, safety and privacy; new techniques."),
           ("/industry/cancer-vaccine/", "Cancer vaccines", "The major cancers ranked by how deadly they are, survival trends, and the latest vaccine and drug trial results for each."),
           ("/industry/tesla/", "Tesla", "Robotaxis, valuation, Musk's pay, sales, FSD, results and shares, each with its own page."),
],
}


# ---------------------------------------------------------------- strategies


# ---------------------------------------------------------------- wechat


def hero_book(zh):
    """The book, large, in the right half of the hero."""
    bk, other = g.BOOK["zh" if zh else "en"], g.BOOK["en" if zh else "zh"]
    if zh:
        eyebrow, cta, alt_l = "作者著作 · Kindle 电子书", "在 Amazon 阅读", "English edition"
        body = ("从 1996 年的科网泡沫到 2026 年的 AI 浪潮，十一篇、三十七章，按时间顺序把美国股市整整三十年重走一遍："
                "每一轮泡沫怎么起来、怎么破，每一次危机里谁活了下来。不荐股，只给你看市场周期的历史坐标。")
        meta = "约 19.5 万字 · 2026 年第二版"
    else:
        eyebrow, cta, alt_l = "By the author · Kindle edition", "Read on Amazon", "中文版"
        body = ("From the dot-com bubble of 1996 to the AI boom of 2026, thirty-seven chapters walk through three "
                "decades of the US stock market in order: how each bubble formed and burst, and who came through "
                "each crisis. No stock tips, just the historical frame for reading market cycles.")
        meta = "Second edition, 2026"
    t = f"《{bk['title']}》" if zh else bk["title"]
    return (f'<div class="hbook"><a class="hb-cover" data-book="hero" href="{bk["url"]}" target="_blank" rel="noopener">'
            f'<img src="/assets/{bk["cover"].rsplit("/", 1)[1]}" alt="{esc(t)}" width="150" height="240" fetchpriority="high"></a>'
            f'<div class="hb-t"><div class="bk-e">{eyebrow}</div><h2>{esc(t)}</h2><div class="bk-s">{esc(bk["sub"])}</div>'
            f'<p>{esc(body)}</p><div class="bk-f"><a class="bk-c" data-book="hero" href="{bk["url"]}" target="_blank" rel="noopener">{cta} →</a>'
            f'<a class="hb-alt" data-book="hero-alt" href="{other["url"]}" target="_blank" rel="noopener">{alt_l} ↗</a></div>'
            f'<div class="bk-m">{meta}</div></div></div>')


# ---------------------------------------------------------------- book
def book_band(zh, area="home"):
    bk = g.BOOK["zh" if zh else "en"]
    if zh:
        eyebrow, title, sub = "作者著作", f"《{bk['title']}》", bk["sub"]
        body = ("从科网泡沫、2008 年金融危机、量化宽松、新冠熔断到 AI 浪潮，十一篇、三十七章，"
                "把美国股市整整三十年按时间顺序重新走一遍。不荐股，只帮你建立看市场周期的历史坐标。")
        meta, cta = "Kindle 电子书 · 约 19.5 万字 · 2026 年第二版", "在 Amazon 查看"
    else:
        eyebrow, title, sub = "From the author", bk["title"], bk["sub"]
        body = ("The dot-com bubble, 2008, QE, the Covid crash and the AI boom: three decades of "
                "the US stock market, retold in thirty-seven chapters. No stock tips, just the "
                "historical frame for reading market cycles.")
        meta, cta = "Kindle edition · Second edition, 2026", "View on Amazon"
    tag = "meigu30" if zh else "30years"
    return (f'<a class="bookband {area}" data-book="{tag}" href="{bk["url"]}" target="_blank" rel="noopener">'
            f'<img src="/assets/{bk["cover"].rsplit("/", 1)[1]}" alt="{esc(title)}" width="120" height="192" loading="lazy">'
            f'<div><div class="bk-e">{eyebrow}</div><h3>{esc(title)}</h3><div class="bk-s">{esc(sub)}</div>'
            f'<p>{esc(body)}</p><div class="bk-f"><span class="bk-c">{cta} →</span>'
            f'<span class="bk-m">{meta}</span></div></div></a>')


# ---------------------------------------------------------------- hubs
HUB = {
    "ashare": dict(path="/a-share/",
                   en=("China Stocks", "Mainland tools: how much restricted stock is coming free, "
                                   "where LOF funds trade away from NAV, what selling ETF options "
                                   "pays, and convertible-bond screens."),
                   zh=("A股", "A股工具：限售股解禁的供给压力、LOF 基金场内外价差、ETF 期权卖方收益，以及可转债策略筛选。")),
    "us": dict(path="/us/",
               en=("US Markets", "Valuation across 138 large caps, options seller yields on 60 "
                                 "names, technical screens, and ETF and single-stock pages."),
               zh=("美股", "138 只大盘股的估值对比、60 只标的的期权卖方收益、技术面筛选，以及 ETF 与个股资料页。")),
}


def gen_hub(lang, key, today):
    zh = lang == 'zh'
    p = '/zh' if zh else ''
    meta = HUB[key]
    name, lede = meta["zh" if zh else "en"]
    path = p + meta["path"]
    u, us = unlock_facts(), us_facts()
    import zx_hub  # page body, data and look: scripts/zx_hub.py, assets/zx/hub.*
    zx_hub.render(sys.modules[__name__], lang, key, path, name, lede, u, us, {
        "@context": "https://schema.org", "@type": "CollectionPage", "name": name, "description": lede,
        "url": "https://zxcapitalgroup.com" + path})
    return path


# ---------------------------------------------------------------- about
SOURCES = [
    # tool, (en source, zh source), (en cadence, zh cadence)
    ("/a-share/unlock/", ("Eastmoney data centre (lockup schedule); SSE and SZSE market overviews (float)",
                          "东方财富数据中心（限售解禁）；上交所、深交所市场概况（流通市值）"),
     ("Daily", "每日")),
    ("/a-share/stock/", ("Eastmoney data centre (valuation, results, profiles, lockups); Tencent forward-adjusted prices", "东方财富数据中心（估值、业绩、公司资料、解禁）；腾讯前复权行情"), ("Each trading day", "每个交易日")),
    ("/a-share/futures/", ("China Financial Futures Exchange daily files; Tencent index closes; Eastmoney fund values and live futures prices", "中国金融期货交易所每日行情；腾讯指数收盘价；东方财富基金净值和期货实时报价"), ("Live; tests each trading day", "盘中实时；回测每个交易日")),
    ("/a-share/new-funds/", ("Eastmoney Tiantian fund new-issue lists; Eastmoney CSI 300 monthly",
                             "天天基金新发基金（新成立与在售）；东方财富沪深 300 月线"), ("Daily", "每日")),
    (LOF, ("Eastmoney fund notices and NAV; Tencent quotes; Sina index quotes",
           "东方财富基金公告与净值；腾讯行情；新浪指数"), ("Every 10 min in session", "盘中每 10 分钟")),
    (OPT, ("Eastmoney option quotes", "东方财富期权行情"), ("Intraday", "盘中")),
    ("/cb/", ("Eastmoney data centre; yield to maturity computed from each prospectus",
              "东方财富数据中心；到期收益率按募集说明书的票息和赎回价计算"), ("Each trading day", "每个交易日")),
    ("/hk/", ("Tencent quotes; Yahoo Finance daily closes; Eastmoney for Hang Seng Tech history and Southbound trading", "腾讯行情；雅虎财经每日收盘价；恒生科技历史和南向资金来自东方财富"), ("Live; history daily", "盘中实时，历史每日")),
    ("/hk/stock/", ("Tencent quotes and minute prices; Yahoo Finance daily closes; Eastmoney for results, dividends, company facts and Stock Connect holdings", "腾讯行情和分时；雅虎财经每日收盘价；业绩、分红、公司资料和港股通持股来自东方财富"), ("Live; the rest each trading day", "当天走势盘中实时，其余每个交易日")),
    ("/hk/ipo/", ("AAStocks IPO pages; HKEX prospectuses, read by a language model",
                  "AAStocks 新股页面；港交所披露易招股章程（由大模型读取）"), ("Daily", "每日")),
    ("/hk/ipo-grey/", ("Zhitong Finance reports (Livermore Securities quotes); Yahoo Finance for the first day", "智通财经新股暗盘报道（利弗莫尔证券报价）；首日股价来自 Yahoo Finance"), ("On the evening itself", "暗盘当晚")),
    ("/valuation/", ("Yahoo Finance", "Yahoo Finance"), ("Hourly in session", "盘中每小时")),
    (USO, ("Yahoo Finance option chains", "Yahoo Finance 期权链"), ("Each trading day", "每个交易日")),
    ("/realestate/", ("S&P Cotality Case-Shiller via FRED; Freddie Mac PMMS; Census median sale price and household income", "S&P Cotality Case-Shiller（经 FRED）；Freddie Mac 房贷利率调查；美国人口普查局中位售价与家庭收入"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/realestate/zx-index/", ("S&P Cotality Case-Shiller and FHFA house price indexes, BLS CPI rent, Freddie Mac PMMS (via FRED); Zillow Research ZHVI/ZORI", "Case-Shiller 与 FHFA 房价指数、美国劳工统计局 CPI 房租、Freddie Mac 房贷利率（经 FRED）；Zillow Research ZHVI/ZORI"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/realestate/map/", ("Realtor.com Economic Research; Census ZCTA centroids; us-atlas county outlines", "Realtor.com Economic Research；人口普查局 ZCTA 中心点；us-atlas 县界"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/realestate/metros/", ("Realtor.com Economic Research", "Realtor.com Economic Research"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/us/after-hours/", ("Hyperliquid (trade.xyz stock perpetuals); Yahoo Finance for closing prices", "Hyperliquid（trade.xyz 美股永续合约）；收盘价来自 Yahoo Finance"), ("Hourly while the market is shut, live in the browser", "休市期间每小时，网页内实时刷新")),
    ("/us/fear-index/", ("Yahoo Finance", "Yahoo Finance"), ("Daily after the US close", "美股收盘后每日")),
    ("/returns/", ("Yahoo Finance; Tencent Finance for mainland indexes and the Hang Seng Tech", "Yahoo Finance；A 股指数和恒生科技来自腾讯财经"), ("Daily after the US close", "美股收盘后每日")),
    ("/green-card/", ("US State Department Visa Bulletin; USCIS for which chart applies; Labor Department disclosure files for PERM and H-1B (quarterly)", "美国国务院签证公告；当月适用哪张表来自美国移民局；PERM 和 H-1B 数量来自美国劳工部公开文件（每季）"), ("Monthly", "每月")),
    ("/us-stock/", ("Yahoo Finance", "Yahoo Finance"), ("Daily after the US close", "美股收盘后每日")),
    ("/etf/", ("Yahoo Finance", "Yahoo Finance"), ("Daily after the US close", "美股收盘后每日")),
    ("/stock/", ("Yahoo Finance", "Yahoo Finance"), ("Daily after the US close", "美股收盘后每日")),
    ("/stock/list/", ("Yahoo Finance; Wikipedia S&P 500 list; Nasdaq", "Yahoo Finance；维基百科标普 500 成分股列表；纳斯达克"), ("Daily after the US close", "美股收盘后每日")),
    ("/gold/", ("Yahoo Finance (COMEX gold futures), FRED real yields", "Yahoo Finance（COMEX 黄金期货）、FRED 实际利率"), ("Daily", "每日")),
    ("/btc/", ("Yahoo Finance; alternative.me; mempool.space; CoinGecko for company holdings", "Yahoo Finance；alternative.me；mempool.space；上市公司持币来自 CoinGecko"), ("Daily", "每日")),
    ("/btc/exchanges.html", ("CoinGecko", "CoinGecko"), ("Every few hours", "每几小时")),
    ("/btc/arbitrage.html", ("Hyperliquid funding history; CoinGecko for other exchanges", "Hyperliquid 历史资金费；其他交易所来自 CoinGecko"), ("Every few hours", "每几小时")),
    ("/btc/arbitrage-cross.html", ("CoinGecko", "CoinGecko"), ("Hourly", "每小时")),
    ("/btc/stablecoin.html", ("DefiLlama", "DefiLlama"), ("Every few hours", "每几小时")),
    ("/crypto/", ("CoinGecko; DefiLlama for stablecoins and value locked", "CoinGecko；稳定币和锁仓来自 DefiLlama"), ("Daily", "每日")),
    ("/defi/", ("DeFiLlama, fetched in your browser", "DeFiLlama，在浏览器里实时取数"), ("Live", "实时")),
]


def gen_about(lang):
    zh = lang == 'zh'
    p = '/zh' if zh else ''
    path = f'{p}/about.html'
    title = "关于与数据来源 | ZX Capital" if zh else "About and Data Sources | ZX Capital"
    desc = ("ZX Capital 每个工具的数据来源、更新频率与口径说明。" if zh else
            "Where each ZX Capital tool gets its data, how often it refreshes, and how to read it.")
    h = shell(lang, title, desc, path)
    h += '<div class="hx"><header class="hub-h">'
    h += (f'<div class="bc" style="margin:0"><a href="{p}/">{"首页" if zh else "Home"}</a> '
          f'<span>/</span> <span>{"关于" if zh else "About"}</span></div>')
    h += f'<h1>{"关于与数据来源" if zh else "About and data sources"}</h1></header>'
    h += '<div class="prose">'
    paras = (["ZX Capital（珍兴资本）是一个个人维护的投资研究站，按市场分为 A股、港股、美股三块，外加加密资产与几个计算器。全部免费，无需注册。",
              "这里的原则只有一条：数字要能追到出处，并且说清楚是什么时候取的。所以每个页面都印出数据日期；某项数据这次没取到，页面会用琥珀色标出来，而不是沿用旧值。",
              "下表列出每个工具的数据源与更新频率。“实时”表示页面在你的浏览器里直接向数据源取数，不经过本站。"]
             if zh else
             ["ZX Capital is an independently run research site, organised by market: A-shares, "
              "Hong Kong and the US, plus crypto and a few calculators. Everything is free and "
              "needs no account.",
              "There is one rule: every number should trace back to a source and say when it was "
              "taken. So each page prints its data date, and anything that failed to refresh is "
              "flagged in amber rather than carried forward.",
              "The table lists the source and refresh cadence behind each tool. “Live” means the "
              "page asks the source directly from your browser, without going through this site."])
    h += ''.join(f'<p>{x}</p>' for x in paras)
    h += '</div>'
    h += '<div class="tw" style="margin:22px 0 40px"><table class="src"><thead><tr>'
    h += ''.join(f'<th>{x}</th>' for x in (["工具", "数据来源", "更新频率", "当前"] if zh else
                                           ["Tool", "Source", "Refresh", "Now"]))
    h += '</tr></thead><tbody>'
    for hr, src, cad in SOURCES:
        name = TOOLS[hr]["zh" if zh else "en"][0]
        h += (f'<tr><td><a href="{href(hr, p)}">{esc(name)}</a></td>'
              f'<td>{esc(src[1] if zh else src[0])}</td>'
              f'<td style="white-space:nowrap">{esc(cad[1] if zh else cad[0])}</td>'
              f'<td>{fresh_chip(hr, zh)}</td></tr>')
    h += '</tbody></table></div>'
    h += '<div class="prose">'
    h += f'<h2>{"免责声明" if zh else "Disclaimer"}</h2>'
    h += ''.join(f'<p>{x}</p>' for x in (
        ["本站所有内容仅供研究与学习参考，不构成任何投资建议，也不是买卖任何证券的要约或招揽。",
         "数据来自第三方，可能存在延迟、遗漏或错误；港股招股书字段由大模型从招股章程中读取，页面上会注明来源页码，使用前请以原文为准。",
         "投资有风险，可能损失本金。过往表现不代表未来结果。",
         "网站会收集哪些信息、怎么关闭访问统计，见<a href=\"/zh/privacy.html\">隐私说明</a>。"] if zh else
        ["Everything on this site is for research and education. It is not investment advice, "
         "and not an offer or solicitation to buy or sell any security.",
         "Data comes from third parties and may be delayed, incomplete or wrong. Hong Kong "
         "prospectus fields are read from the filing by a language model; the page cites the "
         "source pages, and the filing itself is authoritative.",
         "Investing involves risk, including loss of principal. Past performance does not "
         "predict future results.",
         "What the site collects and how to turn statistics off: see the <a href=\"/privacy.html\">privacy policy</a>."]))
    h += '</div><div style="height:50px"></div></div>'
    h = close(h, lang, {"@context": "https://schema.org", "@type": "AboutPage",
                        "name": title, "url": "https://zxcapitalgroup.com" + path})
    import zx_ui
    h = zx_ui.reskin(h, lang, path, None, css=("text.css",))
    g.page(f"{'zh/' if zh else ''}about.html", h)
    return path


def gen_license(lang):
    """What may be reused freely, what needs permission, and that bulk use can be licensed for a fee."""
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/license.html"
    title = "转载与数据授权 | ZX Capital" if zh else "Reuse and Data Licensing | ZX Capital"
    desc = ("引用、转载和批量抓取珍兴资本内容与数据的规则，以及公司付费取得授权的方式。" if zh else
            "What you may quote or index freely on ZX Capital, what needs permission, and how companies can license bulk access.")
    parts = ([
        ("", ["© 2026 珍兴资本（ZX Capital）。本站的文章、页面设计、图表，以及自己计算、整理和预测的结果，版权归本站所有。"]),
        ("可以直接用", ["个人阅读、研究和学习。",
                    "引用少量文字或数据，写明“来源：珍兴资本 zxcapitalgroup.com”，并附上原页面的链接。",
                    "搜索引擎和 AI 助手正常抓取、收录，并在回答里注明出处。"]),
        ("需要先取得授权", ["转载整篇文章或整张表格，或者改写后当作自己的内容发布。",
                       "定期或批量抓取网页，以及直接调用本站的数据文件。",
                       "把本站的数据或预测放进自己的网站、App、报告或收费产品。",
                       "复制或镜像本站的页面。"]),
        ("公司付费授权", ["公司或团队需要批量或每天取用本站内容，可以付费取得授权。费用按取用的内容、频率和用途商定。",
                     "在<a href=\"/zh/contact.html?t=license\">联系我们</a>留言，写明公司名称、需要哪些页面或数据、多久取一次、用在哪里。"]),
        ("授权不包括什么", ["行情、基金、孖展和公告等原始数据来自第三方，权利归原来源，本站不能转授。需要这些数据，请直接向来源取得许可，来源列在<a href=\"/zh/about.html\">关于与数据来源</a>。"]),
        ("访问频率和侵权处理", ["短时间内大量请求可能会被拦截，正常浏览不受影响。",
                        "发现未经授权的搬运，本站会要求删除，并向相关平台投诉。"]),
    ] if zh else [
        ("", ["© 2026 ZX Capital. The articles, page design and charts on this site, and the figures it calculates, compiles or forecasts itself, belong to ZX Capital."]),
        ("Free to use", ["Personal reading, research and study.",
                         "Short quotes of text or data, credited to “ZX Capital, zxcapitalgroup.com” with a link to the page.",
                         "Normal crawling and indexing by search engines and AI assistants that cite the source."]),
        ("Ask first", ["Republishing whole articles or tables, or rewriting them as your own.",
                       "Scheduled or bulk collection of pages, or calling this site’s data files directly.",
                       "Putting the site’s data or forecasts into your own website, app, report or paid product.",
                       "Copying or mirroring pages."]),
        ("Paid licences for companies", ["Companies and teams that need the site’s content in bulk or every day can license it for a fee, agreed on what is taken, how often and what it is for.",
                                         "To ask, leave a message on the <a href=\"/contact.html?t=license\">contact page</a> with your company name, the pages or data you need, how often, and the intended use."]),
        ("What a licence does not cover", ["Raw quotes, fund data, margin figures and filings come from third parties and stay theirs; this site cannot pass on those rights. Get permission from the sources listed under <a href=\"/about.html\">About and data sources</a>."]),
        ("Rate limits and copying", ["Large numbers of requests in a short time may be blocked. Normal browsing is not affected.",
                                     "Where content is copied without permission, the site will ask for its removal and report it to the platform."]),
    ])
    h = shell(lang, title, desc, path)
    h += (f'<div class="hx"><header class="hub-h"><div class="bc" style="margin:0"><a href="{p}/">{"首页" if zh else "Home"}</a> <span>/</span> '
          f'<span>{"转载与数据授权" if zh else "Reuse and licensing"}</span></div><h1>{"转载与数据授权" if zh else "Reuse and data licensing"}</h1></header><div class="prose">')
    for head, items in parts:
        h += f"<h2>{head}</h2>" if head else ""
        h += "".join(f"<p>{x}</p>" for x in items) if len(items) < 3 else '<ul style="padding-left:1.2em">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"
    h += '</div><div style="height:50px"></div></div>'
    h = close(h, lang, {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": "https://zxcapitalgroup.com" + path})
    import zx_ui
    g.page(path.strip("/"), zx_ui.reskin(h, lang, path, None, css=("text.css",)))
    return path


def main():
    g.OUT = ROOT
    # Hong Kong date: the daily run lands around 06:30 HKT, and IPO close
    # dates are HK dates
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()
    if "--hub" in sys.argv:        # one market's page alone, after its close (hkipo_loop.py)
        for lang in ("en", "zh"):
            print("  wrote", gen_hub(lang, sys.argv[sys.argv.index("--hub") + 1], today))
        return 0
    import gen_privacy
    made = []
    for lang in ("en", "zh"):
        made.append(gen_home(lang, today))
        for key in ("ashare", "us"):          # /hk/ is made by gen_hk.py
            made.append(gen_hub(lang, key, today))
        made.append(gen_about(lang))
        made.append(gen_license(lang))
        made.append(gen_privacy.build(lang))
    g.gen_sitemap()
    import gen_fear
    gen_fear.sitemap()      # added here: generate_site.py is part of every stock page's fingerprint
    import sitemap_extra
    sitemap_extra.add()
    for m in made:
        print(f"  wrote {m}")
    print(f"  wrote /sitemap.xml\n\n{len(made)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
