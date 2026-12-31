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
import statistics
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

# (ticker, zh, en, group, hyperliquid market). Names worth watching; which of them are shown is decided
# by gate(): a contract has to exist and trade enough. A name without a contract yet (JPMorgan, Walmart)
# comes in by itself once it is listed and passes.
ROWS = [
    ("VOO", "标普500 ETF", "S&P 500 ETF", "idx", "SP500"),
    ("QQQ", "纳指100 ETF", "Nasdaq-100 ETF", "idx", "XYZ100"),
    ("SMH", "半导体 ETF", "Semiconductor ETF", "idx", "SMH"),
    ("DRAM", "存储芯片 ETF", "Memory ETF", "idx", "DRAM"),
    ("SOXL", "半导体三倍做多", "Semis 3x bull ETF", "idx", "SOXL"),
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
    ("SKHY", "SK 海力士", "SK hynix", "chip", "SKHY"),
    ("AMD", "AMD", "AMD", "chip", "AMD"),
    ("AVGO", "博通", "Broadcom", "chip", "AVGO"),
    ("TSM", "台积电", "TSMC", "chip", "TSM"),
    ("INTC", "英特尔", "Intel", "chip", "INTC"),
    ("ARM", "ARM", "Arm", "chip", "ARM"),
    ("MRVL", "迈威尔", "Marvell", "chip", "MRVL"),
    ("ASML", "阿斯麦", "ASML", "chip", "ASML"),
    ("PLTR", "Palantir", "Palantir", "soft", "PLTR"),
    ("ORCL", "甲骨文", "Oracle", "soft", "ORCL"),
    ("NFLX", "奈飞", "Netflix", "soft", "NFLX"),
    ("BABA", "阿里巴巴", "Alibaba", "soft", "BABA"),
    ("PANW", "派拓网络", "Palo Alto Networks", "soft", "PANW"),
    ("CRWV", "CoreWeave", "CoreWeave", "soft", "CRWV"),
    ("NBIS", "Nebius", "Nebius", "soft", "NBIS"),
    ("LLY", "礼来", "Eli Lilly", "con", "LLY"),
    ("COST", "开市客", "Costco", "con", "COST"),
    ("MRNA", "Moderna", "Moderna", "con", "MRNA"),
    ("WMT", "沃尔玛", "Walmart", "con", "WMT"),
    ("UNH", "联合健康", "UnitedHealth", "con", "UNH"),
    ("JNJ", "强生", "Johnson & Johnson", "con", "JNJ"),
    ("COIN", "Coinbase", "Coinbase", "fin", "COIN"),
    ("HOOD", "Robinhood", "Robinhood", "fin", "HOOD"),
    ("MSTR", "Strategy", "Strategy", "fin", "MSTR"),
    ("CRCL", "Circle", "Circle", "fin", "CRCL"),
    ("JPM", "摩根大通", "JPMorgan Chase", "fin", "JPM"),
    ("V", "Visa", "Visa", "fin", "V"),
    ("BRK.B", "伯克希尔", "Berkshire Hathaway", "fin", "BRKB"),
]
# Median daily turnover of the last 14 full days, in dollars: in at the first figure, out below the second,
# so that a name near the line does not come and go.
VOL_IN, VOL_OUT = 400e3, 300e3
NOT_STOCKS = {"CL", "HO", "GOLD", "SILVER"}   # crude oil, not Colgate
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
    """{date: (open, close)}"""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{t.replace('.', '-')}?range=1mo&interval=1d"
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.load(r)["chart"]["result"][0]
            out = {}
            q = res["indicators"]["quote"][0]
            for ts, o, c in zip(res["timestamp"], q["open"], q["close"]):
                if c is not None:
                    out[dt.datetime.fromtimestamp(ts, NY).date().isoformat()] = (float(o or c), float(c))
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


