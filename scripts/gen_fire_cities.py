"""FIRE city ranking: /calculator/fire-cities/ and /zh/calculator/fire-cities/.

    python scripts/gen_fire_cities.py

Inputs:
  content/fire_cities.json   hand-kept city facts with sources (rent, Numbeo
                             prices and indexes, PM2.5, transit, tax, notes)
  data/fire_cities_env.json  climate from ERA5 (scripts/fetch_fire_cities_env.py)
  data/globe_dots.json       land dots for the globe (Natural Earth 110m land)
  assets/fire-cities/        photos from Wikimedia Commons + credits.json

Every dimension is scored on a fixed scale (not relative to the other
cities), so adding a city never moves the others' scores. The page's script and
styles are assets/zx/fcity.js and fcity.css.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_fire_cities"]
import zx_ui  # noqa: E402
from calc_kit import DOMAIN, Kit, esc  # noqa: E402
sys.argv = _argv
g = zx_ui.g


def T(zh, a, b):
    return a if zh else b


# key, zh, en, default weight, colour: money in violets, surroundings in blues, people in ambers
DIMS = [
    ("rent", "房租", "Rent", 25, "#7a4fd6"),
    ("food", "餐饮", "Food", 10, "#9b72e8"),
    ("transit", "交通", "Transport", 5, "#b08df0"),
    ("util", "水电网", "Utilities", 5, "#c5aaf6"),
    ("tax", "税", "Tax", 5, "#dbcafb"),
    ("air", "空气", "Air", 10, "#2b9fc4"),
    ("climate", "气候", "Climate", 15, "#7cd6f0"),
    ("health", "医疗", "Health care", 15, "#d98f3a"),
    ("safety", "治安", "Safety", 10, "#f2b56b"),
]
PROFILES = [
    ("综合", "Balanced", [d[3] for d in DIMS]),
    ("省钱优先", "Cost first", [35, 15, 5, 5, 10, 5, 10, 10, 5]),
    ("环境优先", "Environment first", [15, 5, 5, 5, 5, 20, 25, 10, 10]),
    ("医疗和治安优先", "Health and safety first", [15, 5, 5, 5, 5, 10, 10, 25, 20]),
]


def lin(v, best, worst):
    """1 at `best` or better, 0 at `worst` or worse, straight line between."""
    f = (v - worst) / (best - worst)
    return max(0.0, min(1.0, f))


def score(c, env, fx):
    n, cl = c["numbeo"], env["climate"]
    r = c["rent"]
    rent_usd = r["amount"] / {"USD": 1, "CNY": fx["USDCNY"], "JPY": fx["USDJPY"]}[r["cur"]]
    food_idx = (n["groceries"] + n["restaurant"]) / 2
    if c["transit"]["kind"] == "metro":
        carfree = 1.0
    else:
        ts = c["transit"]["score"]
        carfree = 1.0 if ts >= 70 else 0.5 if ts >= 50 else 0.0
    util = n["util"] + n["net"]
    extremes = cl["hot_days"] + cl["frost_days"]
    f = {
        "rent": lin(rent_usd, 700, 3200),
        "food": lin(food_idx, 30, 95),
        "transit": 0.6 * carfree + 0.4 * lin(n["pass"], 18, 110),
        "util": lin(util, 60, 400),
        "tax": lin(c["tax"]["rate"], 0, 20),
        "air": lin(c["pm25"]["v"], 5, 35),
        "climate": (10 * lin(cl["comfy_days"], 200, 60) + 5 * lin(extremes, 0, 120)) / 15,
        "health": lin(n["hc"], 80, 50),
        "safety": lin(n["safety"], 85, 35),
    }
    raw = dict(rent_usd=round(rent_usd), food_idx=round(food_idx, 1), carfree=carfree, util=round(util),
               budget=round(rent_usd + 2 * n["single"]))
    return f, raw


def cny_of(zh, c, fx):
    """Chinese page, Chinese city: a dollar amount also gets its yuan value."""
    rate = fx["USDCNY"] if zh and c["rent"]["cur"] == "CNY" else None
    def usd(v, nd=0):
        s = f"${v:,.{nd}f}"
        return s + (f"（¥{v * rate:,.0f}）" if rate else "")
    return rate, usd


# the US cities' own house-price pages
METRO = {"los-angeles": "los-angeles-ca", "seattle": "seattle-wa", "portland": "portland-or", "houston": "houston-tx", "tampa": "tampa-fl", "jersey-city": "new-york-ny"}


def more(zh, c):
    """From a city to its house prices, and to what life there costs against home."""
    p, nm, r = ("/zh" if zh else ""), esc(c["zh"] if zh else c["en"]), c["region_en"]
    a = []
    if c["id"] in METRO:
        a.append(f'<a class="go" href="{p}/realestate/metros/{METRO[c["id"]]}/">' + (T(zh, "纽约都市区房价和租金", "New York metro house prices and rents") if c["id"] == "jersey-city" else T(zh, f"{nm}房价和租金", f"{nm} house prices and rents")) + "</a>")
    here = "JPN" if r == "Japan" else "CHN" if r.endswith("China") else "USA"
    home = "CHN" if zh else "USA"
    if here == home:
        home = "USA" if zh else "GBR"
    a.append(f'<a class="go" href="{p}/calculator/cost-of-living.html?ca={home}&amp;cb={here}">' + T(zh, f"{dict(JPN='日本', CHN='中国', USA='美国')[here]}生活成本比较", f"Compare the cost of living in {dict(JPN='Japan', CHN='China', USA='the US')[here]}") + "</a>")
    return '<p class="lk">' + "".join(a) + "</p>"


def details(zh, c, env, raw, f, src, fx):
    """The nine scores of one city out of ten, each with the figures behind it."""
    n, cl, r = c["numbeo"], env["climate"], c["rent"]
    rate, usd = cny_of(zh, c, fx)
    sym = {"USD": "$", "CNY": "¥", "JPY": "¥"}[r["cur"]]
    if r["basis"] == "zumper":
        rent_t = T(zh, f"两居室中位数 ${r['amount']:,}/月（Zumper，2026 年 12 月）", f"Two-bedroom median ${r['amount']:,}/month (Zumper, Dec 2026)")
    elif r["basis"] == "cric":
        rent_t = T(zh, f"{r['per_m2']} 元/㎡/月 × 90㎡ ≈ ¥{r['amount']:,}/月，约合 ${raw['rent_usd']:,}（中指研究院 2026 年 5 月）",
                   f"¥{r['per_m2']}/m²/month × 90 m² ≈ ¥{r['amount']:,}, about ${raw['rent_usd']:,} (CRIC, May 2026)")
    else:
        rent_t = T(zh, f"23 区 50–70㎡ 公寓平均 ¥{r['amount']:,}/月，约 ${raw['rent_usd']:,}（At Home 2026 年 10 月）",
                   f"23 wards, 50–70 m² flats ¥{r['amount']:,}/month, about ${raw['rent_usd']:,} (At Home, Oct 2026)")
    tr = c["transit"]
    tr_t = (T(zh, f"月票 ${n['pass']:.0f} · Walk Score 公交分 {tr['score']}", f"Pass ${n['pass']:.0f}/month · Walk Score transit {tr['score']}")
            + (T(zh, "（不用买车）", " (car-free)") if raw["carfree"] == 1 else T(zh, "（多数人要开车）", " (most people drive)") if raw["carfree"] == 0 else T(zh, "（部分区域可不开车）", " (car-free in parts)"))
            if tr["kind"] == "ws" else T(zh, f"月票约 {usd(n['pass'])} · {tr['zh']}", f"Pass about ${n['pass']:.0f}/month · {tr['en']}"))
    pm = c["pm25"]
    rows = [
        ("rent", rent_t),
        ("food", T(zh, f"便宜餐馆一顿 {usd(n['meal'], 2)} · 中档餐厅两人三道菜 {usd(n['meal2'])} · 食品杂货指数 {n['groceries']} / 餐馆指数 {n['restaurant']}（纽约 = 100）",
                   f"Inexpensive meal ${n['meal']:.2f} · three courses for two, mid-range ${n['meal2']:.0f} · groceries {n['groceries']} / restaurants {n['restaurant']} (New York = 100)")),
        ("transit", tr_t),
        ("util", T(zh, f"水电暖气 {usd(n['util'])} + 宽带 {usd(n['net'])} = {usd(raw['util'])}/月（85㎡）", f"Power, heat, water ${n['util']:.0f} + broadband ${n['net']:.0f} = ${raw['util']}/month (85 m²)")),
        ("tax", T(zh, f"约 {c['tax']['rate']:g}% · ", f"about {c['tax']['rate']:g}% · ") + esc(c["tax"]["zh" if zh else "en"])),
        ("air", T(zh, f"PM2.5 年均 {pm['v']:g} μg/m³（{pm['year']}，{src[pm['src']][0].split('（')[0].split(' (')[0]}）· 世卫指导值 5",
                  f"PM2.5 annual mean {pm['v']:g} μg/m³ ({pm['year']}) · WHO guideline 5")),
        ("climate", T(zh, f"年均 {cl['mean']}°C · 1 月最低 {cl['jan_low']}°C · 7 月最高 {cl['jul_high']}°C · 体感舒适 {cl['comfy_days']} 天/年 · 32°C 以上 {cl['hot_days']} 天 · 霜冻 {cl['frost_days']} 天 · 年降水 {cl['rain_mm']:,} 毫米",
                      f"Mean {cl['mean']}°C · Jan low {cl['jan_low']}°C · Jul high {cl['jul_high']}°C · {cl['comfy_days']} comfortable days a year · {cl['hot_days']} days over 32°C · {cl['frost_days']} frost days · {cl['rain_mm']:,} mm rain")),
        ("health", T(zh, f"Numbeo 医疗指数 {n['hc']:g}", f"Numbeo health care index {n['hc']:g}") + (" · " + esc(c["notes"]["hc" if zh else "hc_en"]) if c.get("notes", {}).get("hc") else "")),
        ("safety", T(zh, f"Numbeo 安全指数 {n['safety']:g}", f"Numbeo safety index {n['safety']:g}") + (" · " + esc(c["notes"]["safety" if zh else "safety_en"]) if c.get("notes", {}).get("safety") else "")),
    ]
    txt = dict(rows)
    tiles = "".join(f'<div style="--c:{col}"><h3>{z if zh else e}<b>{f[k] * 10:.1f}</b></h3><i><u style="width:{f[k] * 100:.0f}%"></u></i><p>{txt[k]}</p></div>' for k, z, e, w, col in DIMS)
    return f'<div class="ci-d" id="d_{c["id"]}" hidden><div class="ci-9">{tiles}</div>{more(zh, c)}</div>'


def rules(zh):
    return [
        ("rent", T(zh, "两居室月租折美元：≤700 满分，≥3,200 零分", "Two-bedroom rent in USD: full marks at ≤$700, zero at ≥$3,200")),
        ("food", T(zh, "Numbeo 食品杂货指数与餐馆指数的平均（纽约 = 100）：≤30 满分，≥95 零分", "Average of Numbeo's groceries and restaurant indexes (New York = 100): full at ≤30, zero at ≥95")),
        ("transit", T(zh, "60% 看能否不买车（Walk Score 公交分 ≥70 或有大规模地铁网为是，50–69 算一半），40% 看月票价格（≤$18 满分，≥$110 零分）",
                      "60% whether you can live without a car (Walk Score transit ≥70 or a large metro network; 50–69 counts half), 40% the monthly pass ($18 full, $110 zero)")),
        ("util", T(zh, "85㎡ 公寓水电暖气 + 宽带：≤$60 满分，≥$400 零分", "Utilities for 85 m² plus broadband: full at ≤$60, zero at ≥$400")),
        ("tax", T(zh, "一对夫妻靠 6 万美元投资收入（长期资本利得与股息）生活时，联邦以外要交的税占比：0% 满分，≥20% 零分",
                  "Tax beyond the US federal level on $60k a year of investment income (long-term gains and dividends) for a couple: 0% full, ≥20% zero")),
        ("air", T(zh, "PM2.5 年均浓度：≤5 μg/m³（世卫指导值）满分，≥35 零分", "Annual PM2.5: full at ≤5 μg/m³ (WHO guideline), zero at ≥35")),
        ("climate", T(zh, "三分之二看体感舒适天数（体感最高温 18–30°C 且日雨量 <5 毫米；≥200 天满分，≤60 天零分），三分之一看极端天数（32°C 以上 + 霜冻；0 天满分，≥120 天零分）",
                      "Two thirds comfortable days (feels-like high 18–30°C and under 5 mm of rain; 200+ full, 60 or fewer zero), one third extreme days (over 32°C plus frost; 0 full, 120+ zero)")),
        ("health", T(zh, "Numbeo 医疗指数：≥80 满分，≤50 零分", "Numbeo health care index: full at ≥80, zero at ≤50")),
        ("safety", T(zh, "Numbeo 安全指数：≥85 满分，≤35 零分", "Numbeo safety index: full at ≥85, zero at ≤35")),
    ]


def page(lang, C, E, dots, cred):
    k = Kit(lang, "fire-cities/")
    zh, T2, fx, src, n = k.zh, k.T, C["fx"], C["sources"], len(C["cities"])
    cities = []
    for c in C["cities"]:
        env = E["cities"][c["id"]]
        f, raw = score(c, env, fx)
        cities.append((sum(f[d[0]] * d[3] for d in DIMS), c, env["climate"], f, raw, env))
    cities.sort(key=lambda r: -r[0])
    nm = lambda c: c["zh"] if zh else c["en"]  # noqa: E731
    top, last = cities[0], cities[-1]
    cheap, dear = min(cities, key=lambda r: r[4]["budget"]), max(cities, key=lambda r: r[4]["budget"])
    sun = max(cities, key=lambda r: r[2]["comfy_days"])
    title = T2("FIRE 城市榜", "FIRE city ranking")
    desc = T2(f"提前退休去哪儿住？{n} 个城市按房租、餐饮、交通、水电、税、空气、气候、医疗、治安九项打分，权重自己调；再看你的钱够在哪几座城市退休。",
              f"Where to live once you stop working: {n} cities scored on rent, food, transport, utilities, tax, air, climate, health care and safety, with weights you set, and which of them your savings can cover.")
    data = dict(c=[dict(i=c["id"], n=nm(c), r=c["region_zh"] if zh else c["region_en"], a=c["lat"], o=c["lon"], f=[round(f[d[0]], 4) for d in DIMS], rent=raw["rent_usd"], b=raw["budget"],
                        t=c["take"]["zh" if zh else "en"], hi=cl["monthly_high"], cd=cl["comfy_days"], h=cl["hot_days"], z=cl["frost_days"],
                        cr=[cred[c["id"]]["author"] or "Wikimedia Commons", cred[c["id"]]["page"], cred[c["id"]]["license"], cred[c["id"]]["license_url"] or cred[c["id"]]["page"]]) for _, c, cl, f, raw, _ in cities],
                d=[[d[0], d[1] if zh else d[2], d[4]] for d in DIMS], p=[p[2] for p in PROFILES], fx=fx["USDCNY"], g=[x for pt in dots for x in pt])
    c0 = top[1]
    hero = (f'<header class="ci-h"><div class="ci-p"><img id="ph" src="/assets/fire-cities/{c0["id"]}.jpg" alt="{esc(nm(c0))}" width="1280" height="800" fetchpriority="high">'
            f'<h1>{title}</h1><div class="ci-t"><p class="ci-r" id="c_r"></p><p class="ci-n" id="c_n">{esc(nm(c0))}</p><p class="ci-k" id="c_k">{esc(c0["take"]["zh" if zh else "en"])}</p><div class="ci-f" id="c_f"></div></div>'
            f'<small id="c_c"></small></div><div class="ci-g"><canvas id="gl" role="img" aria-label="{T2("可以转动的地球，标着各个城市", "A globe you can turn, with the cities marked")}"></canvas></div></header><div class="ci-s" id="strip"></div>')
    groups = [(T2("花钱", "Money"), DIMS[:5]), (T2("环境", "Surroundings"), DIMS[5:7]), (T2("看病和治安", "Care and safety"), DIMS[7:])]
    knobs = "".join(f'<h3>{t}</h3>' + "".join(k.knob(d[1] if zh else d[2], k.num(d[0], d[1] if zh else d[2], d[3]), d[0], d[4], (0, 40, 1)) for d in ds) for t, ds in groups)
    pre = "".join(f'<button type="button" data-p="{i}">{a if zh else b}</button>' for i, (a, b, _) in enumerate(PROFILES))
    rank = k.sec("rk", f'<div class="ci-w"><div><div class="sg" id="pre" role="group" aria-label="{T2("看重什么", "What matters")}">{pre}</div><div class="kbs">{knobs}</div></div><div class="ci-l" id="rk"></div></div>')
    detail = k.sec("dt", "".join(details(zh, c, env, raw, f, src, fx) for _, c, _, f, raw, env in cities))
    cur = k.sel("cur", T2("货币", "Currency"), [("¥", T2("人民币", "CNY")), ("$", T2("美元", "USD"))]) if zh else ""
    money = k.sec("my", f'<div class="ci-m">{k.knob(T2("我有", "I have"), k.money("m", T2("我有", "I have"), 5000000 if zh else 1000000, f'<i class="cy">{"¥" if zh else "$"}</i>'), "m", "#7a4fd0")}'
                        f'{k.knob(T2("每年取", "Taken out a year"), k.num("wr", T2("每年取", "Taken out a year"), 4, "%", .5), "wr", "#1f86a8", (2, 8, .5))}{f"<p>{cur}</p>" if zh else ""}</div>'
                        + k.chart("my", T2("在每个城市退休要多少本金", "Savings needed to retire in each city")), "light")
    wx = k.sec("wx", k.chart("wx", T2("各城市每月平均最高气温", "Average monthly highs by city")))
    kw = {d[0]: (d[1] if zh else d[2], d[3]) for d in DIMS}
    raw_q = (f'<details><summary>{T2("每一项怎么打分？", "How is each item scored?")}</summary><table class="tb ci-tb"><thead><tr><th>{T2("项目", "Item")}</th><th>{T2("权重", "Weight")}</th><th>{T2("标准", "Scale")}</th></tr></thead><tbody>'
             + "".join(f"<tr><td>{kw[i][0]}</td><td>{kw[i][1]}</td><td>{t}</td></tr>" for i, t in rules(zh)) + "</tbody></table></details>"
             + f'<details><summary>{T2("数据来自哪里？", "Where do the numbers come from?")}</summary><p>' + "<br>".join(f'<a href="{u}" target="_blank" rel="noopener">{esc(t)}</a>' for t, u in src.values()) + "</p></details>")
    usd = lambda v: f"${v:,.0f}"  # noqa: E731
    yuan = lambda v: f"（约 ¥{v * fx['USDCNY'] / 1e4:,.0f} 万）"  # noqa: E731
    qas = [(T2("提前退休住哪个城市最合适？", "Which city suits early retirement best?"),
            T2(f"按默认权重，{nm(top[1])}最高，{top[0]:.1f} 分，其次是{nm(cities[1][1])}和{nm(cities[2][1])}；{nm(last[1])}最低，{last[0]:.1f} 分。看重的东西不一样，结果就不一样，可以自己调权重。",
               f"On the default weights {nm(top[1])} leads with {top[0]:.1f}, then {nm(cities[1][1])} and {nm(cities[2][1])}; {nm(last[1])} is last on {last[0]:.1f}. Change the weights and the order changes.")),
           (T2("在这些城市退休要多少钱？", "How much does it take to retire there?"),
            T2(f"两个人，每年取 4% 花：{nm(cheap[1])}最少，要 {usd(cheap[4]['budget'] * 300)}{yuan(cheap[4]['budget'] * 300)}；{nm(dear[1])}最多，要 {usd(dear[4]['budget'] * 300)}{yuan(dear[4]['budget'] * 300)}。包括两居室房租和日常开销，没算医疗保险。",
               f"For two people taking out 4% a year, {nm(cheap[1])} needs the least, {usd(cheap[4]['budget'] * 300)}, and {nm(dear[1])} the most, {usd(dear[4]['budget'] * 300)}. That covers a two-bedroom rent and everyday spending, not health insurance.")),
           (T2("哪个城市天气最舒服？", "Which city has the best weather?"),
            T2(f"{nm(sun[1])}，一年有 {sun[2]['comfy_days']} 天体感最高温在 18 到 30°C 之间，而且基本不下雨。", f"{nm(sun[1])}: {sun[2]['comfy_days']} days a year feel like 18 to 30°C at the high with little or no rain.")),
           (T2("有什么没算进去？", "What is left out?"),
            T2("签证和居留资格、医疗保险、买房、子女教育、语言，还有离亲友的距离。美国退休前的医疗保险随收入变化很大，可能每月上千美元。", "Visas and the right to stay, health insurance, buying a home, schooling, language and distance from family. US health insurance before Medicare swings with income and can top $1,000 a month.")),
           (T2("各地房租是一个口径吗？", "Are the rents measured the same way?"),
            T2(f"不完全一样。美国是两居室挂牌中位数，中国按每平米均价乘 90㎡ 估算，东京是 23 区 50 到 70㎡ 公寓的均价。汇率用 {fx['date']} 的 1 美元 = {fx['USDCNY']} 元人民币 = {fx['USDJPY']} 日元。",
               f"Not exactly. US figures are median two-bedroom listings, Chinese ones the average per square metre times 90 m², and Tokyo's the average for 50 to 70 m² flats in the 23 wards. Exchange rates of {fx['date']}: $1 = ¥{fx['USDCNY']} = JP¥{fx['USDJPY']}."))]
    ld = {"@type": "WebApplication", "name": title, "description": desc, "url": DOMAIN + k.path, "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return k.write("fcity", T2(f"FIRE 城市榜：{n} 个城市九项打分，退休要多少钱", f"FIRE city ranking: {n} cities scored, and what retiring there costs"), title, desc, hero + rank + detail + money + wx, data, qas, "fci", raw=raw_q, ld=ld)


def main():
    g.OUT = ROOT
    C = json.load(open(os.path.join(ROOT, "content", "fire_cities.json"), encoding="utf-8"))
    E = json.load(open(os.path.join(ROOT, "data", "fire_cities_env.json"), encoding="utf-8"))
    dots = json.load(open(os.path.join(ROOT, "data", "globe_dots.json"), encoding="utf-8"))
    cred = json.load(open(os.path.join(ROOT, "assets", "fire-cities", "credits.json"), encoding="utf-8"))
    print("wrote", *[page(lang, C, E, dots, cred) for lang in ("zh", "en")])


if __name__ == "__main__":
    main()
