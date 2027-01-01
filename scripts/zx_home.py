# -*- coding: utf-8 -*-
"""The homepage (/ and /zh/) of the 2026-12 redesign. gen_home.py calls render().

    python scripts/zx_home.py lines     only refresh data/home_lines.json

Everything in the page is a snapshot taken at build time; the browser asks for
live quotes as soon as it opens. The ten overseas indexes have live quotes at
Tencent but no intraday bars, so `lines` saves today's bars from Yahoo (no
CORS there); afterhours.yml runs it every hour.

data/home_lines.json also keeps the last good quote of everything, which is
what a build falls back to when a source fails.
"""
import collections
import datetime as dt
import json
import os
import re
import statistics
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
LINES = os.path.join(ROOT, "data", "home_lines.json")

# key, Tencent quote code, Tencent minute-bar code, market
IDX = [("spx", "usINX", "us.INX", "us"), ("ndx", "usIXIC", "us.IXIC", "us"), ("dji", "usDJI", "us.DJI", "us"),
       ("sh", "sh000001", "sh000001", "cn"), ("sz", "sz399001", "sz399001", "cn"), ("cy", "sz399006", "sz399006", "cn"),
       ("hs300", "sh000300", "sh000300", "cn"), ("hsi", "hkHSI", "hkHSI", "hk")]
MIN = {"us": "UsMinute", "cn": "minute", "hk": "hkMinute"}
# key, Tencent "gz" code (times in Beijing time), Yahoo symbol
GZ = [("syd", "gzS51", "^AXJO"), ("tyo", "gzN225", "^N225"), ("sel", "gzKS11", "^KS11"), ("tpe", "gzTWII", "^TWII"),
      ("sin", "gzFTSTI", "^STI"), ("bom", "gzENSEX", "^BSESN"), ("lon", "gzFTSE", "^FTSE"), ("fra", "gzGDAXI", "^GDAXI"),
      ("par", "gzFCHI", "^FCHI"), ("sao", "gzIBOV", "^BVSP")]


def load(p):
    with open(os.path.join(ROOT, "data", p), encoding="utf-8") as f:
        return json.load(f)


def get(u, ua=None, tries=2):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua} if ua else UA), timeout=15).read()
        except Exception:  # noqa: BLE001
            if i == tries - 1:
                raise


