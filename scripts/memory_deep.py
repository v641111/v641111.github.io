# -*- coding: utf-8 -*-
"""The memory section: /industry/memory/ (overview) and its seven pages, + /zh/ (called by gen_industry.main).

Prices, stocks and accounts refresh by themselves (data/memory_spot.json, data/memory_stocks.json with its "more" block);
content/memory_deep.json is kept by hand (rankings, exports, capacity, HBM). The parts with their own drawings are in
memory_page.py; everything else is charts described as data for assets/zx/plot.js, with the markup helpers of the Tesla
section. The pages say nothing about where figures come from, at the owner's wish; photo and CC BY credits must stay.
"""
import datetime as dt
import json
import os
import re

import gen_industry_tesla as te
import memory_page
import zx_ui
from memory_page import CO, cls, pct

esc = zx_ui.esc
BASE = "/industry/memory/"
DOMAIN = "https://zxcapitalgroup.com"
# (path, English, Chinese); the menu's third level has the same list (THIRD in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "dram.html", "DRAM Prices", "DRAM 价格"), (BASE + "nand.html", "NAND Prices", "NAND 价格"), (BASE + "hbm.html", "HBM", "HBM"),
         (BASE + "cycle.html", "Cycle & Supply", "供需周期"), (BASE + "makers.html", "Makers", "厂商财报"), (BASE + "stocks.html", "Stocks", "存储股"), (BASE + "news.html", "News", "动态")]
sec, svg, ctl, tiles, bars, table, head, faq, foot = te.sec, te.svg, te.ctl, te.tiles, te.bars, te.table, te.head, te.faq, te.foot
GB = {"ddr5_16g_spot": 2, "ddr5_16g_contract": 2, "ddr4_16g_spot": 2, "ddr4_8g_contract": 1, "gddr6_8g_spot": 1}


def money(v, zh, d=None):
    """Billions of dollars, in words."""
    return te.usd(v * 1e3, zh, d)


def tabs(cur, zh):
    p = "/zh" if zh else ""
    name = next(c if zh else e for u, e, c in PAGES if u == cur)
    me = "存储芯片" if zh else "Memory chips"
    bc = f'<a href="{p}/">{"首页" if zh else "Home"}</a><span>/</span><a href="{p}/industry/">{"行业研究" if zh else "Industry"}</a><span>/</span>' + (f'<a href="{p}{BASE}">{me}</a><span>/</span>{name}' if cur != BASE else me)
    return (f'<div class="bar1"><div class="cr">{bc}</div><nav class="btb" aria-label="{"存储板块" if zh else "Memory section"}">'
            + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{c if zh else e}</a>' for u, e, c in PAGES) + "</nav></div>"
            "<script>(function(n){var a=n.querySelector('[aria-current]');n.scrollLeft=a.offsetLeft-n.offsetLeft-(n.clientWidth-a.offsetWidth)/2})(document.querySelector('.btb'))</script>")


def tight(s):
    """Chinese dates the way memory_page.py and memory.js write them, without spaces: 2026年12月24日."""
    s = re.sub(r"(?<!近 )(\d{1,2}) 月 ?(\d{1,2}) 日", r"\1月\2日", s)
    return re.sub(r"(?<!近 )(?<![\d.])(\d{1,2}) 月", r"\1月", re.sub(r"(?<![\d.])(\d{4}) 年", r"\1年", re.sub(r"(?<![\d.])(\d{4}) 年 (?=\d{1,2} ?月)", r"\1年", s)))


def brief(s, n=158):
    """An English description cut at a sentence or a comma, not in the middle of a word."""
    out = ""
    for x in re.split(r"(?<=\.)\s", s):
        if len(out) + len(x) + 1 > n:
            break
        out = (out + " " + x).strip()
    return out if len(out) > 70 else s[:n].rsplit(",", 1)[0] + "."


def mend(q):
    """2026-12-03 -> 2026-11-30: a quarter that closes in the first days of a month is named after the month before."""
    d = dt.date.fromisoformat(q)
    return (d.replace(day=1) - dt.timedelta(days=1)).isoformat() if d.day <= 10 else q


