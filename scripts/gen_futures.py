# -*- coding: utf-8 -*-
"""The index futures section, /zh/a-share/futures/ (Chinese only): eight pages, all figures from index_futures.py.
Plain charts are drawn by assets/zx/plot.js, the live table, the map and the calculators by assets/zx/futures.js."""
import datetime as dt
import json
import os
import statistics

import index_futures as fx
from sect_kit import ROOT, Sect, ctl, faq, foot, head, pct, sec, svg, table, te, tiles

BASE = "/a-share/futures/"
PAGES = [(BASE, "Index futures", "总览"), (BASE + "basis.html", "Discount", "今日贴水"), (BASE + "roll.html", "Rolling", "滚贴水"), (BASE + "hedge.html", "Hedging", "对冲和中性"), (BASE + "spread.html", "Spreads", "跨期和跨品种"),
         (BASE + "options.html", "Options", "期权增强"), (BASE + "margin.html", "Margin", "仓位和爆仓"), (BASE + "rules.html", "Rules", "开户和规则")]
NM = {"IF": "沪深 300", "IH": "上证 50", "IC": "中证 500", "IM": "中证 1000"}
KD = {"m1": "当月", "m2": "下月", "q1": "当季", "q2": "下季"}
COL = {"IC": "a", "IM": "v", "IF": "s", "IH": "p"}
A0, A1 = "2016-01-04", "2022-07-22"                                      # since the 2015 crash; since IM was listed
wan = lambda v: f"{v / 1e4:,.1f} 万"  # noqa: E731


def yuan(v):
    return f"{'−' if v < 0 else ''}{abs(v):,.0f} 元"