def quotes(only_lines=False):
    """{key: price, previous close, % change} and {key: today's line}, over the last good values."""
    try:
        old = json.load(open(LINES, encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    q, line = dict(old.get("q", {})), dict(old.get("line", {}))

    def tencent():
        raw = get("https://qt.gtimg.cn/q=" + ",".join(x[1] for x in IDX + GZ)).decode("gbk", "replace")
        for k, code, *_ in IDX + GZ:
            m = re.search(rf'v_{code}="([^"]*)"', raw)
            f = m.group(1).split("~") if m else []
            if code.startswith("gz") and len(f) > 5 and float(f[3] or 0):
                q[k] = dict(p=float(f[3]), prev=round(float(f[3]) - float(f[4]), 2), pct=float(f[5]))
            elif len(f) > 32 and float(f[3] or 0):
                q[k] = dict(p=float(f[3]), prev=float(f[4]), pct=float(f[32]))

    def minute(x):
        k, _, mc, mk = x
        a = json.loads(get(f"https://web.ifzq.gtimg.cn/appstock/app/{MIN[mk]}/query?code={mc}"))["data"][mc]["data"]["data"]
        pts = [s.split(" ")[:2] for s in a]
        out = [[int(h[:2]) * 60 + int(h[2:]), float(p)] for i, (h, p) in enumerate(pts) if i % 5 == 0 or i == len(pts) - 1]
        if len(out) > 1:
            line[k] = out

    def yahoo(x):
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{x[2].replace('^', '%5E')}?range=1d&interval=15m"
        c = json.loads(get(u, "Mozilla/5.0"))["chart"]["result"][0]
        out = [[t, round(v, 2)] for t, v in zip(c.get("timestamp", []), c["indicators"]["quote"][0].get("close", [])) if v]
        if out:
            line[x[0]] = out

    def coin(x):
        k, prod = x
        st = json.loads(get(f"https://api.exchange.coinbase.com/products/{prod}/stats"))
        cd = json.loads(get(f"https://api.exchange.coinbase.com/products/{prod}/candles?granularity=900"))[:96][::-1]
        last, op = float(st["last"]), float(st["open"])
        p = float(json.loads(get("https://api.gold-api.com/price/XAU"))["price"]) if k == "gold" else last
        q[k] = dict(p=p, prev=round(op * p / last, 2), pct=round((last / op - 1) * 100, 3))
        line[k] = [[c[0], round(c[4] * p / last, 2)] for c in cd]

    jobs = [("tencent", tencent, ())] + [(x[0], minute, (x,)) for x in IDX] + [(x[0], yahoo, (x,)) for x in GZ] \
        + [(k, coin, ((k, p),)) for k, p in (("btc", "BTC-USD"), ("gold", "PAXG-USD"))]
    if only_lines:   # the hourly job: just the ten overseas lines, and no new file (so no commit) when none moved
        jobs, before = [j for j in jobs if j[1] is yahoo], json.dumps(line)
    bad = []
    with ThreadPoolExecutor(6) as ex:
        for (n, _, _), f in zip(jobs, [ex.submit(fn, *a) for _, fn, a in jobs]):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                bad.append(f"{n} ({str(e)[:50]})")
    if bad:
        print("  home quotes: kept the last values for", ", ".join(bad))
    if only_lines and json.dumps(line) == before:
        print("  no new bars")
        return q, line
    missing = [x[0] for x in IDX + GZ if x[0] not in q] + [k for k in ("btc", "gold") if k not in q]
    if missing:
        raise RuntimeError(f"no quote, now or earlier, for {missing}")
    json.dump(dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), q=q, line=line),
              open(LINES, "w", encoding="utf-8", newline="\n"), separators=(",", ":"))
    return q, line


