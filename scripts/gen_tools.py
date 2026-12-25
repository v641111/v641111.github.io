"""The four calculators under /calculator/ and /zh/calculator/.

    python scripts/gen_tools.py                       # fetch data, write 10 pages
    TOOLS_CACHE=tools.pkl python scripts/gen_tools.py # reuse / save a local download

Data (tools_data.py): real monthly total returns for eight assets, US CPI,
World Bank PPP and exchange rates. Layout (tools_html*.py), styles and the
shared chart code (tools_ui.py), page scripts (tools_js_*.py).
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_tools"]
import gen_home as gh  # noqa: E402
import tools_data as td  # noqa: E402
import tools_ui as ui  # noqa: E402
import zx_ui  # noqa: E402
import tools_js_a as ja  # noqa: E402
import tools_js_b as jb  # noqa: E402
from tools_html import T, compound_body, portfolio_body  # noqa: E402
from tools_html2 import fire_body, col_body  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc

PRESETS = [
    ("全仓标普500", "All S&P 500", {"spx": 100}),
    ("经典股债 60/40", "Classic 60/40", {"spx": 60, "bond": 40}),
    ("三基金", "Three-fund", {"spx": 50, "intl": 30, "bond": 20}),
    ("全天候（简化）", "All-weather (simple)", {"spx": 30, "bond": 55, "gold": 15}),
    ("永久组合", "Permanent portfolio", {"spx": 25, "bond": 25, "gold": 25, "cash": 25}),
    ("科技成长", "Tech growth", {"ndx": 70, "bond": 30}),
    ("中美港均衡", "US · China · HK", {"spx": 40, "csi": 20, "hsi": 20, "bond": 20}),
]
QUICK = ["CHN", "HKG", "MAC", "USA", "JPN", "KOR", "SGP", "MYS", "THA", "GBR", "DEU", "FRA", "CHE", "AUS", "NZL", "CAN", "ARE"]

TOOLS = [  # file, zh, en, zh lede, en lede
    ("compound.html", "复利计算器", "Compound interest",
     "本金、每月追加、收益率、年限，任意给三个就能反推第四个。看清楚多少是你投进去的，多少是复利赚的，以及扣掉通胀后还剩多少购买力。",
     "Give any three of starting amount, monthly additions, return and years, and it solves for the fourth: how much is your money, how much is compounding, and what it is worth after inflation."),
    ("portfolio.html", "投资组合回测", "Portfolio backtest",
     "用 8 类资产的真实月度总回报，回测你的配置：标普500、纳指100、国际股票、恒指、沪深300、美债、黄金、现金。看收益、回撤、最差年份，以及任意时点买入持有 N 年的结果。",
     "Backtest a mix of eight assets on real monthly total returns: S&P 500, Nasdaq-100, international stocks, Hang Seng, CSI 300, US bonds, gold and cash. Returns, drawdowns, the worst years, and what holding N years from any month did."),
    ("fire.html", "FIRE 计算器", "FIRE calculator",
     "算出财务自由需要多少钱、几岁能达到，再用美股美债的真实历史收益模拟 1000 次退休，看这笔钱能不能撑到你规划的年龄。",
     "Work out your FIRE number and the age you reach it, then run 1,000 retirements on real US stock and bond history to see whether the money lasts."),
    ("cost-of-living.html", "生活成本比较", "Cost of living",
     "同样的生活水平，换一个国家或地区要花多少钱。用世界银行的购买力平价数据，覆盖 70 个国家和地区。",
     "What the same standard of living costs in another country, from World Bank purchasing-power parity data for 70 countries and territories."),
]

# pages built by their own generators but listed with the calculators
EXTRA = [("fire-cities/", "FIRE 城市榜", "FIRE city ranking",
          "提前退休去哪儿住：10 个城市按房租、吃饭、交通、税、空气、气候、医疗、治安打分，满分 100，转动地球看排名。",
          "Where to retire early: ten cities scored out of 100 on rent, food, transport, tax, air, climate, health care and safety, on a spinning globe."),
         ("options/", "期权教学", "Options strategies",
          "18 种期权策略：盈亏图、适合什么行情和阶段、优缺点。",
          "18 option strategies: payoff charts, the view and level each suits, pros and cons."),
         ("freedom.html", "财富自由计算器", "Money runway",
          "有多少钱、每年花多少，一张表看可以用多少年。",
          "What you have against what you spend a year, in one table: how many years the money lasts.")]


def ym(p):
    return f"{p.year}-{p.month:02d}"


def payload(d):
    r = {k: [ym(s.index[0]), [round(float(x) * 100, 3) for x in s.values]] for k, s in d["rets"].items()}
    r["cpi"] = [ym(d["cpi"].index[0]), [round(float(x) * 100, 4) for x in d["cpi"].values]]
    return r


def meta(zh, d):
    last = max(s.index[-1] for s in d["rets"].values())
    yr = max(c["year"] for c in d["countries"])
    return dict(last=ym(last), cpi=ym(d["cpi"].index[-1]), ppp_year=yr, n=len(d["countries"]))


def tnav(cur, zh, p):
    a = [f'<a href="{p}/calculator/" class="{"on" if cur == "index.html" else ""}">{T(zh, "全部工具", "All tools")}</a>']
    for f, z, e, *_ in TOOLS + EXTRA:
        a.append(f'<a href="{p}/calculator/{f}" class="{"on" if f == cur else ""}">{z if zh else e}</a>')
    a.append(f'<a href="{p}/cards/" class="">{T(zh, "信用卡", "Credit cards")}</a>')
    return '<nav class="tnav">' + "".join(a) + "</nav>"


def header(zh, p, title, lede, metaline, crumb=True):
    bc = f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> '
    bc += (f'<a href="{p}/calculator/">{T(zh, "工具", "Tools")}</a> <span>/</span> <span style="color:var(--t)">{esc(title)}</span>'
           if crumb else f'<span style="color:var(--t)">{T(zh, "工具", "Tools")}</span>')
    return (f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div><h1>{esc(title)}</h1>'
            f'<p>{esc(lede)}</p><div class="meta">{metaline}</div></header>')


def disc(zh):
    return ('<p class="tdisc">' + T(zh, "本页计算只用于学习和规划参考，不构成投资建议。历史收益不代表未来，实际结果会受税费、汇率和个人情况影响。",
                                     "For learning and planning only, not investment advice. Past returns do not predict future ones; tax, fees, currency and your own situation will change the outcome.") + "</p>")


def shell(lang, title, desc, path):
    h = gh.shell(lang, title, desc[:155], path, "/calculator/")
    return h.replace("</head>", f"<style>{ui.CSS}</style></head>") + '<div class="hx zt">'


def finish(h, lang, path, name, desc, script, data=None):
    h += disc(lang == "zh") + "</div>"
    ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": name, "description": desc,
          "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "url": "https://zxcapitalgroup.com" + path,
          "offers": {"@type": "Offer", "price": "0"}, "creator": {"@type": "Organization", "name": "ZX Capital"}}
    h = gh.close(h, lang, ld)
    js = ("<script>window.TD=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";</script>" if data else "")
    js += f"<script>{ui.JS}</script><script>{script}</script>"
    return h.replace("</body>", js + "</body>")


def tool_page(lang, d, R, i):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    f, tz, te, lz, le = TOOLS[i]
    title, lede = (tz, lz) if zh else (te, le)
    path = f"{p}/calculator/{f}"
    m = meta(zh, d)
    data, script = None, None
    if f == "compound.html":
        form, out, nt = compound_body(zh)
        ml = T(zh, "纯公式计算，输入会自动保存在网址里，复制链接就能分享这组参数", "Pure arithmetic; your inputs are kept in the address, so the link shares them")
        script = ja.COMPOUND
    elif f == "portfolio.html":
        assets = [dict(k=k, zh=s_zh, en=s_en, w={"spx": 60, "bond": 40}.get(k, 0)) for k, _, _, _, s_zh, s_en, *_ in td.ASSETS]
        form, out, nt = portfolio_body(zh, assets)
        src = "；".join(f"{a[4]}：{a[6]}" for a in td.ASSETS) if zh else "; ".join(f"{a[5]}: {a[7]}" for a in td.ASSETS)
        nt = nt.replace("</section>", f'<div style="grid-column:1/-1"><b>{T(zh, "各资产的数据", "Series used")}</b>{esc(src)}</div></section>')
        ml = T(zh, f"<b>数据截至 {m['last']}</b> · Yahoo Finance 月度总回报 · 美国 CPI 来自 FRED（至 {m['cpi']}）",
               f"<b>Data to {m['last']}</b> · Yahoo Finance monthly total returns · US CPI from FRED (to {m['cpi']})")
        data = dict(r=R, assets=[dict(k=k, zh=a_zh, en=a_en) for k, _, a_zh, a_en, *_ in td.ASSETS],
                    presets=[dict(zh=a, en=b, w=w) for a, b, w in PRESETS])
        script = ja.PORTFOLIO
    elif f == "fire.html":
        form, out, nt = fire_body(zh)
        ml = T(zh, f"<b>历史收益截至 {m['cpi']}</b> · 标普500全收益 + 美国债券基金 VBMFX · 扣美国 CPI",
               f"<b>History to {m['cpi']}</b> · S&amp;P 500 total return + VBMFX bonds · less US CPI")
        data = dict(r={k: R[k] for k in ("spx", "bond", "cpi")})
        script = jb.FIRE
    else:
        form, out, nt = col_body(zh, m)
        ml = T(zh, f"<b>世界银行 {m['ppp_year']} 年数据</b> · 居民消费购买力平价 + 年均汇率 · {m['n']} 个国家和地区",
               f"<b>World Bank {m['ppp_year']} data</b> · household-consumption PPP + average exchange rate · {m['n']} countries and territories")
        data = dict(c=d["countries"], quick=QUICK)
        script = jb.COL
    h = shell(lang, f"{title} | ZX Capital", lede, path)
    h += header(zh, p, title, lede, ml) + tnav(f, zh, p)
    h += f'<div class="tlx"><aside class="tlin">{form}</aside><div class="tlout">{out}</div></div>{nt}'
    g.page(path.lstrip("/"), zx_ui.reskin(finish(h, lang, path, title, lede, script, data), lang, path, path.replace("/zh/", "/"), css=("tools.css",), js=("tools.js", "pshare.js")))
    return path


def spark(kind, d):
    W, H = 300, 64
    if kind == "compound":
        ys = [(1.07 ** t - 1) for t in range(31)]
        inv = [t / 30 * 0.6 for t in range(31)]
    elif kind == "portfolio":
        s, b = d["rets"]["spx"], d["rets"]["bond"]
        idx = s.index.intersection(b.index)
        v, ys = 1.0, []
        for i, k in enumerate(idx):
            v *= 1 + 0.6 * s[k] + 0.4 * b[k]
            if i % 3 == 0:
                ys.append(math.log(v))
        inv = None
    elif kind == "fire":
        ys = [1.06 ** t - 1 for t in range(22)] + [(1.06 ** 21 - 1) * (1 + 0.02 * math.sin(t / 2)) for t in range(12)]
        inv = None
    else:
        lv = sorted((c["level"] for c in d["countries"]), reverse=True)[::3]
        bw = W / len(lv)
        mx = max(lv)
        r = "".join(f'<rect x="{i * bw + 1:.1f}" y="{H - v / mx * (H - 4):.1f}" width="{bw - 2:.1f}" height="{v / mx * (H - 4):.1f}" rx="1.5" '
                    f'fill="{"#00dc82" if i == 0 else "#334155"}"/>' for i, v in enumerate(lv))
        return f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none">{r}</svg>'
    lo, hi = min(ys), max(ys)
    pts = [(i / (len(ys) - 1) * W, H - 3 - (y - lo) / (hi - lo or 1) * (H - 8)) for i, y in enumerate(ys)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"0,{H} " + line + f" {W},{H}"
    extra = ""
    if inv:
        ip = " ".join(f"{i / 30 * W:.1f},{H - 3 - (v - lo) / (hi - lo) * (H - 8):.1f}" for i, v in enumerate(inv))
        extra = f'<polyline points="{ip}" fill="none" stroke="#60a5fa" stroke-width="1.5" stroke-dasharray="4 3"/>'
    return (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none"><polygon points="{area}" fill="rgba(0,220,130,.12)"/>'
            f'<polyline points="{line}" fill="none" stroke="#00dc82" stroke-width="2"/>{extra}</svg>')


ICONS = {
    "compound": '<path d="M3 17l5-5 4 3 8-9M14 6h6v6"/>',
    "portfolio": '<path d="M12 3v9l7 4"/><circle cx="12" cy="12" r="9"/>',
    "fire": '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-5 1-9z"/>',
    "col": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "free": '<path d="M4 4h16v16H4zM4 9.3h16M4 14.6h16M9.3 4v16M14.6 4v16"/>',
    "opt": '<path d="M3 16h6l6-9h6M3 20h18"/>',
}


def freedom_card(zh, p):
    """Card for the savings-against-spending table (built by gen_freedom.py): the table in miniature."""
    f, tz, te, lz, le = EXTRA[2]
    from gen_freedom import years
    cells = ""
    for k, w in enumerate((1, 2, 3, 5, 10, 20)):
        for j, s in enumerate((5, 8, 10, 15, 20, 30, 40, 50, 65, 80, 100, 150)):
            n = years(w * 100, s)
            c = "#7cd6f0" if n is None else "#a684e6"
            cells += f'<rect x="{j * 25 + 1}" y="{k * 10.6 + .5:.1f}" width="23" height="9" rx="1.5" fill="{c}" fill-opacity="{1 if n is None else .16 + .8 * min(n, 60) / 60:.2f}"/>'
    items = (["10 档资产对 8 档花费，直接查能用几年", "收益率和花费涨幅自己调", "想花不完要准备多少钱"] if zh else
             ["Ten savings levels against eight spending levels", "Set your own return and inflation", "What it takes to never run out"])
    return (f'<a class="hc" href="{p}/calculator/{f}"><div class="ic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS["free"]}</svg></div>'
            f'<h3>{tz if zh else te}</h3><p>{esc(lz if zh else le)}</p><ul>' + "".join(f"<li>{esc(x)}</li>" for x in items)
            + f'</ul><div class="spark"><svg viewBox="0 0 300 64" preserveAspectRatio="none">{cells}</svg></div>'
            f'<div class="hsrc"><span>{T(zh, "按你填的假设计算", "On the assumptions you set")}</span><b>{T(zh, "新", "New")} →</b></div></a>')


def options_card(zh, p):
    """Card for the options guide (built by gen_options_edu.py): three payoff shapes."""
    f, tz, te, lz, le = EXTRA[1]
    W, H = 300, 64
    shapes = [[(0, 52), (50, 52), (100, 8)], [(100, 52), (130, 52), (150, 14), (170, 14), (200, 52)],
              [(200, 46), (225, 20), (275, 20), (300, 46)]]
    lines = "".join(f'<polyline points="{" ".join(f"{x},{y}" for x, y in s)}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>'
                    for s, c in zip(shapes, ("#00dc82", "#60a5fa", "#f0a050")))
    items = (["买入、备兑、价差、跨式、铁鹰、日历等 18 种", "每种都有盈亏图，鼠标看任意价位的盈亏", "适合的行情和阶段、优缺点、盈利概率"] if zh else
             ["Calls, covered calls, spreads, straddles, condors, calendars", "A payoff chart for each, hover any price", "When to use it, level, pros, cons, chance of profit"])
    return (f'<a class="hc" href="{p}/calculator/{f}"><div class="ic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS["opt"]}</svg></div>'
            f'<h3>{tz if zh else te}</h3><p>{esc(lz if zh else le)}</p><ul>' + "".join(f"<li>{esc(x)}</li>" for x in items)
            + f'</ul><div class="spark"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none"><line x1="0" x2="{W}" y1="40" y2="40" stroke="#334155"/>{lines}</svg></div>'
            f'<div class="hsrc"><span>{T(zh, "Black-Scholes 示例计算", "Black-Scholes worked examples")}</span><b>{T(zh, "新", "New")} →</b></div></a>')


def credit_cards_card(zh, p):
    """Card for the US credit card section (built by the separate 美卡推荐 project)."""
    seg = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="12" rx="2" fill="{c}"/>' for x, y, w, c in
                  ((0, 6, 44, "#7cd6f0"), (46, 6, 170, "#a684e6"), (218, 6, 76, "#f2b56b"), (0, 26, 14, "#7cd6f0"), (16, 26, 122, "#a684e6"), (140, 26, 28, "#f2b56b"),
                   (0, 46, 104, "#a684e6"), (106, 46, 10, "#f2b56b")))
    items = (["按你每月刷多少重新排名，拿不到奖励的卡沉底", "开卡奖励、报销、年费分开算", "另有银行账户、里程转点、酒店点数和新手指南"] if zh else
             ["Re-ranked by what you spend each month", "Bonus, credits and annual fee shown apart", "Also bank accounts, miles, hotel points and a starter guide"])
    return (f'<a class="hc" href="{p}/cards/"><div class="ic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 10h18M7 15h4"/></svg></div>'
            f'<h3>{T(zh, "美国信用卡", "US credit cards")}</h3><p>{T(zh, "一张卡第一年到底值多少钱：48 张卡用同一个公式排行。", "What the first year of a card is really worth: 48 cards ranked by one formula.")}</p><ul>'
            + "".join(f"<li>{esc(x)}</li>" for x in items)
            + f'</ul><div class="spark"><svg viewBox="0 0 300 64" preserveAspectRatio="none">{seg}</svg></div>'
            f'<div class="hsrc"><span>{T(zh, "发卡行官网核对", "Checked on issuer sites")}</span><b>{T(zh, "新", "New")} →</b></div></a>')


def fire_cities_card(zh, p):
    """Card for the FIRE city ranking (built by gen_fire_cities.py); the bars
    are that page's current scores, read from its own data."""
    f, tz, te, lz, le = EXTRA[0]
    try:
        import gen_fire_cities as fc
        C = json.load(open(os.path.join(ROOT, "content", "fire_cities.json"), encoding="utf-8"))
        E = json.load(open(os.path.join(ROOT, "data", "fire_cities_env.json"), encoding="utf-8"))
        sc = sorted((sum(fc.score(c, E["cities"][c["id"]], C["fx"])[0][k] * w for k, _, _, w, _ in fc.DIMS), c["zh"] if zh else c["en"])
                    for c in C["cities"])[::-1]
    except Exception:
        sc = []
    W, H = 300, 64
    bw = W / max(1, len(sc))
    bars = "".join(f'<rect x="{i * bw + 2:.1f}" y="{H - v / 100 * (H - 4):.1f}" width="{bw - 4:.1f}" height="{v / 100 * (H - 4):.1f}" rx="2" '
                   f'fill="{"#00dc82" if i == 0 else "#334155"}"><title>{esc(n)} {v:.1f}</title></rect>' for i, (v, n) in enumerate(sc))
    top = T(zh, f"当前第一：{sc[0][1]} {sc[0][0]:.1f} 分", f"Now first: {sc[0][1]}, {sc[0][0]:.1f}") if sc else ""
    items = (["10 个城市，满分 100，转动地球找城市", "房租、餐饮、交通、水电、税、空气、气候、医疗、治安", "四套权重一键切换，每项给出原始数字与来源"] if zh else
             ["Ten cities scored out of 100 on a spinning globe", "Rent, food, transport, utilities, tax, air, climate, health, safety", "Four weightings, raw numbers and sources for every item"])
    return (f'<a class="hc" href="{p}/calculator/{f}"><div class="ic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS["col"]}<path d="M17 4l2 2-2 2"/></svg></div>'
            f'<h3>{tz if zh else te}</h3><p>{esc((lz if zh else le).split("：")[0].split(": ")[0])}{T(zh, "？", "?")}</p><ul>'
            + "".join(f"<li>{esc(x)}</li>" for x in items)
            + f'</ul><div class="spark"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none">{bars}</svg></div>'
            f'<div class="hsrc"><span>{esc(top)}</span><b>{T(zh, "新", "New")} →</b></div></a>')


