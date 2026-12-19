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
    "/hk/ipo/": dict(
        en=("IPO Calendar", "What is open now, entry cost and dates, and how the last three "
                            "months of listings traded."),
        zh=("打新日历", "正在招股的新股与入场费，以及近三个月上市新股的超购、中签与首日表现。"),
        src="/data/hkipo.json", ts="fetched_utc", stale=80),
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
        en=("Bitcoin Dashboard", "Price and 200-week average, halving cycles, drawdowns, against gold and stocks."),
        zh=("比特币看板", "价格与 200 周均线、四年减半周期、历次回撤，和黄金、美股对比。"),
        src="/btc/data.json", ts="fetched_utc", stale=80),
    "/btc/etf.html": dict(
        en=("Bitcoin ETFs", "Spot bitcoin ETFs in the US and Hong Kong, a futures ETF and bitcoin stocks."),
        zh=("比特币 ETF", "美股、港股现货比特币 ETF，期货 ETF 和比特币概念股。"),
        src="/btc/data.json", ts="fetched_utc", stale=80),
    "/crypto/": dict(
        en=("Crypto Prices", "35 assets: price, market cap and returns."),
        zh=("加密行情", "35 种加密资产的价格、市值与区间回报。"),
        src="/data/market.json", ts="fetched_utc", stale=80),
    "/defi/": dict(
        en=("DeFi Yields", "Pool APYs across chains and protocols, live from DeFiLlama."),
        zh=("DeFi 收益", "各链、各协议的流动性池年化收益，DeFiLlama 实时数据。"),
        src=None),
    "/calculator/": dict(
        en=("Calculators", "Compounding, portfolio backtests on real returns, FIRE and cost of living."),
        zh=("计算器", "复利、真实数据组合回测、FIRE 与各地生活成本。"),
        src=None, static=True),
}