def static_js():
    """Land dots and the US home-price grid: the same for both languages and monthly at most, so a cached file."""
    grid = collections.defaultdict(list)
    zips = load("re-zip.json")
    for z in zips:
        if z[3] and 24 < z[1] < 50 and -125.5 < z[2] < -66:
            grid[(round(z[1] / .3), round(z[2] / .3))].append(z[3])   # 0.3 degree cells
    hs = dict(dots=[c for d in load("globe_dots.json") for c in (d if isinstance(d, list) else [d])], nzip=len(zips),
              red=load("re-meta.json")["listings"], home=[[a, b, round(statistics.median(v) / 1000)] for (a, b), v in grid.items()])
    with open(os.path.join(ROOT, "assets", "zx", "home-data.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write("var HS=" + json.dumps(hs, separators=(",", ":")) + ";\n")


def page_data():
    """The part shared by both languages; `heat` rows carry both names."""
    from gen_afterhours import HOLIDAYS
    import gen_returns
    q, line = quotes()
    U, AH, CB, IPO = load("us_stocks.json"), load("afterhours.json"), load("cb.json"), load("hkipo_margin.json")
    rows = [r for r in U["rows"] if r.get("mcap") and r.get("chg") is not None]
    pages = os.listdir(os.path.join(ROOT, "stock"))
    link = lambda t: f"/stock/{t}.html" if t + ".html" in pages else f"/stock/{t}/" if t in pages else "/stock/list/"  # noqa: E731
    ah, mc = {r["t"]: r["chg"] for r in AH["rows"]}, {r["t"]: r["mcap"] for r in rows}
    top = sorted((r for r in rows if r["t"] != "GOOG"), key=lambda r: -r["mcap"])[:96]
    heat = [[r["t"], (r["zh"], r["en"]), round(r["mcap"] / 1e9), round(r["chg"], 2), ah.get(r["t"]), link(r["t"])] for r in top]
    seen = {h[0] for h in heat}
    heat += [[r["t"], (r["zh"], r["en"]), round(mc[r["t"]] / 1e9), None, r["chg"], link(r["t"])]
             for r in AH["rows"] if r["t"] in mc and r["t"] not in seen]
    src = open(os.path.join(ROOT, "zh", "industry", "memory", "index.html"), encoding="utf-8").read()
    ix = json.loads(re.search(r"var D=(\{.*?\})</script>", src, re.S).group(1))
    return dict(
        q=q, line=line, heat=heat, updn=[sum(r["chg"] > 0 for r in rows), sum(r["chg"] < 0 for r in rows), len(rows)],
        usd=U["asof"], ahu=AH["updated"], hol=sorted(d.replace("-", "") for d in HOLIDAYS),
        mem=dict(m=ix["months"], v=ix["ix"]["all"], now=ix["ix"].get("all_now") or ix["ix"]["all"][-1],  # none yet just after a month closes
                 d=ix["ix"].get("now_date") or ix["now"]),
        cb=[[b["name"], round(b["price"], 1), round(b["prem"], 1), b["code"]] for b in CB["bonds"] if b.get("price") and b.get("prem") is not None],
        ipo=[[k, v["name"], v["rate"], v["close"], v["phase"]] for k, v in IPO["rows"].items() if v["phase"] != "done" and v["rate"]],
        st=load("strategies.json"), ret=gen_returns.home_rows())


def x_band(zh):
    """The owner's X account. High on the English page; lower on the Chinese one, as the account writes in English."""
    T = lambda a, b: a if zh else b  # noqa: E731
    return (f'''<section class="xb" id="x-band"><img src="/assets/x/band.jpg" alt="" width="1500" height="600" loading="lazy"><div><h2>{T("公开实盘，<br>挑战 100 万美元", "The $1M&nbsp;Challenge,<br>in public")}</h2>
 <p>{T("一个真实账户，在 X 上用英文记录，附截图，亏钱的日子也照发。", "One real account, posted on X with screenshots, losing days included.")}</p>
 <div class="xw"><img src="/assets/x/avatar.jpg" alt="" width="56" height="56" loading="lazy"><span><b>Silicon Valley Quant</b><small>@SiliconValQuant</small></span><a class="xg" data-x="home" href="https://x.com/SiliconValQuant" target="_blank" rel="me noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.24 2.25h3.31l-7.23 8.26 8.5 11.24h-6.66l-5.21-6.82-5.97 6.82H1.67l7.73-8.84L1.25 2.25h6.83l4.71 6.23zm-1.16 17.52h1.83L7.08 4.13H5.12z"/></svg>{T("在 X 上关注", "Follow on X")}</a></div></div></section>''')


def body(zh, g, esc):
    import blog_ui
    import site_menu
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    bk = g.BOOK["zh" if zh else "en"]
    tag, title = T("meigu30", "30years"), T(f"《{bk['title']}》", bk["title"])
    dirs = ""
    names = {g.SECTION_HOME[key]: (zhn, en) for key, en, zhn, _ in g.SECTIONS} | {"/quant/": ("量化", "Quant")}
    for sec in site_menu.menu():
        links = "".join(f'<a href="{u}">{esc(t)}</a>' for u, t in site_menu.links(sec, zh))
        dirs += f'<div><a href="{g.loc(sec, p)}">{T(*names[sec])}</a><span>{links}</span></div>'
    wx = ""
    if zh:
        try:
            arts = load("wechat.json")["articles"][:3]
        except (OSError, ValueError, KeyError):
            arts = []
        if arts:
            wx = ('<section style="padding-top:0"><div class="hd"><div><h2>公众号文章</h2><p class="sub">「珍兴资本」最近写的美股复盘和港股打新分析。</p></div>'
                  f'<a class="go" data-wx="home" href="{g.WECHAT_QR}" target="_blank" rel="noopener">扫码关注</a></div><div class="wx{" one" if len(arts) == 1 else ""}">' + "".join(
                      f'<a data-wxa="{esc(a["id"])}" href="{esc(a["url"])}" target="_blank" rel="noopener">'
                      + (f'<img src="{a["cover"]}" alt="" width="360" height="153" loading="lazy">' if a.get("cover") else "")
                      + f'<small>{a["date"]}</small><b>{esc(a["title"])}</b><span>{esc(a["desc"])}</span></a>' for a in arts) + "</div></section>")
    quote = T("<blockquote>要实现这个目标，就必须把过程和结果分开。在我们这一行，侥幸命中常常赢得掌声。但我想说，坚持正确的过程却依然出错，要难得多。<cite>萨姆·辛基 Sam Hinkie</cite></blockquote>",
              "<blockquote>In order to achieve this goal, you have to separate process from results. In our business, lucky shots are often applauded. "
              "But I would argue that it is much harder to stick to the right process and be wrong.<cite>Sam Hinkie</cite></blockquote>")
    return f"""
<header class="hero">
 <div class="hc">
  <h1 id="h1">{T("全球市场，此刻", "World markets, right now")}</h1>
  <p class="sub">{T("全球主要股指、黄金、比特币和美国房价，放在一处看，交易时段实时刷新。", "Major stock indexes, gold, bitcoin and US home prices in one place, refreshed live while markets trade.")}</p>
  <div class="mk" id="mk"></div>
  <p class="ms" id="ms"></p>
 </div>
 <canvas id="globe" role="img" aria-label="{T("可拖动的地球，明暗分界是此刻真实的昼夜，光柱标出全球 13 个市场的涨跌", "A globe you can drag. Its light and dark sides are the real day and night; beams mark the moves of 13 markets")}"></canvas>
</header>
{blog_ui.home_block() if zh else x_band(False)}
<section id="relay">
 <h2>{T("24 小时，市场在接力", "Somewhere, a market is always open")}</h2>
 <p class="sub">{T("从悉尼开盘到纽约收盘，按开盘先后排列。横轴是北京时间，每条线只画在它交易的时段。蓝线是现在，蓝线右边颜色较淡的是上一轮走势。", "From the Sydney open to the New York close, in order of opening. Times are New York time, and each line is drawn only while that market trades. The blue line is now; the fainter lines to its right are from the session before.")}</p>
 <div class="rl" id="rl"></div>
</section>

<section id="heat">
 <div class="hd"><div><h2>{T("美股热力图", "US stock heat map")}</h2><p class="sub" id="hs"></p></div>
 <div class="sg" id="sg"><button class="on" data-m="0">{T("收盘", "Close")}</button><button data-m="1">{T("暗盘", "After hours")}</button></div></div>
 <div class="tm" id="tm"></div><p class="nt" id="hn"></p>
</section>

<section id="ret">
 <div class="hd"><div><h2>{T("各类资产，谁跑在前面", "Which assets are ahead")}</h2><p class="sub" id="rs"></p></div>
 <div class="ctl" id="rc"><div class="sg" id="rg"><button class="on" data-v="0">{T("今年以来", "This year")}</button><button data-v="1">{T("近三年", "3 years")}</button><button data-v="2">{T("近十年", "10 years")}</button></div></div></div>
 <div class="sky" id="sky"></div><p class="nt"><span id="rn"></span><a class="go" href="{p}/returns/">{T("看全部资产和每年的排名", "See every asset, year by year")}</a></p>
</section>

<section class="ft">
 <article class="pn p1"><div class="tx"><h3>{T("存储芯片价格", "Memory chip prices")}</h3><a class="go" href="{p}/industry/memory/">{T("看 DRAM 与 NAND", "See DRAM and NAND")}</a>
  <p>{T("珍兴资本存储价格指数，2024 年 12 月为 100。", "ZX Capital memory price index, December 2024 = 100.")}</p><div class="big n" id="mb"></div></div><svg id="mm" role="img" aria-label="{T("存储价格指数走势", "Memory price index over time")}"></svg></article>
 <article class="pn p2"><div class="ph"><small>{T("照片：Diego Delso，CC BY-SA 3.0", "Photo: Diego Delso, CC BY-SA 3.0")}</small></div>
  <div class="tx"><h3><a href="{p}/hk/ipo/">{T("港股打新", "Hong Kong IPOs")}</a></h3><p>{T("正在招股的新股，孖展认购倍数。", "Open now, and how many times margin orders cover the public offer.")}</p></div><ul class="ipo" id="ipo"></ul></article>
 <article class="pn p3"><div class="tx"><h3>{T("可转债", "Chinese convertibles")}</h3><a class="go" href="/zh/cb/">{T("筛选全部", "Screener (Chinese)")}</a><p id="cbp"></p></div><svg id="cb" role="img" aria-label="{T("可转债价格与溢价率", "Convertible bonds by price and premium")}"></svg></article>
 <article class="pn p4"><div class="tx"><h3>{T("美国房价", "US home prices")}</h3><a class="go" href="{p}/realestate/map/">{T("打开地图", "Open the map")}</a><p id="hop"></p></div><canvas id="ho" role="img" aria-label="{T("美国各地挂牌价", "Asking prices across the US")}"></canvas>
  <div class="lg n"><span>{T("20 万", "$200k")}</span><i></i><span>{T("100 万美元以上", "$1M and up")}</span></div></article>
</section>

<section id="st" class="light">
 <h2>{T("比年线低得越多，这个月投得越多", "The further below average, the more it buys")}</h2>
 <p class="sub">{T("价格低于 250 日均线就加码定投，高出太多就减半。规则事先写死，每天重算。", "Monthly buying that adds more when the price is under its 250-day average and halves when it is far above. The rule is fixed in advance and recomputed daily.")}</p>
 <div class="sc" id="sc"></div>
 <div class="s3" id="s3"></div>
 <p class="nt" id="sn"></p>
</section>

{x_band(True) if zh else ""}
<section><h2>{T("全部工具", "Every tool")}</h2><div class="dir" id="dir">{dirs}</div></section>
{wx}
<section class="bk"><a data-book="{tag}" href="{bk['url']}" target="_blank" rel="noopener"><img src="/assets/{bk['cover'].rsplit('/', 1)[1]}" alt="{esc(title)}" width="250" height="400" loading="lazy"></a>
 <div><h2>{esc(title)}</h2><p>{T("从 1996 年的科网泡沫到 2026 年的 AI 浪潮，十一篇、三十七章，按时间顺序把美国股市三十年重走一遍。", "From the dot-com bubble of 1996 to the AI boom of 2026, thirty-seven chapters walk through three decades of the US stock market in order.")}</p>
 <a class="bt" data-book="{tag}" href="{bk['url']}" target="_blank" rel="noopener">{T("在 Amazon 阅读", "Read on Amazon")}</a>
 {quote}</div>
</section>
<p class="nt" style="padding:0 var(--pad) 40px">{T("行情来自腾讯财经、Coinbase 和 gold-api.com，可能有延迟。", "Quotes come from Tencent Finance, Coinbase and gold-api.com and may be delayed.")}</p>
"""


_D = None


def render(lang, title, desc, path, ld):
    global _D
    import zx_ui
    from gen_returns import link as gen_returns_link
    if _D is None:
        static_js()
        _D = page_data()
    zh = lang == "zh"
    i, r = 0 if zh else 1, _D["ret"]
    d = dict(_D, heat=[[h[0], h[1][i], *h[2:]] for h in _D["heat"]],
             ret=dict(r, rows=[[x[0], x[1][i], x[2], gen_returns_link(x[3], "/zh" if zh else ""), *x[4:]] for x in r["rows"]]))
    zx_ui.page(lang, title, desc, path, body(zh, zx_ui.g, zx_ui.esc), "home", d, ld=ld, extra_js=("home-data.js", "rank.js"), links=False, css=("rank.css", *(("blog.css",) if zh else ())))


if __name__ == "__main__":
    if sys.argv[1:] != ["lines"]:
        sys.exit(__doc__)
    quotes(only_lines=True)
