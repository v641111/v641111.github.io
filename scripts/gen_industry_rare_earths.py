# -*- coding: utf-8 -*-
"""The rare earths section: /industry/rare-earths/ (overview) and its eight pages, + /zh/.

    python scripts/gen_industry_rare_earths.py

Reads data/rare_earths.json (update_rare_earths.py, twice a day) and content/rare_earths.json (output, prices, export
figures, accounts, rules, projects and news, by hand). Shared parts are in sect_kit.py; the element board and the two
calculators are in assets/zx/rare-earths.js.
"""
import json
import os

from sect_kit import ROOT, Sect, bars, ctl, esc, faq, foot, head, pct, sec, svg, table, te, tiles

BASE = "/industry/rare-earths/"
# the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "elements.html", "The 17 Elements", "十七种元素"), (BASE + "supply.html", "Supply", "产量和储量"), (BASE + "prices.html", "Prices", "价格"), (BASE + "controls.html", "Export Controls", "出口管制"),
         (BASE + "magnets.html", "Magnets", "磁铁和需求"), (BASE + "projects.html", "Outside China", "海外供应链"), (BASE + "earnings.html", "Results", "龙头财报"), (BASE + "stocks.html", "Stocks", "稀土股")]
FLOOR = 110


class Re(Sect):
    base, pages, name, title = BASE, PAGES, "rare-earths", ("稀土", "Rare Earths")

    def __init__(self, lang, D, C):
        super().__init__(lang)
        self.C, self.S, self.cn = C, D["stocks"], D["cn"]["rows"]
        self.R = self.S["rows"]
        self.asof = max(self.R["MP"]["d"], C["asof"])
        self.fx = self.S["fx"]["CNY"]
        self.N = C["ndpr"]
        self.nd = self.N["v"] * 1e4 / 1.13 * self.fx / 1e3               # dollars a kilogram, without the 13% tax
        self.mag, self.L = C["mag"], sorted(C["land"], key=lambda r: (-r[3], -(r[4] or 0)))
        self.lm, self.lv = self.mag[-1]
        self.wt = C["mine"]["w"][-1] * 1e3
        self.cs = self.L[0][3] / self.wt
        self.q = C["q"]
        self.nl = [sum(e["c"] == k for e in C["el"]) for k in ("a", "o")]
        self.up = [r["ytd"] for g in C["stocks"] for s in g["rows"] if s[0] != "REMX" and (r := self.R.get(s[0])) and r["ytd"] is not None]
        self.W = self.says()

    # ------------------------------------------------------------ words
    def nm(self, e):
        return e["zh"] if self.zh else e["en"]

    def wan(self, v, d=0):
        """Tonnes."""
        return f"{v / 1e4:,.{d}f} 万吨" if self.zh and v >= 1e4 else self.T(f"{v:,.0f} 吨", f"{v:,.0f} t")

    def yi(self, v):
        """100 million yuan."""
        a, s = abs(v), "−" if v < 0 else ""
        return s + (f"{a:,.{1 if a >= 10 else 2}f} 亿" if self.zh else f"¥{a / 10:,.1f}B" if a >= 10 else f"¥{a * 100:,.0f}M")

    def ql(self, d):
        q = (int(d[5:7]) + 2) // 3
        return f"{d[2:4]}Q{q}" if self.zh else f"Q{q} {d[2:4]}"

    def ml(self, d):
        return f"{d[2:4]}/{int(d[5:7])}" if self.zh else te.month(d, False)[:3] + " " + d[2:4]

    def says(self):
        T, m, C = self.T, self.q["mp"], self.C
        dn = sum(v < 0 for v in self.up)
        y = C["gap"]["rows"]
        return dict(
            elements=(f"{sum(self.nl)} / 17", T("种在中国的出口管制清单上", "are on China’s control list"), T(f"{self.nl[0]} 种现在就要许可证，{self.nl[1]} 种暂停执行。最值钱的钕和镨不在清单上，但含镝、铽的磁铁在。", f"{self.nl[0]} need a licence now; {self.nl[1]} are suspended. Neodymium and praseodymium, where the money is, are not listed, but magnets containing dysprosium or terbium are.")),
            supply=(f"{self.cs * 100:.0f}%", T("全球矿产量来自中国", "of mine output is China’s"), T(f"2025 年全球 {self.wan(self.wt)}。美国排第二，占 {self.L[1][3] / self.wt * 100:.0f}%。缺的不是矿，是把它们分开的工厂。", f"The world mined {self.wan(self.wt)} in 2025, the US coming second with {self.L[1][3] / self.wt * 100:.0f}%. What is scarce is the plants that separate the ore.")),
            prices=(T(f"{self.N['v']:.1f} 万", f"${self.nd:,.0f}"), T(f"元/吨，镨钕氧化物，{self.day(self.N['d'])}", f"a kilo of NdPr oxide, {self.day(self.N['d'])}"), T(f"同一种氧化镝，鹿特丹的报价是中国的 {y[2][3] / y[2][2]:.0f} 倍。出口管制把一个市场切成了两个。", f"Dysprosium oxide is quoted in Rotterdam at {y[2][3] / y[2][2]:.0f} times the Chinese price. Export controls have split one market in two.")),
            controls=(T(f"{self.lv:,} 吨", f"{self.lv:,} t"), T(f"磁铁出口，{self.day(self.lm)}", f"of magnets exported, {self.day(self.lm)}"), T("比 2025 年 5 月的低点多了近四倍。中美休战延到 2027 年 7 月 10 日，但七种稀土的许可证一直没取消。", f"Nearly five times the low of May 2025. The truce now runs to 10 July 2027, yet licences on seven elements never went away.")),
            magnets=("94%", T("的烧结磁铁由中国生产", "of sintered magnets are made in China"), T("2005 年还只有一半，日本占另外近一半。一辆电动车大约要用 3 公斤。", "In 2005 it was half, with Japan making nearly all the rest. An electric car takes about 3 kg.")),
            projects=("14%", T("的海外磁铁需求能靠海外工厂满足", "of magnet demand abroad can be met abroad"), T("把已公布的扩产都算上，到 2035 年仍不到 20%。最缺的是磁铁厂，不是矿。", "Count every announced expansion and it is still under 20% in 2035. Magnet plants, more than mines, are the gap.")),
            earnings=(pct((m["rev"][-1] / m["rev"][-5] - 1) * 100, 0), T("MP Materials 三季度收入增长", "MP Materials’ third-quarter revenue growth"), T(f"镨钕产量第一次超过 1,000 吨，但还在亏损。北方稀土前九个月净利润 {self.yi(self.cn['600111'][-1][4])}元，增长 {self.cn['600111'][-1][6]:.0f}%。", f"It made over 1,000 t of NdPr for the first time and still lost money. Northern Rare Earth earned {self.yi(self.cn['600111'][-1][4])} in nine months, up {self.cn['600111'][-1][6]:.0f}%.")),
            stocks=(f"{dn} / {len(self.up)}", T("只稀土股今年下跌", "rare-earth stocks are down this year"), T(f"MP Materials {pct(self.R['MP']['ytd'], 0)}，Lynas {pct(self.R['LYC.AX']['ytd'], 0)}，北方稀土 {pct(self.R['600111.SS']['ytd'], 0)}。同期标普 500 {pct(self.R['^GSPC']['ytd'], 0)}。", f"MP Materials {pct(self.R['MP']['ytd'], 0)}, Lynas {pct(self.R['LYC.AX']['ytd'], 0)}, Northern Rare Earth {pct(self.R['600111.SS']['ytd'], 0)}. The S&P 500 is {pct(self.R['^GSPC']['ytd'], 0)}.")))

    def key(self):
        T = self.T
        return (f'<p class="ek"><span><i class="a"></i>{T(f"出口要许可证（{self.nl[0]} 种）", f"Export licence needed ({self.nl[0]})")}</span><span><i class="o"></i>{T(f"管制暂停中（{self.nl[1]} 种）", f"Controls suspended ({self.nl[1]})")}</span>'
                f'<span><i></i>{T("不在清单上", "Not listed")}</span></p>')

    def files(self, note, links):
        return foot(note, links, self.zh)

    # ------------------------------------------------------------ overview
    def overview(self):
        T, C, ch = self.T, self.C, {}
        t = "".join(f'<a class="e{e["c"]}" href="{self.p}{BASE}elements.html#{e["s"]}"><small>{e["z"]}</small><b>{e["s"]}</b><span>{self.nm(e)}</span></a>' for e in C["el"])
        r = self.R["MP"]
        H = (f'<header class="rh"><div><h1>{T("稀土", "Rare Earths")}</h1><p class="sub">{T("十七种金属，一年的磁材原料只值 64 亿美元，却卡着电动车、战机和机器人。矿不稀缺，稀缺的是分离和做磁铁的本事，而这两步九成以上在中国。", "Seventeen metals. The ones that go into magnets are a $6.4 billion market a year, yet cars, fighter jets and robots stop without them. The ore is not scarce. The skill to separate it and make magnets is, and over nine tenths of both is in China.")}</p></div>'
             f'<p class="hn"><b class="n">{T(f"{self.N["v"]:.2f} 万元/吨", f"${self.nd:,.1f}/kg")}</b><span>{T("镨钕氧化物，", "NdPr oxide, ")}{self.day(self.N["d"])}</span><span class="n {te.cls(self.N["v"] - self.N["y0"])}">{T("今年 ", "")}{pct((self.N["v"] / self.N["y0"] - 1) * 100, 0)}{T("", " this year")}</span></p>'
             f'<nav class="eb" aria-label="{T("十七种稀土元素", "The seventeen rare earths")}">{t}<a class="all" href="{self.p}{BASE}elements.html"><b>→</b><span>{T("逐个看", "All 17")}</span></a></nav>{self.key()}</header>')
        H += self.entries(self.W)
        st = [(T("开采", "Mining"), 60, T("2024 年磁材稀土矿", "magnet rare earths mined, 2024")), (T("分离提纯", "Refining"), 91, T("把元素一种种分开", "pulling the elements apart")), (T("烧结磁铁", "Sintered magnets"), 94, T("2005 年是 50%", "50% in 2005"))]
        ch["chain"] = dict(t="rows", sub=T("中国在磁材稀土各环节的全球份额，2024 年", "China’s share of each stage for magnet rare earths, 2024"), num=["94%", T("烧结磁铁", "of sintered magnets")], r=[dict(n=a, s=c, v=b / 100, t=f"{b}%", c="a") for a, b, c in st], disc=T("数据：国际能源署", "Data: IEA (CC BY 4.0)"), o=dict(val=70, lab=190))
        H += sec(T("越往下游，中国的份额越高", "The further downstream, the larger China’s share"), T("中国在磁材稀土每一步的全球份额，2024 年。", "China’s share of each step for magnet rare earths, 2024."), bars([(a, c, b / 100, f"{b}%", "a") for a, b, c in st]), "chain", True)
        ch["mag"] = self.magchart()
        H += sec(T(f"磁铁出口已经回到管制前的水平", "Magnet exports are back to where they were before the controls") if self.lv > 5000 else T("磁铁出口又降下来了", "Magnet exports have fallen again"),
                 T(f"前 11 个月 {C['magy']['ytd']:,} 吨，同比多 {C['magy']['ytdc']}%。最低点是管制后第二个月的 1,238 吨。", f"{C['magy']['ytd']:,} t in eleven months, up {C['magy']['ytdc']}%. The low was 1,238 t, in the second month of licensing."), svg("mag", T("中国每月磁铁出口", "China’s monthly magnet exports")), "mag")
        H += self.two((T("最近发生了什么", "What has happened"), self.news(C["news"])), (T("接下来看什么", "What comes next"), self.news([r for r in C["next"] if r["date"] >= self.asof[:len(r["date"])]])), True)
        qas = [(T("稀土为什么重要？", "Why do rare earths matter?"), T("加入稀土的磁铁，同样大小磁力强得多，电动车电机、风机、战机、硬盘、机器人都靠它。用量不大，但几乎没有替代品。", "Magnets made with them are far stronger for their size. Electric motors, wind turbines, jets, disk drives and robots rely on them, in small amounts with few substitutes.")),
               (T("稀土真的稀有吗？", "Are rare earths actually rare?"), T("不稀有。铈在地壳里和铜差不多多，最少的铥也比黄金常见近 200 倍。难的是它们混在一起、化学性质接近，分开很费事。", "No. Cerium is about as common as copper, and even thulium is nearly 200 times more common than gold. They occur mixed together and are chemically alike, so separating them is the hard part.")),
               (T("中国现在限制哪些稀土出口？", "Which rare earths does China restrict?"), T("钐、钆、铽、镝、镥、钪、钇七种，以及含它们的磁铁，从 2025 年 4 月 4 日起出口要许可证。另外五种的管制暂停执行。", "Samarium, gadolinium, terbium, dysprosium, lutetium, scandium and yttrium, and magnets containing them, have needed export licences since 4 April 2025. Controls on five more are suspended.")),
               (T("美国有自己的稀土吗？", "Does the United States have its own?"), T(f"有。加州 Mountain Pass 2025 年产了约 {self.wan(self.L[1][3], 1)}，全球第二。缺的是重稀土分离和磁铁厂，MP Materials 等公司正在补。", f"Yes. Mountain Pass in California made about {self.wan(self.L[1][3])} in 2025, second in the world. It lacks heavy-element refining and magnet plants, which MP Materials and others are building."))]
        H += faq(qas, self.zh)
        H += self.files(T("产量和储量来自美国地质调查局，产业链份额来自国际能源署《Rare Earth Elements》（CC BY 4.0），出口数据来自中国海关。", "Output and reserves: US Geological Survey. Shares along the chain: IEA, Rare Earth Elements (CC BY 4.0). Exports: China customs."),
                        [("/industry/tesla/optimus.html", T("特斯拉机器人", "Tesla’s robot")), ("/industry/commodities/", T("大宗商品", "Commodities")), ("/stock/MP.html", T("MP Materials 个股页", "MP Materials stock page"))])
        return self.write(BASE, T("稀土：价格、出口管制、产量、磁铁和稀土股", "Rare earths: prices, China’s export controls, supply, magnets and stocks"),
                          T(f"中国占全球稀土矿 {self.cs * 100:.0f}%、磁铁 94%。十七种元素、镨钕和镝铽价格、出口管制时间线、每月磁铁出口、海外项目进度和稀土股，持续更新。", f"China mines {self.cs * 100:.0f}% of the world’s rare earths and makes 94% of the magnets. All 17 elements, prices, export controls, monthly magnet exports, projects abroad and stocks."), H, qas, ch)

    def magchart(self):
        T, M = self.T, self.mag
        nt = {"2025-04": T("4 月 4 日起要许可证", "Licences from 4 April"), "2025-05": T("最低点", "The low"), "2025-11": T("10 月的新措施暂停", "October’s package suspended")}
        return dict(t="cols", f="n", l=[self.ml(d) for d, _ in M], s=[dict(n=T("吨", "tonnes"), c="a", y=[v for _, v in M])], notes=[nt.get(d, "") for d, _ in M], num=[T(f"{self.lv:,} 吨", f"{self.lv:,} t"), "", self.day(self.lm)], sub=T("中国每月出口的稀土永磁体，吨", "China’s exports of rare-earth magnets each month, tonnes"))

    # ------------------------------------------------------------ elements
    def elements(self):
        T, C = self.T, self.C
        E = C["el"]
        g = dict(l=T("轻稀土", "Light"), m=T("中稀土", "Medium"), h=T("重稀土", "Heavy"), s=T("单独一类", "On its own"))
        cc = {"a": T("出口要许可证", "Licence needed"), "o": T("管制暂停中", "Controls suspended"), "": T("不在清单上", "Not listed")}
        H = head(T("十七种元素", "The 17 Elements"), T(f"它们总是长在一起，挖一种就得把其余的一起挖出来。能卖钱的只有几种：做磁铁的钕、镨、镝、铽占了市场价值的 <b>96%</b>。", "They occur together, so mining one brings up the rest. Few earn money: the four that go into magnets, neodymium, praseodymium, dysprosium and terbium, make up <b>96%</b> of the market’s value."), f"{sum(self.nl)} / 17", T("在中国的出口管制清单上", "on China’s export-control list"))
        b = "".join(f'<button type="button" class="e{e["c"]}{" mg" if e.get("m") else ""}" data-s="{e["s"]}"><small>{e["z"]}</small><b>{e["s"]}</b><span>{self.nm(e)}</span></button>' for e in E)
        H += (f'<section class="tp"><div class="cts"><div class="sg" id="em"><button type="button" data-v="c" class="on">{T("按管制", "By control")}</button><button type="button" data-v="p">{T("按价格", "By price")}</button><button type="button" data-v="m">{T("按用途", "By use")}</button></div></div>'
              f'<h2 data-s="board">{T("点一种，看它用在哪、值多少钱", "Pick one to see its use and its price")}</h2><div class="eb big" id="eb">{b}</div><div id="ek">{self.key()}</div><div class="ed" id="ed"></div></section>')
        P = sorted((e for e in E if e["p"]), key=lambda e: -e["p"][-1])
        import math
        lg = lambda v: (math.log10(v) - math.log10(.8)) / (math.log10(1100) - math.log10(.8))  # noqa: E731
        us = lambda v: f"${v:,.{0 if v >= 20 else 2 if v < 10 else 1}f}"  # noqa: E731
        ch = dict(pr=dict(t="rows", sub=T("2025 年平均价，美元/公斤，横条按对数画", "Average price in 2025, dollars a kilogram, log scale"), num=[us(P[0]["p"][-1]), self.nm(P[0])], r=[dict(n=self.nm(e), s="", v=lg(e["p"][-1]), t=us(e["p"][-1]), c="a" if e.get("m") else "g") for e in P], o=dict(val=80, lab=120)))
        rows = []
        for e in P:
            o = e["p"][0]
            rows.append((self.nm(e), e["u"][0 if self.zh else 1], lg(e["p"][-1]), us(e["p"][-1]), "a" if e.get("m") else "g", self.col((e["p"][-1] / o - 1) * 100) if o else "—"))
        H += sec(T("最贵的和最便宜的，差一千倍", "A thousandfold between the dearest and the cheapest"), T("2025 年平均价，氧化物，美元/公斤。橙色是磁材用的。横条按对数画。", "Average oxide price in 2025, dollars a kilogram. Amber marks magnet elements. Bars are on a log scale."),
                 '<div class="wid">' + bars(rows, (T("元素", "Element"), "", T("2025 年", "2025"), T("比 2021 年", "since 2021"))) + "</div>", "pr", True)
        H += sec(T("全部元素一张表", "All of them in one table"), T("价格是 2025 年平均，美元/公斤。", "Prices are 2025 averages, dollars a kilogram."),
                 table([T("元素", "Element"), T("类别", "Group"), T("主要用途", "Main uses"), T("价格", "Price"), T("出口管制", "Export control")], [[f'{self.nm(e)} {e["s"]}', g[e["g"]], e["u"][0 if self.zh else 1], us(e["p"][-1]) if e["p"] else "—", f'<em class="ct x{e["c"] or "n"}">{cc[e["c"]]}</em>'] for e in E], 3).replace('class="tb"', 'class="tb eltb"'))
        qas = [(T("轻稀土和重稀土有什么区别？", "What separates light from heavy rare earths?"), T("按原子序数分。轻稀土（镧、铈、镨、钕）矿多、产量大；重稀土（镝、铽、镥等）少得多，主要来自中国南方和缅甸的离子型黏土矿，也最受管制影响。", "Atomic number. Light ones such as lanthanum, cerium and neodymium are plentiful. Heavy ones such as dysprosium and terbium are scarcer, come mostly from clays in southern China and Myanmar, and are hit hardest by controls.")),
               (T("哪种稀土最贵？", "Which rare earth costs the most?"), T(f"2025 年平均价里，铽最贵，每公斤 {us(P[0]['p'][-1])}，其次是镥。", f"Terbium, at {us(P[0]['p'][-1])} a kilogram on average in 2025, followed by lutetium."))]
        H += faq(qas, self.zh) + self.files(T("价格是美国地质调查局刊载的氧化物年平均价。", "Annual average oxide prices as published by the US Geological Survey."), [(BASE + "prices.html", T("价格走势", "Price history")), (BASE + "controls.html", T("出口管制", "Export controls"))])
        js = dict(el=[dict(s=e["s"], z=e["z"], n=self.nm(e), g=g[e["g"]], c=e["c"], cc=cc[e["c"]], m=e.get("m", 0), u=e["u"][0 if self.zh else 1], t=e["n"][0 if self.zh else 1], p=e["p"]) for e in E])
        return self.write(PAGES[1][0], T("十七种稀土元素：用途、价格和出口管制一览", "The 17 rare earth elements: uses, prices and export controls"), T("镧、铈、镨、钕、镝、铽等十七种稀土元素各用在哪、2025 年卖多少钱、哪些在中国的出口管制清单上，点一下就能看。", "What each of the 17 rare earths is used for, what it cost in 2025 and which are on China’s export-control list."), H, qas, ch, js=js)

    # ------------------------------------------------------------ supply
    def supply(self):
        T, C, M, L, ch = self.T, self.C, self.C["mine"], self.L, {}
        us5 = M["us"][-1] / M["us"][-6]
        H = head(T("产量和储量", "Output & Reserves"), T(f"2025 年全球挖了 <b>{self.wan(self.wt)}</b>，是 2015 年的 {M['w'][-1] / M['w'][M['y'].index(2015)]:.0f} 倍。中国占 <b>{self.cs * 100:.0f}%</b>，美国 <b>{L[1][3] / self.wt * 100:.0f}%</b>。", f"The world mined <b>{self.wan(self.wt)}</b> in 2025, {M['w'][-1] / M['w'][M['y'].index(2015)]:.0f} times as much as in 2015. China made <b>{self.cs * 100:.0f}%</b> and the US <b>{L[1][3] / self.wt * 100:.0f}%</b>."), f"{self.cs * 100:.0f}%", T("来自中国，2025 年", "from China, 2025"))
        ot = [max(0, round(w - a - b - c - d, 1)) for w, a, b, c, d in zip(M["w"], M["cn"], M["us"], M["au"], M["mm"])]
        k = lambda v: [round(x * 1e3) for x in v]  # noqa: E731
        ch["mine"] = dict(t="cols", f="k", stack=1, l=[str(y) for y in M["y"]], s=[dict(n=T("中国", "China"), c="a", y=k(M["cn"])), dict(n=T("美国", "United States"), c="v", y=k(M["us"])), dict(n=T("澳大利亚", "Australia"), c="s", y=k(M["au"])), dict(n=T("缅甸", "Myanmar"), c="p", y=k(M["mm"])), dict(n=T("其他", "Others"), c="g", y=k(ot))], num=[self.wan(self.wt), "", "2025"], sub=T("每年的矿产量，稀土氧化物，吨", "Mine output each year, tonnes of rare-earth oxide"))
        H += sec(T("美国从第二大产地到停产，再回到第二", "America went from second place to nothing and back"), ch["mine"]["sub"] + T("。", "."), svg("mine", T("各国稀土产量", "Rare earth output by country"), True), "mine", True)
        H += f'<section><div class="tw2 n3"><div><h3>{T("九十年代末：便宜赢了", "Late 1990s: cheap wins")}</h3><p>{T("加州 Mountain Pass 因为废水泄漏和低价竞争，1998 年起基本停产。中国从 1995 年的 4.8 万吨增到 2010 年的 13 万吨，占全球 98%。", "Mountain Pass in California all but closed in 1998 after a waste-water spill and years of low prices. China went from 48,000 t in 1995 to 130,000 t in 2010, 98% of the world.")}</p></div>' \
             f'<div><h3>{T("2010 年：第一次断供", "2010: the first squeeze")}</h3><p>{T("中国收紧配额，日本出钱扶持澳洲 Lynas。Mountain Pass 重开，母公司 2015 年破产，2017 年由现在的 MP Materials 接手。", "China cut quotas and Japan backed Lynas in Australia. Mountain Pass reopened, its owner went bankrupt in 2015, and what is now MP Materials took over in 2017.")}</p></div>' \
             f'<div><h3>{T("现在：矿够了，后面不够", "Now: enough ore, not enough after it")}</h3><p>{T("2024 年美国还出口了 3.75 万吨矿石和化合物，2025 年降到 1.4 万吨，因为 MP 停止了向中国发货，改为自己分离。", "In 2024 the US still shipped out 37,500 t of ore and compounds. In 2025 it was 14,000 t: MP stopped selling to China and began refining its own.")}</p></div></div></section>'
        mx = L[0][3]
        ch["land"] = dict(t="rows", sub=T("2025 年矿产量，稀土氧化物", "Mine output in 2025, rare-earth oxide"), num=[f"{self.cs * 100:.0f}%", T("来自中国", "from China")], r=[dict(n=r[0 if self.zh else 1], s="", v=r[3] / mx, t=self.wan(r[3], 1), c="a" if i == 0 else "g") for i, r in enumerate(L[:9])], o=dict(val=110, lab=140))
        tr = []
        for r in L:
            cg = (r[3] / r[2] - 1) * 100 if r[2] else None
            tr.append([r[0 if self.zh else 1], f"{r[3]:,}" if r[3] else "—", f"{r[3] / self.wt * 100:.1f}%" if r[3] else "—", self.col(cg) if cg is not None else "—", (T(f"{r[4] / 1e4:,.0f} 万", f"{r[4] / 1e6:.1f}M")) if r[4] else "—"])
        H += sec(T("储量多的国家，不一定挖得出来", "Having it is not the same as mining it"), T("越南、巴西、格陵兰储量不小，产量几乎可以忽略。2025 年产量和储量，吨。", "Vietnam, Brazil and Greenland hold plenty and mine next to nothing. Output in 2025 and reserves, tonnes."),
                 table([T("国家和地区", "Country"), T("产量", "Output"), T("份额", "Share"), T("比上年", "On the year"), T("储量", "Reserves")], tr), "land")
        H += self.two((T("缅甸：重稀土的暗门", "Myanmar: the back door for heavies"), f'<p>{T("全球矿产的镝和铽，四成以上来自缅甸克钦邦，运到中国分离。2024 年底当地战事和封关让产量掉下来，2025 年只有 2.2 万吨，约为 2023 年的一半。", "Over 40% of the dysprosium and terbium mined comes from Kachin State and goes to China for refining. Fighting and border closures cut output to 22,000 t in 2025, about half of 2023.")}</p><p>{T("中国加缅甸，占全球重稀土矿的 83%。这也是欧美盯着巴西黏土矿的原因：地质类型相同，不用经过中国。", "China and Myanmar together mine 83% of the world’s heavies. That is why the West is drawn to Brazil’s clays: the same geology, without passing through China.")}</p>'),
                      (T("配额不再公布了", "The quotas have gone quiet"), f'<p>{T("中国每年给两大集团下开采和分离指标。2024 年是 27 万吨开采、25.4 万吨分离。2025 年和 2026 年的数字都没有公布。", "Each year China sets mining and refining limits for two state groups. For 2024 they were 270,000 t and 254,000 t. Those for 2025 and 2026 were never published.")}</p><p>{T("离子型重稀土指标全部归中国稀土集团，轻稀土大头归北方稀土。2026 年 12 月起，超指标开采最高罚违法所得的十倍。", "China Rare Earth Group holds every quota for heavy clays; Northern Rare Earth has most of the light ones. Since December 2026, mining over quota can cost ten times the gains.")}</p>'), True)
        qas = [(T("哪个国家稀土最多？", "Which country has the most rare earths?"), T("中国，储量 4,400 万吨，约占已知总量的一半多；其次是巴西 1,100 万吨、澳大利亚 630 万吨。", "China, with 44 million tonnes, more than half of what is known; then Brazil with 11 million and Australia with 6.3 million.")),
               (T("美国稀土靠进口吗？", "Does the US rely on imports?"), T("2025 年美国用的稀土化合物和金属，净进口占 67%，2023 年还在 90% 以上。2021 到 2024 年的进口有 71% 来自中国。重稀土仍然全部靠进口。", "Net imports covered 67% of the compounds and metals it used in 2025, down from over 90% in 2023. From 2021 to 2024, 71% of imports came from China. Heavy rare earths are still entirely imported."))]
        H += faq(qas, self.zh) + self.files(T("产量和储量来自美国地质调查局历年《Mineral Commodity Summaries》，各年取最后一次修订。", "US Geological Survey, Mineral Commodity Summaries, each year at its latest revision."), [(BASE + "projects.html", T("海外供应链", "Supply outside China")), (BASE + "earnings.html", T("龙头财报", "Company results"))])
        return self.write(PAGES[2][0], T("全球稀土产量和储量：中国、美国、澳大利亚、缅甸历年数据", "Rare earth production and reserves by country, 1995 to 2025"), T(f"2025 年全球稀土产量 {self.wan(self.wt)}，中国占 {self.cs * 100:.0f}%。1995 年以来各国产量、储量排名、缅甸重稀土和中国的开采指标。", f"World output was {self.wan(self.wt)} in 2025, {self.cs * 100:.0f}% of it from China. Output since 1995, reserves by country, Myanmar’s heavy rare earths and China’s quotas."), H, qas, ch)

    # ------------------------------------------------------------ prices
    def prices(self):
        T, C, N, ch = self.T, self.C, self.N, {}
        Q, G, Lg = C["conc"], C["gap"]["rows"], C["long"]
        H = head(T("价格", "Prices"), T(f"镨钕氧化物是行业的风向标，{self.day(N['d'])}每吨 <b>{N['v'] * 1e4:,.0f} 元</b>（含税），折合每公斤 <b>${self.nd:,.0f}</b>（不含税）。今年{'涨' if N['v'] > N['y0'] else '跌'}了 <b>{abs(N['v'] / N['y0'] - 1) * 100:.0f}%</b>，大部分涨幅在一月。", f"NdPr oxide sets the tone. On {self.day(N['d'])} it was <b>¥{N['v'] * 1e4:,.0f}</b> a tonne with tax, or <b>${self.nd:,.0f}</b> a kilogram without. It has {'risen' if N['v'] > N['y0'] else 'fallen'} <b>{abs(N['v'] / N['y0'] - 1) * 100:.0f}%</b> this year, most of it in January."), f"${self.nd:,.0f}", T("每公斤镨钕氧化物，不含税", "a kilogram of NdPr oxide, without tax"))
        ch["conc"] = dict(t="cols", f="n", lab=52, l=[self.ql(d) for d, _ in Q], s=[dict(n=T("元/吨", "yuan a tonne"), c="a", y=[v for _, v in Q])], num=[T(f"{Q[-1][1]:,} 元/吨", f"¥{Q[-1][1]:,}"), "", self.ql(Q[-1][0])], sub=T("北方稀土每季度从包钢买精矿的价格，元/吨，不含税", "What Northern Rare Earth pays for concentrate each quarter, yuan a tonne without tax"))
        H += sec(T(f"精矿两年涨了 {(Q[-1][1] / next(v for d, v in Q if d == '2024-10') - 1) * 100:.0f}%，矿端开始分到钱", f"Concentrate is up {(Q[-1][1] / next(v for d, v in Q if d == '2024-10') - 1) * 100:.0f}% in two years"), ch["conc"]["sub"] + T("。按上一季度的氧化物价格算出来，每季度头十天公布。", ". Set from the previous quarter’s oxide prices, in the first ten days of each quarter."), svg("conc", T("稀土精矿价格", "Concentrate price")), "conc", True)
        ch["gap"] = dict(t="rows", sub=T("欧洲报价是中国价格的几倍，2026 年 12 月", "European quotes as a multiple of Chinese prices, December 2026"), num=[f"{G[3][3] / G[3][2]:.0f}×", G[3][0 if self.zh else 1]], r=[dict(n=r[0 if self.zh else 1], s=f"${r[2]:,.0f} → ${r[3]:,.0f}", v=min(1, r[3] / r[2] / (G[3][3] / G[3][2])), t=f"{r[3] / r[2]:.1f}×" if r[3] / r[2] < 100 else f"{r[3] / r[2]:.0f}×", c="a") for r in reversed(G)], o=dict(val=70, lab=230))
        H += sec(T("同一种东西，两个价格", "The same powder at two prices"), T("美元/公斤，2026 年 12 月。镨钕不用许可证，两地价格几乎一样；要许可证的三种，差 6 倍到 100 多倍。中国以外的报价成交很少，只能说明有多缺。", "Dollars a kilogram, December 2026. NdPr needs no licence and costs the same in both places. The three that do cost six to over a hundred times as much. Trades abroad are few, so the quotes show scarcity more than value."),
                 table([T("品种", "Oxide"), T("中国出口价", "Leaving China"), T("鹿特丹报价", "In Rotterdam"), T("倍数", "Multiple")], [[r[0 if self.zh else 1], f"${r[2]:,.0f}" if r[2] >= 20 else f"${r[2]:.1f}", f"${r[3]:,.0f}", f'<b class="mx">{r[3] / r[2]:.{0 if r[3] / r[2] > 20 else 1}f}×</b>'] for r in G]), "gap")
        X = [f"{y}-01-01" for y in Lg["y"]]
        ch["long"] = dict(t="line", f="d0", log=1, yr=1, x=X, s=[dict(n=T(a, b), c=c, y=Lg[k]) for k, a, b, c in (("Tb", "铽", "Terbium", "s"), ("Dy", "镝", "Dysprosium", "v"), ("Nd", "钕", "Neodymium", "a"), ("Eu", "铕", "Europium", "p"))], sub=T("氧化物价格，美元/公斤，纵轴按对数画；2010 到 2013 年取年底价，之后取年平均", "Oxide prices, dollars a kilogram, log scale; year-end to 2013, yearly averages after"), num=["$3,790 → $27", T("铕", "Eu"), T("2011 到 2025 年，美元/公斤", "Europium, 2011 to 2025, a kilogram")])
        H += sec(T("2011 年那次暴涨，几乎全还回去了", "The spike of 2011 was almost all given back"), ch["long"]["sub"] + T("。", "."), svg("long", T("稀土价格走势", "Rare earth prices"), True, " tall"), "long", True)
        H += f'<section><div class="tw2"><div><h2>{T("铕的教训", "What europium teaches")}</h2><p>{T("2011 年铕卖到每公斤 3,790 美元，全靠荧光灯的红粉。价格一高，厂家加速换成 LED，需求就没了。2025 年只剩 27 美元，再也没回来。", "In 2011 europium, the red in fluorescent lamps, sold for $3,790 a kilogram. The price sped the switch to LEDs, and demand vanished. It was $27 in 2025 and never recovered.")}</p><p>{T("价格能暴涨，也能把自己的需求涨没。镝就在走这条路：磁铁厂已经靠晶界扩散等工艺把用量降下来。", "High prices can destroy the demand behind them. Dysprosium is on that road: magnet makers already use less by diffusing it only along the grain edges.")}</p></div>' \
             f'<div><h2>{T("为什么涨跌这么大", "Why it swings so much")}</h2><p>{T("国际能源署算过，稀土价格的波动是天然气的两倍、石油的三倍。市场太小，磁材稀土一年才 64 亿美元，一份公告或一批囤货就能改变方向。", "The IEA puts the volatility at twice that of natural gas and three times oil. The market is tiny, $6.4 billion a year for magnet elements, so one notice or one round of hoarding can turn it.")}</p><p>{T("镧和铈占产量近一半，几乎不值钱。镨钕涨价时，它们跟着越挖越多，越多越便宜。", "Lanthanum and cerium are almost half the volume and worth next to nothing. When NdPr rises, more of them come up with it, and they get cheaper still.")}</p></div></div></section>'
        H += (f'<section class="light calc"><h2 data-s="floor">{T("美国的保底价，现在补多少", "What America’s price floor pays today")}</h2><p class="sub">{T("美国国防部答应 MP Materials：镨钕低于每公斤 110 美元，差价由政府补，从 2025 年 10 月起，为期十年。", "The Pentagon promised MP Materials $110 a kilogram for NdPr for ten years from October 2025, and pays the difference when the market is lower.")}</p>'
              f'<div class="cv"><div class="cvi"><label>{T("中国价格，元/吨，含税", "Chinese price, yuan a tonne with tax")}<input id="np" inputmode="decimal" value="{N["v"] * 1e4:,.0f}"></label><label>{T("1 美元换多少人民币", "Yuan to the dollar")}<input id="nx" inputmode="decimal" value="{1 / self.fx:.2f}"></label><label>{T("MP 每季度卖出，吨", "MP’s sales a quarter, tonnes")}<input id="ns" inputmode="decimal" value="{self.q["mp"]["sold"][-1]:,}"></label></div>'
              f'<div><div class="res"><div><small>{T("折合每公斤，不含税", "A kilogram, without tax")}</small><b class="n" id="nv"></b></div><p id="nt"></p></div><div class="fl0" id="nb"></div></div></div></section>')
        qas = [(T("现在稀土多少钱一吨？", "What do rare earths cost now?"), T(f"镨钕氧化物 {self.day(N['d'], 1)}每吨约 {N['v']:.2f} 万元，含税；镨钕金属约 {N['m']:.1f} 万元。镧、铈每吨只要一万元上下。", f"NdPr oxide was about ¥{N['v'] * 1e4:,.0f} a tonne with tax on {self.day(N['d'], 1)}, and NdPr metal about ¥{N['m'] * 1e4:,.0f}. Lanthanum and cerium cost a dollar or two a kilogram.")),
               (T("为什么国外的镝、铽贵这么多？", "Why are dysprosium and terbium so much dearer abroad?"), T("中国从 2025 年 4 月起要求出口许可证，审批慢、量少，而中国以外几乎没有别的货源。", "China has required export licences since April 2025. Approvals are slow and small, and there is hardly any other source."))]
        H += faq(qas, self.zh) + self.files(T("镨钕价格来自包头稀土产品交易所，精矿价格来自北方稀土公告，境内外价差来自行业报价，历年价格来自美国地质调查局。", "NdPr from the Baotou exchange, concentrate from Northern Rare Earth’s notices, the two-market prices from trade quotes, yearly prices from the US Geological Survey."), [(C["concurl"], T("精矿价格公告", "Concentrate price notice")), (BASE + "elements.html", T("每种元素的价格", "Price of each element"))])
        return self.write(PAGES[3][0], T("稀土价格走势：镨钕、镝、铽、精矿价格和中外价差", "Rare earth prices: NdPr, dysprosium, terbium and the gap with China"), T(f"镨钕氧化物最新 {N['v']:.2f} 万元/吨。北方稀土精矿季度价、2010 年以来钕镝铽铕的价格，以及中国和欧洲的价差。", f"NdPr oxide at ${self.nd:,.0f} a kilogram. Concentrate prices each quarter, neodymium, dysprosium, terbium and europium since 2010, and the gap between China and Europe."), H, qas, ch, js=dict(fl=FLOOR))

    # ------------------------------------------------------------ controls
    def controls(self):
        T, C, ch = self.T, self.C, {}
        V, nx = C["totv"], next((r for r in C["next"] if r["date"] >= self.asof), C["next"][-1])
        H = head(T("出口管制", "Export Controls"), T(f"<b>{self.nl[0]} 种</b>稀土和含它们的磁铁，从 2025 年 4 月起出口要逐单申请许可证，至今没有取消。2025 年 10 月追加的更严措施正在暂停，休战期到 <b>2027 年 7 月 10 日</b>。", f"Since April 2025, <b>{self.nl[0]}</b> rare earths and magnets containing them have needed a licence to leave China, and still do. The harsher package of October 2025 is suspended, with a truce to <b>10 July 2027</b>."), f"{self.lv:,}", T(f"吨磁铁出口，{self.day(self.lm)}", f"tonnes of magnets exported, {self.day(self.lm)}"))
        ch["mag"] = self.magchart()
        lo = min(self.mag, key=lambda r: r[1])
        H += sec(T(f"一纸公告，两个月少了 {(1 - lo[1] / self.mag[0][1]) * 100:.0f}%", f"One notice cut exports {(1 - lo[1] / self.mag[0][1]) * 100:.0f}% in two months"), ch["mag"]["sub"] + T(f"。2025 年全年 {C['magy']['y25']:,} 吨，今年前 11 个月已经 {C['magy']['ytd']:,} 吨。", f". {C['magy']['y25']:,} t in all of 2025 and {C['magy']['ytd']:,} t in the first eleven months of this year."), svg("mag", T("每月磁铁出口", "Monthly magnet exports")), "mag", True)
        dst = C["dest"]["rows"]
        H += self.two((T("最近一个月去了哪里", "Where they went last month"), bars([(r[0 if self.zh else 1], r[3 if self.zh else 4], r[2] / self.lv, f"{r[2]:,}", "a" if i != 2 else "p") for i, r in enumerate(dst)]).replace('class="bk"', 'class="bk ds"') + f'<p class="nt">{self.day(C["dest"]["m"])}{T("，吨。横条是占总出口的比例。对日本的下降，发生在中国禁止向日本军事用户出口两用物项之后。", ", tonnes; bars show the share of all exports. The fall to Japan follows China’s ban on dual-use goods for its military users.")}</p>'),
                      (T("卖得少了，钱却多了", "Less sold, more earned"), tiles([(T("稀土出口量", "Export volume"), pct((V["t"] / V["t0"] - 1) * 100, 1), T(f"今年前 {V['m']} 个月，{V['t']:,.0f} 吨", f"{V['t']:,.0f} t in {V['m']} months"), te.cls(V["t"] - V["t0"])), (T("出口金额", "Export value"), pct((V["v"] / V["v0"] - 1) * 100, 1), T(f"{V['v'] / 100:.1f} 亿美元", f"${V['v']:,.0f}M"), te.cls(V["v"] - V["v0"]))]).replace('class="nw"', 'class="nw n2"')
                       + table([T("管制的三种", "Three controlled ones"), T("管制前", "Before"), T("管制后", "After"), T("变化", "Change")], [[r[0 if self.zh else 1], f"{r[2]:g}", f"{r[3]:g}", self.col((r[3] / r[2] - 1) * 100)] for r in C["heavy"]]) + f'<p class="nt">{T("月均出口，吨。管制前是 2024 年 1 月到 2025 年 3 月，管制后到 2026 年 10 月。", "Average tonnes a month: January 2024 to March 2025, then to October 2026.")}</p>'), False)
        st = {"on": T("在执行", "In force"), "off": T("暂停中", "Suspended"), "": ""}
        H += sec(T(f"从 2010 年到现在的 {len(C["law"])} 步", f"{len(C["law"])} steps since 2010"), "", '<ol class="tml">' + "".join(f'<li class="{k or "nk"}"><time>{self.day(d, True)}</time><p>{z if self.zh else e}</p>{f"<em>{st[k]}</em>" if k else ""}</li>' for d, z, e, k in C["law"]) + "</ol>", None, True)
        g = lambda k: "、".join(e["zh"] for e in C["el"] if e["c"] == k) if self.zh else ", ".join(e["en"].lower() for e in C["el"] if e["c"] == k)  # noqa: E731
        H += sec(T("现在到底管什么", "What is controlled today"), "", f'<div class="mk rl"><div><h3>{T("七种元素和含它们的磁铁", "Seven elements and magnets with them")}<em class="on">{st["on"]}</em></h3><p>{g("a")}{T("。普通钕铁硼如果加了镝或铽，也算在内。审批最长 45 个工作日，2025 年底起有信用的大客户可以拿一年期的通用许可。", ". Ordinary neodymium magnets count if they contain dysprosium or terbium. Review takes up to 45 working days; since late 2025 trusted buyers can get a one-year general licence.")}</p></div>'
                 f'<div><h3>{T("另外五种元素", "Five more elements")}<em>{st["off"]}</em></h3><p>{g("o")}{T("。2025 年 10 月公布，11 月起暂停。", ". Announced in October 2025, suspended from November.")}</p></div>'
                 f'<div><h3>{T("0.1% 规则", "The 0.1% rule")}<em>{st["off"]}</em></h3><p>{T("在中国以外生产的东西，只要中国稀土占价值 0.1% 以上，也要中国批准。国际能源署估计，如果全面执行，中国以外每年有 6.5 万亿美元的产值受影响。", "Goods made anywhere with Chinese rare earths worth 0.1% or more would need Beijing’s approval. The IEA estimates that full enforcement would put $6.5 trillion a year of output outside China at risk.")}</p></div>'
                 f'<div><h3>{T("提炼和磁铁技术", "Refining and magnet know-how")}<em class="on">{st["on"]}</em></h3><p>{T("2023 年 12 月起禁止出口提炼、分离技术。海外建厂慢，一个重要原因是找不到会做的人和设备。", "Extraction and separation technology has been barred from export since December 2023. Plants abroad are slow partly because people and equipment are hard to find.")}</p></div></div>')
        H += self.two((T("美国从 2027 年 1 月 1 日起收紧", "America tightens on 1 January 2027"), f'<p>{T("国防合同里的钕铁硼和钐钴磁铁，以前只看在哪里熔炼，现在从开采、分离开始，任何一步都不能在中国、俄罗斯、伊朗或朝鲜。", "For neodymium and samarium-cobalt magnets in defence contracts, only the melting used to count. Now no step may be in China, Russia, Iran or North Korea, starting with the mine.")}</p><p>{T("豁免也更难拿。行业协会说，符合要求的美国供应最早要到 2028 年才够。现成的商用产品和在美国回收再造的磁铁不受限制。", "Waivers are harder to get as well. The aerospace industry association says enough compliant US supply will not exist before 2028. Off-the-shelf commercial products and magnets recycled in the US are exempt.")}</p>'),
                      (T("接下来的日期", "Dates to watch"), self.news([r for r in C["next"] if r["date"] >= self.asof[:len(r["date"])]])), True)
        qas = [(T("中国禁止稀土出口了吗？", "Has China banned rare earth exports?"), T("没有全面禁止，是许可证制度。对军事用户、10 家美国实体和日本军事用途是不批的。2026 年 12 月有媒体报道中方考虑更大范围限制，中方没有证实。", "Not outright: exports need licences. Military users, ten named US entities and Japanese military uses are refused. In December 2026 Reuters reported that wider curbs were being weighed; Beijing has not confirmed it.")),
               (T("中美稀土休战到什么时候？", "When does the US-China rare earth truce end?"), T("2026 年 12 月 23 日双方宣布延长到 2027 年 7 月 10 日。商务部现行公告写的暂停期是到 2027 年 1 月 10 日，新的公告还没有发布。", "On 23 December 2026 the two sides extended it to 10 July 2027. The notice in force still says 10 January 2027; a new one has yet to be published."))]
        H += faq(qas, self.zh) + self.files(T("出口数据来自中国海关，规则来自商务部公告。", "Exports from China customs; rules from the commerce ministry’s announcements."), [("https://www.cs-re.org.cn/policy/a4681.html", T("第 58 号公告", "Announcement 58 (Chinese)")), (BASE + "elements.html", T("哪些元素在清单上", "Which elements are listed"))])
        return self.write(PAGES[4][0], T("中国稀土出口管制：时间线、哪些元素、每月磁铁出口", "China’s rare earth export controls: timeline, elements and monthly magnet exports"), T(f"七种稀土出口要许可证，休战到 2027 年 7 月 10 日。{self.day(self.lm)}磁铁出口 {self.lv:,} 吨。完整时间线、去向和美国 2027 年新规。", f"Seven rare earths need a Chinese export licence; the truce runs to 10 July 2027. Magnet exports were {self.lv:,} t in {self.day(self.lm)}. Timeline, destinations and the US rule for 2027."), H, qas, ch)

    # ------------------------------------------------------------ magnets
    def magnets(self):
        T, C, ch = self.T, self.C, {}
        U, Q, Y = C["use"], C["equiv"], C["magy"]["y25"]
        kg = {r[1]: Y * 1e3 / r[2] for r in Q}
        H = head(T("磁铁和需求", "Magnets & Demand"), T("稀土消费按重量算，磁铁只占一半；按价值算，占 <b>96%</b>。需求十年翻了一倍，到 2030 年还要再增加三分之一。", "Magnets take half of all rare earths by weight and <b>96%</b> by value. Demand has doubled in ten years and should grow by another third by 2030."), "94%", T("的烧结磁铁产自中国", "of sintered magnets come from China"))
        nl = [("NdFeB", T("钕铁硼", "Neodymium-iron-boron"), T("磁力最强，占绝大多数。约三成重量是稀土，主要是镨钕；要耐高温就加一点镝或铽。", "The strongest and by far the most common. About 30% rare earth by weight, mostly NdPr, with a little dysprosium or terbium for heat.")), ("SmCo", T("钐钴", "Samarium-cobalt"), T("耐得住三百度高温，贵，用在导弹、战机和卫星上。钐也在管制清单里。", "Survives 300°C. Expensive, used in missiles, jets and satellites. Samarium is on the control list too.")), ("Ferrite", T("铁氧体", "Ferrite"), T("不含稀土，便宜，磁力只有钕铁硼的约十分之一。冰箱贴和普通小电机用它。", "No rare earths, cheap, about a tenth of the strength. Fridge magnets and ordinary small motors."))]
        H += f'<section class="tp"><div class="tw2 n3">' + "".join(f"<div><h3>{b}</h3><p>{c}</p></div>" for a, b, c in nl) + "</div></section>"
        ch["use"] = dict(t="rows", sub=T("全球钕铁硼磁铁用在哪，2020 年", "Where the world’s neodymium magnets went, 2020"), num=[f"{U[0][2]:.0f}%", U[0][0 if self.zh else 1]], r=[dict(n=r[0 if self.zh else 1], s="", v=r[2] / 32, t=f"{r[2]}%", c="a" if "Electric-car" in r[1] else "v") for r in U], disc=T("数据：美国能源部", "Data: US Department of Energy"), o=dict(val=70, lab=230))
        H += sec(T("用得最多的是工厂电机和手机电脑，不是电动车", "Factory motors and electronics use more than electric cars"), T("2020 年全球钕铁硼磁铁的去向，美国能源部估算，也是最近一份完整的拆分。电动车份额此后已经上升：国际能源署算它 2024 年占磁材稀土需求的 9%，2030 年到 18%。", "Where neodymium magnets went in 2020, the latest full breakdown, by the US Department of Energy. Electric cars have grown since: the IEA puts them at 9% of magnet rare-earth demand in 2024 and 18% by 2030."), bars([(r[0 if self.zh else 1], "", r[2] / 32, f"{r[2]}%", "a" if "Electric-car" in r[1] else "v") for r in U]), "use", True)
        z = lambda n: T(f"{n / 1e4:,.0f} 万", f"{n / 1e6:g} million") if n >= 1e6 else f"{n:,}"  # noqa: E731
        per = lambda k: T(f"{k / 1e3:.1f} 吨", f"{k / 1e3:.1f} t") if k >= 1e3 else T(f"{k:.{1 if k < 10 else 0}f} 公斤", f"{k:.{1 if k < 10 else 0}f} kg")  # noqa: E731
        H += sec(T("中国一年出口的 5.7 万吨磁铁，能做多少东西", "What China’s 57,000 t of magnet exports would build"), T("把 2025 年的出口量全部用在一种东西上。", "If all of 2025’s exports went into one product."),
                 '<div class="eqv">' + "".join(f'<div><b class="n">{z(r[2])}</b><span>{r[0 if self.zh else 1]}</span><small>{T("每个约 ", "about ")}{per(kg[r[1]])}{T("", " each")}</small></div>' for r in Q) + "</div>")
        H += (f'<section class="light calc"><h2 data-s="need">{T("算一算：机器人和电动车要多少磁铁", "Work it out: magnets for robots and cars")}</h2><p class="sub">{T("人形机器人每台用多少磁铁还没有定论，机构估计在 2 到 4.5 公斤之间。", "Nobody knows yet how much a humanoid robot will need. Estimates run from 2 to 4.5 kg.")}</p><div class="cv"><div class="cvi">'
              f'<label>{T("人形机器人，万台/年", "Humanoid robots, millions a year")}<input id="mr" inputmode="decimal" value="{T("1000", "10")}"></label><label>{T("每台机器人，公斤", "Kilograms in each robot")}<input id="mk" inputmode="decimal" value="3.5"></label><label>{T("电动车，万辆/年", "Electric cars, millions a year")}<input id="mc" inputmode="decimal" value="{T("2000", "20")}"></label><label>{T("海上风机，台/年", "Offshore turbines a year")}<input id="mw" inputmode="decimal" value="1000"></label></div>'
              f'<div><div class="res"><div><small>{T("一共要磁铁", "Magnets needed")}</small><b class="n" id="mt"></b></div><p id="ms"></p></div><div class="fl0" id="mb"></div></div></div></section>')
        H += f'<section><div class="tw2"><div><h2>{T("能不能不用稀土", "Can it be done without")}</h2><p>{T("能，但要付代价。特斯拉早期车型用感应电机，不含稀土，效率低一些；宝马、雷诺有电励磁电机。同样功率，体积和重量都更大，所以手机、无人机和机器人关节基本换不掉。", "At a cost. Tesla’s early cars used induction motors, and BMW and Renault wind theirs with copper. They are larger and heavier for the same power, so phones, drones and robot joints have little choice.")}</p><p>{T("更现实的是少用：把镝、铽只渗到晶粒边缘，用量能明显降下来。", "Using less is more realistic: diffusing dysprosium and terbium along the grain edges cuts the amount needed.")}</p></div>' \
             f'<div><h2>{T("回收能顶多少", "How far recycling goes")}</h2><p>{T("国际能源署估计，到 2050 年回收能让新开矿的需求少 35%。目前回收料约四分之三是磁铁厂自己切下来的边角，报废产品里拆出来的还很少。", "The IEA thinks it could cut the need for new mining by 35% by 2050. For now about three quarters of recycled material is offcuts from magnet plants; little comes from old products.")}</p><p>{T("美国的新规把国内回收再造的磁铁列为例外，这给 Noveon 这类公司留了位置。", "America’s 2027 rule exempts magnets recycled and remade at home, which leaves room for firms such as Noveon.")}</p></div></div></section>'
        qas = [(T("一辆电动车用多少稀土？", "How much rare earth is in an electric car?"), T(f"驱动电机和其他小电机加起来，约 {kg['Electric cars']:.1f} 公斤磁铁，其中三成左右是稀土，也就是不到 1 公斤。", f"About {kg['Electric cars']:.1f} kg of magnets across the drive motor and small motors. Around 30% of that, under 1 kg, is rare earth.")),
               (T("哪些公司生产稀土磁铁？", "Who makes rare earth magnets?"), T("中国有金力永磁、正海磁材、中科三环、宁波韵升；日本有信越化学、TDK、Proterial；欧美有德国 VAC、加拿大 Neo、美国 MP Materials 和 Noveon。", "In China, JL MAG, Zhenghai, Zhong Ke San Huan and Ningbo Yunsheng; in Japan, Shin-Etsu, TDK and Proterial; in the West, VAC of Germany, Neo of Canada, and MP Materials and Noveon of the US."))]
        H += faq(qas, self.zh) + self.files(T("份额、需求和换算来自国际能源署《Rare Earth Elements》（CC BY 4.0），用途拆分来自美国能源部。", "Shares, demand and equivalents: IEA, Rare Earth Elements (CC BY 4.0). Uses: US Department of Energy."), [("/industry/tesla/optimus.html", T("特斯拉机器人", "Tesla’s robot")), (BASE + "projects.html", T("谁在海外建磁铁厂", "Who is building magnet plants abroad"))])
        return self.write(PAGES[5][0], T("稀土永磁体用在哪：电动车、机器人、风机各要多少", "Rare earth magnets: how much goes into cars, robots and turbines"), T("磁铁占稀土价值的 96%，中国造了 94%。钕铁硼用在哪、每辆电动车和每台机器人要多少公斤、能不能替代，附计算器。", "Magnets are 96% of the value of rare earths and China makes 94% of them. Where they go, kilograms per car and per robot, substitutes and a calculator."), H, qas, ch, js=dict(kg=dict(ev=round(kg["Electric cars"], 3), wt=round(kg["Offshore turbines"], 1)), y25=Y))

    # ------------------------------------------------------------ projects
    def projects(self):
        T, C, ch = self.T, self.C, {}
        cv = C["cover"]
        P = C["proj"]
        on = sum(p[5] == "on" for p in P)
        H = head(T("海外供应链", "Outside China"), T(f"除去中国和缅甸，其他国家自己的产能只够满足 <b>45%</b> 的矿、<b>20%</b> 的分离和 <b>14%</b> 的磁铁需求。这里列了 {len(P)} 个主要项目，<b>{on} 个</b>已经投产。", f"Leave out China and Myanmar, and the rest of the world covers <b>45%</b> of its own mining, <b>20%</b> of its refining and <b>14%</b> of its magnets. Of the {len(P)} main projects here, <b>{on}</b> are running."), "14%", T("的海外磁铁需求能自给", "of magnet demand abroad is met abroad"))
        now, fut = T("现在", "Today"), T("2035 年，加上已公布的扩产", "2035, with announced expansions")
        tx = lambda i, v: T("不到 20%", "under 20%") if i == 2 else T(f"约 {v}%", f"about {v}%")  # noqa: E731
        ch["cov"] = dict(t="rows", sub=T("中国和缅甸以外的产能，占这些国家自身需求的比例", "Capacity outside China and Myanmar as a share of those countries’ own demand"), num=["14%", T("磁铁，现在", "of magnets today")], r=[r for i, (z, e, a, b) in enumerate(cv) for r in (dict(n=T(z + "，现在", e + ", today"), s="", v=a / 60, t=f"{a}%", c="g"), dict(n=T(z + "，2035 年", e + ", 2035"), s="", v=b / 60, t=tx(i, b), c="a"))], disc=T("数据：国际能源署", "Data: IEA (CC BY 4.0)"), o=dict(val=100, lab=170))
        H += sec(T("需求在涨，扩产只够原地踏步", "Demand grows as fast as the plants do"), T("中国和缅甸以外的产能，占这些国家自身需求的比例。", "Capacity outside China and Myanmar as a share of those countries’ own demand."), bars([r for i, (z, e, a, b) in enumerate(cv) for r in ((T(z, e), now, a / 60, f"{a}%", "g"), ("", fut, b / 60, tx(i, b), "a"))]).replace('class="bk"', 'class="bk cvb"'), "cov", True)
        tg = {"m": (T("开采", "Mining"), T("把矿挖出来，选成精矿", "ore into concentrate")), "r": (T("分离提纯", "Refining"), T("最难的一步，重稀土要的萃取级数最多是轻稀土的 40 倍", "the hardest step: heavies can need 40 times as many stages as lights")), "g": (T("磁铁", "Magnets"), T("缺口最大的一步", "the widest gap"))}
        sn = {"on": T("已投产", "Running"), "b": T("在建", "Building"), "p": T("筹备", "Planned")}
        b = ""
        for k, (n, s) in tg.items():
            b += f'<tr class="gh"><td class="l" colspan="4"><b>{n}</b> <span>{s}</span></td></tr>'
            for p in sorted((p for p in P if p[4] == k), key=lambda p: ("on", "b", "p").index(p[5])):
                b += f'<tr><td class="l">{p[0]}<small>{p[1] if self.zh or len(p) < 9 else p[8]}</small></td><td class="l">{p[2 if self.zh else 3]}</td><td class="l"><em class="ct g-{p[5]}">{sn[p[5]]}</em></td><td class="l w">{p[6 if self.zh else 7]}</td></tr>'
        H += sec(T("谁真的在产，谁还在画图纸", "Who is producing and who is still planning"), T(f"截至 {self.day(C['asof'], 1)}。", f"As of {self.day(C['asof'], 1)}."), f'<div class="tw"><table class="tb stt prj"><thead><tr><th class="l">{T("项目", "Project")}</th><th class="l">{T("地点", "Place")}</th><th class="l">{T("状态", "Status")}</th><th class="l">{T("进度", "Progress")}</th></tr></thead><tbody>{b}</tbody></table></div>')
        H += sec(T("为什么这么慢、这么贵", "Why it is slow and expensive"), "", tiles([(T("新矿从立项到投产", "A new mine, start to finish"), T("约 8 年", "8 years"), T("平均值", "on average"), ""), (T("分离厂的投资", "Building a refinery"), T("20 万美元", "$200,000"), T("每吨年产能，是矿的两倍", "a tonne of yearly capacity, twice a mine’s"), ""), (T("海外分离的运行成本", "Running it abroad"), T("2.5–10 倍", "2.5–10×"), T("和中国相比", "the cost in China"), ""), (T("十年里要投的钱", "Investment needed"), T("600 亿美元", "$60 billion"), T("才能把海外的缺口补上", "over ten years to close the gap"), "")]), None, True)
        H += self.two((T("光有矿没用，要有人兜底", "A mine needs someone to catch it"), f'<p>{T("以前每次海外建厂，中国一增产，价格掉下来，新厂就倒了。这一轮的不同是政府直接保价：MP Materials 每公斤 110 美元保底十年，国防部成了大股东；巴西 Serra Verde 的产量由美国政府支持的买家十五年全包。", "Every earlier attempt ended the same way: China produced more, the price fell and the newcomer failed. This time governments guarantee the price. MP Materials has a $110 floor for ten years with the Pentagon as a leading holder, and a US-backed buyer takes all of Serra Verde’s output for fifteen.")}</p>'),
                      (T("真正的瓶颈是镝和铽", "Dysprosium and terbium are the pinch"), f'<p>{T("镨钕已经有 MP 和 Lynas。重稀土不一样：Lynas 最近一季只产了 23 吨镝和铽。USA Rare Earth 的磁铁厂开了，却因为买不到氧化镝和金属钐，产量上不去。MP 的 200 吨分离线、法国 Caremag 的 600 吨，要到 2027 年才见真章。", "MP and Lynas already make NdPr. Heavies are another matter: Lynas made 23 t of dysprosium and terbium last quarter, and USA Rare Earth’s new magnet plant is held back for want of dysprosium oxide and samarium metal. MP’s 200 t line and Caremag’s 600 t in France will be tested in 2027.")}</p>'), False)
        qas = [(T("美国什么时候能摆脱对中国稀土的依赖？", "When will the US stop relying on Chinese rare earths?"), T("镨钕最快，MP 在 2026 年单季已超过 1,000 吨。重稀土和磁铁要到 2028 年前后，行业协会也认为合规供应最早那时才够。", "NdPr first: MP passed 1,000 t in a quarter in 2026. Heavies and magnets will take until about 2028, which is also the earliest the aerospace industry expects enough compliant supply.")),
               (T("中国以外最大的稀土公司是哪家？", "What is the largest rare earth company outside China?"), T("按分离产量和市值都是澳洲的 Lynas，工厂在马来西亚关丹。按矿产量是美国的 MP Materials。", "Lynas of Australia, by refined output and by market value, with its plant in Kuantan, Malaysia. By ore mined it is MP Materials of the US."))]
        H += faq(qas, self.zh) + self.files(T("自给率、成本和投资来自国际能源署《Rare Earth Elements》（CC BY 4.0），项目进度来自各公司公告。", "Coverage, costs and investment: IEA, Rare Earth Elements (CC BY 4.0). Progress from company announcements."), [(BASE + "earnings.html", T("MP 和 Lynas 的财报", "MP’s and Lynas’s results")), (BASE + "stocks.html", T("稀土股", "Rare earth stocks"))])
        return self.write(PAGES[6][0], T("海外稀土项目进度：MP Materials、Lynas、Iluka、USA Rare Earth", "Rare earth projects outside China: MP Materials, Lynas, Iluka and USA Rare Earth"), T(f"中国以外的磁铁产能只够自身需求的 14%。{len(P)} 个矿、分离厂和磁铁厂项目的地点、产能和最新进度。", f"Plants outside China cover 14% of magnet demand there. Location, capacity and progress of {len(P)} mines, refineries and magnet plants."), H, qas, ch)

    # ------------------------------------------------------------ results
    def earnings(self):
        T, C, ch = self.T, self.C, {}
        q, m, l = self.q["d"], self.q["mp"], self.q["ly"]
        lb = [self.ql(d) for d in q]
        y = lambda v: (v[-1] / v[-5] - 1) * 100  # noqa: E731
        H = head(T("龙头财报", "Results"), T(f"中国以外就看两家。MP Materials 三季度镨钕产量 <b>{m['nd'][-1]:,} 吨</b>，同比增 {y(m['nd']):.0f}%；Lynas <b>{l['nd'][-1]:,} 吨</b>，创新高。Lynas 上个财年赚了 2.2 亿澳元；MP 有政府保价，账面上还在亏。", f"Outside China two companies count. MP Materials made <b>{m['nd'][-1]:,} t</b> of NdPr in the third quarter, up {y(m['nd']):.0f}%; Lynas made a record <b>{l['nd'][-1]:,} t</b>. Lynas earned A$222M in its last fiscal year. MP has a price guarantee and still reports losses."), f"${m['rev'][-1]:,.0f}M" if not self.zh else f"{m['rev'][-1] / 100:.2f} 亿", T("美元，MP 三季度收入", "MP’s third-quarter revenue"))
        ch["nd"] = dict(t="cols", f="n", l=lb, s=[dict(n="Lynas", c="s", y=l["nd"]), dict(n="MP Materials", c="a", y=m["nd"])], num=[T(f"{m['nd'][-1] + l['nd'][-1]:,} 吨", f"{m['nd'][-1] + l['nd'][-1]:,} t"), T("两家合计", "together"), self.ql(q[-1])], sub=T("每季度镨钕产量，吨", "NdPr output each quarter, tonnes"))
        H += sec(T("海外镨钕，两家撑着", "Two companies carry NdPr outside China"), T("每季度镨钕产量，吨。加起来一年约 1.2 万吨，中国以外的需求约 4 万吨磁材稀土。", "NdPr output each quarter, tonnes. Together about 12,000 t a year, against demand outside China of some 40,000 t of magnet rare earths."), svg("nd", T("镨钕产量", "NdPr output"), True), "nd", True)
        def mpc(k):  # noqa: E306
            if k == "rev":
                return dict(sub=T("MP Materials 每季度收入和政府补价，美元", "MP Materials: revenue and price support each quarter"), f="m", stack=1, s=[dict(n=T("收入", "Revenue"), c="a", y=m["rev"]), dict(n=T("政府补价", "Price support"), c="v", y=m["ppa"])], num=[self.usdm(m["rev"][-1]), "", self.ql(q[-1])])
            return dict(sub=T("MP Materials 每季度净利润和调整后 EBITDA，美元", "MP Materials: net profit and adjusted EBITDA each quarter"), f="m", stack=0, s=[dict(n=T("净利润", "Net profit"), c="p", y=m["ni"]), dict(n=T("调整后 EBITDA", "Adjusted EBITDA"), c="s", y=m["eb"])], num=[self.usdm(m["ni"][-1]), "", self.ql(q[-1])])
        def lyc(k):  # noqa: E306
            if k == "rev":
                return dict(sub=T("Lynas 每季度收入，澳元", "Lynas: revenue each quarter, A$ million"), f="n", s=[dict(n=T("百万澳元", "A$ million"), c="s", y=l["rev"][1:])], num=[f"A${l['rev'][-1]:,.0f}M", "", self.ql(q[-1])])
            return dict(sub=T("Lynas 所有产品的平均售价，澳元/公斤", "Lynas: average price across all products, A$ a kilogram"), f="n", s=[dict(n=T("澳元/公斤", "A$ a kilogram"), c="s", y=l["asp"][1:])], num=[f"A${l['asp'][-1]:.0f}", T("每公斤", "a kilogram"), self.ql(q[-1])])
        ch["mp"], ch["ly"] = dict(mpc("rev"), t="cols", l=lb), dict(lyc("rev"), t="cols", l=lb[1:])
        alt = dict(mp=dict(rev=mpc("rev"), pft=mpc("pft")), ly=dict(rev=lyc("rev"), asp=lyc("asp")))
        H += f'<section>{ctl("mp", [("rev", T("收入", "Revenue")), ("pft", T("利润", "Profit"))])}<h2 data-s=mp>{T("MP：收入涨了近两倍，补贴在变少", "MP: revenue nearly tripled as the support shrinks")}</h2><p class="sub" id=mp-t>{ch["mp"]["sub"]}</p>{svg("mp", "MP Materials", True)}' \
             f'{tiles([(T("政府补价", "Price support"), self.usdm(m["ppa"][-1]), T(f"上年四季度是 {self.usdm(m["ppa"][-4])}，镨钕涨价后越补越少", f"against {self.usdm(m["ppa"][-4])} at the end of 2025; it shrinks as NdPr nears $110"), ""), (T("磁铁业务收入", "Magnet business"), self.usdm(m["magr"][-1]), T("通用汽车的磁铁四季度才开始交货", "deliveries to General Motors began only in the fourth quarter"), ""), (T("现金和短期投资", "Cash and short-term investments"), T(f"{C["mpcash"] / 100:.1f} 亿美元", f"${C["mpcash"] / 1e3:.2f}B"), T("9 月底。10X 磁铁厂要投 12.5 亿美元以上", "in September; the 10X magnet plant will cost over $1.25B"), ""), (T("前瞻市盈率", "Forward P/E"), f"{self.R["MP"]["fpe"] or "—"}", T("按分析师对下一年的预测", "on analysts’ estimates for next year"), "")])}</section>'
        H += f'<section class="light">{ctl("ly", [("rev", T("收入", "Revenue")), ("asp", T("平均售价", "Average price"))])}<h2 data-s=ly>{T(f"Lynas：平均售价一年涨了 {y(l["asp"]):.0f}%", f"Lynas: its average price is up {y(l["asp"]):.0f}% in a year")}</h2><p class="sub" id=ly-t>{ch["ly"]["sub"]}</p>{svg("ly", "Lynas")}<p class="sub">{T(f"量只多了 {y(l["nd"]):.0f}%，收入多了 {y(l["rev"]):.0f}%。一半以上的产量签了保底价合同，另外每季度约 {l["hv"][-1]} 吨镝和铽按中国以外的高价卖。", f"NdPr output rose {y(l["nd"]):.0f}% and revenue {y(l["rev"]):.0f}%. Over half its output has a guaranteed floor, and it sells some {l["hv"][-1]} t of dysprosium and terbium a quarter at the high prices outside China.")}</p></section>'
        rows = []
        for code, z, e in C["cn"]:
            a = self.cn.get(code)
            if not a:
                continue
            r, b = a[-1], next((x for x in a if x[0] == f"{int(a[-1][0][:4]) - 1}{a[-1][0][4:]}"), None)
            u = f"/zh/a-share/stock/{code}.html"
            nm = f'<a href="{u}">{z}</a>' if self.zh and os.path.exists(ROOT + u) else T(z, e)
            rows.append((r[4], [nm, self.yi(r[1]), self.col((r[1] / b[1] - 1) * 100) if b else "—", f'<b class="{te.cls(r[2]) if r[2] < 0 else ""}">{self.yi(r[2])}</b>', self.yi(b[2]) if b else "—", self.yi(r[4]), self.col(r[6]) if r[6] is not None else "—", f"{r[7]:.1f}%" if r[7] is not None else "—"]))
        rows.sort(key=lambda r: -r[0])
        d = max(a[-1][0] for a in self.cn.values())
        qn = self.ql(d)
        A = self.cn["600111"]
        ch["nre"] = dict(t="cols", f="n", lab=60, l=[self.ql(r[0]) for r in A], s=[dict(n=T("百万元", "¥ million"), c="a", y=[round(r[2] * 100) for r in A])], num=[self.yi(A[-1][2]), T("元", ""), self.ql(A[-1][0])], sub=T("北方稀土每季度净利润，百万元", "Northern Rare Earth’s net profit each quarter, ¥ million"))
        ups = [self.cn[k][-1][6] for k in ("300748", "300224", "000970", "600366", "688077")]
        H += sec(T("A 股：矿企的利润涨得最多，磁铁厂分化", "China: miners gained most, magnet makers are split"), T(f"{qn} 单季和今年累计，元。磁铁厂累计利润的变化从 {pct(min(ups), 0)} 到 {pct(max(ups), 0)}，看能不能把原料涨价转给客户。", f"{qn} alone and the year so far, yuan. Profit at the five magnet makers changed by {pct(min(ups), 0)} to {pct(max(ups), 0)}, depending on whether customers accept dearer material."),
                 table([T("公司", "Company"), T("单季收入", "Revenue"), T("同比", "On the year"), T("单季净利润", "Net profit"), T("上年同期", "A year before"), T("今年累计净利润", "Year to date"), T("同比", "On the year"), T("累计毛利率", "Gross margin")], [r for _, r in rows]))
        H += sec(T(f"北方稀土：单季利润 {self.yi(A[-1][2])}元", f"Northern Rare Earth: {self.yi(A[-1][2])} in the quarter"), ch["nre"]["sub"] + T("。", "."), svg("nre", T("北方稀土净利润", "Northern Rare Earth profit")), "nre", True)
        qas = [(T("MP Materials 赚钱吗？", "Is MP Materials profitable?"), T(f"还没有稳定盈利。2026 年三季度收入 {self.usdm(m['rev'][-1])}，净亏损 {self.usdm(-m['ni'][-1])}，调整后 EBITDA 为 {self.usdm(m['eb'][-1])}。", f"Not steadily. In the third quarter of 2026 it had revenue of {self.usdm(m['rev'][-1])}, a net loss of {self.usdm(-m['ni'][-1])} and adjusted EBITDA of {self.usdm(m['eb'][-1])}.")),
               (T("稀土涨价，谁最受益？", "Who gains most when prices rise?"), T("先是有矿和分离厂的公司，比如北方稀土、Lynas、MP。磁铁厂要先买原料再卖磁铁，涨得太快时利润反而会被挤压。", "Companies with ore and refineries first: Northern Rare Earth, Lynas and MP. Magnet makers buy oxide before they sell magnets, so a fast rise can squeeze them."))]
        H += faq(qas, self.zh) + self.files(T("数据来自各公司财报和季报，截至 2026 年三季度。Lynas 的财年从 7 月开始，这里都换成了自然季度。", "From company reports to the third quarter of 2026. Lynas’s year starts in July; quarters here follow the calendar."), [("https://mpmaterials.com/news/mp-materials-reports-third-quarter-2026-results/", T("MP 三季报", "MP’s report")), ("https://wcsecure.weblink.com.au/pdf/LYC/03154748.pdf", T("Lynas 季报", "Lynas’s report")), (BASE + "stocks.html", T("稀土股", "Rare earth stocks"))])
        return self.write(PAGES[7][0], T("稀土公司财报：MP Materials、Lynas、北方稀土、金力永磁", "Rare earth company results: MP Materials, Lynas and Northern Rare Earth"), T(f"MP Materials 三季度收入 {self.usdm(m['rev'][-1])}，镨钕产量 {m['nd'][-1]:,} 吨。MP、Lynas 逐季数据，九家 A 股稀土和磁材公司的利润对比。", f"MP Materials had {self.usdm(m['rev'][-1])} of revenue and made {m['nd'][-1]:,} t of NdPr in the quarter. Quarterly figures for MP and Lynas, and profits of nine Chinese companies."), H, qas, ch, alt)

    def usdm(self, v):
        a = abs(v)
        return te.usd(v, self.zh) if a >= 100 else ("−" if v < 0 else "") + (f"{a * 100:,.0f} 万美元" if self.zh else f"${a:,.1f} million")

    # ------------------------------------------------------------ stocks
    def stocks(self):
        T, C, S, R, ch = self.T, self.C, self.S, self.R, {}
        nm = {"MP": ("MP Materials", "MP Materials", "a"), "LYC.AX": ("Lynas", "Lynas", "s"), "600111.SS": ("北方稀土", "Northern Rare Earth", "v"), "REMX": ("稀土 ETF（REMX）", "Rare earth fund (REMX)", "g")}
        ix = {k: [None if v is None else round(v / next(x for x in L if x) * 100, 1) for v in L] for k, L in S["line"].items()}
        ch["ix"] = dict(t="line", f="n", x=S["x"], s=[dict(n=T(*nm[k][:2]), c=nm[k][2], y=v) for k, v in ix.items()], sub=T("2025 年初 = 100，每周收盘，各按本币", "Start of 2025 = 100, weekly closes in local currency"), num=[f"{ix['MP'][-1]:.0f}", "MP Materials", self.day(R["MP"]["d"])])
        pk = max(v for v in ix["MP"] if v)
        dn = sum(v < 0 for v in self.up)
        H = head(T("稀土股", "Stocks"), T(f"2025 年管制和五角大楼入股把股价推上去，今年大多在往回走：{len(self.up)} 只里 <b>{dn} 只</b>下跌。MP Materials 离一年高点 <b>{pct(R['MP']['dd'], 0)}</b>。", f"Export controls and the Pentagon’s investment sent them up in 2025. Most have given some back: <b>{dn}</b> of {len(self.up)} are down this year, and MP Materials is <b>{pct(R['MP']['dd'], 0)}</b> from its one-year high."), pct(R["MP"]["ytd"], 0), T("MP Materials 今年", "MP Materials this year"))
        H += sec(T("消息推上去的，业绩还在追", "News lifted them; earnings are catching up"), ch["ix"]["sub"] + T(f"。MP 最高到过 {pk:.0f}。", f". MP peaked at {pk:.0f}."), svg("ix", T("稀土股走势", "Rare earth stocks"), True, " tall"), "ix", True)
        H += self.stocktable(C["stocks"], R, "stk", T("全球稀土股，按产业链分", "Rare earth stocks along the chain"), T("市值折算成美元。", "Market values in US dollars."), False, ch)
        H += self.two((T("买矿和买磁铁，是两种生意", "Ore and magnets are different businesses"), f'<p>{T("矿和分离厂卖的是大宗商品，利润跟着镨钕价格走。磁铁厂赚加工费，原料涨得太快反而吃亏，但客户一旦认证就很少换。", "Mines and refineries sell a commodity, and profits follow NdPr. Magnet makers earn a processing margin and suffer when material jumps, but customers rarely switch once a supplier is approved.")}</p>'),
                      (T("没投产的项目，风险在融资", "For the unbuilt, the risk is funding"), f'<p>{T("表里市值小的几家还没有稳定收入，股价主要跟着政策消息走。建一座矿平均要八年，中途往往要多次增发，老股东的份额会被稀释。", "The smallest names here have little or no steady revenue and move on policy news. A mine takes eight years on average, often with several share sales that dilute existing holders.")}</p>'), True)
        qas = [(T("美股有哪些稀土股？", "Which US-listed stocks are rare earth plays?"), T("在产的有 MP Materials（MP）、USA Rare Earth（USAR）和 Energy Fuels（UUUU），还没投产的有 Critical Metals（CRML）、NioCorp（NB）。想买一篮子可以看 REMX，但里面也有锂和其他金属。", "Producers include MP Materials (MP), USA Rare Earth (USAR) and Energy Fuels (UUUU); Critical Metals (CRML) and NioCorp (NB) are not yet producing. REMX is a fund, though it also holds lithium and other metals.")),
               (T("A 股稀土龙头是谁？", "Who leads in China?"), T("轻稀土是北方稀土，中重稀土是中国稀土，磁铁是金力永磁。", "Northern Rare Earth in light elements, China Rare Earth Resources in medium and heavy, and JL MAG in magnets."))]
        H += faq(qas, self.zh) + self.files(T(f"行情来自雅虎财经，截至 {self.day(R['MP']['d'], 1)}。", f"Quotes from Yahoo Finance to {self.day(R['MP']['d'], 1)}."), [(BASE + "earnings.html", T("龙头财报", "Results")), ("/us/leaders/", T("美股板块龙头", "US sector leaders"))] + ([("/a-share/leaders/", "A 股板块龙头")] if self.zh else []))
        return self.write(PAGES[8][0], T("稀土股一览：MP、Lynas、北方稀土、中国稀土、金力永磁今年涨跌", "Rare earth stocks: MP, Lynas, USAR, UUUU and China’s producers compared"), T(f"{len(self.up)} 只全球稀土股的股价、今年涨跌、市值和市盈率，按矿、分离、磁铁分组，每天更新。", f"Price, performance, value and P/E of {len(self.up)} rare earth stocks worldwide, grouped into mines, refiners and magnet makers. Updated daily."), H, qas, ch)

    def all(self):
        return [self.overview(), self.elements(), self.supply(), self.prices(), self.controls(), self.magnets(), self.projects(), self.earnings(), self.stocks()]


def load(*a):
    return json.load(open(os.path.join(ROOT, *a), encoding="utf-8"))


def main():
    te.g.OUT = ROOT
    D, C = load("data", "rare_earths.json"), load("content", "rare_earths.json")
    for lang in ("en", "zh"):
        for u in Re(lang, D, C).all():
            print(u)


if __name__ == "__main__":
    main()
