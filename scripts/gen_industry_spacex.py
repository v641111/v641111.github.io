# -*- coding: utf-8 -*-
"""The SpaceX section: /industry/spacex/ (overview) and its eight pages, + /zh/.

    python scripts/gen_industry_spacex.py

Reads data/spacex.json (update_spacex.py, twice a day), content/spacex.json (accounts, unlock dates, Starship flights and
news, by hand) and the data-centre list in data/power.json. Shared parts are in sect_kit.py; the calculators, the
cumulative launch chart and the flight table's picture are in assets/zx/spacex.js.
"""
import datetime as dt
import json
import os

from sect_kit import ROOT, Sect, bars, ctl, esc, faq, foot, head, pct, sec, svg, table, te, tiles

BASE = "/industry/spacex/"
# the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "launches.html", "Launches", "火箭发射"), (BASE + "starship.html", "Starship", "星舰"), (BASE + "starlink.html", "Starlink", "星链"), (BASE + "ai.html", "AI Computing", "AI 算力"),
         (BASE + "earnings.html", "Results", "财报"), (BASE + "valuation.html", "Valuation", "估值拆解"), (BASE + "unlock.html", "Unlocks & Musk", "解禁和马斯克"), (BASE + "peers.html", "Space Stocks", "太空概念股")]
SRC = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1181412"
PADS = {"SLC4E": ("范登堡 4E", "Vandenberg 4E"), "LC40": ("卡纳维拉尔角 40", "Cape Canaveral 40"), "LC39A": ("肯尼迪 39A", "Kennedy 39A"), "OLP2": ("星舰基地 2 号台", "Starbase pad 2"), "OLP1": ("星舰基地 1 号台", "Starbase pad 1")}


