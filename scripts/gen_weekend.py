"""Weekend trading in US stocks: /us/weekend/ and /zh/us/weekend/.

    python scripts/gen_weekend.py

The US market is shut from Friday 16:00 to Monday 09:30 New York time, but
the stock perpetuals on Hyperliquid (the trade.xyz deployer, dex "xyz") trade
around the clock. This page shows each watched stock's move from Friday's
official close to the latest Hyperliquid price.

- Friday close: Yahoo daily bars (the official close).
- Latest: Hyperliquid mark price while the weekend is running; once Monday's
  open has passed, the last 30-minute close before the open, so the page then
  reads as "last weekend's result" until the next Friday close.
- A stock whose perp tracks the share 1:1 is compared directly with the
  close. Anything else (an index perp standing in for an ETF, a perp on a
  different share basis) uses the perp's own move since Friday 16:00 applied
  to the share's close.

Data goes to data/weekend.json; the page also refreshes prices in the
browser straight from the Hyperliquid API (CORS is open) every minute while
the weekend is live.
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
_argv, sys.argv = sys.argv, ["gen_weekend"]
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
    """(start, end): the last close before the weekend and the next open after it.
    The current weekend starts at the most recent Friday close; until Monday's
    open it is live, after that the page shows it as finished."""
    ny = now.astimezone(NY)
    fri = ny.date() - dt.timedelta(days=(ny.weekday() - 4) % 7)
    if fri == ny.date() and ny < close_at(fri):
        fri -= dt.timedelta(days=7)
    last = fri
    while not trading(last):  # Good Friday and other Friday holidays
        last -= dt.timedelta(days=1)
    start = close_at(last)
    mon = fri + dt.timedelta(days=3)
    while not trading(mon):
        mon += dt.timedelta(days=1)
    end = dt.datetime(mon.year, mon.month, mon.day, 9, 30, tzinfo=NY)
    return start, end


def candles(coin, t0, t1):
    c = post({"type": "candleSnapshot", "req": {"coin": f"{DEX}:{coin}", "interval": "30m",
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
        before = [c for ts, c in cs if ts + 1800 <= s0]
        after = [(ts, c) for ts, c in cs if ts + 1800 > s0 and ts + 1800 <= int(stop.timestamp()) + 1799]
        if not before:
            log("no base candle", coin)
            continue
        base = before[-1]
        if live:
            last = mark[coin]
        else:
            done = [c for ts, c in cs if ts + 1800 <= int(end.timestamp())]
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
    """VOO, QQQ and the Magnificent 7 average through the weekend."""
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
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{T(zh, "周末走势", "Weekend moves")}">']
    step = [0.1, 0.25, 0.5, 1, 2, 5][next((i for i, s in enumerate([0.1, 0.25, 0.5, 1, 2, 5]) if (hi - lo) / s <= 7), 5)]
    v = (lo // step) * step
    while v <= hi:
        if v >= lo:
            out.append(f'<line x1="{ml}" x2="{ml + iw}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{"rgba(255,255,255,.18)" if abs(v) < 1e-9 else "rgba(255,255,255,.05)"}"/>'
                       f'<text x="{ml - 8}" y="{y(v) + 3.5:.1f}" text-anchor="end" fill="#64748b" font-size="10" font-family="monospace">{v:+.2f}%</text>')
        v += step
    seen = set()
    for i, t in enumerate(ts[:n]):
        tt = dt.datetime.fromtimestamp(t + 1800, NY)
        lab = tt.strftime("%a %H:%M") if not zh else f'{"一二三四五六日"[tt.weekday()]} {tt.strftime("%H:%M")}'
        key = (tt.date(), tt.hour // 12)
        if tt.minute == 0 and tt.hour in (0, 12) and key not in seen:
            seen.add(key)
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
    path = f"{p}/us/weekend/"
    rows = d["rows"]
    by = {r["t"]: r for r in rows}
    sny, eny = d["start_ny"], d["end_ny"]
    upd = dt.datetime.strptime(d["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)
    upd_s = (upd.astimezone(ZoneInfo("Asia/Shanghai")).strftime("%m-%d %H:%M") + " 北京时间") if zh else (upd.astimezone(NY).strftime("%b %d %H:%M") + " ET")
    title = T(zh, "美股周末暗盘", "US stocks weekend trading")
    lede = T(zh, "美股周末休市，Hyperliquid 上的美股永续合约 7×24 小时交易。这里看标普、纳指、七姐妹、存储芯片和热门股从周五收盘到现在的涨跌。",
             "The US market shuts for the weekend, but stock perpetuals on Hyperliquid trade around the clock. Here is how the S&P 500, Nasdaq-100, the Magnificent 7, memory and chip stocks and other popular names have moved since Friday's close.")
    status = (T(zh, "进行中", "Live") if d["live"] else T(zh, "已结束", "Finished"))
    span = T(zh, f"周五收盘（美东 {sny[5:]}）→ {'最新' if d['live'] else '周一开盘前（美东 ' + eny[5:] + '）'}",
             f"Friday close ({sny[5:]} ET) → {'latest' if d['live'] else 'Monday pre-open (' + eny[5:] + ' ET)'}")
    h = gh.shell(lang, T(zh, "美股周末暗盘：七姐妹、纳指、标普周五收盘后最新涨跌（Hyperliquid 24 小时行情）| 珍兴资本",
                         "US stocks weekend trading: Magnificent 7, Nasdaq and S&P moves since Friday's close | ZX Capital"),
                 lede[:155], path, "/us/weekend/")
    h = h.replace("</head>", f"<style>{ui.CSS}{CSS}</style></head>")
    h += f'<div class="hx zt wk {"wk-cn" if zh else "wk-en"}">'
    h += (f'<header class="hub-h"><div class="bc" style="margin:0"><a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> '
          f'<a href="{p}/us/">{T(zh, "美股", "US")}</a> <span>/</span> <span style="color:var(--t)">{title}</span></div>'
          f'<h1>{title}</h1><p>{esc(lede)}</p>'
          f'<div class="meta"><span class="wk-st {"on" if d["live"] else ""}" id="wk-st">{status}</span> <b>{span}</b> · '
          f'{T(zh, "更新于", "Updated")} <span id="wk-upd">{upd_s}</span> · {T(zh, "数据：Hyperliquid（trade.xyz）、Yahoo Finance", "Data: Hyperliquid (trade.xyz), Yahoo Finance")}</div></header>')

    # headline cards
    def card(t, label):
        r = by.get(t)
        if not r:
            return ""
        return (f'<div data-t="{t}"><small>{label}</small><b class="wk-c {cls(r["chg"])}">{pct(r["chg"])}</b>'
                f'<span><em class="wk-l">{px(r["last"])}</em> · {T(zh, "周五", "Fri")} {px(r["close"])}</span></div>')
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

    h += h2(T(zh, "周末走势", "Through the weekend"),
            T(zh, "从周五收盘起，每 30 分钟一个点。", "From Friday's close, one point every 30 minutes."))
    h += f'<div class="wk-card">{main_chart(d, zh)}</div>'

    head = "".join(f"<th>{x}</th>" for x in T(zh, ["代码", "名称", "周五收盘", "最新", "涨跌幅", "周末走势"],
                                                 ["Ticker", "Name", "Fri close", "Latest", "Change", "Weekend"]))
    for key, zn, en in GROUPS:
        rs = [r for r in rows if r["g"] == key]
        if not rs:
            continue
        h += h2(T(zh, zn, en))
        h += f'<div class="ut wk-t"><table><thead><tr>{head}</tr></thead><tbody>'
        for r in sorted(rs, key=lambda r: -r["chg"]):
            link = stock_link(r["t"], p)
            nm = esc(r["zh"] if zh else r["en"])
            h += (f'<tr id="r-{r["t"]}" data-t="{r["t"]}"><td><b>{link}</b></td><td>{nm}</td><td>{px(r["close"])}</td>'
                  f'<td class="wk-l">{px(r["last"])}</td><td><b class="wk-c {cls(r["chg"])}">{pct(r["chg"])}</b></td>'
                  f'<td>{spark_svg(r["spark"])}</td></tr>')
        h += "</tbody></table></div>"

    qas = [(T(zh, "什么是美股周末暗盘？", "What is weekend trading in US stocks?"),
            T(zh, "美股周五 16:00（美东）收盘后到周一 9:30 开盘前不交易，但 Hyperliquid 上的美股永续合约全天候交易，周末的价格反映了市场对周一开盘的预期，所以常被称为周末暗盘。",
              "The US market is closed from 16:00 Friday to 09:30 Monday New York time, but stock perpetuals on Hyperliquid trade all weekend. Their prices show what traders expect for Monday's open.")),
           (T(zh, "涨跌幅是怎么算的？", "How is the change calculated?"),
            T(zh, "从周五正式收盘价算到 Hyperliquid 最新成交参考价（标记价格）。周一开盘后，页面保留开盘前的最后价格，直到下一个周五收盘。",
              "From Friday's official close to the latest Hyperliquid mark price. After Monday's open the page keeps the last pre-open price until the next Friday close.")),
           (T(zh, f"这个周末七姐妹表现怎么样？", "How did the Magnificent 7 do this weekend?"),
            T(zh, f"截至{upd_s}，七姐妹等权平均{pct(avg)}，" + "，".join(f"{by[t]['zh']}{pct(by[t]['chg'])}" for t in M7 if t in by) + "。",
              f"As of {upd_s}, the equal-weight average is {pct(avg)}: " + ", ".join(f"{by[t]['en']} {pct(by[t]['chg'])}" for t in M7 if t in by) + "."))]
    h += seo.faq_html(qas, T(zh, "常见问题", "FAQ"))
    h += '<p class="tdisc">' + T(zh, "周末价格来自链上永续合约，流动性比正股小，周一开盘价可能与之不同。仅供参考，不构成投资建议。",
                                  "Weekend prices come from on-chain perpetuals, which are thinner than the stocks themselves; Monday's open can differ. For reference only, not investment advice.") + "</p></div>"
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美股", "US"), f"{p}/us/"), (title, path)]
    ld = seo.ld({"@type": "Dataset", "name": title, "description": lede, "url": "https://zxcapitalgroup.com" + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    out = gh.close(h, lang, ld)
    cfg = dict(start=d["start"], end=d["end"], dex=d["dex"], zh=zh, m7=M7,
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

# Live refresh while the weekend runs: one call for every mark price.
JS = r"""
(function(){var C=WK,end=Date.parse(C.end),st=Date.parse(C.start);
function cl(v){return v>0.005?'wk-up':v<-0.005?'wk-dn':'wk-fl'}
function f(v){return (v>=0?'+':'')+v.toFixed(2)+'%'}
function px(v){return v<1000?v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}):v.toLocaleString('en-US',{minimumFractionDigits:1,maximumFractionDigits:1})}
function bg(v){var a=Math.min(Math.abs(v)/4,1)*.55+.08,u=C.zh?'240,74,90':'22,199,132',d=C.zh?'22,199,132':'240,74,90';return 'rgba('+(v>0?u:v<0?d:'100,116,139')+','+a.toFixed(2)+')'}
function set(el,v){if(!el)return;el.textContent=f(v);el.className=el.className.replace(/wk-(up|dn|fl)/,'')+' '+cl(v)}
function tick(){if(Date.now()>=end||Date.now()<st)return;
fetch('https://api.hyperliquid.xyz/info',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({type:'metaAndAssetCtxs',dex:C.dex})})
.then(function(r){return r.json()}).then(function(j){var U=j[0].universe,X=j[1],M={},chg={};
U.forEach(function(u,i){if(X[i]&&X[i].markPx)M[u.name.split(':')[1]]=+X[i].markPx});
Object.keys(C.rows).forEach(function(t){var r=C.rows[t],m=M[r[0]];if(!m)return;var c=r[3]?m/r[1]-1:m/r[2]-1,last=r[3]?m:r[1]*(1+c);c*=100;chg[t]=c;
document.querySelectorAll('[data-t="'+t+'"]').forEach(function(el){set(el.querySelector('.wk-c'),c);var l=el.querySelector('.wk-l');if(l)l.textContent=px(last);
if(el.classList.contains('wk-tile'))el.style.background=bg(c)})});
var m7=C.m7.filter(function(t){return t in chg});if(m7.length){var a=m7.reduce(function(s,t){return s+chg[t]},0)/m7.length;set(document.querySelector('#wk-m7 .wk-c'),a)}
var ks=Object.keys(chg),up=ks.filter(function(t){return chg[t]>0}).length,b=document.querySelector('#wk-br b');if(b&&ks.length)b.innerHTML='<span class="wk-up">'+up+'</span> / <span class="wk-dn">'+(ks.length-up)+'</span>';
var d=new Date(),u=document.getElementById('wk-upd');if(u)u.textContent=C.zh?d.toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})+' 北京时间':d.toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false})+' ET';
}).catch(function(){})}
tick();setInterval(tick,60000);})();
"""


def patch_sitemap():
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    for u in ("/us/weekend/", "/zh/us/weekend/"):
        if f"<loc>https://zxcapitalgroup.com{u}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url><loc>https://zxcapitalgroup.com{u}</loc><changefreq>hourly</changefreq><priority>0.8</priority></url>\n</urlset>")
    open(p, "w", encoding="utf-8", newline="\n").write(s)


def main():
    g.OUT = ROOT
    d = collect()
    if len(d["rows"]) < len(ROWS) // 2:
        prev = os.path.join(ROOT, "data", "weekend.json")
        if os.path.exists(prev):
            log("too few rows; keeping the previous page")
            return
    json.dump(d, open(os.path.join(ROOT, "data", "weekend.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("wrote", *[page(lang, d) for lang in ("zh", "en")], f"({len(d['rows'])} rows, {'live' if d['live'] else 'finished'})")
    patch_sitemap()


if __name__ == "__main__":
    main()
