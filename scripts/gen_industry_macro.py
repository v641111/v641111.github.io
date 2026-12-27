# -*- coding: utf-8 -*-
"""The macro section: /industry/macro/ (overview) and its ten pages, + /zh/.

    python scripts/gen_industry_macro.py

Reads data/macro.json (update_macro.py, twice a day) and content/macro.json (rate cycles, Fed projections and the release
calendar, kept by hand). Every sentence with a figure is worked out from the data, so it changes when the data does.
Shared parts are in sect_kit.py; the economy map, the GDP ranking, the calculators and the charts counted in months are in
assets/zx/macro.js.
"""
import datetime as dt
import json
import math
import os
import re
import statistics

from sect_kit import ROOT, Sect, bars, ctl, faq, foot, head, pct, sec, svg, table, te, tiles

BASE = "/industry/macro/"
# the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "money.html", "Money Supply", "M2 和印钱"), (BASE + "money-gdp.html", "Money and GDP", "印钱和 GDP"), (BASE + "rates.html", "Rate Cycles", "利率周期"), (BASE + "central-banks.html", "Central Banks", "各国央行"), (BASE + "inflation.html", "Inflation", "通胀"),
         (BASE + "gdp.html", "GDP", "GDP 和增长"), (BASE + "debt.html", "Debt", "政府债务"), (BASE + "jobs.html", "Jobs, Recessions", "就业和衰退"), (BASE + "assets.html", "Assets", "宏观和资产"), (BASE + "china.html", "China", "中国宏观")]
# Chinese, English, colour in the GDP ranking
LAND = {"USA": ("美国", "United States", "#f2b56b"), "CHN": ("中国", "China", "#e0697a"), "JPN": ("日本", "Japan", "#7cd6f0"), "DEU": ("德国", "Germany", "#a684e6"), "GBR": ("英国", "United Kingdom", "#7f9bd8"), "FRA": ("法国", "France", "#e08bc6"), "IND": ("印度", "India", "#5fb3a8"), "ITA": ("意大利", "Italy", "#9bbf6a"), "CAN": ("加拿大", "Canada", "#c9a84e"), "BRA": ("巴西", "Brazil", "#6fb98f"),
        "RUS": ("俄罗斯", "Russia", "#b9bbd3"), "KOR": ("韩国", "South Korea", "#8fb7e6"), "AUS": ("澳大利亚", "Australia", "#d39b7a"), "ESP": ("西班牙", "Spain", "#cf8a5b"), "MEX": ("墨西哥", "Mexico", "#8d9a5b"), "ARG": ("阿根廷", "Argentina", "#8487b3"), "AUT": ("奥地利", "Austria", "#8487b3"), "BEL": ("比利时", "Belgium", "#8487b3"), "CHE": ("瑞士", "Switzerland", "#8487b3"), "DNK": ("丹麦", "Denmark", "#8487b3"),
        "IDN": ("印度尼西亚", "Indonesia", "#8487b3"), "IRN": ("伊朗", "Iran", "#8487b3"), "IRQ": ("伊拉克", "Iraq", "#8487b3"), "NGA": ("尼日利亚", "Nigeria", "#8487b3"), "NLD": ("荷兰", "Netherlands", "#8487b3"), "PHL": ("菲律宾", "Philippines", "#8487b3"), "POL": ("波兰", "Poland", "#8487b3"), "SAU": ("沙特", "Saudi Arabia", "#8487b3"), "SWE": ("瑞典", "Sweden", "#8487b3"), "TUR": ("土耳其", "Turkey", "#8487b3"),
        "VEN": ("委内瑞拉", "Venezuela", "#8487b3"), "ZAF": ("南非", "South Africa", "#8487b3"), "THA": ("泰国", "Thailand", "#8487b3"), "SGP": ("新加坡", "Singapore", "#8487b3"), "MYS": ("马来西亚", "Malaysia", "#8487b3"), "VNM": ("越南", "Vietnam", "#8487b3"), "EGY": ("埃及", "Egypt", "#8487b3"), "AGO": ("安哥拉", "Angola", "#8487b3")}
BANK = {"US": ("美国", "United States"), "XM": ("欧元区", "Euro area"), "JP": ("日本", "Japan"), "GB": ("英国", "United Kingdom"), "CN": ("中国", "China"), "CA": ("加拿大", "Canada"), "AU": ("澳大利亚", "Australia"), "NZ": ("新西兰", "New Zealand"), "CH": ("瑞士", "Switzerland"), "SE": ("瑞典", "Sweden"), "NO": ("挪威", "Norway"), "KR": ("韩国", "South Korea"), "IN": ("印度", "India"), "ID": ("印度尼西亚", "Indonesia"),
        "BR": ("巴西", "Brazil"), "MX": ("墨西哥", "Mexico"), "ZA": ("南非", "South Africa"), "TR": ("土耳其", "Turkey"), "RU": ("俄罗斯", "Russia"), "HK": ("中国香港", "Hong Kong"), "DE": ("德国", "Germany"), "FR": ("法国", "France"), "IT": ("意大利", "Italy"), "ES": ("西班牙", "Spain"), "GR": ("希腊", "Greece"), "SG": ("新加坡", "Singapore"), "TH": ("泰国", "Thailand"), "MY": ("马来西亚", "Malaysia"),
        "PL": ("波兰", "Poland"), "AR": ("阿根廷", "Argentina"), "SA": ("沙特", "Saudi Arabia"), "NL": ("荷兰", "Netherlands"), "BE": ("比利时", "Belgium")}
HOLD = {"Japan": "日本", "United Kingdom": "英国", "China, Mainland": "中国大陆", "Belgium": "比利时", "Cayman Islands": "开曼群岛", "Luxembourg": "卢森堡", "Canada": "加拿大", "Ireland": "爱尔兰", "France": "法国", "Switzerland": "瑞士", "Taiwan": "中国台湾", "Singapore": "新加坡", "Hong Kong": "中国香港", "Norway": "挪威", "India": "印度", "Brazil": "巴西", "Korea, South": "韩国", "Saudi Arabia": "沙特"}
GLINE, CLINE = 2.5, 3                                                   # growth and inflation lines of the economy map
QUAD = {"gl": ("增长快、物价稳", "Fast growth, low inflation", "v"), "gh": ("增长快、物价涨得快", "Fast growth, high inflation", "a"), "sl": ("增长慢、物价稳", "Slow growth, low inflation", "s"), "sh": ("增长慢、物价涨得快", "Slow growth, high inflation", "p")}
ITEMS = [("CUUR0000SEEB", "大学学费", "College tuition"), ("CPIMEDNS", "医疗", "Medical care"), ("CUUR0000SEFV", "在外就餐", "Eating out"), ("CUUR0000SEHA", "房租", "Rent"), ("CUUR0000SEHF01", "电费", "Electricity"), ("CPIUFDNS", "食品", "Food"), ("CUUR0000SETB01", "汽油", "Gasoline"),
         ("CUUR0000SETA02", "二手车", "Used cars"), ("CUUR0000SETA01", "新车", "New cars"), ("CPIAPPNS", "衣服", "Clothing")]


def K(s):
    return int(s[:4]) * 12 + int(s[5:7]) - 1


def M(s):
    """A series as {month number: value}."""
    k, st = K(s["s"]), {"m": 1, "q": 3, "y": 12}[s["f"]]
    return {k + i * st: v for i, v in enumerate(s["v"]) if v is not None}


def ym(k, d=False):
    return f"{k // 12}-{k % 12 + 1:02d}" + ("-01" if d else "")


def yoy(a):
    return {k: (v / a[k - 12] - 1) * 100 for k, v in a.items() if k - 12 in a}


def cor(p):
    x, y = zip(*p)
    mx, my = statistics.mean(x), statistics.mean(y)
    return sum((a - mx) * (b - my) for a, b in p) / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def last(a, n=0):
    return a[sorted(a)[-1 - n]]


