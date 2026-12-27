# -*- coding: utf-8 -*-
"""The commodities section: /industry/commodities/ (overview) and its seven pages, + /zh/.

    python scripts/gen_industry_commodities.py

Reads data/commodities.json (update_commodities.py, twice a day) and content/commodities.json (kept by hand: USGS output
once a year, company lists, news). Shared parts are in sect_kit.py; the tile board, the yearly ranking and the converters
are in assets/zx/commodities.js.
"""
import bisect
import datetime as dt
import json
import os
import statistics

from sect_kit import ROOT, Sect, bars, ctl, faq, foot, head, pct, sec, svg, table, te, tiles

BASE = "/industry/commodities/"
# the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "silver.html", "Silver", "白银"), (BASE + "oil.html", "Oil", "石油"), (BASE + "gas.html", "Natural Gas", "天然气"), (BASE + "copper.html", "Copper", "铜"),
         (BASE + "metals.html", "Other Metals", "其他金属"), (BASE + "grains.html", "Grains", "粮食"), (BASE + "softs.html", "Coffee & Softs", "咖啡等软商品")]
# key: Chinese, English, unit in each, decimals, page, group
N = {"gold": ("黄金", "Gold", "美元/盎司", "an ounce", 0, "/gold/", "p"), "silver": ("白银", "Silver", "美元/盎司", "an ounce", 2, "silver", "p"), "platinum": ("铂金", "Platinum", "美元/盎司", "an ounce", 0, "metals", "p"), "palladium": ("钯金", "Palladium", "美元/盎司", "an ounce", 0, "metals", "p"),
     "wti": ("美国原油", "WTI crude", "美元/桶", "a barrel", 2, "oil", "e"), "brent": ("布伦特原油", "Brent crude", "美元/桶", "a barrel", 2, "oil", "e"), "gasoline": ("汽油", "Gasoline", "美元/加仑", "a gallon", 2, "oil", "e"), "diesel": ("柴油", "Diesel", "美元/加仑", "a gallon", 2, "oil", "e"), "natgas": ("天然气", "Natural gas", "美元/百万英热", "per million Btu", 2, "gas", "e"),
     "copper": ("铜", "Copper", "美元/磅", "a pound", 2, "copper", "m"), "aluminum": ("铝", "Aluminium", "美元/吨", "a tonne", 0, "metals", "m"), "steel": ("热轧钢", "US steel", "美元/短吨", "a short ton", 0, "metals", "m"),
     "corn": ("玉米", "Corn", "美元/蒲式耳", "a bushel", 2, "grains", "g"), "wheat": ("小麦", "Wheat", "美元/蒲式耳", "a bushel", 2, "grains", "g"), "soy": ("大豆", "Soybeans", "美元/蒲式耳", "a bushel", 2, "grains", "g"), "rice": ("大米", "Rice", "美元/英担", "per hundredweight", 2, "grains", "g"),
     "coffee": ("咖啡", "Coffee", "美元/磅", "a pound", 2, "softs", "s"), "cocoa": ("可可", "Cocoa", "美元/吨", "a tonne", 0, "softs", "s"), "sugar": ("原糖", "Sugar", "美分/磅", "cents a pound", 1, "softs", "s"), "cotton": ("棉花", "Cotton", "美分/磅", "cents a pound", 1, "softs", "s"),
     "oj": ("橙汁", "Orange juice", "美分/磅", "cents a pound", 0, "softs", "s"), "cattle": ("活牛", "Cattle", "美分/磅", "cents a pound", 0, "softs", "s"), "hogs": ("生猪", "Hogs", "美分/磅", "cents a pound", 0, "softs", "s")}
GR = [("e", "能源", "Energy"), ("p", "贵金属", "Precious metals"), ("m", "工业金属", "Industrial metals"), ("g", "粮食", "Grains"), ("s", "软商品和牲畜", "Softs and livestock")]
CENT = ("sugar", "cotton", "oj", "cattle", "hogs")
LAND = {"United States": "美国", "Saudi Arabia": "沙特", "Russia": "俄罗斯", "Canada": "加拿大", "Iran": "伊朗", "China": "中国", "Iraq": "伊拉克", "Brazil": "巴西", "India": "印度", "Japan": "日本", "United Arab Emirates": "阿联酋", "Kuwait": "科威特", "Mexico": "墨西哥", "Norway": "挪威", "Qatar": "卡塔尔", "Australia": "澳大利亚", "Algeria": "阿尔及利亚",
        "South Korea": "韩国", "Germany": "德国", "Indonesia": "印度尼西亚", "Argentina": "阿根廷", "European Union": "欧盟", "Ukraine": "乌克兰", "Egypt": "埃及", "Bangladesh": "孟加拉国", "Vietnam": "越南", "Thailand": "泰国", "Philippines": "菲律宾", "Paraguay": "巴拉圭", "Colombia": "哥伦比亚", "Ethiopia": "埃塞俄比亚", "Uganda": "乌干达", "Honduras": "洪都拉斯",
        "Pakistan": "巴基斯坦", "Turkey": "土耳其", "Burma": "缅甸", "Uruguay": "乌拉圭", "Kazakhstan": "哈萨克斯坦", "United Kingdom": "英国", "Korea, South": "韩国", "Peru": "秘鲁", "Guatemala": "危地马拉", "Iraq ": "伊拉克", "Turkmenistan": "土库曼斯坦", "Malaysia": "马来西亚", "Nigeria": "尼日利亚", "Morocco": "摩洛哥", "Uzbekistan": "乌兹别克斯坦", "Cambodia": "柬埔寨", "Cote d'Ivoire": "科特迪瓦", "Taiwan": "中国台湾", "Venezuela": "委内瑞拉", "South Africa": "南非", "Serbia": "塞尔维亚", "Mali": "马里", "Benin": "贝宁", "Greece": "希腊", "Switzerland": "瑞士", "Bolivia": "玻利维亚", "Myanmar": "缅甸", "Spain": "西班牙", "France": "法国"}
FULL = "January February March April May June July August September October November December".split()
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