def gate(ctx):
    """Which contracts trade enough, looked at once a day: {coin: median daily turnover} and the set let in.
    Covers ROWS and every other contract named like a stock with a page here (those pages show its price)."""
    f = os.path.join(ROOT, "data", "afterhours_vol.json")
    old = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else dict(date="", vol={}, on=[])
    today = dt.datetime.now(UTC).strftime("%Y-%m-%d")
    px_ = {r["t"]: r["price"] for r in json.load(open(os.path.join(ROOT, "data", "us_stocks.json"), encoding="utf-8"))["rows"]}
    mine = {r[4] for r in ROWS}
    want = [c for c in ctx if c in mine or (c in px_ and c not in NOT_STOCKS and abs(float(ctx[c]["markPx"]) / px_[c] - 1) < .2)]
    if old["date"] == today and all(c in old["vol"] for c in want if c in mine):
        return old
    vol = {}
    for c in want:
        try:
            end = int(time.time() * 1000)
            k = post({"type": "candleSnapshot", "req": {"coin": f"{DEX}:{c}", "interval": "1d", "startTime": end - 16 * 864 * 10 ** 5, "endTime": end}}, 5)
            v = [float(x["v"]) * (float(x["o"]) + float(x["c"])) / 2 for x in k if x["T"] < end][-14:]
            if len(v) >= 3:
                vol[c] = round(statistics.median(v))
        except Exception as e:  # noqa: BLE001
            log("turnover kept from last time:", c, e)
            if c in old["vol"]:
                vol[c] = old["vol"][c]
        time.sleep(1.1)   # the API counts requests by the minute
    on = [c for c in vol if vol[c] >= (VOL_OUT if c in old["on"] else VOL_IN)]
    new = dict(date=today, vol=vol, on=on)
    json.dump(new, open(f, "w", encoding="utf-8", newline="\n"), separators=(",", ":"))
    log("trading enough:", len(on), "of", len(vol), "| too thin:", {c: vol[c] for c in vol if c in mine and c not in on})
    return new


HIST = os.path.join(ROOT, "data", "afterhours_hist.json")


def remember(d):
    """After a weekend or holiday: where the contracts stood at 18:00 New York time on the last evening, before
    index futures reopen, next to where the shares then opened. True when a line was added."""
    a, b = d["start_ny"][:10], d["end_ny"][:10]
    h = json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else []
    e = dt.date.fromisoformat(b)
    if d["live"] or (e - dt.date.fromisoformat(a)).days < 2 or any(x["open"] == b for x in h):
        return False
    eve = dt.datetime(e.year, e.month, e.day, 18, tzinfo=NY) - dt.timedelta(days=1)
    k, rows = int(eve.timestamp()) - IV, {}
    for r in d["rows"]:
        # a quiet quarter of an hour has no candle: the last one before it still stands
        v = [c for ts, c in zip(r["ts"], r["spark"]) if ts <= k]
        if v and r.get("op"):
            ref = r["close"] if r["direct"] else r["base"]
            rows[r["t"]] = [round((ref * (1 + v[-1] / 100) / r["base"] - 1) * 100, 2), round((r["op"] / r["close"] - 1) * 100, 2)]
    if len(rows) < 15:
        return False
    h = [*h, dict(close=a, open=b, rows=rows)][-60:]
    json.dump(h, open(HIST, "w", encoding="utf-8", newline="\n"), separators=(",", ":"))
    log("weekend recorded", a, "->", b, len(rows))
    return True