class Sx(Sect):
    base, pages, name, title = BASE, PAGES, "spacex", ("SpaceX", "SpaceX")

    def __init__(self, lang, D, C, E):
        super().__init__(lang)
        self.D, self.C, self.E = D, C, E
        P, self.L, self.star = D["px"], D["launch"], D["star"]
        self.P, self.asof = P, P["day"]
        self.pr, self.sh = P["y"][-1], P["sh"]
        self.cap = self.pr * self.sh / 1e6                               # $ millions
        self.q = C["q"]
        self.tot, self.seg, self.sub, self.ops, self.bal, self.sq = C["tot"], C["seg"], C["sub"], C["ops"], C["bal"], C["sub"]["q"]
        self.net = self.bal["cash"] + self.bal["sec"] - self.bal["debt"]
        self.ys = {r[0]: r[1:] for r in self.L["ys"]}
        self.y = self.L["y"]
        self.full = self.L["day"][:4] != self.y                          # the year is over
        self.hi = max(P["y"])
        gw = self.ops["gw"]
        self.pergw = self.sub["infra"][-1] * 4 / ((gw[-1] + gw[-2]) / 2)      # $ millions a year for each GW
        # today's scale: the last quarter times four, operating margin less 21% tax
        s = self.seg
        m = lambda k: max(0, s[k]["op"][-1] / s[k]["rev"][-1] * 79)  # noqa: E731
        o = self.ops
        up = self.sub["consumer"][-1] / ((o["subs"][-1] + o["subs"][-2]) / 2) / 3
        self.today = dict(space=[round(s["space"]["rev"][-1] * 4 / 1e3, 1), round(m("space"), 1), 25], star=[o["subs"][-1], round(up), round(m("conn"), 1), 25], ent=[round(self.sub["ent"][-1] * 4 / 1e3, 1), round(m("conn"), 1), 25],
                          ai=[round((gw[-1] + gw[-2]) / 2, 2), round(self.pergw / 1e3, 1), round(m("si"), 1), 25], ads=[round(self.sub["ads"][-1] * 4 / 1e3, 1), round(m("si"), 1), 25], yr=0, r=10)
        t = self.today
        self.now = (t["space"][0] * t["space"][1] + t["star"][0] * t["star"][1] * .012 * t["star"][2] + t["ent"][0] * t["ent"][1] + t["ai"][0] * t["ai"][1] * t["ai"][2] + t["ads"][0] * t["ads"][1]) / 100 * 25 * 1e3 + self.net
        self.un = sorted(C["unlock"], key=lambda u: u["d"] + ("-32" if len(u["d"]) == 7 else ""))
        self.free = sum(u["n"] for u in self.un if self.past(u))
        self.left = sum(u["n"] for u in self.un if not self.past(u))
        F = C["flights"]
        self.F, self.fy = F, [f for f in F if f["d"][:4] == self.y]
        self.W = self.says()

    # ------------------------------------------------------------ words
    def past(self, u):
        return u["d"] <= self.asof if len(u["d"]) == 10 else u["d"] < self.asof[:7]

    def usd(self, m, d=None):
        return te.usd(m, self.zh, d)

    def m(self, m):
        """Millions of dollars, short, for tables."""
        a, s = abs(m), "−" if m < 0 else ""
        return s + (f"{a / 100:,.{1 if a < 10000 else 0}f} 亿" if self.zh else f"${a / 1e3:,.1f}B" if a >= 1000 else f"${a:,.0f}M")

    def ql(self, d, long=False):
        y, q = d[:4], (int(d[5:7]) + 2) // 3
        return te.qn(f"{y}Q{q}", self.zh) if long else f"{y[2:]}Q{q}" if self.zh else f"Q{q} {y[2:]}"

    def shr(self, n):
        """Millions of shares."""
        return (f"{n / 100:,.{1 if n >= 1000 else 2}f} 亿" if self.zh else f"{n / 1e3:.2f}bn" if n >= 1000 else f"{n:,.0f}M")

    def pad(self, k):
        return PADS.get(k, (k, k))[0 if self.zh else 1]

    def says(self):
        T, C, L = self.T, self.C, self.L
        n, w = self.ys[self.y][1], self.ys[self.y][0]
        o, g = self.ops, C["guide"]
        si, cn = self.seg["si"], self.seg["conn"]
        both = next((f for f in reversed(self.F) if f["b"] == f["s"] == "catch"), None)
        nx = next(u for u in self.un if not self.past(u))
        up = [r["ytd"] for k, r in self.P["stocks"]["rows"].items() if k not in ("^GSPC", "XLU") and r["ytd"] is not None]
        return dict(
            launches=(f"{n}", T(f"{self.y} 年入轨发射", f"orbital launches in {self.y}"), T(f"占全球的 {n / w * 100:.0f}%。猎鹰九号的助推器平均飞到第 {L['age']:.0f} 次。", f"{n / w * 100:.0f}% of the world’s total. The average Falcon 9 flies on a booster’s {L['age']:.0f}th trip.")),
            starship=(f"{len(self.F)}", T("次试飞", "test flights"), T(f"{self.day(both['d'])}第一次两级都收回来。还没做到的是重复使用飞船和在轨加注。", f"Both stages came back for the first time on {self.day(both['d'])}. Reusing a ship and refuelling in orbit are still to come.")),
            starlink=(T(f"{o['subs'][-1] * 100:,.0f} 万", f"{o['subs'][-1]}M"), T("星链用户，9 月底", "Starlink subscribers, September"), T(f"一年多了 {(o['subs'][-1] / o['subs'][1] - 1) * 100:.0f}%，每户每月从 {o['arpu'][1]} 美元降到 {o['arpu'][-1]} 美元。目前最赚钱的一块。", f"Up {(o['subs'][-1] / o['subs'][1] - 1) * 100:.0f}% in a year, while each pays ${o['arpu'][-1]} a month instead of ${o['arpu'][1]}. The most profitable part today.")),
            ai=(f"{o['gw'][-1]} GW", T("在用算力，9 月底", "computing in use, September"), T(f"三季度收入 {self.usd(si['rev'][-1])}，超过星链。投入更大：同一季度花了 {self.usd(si['capex'][-1])}。", f"Third-quarter revenue of {self.usd(si['rev'][-1])} passed Starlink’s. It cost more: {self.usd(si['capex'][-1])} of investment in the same quarter.")),
            earnings=(self.usd(self.tot["ni"][-1]).replace("美元", ""), T("三季度净利润（美元）", "third-quarter profit"), T(f"上市后第一次盈利。但前九个月的经营现金只够付投资的 {self.bal['ocf9'] / self.bal['cx9'] * 100:.0f}%。", f"The first since listing. Yet cash from operations covered only {self.bal['ocf9'] / self.bal['cx9'] * 100:.0f}% of investment in nine months.")),
            valuation=(f"{self.now / self.cap * 100:.0f}%", T("市值有现有业务支撑", "of the value rests on today’s business"), T("按三季度的规模、25 倍利润算。其余要靠还没建成的算力和星舰，可以自己拖动假设。", "At third-quarter scale and 25 times profit. The rest needs computing and rockets not yet built. Set your own assumptions.")),
            unlock=(self.shr(nx["n"]).strip(), T(f"股，{self.day(nx['d'])}解禁", f"shares unlock in {self.day(nx['d'])}") if len(nx["d"]) == 7 else T(f"股，{self.day(nx['d'])}解禁", f"shares unlock on {self.day(nx['d'])}"), T("最大的一批在 2027 年 6 月：马斯克约 64 亿股，占总股数近一半。", "The largest batch comes in June 2027: Elon Musk’s 6.4 billion shares, nearly half of the total.")),
            peers=(f"{sum(v < 0 for v in up)} / {len(up)}", T("只太空股今年下跌", "space stocks are down this year"), T("谷歌和 EchoStar 手里有 SpaceX 的股票或收股票的权利，其余大多是对手。", "Alphabet and EchoStar hold its shares or a right to them; most of the others are rivals.")))

    # ------------------------------------------------------------ overview
    def overview(self, cr):
        T, C, P = self.T, self.C, self.P
        ch = {}
        d1 = (self.pr / P["y"][-2] - 1) * 100
        ipo = C["ipo"]["price"]
        s = self.seg
        H = (f'<header class="hero"><img src="/assets/industry/starship.jpg" alt="{T("夜里等待发射的星舰", "Starship on its pad at night")}" fetchpriority="high"><div><h1>SpaceX</h1>'
             f'<p class="sub">{T("火箭让它出名，星链在赚钱，AI 算力在花钱，而且收入刚刚超过了星链。这里用财报、发射记录和每天的股价，看两万亿美元的市值靠什么撑着。", "Rockets made its name, Starlink earns the money, and AI computing, which spends it, has just overtaken Starlink in revenue. These pages use filings, launch logs and daily prices to show what holds up a $2 trillion value.")}</p>'
             f'<p class="hn"><b class="n">${self.pr:,.2f}</b><span class="n {te.cls(d1)}">{T("最近一天 ", "")}{pct(d1)}{T("", " on the day")}</span><span class="n {te.cls(self.pr - ipo)}">{T("比发行价 ", "")}{pct((self.pr / ipo - 1) * 100, 0)}{T("", " from the offer price")}</span><span>{T("市值 ", "Worth ")}{self.usd(self.cap)}</span></p></div>'
             f'<a class="crd" href="{cr["page"]}" target="_blank" rel="noopener">{T("照片", "Photo")}: {esc(cr["artist"])}, {esc(cr["license"])}</a></header>')
        H += self.entries(self.W)
        nm = dict(space=T("火箭和飞船", "Space"), conn=T("星链", "Starlink"), si=T("AI 和 X", "AI and X"))
        ch["seg"] = self.segchart("rev", nm)
        tot = self.tot["rev"][-1]
        H += sec(T(f"AI 第一次超过星链，占三季度收入的 {s['si']['rev'][-1] / tot * 100:.0f}%", f"AI has overtaken Starlink, with {s['si']['rev'][-1] / tot * 100:.0f}% of third-quarter revenue"),
                 ch["seg"]["sub"], svg("seg", T("各业务收入", "Revenue by business"), True), "seg", True)
        ch["px"] = dict(t="line", f="d0", x=P["x"], s=[dict(n="SPCX", c="v", y=P["y"], fill=1)], marks=[[ipo, T(f"发行价 {ipo} 美元", f"Offer price ${ipo}")]], num=[f"${self.pr:,.2f}", "", self.day(P["day"], 1)], sub=T("SpaceX 每天收盘价，2026 年 6 月 12 日上市", "SpaceX closing price since listing on 12 June 2026"))
        q0 = next(v for v in P["qqq"] if v)
        qq = (next(v for v in reversed(P["qqq"]) if v) / q0 - 1) * 100
        me = (self.pr / P["y"][0] - 1) * 100
        lo = min(P["y"])
        H += sec(T(f"从上市首日收盘算{'涨' if me > 0 else '跌'}了 {abs(me):.0f}%，同期纳指 100 {'涨' if qq > 0 else '跌'}了 {abs(qq):.0f}%", f"{'Up' if me > 0 else 'Down'} {abs(me):.0f}% from its first close, against {pct(qq, 0)} for the Nasdaq-100"),
                 T(f"收盘价最高 {self.hi:,.2f} 美元（{self.day(P['x'][P['y'].index(self.hi)])}），最低 {lo:,.2f} 美元（{self.day(P['x'][P['y'].index(lo)])}）。", f"The highest close was ${self.hi:,.2f} on {self.day(P['x'][P['y'].index(self.hi)])}, the lowest ${lo:,.2f} on {self.day(P['x'][P['y'].index(lo)])}."), svg("px", T("SpaceX 股价", "SpaceX share price")), "px")
        N = sorted((r for g in C["news"].values() for r in g), key=lambda r: r["date"], reverse=True)[:7]
        H += self.two((T("最近发生了什么", "What has happened"), self.news(N)), (T("接下来看什么", "What comes next"), self.news([dict(r, date=r["date"].replace("-", ".", 0)) for r in C["next"] if r["date"] >= self.asof[:len(r["date"])]])), True)
        qas = [(T("SpaceX 的股票代码是什么，在哪里买？", "What is SpaceX’s ticker?"), T("代码是 SPCX，2026 年 6 月 12 日在纳斯达克上市，发行价 135 美元。能买美股的券商都可以交易。", "SPCX. It listed on Nasdaq on 12 June 2026 at $135 a share, and any broker that offers US stocks can trade it.")),
               (T("SpaceX 现在赚钱吗？", "Is SpaceX profitable?"), T(f"2026 年三季度净利润 {self.usd(self.tot['ni'][-1])}，是上市后第一次盈利。前两个季度合计亏损 {self.usd(-sum(self.tot['ni'][4:6]))}。", f"It earned {self.usd(self.tot['ni'][-1])} in the third quarter of 2026, its first profit since listing, after losing {self.usd(-sum(self.tot['ni'][4:6]))} in the first half.")),
               (T("SpaceX 最大的收入来源是什么？", "What brings in the most revenue?"), T(f"三季度是 AI 算力和 X，{self.usd(s['si']['rev'][-1])}；星链 {self.usd(s['conn']['rev'][-1])}；火箭和飞船 {self.usd(s['space']['rev'][-1])}。", f"In the third quarter AI computing and X brought in {self.usd(s['si']['rev'][-1])}, Starlink {self.usd(s['conn']['rev'][-1])}, and rockets and spacecraft {self.usd(s['space']['rev'][-1])}.")),
               (T("SpaceX 会和特斯拉合并吗？", "Will SpaceX merge with Tesla?"), T("双方在 2026 年 12 月 7 日公告，合并的讨论已经结束，特别委员会也解散了。", "On 7 December 2026 the companies said talks on a combination had ended and the special committee was dissolved."))]
        H += faq(qas, self.zh)
        H += foot(T(f"股价来自雅虎财经，截至 {self.day(P['day'], 1)}；财务数据来自 SpaceX 提交给美国证监会的文件；发射记录来自 Jonathan McDowell（CC BY 4.0）。", f"Prices from Yahoo Finance to {self.day(P['day'], 1)}; accounts from SpaceX’s SEC filings; launch log by Jonathan McDowell (CC BY 4.0)."),
                  [("/stock/SPCX.html", T("SPCX 个股页", "SPCX stock page")), ("/industry/tesla/", T("特斯拉", "Tesla")), ("/industry/power/datacenters.html", T("AI 数据中心", "AI data centres"))], self.zh)
        return self.write(BASE, T("SpaceX 股票 SPCX：股价、星舰、星链、AI 算力和解禁日期", "SpaceX stock (SPCX): price, Starship, Starlink, AI computing and unlocks"),
                          T(f"SpaceX 市值 {self.usd(self.cap)}，三季度收入 {self.usd(tot)}。火箭发射、星舰试飞、星链用户、AI 算力、财报、估值拆解和解禁时间表，每天更新。", f"SpaceX is worth {self.usd(self.cap)} on quarterly revenue of {self.usd(tot)}. Launches, Starship flights, Starlink subscribers, AI computing, results, valuation and the unlock calendar, updated daily."), H, qas, ch)

    def segchart(self, k, nm):
        T, s = self.T, self.seg
        t = {"rev": T("每个季度的收入，美元", "Revenue each quarter"), "op": T("每个季度的营业利润，美元", "Operating profit each quarter"), "eb": T("每个季度的调整后 EBITDA，美元", "Adjusted EBITDA each quarter"), "capex": T("每个季度的资本开支，美元", "Investment each quarter")}[k]
        return dict(t="cols", l=[self.ql(d) for d in self.q], s=[dict(n=nm[a], c=c, y=s[a][k]) for a, c in (("space", "s"), ("conn", "v"), ("si", "a"))], stack=1, f="m", sub=t, num=[self.usd(self.tot[k][-1]), "", self.ql(self.q[-1], True)])

    # ------------------------------------------------------------ launches
    def launches(self):
        T, L, C = self.T, self.L, self.C
        n, w, mn, mw = self.ys[self.y][1], self.ys[self.y][0], self.ys[self.y][3], self.ys[self.y][2]
        ch = {}
        fam = dict(L["fam"])
        H = head(T("火箭发射", "Launches"), T(f"{self.y} 年{'全年' if self.full else '到现在'}，SpaceX 入轨发射 <b>{n} 次</b>，全球其他所有公司和国家加起来 <b>{w - n} 次</b>。送进太空的重量，它占 <b>{mn / mw * 100:.0f}%</b>。", f"SpaceX has made <b>{n}</b> orbital launches {'' if self.full else 'so far '}in {self.y}; everyone else on Earth, <b>{w - n}</b>. By weight it carried <b>{mn / mw * 100:.0f}%</b> of what went up."), f"{n / w * 100:.0f}%", T(f"{self.y} 年全球发射次数的占比", f"of the world’s launches in {self.y}"))
        H += sec(T("一枚助推器，能飞很多次", "The same boosters, again and again"), "", tiles([
            (T("飞得最多的助推器", "Most-flown booster"), f"{L['top'][0][1]}{T(' 次', '')}", T(f"编号 B{L['top'][0][0]}，最近一次 {self.day(L['top'][0][2])}", f"flights by B{L['top'][0][0]}, last on {self.day(L['top'][0][2])}"), ""),
            (T(f"{self.y} 年每次发射用的助推器", f"Average booster in {self.y}"), T(f"第 {L['age']:.0f} 飞", f"{L['age']:.0f}th flight"), T(f"{L['old10']}% 的发射用的是飞过十次以上的", f"{L['old10']}% of launches used one with over ten flights"), ""),
            (T("两次飞行的间隔", "Between two flights"), T(f"{L['gap'][0]} 天", f"{L['gap'][0]} days"), T(f"中位数；最快 {L['gap'][1]} 天", f"median; the fastest took {L['gap'][1]}"), ""),
            (T(f"{self.y} 年在飞的助推器", f"Boosters in use in {self.y}"), f"{L['nb']}{T(' 枚', '')}", T(f"完成了 {fam.get('Falcon', 0)} 次猎鹰发射", f"flew {fam.get('Falcon', 0)} Falcon missions"), "")]))
        # quarter by quarter, what flew
        qs = sorted(L["qk"])
        K = [("star", T("自家星链", "Own Starlinks"), "v"), ("gov", T("美国军方和情报部门", "US military and intelligence"), "a"), ("com", T("商业和外国客户", "Commercial and foreign"), "s"), ("crew", T("空间站", "Space station"), "p"), ("ship", T("星舰", "Starship"), "g")]
        ch["kind"] = dict(t="cols", l=[(f"{q[2:4]}Q{q[-1]}" if self.zh else f"Q{q[-1]} {q[2:4]}") for q in qs], s=[dict(n=nm, c=c, y=[L["qk"][q].get(k, 0) for q in qs]) for k, nm, c in K], stack=1, f="n", sub=T("每个季度的发射次数，按用途分", "Launches each quarter, by purpose"), num=[str(sum(L["qk"][qs[-1]].values())), T("次", "launches"), T("本季度到现在", "this quarter so far")])
        a, b = L["qk"][qs[-1]], L["qk"][qs[-4]]
        t = (T(f"星链发射从一季度的 {b['star']} 次降到四季度的 {a.get('star', 0)} 次，军方订单只补上一部分", f"Falcon’s Starlink launches fell from {b['star']} in the first quarter to {a.get('star', 0)}; the military filled only part of the gap") if qs[-1] == "2026Q4" and a.get("star", 0) < b["star"] / 2 else T("每个季度都在发什么", "What it launches"))
        H += sec(t, T("新一代 V3 星链太大，猎鹰装不下，只能靠星舰送。", "The new V3 Starlinks are too big for Falcon and go up on Starship."), svg("kind", T("每季度发射，按用途", "Launches by purpose"), True), "kind", True)
        ch["cum"] = dict(t="line", f="n", md=1, x=[], s=[])
        yrs = sorted(L["cum"])[-4:]
        end = 366 if self.full else dt.date.fromisoformat(L["day"]).timetuple().tm_yday
        xs = [*range(1, 366, 4), 365]
        ch["cum"].update(x=[(dt.date(int(self.y), 1, 1) + dt.timedelta(days=v - 1)).isoformat() for v in xs], s=[dict(n=y, c=c, w=3 if y == self.y else 1.8, y=[None if y == self.y and v > end + 3 else sum(d <= v or v == 365 for d in L["cum"][y]) for v in xs]) for y, c in zip(yrs, "gspa")], num=[str(n), T("次", ""), self.day(L["day"])], sub=T("从 1 月 1 日起累计的发射次数", "Launches counted from 1 January"))
        last = str(int(self.y) - 1)
        same = sum(d <= end for d in L["cum"].get(last, []))
        H += sec(T(f"比{'前一年' if self.full else '去年同期'}{'多' if n > same else '少'} {abs(n - same)} 次", f"{abs(n - same)} {'more' if n > same else 'fewer'} than {'the year before' if self.full else 'at this point last year'}"), ch["cum"]["sub"], svg("cum", T("累计发射次数", "Cumulative launches"), True), "cum")
        ys = [y for y in sorted(self.ys) if y >= "2015"]
        lay = lambda i, f, nu, su: dict(t="cols", l=[y if self.zh or 1 else y for y in ys], s=[dict(n="SpaceX", c="v", y=[self.ys[y][i + 1] for y in ys]), dict(n=T("全球其他", "Everyone else"), c="g", y=[self.ys[y][i] - self.ys[y][i + 1] for y in ys])], stack=1, f=f, num=nu, sub=su)  # noqa: E731
        A = {"n": lay(0, "n", [f"{n / w * 100:.0f}%", T("来自 SpaceX", "by SpaceX"), self.y], T("每年入轨发射次数", "Orbital launches a year")), "t": lay(2, "n", [f"{mn / mw * 100:.0f}%", T("来自 SpaceX", "by SpaceX"), self.y], T("每年送上太空的重量，吨，不含星舰试飞", "Tonnes sent up a year, without Starship’s test flights"))}
        ch["yr"] = dict(A["n"])
        H += sec(T(f"2020 年它发射 {self.ys['2020'][1]} 次，{self.y} 年 {n} 次", f"From {self.ys['2020'][1]} launches in 2020 to {n} in {self.y}"), A["n"]["sub"], ctl("yr", [("n", T("次数", "Launches")), ("t", T("重量", "Weight"))]).replace("cts", "cts lo") + svg("yr", T("每年发射", "Launches a year"), True), "yr", True)
        # tables
        rec = "".join(f"<tr><td class=l>{esc(r[2])}<small>{esc(r[1])}{T(f'，第 {r[4]} 飞', f', flight {r[4]} of its booster') if r[4] else ''}</small></td><td>{self.day(r[0])}</td><td class=pd>{self.pad(r[3])}</td></tr>" for r in L["last"][:8])
        nx, today = "", dt.date.today().isoformat()
        for net, nm, st, pr, pad in (r for r in self.D["next"]["r"] if r[0][:10] >= today):
            v, m = nm.split(" | ", 1) if " | " in nm else ("", nm)
            exact = pr in ("MIN", "SEC", "HR", "DAY") or st == "Go"
            when = self.day(net[:10]) if exact else self.day(net[:7]) if pr == "M" else T(f"{net[:4]} 年{ {'Q1': '一季度', 'Q2': '二季度', 'Q3': '三季度', 'Q4': '四季度', 'H1': '上半年', 'H2': '下半年'}.get(pr, '')}", f"{pr + ' ' if pr and len(pr) == 2 else ''}{net[:4]}")
            nx += f"<tr><td class=l>{esc(m)}<small>{esc(v.replace(' Block 5', ''))}</small></td><td>{when}</td></tr>"
            if nx.count("<tr>") >= 10:
                break
        tb = lambda hd, b: '<div class="tw"><table class="tb stt"><thead><tr>' + "".join(f"<th{'' if i else ' class=l'}>{h}</th>" for i, h in enumerate(hd)) + f"</tr></thead><tbody>{b}</tbody></table></div>"  # noqa: E731
        H += self.two((T("最近的发射", "Latest launches"), tb([T("任务", "Mission"), T("日期", "Date"), T("发射台", "Pad")], rec)), (T("接下来的发射", "Coming up"), tb([T("任务", "Mission"), T("预计", "Expected")], nx)), False)
        top = [(f"B{b}", T(f"最近 {self.day(d, 1)}", f"last {self.day(d, 1)}"), c / L["top"][0][1], T(f"{c} 次", f"{c}"), "v") for b, c, d in L["top"][:8]]
        ch["top"] = dict(t="rows", r=[dict(n=r[0], s=r[1], v=r[2], t=r[3], c="v") for r in top], sub=T("同一枚助推器的飞行次数", "Flights by a single booster"), o=dict(val=70, lab=170))
        H += sec(T("飞得最多的八枚助推器", "The eight most-flown boosters"), "", bars(top), "top", True)
        qas = [(T(f"SpaceX {self.y} 年发射了多少次？", f"How many launches has SpaceX made in {self.y}?"), T(f"截至 {self.day(L['day'], 1)}，{n} 次入轨发射，其中猎鹰 {fam.get('Falcon', 0)} 次、星舰 {fam.get('Starship', 0)} 次。同期全球一共 {w} 次。", f"{n} orbital launches to {self.day(L['day'], 1)}: {fam.get('Falcon', 0)} Falcons and {fam.get('Starship', 0)} Starships, out of {w} worldwide.")),
               (T("猎鹰九号发射一次多少钱？", "What does a Falcon 9 launch cost?"), T("2026 年的公开报价是 7,400 万美元。批量订购和军方任务的价格不同。", "The list price in 2026 is $74 million. Bulk orders and military missions are priced differently.")),
               (T("一枚猎鹰助推器最多能飞几次？", "How many times can a Falcon booster fly?"), T(f"目前的纪录是 {L['top'][0][1]} 次，由 B{L['top'][0][0]} 创下。", f"The record is {L['top'][0][1]}, held by B{L['top'][0][0]}.")),
               (T(f"中国 {self.y} 年发射了多少次？", f"How many launches has China made in {self.y}?"), T(f"光是长征系列就有 {fam.get('Chang Zheng', 0)} 次，另外还有力箭、快舟、朱雀等商业火箭。", f"The Long March family alone has flown {fam.get('Chang Zheng', 0)} times, with commercial rockets such as Lijian, Kuaizhou and Zhuque on top."))]
        H += faq(qas, self.zh)
        H += foot(T(f"发射记录：<a href='https://planet4589.org/space/gcat/'>Jonathan McDowell 的 GCAT</a>（CC BY 4.0），截至 {self.day(L['day'], 1)}；待发射：Launch Library 2。发射失败也计入次数。", f"Launch log: <a href='https://planet4589.org/space/gcat/'>Jonathan McDowell’s GCAT</a> (CC BY 4.0) to {self.day(L['day'], 1)}; upcoming: Launch Library 2. Failed launches are counted."), [(BASE + "starship.html", T("星舰", "Starship")), (BASE + "starlink.html", T("星链", "Starlink"))], self.zh)
        return self.write(BASE + "launches.html", T(f"SpaceX 发射次数 {self.y}：占全球 {n / w * 100:.0f}%，最近发射和接下来的日程", f"SpaceX launches in {self.y}: {n / w * 100:.0f}% of the world’s total, and what flies next"),
                          T(f"{self.y} 年 SpaceX 入轨发射 {n} 次，全球 {w} 次。每季度发射用途、助推器重复使用次数、历年对比和待发射日程，每天更新。", f"SpaceX has made {n} of the world’s {w} orbital launches in {self.y}. Purpose by quarter, booster reuse, past years and the upcoming schedule, updated daily."), H, qas, ch, {"yr": A})

    # ------------------------------------------------------------ Starship
    def starship(self):
        T, F, C = self.T, self.F, self.C
        ch = {}
        B = {"catch": T("发射塔夹住", "Caught"), "sea": T("受控落海", "Landed at sea"), "lost": T("失去", "Lost")}
        cb, cs = sum(f["b"] == "catch" for f in F), sum(f["s"] == "catch" for f in F)
        l3 = next(i for i, f in enumerate(F) if f["v"] == "V3")
        run = 0
        for f in reversed(F):
            if "lost" in (f["b"], f["s"]):
                break
            run += 1
        H = head(T("星舰", "Starship"), T(f"人类造过的最大火箭，目标是两级都重复使用。{len(F)} 次试飞里，发射塔夹住过 <b>{cb} 次助推器、{cs} 次飞船</b>。最近连续 <b>{run} 次</b>两级都没有失去。", f"The largest rocket ever flown, meant to be reused whole. In {len(F)} test flights the tower has caught <b>{cb} boosters and {cs} ships</b>. The last <b>{run}</b> flights lost neither stage."), str(len(self.fy)), T(f"次飞行，{self.y} 年", f"flights in {self.y}"))
        rows = "".join(f'<tr><td class="l">{f["n"]}</td><td>{self.day(f["d"], 1)}</td><td>{f["v"]}</td><td><span class="ot o-{f["b"]}">{B[f["b"]]}</span></td><td><span class="ot o-{f["s"]}">{B[f["s"]]}</span></td><td class="w">{f["zh" if self.zh else "en"]}</td></tr>' for f in reversed(F))
        H += sec(T(f"{len(F)} 次试飞，从爆炸到两级都收回来", f"{len(F)} flights, from explosion to catching both stages"), "", f'<div class="tw"><table class="tb fl16"><thead><tr><th class="l">{T("第几次", "Flight")}</th><th>{T("日期", "Date")}</th><th>{T("型号", "Version")}</th><th>{T("助推器", "Booster")}</th><th>{T("飞船", "Ship")}</th><th class="w">{T("发生了什么", "What happened")}</th></tr></thead><tbody>{rows}</tbody></table></div>', "fl")
        done = lambda s: f'<em class="on">{T("做到了", "Done")}</em>' if s == 1 else f'<em>{T("还没有", "Not yet")}</em>'  # noqa: E731
        MK = [(1, T("进入轨道", "Reach orbit"), T("2026 年 9 月第 14 次试飞，之前都是亚轨道。", "Flight 14 in September 2026; all earlier flights stayed below orbit.")),
              (0, T("同一艘飞船再飞一次", "Fly the same ship again"), T("公司计划 2027 年初。助推器在 2025 年 5 月已经复用过。", "Planned for early 2027. A booster was first reused in May 2025.")),
              (1, T("送上能用的卫星", "Deliver working satellites"), T(f"已经送了三批 V3 星链，共 {26 + 26 + 24} 颗。", f"Three batches of V3 Starlinks so far, {26 + 26 + 24} in all.")),
              (0, T("两艘飞船在轨道上加注燃料", "Refuel ship to ship in orbit"), T("去月球和火星都要靠它。计划 2027 年初第一次尝试。", "The Moon and Mars both need it. First attempt planned for early 2027.")),
              (1, T("发射塔夹住两级", "Catch both stages"), T("2026 年 12 月 21 日，第 16 次试飞。", "Flight 16, on 21 December 2026.")),
              (0, T("每周飞一次", "Fly every week"), T(f"公司说 2027 年上半年做到。{self.y} 年一共飞了 {len(self.fy)} 次。", f"Promised for the first half of 2027. In {self.y} it flew {len(self.fy)} times."))]
        H += sec(T("难关过了一半", "Half of the hard steps are done"), "", '<div class="mk">' + "".join(f"<div><h3>{n}{done(s)}</h3><p>{t}</p></div>" for s, n, t in MK) + "</div>", None, True)
        # price of a kilogram
        H += (f'<section id="kg"><h2 data-s="kgc">{T("如果做到了，每公斤发射要多少钱", "What a kilogram would cost to launch")}</h2><p class="sub">{T("猎鹰九号按公开报价约 4,200 美元一公斤。星舰每次飞行花多少还没有公布，自己拖。", "Falcon 9 works out at about $4,200 a kilogram at its list price. Starship’s cost per flight has not been published, so set your own.")}</p>'
              f'<div class="res"><div><small>{T("星舰每公斤", "Starship, per kilogram")}</small><b class="n" id="kv"></b></div><p id="ks"></p></div><div class="kgs k2"><div class="kg c-a">'
              + "".join(f'<div class="kn"><label for="{i}">{lb}</label><span class="mo"><b class="n" id="{i}v"></b></span><input class="rg" type="range" id="{i}" min="{a}" max="{b}" step="{st}" value="{v}"></div>' for i, lb, a, b, st, v in (("kc", T("每次飞行的成本", "Cost of a flight"), 5, 200, 5, 100), ("kp", T("每次带多少", "Payload"), 20, 200, 5, 100)))
              + f'</div><div class="kb" id="kb"></div></div></section>')
        ch["kgc"] = dict(t="rows", r=[])
        V = [("Falcon 9", T("助推器回收", "booster recovered"), 17.5, "g"), (T("猎鹰重型", "Falcon Heavy"), T("不回收", "nothing recovered"), 63.8, "g"), ("Starship V1", T("2023—2024 年", "2023–24"), 15, "s"), ("Starship V2", T("2025 年", "2025"), 35, "s"), ("Starship V3", T("现在飞的型号", "flying now"), 100, "v"), ("Starship V4", T("计划", "planned"), 200, "a")]
        r = [(n, s, v / 200, T(f"{v:g} 吨", f"{v:g} t"), c) for n, s, v, c in V]
        ch["cap"] = dict(t="rows", r=[dict(n=a, s=b, v=c, t=d, c=e) for a, b, c, d, e in r], sub=T("一次能送到近地轨道的重量", "Payload to low Earth orbit in one flight"), o=dict(val=90, lab=190))
        H += sec(T("V3 一次能带的重量，是猎鹰九号的近六倍", "V3 lifts nearly six times as much as a Falcon 9"), T("到近地轨道、两级都回收时的设计值，实际飞行带得还没有这么多。", "Design figures for low orbit with both Starship stages recovered; flights so far have carried less."), bars(r), "cap", True)
        H += self.two((T("最近的消息", "Latest"), self.news(C["news"]["starship"])), (T("接下来", "Next"), self.news([dict(date="2027.01", zh="第 17 次试飞，第一次从佛罗里达肯尼迪 39A 发射", en="Flight 17, the first from pad 39A at Kennedy in Florida"), dict(date="2027", zh="年中 Artemis III，宇航员在近地轨道测试和登月舱对接", en="Artemis III in mid-year: astronauts test docking with the lander in low orbit"), dict(date="2028", zh="Artemis IV 计划用星舰登月，这是阿波罗之后第一次", en="Artemis IV plans to land on the Moon in a Starship, the first landing since Apollo")])), False)
        lf = F[-1]
        qas = [(T("星舰试飞了多少次？", "How many times has Starship flown?"), T(f"{len(F)} 次，最近一次是 {self.day(lf['d'], 1)}。{self.y} 年飞了 {len(self.fy)} 次。", f"{len(F)} times, most recently on {self.day(lf['d'], 1)}, with {len(self.fy)} flights in {self.y}.")),
               (T("星舰能带多少东西？", "How much can Starship carry?"), T("现在的 V3 设计是两级回收时 100 吨到近地轨道，计划中的 V4 约 200 吨。", "V3 is designed for 100 tonnes to low orbit with both stages recovered; the planned V4 for about 200.")),
               (T("星舰为什么对股价重要？", "Why does Starship matter for the shares?"), T("新一代星链和手机直连卫星都太大，只能靠它送。公司设想的太空数据中心也要它每年飞几千次。", "The new Starlink and phone satellites are too large for anything else, and the company’s plan for data centres in space needs thousands of flights a year."))]
        H += faq(qas, self.zh)
        H += foot(T(f"试飞记录整理自<a href='https://en.wikipedia.org/wiki/List_of_Starship_launches'>维基百科</a>和 SpaceX 公告，截至 {self.day(C['updated'], 1)}。", f"Flight record compiled from <a href='https://en.wikipedia.org/wiki/List_of_Starship_launches'>Wikipedia</a> and SpaceX announcements to {self.day(C['updated'], 1)}."), [(BASE + "launches.html", T("火箭发射", "Launches")), (BASE + "starlink.html", T("星链", "Starlink"))], self.zh)
        js = dict(fl=[[f["n"], self.day(f["d"], 1), f["b"], f["s"], f["v"]] for f in reversed(F)], ot=B)
        ch["fl"] = dict(t="rows", r=[])
        return self.write(BASE + "starship.html", T(f"星舰试飞记录：{len(F)} 次发射结果、回收情况和下一次时间", f"Starship flights: results of all {len(F)} launches, catches and what comes next"),
                          T(f"星舰已经试飞 {len(F)} 次，助推器被夹住 {cb} 次，飞船 {cs} 次。每次试飞的结果、还没过的难关、运力对比和每公斤成本计算。", f"All {len(F)} Starship test flights and how each stage came back, the hurdles left, payload against Falcon, and a cost-per-kilogram calculator."), H, qas, ch, None, js)

    # ------------------------------------------------------------ Starlink
    def starlink(self):
        T, o, s, S = self.T, self.ops, self.sub, self.star
        cn = self.seg["conn"]
        ch = {}
        mg = [a / b * 100 for a, b in zip(cn["op"], cn["rev"])]
        H = head(T("星链", "Starlink"), T(f"卫星上网是 SpaceX 最赚钱的一块。三季度收入 <b>{self.usd(cn['rev'][-1])}</b>，每收 100 美元，留下 <b>{mg[-1]:.0f} 美元</b>营业利润。", f"Satellite internet is the most profitable part of SpaceX. It took in <b>{self.usd(cn['rev'][-1])}</b> in the third quarter and kept <b>${mg[-1]:.0f}</b> of every $100 as operating profit."), T(f"{o['subs'][-1] * 100:,.0f} 万", f"{o['subs'][-1]}M"), T("家庭和个人用户，9 月底", "consumer subscribers, end of September"))
        X = ["2025-03-31", *self.sq]
        Y = [5.0, *o["subs"]]
        ch["subs"] = dict(t="line", f="k", x=X, s=[dict(n=T("用户", "Subscribers"), c="v", y=[v * 1e6 for v in Y], fill=1, base=0)], lo=0, hi=15e6, num=[T(f"{o['subs'][-1] * 100:,.0f} 万", f"{o['subs'][-1]}M"), "", self.day(self.sq[-1], 1)], sub=T("星链家庭和个人用户数", "Starlink consumer subscribers"))
        H += sec(T(f"用户一年多了 {(o['subs'][-1] - o['subs'][1]) * 100:,.0f} 万，三季度新增 160 万", f"{o['subs'][-1] - o['subs'][1]:.1f} million more users in a year, 1.6 million of them last quarter"), "", svg("subs", T("星链用户数", "Subscribers")), "subs", True)
        ch["arpu"] = dict(t="cols", l=[self.ql(d) for d in self.sq], s=[dict(n=T("每户每月", "per user a month"), c="s", y=o["arpu"])], f="d0", lab=30, lf="d0", num=[f"${o['arpu'][-1]}", T("每户每月", "a user a month"), self.ql(self.sq[-1], True)], sub=T("每个用户平均每月付多少，美元", "Average paid by each user a month"))
        ch["cr"] = dict(t="cols", l=[self.ql(d) for d in self.sq], s=[dict(n=T("家庭和个人", "Consumers"), c="v", y=s["consumer"]), dict(n=T("企业、航空、船和政府", "Business, aviation, ships and government"), c="a", y=s["ent"])], stack=1, f="m", num=[self.usd(cn["rev"][-1]), "", self.ql(self.sq[-1], True)], sub=T("每个季度的收入，美元；缺 2025 年四季度的拆分", "Revenue each quarter; the split for Q4 2025 was not published"))
        ge = (s["ent"][-1] / s["ent"][1] - 1) * 100
        H += (f'<section><div class="tw2"><div><h2 data-s="arpu">{T(f"用户越多，每户付得越少，三季度第一次回升", "More users, each paying less, until last quarter")}</h2>{svg("arpu", T("每户每月收入", "Revenue per user"))}</div>'
              f'<div><h2 data-s="cr">{T(f"企业和政府涨得更快，一年多了 {ge:.0f}%", f"Business and government grew faster, up {ge:.0f}% in a year")}</h2>{svg("cr", T("星链收入构成", "Starlink revenue"), True)}</div></div></section>')
        ch["mg"] = dict(t="cols", l=[self.ql(d) for d in self.q], s=[dict(n=T("营业利润率", "Operating margin"), c="v", y=[round(v, 1) for v in mg])], f="p", lab=34, lf="p", num=[f"{mg[-1]:.0f}%", "", self.ql(self.q[-1], True)], sub=T("星链业务的营业利润占收入的比例", "Operating profit as a share of Starlink revenue"))
        H += sec(T(f"利润率到了 {mg[-1]:.0f}%，是七个季度里最高的", f"The margin reached {mg[-1]:.0f}%, the best of the last seven quarters"), "", svg("mg", T("星链营业利润率", "Starlink margin")), "mg", True)
        r = [(T("一共发射", "Launched"), "", 1, f"{S['launched']:,}", "g"), (T("还在天上", "Still in orbit"), T(f"{S['down']:,} 颗已经坠入大气层烧毁", f"{S['down']:,} have burned up"), S["orbit"] / S["launched"], f"{S['orbit']:,}", "s"), (T("在工作轨道上", "In working orbits"), T("其余在爬升、备用或降轨", "the rest are climbing, spare or coming down"), S["ops"] / S["launched"], f"{S['ops']:,}", "v")]
        ch["sat"] = dict(t="rows", r=[dict(n=a, s=b, v=c, t=d, c=e) for a, b, c, d, e in r], sub=T("星链卫星数量", "Starlink satellites"), o=dict(val=80, lab=230))
        H += sec(T(f"天上有 {S['orbit'] / 1e4:.2f} 万颗星链", f"{S['orbit']:,} Starlinks are in orbit"), T(f"每 {S['orbit'] / o['subs'][-1] / 1e6 * 1e4:.0f} 颗服务一万个用户。卫星寿命约五年，要不停补发。", f"That is about {S['orbit'] / o['subs'][-1] / 1e6 * 1e4:.0f} satellites for every 10,000 users. Each lasts about five years, so replacements never stop."), bars(r), "sat")
        H += sec(T("后面靠什么长", "Where growth could come from"), "", '<div class="mk">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in (
            (T("手机直连", "Phones"), T("普通手机直接连卫星，每月 2,200 多万人用过，一个季度多了 37%。V2 卫星 2027 年开始发射，新服务要到 2028 年初。", "Ordinary phones linking straight to satellites: over 22 million people a month, up 37% in a quarter. V2 satellites go up from 2027, with the new service in early 2028.")),
            (T("V3 卫星", "V3 satellites"), T("每颗下行 1 Tbps，只能靠星舰送。三次飞行已经送上 76 颗。", "Each sends down 1 Tbps and only Starship can carry them. Three flights have taken up 76.")),
            (T("飞机、船和军方", "Planes, ships and the military"), T("签约飞机超过 3,800 架。军用版 Starshield 单独发射，最近几个月明显变多。", "More than 3,800 aircraft are signed up. The military version, Starshield, launches separately and far more often of late.")),
            (T("对手", "Rivals"), T("亚马逊 Leo 计划发射 3,276 颗，部分还是买猎鹰送上去的。它同意收购全球星，抢手机直连。", "Amazon’s Leo plans 3,276 satellites, some launched on Falcons, and has agreed to buy Globalstar to compete for phones.")))) + "</div>", None, True)
        qas = [(T("星链有多少用户？", "How many subscribers does Starlink have?"), T(f"2026 年 9 月底 {o['subs'][-1] * 100:,.0f} 万家庭和个人用户，一年前是 {o['subs'][1] * 100:,.0f} 万。", f"{o['subs'][-1]} million consumers at the end of September 2026, against {o['subs'][1]} million a year earlier.")),
               (T("星链赚钱吗？", "Is Starlink profitable?"), T(f"赚。2026 年三季度营业利润 {self.usd(cn['op'][-1])}，利润率 {mg[-1]:.0f}%。", f"Yes. Operating profit was {self.usd(cn['op'][-1])} in the third quarter of 2026, a {mg[-1]:.0f}% margin.")),
               (T("星链能单独买股票吗？", "Can I buy Starlink stock?"), T("不能，它是 SpaceX（SPCX）的一部分，没有单独上市。", "No. It is part of SpaceX (SPCX) and is not listed separately."))]
        H += faq(qas, self.zh)
        H += foot(T(f"用户和收入来自 SpaceX 财报；卫星数来自 <a href='https://planet4589.org/space/con/star/stats.html'>Jonathan McDowell</a>（CC BY 4.0），{self.day(S['got'], 1)}。", f"Users and revenue from SpaceX’s filings; satellite counts from <a href='https://planet4589.org/space/con/star/stats.html'>Jonathan McDowell</a> (CC BY 4.0), {self.day(S['got'], 1)}."), [(BASE + "launches.html", T("火箭发射", "Launches")), (BASE + "peers.html", T("太空概念股", "Space stocks"))], self.zh)
        return self.write(BASE + "starlink.html", T(f"星链用户数 {o['subs'][-1] * 100:,.0f} 万：收入、利润率和卫星数量", f"Starlink subscribers: {o['subs'][-1]} million, with revenue, margin and satellites in orbit"),
                          T(f"星链有 {o['subs'][-1] * 100:,.0f} 万用户，每户每月 {o['arpu'][-1]} 美元，三季度收入 {self.usd(cn['rev'][-1])}，天上有 {S['orbit']:,} 颗卫星。用户、单价、利润率和手机直连进展。", f"Starlink has {o['subs'][-1]} million subscribers paying ${o['arpu'][-1]} a month, {self.usd(cn['rev'][-1])} of quarterly revenue and {S['orbit']:,} satellites in orbit. Users, prices, margins and direct-to-phone plans."), H, qas, ch)

    # ------------------------------------------------------------ AI
    def ai(self):
        T, o, s, C, g = self.T, self.ops, self.sub, self.C, self.C["guide"]
        si = self.seg["si"]
        ch = {}
        H = head(T("AI 算力", "AI computing"), T(f"2026 年 2 月并入 xAI 后，SpaceX 成了出租 AI 算力的公司。三季度这块收入 <b>{self.usd(si['rev'][-1])}</b>，一年前只有 {self.usd(si['rev'][2])}。", f"Since absorbing xAI in February 2026, SpaceX has become a landlord of AI computing. The business took in <b>{self.usd(si['rev'][-1])}</b> in the third quarter, against {self.usd(si['rev'][2])} a year before."), f"{o['gw'][-1]} GW", T("在用算力，9 月底", "in use at the end of September"))
        ch["gw"] = dict(t="cols", l=[*[self.ql(d) for d in self.sq], T("26 年底", "End 26"), T("27 年底", "End 27")], s=[dict(n=T("在用算力", "Computing in use"), c="a", y=[*o["gw"], g["gw26"], g["gw27"]])], f="gw", lf="gw", lab=30, hot=len(self.sq), notes=["", "", "", "", "", T("公司预计", "company forecast"), T("公司目标：再加 10 GW", "company goal: 10 GW more")], num=[f"{o['gw'][-1]} GW", "", self.ql(self.sq[-1], True)], sub=T("在用算力；颜色浅的是公司的预计和目标", "Computing in use; paler bars are the company’s forecast and goal"))
        H += sec(T(f"马斯克说 2027 年底要到 {g['gw27']} GW，是现在的 {g['gw27'] / o['gw'][-1]:.0f} 倍", f"Musk wants {g['gw27']} GW by the end of 2027, {g['gw27'] / o['gw'][-1]:.0f} times as much as now"), ch["gw"]["sub"], svg("gw", T("在用算力", "Computing in use")), "gw", True)
        ch["rev"] = dict(t="cols", l=[self.ql(d) for d in self.sq], s=[dict(n=T("算力和 AI 服务", "Computing and AI services"), c="a", y=s["infra"]), dict(n=T("X 的广告", "Advertising on X"), c="g", y=s["ads"])], stack=1, f="m", num=[self.usd(si["rev"][-1]), "", self.ql(self.sq[-1], True)], sub=T("每个季度的收入，美元；缺 2025 年四季度的拆分", "Revenue each quarter; the split for Q4 2025 was not published"))
        ch["cx"] = dict(t="cols", l=[self.ql(d) for d in self.q], s=[dict(n=T("收入", "Revenue"), c="a", y=si["rev"]), dict(n=T("资本开支", "Investment"), c="v", y=si["capex"])], f="m", num=[self.usd(sum(si["capex"][-3:])), "", T("今年前三季度投入", "invested in nine months")], sub=T("AI 业务每季度的收入和资本开支，美元", "AI revenue and investment each quarter"))
        mul, per1 = s["infra"][-1] / s["infra"][-2], si["capex"][-1] / si["rev"][-1]
        H += (f'<section><div class="tw2"><div><h2 data-s="rev">{T(f"算力收入一个季度变成 {mul:.1f} 倍", f"Computing revenue grew {mul:.1f}-fold in a quarter")}</h2>{svg("rev", T("AI 业务收入", "AI revenue"), True)}</div>'
              f'<div><h2 data-s="cx">{T(f"每收 1 美元，投进去 {per1:.1f} 美元", f"${per1:.1f} invested for each $1 of revenue")}</h2>{svg("cx", T("AI 收入和投入", "AI revenue and investment"), True)}</div></div></section>')
        # what the goal implies
        rest = (self.tot["rev"][-1] - s["infra"][-1]) * 4                # Starlink, rockets and ads at last quarter's pace
        yr = self.pergw * g["gw27"] + rest
        lo, hi = ((v * 1e3 - rest) / self.pergw for v in g["arr27"])
        r = [(T("全公司三季度折成一年", "Whole company, last quarter over a year"), T(f"平均 {(o['gw'][-1] + o['gw'][-2]) / 2:.2f} GW 在用", f"with {(o['gw'][-1] + o['gw'][-2]) / 2:.2f} GW on average"), self.tot["rev"][-1] * 4 / 5e5, self.usd(self.tot["rev"][-1] * 4), "a"), (T(f"{g['gw27']} GW，同样的单价", f"{g['gw27']} GW at the same rate"), T("加上星链和火箭现在的收入", "plus Starlink and rockets as they are"), yr / 5e5, self.usd(yr), "s"), (T("马斯克的收入目标下限", "Musk’s revenue goal, low end"), T(f"要 {lo:.0f} GW 才够；上限 1 万亿要 {hi:.0f} GW", f"needs {lo:.0f} GW; the $1 trillion high end needs {hi:.0f}"), 1, self.usd(5e5), "v")]
        ch["arr"] = dict(t="rows", r=[dict(n=a, s=b, v=c, t=d, c=e) for a, b, c, d, e in r], sub=T(f"按三季度每 GW 每年约 {self.usd(self.pergw)} 收入推算", f"At last quarter’s {self.usd(self.pergw)} a year for each GW"), o=dict(val=150, lab=230))
        H += sec(T("算力目标和收入目标，对不上", "The computing goal and the revenue goal do not match"), T(f"三季度每 GW 一年能带来约 <b>{self.usd(self.pergw)}</b>收入（含 Cursor）。就算 {g['gw27']} GW 全部建成、单价不变，再加上星链和火箭，全公司一年约 {self.usd(yr)}，是马斯克 2027 年底目标下限的 {yr / 5e3:.0f}%。他说的是年化 5,000 亿到 1 万亿美元。", f"Last quarter each GW earned about <b>{self.usd(self.pergw)}</b> a year, Cursor included. With all {g['gw27']} GW built at the same rate, plus Starlink and rockets, the whole company would take in about {self.usd(yr)} a year, or {yr / 5e3:.0f}% of the low end of Musk’s goal: $500 billion to $1 trillion a year by the end of 2027."), bars(r), "arr", True)
        cu = C["cust"]
        q3 = self.tot["rev"][-1]
        H += sec(T("两个客户，付了一半的钱", "Two customers pay half of the bill"), T("公司没有公布名字。下面是三季度全公司收入的来源。", "The filing does not name them. Shares of the whole company’s third-quarter revenue."), bars([(T("客户 B，买算力", "Customer B, computing"), T(f"三季度约 {self.usd(cu['b'] / 100 * q3)}", f"about {self.usd(cu['b'] / 100 * q3)} in the quarter"), cu["b"] / 50, f"{cu['b']}%", "a"), (T("客户 A，各块业务都买", "Customer A, all businesses"), T(f"三季度约 {self.usd(cu['a'] / 100 * q3)}", f"about {self.usd(cu['a'] / 100 * q3)} in the quarter"), cu["a"] / 50, f"{cu['a']}%", "s"), (T("其他所有客户", "Everyone else"), "", (100 - cu["a"] - cu["b"]) / 50, f"{100 - cu['a'] - cu['b']:.1f}%", "g")]), "who")
        ch["who"] = dict(t="rows", r=[dict(n=a, s="", v=v / 50, t=f"{v:.1f}%", c=c) for a, v, c in ((T("客户 B（算力）", "Customer B (computing)"), cu["b"], "a"), (T("客户 A", "Customer A"), cu["a"], "s"), (T("其他所有客户", "Everyone else"), 100 - cu["a"] - cu["b"], "g"))], sub=T("占 SpaceX 三季度收入的比例", "Share of SpaceX’s third-quarter revenue"), o=dict(val=80, lab=200))
        H += sec(T("已知的合同", "The contracts we know of"), "", '<div class="mk">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in (
            ("Anthropic", T("2026 年 5 月租下 Colossus 1 的全部算力：300 多兆瓦、22 万多块英伟达 GPU。据维基百科整理的招股资料，每月付 12.5 亿美元。", "Took all of Colossus 1 in May 2026: over 300 MW and 220,000 Nvidia GPUs. Wikipedia’s summary of the offering documents puts the price at $1.25 billion a month.")),
            (T("谷歌", "Google"), T("2026 年 6 月签约，约 11 万块 GPU，到 2029 年。同一来源说每月 9.2 亿美元。两份合同都可以提前 90 天通知终止。", "Signed in June 2026 for about 110,000 GPUs until 2029, at $920 million a month by the same source. Either deal can be ended with 90 days’ notice.")),
            ("Cursor", T(f"2026 年 8 月收购的编程工具，三季度带来 6.08 亿美元收入，也带来 12 亿美元的股权激励费用。", "The coding tool bought in August 2026 added $608 million of revenue last quarter, and $1.2 billion of stock compensation.")),
            (T("Apollo 租赁", "Apollo lease"), T("12 月签约，用别人的钱买最多 513 亿美元的 GPU，每批租约五年，利率约 8.3%。", "Signed in December: up to $51.3 billion of GPUs bought with someone else’s money and leased for about five years, at roughly 8.3%.")))) + "</div>", None, True)
        st = [x for x in self.E["sites"] if x["o"] == "SpaceXAI"]
        if st:
            mx = max(max(x["q"]) for x in st)
            r = [(esc(x["n"]), T("用的人：", "Used by ") + esc(x["u"].replace(", ", "、" if self.zh else ", ")), x["now"] / mx, f"{x['now']:,} MW", "a") for x in sorted(st, key=lambda x: -x["now"])]
            ch["site"] = dict(t="rows", r=[dict(n=a, s=b, v=c, t=d, c="a") for a, b, c, d, _ in r], sub=T("用电能力，Epoch AI 按卫星图估计", "Power capacity, estimated by Epoch AI from satellite images"), o=dict(val=100, lab=230))
            c2 = next((x for x in st if x["n"] == "Colossus 2"), None)
            H += sec(T("机房大多在孟菲斯", "Most of it is in Memphis"), T(f"Epoch AI 按卫星图和许可文件估计。Colossus 2 是它最大的一座，还会扩到约 {max(c2['q']):,} 兆瓦。" if c2 else "Epoch AI 按卫星图和许可文件估计。", f"Estimates by Epoch AI from satellite images and permits. Colossus 2 is the largest and is due to reach about {max(c2['q']):,} MW." if c2 else "Estimates by Epoch AI."), bars(r), "site")
        H += sec(T("最近的消息", "Latest"), "", self.news(C["news"]["ai"]), None, True)
        qas = [(T("SpaceX 为什么做 AI？", "Why is SpaceX in AI?"), T("2026 年 2 月它合并了马斯克的 xAI，连同 Grok、X 平台和孟菲斯的 Colossus 数据中心。现在除了自己训练模型，还把算力租给别的 AI 公司。", "It merged with Elon Musk’s xAI in February 2026, taking in Grok, the X platform and the Colossus data centres in Memphis. It trains its own models and rents computing to other AI companies.")),
               (T("AI 业务赚钱吗？", "Does the AI business make money?"), T(f"2026 年三季度第一次有营业利润，{self.usd(si['op'][-1])}。前三季度合计还亏 {self.usd(-sum(si['op'][-3:]))}。", f"It made its first operating profit, {self.usd(si['op'][-1])}, in the third quarter of 2026, and is still {self.usd(-sum(si['op'][-3:]))} down for the nine months.")),
               (T("太空数据中心什么时候有？", "When will there be data centres in space?"), T("没有时间表。招股书说每年 100 GW 的在轨算力需要每年把约 100 万吨送上轨道，要几千次星舰发射。10 月的财报会上没有谈到。", "There is no date. The prospectus says 100 GW a year in orbit would take about a million tonnes and thousands of Starship launches a year, and the October results call did not mention it."))]
        H += faq(qas, self.zh)
        H += foot(T(f"收入、客户和算力来自 SpaceX 财报；目标来自 10 月 20 日财报会；数据中心来自 <a href='https://epoch.ai/data/data-centers'>Epoch AI</a>（CC BY）。", "Revenue, customers and capacity from SpaceX’s filings; goals from the 20 October results call; data centres from <a href='https://epoch.ai/data/data-centers'>Epoch AI</a> (CC BY)."), [("/industry/power/datacenters.html", T("AI 数据中心地图", "Map of AI data centres")), (BASE + "valuation.html", T("估值拆解", "Valuation"))], self.zh)
        return self.write(BASE + "ai.html", T("SpaceX 的 AI 算力：Colossus、Anthropic 合同和 13 GW 目标", "SpaceX AI computing: Colossus, the Anthropic deal and the 13 GW goal"),
                          T(f"SpaceX 三季度 AI 收入 {self.usd(si['rev'][-1])}，在用算力 {o['gw'][-1]} GW。收入、投入、主要客户、Colossus 数据中心，以及 2027 年目标要多少算力才够。", f"SpaceX took in {self.usd(si['rev'][-1])} from AI last quarter with {o['gw'][-1]} GW in use. Revenue, investment, main customers, the Colossus sites, and what the 2027 goals would require."), H, qas, ch)

    # ------------------------------------------------------------ results
    def earnings(self):
        T, t, C, P, B, g = self.T, self.tot, self.C, self.P, self.bal, self.C["guide"]
        ch = {}
        nm = dict(space=T("火箭和飞船", "Space"), conn=T("星链", "Starlink"), si=T("AI 和 X", "AI and X"))
        H = head(T("财报", "Results"), T(f"{self.ql(self.q[-1], True)}收入 <b>{self.usd(t['rev'][-1])}</b>，比一年前多 <b>{(t['rev'][-1] / t['rev'][2] - 1) * 100:.0f}%</b>；净利润 <b>{self.usd(t['ni'][-1])}</b>。同一季度资本开支 {self.usd(t['capex'][-1])}，比收入还多。", f"Revenue of <b>{self.usd(t['rev'][-1])}</b> in {self.ql(self.q[-1], True)}, up <b>{(t['rev'][-1] / t['rev'][2] - 1) * 100:.0f}%</b> in a year, and a profit of <b>{self.usd(t['ni'][-1])}</b>. Investment of {self.usd(t['capex'][-1])} was larger than revenue."), self.day(P["earn"]) if P["earn"] else "—", T("下次财报，雅虎估计", "next results, by Yahoo’s estimate"))
        A = {k: self.segchart(k, nm) for k in ("rev", "op", "eb", "capex")}
        ch["seg"] = dict(A["op"])
        si, cn, sp = self.seg["si"], self.seg["conn"], self.seg["space"]
        H += sec(T(f"前六个季度，AI 亏掉 {self.usd(-sum(si['op'][:6]))}，比星链赚的 {self.usd(sum(cn['op'][:6]))}还多", f"Over six quarters AI lost {self.usd(-sum(si['op'][:6]))}, more than the {self.usd(sum(cn['op'][:6]))} Starlink earned"), A["op"]["sub"], ctl("seg", [("op", T("营业利润", "Operating profit")), ("rev", T("收入", "Revenue")), ("eb", "EBITDA"), ("capex", T("资本开支", "Investment"))]).replace("cts", "cts lo") + svg("seg", T("各业务", "By business"), True), "seg", True)
        ch["ni"] = dict(t="cols", l=[self.ql(d) for d in self.q], s=[dict(n=T("净利润", "Net profit"), c="v", y=t["ni"])], neg=1, f="m", lf="m", lab=48, num=[self.usd(t["ni"][-1]), "", self.ql(self.q[-1], True)], sub=T("每个季度的净利润，美元", "Net profit each quarter"))
        l4 = sum(t["ni"][-4:])
        H += sec(T("连亏六个季度后转正", "The first profit after six losing quarters"), T(f"最近四个季度合计仍然亏 {self.usd(-l4)}。标普 500 要求四个季度合计盈利，所以这一项还没过。" if l4 < 0 else f"最近四个季度合计盈利 {self.usd(l4)}。", f"The last four quarters together still show a loss of {self.usd(-l4)}. The S&P 500 asks for a profit over four quarters, so that test is not yet met." if l4 < 0 else f"The last four quarters together show a profit of {self.usd(l4)}."), svg("ni", T("净利润", "Net profit")), "ni")
        y = C["year"]
        ch["cf"] = dict(t="cols", l=[*[str(v) for v in y["y"]], T("26 年前九个月", "9M 2026")], s=[dict(n=T("经营现金流", "Cash from operations"), c="s", y=[*y["ocf"], B["ocf9"]]), dict(n=T("资本开支", "Investment"), c="a", y=[*y["capex"], sum(t["capex"][-3:])])], f="m", num=[self.usd(B["ocf9"] - B["cx9"]), "", T("前九个月的自由现金流", "free cash flow, nine months")], sub=T("经营赚来的现金和资本开支，美元", "Cash earned and money invested"))
        H += sec(T(f"九个月投了 {self.usd(sum(t['capex'][-3:]))}，经营只赚来 {self.usd(B['ocf9'])}", f"{self.usd(sum(t['capex'][-3:]))} invested in nine months, {self.usd(B['ocf9'])} earned"), T("差额来自上市融到的钱和发债。", "The gap was filled by the share sale and by bonds."), svg("cf", T("现金流", "Cash flow"), True), "cf", True)
        rate = (B["cx9"] - B["ocf9"]) / 9
        H += sec(T("家底", "What it has"), "", tiles([(T("现金和短期投资", "Cash and securities"), self.m(B["cash"] + B["sec"]), T(f"按前九个月的速度够用 {(B['cash'] + B['sec']) / rate:.0f} 个月，四季度计划花得更快", f"{(B['cash'] + B['sec']) / rate:.0f} months at the nine-month pace; the fourth quarter is set to cost more"), ""), (T("债务和租赁", "Debt and leases"), self.m(B["debt"]), T("6 月发了 250 亿美元债券，平均利率 5.86%", "$25bn of bonds in June at 5.86% on average"), ""), (T("已签未收的订单", "Orders signed"), self.m(B["rpo"]), T(f"{B['rpo1']}% 在一年内确认", f"{B['rpo1']}% due within a year"), ""), (T("比特币", "Bitcoin"), f"{B['btc']:,}{T(' 枚', '')}", T(f"9 月底值 {self.usd(B['btcv'])}", f"worth {self.usd(B['btcv'])} in September"), "")]))
        e = P.get("est") or {}
        if len(e) == 4:
            fy = self.q[-1][:4]
            new = fy == "2026" and (P["earn"] or "") < "2027-04"               # Yahoo moves its periods on after each report
            nq = [T("2026 年四季度", "Q4 2026"), T("2027 年一季度", "Q1 2027"), T("2026 全年", "Full-year 2026"), T("2027 全年", "Full-year 2027")] if new else [T("本季度", "This quarter"), T("下季度", "Next quarter"), T("今年", "This year"), T("明年", "Next year")]
            rw = [[n, self.m(e[k][0]), f"{self.m(e[k][1])} – {self.m(e[k][2])}", str(e[k][3])] for n, k in zip(nq, ("0q", "+1q", "0y", "+1y"))]
            H += sec(T(f"分析师预计{nq[3]}收入 {self.usd(e['+1y'][0])}，是{nq[2]}的 {e['+1y'][0] / e['0y'][0]:.1f} 倍", f"Analysts expect {self.usd(e['+1y'][0])} of revenue {'in 2027' if new else 'next year'}, {e['+1y'][0] / e['0y'][0]:.1f} times {'2026' if new else 'this year'}"), T(f"最低和最高差 {e['+1y'][2] / e['+1y'][1]:.0f} 倍，说明没人看得准。公司自己给的是四季度资本开支 {g['q4capex'][0] * 10}—{g['q4capex'][1] * 10} 亿美元，2027 年一季度收入 {g['q1rev'][0] * 10}—{g['q1rev'][1] * 10} 亿美元。", f"The highest forecast is {e['+1y'][2] / e['+1y'][1]:.0f} times the lowest, so nobody can see far. The company’s own guidance is ${g['q4capex'][0]}–{g['q4capex'][1]} billion of investment in the fourth quarter and ${g['q1rev'][0]}–{g['q1rev'][1]} billion of revenue in the first quarter of 2027."),
                     table([T("收入", "Revenue"), T("平均", "Average"), T("最低到最高", "Low to high"), T("分析师人数", "Analysts")], rw), None, True)
        hd = [T("季度", "Quarter"), T("收入", "Revenue"), T("营业利润", "Operating"), T("净利润", "Net"), "EBITDA", T("资本开支", "Investment")]
        H += sec(T("每个季度的数字", "Quarter by quarter"), "", table(hd, [[self.ql(d, True), self.m(t["rev"][i]), *[f'<span class="{te.cls(t[k][i])}">{self.m(t[k][i])}</span>' for k in ("op", "ni", "eb")], self.m(t["capex"][i])] for i, d in reversed(list(enumerate(self.q)))]))
        qas = [(T("SpaceX 下次财报是什么时候？", "When does SpaceX report next?"), T(f"雅虎财经估计是 {self.day(P['earn'], 1)}，公司还没有确认。" if P["earn"] else "日期还没有公布。", f"Yahoo Finance estimates {self.day(P['earn'], 1)}; the company has not confirmed a date." if P["earn"] else "No date has been set.")),
               (T("SpaceX 一年收入多少？", "What is SpaceX’s annual revenue?"), T(f"2025 年 {self.usd(y['rev'][-1])}；2026 年前九个月 {self.usd(sum(t['rev'][-3:]))}。", f"{self.usd(y['rev'][-1])} in 2025, and {self.usd(sum(t['rev'][-3:]))} in the first nine months of 2026.")),
               (T("SpaceX 有多少现金？", "How much cash does SpaceX have?"), T(f"2026 年 9 月底现金和短期投资 {self.usd(B['cash'] + B['sec'])}，债务和租赁 {self.usd(B['debt'])}。", f"{self.usd(B['cash'] + B['sec'])} of cash and securities at the end of September 2026, with {self.usd(B['debt'])} of debt and leases."))]
        H += faq(qas, self.zh)
        H += foot(T(f"财务数据来自 <a href='{SRC}'>SpaceX 提交给美国证监会的文件</a>，截至 {self.ql(self.q[-1], True)}；2025 年一季度和四季度由全年和九个月数字推算；分析师预期来自雅虎财经。", f"Accounts from <a href='{SRC}'>SpaceX’s SEC filings</a> to {self.ql(self.q[-1], True)}; the first and fourth quarters of 2025 are worked out from annual and nine-month totals; forecasts from Yahoo Finance."), [(BASE + "valuation.html", T("估值拆解", "Valuation")), ("/stock/SPCX.html", T("SPCX 个股页", "SPCX stock page"))], self.zh)
        return self.write(BASE + "earnings.html", T(f"SpaceX 财报：{self.ql(self.q[-1], True)}收入 {self.usd(t['rev'][-1])}，下次财报时间", f"SpaceX earnings: {self.ql(self.q[-1], True)} revenue of {self.usd(t['rev'][-1])}, and the next report date"),
                          T(f"SpaceX {self.ql(self.q[-1], True)}收入 {self.usd(t['rev'][-1])}，净利润 {self.usd(t['ni'][-1])}，资本开支 {self.usd(t['capex'][-1])}。三块业务每季度的收入、利润、投资和分析师预期。", f"SpaceX took in {self.usd(t['rev'][-1])} in {self.ql(self.q[-1], True)}, earned {self.usd(t['ni'][-1])} and invested {self.usd(t['capex'][-1])}. Revenue, profit and investment of each business by quarter, with analysts’ forecasts."), H, qas, ch, {"seg": A})

    # ------------------------------------------------------------ valuation
    def valuation(self):
        T, C, P, g = self.T, self.C, self.P, self.C["guide"]
        ch = {}
        share = self.now / self.cap * 100
        H = head(T("估值拆解", "What the price assumes"), T(f"SpaceX 市值 <b>{self.usd(self.cap)}</b>。现有业务按 25 倍利润算，加上净现金，只撑得起其中的 <b>{share:.0f}%</b>。剩下的要靠还没发生的事。每个假设都可以改。", f"SpaceX is worth <b>{self.usd(self.cap)}</b>. At 25 times profit, the business of today plus net cash supports <b>{share:.0f}%</b> of that. The rest rests on things that have not happened yet. Every assumption is yours to change."), f"{100 - share:.0f}%", T("市值来自对未来的预期", "of the price is expectation"))
        t = self.today
        goal = dict(space=[20, 15, 25], star=[40, 60, 40, 25], ent=[30, 40, 25], ai=[g["gw27"], t["ai"][1], 25, 25], ads=[4, 20, 25], yr=2, r=10)
        def K(k, i, label, unit, lo, hi, st, pre="", lg=0):
            return (f'<div class="kn"><label for="{k}{i}">{label}</label><span class="mo">{f"<i class=cy>{pre}</i>" if pre else ""}<input id="{k}{i}n" inputmode="decimal" size="6" aria-label="{label}">{f"<i>{unit}</i>" if unit else ""}</span>'
                    f'<input class="rg" type="range" id="{k}{i}" min="0" max="1000" data-k="{k}" data-i="{i}" data-lo="{lo}" data-hi="{hi}" data-st="{st}" data-lg="{lg}"></div>')
        mg, pe, bn, d = T("税后利润率", "Net margin"), T("市盈率", "Times profit"), T("十亿美元", "B"), T("", "$")
        M = lambda k, i: [K(k, i, mg, "%", 0, 60, .1), K(k, i + 1, pe, T("倍", "x"), 1, 100, 1)]  # noqa: E731
        G = [("space", "s", T("火箭和飞船", "Rockets"), [K("space", 0, T("年收入", "Revenue a year"), bn, 0, 200, .1, d, 1), *M("space", 1)]),
             ("star", "v", T("星链家庭用户", "Starlink homes"), [K("star", 0, T("用户", "Subscribers"), T("百万", "M"), 0, 300, .1, "", 1), K("star", 1, T("每户每月", "Each, a month"), T("美元", ""), 0, 200, 1, d), *M("star", 2)]),
             ("ent", "p", T("星链企业和政府", "Starlink business"), [K("ent", 0, T("年收入", "Revenue a year"), bn, 0, 300, .1, d, 1), *M("ent", 1)]),
             ("ai", "a", T("AI 算力", "AI computing"), [K("ai", 0, T("在用算力", "In use"), "GW", 0, 100, .05, "", 1), K("ai", 1, T("每 GW 每年收入", "Revenue per GW a year"), bn, 0, 80, .1, d), *M("ai", 2)]),
             ("ads", "g", T("X 的广告", "Ads on X"), [K("ads", 0, T("年收入", "Revenue a year"), bn, 0, 50, .1, d, 1), *M("ads", 1)])]
        H += (f'<section class="tp" id="cal"><div class="cts"><div class="sg" id="pre"><button type="button" class="on" data-v="today">{T("今天的规模", "Today")}</button><button type="button" data-v="goal">{T("13 GW 算力都建成", "If 13 GW is built")}</button></div></div>'
              f'<h2 data-s="val">{T("把你的假设拖进去", "Put in your own assumptions")}</h2><div class="res"><div><small>{T("按这些假设，合计值", "On these assumptions it adds up to")}</small><b class="n" id="vt"></b></div><p id="vs"></p></div>'
              f'<div class="stk"><div id="vb"></div><i id="vm"></i><span id="vl"></span></div><div class="lg" id="vlg"></div>'
              '<div class="kgs">' + "".join(f'<fieldset class="kg c-{c}"><legend>{n}<b class="n" id="v-{k}"></b></legend>{"".join(x)}</fieldset>' for k, c, n, x in G)
              + f'<fieldset class="kg c-t"><legend>{T("什么时候做到", "When it happens")}<b class="n" id="v-yr"></b></legend>{K("yr", 0, T("几年后达到", "Years from now"), T("年", ""), 0, 20, 1)}{K("r", 0, T("每年折价", "Discount a year"), "%", 0, 25, .5)}<p class="nt">{T(f"越晚做到，今天值得越少。另加净现金 {self.usd(self.net)}。", f"The later it comes, the less it is worth now. Net cash of {self.usd(self.net)} is added.")}</p></fieldset></div>'
              f'<p class="nt">{T("“今天的规模”是三季度乘以四，利润率用各业务的营业利润率扣 21% 税，25 倍只是起点。火箭业务三季度略亏，所以利润率是零。“13 GW 都建成”里，算力来自马斯克的目标，单价按现在算；用户数、利润率和其他收入没有公开依据，是占位的假设。", "“Today” is the third quarter times four, with each business’s operating margin less 21% tax; 25 times is only a starting point. Rockets ran a small loss, hence a margin of zero. In “If 13 GW is built” the capacity is Musk’s goal and the rate is today’s; subscribers, margins and other revenue are placeholders with no published basis.")}</p></section>')
        H += sec(T("只靠 AI 算力，要多少才撑得起现在的市值", "How much computing would fill the gap alone"), "", '<p class="ask" id="ask"></p><div class="nw n3" id="ask3"></div>', None, True)
        e = P.get("est") or {}
        an = self.tot["rev"][-1] * 4
        ny, fpe = P["eps"][0], P["y"][-1] / P["eps"][1]
        r = [(T("三季度收入乘以四", "Third quarter times four"), self.usd(an), self.cap / an, "v")]
        if len(e) == 4:
            r += [(T(f"{ny - 1} 年预计收入", f"Expected revenue, {ny - 1}"), self.usd(e["0y"][0]), self.cap / e["0y"][0], "g"), (T(f"{ny} 年预计收入", f"Expected revenue, {ny}"), self.usd(e["+1y"][0]), self.cap / e["+1y"][0], "a")]
        mx = max(x[2] for x in r)
        rw = [(a, b, v / mx, T(f"{v:.0f} 倍", f"{v:.0f}x"), c) for a, b, v, c in r]
        ch["ps"] = dict(t="rows", r=[dict(n=a, s=b, v=v, t=x, c=c) for a, b, v, x, c in rw], sub=T("市值除以收入", "Market value over revenue"), o=dict(val=90, lab=230))
        H += sec(T(f"按三季度的速度，市值是年收入的 {self.cap / an:.0f} 倍", f"The value is {self.cap / an:.0f} times revenue at the third quarter’s pace"), T(f"分析师平均预计 {P['eps'][0]} 年每股赚 {P['eps'][1]:.2f} 美元，按这个算市盈率约 {fpe:.0f} 倍。各家分歧很大，最低 {P['eps'][2]:.2f}、最高 {P['eps'][3]:.2f} 美元。", f"Analysts expect ${P['eps'][1]:.2f} a share in {P['eps'][0]} on average, a multiple of about {fpe:.0f}. They are far apart: from ${P['eps'][2]:.2f} to ${P['eps'][3]:.2f}."), bars(rw), "ps")
        lo, me, hi, n = P["tgt"]
        if me:
            H += sec(T(f"{n} 位分析师的目标价，最高是最低的 {hi / lo:.0f} 倍", f"{n} analysts, and the highest target is {hi / lo:.0f} times the lowest"), T("差得这么远，是因为大家对算力和星舰的假设不一样。平均值不代表更准。这里只转述，不是我们的建议。", "They differ so much because they assume different things about computing and Starship. The average is no more reliable. We only report these figures and do not endorse them."), tiles([(T("最低", "Lowest"), f"${lo:,.0f}", T(f"比现价 {pct((lo / self.pr - 1) * 100, 0)}", f"{pct((lo / self.pr - 1) * 100, 0)} from now"), ""), (T("平均", "Average"), f"${me:,.0f}", T(f"比现价 {pct((me / self.pr - 1) * 100, 0)}", f"{pct((me / self.pr - 1) * 100, 0)} from now"), ""), (T("最高", "Highest"), f"${hi:,.0f}", T(f"比现价 {pct((hi / self.pr - 1) * 100, 0)}", f"{pct((hi / self.pr - 1) * 100, 0)} from now"), "")]).replace('class="nw"', 'class="nw n3"'), None, True)
        qas = [(T("SpaceX 市值多少？", "What is SpaceX worth?"), T(f"{self.usd(self.cap)}，按 {self.day(P['day'], 1)} 收盘价 {self.pr:,.2f} 美元和 {self.sh / 1e8:.1f} 亿股（A 类加 B 类）算。", f"{self.usd(self.cap)}, at the {self.day(P['day'], 1)} close of ${self.pr:,.2f} and {self.sh / 1e9:.2f} billion Class A and B shares.")),
               (T("SpaceX 的市盈率是多少？", "What is SpaceX’s P/E ratio?"), T(f"过去四个季度合计亏损，算不出市盈率。按分析师对 {P['eps'][0]} 年每股盈利的平均预测，大约 {fpe:.0f} 倍。", f"The last four quarters add up to a loss, so there is none on past profit. On average forecasts for {P['eps'][0]} it is about {fpe:.0f}.")),
               (T("这个计算器给目标价吗？", "Does this calculator give a price target?"), T("不给。它只把你的假设换成数字，方便看清楚现在的股价要求什么。", "No. It turns your assumptions into numbers, so you can see what the present price requires."))]
        H += faq(qas, self.zh)
        H += foot(T(f"股价、股数和分析师预期来自雅虎财经，截至 {self.day(P['day'], 1)}；收入和利润来自 SpaceX 财报。", f"Price, share count and forecasts from Yahoo Finance to {self.day(P['day'], 1)}; revenue and profit from SpaceX’s filings."), [(BASE + "ai.html", T("AI 算力", "AI computing")), ("/industry/tesla/valuation.html", T("特斯拉估值拆解", "Tesla valuation"))], self.zh)
        ch["val"] = dict(t="rows", r=[])
        js = dict(v=dict(today=t, goal=goal, cash=round(self.net / 1e3, 1), cap=round(self.cap / 1e3, 1), sh=round(self.sh / 1e9, 3), n={k: n for k, _c, n, _x in G}, c={k: c for k, c, _n, _x in G}, k=dict(space=1, star=.012, ent=1, ai=1, ads=1), now=self.ops["gw"][-1]))
        return self.write(BASE + "valuation.html", T("SpaceX 估值计算器：市值里有多少靠星链、AI 算力和星舰", "SpaceX valuation calculator: how much rests on Starlink, AI and Starship"),
                          T(f"SpaceX 市值 {self.usd(self.cap)}，现有业务只撑得起约 {share:.0f}%。拖动用户数、算力、利润率和市盈率，看要做到多少才撑得起现在的股价。", f"SpaceX is worth {self.usd(self.cap)}, of which today’s business supports about {share:.0f}%. Set subscribers, computing, margins and multiples, and see what the price requires."), H, qas, ch, None, js)

    # ------------------------------------------------------------ unlocks and Musk
    def unlock(self):
        T, C, P = self.T, self.C, self.P
        ch = {}
        tot = self.sh / 1e6
        nx = next(u for u in self.un if not self.past(u))
        mk = next(u for u in self.un if u.get("k") == "musk")
        H = head(T("解禁和马斯克", "Unlocks and Musk"), T(f"上市时锁定的股票在分批放开。能卖的已经到总股数的 <b>{self.free / tot * 100:.0f}%</b>，还剩 {self.shr(self.left)}股，其中 <b>{self.shr(mk['n'])}股是马斯克的</b>，2027 年 6 月 12 日到期。", f"Shares locked at the listing are being released in stages. About <b>{self.free / tot * 100:.0f}%</b> of the company can now be sold. Another {self.shr(self.left)} are still locked, <b>{self.shr(mk['n'])} of them Elon Musk’s</b>, until 12 June 2027."), self.shr(nx["n"]).strip(), T(f"股，下一批，{self.day(nx['d'])}", f"shares next, {self.day(nx['d'])}"))
        rw, chg, day = "", [], P["x"]
        U = {}
        for u in self.un:
            U.setdefault(u["d"], []).append(u)
        big = max(u["n"] for u in self.un)
        for d, us in U.items():
            for u in us:
                p, c5 = None, None
                if self.past(u) and u.get("k") != "ipo":
                    b = max(i for i, x in enumerate(day) if x < d)
                    p = P["y"][b]
                    if b + 5 < len(day):
                        c5 = (P["y"][b + 5] / p - 1) * 100
                        chg.append(c5)
                st = T("已经放开", "Free") if self.past(u) else T("还锁着", "Locked")
                rw += (f'<tr class="{"" if self.past(u) else "lk"}"><td class="l">{self.day(d, 1)}{T("（估计）", " (est.)") if u.get("est") else ""}<small>{u["zh" if self.zh else "en"]}</small></td><td>{self.shr(u["n"])}</td><td>{u["n"] / tot * 100:.1f}%</td><td>{f"${p:,.2f}" if p else "—"}</td><td>{self.col(c5, 1) if c5 is not None else "—"}</td><td>{st}</td></tr>')
        up = sum(v > 0 for v in chg)
        avg = sorted(chg)[len(chg) // 2]
        ch["un"] = dict(t="cols", l=[(f"{d[2:4]}/{int(d[5:7])}" + (f"/{int(d[8:])}" if len(d) == 10 else "")) for d in U if d != C["ipo"]["day"]], s=[dict(n=T("普通股东和员工", "Holders and staff"), c="v", y=[sum(u["n"] for u in us if u.get("k") != "musk") * (1e6) for d, us in U.items() if d != C["ipo"]["day"]]), dict(n=T("马斯克", "Elon Musk"), c="a", y=[sum(u["n"] for u in us if u.get("k") == "musk") * 1e6 for d, us in U.items() if d != C["ipo"]["day"]])], stack=1, f="sh", hot=sum(d <= self.asof for d in U if d != C["ipo"]["day"] and len(d) == 10), num=[self.shr(self.left), T("股还锁着", "still locked"), self.day(self.asof, 1)], sub=T("每次最多能放开的股数；颜色浅的还没到期", "The most that each date can release; paler bars are still to come"))
        H += sec(T("最大的一批，是马斯克自己的", "The biggest batch is Musk’s own"), ch["un"]["sub"], svg("un", T("解禁股数", "Shares unlocked"), True), "un", True)
        H += sec(T(f"已经过了 {len(chg)} 次，之后五个交易日 {up} 次上涨，中位数 {pct(avg, 1)}", f"{len(chg)} dates have passed; five trading days later the shares were higher {up} times, with a median change of {pct(avg, 1)}"), T("次数太少，还说明不了规律。每次放开的是上限，持有人不一定卖。", "Too few to show a pattern. Each figure is the most that could be sold; holders need not sell."),
                 f'<div class="tw"><table class="tb stt"><thead><tr><th class="l">{T("日期", "Date")}</th><th>{T("股数", "Shares")}</th><th>{T("占总股数", "Of all shares")}</th><th>{T("前一天收盘", "Close before")}</th><th>{T("之后五个交易日", "Next five days")}</th><th>{T("状态", "Status")}</th></tr></thead><tbody>{rw}</tbody></table></div>')
        H += sec(T("马斯克有约 82% 的投票权", "Musk holds about 82% of the votes"), T("他手里的 B 类股每股 10 票。没有他点头，别的股东做不了决定。", "His Class B shares carry ten votes each, so no decision passes without him."), '<div class="mk">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in (
            (T("火星奖励：10 亿股", "The Mars award: 1 billion shares"), T("2026 年 1 月授予，分 15 份。要市值从 5,000 亿到 7.5 万亿美元逐级达标，还要在火星建成至少 100 万人的永久殖民地。没达标前他已经可以投票。", "Granted in January 2026 in 15 parts. It needs market values from $500 billion to $7.5 trillion and a permanent colony of at least a million people on Mars. He can vote the shares already.")),
            (T("太空算力奖励：3.02 亿股", "The orbit award: 302 million shares"), T("2026 年 3 月授予，条件是在地球以外建成每年 100 太瓦的数据中心算力。", "Granted in March 2026, tied to data centres beyond Earth delivering 100 terawatts of computing a year.")),
            (T("锁得最久", "Locked the longest"), T("其他人可以分批解禁，他要等满 366 天，中间不能提前。", "Others are released in stages. He must wait 366 days, with no early release.")),
            (T("和特斯拉", "And Tesla"), T("2026 年 12 月 7 日，两家公司结束了合并讨论。", "On 7 December 2026 the two companies ended talks on combining.")))) + "</div>", None, True)
        l4 = sum(self.tot["ni"][-4:])
        H += sec(T("指数基金什么时候会买", "When index funds buy"), "", '<div class="mk">' + "".join(f"<div><h3>{a}{b}</h3><p>{c}</p></div>" for a, b, c in (
            (T("罗素 1000", "Russell 1000"), f'<em class="on">{T("已纳入", "In")}</em>', T("2026 年 6 月 18 日，上市第一周。", "Since 18 June 2026, a week after listing.")),
            (T("纳斯达克 100", "Nasdaq-100"), f'<em class="on">{T("已纳入", "In")}</em>', T("2026 年 7 月 7 日。纳斯达克改了规则，大公司上市 15 个交易日就能进，买 QQQ 的人已经间接持有。", "Since 7 July 2026, after Nasdaq let large newcomers in after 15 trading days. Holders of QQQ already own some.")),
            (T("标普 500", "S&P 500"), f'<em>{T("还没有", "Not yet")}</em>', T(f"要上市满一年，最早 2027 年 6 月；还要最近四个季度合计盈利，现在是{'亏' if l4 < 0 else '赚'} {self.usd(abs(l4))}。达标后也由委员会决定。", f"It needs a year of trading, so June 2027 at the earliest, and a profit over the last four quarters, which now show a {'loss' if l4 < 0 else 'profit'} of {self.usd(abs(l4))}. Even then a committee decides.")),
            (T("空头", "Short sellers"), "", T(f"卖空的股票占流通股的 {P['short']}%。", f"Shares sold short are {P['short']}% of the float.")))) + "</div>")
        qas = [(T("SpaceX 下一次解禁是什么时候？", "When is SpaceX’s next lock-up expiry?"), T(f"{self.day(nx['d'], 1)}，最多 {self.shr(nx['n'])}股，在四季报公布后的第二个交易日。" if nx.get("est") else f"{self.day(nx['d'], 1)}，最多 {self.shr(nx['n'])}股。", f"{self.day(nx['d'], 1)}: up to {self.shr(nx['n'])} shares" + (", on the second trading day after the next results." if nx.get("est") else "."))),
               (T("马斯克什么时候可以卖 SpaceX 股票？", "When can Elon Musk sell SpaceX shares?"), T("2027 年 6 月 12 日，上市后第 366 天，最多约 64 亿股，包括 3.5 亿股期权。可以卖不等于会卖。", "From 12 June 2027, the 366th day after listing: up to 6.4 billion shares, including 350 million options. Being able to sell does not mean he will.")),
               (T("SpaceX 一共多少股？", "How many SpaceX shares are there?"), T(f"约 {self.sh / 1e8:.1f} 亿股，其中 A 类 {C['ipo']['class_a'] / 100:.1f} 亿、B 类 {C['ipo']['class_b'] / 100:.1f} 亿（2026 年 10 月 15 日）。", f"About {self.sh / 1e9:.2f} billion: {C['ipo']['class_a'] / 1e3:.2f} billion Class A and {C['ipo']['class_b'] / 1e3:.2f} billion Class B on 15 October 2026."))]
        H += faq(qas, self.zh)
        H += foot(T("解禁安排来自 <a href='https://www.sec.gov/Archives/edgar/data/1181412/000162828026042639/spaceexplorationtechnologi.htm'>SpaceX 招股书</a>“可供未来出售的股份”一节，股数为上限；8 月有一批因股价没达标没有放开，并入后面。股价来自雅虎财经。", "Schedule from the section on shares eligible for future sale in the <a href='https://www.sec.gov/Archives/edgar/data/1181412/000162828026042639/spaceexplorationtechnologi.htm'>SpaceX prospectus</a>; share counts are upper limits. One release in August depended on the price, was not triggered, and moved to later dates. Prices from Yahoo Finance."), [("/industry/tesla/musk-pay.html", T("马斯克在特斯拉的薪酬", "Musk’s pay at Tesla")), ("/stock/SPCX.html", T("SPCX 个股页", "SPCX stock page"))], self.zh)
        return self.write(BASE + "unlock.html", T(f"SpaceX 解禁时间表：下一次 {self.day(nx['d'], 1)}，马斯克 2027 年 6 月", f"SpaceX lock-up schedule: next in {self.day(nx['d'], 1)}, Elon Musk in June 2027"),
                          T(f"SpaceX（SPCX）每次解禁的日期、股数和之后的股价变化。下一次最多 {self.shr(nx['n'])}股；马斯克约 64 亿股 2027 年 6 月 12 日到期。附纳斯达克 100 和标普 500 纳入时间。", f"Every SpaceX (SPCX) lock-up date, the shares released and how the price moved after. Next: up to {self.shr(nx['n'])} shares; Elon Musk’s 6.4 billion come free on 12 June 2027. With Nasdaq-100 and S&P 500 inclusion."), H, qas, ch)

    # ------------------------------------------------------------ other space stocks
    def peers(self):
        T, C, P = self.T, self.C, self.P
        ch = {}
        R = P["stocks"]["rows"]
        L = [k for g in C["stocks"] for k in (r[0] for r in g["rows"]) if k in R]
        dn = [k for k in L if (R[k]["ytd"] or 0) < 0]
        nm = {r[0]: r[1 if self.zh else 2] for g in C["stocks"] for r in g["rows"]}
        top = max(L, key=lambda k: R[k]["ytd"] if R[k]["ytd"] is not None else -1e9)
        small = [k for k in L if k not in ("GOOGL", "AMZN")]
        s = sum(R[k]["cap"] or 0 for k in small)
        H = head(T("太空概念股", "Space stocks"), T(f"{len(L)} 只有关的股票，今年 <b>{len(dn)} 只下跌</b>。涨得最多的是{nm[top]}，{pct(R[top]['ytd'], 0)}。除去谷歌和亚马逊，其余 {len(small)} 只市值加起来，是 SpaceX 的 <b>{s * 1e3 / self.cap * 100:.0f}%</b>。", f"Of {len(L)} related stocks, <b>{len(dn)} are down</b> this year. The best is {nm[top]}, {pct(R[top]['ytd'], 0)}. Leaving out Alphabet and Amazon, the other {len(small)} together are worth <b>{s * 1e3 / self.cap * 100:.0f}%</b> of SpaceX."), f"{self.cap / 1e3 / s:.1f}", T(f"倍：SpaceX 市值比这 {len(small)} 家之和", f"times those {len(small)} companies combined"))
        H += self.stocktable(C["stocks"], R, "stk", T("谁持有它，谁和它抢生意", "Who owns it, and who competes with it"), None, False, ch)
        H += sec(T("几件容易搞错的事", "Easy to get wrong"), "", '<div class="mk">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in (
            ("EchoStar", T("它卖频谱给 SpaceX，约定用现金和约 2.6 亿股 SpaceX 股票付款，股票要到 2027 年 11 月最后交割才收到。代码 2026 年 6 月从 SATS 改成 ECHO，现在的 SATS 是另一家公司。", "It sold spectrum to SpaceX for cash and about 262 million SpaceX shares, which arrive only at the final closing in November 2027. Its ticker changed from SATS to ECHO in June 2026; SATS is now another company.")),
            (T("全球星", "Globalstar"), T("亚马逊同意以每股 90 美元收购，预计 2027 年完成。现在的股价主要反映这笔交易能不能成。", "Amazon has agreed to pay $90 a share and expects to close in 2027. The price now mostly reflects the odds of that.")),
            (T("Destiny Tech100", "Destiny Tech100"), T("SpaceX 上市前，很多人买它来间接持有。现在 SPCX 可以直接买，它的股价也可能和净值差很多。", "Many bought it to own SpaceX before the listing. SPCX can now be bought directly, and the fund’s price can stray far from its net assets.")),
            (T("谷歌", "Alphabet"), T("2015 年投资 SpaceX，6 月底持股值 941 亿美元，但只占谷歌自己市值的一小部分，买谷歌不等于买 SpaceX。", "An investor since 2015. Its stake was worth $94.1 billion in June, a small part of Alphabet’s own value, so buying Alphabet is not buying SpaceX.")))) + "</div>", None, True)
        qas = [(T("哪些股票和 SpaceX 有关？", "Which stocks are linked to SpaceX?"), T("谷歌是早期股东，EchoStar 将收到 SpaceX 股票，T-Mobile 是星链手机直连的伙伴；Rocket Lab、Firefly、AST SpaceMobile 和亚马逊是对手。", "Alphabet is an early shareholder, EchoStar is due shares, and T-Mobile is Starlink’s phone partner. Rocket Lab, Firefly, AST SpaceMobile and Amazon compete with it.")),
               (T("哪些 ETF 持有 SpaceX？", "Which ETFs hold SpaceX?"), T("跟踪纳斯达克 100 的基金都有，比如 QQQ，它在 2026 年 7 月 7 日纳入。标普 500 基金还没有。", "Funds that track the Nasdaq-100, such as QQQ, since 7 July 2026. S&P 500 funds do not hold it yet."))]
        H += faq(qas, self.zh)
        H += foot(T(f"行情来自雅虎财经，截至 {self.day(P['stocks']['day'], 1)}。名单由我们挑选，不是推荐。", f"Quotes from Yahoo Finance to {self.day(P['stocks']['day'], 1)}. The list is our selection, not a recommendation."), [(BASE + "unlock.html", T("解禁和指数", "Unlocks and indexes")), ("/us/leaders/", T("美股板块龙头", "US sector leaders"))], self.zh)
        return self.write(BASE + "peers.html", T("太空概念股：SpaceX、Rocket Lab、AST SpaceMobile、EchoStar 今年涨跌", "Space stocks: SpaceX, Rocket Lab, AST SpaceMobile and EchoStar this year"),
                          T(f"{len(L)} 只太空和卫星股的股价、今年涨跌和市值，每天更新。谁持有 SpaceX，谁和它抢火箭、卫星上网的生意。", f"Prices, performance and value of {len(L)} space and satellite stocks, updated daily: who owns SpaceX, and who competes with it in rockets and satellite internet."), H, qas, ch)

    def all(self, cr):
        return [self.overview(cr), self.launches(), self.starship(), self.starlink(), self.ai(), self.earnings(), self.valuation(), self.unlock(), self.peers()]


def main():
    te.g.OUT = ROOT
    load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))  # noqa: E731
    D, C, E = load("data", "spacex.json"), load("content", "spacex.json"), load("data", "power.json")["epoch"]
    cr = load("assets", "industry", "credits.json")["starship"]
    for lang in ("en", "zh"):
        print("wrote", *Sx(lang, D, C, E).all(cr))


if __name__ == "__main__":
    main()
