"""US real estate ("房地产"): /realestate/, /realestate/map/, /realestate/metros/
and their /zh/ mirrors.

    python scripts/gen_realestate.py [--force]

- Price index: S&P Cotality Case-Shiller (national, 20-city composite and the
  20 metros), via FRED. The best-known US house price index, so the site
  uses it rather than inventing its own.
- Homes for sale: Realtor.com Economic Research inventory data (monthly,
  every ZIP, county and metro): median listing price, price per square foot,
  active listings, days on market, share of listings with a price cut.
- Mortgage rate: Freddie Mac PMMS 30-year fixed (FRED MORTGAGE30US).
- Affordability: the monthly payment on the median sale price (Census/HUD,
  FRED MSPUS) with 20% down at the 30-year rate, as a share of median
  household income (Census, FRED MEHOINUSA646N). Income is annual and lags a
  year; later quarters use the latest year's income and are marked.

The map needs ZIP centroids (Census 2024 ZCTA gazetteer, data/zcta_centroids.csv)
and county outlines (us-atlas counties-10m, assets/us-counties-10m.json);
both are static and committed.

Writes data/realestate.json, data/re-county.json, data/re-zip.json and the
six pages. Skips everything when no source has a newer month (pass --force
to rebuild anyway), so the daily CI run commits only when data changes.
"""
import concurrent.futures as cf
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_realestate"]
import gen_home as gh  # noqa: E402
import tools_ui as ui  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
RDC = "https://econdata.s3-us-west-2.amazonaws.com/Reports/Core/"
ZILLOW = "https://files.zillowstatic.com/research/public_csvs/"
ZHVI = ZILLOW + "zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"   # typical home value
ZORI = ZILLOW + "zori/Metro_zori_uc_sfrcondomfr_sm_month.csv"                    # typical rent
SITE = "https://zxcapitalgroup.com"

# Case-Shiller 20-city composite members (seasonally adjusted series)
CS_METROS = [
    ("NYXRSA", "纽约", "New York"), ("LXXRSA", "洛杉矶", "Los Angeles"), ("CHXRSA", "芝加哥", "Chicago"),
    ("DAXRSA", "达拉斯", "Dallas"), ("WDXRSA", "华盛顿", "Washington"), ("MIXRSA", "迈阿密", "Miami"),
    ("ATXRSA", "亚特兰大", "Atlanta"), ("BOXRSA", "波士顿", "Boston"), ("PHXRSA", "凤凰城", "Phoenix"),
    ("SFXRSA", "旧金山", "San Francisco"), ("DEXRSA", "底特律", "Detroit"), ("SEXRSA", "西雅图", "Seattle"),
    ("MNXRSA", "明尼阿波利斯", "Minneapolis"), ("SDXRSA", "圣地亚哥", "San Diego"), ("TPXRSA", "坦帕", "Tampa"),
    ("DNXRSA", "丹佛", "Denver"), ("POXRSA", "波特兰", "Portland"), ("CRXRSA", "夏洛特", "Charlotte"),
    ("LVXRSA", "拉斯维加斯", "Las Vegas"), ("CEXRSA", "克利夫兰", "Cleveland"),
]
CS_SLUG = {"NYXRSA": "new-york-ny", "LXXRSA": "los-angeles-ca", "CHXRSA": "chicago-il", "DAXRSA": "dallas-tx",
           "WDXRSA": "washington-dc", "MIXRSA": "miami-fl", "ATXRSA": "atlanta-ga", "BOXRSA": "boston-ma",
           "PHXRSA": "phoenix-az", "SFXRSA": "san-francisco-ca", "DEXRSA": "detroit-mi", "SEXRSA": "seattle-wa",
           "MNXRSA": "minneapolis-mn", "SDXRSA": "san-diego-ca", "TPXRSA": "tampa-fl", "DNXRSA": "denver-co",
           "POXRSA": "portland-or", "CRXRSA": "charlotte-nc", "LVXRSA": "las-vegas-nv", "CEXRSA": "cleveland-oh"}
OTHER = ["CSUSHPINSA", "SPCS20RSA", "MORTGAGE30US", "MSPUS", "MEHOINUSA646N", "CPIAUCSL"]

# Chinese names for the larger metros (matched on the first city of the CBSA title)
METRO_ZH = {
    "New York": "纽约", "Los Angeles": "洛杉矶", "Chicago": "芝加哥", "Dallas": "达拉斯", "Houston": "休斯顿",
    "Washington": "华盛顿", "Philadelphia": "费城", "Miami": "迈阿密", "Atlanta": "亚特兰大", "Boston": "波士顿",
    "Phoenix": "凤凰城", "San Francisco": "旧金山", "Riverside": "河滨", "Detroit": "底特律", "Seattle": "西雅图",
    "Minneapolis": "明尼阿波利斯", "San Diego": "圣地亚哥", "Tampa": "坦帕", "Denver": "丹佛", "Baltimore": "巴尔的摩",
    "St. Louis": "圣路易斯", "Orlando": "奥兰多", "Charlotte": "夏洛特", "San Antonio": "圣安东尼奥", "Portland": "波特兰",
    "Sacramento": "萨克拉门托", "Pittsburgh": "匹兹堡", "Austin": "奥斯汀", "Las Vegas": "拉斯维加斯",
    "Cincinnati": "辛辛那提", "Kansas City": "堪萨斯城", "Columbus": "哥伦布", "Indianapolis": "印第安纳波利斯",
    "Cleveland": "克利夫兰", "San Jose": "圣何塞", "Nashville": "纳什维尔", "Virginia Beach": "弗吉尼亚海滩",
    "Providence": "普罗维登斯", "Jacksonville": "杰克逊维尔", "Milwaukee": "密尔沃基", "Raleigh": "罗利",
    "Oklahoma City": "俄克拉荷马城", "Memphis": "孟菲斯", "Richmond": "里士满", "Louisville": "路易斯维尔",
    "New Orleans": "新奥尔良", "Salt Lake City": "盐湖城", "Hartford": "哈特福德", "Buffalo": "布法罗",
    "Birmingham": "伯明翰", "Urban Honolulu": "檀香山", "Rochester": "罗切斯特", "Tucson": "图森", "Fresno": "弗雷斯诺",
    "Tulsa": "塔尔萨", "Omaha": "奥马哈", "Bridgeport": "布里奇波特", "Albuquerque": "阿尔伯克基",
    "Boise City": "博伊西", "Albany": "奥尔巴尼", "Bakersfield": "贝克斯菲尔德", "Knoxville": "诺克斯维尔",
    "El Paso": "埃尔帕索", "Greenville": "格林维尔", "Baton Rouge": "巴吞鲁日", "Allentown": "阿伦敦",
    "Oxnard": "奥克斯纳德", "Columbia": "哥伦比亚", "Charleston": "查尔斯顿", "Cape Coral": "珊瑚角",
    "North Port": "北港", "Madison": "麦迪逊", "Des Moines": "得梅因", "Durham": "达勒姆", "Ann Arbor": "安娜堡",
    "Santa Rosa": "圣罗莎", "Santa Cruz": "圣克鲁斯", "Naples": "那不勒斯", "Boulder": "博尔德",
}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def get(url, tries=3, timeout=90):
    # FRED stalls on some custom User-Agents; the library default goes through
    for i in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=timeout).read().decode("utf-8")
        except Exception as e:  # noqa: BLE001
            log("retry", url[-40:], e)
            time.sleep(3 * (i + 1))
    raise RuntimeError("failed: " + url)


def fred(sid):
    out = []
    for line in get(FRED + sid).splitlines()[1:]:
        d, _, v = line.partition(",")
        try:
            out.append((d, float(v)))
        except ValueError:
            pass
    return out


def rdc(name):
    rows = list(csv.DictReader(io.StringIO(get(RDC + name, timeout=180))))
    first = next(iter(rows[0]))
    return [r for r in rows if (r.get(first) or "")[:1].isdigit()]


def num(x, k=1.0, nd=None):
    try:
        v = float(x) * k
    except (TypeError, ValueError):
        return None
    if math.isnan(v):
        return None
    return round(v, nd) if nd is not None else round(v)


def title_place(s):
    if "," not in s:
        return s.title()
    a, b = s.rsplit(",", 1)
    return a.strip().title() + ", " + b.strip().upper()


def ym(d):
    return d[:7]


def principal(title):
    """'Seattle-Tacoma-Bellevue, WA' -> ('Seattle', 'WA')"""
    cities, _, st = title.rpartition(",")
    city = cities.replace("/", "-").split("-")[0].strip()
    return city, st.strip().split("-")[0]


def metro_slug(title):
    city, st = principal(title)
    return re.sub(r"[^a-z0-9]+", "-", f"{city}-{st}".lower()).strip("-")  # same as fetch_metro_images.slug


def zkey(title):
    c, st = principal(title)
    return f"{c}, {st}".lower()


def zillow(url):
    """{'seattle, wa': [('2000-01', 250000), ...], 'united states': [...]}"""
    rows = list(csv.reader(io.StringIO(get(url, timeout=180))))
    head = rows[0]
    cols = [i for i, h in enumerate(head) if h[:2] in ("19", "20")]
    out = {}
    for r in rows[1:]:
        out[r[2].lower()] = [(head[i][:7], round(float(r[i]))) for i in cols if r[i]]
    return out


def ratio(hv, rv):
    """price-to-rent: home value / a year's rent, over the months both exist"""
    h = dict(hv)
    return [(m, round(h[m] / (v * 12), 1)) for m, v in rv if m in h and v]


