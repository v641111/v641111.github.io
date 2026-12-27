# -*- coding: utf-8 -*-
"""The power section: /industry/power/ (overview) and its six pages, + /zh/.

    python scripts/gen_industry_power.py

data/power.json refreshes by itself (update_power.py); content/power.json is kept by hand (state prices and forecasts each
month, auctions, turbine backlogs, events; its _doc says what and when). data/power_states.json and power_plants.json come
from build_power_map.py. Plain charts are data for assets/zx/plot.js, the maps and the calculator are in assets/zx/power.js.
Ember, Epoch AI and EPRI must stay credited in the page foot (CC BY licences). industry_loop.py runs this file.
"""
import datetime as dt
import json
import os

import gen_industry_tesla as te
import zx_ui
from build_power_map import xy

ROOT = te.ROOT
esc = zx_ui.esc
BASE = "/industry/power/"
DOMAIN = "https://zxcapitalgroup.com"
# (path, English, Chinese); the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "prices.html", "Prices", "电价"), (BASE + "mix.html", "Energy Mix", "发电结构"), (BASE + "datacenters.html", "Data Centres", "数据中心"),
         (BASE + "demand.html", "Demand", "用电影响"), (BASE + "supply.html", "New Supply", "供给与设备"), (BASE + "stocks.html", "Stocks", "电力股")]
sec, svg, ctl, tiles, bars, table, head, faq, foot, pct, cls = te.sec, te.svg, te.ctl, te.tiles, te.bars, te.table, te.head, te.faq, te.foot, te.pct, te.cls
FN = [("天然气", "Gas", "#f2b56b"), ("煤", "Coal", "#8487b3"), ("核电", "Nuclear", "#a684e6"), ("水电", "Hydro", "#5f8ff0"), ("风电", "Wind", "#7cd6f0"), ("光伏", "Solar", "#f3e27a"), ("其他", "Other", "#565a8c")]
AR = {"World": "全球", "China": "中国", "United States": "美国", "EU": "欧盟", "India": "印度", "Japan": "日本", "South Korea": "韩国", "Germany": "德国", "France": "法国", "United Kingdom": "英国", "Brazil": "巴西",
      "Canada": "加拿大", "Australia": "澳大利亚", "Taiwan (China)": "中国台湾", "Singapore": "新加坡", "Spain": "西班牙", "Italy": "意大利", "Poland": "波兰", "Sweden": "瑞典", "Norway": "挪威", "Netherlands": "荷兰", "Ireland": "爱尔兰", "Switzerland": "瑞士", "Greece": "希腊"}
OWN = {"Google": "谷歌", "Amazon": "亚马逊", "Microsoft": "微软", "Oracle": "甲骨文", "ByteDance": "字节跳动", "Huawei": "华为", "Alibaba": "阿里巴巴", "Tencent": "腾讯", "China Unicom": "中国联通", "China Mobile": "中国移动", "SpaceXAI": "SpaceX AI"}


def back(m, n):
    """2026-11, 12 -> 2025-11."""
    y, k = int(m[:4]), int(m[5:7]) - 1 - n
    return f"{y + k // 12}-{k % 12 + 1:02d}"


