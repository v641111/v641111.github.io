# -*- coding: utf-8 -*-
"""/calculator/: three numbers answered by five tools at once, then every other tool with a small picture of its own data.

Called by gen_tools.py (main), which must run after returns_data.py and visa_data.py: their files are shown here.
The five answers are worked out in assets/zx/toolhub.js with the same rules as each tool's own page.
"""
import datetime
import json
import math
import os
import re

import calc_kit
import seo
import zx_ui

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
esc = calc_kit.esc
VIO, SKY, AMB, BLU, DIM = "#9b72e8", "#7cd6f0", "#f2b56b", "#2b9fc4", "#41457c"
W, H = 240, 72


def _load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def _count(page, pat):
    """A number another page states about itself, so it is not kept twice."""
    try:
        with open(os.path.join(ROOT, page), encoding="utf-8") as f:
            m = re.search(pat, re.search(r'name="description" content="([^"]*)', f.read())[1])
        return m[1] if m else ""
    except (OSError, TypeError):
        return ""


def mix(R, w):
    """The mix since both series exist, back to target every December: what 1 put in at the start is worth each month,
    and what 1 added every month is worth. Same order as run() in portfolio.js."""
    at = {k: int(R[k][0][:4]) * 12 + int(R[k][0][5:]) - 1 for k in w}
    lo, hi = max(at.values()), min(at[k] + len(R[k][1]) for k in w)
    one, add, L, A, top, dd = dict(w), {k: 0.0 for k in w}, [1.0], [0.0], 1.0, 0.0
    for i in range(lo, hi):
        for k in w:
            g = 1 + R[k][1][i - at[k]] / 100
            one[k] *= g
            add[k] = add[k] * g + w[k]
        a, b = sum(one.values()), sum(add.values())
        if i % 12 == 11:
            one, add = {k: a * w[k] for k in w}, {k: b * w[k] for k in w}
        top = max(top, a)
        dd = min(dd, a / top - 1)
        L.append(a)
        A.append(b)
    n = len(L) - 1
    keep = sorted({*range(0, n + 1, 4), n})
    return dict(y=lo // 12, m=lo % 12, n=n, t=keep, L=[round(L[i], 4) for i in keep], A=[round(A[i], 2) for i in keep], dd=round(-dd * 100, 1))


# ---- small pictures, each 240 x 72 ----
def _svg(s):
    return f'<svg viewBox="0 0 {W} {H}" aria-hidden="true">{s}</svg>'


def _r(x, y, w, h, c, rx=1.5, more=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{max(h, .8):.1f}" rx="{rx}" fill="{c}"{more}/>'


def _l(p, c, w=2, more=""):
    return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in p)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{more}/>'


def _bars(v, col, gap=2):
    m, bw = max(v), W / len(v)
    return _svg("".join(_r(i * bw + gap / 2, H - x / m * H, bw - gap, x / m * H, col(i)) for i, x in enumerate(v)))


def pic_returns(rows):
    v = sorted((r["r"]["own"]["ytd"][0] for r in rows if r["r"]["own"].get("ytd")), reverse=True)
    f = lambda x: math.log(1 + x / 100)  # noqa: E731
    hi, lo, bw = max(f(v[0]), 0), min(f(v[-1]), 0), W / len(v)
    z = H * hi / (hi - lo)
    return _svg("".join(_r(i * bw + .6, z - max(f(x), 0) / (hi - lo) * H, bw - 1.2, abs(f(x)) / (hi - lo) * H, "var(--up)" if x > 0 else "var(--dn)", 1) for i, x in enumerate(v)))


def pic_options():
    s = [([(4, 58), (40, 58), (74, 8)], VIO), ([(86, 58), (104, 58), (118, 14), (130, 14), (150, 58)], SKY), ([(162, 62), (182, 22), (218, 22), (238, 62)], AMB)]
    return _svg(f'<line x1="0" x2="{W}" y1="44" y2="44" stroke="{DIM}"/>' + "".join(_l(p, c, 2.5) for p, c in s))


def pic_funds():
    """Lots across six new listings, some filled."""
    fill = (7, 2, 5, 1, 4, 3)
    return _svg("".join(_r(j * 41, H - 10 - i * 10.2, 33, 8, [VIO, SKY][j % 2] if i < n else "#1d2047") for j, n in enumerate(fill) for i in range(7)))


def pic_odds(listed):
    v = [x["hit_rate"] for x in listed if x.get("hit_rate")][:16]
    if len(v) < 5:
        v = [100, 60, 40, 20, 10, 5, 3, 1]
    v = sorted(v, reverse=True)
    return _bars([math.sqrt(x) for x in v], lambda i: SKY if v[i] >= 50 else VIO, 4)


def pic_cashflow():
    """Thirty years of money coming in, by what was being done at the time."""
    v = [40, 41, 42, 43, 44, 46, 47, 48, 50, 51] + [30] * 9 + [34] * 11
    return _bars(v, lambda i: BLU if i < 10 else AMB if i < 19 else VIO, 2)


def pic_cities(sc):
    lo = min(sc) - 12
    return _bars([x - lo for x in sc], lambda i: SKY if i == 0 else VIO, 5)


def pic_afford(hv, mid):
    a, b, n = math.log(8e4), math.log(1.2e6), 34
    c = [0] * n
    for v in hv:
        c[min(n - 1, max(0, int((math.log(v) - a) / (b - a) * n)))] += 1
    return _bars(c, lambda i: SKY if math.exp(a + (i + .5) * (b - a) / n) <= mid else "#4a3f80", 1.4)


def pic_rent():
    """What a year costs: buying gets cheaper the longer one stays, rent creeps up."""
    buy = [(x, 12 + 54 * math.exp(-x / 62)) for x in range(0, 241, 8)]
    rent = [(x, 24 + x * .06) for x in range(0, 241, 8)]
    k = next(i for i in range(len(buy)) if buy[i][1] <= rent[i][1])
    return _svg(_l([(x, 72 - y) for x, y in buy], AMB, 2.5) + _l([(x, 72 - y) for x, y in rent], SKY, 2.5) + f'<circle cx="{buy[k][0]}" cy="{72 - buy[k][1]:.1f}" r="5" fill="#fff"/>')


def pic_compare(hist):
    out, cs = "", (("miami-fl", AMB), ("los-angeles-ca", VIO), ("new-york-ny", SKY), ("dallas-tx", "#d9589a"))
    s = [(hist[k][1][-250:], c) for k, c in cs if k in hist]
    n = min(len(v) for v, _ in s)
    s = [([x / v[-n] for x in v[-n:]], c) for v, c in s]
    hi, lo = max(max(v) for v, _ in s), min(min(v) for v, _ in s)
    for v, c in s:
        out += _l([(i / (n - 1) * (W - 4) + 2, 3 + (hi - x) / (hi - lo) * (H - 6)) for i, x in enumerate(v) if i % 4 == 0 or i == n - 1], c)
    return _svg(out)


def pic_visa(h):
    """Where the cut-off date stood, month by month: it climbs, stalls and falls back."""
    p = [(i, datetime.date.fromisoformat(d).toordinal()) for i, d in h if d[:1].isdigit()][-34:]
    x0, x1, y0, y1 = p[0][0], p[-1][0] + 4, min(b for _, b in p), max(b for _, b in p)
    q, prev = [], None
    for i, d in p + [(x1, p[-1][1])]:
        x, y = (i - x0) / (x1 - x0) * W, 5 + (y1 - d) / (y1 - y0) * (H - 10)
        if prev is not None:
            q.append((x, prev))
        q.append((x, y))
        prev = y
    return _svg(f'<polygon points="0,{H} {" ".join(f"{x:.1f},{y:.1f}" for x, y in q)} {W},{H}" fill="{VIO}" fill-opacity=".25"/>' + _l(q, VIO, 2.5))


def pic_months(v, w):
    """The last months, the newest one lit."""
    v = v[-w:]
    return _bars(v, lambda i: SKY if i == len(v) - 1 else VIO, 5)


def pic_cards():
    return _svg("".join(_r(x, y, w, 16, c, 2) for x, y, w, c in ((0, 4, 34, SKY), (36, 4, 142, VIO), (180, 4, 60, AMB), (0, 28, 14, SKY), (16, 28, 100, VIO), (118, 28, 30, AMB), (0, 52, 84, VIO), (86, 52, 14, AMB))))


def pic_banks():
    return _svg("".join(f'<g transform="rotate({a} 120 150)">' + _r(78, 8, 88, 54, c, 6, ' stroke="#0c0d20" stroke-width="2"') + _r(88, 20, 14, 10, "#f0f1ff", 2, ' fill-opacity=".8"') + "</g>"
                        for a, c in ((-26, BLU), (-9, VIO), (8, "#d9589a"), (25, AMB))))


def pic_cover():
    return _svg(_r(18, 4, 150, 64, "#2a1b57", 4) + _r(30, 20, 70, 11, "#f0f1ff", 2) + _r(30, 38, 46, 7, AMB, 2) + _r(118, 4, 50, 64, VIO, 4) + _r(176, 4, 46, 46, "#2a1b57", 4) + _r(184, 20, 30, 9, "#f0f1ff", 2))


def more(k, countries):
    """The other tools: address, name, one line, picture."""
    T, zh = k.T, k.zh
    out = []

    def add(url, name, line, pic):
        out.append(f'<a class="hb-m" href="{url if url.startswith("/zh/") else k.p + url}">{pic}<b>{esc(name)}</b><span>{esc(line)}</span></a>')

    def safe(fn):
        """One missing data file must not take the whole page down."""
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            print("tools_hub: left out", fn.__name__, repr(e)[:120])

    def returns():
        rows = _load("returns.json")["rows"]
        b = max(rows, key=lambda r: r["r"]["own"].get("ytd", [-999])[0])
        v = b["r"]["own"]["ytd"][0]
        add("/returns/", T("大类资产排行", "Asset ranking"), T(f"今年{b['zh']}领先，{v:+.1f}%", f"{b['en']} leads this year, {v:+.1f}%"), pic_returns(rows))

    def options():
        add("/calculator/options/", T("期权教学", "Options strategies"), T("18 种策略的盈亏图", "Payoff charts for 18 strategies"), pic_options())

    def funds():
        add("/calculator/hk-ipo/", T("打新资金分配", "HK IPO allocation"), T("钱有限，每只新股打几手", "How many lots of each new listing"), pic_funds())

    def odds():
        add("/hk/ipo-odds/", T("新股中签率预测", "HK IPO odds"), T("一手、甲尾、乙头各有多大机会", "Your chance of getting shares"), pic_odds(_load("hkipo.json")["listed"]))

    def cashflow():
        add("/calculator/fire-cashflow.html", T("FIRE 现金流", "FIRE cash flow"), T("像打牌一样排好每一年", "Lay out each year like a hand of cards"), pic_cashflow())

    def cities():
        import gen_fire_cities as fc
        with open(os.path.join(ROOT, "content", "fire_cities.json"), encoding="utf-8") as f:
            C = json.load(f)
        E = _load("fire_cities_env.json")
        sc = sorted(((sum(fc.score(c, E["cities"][c["id"]], C["fx"])[0][d[0]] * d[3] for d in fc.DIMS), c["zh"] if zh else c["en"]) for c in C["cities"]), reverse=True)
        add("/calculator/fire-cities/", T("FIRE 城市榜", "FIRE cities"), T(f"{len(sc)} 个城市，{sc[0][1]} {sc[0][0]:.1f} 分第一", f"{len(sc)} cities, {sc[0][1]} first on {sc[0][0]:.1f}"), pic_cities([s for s, _ in sc]))

    def homes():
        D = _load("re-cities.json")
        i, n = D["k"].index("hv"), len(D["r"])
        hv = sorted(r[i] for r in D["r"] if r[i])
        add("/realestate/afford/", T("我能买哪里", "Where can I buy"), T(f"按收入看美国 {n} 个城市", f"{n} US cities against your income"), pic_afford(hv, hv[len(hv) // 2]))
        add("/realestate/rent-or-buy/", T("买房还是租房", "Rent or buy"), T("住满几年，买才划算", "How long before buying wins"), pic_rent())
        add("/realestate/compare/", T("美国城市对比", "Compare US cities"), T("房价、租金、税，最多比 4 个", "Prices, rents and tax, up to four"), pic_compare(_load("re-hist.json")))

    def visa():
        h = _load("visa.json")["hist"]["FA"]["EB2"]["CN"]
        d = h[-1][1]
        when = T(f"{int(d[:4])} 年 {int(d[5:7])} 月", f"{'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(d[5:7]) - 1]} {d[:4]}") if d[:1].isdigit() else ""
        add("/green-card/", T("绿卡排期", "Green card dates"), T(f"中国大陆 EB-2 排到 {when}", f"China EB-2 is at {when}") if when else T("每月排期和等待时间预估", "Monthly dates and waiting times"), pic_visa(h))

    def work():
        """The two pages beside the green card dates (gen_visa_work.py)."""
        D, H = _load("perm.json"), _load("h1b.json")
        w = D["r"]["a"]["wait"][-1][1]
        add("/green-card/perm.html", T("PERM 申请", "PERM trends"), T(f"每月获批、公司排名，中间等 {w} 天", f"Approvals and companies, {w} days to wait"), pic_months([sum(x) for x in D["t"]["dec"]["a"]["occ"]], 18))
        add("/green-card/h1b.html", T("H-1B 工签", "H-1B trends"), T("每月换雇主、新签和公司排名", "Transfers, new hires and companies"), pic_months([sum(a) + sum(b) for a, b in zip(H["t"]["chg"]["r"]["occ"], H["t"]["chg"]["e"]["occ"])], 18))

    def cards():
        n = _count("cards/index.html", r"(\d+) U\.S\. cards")
        add("/cards/", T("美国信用卡", "US credit cards"), T(f"{n + ' 张卡' if n else ''}按第一年净赚排名", f"{n + ' cards ranked' if n else 'Ranked'} by first-year value"), pic_cards())

    def banks():
        n = _count("zh/hk/bank-cards/index.html", r"(\d+) 家")
        add("/zh/hk/bank-cards/", "香港银行卡", f"{n + ' 家' if n else ''}开户条件、月费和取现", pic_banks())

    def cover():
        add("/zh/wechat-cover/", "公众号封面", "填标题、选配图，直接下载", pic_cover())

    for fn in (returns, cashflow, options, funds, odds, cities, homes, visa, work, cards) + ((banks, cover) if zh else ()):
        safe(fn)
    return out


def page(lang, d, R):
    k = calc_kit.Kit(lang, "")
    T, zh = k.T, k.zh
    by = {c["iso"]: c for c in d["countries"]}
    places = ("CHN", "USA", "HKG", "JPN", "MYS", "THA") if zh else ("USA", "GBR", "JPN", "PRT", "MEX", "THA")
    short = {"CHN": "中国内地", "HKG": "香港"} if zh else {"USA": "the US", "GBR": "the UK"}
    data = dict(mix=mix(R, dict(spx=.6, bond=.4)), pl=[dict(i=i, n=short.get(i, by[i]["zh" if zh else "en"]), y=by[i]["sym"], p=by[i]["ppp"], f=by[i]["fx"], l=by[i]["level"]) for i in places if i in by])
    cy = f'<i class="cy">{T("¥", "$")}</i>'
    P, M, X = (500000, 8000, 100000) if zh else (200000, 3000, 50000)
    names = dict(p=T("我有", "I have"), m=T("每月能存", "I save each month"), x=T("一年要花", "I spend a year"))
    knobs = "".join(k.knob(names[i], k.money(i, names[i], v, cy), i, c) for i, v, c in (("p", P, BLU), ("m", M, BLU), ("x", X, VIO)))

    def tile(i, file, name):
        return (f'<a class="hb-t hb-{i}" id="t_{i}" href="{k.p}/calculator/{file}"><span class="hb-n">{name}</span><span class="hb-q" id="q_{i}"></span>'
                f'<b class="hb-v" id="v_{i}"></b><span class="hb-d" id="d_{i}"></span><svg id="g_{i}" class="pc" aria-hidden="true"></svg></a>')
    title = T("投资工具", "Tools")
    tiles = (tile("c", "compound.html", T("复利计算器", "Compound interest")) + tile("f", "fire.html", T("FIRE 计算器", "FIRE calculator")) + tile("b", "portfolio.html", T("投资组合回测", "Portfolio backtest"))
             + tile("r", "freedom.html", T("财富自由计算器", "Money runway")) + tile("l", "cost-of-living.html", T("生活成本比较", "Cost of living")))
    m = more(k, d["countries"])
    body = (k.head(title, T("改这三个数，五个计算器一起给答案。点开看细节。", "Change three numbers and five calculators answer at once. Click one for the detail."))
            + f'<div class="hb-k">{knobs}</div><div class="hb-g">{tiles}</div>'
            f'<section class="hb-s"><h2>{T("更多工具", "More tools")}</h2><div class="hb-w" style="--n:{4 if len(m) % 4 == 0 else 5}">{"".join(m)}</div>'
            f'<p class="nt">{T("只用于学习和参考，不构成投资建议。", "For learning only, not investment advice.")}</p></section>')
    desc = T("填存款、每月存的钱和一年的花费，同时看复利、FIRE、组合回测、能用几年和生活成本的结果。另有大类资产排行、期权教学、港股打新、买房和绿卡排期工具，全部免费。",
             "Enter savings, monthly saving and spending to see compounding, FIRE, a backtest, how long money lasts and living costs together. More tools inside, all free.")
    list_ = [("compound.html", "复利计算器", "Compound interest calculator"), ("fire.html", "FIRE 计算器", "FIRE calculator"), ("fire-cashflow.html", "FIRE 现金流", "FIRE cash flow planner"), ("portfolio.html", "投资组合回测", "Portfolio backtest"),
             ("freedom.html", "财富自由计算器", "Money runway"), ("cost-of-living.html", "生活成本比较", "Cost of living comparison"), ("fire-cities/", "FIRE 城市榜", "FIRE city ranking"), ("options/", "期权教学", "Options strategies")]
    ld = seo.ld({"@type": "CollectionPage", "name": title, "description": desc, "url": calc_kit.DOMAIN + k.path,
                 "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": T(a, b), "url": f"{calc_kit.DOMAIN}{k.p}/calculator/{f}"} for i, (f, a, b) in enumerate(list_)]}},
                [(T("首页", "Home"), k.p + "/"), (title, k.path)])
    zx_ui.page(lang, T("投资理财计算器：复利、FIRE、组合回测、生活成本 | 珍兴资本", "Free calculators: compound interest, FIRE, portfolio backtest, cost of living | ZX Capital"), desc[:155], k.path,
               f'<main class="cal hb">{body}</main>', "toolhub", data, k.url, ld, extra_js=("calc.js",), css=("calc.css",))
    return k.path