# ---------------------------------------------------------------- data
def collect():
    ids = [s for s, *_ in CS_METROS] + OTHER
    with cf.ThreadPoolExecutor(8) as ex:
        F = dict(zip(ids, ex.map(fred, ids)))
    with cf.ThreadPoolExecutor(4) as ex:
        names = ["RDC_Inventory_Core_Metrics_Country_History.csv", "RDC_Inventory_Core_Metrics_Metro.csv",
                 "RDC_Inventory_Core_Metrics_County.csv", "RDC_Inventory_Core_Metrics_Zip.csv"]
        us_h, metro, county, zips = ex.map(rdc, names)
    with cf.ThreadPoolExecutor(3) as ex:
        zv_f = ex.submit(zillow, ZHVI)
        zr_f = ex.submit(zillow, ZORI)
        mh_f = ex.submit(rdc, "RDC_Inventory_Core_Metrics_Metro_History.csv")
        zv, zr, mh = zv_f.result(), zr_f.result(), mh_f.result()
    hist = {}
    for r in mh:
        hist.setdefault(r["cbsa_code"], []).append([f"{r['month_date_yyyymm'][:4]}-{r['month_date_yyyymm'][4:]}",
                                                    num(r["median_listing_price"]), num(r["active_listing_count"]),
                                                    num(r["median_days_on_market"]), num(r["price_reduced_share"], 100, 1)])
    for v in hist.values():
        v.sort()
    log({k: (len(v), v[-1]) for k, v in F.items()})

    cpi = {ym(d): v for d, v in F["CPIAUCSL"]}
    cpi_last = F["CPIAUCSL"][-1][1]
    us = [(ym(d), v) for d, v in F["CSUSHPINSA"]]
    # real index: in today's prices, using the latest CPI (the last index month
    # can be later than the last CPI month; use the nearest earlier CPI)
    real, last_c = [], None
    for m, v in us:
        last_c = cpi.get(m, last_c)
        if last_c:
            real.append((m, round(v * cpi_last / last_c, 2)))
    mort_w = F["MORTGAGE30US"]
    by_m = {}
    for d, v in mort_w:
        by_m.setdefault(ym(d), []).append(v)
    mort_m = [(m, round(sum(v) / len(v), 2)) for m, v in sorted(by_m.items())]
    yago = [v for d, v in mort_w if d <= (dt.date.fromisoformat(mort_w[-1][0]) - dt.timedelta(days=364)).isoformat()]

    # affordability, quarterly
    inc = {int(d[:4]): v for d, v in F["MEHOINUSA646N"]}
    inc_last = max(inc)
    aff = []
    for d, price in F["MSPUS"]:
        y, mo = int(d[:4]), int(d[5:7])
        if y < 1984:
            continue
        rates = [v for m, v in mort_m if (int(m[:4]), int(m[5:7])) in {(y, mo), (y, mo + 1), (y, mo + 2)}]
        if not rates:
            continue
        r = sum(rates) / len(rates) / 1200
        pmt = price * 0.8 * r / (1 - (1 + r) ** -360)
        income = inc.get(y, inc[inc_last])
        aff.append((ym(d), round(pmt * 12 / income * 100, 1), round(pmt), round(price), round(sum(rates) / len(rates), 2),
                    1 if y > inc_last else 0))

    def r_us(r):
        return [f"{r['month_date_yyyymm'][:4]}-{r['month_date_yyyymm'][4:]}", num(r["median_listing_price"]),
                num(r["active_listing_count"]), num(r["median_days_on_market"]),
                num(r["price_reduced_share"], 100, 1), num(r["median_listing_price_per_square_foot"]),
                num(r["new_listing_count"])]
    rdc_us = sorted(r_us(r) for r in us_h if (r.get("country") or "").lower().startswith("united"))

    month = max(r["month_date_yyyymm"] for r in zips)
    rdc_month = f"{month[:4]}-{month[4:]}"

    def m_row(r):
        title = r["cbsa_title"]
        first = title.split(",")[0].split("-")[0].strip()
        k = zkey(title)
        hv, rv = zv.get(k) or [], zr.get(k) or []
        rt = ratio(hv, rv)
        return [r["cbsa_code"], title, METRO_ZH.get(first, ""), num(r.get("HouseholdRank")), num(r["median_listing_price"]),
                num(r["median_listing_price_yy"], 100, 1), num(r["median_listing_price_per_square_foot"]),
                num(r["active_listing_count"]), num(r["active_listing_count_yy"], 100, 1), num(r["median_days_on_market"]),
                num(r["price_reduced_share"], 100, 1), num(r["pending_ratio"], 1, 2),
                metro_slug(title), rv[-1][1] if rv else None, rt[-1][1] if rt else None]
    metros = sorted((m_row(r) for r in metro if num(r["median_listing_price"])), key=lambda x: x[3] or 9999)
    seen = {}
    for m in metros:  # two metros could share a slug: the smaller one gets its CBSA code
        if m[12] in seen:
            m[12] += "-" + m[0]
        seen[m[12]] = 1
    detail = {}
    for m in metros:
        k = zkey(m[1])
        hv, rv = zv.get(k) or [], zr.get(k) or []
        detail[m[0]] = dict(zhvi=hv, zori=rv, ratio=ratio(hv, rv), hist=hist.get(m[0], []))
    us_z = dict(zhvi=zv["united states"], zori=zr["united states"], ratio=ratio(zv["united states"], zr["united states"]))

    # map: [price, $/sqft, price yoy %, days on market, active, active yoy %, price-cut share %, name]
    def cells(r):
        return [num(r["median_listing_price"]), num(r["median_listing_price_per_square_foot"]),
                num(r["median_listing_price_yy"], 100, 1), num(r["median_days_on_market"]),
                num(r["active_listing_count"]), num(r["active_listing_count_yy"], 100, 1),
                num(r["price_reduced_share"], 100, 1)]
    cty = {}
    for r in county:
        if num(r["median_listing_price"]):
            cty[r["county_fips"].zfill(5)] = cells(r) + [title_place(r["county_name"])]
    cent = {}
    for row in csv.DictReader(open(os.path.join(ROOT, "data", "zcta_centroids.csv"), encoding="utf-8")):
        cent[row["zip"]] = (float(row["lat"]), float(row["lon"]))
    zp = []
    for r in zips:
        z = r["postal_code"].zfill(5)
        if z in cent and num(r["median_listing_price"]):
            zp.append([z, cent[z][0], cent[z][1]] + cells(r) + [title_place(r["zip_name"])])

    cs = dict(us=us, real=real, c20=[(ym(d), round(v, 2)) for d, v in F["SPCS20RSA"]],
              m={sid: [(ym(d), round(v, 2)) for d, v in F[sid]] for sid, *_ in CS_METROS})
    d = dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), cs=cs, mort=mort_m,
             mort_last=list(mort_w[-1]), mort_yago=yago[-1] if yago else None, aff=aff, inc_last=inc_last,
             rdc_us=rdc_us, rdc_month=rdc_month, metros=metros, zmonth=us_z["zhvi"][-1][0],
             zus=dict(zhvi=us_z["zhvi"][-1][1], zori=us_z["zori"][-1][1], ratio=us_z["ratio"][-1][1]))
    d["sig"] = hashlib.md5(json.dumps([us[-1], mort_w[-1], rdc_month, aff[-1], cs["c20"][-1], d["zmonth"], 2]).encode()).hexdigest()[:12]
    log(f"CS {us[-1]}  mortgage {mort_w[-1]}  RDC {rdc_month}  metros {len(metros)} counties {len(cty)} zips {len(zp)}")
    return d, cty, zp, detail, us_z


# ---------------------------------------------------------------- helpers
def T(zh, a, b):
    return a if zh else b


def pct(v, d=1):
    if v is None:
        return "—"
    return f"{0:.{d}f}%" if abs(v) < 0.5 * 10 ** -d else f"{v:+.{d}f}%"


def cls(v):
    return "re-up" if (v or 0) > 0.05 else "re-dn" if (v or 0) < -0.05 else "re-fl"


def usd(v):
    return "—" if v is None else f"${v:,.0f}"


def wan(v):
    """$402,500 -> 40.3 万美元"""
    return f"{v / 1e4:,.1f} 万美元"


def month_label(m, zh):
    y, mo = int(m[:4]), int(m[5:7])
    return f"{y} 年 {mo} 月" if zh else dt.date(y, mo, 1).strftime("%b %Y")


def chg(series, back):
    """percentage change over `back` observations"""
    if len(series) <= back:
        return None
    a, b = series[-1 - back][1], series[-1][1]
    return (b / a - 1) * 100


def spark(vals, w=110, h=28):
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = " ".join(f"{2 + i * (w - 4) / (len(vals) - 1):.1f},{2 + (hi - v) / rng * (h - 4):.1f}" for i, v in enumerate(vals))
    c = "re-up" if vals[-1] >= vals[0] else "re-dn"
    return f'<svg class="re-sp {c}" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true"><polyline points="{pts}"/></svg>'


def header(zh, p, path, title, lede, meta, crumb_mid=None):
    bc = f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> '
    if crumb_mid:
        bc += f'<a href="{p}/realestate/">{T(zh, "美国房地产", "US real estate")}</a> <span>/</span> '
    bc += f'<span style="color:var(--t)">{title}</span>'
    return (f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div>'
            f'<h1>{title}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')


def subnav(zh, p, cur):
    items = [("/realestate/", T(zh, "房价指数", "Price index")), ("/realestate/map/", T(zh, "在售房价地图", "For-sale map")),
             ("/realestate/metros/", T(zh, "城市排行", "Metro ranking"))]
    return '<nav class="re-tabs">' + "".join(
        f'<a href="{p}{h}"{" class=on" if h == cur else ""}>{n}</a>' for h, n in items) + "</nav>"


def h2(t, sub="", id_=""):
    s = f'<p class="tcap" style="margin:0 2px 12px">{sub}</p>' if sub else ""
    i = f' id="{id_}"' if id_ else ""
    return f'<h2{i} class="re-h2">{t}</h2>{s}'


def finish(h, lang, path, ld, js="", data=None):
    out = gh.close(h, lang, ld)
    if data is not None or js:
        out = out.replace("</body>", "<script>var RE=" + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
                          + f';</script><script src="{asset("re-chart.js", CHART_JS)}"></script><script>' + js + "</script></body>")
    g.page(path.lstrip("/") + "index.html", out)
    return path


_ASSET = {}


def asset(name, text):
    """write /assets/<name> once per run and return its versioned URL"""
    if name not in _ASSET:
        open(os.path.join(ROOT, "assets", name), "w", encoding="utf-8", newline="\n").write(text)
        _ASSET[name] = f"/assets/{name}?v={hashlib.md5(text.encode()).hexdigest()[:8]}"
    return _ASSET[name]


def shell(zh, lang, title, desc, path, extra_head="", current=None):
    h = gh.shell(lang, title, desc[:155], path, current or (path[3:] if zh else path))
    return h.replace("</head>", f'<link rel="stylesheet" href="{asset("re.css", ui.CSS + CSS + METRO_CSS)}">{extra_head}</head>')


SRC = ("数据：S&P Cotality Case-Shiller（经 FRED）、Realtor.com、Freddie Mac、美国人口普查局",
       "Data: S&P Cotality Case-Shiller (via FRED), Realtor.com, Freddie Mac, US Census Bureau")