MARKETS = {k: (en, zh, [h for h, *_ in items if h != "/hk/"])
           for k, en, zh, items in g.SECTIONS}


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
    p = '/zh' if zh else ''
    path = f'{p}/'
    u, hk, us = unlock_facts(), hk_facts(today), us_facts()

    title = ("ZX Capital 珍兴资本 - 全球市场数据与量化策略：美股、A股、港股、黄金、比特币" if zh else
             "ZX Capital - Market Data and Rules-Based Strategies: US, China, Hong Kong, Gold, Bitcoin")
    desc = ("今日行情看板，美股估值与暗盘，A股经典选股策略、解禁日历与可转债，港股打新，美国房价与行业研究。数据取自交易所与一手来源，每个交易日自动更新。"
            if zh else
            "Live market board, US valuations and after-hours moves, Hong Kong IPOs, China screens and "
            "convertibles, US house prices and industry research. Primary-source data, rebuilt every trading day.")
    h = shell(lang, title, desc, path).replace(
        "</head>", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@1,400;1,700&family=Noto+Serif+SC:wght@500;700&display=swap" media="print" onload="this.media=\'all\'"><noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@1,400;1,700&family=Noto+Serif+SC:wght@500;700&display=swap"></noscript></head>', 1)
    h += '<div class="hx">'

    # --- hero
    h += '<section class="hhero"><div class="hglow"></div><div>'
    h += f'<span class="eyebrow"><i></i>{"美股 · 黄金 · 比特币 · A股 · 港股" if zh else "US · GOLD · BITCOIN · CHINA · HONG KONG"}</span>'
    h += ('<h1>全球市场<br><b>数据与策略</b></h1>' if zh else
          '<h1>Market data<br><b>and strategies</b></h1>')
    h += ('<p class="lede">美股估值与暗盘、A股选股与解禁、港股打新、可转债、美国房价和行业研究。'
          '数据取自交易所和一手来源，每个交易日自动更新，规则事先写明。</p>' if zh else
          '<p class="lede">US valuations and after-hours moves, Hong Kong IPOs, China screens and convertibles, '
          'US house prices and industry research. Primary-source data, rebuilt every trading day, rules written down in advance.</p>')
    h += ('<figure class="hq hq-zh"><blockquote>要实现这个目标，就必须把<em>过程</em>和<em>结果</em>分开。'
          '在我们这一行，侥幸命中常常赢得掌声。但我想说，坚持正确的过程却依然出错，要难得多。</blockquote>'
          '<figcaption>萨姆·辛基 Sam Hinkie</figcaption></figure>' if zh else
          '<figure class="hq"><blockquote>In order to achieve this goal, you have to separate <em>process</em> from <em>results</em>. '
          'In our business, lucky shots are often applauded. But I would argue that it is much harder to stick to the right process and be wrong.</blockquote>'
          '<figcaption>Sam Hinkie</figcaption></figure>')
    h += '</div>'

    # --- the author's book (replaced the daily snapshot, 2026-12)
    h += hero_book(zh)
    h += '</section>'

    # --- live market board, then what is new
    import home_board
    h += home_board.board(zh, p)
    h += new_block(zh, p)

    # --- strategies
    h += strategies_block(zh, p)

    # --- markets
    h += (f'<div class="shd" id="markets"><div><h2>{"按市场" if zh else "By market"}</h2>'
          f'<p>{"每个市场一张图看当下，下面是该市场的全部工具。" if zh else "One chart per market for where things stand, then every tool for that market."}</p></div></div>')
    h += '<div class="mkts">'
    for key in ("us", "ashare", "hk"):
        h += market_panel(key, p, zh, u, hk, us)
    h += '</div>'

    # --- the rest
    h += (f'<div class="shd"><div><h2>{"黄金、比特币与工具" if zh else "Gold, bitcoin and tools"}</h2></div></div>'
          '<div class="more">')
    for hr in ("/gold/", "/btc/", "/gold/etf.html", "/btc/etf.html", "/crypto/", "/defi/", "/calculator/"):
        name, d = TOOLS[hr]["zh" if zh else "en"]
        h += (f'<a class="mo" href="{p}{hr}"><div class="n">{esc(name)}{fresh_chip(hr, zh)}</div>'
              f'<div class="d">{esc(d)}</div></a>')
    h += (f'<a class="mo" href="{p}/about.html"><div class="n">{"关于与数据来源" if zh else "About and sources"}</div>'
          f'<div class="d">{"每个工具用什么数据源、多久更新一次。" if zh else "Which source feeds each tool, and how often it refreshes."}</div></a>')
    h += '</div>'

    h += wechat_band(zh, p)
    h += (f'<p class="fine">{"本站所有内容仅供研究与学习参考，不构成任何投资建议或买卖证券的要约。投资有风险，过往表现不代表未来。" if zh else "Everything here is for research and education only. It is not investment advice or an offer to buy or sell securities. Investing involves risk; past performance does not predict future results."}'
          f' <a href="{p}/about.html">{"了解更多" if zh else "More"}</a></p>')
    h += '</div>'
    h = close(h, lang, {"@context": "https://schema.org", "@type": "WebSite",
                        "name": "ZX Capital", "url": "https://zxcapitalgroup.com" + path,
                        "description": desc, "inLanguage": "zh-CN" if zh else "en"})
    g.page(f"{'zh/' if zh else ''}index.html", h)
    return path


