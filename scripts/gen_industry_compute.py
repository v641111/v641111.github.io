# -*- coding: utf-8 -*-
"""The AI compute section: /industry/ai/ (overview) and its nine pages, + /zh/.

    python scripts/gen_industry_compute.py

Reads data/compute.json (update_compute.py, twice a day) and content/compute.json (kept by hand after each results season).
Shared parts are in sect_kit.py; the playable ranking, the contract list and the rental calculator are in assets/zx/compute.js.
"""
import json
import os
import re
import statistics

from sect_kit import ROOT, Sect, bars, ctl, faq, foot, head, pct, sec, svg, table, te, tiles

BASE = "/industry/ai/"
# the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "capex.html", "Capital Spending", "资本开支"), (BASE + "chips.html", "Chip Shipments", "芯片出货"), (BASE + "makers.html", "Chip Makers", "芯片公司"), (BASE + "owners.html", "Who Has It", "算力归谁"),
         (BASE + "rent.html", "GPU Rental Prices", "租赁价格"), (BASE + "deals.html", "Big Contracts", "算力大合同"), (BASE + "supply.html", "Supply Chain", "供应链"), (BASE + "china.html", "China", "中国算力"), (BASE + "stocks.html", "Stocks", "算力股")]
BIG = ["AMZN", "GOOGL", "MSFT", "META", "ORCL"]
CO = {"AMZN": ("亚马逊", "Amazon", "a"), "GOOGL": ("谷歌", "Alphabet", "s"), "MSFT": ("微软", "Microsoft", "v"), "META": ("Meta", "Meta", "p"), "ORCL": ("甲骨文", "Oracle", "g"), "NVDA": ("英伟达", "Nvidia", "v"), "AVGO": ("博通", "Broadcom", "s"), "AMD": ("AMD", "AMD", "p"), "CRWV": ("CoreWeave", "CoreWeave", "a")}
GOLD = "#c9a84e"
MK = {"Nvidia": ("英伟达", "v"), "Google": ("谷歌", "s"), "Amazon": ("亚马逊", "a"), "AMD": ("AMD", "p"), "Huawei": ("华为", "g"), "Cambricon": ("寒武纪", GOLD)}
OWN = {"Google": ("谷歌", "Google", "#7cd6f0"), "Microsoft": ("微软", "Microsoft", "#a684e6"), "Amazon": ("亚马逊", "Amazon", "#f2b56b"), "Meta": ("Meta", "Meta", "#e08bc6"), "Oracle": ("甲骨文", "Oracle", "#7f9bd8"), "CoreWeave": ("CoreWeave", "CoreWeave", "#5fb3a8"), "xAI": ("SpaceX（xAI）", "SpaceX (xAI)", "#b9bbd3"),
       "China": ("中国公司", "Chinese companies", "#c9a84e"), "China (smuggled)": ("中国，违规流入", "China, smuggled", "#8d7a45"), "Other": ("其他所有公司", "Everyone else", "#565a8c")}
LAB = {"OpenAI": "OpenAI", "Google DeepMind": "Google DeepMind", "Anthropic": "Anthropic", "Meta Superintelligence Labs": "Meta", "SpaceXAI": "SpaceX（xAI）"}
LAND = {"United States": "美国", "China": "中国", "European Union": "欧盟", "Malaysia": "马来西亚", "India": "印度", "Australia": "澳大利亚", "Indonesia": "印度尼西亚", "Japan": "日本", "United Kingdom": "英国", "Canada": "加拿大", "Norway": "挪威", "Thailand": "泰国", "South Korea": "韩国", "Iceland": "冰岛", "Brazil": "巴西", "Philippines": "菲律宾",
        "Switzerland": "瑞士", "United Arab Emirates": "阿联酋", "Saudi Arabia": "沙特", "Singapore": "新加坡", "Israel": "以色列", "Mexico": "墨西哥", "Taiwan": "中国台湾", "South Africa": "南非", "Chile": "智利", "Turkey": "土耳其", "Qatar": "卡塔尔", "Kazakhstan": "哈萨克斯坦", "Vietnam": "越南", "New Zealand": "新西兰", "Hong Kong": "中国香港"}


def back(q, n):
    """n quarters before q."""
    i = int(q[:4]) * 4 + int(q[5]) - 1 - n
    return f"{i // 4}Q{i % 4 + 1}"


