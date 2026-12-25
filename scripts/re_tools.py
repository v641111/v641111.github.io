"""House-buying tools of the US real estate section: /realestate/afford/ (what can I buy, and where),
/realestate/rent-or-buy/ and /realestate/compare/ (cities side by side), in both languages.

gen_realestate.py calls bind(globals()) to lend its helpers, then pages() once per language. The sums
are done twice with the same formulas: here for the tables search engines read and for the city pages,
and in assets/zx/re-tools.js for the reader's own numbers. Change both together.

The model, on purpose a plain one:
  monthly cost of owning = mortgage payment + property tax + insurance (+ mortgage insurance under 20% down)
  rent or buy            = both people start with the same cash. The buyer pays the down payment and closing
                           costs, the renter invests them; every month whoever pays less invests the
                           difference. A year counts for the buyer when the home, sold after costs and with
                           the loan repaid, plus the buyer's savings, beats the renter's savings.
                           Like is set against like: single-family value and rent where Zillow has both, or condo
                           value and apartment rent; all homes together only when neither exists.
  left out               = income tax breaks on mortgage interest, tax on investment gains, HOA fees unless typed in.
Property tax is the Census median tax paid over the median home value. California reassesses at the sale
price, 1% plus local levies, so new buyers there pay more than that median: at least CA_TAX is used.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = dict(down=20, ins=0.4, up=1.0, pmi=0.6, close=3, sell=6, g=3, gr=3, inv=5, stay=7, front=28, back=36, front2=36, back2=43, years=30)
CA_TAX = 1.1
KEYS = ["s", "t", "z", "rk", "la", "lo", "hv", "r", "inc", "tax", "ht", "ht0", "fc", "y1", "y5", "g0", "pk", "lp", "act", "acty",
        "dom", "cut", "stl", "abv", "zx", "top", "n", "hs", "rs", "hc", "rc"]
TOOLS = ("/realestate/afford/", "/realestate/rent-or-buy/", "/realestate/compare/")
NEED = ("T", "pct", "cls", "usd", "wan", "month_label", "chg", "header", "subnav", "h2", "finish", "shell", "esc", "seo", "SITE", "principal", "metro_name")


def bind(ns):
    globals().update({k: ns[k] for k in NEED})


# ---------------------------------------------------------------- sums
def pay(loan, rate, n=360):
    i = rate / 1200
    return loan * i / (1 - (1 + i) ** -n) if i else loan / n


def monthly(price, cash_down, rate, tax, ins=A["ins"]):
    """first month of owning: payment, tax, insurance and, under 20% down, mortgage insurance"""
    loan = max(0.0, price - cash_down)
    return pay(loan, rate) + price * (tax + ins) / 1200 + (loan * A["pmi"] / 1200 if loan > 0.8001 * price else 0)


def income_needed(price, rate, tax):
    """yearly household income that keeps a 20%-down purchase at 28% of income"""
    return monthly(price, 0.2 * price, rate, tax) * 12 / (A["front"] / 100)


def race(price, rent, rate, tax, down=A["down"], ins=A["ins"], up=A["up"], hoa=0, g=A["g"], gr=A["gr"], inv=A["inv"], years=A["years"]):
    """[(buyer's wealth, renter's wealth) after year 1, 2, ...]"""
    loan = price * (1 - down / 100)
    pm, bal = pay(loan, rate), loan
    b, r = 0.0, price * (down + A["close"]) / 100
    mg, mi, out = (1 + g / 100) ** (1 / 12), (1 + inv / 100) ** (1 / 12), []
    v = price
    for m in range(1, years * 12 + 1):
        k = (1 + gr / 100) ** ((m - 1) // 12)
        own = pm + v * (tax + ins + up) / 1200 + hoa * k + (bal * A["pmi"] / 1200 if bal > 0.8001 * price else 0)
        b, r = b * mi, r * mi
        d = own - rent * k
        if d > 0:
            r += d
        else:
            b -= d
        bal = max(0.0, bal * (1 + rate / 1200) - pm)
        v *= mg
        if m % 12 == 0:
            out.append((v * (1 - A["sell"] / 100) - bal + b, r))
    return out


def turn(path):
    """first year the buyer is ahead; None if never within the path"""
    return next((i for i, (b, r) in enumerate(path, 1) if b >= r), None)


def even_rent(price, rate, tax, stay=A["stay"], **kw):
    """the starting rent at which buying and renting end level after `stay` years"""
    lo, hi = 0.0, price / 20
    for _ in range(36):
        mid = (lo + hi) / 2
        b, r = race(price, mid, rate, tax, years=stay, **kw)[-1]
        lo, hi = (lo, mid) if b >= r else (mid, hi)
    return hi


def tax_rate(acs, st):
    """percent of value a year"""
    if not acs:
        return None
    t = acs[1] / acs[2] * 100
    return round(max(t, CA_TAX) if st == "CA" else t, 2)


def heat_name(v, zh):
    """Zillow's own bands"""
    i = 4 if v >= 70 else 3 if v >= 55 else 2 if v > 44 else 1 if v >= 28 else 0
    return (("强买方市场", "买方市场", "买卖均衡", "卖方市场", "强卖方市场")[i] if zh else
            ("strong buyer's market", "buyer's market", "balanced", "seller's market", "strong seller's market")[i])


