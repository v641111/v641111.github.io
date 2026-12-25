"""The memory-chip page, /industry/memory/ and /zh/industry/memory/ (called by gen_industry.main).

Every sentence that states a number or a direction is worked out from the data,
because the page is rebuilt every trading day. Sections: the ZX index; who
peaked first (every product as a share of its own high); contract against spot;
month-by-month changes; dollars per GB; who holds the market and what they earn;
the three kinds of chip; news and what comes next.
Look: assets/zx/memory.css and memory.js. G is the gen_industry module.
"""
import datetime

import zx_ui

esc = zx_ui.esc
DOMAIN = "https://zxcapitalgroup.com"
CO = {"samsung": ("三星", "Samsung"), "skhynix": ("SK 海力士", "SK hynix"), "micron": ("美光", "Micron"), "kioxia": ("铠侠", "Kioxia"), "sandisk": ("闪迪", "Sandisk"),
      "cxmt": ("长鑫", "CXMT"), "ymtc": ("长江存储", "YMTC"), "nanya": ("南亚科", "Nanya")}
KIND = {"spot": ("现货", "Spot"), "contract": ("合约", "Contract"), "earnings": ("财报", "Results"), "hbm": ("HBM", "HBM"), "forecast": ("预测", "Forecast")}
# contract and spot price of the same part: tab, contract id, spot id
PAIRS = [("DDR5 16Gb", "ddr5_16g_contract", "ddr5_16g_spot"), ("DDR4 8Gb", "ddr4_8g_contract", "ddr4_8g_spot"),
         ("DDR4 16Gb", "ddr4_16g_contract", "ddr4_16g_spot"), ("NAND 64Gb MLC", "nand_64_contract", "mlc_64g_spot")]
SPOT = [("DDR5 16Gb (2Gx8) 4800/5600", "DDR5 16Gb"), ("DDR4 16Gb (2Gx8) 3200", "DDR4 16Gb"), ("DDR4 8Gb (1Gx8) 3200", "DDR4 8Gb"), ("DDR4 8Gb (1Gx8) eTT", "DDR4 8Gb eTT")]
MEMBER = ["ddr5_16g_spot", "ddr5_16g_contract", "ddr5_8gb_sodimm_contract", "ddr4_16g_spot", "ddr4_16g_contract", "ddr4_8g_spot", "ddr4_8g_contract", "gddr6_8g_spot",
          "wafer_512_spot", "wafer_256_spot", "mlc_64g_spot", "nand_128_contract", "nand_64_contract"]


def cls(v):
    return "" if v is None or abs(v) < .05 else "up" if v > 0 else "dn"


def pct(v, d=1):
    if v is None:
        return "—"
    v = round(v, d) + 0.0
    return f'{"+" if v > 0 else "−" if v < 0 else ""}{abs(v):.{d}f}%'


def usd(v):
    return f"${v:,.2f}"


