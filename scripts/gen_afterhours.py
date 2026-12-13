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
from the Hyperliquid API (CORS is open) every minute, and if the build is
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
import tools_ui as ui  # noqa: E402
import seo  # noqa: E402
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
    ("AMD", "AMD", "AMD", "chip", "AMD"),
    ("AVGO", "博通", "Broadcom", "chip", "AVGO"),
    ("TSM", "台积电", "TSMC", "chip", "TSM"),
    ("INTC", "英特尔", "Intel", "chip", "INTC"),
    ("ARM", "ARM", "Arm", "chip", "ARM"),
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
]
GROUPS = [("idx", "大盘指数", "Indexes"), ("m7", "七姐妹", "Magnificent 7"),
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
    return "wk-up" if v > 0.005 else "wk-dn" if v < -0.005 else "wk-fl"


def px(v):
    return f"{v:,.2f}" if v < 1000 else f"{v:,.1f}"


def spark_svg(s, w=120, h=30):
    if len(s) < 2:
        return ""
    lo, hi = min(s + [0]), max(s + [0])
    rng = (hi - lo) or 1
    x = lambda i: 2 + i * (w - 4) / (len(s) - 1)
    y = lambda v: 2 + (hi - v) / rng * (h - 4)
    pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(s))
    return (f'<svg class="wk-sp {cls(s[-1])}" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<line x1="0" x2="{w}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="z"/><polyline points="{pts}"/></svg>')


