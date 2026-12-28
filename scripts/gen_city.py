# -*- coding: utf-8 -*-
"""City pages, /realestate/metros/<slug>/ in Chinese and English, 935 metros. Called by gen_realestate.main().

House prices and rents come with the call. The rest is read from
  data/cities.json            people, jobs, GDP, schools, weather, map ZIP codes (scripts/city_data.py, once a year)
  assets/metro/geo/*.json     ZIP code outlines, fetched by the page
  content/cities/<slug>.txt   hand-written texts for the big cities; every other city gets the automatic parts only
  content/cities/photos.json  photos and credits (scripts/city_photos.py)
  content/naics4.txt, content/schools_zh.txt   names
Lines of a city file: L lede, I intro, T year, E economy, G area group, A area, F food, P sight, S schools, H history photo;
fields are split by " | ", Chinese before English, a Wikipedia title where a photo is wanted.
"""
import functools
import html
import json
import math
import os
import re
import urllib.parse

import re_tools
import seo
import zx_index
import zx_ui

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://zxcapitalgroup.com"
esc = html.escape
EN = {"urban-honolulu-hi": "Honolulu", "boise-city-id": "Boise"}
ST = {x[:2]: x[3:].split(":") for x in (
    "AL:Alabama:阿拉巴马州|AK:Alaska:阿拉斯加州|AZ:Arizona:亚利桑那州|AR:Arkansas:阿肯色州|CA:California:加州|CO:Colorado:科罗拉多州|CT:Connecticut:康涅狄格州|DE:Delaware:特拉华州|DC:the District of Columbia:华盛顿特区|"
    "FL:Florida:佛州|GA:Georgia:佐治亚州|HI:Hawaii:夏威夷州|ID:Idaho:爱达荷州|IL:Illinois:伊利诺伊州|IN:Indiana:印第安纳州|IA:Iowa:艾奥瓦州|KS:Kansas:堪萨斯州|KY:Kentucky:肯塔基州|LA:Louisiana:路易斯安那州|ME:Maine:缅因州|MD:Maryland:马里兰州|"
    "MA:Massachusetts:麻省|MI:Michigan:密歇根州|MN:Minnesota:明尼苏达州|MS:Mississippi:密西西比州|MO:Missouri:密苏里州|MT:Montana:蒙大拿州|NE:Nebraska:内布拉斯加州|NV:Nevada:内华达州|NH:New Hampshire:新罕布什尔州|NJ:New Jersey:新泽西州|"
    "NM:New Mexico:新墨西哥州|NY:New York:纽约州|NC:North Carolina:北卡罗来纳州|ND:North Dakota:北达科他州|OH:Ohio:俄亥俄州|OK:Oklahoma:俄克拉荷马州|OR:Oregon:俄勒冈州|PA:Pennsylvania:宾州|PR:Puerto Rico:波多黎各|RI:Rhode Island:罗得岛州|"
    "SC:South Carolina:南卡罗来纳州|SD:South Dakota:南达科他州|TN:Tennessee:田纳西州|TX:Texas:得州|UT:Utah:犹他州|VT:Vermont:佛蒙特州|VA:Virginia:弗吉尼亚州|WA:Washington:华盛顿州|WV:West Virginia:西弗吉尼亚州|WI:Wisconsin:威斯康星州|WY:Wyoming:怀俄明州").split("|")}
SECT = (("农业和采矿", "Farming and mining"), ("建筑", "Construction"), ("制造", "Manufacturing"), ("批发", "Wholesale"), ("零售", "Retail"), ("运输和水电", "Transport and utilities"), ("信息和媒体", "Information and media"),
        ("金融和房地产", "Finance and property"), ("专业和商业服务", "Professional and business"), ("教育和医疗", "Education and health"), ("餐饮酒店娱乐", "Food, hotels and leisure"), ("其他服务", "Other services"), ("政府", "Government"))
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def T(zh, a, b):
    return a if zh else b


def read(*p, js=True):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f) if js else f.read()


@functools.lru_cache(None)
def base():
    """Everything the pages share."""
    B = dict(read("data", "cities.json"))
    try:
        B["ph"] = read("content", "cities", "photos.json")
    except OSError:
        B["ph"] = {}
    B["na"] = {x[:4]: x[5:].split("|") for x in read("content", "naics4.txt", js=False).splitlines() if x}
    B["sz"] = dict(x.split("|") for x in read("content", "schools_zh.txt", js=False).splitlines() if x)
    s = read("data", "us_stocks.json")
    B["st"] = {r["t"]: r for r in s["rows"] + s["more"]}
    B["zip"] = {z[0]: z for z in read("data", "re-zip.json")}
    B["tx"] = {f[:-4]: text(f) for f in os.listdir(os.path.join(ROOT, "content", "cities")) if f.endswith(".txt")}
    # places with a Chinese name: the areas written up by hand whose English name is the ZIP code's own place name
    B["pz"] = {a["en"]: a["zh"] for t in B["tx"].values() for a in t["A"] if " and " not in a["en"]}
    B["alls"] = {os.path.splitext(f)[0] for f in os.listdir(os.path.join(ROOT, "stock"))}
    return B


def text(f):
    o = {k: [] for k in "LITEAFPSH"}
    grp = ("", "")
    for ln in read("content", "cities", f, js=False).splitlines():
        if not ln.strip():
            continue
        k, r = ln[0], ln[2:].split(" | ")
        if k == "G":
            grp = r
        elif k == "A":
            o["A"].append(dict(zh=r[0], en=r[1], z=r[2].split(), w=r[3], tz=r[4], te=r[5], g=grp))
        else:
            o[k].append(r)
    return o


# ---------------------------------------------------------------- numbers in words
def money(v, zh, unit=True):
    if v is None:
        return "—"
    if zh:
        return (f"{v / 1e4:,.0f}" if v >= 1e6 else f"{v / 1e4:.1f}".replace(".0", "")) + (" 万美元" if unit else " 万")
    return f"${v / 1e6:.2f}m" if v >= 1e6 else f"${round(v, -2):,.0f}" if v >= 1e4 else f"${v:,.0f}"


def gap(a, s, b=""):
    """Chinese text around a name, with spaces when the name is in Latin letters."""
    return (a.strip("\0") + (" " if a and s[:1].isascii() else "")) + s + ((" " if b and s[-1:].isascii() else "") + b)


def pc(v, d=1):
    return "—" if v is None else ("+" if round(v, d) > 0 else "−" if round(v, d) < 0 else "") + f"{abs(v):.{d}f}%"


def yoy(y):
    y = round(y or 0, 1)
    return f"一年{'涨' if y > 0 else '跌'} {abs(y):.1f}%" if y else "一年持平"


def cls(v):
    return "" if not v else "up" if v > 0 else "dn"


def people(n, zh):
    if zh:
        return f"{n / 1e4:,.0f} 万" if n >= 1e6 else f"{n / 1e4:.1f} 万" if n >= 1e4 else f"{n:,.0f} "
    return f"{n / 1e6:.1f} million" if n >= 1e6 else f"{round(n, -2 if n > 1e4 else -1):,.0f}"