def collect(now=None):
    now = now or dt.datetime.now(UTC)
    start, end = window(now)
    live = now < end
    log("window", start.isoformat(), "->", end.isoformat(), "live" if live else "finished")
    m, ctx = post({"type": "metaAndAssetCtxs", "dex": DEX})
    ctx = {u["name"].split(":", 1)[1]: x for u, x in zip(m["universe"], ctx) if x.get("markPx") and not u.get("isDelisted")}
    mark = {c: float(x["markPx"]) for c, x in ctx.items()}
    G = gate(ctx)
    stop = min(now, end)
    rows = []
    for t, zh, en, grp, coin in ROWS:
        if coin not in mark:
            log("no market", coin)
            continue
        if coin not in G["on"] and t not in ("VOO", "QQQ", "SMH"):   # those three are the figures on top
            log("too thin", coin, G["vol"].get(coin))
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
        close = ych.get(start.date().isoformat(), (None, None))[1]
        direct = close is not None and abs(base / close - 1) < 0.015
        if close is None:
            close = base
        chg = (last / close - 1) if direct else (last / base - 1)
        spark = [round(c / (close if direct else base) * 100 - 100, 3) for _, c in after]
        if live:
            spark.append(round(chg * 100, 3))
        rows.append(dict(t=t, zh=zh, en=en, g=grp, coin=coin, close=round(close, 4), base=base,
                         direct=direct, last=round(last if direct else close * (1 + chg), 4),
                         chg=round(chg * 100, 3), spark=spark, ts=[ts for ts, _ in after], vol=round(float(ctx[coin]["dayNtlVlm"]))))
        if not live and end.date().isoformat() in ych:
            rows[-1]["op"] = round(ych[end.date().isoformat()][0], 4)
        log(f"{t:5} {coin:7} close {close:>10.2f} base {base:>10.2f} last {last:>10.2f} {'1:1' if direct else 'proxy'} {chg * 100:+.2f}%")
    return dict(start=start.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"), end=end.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"),
                start_ny=start.strftime("%Y-%m-%d %H:%M"), end_ny=end.strftime("%Y-%m-%d %H:%M"),
                live=live, updated=dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%MZ"), dex=DEX, rows=rows,
                perps={**{c: f"{DEX}:{c}" for c in G["on"] if c not in NOT_STOCKS and c not in {r[4] for r in ROWS}}, **{r["t"]: f'{DEX}:{r["coin"]}' for r in rows if r["direct"]}})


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


FUNDS = {"VOO", "QQQ", "SMH", "DRAM", "SOXL"}   # no market value of their own: listed, not on the map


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


def money(v, zh):
    """Turnover, as the page script writes it."""
    if zh:
        return f"{v / 1e8:.1f} 亿美元" if v >= 1e8 else f"{v / 1e4:,.0f} 万美元"
    return f"${v / 1e6:.0f}M" if v >= 1e7 else f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v / 1e3:.0f}K"