def main_chart(d, zh):
    """VOO, QQQ and the Magnificent 7 average since the close."""
    by = {r["t"]: r for r in d["rows"]}
    lines = []
    for key, name, col in (("VOO", T(zh, "标普500（VOO）", "S&P 500 (VOO)"), "#60a5fa"),
                           ("QQQ", T(zh, "纳指100（QQQ）", "Nasdaq-100 (QQQ)"), "#a78bfa")):
        if key in by and len(by[key]["spark"]) > 1:
            lines.append((name, col, by[key]["spark"]))
    m7 = [by[t]["spark"] for t in M7 if t in by and len(by[t]["spark"]) > 1]
    if m7:
        n = min(len(s) for s in m7)
        lines.append((T(zh, "七姐妹等权平均", "Magnificent 7, equal weight"), "#f0a050",
                      [sum(s[i] for s in m7) / len(m7) for i in range(n)]))
    if not lines:
        return ""
    ts = by.get("VOO", d["rows"][0])["ts"]
    W, H, ml, mr, mt, mb = 980, 300, 52, 16, 16, 34
    iw, ih = W - ml - mr, H - mt - mb
    allv = [v for _, _, s in lines for v in s] + [0]
    lo, hi = min(allv), max(allv)
    pad = max((hi - lo) * 0.12, 0.15)
    lo, hi = lo - pad, hi + pad
    n = max(len(s) for _, _, s in lines)
    x = lambda i: ml + i * iw / max(n - 1, 1)
    y = lambda v: mt + (hi - v) / (hi - lo) * ih
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{T(zh, "暗盘走势", "After-hours moves")}">']
    step = [0.1, 0.25, 0.5, 1, 2, 5][next((i for i, s in enumerate([0.1, 0.25, 0.5, 1, 2, 5]) if (hi - lo) / s <= 7), 5)]
    v = (lo // step) * step
    while v <= hi:
        if v >= lo:
            out.append(f'<line x1="{ml}" x2="{ml + iw}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{"rgba(255,255,255,.18)" if abs(v) < 1e-9 else "rgba(255,255,255,.05)"}"/>'
                       f'<text x="{ml - 8}" y="{y(v) + 3.5:.1f}" text-anchor="end" fill="#64748b" font-size="10" font-family="monospace">{v:+.2f}%</text>')
        v += step
    every = 3 if len(ts) <= 96 else 12
    for i, t in enumerate(ts[:n]):
        tt = dt.datetime.fromtimestamp(t + IV, NY)
        lab = tt.strftime("%a %H:%M") if not zh else f'{WD_ZH[tt.weekday()]} {tt.strftime("%H:%M")}'
        if tt.minute == 0 and tt.hour % every == 0:
            out.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{mt}" y2="{mt + ih}" stroke="rgba(255,255,255,.04)"/>'
                       f'<text x="{x(i):.1f}" y="{H - 12}" text-anchor="middle" fill="#64748b" font-size="10">{(T(zh, "周", "") + lab) if zh else lab}</text>')
    for name, col, s in lines:
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(s))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>'
                   f'<circle cx="{x(len(s) - 1):.1f}" cy="{y(s[-1]):.1f}" r="3.5" fill="{col}"/>')
    out.append("</svg>")
    leg = "".join(f'<span><i style="background:{c}"></i>{esc(nm)} <b class="{cls(s[-1])}">{pct(s[-1])}</b></span>' for nm, c, s in lines)
    tz = T(zh, "横轴为美东时间", "New York time")
    return f'<div class="wk-lg">{leg}<em>{tz}</em></div>' + "".join(out)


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
    lede = T(zh, "美股收盘以后、周末和假期，Hyperliquid 上的美股永续合约照样 7×24 小时交易。这里看标普、纳指、七姐妹、存储芯片和热门股从上一个收盘到现在的涨跌：工作日晚上比当天收盘，周末比周五收盘。",
             "After the close, over weekends and on holidays, stock perpetuals on Hyperliquid keep trading around the clock. Here is how the S&P 500, Nasdaq-100, the Magnificent 7, memory and chip stocks and other popular names have moved since the last close: on weeknights against that day's close, at weekends against Friday's.")
    status = (T(zh, "进行中", "Live") if d["live"] else T(zh, "已结束", "Finished"))
    span = T(zh, f"{cl}（美东 {sny[5:]}）→ {'最新' if d['live'] else op + '（美东 ' + eny[5:] + '）'}",
             f"{cl} ({sny[5:]} ET) → {'latest' if d['live'] else op + ' (' + eny[5:] + ' ET)'}")
    h = gh.shell(lang, T(zh, "美股暗盘：盘后与周末七姐妹、纳指、标普最新涨跌（Hyperliquid 24 小时行情）| 珍兴资本",
                         "US after-hours: Magnificent 7, Nasdaq and S&P moves since the close, nights and weekends | ZX Capital"),
                 lede[:155], path, "/us/after-hours/")
    h = h.replace("</head>", f"<style>{ui.CSS}{CSS}</style></head>")
    h += f'<div class="hx zt wk {"wk-cn" if zh else "wk-en"}">'
    h += (f'<header class="hub-h"><div class="bc" style="margin:0"><a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> '
          f'<a href="{p}/us/">{T(zh, "美股", "US")}</a> <span>/</span> <span style="color:var(--t)">{title}</span></div>'
          f'<h1>{title}</h1><p>{esc(lede)}</p>'
          f'<div class="meta"><span class="wk-st {"on" if d["live"] else ""}" id="wk-st">{status}</span> <b id="wk-span">{span}</b> · '
          f'{T(zh, "更新于", "Updated")} <span id="wk-upd">{upd_s}</span> · {T(zh, "数据：Hyperliquid（trade.xyz）、Yahoo Finance", "Data: Hyperliquid (trade.xyz), Yahoo Finance")}</div></header>')

    # headline cards
    def card(t, label):
        r = by.get(t)
        if not r:
            return ""
        return (f'<div data-t="{t}"><small>{label}</small><b class="wk-c {cls(r["chg"])}">{pct(r["chg"])}</b>'
                f'<span><em class="wk-l">{px(r["last"])}</em> · <i class="wk-cl">{T(zh, "收盘", "close")} {px(r["close"])}</i></span></div>')
    m7 = [by[t]["chg"] for t in M7 if t in by]
    avg = sum(m7) / len(m7) if m7 else 0
    ups = sum(1 for r in rows if r["chg"] > 0)
    h += '<div class="wk-kp">' + card("VOO", T(zh, "标普500 · VOO", "S&P 500 · VOO")) + card("QQQ", T(zh, "纳指100 · QQQ", "Nasdaq-100 · QQQ"))
    h += (f'<div id="wk-m7"><small>{T(zh, "七姐妹等权平均", "Magnificent 7 average")}</small><b class="wk-c {cls(avg)}">{pct(avg)}</b>'
          f'<span>{T(zh, "7 只等权", "equal weight")}</span></div>')
    h += card("SMH", T(zh, "半导体 · SMH", "Semis · SMH"))
    h += (f'<div id="wk-br"><small>{T(zh, "上涨 / 下跌", "Up / down")}</small><b><span class="wk-up">{ups}</span> / <span class="wk-dn">{len(rows) - ups}</span></b>'
          f'<span>{T(zh, f"共 {len(rows)} 只", f"of {len(rows)}")}</span></div></div>')

    # heat tiles
    h += '<div class="wk-hm">' + "".join(
        f'<a href="#r-{r["t"]}" data-t="{r["t"]}" class="wk-tile" style="{tile_bg(r["chg"], zh)}"><b>{r["t"]}</b><span class="wk-c">{pct(r["chg"])}</span></a>'
        for r in rows) + "</div>"

    h += '<div id="wk-chart">' + h2(T(zh, "暗盘走势", "Since the close"),
            T(zh, f'从<span class="wk-thc">{cl}</span>起，每 15 分钟一个点，最后一点是实时价。', f'From the <span class="wk-thc">{cl}</span>, one point every 15 minutes; the last point is live.'))
    h += f'<div class="wk-card">{main_chart(d, zh)}</div></div>'

    head = "".join(f'<th{" class=wk-thc" if i == 2 else ""}>{x}</th>' for i, x in enumerate(T(zh, ["代码", "名称", cl, "最新", "涨跌幅", "暗盘走势"],
                                                 ["Ticker", "Name", cl, "Latest", "Change", "Since close"])))
    for key, zn, en in GROUPS:
        rs = [r for r in rows if r["g"] == key]
        if not rs:
            continue
        h += h2(T(zh, zn, en))
        h += f'<div class="ut wk-t"><table><thead><tr>{head}</tr></thead><tbody>'
        for r in sorted(rs, key=lambda r: -r["chg"]):
            link = stock_link(r["t"], p)
            nm = esc(r["zh"] if zh else r["en"])
            h += (f'<tr id="r-{r["t"]}" data-t="{r["t"]}"><td><b>{link}</b></td><td>{nm}</td><td class="wk-cv">{px(r["close"])}</td>'
                  f'<td class="wk-l">{px(r["last"])}</td><td><b class="wk-c {cls(r["chg"])}">{pct(r["chg"])}</b></td>'
                  f'<td class="wk-spc">{spark_svg(r["spark"])}</td></tr>')
        h += "</tbody></table></div>"

    qas = [(T(zh, "什么是美股暗盘？", "What is after-hours trading in US stocks here?"),
            T(zh, "美股正常交易时间是美东 9:30–16:00。收盘后、周末和假期正股不交易（盘前盘后时段成交也很少），但 Hyperliquid 上的美股永续合约 7×24 小时交易，它的价格反映了市场对下一次开盘的预期，所以常被称为美股暗盘。",
              "The regular US session runs 09:30-16:00 New York time. After the close, at weekends and on holidays the shares barely trade, but stock perpetuals on Hyperliquid trade around the clock; their prices show what traders expect for the next open.")),
           (T(zh, "涨跌幅是怎么算的？", "How is the change calculated?"),
            T(zh, "从最近一个交易日的正式收盘价算到 Hyperliquid 最新标记价格：工作日晚上比当天收盘，周末比周五收盘，假期比假期前最后一个交易日收盘。正股开盘后，页面保留开盘前的最后价格，直到当天收盘后开始新一轮。",
              "From the latest official close to the latest Hyperliquid mark price: on weeknights against that day's close, at weekends against Friday's, over holidays against the last session before them. Once the shares open, the page keeps the last pre-open price until the next close starts a new round.")),
           (T(zh, f"现在七姐妹暗盘表现怎么样？", "How are the Magnificent 7 doing after hours?"),
            T(zh, f"截至{upd_s}，相对{cl}，七姐妹等权平均{pct(avg)}，" + "，".join(f"{by[t]['zh']}{pct(by[t]['chg'])}" for t in M7 if t in by) + "。",
              f"As of {upd_s}, against the {cl}, the equal-weight average is {pct(avg)}: " + ", ".join(f"{by[t]['en']} {pct(by[t]['chg'])}" for t in M7 if t in by) + "."))]
    h += seo.faq_html(qas, T(zh, "常见问题", "FAQ"))
    h += '<p class="tdisc">' + T(zh, "暗盘价格来自链上永续合约，流动性比正股小，开盘价可能与之不同。仅供参考，不构成投资建议。",
                                  "After-hours prices come from on-chain perpetuals, which are thinner than the stocks themselves; the open can differ. For reference only, not investment advice.") + "</p></div>"
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美股", "US"), f"{p}/us/"), (title, path)]
    ld = seo.ld({"@type": "Dataset", "name": title, "description": lede, "url": "https://zxcapitalgroup.com" + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    out = gh.close(h, lang, ld)
    cfg = dict(start=d["start"], end=d["end"], dex=d["dex"], zh=zh, m7=M7, hol=sorted(HOLIDAYS), early=sorted(EARLY),
               rows={r["t"]: [r["coin"], r["close"], r["base"], 1 if r["direct"] else 0] for r in rows})
    out = out.replace("</body>", "<script>var WK=" + json.dumps(cfg, ensure_ascii=False, separators=(",", ":")) + ";" + JS + "</script></body>")
    g.page(path.lstrip("/") + "index.html", out)
    return path


def tile_bg(v, zh):
    a = min(abs(v) / 4, 1) * 0.55 + 0.08
    up = (240, 74, 90) if zh else (22, 199, 132)
    dn = (22, 199, 132) if zh else (240, 74, 90)
    c = up if v > 0 else dn if v < 0 else (100, 116, 139)
    return f"background:rgba({c[0]},{c[1]},{c[2]},{a:.2f})"


_HAVE = None


def stock_link(t, p):
    global _HAVE
    if _HAVE is None:
        _HAVE = {f[:-5] for f in os.listdir(os.path.join(ROOT, "stock")) if f.endswith(".html")}
        _HAVE |= {f[:-5] for f in os.listdir(os.path.join(ROOT, "etf")) if f.endswith(".html")}
    if t in _HAVE:
        sec = "etf" if os.path.exists(os.path.join(ROOT, "etf", t + ".html")) else "stock"
        return f'<a href="{p}/{sec}/{t}.html">{t}</a>'
    return t


def h2(t, sub=""):
    s = f'<p class="tcap" style="margin:0 2px 10px">{sub}</p>' if sub else ""
    return f'<h2 style="font-size:21px;color:#f1f5f9;margin:34px 2px 8px">{t}</h2>{s}'


CSS = r"""
.wk-cn{--up:#f04a5a;--dn:#16c784}.wk-en{--up:#16c784;--dn:#f04a5a}
.wk .wk-up{color:var(--up)}.wk .wk-dn{color:var(--dn)}.wk .wk-fl{color:#94a3b8}
.wk-st{display:inline-block;font-size:12px;padding:2px 9px;border-radius:99px;background:#1c2433;color:#94a3b8;margin-right:4px}
.wk-st.on{background:rgba(0,220,130,.14);color:#00dc82}.wk-st.on:before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#00dc82;margin-right:6px;vertical-align:1px;animation:wkp 1.6s infinite}
@keyframes wkp{50%{opacity:.25}}
.wk-kp{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-bottom:14px}
.wk-kp>div{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:12px 14px}
.wk-kp small{display:block;color:#64748b;font-size:12px}.wk-kp b{display:block;font-family:'Space Mono',monospace;font-size:24px;margin:4px 0}
.wk-kp span{display:block;color:#64748b;font-size:11.5px}.wk-kp em{font-style:normal;color:#cbd5e1}
.wk-hm{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:6px;margin:0 0 6px}
.wk-tile{display:block;border-radius:10px;padding:9px 6px;text-align:center;color:#f8fafc!important;text-decoration:none!important;transition:transform .15s}
.wk-tile:hover{transform:translateY(-2px)}.wk-tile b{display:block;font-size:13px}.wk-tile span{font-family:'Space Mono',monospace;font-size:12.5px}
.wk-card{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:12px 12px 4px}
.wk-card svg{display:block;width:100%;height:auto}
.wk-lg{display:flex;flex-wrap:wrap;gap:16px;color:#94a3b8;font-size:12.5px;margin:2px 4px 8px}
.wk-lg i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}.wk-lg em{margin-left:auto;font-style:normal;color:#475569;font-size:11.5px}
.wk-t td:nth-child(2),.wk-t th:nth-child(2){font-family:inherit!important;text-align:left!important;color:#cbd5e1}
.wk-kp b span{display:inline;font-size:inherit}
.wk-t td a{color:#e2e8f0}.wk-t td a:hover{color:#00dc82}
.wk-sp{width:120px;height:30px;display:block;margin-left:auto}.wk-sp polyline{fill:none;stroke-width:1.6;stroke:currentColor}.wk-sp .z{stroke:rgba(255,255,255,.12);stroke-dasharray:2 2}
.wk-sp.wk-up{color:var(--up)}.wk-sp.wk-dn{color:var(--dn)}
.wk-flash{animation:wkf 1s}@keyframes wkf{0%{background:rgba(255,255,255,.08)}}
@media(max-width:860px){.wk-kp{grid-template-columns:1fr 1fr}.wk-kp>div:last-child{grid-column:1/-1}.wk-kp b{font-size:20px}
.wk-hm{grid-template-columns:repeat(4,1fr)}.wk-sp{width:80px}}
"""

# Live refresh while the market is shut: one call for every mark price.
JS = r"""
(function(){var C=WK,R=C.rows,TZ='America/New_York';
function cl(v){return v>0.005?'wk-up':v<-0.005?'wk-dn':'wk-fl'}
function f(v){return (v>=0?'+':'')+v.toFixed(2)+'%'}
function px(v){var d=v<1000?2:1;return v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d})}
function bg(v){var a=Math.min(Math.abs(v)/4,1)*.55+.08,u=C.zh?'240,74,90':'22,199,132',d=C.zh?'22,199,132':'240,74,90';return 'rgba('+(v>0?u:v<0?d:'100,116,139')+','+a.toFixed(2)+')'}
function set(el,v){if(!el)return;el.textContent=f(v);el.className=el.className.replace(/\s*wk-(up|dn|fl)/g,'')+' '+cl(v)}
function post(b){return fetch('https://api.hyperliquid.xyz/info',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()})}
/* the same window rule as window() in the generator, in New York time */
function ny(ms){var p={};new Intl.DateTimeFormat('en-US',{timeZone:TZ,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(new Date(ms)).forEach(function(x){p[x.type]=x.value});return p}
function at(ds,h,m){var a=ds.split('-'),g=Date.UTC(+a[0],a[1]-1,+a[2],h,m),p=ny(g),w=Date.UTC(+p.year,p.month-1,+p.day,(+p.hour)%24,+p.minute);return g-(w-g)}
function ymd(ms){var p=ny(ms);return p.year+'-'+p.month+'-'+p.day}
function add(ds,n){var a=ds.split('-');return new Date(Date.UTC(+a[0],a[1]-1,+a[2]+n)).toISOString().slice(0,10)}
function dow(ds){var a=ds.split('-');return new Date(Date.UTC(+a[0],a[1]-1,+a[2])).getUTCDay()}
function trading(ds){var w=dow(ds);return w>0&&w<6&&C.hol.indexOf(ds)<0}
function closeAt(ds){return C.early.indexOf(ds)>=0?at(ds,13,0):at(ds,16,0)}
function win(now){var d=ymd(now);for(var i=0;i<14&&!(trading(d)&&closeAt(d)<=now);i++)d=add(d,-1);var n=add(d,1);while(!trading(n))n=add(n,1);return{s:closeAt(d),e:at(n,9,30),sd:d,ed:n}}
var W=win(Date.now()),S0=Date.parse(C.start),WD=C.zh?'日一二三四五六':['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
function lab(ds){return C.zh?'周'+WD[dow(ds)]+'收盘':WD[dow(ds)]+' close'}
function stamp(){var d=new Date(),u=document.getElementById('wk-upd');if(u)u.textContent=C.zh?d.toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false})+' 北京时间':d.toLocaleString('en-US',{timeZone:TZ,month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false})+' ET'}
/* prices every 15 s, 15-minute candles every 5 min; the chart and sparklines are redrawn here */
var IV=900000,SP={},BS={},LV={},NOW=Date.now(),live=NOW<W.e,ts=Object.keys(R);
function ref(t){var r=R[t];return r[3]?r[1]:r[2]}
function ser(t){var m=SP[t]||{},e=Math.min(NOW,W.e),o=Object.keys(m).map(Number).filter(function(x){return x>W.s&&x<=e}).sort(function(a,b){return a-b}).map(function(x){return{x:x,v:(m[x]/ref(t)-1)*100}});if(live&&LV[t])o.push({x:NOW,v:(LV[t]/ref(t)-1)*100});return o}
function load(){var now=Date.now();return Promise.all(ts.map(function(t){var k=SP[t]?Object.keys(SP[t]).map(Number):[],from=k.length?Math.max.apply(0,k)-2*IV:W.s-7200000;
return post({type:'candleSnapshot',req:{coin:C.dex+':'+R[t][0],interval:'15m',startTime:from,endTime:now}}).then(function(c){var m=SP[t]=SP[t]||{};c.forEach(function(q){var e=q.t+IV;if(e>now)return;if(e<=W.s)BS[t]=+q.c;else m[e]=+q.c})}).catch(function(){})}))}
function apply(P){var chg={};ts.forEach(function(t){var r=R[t],m=P[t],b=ref(t);if(!m||!b)return;var c=(m/b-1)*100,last=r[3]?m:r[1]*m/b;chg[t]=c;
document.querySelectorAll('[data-t="'+t+'"]').forEach(function(el){set(el.querySelector('.wk-c'),c);var l=el.querySelector('.wk-l');if(l)l.textContent=px(last);if(el.classList.contains('wk-tile'))el.style.background=bg(c)})});
var m7=C.m7.filter(function(t){return t in chg});if(m7.length)set(document.querySelector('#wk-m7 .wk-c'),m7.reduce(function(s,t){return s+chg[t]},0)/m7.length);
var ks=Object.keys(chg),up=ks.filter(function(t){return chg[t]>0}).length,b=document.querySelector('#wk-br b');if(b&&ks.length)b.innerHTML='<span class="wk-up">'+up+'</span> / <span class="wk-dn">'+(ks.length-up)+'</span>'}
function spk(s){if(s.length<2)return'';var v=s.map(function(p){return p.v}),lo=Math.min.apply(0,v.concat(0)),hi=Math.max.apply(0,v.concat(0)),r=(hi-lo)||1,x1=Math.max(s[s.length-1].x,W.s+IV);function y(a){return(2+(hi-a)/r*26).toFixed(1)}
return'<svg class="wk-sp '+cl(v[v.length-1])+'" viewBox="0 0 120 30" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="120" y1="'+y(0)+'" y2="'+y(0)+'" class="z"/><polyline points="'+s.map(function(p){return(2+(p.x-W.s)/(x1-W.s)*116).toFixed(1)+','+y(p.v)}).join(' ')+'"/></svg>'}
function chart(){var L=[],N=C.zh?['标普500（VOO）','纳指100（QQQ）','七姐妹等权平均']:['S&P 500 (VOO)','Nasdaq-100 (QQQ)','Magnificent 7, equal weight'];
[['VOO',0,'#60a5fa'],['QQQ',1,'#a78bfa']].forEach(function(a){if(R[a[0]]&&ref(a[0])){var s=ser(a[0]);if(s.length>1)L.push([N[a[1]],a[2],s])}});
var ms=C.m7.filter(function(t){return R[t]&&ref(t)}).map(ser).filter(function(s){return s.length>1});
if(ms.length){var n={},sm={};ms.forEach(function(s){s.forEach(function(p){n[p.x]=(n[p.x]||0)+1;sm[p.x]=(sm[p.x]||0)+p.v})});
var av=Object.keys(n).filter(function(x){return n[x]===ms.length}).map(Number).sort(function(a,b){return a-b}).map(function(x){return{x:x,v:sm[x]/ms.length}});if(av.length>1)L.push([N[2],'#f0a050',av])}
if(!L.length)return'';var Wd=980,H=300,ml=52,mt=16,iw=Wd-ml-16,ih=H-mt-34,lo=0,hi=0,x1=W.s+IV;
L.forEach(function(l){l[2].forEach(function(p){lo=Math.min(lo,p.v);hi=Math.max(hi,p.v);x1=Math.max(x1,p.x)})});var pad=Math.max((hi-lo)*.12,.15);lo-=pad;hi+=pad;
function X(t){return(ml+(t-W.s)/(x1-W.s)*iw).toFixed(1)}function Y(v){return(mt+(hi-v)/(hi-lo)*ih).toFixed(1)}
var o=['<svg viewBox="0 0 '+Wd+' '+H+'" role="img" aria-label="'+(C.zh?'暗盘走势':'After-hours moves')+'">'],SS=[.1,.25,.5,1,2,5],st=5;for(var i=0;i<SS.length;i++)if((hi-lo)/SS[i]<=7){st=SS[i];break}
for(var k=Math.ceil(lo/st);k*st<=hi;k++){var v=k*st;o.push('<line x1="'+ml+'" x2="'+(ml+iw)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="rgba(255,255,255,'+(k?.05:.18)+')"/><text x="'+(ml-8)+'" y="'+(+Y(v)+3.5)+'" text-anchor="end" fill="#64748b" font-size="10" font-family="monospace">'+(k?f(v):'+0.00%')+'</text>')}
var ev=x1-W.s<=864e5?3:12;for(var t=Math.ceil(W.s/36e5)*36e5;t<=x1;t+=36e5){var p=ny(t),h=+p.hour%24;if(h%ev||X(t)<ml+18||X(t)>ml+iw-18)continue;var d=dow(ymd(t));
o.push('<line x1="'+X(t)+'" x2="'+X(t)+'" y1="'+mt+'" y2="'+(mt+ih)+'" stroke="rgba(255,255,255,.04)"/><text x="'+X(t)+'" y="'+(H-12)+'" text-anchor="middle" fill="#64748b" font-size="10">'+(C.zh?'周'+WD[d]:WD[d])+' '+('0'+h).slice(-2)+':00</text>')}
L.forEach(function(l){var s=l[2],z=s[s.length-1];o.push('<polyline points="'+s.map(function(p){return X(p.x)+','+Y(p.v)}).join(' ')+'" fill="none" stroke="'+l[1]+'" stroke-width="2" stroke-linejoin="round"/><circle cx="'+X(z.x)+'" cy="'+Y(z.v)+'" r="3.5" fill="'+l[1]+'"/>')});
return'<div class="wk-lg">'+L.map(function(l){var z=l[2][l[2].length-1].v;return'<span><i style="background:'+l[1]+'"></i>'+l[0]+' <b class="'+cl(z)+'">'+f(z)+'</b></span>'}).join('')+'<em>'+(C.zh?'横轴为美东时间':'New York time')+'</em></div>'+o.join('')+'</svg>'}
function draw(){NOW=Date.now();ts.forEach(function(t){var c=document.querySelector('tr[data-t="'+t+'"] .wk-spc');if(c&&ref(t)){var h=spk(ser(t));if(h)c.innerHTML=h}});var g=document.querySelector('#wk-chart .wk-card'),h=chart();if(g&&h)g.innerHTML=h}
function tick(){if(document.hidden)return;if(Date.now()>=W.e){if(live){live=false;load().then(fin)}return}
post({type:'metaAndAssetCtxs',dex:C.dex}).then(function(j){var U=j[0].universe,X=j[1],M={};U.forEach(function(u,i){if(X[i]&&X[i].markPx)M[u.name.split(':')[1]]=+X[i].markPx});
ts.forEach(function(t){if(M[R[t][0]])LV[t]=M[R[t][0]]});apply(LV);draw();stamp()}).catch(function(){})}
function fin(){var P={};ts.forEach(function(t){var m=SP[t]||{},k=Object.keys(m).map(Number).filter(function(x){return x<=W.e});if(k.length)P[t]=m[Math.max.apply(0,k)]});apply(P);draw();
var st=document.getElementById('wk-st');if(st){st.classList.remove('on');st.textContent=C.zh?'已结束':'Finished'}
var nx=closeAt(W.ed)+60000-Date.now();if(nx>0&&nx<864e5)setTimeout(function(){location.reload()},nx)}
load().then(function(){
if(W.s>S0){/* the build predates this window: rebase on Hyperliquid's candle at the close */
var ok=0;ts.forEach(function(t){var r=R[t],b=BS[t];if(b){R[t]=r[3]||!r[2]?[r[0],b,b,1]:[r[0],r[1]*b/r[2],b,0];ok++}else R[t]=[r[0],0,0,1]});
if(!ok){var ch=document.getElementById('wk-chart');if(ch)ch.style.display='none';return}
var L=lab(W.sd),p=ny(W.s);document.getElementById('wk-span').textContent=C.zh?L+'（美东 '+p.month+'-'+p.day+' '+p.hour+':'+p.minute+'）→ 最新':L+' ('+p.month+'-'+p.day+' '+p.hour+':'+p.minute+' ET) → latest';
var st=document.getElementById('wk-st');st.textContent=C.zh?'进行中':'Live';st.classList.add('on');
document.querySelectorAll('.wk-thc').forEach(function(e){e.textContent=L});
ts.forEach(function(t){document.querySelectorAll('[data-t="'+t+'"]').forEach(function(el){var v=el.querySelector('.wk-cv'),k=el.querySelector('.wk-cl');if(R[t][1]){if(v)v.textContent=px(R[t][1]);if(k)k.textContent=(C.zh?'收盘 ':'close ')+px(R[t][1])}})})}
if(!live){fin();return}
tick();setInterval(tick,15000);setInterval(function(){if(!document.hidden)load().then(draw)},300000);
document.addEventListener('visibilitychange',function(){if(!document.hidden)tick()})})})();
"""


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