class Section:
    def __init__(self, lang, D, C, S):
        self.lang, self.zh, self.D, self.C, self.S = lang, lang == "zh", D, C, S
        self.p = "/zh" if self.zh else ""
        self.now = max(D["stocks"]["day"], D["epoch"]["day"])
        self.facts()

    # ------------------------------------------------------------ words
    def T(self, a, b):
        return a if self.zh else b

    def twh(self, v, d=None):
        """TWh as a reader of each language says it: 1 TWh is 10 亿度."""
        s, a = "−" if v < 0 else "", abs(v)
        if self.zh:
            return s + (f"{a / 1000:.2f} 万亿度" if a >= 1000 else f"{a * 10:,.0f} 亿度")
        return s + f"{a:,.{(0 if a >= 20 else 1) if d is None else d}f} TWh"

    def gw(self, mw, d=1):
        return f"{mw / 1000:,.{d}f} GW" if mw >= 1000 else f"{mw:,.0f} MW"

    def m(self, s, year=True):
        if self.zh:
            return (f"{s[:4]} 年 " if year else "") + f"{int(s[5:7])} 月"
        return f"{dt.date(int(s[:4]), int(s[5:7]), 1):{'%B %Y' if year else '%B'}}"

    def day(self, s, year=False):
        return te.day(s, self.zh, year) if len(s) == 10 else self.m(s) if len(s) == 7 else s

    def st(self, c):
        return self.C["name" if self.zh else "ename"].get(c) or (self.C["cn"].get(c, c) if self.zh else c)

    def ar(self, a):
        return AR[a] if self.zh else {"Taiwan (China)": "Taiwan"}.get(a, a)

    def who(self, s):
        """Owner or users, first two names."""
        L = [x.strip() for x in (s or "").split(",") if x.strip()]
        return ", ".join(OWN.get(x, x) if self.zh else x for x in L[:2]).replace(", ", self.T("、", ", "))

    def tc(self, v, t, d=1):
        return f'<span class="{cls(v)}">{t}</span>'

    # ------------------------------------------------------------ figures used on more than one page
    def facts(self):
        D, C = self.D, self.C
        F = self.F = {}
        us = D["fred"]["us"]
        F["pm"] = list(us)[-1]
        F["p"], F["p1"], F["p5"] = (us.get(back(F["pm"], n)) for n in (0, 12, 60))
        F["reg"] = {k: (D["fred"][k][F["pm"]], D["fred"][k][back(F["pm"], 12)]) for k in ("ne", "mw", "so", "we")}
        E = D["epoch"]
        self.q = E["q"]
        S = self.sites = E["sites"]
        F["now"], F["n"] = sum(s["now"] for s in S), len(S)
        F["tot"] = [sum(s["q"][i] for s in S) for i in range(len(self.q))]
        F["i28"] = self.q.index("2028-12-31")
        F["y28"] = F["tot"][F["i28"]]
        i1 = max(i for i, q in enumerate(self.q) if q <= back(self.now[:7], 12) + "-31")
        F["ago"] = F["tot"][i1]
        F["us_now"] = sum(s["now"] for s in S if s["c"] == "United States")
        # the installed gigawatts under one roof, per state
        by = {}
        for s in S:
            if s["c"] == "United States":
                b = by.setdefault(s["st"], [0, 0, 0])
                b[0] += s["now"]
                b[1] += s["q"][F["i28"]]
                b[2] += 1
        self.by = by
        L = D["ember"]["last12"]
        F["us12"], F["cn12"] = L["United States"], L["China"]
        F["eu_to"] = max(D["ember"]["eur"]["Germany"])
        e = D["ember"]["eur"]["Germany"]
        F["de"], F["de1"] = e[F["eu_to"]], e.get(back(F["eu_to"], 12))
        P = C["pjm"]["rows"]
        F["pj"], F["pj0"] = P[-1], P[0]
        sh = {**{k: v[0] for k, v in C["epri"]["share"].items()}, **C["epri"]["low"]}
        y = C["prices"]["y"]
        F["sc"] = [[k, sh[k], round((y[k][0] / y[k][1] - 1) * 100, 1), y[k][0]] for k in sorted(sh)]
        n = len(F["sc"])
        mx, my = sum(r[1] for r in F["sc"]) / n, sum(r[2] for r in F["sc"]) / n
        F["corr"] = sum((r[1] - mx) * (r[2] - my) for r in F["sc"]) / (sum((r[1] - mx) ** 2 for r in F["sc"]) * sum((r[2] - my) ** 2 for r in F["sc"])) ** .5
        hi, lo = [r for r in F["sc"] if r[1] >= 5], [r for r in F["sc"] if r[1] < 5]
        F["hi"], F["lo"] = (sum(r[2] for r in hi) / len(hi), len(hi)), (sum(r[2] for r in lo) / len(lo), len(lo))
        R = D["stocks"]["rows"]
        F["grp"] = {g["k"]: sum(R[s[0]]["ytd"] for s in g["rows"]) / len(g["rows"]) for g in C["stocks"]}
        F["sp"] = R["^GSPC"]["ytd"]

    def says(self):
        """key: figure, what it is, the page in one or two sentences. The overview and the pages share it."""
        T, F, C = self.T, self.F, self.C
        P, P1, P5 = F["p"] * 100, F["p1"] * 100, F["p5"] * 100
        u, up = F["us12"]["now"], F["us12"]["prev"]
        A = C["add"]
        best = max(F["grp"], key=F["grp"].get)
        worst = min(F["grp"], key=F["grp"].get)
        G = {g["k"]: g["zh" if self.zh else "en"] for g in C["stocks"]}
        ep = C["epri"]
        chg = (P / P1 - 1) * 100
        return {
            "prices": (f"{P:.1f}¢", T(f"美国居民一度电，{self.m(F['pm'], False)}", f"a kWh for US homes, {self.m(F['pm'], False)}"),
                       T(f"美国居民电价五年涨了 {(P / P5 - 1) * 100:.0f}%，最近一年{'涨' if chg > 0 else '跌'} {abs(chg):.1f}%。各地差别很大：东北部 {F['reg']['ne'][0] * 100:.1f} 美分，南部只要 {F['reg']['so'][0] * 100:.1f} 美分。",
                         f"US homes pay {(P / P5 - 1) * 100:.0f}% more for power than five years ago and {abs(chg):.1f}% {'more' if chg > 0 else 'less'} than last year. It is {F['reg']['ne'][0] * 100:.1f}¢ in the Northeast and {F['reg']['so'][0] * 100:.1f}¢ in the South.")),
            "mix": (f"{u[1] / u[0] * 100:.0f}%", T("美国的电来自天然气", "of US power is gas"),
                    T(f"美国近一年发电 {self.twh(u[0])}，比前一年多 {(u[0] / up[0] - 1) * 100:.1f}%。天然气占 {u[1] / u[0] * 100:.0f}%，核电 {u[3] / u[0] * 100:.0f}%，煤 {u[2] / u[0] * 100:.0f}%，光伏 {u[6] / u[0] * 100:.0f}% 而且增加最快。",
                      f"The US generated {self.twh(u[0])} in the past year, {(u[0] / up[0] - 1) * 100:.1f}% more than the year before: {u[1] / u[0] * 100:.0f}% gas, {u[3] / u[0] * 100:.0f}% nuclear, {u[2] / u[0] * 100:.0f}% coal and {u[6] / u[0] * 100:.0f}% solar, the fastest to grow.")),
            "datacenters": (f"{F['now'] / 1000:.0f} GW", T(f"{F['n']} 座大型 AI 数据中心", f"at {F['n']} large AI sites"),
                            T(f"{F['n']} 座大型 AI 数据中心现在的功率约 {F['now'] / 1000:.0f} GW，一年前是 {F['ago'] / 1000:.0f} GW。按已公布的工程进度，2028 年底会到 {F['y28'] / 1000:.0f} GW，{F['us_now'] / F['now'] * 100:.0f}% 在美国。",
                              f"{F['n']} large AI data centres draw about {F['now'] / 1000:.0f} GW, against {F['ago'] / 1000:.0f} GW a year ago. Announced building would take them to {F['y28'] / 1000:.0f} GW by the end of 2028; {F['us_now'] / F['now'] * 100:.0f}% is in the US.")),
            "demand": ("4–5%", T("美国用电来自数据中心", "of US power goes to data centres"),
                       T(f"数据中心占美国用电的 4%–5%，2030 年预计 {ep['share_us'][1]}%–{ep['share_us'][3]}%。弗吉尼亚已经到了四分之一。不过占比高的州，居民电价并没有涨得更快。",
                         f"Data centres use 4–5% of US electricity, heading for {ep['share_us'][1]}–{ep['share_us'][3]}% in 2030, and a quarter of Virginia's. Yet household prices have not risen faster in the states that host the most.")),
            "supply": (f"{A['total'][1]} GW", T("美国 2026 年计划新增装机", "of new US plants planned in 2026"),
                       T(f"美国 2026 年计划新增 {A['total'][1]} GW，创纪录，但光伏和储能占了 {(A['rows'][0][2] + A['rows'][1][2]) / A['total'][1] * 100:.0f}%。能随时发电的燃气轮机，GE Vernova 手上已经排了 {C['gev']['gw_q3']} GW。",
                         f"A record {A['total'][1]} GW is planned for 2026, {(A['rows'][0][2] + A['rows'][1][2]) / A['total'][1] * 100:.0f}% of it solar and batteries. For gas turbines, which run on demand, GE Vernova alone has {C['gev']['gw_q3']} GW in its queue.")),
            "stocks": (pct(F["grp"][best], 0), T(f"{G[best]}今年平均", f"{G[best].lower()}, this year"),
                       T(f"今年{G[best]}平均{'涨' if F['grp'][best] > 0 else '跌'} {abs(F['grp'][best]):.0f}%，{G[worst]}平均{'涨' if F['grp'][worst] > 0 else '跌'} {abs(F['grp'][worst]):.0f}%，标普 500 {pct(F['sp'], 0)}。电力紧张，不等于电力股都涨。",
                         f"{G[best]} {'gained' if F['grp'][best] > 0 else 'lost'} {abs(F['grp'][best]):.0f}% on average this year; {G[worst].lower()} {'gained' if F['grp'][worst] > 0 else 'lost'} {abs(F['grp'][worst]):.0f}%, against {pct(F['sp'], 0)} for the S&P 500. Tight power does not lift every power stock.")),
        }

    # ------------------------------------------------------------ page frame
    def tabs(self, cur):
        p, zh = self.p, self.zh
        name = next(c if zh else e for u, e, c in PAGES if u == cur)
        me = self.T("电力", "Power")
        bc = f'<a href="{p}/">{self.T("首页", "Home")}</a><span>/</span><a href="{p}/industry/">{self.T("行业研究", "Industry")}</a><span>/</span>' + (f'<a href="{p}{BASE}">{me}</a><span>/</span>{name}' if cur != BASE else me)
        return (f'<div class="bar1"><div class="cr">{bc}</div><nav class="btb" aria-label="{self.T("电力板块", "Power section")}">' + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{c if zh else e}</a>' for u, e, c in PAGES) + "</nav></div>"
                "<script>(function(n){var a=n.querySelector('[aria-current]');n.scrollLeft=a.offsetLeft-n.offsetLeft-(n.clientWidth-a.offsetWidth)/2})(document.querySelector('.btb'))</script>")

    def write(self, cur, title, desc, body, qas, ch=None, alt=None, js=None):
        zh, p, T = self.zh, self.p, self.T
        path = p + cur
        name = next(c if zh else e for u, e, c in PAGES if u == cur)
        trail = [(T("首页", "Home"), p + "/"), (T("行业研究", "Industry research"), p + "/industry/"), (T("电力", "Power"), p + BASE)] + ([(name, path)] if cur != BASE else [])
        title += T(" | 珍兴资本", " | ZX Capital")
        ld = te.seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path, "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "ZX Capital"}}, trail, qas, self.now)
        data = dict(js or {}, ch=ch or {}, file="zx-power")
        if alt:
            data["alt"] = alt
        zx_ui.page(self.lang, title, desc, path, f'<main class="pw tl">{self.tabs(cur)}{body}</main>', "power", data, cur if cur == BASE else "industry", ld, extra_js=("plot.js",), css=("btabs.css", "shr.css", "tesla.css"), share=True)
        return path

    def end(self, links, credit=()):
        C = {"ember": '<a href="https://ember-energy.org/data/">Ember</a>', "epoch": '<a href="https://epoch.ai/data/ai-data-centers">Epoch AI</a>', "epri": '<a href="https://powering-intelligence.epri.com">EPRI</a>'}
        n = ""
        if credit:
            n = self.T("数据：", "Data: ") + self.T("、", ", ").join(C[c] for c in credit) + self.T("（CC BY 4.0），" if "epri" not in credit else "，", " (CC BY 4.0), " if "epri" not in credit else ", ") + self.T("以及 EIA、EPA 等公开统计。", "and public EIA and EPA statistics.")
        return foot(n, links, self.zh)

    def dots(self):
        """Data centres for the maps: [x, y, lat, lon, name, state or country, owner, [power by quarter], MW now]."""
        out = []
        for s in self.sites:
            if s["lat"] is None:
                continue
            us = s["c"] == "United States"
            x, y = xy(s["lon"], s["lat"]) if us else (None, None)
            out.append([us and round(x, 1), us and round(y, 1), s["lat"], s["lon"], s["n"], self.st(s["st"]), self.who(s["u"] or s["o"]), s["q"], s["now"]])
        return out

    def fuels(self):
        return [[f[0 if self.zh else 1], f[2]] for f in FN]

    def stack(self, rows, label=""):
        """Named bars split by fuel: (name, small, [seven shares in %], figure)."""
        h = f'<div class="fk">' + "".join(f'<span><i style="background:{c}"></i>{z if self.zh else e}</span>' for z, e, c in FN) + "</div>" + f'<div class="fs" role="img" aria-label="{esc(label)}">'
        for n, s, v, t in rows:
            h += f'<div><span>{n}{f"<small>{s}</small>" if s else ""}</span><i class="r">' + "".join(f'<u style="width:{x:.2f}%;background:{FN[i][2]}" data-t="{FN[i][0 if self.zh else 1]} {x:.0f}%">{f"{x:.0f}" if x >= 7 else ""}</u>' for i, x in enumerate(v) if x > .15) + f"</i><b>{t}</b></div>"
        return h + "</div>"

    # ------------------------------------------------------------ overview
    def overview(self):
        T, F, C, p = self.T, self.F, self.C, self.p
        W = self.says()
        chips = "".join(f'<button type="button" class="on" data-f="{i}"><i style="background:{c}"></i>{z if self.zh else e}</button>' for i, (z, e, c) in enumerate(FN))
        H = (f'<header class="mapx"><div class="mt1"><h1>{T("电力", "Power")}</h1><p class="sub">{T("AI 数据中心要吃掉多少电，这些电从哪来，电价会怎么走，谁在赚钱。", "How much electricity AI will take, where it comes from, what it does to prices, and who earns from it.")}</p>'
             f'<div class="cnt"><small id="hq"></small><b class="n" id="hg"></b><p>{T("美国大型 AI 数据中心的总功率", "drawn by large AI data centres in the US")}</p></div>'
             f'<div class="ply"><button type="button" id="pl" aria-label="{T("播放", "Play")}"></button><input type="range" class="rg" id="yr" min="0" max="{len(self.q) - 1}" step="1" aria-label="{T("时间", "Time")}"></div>'
             f'<p class="hint">{T("点播放，看 2022 到 2029 年数据中心怎样长出来。以后的部分按已公布的工程进度。", "Press play to watch them appear from 2022 to 2029. Later years follow announced building plans.")}</p></div>'
             f'<div class="mp"><h2 class="sh" data-s="map">{T("美国电厂和 AI 数据中心", "US power plants and AI data centres")}</h2><canvas id="mv" role="img" aria-label="{T("美国电厂和 AI 数据中心分布图", "Map of US power plants and AI data centres")}"></canvas>'
             f'<div class="fc" id="fc"><button type="button" class="on dc" data-f="d"><i></i>{T("AI 数据中心", "AI data centres")}</button>{chips}<button type="button" class="all" data-f="a">{T("全部关闭", "Hide all")}</button></div></div></header>')
        ent = ""
        for u, e, c in PAGES[1:]:
            n, s, t = W[u.split("/")[-1][:-5]]
            ent += f'<a href="{p}{u}"><h3>{c if self.zh else e}</h3><p>{t}</p><span><b class="n">{n}</b><small>{s}</small></span></a>'
        H += f'<section class="es"><h2>{T("先看结论", "The short version")}</h2><div class="ent">{ent}</div></section>'
        ch = {}
        Y = self.D["ember"]["year"]["United States"]
        g = {r[0]: r[1] for r in C["gen"]}
        ys = list(Y)
        i0, i1 = ys.index("2007"), ys.index("2021")
        f = [round(v[0] * g["2025"] / Y["2025"][0]) for v in Y.values()]
        grow = (g["2027"] / g["2025"] - 1) * 100
        ch["us"] = dict(t="line", yr=1, x=[f"{y}-01-01" for y in ys] + ["2026-01-01", "2027-01-01"], f="tw", lo=3400, s=[dict(n=T("已发生", "Actual"), c="a", y=f + [None, None], w=2.6, fill=1), dict(n=T("EIA 预测", "EIA forecast"), c="a", y=[None] * (len(f) - 1) + [f[-1], g["2026"], g["2027"]], dash=1, w=2.6)],
                        sub=T("美国全年发电量", "US electricity generated each year"), num=[self.twh(g["2026"]), T("2026 年预计", "expected in 2026"), ""])
        flat = (f[i1] / f[i0] - 1) * 100
        H += sec(T("美国用电十几年没怎么涨，现在又开始涨了", "US demand stood still for over a decade. It is growing again"),
                 T(f"从 2007 到 2021 年，美国全年发电量几乎没变（{pct(flat)}），电厂和电网也就放慢了建设。现在数据中心、工厂和空调一起要电，EIA 预计 2025 到 2027 年再增加 {grow:.1f}%。电网建得慢，这就是今天紧张的来源。",
                   f"Yearly output barely moved from 2007 to 2021 ({pct(flat)}), and building slowed with it. Data centres, factories and air conditioning now want more at once: the EIA expects {grow:.1f}% growth from 2025 to 2027. Grids take years to build, hence the squeeze."),
                 svg("us", T("美国发电量", "US generation"), True, " tall"), "us", True)
        H += (f'<section class="ev"><div><h2>{T("最近发生的事", "What just happened")}</h2><ol class="nws">' + "".join(f'<li><time>{self.day(e[0], e[0][:4] != self.now[:4])}</time><p>{e[1] if self.zh else e[2]} <a href="{e[3]}" target="_blank" rel="noopener">{T("原文", "Source")}</a></p></li>' for e in C["events"])
              + f'</ol></div><aside><h2>{T("接下来看什么", "What comes next")}</h2><ul class="nws">' + "".join(f"<li><time>{self.day(e[0], True)}</time><p>{e[1] if self.zh else e[2]}</p></li>" for e in C["next"] if e[0] >= self.now[:len(e[0])]) + "</ul></aside></section>")
        ep = C["epri"]
        qas = [(T("数据中心用掉美国多少电？", "How much US electricity do data centres use?"), T(f"约 {self.twh(ep['twh'][0])}，占全国 4%–5%（2024 年）。电力研究院预计 2030 年到 {self.twh(ep['twh'][1])}至 {self.twh(ep['twh'][3])}，占 {ep['share_us'][1]}%–{ep['share_us'][3]}%。", f"About {self.twh(ep['twh'][0])}, 4–5% of the total, in 2024. EPRI expects {ep['twh'][1]}–{ep['twh'][3]} TWh by 2030, or {ep['share_us'][1]}–{ep['share_us'][3]}%.")),
               (T("美国会缺电吗？", "Is the US running short of power?"), T(f"总量不缺，缺的是在特定地方、特定时间能随时发出来的电。美国东部电网 PJM 为 2028/29 年度买备用容量时，比需要的少了 {C['pjm']['short_2829_mw'] / 1000:.1f} GW。", f"Not in total. What is short is power that can run on demand in particular places. PJM, the eastern grid, came up {C['pjm']['short_2829_mw'] / 1000:.1f} GW short when it bought reserves for 2028/29.")),
               (T("1 GW 有多大？", "How big is a gigawatt?"), T("大约是一台大型核电机组的功率。一座 1 GW 的数据中心全年满负荷要用 87.6 亿度电，相当于 80 多万户美国家庭一年的用电。", "About one large nuclear reactor. A 1 GW data centre running flat out uses 8.76 TWh a year, as much as more than 800,000 US homes.")),
               (T("AI 数据中心主要用什么电？", "What powers AI data centres?"), T("多数直接接电网，用当地的混合电源，美国是天然气占四成。大公司另外签核电、风电和光伏的长期合约，也有项目在园区旁边自建燃气电厂。", "Most plug into the grid and use whatever it supplies, about 40% gas in the US. Large companies also sign long contracts for nuclear, wind and solar, and some build gas plants next door."))]
        H += faq(qas, self.zh) + self.end([("/industry/ai/", T("AI 算力和云厂商开支", "AI compute and cloud spending")), ("/industry/memory/", T("存储芯片", "Memory chips")), ("/industry/llm/", T("大模型开发", "Large models"))], ("epoch", "ember"))
        i = next(i for i, q in enumerate(self.q) if q >= self.now)
        return self.write(BASE, T("电力与 AI 数据中心：电价、发电结构、分布地图和电力股", "Power and AI data centres: prices, energy mix, maps and stocks"),
                          T(f"美国 2,300 多座电厂和 {F['n']} 座 AI 数据中心的分布地图。居民电价 {F['p'] * 100:.1f} 美分，数据中心总功率 {F['now'] / 1000:.0f} GW。电价、发电结构、数据中心用电、新增供给和电力股，每日更新。", f"A map of 2,300 US power plants and {F['n']} AI data centres. Homes pay {F['p'] * 100:.1f}¢ a kWh; data centres draw {F['now'] / 1000:.0f} GW. Prices, energy mix, demand, new supply and stocks, updated daily."),
                          H, qas, ch, js=dict(q=self.q, dc=self.dots(), tot=F["tot"], i=i, now=F["now"], day=self.now, fuel=self.fuels(), nm=self.C["name" if self.zh else "ename"], st=te_asset("power_states"), pl=te_asset("power_plants")))

    # ------------------------------------------------------------ prices
    def prices(self):
        T, F, C, D = self.T, self.F, self.C, self.D
        ch, alt = {}, {}
        H = head(T("电价", "Electricity prices"), self.says()["prices"][2], f"{F['p'] * 100:.1f}¢", T(f"美国居民平均一度电，{self.m(F['pm'])}", f"a kWh, US homes, {self.m(F['pm'])}"))
        R = [("ne", T("东北部", "Northeast"), "v"), ("we", T("西部", "West"), "s"), ("mw", T("中西部", "Midwest"), "p"), ("so", T("南部", "South"), "a"), ("us", T("全国", "US average"), "g")]
        x = [m for m in D["fred"]["us"] if m >= "2006"]
        ch["reg"] = dict(t="line", x=[m + "-15" for m in x], f="c", rg=1840, s=[dict(n=n, c=c, y=[round(D["fred"][k][m] * 100, 1) if D["fred"][k].get(m) else None for m in x], w=2.4) for k, n, c in R], sub=T("居民电价，美分一度，每月", "Household prices, cents a kWh, monthly"), num=[f"{F['p'] * 100:.1f}¢", T("全国平均", "US average"), self.m(F["pm"])])
        g = {k: (a / b - 1) * 100 for k, (a, b) in F["reg"].items()}
        nm = {k: n for k, n, _ in R}
        up, dn = max(g, key=g.get), min(g, key=g.get)
        west = g["we"] < -5 and C["prices"]["m"]["CA"][0] / C["prices"]["m"]["CA"][1] > .95  # a fall the states' own averages do not show
        H += sec(T(f"{nm[up]}涨得最快，一年 {pct(g[up], 0)}", f"The {nm[up]} rose fastest: {pct(g[up], 0)} in a year"),
                 T(f"东北部靠管道天然气，管道不够，冬天最贵；南部煤、气、核电都便宜；西部受加州拖累。按 {self.m(F['pm'])}算，" + "，".join(f"{nm[k]} {F['reg'][k][0] * 100:.1f} 美分" for k in ("ne", "we", "mw", "so")) + "。" + ("西部最近两个月突然变低，但加州等州自己公布的均价没有同步下跌，更像账单抵扣的影响，先别当成降价。" if west else ""), f"The Northeast is short of gas pipelines and dearest in winter; the South has cheap gas, coal and nuclear; California pulls up the West. In {self.m(F['pm'])}: " + ", ".join(f"{nm[k]} {F['reg'][k][0] * 100:.1f}¢" for k in ("ne", "we", "mw", "so")) + "." + (" The West dropped suddenly in the last two months, yet California's own average did not, so bill credits are the likelier cause than a real cut." if west else "")),
                 ctl("reg", [("r1840", T("五年", "5 years")), ("r3670", T("十年", "10 years")), ("r9999", T("2006 年以来", "Since 2006"))]) + svg("reg", T("美国四大区居民电价", "Household prices in four US regions"), True, " tall"), "reg")
        pm = C["prices"]["month"]
        M, Yd = C["prices"]["m"], C["prices"]["y"]
        O = sorted((k for k in M if k != "US"), key=lambda k: -M[k][0])
        H += (f'<section class="mpx"><div class="sg" id="ps">' + "".join(f'<button type="button" data-v="{v}"{" class=on" if i == 0 else ""}>{t}</button>' for i, (v, t) in enumerate([("0", T("居民", "Homes")), ("2", T("商业", "Commercial")), ("4", T("工业", "Industrial")), ("yoy", T("居民电价涨幅", "Change, homes"))])) + "</div>"
              f'<h2 data-s="ps">{T("一张图看各州电价", "Prices state by state")}</h2><p class="sub">{T(f"{self.m(pm)}，美分一度。{self.st(O[0])}最贵，居民 {M[O[0]][0]:.1f} 美分；{self.st(O[-1])}最便宜，{M[O[-1]][0]:.1f} 美分。数据中心多选工业电价低的州：得克萨斯 {M["TX"][4]:.1f} 美分，加州 {M["CA"][4]:.1f} 美分。", f"Cents a kWh, {self.m(pm)}. {self.st(O[0])} is dearest at {M[O[0]][0]:.1f}¢ for homes, {self.st(O[-1])} cheapest at {M[O[-1]][0]:.1f}¢. Data centres go where industrial power is cheap: {M["TX"][4]:.1f}¢ in Texas, {M["CA"][4]:.1f}¢ in California.")}</p><div class="um" id="pm"></div><div class="ky" id="pk"></div>'
              f'<details class="all"><summary>{T("展开全部各州电价表", "Show the full table of states")}</summary>' + table([T("州", "State"), T("居民", "Homes"), T("一年涨跌", "1 year"), T("商业", "Commercial"), T("工业", "Industrial")], [[self.st(k), f"{M[k][0]:.1f}¢", pct((M[k][0] / M[k][1] - 1) * 100), f"{M[k][2]:.1f}¢", f"{M[k][4]:.1f}¢"] for k in O]) + "</details></section>")
        yo = sorted(((Yd[k][0] / Yd[k][1] - 1) * 100, k) for k in Yd if k != "US")
        usy = (Yd["US"][0] / Yd["US"][1] - 1) * 100
        top = yo[::-1][:10]
        n10 = int(pm[5:])
        mxy = top[0][0]
        H += sec(T(f"今年涨得最快的十个地方，{self.st(top[0][1])}涨了 {top[0][0]:.0f}%", f"The ten fastest risers: {self.st(top[0][1])} is up {top[0][0]:.0f}%"),
                 T(f"今年前 {n10} 个月平均，和去年同期比。全国平均涨 {usy:.1f}%。俄亥俄、弗吉尼亚、宾州和马里兰都在 PJM 电网里，容量拍卖的涨价已经进了账单。", f"The first {n10} months against the same months last year. The US average rose {usy:.1f}%. Ohio, Virginia, Pennsylvania and Maryland are all in the PJM grid, where dearer capacity has reached the bill."),
                 bars([(self.st(k), "", v / mxy, pct(v), "a", f"{Yd[k][0]:.1f}¢") for v, k in top], (T("州", "State"), "", T("涨幅", "Change"), T("均价", "Price"))), "yo", True)
        ch["yo"] = dict(t="rows", sub=T(f"居民电价，今年前 {n10} 个月和去年同期比", f"Household prices, first {n10} months against last year"), r=[dict(n=self.st(k), v=v / mxy, t=pct(v), s=f"{Yd[k][0]:.1f}¢", c="a") for v, k in top], o=dict(val=80, lab=160))
        # against all prices
        a, b = D["fred"]["cpi_e"], D["fred"]["cpi"]
        def idx(s0):  # noqa: E306
            x = [m for m in a if m >= s0 and m in b]
            return dict(x=[m + "-15" for m in x], s=[dict(n=T("全部物价", "All prices"), c="g", y=[round(b[m] / b[s0] * 100, 1) for m in x]), dict(n=T("电价", "Electricity"), c="a", y=[round(a[m] / a[s0] * 100, 1) for m in x], w=2.6)])
        A = {"y20": idx("2020-01"), "y00": idx("2000-01")}
        for k, w, we in (("y20", "2020 年 1 月", "January 2020"), ("y00", "2000 年 1 月", "January 2000")):
            e_, b_ = (A[k]["s"][i]["y"][-1] - 100 for i in (1, 0))
            A[k]["sub"] = T(f"{w}算作 100。电价涨了 {e_:.0f}%，全部物价涨了 {b_:.0f}%。" + ("放到 25 年看，电价其实没有跑赢物价，" + "快涨是最近几年的事。" if k == "y00" and e_ < b_ * 1.25 else ""), f"{we} is 100. Electricity is up {e_:.0f}%, all consumer prices {b_:.0f}%." + (" Over 25 years power has roughly kept pace; the sharp rise is recent." if k == "y00" and e_ < b_ * 1.25 else ""))
            A[k]["num"] = [pct(e_, 0), T("电价", "electricity"), T(f"从{w}起", f"since {we}")]
        alt["cp"] = A
        ch["cp"] = dict(t="line", f="n", **A["y20"])
        e_, b_ = (A["y20"]["s"][i]["y"][-1] - 100 for i in (1, 0))
        H += sec(T(f"2020 年以来，电价涨幅是物价的 {e_ / b_:.1f} 倍", f"Since 2020 power has risen {e_ / b_:.1f} times as much as prices overall"), A["y20"]["sub"], ctl("cp", [("y20", T("2020 年以来", "Since 2020")), ("y00", T("2000 年以来", "Since 2000"))]) + svg("cp", T("电价与物价", "Electricity and consumer prices"), True), "cp")
        # PJM: by the month the auction was held, which is when the price was set
        P = C["pjm"]["rows"]
        ch["pj"] = dict(t="cols", l=[self.T(f"{r[0][:4]}年{int(r[0][5:])}月", f"{dt.date(int(r[0][:4]), int(r[0][5:]), 1):%b %Y}") for r in P], f="d0", s=[dict(n=T("成交价", "Price"), c="s", y=[r[2] for r in P])], lab=30, notes=[T(f"买的是 {r[1]} 年度的容量", f"for delivery in {r[1]}") + (T("，顶到价格上限", ", at the price cap") if r[3] else "") for r in P],
                        sub=T("横轴是拍卖举行的月份，美元/兆瓦·天", "By month of auction, dollars per megawatt-day"), num=[f"${P[-1][2]:.0f}", T("最近一次", "latest"), self.m(P[-1][0])])
        H += sec(T(f"为“随时能发电”付的钱，三年涨到 {P[-1][2] / P[0][2]:.0f} 倍", f"The price of being on call is {P[-1][2] / P[0][2]:.0f} times what it was"),
                 T(f"PJM 管美国东部 13 个州的电网，弗吉尼亚的数据中心群就在里面。它提前拍卖以后年度的备用容量，电厂只要保证随时能发电就有钱拿，这笔钱最后摊进电费。{self.m(P[0][0])}那次每兆瓦·天 {P[0][2]:.0f} 美元，{self.m(P[-1][0])}是 {P[-1][2]:.0f} 美元。最近三次都顶到了规定的上限，没有上限的话会是 {C['pjm']['uncapped_2829']:.0f} 美元。",
                   f"PJM runs the grid in 13 eastern states, Virginia's data-centre cluster included. It auctions reserve capacity years ahead and pays plants to be available, a cost that ends up in bills. A megawatt-day fetched ${P[0][2]:.0f} in {self.m(P[0][0])} and ${P[-1][2]:.0f} in {self.m(P[-1][0])}. The last three auctions hit the price cap; without it the latest would have cleared at ${C['pjm']['uncapped_2829']:.0f}."),
                 svg("pj", T("PJM 容量拍卖价格", "PJM capacity auction prices"))
                 + table([T("拍卖时间", "Auction"), T("买哪一年的容量", "Delivery year"), T("成交价", "Price"), T("是否到上限", "At the cap")], [[self.m(r[0]), f"{r[1]}", f"${r[2]:.2f}", T("是", "Yes") if r[3] else T("否", "No")] for r in P]), "pj", True)
        # Europe
        E = D["ember"]["eur"]
        to = F["eu_to"]
        xs = [m for m in E["Germany"] if m >= "2019"]
        L = [("Germany", "a"), ("France", "s"), ("Spain", "p"), ("Norway", "v"), ("United Kingdom", "g")]
        ch["eu"] = dict(t="line", x=[m + "-15" for m in xs], f="eu", lo=0, rg=1110, s=[dict(n=self.ar(k), c=c, y=[E[k].get(m) for m in xs], w=2.6 if k == "Germany" else 2) for k, c in L], sub=T("批发电价，欧元/兆瓦时，每月平均", "Wholesale price, euros a MWh, monthly average"), num=[f"€{F['de']:.0f}", T("德国", "Germany"), self.m(to)])
        dg = (F["de"] / F["de1"] - 1) * 100
        rk = sorted(((v[to], k) for k, v in E.items() if v.get(to)), reverse=True)
        H += sec(T(f"欧洲：德国批发电价一年{'涨' if dg > 0 else '跌'}了 {abs(dg):.0f}%", f"Europe: German wholesale power is {'up' if dg > 0 else 'down'} {abs(dg):.0f}% in a year"),
                 T(f"{self.m(to)}德国平均 {F['de']:.0f} 欧元，相当于每度 {F['de'] / 1000:.2f} 欧元，去年同月 {F['de1']:.0f} 欧元。上一次高峰是 {self.m('2022-08')}的 {E['Germany']['2022-08']:.0f} 欧元。水电多的挪威平时便宜不少。这是批发价，居民电费还要加电网费和税。",
                   f"Germany averaged €{F['de']:.0f} a MWh in {self.m(to)}, against €{F['de1']:.0f} a year earlier. The last peak was €{E['Germany']['2022-08']:.0f} in August 2022. Norway, with its dams, is usually much cheaper. These are wholesale prices; homes also pay for grids and taxes."),
                 ctl("eu", [("r1110", T("三年", "3 years")), ("r9999", T("2019 年以来", "Since 2019"))]) + svg("eu", T("欧洲批发电价", "European wholesale prices"), True, " tall"), "eu")
        H += sec(T(f"欧洲各国，{self.m(to)}", f"Across Europe, {self.m(to)}"), "", bars([(self.ar(k), "", v / rk[0][0], f"€{v:.0f}", "s", pct((v / E[k][back(to, 12)] - 1) * 100, 0) if E[k].get(back(to, 12)) else "—") for v, k in rk], (T("国家", "Country"), "", T("每兆瓦时", "Per MWh"), T("同比", "1 year"))), "eb")
        ch["eb"] = dict(t="rows", sub=T(f"批发电价，欧元/兆瓦时，{self.m(to)}", f"Wholesale price, euros a MWh, {self.m(to)}"), r=[dict(n=self.ar(k), v=v / rk[0][0], t=f"€{v:.0f}", c="s") for v, k in rk], o=dict(val=80, lab=120))
        gs = D["fred"]["gas"]
        gx = [m for m in gs if m >= "2006"]
        gl = gx[-1]
        ch["gs"] = dict(t="line", x=[m + "-15" for m in gx], f="d", lo=0, rg=3670, s=[dict(n=T("天然气", "Natural gas"), c="a", y=[gs[m] for m in gx], fill=1, w=2.4)], sub=T("亨利港天然气，美元/百万英热", "Henry Hub gas, dollars per million BTU"), num=[f"${gs[gl]:.2f}", "Henry Hub", self.m(gl)])
        S = C["steo"]
        H += sec(T("天然气价格定了美国电价的底", "Gas sets the floor for US power"),
                 T(f"美国四成的电靠天然气，气价涨，批发电价跟着涨。{self.m(gl)}是 {gs[gl]:.2f} 美元，EIA 预计 2027 年平均 {S['hh']['2027']:.2f} 美元，比 2026 年低。同一份预测里，居民电价 2026 年 {S['res']['2026']} 美分，2027 年 {S['res']['2027']} 美分：气便宜了，账单还在涨，因为涨的是电网和容量。",
                   f"Gas makes 40% of US power, so wholesale prices follow it. It was ${gs[gl]:.2f} in {self.m(gl)}, and the EIA expects ${S['hh']['2027']:.2f} on average in 2027, less than in 2026. The same forecast has homes paying {S['res']['2026']}¢ in 2026 and {S['res']['2027']}¢ in 2027: gas gets cheaper, bills still rise, because grids and capacity cost more."),
                 ctl("gs", [("r3670", T("十年", "10 years")), ("r9999", T("2006 年以来", "Since 2006"))]) + svg("gs", T("天然气价格", "Natural gas price")), "gs", True)
        qas = [(T("美国现在一度电多少钱？", "What does a kWh cost in the US?"), T(f"居民平均 {F['p'] * 100:.1f} 美分（{self.m(F['pm'])}，城市平均）。工业用户便宜得多，{self.m(pm)}平均 {M['US'][4]:.1f} 美分。", f"Homes pay {F['p'] * 100:.1f}¢ on average ({self.m(F['pm'])}, city average). Industry pays far less: {M['US'][4]:.1f}¢ in {self.m(pm)}.")),
               (T("哪个州电价最便宜？", "Which state is cheapest?"), T(f"{self.m(pm)}居民电价最低的是{self.st(O[-1])}（{M[O[-1]][0]:.1f} 美分）、{self.st(O[-2])}（{M[O[-2]][0]:.1f}）和{self.st(O[-3])}（{M[O[-3]][0]:.1f}）。", f"In {self.m(pm)} the lowest household prices were in {self.st(O[-1])} ({M[O[-1]][0]:.1f}¢), {self.st(O[-2])} ({M[O[-2]][0]:.1f}¢) and {self.st(O[-3])} ({M[O[-3]][0]:.1f}¢).")),
               (T("电价还会涨吗？", "Will prices keep rising?"), T(f"EIA 预计 2027 年居民平均 {S['res']['2027']} 美分，比 2026 年多 {(S['res']['2027'] / S['res']['2026'] - 1) * 100:.1f}%。", f"The EIA expects {S['res']['2027']}¢ for homes in 2027, {(S['res']['2027'] / S['res']['2026'] - 1) * 100:.1f}% more than in 2026."))]
        H += faq(qas, self.zh) + self.end([(BASE + "demand.html", T("数据中心推高电价了吗", "Do data centres raise prices?")), (BASE + "mix.html", T("发电结构", "Energy mix"))], ("ember",))
        return self.write(BASE + "prices.html", T(f"美国各州电价和走势：居民、工业电价，欧洲批发电价（{self.m(F['pm'])}）", f"Electricity prices by US state and region, and Europe ({self.m(F['pm'])})"),
                          T(f"美国居民电价 {F['p'] * 100:.1f} 美分一度。四大区走势、50 个州地图、涨幅排行、PJM 容量拍卖、欧洲 12 国批发电价和天然气价格。", f"US homes pay {F['p'] * 100:.1f}¢ a kWh. Trends in four regions, a map of 50 states, the fastest risers, PJM capacity auctions, wholesale prices in 12 European countries and natural gas."),
                          H, qas, ch, alt, js=dict(st=te_asset("power_states"), nm=self.C["name" if self.zh else "ename"], pm=self.m(pm), pr={k: [*v, round((v[0] / v[1] - 1) * 100, 1)] for k, v in M.items()}))

    # ------------------------------------------------------------ energy mix
    def mix(self):
        T, F, C, D = self.T, self.F, self.C, self.D
        ch = {}
        L, Y = D["ember"]["last12"], D["ember"]["year"]
        u, up, to = F["us12"]["now"], F["us12"]["prev"], F["us12"]["to"]
        H = head(T("发电结构", "Energy mix"), self.says()["mix"][2], self.twh(u[0]), T(f"美国近 12 个月发电，到 {self.m(to)}", f"generated in the US, 12 months to {self.m(to)}"))
        US = Y["United States"]
        ys = [y for y in US if y >= "2001"]
        ch["mx"] = dict(t="cols", stack=1, f="tw", l=[*ys, T("近12月", "12 mo")], s=[dict(n=z if self.zh else e, c=c, y=[US[y][i + 1] for y in ys] + [u[i + 1]]) for i, (z, e, c) in enumerate(FN)], sub=T("美国每年发电量，按来源", "US generation a year, by source"))
        c0, c1 = US["2005"][2] / US["2005"][0] * 100, u[2] / u[0] * 100
        H += sec(T(f"二十年里，煤从 {c0:.0f}% 掉到 {c1:.0f}%，气顶了上来", f"In twenty years coal went from {c0:.0f}% to {c1:.0f}%, and gas took over"),
                 T(f"页岩气便宜，煤电厂大批退役。风电和光伏从几乎没有做到合计 {(u[5] + u[6]) / u[0] * 100:.0f}%。核电二十年没怎么变，一直在 {u[3] / u[0] * 100:.0f}% 上下。", f"Cheap shale gas closed coal plants in droves. Wind and solar went from almost nothing to {(u[5] + u[6]) / u[0] * 100:.0f}% together. Nuclear has barely moved, at about {u[3] / u[0] * 100:.0f}%."),
                 svg("mx", T("美国发电结构", "US generation by source"), True, " tall"), "mx")
        ch_ = [(u[i] - up[i], FN[i - 1]) for i in range(1, 8)]
        top = max(ch_, key=lambda q: q[0])
        dt_ = u[0] - up[0]
        low = min(ch_, key=lambda q: q[0])
        nf = lambda f: f[0] if self.zh else f[1].lower()  # noqa: E731
        ch["dl"] = dict(t="cols", f="tw", lab=40, l=[f[0 if self.zh else 1] for _, f in ch_], s=[dict(n=T("比前一年", "On the year"), c="v", y=[round(v, 1) for v, _ in ch_])], sub=T(f"近 12 个月比前 12 个月多发的电，到 {self.m(to)}", f"Change in the 12 months to {self.m(to)}"), num=[("+" if dt_ > 0 else "") + self.twh(dt_), T("合计", "in all"), ""])
        H += sec(T(f"新增的电，最多来自{nf(top[1])}", f"Most of the new power came from {nf(top[1])}"),
                 T(f"近 12 个月美国比前一年多发 {self.twh(dt_)}。{nf(top[1])}多了 {self.twh(top[0])}，{nf(low[1])}{'少' if low[0] < 0 else '多'}了 {self.twh(abs(low[0]))}。", f"The US made {self.twh(dt_)} more than the year before. {top[1][1]} added {self.twh(top[0])}; {nf(low[1])} {'lost' if low[0] < 0 else 'added'} {self.twh(abs(low[0]))}."),
                 svg("dl", T("各类电源的增减", "Change by source")), "dl", True)
        S = self.S
        H += (f'<section class="mpx"><div class="sg" id="ms">' + "".join(f'<button type="button" data-v="{i}"{" class=on" if i == 0 else ""}>{f[0 if self.zh else 1]}</button>' for i, f in enumerate(FN[:6])) + "</div>"
              f'<h2 data-s="ms">{T("每个州靠什么发电", "What each state runs on")}</h2><p class="sub">{T("颜色越亮，这种电在当地的占比越高。点上面的按钮换一种，把鼠标放到州上看完整构成。", "The brighter a state, the larger that source’s share. Pick a source above; hover over a state for its full mix.")}</p><div class="um" id="mm"></div><div class="ky" id="mk"></div></section>')
        big = sorted(S["mix"].items(), key=lambda q: -q[1][0])[:12]
        H += sec(T("发电最多的 12 个州", "The twelve largest producers"), T(f"{S['year']} 年，条里的数字是占比。得克萨斯一个州的发电量超过第二名{self.st(big[1][0])}的两倍。" if big[0][1][0] > 2 * big[1][1][0] else f"{S['year']} 年，条里的数字是占比。", f"In {S['year']}; figures in the bars are percentages." + (f" Texas makes more than twice as much as {self.st(big[1][0])}, the next largest." if big[0][1][0] > 2 * big[1][1][0] else "")),
                 self.stack([(self.st(k), "", [*v[1:], max(0, 100 - sum(v[1:]))], self.twh(v[0])) for k, v in big], T("各州发电结构", "Generation by state")), "sg")
        A = ["China", "United States", "EU", "India", "Japan", "Brazil", "Canada", "South Korea", "France", "Germany", "Taiwan (China)", "United Kingdom", "Australia", "Singapore", "World"]
        rows = [(self.ar(a), "", [v / L[a]["now"][0] * 100 for v in L[a]["now"][1:]], self.twh(L[a]["now"][0])) for a in A if a in L]
        cn = L["China"]
        H += sec(T("各国靠什么发电", "What countries run on"),
                 T(f"近 12 个月。中国煤电占 {cn['now'][2] / cn['now'][0] * 100:.0f}%，风光合计 {(cn['now'][5] + cn['now'][6]) / cn['now'][0] * 100:.0f}%，已经高过美国的 {(u[5] + u[6]) / u[0] * 100:.0f}%。法国七成靠核电，巴西和加拿大靠水，新加坡几乎全靠天然气。", f"The latest 12 months. China is {cn['now'][2] / cn['now'][0] * 100:.0f}% coal, with {(cn['now'][5] + cn['now'][6]) / cn['now'][0] * 100:.0f}% wind and solar, more than America's {(u[5] + u[6]) / u[0] * 100:.0f}%. France is about 70% nuclear, Brazil and Canada run on dams, Singapore almost wholly on gas."),
                 self.stack(rows, T("各国发电结构", "Generation by country")), "cy")
        W = [("China", "a"), ("United States", "s"), ("EU", "v"), ("India", "p")]
        yy = list(Y["China"])
        ch["wd"] = dict(t="line", yr=1, x=[f"{y}-01-01" for y in yy], f="tw", lo=0, s=[dict(n=self.ar(a), c=c, y=[Y[a].get(y, [None])[0] for y in yy], w=2.6 if a == "China" else 2.2) for a, c in W], sub=T("每年发电量", "Generation a year"), num=[self.twh(Y["China"][yy[-1]][0]), T("中国", "China"), yy[-1]])
        k = next(y for y in yy if Y["China"][y][0] > Y["United States"][y][0])
        cy, uy = Y["China"][yy[-1]][0], Y["United States"][yy[-1]][0]
        dc = cy - Y["China"][yy[-2]][0]
        H += sec(T(f"中国发电量是美国的 {cy / uy:.1f} 倍", f"China generates {cy / uy:.1f} times as much as America"),
                 T(f"{k} 年中国超过美国，之后差距越拉越大。{yy[-1]} 年中国一年新增 {self.twh(dc)}，相当于德国全年发电量的 {dc / Y['Germany'][yy[-1]][0] * 100:.0f}%。电的多少，决定了 AI 数据中心能建多快。", f"China passed the US in {k} and has pulled away since. In {yy[-1]} it added {self.twh(dc)}, {dc / Y['Germany'][yy[-1]][0] * 100:.0f}% of all the power Germany makes. Supply decides how fast AI data centres can be built."),
                 svg("wd", T("各国发电量", "Generation by country"), True, " tall"), "wd", True)
        cf = S["cf"]
        TY = [(2, T("全年不停，适合数据中心", "Runs all year, a natural match"), T("新建要很多年，造价高", "Slow and dear to build")), (0, T("要用就开，调节快", "Runs on demand, adjusts fast"), T("轮机排队到几年后，受气价影响", "Turbines sold out for years; exposed to gas prices")), (1, T("燃料便宜，能随时发", "Cheap fuel, runs on demand"), T("排放高，老厂在退役", "High emissions, ageing plants")),
              (4, T("建得快，电便宜", "Quick to build, cheap"), T("看风，离城市远，要拉线", "Depends on wind, far from cities")), (3, T("便宜，能调节", "Cheap and adjustable"), T("好地方已经建完，看降雨", "Best sites are taken; depends on rain")), (5, T("最快建成，最便宜", "Quickest and cheapest"), T("只有白天有，要配电池", "Daytime only, needs batteries"))]
        H += sec(T("同样 1 GW，实际发的电差几倍", "A gigawatt is not a gigawatt"), T(f"利用率是一年里实际发电占满负荷的比例，按 {S['year']} 年美国全部电厂计算。最后一列是要供满一座 1 GW 数据中心，得装多少。", f"The use rate is output as a share of running flat out all year, across all US plants in {S['year']}. The last column is what it takes to supply a 1 GW data centre."),
                 table([T("电源", "Source"), T("优点", "For"), T("缺点", "Against"), T("利用率", "Use rate"), T("供 1 GW 要装", "To supply 1 GW")], [[f'<i class="sw" style="background:{FN[i][2]}"></i>' + FN[i][0 if self.zh else 1], a, b, f"{cf[i]:.0f}%", f"{100 / cf[i]:.1f} GW"] for i, a, b in TY], 3), light=False)
        qas = [(T("美国的电主要来自什么？", "Where does US electricity come from?"), self.says()["mix"][2]),
               (T("中国和美国谁发电多？", "Does China or the US generate more?"), T(f"中国。{yy[-1]} 年中国 {self.twh(cy)}，美国 {self.twh(uy)}。", f"China: {self.twh(cy)} in {yy[-1]}, against {self.twh(uy)} in the US.")),
               (T("为什么数据中心喜欢核电？", "Why do data centres want nuclear?"), T(f"数据中心昼夜不停，核电一年有 {cf[2]:.0f}% 的时间在满发，又没有碳排放。缺点是新建太慢，所以大公司先抢现有的和能重启的核电站。", f"Data centres never stop, and reactors ran at {cf[2]:.0f}% of full output over the year, without carbon. New ones take too long, so companies first want existing plants and restarts."))]
        H += faq(qas, self.zh) + self.end([(BASE + "supply.html", T("新增供给", "New supply")), (BASE + "prices.html", T("各州电价", "Prices by state"))], ("ember",))
        fu = self.fuels()
        return self.write(BASE + "mix.html", T("发电结构：美国各州和各国的天然气、煤、核电、风电、光伏占比", "Energy mix: gas, coal, nuclear, wind and solar by US state and country"),
                          T(f"美国近一年发电 {self.twh(u[0])}，天然气占 {u[1] / u[0] * 100:.0f}%。50 个州的发电来源地图，15 个国家和地区对比，以及各类电源的利用率。", f"The US generated {self.twh(u[0])} in the past year, {u[1] / u[0] * 100:.0f}% from gas. A map of what each state runs on, 15 countries compared, and how hard each kind of plant works."),
                          H, qas, ch, js=dict(st=te_asset("power_states"), nm=self.C["name" if self.zh else "ename"], fuel=fu, stk={"sg": [[r[0], r[2], r[3]] for r in [(self.st(k), "", [*v[1:], max(0, 100 - sum(v[1:]))], self.twh(v[0])) for k, v in big]], "cy": [[r[0], [round(x, 1) for x in r[2]], r[3]] for r in rows]}, stt={"sg": T(f"{S['year']} 年，各来源占比", f"Share by source, {S['year']}"), "cy": T("近 12 个月，各来源占比", "Share by source, latest 12 months")}))

    # ------------------------------------------------------------ data centres
    def datacenters(self):
        T, F, C = self.T, self.F, self.C
        ch = {}
        i28 = F["i28"]
        H = head(T("数据中心", "Data centres"), self.says()["datacenters"][2], f"{F['now'] / 1000:.1f} GW", T(f"{F['n']} 座大型 AI 数据中心，{self.day(self.now)}", f"{F['n']} large AI data centres, {self.day(self.now)}"))
        cap = C["epri"]["cap"]
        H += (f'<section class="mpx tp"><div class="sg" id="ds"><button type="button" data-v="0" class="on">{T("现在", "Now")}</button><button type="button" data-v="1">{T("2028 年底", "End of 2028")}</button></div><h2 data-s="ds">{T("数据中心都建在哪", "Where they are")}</h2>'
              f'<p class="sub">{T("圆圈是一座座 AI 数据中心，面积代表功率。底色是全州所有数据中心的容量，含普通机房。", "Each circle is an AI data centre, its area the power it draws. The shading is all data-centre capacity in the state, ordinary ones included.")}</p><div class="um" id="dm"></div><div class="ky" id="dk"></div></section>')
        k = next(i for i, q in enumerate(self.q) if q >= self.now)
        t = F["tot"]
        n0 = k + ((dt.date.fromisoformat(self.q[k]) - dt.date.fromisoformat(self.now)).days < 45)  # skip a quarter end only days away
        x = [*self.q[:k], self.now, *self.q[n0:]]
        ch["gw"] = dict(t="line", x=x, f="gw", lo=0, s=[dict(n=T("已建成", "Built"), c="p", y=[round(v / 1000, 2) for v in t[:k]] + [round(F["now"] / 1000, 2)] + [None] * (len(t) - n0), fill=1, w=2.8), dict(n=T("按公布的工程进度", "On announced plans"), c="p", y=[None] * k + [round(F["now"] / 1000, 2)] + [round(v / 1000, 2) for v in t[n0:]], dash=1, w=2.4)],
                        sub=T(f"{F['n']} 座大型 AI 数据中心总功率", f"Power drawn by {F['n']} large AI data centres"), num=[f"{F['now'] / 1000:.1f} GW", T("现在", "now"), self.day(self.now, True)])
        i22 = self.q.index("2023-12-31")
        H += sec(T(f"三年从 {t[i22] / 1000:.1f} GW 到 {F['now'] / 1000:.0f} GW，后面两年还要翻一倍多" if F["y28"] > 2 * F["now"] else f"从 {t[i22] / 1000:.1f} GW 到 {F['now'] / 1000:.0f} GW，还在涨", f"From {t[i22] / 1000:.1f} GW to {F['now'] / 1000:.0f} GW in three years, with more than as much again to come" if F["y28"] > 2 * F["now"] else f"From {t[i22] / 1000:.1f} GW to {F['now'] / 1000:.0f} GW and rising"),
                 T(f"2023 年底只有 {t[i22] / 1000:.1f} GW，约一台半大型核电机组。现在是 {F['now'] / 1000:.1f} GW。虚线按各家公布的工程进度推算，工程常常延期，电也未必跟得上，当作上限看更稳妥。2028 年以后变平，是因为更远的项目还没公布，不代表停建。" if 1.4 < t[i22] / 1000 < 1.8 else f"2023 年底是 {t[i22] / 1000:.1f} GW，现在是 {F['now'] / 1000:.1f} GW。虚线按各家公布的工程进度推算，工程常常延期，当作上限看更稳妥。2028 年以后变平，是因为更远的项目还没公布，不代表停建。",
                   f"At the end of 2023 it was {t[i22] / 1000:.1f} GW; now it is {F['now'] / 1000:.1f} GW. The dashed line follows announced building schedules, which often slip, so treat it as a ceiling. It flattens after 2028 because later projects have not been announced."),
                 svg("gw", T("AI 数据中心总功率", "Power of AI data centres"), True, " tall"), "gw", True)
        top = sorted(cap.items(), key=lambda q: -q[1][1])[:12]
        mx = top[0][1][1]
        E = C["epri"]
        H += sec(T(f"按州看：弗吉尼亚第一，得克萨斯第二", "By state: Virginia first, Texas second"),
                 T(f"全部数据中心，不只 AI。2024 年全国约 {E['us'][0] / 1000:.0f} GW，2030 年中间情形 {E['us'][1] / 1000:.0f} GW。印第安纳和俄亥俄是新的聚集地：有地、有电、离东部用户近。", f"All data centres, not only AI. The US had about {E['us'][0] / 1000:.0f} GW in 2024 and may have {E['us'][1] / 1000:.0f} GW by 2030 in the middle case. Indiana and Ohio are the new clusters: they have land, power and nearby users."),
                 self.pairs([(self.st(c), v[0] / mx, v[1] / mx, self.gw(v[0]), self.gw(v[1])) for c, v in top], ("2024", T("2030 预计", "2030 forecast"))), "bs")
        ch["bs"] = dict(t="rows", sub=T("全部数据中心容量，2030 年中间情形", "All data-centre capacity, 2030 middle case"), r=[dict(n=self.st(c), v=v[1] / mx, t=self.gw(v[1]), s=T(f"2024 年 {self.gw(v[0])}", f"{self.gw(v[0])} in 2024"), c="p") for c, v in top], o=dict(val=90, lab=170))
        own = {}
        for s in self.sites:
            u = [z.strip() for z in (s["o"] or "").split(",") if z.strip()]
            if u:
                a = own.setdefault(u[0], [0, 0, 0])
                a[0] += s["now"]
                a[1] += s["q"][i28]
                a[2] += 1
        ow = sorted(own.items(), key=lambda q: -q[1][0])[:9]
        mo = max(v[1] for _, v in ow)
        none = sum(s["now"] for s in self.sites if not s["o"])
        H += sec(T(f"按业主看：{self.who(ow[0][0])}和{self.who(ow[1][0])}最多", f"By owner: {ow[0][0]} and {ow[1][0]} lead"), T(f"只算自己持有的，租来的算在房东名下。另有 {none / 1000:.1f} GW 的业主没有公开。", f"Counted by who owns the building, not who rents it. Owners of another {none / 1000:.1f} GW are not public."),
                 self.pairs([(f"{self.who(o)}<small>{T(f'{v[2]} 座', f'{v[2]} sites')}</small>", v[0] / mo, v[1] / mo, self.gw(v[0]), self.gw(v[1])) for o, v in ow], (T("现在", "Now"), T("2028 年底", "End of 2028"))), "ow")
        ch["ow"] = dict(t="rows", sub=T("大型 AI 数据中心，现在的功率", "Large AI data centres, power now"), r=[dict(n=self.who(o), v=v[0] / ow[0][1][0], t=self.gw(v[0]), s=T(f"2028 年底 {self.gw(v[1])}", f"{self.gw(v[1])} by 2028"), c="p") for o, v in ow], o=dict(val=90, lab=190))
        ab = {}
        for s in self.sites:
            if s["c"] != "United States":
                a = ab.setdefault(s["c"], [0, 0])
                a[0] += s["now"]
                a[1] += 1
        al = sorted(ab.items(), key=lambda q: -q[1][0])
        al = [q for q in al if q[1][0]]
        nm = lambda c: C["cn"].get(c, c) if self.zh else c  # noqa: E731
        H += (f'<section class="mpx"><h2 data-s="wm">{T("美国以外", "Outside the US")}</h2><p class="sub">{T(f"能查到的大型 AI 站点里，美国占 {F['us_now'] / F['now'] * 100:.0f}%。其次是" + "、".join(f"{nm(c)} {self.gw(v[0])}" for c, v in al[:3]) + "。中国很多项目不公开，实际会更多。", f"The US has {F['us_now'] / F['now'] * 100:.0f}% of the large AI sites that can be traced. Next come " + ", ".join(f"{c} with {self.gw(v[0])}" for c, v in al[:3]) + ". Many Chinese projects are not disclosed, so its true figure is higher.")}</p><div class="um wd" id="wm"></div></section>')
        S = [s for s in self.sites if s["now"] or s["q"][i28]]
        bt = sorted(S, key=lambda s: -s["q"][i28])[:25]
        H += sec(T("最大的 25 座", "The 25 largest"), T("按 2028 年底的计划功率从大到小。", "By planned power at the end of 2028."),
                 table([T("名称", "Name"), T("地点", "Place"), T("使用方", "Used by"), T("现在", "Now"), T("2028 年底", "End of 2028")], [[esc(s["n"]), self.st(s["st"]), esc(self.who(s["u"] or s["o"])) or "—", self.gw(s["now"]) if s["now"] else T("在建", "Building"), self.gw(s["q"][i28])] for s in bt], 3), "big", True)
        ch["big"] = dict(t="rows", sub=T("2028 年底计划功率", "Planned power, end of 2028"), r=[dict(n=s["n"], v=s["q"][i28] / bt[0]["q"][i28], t=self.gw(s["q"][i28]), s=T("现在 ", "Now ") + (self.gw(s["now"]) if s["now"] else T("在建", "building")), c="p") for s in bt[:12]], o=dict(val=90, lab=250))
        b0 = max(self.sites, key=lambda s: s["now"])
        qas = [(T("现在最大的 AI 数据中心是哪座？", "Which AI data centre is largest now?"), T(f"{b0['n']}，在{self.st(b0['st'])}，功率约 {self.gw(b0['now'])}。按计划，2028 年底最大的会是 {bt[0]['n']}，{self.gw(bt[0]['q'][i28])}。", f"{b0['n']} in {self.st(b0['st'])}, at about {self.gw(b0['now'])}. On current plans {bt[0]['n']} will be largest by the end of 2028, at {self.gw(bt[0]['q'][i28])}.")),
               (T("为什么都建在弗吉尼亚？", "Why Virginia?"), T("北弗吉尼亚九十年代就是互联网骨干的交汇点，光纤密、税收优惠多、早年电价低，云厂商跟着聚集。现在那里的电网排队太久，新项目转向俄亥俄、印第安纳和得克萨斯。", "Northern Virginia was an internet crossroads in the 1990s, with dense fibre, tax breaks and once-cheap power, and the clouds followed. Grid queues there are now long, so new projects go to Ohio, Indiana and Texas.")),
               (T("这些功率包含散热吗？", "Do these figures include cooling?"), T("AI 站点的功率是整座设施的用电，含散热和配电损耗。按州统计的是服务器设备的铭牌容量，通常不会同时用满。", "Power at the AI sites is for the whole facility, cooling included. State totals are the rated capacity of the computing equipment, which rarely all runs at once."))]
        H += faq(qas, self.zh) + self.end([(BASE + "demand.html", T("数据中心用多少电", "How much power they use")), ("/industry/ai/", T("AI 算力", "AI compute"))], ("epoch", "epri"))
        return self.write(BASE + "datacenters.html", T(f"AI 数据中心分布地图：{F['n']} 座站点的位置、功率和业主", f"AI data centre map: {F['n']} sites, their power and owners"),
                          T(f"{F['n']} 座大型 AI 数据中心现在约 {F['now'] / 1000:.0f} GW，按计划 2028 年底 {F['y28'] / 1000:.0f} GW。分布地图，按州、按公司排名，最大的 25 座和建设进度。", f"{F['n']} large AI data centres draw about {F['now'] / 1000:.0f} GW and plan {F['y28'] / 1000:.0f} GW by the end of 2028. Maps, rankings by state and owner, and the 25 largest."),
                          H, qas, ch, js=dict(st=te_asset("power_states"), nm=self.C["name" if self.zh else "ename"], q=self.q, i28=i28, dc=self.dots(), cap=cap, day=self.now))

    def pairs(self, rows, hd):
        """Two bars to a name, before and after."""
        h = f'<div class="lg"><span><i style="background:var(--cv)"></i>{hd[0]}</span><span><i style="background:var(--cp)"></i>{hd[1]}</span></div><div class="pr">'
        for n, a, b, x, y in rows:
            h += f'<div><span>{n}</span><div><i class="c-v" style="width:{max(.4, a * 100):.1f}%"></i><em>{x}</em></div><div><i class="c-p" style="width:{max(.4, b * 100):.1f}%"></i><em>{y}</em></div></div>'
        return h + "</div>"

    # ------------------------------------------------------------ demand
    def demand(self):
        T, F, C = self.T, self.F, self.C
        ch = {}
        E, I, SA = C["epri"], C["iea"], C["sales"]
        H = head(T("用电影响", "Demand"), self.says()["demand"][2], self.twh(E["twh"][0]), T("美国数据中心一年用电，2024 年", "used by US data centres in 2024"))
        lb = C["lbnl"]["points"]
        ch["tw"] = dict(t="cols", f="tw", lab=40, hot=3, l=["2014", "2023", "2024", T("2030 低", "2030 low"), T("2030 中", "2030 mid"), T("2030 高", "2030 high")], s=[dict(n=T("用电量", "Use"), c="p", y=[lb[0][1], lb[1][1], *E["twh"]])], sub=T("美国数据中心一年的用电量，浅色是预测", "Electricity used by US data centres a year; lighter bars are forecasts"), num=[self.twh(E["twh"][2]), T("2030 年中间情形", "2030, middle case"), ""])
        H += sec(T(f"六年里可能变成 {E['twh'][1] / E['twh'][0]:.0f} 到 {E['twh'][3] / E['twh'][0]:.0f} 倍", f"Two to four times as much within six years"),
                 T(f"2024 年美国数据中心用电 {self.twh(E['twh'][0])}，占全国 4%–5%。2030 年占到 {E['share_us'][1]}%、{E['share_us'][2]}% 还是 {E['share_us'][3]}%，差别在于公布的项目有多少真能建成通电。全球 2025 年约 {self.twh(I['y2025'])}，2030 年约 {self.twh(I['y2030'])}，占 {I['share2030']}%。",
                   f"US data centres used {self.twh(E['twh'][0])} in 2024, 4–5% of the total. Whether 2030 brings {E['share_us'][1]}%, {E['share_us'][2]}% or {E['share_us'][3]}% depends on how many announced projects get built and connected. Worldwide it was about {self.twh(I['y2025'])} in 2025 and may be {self.twh(I['y2030'])}, or {I['share2030']}%, by 2030."),
                 svg("tw", T("美国数据中心用电", "Electricity used by US data centres"), False, " tall"), "tw")
        s = sorted(E["share"].items(), key=lambda q: -q[1][2])[:14]
        H += sec(T("弗吉尼亚四分之一的电给了数据中心，2030 年可能到一半", "A quarter of Virginia's power goes to data centres; by 2030 perhaps half"), T("数据中心占全州用电的比例，2030 年是中间情形。印第安纳变化最大，现在几乎没有，几年后可能超过五分之一。", "Data centres' share of each state's electricity; 2030 is the middle case. Indiana changes most, from almost none to over a fifth."),
                 self.pairs([(self.st(k), v[0] / 60, v[2] / 60, T(f"约 {v[0]}%", f"about {v[0]}%"), T(f"约 {v[2]}%", f"about {v[2]}%")) for k, v in s], ("2024", T("2030 预计", "2030 forecast"))), "sh", True)
        ch["sh"] = dict(t="rows", sub=T("数据中心占全州用电，2030 年中间情形", "Share of state electricity, 2030 middle case"), r=[dict(n=self.st(k), v=v[2] / 55, t=f"{v[2]}%", s=T(f"2024 年约 {v[0]}%", f"about {v[0]}% in 2024"), c="p") for k, v in s], o=dict(val=70, lab=170))
        r, (h1, n1), (l1, n2) = F["corr"], F["hi"], F["lo"]
        weak = abs(r) < .2
        H += (f'<section class="mpx"><h2 data-s="sc">{T("数据中心多的州，电价涨得更快吗？没有" if weak and h1 <= l1 + .5 else "数据中心多的州，电价涨得更快吗？", "Do prices rise faster where data centres cluster? No" if weak and h1 <= l1 + .5 else "Do prices rise faster where data centres cluster?")}</h2>'
              f'<p class="sub">{T(f"数据中心占用电 5% 以上的 {n1} 个州，今年居民电价平均涨 {h1:.1f}%；其他 {n2} 个州平均涨 {l1:.1f}%。两者的相关系数是 {r:.2f}，接近零。电网成本、天气、气价和各州定价规则的影响更大。但在 PJM 这样共享容量市场的地区，弗吉尼亚的需求会推高邻州的账单，按州比较看不出这一层。", f"In the {n1} states where data centres take 5% or more of the power, household prices rose {h1:.1f}% this year; in the other {n2} they rose {l1:.1f}%. The correlation is {r:.2f}, close to nil. Grid costs, weather, gas and state rules matter more. In a shared market such as PJM, though, demand in Virginia raises bills next door, which a state-by-state view cannot show.").replace("-0.0", "−0.0").replace("-0.", "−0.")}</p><svg class="ch tall" id="sc" role="img" aria-label="{T("数据中心占比与电价涨幅", "Data-centre share and price change")}"></svg></section>')
        dv = sorted(SA["div"], key=lambda d: -(d[6] - d[4]))
        z = 0 if self.zh else 1
        mx = dv[0][6] - dv[0][4]
        c5, c7 = SA["com"][0], SA["com"][2]
        H += sec(T(f"新增用电最多的是{dv[0][0]}和{dv[1][0]}", f"The most new demand is in the {dv[0][1]} and {dv[1][1]} regions"),
                 T(f"EIA 预计 2025 到 2027 年全美售电增加 {(SA['all'][2] / SA['all'][0] - 1) * 100:.1f}%。居民只增加 {(SA['res'][2] / SA['res'][0] - 1) * 100:.1f}%，商业增加 {(c7 / c5 - 1) * 100:.1f}%，数据中心就算在商业里。", f"The EIA expects US sales to grow {(SA['all'][2] / SA['all'][0] - 1) * 100:.1f}% from 2025 to 2027: {(SA['res'][2] / SA['res'][0] - 1) * 100:.1f}% for homes but {(c7 / c5 - 1) * 100:.1f}% for commercial users, which is where data centres are counted."),
                 bars([(d[z], d[2 + z], max(0, d[6] - d[4]) / mx, "+" + self.twh(d[6] - d[4]), "a", pct((d[6] / d[4] - 1) * 100)) for d in dv], (T("地区", "Region"), "", T("两年新增", "Added in 2 years"), T("增幅", "Growth"))), "dv")
        ch["dv"] = dict(t="rows", sub=T("2025 到 2027 年新增用电，EIA 预测", "Added demand, 2025 to 2027, EIA forecast"), r=[dict(n=d[z], v=max(0, d[6] - d[4]) / mx, t="+" + self.twh(d[6] - d[4]), s=pct((d[6] / d[4] - 1) * 100), c="a") for d in dv], o=dict(val=110, lab=190))
        G = C["grid"]
        Q = G["ercot"]
        ch["er"] = dict(t="cols", f="gw", lab=40, l=[self.T(f"{m[:4]}年{int(m[5:])}月", f"{dt.date(int(m[:4]), int(m[5:]), 1):%b %Y}") for m, _ in Q["queue"]], s=[dict(n=T("排队申请", "Requests"), c="s", y=[v for _, v in Q["queue"]])], sub=T("得州电网收到的大用户接入申请", "Large-user requests to connect to the Texas grid"), num=[f"{Q['queue'][-1][1]} GW", T("排队", "in the queue"), self.m(Q["queue"][-1][0])])
        H += sec(T(f"得州排队的申请有 {Q['queue'][-1][1]} GW，是历史最高用电的 {Q['queue'][-1][1] / Q['peak']:.0f} 倍，大半不会建成", f"Texas has {Q['queue'][-1][1]} GW asking to connect, {Q['queue'][-1][1] / Q['peak']:.0f} times its record demand. Most will never be built"),
                 T(f"接近九成是数据中心，很多是同一家公司在几个地方同时占位。得州电网 12 月清点了 {Q['n']} 个较确定的项目，共 {Q['firm']} GW，其中三分之二还没有签约客户。看需求，看签约和开工，别看排队数字。", f"Close to nine tenths are data centres, and many are the same company holding places in several spots. In December the grid operator counted {Q['n']} firmer projects with {Q['firm']} GW, two thirds without a customer under contract. Contracts and construction tell you about demand; the queue does not."),
                 svg("er", T("得州大用户申请", "Texas large-load requests")), "er", True)
        PJ = G["pjm"]
        H += sec(T(f"美国东部：到 2036 年，用电高峰要多出 {PJ['y'][2][1] - PJ['y'][1][1]:.0f} GW", f"The eastern US: {PJ['y'][2][1] - PJ['y'][1][1]:.0f} GW more at the peak by 2036"),
                 T(f"PJM 预计夏季最高用电从 2027 年的 {PJ['y'][1][1]:.0f} GW 涨到 2036 年的 {PJ['y'][2][1]:.0f} GW，每年 {PJ['g']}%。五年前它预测的是每年 {PJ['g21']}%。弗吉尼亚所在的道明尼电网，2025 年夏季高峰比 2019 年高 {C['dominion']['since19']}%。", f"PJM sees its summer peak going from {PJ['y'][1][1]:.0f} GW in 2027 to {PJ['y'][2][1]:.0f} GW in 2036, {PJ['g']}% a year. Five years ago it forecast {PJ['g21']}%. In Dominion's zone in Virginia the 2025 summer peak was {C['dominion']['since19']}% above 2019."),
                 tiles([(T("历史最高，2006 年", "Record, 2006"), f"{PJ['y'][0][1]:.0f} GW", T("近二十年没再破过", "unbroken for almost 20 years"), ""), (T("2027 年预计", "2027 forecast"), f"{PJ['y'][1][1]:.0f} GW", T("比一年前的预测下调 2.3%", "2.3% below last year's forecast"), ""), (T("2036 年预计", "2036 forecast"), f"{PJ['y'][2][1]:.0f} GW", T("主要来自数据中心", "mostly data centres"), ""), (T("2046 年预计", "2046 forecast"), f"{PJ['y'][3][1]:.0f} GW", T(f"比 2027 年多 {PJ['y'][3][1] - PJ['y'][1][1]:.0f} GW", f"{PJ['y'][3][1] - PJ['y'][1][1]:.0f} GW more than in 2027"), "")]))
        cn = C["china"]
        H += sec(T(f"中国：数据中心用电一年涨 {cn['dcg']:.0f}%，占比还只有 {cn['dc'] / cn['total'] * 100:.0f}%", f"China: data-centre use is up {cn['dcg']:.0f}% but still {cn['dc'] / cn['total'] * 100:.0f}% of the total"),
                 T(f"2026 年前 11 个月，全国用电 {cn['total'] / 10000:.2f} 万亿度，增长 {cn['g']}%。互联网数据服务用电 {cn['dc']:,} 亿度，增长 {cn['dcg']}%；充电换电用了 {cn['ev']:,} 亿度，增长 {cn['evg']}%，比数据中心还多。", f"China used {cn['total'] / 10:,.0f} TWh in the first 11 months of 2026, up {cn['g']}%. Internet data services took {cn['dc'] / 10:.0f} TWh, up {cn['dcg']}%. Charging electric vehicles took more: {cn['ev'] / 10:.0f} TWh, up {cn['evg']}%."),
                 tiles([(T("全社会用电", "All use"), T(f"{cn['total'] / 10000:.2f} 万亿度", f"{cn['total'] / 10:,.0f} TWh"), T(f"同比 +{cn['g']}%", f"+{cn['g']}% on the year"), ""), (T("充电换电", "Vehicle charging"), T(f"{cn['ev']:,} 亿度", f"{cn['ev'] / 10:.0f} TWh"), T(f"同比 +{cn['evg']}%", f"+{cn['evg']}% on the year"), ""), (T("互联网数据服务", "Internet data services"), T(f"{cn['dc']:,} 亿度", f"{cn['dc'] / 10:.0f} TWh"), T(f"同比 +{cn['dcg']}%", f"+{cn['dcg']}% on the year"), "")]).replace('class="nw"', 'class="nw n3"'), light=True)
        ops = "".join(f'<option value="{k}"{" selected" if k == "VA" else ""}>{self.st(k)}</option>' for k in sorted(C["use"], key=lambda k: self.st(k) if not self.zh else -C["use"][k]))
        H += (f'<section id="cal"><h2 data-s="cal">{T("算一算：一座数据中心要多少电", "Work it out: what one data centre takes")}</h2><div class="cq"><div><div class="kn"><label for="cm">{T("功率", "Power")}</label><b class="n" id="cmv"></b><input type="range" class="rg" id="cm" min="0" max="100" value="60"></div>'
              f'<div class="kn"><label for="cu">{T("平均负荷", "Average load")}</label><b class="n" id="cuv"></b><input type="range" class="rg" id="cu" min="30" max="100" value="80"></div><div class="kn"><label for="cs">{T("建在", "Built in")}</label><select id="cs">{ops}</select></div></div><div class="cr2" id="cr"></div></div></section>')
        pol = [e for e in C["events"] if e[0] in ("2026-12-21", "2026-12-15", "2026-12-11", "2026-09-29")]
        H += sec(T("谁来付这笔钱，各地正在定规矩", "Who pays: the rules are being written"), T("监管的方向是一致的：让数据中心自己承担接入和备用的成本，别摊给居民。", "Regulators lean the same way: make data centres carry the cost of connection and reserves, not households."), '<ol class="nws">' + "".join(f'<li><time>{self.day(e[0])}</time><p>{e[1] if self.zh else e[2]} <a href="{e[3]}" target="_blank" rel="noopener">{T("原文", "Source")}</a></p></li>' for e in pol) + "</ol>", light=True)
        qas = [(T("数据中心用多少电？", "How much electricity do data centres use?"), T(f"美国 2024 年约 {self.twh(E['twh'][0])}，占 4%–5%；全球 2025 年约 {self.twh(I['y2025'])}。", f"About {self.twh(E['twh'][0])} in the US in 2024, 4–5% of the total, and about {self.twh(I['y2025'])} worldwide in 2025.")),
               (T("数据中心会让我的电费上涨吗？", "Will data centres raise my bill?"), T("看你在哪。在 PJM 覆盖的东部各州，需求上升已经推高容量费，并进了账单。在很多别的州，数据中心摊薄了电网的固定成本，涨价主要来自电网改造、天气和燃料。", "It depends where you live. In the eastern PJM states rising demand has pushed up capacity charges, which are on the bill. In many others data centres spread the grid's fixed costs, and increases come mainly from grid upgrades, weather and fuel.")),
               (T("哪个州数据中心用电占比最高？", "Which state has the highest share?"), T("弗吉尼亚，约四分之一。其次是俄勒冈、艾奥瓦、内布拉斯加和内华达，都超过一成。", "Virginia, at about a quarter. Oregon, Iowa, Nebraska and Nevada follow, all above a tenth."))]
        H += faq(qas, self.zh) + self.end([(BASE + "datacenters.html", T("数据中心分布", "Where they are")), (BASE + "supply.html", T("新增供给", "New supply")), (BASE + "prices.html", T("各州电价", "Prices by state"))], ("epri",))
        return self.write(BASE + "demand.html", T("数据中心用多少电：占比、对电价的影响和各州排名", "How much power data centres use, and what it does to prices"),
                          T(f"美国数据中心一年用电 {self.twh(E['twh'][0])}，占 4%–5%，2030 年可能到 {E['share_us'][3]}%。各州占比、和电价涨幅的关系、得州与 PJM 的需求预测，附计算器。", f"US data centres use {self.twh(E['twh'][0])} a year, 4–5% of the total and perhaps {E['share_us'][3]}% by 2030. Shares by state, the link with prices, forecasts for Texas and PJM, and a calculator."),
                          H, qas, ch, js=dict(sc=[[r[0], self.st(r[0]), r[1], r[2]] for r in F["sc"]], use=C["use"], ind={k: v[4] for k, v in C["prices"]["m"].items()}, nm=self.C["name" if self.zh else "ename"], cf=self.S["cf"], pm=self.m(C["prices"]["month"])))

    # ------------------------------------------------------------ supply
    def supply(self):
        T, F, C, D = self.T, self.F, self.C, self.D
        ch, alt = {}, {}
        A = C["add"]
        cf = self.S["cf"]
        H = head(T("供给与设备", "New supply"), self.says()["supply"][2], f"{A['total'][1]} GW", T("美国 2026 年计划新增装机", "of new US capacity planned for 2026"))
        NM = {"solar": (T("光伏", "Solar"), "a"), "storage": (T("电池储能", "Batteries"), "p"), "wind": (T("风电", "Wind"), "s"), "gas": (T("天然气", "Gas"), "v")}
        nt = {"solar": T("四成在得克萨斯", "40% of it in Texas"), "storage": T("一半以上在得克萨斯", "over half in Texas"), "wind": T("是去年的两倍多", "more than double last year"), "gas": T("得州、俄克拉何马、俄亥俄等五州占八成", "over 80% in five states")}
        r = A["rows"]
        firm = r[0][2] * cf[5] / 100 + r[2][2] * cf[4] / 100
        H += sec(T("新增最多的是光伏和电池", "Mostly solar and batteries"),
                 T(f"计划 {A['total'][1]} GW，2025 年实际完成 {A['total'][0]} GW。光伏只在白天发电，按全年平均利用率算，新增的光伏和风电一共相当于约 {firm:.0f} GW 不停机的电。电池自己不发电，只是把中午的电挪到晚上。", f"{A['total'][1]} GW is planned, after {A['total'][0]} GW built in 2025. Solar works by day only: at average use rates the new solar and wind together equal about {firm:.0f} GW running round the clock. Batteries make no power; they move midday's to the evening."),
                 bars([(NM[k][0], nt[k], b / r[0][2], f"{b:g} GW", NM[k][1], f"{a:g} GW" if a else "—") for k, a, b in r], (T("类型", "Type"), "", T("2026 计划", "2026 plan"), T("2025 实际", "2025 actual"))), "ad")
        ch["ad"] = dict(t="rows", sub=T("美国 2026 年计划新增装机", "US capacity planned for 2026"), r=[dict(n=NM[k][0], v=b / r[0][2], t=f"{b:g} GW", s=nt[k], c=NM[k][1]) for k, a, b in r], o=dict(val=90, lab=210))
        g = C["gev"]
        tb = C["turb"]
        H += sec(T(f"想要燃气轮机，三大厂手上共有约 {sum(t[1] for t in tb)} GW 在排队", f"Want a gas turbine? The big three have about {sum(t[1] for t in tb)} GW in line"),
                 T(f"全世界的重型燃气轮机主要由三家造。GE Vernova 三季度从 {g['gw_q2']} GW 增加到 {g['gw_q3']} GW，预计年底至少 {g['gw_target_2026']} GW。西门子能源 2028 财年以前已经订满，2029、2030 年的位置也在快速减少。", f"Three companies make most of the world's heavy gas turbines. GE Vernova went from {g['gw_q2']} to {g['gw_q3']} GW in the third quarter and expects at least {g['gw_target_2026']} by year end. Siemens Energy is booked out until its 2028 fiscal year, with 2029 and 2030 filling fast."),
                 bars([(esc({"Siemens Energy": T("西门子能源", "Siemens Energy"), "Mitsubishi Heavy": T("三菱重工", "Mitsubishi Heavy")}.get(t[0], t[0])), {"GE Vernova": T("订单加预留的位置", "orders and reserved slots"), "Siemens Energy": T(f"其中正式订单 {tb[1][3]} GW", f"{tb[1][3]} GW of it firm orders"), "Mitsubishi Heavy": T("大型燃机订单", "large turbines, orders only")}[t[0]], t[1] / tb[0][1], f"{t[1]} GW", "a") for t in tb]) + f'<p class="nt">{T("三家口径不同，截至 2026 年 9 月底。", "The three count differently. End of September 2026.")}</p>', "tu", True)
        ch["tu"] = dict(t="rows", sub=T("燃气轮机订单和预留，2026 年 9 月底", "Gas turbine orders and reservations, end of September 2026"), r=[dict(n=t[0], v=t[1] / tb[0][1], t=f"{t[1]} GW", c="a") for t in tb], o=dict(val=90, lab=190))
        z = self.zh
        H += sec(T("科技公司抢核电：重启旧的，预订新的", "Tech companies want nuclear: restart the old, reserve the new"),
                 T("三座关掉的核电站正在重启，合计 2.25 GW。更便宜的办法是直接买现有核电站的电。小型反应堆最早也要 2030 年，设计和成本都还没有验证。", "Three closed plants are being restarted, 2.25 GW in all. Buying the output of running plants is cheaper. Small reactors come in 2030 at the earliest, with neither design nor cost proven."),
                 table([T("项目", "Project"), T("地点", "Place"), T("方式", "Kind"), T("用电方", "Buyer"), T("现状", "Status"), T("功率", "Power"), T("预计供电", "Due")], [[n[0 if z else 1], n[2 if z else 3], n[5 if z else 6], n[7 if z else 8], n[10 if z else 11], f"{n[4]:,} MW", n[9]] for n in C["nuke"]], 5), "nk")
        ch["nk"] = dict(t="rows", sub=T("和数据中心有关的核电项目", "Nuclear projects tied to new demand"), r=[dict(n=n[0 if z else 1], v=n[4] / 2176, t=f"{n[4]:,} MW", s=f"{n[7 if z else 8]}  {n[9]}", c="v") for n in C["nuke"]], o=dict(val=90, lab=230))
        X, B = D["fred"]["tx"], D["fred"]["tb"]
        def idx(s0):  # noqa: E306
            x = [m for m in X if m >= s0 and m in B]
            return dict(x=[m + "-15" for m in x], s=[dict(n=T("燃气和蒸汽轮机", "Turbines"), c="s", y=[round(B[m] / B[s0] * 100, 1) for m in x]), dict(n=T("变压器", "Transformers"), c="a", y=[round(X[m] / X[s0] * 100, 1) for m in x], w=2.6)])
        s20 = idx("2020-01")
        tx, tr = s20["s"][1]["y"][-1] - 100, s20["s"][0]["y"][-1] - 100
        s20["sub"] = T(f"美国出厂价，2020 年 1 月算作 100。变压器涨了 {tx:.0f}%，汽轮机和燃机涨了 {tr:.0f}%。", f"US factory prices, January 2020 is 100. Transformers are up {tx:.0f}%, turbines {tr:.0f}%.")
        s05 = idx("2005-01")
        s05["sub"] = T(f"美国出厂价，2005 年 1 月算作 100。变压器涨了 {s05['s'][1]['y'][-1] - 100:.0f}%，汽轮机和燃机涨了 {s05['s'][0]['y'][-1] - 100:.0f}%。", f"US factory prices, January 2005 is 100. Transformers are up {s05['s'][1]['y'][-1] - 100:.0f}%, turbines {s05['s'][0]['y'][-1] - 100:.0f}%.")
        alt["eq"] = {"y20": s20, "y05": s05}
        ch["eq"] = dict(t="line", f="n", num=[pct(tx, 0), T("变压器", "transformers"), T("2020 年以来", "since 2020")], **s20)
        H += sec(T(f"变压器比 2020 年贵了 {tx:.0f}%", f"Transformers cost {tx:.0f}% more than in 2020"), s20["sub"], ctl("eq", [("y20", T("2020 年以来", "Since 2020")), ("y05", T("2005 年以来", "Since 2005"))]) + svg("eq", T("设备出厂价", "Factory prices"), True), "eq", True)
        ST = C["steo"]
        ch["sw"] = dict(t="cols", f="gw", lab=60, hot=2, l=["2024", "2025", T("2026 预计", "2026 est."), T("2027 预计", "2027 est.")], s=[dict(n=T("光伏", "Solar"), c="#f3e27a", y=ST["cap"]["solar"]), dict(n=T("风电", "Wind"), c="s", y=ST["cap"]["wind"])], sub=T("美国年底装机容量", "US capacity at year end"))
        su = C["summer"]
        H += sec(T("光伏装机 2026 年超过风电", "Solar passes wind in 2026") if ST["cap"]["solar"][2] > ST["cap"]["wind"][2] > 0 and ST["cap"]["solar"][1] < ST["cap"]["wind"][1] else T("光伏和风电装机", "Solar and wind capacity"),
                 T(f"EIA 预计光伏从 2025 年底的 {ST['cap']['solar'][1]} GW 涨到 2027 年底的 {ST['cap']['solar'][3]} GW。不过今年夏天天然气发电也创了纪录，{self.twh(su['gas'])}，多了 {su['gasg']}%。新增的用电，风光和天然气都在接。", f"The EIA has solar going from {ST['cap']['solar'][1]} GW at the end of 2025 to {ST['cap']['solar'][3]} GW at the end of 2027. Gas also set a summer record this year, {self.twh(su['gas'])}, up {su['gasg']}%. New demand is being met by both."),
                 svg("sw", T("光伏和风电装机", "Solar and wind capacity"), True), "sw")
        qas = [(T("为什么不能马上多建燃气电厂？", "Why not just build gas plants?"), T(f"轮机要排队。三大厂在手和预留约 {sum(t[1] for t in tb)} GW，新订单多半要到 2029 年以后交货，再加上管道、许可和接入。", f"Turbines are sold out. The big three hold about {sum(t[1] for t in tb)} GW of orders and reservations, and new buyers mostly wait until 2029 or later, before pipelines, permits and grid connections.")),
               (T("核电站重启到哪一步了？", "How are the nuclear restarts going?"), T("Palisades 最快，合约要求 2027 年 3 月前供电，2026 年 8 月装料时出了意外暂停。三里岛的 Crane 目标是 2027 年，Duane Arnold 是 2029 年初。", "Palisades is furthest along; its contracts require power by March 2027, though fuel loading paused in August 2026 after an incident. Crane, at Three Mile Island, aims for 2027 and Duane Arnold for early 2029.")),
               (T("电池储能算发电吗？", "Do batteries count as generation?"), T("不算。电池把便宜时段的电存起来，在傍晚用电高峰放出来，通常能放两到四小时。它能减少高峰时的缺口，不能增加总电量。", "No. They store power when it is cheap and release it at the evening peak, usually for two to four hours. They ease the peak but add no energy."))]
        H += faq(qas, self.zh) + self.end([(BASE + "mix.html", T("发电结构", "Energy mix")), (BASE + "stocks.html", T("电力股", "Power stocks"))])
        return self.write(BASE + "supply.html", T("美国新增电力供给：光伏、储能、燃气轮机订单和核电重启", "New US power supply: solar, batteries, gas turbine backlogs and nuclear restarts"),
                          T(f"美国 2026 年计划新增 {A['total'][1]} GW。燃气轮机三大厂的订单、六个核电项目的进度、变压器价格，以及光伏和风电装机。", f"The US plans {A['total'][1]} GW of new capacity in 2026. Backlogs at the three turbine makers, six nuclear projects, transformer prices, and solar and wind capacity."), H, qas, ch, alt)

    # ------------------------------------------------------------ stocks
    def stocks(self):
        T, F, C, D = self.T, self.F, self.C, self.D
        ch, alt = {}, {}
        S = D["stocks"]
        R, X, W = S["rows"], S["x"], S["week"]
        z = "zh" if self.zh else "en"
        names = {s[0]: s[1 if self.zh else 2] for g in C["stocks"] for s in g["rows"]}
        L = [(R[t]["ytd"], t) for t in names if t in R]
        hi, lo = max(L), min(L)
        H = head(T("电力股", "Power stocks"), self.says()["stocks"][2], pct(hi[0], 0), T(f"{names[hi[1]]} 今年，{self.day(S['day'])}", f"{names[hi[1]]} this year, {self.day(S['day'])}"))
        e = dt.date.fromisoformat(X[-1])
        for k, d0, w, we in (("y1", (e - dt.timedelta(days=364)).isoformat(), "一年前", "a year ago"), ("y3", X[0], "三年前", "three years ago")):
            i0 = next(i for i, d in enumerate(X) if d >= d0)
            i0 = max(i0, 1) if k == "y3" else i0
            s = []
            for g in C["stocks"]:
                m = [W[r[0]] for r in g["rows"] if W.get(r[0]) and W[r[0]][i0]]
                s.append(dict(n=g[z], c=g["c"], y=[round(sum(a[i] / a[i0] for a in m) / len(m) * 100, 1) for i in range(i0, len(X))]))
            s.append(dict(n=T("标普 500", "S&P 500"), c="#f0f1ff", dash=1, w=1.8, y=[round(v / W["^GSPC"][i0] * 100, 1) for v in W["^GSPC"][i0:]]))
            b = max(s[:-1], key=lambda q: q["y"][-1])
            alt.setdefault("run", {})[k] = dict(x=X[i0:], s=s, num=[pct(b["y"][-1] - 100, 0), b["n"], T(f"从{w}起", f"since {we}")],
                                               sub=T(f"每组里各投一样多，{w}投 100，现在值多少。最好的是{b['n']}，{b['y'][-1]:,.0f}；标普 500 是 {s[-1]['y'][-1]:,.0f}。按当地货币算。", f"Equal amounts in each stock of a group: what 100 invested {we} is worth now. {b['n']} did best at {b['y'][-1]:,.0f}, against {s[-1]['y'][-1]:,.0f} for the S&P 500. In local currencies."))
        ch["run"] = dict(t="line", f="n", **alt["run"]["y1"])
        H += f'<section class="tp">{ctl("run", [("y1", T("一年", "1 year")), ("y3", T("三年", "3 years"))])}<h2 data-s="run">{T("五组放在一起比", "Five groups side by side")}</h2><p class="sub" id="run-t">{alt["run"]["y1"]["sub"]}</p>' + svg("run", T("五组电力股走势", "Five groups of power stocks"), True, " tall") + "</section>"
        CUR = {"USD": "$", "EUR": "€", "JPY": "¥", "CNY": "¥"}
        td = lambda v, d=0: "—" if v is None else f'<span class="{cls(v)}">{pct(v, d)}</span>'  # noqa: E731
        rows = []
        for g in C["stocks"]:
            rows.append((g, sorted((s for s in g["rows"] if s[0] in R), key=lambda s: -(R[s[0]].get("cap") or 0))))
        body = ""
        for g, ss in rows:
            body += f'<tr class="gh"><td class="l" colspan="9"><b>{g[z]}</b><span>{g["zd" if self.zh else "ed"]}</span></td></tr>'
            for s in ss:
                r = R[s[0]]
                u = f"{self.p}/stock/{s[0]}.html" if os.path.exists(os.path.join(ROOT, "stock", s[0] + ".html")) else f"/zh/a-share/stock/{s[0][:6]}.html" if self.zh and os.path.exists(os.path.join(ROOT, "zh", "a-share", "stock", s[0][:6] + ".html")) and s[0][-3:] in (".SS", ".SZ") else None
                n = esc(s[1 if self.zh else 2])
                cap = r.get("cap")
                body += (f'<tr><td class="l">{f"<a href={chr(34)}{u}{chr(34)}>{n}</a>" if u else n}<small>{esc(s[3 if self.zh else 4])}</small></td><td>{CUR.get(r["cur"], "")}{r["px"]:,.{0 if r["px"] >= 1000 else 2}f}</td><td>{td(r["d1"], 1)}</td><td>{td(r["m1"])}</td><td>{td(r["ytd"])}</td><td>{td(r["y3"])}</td><td>{td(r["dd"])}</td>'
                         f'<td>{r["fpe"] or "—"}</td><td>{"—" if not cap else T(f"{cap * 10:,.0f} 亿", f"${cap:,.0f}B")}</td></tr>')
        H += sec(T(f"{len(L)} 只电力相关股票", f"{len(L)} power stocks"), T("分五组，组内按市值从大到小，市值折算成美元。", "In five groups, largest first; market values in US dollars."),
                 '<div class="tw"><table class="tb stt"><thead><tr>' + "".join(f'<th{" class=l" if i == 0 else ""}>{h}</th>' for i, h in enumerate([T("公司", "Company"), T("股价", "Price"), T("今日", "Day"), T("近 1 月", "1 month"), T("今年", "This year"), T("三年", "3 years"), T("距一年高点", "From high"), T("预期市盈率", "Forward P/E"), T("市值", "Value")])) + f"</tr></thead><tbody>{body}</tbody></table></div>", "all")
        O = sorted(L, reverse=True)
        mm = max(abs(v) for v, _ in O)
        ch["all"] = dict(t="rows", sub=T("今年涨跌", "This year"), r=[dict(n=names[t], v=abs(v) / mm, t=pct(v, 0), s="", c="a" if v > 0 else "g") for v, t in [*O[:7], *O[-5:]]], o=dict(val=80, lab=180))
        ch["yt"] = dict(t="cols", f="p", neg=1, l=[names[t] for v, t in O], s=[dict(n=T("今年", "This year"), c="a", y=[v for v, _ in O])], sub=T("今年以来涨跌，从高到低", "Change this year, best to worst"))
        nup = sum(v > 0 for v, _ in O)
        H += sec(T(f"今年 {nup} 只涨、{len(O) - nup} 只跌，最好和最差差了 {hi[0] - lo[0]:.0f} 个百分点", f"{nup} up, {len(O) - nup} down, and {hi[0] - lo[0]:.0f} points between best and worst"),
                 T(f"{names[hi[1]]} {pct(hi[0], 0)}，{names[lo[1]]} {pct(lo[0], 0)}。{'已经在卖设备、有订单的公司走得好，还没有收入的小型反应堆跌得最多。' if R['SMR']['ytd'] < -40 and R['OKLO']['ytd'] < -40 else ''}鼠标放上去看每一只。", f"{names[hi[1]]} {pct(hi[0], 0)}, {names[lo[1]]} {pct(lo[0], 0)}. {'Companies with products and orders did well; small-reactor developers without revenue fell most. ' if R['SMR']['ytd'] < -40 and R['OKLO']['ytd'] < -40 else ''}Hover for each name."),
                 svg("yt", T("今年涨跌", "Change this year"), False, " tall"), "yt", True)
        H += sec(T("五组公司，赚的是五种钱", "Five groups, five ways to earn"), "", table([T("分组", "Group"), T("怎么赚钱", "How it earns"), T("怕什么", "What hurts")], [
            [C["stocks"][0][z], C["stocks"][0]["zd" if self.zh else "ed"], T("电价回落，政府限价", "Falling prices, price caps")], [C["stocks"][1][z], C["stocks"][1]["zd" if self.zh else "ed"], T("订单取消，扩产过头", "Cancelled orders, too much new capacity")], [C["stocks"][2][z], C["stocks"][2]["zd" if self.zh else "ed"], T("利率上升，州政府不批涨价", "Higher interest rates, refused rate rises")],
            [C["stocks"][3][z], C["stocks"][3]["zd" if self.zh else "ed"], T("延期、融资稀释、审批", "Delays, share sales, licensing")], [C["stocks"][4][z], C["stocks"][4]["zd" if self.zh else "ed"], T("海外关税，国内电网投资放缓", "Tariffs abroad, slower grid spending at home")]], 3))
        qas = [(T("AI 用电最直接受益的是哪类公司？", "Who gains most directly from AI's power use?"), T("有现成电厂、按市场价卖电的独立发电商，和手里有订单的燃气轮机、变压器厂商。受监管的电力公司受益慢，但更稳。", "Independent producers that own plants and sell at market prices, and makers of turbines and transformers with full order books. Regulated utilities gain more slowly but more steadily.")),
               (T("为什么电力紧张，发电商股价反而跌？", "Why do producers fall when power is tight?"), T(f"2024、2025 年已经涨了很多，今年独立发电商平均 {pct(F['grp']['ipp'], 0)}。容量拍卖有价格上限，监管也在限制数据中心绕开电网直接买电。", f"They had already soared in 2024 and 2025; this year the group averages {pct(F['grp']['ipp'], 0)}. Capacity auctions are capped, and regulators are limiting deals that bypass the grid."))]
        H += faq(qas, self.zh) + self.end([(BASE + "supply.html", T("供给与设备", "New supply")), ("/stock/GEV.html", T("GE Vernova 个股页", "GE Vernova")), ("/stock/VST.html", T("Vistra 个股页", "Vistra"))])
        return self.write(BASE + "stocks.html", T(f"电力股一览：{len(L)} 只发电、电网设备、核电和储能股票", f"Power stocks: {len(L)} producers, equipment makers, nuclear and storage"),
                          T(f"{len(L)} 只电力相关股票的股价、涨跌、估值和市值，分独立发电商、设备、电力公司、核燃料与小堆、A股五组。更新到 {S['day']}。", f"Prices, returns, valuations and size of {len(L)} power stocks in five groups: producers, equipment, utilities, nuclear and storage, and mainland China. Updated {S['day']}."), H, qas, ch, alt)

    def all(self):
        return [self.overview(), self.prices(), self.mix(), self.datacenters(), self.demand(), self.supply(), self.stocks()]


def te_asset(name):
    """URL of a map file with a content hash."""
    import hashlib
    with open(os.path.join(ROOT, "data", name + ".json"), "rb") as f:
        return f"/data/{name}.json?v={hashlib.md5(f.read()).hexdigest()[:8]}"


def main():
    te.g.OUT = ROOT
    load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))  # noqa: E731
    D, C, S = load("data", "power.json"), load("content", "power.json"), load("data", "power_states.json")
    for lang in ("en", "zh"):
        print("wrote", *Section(lang, D, C, S).all())


if __name__ == "__main__":
    main()