class Section:
    def __init__(self, P, K, S):
        self.P, self.K, self.S, self.zh, self.lang = P, K, S, P.zh, P.lang
        self.X = S.get("more") or {}
        self.T = P.T
        self.now = P.M["spot_now"]["date"]
        # the overview's parts work out the lines the other pages quote
        self.part = {"hero": P.hero(), "ridge": P.ridge(), "spot": P.versus("DRAM")}
        self.facts()

    # ------------------------------------------------------------ helpers
    def d(self, s, year=False):
        return te.day(s, self.zh, year)

    def m(self, s, year=True):
        if self.zh:
            return te.month(s, 1) if year else f"{int(s[5:7])} 月"
        return f"{dt.date(int(s[:4]), int(s[5:7]), 1):{'%b %Y' if year else '%B'}}"

    def daily(self, key, name=None):
        """{date: price} of one spot product: the prints on file and the daily table."""
        out = {d: v[key] for d, v in (self.P.HJ.get("items") or {}).items() if v.get(key)}
        out.update(self.P.prints(name) if name else {})
        return dict(sorted(out.items()))

    def weekly(self, S):
        """Friday grid for several products, each at its last known price."""
        end = max(max(s) for s in S)
        d = dt.date.fromisoformat(min(min(s) for s in S))
        x = []
        while d.isoformat() < end:
            x.append(d.isoformat())
            d += dt.timedelta(days=7)
        x.append(end)
        ys = []
        for s in S:
            ks, i, v, y = list(s), 0, None, []
            for g in x:
                while i < len(ks) and ks[i] <= g:
                    v = s[ks[i]]
                    i += 1
                y.append(v)
            ys.append(y)
        return x, ys

    def write(self, cur, title, desc, body, qas, ch=None, alt=None, js=None, asof=None, extra=()):
        zh, p = self.zh, self.P.p
        path = p + cur
        if zh:
            title, desc, body = tight(title), tight(desc), tight(body)
            qas, ch, alt = (json.loads(tight(json.dumps(v, ensure_ascii=False))) if v else v for v in (qas, ch, alt))
        name = next(c if zh else e for u, e, c in PAGES if u == cur)
        trail = [("首页" if zh else "Home", p + "/"), ("行业研究" if zh else "Industry research", p + "/industry/"), ("存储芯片" if zh else "Memory chips", p + BASE)] + ([(name, path)] if cur != BASE else [])
        ld = self.P.G.seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path, "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "ZX Capital"},
                              "temporalCoverage": f"{self.P.ms[0]}/{self.now}"}, trail, qas, asof or self.now)
        data = dict(js or {}, now=self.now, months=self.P.ms, ch=ch or {}, file="zx-memory")
        if js and "ix" in js:  # zx_home.py reads now, months and ix from the overview
            data = dict(now=self.now, months=self.P.ms, **js, ch=ch or {}, file="zx-memory")
        if alt:
            data["alt"] = alt
        zx_ui.page(self.lang, title, desc if zh else brief(desc), path, f'<main class="mm tl">{tabs(cur, zh)}{body}</main>', "memory", data, cur if cur == BASE else "industry", ld,
                   extra_js=("plot.js",), css=("btabs.css", "shr.css", "tesla.css"), share=True)
        return path

    def end(self, links):
        return foot("", links, self.zh)

    def monthly(self, title, ids, index=False, names=None, note="", show=7):
        """Month-by-month prices in dollars, newest first, all of it in the page's text: search engines and AI
        assistants quote a dated table like this one, and cannot read prices that only a chart holds.
        Past the first rows it folds; a button opens the rest."""
        P, T, ms = self.P, self.T, self.P.ms
        G = lambda v: "–" if v is None else f"${v:,.2f}"
        nows = [P.P[k]["now"] for k in ids]
        rows = []
        if any(nows):
            d = max(n[0] for n in nows if n)
            rows.append([f'{self.m(d[:7])}<small>{T(f"到 {self.d(d)}", f"to {self.d(d)}")}</small>'] + ([f'{P.X["all_now"]:,.0f}'] if index and P.X.get("all_now") else ["–"] if index else [])
                        + [G(n[1]) if n else "–" for n in nows])
        der, star = set(P.M["nand_derived"]), False
        for i in range(len(ms) - 1, -1, -1):
            c = [self.m(ms[i])] + ([f'{P.X["all"][i]:,.0f}'] if index else [])
            for k in ids:
                v = P.P[k]["values"][i]
                e = k == "nand_128_contract" and ms[i] in der and v is not None
                star = star or e
                c.append(G(v) + ("*" if e else ""))
            rows.append(c)
        hd = [T("月份", "Month")] + ([T("珍兴指数", "ZX index")] if index else []) + [f"{a}<small>{b}</small>" if b else a for a, b in names or [(esc(P.name(k)), esc(P.P[k]["unit_zh" if self.zh else "unit_en"])) for k in ids]]
        tb = ('<div class="tw mpt"><table class="tb"><thead><tr>' + "".join(f'<th{"" if i else " class=l"}>{x}</th>' for i, x in enumerate(hd)) + "</tr></thead><tbody>"
              + "".join(f'<tr{" class=x" if j >= show else ""}>' + "".join(f'<td{"" if i else " class=l"}>{x}</td>' for i, x in enumerate(c)) + "</tr>" for j, c in enumerate(rows)) + "</tbody></table></div>")
        more = (f'<button type="button" class="mpb" onclick="this.previousElementSibling.classList.add(\'all\');this.remove()">{T(f"展开全部 {len(rows)} 个月", f"Show all {len(rows)} months")}</button>' if len(rows) > show else "")
        return sec(title, note + T("现货是当月最后一次报价，合约是当月谈定的价格。", "Spot is the last price of each month; contract is the price agreed for that month.")
                   + (T("带 * 的由公布的涨跌幅倒推。", " * Worked back from the reported change.") if star else ""), tb + more)

    # ------------------------------------------------------------ figures used on more than one page
    def facts(self):
        P, K, X, F = self.P, self.K, self.X, {}
        q = {x["n"]: x for x in P.pairs()}
        a = q["DDR5 16Gb"]
        F["d5s"], F["d5c"] = a["sl"][1], a["cl"][1]
        F["d5cm"] = a["cl"][0]
        F["gap"] = (F["d5s"] / F["d5c"] - 1) * 100
        d5 = P.M.get("ddr5_contract") or {}
        yr = f"{int(F['d5cm'][:4]) - 1}{F['d5cm'][4:]}"
        F["d5y"] = d5.get(yr)
        F["waf"] = P.cur("wafer_512_spot")
        top, F["wtopm"] = max((v, d) for d, v in P.prints("512Gb TLC").items())
        F["wtop"] = top
        F["wdd"] = (F["waf"] / top - 1) * 100
        hb = P.M["hbm"]
        F["h_now"] = [r for r in hb if r["gen"] == "HBM4" and r["kind"] == "report"][-1]
        F["h_next"] = next((r for r in hb if r["gen"] == "HBM4" and r["kind"] == "fcst" and r["period"] > F["h_now"]["period"]), None)
        B = X["books"]["MU"]
        # the first rows can be years apart: start where every quarter is there
        i0 = next(i for i in range(len(B["q"])) if all((dt.date.fromisoformat(B["q"][j + 1]) - dt.date.fromisoformat(B["q"][j])).days < 110 for j in range(i, len(B["q"]) - 1)))
        self.B = {k: v[i0:] for k, v in B.items()}
        self.B["sh"] = [v or next((x for x in self.B["sh"][i:] if x), None) or next(x for x in self.B["sh"][i::-1] if x) for i, v in enumerate(self.B["sh"])]
        self.gm = [g / r * 100 for g, r in zip(self.B["gp"], self.B["rev"])]
        self.days = [None if v is None else v / c * 91 for v, c in zip(self.B["inv"], self.B["cogs"])]
        F["gm"], F["gmq"] = self.gm[-1], self.B["q"][-1]
        R = K["rank"]["DRAM"]
        F["rk"], F["rk0"] = R[-1], R[-2]
        F["nk"], F["nk0"] = K["rank"]["NAND"][-1], K["rank"]["NAND"][-2]
        st = self.S["stocks"]
        F["avgdd"] = sum(x["dd"] for x in st.values()) / len(st)
        F["mu"] = st["MU"]
        ko = K["korea"]
        ys = sorted(k for k in ko if k.isdigit())
        F["ko"] = (f"{ys[-1]}-{len(ko[ys[-1]]):02d}", ko[ys[-1]][-1], (ko[ys[-1]][-1] / ko[ys[-2]][len(ko[ys[-1]]) - 1] - 1) * 100)
        self.F = F

    def says(self):
        """key: figure, what it is, the page in one or two sentences. The overview and the pages share it."""
        T, F, K = self.T, self.F, self.K
        zh = self.zh
        h, n = F["h_now"], F["h_next"]
        sh = K["hbm"]["share"]
        rk = F["rk"]
        mu = F["mu"]
        o = K["outlook"]["price"]
        fp = [n for n in self.P.M["news"] if len(n["date"]) == 10][0]
        r = lambda v: T(f"{v[0]:+d}% 到 {v[1]:+d}%", f"{v[0]:+d}% to {v[1]:+d}%").replace("-", "−").replace("+0%", "0%")  # noqa: E731
        self.rng = r
        gap = F["gap"]
        return {
            "dram": (f"${F['d5s']:,.2f}", T("DDR5 16Gb 现货", "DDR5 16Gb spot"),
                     T(f"DDR5 16Gb 现货 {F['d5s']:.2f} 美元，比 {self.m(F['d5cm'], False)}合约价{'低' if gap < 0 else '高'} {abs(gap):.1f}%。合约价一年里从 {F['d5y']:.1f} 涨到 {F['d5c']:.0f} 美元，涨幅已经放缓。",
                       f"A 16Gb DDR5 chip is ${F['d5s']:.2f} spot, {abs(gap):.1f}% {'below' if gap < 0 else 'above'} the {self.m(F['d5cm'], False)} contract. Contracts went from ${F['d5y']:.1f} to ${F['d5c']:.0f} in a year, but the rise is slowing.")),
            "nand": (f"${F['waf']:,.2f}", T("512Gb 晶圆现货", "512Gb wafer spot"),
                     T(f"512Gb TLC 晶圆现货 {F['waf']:.2f} 美元，比 {self.m(F['wtopm'], False)}高点低 {abs(F['wdd']):.0f}%。NAND 比 DRAM 先转弱，机构预计 2027 年一季度合约价 {r(o[-1][2])}。",
                       f"The 512Gb TLC wafer is ${F['waf']:.2f}, {abs(F['wdd']):.0f}% below its {self.m(F['wtopm'], False)} high. NAND has weakened before DRAM; contract forecasts for early 2027 are {r(o[-1][2])}.")),
            "hbm": (f"${h['lo']:.1f}", T(f"HBM4 每 GB，{h['period']} 年价", f"HBM4 per GB, {h['period']}"),
                    T(f"HBM4 {h['period']} 年约 {h['lo']:.1f} 美元/GB，{n['period']} 年预计 {n['lo']}–{n['hi']} 美元。三星份额预计从 {sh['samsung'][0]}% 升到 {sh['samsung'][1]}%，超过 SK 海力士。",
                      f"HBM4 costs about ${h['lo']:.1f} per GB in {h['period']} and is forecast at ${n['lo']}–{n['hi']} in {n['period']}. Samsung's share is expected to go from {sh['samsung'][0]}% to {sh['samsung'][1]}%, past SK hynix.")),
            "cycle": (f"{F['gm']:.0f}%", T("美光毛利率", "Micron gross margin"),
                      T(f"美光毛利率 {F['gm']:.1f}%，前几轮周期的顶点最高只有 {max(self.gm[:-14]):.0f}%。各家新厂大多要到 2027 年下半年以后才有产出，2027 年供给仍然偏紧。",
                        f"Micron's gross margin is {F['gm']:.1f}%; earlier cycles topped out at {max(self.gm[:-14]):.0f}%. Most new fabs yield little before late 2027, so supply stays tight through that year.")),
            "makers": (te.usd(rk[-1] * 1e3, zh, 0) if zh else f"${rk[-1]:.0f}B", T(f"{te.qn(rk[0], 1)} DRAM 营收", f"DRAM revenue, {te.qn(rk[0], 0)}"),
                       T(f"{te.qn(rk[0], 1)}全球 DRAM 营收 {rk[-1] * 10:,.0f} 亿美元，环比增长 {(rk[-1] / F['rk0'][-1] - 1) * 100:.0f}%。三星、SK 海力士、美光合计占 {sum(rk[1:4]) / rk[-1] * 100:.0f}%。",
                         f"DRAM revenue was ${rk[-1]:.0f} billion in {te.qn(rk[0], 0)}, up {(rk[-1] / F['rk0'][-1] - 1) * 100:.0f}% on the quarter. Samsung, SK hynix and Micron took {sum(rk[1:4]) / rk[-1] * 100:.0f}% of it.")),
            "stocks": (pct(F["avgdd"], 0), T("七只存储股平均距高点", "seven stocks, from their highs"),
                       T(f"美光 {mu['px']:,.0f} 美元，比 {self.d(mu['hi_date'])}的高点低 {abs(mu['dd']):.0f}%，市盈率 {mu['pe']:.1f} 倍。这一轮股价先见顶，芯片价格几个月后才见顶。",
                         f"Micron is ${mu['px']:,.0f}, {abs(mu['dd']):.0f}% below its {self.d(mu['hi_date'])} high, at {mu['pe']:.1f} times earnings. The shares peaked months before chip prices did.")),
            "news": (self.d(fp["date"]), T("最近更新", "latest"), re.split(r"(?<=。)" if zh else r"(?<=\.)\s", fp["zh" if zh else "en"])[0]),
        }

    # ------------------------------------------------------------ overview
    def overview(self):
        P, T, p = self.P, self.T, self.P.p
        W = self.says()
        ent = ""
        for u, e, c in PAGES[1:]:
            n, s, t = W[u.split("/")[-1][:-5]]
            ent += f'<a href="{p}{u}"><h3>{c if self.zh else e}</h3><p>{t}</p><span><b class="n">{n}</b><small>{s}</small></span></a>'
        H = self.part["hero"] + f'<section class="es"><h2>{T("分板块看", "Section by section")}</h2><div class="ent">{ent}</div></section>' + self.part["ridge"]
        H += self.monthly(T("内存和闪存逐月价格，美元", "DRAM and NAND prices by month, in US dollars"),
                          ["ddr5_16g_spot", "ddr5_16g_contract", "ddr4_8g_spot", "ddr4_8g_contract", "wafer_512_spot", "nand_128_contract"], True,
                          # short names first: the share picture has room for little more
                          [(T(a, b), T(c, d)) for a, b, c, d in (("DDR5 现货", "DDR5 spot", "16Gb，美元/颗", "16Gb, $ per chip"), ("DDR5 合约", "DDR5 contract", "16Gb，美元/颗", "16Gb, $ per chip"),
                                                                 ("DDR4 现货", "DDR4 spot", "8Gb，美元/颗", "8Gb, $ per chip"), ("DDR4 合约", "DDR4 contract", "8Gb，美元/颗", "8Gb, $ per chip"),
                                                                 ("NAND 现货", "NAND spot", "512Gb TLC 晶圆，美元", "512Gb TLC wafer, $"), ("NAND 合约", "NAND contract", "128Gb MLC，美元/颗", "128Gb MLC, $ per chip"))])
        H += (f'<section class="nwx"><div><h2>{T("最近发生的事", "What just happened")}</h2><ol class="nl">{P.feed(4)}</ol><p class="lk"><a class="go" href="{p}{BASE}news.html">{T("全部动态和时间线", "All news and the timeline")}</a></p></div>'
              f'<aside><h2>{T("接下来看什么", "What comes next")}</h2><ul class="nx">{P.coming()}</ul></aside></section>')
        H += P.kinds() + P.faq()
        H += self.end([("/industry/ai/", T("AI 算力和云厂商开支", "AI compute and cloud spending")), ("/industry/taiwan-revenue/", T("台湾 AI 供应链月营收", "Taiwan supply chain revenue")), ("/stock/MU.html", T("美光个股页", "Micron")), ("/stock/SNDK.html", T("闪迪个股页", "Sandisk"))])
        a = P.Q[0]
        X = {k: ([round(x, 2) for x in v] if isinstance(v, list) else round(v, 2) if isinstance(v, float) else v) for k, v in P.X.items()}
        k = next((r for r in P.R if r["k"] == "stocks"), None)
        ev = [["2025-06", T("原厂开始停产 DDR4", "Makers start ending DDR4"), T("DDR4 停产", "DDR4 ending")]] + ([[P.ms[k["i"]], T("存储股见顶", "Memory stocks peak")]] if k else [])
        desc = T(f"{P.line}。{a['n']} 现货 {memory_page.usd(a['sl'][1])}，{P.mon(a['cl'][0], False)}合约 {memory_page.usd(a['cl'][1])}，珍兴存储价格指数近三个月 {pct(P.m3)}。DRAM、NAND、HBM 价格，供需周期，厂商财报和存储股，一页看完。更新到 {self.now}。",
                 f"{P.line}. {a['n']} is {memory_page.usd(a['sl'][1])} spot, {memory_page.usd(a['cl'][1])} on contract in {P.mon(a['cl'][0], False)}. DRAM, NAND and HBM prices, the supply cycle, makers' results and memory stocks on one page. Updated {self.now}.")
        return self.write(BASE, T("存储芯片价格：DRAM、NAND、HBM 现货价与合约价走势 | 珍兴资本", "Memory chip prices: DRAM, NAND and HBM spot and contract trends | ZX Capital"), desc, H, P.qs,
                          js=dict(ix=X, ev=ev, rg=[[r["n"], r["v"], r["i"], round(r["dd"], 1), int(r["high"]), r["k"]] for r in P.R]))

    # ------------------------------------------------------------ DRAM
    def dram(self):
        P, T, F = self.P, self.T, self.F
        ch, now = {}, self.now
        H = head(T("DRAM 价格", "DRAM prices"), self.says()["dram"][2], f"${F['d5s']:,.2f}", T(f"DDR5 16Gb 现货，{self.d(now)}", f"DDR5 16Gb spot, {self.d(now)}"))
        H += P.latest("DRAM") + self.part["spot"]
        S = [self.daily("ddr5_16g_spot", "DDR5 16Gb (2Gx8) 4800/5600"), self.daily("ddr4_16g_spot", "DDR4 16Gb (2Gx8) 3200")]
        x, (y5, y4) = self.weekly(S)
        ch["day"] = dict(t="line", x=x, s=[dict(n="DDR4 16Gb", c="a", y=y4), dict(n="DDR5 16Gb", c="s", y=y5, w=2.6)], f="d", log=1, num=[f"${y5[-1]:,.2f}", T("DDR5 现货", "DDR5 spot"), self.d(now)],
                         sub=T("现货价，美元一颗，每周取最后一次报价", "Spot price, dollars a chip, last print of each week"))
        r = [a / b if a and b else None for a, b in zip(y4, y5)]
        rt = max(v for v in r if v)
        rtm = x[r.index(rt)]
        H += sec(T(f"老一代 DDR4 比 DDR5 贵 {(r[-1] - 1) * 100:.0f}%", f"Old DDR4 costs {(r[-1] - 1) * 100:.0f}% more than DDR5") if r[-1] > 1 else T("DDR4 又比 DDR5 便宜了", "DDR4 is cheaper than DDR5 again"),
                 T(f"同样 16Gb 容量，DDR4 现货 {y4[-1]:.2f} 美元，DDR5 {y5[-1]:.2f} 美元。DDR4 停产以后供应先没了，{self.m(rtm)}最贵时是 DDR5 的 {rt:.1f} 倍。两者的差距在缩小，说明抢货的人少了。",
                   f"For the same 16Gb, DDR4 is ${y4[-1]:.2f} and DDR5 ${y5[-1]:.2f}. Supply of DDR4 went first when makers ended it; at the extreme in {self.m(rtm)} it cost {rt:.1f} times as much. The gap is closing as fewer buyers scramble."),
                 ctl("day", [("log", T("看涨幅", "By growth")), ("lin", T("看价格", "By price")), ("r365", T("近一年", "1 year"))]) + svg("day", T("DDR4 与 DDR5 现货价", "DDR4 and DDR5 spot"), True, " tall"), "day")
        # what the chips in a machine cost
        c0, c1 = F["d5y"], F["d5c"]
        KIT = [(T("8GB 笔记本内存条", "8GB notebook module"), 4), (T("16GB 内存条", "16GB module"), 8), (T("32GB（两条 16GB）", "32GB, two modules"), 16), (T("64GB 工作站", "64GB workstation"), 32), (T("64GB 服务器内存条，带纠错", "64GB server module with ECC"), 40), (T("1TB 服务器，16 条", "1TB server, 16 modules"), 640)]
        cm = self.m(F["d5cm"], False)
        H += sec(T(f"一条 16GB 内存条，光芯片就要 {8 * c1:,.0f} 美元", f"The chips in a 16GB module cost ${8 * c1:,.0f}"),
                 T(f"按 {cm} DDR5 16Gb 合约价每颗 {c1:.0f} 美元算，不含电路板、组装和利润。一年前同样的芯片只要 {8 * c0:,.0f} 美元。零售价还要更高，不同渠道差别很大。",
                   f"At the {cm} contract price of ${c1:.0f} for a 16Gb DDR5 chip, before the board, assembly and margin. The same chips cost ${8 * c0:,.0f} a year earlier. Shop prices are higher and vary widely."),
                 table([T("内存", "Memory"), T("芯片数", "Chips"), T("芯片成本", "Chip cost"), T("一年前", "A year earlier"), T("多花", "Extra")],
                       [[n, k, f"${k * c1:,.0f}", f"${k * c0:,.0f}", f"${k * (c1 - c0):,.0f}"] for n, k in KIT]), "kit", True)
        ch["kit"] = dict(t="rows", sub=T(f"按 {cm} DDR5 合约价算的芯片成本", f"Chip cost at the {cm} DDR5 contract price"), r=[dict(n=n, v=k / 40, t=f"${k * c1:,.0f}", s=T(f"一年前 ${k * c0:,.0f}", f"${k * c0:,.0f} a year earlier"), c="s") for n, k in KIT[:5]], o=dict(val=90, lab=230))
        H += P.heat("DRAM") + self.monthly(T("DDR5 和 DDR4 逐月价格，美元", "DDR5 and DDR4 prices by month, in US dollars"),
                                           ["ddr5_16g_spot", "ddr5_16g_contract", "ddr4_16g_spot", "ddr4_16g_contract", "ddr4_8g_spot", "ddr4_8g_contract"],
                                           names=[(re.sub(r"(16Gb|8Gb) (现货|合约)", r"\2 \1", P.name(k)), "") for k in ("ddr5_16g_spot", "ddr5_16g_contract", "ddr4_16g_spot", "ddr4_16g_contract", "ddr4_8g_spot", "ddr4_8g_contract")], note=T("单位：美元一颗。", "Dollars per chip. "))
        o = self.K["outlook"]
        r_ = self.rng
        H += sec(T("接下来怎么走：涨幅收窄，还没有人预测大跌", "What forecasters expect: smaller rises, no crash"),
                 T("TrendForce 对普通 DRAM 合约价的季度预测。三星、SK 海力士和美光都说 2027 年供不应求，分歧在消费类需求能不能撑住。", "TrendForce's quarterly forecasts for ordinary DRAM contracts. The three makers all say 2027 demand exceeds supply; the argument is whether consumer demand holds."),
                 tiles([*[(te.qn(q, self.zh), r_(a), T("合约价环比", "contract price on the quarter"), "") for q, a, _b in o["price"]], (T("2027 下半年", "Second half of 2027"), T("走平", "Flat"), T("合约价可能不再上涨", "contracts may stop rising"), ""),
                        (T("2027 年 DRAM 营收", "DRAM revenue in 2027"), money(o["rev"]["DRAM"][0], self.zh, 2), T(f"比 2026 年多 {o['rev']['DRAM'][1]}%，12 月已下调过一次", f"{o['rev']['DRAM'][1]}% more than 2026, already cut once"), "")]))
        TY = [["DDR5", T("新电脑和服务器", "New PCs and servers"), T("现在的主力，价格风向标", "Today's main product and the benchmark")], ["DDR4", T("旧平台、工控、网络设备", "Older PCs, industrial and network gear"), T("大厂在停产，供应少，波动最大", "Being ended by the big makers; the most volatile")],
              ["LPDDR5X", T("手机、轻薄本、AI 服务器 CPU", "Phones, thin laptops, AI server CPUs"), T("AI 服务器也在抢，手机厂商压力最大", "AI servers now compete for it, squeezing phone makers")], ["GDDR6 / GDDR7", T("显卡", "Graphics cards"), T(f"GDDR6 8Gb 现货 {P.cur('gddr6_8g_spot'):.2f} 美元", f"GDDR6 8Gb spot is ${P.cur('gddr6_8g_spot'):.2f}")], ["HBM", T("AI 芯片", "AI chips"), T("一年谈一次价，单独一页讲", "Priced once a year; it has its own page")]]
        H += sec(T("DRAM 有哪几种", "The kinds of DRAM"), "", table([T("种类", "Type"), T("用在哪", "Used in"), T("现在的情况", "Where it stands")], TY, 3), light=True)
        qas = [(T("现在 DDR5 多少钱？", "What does DDR5 cost now?"), T(f"截至 {self.d(now, True)}，DDR5 16Gb 颗粒现货 {F['d5s']:.2f} 美元，{cm}合约价 {c1:.0f} 美元。一条 16GB 内存条用 8 颗，芯片成本约 {8 * c1:,.0f} 美元。", f"On {self.d(now, True)} a 16Gb DDR5 chip was ${F['d5s']:.2f} spot and ${c1:.0f} on contract in {cm}. A 16GB module uses eight, or about ${8 * c1:,.0f} of chips.")),
               (T("内存还会涨吗？", "Will memory prices keep rising?"), T(f"TrendForce 预计 2027 年一季度普通 DRAM 合约价环比 {r_(o['price'][-1][1])}，下半年可能走平。现货已经从高点回落，通常现货比合约早几个月转向。", f"TrendForce expects ordinary DRAM contracts to move {r_(o['price'][-1][1])} in the first quarter of 2027 and perhaps flatten in the second half. Spot has already come off its high, and spot usually turns some months before contracts.")),
               (T("现货价和合约价有什么区别？", "How do spot and contract prices differ?"), T("合约价是原厂和电脑、服务器厂商每月谈定的价格，占绝大部分出货。现货是贸易商之间当天的成交价，量小，反应快。", "Contract prices are agreed monthly between makers and PC or server companies and cover most shipments. Spot is what traders pay each other on the day: small volume, quick to react.")),
               (T("为什么 DDR4 比 DDR5 贵？", "Why is DDR4 dearer than DDR5?"), P.qs[2][1] if len(P.qs) > 3 else P.qs[1][1])]
        H += faq(qas, self.zh) + self.end([(BASE + "nand.html", T("NAND 价格", "NAND prices")), (BASE + "hbm.html", "HBM"), (BASE + "cycle.html", T("供需周期", "Cycle and supply"))])
        return self.write(BASE + "dram.html", T(f"DRAM 内存价格走势：DDR5、DDR4 每日现货价和合约价（{self.m(now)}） | 珍兴资本", f"DRAM prices: DDR5 and DDR4 spot and contract, {self.m(now)} | ZX Capital"),
                          T(f"DDR5 16Gb 现货 {F['d5s']:.2f} 美元，合约 {c1:.0f} 美元。DDR5、DDR4、GDDR6 每日现货价，两年每月涨跌，一条内存条的芯片成本，和 2027 年价格预测。更新到 {now}。", f"DDR5 16Gb is ${F['d5s']:.2f} spot and ${c1:.0f} on contract. Daily spot for DDR5 and DDR4, two years of monthly moves, what the chips in a module cost, and 2027 forecasts. Updated {now}."),
                          H, qas, ch, js=dict(vs=P.Q, sq=P.SQ))

    # ------------------------------------------------------------ NAND
    def nand(self):
        P, T, F, K = self.P, self.T, self.F, self.K
        ch, now = {}, P.M["spot_now"]["wafer_date"]
        dd = F["wdd"]
        H = head(T("NAND 价格", "NAND prices"), self.says()["nand"][2], f"${F['waf']:,.2f}", T(f"512Gb TLC 晶圆现货，{self.d(now)}", f"512Gb TLC wafer spot, {self.d(now)}"))
        H += P.latest("NAND")
        W = [{d: v for d, v in P.prints(n).items() if d[:7] >= P.ms[0]} for n in ("512Gb TLC", "256Gb TLC")]
        x = sorted({*W[0], *W[1]})
        a, b = ([w.get(d) for d in x] for w in W)
        pk = max(v for v in a if v)
        ch["waf"] = dict(t="line", x=x, s=[dict(n="256Gb TLC", c="a", y=b), dict(n="512Gb TLC", c="s", y=a, w=2.6)], f="d", num=[f"${a[-1]:,.2f}", "512Gb TLC", self.d(now)], lo=0, sub=T("晶圆现货价，美元，每周一次", "Wafer spot price in dollars, weekly"))
        odd = a[-1] < b[-1]
        H += sec(T(f"晶圆现货从高点掉了 {abs((a[-1] / pk - 1) * 100):.0f}%", f"Wafer spot is {abs((a[-1] / pk - 1) * 100):.0f}% off its high"),
                 T(f"512Gb TLC 在 {self.d(x[a.index(pk)], True)}到过 {pk:.2f} 美元，8 月还有 21 美元，之后模组厂和贸易商抛库存，现在 {a[-1]:.2f} 美元。" + (f"容量小一半的 256Gb 反而要 {b[-1]:.2f} 美元，因为原厂把产能都转去做大容量，小容量没人做了。" if odd else ""),
                   f"The 512Gb wafer reached ${pk:.2f} on {self.d(x[a.index(pk)], True)} and was still $21 in August, then module makers and traders unloaded stock; it is ${a[-1]:.2f} now." + (f" The 256Gb part, half the size, costs more at ${b[-1]:.2f}, because makers have moved capacity to larger chips." if odd else "")),
                 ctl("waf", [("r999", T("两年", "2 years")), ("r365", T("近一年", "1 year")), ("r150", T("近五个月", "5 months"))]) + svg("waf", T("晶圆现货价", "Wafer spot price"), True, " tall"), "waf", True)
        H += P.versus("NAND")
        # what a terabyte of flash costs
        s = P.series("wafer_512_spot")
        i = len(P.ms) - 12
        y1 = s[i]
        t = lambda v: v * 16  # noqa: E731
        KIT = [(T("512GB 固态硬盘", "512GB SSD"), .5), (T("1TB 固态硬盘或手机", "1TB SSD or phone"), 1), (T("2TB 固态硬盘", "2TB SSD"), 2), (T("4TB 固态硬盘", "4TB SSD"), 4), (T("61TB 企业级硬盘", "61TB data-centre drive"), 61.44)]
        H += sec(T(f"1TB 闪存颗粒的成本约 {t(F['waf']):,.0f} 美元", f"A terabyte of flash costs about ${t(F['waf']):,.0f}"),
                 T(f"按 512Gb TLC 晶圆现货价算，16 颗凑成 1TB，不含主控、封装和利润。{self.m(P.ms[i])}底是 {t(y1):,.0f} 美元，最贵时是 {t(F['wtop']):,.0f} 美元。",
                   f"From the 512Gb TLC wafer price, with sixteen chips to a terabyte, before the controller, packaging and margin. It was ${t(y1):,.0f} at the end of {self.m(P.ms[i])} and ${t(F['wtop']):,.0f} at the peak."),
                 table([T("容量", "Capacity"), T("颗粒成本", "Flash cost"), T("一年前", "A year earlier"), T("最贵时", "At the peak")], [[n, f"${t(F['waf']) * k:,.0f}", f"${t(y1) * k:,.0f}", f"${t(F['wtop']) * k:,.0f}"] for n, k in KIT]), "tb")
        ch["tb"] = dict(t="rows", sub=T("按 512Gb TLC 晶圆现货价算，不含主控和组装", "From the 512Gb TLC wafer price, before controller and assembly"), r=[dict(n=n, v=k / 4, t=f"${t(F['waf']) * k:,.0f}", s=T(f"最贵时 ${t(F['wtop']) * k:,.0f}", f"${t(F['wtop']) * k:,.0f} at the peak"), c="s") for n, k in KIT[:4]], o=dict(val=90, lab=210))
        H += P.heat("NAND") + self.monthly(T("NAND 逐月价格，美元", "NAND flash prices by month, in US dollars"),
                                           ["wafer_512_spot", "wafer_256_spot", "nand_128_contract", "nand_64_contract"])
        sd = K["sandisk"]
        mx = max(r[2] for r in sd["rows"])
        o, r_ = K["outlook"], self.rng
        u = K["units"]
        H += sec(T("一边是数据中心抢货，一边是零售卖不动", "Data centres still buy; shops do not"),
                 T(f"闪迪 {te.qn('2026Q3', 1)}的收入最能看出差别：数据中心一个季度增长 {sd['rows'][0][3]}%，零售下降 {abs(sd['rows'][2][3])}%。美光的数据中心固态硬盘一个季度也卖了近 {u['ssd'] * 10} 亿美元，占它 NAND 收入的四分之三以上。",
                   f"Sandisk's third quarter shows it: data-centre revenue rose {sd['rows'][0][3]}% on the quarter while consumer fell {abs(sd['rows'][2][3])}%. Micron sold nearly ${u['ssd']} billion of data-centre SSDs in a quarter, more than three quarters of its NAND revenue."),
                 bars([(r[0 if self.zh else 1], "", r[2] / mx, money(r[2], self.zh), "s", pct(r[3], 0)) for r in sd["rows"]], (T("闪迪收入", "Sandisk revenue"), "", T("季度收入", "Quarter"), T("环比", "On quarter"))), "sd", True)
        ch["sd"] = dict(t="rows", sub=T("闪迪各市场的季度收入，2026 年三季度", "Sandisk revenue by market, third quarter of 2026"), r=[dict(n=r[0 if self.zh else 1], v=r[2] / mx, t=money(r[2], self.zh), s=T("环比 ", "On quarter ") + pct(r[3], 0), c="s") for r in sd["rows"]], o=dict(val=130, lab=220))
        H += sec(T("接下来怎么走：机构预计 2027 年上半年转跌", "What forecasters expect: falling prices from early 2027"),
                 T("TrendForce 的季度预测。它预计 2027 年 NAND 供应量增长 25%–30%，快于消费类需求；不过接近一半的 2027 年产能已经签了长约，跌价会先出现在没签约的部分。",
                   "TrendForce's quarterly forecasts. It sees NAND supply growing 25–30% in 2027, faster than consumer demand; but close to half of 2027 capacity is under long-term agreements, so cuts show first in the rest."),
                 tiles([*[(te.qn(q, self.zh), r_(b_), T("合约价环比", "contract price on the quarter"), "") for q, _a, b_ in o["price"]], (T("2027 二季度", "Second quarter of 2027"), T("继续下跌", "Falling"), T("各类产品都会跌", "across all kinds of product"), ""),
                        (T("2027 年 NAND 营收", "NAND revenue in 2027"), money(o["rev"]["NAND"][0], self.zh), T(f"比 2026 年多 {o['rev']['NAND'][1]}%", f"{o['rev']['NAND'][1]}% more than 2026"), "")]))
        TY = [["SLC / MLC", "1 / 2", T("工控、汽车", "Industrial, cars"), T("大厂在停产，价格还在高位", "Being ended, prices still high")], ["TLC", "3", T("手机、电脑、服务器", "Phones, PCs, servers"), T("现货报价的主要品种", "The main spot benchmark")], ["QLC", "4", T("大容量企业级硬盘", "Large data-centre drives"), T("AI 数据中心用来替代机械硬盘", "Replacing hard drives in AI data centres")]]
        H += sec(T("SLC、MLC、TLC、QLC 差在哪", "SLC, MLC, TLC, QLC"), T("数字是每个存储单元放几个比特。放得越多越便宜，也越慢、越不耐写。", "The number is how many bits each cell holds. More bits means cheaper, slower and less durable."), table([T("种类", "Type"), T("每单元比特", "Bits a cell"), T("用在哪", "Used in"), T("现在的情况", "Where it stands")], TY, 4), light=True)
        qas = [(T("现在 NAND 闪存是涨还是跌？", "Are NAND prices rising or falling?"), self.says()["nand"][2]),
               (T("固态硬盘会降价吗？", "Will SSDs get cheaper?"), T(f"晶圆现货已经从高点跌了 {abs(dd):.0f}%，TrendForce 预计合约价从 2027 年一季度开始下跌。零售价通常要等渠道卖完高价库存才会跟着降。", f"Wafer spot is {abs(dd):.0f}% below its high and TrendForce expects contracts to fall from the first quarter of 2027. Shop prices usually follow only once dearer stock has been sold.")),
               (T("为什么 NAND 比 DRAM 先跌？", "Why did NAND turn before DRAM?"), T("NAND 不受 HBM 挤占产能，供应恢复得更快；它也更依赖手机、电脑这些消费需求，而这部分正在走弱。", "NAND does not lose capacity to HBM, so supply recovers faster, and it leans more on phones and PCs, which are weakening.")),
               (T("晶圆价格为什么按 512Gb 报？", "Why are wafers priced per 512Gb?"), T("模组厂买整片晶圆回去切割封装，行情按每颗芯片的容量折算成单价。16 颗 512Gb 的芯片是 1TB。", "Module makers buy whole wafers to cut and package; the quote is converted to a price per chip. Sixteen 512Gb chips make a terabyte."))]
        H += faq(qas, self.zh) + self.end([(BASE + "dram.html", T("DRAM 价格", "DRAM prices")), (BASE + "makers.html", T("厂商财报", "Makers")), ("/stock/SNDK.html", T("闪迪个股页", "Sandisk"))])
        Q = [q for q in P.pairs() if "NAND" in q["n"]]
        return self.write(BASE + "nand.html", T(f"NAND 闪存价格走势：晶圆现货价、合约价和固态硬盘成本（{self.m(now)}） | 珍兴资本", f"NAND flash prices: wafer spot, contracts and SSD cost, {self.m(now)} | ZX Capital"),
                          T(f"512Gb TLC 晶圆现货 {F['waf']:.2f} 美元，比高点低 {abs(dd):.0f}%。每周晶圆现货价、每月合约价、1TB 固态硬盘的颗粒成本和 2027 年价格预测。更新到 {now}。", f"The 512Gb TLC wafer is ${F['waf']:.2f}, {abs(dd):.0f}% below its high. Weekly wafer spot, monthly contracts, the flash cost of a 1TB SSD, and 2027 forecasts. Updated {now}."),
                          H, qas, ch, js=dict(vs=Q, sq=P.SQ))

    # ------------------------------------------------------------ HBM
    def hbm(self):
        P, T, F, K = self.P, self.T, self.F, self.K["hbm"]
        ch, h, n = {}, F["h_now"], F["h_next"]
        zh = self.zh
        t26 = K["tam27"] / 3
        H = head(T("HBM 高带宽内存", "HBM: high-bandwidth memory"), T(f"贴在 AI 芯片旁边的内存。{self.says()['hbm'][2]}", f"The memory packed beside AI chips. {self.says()['hbm'][2]}"), T(f"约 {K['tam27'] * 10:,} 亿", f"~${K['tam27']}B"), T("美元，美光预计的 2027 年市场规模", "market in 2027, as Micron sees it"))
        r = [("samsung", "s"), ("skhynix", "v"), ("micron", "a")]
        ch["shr"] = dict(t="cols", l=[CO[k][0 if zh else 1] for k, _c in r], s=[dict(n=T("2026 年", "2026"), c="g", y=[K["share"][k][0] for k, _c in r]), dict(n=T("2027 年预测", "2027 forecast"), c="v", y=[K["share"][k][1] for k, _c in r])], f="p", sub=T("按营收算的份额，TrendForce 12 月 24 日预测", "Share of revenue, TrendForce forecast of December 24"))
        H += (f'<section class="tp"><h2 data-s="shr">{T("三星要在 2027 年拿回第一", "Samsung is set to retake the lead in 2027")}</h2><p class="sub">' + T(f"三星的 HBM4 出货量和价格都在涨，份额预计从 {K['share']['samsung'][0]}% 到 {K['share']['samsung'][1]}%。SK 海力士受英伟达长约价格约束，从 {K['share']['skhynix'][0]}% 降到 {K['share']['skhynix'][1]}%。2027 年还有约 5% 没有归到这三家。",
              f"Samsung's HBM4 volumes and prices are both rising, taking its share from {K['share']['samsung'][0]}% to {K['share']['samsung'][1]}%. SK hynix is held back by its Nvidia price terms and goes from {K['share']['skhynix'][0]}% to {K['share']['skhynix'][1]}%. About 5% of 2027 is not assigned to the three.") + "</p>" + svg("shr", T("HBM 份额", "HBM share"), True)
              + tiles([(T("2027 年市场", "Market in 2027"), T(f"约 {K['tam27'] * 10:,} 亿美元", f"about ${K['tam27']}B"), T(f"是 2026 年的约三倍，由此推算 2026 年在 {t26 * 10:,.0f} 亿美元上下", f"about three times 2026, which puts 2026 near ${t26:.0f}B"), ""), (T("2027 年出货量", "Bits in 2027"), f"+{K['bits27'][0]}–{K['bits27'][1]}%", T("比 2026 年多出的容量", "more capacity shipped than in 2026"), ""),
                       (T("2027 年均价", "Average price in 2027"), f"+{K['asp27']}%", T("各代 HBM 合起来的均价", "blended over all generations"), ""), (T("2027 年产能", "2027 output"), T("已卖完", "Sold out"), T("美光和 SK 海力士都说明年的量价已谈定", "Micron and SK hynix say volume and price are settled"), "")]) + "</section>")
        H += P.pergb()
        mid = h["lo"]
        rows = [(c, f"{g}，{y}" if zh else f"{g}, {y}", v / K["chips"][0][1], f"{v} GB", "s" if g == "HBM4" else "v", f"${v * mid:,.0f}" if g == "HBM4" else f"${v * 12.5:,.0f}") for c, v, g, y in K["chips"]]
        rb = next(v for c, v, g, y in K["chips"] if "Rubin" in c)
        H += sec(T(f"一颗 AI 芯片要配多少 HBM：四年从 {K['chips'][-1][1]} GB 到 {K['chips'][0][1]} GB", f"HBM per AI chip: from {K['chips'][-1][1]} GB to {K['chips'][0][1]} GB in four years"),
                 T(f"右边一列按 2026 年合同价估算这些 HBM 值多少钱。英伟达 Rubin 的 {rb} GB 约 {rb * mid:,.0f} 美元，按 2027 年预测价会变成 {rb * n['lo']:,.0f} 到 {rb * n['hi']:,.0f} 美元。",
                   f"The right-hand column values the memory at 2026 contract prices. The {rb} GB on Nvidia's Rubin comes to about ${rb * mid:,.0f}; at 2027 forecasts that becomes ${rb * n['lo']:,.0f} to ${rb * n['hi']:,.0f}."),
                 bars(rows, (T("AI 芯片", "AI chip"), "", T("容量", "Capacity"), T("约值", "Worth"))) + f'<p class="nt">{T("标称容量。HBM3E 按每 GB 12.5 美元、HBM4 按 16.4 美元估算；H100 用的是更早的 HBM3，只作参考。", "Nominal capacity. HBM3E is valued at $12.5 a GB and HBM4 at $16.4; the H100 uses older HBM3, so its figure is only a guide.")}</p>', "chip")
        ch["chip"] = dict(t="rows", sub=T("每颗芯片的 HBM 容量", "HBM capacity per chip"), r=[dict(n=c, v=v / K["chips"][0][1], t=f"{v} GB", s=f"{g}, {y}", c="s" if g == "HBM4" else "v") for c, v, g, y in K["chips"][:9]], o=dict(val=80, lab=200))
        g_ = K["gens"]
        ch["gen"] = dict(t="cols", l=[g[0] for g in g_], s=[dict(n="GB/s", c="s", y=[g[3] for g in g_])], f="n", lab=40, sub=T("每颗 HBM 每秒能传多少 GB", "GB a second per stack"))
        H += sec(T("每一代快多少", "What each generation adds"), T("HBM4 把数据通道从 1,024 条加到 2,048 条，速度跳了一大截。SK 海力士说 HBM4 从 2026 年四季度起成为主力，美光预计 2027 年初 HBM4 出货超过 HBM3E，HBM4E 在 2027 年下半年开始放量。",
                 "HBM4 widens the connection from 1,024 to 2,048 lanes, a big jump in speed. SK hynix says HBM4 became its main product in the fourth quarter of 2026; Micron expects HBM4 to pass HBM3E in early 2027, with HBM4E ramping in the second half."),
                 svg("gen", T("每代带宽", "Bandwidth by generation")) + table([T("代际", "Generation"), T("量产", "Volume"), T("常见单颗容量", "Usual stack"), T("带宽", "Bandwidth"), T("通道", "Lanes")], [[g[0], g[1], f"{g[2]} GB", f"{g[3]:,} GB/s", f"{g[4]:,}"] for g in g_]), "gen", True)
        b = K["buyers"]
        H += sec(T("谁在买，为什么会挤占普通内存", "Who buys it, and why ordinary memory suffers"), "", '<div class="tw2"><div><h3>' + T("英伟达的占比在下降", "Nvidia's share is falling") + "</h3><p>"
                 + T(f"瑞银 5 月估算，英伟达占 HBM 需求的比例从 2026 年约 {b[0][2]}% 降到 2027 年 {b[0][3]}%，谷歌从 {b[1][2]}% 升到 {b[1][3]}%。总需求从 {K['demand'][0] * 10:.0f} 亿 Gb 增加到 {K['demand'][1] * 10:.0f} 亿 Gb。买家多了，原厂谈价更有底气。",
                     f"UBS estimated in May that Nvidia goes from about {b[0][2]}% of HBM demand in 2026 to {b[0][3]}% in 2027 and Google from {b[1][2]}% to {b[1][3]}%, while the total rises from {K['demand'][0]} to {K['demand'][1]:.0f} billion Gb. More buyers give makers a stronger hand.") + "</p></div><div><h3>"
                 + T("做 1 GB 的 HBM，要用几倍的晶圆", "Wafers used per GB, against ordinary DRAM") + "</h3>" + bars([(a, "", v / 5, ("> " if v == 5 else "~ ") + f"{v}×", "p") for a, v in K["trade"]]) + "<p>"
                 + T("美光给的数字。HBM 每多做一份，普通内存就少好几份，所以 HBM 越好卖，DDR5 越紧。", "Micron's figures. Every extra unit of HBM removes several of ordinary memory, so the better HBM sells, the tighter DDR5 gets.") + "</p></div></div>")
        qas = [(T("HBM 是什么？", "What is HBM?"), T("把 8 到 16 层 DRAM 竖着叠起来，和 AI 芯片封装在一起的高速内存。训练和运行大模型时，数据传得够不够快往往比算得够不够快更重要。", "Eight to sixteen layers of DRAM stacked upright and packaged with an AI chip. For large models, how fast data arrives often matters more than how fast the chip computes.")),
               (T("HBM4 多少钱？", "What does HBM4 cost?"), T(f"2026 年合同价约每 GB {h['lo']:.1f} 美元，一颗 36 GB 的约 {36 * h['lo']:,.0f} 美元。TrendForce 预测 2027 年每 GB {n['lo']} 到 {n['hi']} 美元。", f"About ${h['lo']:.1f} per GB on 2026 contracts, or some ${36 * h['lo']:,.0f} for a 36 GB stack. TrendForce forecasts ${n['lo']} to ${n['hi']} per GB for 2027.")),
               (T("谁是 HBM 最大的供应商？", "Who is the largest HBM supplier?"), T(f"2026 年是 SK 海力士，约 {K['share']['skhynix'][0]}%；TrendForce 预计 2027 年三星以 {K['share']['samsung'][1]}% 超过它。美光约 {K['share']['micron'][1]}%。", f"SK hynix in 2026, with about {K['share']['skhynix'][0]}%. TrendForce expects Samsung to pass it in 2027 with {K['share']['samsung'][1]}%; Micron has about {K['share']['micron'][1]}%.")),
               (T("HBM 会不会过剩？", "Could there be too much HBM?"), T("2027 年的量已经签完，短期看不到过剩。真正的变量是 AI 公司的开支：如果数据中心投资放慢，HBM 的产能可以转回去做普通内存，会让两边的价格一起承压。", "Output for 2027 is already signed for, so not soon. The real variable is AI spending: if data-centre investment slows, HBM capacity can go back to ordinary memory and press on both prices."))]
        H += faq(qas, zh) + self.end([(BASE + "dram.html", T("DRAM 价格", "DRAM prices")), (BASE + "makers.html", T("厂商财报", "Makers")), ("/industry/ai/", T("AI 算力和云厂商开支", "AI compute and cloud spending"))])
        return self.write(BASE + "hbm.html", T("HBM 价格、份额和各代参数：HBM3E、HBM4，一颗 AI 芯片要配多少 | 珍兴资本", "HBM prices, market share and specs: HBM3E, HBM4 and what each AI chip carries | ZX Capital"),
                          T(f"HBM4 {h['period']} 年约 {h['lo']:.1f} 美元/GB，{n['period']} 年预计 {n['lo']}–{n['hi']} 美元。三星、SK 海力士、美光份额变化，英伟达、AMD、谷歌芯片的 HBM 容量，各代带宽和供需。", f"HBM4 is about ${h['lo']:.1f} per GB in {h['period']}, forecast at ${n['lo']}–{n['hi']} in {n['period']}. Samsung, SK hynix and Micron shares, HBM on Nvidia, AMD and Google chips, and each generation's speed."), H, qas, ch)

    # ------------------------------------------------------------ the cycle
    def cycles(self):
        """One row per cycle: when the share price, then the margin, topped out."""
        B, X, out = self.B, self.X, []
        pk = {r[0]: r for r in X["peaks"]}
        for a, r in pk.items():
            ix = [i for i, q in enumerate(B["q"]) if a <= q[:7] < r[1]]
            i = max(ix, key=lambda i: self.gm[i])
            last = r[1] > "2090"
            later = [j for j in range(i, len(B["q"])) if j - i <= 9]
            low = min(later, key=lambda j: self.gm[j])
            f = next((f for f in X["falls"] if abs((dt.date.fromisoformat(f[0]) - dt.date.fromisoformat(r[2])).days) < 100), None)
            j = max(k for k, q in enumerate(B["q"]) if (dt.date.fromisoformat(r[2]) - dt.date.fromisoformat(q)).days >= 25)
            e4 = [B["ni"][k] / B["sh"][k] for k in range(j - 3, j + 1)] if j >= 3 else []
            eps = sum(e4)
            out.append(dict(top=r[2], px=r[3], fall=f, q=B["q"][i], gm=self.gm[i], low=None if last else (B["q"][low], self.gm[low]), pe=r[3] / eps if e4 and eps > 0 else None, open=last and i >= len(self.gm) - 3,
                            lead=(dt.date.fromisoformat(B["q"][i]) - dt.date.fromisoformat(r[2])).days / 30.4))
        return out

    def cycle(self):
        P, T, F, K, B, zh = self.P, self.T, self.F, self.K, self.B, self.zh
        ch = {}
        C = self.cycles()
        old = C[:-1]
        H = head(T("供需周期", "The cycle and supply"), self.says()["cycle"][2], f"{F['gm']:.1f}%", T(f"美光毛利率，截至 {self.d(F['gmq'])}的季度", f"Micron gross margin, quarter to {self.d(F['gmq'])}"))
        lows = T("、", ", ").join(f"{c['low'][1]:.0f}%".replace("-", "−") for c in old)
        ch["gm"] = dict(t="line", x=B["q"], s=[dict(n=T("毛利率", "Gross margin"), c="v", y=[round(v, 1) for v in self.gm], w=2.6, fill=1, base=0)], f="p", num=[f"{F['gm']:.1f}%", T("最新", "latest"), self.d(F["gmq"], True)], sub=T(f"美光每季毛利率，{B['q'][0][:4]} 年以来", f"Micron's quarterly gross margin since {B['q'][0][:4]}"))
        H += (f'<section class="tp"><h2 data-s="gm">{T("存储是暴利和亏损轮流来的生意", "A business that swings between windfall and loss")}</h2><p class="sub">' + T(f"{B['q'][0][:4]} 年以来美光的毛利率走完了四轮，顶点依次是 " + "、".join(f"{c['gm']:.0f}%" for c in old) + f"，低谷依次是 {lows}。这一轮 {F['gm']:.0f}%，高得没有先例，所以拿历史顶部来比已经不适用，要看供给什么时候追上。",
              f"Micron has been through four cycles since {B['q'][0][:4]}, topping out at " + ", ".join(f"{c['gm']:.0f}%" for c in old) + f" and bottoming at {lows}. At {F['gm']:.0f}% this one has no precedent, so old peaks are no guide; what matters is when supply catches up.") + "</p>" + svg("gm", T("美光毛利率", "Micron gross margin"), False, " tall") + "</section>")
        rows = []
        for c in C:
            f = c["fall"]
            rows.append([self.m(c["top"]), self.m(c["q"]) + (f'<small>{T("还在高位", "still near it")}</small>' if c["open"] else ""), T("差不多同时", "about the same time") if abs(c["lead"]) < 1 else T(f"{'早' if c['lead'] > 0 else '晚'} {abs(c['lead']):.0f} 个月", f"{abs(c['lead']):.0f} months {'early' if c['lead'] > 0 else 'late'}"), f"{c['gm']:.0f}%", f"{c['low'][1]:.0f}%".replace("-", "−") if c["low"] else "—", pct(f[2], 0) if f else "—"])
        L = max(abs(c["lead"]) for c in old)
        H += sec(T("股价不会等到财报变差才跌", "The shares do not wait for bad results"), T(f"前四轮里，美光股价和毛利率的顶点前后相差都在 {L:.0f} 个月以内，而财报要在季度结束几周后才公布。等到利润明显下滑，股价多半已经跌了一大段，最深的一次跌去 {-min(c['fall'][2] for c in old if c['fall']):.0f}%。这一轮股价在 {self.m(C[-1]['top'])}见顶，毛利率到最近一季还在最高点附近。",
                 f"In the last four cycles Micron's shares and its gross margin peaked within {L:.0f} months of each other, and results come out weeks after a quarter ends. By the time profits clearly fell, much of the drop had happened; the deepest was {-min(c['fall'][2] for c in old if c['fall']):.0f}%. This time the shares peaked in {self.m(C[-1]['top'])} while margin was still near its top last quarter."),
                 table([T("股价见顶", "Shares peak"), T("毛利率见顶", "Margin peak"), T("股价早还是晚", "Shares early or late"), T("顶点毛利率", "Peak margin"), T("随后低谷", "Next low"), T("股价最大跌幅", "Share fall")], rows, 1), light=True)
        dq = [(q, d) for q, d in zip(B["q"], self.days) if d]
        ch["inv"] = dict(t="line", x=[q for q, _d in dq], s=[dict(n=T("库存天数", "Days of inventory"), c="a", y=[round(d) for _q, d in dq], w=2.6)], f="n", num=[f"{dq[-1][1]:.0f}", T("天", "days"), self.d(dq[-1][0], True)], sub=T("美光手里的存货够卖多少天，按当季成本算", "How many days Micron's stock would last at that quarter's cost of sales"))
        w, mid = max(dq, key=lambda x: x[1]), sorted(d for _q, d in dq)[len(dq) // 2]
        H += sec(T(f"库存约 {dq[-1][1]:.0f} 天，是上次过剩时的{'一半' if .42 < dq[-1][1] / w[1] < .58 else f' {dq[-1][1] / w[1] * 100:.0f}%'}", f"Stock is about {dq[-1][1]:.0f} days, {dq[-1][1] / w[1] * 100:.0f}% of the last glut"), T(f"库存是最早的预警。美光现在的水平接近长期中位数 {mid:.0f} 天，不缺也不多；上一次过剩时，{self.m(w[0])}堆到了 {w[1]:.0f} 天。美光预计到 2028 财年结束都不会高于现在的水平。如果这条线掉头往上，合约价通常撑不住。",
                 f"Stock is the earliest warning. Micron is close to its long-run median of {mid:.0f} days, neither short nor heavy; in the last glut it reached {w[1]:.0f} in {self.m(w[0])}. Micron expects it to stay at or below today's level through fiscal 2028. When this line turns up, contract prices rarely hold."), svg("inv", T("库存天数", "Days of inventory")), "inv")
        # spending by fiscal year
        fy = {}
        for q, c, r in zip(B["q"], B["capex"], B["rev"]):
            y = int(q[:4]) + (int(q[5:7]) > 9)
            fy.setdefault(y, []).append((c or 0, r))
        ys = [y for y in sorted(fy) if len(fy[y]) == 4]
        last4 = list(zip(B["capex"], B["rev"]))[-4:]
        cx = [sum(c for c, _r in fy[y]) for y in ys] + [sum(c for c, _r in last4)]
        rt = [sum(c for c, _r in fy[y]) / sum(r for _c, r in fy[y]) * 100 for y in ys] + [sum(c for c, _r in last4) / sum(r for _c, r in last4) * 100]
        ch["cap"] = dict(t="cols", l=[f"FY{str(y)[2:]}" for y in ys] + [T("近四季", "Last 4Q")], s=[dict(n=T("资本开支", "Capital spending"), c="s", y=cx)], f="m", lab=52, notes=[T(f"占收入 {v:.0f}%", f"{v:.0f}% of revenue") for v in rt], num=[te.usd(cx[-1], zh), T("近四个季度", "last four quarters"), ""], sub=T("美光每个财年的资本开支", "Micron's capital spending by fiscal year"))
        k = K["capex"]
        H += sec(T("扩产的钱已经砸下去了", "The money for new capacity is being spent"), T(f"美光近四个季度花了 {te.usd(cx[-1], 1)}，是 {ys[-2]} 财年全年的 {cx[-1] / cx[-3]:.1f} 倍；因为收入涨得更快，只占收入的 {rt[-1]:.0f}%，过去十年平均是 {sum(rt[-12:-2]) / 10:.0f}%。三星芯片部门 2026 年约 {k['samsung'][1]:.0f} 万亿韩元，上一年 {k['samsung'][0]:.1f} 万亿；SK 海力士从 {k['skhynix'][0]:.0f} 万亿增加到接近 50 万亿。",
                 f"Micron spent {te.usd(cx[-1], 0)} over four quarters, {cx[-1] / cx[-3]:.1f} times fiscal {ys[-2]}. Revenue grew faster, so that is only {rt[-1]:.0f}% of sales against a ten-year average of {sum(rt[-12:-2]) / 10:.0f}%. Samsung's chip arm goes from {k['samsung'][0]:.1f} to about {k['samsung'][1]:.0f} trillion won in 2026, and SK hynix from {k['skhynix'][0]:.0f} to nearly 50 trillion."), svg("cap", T("资本开支", "Capital spending")), "cap", True)
        KN = {"dram": "DRAM", "nand": "NAND", "both": "DRAM + NAND", "hbm": T("HBM 封装", "HBM packaging")}
        when = lambda s: (te.qn(s[:4] + s[5:], zh) if "Q" in s else T(f"{s[:4]} 年下半年", f"H2 {s[:4]}") if "H" in s else self.m(s) if len(s) > 4 else T(f"{s} 年", s))  # noqa: E731
        H += sec(T("新产能什么时候来", "When new capacity arrives"), T("从装设备到大量出货通常还要几个季度。这张表就是供给反转的日历：2027 年下半年开始有，2028 年明显增多。", "It takes several more quarters from fitting out to real volume. This is the calendar for supply: a little from late 2027, much more in 2028."),
                 table([T("时间", "When"), T("公司", "Company"), T("项目", "Project"), T("产品", "For")], [[when(f[0]), f[1 if not self.zh else 1] if self.zh else f[2], f[3] if self.zh else f[4], KN[f[5]]] for f in K["fabs"]], 4))
        o = K["outlook"]
        H += sec(T("供给每年能多多少", "How fast supply can grow"), T("美光 12 月给出的行业出货量增速，按容量算。DRAM 增速被 HBM 拖慢，美光认为 2027 和 2028 年 DRAM 会比 2026 年更紧，NAND 和 2026 年差不多紧。这是卖方的看法，TrendForce 对需求更谨慎，12 月刚下调过一次。",
                 "Micron's December view of industry shipments, by capacity. HBM slows DRAM, and Micron expects DRAM to be tighter in 2027 and 2028 than in 2026, with NAND about as tight. That is a seller's view; TrendForce is more cautious on demand and cut its forecast in December."),
                 table(["", T("2026 年", "2026"), T("2027 年", "2027"), T("2028 年", "2028")], [[b[0], *b[1 if zh else 4:4 if zh else 7]] for b in o["bits"]]), light=True)
        ko = K["korea"]
        y1, y0 = sorted((k_ for k_ in ko if k_.isdigit()), reverse=True)[:2]
        n = len(ko[y1])
        lab = [f"{i} 月" if zh else dt.date(2000, i, 1).strftime("%b") for i in range(1, 13)]
        ch["ko"] = dict(t="cols", l=lab, s=[dict(n=y0, c="g", y=[v * 1e3 for v in ko[y0]]), dict(n=y1, c="s", y=[v * 1e3 for v in ko[y1]] + [None] * (12 - n))], f="m", num=[money(ko[y1][-1], zh), pct(F["ko"][2], 0), self.m(F["ko"][0])], sub=T("韩国每月芯片出口额", "South Korea's chip exports by month"))
        pt = ko["part"]
        tot1, tot0 = sum(ko[y1]), sum(ko[y0][:n])
        H += sec(T(f"韩国芯片出口：{self.m(F['ko'][0], False)} {ko[y1][-1] * 10:,.0f} 亿美元，同比 {pct(F['ko'][2], 0)}", f"Korean chip exports: ${ko[y1][-1]:.0f} billion in {self.m(F['ko'][0], False)}, {pct(F['ko'][2], 0)} on the year"),
                 T(f"每月 1 日公布，比公司财报早得多。前 {n} 个月合计 {tot1 * 10:,.0f} 亿美元，是去年同期的 {tot1 / tot0:.1f} 倍，{self.m(F['ko'][0], False)}占韩国全部出口的 {ko['share'][1]:.0f}%。" + (f"{pt['month']} 月前 {pt['to']} 天 {pt['v'] * 10:.0f} 亿美元，同比 {pct(pt['yoy'], 0)}，增幅比上月小。" if pt and pt["month"] == n + 1 else ""),
                   f"Published on the 1st of each month, long before company results. The first {n} months came to ${tot1:,.0f} billion, {tot1 / tot0:.1f} times a year earlier; chips were {ko['share'][1]:.0f}% of all Korean exports in {self.m(F['ko'][0], False)}." + (f" The first {pt['to']} days of {dt.date(2000, pt['month'], 1):%B} brought ${pt['v']:.0f} billion, {pct(pt['yoy'], 0)}, a slower pace." if pt and pt["month"] == n + 1 else "")), svg("ko", T("韩国芯片出口", "Korean chip exports"), True), "ko")
        # thirty-odd years of dollars per GB
        lg = K["long"]["rows"]
        d5 = P.M["ddr5_contract"]
        x = [f"{r[0]}-07-01" for r in lg] + [f"{m}-28" for m in sorted(d5)]
        z = [None] * len(d5)
        ch["long"] = dict(t="line", x=x, s=[dict(n=T("内存零售价", "Memory, retail"), c="v", y=[r[1] for r in lg] + z), dict(n=T("闪存零售价", "Flash, retail"), c="a", y=[r[2] for r in lg] + z, last=False), dict(n=T("DDR5 合约价", "DDR5 contract"), c="s", y=[None] * len(lg) + [round(d5[m] / 2, 2) for m in sorted(d5)], w=2.8)], f="d", log=1,
                          num=[f"${F['d5c'] / 2:.1f}", T("每 GB", "per GB"), T("DDR5 合约价", "DDR5 contract")], sub=T("每 GB 多少美元，对数刻度。历史零售价来自 McCallum / Our World in Data，CC BY", "Dollars per GB, log scale. Retail history: McCallum / Our World in Data, CC BY"))
        yb = next(r[0] for r in lg if r[1] < F["d5c"] / 2)
        H += sec(T(f"拉长看：内存每 GB 的价格回到了 {yb - 1} 年前后", f"The long view: memory per GB is back to {yb - 1} levels"), T(f"三十多年里内存一直在变便宜，从每 GB 几万美元降到 2023 年约 {lg[-1][1]:.0f} 美元。这一轮 DDR5 合约价到了每 GB {F['d5c'] / 2:.1f} 美元，等于抹掉了十几年的降价。历史线是零售最低价，按 2020 年币值；合约价没有扣除通胀，两条线只适合看大方向。",
                 f"For over thirty years memory only got cheaper, from tens of thousands of dollars per GB to about ${lg[-1][1]:.0f} in 2023. DDR5 contracts at ${F['d5c'] / 2:.1f} per GB undo more than a decade of that. The older lines are lowest retail prices in 2020 dollars; the contract line is not adjusted for inflation, so read them for direction only."), svg("long", T("每 GB 价格", "Price per GB"), True, " tall")
                 + f'<p class="nt">{T("历史零售价", "Retail history")}: John C. McCallum / Our World in Data, CC BY</p>', "long", True)
        qas = [(T("存储芯片周期一般多长？", "How long is a memory cycle?"), T(f"美光的毛利率从一个高点到下一个高点，通常隔三到四年。前几个高点在 {'、'.join(c['q'][:4] for c in old)} 年。", f"Micron's gross margin has usually gone from one peak to the next in three to four years; the last ones came in {', '.join(c['q'][:4] for c in old)}.")),
               (T("现在处在周期的什么位置？", "Where are we in the cycle?"), T(f"利润还在顶部，美光毛利率 {F['gm']:.0f}%，库存也没有堆起来；但现货已经回落，NAND 比 DRAM 弱，股价从高点跌了一大截。以前的周期里，股价也是在利润顶点前后见顶的。", f"Profits are still at the top, with Micron's margin at {F['gm']:.0f}% and no build-up of stock; but spot has come down, NAND is weaker than DRAM and the shares are well off their highs. In earlier cycles the shares also topped out around the peak in profits.")),
               (T("什么时候会供过于求？", "When will supply exceed demand?"), T("没有人能确定。新厂集中在 2027 年下半年到 2028 年投产，SK 海力士认为缺口会持续到 2030 年，TrendForce 则预计 2027 年下半年 DRAM 价格走平。先看库存天数、现货与合约的差价这两项。", "Nobody knows. New fabs come in from late 2027 through 2028; SK hynix sees shortage until 2030, while TrendForce expects DRAM prices to flatten in the second half of 2027. Watch days of stock and the gap between spot and contract first.")),
               (T("韩国芯片出口数据什么时候公布？", "When are Korea's chip exports published?"), T("每月 1 日公布上月全月，11 日和 21 日前后公布当月前 10 天和前 20 天。", "On the 1st for the previous month, with the first ten and twenty days published around the 11th and 21st."))]
        H += faq(qas, zh) + self.end([(BASE + "makers.html", T("厂商财报", "Makers")), (BASE + "stocks.html", T("存储股", "Memory stocks")), (BASE + "dram.html", T("DRAM 价格", "DRAM prices"))])
        return self.write(BASE + "cycle.html", T("存储芯片周期：毛利率、库存、扩产时间表和韩国芯片出口 | 珍兴资本", "The memory-chip cycle: margins, inventory, new fabs and Korean chip exports | ZX Capital"),
                          T(f"美光毛利率 {F['gm']:.0f}%，库存约 {dq[-1][1]:.0f} 天，韩国芯片出口 {self.m(F['ko'][0], False)}同比 {pct(F['ko'][2], 0)}。四轮周期里股价比利润早多久见顶，新厂什么时候投产，供给每年增加多少。", f"Micron's gross margin is {F['gm']:.0f}%, stock about {dq[-1][1]:.0f} days, Korean chip exports {pct(F['ko'][2], 0)} on the year. How early shares peaked in four cycles, when new fabs open and how fast supply grows."), H, qas, ch)

    # ------------------------------------------------------------ makers
    def accounts(self):
        """(name, revenue, on quarter, on year, op margin, stock days, a year ago, capex share, note) of the newest quarter, in local currency."""
        T, X, out = self.T, self.X, []
        fix = self.K["fix"]
        nm = {"MU": ("美光", "Micron"), "SNDK": ("闪迪", "Sandisk"), "000660.KS": ("SK 海力士", "SK hynix"), "005930.KS": ("三星电子", "Samsung"), "285A.T": ("铠侠", "Kioxia"), "2408.TW": ("南亚科", "Nanya"), "688825.SS": ("长鑫存储", "CXMT")}
        cur = {"MU": "USD", "SNDK": "USD", "000660.KS": "KRW", "005930.KS": "KRW", "285A.T": "JPY", "2408.TW": "TWD", "688825.SS": "CNY"}
        for t in ("000660.KS", "MU", "005930.KS", "285A.T", "SNDK", "688825.SS", "2408.TW"):
            R = {}
            if t in X["books"]:
                B = X["books"][t]
                for i, q in enumerate(B["q"]):
                    R[q] = {k: None if B[k][i] is None else B[k][i] * 1e6 for k in ("rev", "gp", "op", "cogs", "inv", "capex")}
            else:
                for q, r in (X["fin"].get(t) or {}).items():
                    r = dict(r)
                    f = (fix.get(t) or {}).get(q)
                    if f:
                        r.update(rev=f[0] * 1e6, gp=f[1] * 1e6, cogs=(f[0] - f[1]) * 1e6, op=None, capex=None)
                    if r.get("rev") and (not r.get("cogs") or r["cogs"] <= 0 or abs(r["rev"] - r["cogs"] - (r.get("gp") or 0)) > r["rev"] * .03):
                        r = {k: v for k, v in r.items() if k in ("rev",)}
                    R[q] = r
            qs = [q for q in sorted(R) if R[q].get("rev")]
            if not qs or not R[qs[-1]].get("cogs"):
                continue
            q = qs[-1]
            back = lambda a, b: next((x for x in qs if a <= (dt.date.fromisoformat(q) - dt.date.fromisoformat(x)).days <= b), None)  # noqa: E731
            p, y = back(80, 100), back(350, 380)
            r, g = R[q], lambda k: R[k] if k else {}  # noqa: E731
            dy = lambda r: r["inv"] / r["cogs"] * 91 if r.get("inv") and r.get("cogs") else None  # noqa: E731
            out.append(dict(t=t, n=nm[t][0 if self.zh else 1], cur=cur[t], q=mend(q), rev=r["rev"], qoq=(r["rev"] / R[p]["rev"] - 1) * 100 if p else None, yoy=(r["rev"] / R[y]["rev"] - 1) * 100 if y else None, op=r["op"] / r["rev"] * 100 if r.get("op") else None,
                            op0=g(y)["op"] / g(y)["rev"] * 100 if g(y).get("op") else None, d=dy(r), d0=dy(g(y)), cap=r["capex"] / r["rev"] * 100 if r.get("capex") else None))
        return out

    def makers(self):
        P, T, F, K, zh = self.P, self.T, self.F, self.K, self.zh
        ch, alt = {}, {}
        rk = F["rk"]
        H = head(T("厂商财报", "The makers"), self.says()["makers"][2], money(rk[-1], zh, 1), T(f"{te.qn(rk[0], 1)}全球 DRAM 营收", f"DRAM revenue, {te.qn(rk[0], 0)}"))
        R = K["rank"]
        ql = lambda q: f"{q[2:4]}Q{q[5]}"  # noqa: E731
        cn = lambda k: CO[k][0 if zh else 1]  # noqa: E731
        D_, N_ = R["DRAM"], R["NAND"]
        mk = lambda rows, ks, rest: [dict(n=cn(k), c=c, y=[round(r[i + 1] * 1e3) for r in rows]) for i, (k, c) in enumerate(ks)] + ([dict(n=T("其他", "Others"), c="#53578a", y=[round((r[-1] - sum(r[1:-1])) * 1e3) for r in rows])] if rest else [])  # noqa: E731
        gd, gn = (rk[-1] / D_[0][-1]), sum(F["nk"][1:]) / sum(N_[0][1:])
        alt["rank"] = {"dram": dict(l=[ql(r[0]) for r in D_], s=mk(D_, [("samsung", "s"), ("skhynix", "v"), ("micron", "a"), ("nanya", "p")], True), num=[money(rk[-1], zh, 1).replace(" billion", "B"), "DRAM", te.qn(rk[0], zh)],
                                    sub=T(f"三个季度里 DRAM 行业的季度营收变成了原来的 {gd:.1f} 倍，几乎全靠涨价。最近一季 SK 海力士增长最快，环比 {pct((rk[2] / F['rk0'][2] - 1) * 100, 0)}，三星 {pct((rk[1] / F['rk0'][1] - 1) * 100, 0)}，美光 {pct((rk[3] / F['rk0'][3] - 1) * 100, 0)}。",
                                          f"Quarterly DRAM revenue grew {gd:.1f}-fold in three quarters, nearly all of it price. SK hynix grew fastest last quarter at {pct((rk[2] / F['rk0'][2] - 1) * 100, 0)}, with Samsung at {pct((rk[1] / F['rk0'][1] - 1) * 100, 0)} and Micron at {pct((rk[3] / F['rk0'][3] - 1) * 100, 0)}.")),
                       "nand": dict(l=[ql(r[0]) for r in N_], s=mk(N_, [("samsung", "s"), ("skhynix", "v"), ("kioxia", "p"), ("micron", "a"), ("sandisk", "g")], False), num=[money(sum(F["nk"][1:]), zh, 1).replace(" billion", "B"), "NAND", te.qn(F["nk"][0], zh)],
                                    sub=T(f"前五大 NAND 厂商合计 {sum(F['nk'][1:]) * 10:,.0f} 亿美元，三个季度变成 {gn:.1f} 倍，最近一季环比 {pct((sum(F['nk'][1:]) / sum(F['nk0'][1:]) - 1) * 100, 0)}。",
                                          f"The five largest NAND makers took ${sum(F['nk'][1:]):.0f} billion, {gn:.1f} times three quarters earlier and {pct((sum(F['nk'][1:]) / sum(F['nk0'][1:]) - 1) * 100, 0)} on the quarter."))}
        ch["rank"] = dict(t="cols", stack=1, f="m", **alt["rank"]["dram"])
        H += f'<section class="tp">{ctl("rank", [("dram", "DRAM"), ("nand", "NAND")])}<h2 data-s="rank">{T("每家每季卖了多少", "What each maker sells in a quarter")}</h2><p class="sub" id="rank-t">{alt["rank"]["dram"]["sub"]}</p>' + svg("rank", T("各厂商营收", "Revenue by maker"), True, " tall") + "</section>"
        A = self.accounts()
        rich = [a for a in A if a["op"] and round(a["op"]) >= 80]
        cu = lambda a: P.G.big(a["rev"], a["cur"], zh) if a["cur"] != "TWD" else (f"NT${a['rev'] / 1e8:,.0f} 亿" if zh else f"NT${a['rev'] / 1e9:,.0f}B")  # noqa: E731
        ar = lambda a, b, u: "—" if b is None else f"{b:.0f}{u}" + (f"<small>{T('一年前', 'was')} {a:.0f}{u}</small>" if a is not None else "")  # noqa: E731
        H += sec(T(f"{len(A)} 家里有 {len(rich)} 家，每 100 元收入留下 80 元以上的营业利润", f"{len(rich)} of {len(A)} makers keep 80% or more of revenue as operating profit"),
                 T("各公司最近一季的数字，按本国货币。库存天数越低，说明货越不够卖。三星是全公司，包括手机和家电；只看芯片部门，三季度营收 147.1 万亿韩元，营业利润 106.5 万亿，利润率 72%。",
                   "Each company's newest quarter in its own currency. Fewer days of stock means tighter supply. Samsung includes phones and appliances; its chip division alone made 106.5 trillion won on 147.1 trillion of revenue in the third quarter, a 72% margin."),
                 table([T("公司", "Company"), T("季度营收", "Revenue"), T("环比", "On quarter"), T("同比", "On year"), T("营业利润率", "Operating margin"), T("库存天数", "Days of stock"), T("资本开支占收入", "Capex, % of sales")],
                       [[a["n"] + f'<small>{T(f"截至 {self.m(a["q"])}", f"to {self.m(a["q"])}")}</small>', cu(a), pct(a["qoq"], 0), pct(a["yoy"], 0), ar(a["op0"], a["op"], "%"), ar(a["d0"], a["d"], ""), "—" if a["cap"] is None else "&lt;1%" if a["cap"] < 1 else f"{a['cap']:.0f}%"] for a in A]), "acc", True)
        o_ = sorted((a for a in A if a["op"]), key=lambda a: -a["op"])
        ch["acc"] = dict(t="rows", sub=T("最近一季的营业利润率", "Operating margin, newest quarter"), r=[dict(n=a["n"], v=a["op"] / 100, t=f"{a['op']:.0f}%", s=T(f"截至 {self.m(a['q'])}", f"to {self.m(a['q'])}"), c="v") for a in o_], o=dict(val=80, lab=190))
        H += P.makers()
        u = K["units"]
        mx = max(r[2] for r in u["rows"])
        H += sec(T("美光的四块业务，最新一季", "Micron's four businesses, newest quarter"), T(f"手机和电脑业务的毛利率 {u['rows'][2][4]}%，比带 HBM 的云端内存 {u['rows'][0][4]}% 还高，普通内存现在比 AI 内存更赚钱。DRAM 价格一季涨了{u['dram'][2]}，NAND 涨了 {u['nand'][2]}。下一季指引营收 {u['guide'][0] * 10} 亿美元上下，毛利率约 {u['guide'][2]}%。",
                 f"The phone and PC business earns a {u['rows'][2][4]}% gross margin, above the {u['rows'][0][4]}% of cloud memory with HBM: ordinary memory now earns more than AI memory. DRAM prices rose {u['dram'][3]} in the quarter and NAND in the {u['nand'][3]}. Guidance is about ${u['guide'][0]} billion of revenue at roughly {u['guide'][2]}% margin."),
                 bars([(r[0 if zh else 1], T(f"毛利率 {r[4]}%", f"{r[4]}% gross margin"), r[2] / mx, money(r[2], zh), "a", pct(r[3], 0)) for r in u["rows"]], ("", "", T("营收", "Revenue"), T("环比", "On quarter"))), "unit", True)
        ch["unit"] = dict(t="rows", sub=T("截至 2026 年 12 月 3 日的季度", "Quarter to December 3, 2026"), r=[dict(n=r[0 if zh else 1], v=r[2] / mx, t=money(r[2], zh), s=T(f"毛利率 {r[4]}%", f"{r[4]}% gross margin"), c="a") for r in u["rows"]], o=dict(val=130, lab=230))
        H += sec(T("长约把周期往后推了，但没有取消它", "Long contracts delay the cycle; they do not end it"), T("以前存储是按月谈价的生意，这一轮客户愿意签好几年。跌价时这些合同能不能执行，还没有经过考验。", "Memory used to be priced month by month; this time customers sign for years. Whether the contracts hold when prices fall has yet to be tested."),
                 table([T("公司", "Company"), T("已经锁定的部分", "What is locked in")], [[r[0 if zh else 1], r[2 if zh else 3]] for r in K["lta"]], 2).replace('<td class="l">', '<td class="l t">'))
        cx = next((a for a in A if a["t"] == "688825.SS"), None)
        cq = (self.X.get("peers") or {}).get("688825.SS")
        if cx and cq:
            H += sec(T("长鑫存储：第四家大厂", "CXMT: a fourth large maker"), T(f"中国最大的 DRAM 厂商，2026 年 7 月 27 日在上海科创板上市，代码 688825。截至 {self.m(cx['q'])}的季度营收 {cx['rev'] / 1e8:,.0f} 亿元，环比 {pct(cx['qoq'], 0)}，同比 {pct(cx['yoy'], 0)}，营业利润率 {cx['op']:.0f}%。现价 {cq['px']:.2f} 元，比上市后的高点低 {abs(cq['dd']):.0f}%。它主要做 DDR4、DDR5 和手机内存，HBM 还没有大量出货。",
                     f"China's largest DRAM maker listed on Shanghai's STAR Market on July 27, 2026 as 688825. In the quarter to {self.m(cx['q'])} it took in {cx['rev'] / 1e9:,.0f} billion yuan, {pct(cx['qoq'], 0)} on the quarter and {pct(cx['yoy'], 0)} on the year, with an operating margin of {cx['op']:.0f}%. The shares are ¥{cq['px']:.2f}, {abs(cq['dd']):.0f}% below their post-listing high. It makes DDR4, DDR5 and phone memory; HBM is not yet shipping in volume."), light=True)
        sh = {x[0]: x[1] for x in P.M["share"]["DRAM"]}
        qas = [(T("全球最大的内存厂商是谁？", "Who is the largest memory maker?"), T(f"三星。{te.qn(rk[0], 1)} DRAM 营收 {rk[1] * 10:,.0f} 亿美元，占 {rk[1] / rk[-1] * 100:.0f}%；SK 海力士 {rk[2] * 10:,.0f} 亿，美光 {rk[3] * 10:,.0f} 亿。", f"Samsung, with ${rk[1]:.0f} billion of DRAM revenue in {te.qn(rk[0], 0)}, {rk[1] / rk[-1] * 100:.0f}% of the market; SK hynix had ${rk[2]:.0f} billion and Micron ${rk[3]:.0f} billion.")),
               (T("为什么 SK 海力士利润率比三星高？", "Why is SK hynix more profitable than Samsung?"), T("SK 海力士只做存储，三星全公司还有手机、家电和晶圆代工。只比芯片部门，差距小得多。", "SK hynix makes only memory, while Samsung also sells phones, appliances and foundry services. Comparing chip divisions, the gap is much smaller.")),
               (T("长鑫存储占多少份额？", "How big is CXMT?"), T(f"按 Counterpoint 的统计，2026 年三季度约占全球 DRAM 营收的 {sh.get('cxmt', 9)}%，一年前是 5%。", f"About {sh.get('cxmt', 9)}% of world DRAM revenue in the third quarter of 2026 by Counterpoint's count, against 5% a year earlier.")),
               (T("美光下一次财报是什么时候？", "When does Micron report next?"), T(f"预计 {self.d(self.S['earn']['MU']['next'], True)}。" if self.S["earn"].get("MU", {}).get("next", "") > self.now else "日期还没有公布，通常在 3 月下旬。", f"Expected on {self.d(self.S['earn']['MU']['next'], True)}." if self.S["earn"].get("MU", {}).get("next", "") > self.now else "No date yet; usually late March."))]
        H += faq(qas, zh) + self.end([(BASE + "stocks.html", T("存储股", "Memory stocks")), (BASE + "cycle.html", T("供需周期", "Cycle and supply")), ("/stock/MU.html", T("美光个股页", "Micron")), ("/stock/SNDK.html", T("闪迪个股页", "Sandisk"))])
        return self.write(BASE + "makers.html", T("存储厂商财报对比：三星、SK 海力士、美光、铠侠、闪迪、长鑫营收和利润率 | 珍兴资本", "Memory makers compared: Samsung, SK hynix, Micron, Kioxia, Sandisk and CXMT | ZX Capital"),
                          T(f"{te.qn(rk[0], 1)}全球 DRAM 营收 {rk[-1] * 10:,.0f} 亿美元。各家营收、营业利润率、库存天数、资本开支、市场份额、美光分业务和长约，一页对比。", f"DRAM revenue was ${rk[-1]:.0f} billion in {te.qn(rk[0], 0)}. Revenue, margins, stock, capital spending, market share, Micron by business and long-term contracts, side by side."), H, qas, ch, alt=alt)

    # ------------------------------------------------------------ stocks
    def stocks(self):
        P, T, F, X, zh = self.P, self.T, self.F, self.X, self.zh
        ch, alt = {}, {}
        st, W = self.S["stocks"], X["week"]
        mu = F["mu"]
        H = head(T("存储股", "Memory stocks"), self.says()["stocks"][2], f"${mu['px']:,.2f}", T(f"美光，{self.d(mu['asof'])}", f"Micron, {self.d(mu['asof'])}"))
        NM = {"MU": (T("美光", "Micron"), "a"), "000660.KS": (T("SK 海力士", "SK hynix"), "v"), "005930.KS": (T("三星电子", "Samsung"), "s"), "SNDK": (T("闪迪", "Sandisk"), "p"), "^SOX": (T("费城半导体指数", "Chip index (SOX)"), "g")}
        end = W["MU"]["d"][-1]

        def rebase(ts, start):
            x = [d for d in W["MU"]["d"] if d >= start]
            s = []
            for t in ts:
                pr = dict(zip(W[t]["d"], W[t]["c"]))
                y, v = [], None
                ks = sorted(pr)
                i = 0
                for d in x:
                    while i < len(ks) and ks[i] <= d:
                        v = pr[ks[i]]
                        i += 1
                    y.append(v)
                b = y[0]
                s.append(dict(n=NM[t][0], c=NM[t][1], y=[round(v / b * 100, 1) for v in y], w=2.6 if t == "MU" else 2.0))
            return x, s
        e = dt.date.fromisoformat(end)
        A = {"y1": (["MU", "000660.KS", "005930.KS", "SNDK", "^SOX"], (e - dt.timedelta(days=366)).isoformat(), T("一年前", "a year ago")), "y3": (["MU", "000660.KS", "005930.KS", "^SOX"], (e - dt.timedelta(days=1096)).isoformat(), T("三年前", "three years ago")), "all": (["MU", "000660.KS", "005930.KS", "^SOX"], "2016-01-01", T("2016 年初", "the start of 2016"))}
        for k, (ts, a, w) in A.items():
            x, s = rebase(ts, a)
            b = max(s, key=lambda q: q["y"][-1])
            alt.setdefault("run", {})[k] = dict(x=x, s=s, num=[f"{b['y'][-1] / 100:.1f}×", b["n"], T(f"从{w}起", f"since {w}")], sub=T(f"{w}投 100，现在值多少。涨得最多的是{b['n']}，变成 {b['y'][-1]:,.0f}；费城半导体指数是 {s[-1]['y'][-1]:,.0f}。韩国股票按韩元算。", f"What 100 invested {w if k == 'all' else w} is worth now. {b['n']} did best at {b['y'][-1]:,.0f}, against {s[-1]['y'][-1]:,.0f} for the chip index. Korean shares are in won.").replace("invested the start", "invested at the start"))
        ch["run"] = dict(t="line", f="n", log=1, **alt["run"]["y1"])
        H += f'<section class="tp">{ctl("run", [("y1", T("一年", "1 year")), ("y3", T("三年", "3 years")), ("all", T("2016 年以来", "Since 2016"))])}<h2 data-s="run">{T("放在一起比", "Side by side")}</h2><p class="sub" id="run-t">{alt["run"]["y1"]["sub"]}</p>' + svg("run", T("股价对比", "Share prices compared"), True, " tall") + "</section>"
        rows = []
        for t, x in [*st.items(), *(X.get("peers") or {}).items()]:
            v = (X.get("val") or {}).get(t) or {}
            nm = f'<a href="{P.p}{x["page"]}">{esc(x["zh" if zh else "en"])}</a>' if x.get("page") else esc(x["zh" if zh else "en"])
            c = {"TWD": "NT$"}.get(x["cur"]) or P.G.CUR.get(x["cur"], "")
            cap = x.get("mcap_usd")
            td = lambda v, d=1: f'<span class="{cls(v)}">{pct(v, d)}</span>'  # noqa: E731
            rows.append((x.get("mcap_usd") or 0, [nm + f"<small>{esc(x['biz_zh' if zh else 'biz_en'])}</small>", f"{c}{x['px']:,.0f}" if x["px"] >= 1000 else f"{c}{x['px']:,.2f}", td(x["d1"]), td(x["m1"]), td(x["y1"], 0) if x.get("y1") is not None else "—", td(x["dd"], 0) + f"<small>{self.m(x['hi_date'])}</small>",
                                                    f"{x['pe']:.1f}" if x.get("pe") else "—", f"{v['fpe']:.1f}" if v.get("fpe") else "—", "—" if not cap else te.usd(cap / 1e6, zh) if zh else (f"${cap / 1e12:.2f}T" if cap >= 1e12 else f"${cap / 1e9:,.0f}B")]))
        rows = [r for _c, r in sorted(rows, key=lambda r: -r[0])]
        H += sec(T(f"{len(rows)} 只存储相关股票", f"{len(rows)} memory and storage stocks"), T("按市值从大到小。韩国、日本、中国台湾和大陆的股票用当地货币报价，市值折算成美元。", "Largest first. Prices are in local currency, market values in US dollars."),
                 table([T("公司", "Company"), T("股价", "Price"), T("当日", "Day"), T("近 1 月", "1 month"), T("近 1 年", "1 year"), T("距一年高点", "From 1-year high"), T("市盈率", "P/E"), T("预期市盈率", "Forward P/E"), T("市值", "Market value")], rows), "all")
        ch["all"] = dict(t="rows", sub=T("比一年内最高价低多少", "How far each is below its one-year high"), r=[dict(n=x["zh" if zh else "en"], v=abs(x["dd"]) / 100, t=pct(x["dd"], 0), s=T("高点 ", "High ") + self.m(x["hi_date"]), c="p") for _t, x in sorted([*st.items(), *(X.get("peers") or {}).items()], key=lambda i: i[1]["dd"])[:10]], o=dict(val=80, lab=210))
        # shares against the price index, both as a share of their own highs
        k = next((r for r in P.R if r["k"] == "stocks"), None)
        if k:
            al = P.X["all"] + ([P.X["all_now"]] if P.X.get("all_now") else [])
            x = [f"{m}-28" for m in P.ms] + ([self.now] if P.X.get("all_now") else [])
            x = x[:len(al)]
            sv = k["v"][:len(P.ms)] + ([k["v"][-1]] if P.X.get("all_now") else [])
            i0 = next(i for i, v in enumerate(sv) if v is not None)
            hi = max(al)
            pi = al.index(hi)
            ch["lead"] = dict(t="line", x=x[i0:], s=[dict(n=T("七只存储股平均", "Seven stocks, average"), c="a", y=sv[i0:], w=2.6), dict(n=T("珍兴存储价格指数", "ZX Memory Price Index"), c="s", y=[round(v / hi * 100, 1) for v in al][i0:], w=2.6)], f="p", lo=0, sub=T("各自占自身最高点的百分比", "Each as a share of its own high"))
            lag = pi - k["i"]
            H += sec(T(f"股价比芯片价格早 {lag} 个月见顶", f"The shares peaked {lag} months before chip prices") if lag > 0 else T("股价和芯片价格", "Shares and chip prices"),
                     T(f"存储股在 {self.m(P.ms[k['i']])}见顶，芯片价格到 {self.m(P.ms[pi]) if pi < len(P.ms) else self.m(self.now)}才见顶。{self.m(X['falls'][-1][1])}美光一度比高点低 {abs(X['falls'][-1][2]):.0f}%，之后反弹了 {(mu['px'] / (X['falls'][-1][2] / 100 + 1) / mu['hi'] - 1) * 100:.0f}%，芯片价格同期还在往下走。",
                       f"Memory stocks peaked in {self.m(P.ms[k['i']])}, chip prices in {self.m(P.ms[pi]) if pi < len(P.ms) else self.m(self.now)}. Micron was {abs(X['falls'][-1][2]):.0f}% below its high in {self.m(X['falls'][-1][1])} and has since bounced {(mu['px'] / (X['falls'][-1][2] / 100 + 1) / mu['hi'] - 1) * 100:.0f}%, while chip prices kept slipping."), svg("lead", T("股价与芯片价格", "Shares and chip prices"), True), "lead", True)
        C = self.cycles()
        old = [c for c in C[:-1] if c["pe"]]
        B = self.B
        pb = []
        for q, eq, sh in zip(B["q"], B["eq"], B["sh"]):
            px = X["month"].get(q[:7]) or X["month"].get((dt.date.fromisoformat(q[:8] + "01") - dt.timedelta(days=2)).isoformat()[:7])
            if eq and sh and px:
                pb.append([q, round(px * sh / eq, 2)])
        pb.append([mu["asof"], round(mu["px"] * B["sh"][-1] / B["eq"][-1], 2)])
        ch["pb"] = dict(t="line", x=[r[0] for r in pb], s=[dict(n=T("市净率", "Price to book"), c="v", y=[r[1] for r in pb], w=2.6, fill=1)], f="x", lo=0, num=[f"{pb[-1][1]:.1f}×", T("市净率", "price to book"), self.d(mu["asof"], True)], sub=T("美光市值是净资产的几倍，每季末", "Micron's market value over its net assets, each quarter-end"))
        av = sorted(r[1] for r in pb)[len(pb) // 2]
        fpe = ((X.get("val") or {}).get("MU") or {}).get("fpe")
        H += sec(T(f"市盈率只有 {mu['pe']:.0f} 倍，不等于便宜", f"{mu['pe']:.0f} times earnings is not the same as cheap"),
                 T(f"存储股的市盈率在利润见顶时最低，因为市场预期利润会掉。看净资产更稳：美光现在是净资产的 {pb[-1][1]:.1f} 倍，{pb[0][0][:4]} 年以来的中位数是 {av:.1f} 倍。" + (f"按未来一年预期利润算的市盈率是 {fpe:.1f} 倍，前提是利润还能再涨。" if fpe else ""),
                   f"Memory stocks look cheapest on earnings when profits peak, because the market expects them to fall. Net assets are steadier: Micron trades at {pb[-1][1]:.1f} times book, against a median of {av:.1f} since {pb[0][0][:4]}." + (f" On next year's forecast profit it is {fpe:.1f} times, which assumes profits keep rising." if fpe else "")),
                 svg("pb", T("美光市净率", "Micron price to book")), "pb")
        fl = [f for f in X["falls"] if f[0] > "2009"]  # the prices on file start in late 2008, in the middle of a fall
        done = [f for f in fl if f[3]]
        yr = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days / 365.25  # noqa: E731
        ms = lambda v: T(f"{v * 12:.0f} 个月", f"{v * 12:.0f} months") if v < 2 else T(f"{v:.1f} 年", f"{v:.1f} years")  # noqa: E731
        H += sec(T(f"美光 2009 年以来跌过 {len(fl)} 次四成以上", f"Micron has fallen 40% or more {len(fl)} times since 2009"), T(f"每次都涨了回来，平均从高点到收复用了 {ms(sum(yr(f[0], f[3]) for f in done) / len(done))}，最久的 {ms(max(yr(f[0], f[3]) for f in done))}。", f"It recovered every time so far, taking {ms(sum(yr(f[0], f[3]) for f in done) / len(done))} on average from high to new high and {ms(max(yr(f[0], f[3]) for f in done))} at the longest."),
                 table([T("高点", "High"), T("低点", "Low"), T("最大跌幅", "Fall"), T("跌了多久", "Time falling"), T("收复用时", "Time to recover")], [[self.d(f[0], True), self.d(f[1], True), f'<span class="dn">{pct(f[2], 0)}</span>', ms(yr(f[0], f[1])), ms(yr(f[0], f[3])) if f[3] else T("还没有", "not yet")] for f in reversed(fl)]), "fall", True)
        ch["fall"] = dict(t="rows", sub=T("美光每次从高点跌四成以上", "Micron's falls of 40% or more"), r=[dict(n=self.m(f[0]), v=abs(f[2]) / 100, t=pct(f[2], 0), s=(T("收复 ", "Recovered in ") + ms(yr(f[0], f[3]))) if f[3] else T("还没收复", "Not yet recovered"), c="p") for f in reversed(fl)], o=dict(val=80, lab=190))
        for t, nm in (("MU", T("美光", "Micron")), ("SNDK", T("闪迪", "Sandisk"))):
            r = X["react"][t]
            up = sum(1 for x in r if x[1] > 0)
            alt.setdefault("re", {})[t.lower()] = dict(l=[f"{x[0][2:4]}/{int(x[0][5:7])}" for x in r], s=[dict(n=T("次日涨跌", "Next day"), c="v", y=[x[1] for x in r])], notes=[T(f"之前一个月 {pct(x[2])}", f"Month before {pct(x[2])}") + (T(f"，之后一个月 {pct(x[3])}", f", month after {pct(x[3])}") if x[3] is not None else "") if x[2] is not None else "" for x in r], num=[pct(r[-1][1]), nm, self.d(r[-1][0], True)],
                                                       sub=T(f"{nm}最近 {len(r)} 次财报，{up} 次上涨，{len(r) - up} 次下跌，平均波动 {sum(abs(x[1]) for x in r) / len(r):.0f}%。最近一次（{self.d(r[-1][0])}）{pct(r[-1][1])}。", f"Over {nm}'s last {len(r)} reports the shares rose {up} times and fell {len(r) - up}, moving {sum(abs(x[1]) for x in r) / len(r):.0f}% on average. The latest ({self.d(r[-1][0])}) was {pct(r[-1][1])}."))
        ch["re"] = dict(t="cols", f="p", neg=1, lab=34, lf="pc", **alt["re"]["mu"])
        H += sec(T("财报第二天怎么走", "The day after results"), alt["re"]["mu"]["sub"], ctl("re", [("mu", T("美光", "Micron")), ("sndk", T("闪迪", "Sandisk"))]) + svg("re", T("财报后涨跌", "Moves after results")), "re")
        nx = sorted((v["next"], st[t]["zh" if zh else "en"]) for t, v in self.S["earn"].items() if v.get("next", "") > self.now and t in st)
        qas = [(T("存储股为什么先跌？", "Why did memory stocks fall first?"), next((a for q, a in P.qs if "先跌" in q or "fall first" in q), T("股价反映的是明年的利润，芯片价格反映的是今天的供需，所以股价常常先转向。", "Shares price in next year's profit while chip prices reflect today's supply, so shares usually turn first."))),
               (T("存储股有哪些？", "Which stocks are memory stocks?"), T("美股有美光（MU）、闪迪（SNDK）；韩国有三星电子、SK 海力士；日本有铠侠；A 股有长鑫存储（688825）、兆易创新、江波龙、佰维存储；中国台湾有南亚科。西部数据和希捷主要做机械硬盘。", "In the US, Micron (MU) and Sandisk (SNDK); in Korea, Samsung and SK hynix; in Japan, Kioxia; in mainland China, CXMT, GigaDevice, Longsys and Biwin; in Taiwan, Nanya. Western Digital and Seagate mainly make hard drives.")),
               (T("美光历史上最多跌过多少？", "What is Micron's worst fall?"), T(f"2009 年以来最深的一次是从 {self.m(min(fl, key=lambda f: f[2])[0])}到 {self.m(min(fl, key=lambda f: f[2])[1])}，跌了 {abs(min(f[2] for f in fl)):.0f}%。", f"Since 2009 the deepest was from {self.m(min(fl, key=lambda f: f[2])[0])} to {self.m(min(fl, key=lambda f: f[2])[1])}, a fall of {abs(min(f[2] for f in fl)):.0f}%.")),
               (T("下一次财报是谁？", "Who reports next?"), T(f"{nx[0][1]}，预计 {self.d(nx[0][0], True)}。" if nx else "日期还没有公布。", f"{nx[0][1]}, expected on {self.d(nx[0][0], True)}." if nx else "No dates yet."))]
        H += faq(qas, zh) + self.end([("/stock/MU.html", T("美光个股页", "Micron")), ("/stock/SNDK.html", T("闪迪个股页", "Sandisk")), ("/stock/WDC.html", T("西部数据个股页", "Western Digital")), (BASE + "cycle.html", T("供需周期", "Cycle and supply"))])
        return self.write(BASE + "stocks.html", T("存储股：美光、闪迪、三星、SK 海力士、铠侠、长鑫股价和估值对比 | 珍兴资本", "Memory stocks: Micron, Sandisk, Samsung, SK hynix, Kioxia and CXMT compared | ZX Capital"),
                          T(f"美光 {mu['px']:,.0f} 美元，比高点低 {abs(mu['dd']):.0f}%。{len(rows)} 只存储股的涨跌、估值和市值，股价和芯片价格谁先见顶，美光历次大跌和财报后的走势。", f"Micron is ${mu['px']:,.0f}, {abs(mu['dd']):.0f}% off its high. Moves, valuation and size of {len(rows)} memory stocks, how shares lead chip prices, Micron's past falls and how it trades after results."), H, qas, ch, alt=alt, asof=mu["asof"])

    # ------------------------------------------------------------ news
    def news(self):
        P, T, K, zh = self.P, self.T, self.K, self.zh
        n = 20
        H = head(T("动态和时间线", "News and timeline"), T("存储行业最近发生了什么，接下来看什么，以及这一轮行情是怎么走过来的。", "What has just happened in memory, what comes next, and how this cycle got here."), self.d(P.M["news"][0]["date"]), T("最近更新", "latest item"))
        H += P.news(n)
        H += sec(T("这一轮怎么走过来的", "How this cycle got here"), "", '<ol class="nl s">' + "".join(f'<li><time class="n">{self.m(a)}</time><p>{esc(b if zh else c)}</p></li>' for a, b, c in reversed(K["past"])) + "</ol>", light=True)
        G_ = [("DRAM", T("内存。断电就清空，速度快，电脑和服务器正在处理的数据放在这里。", "Working memory: fast, and empty when the power is off.")), ("NAND", T("闪存。断电不丢数据，固态硬盘和手机存储用它。", "Flash storage: keeps data without power; used in SSDs and phones.")), ("HBM", T("把多层 DRAM 叠在一起，紧贴 AI 芯片的高速内存。", "Stacked DRAM packaged beside AI chips.")),
              (T("合约价", "Contract price"), T("原厂和大客户谈定的价格，通常一个月或一个季度一次。", "Agreed between makers and large buyers, monthly or quarterly.")), (T("现货价", "Spot price"), T("贸易商之间当天的成交价，量小，但转向最早。", "What traders pay on the day: small volume, first to turn.")), (T("Gb 和 GB", "Gb and GB"), T("芯片按 Gb 报价，内存条按 GB 卖，8 Gb 等于 1 GB。", "Chips are quoted in Gb, modules in GB; 8 Gb make 1 GB.")),
              (T("晶圆", "Wafer"), T("还没切割的整片硅片，NAND 现货按晶圆上每颗芯片的容量报价。", "The uncut silicon disc; NAND spot is quoted per chip on it.")), (T("位元出货", "Bit shipments"), T("按容量算的出货量，用来区分是涨价还是多卖。", "Sales measured in capacity, to tell price from volume.")), ("ASP", T("平均售价。营收变化等于位元出货变化乘以平均售价变化。", "Average selling price. Revenue is bits times ASP.")),
              (T("长约", "Long-term agreement"), T("几年期的供货合同，锁定数量，价格通常在区间内浮动。", "A multi-year supply contract with fixed volume and prices in a range.")), (T("库存天数", "Days of stock"), T("手里的货按现在的速度够卖多少天，上升是转弱的早期信号。", "How long stock lasts at the current pace; a rise is an early sign of weakness.")), ("eTT", T("没有经过原厂完整测试的颗粒，便宜，多用在低价内存条。", "Chips not fully tested by the maker; cheap, for low-cost modules."))]
        H += sec(T("看懂这些新闻要知道的词", "Words you need for this news"), "", '<dl class="gls">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in G_) + "</dl>")
        nw = P.M["news"][0]
        qas = [(T("存储芯片最新消息是什么？", "What is the latest memory news?"), f"{self.d(nw['date'], True)}{T('：', ': ')}{nw['zh' if zh else 'en']}"),
               (T("合约价每月什么时候公布？", "When are contract prices published?"), T("每月最后一个工作日前后公布当月价格，月中有时会有一次更新。", "Around the last working day of each month, sometimes with a mid-month update."))]
        H += faq(qas, zh) + self.end([(BASE, T("存储总览", "Memory overview")), (BASE + "cycle.html", T("供需周期", "Cycle and supply")), (BASE + "stocks.html", T("存储股", "Memory stocks"))])
        return self.write(BASE + "news.html", T("存储芯片最新动态：DRAM、NAND、HBM 价格消息、财报日历和时间线 | 珍兴资本", "Memory chip news: DRAM, NAND and HBM prices, results calendar and timeline | ZX Capital"),
                          T(f"存储行业动态，更新到 {self.d(nw['date'], True)}：{re.split(r'(?<=。)', nw['zh'])[0]}附接下来的财报和合约价日期、这一轮行情的时间线和术语解释。", f"Memory industry news to {self.d(nw['date'], True)}. {re.split(r'(?<=[.])' + chr(92) + 's', nw['en'])[0]} With coming dates, a timeline of this cycle and a glossary."), H, qas)


def write(G, lang, M, C, H, HI, HJ, S):
    K = json.load(open(os.path.join(te.ROOT, "content", "memory_deep.json"), encoding="utf-8"))
    S = json.loads(json.dumps(S))
    for t, rows in K["fix"].items():
        for r in (S["earn"].get(t) or {}).get("q", []) if not t.startswith("_") else []:
            if r[0] in rows:
                r[1:4] = [v * 1e6 for v in rows[r[0]]]
    for t, B in ((S.get("more") or {}).get("books") or {}).items():
        e = S["earn"].get(t) or {}
        if e.get("q") and (dt.date.fromisoformat(B["q"][-1]) - dt.date.fromisoformat(e["q"][0][0])).days > 45:
            e["q"].insert(0, [mend(B["q"][-1]), B["rev"][-1] * 1e6, B["gp"][-1] * 1e6, (B["ni"][-1] or 0) * 1e6])
            e["q"] = e["q"][:5]
            e["last_q"] = mend(B["q"][-1])
    s = Section(memory_page.Page(G, lang, M, C, H, HI, HJ, S), K, S)
    s.says()
    return [f() for f in (s.overview, s.dram, s.nand, s.hbm, s.cycle, s.makers, s.stocks, s.news)]