def hub(lang, d):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/calculator/"
    m = meta(zh, d)
    title = T(zh, "投资工具", "Investment tools")
    lede = T(zh, "四个计算器、一份城市榜和一套期权教学：钱放着能长成多少，一个配置在真实历史里表现怎样，多少钱可以不再上班，换个地方生活要花多少，提前退休后住哪儿最划算，各种期权策略怎么赚、怎么亏。所有结果都写明数据来源和截止日期。",
             "Four calculators, a city ranking and an options guide: what money grows into, how a mix did in real history, how much you need to stop working, what living elsewhere costs, where an early retirement goes furthest, and how each option strategy wins and loses. Every result names its data and date.")
    ml = T(zh, f"<b>行情数据截至 {m['last']}</b> · 世界银行 {m['ppp_year']} 年购买力平价 · 全部免费，无需注册",
           f"<b>Market data to {m['last']}</b> · World Bank {m['ppp_year']} PPP · free, no sign-up")
    cards = [
        ("compound", ["本金、月供、收益率、年限，给三个反推第四个", "投入和复利收益分开画，扣通胀后的购买力", "收益率 × 年限对照表、逐年明细"],
         ["Solve for years, monthly saving or return", "Your money and growth drawn apart, plus real value", "Return × years grid, year-by-year table"],
         T(zh, "纯公式", "Formula"), T(zh, "参数可通过链接分享", "Inputs shareable by link")),
        ("portfolio", ["7 种常见配置一键套用，也可自由调 8 类资产", "资产曲线、回撤、逐年收益、持有 N 年分布", "再平衡、定投、扣通胀三个开关"],
         ["Seven preset mixes or set eight weights yourself", "Balance, drawdown, yearly returns, N-year spreads", "Rebalancing, monthly additions, after inflation"],
         T(zh, "真实数据", "Real data"), T(zh, f"8 类资产月度总回报，至 {m['last']}", f"8 assets' monthly total returns to {m['last']}")),
        ("fire", ["FIRE 目标、达成年龄、Coast FIRE", "真实历史重抽样 1000 次，看钱能不能撑到老", "提取率 3%–5% 与储蓄率 10%–70% 对照"],
         ["FIRE number, age reached, Coast FIRE", "1,000 retirements on real history: does it last?", "Withdrawal 3–5% and savings 10–70% tables"],
         T(zh, "真实数据", "Real data"), T(zh, "标普500 + 美债，扣美国 CPI", "S&P 500 + US bonds, less US CPI")),
        ("col", [f"{m['n']} 个国家和地区，物价水平排名", "同样生活水平要花多少，按汇率折合多少", "一张表看清主要城市所在国的差距"],
         [f"{m['n']} countries and territories ranked by price level", "What the same life costs, and at the exchange rate", "One table across the main destinations"],
         T(zh, "官方数据", "Official data"), T(zh, f"世界银行 ICP {m['ppp_year']}", f"World Bank ICP {m['ppp_year']}")),
    ]
    h = shell(lang, T(zh, "投资工具：复利、组合回测、FIRE、生活成本、FIRE 城市榜、期权教学 | ZX Capital", "Investment tools: compounding, backtests, FIRE, cost of living, FIRE cities, options guide | ZX Capital"), lede, path)
    h += header(zh, p, title, lede, ml, crumb=False) + tnav("index.html", zh, p) + '<div class="hubg">'
    for (f, tz, te, lz, le), (k, bz, be, tag, src) in zip(TOOLS, cards):
        sub = (lz if zh else le).split("。")[0].split(". ")[0].rstrip(".") + T(zh, "。", ".")
        h += (f'<a class="hc" href="{p}/calculator/{f}"><div class="ic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
              f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[k]}</svg></div>'
              f'<h3>{tz if zh else te}</h3><p>{esc(sub)}</p><ul>' + "".join(f"<li>{esc(x)}</li>" for x in (bz if zh else be))
              + f'</ul><div class="spark">{spark(k, d)}</div><div class="hsrc"><span>{src}</span><b>{tag} →</b></div></a>')
    h += freedom_card(zh, p) + options_card(zh, p) + fire_cities_card(zh, p) + credit_cards_card(zh, p)
    h += "</div>"
    g.page(path.lstrip("/") + "index.html", zx_ui.reskin(finish(h, lang, path, title, lede, "", None), lang, path, path.replace("/zh/", "/"), css=("tools.css",), js=("tools.js", "pshare.js")))
    return path


def main():
    g.OUT = ROOT
    d = td.load()
    if len(d["countries"]) < 40 or len(d["rets"]["spx"]) < 400:
        sys.exit("data looks incomplete; keeping the old pages")
    R = payload(d)
    made = []
    for lang in ("zh", "en"):
        made.append(hub(lang, d))
        for i in range(len(TOOLS)):
            made.append(tool_page(lang, d, R, i))
    print("wrote", len(made), "pages:", ", ".join(made))


if __name__ == "__main__":
    main()