class Compute(Sect):
    base, pages, name, title = BASE, PAGES, "compute", ("AI 算力", "AI Compute")

    def __init__(self, lang, D, C):
        super().__init__(lang)
        self.D, self.C, self.S, self.E = D, C, D["sec"], D["epoch"]
        self.asof = D["stocks"]["day"]
        E, S = self.E, self.S
        self.q = max(q for q in S["MSFT"]["capex"] if all(q in S[t]["capex"] for t in BIG))   # last quarter all five have reported
        part = {x.split(" ", 1)[0] for x in E["part"]}
        full = {"Nvidia", "Google", "Amazon", "AMD", "Huawei"}
        self.sq = max(q for q, d in E["sales"].items() if q not in part and full <= set(d))    # last quarter with every chip maker counted
        self.oq = max(E["own"])
        self.iq = max(E["imp"])
        self.hq = back("2024Q1", 1 - min(len(v) for k, v in C["makers"].items() if k != "from"))   # last quarter entered by hand
        self.fq = min(self.q, self.hq)
        self.cum = sum(v[0] for v in E["cum"][self.sq].values())

    # ------------------------------------------------------------ words and figures
    def qn(self, q):
        return te.qn(q, self.zh)

    def qs(self, q):
        return f"{q[2:4]} 年 {q[5]} 季" if self.zh else f"Q{q[5]} ’{q[2:4]}"

    def co(self, t):
        return CO[t][0 if self.zh else 1]

    def mk(self, m):
        return MK[m][0] if self.zh else m

    def h(self, v, unit=False):
        """Thousands of H100 equivalents."""
        if self.zh:
            t = f"{v / 1e5:.2f} 亿" if v >= 1e5 else f"{v / 10:,.0f} 万" if v >= 1000 else f"{v / 10:,.1f} 万"
            return t + ("块 H100" if unit else "")
        return (f"{v / 1e3:.1f} million" if v >= 1000 else f"{v:,.0f},000") + (" H100s" if unit else "")

    def b(self, v, d=0):
        """Billions of dollars."""
        return te.usd(v * 1000, self.zh, d if abs(v) >= 100 else 1)

    def sm(self, k, q, ts=BIG):
        return sum(self.S[t][k].get(q, 0) for t in ts)

    def l4(self, t, k, q):
        """Four quarters to q."""
        v = [self.S[t][k].get(back(q, i)) for i in range(4)]
        return None if None in v else sum(v)

    def ai(self, t, q):
        """AI revenue of a chip maker in a calendar quarter, by hand from the filings."""
        M = self.C["makers"]
        i = (int(q[:4]) - 2024) * 4 + int(q[5]) - 1
        return M[t][i] if 0 <= i < len(M[t]) else None

    def write(self, cur, title, desc, body, qas, ch=None, alt=None, js=None):
        """Chinese text gets a space where it meets letters and figures."""
        if self.zh:
            sp = lambda t: re.sub(r"(?<=[\u4e00-\u9fff])(?=[A-Za-z0-9$])|(?<=[A-Za-z0-9])(?=[\u4e00-\u9fff])", " ", t)  # noqa: E731
            deep = lambda v: sp(v) if isinstance(v, str) else [deep(x) for x in v] if isinstance(v, (list, tuple)) else {k: deep(x) for k, x in v.items()} if isinstance(v, dict) else v  # noqa: E731
            body = re.sub(r">[^<]+<", lambda m: sp(m.group(0)), body)
            title, desc, qas, ch, alt = sp(title), sp(desc), deep(qas), deep(ch), deep(alt)
        return super().write(cur, title, desc, body, qas, ch, alt, js)

    def note(self, *a):
        """Epoch AI's licence asks for the credit."""
        T = self.T
        return T('芯片数量、归属和进口是 Epoch AI 的估算（<a href="https://epoch.ai/data/ai-chip-sales" target="_blank" rel="noopener">CC BY 4.0</a>）。', 'Chip counts, owners and imports are estimates by Epoch AI (<a href="https://epoch.ai/data/ai-chip-sales" target="_blank" rel="noopener">CC BY 4.0</a>).') if "e" in a else ""

    # ------------------------------------------------------------ overview
    def overview(self):
        T, S, E, C, q, sq = self.T, self.S, self.E, self.C, self.fq, self.sq
        ch = {}
        cap, cap0 = self.sm("capex", q), self.sm("capex", back(q, 4))
        own, oq = E["own"], self.oq
        top = [k for k in sorted(own[oq], key=lambda k: -own[oq][k]) if k != "Other"]
        qs = list(own)
        n = len(top) + 1
        mx = max(own[oq].values())
        L = [*top, "Other"]
        rows = "".join(f'<div class="rr" data-k="{k}" style="--i:{i}"><span>{OWN[k][0 if self.zh else 1]}</span><i style="width:{own[oq][k] / mx * 100:.1f}%;background:{OWN[k][2]}"></i><b>{self.h(own[oq][k])}</b></div>' for i, k in enumerate(sorted(own[oq], key=lambda k: -own[oq][k])))
        big4 = sum(own[oq][k] for k in ("Google", "Microsoft", "Amazon", "Meta")) / sum(own[oq].values()) * 100
        race = (f'<section class="tp rc"><h2 data-s="race">{T("谁手里的 AI 算力最多", "Who holds the most AI computing")}</h2><p class="sub">{T(f"按 H100 的等值块数算。谷歌、微软、亚马逊、Meta 四家占全世界的 {big4:.0f}%。", f"In H100 equivalents. Google, Microsoft, Amazon and Meta hold {big4:.0f}% of the world’s total.")}</p>'
                f'<div class="rct"><button type="button" id="rp" aria-label="{T("播放", "Play")}"></button><input class="rg" type="range" id="rr" min="0" max="{len(qs) - 1}" step="0.01" value="{len(qs) - 1}" aria-label="{T("季度", "Quarter")}"><b class="n" id="rq">{self.qn(oq)}</b><span id="rt"></span></div><div class="rcb" id="race" style="--n:{n}">{rows}</div></section>')
        # the other pages
        ov = [t for t in BIG if self.l4(t, "capex", q) > self.l4(t, "ocf", q)]
        ai = {t: self.ai(t, q) for t in ("NVDA", "AVGO", "AMD")}
        s, s0 = E["sales"][sq], E["sales"][back(sq, 4)]
        tot, tot0 = sum(v[0] for v in s.values()), sum(v[0] for v in s0.values())
        ix = C["index"]
        A = C["ant"]
        cn = E["imp"][self.iq]
        w = sum(v[1] for v in cn.values())
        bom = E["bom"]["B300"]
        us = E["use"][max(E["use"])]
        ly = max(us, key=lambda k: us[k][0])
        R = self.D["stocks"]["rows"]
        nv = R["NVDA"]
        W = {"capex": (self.b(cap), T(f"{self.qn(q)}，五家合计", f"five companies, {self.qn(q)}"), T(f"同比 {pct(cap / cap0 * 100 - 100, 0)}。" + (f"{'、'.join(self.co(t) for t in ov)}的投入超过了经营现金流，要靠借钱补足。" if ov else "五家的经营现金流都还够用。"), f"{pct(cap / cap0 * 100 - 100, 0)} on the year. " + (f"{' and '.join(self.co(t) for t in ov)} spend more than their operations bring in and borrow the rest." if ov else "All five still cover it from their operations."))),
             "chips": (self.h(tot), T(f"块 H100，{self.qn(sq)}", f"H100s, {self.qn(sq)}"), T(f"一个季度卖出的算力是一年前的 {tot / tot0:.1f} 倍。英伟达占 {s['Nvidia'][0] / tot * 100:.0f}%，谷歌 TPU 占 {s['Google'][0] / tot * 100:.0f}%。", f"{tot / tot0:.1f} times the computing sold a year earlier. Nvidia made {s['Nvidia'][0] / tot * 100:.0f}% of it and Google’s TPU {s['Google'][0] / tot * 100:.0f}%.")),
             "makers": (self.b(sum(ai.values())), T(f"三家 AI 收入，{self.qn(q)}", f"AI revenue of three, {self.qn(q)}"), T(f"英伟达 {self.b(ai['NVDA'])}，博通 {self.b(ai['AVGO'])}，AMD {self.b(ai['AMD'])}。博通增长最快。", f"Nvidia {self.b(ai['NVDA'])}, Broadcom {self.b(ai['AVGO'])}, AMD {self.b(ai['AMD'])}. Broadcom is growing fastest.")),
             "owners": (self.h(us[ly][0]), T(f"块 H100，{ly} 在用", f"H100s used by {ly}"), T(f"{max(E['use'])} 年底，{ly} 用得最多，而它自己几乎不拥有芯片，全靠租。", f"At the end of {max(E['use'])} {ly} used the most of any lab while owning almost no chips itself.")),
             "rent": (f"${ix['now']['H100']:.2f}", T("租一块 H100，每小时", "an hour for one H100"), T(f"一年涨了 {ix['now']['H100'] / ix['rows']['H100'][0] * 100 - 100:.0f}%。四年前的芯片越来越贵，说明算力还不够用。", f"Up {ix['now']['H100'] / ix['rows']['H100'][0] * 100 - 100:.0f}% in a year. A four-year-old chip that costs more to rent is a sign of shortage.")),
             "deals": (self.b(A["commit"]), T("Anthropic 一家的承诺", "committed by Anthropic alone"), T(f"招股书里的数字，其中 {self.b(A['cancel'])}可以取消或有条件。OpenAI 签下的更多。", f"From its prospectus; {self.b(A['cancel'])} of it can be cancelled or is conditional. OpenAI has signed even more.")),
             "supply": (f"{bom[2] / sum(bom) * 100:.0f}%", T("一块 B300 的材料费花在 HBM 上", "of a B300’s materials cost is HBM"), T("内存、封装、电力是三个瓶颈，现在最紧的是内存和电力。", "Memory, packaging and power are the three limits. Memory and power are the tightest now.")),
             "china": (f"{cn['China'][1] / w * 100:.0f}%", T(f"中国占全球新增算力，{self.qn(self.iq)}", f"China’s share of new computing, {self.qn(self.iq)}"), T("英伟达停止向中国供货，华为补上一部分。寒武纪、海光的收入创新高。", "Nvidia has stopped shipping to China and Huawei fills part of the gap. Cambricon and Hygon report record revenue.")),
             "stocks": (self.col(nv["ytd"], 0), T("英伟达今年", "Nvidia this year"), T("芯片、云、算力租赁、服务器、中国芯片五组，今年走势差别很大。", "Chips, clouds, computing for rent, servers and Chinese chips have had very different years."))}
        # who spends, who earns
        cl = C["cloud"]
        rv = self.arr(q)
        flow = [(T("五大云厂商的资本开支", "Capital spending of the five clouds"), T("包括机房、电力和非 AI 部分", "includes buildings, power and non-AI items"), cap, "a"),
                (T("英伟达、博通、AMD 的 AI 收入", "AI revenue of Nvidia, Broadcom and AMD"), T("云厂商花的钱，大半到了这里", "where most of that money goes"), sum(ai.values()), "v"),
                (T("AWS、Azure、谷歌云的收入", "Revenue of AWS, Azure and Google Cloud"), T("包括传统云服务", "includes ordinary cloud services"), cl["AWS"][-1] + cl["GCP"][-1] + cl["azure"], "s"),
                (T("OpenAI 和 Anthropic 的收入", "Revenue of OpenAI and Anthropic"), T("按季度末的年化收入折算", "from the yearly rate at the quarter’s end"), rv, "p")]
        m = flow[0][2]
        ch["flow"] = dict(t="rows", sub=T(f"{self.qn(q)}，一个季度的金额", f"{self.qn(q)}, one quarter"), r=[dict(n=a, s=b, v=v / m, t=self.b(v), c=c) for a, b, v, c in flow], o=dict(val=130, lab=290))
        H = head(T("AI 算力", "AI compute"), T("全世界建了多少 AI 算力，谁买的，谁造的，花了多少钱，能不能收回来。", "How much AI computing the world has built, who bought it, who made it, what it cost and whether the money comes back."), self.h(self.cum),
                 T(f"块 H100 的等值算力<br>累计售出，到 {sq[:4]} 年 {int(sq[5]) * 3} 月", f"H100 equivalents sold in all,<br>to {te.month(f'{sq[:4]}-{int(sq[5]) * 3:02d}', False)}"))
        H += race + self.entries(W)
        H += sec(T(f"一个季度投入 {self.b(cap)}，两家最大的模型公司收入 {self.b(rv)}", f"{self.b(cap)} spent in a quarter; the two largest AI labs took in {self.b(rv)}"),
                 T(f"{self.qn(q)}。钱从云厂商流到芯片公司；云厂商靠出租算力收回，而最大的租客是模型公司。各行口径不同，不能直接相减。", f"One quarter, {self.qn(q)}. Money flows from the clouds to the chip makers. The clouds earn it back by renting out computing, and AI labs are the largest tenants. The rows cover different things and cannot be subtracted from one another."),
                 bars([(a, b, v / m, self.b(v), c) for a, b, v, c in flow]).replace("bk", "bk wd", 1), "flow", True)
        H += self.two((T("最近发生的", "Latest"), self.news(self.newest(C["news"]))), (T("接下来看", "What to watch"), self.news(C["next"])), False)
        qas = [(T("“H100 等值”是什么意思？", "What is an H100 equivalent?"), T("不同芯片的算力差很多，所以统一折算成英伟达 H100 的块数。例如一块 B300 约等于 2.5 块 H100，一块 Rubin 约等于 8.8 块。", "Chips differ widely in power, so all are converted into Nvidia H100s. A B300 counts as about 2.5 and a Rubin as about 8.8.")),
               (T("全世界有多少 AI 算力？", "How much AI computing is there in the world?"), T(f"到 {sq[:4]} 年 {int(sq[5]) * 3} 月，累计售出约 {self.h(self.cum, True)}的等值算力，{self.qn(sq)}一个季度就新增 {self.h(tot)}。", f"About {self.h(self.cum)} H100 equivalents had been sold by {self.qn(sq)}, {self.h(tot)} of them in that quarter alone.")),
               (T("AI 投资是不是泡沫？", "Is AI spending a bubble?"), T(f"目前两边的证据都有。五家云厂商一个季度投入 {self.b(cap)}，OpenAI 和 Anthropic 同期的收入约 {self.b(rv)}，差距很大；但算力租金在涨，谷歌云的收入一年翻倍，说明需求是真的。要看收入能不能继续按现在的速度增长。", f"There is evidence on both sides. Five clouds put in {self.b(cap)} in a quarter while OpenAI and Anthropic took in about {self.b(rv)}, a wide gap. Yet rents are rising and Google Cloud doubled its revenue in a year, so demand is real. It depends on revenue continuing to grow at this pace.")),
               (T("算力最缺的是什么？", "What is in shortest supply?"), T("现在是 HBM 内存和电力。先进封装的缺口在缩小。", "HBM memory and power. The gap in advanced packaging is closing."))]
        H += faq(qas, self.zh)
        H += foot(self.note("e"), [("/industry/llm/", T("大模型", "Large models")), ("/industry/power/", T("电力", "Power")), ("/industry/memory/", T("存储芯片", "Memory chips")), ("/industry/optical/", T("光模块", "Optical modules"))], self.zh)
        js = dict(own=dict(q=[self.qn(x) for x in qs], k=L, n=[OWN[k][0 if self.zh else 1] for k in L], c=[OWN[k][2] for k in L], v=[[own[x].get(k, 0) for x in qs] for k in L]))
        return self.write(BASE, T("AI 算力：谁拥有、谁在花钱、能不能收回来", "AI Compute: Who Owns It, What It Costs, Who Earns"), T(f"全球 AI 算力累计约 {self.h(self.cum, True)}等值。芯片出货、五大云厂商资本开支、算力租金、大合同、供应链和中国算力，十个页面，数据自动更新。", f"The world has bought about {self.h(self.cum)} H100 equivalents of AI computing. Chip shipments, cloud capital spending, GPU rents, big contracts, the supply chain and China, updated automatically."), H, qas, ch, js=js)

    def newest(self, rows, n=6):
        return sorted(rows, key=lambda r: r["date"], reverse=True)[:n]

    def arr(self, q):
        """OpenAI's and Anthropic's revenue in a quarter, from the yearly rate last reported by its end ($bn)."""
        end = f"{q[:4]}-{int(q[5]) * 3:02d}-31"
        return sum([v for d, v in self.E["rev"][c] if d <= end][-1] for c in ("OpenAI", "Anthropic")) / 4

    # ------------------------------------------------------------ capital spending
    def capex(self):
        T, S, C, q, zh = self.T, self.S, self.C, self.q, self.zh
        ch, alt = {}, {}
        Q = [x for x in S["MSFT"]["capex"] if x <= q]
        cap, p4 = self.sm("capex", q), self.sm("capex", back(q, 4))
        y1, y0 = (sum(self.sm("capex", back(q, i + k)) for i in range(4)) for k in (0, 4))
        l = [self.qs(x) for x in Q]
        a = dict(l=l, f="m", stack=1, s=[dict(n=self.co(t), c=CO[t][2], y=[round(S[t]["capex"].get(x, 0) * 1000) for x in Q]) for t in BIG], sub=T("每季度购置物业和设备的现金支出，不含融资租赁", "Cash paid for property and equipment each quarter, finance leases excluded"))
        ch["cap"] = dict(t="cols", num=[self.b(cap), pct(cap / p4 * 100 - 100, 0), T(f"{self.qn(q)}，同比", f"{self.qn(q)}, on the year")], **a)
        # spending against cash from operations
        Q4 = [x for x in Q if all(self.l4(t, "ocf", x) is not None for t in BIG)]
        sh = {t: [round(self.l4(t, "capex", x) / self.l4(t, "ocf", x) * 100, 1) for x in Q4] for t in BIG}
        x4 = [f"{x[:4]}-{int(x[5]) * 3:02d}-28" for x in Q4]
        ch["ocf"] = dict(t="line", f="p", x=x4, s=[dict(n=self.co(t), c=CO[t][2], y=sh[t]) for t in BIG], marks=[[100, T("全部花光", "all of it")]], num=[f"{sh['ORCL'][-1]:.0f}%", self.co("ORCL"), T("资本开支占经营现金流", "of cash from operations")], sub=T("过去四个季度的资本开支占经营现金流的比例", "Capital spending as a share of operating cash flow, four quarters"))
        ov = [t for t in BIG if sh[t][-1] > 100]
        nx = max((t for t in BIG if t not in ov), key=lambda t: sh[t][-1])
        # depreciation
        QD = [x for x in Q if all(x in S[t]["dep"] for t in BIG)]
        dp = [round(self.sm("dep", x) * 1000) for x in QD]
        cp = [round(self.sm("capex", x) * 1000) for x in QD]
        ch["dep"] = dict(t="line", f="m", lo=0, x=[f"{x[:4]}-{int(x[5]) * 3:02d}-28" for x in QD], s=[dict(n=T("资本开支", "Capital spending"), c="a", y=cp, fill=1), dict(n=T("折旧", "Depreciation"), c="v", y=dp)], num=[self.b(dp[-1] / 1000, 1), pct(dp[-1] / dp[-5] * 100 - 100, 0), T("季度折旧，同比", "depreciation, on the year")], sub=T("五家合计，每季度", "Five companies, each quarter"))
        # table
        rows = []
        for t in sorted(BIG, key=lambda t: -(self.l4(t, "capex", q))):
            D1 = S[t]["debt"]
            e = max(D1)
            d0 = D1.get(back(e, 4))
            rows.append([self.co(t), self.b(self.l4(t, "capex", q)), self.col(self.l4(t, "capex", q) / self.l4(t, "capex", back(q, 4)) * 100 - 100), self.b(self.l4(t, "ocf", q)), f"{sh[t][-1]:.0f}%", self.b(D1[e], 1), self.b(d0, 1) if d0 else "—"])
        debt, debt0 = (sum(S[t]["debt"].get(back(max(S[t]["debt"]), k), 0) for t in BIG) for k in (0, 4))
        G = [[self.co(g["t"]), f'<b>{g["p"][0 if zh else 1]}</b>', g["was"][0 if zh else 1], g["n"][0 if zh else 1]] for g in C["guide"]]
        # cloud revenue
        K = C["cloud"]
        cq = [back("2024Q1", -i) for i in range(len(K["AWS"]))]
        kq = cq[-1]
        gr = {k: [round(K[k][i] / K[k][i - 4] * 100 - 100, 1) for i in range(4, len(cq))] for k in ("AWS", "GCP")}
        ch["cld"] = dict(t="cols", f="p", l=[self.qs(x) for x in cq[4:]], s=[dict(n="AWS", c="a", y=gr["AWS"]), dict(n=T("谷歌云", "Google Cloud"), c="s", y=gr["GCP"])], num=[pct(gr["GCP"][-1], 0), T("谷歌云", "Google Cloud"), T(f"{self.qn(kq)}，同比", f"{self.qn(kq)}, on the year")], sub=T("云业务收入，同比增长", "Cloud revenue, growth on the year"))
        rp = sorted(((self.co(t) if t != "CRWV" else "CoreWeave", S[t]["rpo"][max(S[t]["rpo"])], S[t]["rpo"].get(back(max(S[t]["rpo"]), 4)), CO[t][2]) for t in ("MSFT", "GOOGL", "ORCL", "CRWV")), key=lambda r: -r[1])
        ch["rpo"] = dict(t="rows", sub=T("已签约、还没确认的收入", "Contracted revenue not yet recognised"), r=[dict(n=n, s=T("一年前 ", "a year ago ") + self.b(o), v=v / rp[0][1], t=self.b(v), c=c) for n, v, o, c in rp], o=dict(val=130, lab=210))
        H = head(T("云厂商的资本开支", "What the clouds are spending"), T(f"亚马逊、谷歌、微软、Meta、甲骨文过去四个季度投入 <b>{self.b(y1)}</b>，比前一年多 {y1 / y0 * 100 - 100:.0f}%。", f"Amazon, Alphabet, Microsoft, Meta and Oracle spent <b>{self.b(y1)}</b> in four quarters, {y1 / y0 * 100 - 100:.0f}% more than the year before."), self.b(cap), T(f"{self.qn(q)}，五家合计", f"five companies, {self.qn(q)}"))
        H += f'<section class="tp"><h2 data-s="cap">{T("五家公司，每季度花多少", "Five companies, quarter by quarter")}</h2><p class="sub" id="cap-t">{a["sub"]}</p>' + svg("cap", T("资本开支", "Capital spending"), True, " tall") + "</section>"
        H += sec(T(f"{'、'.join(self.co(t) for t in ov) if ov else '没有一家'}花得比赚得多", f"{' and '.join(self.co(t) for t in ov) if ov else 'None'} spend{'s' if len(ov) == 1 else ''} more than {'it earns' if len(ov) == 1 else 'they earn'}"),
                 T(f"这是资本开支占经营现金流的比例。超过 100% 就要靠借钱或卖股票补足。排在后面的是{self.co(nx)}，{sh[nx][-1]:.0f}%。", f"Capital spending as a share of cash from operations. Above 100% the rest must come from debt or new shares. Next is {self.co(nx)} at {sh[nx][-1]:.0f}%."), svg("ocf", T("资本开支占经营现金流", "Share of operating cash flow"), True), "ocf", True)
        H += sec(T("各家的账", "Company by company"), T(f"四个季度合计，到{self.qn(q)}。长期债务用最近一期。五家合计 {self.b(debt)}，一年前 {self.b(debt0)}。", f"Four quarters to {self.qn(q)}; long-term debt at the latest date. Together they owe {self.b(debt)}, against {self.b(debt0)} a year earlier."),
                 table([T("公司", "Company"), T("资本开支", "Capital spending"), T("同比", "On the year"), T("经营现金流", "Operating cash flow"), T("占比", "Share"), T("长期债务", "Long-term debt"), T("一年前", "A year ago")], rows))
        H += sec(T("2026 年要花多少，2027 年怎么说", "Plans for 2026 and words on 2027"), T("公司自己给的指引。", "The companies’ own guidance."), table([T("公司", "Company"), T("2026 年", "2026"), T("变化", "Change"), T("2027 年", "2027")], G, 4).replace('class="tb"', 'class="tb gd"'))
        H += sec(T(f"折旧一年涨了 {dp[-1] / dp[-5] * 100 - 100:.0f}%，还会继续涨", f"Depreciation is up {dp[-1] / dp[-5] * 100 - 100:.0f}% in a year and has further to go"), T("今天买的设备要在以后五六年里计入成本。两条线的差距越大，将来利润要扣的越多。", "Equipment bought now is charged against profit over the next five or six years. The wider the gap between the lines, the more is still to come."), svg("dep", T("折旧", "Depreciation"), True), "dep", True)
        H += sec(T("收回来的部分：云收入在加速", "What comes back: cloud revenue is speeding up"), T(f"{self.qn(kq)}，AWS 收入 {self.b(K['AWS'][-1], 1)}，谷歌云 {self.b(K['GCP'][-1], 1)}。微软第一次公布 Azure 的金额：{self.b(K['azure'], 1)}，增长 {K['azure_g']}%。甲骨文云基础设施 {self.b(K['oci'], 1)}，增长 {K['oci_g']}%。", f"In {self.qn(kq)} AWS took {self.b(K['AWS'][-1], 1)} and Google Cloud {self.b(K['GCP'][-1], 1)}. Microsoft gave Azure’s revenue for the first time: {self.b(K['azure'], 1)}, up {K['azure_g']}%. Oracle’s cloud infrastructure made {self.b(K['oci'], 1)}, up {K['oci_g']}%."), svg("cld", T("云收入增长", "Cloud growth"), True), "cld")
        H += sec(T("手里的订单", "Orders in hand"), T("客户已经签约、还没确认成收入的金额。其中很大一块来自 OpenAI 和 Anthropic 两家。", "Revenue customers have signed for but that is not yet recognised. Much of it comes from just two customers, OpenAI and Anthropic."), bars([(n, T("一年前 ", "a year ago ") + self.b(o), v / rp[0][1], self.b(v), c) for n, v, o, c in rp]), "rpo", True)
        N = C["cncap"]
        H += sec(T("中国公司花多少", "And in China"), T("阿里和腾讯都在快速增加投入，但两家一个季度加起来只有亚马逊的四分之一左右。", "Alibaba and Tencent are raising spending fast, though together they spend only about a quarter of what Amazon does."),
                 tiles([(n["n"][0 if zh else 1], T(f"{n['v']} 亿元", f"¥{n['v'] / 10:.1f} billion"), n["q"][0 if zh else 1] + T("，同比 ", ", ") + pct(n["g"], 0), "") for n in N]).replace('"nw"', '"nw n3"'))
        qas = [(T("五大云厂商一年花多少钱建 AI？", "How much do the big clouds spend a year?"), T(f"亚马逊、谷歌、微软、Meta、甲骨文过去四个季度的资本开支合计 {self.b(y1)}，同比增长 {y1 / y0 * 100 - 100:.0f}%。其中大部分用于 AI，但也包括物流、办公等其他设施。", f"Amazon, Alphabet, Microsoft, Meta and Oracle spent {self.b(y1)} in the last four quarters, up {y1 / y0 * 100 - 100:.0f}%. Most of it is for AI, though it also covers warehouses, offices and other property.")),
               (T("哪一家花得最多？", "Which spends the most?"), T(f"{self.co(max(BIG, key=lambda t: S[t]['capex'][q]))}。{self.qn(q)}单季 {self.b(max(S[t]['capex'][q] for t in BIG), 1)}。", f"{self.co(max(BIG, key=lambda t: S[t]['capex'][q]))}, with {self.b(max(S[t]['capex'][q] for t in BIG), 1)} in {self.qn(q)}.")),
               (T("为什么和公司自己说的数字有时对不上？", "Why do these figures sometimes differ from company statements?"), T("这里用的是现金流量表里的“购置物业和设备”。微软等公司口头说的资本开支还包括融资租赁，会更高。", "These are cash payments for property and equipment. Microsoft and some others also count finance leases in the figure they quote, which is higher."))]
        H += faq(qas, zh)
        H += foot("", [("/industry/power/datacenters.html", T("美国数据中心地图", "US data-centre map")), (BASE + "deals.html", T("算力大合同", "Big contracts")), ("/us/leaders/", T("美股板块龙头", "US sector leaders"))], zh)
        return self.write(BASE + "capex.html", T("云厂商 AI 资本开支：亚马逊、谷歌、微软、Meta、甲骨文", "AI Capital Spending: Amazon, Alphabet, Microsoft, Meta, Oracle"), T(f"五大云厂商{self.qn(q)}资本开支 {self.b(cap)}，同比增长 {cap / p4 * 100 - 100:.0f}%。逐季图表、占经营现金流比例、折旧、债务、2026 和 2027 年指引、云收入和订单。", f"The five largest clouds spent {self.b(cap)} in {self.qn(q)}, up {cap / p4 * 100 - 100:.0f}%. Quarterly charts, share of cash flow, depreciation, debt, 2026 and 2027 guidance, cloud revenue and backlog."), H, qas, ch, alt)

    # ------------------------------------------------------------ chip shipments
    def chips(self):
        T, E, C, zh, sq = self.T, self.E, self.C, self.zh, self.sq
        ch, alt = {}, {}
        Q = [x for x in E["sales"] if "2023Q1" <= x <= sq]
        l = [self.qs(x) for x in Q]
        M = list(MK)
        s = E["sales"][sq]
        tot = [sum(v[i] for v in s.values()) for i in range(4)]
        t0 = [sum(v[i] for v in E["sales"][back(sq, 4)].values()) for i in range(4)]
        V = {}
        for k, i, f, m, sub, big in (("h", 0, "k", 1000, T("每季度售出的算力，折算成 H100 块数", "Computing sold each quarter, in H100 equivalents"), self.h(tot[0])), ("n", 1, "k", 1000, T("每季度售出的芯片块数", "Chips sold each quarter"), self.h(tot[1])),
                                     ("w", 2, "gw", 1, T("这些芯片满载时的耗电，不含散热等", "Power the chips draw at full load, cooling excluded"), f"{tot[2]:.1f} GW"), ("u", 3, "m", 1000, T("芯片的估算售价合计", "Estimated value of the chips"), self.b(tot[3]))):
            V[k] = dict(f=f, sub=sub, num=[big, pct(tot[i] / t0[i] * 100 - 100, 0), T(f"{self.qn(sq)}，同比", f"{self.qn(sq)}, on the year")], s=[dict(n=self.mk(m_), c=MK[m_][1], y=[round(E["sales"][x].get(m_, [0] * 4)[i] * m, 2) for x in Q]) for m_ in M])
        ch["ship"], alt["ship"] = dict(t="cols", stack=1, l=l, **V["h"]), V
        # which chips
        TY = {}
        for x in Q:
            for n, v in E["types"][x].items():
                TY.setdefault(n, [v[0], {}])[1][x] = v[1]
        big = sorted(TY, key=lambda n: -sum(TY[n][1].values()))[:6]
        cc = dict(zip(big, ["v", "s", "p", "a", "g", GOLD]))
        ch["type"] = dict(t="cols", f="k", stack=1, l=l, sub=T("每季度售出的算力，按型号，折算成 H100 块数", "Computing sold each quarter by model, in H100 equivalents"), s=[dict(n=n, c=cc[n], y=[round(TY[n][1].get(x, 0) * 1000) for x in Q]) for n in big] + [dict(n=T("其他", "Others"), c="#565a8c", y=[round(sum(TY[n][1].get(x, 0) for n in TY if n not in big) * 1000) for x in Q])])
        t1 = max(E["types"][sq].items(), key=lambda r: r[1][1])
        ru = [(x, v["Rubin"]) for x, v in E["types"].items() if "Rubin" in v and "Nvidia" in E["sales"][x] and f"{x} Nvidia" not in E["part"]]
        # value for money
        L = [c for c in E["chips"] if c["usd"] and c["d"] >= "2022-09" and c["n"] not in ("H800", "TPU v5e", "Instinct MI300A", "Instinct MI308X")]
        nm = lambda n: n.replace("Instinct ", "").replace("R200", "Rubin")  # noqa: E731
        for c in L:
            c["per"] = c["h"] / c["usd"] * 1e4
        P = sorted(L, key=lambda c: -c["per"])
        col = {"Nvidia": "v", "Google": "s", "Amazon": "a", "AMD": "p", "Huawei": "g"}
        ch["val"] = dict(t="rows", sub=T("1 万美元能买到多少算力，折算成 H100 块数", "Computing for $10,000, in H100 equivalents"), r=[dict(n=nm(c["n"]), s=self.mk(c["m"]), v=c["per"] / P[0]["per"], t=f"{c['per']:.2f}", c=col[c["m"]]) for c in P[:10]], o=dict(val=70, lab=200))
        nv = [c for c in E["chips"] if c["n"] in ("A100", "H100", "B200", "B300", "R200")]
        rows = []
        for c in sorted((c for c in E["chips"] if c["d"] >= "2022-09" or c["n"] in ("A100", "Ascend 950PR")), key=lambda c: (c["d"] or "2026-06"), reverse=True):
            if c["n"] in ("Instinct MI300A", "Trainium1", "H800", "A800", "TPU v5e"):
                continue
            rows.append([nm(c["n"]), self.mk(c["m"]) + (T("（中国版）", " (for China)") if c["cn"] and c["m"] in ("Nvidia", "AMD") else ""), c["d"][:7] or "2026", f'{c["h"]:.2f}', f'{c["mem"]:.0f} GB' if c["mem"] else "—", f'{c["bw"]:.1f} TB/s' if c["bw"] else "—", f'{c["w"]:,.0f} W' if c["w"] else "—", f'${c["usd"]:,.0f}' if c["usd"] else "—", f'{c["h"] / c["usd"] * 1e4:.2f}' if c["usd"] else "—"])
        R = "".join(f'<div><h3>{r["m"][0 if zh else 1]}</h3><dl>' + "".join(f'<dt>{h}</dt><dd>{r[k][0 if zh else 1]}</dd>' for k, h in (("now", T("现在", "Now")), ("next", T("下一代", "Next")), ("then", T("再往后", "Later"))) if r[k][0]) + "</dl></div>" for r in C["road"])
        g, n = s["Google"][0], s["Nvidia"][0]
        H = head(T("AI 芯片出货", "AI chip shipments"), T(f"{self.qn(sq)}全世界售出 <b>{self.h(tot[1])}</b> 块 AI 芯片，算力是一年前的 {tot[0] / t0[0]:.1f} 倍，满载时耗电 {tot[2]:.1f} GW。", f"The world bought <b>{self.h(tot[1])}</b> AI chips in {self.qn(sq)}, {tot[0] / t0[0]:.1f} times the computing of a year earlier, drawing {tot[2]:.1f} GW at full load."), self.h(tot[0]), T(f"块 H100 的等值算力，{self.qn(sq)}", f"H100 equivalents, {self.qn(sq)}"))
        H += f'<section class="tp">{ctl("ship", [("h", T("算力", "Computing")), ("n", T("块数", "Chips")), ("w", T("耗电", "Power")), ("u", T("金额", "Value"))])}<h2 data-s="ship">{T("每个季度卖出多少", "Sold each quarter")}</h2><p class="sub" id="ship-t">{V["h"]["sub"]}</p>' + svg("ship", T("AI 芯片出货", "AI chip shipments"), True, " tall") + "</section>"
        H += sec(T(f"{t1[0]} 一个型号就占 {t1[1][1] / tot[0] * 100:.0f}%", f"One model, the {t1[0]}, is {t1[1][1] / tot[0] * 100:.0f}% of the total"), T("主力型号每年换一代。" + (f"最新的 Rubin 从{self.qn(ru[0][0])}开始出货，{self.qn(ru[-1][0])}有 {self.h(ru[-1][1][2])}块。" if ru else ""), "The leading model changes about once a year." + (f" Rubin, the newest, began shipping in {self.qn(ru[0][0])}; {self.qn(ru[-1][0])} had {self.h(ru[-1][1][2])} of them." if ru else "")), svg("type", T("按型号", "By model"), True), "type", True)
        H += sec(T(f"同样花 1 万美元，{nm(P[0]['n'])} 给的算力最多", f"For the same $10,000 the {nm(P[0]['n'])} gives the most computing"), T("云厂商自己设计的芯片省掉了英伟达的利润，所以便宜得多。价格是估算的采购价，只算芯片，不算服务器和网络。", "Chips the clouds design themselves avoid Nvidia’s profit margin, so they cost far less. Prices are estimates for the chip alone, without the server and network."),
                 bars([(nm(c["n"]), self.mk(c["m"]) + f' · ${c["usd"]:,.0f}', c["per"] / P[0]["per"], f'{c["per"]:.2f}', col[c["m"]]) for c in P[:10]], [T("型号", "Model"), "", T("H100 块数", "H100s")]), "val")
        H += sec(T(f"四代英伟达：算力是 {nv[-1]['h'] / nv[0]['h']:.0f} 倍，耗电是 {nv[-1]['w'] / nv[0]['w']:.1f} 倍", f"Four Nvidia generations: {nv[-1]['h'] / nv[0]['h']:.0f} times the computing for {nv[-1]['w'] / nv[0]['w']:.1f} times the power"), T("每瓦能算的东西在变多，但单块芯片也越来越烫，机房必须换成液冷。", "Each watt does more work, yet each chip also runs hotter, which is why data centres are moving to liquid cooling."),
                 table([T("型号", "Model"), T("算力，A100 为 1", "Computing, A100 = 1"), T("耗电", "Power"), T("每千瓦的算力", "H100s per kW"), T("内存", "Memory"), T("内存带宽", "Memory bandwidth")], [[nm(c["n"]), f'{c["h"] / nv[0]["h"]:.1f}', f'{c["w"]:,.0f} W', f'{c["h"] / c["w"] * 1000:.2f}', f'{c["mem"]:.0f} GB', f'{c["bw"]:.1f} TB/s'] for c in nv]), None, True)
        H += sec(T("接下来两年出什么", "What comes in the next two years"), "", f'<div class="rd">{R}</div>')
        H += sec(T("所有型号", "Every model"), T("算力以 H100 为 1，按 8 位精度计算。", "Computing with the H100 as 1, at 8-bit precision."), table([T("型号", "Model"), T("公司", "Maker"), T("上市", "Released"), T("算力", "Computing"), T("内存", "Memory"), T("带宽", "Bandwidth"), T("功耗", "Power"), T("估算价格", "Est. price"), T("每万美元算力", "Per $10,000")], rows), None, True)
        qas = [(T("一年卖出多少块 AI 芯片？", "How many AI chips are sold a year?"), T(f"到{self.qn(sq)}的四个季度约 {self.h(sum(v[1] for i in range(4) for v in E['sales'][back(sq, i)].values()))}块，折算成 H100 是 {self.h(sum(v[0] for i in range(4) for v in E['sales'][back(sq, i)].values()))}块。", f"About {self.h(sum(v[1] for i in range(4) for v in E['sales'][back(sq, i)].values()))} in the four quarters to {self.qn(sq)}, equal to {self.h(sum(v[0] for i in range(4) for v in E['sales'][back(sq, i)].values()))} H100s.")),
               (T("英伟达的份额是多少？", "What is Nvidia’s share?"), T(f"{self.qn(sq)}按算力占 {n / tot[0] * 100:.0f}%，谷歌 TPU {g / tot[0] * 100:.0f}%。按金额英伟达更高，因为它的芯片更贵。", f"{n / tot[0] * 100:.0f}% of the computing sold in {self.qn(sq)}, against {g / tot[0] * 100:.0f}% for Google’s TPU. By value its share is higher, as its chips cost more.")),
               (T("为什么图里没有最近一个季度？", "Why is the latest quarter missing?"), T("各家公布的时间不同，等所有公司的数字齐了才加进来。", "Makers report at different times. A quarter is added when all of them are counted."))]
        H += faq(qas, zh)
        H += foot(self.note("e"), [(BASE + "makers.html", T("芯片公司的收入", "What chip makers earn")), ("/industry/llm/infra.html", T("大模型的推理和基础设施", "Running large models")), ("/industry/memory/hbm.html", "HBM")], zh)
        return self.write(BASE + "chips.html", T("AI 芯片出货量：英伟达、谷歌 TPU、AMD、华为每季度卖多少", "AI Chip Shipments by Quarter: Nvidia, Google TPU, AMD, Huawei"), T(f"{self.qn(sq)}全球 AI 芯片出货折合 {self.h(tot[0], True)}，英伟达占 {n / tot[0] * 100:.0f}%。按公司、按型号的季度图，每万美元算力对比，各家路线图和全部型号参数。", f"AI chips sold in {self.qn(sq)} equal {self.h(tot[0])} H100s, {n / tot[0] * 100:.0f}% of them Nvidia’s. Quarterly charts by maker and model, computing per dollar, roadmaps and every model’s specifications."), H, qas, ch, alt)

    # ------------------------------------------------------------ chip makers
    def makers(self):
        T, S, E, C, zh, q, sq = self.T, self.S, self.E, self.C, self.zh, self.q, self.sq
        ch, alt = {}, {}
        ts = ("NVDA", "AVGO", "AMD")
        n = min(len(C["makers"][t]) for t in ts)
        Q = [back("2024Q1", -i) for i in range(n)]
        q = Q[-1]
        a = {t: self.ai(t, q) for t in ts}
        g = {t: a[t] / self.ai(t, back(q, 4)) * 100 - 100 for t in ts}
        l = [self.qs(x) for x in Q]
        ch["rev"] = dict(t="cols", stack=1, f="m", l=l, s=[dict(n=self.co(t), c=CO[t][2], y=[round(v * 1000) for v in C["makers"][t][:n]]) for t in ts], num=[self.b(sum(a.values())), pct(sum(a.values()) / sum(self.ai(t, back(q, 4)) for t in ts) * 100 - 100, 0), T(f"{self.qn(q)}，同比", f"{self.qn(q)}, on the year")], sub=T("英伟达和 AMD 是数据中心收入，博通是 AI 芯片收入", "Data-centre revenue for Nvidia and AMD, AI chip revenue for Broadcom"))
        ch["gro"] = dict(t="line", f="p", lo=0, x=[f"{x[:4]}-{int(x[5]) * 3:02d}-28" for x in Q[4:]], s=[dict(n=self.co(t), c=CO[t][2], y=[round(C["makers"][t][i] / C["makers"][t][i - 4] * 100 - 100, 1) for i in range(4, n)]) for t in ts], num=[pct(g["AVGO"], 0), self.co("AVGO"), T("同比增长", "on the year")], sub=T("AI 收入同比增长", "Growth of AI revenue on the year"))
        # share of computing sold
        SQ = [x for x in E["sales"] if "2023Q1" <= x <= sq]
        tt = {x: sum(v[0] for v in E["sales"][x].values()) for x in SQ}
        shr = {m: [round(E["sales"][x].get(m, [0])[0] / tt[x] * 100, 1) for x in SQ] for m in ("Nvidia", "Google", "Amazon", "AMD", "Huawei")}
        ch["shr"] = dict(t="line", f="p", lo=0, x=[f"{x[:4]}-{int(x[5]) * 3:02d}-28" for x in SQ], s=[dict(n=self.mk(m), c=MK[m][1], y=v) for m, v in shr.items()], num=[f"{shr['Nvidia'][-1]:.0f}%", self.mk("Nvidia"), self.qn(sq)], sub=T("占当季售出算力的比例", "Share of the computing sold in the quarter"))
        iv = [x for x in S["NVDA"]["inv"] if x >= "2023Q1"]
        ch["inv"] = dict(t="cols", f="m", l=[self.qs(x) for x in iv], s=[dict(n=T("英伟达存货", "Nvidia inventory"), c="v", y=[round(S["NVDA"]["inv"][x] * 1000) for x in iv])], num=[self.b(S["NVDA"]["inv"][iv[-1]], 1), pct(S["NVDA"]["inv"][iv[-1]] / S["NVDA"]["inv"][iv[-5]] * 100 - 100, 0), T("同比", "on the year")], sub=T("每季度末的存货", "Inventory at the end of each quarter"))
        N = C["nv"]
        dn = shr["Nvidia"][-1] - shr["Nvidia"][-5]
        rows = [[self.co(t), self.b(a[t], 1), self.col(g[t]), self.b(S[t]["rev"][max(S[t]["rev"])], 1), f'{a[t] / S[t]["rev"][q] * 100:.0f}%', self.b(S[t]["ni"][max(S[t]["ni"])], 1), f'{S[t]["ni"][q] / S[t]["rev"][q] * 100:.0f}%'] for t in ts]
        H = head(T("AI 芯片公司", "The chip makers"), T(f"{self.qn(q)}，英伟达、博通和 AMD 的 AI 收入合计 <b>{self.b(sum(a.values()))}</b>，英伟达占 {a['NVDA'] / sum(a.values()) * 100:.0f}%。", f"Nvidia, Broadcom and AMD took <b>{self.b(sum(a.values()))}</b> from AI in {self.qn(q)}, {a['NVDA'] / sum(a.values()) * 100:.0f}% of it Nvidia’s."), self.b(a["NVDA"]), T("英伟达一个季度的数据中心收入", "Nvidia’s data-centre revenue in one quarter"))
        H += f'<section class="tp"><h2 data-s="rev">{T("三家公司的 AI 收入", "AI revenue of three companies")}</h2><p class="sub" id="rev-t">{ch["rev"]["sub"]}</p>' + svg("rev", T("AI 收入", "AI revenue"), True, " tall") + "</section>"
        H += sec(T("最近一个季度", "The latest quarter"), T("各公司财季不同，按最接近的自然季度排列。", "Fiscal quarters differ and are matched to the nearest calendar quarter."), table([T("公司", "Company"), T("AI 收入", "AI revenue"), T("同比", "On the year"), T("总收入", "All revenue"), T("AI 占比", "AI share"), T("净利润", "Net income"), T("净利率", "Net margin")], rows), None, True)
        fast = max(ts, key=lambda t: g[t])
        H += sec(T(f"{self.co(fast)}涨得最快，英伟达又加速了", f"{self.co(fast)} is growing fastest and Nvidia has sped up again") if ch["gro"]["s"][0]["y"][-1] > ch["gro"]["s"][0]["y"][-2] else T(f"{self.co(fast)}涨得最快", f"{self.co(fast)} is growing fastest"),
                 T("博通替谷歌、Meta、OpenAI、Anthropic 设计和生产定制芯片，下一财年的目标是 1,250 亿美元。AMD 三季度开始批量出货 MI450。", "Broadcom designs and makes custom chips for Google, Meta, OpenAI and Anthropic, and aims for $125 billion next fiscal year. AMD began volume shipments of the MI450 in the third quarter."), svg("gro", T("增长", "Growth"), True), "gro")
        H += sec(T(f"按算力算，英伟达的份额一年{'降' if dn < 0 else '升'}了 {abs(dn):.0f} 个百分点", f"By computing sold, Nvidia’s share {'fell' if dn < 0 else 'rose'} {abs(dn):.0f} points in a year"), T(f"谷歌 TPU 从 {shr['Google'][-5]:.0f}% 到 {shr['Google'][-1]:.0f}%。谷歌已经开始把 TPU 卖给外部客户，Anthropic 是最大的买家。", f"Google’s TPU went from {shr['Google'][-5]:.0f}% to {shr['Google'][-1]:.0f}%. Google now sells TPUs to outsiders, with Anthropic the largest buyer."), svg("shr", T("份额", "Share"), True), "shr", True)
        z = zh
        H += sec(T("英伟达：细看", "A closer look at Nvidia"), T(f"截至 {self.day(N['q'], True)}的季度。", f"The quarter to {self.day(N['q'], True)}."),
                 tiles([(T("大型云厂商", "Large clouds"), self.b(N["hyper"], 1), T(f"占数据中心收入的 {N['hyper'] / (N['hyper'] + N['other']) * 100:.0f}%，其余来自 AI 云、企业和各国政府", f"{N['hyper'] / (N['hyper'] + N['other']) * 100:.0f}% of data-centre revenue; the rest is AI clouds, companies and governments"), ""), (T("毛利率", "Gross margin"), f"{N['gm']}%", T(f"下季度预计降到 {N['gm1']}%，内存涨价是主因", f"guided down to {N['gm1']}% next quarter, mostly on memory costs"), ""),
                        (T("向供应商承诺的采购", "Promised to suppliers"), self.b(N["supply"]), T(f"上季度 {self.b(N['supply0'])}，新增的多是几年期的内存合同", f"{self.b(N['supply0'])} a quarter earlier; most of the rise is multi-year memory contracts"), ""), (T("下季度收入指引", "Next quarter’s guidance"), self.b(N["next"]), T("上下浮动 3%，不含中国的数据中心芯片", "plus or minus 3%, with no data-centre chips for China"), "")]))
        H += sec(T("库存跟着涨", "Inventory is rising too"), T("新一代产品上量前备货是正常的。要警惕的是存货涨得比收入快。", "Building stock before a new product is normal. The warning sign would be inventory growing faster than sales."), svg("inv", T("存货", "Inventory")), "inv", True)
        gi, gr = S["NVDA"]["inv"][iv[-1]] / S["NVDA"]["inv"][iv[-5]] * 100 - 100, S["NVDA"]["rev"][q] / S["NVDA"]["rev"][back(q, 4)] * 100 - 100
        qas = [(T("英伟达一个季度卖多少 AI 芯片？", "How much does Nvidia sell in a quarter?"), T(f"{self.qn(q)}数据中心收入 {self.b(a['NVDA'], 1)}，同比增长 {g['NVDA']:.0f}%，占公司总收入的 {a['NVDA'] / S['NVDA']['rev'][q] * 100:.0f}%。", f"Data-centre revenue was {self.b(a['NVDA'], 1)} in {self.qn(q)}, up {g['NVDA']:.0f}% and {a['NVDA'] / S['NVDA']['rev'][q] * 100:.0f}% of all its revenue.")),
               (T("英伟达的库存危险吗？", "Is Nvidia’s inventory a worry?"), T(f"存货同比增长 {gi:.0f}%，收入同比增长 {gr:.0f}%。" + ("存货涨得更快，值得留意。" if gi > gr else "存货没有涨得比收入快。"), f"Inventory is up {gi:.0f}% on the year and revenue {gr:.0f}%. " + ("Inventory is growing faster, which is worth watching." if gi > gr else "Inventory is not growing faster than sales."))),
               (T("定制芯片会取代英伟达吗？", "Will custom chips replace Nvidia?"), T("定制芯片便宜，适合用量固定的大公司；英伟达的好处是软件齐全、谁都能用。两边都在增长，目前更像分工。", "Custom chips are cheap and suit large companies with steady workloads. Nvidia’s advantage is its software and that anyone can use it. Both are growing, so for now they share the work."))]
        H += faq(qas, z)
        H += foot(self.note("e"), [("/stock/NVDA.html", T("英伟达", "Nvidia")), ("/stock/AVGO.html", T("博通", "Broadcom")), ("/stock/AMD.html", "AMD"), ("/stock/TSM.html", T("台积电", "TSMC"))], z)
        return self.write(BASE + "makers.html", T("英伟达、博通、AMD 的 AI 芯片收入", "AI Chip Revenue: Nvidia, Broadcom and AMD"), T(f"{self.qn(q)}英伟达数据中心收入 {self.b(a['NVDA'], 1)}，博通 AI 芯片 {self.b(a['AVGO'], 1)}，AMD 数据中心 {self.b(a['AMD'], 1)}。逐季收入、增速、市场份额、毛利率、库存和采购承诺。", f"In {self.qn(q)} Nvidia’s data-centre revenue was {self.b(a['NVDA'], 1)}, Broadcom’s AI chips {self.b(a['AVGO'], 1)} and AMD’s data centre {self.b(a['AMD'], 1)}. Quarterly revenue, growth, share, margins, inventory and supply commitments."), H, qas, ch, alt)

    # ------------------------------------------------------------ owners and users
    def owners(self):
        T, E, zh, oq, iq = self.T, self.E, self.zh, self.oq, self.iq
        ch, alt = {}, {}
        i = 0 if zh else 1
        own = E["own"][oq]
        L = sorted(own, key=lambda k: -own[k])
        tot = sum(own.values())
        Q = [x for x in E["own"] if x >= "2023Q1"]
        big = ["Google", "Microsoft", "Amazon", "Meta"]
        rest = {"cn": ["China", "China (smuggled)"], "ot": [k for k in own if k not in big and not k.startswith("China")]}
        ch["own"] = dict(t="cols", f="k", stack=1, l=[self.qs(x) for x in Q], sub=T("每季度末持有的算力，折算成 H100 块数", "Computing held at each quarter’s end, in H100 equivalents"), num=[self.h(tot), "", self.qn(oq)],
                         s=[dict(n=OWN[k][i], c={"Google": "s", "Microsoft": "v", "Amazon": "a", "Meta": "p"}[k], y=[E["own"][x].get(k, 0) * 1000 for x in Q]) for k in big] + [dict(n=T("中国", "China"), c=GOLD, y=[sum(E["own"][x].get(k, 0) for k in rest["cn"]) * 1000 for x in Q]), dict(n=T("其他", "Others"), c="g", y=[sum(E["own"][x].get(k, 0) for k in rest["ot"]) * 1000 for x in Q])])
        rows = []
        for k in L:
            by = E["ownby"].get(k, {})
            nv = by.get("Nvidia", 0) / max(sum(by.values()), 1) * 100
            t2 = max((m for m in by if m != "Nvidia"), key=lambda m: by[m], default=None)
            v0 = E["own"][back(oq, 4)].get(k)
            rows.append([OWN[k][i], self.h(own[k]), f"{own[k] / tot * 100:.0f}%", f"{own[k] / v0:.1f}" + T(" 倍", "×") if v0 else "—", f"{nv:.0f}%", f"{self.mk(t2)} {by[t2] / sum(by.values()) * 100:.0f}%" if t2 and by[t2] else "—"])
        # labs
        Y = max(E["use"])
        U, U0 = E["use"][Y], E["use"].get(str(int(Y) - 1), {})
        lb = sorted(U, key=lambda k: -U[k][0])
        mx = max(v[2] for v in U.values())
        nm = lambda k: LAB.get(k, k) if zh else LAB.get(k, k).replace("（", " (").replace("）", ")")  # noqa: E731
        lr = "".join(f'<div><span>{nm(k)}</span><i class="rgb"><u style="left:{U[k][1] / mx * 100:.1f}%;width:{(U[k][2] - U[k][1]) / mx * 100:.1f}%"></u><s style="left:{U[k][0] / mx * 100:.1f}%"></s></i><b>{self.h(U[k][0])}</b><span class="n">{f"{U[k][0] / U0[k][0]:.1f}" + T(" 倍", "×") if k in U0 else "—"}</span></div>' for k in lb)
        ch["lab"] = dict(t="rows", sub=T(f"{Y} 年底能用的算力，折算成 H100 块数", f"Computing in use at the end of {Y}, in H100 equivalents"), r=[dict(n=nm(k), s=T("可能的范围 ", "likely range ") + f"{self.h(U[k][1])}–{self.h(U[k][2])}", v=U[k][0] / U[lb[0]][0], t=self.h(U[k][0]), c="v") for k in lb], o=dict(val=130, lab=220))
        # countries
        I = E["imp"][iq]
        ct = sorted((k for k in I), key=lambda k: -I[k][1])[:12]
        land = lambda k: LAND.get(k, k) if zh else k  # noqa: E731
        w = sum(v[1] for v in I.values())
        ex = [k for k in ct if k not in ("United States",)][:9]
        ch["imp"] = dict(t="rows", sub=T(f"{self.qn(iq)}新增的算力，美国以外，折算成 H100 块数", f"Computing added in {self.qn(iq)} outside the US, in H100 equivalents"), r=[dict(n=land(k), s="", v=I[k][1] / I[ex[0]][1], t=self.h(I[k][1]), c=GOLD if k == "China" else "s") for k in ex], o=dict(val=110, lab=190))
        crow = [[land(k), self.h(I[k][1]), f"{I[k][1] / w * 100:.1f}%", self.b(I[k][0], 1) if I[k][0] >= 1 else te.usd(I[k][0] * 1000, zh), f"{I[k][1] / E['imp'][back(iq, 4)][k][1]:.1f}" + T(" 倍", "×") if k in E["imp"][back(iq, 4)] and E["imp"][back(iq, 4)][k][1] >= 5 else "—", self.h(I[k][2])] for k in ct]
        f = {k: own[k] / tot * 100 for k in big}
        H = head(T("算力归谁", "Who has the computing"), T(f"到 {oq[:4]} 年底，谷歌、微软、亚马逊、Meta 四家握着全世界 <b>{sum(f.values()):.0f}%</b> 的 AI 算力。模型公司自己拥有的很少，大多靠租。", f"At the end of {oq[:4]} Google, Microsoft, Amazon and Meta held <b>{sum(f.values()):.0f}%</b> of the world’s AI computing. AI labs own little and rent most of what they use."), self.h(own[L[0]]), T(f"块 H100，{OWN[L[0]][0]}一家持有", f"H100 equivalents held by {OWN[L[0]][1]} alone"))
        H += f'<section class="tp"><h2 data-s="own">{T("谁买走了芯片", "Who bought the chips")}</h2><p class="sub" id="own-t">{ch["own"]["sub"]}</p>' + svg("own", T("持有的算力", "Computing held"), True, " tall") + "</section>"
        H += sec(T("每家有多少，用谁的芯片", "How much each holds, and whose chips"), T(f"{self.qn(oq)}末。谷歌大多数算力来自自己的 TPU，亚马逊有四成是自研的 Trainium，其他公司基本靠英伟达。", f"At the end of {self.qn(oq)}. Most of Google’s computing is its own TPUs and about four tenths of Amazon’s is its own Trainium. The others rely on Nvidia."), table([T("持有者", "Owner"), T("算力（H100）", "H100 equivalents"), T("占全球", "World share"), T("相当于一年前", "On a year ago"), T("英伟达占比", "Nvidia chips"), T("第二来源", "Second source")], rows), None, True)
        H += sec(T(f"实际在用的：{nm(lb[0])}最多", f"In use: {nm(lb[0])} has the most"), T(f"{Y} 年底各模型公司能用的算力，包括租来的。长条是可能的范围，竖线是最可能的数。", f"What each lab could use at the end of {Y}, rented computing included. The bar is the likely range and the line the best estimate."),
                 f'<div class="bk b2"><div class=h><span></span><span></span><span>{T("H100 块数", "H100s")}</span><span>{T("相当于一年前", "On a year ago")}</span></div>{lr}</div>', "lab")
        H += sec(T(f"芯片运去了哪里：美国占 {I['United States'][1] / w * 100:.0f}%", f"Where the chips went: {I['United States'][1] / w * 100:.0f}% to the US"), T(f"{self.qn(iq)}各地新增的算力，由贸易数据推算。中国一行包括华为等本国产的芯片。马来西亚、印度、印尼的增长来自云厂商和中国公司租用的海外机房。", f"Computing added in {self.qn(iq)}, worked out from trade data. China includes chips made at home by Huawei and others. Growth in Malaysia, India and Indonesia comes from cloud companies and from sites rented by Chinese firms."),
                 table([T("国家和地区", "Country"), T("新增算力（H100）", "Added, H100s"), T("占全球", "World share"), T("金额", "Value"), T("相当于一年前", "On a year ago"), T("累计", "In all")], crow), "imp", True)
        qas = [(T("哪家公司的 AI 算力最多？", "Which company has the most AI computing?"), T(f"{OWN[L[0]][0]}，{self.qn(oq)}末约 {self.h(own[L[0]], True)}的等值算力，占全球 {own[L[0]] / tot * 100:.0f}%，其中大部分是自己的 TPU。", f"{OWN[L[0]][1]}, with about {self.h(own[L[0]])} H100 equivalents at the end of {self.qn(oq)}, {own[L[0]] / tot * 100:.0f}% of the world’s total and mostly its own TPUs.")),
               (T("OpenAI 有多少算力？", "How much computing does OpenAI have?"), T(f"{Y} 年底约 {self.h(U['OpenAI'][0], True)}的等值算力，可能的范围是 {self.h(U['OpenAI'][1])}到 {self.h(U['OpenAI'][2])}块。这些主要租自微软、甲骨文、CoreWeave 等公司。", f"About {self.h(U['OpenAI'][0])} H100 equivalents at the end of {Y}, with a likely range of {self.h(U['OpenAI'][1])} to {self.h(U['OpenAI'][2])}. Most is rented from Microsoft, Oracle, CoreWeave and others.")),
               (T("“违规流入中国”的数字可靠吗？", "How reliable is the figure for smuggled chips?"), T("这是研究机构根据执法案例和市场信息的估算，误差很大，只能看量级。", "It is a research estimate built from enforcement cases and market reports. The error is large, so read it only as an order of magnitude."))]
        H += faq(qas, zh)
        H += foot(self.note("e"), [("/industry/power/datacenters.html", T("数据中心地图", "Data-centre map")), ("/industry/spacex/ai.html", T("SpaceX 的算力业务", "SpaceX’s computing business")), (BASE + "deals.html", T("算力大合同", "Big contracts"))], zh)
        return self.write(BASE + "owners.html", T("谁拥有最多 AI 算力：谷歌、微软、OpenAI、各国对比", "Who Owns the Most AI Compute: Companies, Labs and Countries"), T(f"谷歌约 {self.h(own['Google'], True)}等值算力，居第一。各公司持有量、OpenAI、Anthropic 等模型公司的用量，以及美国、中国、马来西亚等各国新增算力。", f"Google holds about {self.h(own['Google'])} H100 equivalents, the most of any company. Holdings by company, computing used by OpenAI, Anthropic and other labs, and what each country is adding."), H, qas, ch, alt)

    # ------------------------------------------------------------ rental prices
    def rent(self):
        T, S, C, zh = self.T, self.S, self.C, self.zh
        R, ix = self.D["rent"], C["index"]
        A, O, now = R["az"], R["oci"], ix["now"]
        ch, alt = {}, {}
        m = lambda v: "—" if v is None else f"${v:.2f}"  # noqa: E731
        d1 = self.day(ix["d1"], True)
        # one H100, seven prices
        L = [(T("微软 Azure，随用随付", "Microsoft Azure, on demand"), T("标价", "list price"), A["H100"]["od"], "v"), (T("甲骨文，随用随付", "Oracle, on demand"), T("标价", "list price"), O["H100"], "g"), (T("Azure，签 1 年", "Azure, one-year term"), "", A["H100"]["y1"], "v"), (T("Azure，签 3 年", "Azure, three-year term"), "", A["H100"]["y3"], "v"),
             (T("算力租赁公司，市场均价", "Specialist clouds, market average"), d1, now["H100"], "a"), (T("Azure，闲时低价", "Azure, spot"), T("随时可能被收回", "can be withdrawn at any time"), A["H100"]["spot"], "s")]
        L = sorted((x for x in L if x[2]), key=lambda x: -x[2])
        ch["one"] = dict(t="rows", sub=T("租一块 H100，每小时多少美元", "One H100, dollars an hour"), r=[dict(n=a, s=b, v=v / L[0][2], t=m(v), c=c) for a, b, v, c in L], o=dict(val=80, lab=270))
        g = {k: v[1] / v[0] * 100 - 100 for k, v in ix["rows"].items()}
        IX = [(k, *ix["rows"][k], ix["fwd"][k]) for k in ("H100", "B200")]
        mx = max(r[2] for r in IX)
        ch["ix"] = dict(t="rows", sub=T("市场均价，美元/小时", "Market average, dollars an hour"), r=[x for k, a, b, f in IX for x in (dict(n=k, s=T("2025 年 11 月", "November 2025"), v=a / mx, t=m(a), c="g"), dict(n=k, s=T("当时市场预期一年后", "what was then expected"), v=f / mx, t=m(f), c="s"), dict(n=k, s=T("现在", "now"), v=b / mx, t=m(b), c="a"))], o=dict(val=80, lab=230))
        order = ["GB200", "B300", "GB300", "B200", "H200", "H100", "MI355X", "MI300X", "A100"]
        rows = [[k, m(now.get(k)), m(A.get(k, {}).get("od")), m(A.get(k, {}).get("y1")), m(A.get(k, {}).get("y3")), m(A.get(k, {}).get("spot")), m(O.get(k))] for k in order if k in A or k in O]
        # CoreWeave
        W = S["CRWV"]
        q = max(W["rev"])
        Q = [x for x in W["rev"]]
        ch["crwv"] = dict(t="line", f="m", lo=0, x=[f"{x[:4]}-{int(x[5]) * 3:02d}-28" for x in Q], s=[dict(n=T("资本开支", "Capital spending"), c="g", y=[round(W["capex"][x] * 1000) for x in Q]), dict(n=T("收入", "Revenue"), c="a", y=[round(W["rev"][x] * 1000) for x in Q]), dict(n=T("折旧", "Depreciation"), c="v", y=[round(W["dep"][x] * 1000) for x in Q]), dict(n=T("利息", "Interest"), c="p", y=[round(W["int"][x] * 1000) for x in Q])],
                          num=[self.b(W["rev"][q], 1), pct(W["rev"][q] / W["rev"][back(q, 4)] * 100 - 100, 0), T(f"收入，{self.qn(q)}", f"revenue, {self.qn(q)}")], sub=T("每季度，百万美元以上按亿计", "Each quarter") if not zh else "每季度")
        NE = [[n["n"], self.b(n["rev"], 1), self.col(n["g"]), self.b(n["rpo"]), n["capex"][0 if zh else 1] + T("美元", ""), n["gw"][0 if zh else 1]] for n in C["neo"]]
        # the calculator starts from the B200: chip price, market rent, power
        cp = {c["n"]: c for c in self.E["chips"]}
        K = {k: dict(c=round(cp[k]["usd"] * 1.5 / 1000) * 1000, r=now[k], w=round(cp[k]["w"] * 1.8 / 100) / 10) for k in ("H100", "B200", "B300")}
        kn = lambda i, lb, a, b, st, v: f'<div class="kn"><label for="{i}">{lb}</label><span class="mo"><b class="n" id="{i}v"></b></span><input class="rg" type="range" id="{i}" min="{a}" max="{b}" step="{st}" value="{v}"></div>'  # noqa: E731
        z = K["B200"]
        cal = (f'<section class="tp light" id="cal"><div class="cts"><div class="sg" id="pre">' + "".join(f'<button type="button" data-v="{k}"{" class=on" if k == "B200" else ""}>{k}</button>' for k in K) + f'</div></div><h2 data-s="pay">{T("买一块 GPU 出租，多久回本", "Buy a GPU and rent it out: when does it pay back?")}</h2>'
               f'<p class="sub">{T("先选型号，再拖动改成你的假设。成本按芯片价格的 1.5 倍估算，包括服务器和网络；耗电包括散热。", "Pick a model, then drag to your own assumptions. The cost starts at one and a half times the chip’s price, to cover the server and network; power includes cooling.")}</p>'
               f'<div class="res"><div><small id="po">{T("回本时间", "Pays back in")}</small><b id="py"></b></div><p id="pt"></p></div><div class="yb" id="yb"></div><div class="kgs kc">'
               + kn("c1", T("每块 GPU 的全部投入", "Cost for each GPU, all in"), 10000, 120000, 1000, z["c"]) + kn("c2", T("租金，每小时", "Rent an hour"), .5, 20, .05, z["r"]) + kn("c3", T("租出去的时间", "Share of hours rented"), 30, 100, 1, 85) + kn("c4", T("租金每年下降", "Rent falls each year by"), 0, 50, 1, 20)
               + kn("c5", T("耗电，千瓦", "Power, kilowatts"), .5, 5, .1, z["w"]) + kn("c6", T("电价和机房，每度电", "Power and building, per kWh"), .04, .4, .01, .18) + kn("c7", T("借款利率", "Borrowing rate"), 0, 15, .5, 9) + "</div></section>")
        H = head(T("算力租赁价格", "What computing costs to rent"), T(f"一块 H100 的市场均价是每小时 <b>{m(now['H100'])}</b>，比 {self.day(ix['d0'], True)}高 {g['H100']:.0f}%。当时市场预期它会跌到 {m(ix['fwd']['H100'])}。", f"An H100 rents for <b>{m(now['H100'])}</b> an hour on average, {g['H100']:.0f}% more than on {self.day(ix['d0'], True)}. The market then expected it to fall to {m(ix['fwd']['H100'])}."), m(now["H100"]), T(f"每块 H100 每小时，{d1}", f"an hour for one H100, {d1}"))
        H += sec(T(f"同一块 H100，最贵和最便宜差 {L[0][2] / L[-1][2]:.0f} 倍", f"The same H100 costs {L[0][2] / L[-1][2]:.0f} times as much in one place as another"), T("大云厂商的标价三年没变，包含整套服务；专做出租的公司便宜得多。", "The big clouds’ list prices have not moved in three years and include a full set of services. Specialists charge far less."), bars([(a, b, v / L[0][2], m(v), c) for a, b, v, c in L]).replace("bk", "bk wd", 1), "one").replace("<section>", '<section class="tp">', 1)
        H += sec(T("租金没有像预期那样下跌", "Rents did not fall as expected"), T(f"{self.day(ix['d0'], True)}到 {d1}。新芯片上市后，旧芯片本该降价。结果 H100 和 B200 都涨了五六成，主要因为大公司提前锁定了供应。", f"{self.day(ix['d0'], True)} to {d1}. Old chips should get cheaper as new ones arrive. Instead the H100 and B200 both rose by more than half, largely because big companies had locked up supply."),
                 bars([(k, w, v / mx, m(v), c) for k, a, b, f in IX for w, v, c in ((T("2025 年 11 月", "November 2025"), a, "g"), (T("当时市场预期一年后", "what was then expected"), f, "s"), (T("现在", "now"), b, "a"))]), "ix", True)
        H += sec(T("各型号价格", "Every model"), T(f"美元，每块 GPU 每小时。Azure 和甲骨文是官方标价（美国），{self.day(R['day'])}更新。", f"Dollars an hour for each GPU. Azure and Oracle are official US list prices, updated {self.day(R['day'])}."), table([T("型号", "Model"), T("市场均价", "Market average"), T("Azure 随用随付", "Azure on demand"), T("Azure 签 1 年", "Azure 1 year"), T("Azure 签 3 年", "Azure 3 years"), T("Azure 闲时", "Azure spot"), T("甲骨文", "Oracle")], rows))
        H += cal
        loss = W["rev"][q] - W["dep"][q] - W["int"][q]
        H += sec(T("专做出租的公司：CoreWeave 的账", "A company that does only this: CoreWeave"), T(f"{self.qn(q)}收入 {self.b(W['rev'][q], 1)}，折旧和利息加起来 {self.b(W['dep'][q] + W['int'][q], 1)}，占收入的 {(W['dep'][q] + W['int'][q]) / W['rev'][q] * 100:.0f}%。同一季度又投入 {self.b(W['capex'][q], 1)}，净亏 {self.b(-W['ni'][q], 1)}。", f"In {self.qn(q)} revenue was {self.b(W['rev'][q], 1)}. Depreciation and interest took {self.b(W['dep'][q] + W['int'][q], 1)}, {(W['dep'][q] + W['int'][q]) / W['rev'][q] * 100:.0f}% of it. It invested another {self.b(W['capex'][q], 1)} and lost {self.b(-W['ni'][q], 1)}."), svg("crwv", "CoreWeave", True), "crwv")
        H += sec(T("两家最大的上市算力租赁公司", "The two largest listed specialists"), T("最近一个季度，资本开支是 2026 年全年指引。", "Latest quarter; capital spending is guidance for 2026."), table([T("公司", "Company"), T("季度收入", "Quarterly revenue"), T("同比", "On the year"), T("手里的订单", "Backlog"), T("2026 年资本开支", "Spending in 2026"), T("电力", "Power")], NE).replace('class="tb"', 'class="tb gd2"'), None, True)
        _ = loss
        qas = [(T("租一块 H100 多少钱？", "How much does it cost to rent an H100?"), T(f"算力租赁公司的市场均价约 {m(now['H100'])} 每小时（{d1}）。Azure 标价 {m(A['H100']['od'])}，签三年降到 {m(A['H100']['y3'])}，甲骨文 {m(O['H100'])}。", f"About {m(now['H100'])} an hour on average from specialist clouds ({d1}). Azure lists {m(A['H100']['od'])}, or {m(A['H100']['y3'])} on a three-year term, and Oracle {m(O['H100'])}.")),
               (T("为什么 GPU 租金在涨？", "Why are GPU rents rising?"), T("用量涨得比供应快。新芯片优先给签了多年合同的大客户，其他人只能抢剩下的，连旧型号也跟着涨。", "Use is growing faster than supply. New chips go first to large customers with multi-year contracts, so everyone else competes for the rest, older models included.")),
               (T("GPU 能用几年？", "How long does a GPU last?"), T("会计上一般按五到六年折旧。2020 年的 A100 现在还能租出去，市场均价 " + m(now["A100"]) + " 每小时。", f"Accounts usually write them off over five or six years. The A100 of 2020 still rents, at {m(now['A100'])} an hour on average."))]
        H += faq(qas, zh)
        H += foot(T(f'市场均价来自 <a href="{ix["src"]}" target="_blank" rel="noopener">Silicon Data</a>，{d1}。', f'Market averages are from <a href="{ix["src"]}" target="_blank" rel="noopener">Silicon Data</a>, {d1}.'), [("/industry/llm/infra.html", T("大模型的推理成本", "The cost of running models")), ("/stock/CRWV.html", "CoreWeave"), (BASE + "chips.html", T("芯片出货", "Chip shipments"))], zh)
        return self.write(BASE + "rent.html", T("GPU 租赁价格：H100、H200、B200 每小时多少钱", "GPU Rental Prices: H100, H200, B200 and B300 per Hour"), T(f"H100 市场均价每小时 {m(now['H100'])}，一年涨 {g['H100']:.0f}%。Azure、甲骨文官方标价和闲时价对比，GPU 出租回本计算器，CoreWeave 的收入、折旧和利息。", f"An H100 rents for {m(now['H100'])} an hour on average, up {g['H100']:.0f}% in a year. Azure and Oracle list, reserved and spot prices, a payback calculator, and CoreWeave’s revenue, depreciation and interest."), H, qas, ch, alt, dict(cal=K))

    # ------------------------------------------------------------ contracts
    def deals(self):
        T, E, C, zh = self.T, self.E, self.C, self.zh
        i = 0 if zh else 1
        ch = {}
        A = C["ant"]
        LV = [d for d in C["deals"] if d["st"] != "off"]
        nm = lambda d: d["b"] if isinstance(d["b"], str) else d["b"][i]  # noqa: E731
        ST = {"on": T("已签约", "Signed"), "part": T("部分有条件", "Partly conditional"), "loi": T("意向", "Intent"), "off": T("已取消", "Dropped")}
        rows = "".join(f'<tr class="s-{d["st"]}" data-b="{nm(d)}"><td class="l">{nm(d)}</td><td class="l w">{d["s"][i]}<small>{d["y"][i]}</small></td><td>{self.b(d["usd"]) if d["usd"] else "—"}</td><td>{f"{d[chr(103) + chr(119)]:g} GW" if d["gw"] else "—"}</td><td>{d["d"]}</td><td><a class="st" href="{d["u"]}" target="_blank" rel="noopener">{ST[d["st"]]}</a></td></tr>' for d in sorted(C["deals"], key=lambda d: (d["st"] == "off", -(d["usd"] or 0), -(d["gw"] or 0))))
        by = {}
        for d in LV:
            by.setdefault(nm(d), [0, 0, 0])
            by[nm(d)][0] += d["usd"] or 0
            by[nm(d)][1] += 1
            by[nm(d)][2] += 0 if d["usd"] else d["gw"] or 0
        B = sorted(by, key=lambda k: -by[k][0])
        col = dict(zip(B, "vpsag"))
        sm = lambda k: T(f"{by[k][1]} 份合同", f"{by[k][1]} contract" + "s" * (by[k][1] > 1)) + (T(f"，另有 {by[k][2]:g} GW 没公布金额", f", and {by[k][2]:g} GW with no price given") if by[k][2] else "")  # noqa: E731
        ch["buy"] = dict(t="rows", sub=T("已公布的合同金额，最高可到", "Announced contract values, at most"), r=[dict(n=k, s=sm(k), v=by[k][0] / by[B[0]][0], t=self.b(by[k][0]), c=col[k]) for k in B], o=dict(val=130, lab=290))
        ch["ant"] = dict(t="rows", sub=T("Anthropic 招股书列出的承诺", "Commitments listed in Anthropic’s prospectus"), num=[self.b(A["commit"]), T("合计", "in all"), T("到 2026 年 9 月", "at September 2026")], r=[dict(n=n[i], s="", v=v / A["by"][0][1], t=self.b(v), c=c) for n, v, c in A["by"]], o=dict(val=130, lab=290))
        RV = E["rev"]
        X = sorted({d for c in ("OpenAI", "Anthropic") for d, _ in RV[c] if d >= "2024-01"})
        y = {c: [dict(map(tuple, RV[c])).get(d) for d in X] for c in ("OpenAI", "Anthropic")}
        def fill(v):
            """Straight lines between the reported dates, so that both can be read at every one."""
            import datetime as dt
            k = [j for j, a in enumerate(v) if a is not None]
            t = [dt.date.fromisoformat(d).toordinal() for d in X]
            out = []
            for j in range(len(v)):
                a, b = max((p for p in k if p <= j), default=None), min((p for p in k if p >= j), default=None)
                out.append(None if a is None or b is None else round(v[a] if a == b else v[a] + (v[b] - v[a]) * (t[j] - t[a]) / (t[b] - t[a]), 2))
            return out
        yf = {c: fill(v) for c, v in y.items()}
        ch["rev"] = dict(t="line", f="m", x=X, s=[dict(n=c, c=k, y=[None if v is None else round(v * 1000) for v in yf[c]]) for c, k in (("OpenAI", "v"), ("Anthropic", "a"))], num=[self.b(RV["Anthropic"][-1][1]), "Anthropic", self.day(RV["Anthropic"][-1][0], True)], sub=T("年化收入：最近一个月的收入乘以 12", "Yearly rate of revenue: the latest month times twelve"))
        an, op = RV["Anthropic"][-1], RV["OpenAI"][-1]
        ot = sorted(((k, v[-1][1], v[-1][0]) for k, v in RV.items() if k not in ("OpenAI", "Anthropic", "xAI") and v[-1][0] >= "2026"), key=lambda r: -r[1])
        yrs = A["commit"] / an[1]
        H = head(T("算力大合同", "The big computing contracts"), T(f"Anthropic 的招股书列出 <b>{self.b(A['commit'])}</b>的承诺，几乎全是算力和机房，相当于它现在 {yrs:.0f} 年的收入。", f"Anthropic’s prospectus lists <b>{self.b(A['commit'])}</b> of commitments, nearly all for computing and data centres. That is {yrs:.0f} years of its revenue at today’s rate."), self.b(sum(v[0] for v in by.values())), T("主要买家公布的合同合计，最高可到", "contracts announced by the main buyers, at most"))
        H += sec(T("谁签得最多", "Who has signed the most"), T("公布的金额很多是“最高可到”，也有几份可以提前退出，所以不等于一定会花掉。", "Many figures are “up to” amounts and several contracts can be ended early, so this is not money certain to be spent."), bars([(k, sm(k), by[k][0] / by[B[0]][0], self.b(by[k][0]), col[k]) for k in B]).replace("bk", "bk wd", 1), "buy").replace("<section>", '<section class="tp">', 1)
        H += (f'<section class="light"><div class="cts"><div class="sg" id="df"><button type="button" class="on" data-v="">{T("全部", "All")}</button>' + "".join(f'<button type="button" data-v="{k}">{k}</button>' for k in B) + f'</div></div><h2 data-s="dl">{T("合同清单", "Contract by contract")}</h2><p class="sub">{T("点右边的状态看原始文件。", "The status links to the source.")}</p>'
              f'<div class="tw"><table class="tb dl" id="dl"><thead><tr><th class="l">{T("买方", "Buyer")}</th><th class="l">{T("供应方", "Supplier")}</th><th>{T("金额", "Value")}</th><th>{T("规模", "Size")}</th><th>{T("公布", "Announced")}</th><th>{T("状态", "Status")}</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
        H += sec(T("拆开看 Anthropic 的 9,009 亿" if abs(A["commit"] - 900.9) < .1 else "拆开看 Anthropic 的承诺", "Inside Anthropic’s commitments"), T("按供应商。到 2026 年 9 月，加上随后签的几份。", "By supplier, at September 2026 plus contracts signed soon after."), bars([(n[i], "", v / A["by"][0][1], self.b(v), c) for n, v, c in A["by"]]).replace("bk", "bk wd", 1)
                 + tiles([(T("未来 12 个月要付", "Due within 12 months"), self.b(A["y1"], 1), T(f"三季度收入 {self.b(A['q3rev'], 1)}", f"third-quarter revenue was {self.b(A['q3rev'], 1)}"), ""), (T("2030 年底前要付", "Due by the end of 2030"), self.b(A["by2030"]), T("占总额的一半", "half the total"), ""), (T("可以取消或有条件", "Can be cancelled or conditional"), self.b(A["cancel"]), T(f"占 {A['cancel'] / A['commit'] * 100:.0f}%", f"{A['cancel'] / A['commit'] * 100:.0f}% of the total"), ""), (T("二季度算力占收入", "Computing as a share of revenue, Q2"), f"{A['q2comp'] / A['q2rev'] * 100:.0f}%", T("2025 年一季度是 251%", "251% in the first quarter of 2025"), "")]), "ant")
        H += sec(T("付得起吗：看收入", "Can they pay? Look at revenue"), T(f"Anthropic 的年化收入到 {self.day(an[0], True)}是 {self.b(an[1])}，OpenAI 是 {self.b(op[1])}。合同能不能兑现，取决于这两条线。", f"Anthropic’s yearly rate was {self.b(an[1])} on {self.day(an[0], True)} and OpenAI’s {self.b(op[1])}. Whether the contracts are honoured depends on these two lines."), svg("rev", T("年化收入", "Yearly rate of revenue"), True)
                 + f'<p class="sub mt">{T("其他模型公司的年化收入：", "Other labs: ")}' + T("，", ", ").join(f"{k.split(' (')[0]} {self.b(v, 1)}" for k, v, _ in ot) + T("。", ".") + "</p>", "rev", True)
        qas = [(T("Anthropic 承诺了多少算力支出？", "How much has Anthropic committed to computing?"), T(f"招股书列出的总承诺是 {self.b(A['commit'])}，其中 {self.b(A['cancel'])}可以取消或有条件，{self.b(A['y1'], 1)}在未来 12 个月到期。", f"Its prospectus lists {self.b(A['commit'])} in all. {self.b(A['cancel'])} can be cancelled or is conditional, and {self.b(A['y1'], 1)} falls due within 12 months.")),
               (T("这些数字会重复计算吗？", "Are any of these counted twice?"), T("同一份合同只列一次。但上下游之间会重叠：微软租 Nscale 的算力，再卖给 OpenAI，两份合同都是真的，最终用户的钱只有一份。", "Each contract is listed once, but links in the chain overlap. Microsoft rents from Nscale and sells to OpenAI: both contracts are real, yet the final customer pays only once.")),
               (T("有合同被取消过吗？", "Have any been dropped?"), T("有。OpenAI 退出了挪威的项目，阿比林的扩建也没有签成。甲骨文 12 月说，部分合同因为美国新规被移出订单。", "Yes. OpenAI left its Norway project and the Abilene extension was never signed. In December Oracle said some contracts had left its backlog because of a new US rule."))]
        H += faq(qas, zh)
        H += foot(self.note("e"), [("/industry/llm/", T("大模型排名", "Large models")), ("/industry/spacex/ai.html", T("SpaceX 的算力业务", "SpaceX’s computing business")), (BASE + "capex.html", T("云厂商的资本开支", "Cloud capital spending"))], zh)
        js = dict(dl=[[nm(d), d["s"][i], self.b(d["usd"]) if d["usd"] else f'{d["gw"]:g} GW', d["usd"] or 0, d["st"]] for d in C["deals"]], dn=ST)
        return self.write(BASE + "deals.html", T("AI 算力大合同：OpenAI、Anthropic、Meta 向谁买、买多少", "AI Compute Contracts: What OpenAI, Anthropic and Meta Signed"), T(f"OpenAI、Anthropic、Meta、微软公布的算力合同合计最高 {self.b(sum(v[0] for v in by.values()))}。逐份列出供应商、金额、规模和状态，拆解 Anthropic 招股书的承诺，对比两家的收入。", f"Computing contracts announced by OpenAI, Anthropic, Meta and Microsoft add up to as much as {self.b(sum(v[0] for v in by.values()))}. Supplier, value, size and status of each, Anthropic’s commitments in detail, and the labs’ revenue."), H, qas, ch, None, js)

    # ------------------------------------------------------------ supply chain
    def supply(self):
        T, E, C, zh = self.T, self.E, self.C, self.zh
        i = 0 if zh else 1
        ch, alt = {}, {}
        W = E["cowos"]
        Q = list(W)
        q = Q[-1]
        ch["cw"] = dict(t="cols", f="k", lab=60, l=[self.qs(x) for x in Q], s=[dict(n=T("片晶圆", "wafers"), c="v", y=[W[x] for x in Q])], num=[self.h(W[q] / 1000) if zh else f"{W[q]:,.0f}", pct(W[q] / W[back(q, 4)] * 100 - 100, 0), T(f"{self.qn(q)}，同比", f"{self.qn(q)}, on the year")], sub=T("全球 CoWoS 类封装的产量，每季度多少片晶圆", "World output of CoWoS-type packaging, wafers a quarter"))
        SH, sq = E["share"], max(E["share"])
        SQ = [x for x in SH]
        N = {"NVIDIA": (T("英伟达", "Nvidia"), "v"), "Google": (T("谷歌", "Google"), "s"), "Amazon": (T("亚马逊", "Amazon"), "a"), "AMD": ("AMD", "p"), "Other": (T("其他", "Others"), "g")}
        V = {}
        for k, j, sub in (("c", 0, T("占全球 CoWoS 封装的比例", "Share of the world’s CoWoS packaging")), ("h", 1, T("占全球 HBM 内存的比例", "Share of the world’s HBM memory")), ("l", 2, T("占全球最先进逻辑芯片产能的比例", "Share of the world’s most advanced logic capacity"))):
            V[k] = dict(sub=sub, s=[dict(n=n, c=c, y=[SH[x].get(m, [0] * 4)[j] for x in SQ]) for m, (n, c) in N.items() if not (k == "l" and m == "Other")], num=[f"{SH[sq]['NVIDIA'][j]:.0f}%", T("英伟达", "Nvidia"), self.qn(sq)])
        ch["who"], alt["who"] = dict(t="cols", stack=1, f="p", l=[self.qs(x) for x in SQ], **V["c"]), V
        B = E["bom"]
        od = [k for k in ("B300", "B200", "MI355X", "MI350X", "TPU v7", "TPU v6e", "Trainium2") if k in B]
        P = [(T("HBM 内存", "HBM memory"), 2, "a"), (T("计算芯片", "Processor"), 0, "v"), (T("CoWoS 封装", "CoWoS packaging"), 1, "s"), (T("其他", "Other"), 3, "g")]
        ch["bom"] = dict(t="cols", stack=1, f="d0", l=od, s=[dict(n=n, c=c, y=[B[k][j] for k in od]) for n, j, c in P], num=[f"${sum(B['B300']):,.0f}", T("一块 B300", "for a B300"), self.qn(max(E["share"]))], sub=T("制造一块芯片的材料和代工成本，美元", "What it costs to make one chip, in dollars"))
        hb = B["B300"][2] / sum(B["B300"]) * 100
        pr = next(c["usd"] for c in E["chips"] if c["n"] == "B300")
        S = C["supply"]
        G = "".join(f'<div><h3>{t["n"][i]}<em class="{"on" if t["k"] == "hot" else "mid"}">{T("很紧", "Tight") if t["k"] == "hot" else T("在缓解", "Easing")}</em></h3><p>{t["zh" if zh else "en"]} {self.link(t["l"][0], t["l"][1][i])}</p></div>' for t in C["tight"])
        H = head(T("算力供应链", "The supply chain"), T(f"一块 B300 的制造成本约 {sum(B['B300']):,.0f} 美元，其中 <b>{hb:.0f}%</b> 是 HBM 内存。卖价约 {pr:,.0f} 美元。", f"A B300 costs about ${sum(B['B300']):,.0f} to make and <b>{hb:.0f}%</b> of that is HBM memory. It sells for about ${pr:,.0f}."), f"{hb:.0f}%", T("制造成本花在内存上", "of the cost of making it is memory"))
        H += f'<section class="tp"><h2 data-s="bom">{T("一块 AI 芯片的钱花在哪", "What goes into the cost of an AI chip")}</h2><p class="sub" id="bom-t">{ch["bom"]["sub"]}{T(f"，{self.qn(sq)}。", f", {self.qn(sq)}.")}</p>' + svg("bom", T("成本构成", "Cost make-up"), True, " tall") + "</section>"
        H += sec(T("现在卡在哪里", "Where it is stuck"), "", f'<div class="mk">{G}</div>', None, True)
        H += sec(T(f"封装产能一年增长 {W[q] / W[back(q, 4)] * 100 - 100:.0f}%", f"Packaging output grew {W[q] / W[back(q, 4)] * 100 - 100:.0f}% in a year"), T(f"没有这道工序，计算芯片和 HBM 就装不到一起。媒体估计台积电 2026 年底每月能做 {S['cowos26'][0]}，2027 年 {S['cowos27'][0]}。", f"Without this step the processor and its HBM cannot be joined. Press estimates put TSMC’s capacity at {S['cowos26'][1]} wafers a month at the end of 2026 and {S['cowos27'][1]} in 2027."), svg("cw", "CoWoS"), "cw")
        H += f'<section class="light">{ctl("who", [("c", "CoWoS"), ("h", "HBM"), ("l", T("先进逻辑", "Logic"))])}<h2 data-s="who">{T(f"英伟达用掉 {SH[sq]["NVIDIA"][0]:.0f}% 的封装、{SH[sq]["NVIDIA"][1]:.0f}% 的 HBM", f"Nvidia takes {SH[sq]["NVIDIA"][0]:.0f}% of the packaging and {SH[sq]["NVIDIA"][1]:.0f}% of the HBM")}</h2><p class="sub" id="who-t">{V["c"]["sub"]}</p>' + svg("who", T("占比", "Share"), True) + f'<p class="sub mt">{T(f"计算芯片本身不缺：所有 AI 芯片加起来只占最先进产能的 {sum(v[2] for k, v in SH[sq].items() if k != "Other"):.0f}%，其余是手机和电脑芯片。", f"The processors themselves are not scarce. All AI chips together use only {sum(v[2] for k, v in SH[sq].items() if k != "Other"):.0f}% of the most advanced capacity; the rest goes to phones and computers.")}</p></section>'
        H += sec(T("台积电：几乎所有 AI 芯片都经过它", "TSMC, through which nearly every AI chip passes"), T("2026 年三季度。", "Third quarter of 2026."), tiles([(T("季度收入", "Revenue"), self.b(S["tsmc_rev"], 1), T(f"同比增长 {S['tsmc_g']}%", f"up {S['tsmc_g']}% on the year"), ""), (T("高性能计算占收入", "High-performance computing"), f"{S['tsmc_hpc']}%", T("AI 芯片算在这一类里", "of revenue; AI chips are in this group"), ""), (T("2026 年资本开支", "Capital spending in 2026"), S["tsmc_capex"][i], T("大部分用于先进制程和封装", "mostly for advanced processes and packaging"), "")]).replace('"nw"', '"nw n3"')
                 + f'<p class="sub mt">{self.link("/industry/taiwan-revenue/", T("每月看台湾 32 家供应链公司的营收", "Monthly revenue of 32 Taiwanese suppliers"))}</p>')
        qas = [(T("造一块 B300 要多少钱？", "What does it cost to make a B300?"), T(f"约 {sum(B['B300']):,.0f} 美元，包括 HBM {B['B300'][2]:,.0f}、封装 {B['B300'][1]:,.0f}、计算芯片 {B['B300'][0]:,.0f}。这是研究机构的估算，不包括研发。", f"About ${sum(B['B300']):,.0f}: ${B['B300'][2]:,.0f} for HBM, ${B['B300'][1]:,.0f} for packaging and ${B['B300'][0]:,.0f} for the processor. This is a research estimate and leaves out development.")),
               (T("CoWoS 是什么？", "What is CoWoS?"), T("台积电的一种先进封装，把计算芯片和 HBM 内存并排放在同一块底座上，让数据传得更快。主流 AI 芯片几乎都要用。", "A TSMC packaging method that sets the processor and its HBM side by side on one base so data moves faster. Nearly every leading AI chip needs it or something similar.")),
               (T("AI 芯片会不会挤占手机芯片产能？", "Do AI chips crowd out phones?"), T("计算芯片这边影响不大，内存这边很明显：HBM 占用了 DRAM 产能，普通内存跟着涨价。", "Hardly for processors, but clearly for memory: HBM uses DRAM capacity, and ordinary memory has become dearer."))]
        H += faq(qas, zh)
        H += foot(self.note("e"), [("/industry/memory/hbm.html", "HBM"), ("/industry/optical/", T("光模块", "Optical modules")), ("/industry/power/", T("电力", "Power"))], zh)
        return self.write(BASE + "supply.html", T("AI 芯片供应链：HBM、CoWoS 封装和一块 B300 的成本", "AI Chip Supply Chain: HBM, CoWoS and What a B300 Costs"), T(f"一块英伟达 B300 的制造成本约 {sum(B['B300']):,.0f} 美元，{hb:.0f}% 是 HBM。CoWoS 产能逐季数据，英伟达、谷歌、亚马逊各占多少，哪些环节最紧。", f"An Nvidia B300 costs about ${sum(B['B300']):,.0f} to make, {hb:.0f}% of it HBM. CoWoS output by quarter, who takes how much, and which links are tightest."), H, qas, ch, alt)

    # ------------------------------------------------------------ China
    def china(self):
        T, E, C, zh, iq = self.T, self.E, self.C, self.zh, self.iq
        i = 0 if zh else 1
        ch = {}
        I = E["imp"]
        Q = [x for x in I if x >= "2023Q1"]
        v = [I[x]["China"][1] for x in Q]
        w = [v[j] / sum(a[1] for a in I[x].values()) * 100 for j, x in enumerate(Q)]
        ch["imp"] = dict(t="cols", f="k", l=[self.qs(x) for x in Q], s=[dict(n=T("新增算力", "computing added"), c=GOLD, y=[round(a * 1000) for a in v])], notes=[T(f"占全球 {a:.0f}%", f"{a:.0f}% of the world") for a in w], num=[self.h(v[-1]), pct(v[-1] / v[-5] * 100 - 100, 0), T(f"{self.qn(iq)}，同比", f"{self.qn(iq)}, on the year")], sub=T("中国每季度新增的算力，折算成 H100 块数，包括国产芯片", "Computing added in China each quarter, in H100 equivalents, home-made chips included"))
        ch["shr"] = dict(t="line", f="p", lo=0, x=[f"{x[:4]}-{int(x[5]) * 3:02d}-28" for x in Q], s=[dict(n=T("中国占比", "China"), c=GOLD, y=[round(a, 1) for a in w], fill=1)], num=[f"{w[-1]:.0f}%", "", self.qn(iq)], sub=T("占全球当季新增算力的比例", "Share of the computing added worldwide in the quarter"))
        by = sorted(E["cnby"].items(), key=lambda r: -r[1])
        # listed designers
        CN = self.D["cn"]
        nm = {"688256": ("寒武纪", "Cambricon", "a"), "688041": ("海光信息", "Hygon", "v"), "688795": ("摩尔线程", "Moore Threads", "s"), "688802": ("沐曦股份", "MetaX", "p")}
        cq = max(CN["688256"]["q"])
        L = [back(cq, j) for j in range(10, -1, -1)]
        ch["rev"] = dict(t="cols", stack=1, f="n", l=[self.qs(x) for x in L], s=[dict(n=nm[k][i], c=nm[k][2], y=[(CN[k]["q"].get(x) or [None])[0] for x in L]) for k in nm], num=[f"{sum(CN[k]['q'][cq][0] for k in nm if cq in CN[k]['q']):.0f}", T("亿元", "×¥100m"), self.qn(cq)], sub=T("每季度收入，亿元", "Quarterly revenue, hundreds of millions of yuan"))
        rows = []
        for k in nm:
            z = CN[k]["q"]
            a, b = z[cq], z.get(back(cq, 4))
            rows.append([nm[k][i], T(f"{a[0]:.1f} 亿元", f"¥{a[0] / 10:.2f}bn"), self.col(a[0] / b[0] * 100 - 100) if b and b[0] else "—", T(f"{a[1]:.1f} 亿元".replace("-", "−"), f"¥{a[1] / 10:.2f}bn".replace("¥-", "−¥")), T(f"{sum(z[back(cq, j)][0] for j in range(4)):.0f} 亿元", f"¥{sum(z[back(cq, j)][0] for j in range(4)) / 10:.1f}bn") if all(back(cq, j) in z for j in range(4)) else "—"])
        hw = C["hw"]
        Hb = [(T("华为昇腾", "Huawei Ascend"), T(f"{hw['hu'][0]:g} 百万块" if not zh else f"{hw['hu'][0] * 100:.0f} 万块", f"{hw['hu'][0]:g} million chips"), hw["hu"][1], GOLD), (T("英伟达", "Nvidia"), T(f"{hw['nv'][0] * 100:.0f} 万块", f"{hw['nv'][0]:g} million chips"), hw["nv"][1], "v")]
        ch["hw"] = dict(t="rows", sub=T(f"{hw['y']} 年全年的产量，折算成 H100 块数", f"Output in {hw['y']}, in H100 equivalents"), r=[dict(n=n, s=s, v=x / hw["nv"][1], t=self.h(x * 1000), c=c) for n, s, x, c in Hb], o=dict(val=130, lab=200))
        H = head(T("中国算力", "Computing in China"), T(f"{self.qn(iq)}中国新增 <b>{self.h(v[-1], True)}</b>的等值算力，占全球 {w[-1]:.0f}%，三年前是 {w[max(0, len(w) - 13)]:.0f}%。" if len(w) > 12 else f"{self.qn(iq)}中国新增 <b>{self.h(v[-1], True)}</b>的等值算力，占全球 {w[-1]:.0f}%。", f"China added <b>{self.h(v[-1])}</b> H100 equivalents in {self.qn(iq)}, {w[-1]:.0f}% of the world’s total."), f"{w[-1]:.0f}%", T(f"占全球新增算力，{self.qn(iq)}", f"of the world’s new computing, {self.qn(iq)}"))
        H += f'<section class="tp"><h2 data-s="imp">{T("每个季度新增多少", "Added each quarter")}</h2><p class="sub" id="imp-t">{ch["imp"]["sub"]}</p>' + svg("imp", T("中国新增算力", "China’s new computing")) + f'<p class="sub mt">{T(f"{self.qn(iq)}的来源：", f"In {self.qn(iq)} it came from ")}' + T("，", ", ").join(f"{self.mk(k)} {self.h(a)}" for k, a in by) + T("。另有一部分经第三方违规流入，没有算在内。", ". Chips smuggled through third countries are not included.") + "</p></section>"
        H += sec(T(f"华为的产量约是英伟达的 {hw['hu'][1] / hw['nv'][1] * 100:.0f}%", f"Huawei makes about {hw['hu'][1] / hw['nv'][1] * 100:.0f}% as much computing as Nvidia"), T(f"{hw['y']} 年全年。块数约是英伟达的四分之一，算力差得更多，因为单块昇腾只有 B300 的几分之一。限制产量的主要是 HBM，中国还造不出足够多的先进内存。", f"For all of {hw['y']}. Huawei makes about a quarter as many chips, and each is worth a fraction of a B300. Output is limited mainly by HBM, which China cannot yet make in volume."), bars([(n, s, x / hw["nv"][1], self.h(x * 1000), "a" if c == GOLD else c) for n, s, x, c in Hb]) , "hw", True)
        H += sec(T("华为昇腾路线图", "Huawei’s roadmap"), T("公司公布的计划。", "As announced by the company."), table([T("型号", "Model"), T("时间", "When"), T("内存", "Memory"), T("说明", "Notes")], [[a, b[i], c[i], d[i]] for a, b, c, d in C["ascend"]], 4).replace('class="tb"', 'class="tb gd"'))
        H += sec(T("四家上市的国产 AI 芯片公司", "Four listed Chinese AI-chip designers"), T(f"寒武纪和海光已经稳定盈利，摩尔线程和沐曦刚到盈亏平衡附近。单位亿元，到{self.qn(cq)}。", f"Cambricon and Hygon make steady profits; Moore Threads and MetaX are around break-even. Hundreds of millions of yuan, to {self.qn(cq)}."), svg("rev", T("季度收入", "Quarterly revenue"), True) + table([T("公司", "Company"), T("季度收入", "Revenue"), T("同比", "On the year"), T("季度净利润", "Net profit"), T("近四季收入", "Four quarters")], rows), "rev", True)
        H += sec(T("美国规则怎么一步步变的", "How the US rules have changed"), "", self.news(sorted(C["rules"], key=lambda r: r["date"], reverse=True)))
        qas = [(T("英伟达现在还能卖芯片给中国吗？", "Can Nvidia still sell to China?"), T("美国 2026 年 1 月起允许 H200 一档的芯片逐案审批，首批 8 月到货，但英伟达 11 月说已经停止发运，下季度按零收入做计划。更新的 B300 和 Rubin 一直不能卖。", "Since January 2026 the US has reviewed chips of the H200’s class case by case, and the first arrived in August. In November Nvidia said it had stopped shipping them and plans for no revenue there. The newer B300 and Rubin have never been allowed.")),
               (T("中国公司能租海外的算力吗？", "Can Chinese companies rent computing abroad?"), T("2026 年 11 月 19 日起，境外数据中心给中国公司提供超过约 760 块 H100 的算力，也要美国许可证。已有客户的，2027 年 2 月 17 日前要拿到。", "From 19 November 2026 a data centre anywhere needs a US licence to supply a Chinese company with more than about 760 H100s of computing. Existing suppliers have until 17 February 2027.")),
               (T("华为昇腾和英伟达差多少？", "How far behind Nvidia is Huawei?"), T("单块昇腾 910C 约等于 0.76 块 H100，B300 约等于 2.5 块。华为靠把更多芯片连在一起补差距，代价是耗电更多。", "An Ascend 910C equals about 0.76 of an H100 and a B300 about 2.5. Huawei makes up for it by linking more chips together, at the cost of more power."))]
        H += faq(qas, zh)
        H += foot(self.note("e"), ([("/a-share/leaders/", "A股板块龙头")] if zh else []) + [(BASE + "stocks.html", T("算力股", "Stocks")), ("/industry/llm/open.html", T("开源模型", "Open models"))], zh)
        return self.write(BASE + "china.html", T("中国 AI 算力：华为昇腾、寒武纪、海光和出口管制", "AI Compute in China: Huawei, Cambricon and Export Controls"), T(f"{self.qn(iq)}中国新增算力约 {self.h(v[-1], True)}等值，占全球 {w[-1]:.0f}%。华为昇腾路线图，寒武纪、海光信息、摩尔线程、沐曦股份的季度收入，美国出口规则时间线。", f"China added about {self.h(v[-1])} H100 equivalents in {self.qn(iq)}, {w[-1]:.0f}% of the world’s total. Huawei’s roadmap, quarterly revenue of Cambricon, Hygon, Moore Threads and MetaX, and a timeline of US rules."), H, qas, ch)

    # ------------------------------------------------------------ stocks
    def stocks(self):
        T, C, zh = self.T, self.C, self.zh
        z = "zh" if zh else "en"
        X = self.D["stocks"]
        R, wk, x = X["rows"], X["week"], X["x"]
        ch, alt = {}, {}
        md = {g["k"]: statistics.median([R[s[0]]["ytd"] for s in g["rows"] if s[0] in R and R[s[0]]["ytd"] is not None]) for g in C["stocks"]}
        def idx(n):
            """Each group: the median of its members' change since n weeks ago."""
            out = []
            for g in C["stocks"]:
                m = [wk[s[0]][-n:] for s in g["rows"] if s[0] in wk and wk[s[0]][-n] is not None]
                if len(m) > 1:
                    out.append(dict(n=g[z], c=g["c"], y=[round(statistics.median(a[j] / a[0] for a in m) * 100 - 100, 1) for j in range(n)]))
            return dict(x=x[-n:], s=out)
        V = {"y1": idx(53), "y3": idx(len(x))}
        b = max(md, key=md.get)
        nmz = {g["k"]: g[z] for g in C["stocks"]}
        ch["grp"] = dict(t="line", f="pc", marks=[[0, ""]], sub=T("每组股价涨跌的中位数", "Median price change of each group"), num=[pct(md[b], 0), nmz[b], T("今年", "this year")], **V["y1"])
        alt["grp"] = V
        G = sorted(C["stocks"], key=lambda g: -md[g["k"]])
        mx = max(abs(v) for v in md.values())
        cnt = {g["k"]: (sum(1 for s in g["rows"] if s[0] in R and (R[s[0]]["ytd"] or 0) > 0), sum(1 for s in g["rows"] if s[0] in R and R[s[0]]["ytd"] is not None)) for g in C["stocks"]}
        al = [s for g in C["stocks"] for s in g["rows"] if s[0] in R and R[s[0]]["ytd"] is not None]
        top, low = max(al, key=lambda s: R[s[0]]["ytd"]), min(al, key=lambda s: R[s[0]]["ytd"])
        j = 1 if zh else 2
        H = head(T("算力股", "AI compute stocks"), T(f"今年涨得最多的是{top[j]}，{pct(R[top[0]]['ytd'], 0)}；跌得最多的是{low[j]}，{pct(R[low[0]]['ytd'], 0)}。同样是 AI，差别很大。", f"{top[j]} has risen most this year, {pct(R[top[0]]['ytd'], 0)}, and {low[j]} has fallen most, {pct(R[low[0]]['ytd'], 0)}."), self.col(md[b]), T(f"{nmz[b]}，今年中位数", f"{nmz[b]}, median this year"))
        H += f'<section class="tp">{ctl("grp", [("y1", T("1 年", "1 year")), ("y3", T("3 年", "3 years"))])}<h2 data-s="grp">{T("五组股票，谁走得好", "Five groups compared")}</h2><p class="sub">{ch["grp"]["sub"]}</p>' + svg("grp", T("五组走势", "Five groups"), True, " tall") + "</section>"
        ch["yr"] = dict(t="rows", sub=T("每组今年涨跌的中位数", "Median change this year"), r=[dict(n=g[z], s=T(f"{cnt[g['k']][1]} 只里 {cnt[g['k']][0]} 只上涨", f"{cnt[g['k']][0]} of {cnt[g['k']][1]} up"), v=abs(md[g["k"]]) / mx, t=pct(md[g["k"]], 0), c="a" if md[g["k"]] > 0 else "g") for g in G], o=dict(val=80, lab=220))
        H += sec(T("今年的成绩", "This year"), T("每组的中位数，不受个别暴涨暴跌的影响。", "The middle company of each group, so one extreme move does not distort it."), bars([(g[z], T(f"{cnt[g['k']][1]} 只里 {cnt[g['k']][0]} 只上涨", f"{cnt[g['k']][0]} of {cnt[g['k']][1]} up"), abs(md[g["k"]]) / mx, self.col(md[g["k"]]), "a" if md[g["k"]] > 0 else "g") for g in G]), "yr", True)
        H += self.stocktable(C["stocks"], R, "stk", T("全部公司", "Every company"), None, False, ch)
        r = R["NVDA"]
        qas = [(T("算力概念股分哪几类？", "What kinds of AI compute stocks are there?"), T("芯片公司（英伟达、博通、AMD、台积电），云和模型公司（微软、谷歌、亚马逊、Meta、甲骨文、Anthropic），算力租赁（CoreWeave、Nebius），服务器和网络（戴尔、超微、Arista），以及中国的寒武纪、海光等。", "Chip makers such as Nvidia, Broadcom, AMD and TSMC; clouds and labs such as Microsoft, Alphabet, Amazon and Anthropic; rental companies such as CoreWeave and Nebius; servers and networks such as Dell, Supermicro and Arista; and Chinese designers such as Cambricon and Hygon.")),
               (T("英伟达现在的估值是多少？", "How is Nvidia valued?"), T(f"市值约 {r['cap'] / 100:.1f} 万亿美元" if zh and r["cap"] < 0 else f"市值约 {self.b(r['cap'])}，预期市盈率 {r['fpe']} 倍。", f"At about {self.b(r['cap'])}, or {r['fpe']} times expected profit.")),
               (T("算力租赁公司为什么波动特别大？", "Why do rental companies swing so much?"), T("它们大量借钱买芯片，收入又集中在少数几个客户。客户推迟付款、利率上升、租金下跌，都会马上影响能不能还债。", "They borrow heavily to buy chips and depend on a few customers. A delayed payment, a higher interest rate or lower rents quickly affects their ability to repay."))]
        H += faq(qas, zh)
        H += foot("", [("/industry/memory/stocks.html", T("存储股", "Memory stocks")), ("/industry/power/stocks.html", T("电力股", "Power stocks")), ("/us/leaders/", T("美股板块龙头", "US sector leaders"))], zh)
        return self.write(BASE + "stocks.html", T("AI 算力股：芯片、云、算力租赁、服务器和国产芯片", "AI Compute Stocks: Chips, Clouds, GPU Rental and Servers"), T(f"{len(al) + sum(1 for g in C['stocks'] for s in g['rows'] if s[0] in R and R[s[0]]['ytd'] is None)} 只算力股分五组：英伟达、博通、台积电、微软、CoreWeave、戴尔、寒武纪等。股价、涨跌、市盈率和市值，每个交易日更新。", "AI compute stocks in five groups: Nvidia, Broadcom, TSMC, Microsoft, CoreWeave, Dell, Cambricon and more. Prices, returns, P/E and market value, updated every trading day."), H, qas, ch, alt)


def main():
    te.g.OUT = ROOT
    D = json.load(open(os.path.join(ROOT, "data", "compute.json"), encoding="utf-8"))
    C = json.load(open(os.path.join(ROOT, "content", "compute.json"), encoding="utf-8"))
    out = []
    for lang in ("en", "zh"):
        P = Compute(lang, D, C)
        for f in (P.overview, P.capex, P.chips, P.makers, P.owners, P.rent, P.deals, P.supply, P.china, P.stocks):
            out.append(f())
    print("wrote", len(out), "AI compute pages")
    return out


if __name__ == "__main__":
    main()