# ---------------------------------------------------------------- data for the three pages
def growth(hv):
    """average yearly change since the series starts, 2000 for most metros; needs ten years"""
    n = len(hv) - 1
    return round(((hv[-1][1] / hv[0][1]) ** (12 / n) - 1) * 100, 1) if n >= 120 else None


def label(title):
    """the main city as people write it: 'Urban Honolulu, HI' -> 'Honolulu'"""
    s = title.rpartition(",")[0].replace("/", "-")
    s = "Winston-Salem" if s.startswith("Winston-Salem") else s.split("-")[0].strip()
    return s.replace("Urban ", "").replace("Boise City", "Boise").removesuffix(" Town")


def like(c):
    """(value, rent, kind) of the same sort of home"""
    return (c["hs"], c["rs"], "s") if c["hs"] and c["rs"] else (c["hc"], c["rc"], "c") if c["hc"] and c["rc"] else (c["hv"], c["r"], "a")


def cities(d, detail, zp):
    """one compact row per metro with a typical home value"""
    at = {}
    for z in zp:
        at.setdefault(z[10].lower(), []).append((z[1], z[2]))
    rows = []
    for m in d["metros"]:
        x = detail[m[0]]
        hv = x["zhvi"]
        if not hv:
            continue
        st = principal(m[1])[1]
        pts = []
        for c in [label(m[1]), *m[1].rpartition(",")[0].replace("/", "-").split("-")]:   # the first named city with a ZIP code
            pts = pts or at.get(f"{c.strip()}, {st}".lower(), []) or at.get(f"{c.strip()}, {st}".lower().replace("st. ", "saint ").replace("-", " "), [])
        a, pk = x["acs"], max(v for k, v in hv if k >= "2022-01")
        r1 = lambda v: None if v is None else round(v, 1)  # noqa: E731
        rows.append([m[12], m[1], m[2] or "", m[3], *([round(sum(p[i] for p in pts) / len(pts), 2) for i in (0, 1)] if pts else [None, None]),
                     hv[-1][1], x["zori"][-1][1] if x["zori"] else None, a[0] if a else None, tax_rate(a, st),
                     x["heat"][1] if x["heat"] else None, x["heat"][2] if x["heat"] else None, m[17], r1(chg(hv, 12)), r1(chg(hv, 60)), growth(hv),
                     r1((hv[-1][1] / pk - 1) * 100), m[4], m[7], m[8], m[9], m[10], x["stl"][1] if x["stl"] else None, x["above"][1] if x["above"] else None,
                     m[15], 1 if a and a[1] > 10000 else 0, label(m[1]), *x["like"]])
    return rows