# ---------------------------------------------------------------- new
NEW = {
    "zh": [("/zh/industry/llm/", "大模型开发", "大模型怎么开发：算力、数据、代码，预训练到对齐各步骤，评估方法，训练成本和 API 价格。"),
           ("/zh/a-share/stock/", "A股选股策略", "高股息、三年高 ROE、神奇公式、格雷厄姆等 7 个经典策略，按最新财报每日重算。"),
           ("/zh/industry/cancer-vaccine/", "癌症疫苗", "主要癌症按致死程度排序，生存率趋势，以及各癌种疫苗和新药的最新试验结果。"),
           ("/zh/industry/tesla/", "特斯拉", "Robotaxi 车队逐日规模、FSD 付费客户、全球与中国欧美销量，每天自动刷新。")],
    "en": [("/industry/llm/", "Building LLMs", "How large language models are built: compute, data and code, each step from pre-training to alignment, evaluation, training cost and API prices."),
           ("/industry/cancer-vaccine/", "Cancer vaccines", "The major cancers ranked by how deadly they are, survival trends, and the latest vaccine and drug trial results for each."),
           ("/industry/tesla/", "Tesla", "Robotaxi fleet size day by day, paying FSD customers, and deliveries worldwide and by market."),
           ("/realestate/map/", "US house price map", "Median list prices, yearly change, days on market and inventory by county and ZIP code.")],
}


def new_block(zh, p):
    cards = "".join(f'<a class="nw" href="{h}"><span class="nw-t">{esc(n)}<i>{"新" if zh else "New"}</i></span>'
                    f'<span class="nw-d">{esc(d)}</span></a>' for h, n, d in NEW["zh" if zh else "en"])
    return (f'<div class="shd"><div><h2>{"最近上线" if zh else "Recently added"}</h2></div></div>'
            f'<div class="nws">{cards}</div>')