class Com(Sect):
    base, pages, name, title = BASE, PAGES, "commodities", ("大宗商品", "Commodities")

    def __init__(self, lang, D, C):
        super().__init__(lang)
        self.D, self.C = D, C
        X = D["px"]
        self.R, self.wx, self.w, self.dx, self.dd = X["rows"], X["wx"], X["w"], X["dx"], X["d"]
        self.asof = X["day"]
        self.m, self.s = D["wb"]["m"], D["wb"]["s"]
        c = D["fred"]["cpi"]
        k0 = max(c)
        self.cpi = [c.get(x) or c.get(min(x, k0)) or c[k0] for x in self.m]
        self.cpin = c[k0]
        self.cny = X["cny"]
        self.rank = sorted(((r["ytd"], k) for k, r in self.R.items()), reverse=True)

    # ------------------------------------------------------------ words and figures
    def n(self, k):
        return N[k][0 if self.zh else 1]

    def low(self, k):
        """The name inside an English sentence."""
        return self.n(k) if self.zh or k in ("wti", "brent", "steel") else self.n(k).lower()

    def px(self, k, v=None, unit=False):
        z = N[k]
        v = self.R[k]["last"] if v is None else v
        t = f"{v:,.{z[4]}f}"
        if k in CENT:
            return t + (f" {z[2]}" if self.zh and unit else f"¢{' a pound' if unit else ''}" if not self.zh else " 美分")
        return (f"{t} {z[2]}" if unit else f"{t} 美元") if self.zh else f"${t}" + (f" {z[3]}" if unit else "")

    def land(self, c):
        return LAND.get(c, c) if self.zh else {"Korea, South": "South Korea", "Burma": "Myanmar"}.get(c, c)

    def mon(self, i):
        return f"{i + 1} 月" if self.zh else MON[i]

    def real(self, k, m=None):
        """Monthly averages in today's dollars, from 1960."""
        return [None if v is None else round(v * self.cpin / c, 4) for v, c in zip(self.s[k], self.cpi)]

    def ratio(self, a, b, f=1):
        """a over b: monthly averages to 2000-08, futures by week after that."""
        i = bisect.bisect_left(self.m, "2000-09")
        x = [m + "-15" for m, u, v in zip(self.m[:i], self.s[a], self.s[b]) if u and v]
        y = [round(u / v * f, 3) for u, v in zip(self.s[a][:i], self.s[b]) if u and v]
        for d, u, v in zip(self.wx, self.w[a], self.w[b]):
            if u and v and d > "2000-09":
                x.append(d)
                y.append(round(u / v * f, 3))
        return x, y

    # ------------------------------------------------------------ parts used on several pages
    def lead(self, k, ch, more=(), title=None, rng="r365", extra=""):
        """The price chart under the header: days for a year, weeks beyond."""
        T, R = self.T, self.R
        cols = "asvp"
        ks = [k, *more]
        n = sum(d >= (dt.date.fromisoformat(self.dx[-1]) - dt.timedelta(days=366)).isoformat() for d in self.dx)
        A = {}
        for v, x, src, on in (("y1", self.dx[-n:], self.dd, n), ("y5", self.wx, self.w, 261), ("all", self.wx, self.w, 9999)):
            A[v] = dict(x=x[-on:], s=[dict(n=self.n(q), c=cols[i], y=src[q][-on:], **({"fill": 1} if len(ks) == 1 else {})) for i, q in enumerate(ks)])
        r = R[k]
        ch["px"] = dict(t="line", f="d", num=[self.px(k), pct(r["ytd"]), T("今年，", "this year, ") + self.day(r["day"])], sub=(T("期货主力合约收盘价，", "Futures, front contract, ") + T(N[k][2], "$ " + N[k][3])), **A["y1"])
        return A, (f'<section class="tp">{ctl("px", [("y1", T("1 年", "1 year")), ("y5", T("5 年", "5 years")), ("all", T("2000 年以来", "Since 2000")), ("log", T("对数", "Log scale"))])}<h2 data-s="px">{title or T(f"{self.n(k)}价格走势", f"{self.n(k)} price")}</h2>{extra}'
                   + svg("px", title or self.n(k), bool(more), " tall") + "</section>")

    def season(self, k, ch, light=False, yrs=30):
        """Average change month by month, from monthly average prices."""
        T = self.T
        s = self.s[k]
        i0 = max(1, len(s) - yrs * 12)
        by = {i: [] for i in range(12)}
        for i in range(i0, len(s)):
            if s[i] and s[i - 1] and s[i] != s[i - 1]:                     # early prices are rounded: no change says nothing
                by[int(self.m[i][5:]) - 1].append((s[i] / s[i - 1] - 1) * 100)
        a = [statistics.median(by[i]) for i in range(12)]
        up = [sum(v > 0 for v in by[i]) / len(by[i]) * 100 for i in range(12)]
        b, w = max(range(12), key=lambda i: up[i]), min(range(12), key=lambda i: up[i])
        n = yrs
        ch["sea"] = dict(t="cols", f="p", lab=44, lf="p", l=[self.mon(i) for i in range(12)], s=[dict(n=T("上涨的年份占比", "years it rose"), c="v", y=[round(u) for u in up])], notes=[T(f"涨跌中位数 {pct(v, 1)}", f"median change {pct(v, 1)}") for v in a], hot=[b],
                         num=[f"{up[b]:.0f}%", T("上涨", "of years up"), T(f"胜率最高的月份：{self.mon(b)}", f"best month: {FULL[b]}")], sub=T(f"过去 {n} 年里，当月均价高于上个月的年份占比", f"Share of the last {n} years in which the average price rose from the month before"))
        return sec(T(f"季节性：{self.mon(b)}最常涨，{self.mon(w)}最常跌", f"The seasons: {FULL[b]} rises most often, {FULL[w]} least"),
                   T(f"过去 {n} 年里，{self.mon(b)}有 {up[b]:.0f}% 的年份上涨，{self.mon(w)}只有 {up[w]:.0f}%。50% 就和抛硬币一样，差得不多的月份别当规律。", f"Over {n} years {FULL[b]} was up {up[b]:.0f}% of the time and {FULL[w]} only {up[w]:.0f}%. At 50% it is a coin toss, so small differences mean nothing."),
                   svg("sea", T("季节性", "Seasonality")), "sea", light)

    def cot(self, k):
        """Funds' net position and where it stands since 2006 (0 to 100)."""
        v = [x for x in self.D["cot"]["k"][k]["net"] if x is not None]
        return v[-1], sum(x < v[-1] for x in v) / len(v) * 100, v[-2]

    def funds(self, k, ch, light=False):
        T = self.T
        c = self.D["cot"]
        y = c["k"][k]["net"]
        net, q, was = self.cot(k)
        i = next(i for i, v in enumerate(y) if v is not None)
        ch["cot"] = dict(t="line", f="k", rg=1826, x=c["d"][i:], s=[dict(n=T("基金净持仓（手）", "Funds, net contracts"), c="s", y=y[i:], fill=1, base=0)], marks=[[0, T("多空相等", "even")]], num=[f"{net:+,.0f}".replace("-", "−"), T("手", "contracts"), T("净多为正", "positive is long")], sub=T("管理资金的期货多单减空单，每周一期", "Managed money, longs minus shorts, weekly"))
        w = T("偏多" if q > 66 else "偏空" if q < 34 else "居中", "leaning long" if q > 66 else "leaning short" if q < 34 else "in the middle")
        return sec(T(f"基金的押注：{w}，2006 年以来只有 {min(q, 100 - q):.0f}% 的时候更{'看多' if q > 50 else '看空'}", f"How funds are placed: {w}; only {min(q, 100 - q):.0f}% of weeks since 2006 were more {'bullish' if q > 50 else 'bearish'}"),
                   T(f"截至 {self.day(c['d'][-1])}，基金净{'多' if net >= 0 else '空'} {abs(net):,} 手，比上一期{'增加' if net > was else '减少'} {abs(net - was):,} 手。押注太一边倒时，价格容易反过来走。",
                     f"On {self.day(c['d'][-1])} funds were net {'long' if net >= 0 else 'short'} {abs(net):,} contracts, {abs(net - was):,} {'more' if net > was else 'fewer'} than in the report before. Prices often turn when the bets are lopsided."),
                   ctl("cot", [("r365", T("1 年", "1 year")), ("r1826", T("5 年", "5 years")), ("r9999", T("2006 年以来", "Since 2006"))], 1).replace("cts", "cts lo") + svg("cot", T("基金净持仓", "Funds' position")), "cot", light)

    def realsec(self, k, ch, light=False):
        T = self.T
        r = self.real(k)
        i0 = next(i for i, v in enumerate(r) if v)
        now = self.R[k]["last"]
        j = max(range(i0, len(r)), key=lambda i: r[i] or 0)
        a10 = [v for v in r[i0:] if v]
        lower = sum(v < now for v in a10) / len(a10) * 100
        f0 = r[i0]
        ch["real"] = dict(t="line", f="d", x=[m + "-15" for m in self.m[i0:]] + [self.R[k]["day"]], s=[dict(n=T("扣除通胀", "In today's dollars"), c="a", y=[None if v is None else round(v, 3) for v in r[i0:]] + [now], fill=1), dict(n=T("当时的价格", "As it was"), c="g", y=self.s[k][i0:] + [now], w=1.6, last=False)],
                          num=[self.px(k), "", T(f"最贵是 {self.day(self.m[j])}的 {self.px(k, r[j])}", f"peak {self.px(k, r[j])} in {self.day(self.m[j])}")], sub=T("月均价，按美国物价折算成今天的美元", "Monthly averages, in today's dollars"))
        ch_ = (now / f0 - 1) * 100
        return sec(T(f"扣掉通胀，现在比 {self.m[i0][:4]} 年{'贵' if ch_ > 0 else '便宜'} {abs(ch_):.0f}%", f"After inflation it costs {abs(ch_):.0f}% {'more' if ch_ > 0 else 'less'} than in {self.m[i0][:4]}"),
                   T(f"折算成今天的美元，历史上最贵的是 {self.day(self.m[j])}，月均 {self.px(k, r[j])}。现在的价格比过去 {lower:.0f}% 的月份高。", f"In today's dollars the dearest month was {self.day(self.m[j])}, at {self.px(k, r[j])}. Today's price is above {lower:.0f}% of all months."),
                   ctl("real", [("lin", T("普通", "Linear")), ("log", T("对数", "Log"))]).replace("cts", "cts lo") + svg("real", T("扣除通胀的价格", "Real price"), True), "real", light)

    def conv(self, k, units, title, sub, price_label, extra=""):
        """Every unit the price is quoted in. units: (Chinese, English, how many of the quoted unit in one)."""
        T = self.T
        base = self.R[k]["last"] / (100 if k in CENT else 1)
        rows = "".join(f'<tr data-f="{f}"><td class="l">{T(z, e)}</td><td></td><td></td></tr>' for z, e, f in units)
        self.js = dict(conv=dict(px=base, cny=self.cny))
        return sec(title, sub, f'<div class="cv"><div class="cvi"><label>{price_label}<input id="cp" inputmode="decimal" value="{base:.4g}"></label><label>{T("数量", "How many")}<input id="cq" inputmode="decimal" value="1"></label><label>{T("1 美元兑人民币", "Yuan to the dollar")}<input id="cx" inputmode="decimal" value="{self.cny:.3f}"></label></div>'
                   f'<div class="tw"><table class="tb" id="ct"><thead><tr><th class="l">{T("单位", "Unit")}</th><th>{T("美元", "Dollars")}</th><th>{T("人民币", "Yuan")}</th></tr></thead><tbody>{rows}</tbody></table></div></div>{extra}', "conv", True)

    def shares(self, rows, unit=None, c="a", ten=None):
        """Bars of a country's share: (name, percent, small)."""
        m = max(r[1] for r in rows)
        return bars([(n, s, v / m, f"{v:.0f}%" if v >= 10 else f"{v:.1f}%", c) for n, v, s in rows])

    def usgs(self, k, cid, ch, c="a", light=False, title=None, sub=None):
        T = self.T
        U = self.C["usgs"][k]
        w = U["w"][0]
        rows = [(r[0 if self.zh else 1], r[2] / w * 100, T(f"储量够挖 {r[3] / r[2]:.0f} 年", f"{r[3] / r[2]:.0f} years of reserves") if len(r) > 3 and r[3] else "") for r in U["r"]]
        m = max(r[1] for r in rows)
        ch[cid] = dict(t="rows", r=[dict(n=n, s=s, v=v / m, t=f"{v:.0f}%", c=c) for n, v, s in rows], sub=T(f"{U.get('y') or self.C['usgs']['y']} 年产量占全球的比例，美国地质调查局估计", f"Share of world output in {self.C['usgs']['y']}, USGS estimates"), o=dict(val=70, lab=180))
        return sec(title, sub, self.shares(rows, c=c), cid, light)

    def group(self, *keys):
        return [g for g in self.C["stocks"] if g["key"] in keys]

    def fundrow(self, t):
        f = next(x for x in self.C["funds"] if x[0] == t)
        return f, self.D["stocks"]["funds"].get(t)

    def end(self, links, extra=""):
        T = self.T
        return foot(T(f"价格截至 {self.day(self.asof, 1)}，期货主力合约，换月时会有跳动。数据：雅虎财经、世界银行大宗商品价格数据（CC BY 4.0）、美国商品期货交易委员会、美国劳工统计局{extra and '、' + extra[0]}。",
                      f"Prices to {self.day(self.asof, 1)}, front futures contract, which jumps when it rolls. Data: Yahoo Finance, World Bank Commodity Price Data (CC BY 4.0), CFTC, BLS{extra and ', ' + extra[1]}."), links, self.zh)

    # ------------------------------------------------------------ one line for each page
    def says(self):
        T, R = self.T, self.R
        x, gs = self.ratio("gold", "silver")
        g = self.D["ngs"]
        P = self.D["psd"]["k"]
        su = lambda k: P[k]["s"][-1] / P[k]["u"][-1] * 100  # noqa: E731
        top = R["silver"]["top"]
        eu, us = self.s["gas_eu"][-1], self.s["natgas"][-1]
        cu = R["copper"]
        ct = cu["last"] * 2204.62262
        u = self.C["usgs"]
        self.f = dict(gs=gs[-1], eu=eu, us=us, ct=ct, su=su)
        two = lambda k: f"{self.px(k)}"  # noqa: E731
        return {
            "silver": (two("silver"), self.ytd("silver"), T(f"白银比 {self.day(top[0], 1)}的最高收盘价低 {(1 - R['silver']['last'] / top[1]) * 100:.0f}%。买一盎司黄金要 {gs[-1]:.0f} 盎司白银，1960 年以来的中位数是 {statistics.median(gs):.0f}。",
                                                            f"Silver is {(1 - R['silver']['last'] / top[1]) * 100:.0f}% below its record close of {self.day(top[0], 1)}. An ounce of gold buys {gs[-1]:.0f} ounces of silver, against a median of {statistics.median(gs):.0f} since 1960.")),
            "oil": (two("brent"), self.ytd("brent"), T(f"霍尔木兹海峡冲突让布伦特今年最高收到 {R['brent']['hi'][1]:.0f} 美元，现在 {R['brent']['last']:.0f} 美元。美国产全球 {self.D['owid']['prod']['top'][0][1]:.0f}% 的油，比沙特和俄罗斯都多。",
                                                         f"The Hormuz conflict took Brent to a close of ${R['brent']['hi'][1]:.0f}; it is ${R['brent']['last']:.0f} now. The US pumps {self.D['owid']['prod']['top'][0][1]:.0f}% of the world's oil, more than Saudi Arabia or Russia.")),
            "gas": (two("natgas"), self.ytd("natgas"), T(f"欧洲的天然气是美国的 {eu / us:.0f} 倍价钱。美国库存 {g['now']:,.0f} 十亿立方英尺，比五年平均多 {(g['now'] / g['avg'] - 1) * 100:.0f}%。",
                                                           f"Gas costs {eu / us:.0f} times as much in Europe as in the US. US storage holds {g['now']:,.0f} billion cubic feet, {(g['now'] / g['avg'] - 1) * 100:.0f}% above the five-year average.")),
            "copper": (two("copper"), self.ytd("copper"), T(f"铜价折合每吨 {ct:,.0f} 美元，比 {self.day(cu['top'][0])}的历史最高收盘价低 {(1 - cu['last'] / cu['top'][1]) * 100:.0f}%。智利、刚果（金）和秘鲁挖出全球 {sum(r[2] for r in u['copper']['r'][:3]) / u['copper']['w'][0] * 100:.0f}% 的铜，中国炼出 {u['copper']['ref'][0][2] / u['copper']['refw'] * 100:.0f}%。",
                                                              f"Copper is about ${ct:,.0f} a tonne, {(1 - cu['last'] / cu['top'][1]) * 100:.0f}% below its record close of {self.day(cu['top'][0])}. Chile, the DR Congo and Peru mine {sum(r[2] for r in u['copper']['r'][:3]) / u['copper']['w'][0] * 100:.0f}% of it; China refines {u['copper']['ref'][0][2] / u['copper']['refw'] * 100:.0f}%.")),
            "metals": (pct(R["steel"]["ytd"], 0), T("美国热轧钢，今年", "US steel this year"), T(f"钢涨、贵金属跌：铂金 {pct(R['platinum']['ytd'], 0)}，钯金 {pct(R['palladium']['ytd'], 0)}，铝 {pct(R['aluminum']['ytd'], 0)}。稀土、钴、镍的供应都集中在一个国家手里。",
                                                                                          f"Steel up, precious metals down: platinum {pct(R['platinum']['ytd'], 0)}, palladium {pct(R['palladium']['ytd'], 0)}, aluminium {pct(R['aluminum']['ytd'], 0)}. One country supplies most of the rare earths, cobalt and nickel.")),
            "grains": (pct(R["rice"]["ytd"], 0), T("大米，今年", "rice this year"), T(f"印度季风雨水不足，大米期货今年涨了 {R['rice']['ytd']:.0f}%。小麦 {pct(R['wheat']['ytd'], 0)}，玉米 {pct(R['corn']['ytd'], 0)}，大豆 {pct(R['soy']['ytd'], 0)}。玉米库存只够用 {su('corn') / 100 * 365:.0f} 天。",
                                                                                    f"After a weak monsoon in India, rice futures are up {R['rice']['ytd']:.0f}%. Wheat {pct(R['wheat']['ytd'], 0)}, corn {pct(R['corn']['ytd'], 0)}, soybeans {pct(R['soy']['ytd'], 0)}. The world holds {su('corn') / 100 * 365:.0f} days' worth of corn.")),
            "softs": (two("coffee"), self.ytd("coffee"), T(f"咖啡 {pct(R['coffee']['ytd'], 0)}，可可从 2024 年底的 1.17 万美元跌回 {R['cocoa']['last']:,.0f} 美元，棉花 {pct(R['cotton']['ytd'], 0)}，橙汁 {pct(R['oj']['ytd'], 0)}。",
                                                             f"Coffee {pct(R['coffee']['ytd'], 0)}. Cocoa is back at ${R['cocoa']['last']:,.0f} from $11,675 at the end of 2024. Cotton {pct(R['cotton']['ytd'], 0)}, orange juice {pct(R['oj']['ytd'], 0)}."))}

    def since(self, k):
        """The last time it cost more: '2020 年 6 月以来最高'."""
        r = self.R[k]
        d = next((d for d, v in zip(reversed(self.wx), reversed(self.w[k])) if v and v > r["last"] * 1.0001), None)
        if d is None:
            return self.T("是有记录以来最高", "a record")
        return self.T(f"{self.day(d[:7])}以来最高", f"the highest since {self.day(d[:7])}")

    def ytd(self, k):
        r = self.R[k]["ytd"]
        return self.T(f"今年 {pct(r, 0)}", f"{pct(r, 0)} this year")

    # ------------------------------------------------------------ overview
    def overview(self):
        T, R = self.T, self.R
        W = self.says()
        K = self.rank
        up = sum(v > 0 for v, _ in K)
        (bv, bk), (wv, wk) = K[0], K[-1]
        H = head(T("大宗商品", "Commodities"), T(f"今年 {len(K)} 种商品里 <b>{up}</b> 种上涨。涨得最多的是{self.n(bk)}，<b class='up'>{pct(bv, 0)}</b>；跌得最多的是{self.n(wk)}，<b class='dn'>{pct(wv, 0)}</b>。",
                                                    f"<b>{up}</b> of {len(K)} commodities are up this year. {self.n(bk)} did best, <b class='up'>{pct(bv, 0)}</b>, and {self.low(wk)} worst, <b class='dn'>{pct(wv, 0)}</b>."),
                 f"{up} / {len(K)}", T(f"种上涨，截至 {self.day(self.asof)}", f"up this year, to {self.day(self.asof)}"))
        # ---- the tiles
        n = 52
        P = {"w1": T("一周", "1 week"), "m1": T("一月", "1 month"), "ytd": T("今年", "This year"), "y1": T("一年", "1 year"), "y5": T("五年", "5 years"), "y10": T("十年", "10 years")}
        bd = ""
        for g, z, e in sorted(GR, key=lambda q: "empgs".index(q[0])):
            bd += f"<div style='--n:{sum(N[k][6] == g for k in N)}'><h3>{T(z, e)}</h3><div>"
            for k in sorted((k for k in N if N[k][6] == g), key=lambda k: -R[k]["ytd"]):
                s = [v for v in self.w[k][-n:] if v]
                lo, hi = min(s), max(s)
                pts = " ".join(f"{i / (len(s) - 1) * 100:.0f},{30 - (v - lo) / ((hi - lo) or 1) * 28:.1f}" for i, v in enumerate(s))
                pg = N[k][5]
                bd += f'<a data-k="{k}" href="{self.p}{pg if pg[0] == "/" else BASE + pg + ".html"}"><span>{self.n(k)}</span><b class="n"></b><small class="n">{self.px(k)}</small><svg viewBox="0 0 100 32" preserveAspectRatio="none" aria-hidden="true"><polyline points="{pts}"/></svg></a>'
            bd += "</div></div>"
        H += f'<section class="tp"><div class="cts"><div class="sg" id="per">' + "".join(f'<button type="button" data-v="{k}"{" class=on" if k == "ytd" else ""}>{v}</button>' for k, v in P.items()) + f'</div></div><h2 data-s="board">{T("一张图看涨跌", "All of them at a glance")}</h2><div class="bd" id="bd">{bd}</div></section>'
        js = dict(b={k: [R[k][q] for q in P] for k in N}, per=P, n={k: self.n(k) for k in N}, g=[[T(z, e), [k for k in N if N[k][6] == g]] for g, z, e in GR])
        H += self.entries(W)
        # ---- year by year
        ys = [str(y) for y in range(int(self.asof[:4]) - 9, int(self.asof[:4]) + 1)]
        Q = [k for k in N if k not in ("brent", "gasoline", "diesel", "hogs", "oj")]
        cols = {y: sorted(((R[k]["years"][y], k) for k in Q if y in R[k]["years"]), reverse=True) for y in ys}
        first = {y: c[0][1] for y, c in cols.items()}
        last = {y: c[-1][1] for y, c in cols.items()}
        flip = sum(1 for a, b in zip(ys, ys[1:]) if [k for _, k in cols[b]].index(first[a]) >= len(cols[b]) // 2)
        js["q"] = [[y, [[k, v] for v, k in cols[y]]] for y in ys]
        H += sec(T(f"每年谁最强：前一年的冠军，{len(ys) - 1} 次里有 {flip} 次第二年掉到后一半", f"Best to worst, year by year: last year's winner fell to the bottom half {flip} times in {len(ys) - 1}"),
                 T(f"每一列是一年，从涨得最多排到跌得最多。点任何一个商品，看它这些年排在哪里。{ys[-1]} 年截至 {self.day(self.asof)}。", f"Each column is a year, best at the top. Pick a commodity to follow it through the years. {ys[-1]} runs to {self.day(self.asof)}."), '<div class="qw"><div class="qt" id="qt"></div></div>', "quilt", True)
        # ---- after inflation
        ch, alt = {}, {}
        i70 = self.m.index("1970-01")
        rows = []
        for k in ("gold", "silver", "platinum", "brent", "copper", "aluminum", "corn", "soy", "rice", "coffee", "cocoa", "sugar", "cotton"):
            r = self.real(k)
            now = r[-1]
            a = [v for v in r[i70:i70 + 120] if v]
            rows.append((k, (now / (sum(a) / len(a)) - 1) * 100))
        rows.sort(key=lambda r: -r[1])
        dn = sum(v < 0 for _, v in rows)
        ch["inf"] = dict(t="cols", f="p", neg=1, lab=48, lf="p", l=[self.n(k) for k, _ in rows], s=[dict(n=T("比 1970 年代平均", "against the 1970s average"), c="v", y=[round(v, 0) for _, v in rows])], num=[f"{dn} / {len(rows)}", T("更便宜", "cheaper"), T("扣除通胀，和 1970 年代平均比", "after inflation, against the 1970s")], sub=T(f"{self.day(self.m[-1])}均价，按美国物价折算后和 1970 年代平均价相比", f"Average price in {self.day(self.m[-1])} against the 1970s average, in constant dollars"))
        H += sec(T(f"扣掉通胀，{len(rows)} 种里有 {dn} 种比 1970 年代便宜", f"After inflation, {dn} of {len(rows)} are cheaper than in the 1970s"),
                 T("农产品长期跑输物价，因为单产一直在提高；黄金多挖不出来，所以跑赢了。长期拿着商品，不等于能抗通胀。", "Farm goods lose to inflation over decades because yields keep rising; gold mines have no such gains. Holding commodities for the long run is not the same as beating inflation."), svg("inf", T("和 1970 年代比", "Against the 1970s"), False, " tall"), "inf")
        # ---- ratios
        A = {}
        for v, a, b, f, tz, te_ in (("gs", "gold", "silver", 1, "一盎司黄金能换多少盎司白银", "Ounces of silver an ounce of gold buys"), ("go", "gold", "wti", 1, "一盎司黄金能换多少桶原油", "Barrels of oil an ounce of gold buys"), ("cg", "copper", "gold", 2204.62262, "一吨铜能换多少盎司黄金，经济好的时候偏高", "Ounces of gold a tonne of copper buys; higher in good times")):
            x, y = self.ratio(a, b, f)
            md = statistics.median(y)
            A[v] = dict(x=x, s=[dict(n=T(tz, te_), c="a", y=[round(q, 1) for q in y], fill=1)], marks=[[round(md, 1), T(f"中位数 {md:.0f}" if md >= 10 else f"中位数 {md:.1f}", f"median {md:.0f}" if md >= 10 else f"median {md:.1f}")]], num=[f"{y[-1]:.0f}" if y[-1] >= 10 else f"{y[-1]:.1f}", "", T("现在", "now")], sub=T(tz + "，1960 年以来", te_ + ", since 1960").replace("以来，", "，"))
        alt["rt"] = A
        ch["rt"] = dict(t="line", f="n", **A["gs"])
        g0, g1 = A["gs"]["s"][0]["y"][-1], A["go"]["s"][0]["y"][-1]
        H += sec(T(f"比价：一盎司黄金换 {g0:.0f} 盎司银，或 {g1:.0f} 桶油", f"Ratios: an ounce of gold buys {g0:.0f} ounces of silver or {g1:.0f} barrels of oil"), A["gs"]["sub"], ctl("rt", [("gs", T("金银比", "Gold / silver")), ("go", T("金油比", "Gold / oil")), ("cg", T("铜金比", "Copper / gold"))]).replace("cts", "cts lo") + svg("rt", T("比价", "Ratio")), "rt", True)
        # ---- funds against the commodity
        fr = []
        for t in ("GLD", "SLV", "CPER", "USO", "UNG", "CORN", "WEAT", "SOYB"):
            f, r = self.fundrow(t)
            if r and r.get("c") and r["y10"] is not None and r["c"]["y10"] is not None:
                fr.append((t, f, r))
        ug = next(r for t, _, r in fr if t == "UNG")
        us = next(r for t, _, r in fr if t == "USO")
        ch["etf"] = dict(t="cols", f="p", l=[f"{t}" for t, _, _ in fr], s=[dict(n=T("商品本身", "The commodity"), c="g", y=[r["c"]["y10"] for _, _, r in fr]), dict(n=T("买基金拿到的", "The fund"), c="a", y=[r["y10"] for _, _, r in fr])], notes=[f[2 if self.zh else 3] for _, f, _ in fr], num=[pct(ug["y10"], 0), "UNG", T(f"同期天然气 {pct(ug['c']['y10'], 0)}", f"while gas moved {pct(ug['c']['y10'], 0)}")], sub=T("过去十年涨跌，基金含分红", "Change over ten years, funds with dividends"))
        H += sec(T(f"买基金不等于买商品：十年里天然气 {pct(ug['c']['y10'], 0)}，UNG {pct(ug['y10'], 0)}", f"A fund is not the commodity: gas moved {pct(ug['c']['y10'], 0)} in ten years, UNG {pct(ug['y10'], 0)}"),
                 T(f"拿实物的基金（GLD、SLV）跟得很紧。拿期货的基金每月要把快到期的合约换成下个月的，下个月更贵就每月亏一点，更便宜就每月赚一点。今年油价紧张，近月比远月贵，USO 涨 {us['ytd']:.0f}%，比油价的 {us['c']['ytd']:.0f}% 还多。",
                   f"Funds that hold metal (GLD, SLV) track it closely. Funds that hold futures must swap each expiring contract for the next: a small loss every month when the next costs more, a small gain when it costs less. This year near oil was dearer than far oil, so USO gained {us['ytd']:.0f}% against {us['c']['ytd']:.0f}% for crude."), svg("etf", T("基金和商品", "Funds and commodities"), True, " tall"), "etf")
        # ---- what funds are betting on
        cs = sorted(((self.cot(k)[1], k) for k in self.D["cot"]["k"]), reverse=True)
        cr = [(self.n(k), T(f"净{'多' if self.cot(k)[0] >= 0 else '空'} {abs(self.cot(k)[0]):,} 手", f"net {'long' if self.cot(k)[0] >= 0 else 'short'} {abs(self.cot(k)[0]):,}"), q / 100, f"{q:.0f}", "s" if q > 66 else "p" if q < 34 else "g") for q, k in cs]
        ch["bet"] = dict(t="rows", r=[dict(n=r[0], s=r[1], v=r[2], t=r[3], c=r[4]) for r in (cr if len(cr) < 13 else cr[:12])], sub=T("0 是 2006 年以来最看空，100 是最看多", "0 is the most bearish since 2006, 100 the most bullish"), o=dict(val=60, lab=190))
        H += sec(T(f"基金最看多{cr[0][0]}，最看空{cr[-1][0]}", f"Funds are most bullish on {self.low(cs[0][1])}, most bearish on {self.low(cs[-1][1])}"), T(f"把每种商品现在的净持仓放进 2006 年以来的每一周里排位，100 是最看多。截至 {self.day(self.D['cot']['d'][-1])}。", f"Each commodity's net position ranked against every week since 2006; 100 is the most bullish. To {self.day(self.D['cot']['d'][-1])}."), bars(cr), "bet", True)
        news = sorted(sum((self.C["news"][k] for k in self.C["news"]), []), key=lambda r: r["date"], reverse=True)[:7]
        H += self.two((T("最近发生的事", "What just happened"), self.news(news)), (T("接下来看什么", "What comes next"), self.news([r for r in self.C["next"] if r["date"] >= self.asof[:len(r["date"])]])), False)
        qas = [(T("今年涨得最多的大宗商品是什么？", "Which commodity rose most this year?"), T(f"截至 {self.day(self.asof, 1)}，{self.n(bk)}涨 {bv:.0f}%，其次是{self.n(K[1][1])}（{pct(K[1][0], 0)}）和{self.n(K[2][1])}（{pct(K[2][0], 0)}）。", f"To {self.day(self.asof, 1)}, {self.low(bk)} with {pct(bv, 0)}, then {self.low(K[1][1])} ({pct(K[1][0], 0)}) and {self.low(K[2][1])} ({pct(K[2][0], 0)}).")),
               (T("普通人怎么买大宗商品？", "How can individuals buy commodities?"), T("大多数人通过基金或相关公司的股票。黄金、白银基金拿的是实物，跟得最紧；原油、天然气、农产品基金拿的是期货，长期可能和商品价格差很远。", "Mostly through funds or the shares of producers. Gold and silver funds hold metal and track it closely; oil, gas and farm funds hold futures and can drift far from the price.")),
               (T("金银比是多少？", "What is the gold-silver ratio?"), T(f"现在是 {g0:.0f}，也就是一盎司黄金的价钱能买 {g0:.0f} 盎司白银。1960 年以来的中位数是 {statistics.median(A['gs']['s'][0]['y']):.0f}。", f"{g0:.0f} now: an ounce of gold costs as much as {g0:.0f} ounces of silver. The median since 1960 is {statistics.median(A['gs']['s'][0]['y']):.0f}.")),
               (T("大宗商品能抗通胀吗？", "Do commodities protect against inflation?"), T(f"短期油价暴涨时能，长期不一定。扣掉通胀后，{len(rows)} 种主要商品里有 {dn} 种比 1970 年代便宜。", f"Sometimes, when oil jumps; over decades, not reliably. After inflation {dn} of {len(rows)} main commodities are cheaper than in the 1970s."))]
        H += faq(qas, self.zh) + self.end([("/gold/", T("黄金板块", "Gold")), ("/returns/", T("大类资产排行", "Asset returns")), ("/industry/power/", T("电力", "Power"))])
        return self.write(BASE, T("大宗商品价格：黄金、白银、石油、铜、粮食今年涨跌和历年排名", "Commodity prices: gold, silver, oil, copper and grains this year and by year"),
                          T(f"{len(K)} 种大宗商品今年涨跌：{self.n(bk)} {pct(bv, 0)}，{self.n(wk)} {pct(wv, 0)}。历年涨跌排名、扣除通胀后的价格、金银比、基金持仓，每天更新。", f"{len(K)} commodities this year: {self.low(bk)} {pct(bv, 0)}, {self.low(wk)} {pct(wv, 0)}. Rankings by year, prices after inflation, the gold-silver ratio and funds' positions, updated daily."), H, qas, ch, alt, js)

    # ------------------------------------------------------------ silver
    def silver(self):
        T, R = self.T, self.R
        W = self.says()
        r = R["silver"]
        x, gs = self.ratio("gold", "silver")
        md = statistics.median(gs)
        ch, alt = {}, {}
        H = head(T("白银", "Silver"), T(f"白银每盎司 <b>{r['last']:.2f} 美元</b>，今年 <b class='dn'>{pct(r['ytd'])}</b>。1 月 26 日收在 {r['top'][1]:.0f} 美元的历史最高，之后跌掉六成。" if r["top"][0] == "2026-01-26" and r["last"] / r["top"][1] < .42 else f"白银每盎司 <b>{r['last']:.2f} 美元</b>，今年 <b>{pct(r['ytd'])}</b>，比历史最高收盘价低 {(1 - r['last'] / r['top'][1]) * 100:.0f}%。",
                                          f"Silver is <b>${r['last']:.2f}</b> an ounce, <b class='{te.cls(r['ytd'])}'>{pct(r['ytd'])}</b> this year and {(1 - r['last'] / r['top'][1]) * 100:.0f}% below its record close of ${r['top'][1]:.0f} on {self.day(r['top'][0], 1)}."),
                 f"${r['last']:.2f}", T(f"每盎司，{self.day(r['day'])}", f"an ounce, {self.day(r['day'])}"))
        A, h = self.lead("silver", ch, title=T("白银价格走势", "Silver price"))
        alt["px"] = A
        H += h
        lo, hi = gs.index(min(gs)), gs.index(max(gs))
        q = sum(v < gs[-1] for v in gs) / len(gs) * 100
        fair = R["gold"]["last"] / md
        ch["gsr"] = dict(t="line", f="n", x=x, s=[dict(n=T("金银比", "Gold-silver ratio"), c="a", y=[round(v, 1) for v in gs], fill=1)], marks=[[round(md, 1), T(f"中位数 {md:.0f}", f"median {md:.0f}")]], num=[f"{gs[-1]:.0f}", "", T("现在", "now")], sub=T("一盎司黄金能换多少盎司白银，1960 年以来", "Ounces of silver an ounce of gold buys, since 1960"))
        H += sec(T(f"金银比 {gs[-1]:.0f}，比过去 {q:.0f}% 的时候高", f"The gold-silver ratio is {gs[-1]:.0f}, higher than {q:.0f}% of the time"),
                 T(f"数字越大，银相对金越便宜。最低是 {self.day(x[lo][:7])}的 {gs[lo]:.0f}，最高是 {self.day(x[hi][:7])}的 {gs[hi]:.0f}。如果回到中位数 {md:.0f}、金价不变，银价会是 {fair:.0f} 美元；但这个比值几十年来一直在往上走，不会自动回去。",
                   f"The higher the number, the cheaper silver is against gold. It ranged from {gs[lo]:.0f} in {self.day(x[lo][:7])} to {gs[hi]:.0f} in {self.day(x[hi][:7])}. Back at the median of {md:.0f}, with gold unchanged, silver would cost ${fair:.0f}; but the ratio has drifted up for decades and nothing forces it back."),
                 ctl("gsr", [("r1826", T("5 年", "5 years")), ("r9499", T("2000 年以来", "Since 2000")), ("r99999", T("1960 年以来", "Since 1960"))], 2).replace("cts", "cts lo") + svg("gsr", T("金银比", "Gold-silver ratio")), "gsr", True)
        H += self.realsec("silver", ch)
        # big falls, from monthly averages
        s = [(m, v) for m, v in zip(self.m, self.s["silver"]) if v]
        H += self.falls("silver", s, True)
        oz = 31.1034768
        coins = [("美国鹰洋银币 1 盎司", "American Silver Eagle, 1 oz", 1, ""), ("熊猫银币 30 克", "Chinese Panda, 30 g", 30 / oz * .999, ""), ("摩根银元、和平银元", "Morgan or Peace dollar", .7734, "90%"), ("美国 1964 年及以前的 25 美分", "US quarter, 1964 or earlier", .18084, "90%"), ("美国 1964 年及以前的 10 美分", "US dime, 1964 or earlier", .07234, "90%"), ("面值 1 美元的老银角子", "$1 face value of old US silver coins", .7234, "90%"), ("袁大头（含银约 23.9 克）", "Chinese Yuan Shikai dollar, about 23.9 g of silver", 23.9 / oz, ""), ("925 银首饰 100 克", "100 g of sterling silver", 92.5 / oz, "92.5%")]
        H += self.conv("silver", [("盎司（31.10 克）", "Troy ounce (31.10 g)", 1), ("克", "Gram", 1 / oz), ("两（50 克）", "Chinese liang (50 g)", 50 / oz), ("公斤", "Kilogram", 1000 / oz), *[(f"{z}{'，含银 ' + p if p else ''}", f"{e}{', ' + p + ' silver' if p else ''}", round(o, 5)) for z, e, o, p in coins]],
                       T("算一算：手里的银值多少钱", "What your silver is worth"), T("改价格或数量，每一行跟着变。这里只算银本身的价钱：买的时候要加工费，卖的时候会打折，有收藏价值的银币可能贵得多。", "Change the price or the quantity. This is the value of the metal only: shops charge more, buy back for less, and collectable coins can be worth far more."), T("银价，美元/盎司", "Silver, $ an ounce"))
        U = self.C["usgs"]["silver"]
        H += self.usgs("silver", "out", ch, "s", False, T(f"墨西哥挖出全球 {U['r'][0][2] / U['w'][0] * 100:.0f}% 的银，大部分银是顺带挖出来的", f"Mexico mines {U['r'][0][2] / U['w'][0] * 100:.0f}% of the world's silver, and most silver is a by-product"),
                       T(f"{self.C['usgs']['y']} 年全球矿产银约 {U['w'][0]:,} 吨，已探明储量 {U['w'][1] / 1e4:.0f} 万吨。三分之二以上来自铅锌矿、铜矿和金矿，银价涨了，产量也很难跟着涨。", f"World mines produced about {U['w'][0]:,} tonnes in {self.C['usgs']['y']}, against reserves of {U['w'][1]:,}. More than two-thirds comes out of lead-zinc, copper and gold mines, so output barely responds to the silver price."))
        us = [("电子电器", "Electronics", 25, "s"), ("其他工业和摄影", "Other industry and photography", 19, "s"), ("银条投资", "Bars", 18, "a"), ("光伏", "Solar cells", 15, "s"), ("银币和奖章", "Coins and medals", 14, "a"), ("首饰银器", "Jewellery and silverware", 6, "p"), ("焊料", "Solder", 3, "s")]
        ch["use"] = dict(t="rows", r=[dict(n=T(z, e), v=v / 25, t=f"{v}%", c=c) for z, e, v, c in us], sub=T("2025 年美国白银用途，美国地质调查局", "Uses of silver in the US, 2025, USGS"), o=dict(val=60, lab=220))
        ind = sum(v for _, _, v, c in us if c == "s")
        H += sec(T(f"白银更像工业金属：美国 {ind}% 用在工业上", f"More industrial than precious: {ind}% of US silver goes to industry"), T("所以经济不好时，银比金跌得多；AI、光伏、电动车热的时候，又比金涨得多。", "That is why silver falls further than gold when the economy weakens and rises more when solar, electronics and electric cars boom."), bars([(T(z, e), "", v / 25, f"{v}%", c) for z, e, v, c in us]), "use", True)
        H += self.season("silver", ch) + self.funds("silver", ch, True)
        f, sl = self.fundrow("SLV")
        g = self.group("silver")
        H += self.stocktable(g, self.D["stocks"]["rows"], "stk", T(f"银矿股：今年和银价一起跌", "Silver miners fell with the metal") if r["ytd"] < 0 else T("银矿股", "Silver miners"), T(f"实物白银基金 SLV 今年 {pct(sl['ytd'], 0)}，银价 {pct(r['ytd'], 0)}。{g[0]['zd']}，股价还受成本和开采地影响。", f"The SLV fund, which holds bars, is {pct(sl['ytd'], 0)} this year against {pct(r['ytd'], 0)} for silver. Miners: {g[0]['ed']}; costs and location matter too."), False, ch)
        H += self.newsec("silver", True)
        qas = [(T("白银历史最高价是多少？", "What is silver's record price?"), T(f"期货最高收盘价是 {r['top'][1]:.2f} 美元（{self.day(r['top'][0], 1)}），现货盘中到过 121.65 美元（2026 年 1 月 29 日）。", f"The highest futures close is ${r['top'][1]:.2f} on {self.day(r['top'][0], 1)}; spot touched $121.65 on January 29, 2026.")),
               (T("一克白银多少钱？", "How much is a gram of silver?"), T(f"按 {self.day(r['day'])}的价格，每克约 {r['last'] / oz * self.cny:.2f} 元人民币，或 {r['last'] / oz:.2f} 美元。", f"About ${r['last'] / oz:.2f} at the {self.day(r['day'])} price, or {r['last'] / oz * self.cny:.2f} yuan.")),
               (T("为什么白银比黄金波动大？", "Why does silver swing more than gold?"), T("市场小得多，而且一半以上需求来自工业。钱涌进来或撤出去时，价格动得更厉害。", "The market is far smaller and over half the demand is industrial, so money moving in or out shifts the price more."))]
        H += faq(qas, self.zh) + self.end([("/gold/", T("黄金板块", "Gold")), (BASE + "metals.html", T("铂金、钯金和其他金属", "Platinum, palladium and more")), ("/etf/SLV.html", T("SLV 基金页", "SLV fund page"))], ("美国地质调查局", "USGS"))
        return self.write(BASE + "silver.html", T("白银价格、金银比、银币换算和银矿股", "Silver price, gold-silver ratio, melt value and silver miners"),
                          T(f"白银每盎司 {r['last']:.2f} 美元，今年 {pct(r['ytd'], 0)}；金银比 {gs[-1]:.0f}。历史走势、扣除通胀的价格、每克和银币换算、产量、用途、季节性和银矿股。", f"Silver is ${r['last']:.2f} an ounce, {pct(r['ytd'], 0)} this year; the gold-silver ratio is {gs[-1]:.0f}. History, real price, melt value by coin and gram, supply, uses, seasons and miners."), H, qas, ch, alt, self.js)

    def newsec(self, k, light=False):
        return sec(self.T("最近发生的事", "What just happened"), "", self.news(self.C["news"][k]), None, light)

    def falls(self, k, s, light, cut=.45):
        """Falls of more than `cut` from a monthly high, until that high was passed."""
        T = self.T
        out, top, low = [], 0, 0
        for i, (_, v) in enumerate([*s, (None, None)]):
            if v is None or v >= s[top][1]:
                if low > top and s[low][1] / s[top][1] <= 1 - cut:
                    out.append((s[top], s[low], s[i][0] if v is not None else None))
                top = low = i if v is not None else top
            elif v < s[low][1]:
                low = i
        # inside a long hole from one record, later highs count too
        rows = []
        for (d0, a), (d1, b), rec in out:
            y = (int(rec[:4]) - int(d0[:4])) if rec else None
            rows.append([f"{self.day(d0)}", self.px(k, a), self.day(d1), self.px(k, b), self.col((b / a - 1) * 100), T(f"{self.day(rec)}，等了 {y} 年", f"{self.day(rec)}, {y} years") if rec else T("还没有", "not yet")])
        lg = max((int(r[5].split("等了 ")[1].split(" ")[0]) if self.zh else int(r[5].split(", ")[-1].split(" ")[0]) for r in rows if ("等了" in r[5] or "years" in r[5])), default=0)
        return sec(T(f"从高点跌掉近一半以上的几次：最久等了 {lg} 年才回来", f"Falls of nearly half or more: the longest wait for a new high was {lg} years"), T("按月均价算。", "On monthly averages."),
                   table([T("高点", "High"), T("月均价", "Average"), T("低点", "Low"), T("月均价", "Average"), T("跌幅", "Fall"), T("再创新高", "Next new high")], rows), None, light)

    # ------------------------------------------------------------ oil
    def oil(self):
        T, R = self.T, self.R
        b, w = R["brent"], R["wti"]
        ch, alt = {}, {}
        H = head(T("石油", "Oil"), T(f"布伦特每桶 <b>{b['last']:.2f} 美元</b>，今年 <b class='{te.cls(b['ytd'])}'>{pct(b['ytd'])}</b>；美国原油 {w['last']:.2f} 美元。伊朗战争和霍尔木兹海峡受阻把油价在 {self.day(b['hi'][0])}推到 {b['hi'][1]:.0f} 美元，2027 年的问题变成会不会供应过剩。",
                                       f"Brent is <b>${b['last']:.2f}</b> a barrel, <b class='{te.cls(b['ytd'])}'>{pct(b['ytd'])}</b> this year; US crude is ${w['last']:.2f}. War with Iran and trouble in the Strait of Hormuz took it to ${b['hi'][1]:.0f} on {self.day(b['hi'][0])}. For 2027 the question is a glut."),
                 f"${b['last']:.2f}", T(f"布伦特每桶，{self.day(b['day'])}", f"Brent, a barrel, {self.day(b['day'])}"))
        A, h = self.lead("brent", ch, ("wti",), T("油价走势", "Oil prices"))
        alt["px"] = A
        H += h
        H += self.two((T("2026 年发生了什么", "What happened in 2026"), self.news(self.C["news"]["oil"])), (T("2027 年看什么", "What to watch in 2027"), '<div class="pts">' + "".join(f"<h3>{x}</h3><p>{y}</p>" for x, y in (
            (T("海峡通不通", "The strait"), T("战前全球约五分之一的石油从霍尔木兹海峡运出。油轮还在遇袭，海湾国家改走陆上管道和海上转运。", "Before the war about a fifth of the world's oil left through Hormuz. Tankers are still being hit, and Gulf producers use pipelines and ship-to-ship transfers instead.")),
            (T("会不会过剩", "A glut"), T("美国能源信息署假设中东产量在二季度末恢复，预计上半年全球库存每天增加 340 万桶，布伦特全年平均 85 美元。国际能源署也预计过剩。", "The EIA assumes Middle East output is back by the end of the second quarter, with stocks building by 3.4 million barrels a day in the first half and Brent averaging $85. The IEA also expects a surplus.")),
            (T("美国页岩油", "US shale"), T("美国是最大产油国，油价高时会加大钻井，但从钻井到出油要半年左右。", "The US is the largest producer and drills more when prices are high, though new wells take about half a year."))))
            + "</div>"))
        # ---- shocks, in monthly averages
        s = dict(zip(self.m, self.s["brent"]))
        ms = self.m
        rows, lag = [], []
        for m0, z, e in (("1973-09", "阿拉伯石油禁运", "Arab embargo"), ("1978-12", "伊朗革命", "Iranian revolution"), ("1990-07", "伊拉克入侵科威特", "Iraq invades Kuwait"), ("2007-01", "需求暴涨，随后金融危机", "Demand boom, then the crash"), ("2022-01", "俄乌战争", "War in Ukraine"), ("2026-02", "霍尔木兹危机", "Hormuz crisis")):
            i = ms.index(m0)
            a = s[m0]
            win = range(i, min(i + 20, len(ms)))
            j = max(win, key=lambda q: s[ms[q]])
            back = next((q for q in range(j, len(ms)) if s[ms[q]] <= a * 1.2), None)
            lag.append((e, back and back - j))
            rows.append([T(z, e), self.day(m0), f"${a:,.0f}", f"${s[ms[j]]:,.0f}", pct((s[ms[j]] / a - 1) * 100, 0), T(f"{j - i} 个月", f"{j - i} months"), (T(f"{back - j} 个月", f"{back - j} months") if back - j < 24 else T(f"{(back - j) / 12:.0f} 年", f"{(back - j) / 12:.0f} years")) if back else (T("没有回去过", "never") if m0 < "2000" else T("还没有", "not yet"))])
        H += sec(T("六次石油危机：涨得快，回落有快有慢", "Six oil shocks: up fast, back down at very different speeds"), T("布伦特现货月均价，危机时现货会比期货更贵。最后一列是从高点回到危机前价格（加两成以内）用了多久。", "Brent for prompt delivery, monthly averages; in a crisis it costs more than futures. The last column is the time from the peak until the price was within a fifth of where it started."),
                 table([T("事件", "Event"), T("之前", "Before"), T("价格", "Price"), T("最高", "Peak"), T("涨幅", "Rise"), T("多久到顶", "To the peak"), T("多久回落", "To come back")], rows))
        H += self.realsec("brent", ch, True)
        # ---- who
        O = self.D["owid"]
        P, U = O["prod"], O["use"]
        ch["who"] = dict(t="line", f="p", yr=1, x=[f"{y}-01-01" for y in P["ys"] if y >= 1990], s=[dict(n=self.land(c), c=k, y=P["s"][c][-sum(y >= 1990 for y in P["ys"]):]) for c, k in zip(list(P["s"])[:3], "asp")], num=[f"{P['top'][0][1]:.0f}%", "", T(f"美国，{P['y']} 年", f"United States, {P['y']}")], sub=T("石油产量占全球的比例", "Share of world oil output"))
        H += sec(T(f"美国产全球 {P['top'][0][1]:.0f}% 的石油，十年前是 {P['top'][0][2]:.0f}%", f"The US pumps {P['top'][0][1]:.0f}% of the world's oil, up from {P['top'][0][2]:.0f}% ten years ago"), T("页岩油让美国从 2017 年起超过沙特和俄罗斯。", "Shale took it past Saudi Arabia and Russia for good after 2017."), svg("who", T("产量占比", "Share of output"), True)
                 + '<div class="tw2 gap"><div><h3>' + T("谁在产", "Who produces") + "</h3>" + self.shares([(self.land(c), v, T(f"十年前 {o:.1f}%", f"{o:.1f}% ten years ago")) for c, v, o in P["top"][:8]]) + "</div><div><h3>" + T("谁在用", "Who uses it") + "</h3>" + self.shares([(self.land(c), v, T(f"十年前 {o:.1f}%", f"{o:.1f}% ten years ago")) for c, v, o in U["top"][:8]], c="v") + "</div></div>", "who")
        # ---- the pump
        gd, gv = self.D["fred"]["gas"]
        wk = dict(zip(self.wx, self.w["wti"]))
        wd = sorted(wk)
        X, Y1, Y2 = [], [], []
        for d, v in zip(gd, gv):
            i = bisect.bisect_right(wd, d) - 1
            if i >= 0 and wk[wd[i]]:
                X.append(d)
                Y1.append(v)
                Y2.append(round(wk[wd[i]] / 42, 3))
        ch["gas"] = dict(t="line", f="d", rg=1826, x=X, s=[dict(n=T("加油站汽油", "Gasoline at the pump"), c="a", y=Y1), dict(n=T("其中的原油成本", "Crude in it"), c="g", y=Y2, fill=1)], num=[f"${Y1[-1]:.2f}", T("每加仑", "a gallon"), self.day(X[-1])], sub=T("全美平均零售价，和一加仑原油的价钱（一桶 42 加仑）", "US average retail price, and the price of a gallon of crude (42 to the barrel)"))
        pk = max(range(len(Y1)), key=lambda i: Y1[i])
        yr = next(v for d, v in zip(X, Y1) if d >= self.asof[:4] + "-01-01")
        H += sec(T(f"美国油站：每加仑 {Y1[-1]:.2f} 美元，今年 {pct((Y1[-1] / yr - 1) * 100, 0)}", f"At US pumps: ${Y1[-1]:.2f} a gallon, {pct((Y1[-1] / yr - 1) * 100, 0)} this year"), T(f"其中约 {Y2[-1] / Y1[-1] * 100:.0f}% 是原油，其余是炼油、运输、税和加油站的利润。最贵的一周是 {self.day(X[pk], 1)}，{Y1[pk]:.2f} 美元。原油每变 10 美元，一加仑汽油大约变 24 美分。", f"About {Y2[-1] / Y1[-1] * 100:.0f}% of that is crude; refining, transport, tax and the station make up the rest. The dearest week was {self.day(X[pk], 1)}, at ${Y1[pk]:.2f}. Every $10 on a barrel is about 24 cents on a gallon."),
                 ctl("gas", [("r365", T("1 年", "1 year")), ("r1826", T("5 年", "5 years")), ("r9999", T("2000 年以来", "Since 2000"))], 1).replace("cts", "cts lo") + svg("gas", T("汽油和原油", "Gasoline and crude"), True), "gas", True)
        # ---- ways to own it
        us, bn, xl = (self.fundrow(t)[1] for t in ("USO", "BNO", "XLE"))
        H += sec(T(f"怎么买石油：USO 今年 {pct(us['ytd'], 0)}，但十年只有 {pct(us['y10'], 0)}", f"Ways to own oil: USO is {pct(us['ytd'], 0)} this year but {pct(us['y10'], 0)} in ten"),
                 T("USO 和 BNO 拿的是期货，每月换合约。油价长期平淡时，换合约会慢慢亏钱；今年近月最贵，换合约反而赚钱。石油公司的股票不直接跟油价，但有分红。", "USO and BNO hold futures and swap them every month. In dull years that slowly loses money; this year near oil was dearest, so it earned some. Oil company shares follow oil loosely but pay dividends."),
                 table([T("", ""), T("今年", "This year"), T("五年", "5 years"), T("十年", "10 years")], [[T("美国原油", "US crude"), *(self.col(w[k]) for k in ("ytd", "y5", "y10"))]] + [[f"{t}<small>{z if self.zh else e}</small>", *(self.col(r[k]) for k in ("ytd", "y5", "y10"))] for t, z, e, r in (("USO", "美国原油期货基金", "US crude futures", us), ("BNO", "布伦特期货基金", "Brent futures", bn), ("XLE", "美国能源股基金，含分红", "US energy shares, with dividends", xl))]).replace('class="tb"', 'class="tb stt"'))
        H += self.season("brent", ch, True) + self.funds("wti", ch)
        H += self.stocktable(self.group("oil"), self.D["stocks"]["rows"], "stk", T("石油股", "Oil shares"), T("大公司既开采又炼油卖油，油价跌时炼油能补一点；只做开采的公司跟油价更紧。", "The majors also refine and sell, which cushions falls; pure producers follow the price more closely."), True, ch)
        H += self.conv("brent", [("桶（42 加仑，约 159 升）", "Barrel (42 gallons, 159 litres)", 1), ("升", "Litre", 1 / 158.987), ("美国加仑", "US gallon", 1 / 42), ("吨（约 7.33 桶）", "Tonne (about 7.33 barrels)", 7.33)], T("一桶油换算", "Converting a barrel"), T("一桶是 42 美国加仑，约 159 升。每吨多少桶随油的轻重变化，这里用 7.33。", "A barrel is 42 US gallons, about 159 litres. Barrels to the tonne vary with the grade; 7.33 is typical."), T("油价，美元/桶", "Oil, $ a barrel")).replace('class="light"', 'class=""')
        qas = [(T("布伦特和美国原油有什么区别？", "What is the difference between Brent and WTI?"), T(f"布伦特是北海原油，全球多数原油按它定价；美国原油（WTI）在俄克拉何马交割。现在相差 {b['last'] - w['last']:.1f} 美元。", f"Brent is North Sea oil and prices most of the world's trade; WTI is delivered in Oklahoma. They are ${b['last'] - w['last']:.1f} apart now.")),
               (T("油价会影响国内油价吗？", "How long until pump prices follow?"), T("会。中国的汽柴油价格每十个工作日按国际油价调整一次，油价低于 40 美元或高于 130 美元时不再完全跟随。", "In the US a week or two, faster on the way up than down.")),
               (T("美国是产油大国，为什么还进口石油？", "Why does the US import oil if it produces the most?"), T("美国产的多是轻质油，很多炼厂是为重油设计的，所以一边出口轻油，一边进口重油。", "Its shale oil is light, while many of its refineries were built for heavy crude, so it exports one and imports the other."))]
        H += faq(qas, self.zh) + self.end([(BASE + "gas.html", T("天然气", "Natural gas")), ("/industry/power/", T("电力", "Power")), ("/etf/USO.html", T("USO 基金页", "USO fund page"))], ("Our World in Data 和能源研究所（CC BY 4.0）", "Our World in Data and the Energy Institute (CC BY 4.0)"))
        return self.write(BASE + "oil.html", T("油价：布伦特、WTI 走势、历次石油危机、汽油价格和石油股", "Oil prices: Brent and WTI, past oil shocks, gasoline and oil stocks"),
                          T(f"布伦特 {b['last']:.2f} 美元，今年 {pct(b['ytd'], 0)}；美国原油 {w['last']:.2f} 美元。2026 年霍尔木兹危机时间线、六次石油危机对比、谁在产油、美国汽油价格、USO 和石油股。", f"Brent at ${b['last']:.2f}, {pct(b['ytd'], 0)} this year; WTI at ${w['last']:.2f}. The 2026 Hormuz timeline, six oil shocks compared, who produces, US gasoline, USO and oil shares."), H, qas, ch, alt, self.js)

    # ------------------------------------------------------------ gas
    def gas(self):
        T, R = self.T, self.R
        r, g = R["natgas"], self.D["ngs"]
        ch, alt = {}, {}
        eu, us, jp = (self.s[k][-1] for k in ("gas_eu", "natgas", "lng_jp"))
        H = head(T("天然气", "Natural gas"), T(f"美国天然气每百万英热 <b>{r['last']:.2f} 美元</b>，今年 <b class='{te.cls(r['ytd'])}'>{pct(r['ytd'])}</b>。同样的气，{self.day(self.m[-1])}在欧洲要 {eu:.0f} 美元，是美国的 <b>{eu / us:.0f} 倍</b>。",
                                                  f"US gas is <b>${r['last']:.2f}</b> per million Btu, <b class='{te.cls(r['ytd'])}'>{pct(r['ytd'])}</b> this year. In {self.day(self.m[-1])} the same gas cost ${eu:.0f} in Europe, <b>{eu / us:.0f} times</b> as much."),
                 f"${r['last']:.2f}", T(f"每百万英热，{self.day(r['day'])}", f"per million Btu, {self.day(r['day'])}"))
        A, h = self.lead("natgas", ch, title=T("美国天然气价格（Henry Hub）", "US gas price (Henry Hub)"))
        alt["px"] = A
        H += h
        i = self.m.index("2000-01")
        ch["w3"] = dict(t="line", f="d0", rg=3653, x=[m + "-15" for m in self.m[i:]], s=[dict(n=T("欧洲", "Europe"), c="v", y=self.s["gas_eu"][i:]), dict(n=T("日本进口液化气", "Japan, LNG"), c="s", y=self.s["lng_jp"][i:]), dict(n=T("美国", "US"), c="a", y=self.s["natgas"][i:])], num=[f"{eu / us:.1f}", T("倍", "times"), T("欧洲对美国", "Europe over the US")], sub=T("月均价，美元/百万英热", "Monthly averages, $ per million Btu"))
        H += sec(T(f"同一种气，三个价钱：美国 {us:.0f}、日本 {jp:.0f}、欧洲 {eu:.0f} 美元", f"One gas, three prices: US ${us:.0f}, Japan ${jp:.0f}, Europe ${eu:.0f}"), T("天然气靠管道送，跨海要先冷却到零下 162 度变成液体，成本每百万英热几美元，出口终端的数量也有限，所以各地价格差得很远。中东供应受阻后，欧洲价格回到 2022 年 12 月以来的高位。", "Gas travels by pipe. To cross an ocean it must be cooled to −162°C, which costs a few dollars and needs terminals that take years to build, so prices drift far apart. With Middle East supply disrupted, Europe's are the highest since December 2022."),
                 ctl("w3", [("r1826", T("5 年", "5 years")), ("r3653", T("10 年", "10 years")), ("r99999", T("2000 年以来", "Since 2000"))], 1).replace("cts", "cts lo") + svg("w3", T("三地天然气价格", "Gas in three places"), True), "w3", True)
        # ---- storage against five years, by week of the year
        S = {dt.date.fromisoformat(k): v for k, v in g["w"].items()}
        last = max(S)
        X, now_, prev, avg, hi, lo = [], [], [], [], [], []
        def at(d):
            q = min(S, key=lambda x: abs((x - d).days))
            return S[q] if abs((q - d).days) < 5 else None
        d = last - dt.timedelta(days=364)
        while d <= last:
            X.append(d.isoformat())
            now_.append(at(d))
            five = [v for v in (at(d - dt.timedelta(days=364 * k)) for k in range(1, 6)) if v]
            avg.append(round(sum(five) / len(five)))
            hi.append(max(five))
            lo.append(min(five))
            d += dt.timedelta(days=7)
        ch["sto"] = dict(t="line", f="n", x=X, s=[dict(n=T("过去一年", "Past year"), c="a", y=now_, w=2.8), dict(n=T("前五年平均", "Five years before, average"), c="s", y=avg), dict(n=T("前五年最高", "highest"), c="g", y=hi, dash=1, w=1.4, last=False), dict(n=T("前五年最低", "lowest"), c="g", y=lo, dash=1, w=1.4, last=False)], num=[f"{g['now']:,.0f}", T("十亿立方英尺", "bcf"), self.day(g["day"])], sub=T("美国地下储气量，十亿立方英尺，美国能源信息署", "Working gas in US storage, billion cubic feet, EIA"))
        ex = (g["now"] / g["avg"] - 1) * 100
        H += sec(T(f"美国储气比五年平均{'多' if ex > 0 else '少'} {abs(ex):.0f}%", f"US storage is {abs(ex):.0f}% {'above' if ex > 0 else 'below'} the five-year average"), T(f"{self.day(g['day'])}有 {g['now']:,.0f} 十亿立方英尺，一周{'增加' if g['chg'] > 0 else '减少'} {abs(g['chg']):.0f}。夏天存、冬天用，每周四公布，偏离平均越远，价格动得越厉害。", f"{g['now']:,.0f} billion cubic feet on {self.day(g['day'])}, {'up' if g['chg'] > 0 else 'down'} {abs(g['chg']):.0f} in a week. Gas goes in over summer and out in winter. The figure comes every Thursday, and the further it strays from average the more the price moves."), svg("sto", T("储气量", "Storage"), True), "sto")
        O = self.D["owid"]["gas"]
        H += sec(T(f"美国产全球 {O['top'][0][1]:.0f}% 的天然气", f"The US produces {O['top'][0][1]:.0f}% of the world's gas"), T(f"{O['y']} 年占比，小字是十年前。", f"Share in {O['y']}; ten years earlier in small type."), self.shares([(self.land(c), v, T(f"十年前 {o:.1f}%", f"{o:.1f}% ten years ago")) for c, v, o in O["top"][:8]]), "who", True)
        ch["who"] = dict(t="rows", r=[dict(n=self.land(c), v=v / O["top"][0][1], t=f"{v:.1f}%", s=T(f"十年前 {o:.1f}%", f"{o:.1f}% ten years ago"), c="a") for c, v, o in O["top"][:8]], sub=T(f"{O['y']} 年天然气产量占全球的比例", f"Share of world gas output in {O['y']}"), o=dict(val=80, lab=170))
        ug = self.fundrow("UNG")[1]
        H += sec(T(f"UNG 十年 {pct(ug['y10'], 0)}，天然气本身只跌了 {abs(ug['c']['y10']):.0f}%", f"UNG: {pct(ug['y10'], 0)} in ten years, while gas itself moved {pct(ug['c']['y10'], 0)}"), T(f"天然气期货平时是越远越贵，UNG 每月卖掉便宜的近月、买进更贵的下月，一次次亏掉差价。五年 {pct(ug['y5'], 0)}。它适合做几天到几周的交易，拿几年几乎一定亏。", f"Gas futures usually cost more the further out they are, so each month UNG sells the cheap contract and buys a dearer one. Over five years it is {pct(ug['y5'], 0)}. It is a tool for days or weeks; held for years it has lost almost everything."),
                 table(["", T("今年", "This year"), T("五年", "5 years"), T("十年", "10 years")], [[T("天然气期货", "Gas futures"), *(self.col(r[k]) for k in ("ytd", "y5", "y10"))], ["UNG", *(self.col(ug[k]) for k in ("ytd", "y5", "y10"))]]))
        H += self.season("natgas", ch, True) + self.funds("natgas", ch)
        H += self.stocktable(self.group("gas"), self.D["stocks"]["rows"], "stk", T("天然气股：出口商和管道比产气商走得好", "Gas shares: exporters and pipelines beat producers") if self.D["stocks"]["rows"]["LNG"]["ytd"] > self.D["stocks"]["rows"]["EQT"]["ytd"] else T("天然气股", "Gas shares"), T("产气商怕美国气价低；出口商把美国的便宜气卖到欧洲和亚洲，两地差价越大越好；管道收过路费。", "Producers suffer when US gas is cheap; exporters gain from the gap with Europe and Asia; pipelines collect tolls."), True, ch)
        H += self.newsec("gas")
        mb = 28.2632                                                                              # cubic metres of gas in a million Btu, at 35.38 MJ
        H += self.conv("natgas", [("百万英热", "Million Btu", 1), ("立方米（约 37.3 兆焦）", "Cubic metre (about 37.3 MJ)", 1 / mb), ("千立方英尺", "Thousand cubic feet", 1.037), ("吨液化天然气", "Tonne of LNG", 52), ("一度电的热量", "Heat of one kWh", .00341214)], T("换算成每立方米", "Converting units of gas"), T("国内按立方米卖气，国际上按热量报价。这里是气本身的价钱，不含液化、运费和管网费。", "Homes are billed by volume, traders by heat. This is the gas alone, without liquefaction, shipping or pipes."), T("气价，美元/百万英热", "Gas, $ per million Btu"))
        qas = [(T("天然气价格为什么波动这么大？", "Why is natural gas so volatile?"), T("储存难、运输难，需求又随天气变。一次寒潮就能让用量在几天里大增，库存来不及补。", "It is hard to store and move, and demand follows the weather. One cold snap can lift use sharply within days.")),
               (T("AI 数据中心会推高天然气价格吗？", "Will AI data centres push gas prices up?"), T("美国新建数据中心很多靠燃气发电，长期会增加用量；但美国产量也在涨，能源信息署预计 2027 年 Henry Hub 平均 2.91 美元，比 2026 年低。", "Many new US data centres rely on gas-fired power, which adds demand over time. Output is rising too: the EIA expects Henry Hub to average $2.91 in 2027, less than in 2026.")),
               (T("下一次库存什么时候公布？", "When is the next storage report?"), T(f"每周四美东时间 10:30，遇到节日会调整。下一次是 {te.day(dt.datetime.strptime(g['next'], '%B %d, %Y').date().isoformat(), True, False)}。", f"Thursdays at 10:30 a.m. Eastern, with changes around holidays. The next is {g['next']}."))]
        H += faq(qas, self.zh) + self.end([(BASE + "oil.html", T("石油", "Oil")), ("/industry/power/", T("电力", "Power")), ("/industry/power/mix.html", T("发电结构", "Energy mix"))], ("美国能源信息署、Our World in Data 和能源研究所（CC BY 4.0）", "EIA, Our World in Data and the Energy Institute (CC BY 4.0)"))
        return self.write(BASE + "gas.html", T("天然气价格：美国、欧洲、日本对比，库存和 UNG", "Natural gas prices: US, Europe and Japan, storage and UNG"),
                          T(f"美国天然气 {r['last']:.2f} 美元，今年 {pct(r['ytd'], 0)}；欧洲价格是美国的 {eu / us:.0f} 倍。每周库存和五年平均对比、季节性、UNG 为什么长期亏、天然气股。", f"US natural gas at ${r['last']:.2f}, {pct(r['ytd'], 0)} this year; Europe pays {eu / us:.0f} times as much. Weekly storage against the five-year average, seasons, why UNG loses, and gas shares."), H, qas, ch, alt, self.js)

    # ------------------------------------------------------------ copper
    def copper(self):
        T, R = self.T, self.R
        r = R["copper"]
        t = r["last"] * 2204.62262
        ch, alt = {}, {}
        H = head(T("铜", "Copper"), T(f"纽约铜每磅 <b>{r['last']:.2f} 美元</b>，折合每吨 <b>{t:,.0f} 美元</b>，今年 <b class='{te.cls(r['ytd'])}'>{pct(r['ytd'])}</b>。{self.day(r['top'][0])}收在 {r['top'][1]:.2f} 美元的历史最高，之后回落 {(1 - r['last'] / r['top'][1]) * 100:.0f}%。",
                                        f"New York copper is <b>${r['last']:.2f}</b> a pound, or <b>${t:,.0f}</b> a tonne, <b class='{te.cls(r['ytd'])}'>{pct(r['ytd'])}</b> this year. It has come back {(1 - r['last'] / r['top'][1]) * 100:.0f}% from the record close of ${r['top'][1]:.2f} on {self.day(r['top'][0])}."),
                 f"${r['last']:.2f}", T(f"每磅，{self.day(r['day'])}", f"a pound, {self.day(r['day'])}"))
        A, h = self.lead("copper", ch, title=T("铜价走势", "Copper price"))
        alt["px"] = A
        H += h
        U = self.C["usgs"]["copper"]
        rf = [(x[0 if self.zh else 1], x[2] / U["refw"] * 100, "") for x in U["ref"]]
        ch["out"] = dict(t="rows", r=[dict(n=n, v=v / 50, t=f"{v:.0f}%", c="v") for n, v, _ in rf], sub=T("2025 年精炼铜产量占全球的比例，美国地质调查局", "Share of refined copper in 2025, USGS"), o=dict(val=70, lab=170))
        H += sec(T(f"矿在南美和非洲，炼在中国：中国炼出全球 {rf[0][1]:.0f}% 的铜", f"Mined in South America and Africa, refined in China: {rf[0][1]:.0f}% of the total"),
                 T(f"全球一年挖出约 {U['w'][0] / 10:,.0f} 万吨铜，储量按现在的速度够挖 {U['w'][1] / U['w'][0]:.0f} 年。问题不是没有铜，是新矿从发现到投产常要十几年。", f"Mines produce about {U['w'][0] / 1000:.0f} million tonnes a year, and reserves would last {U['w'][1] / U['w'][0]:.0f} years at that pace. Copper is not running out; new mines simply take well over a decade to open."),
                 '<div class="tw2 gap"><div><h3>' + T("谁在挖", "Who mines it") + "</h3>" + self.shares([(x[0 if self.zh else 1], x[2] / U["w"][0] * 100, T(f"够挖 {x[3] / x[2]:.0f} 年", f"{x[3] / x[2]:.0f} years left")) for x in U["r"]]) + "</div><div><h3>" + T("谁在炼", "Who refines it") + "</h3>" + self.shares(rf, c="v") + "</div></div>", "out", True)
        H += self.two((T("AI 用掉多少铜", "How much copper AI uses"), f'<p>{T("数据中心里的配电、母线和冷却都用铜，但有分析师估算，数据中心现在只占全球铜需求的 2% 左右。真正的大头是电网、建筑和家电。AI 拉动铜价，更多是通过电网扩建。", "Data centres need copper for power distribution and cooling, but analysts put them at only about 2% of world demand. Grids, buildings and appliances are far larger. AI matters to copper mostly through the grid it forces utilities to build.")}</p><p>{self.link("/industry/power/", T("看电力板块", "See the power section"))}</p>'),
                      (T("铜能被铝替代吗", "Can aluminium replace it"), f'<p>{T(f"可以，在电缆、空调里都行。铝导电差一些，但便宜得多：现在同样重量的铜是铝的 {t / R["aluminum"]["last"]:.1f} 倍价钱，1960 年以来的中位数是 {statistics.median(v for v in self.ratio("copper", "aluminum", 2204.62262)[1]):.1f} 倍。差价越大，换成铝的动力越强。", f"In cables and air conditioners, yes. Aluminium conducts less well but costs far less: copper is {t / R["aluminum"]["last"]:.1f} times the price by weight, against a median of {statistics.median(v for v in self.ratio("copper", "aluminum", 2204.62262)[1]):.1f} since 1960. The wider the gap, the stronger the push to switch.")}</p>'), False)
        x, y = self.ratio("copper", "aluminum", 2204.62262)
        x2, y2 = self.ratio("copper", "gold", 2204.62262)
        m1, m2 = statistics.median(y), statistics.median(y2)
        R2 = {"ca": dict(x=x, s=[dict(n=T("铜价是铝价的几倍", "Copper over aluminium"), c="a", y=[round(v, 2) for v in y], fill=1)], marks=[[round(m1, 1), T(f"中位数 {m1:.1f}", f"median {m1:.1f}")]], num=[f"{y[-1]:.1f}", T("倍", "times"), T("现在", "now")], sub=T("同样重量，铜价是铝价的几倍，1960 年以来", "Copper's price over aluminium's by weight, since 1960"), f="x"),
              "cg": dict(x=x2, s=[dict(n=T("一吨铜换多少盎司黄金", "Ounces of gold a tonne buys"), c="a", y=[round(v, 2) for v in y2], fill=1)], marks=[[round(m2, 1), T(f"中位数 {m2:.0f}", f"median {m2:.0f}")]], num=[f"{y2[-1]:.1f}", T("盎司", "ounces"), T("现在", "now")], sub=T("一吨铜能换多少盎司黄金，1960 年以来", "Ounces of gold a tonne of copper buys, since 1960"), f="n")}
        alt["rt"] = R2
        ch["rt"] = dict(t="line", **R2["ca"])
        q = sum(v < y2[-1] for v in y2) / len(y2) * 100
        H += sec(T(f"铜和铝、铜和金：铜对铝很贵，对金很便宜", "Against aluminium copper is dear; against gold it is cheap") if y[-1] > m1 and y2[-1] < m2 else T("铜和铝、铜和金", "Copper against aluminium and gold"), R2["ca"]["sub"] + T("。", "."), ctl("rt", [("ca", T("铜铝比", "Copper / aluminium")), ("cg", T("铜金比", "Copper / gold"))]).replace("cts", "cts lo") + svg("rt", T("铜的比价", "Copper ratios")), "rt", True)
        H += self.realsec("copper", ch)
        H += self.season("copper", ch, True) + self.funds("copper", ch)
        cx, cp = self.fundrow("COPX")[1], self.fundrow("CPER")[1]
        H += self.stocktable(self.group("copper"), self.D["stocks"]["rows"], "stk", T("铜矿股", "Copper miners"), T(f"铜期货基金 CPER 今年 {pct(cp['ytd'], 0)}，全球铜矿股基金 COPX {pct(cx['ytd'], 0)}，五年分别 {pct(cp['y5'], 0)} 和 {pct(cx['y5'], 0)}。", f"The CPER futures fund is {pct(cp['ytd'], 0)} this year and the COPX miners fund {pct(cx['ytd'], 0)}; over five years {pct(cp['y5'], 0)} and {pct(cx['y5'], 0)}."), True, ch)
        H += self.newsec("copper")
        lb = 2204.62262
        H += self.conv("copper", [("磅", "Pound", 1), ("公斤", "Kilogram", lb / 1000), ("斤（500 克）", "Jin (500 g)", lb / 2000), ("吨", "Tonne", lb), ("短吨（2000 磅）", "Short ton (2,000 lb)", 2000), ("一枚 1982 年以前的美分（2.95 克铜）", "US penny made before 1982 (2.95 g of copper)", 2.95 / 453.59237), ("100 米 2.5 平方铜线（约 2.2 公斤铜）", "100 m of 2.5 mm² wire (about 2.2 kg)", 2.24 * lb / 1000)],
                       T("铜价换算：磅、公斤、吨", "Copper by the pound, kilogram and tonne"), T("美国按磅报价，伦敦和上海按吨。这里是纯铜的价钱；卖废铜要按含铜量打折，收购商还要赚差价。上海价含 13% 增值税，所以会更高。", "New York quotes pounds, London and Shanghai tonnes. This is pure copper: scrap sells below it, by grade, and the yard takes a margin."), T("铜价，美元/磅", "Copper, $ a pound"))
        qas = [(T("现在一吨铜多少钱？", "How much is a tonne of copper?"), T(f"按纽约期货 {self.day(r['day'])}收盘价折算约 {t:,.0f} 美元，或 {t * self.cny:,.0f} 元人民币（不含税）。伦敦价格可能和纽约差几百美元，因为美国可能加征关税。", f"About ${t:,.0f} at New York's {self.day(r['day'])} close. London can differ by hundreds of dollars because of possible US tariffs.")),
               (T("为什么叫“铜博士”？", "Why is it called Dr Copper?"), T("建筑、电网、汽车、家电都用铜，铜价常被当作全球经济冷暖的信号。近年关税和囤货让这个信号变得不那么准。", "Buildings, grids, cars and appliances all need it, so its price is read as a gauge of the economy. Tariffs and stockpiling have made the gauge less reliable.")),
               (T("美国会对铜加关税吗？", "Will the US put tariffs on copper?"), T("商务部建议 2027 年 1 月起对精炼铜征 15%，一年后 30%，截至 2026 年 12 月下旬还没有最后决定。", "The Commerce Department has recommended 15% on refined copper from January 2027 and 30% a year later. No final decision had been made by late December 2026."))]
        H += faq(qas, self.zh) + self.end([(BASE + "metals.html", T("铝、钢、稀土等金属", "Aluminium, steel, rare earths")), ("/industry/power/", T("电力", "Power")), ("/stock/FCX.html", T("自由港个股页", "Freeport-McMoRan"))], ("美国地质调查局", "USGS"))
        return self.write(BASE + "copper.html", T("铜价：每磅、每吨价格，历史走势、产量和铜矿股", "Copper price per pound and tonne, history, supply and copper stocks"),
                          T(f"铜每磅 {r['last']:.2f} 美元，每吨 {t:,.0f} 美元，今年 {pct(r['ytd'], 0)}。历史走势、扣除通胀的价格、谁在挖谁在炼、铜铝比和铜金比、关税、铜矿股和单位换算。", f"Copper is ${r['last']:.2f} a pound or ${t:,.0f} a tonne, {pct(r['ytd'], 0)} this year. History, real price, who mines and refines it, ratios to aluminium and gold, tariffs, miners and a converter."), H, qas, ch, alt, self.js)

    # ------------------------------------------------------------ parts for the pages with several goods
    PT = dict(corn=39.3683, wheat=36.7437, soy=36.7437, rice=22.0462, coffee=2204.62, cocoa=1, sugar=22.0462, cotton=22.0462, oj=22.0462, cattle=22.0462, hogs=22.0462, copper=2204.62, aluminum=1, steel=1.10231, platinum=32150.7, palladium=32150.7)

    def race(self, ks, ch, alt, title):
        """Several goods from the same starting point."""
        T = self.T
        A = {}
        n = sum(d >= self.asof[:4] + "-01-01" for d in self.dx) + 1
        for v, x, src, on in (("ytd", self.dx, self.dd, n), ("y1", self.dx, self.dd, 254), ("y5", self.wx, self.w, 262), ("y10", self.wx, self.w, 523)):
            S = []
            for k, c in zip(ks, "asvpg"):
                y = src[k][-on:]
                b = next(q for q in y if q)
                S.append(dict(n=self.n(k), c=c, y=[None if q is None else round((q / b - 1) * 100, 1) for q in y], base=0))
            A[v] = dict(x=x[-on:], s=S)
        b = max(ks, key=lambda k: self.R[k]["ytd"])
        ch["px"] = dict(t="line", f="pc", marks=[[0, ""]], num=[pct(self.R[b]["ytd"], 0), self.n(b), T("今年涨得最多", "best this year")], sub=T("从同一天算起的涨跌", "Change from the same starting day"), **A["ytd"])
        alt["px"] = A
        return (f'<section class="tp">{ctl("px", [("ytd", T("今年", "This year")), ("y1", T("1 年", "1 year")), ("y5", T("5 年", "5 years")), ("y10", T("10 年", "10 years"))])}<h2 data-s="px">{title}</h2>' + svg("px", title, True, " tall") + "</section>")

    def prices(self, ks, title, sub, light=True):
        T, R = self.T, self.R
        rows = []
        for k in ks:
            r = R[k]
            t = r["last"] * self.PT[k]
            a = f"{t * self.cny / 2000:,.2f} 元" if self.zh else f"${t / 2204.62:,.2f}"
            a = (f"{t * self.cny / 1e6:,.0f} 元/克" if self.zh else f"${t / 1e6:,.1f} a gram") if k in ("platinum", "palladium") else a
            rows.append([f"{self.n(k)}<small>{N[k][2 if self.zh else 3]}</small>", self.px(k), "—" if t > 1e6 else f"${t:,.0f}", a, *(self.col(r[q]) for q in ("m1", "ytd", "y5", "y10")), f"{self.px(k, r['top'][1])}<small>{r['top'][0][:4]}{T('，月均', ', monthly') if k == 'cocoa' and r['top'][0] < '2025-03' else ''}</small>"])
        return sec(title, sub, table([T("商品", ""), T("期货价", "Futures"), T("每吨", "A tonne"), T("每斤", "A pound"), T("近 1 月", "1 month"), T("今年", "This year"), T("五年", "5 years"), T("十年", "10 years"), T("最高收盘价", "Record close")], rows).replace('class="tb"', 'class="tb stt"'), None, light)

    def reals(self, ks, ch, alt, title, sub, light=False):
        T = self.T
        A = {}
        for k in ks:
            r = self.real(k)
            i0 = next(i for i, v in enumerate(r) if v)
            j = max(range(i0, len(r)), key=lambda i: r[i] or 0)
            A[k] = dict(f="n" if k in CENT else "d", x=[m + "-15" for m in self.m[i0:]], s=[dict(n=T("扣除通胀", "In today's dollars"), c="a", y=[None if v is None else round(v, 3) for v in r[i0:]], fill=1), dict(n=T("当时的价格", "As it was"), c="g", y=self.s[k][i0:], w=1.6, last=False)],
                        num=[self.px(k, r[-1]), self.n(k), T(f"最贵是 {self.day(self.m[j])}的 {self.px(k, r[j])}", f"peak {self.px(k, r[j])} in {self.day(self.m[j])}")], sub=T(f"{self.n(k)}月均价，{N[k][2]}，按美国物价折算成今天的钱", f"{self.n(k)}, monthly averages, {'$ ' if k not in CENT else ''}{N[k][3]}, in today's money"))
        alt["real"] = A
        ch["real"] = dict(t="line", **A[ks[0]])
        return sec(title, sub, ctl("real", [(k, self.n(k)) for k in ks]).replace("cts", "cts lo") + svg("real", title, True), "real", light)

    def bets(self, ks, ch, alt, light=False):
        T = self.T
        c = self.D["cot"]
        A, say = {}, []
        for k in ks:
            y = c["k"][k]["net"]
            net, q, was = self.cot(k)
            i = next(i for i, v in enumerate(y) if v is not None)
            A[k] = dict(x=c["d"][i:], s=[dict(n=T("基金净持仓（手）", "Funds, net contracts"), c="s", y=y[i:], fill=1, base=0)], num=[f"{net:+,.0f}".replace("-", "−"), T("手", "contracts"), self.n(k)], sub=T(f"{self.n(k)}期货，管理资金的多单减空单，每周一期", f"{self.n(k)} futures, managed money, longs minus shorts, weekly"))
            say.append((q, k, net))
        say.sort(reverse=True)
        alt["cot"] = A
        ch["cot"] = dict(t="line", f="k", marks=[[0, T("多空相等", "even")]], **A[ks[0]])
        t = T("；".join(f"{self.n(k)}净{'多' if n >= 0 else '空'} {abs(n):,} 手，排在 {q:.0f}" for q, k, n in say) + "。", "; ".join(f"{self.n(k) if i == 0 else self.low(k)} net {'long' if n >= 0 else 'short'} {abs(n):,}, rank {q:.0f}" for i, (q, k, n) in enumerate(say)) + ".")
        return sec(T(f"基金最看多{self.n(say[0][1])}，最看空{self.n(say[-1][1])}", f"Funds like {self.low(say[0][1])} most and {self.low(say[-1][1])} least"), t + T(f"排位和 2006 年以来每周比，100 是最看多。截至 {self.day(c['d'][-1])}。", f" Ranked against every week since 2006, where 100 is the most bullish. To {self.day(c['d'][-1])}."), ctl("cot", [(k, self.n(k)) for k in ks]).replace("cts", "cts lo") + svg("cot", T("基金净持仓", "Funds' position")), "cot", light)

    def crop(self, k):
        """World output, use, stocks and days of use, this season and last."""
        P = self.D["psd"]["k"][k]
        s, u = P["s"][-1], P["u"][-1]
        return P, s / u * 365, P["s"][-2] / P["u"][-2] * 365

    def stocksuse(self, ks, ch, alt, title, sub, light=False):
        T = self.T
        A = {}
        for k in ks:
            P = self.D["psd"]["k"][k]
            y = [round(s / u * 365, 0) for s, u in zip(P["s"], P["u"])]
            y[0:0] = []
            i = P["y"].index(1980)
            A[k] = dict(x=[f"{v}-07-01" for v in P["y"][i:]], s=[dict(n=T("够用多少天", "Days of use"), c="a", y=y[i:], fill=1)], num=[f"{y[-1]:.0f}", T("天", "days"), self.n(k)], sub=T(f"全球{self.n(k)}年末库存够用多少天，美国农业部", f"World {self.low(k)} stocks at season's end, in days of use, USDA"))
        alt["su"] = A
        ch["su"] = dict(t="line", f="n", yr=1, **A[ks[0]])
        return sec(title, sub, ctl("su", [(k, self.n(k)) for k in ks]).replace("cts", "cts lo") + svg("su", title), "su", light)

    def exporters(self, ks, ch, title, sub, light=False):
        """Four lists: who sells each crop to the world."""
        T = self.T
        h = ""
        pic = []
        for k in ks:
            P = self.D["psd"]["k"][k]
            tot = P["sx"]
            rows = [(self.land(c), v / tot * 100, T(f"去年度 {o / P['p'][-1] * 0 + o:,.0f}" if 0 else "", "")) for c, v, o in P["tx"][:4]]
            h += f"<div><h3>{self.n(k)}</h3>{self.shares(rows)}</div>"
            pic.append(dict(n=self.n(k), s=rows[0][0], v=rows[0][1] / 100, t=f"{rows[0][1]:.0f}%", c="a"))
        ch["exp"] = dict(t="rows", r=pic, sub=T("最大出口国占全球出口的比例，2026/27 年度，美国农业部", "The largest exporter's share of world exports, 2026/27, USDA"), o=dict(val=70, lab=190))
        return sec(title, sub, f'<div class="tw2 gap">{h}</div>', "exp", light)

    # ------------------------------------------------------------ other metals
    def metals(self):
        T, R = self.T, self.R
        ch, alt = {}, {}
        ks = ("aluminum", "steel", "platinum", "palladium")
        U = self.C["usgs"]
        top = [("rare", "稀土", "Rare earths"), ("cobalt", "钴", "Cobalt"), ("nickel", "镍", "Nickel"), ("platinum", "铂金", "Platinum"), ("aluminum", "铝", "Aluminium"), ("palladium", "钯金", "Palladium"), ("iron", "铁矿石", "Iron ore"), ("lithium", "锂", "Lithium"), ("silver", "银", "Silver"), ("copper", "铜", "Copper")]
        one = sorted(((U[k]["r"][0][2] / U[k]["w"][0] * 100, T(z, e), U[k]["r"][0][0 if self.zh else 1]) for k, z, e in top), reverse=True)
        half = sum(v > 50 for v, _, _ in one)
        st, al, pt, pd_ = (R[k] for k in ("steel", "aluminum", "platinum", "palladium"))
        H = head(T("其他金属", "Other metals"), T(f"美国钢价今年 <b class='{te.cls(st['ytd'])}'>{pct(st['ytd'], 0)}</b>，铂金 <b class='{te.cls(pt['ytd'])}'>{pct(pt['ytd'], 0)}</b>，钯金 <b class='{te.cls(pd_['ytd'])}'>{pct(pd_['ytd'], 0)}</b>，铝 <b class='{te.cls(al['ytd'])}'>{pct(al['ytd'], 0)}</b>。十种常用金属里有 <b>{half}</b> 种，一半以上出自同一个国家。",
                                                    f"US steel is <b class='{te.cls(st['ytd'])}'>{pct(st['ytd'], 0)}</b> this year, platinum <b class='{te.cls(pt['ytd'])}'>{pct(pt['ytd'], 0)}</b>, palladium <b class='{te.cls(pd_['ytd'])}'>{pct(pd_['ytd'], 0)}</b> and aluminium <b class='{te.cls(al['ytd'])}'>{pct(al['ytd'], 0)}</b>. For <b>{half}</b> of ten common metals, one country digs more than half."),
                 f"{half} / {len(one)}", T("种金属一半以上来自一个国家", "metals where one country supplies over half"))
        H += self.race(ks, ch, alt, T("铝、钢、铂金、钯金", "Aluminium, steel, platinum and palladium"))
        ch["one"] = dict(t="rows", r=[dict(n=n, s=s, v=v / 100, t=f"{v:.0f}%", c="p" if v > 50 else "g") for v, n, s in one], sub=T(f"最大产地占全球矿产量的比例（铝为冶炼量），{U['y']} 年，美国地质调查局", f"The largest producer's share of world mine output (smelter output for aluminium), {U['y']}, USGS"), o=dict(val=70, lab=170))
        H += sec(T(f"谁卡住了供应：{one[0][2]}挖出全球 {one[0][0]:.0f}% 的{one[0][1]}，{one[1][2]}挖出 {one[1][0]:.0f}% 的{one[1][1]}", f"Who holds the supply: {one[0][2]} mines {one[0][0]:.0f}% of the {one[0][1].lower()}, {one[1][2]} {one[1][0]:.0f}% of the {one[1][1].lower()}"),
                 T("粉色是一国占一半以上的。这些金属的价格最怕出口限制和当地停产。", "Pink marks those where one country has more than half. Their prices are the most exposed to export limits and local stoppages."), bars([(n, s, v / 100, f"{v:.0f}%", "p" if v > 50 else "g") for v, n, s in one]), "one", True)
        H += self.prices(ks, T("现在的价格", "Prices now"), "", False)
        # ---- the rest, monthly
        rows = []
        for k, z, e in (("iron", "铁矿石（吨）", "Iron ore, a tonne"), ("nickel", "镍（吨）", "Nickel, a tonne"), ("zinc", "锌（吨）", "Zinc, a tonne"), ("tin", "锡（吨）", "Tin, a tonne"), ("lead", "铅（吨）", "Lead, a tonne")):
            s = self.s[k]
            y0 = self.m.index(f"{int(self.m[-1][:4]) - 1}-12")
            j = max(range(len(s)), key=lambda i: s[i] or 0)
            rows.append([T(z, e), f"${s[-1]:,.0f}", *(self.col((s[-1] / b - 1) * 100) for b in (s[-2], s[y0], s[-61], s[-121])), f"${s[j]:,.0f}<small>{self.day(self.m[j])}</small>"])
        H += sec(T("镍、锌、锡、铅、铁矿石", "Nickel, zinc, tin, lead and iron ore"), T(f"{self.day(self.m[-1])}均价，世界银行每月公布。", f"Average prices in {self.day(self.m[-1])}, published monthly by the World Bank."), table([T("金属", ""), T("均价", "Average"), T("比上月", "On the month"), T("比去年底", "Since December"), T("五年", "5 years"), T("十年", "10 years"), T("最高月均价", "Record month")], rows).replace('class="tb"', 'class="tb stt"'), None, True)
        # ---- platinum against gold
        A = {}
        for v, a, b, tz, te_ in (("gp", "gold", "platinum", "一盎司黄金能换多少盎司铂金", "Ounces of platinum an ounce of gold buys"),):
            x, y = self.ratio(a, b)
        y = [round(q, 2) for q in y]
        ab = next((i for i in range(len(y) - 1, -1, -1) if y[i] < 1), 0)
        ch["gp"] = dict(t="line", f="n", x=x, s=[dict(n=T(tz, te_), c="a", y=y, fill=1)], marks=[[1, T("一样贵", "same price")]], num=[f"{y[-1]:.1f}", "", T("现在", "now")], sub=T("一盎司黄金能换多少盎司铂金，1960 年以来", "Ounces of platinum an ounce of gold buys, since 1960"))
        H += sec(T(f"铂金曾经比黄金贵，现在一盎司黄金能换 {y[-1]:.1f} 盎司", f"Platinum used to cost more than gold; now an ounce of gold buys {y[-1]:.1f}"),
                 T(f"最后一次比黄金贵是 {self.day(x[ab][:7])}。铂金和钯金主要用在汽油、柴油车的尾气净化器里，电动车不需要，长期需求受压。铂金今年 1 月冲到 {pt['top'][1]:,.0f} 美元后回落；钯金的最高价还停在 2021 年。", f"It last cost more than gold in {self.day(x[ab][:7])}. Platinum and palladium mostly go into exhaust catalysts, which electric cars do not need. Platinum hit ${pt['top'][1]:,.0f} in January and fell back; palladium's record still dates from 2021."), svg("gp", T("金铂比", "Gold over platinum")), "gp")
        # ---- through funds
        fr = []
        for t, z, e, nz, ne in (("LIT", "锂和电池", "Lithium and batteries", "电动车和储能", "electric cars and storage"), ("URA", "铀", "Uranium", "核电站燃料", "fuel for nuclear plants"), ("REMX", "稀土和战略金属", "Rare earths", "电机磁铁和军工", "magnets for motors, defence")):
            r = self.fundrow(t)[1]
            fr.append([f"{T(z, e)}<small>{T(nz, ne)}</small>", t, *(self.col(r[k]) for k in ("ytd", "y1", "y5", "y10"))])
        H += sec(T("锂、铀、稀土：没有好用的期货，只能看相关基金", "Lithium, uranium and rare earths: watched through funds"), T("这三类基金买的是公司股票，涨跌比金属本身更大。", "These funds own companies, which move more than the metals do."), table(["", T("基金", "Fund"), T("今年", "This year"), T("一年", "1 year"), T("五年", "5 years"), T("十年", "10 years")], fr).replace('class="tb"', 'class="tb stt"'), None, True)
        H += self.stocktable(self.group("metals"), self.D["stocks"]["rows"], "stk", T("相关公司", "Companies"), None, False, ch)
        H += self.newsec("metals", True)
        qas = [(T("哪些金属最依赖一个国家？", "Which metals depend most on one country?"), T("，".join(f"{n}有 {v:.0f}% 来自{s}" for v, n, s in one[:4]) + "。这是矿产量，精炼环节更集中，中国在稀土、钴、锂的精炼里占比更高。", ", ".join(f"{n if i == 0 else n.lower()} ({s} {v:.0f}%)" for i, (v, n, s) in enumerate(one[:4])) + ". That is mining; refining is more concentrated still, much of it in China.")),
               (T("铂金和白金是一回事吗？", "Is platinum the same as white gold?"), T("铂金常被叫白金，是一种单独的元素；“白色 K 金”是黄金掺了其他金属，两者价格差很多。", "No. Platinum is its own element; white gold is gold mixed with paler metals.")),
               (T("稀土稀有吗？", "Are rare earths rare?"), T("在地壳里并不少，难的是分离和提纯，污染也大，所以生产集中在少数国家。", "Not in the ground. They are hard and dirty to separate, which is why few countries do it."))]
        H += faq(qas, self.zh) + self.end([(BASE + "copper.html", T("铜", "Copper")), (BASE + "silver.html", T("白银", "Silver")), ("/industry/tesla/", T("特斯拉", "Tesla"))], ("美国地质调查局", "USGS"))
        return self.write(BASE + "metals.html", T("铝、钢、铂金、钯金、镍、锂、稀土价格和主要产地", "Aluminium, steel, platinum, palladium, nickel, lithium and rare earths: prices and producers"),
                          T(f"美国钢价今年 {pct(st['ytd'], 0)}，铂金 {pct(pt['ytd'], 0)}，铝 {pct(al['ytd'], 0)}。十种金属的主要产地占比、每月均价、金铂比，以及锂、铀、稀土基金和相关股票。", f"US steel {pct(st['ytd'], 0)} this year, platinum {pct(pt['ytd'], 0)}, aluminium {pct(al['ytd'], 0)}. Who mines ten metals, monthly prices, gold against platinum, and lithium, uranium and rare-earth funds and shares."), H, qas, ch, alt)

    # ------------------------------------------------------------ grains
    def grains(self):
        T, R = self.T, self.R
        ch, alt = {}, {}
        ks = ("rice", "soy", "wheat", "corn")
        P = {k: self.crop(k) for k in ks}
        r = R["rice"]
        ri = P["rice"][0]
        ind = next(x for x in ri["tp"] if x[0] == "India")
        cn = {k: next((x[1] for x in P[k][0]["ts"] if x[0] == "China"), 0) / P[k][0]["s"][-1] * 100 for k in ks}
        H = head(T("粮食", "Grains"), T(f"大米期货今年 <b class='{te.cls(r['ytd'])}'>{pct(r['ytd'], 0)}</b>，{self.since("rice")}；大豆 <b class='{te.cls(R['soy']['ytd'])}'>{pct(R['soy']['ytd'], 0)}</b>，小麦 <b class='{te.cls(R['wheat']['ytd'])}'>{pct(R['wheat']['ytd'], 0)}</b>，玉米 <b class='{te.cls(R['corn']['ytd'])}'>{pct(R['corn']['ytd'], 0)}</b>。",
                                           f"Rice futures are <b class='{te.cls(r['ytd'])}'>{pct(r['ytd'], 0)}</b> this year, {self.since("rice")}. Soybeans <b class='{te.cls(R['soy']['ytd'])}'>{pct(R['soy']['ytd'], 0)}</b>, wheat <b class='{te.cls(R['wheat']['ytd'])}'>{pct(R['wheat']['ytd'], 0)}</b>, corn <b class='{te.cls(R['corn']['ytd'])}'>{pct(R['corn']['ytd'], 0)}</b>."),
                 pct(r["ytd"], 0), T("大米，今年", "rice, this year"))
        H += self.race(ks, ch, alt, T("四种主粮的涨跌", "The four staples"))
        ra = [v for v in self.s["rice"]]
        H += sec(T(f"大米为什么翻倍：印度减产 {abs(ind[1] - ind[2]) / 1000:.0f} 百万吨" if 0 else f"大米为什么涨：印度少收 {(ind[2] - ind[1]) / 10:,.0f} 万吨", f"Why rice rose: India's crop is {(ind[2] - ind[1]) / 1000:.1f} million tonnes smaller"),
                 T(f"印度占全球大米出口的 {ri['tx'][0][1] / ri['sx'] * 100:.0f}%，2026 年厄尔尼诺让季风雨水不足，产量从 {ind[2] / 100:,.0f} 万吨降到 {ind[1] / 100:,.0f} 万吨。但芝加哥期货定的是美国米，亚洲现货涨得少：世界银行统计的泰国米 {self.day(self.m[-1])}均价每吨 {ra[-1]:.0f} 美元，比一年前{'高' if ra[-1] > ra[-13] else '低'} {abs(ra[-1] / ra[-13] - 1) * 100:.0f}%。".replace(f"{ind[2] / 100:,.0f}", f"{ind[2] / 10:,.0f}").replace(f"{ind[1] / 100:,.0f}", f"{ind[1] / 10:,.0f}"),
                   f"India ships {ri['tx'][0][1] / ri['sx'] * 100:.0f}% of the world's rice exports, and El Niño left its 2026 monsoon short: the crop falls from {ind[2] / 1000:.1f} to {ind[1] / 1000:.1f} million tonnes. Chicago futures price American rice, though. Asian rice moved less: Thai rice averaged ${ra[-1]:.0f} a tonne in {self.day(self.m[-1])}, {abs(ra[-1] / ra[-13] - 1) * 100:.0f}% {'above' if ra[-1] > ra[-13] else 'below'} a year earlier."),
                 tiles([(T("印度产量", "India's crop"), T(f"{ind[1] / 1e5:.2f} 亿吨", f"{ind[1] / 1000:.0f} Mt"), T(f"上年度 {ind[2] / 1e5:.2f} 亿吨", f"{ind[2] / 1000:.0f} Mt the year before"), ""), (T("全球库存够用", "World stocks last"), T(f"{P['rice'][1]:.0f} 天", f"{P['rice'][1]:.0f} days"), T(f"上年度 {P['rice'][2]:.0f} 天", f"{P['rice'][2]:.0f} the year before"), ""), (T("其中在中国", "Held by China"), f"{cn['rice']:.0f}%", T("一般不出口", "and rarely exported"), "")]), None, True)
        lo = min(ks, key=lambda k: P[k][1])
        t = "，".join(f"{self.n(k)} {P[k][1]:.0f} 天" for k in ks) + "。" + f"中国存着全球 {cn['corn']:.0f}% 的玉米、{cn['wheat']:.0f}% 的小麦和 {cn['rice']:.0f}% 的大米，基本不出口，其他国家能用的比看上去少得多。"
        e = "; ".join(f"{self.low(k)} {P[k][1]:.0f} days" for k in ks).capitalize() + f". China holds {cn['corn']:.0f}% of the corn, {cn['wheat']:.0f}% of the wheat and {cn['rice']:.0f}% of the rice and exports almost none, so the rest of the world has far less than it seems."
        H += self.stocksuse(("corn", "wheat", "soy", "rice"), ch, alt, T(f"全球粮食够吃几天：{self.n(lo)}最紧，{P[lo][1]:.0f} 天", f"Days of food in store: {self.low(lo)} is tightest, at {P[lo][1]:.0f}"), T(t, e))
        so = P["soy"][0]
        H += self.exporters(("soy", "corn", "wheat", "rice"), ch, T(f"谁在卖粮：巴西一国占大豆出口的 {so['tx'][0][1] / so['sx'] * 100:.0f}%", f"Who sells: Brazil ships {so['tx'][0][1] / so['sx'] * 100:.0f}% of the soybeans"), T(f"买大豆的主要是中国，占全球进口的 {so['ti'][0][1] / so['si'] * 100:.0f}%，大部分榨油、喂猪。小麦的出口分散在好几个国家，但俄罗斯和乌克兰的港口常被袭击。2026/27 年度，美国农业部。", f"China buys {so['ti'][0][1] / so['si'] * 100:.0f}% of the soybeans traded, mostly for oil and animal feed. Wheat comes from more places, but Black Sea ports are often hit. 2026/27 season, USDA."), True)
        H += self.prices(ks, T("折合每吨、每斤多少钱", "By the tonne and the pound"), T(f"期货价，不含运费和税，汇率 {self.cny:.2f}。蒲式耳是体积单位，玉米一蒲式耳约 25.4 公斤，小麦和大豆约 27.2 公斤。", "Futures, before freight and tax. A bushel is a volume: about 56 lb of corn, 60 lb of wheat or soybeans."), False)
        H += self.reals(("corn", "wheat", "soy", "rice"), ch, alt, T("扣除通胀，粮食几十年来越来越便宜", "After inflation, food has been getting cheaper for decades"), T("种子、化肥和机械让同一块地的产量翻了几倍。价格的几次尖峰是 1973 至 1974 年、2008 年、2012 年和 2022 年。", "Seeds, fertiliser and machines multiplied yields. The spikes are 1973–74, 2008, 2012 and 2022."), True)
        H += self.bets(("corn", "wheat", "soy"), ch, alt)
        sk = "corn"
        H += self.season(sk, ch, True).replace(T("季节性：", "The seasons: "), T("玉米的季节性：", "Corn through the year: "))
        fr = []
        for t in ("CORN", "WEAT", "SOYB", "DBA"):
            f, q = self.fundrow(t)
            c = q.get("c") or {}
            fr.append([f"{t}<small>{f[2 if self.zh else 3]}</small>", self.col(q["ytd"]), self.col(q["y5"]), self.col(q["y10"]), self.col(c.get("y10"))])
        cq = self.fundrow("CORN")[1]
        H += sec(T(f"粮食基金：玉米十年 {pct(cq['c']['y10'], 0)}，CORN 基金 {pct(cq['y10'], 0)}", f"Grain funds: corn {pct(cq['c']['y10'], 0)} in ten years, the CORN fund {pct(cq['y10'], 0)}"), T("差的那部分是每次换合约的亏损和管理费。", "The gap is what rolling contracts and fees cost."), table([T("基金", "Fund"), T("今年", "This year"), T("五年", "5 years"), T("十年", "10 years"), T("粮食本身十年", "The grain, 10 years")], fr).replace('class="tb"', 'class="tb stt"'))
        H += self.stocktable(self.group("farm"), self.D["stocks"]["rows"], "stk", T("农业股", "Farm shares"), T("粮价涨，农民有钱买农机和化肥；粮商赚的是买卖差价和加工费，不直接取决于粮价高低。", "When crops are dear, farmers buy machines and fertiliser. Grain traders earn margins on handling and crushing rather than on the price."), True, ch)
        H += self.newsec("grains")
        rel = T("每月 10 日前后，2027 年依次是 1 月 12 日、2 月 10 日、3 月 10 日、4 月 9 日、5 月 12 日。", "Around the 10th of each month; in 2027 on January 12, February 10, March 10, April 9 and May 12.")
        qas = [(T("大米期货为什么涨这么多？", "Why have rice futures risen so much?"), T("印度季风雨水不足减产，市场担心出口收紧；芝加哥大米期货交易量又很小，涨跌容易被放大。亚洲现货的涨幅小得多。", "A weak monsoon cut India's crop and raised fears about exports, and Chicago rice is a small market that exaggerates moves. Asian cash prices rose far less.")),
               (T("美国农业部供需报告什么时候公布？", "When is the USDA's WASDE report?"), rel),
               (T("一蒲式耳玉米有多重？", "How heavy is a bushel of corn?"), T(f"约 25.4 公斤。现在每蒲式耳 {R['corn']['last']:.2f} 美元，折合每吨约 {R['corn']['last'] * 39.3683:.0f} 美元。", f"56 pounds, or 25.4 kg. At ${R['corn']['last']:.2f} a bushel that is about ${R['corn']['last'] * 39.3683:.0f} a tonne."))]
        H += faq(qas, self.zh) + self.end([(BASE + "softs.html", T("咖啡、可可、糖、棉花", "Coffee, cocoa, sugar, cotton")), (BASE + "oil.html", T("石油", "Oil")), (BASE, T("大宗商品总览", "All commodities"))], ("美国农业部", "USDA"))
        return self.write(BASE + "grains.html", T("粮食价格：大米、小麦、玉米、大豆走势，全球库存和出口国", "Grain prices: rice, wheat, corn and soybeans, world stocks and exporters"),
                          T(f"大米期货今年 {pct(r['ytd'], 0)}，大豆 {pct(R['soy']['ytd'], 0)}，小麦 {pct(R['wheat']['ytd'], 0)}，玉米 {pct(R['corn']['ytd'], 0)}。全球库存够用几天、谁在出口、每吨每斤换算、扣除通胀的价格和农业股。", f"Rice futures {pct(r['ytd'], 0)} this year, soybeans {pct(R['soy']['ytd'], 0)}, wheat {pct(R['wheat']['ytd'], 0)}, corn {pct(R['corn']['ytd'], 0)}. Days of world stocks, who exports, prices by the tonne, after inflation, and farm shares."), H, qas, ch, alt)

    # ------------------------------------------------------------ softs
    def softs(self):
        T, R = self.T, self.R
        ch, alt = {}, {}
        ks = ("coffee", "cocoa", "sugar", "cotton")
        cf, cc = R["coffee"], R["cocoa"]
        ye = self.C["cocoa_yearend"]
        H = head(T("咖啡、可可和其他软商品", "Coffee, cocoa and other softs"), T(f"咖啡每磅 <b>{cf['last']:.2f} 美元</b>，今年 <b class='{te.cls(cf['ytd'])}'>{pct(cf['ytd'], 0)}</b>。可可每吨 <b>{cc['last']:,.0f} 美元</b>，只有 2024 年底的一半。棉花今年 <b class='{te.cls(R['cotton']['ytd'])}'>{pct(R['cotton']['ytd'], 0)}</b>，全球库存降到十几年最低。",
                                                                     f"Coffee is <b>${cf['last']:.2f}</b> a pound, <b class='{te.cls(cf['ytd'])}'>{pct(cf['ytd'], 0)}</b> this year. Cocoa is <b>${cc['last']:,.0f}</b> a tonne, half its price at the end of 2024. Cotton is <b class='{te.cls(R['cotton']['ytd'])}'>{pct(R['cotton']['ytd'], 0)}</b>, with world stocks the lowest in well over a decade."),
                 f"${cf['last']:.2f}", T(f"咖啡每磅，{self.day(cf['day'])}", f"coffee, a pound, {self.day(cf['day'])}"))
        H += self.race(ks, ch, alt, T("咖啡、可可、糖、棉花", "Coffee, cocoa, sugar and cotton"))
        # ---- the raw material in what you buy
        lb = 453.592
        y5 = lambda k: R[k]["last"] / (1 + R[k]["y5"] / 100)  # noqa: E731
        items = [("一杯咖啡（熟豆 15 克）", "A cup of coffee (15 g of roast beans)", "coffee", 15 / .84 / lb, 100), ("一块 100 克黑巧（含可可 70%）", "A 100 g bar of 70% dark chocolate", "cocoa", 70 / .8 / 1e6, 100), ("一罐 330 毫升可乐（糖 35 克）", "A 330 ml can of cola (35 g of sugar)", "sugar", 35 / lb, 1), ("一件纯棉 T 恤（用棉约 200 克）", "A cotton T-shirt (about 200 g of cotton)", "cotton", 200 / lb, 1)]
        rows = []
        for z, e, k, q, f in items:
            a, b = R[k]["last"] * q * f, y5(k) * q * f
            fm = lambda v: f"{v:.1f} 美分（{v / 100 * self.cny:.2f} 元）" if self.zh else f"{v:.1f}¢"  # noqa: E731
            rows.append([T(z, e), fm(a), f"{b:.1f}{T(' 美分', '¢')}", self.col((a / b - 1) * 100)])
        cup = R["coffee"]["last"] * items[0][3] * 100
        H += sec(T(f"原料在成品里值多少：一杯咖啡的豆子约 {cup:.0f} 美分", f"What the raw material costs: about {cup:.0f} cents of beans in a cup"), T("按期货价算，只算原料。烘焙会让咖啡豆减重约 16%，可可豆做成可可液块约剩八成。你付的钱大部分是人工、房租、品牌和税。", "At futures prices, raw material only. Roasting takes about 16% off coffee's weight, and cocoa beans yield about 80% cocoa mass. Most of what you pay is labour, rent, brand and tax."),
                 table([T("东西", ""), T("现在", "Now"), T("五年前", "Five years ago"), T("变化", "Change")], rows), None, True)
        # ---- cocoa
        rl = self.s["cocoa"]
        j = max(range(len(rl)), key=lambda i: rl[i] or 0)
        H += self.reals(("cocoa", "coffee", "sugar", "cotton"), ch, alt, T(f"可可的过山车：{self.day(self.m[j])}月均 {rl[j]:,.0f} 美元，现在 {cc['last']:,.0f} 美元", f"Cocoa's round trip: ${rl[j]:,.0f} on average in {self.day(self.m[j])}, ${cc['last']:,.0f} now"),
                        T("西非树老、病害加上坏天气，让可可在 2023 到 2024 年涨了四倍；高价之后需求下降、产量恢复，价格又跌回来。扣掉通胀，1977 年的可可是 2025 年初的两倍价钱。" if self.real("cocoa")[self.m.index("1977-07")] > max(v for v in self.real("cocoa")[-36:] if v) else "西非树老、病害加上坏天气，让可可在 2023 到 2024 年涨了四倍；高价之后需求下降、产量恢复，价格又跌回来。", "Ageing trees, disease and bad weather in West Africa took cocoa up fourfold in 2023–24; dear cocoa then cut demand, crops recovered and the price came back."))
        P = {k: self.crop(k) for k in ("coffee", "sugar", "cotton")}
        ct = P["cotton"][0]
        H += self.stocksuse(("cotton", "coffee", "sugar"), ch, alt, T(f"棉花库存够用 {P['cotton'][1]:.0f} 天，比上年度少 {P['cotton'][2] - P['cotton'][1]:.0f} 天", f"Cotton stocks cover {P['cotton'][1]:.0f} days, {P['cotton'][2] - P['cotton'][1]:.0f} fewer than last season"),
                            T(f"占用量的 {ct['s'][-1] / ct['u'][-1] * 100:.0f}%，是 2010/11 年度以来最低；{next(x[1] for x in ct['ts'] if x[0] == 'China') / ct['s'][-1] * 100:.0f}% 存在中国。咖啡够用 {P['coffee'][1]:.0f} 天，糖 {P['sugar'][1]:.0f} 天。", f"That is {ct['s'][-1] / ct['u'][-1] * 100:.0f}% of use, the lowest since 2010/11, and {next(x[1] for x in ct['ts'] if x[0] == 'China') / ct['s'][-1] * 100:.0f}% of it is in China. Coffee has {P['coffee'][1]:.0f} days, sugar {P['sugar'][1]:.0f}."), True)
        pr = {k: P[k][0] for k in P}
        H += sec(T(f"巴西说了算：全球 {pr['coffee']['tp'][0][1] / pr['coffee']['p'][-1] * 100:.0f}% 的咖啡、{pr['sugar']['tp'][0][1] / pr['sugar']['p'][-1] * 100:.0f}% 的糖", f"Brazil sets the tone: {pr['coffee']['tp'][0][1] / pr['coffee']['p'][-1] * 100:.0f}% of the coffee and {pr['sugar']['tp'][0][1] / pr['sugar']['p'][-1] * 100:.0f}% of the sugar"), T("所以巴西的一次霜冻或干旱就能推高全球咖啡价。甘蔗还能做乙醇，油价高时巴西糖厂会少做糖。可可约一半产自科特迪瓦和加纳。产量占比，2026/27 年度，美国农业部。", "One frost or drought there moves the world coffee price. Cane also makes ethanol, so mills produce less sugar when oil is dear. About half of all cocoa comes from Ivory Coast and Ghana. Shares of output, 2026/27, USDA."),
                 '<div class="tw2 gap n3">' + "".join(f"<div><h3>{self.n(k)}</h3>" + self.shares([(self.land(c), v / pr[k]["p"][-1] * 100, "") for c, v, _ in pr[k]["tp"][:5]]) + "</div>" for k in ("coffee", "sugar", "cotton")) + "</div>", "exp")
        ch["exp"] = dict(t="rows", r=[dict(n=self.n(k), s=self.land(c), v=v / pr[k]["p"][-1] / .4, t=f"{v / pr[k]['p'][-1] * 100:.0f}%", c=q) for k, q in (("coffee", "a"), ("sugar", "s"), ("cotton", "v")) for c, v, _ in pr[k]["tp"][:3]], sub=T("前三大产地占全球产量的比例，2026/27 年度，美国农业部", "The three largest producers' share of world output, 2026/27, USDA"), o=dict(val=70, lab=170))
        H += self.prices((*ks, "oj", "cattle", "hogs"), T("七种商品的价格", "Seven prices"), T(f"橙汁比 {R['oj']['top'][0][:4]} 年的最高价低 {(1 - R['oj']['last'] / R['oj']['top'][1]) * 100:.0f}%；活牛今年 4 月创下纪录，美国牛群数量处在几十年低位。", f"Orange juice is {(1 - R['oj']['last'] / R['oj']['top'][1]) * 100:.0f}% below its {R['oj']['top'][0][:4]} record. Cattle set a record this April, with the US herd the smallest in decades."), True)
        H += self.bets(ks, ch, alt)
        H += self.season("coffee", ch, True).replace(T("季节性：", "The seasons: "), T("咖啡的季节性：", "Coffee through the year: "))
        H += self.stocktable(self.group("food"), self.D["stocks"]["rows"], "stk", T("谁在买这些原料", "Who buys them"), T("原料涨价时这些公司成本上升，通常几个月到一年后才反映到利润里，因为它们会提前锁价。", "Dearer crops raise these companies' costs, usually months later, because they lock in prices ahead."), False, ch)
        H += self.newsec("softs", True)
        qas = [(T("为什么咖啡豆跌了，咖啡店没降价？", "Coffee fell, so why has the café not cut its prices?"), T(f"一杯里的豆子只值约 {cup:.0f} 美分，大头是房租和人工；连锁店还会提前几个月锁定豆价。", f"The beans in a cup cost about {cup:.0f} cents; rent and wages cost far more, and chains fix bean prices months ahead.")),
               (T("可可历史最高价是多少？", "What was cocoa's record?"), T("纽约可可期货在 2024 年 12 月到过每吨 1.2 万美元以上。", "New York futures traded above $12,000 a tonne in December 2024.")),
               (T("什么叫软商品？", "What are soft commodities?"), T("指种出来的、不是粮食也不是矿产的商品，主要是咖啡、可可、糖、棉花和橙汁。", "Crops that are neither grains nor mined: chiefly coffee, cocoa, sugar, cotton and orange juice."))]
        H += faq(qas, self.zh) + self.end([(BASE + "grains.html", T("粮食", "Grains")), (BASE + "oil.html", T("石油", "Oil")), (BASE, T("大宗商品总览", "All commodities"))], ("美国农业部", "USDA"))
        return self.write(BASE + "softs.html", T("咖啡、可可、糖、棉花价格走势和全球库存", "Coffee, cocoa, sugar and cotton prices and world stocks"),
                          T(f"咖啡每磅 {cf['last']:.2f} 美元，今年 {pct(cf['ytd'], 0)}；可可每吨 {cc['last']:,.0f} 美元；棉花 {pct(R['cotton']['ytd'], 0)}。一杯咖啡的豆子值多少钱、谁在产、库存够用几天，还有橙汁、活牛和生猪。", f"Coffee at ${cf['last']:.2f} a pound, {pct(cf['ytd'], 0)} this year; cocoa ${cc['last']:,.0f} a tonne; cotton {pct(R['cotton']['ytd'], 0)}. What the beans in a cup cost, who grows them, days of stocks, plus orange juice, cattle and hogs."), H, qas, ch, alt)

    def all(self):
        self.js = {}
        return [self.overview(), self.silver(), self.oil(), self.gas(), self.copper(), self.metals(), self.grains(), self.softs()]


def main():
    te.g.OUT = ROOT
    load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))  # noqa: E731
    D, C = load("data", "commodities.json"), load("content", "commodities.json")
    for lang in ("en", "zh"):
        print("wrote", *Com(lang, D, C).all())


if __name__ == "__main__":
    main()