class Page:
    def __init__(self, G, lang, M, C, H, HI, HJ, S):
        self.G, self.lang, self.zh, self.M, self.C, self.H, self.S = G, lang, lang == "zh", M, C, H, S or {}
        self.p = "/zh" if self.zh else ""
        self.HJ, self.ms = HJ or {}, M["months"]
        self.P, self.X = G.zx_index(M, {"items": HI})
        self.n_index = len(self.P)
        d5 = M.get("ddr5_contract") or {}
        v = [d5.get(m) for m in self.ms]
        if any(x is not None for x in v):
            li = max(i for i, x in enumerate(v) if x is not None)
            self.P["ddr5_16g_contract"] = dict(group="DRAM", kind="contract", zh="DDR5 16Gb 合约", en="DDR5 16Gb contract", unit_zh="美元/颗", unit_en="$ per chip",
                                               values=v, last=(self.ms[li], v[li]), now=None, asof=self.ms[li])
        self.ids = [k for k in MEMBER if k in self.P]
        self.today = datetime.date.today().isoformat()

    def T(self, a, b):
        return a if self.zh else b

    def share(self, key, label):
        return zx_ui.share_button(self.lang, key, label)

    def mon(self, m, year=True):
        if self.zh:
            return f"{m[:4]}年{int(m[5:7])}月" if year else f"{int(m[5:7])}月"
        d = datetime.date(int(m[:4]), int(m[5:7]), 1)
        return f"{d:%B %Y}" if year else f"{d:%B}"

    def day(self, d):
        return self.G.md(d, self.zh)

    def name(self, k):
        return self.P[k]["zh" if self.zh else "en"]

    def cur(self, k):
        x = self.P[k]
        return x["now"][1] if x["now"] else x["last"][1]

    def series(self, k):
        """Monthly values with short gaps filled, plus the month-to-date print when there is one."""
        x = self.P[k]
        return self.G.filled(x["values"]) + ([x["now"][1]] if x["now"] else [None])

    # ------------------------------------------------------------ first screen
    def hero(self):
        T, X, ms = self.T, self.X, self.ms
        A, now = X["all"], X.get("all_now")
        cur, ref = (now, A[-1]) if now else (A[-1], A[-2])
        d1 = (cur / ref - 1) * 100
        full = A + ([now] if now else [])
        when = (T(f"较 {self.mon(ms[-1], False)}底 · 截至 {self.day(X['now_date'])}", f"since the end of {self.mon(ms[-1], False)} · to {self.day(X['now_date'])}") if now
                else T(f"较上月 · {self.mon(ms[-1])}", f"on the month · {self.mon(ms[-1])}"))
        spot = [k for k in self.ids if self.P[k]["kind"] == "spot" and self.P[k]["group"] == "DRAM"]
        mv = [(self.P[k]["now"][1] / self.P[k]["last"][1] - 1) * 100 if self.P[k]["now"] else self.G.mom(self.P[k]["values"], ms.index(self.P[k]["last"][0])) or 0 for k in spot]
        s_dir = (sum(v < 0 for v in mv) - sum(v > 0 for v in mv)) if mv else 0
        c_mom = [self.G.mom(self.P[k]["values"], self.ms.index(self.P[k]["last"][0])) for k in ("ddr5_16g_contract", "ddr4_8g_contract") if k in self.P]
        c_mom = [v for v in c_mom if v is not None]
        c_dir = sum((v > 0) - (v < 0) for v in c_mom)
        sw, cw = T("现货在跌", "Spot is falling") if s_dir > 0 else T("现货在涨", "Spot is rising") if s_dir < 0 else T("现货走平", "Spot is flat"), \
            T("合约还在涨", "contracts are still rising") if c_dir > 0 else T("合约也在跌" if s_dir > 0 else "合约在跌", "contracts are falling" + (" too" if s_dir > 0 else "")) if c_dir < 0 else T("合约有涨有跌", "contracts are mixed") if any(c_mom) else T("合约走平", "contracts are flat")
        join = T("，", ", while " if (s_dir > 0) == (c_dir > 0) and s_dir and c_dir else " and ")
        line = self.line = f"{sw}{join}{cw}"
        self.m3 = (cur / full[-4] - 1) * 100
        yr = (A[-1] / A[-13] - 1) * 100 if len(A) > 12 else None
        chips = [(T("3 个月", "3 months"), pct((cur / full[-4] - 1) * 100), cls(cur / full[-4] - 1 and (cur / full[-4] - 1) * 100)),
                 (T("1 年", "1 year"), pct((cur / full[-13] - 1) * 100, 0), cls((cur / full[-13] - 1) * 100)) if yr is not None else None,
                 (T("两年前的", "Two years ago"), T(f"{cur / A[0]:.1f} 倍", f"{cur / A[0]:.1f}×"), ""),
                 (T("距高点", "From the high"), pct((cur / max(full) - 1) * 100), cls((cur / max(full) - 1) * 100))]
        segs = (f'<div class="ctl"><div class="sg" id="ixr"><button type="button" class="on" data-v="0">{T("两年", "2 years")}</button><button type="button" data-v="12">{T("一年", "1 year")}</button></div>'
                f'<div class="sg" id="ixs"><button type="button" class="on" data-v="log">{T("看涨幅", "By growth")}</button><button type="button" data-v="lin">{T("看点位", "By level")}</button></div>{self.share("ix", T("价格指数走势", "price index"))}</div>')
        return (f'<header class="mh"><div class="bc"><a href="{self.p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{self.p}/industry/">{T("行业研究", "Industry research")}</a> <span>/</span> <span>{T("存储芯片", "Memory chips")}</span></div>'
                f'<div class="mt"><div><h1>{T("存储芯片", "Memory chips")}</h1><p class="vd">{line}</p></div>'
                f'<div class="ix"><p>{T("珍兴存储价格指数", "ZX Memory Price Index")}</p><div><b class="n">{cur:,.0f}</b><span class="n {cls(d1)}">{pct(d1)}</span></div><small>{when}</small></div></div><p class="an">{self.answer(s_dir, c_dir, cur, full)}</p>'
                f'<dl class="st">' + "".join(f'<div><dt>{a}</dt><dd class="n {c}">{b}</dd></div>' for a, b, c in filter(None, chips)) + f"</dl>{segs}"
                f'<svg id="ix" role="img" aria-label="{T("珍兴存储价格指数走势", "ZX Memory Price Index over time")}"></svg>'
                f'<p class="nt">{T(f"{self.mon(ms[0])}为 100，{self.n_index} 个品种等权，每月按各自涨跌幅的几何平均滚动。", f"{self.mon(ms[0])} is 100. {self.n_index} products, equally weighted, chained monthly on the geometric mean of their price changes.")}</p></header>')

    def answer(self, s_dir, c_dir, cur, full):
        """The state of the market in whole sentences, dated, so a reader or an AI assistant can quote it as it stands."""
        T = self.T

        def date(d, year=True):
            x = datetime.date.fromisoformat(d)
            return T((f"{x.year}年" if year else "") + f"{x.month}月{x.day}日", f"{x:%B} {x.day}" + (f", {x.year}" if year else ""))

        up = lambda v, a, b: a if v > 0 else b  # noqa: E731
        Q = {q["n"]: q for q in self.pairs()}
        out = [T(f"截至 {date(self.M['spot_now']['date'])}，内存（DRAM）现货价{'在跌' if s_dir > 0 else '在涨' if s_dir < 0 else '走平'}，合约价{'在涨' if c_dir > 0 else '在跌' if c_dir < 0 else '没有明显方向'}。",
                 f"As of {date(self.M['spot_now']['date'])}, DRAM spot prices are {'falling' if s_dir > 0 else 'rising' if s_dir < 0 else 'flat'} and contract prices {'are rising' if c_dir > 0 else 'are falling' if c_dir < 0 else 'show no clear direction'}.")]
        a = Q["DDR5 16Gb"]
        g = (a["sl"][1] / a["cl"][1] - 1) * 100
        s = T(f"DDR5 16Gb 颗粒现货 {usd(a['sl'][1])}，比 {self.mon(a['cl'][0], False)}合约价 {usd(a['cl'][1])} {up(g, '高', '低')} {abs(g):.1f}%",
              f"A 16Gb DDR5 chip costs {usd(a['sl'][1])} on the spot market, {abs(g):.1f}% {up(g, 'above', 'below')} the {self.mon(a['cl'][0], False)} contract price of {usd(a['cl'][1])}")
        b = Q.get("DDR4 8Gb")
        if b:
            s += T(f"；DDR4 8Gb 现货 {usd(b['sl'][1])}，{self.mon(b['cl'][0], False)}合约价 {usd(b['cl'][1])}", f"; an 8Gb DDR4 chip is {usd(b['sl'][1])} spot, against {usd(b['cl'][1])} on contract in {self.mon(b['cl'][0], False)}")
        out.append(s + T("。", "."))
        R = {x["k"]: x for x in self.peaks()}
        w = R.get("wafer_512_spot")
        if w:
            v = usd(self.cur("wafer_512_spot"))
            wd = date(self.M["spot_now"]["wafer_date"], False)
            out.append(T(f"闪存（NAND）512Gb TLC 晶圆现货 {v}（{wd}），", f"In NAND flash, the 512Gb TLC wafer trades at {v} ({wd}), ")
                       + (T("在高点附近。", "at or near its high.") if w["high"] else T(f"比 {self.mon(self.ms[w['i']])}的高点低 {abs(w['dd']):.0f}%。", f"{abs(w['dd']):.0f}% below its {self.mon(self.ms[w['i']])} peak.")))
        y = (cur / full[-13] - 1) * 100 if len(full) > 13 else None
        if y is not None:
            m, word = self.m3, T("，但", ", but ") if (self.m3 > 0) != (y > 0) else T("，", " and ")
            out.append(T(f"珍兴存储价格指数近三个月{up(m, '涨', '跌')} {abs(m):.1f}%{word}比一年前{up(y, '高', '低')} {abs(y):.0f}%。",
                         f"The ZX Memory Price Index is {up(m, 'up', 'down')} {abs(m):.1f}% over three months{word}{up(y, 'up', 'down')} {abs(y):.0f}% on the year."))
        k, mu = R.get("stocks"), (self.S.get("stocks") or {}).get("MU")
        if k and mu:
            out.append(T(f"存储股在 {self.mon(self.ms[k['i']], False)}见顶，平均比一年高点低 {abs(k['dd']):.0f}%，其中美光低 {abs(mu['dd']):.0f}%。",
                         f"Memory stocks peaked in {self.mon(self.ms[k['i']], False)} and average {abs(k['dd']):.0f}% below their one-year highs; Micron is {abs(mu['dd']):.0f}% below."))
        return T("", " ").join(out)

    # ------------------------------------------------------------ who peaked first
    def peaks(self):
        """One row per product and one for the stocks: path as % of its own high, where the high was, how far below now."""
        n = len(self.ms) + 1
        rows = []
        for k in self.ids:
            v = self.series(k)
            top = max(x for x in v if x is not None)
            i = v.index(top)
            cur = self.cur(k)
            at_high = cur >= top * .98  # a percent or two is noise, not a turn
            rows.append(dict(k=k, n=self.name(k), at=i, v=[None if x is None else round(x / top * 100, 1) for x in v], i=n if at_high else i, dd=(cur / top - 1) * 100, high=at_high, top=top))
        st = self.S.get("stocks") or {}
        if len(st) >= 4:
            acc = {}
            for x in st.values():
                end = datetime.date.fromisoformat(x["asof"])
                w = x["spark"]
                hi = x["hi"]
                last = {}
                for j, val in enumerate(w):
                    last[(end - datetime.timedelta(days=7 * (len(w) - 1 - j))).isoformat()[:7]] = val / hi * 100
                hm = x["hi_date"][:7]
                last[hm] = 100.0
                last["now"] = x["px"] / hi * 100
                for m, val in last.items():
                    acc.setdefault(m, []).append(val)
            keys = self.ms + ["now"]
            v = [round(sum(acc[m]) / len(acc[m]), 1) if len(acc.get(m, [])) >= len(st) - 1 else None for m in keys]
            his = sorted(x["hi_date"][:7] for x in st.values())
            hm = max(set(his), key=his.count)
            if hm in self.ms:
                rows.append(dict(k="stocks", n=self.T(f"{len(st)} 只存储股平均", f"{len(st)} memory stocks, average"), v=v, at=self.ms.index(hm), i=self.ms.index(hm), dd=sum(x["dd"] for x in st.values()) / len(st), high=False, top=None))
        rows.sort(key=lambda r: (r["i"], r["dd"]))
        return rows

    def ridge(self):
        T = self.T
        R = self.peaks()
        self.R = R
        down = [r for r in R if not r["high"]]
        prod = [r for r in down if r["k"] != "stocks"]
        up = [r for r in R if r["high"]]
        s = ""
        if down:
            f = down[0]
            s = T(f"按见顶先后排。最早的是 {f['n']}，{self.mon(self.ms[f['i']])}见顶，现在比高点低 {abs(f['dd']):.0f}%。" if f["i"] < len(self.ms) else "",
                  f"In order of when each peaked. First was {f['n']}, in {self.mon(self.ms[f['i']])}, now {abs(f['dd']):.0f}% lower. " if f["i"] < len(self.ms) else "")
            k = next((r for r in down if r["k"] == "stocks"), None)
            if k and k is not f:
                later = sum(1 for r in R if r["at"] > k["i"])
                s += T(f"存储股在 {self.mon(self.ms[k['i']], False)}见顶，之后还有 {later} 个品种的价格继续往上走。", f"Memory stocks peaked in {self.mon(self.ms[k['i']], False)}, while {later} product prices went on rising. ")
        if up:
            s += T(f"还在高点附近的是 {'、'.join(r['n'] for r in up)}。", "At or within 2% of their highs: " + ", ".join(r["n"] for r in up) + ".")
        tot = len(R) - (1 if any(r["k"] == "stocks" for r in R) else 0)
        h = (T(f"{tot} 个品种，{len(prod)} 个已经见顶回落", f"{len(prod)} of {tot} products are off their highs") if prod else T(f"{tot} 个品种都在高点附近", f"All {tot} products are at or near their highs"))
        return (f'<section class="light rd" id="peak"><div class="hd"><div><h2>{h}</h2><p class="sub">{s}</p></div>'
                f'<div class="ctl"><div class="lgd"><span><i class="a"></i>{T("涨到高点之前", "On the way up")}</span><span><i class="b"></i>{T("见顶之后", "After the peak")}</span></div>{self.share("rg", T("谁先见顶", "who peaked first"))}</div></div>'
                f'<svg id="rg" role="img" aria-label="{T("各品种价格占自身最高价的百分比", "Each price as a share of its own high")}"></svg></section>')

    # ------------------------------------------------------------ contract against spot
    def pairs(self):
        out = []
        for nm, c, s in PAIRS:
            if c not in self.P or s not in self.P:
                continue
            C_, S_ = self.P[c], self.P[s]
            cv, sv = self.G.filled(C_["values"]), list(S_["values"])
            if len([1 for a, b in zip(cv, sv) if a and b]) < 6:
                continue
            out.append(dict(n=nm, c=[None if x is None else round(x, 2) for x in cv], raw=[x is not None for x in C_["values"]], s=[None if x is None else round(x, 2) for x in sv],
                            now=[S_["now"][0], round(S_["now"][1], 2)] if S_["now"] else None, cl=[C_["last"][0], C_["last"][1]], sl=[S_["asof"], self.cur(s)]))
        return out

    def versus(self):
        T = self.T
        Q = self.pairs()
        self.Q = Q
        a = Q[0]
        gap = (a["sl"][1] / a["cl"][1] - 1) * 100
        hist = [(a["s"][i] / a["c"][i] - 1) * 100 for i in range(len(self.ms)) if a["c"][i] and a["s"][i]]
        best = max(range(len(self.ms)), key=lambda i: (a["s"][i] / a["c"][i]) if a["c"][i] and a["s"][i] else 0)
        bg = (a["s"][best] / a["c"][best] - 1) * 100
        cm = self.mon(a["cl"][0], False)
        if gap < 0:
            h = T(f"{a['n'].split()[0]} 现货已经跌破合约价", f"{a['n'].split()[0]} spot has fallen below contract")
            s = T(f"{a['n']} 现货 {usd(a['sl'][1])}，{cm}合约价 {usd(a['cl'][1])}，便宜 {abs(gap):.1f}%。", f"{a['n']} spot is {usd(a['sl'][1])} against a {cm} contract price of {usd(a['cl'][1])}, {abs(gap):.1f}% cheaper. ")
            if all(v > 0 for v in hist):
                s += T(f"至少是 {self.mon(self.ms[next(i for i in range(len(self.ms)) if a['c'][i] and a['s'][i])])}以来头一次，", f"That has not happened since at least {self.mon(self.ms[next(i for i in range(len(self.ms)) if a['c'][i] and a['s'][i])])}; ")
                s += T(f"{self.mon(self.ms[best])}时现货还贵 {bg:.0f}%。", f"in {self.mon(self.ms[best])} spot cost {bg:.0f}% more. ")
        else:
            h = T(f"{a['n'].split()[0]} 现货比合约价高 {gap:.0f}%", f"{a['n'].split()[0]} spot is {gap:.0f}% above contract")
            s = T(f"{a['n']} 现货 {usd(a['sl'][1])}，{cm}合约价 {usd(a['cl'][1])}。溢价最高是 {self.mon(self.ms[best])}的 {bg:.0f}%。", f"{a['n']} spot is {usd(a['sl'][1])}, the {cm} contract price {usd(a['cl'][1])}. The premium was widest in {self.mon(self.ms[best])}, at {bg:.0f}%. ")
        s += T("合约价是原厂和大客户每月谈一次的价格，现货是贸易商当天的成交价，变得更快。", "Contracts are agreed monthly between makers and large buyers; spot is what traders pay on the day, so it turns first.")
        tabs = "".join(f'<button type="button" data-v="{i}"{" class=on" if i == 0 else ""}>{q["n"]}</button>' for i, q in enumerate(Q))
        # latest spot prints
        days = sorted(self.H)[-22:]
        N = self.M["spot_now"]
        cells = ""
        got = {r[0]: r for r in N["rows"]}
        for full, short in SPOT:
            if full not in got:
                continue
            pts = [self.H[d].get(full) for d in days]
            cells += (f'<div><span>{short}</span><b class="n">{usd(got[full][1])}</b><em class="n {cls(got[full][2])}">{pct(got[full][2])}</em>{self.mini(pts)}</div>')
        wd = sorted(self.HJ.get("wafer", {}))[-12:]
        for nm, v, c in N["wafer"]:
            pts = [self.HJ["wafer"][d].get(nm) for d in wd]
            cells += f'<div><span>{nm} {T("晶圆", "wafer")}</span><b class="n">{usd(v)}</b><em class="n {cls(c)}">{pct(c)}</em>{self.mini(pts)}</div>'
        return (f'<section id="spot"><div class="hd"><div><h2>{h}</h2><p class="sub">{s}</p></div><div class="ctl"><div class="sg" id="vt">{tabs}</div>{self.share("vs", T("现货与合约", "spot and contract"))}</div></div>'
                f'<div class="ro n" id="vr"></div><svg id="vs" role="img" aria-label="{T("合约价与现货价", "Contract and spot price")}"></svg>'
                f'<div class="hd"><h3 class="lh">{T("最新现货", "Latest spot prices")}<small>{T(f"DRAM {self.day(N["date"])}，和前一交易日比；晶圆 {self.day(N["wafer_date"])}，和前一周比。线是 {self.day(days[0])}以来的走势。", f"DRAM {self.day(N["date"])}, against the previous session; wafers {self.day(N["wafer_date"])}, against the week before. Lines run from {self.day(days[0])}.")}</small></h3>{self.share("sq", T("最新现货", "latest spot prices"))}</div><div class="sq">{cells}</div>'
                f'<p class="nt">{T("eTT 是没有经过原厂完整测试的颗粒，所以便宜得多。晶圆按每 512Gb、256Gb、128Gb 的容量计价。", "eTT chips have not been fully tested by the maker, hence the low price. Wafers are priced per 512Gb, 256Gb or 128Gb of capacity.")}</p></section>')

    def mini(self, v):
        pts = [(i, x) for i, x in enumerate(v) if x]
        if len(pts) < 2:
            return "<svg></svg>"
        lo, hi = min(x for _, x in pts), max(x for _, x in pts)
        n = len(v) - 1
        d = "L".join(f"{i / n * 100:.1f} {27 - (x - lo) / ((hi - lo) or 1) * 24 if hi > lo else 15:.1f}" for i, x in pts)
        return f'<svg viewBox="0 0 100 30" preserveAspectRatio="none" class="{cls((pts[-1][1] / pts[0][1] - 1) * 100) or "fl"}" aria-hidden="true"><path d="M{d}"/></svg>'

    # ------------------------------------------------------------ month by month
    def heat(self):
        T, ms = self.T, self.ms
        cols = list(range(1, len(ms)))
        has_now = any(self.P[k]["now"] for k in self.ids)
        cells_dn = cells_up = 0
        rows = ""
        for grp in ("DRAM", "NAND"):
            rows += f'<tr class="g"><th>{grp}</th><td colspan="{len(cols) + 4}"></td></tr>'
            for k in self.ids:
                x = self.P[k]
                if x["group"] != grp:
                    continue
                raw, f = x["values"], self.G.filled(x["values"])
                tds = ""
                der = set(self.M["nand_derived"]) if k == "nand_128_contract" else set()
                for i in cols:
                    est = raw[i] is None and f[i] is not None or raw[i - 1] is None and f[i - 1] is not None or ms[i] in der
                    v = None if f[i] is None or f[i - 1] is None else (f[i] / f[i - 1] - 1) * 100
                    tds += self.cell(v, f[i], est)
                now = (x["now"][1] / x["last"][1] - 1) * 100 if x["now"] else None
                if has_now:
                    if now is not None:
                        cells_dn += now < -.05
                        cells_up += now > .05
                    tds += self.cell(now, x["now"][1] if x["now"] else None, False)
                li = ms.index(x["last"][0])
                bi = li - 11 if x["now"] else li - 12  # the same month a year earlier
                y = (self.cur(k) / f[bi] - 1) * 100 if bi >= 0 and f[bi] else None
                asof = self.day(x["asof"]) if len(x["asof"]) > 7 else self.mon(x["asof"], False)
                rows += (f'<tr><th>{esc(self.name(k))}<small>{esc(x["unit_zh" if self.zh else "unit_en"])}</small></th>{tds}<td class="v">{usd(self.cur(k))}<small>{asof}</small></td>'
                         f'<td class="{cls(y)}">{pct(y, 0)}</td></tr>')
        head = "".join(f'<th>{int(ms[i][5:])}{T("月", "")}{f"<small>{ms[i][:4]}</small>" if i == 1 or ms[i][5:] == "01" else ""}</th>' for i in cols)
        if has_now:
            head += f'<th class="nc">{T("本月", "Now")}</th>'
        nn = cells_dn + cells_up
        h = (T(f"本月有新报价的品种，{nn} 个里 {cells_dn} 个在跌" if cells_dn >= cells_up else f"本月有新报价的品种，{nn} 个里 {cells_up} 个在涨",
               f"{cells_dn} of the {nn} products with new prices are down this month" if cells_dn >= cells_up else f"{cells_up} of the {nn} products with new prices are up this month")
             if has_now and nn else T("两年里每个月的涨跌", "Two years of monthly moves"))
        # the hottest month, over products with a print
        avg = {i: [ (f[i] / f[i - 1] - 1) * 100 for k in self.ids if (f := self.G.filled(self.P[k]["values"]))[i] and f[i - 1]] for i in cols}
        hot = max(cols, key=lambda i: sum(avg[i]) / len(avg[i]))
        s = T(f"涨得最猛的是 {self.mon(ms[hot])}，平均一个月涨 {sum(avg[hot]) / len(avg[hot]):.0f}%。格子里是比上个月涨跌多少，单位 %。",
              f"The fiercest month was {self.mon(ms[hot])}, up {sum(avg[hot]) / len(avg[hot]):.0f}% on average. Cells show the change on the month before, in %.")
        return (f'<section class="mo" id="monthly"><div class="hd"><div><h2>{h}</h2><p class="sub">{s}</p></div>'
                f'<div class="ctl"><div class="sg" id="hs"><button type="button" class="on" data-v="c">{T("涨跌", "Change")}</button><button type="button" data-v="p">{T("价格", "Price")}</button></div>{self.share("hm", T("每月涨跌", "month by month"))}</div></div>'
                f'<div class="tw"><table class="hm n" id="hm"><thead><tr><th>{T("品种", "Product")}</th>{head}<th>{T("最新价", "Latest")}</th><th>{T("近 1 年", "1 year")}</th></tr></thead><tbody>{rows}</tbody></table></div>'
                f'<p class="nt">{T("颜色淡、带下划线的格子是推算的：那个月没有公开报价，按前后两个月补上，或由公布的涨跌幅倒推。DDR5 16Gb 合约不计入珍兴指数。", "Faint underlined cells are worked out: no price was published that month, so it is filled from the months on either side or from the reported change. The DDR5 16Gb contract price is not in the ZX index.")}</p></section>')

    def cell(self, v, price, est):
        if v is None:
            return "<td class=e></td>"
        t = min(1, abs(v) / 40)
        t = 0 if abs(v) < .05 else .16 + .84 * t ** .7
        z = (214, 48, 68) if (v > 0) == self.zh else (10, 138, 92)
        col = ",".join(str(round(a + (b - a) * t)) for a, b in zip((32, 35, 74), z))
        c = f"{abs(v):.0f}" if abs(v) >= .5 else "0"
        ps = f"{price:.0f}" if price >= 100 else f"{price:.1f}" if price >= 10 else f"{price:.2f}"
        return f'<td class="q{" x" if est else ""}" style="background:rgb({col})" data-p="{ps}">{"−" if v <= -.5 else ""}{c}</td>'

    # ------------------------------------------------------------ dollars per GB
    def pergb(self):
        T, M = self.T, self.M
        hb = [r for r in M["hbm"] if r.get("lo")]
        cur = [r for r in hb if r["gen"].startswith("HBM4") and r["kind"] == "report"][-1]  # the newest price actually paid
        yr = cur["period"]
        nxt = next((r for r in hb if r["gen"] == "HBM4" and r["period"] > cur["period"] and r["kind"] == "fcst"), None)
        items = []
        for k, gb in (("ddr4_16g_spot", 2), ("ddr4_8g_contract", 1), ("ddr5_16g_contract", 2), ("ddr5_16g_spot", 2), ("ddr5_8gb_sodimm_contract", 8), ("gddr6_8g_spot", 1), ("nand_128_contract", 16), ("wafer_512_spot", 64)):
            if k in self.P:
                items.append((self.name(k), self.cur(k) / gb, "nand" if self.P[k]["group"] == "NAND" else "dram"))
        hv = (cur["lo"] + cur["hi"]) / 2
        items.append((T(f"HBM4，{cur['period']} 年价", f"HBM4, {cur['period']} price"), hv, "hbm"))
        items.sort(key=lambda x: -x[1])
        mx = max([x[1] for x in items] + [nxt["hi"] if nxt else 0])
        w = lambda v: f"{v / mx * 100:.2f}%"  # noqa: E731
        bars = ""
        for nm, v, c in items:
            rng = f'<u style="left:{w(nxt["lo"])};width:{w(nxt["hi"] - nxt["lo"])}"></u><small style="left:{w(nxt["lo"])}">{T(f"{nxt["period"]} 年预测 ${nxt["lo"]}–{nxt["hi"]}", f"{nxt["period"]} forecast ${nxt["lo"]}–{nxt["hi"]}")}</small>' if c == "hbm" and nxt else ""
            bars += f'<div class="{c}"><span>{esc(nm)}</span><div><i style="width:{w(v)}"></i>{rng}</div><b class="n">{usd(v)}</b></div>'
        d5 = self.cur("ddr5_16g_contract" if "ddr5_16g_contract" in self.P else "ddr4_8g_contract") / (2 if "ddr5_16g_contract" in self.P else 1)
        nm5 = "DDR5" if "ddr5_16g_contract" in self.P else "DDR4"
        if hv < d5:
            h = T(f"按每 GB 算，HBM 比普通内存便宜 {(1 - hv / d5) * 100:.0f}%", f"Per GB, HBM costs {(1 - hv / d5) * 100:.0f}% less than ordinary memory")
            s = T(f"AI 芯片用的 HBM4，{yr} 年的合同价大约 ${hv:.0f}/GB，{nm5} 合约价已经到 ${d5:.0f}/GB。HBM 一年谈一次价，没赶上这一轮普通内存的暴涨，所以 {int(yr) + 1} 年要大幅补涨。",
                  f"HBM4 for AI chips was contracted at about ${hv:.0f}/GB for {yr}; {nm5} contracts have reached ${d5:.0f}/GB. HBM is priced once a year and missed the surge in ordinary memory, so {int(yr) + 1} brings a sharp catch-up.")
        else:
            h = T(f"按每 GB 算，HBM 是普通内存的 {hv / d5:.1f} 倍", f"Per GB, HBM costs {hv / d5:.1f}× ordinary memory")
            s = T(f"HBM4 大约 ${hv:.0f}/GB，{nm5} 合约价 ${d5:.0f}/GB。HBM 一年谈一次价，普通内存每月都在变。", f"HBM4 runs at about ${hv:.0f}/GB against ${d5:.0f}/GB for {nm5} contracts. HBM is priced once a year; ordinary memory moves every month.")
        kd = {"est": T("估算", "Estimate"), "report": T("合同价", "Contracted"), "fcst": T("预测", "Forecast"), "ask": T("三星开价", "Samsung's ask")}
        rows = "".join(f'<tr><td>{r["gen"]}<td>{r["period"]}<td class="n">' + (f'${r["lo"]:g}' + (f'–{r["hi"]:g}' if r["hi"] != r["lo"] else "") + ("+" if r["kind"] == "ask" else "")) + f'<td>{kd[r["kind"]]}' for r in hb)
        return (f'<section class="light pg" id="gb"><div class="hd"><div><h2>{h}</h2><p class="sub">{s}</p></div>{self.share("gb", T("每 GB 多少钱", "price per GB"))}</div><div class="gb">{bars}</div>'
                f'<div class="g2"><div><h3>{T("为什么原厂还愿意做 HBM", "Why makers still build HBM")}</h3><p>{T("做同样容量的 HBM，要占用大约 3 倍的晶圆，到 HBM4E 会接近 4 倍，HBM5 超过 5 倍。每多做一点 HBM，普通内存的产能就少一大块，这也是 DDR4 和 DDR5 跟着涨价的原因之一。客户提前一年签好数量和价格，收入比现货稳得多。", "A given capacity of HBM takes about three times the wafers of ordinary DRAM, close to four times by HBM4E and more than five by HBM5. Each extra HBM order removes a bigger slice of DDR4 and DDR5 supply, which is part of why those prices rose. Buyers also commit to volume and price a year ahead, far steadier than spot.")}</p></div>'
                f'<div><h3>{T("HBM 每 GB 多少钱", "HBM, dollars per GB")}</h3><table class="hb"><thead><tr><th>{T("代际", "Generation")}<th>{T("年份", "Year")}<th>{T("美元/GB", "$/GB")}<th>{T("性质", "Basis")}</thead><tbody>{rows}</tbody></table><p class="nt">{T("HBM 没有公开的月度报价，这里的数字只看量级。", "HBM has no public monthly price, so read these as orders of magnitude.")}</p></div></div></section>')

    # ------------------------------------------------------------ makers
    def makers(self):
        T, M, st, earn = self.T, self.M, self.S.get("stocks") or {}, self.S.get("earn") or {}
        SH = M["share"]
        q = SH["q"]
        ql = T(f"{q[:4]} 年第{'一二三四'[int(q[5]) - 1]}季度", f"Q{q[5]} {q[:4]}")
        top3 = sum(x[1] for x in SH["DRAM"] if x[0] in ("samsung", "skhynix", "micron"))
        bars = ""
        for g, sub in (("DRAM", T("内存", "working memory")), ("NAND", T("闪存", "flash storage")), ("HBM", T("AI 芯片用", "for AI chips"))):
            seg = "".join(f'<div class="c-{c}" style="flex:{v} 1 0"><b>{CO[c][0 if self.zh else 1]}</b><span class="n">{v}%</span><small class="n {"up" if v > o else "dn" if v < o else ""}">{f"{v - o:+d}".replace("-", "−") if v != o else T("持平", "flat")}</small></div>' for c, v, o in SH[g] if v >= 5)
            rest = 100 - sum(v for _c, v, _o in SH[g] if v >= 5)
            seg += f'<div class="c-x" style="flex:{rest} 1 0" title="{T("其他", "Others")} {rest}%"></div>' if rest > 0 else ""
            bars += f'<div class="sh"><h3>{g}<small>{sub}</small></h3><div>{seg}</div></div>'
        rows = ""
        gms = {}
        for t, x in st.items():
            e = (earn.get(t) or {}).get("q") or []
            e = [[d, rv, gp if gp and rv and 0 < gp < rv else None, ni, not (gp and rv and gp >= rv)] for d, rv, gp, ni in e][::-1]
            ok = [r for r in e if r[4] and r[1]]
            mx = max((r[1] for r in ok), default=1)
            cb = "".join(f'<i style="height:{max(4, r[1] / mx * 100) if r[4] and r[1] else 0:.0f}%" title="{r[0][:7]} {esc(self.G.big(r[1], x["cur"], self.zh)) if r[4] else "—"}"></i>' for r in e)
            yoy = None
            if len(ok) > 1:
                gapd = (datetime.date.fromisoformat(ok[-1][0]) - datetime.date.fromisoformat(ok[0][0])).days
                yoy = (ok[-1][1] / ok[0][1] - 1) * 100 if 350 <= gapd <= 380 else None
            gm = [(r[0], r[2] / r[1] * 100) for r in e if r[2]]
            gmh = "—"
            if len(gm) > 1:
                a, b_ = gm[0][1], gm[-1][1]
                gms[t] = (a, b_)
                gmh = f'<div class="gm"><i style="left:{min(a, b_):.0f}%;width:{abs(b_ - a):.0f}%"></i><u style="left:{a:.0f}%"></u><b style="left:{b_:.0f}%"></b></div><small class="n">{a:.0f}% → {b_:.0f}%</small>'
            nm = esc(x["zh" if self.zh else "en"])
            nm = f'<a href="{self.p}{x["page"]}">{nm}</a>' if x.get("page") else f"<b>{nm}</b>"
            px = x["px"]
            cap = x.get("mcap_usd")
            caps = "—" if not cap else (f"${cap / 1e12:.2f} 万亿" if cap >= 1e12 else f"${cap / 1e8:,.0f} 亿") if self.zh else (f"${cap / 1e12:.2f}T" if cap >= 1e12 else f"${cap / 1e9:,.0f}B")
            nq = (ok[-1][0] if ok else "")[:7]
            rows += (f'<tr><th>{nm}<small>{esc(x["biz_zh" if self.zh else "biz_en"])}</small></th><td><div class="rv">{f"<div>{cb}</div>" if ok else ""}<span class="n">{esc(self.G.big(ok[-1][1], x["cur"], self.zh)) if ok else "—"}<small>{T(f"截至 {self.mon(nq)}", f"to {self.mon(nq)}") if nq else ""}</small></span></div></td>'
                     f'<td class="n {cls(yoy)}">{pct(yoy, 0)}</td><td class="gc">{gmh}</td><td class="n">{self.G.CUR.get(x["cur"], "")}{f"{px:,.0f}" if px >= 1000 else f"{px:,.2f}"}</td><td class="n {cls(x["d1"])}">{pct(x["d1"])}</td><td class="n {cls(x["m1"])}">{pct(x["m1"])}</td>'
                     f'<td class="n {cls(x["y1"])}">{pct(x["y1"], 0)}</td><td class="n {cls(x["dd"])}">{pct(x["dd"], 0)}</td><td class="n">{f"{x["pe"]:.1f}" if x.get("pe") else "—"}</td><td class="n">{caps}</td></tr>')
        s2 = ""
        if gms:
            t = max(gms, key=lambda k: gms[k][1] - gms[k][0])
            a, b_ = gms[t]
            avg = sum(x["dd"] for x in st.values()) / len(st)
            s2 = T(f"{st[t]['zh']}的毛利率一年里从 {a:.0f}% 升到 {b_:.0f}%，是这几家里变化最大的。股价却先掉了头，{len(st)} 只平均比一年高点低 {abs(avg):.0f}%。",
                   f"{st[t]['en']}'s gross margin went from {a:.0f}% to {b_:.0f}% in a year, the biggest swing of the group. The shares turned first: the {len(st)} average {abs(avg):.0f}% below their one-year highs.")
        cols = T(["季度营收", "同比", "毛利率，一年前到现在", "股价", "今日", "近 1 月", "近 1 年", "距高点", "市盈率", "市值"], ["Quarterly revenue", "On year", "Gross margin, year ago to now", "Price", "Day", "1 month", "1 year", "From high", "P/E", "Mkt cap"])
        asof = max((x["asof"] for x in st.values()), default="")
        tbl = (f'<div class="hd"><h3 class="lh">{T("赚了多少，股价走到哪", "What they earn and where the shares are")}<small>{s2}</small></h3>{self.share("co", T("厂商业绩与股价", "makers"))}</div><div class="tw"><table class="co"><thead><tr><th>{T("公司", "Company")}</th>' + "".join(f"<th>{c}</th>" for c in cols) + f"</tr></thead><tbody>{rows}</tbody></table></div>"
               f'<p class="nt">{T(f"股价截至 {self.day(asof)}。柱子是最近五个季度的营收；市值折算成美元；三星的营收和毛利率包含手机、家电等其他业务。", f"Prices to {self.day(asof)}. Columns show the last five quarters of revenue; market caps are in US dollars; Samsung includes phones, appliances and other businesses.")}</p>') if st else ""
        return (f'<section id="makers"><div class="hd"><div><h2>{T(f"三家公司占了 DRAM 市场的 {top3}%", f"Three companies hold {top3}% of the DRAM market")}</h2>'
                f'<p class="sub">{T(f"{ql}，按营收算的份额，小字是和一年前比变了几个百分点。", f"Share of revenue in {ql}; small figures show the change in points on a year earlier.")}</p></div>{self.share("sh", T("市场份额", "market share"))}</div><div class="shs">{bars}</div>{tbl}</section>')

    # ------------------------------------------------------------ the three kinds of chip
    def kinds(self):
        T = self.T
        c5 = "ddr5_16g_contract" if "ddr5_16g_contract" in self.P else "ddr4_8g_contract"
        hb = [r for r in self.M["hbm"] if r["gen"].startswith("HBM4") and r["kind"] == "report"][-1]
        K = [("dram", "DRAM", T("内存", "working memory"), T("一条笔记本 DDR5 内存条", "A DDR5 notebook memory module"),
              T("电脑和手机的工作台。正在处理的数据都放在这里，读写极快，断电就清空。", "The workbench of a computer or phone. Data in use sits here: very fast, and gone when the power is off."),
              [(T("速度", "Speed"), T("DDR5-6400 单条每秒 51 GB", "51 GB/s for one DDR5-6400 module")), (T("常见规格", "Types"), "DDR4、DDR5、LPDDR5X、GDDR7" if self.zh else "DDR4, DDR5, LPDDR5X, GDDR7"), (T("用在哪", "Used in"), T("服务器、电脑、手机、显卡", "Servers, PCs, phones, graphics cards"))],
              T(f"{self.name(c5)}价", self.name(c5)), usd(self.cur(c5))),
             ("ssd", "NAND", T("闪存", "flash storage"), T("一块三星 980 PRO 固态硬盘", "A Samsung 980 PRO solid-state drive"),
              T("断电也不丢数据的仓库。固态硬盘、手机存储、U 盘都是它，容量大、便宜，但比内存慢得多。", "The warehouse that keeps data with the power off: SSDs, phone storage, USB drives. Large and cheap, but far slower than DRAM."),
              [(T("速度", "Speed"), T("PCIe 5.0 固态硬盘每秒约 14 GB", "About 14 GB/s for a PCIe 5.0 SSD")), (T("常见规格", "Types"), T("MLC、TLC、QLC，堆叠两三百层", "MLC, TLC, QLC, stacked 200–300 layers high")), (T("用在哪", "Used in"), T("数据中心、电脑、手机、存储卡", "Data centres, PCs, phones, memory cards"))],
              T("512Gb TLC 晶圆现货价", "512Gb TLC wafer spot"), usd(self.cur("wafer_512_spot"))),
             ("hbm", "HBM", T("高带宽内存", "high-bandwidth memory"), T("AMD Fiji 显卡芯片，四周的四个小方块就是第一代 HBM", "AMD's Fiji graphics chip: the four small squares around it are first-generation HBM"),
              T("把 8 到 16 片 DRAM 竖着叠起来，紧贴 GPU 封装，专门喂饱 AI 芯片。", "Eight to sixteen DRAM dies stacked upright and packaged right beside the GPU, built to keep AI chips fed."),
              [(T("速度", "Speed"), T("一颗 HBM4 每秒 2,000 GB，是一条 DDR5 的 39 倍", "2,000 GB/s for one HBM4 stack, 39 times a DDR5 module")), (T("常见规格", "Types"), T("HBM3、HBM3E、HBM4", "HBM3, HBM3E, HBM4")), (T("用在哪", "Used in"), T("英伟达、AMD 和谷歌等公司的 AI 芯片", "AI chips from Nvidia, AMD, Google and others"))],
              T(f"HBM4 每 GB，{hb["period"]} 年", f"HBM4 per GB, {hb["period"]}"), T(f"约 ${hb["lo"]:.0f}", f"about ${hb["lo"]:.0f}"))]
        cards = "".join(f'<article><figure><img src="/assets/industry/{i}.jpg" alt="{esc(alt)}" width="720" height="450" loading="lazy"></figure><h3>{n}<small>{sub}</small></h3><p>{d}</p><dl>'
                        + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in L) + f'<div class="pr"><dt>{pl}</dt><dd class="n">{pv}</dd></div></dl></article>' for i, n, sub, alt, d, L, pl, pv in K)
        cr = T("图片：", "Photos: ") + T("；", "; ").join(f'<a href="{self.C[k]["page"]}" target="_blank" rel="noopener">{esc(self.C[k]["artist"])}</a> {esc(self.C[k]["license"])}' for k in ("dram", "ssd", "hbm"))
        return (f'<section class="light kd" id="kinds"><h2>{T("三种芯片，各管一段", "Three chips, three jobs")}</h2><p class="sub">{T("离处理器越近，速度越快，容量越小。", "The closer to the processor, the faster and the smaller.")}</p><div class="ks">{cards}</div><p class="nt">{cr}</p></section>')

    # ------------------------------------------------------------ news and what comes next
    def news(self):
        T, G = self.T, self.G
        hand = [n for n in self.M.get("news") or [] if not n.get("upcoming")]
        items = [dict(date=n["date"], text=n["zh" if self.zh else "en"], kind=n.get("kind")) for n in hand]
        for n in G.auto_news(self.zh, self.M, self.HJ, self.S, self.today):
            if n.get("upcoming"):
                continue
            tk = n["url"].split("/quote/")[-1].split("/")[0] if "/quote/" in n["url"] else None
            if tk and any(h.get("tk") == tk and abs((datetime.date.fromisoformat(h["date"]) - datetime.date.fromisoformat(n["date"])).days) <= 5 for h in hand if len(h["date"]) == 10):
                continue
            items.append(dict(date=n["date"], text=n["text"], kind="earnings" if tk else "contract" if n["src"] == "TrendForce" else "spot"))
        items = sorted(items, key=lambda n: G.dkey(n["date"]), reverse=True)[:9]
        li = "".join(f'<li><time class="n">{self.when(n["date"])}</time><span>{KIND.get(n["kind"], ("", ""))[0 if self.zh else 1]}</span><p>{esc(n["text"])}</p></li>' for n in items)
        up = []
        t0 = datetime.date.today()
        m = self.ms[-1]
        nm = f"{int(m[:4]) + (int(m[5:]) == 12)}-{int(m[5:]) % 12 + 1:02d}"
        eom = (datetime.date(int(nm[:4]) + (int(nm[5:]) == 12), int(nm[5:]) % 12 + 1, 1) - datetime.timedelta(days=1))
        while eom.weekday() > 4:
            eom -= datetime.timedelta(days=1)
        if eom >= t0:
            up.append((eom.isoformat(), T(f"{self.mon(nm, False)}合约价", f"{self.mon(nm, False)} contract prices"), T("月底最后一个工作日前后公布，看现货的跌势会不会传到合约", "Due around the last working day: does the fall in spot reach contracts?")))
        st = self.S.get("stocks") or {}
        by = {}
        for t, e in (self.S.get("earn") or {}).items():
            if e.get("next") and e["next"] >= t0.isoformat() and t in st:
                by.setdefault(e["next"], []).append(st[t]["zh" if self.zh else "en"])
        up += [(d, T("、", ", ").join(v), T("季度业绩", "Quarterly results")) for d, v in by.items()]
        ul = "".join(f'<li><time class="n">{self.day(d)}</time><div><b>{esc(a)}</b><small>{esc(b)}</small></div></li>' for d, a, b in sorted(up)[:6])
        return (f'<section class="nw" id="news"><div><h2>{T("近期动态", "Latest developments")}</h2><ol class="nl">{li}</ol></div>'
                f'<aside><h2>{T("接下来看什么", "What comes next")}</h2><ul class="nx">{ul}</ul><p class="nt">{T("财报日期是预计时间，以公司公告为准。", "Report dates are expected, not confirmed.")}</p></aside></section>')

    def when(self, d):
        return self.day(d) if len(d) == 10 and d[4] == "-" and d[7] == "-" else T_range(d, self.zh)

    # ------------------------------------------------------------ questions
    def faq(self):
        T = self.T
        a = self.Q[0]
        gap = (a["sl"][1] / a["cl"][1] - 1) * 100
        X, now = self.X, self.X.get("all_now") or self.X["all"][-1]
        up = now / self.X["all"][-1] - 1 if self.X.get("all_now") else now / self.X["all"][-2] - 1
        k = next((r for r in self.R if r["k"] == "stocks"), None)
        pk = max(range(len(X["all"])), key=lambda i: X["all"][i])
        qs = [(T("现在存储芯片是涨还是跌？", "Are memory prices rising or falling?"),
               T(f"珍兴存储价格指数最新 {now:,.0f}，{'本月' if self.X.get('all_now') else '最近一个月'}{'涨' if up > 0 else '跌'} {abs(up) * 100:.1f}%。{a['n']} 现货 {usd(a['sl'][1])}，{self.mon(a['cl'][0], False)}合约价 {usd(a['cl'][1])}，现货比合约{'便宜' if gap < 0 else '贵'} {abs(gap):.1f}%。两者方向不同时，通常是现货先转弯，合约晚几个月跟上。",
                 f"The ZX Memory Price Index is at {now:,.0f}, {'up' if up > 0 else 'down'} {abs(up) * 100:.1f}% {'this month' if self.X.get('all_now') else 'on the month'}. {a['n']} spot is {usd(a['sl'][1])} against a {self.mon(a['cl'][0], False)} contract price of {usd(a['cl'][1])}, {abs(gap):.1f}% {'cheaper' if gap < 0 else 'dearer'}. When the two disagree, spot usually turns first and contracts follow some months later.")),
              (T("为什么老旧的 DDR4 涨得比 DDR5 还凶？", "Why did old DDR4 rise more than DDR5?"),
               T("原厂从 2025 年中开始陆续停产 DDR4，把产线让给 HBM 和 DDR5。可是工控、网络设备和老平台电脑还要用它，供应先没了，需求还在，价格就被抢了上去。", "From mid-2025 makers began ending DDR4 to free lines for HBM and DDR5. Industrial gear, networking equipment and older PCs still need it, so supply vanished before demand did and buyers bid it up.")),
              (T("Gb 和 GB 差在哪？", "What is the difference between Gb and GB?"),
               T("芯片按 Gb（千兆位）报价，内存条按 GB（千兆字节）卖，8Gb 等于 1GB。一条 16GB 的 DDR5 内存条，要用 8 颗 16Gb 的芯片。", "Chips are quoted in gigabits (Gb), modules sold in gigabytes (GB), and 8Gb make 1GB. A 16GB DDR5 module carries eight 16Gb chips."))]
        if k and k["i"] < pk:
            qs.insert(1, (T("存储股为什么先跌？", "Why did memory stocks fall first?"),
                          T(f"股价看的是明年赚多少，价格指数看的是今天卖多少。这一轮存储股在 {self.mon(self.ms[k['i']])}见顶，珍兴指数到 {self.mon(self.ms[pk])}才见顶，晚了 {pk - k['i']} 个月。等财报最好看的时候，市场往往已经在算降价以后的利润。",
                            f"Shares price in next year's profit; the index measures what chips sell for today. This time the stocks peaked in {self.mon(self.ms[k['i']])} and the ZX index in {self.mon(self.ms[pk])}, {pk - k['i']} months later. By the time results look best, the market is usually working out profit after prices fall.")))
        self.qs = qs
        return f'<section class="qa" id="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details{' open' if i == 0 else ''}><summary>{q}</summary><p>{x}</p></details>" for i, (q, x) in enumerate(qs)) + "</div></section>"

    def write(self):
        T, p = self.T, self.p
        path = f"{p}/industry/memory/"
        secs = [self.hero(), self.ridge(), self.versus(), self.heat(), self.pergb(), self.makers(), self.kinds(), self.news(), self.faq()]
        toc = [("peak", T("谁先见顶", "Who peaked first")), ("spot", T("现货与合约", "Spot and contract")), ("monthly", T("每月涨跌", "Month by month")), ("gb", T("每 GB 多少钱", "Price per GB")), ("makers", T("厂商与股价", "Makers and shares")), ("kinds", T("三种芯片", "Three chips")), ("news", T("动态", "News"))]
        nav = '<nav class="tc" id="tc">' + "".join(f'<a href="#{a}">{b}</a>' for a, b in toc) + "</nav>"
        more = [(f"{p}/industry/ai/", T("AI 算力和云厂商开支", "AI compute and cloud spending")), (f"{p}/industry/taiwan-revenue/", T("台湾 AI 供应链月营收", "Taiwan supply chain revenue")), (f"{p}/stock/MU.html", T("美光个股页", "Micron")), (f"{p}/stock/SNDK.html", T("闪迪个股页", "Sandisk"))]
        end = '<section class="lk2"><p class="lk">' + "".join(f'<a class="go" href="{u}">{t}</a>' for u, t in more) + f'</p><p class="nt">{T("仅供研究参考，不构成投资建议。", "For research, not investment advice.")}</p></section>'
        body = f'<main class="mm">{secs[0]}{nav}{"".join(secs[1:])}{end}</main>'
        title = T("存储芯片价格：DRAM、NAND、HBM 现货价与合约价走势", "Memory chip prices: DRAM, NAND and HBM spot and contract trends")
        a = self.Q[0]
        desc = T(f"{self.line}。{a['n']} 现货 {usd(a['sl'][1])}，{self.mon(a['cl'][0], False)}合约 {usd(a['cl'][1])}，珍兴存储价格指数近三个月 {pct(self.m3)}。DDR5、DDR4、NAND 每日现货价和每月合约价，三星、SK 海力士、美光的份额和股价。更新到 {self.M['spot_now']['date']}。",
                 f"{self.line}. {a['n']} is {usd(a['sl'][1])} spot, {usd(a['cl'][1])} on contract in {self.mon(a['cl'][0], False)}. Daily spot and monthly contract prices for DDR5, DDR4, NAND and HBM, with Samsung, SK hynix and Micron. Updated {self.M['spot_now']['date']}.")
        X = {k: ([round(x, 2) for x in v] if isinstance(v, list) else round(v, 2) if isinstance(v, float) else v) for k, v in self.X.items()}
        k = next((r for r in self.R if r["k"] == "stocks"), None)
        ev = [["2025-06", T("原厂开始停产 DDR4", "Makers start ending DDR4"), T("DDR4 停产", "DDR4 ending")]] + ([[self.ms[k["i"]], T("存储股见顶", "Memory stocks peak")]] if k else [])
        # zx_home.py reads now, months and ix from this block
        data = dict(now=self.M["spot_now"]["date"], months=self.ms, ix=X, ev=ev, rg=[[r["n"], r["v"], r["i"], round(r["dd"], 1), int(r["high"]), r["k"]] for r in self.R], vs=self.Q)
        ld = self.G.seo.ld({"@type": "Dataset", "name": title, "description": desc, "url": DOMAIN + path, "temporalCoverage": f"{self.ms[0]}/{self.M['spot_now']['date']}"},
                           [(T("首页", "Home"), f"{p}/"), (T("行业研究", "Industry research"), f"{p}/industry/"), (T("存储芯片", "Memory chips"), path)], self.qs, self.M["spot_now"]["date"])
        zx_ui.page(self.lang, title + " | ZX Capital", desc, path, body, "memory", data, current="/industry/memory/", ld=ld, share=True)
        return path


def T_range(d, zh):
    """'2026-10 – 12' style dates of items that cover a few months."""
    a, _, b = d.partition(" – ")
    if zh:
        return f"{int(a[5:7])}–{int(b)}月" if b else f"{int(a[5:7])}月"
    f = lambda m: datetime.date(2000, int(m), 1).strftime("%b")  # noqa: E731
    return f"{f(a[5:7])}–{f(b)}" if b else f(a[5:7])


def write(G, lang, M, C, H, HI, HJ, S):
    return Page(G, lang, M, C, H, HI, HJ, S).write()