def kept(zh):
    """How weekends turned out: the bands by size of the weekend move, and the lines for the chart."""
    h = json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else []
    pts = [v for w in h for t, v in w["rows"].items() if t not in FUNDS and v[0] * v[1]]
    out = []
    for lo, hi, a, b in ((0, .5, "不到 0.5%", "Under 0.5%"), (.5, 1, "0.5%–1%", "0.5%-1%"), (1, 2, "1%–2%", "1%-2%"), (2, 1e9, "2% 以上", "2% or more")):
        k = [p * o > 0 for p, o in pts if lo <= abs(p) < hi]
        out.append((a if zh else b, sum(k), len(k)))
    return h, out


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
    # over a weekend or a holiday the heading says so (the script does the same in the browser)
    head = T(zh, "美股周末暗盘", "US weekend trading") if d["live"] and (en_.date() - st.date()).days > 1 else title
    lede = T(zh, "美股收盘以后、周末和假期，Hyperliquid 上的美股永续合约照样 7×24 小时交易。这里看标普、纳指、七姐妹、芯片、Anthropic 和 SpaceX 等新股，以及礼来、开市客、Coinbase 从上一个收盘到现在的涨跌：工作日晚上比当天收盘，周末比周五收盘。",
             "After the close, over weekends and on holidays, stock perpetuals on Hyperliquid keep trading around the clock. Here is how the S&P 500, Nasdaq-100, the Magnificent 7, chip stocks, new listings such as Anthropic and SpaceX, and names such as Eli Lilly, Costco and Coinbase have moved since the last close: on weeknights against that day's close, at weekends against Friday's.")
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
    # Search engines and AI readers take the page from its first dated sentence and its table: keep both in the HTML.
    asof = min(upd, dt.datetime.strptime(d["end"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC))
    asof_s = (asof.astimezone(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M") + "（北京时间）") if zh else (asof.astimezone(NY).strftime("%b %-d, %Y, %H:%M" if os.name != "nt" else "%b %#d, %Y, %H:%M") + " New York time")
    cl_d = f"{cl}（{sny[:10]}）" if zh else f"{cl} ({sny[:10]})"
    s7 = sorted((t for t in M7 if t in by), key=lambda t: -by[t]["chg"])
    ab = T(zh, f"截至 {asof_s}，相对{cl_d}，", f"As of {asof_s}, against the {cl_d}: ") + T(zh, "，", ", ").join(
        f"{n} {sg(v)}" for n, v in [(n, by[t]["chg"]) for t, n in (("VOO", T(zh, "标普 500", "S&P 500")), ("QQQ", T(zh, "纳指 100", "Nasdaq-100"))) if t in by] + [(T(zh, "七姐妹平均", "Magnificent 7 average"), avg)])
    ab += (T(zh, f"；七姐妹里最强的是{name[s7[0]]} {sg(by[s7[0]]['chg'])}，最弱的是{name[s7[-1]]} {sg(by[s7[-1]]['chg'])}。",
              f"; the strongest of the seven is {name[s7[0]]} {sg(by[s7[0]]['chg'])}, the weakest {name[s7[-1]]} {sg(by[s7[-1]]['chg'])}.") if s7 else T(zh, "。", "."))
    kp = "".join(f'<div><b class="{cls(v)}">{sg(v)}</b>{esc(n)}</div>' for n, v in (
        [(n, by[t]["chg"]) for t, n in (("VOO", T(zh, "标普 500", "S&P 500")), ("QQQ", T(zh, "纳指 100", "Nasdaq-100")), ("SMH", T(zh, "半导体", "Chips"))) if t in by]
        + [(T(zh, "七姐妹平均", "Magnificent 7"), avg)]))
    top = max(abs(r["chg"]) for r in rows) or 1
    # the full ranking is in the HTML; the script redraws the same rows with live prices
    tb = (f'<div class="rw h"><span>{T(zh, "名称", "Name")}</span><span>{cl}</span><span>{T(zh, "最新", "Latest")}</span>'
          f'<span style="text-align:center">{T(zh, "相对收盘的涨跌", "Move since the close")}</span><span>{T(zh, "收盘以来", "Path")}</span><span>{T(zh, "24 小时成交", "24h volume")}</span></div>')
    for r in order:
        u, n, c = stock_url(r["t"], p), name[r["t"]], r["chg"]
        w, tag = abs(c) / top * 36, "a" if u else "div"
        tb += (f'<{tag} class="rw"{f""" href="{u}\"""" if u else ""}><span><b>{esc(n)}</b><span class="n">{"" if n.upper() == r["t"] else r["t"] + "<em> · </em>"}<em>{money(r["vol"], zh)}</em></span></span>'
               f'<span class="n o">{px(r["close"])}</span><span class="n">{px(r["close"] * (1 + c / 100))}</span>'
               f'<span class="br n"><i class="{"up" if c >= 0 else "dn"}" style="width:{w:.1f}%"></i><span class="{cls(c)}" style="--w:{50 + w:.1f}%" data-s="{int(c >= 0)}">{sg(c)}</span></span>'
               f'{spark_svg(r["spark"])}<span class="n o">{money(r["vol"], zh)}</span></{tag}>')
    gn = dict(idx=T(zh, "ETF", "ETFs"), ipo=T(zh, "新上市", "New listings"), m7=T(zh, "七姐妹", "Magnificent 7"), chip=T(zh, "芯片", "Chips"),
              soft=T(zh, "软件与 AI 云", "Software and AI cloud"), con=T(zh, "医药消费", "Health and consumer"), fin=T(zh, "金融加密", "Finance and crypto"))
    dat = (f'<details class="dt"><summary>{T(zh, f"数据表：全部 {len(rows)} 只的收盘价和暗盘价", f"Table: closing and after-hours prices of all {len(rows)}")}</summary><div class="dw"><table class="n" data-noshare><caption id="dc">'
           + T(zh, f"截至 {asof_s}，价格单位美元", f"As of {asof_s}, prices in US dollars") + "</caption><thead><tr>"
           + "".join(f"<th>{x}</th>" for x in (T(zh, "名称", "Name"), T(zh, "代码", "Ticker"), T(zh, "类别", "Group"), cl_d, T(zh, "暗盘价", "After-hours"), T(zh, "涨跌", "Change"), T(zh, "24 小时成交", "24h volume")))
           + '</tr></thead><tbody id="db">'
           + "".join(f'<tr><td>{esc(name[r["t"]])}</td><td>{r["t"]}</td><td>{gn[r["g"]]}</td><td>{px(r["close"])}</td><td>{px(r["close"] * (1 + r["chg"] / 100))}</td><td class="{cls(r["chg"])}">{sg(r["chg"])}</td><td>{money(r["vol"], zh)}</td></tr>'
                     for k in gn for r in sorted((x for x in rows if x["g"] == k), key=lambda x: -x["chg"])) + "</tbody></table></div></details>")
    qas = [(T(zh, "什么是美股暗盘？", "What is after-hours trading in US stocks here?"),
            T(zh, "美股正常交易时间是美东 9:30–16:00。收盘后、周末和假期正股不交易（盘前盘后时段成交也很少），但 Hyperliquid 上的美股永续合约 7×24 小时交易，它的价格反映了市场对下一次开盘的预期，所以常被称为美股暗盘。",
              "The regular US session runs 09:30-16:00 New York time. After the close, at weekends and on holidays the shares barely trade, but stock perpetuals on Hyperliquid trade around the clock; their prices show what traders expect for the next open.")),
           (T(zh, "涨跌幅是怎么算的？", "How is the change calculated?"),
            T(zh, "从最近一个交易日的正式收盘价算到 Hyperliquid 最新标记价格：工作日晚上比当天收盘，周末比周五收盘，假期比假期前最后一个交易日收盘。正股开盘后，页面保留开盘前的最后价格，直到当天收盘后开始新一轮。",
              "From the latest official close to the latest Hyperliquid mark price: on weeknights against that day's close, at weekends against Friday's, over holidays against the last session before them. Once the shares open, the page keeps the last pre-open price until the next close starts a new round.")),
           (T(zh, f"现在七姐妹暗盘表现怎么样？", "How are the Magnificent 7 doing after hours?"),
            T(zh, f"截至{upd_s}，相对{cl}，七姐妹等权平均{pct(avg)}，" + "，".join(f"{by[t]['zh']}{pct(by[t]['chg'])}" for t in M7 if t in by) + "。",
              f"As of {upd_s}, against the {cl}, the equal-weight average is {pct(avg)}: " + ", ".join(f"{by[t]['en']} {pct(by[t]['chg'])}" for t in M7 if t in by) + "."))]
    qas.insert(2, (T(zh, "暗盘里为什么没有摩根大通、沃尔玛？", "Why are JPMorgan and Walmart not on the map?"),
                   T(zh, "只有在 Hyperliquid 上有合约、而且近两周每天成交中位数达到 40 万美元的股票才会放进来，成交太少的价格不可靠。摩根大通、沃尔玛目前在上面还没有合约，哪天有了、成交也够，会自动加进来。",
                     "A stock is shown when Hyperliquid lists a contract on it and its median daily volume over two weeks reaches $400,000; thinly traded prices are not reliable. JPMorgan and Walmart have no contract there yet, and join by themselves once one exists and trades enough.")) if not {"JPM", "WMT"} & set(by) else None)
    qas = [q for q in qas if q]
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(q)}</summary><p{" id=q7" if i == len(qas) - 1 else ""}>{esc(a)}</p></details>' for i, (q, a) in enumerate(qas))
    tabs = [("", T(zh, "全部", "All")), ("idx", T(zh, "大盘", "Indexes")), ("ipo", T(zh, "新上市", "New listings")), ("m7", T(zh, "七姐妹", "Magnificent 7")),
            ("chip", T(zh, "芯片", "Chips")), ("soft", T(zh, "软件与 AI 云", "Software and AI cloud")), ("con", T(zh, "医药消费", "Health and consumer")), ("fin", T(zh, "金融加密", "Finance and crypto"))]
    tabs = [t for t in tabs if not t[0] or any(r["g"] == t[0] for r in rows)]
    H, bands = kept(zh)
    names = {**name, **{r[0]: r[1] if zh else r[2] for r in ROWS}}
    pick = [t for t in dict.fromkeys(["VOO", "QQQ", *[r["t"] for r in rows]]) if sum(t in w["rows"] for w in H) >= 3]
    sh = [a / c for _, a, c in bands if c >= 20]
    grow = len(sh) > 2 and sh[-1] > sh[0] + .15 and sh[-1] == max(sh)
    acc = "" if len(H) < 3 else (
        f'<section class="acc"><div class="hd"><div><h2>{T(zh, "周末暗盘，开盘兑现了吗", "Did the weekend moves hold at the open?")}</h2><p class="sub">'
        + T(zh, f'最近 {len(H)} 个周末和假期，开市前一晚的暗盘对比正股实际开盘。', f'The last {len(H)} weekends and holidays: the contracts on the final evening against where the shares opened.')
        + f'</p></div><select id="hs" aria-label="{T(zh, "选择标的", "Choose a name")}"><option value="M7">{T(zh, "七姐妹平均", "Magnificent 7 average")}</option>'
        + "".join(f'<option value="{t}">{esc(T(zh, {"VOO": "标普 500", "QQQ": "纳指 100"}, {"VOO": "S&P 500", "QQQ": "Nasdaq-100"}).get(t, names[t]))}</option>' for t in pick)
        + f'</select></div><div class="ag"><div id="hc"></div><div class="ab"><h3>{T(zh, "暗盘动得越大，越可信", "The bigger the move, the more it held") if grow else T(zh, "暗盘和开盘方向一致吗", "Did the open go the same way?")}</h3><p>{T(zh, "个股暗盘涨跌幅，和开盘方向一致的次数", "How often a stock opened in the direction of its weekend move")}</p>'
        + "".join(f'<div class="bd"><span>{n}</span><i><b style="width:{a / c * 100:.0f}%"></b></i><strong class="n">{a / c * 100:.0f}%</strong><small class="n">{a}/{c}</small></div>' for n, a, c in bands if c)
        + f'<p class="nt">{T(zh, "暗盘取开市前一晚美东 18:00，美股期货恢复交易之前。同一个周末里个股常常同涨同跌，周末的次数还不多，比例会随记录增加而变化。", "Contracts are read at 18:00 New York time on the last evening, before index futures reopen. Stocks tend to move together within a weekend and there are few weekends so far, so these shares will shift as the record grows.")}</p></div></div></section>')
    h = (f'<header class="scr"><div class="top"><div><h1>{head}</h1><p class="st" id="st">{status}</p></div><p class="ab1 n" id="ab">{esc(ab)}</p><div class="kp n" id="kp">{kp}</div></div>'
         f'<div class="tm" id="tm"></div><div class="sl"><div><button class="pl" id="pl">{T(zh, "回放这一夜", "Replay")}</button><p class="now n" id="nw"></p></div>'
         f'<svg id="ln" tabindex="0" role="slider" aria-label="{T(zh, "拖动查看收盘后任意时刻的暗盘涨跌", "Drag to see the moves at any time since the close")}"></svg></div></header>'
         f'<section class="lst"><div class="hd"><div><h2>{T(zh, "谁动得最多", "Biggest moves")}</h2><p class="sub" id="ls">'
         + T(zh, f'{len(rows)} 只里 <b class="up n">{ups}</b> 只上涨，<b class="dn n">{downs}</b> 只下跌。动得最多的是{esc(name[big["t"]])}，<b class="n {cls(big["chg"])}">{sg(big["chg"])}</b>。',
             f'<b class="up n">{ups}</b> of {len(rows)} are up and <b class="dn n">{downs}</b> are down. The biggest move is {esc(name[big["t"]])}, <b class="n {cls(big["chg"])}">{sg(big["chg"])}</b>.')
         + '</p></div><div class="sg" id="sg">' + "".join(f'<button data-v="{k}"{"" if k else " class=on"}>{n}</button>' for k, n in tabs)
         + f'</div></div><div class="tb" id="tb">{tb}</div>{dat}<p class="nt">'
         + T(zh, "色块面积随市值增大，差距做过压缩，小公司也看得见，ETF 不在色块图里。近两周日成交中位数不到 40 万美元的合约不收。价格来自 Hyperliquid 上的永续合约，成交比正股少，开盘价可能与它不同。收盘价来自雅虎财经。仅供参考，不构成投资建议。",
             "Tiles grow with market value, on a compressed scale so that small companies stay visible; ETFs are left off the map. Contracts with a median daily volume under $400,000 over two weeks are left out. Prices come from perpetual contracts on Hyperliquid, which trade less than the shares, so the open can differ. Closing prices are from Yahoo Finance. For reference only, not investment advice.")
         + f'</p></section>{acc}<section class="qa" style="padding-top:0"><h2>{T(zh, "常见问题", "Questions")}</h2><div>{faq}</div></section>')
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美股", "US"), f"{p}/us/"), (title, path)]
    ld = seo.ld({"@type": "Dataset", "name": T(zh, "美股暗盘、周末暗盘", "US after-hours and weekend trading"), "description": lede, "url": "https://zxcapitalgroup.com" + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    data = dict(start=d["start"], dex=d["dex"], hol=sorted(HOLIDAYS), early=sorted(EARLY),
                rows=[dict(t=r["t"], n=name[r["t"]], g=r["g"], coin=r["coin"], close=r["close"], base=r["base"], direct=r["direct"],
                           cap=_CAPS.get(r["t"], 0), u=stock_url(r["t"], p), sp=r["spark"], ts=r["ts"], vol=r["vol"]) for r in rows],
                hist=[[w["close"], w["open"], {t: w["rows"][t] for t in dict.fromkeys([*pick, *M7]) if t in w["rows"]}] for w in H[-10:]])
    zx_ui.page(lang, T(zh, "美股暗盘、周末暗盘：七姐妹、Anthropic、SpaceX、纳指、标普最新涨跌（Hyperliquid 24 小时行情）| 珍兴资本",
                         "US after-hours and weekend trading: Magnificent 7, Anthropic, SpaceX, Nasdaq and S&P moves since the close | ZX Capital"), lede[:155], path, h, "after-hours", data, "/us/after-hours/", ld)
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
    if len(d["rows"]) < 20 and old:
        log("too few rows; keeping the previous page")
        return
    added = remember(d)
    # during the session the finished window does not change: skip the rewrite
    if not added and old and not d["live"] and not old.get("live") and old.get("start") == d["start"] and "--force" not in sys.argv:
        log("window already finished and written; nothing to do")
        return
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("wrote", *[page(lang, d) for lang in ("zh", "en")], f"({len(d['rows'])} rows, {'live' if d['live'] else 'finished'})")
    redirects()
    patch_sitemap()


if __name__ == "__main__":
    main()