# ---------------------------------------------------------------- hub
def page_hub(lang, d):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/realestate/"
    us, c20, real = d["cs"]["us"], d["cs"]["c20"], d["cs"]["real"]
    yoy, yoy20 = chg(us, 12), chg(c20, 12)
    peak = max(v for _, v in us)
    ru = d["rdc_us"]
    ru_last, ru_y = ru[-1], (ru[-13] if len(ru) > 12 else None)
    lp_yoy = (ru_last[1] / ru_y[1] - 1) * 100 if ru_y and ru_y[1] else None
    act_yoy = (ru_last[2] / ru_y[2] - 1) * 100 if ru_y and ru_y[2] else None
    md, mv = d["mort_last"]
    mbp = round((mv - d["mort_yago"]) * 100) if d["mort_yago"] else None
    aff = d["aff"][-1]
    csm = month_label(us[-1][0], zh)
    title = T(zh, "美国房价指数", "US house prices")
    lede = T(zh, f"美国房价看 Case-Shiller 指数：全美指数 {csm} 为 {us[-1][1]:.1f}，同比 {pct(yoy)}。下面是 1987 年以来的走势、扣除通胀后的实际房价、20 个大城市的涨跌、房贷利率与购房负担，以及在售房源的价格、库存和降价情况。",
             f"The S&P Cotality Case-Shiller national index stood at {us[-1][1]:.1f} in {csm}, {pct(yoy)} on a year earlier. Below: the trend since 1987, prices after inflation, the 20 big cities, mortgage rates and affordability, and what homes for sale are listed at.")
    h = shell(zh, lang, T(zh, f"美国房价指数（Case-Shiller）最新走势：全美与 20 大城市房价、房贷利率、购房负担 | 珍兴资本",
                          "US house price index (Case-Shiller): national and 20-city trends, mortgage rates, affordability | ZX Capital"),
              lede, path)
    h += f'<div class="hx zt re {"re-cn" if zh else "re-en"}">'
    h += header(zh, p, path, title, lede, T(zh, "更新于 ", "Updated ") + d["updated"][:10] + " · " + T(zh, *SRC))
    h += subnav(zh, p, "/realestate/")

    def kp(label, big, sub, c=""):
        return f'<div><small>{label}</small><b class="{c}">{big}</b><span>{sub}</span></div>'
    h += '<div class="re-kp">'
    h += kp(T(zh, "全美房价指数 · Case-Shiller", "National index · Case-Shiller"), f"{us[-1][1]:.1f}",
            T(zh, f"同比 <em class={cls(yoy)}>{pct(yoy)}</em> · {csm}", f"<em class={cls(yoy)}>{pct(yoy)}</em> y/y · {csm}"))
    h += kp(T(zh, "20 城综合指数同比", "20-city composite, y/y"), pct(yoy20), T(zh, f"距历史高点 {pct((us[-1][1] / peak - 1) * 100)}（全美）", f"national {pct((us[-1][1] / peak - 1) * 100)} from its peak"), cls(yoy20))
    h += kp(T(zh, "全美挂牌中位价", "Median listing price"), wan(ru_last[1]) if zh else usd(ru_last[1]),
            T(zh, f"同比 <em class={cls(lp_yoy)}>{pct(lp_yoy)}</em> · {month_label(ru_last[0], zh)}", f"<em class={cls(lp_yoy)}>{pct(lp_yoy)}</em> y/y · {month_label(ru_last[0], zh)}"))
    h += kp(T(zh, "30 年固定房贷利率", "30-year mortgage rate"), f"{mv:.2f}%",
            T(zh, f"比一年前 {mbp:+d} 个基点 · {md[5:]}", f"{mbp:+d} bp on a year ago · {md[5:]}") if mbp is not None else md)
    h += kp(T(zh, "月供占家庭收入", "Payment / income"), f"{aff[1]:.1f}%",
            T(zh, f"中位价房、首付两成 · {aff[0][:4]}Q{(int(aff[0][5:7]) + 2) // 3}", f"median home, 20% down · {aff[0][:4]}Q{(int(aff[0][5:7]) + 2) // 3}"))
    h += "</div>"

    h += h2(T(zh, "Case-Shiller 全美房价指数", "Case-Shiller national index"),
            T(zh, "2000 年 1 月 = 100，未经季节调整。切换“扣除通胀”看按今天物价折算的实际房价。", "January 2000 = 100, not seasonally adjusted. Switch to “after inflation” for the index in today's prices."))
    h += ('<div class="re-card"><div class="re-ctl" data-for="c-us">'
          f'<span class="re-seg" data-k="mode"><button data-v="n" class="on">{T(zh, "名义", "Nominal")}</button><button data-v="r">{T(zh, "扣除通胀", "After inflation")}</button></span>'
          '<span class="re-seg" data-k="range"><button data-v="5">5Y</button><button data-v="10">10Y</button><button data-v="20">20Y</button><button data-v="0" class="on">' + T(zh, "全部", "All") + '</button></span>'
          '</div><div id="c-us" class="re-ch"></div></div>')

    h += h2(T(zh, "房价同比涨幅", "Year-on-year change"), T(zh, "全美指数与 20 城综合指数，对比 12 个月前。", "National index and the 20-city composite against twelve months earlier."))
    h += '<div class="re-card"><div class="re-ctl" data-for="c-yoy"><span class="re-seg" data-k="range"><button data-v="10" class="on">10Y</button><button data-v="20">20Y</button><button data-v="0">' + T(zh, "全部", "All") + '</button></span></div><div id="c-yoy" class="re-ch"></div></div>'

    # 20 cities
    rows = []
    for sid, czh, cen in CS_METROS:
        s = d["cs"]["m"][sid]
        pk = max(v for _, v in s)
        rows.append((czh if zh else cen, s[-1][1], chg(s, 1), chg(s, 12), chg(s, 60), (s[-1][1] / pk - 1) * 100, [v for _, v in s[-120:]], sid))
    rows.sort(key=lambda r: -(r[3] or -99))
    h += h2(T(zh, "20 大城市房价", "The 20 cities"), T(zh, f"Case-Shiller 各城市指数（季节调整），{csm}。点表头排序，点城市名在上图对比。", f"Case-Shiller metro indexes (seasonally adjusted), {csm}. Click a heading to sort, a city to plot it above."), "cities")
    head = T(zh, ["城市", "指数", "月环比", "同比", "5 年涨幅", "距历史高点", "近 10 年"], ["City", "Index", "1 mo", "1 yr", "5 yr", "From peak", "Last 10 years"])
    h += '<div class="ut re-t re-sort"><table><thead><tr>' + "".join(f'<th data-i="{i}">{x}</th>' for i, x in enumerate(head)) + "</tr></thead><tbody>"
    for nm, v, m1, y1, y5, fp, sp, sid in rows:
        h += (f'<tr data-sid="{sid}"><td data-v="{esc(nm)}"><a href="#c-us" class="re-pick">{esc(nm)}</a> <a class="re-go1" href="{p}/realestate/metros/{CS_SLUG[sid]}/" title="{T(zh, "城市页", "City page")}">↗</a></td><td data-v="{v}">{v:.1f}</td>'
              f'<td data-v="{m1 or 0:.3f}" class="{cls(m1)}">{pct(m1)}</td><td data-v="{y1 or 0:.3f}" class="{cls(y1)}">{pct(y1)}</td>'
              f'<td data-v="{y5 or 0:.3f}" class="{cls(y5)}">{pct(y5)}</td><td data-v="{fp:.3f}" class="{cls(fp)}">{pct(fp)}</td><td>{spark(sp)}</td></tr>')
    h += "</tbody></table></div>"

    h += h2(T(zh, "房贷利率与购房负担", "Mortgage rates and affordability"),
            T(zh, f"左：30 年固定房贷利率（Freddie Mac 周度调查，按月平均）。右：买一套中位价新房（首付 20%、30 年期）的月供占家庭收入中位数的比例；{d['inc_last']} 年以后的收入沿用 {d['inc_last']} 年数据。",
              f"Left: the 30-year fixed rate (Freddie Mac weekly survey, monthly average). Right: the monthly payment on a median-priced home (20% down, 30 years) as a share of median household income; quarters after {d['inc_last']} use {d['inc_last']} income."))
    h += ('<div class="re-two"><div class="re-card"><div id="c-mort" class="re-ch sm"></div></div>'
          '<div class="re-card"><div id="c-aff" class="re-ch sm"></div></div></div>')

    h += h2(T(zh, "在售房源", "Homes for sale"),
            T(zh, f"Realtor.com 全美月度数据，最新 {month_label(ru_last[0], zh)}。降价房源占比越高、在售天数越长，说明卖方越难卖。",
              f"Realtor.com national monthly data, latest {month_label(ru_last[0], zh)}. More price cuts and longer days on market mean sellers are struggling."))
    h += '<div class="re-four">' + "".join(f'<div class="re-card"><div id="{i}" class="re-ch xs"></div></div>' for i in ("c-lp", "c-act", "c-dom", "c-cut")) + "</div>"

    h += ('<div class="re-go">'
          f'<a href="{p}/realestate/map/"><b>{T(zh, "在售房价地图 →", "For-sale price map →")}</b><span>{T(zh, "全美 3,000 多个县、2.8 万个邮编的挂牌中位价、每平方英尺价格、同比、降价占比，可缩放到街区。", "Median listing price, price per square foot, year-on-year change and price cuts for 3,000+ counties and 28,000 ZIP codes; zoom to the neighbourhood.")}</span></a>'
          f'<a href="{p}/realestate/metros/"><b>{T(zh, "城市房价排行 →", "Metro ranking →")}</b><span>{T(zh, f"{len(d['metros'])} 个都市区按挂牌价、涨跌、库存、在售天数排序。", f"{len(d['metros'])} metro areas sorted by listing price, change, inventory and days on market.")}</span></a></div>')

    best = max(rows, key=lambda r: r[3] or -99)
    worst = min(rows, key=lambda r: r[3] or 99)
    qas = [(T(zh, "美国房价指数看哪个？", "Which US house price index should I watch?"),
            T(zh, "最常引用的是标普 Case-Shiller 房价指数（2025 年起叫 S&P Cotality Case-Shiller）。它用同一套房子的重复成交价计算，剔除了房屋结构变化的影响，有全美、10 城、20 城和 20 个城市的分项。缺点是滞后两个月左右，所以本页同时给出 Realtor.com 的在售挂牌价，反映的是当下卖家的要价。",
              "The most quoted is the S&P Cotality Case-Shiller index. It is built from repeat sales of the same homes, so changes in the mix of homes sold do not move it, and it comes national, as 10- and 20-city composites, and for each of the 20 cities. It runs about two months behind, which is why this page also shows Realtor.com listing prices: what sellers are asking now.")),
           (T(zh, "美国房价现在是涨还是跌？", "Are US house prices rising or falling?"),
            T(zh, f"按 Case-Shiller 全美指数，{csm} 同比 {pct(yoy)}，20 城综合同比 {pct(yoy20)}。20 个城市里同比最强的是{best[0]}（{pct(best[3])}），最弱的是{worst[0]}（{pct(worst[3])}）。在售挂牌中位价 {month_label(ru_last[0], zh)} 为 {wan(ru_last[1])}，同比 {pct(lp_yoy)}。",
              f"On the Case-Shiller national index, {pct(yoy)} in the year to {csm}; the 20-city composite {pct(yoy20)}. Of the 20 cities, {best[0]} is strongest ({pct(best[3])}) and {worst[0]} weakest ({pct(worst[3])}). The median listing price was {usd(ru_last[1])} in {month_label(ru_last[0], zh)}, {pct(lp_yoy)} on a year earlier.")),
           (T(zh, "现在买房负担有多重？", "How affordable are homes now?"),
            T(zh, f"按中位价新房、首付两成、30 年期 {aff[4]:.2f}% 的利率计算，月供约 {aff[2]:,} 美元，占家庭收入中位数的 {aff[1]:.1f}%。业内一般以 25%–30% 作为可负担的上限。",
              f"On a median-priced home with 20% down at {aff[4]:.2f}% over 30 years, the payment is about ${aff[2]:,} a month, {aff[1]:.1f}% of median household income. Around 25-30% is the usual line for affordable."))]
    h += seo.faq_html(qas, T(zh, "常见问题", "FAQ"))
    h += '<p class="tdisc">' + T(zh, "Case-Shiller 指数为 S&P Dow Jones Indices 与 Cotality 所有，数据经圣路易斯联储 FRED 获取；在售数据来自 Realtor.com Economic Research。仅供参考，不构成投资建议。",
                                  "The Case-Shiller indexes belong to S&P Dow Jones Indices and Cotality, retrieved through FRED (St. Louis Fed); listing data from Realtor.com Economic Research. For reference only, not investment advice.") + "</p></div>"
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (title, path)]
    ld = seo.ld({"@type": "Dataset", "name": title, "description": lede, "url": SITE + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    data = dict(zh=zh, us=us, real=real, c20=d["cs"]["c20"], m={sid: d["cs"]["m"][sid] for sid, *_ in CS_METROS},
                names={sid: (czh if zh else cen) for sid, czh, cen in CS_METROS}, mort=d["mort"],
                aff=[[a[0], a[1]] for a in d["aff"]], ru=ru)
    return finish(h, lang, path, ld, HUB_JS, data)


# ---------------------------------------------------------------- metros
MCOLS = ["code", "title", "zh", "rank", "price", "yy", "ppsf", "active", "ayy", "dom", "cut", "pend"]


def page_metros(lang, d):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/realestate/metros/"
    ms = d["metros"]
    mon = month_label(d["rdc_month"], zh)
    big = [m for m in ms if (m[3] or 9999) <= 100]
    dear = max(big, key=lambda m: m[4])
    cheap = min(big, key=lambda m: m[4])
    up = max(big, key=lambda m: m[5] if m[5] is not None else -99)
    dn = min(big, key=lambda m: m[5] if m[5] is not None else 99)

    def nm(m):
        return (m[2] + " · " if zh and m[2] else "") + m[1]
    title = T(zh, "美国城市房价排行", "US metro house prices")
    lede = T(zh, f"全美 {len(ms)} 个都市区的在售房源数据（Realtor.com，{mon}）：挂牌中位价、每平方英尺价格、同比涨跌、在售房源数量、在售天数和降价房源占比。百大都市区里最贵的是{nm(dear)}（{usd(dear[4])}），最便宜的是{nm(cheap)}（{usd(cheap[4])}）。",
             f"Listing data for {len(ms)} US metro areas (Realtor.com, {mon}): median listing price, price per square foot, year-on-year change, homes for sale, days on market and the share with a price cut. Among the 100 largest, {dear[1]} is the dearest ({usd(dear[4])}) and {cheap[1]} the cheapest ({usd(cheap[4])}).")
    h = shell(zh, lang, T(zh, f"美国城市房价排行：{len(ms)} 个都市区挂牌价、涨跌、库存与降价占比（{mon}）| 珍兴资本",
                          f"US metro house prices ranked: {len(ms)} metros by listing price, change, inventory and price cuts ({mon}) | ZX Capital"),
              lede, path)
    h += f'<div class="hx zt re {"re-cn" if zh else "re-en"}">'
    h += header(zh, p, path, title, lede, T(zh, f"数据月份 {mon} · 数据：Realtor.com Economic Research", f"Data month {mon} · Data: Realtor.com Economic Research"), True)
    h += subnav(zh, p, "/realestate/metros/")
    h += ('<div class="re-ctl re-mctl">'
          f'<input id="m-q" type="search" placeholder="{T(zh, "搜索城市，例如 Seattle、纽约", "Search a metro, e.g. Seattle")}">'
          f'<span class="re-seg" id="m-n"><button data-v="100" class="on">{T(zh, "前 100 大", "Top 100")}</button><button data-v="300">{T(zh, "前 300 大", "Top 300")}</button><button data-v="0">{T(zh, "全部", "All")} {len(ms)}</button></span></div>')
    head = T(zh, ["规模排名", "都市区", "挂牌中位价", "同比", "每平方英尺", "月租金", "租售比", "在售房源", "在售同比", "在售天数", "降价占比"],
             ["Size rank", "Metro area", "Median list price", "1 yr", "Per sq ft", "Rent / mo", "Price / rent", "For sale", "For sale 1 yr", "Days on market", "Price cuts"])
    keys = [3, 1, 4, 5, 6, 13, 14, 7, 8, 9, 10]
    h += '<div class="ut re-t re-sort" id="m-tbl"><table><thead><tr>' + "".join(f'<th data-i="{i}" data-k="{k}">{x}</th>' for i, (x, k) in enumerate(zip(head, keys))) + "</tr></thead><tbody>"
    for m in big:
        h += metro_row(m, zh)
    h += "</tbody></table></div>"
    h += f'<p class="tcap">{T(zh, "规模排名按家庭户数。点城市名进入该城市页面。每平方英尺价格乘以 10.76 约等于每平方米价格。月租金与租售比来自 Zillow（租售比 = 典型房屋价值 ÷ 一年租金）。", "Size rank is by number of households. Click a metro for its page. Rent and price-to-rent from Zillow (typical home value ÷ a year of rent).")}</p>'
    qas = [(T(zh, "美国哪个城市房价最贵？", "Which US metro has the highest house prices?"),
            T(zh, f"按 {mon} 在售房源挂牌中位价，百大都市区里最贵的是{nm(dear)}，{usd(dear[4])}；最便宜的是{nm(cheap)}，{usd(cheap[4])}。",
              f"By median listing price in {mon}, the dearest of the 100 largest metros is {dear[1]} at {usd(dear[4])}; the cheapest is {cheap[1]} at {usd(cheap[4])}.")),
           (T(zh, "哪些城市房价在涨、哪些在跌？", "Where are prices rising and falling?"),
            T(zh, f"百大都市区里挂牌中位价同比涨得最多的是{nm(up)}（{pct(up[5])}），跌得最多的是{nm(dn)}（{pct(dn[5])}）。挂牌价反映的是卖家要价，成交价可看 Case-Shiller 指数。",
              f"Among the 100 largest, {up[1]} has the biggest rise in median listing price ({pct(up[5])}) and {dn[1]} the biggest fall ({pct(dn[5])}). Listing prices are asking prices; for sale prices see the Case-Shiller index."))]
    h += seo.faq_html(qas, T(zh, "常见问题", "FAQ"))
    h += '<p class="tdisc">' + T(zh, "数据来自 Realtor.com Economic Research 公开数据集，按月更新。仅供参考，不构成投资建议。", "Data from the Realtor.com Economic Research public data library, monthly. For reference only, not investment advice.") + "</p></div>"
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美国房价指数", "US house prices"), f"{p}/realestate/"), (title, path)]
    ld = seo.ld({"@type": "Dataset", "name": title, "description": lede, "url": SITE + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    return finish(h, lang, path, ld, METROS_JS, dict(zh=zh, rows=ms))


def metro_row(m, zh):
    code, title, mzh, rank, price, yy, ppsf, act, ayy, dom, cut, pend, sl, rent, rr = m
    nm = (f'{esc(mzh)} <span class="mut">{esc(title)}</span>' if zh and mzh else esc(title))
    p = "/zh" if zh else ""
    return (f'<tr><td data-v="{rank or 9999}">{rank or "—"}</td><td data-v="{esc(title)}" class="re-nm"><a href="{p}/realestate/metros/{sl}/">{nm}</a></td>'
            f'<td data-v="{price or 0}">{usd(price)}</td><td data-v="{yy if yy is not None else -999}" class="{cls(yy)}">{pct(yy)}</td>'
            f'<td data-v="{ppsf or 0}">{usd(ppsf)}</td><td data-v="{rent or ''}">{usd(rent)}</td><td data-v="{'' if rr is None else rr}">{"—" if rr is None else f"{rr:.1f}"}</td>'
            f'<td data-v="{act or 0}">{act or 0:,}</td>'
            f'<td data-v="{ayy if ayy is not None else -999}" class="{cls(ayy)}">{pct(ayy)}</td><td data-v="{dom or 0}">{dom if dom is not None else "—"}</td>'
            f'<td data-v="{cut or 0}">{"—" if cut is None else f"{cut:.1f}%"}</td></tr>')


# ---------------------------------------------------------------- map
def page_map(lang, d, cty):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/realestate/map/"
    mon = month_label(d["rdc_month"], zh)
    title = T(zh, "美国在售房价地图", "US homes-for-sale price map")
    lede = T(zh, f"全美在售房源挂牌中位价地图（Realtor.com，{mon}）：缩小看各县，放大到城市后显示每个邮编。可切换每平方英尺价格、同比涨跌、在售天数、库存变化和降价房源占比，也可以按邮编或城市名搜索。",
             f"Median listing prices of homes for sale across the US (Realtor.com, {mon}): counties when zoomed out, every ZIP code once you zoom into a city. Switch to price per square foot, year-on-year change, days on market, inventory change or price cuts, or search a ZIP or city.")
    css_v = hashlib.md5(open(os.path.join(ROOT, "assets", "maplibre-gl.css"), "rb").read()).hexdigest()[:8]
    js_v = hashlib.md5(open(os.path.join(ROOT, "assets", "maplibre-gl.js"), "rb").read()).hexdigest()[:8]
    h = shell(zh, lang, T(zh, f"美国房价地图：全美各县与邮编在售房源挂牌价、每平方英尺价格、涨跌（{mon}）| 珍兴资本",
                          f"US house price map: listing prices, price per sq ft and change by county and ZIP code ({mon}) | ZX Capital"),
              lede, path, f'<link rel="stylesheet" href="/assets/maplibre-gl.css?v={css_v}">')
    h += f'<div class="hx zt re {"re-cn" if zh else "re-en"}">'
    h += header(zh, p, path, title, lede, T(zh, f"数据月份 {mon} · 数据：Realtor.com Economic Research · 底图 © OpenStreetMap、OpenFreeMap",
                                             f"Data month {mon} · Data: Realtor.com Economic Research · Basemap © OpenStreetMap, OpenFreeMap"), True)
    h += subnav(zh, p, "/realestate/map/")
    metrics = T(zh, [("p", "挂牌中位价"), ("f", "每平方英尺"), ("y", "价格同比"), ("d", "在售天数"), ("a", "库存同比"), ("r", "降价占比")],
                [("p", "Median price"), ("f", "Per sq ft"), ("y", "Price 1 yr"), ("d", "Days on market"), ("a", "Inventory 1 yr"), ("r", "Price cuts")])
    h += ('<div class="re-mapbar"><span class="re-seg" id="mp-k">' + "".join(f'<button data-v="{k}"{" class=on" if k == "p" else ""}>{n}</button>' for k, n in metrics)
          + f'</span><form id="mp-f"><input id="mp-q" type="search" placeholder="{T(zh, "邮编或城市，如 98004、Irvine", "ZIP or city, e.g. 98004, Irvine")}"><button>{T(zh, "定位", "Go")}</button></form></div>')
    h += (f'<div class="re-mapw"><div id="re-map"></div><div id="mp-lg" class="re-lg"></div>'
          f'<div id="mp-hint" class="re-hint" style="right:auto;bottom:auto;left:12px;top:12px">{T(zh, "滚轮或双指缩放 · 放大到城市显示各邮编", "Scroll or pinch to zoom · zoom into a city for ZIP codes")}</div>'
          f'<div id="mp-load" class="re-hint" style="top:50%;left:50%;transform:translate(-50%,-50%);bottom:auto">{T(zh, "地图加载中…", "Loading map…")}</div></div>')

    # server-rendered lists for readers without the map (and for search engines)
    def lst(items, k, fmt):
        return "<ol class=re-ol>" + "".join(f'<li><span>{esc(c[7])}</span><b>{fmt(c[k])}</b></li>' for c in items) + "</ol>"
    big = [c for c in cty.values() if (c[4] or 0) >= 200]
    hi = sorted(big, key=lambda c: -c[0])[:10]
    lo = sorted(big, key=lambda c: c[0])[:10]
    upc = sorted([c for c in big if c[2] is not None], key=lambda c: -c[2])[:10]
    dnc = sorted([c for c in big if c[2] is not None], key=lambda c: c[2])[:10]
    h += h2(T(zh, "各县排行", "Counties ranked"), T(zh, "只算在售房源 200 套以上的县。", "Counties with at least 200 homes for sale."))
    h += ('<div class="re-four re-lists">'
          f'<div class="re-card"><h3>{T(zh, "挂牌价最高", "Highest median price")}</h3>{lst(hi, 0, usd)}</div>'
          f'<div class="re-card"><h3>{T(zh, "挂牌价最低", "Lowest median price")}</h3>{lst(lo, 0, usd)}</div>'
          f'<div class="re-card"><h3>{T(zh, "同比涨得最多", "Biggest rise, 1 yr")}</h3>{lst(upc, 2, pct)}</div>'
          f'<div class="re-card"><h3>{T(zh, "同比跌得最多", "Biggest fall, 1 yr")}</h3>{lst(dnc, 2, pct)}</div></div>')
    qas = [(T(zh, "地图上的价格是什么价？", "What price does the map show?"),
            T(zh, "是 Realtor.com 上当月在售房源的挂牌中位价，即卖家要价的中位数，不是成交价。邮编层面房源少的地方波动较大，看县的颜色更稳。",
              "The median asking price of homes listed for sale on Realtor.com that month, not the price they sell for. ZIP codes with few listings jump around; the county colours are steadier.")),
           (T(zh, "能看到单套房源吗？", "Can I see individual listings?"),
            T(zh, "不能。单套房源数据属于 MLS 和各房产网站，不能公开转载；这里给的是每个邮编、每个县的汇总统计，适合比较地区之间的价格水平和冷热。",
              "No. Individual listings belong to the MLSs and listing sites and cannot be republished; this map shows summary figures for each ZIP code and county, which is what you need to compare places."))]
    h += seo.faq_html(qas, T(zh, "常见问题", "FAQ"))
    h += '<p class="tdisc">' + T(zh, "数据来自 Realtor.com Economic Research；邮编位置取美国人口普查局 2024 年 ZCTA 中心点；县界来自 us-atlas（美国人口普查局）。仅供参考，不构成投资建议。",
                                  "Data from Realtor.com Economic Research; ZIP locations are Census 2024 ZCTA centroids; county outlines from us-atlas (US Census Bureau). For reference only, not investment advice.") + "</p></div>"
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美国房价指数", "US house prices"), f"{p}/realestate/"), (title, path)]
    ld = seo.ld({"@type": "Dataset", "name": title, "description": lede, "url": SITE + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    v = d["sig"]
    cfg = dict(zh=zh, cty=f"/data/re-county.json?v={v}", zip=f"/data/re-zip.json?v={v}", topo="/assets/us-counties-10m.json",
               js=f"/assets/maplibre-gl.js?v={js_v}")
    return finish(h, lang, path, ld, MAP_JS, cfg)


# ---------------------------------------------------------------- one page per metro
STATE_ZH = {"CA": "加州", "TX": "得州", "FL": "佛州", "NY": "纽约州", "WA": "华盛顿州", "IL": "伊利诺伊州", "MA": "马萨诸塞州",
            "NJ": "新泽西州", "PA": "宾州", "GA": "佐治亚州", "AZ": "亚利桑那州", "CO": "科罗拉多州", "NC": "北卡州",
            "VA": "弗吉尼亚州", "MI": "密歇根州", "OH": "俄亥俄州", "OR": "俄勒冈州", "NV": "内华达州", "MD": "马里兰州",
            "TN": "田纳西州", "MN": "明尼苏达州", "UT": "犹他州", "HI": "夏威夷州", "DC": "华盛顿特区", "CT": "康涅狄格州"}


def pack(series):
    """[('2000-01', v), ('2000-02', v), ...] -> ['2000-01', v, v, ...] when the months run without gaps"""
    if not series:
        return []
    y, m = int(series[0][0][:4]), int(series[0][0][5:7])
    for i, (ym_, _) in enumerate(series):
        k = (y * 12 + m - 1) + i
        if ym_ != f"{k // 12}-{k % 12 + 1:02d}":
            return [list(x) for x in series]
    return [series[0][0]] + [v for _, v in series]


def nth(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def metro_name(m, zh):
    city, st = principal(m[1])
    return (m[2] or city) if zh else city


def page_metro(lang, d, m, det, us_z, city_zips, imgs):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    code, title, mzh, rank, price, yy, ppsf, act, ayy, dom, cut, pend, sl, rent, rr = m
    path = f"{p}/realestate/metros/{sl}/"
    city, st = principal(title)
    nm = metro_name(m, zh)
    mon = month_label(d["rdc_month"], zh)
    hv, rv, rt, hi = det["zhvi"], det["zori"], det["ratio"], det["hist"]
    hv_y, rv_y = chg(hv, 12), chg(rv, 12)
    yld = 100 / rr if rr else None
    usr = d["zus"]["ratio"]
    allp = sorted((x for x in d["metros"] if x[4]), key=lambda x: -x[4])
    prank = next(i for i, x in enumerate(allp, 1) if x[0] == code)
    same = [x for x in d["metros"] if x[0] != code and st in x[1].rpartition(",")[2].strip().split("-")]
    st_all = sorted([x for x in d["metros"] if st in x[1].rpartition(",")[2].strip().split("-") and x[4]], key=lambda x: -x[4])
    srank = next((i for i, x in enumerate(st_all, 1) if x[0] == code), None)
    stn = STATE_ZH.get(st, st) if zh else st

    title_tag = T(zh, f"{nm}房价{mon[:4]}：挂牌价、房价走势、租金与租售比（{title}）| 珍兴资本",
                  f"{city}, {st} house prices: listing price, home values, rent and price-to-rent ({mon}) | ZX Capital")
    bits = [T(zh, f"{nm}都市区（{title}）{mon}在售房源挂牌中位价 {wan(price)}，同比 {pct(yy)}",
              f"Homes for sale in the {title} metro area had a median listing price of {usd(price)} in {mon}, {pct(yy)} on a year earlier")]
    if hv:
        bits.append(T(zh, f"Zillow 典型房屋价值 {wan(hv[-1][1])}", f"Zillow's typical home value is {usd(hv[-1][1])}"))
    if rent and rr:
        bits.append(T(zh, f"典型月租金 {rent:,} 美元，租售比 {rr:.1f}（全美 {usr:.1f}），毛租金回报率约 {yld:.1f}%",
                      f"typical rent is ${rent:,} a month, a price-to-rent ratio of {rr:.1f} (US {usr:.1f}) and a gross rental yield of about {yld:.1f}%"))
    lede = ("，".join(bits) + "。") if zh else ("; ".join(bits) + ".")
    h = shell(zh, lang, title_tag, lede, path, current=f"/realestate/metros/")
    h += f'<div class="hx zt re {"re-cn" if zh else "re-en"}">'

    img = imgs.get(sl)
    bc = (f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> <a href="{p}/realestate/">{T(zh, "美国房价", "US house prices")}</a> <span>/</span> '
          f'<a href="{p}/realestate/metros/">{T(zh, "城市排行", "Metros")}</a> <span>/</span> <span>{esc(nm)}</span>')
    hero = f'<div class="re-hero{" ph" if img else ""}">'
    if img:
        hero += (f'<img src="/assets/metro/{sl}.webp" alt="{esc(img.get("article", city))}" width="1200" height="480" fetchpriority="high">'
                 f'<a class="re-cr" href="{esc(img["page"])}" rel="nofollow noopener" target="_blank">{T(zh, "图", "Photo")}: {esc(img["artist"])} · {esc(img["license"])} · Wikimedia Commons</a>')
    hero += (f'<div class="re-hin"><div class="bc">{bc}</div><h1>{T(zh, f"{esc(nm)}房价", f"{esc(city)} house prices")}</h1>'
             f'<p class="re-sub">{esc(title)} · {T(zh, f"全美第 {rank} 大都市区（按家庭户数）", f"No. {rank} US metro by households") if rank else ""}</p></div></div>')
    h += hero
    h += f'<p class="re-lede">{esc(lede)}</p>'
    h += f'<div class="meta re-meta">{T(zh, "数据月份", "Data month")} {mon} · {T(zh, "数据：Realtor.com、Zillow Research", "Data: Realtor.com, Zillow Research")} · <a href="{p}/realestate/map/#q={urllib.parse.quote(city + ", " + st)}">{T(zh, "在地图上看各邮编 →", "See its ZIP codes on the map →")}</a></div>'

    def kp(label, big, sub, c=""):
        return f'<div><small>{label}</small><b class="{c}">{big}</b><span>{sub}</span></div>'
    h += '<div class="re-kp re-kp4">'
    h += kp(T(zh, "挂牌中位价", "Median listing price"), wan(price) if zh else usd(price), T(zh, f"同比 <em class={cls(yy)}>{pct(yy)}</em> · 全美第 {prank} 贵", f"<em class={cls(yy)}>{pct(yy)}</em> y/y · {nth(prank)} dearest of {len(allp)}"))
    if hv:
        h += kp(T(zh, "典型房屋价值 · Zillow", "Typical home value · Zillow"), wan(hv[-1][1]) if zh else usd(hv[-1][1]), T(zh, f"同比 <em class={cls(hv_y)}>{pct(hv_y)}</em> · {month_label(hv[-1][0], zh)}", f"<em class={cls(hv_y)}>{pct(hv_y)}</em> y/y · {month_label(hv[-1][0], zh)}"))
    if rv:
        h += kp(T(zh, "典型月租金 · Zillow", "Typical rent · Zillow"), f"${rv[-1][1]:,}", T(zh, f"同比 <em class={cls(rv_y)}>{pct(rv_y)}</em>", f"<em class={cls(rv_y)}>{pct(rv_y)}</em> y/y"))
    if rr:
        h += kp(T(zh, "租售比", "Price-to-rent ratio"), f"{rr:.1f}", T(zh, f"房价÷年租金 · 全美 {usr:.1f}", f"value ÷ annual rent · US {usr:.1f}"))
        h += kp(T(zh, "毛租金回报率", "Gross rental yield"), f"{yld:.1f}%", T(zh, f"全美 {100 / usr:.1f}% · 未扣税费物业", f"US {100 / usr:.1f}% · before costs"))
    sid = next((k for k, v in CS_SLUG.items() if v == sl), None)
    if sid:
        cs = d["cs"]["m"][sid]
        cy = chg(cs, 12)
        h += kp(T(zh, "Case-Shiller 城市指数", "Case-Shiller index"), f"{cs[-1][1]:.1f}",
                T(zh, f"同比 <em class={cls(cy)}>{pct(cy)}</em> · {month_label(cs[-1][0], zh)}", f"<em class={cls(cy)}>{pct(cy)}</em> y/y · {month_label(cs[-1][0], zh)}"))
    h += kp(T(zh, "每平方英尺挂牌价", "List price per sq ft"), usd(ppsf), (f"约 ${ppsf * 10.764:,.0f}/㎡" if ppsf else "") if zh else "median listing")
    h += kp(T(zh, "在售房源", "Homes for sale"), f"{act or 0:,}", T(zh, f"同比 <em class={cls(ayy)}>{pct(ayy)}</em>", f"<em class={cls(ayy)}>{pct(ayy)}</em> y/y"))
    h += kp(T(zh, "在售天数 · 降价占比", "Days on market · price cuts"), f"{dom if dom is not None else '—'}{T(zh, ' 天', 'd')}", f"{'—' if cut is None else f'{cut:.1f}%'} {T(zh, '的房源降过价', 'have cut the price')}")
    h += "</div>"

    if hv:
        h += h2(T(zh, "房价走势", "Home values"), T(zh, "Zillow 典型房屋价值（价格居中三分之一的房子，经季节调整，2000 年起）与 Realtor.com 在售挂牌中位价（2016 年起）。", "Zillow's typical home value (the middle third of homes, seasonally adjusted, since 2000) and Realtor.com's median listing price (since 2016)."))
        h += ('<div class="re-card"><div class="re-ctl" data-for="c-px"><span class="re-seg" data-k="range"><button data-v="5">5Y</button><button data-v="10">10Y</button><button data-v="0" class="on">'
              + T(zh, "全部", "All") + '</button></span></div><div id="c-px" class="re-ch"></div></div>')
    if rv:
        h += h2(T(zh, "租金与租售比", "Rent and price-to-rent"),
                T(zh, f"左：Zillow 典型月租金（2015 年起）。右：租售比 = 典型房屋价值 ÷ 一年租金，越高说明相对租金房子越贵、买来出租的回报越低；灰线为全美。", "Left: Zillow typical monthly rent (since 2015). Right: price-to-rent = typical home value ÷ a year's rent; higher means homes are dear relative to rents and buying to let yields less. Grey: the US."))
        h += ('<div class="re-two"><div class="re-card"><div id="c-rent" class="re-ch sm"></div></div>'
              '<div class="re-card"><div id="c-rr" class="re-ch sm"></div></div></div>')
    if len(hi) > 12:
        h += h2(T(zh, "在售市场", "The for-sale market"), T(zh, "Realtor.com 月度数据：在售房源越多、在售天数越长、降价占比越高，买方议价空间越大。", "Realtor.com monthly: more listings, longer days on market and more price cuts give buyers more room to negotiate."))
        h += '<div class="re-four re-three">' + "".join(f'<div class="re-card"><div id="{i}" class="re-ch xs"></div></div>' for i in ("c-act", "c-dom", "c-cut")) + "</div>"

    if city_zips:
        h += h2(T(zh, f"{esc(nm)}市区各邮编", f"{esc(city)} by ZIP code"),
                T(zh, f"邮编所属城市为 {esc(city)}, {st} 的 {len(city_zips)} 个邮编，按挂牌中位价排序。", f"The {len(city_zips)} ZIP codes with {esc(city)}, {st} as their city, by median listing price."))
        head = T(zh, ["邮编", "挂牌中位价", "每平方英尺", "同比", "在售房源", "在售天数", "降价占比"], ["ZIP", "Median price", "Per sq ft", "1 yr", "For sale", "Days on market", "Price cuts"])
        h += '<div class="ut re-t re-sort re-zt"><table><thead><tr>' + "".join(f'<th data-i="{i}">{x}</th>' for i, x in enumerate(head)) + "</tr></thead><tbody>"
        for z in city_zips[:80]:
            zc, _, _, zpx, zf, zy, zd, zn, za, zr_, _ = z
            h += (f'<tr><td data-v="{zc}">{zc}</td><td data-v="{zpx or 0}">{usd(zpx)}</td><td data-v="{zf or 0}">{usd(zf)}</td>'
                  f'<td data-v="{zy if zy is not None else -999}" class="{cls(zy)}">{pct(zy)}</td><td data-v="{zn or 0}">{zn or 0:,}</td>'
                  f'<td data-v="{zd or 0}">{zd if zd is not None else "—"}</td><td data-v="{zr_ or 0}">{"—" if zr_ is None else f"{zr_:.1f}%"}</td></tr>')
        h += "</tbody></table></div>"

    # related
    rel = sorted(same, key=lambda x: x[3] or 9999)[:12]
    if rel:
        h += h2(T(zh, f"{stn}其他城市", f"Other metros in {st}"), T(zh, f"{stn}共 {len(st_all)} 个都市区，{esc(nm)}挂牌价排第 {srank}。", f"{len(st_all)} metros in {st}; {esc(city)} ranks {nth(srank)} by listing price.") if srank else "")
        h += '<div class="re-rel">' + "".join(
            f'<a href="{p}/realestate/metros/{x[12]}/"><b>{esc(metro_name(x, zh))}</b><span>{usd(x[4])} · <em class={cls(x[5])}>{pct(x[5])}</em></span></a>' for x in rel) + "</div>"

    qas = [(T(zh, f"{nm}房价多少钱？", f"How much do homes cost in {city}?"),
            T(zh, f"{mon}，{nm}都市区在售房源的挂牌中位价是 {usd(price)}（约 {wan(price)}），每平方英尺 {usd(ppsf)}，在全美 {len(allp)} 个都市区里排第 {prank} 贵。" + (f"Zillow 估算的典型房屋价值是 {usd(hv[-1][1])}。" if hv else ""),
              f"In {mon} the median listing price in the {title} metro was {usd(price)}, {usd(ppsf)} per square foot, the {nth(prank)} highest of {len(allp)} US metros." + (f" Zillow's typical home value is {usd(hv[-1][1])}." if hv else ""))),
           (T(zh, f"{nm}房价是涨还是跌？", f"Are {city} home prices rising or falling?"),
            T(zh, f"挂牌中位价同比 {pct(yy)}" + (f"，Zillow 典型房屋价值同比 {pct(hv_y)}" if hv else "") + f"。在售房源同比 {pct(ayy)}，{'—' if cut is None else f'{cut:.1f}%'} 的房源降过价，在售天数中位数 {dom} 天。",
              f"The median listing price is {pct(yy)} on a year earlier" + (f" and Zillow's typical home value {pct(hv_y)}" if hv else "") + f". Listings are {pct(ayy)} on a year ago, {'—' if cut is None else f'{cut:.1f}%'} have had a price cut, and the median home sits {dom} days on the market."))]
    if rr:
        qas.append((T(zh, f"{nm}租售比和租金回报率是多少？", f"What is the price-to-rent ratio in {city}?"),
                    T(zh, f"按 Zillow 数据，典型月租金 {rent:,} 美元，租售比 {rr:.1f}，即买一套房的钱相当于 {rr:.1f} 年租金；毛租金回报率约 {yld:.1f}%（未扣房产税、保险、维修和空置）。全美租售比为 {usr:.1f}。一般认为租售比低于 15 买房更划算，高于 20 租房更划算。",
                      f"On Zillow's figures, typical rent is ${rent:,} a month and the price-to-rent ratio {rr:.1f}: a home costs {rr:.1f} years of rent, a gross yield of about {yld:.1f}% before tax, insurance, upkeep and vacancy. The US ratio is {usr:.1f}. A common rule of thumb: below 15 favours buying, above 20 favours renting.")))
    h += seo.faq_html(qas, T(zh, "常见问题", "FAQ"))
    h += '<p class="tdisc">' + T(zh, "在售数据来自 Realtor.com Economic Research；典型房屋价值（ZHVI）与典型租金（ZORI）来自 Zillow Research。挂牌价是卖家要价，不是成交价。仅供参考，不构成投资建议。",
                                  "Listing data from Realtor.com Economic Research; typical home value (ZHVI) and rent (ZORI) from Zillow Research. Listing prices are asking prices, not sale prices. For reference only, not investment advice.") + "</p></div>"
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美国房价指数", "US house prices"), f"{p}/realestate/"),
              (T(zh, "城市排行", "Metro ranking"), f"{p}/realestate/metros/"), (T(zh, f"{nm}房价", f"{city} house prices"), path)]
    ld = seo.ld({"@type": "Dataset", "name": T(zh, f"{nm}房价", f"{city}, {st} house prices"), "description": lede, "url": SITE + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                crumbs, qas, d["updated"][:10])
    data = dict(zh=zh, nm=nm, hv=pack(hv), lp=pack([(x[0], x[1]) for x in hi if x[1]]), rv=pack(rv), rt=pack(rt),
                usrt=pack(us_z["ratio"]), act=pack([(x[0], x[2]) for x in hi if x[2] is not None]),
                dom=pack([(x[0], x[3]) for x in hi if x[3] is not None]), cut=pack([(x[0], x[4]) for x in hi if x[4] is not None]))
    return finish(h, lang, path, ld, METRO_JS, data)


METRO_JS = r"""
segs('c-px',function(st){var from=since(st.range);LC(document.getElementById('c-px'),[{n:Z?'Zillow 典型房屋价值':'Zillow typical home value',p:P(RE.hv,from)},{n:Z?'挂牌中位价':'Median listing price',p:P(RE.lp,from)}],{ml:54,fmt:function(v){return Z?(v/1e4).toFixed(1)+'万':'$'+Math.round(v/1e3)+'k'}})});
function sm(){LC(document.getElementById('c-rent'),[{n:'',p:P(RE.rv)}],{title:Z?'典型月租金（美元）':'Typical monthly rent ($)',fmt:function(v){return '$'+Math.round(v).toLocaleString('en-US')}});
LC(document.getElementById('c-rr'),[{n:RE.nm,p:P(RE.rt)},{n:Z?'全美':'US',p:P(RE.usrt),c:'#64748b'}],{title:Z?'租售比':'Price-to-rent ratio',fmt:function(v){return v.toFixed(1)}});
LC(document.getElementById('c-act'),[{n:'',p:P(RE.act)}],{title:Z?'在售房源（套）':'Homes for sale',fmt:function(v){return Math.round(v).toLocaleString('en-US')}});
LC(document.getElementById('c-dom'),[{n:'',p:P(RE.dom)}],{title:Z?'在售天数中位数':'Median days on market',fmt:function(v){return Math.round(v)+(Z?'天':'d')}});
LC(document.getElementById('c-cut'),[{n:'',p:P(RE.cut)}],{title:Z?'降价房源占比':'Share with a price cut',fmt:function(v){return v.toFixed(1)+'%'},yfmt:function(v){return v+'%'}})}
sm();var tm;window.addEventListener('resize',function(){clearTimeout(tm);tm=setTimeout(sm,150)});
var zt=document.querySelector('.re-zt');if(zt)sortable(zt);
"""

METRO_CSS = r"""
.re-hero{position:relative;margin:26px 0 0;border-radius:18px;overflow:hidden;min-height:230px;background:radial-gradient(120% 140% at 0% 0%,#123047 0%,#0b0f16 60%);border:1px solid #161d2a;display:flex;align-items:flex-end}
.re-hero.ph{min-height:clamp(220px,32vw,380px)}
.re-hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.re-hero.ph:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(5,8,12,.15) 0%,rgba(5,8,12,.35) 45%,rgba(5,8,12,.88) 100%)}
.re-hin{position:relative;z-index:1;padding:22px 26px}.re-hin h1{font-size:clamp(28px,4.2vw,44px);margin:8px 0 4px;color:#fff;text-shadow:0 2px 14px rgba(0,0,0,.5)}
.re-hin .bc,.re-hin .bc a{color:#cbd5e1}.re-sub{color:#cbd5e1;font-size:13.5px;margin:0}
.re-cr{position:absolute;right:10px;top:8px;z-index:1;font-size:10.5px;color:rgba(255,255,255,.65)!important;background:rgba(0,0,0,.35);padding:2px 8px;border-radius:6px;text-decoration:none;max-width:70%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.re-lede{color:#cbd5e1;font-size:15px;line-height:1.85;margin:18px 2px 6px}.re-meta{margin:0 2px 16px}.re-meta a{color:#00dc82}
.re-kp4{grid-template-columns:repeat(4,1fr)}.re-kp4>div:last-child{grid-column:auto}
.re-three{grid-template-columns:repeat(3,1fr)}
.re-rel{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.re-rel a{display:block;background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:10px 12px;text-decoration:none}
.re-rel a:hover{border-color:rgba(0,220,130,.45)}.re-rel b{display:block;color:#e2e8f0;font-size:14px;font-weight:600}.re-rel span{font-size:12px;color:#94a3b8;font-family:'Space Mono',monospace}.re-rel em{font-style:normal}
.re-zt{max-height:520px}.re-zt td:first-child{font-family:'Space Mono',monospace}
@media(max-width:900px){.re-kp4{grid-template-columns:1fr 1fr}.re-rel{grid-template-columns:1fr 1fr}.re-three{grid-template-columns:1fr}.re-hin{padding:16px}}
"""


# ---------------------------------------------------------------- css / js
CSS = r"""
.re-cn{--up:#f04a5a;--dn:#16c784}.re-en{--up:#16c784;--dn:#f04a5a}
.re .re-up{color:var(--up)}.re .re-dn{color:var(--dn)}.re .re-fl{color:#94a3b8}
.re-h2{font-size:21px;color:#f1f5f9;margin:36px 2px 8px}
.re-tabs{display:flex;gap:6px;margin:0 0 18px;flex-wrap:wrap}
.re-tabs a{padding:7px 14px;border-radius:99px;border:1px solid #1c2433;color:#94a3b8;font-size:13.5px;text-decoration:none}
.re-tabs a:hover{color:#e2e8f0;border-color:#334155}.re-tabs a.on{background:rgba(0,220,130,.12);border-color:rgba(0,220,130,.4);color:#00dc82}
.re-kp{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.re-kp>div{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:12px 14px}
.re-kp small{display:block;color:#64748b;font-size:12px}.re-kp b{display:block;font-family:'Space Mono',monospace;font-size:23px;margin:4px 0;color:#f1f5f9}
.re-kp b.re-up{color:var(--up)}.re-kp b.re-dn{color:var(--dn)}
.re-kp span{display:block;color:#64748b;font-size:11.5px}.re-kp em{font-style:normal}
.re-card{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:12px 12px 6px;position:relative}
.re-ctl{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:0 2px 8px}
.re-seg{display:inline-flex;border:1px solid #1c2433;border-radius:9px;overflow:hidden}
.re-seg button{background:none;border:0;color:#94a3b8;font:inherit;font-size:12.5px;padding:5px 11px;cursor:pointer}
.re-seg button+button{border-left:1px solid #1c2433}.re-seg button:hover{color:#e2e8f0}
.re-seg button.on{background:#1c2433;color:#f1f5f9}
.re-ch{height:300px;position:relative}.re-ch.sm{height:240px}.re-ch.xs{height:170px}
.re-ch svg{display:block;width:100%;height:100%;overflow:visible}
.re-ch .ax{fill:#64748b;font-size:10.5px}.re-ch .gl{stroke:rgba(255,255,255,.05)}.re-ch .z{stroke:rgba(255,255,255,.2)}
.re-ch .ttl{fill:#cbd5e1;font-size:12.5px}
.re-lgd{display:flex;flex-wrap:nowrap;overflow:hidden;height:22px;gap:14px;color:#94a3b8;font-size:12.5px;margin:0 2px 6px}
.re-lgd i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
.re-tip{position:absolute;pointer-events:none;background:#0e131b;border:1px solid #263041;border-radius:9px;padding:7px 10px;font-size:12px;color:#cbd5e1;white-space:nowrap;z-index:5;box-shadow:0 6px 20px rgba(0,0,0,.4)}
.re-tip b{color:#f1f5f9;display:block;margin-bottom:3px;font-weight:600}.re-tip i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
.re-tip span{font-family:'Space Mono',monospace;margin-left:10px;color:#f1f5f9}
.re-two{display:grid;grid-template-columns:1fr 1fr;gap:12px}.re-four{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.re-t td a{color:#e2e8f0;text-decoration:none;border-bottom:1px dashed #334155}.re-t td a:hover{color:#00dc82}
.re-sort th{cursor:pointer;user-select:none}.re-sort th:hover{color:#cbd5e1}.re-sort th.s1:after{content:" ↓"}.re-sort th.s0:after{content:" ↑"}
.re-t td:nth-child(2).re-nm,.re-t th:nth-child(2){text-align:left;font-family:inherit}
.re-t tr.sel td{background:rgba(0,220,130,.07)}.re-t td a.re-go1{border:0;color:#64748b;font-size:12px;margin-left:4px}.re-t td a.re-go1:hover{color:#00dc82}
.re-sp{width:110px;height:28px;display:block;margin-left:auto}.re-sp polyline{fill:none;stroke-width:1.5;stroke:currentColor}
.re-sp.re-up{color:var(--up)}.re-sp.re-dn{color:var(--dn)}
.re-go{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:30px 0 6px}
.re-go a{display:block;background:linear-gradient(135deg,#0d1520,#0b0f16);border:1px solid #1c2433;border-radius:14px;padding:16px 18px;text-decoration:none}
.re-go a:hover{border-color:rgba(0,220,130,.45)}.re-go b{display:block;color:#00dc82;font-size:16px;margin-bottom:6px}.re-go span{color:#94a3b8;font-size:13px;line-height:1.7}
.re-mctl input,.re-mapbar input{background:#0b0f16;border:1px solid #1c2433;border-radius:9px;color:#e2e8f0;font:inherit;font-size:13px;padding:6px 11px;min-width:240px}
.re-mapbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;margin:0 0 10px}
.re-mapbar form{display:flex;gap:6px}.re-mapbar form button{background:#1c2433;border:0;border-radius:9px;color:#e2e8f0;font:inherit;font-size:13px;padding:6px 14px;cursor:pointer}
.re-mapw{position:relative;height:72vh;min-height:460px;border:1px solid #161d2a;border-radius:14px;overflow:hidden;background:#0b0f16}
#re-map{position:absolute;inset:0}
.re-lg{position:absolute;left:12px;bottom:12px;background:rgba(11,15,22,.9);border:1px solid #1c2433;border-radius:10px;padding:8px 10px;font-size:11.5px;color:#94a3b8;z-index:2}
.re-lg b{display:block;color:#cbd5e1;font-weight:500;margin-bottom:6px}.re-lg .bar{display:flex;width:330px;max-width:calc(100vw - 80px)}.re-lg .bar i{flex:1;height:9px}
.re-lg .lab{position:relative;height:15px;width:330px;max-width:calc(100vw - 80px)}.re-lg .lab span{position:absolute;top:3px;transform:translateX(-50%);font-size:10px;font-family:'Space Mono',monospace;white-space:nowrap}
.re-hint{position:absolute;right:12px;bottom:12px;background:rgba(11,15,22,.85);border:1px solid #1c2433;border-radius:9px;padding:5px 10px;font-size:11.5px;color:#64748b;z-index:2}
.re-mapw .maplibregl-popup-content{background:#0e131b;border:1px solid #263041;border-radius:10px;color:#cbd5e1;padding:9px 12px;font-size:12.5px;box-shadow:0 8px 24px rgba(0,0,0,.5)}
.re-mapw .maplibregl-popup-tip{display:none}.re-pp b{display:block;color:#f1f5f9;font-size:13.5px;margin-bottom:5px}
.re-pp table{border-collapse:collapse}.re-pp td{padding:1px 0;color:#94a3b8}.re-pp td+td{text-align:right;padding-left:14px;color:#e2e8f0;font-family:'Space Mono',monospace}
.re-lists h3{font-size:14px;color:#cbd5e1;margin:4px 4px 8px;font-weight:600}
.re-ol{margin:0 0 6px;padding:0 4px 0 24px;font-size:12.5px;color:#94a3b8}.re-ol li{padding:3px 0}
.re-ol li span{color:#cbd5e1}.re-ol li b{float:right;font-family:'Space Mono',monospace;font-weight:400;color:#e2e8f0}
@media(max-width:900px){.re-kp{grid-template-columns:1fr 1fr}.re-kp>div:last-child{grid-column:1/-1}.re-two,.re-go{grid-template-columns:1fr}.re-four{grid-template-columns:1fr 1fr}
.re-ch{height:240px}.re-mctl input,.re-mapbar input{min-width:0;width:100%}.re-mapbar form{width:100%}.re-mapw{height:64vh}}
@media(max-width:560px){.re-four{grid-template-columns:1fr}}
"""

# A small line chart: time on x, one shared y, crosshair and tooltip.
CHART_JS = r"""
var Z=RE.zh,C3=['#338ced','#e76624','#00a888'];
function tms(s){var a=s.split('-');return Date.UTC(+a[0],(+a[1]||1)-1,+a[2]||1)}
function mlab(t,q){var d=new Date(t),y=d.getUTCFullYear(),m=d.getUTCMonth()+1;if(q)return y+'Q'+Math.ceil(m/3);return Z?y+'年'+m+'月':d.toLocaleString('en-US',{month:'short',year:'numeric',timeZone:'UTC'})}
function nice(lo,hi,n){var r=(hi-lo)||1,s=Math.pow(10,Math.floor(Math.log10(r/n))),k=[1,2,2.5,5,10].map(function(x){return x*s}).filter(function(x){return r/x<=n})[0]||s*10,o=[];for(var v=Math.ceil(lo/k)*k;v<=hi+1e-9;v+=k)o.push(+v.toFixed(10));return o}
function LC(el,S,o){o=o||{};if(!el)return;S=S.filter(function(s){return s.p.length>1});var LG=S.length>1?22:0,W=el.clientWidth,H=el.clientHeight-LG,ml=o.ml||46,mr=12,mt=o.title?24:8,mb=22,iw=W-ml-mr,ih=H-mt-mb;
if(!S.length||iw<50){el.innerHTML='';return}
var x0=1/0,x1=-1/0,lo=o.zero?0:1/0,hi=o.zero?0:-1/0;S.forEach(function(s){s.p.forEach(function(q){x0=Math.min(x0,q[0]);x1=Math.max(x1,q[0]);lo=Math.min(lo,q[1]);hi=Math.max(hi,q[1])})});
var pad=(hi-lo)*.08||1;lo-=pad;hi+=pad;if(o.floor0&&lo<0&&!o.zero)lo=0;
function X(t){return ml+(t-x0)/((x1-x0)||1)*iw}function Y(v){return mt+(hi-v)/(hi-lo)*ih}
var f=o.fmt||function(v){return v.toFixed(1)},yf=o.yfmt||f,h=[];
if(o.title)h.push('<text class="ttl" x="'+ml+'" y="14">'+o.title+'</text>');
nice(lo,hi,5).forEach(function(v){if(v<lo||v>hi)return;h.push('<line class="'+(Math.abs(v)<1e-9&&o.zero?'z':'gl')+'" x1="'+ml+'" x2="'+(ml+iw)+'" y1="'+Y(v)+'" y2="'+Y(v)+'"/><text class="ax" x="'+(ml-6)+'" y="'+(Y(v)+3.5)+'" text-anchor="end">'+yf(v)+'</text>')});
var y0=new Date(x0).getUTCFullYear(),y1=new Date(x1).getUTCFullYear(),st=[1,2,5,10].filter(function(s){return (y1-y0)/s<=Math.max(3,Math.floor(iw/70))})[0]||10;
for(var y=Math.ceil(y0/st)*st;y<=y1;y+=st){var t=Date.UTC(y,0,1);if(t<x0)continue;h.push('<text class="ax" x="'+X(t)+'" y="'+(H-6)+'" text-anchor="middle">'+y+'</text>')}
S.forEach(function(s,i){var c=s.c||C3[i];h.push('<polyline fill="none" stroke="'+c+'" stroke-width="2" stroke-linejoin="round" points="'+s.p.map(function(q){return X(q[0]).toFixed(1)+','+Y(q[1]).toFixed(1)}).join(' ')+'"/>')});
h.push('<line class="cx" x1="0" x2="0" y1="'+mt+'" y2="'+(mt+ih)+'" stroke="rgba(255,255,255,.25)" style="display:none"/>');
S.forEach(function(s,i){h.push('<circle class="cd" r="4" fill="'+(s.c||C3[i])+'" stroke="#0b0f16" stroke-width="2" style="display:none"/>')});
h.push('<rect x="'+ml+'" y="'+mt+'" width="'+iw+'" height="'+ih+'" fill="transparent"/>');
var lg=S.length>1?'<div class="re-lgd">'+S.map(function(s,i){return'<span><i style="background:'+(s.c||C3[i])+'"></i>'+s.n+'</span>'}).join('')+'</div>':'';
el.innerHTML=lg+'<div style="position:relative;height:'+H+'px"><svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none">'+h.join('')+'</svg><div class="re-tip" style="display:none"></div></div>';
var sv=el.querySelector('svg'),tip=el.querySelector('.re-tip'),cx=sv.querySelector('.cx'),cd=sv.querySelectorAll('.cd');
function mv(e){var r=sv.getBoundingClientRect(),px=(e.touches?e.touches[0].clientX:e.clientX)-r.left,sx=px*W/r.width,t=x0+(sx-ml)/iw*(x1-x0),rows=[],bx=null;
S.forEach(function(s,i){var b=0,bd=1/0;s.p.forEach(function(q,j){var dd=Math.abs(q[0]-t);if(dd<bd){bd=dd;b=j}});var q=s.p[b];if(bx===null)bx=q[0];cd[i].setAttribute('cx',X(q[0]));cd[i].setAttribute('cy',Y(q[1]));cd[i].style.display='';rows.push('<div><i style="background:'+(s.c||C3[i])+'"></i>'+s.n+'<span>'+f(q[1])+'</span></div>')});
cx.setAttribute('x1',X(bx));cx.setAttribute('x2',X(bx));cx.style.display='';tip.innerHTML='<b>'+mlab(bx,o.q)+'</b>'+rows.join('');tip.style.display='';
var tw=tip.offsetWidth,lx=X(bx)*r.width/W;tip.style.left=(lx+14+tw>r.width?lx-tw-14:lx+14)+'px';tip.style.top='6px'}
function out(){tip.style.display='none';cx.style.display='none';for(var i=0;i<cd.length;i++)cd[i].style.display='none'}
sv.addEventListener('mousemove',mv);sv.addEventListener('touchmove',mv,{passive:true});sv.addEventListener('mouseleave',out)}
function P(a,from){if(a.length&&typeof a[0]==='string'){var s=a[0].split('-'),y=+s[0],m=+s[1]-1;a=a.slice(1).map(function(v,i){var k=y*12+m+i;return[Math.floor(k/12)+'-'+('0'+(k%12+1)).slice(-2),v]})}return a.filter(function(q){return !from||q[0]>=from}).map(function(q){return[tms(q[0]),q[1]]})}
function yoy(a){var o=[];for(var i=12;i<a.length;i++)o.push([a[i][0],(a[i][1]/a[i-12][1]-1)*100]);return o}
function since(y){if(!+y)return null;var d=new Date();return (d.getUTCFullYear()-y)+'-'+('0'+(d.getUTCMonth()+1)).slice(-2)}
function pctf(v){return Math.abs(v)<.05?'0.0%':(v>=0?'+':'')+v.toFixed(1)+'%'}
function segs(id,cb){var st={};document.querySelectorAll('.re-ctl[data-for="'+id+'"] .re-seg').forEach(function(g){var on=g.querySelector('.on');st[g.dataset.k]=on&&on.dataset.v;g.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;g.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)});st[g.dataset.k]=b.dataset.v;cb(st)})});cb(st);var t;window.addEventListener('resize',function(){clearTimeout(t);t=setTimeout(function(){cb(st)},150)})}
function sortable(tb){tb.querySelectorAll('th').forEach(function(th){th.addEventListener('click',function(){var i=+th.dataset.i,dir=th.classList.contains('s1')?0:1,body=tb.querySelector('tbody'),rs=[].slice.call(body.rows);
tb.querySelectorAll('th').forEach(function(x){x.classList.remove('s0','s1')});th.classList.add('s'+dir);
rs.sort(function(a,b){var u=a.cells[i].dataset.v,v=b.cells[i].dataset.v;if(u===''||v==='')return u===v?0:u===''?1:-1;var nu=parseFloat(u),nv=parseFloat(v),c=isNaN(nu)||isNaN(nv)?String(u).localeCompare(v):nu-nv;return dir?-c:c});rs.forEach(function(r){body.appendChild(r)})})})}
"""

HUB_JS = r"""
var pick=null;
segs('c-us',function(st){var from=since(st.range),S=[{n:Z?'全美':'National',p:P(st.mode==='r'?RE.real:RE.us,from)}];
if(pick&&st.mode!=='r')S.push({n:RE.names[pick],p:P(RE.m[pick],from)});if(!pick&&st.mode!=='r')S.push({n:Z?'20 城综合':'20-city composite',p:P(RE.c20,from)});
LC(document.getElementById('c-us'),S,{fmt:function(v){return v.toFixed(1)}})});
segs('c-yoy',function(st){var from=since(st.range);LC(document.getElementById('c-yoy'),[{n:Z?'全美':'National',p:P(yoy(RE.us),from)},{n:Z?'20 城综合':'20-city composite',p:P(yoy(RE.c20),from)}],{zero:1,fmt:pctf,yfmt:function(v){return v+'%'}})});
function small(){LC(document.getElementById('c-mort'),[{n:Z?'30 年房贷利率':'30-year rate',p:P(RE.mort,'1990')}],{title:Z?'30 年固定房贷利率':'30-year fixed mortgage rate',fmt:function(v){return v.toFixed(2)+'%'},yfmt:function(v){return v+'%'}});
LC(document.getElementById('c-aff'),[{n:Z?'月供占收入':'Payment / income',p:P(RE.aff),c:C3[1]}],{title:Z?'月供占家庭收入':'Mortgage payment / household income',q:1,fmt:function(v){return v.toFixed(1)+'%'},yfmt:function(v){return v+'%'}});
var r=RE.ru,col=function(k){return r.filter(function(x){return x[k]!=null}).map(function(x){return[x[0],x[k]]})};
LC(document.getElementById('c-lp'),[{n:'',p:P(col(1))}],{title:Z?'挂牌中位价':'Median listing price',ml:52,fmt:function(v){return Z?(v/1e4).toFixed(1)+'万':'$'+Math.round(v/1e3)+'k'}});
LC(document.getElementById('c-act'),[{n:'',p:P(col(2))}],{title:Z?'在售房源（套）':'Homes for sale',ml:52,fmt:function(v){return Z?(v/1e4).toFixed(0)+'万':Math.round(v/1e3)+'k'}});
LC(document.getElementById('c-dom'),[{n:'',p:P(col(3))}],{title:Z?'在售天数中位数':'Median days on market',fmt:function(v){return Math.round(v)+(Z?'天':'d')}});
LC(document.getElementById('c-cut'),[{n:'',p:P(col(4))}],{title:Z?'降价房源占比':'Share with a price cut',fmt:function(v){return v.toFixed(1)+'%'},yfmt:function(v){return v+'%'}})}
small();var tt;window.addEventListener('resize',function(){clearTimeout(tt);tt=setTimeout(small,150)});
sortable(document.querySelector('.re-sort'));
document.querySelectorAll('.re-pick').forEach(function(a){a.addEventListener('click',function(){var tr=a.closest('tr'),sid=tr.dataset.sid;pick=pick===sid?null:sid;
document.querySelectorAll('.re-t tr').forEach(function(r){r.classList.toggle('sel',r.dataset.sid===pick)});document.querySelector('.re-ctl[data-for="c-us"] .re-seg[data-k="mode"] button').click()})});
"""

METROS_JS = r"""
var tb=document.getElementById('m-tbl'),body=tb.querySelector('tbody'),lim=100,q='';
function usd(v){return v==null?'—':'$'+Math.round(v).toLocaleString('en-US')}
function pc(v){return v==null?'—':(v>=0?'+':'')+v.toFixed(1)+'%'}
function cl(v){return (v||0)>0.05?'re-up':(v||0)<-0.05?'re-dn':'re-fl'}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function row(m){var nm=Z&&m[2]?esc(m[2])+' <span class="mut">'+esc(m[1])+'</span>':esc(m[1]);
return '<tr><td data-v="'+(m[3]||9999)+'">'+(m[3]||'—')+'</td><td data-v="'+esc(m[1])+'" class="re-nm"><a href="'+(Z?'/zh':'')+'/realestate/metros/'+m[12]+'/">'+nm+'</a></td><td data-v="'+(m[4]||0)+'">'+usd(m[4])+'</td><td data-v="'+(m[5]==null?-999:m[5])+'" class="'+cl(m[5])+'">'+pc(m[5])+'</td><td data-v="'+(m[6]||0)+'">'+usd(m[6])+'</td><td data-v="'+(m[13]||'')+'">'+usd(m[13])+'</td><td data-v="'+(m[14]==null?'':m[14])+'">'+(m[14]==null?'—':m[14].toFixed(1))+'</td><td data-v="'+(m[7]||0)+'">'+(m[7]||0).toLocaleString('en-US')+'</td><td data-v="'+(m[8]==null?-999:m[8])+'" class="'+cl(m[8])+'">'+pc(m[8])+'</td><td data-v="'+(m[9]||0)+'">'+(m[9]==null?'—':m[9])+'</td><td data-v="'+(m[10]||0)+'">'+(m[10]==null?'—':m[10].toFixed(1)+'%')+'</td></tr>'}
function render(){var Q=q.toLowerCase(),rs=RE.rows.filter(function(m){return (!lim||(m[3]||9999)<=lim)&&(!Q||m[1].toLowerCase().indexOf(Q)>=0||(m[2]&&m[2].indexOf(q)>=0))});
body.innerHTML=rs.map(row).join('');var th=tb.querySelector('th.s0,th.s1');if(th){var c=th.className;th.classList.remove('s0','s1');th.classList.add(c.indexOf('s1')>=0?'s0':'s1');th.click()}}
document.getElementById('m-n').addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;this.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)});lim=+b.dataset.v;render()});
document.getElementById('m-q').addEventListener('input',function(){q=this.value.trim();render()});
sortable(tb);
"""

MAP_JS = r"""
var K='p',CTY=null,ZIP=null,map,pop,STY='https://tiles.openfreemap.org/styles/dark';
var SEQ=['#0e3d7e','#0f4a96','#1757ac','#1b64be','#2370cd','#338ced','#6aabf1','#9dc8f7','#cce3fd'],
SQ11=['#0e3d7e','#0f4a96','#1757ac','#1b64be','#2370cd','#257de0','#338ced','#6aabf1','#84b9f3','#b6d5f8','#cce3fd'],
DIV=['#6aabf1','#338ced','#2370cd','#1b4f8f','#383838','#8f3434','#c94a4b','#eb6263','#f59a9a'];
var MET={p:{i:0,n:Z?'挂牌中位价':'Median listing price',b:[175e3,225e3,275e3,325e3,375e3,450e3,550e3,750e3,1e6,15e5],c:SQ11,f:function(v){return v>=1e6?'$'+(v/1e6).toFixed(1)+'M':'$'+Math.round(v/1e3)+'k'}},
f:{i:1,n:Z?'每平方英尺挂牌价':'Price per sq ft',b:[110,135,160,185,210,240,290,380,500,700],c:SQ11,f:function(v){return '$'+Math.round(v)}},
y:{i:2,n:Z?'挂牌价同比':'Listing price, 1 yr',b:[-15,-8,-4,-1,1,4,8,15],c:DIV,f:function(v){return (v>0?'+':'')+v+'%'}},
d:{i:3,n:Z?'在售天数中位数':'Median days on market',b:[45,55,65,75,85,95,110,130],c:SEQ,f:function(v){return v+(Z?'天':'d')}},
a:{i:5,n:Z?'在售房源同比':'Homes for sale, 1 yr',b:[-30,-15,-5,-1,1,5,15,30],c:DIV,f:function(v){return (v>0?'+':'')+v+'%'}},
r:{i:6,n:Z?'降价房源占比':'Share with a price cut',b:[5,8,11,13,15,17,20,25],c:SEQ,f:function(v){return v+'%'}}};
function expr(k){var m=MET[k],e=['step',['get',k],m.c[0]];m.b.forEach(function(b,i){e.push(b,m.c[i+1])});return['case',['==',['typeof',['get',k]],'number'],e,'rgba(100,116,139,.16)']}
function legend(){var m=MET[K],n=m.c.length,h='<b>'+m.n+'</b><div class="bar">'+m.c.map(function(c){return'<i style="background:'+c+'"></i>'}).join('')+'</div><div class="lab">'+m.b.map(function(b,i){return (i%2&&n>9?'':'<span style="left:'+((i+1)*100/n).toFixed(2)+'%">'+m.f(b)+'</span>')}).join('')+'</div>';document.getElementById('mp-lg').innerHTML=h}
function arcs(t){var s=t.transform.scale,tr=t.transform.translate;return t.arcs.map(function(a){var x=0,y=0;return a.map(function(p){x+=p[0];y+=p[1];return[x*s[0]+tr[0],y*s[1]+tr[1]]})})}
function ring(A,ids){var r=[];ids.forEach(function(i,k){var a=i<0?A[~i].slice().reverse():A[i];for(var j=k?1:0;j<a.length;j++)r.push(a[j])});return r}
function geo(A,g){if(g.type==='Polygon')return{type:'Polygon',coordinates:g.arcs.map(function(x){return ring(A,x)})};if(g.type==='MultiPolygon')return{type:'MultiPolygon',coordinates:g.arcs.map(function(p){return p.map(function(x){return ring(A,x)})})};return null}
function props(c,extra){var o={p:c[0],f:c[1],y:c[2],d:c[3],n:c[4],a:c[5],r:c[6]};for(var k in o)if(o[k]==null)delete o[k];for(var e in extra)o[e]=extra[e];return o}
function load(u){return fetch(u).then(function(r){return r.json()})}
function script(u){return new Promise(function(ok,no){var s=document.createElement('script');s.src=u;s.onload=ok;s.onerror=no;document.head.appendChild(s)})}
var fmtU=function(v){return v==null?'—':'$'+Math.round(v).toLocaleString('en-US')},fmtP=function(v){return v==null?'—':(v>0?'+':'')+v.toFixed(1)+'%'};
function html(p,name){var rows=[[Z?'挂牌中位价':'Median price',fmtU(p.p)],[Z?'每平方英尺':'Per sq ft',fmtU(p.f)+(Z&&p.f?' <span style="color:#64748b">≈$'+Math.round(p.f*10.764).toLocaleString('en-US')+'/㎡</span>':'')],[Z?'价格同比':'Price, 1 yr',fmtP(p.y)],
[Z?'在售房源':'For sale',p.n==null?'—':p.n.toLocaleString('en-US')+(p.a!=null?' ('+fmtP(p.a)+')':'')],[Z?'在售天数':'Days on market',p.d==null?'—':p.d],[Z?'降价占比':'Price cuts',p.r==null?'—':p.r.toFixed(1)+'%']];
return '<div class="re-pp"><b>'+name+'</b><table>'+rows.map(function(r){return'<tr><td>'+r[0]+'</td><td>'+r[1]+'</td></tr>'}).join('')+'</table></div>'}
var DATA=Promise.all([load(RE.topo),load(RE.cty)]).then(function(a){var t=a[0],D=a[1],A=arcs(t);
CTY={type:'FeatureCollection',features:t.objects.counties.geometries.map(function(g){var c=D[g.id];return{type:'Feature',properties:c?props(c,{nm:c[7]}):{},geometry:geo(A,g)}}).filter(function(f){return f.geometry})}
STATES={type:'FeatureCollection',features:t.objects.states.geometries.map(function(g){return{type:'Feature',properties:{},geometry:geo(A,g)}}).filter(function(f){return f.geometry})}});
var STATES,ZIPS=load(RE.zip).then(function(z){ZIP={type:'FeatureCollection',features:z.map(function(r){return{type:'Feature',properties:props(r.slice(3),{z:r[0],nm:r[10]}),geometry:{type:'Point',coordinates:[r[2],r[1]]}}})};return z});
function layers(){if(map.getSource('cty'))return;var L=map.getStyle().layers,before;for(var i=0;i<L.length;i++)if(L[i].type==='symbol'){before=L[i].id;break}
map.addSource('cty',{type:'geojson',data:CTY});map.addSource('st',{type:'geojson',data:STATES});
map.addLayer({id:'cty',type:'fill',source:'cty',paint:{'fill-color':expr(K),'fill-opacity':['interpolate',['linear'],['zoom'],3,.82,6.5,.62,8.5,.12]}},before);
map.addLayer({id:'cty-l',type:'line',source:'cty',minzoom:5,paint:{'line-color':'rgba(11,15,22,.55)','line-width':.5}},before);
map.addLayer({id:'st',type:'line',source:'st',paint:{'line-color':'rgba(148,163,184,.55)','line-width':['interpolate',['linear'],['zoom'],3,.6,8,1.4]}},before);
ZIPS.then(function(){map.addSource('zip',{type:'geojson',data:ZIP});map.addLayer({id:'zip',type:'circle',source:'zip',minzoom:6.3,paint:{'circle-color':expr(K),
'circle-radius':['interpolate',['linear'],['zoom'],6.3,2,9,5,12,10],'circle-stroke-color':'#0b0f16','circle-stroke-width':['interpolate',['linear'],['zoom'],6.3,.3,10,1.2],'circle-opacity':['interpolate',['linear'],['zoom'],6.3,.4,7.5,.95]}})})
document.getElementById('mp-load').style.display='none'}
function setK(k){K=k;legend();if(!map||!map.getLayer('cty'))return;map.setPaintProperty('cty','fill-color',expr(k));if(map.getLayer('zip'))map.setPaintProperty('zip','circle-color',expr(k))}
document.getElementById('mp-k').addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;this.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)});setK(b.dataset.v)});
legend();
script(RE.js).then(function(){
map=new maplibregl.Map({container:'re-map',style:STY,center:[-97,38.6],zoom:window.innerWidth<700?2.6:3.55,minZoom:2,maxZoom:14,attributionControl:{compact:true},dragRotate:false,pitchWithRotate:false});
map.touchZoomRotate.disableRotation();map.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');
var ok=false,fb=function(){if(ok)return;ok=true;/* the basemap is unreachable: plain background, our layers only */map.setStyle({version:8,sources:{},layers:[{id:'bg',type:'background',paint:{'background-color':'#0d1117'}}]})};
var timer=setTimeout(fb,9000);map.on('load',function(){clearTimeout(timer);ok=true});map.on('error',function(e){if(!map.loaded()&&!ok&&e&&e.error&&/style|Failed to fetch|404/i.test(String(e.error.message||e.error)))fb()});
map.on('style.load',function(){DATA.then(layers)});
pop=new maplibregl.Popup({closeButton:false,closeOnClick:false,offset:10,maxWidth:'300px'});
function show(e){var f=e.features&&e.features[0];if(!f)return;var p=f.properties;if(p.p==null){pop.remove();return}map.getCanvas().style.cursor='pointer';
pop.setLngLat(e.lngLat).setHTML(html(p,(p.z?p.z+' · ':'')+p.nm)).addTo(map)}
function hide(){map.getCanvas().style.cursor='';pop.remove()}
['zip','cty'].forEach(function(id){map.on('mousemove',id,function(e){if(id==='cty'&&map.getZoom()>=8.5){if(!map.queryRenderedFeatures(e.point,{layers:['zip']}).length)hide();return}if(id==='cty'&&map.getLayer('zip')&&map.getZoom()>=7&&map.queryRenderedFeatures(e.point,{layers:['zip']}).length)return;show(e)});map.on('mouseleave',id,hide)});
map.on('click',function(e){var L=(map.getZoom()>=8.5?['zip']:['zip','cty']).filter(function(l){return map.getLayer(l)}),f=map.queryRenderedFeatures(e.point,{layers:L});if(f.length)show({features:[f[0]],lngLat:e.lngLat});else hide()});
var hq=decodeURIComponent((location.hash.match(/q=([^&]+)/)||[])[1]||'');if(hq){document.getElementById('mp-q').value=hq;map.once('load',function(){document.getElementById('mp-f').requestSubmit()})}
}).catch(function(){document.getElementById('mp-load').textContent=Z?'地图组件加载失败，请刷新重试':'The map could not load; please refresh'});
document.getElementById('mp-f').addEventListener('submit',function(e){e.preventDefault();var q=document.getElementById('mp-q').value.trim().toLowerCase();if(!q||!map)return;
ZIPS.then(function(z){var hit;if(/^\d{5}$/.test(q))hit=z.filter(function(r){return r[0]===q});else{
/* a city name can exist in several states: take the one with the most ZIP codes ("irvine, ky" picks the other) */
var m=z.filter(function(r){var n=r[10].toLowerCase();return n===q||n.split(',')[0]===q}),g={};if(!m.length)m=z.filter(function(r){return r[10].toLowerCase().indexOf(q)===0});
m.forEach(function(r){(g[r[10]]=g[r[10]]||[]).push(r)});hit=Object.keys(g).map(function(k){return g[k]}).sort(function(a,b){return b.length-a.length})[0]||[]}
if(!hit.length&&CTY){var c=CTY.features.filter(function(f){return f.properties.nm&&f.properties.nm.toLowerCase().indexOf(q)===0});if(c.length){var b=new maplibregl.LngLatBounds();c.forEach(function(f){(f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates).forEach(function(p){p[0].forEach(function(x){b.extend(x)})})});map.fitBounds(b,{padding:40,maxZoom:10});return}}
if(!hit.length){document.getElementById('mp-q').value='';document.getElementById('mp-q').placeholder=Z?'没找到，换个邮编或城市名':'Not found, try another ZIP or city';return}
if(hit.length===1){map.flyTo({center:[hit[0][2],hit[0][1]],zoom:11.5});return}var b=new maplibregl.LngLatBounds();hit.forEach(function(r){b.extend([r[2],r[1]])});map.fitBounds(b,{padding:60,maxZoom:11})})});
"""


# ---------------------------------------------------------------- sitemap / main
PAGES = ["/realestate/", "/realestate/map/", "/realestate/metros/"]


def patch_sitemap(slugs=()):
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    pages = PAGES + [f"/realestate/metros/{x}/" for x in slugs]
    for u in pages + ["/zh" + x for x in pages]:
        loc = f"<loc>{SITE}{u}</loc>"
        if loc not in s:
            s = s.replace("</urlset>", f"  <url>{loc}<changefreq>weekly</changefreq><priority>0.8</priority></url>\n</urlset>")
    open(p, "w", encoding="utf-8", newline="\n").write(s)


def main():
    g.OUT = ROOT
    out = os.path.join(ROOT, "data", "realestate.json")
    old = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else None
    d, cty, zp, detail, us_z = collect()
    if old and old.get("sig") == d["sig"] and "--force" not in sys.argv:
        log("no new data; nothing to do")
        return
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(cty, open(os.path.join(ROOT, "data", "re-county.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(zp, open(os.path.join(ROOT, "data", "re-zip.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(dict(updated=d["updated"], cs=d["cs"]["us"][-1][0], listings=d["rdc_month"], mortgage=d["mort_last"][0]),
              open(os.path.join(ROOT, "data", "re-meta.json"), "w", encoding="utf-8"))
    made = []
    for lang in ("zh", "en"):
        made += [page_hub(lang, d), page_map(lang, d, cty), page_metros(lang, d)]
    try:
        imgs = json.load(open(os.path.join(ROOT, "data", "metro_images.json"), encoding="utf-8"))
    except (OSError, ValueError):
        imgs = {}
    by_city = {}
    for z in zp:
        by_city.setdefault(z[10].lower(), []).append(z)
    n = 0
    for m in d["metros"]:
        city, st = principal(m[1])
        cz = sorted(by_city.get(f"{city}, {st}".lower(), []), key=lambda z: -(z[3] or 0))
        for lang in ("zh", "en"):
            page_metro(lang, d, m, detail[m[0]], us_z, cz, imgs)
        n += 1
    patch_sitemap([m[12] for m in d["metros"]])
    print("wrote", *made, f"and {n} metro pages in each language ({sum(1 for m in d['metros'] if m[12] in imgs)} with photos)")


if __name__ == "__main__":
    main()