class Macro(Sect):
    base, pages, name, title = BASE, PAGES, "macro", ("宏观经济", "Macro")

    def __init__(self, lang, D, C):
        super().__init__(lang)
        self.D, self.C, self.F = D, C, D["fred"]
        self.asof = max(D["at"].values())
        self.S = {k: M(v) for k, v in D["fred"].items() if isinstance(v, dict) and "v" in v}
        self.N = {k: M(v) for k, v in D["cn"].items() if isinstance(v, dict)}
        S = self.S
        self.cpi, self.m2y, self.core = yoy(S["CPIAUCSL"]), yoy(S["M2SL"]), yoy(S["PCEPILFE"])
        self.gy = yoy(S["GDPC1"])
        t = D["fred"]["target"]
        self.cy = D["px"]["cycles"]
        self.now, self.up = t[-1][1], self.cy[-1]["k"] == "up"
        self.moved = abs(self.cy[-1]["r1"] - self.cy[-1]["r0"])
        self.quads()

    def write(self, cur, title, desc, body, qas, ch=None, alt=None, js=None):
        """Chinese text gets a space where it meets letters and figures."""
        if self.zh:
            sp = lambda t: re.sub(r"(?<=[\u4e00-\u9fff])(?=[A-Za-z0-9$])|(?<=[A-Za-z0-9%])(?=[\u4e00-\u9fff])", " ", t)  # noqa: E731
            deep = lambda v: sp(v) if isinstance(v, str) else [deep(x) for x in v] if isinstance(v, (list, tuple)) else {k: deep(x) for k, x in v.items()} if isinstance(v, dict) else v  # noqa: E731
            body = re.sub(r">[^<]+<", lambda m: sp(m.group(0)), body)
            title, desc, qas, ch, alt = sp(title), sp(desc), deep(qas), deep(ch), deep(alt)
        js = dict(js or {}, rec=[[a + "-01", (b or ym(max(self.S["USREC"]))) + "-28"] for a, b, _ in self.D["px"]["rec"]])
        return super().write(cur, title, desc, body, qas, ch, alt, js)

    # ------------------------------------------------------------ words and figures
    def mo(self, k):
        return te.month(ym(k), self.zh)

    def ms(self, k):
        """A month, short."""
        return ym(k) if self.zh else f"{dt.date(k // 12, k % 12 + 1, 1):%b %Y}"

    def qn(self, k):
        return te.qn(f"{k // 12}Q{k % 12 // 3 + 1}", self.zh)

    def tr(self, b, d=1, cur="$"):
        """Billions of dollars (or another currency) as trillions."""
        if self.zh:
            return f"{b / 1e3:,.{d}f} 万亿" + ({"$": "美元", "¥": "元", "": ""}[cur])
        return f"{cur}{b / 1e3:,.{d}f} trillion"

    def fed(self, v=None):
        v = self.now if v is None else v
        return f"{v - .25:.2f}%–{v:.2f}%"

    def st(self):
        """What the Fed is doing, as a phrase."""
        c, T = self.cy[-1], self.T
        n = f"{self.moved:.2f}"
        a = self.day(c["a"][:7])
        return T(f"{a}开始{'加息' if self.up else '降息'}，已经{'加' if self.up else '降'}了 {n} 个百分点", f"has {'raised' if self.up else 'cut'} rates by {n} points since {a}")

    def line(self, a, frm=None, d=2):
        k = [x for x in range(max(min(a), K(frm) if frm else 0), max(a) + 1)]
        st = 3 if len(a) > 1 and sorted(a)[1] - sorted(a)[0] == 3 else 1
        k = [x for x in k if (x - min(a)) % st == 0]
        return [ym(x, True) for x in k], [None if x not in a else round(a[x], d) for x in k]

    @staticmethod
    def mn(v):
        return f"{v:.2f}".replace("-", "−")

    def lines(self, rows, frm, f="p", d=2, **kw):
        """A chart of several monthly series on one time axis: rows = (name, colour, {month: value}, more)."""
        ks = sorted({k for r in rows for k in r[2] if k >= K(frm)})
        return dict(t="line", f=f, x=[ym(k, True) for k in ks], s=[dict(n=r[0], c=r[1], y=[None if k not in r[2] else round(r[2][k], d) for k in ks], **(r[3] if len(r) > 3 else {})) for r in rows], **kw)

    def quads(self):
        """Every quarter since 1948 on the map of growth and inflation, and how assets did in each part since 1971."""
        S, g = self.S, self.gy
        C = dict(S["CPIAUCSL"])
        for k in range(min(C) + 1, max(C)):                               # October 2025 was never collected
            if k not in C:
                C[k] = math.sqrt(C[k - 1] * C[k + 1])
        self.cfull, c = C, yoy(C)
        nm = lambda a, b: ("g" if a >= GLINE else "s") + ("h" if b >= CLINE else "l")  # noqa: E731
        self.path = []
        for k in sorted(g):
            v = [c[k + i] for i in range(3) if k + i in c]
            if k >= K("1960-01") and v:
                self.path.append((k, round(g[k], 1), round(statistics.mean(v), 1)))
        self.q = nm(*self.path[-1][1:])
        at = {k: nm(a, b) for k, a, b in self.path}
        sp, au, y, tb = M(self.D["px"]["spx"]), M(self.D["px"]["gold"]), S["GS10"], S["TB3MS"]

        def bond(k):
            a, b = y[k - 1] / 100, y[k] / 100
            return a / b * (1 - (1 + b) ** -9.917) + (1 + b) ** -9.917 - 1 + a / 12
        R = {q: [[], [], [], [], []] for q in QUAD}
        for k in range(K("1971-09"), min(max(y), max(tb), max(sp), max(C)) + 1):
            q = at.get(k - k % 3)
            if q:
                for i, v in enumerate((sp[k] / sp[k - 1] - 1, bond(k), au[k] / au[k - 1] - 1, tb[k] / 1200, C[k] / C[k - 1] - 1)):
                    R[q][i].append(v)
        self.ret = {q: [(math.exp(12 * statistics.mean(math.log(1 + x) for x in v)) - 1) * 100 for v in a] + [len(a[0])] for q, a in R.items()}

    def foot2(self, links, note=""):
        return foot(note, links, self.zh)

    def keyrows(self):
        """Latest figures: name, now, before, a year ago, month."""
        T, S, N = self.T, self.S, self.N
        out = []

        def add(g, n, a, f, st=1, u=None):
            k = max(a)
            b = max(x for x in a if x < k)
            p = lambda x: "—" if x not in a else f(a[x])  # noqa: E731
            out.append((g, [f'<a href="{self.p}{BASE}{u}.html">{n}</a>' if u else n, f"<b>{f(a[k])}</b>", p(b), p(k - 12), self.ms(k) if st == 1 else self.qs(k)]))
        P = lambda v: f"{v:.1f}%"  # noqa: E731
        jobs = {k: S["PAYEMS"][k] - S["PAYEMS"][k - 1] for k in S["PAYEMS"] if k - 1 in S["PAYEMS"]}
        J = lambda v: (f"{v / 10:+.1f} 万" if self.zh else f"{v * 1000:+,.0f}").replace("-", "−")  # noqa: E731
        us, cn = T("美国", "United States"), T("中国", "China")
        add(us, T("物价（CPI）同比", "Consumer prices, on the year"), self.cpi, P, u="inflation")
        add(us, T("核心 PCE 物价同比", "Core PCE prices, on the year"), self.core, P, u="inflation")
        add(us, T("失业率", "Unemployment"), S["UNRATE"], P, u="jobs")
        add(us, T("新增就业", "Jobs added in the month"), jobs, J, u="jobs")
        add(us, T("实际 GDP 同比", "Real GDP, on the year"), self.gy, P, 3, "gdp")
        add(us, T("M2 同比", "M2, on the year"), self.m2y, P, u="money")
        add(us, T("30 年房贷利率", "30-year mortgage rate"), S["MORTGAGE30US"], lambda v: f"{v:.2f}%", u="rates")
        add(cn, T("物价（CPI）同比", "Consumer prices, on the year"), N["cpi"], P, u="china")
        add(cn, T("出厂价格（PPI）同比", "Factory prices, on the year"), N["ppi"], P, u="china")
        add(cn, T("GDP 累计同比", "GDP, year to date"), N["gdpy"], P, 3, "china")
        add(cn, T("M2 同比", "M2, on the year"), N["m2y"], P, u="china")
        add(cn, T("制造业 PMI", "Manufacturing PMI"), N["pmi"], lambda v: f"{v:.1f}", u="china")
        add(cn, T("社会零售总额同比", "Retail sales, on the year"), N["rty"], P, u="china")
        return out

    def qs(self, k):
        return f"{k // 12} 年 {k % 12 // 3 + 1} 季度" if self.zh else f"Q{k % 12 // 3 + 1} {k // 12}"

    def cal(self, n=8):
        T, out = self.T, []
        nm = {"cpi": ("{}的物价（CPI）", "Consumer prices for {}"), "jobs": ("{}的就业报告", "Jobs report for {}"), "pce": ("{}的 PCE 物价和个人收支", "PCE prices, income and spending for {}"), "gdp": ("{} GDP 初值", "GDP for {}, first estimate"), "fed": ("美联储公布利率决定", "The Fed’s rate decision")}
        for d, k, x in self.C["calendar"]:
            if d < self.asof or len(out) >= n:
                continue
            w = "" if k == "fed" else self.day(x) if len(x) == 7 else te.qn(x[:4] + "Q" + x[5], self.zh)
            t = T(*nm[k]).format(w)
            if k == "fed" and x:
                t += T("，同时更新经济预测", ", with new projections")
            out.append(dict(date=d, zh=t + "。", en=t + "."))
        return out

    # ------------------------------------------------------------ overview
    def overview(self):
        T, S, N, D, zh = self.T, self.S, self.N, self.D, self.zh
        ch = {}
        k, g, c = self.path[-1]
        z = 0 if zh else 1
        A = [T("美股", "Stocks"), T("国债", "Bonds"), T("黄金", "Gold"), T("现金", "Cash")]
        cards = ""
        for q in ("gl", "gh", "sl", "sh"):
            r = self.ret[q]
            cards += f'<div data-q="{q}" class="c-{QUAD[q][2]}{" on" if q == self.q else ""}"><h3>{QUAD[q][z]}</h3><p>' + "".join(f"<span>{a}<b>{pct(v)}</b></span>" for a, v in zip(A, r)) + "</p></div>"
        clock = (f'<section class="tp ck"><h2 data-s="clock">{T("美国经济走到哪一格了", "Where the US economy is on the map")}</h2><p class="sub">{T(f"横轴是增长，纵轴是物价，分界线是 {GLINE}% 和 {CLINE}%。最新位置：增长 {g}%，物价涨 {c}%，属于“{QUAD[self.q][0]}”。", f"Growth runs across and inflation up, divided at {GLINE}% and {CLINE}%. The latest point is {g}% growth with prices up {c}%: {QUAD[self.q][1].lower()}.")}</p>'
                 f'<div class="rct"><button type="button" id="rp" aria-label="{T("播放", "Play")}"></button><input class="rg" type="range" id="rr" min="0" max="{len(self.path) - 1}" step="0.01" value="{len(self.path) - 1}" aria-label="{T("季度", "Quarter")}"><b class="n" id="rq">{self.qs(k)}</b><span id="rt"></span></div>'
                 f'<div class="ckg"><svg id="clock" role="img" aria-label="{T("增长和物价的位置图", "Map of growth and inflation")}"></svg><div><small>{T("1971 年以来，处在每一格时各类资产的年化涨幅", "Yearly return of each asset while the economy was in each part, since 1971")}</small><div class="qd">{cards}</div></div></div></section>')
        m, gd = S["M2SL"], S["GDP"]
        cu = self.cum()
        cy = self.cy[-1]
        debt, inc = last(S["GFDEGDQ188S"]), last(S["A091RC1Q027SBEA"]) / last(S["FGRECPT"]) * 100
        dy = D["tsy"]["debt"]
        G, y1 = D["wb"]["gdp"], D["wb"]["years"][1]
        cnus = G["CHN"][-1] / G["USA"][-1] * 100
        pk = max((a / b * 100, D["wb"]["years"][0] + i) for i, (a, b) in enumerate(zip(G["CHN"], G["USA"])) if a and b)
        un = S["UNRATE"]
        lo = min((v, k) for k, v in un.items() if k >= max(un) - 36)
        sm = last(S["SAHMREALTIME"])
        v18 = self.lagcor()
        up6 = self.bankmoves()
        W = {"money": (self.tr(last(m)), T(f"美国 M2，{self.mo(max(m))}", f"US M2, {self.mo(max(m))}"), T(f"比疫情前多了 {cu['m2'] - 100:.0f}%，同期物价涨了 {cu['cpi'] - 100:.0f}%。现在的增速是 {last(self.m2y):.1f}%，{'比一年前快' if last(self.m2y) > self.m2y.get(max(self.m2y) - 12, 0) else '比一年前慢'}。", f"Up {cu['m2'] - 100:.0f}% since before the pandemic, while prices rose {cu['cpi'] - 100:.0f}%. It is growing {last(self.m2y):.1f}% a year, {'faster' if last(self.m2y) > self.m2y.get(max(self.m2y) - 12, 0) else 'slower'} than a year ago.")),
             "money-gdp": (f"{self.mg('USA'):.0f}% / {self.mg('CHN'):.0f}%", T("货币和 GDP 之比，美国 / 中国", "money as a share of GDP, US / China"), T(f"印钱超过增长的部分，长期看基本变成了物价：{len(D['wb']['scatter'])} 个国家的相关系数是 {self.sccor():.2f}。中国是明显的例外。", f"Money growth beyond output has mostly become inflation in the long run: the correlation across {len(D['wb']['scatter'])} countries is {self.sccor():.2f}. China is a clear exception.")),
             "rates": (self.fed(), T("美联储目标利率", "the Fed’s target rate"), T(f"美联储从{self.st()}。10 年期国债 {self.F['now']['DGS10'][1]:.2f}%，房贷 {self.F['now']['MORTGAGE30US'][1]:.2f}%。", f"The Fed {self.st()}. The 10-year Treasury yields {self.F['now']['DGS10'][1]:.2f}% and mortgages cost {self.F['now']['MORTGAGE30US'][1]:.2f}%.")),
             "central-banks": (f"{up6[0]} : {up6[1]}", T("近半年，加息和降息的央行数", "central banks raising and cutting, six months"), T(f"{len(D['bis']['rate'])} 家央行里，近半年 {up6[0]} 家加息，{up6[1]} 家降息。日本的利率是 {last(M(D['bis']['rate']['JP'])):.2f}%，1995 年以来最高。" if last(M(D['bis']['rate']['JP'])) >= 1 else f"{len(D['bis']['rate'])} 家央行里，近半年 {up6[0]} 家加息，{up6[1]} 家降息。", f"Of {len(D['bis']['rate'])} central banks, {up6[0]} raised rates in the past six months and {up6[1]} cut them. Japan’s rate is {last(M(D['bis']['rate']['JP'])):.2f}%.")),
             "inflation": (f"{last(self.cpi):.1f}%", T(f"美国 CPI 同比，{self.mo(max(self.cpi))}", f"US consumer prices, {self.mo(max(self.cpi))}"), T(f"美联储的目标是 2%，它看的核心 PCE 是 {last(self.core):.1f}%。1971 年的 100 美元，现在只能买到当时 {self.cpin(1971):.0f} 美元的东西。", f"The Fed aims for 2% and the measure it follows, core PCE, is {last(self.core):.1f}%. A hundred dollars now buys what ${self.cpin(1971):.0f} bought in 1971.")),
             "gdp": (f"{cnus:.0f}%", T(f"中国 GDP 相当于美国，{y1} 年", f"China’s GDP against America’s, {y1}"), T(f"中国 GDP 在 {pk[1]} 年最高到过美国的 {pk[0]:.0f}%，之后因为汇率和物价回落。美国实际 GDP 同比增长 {last(self.gy):.1f}%。", f"It peaked at {pk[0]:.0f}% in {pk[1]} and has slipped since because of exchange rates and prices. US real GDP is up {last(self.gy):.1f}% on the year.")),
             "debt": (self.tr(dy[1]), T(f"美国国债，{self.day(dy[0])}", f"US government debt, {self.day(dy[0])}"), T(f"一年增加 {self.tr(dy[1] - dy[3])}，总额相当于 GDP 的 {debt:.0f}%。联邦收入的 {inc:.0f}% 要拿去付利息。", f"Up {self.tr(dy[1] - dy[3])} in a year, to {debt:.0f}% of GDP. Interest takes {inc:.0f}% of federal revenue.")),
             "jobs": (f"{last(un):.1f}%", T(f"美国失业率，{self.mo(max(un))}", f"US unemployment, {self.mo(max(un))}"), T(f"萨姆规则读数 {self.mn(sm)}，{'已经到了 0.5 的衰退警戒线' if sm >= .5 else '离 0.5 的衰退警戒线还远' if sm < .3 else '接近 0.5 的衰退警戒线'}。六个衰退信号里亮了 {sum(1 for r in self.signals() if r[4] == 2)} 个。", f"The Sahm rule reads {self.mn(sm)}, {'at the 0.5 that marks a recession' if sm >= .5 else 'far below the 0.5 that marks a recession' if sm < .3 else 'close to the 0.5 that marks a recession'}. {sum(1 for r in self.signals() if r[4] == 2)} of six recession signals are on.")),
             "assets": (self.col(self.ret["gl"][0], 1) + " / " + self.col(self.ret["sh"][0], 1), T("美股年化：增长快物价稳 / 增长慢物价涨得快", "stocks a year: best setting / worst setting"), T(f"1971 年以来，增长快、物价稳的时候美股最好；增长慢、物价涨得快的时候只有 {self.ret['sh'][0]:.0f}%，跑不过现金的 {self.ret['sh'][3]:.0f}%。", f"Since 1971 US stocks did best when growth was fast and inflation low. In slow growth with high inflation they returned {self.ret['sh'][0]:.0f}% a year, less than cash at {self.ret['sh'][3]:.0f}%.")),
             "china": (f"{last(N['cpi']):.1f}% / {last(N['ppi']):.1f}%", T(f"中国 CPI / PPI，{self.mo(max(N['cpi']))}", f"China’s consumer / factory prices, {self.mo(max(N['cpi']))}"), T(f"M2 增长 {last(N['m2y']):.1f}%，社会零售只增长 {last(N['rty']):.1f}%，出口增长 {last(N['exy']):.0f}%：外面强，里面弱。" if last(N["exy"]) > 10 > 3 > last(N["rty"]) else f"M2 增长 {last(N['m2y']):.1f}%，社会零售增长 {last(N['rty']):.1f}%，出口增长 {last(N['exy']):.0f}%。", f"M2 is growing {last(N['m2y']):.1f}%, retail sales {last(N['rty']):.1f}% and exports {last(N['exy']):.0f}%."))}
        kr = self.keyrows()
        hd = [T("指标", "Indicator"), T("最新", "Latest"), T("上一期", "Before"), T("一年前", "A year ago"), T("时间", "Period")]
        H = head(T("宏观经济", "The macro picture"), T("钱多不多，利率往哪走，物价涨得快不快，经济有没有风险，对股票、债券和黄金意味着什么。", "How much money there is, where rates are going, how fast prices rise, whether a recession is near, and what it means for stocks, bonds and gold."), self.fed(), T(f"美联储目标利率<br>{self.day(cy['b'])}最近一次{'加息' if self.up else '降息'}", f"the Fed’s target rate,<br>last {'raised' if self.up else 'cut'} on {self.day(cy['b'])}"))
        H += clock + self.entries(W)
        H += sec(T("最新数据", "Latest figures"), "", "".join(f'<h3 class="mt">{gn}</h3>' + table(hd, [r for a, r in kr if a == gn]) for gn in dict.fromkeys(a for a, _ in kr)), None, True)
        H += self.two((T("接下来公布", "Coming up"), self.news(self.cal())), (T("怎么把这些串起来", "How the pieces fit"), '<div class="pts">' + "".join(f"<h3>{a}</h3><p>{b}</p>" for a, b in (
            (T("钱多了，物价会晚一两年反应", "Money first, prices a year or two later"), T(f"2021 年 2 月美国 M2 增速到 26.8%，物价涨幅 16 个月后才到 9% 的高点。但 1990 到 2019 年这个关系几乎消失（相关系数 {self.mn(v18[1])}），因为多出来的钱没有花出去。", f"US M2 growth peaked at 26.8% in February 2021 and inflation peaked at 9% sixteen months later. From 1990 to 2019 the link all but vanished (correlation {self.mn(v18[1])}), because the extra money was not spent.")),
            (T("物价涨得快，央行就加息", "High inflation brings rate rises"), T("加息让贷款变贵，买房、开工厂、招人都会减少，物价才慢慢降下来。这个过程通常要一年以上。", "Dearer loans mean fewer homes bought, factories built and people hired, and inflation slows. It usually takes more than a year.")),
            (T("加过头，就会衰退", "Too much of it brings a recession"), T("衰退前常见的顺序是：短期利率高过长期利率，申请失业救济的人增加，失业率上升，然后央行快速降息。", "The usual order is: short rates rise above long ones, jobless claims increase, unemployment climbs, then the central bank cuts fast.")))) + "</div>"), False)
        qas = [(T("看宏观经济先看哪几个数？", "Which macro figures matter most?"), T("先看四个：物价涨幅（CPI 和核心 PCE）、失业率、美联储的利率、10 年期国债收益率。前两个决定美联储怎么做，后两个直接影响房贷和股票估值。", "Four: inflation (CPI and core PCE), unemployment, the Fed’s rate and the 10-year Treasury yield. The first two drive the Fed; the last two feed straight into mortgages and stock valuations.")),
               (T("美联储现在是加息还是降息？", "Is the Fed raising or cutting rates?"), T(f"目标利率是 {self.fed()}。美联储从{self.st()}。", f"The target is {self.fed()}. The Fed {self.st()}.")),
               (T("现在有衰退的迹象吗？", "Are there signs of a recession?"), T(f"失业率 {last(un):.1f}%，萨姆规则读数 {self.mn(sm)}（到 0.5 才算触发）。具体信号见“就业和衰退”一页。", f"Unemployment is {last(un):.1f}% and the Sahm rule reads {self.mn(sm)}, with 0.5 as the trigger. See the page on jobs and recessions for each signal.")),
               (T("这些数据多久更新一次？", "How often is this updated?"), T("每天自动检查两次，官方公布后当天或第二天就会换成新的。", "It is checked twice a day, so new official figures appear the same day or the next."))]
        H += faq(qas, zh)
        H += self.foot2([("/us/fear-index/", T("恐慌指数", "Fear index")), ("/gold/", T("黄金", "Gold")), ("/returns/", T("大类资产排行", "Asset returns")), ("/industry/commodities/", T("大宗商品", "Commodities"))])
        js = dict(clock=dict(p=[[self.qs(a), b, c_] for a, b, c_ in self.path], g=GLINE, c=CLINE, q={q: [v[z], v[2]] for q, v in QUAD.items()}, r={q: [round(x, 1) for x in v[:4]] for q, v in self.ret.items()}, a=A))
        return self.write(BASE, T("宏观经济：M2、利率周期、通胀、GDP、国债和衰退信号", "Macro Economy: Money Supply, Rates, Inflation and Debt"), T(f"美联储利率 {self.fed()}，美国 CPI {last(self.cpi):.1f}%，失业率 {last(un):.1f}%，M2 增长 {last(self.m2y):.1f}%。印钱和 GDP、利率周期、通胀、国债、衰退信号、中国宏观，十一个页面，每天自动更新。", f"The Fed’s rate is {self.fed()}, US inflation {last(self.cpi):.1f}%, unemployment {last(un):.1f}%. Money supply, rate cycles, inflation, GDP, debt, recession signals and China, updated daily."), H, qas, ch, js=js)

    # figures used on more than one page
    def cpin(self, y, amt=100):
        """What `amt` of today's dollars bought in year y."""
        a = self.S["CPIAUCNS"]
        v = [a[k] for k in range(y * 12, y * 12 + 12) if k in a]
        return amt * statistics.mean(v) / last(a)

    def cum(self):
        """Since January 2020 = 100."""
        S, k = self.S, K("2020-01")
        sp, au = M(self.D["px"]["spx"]), M(self.D["px"]["gold"])
        f = lambda a, b=k: last(a) / a[b] * 100  # noqa: E731
        return dict(m2=f(S["M2SL"]), cpi=f(S["CPIAUCSL"]), wage=f(S["CES0500000003"]), rent=f(S["CUUR0000SEHA"]), home=f(S["CSUSHPINSA"]), gdp=f(S["GDP"]), real=f(S["GDPC1"]), spx=f(sp), gold=f(au))

    def mg(self, c):
        return self.D["wb"]["last"][c]["mr"][1]

    def lagcor(self, lag=18):
        a, b = self.m2y, yoy(self.cfull)
        return [cor([(a[k - lag], b[k]) for k in b if K(x) <= k < K(y) and k - lag in a]) for x, y in (("1961-07", "1990-01"), ("1990-01", "2020-01"), ("2020-01", "2100-01"))]

    def sccor(self):
        return cor([(r[2] - r[4], r[3]) for r in self.D["wb"]["scatter"]])

    def rates(self):
        """Central bank rates by month; the Fed and the ECB to today."""
        R = {k: M(v) for k, v in self.D["bis"]["rate"].items()}
        for a in R.values():                                              # Japan set no rate in 2001-06 and 2013-16; it stayed near zero
            for m in range(min(a) + 1, max(a)):
                a.setdefault(m, a[m - 1])
        k = K(self.F["now"]["ECBDFR"][0])
        for m in range(max(R["US"]) + 1, k + 1):
            R["US"][m] = R["US"][m - 1]
        R["US"][k] = self.now - .125
        e = self.S["ECBDFR"]
        for m in range(max(R["XM"]) + 1, k + 1):
            R["XM"][m] = e.get(m, R["XM"][m - 1])
        return R

    def bankmoves(self, n=6):
        u = d = 0
        for a in self.rates().values():
            k = max(a)
            c = a[k] - a.get(k - n, a[k])
            u, d = u + (c > .01), d + (c < -.01)
        return u, d

    # ------------------------------------------------------------ money supply
    def money(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        m, y = S["M2SL"], self.m2y
        k = max(m)
        ch["m2"] = self.lines([("M2", "a", {a: b for a, b in m.items()}, dict(fill=1))], "1959-01", "tb", 0, log=1, sub=T("美国 M2，十亿美元换算成万亿，对数坐标", "US M2, trillions of dollars, log scale"), num=[self.tr(m[k]), pct(y[max(y)]), T(f"{self.mo(k)}，同比", f"{self.mo(k)}, on the year")])
        pk = max((v, a) for a, v in y.items())
        lo = min((v, a) for a, v in y.items())
        ch["m2y"] = self.lines([(T("M2 同比", "M2, on the year"), "a", y, dict(fill=1, base=0))], "1960-01", "p", 1, marks=[[0, ""]], num=[f"{last(y):.1f}%", T("M2 同比", "M2 growth"), self.mo(max(y))], sub=T("美国 M2 比一年前多了多少", "Growth of US M2 on the year"))
        # the Fed's balance sheet against M2
        wal, base = {a: v / 1e3 for a, v in S["WALCL"].items()}, S["BOGMBASE"]
        ch["fed"] = self.lines([(T("美联储总资产", "The Fed’s assets"), "v", wal, dict(fill=1)), (T("基础货币", "Monetary base"), "s", {a: v for a, v in base.items() if a >= K("2002-12")})], "2002-12", "tb", 0, lo=0, num=[self.tr(last(wal)), pct(last(wal) / wal[max(wal) - 12] * 100 - 100), T("美联储总资产，一年变化", "the Fed’s assets, change in a year")], sub=T("万亿美元", "Trillions of dollars"))
        r = lambda a, x, z: a[K(z)] / a[K(x)] * 100 - 100  # noqa: E731
        q1 = [(T("2008 年 8 月到 2011 年 8 月", "Aug 2008 to Aug 2011"), "2008-08", "2011-08"), (T("2020 年 2 月到 2022 年 2 月", "Feb 2020 to Feb 2022"), "2020-02", "2022-02")]
        why = table([T("两次印钱", "Two rounds of printing"), T("基础货币", "Monetary base"), "M2", T("之后两年物价", "Prices, two years after")], [[a, pct(r(base, b, c), 0), pct(r(m, b, c), 0), pct(r(self.cfull, c, f"{int(c[:4]) + 2}{c[4:]}"), 0)] for a, b, c in q1])
        # four economies in dollars
        ex, eu, jy = S["EXCHUS"], S["EXUSEU"], S["EXJPUS"]
        ea, jp = M(D["money"]["ea"]), M(D["money"]["jp"])
        cm = {a: v / 10 for a, v in self.N["m2"].items()}                 # 亿元 -> billions of yuan
        X = {"US": m, "CN": {a: v / ex[a] for a, v in cm.items() if a in ex}, "XM": {a: v * eu[a] for a, v in ea.items() if a in eu}, "JP": {a: v / jy[a] for a, v in jp.items() if a in jy}}
        nm = {"US": (T("美国", "United States"), "a"), "CN": (T("中国", "China"), "p"), "XM": (T("欧元区", "Euro area"), "v"), "JP": (T("日本", "Japan"), "s")}
        usd = dict(self.lines([(nm[c][0], nm[c][1], X[c]) for c in nm], "2008-01", "tb", 0, lo=0), sub=T("各国 M2 按当月汇率折算成美元", "Each M2 in dollars at that month’s exchange rate"))
        O = {"US": m, "CN": cm, "XM": ea, "JP": jp}
        b0 = K("2008-01")
        loc = dict(self.lines([(nm[c][0], nm[c][1], {a: v / O[c][b0] * 100 for a, v in O[c].items() if a >= b0}) for c in nm], "2008-01", "n", 1), sub=T("本国货币，2008 年 1 月 = 100", "In local currency, January 2008 = 100"))
        nw = {c: (last(X[c]), last(O[c]) / O[c][b0]) for c in nm}
        ch["four"] = dict(num=[self.tr(nw["CN"][0]), T("中国 M2", "China’s M2"), T(f"是美国的 {nw['CN'][0] / nw['US'][0]:.1f} 倍", f"{nw['CN'][0] / nw['US'][0]:.1f} times America’s")], **usd)
        alt["four"] = dict(usd=usd, loc=loc)
        rows = [[nm[c][0], f"<b>{self.tr(nw[c][0])}</b>", pct(last(yoy(O[c]))), T(f"{nw[c][1]:.1f} 倍", f"{nw[c][1]:.1f}x"), self.ms(max(O[c]))] for c in sorted(nm, key=lambda c: -nw[c][0])]
        # where the money went
        cu = self.cum()
        L = [("M2", cu["m2"], "a"), (T("黄金", "Gold"), cu["gold"], "g"), (T("标普 500", "S&P 500"), cu["spx"], "v"), (T("名义 GDP", "GDP in dollars"), cu["gdp"], "s"), (T("平均时薪", "Hourly pay"), cu["wage"], "s"), (T("房租", "Rent"), cu["rent"], "p"), (T("物价", "Consumer prices"), cu["cpi"], "p"), (T("房价", "Home prices"), cu["home"], "p"), (T("实际 GDP", "Real GDP"), cu["real"], "s")]
        L = [L[0]] + sorted(L[1:], key=lambda r: -r[1])
        mx = max(r[1] for r in L) - 100
        ch["went"] = dict(t="rows", sub=T("2020 年 1 月到现在涨了多少", "Change since January 2020"), r=[dict(n=n, s="", v=(v - 100) / mx, t=pct(v - 100, 0), c=c) for n, v, c in L], o=dict(val=90, lab=170))
        ab = [n for n, v, _ in L[1:] if v > cu["m2"]]
        H = head(T("M2 和印钱", "Money supply"), T(f"M2 是现金、存款和货币基金的总和。美国的 M2 比疫情前多了 {cu['m2'] - 100:.0f}%，现在每年增长 {last(y):.1f}%。", f"M2 counts cash, deposits and money-market funds. America’s is {cu['m2'] - 100:.0f}% larger than before the pandemic and growing {last(y):.1f}% a year."), self.tr(m[k]), T(f"美国 M2<br>{self.mo(k)}", f"US M2,<br>{self.mo(k)}"))
        H += f'<section class="tp">{ctl("m2", [("log", T("对数", "Log")), ("lin", T("普通", "Linear"))])}<h2 data-s="m2">{T("美国一共有多少钱", "How much money there is in America")}</h2><p class="sub">{T("灰色竖条是衰退。对数坐标下，斜率越陡说明增长越快。", "Grey bands are recessions. On a log scale a steeper line means faster growth.")}</p>' + svg("m2", "M2", False, " tall") + "</section>"
        H += sec(T("增速比总量更重要", "The pace matters more than the level"), T(f"最快的一次是 {self.mo(pk[1])}，一年多出 {pk[0]:.1f}%；{self.mo(lo[1])}下降 {abs(lo[0]):.1f}%，是有数据以来第一次明显收缩。", f"The fastest growth was {pk[0]:.1f}% in {self.mo(pk[1])}. In {self.mo(lo[1])} M2 was {abs(lo[0]):.1f}% smaller than a year before, the first real contraction on record."), svg("m2y", T("M2 同比", "M2 growth")), "m2y", True)
        H += sec(T("疫情以来，钱去了哪里", "Where the money went after 2020"), T(f"M2 多了 {cu['m2'] - 100:.0f}%，" + (f"{'、'.join(ab)}涨得比它多，" if ab else "") + "工资和物价涨得比它少。拿着资产的人和只拿工资的人，差距就是这样拉开的。" if cu["wage"] < cu["m2"] and cu["cpi"] < cu["m2"] else f"M2 多了 {cu['m2'] - 100:.0f}%。", f"M2 grew {cu['m2'] - 100:.0f}%. " + (f"{(', '.join(ab[:-1]) + ' and ' + ab[-1] if len(ab) > 1 else ab[0]).replace('Home', 'home').replace('Gold', 'gold').replace('S&P', 'The S&P', 1)} rose more; " if ab else "") + "pay and prices rose less. That is how the gap widened between people who own assets and people who only earn wages."),
                 bars([(n, "", (v - 100) / mx, pct(v - 100, 0), c) for n, v, c in L]), "went")
        H += sec(T("印钱的两步：央行和银行", "Printing takes two steps: the central bank, then the banks"), T("美联储买国债，付出去的钱先变成银行的准备金。只有银行贷出去，或者政府直接发给居民，才会变成 M2。", "When the Fed buys Treasuries it pays with bank reserves. They become M2 only when banks lend or the government hands money to households."), svg("fed", T("美联储资产", "The Fed’s assets"), True) + why + f'<p class="sub">{T("2008 年那次，钱大多留在银行账上，物价没有反应。2020 年那次，政府把支票寄到居民手里，M2 和物价都上去了。", "In 2008 most of it stayed on the banks’ books and prices barely reacted. In 2020 the government mailed checks to households, and both M2 and prices jumped.")}</p>', "fed", True)
        H += f'<section>{ctl("four", [("usd", T("折成美元", "In dollars")), ("loc", T("本国货币", "Local currency"))])}<h2 data-s="four">{T("谁印得最多", "Who printed most")}</h2><p class="sub" id="four-t">{usd["sub"]}</p>' + svg("four", T("四大经济体 M2", "M2 of four economies"), True) + table([T("经济体", "Economy"), T("M2 折合美元", "M2 in dollars"), T("同比（本国货币）", "On the year, local currency"), T("2008 年以来", "Since 2008"), T("数据月份", "Month")], rows) + f'<p class="sub">{T("各国 M2 的统计范围不同：中国把企业定期存款也算进来，美国只算到 10 万美元以下的定期存款，所以总量不能简单相比，增速更可比。", "The definitions differ: China counts companies’ time deposits, America only those under $100,000. Growth compares better than size.")}</p></section>'
        qas = [(T("M2 是什么？和 M1 有什么区别？", "What is M2, and how does it differ from M1?"), T("M1 是随时能花的钱：现金和活期存款。M2 再加上定期存款和货币基金。M2 更稳定，所以看“钱多不多”一般用 M2。", "M1 is money ready to spend: cash and checking deposits. M2 adds savings, small time deposits and money-market funds. M2 is steadier, so it is the usual gauge.")),
               (T("美联储印钱等于 M2 增加吗？", "Does the Fed printing money mean M2 rises?"), T("不一定。美联储买债增加的是银行准备金。2008 年 8 月之后的三年，基础货币变成原来的三倍多，M2 只多了两成左右。", "Not always. Its bond purchases create bank reserves. In the three years after August 2008 the monetary base more than tripled while M2 rose by about a fifth.")),
               (T("中国的 M2 为什么比美国多这么多？", "Why is China’s M2 so much larger than America’s?"), T("中国的企业和居民主要靠银行贷款和存款，贷款会产生存款；美国更多用股票和债券融资，这部分不算 M2。统计范围也更宽。", "Chinese companies and households rely on bank loans, and loans create deposits. Americans use stocks and bonds more, which are not in M2. China’s definition is also wider.")),
               (T("M2 增速多少算正常？", "What is normal M2 growth?"), T(f"美国 1960 年以来的中位数是 {statistics.median(y.values()):.1f}%。现在是 {last(y):.1f}%。", f"The US median since 1960 is {statistics.median(y.values()):.1f}% a year. It is {last(y):.1f}% now."))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "money-gdp.html", T("印钱和 GDP 的关系", "Money and GDP")), (BASE + "china.html", T("中国宏观", "China")), ("/gold/", T("黄金", "Gold"))])
        return self.write(BASE + "money.html", T("M2 是什么：美国印了多少钱，钱去了哪里", "M2 Money Supply: How Much Was Printed, Where It Went"), T(f"美国 M2 是 {self.tr(m[k])}，同比增长 {last(y):.1f}%。1959 年以来的走势，美联储资产负债表，中美欧日 M2 对比，疫情后房价、股票、黄金、工资各涨了多少。", f"US M2 is {self.tr(m[k])}, up {last(y):.1f}% on the year. History since 1959, the Fed’s balance sheet, the US, China, euro area and Japan compared, and what rose most after 2020."), H, qas, ch, alt)

    # ------------------------------------------------------------ money and GDP
    def moneygdp(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        m, g, r, p, v = S["M2SL"], S["GDP"], S["GDPC1"], S["GDPDEF"], S["M2V"]
        qm = lambda k: statistics.mean(m[k + i] for i in range(3) if k + i in m)  # noqa: E731
        end = max(k for k in g if k in p and k in r)
        dec = []
        for a, b in ((1960, 1970), (1970, 1980), (1980, 1990), (1990, 2000), (2000, 2010), (2010, 2020), (2020, None)):
            x, z = a * 12, b * 12 if b else end
            n = (z - x) / 12
            lg = lambda f: math.log(f(z) / f(x)) / n * 100  # noqa: B023, E731
            q = [lg(qm), lg(r.get), lg(p.get)]
            dec.append((T(f"{a} 年代" if b else f"{a} 到 {z // 12}", f"{a}s" if b else f"{a}–{z // 12}"), *q, q[1] + q[2] - q[0]))
        ch["dec"] = dict(t="cols", f="p", l=[d[0] for d in dec], s=[dict(n="M2", c="a", y=[round(d[1], 1) for d in dec]), dict(n=T("实际 GDP", "Real GDP"), c="s", y=[round(d[2], 1) for d in dec]), dict(n=T("物价", "Prices"), c="p", y=[round(d[3], 1) for d in dec])], sub=T("美国，每年平均增长", "United States, average growth a year"),
                         num=[f"{dec[-1][1]:.1f}%", T("M2 每年增长", "M2 a year"), dec[-1][0]])
        tb = table([T("每年平均", "Average a year"), T("M2 增长", "M2"), T("= 实际增长", "= real growth"), T("+ 物价", "+ prices"), T("− 流通速度变化", "− change in velocity")], [[d[0], f"<b>{d[1]:.1f}%</b>", f"{d[2]:.1f}%", f"{d[3]:.1f}%", f"{d[4]:+.1f}%".replace("-", "−")] for d in dec])
        ch["v"] = self.lines([(T("流通速度", "Velocity"), "s", v, dict(fill=1))], "1959-01", "v2", 3, lo=1, num=[f"{last(v):.2f}", T("次一年", "times a year"), self.qn(max(v))], sub=T("每 1 美元 M2 一年里被花几次：名义 GDP 除以 M2", "How often each dollar of M2 is spent in a year: GDP divided by M2"))
        pv, lv = max((b, a) for a, b in v.items()), min((b, a) for a, b in v.items())
        # M2 growth moved forward against inflation
        c, my = yoy(self.cfull), self.m2y
        ch["lag"] = self.lines([(T("M2 增速，往后移 18 个月", "M2 growth, moved 18 months later"), "a", {k + 18: x for k, x in my.items()}), (T("物价涨幅", "Inflation"), "p", c)], "1961-07", "p", 1, marks=[[0, ""]], num=[f"{my[max(my)]:.1f}%", T("现在的 M2 增速", "M2 growth now"), T("按 18 个月推，对应一年半以后的物价", "which points to prices a year and a half from now")], sub=T("美国，同比", "United States, on the year"))
        lc = self.lagcor()
        lt = tiles([(T("1961 到 1989 年", "1961 to 1989"), f"{lc[0]:.2f}", T(f"有关系，但更慢：往后移 30 个月是 {self.lagcor(30)[0]:.2f}", f"Linked, but slower: {self.lagcor(30)[0]:.2f} when moved 30 months"), ""), (T("1990 到 2019 年", "1990 to 2019"), f"{lc[1]:.2f}".replace("-", "−"), T("没有关系：多出来的钱留在银行和资产里", "No link: the extra money sat in banks and assets"), ""), (T("2020 年以来", "Since 2020"), f"{lc[2]:.2f}", T("又对上了，而且很紧", "The link came back, and it is tight"), "")]).replace('"nw"', '"nw n3"', 1)
        # countries
        sc = D["wb"]["scatter"]
        nm = lambda r: (LAND.get(r[0], (None, None))[0 if zh else 1]) or r[1]  # noqa: E731
        A = {r[0]: r for r in sc}
        lab = [c_ for c_ in ("CHN", "USA", "JPN", "TUR", "IND", "BRA", "KOR", "RUS", "EGY", "NGA", "AGO", "AUS", "GBR", "CHE") if c_ in A]
        js = dict(sc=[[nm(r), round(r[2] - r[4], 1), r[3], r[7], r[2], r[4], 1 if r[0] in lab else 0] for r in sc])
        cn = A["CHN"]
        # money as a share of GDP
        LD = D["wb"]["last"]
        ck = [c_ for c_ in ("JPN", "CHN", "KOR", "GBR", "THA", "VNM", "CHE", "MYS", "AUS", "CAN", "USA", "BRA", "ZAF", "SGP", "EMU", "IND", "TUR", "IDN", "MEX", "RUS", "ARG") if LD.get(c_, {}).get("mr") and LD[c_]["mr"][0] >= 2019]
        ck.sort(key=lambda c_: -LD[c_]["mr"][1])
        land = lambda c_: T("欧元区", "Euro area") if c_ == "EMU" else LAND[c_][0 if zh else 1]  # noqa: E731
        mx = LD[ck[0]]["mr"][1]
        col = lambda c_: "p" if c_ == "CHN" else "a" if c_ == "USA" else "v"  # noqa: E731
        ch["mr"] = dict(t="rows", sub=T("广义货币占 GDP 的比例", "Broad money as a share of GDP"), r=[dict(n=land(c_), s=str(LD[c_]["mr"][0]), v=LD[c_]["mr"][1] / mx, t=f"{LD[c_]['mr'][1]:.0f}%", c=col(c_)) for c_ in ck[:12]], o=dict(val=80, lab=170))
        cng = D["wb"]["cng"]
        ys = sorted(int(y) for y in cng["mr"] if int(y) >= 1980)
        ch["cnr"] = dict(t="line", f="p", yr=1, x=[f"{y}-01-01" for y in ys], s=[dict(n=T("中国", "China"), c="p", y=[round(cng["mr"][str(y)], 1) for y in ys], fill=1)], lo=0, sub=T("广义货币占 GDP 的比例", "Broad money as a share of GDP"), num=[f"{cng['mr'][str(ys[-1])]:.0f}%", T("中国", "China"), str(ys[-1])])
        us0, us1 = qm(K("1960-01")) / g[K("1960-01")] * 100, qm(end) / g[end] * 100
        H = head(T("印钱和 GDP 的关系", "Money and GDP"), T("多印的钱只有三个去处：买到更多东西（实际增长）、抬高价格（通胀），或者停在账上不动（流通速度下降）。", "New money can only do three things: buy more output (real growth), push up prices (inflation) or sit idle (falling velocity)."), f"{us1:.0f}%", T(f"美国 M2 占 GDP<br>1960 年是 {us0:.0f}%", f"US M2 against GDP,<br>{us0:.0f}% in 1960"))
        H += f'<section class="tp"><h2 data-s="dec">{T("每个年代，多印的钱变成了什么", "What new money became, decade by decade")}</h2><p class="sub">{T(f"1970 年代大半变成了物价。2000 到 2019 年 M2 每年多 6%，物价只涨 2% 左右，因为每一块钱花得越来越慢。2020 年以来每年物价涨 {dec[-1][3]:.1f}%，实际增长 {dec[-1][2]:.1f}%。", f"In the 1970s most of it became inflation. From 2000 to 2019 M2 grew 6% a year and prices only about 2%, because each dollar was spent less often. Since 2020 prices have risen {dec[-1][3]:.1f}% a year and output {dec[-1][2]:.1f}%.")}</p>' + svg("dec", T("每个年代", "By decade"), True) + tb + "</section>"
        H += sec(T("流通速度：同一块钱一年花几次", "Velocity: how often a dollar is spent"), T(f"{self.qn(pv[1])}最高，{pv[0]:.2f} 次；{self.qn(lv[1])}最低，{lv[0]:.2f} 次；现在 {last(v):.2f} 次。速度下降，印钱就不容易变成通胀；速度回升，之前多印的钱会开始起作用。", f"It peaked at {pv[0]:.2f} in {self.qn(pv[1])}, hit a low of {lv[0]:.2f} in {self.qn(lv[1])} and is {last(v):.2f} now. When velocity falls, new money rarely becomes inflation. When it recovers, money printed earlier starts to bite."), svg("v", T("M2 流通速度", "M2 velocity")), "v", True)
        H += sec(T("印钱之后多久物价会涨", "How long until prices react"), T("把 M2 增速往后移 18 个月，再和物价涨幅放在一起。下面三个数是相关系数，1 是完全同步，0 是没有关系。", "M2 growth is moved 18 months later and set against inflation. The three figures are correlations: 1 means they move together, 0 means no link."), svg("lag", T("M2 和物价", "M2 and prices"), True) + lt, "lag")
        H += sec(T(f"{len(sc)} 个国家的答案", f"The answer from {len(sc)} countries"), T(f"每个点是一个国家 2000 年以来的年平均值。横轴是货币增长减去实际 GDP 增长，也就是“多印”的部分；纵轴是物价涨幅。点离斜线越近，多印的钱越是原样变成了物价。中国每年多印 {cn[2] - cn[4]:.1f}%，物价只涨 {cn[3]:.1f}%。", f"Each dot is one country’s yearly average since 2000. Across is money growth minus real GDP growth, the “excess”; up is inflation. The nearer the diagonal, the more fully the excess became inflation. China created {cn[2] - cn[4]:.1f}% too much a year and prices rose {cn[3]:.1f}%."), f'<svg id="sc" class="sct" role="img" aria-label="{T("各国货币增长和通胀", "Money growth and inflation by country")}"></svg>', "sc", True)
        H += self.two((T("中国的钱为什么没有变成通胀", "Why China’s money did not become inflation"), f'<p>{T("第一，很大一部分进了房子和土地，这些价格不算在 CPI 里。第二，贷款投向工厂和基建，生产能力增长比需求还快，东西卖不出价。第三，居民和企业更愿意存起来，存款变成定期，花得更慢。", "Much of it went into homes and land, which are not in the consumer price index. Loans built factories and infrastructure, so supply grew faster than demand and held prices down. And households and firms preferred to save, so money moved more slowly.")}</p><h3 class="mt" data-s="cnr">{T("中国的货币占 GDP", "China’s money against GDP")}</h3>' + svg("cnr", T("中国货币占 GDP", "China’s money against GDP"))),
                      (f'<span data-s="mr">{T("各国的货币占 GDP", "Money against GDP by country")}</span>', bars([(land(c_), "", LD[c_]["mr"][1] / mx, f"{LD[c_]['mr'][1]:.0f}%", col(c_)) for c_ in ck])), False)
        qas = [(T("印钱会让 GDP 增长吗？", "Does printing money raise GDP?"), T("短期可以：钱多了、利率低了，借钱和花钱都会增加。长期不行，实际产出取决于人口、技术和投资，多出来的钱最后会变成更高的价格。", "In the short run it can, because cheaper and more plentiful money encourages borrowing and spending. In the long run output depends on people, technology and investment, and the extra money ends up in prices.")),
               (T("M2 占 GDP 很高说明什么？", "What does a high ratio of M2 to GDP mean?"), T("说明这个经济更依赖银行存款和贷款，也说明每一块钱带来的产出更少。它本身不等于通胀：日本和中国都超过 200%，物价涨幅却很低。", "The economy leans on bank deposits and loans, and each unit of money produces less output. It does not by itself mean inflation: Japan and China are above 200% with low inflation.")),
               (T("为什么 2008 年印钱没有通胀，2020 年有？", "Why no inflation after 2008 but plenty after 2020?"), T("2008 年之后的钱停在银行准备金里，流通速度一直在降。2020 年政府直接给居民发钱，同时供应链中断，需求多、东西少，价格就上去了。", "After 2008 the money stayed in bank reserves and velocity kept falling. In 2020 the government sent it straight to households while supply chains broke down, so more demand met fewer goods.")),
               (T("现在的 M2 增速意味着什么？", "What does today’s M2 growth suggest?"), T(f"美国 M2 正在以每年 {last(my):.1f}% 的速度增长，1960 年以来的中位数是 {statistics.median(my.values()):.1f}%。单看这一项，还没有 2021 年那种信号。" if last(my) < 9 else f"美国 M2 正在以每年 {last(my):.1f}% 的速度增长，高于历史中位数 {statistics.median(my.values()):.1f}%，要留意一年半以后的物价。", f"US M2 is growing {last(my):.1f}% a year against a median of {statistics.median(my.values()):.1f}% since 1960. " + ("On its own that is nothing like the signal of 2021." if last(my) < 9 else "Prices a year and a half from now deserve attention.")))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "money.html", T("M2 和印钱", "Money supply")), (BASE + "inflation.html", T("通胀", "Inflation")), (BASE + "debt.html", T("政府债务", "Debt"))])
        return self.write(BASE + "money-gdp.html", T("印钱和 GDP 的关系：多印的钱变成了增长还是通胀", "Money Supply vs GDP: Growth, Inflation or Idle Cash"), T(f"用 1960 年以来的数据和 {len(sc)} 个国家的对比，看多印的钱变成了什么：实际增长、物价，还是停在账上。美国 M2 占 GDP {us1:.0f}%，中国 {self.mg('CHN'):.0f}%。", f"What new money turns into: output, prices or idle cash. US data since 1960 and {len(sc)} countries compared. M2 is {us1:.0f}% of GDP in America; broad money is {self.mg('CHN'):.0f}% in China."), H, qas, ch, alt, js)

    # ------------------------------------------------------------ rate cycles
    def dur(self, a, b):
        n = K(b[:7]) - K(a[:7])
        return self.T(f"{n} 个月" if n else "不到 1 个月", f"{n} months" if n > 1 else "1 month" if n else "under a month")

    def ratepage(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        CY, now = self.cy, self.cy[-1]
        ff = dict(S["FEDFUNDS"])
        cu, dn = [c for c in CY if c["k"] == "up"], [c for c in CY if c["k"] == "down"]
        nw = self.F["now"]
        ch["ff"] = self.lines([(T("联邦基金利率", "Federal funds rate"), "a", ff, dict(fill=1))], "1954-07", "r", 2, lo=0, num=[self.fed(), T("目标利率", "target rate"), self.day(now["b"])], sub=T("美联储的利率，每月平均", "The Fed’s rate, monthly average"))
        # what followed
        big = [c for c in CY if c["k"] == "up" and abs(c["r1"] - c["r0"]) >= 1.25 or c is now and self.up]
        P = lambda c, m: c["p"][m] if len(c["p"]) > m else None  # noqa: E731
        rec = D["px"]["rec"]

        def hit(c):
            """The first recession that began within two years and a half of the last change."""
            for a, b, _ in rec:
                if K(c["a"][:7]) <= K(a) <= K(c["b"][:7]) + 30:
                    return self.ms(K(a))
            return "—"
        z = 0 if zh else 1
        rows = [[("↑ " + T("加息", "Up") if c["k"] == "up" else "↓ " + T("降息", "Down")), f"{self.ms(K(c['a'][:7]))} – {T('现在', 'now') if c is now else self.ms(K(c['b'][:7]))}", self.dur(c["a"], c["b"]), f"{c['r0']:.2f}% → {c['r1']:.2f}%", f"{c['r1'] - c['r0']:+.2f}".replace("-", "−"), self.col(P(c, 12)) if P(c, 12) is not None else "—", hit(c) if c["k"] == "up" else "—"] for c in reversed(CY)]
        j = {}
        j["cyc"] = dict(n=36, f="+", s=[dict(n=f"{c['a'][:4]}", c=x, w=3.4 if c is now else 2, y=self.steps(c, 36)) for c, x in zip(big[-6:], self.shades(len(big[-6:])))])
        ups, dns = [c for c in cu if len(c["p"]) > 12], [c for c in dn if len(c["p"]) > 12]
        md = lambda L, m: statistics.median(c["p"][m] for c in L)  # noqa: E731
        wins = lambda L: sum(1 for c in L if c["p"][12] > 0)  # noqa: E731
        L2 = [c for c in dn if c["a"] >= "1989"]
        pal = ["#7cd6f0", "#8fb7e6", "#5fb3a8", "#ff8f6b", "#e0697a", "#c9a84e", "#f2b56b"]
        j["cut"] = dict(n=24, f="+", s=[dict(n=c["a"][:4], c=pal[i % 7], w=2.2, y=c["p"]) for i, c in enumerate(L2)])
        j["hike"] = dict(n=24, f="+", s=[dict(n=c["a"][:4], c=pal[i % 7] if c is not now else "#fff", w=3.4 if c is now else 2, y=c["p"]) for i, c in enumerate(cu)])
        good = [c for c in L2 if len(c["p"]) > 12 and not any(K(a) - 12 <= K(c["a"][:7]) <= K(b) for a, b, _ in rec)]
        bad = [c for c in L2 if len(c["p"]) > 12 and c not in good]
        ch["yc"] = self.lines([(T("10 年期减 3 个月期", "10-year minus 3-month"), "s", S["T10Y3M"], dict(fill=1, base=0))], "1982-01", "r", 2, marks=[[0, ""]], num=[f"{nw['T10Y3M'][1]:.2f}%".replace("-", "−"), T("10 年期减 3 个月期", "10-year minus 3-month"), self.day(nw["T10Y3M"][0])], sub=T("美国国债收益率之差，低于 0 叫倒挂", "Gap between Treasury yields; below zero is an inversion"))
        ch["lt"] = self.lines([(T("30 年房贷", "30-year mortgage"), "p", S["MORTGAGE30US"]), (T("10 年期国债", "10-year Treasury"), "s", S["DGS10"]), (T("2 年期国债", "2-year Treasury"), "v", S["DGS2"]), (T("美联储利率", "Fed’s rate"), "a", ff)], "1977-01", "r", 2, lo=0, rg=3700, num=[f"{nw['MORTGAGE30US'][1]:.2f}%", T("30 年房贷", "30-year mortgage"), self.day(nw["MORTGAGE30US"][0])], sub=T("每月平均", "Monthly average"))
        sep = self.C["sep"]
        sp = table([T("年底", "Year end"), *[y if y != sep["years"][0] else y for y in sep["years"]], T("长期", "Long run")], [[T(a, b), *[f"{v:.1f}%" for v in sep[k]], f"{sep['long'][i]:.1f}%"] for i, (k, a, b) in enumerate((("rate", "美联储利率", "Fed’s rate"), ("gdp", "实际 GDP 增长", "Real GDP growth"), ("un", "失业率", "Unemployment"), ("pce", "PCE 物价", "PCE inflation")))])
        inv = self.inverted()
        H = head(T("利率周期", "Rate cycles"), T(f"美联储从{self.st()}。加息压低物价，也压低经济；降息往往发生在经济已经出问题之后。", f"The Fed {self.st()}. Raising rates slows prices and the economy; cuts often come once something has already broken."), self.fed(), T(f"美联储目标利率<br>{self.day(now['b'])}起", f"the Fed’s target rate,<br>set on {self.day(now['b'])}"))
        H += f'<section class="tp">{ctl("ff", [("r99999", T("全部", "All")), ("r9200", T("25 年", "25 years")), ("r3700", T("10 年", "10 years"))])}<h2 data-s="ff">{T("七十年的利率", "Seventy years of rates")}</h2><p class="sub">{T("灰色竖条是衰退。几乎每次衰退之前都有一轮加息。", "Grey bands are recessions. Almost every one followed a run of rate rises.")}</p>' + svg("ff", T("联邦基金利率", "Federal funds rate"), False, " tall") + "</section>"
        c0 = max(cu[:-1] if self.up else cu, key=lambda c: (c["r1"] - c["r0"]) / max(1, K(c["b"][:7]) - K(c["a"][:7])))
        H += sec(T("这一轮加息和以前比", "This rise against earlier ones") if self.up else T("历次加息有多快", "How fast each rise was"), T(f"从第一次加息那个月算起，利率累计提高了多少。{c0['a'][:4]} 年那轮最快，{self.dur(c0['a'], c0['b'])}加了 {c0['r1'] - c0['r0']:.2f} 个百分点。" + (f"这一轮到现在加了 {self.moved:.2f} 个百分点。" if self.up else ""), f"Points added since the month of the first rise. The one that began in {c0['a'][:4]} was fastest: {c0['r1'] - c0['r0']:.2f} points in {self.dur(c0['a'], c0['b'])}. " + (f"This one has added {self.moved:.2f} so far." if self.up else "")), '<div class="lg" id="cyc-l"></div><svg class="ch" id="cyc"></svg>', "cyc", True)
        H += sec(T("加息之后，股市怎么走", "Stocks after the first rise"), T(f"标普 500，从首次加息那天算起。{len(ups)} 次里有 {wins(ups)} 次一年后是涨的，中位数 {pct(md(ups, 12))}。" + (f"这一次头 {len(now['p']) - 1} 个月{'涨' if now['p'][-1] > 0 else '跌'}了 {abs(now['p'][-1]):.1f}%。" if self.up and len(now["p"]) > 1 else ""), f"The S&P 500 from the day of the first rise. It was higher a year later in {wins(ups)} of {len(ups)} cases, by a median of {pct(md(ups, 12))}. " + (f"This time it is {'up' if now['p'][-1] > 0 else 'down'} {abs(now['p'][-1]):.1f}% after {len(now['p']) - 1} months." if self.up and len(now["p"]) > 1 else "")), '<div class="lg" id="hike-l"></div><svg class="ch" id="hike"></svg>', "hike")
        H += sec(T("降息之后，股市分两种", "After the first cut, stocks go one of two ways"), T(f"一年内没有碰上衰退的（{'、'.join(c['a'][:4] for c in good)} 年），一年后中位数涨 {md(good, 12):.0f}%。一年内碰上的（{'、'.join(c['a'][:4] for c in bad)} 年），中位数是 {pct(md(bad, 12), 0)}。关键不在降息，在经济有没有衰退。", f"Where no recession began within a year ({', '.join(c['a'][:4] for c in good)}), stocks were up a median {md(good, 12):.0f}% a year later. Where one did ({', '.join(c['a'][:4] for c in bad)}), the median was {pct(md(bad, 12), 0)}. The recession matters, not the cut."), '<div class="lg" id="cut-l"></div><svg class="ch" id="cut"></svg>', "cut", True)
        H += sec(T("1983 年以来的每一轮", "Every cycle since 1983"), T("“衰退”一列是加息结束后两年半内出现的第一次衰退。股市不含分红。", "The recession column shows the first one to begin within two and a half years of the last rise. Stocks exclude dividends."), table([T("方向", "Direction"), T("时间", "Period"), T("持续", "Length"), T("利率", "Rate"), T("幅度", "Change"), T("首次变动后一年，标普 500", "S&P 500, a year after the first move"), T("之后的衰退", "Recession after")], rows))
        H += sec(T("收益率曲线：利率倒挂之后", "The yield curve: after an inversion"), T(f"短期利率高过长期利率，说明市场预期以后要降息。2000、2006 和 2019 年倒挂之后都出现了衰退；2022 年 11 月到 2024 年 11 月是1982 年以来最长的一次，到现在还没有衰退。现在的利差是 {nw['T10Y3M'][1]:.2f}%，{'倒挂' if nw['T10Y3M'][1] < 0 else '没有倒挂'}。" if not inv else f"现在的利差是 {nw['T10Y3M'][1]:.2f}%。", f"When short rates exceed long ones, the market expects cuts. Recessions followed the inversions of 2000, 2006 and 2019. The one from November 2022 to November 2024 was the longest since 1982 and no recession has followed so far. The gap is now {nw['T10Y3M'][1]:.2f}%."), svg("yc", T("收益率曲线", "Yield curve")), "yc", True)
        H += f'<section>{ctl("lt", [("r99999", T("全部", "All")), ("r3700", T("10 年", "10 years")), ("r1130", T("3 年", "3 years"))], 1)}<h2 data-s="lt">{T("和你有关的利率", "The rates people pay")}</h2><p class="sub">{T(f"房贷跟着 10 年期国债走，不跟美联储走。现在 10 年期 {nw['DGS10'][1]:.2f}%，30 年房贷 {nw['MORTGAGE30US'][1]:.2f}%。", f"Mortgages follow the 10-year Treasury, not the Fed. The 10-year yields {nw['DGS10'][1]:.2f}% and a 30-year mortgage costs {nw['MORTGAGE30US'][1]:.2f}%.")}</p>' + svg("lt", T("长短期利率", "Long and short rates"), True) + "</section>"
        H += sec(T("美联储自己怎么预测", "What the Fed itself expects"), T(f"{self.day(sep['date'])}公布，18 位官员的中位数。", f"Medians of 18 officials, published {self.day(sep['date'])}.") + f' <a href="{sep["url"]}" target="_blank" rel="noopener">{T("原文", "Source")}</a>', sp, None, True)
        qas = [(T("一轮加息通常持续多久？", "How long does a run of rate rises last?"), T(f"1983 年以来的 {len(cu[:-1]) if self.up else len(cu)} 轮，最短 {min(K(c['b'][:7]) - K(c['a'][:7]) for c in cu if c is not now)} 个月，最长 {max(K(c['b'][:7]) - K(c['a'][:7]) for c in cu if c is not now)} 个月。", f"Since 1983, between {min(K(c['b'][:7]) - K(c['a'][:7]) for c in cu if c is not now)} and {max(K(c['b'][:7]) - K(c['a'][:7]) for c in cu if c is not now)} months.")),
               (T("加息对股票一定不好吗？", "Are rate rises always bad for stocks?"), T(f"不一定。{len(ups)} 次首次加息后，有 {wins(ups)} 次一年后股市是涨的。加息往往发生在经济强的时候，真正麻烦的是加过头。", f"No. Stocks were higher a year after {wins(ups)} of {len(ups)} first rises. Rates usually go up when the economy is strong; the trouble comes from going too far.")),
               (T("降息是利好吗？", "Are cuts good news?"), T("看原因。物价降下来了、经济还好，这时降息是利好（1995、1998、2024 年）。经济出问题才降息，股市往往继续跌（2001、2007 年）。", "It depends on why. Cuts because inflation is beaten and the economy is fine have been good for stocks (1995, 1998, 2024). Cuts because the economy is breaking have not (2001, 2007).")),
               (T("美联储降息，房贷会马上降吗？", "Do mortgage rates fall when the Fed cuts?"), T("不一定。房贷看的是 10 年期国债。2024 年 9 月美联储开始降息，之后几个月房贷利率反而上升。", "Not necessarily. They follow the 10-year Treasury. The Fed began cutting in September 2024 and mortgage rates rose over the following months."))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "central-banks.html", T("各国央行", "Central banks")), (BASE + "jobs.html", T("衰退信号", "Recession signals")), ("/realestate/", T("美国房价", "US housing"))] if os.path.exists(os.path.join(ROOT, "realestate", "index.html")) else [(BASE + "central-banks.html", T("各国央行", "Central banks")), (BASE + "jobs.html", T("衰退信号", "Recession signals"))])
        return self.write(BASE + "rates.html", T("利率周期：美联储加息和降息之后，股市和经济怎么走", "Fed Rate Cycles: What Follows Hikes and Cuts"), T(f"美联储利率 {self.fed()}，从{self.st()}。1954 年以来的利率，1983 年以来每一轮加息降息的时间、幅度，以及之后一年的标普 500 和衰退。", f"The Fed’s rate is {self.fed()}. Rates since 1954, every hiking and cutting cycle since 1983 with its length and size, and what stocks and the economy did next."), H, qas, ch, alt, dict(ml=j))

    def shades(self, n):
        return ["#53578a", "#8f92b8", "#1b7da3", "#5a3fb0", "#ab3a86", "#b5660c"][6 - n:]

    def steps(self, c, n):
        """Points added since the first change, by month."""
        t = self.F["target"]
        day0 = lambda d: (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()  # noqa: E731
        out, k0 = [], K(c["a"][:7])
        for m in range(n + 1):
            k = k0 + m
            if k > K(c["b"][:7]) or ym(k) > self.asof[:7]:
                break
            v = [r for d, r in t if day0(d)[:7] <= ym(k)][-1]
            out.append(round(v - c["r0"], 2))
        return out

    def inverted(self):
        return last(self.S["T10Y3M"]) < 0

    # ------------------------------------------------------------ central banks
    def banks(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        R = self.rates()
        z = 0 if zh else 1
        L = []
        for c, a in R.items():
            k = max(a)
            lk = next((x for x in range(k, min(a), -1) if x - 1 in a and abs(a[x] - a[x - 1]) > .01), None)
            L.append(dict(c=c, n=BANK[c][z], v=a[k], y=a.get(k - 12), hi=max(v for x, v in a.items() if x >= K("2021-01")), k=k, d=a[lk] - a[lk - 1] if lk else 0, lk=lk, h=a[k] - a.get(k - 6, a[k])))
        L.sort(key=lambda r: -r["v"])
        up, dn = [r for r in L if r["h"] > .01], [r for r in L if r["h"] < -.01]
        f = lambda v: f"{v:.2f}%"  # noqa: E731
        g_ = lambda r: self.fed() if r["c"] == "US" else f(r["v"])  # noqa: E731
        rows = [[r["n"], f"<b>{g_(r)}</b>", f(r["y"]) if r["y"] is not None else "—", f"{r['v'] - r['y']:+.2f}".replace("-", "−") if r["y"] is not None and abs(r["v"] - r["y"]) > .001 else T("不变", "no change"), f(r["hi"]), (("↑ " if r["d"] > 0 else "↓ ") + self.ms(r["lk"])) if r["lk"] else "—"] for r in L]
        mx = max(r["v"] for r in L)
        cl = lambda r: "a" if r["h"] > .01 else "s" if r["h"] < -.01 else "g"  # noqa: E731
        ch["now"] = dict(t="rows", sub=T("各国央行利率。橙色近半年加息，蓝色降息，灰色不变。土耳其、俄罗斯、巴西高于 10%，未列出" if sum(r["v"] >= 7.5 for r in L) == 3 else "各国央行利率。橙色近半年加息，蓝色降息，灰色不变", "Policy rates below 7.5%. Amber raised in the past six months, blue cut, grey unchanged"), r=[dict(n=r["n"], s="", v=max(.01, r["v"] / 7.5), t=self.fed() if r["c"] == "US" else f(r["v"]), c=cl(r)) for r in L if r["v"] < 7.5][:16], o=dict(val=90, lab=150))
        lim = max(r["v"] for r in L if r["v"] < 15)
        big = [("US", "a"), ("XM", "v"), ("JP", "s"), ("GB", "p"), ("CN", "g")]
        ch["big"] = self.lines([(BANK[c][z], x, R[c]) for c, x in big], "1996-01", "r", 2, rg=9200, num=[f"{len(up)} : {len(dn)}", T("加息和降息的央行数", "raising against cutting"), T(f"{len(L)} 家，近半年", f"of {len(L)}, past six months")], sub=T("央行政策利率，美国取区间中点", "Policy rates; the middle of the range for the US"))
        # how many are raising and cutting, month by month
        ks = range(K("2000-01"), K(self.asof[:7]) + 1)
        g = lambda a, k: a.get(k, a[max(a)] if k > max(a) else None)  # noqa: E731
        u, w = {}, {}
        for k in ks:
            dv = [g(a, k) - g(a, k - 6) for a in R.values() if g(a, k) is not None and g(a, k - 6) is not None]
            u[k], w[k] = sum(1 for x in dv if x > .01) / len(dv) * 100, sum(1 for x in dv if x < -.01) / len(dv) * 100
        ch["net"] = self.lines([(T("近半年加过息", "Raised in the past six months"), "a", u), (T("近半年降过息", "Cut in the past six months"), "s", w)], "2000-01", "p", 0, lo=0, hi=100, num=[f"{last(u):.0f}%", T("近半年加过息", "raised in six months"), self.ms(max(u))], sub=T(f"{len(R)} 家央行里的占比", f"Share of {len(R)} central banks"))
        pu = max((v, k) for k, v in u.items())
        gap = {k: R["US"][k] - R["JP"][k] for k in R["US"] if k in R["JP"]}
        ch["gap"] = self.lines([(T("美日利差", "US minus Japan"), "a", gap, dict(fill=1))], "1996-01", "r", 2, lo=0, num=[f"{last(gap):.2f}%", T("美日利差", "US minus Japan"), self.ms(max(gap))], sub=T("两国央行利率之差", "Difference between the two policy rates"))
        ch["jpy"] = self.lines([(T("1 美元兑日元", "Yen per dollar"), "s", S["EXJPUS"], dict(fill=1))], "1996-01", "n", 1, num=[f"{last(S['EXJPUS']):.0f}", T("日元兑 1 美元", "yen per dollar"), self.ms(max(S["EXJPUS"]))], sub=T("每月平均", "Monthly average"))
        rx = [(T("美元", "Dollar"), "a", S["RBUSBIS"]), (T("人民币", "Yuan"), "p", S["RBCNBIS"]), (T("日元", "Yen"), "s", S["RBJPBIS"])]
        ch["reer"] = self.lines(rx, "1994-01", "n", 1, num=[f"{last(S['RBJPBIS']):.0f}", T("日元", "Yen"), T("2020 年 = 100", "2020 = 100")], sub=T("实际有效汇率：对一篮子货币，扣掉物价差异，2020 年 = 100", "Real effective exchange rate: against many currencies, adjusted for prices, 2020 = 100"))
        jl = min((v, k) for k, v in S["RBJPBIS"].items())
        # balance sheets against GDP
        G = D["wb"]["gdp"]
        H = head(T("各国央行", "Central banks"), T(f"{len(L)} 家央行里，近半年 {len(up)} 家加过息，{len(dn)} 家降过息。" + (f"加息的有{'、'.join(r['n'] for r in up[-8:])}{'等' if len(up) > 8 else ''}。" if up else ""), f"Of {len(L)} central banks, {len(up)} raised rates in the past six months and {len(dn)} cut them. " + (f"Raising: {', '.join(r['n'] for r in up[-8:])}{' and others' if len(up) > 8 else ''}." if up else "")), f"{len(up)} : {len(dn)}", T("加息和降息的央行数<br>近半年", "raising against cutting,<br>past six months"))
        H += f'<section class="tp">{ctl("big", [("r99999", T("全部", "All")), ("r9200", T("25 年", "25 years")), ("r2560", T("7 年", "7 years"))], 1)}<h2 data-s="big">{T("五大央行的利率", "Five large central banks")}</h2><p class="sub">{ch["big"]["sub"]}</p>' + svg("big", T("五大央行利率", "Policy rates"), True, " tall") + "</section>"
        H += sec(T("现在谁高谁低", "Who is high, who is low"), T("橙色是近半年加过息的，蓝色是降过息的，灰色没有变。土耳其太高，条形没有按比例画。", "Amber banks raised rates in the past six months, blue ones cut them, grey ones did not move. Turkey’s bar is cut short."), bars([(r["n"], "", min(1, r["v"] / lim), g_(r), cl(r)) for r in L]), "now", True)
        H += sec(T("加息和降息会扎堆", "Rises and cuts come in waves"), T(f"各国央行往往同方向行动，因为物价和贸易连在一起。{self.mo(pu[1])}最集中，{pu[0]:.0f}% 的央行在半年内加过息。", f"Central banks tend to move together because prices and trade are linked. The peak was {self.mo(pu[1])}, when {pu[0]:.0f}% had raised rates within six months."), svg("net", T("加息和降息的央行占比", "Share raising and cutting"), True), "net")
        H += self.two((f'<span data-s="gap">{T("美日利差", "US rates minus Japan’s")}</span>', f'<p>{T("借低息的日元，买高息的美元资产，赚的就是这个差。利差缩小时这种交易会反过来，2024 年 8 月全球股市急跌就是一次。日本 2001 到 2006 年、2013 到 2016 年没有设利率目标，按接近 0 计算。", "Traders borrow cheap yen to buy higher-yielding dollar assets and earn this gap. When it narrows they reverse, as in the sudden fall in world stocks of August 2024. Japan set no target rate in 2001–06 and 2013–16; it is counted as near zero.")}</p>' + svg("gap", T("美日利差", "Rate gap"))),
                      (f'<span data-s="jpy">{T("美元兑日元", "Yen per dollar")}</span>', f'<p>{T(f"利差大的时候，日元通常走弱。现在 1 美元约换 {last(S["EXJPUS"]):.0f} 日元。", f"A wide gap usually means a weak yen. A dollar now buys about {last(S['EXJPUS']):.0f} yen.")}</p>' + svg("jpy", T("美元兑日元", "Yen per dollar"))))
        H += sec(T("哪种货币贵，哪种便宜", "Which currency is dear, which is cheap"), T(f"实际有效汇率把各国物价差异也算进去。日元是 {last(S['RBJPBIS']):.0f}，" + ("是 1994 年有数据以来最低附近" if last(S["RBJPBIS"]) < jl[0] * 1.05 else f"最低是 {self.mo(jl[1])}的 {jl[0]:.0f}") + f"；人民币 {last(S['RBCNBIS']):.0f}，美元 {last(S['RBUSBIS']):.0f}。", f"The real effective rate also allows for differences in prices. The yen is at {last(S['RBJPBIS']):.0f}, " + ("close to its lowest since the series began in 1994" if last(S["RBJPBIS"]) < jl[0] * 1.05 else f"against a low of {jl[0]:.0f} in {self.mo(jl[1])}") + f"; the yuan is at {last(S['RBCNBIS']):.0f} and the dollar at {last(S['RBUSBIS']):.0f}."), svg("reer", T("实际有效汇率", "Real effective exchange rates"), True), "reer")
        ks2 = sorted({r["k"] for r in L})
        H += sec(T("全部央行", "Every central bank"), T(f"数据到 {self.ms(ks2[-1])}" + "".join(f"，{r['n']}到 {self.ms(r['k'])}" for r in L if r["k"] < ks2[-1]) + "。", f"Data to {self.ms(ks2[-1])}" + "".join(f"; {r['n']} to {self.ms(r['k'])}" for r in L if r["k"] < ks2[-1]) + "."), table([T("国家或地区", "Economy"), T("现在", "Now"), T("一年前", "A year ago"), T("一年变化", "Change"), T("2021 年以来最高", "High since 2021"), T("最近一次变动", "Last move")], rows), None, True)
        jp = R["JP"]
        qas = [(T("哪些国家在加息？", "Which countries are raising rates?"), T(f"近半年加过息的有：{'、'.join(r['n'] for r in up) or '没有'}。降过息的有：{'、'.join(r['n'] for r in dn) or '没有'}。", f"Raised in the past six months: {', '.join(r['n'] for r in up) or 'none'}. Cut: {', '.join(r['n'] for r in dn) or 'none'}.")),
               (T("日本的利率现在是多少？", "What is Japan’s policy rate?"), T(f"{last(jp):.2f}%。日本从 2024 年 3 月结束负利率，之后逐步加息。", f"{last(jp):.2f}%. Japan ended negative rates in March 2024 and has raised them step by step since.")),
               (T("为什么中国的利率比美国低？", "Why are China’s rates lower than America’s?"), T(f"中国的物价涨幅只有 {last(self.N['cpi']):.1f}%，内需偏弱，央行需要低利率来支持经济；美国的物价涨幅是 {last(self.cpi):.1f}%，要靠高利率压下去。", f"China’s inflation is only {last(self.N['cpi']):.1f}% and demand at home is weak, so it wants cheap credit. America’s inflation is {last(self.cpi):.1f}% and needs high rates to bring it down.")),
               (T("利率和汇率有什么关系？", "How do rates move currencies?"), T("利率高的货币更吸引资金，通常走强；但物价涨得快也会削弱它。所以要看扣掉物价之后的利率。", "Higher rates attract money and usually strengthen a currency, but high inflation weakens it. What counts is the rate after inflation."))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "rates.html", T("利率周期", "Rate cycles")), (BASE + "china.html", T("中国宏观", "China")), ("/returns/", T("大类资产排行", "Asset returns"))])
        return self.write(BASE + "central-banks.html", T(f"{len(L)} 国央行利率：谁在加息，谁在降息", f"Policy Rates of {len(L)} Central Banks: Who Is Raising"), T(f"美国 {self.fed()}，欧元区 {last(R['XM']):.2f}%，日本 {last(jp):.2f}%，中国 {last(R['CN']):.2f}%。{len(L)} 家央行的利率、一年变化、最近一次变动，美日利差和汇率。", f"US {self.fed()}, euro area {last(R['XM']):.2f}%, Japan {last(jp):.2f}%, China {last(R['CN']):.2f}%. Rates of {len(L)} central banks, the last move of each, the US–Japan gap and currencies."), H, qas, ch, alt)

    # ------------------------------------------------------------ inflation
    def inflation(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        n, c, co, pc = S["CPIAUCNS"], self.cpi, yoy(S["CPILFESL"]), yoy(S["PCEPI"])
        ly = yoy(n)
        k = max(c)
        ch["long"] = self.lines([(T("物价同比", "Inflation"), "p", ly, dict(fill=1, base=0))], "1914-01", "p", 1, marks=[[0, ""]], num=[f"{c[k]:.1f}%", T("CPI 同比", "consumer prices"), self.mo(k)], sub=T("美国消费者价格，同比", "US consumer prices, on the year"))
        ch["now"] = self.lines([(T("CPI", "CPI"), "p", c), (T("核心 CPI", "Core CPI"), "v", co), (T("核心 PCE", "Core PCE"), "s", self.core)], "2016-01", "p", 1, marks=[[2, T("美联储目标 2%", "the Fed’s 2% goal")]], num=[f"{last(self.core):.1f}%", T("核心 PCE", "core PCE"), self.mo(max(self.core))], sub=T("同比。核心不含食品和能源", "On the year. Core leaves out food and energy"))
        since = K("2000-01")
        L = []
        for i, a, b in ITEMS:
            s = S[i]
            k0 = max(x for x in s if x <= since)
            L.append((T(a, b), last(s) / s[k0] * 100 - 100, last(yoy(s))))
        al = last(n) / n[since] * 100 - 100
        L.sort(key=lambda r: -r[1])
        mx = max(abs(r[1]) for r in L)
        ch["items"] = dict(t="rows", sub=T("2000 年 1 月以来涨了多少", "Change since January 2000"), r=[dict(n=a, s="", v=max(.01, abs(b) / mx), t=pct(b, 0), c="a" if b > al else "s") for a, b, _ in L], o=dict(val=90, lab=150))
        be = self.F["now"]["T10YIE"]
        ch["be"] = self.lines([(T("市场预期的通胀", "Inflation the market expects"), "s", S["T10YIE"], dict(fill=1))], "2003-01", "r", 2, num=[f"{be[1]:.2f}%", T("未来 10 年平均", "a year for ten years"), self.day(be[0])], sub=T("10 年期国债和通胀保值国债的收益率之差", "Yield of 10-year Treasuries minus inflation-protected ones"))
        yrs = {}
        for x, v in n.items():
            yrs.setdefault(x // 12, []).append(v)
        ann = [round(statistics.mean(yrs[y]), 3) for y in sorted(yrs)]
        ann[-1] = last(n)
        js = dict(cpi=dict(y=min(yrs), v=ann))
        waves = [(T("1917 到 1920 年", "1917 to 1920"), "1916-06", "1921-06", T("一战后需求爆发", "Demand after the First World War")), (T("1946 到 1948 年", "1946 to 1948"), "1945-06", "1949-01", T("二战后取消价格管制", "Price controls lifted after the Second World War")), (T("1973 到 1975 年", "1973 to 1975"), "1972-06", "1976-06", T("第一次石油危机", "The first oil shock")), (T("1978 到 1982 年", "1978 to 1982"), "1977-01", "1983-06", T("第二次石油危机，美联储把利率加到 19%", "The second oil shock; the Fed took rates to 19%")), (T("2021 到 2023 年", "2021 to 2023"), "2020-06", "2024-01", T("发钱加上供应中断", "Stimulus checks and broken supply chains"))]
        wr = []
        for a, b, e, t in waves:
            v, m = max((ly[x], x) for x in ly if K(b) <= x <= K(e))
            o = sum(1 for x in ly if K(b) <= x <= K(e) and ly[x] > 5)
            wr.append([a, f"<b>{v:.1f}%</b>", self.ms(m), T(f"{o} 个月", f"{o} months"), f'<span class="wt">{t}</span>'])
        r3 = [x for x in range(k - 6, k + 1) if x in c]
        dirn = c[k] - c.get(k - 6, c[r3[0]])
        H = head(T("通胀", "Inflation"), T(f"美国物价比一年前涨了 {c[k]:.1f}%，{'比半年前快' if dirn > .2 else '比半年前慢' if dirn < -.2 else '和半年前差不多'}。去掉食品和能源的核心 PCE 是 {last(self.core):.1f}%，比 2% 的目标高 {last(self.core) - 2:.1f} 个百分点。", f"US consumer prices are {c[k]:.1f}% higher than a year ago, {'rising faster than' if dirn > .2 else 'rising more slowly than' if dirn < -.2 else 'about the same pace as'} six months ago. Core PCE, without food and energy, is {last(self.core):.1f}%, {last(self.core) - 2:.1f} points above the goal."), f"{c[k]:.1f}%", T(f"美国 CPI 同比<br>{self.mo(k)}", f"US consumer prices,<br>{self.mo(k)}"))
        H += f'<section class="tp">{ctl("long", [("r99999", T("1914 年起", "Since 1914")), ("r16900", T("1980 年起", "Since 1980"))])}<h2 data-s="long">{T("一百多年的物价", "A century of prices")}</h2><p class="sub">{T("灰色竖条是 1948 年以来的衰退。", "Grey bands are recessions since 1948.")}</p>' + svg("long", T("美国通胀", "US inflation"), False, " tall") + "</section>"
        H += (f'<section class="light"><h2 data-s="buy">{T("以前的钱，现在值多少", "What old money is worth now")}</h2><p class="sub">{T("按美国消费者价格换算。", "Converted with US consumer prices.")}</p><div class="cv"><div class="cvi"><label>{T("金额（美元）", "Amount in dollars")}<input id="ia" type="number" inputmode="decimal" min="1" value="100"></label><label>{T("年份", "Year")}<input id="iy" type="number" min="1913" max="{max(yrs) - 1}" value="1990"></label></div><div><div class="res"><div><small id="il"></small><b class="n" id="iv"></b></div><p id="ip"></p></div><div class="yb ib" id="ib"></div></div></div></section>')
        H += sec(T("现在卡在哪里", "Where it stands"), T("美联储看的是核心 PCE。核心指标变化慢，更能说明物价的趋势。", "The Fed follows core PCE. Core measures move slowly and show the trend better."), svg("now", T("三个通胀指标", "Three measures of inflation"), True), "now")
        H += sec(T("什么涨得多，什么几乎没涨", "What rose most, what hardly rose"), T(f"2000 年以来，整体物价涨了 {al:.0f}%。橙色涨得比平均多，大多是要靠人提供的服务；蓝色涨得少，大多是可以进口、可以批量生产的东西。", f"Prices overall have risen {al:.0f}% since 2000. Amber items rose more, mostly services that depend on people. Blue ones rose less, mostly goods that can be imported or mass-produced."), bars([(a, "", max(.004, abs(b) / mx), pct(b, 0), "a" if b > al else "s", pct(y, 1)) for a, b, y in L], ["", "", T("2000 年以来", "Since 2000"), T("近一年", "Past year")]), "items", True)
        H += sec(T("五次大通胀", "Five great inflations"), "", table([T("时间", "Period"), T("最高涨幅", "Peak"), T("最高的月份", "Month"), T("超过 5% 的时间", "Time above 5%"), T("原因", "Cause")], wr))
        H += sec(T("市场怎么看以后的物价", "What the market expects"), T(f"投资者现在预计未来 10 年平均每年涨 {be[1]:.2f}%。{'这个数还在 2% 到 2.5% 之间，说明市场相信美联储能把物价压回去。' if 2 <= be[1] <= 2.5 else ''}", f"Investors expect {be[1]:.2f}% a year on average for the next ten years. {'That is still between 2% and 2.5%: they believe the Fed will bring inflation back down.' if 2 <= be[1] <= 2.5 else ''}"), svg("be", T("市场预期通胀", "Expected inflation")), "be", True)
        dbl = lambda r: 72 / r  # noqa: E731
        qas = [(T("CPI 和 PCE 有什么区别？", "What is the difference between CPI and PCE?"), T("CPI 按一般家庭的购物篮子算，房租占的比例大；PCE 覆盖更广，也会随消费习惯变化。美联储的 2% 目标用的是 PCE。", "CPI prices a typical household’s basket and gives housing a large weight. PCE is broader and adjusts as people switch products. The Fed’s 2% goal uses PCE.")),
               (T("为什么美联储要 2% 而不是 0？", "Why does the Fed aim for 2% rather than zero?"), T("物价一直不涨或者下跌，大家会推迟消费，企业收入下降，债务负担反而变重。留 2% 的空间，也让央行在衰退时有降息的余地。", "If prices never rise or fall, people delay spending, firms earn less and debts weigh more. Two percent also leaves room to cut rates in a recession.")),
               (T("通胀 3% 意味着什么？", "What does 3% inflation do?"), T(f"大约 {dbl(3):.0f} 年物价翻一倍，同样的钱只能买到一半的东西。", f"Prices double in about {dbl(3):.0f} years, so the same money buys half as much.")),
               (T("什么资产能抗通胀？", "Which assets hold up against inflation?"), T(f"1971 年以来，经济增长慢而物价涨得快的时期，黄金平均每年涨 {self.ret['sh'][2]:.0f}%，美股 {self.ret['sh'][0]:.0f}%。详见“宏观和资产”。", f"Since 1971, when growth was slow and inflation high, gold returned {self.ret['sh'][2]:.0f}% a year and US stocks {self.ret['sh'][0]:.0f}%. See the page on assets."))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "assets.html", T("宏观和资产", "Macro and assets")), (BASE + "money-gdp.html", T("印钱和 GDP", "Money and GDP")), ("/industry/commodities/", T("大宗商品", "Commodities"))])
        return self.write(BASE + "inflation.html", T("通胀：美国 CPI、核心 PCE 和一百年的物价", "Inflation: US CPI, Core PCE and a Century of Prices"), T(f"美国 CPI 同比 {c[k]:.1f}%，核心 PCE {last(self.core):.1f}%。1914 年以来的通胀，以前的钱现在值多少的换算工具，学费、房租、汽车各涨了多少。", f"US consumer prices are up {c[k]:.1f}% on the year and core PCE {last(self.core):.1f}%. Inflation since 1914, a calculator for old money, and which prices rose most since 2000."), H, qas, ch, alt, js)

    # ------------------------------------------------------------ GDP
    def gdp(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        W, (y0, y1), LD = D["wb"]["gdp"], D["wb"]["years"], D["wb"]["last"]
        z = 0 if zh else 1
        cs = [c for c in W if c not in ("WLD", "EMU")]
        # only those that were ever in the top ten
        yrs = list(range(y0, y1 + 1))
        keep = set()
        for i in range(len(yrs)):
            keep |= set(sorted((c for c in cs if W[c][i]), key=lambda c: -W[c][i])[:10])
        cs = sorted(keep, key=lambda c: -(W[c][-1] or 0))
        mx = W["USA"][-1]
        row = "".join(f'<div class="rr" data-k="{c}" style="--i:{min(i, 10)}"{" class=off" if i > 9 else ""}><span>{LAND[c][z]}</span><i style="width:{(W[c][-1] or 0) / mx * 100:.1f}%;background:{LAND[c][2]}"></i><b>{self.tr(W[c][-1] or 0)}</b></div>' for i, c in enumerate(cs))
        cu = [round(a / b * 100, 1) if a and b else None for a, b in zip(W["CHN"], W["USA"])]
        jpus = [round(a / b * 100, 1) if a and b else None for a, b in zip(W["JPN"], W["USA"])]
        pk = max((v, y) for v, y in zip(cu, yrs) if v)
        pj = max((v, y) for v, y in zip(jpus, yrs) if v)
        ch["cu"] = dict(t="line", f="p", yr=1, lo=0, x=[f"{y}-01-01" for y in yrs], s=[dict(n=T("中国", "China"), c="p", y=cu, fill=1), dict(n=T("日本", "Japan"), c="s", y=jpus)], num=[f"{cu[-1]:.0f}%", T("中国相当于美国", "China against America"), str(y1)], sub=T("GDP 相当于美国的百分比，按美元现价", "GDP as a share of America’s, in current dollars"))
        g = self.gy
        ch["us"] = self.lines([(T("实际 GDP 同比", "Real GDP, on the year"), "a", g, dict(fill=1, base=0))], "1960-01", "p", 1, marks=[[0, ""]], num=[f"{last(g):.1f}%", T("实际 GDP 同比", "real GDP growth"), self.qn(max(g))], sub=T("美国，扣掉物价，同比", "United States, after inflation, on the year"))
        dec = []
        r = S["GDPC1"]
        for a, b in ((1950, 1960), (1960, 1970), (1970, 1980), (1980, 1990), (1990, 2000), (2000, 2010), (2010, 2020), (2020, None)):
            e = b * 12 if b else max(r)
            dec.append((T(f"{a} 年代" if b else f"{a} 年以来", f"{a}s" if b else f"Since {a}"), ((r[e] / r[a * 12]) ** (12 / (e - a * 12)) - 1) * 100))
        ch["dec"] = dict(t="cols", f="p", l=[a for a, _ in dec], s=[dict(n=T("每年平均", "Average a year"), c="a", y=[round(b, 1) for _, b in dec])], lab=30, sub=T("美国实际 GDP，每年平均增长", "US real GDP, average growth a year"), num=[f"{dec[-1][1]:.1f}%", T("每年平均", "a year"), dec[-1][0]])
        top = [c for c in sorted((c for c in LD if c not in ("WLD", "EMU") and LD[c]["gdp"]), key=lambda c: -LD[c]["gdp"][1])][:20]
        nm = lambda c: LAND[c][z] if c in LAND else D["wb"]["name"][c]  # noqa: E731
        w = W["WLD"][-1]
        rk = {c: i + 1 for i, c in enumerate(sorted((c for c in LD if c not in ("WLD", "EMU") and LD[c]["ppp"]), key=lambda c: -LD[c]["ppp"][1]))}
        rows = [[f"{i + 1}. {nm(c)}", f"<b>{self.tr(LD[c]['gdp'][1] / 1e9, 2)}</b>", f"{LD[c]['gdp'][1] / 1e9 / w * 100:.1f}%", self.col(LD[c]["g"][1], 1) if LD[c]["g"] else "—", f"${LD[c]['pc'][1]:,.0f}" if LD[c]["pc"] else "—", T(f"第 {rk[c]}", f"#{rk[c]}") if c in rk else "—"] for i, c in enumerate(top)]
        pc = D["wb"]["pc"]
        py = [y for y in yrs if str(y) in pc["CHN"] and str(y) in pc["USA"]]
        cols = {"USA": "a", "CHN": "p", "JPN": "s", "KOR": "v", "IND": "g"}
        ch["pc"] = dict(t="line", f="d0", log=1, yr=1, x=[f"{y}-01-01" for y in py], s=[dict(n=LAND[c][z], c=cols[c], y=[pc[c].get(str(y)) for y in py]) for c in cols], num=[f"${pc['CHN'][str(py[-1])]:,.0f}", T("中国人均 GDP", "China, per person"), T(f"{py[-1]} 年，美国 ${pc['USA'][str(py[-1])]:,.0f}", f"{py[-1]}; US ${pc['USA'][str(py[-1])]:,.0f}")], sub=T("人均 GDP，美元现价，对数坐标", "GDP per person, current dollars, log scale"))
        pppc, pppu = LD["CHN"]["ppp"][1], LD["USA"]["ppp"][1]
        H = head(T("GDP 和增长", "GDP and growth"), T(f"{y1} 年全球 GDP {self.tr(w)}。美国占 {W['USA'][-1] / w * 100:.0f}%，中国占 {W['CHN'][-1] / w * 100:.0f}%。", f"World GDP was {self.tr(w)} in {y1}. America made {W['USA'][-1] / w * 100:.0f}% of it and China {W['CHN'][-1] / w * 100:.0f}%."), f"{last(g):.1f}%", T(f"美国实际 GDP 同比<br>{self.qn(max(g))}", f"US real GDP growth,<br>{self.qn(max(g))}"))
        H += (f'<section class="tp rc"><h2 data-s="race">{T("GDP 前十名，1960 年到现在", "The ten largest economies since 1960")}</h2><p class="sub">{T("按当年美元计算，受汇率影响很大。", "In dollars of each year, so exchange rates matter a lot.")}</p>'
              f'<div class="rct"><button type="button" id="rp" aria-label="{T("播放", "Play")}"></button><input class="rg" type="range" id="rr" min="0" max="{len(yrs) - 1}" step="0.01" value="{len(yrs) - 1}" aria-label="{T("年份", "Year")}"><b class="n" id="rq">{y1}</b><span id="rt"></span></div><div class="rcb" id="race" style="--n:10">{row}</div></section>')
        H += sec(T("中国追上美国了吗", "Has China caught up with America?"), T(f"按美元算，{pk[1]} 年最高到过美国的 {pk[0]:.0f}%，{y1} 年是 {cu[-1]:.0f}%。日本在 {pj[1]} 年到过 {pj[0]:.0f}%，后来降到 {jpus[-1]:.0f}%。按实际购买力算，中国 {LD['CHN']['ppp'][0]} 年已经是美国的 {pppc / pppu * 100:.0f}%。", f"In dollars it peaked at {pk[0]:.0f}% of America’s GDP in {pk[1]} and was {cu[-1]:.0f}% in {y1}. Japan reached {pj[0]:.0f}% in {pj[1]} and has fallen to {jpus[-1]:.0f}%. By purchasing power China’s economy was already {pppc / pppu * 100:.0f}% of America’s in {LD['CHN']['ppp'][0]}."), svg("cu", T("中国和日本相当于美国", "China and Japan against America"), True), "cu", True)
        H += sec(T("美国每年长多快", "How fast America grows"), T(f"灰色竖条是衰退。1960 年以来的中位数是 {statistics.median(v for k, v in g.items() if k >= K('1960-01')):.1f}%，现在 {last(g):.1f}%。", f"Grey bands are recessions. The median since 1960 is {statistics.median(v for k, v in g.items() if k >= K('1960-01')):.1f}%; it is {last(g):.1f}% now."), svg("us", T("美国实际 GDP 增长", "US real GDP growth")), "us")
        H += self.two((f'<span data-s="dec">{T("增长在变慢", "Growth has slowed")}</span>', f'<p>{T("劳动力增加得慢了，经济体量也大了。", "The workforce grows more slowly and the economy is larger.")}</p>' + svg("dec", T("每个年代的增长", "Growth by decade"))),
                      (f'<span data-s="pc">{T("人均 GDP", "GDP per person")}</span>', f'<p>{T(f"美国人均是中国的 {pc['USA'][str(py[-1])] / pc['CHN'][str(py[-1])]:.1f} 倍。", f"America’s is {pc['USA'][str(py[-1])] / pc['CHN'][str(py[-1])]:.1f} times China’s.")}</p>' + svg("pc", T("人均 GDP", "GDP per person"), True)))
        H += sec(T("前二十大经济体", "The twenty largest economies"), T(f"{y1} 年或最近一年。", f"{y1} or the latest year available."), table([T("国家", "Country"), "GDP", T("占全球", "Of the world"), T("实际增长", "Real growth"), T("人均", "Per person"), T("按购买力排名", "Rank by purchasing power")], rows))
        qas = [(T("名义 GDP 和实际 GDP 有什么区别？", "What is the difference between nominal and real GDP?"), T("名义 GDP 按当年价格算，物价涨了它也会涨。实际 GDP 把物价因素去掉，看的是真正多生产了多少。说“增长几个百分点”一般指实际 GDP。", "Nominal GDP uses each year’s prices, so inflation raises it. Real GDP strips that out and shows how much more was produced. Growth rates usually refer to real GDP.")),
               (T("中国 GDP 什么时候超过美国？", "When will China’s GDP pass America’s?"), T(f"没有确定答案。按购买力算早已超过；按美元算，{pk[1]} 年以后差距反而拉大，因为美国物价涨得快、美元强，而中国物价几乎不涨。", f"Nobody can say. By purchasing power it already has. In dollars the gap has widened since {pk[1]}, because US prices rose fast and the dollar was strong while Chinese prices barely moved.")),
               (T("GDP 增长，股市就会涨吗？", "Does GDP growth lift stocks?"), T("关系没有想象的紧。股市看的是企业利润和估值，而且会提前反应。经济最差的时候，股市往往已经开始回升。", "Less than one would think. Stocks follow profits and valuations, and they move early: the market often turns up while the economy is still at its worst.")),
               (T("怎样算经济衰退？", "What counts as a recession?"), T("常见的说法是 GDP 连续两个季度下降。美国官方由国家经济研究局根据就业、收入、生产等一起判断。", "A common rule is two quarters of falling GDP. In America the National Bureau of Economic Research decides, looking at jobs, income and output together."))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "jobs.html", T("就业和衰退", "Jobs and recessions")), (BASE + "china.html", T("中国宏观", "China")), ("/returns/", T("大类资产排行", "Asset returns"))])
        js = dict(race=dict(y=yrs, k=cs, n=[LAND[c][z] for c in cs], c=[LAND[c][2] for c in cs], v=[W[c] for c in cs], w=W["WLD"]))
        return self.write(BASE + "gdp.html", T("GDP 排名和增长：1960 年到现在，中美差距有多大", "GDP Ranking and Growth Since 1960: China vs the US"), T(f"{y1} 年美国 GDP {self.tr(W['USA'][-1])}，中国 {self.tr(W['CHN'][-1])}，相当于美国的 {cu[-1]:.0f}%。1960 年以来前十名的变化，人均 GDP，美国每个年代的增长。", f"US GDP was {self.tr(W['USA'][-1])} in {y1} and China’s {self.tr(W['CHN'][-1])}, {cu[-1]:.0f}% of it. The top ten since 1960, GDP per person, and US growth by decade."), H, qas, ch, alt, js)

    # ------------------------------------------------------------ debt
    def debt(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        dg, tot, it, rv, gd = S["GFDEGDQ188S"], S["GFDEBTN"], S["A091RC1Q027SBEA"], S["FGRECPT"], S["GDP"]
        z = 0 if zh else 1
        X = D["tsy"]
        dd = X["debt"]
        ch["dg"] = self.lines([(T("联邦债务占 GDP", "Federal debt against GDP"), "a", dg, dict(fill=1))], "1966-01", "p", 1, lo=0, num=[f"{last(dg):.0f}%", T("占 GDP", "of GDP"), self.qn(max(dg))], sub=T("美国联邦债务占 GDP 的比例", "US federal debt as a share of GDP"))
        ir = {k: it[k] / rv[k] * 100 for k in it if k in rv}
        ch["ir"] = self.lines([(T("利息占收入", "Interest against revenue"), "p", ir, dict(fill=1))], "1960-01", "p", 1, lo=0, num=[f"{last(ir):.1f}%", T("联邦收入拿去付利息", "of revenue goes to interest"), self.qn(max(ir))], sub=T("联邦政府利息支出占收入的比例", "Federal interest payments as a share of revenue"))
        pk = max((v, k) for k, v in ir.items())
        ar = M(X["rate"])
        ch["ar"] = self.lines([(T("国债平均利率", "Average rate on the debt"), "v", ar), (T("新发 10 年期", "New 10-year"), "s", {k: v for k, v in S["DGS10"].items() if k >= K("2001-01")})], "2001-01", "r", 2, lo=0, num=[f"{last(ar):.2f}%", T("全部国债的平均利率", "average on all the debt"), self.ms(max(ar))], sub=T("每月", "Monthly"))
        df = {k: v for k, v in S["FYFSGDA188S"].items()}
        ys = [k // 12 for k in df if k // 12 >= 1960]
        ch["df"] = dict(t="cols", f="p", neg=1, l=[str(y) for y in ys], s=[dict(n=T("财政余额占 GDP", "Balance against GDP"), c="p", y=[round(df[y * 12], 1) for y in ys])], num=[f"{df[ys[-1] * 12]:.1f}%".replace("-", "−"), T("占 GDP", "of GDP"), T(f"{ys[-1]} 财年", f"fiscal {ys[-1]}")], sub=T("联邦财政余额占 GDP，负数是赤字", "Federal balance as a share of GDP; negative is a deficit"))
        # who holds it
        fb, ff = S["FDHBFRBN"], S["FDHBFIN"]
        k = min(max(fb), max(ff), max(tot))
        t0 = tot[k] / 1000
        own = [(T("国外投资者", "Foreign investors"), ff[k], "s"), (T("美联储", "The Fed"), fb[k], "v")]
        own.append((T("美国国内：基金、银行、家庭和政府账户", "At home: funds, banks, households and government accounts"), t0 - ff[k] - fb[k], "a"))
        own.sort(key=lambda r: -r[1])
        ch["own"] = dict(t="rows", sub=T(f"{self.qn(k)}，占全部国债的比例", f"Share of all federal debt, {self.qn(k)}"), r=[dict(n=n, s="", v=v / own[0][1], t=f"{v / t0 * 100:.0f}%", c=c) for n, v, c in own], o=dict(val=70, lab=300))
        fs = {q: ff[q] / tot[q] * 1e5 for q in ff if q in tot}
        ch["fs"] = self.lines([(T("国外投资者占比", "Foreign share"), "s", fs, dict(fill=1))], "1970-01", "p", 1, lo=0, num=[f"{last(fs):.0f}%", T("国外投资者占全部国债", "of the debt is held abroad"), self.qn(max(fs))], sub=T("国外投资者持有的国债占全部国债的比例", "Share of all federal debt held by foreigners"))
        hold = [h for h in X["hold"] if h[0] in HOLD][:12]
        hm = hold[0][1]
        cn = next(h for h in X["hold"] if h[0].startswith("China"))
        hn = lambda h: HOLD[h[0]] if zh else h[0].replace("China, Mainland", "China, mainland").replace("Korea, South", "South Korea")  # noqa: E731
        ch["hold"] = dict(t="rows", sub=T(f"持有的美国国债，{self.day(X['m'][0])}", f"US government debt held, {self.day(X['m'][0])}"), r=[dict(n=hn(h), s="", v=h[1] / hm, t=T(f"{h[1] * 10:,.0f} 亿", f"${h[1]:,.0f}B"), c="p" if h is cn else "s") for h in hold], o=dict(val=90, lab=170))
        B = [(hn(h), "", h[1] / hm, T(f"{h[1] * 10:,.0f} 亿", f"${h[1]:,.0f}B"), "p" if h is cn else "s", self.col(h[1] / h[2] * 100 - 100, 0)) for h in hold]
        # countries
        dbt = D["bis"]["debt"]
        L = []
        for c, d in dbt.items():
            if c in BANK and all(b in d for b in "GHN"):
                g_, h_, n_ = (last(M(d[b])) for b in "GHN")
                L.append((BANK[c][z], g_, n_, h_))
        L.sort(key=lambda r: -sum(r[1:]))
        kq = max(max(M(d["G"])) for d in dbt.values() if "G" in d)
        L = [r for r in L][:20]
        m = sum(L[0][1:])
        st = f'<div class="skb"><div class="lg"><span><i style="background:#b5660c"></i>{T("政府", "Government")}</span><span><i style="background:#5a3fb0"></i>{T("企业", "Companies")}</span><span><i style="background:#1b7da3"></i>{T("居民", "Households")}</span></div>' + "".join(f'<div><span>{n}</span><u>{"".join(f"<i class={x} style=width:{v / m * 100:.1f}% title={round(v)}%>{f"{v:.0f}" if v / m > .05 else ""}</i>" for x, v in (("ga", a), ("gn", b), ("gh", c)))}</u><b>{a + b + c:.0f}%</b></div>' for n, a, b, c in L) + "</div>"
        ch["all"] = dict(t="rows", sub=T("政府、企业、居民债务合计占 GDP", "Government, company and household debt as a share of GDP"), r=[dict(n=n, s=T(f"政府 {a:.0f}%", f"government {a:.0f}%"), v=(a + b + c) / m, t=f"{a + b + c:.0f}%", c="a") for n, a, b, c in L[:12]], o=dict(val=80, lab=170))
        cd = {b: M(dbt["CN"][b]) for b in "GHN"}
        g4 = (last(gd) / gd[max(gd) - 12] - 1) * 100
        pub = round(dd[4] / last(gd) * 100)
        prim = round(max(0, -df[ys[-1] * 12] - pub * last(ar) / 100), 1)
        sl = [("d1", T("债务占 GDP", "Debt against GDP"), 40, 260, 1, pub), ("d2", T("平均利率", "Average interest rate"), 0, 10, .1, round(last(ar), 1)), ("d3", T("名义 GDP 每年增长", "GDP growth a year, with inflation"), 0, 10, .1, round(min(g4, 5), 1)), ("d4", T("不算利息的赤字，占 GDP", "Deficit before interest, % of GDP"), -3, 8, .1, prim)]
        calc = '<div class="cal4">' + "".join(f'<div class="kc"><div class="kn"><label for="{i}">{n}</label><b class="n" id="{i}v"></b><input class="rg" type="range" id="{i}" min="{a}" max="{b}" step="{s}" value="{v}"></div></div>' for i, n, a, b, s, v in sl) + f'</div><div class="res"><div><small>{T("二十年后债务占 GDP", "Debt against GDP in twenty years")}</small><b class="n" id="dv"></b></div><p id="dp"></p></div><div class="yb" id="db"></div>'
        H = head(T("政府债务", "Government debt"), T(f"美国国债一年增加 {self.tr(dd[1] - dd[3])}，每天多 {(dd[1] - dd[3]) / 365 * 10:.0f} 亿美元。联邦收入的 {last(ir):.0f}% 用来付利息。", f"US debt has grown {self.tr(dd[1] - dd[3])} in a year, or ${(dd[1] - dd[3]) / 365:.1f} billion a day. Interest takes {last(ir):.0f}% of federal revenue."), self.tr(dd[1], 1), T(f"美国国债总额<br>{self.day(dd[0])}", f"US government debt,<br>{self.day(dd[0])}"))
        H += f'<section class="tp"><h2 data-s="dg">{T("债务和经济比有多大", "Debt against the size of the economy")}</h2><p class="sub">{T(f"1981 年只有 {min(dg.values()):.0f}% 左右，2008 年和 2020 年两次大跳。现在 {last(dg):.0f}%。灰色竖条是衰退。", f"It was about {min(dg.values()):.0f}% at its lowest and jumped after 2008 and in 2020. It is {last(dg):.0f}% now. Grey bands are recessions.")}</p>' + svg("dg", T("债务占 GDP", "Debt against GDP"), False, " tall") + "</section>"
        H += sec(T("利息才是现在的问题", "Interest is the problem now"), T(f"政府每收 100 美元，有 {last(ir):.0f} 美元用来付利息，2015 年只有 {ir[K('2015-07')]:.0f} 美元。历史最高是 {self.qn(pk[1])}的 {pk[0]:.0f} 美元。", f"Of every $100 the government collects, ${last(ir):.0f} pays interest, up from ${ir[K('2015-07')]:.0f} in 2015. The record is ${pk[0]:.0f}, in {self.qn(pk[1])}."), svg("ir", T("利息占收入", "Interest against revenue")), "ir", True)
        H += self.two((f'<span data-s="ar">{T("旧债换新债，利率越换越高", "Old debt is refinanced at higher rates")}</span>', f'<p>{T(f"全部国债的平均利率是 {last(ar):.2f}%，新发的 10 年期要 {self.F['now']['DGS10'][1]:.2f}%。只要新债利率高于平均，利息支出就会继续增加。", f"The average rate on all the debt is {last(ar):.2f}% while a new 10-year bond costs {self.F['now']['DGS10'][1]:.2f}%. As long as new debt costs more than old, the bill keeps rising.")}</p>' + svg("ar", T("国债平均利率", "Average rate"), True)),
                      (f'<span data-s="df">{T("每年的赤字", "The yearly deficit")}</span>', f'<p>{T("以前只有衰退和战争时赤字才会超过 GDP 的 5%，现在经济正常的年份也是这样。", "Deficits above 5% of GDP used to come only with recessions and wars. Now they come in ordinary years.")}</p>' + svg("df", T("财政余额", "Federal balance"))), False)
        H += (f'<section class="light"><h2 data-s="sim">{T("算一算：债务会不会失控", "Work it out: does the debt run away?")}</h2><p class="sub">{T("关键是利率和经济增长谁高。增长高过利率，就算有一点赤字，比例也能稳住；反过来就会越滚越大。这里只算公众持有的部分，初始值取最新数据。", "What matters is whether interest or growth is higher. If growth wins, the ratio can hold even with a small deficit; if interest wins, it snowballs. This counts debt held by the public and starts from the latest figures.")}</p>{calc}</section>')
        H += self.two((f'<span data-s="own">{T("谁借钱给美国政府", "Who lends to the US government")}</span>', bars([(n, "", v / own[0][1], f"{v / t0 * 100:.0f}%", c) for n, v, c in own]) + f'<p>{T(f"国外投资者占 {ff[k] / t0 * 100:.0f}%，2015 年一季度占 {ff[K('2015-01')] / (tot[K('2015-01')] / 1000) * 100:.0f}%。债务增加主要靠国内买家接下。", f"Foreigners hold {ff[k] / t0 * 100:.0f}%, down from {ff[K('2015-01')] / (tot[K('2015-01')] / 1000) * 100:.0f}% in early 2015. Buyers at home have taken most of the increase.")}</p>' + svg("fs", T("国外投资者占比", "Foreign share"))),
                      (f'<span data-s="hold">{T("国外谁持有最多", "The largest foreign holders")}</span>', bars(B, ["", "", self.ms(K(X["m"][0])), T("一年变化", "In a year")]) + f'<p>{T(f"中国大陆一年{'减少' if cn[1] < cn[2] else '增加'}了 {abs(cn[1] - cn[2]) * 10:,.0f} 亿美元。比利时、卢森堡、开曼的数字里有不少是替别国托管的。", f"Mainland China’s holdings {'fell' if cn[1] < cn[2] else 'rose'} by ${abs(cn[1] - cn[2]):,.0f} billion in a year. Much of what Belgium, Luxembourg and the Cayman Islands hold is kept for others.")}</p>'), False)
        H += sec(T("把企业和居民也算上", "Counting companies and households too"), T(f"占 GDP 的百分比，{self.qn(kq)}。中国政府债务 {last(cd['G']):.0f}%，企业 {last(cd['N']):.0f}%，居民 {last(cd['H']):.0f}%；重担在企业，其中不少是地方国企和城投。", f"Share of GDP, {self.qn(kq)}. In China government debt is {last(cd['G']):.0f}%, companies {last(cd['N']):.0f}% and households {last(cd['H']):.0f}%. The weight is on companies, many of them owned by local governments."), st, "all", True)
        qas = [(T("美国国债现在有多少？", "How large is the US national debt?"), T(f"{self.day(dd[0])}是 {self.tr(dd[1], 2)}，一年增加了 {self.tr(dd[1] - dd[3], 2)}。", f"{self.tr(dd[1], 2)} on {self.day(dd[0])}, up {self.tr(dd[1] - dd[3], 2)} in a year.")),
               (T("美国会还不起债吗？", "Could America fail to repay?"), T("它借的是自己发行的货币，不会像欠外币的国家那样被动违约。真正的代价是利息挤占其他开支，或者靠通胀把债务稀释掉。", "It borrows in the currency it issues, so it will not run out the way a country with foreign debt can. The real costs are interest crowding out other spending, or inflation eroding the debt.")),
               (T("中国在抛售美国国债吗？", "Is China selling US debt?"), T(f"中国大陆持有 {cn[1] * 10:,.0f} 亿美元，一年前是 {cn[2] * 10:,.0f} 亿，一直在减少；但通过其他国家托管的部分看不到。", f"Mainland China holds ${cn[1]:,.0f} billion against ${cn[2]:,.0f} billion a year earlier. Holdings through custodians in other countries do not show.")),
               (T("政府债务占 GDP 多少算危险？", "At what level does debt become dangerous?"), T(f"没有统一的线。日本 {last(M(dbt['JP']['G'])):.0f}% 也没有出事，因为利率低、大多由国内持有；希腊 2010 年在 150% 左右就爆发了危机。", f"There is no fixed line. Japan carries {last(M(dbt['JP']['G'])):.0f}% without a crisis because rates are low and most of it is held at home. Greece broke at about 150% in 2010."))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "rates.html", T("利率周期", "Rate cycles")), (BASE + "money-gdp.html", T("印钱和 GDP", "Money and GDP")), ("/gold/", T("黄金", "Gold"))])
        return self.write(BASE + "debt.html", T("美国国债：总额、利息、谁持有，以及各国债务对比", "US National Debt: Size, Interest and Who Holds It"), T(f"美国国债 {self.tr(dd[1])}，占 GDP {last(dg):.0f}%，利息占联邦收入 {last(ir):.0f}%。中国、日本持有多少，20 个国家的政府、企业、居民债务，还有债务会不会失控的计算器。", f"US debt is {self.tr(dd[1])}, {last(dg):.0f}% of GDP, and interest takes {last(ir):.0f}% of revenue. Foreign holders, debt of twenty countries, and a calculator for where it is heading."), H, qas, ch, alt)

    # ------------------------------------------------------------ jobs and recessions
    def signals(self):
        """Six warnings: name, reading, line, what it means, 0 calm / 1 close / 2 on."""
        T, S, now = self.T, self.S, self.F["now"]
        yc, sm, nf = now["T10Y3M"][1], last(S["SAHMREALTIME"]), now["NFCI"][1]
        cl = S["ICSA"]
        k = max(cl)
        cr = cl[k] / min(cl[x] for x in range(k - 12, k + 1) if x in cl) * 100 - 100
        P = S["PAYEMS"]
        kp = max(P)
        j3 = (P[kp] - P[kp - 3]) / 3
        ip = last(yoy(S["INDPRO"]))
        lv = lambda v, a, b: 2 if v >= b else 1 if v >= a else 0  # noqa: E731
        m = lambda v, f: f.format(v).replace("-", "−")  # noqa: E731
        return [[T("收益率曲线", "Yield curve"), m(yc, "{:+.2f}%"), T("低于 0", "below 0"), T("10 年期国债利率减 3 个月期。倒挂后一年左右常出现衰退。", "10-year yield minus 3-month. A recession has often come about a year after an inversion."), lv(-yc, -.25, 0)],
                [T("萨姆规则", "Sahm rule"), m(sm, "{:.2f}"), T("0.5 以上", "0.5 or more"), T("失业率三个月均值比过去一年最低点高出多少。", "How far the three-month jobless rate is above its low of the past year."), lv(sm, .3, .5)],
                [T("首次申请失业救济", "New jobless claims"), m(cr, "{:+.0f}%"), T("比一年低点高 25%", "25% above the year’s low"), T(f"最近一周 {now['ICSA'][1] / 1e4:.1f} 万人。它是每周公布的，反应最快。", f"{now['ICSA'][1]:,.0f} in the latest week. It comes out weekly, so it reacts first."), lv(cr, 15, 25)],
                [T("新增就业，三个月平均", "Jobs added, three-month average"), T(f"{j3 / 10:+.1f} 万", f"{j3 * 1000:+,.0f}").replace("-", "−"), T("低于 0", "below 0"), T("企业停止招人往往在裁员之前。", "Firms stop hiring before they lay people off."), lv(-j3, -50, 0)],
                [T("金融条件指数", "Financial conditions"), m(nf, "{:+.2f}"), T("高于 0", "above 0"), T("芝加哥联储编制，正数表示借钱比平时难。", "From the Chicago Fed. Positive means credit is tighter than usual."), lv(nf, -.2, 0)],
                [T("工业生产，同比", "Industrial output, on the year"), m(ip, "{:+.1f}%"), T("下降 1% 以上", "down 1% or more"), T("工厂、矿山和发电的产量。", "Output of factories, mines and utilities."), lv(-ip, 0, 1)]]

    def jobs(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        u, P = S["UNRATE"], S["PAYEMS"]
        ku = max(u)
        add = {k: P[k] - P[k - 1] for k in P if k - 1 in P}
        ch["un"] = self.lines([(T("失业率", "Unemployment"), "a", u, dict(fill=1))], "1948-01", "p", 1, lo=0, num=[f"{u[ku]:.1f}%", T("失业率", "unemployment"), self.mo(ku)], sub=T("美国，季节调整后", "United States, seasonally adjusted"))
        ks = [k for k in sorted(add) if k > max(add) - 36]
        ch["add"] = dict(t="cols", f="k", neg=1, l=[f"{k % 12 + 1} 月" if zh else f"{dt.date(2000, k % 12 + 1, 1):%b}" for k in ks], s=[dict(n=T("新增就业", "Jobs added"), c="s", y=[round(add[k] * 1000) for k in ks])], notes=[self.mo(k) for k in ks], num=[T(f"{last(add) / 10:+.1f} 万", f"{last(add) * 1000:+,.0f}").replace("-", "−"), T("新增就业", "jobs"), self.mo(max(add))], sub=T("非农就业每月变化，近三年", "Monthly change in payrolls, three years"))
        w = yoy(S["CES0500000003"])
        ch["wage"] = self.lines([(T("时薪同比", "Hourly pay"), "v", w), (T("物价同比", "Prices"), "p", {k: v for k, v in self.cpi.items() if k >= min(w)})], "2007-03", "p", 1, marks=[[0, ""]], num=[f"{last(w):.1f}%", T("时薪同比", "hourly pay"), self.mo(max(w))], sub=T("美国，同比", "United States, on the year"))
        cl = S["ICSA"]
        ch["cl"] = self.lines([(T("每周首次申请人数", "New claims a week"), "s", {k: min(v, 1e6) for k, v in cl.items()}, dict(fill=1))], "1967-01", "k", 0, lo=0, num=[f"{self.F['now']['ICSA'][1] / 1e4:.1f} 万" if zh else f"{self.F['now']['ICSA'][1]:,.0f}", T("人", "people"), T(f"到 {self.day(self.F['now']['ICSA'][0])}一周", f"week to {self.day(self.F['now']['ICSA'][0])}")], sub=T("每月平均。2020 年 4 月最高超过 400 万，图上截到 100 万", "Monthly average. Cut off at one million; it passed four million in April 2020"))
        sg = self.signals()
        on = sum(1 for r in sg if r[4] == 2)
        nr = sum(1 for r in sg if r[4] == 1)
        lab = [T("正常", "Calm"), T("接近", "Close"), T("触发", "On")]
        board = '<div class="sgn">' + "".join(f'<div class="l{r[4]}"><h3>{r[0]}<em>{lab[r[4]]}</em></h3><b class="n">{r[1]}</b><small>{T("警戒线：", "Line: ")}{r[2]}</small><p>{r[3]}</p></div>' for r in sg) + "</div>"
        ch["sig"] = dict(t="rows", sub=T("六个衰退信号", "Six recession signals"), num=[f"{on} / 6", T("个触发", "are on"), T(f"另有 {nr} 个接近", f"{nr} more close")], r=[dict(n=r[0], s=T("警戒线：", "line: ") + r[2], v=(.12, .55, 1)[r[4]], t=r[1], c=("s", "a", "p")[r[4]]) for r in sg], o=dict(val=90, lab=250))
        rec, rg, yc = D["px"]["rec"], S["GDPC1"], S["T10Y3M"]
        rows = []
        for a, b, dr in reversed(rec):
            if not b:
                continue
            x, y = K(a), K(b)
            q0 = x - x % 3
            q = [rg[k] for k in range(q0 - 3, y + 4) if k in rg]
            un0, un1 = min(u[k] for k in range(x - 6, x + 1) if k in u), max(u[k] for k in range(x, y + 16) if k in u)
            inv = [k for k in range(x - 24, x) if yc.get(k, 1) < 0]
            top = q[0]
            low = 0
            for v in q:
                top = max(top, v)
                low = min(low, v / top - 1)
            rows.append([self.ms(x - 1), T(f"{y - x + 1} 个月", f"{y - x + 1} months"), f"{un0:.1f}% → {un1:.1f}%", f"{low * 100:.1f}%".replace("-", "−"), f"{dr}%".replace("-", "−"), (T("有", "yes") if inv else T("没有", "no")) if x >= K("1984-01") else "—"])
        n_ = len(rows)
        avg = statistics.median(K(b) - K(a) + 1 for a, b, _ in rec if b)
        sd = statistics.median(r[2] for r in rec if r[2])
        j3 = (P[max(P)] - P[max(P) - 3]) / 3
        d12 = u[ku] - u.get(ku - 12, u[ku])
        H = head(T("就业和衰退", "Jobs and recessions"), T(f"失业率 {u[ku]:.1f}%，一年{'下降' if d12 < 0 else '上升'} {abs(d12):.1f} 个百分点。近三个月平均每月新增 {j3 / 10:.1f} 万个岗位。" + ("岗位增加很少、失业率却在降，说明找工作的人也没怎么增加。" if j3 < 80 and d12 < 0 else ""), f"Unemployment is {u[ku]:.1f}%, {'down' if d12 < 0 else 'up'} {abs(d12):.1f} points in a year, with {j3 * 1000:,.0f} jobs added a month over three months. " + ("Few new jobs with falling unemployment means the number of people looking for work has hardly grown." if j3 < 80 and d12 < 0 else "")), f"{on} / 6", T(f"衰退信号触发<br>另有 {nr} 个接近", f"recession signals on,<br>{nr} more close"))
        H += f'<section class="tp"><h2 data-s="sig">{T("六个衰退信号", "Six recession signals")}</h2><p class="sub">{T("没有一个信号是百分之百准的，几个同时亮才值得重视。2022 到 2024 年收益率曲线倒挂了两年，2024 年 7 月萨姆规则也触发过，衰退都没有来。", "None of them is always right; several at once deserve attention. The yield curve was inverted for two years to 2024 and the Sahm rule was triggered in July 2024, and no recession came.")}</p>{board}</section>'
        H += f'<section class="light">{ctl("un", [("r99999", T("1948 年起", "Since 1948")), ("r9200", T("25 年", "25 years"))])}<h2 data-s="un">{T("失业率：慢慢降，突然升", "Unemployment falls slowly and rises suddenly")}</h2><p class="sub">{T("灰色竖条是衰退。失业率一旦从低点上升半个百分点，历史上很少能停在半路。", "Grey bands are recessions. Once the rate has risen half a point from its low, it has rarely stopped there.")}</p>' + svg("un", T("失业率", "Unemployment")) + "</section>"
        H += self.two((f'<span data-s="add">{T("每月新增多少岗位", "Jobs added each month")}</span>', svg("add", T("新增就业", "Jobs added"))), (f'<span data-s="wage">{T("工资跑赢物价了吗", "Is pay beating prices?")}</span>', f'<p>{T(f"时薪同比涨 {last(w):.1f}%，物价涨 {last(self.cpi):.1f}%，扣掉物价{'多了' if last(w) > last(self.cpi) else '少了'} {abs(last(w) - last(self.cpi)):.1f} 个百分点。", f"Hourly pay is up {last(w):.1f}% and prices {last(self.cpi):.1f}%, so real pay is {'up' if last(w) > last(self.cpi) else 'down'} about {abs(last(w) - last(self.cpi)):.1f}%.")}</p>' + svg("wage", T("工资和物价", "Pay and prices"), True)), False)
        H += sec(T("每周申请失业救济的人", "People filing for jobless benefits each week"), ch["cl"]["sub"], svg("cl", T("首次申请失业救济", "New jobless claims")), "cl", True)
        H += sec(T(f"1948 年以来的 {n_} 次衰退", f"The {n_} recessions since 1948"), T(f"持续时间的中位数是 {avg:.0f} 个月，标普 500 的最大跌幅中位数是 {abs(sd):.0f}%。跌幅取衰退前一年到结束后半年之间。", f"The median lasted {avg:.0f} months and the S&P 500 fell {abs(sd):.0f}% at the median, measured from a year before to half a year after."), table([T("开始", "Began"), T("持续", "Length"), T("失业率", "Unemployment"), T("实际 GDP 最多下降", "Largest fall in real GDP"), T("标普 500 最大跌幅", "Largest fall in the S&P 500"), T("之前两年曲线倒挂", "Curve inverted in the two years before")], rows))
        qas = [(T("美国现在在衰退吗？", "Is America in a recession now?"), T(f"没有。官方没有宣布衰退，实际 GDP 同比增长 {last(self.gy):.1f}%，失业率 {u[ku]:.1f}%。六个信号触发了 {on} 个。" if not last(S["USREC"]) else "官方已经认定进入衰退。", f"No. None has been declared, real GDP is up {last(self.gy):.1f}% on the year and unemployment is {u[ku]:.1f}%. {on} of six signals are on." if not last(S["USREC"]) else "Yes, one has been declared.")),
               (T("萨姆规则是什么？", "What is the Sahm rule?"), T(f"失业率的三个月平均值，比过去一年的最低点高出 0.5 个百分点，就算触发。现在的读数是 {self.mn(last(S['SAHMREALTIME']))}。1970 年以来的衰退它都触发过，2024 年 7 月触发后没有衰退。", f"It is triggered when the three-month average jobless rate is 0.5 points above its low of the past year. It reads {self.mn(last(S['SAHMREALTIME']))}. It fired in every recession since 1970, and in July 2024 it fired without one.")),
               (T("衰退时股市一般跌多少？", "How far do stocks fall in a recession?"), T(f"1948 年以来的中位数是 {abs(sd):.0f}%，最重的是 2008 年，跌 {abs(min(r[2] for r in rec if r[2])):.0f}%。股市通常在衰退结束前就开始回升。", f"A median of {abs(sd):.0f}% since 1948, and {abs(min(r[2] for r in rec if r[2])):.0f}% at worst, in 2008. Stocks usually turn up before the recession ends.")),
               (T("为什么失业率这么低，大家还觉得难找工作？", "Why does finding work feel hard with unemployment this low?"), T("因为企业既不怎么裁员，也不怎么招人。已经有工作的人稳定，新找工作和想换工作的人机会少。", "Firms are neither firing nor hiring much. People with jobs are secure, while newcomers and those who want to move see few openings."))]
        H += faq(qas, zh)
        H += self.foot2([(BASE + "rates.html", T("利率周期", "Rate cycles")), (BASE + "assets.html", T("宏观和资产", "Macro and assets")), ("/us/fear-index/", T("恐慌指数", "Fear index"))])
        return self.write(BASE + "jobs.html", T("美国会衰退吗：六个信号、失业率和历次衰退", "Is a US Recession Coming? Six Signals and Every Past One"), T(f"六个衰退信号触发了 {on} 个。失业率 {u[ku]:.1f}%，萨姆规则 {self.mn(last(S['SAHMREALTIME']))}，首次申请失业救济 {self.F['now']['ICSA'][1] / 1e4:.1f} 万人。1948 年以来 {n_} 次衰退的时间、失业率和股市跌幅。", f"{on} of six recession signals are on. Unemployment is {u[ku]:.1f}%, the Sahm rule {self.mn(last(S['SAHMREALTIME']))} and weekly claims {self.F['now']['ICSA'][1]:,.0f}. All {n_} recessions since 1948 with job losses and market falls."), H, qas, ch, alt)

    # ------------------------------------------------------------ macro and assets
    def assets(self):
        T, S, D, zh = self.T, self.S, self.D, self.zh
        ch, alt = {}, {}
        z = 0 if zh else 1
        A = [T("美股", "US stocks"), T("10 年期国债", "10-year Treasuries"), T("黄金", "Gold"), T("现金", "Cash")]
        rows = []
        for q in ("gl", "gh", "sl", "sh"):
            r = self.ret[q]
            b = max(range(4), key=lambda i: r[i])
            rows.append([QUAD[q][z] + (f' <em class="nowq">{T("现在", "now")}</em>' if q == self.q else ""), *[f'<b class="bst">{self.col(r[i], 1)}</b>' if i == b else self.col(r[i], 1) for i in range(4)], f"{r[4]:.1f}%", T(f"{r[5] / 12:.0f} 年", f"{r[5] / 12:.0f} years")])
        L = [(QUAD[q][z], A[i], self.ret[q][i], c) for q in ("gl", "gh", "sl", "sh") for i, c in ((0, "v"), (2, "a"))]
        mx = max(abs(r[2]) for r in L)
        ch["qd"] = dict(t="rows", sub=T("1971 年 9 月以来，年化涨幅", "Yearly return since September 1971"), r=[dict(n=a + T("：", ": ") + b, s="", v=max(.01, abs(v) / mx), t=pct(v), c=c) for a, b, v, c in L], o=dict(val=80, lab=280))
        # rising, falling and steady rates
        sp, au, y, tb = M(D["px"]["spx"]), M(D["px"]["gold"]), S["GS10"], S["TB3MS"]

        def bond(k):
            a, b = y[k - 1] / 100, y[k] / 100
            return a / b * (1 - (1 + b) ** -9.917) + (1 + b) ** -9.917 - 1 + a / 12

        def phase(k):
            for c in self.cy:
                if K(c["a"][:7]) <= k <= K(c["b"][:7]):
                    return c["k"]
            prev = [c for c in self.cy if K(c["b"][:7]) < k]
            return "hi" if prev and prev[-1]["k"] == "up" else "lo"
        ph = {}
        for k in range(K("1983-04"), min(max(y), max(tb), max(sp), max(au)) + 1):
            v = (sp[k] / sp[k - 1] - 1, bond(k), au[k] / au[k - 1] - 1, tb[k] / 1200)
            ph.setdefault(phase(k), []).append(v)
        an = {p: [(math.exp(12 * statistics.mean(math.log(1 + v[i]) for v in L_)) - 1) * 100 for i in range(4)] + [len(L_)] for p, L_ in ph.items()}
        pn = {"up": T("加息期间", "While rates rise"), "hi": T("加完息，停在高位", "Held after the last rise"), "down": T("降息期间", "While rates fall"), "lo": T("降完息，停在低位", "Held after the last cut")}
        cur = phase(K(self.asof[:7]))
        prow = []
        for p in ("up", "hi", "down", "lo"):
            r = an[p]
            b = max(range(4), key=lambda i: r[i])
            prow.append([pn[p] + (f' <em class="nowq">{T("现在", "now")}</em>' if p == cur else ""), *[f'<b class="bst">{self.col(r[i], 1)}</b>' if i == b else self.col(r[i], 1) for i in range(4)], T(f"{r[4] / 12:.0f} 年", f"{r[4] / 12:.0f} years")])
        # everything measured in money
        m2 = S["M2SL"]
        b0 = K("1971-01")
        idx = lambda a: {k: a[k] / m2[k] / (a[b0] / m2[b0]) * 100 for k in a if k in m2 and k >= b0}  # noqa: E731
        spm, aum = idx(sp), idx(au)
        ch["m2"] = self.lines([(T("标普 500", "S&P 500"), "v", spm), (T("黄金", "Gold"), "a", aum)], "1971-01", "n", 1, log=1, marks=[[100, T("和 M2 同步", "in step with M2")]], num=[f"{last(spm):.0f}", T("标普 500 除以 M2", "S&P 500 divided by M2"), T("1971 年 = 100", "1971 = 100")], sub=T("价格除以 M2，1971 年 1 月 = 100，对数坐标", "Price divided by M2, January 1971 = 100, log scale"))
        eq, gd = S["NCBEILQ027S"], S["GDP"]
        bf = {k: eq[k] / gd[k] / 10 for k in eq if k in gd}
        ch["bf"] = self.lines([(T("股票市值占 GDP", "Stock value against GDP"), "v", bf, dict(fill=1))], "1947-01", "p", 0, lo=0, num=[f"{last(bf):.0f}%", T("占 GDP", "of GDP"), self.qn(max(bf))], sub=T("美国非金融企业的股票市值占 GDP 的比例", "Value of US non-financial companies’ shares as a share of GDP"))
        p0 = max((v, k) for k, v in bf.items() if k < K("2005-01"))
        rr = S["DFII10"]
        g2 = {k: v for k, v in au.items() if k >= K("2003-01")}
        ch["rr"] = self.lines([(T("10 年期实际利率", "10-year real yield"), "s", rr, dict(fill=1, base=0))], "2003-01", "r", 2, marks=[[0, ""]], num=[f"{self.F['now']['DFII10'][1]:.2f}%", T("10 年期实际利率", "10-year real yield"), self.day(self.F["now"]["DFII10"][0])], sub=T("通胀保值国债的收益率", "Yield on inflation-protected Treasuries"))
        ch["au"] = self.lines([(T("黄金", "Gold"), "a", g2, dict(fill=1))], "2003-01", "d0", 0, log=1, num=[f"${D['px']['gold_now'][1]:,.0f}", T("每盎司", "an ounce"), self.day(D["px"]["gold_now"][0])], sub=T("美元每盎司，对数坐标", "Dollars an ounce, log scale"))
        ks = [k for k in rr if k - 12 in rr and k in au and k - 12 in au]
        c1 = cor([(rr[k] - rr[k - 12], au[k] / au[k - 12] - 1) for k in ks])
        ch["dx"] = self.lines([(T("美元指数", "Dollar index"), "g", M(D["px"]["dxy"]), dict(fill=1))], "1971-01", "n", 1, num=[f"{D['px']['dxy_now'][1]:.1f}", T("美元指数", "dollar index"), self.day(D["px"]["dxy_now"][0])], sub=T("对欧元、日元、英镑等六种货币", "Against the euro, yen, pound and three others"))
        w = self.ret[self.q]
        o = sorted(range(4), key=lambda i: -w[i])
        H = head(T("宏观和资产", "Macro and assets"), T(f"现在属于“{QUAD[self.q][0]}”。1971 年以来，处在这种环境时{A[o[0]]}表现最好，年化 {pct(w[o[0]])}；{A[o[-1]]}最差，{pct(w[o[-1]])}。这是历史平均，不是预测。", f"The economy is in “{QUAD[self.q][1].lower()}”. Since 1971 {A[o[0]] if o[0] < 2 else A[o[0]].lower()} did best in those periods, {pct(w[o[0]])} a year, and {A[o[-1]] if o[-1] < 2 else A[o[-1]].lower()} worst, {pct(w[o[-1]])}. That is history, not a forecast."), self.col(w[0], 1), T(f"现在这种环境下<br>美股的历史年化涨幅", "yearly return of US stocks<br>in periods like this one"))
        hd = [T("环境", "Setting"), *A]
        H += f'<section class="tp"><h2 data-s="qd">{T("什么环境，买什么的人赚钱", "What paid in each setting")}</h2><p class="sub">{T(f"增长快慢以实际 GDP 同比 {GLINE}% 为界，物价以 CPI 同比 {CLINE}% 为界。每行带底色的是最好的一类。", f"Growth is split at {GLINE}% real GDP growth and inflation at {CLINE}%. The best in each row is highlighted.")}</p>' + table([*hd, T("同期物价", "Inflation"), T("累计时长", "Time spent")], rows) + f'<p class="sub">{T("年化涨幅。股票不含分红，国债按 10 年期收益率推算，含利息。划分用的是事后公布的数据，当时并不知道自己在哪一格。", "Yearly returns. Stocks exclude dividends; bonds are worked out from the 10-year yield and include interest. The split uses figures published later, so nobody knew the setting at the time.")}</p></section>'
        H += sec(T("美联储在做什么，也很重要", "What the Fed is doing matters too"), T("1983 年以来，按加息、降息和停下来的时期分开算。", "Since 1983, split by whether rates were rising, falling or on hold."), table([T("阶段", "Phase"), *A, T("累计时长", "Time spent")], prow), None, True)
        H += sec(T("用 M2 当尺子", "Measured in money"), T(f"如果资产只是跟着印钱涨，这条线会一直在 100。黄金现在是 {last(aum):.0f}，标普 500 是 {last(spm):.0f}：股票涨得比印钱多，靠的是企业利润和估值。", f"If an asset only kept up with money creation its line would stay at 100. Gold is at {last(aum):.0f} and the S&P 500 at {last(spm):.0f}: stocks have beaten money creation through profits and valuation."), svg("m2", T("股票和黄金除以 M2", "Stocks and gold divided by M2"), True), "m2")
        H += sec(T("股市和经济比有多大", "The stock market against the economy"), T(f"常说的“巴菲特指标”。现在 {last(bf):.0f}%，2000 年泡沫顶点是 {p0[0]:.0f}%。美国公司越来越多的利润来自海外，利润率也更高，所以不能简单说回到以前的水平才合理，但它说明股市对坏消息会更敏感。", f"Often called the Buffett indicator. It is {last(bf):.0f}% now against {p0[0]:.0f}% at the peak of the 2000 bubble. US companies earn more abroad and at higher margins, so the old level need not be right, but it does leave the market more exposed to bad news."), svg("bf", T("股市市值占 GDP", "Market value against GDP")), "bf", True)
        H += self.two((f'<span data-s="rr">{T("实际利率", "Real yields")}</span>', f'<p>{T(f"扣掉通胀以后，存钱能拿多少。利率越高，不生息的黄金越吃亏。", "What saving pays after inflation. The higher it is, the more it costs to hold gold, which pays nothing.")}</p>' + svg("rr", T("实际利率", "Real yield"))),
                      (f'<span data-s="au">{T("黄金", "Gold")}</span>', f'<p>{T(f"2003 年以来，两者一年变化的相关系数是 {self.mn(c1)}，多数时候反着走。2022 年以后，各国央行大量买金，两者一度一起上涨。", f"Since 2003 the yearly changes of the two have a correlation of {self.mn(c1)}: mostly opposite. After 2022, with central banks buying heavily, both rose together for a time.")}</p>' + svg("au", T("黄金", "Gold"))), False)
        H += sec(T("美元", "The dollar"), T("美元强的时候，以美元计价的商品和新兴市场通常承压。", "A strong dollar usually weighs on commodities and emerging markets."), svg("dx", T("美元指数", "Dollar index")), "dx", True)
        qas = [(T("滞胀的时候买什么？", "What did well in stagflation?"), T(f"“增长慢、物价涨得快”的时期，1971 年以来黄金年化 {pct(self.ret['sh'][2])}，10 年期国债 {pct(self.ret['sh'][1])}，美股 {pct(self.ret['sh'][0])}，同期物价 {self.ret['sh'][4]:.1f}%。这里包括 1980 年代初利率从高位回落的时期，国债的成绩有特殊性。", f"In slow growth with high inflation since 1971, gold returned {pct(self.ret['sh'][2])} a year, 10-year Treasuries {pct(self.ret['sh'][1])} and stocks {pct(self.ret['sh'][0])}, with prices up {self.ret['sh'][4]:.1f}%. Bonds were helped by the fall in rates in the early 1980s.")),
               (T("加息的时候股票会跌吗？", "Do stocks fall while rates rise?"), T(f"1983 年以来，加息期间美股年化 {pct(an['up'][0])}，降息期间 {pct(an['down'][0])}。", f"Since 1983 US stocks returned {pct(an['up'][0])} a year while rates rose and {pct(an['down'][0])} while they fell.")),
               (T("巴菲特指标多高算贵？", "When is the Buffett indicator too high?"), T(f"没有固定的线。它长期在上升，1995 年以前大多低于 80%，现在 {last(bf):.0f}%。", f"There is no fixed line. It has trended up: mostly below 80% before 1995 and {last(bf):.0f}% now.")),
               (T("能不能靠宏观数据择时？", "Can macro data time the market?"), T("很难。数据公布得晚，还会修正，市场又会提前反应。它更适合用来判断风险大小，不适合用来猜下个月的涨跌。", "Rarely. The figures arrive late and get revised, and markets move first. They help to judge how much risk there is, not to guess next month."))]
        H += faq(qas, zh)
        H += self.foot2([("/returns/", T("大类资产排行", "Asset returns")), ("/gold/", T("黄金", "Gold")), (BASE + "rates.html", T("利率周期", "Rate cycles")), ("/quant/", T("量化策略", "Quant"))])
        return self.write(BASE + "assets.html", T("宏观环境和资产：滞胀、加息、降息时股票、国债、黄金的表现", "Macro and Assets: Stocks, Bonds and Gold in Each Setting"), T(f"1971 年以来，四种经济环境下美股、国债、黄金、现金的年化涨幅；加息和降息期间的表现；巴菲特指标 {last(bf):.0f}%；实际利率和黄金。", f"Yearly returns of stocks, Treasuries, gold and cash in four economic settings since 1971, and while rates rose or fell. The Buffett indicator is {last(bf):.0f}%. Real yields and gold."), H, qas, ch, alt)

    # ------------------------------------------------------------ China
    def china(self):
        T, S, N, D, zh = self.T, self.S, self.N, self.D, self.zh
        ch, alt = {}, {}
        C = D["cn"]
        km = max(N["m2y"])
        ch["pr"] = self.lines([(T("消费价格 CPI", "Consumer prices"), "p", N["cpi"]), (T("出厂价格 PPI", "Factory prices"), "a", N["ppi"])], "2008-01", "p", 1, marks=[[0, ""]], num=[f"{last(N['cpi']):.1f}% / {last(N['ppi']):.1f}%", "CPI / PPI", self.mo(max(N["cpi"]))], sub=T("同比", "On the year"))
        ch["m"] = self.lines([("M2", "a", N["m2y"]), ("M1", "s", N["m1y"])], "2008-01", "p", 1, marks=[[0, ""]], num=[f"{last(N['m2y']):.1f}%", "M2", self.mo(km)], sub=T("同比。M1 从 2025 年起扩大了统计范围", "On the year. M1 was widened in 2025"))
        # GDP: quarterly from the cumulative figures
        gc = N["gdp"]
        gq = {k: v - (gc.get(k - 3, 0) if k % 12 > 2 else 0) for k, v in gc.items()}
        ch["gdp"] = self.lines([(T("GDP 累计同比", "GDP, year to date"), "p", {k - 2 if k % 3 == 2 else k: v for k, v in N["gdpy"].items()}, dict(fill=1))], "2006-01", "p", 1, num=[f"{last(N['gdpy']):.1f}%", T("累计同比", "year to date"), self.qn(max(N["gdpy"]))], sub=T("实际 GDP，当年累计同比", "Real GDP, year to date against a year before"))
        qk = max(gq)
        nom = gq[qk] / gq[qk - 12] * 100 - 100 if qk - 12 in gq else None
        # lending rates and reserve ratio as steps
        k1 = K(self.asof[:7])
        step = lambda L, i: {k: [r for r in L if r[0][:7] <= ym(k)][-1][i] for k in range(K(L[0][0][:7]), k1 + 1)}  # noqa: E731
        l1, l5, rr = step(C["lpr"], 1), step([r for r in C["lpr"] if r[2]], 2), step(C["rrr"], 1)
        cp = M(D["bis"]["rate"]["CN"])
        ch["lpr"] = self.lines([(T("5 年期 LPR（房贷参考）", "5-year loan prime rate"), "p", l5), (T("1 年期 LPR", "1-year loan prime rate"), "a", l1)], "2013-10", "r", 2, num=[f"{last(l5):.2f}%", T("5 年期 LPR", "5-year"), self.day(C["lpr"][-1][0])], sub=T("贷款市场报价利率", "Loan prime rates"))
        ch["rrr"] = self.lines([(T("大型银行存款准备金率", "Reserve ratio, large banks"), "v", rr, dict(fill=1))], "2007-01", "r", 1, lo=0, num=[f"{last(rr):.1f}%", T("大型银行", "large banks"), self.day(C["rrr"][-1][0])], sub=T("银行每吸收 100 元存款要存在央行多少", "How much of each 100 yuan of deposits banks must keep at the central bank"))
        ch["pmi"] = self.lines([(T("制造业", "Manufacturing"), "a", N["pmi"]), (T("非制造业", "Services and building"), "s", N["nmi"])], "2012-01", "n", 1, marks=[[50, T("50 以上是扩张", "above 50 is growth")]], num=[f"{last(N['pmi']):.1f}", T("制造业 PMI", "Manufacturing PMI"), self.mo(max(N["pmi"]))], sub=T("采购经理指数", "Purchasing managers’ index"))
        cl = lambda a, lo, hi: {k: max(lo, min(hi, v)) for k, v in a.items()}  # noqa: E731
        ch["ex"] = self.lines([(T("出口", "Exports"), "s", cl(N["exy"], -30, 60)), (T("社会零售", "Retail sales"), "p", cl(N["rty"], -30, 60))], "2012-01", "p", 1, marks=[[0, ""]], num=[f"{last(N['exy']):.0f}% / {last(N['rty']):.1f}%", T("出口 / 零售", "exports / retail"), self.mo(max(N["exy"]))], sub=T("同比。超过 60% 的月份截到 60%", "On the year. Months above 60% are cut off there"))
        # money and prices since 2019
        kc = max(N["cpi"])
        n = kc // 12 - 2019
        a0 = kc - 12 * n
        pc = 1
        for i in range(1, n + 1):
            pc *= 1 + N["cpi"][a0 + 12 * i] / 100
        mm = N["m2"][kc] / N["m2"][a0] * 100 - 100 if kc in N["m2"] else last(N["m2"]) / N["m2"][a0] * 100 - 100
        us_m, us_p = S["M2SL"][min(kc, max(S["M2SL"]))] / S["M2SL"][a0] * 100 - 100, self.cfull[min(kc, max(self.cfull))] / self.cfull[a0] * 100 - 100
        cmp_ = [(T("中国 M2", "China, M2"), mm, "a"), (T("中国物价", "China, prices"), pc * 100 - 100, "p"), (T("美国 M2", "America, M2"), us_m, "a"), (T("美国物价", "America, prices"), us_p, "p")]
        mx = max(r[1] for r in cmp_)
        ch["cmp"] = dict(t="rows", sub=T(f"{self.mo(a0)}到 {self.mo(kc)}涨了多少", f"Change from {self.mo(a0)} to {self.mo(kc)}"), r=[dict(n=a, s="", v=max(.01, v / mx), t=pct(v, 0), c=c) for a, v, c in cmp_], o=dict(val=80, lab=150))
        gap = last(N["m1y"]) - last(N["m2y"])
        tb = max(N["ex"])
        bal = sum(N["ex"].get(tb - i, 0) - N["im"].get(tb - i, 0) for i in range(12)) / 1e6      # thousands of dollars -> $bn
        neg = 0
        for k in sorted(N["ppi"], reverse=True):
            if N["ppi"][k] > 0:
                neg += 1
            else:
                break
        P = lambda v: f"{v:.1f}%"  # noqa: E731
        H = head(T("中国宏观", "China"), T(f"钱还在多，M2 增长 {P(last(N['m2y']))}；居民花得少，零售只增长 {P(last(N['rty']))}，消费价格涨 {P(last(N['cpi']))}。出口和出厂价格反而很强。" if last(N["exy"]) > 10 and last(N["rty"]) < 3 else f"M2 增长 {P(last(N['m2y']))}，零售增长 {P(last(N['rty']))}，消费价格涨 {P(last(N['cpi']))}，出口增长 {last(N['exy']):.0f}%。", f"M2 is growing {P(last(N['m2y']))}, retail sales {P(last(N['rty']))}, consumer prices {P(last(N['cpi']))} and exports {last(N['exy']):.0f}%."), P(last(N["gdpy"])), T(f"实际 GDP，累计同比<br>{self.qn(max(N['gdpy']))}", f"real GDP, year to date,<br>{self.qn(max(N['gdpy']))}"))
        H += f'<section class="tp">{ctl("ex", [("r5600", T("2012 年起", "Since 2012")), ("r1130", T("3 年", "3 years"))])}<h2 data-s="ex">{T("外需和内需", "Demand abroad and at home")}</h2><p class="sub">{T(f"最近一个月出口同比 {pct(last(N['exy']))}，社会零售 {pct(last(N['rty']))}。过去 12 个月贸易顺差 {self.tr(bal, 2)}。", f"Exports are {pct(last(N['exy']))} on the year and retail sales {pct(last(N['rty']))}. The trade surplus over twelve months is {self.tr(bal, 2)}.")}</p>' + svg("ex", T("出口和零售", "Exports and retail"), True, " tall") + "</section>"
        H += sec(T("物价：出厂的涨了，买东西的没怎么涨", "Prices: factories are charging more, shoppers barely notice") if last(N["ppi"]) > last(N["cpi"]) + 2 else T("物价", "Prices"), T(f"出厂价格已经连续 {neg} 个月同比上涨，最新 {pct(last(N['ppi']))}；消费价格 {pct(last(N['cpi']))}。出厂价涨、零售价不涨，中间的差由企业承担。" if neg and last(N["ppi"]) > last(N["cpi"]) + 2 else f"出厂价格 {pct(last(N['ppi']))}，消费价格 {pct(last(N['cpi']))}。", f"Factory prices have risen for {neg} months and are {pct(last(N['ppi']))} on the year; consumer prices {pct(last(N['cpi']))}. Companies in between absorb the difference." if neg and last(N["ppi"]) > last(N["cpi"]) + 2 else f"Factory prices are {pct(last(N['ppi']))} on the year and consumer prices {pct(last(N['cpi']))}."), svg("pr", "CPI / PPI", True), "pr", True)
        H += sec(T("M1 和 M2 的剪刀差", "The gap between M1 and M2"), T(f"M1 是随时能花的钱，M2 还包括定期存款。M1 比 M2 {'慢' if gap < 0 else '快'} {abs(gap):.1f} 个百分点，说明钱{'更多被存成定期，没有拿去花或投资' if gap < 0 else '在从定期变成活期，准备花或者投资'}。这个差距转正，常常和 A 股走强同时出现。", f"M1 is money ready to spend; M2 adds time deposits. M1 is growing {abs(gap):.1f} points {'more slowly' if gap < 0 else 'faster'} than M2, so money is being {'locked up rather than spent or invested' if gap < 0 else 'freed for spending or investing'}. When the gap turns positive, A shares have often been rising."), svg("m", "M1 / M2", True), "m")
        H += sec(T("同样是印钱，两种结果", "Two countries printed money, with two results"), T(f"{self.mo(a0)}以来，中国 M2 多了 {mm:.0f}%，物价只涨 {pc * 100 - 100:.0f}%；美国 M2 多了 {us_m:.0f}%，物价涨 {us_p:.0f}%。美国把钱发给居民，中国的钱主要贷给了企业和地方，增加的是生产能力。", f"Since {self.mo(a0)} China’s M2 has grown {mm:.0f}% and its prices {pc * 100 - 100:.0f}%. America’s M2 has grown {us_m:.0f}% and its prices {us_p:.0f}%. America sent money to households; China mostly lent it to companies and local governments, which added capacity."), bars([(a, "", max(.004, v / mx), pct(v, 0), c) for a, v, c in cmp_]), "cmp", True)
        H += self.two((f'<span data-s="lpr">{T("贷款利率", "Lending rates")}</span>', f'<p>{T(f"5 年期 LPR 是房贷的参考，2019 年是 4.85%，现在 {last(l5):.2f}%，{C['lpr'][-1][0][:4]} 年 {self.day(C['lpr'][-1][0])}以来没有变。", f"The 5-year rate guides mortgages. It was 4.85% in 2019 and is {last(l5):.2f}% now, unchanged since {self.day(C['lpr'][-1][0])}, {C['lpr'][-1][0][:4]}.")}</p>' + svg("lpr", "LPR", True)),
                      (f'<span data-s="rrr">{T("存款准备金率", "Reserve ratio")}</span>', f'<p>{T(f"降准就是让银行多放贷。大型银行从 2011 年的 21.5% 降到现在的 {last(rr):.1f}%。", f"Cutting it lets banks lend more. For large banks it has come down from 21.5% in 2011 to {last(rr):.1f}%.")}</p>' + svg("rrr", T("存款准备金率", "Reserve ratio"))), False)
        H += self.two((f'<span data-s="gdp">{T("经济增长", "Economic growth")}</span>', (f'<p>{T(f"{self.qn(qk)}名义 GDP 同比 {pct(nom)}。" + ("名义增长低于实际增长，说明整体物价还在下降。" if nom < last(N["gdpy"]) else "名义增长高于实际增长，说明整体物价在回升。"), f"Nominal GDP was {pct(nom)} on the year in {self.qn(qk)}. " + ("Slower than real growth, so prices overall are still falling." if nom < last(N["gdpy"]) else "Faster than real growth, so prices overall are rising again."))}</p>' if nom else "") + svg("gdp", "GDP")),
                      (f'<span data-s="pmi">{T("企业的感受：PMI", "What firms report: PMI")}</span>', f'<p>{T(f"制造业 {last(N['pmi']):.1f}，非制造业 {last(N['nmi']):.1f}。" + ("两个都在 50 以下，说明比上个月差的企业更多。" if last(N["pmi"]) < 50 and last(N["nmi"]) < 50 else ""), f"Manufacturing {last(N['pmi']):.1f}, services and building {last(N['nmi']):.1f}. " + ("Both below 50: more firms say conditions worsened than improved." if last(N["pmi"]) < 50 and last(N["nmi"]) < 50 else ""))}</p>' + svg("pmi", "PMI", True)))
        qas = [(T("中国的 M2 是多少？", "How large is China’s M2?"), T(f"{self.mo(km)}是 {last(N['m2']) / 1e4:.1f} 万亿元，同比增长 {P(last(N['m2y']))}。", f"{last(N['m2']) / 1e4:.1f} trillion yuan in {self.mo(km)}, up {P(last(N['m2y']))} on the year.")),
               (T("中国为什么印了这么多钱，物价却不涨？", "Why have prices not risen with so much money?"), T("钱主要流向企业、基建和房地产，增加了供给；居民收入和信心不足，更愿意存钱。东西多、花钱少，价格就涨不起来。", "The money went to companies, infrastructure and property, which added supply, while households short of income and confidence preferred to save.")),
               (T("现在的 LPR 是多少？", "What is the loan prime rate?"), T(f"1 年期 {last(l1):.2f}%，5 年期 {last(l5):.2f}%。每月 20 日左右公布。", f"{last(l1):.2f}% for one year and {last(l5):.2f}% for five. It is announced around the 20th of each month.")),
               (T("PPI 上涨对股市意味着什么？", "What do rising factory prices mean for stocks?"), T("对上游的资源、化工、半导体等企业是好事，利润会改善；对只能买原料、又没法涨价的下游企业不利。", "They help producers of raw materials, chemicals and chips, and hurt firms downstream that cannot pass the cost on."))]
        H += faq(qas, zh)
        H += self.foot2([("/a-share/", T("A股大盘", "A shares")), ("/hk/", T("港股大盘", "Hong Kong")), (BASE + "money-gdp.html", T("印钱和 GDP", "Money and GDP"))])
        return self.write(BASE + "china.html", T("中国宏观经济：M2、CPI、PPI、GDP、LPR 和 PMI", "China Macro: M2, CPI, PPI, GDP, LPR and PMI"), T(f"中国 M2 同比 {P(last(N['m2y']))}，CPI {P(last(N['cpi']))}，PPI {P(last(N['ppi']))}，GDP {P(last(N['gdpy']))}，5 年期 LPR {last(l5):.2f}%。剪刀差、降准降息、出口和消费，每月自动更新。", f"China’s M2 is up {P(last(N['m2y']))}, consumer prices {P(last(N['cpi']))}, factory prices {P(last(N['ppi']))} and GDP {P(last(N['gdpy']))}. Lending rates, reserve cuts, exports and spending, updated monthly."), H, qas, ch, alt)


def main():
    te.g.OUT = ROOT
    D = json.load(open(os.path.join(ROOT, "data", "macro.json"), encoding="utf-8"))
    C = json.load(open(os.path.join(ROOT, "content", "macro.json"), encoding="utf-8"))
    out = []
    for lang in ("en", "zh"):
        P = Macro(lang, D, C)
        for f in (P.overview, P.money, P.moneygdp, P.ratepage, P.banks, P.inflation, P.gdp, P.debt, P.jobs, P.assets, P.china):
            out.append(f())
    print("wrote", len(out), "macro pages")
    return out


if __name__ == "__main__":
    main()