def nth(n):
    return f"{n:,}" + ("th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def bn(v, zh):
    """Billions of dollars."""
    if zh:
        return f"{v / 1000:.2f} 万亿美元" if v >= 1000 else f"{v * 10:,.0f} 亿美元"
    return f"${v / 1000:.2f} trillion" if v >= 1000 else f"${v:,.0f} billion" if v >= 10 else f"${v:.1f} billion"


def month(ym, zh):
    return f"{ym[:4]} 年 {int(ym[5:7])} 月" if zh else f"{MON[int(ym[5:7]) - 1]} {ym[:4]}"


def school(n, zh, B):
    if zh and n in B["sz"]:
        return B["sz"][n]
    n = re.sub(r"  +", " ", n)
    n = re.sub(r"-(Main Campus|Seattle Campus|Pittsburgh Campus|Norman Campus)$| Campus Immersion$| in the City of New York$| at Kent$", "", n).replace(" Digital Immersion", " (online)")
    n = re.sub(r"^((?:California State )?University(?: of California| of Illinois| of Massachusetts| of Michigan| of Maryland| of Nevada| of Wisconsin| of Minnesota| of Colorado| of Nebraska| of Missouri)?|Rutgers University|California State University)-", r"\1, ", n)
    return n


def series(rows, i=1):
    """[(month, value)] to (first month, values without gaps)"""
    if not rows:
        return None, []
    k = lambda s: int(s[:4]) * 12 + int(s[5:7]) - 1  # noqa: E731
    a, b = k(rows[0][0]), k(rows[-1][0])
    y = [None] * (b - a + 1)
    for r in rows:
        y[k(r[0]) - a] = r[i]
    return a, y


def lines(parts):
    """One month axis for several series: parts = [(name, colour, rows, index, extra)]"""
    q = [(n, c, *series(r, i), x) for n, c, r, i, x in parts if r]
    if not q:
        return None
    a, b = min(x[2] for x in q), max(x[2] + len(x[3]) for x in q)
    return dict(t="line", x0=a, n=b - a, s=[dict(n=n, c=c, y=[None] * (s - a) + y + [None] * (b - s - len(y)), **x) for n, c, s, y, x in q])


# ---------------------------------------------------------------- the page
def credit(a):
    """The author's name out of what Commons gives."""
    a = re.sub(r"(?i)file:[^:]*?\.(jpe?g|png|tiff?)\s*:?|\(?archival photograph by|https?://\S+|\((talk|log)\)|no machine-readable author provided\.|assumed \(based.*|\(if there is.*|,? *photographer not specified.*", " ", a or "")
    a = " ".join(re.sub(r"\s*\n?\s*derivative work:", ";", a).split()).strip(" ,;:")
    a = re.sub(r"\s*\(\s*\)", "", a)
    a = a + ")" if a.count("(") > a.count(")") else a[:-1] if a.count(")") > a.count("(") and a.endswith(")") else a
    return (a if len(a) <= 72 else a[:72].rsplit(" ", 1)[0].rstrip(" ,;:(") + "…") or "Wikimedia Commons"


class City:
    def __init__(self, lang, d, m, det, us_z, row, verdict, ctx):
        self.lang, self.zh, self.p = lang, lang == "zh", "/zh" if lang == "zh" else ""
        self.d, self.m, self.det, self.us_z, self.row, self.v, self.ctx = d, m, det, us_z, row, verdict, ctx
        self.sl = m[12]
        self.B = B = base()
        self.c = B["m"].get(self.sl, {})
        self.tx = B["tx"].get(self.sl)
        self.city, self.st = ctx["principal"](m[1])
        self.city = EN.get(self.sl, self.city)
        self.nm = (m[2] or self.city) if self.zh else self.city
        self.stn = ST[self.st][1 if self.zh else 0]
        self.sp = " " if self.zh and self.nm.isascii() else ""          # a space where a Latin name meets Chinese
        self.used, self.ch = [], {}
        self.zips()

    def T(self, a, b):
        return a if self.zh else b

    def n(self, a="", b=""):
        """The city's name inside Chinese text."""
        return (a and a + self.sp) + self.nm + (b and self.sp + b)

    def place(self, s):
        s, _, st = s.rpartition(",")
        if self.zh and s in self.ctx["HOME"] and st.strip() and st.strip() not in self.ctx["HOME"][s] and s != self.city:
            return s                    # Washington, Michigan is not 华盛顿
        return (self.B["pz"].get(s) or self.ctx["METRO_ZH"].get(s) or s) if self.zh else s

    def photo(self, key):
        q = self.B["ph"].get(key or "")
        if q and q["f"] not in [x["f"] for x in self.used]:
            self.used.append(q)
        return q

    def zips(self):
        zz = self.c.get("zz") or []
        self.inc = (self.row or {}).get("inc") or (self.det["acs"] or [None])[0]
        self.Z = {z: self.B["zip"][z] for z in zz if z in self.B["zip"] and self.B["zip"][z][3]}
        self.auto = None
        if self.tx:
            self.areas = [dict(k=f"a{i}", g=self.T(*a["g"]), n=self.T(a["zh"], a["en"]), s=a["en"] if self.zh else "", z=a["z"], t=self.T(a["tz"], a["te"]), w=a["w"]) for i, a in enumerate(self.tx["A"])]
            return
        A, seen, mp = [], set(), self.m[4]
        nm = lambda z: self.place(self.B["zip"][z][10]) if z in self.B["zip"] else z  # noqa: E731

        def add(g, zs, t):
            for z in zs:
                if z not in seen:
                    seen.add(z)
                    A.append(dict(k=f"a{len(A)}", g=g, n=nm(z), s=z if nm(z) != z else "", z=[z], t=t(z), w=""))
        big = 8 if len(self.Z) > 60 else 5
        top = sorted((z for z, r in self.Z.items() if r[7] and r[7] >= big), key=lambda z: -self.Z[z][3])[:4 if len(self.Z) > 25 else 3]
        zc = self.B["z"]
        add(self.T("房子最贵", "Most expensive homes"), top, lambda z: self.T(f"在售 {self.Z[z][7]:,} 套，挂牌中位价" + (f"是整个都市区的 {self.Z[z][3] / mp:.1f} 倍。" if self.Z[z][3] / mp >= 1.05 else "和整个都市区差不多。"), f"{self.Z[z][7]:,} homes for sale at " + (f"{self.Z[z][3] / mp:.1f} times the metro's median asking price." if self.Z[z][3] / mp >= 1.05 else "about the metro's median asking price.")) if mp else "")
        add(self.T("家庭收入最高", "Highest incomes"), [z for z in self.c.get("iz", []) if z in zc and z in zz][:4], lambda z: self.T(
            f"家庭年收入中位数 {'25 万美元以上' if zc[z][0] >= 250000 else money(zc[z][0], 1)}，全都市区是 {money(self.inc, 1)}。",
            f"The median household earns {'over $250,000' if zc[z][0] >= 250000 else money(zc[z][0], 0)} a year, against {money(self.inc, 0)} across the metro."))
        add(self.T("华人最多", "Largest Chinese communities"), [z for z in self.c.get("cz", []) if z in zz][:4], lambda z: self.T(f"这个邮编约 {zc[z][2]:.0f}% 的居民是华人。", f"About {zc[z][2]:.0f}% of residents here are Chinese."))
        same = [a["n"] for a in A]
        for a in A:                     # several ZIP codes of one place: say which
            if same.count(a["n"]) > 1 and a["s"]:
                a["n"], a["s"] = f"{a['n']} {a['s']}", ""
        self.areas = A

    # ---- sections
    def hero(self, mon):
        T, m, d, c, zh = self.T, self.m, self.d, self.c, self.zh
        ph, src = self.photo("hero:" + self.sl), None
        im = self.ctx["imgs"].get(self.sl)
        if ph:
            src, by, lic, pg = ph["f"], ph["by"], ph["lic"], ph["page"]
        elif im:
            src, by, lic, pg = f"/assets/metro/{self.sl}.webp", credit(im["artist"]), im["license"], im["page"]
        hv, rv = self.det["zhvi"], self.det["zori"]
        ch = self.ctx["chg"]
        k = []
        if hv:
            y = ch(hv, 12)
            k.append((money(hv[-1][1], zh), T("典型房价", "typical home value"), T(yoy(y), f"{pc(y)} in a year"), cls(y)))
        else:
            k.append((money(m[4], zh), T("挂牌中位价", "median asking price"), T(f"一年 {pc(m[5])}", f"{pc(m[5])} in a year"), cls(m[5])))
        if rv:
            y = ch(rv, 12)
            k.append((f"${rv[-1][1]:,}", T("典型月租", "typical monthly rent"), "" if y is None else T(yoy(y), f"{pc(y)} in a year"), cls(y)))
        inc, us = (self.row or {}).get("inc") or (self.det["acs"] or [None])[0], d["acs"]["us"][0] if isinstance(d["acs"].get("us"), (list, tuple)) else 84780
        if inc:
            k.append((money(inc, zh), T("家庭年收入中位数", "median household income"), T(f"全美 {money(us, 1)}", f"US {money(us, 0)}"), ""))
        if c.get("pop"):
            k.append((people(c["pop"], zh) + T("人", ""), T("都市区人口", "people in the metro"), T(f"全美第 {c['pr']}", f"{nth(c['pr'])} in the US"), ""))
        lede = T(*self.tx["L"][0]) if self.tx else self.lede_auto()
        p = self.p
        bc = (f'<a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/realestate/">{T("美国房价", "US house prices")}</a><span>/</span><a href="{p}/realestate/metros/">{T("城市", "Metros")}</a><span>/</span>{esc(self.nm)}')
        h = f'<section class="hero{"" if src else " nop"}{" big" if ph else ""}">'
        if src:
            h += f'<img src="{src}" alt="{esc(self.nm)}" fetchpriority="high"><a class="crd" href="{esc(pg)}" rel="nofollow noopener" target="_blank">{T("照片", "Photo")}: {esc(by)}, {esc(lic)}</a>'
        else:
            h += '<svg id="hm" viewBox="0 0 1000 1000" aria-hidden="true"></svg>'
        h += (f'<div><div class="cr">{bc}</div><h1>{esc(self.nm)}<small>{T((self.city + " " if self.city != self.nm else "") + "房价和城市指南", "house prices and city guide")}</small></h1><p>{esc(lede)}</p><div class="kf">'
              + "".join(f'<div><b>{a}</b><span>{b}</span><small>{x}</small></div>' for a, b, x, _ in k) + "</div></div></section>")
        return h

    def lede_auto(self):
        c, zh, hv = self.c, self.zh, self.det["zhvi"]
        us = self.us_typ()
        v = hv[-1][1] if hv else self.m[4]
        s = self.T(f"{self.stn}的都市区", f"A metro area in {self.stn}")
        if c.get("pop"):
            s = self.T(f"{self.stn}的都市区，有 {people(c['pop'], 1)}人", f"A metro area of {people(c['pop'], 0)} people in {self.stn}")
        if v and us:
            r = v / us
            s += self.T("，房价" + (f"是全美的 {r:.1f} 倍" if r >= 1.15 else "和全美差不多" if r >= .9 else f"只有全美的 {r * 100:.0f}%") + "。",
                        ", where homes cost " + (f"{r:.1f} times the US figure." if r >= 1.15 else "about the same as the country as a whole." if r >= .9 else f"{r * 100:.0f}% of the US figure."))
        else:
            s += self.T("。", ".")
        return s

    def us_typ(self):
        z = self.d["zus"]
        return z.get("zhvi") if isinstance(z.get("zhvi"), (int, float)) else (z.get("zhvi") or [0, 0])[-1] or None

    def know(self):
        T, c, u, zh = self.T, self.c, self.B["us"], self.zh
        if self.tx:
            ps = [T(*x) for x in self.tx["I"]]
        else:
            ps = []
            places, n = {}, 0
            for r in self.Z.values():
                places[r[10]] = places.get(r[10], 0) + (r[7] or 0)
            near = [self.place(k) for k, _ in sorted(places.items(), key=lambda x: -x[1]) if self.place(k) and self.place(k) not in (self.nm, self.city)][:4]
            if near:
                ps.append(T(f"{self.n("这页说的", "是整个都市区")}，除了市区，还包括 {'、'.join(near)} 这些地方。", f"This page covers the whole metro area: {self.city} itself and places around it such as {', '.join(near[:-1]) + ' and ' + near[-1] if len(near) > 1 else near[0]}."))
            if c.get("jobs"):
                i = max(range(13), key=lambda i: c["jobs"][i])
                s = T(f"雇人最多的是{SECT[i][0]}，占 {c['jobs'][i]:.0f}%（全美 {u['jobs'][i]:.0f}%）。", f"{SECT[i][1]} is the largest employer, with {c['jobs'][i]:.0f}% of jobs (US {u['jobs'][i]:.0f}%).")
                sp = [self.B["na"][x[0]][0 if zh else 1] for x in sorted(c.get("sp", []), key=lambda x: -x[2])[:3] if x[0] in self.B["na"]]
                if len(sp) > 1:
                    s += T(f"和全国比，这里特别集中的是{'、'.join(sp)}。", f" Compared with the rest of the country it leans heavily on {', '.join(x[0].lower() + x[1:] if x[:2] != 'IT' else x for x in sp[:-1])} and {sp[-1][0].lower() + sp[-1][1:] if sp[-1][:2] != 'IT' else sp[-1]}.")
                ps.append(s)
            if self.row and self.row["inc"]:
                hv = self.row["hv"]
                r, ur = hv / self.row["inc"], 4.3
                ps.append(T(f"一套典型的房子等于当地家庭 {r:.1f} 年的收入。" + ("负担不算重。" if r < 3.6 else "负担偏重。" if r > 5.5 else ""), f"A typical home costs {r:.1f} years of local household income" + (", a light load by US standards." if r < 3.6 else ", a heavy load." if r > 5.5 else ".")))
        w = []
        if c.get("pop"):
            w = [(f"{c['age']:.1f}{T(' 岁', '')}", T(f"年龄中位数，全美 {u['age']}", f"median age, US {u['age']}")),
                 (f"{c['fb']:.0f}%", T(f"居民在国外出生，全美 {u['fb']:.0f}%", f"born abroad, US {u['fb']:.0f}%")),
                 (f"{c['ba']}%", T(f"成年人有本科以上学历，全美 {u['ba']}%", f"of adults have a degree, US {u['ba']}%")),
                 (f"{c['rent']}%", T(f"的家庭租房住，全美 {u['rent']}%", f"of households rent, US {u['rent']}%")),
                 (f"{c['com']}{T(' 分钟', ' min')}", T(f"单程上班时间，{c['wfh']}% 的人在家上班", f"to get to work; {c['wfh']}% work from home"))]
            if c["cn"] >= 1000:
                w.append((people(c["cn"], zh) + T("人", ""), T(f"华人，占 {c['cn'] / c['pop'] * 100:.1f}%", f"Chinese residents, {c['cn'] / c['pop'] * 100:.1f}%")))
            else:
                w.append((f"{c['pt']:.1f}%", T(f"坐公共交通上班，全美 {u['pt']}%", f"take public transport to work, US {u['pt']}%")))
        h = f'<section class="light" id="know"><div class="intro"><div><h2>{T(self.n("认识"), "About " + self.city)}</h2>' + "".join(f"<p>{esc(x)}</p>" for x in ps) + "</div>"
        h += '<div class="who" data-noshare>' + "".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in w) + "</div></div>"
        if self.tx and self.tx["T"]:
            h += f'<ol class="tl" data-noshare style="--c:{len(self.tx["T"])}">' + "".join(f'<li><b>{r[0]}</b><h3>{esc(r[1 if zh else 3])}</h3><p>{esc(r[2 if zh else 4])}</p></li>' for r in self.tx["T"]) + "</ol>"
            h += self.strip([(r[2], T(r[0], r[1])) for r in self.tx["H"]])
        return h + "</section>"

    def strip(self, rows):
        q = [(self.photo(w), c) for w, c in rows]
        q = [x for x in q if x[0]]
        return "" if len(q) < 2 else f'<div class="three" style="--c:{len(q)}">' + "".join(f'<figure><img src="{a["f"]}" alt="{esc(c)}" loading="lazy"><figcaption>{esc(c)}</figcaption></figure>' for a, c in q) + "</div>"

    def where(self):
        T, zh = self.T, self.zh
        if not self.c.get("zz") or not self.areas or 0 < len(self.Z) < 3:
            return ""
        P = len(self.Z) > 0          # asking prices; none in Puerto Rico
        h = (f'<section id="where"><h2 data-s="map">{T(self.n("", "富人区在哪") if self.tx else self.n("", "哪里最贵" if P else "哪里收入最高"), "Where the money lives in " + self.city if self.tx else ("The most expensive parts of " if P else "Where incomes are highest in ") + self.city)}</h2>'
             f'<p class="sub">{T("颜色越亮，数值越高。点地图或地名看详情。", "Brighter means higher. Pick a place or tap the map.")}</p>'
             f'<div class="live"><div class="map"><div class="sg" id="mode">' + "".join(f'<button type="button" data-v="{k}"{" class=on" if k == (1 if P else 2) else ""}>{n}</button>' for k, n in ((1, T("挂牌价", "Asking price")), (2, T("家庭收入", "Income")), (3, T("本科学历", "Degrees")), (4, T("华人比例", "Chinese share"))) if P or k > 1) + "</div>"
             f'<svg id="map" viewBox="0 0 1000 1000" role="img" aria-label="{T("各邮编地图", "Map of ZIP codes")}"><g id="mz"></g><g id="lb"></g></svg><button type="button" id="full" hidden>{T("看全图", "Whole map")}</button>'
             f'<div class="key"><span id="k0"></span><i></i><span id="k1"></span><span class="nd">{T("深色：没有数据", "Dark: no data")}</span></div></div><div><div class="pk" id="pk">')
        g = None
        for a in self.areas:
            if a["g"] != g:
                h += ("</div>" if g is not None else "") + f'<div><h4>{esc(a["g"])}</h4>'
                g = a["g"]
            h += f'<button type="button" data-k="{a["k"]}">{esc(a["n"])}</button>'
        h += '</div></div><div class="nb" id="nb" data-noshare>'
        for i, a in enumerate(self.areas):
            q = self.photo(a["w"])
            h += (f'<article id="{a["k"]}"{"" if i == 0 else " hidden"}>' + (f'<div class="ph"><img src="{q["f"]}" alt="{esc(a["n"])}" loading="lazy"></div>' if q else "")
                  + f'<h3>{esc(a["n"])}<small>{esc(a["s"])}</small></h3><p>{esc(a["t"])}</p><dl></dl></article>')
        return h + "</div></div></div></section>"

    def chart(self, cid, label, cls_=""):
        s = self.ch[cid]["s"]
        return (f'<div class="lg" id="{cid}-l"></div>' if len(s) > 1 else "") + f'<svg class="ch {cls_}" id="{cid}" role="img" aria-label="{esc(label)}"></svg>'

    def price(self):
        T, zh, det, m, d = self.T, self.zh, self.det, self.m, self.d
        hv, hi = det["zhvi"], det["hist"]
        h = '<section id="price" class="k2">'
        q = lines([(T("典型房价", "Typical home value"), "v", hv, 1, dict(fill=1, w=2.6)), (T("挂牌中位价", "Median asking price"), "a", [x for x in hi if x[1]], 1, dict(w=1.6))])
        if q:
            if hv and len(hv) > 60:
                a, b = hv[0][1], hv[-1][1]
                yrs = round((len(hv) - 1) / 12)
                g = b / a - 1
                t = T(f"{yrs} 年里，{self.n('', '房价')}" + ("翻了一倍" if .97 <= g < 1.05 else f"涨了 {g:.1f} 倍".replace(".0 倍", " 倍") if g >= 1.05 else f"{'涨' if g >= 0 else '跌'}了 {abs(g) * 100:.0f}%"), f"{self.city} home values are {'up' if g >= 0 else 'down'} {abs(g) * 100:.0f}% in {yrs} years")
                s = self.story(hv)
            else:
                t, s = T(self.n("", "房价走势"), f"{self.city} house prices"), ""
            q.update(f="k", sub=T("美元", "US dollars"), num=[money((hv or [[0, m[4]]])[-1][1], zh), pc(self.ctx["chg"](hv, 12)) if hv else "", T("最新", "latest")])
            self.ch["px"] = q
            h += f'<h2 data-s="px">{t}</h2><p class="sub">{s}</p>'
            if q["n"] > 132:
                h += '<div class="cts"><div class="sg" data-for="px">' + "".join(f'<button type="button" data-v="{v}"{" class=on" if v == "r99999" else ""}>{n}</button>' for v, n in (("r1830", T("5 年", "5 years")), ("r3660", T("10 年", "10 years")), ("r99999", T("全部", "All")))) + "</div></div>"
            h += self.chart("px", t, "tall")
        k, ht, fc = [], det["heat"], m[17]
        if ht:
            k.append((f"{ht[1]}{T(' 分', '')}", T(f"市场冷热，满分 100，越高越抢手。一年前 {ht[2]} 分" if ht[2] is not None else "市场冷热，满分 100，越高越抢手", f"market heat out of 100; {ht[2]} a year ago" if ht[2] is not None else "market heat out of 100"), ""))
        if det["above"] and det["stl"]:
            k.append((f"{det['above'][1]:.0f}%", T(f"的房子加价成交，平均成交价是挂牌价的 {det['stl'][1]:.1f}%", f"sold above asking; the average sale was {det['stl'][1]:.1f}% of list price"), ""))
        if m[9] is not None:
            k.append((f"{m[9]}{T(' 天', ' days')}", T("挂牌天数中位数" + (f"，{m[10]:.1f}% 的房源降过价" if m[10] is not None else ""), "median time on the market" + (f"; {m[10]:.1f}% of listings have cut the price" if m[10] is not None else "")), ""))
        if m[7]:
            k.append((f"{m[7]:,}{T(' 套', '')}", T(f"在售房源，一年{'多了' if (m[8] or 0) >= 0 else '少了'} {abs(m[8] or 0):.1f}%", f"homes for sale, {pc(m[8])} in a year"), ""))
        if fc is not None:
            k.append((pc(fc), T(f"Zillow 预测未来一年的涨幅，全美 {pc(d['fc'][1])}", f"Zillow's forecast for the next year; US {pc(d['fc'][1])}"), cls(fc)))
        sid = next((x for x, v in self.ctx["CS"].items() if v == self.sl), None)
        if sid:
            cs = d["cs"]["m"][sid]
            y = self.ctx["chg"](cs, 12)
            k.append((f"{cs[-1][1]:.1f}", T(f"凯斯席勒房价指数，{month(cs[-1][0], 1)}，一年 {pc(y)}", f"Case-Shiller index, {month(cs[-1][0], 0)}; {pc(y)} in a year"), ""))
        elif self.row and self.row["tax"]:
            k.append((f"{self.row['tax']:.2f}%", T("房产税，每年按房价收", "property tax a year, as a share of the home's value"), ""))
        h += f'<div class="now" style="--c:{min(6, len(k))}">' + "".join(f'<div><b class="{c}">{a}</b><span>{b}</span></div>' for a, b, c in k) + "</div>"
        return h + self.squares() + "</section>"

    def story(self, hv):
        """What the big slump did here, and where today stands against the last peak."""
        T = self.T
        V = {x[0]: x[1] for x in hv}
        ks = [x[0] for x in hv]
        s = ""
        w = [x for x in ks if "2004-06" <= x <= "2010-06"]
        if len(w) > 60:
            pk = max(w, key=lambda x: V[x])
            aft = [x for x in ks if pk < x <= "2014-12"]
            lo = min(aft, key=lambda x: V[x])
            f = 1 - V[lo] / V[pk]
            back = next((x for x in ks if x > lo and V[x] >= V[pk]), None)
            if f >= .06:
                yr = (int(lo[:4]) - int(pk[:4])) + (int(lo[5:7]) - int(pk[5:7])) / 12
                s = T(f"{pk[:4]} 年见顶后，跌了{'不到一' if yr < 1 else f' {yr:.0f} '}年，跌掉 {f * 100:.0f}%" + (f"，到 {back[:4]} 年才回到原来的高点。" if back else "，到现在还没回到原来的高点。"),
                      f"After the {pk[:4]} peak prices fell {f * 100:.0f}% " + (f"over {yr:.0f} year{'s' if round(yr) > 1 else ''}" if yr >= 1 else "within a year") + (f" and took until {back[:4]} to recover." if back else " and have not recovered yet."))
            else:
                s = T(f"2008 年前后全美大跌，这里最多只跌了 {max(f, 0) * 100:.0f}%。", f"The national slump of 2008 took only {max(f, 0) * 100:.0f}% off prices here.")
        r = [x for x in ks if x >= "2021-01"]
        if r:
            q = max(r, key=lambda x: V[x])
            g = V[ks[-1]] / V[q] - 1
            s += T(f"现在比 {q[:4]} 年 {int(q[5:7])} 月的高点低 {abs(g) * 100:.0f}%。", f" They are now {abs(g) * 100:.0f}% below the peak of {month(q, 0)}.") if g < -.01 else T("现在就在历史最高位附近。", " They are now at or close to a record.")
        return s.strip()

    def squares(self):
        T, zh = self.T, self.zh
        A = []
        if self.tx:
            for a in self.areas:
                q = [self.B["zip"][z] for z in a["z"] if z in self.B["zip"] and self.B["zip"][z][4] and self.B["zip"][z][7]]
                if sum(x[7] for x in q) >= 5:
                    A.append((a["n"], sum(x[4] * x[7] for x in q) / sum(x[7] for x in q)))
        else:
            by = {}
            for z in self.Z.values():
                if z[4] and z[7] and z[7] >= 5:
                    by.setdefault(z[10], []).append(z)
            A = [(self.place(k), sum(x[4] * x[7] for x in q) / sum(x[7] for x in q)) for k, q in by.items()]
        A.sort(key=lambda x: -x[1])
        if len(A) < 4:
            return ""
        n = min(8, len(A))
        A = [A[round(i * (len(A) - 1) / (n - 1))] for i in range(n)]
        typ = (self.det["zhvi"] or [[0, self.m[4]]])[-1][1]
        bud = min((2e5, 3e5, 4e5, 5e5, 6e5, 8e5, 1e6, 1.5e6), key=lambda b: abs(math.log(b / typ)))
        f = 1 / 10.764 if zh else 1
        v = [(n, bud / p * f) for n, p in A]
        mx = max(x for _, x in v)
        t = T(f"{bud / 1e4:.0f} 万美元能买多大", f"What ${bud / 1e6:g}m buys" if bud >= 1e6 else f"What ${bud:,.0f} buys")
        s = T(f"按每平方英尺挂牌价算。同样的钱，{gap("在", v[-1][0], "能买到的面积是")}{gap(chr(0), v[0][0], "的")} {v[-1][1] / v[0][1]:.1f} 倍。", f"At asking prices per square foot. The same money buys {v[-1][1] / v[0][1]:.1f} times as much space in {v[-1][0]} as in {v[0][0]}.")
        return (f'<h2 class="nx">{t}</h2><p class="sub">{esc(s)}</p><div class="sq" style="--c:{len(v)}" data-noshare>' + "".join(f'<div><i style="width:{math.sqrt(x / mx) * 100:.1f}%"><b class="n">{x:,.0f}<small> {T("㎡", "sq ft")}</small></b></i><span>{esc(n)}</span></div>' for n, x in v) + "</div>")

    def buy(self):
        T, zh, m, d, p = self.T, self.zh, self.m, self.d, self.p
        c, v, rate = self.row, self.v, self.d["mort_last"][1]
        L = R = ""
        if c and c["tax"]:
            px, rent, kind = re_tools.like(c)
            loan, tax, ins = re_tools.pay(.8 * px, rate), px * c["tax"] / 1200, px * re_tools.A["ins"] / 1200
            tot = loan + tax + ins
            need = re_tools.income_needed(px, rate, c["tax"])
            kn = T(dict(s="独立屋", c="公寓", a="房子")[kind], dict(s="house", c="apartment", a="home")[kind])
            mx = max(tot, rent or 0)
            cell = lambda x, col, l: f'<i style="flex:{x:.0f};background:{col}"><b>{l}</b><span class="n">${x:,.0f}</span></i>'  # noqa: E731
            L = (f'<div><h2>{T("买还是租", "Buy or rent")}</h2><p class="sub">{T(f"一套典型{kn}，{money(px, 1)}，首付两成，房贷利率 {rate:.2f}%。", f"A typical {kn} at {money(px, 0)}, 20% down, {rate:.2f}% mortgage.")}</p><div class="pay" data-noshare>'
                 f'<h4>{T("买，每月", "Buying, a month")}<b>${tot:,.0f}</b></h4><div>{cell(loan, "#6a4fc0", T("还贷款", "Mortgage"))}{cell(tax + ins, "#8465d2", T("税和保险", "Tax and insurance"))}{f"<i style=flex:{mx - tot:.0f};background:none;padding:0></i>" if mx - tot > 1 else ""}</div>')
            if rent:
                L += f'<h4>{T("租，每月", "Renting, a month")}<b>${rent:,.0f}</b></h4><div>{cell(rent, "#1b7da3", T("房租", "Rent"))}{f"<i style=flex:{mx - rent:.0f};background:none;padding:0></i>" if mx - rent > 1 else ""}</div>'
            L += "</div><p>" + T(f"要比较稳妥地买下它，家庭年收入要到 <b>{money(need, 1)}</b>，当地中位数是 {money(c['inc'], 1)}。", f"To carry it comfortably a household needs about <b>{money(need, 0)}</b> a year; the local median is {money(c['inc'], 0)}.")
            if v:
                L += T(f"住满 <b>{v['year']} 年</b>以上，买才比租划算。" if v["year"] else "按默认假设，住满 30 年还是租更划算。", f" Buying wins if you stay <b>{v['year']} years</b> or more." if v["year"] else " On the default assumptions renting stays ahead for 30 years.")
            L += (f'</p><p class="lk"><a class="go" href="{p}/realestate/afford/">{T("按我的收入算", "Use my income")}</a>' + (f'<a class="go" href="{p}/realestate/rent-or-buy/?city={self.sl}">{T("换成我的数字", "Use my numbers")}</a>' if v else "")
                  + f'<a class="go" href="{p}/realestate/compare/?c={self.sl}">{T("和别的城市对比", "Compare cities")}</a></p></div>')
        if m[14]:
            pool = [x for x in d["metros"] if x[14] and x[0] != m[0]]
            if (m[3] or 999) <= 45:
                o, t = sorted(pool, key=lambda x: x[3] or 9999)[:13], T("和别的大城市比", "Against other big cities")
            else:
                o, t = sorted((x for x in pool if self.st in x[1].rpartition(",")[2].strip().split("-")), key=lambda x: x[3] or 9999)[:12], T(f"和{self.stn}别的城市比", f"Against the rest of {self.stn}")
                if len(o) < 5:
                    o, t = sorted(pool, key=lambda x: abs((x[3] or 9999) - (m[3] or 9999)))[:12], T("和大小差不多的城市比", "Against cities of similar size")
            o = sorted([*o, m], key=lambda x: -x[14])
            mx = o[0][14]
            R = f'<div><h2>{t}</h2><p class="sub">{T("房价等于多少年的租金。越长，租房越划算。全美是", "Home price in years of rent. The longer, the better the case for renting. The US figure is")} {d["zus"]["ratio"]:.1f}{T(" 年", "")}{T("。", ".")}</p><div class="rr">'
            for x in o:
                n = self.nm if x is m else self.ctx["metro_name"](x, zh)
                R += f'<div class="{"me" if x is m else ""}"><span>' + (esc(n) if x is m else f'<a href="{p}/realestate/metros/{x[12]}/">{esc(n)}</a>') + f'</span><i><b style="width:{x[14] / mx * 100:.1f}%"></b></i><em class="n">{x[14]:.1f}</em></div>'
            R += f'</div><p class="nt">{self.ctx["living"](zh, p, self.sl, self.nm)}</p></div>'
        return "" if not (L or R) else f'<section class="light" id="buy"><div class="two">{L}{R}</div></section>'

    def invest(self):
        """Rents, and the site's own index on buying to let."""
        T, zh, det, p = self.T, self.zh, self.det, self.p
        e, c = det["zx"]["sfr"], det["zx"]["condo"]
        cols = []
        if det["zori"]:
            q = lines([(T("典型月租", "Typical rent"), "s", det["zori"], 1, dict(fill=1))])
            q.update(f="d0", sub=T("美元一个月", "Dollars a month"), num=[f"${det['zori'][-1][1]:,}", pc(self.ctx["chg"](det["zori"], 12)), T("最新", "latest")])
            self.ch["rent"] = q
            a = det["zori"]
            y = a[-1][1] / a[0][1] - 1
            cols.append(f'<div><h3 data-s="rent">{T(self.n("", "房租"), self.city + " rents")}</h3><p class="sub">{T(f"{a[0][0][:4]} 年以来{chr(28072) if y >= 0 else chr(36300)}了 {abs(y) * 100:.0f}%。", f"{pc(y * 100, 0)} since {a[0][0][:4]}.")}</p>{self.chart("rent", T("房租走势", "Rent"))}</div>')
        if e and c and det["sfr"] and det["condo"]:
            q = lines([(T("独立屋", "Houses"), "v", det["sfr"], 1, {}), (T("公寓", "Condos"), "a", det["condo"], 1, {})])
            q.update(f="k", sub=T("典型价格，美元", "Typical value, US dollars"))
            self.ch["ty"] = q
            a, b = det["sfr"][-1][1], det["condo"][-1][1]
            cols.append(f'<div><h3 data-s="ty">{T("独立屋和公寓", "Houses and condos")}</h3><p class="sub">{T(f"一套独立屋 {money(a, 1)}，公寓 {money(b, 1)}。", f"A typical house is {money(a, 0)}, a condo {money(b, 0)}.")}</p>{self.chart("ty", T("独立屋和公寓", "Houses and condos"))}</div>')
        elif det["hist"] and len(det["hist"]) > 24:
            r = [x for x in det["hist"] if x[2] is not None]
            q = lines([(T("在售房源", "Homes for sale"), "a", r, 2, dict(fill=1))])
            if q:
                q.update(f="n", sub=T("在售房源，套", "Homes for sale"), lo=0)
                self.ch["act"] = q
                cols.append(f'<div><h3 data-s="act">{T("在售房源", "Homes for sale")}</h3><p class="sub">{T("房源多，买家更好还价。", "More listings give buyers more room to bargain.")}</p>{self.chart("act", T("在售房源", "Homes for sale"))}</div>')
        z = ""
        if e:
            s = e["score"]
            i = zx_index.zone(s)
            nm = T(*(("很差", "Poor"), ("偏贵", "Expensive"), ("中性", "Neutral"), ("较好", "Good"), ("极佳", "Excellent"))[i])
            z = (f'<div class="zx"><div><h3><a href="{p}/realestate/zx-index/">{T("珍兴买房指数", "ZX Home-Buying Index")}</a></h3><p class="sub">{T("首付两成买一套独立屋出租，现在划不划算。0 到 100 分，50 是历史中位。", "Whether buying a house to let with 20% down pays now, from 0 to 100; 50 is the historical middle.")}</p></div>'
                 f'<div class="zs"><b class="n">{s:.0f}</b><em>{nm}</em><i><u style="left:{min(98, max(2, s)):.0f}%"></u></i></div>'
                 f'<dl><div><dt>{T("第一年现金回报", "First-year cash return")}</dt><dd>{pc(e["carry"])}</dd></div><div><dt>{T("房价等于几年租金", "Price in years of rent")}</dt><dd>{e["pr"]:.1f}</dd></div><div><dt>{T("模型算的十年年化", "Model return, 10 years a year")}</dt><dd>{pc(e["fit"])}</dd></div></dl></div>')
        return "" if not (cols or z) else f'<section id="rents"><div class="two cs">{"".join(cols)}</div>{z}</section>'

    def work(self):
        T, zh, c, u, p = self.T, self.zh, self.c, self.B["us"], self.p
        g, J = c.get("gdp"), c.get("jobs")
        if not g and not J:
            return ""
        h = f'<section class="light" id="work"><h2>{T(self.n("", "靠什么赚钱"), "How " + self.city + " makes a living")}</h2>'
        k = []
        if g:
            per = g[0] * 1e9 / c["pop"]
            k = [(bn(g[0], zh), T(f"2025 年经济总量，全美第 {g[2]}", f"output in 2025, {nth(g[2])} of {g[3]} metros")),
                 (pc(g[1], 0), T(f"五年增长，全美 +{u['gdp5']}%，没扣物价", f"growth in five years, US +{u['gdp5']}%, before inflation")),
                 (money(per, zh), T(f"平均每人产出，全美 {money(u['gdppc'], 1)}", f"output per person, US {money(u['gdppc'], 0)}"))]
        if c.get("emp"):
            k.append((people(c["emp"], zh) + T("人", ""), T("在这里上班的居民", "residents in work")))
        h += f'<div class="now" style="--c:{len(k)}">' + "".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in k) + "</div>"
        if self.tx and self.tx["E"]:
            h += '<div class="pl">' + "".join(f"<div><h3>{esc(T(r[0], r[2]))}</h3><p>{esc(T(r[1], r[3]))}</p></div>" for r in self.tx["E"]) + "</div>"
        L = R = ""
        if J:
            mx = max(*J, *u["jobs"])
            L = f'<div><h3>{T("大家在哪些行业上班", "Where people work")}</h3><p class="sub">{T("占上班居民的比例。竖线是全美。", "Share of working residents. The line marks the US.")}</p><div class="jb">' + "".join(
                f'<div><span>{T(*SECT[i])}</span><i><b style="width:{J[i] / mx * 100:.1f}%"></b><s style="left:{u["jobs"][i] / mx * 100:.1f}%"></s></i><em class="n">{J[i]:.1f}%</em></div>' for i in sorted(range(13), key=lambda i: -J[i])) + "</div></div>"
        G = ""
        if g:
            y = g[4]
            self.ch["gdp"] = dict(t="cols", l=[str(2001 + i) for i in range(len(y))], s=[dict(n=T("经济总量", "Output"), c="v", y=[None if v is None else round(v * (10 if zh else 1), 1) for v in y])], f="n", sub=T("亿美元，没扣物价", "Billions of dollars, before inflation"))
            x = y[-1] / y[0] if y[0] else None
            G = f'<div class="gd"><h3 data-s="gdp">{T("经济总量，每年", "Output, year by year")}</h3><p class="sub">{T(f"亿美元，没扣物价。2001 年以来是原来的 {x:.1f} 倍。" if x else "亿美元，没扣物价。", f"Billions of dollars, before inflation. {x:.1f} times the 2001 figure." if x else "Billions of dollars, before inflation.")}</p>{self.chart("gdp", T("经济总量", "Output"))}</div>'
        sp = [x for x in c.get("sp", []) if x[0] in self.B["na"]]
        if len(sp) >= 3:
            sp = sorted(sp, key=lambda x: -x[2])[:6 if g else 8]
            mx = math.sqrt(sp[0][2])
            R = f'<div class="spb"><h3>{T("这里特别多的行业", "What it does more than elsewhere")}</h3><p class="sub">{T("和全国平均的密度比，私营企业。", "Private jobs per head of workforce, against the US average.")}</p><div class="jb sp">' + "".join(
                f'<div><span>{self.B["na"][x[0]][0 if zh else 1]}<small>{T(people(x[1], 1) + "个岗位", f"{x[1]:,} jobs")}</small></span><i><b style="width:{math.sqrt(x[2]) / mx * 100:.1f}%"></b></i><em class="n">{x[2]:.1f}{T(" 倍", "x")}</em></div>' for x in sp) + "</div></div>"
        if L or R or G:
            h += f'<div class="two">{L}<div>{R}{G}</div></div>'
        hq, seen = [], set()
        for t in sorted((t for t in c.get("hq", []) if t in self.B["st"]), key=lambda t: -(self.B["st"][t].get("mcap") or 0)):
            r = self.B["st"][t]
            n = re.sub(r"\s*\((Class [A-Z]|[A-Z])\)$|A$", "", r["zh"] if zh else r["en"]) if t in ("GOOGL", "GOOG", "FOXA", "FOX", "NWSA", "NWS") else r["zh"] if zh else r["en"]
            if n in seen:
                continue
            seen.add(n)
            hq.append((n, t, r.get("mcap")))
        if hq:
            cap = lambda v: "" if not v else f"{v / 1e12:.1f} 万亿" if zh and v >= 1e12 else f"{v / 1e8:,.0f} 亿" if zh else f"${v / 1e12:.1f}T" if v >= 1e12 else f"${v / 1e9:,.0f}B"  # noqa: E731
            more = len(hq) - 24
            h += f'<h3 class="nx">{T("总部在这里的上市公司", "Listed companies based here")}</h3><p class="sub">{T("标普 500、纳指 100 和本站跟踪的公司，按市值排，单位美元。", "From the S&P 500, the Nasdaq 100 and others we follow, by market value.")}</p><div class="hq" data-noshare>' + "".join(
                (f'<a href="{p}/stock/{t}.html">' if t in self.B["alls"] else "<span>") + f"{esc(n)}<small>{cap(v)}</small>" + ("</a>" if t in self.B["alls"] else "</span>") for n, t, v in hq[:24]) + (f'<span class="mo">{T(f"还有 {more} 家", f"and {more} more")}</span>' if more > 0 else "") + "</div>"
        return h + "</section>"

    def food(self):
        T = self.T
        if not self.tx:
            return ""
        h = f'<section id="food"><h2>{T(self.n("到", "吃什么、喝什么"), "What to eat and drink in " + self.city)}</h2><div class="food" style="--c:{len(self.tx["F"]) if len(self.tx["F"]) < 6 else 3}">'
        for r in self.tx["F"]:
            q = self.photo(r[6])
            h += "<div>" + (f'<img src="{q["f"]}" alt="{esc(T(r[0], r[1]))}" loading="lazy">' if q else "") + f"<h3>{esc(T(r[0], r[1]))}</h3><p>{esc(T(r[2], r[3]))}</p><small>{esc(T(r[4], r[5]))}</small></div>"
        return h + "</div></section>"

    def play(self):
        T = self.T
        if not self.tx:
            return ""
        q = [(self.photo(r[4]), r) for r in self.tx["P"]]
        q = [x for x in q if x[0]] + [x for x in q if not x[0]]
        w = {2: "两", 3: "三", 4: "四", 5: "五", 6: "六"}
        n = sum(1 for x in q if x[0])
        h = f'<section id="play" class="k2"><h2>{T(f"第一次来，先去这{w[len(q)]}个地方", f"On a first visit, start with these {len(q)}")}</h2><div class="play p{n}">'
        for a, r in q:
            h += (f'<figure><img src="{a["f"]}" alt="{esc(T(r[0], r[1]))}" loading="lazy">' if a else "<figure class=no>") + f"<figcaption><h3>{esc(T(r[0], r[1]))}</h3><p>{esc(T(r[2], r[3]))}</p></figcaption></figure>"
        return h + "</div></section>"

    def schools(self):
        T, zh, s = self.T, self.zh, self.c.get("sch")
        if not s:
            return ""
        s = [x for x in s if "Global" not in x[0] or self.tx is None][:8]
        mx = max(x[1] for x in s)
        n = self.c["schn"]
        h = f'<section class="light" id="school"><h2>{T("有哪些大学", "Colleges and universities")}</h2><p class="sub">{T(f"都市区里有 {n} 所授学位的高校，" + ("先列研究型大学，" if n > 4 else "") + "人数是一学年的注册学生。", f"{n} degree-granting institution{chr(115) if n > 1 else str()} in the metro, by students enrolled over a school year" + (", research universities first." if n > 4 else "."))}</p>'
        if self.tx:
            h += self.strip([("sch:" + x[0], school(x[0], zh, self.B)) for x in s[:4]])
        h += '<div class="un">'
        for a, k, ctl, city, _ in s:
            nm = school(a, zh, self.B)
            pl = self.place(city + ", ") if zh else city
            h += (f'<div><span><b>{esc(nm)}</b>' + (f"<small>{esc(school(a, 0, self.B))}</small>" if zh and nm != school(a, 0, self.B) else "") + f'</span><p>{T("公立" if ctl == 1 else "私立", "Public" if ctl == 1 else "Private")}{T("，", ", ")}{esc(pl)}</p><i><u style="width:{k / mx * 100:.1f}%"></u></i><em class="n">{k:,}</em></div>')
        h += "</div>"
        if self.tx and self.tx["S"]:
            h += f'<div class="k12"><h3>{T("中小学", "Schools for children")}</h3><p>{esc(T(*self.tx["S"][0]))}</p></div>'
        return h + "</section>"

    def weather(self):
        T, zh, w = self.T, self.zh, self.c.get("wx")
        if not w:
            return ""
        hi, lo, rain, snow, _ = w
        f = (lambda v: v) if zh else (lambda v: v * 1.8 + 32)
        top, bot = max(hi) + 3, min(lo) - 3
        ok = [17.5 <= x <= 27.4 for x in hi]
        n = sum(ok)
        mth = lambda i: f"{i + 1} 月" if zh else "January February March April May June July August September October November December".split()[i]  # noqa: E731
        a, b = max(range(12), key=lambda i: hi[i]), min(range(12), key=lambda i: lo[i])
        s = (T("橙色的月份，白天 18 到 27 度，最舒服。", "The orange months are the pleasant ones, with highs of 64 to 81°F. ") if n else T("没有哪个月白天落在 18 到 27 度。", "No month has average highs between 64 and 81°F. "))
        s += T(f"最热是 {mth(a)}，白天平均 {round(hi[a])} 度；最冷是 {mth(b)}，夜里平均 {round(lo[b])} 度。", f"{mth(a)} is hottest, with highs around {round(f(hi[a]))}°F; {mth(b)} is coldest, with lows around {round(f(lo[b]))}°F.")
        if rain:
            s += T(f"一年降水约 {rain * 25.4:,.0f} 毫米", f" A year brings about {rain:.0f} inches of rain") + (T(f"，下雪约 {snow * 2.54:.0f} 厘米。", f" and {snow:.0f} inches of snow.") if snow and snow >= 1 else T("。", "."))
        h = f'<section id="weather"><h2>{T("天气怎么样，什么时候去最好" if self.tx else "天气怎么样", "Weather, and when to visit" if self.tx else "What the weather is like")}</h2><p class="sub">{s}</p><div class="wx" data-noshare>'
        for i in range(12):
            y0, y1 = (lo[i] - bot) / (top - bot) * 100, (hi[i] - bot) / (top - bot) * 100
            h += f'<div{" class=ok" if ok[i] else ""}><div><i style="bottom:{y0:.1f}%;height:{y1 - y0:.1f}%"><b class="n">{round(f(hi[i]))}°</b><s class="n">{round(f(lo[i]))}°</s></i></div><span>{T(f"{i + 1} 月", MON[i])}</span></div>'
        return h + "</div></section>"

    def ziplist(self, mon):
        T, zh = self.T, self.zh
        big = 8 if len(self.Z) > 40 else 4
        L = sorted((r for r in self.Z.values() if r[7] and r[7] >= big), key=lambda r: -r[3])
        if len(L) < 3:
            return "", big
        mx = L[0][3]
        h = (f'<section id="zips" class="k2"><div class="hd"><div><h2>{T(f"{len(L)} 个邮编，各多少钱", f"{len(L)} ZIP codes, price by price")}</h2><p class="sub">{T(f"{mon}挂牌中位价，在售不到 {big} 套的不列。房源换一批，中位价也会大变，单个邮编的涨跌别看得太重。", f"Median asking prices in {mon}; places with fewer than {big} listings are left out. A new batch of listings can move a small ZIP code a lot.")}</p></div>'
             '<div class="sg" id="zs">' + "".join(f'<button type="button" data-v="{i}"{" class=on" if i == 0 else ""}>{t}</button>' for i, t in enumerate((T("最贵", "Most expensive"), T("最便宜", "Cheapest"), T("涨得最多", "Rising"), T("跌得最多", "Falling"), T("卖得最快", "Fastest")))) + "</div></div>"
             f'<div class="zl"><div class="h"><span>{T("邮编", "ZIP code")}</span><span class="d"></span><em>{T("挂牌中位价", "Asking price")}</em><em>{T("一年", "1 year")}</em><em class="d">{T("挂牌天数", "Days listed")}</em></div><div id="zl">')
        for r in L[:12]:
            h += (f'<div><span><b>{r[0]}</b><small>{esc(self.place(r[10]))}</small></span><i><u style="width:{r[3] / mx * 100:.1f}%"></u></i><em class="n">${r[3]:,}</em><em class="n {cls(r[5])}">{pc(r[5])}</em><em class="n d">{"—" if r[6] is None else r[6]}</em></div>')
        q = urllib.parse.quote(f"{self.city}, {self.st}")
        return h + "</div></div>" + (f'<button type="button" class="more" id="more">{T("显示全部", "Show all")}</button>' if len(L) > 12 else "") + f'<a class="go zm" href="{self.p}/realestate/map/#q={q}">{T("在全美房价地图上看", "See the US price map")}</a></section>', big

    def rel(self):
        T, zh, p, d = self.T, self.zh, self.p, self.d
        same = sorted((x for x in d["metros"] if x[0] != self.m[0] and self.st in x[1].rpartition(",")[2].strip().split("-")), key=lambda x: x[3] or 9999)[:12]
        if not same:
            same = sorted((x for x in d["metros"] if x[0] != self.m[0]), key=lambda x: abs((x[3] or 9999) - (self.m[3] or 9999)))[:8]
            t = T("大小差不多的城市", "Cities of similar size")
        else:
            t = T(f"{self.stn}别的城市", f"Elsewhere in {self.stn}")
        return f'<section class="rels"><h2>{t}</h2><div class="rel">' + "".join(
            f'<a href="{p}/realestate/metros/{x[12]}/"><b>{esc(self.ctx["metro_name"](x, zh))}</b><span>{money(x[4], zh)}</span><em class="{cls(x[5])}">{pc(x[5])}</em></a>' for x in same) + f'</div><p class="lk"><a class="go" href="{p}/realestate/metros/">{T("全部 935 个城市", "All 935 metros")}</a></p></section>'

    def faqs(self, mon):
        T, m, d, det, c, zh = self.T, self.m, self.d, self.det, self.c, self.zh
        nm, price, rr = self.n(), m[4], m[14]
        hv = det["zhvi"]
        q = []
        if hv:
            y = self.ctx["chg"](hv, 12)
            q.append((T(f"{nm}房价多少钱？", f"How much is a house in {self.city}?"), T(f"典型房价是 {money(hv[-1][1], 1)}（Zillow，{month(hv[-1][0], 1)}），一年 {pc(y)}。" + (f"在售房源的挂牌中位价是 {money(price, 1)}。" if price else ""),
                      f"The typical home value is {money(hv[-1][1], 0)} (Zillow, {month(hv[-1][0], 0)}), {pc(y)} in a year." + (f" The median asking price is {money(price, 0)}." if price else ""))))
        elif price:
            q.append((T(f"{nm}房价多少钱？", f"How much is a house in {self.city}?"), T(f"{mon}在售房源的挂牌中位价是 {money(price, 1)}，一年 {pc(m[5])}。", f"The median asking price in {mon} was {money(price, 0)}, {pc(m[5])} in a year.")))
        if self.areas:
            a = self.areas[:4]
            if self.tx:          # written up in map order, so rank by asking price here
                pz = base()["zip"]
                pr = lambda x: max([pz[z][3] or 0 for z in x["z"] if z in pz] or [0])
                a = sorted(self.areas, key=pr, reverse=True)[:4]
            sep = T("、", ", ")
            q.append((T(f"{nm}的富人区在哪里？", f"What are the wealthy areas of {self.city}?"), T("房价和收入最高的地方包括" + ("" if self.tx or not a[0]["n"][:1].isascii() else " "), "The most expensive and best-paid places include ") + sep.join(x["n"] + (f" {x['s']}" if not self.tx and x["s"] else "") for x in a) + T("。地图上可以看每个邮编的房价、收入和学历。", ". The map shows prices, incomes and degrees by ZIP code.")))
        if rr and m[13]:
            q.append((T(f"在{nm}买房还是租房划算？", f"Is it better to buy or rent in {self.city}?"), T(f"典型月租 {m[13]:,} 美元，房价等于 {rr:.1f} 年租金，全美是 {d['zus']['ratio']:.1f} 年。一般低于 15 年偏向买，高于 20 年偏向租。", f"Typical rent is ${m[13]:,} a month and a home costs {rr:.1f} years of rent, against {d['zus']['ratio']:.1f} for the US. Below 15 usually favors buying, above 20 renting.")))
        if c.get("jobs") and c.get("sp"):
            sp = [self.B["na"][x[0]][0 if zh else 1] for x in sorted(c["sp"], key=lambda x: -x[2])[:4] if x[0] in self.B["na"]]
            i = max(range(13), key=lambda i: c["jobs"][i])
            e = "、".join(r[0] for r in self.tx["E"]) if self.tx and zh else ", ".join(r[2].lower() if r[2][:2] != "AI" else r[2] for r in self.tx["E"]) if self.tx else None
            q.append((T(f"{nm}的主要产业是什么？", f"What are the main industries in {self.city}?"), T((f"主要靠{e}。" if e else "") + f"雇人最多的是{SECT[i][0]}，占 {c['jobs'][i]:.0f}%；比全国集中得多的行业有{'、'.join(sp)}。", (f"Its pillars are {e}. " if e else "") + f"{SECT[i][1]} employs the most people ({c['jobs'][i]:.0f}%). Industries far more concentrated here than nationally: {', '.join(x[0].lower() + x[1:] if x[:2] != 'IT' else x for x in sp)}.")))
        if c.get("sch"):
            q.append((T(f"{nm}有哪些大学？", f"Which universities are in {self.city}?"), T("有", "They include ") + T("、", ", ").join(school(x[0], zh, self.B) for x in c["sch"][:5]) + T(f"等 {c['schn']} 所高校。" if c["schn"] > 5 else "。", ".")))
        return q

    def page(self):
        T, zh, p, d, m = self.T, self.zh, self.p, self.d, self.m
        mon = month(d["rdc_month"], zh)
        path = f"{p}/realestate/metros/{self.sl}/"
        yr = d["rdc_month"][:4]
        S = [("know", T(self.n("认识"), "About"), self.know()), ("where", T("富人区在哪", "Best areas"), self.where()), ("price", T("房价", "Prices"), self.price()), ("buy", T("买还是租", "Buy or rent"), self.buy()), ("rents", T("房租", "Rents"), self.invest()),
             ("work", T("经济产业", "Economy"), self.work()), ("food", T("吃喝", "Food"), self.food()), ("play", T("玩什么", "Sights"), self.play()), ("school", T("学校", "Schools"), self.schools()), ("weather", T("天气", "Weather"), self.weather())]
        hero = self.hero(mon)
        zl, big = self.ziplist(mon)
        S.append(("zips", T("各邮编房价", "ZIP codes"), zl))
        S = [x for x in S if x[2]]
        jump = f'<nav class="jump" id="jump" aria-label="{T("本页内容", "On this page")}">' + "".join(f'<a href="#{i}">{t}</a>' for i, t, _ in S) + "</nav>"
        qas = self.faqs(mon)
        body = hero + jump + "".join(x[2] for x in S) + self.rel() + (f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f'<details{"" if i else " open"}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>' for i, (a, b) in enumerate(qas)) + "</div></section>")
        cr = ""
        ph = [x for x in self.used if x["f"] != (self.B["ph"].get("hero:" + self.sl) or {}).get("f")]
        if ph:
            cr = f'<details class="cre"><summary>{T(f"照片来自维基共享资源，共 {len(ph)} 张，点开看作者", f"Photo credits: {len(ph)} from Wikimedia Commons")}</summary><p>' + T("；", "; ").join(f'<a href="{esc(x["page"])}" rel="nofollow noopener" target="_blank">{esc(T(x.get("zh") or x["t"], x["t"]))}</a> {esc(x["by"][:60])}, {esc(x["lic"])}' for x in ph) + "</p></details>"
        body += (f'<section class="src"><p>{T("房价和租金：Zillow、Realtor.com；人口、收入、学历和就业：美国人口普查局；经济总量：美国经济分析局；学生数：美国教育部；气温：NOAA 1991–2020 年平均。挂牌价是要价，不是成交价。仅供参考，不构成投资建议。", "Prices and rents: Zillow and Realtor.com. People, incomes, degrees and jobs: US Census Bureau. Output: Bureau of Economic Analysis. Students: Department of Education. Weather: NOAA averages for 1991–2020. Asking prices are not sale prices. For reference only, not investment advice.")}</p>{cr}</section>')
        hv = self.det["zhvi"]
        title = T(f"{self.n()}房价{yr}：走势、富人区地图、产业、学校和生活（{m[1]}）| 珍兴资本", f"{self.city}, {self.st} house prices {yr}: trends, best areas, economy, schools | ZX Capital")
        v = hv[-1][1] if hv else m[4]
        yrs = f"{round(len(hv) / 12)} " if hv else "十"
        desc = T(f"{self.n()}典型房价 {money(v, 1)}" + (f"，月租 {m[13]:,} 美元" if m[13] else "") + f"。一页看懂：{yrs}年房价走势、哪里最贵、买还是租、靠什么产业赚钱、有哪些大学" + ("、吃什么玩什么" if self.tx else "、天气怎么样") + f"，以及 {len(self.Z)} 个邮编的房价。",
                 f"{self.city} homes are worth {money(v, 0)}" + (f" and rent for ${m[13]:,} a month" if m[13] else "") + f". Price history since {hv[0][0][:4] if hv else 2016}, a map of the most expensive areas, buying against renting, the local economy, universities" + (", food and sights" if self.tx else ", weather") + f" and prices in {len(self.Z)} ZIP codes.")
        crumbs = [(T("首页", "Home"), f"{p}/"), (T("美国房价", "US house prices"), f"{p}/realestate/"), (T("城市", "Metros"), f"{p}/realestate/metros/"), (self.nm, path)]
        ld = seo.ld({"@type": "Dataset", "name": T(f"{self.n()}房价", f"{self.city}, {self.st} house prices"), "description": desc, "url": SITE + path, "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True}, crumbs, qas, d["updated"][:10])
        data = dict(ch=self.ch, file="zx-" + self.sl, nm=self.nm, sl=self.sl if self.c.get("zz") else "", big=big, Z={z: [r[3], r[4], r[5], r[6], r[7], self.place(r[10])] for z, r in self.Z.items()},
                    N={a["k"]: a["z"] for a in self.areas})
        zx_ui.page(self.lang, title, desc, path, f'<main class="ct">{body}</main>', "city", data, "/realestate/metros/", ld, extra_js=("cityd.js", "plot.js"), css=("shr.css",))


def make(d, detail, us_z, rows, verdicts, ctx, only=None):
    """ctx: principal, metro_name, chg, living, METRO_ZH from gen_realestate and imgs."""
    n = 0
    home = {"Oakland": {"CA"}, "Berkeley": {"CA"}, "Fremont": {"CA"}, "Stanford": {"CA"}, "Pasadena": {"CA", "TX"}, "Hollywood": {"FL", "CA"}, "Cambridge": {"MA"}, "Oxford": {"MS"}, "Paris": {"TX"}, "Moscow": {"ID"}, "Rome": {"GA", "NY"},
            "Athens": {"GA"}, "Manchester": {"NH"}, "Manhattan": {"KS", "NY"}, "Brooklyn": {"NY"}, "Princeton": {"NJ"}, "Alexandria": {"VA", "LA"}, "Georgetown": {"TX", "DC"}, "Troy": {"NY", "MI"}, "Mexico": {"MO"}, "Holland": {"MI"}, "Lebanon": {"PA", "TN"}}
    for m in d["metros"]:               # the bigger metros, by the state people mean
        if m[2] and (m[3] or 999) <= 130:
            a, st = ctx["principal"](m[1])
            home.setdefault(a, set()).add(st)
    home.get("Richmond", set()).add("CA")
    ctx = dict(ctx, HOME=home)
    for m in d["metros"]:
        if only and m[12] not in only:
            continue
        for lang in ("zh", "en"):
            City(lang, d, m, detail[m[0]], us_z, rows.get(m[12]), verdicts.get(m[12]), ctx).page()
        n += 1
    return n