class Fut(Sect):
    base, pages, name, title = BASE, PAGES, "futures", ("股指期货", "Index futures")

    def __init__(self):
        super().__init__("zh")
        self.t = t = fx.Test()
        self.asof = t.D[-1]
        self.r = t.R[self.asof]
        with open(os.path.join(ROOT, "data", "ixf", "funds.json"), encoding="utf-8") as f:
            self.F = json.load(f)
        self.now = {p: self.curve(p, self.asof) for p in fx.P}
        self.hist = {p: self.basis(p) for p in fx.P}

    # ------------------------------------------------------------ figures
    def curve(self, p, d):
        """[(contract, price, days left, discount %, a year)] on day d."""
        s, o = self.t.spot(p, d), []
        for c, v in sorted(self.t.R[d]["c"].items()):
            if c[:2] == p:
                n = (dt.date.fromisoformat(self.t.exp[c]) - dt.date.fromisoformat(d)).days
                b = (v[0] / s - 1) * 100
                o.append((c, v[0], n, b, b * 365 / n if n >= 5 else None))
        return o

    def basis(self, p):
        """The quarter contract's yearly rate, day by day."""
        t, x, y = self.t, [], []
        for d in t.days(p, "2010-04-16"):
            c = fx.pick(p, t.R[d]["c"], t.exp, d, "q1")
            if c in t.R[d]["c"]:
                n = (dt.date.fromisoformat(t.exp[c]) - dt.date.fromisoformat(d)).days
                x.append(d)
                y.append((t.R[d]["c"][c][0] / t.spot(p, d) - 1) * 36500 / n)
        return x, y

    def q(self, p):
        return next(r for r in self.now[p] if r[0] == fx.pick(p, self.r["c"], self.t.exp, self.asof, "q1"))

    def rank(self, p, a=A0):
        """Share of days since a with a smaller discount than now."""
        x, y = self.hist[p]
        v = [b for d, b in zip(x, y) if d >= a]
        return sum(b > v[-1] for b in v) / len(v) * 100

    @staticmethod
    def week(ds, *ys):
        """Every fifth day and the last."""
        i = sorted({*range(0, len(ds), 5), len(ds) - 1})
        return [ds[k] for k in i], [[round(y[k] * 100, 1) if y[k] is not None else None for k in i] for y in ys]

    def st(self, r):
        return fx.stat(r[0], r[1])

    def col2(self, v, d=1):
        return self.col(v, d)

    def growth(self, cid, ch, lines, sub, num=None):
        """Growth of 100, several (name, colour, (days, values)) on the first one's days."""
        ds = lines[0][2][0]
        ys = []
        for _, _, r in lines:
            m = dict(zip(*r[:2]))
            last, o = None, []
            for d in ds:
                last = m.get(d, last)
                o.append(last)
            b = next(x for x in o if x)
            ys.append([x / b if x else None for x in o])
        x, w = self.week(ds, *ys)
        ch[cid] = dict(t="line", f="n", x=x, s=[dict(n=n, c=c, y=y, **({"w": 1.8, "dash": 1} if c == "g" else {})) for (n, c, _), y in zip(lines, w)], sub=sub, num=num)

    def yearly(self, rows, a=2016):
        """A table by year: (name, (days, values))."""
        ys = [str(y) for y in range(a, int(self.asof[:4]) + 1)]
        b = []
        for n, r in rows:
            y, s = fx.years(*r[:2]), self.st(r)
            b.append([n, self.col(s[0], 1), f'<span class="dn">{pct(s[1], 0)}</span>', *("—" if k not in y else self.col(y[k], 0) for k in ys)])
        return table(["", "年化", "最大回撤", *ys], b).replace('class="tb"', 'class="tb stt yt"')

    def etf(self, p, a):
        ds = self.t.days(p, a)
        return ds, self.t.fund(fx.ETF[p], ds)

    def money(self, a):
        ds = [d for d in self.t.D if d >= a]
        return ds, [self.t.cash[d] / self.t.cash[ds[0]] for d in ds]

    # ------------------------------------------------------------ page frame
    def tabs(self, cur):
        return super().tabs(cur).replace(f'<a href="{self.p}/industry/">行业研究</a>', f'<a href="{self.p}/a-share/">A股</a>', 1)

    def write(self, cur, title, desc, body, qas, ch=None, alt=None, js=None):
        path = self.p + cur
        nm = next(c for u, _, c in self.pages if u == cur)
        trail = [("首页", self.p + "/"), ("A股", self.p + "/a-share/"), (self.title[0], self.p + self.base)] + ([(nm, path)] if cur != self.base else [])
        title += " | 珍兴资本"
        ld = te.seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": te.DOMAIN + path, "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "ZX Capital"}}, trail, qas)
        data = dict(js or {}, ch=ch or {}, alt=alt or {}, file="zx-futures", asof=self.asof)
        te.zx_ui.page("zh", title, desc, path, f'<main class="tl futures">{self.tabs(cur)}{body}</main>', "futures", data, "/a-share/", ld,
                      extra_js=("plot.js",), css=("btabs.css", "shr.css", "tesla.css", "sect.css"), other="/a-share/")
        return path

    def end(self, links):
        return foot(f"数据截至 {self.day(self.asof, 1)}：中国金融期货交易所、腾讯财经、东方财富。回测按收盘价计算，已扣手续费和少量滑点，过去的收益不代表以后。", links, True)

    def steps(self, rows):
        return '<ol class="stp">' + "".join(f"<li><b>{a}</b><p>{b}</p></li>" for a, b in rows) + "</ol>"

    def curvetable(self, ps):
        """Every listed contract against its index; futures.js puts live prices in."""
        h = ""
        for p in ps:
            s = self.t.spot(p, self.asof)
            h += f'<tr class="gh" data-x="{p}"><td class="l" colspan="7"><b>{NM[p]}（{p}）</b><span>指数 <i class="n">{s:,.2f}</i></span></td></tr>'
            for c, v, n, b, a in self.now[p]:
                h += (f'<tr data-c="{c}"><td class="l">{c}<small>{self.day(self.t.exp[c])}到期</small></td><td>{v:,.1f}</td><td>{self.col(b, 2, f"{v - s:+,.1f}".replace("-", "−"))}</td><td>{self.col(b, 2)}</td>'
                      f'<td>{"—" if a is None else self.col(a, 1)}</td><td>{yuan((v - s) * fx.MULT[p])}</td><td>{self.r["c"][c][2]:,}</td></tr>')
        return ('<div class="tw"><table class="tb stt" id="bt"><thead><tr><th class="l">合约</th><th>期货价</th><th>差多少点</th><th>升贴水</th><th>折合一年</th><th>每手差额</th><th>持仓（手）</th></tr></thead><tbody>' + h + "</tbody></table></div>")

    def live(self):
        return dict(now={p: dict(s=self.t.spot(p, self.asof), m=fx.MULT[p], n=NM[p], q=fx.INDEX[p], c=[[c, v, self.t.exp[c]] for c, v, *_ in self.now[p]]) for p in fx.P})

    # ------------------------------------------------------------ strategies, all since IM was listed
    def book(self):
        if hasattr(self, "_b"):
            return self._b
        t = self.t
        med = self.medfund(A1)
        O = lambda *a: t.option(*a, a=A1)[:2]  # noqa: E731
        self._b = [
            ("滚 IC", "一直持有中证 500 期货，到期换月", t.roll("IC", "m1", a=A1), "roll", "a", "roll"),
            ("滚 IM", "一直持有中证 1000 期货，到期换月", t.roll("IM", "m1", a=A1), "roll", "a", "roll"),
            ("滚 IF", "一直持有沪深 300 期货，到期换月", t.roll("IF", "m1", a=A1), "roll", "a", "roll"),
            ("多 IM 空 IF", "赌小盘跑赢大盘，两边金额相等", t.pair("IM", "m1", "IF", "m1", A1), "spread", "v", "pair"),
            ("多 IC 空 IH", "赌中盘跑赢大盘，两边金额相等", t.pair("IC", "m1", "IH", "m1", A1), "spread", "v", "pair"),
            ("IM 多近空远", "买当月、卖下季，不赌涨跌", t.pair("IM", "m1", "IM", "q2", A1), "spread", "v", "pair"),
            ("IF 加卖认购", "滚 IF，每月再卖一份高 5% 的认购期权", O("IF", ("C5",)), "options", "s", "opt"),
            ("IM 加卖认购", "滚 IM，每月再卖一份高 5% 的认购期权", O("IM", ("C5",)), "options", "s", "opt"),
            ("卖沪深 300 认沽", "每月卖一份低 5% 的认沽期权，跌破才接货", O("IF", ("P5",), (), False), "options", "s", "opt"),
            ("指增基金加空 IC", "80% 买中证 500 指数增强基金，卖出等额期货", t.neutral(fx.ENH, "IC", a=A1), "hedge", "p", "hdg"),
            ("公募对冲基金", f"{len(fx.HEDGE)} 只真实基金的中位数", med, "hedge", "p", "hdg"),
            ("中证 500 ETF", "买入持有，含分红", self.etf("IC", A1), "", "g", ""),
            ("中证 1000 ETF", "买入持有，含分红", self.etf("IM", A1), "", "g", ""),
            ("沪深 300 ETF", "买入持有，含分红", self.etf("IF", A1), "", "g", ""),
            ("货币基金", "什么都不做", self.money(A1), "", "g", "")]
        return self._b

    def medfund(self, a):
        """The median of the hedge funds that existed on day a, each starting from 1."""
        X, F = self.F["x"], self.F["f"]
        i0 = next(i for i, d in enumerate(X) if d >= a)
        L = [F[c]["y"] for c in fx.HEDGE if F[c]["y"][i0]]
        return X[i0:], [statistics.median(y[i] / y[i0] for y in L) for i in range(i0, len(X))]

    # ------------------------------------------------------------ overview
    def overview(self):
        B = self.book()
        S = {n: self.st(r) for n, _, r, *_ in B}
        ic, im = self.q("IC"), self.q("IM")
        ch = {}
        cash = S["货币基金"][0]
        win = [n for n, _, _, u, _, _ in B if u and S[n][0] > cash]
        best = max((n for n, _, _, u, *_ in B if u), key=lambda n: S[n][0])
        H = head("股指期货", f"中证 500 和中证 1000 期货长期比指数便宜，这个差价叫<b>贴水</b>。现在三个月左右的合约，IC 折合一年 <b class='{te.cls(ic[4])}'>{pct(ic[4])}</b>，IM <b class='{te.cls(im[4])}'>{pct(im[4])}</b>。很多人的策略都围着它转：有人赚这个差价，有人为它付钱。",
                 pct(ic[4]), f"IC 折合一年，{self.day(self.asof)}收盘")
        js = self.live()
        js["map"] = [dict(n=n, x=round(S[n][1], 1), y=round(S[n][0], 1), c=c, t=t) for n, t, _, _, c, _ in B]
        y0 = f"{self.day(A1, 1)}以来"
        H += sec("一张图看所有策略：越靠上赚得越多，越靠左跌得越少", f"{y0}，每年平均收益和途中最大跌幅。合约金额都等于本金，不加杠杆，闲钱放货币基金；价差策略是两边各等于本金。", '<div class="lg"><span><i style="background:#f2b56b"></i>滚贴水</span><span><i style="background:#a684e6"></i>价差</span><span><i style="background:#7cd6f0"></i>加期权</span><span><i style="background:#e08bc6"></i>对冲</span><span><i style="background:#8487b3"></i>对照</span></div><svg class="ch xt" id="map" role="img" aria-label="各策略收益和回撤"></svg>', "map")
        rows = []
        ys = [str(y) for y in range(2023, int(self.asof[:4]) + 1)]
        for n, t, r, u, c, _ in sorted(B, key=lambda b: -S[b[0]][0]):
            y = fx.years(*r)
            nm = f'<a href="{self.p}{BASE}{u}.html">{n}</a>' if u else n
            rows.append([f'{nm}<small>{t}</small>', self.col(S[n][0], 1), f'<span class="dn">{pct(S[n][1], 0)}</span>', *(self.col(y[k], 0) for k in ys)])
        H += sec(f"{len([1 for b in B if b[3]])} 种做法里，{len(win)} 种跑赢货币基金", f"{y0}收益最高的是{best}，每年 {pct(S[best][0])}，途中最多跌过 {abs(S[best][1]):.0f}%。货币基金同期每年 {pct(cash)}，没有回撤。", table(["策略", "年化", "最大回撤", *ys], rows).replace('class="tb"', 'class="tb stt"'), "tab", True)
        ch["tab"] = dict(t="rows", sub=f"{y0}，每年平均收益", r=[dict(n=n, v=abs(S[n][0]) / max(abs(s[0]) for s in S.values()), t=pct(S[n][0]), s=f"最大回撤 {pct(S[n][1], 0)}", c="g" if not u else "a" if S[n][0] > 0 else "s") for n, _, _, u, *_ in sorted(B, key=lambda b: -S[b[0]][0])], o=dict(val=80, lab=210))
        H += self.entries(self.says(S))
        s = self.t.spot("IC", self.asof)
        H += sec("先看懂贴水：用今天的数字走一遍", "", '<div class="tw2 n3">'
                 + f"<div><h3>1. 期货比指数便宜</h3><p>{self.day(self.asof)}中证 500 指数 {s:,.0f} 点，{self.day(self.t.exp[ic[0]])}到期的 {ic[0]} 只要 {ic[1]:,.0f} 点，差 {s - ic[1]:,.0f} 点。</p></div>"
                 + f"<div><h3>2. 到期必须相等</h3><p>最后一天按指数结算，差价一定会消失。指数不涨不跌，一手 {ic[0]} 也能赚 {s - ic[1]:,.0f} 点乘 200 元，约 {wan((s - ic[1]) * 200)}。</p></div>"
                 + f"<div><h3>3. 跌得更多照样亏</h3><p>指数到期前跌超过 {abs(ic[3]):.1f}%，这笔就是亏的。贴水是一层垫子，不是保底。做空的人正好相反，每年要付这笔钱。</p></div></div>", None, True)
        H += sec("为什么会一直有贴水", "", '<div class="tw2 n3"><div><h3>卖的人多</h3><p>量化中性基金买一篮子股票，同时必须卖出期货，它们不在乎便宜一点卖。私募规模越大，贴水越深。</p></div><div><h3>反过来套利很难</h3><p>要抹平贴水，得借股票卖空、同时买期货。A股能借到的股票少、费用高，这条路基本走不通。</p></div><div><h3>成分股要分红</h3><p>指数不把分红算进去，分红除权时指数会自然回落。5 到 7 月分红多，那几个月的合约本来就该便宜一些，这部分不是白赚的。</p></div></div>')
        links = [("/a-share/", "A股大盘"), ("https://options.zxcapitalgroup.com/", "A股期权"), ("/quant/", "量化策略")]
        qas = [("滚 IC、滚 IM 是什么意思？", "一直持有中证 500（IC）或中证 1000（IM）的期货，快到期就卖掉旧合约、买入新合约。因为期货长期比指数便宜，每换一次就多赚一点差价。"),
               ("滚贴水一年能赚多少？", f"贴水本身现在折合一年约 {abs(ic[4]):.0f}%（IC）和 {abs(im[4]):.0f}%（IM），但总收益主要看指数涨跌。{y0}滚 IC 每年 {pct(S['滚 IC'][0])}，滚 IM 每年 {pct(S['滚 IM'][0])}，途中分别跌过 {abs(S['滚 IC'][1]):.0f}% 和 {abs(S['滚 IM'][1]):.0f}%。"),
               ("股指期货开户要多少钱？", "个人开户前要连续 5 个交易日有 50 万元以上可用资金，还要通过知识测试，并有仿真或商品期货的交易记录。"),
               ("用期货对冲股票划算吗？", f"贴水深的时候很贵。现在卖出 IC 对冲，每年大约要付出 {abs(ic[4]):.0f}% 的成本，选股超额收益低于这个数就是亏的。" if ic[4] < 0 else "现在期货比指数贵，卖出对冲不用付贴水。")]
        H += faq(qas, True) + self.end(links)
        return self.write(BASE, "股指期货策略：滚 IC、滚 IM、对冲、跨期收益对比", f"股指期货有哪些做法、收益如何：滚 IC、滚 IM、市场中性、跨期、跨品种和期权增强，用交易所逐日数据回测。滚 IC 每年 {pct(S['滚 IC'][0])}，滚 IM {pct(S['滚 IM'][0])}，IC 贴水折合一年 {pct(ic[4])}。", H, qas, ch, None, js)

    def says(self, S):
        ic, im = self.q("IC"), self.q("IM")
        mg = self.r["c"][im[0]][0] * 200 * .14
        cl = self.called("IM")
        return dict(basis=(pct(ic[4]), "IC 折合一年", f"16 个合约各便宜多少，开市时实时刷新。IC 现在的贴水比 2016 年以来 {self.rank('IC'):.0f}% 的日子深。"),
                    roll=(pct(S["滚 IC"][0]), "滚 IC 年化", f"同期中证 500 ETF {pct(S['中证 500 ETF'][0])}。该买哪个月、什么时候换、怎么下单。"),
                    hedge=(pct(S["公募对冲基金"][0]), "公募对冲基金年化", f"货币基金同期 {pct(S['货币基金'][0])}。算一算你的股票要卖几手，每年付多少钱。"),
                    spread=(pct(S["IM 多近空远"][0]), "IM 多近空远年化", f"最大回撤 {abs(S['IM 多近空远'][1]):.0f}%，不赌指数涨跌。大小盘对赌的波动大得多。"),
                    options=(pct(S["IF 加卖认购"][0]), "IF 加卖认购年化", f"只滚 IF 是 {pct(S['滚 IF'][0])}。同样的做法放到 IM 上反而拖后腿：{pct(S['IM 加卖认购'][0])}，只滚是 {pct(S['滚 IM'][0])}。"),
                    margin=(f"{cl[.3]:.0f}%", "只放三成现金，一年内要补钱", "一手 IM 保证金约 " + wan(mg) + "，但只放这点钱很快会被追加。算一算你能扛住跌多少。"),
                    rules=("50 万", "开户门槛", "合约大小、手续费、交易时间、到期日和下单步骤。"))

    # ------------------------------------------------------------ discount
    def discount(self):
        ch, alt = {}, {}
        ic, im = self.q("IC"), self.q("IM")
        deep = min(fx.P, key=lambda p: self.q(p)[4])
        H = head("今日贴水", f"四个指数的期货里，{NM[deep]}（{deep}）最便宜，折合一年 <b class='{te.cls(self.q(deep)[4])}'>{pct(self.q(deep)[4])}</b>。IC 的贴水比 2016 年以来 {self.rank('IC'):.0f}% 的日子深，IM 比上市以来 {self.rank('IM', A1):.0f}% 的日子深。", f'<span id="hn">{pct(ic[4])}</span>', f'<span id="ht">IC 当季合约折合一年，{self.day(self.asof)}收盘</span>')
        H += f'<section class="tp"><h2 data-s="cv">每个合约比指数便宜多少</h2><p class="sub" id="lt">{self.day(self.asof)}收盘价。绿色是贴水，期货比指数便宜；红色是升水。</p>' + self.curvetable(("IC", "IM", "IF", "IH")) + "</section>"
        A = {}
        for v, a in (("y1", str(int(self.asof[:4]) - 1) + self.asof[4:]), ("y5", str(int(self.asof[:4]) - 5) + self.asof[4:]), ("all", A0)):
            m = {p: dict(zip(*self.hist[p])) for p in fx.P}
            ds = [d for d in self.t.D if d >= a]
            k = 1 if v == "y1" else 5
            i = sorted({*range(0, len(ds), k), len(ds) - 1})
            # the median of the days in each step: single closes jump when the index auction and the futures disagree
            f = lambda p, j: [m[p][ds[z]] for z in range(max(0, j - k + 1), j + 1) if ds[z] in m[p]]  # noqa: E731,B023
            A[v] = dict(x=[ds[j] for j in i], s=[dict(n=f"{NM[p]} {p}", c=COL[p], y=[round(statistics.median(q), 1) if q else None for q in (f(p, j) for j in i)]) for p in ("IC", "IM", "IF", "IH")])
        alt["bh"] = A
        ch["bh"] = dict(t="line", f="p", marks=[[0, "和指数一样"]], sub="当季合约和指数的差价，折合成一年。零线以下是贴水", num=[pct(ic[4]), "", "IC 现在"], **A["y1"])
        x, y = self.hist["IC"]
        since = [(b, d) for d, b in zip(x, y) if d >= A0]
        lo, hi = min(since), max(since)
        H += sec(f"2016 年以来，IC 最深到过 {pct(lo[0], 0)}，最高到过 {pct(hi[0], 0)}", ch["bh"]["sub"], ctl("bh", [("y1", "1 年"), ("y5", "5 年"), ("all", "2016 年以来")]).replace("cts", "cts lo") + svg("bh", "贴水历史", True, " tall"), "bh", True)
        # by year
        Y = [str(z) for z in range(2015, int(self.asof[:4]) + 1)]
        g = lambda p, f: [statistics.mean(v) if (v := [b for d, b in zip(*self.hist[p]) if f(d)]) else None for _ in (0,)][0]  # noqa: E731
        r1 = lambda v: None if v is None else round(v, 1)  # noqa: E731
        ch["by"] = dict(t="cols", f="p", l=Y, s=[dict(n=f"{NM[p]} {p}", c=COL[p], y=[r1(g(p, lambda d: d[:4] == z)) for z in Y]) for p in ("IC", "IM")], sub="当季合约平均贴水，折合一年", num=[pct(g("IC", lambda d: d[:4] == Y[-1]), 1), "", f"IC {Y[-1]} 年平均"])
        a, b = g("IC", lambda d: d[:4] == "2023"), g("IC", lambda d: d[:4] == "2016")
        H += sec(f"贴水每年都不一样：2016 年平均 {pct(b, 0)}，2023 年只有 {pct(a, 0)}", "2015 到 2016 年期货交易受限，贴水特别深，那时的收益很难再现。看回测时要把这两年单独看。", svg("by", "每年平均贴水", True), "by")
        M = [g("IC", lambda d: d[5:7] == f"{m:02d}" and d >= "2017") for m in range(1, 13)]
        N = [g("IM", lambda d: d[5:7] == f"{m:02d}") for m in range(1, 13)]
        w = min(range(12), key=lambda k: M[k])
        ch["bm"] = dict(t="cols", f="p", l=[f"{m} 月" for m in range(1, 13)], s=[dict(n="中证 500 IC", c="a", y=[r1(v) for v in M]), dict(n="中证 1000 IM", c="v", y=[r1(v) for v in N])], sub="当季合约各月平均贴水，折合一年。IC 从 2017 年、IM 从 2022 年算起")
        H += sec(f"{w + 1} 月前后最深，年底最浅", "一部分是因为分红：成分股多在 5 到 7 月分红，合约提前把它算进去了。春天看到的深贴水，不能全当成便宜。", svg("bm", "每月平均贴水", True), "bm", True)
        H += sec("怎么读这张表", "", self.steps([("先看折合一年，再看点数", "同样差 100 点，一个月到期和半年到期完全不是一回事。折合一年之后，不同月份才能放在一起比。"),
                                              ("和它自己的过去比", f"IC 近一年平均 {pct(statistics.mean(y[-243:]))}。比平均深，对买的人有利；比平均浅，对卖出对冲的人有利。"),
                                              ("快到期的合约别看年化", "剩几天时，几个点的差价折成一年会变得很夸张，表里剩不到 5 天的不算。"),
                                              ("出现升水要小心", "期货比指数贵，多半是行情太热、空头被迫平仓。这时候买入，贴水不但没有，还要倒贴。")]))
        qas = [("什么叫贴水和升水？", "期货价格低于指数叫贴水，高于指数叫升水。期货到期时按指数结算，所以差价最后一定归零。"),
               ("IC 贴水多少算深？", f"2016 年以来，IC 当季合约折合一年的中位数是 {pct(statistics.median(v for v, _ in since))}，现在是 {pct(ic[4])}。"),
               ("贴水为什么在年中变深？", "成分股集中在 5 到 7 月分红，指数会随除权回落，期货提前反映了这部分。")]
        H += faq(qas, True) + self.end([(BASE + "roll.html", "滚贴水怎么做"), (BASE + "hedge.html", "对冲要付多少钱")])
        return self.write(BASE + "basis.html", "IC、IM、IF、IH 今日贴水和年化，实时更新", f"股指期货 16 个合约今天各贴水多少点、折合一年多少，开市时实时刷新。IC 当季 {pct(ic[4])}，IM {pct(im[4])}，附 2016 年以来的历史和每月规律。", H, qas, ch, alt, dict(self.live(), full=1))

    # ------------------------------------------------------------ rolling
    def rolling(self):
        t, ch, alt = self.t, {}, {}
        R = {(p, k, a): t.roll(p, k, a=a) for p, a in (("IC", A0), ("IC", A1), ("IM", A1)) for k in KD}
        s = self.st(R["IC", "m1", A0])
        e = self.st(self.etf("IC", A0))
        im, ime = self.st(R["IM", "m1", A1]), self.st(self.etf("IM", A1))
        H = head("滚贴水", f"一直持有期货，快到期就换到下一个合约。2016 年以来滚 IC 每年 <b class='{te.cls(s[0])}'>{pct(s[0])}</b>，中证 500 ETF 同期 <b class='{te.cls(e[0])}'>{pct(e[0])}</b>。多出来的主要就是贴水，但途中也跌过 {abs(s[1]):.0f}%。", pct(s[0]), "滚 IC 年化，2016 年以来，不加杠杆")
        A = {}
        for v, p, a in (("ic", "IC", A0), ("im", "IM", A1)):
            q = {}
            self.growth("x", q, [(f"滚 {p}", "a", R[p, "m1", a]), (f"{NM[p]} ETF（含分红）", "v", self.etf(p, a)), ("货币基金", "g", self.money(a))], f"{self.day(a, 1)}投入 100 元，当月合约到期前一天换月", [pct(self.st(R[p, "m1", a])[0]), "", f"滚 {p} 年化"])
            A[v] = {k: q["x"][k] for k in ("x", "s", "sub", "num")}
        alt["gr"] = A
        ch["gr"] = dict(t="line", f="n", **A["ic"])
        H += f'<section class="tp">{ctl("gr", [("ic", "滚 IC"), ("im", "滚 IM"), ("log", "对数")])}<h2 data-s="gr">100 元变成多少</h2><p class="sub" id="gr-t">{A["ic"]["sub"]}</p>' + svg("gr", "滚贴水和 ETF", True, " tall") + "</section>"
        # where the return came from
        yr = fx.years(*R["IC", "m1", A0])
        ds = t.days("IC", A0)
        ix = fx.years(ds, [t.spot("IC", d) for d in ds])
        ca = fx.years(*self.money(A0))
        Y = sorted(yr)
        bs = [round(yr[y] - ix[y] - .7 * ca[y], 1) for y in Y]
        ch["wh"] = dict(t="cols", stack=1, f="p", l=Y, s=[dict(n="指数涨跌", c="v", y=[round(ix[y], 1) for y in Y]), dict(n="贴水", c="a", y=bs), dict(n="闲钱利息", c="s", y=[round(.7 * ca[y], 1) for y in Y])], sub="滚 IC 每年的收益拆成三块", num=[pct(statistics.mean(bs)), "", "贴水平均每年"], notes=[f"滚 IC {pct(yr[y])}" for y in Y])
        pos = sum(v > 0 for v in bs)
        H += sec(f"贴水 {len(Y)} 年里有 {pos} 年是正的{"，亏钱的年份都是指数跌的" if all(ix[y] < 0 for y in Y if yr[y] < 0) else ""}", f"贴水平均每年多赚 {statistics.mean(bs):.0f} 个百分点；不算 2016 年是 {statistics.mean(bs[1:]):.0f} 个。{min(ix, key=ix.get)} 年指数跌 {abs(min(ix.values())):.0f}%，贴水只补回 {bs[Y.index(min(ix, key=ix.get))]:.0f} 个百分点。", svg("wh", "收益来源", True, " tall"), "wh", True)
        rows = [[f"{KD[k]}<small>{w}</small>", *(x for p, a in (("IC", A0), ("IC", A1), ("IM", A1)) for z in (self.st(R[p, k, a]),) for x in (self.col(z[0], 1), f'<span class="dn">{pct(z[1], 0)}</span>'))]
                for k, w in (("m1", "离到期最近，每月换"), ("m2", "再下一个月，每月换"), ("q1", "第三个合约，三个月换一次"), ("q2", "最远的合约，三个月换一次"))]
        b1, b2 = self.st(R["IC", "m1", A0])[0], self.st(R["IC", "q2", A0])[0]
        H += sec(f"买哪个月：过去一直滚当月赚得最多，比滚下季每年多 {b1 - b2:.1f} 个百分点", "远月写着的贴水点数更大，折合一年往往更浅，涨跌也更猛。想少操作可以选当季，代价是少赚一点。", table(["持有哪个", "IC 2016 年起", "最大回撤", "IC 2022-07 起", "最大回撤", "IM 2022-07 起", "最大回撤"], rows).replace('class="tb"', 'class="tb stt"'))
        H += sec("逐年看", "", self.yearly([("滚 IC", R["IC", "m1", A0]), ("中证 500 ETF", self.etf("IC", A0)), ("滚 IM", R["IM", "m1", A1]), ("中证 1000 ETF", self.etf("IM", A1)), ("货币基金", self.money(A0))]), None, True)
        c, n = self.now["IC"][0], self.now["IC"][1]
        H += sec("具体怎么操作", "", self.steps([("定手数：用总金额，不要用保证金", f"一手 IC 现在值 {wan(c[1] * 200)}。你有 {wan(c[1] * 200)}准备买中证 500，就买一手，不要因为保证金只要十几万就买好几手。"),
                                            ("开仓：买入当月或当季合约", f"现在当月是 {c[0]}，用限价单挂在买一卖一之间。刚开盘和收盘前价差大，避开。"),
                                            ("剩下的钱别闲着", "保证金以外的钱放货币基金或国债逆回购，但要留够随时能转进期货账户的现金。回测里按七成现金拿货币基金收益算。"),
                                            (f"换月：到期前几天，卖旧的买新的", f"{c[0]} 在 {self.day(t.exp[c[0]])}到期。提前一到五天，同时卖出 {c[0]}、买入 {n[0]}。两笔分开下单时，先后差几秒就可能差好几点。"),
                                            ("换月时重算一次手数", "指数涨跌之后，总金额变了，手数要跟着调，不然杠杆会悄悄变大。"),
                                            ("别做当天进出", f"当天开当天平，手续费是平时的 10 倍，一手 IC 大约 {c[1] * 200 * 2.3e-4:.0f} 元；隔夜再平只要约 {c[1] * 200 * .23e-4:.0f} 元。")]))
        H += self.calc_roll()
        qas = [("滚 IC 和买中证 500 ETF 有什么区别？", f"涨跌基本一样，多了贴水，少了分红。2016 年以来滚 IC 每年 {pct(s[0])}，ETF 每年 {pct(e[0])}。代价是要自己换月，要留现金防追加保证金。"),
               ("滚 IM 比滚 IC 好吗？", f"IM 从 2022 年 7 月上市以来每年 {pct(im[0])}，同期滚 IC 每年 {pct(self.st(R['IC', 'm1', A1])[0])}。中证 1000 波动更大，IM 途中跌过 {abs(im[1]):.0f}%。"),
               ("贴水会消失吗？", "会变浅。2023 年 IC 平均贴水只有前几年的一小半，行情过热时还会短暂变成升水。做中性策略的资金越多，贴水越深。")]
        H += faq(qas, True) + self.end([(BASE + "basis.html", "看今天的贴水"), (BASE + "margin.html", "算能扛住跌多少"), (BASE + "options.html", "加上期权")])
        return self.write(BASE + "roll.html", "滚 IC、滚 IM 贴水策略：历年收益、买哪个月、怎么换月", f"滚 IC 2016 年以来每年 {pct(s[0])}，中证 500 ETF {pct(e[0])}；滚 IM 上市以来 {pct(im[0])}，中证 1000 ETF {pct(ime[0])}。当月、下月、当季、下季谁更好，具体怎么下单和换月。", H, qas, ch, alt, self.live())

    def calc_roll(self):
        return sec("算一算：你的钱能买几手", "按不加杠杆来算。贴水按现在的当季合约，假设一年不变。", '<div class="cv" id="cr"><div class="cvi"><label>买哪个<select id="cr-p"><option value="IC">中证 500 IC</option><option value="IM">中证 1000 IM</option><option value="IF">沪深 300 IF</option><option value="IH">上证 50 IH</option></select></label><label>准备投入（万元）<input id="cr-m" inputmode="decimal" value="260"></label><label>你猜指数一年涨跌 %<input id="cr-g" inputmode="decimal" value="0"></label></div><div class="nw" id="cr-o"></div></div>', "cr", True)

    # ------------------------------------------------------------ hedging
    def hedging(self):
        t, ch, alt = self.t, {}, {}
        N, E = t.neutral(fx.ENH, "IC"), t.neutral([fx.ETF["IC"]], "IC")
        n1 = t.neutral(fx.ENH, "IC", a=A1)
        med = self.medfund("2015-12-31")
        sm, sn, cash = self.st(med), self.st(n1), self.st(self.money(A0))
        ic, i3 = self.q("IC"), self.q("IF")
        H = head("对冲和中性", f"持有股票，同时卖出期货，指数涨跌就互相抵消，只剩选股多赚的部分。问题是要付贴水：现在用 IC 对冲，每年大约 <b>{abs(ic[4]):.0f}%</b>。真实的公募对冲基金 2016 年以来每年 <b>{pct(sm[0])}</b>，货币基金是 <b>{pct(cash[0])}</b>。", pct(sm[0]), f"{len(fx.HEDGE)} 只公募对冲基金中位数，年化")
        self.growth("nt", ch, [("公募对冲基金中位数", "a", med), ("自己做：指增基金加空 IC", "v", N), ("货币基金", "g", self.money(A0))], "2016 年初投入 100 元", [pct(sm[0]), "", "对冲基金中位数年化"])
        H += f'<section class="tp"><h2 data-s="nt">对冲之后还剩多少</h2><p class="sub">自己做的那条：80% 买三只中证 500 指数增强基金，卖出等额 IC 当季合约，剩下放货币基金。</p>' + svg("nt", "对冲收益", True, " tall") + "</section>"
        # cost against excess
        Y = [str(y) for y in range(2016, int(self.asof[:4]) + 1)]
        ds = t.days("IC", A0)
        L = [fx.years(ds, t.fund(c, ds)) for c in fx.ENH]
        ex = fx.years(*t.roll("IC", "q1", a=A0, cash=0))
        px = fx.years(ds, [t.spot("IC", d) for d in ds])
        alpha = [round(statistics.mean(q[y] for q in L) - px[y], 1) for y in Y]
        cost = [round(-(ex[y] - px[y]), 1) for y in Y]
        won = sum(a + c > 0 for a, c in zip(alpha, cost))
        ch["ac"] = dict(t="cols", f="p", l=Y, s=[dict(n="指增基金比指数多赚", c="a", y=alpha), dict(n="卖期货付出的贴水", c="p", y=cost)], sub="三只中证 500 指数增强基金的平均，和卖出 IC 当季合约的成本", num=[f"{won} / {len(Y)}", "", "选股多赚的盖过贴水的年份"])
        H += sec(f"选股多赚的钱，{len(Y)} 年里只有 {won} 年盖过贴水", f"指增基金平均每年比指数多赚 {statistics.mean(alpha):.1f} 个百分点，卖期货平均每年付出 {abs(statistics.mean(cost)):.1f} 个。中性策略能不能赚钱，看的就是这两根柱子谁长。", svg("ac", "超额和贴水成本", True, " tall"), "ac", True)
        rows, X = [], self.F["x"]
        i0 = X.index("2015-12-31")
        for c in fx.HEDGE:
            f = self.F["f"][c]
            v = [(d, q) for d, q in zip(X[i0:], f["y"][i0:]) if q]
            if v[0][0] <= "2018-01-31":
                a = [d for d, _ in v], [q for _, q in v]
                y = fx.years(*a)
                rows.append((self.st(a)[0], [f"{f['n']}<small>{c}</small>", self.col(self.st(a)[0], 1), f'<span class="dn">{pct(self.st(a)[1], 0)}</span>', *(self.col(y[k], 0) if k in y else "—" for k in ("2020", "2021", "2022", "2023", "2024", "2025", self.asof[:4]))]))
        rows.sort(key=lambda r: -r[0])
        bt = sum(r[0] > cash[0] for r in rows)
        H += sec(f"真实基金：{len(rows)} 只里有 {bt} 只跑赢货币基金", f"2016 年以来（或成立以来）的年化。货币基金同期 {pct(cash[0])}。已经清盘的基金不在里面，实际平均只会更差。", table(["基金", "年化", "最大回撤", "2020", "2021", "2022", "2023", "2024", "2025", self.asof[:4]], [r for _, r in rows]).replace('class="tb"', 'class="tb stt"'))
        H += sec("算一算：你的股票要卖几手，一年付多少钱", "把持股金额除以一手期货的金额，再乘上股票相对指数的波动倍数。", '<div class="cv" id="ch"><div class="cvi"><label>用哪个对冲<select id="ch-p"><option value="IC">中证 500 IC</option><option value="IM">中证 1000 IM</option><option value="IF">沪深 300 IF</option><option value="IH">上证 50 IH</option></select></label><label>持股金额（万元）<input id="ch-m" inputmode="decimal" value="300"></label><label>波动倍数（贝塔）<input id="ch-b" inputmode="decimal" value="1"></label></div><div class="nw" id="ch-o"></div></div>', "chc", True)
        ws = "2024-09-23"
        k = fx.pick("IC", t.R[ws]["c"], t.exp, ws, "q1")
        gap = lambda d: t.R[d]["c"][k][0] / t.R[ws]["c"][k][0] - t.R[d]["x"][2] / t.R[ws]["x"][2]  # noqa: E731
        we = max((d for d in t.D if ws < d <= "2024-10-18"), key=gap)
        a, b = t.R[ws], t.R[we]
        up, fu = (b["x"][2] / a["x"][2] - 1) * 100, (b["c"][k][0] / a["c"][k][0] - 1) * 100
        H += sec("具体怎么操作", "", self.steps([("选跟你的股票最像的指数", "持有银行、白酒这类大盘股用 IF 或 IH，中小盘用 IC，小盘用 IM。选错了，对冲的是别人的涨跌。"),
                                            ("算手数，按金额对等", "持股 300 万、跟中证 500 一起涨跌，就除以一手 IC 的金额。算出来不是整数时，宁可少卖。"),
                                            ("卖出远一点的合约", f"过去卖当季比卖当月省。现在 IC 当季折合一年 {pct(ic[4])}，IF 当季 {pct(i3[4])}。"),
                                            ("账户里多留现金", "行情大涨时，股票赚的钱变不成保证金，期货亏的钱却当天就要补。至少留合约金额的三成。"),
                                            ("只在需要的时候对冲", "一直对冲等于一直付贴水。更常见的做法是在解禁、财报、长假前临时卖出，过后平掉。")]))
        H += sec(f"最怕的不是大跌，是暴涨：2024 年 9 月 23 日到 {self.day(we)}", f"中证 500 指数涨 {up:.0f}%，{k} 期货涨 {fu:.0f}%。卖出期货的人不光没赚到股票的涨幅，还多亏了 {fu - up:.0f} 个百分点，不少中性产品保证金不够，被迫在高位平仓。", tiles([("指数", pct(up, 0), "股票这边赚的", "up"), ("期货", pct(fu, 0), "空头这边亏的", "up"), ("净亏", pct(up - fu, 1), "股票完全跟上指数时", "dn")]), None, True)
        qas = [("市场中性策略现在还能赚钱吗？", f"要看选股超额能不能盖过贴水。现在 IC 贴水折合一年 {abs(ic[4]):.0f}%，公募指增基金过去平均每年只比指数多赚 {statistics.mean(alpha):.0f} 个百分点左右。"),
               ("散户需要对冲吗？", "多数情况下不需要。减仓不花钱，对冲每年要付贴水。只有股票卖不掉（比如限售），或者确信自己选股能大幅跑赢指数时，对冲才有意义。"),
               ("对冲用 IF 还是 IC？", "看持仓像哪个指数。IF 的贴水通常浅，但拿它对冲小盘股，两边不同步，可能两头亏。")]
        H += faq(qas, True) + self.end([(BASE + "basis.html", "看今天的贴水"), (BASE + "spread.html", "跨期和跨品种"), (BASE + "margin.html", "仓位和爆仓")])
        return self.write(BASE + "hedge.html", "股指期货对冲怎么做：手数计算、成本和中性策略真实收益", f"卖出期货对冲股票要几手、每年付多少贴水；{len(fx.HEDGE)} 只公募对冲基金 2016 年以来的真实收益，中位数每年 {pct(sm[0])}，货币基金 {pct(cash[0])}。", H, qas, ch, alt, self.live())

    # ------------------------------------------------------------ spreads
    def spreads(self):
        t, ch, alt = self.t, {}, {}
        V = {"ih": ("多 IC 空 IH", t.pair("IC", "m1", "IH", "m1", A0), "赌中盘跑赢大盘"), "if": ("多 IC 空 IF", t.pair("IC", "m1", "IF", "m1", A0), "赌中盘跑赢大盘"), "im": ("多 IM 空 IF", t.pair("IM", "m1", "IF", "m1", A1), "赌小盘跑赢大盘"), "mh": ("多 IM 空 IH", t.pair("IM", "m1", "IH", "m1", A1), "赌小盘跑赢大盘")}
        W = {"ic": ("IC 多近空远", t.pair("IC", "m1", "IC", "q2", A0), "买当月、卖下季"), "im": ("IM 多近空远", t.pair("IM", "m1", "IM", "q2", A1), "买当月、卖下季"), "rc": ("IC 多远空近", t.pair("IC", "q2", "IC", "m1", A0), "买下季、卖当月")}
        a, b = self.st(W["ic"][1]), self.st(V["ih"][1])
        H = head("跨期和跨品种", f"一边买、一边卖，不赌大盘涨跌，只赌两个合约谁更强。IC 买近月卖远月，2016 年以来每年 <b class='{te.cls(a[0])}'>{pct(a[0])}</b>；多 IC 空 IH 每年 <b class='{te.cls(b[0])}'>{pct(b[0])}</b>，但最多跌过 {abs(b[1]):.0f}%。", pct(a[0]), "IC 多近空远年化，2016 年以来")

        def group(cid, G, sub):
            A = {}
            for k, (n, r, w) in G.items():
                q = {}
                s = self.st(r)
                self.growth("x", q, [(n, "a", r), ("货币基金", "g", self.money(r[0][0]))], f"{w}。{self.day(r[0][0], 1)}投入 100 元，两边各等于本金，每天调平", [pct(s[0]), "", f"{n} 年化"])
                A[k] = {z: q["x"][z] for z in ("x", "s", "sub", "num")}
            alt[cid] = A
            k0 = next(iter(G))
            ch[cid] = dict(t="line", f="n", **A[k0])
            return ctl(cid, [(k, v[0]) for k, v in G.items()]).replace("cts", "cts lo") + svg(cid, sub, True, " tall")
        H += sec(f"跨期：买近月、卖远月，赚得少但稳", ch.get("sp", {}).get("sub", "买当月、卖下季"), group("sp", W, "跨期"), "sp")
        H += self.yearly([(f"{n}<small>{w}</small>", r) for n, r, w in W.values()]).join(['<section class="light"><h2>跨期逐年</h2><p class="sub">赚的是近月每次到期归零的那一段。贴水整体变浅时远月涨得更多，多近空远会亏，比如 2019 年。反过来做的多远空近，这些年几乎白忙一场。</p>', "</section>"])
        H += sec("跨品种：赌大小盘谁更强", "多 IC 空 IH", group("cp", V, "跨品种"), "cp")
        y = fx.years(*V["ih"][1])
        w, g = min(y, key=y.get), max(y, key=y.get)
        H += self.yearly([(f"{n}<small>{w_}</small>", r) for n, r, w_ in V.values()]).join([f'<section class="light"><h2>跨品种逐年：{g} 年赚 {y[g]:.0f}%，{w} 年亏 {abs(y[w]):.0f}%</h2><p class="sub">这不是对冲，是押风格。大盘股占优的年份会连着亏，2017 到 2018 年就是这样。好处是买的那边有贴水，时间站在你这边。</p>', "</section>"])
        n, f = self.now["IM"][0], self.now["IM"][3]
        gap = n[1] - f[1]
        nc, nf = round(self.now["IC"][0][1] * 200 * 3), round(self.now["IH"][0][1] * 300)
        H += sec("具体怎么操作", "", self.steps([("跨期：同一个指数，一手对一手", f"比如买一手 {n[0]}（{n[1]:,.0f} 点），同时卖一手 {f[0]}（{f[1]:,.0f} 点），现在差 {gap:,.0f} 点。差距拉大就赚，缩小就亏，一个点 200 元。"),
                                            ("跨品种：按金额对等，不是按手数", f"一手 IC 约 {wan(self.now['IC'][0][1] * 200)}，一手 IH 约 {wan(nf)}。两边金额要接近，大约 2 手 IC 对 3 手 IH。" ),
                                            ("两边一起下单", "先成交一边、另一边没成交，就变成了单边赌涨跌。先下成交少的那一边。"),
                                            ("换月时两边一起换", "近月到期要换到下一个月，远月等新合约上市后再往后移。"),
                                            ("事先想好在哪里认错", f"IC 多近空远最多跌过 {abs(a[1]):.0f}%，多 IC 空 IH 跌过 {abs(b[1]):.0f}%。按这个幅度倒推，能承受多少就做多少。")]))
        H += sec("期现套利：看得到，散户吃不到", "", '<div class="tw2 n3"><div><h3>升水时</h3><p>买 ETF、卖期货，等到期归零。这种机会少，往往几天就消失，扣掉费用所剩不多。</p></div><div><h3>贴水时</h3><p>理论上要借股票卖空、买期货。能借到的券少、利息高，所以深贴水能一直存在。</p></div><div><h3>变通做法</h3><p>本来就拿着 ETF 的人，可以卖掉 ETF 换成期货，赚的就是贴水。这其实就是滚贴水。</p></div></div>', None, True)
        qas = [("跨期套利没有风险吗？", f"有。贴水会突然变深或变浅，IC 多近空远最大回撤 {abs(a[1]):.0f}%，而且两边都要占保证金。"),
               ("多 IC 空 IH 是什么意思？", "买中证 500 期货、卖上证 50 期货，金额相等。中小盘涨得比大盘多就赚钱，不管整体涨跌。"),
               ("跨期保证金要交两份吗？", "交易所对同一品种的双向持仓有单边收取的安排，具体以期货公司为准，开仓前先问清楚。")]
        H += faq(qas, True) + self.end([(BASE + "roll.html", "滚贴水"), (BASE + "hedge.html", "对冲和中性"), (BASE + "basis.html", "今日贴水")])
        return self.write(BASE + "spread.html", "股指期货跨期套利和跨品种：多近空远、多 IC 空 IH 历年收益", f"IC 多近空远 2016 年以来每年 {pct(a[0])}，最大回撤 {pct(a[1], 0)}；多 IC 空 IH 每年 {pct(b[0])}，最大回撤 {pct(b[1], 0)}。每年收益、手数怎么配、怎么下单。", H, qas, ch, alt, self.live())

    # ------------------------------------------------------------ options
    def options_(self):
        t, ch, alt = self.t, {}, {}
        K = [("只滚期货", (), (), 1, "对照"), ("加卖 5% 虚值认购", ("C5",), (), 1, "涨超 5% 的部分让给别人，换权利金"), ("加卖平值认购", ("C0",), (), 1, "涨的都让出去，权利金最多"), ("加买 5% 虚值认沽", (), ("P5",), 1, "跌超 5% 有人赔，每月付保费"), ("领口：买认沽、卖认购", ("C5",), ("P5",), 1, "用卖认购的钱买保险"), ("不买期货，只卖 5% 认沽", ("P5",), (), 0, "跌破才亏，平时收权利金")]
        ST = {"IM": A1, "IF": "2019-12-23", "IH": "2022-12-19"}
        R = {p: [t.option(p, s, b, f, a=ST[p]) if s or b else None for _, s, b, f, _ in K] for p in ST}
        for p in R:
            a = R[p][1][0][0]
            R[p][0] = (*t.roll(p, "m1", a=a), [])
        S = {p: [self.st(r) for r in R[p]] for p in R}
        i0, i1, m0, m1 = S["IF"][0][0], S["IF"][1][0], S["IM"][0][0], S["IM"][1][0]
        H = head("期权增强", f"滚期货的同时买卖股指期权，改变赚钱和亏钱的样子。卖认购在沪深 300 上每年多赚 <b class='{te.cls(i1 - i0)}'>{pct(i1 - i0)}</b>，在中证 1000 上却是 <b class='{te.cls(m1 - m0)}'>{pct(m1 - m0)}</b>：小盘涨起来太快，卖掉的那截涨幅比权利金贵。", pct(i1), "IF 加卖认购年化，2020 年以来")
        A = {}
        for p in ("IM", "IF", "IH"):
            q = {}
            self.growth("x", q, [(K[0][0], "g", R[p][0]), ("加卖认购", "a", R[p][1]), ("加买认沽", "s", R[p][3]), ("只卖认沽", "v", R[p][5])], f"{NM[p]}，{self.day(R[p][0][0][0], 1)}投入 100 元，期权都用当月、虚值 5%", [pct(S[p][1][0]), "", f"{p} 加卖认购年化"])
            A[p.lower()] = {z: q["x"][z] for z in ("x", "s", "sub", "num")}
        alt["op"] = A
        ch["op"] = dict(t="line", f="n", **A["im"])
        H += f'<section class="tp">{ctl("op", [("im", "中证 1000"), ("if", "沪深 300"), ("ih", "上证 50")])}<h2 data-s="op">加上期权之后</h2><p class="sub" id="op-t">{A["im"]["sub"]}</p>' + svg("op", "期权增强", True, " tall") + "</section>"
        rows = [[f"{n}<small>{w}</small>", *(x for p in ("IM", "IF", "IH") for x in (self.col(S[p][i][0], 1), f'<span class="dn">{pct(S[p][i][1], 0)}</span>'))] for i, (n, _, _, _, w) in enumerate(K)]
        cost = i0 - S["IF"][3][0], m0 - S["IM"][3][0]
        H += sec(f"一直买保险很贵：每年少赚 {cost[1]:.0f} 到 {cost[0]:.0f} 个百分点" if min(cost) > 0 else "六种搭配的收益", f"中证 1000 从 {self.day(R['IM'][0][0][0], 1)}、沪深 300 从 {self.day(R['IF'][0][0][0], 1)}、上证 50 从 {self.day(R['IH'][0][0][0], 1)}算起。三个起点不同，只能上下比，不能左右比。", table(["做法", "中证 1000", "最大回撤", "沪深 300", "最大回撤", "上证 50", "最大回撤"], rows).replace('class="tb"', 'class="tb stt"'), None, True)
        d, c, v, s = R["IM"][1][2][-1]
        pd, pc, pv, _ = next(z for z in reversed(R["IM"][3][2]) if z[0] == d)
        k, pk = int(c.split("-")[2]), int(pc.split("-")[2])
        H += sec(f"拿最近一次举例：{self.day(d)}", f"当天中证 1000 指数 {s:,.0f} 点。一手 IM 是 200 元一点，一手期权是 100 元一点，所以一手期货要配两手期权。",
                 '<div class="tw2 gap">' + f"<div><h3>卖认购 {c.replace('-C-', ' 购 ')}</h3><p>权利金 {v:.1f} 点，两手收 {yuan(v * 200)}，占合约金额 {v / s * 100:.1f}%。到期不超过 {k:,} 点，这笔钱归你；超过了，多涨的部分归对方。</p></div>"
                 + f"<div><h3>买认沽 {pc.replace('-P-', ' 沽 ')}</h3><p>权利金 {pv:.1f} 点，两手付 {yuan(pv * 200)}，占合约金额 {pv / s * 100:.1f}%。到期跌破 {pk:,} 点，低多少赔你多少；没跌破，这笔钱就没了。</p></div></div>")
        H += sec("具体怎么操作", "", self.steps([("期权和期货配同一个月", "IM 配 MO，IF 配 IO，IH 配 HO。到期日是同一天，换月时一起换。"),
                                            ("手数按 1 比 2（IM）或 1 比 3（IF、IH）", "IM 一点 200 元，IF 和 IH 一点 300 元，期权都是一点 100 元。多卖就成了裸卖，暴涨时亏损没有上限。"),
                                            ("行权价选高 5% 左右", "太近，一涨就把利润让出去；太远，权利金少得不值得占保证金。"),
                                            ("行情急跌后别急着卖认购", "跌完之后反弹往往又快又猛，卖认购最容易在这时候踏空。2024 年 IM 只滚赚 " + pct(fx.years(*R["IM"][0][:2])["2024"], 0) + "，加卖认购是 " + pct(fx.years(*R["IM"][1][:2])["2024"], 0) + "。"),
                                            ("只卖认沽，要当成打算接货", "跌破后会按那个价格接下整份指数。按合约全额准备资金，不要只看保证金。")]), None, True)
        H += sec("逐年看：沪深 300", "", self.yearly([(f"{K[i][0]}", R["IF"][i]) for i in range(6)], 2020))
        qas = [("滚 IM 加卖认购期权划算吗？", f"过去不划算。2022 年 7 月以来只滚 IM 每年 {pct(m0)}，每月加卖高 5% 的认购是 {pct(m1)}。沪深 300 上反过来，{pct(i0)} 变成 {pct(i1)}。"),
               ("买认沽保护值得吗？", f"长期一直买不值得，沪深 300 上每年少赚约 {cost[0]:.0f} 个百分点。只在担心某段时间时买，或者买更远一点的。"),
               ("和雪球产品有什么关系？", "雪球本质上也是卖认沽：平时收高票息，跌破敲入线就要承担全部跌幅。自己卖认沽更透明，随时能平仓。")]
        H += faq(qas, True) + self.end([("https://options.zxcapitalgroup.com/", "A股期权行情"), (BASE + "roll.html", "滚贴水"), ("/tools/options.html", "期权教学")])
        return self.write(BASE + "options.html", "滚 IM、IF 加期权：备兑、领口、卖认沽的真实回测", f"股指期货搭配 MO、IO、HO 期权六种做法的收益和回撤：IF 加卖认购每年 {pct(i1)}，只滚是 {pct(i0)}；IM 加卖认购 {pct(m1)}，只滚是 {pct(m0)}。附手数搭配和操作步骤。", H, qas, ch, alt, self.live())

    # ------------------------------------------------------------ margin
    def falls(self, p, a, h):
        """The lowest point within h sessions of entry, for every entry since a (futures only)."""
        key = p, a, h
        self._f = getattr(self, "_f", {})
        if key not in self._f:
            _, v = self.t.roll(p, "m1", a=a, cash=0)
            self._f[key] = [min(v[i:i + h + 1]) / v[i] - 1 for i in range(len(v) - h)]
        return self._f[key]

    def called(self, p, r=.14):
        """Share of entries that fall short of margin within a year, by cash held against the contract."""
        f = self.falls(p, A1 if p == "IM" else A0, 243)
        return {b: sum(x + 1 < (1 - b) / (1 - r) for x in f) / len(f) * 100 for b in (.2, .25, .3, .35, .4, .45, .5, .6)}

    def margin(self):
        ch = {}
        t = self.t
        C, M = self.called("IC"), self.called("IM")
        im = self.now["IM"][0]
        N = im[1] * 200
        safe = next(b for b in C if C[b] < 1 and M[b] < 1)
        H = head("仓位和爆仓", f"一手 IM 值 {wan(N)}，保证金只要约 {wan(N * .14)}，但只放这点钱，跌一两天就要补。按历史算，一手准备合约金额的 <b>{safe * 100:.0f}%</b> 以上现金，买入后一年内才几乎没有被追加过。", f"{safe * 100:.0f}%", "一手至少准备这么多现金")
        H += sec("算一算：跌到多少点会被追加保证金", "期货公司一般在交易所 12% 的基础上再加几个点，可以改成你自己的。", '<div class="cv" id="cm"><div class="cvi"><label>买哪个<select id="cm-p"><option value="IM">中证 1000 IM</option><option value="IC">中证 500 IC</option><option value="IF">沪深 300 IF</option><option value="IH">上证 50 IH</option></select></label><label>账户资金（万元）<input id="cm-m" inputmode="decimal" value="50"></label><label>买几手<input id="cm-n" inputmode="numeric" value="1"></label><label>保证金比例 %<input id="cm-r" inputmode="decimal" value="14"></label></div><div class="nw" id="cm-o"></div></div>', "cm", True)
        ks = list(C)
        ch["cl"] = dict(t="cols", f="p", lab=0, l=[f"{b * 100:.0f}%" for b in ks], s=[dict(n="中证 500 IC，2016 年起", c="a", y=[round(C[b], 1) for b in ks]), dict(n="中证 1000 IM，2022 年起", c="v", y=[round(M[b], 1) for b in ks])], sub="横轴是账户现金占合约金额的比例，柱子是买入后一年内要追加保证金的比例", num=[f"{M[.3]:.0f}%", "", "IM 只放三成现金"])
        H += sec(f"只放三成现金，买 IM 的人里 {M[.3]:.0f}% 一年内要补钱", "把历史上每一天都当成买入日，看之后一年里有没有跌到保证金不够。按 14% 保证金算。", svg("cl", "追加保证金的比例", True, " tall"), "cl")
        rows = []
        for p, a, w in (("IC", "2015-04-16", "中证 500 IC，含 2015 年"), ("IC", A0, "中证 500 IC，2016 年起"), ("IM", A1, "中证 1000 IM，2022 年起"), ("IF", A0, "沪深 300 IF，2016 年起")):
            r = [w]
            for h in (21, 63, 243):
                f = sorted(self.falls(p, a, h))
                r += [f'<span class="dn">{pct(f[0] * 100, 0)}</span>', f'<span class="dn">{pct(f[len(f) // 20] * 100, 0)}</span>']
            rows.append(r)
        H += sec("买入之后，最多会跌多少", "“最惨”是历史上最倒霉的一次，“二十次里有一次”是比较常见的坏情况。已经算上贴水。", table(["", "一个月内最惨", "二十次里有一次", "三个月内最惨", "二十次里有一次", "一年内最惨", "二十次里有一次"], rows), None, True)
        ev = []
        for a, b, n, w in (("2015-06-12", "2015-09-02", "2015 年股灾", "交易所随后把保证金提到 40%，每天限开 10 手，期货几乎停摆"), ("2018-01-24", "2018-10-18", "2018 年慢跌", "没有哪天特别吓人，但连跌九个月，补钱补到放弃的人最多"), ("2024-01-02", "2024-02-05", "2024 年初小盘急跌", "雪球产品集中跌破敲入线，期货比指数跌得更多"), ("2024-09-23", "2024-10-08", "2024 年 9 月暴涨", "这次倒霉的是空头：期货变成大幅升水，保证金不够的被迫高位平仓")):
            x, y = t.R[a], t.R[b]
            z = []
            for p in ("IC", "IM"):
                c = fx.pick(p, x["c"], t.exp, a, "q1")
                if c is None:
                    z.append("—")
                    continue
                ds, v = t.roll(p, "q1", a=a, cash=0)
                z.append(self.col((v[ds.index(b)] - 1) * 100, 0))
            ev.append([f"{n}<small>{w}</small>", self.col((y["x"][2] / x["x"][2] - 1) * 100, 0), *z])
        H += sec("四次最疼的行情", "", table(["", "中证 500 指数", "IC 期货", "IM 期货"], ev).replace('class="tb"', 'class="tb stt"'))
        H += sec("管住仓位的几条规矩", "", self.steps([("按合约金额算仓位", "手里有 120 万，买一手 IM 就已经是满仓，不是一成多的仓位。"),
                                               ("期货账户只放一部分，其余随时能转", "放合约金额三成左右在期货账户，其余放货币基金。注意银期转账只在工作日的规定时间开放，晚上和周末转不进来。"),
                                               ("事先写好加钱和减仓的线", "比如可用资金低于合约金额 20% 就减仓。等期货公司打电话时，往往已经在最低点附近。"),
                                               ("长假前降一档", "外盘波动攒几天一起反映，交易所和期货公司也常在假期前上调保证金。"),
                                               ("空头要留得更多", "跌最多跌到零，涨没有上限。2024 年 9 月底，准备不够的空头几天内就被平掉了。")]), None, True)
        qas = [("买一手 IC 需要多少钱？", f"现在一手 IC 值 {wan(self.now['IC'][0][1] * 200)}，按 14% 算保证金约 {wan(self.now['IC'][0][1] * 28)}。想拿得住，最好准备合约金额一半以上的现金。"),
               ("什么是追加保证金？", "每天收盘按结算价算一次盈亏，亏损直接从账户扣。剩下的钱不够保证金，期货公司会通知补钱；不补，第二天就可能被强行平仓。"),
               ("爆仓会倒欠钱吗？", "会。如果开盘直接跳空，平仓价可能比账户能承受的还差，不够的部分要自己补上。")]
        H += faq(qas, True) + self.end([(BASE + "rules.html", "开户和规则"), (BASE + "roll.html", "滚贴水"), (BASE + "options.html", "用期权买保险")])
        return self.write(BASE + "margin.html", "一手 IC、IM 要多少钱，跌多少会爆仓", f"一手 IM 值 {wan(N)}，保证金约 {wan(N * .14)}。计算器算出跌多少点要追加保证金；历史上只放三成现金买 IM，{M[.3]:.0f}% 一年内要补钱。", H, qas, ch, None, self.live())

    # ------------------------------------------------------------ rules
    def rules(self):
        m = self.t.meta
        im = self.now["IM"][0]
        ch = {}
        H = head("开户和规则", f"个人开户前，账户里要连续 5 个交易日有 <b>50 万元</b>以上。一手合约从 {wan(min(self.now[p][0][1] * fx.MULT[p] for p in fx.P))}到 {wan(max(self.now[p][0][1] * fx.MULT[p] for p in fx.P))}不等，交易所保证金 {m['m']['IM'][0]:.0f}%。", "50 万", "开户前要有的资金")
        rows = []
        for p in fx.P:
            c = self.now[p][0]
            v = c[1] * fx.MULT[p]
            r, fee, x = m["m"][p]
            rows.append([f"{p}<small>{NM[p]}</small>", f"{fx.MULT[p]} 元", wan(v), wan(v * r / 100), f"{v * fee / 1e4:.0f} 元", f"{v * fee * x / 1e4:.0f} 元", {"IF": "IO", "IH": "HO", "IM": "MO"}.get(p, "—"), f"{m['cap'][p]:,} 手"])
        H += sec("四个合约，一手多少钱", f"价格用 {self.day(self.asof)}收盘的当月合约。保证金和手续费是交易所标准，期货公司会再加一点。", table(["合约", "一点", "一手金额", "保证金", "手续费", "当天平仓", "对应期权", "单月限仓"], rows).replace('class="tb"', 'class="tb stt"'), None, True)
        H += sec("开户要过的几关", "", self.steps([("先开普通期货账户", "在期货公司 App 上就能办，需要身份证、银行卡和视频验证。很多券商也能介绍开户。"),
                                            ("连续 5 个交易日有 50 万元以上", "看的是期货账户里的可用资金。开通之后可以转走。"),
                                            ("知识测试 80 分以上", "网上考，全程录像，题目是合约规则和风险常识。"),
                                            ("有交易记录", "二选一：累计 10 个交易日、20 笔以上的仿真交易，或近三年有 10 笔以上商品期货成交。"),
                                            ("开通权限，绑定银行卡", "通过后再申请股指期权权限，门槛差不多。已在别家开通过的，可以问能不能减免。")]))
        d = dt.date.fromisoformat(self.asof)
        ex = sorted({(self.t.exp[c], c[2:]) for c in self.r["c"]})
        H += sec("到期日和每天的时间", "", '<div class="tw2">' + f"<div><h3>现在挂牌的四个月份</h3>" + table(["合约", "最后交易日", "还剩"], [[k, self.day(e, 1), f"{(dt.date.fromisoformat(e) - d).days} 天"] for e, k in ex])
                 + "</div><div><h3>交易时间和结算</h3><p>上午 9:30 到 11:30，下午 1:00 到 3:00，没有夜盘。每天涨跌停 10%。</p><p>到期日是每月第三个周五，碰上放假往后顺延。最后按指数当天最后两小时的平均价结算，只结现金，不交股票。</p><p>同时挂四个月份：当月、下月，再往后两个季月（3、6、9、12 月）。</p></div></div>", None, True)
        H += sec("下单时最容易犯的错", "", '<div class="tw2 n3">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in (("买开写成卖开", "期货能双向开仓。买入开仓是看涨，卖出开仓是看跌，平仓要选“平”，不然会多空各拿一手。"), ("当天买当天卖", f"平今仓手续费是平时的 {m['m']['IM'][2]:.0f} 倍，一手 IM 约 {im[1] * 200 * m['m']['IM'][1] * m['m']['IM'][2] / 1e4:.0f} 元。想当天退出，有时可以先反向开一手锁住，第二天再一起平。"), ("忘了换月", "到期日不处理会自动按结算价了结，仓位就没了。日历上提前一周标好。"), ("用市价单追", "远月合约买卖价差可能好几个点。用限价单，挂在中间等一等。"), ("只盯指数", "指数没动，贴水变化也会让期货涨跌一两个百分点，短期拿着要有准备。"), ("把钱全放进期货账户", "期货账户里的闲钱基本没有利息。留够保证金和缓冲，其余放货币基金。"))) + "</div>")
        H += sec("几个常用的词", "", '<dl class="gl">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in (("贴水、升水", "期货比指数便宜叫贴水，比指数贵叫升水"), ("基差", "期货和指数的差价"), ("换月、移仓", "卖掉快到期的合约，买入后面月份的"), ("主力合约", "成交和持仓最多的那个月份"), ("名义金额", "点数乘以每点多少钱，才是真正的仓位"), ("结算价", "每天算盈亏用的价格，是最后一小时的平均价"), ("虚值、平值", "行权价离现价还有一段叫虚值，正好差不多叫平值"), ("敲入", "雪球产品跌破约定的线，开始承担全部亏损"))) + "</dl>", None, True)
        qas = [("没有 50 万可以做股指期货吗？", "不能。个人开 ETF 期权同样要 50 万元。资金不够就直接买中证 500、中证 1000 指数基金。不要用别人的账户，也不要碰场外配资。"),
               ("一手 IM 手续费多少？", f"交易所收成交金额的万分之 {m['m']['IM'][1]}，现在一手约 {im[1] * 200 * m['m']['IM'][1] / 1e4:.0f} 元，当天平仓约 {im[1] * 200 * m['m']['IM'][1] * m['m']['IM'][2] / 1e4:.0f} 元，期货公司另外再加。"),
               ("股指期货哪天到期？", f"每月第三个周五，遇假期顺延。最近一次是 {self.day(ex[0][0], 1)}。")]
        H += faq(qas, True) + self.end([(BASE + "margin.html", "仓位和爆仓"), (BASE + "basis.html", "今日贴水"), ("http://www.cffex.com.cn/", "中金所官网")])
        return self.write(BASE + "rules.html", "股指期货开户条件、保证金、手续费和到期日", f"股指期货开户要 50 万元和知识测试；IF、IH、IC、IM 一手多少钱、保证金 {m['m']['IM'][0]:.0f}%、手续费、当天平仓费、到期日和常见错误。", H, qas, ch, None, self.live())

    def all(self):
        return [f() for f in (self.overview, self.discount, self.rolling, self.hedging, self.spreads, self.options_, self.margin, self.rules)]


def main():
    te.g.OUT = ROOT
    print("wrote", *Fut().all())


if __name__ == "__main__":
    main()
