"""US after-hours ("美股暗盘"): /us/after-hours/ and /zh/us/after-hours/.

    python scripts/gen_afterhours.py

The US market trades 09:30-16:00 New York time; the stock perpetuals on
Hyperliquid (the trade.xyz deployer, dex "xyz") trade around the clock. This
page shows each watched stock's move from the most recent regular-session
close (weeknight: that day's close; weekend: Friday's) to the latest
Hyperliquid price, until the next open.

- Close: Yahoo daily bars (the official close).
- Latest: Hyperliquid mark price while the market is shut. During the
  regular session the page shows the window that just ended (last close to
  the last 15-minute price before the open).
- A stock whose perp tracks the share 1:1 is compared directly with the
  close. Anything else (an index perp standing in for an ETF, a perp on a
  different share basis) uses the perp's own move since the close applied to
  the share's close.

Data goes to data/afterhours.json. In the browser the page refreshes prices
from the Hyperliquid API (CORS is open) every 15 seconds, and if the build is
older than the current window it rolls over by itself, taking the base from
Hyperliquid's own candle at the close.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_afterhours"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402  page shell; the look and the live refresh are assets/zx/after-hours.*
sys.argv = _argv
g, esc = gh.g, gh.esc

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
HL = "https://api.hyperliquid.xyz/info"
DEX = "xyz"

# NYSE full holidays and 13:00 early closes (published calendar)
HOLIDAYS = {
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03",
    "2026-09-07", "2026-11-26", "2026-12-25",
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
    "2027-09-06", "2027-11-25", "2027-12-24",
    "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", "2028-07-04", "2028-09-04",
    "2028-11-23", "2028-12-25",
}
EARLY = {"2026-11-27", "2026-12-24", "2027-11-26", "2028-07-03", "2028-11-24"}

# (ticker, zh, en, group, hyperliquid market)
ROWS = [
    ("VOO", "标普500 ETF", "S&P 500 ETF", "idx", "SP500"),
    ("QQQ", "纳指100 ETF", "Nasdaq-100 ETF", "idx", "XYZ100"),
    ("SMH", "半导体 ETF", "Semiconductor ETF", "idx", "SMH"),
    ("MAGS", "七姐妹 ETF", "Magnificent 7 ETF", "idx", "MAGS"),
    ("ANT", "Anthropic", "Anthropic", "ipo", "ANT"),
    ("SPCX", "SpaceX", "SpaceX", "ipo", "SPCX"),
    ("CBRS", "Cerebras", "Cerebras", "ipo", "CBRS"),
    ("NVDA", "英伟达", "Nvidia", "m7", "NVDA"),
    ("AAPL", "苹果", "Apple", "m7", "AAPL"),
    ("MSFT", "微软", "Microsoft", "m7", "MSFT"),
    ("GOOGL", "谷歌", "Alphabet", "m7", "GOOGL"),
    ("AMZN", "亚马逊", "Amazon", "m7", "AMZN"),
    ("META", "Meta", "Meta", "m7", "META"),
    ("TSLA", "特斯拉", "Tesla", "m7", "TSLA"),
    ("MU", "美光", "Micron", "chip", "MU"),
    ("SNDK", "闪迪", "Sandisk", "chip", "SNDK"),
    ("WDC", "西部数据", "Western Digital", "chip", "WDC"),
    ("STX", "希捷", "Seagate", "chip", "STX"),
    ("SKHY", "SK 海力士", "SK hynix", "chip", "SKHY"),
    ("DRAM", "存储芯片 ETF", "Memory ETF", "chip", "DRAM"),
    ("SOXL", "半导体三倍做多", "Semis 3x bull ETF", "chip", "SOXL"),
    ("AMD", "AMD", "AMD", "chip", "AMD"),
    ("AVGO", "博通", "Broadcom", "chip", "AVGO"),
    ("TSM", "台积电", "TSMC", "chip", "TSM"),
    ("INTC", "英特尔", "Intel", "chip", "INTC"),
    ("ARM", "ARM", "Arm", "chip", "ARM"),
    ("MRVL", "迈威尔", "Marvell", "chip", "MRVL"),
    ("PLTR", "Palantir", "Palantir", "hot", "PLTR"),
    ("ORCL", "甲骨文", "Oracle", "hot", "ORCL"),
    ("NFLX", "奈飞", "Netflix", "hot", "NFLX"),
    ("COIN", "Coinbase", "Coinbase", "hot", "COIN"),
    ("MSTR", "Strategy", "Strategy", "hot", "MSTR"),
    ("HOOD", "Robinhood", "Robinhood", "hot", "HOOD"),
    ("CRWV", "CoreWeave", "CoreWeave", "hot", "CRWV"),
    ("NBIS", "Nebius", "Nebius", "hot", "NBIS"),
    ("BE", "Bloom Energy", "Bloom Energy", "hot", "BE"),
    ("RKLB", "Rocket Lab", "Rocket Lab", "hot", "RKLB"),
    ("CRCL", "Circle", "Circle", "hot", "CRCL"),
    ("SMCI", "超微电脑", "Supermicro", "hot", "SMCI"),
    ("IREN", "IREN", "IREN", "hot", "IREN"),
    ("MRNA", "Moderna", "Moderna", "hot", "MRNA"),
]
GROUPS = [("idx", "大盘指数", "Indexes"), ("ipo", "新上市", "Recent IPOs"), ("m7", "七姐妹", "Magnificent 7"),
          ("chip", "存储与芯片", "Memory and chips"), ("hot", "热门股", "Popular names")]
M7 = [r[0] for r in ROWS if r[3] == "m7"]


def log(*a):
    print(*a, flush=True)


def post(body, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(HL, json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            log("hyperliquid retry", e)
            time.sleep(2 * (i + 1))


def yahoo_daily(t):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=1mo&interval=1d"
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.load(r)["chart"]["result"][0]
            out = {}
            for ts, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
                if c is not None:
                    out[dt.datetime.fromtimestamp(ts, NY).date().isoformat()] = float(c)
            return out
        except Exception as e:  # noqa: BLE001
            log("yahoo retry", t, e)
            time.sleep(2 * (i + 1))
    return {}


def trading(d):
    return d.weekday() < 5 and d.isoformat() not in HOLIDAYS


def close_at(d):
    hh, mm = (13, 0) if d.isoformat() in EARLY else (16, 0)
    return dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=NY)


def window(now):
    """(start, end): the most recent regular-session close and the next open.
    Before that open the window is live (weeknights, weekends, holidays);
    during the session the page shows the window that just ended. The same
    rule is repeated in JS so the page can roll to a new window by itself."""
    ny = now.astimezone(NY)
    d = ny.date()
    while not (trading(d) and close_at(d) <= ny):
        d -= dt.timedelta(days=1)
    start = close_at(d)
    n = d + dt.timedelta(days=1)
    while not trading(n):
        n += dt.timedelta(days=1)
    end = dt.datetime(n.year, n.month, n.day, 9, 30, tzinfo=NY)
    return start, end


WD_ZH, WD_EN = "一二三四五六日", ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def close_label(start, zh):
    """周一收盘 / Mon close"""
    return f"周{WD_ZH[start.weekday()]}收盘" if zh else f"{WD_EN[start.weekday()]} close"


IV = 900  # candle length in seconds (15 minutes)


def candles(coin, t0, t1):
    c = post({"type": "candleSnapshot", "req": {"coin": f"{DEX}:{coin}", "interval": "15m",
                                                "startTime": int(t0.timestamp() * 1000), "endTime": int(t1.timestamp() * 1000)}})
    return [(k["t"] // 1000, float(k["c"])) for k in c]


def collect(now=None):
    now = now or dt.datetime.now(UTC)
    start, end = window(now)
    live = now < end
    log("window", start.isoformat(), "->", end.isoformat(), "live" if live else "finished")
    m, ctx = post({"type": "metaAndAssetCtxs", "dex": DEX})
    mark = {u["name"].split(":", 1)[1]: float(x["markPx"]) for u, x in zip(m["universe"], ctx)
            if x.get("markPx") and not u.get("isDelisted")}
    stop = min(now, end)
    rows = []
    for t, zh, en, grp, coin in ROWS:
        if coin not in mark:
            log("no market", coin)
            continue
        try:
            cs = candles(coin, start - dt.timedelta(hours=2), stop)
        except Exception as e:  # noqa: BLE001
            log("candles failed", coin, e)
            continue
        s0 = int(start.timestamp())
        before = [c for ts, c in cs if ts + IV <= s0]
        after = [(ts, c) for ts, c in cs if ts + IV > s0 and ts + IV <= int(stop.timestamp()) + IV - 1]
        if not before:
            log("no base candle", coin)
            continue
        base = before[-1]
        if live:
            last = mark[coin]
        else:
            done = [c for ts, c in cs if ts + IV <= int(end.timestamp())]
            last = done[-1]
        ych = yahoo_daily(t)
        close = ych.get(start.date().isoformat())
        direct = close is not None and abs(base / close - 1) < 0.015
        if close is None:
            close = base
        chg = (last / close - 1) if direct else (last / base - 1)
        spark = [round(c / (close if direct else base) * 100 - 100, 3) for _, c in after]
        if live:
            spark.append(round(chg * 100, 3))
        rows.append(dict(t=t, zh=zh, en=en, g=grp, coin=coin, close=round(close, 4), base=base,
                         direct=direct, last=round(last if direct else close * (1 + chg), 4),
                         chg=round(chg * 100, 3), spark=spark, ts=[ts for ts, _ in after]))
        log(f"{t:5} {coin:7} close {close:>10.2f} base {base:>10.2f} last {last:>10.2f} {'1:1' if direct else 'proxy'} {chg * 100:+.2f}%")
    return dict(start=start.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"), end=end.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"),
                start_ny=start.strftime("%Y-%m-%d %H:%M"), end_ny=end.strftime("%Y-%m-%d %H:%M"),
                live=live, updated=dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%MZ"), dex=DEX, rows=rows)


# ---------- page ----------

def T(zh, a, b):
    return a if zh else b


def pct(v, d=2):
    return f"{v:+.{d}f}%"


def cls(v):
    return "up" if v > 0.005 else "dn" if v < -0.005 else ""


def sg(v):
    """Signed percentage with a real minus sign, as the page script writes it."""
    return ("+" if v > 0 else "\u2212" if v < 0 else "") + f"{abs(v):.2f}%"


def px(v):
    return f"{v:,.2f}" if v < 1000 else f"{v:,.1f}"


FUNDS = {"VOO", "QQQ", "SMH", "MAGS", "DRAM", "SOXL"}   # no market value of their own: listed, not on the map


def caps():
    """Market values in $bn for the size of each tile. us_stocks.json has most; the rest (new listings, ADRs)
    are kept in data/afterhours_caps.json, refreshed by the daily job, which is the one with yfinance installed."""
    f = os.path.join(ROOT, "data", "afterhours_caps.json")
    extra = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    have = {r["t"]: r["mcap"] / 1e9 for r in json.load(open(os.path.join(ROOT, "data", "us_stocks.json"), encoding="utf-8"))["rows"] if r.get("mcap")}
    need = [r[0] for r in ROWS if r[0] not in have and r[0] not in FUNDS]
    try:
        import yfinance as yf
        for t in need:
            try:
                v = yf.Ticker(t).fast_info.market_cap
                if v:
                    extra[t] = round(v / 1e9, 1)
            except Exception as e:  # noqa: BLE001
                log("market value kept from last time:", t, str(e)[:60])
        json.dump({t: extra[t] for t in sorted(need) if t in extra}, open(f, "w", encoding="utf-8", newline="\n"))
    except ImportError:
        pass
    lost = [t for t in need if t not in extra]
    if lost:
        log("not on the map, no market value:", lost)
    return {t: round(v, 1) for t, v in {**extra, **have}.items() if t not in FUNDS}


_CAPS = None


_HAVE = None


def stock_url(t, p):
    """The stock or ETF page on this site, or an empty string."""
    global _HAVE
    if _HAVE is None:
        _HAVE = {f[:-5] for f in os.listdir(os.path.join(ROOT, "stock")) if f.endswith(".html")}
        _HAVE |= {f[:-5] for f in os.listdir(os.path.join(ROOT, "etf")) if f.endswith(".html")}
    if t in _HAVE:
        sec = "etf" if os.path.exists(os.path.join(ROOT, "etf", t + ".html")) else "stock"
        return f"{p}/{sec}/{t}.html"
    return ""


def spark_svg(s):
    lo, hi = min(s + [0]), max(s + [0])
    r = (hi - lo) or 1
    y = lambda v: f"{2 + (hi - v) / r * 26:.1f}"  # noqa: E731
    pts = " ".join(f"{i / max(len(s) - 1, 1) * 130:.1f},{y(v)}" for i, v in enumerate(s))
    return (f'<svg viewBox="0 0 130 30" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="130" y1="{y(0)}" y2="{y(0)}" stroke="#2b2e58"/>'
            f'<polyline fill="none" vector-effect="non-scaling-stroke" stroke="var(--{"up" if s and s[-1] >= 0 else "dn"})" stroke-width="1.6" points="{pts}"/></svg>')


def page(lang, d):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/us/after-hours/"
    rows = d["rows"]
    by = {r["t"]: r for r in rows}
    sny, eny = d["start_ny"], d["end_ny"]
    st = dt.datetime.strptime(sny, "%Y-%m-%d %H:%M")
    en_ = dt.datetime.strptime(eny, "%Y-%m-%d %H:%M")
    cl = close_label(st, zh)
    op = (f"周{WD_ZH[en_.weekday()]}开盘前" if zh else f"{WD_EN[en_.weekday()]} pre-open")
    upd = dt.datetime.strptime(d["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)
    upd_s = (upd.astimezone(ZoneInfo("Asia/Shanghai")).strftime("%m-%d %H:%M") + " 北京时间") if zh else (upd.astimezone(NY).strftime("%b %d %H:%M") + " ET")
    title = T(zh, "美股暗盘", "US after-hours")
    lede = T(zh, "美股收盘以后、周末和假期，Hyperliquid 上的美股永续合约照样 7×24 小时交易。这里看标普、纳指、Anthropic 和 SpaceX 等新股、七姐妹、存储芯片和热门股从上一个收盘到现在的涨跌：工作日晚上比当天收盘，周末比周五收盘。",
             "After the close, over weekends and on holidays, stock perpetuals on Hyperliquid keep trading around the clock. Here is how the S&P 500, Nasdaq-100, new listings such as Anthropic and SpaceX, the Magnificent 7, memory and chip stocks and other popular names have moved since the last close: on weeknights against that day's close, at weekends against Friday's.")
    global _CAPS
    if _CAPS is None:
        _CAPS = caps()
    name = {r["t"]: r["zh"] if zh else r["en"] for r in rows}
    m7 = [by[t]["chg"] for t in M7 if t in by]
    avg = sum(m7) / len(m7) if m7 else 0
    ups, downs = sum(r["chg"] > 0 for r in rows), sum(r["chg"] < 0 for r in rows)
    order = sorted(rows, key=lambda r: -abs(r["chg"]))
    big = order[0]
    left = max(0, int((dt.datetime.strptime(d["end"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC) - upd).total_seconds() // 60))
    until = (f"{left // 60} 小时 {left % 60} 分" if zh else f"{left // 60}h {left % 60}m") if left < 2880 else T(zh, f"{round(left / 1440)} 天", f"{round(left / 1440)} days")
    status = (T(zh, f"<b>正在交易</b>，{cl}到现在，离开盘还有 {until}", f"<b>Trading now</b>, moves since the {cl}. The market opens in {until}") if d["live"] else
              T(zh, f"已经开盘，这里是{cl}到开盘前的最后价格", f"The market has opened. These are the last prices before the open, against the {cl}"))
    kp = "".join(f'<div><b class="{cls(v)}">{sg(v)}</b>{esc(n)}</div>' for n, v in (
        [(n, by[t]["chg"]) for t, n in (("VOO", T(zh, "标普 500", "S&P 500")), ("QQQ", T(zh, "纳指 100", "Nasdaq-100")), ("SMH", T(zh, "半导体", "Chips"))) if t in by]
        + [(T(zh, "七姐妹平均", "Magnificent 7"), avg)]))
    top = max(abs(r["chg"]) for r in rows) or 1
    # the full ranking is in the HTML; the script redraws the same rows with live prices
    tb = (f'<div class="rw h"><span>{T(zh, "名称", "Name")}</span><span>{cl}</span><span>{T(zh, "最新", "Latest")}</span>'
          f'<span style="text-align:center">{T(zh, "相对收盘的涨跌", "Move since the close")}</span><span>{T(zh, "收盘以来", "Path")}</span></div>')
    for r in order:
        u, n, c = stock_url(r["t"], p), name[r["t"]], r["chg"]
        w, tag = abs(c) / top * 36, "a" if u else "div"
        tb += (f'<{tag} class="rw"{f""" href="{u}\"""" if u else ""}><span><b>{esc(n)}</b>{"" if n.upper() == r["t"] else f"""<span class="n">{r["t"]}</span>"""}</span>'
               f'<span class="n o">{px(r["close"])}</span><span class="n">{px(r["close"] * (1 + c / 100))}</span>'
               f'<span class="br n"><i class="{"up" if c >= 0 else "dn"}" style="width:{w:.1f}%"></i><span class="{cls(c)}" style="--w:{50 + w:.1f}%" data-s="{int(c >= 0)}">{sg(c)}</span></span>'
               f'{spark_svg(r["spark"])}</{tag}>')
    qas = [(T(zh, "什么是美股暗盘？", "What is after-hours trading in US stocks here?"),
            T(zh, "美股正常交易时间是美东 9:30–16:00。收盘后、周末和假期正股不交易（盘前盘后时段成交也很少），但 Hyperliquid 上的美股永续合约 7×24 小时交易，它的价格反映了市场对下一次开盘的预期，所以常被称为美股暗盘。",
              "The regular US session runs 09:30-16:00 New York time. After the close, at weekends and on holidays the shares barely trade, but stock perpetuals on Hyperliquid trade around the clock; their prices show what traders expect for the next open.")),
           (T(zh, "涨跌幅是怎么算的？", "How is the change calculated?"),
            T(zh, "从最近一个交易日的正式收盘价算到 Hyperliquid 最新标记价格：工作日晚上比当天收盘，周末比周五收盘，假期比假期前最后一个交易日收盘。正股开盘后，页面保留开盘前的最后价格，直到当天收盘后开始新一轮。",
              "From the latest official close to the latest Hyperliquid mark price: on weeknights against that day's close, at weekends against Friday's, over holidays against the last session before them. Once the shares open, the page keeps the last pre-open price until the next close starts a new round.")),
           (T(zh, f"现在七姐妹暗盘表现怎么样？", "How are the Magnificent 7 doing after hours?"),
            T(zh, f"截至{upd_s}，相对{cl}，七姐妹等权平均{pct(avg)}，" + "，".join(f"{by[t]['zh']}{pct(by[t]['chg'])}" for t in M7 if t in by) + "。",
              f"As of {upd_s}, against the {cl}, the equal-weight average is {pct(avg)}: " + ", ".join(f"{by[t]['en']} {pct(by[t]['chg'])}" for t in M7 if t in by) + "."))]
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(q)}</summary><p{" id=q7" if i == 2 else ""}>{esc(a)}</p></details>' for i, (q, a) in enumerate(qas))
    tabs = [("", T(zh, "全部", "All")), ("idx", T(zh, "大盘", "Indexes")), ("ipo", T(zh, "新上市", "New listings")), ("m7", T(zh, "七姐妹", "Magnificent 7")),
            ("chip", T(zh, "芯片", "Chips")), ("hot", T(zh, "热门股", "Popular"))]
    h = (f'<header class="scr"><div class="top"><div><h1>{title}</h1><p class="st" id="st">{status}</p></div><div class="kp n" id="kp">{kp}</div></div>'
         f'<div class="tm" id="tm"></div><div class="sl"><div><button class="pl" id="pl">{T(zh, "回放这一夜", "Replay")}</button><p class="now n" id="nw"></p></div>'
         f'<svg id="ln" tabindex="0" role="slider" aria-label="{T(zh, "拖动查看收盘后任意时刻的暗盘涨跌", "Drag to see the moves at any time since the close")}"></svg></div></header>'
         f'<section class="lst"><div class="hd"><div><h2>{T(zh, "谁动得最多", "Biggest moves")}</h2><p class="sub" id="ls">'
         + T(zh, f'{len(rows)} 只里 <b class="up n">{ups}</b> 只上涨，<b class="dn n">{downs}</b> 只下跌。动得最多的是{esc(name[big["t"]])}，<b class="n {cls(big["chg"])}">{sg(big["chg"])}</b>。',
             f'<b class="up n">{ups}</b> of {len(rows)} are up and <b class="dn n">{downs}</b> are down. The biggest move is {esc(name[big["t"]])}, <b class="n {cls(big["chg"])}">{sg(big["chg"])}</b>.')
         + '</p></div><div class="sg" id="sg">' + "".join(f'<button data-v="{k}"{"" if k else " class=on"}>{n}</button>' for k, n in tabs)
         + f'</div></div><div class="tb" id="tb">{tb}</div><p class="nt">'
         + T(zh, "色块面积随市值增大，差距做过压缩，小公司也看得见，ETF 不在色块图里。价格来自 Hyperliquid 上的永续合约，成交比正股少，开盘价可能与它不同。收盘价来自雅虎财经。仅供参考，不构成投资建议。",
             "Tiles grow with market value, on a compressed scale so that small companies stay visible; ETFs are left off the map. Prices come from perpetual contracts on Hyperliquid, which trade less than the shares, so the open can differ. Closing prices are from Yahoo Finance. For reference only, not investment advice.")
         + f'</p></section><section class="qa" style="padding-top:0"><h2>{T(zh, "常见问题", "Questions")}</h2><div>{faq}</div></section>')
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美股", "US"), f"{p}/us/"), (title, path)]
    ld = seo.ld({"@type": "Dataset", "name": title, "description": lede, "url": "https://zxcapitalgroup.com" + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    data = dict(start=d["start"], dex=d["dex"], hol=sorted(HOLIDAYS), early=sorted(EARLY),
                rows=[dict(t=r["t"], n=name[r["t"]], g=r["g"], coin=r["coin"], close=r["close"], base=r["base"], direct=r["direct"],
                           cap=_CAPS.get(r["t"], 0), u=stock_url(r["t"], p), sp=r["spark"], ts=r["ts"]) for r in rows])
    zx_ui.page(lang, T(zh, "美股暗盘：盘后与周末七姐妹、Anthropic、SpaceX、纳指、标普最新涨跌（Hyperliquid 24 小时行情）| 珍兴资本",
                         "US after-hours: Magnificent 7, Anthropic, SpaceX, Nasdaq and S&P moves since the close, nights and weekends | ZX Capital"), lede[:155], path, h, "after-hours", data, "/us/after-hours/", ld)
    return path


def patch_sitemap():
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    s = s.replace("  <url><loc>https://zxcapitalgroup.com/us/weekend/</loc><changefreq>hourly</changefreq><priority>0.8</priority></url>\n", "")
    s = s.replace("  <url><loc>https://zxcapitalgroup.com/zh/us/weekend/</loc><changefreq>hourly</changefreq><priority>0.8</priority></url>\n", "")
    for u in ("/us/after-hours/", "/zh/us/after-hours/"):
        if f"<loc>https://zxcapitalgroup.com{u}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url><loc>https://zxcapitalgroup.com{u}</loc><changefreq>hourly</changefreq><priority>0.8</priority></url>\n</urlset>")
    open(p, "w", encoding="utf-8", newline="\n").write(s)


def redirects():
    """/us/weekend/ was this page's first address (live for a few hours)."""
    for p in ("", "/zh"):
        to = f"{p}/us/after-hours/"
        html = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>Moved to {to}</title>'
                f'<link rel="canonical" href="https://zxcapitalgroup.com{to}"><meta name="robots" content="noindex">'
                f'<meta http-equiv="refresh" content="0; url={to}"></head><body><a href="{to}">{to}</a></body></html>')
        d = os.path.join(ROOT, p.strip("/"), "us", "weekend")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write(html)


def main():
    g.OUT = ROOT
    out = os.path.join(ROOT, "data", "afterhours.json")
    old = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else None
    d = collect()
    if len(d["rows"]) < len(ROWS) // 2 and old:
        log("too few rows; keeping the previous page")
        return
    # during the session the finished window does not change: skip the rewrite
    if old and not d["live"] and not old.get("live") and old.get("start") == d["start"] and "--force" not in sys.argv:
        log("window already finished and written; nothing to do")
        return
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("wrote", *[page(lang, d) for lang in ("zh", "en")], f"({len(d['rows'])} rows, {'live' if d['live'] else 'finished'})")
    redirects()
    patch_sitemap()


if __name__ == "__main__":
    main()