def history(d, detail):
    """home value (in $100) and rent by quarter: {slug: [first quarter, values, first rent quarter, rents]}"""
    def q(s, k):
        s = [(int(m[:4]) * 4 + (int(m[5:7]) - 1) // 3, v) for m, v in s if m[5:7] in ("03", "06", "09", "12")]
        if not s or s[-1][0] - s[0][0] != len(s) - 1:   # a gap: keep the unbroken tail
            i = next((j for j in range(len(s) - 1, 0, -1) if s[j][0] - s[j - 1][0] != 1), 0)
            s = s[i:]
        return [s[0][0], [round(v / k) for _, v in s]] if s else [None, []]
    return {m[12]: q([x for x in detail[m[0]]["zhvi"] if x[0] >= "2000-01"], 100) + q(detail[m[0]]["zori"], 1) for m in d["metros"] if detail[m[0]]["zhvi"]}


def write_data(d, detail, zp):
    rows = cities(d, detail, zp)
    for name, o in (("re-cities", dict(k=KEYS, r=rows)), ("re-hist", history(d, detail))):
        with open(os.path.join(ROOT, "data", name + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
    return [dict(zip(KEYS, r)) for r in rows]


# ---------------------------------------------------------------- shared markup
def fld(id_, label, value, unit="", note="", pre="", step="any"):
    return (f'<div class="fld"><label for="{id_}">{label}{f"<em>{note}</em>" if note else ""}</label><div class="inp">{f"<span>{pre}</span>" if pre else ""}'
            f'<input id="{id_}" type="number" inputmode="decimal" step="{step}" min="0" value="{value}">{f"<span>{unit}</span>" if unit else ""}</div></div>')


def picker(zh, id_, label=""):
    return (f'<div class="fld rt-pick" id="{id_}">{f"<label for={id_}-q>{label}</label>" if label else ""}<div class="inp"><input id="{id_}-q" type="text" autocomplete="off" role="combobox" aria-expanded="false" '
            f'placeholder="{T(zh, "输入城市，如 西雅图、Austin", "Type a city, e.g. Austin")}"></div><ul role="listbox" hidden></ul></div>')


def cname(c, zh):
    return c["z"] if zh and c["z"] else c["n"]


def link(c, zh, p):
    sub = f' <span class="mut">{esc(c["t"])}</span>' if zh and c["z"] else f' <span class="mut">{esc(c["t"].rpartition(",")[2].strip())}</span>'
    return f'<a href="{p}/realestate/metros/{c["s"]}/">{esc(cname(c, zh))}</a>{sub}'


def table(id_, head, rows, zh, more=25):
    h = f'<div class="ut re-t rt-t" id="{id_}"><table><thead><tr>' + "".join(f'<th data-i="{i}">{x}</th>' for i, x in enumerate(head)) + "</tr></thead><tbody>"
    for i, r in enumerate(rows):
        h += f'<tr{" class=hid" if i >= more else ""}>' + "".join(f'<td data-v="{"" if v is None else esc(str(v))}"{c}>{t}</td>' for v, t, c in r) + "</tr>"
    return h + f'</tbody></table></div><button type="button" class="rt-more" data-for="{id_}">{T(zh, f"展开全部 {len(rows)} 个", f"Show all {len(rows)}")}</button>'


def close(h, zh, lang, p, path, title, lede, d, qas, src, data, js=()):
    h += seo.faq_html(qas, T(zh, "常见问题", "FAQ"))
    h += f'<p class="tdisc">{src}</p></div>'
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美国房价指数", "US house prices"), f"{p}/realestate/"), (title, path)]
    ld = seo.ld({"@type": "WebApplication", "name": title, "description": lede, "url": SITE + path, "applicationCategory": "FinanceApplication",
                 "operatingSystem": "Any", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True}, crumbs, qas, d["updated"][:10])
    us = d["acs"]["us"]
    data = dict(zh=zh, A=A, v=d["sig"], rate=d["mort_last"][1], us=dict(hs=d["like"][0], rs=d["like"][1], hc=d["like"][2], rc=d["like"][3], inc=us[0], tax=round(us[1] / us[2] * 100, 2)), **data)
    return finish(h, lang, path, ld, "", data, js=(*js, "re-tools.js"), css=("tools.css", "re-tools.css"))


def start(zh, lang, p, path, tag, title, lede, meta):
    h = shell(zh, lang, tag, lede, path)
    return h + f'<div class="hx zt re {"re-cn" if zh else "re-en"}">' + header(zh, p, path, title, lede, meta, True) + subnav(zh, p, path[len(p):])


def src_line(zh, d):
    a = d["acs"]
    return T(zh, f"典型房价和租金来自 Zillow Research；利率为 Freddie Mac 30 年固定；收入和房产税来自美国人口普查局 ACS（大城市 {a['y1']} 年，小城市 {a['y5']} 年五年期）。结果是按公式估算，不是贷款批复，也不构成投资建议。",
             f"Typical home values and rents from Zillow Research; the rate is Freddie Mac's 30-year fixed; income and property tax from the Census Bureau's ACS ({a['y1']} for large metros, the {a['y5']} five-year tables for small ones). Estimates from a formula, not a loan offer or investment advice.")


# ---------------------------------------------------------------- what can I buy
def page_afford(lang, d, cs):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/realestate/afford/"
    rate, day = d["mort_last"][1], d["mort_last"][0]
    big = [c for c in cs if (c["rk"] or 9999) <= 100 and c["tax"] and c["inc"]]
    for c in big:
        c["need"] = income_needed(c["hv"], rate, c["tax"])
    big.sort(key=lambda c: c["need"])
    ok = [c for c in big if c["inc"] >= c["need"]]
    us_need = income_needed(d["zus"]["zhvi"], rate, d["acs"]["us"][1] / d["acs"]["us"][2] * 100)
    title = T(zh, "我的收入能在美国哪里买房", "Where in the US can I afford a home?")
    lede = T(zh, "填家庭收入和手里的现金，算出能买多贵的房子，再看全美 850 多个城市里哪些买得起。", "Enter your household income and cash. See what price you can afford, and which of 850+ US metros fit it.")
    h = start(zh, lang, p, path, T(zh, f"我的收入能买多贵的房？美国 {len(cs)} 个城市买房需要多少年收入 | 珍兴资本", f"How much house can I afford? Income needed to buy in {len(cs)} US metros | ZX Capital"),
              title, lede, T(zh, f"房贷利率 {rate:.2f}%（{day}）· 房价 {month_label(d['zmonth'], zh)}", f"Mortgage rate {rate:.2f}% ({day}) · Home values {month_label(d['zmonth'], zh)}"))
    seg = (f'<div class="fld"><label>{T(zh, "负担上限", "Limit")}</label><div class="seg" id="lim"><button type="button" data-v="0" class="on">{T(zh, "稳妥 28%", "Comfortable 28%")}</button>'
           f'<button type="button" data-v="1">{T(zh, "拉满 36%", "Stretched 36%")}</button></div></div>')
    h += ('<div class="tlx" id="rt-afford"><aside class="tlin">'
          + fld("inc", T(zh, "家庭税前年收入", "Household income, pre-tax"), 150000, pre="$") + fld("cash", T(zh, "可用于买房的现金", "Cash for the purchase"), 100000, pre="$", note=T(zh, "首付加过户费", "down payment and closing"))
          + fld("debt", T(zh, "每月其他还款", "Other monthly debt"), 0, pre="$", note=T(zh, "车贷、学贷、信用卡", "car, student, cards")) + fld("rate", T(zh, "30 年房贷利率", "30-year mortgage rate"), rate, unit="%", step="0.05")
          + seg + '</aside><div class="tlout"><div class="verdict" id="verdict"></div><div class="ukp" id="kpi"></div>'
          f'<h2 class="re-h2" id="map-h">{T(zh, "买得起的城市", "Where your budget reaches")}</h2><p class="tcap">{T(zh, "每个圆点是一个都市区，按当地典型房价算；圆点越大，城市越大。", "Each dot is a metro area, judged on its typical home; bigger dots are bigger metros.")}</p>'
          f'<div class="rt-map" id="map"></div><div class="rt-lg"><span><i class="ok"></i>{T(zh, "买得起", "Affordable")}</span><span><i class="nr"></i>{T(zh, "差一点（收入再多两成以内）", "Close (up to 20% more income)")}</span><span><i class="no"></i>{T(zh, "买不起", "Out of reach")}</span></div></div></div>')
    h += h2(T(zh, "各城市买房需要多少年收入", "Income needed, city by city"),
            T(zh, "先列出前 100 大都市区、首付两成的情况；填好上面的数字，表格会换成你的情况。", "The 100 largest metros with 20% down to start with; once you change the numbers above, the table follows them."), "need")
    h += (f'<div class="re-ctl re-mctl"><input id="q" type="search" placeholder="{T(zh, "搜索城市", "Search a metro")}"><span class="re-seg" id="size"><button data-v="100" class="on">{T(zh, "前 100 大", "Top 100")}</button><button data-v="300">{T(zh, "前 300 大", "Top 300")}</button><button data-v="0">{T(zh, "全部", "All")}</button></span>'
          f'<span class="re-seg" id="only"><button data-v="0" class="on">{T(zh, "全部", "All")}</button><button data-v="1">{T(zh, "只看买得起", "Affordable only")}</button></span></div>')
    rows = []
    for c in big:
        mo = c["need"] * A["front"] / 1200
        rows.append([(cname(c, zh), link(c, zh, p), ' class="re-nm"'), (c["hv"], usd(c["hv"]), ""), (round(mo), usd(mo), ""), (round(c["need"]), f"<b>{usd(c['need'])}</b>", ""),
                     (c["inc"], usd(c["inc"]), ""), (round(c["inc"] / c["need"], 3), f'{c["inc"] / c["need"] * 100:.0f}%', "")])
    h += table("tbl", T(zh, ["城市", "典型房价", "每月开销", "需要年收入", "当地收入中位数", "当地收入够不够"], ["Metro", "Typical home", "Monthly cost", "Income needed", "Local median income", "Local income covers"]), rows, zh)
    h += f'<p class="tcap">{T(zh, "每月开销 = 月供 + 房产税 + 房屋保险；首付不到两成再加贷款保险。需要年收入 = 让这笔开销不超过税前收入 28%。", "Monthly cost = mortgage payment, property tax and home insurance, plus mortgage insurance under 20% down. Income needed keeps it within 28% of pre-tax income.")}</p>'
    a, z = big[0], big[-1]
    qas = [(T(zh, "在美国买房需要多少年收入？", "What income do I need to buy a home in the US?"),
            T(zh, f"按 {day} 的 30 年房贷利率 {rate:.2f}%、首付两成、每月开销不超过税前收入 28% 算，买一套全美典型房（{usd(d['zus']['zhvi'])}）需要年收入约 {usd(round(us_need, -2))}；全美家庭收入中位数是 {usd(d['acs']['us'][0])}。",
              f"At the {rate:.2f}% 30-year rate of {day}, with 20% down and housing costs held to 28% of pre-tax income, a typical US home ({usd(d['zus']['zhvi'])}) takes about {usd(round(us_need, -2))} a year. Median household income is {usd(d['acs']['us'][0])}.")),
           (T(zh, "哪些大城市最容易买得起，哪些最难？", "Which big metros are easiest and hardest to afford?"),
            T(zh, f"前 100 大都市区里，门槛最低的是{cname(a, zh)}（年收入 {usd(round(a['need'], -2))}），最高的是{cname(z, zh)}（{usd(round(z['need'], -2))}）。当地收入中位数够买当地典型房的有 {len(ok)} 个。",
              f"Of the 100 largest, {cname(a, zh)} has the lowest bar ({usd(round(a['need'], -2))} a year) and {cname(z, zh)} the highest ({usd(round(z['need'], -2))}). In {len(ok)} of them the local median income covers the typical local home.")),
           (T(zh, "28% 和 36% 是什么意思？", "What do 28% and 36% mean?"),
            T(zh, "这是美国贷款常用的两条线：住房开销占税前收入不超过 28%，加上其他还款不超过 36%。“拉满”按 36% 和 43% 算，银行可能批，但手头会紧。",
              "Two lines lenders commonly use: housing within 28% of pre-tax income, and all debt payments within 36%. “Stretched” uses 36% and 43%, which a lender may approve but leaves little slack.")),
           (T(zh, "哪些地方实际开销会比表里高？", "Where will the real cost be higher than shown?"),
            T(zh, "房屋保险全国统一按房价的 0.4% 算，佛州、路易斯安那、得州沿海等飓风多发地区实际可能高出几倍，买之前先问保险报价。房产税用当地中位数；加州买房后按成交价重新核定，这里至少按 1.1% 算，佛州、密歇根等州也会重新核定，新买家可能多交。公寓还要另加物业费。",
              "Home insurance is set at 0.4% of value everywhere; in hurricane country such as Florida, Louisiana and the Texas coast it can be several times that, so get a quote first. Property tax is the local median; California reassesses at the purchase price, so at least 1.1% is used there, and Florida, Michigan and some other states also reassess on a sale. Condos carry HOA fees on top."))]
    return close(h, zh, lang, p, path, title, lede, d, qas, src_line(zh, d), dict(page="afford"), ("home-data.js",))


# ---------------------------------------------------------------- rent or buy
def verdicts(d, cs):
    """default-assumption result for every metro with a rent"""
    rate, out = d["mort_last"][1], {}
    for c in cs:
        v, r, k = like(c)
        if r and c["tax"]:
            out[c["s"]] = dict(v=v, r=r, k=k, year=turn(race(v, r, rate, c["tax"])), own=monthly(v, 0.2 * v, rate, c["tax"]) + v * A["up"] / 1200)
    return out


def page_rent(lang, d, cs, vs):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/realestate/rent-or-buy/"
    rate, day = d["mort_last"][1], d["mort_last"][0]
    us = d["acs"]["us"]
    ut = us[1] / us[2] * 100
    uv, ur = d["like"][:2]
    uy = turn(race(uv, ur, rate, ut))
    title = T(zh, "在美国买房还是租房", "Rent or buy a home?")
    lede = T(zh, "选一个城市，自动带入当地房价、租金和房产税，算出住几年以上买房才划算。", "Pick a city and its home value, rent and property tax fill in. See how many years you must stay before buying wins.")
    h = start(zh, lang, p, path, T(zh, "买房还是租房计算器：美国各城市住几年买房才划算 | 珍兴资本", "Rent vs buy calculator: how long to stay before buying wins, by US city | ZX Capital"),
              title, lede, T(zh, f"房贷利率 {rate:.2f}%（{day}）· 房价和租金 {month_label(d['zmonth'], zh)}", f"Mortgage rate {rate:.2f}% ({day}) · Values and rents {month_label(d['zmonth'], zh)}"))
    h += ('<div class="tlx" id="rt-rent"><aside class="tlin">' + picker(zh, "city", T(zh, "城市", "City"))
          + f'<div class="fld"><label>{T(zh, "房子类型", "Type of home")}</label><div class="seg" id="kind"><button type="button" data-v="s" class="on">{T(zh, "独立屋", "House")}</button><button type="button" data-v="c">{T(zh, "公寓", "Condo")}</button></div></div>'
          + fld("price", T(zh, "房价", "Home price"), uv, pre="$") + fld("rent", T(zh, "同样的房子月租", "Monthly rent for the same home"), ur, pre="$")
          + f'<div class="fld"><label for="stay">{T(zh, "打算住几年", "Years you will stay")}<b id="stay-v"></b></label><input type="range" id="stay" min="1" max="30" step="1" value="{A["stay"]}"></div>'
          + fld("down", T(zh, "首付", "Down payment"), A["down"], unit="%") + fld("rate", T(zh, "30 年房贷利率", "30-year mortgage rate"), rate, unit="%", step="0.05")
          + f'<details class="rt-adv"><summary>{T(zh, "更多假设", "More assumptions")}</summary>'
          + fld("g", T(zh, "房价每年涨", "Home price growth"), A["g"], unit="%", step="0.5", note='<span id="g-h"></span>') + fld("gr", T(zh, "租金每年涨", "Rent growth"), A["gr"], unit="%", step="0.5")
          + fld("inv", T(zh, "省下的钱投资年化", "Return on money invested"), A["inv"], unit="%", step="0.5") + fld("tax", T(zh, "房产税，占房价", "Property tax, of value"), round(ut, 2), unit="%", step="0.05")
          + fld("ins", T(zh, "房屋保险，占房价", "Home insurance, of value"), A["ins"], unit="%", step="0.05") + fld("up", T(zh, "维修，占房价", "Upkeep, of value"), A["up"], unit="%", step="0.1")
          + fld("hoa", T(zh, "每月物业费", "Monthly HOA fee"), 0, pre="$") + '</details></aside>'
          '<div class="tlout"><div class="verdict" id="verdict"></div><div class="ukp" id="kpi"></div>'
          f'<h2 class="re-h2">{T(zh, "住下去，谁手里的钱多", "Who ends up with more")}</h2><p class="tcap" id="race-n"></p><div class="re-card"><div id="c-race" class="re-ch"></div></div>'
          f'<h2 class="re-h2">{T(zh, "买下来，每月花在哪", "Where the monthly cost goes")}</h2><div id="parts" class="rt-parts"></div></div></div>')
    big = [c for c in cs if (c["rk"] or 9999) <= 100 and c["s"] in vs]
    big.sort(key=lambda c: (vs[c["s"]]["year"] or 99, vs[c["s"]]["own"] / vs[c["s"]]["r"]))
    never = [c for c in big if not vs[c["s"]]["year"]]
    h += h2(T(zh, "各城市住几年买房才划算", "How long you must stay, by city"),
            T(zh, f"前 100 大都市区的独立屋，首付两成，利率 {rate:.2f}%，房价和租金都按每年涨 3%、投资年化 5% 算。点城市名带入上面的计算器。", f"Single-family homes in the 100 largest metros, 20% down at {rate:.2f}%, with prices and rents both rising 3% a year and savings earning 5%. Click a city to load it above."), "all")
    rows = []
    for c in big:
        v = vs[c["s"]]
        nm = f'<a href="?city={c["s"]}" data-c="{c["s"]}">{esc(cname(c, zh))}</a> <span class="mut">{esc(c["t"] if zh and c["z"] else c["t"].rpartition(",")[2].strip())}</span>'
        rows.append([(cname(c, zh), nm, ' class="re-nm"'), (v["year"] or 99, f"<b>{v['year']}{T(zh, ' 年', ' yrs')}</b>" if v["year"] else T(zh, "30 年内都是租划算", "renting wins for 30 yrs"), ""),
                     (v["v"], usd(v["v"]), ""), (v["r"], usd(v["r"]), ""), (round(v["own"]), usd(v["own"]), ""), (round(v["own"] / v["r"], 2), T(zh, f"{v['own'] / v['r']:.1f} 倍", f"{v['own'] / v['r']:.1f}×"), "")])
    h += table("tbl", T(zh, ["城市", "住几年买才划算", "独立屋房价", "独立屋月租", "买的每月开销", "是月租的几倍"], ["Metro", "Buying wins after", "House price", "House rent", "Monthly cost to own", "Times the rent"]), rows, zh)
    first = [c for c in big if vs[c["s"]]["year"]][:3]
    ut_txt = T(zh, f"要住满 {uy} 年以上" if uy else "30 年内都是租房更划算", f"you need to stay about {uy} years" if uy else "renting stays ahead for 30 years")
    qas = [(T(zh, "现在在美国买房划算还是租房划算？", "Is it better to rent or buy in the US right now?"),
            T(zh, f"按全美典型独立屋房价 {usd(uv)}、典型独立屋月租 {usd(ur)}、利率 {rate:.2f}% 算，{ut_txt}。前 100 大都市区里，" + (f"最快划算的是{'、'.join(cname(c, zh) for c in first)}；" if first else "") + f"有 {len(never)} 个城市 30 年内都是租更划算。",
              f"On a typical US house at {usd(uv)}, a typical house rent of {usd(ur)} and a {rate:.2f}% mortgage, {ut_txt}. " + (f"Among the 100 largest metros buying pays off soonest in {', '.join(cname(c, zh) for c in first)}; " if first else "") + f"in {len(never)} of them renting stays ahead for 30 years.")),
           (T(zh, "是怎么比较的？", "How is the comparison made?"),
            T(zh, "独立屋的房价对独立屋的月租，公寓对公寓。两个人手里的现金一样多。买房的人付首付和 3% 过户费；租房的人把这笔钱拿去投资。之后每个月谁花得少，谁就把差额投资。到那一年把房子卖掉（扣 6% 卖房费用、还清贷款），比两人手里的钱。",
              "House values are set against house rents, and condos against apartment rents. Both people start with the same cash. The buyer pays the down payment and 3% closing costs; the renter invests that money. Each month whoever pays less invests the difference. In the final year the home is sold, less 6% costs and the remaining loan, and the two totals are compared.")),
           (T(zh, "哪个假设影响最大？", "Which assumption matters most?"),
            T(zh, "房价涨幅、投资收益和利率。房价每年多涨 1 个点，划算的年数往往会提前好几年。页面默认房价和租金都涨 3%，不拿过去的高涨幅外推；你可以自己改。没有计入房贷利息抵税和投资收益的税。",
              "Home price growth, the return on savings, and the mortgage rate. One more point of price growth a year often brings the turning point several years forward. The default is 3% for both prices and rents rather than extending past booms; change it as you like. The tax break on mortgage interest and tax on investment gains are left out."))]
    return close(h, zh, lang, p, path, title, lede, d, qas, src_line(zh, d), dict(page="rent"))


# ---------------------------------------------------------------- cities side by side
SETS = (("湾区、西雅图、奥斯汀", "Bay Area, Seattle, Austin", "san-jose-ca,seattle-wa,austin-tx"), ("纽约、波士顿、华盛顿", "New York, Boston, Washington", "new-york-ny,boston-ma,washington-dc"),
        ("得州三城", "Texas", "dallas-tx,houston-tx,austin-tx"), ("佛州三城", "Florida", "miami-fl,tampa-fl,orlando-fl"), ("南加州", "Southern California", "los-angeles-ca,san-diego-ca,riverside-ca"))


def page_compare(lang, d, cs):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/realestate/compare/"
    title = T(zh, "美国城市房价对比", "Compare US housing markets")
    lede = T(zh, "最多选 4 个城市，把房价、租金、市场冷热、税和买房门槛放在一起看。", "Pick up to four cities and set home values, rents, market heat, taxes and the income needed side by side.")
    h = start(zh, lang, p, path, T(zh, f"美国城市房价对比：{len(cs)} 个城市的房价、租金、冷热指数、房产税 | 珍兴资本", f"Compare US cities: home values, rent, market heat and property tax in {len(cs)} metros | ZX Capital"),
              title, lede, T(zh, f"数据月份 {month_label(d['zmonth'], zh)}", f"Data month {month_label(d['zmonth'], zh)}"))
    h += f'<div id="rt-cmp"><div class="rt-bar"><div class="rt-chips" id="chips"></div>{picker(zh, "add")}</div><div class="rt-sets"><span>{T(zh, "常见组合", "Try")}</span>' + "".join(
        f'<button type="button" data-c="{s}">{a if zh else b}</button>' for a, b, s in SETS) + "</div>"
    h += h2(T(zh, "房价走势", "Home values"), T(zh, "Zillow 典型房价，按季度。“涨幅”从同一个起点看谁涨得多。", "Zillow's typical home value by quarter. “Growth” starts every city from the same point."))
    h += ('<div class="re-card"><div class="re-ctl" data-for="c-hv">'
          f'<span class="re-seg" data-k="mode"><button data-v="p" class="on">{T(zh, "价格", "Price")}</button><button data-v="i">{T(zh, "涨幅", "Growth")}</button></span>'
          f'<span class="re-seg" data-k="range"><button data-v="5">5Y</button><button data-v="10" class="on">10Y</button><button data-v="0">{T(zh, "全部", "All")}</button></span></div><div id="c-hv" class="re-ch"></div></div>')
    h += h2(T(zh, "租金走势", "Rents"), T(zh, "Zillow 典型月租，按季度。", "Zillow's typical monthly rent by quarter.")) + '<div class="re-card"><div id="c-rt" class="re-ch sm"></div></div>'
    h += h2(T(zh, "逐项对比", "Line by line"), T(zh, "条形越长，数字越大。", "The longer the bar, the bigger the figure."), "lines") + '<div class="rt-cmp" id="cmp"></div></div>'
    qas = [(T(zh, "冷热指数怎么看？", "What does the heat index say?"),
            T(zh, "Zillow 按看房人数、降价和成交速度给每个城市打 0 到 100 分。70 以上是强卖方市场，55 到 69 是卖方市场，45 到 54 均衡，28 到 44 是买方市场，27 以下是强买方市场。分数越低，买家越有议价空间。",
              "Zillow scores each metro from 0 to 100 on buyer interest, price cuts and how fast homes go. 70 and up is a strong seller's market, 55 to 69 a seller's market, 45 to 54 balanced, 28 to 44 a buyer's market, 27 and below a strong buyer's market. The lower the score, the more room to negotiate.")),
           (T(zh, "一年预测准吗？", "How far can I trust the one-year forecast?"),
            T(zh, "这是 Zillow 对典型房价未来 12 个月涨跌的预测，每月更新，只能当方向参考。房价受利率影响很大，利率变了，预测也会跟着改。",
              "It is Zillow's forecast for the typical home value over the next 12 months, revised monthly. Treat it as a direction, not a promise: when mortgage rates move, it moves too.")),
           (T(zh, "“需要年收入”怎么算的？", "How is “income needed” worked out?"),
            T(zh, f"按首付两成、30 年房贷利率 {d['mort_last'][1]:.2f}% 买当地典型房，月供加房产税和保险不超过税前收入的 28%。想按自己的收入算，用“我能买哪里”。",
              f"Buying the typical local home with 20% down at {d['mort_last'][1]:.2f}% over 30 years, with payment, property tax and insurance within 28% of pre-tax income. To use your own numbers, see “What can I buy”."))]
    return close(h, zh, lang, p, path, title, lede, d, qas, src_line(zh, d), dict(page="compare"))


def pages(d, detail, zp):
    cs = write_data(d, detail, zp)
    vs = verdicts(d, cs)
    made = []
    for lang in ("zh", "en"):
        made += [page_afford(lang, d, cs), page_rent(lang, d, cs, vs), page_compare(lang, d, cs)]
    return made, {c["s"]: c for c in cs}, vs


# ---------------------------------------------------------------- pieces for the older pages
def hub_html(zh, p, d):
    """three questions, then who is hot, cold, rising and falling among the 100 largest metros"""
    h = f'<div class="rt-ask">' + "".join(f'<a href="{p}{u}"><b>{a}</b><span>{b}</span></a>' for u, a, b in (
        (TOOLS[0], T(zh, "我能买哪里 →", "What can I buy →"), T(zh, "填收入和现金，看全美哪些城市买得起", "Your income and cash against every US metro")),
        (TOOLS[1], T(zh, "买还是租 →", "Rent or buy →"), T(zh, "选城市，算住几年买房才划算", "How long to stay before buying wins, city by city")),
        (TOOLS[2], T(zh, "城市对比 →", "Compare cities →"), T(zh, "最多 4 个城市，房价、租金、税一起比", "Values, rents and taxes, up to four side by side")))) + "</div>"
    big = [m for m in d["metros"] if (m[3] or 9999) <= 100]
    ht, fc = [m for m in big if m[16] is not None], [m for m in big if m[17] is not None]
    hv, hy = d["heat"][1], d["heat"][2]
    mon = month_label(d["heat"][0], zh)
    end = month_label(d["fc"][0], zh)

    def lst(items, f):
        return "<ol class=re-ol>" + "".join(f'<li><span><a href="{p}/realestate/metros/{m[12]}/">{esc(metro_name(m, zh))}</a></span><b>{f(m)}</b></li>' for m in items) + "</ol>"
    warm = lambda m: str(m[16])  # noqa: E731
    fore = lambda m: f'<em class="{cls(m[17])}">{pct(m[17])}</em>'  # noqa: E731
    h += h2(T(zh, "市场冷热和一年预测", "Market heat and the year ahead"),
            T(zh, f"全美冷热指数 {hv}（{mon}，一年前 {hy}），属于{heat_name(hv, zh)}；Zillow 预测到 {end} 全美典型房价 {pct(d['fc'][1])}。下面是前 100 大都市区。",
              f"The US heat index is {hv} ({mon}; {hy} a year earlier), a {heat_name(hv, zh)}. Zillow expects the typical US home to change {pct(d['fc'][1])} by {end}. Below, the 100 largest metros."))
    h += ('<div class="re-four re-lists">'
          f'<div class="re-card"><h3>{T(zh, "最热，卖家强势", "Hottest, sellers in charge")}</h3>{lst(sorted(ht, key=lambda m: -m[16])[:8], warm)}</div>'
          f'<div class="re-card"><h3>{T(zh, "最冷，买家好还价", "Coldest, room to negotiate")}</h3>{lst(sorted(ht, key=lambda m: m[16])[:8], warm)}</div>'
          f'<div class="re-card"><h3>{T(zh, "预测涨得最多", "Forecast to rise most")}</h3>{lst(sorted(fc, key=lambda m: -m[17])[:8], fore)}</div>'
          f'<div class="re-card"><h3>{T(zh, "预测跌得最多", "Forecast to fall most")}</h3>{lst(sorted(fc, key=lambda m: m[17])[:8], fore)}</div></div>')
    return h


def metro_html(zh, p, d, m, det, nm, c, v):
    """what it takes to buy here, whether renting wins, and how the market leans"""
    h, rate, sl = "", d["mort_last"][1], m[12]
    if c and c["tax"]:
        mo = monthly(c["hv"], 0.2 * c["hv"], rate, c["tax"])
        need = income_needed(c["hv"], rate, c["tax"])
        s = T(zh, f"按今天 {rate:.2f}% 的房贷利率、首付两成，买一套 {usd(c['hv'])} 的典型房，月供、房产税和保险每月约 <b>{usd(round(mo, -1))}</b>，税前年收入要到 <b>{usd(round(need, -2))}</b> 才比较稳妥。当地家庭收入中位数是 {usd(c['inc'])}。",
              f"At today's {rate:.2f}% mortgage rate with 20% down, a typical {usd(c['hv'])} home costs about <b>{usd(round(mo, -1))}</b> a month in payment, property tax and insurance, which takes a pre-tax income of <b>{usd(round(need, -2))}</b> to carry comfortably. The local median household income is {usd(c['inc'])}.")
        if v:
            s += T(zh, f"换成租，典型{dict(s='独立屋', c='公寓', a='')[v['k']]}月租 {usd(v['r'])}；" + (f"住满 <b>{v['year']} 年</b>以上，买才比租划算。" if v["year"] else "按默认假设，<b>30 年内都是租更划算</b>。"),
                   f" Rent for a typical {dict(s='house', c='apartment', a='home')[v['k']]} is {usd(v['r'])}; " + (f"buying beats renting if you stay <b>{v['year']} years</b> or more." if v["year"] else "on the default assumptions <b>renting stays ahead for 30 years</b>."))
        h += h2(T(zh, f"在{esc(nm)}买得起吗", f"Can you afford {esc(nm)}?")) + f'<p class="zx-need">{s}</p>'
        h += (f'<p class="rt-links"><a href="{p}{TOOLS[0]}">{T(zh, "按我的收入算 →", "Use my income →")}</a>' + (f'<a href="{p}{TOOLS[1]}?city={sl}">{T(zh, "买还是租，改成我的数字 →", "Rent or buy, with my numbers →")}</a>' if v else "")
              + f'<a href="{p}{TOOLS[2]}?c={sl}">{T(zh, "和别的城市对比 →", "Compare with another city →")}</a></p>')
    ht, fc = det["heat"], m[17]
    if ht:
        def kp(label, big, sub, k=""):
            return f'<div><small>{label}</small><b class="{k}">{big}</b><span>{sub}</span></div>'
        h += h2(T(zh, "市场冷热", "How hot is the market"), T(zh, "冷热指数 0 到 100，越低买家越好还价。", "Heat runs from 0 to 100; the lower it is, the more room buyers have."))
        h += '<div class="re-kp">' + kp(T(zh, "冷热指数", "Heat index"), ht[1], f'{heat_name(ht[1], zh)}{"" if ht[2] is None else T(zh, f" · 一年前 {ht[2]}", f" · {ht[2]} a year ago")}')
        if fc is not None:
            h += kp(T(zh, "未来一年预测", "One-year forecast"), pct(fc), T(zh, f"全美 {pct(d['fc'][1])}，到 {month_label(d['fc'][0], zh)}", f"US {pct(d['fc'][1])}, to {month_label(d['fc'][0], zh)}"), cls(fc))
        if det["stl"]:
            h += kp(T(zh, "成交价 ÷ 挂牌价", "Sale price ÷ list price"), f'{det["stl"][1]:.1f}%', T(zh, "低于 100% 说明多数能还价" if det["stl"][1] < 100 else "高于 100% 说明常要加价", "under 100% means buyers get discounts" if det["stl"][1] < 100 else "over 100% means bidding up"))
        if det["above"]:
            h += kp(T(zh, "加价成交的占比", "Sold above list"), f'{det["above"][1]:.0f}%', T(zh, f"一年前 {det['above'][2]:.0f}%", f"{det['above'][2]:.0f}% a year ago") if det["above"][2] is not None else month_label(det["above"][0], zh))
        if c and c["tax"]:
            a = det["acs"]
            h += kp(T(zh, "房产税", "Property tax"), f'{c["tax"]:.2f}%', T(zh, f"中位数每年 {usd(a[1])}{' 以上' if c['top'] else ''}", f"median {usd(a[1])}{'+' if c['top'] else ''} a year"))
        h += "</div>"
    return h