# ---------------------------------------------------------------- strategies
def strategies_block(zh, p):
    """Three strategy cards under the hero (data/strategies.json, scripts/strategies.py)."""
    try:
        S = json.load(open(os.path.join(ROOT, "data", "strategies.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    cards = []
    st, gd, sp = S.get("stable") or {}, S.get("gold"), S.get("spx")

    def card(n, tag, name, y, ys, body, keys, status, link=None):
        k = "".join(f"<span>{a}</span><em{' class=hi' if hi else ''}>{b}</em>" for a, b, hi in keys)
        a = f'<a class="qc-a" href="{link[0]}">{link[1]} →</a>' if link else ""
        return (f'<article class="qc"><div class="qc-h"><span>{tag}</span><b>{n:02d}</b></div><h3>{name}</h3>'
                f'<div class="qc-y"><span>{"预期年化" if zh else "Expected yearly"}</span><strong>{y}</strong></div>'
                f'<div class="qc-ys">{ys}</div><p class="qc-c">{body}</p><div class="qc-k">{k}</div>'
                f'<div class="qc-s">{status}</div>{a}</article>')

    if st.get("best"):
        best = st[st["best"]]
        NAME = {"rh": "Robinhood USDG", "cbl": "Coinbase USDC 借出" if zh else "Coinbase USDC lending",
                "cb": "Coinbase USDC 持有" if zh else "Coinbase USDC holding",
                "kr": "Kraken USDG", "ena": "Ethena sUSDe"}

        def note(k, r):
            if k == "rh":
                return (f'Morpho 借贷，近30天均值 {r["avg30"]:.2f}%' if zh else f'Morpho lending, 30-day avg {r["avg30"]:.2f}%')
            if k == "cbl":
                if r.get("boost"):
                    return (f'Morpho，含 One 加成 {r["boost"]:.2f}%，非会员 {r["std"]:.2f}%' if zh else
                            f'Morpho, incl. {r["boost"]:.2f}% One boost; {r["std"]:.2f}% without')
                return "Morpho，最高档" if zh else "Morpho, top vault"
            if k == "cb":
                return (f'Coinbase One；非会员 {r["std"]:.2f}%' if zh else f'Coinbase One; {r["std"]:.2f}% without') \
                    if r.get("std") else ("Coinbase One" if zh else "Coinbase One")
            if k == "kr":
                return (f'Kraken+；非会员 {r["std"]:.2f}%' if zh else f'Kraken+; {r["std"]:.2f}% without') \
                    if r.get("std") else "Kraken+"
            if k == "ena":
                return "赎回需等 7 天" if zh else "7-day unstaking"
            return ""
        order = st.get("order") or [k for k in ("rh", "cb") if st.get(k)]
        ys = (f'{len(order)} 家中当前最高：{NAME[st["best"]]}' if zh else
              f'Highest of {len(order)} live quotes: {NAME[st["best"]]}')
        if st["best"] == "rh":
            ys += (f'（借贷 {best["base"]:.2f}% + 激励 {best["reward"]:.2f}%）' if zh else
                   f' ({best["base"]:.2f}% lending + {best["reward"]:.2f}% incentive)')
        body = ("把闲置美元换成稳定币，放进当天收益最高的那一家。借出档经 Morpho 放给超额抵押借款人，"
                "持有档是交易所奖励；利率全部浮动，每天重新比较。" if zh else
                "Park idle dollars in a stablecoin wherever it pays most today: Morpho lending to "
                "over-collateralised borrowers, or exchange rewards. Every rate floats; compared daily.")
        keys = [(f'{NAME[k]}<small>（{note(k, st[k])}）</small>' if zh else
                 f'{NAME[k]}<small> ({note(k, st[k])})</small>', f'{st[k]["apy"]:.2f}%', k == st["best"])
                for k in order if st.get(k)][:3]  # top three only
        stale = [NAME[k] for k in order if (st.get(k) or {}).get("stale")]
        status = ((f'<i class="amb">待更新</i>{"、".join(stale)} 今天没取到，沿用上次的数字。' if zh else
                   f'<i class="amb">Stale</i>{", ".join(stale)} failed today; the last figure is shown.') if stale else
                  ('<i class="off">风险</i>激励和会员加成随时可能下调或取消；链上借贷有智能合约风险；sUSDe 在资金费率转负时收益会降到很低；'
                   '稳定币不是存款，没有存款保险。'
                   if zh else '<i class="off">Risk</i>Incentives and member boosts can be cut at any time; onchain '
                   'lending carries smart-contract risk; sUSDe pays little when funding turns negative; a stablecoin '
                   'is not a deposit and is not insured.'))
        cards.append(card(1, "稳定币" if zh else "Stablecoins", "稳定币质押" if zh else "Stablecoin yield",
                          f'{best["apy"]:.2f}%', ys, body, keys, status))

    def smart(n, tag, name, d, asset, link):
        ys = (f'回测 {d["start"]}–{d["end"][:4]}，按月定投的内部收益率' if zh else
              f'Backtest {d["start"]}–{d["end"][:4]}, money-weighted return of monthly buying')
        body = (f"每月定投{asset}，看价格离年线（250 日均线）多远：低于年线 10% 以上投 3 倍、5–10% 投 2 倍、"
                "0–5% 投 1.5 倍；高于年线 0–10% 照常，10% 以上投一半。" if zh else
                f"Buy {asset} monthly, sized by distance from the 250-day average: 10%+ below, 3x; 5-10%, 2x; "
                "0-5%, 1.5x; up to 10% above, 1x; further above, half.")
        w = d.get("win", {})
        keys = [("普通定投年化" if zh else "Plain monthly buying", f'{d["irr_plain"]:.2f}%', False),
                ((f"{len(w)} 个分段都跑赢，每年多" if zh else f"Ahead in all {len(w)} sub-periods, per year")
                 if w and min(w.values()) > 0 else ("分段超出普通定投" if zh else "Sub-periods vs plain"),
                 f"{min(w.values()):+.2f} ~ {max(w.values()):+.2f}" if w else "", True),
                ("总投入多出" if zh else "Extra money put in", f'{d["extra"]:+d}%', False)]
        m, dv, tm = d["this_mult"], d["this_dev"], d["this_month"]
        ms = (f"{m:g} 倍" if m != 0.5 else "半份") if zh else (f"{m:g}×" if m != 0.5 else "half")
        where = (f'{"低于" if dv < 0 else "高于"}年线 {abs(dv):.1f}%' if zh else
                 f'{abs(dv):.1f}% {"below" if dv < 0 else "above"} the 250-day average')
        now = (f'当前{"低于" if d["dev"] < 0 else "高于"}年线 {abs(d["dev"]):.1f}%。' if zh else
               f'Now {abs(d["dev"]):.1f}% {"below" if d["dev"] < 0 else "above"}.')
        cls = "on" if m > 1 else "off"
        status = (f'<i class="{cls}">{ms}</i>本月定投日（{tm}）{where}，投{ms}。{now}' if zh else
                  f'<i class="{cls}">{ms}</i>This month\'s buying day ({tm}): {where}, so {ms}. {now}')
        return card(n, tag, name, f'{d["irr"]:.2f}%', ys, body, keys, status, link)

    if gd:
        cards.append(smart(2, "黄金" if zh else "Gold", "黄金年线智能定投" if zh else "Gold, smart monthly buying",
                           gd, "黄金（GLD）" if zh else "gold (GLD)", (f"{p}/gold/", "金价看板" if zh else "Gold dashboard")))
    if sp:
        cards.append(smart(3, "标普 500" if zh else "S&P 500", "标普年线智能定投" if zh else "S&P 500, smart monthly buying",
                           sp, "标普 500（SPY）" if zh else "the S&P 500 (SPY)",
                           (f"{p}/etf/VOO.html#ta", "VOO 走势图（同样跟踪标普 500）" if zh else "VOO chart (same index)")))

    if not cards:
        return ""
    head = (f'<div class="shd" id="strategies"><div><h2>{"量化策略" if zh else "Quant strategies"}</h2>'
            f'<p>{"规则事先写死，每天按最新数据重算，并写明当下该怎么做。" if zh else "Rules fixed in advance, recomputed on each day's data, with what each says to do now."}</p></div></div>')
    note = ("预期年化：稳定币是平台当前报价，会随时变动；黄金与标普是历史回测中按月定投的内部收益率，含分红、"
            "未计税费，过去不代表未来。" if zh else
            "Expected yearly: for stablecoins, the platforms' current quotes, which change at any time; for gold "
            "and the S&P 500, the backtested money-weighted return of monthly buying, dividends included, "
            "before tax and fees. The past does not predict the future.")
    return (head + '<div class="qs">' + "".join(cards) + '</div>'
            + f'<p class="qnote">{note}{"数据截至 " if zh else " Data as of "}{esc(S.get("asof", ""))}{"。" if zh else "."}</p>')


# ---------------------------------------------------------------- wechat
def wechat_band(zh, p, n=3):
    """Latest articles from the WeChat account (data/wechat.json, scripts/update_wechat.py). Chinese home only."""
    if not zh:
        return ""
    try:
        arts = json.load(open(os.path.join(ROOT, "data", "wechat.json"), encoding="utf-8"))["articles"][:n]
    except Exception:
        return ""
    if not arts:
        return ""
    cards = "".join(
        f'<a class="wxc" data-wxa="{esc(a["id"])}" href="{esc(a["url"])}" target="_blank" rel="noopener">'
        + (f'<img src="{a["cover"]}" alt="" width="360" height="153" loading="lazy">' if a.get("cover") else "")
        + f'<div><small>{a["date"]}</small><h3>{esc(a["title"])}</h3><p>{esc(a["desc"])}</p><span>阅读全文 →</span></div></a>'
        for a in arts)
    return (f'<div class="shd"><div><h2>公众号文章</h2><p class="sub">「珍兴资本」最新推送：美股复盘、港股打新分析。'
            f'<a href="{g.WECHAT_QR}" target="_blank" rel="noopener" data-wx="home">扫码关注 →</a></p></div></div>'
            f'<div class="wxs">{cards}</div>')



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
    "hk": dict(path="/hk/",
               en=("Hong Kong", "What is open for subscription on HKEX, what it costs to apply, and "
                                "how the last three months of listings actually traded."),
               zh=("港股", "港交所正在招股的新股、申购成本，以及近三个月新股上市后的真实表现。")),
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
    u, hk, us = unlock_facts(), hk_facts(today), us_facts()
    viz = {"ashare": lambda: viz_unlock(u, zh, big=True) + viz_float(u, zh),
           "hk": lambda: viz_hk(hk, zh, limit=8),
           "us": lambda: viz_us(us, zh)}[key]()
    h = shell(lang, f'{name} - ZX Capital', lede, path, key)
    h += '<div class="hx"><header class="hub-h">'
    h += (f'<div class="bc" style="margin:0"><a href="{p}/">{"首页" if zh else "Home"}</a> '
          f'<span>/</span> <span>{esc(name)}</span></div>')
    h += f'<h1>{esc(name)}</h1><p>{esc(lede)}</p></header>'
    h += '<div class="hubgrid"><div class="panel"><div class="mk-viz">' + viz + '</div>'
    if key == "hk":
        items = (["招股书要点：基石、绿鞋、公配比例与承销团（模型从招股章程读取，逐步积累中）",
                  "暗盘表现：现有数据源为脚本渲染，尚未接入",
                  "港股通标的与南向资金"] if zh else
                 ["Prospectus essentials: cornerstones, greenshoe, public tranche, syndicate "
                  "(read from the prospectus, building up listing by listing)",
                  "Grey-market trading: the available source renders in script, not yet wired in",
                  "Southbound Connect eligibility and flows"])
        h += (f'<div class="plan"><h4>{"在做" if zh else "In progress"}</h4><ul>'
              + ''.join(f'<li>{esc(i)}</li>' for i in items) + '</ul></div>')
    h += '</div>'
    h += '<div class="panel"><div class="tools" style="margin:0;background:none">'
    h += ''.join(tool_row(x, p, zh) for x in MARKETS[key][2])
    h += '</div></div></div>'
    if key == "us":
        h += book_band(zh, "hub")
    h += '</div>'
    h = close(h, lang, {"@context": "https://schema.org", "@type": "CollectionPage",
                        "name": name, "description": lede,
                        "url": "https://zxcapitalgroup.com" + path})
    g.page(path.strip('/') + '/index.html', h)
    return path


# ---------------------------------------------------------------- about
SOURCES = [
    # tool, (en source, zh source), (en cadence, zh cadence)
    ("/a-share/unlock/", ("Eastmoney data centre (lockup schedule); SSE and SZSE market overviews (float)",
                          "东方财富数据中心（限售解禁）；上交所、深交所市场概况（流通市值）"),
     ("Daily", "每日")),
    ("/a-share/stock/", ("Eastmoney data centre (valuation, results, profiles, lockups); Tencent forward-adjusted prices", "东方财富数据中心（估值、业绩、公司资料、解禁）；腾讯前复权行情"), ("Each trading day", "每个交易日")),
    ("/a-share/new-funds/", ("Eastmoney Tiantian fund new-issue lists; Eastmoney CSI 300 monthly",
                             "天天基金新发基金（新成立与在售）；东方财富沪深 300 月线"), ("Daily", "每日")),
    (LOF, ("Eastmoney fund notices and NAV; Tencent quotes; Sina index quotes",
           "东方财富基金公告与净值；腾讯行情；新浪指数"), ("Every 10 min in session", "盘中每 10 分钟")),
    (OPT, ("Eastmoney option quotes", "东方财富期权行情"), ("Intraday", "盘中")),
    ("/cb/", ("Eastmoney data centre; yield to maturity computed from each prospectus",
              "东方财富数据中心；到期收益率按募集说明书的票息和赎回价计算"), ("Each trading day", "每个交易日")),
    ("/hk/ipo/", ("AAStocks IPO pages; HKEX prospectuses, read by a language model",
                  "AAStocks 新股页面；港交所披露易招股章程（由大模型读取）"), ("Daily", "每日")),
    ("/valuation/", ("Yahoo Finance", "Yahoo Finance"), ("Hourly in session", "盘中每小时")),
    (USO, ("Yahoo Finance option chains", "Yahoo Finance 期权链"), ("Each trading day", "每个交易日")),
    ("/realestate/", ("S&P Cotality Case-Shiller via FRED; Freddie Mac PMMS; Census median sale price and household income", "S&P Cotality Case-Shiller（经 FRED）；Freddie Mac 房贷利率调查；美国人口普查局中位售价与家庭收入"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/realestate/zx-index/", ("S&P Cotality Case-Shiller and FHFA house price indexes, BLS CPI rent, Freddie Mac PMMS (via FRED); Zillow Research ZHVI/ZORI", "Case-Shiller 与 FHFA 房价指数、美国劳工统计局 CPI 房租、Freddie Mac 房贷利率（经 FRED）；Zillow Research ZHVI/ZORI"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/realestate/map/", ("Realtor.com Economic Research; Census ZCTA centroids; us-atlas county outlines", "Realtor.com Economic Research；人口普查局 ZCTA 中心点；us-atlas 县界"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/realestate/metros/", ("Realtor.com Economic Research", "Realtor.com Economic Research"), ("Monthly (checked daily)", "每月（每日检查）")),
    ("/us/after-hours/", ("Hyperliquid (trade.xyz stock perpetuals); Yahoo Finance for closing prices", "Hyperliquid（trade.xyz 美股永续合约）；收盘价来自 Yahoo Finance"), ("Hourly while the market is shut, live in the browser", "休市期间每小时，网页内实时刷新")),
    ("/us-stock/", ("Yahoo Finance", "Yahoo Finance"), ("Daily after the US close", "美股收盘后每日")),
    ("/etf/", ("Yahoo Finance", "Yahoo Finance"), ("Daily after the US close", "美股收盘后每日")),
    ("/stock/", ("Yahoo Finance", "Yahoo Finance"), ("Daily after the US close", "美股收盘后每日")),
    ("/stock/list/", ("Yahoo Finance; Wikipedia S&P 500 list; Nasdaq", "Yahoo Finance；维基百科标普 500 成分股列表；纳斯达克"), ("Daily after the US close", "美股收盘后每日")),
    ("/gold/", ("Yahoo Finance (COMEX gold futures), FRED real yields", "Yahoo Finance（COMEX 黄金期货）、FRED 实际利率"), ("Daily", "每日")),
    ("/btc/", ("Yahoo Finance", "Yahoo Finance"), ("Daily", "每日")),
    ("/crypto/", ("CoinGecko", "CoinGecko"), ("Daily", "每日")),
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
         "投资有风险，可能损失本金。过往表现不代表未来结果。"] if zh else
        ["Everything on this site is for research and education. It is not investment advice, "
         "and not an offer or solicitation to buy or sell any security.",
         "Data comes from third parties and may be delayed, incomplete or wrong. Hong Kong "
         "prospectus fields are read from the filing by a language model; the page cites the "
         "source pages, and the filing itself is authoritative.",
         "Investing involves risk, including loss of principal. Past performance does not "
         "predict future results."]))
    h += '</div><div style="height:50px"></div></div>'
    h = close(h, lang, {"@context": "https://schema.org", "@type": "AboutPage",
                        "name": title, "url": "https://zxcapitalgroup.com" + path})
    g.page(f"{'zh/' if zh else ''}about.html", h)
    return path


def main():
    g.OUT = ROOT
    # Hong Kong date: the daily run lands around 06:30 HKT, and IPO close
    # dates are HK dates
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()
    made = []
    for lang in ("en", "zh"):
        made.append(gen_home(lang, today))
        for key in ("ashare", "hk", "us"):
            made.append(gen_hub(lang, key, today))
        made.append(gen_about(lang))
    g.gen_sitemap()
    for m in made:
        print(f"  wrote {m}")
    print(f"  wrote /sitemap.xml\n\n{len(made)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
