# -*- coding: utf-8 -*-
"""The new-drug section: /industry/biotech/ (overview) and its eight pages, + /zh/. The cancer vaccine page keeps its own
address and generator (gen_industry_onco.py) and only borrows the section's menu bar from here.

    python scripts/gen_industry_biotech.py

data/biotech.json refreshes by itself (update_biotech.py: trials, FDA list, quotes); content/biotech.json is kept by hand
(sales, deals, licences, calendar, events; its _doc says what and when). Plain charts are data for assets/zx/plot.js, the map of the
industry and the bars split by phase are in assets/zx/biotech.js. No cure claims and no advice on treatment anywhere.
"""
import datetime as dt
import json
import os
import re
import statistics

import gen_industry_tesla as te
import zx_ui
from biotech_sort import AREAS, KINDS

ROOT = te.ROOT
esc = zx_ui.esc
BASE = "/industry/biotech/"
VAX = "/industry/cancer-vaccine/"
DOMAIN = "https://zxcapitalgroup.com"
# (path, English, Chinese); the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "drugs.html", "Best Sellers", "重磅药"), (BASE + "glp1.html", "Weight Loss", "减肥药"), (BASE + "tech.html", "Technologies", "技术路线"), (BASE + "china.html", "China", "中国创新药"),
         (BASE + "approvals.html", "Approvals", "新药审批"), (BASE + "deals.html", "Deals", "并购与授权"), (BASE + "cxo.html", "CRO / CDMO", "CRO / CXO"), (BASE + "stocks.html", "Stocks", "创新药股票"), (VAX, "Cancer Vaccines", "癌症疫苗")]
sec, svg, ctl, tiles, bars, table, head, faq, foot, pct, cls = te.sec, te.svg, te.ctl, te.tiles, te.bars, te.table, te.head, te.faq, te.foot, te.pct, te.cls
AN = {k: (z, e) for k, z, e in AREAS}
KN = {k: (z, e) for k, z, e in KINDS}
SHORT_A = {"solid": ("实体瘤", "Solid tumours"), "blood": ("血癌", "Blood cancer"), "meta": ("肥胖糖尿病", "Obesity, diabetes"), "cardio": ("心肾", "Heart, kidney"), "immune": ("自身免疫", "Autoimmune"), "neuro": ("神经", "Neurology"), "psych": ("精神", "Psychiatry"),
           "infect": ("感染", "Infections"), "resp": ("呼吸", "Respiratory"), "liver": ("消化肝病", "Gut, liver"), "eye": ("眼科", "Eye"), "rare": ("罕见病", "Rare genetic"), "pain": ("疼痛麻醉", "Pain"), "other": ("其他", "Other")}
SHORT_K = {"small": ("小分子", "Small mol."), "mab": ("单抗", "Antibody"), "bi": ("双抗", "Bispecific"), "adc": ("ADC", "ADC"), "glp": ("GLP-1", "GLP-1"), "cell": ("细胞", "Cell"), "gene": ("基因", "Gene"), "rna": ("小核酸", "RNA"), "vac": ("疫苗", "Vaccine"), "radio": ("核药", "Radio"), "deg": ("降解", "Degrader")}
PHONE = dict(solid="Solid", blood="Blood", meta="Obesity", cardio="Heart", immune="Immune", neuro="Neuro", psych="Psych", infect="Infection", resp="Lung", liver="Gut, liver", eye="Eye", rare="Rare", pain="Pain", other="Other")   # row names on a phone
# steps of the CRO / CDMO page: key, names, what is done there
STEPS = [("d", "药物发现", "Discovery", "找到能起作用的分子", "Finding a molecule that works"), ("p", "临床前", "Preclinical", "在动物身上测安全性", "Safety tests in animals"), ("c", "临床试验", "Clinical trials", "找医院、招病人、管数据", "Hospitals, patients, data"),
         ("m", "化学药和多肽生产", "Chemistry & peptides", "合成原料，做成药", "Making small molecules"), ("b", "抗体和 ADC 生产", "Antibodies & ADCs", "用细胞生产大分子", "Growing large molecules"), ("g", "细胞和基因治疗", "Cell & gene", "做载体，改造细胞", "Vectors and modified cells"),
         ("t", "试剂、小鼠和仪器", "Supplies & tools", "卖给所有实验室", "Sold to every laboratory")]
PH = ("#5f8ff0", "#a684e6", "#f2b56b")   # phase 1, 2, 3


def tabs(lang, cur):
    """Breadcrumb and the section's own menu."""
    zh = lang == "zh"
    p, T = "/zh" if zh else "", (lambda a, b: a if zh else b)
    name = next(c if zh else e for u, e, c in PAGES if u == cur)
    me = T("创新药", "New Drugs")
    bc = f'<a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/industry/">{T("行业研究", "Industry")}</a><span>/</span>' + (f'<a href="{p}{BASE}">{me}</a><span>/</span>{name}' if cur != BASE else me)
    return (f'<div class="bar1"><div class="cr">{bc}</div><nav class="btb" aria-label="{T("创新药板块", "New drugs section")}">' + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{c if zh else e}</a>' for u, e, c in PAGES) + "</nav></div>"
            "<script>(function(n){var a=n.querySelector('[aria-current]');n.scrollLeft=a.offsetLeft-n.offsetLeft-(n.clientWidth-a.offsetWidth)/2})(document.querySelector('.btb'))</script>")


class Section:
    def __init__(self, lang, D, C):
        self.lang, self.zh, self.D, self.C = lang, lang == "zh", D, C
        self.p = "/zh" if self.zh else ""
        self.now = max(D["stocks"]["day"], D["trials"]["read"])
        self.facts()

    # ------------------------------------------------------------ words
    def T(self, a, b):
        return a if self.zh else b

    def usd(self, bn, d=None):
        """Billions of dollars the way each language says them."""
        if self.zh:
            v = bn * 10
            return f"{v:,.0f} 亿美元" if v >= 10 or v == round(v) else f"{v:.1f} 亿美元"
        return f"${bn:,.{(0 if bn >= 100 else 1) if d is None else d}f}B" if bn >= 1 else f"${bn * 1000:,.0f}M"

    def money(self, s):
        """'DKK 88.9B' as printed in the content file -> 889 亿丹麦克朗."""
        m = re.match(r"(\$|€|DKK |CHF )([\d.]+)B(\*?)", s or "")
        if not m:
            return "—"
        return f"{float(m[2]) * 10:,.0f} 亿{ {'$': '美元', '€': '欧元', 'DKK ': '丹麦克朗', 'CHF ': '瑞郎'}[m[1]] }{m[3]}" if self.zh else s

    def day(self, s, year=False):
        if len(s) == 10:
            return te.day(s, self.zh, year)
        if len(s) == 7:
            return f"{s[:4]} 年 {int(s[5:])} 月" if self.zh else f"{dt.date(int(s[:4]), int(s[5:]), 1):%b %Y}"
        return s

    def qt(self, e):
        y, k = e[:4], int(e[5:7]) // 3
        return f"{y} 年{'一二三四'[k - 1]}季度" if self.zh else f"Q{k} {y}"

    def co(self, o):
        return self.C["zh"].get(o, o) if self.zh else o

    def area(self, k, short=False):
        return (SHORT_A if short else AN)[k][0 if self.zh else 1]

    def kind(self, k, short=False):
        return (SHORT_K if short else KN)[k][0 if self.zh else 1]

    def tc(self, v, t):
        return f'<span class="{cls(v)}">{t}</span>'

    # ------------------------------------------------------------ figures used on more than one page
    def facts(self):
        D, C = self.D, self.C
        F = self.F = {}
        t = self.t = D["trials"]
        self.cell = t["cell"]
        F["n"], F["cn"] = t["n"], t["cn"]
        Y = self.Y = D["starts"]["years"]
        self.ys = sorted(Y)
        F["y"] = self.ys[-1]
        F["y1"] = self.ys[-2]                                  # the last full year
        fy = dict(C["fda_years"])
        rows = D["fda"]["rows"]
        bio = sum(bool(re.search(r"-[a-z]{4}$", r[1])) for r in rows)
        fy[str(D["fda"]["year"])] = [len(rows) - bio, bio, None, None, None]
        self.fy = {y: fy[y] for y in sorted(fy)}
        F["fda"], F["fy"] = len(rows), D["fda"]["year"]
        F["rec"] = max((sum(v[:2]), y) for y, v in self.fy.items() if y != str(F["fy"]))
        g = C["glp"]
        F["tz"] = [a + b for a, b in zip(g["mounjaro"], g["zepbound"])]
        F["dr"] = {r["n"]: r for r in C["drugs"]["rows"]}
        R = D["stocks"]["rows"]
        F["grp"] = {g["k"]: statistics.median(R[s[0]]["ytd"] for s in g["rows"] if s[0] in R) for g in C["stocks"]}   # median: one Moderna moves an average by 40 points
        F["lic"] = C["china"]["lic"]
        X = D["cxo"]
        F["cq"] = X["q"][-1]                                   # last quarter: date, median growth, how many grew, of how many
        F["cl"] = min(X["q"], key=lambda r: r[1])
        F["cx"] = {r[0]: r for r in C["cxo"]["rows"]}

    def says(self):
        """key: figure, what it is, the page in one or two sentences. The overview and the pages share it."""
        T, F, C, u = self.T, self.F, self.C, self.usd
        K, tz, L, m = F["dr"]["Keytruda"], F["tz"], F["lic"], C["ma"]
        both = F["dr"]["Mounjaro"]["s"] + F["dr"]["Zepbound"]["s"]
        a0, a1 = self.Y["2015"]["k"]["adc"], self.Y[F["y1"]]["k"]["adc"]
        G = {g["k"]: g["zh" if self.zh else "en"] for g in C["stocks"]}
        best, worst = max(F["grp"], key=F["grp"].get), min(F["grp"], key=F["grp"].get)
        rec = F["fda"] > F["rec"][0]
        return {
            "drugs": (u(K["s"]), T(f"Keytruda {C['drugs']['year']} 年销售额", f"Keytruda sales, {C['drugs']['year']}"),
                      T(f"单个品牌里 Keytruda 仍是第一，但礼来的替尔泊肽两个品牌合计 {u(both)}，已经超过它。2028 年 Keytruda、Eliquis 和 Opdivo 的美国保护一起到期。",
                        f"Keytruda is still the largest single brand, but Lilly's tirzepatide sells {u(both)} under two names. Keytruda, Eliquis and Opdivo all lose US protection in 2028.")),
            "glp1": (u(tz[-1] / 1000), T("礼来替尔泊肽最近一季销售额", "tirzepatide sales last quarter"),
                     T(f"礼来的替尔泊肽一个季度卖 {u(tz[-1] / 1000)}，一年涨了 {(tz[-1] / tz[-5] - 1) * 100:.0f}%，诺和诺德的司美格鲁肽已经不再增长。竞争转到口服药、价格和下一代三靶点药。",
                       f"Lilly's tirzepatide sold {u(tz[-1] / 1000)} in one quarter, {(tz[-1] / tz[-5] - 1) * 100:.0f}% more than a year earlier, while Novo's semaglutide has stopped growing. The contest is moving to pills, price and triple-target drugs.")),
            "tech": (f"{a0} → {a1}", T(f"每年新开的 ADC 试验，2015 到 {F['y1']} 年", f"new ADC trials a year, 2015 to {F['y1']}"),
                     T("十一类技术各走到哪一步。ADC 十年里增长最快，双抗和 GLP-1 其次；传统单抗的新试验已经在减少。", "How far eleven kinds of drug have come. ADCs grew fastest in ten years, then bispecifics and GLP-1 drugs; new trials of ordinary antibodies are falling.")),
            "china": (u(L[-1][1]), T(f"对外授权总额，{self.day(C['china']['lic_to'])}为止", f"licensed abroad in {L[-1][0]}, to {self.day(C['china']['lic_to'])}"),
                      T(f"中国公司把新药卖给海外的合同总额，两年里从 {u(L[0][1])}涨到 {u(L[-1][1])}以上。全球在研的公司试验里，{F['cn'] / F['n'] * 100:.0f}% 在中国有试验点。",
                        f"Contracts for Chinese drugs abroad went from {u(L[0][1])} to over {u(L[-1][1])} in two years. {F['cn'] / F['n'] * 100:.0f}% of all company-run trials have a site in China.")),
            "approvals": (str(F["fda"]), T(f"{F['fy']} 年 FDA 批准的新药", f"new drugs approved by the FDA in {F['fy']}"),
                          T(f"FDA 今年批了 {F['fda']} 个新药" + ("，1985 年有统计以来最多" if rec else "") + f"，之前的最高纪录是 {F['rec'][1]} 年的 {F['rec'][0]} 个。其中 {sum(1 for v in C['fda_names'].values() if v[6] == '1')} 个由中国公司研发。",
                            f"The FDA has approved {F['fda']} new drugs this year" + (", the most since records here begin in 1985" if rec else "") + f"; the earlier high was {F['rec'][0]} in {F['rec'][1]}. {sum(1 for v in C['fda_names'].values() if v[6] == '1')} came from Chinese companies.")),
            "deals": (u(m["q3"]), T("前三季度并购首付金额", "upfront takeover value, nine months"),
                      T(f"前三季度的收购已经超过去年全年的 {u(m['y25'])}。大药企在专利到期前抢买快上市的药，最大一笔是赛诺菲以 {u(41.0)}收购 Insmed。",
                        f"Nine months of takeovers already beat all of last year ({u(m['y25'])}). Large companies are buying nearly finished drugs before patents end; the largest is Sanofi's {u(41.0, 0)} purchase of Insmed.")),
            "cxo": (pct(F["cq"][1], 0), T(f"{F['cq'][3]} 家 A 股外包公司单季收入增速的中位数，{self.qt(F['cq'][0])}", f"median revenue growth of {F['cq'][3]} mainland contractors, {self.qt(F['cq'][0])}"),
                    T(f"替药企做研发、试验和生产的公司，收入增速从 {self.qt(F['cl'][0])}的 {pct(F['cl'][1], 0)} 恢复到 {pct(F['cq'][1], 0)}。新订单涨得比收入还快，最大的变数是美国会不会限制药明系。",
                      f"Growth at the companies that research, test and make drugs for others has recovered from {pct(F['cl'][1], 0)} in {self.qt(F['cl'][0])} to {pct(F['cq'][1], 0)}. New orders are rising faster still. The open question is whether Washington restricts the WuXi companies.")),
            "stocks": (pct(F["grp"][best], 0), T(f"{G[best]}，今年涨跌的中位数", f"{G[best]}, median this year"),
                       T(f"按中位数看，今年最好的一组是 {G[best]}（{pct(F['grp'][best], 0)}），最差的是 {G[worst]}（{pct(F['grp'][worst], 0)}）。" + ("对外授权创了纪录，中国公司的股价却没跟上。" if F["grp"]["hk"] < 0 and F["grp"]["cn"] < 0 else ""),
                         f"By the median stock, {G[best].lower()} did best this year ({pct(F['grp'][best], 0)}) and {G[worst].lower()} worst ({pct(F['grp'][worst], 0)}). " + ("Record licensing has not lifted Chinese shares." if F["grp"]["hk"] < 0 and F["grp"]["cn"] < 0 else ""))),
            "vax": (T("27 种", "27"), T("癌症的疫苗和新药进展", "cancers followed"), T("个体化 mRNA 疫苗在黑色素瘤的三期试验里成功了，这是第一次。胰腺癌也有了第一个 RAS 靶向药。", "A personalised mRNA vaccine succeeded in a phase 3 melanoma trial, a first. Pancreatic cancer has its first RAS drug.")),
        }

    # ------------------------------------------------------------ page parts
    def write(self, cur, title, desc, body, qas, ch=None, alt=None, js=None):
        zh, p, T = self.zh, self.p, self.T
        path = p + cur
        name = next(c if zh else e for u, e, c in PAGES if u == cur)
        trail = [(T("首页", "Home"), p + "/"), (T("行业研究", "Industry research"), p + "/industry/"), (T("创新药", "New drugs"), p + BASE)] + ([(name, path)] if cur != BASE else [])
        title += T(" | 珍兴资本", " | ZX Capital")
        ld = te.seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path, "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "ZX Capital"}}, trail, qas, self.now)
        data = dict(js or {}, ch=ch or {}, file="zx-drugs", pc=PH, pn=[T("一期", "Phase 1"), T("二期", "Phase 2"), T("三期", "Phase 3")])
        if alt:
            data["alt"] = alt
        zx_ui.page(self.lang, title, desc, path, f'<main class="bx tl">{tabs(self.lang, cur)}{body}</main>', "biotech", data, cur if cur == BASE else "industry", ld, extra_js=("plot.js",), css=("btabs.css", "shr.css", "tesla.css"), share=True)
        return path

    def end(self, links):
        return foot(self.T("试验来自 ClinicalTrials.gov，审批来自 FDA，销售额来自公司财报。仅供研究参考，不是医疗建议，也不构成投资建议。", "Trials from ClinicalTrials.gov, approvals from the FDA, sales from company reports. For research only: not medical or investment advice."), links, self.zh)

    def phases(self, cid, rows, light=False):
        """Named bars split by phase: (name, small, [p1, p2, p3], text). Drawn again for the share picture from D.stk."""
        mx = max(sum(r[2]) for r in rows)
        self.stk[cid] = [[re.sub("<.*?>", "", r[0]), r[2], re.sub("<.*?>", "", r[3])] for r in rows]
        h = '<div class="fk">' + "".join(f'<span><i style="background:{c}"></i>{t}</span>' for c, t in zip(PH, (self.T("一期", "Phase 1"), self.T("二期", "Phase 2"), self.T("三期", "Phase 3")))) + '</div><div class="fs">'
        for n, s, v, t in rows:
            h += f'<div><span>{n}{f"<small>{s}</small>" if s else ""}</span><i class="r">' + "".join(f'<u style="width:{x / mx * 100:.2f}%;background:{PH[i]}">{x if x / mx > .05 else ""}</u>' for i, x in enumerate(v) if x) + f"</i><b>{t}</b></div>"
        return h + "</div>"

    def news(self, L, src=True):
        return '<ol class="nws">' + "".join(f'<li><time>{self.day(e[0], e[0][:4] != self.now[:4])}</time><p>{e[1] if self.zh else e[2]}' + (f' <a href="{e[3]}" target="_blank" rel="noopener">{self.T("原文", "Source")}</a>' if src else "") + "</p></li>" for e in L) + "</ol>"

    # ------------------------------------------------------------ overview
    def overview(self):
        T, F, C, p, t = self.T, self.F, self.C, self.p, self.t
        W = self.says()
        self.stk = {}
        H = (f'<header class="mapx"><div class="mt1"><h1>{T("创新药版图", "The new-drug map")}</h1><p class="sub">{T(f"全世界的药企正在做 {F["n"]:,} 项新药试验。横看是什么技术，竖看治什么病，格子越亮，试验越多。", f"Drug companies are running {F["n"]:,} trials of new medicines. Across: the technology. Down: the disease. The brighter the square, the more trials.")}</p>'
             f'<div class="sg" id="mf"><button type="button" class="on" data-v="all">{T("全部", "All")}</button><button type="button" data-v="p3">{T("只看三期", "Phase 3")}</button><button type="button" data-v="cn">{T("在中国做的", "In China")}</button></div>'
             f'<div class="dt" id="dt" aria-live="polite"></div></div>'
             f'<div class="mxw"><h2 class="sh" data-s="map">{T("在研新药试验：疾病 × 技术", "Trials under way: disease by technology")}</h2><div class="mx" id="mx"></div><p class="hint">{T("点格子、行名或列名，看是哪些公司、哪些药。", "Select a square, a row or a column to see the companies and drugs.")}</p></div></header>')
        ent = ""
        for u, e, c in PAGES[1:]:
            n, s, x = W["vax" if u == VAX else u.split("/")[-1][:-5]]
            ent += f'<a href="{p}{u}"><h3>{c if self.zh else e}</h3><p>{x}</p><span><b class="n">{n}</b><small>{s}</small></span></a>'
        H += f'<section class="es"><h2>{T("先看结论", "The short version")}</h2><div class="ent">{ent}</div></section>'
        ch, Y, ys = {}, self.Y, self.ys
        lab = ys[:-1] + [ys[-1] + T(" 至今", "")]
        ch["st"] = dict(t="cols", stack=1, f="n", l=lab, s=[dict(n=T("在中国有试验点", "With a site in China"), c="v", y=[Y[y]["cn"] for y in ys]), dict(n=T("其他", "Others"), c="g", y=[Y[y]["n"] - Y[y]["cn"] for y in ys])],
                        sub=T("药企牵头的新药试验，按开始年份", "Company-run drug trials by start year"), num=[f"{Y[F['y1']]['cn'] / Y[F['y1']]['n'] * 100:.0f}%", T(f"{F['y1']} 年在中国有试验点", f"had a site in China, {F['y1']}"), ""])
        rest = [Y[y]["n"] - Y[y]["cn"] for y in ("2015", F["y1"])]
        H += sec(T("十年里的增长全部来自中国", "All the growth of ten years came from China"),
                 T(f"2015 年新开的试验里只有 {Y['2015']['cn'] / Y['2015']['n'] * 100:.0f}% 在中国有试验点，{F['y1']} 年是 {Y[F['y1']]['cn'] / Y[F['y1']]['n'] * 100:.0f}%。没有中国试验点的从 {rest[0]:,} 项降到 {rest[1]:,} 项。",
                   f"Only {Y['2015']['cn'] / Y['2015']['n'] * 100:.0f}% of trials started in 2015 had a site in China; in {F['y1']} it was {Y[F['y1']]['cn'] / Y[F['y1']]['n'] * 100:.0f}%. Trials without one fell from {rest[0]:,} to {rest[1]:,}."),
                 svg("st", T("每年新开的试验", "Trials started each year"), True, " tall"), "st", True)
        rows = []
        for o, v, k, a in t["co"][:20]:
            rows.append((esc(self.co(o)), T("、", ", ").join(self.area(x[0], True) for x in a[:2]), v, f"{sum(v):,}"))
        n1, n3 = t["co"][0], max(t["co"][:20], key=lambda r: r[1][2])
        cn = [o for o, *_ in t["co"][:20] if o in ("Hengrui", "Sichuan Baili", "Sino Biopharm", "CSPC", "Qilu", "Hansoh", "Akeso", "Innovent", "BeOne")]
        H += sec(T(f"谁的管线最大：前二十家里有 {len(cn)} 家中国公司", f"The largest pipelines: {len(cn)} of the top twenty are Chinese"),
                 T(f"按正在进行的试验数量排。{self.co(n1[0])}总数最多，三期最多的" + ("也是它" if n1 is n3 else f"是{self.co(n3[0])}") + f"，有 {n3[1][2]} 项。", f"By trials under way. {n1[0]} has the most, and " + ("also leads" if n1 is n3 else f"{n3[0]} leads") + f" in phase 3 with {n3[1][2]}."), self.phases("co", rows), "co")
        H += (f'<section class="ev"><div><h2>{T("最近发生的事", "What just happened")}</h2>{self.news(C["events"])}</div><aside><h2>{T("接下来看什么", "What comes next")}</h2>' + self.news([e for e in C["next"] if e[0] >= self.now[:len(e[0])]], False) + "</aside></section>")
        O = C["odds"]
        qas = [(T("什么叫创新药？", "What counts as a new drug?"), T("第一次获批的新分子或新疗法，有专利保护，别人不能仿制。专利到期后，便宜的仿制药或生物类似药上市，原来的销售额往往一两年内掉一半以上。", "A molecule or treatment approved for the first time, protected by patents so nobody can copy it. When they end, cheaper generics or biosimilars arrive and sales often halve within a year or two.")),
               (T("新药成功率有多高？", "How many new drugs succeed?"), T(f"进入一期的新药，大约 {O['all']}% 最后能获批。最难的是二期，只有 {O['phase'][1]}% 能过。", f"About {O['all']}% of drugs that enter phase 1 are eventually approved. Phase 2 is the hardest step: {O['phase'][1]}% pass.")),
               (T("一期、二期、三期有什么区别？", "What are phases 1, 2 and 3?"), T("一期看安全和剂量，几十人；二期看有没有效，一两百人；三期和现有疗法比，几百到上万人，成功后才能申请上市。", "Phase 1 tests safety and dose in dozens of people, phase 2 looks for an effect in a few hundred, phase 3 compares with existing treatment in hundreds to thousands and is needed for approval.")),
               (T("全球一年花多少钱买药？", "How much does the world spend on medicine?"), T("IQVIA 估计 2025 年是 1.94 万亿美元，其中癌症药 2,910 亿美元，2030 年总额会超过 2.6 万亿美元。", "IQVIA puts it at $1.94 trillion in 2025, $291 billion of it on cancer drugs, and over $2.6 trillion by 2030."))]
        H += faq(qas, self.zh) + self.end([(BASE + "china.html", T("中国创新药", "China's new drugs")), (BASE + "approvals.html", T("FDA 新药名单", "FDA approvals")), ("/industry/", T("全部行业研究", "All industry research"))])
        det = {}
        for k, (who, late) in t["det"].items():
            det[k] = [[[self.co(a), b] for a, b in who[:4]], [[a, self.co(b)] for a, b in late[:4]]]
        js = dict(a=[[k, self.area(k), self.area(k, True), self.area(k, True) if self.zh else PHONE[k]] for k, *_ in AREAS], k=[[k, self.kind(k), self.kind(k, True)] for k, *_ in KINDS], cell=self.cell, det=det, stk=self.stk, n=[F["n"], sum(self.cell[k + "."][2] for k, *_ in AREAS), F["cn"]], day=self.t["read"])
        return self.write(BASE, T("创新药版图：全球在研新药、技术路线、审批、并购和股票", "The new-drug industry: pipelines, technologies, approvals, deals and stocks"),
                          T(f"全球药企 {F['n']:,} 项在研新药试验，按疾病和技术画成一张图。重磅药销售额、减肥药、ADC、中国创新药对外授权、FDA 审批、并购和 {sum(len(g['rows']) for g in C['stocks'])} 只创新药股票，每日更新。",
                            f"{F['n']:,} company-run drug trials on one map of diseases and technologies. Best sellers, weight-loss drugs, ADCs, China's licences, FDA approvals, takeovers and {sum(len(g['rows']) for g in C['stocks'])} stocks, updated daily."), H, qas, ch, js=js)

    # ------------------------------------------------------------ best sellers
    def drugs(self):
        T, F, C, u = self.T, self.F, self.C, self.usd
        R, yr = C["drugs"]["rows"], C["drugs"]["year"]
        ch = {}
        n, s, x = self.says()["drugs"]
        H = head(T("重磅药", "Best-selling drugs"), x, n, s)
        mx = R[0]["s"]
        g = lambda r: "—" if r["g"] is None else self.tc(r["g"], pct(r["g"], 0))  # noqa: E731
        rows = [(esc(r["n"]), esc(r["zh"] if self.zh else r["en"]) + "，"[:self.zh] + ", "[:0 if self.zh else 2] + (r["uz"] if self.zh else r["ue"]), r["s"] / mx, u(r["s"]), "a" if r["k"] == "glp" else "v" if r["k"] in ("mab", "bi", "adc") else "s" if r["k"] == "small" else "g", g(r)) for r in R]
        L = f'<div class="lg"><span><i style="background:var(--ca)"></i>{T("GLP-1 类", "GLP-1")}</span><span><i style="background:var(--cv)"></i>{T("抗体类", "Antibodies")}</span><span><i style="background:var(--cs)"></i>{T("小分子", "Small molecules")}</span><span><i style="background:var(--cg)"></i>{T("疫苗", "Vaccines")}</span></div>'
        ch["top"] = dict(t="rows", sub=T(f"{yr} 年全球销售额，右边是 2026 年前三季度增速", f"World sales in {yr}; right: growth in the first nine months of 2026"), r=[dict(n=r["n"], s=r["uz"] if self.zh else r["ue"], v=r["s"] / mx, t=u(r["s"]) + ("" if r["g"] is None else "  " + pct(r["g"], 0)), c="a" if r["k"] == "glp" else "v" if r["k"] in ("mab", "bi", "adc") else "s" if r["k"] == "small" else "g") for r in R[:20]], o=dict(val=170, lab=240))
        H += sec(T(f"{yr} 年卖得最多的 {len(R)} 种药", f"The {len(R)} best sellers of {yr}"), T("右边是 2026 年前三季度比去年同期的增速。同一种药由两家公司分地区卖的，合在一起算。", "Right: growth in the first nine months of 2026. Sales by partners in different regions are added together."), L + bars(rows, ["", "", T(f"{yr} 年", str(yr)), T("今年", "2026")]), "top")
        by = {}
        for r in R:
            if r["y"] and r["y"] >= 2026:
                by.setdefault(r["y"], []).append(r)
        yy = list(range(2026, 2038))
        ch["cl"] = dict(t="cols", f="usd", l=[str(y) for y in yy], s=[dict(n=T("年销售额", "Yearly sales"), c="a", y=[round(sum(r["s"] for r in by.get(y, [])) * 1000) or None for y in yy])], notes=[T("、", ", ").join(r["n"] for r in by.get(y, [])) for y in yy], lab=40, lf="usd",
                        sub=T(f"上面这些药里，每年有多少销售额失去美国专利保护，按 {yr} 年销售额算", f"Sales of these drugs losing US protection each year, at {yr} levels"), num=[u(sum(r["s"] for r in by[2028])), T("2028 年到期", "expire in 2028"), ""])
        for k in ("cl",):
            ch[k]["f"] = ch[k]["lf"] = "m"
        k = C["cliff"]
        H += sec(T(f"2028 年是最陡的一年：{u(sum(r['s'] for r in by[2028]))}的药同时失去保护", f"2028 is the steepest year: drugs selling {u(sum(r['s'] for r in by[2028]))} lose protection at once"),
                 T(f"Keytruda、Eliquis 和 Opdivo 占了全部。Evaluate 算上所有的药，2028 年有 {u(k['risk'][1][1])}销售额面临仿制，2031 年 {u(k['risk'][2][1])}。大药企今年抢着收购，就是为了补这个缺口。", f"Keytruda, Eliquis and Opdivo make up all of it. Counting every drug, Evaluate puts {u(k['risk'][1][1])} of sales at risk in 2028 and {u(k['risk'][2][1])} in 2031. That gap is why large companies are buying so much this year."),
                 svg("cl", T("每年到期的销售额", "Sales losing protection by year"), False, " tall"), "cl", True)
        P = [r for r in sorted(R, key=lambda r: (r["y"] or 9999, -r["s"])) if r["y"]]
        H += sec(T("每种药在美国的保护到哪一年", "When US protection ends"), T("按各公司年报里写的专利或和解日期。生物药到期后，类似药通常比小分子的仿制药来得慢。", "Patent or settlement dates from company reports. Copies of biologics usually arrive more slowly than generics of pills."),
                 table([T("药", "Drug"), T("公司", "Company"), T("治什么", "Use"), T(f"{yr} 年销售额", f"{yr} sales"), T("2026 年前三季度", "9 months 2026"), T("增速", "Growth"), T("美国保护到", "US protection until")],
                       [[esc(r["n"]), esc(r["zh"] if self.zh else r["en"]), r["uz"] if self.zh else r["ue"], u(r["s"]), self.money(r["n9"]), g(r), r["yz"] if self.zh else r["ye"]] for r in P], 3)
                 + f'<p class="nt">{T("* 只含百时美的部分。增速按各公司报表货币或固定汇率。", "* Bristol Myers’ share only. Growth in each company’s reporting currency or at constant rates.")}</p>')
        fall = k["fall"]
        ch["fa"] = dict(t="cols", f="p", neg=1, lab=40, l=[r[0] for r in fall], s=[dict(n=T("变化", "Change"), c="g", y=[round((r[2] / r[1] - 1) * 100) for r in fall])], sub=T("季度销售额，2026 年一季度比 2024 年二季度", "Quarterly sales, Q1 2026 against Q2 2024"))
        H += sec(T("保护没了以后，掉得有多快", "How fast sales fall afterwards"), T(f"Humira 和 Stelara 不到两年掉了四分之三。Entresto 的仿制药 2025 年 7 月才上市，今年前三季度销售额已经少了 {abs(F['dr']['Entresto']['g']):.0f}%。", f"Humira and Stelara lost three quarters in under two years. Entresto's generics only launched in July 2025, and its sales are already down {abs(F['dr']['Entresto']['g']):.0f}% this year."),
                 svg("fa", T("专利到期后的销售额变化", "Sales after patents end")), "fa")
        by = {}
        for r in R:
            by.setdefault(r["a"], []).append(r)
        o = sorted(by, key=lambda a: -sum(r["s"] for r in by[a]))
        ms = sum(r["s"] for r in by[o[0]])
        rr = [(self.area(a), T("、", ", ").join(r["n"] for r in by[a][:4]), sum(r["s"] for r in by[a]) / ms, u(sum(r["s"] for r in by[a])), "v") for a in o]
        ch["ar"] = dict(t="rows", sub=T(f"{len(R)} 种最畅销的药，{yr} 年销售额按疾病合计", f"The {len(R)} best sellers of {yr} by disease"), r=[dict(n=r[0], s=r[1], v=r[2], t=r[3], c="v") for r in rr], o=dict(val=120, lab=300))
        H += sec(T(f"钱花在哪些病上：{self.area(o[0])}、{self.area(o[1])}和{self.area(o[2])}", f"Where the money goes: {self.area(o[0]).lower()}, {self.area(o[1]).lower()} and {self.area(o[2]).lower()}"), T("上面这些药按疾病加起来。", "The same drugs added up by disease."), bars(rr), "ar", True)
        qas = [(T("全球卖得最好的药是哪个？", "What is the world's best-selling drug?"), T(f"按单个品牌是默沙东的 Keytruda，{yr} 年 {u(F['dr']['Keytruda']['s'])}。按分子算是礼来的替尔泊肽（Mounjaro 加 Zepbound），{u(F['dr']['Mounjaro']['s'] + F['dr']['Zepbound']['s'])}。", f"By brand, Merck's Keytruda: {u(F['dr']['Keytruda']['s'])} in {yr}. By molecule, Lilly's tirzepatide (Mounjaro plus Zepbound): {u(F['dr']['Mounjaro']['s'] + F['dr']['Zepbound']['s'])}.")),
               (T("Keytruda 专利什么时候到期？", "When does Keytruda's patent end?"), T("美国主要专利 2028 年 12 月到期。默沙东推出了皮下注射版 Keytruda Qlex，想把一部分病人留下来，2026 年前三季度卖了 14 亿美元。", "The main US patent ends in December 2028. Merck launched an injection under the skin, Keytruda Qlex, to keep some patients; it sold $1.4 billion in the first nine months of 2026.")),
               (T("美国政府谈判价影响大吗？", "Do US negotiated prices matter?"), T("2027 年 1 月起，司美格鲁肽在联邦老人医保里每月 274 美元，比原标价低 71%。同时生效的一共 15 种药。", "From January 2027 semaglutide costs Medicare $274 a month, 71% below the old list price. Fifteen drugs get negotiated prices on that date."))]
        H += faq(qas, self.zh) + self.end([(BASE + "glp1.html", T("减肥药", "Weight-loss drugs")), (BASE + "deals.html", T("并购与授权", "Deals")), (BASE + "stocks.html", T("创新药股票", "Drug stocks"))])
        return self.write(BASE + "drugs.html", T(f"全球最畅销的 {len(R)} 种药：销售额、增速和专利到期时间", f"The world's {len(R)} best-selling drugs: sales, growth and patent expiry"),
                          T(f"Keytruda {u(F['dr']['Keytruda']['s'])}、替尔泊肽、司美格鲁肽、Eliquis 等 {len(R)} 种药的 {yr} 年销售额、2026 年增速、美国专利到期年份，以及 2028 年专利悬崖有多大。", f"{yr} sales, 2026 growth and US patent expiry of {len(R)} drugs from Keytruda ({u(F['dr']['Keytruda']['s'])}) to tirzepatide, semaglutide and Eliquis, and the size of the 2028 patent cliff."), H, qas, ch)

    # ------------------------------------------------------------ weight loss
    def glp1(self):
        T, F, C, u = self.T, self.F, self.C, self.usd
        G, S = C["glp"], C["sema"]
        ch = {}
        n, s, x = self.says()["glp1"]
        H = head(T("减肥药和 GLP-1", "Weight-loss drugs and GLP-1"), x, n, s)
        q = [T(f"{a[2:4]} 年 Q{a[-1]}", f"Q{a[-1]} {a[2:4]}") for a in G["q"]]
        ch["tz"] = dict(t="cols", stack=1, f="m", l=q, s=[dict(n=T("Mounjaro（糖尿病）", "Mounjaro (diabetes)"), c="v", y=G["mounjaro"]), dict(n=T("Zepbound（减肥）", "Zepbound (weight loss)"), c="a", y=G["zepbound"]), dict(n=T("Foundayo（口服）", "Foundayo (pill)"), c="s", y=[v or None for v in G["foundayo"]])],
                        sub=T("礼来三种减肥降糖药的季度销售额", "Quarterly sales of Lilly's three drugs"), num=[u((F["tz"][-1] + G["foundayo"][-1]) / 1000), q[-1], ""])
        H += sec(T("礼来：两年半里涨到七倍", "Lilly: sevenfold in two and a half years"), T(f"2024 年一季度 {u(F['tz'][0] / 1000)}，最近一季 {u(F['tz'][-1] / 1000)}。三季度 Mounjaro 在海外卖了约 57 亿美元，超过美国的约 50 亿。口服药 Foundayo 4 月获批，第二个季度就卖了 {u(G['foundayo'][-1] / 1000)}。", f"From {u(F['tz'][0] / 1000)} in early 2024 to {u(F['tz'][-1] / 1000)} last quarter. Mounjaro now sells more abroad (about $5.7 billion last quarter) than in the US (about $5.0 billion). The pill, Foundayo, was approved in April and sold {u(G['foundayo'][-1] / 1000)} in its second full quarter."),
                 svg("tz", T("礼来季度销售额", "Lilly's quarterly sales"), True, " tall"), "tz")
        yy = ["2024", "2025", "2026"]
        se = [round(sum(S["dkk"][y]) / S["fx"][y]) for y in yy]
        tz = [S["tirz"][y] for y in yy]
        ch["vs"] = dict(t="cols", f="m", l=["2024", "2025", T("2026 前三季", "2026, 9 months")], s=[dict(n=T("替尔泊肽（礼来）", "Tirzepatide (Lilly)"), c="a", y=tz), dict(n=T("司美格鲁肽（诺和诺德）", "Semaglutide (Novo Nordisk)"), c="s", y=se)], sub=T("两种分子的全球销售额，丹麦克朗按当年平均汇率折算", "World sales of the two molecules; kroner at each year's average rate"))
        H += sec(T("司美格鲁肽 2025 年被超过，今年差距拉大到六成", "Semaglutide was overtaken in 2025; the gap is now 60%") if 1.5 < tz[2] / se[2] < 1.7 else T("司美格鲁肽 2025 年被超过，今年差距继续拉大", "Semaglutide was overtaken in 2025, and the gap is widening"),
                 T(f"今年前三季度，替尔泊肽 {u(tz[2] / 1000)}，司美格鲁肽约 {u(se[2] / 1000)}。Ozempic 按固定汇率少了 3%，靠口服 Wegovy 补上：它一季度上市，三季度已经卖了 {G['pill'][-1] / 100:.0f} 亿丹麦克朗。", f"Tirzepatide sold {u(tz[2] / 1000)} in nine months, semaglutide about {u(se[2] / 1000)}. Ozempic fell 3% at constant exchange rates; the Wegovy pill filled the gap, reaching DKK {G['pill'][-1] / 1000:.1f} billion in its third quarter on sale."),
                 svg("vs", T("替尔泊肽和司美格鲁肽", "Tirzepatide and semaglutide"), True), "vs", True)
        O = C["obesity"]
        rr = [(esc(r[0]), f"{r[3] if self.zh else r[4]}{T('，', ', ')}{r[5] if self.zh else r[6].lower()}", r[7] / 30, f"−{r[7]}%", "a" if r[2] == "Lilly" else "s", T(f"{r[8]} 周", f"{r[8]} wks")) for r in O]
        ch["wl"] = dict(t="rows", sub=T("三期试验里坚持用药的人平均减重", "Average weight loss of people who stayed on the drug, phase 3"), r=[dict(n=r[0], s=r[1], v=r[2], t=r[3], c=r[4]) for r in rr], o=dict(val=80, lab=300), disc=T("仅供研究参考，不是医疗建议，也不构成投资建议", "For research only: not medical or investment advice"))
        H += sec(T("减得最多的还没上市：retatrutide 减了 28%", "The strongest is not on sale yet: retatrutide at 28%"), T("坚持用药的人平均减掉多少体重，各家自己的三期试验。人群和时长不同，只能大致比较。停药后体重多半会回来。", "Average loss among people who stayed on the drug, from each company's phase 3 trial. Trials differ, so compare loosely. Most weight returns after stopping."), bars(rr, ["", "", T("减重", "Loss"), T("时长", "Length")])
                 + table([T("药", "Drug"), T("公司", "Company"), T("怎么起作用", "How it works"), T("用法", "Taken"), T("试验", "Trial"), T("进度", "Status")], [[esc(r[0]), r[1] if self.zh else r[2], r[3] if self.zh else r[4], r[5] if self.zh else r[6], r[9], r[10] if self.zh else r[11]] for r in O], 6), "wl")
        H += sec(T("价格一路往下", "Prices keep falling"), "", tiles([(T("Glemway 标价", "Glemway list price"), "$299", T("每月，2026 年 12 月获批时定的，比 Zepbound 低三分之一", "a month, set at approval in December 2026, a third below Zepbound"), ""), (T("美国 Medicare 谈判价", "Medicare negotiated price"), "$274", T("司美格鲁肽每月，2027 年 1 月起，比原标价低 71%", "a month for semaglutide from January 2027, 71% below list"), ""),
                                                                    (T("Medicare 减肥药自付", "Medicare weight-loss copay"), "$50", T("每月，过渡计划，到 2027 年底为止", "a month under a bridge programme that ends in 2027"), ""), (T("Zepbound 自费价", "Zepbound cash price"), "$299–449", T("每月，礼来直销，按剂量", "a month direct from Lilly, by dose"), "")])
                 + '<div class="tw2 mt"><div><h3>' + T("仿制药已经从印度开始", "Generics have started, in India first") + "</h3><p>" + T("司美格鲁肽的专利 2026 年 3 月在印度到期，多家公司几天内就上市了仿制药，价格比 Ozempic 低七到八成。加拿大和巴西 5 月也有了第一个仿制药。美国要等到 2032 年。", "Semaglutide's patent ended in India in March 2026. Several companies launched copies within days, up to 70–80% cheaper than Ozempic. Canada and Brazil had their first generics in May. The US waits until 2032.") + "</p></div><div><h3>"
                 + T("下一批是谁", "Who is next") + "</h3><p>" + T("安进的 MariTide 一个月打一针，三期 2027 年 1 月读出主要数据；Viking 的 VK2735 夏天；阿斯利康、Structure 在做口服。中国的玛仕度肽已经上市，恒瑞、华东和翰森在三期。", "Amgen's MariTide, one shot a month, has phase 3 data due from January 2027, Viking's VK2735 in summer. AstraZeneca and Structure are testing pills. In China mazdutide is on sale, with Hengrui, Huadong and Hansoh in phase 3.") + "</p></div></div>", "", True)
        c = self.cell["meta.glp"]
        d = self.t["det"]["meta.glp"][0]
        rows = [(self.co(a), b) for a, b in d]
        ch["wh"] = dict(t="rows", sub=T("GLP-1 类药物在肥胖和糖尿病上的在研试验", "GLP-1 trials under way in obesity and diabetes"), r=[dict(n=a, v=b / rows[0][1], t=str(b), s="", c="v") for a, b in rows], o=dict(val=60, lab=200))
        H += sec(T(f"还有 {sum(c[:3])} 项试验在做，{c[3]} 项在中国有试验点", f"{sum(c[:3])} more trials are running, {c[3]} with sites in China"), T(f"其中三期 {c[2]} 项。按公司排：", f"{c[2]} of them in phase 3. By company:"), bars([(esc(a), "", b / rows[0][1], str(b), "v") for a, b in rows]), "wh")
        qas = [(T("替尔泊肽和司美格鲁肽有什么区别？", "How do tirzepatide and semaglutide differ?"), T("司美格鲁肽模仿一种肠道激素 GLP-1，替尔泊肽同时模仿 GLP-1 和 GIP 两种。各自的三期试验里，坚持用药的人平均减重约 17% 和 22%。", "Semaglutide copies one gut hormone, GLP-1; tirzepatide copies two, GLP-1 and GIP. In their own phase 3 trials, people who stayed on the drug lost about 17% and 22% on average.")),
               (T("Glemway 是什么？", "What is Glemway?"), T("诺和诺德的 CagriSema，把司美格鲁肽和模仿胰淀素的 cagrilintide 放在一针里，2026 年 12 月 17 日获 FDA 批准，2027 年初全面上市。", "Novo Nordisk's CagriSema: semaglutide plus cagrilintide, which copies the hormone amylin, in one shot. Approved by the FDA on 17 December 2026, with full launch in early 2027.")),
               (T("retatrutide 什么时候上市？", "When will retatrutide be available?"), T("还没有获批。礼来计划 2027 年一季度申报，FDA 审查通常要 10 到 12 个月，有优先审评会快一些。", "It is not approved. Lilly plans to file in the first quarter of 2027, and FDA review usually takes 10 to 12 months, less with priority review."))]
        H += faq(qas, self.zh) + self.end([(BASE + "drugs.html", T("重磅药", "Best sellers")), ("/stock/LLY.html", T("礼来个股页", "Eli Lilly")), ("/stock/NVO.html", T("诺和诺德个股页", "Novo Nordisk"))])
        return self.write(BASE + "glp1.html", T("减肥药对比：替尔泊肽、司美格鲁肽、Glemway、retatrutide 销售额和减重效果", "Weight-loss drugs compared: tirzepatide, semaglutide, Glemway and retatrutide"),
                          T(f"礼来替尔泊肽最近一季 {u(F['tz'][-1] / 1000)}，司美格鲁肽被超过。七种减肥药的减重幅度、用法、价格、进度，仿制药和专利到期。", f"Tirzepatide sold {u(F['tz'][-1] / 1000)} last quarter and has passed semaglutide. Weight loss, dosing, prices and status of seven drugs, plus generics and patents."), H, qas, ch)

    # ------------------------------------------------------------ technologies
    def tech(self):
        T, F, C = self.T, self.F, self.C
        ch, alt = {}, {}
        self.stk = {}
        Y, ys, y1 = self.Y, self.ys, F["y1"]
        n, s, x = self.says()["tech"]
        H = head(T("技术路线", "Technologies"), x, n, s)
        A = {"new": [("adc", "a"), ("bi", "v"), ("glp", "p"), ("cell", "s")], "next": [("gene", "a"), ("radio", "v"), ("rna", "p"), ("deg", "s")], "old": [("small", "a"), ("mab", "v"), ("vac", "s")]}
        X = [f"{y}-01-01" for y in ys]
        for k, L in A.items():
            alt.setdefault("yr", {})[k] = dict(x=X, s=[dict(n=self.kind(q), c=c, y=[Y[y]["k"].get(q, 0) for y in ys]) for q, c in L])
        ch["yr"] = dict(t="line", yr=1, f="n", lo=0, sub=T("药企每年新开的试验", "Company-run trials started each year"), **alt["yr"]["new"])
        gr = lambda k: Y[y1]["k"][k] / Y["2015"]["k"][k]  # noqa: E731
        m0, m1 = Y["2021"]["k"]["mab"], Y[y1]["k"]["mab"]
        H += sec(T(f"ADC 的新试验十年里变成 {gr('adc'):.0f} 倍", f"New ADC trials have grown {gr('adc'):.0f}-fold in ten years"), T(f"双抗也是 {gr('bi'):.0f} 倍。普通单抗的新试验从 2021 年的 {m0} 项降到 {m1} 项，公司转去做双抗和 ADC 了。最后一点是 {ys[-1]} 年到现在。", f"Bispecifics grew {gr('bi'):.0f}-fold. Ordinary antibodies fell from {m0} new trials in 2021 to {m1}, as companies moved on to bispecifics and ADCs. The last point is {ys[-1]} so far."),
                 svg("yr", T("每年新开的试验，按技术", "Trials started each year by technology"), True, " tall"), "yr").replace("<section>", "<section>" + ctl("yr", [("new", T("正热", "Hot now")), ("next", T("较新", "Emerging")), ("old", T("成熟", "Established"))]), 1)
        kd = {k: self.cell["." + k] for k, *_ in KINDS}
        order = sorted(kd, key=lambda k: -sum(kd[k][:3]))
        rows = [(self.kind(k), "", kd[k][:3], f"{sum(kd[k][:3]):,}") for k in order if k != "small"]
        H += sec(T("各类技术现在走到哪一步", "How far along each one is"), T(f"正在进行的公司试验，按阶段分。小分子最多，有 {sum(kd['small'][:3]):,} 项，没有画进来。细胞治疗多数还在一二期，单抗和 GLP-1 三期最多。", f"Company trials under way, by phase. Small molecules, with {sum(kd['small'][:3]):,}, are left out. Most cell therapies are still in phases 1 and 2; antibodies and GLP-1 drugs are furthest along."), self.phases("ph", rows), "ph")
        L = ""
        for k in ["adc", "bi", "glp", "cell", "gene", "rna", "radio", "deg", "mab", "small", "vac"]:
            z, e, b = C["kinds"][k]
            who = T("、", ", ").join(esc(self.co(a)) for a, _ in self.t["det"]["." + k][0][:4])
            late = T("、", ", ").join(esc(a) for a, _ in self.t["det"]["." + k][1][:3])
            v = kd[k]
            L += (f'<div><h3>{self.kind(k)}<em>{T(f"{sum(v[:3]):,} 项在研", f"{sum(v[:3]):,} trials")}</em></h3><p>{z if self.zh else e}</p><dl><dt>{T("代表药", "Sold today")}</dt><dd>{b}</dd><dt>{T("做得最多", "Most trials")}</dt><dd>{who}</dd>'
                  + (f'<dt>{T("三期里的", "In phase 3")}</dt><dd>{late}</dd>' if late else "") + f'<dt>{T("在中国", "In China")}</dt><dd>{v[3] / sum(v[:3]) * 100:.0f}%</dd></dl></div>')
        H += sec(T("十一类技术，各自能做什么、难在哪", "Eleven technologies: what each can do and what holds it back"), "", f'<div class="kd">{L}</div>', "", True)
        O = C["odds"]
        lab = [T("一期 → 二期", "Phase 1 → 2"), T("二期 → 三期", "Phase 2 → 3"), T("三期 → 申请", "Phase 3 → filing"), T("申请 → 获批", "Filing → approval")]
        ch["od"] = dict(t="cols", f="p", lab=40, l=lab, s=[dict(n=T("通过的比例", "Share that pass"), c="v", y=O["phase"])], sub=T("2011 到 2020 年 9,704 个新药项目", "9,704 drug programmes, 2011–2020"), num=[f"{O['all']}%", T("从一期走到获批", "from phase 1 to approval"), ""])
        H += sec(T(f"一百个进一期的新药，大约 {O['all']:.0f} 个能获批", f"Of a hundred drugs entering phase 1, about {O['all']:.0f} are approved"), T(f"二期最难，第一次真正看药有没有用。CAR-T 走到获批的比例是 {O['car']}%，小核酸 {O['rnai']}%，都比平均高，但当时样本不多。", f"Phase 2 is the hardest: the first real test of whether the drug works. CAR-T reached approval {O['car']}% of the time and RNA interference {O['rnai']}%, above average but on small samples."),
                 svg("od", T("每一步的成功率", "Success at each step")), "od")
        qas = [(T("ADC 是什么？", "What is an ADC?"), T("抗体偶联药物：抗体负责找到癌细胞，身上带着化疗药，进到细胞里再放出来。代表药是第一三共和阿斯利康的 Enhertu。", "An antibody-drug conjugate: the antibody finds the cancer cell and releases chemotherapy inside it. The best known is Enhertu from Daiichi Sankyo and AstraZeneca.")),
               (T("哪些公司的 ADC 最多？", "Which companies run the most ADC trials?"), T("、".join(self.co(a) for a, _ in self.t["det"][".adc"][0]) + "。", ", ".join(a for a, _ in self.t["det"][".adc"][0]) + ".")),
               (T("PD-1/VEGF 双抗为什么受关注？", "Why the interest in PD-1/VEGF bispecifics?"), T("它想取代 Keytruda，一个分子同时放开免疫系统、切断肿瘤供血。康方的依沃西在中国已上市，但 2026 年 11 月 FDA 拒绝了它在美国的申请，因为没有证明能延长生命。", "They aim to replace Keytruda by freeing the immune system and cutting the tumour's blood supply with one molecule. Akeso's ivonescimab is sold in China, but the FDA refused it in November 2026 because it was not shown to extend life."))]
        H += faq(qas, self.zh) + self.end([(BASE, T("疾病 × 技术版图", "The map")), (BASE + "china.html", T("中国创新药", "China")), (VAX, T("癌症疫苗", "Cancer vaccines"))])
        return self.write(BASE + "tech.html", T("新药技术路线：ADC、双抗、CAR-T、基因编辑、小核酸、核药、蛋白降解", "Drug technologies: ADCs, bispecifics, CAR-T, gene editing, siRNA, radioligands, degraders"),
                          T(f"十一类新药技术的在研试验数量、阶段、代表药和领先公司。ADC 新试验从 2015 年 {Y['2015']['k']['adc']} 项增加到 {y1} 年 {Y[y1]['k']['adc']} 项。每日更新。", f"Trials, phases, products and leading companies for eleven kinds of drug. New ADC trials rose from {Y['2015']['k']['adc']} in 2015 to {Y[y1]['k']['adc']} in {y1}. Updated daily."), H, qas, ch, alt, js=dict(stk=self.stk))

    # ------------------------------------------------------------ China
    def lics(self, L):
        T, u = self.T, self.usd
        return table([T("卖方", "Seller"), T("买方", "Buyer"), T("什么药", "What"), T("首付", "Upfront"), T("最高总额", "Up to"), T("时间", "Date")], [[r[0] if self.zh else r[1], r[2] if self.zh else r[3], r[4] if self.zh else r[5], "—" if r[6] is None else u(r[6]), u(r[7]), self.day(r[8], r[8][:4] != self.now[:4])] for r in L], 3)

    def china(self):
        T, F, C, u = self.T, self.F, self.C, self.usd
        c, Y, ys, y1 = C["china"], self.Y, self.ys, F["y1"]
        ch = {}
        n, s, x = self.says()["china"]
        H = head(T("中国创新药", "China's new drugs"), x, n, s)
        L = c["lic"]
        ch["li"] = dict(t="cols", f="m", lf="m", lab=40, l=[a[0] for a in L[:-1]] + [T("2026 前 11 月", "2026 to Nov")], s=[dict(n=T("合同总额", "Contract value"), c="a", y=[a[1] * 1000 for a in L])], notes=[T(f"{a[3]} 笔", f"{a[3]} deals") + (T(f"，首付 {u(a[2])}", f", {u(a[2])} upfront") if a[2] else "") for a in L],
                        sub=T("中国公司对外授权的合同总额，含未来里程碑付款", "Licences sold abroad by Chinese companies, milestones included"), num=[u(L[-1][1]), T(f"{L[-1][3]} 笔", f"{L[-1][3]} deals"), ""])
        H += sec(T("对外授权两年涨到三倍多", "Licences abroad have more than tripled in two years"), T(f"{L[-1][0]} 年到 11 月 23 日已有 {L[-1][3]} 笔，总额超过 {u(L[-1][1])}。真正先到手的首付是 {u(L[-1][2])}，约 {L[-1][2] / L[-1][1] * 100:.0f}%，其余要等药做成才付。中国占全球对外授权金额的比例，从 2020 年的 {c['share'][0][1]}% 升到今年上半年的 {c['share'][2][1]}%。", f"{L[-1][3]} deals worth over {u(L[-1][1])} by 23 November {L[-1][0]}. Cash paid at signing was {u(L[-1][2])}, about {L[-1][2] / L[-1][1] * 100:.0f}%; the rest depends on the drugs working. China's share of the world's licensing value went from {c['share'][0][1]}% in 2020 to {c['share'][2][1]}% in the first half of this year."),
                 svg("li", T("对外授权总额", "Licences abroad"), False, " tall"), "li")
        H += sec(T("最大的几笔授权", "The largest licences"), T("按最高总额排。首付是签约后付的现金，差距很大：同样超过 100 亿美元的合同，首付从 4 亿到 12 亿美元不等。", "By maximum value. Upfront is the cash paid at signing, and it varies widely: contracts of more than $10 billion came with anything from $400 million to $1.2 billion."), self.lics(C["licences"]))
        X = [f"{y}-01-01" for y in ys]
        sh = [round(Y[y]["cn"] / Y[y]["n"] * 100, 1) for y in ys]
        ad = [round(Y[y]["kc"].get("adc", 0) / Y[y]["k"]["adc"] * 100, 1) for y in ys]
        ch["sh"] = dict(t="line", yr=1, f="p", lo=0, x=X, s=[dict(n=T("全部新药试验", "All drug trials"), c="v", y=sh, w=2.6, fill=1), dict(n=T("ADC 试验", "ADC trials"), c="a", y=ad, w=2.6)], sub=T("每年新开的公司试验里，在中国有试验点的比例", "Share of new company trials with a site in China"), num=[f"{sh[-2]:.0f}%", T(f"{y1} 年", y1), ""])
        H += sec(T(f"全球新开的试验，{sh[-2]:.0f}% 在中国有试验点", f"{sh[-2]:.0f}% of the world's new trials have a site in China"), T(f"十年前是 {sh[0]:.0f}%。ADC 这个比例是 {ad[-2]:.0f}%。按发起公司算，2025 年中国公司发起了全球 {c['hq'][0]}% 的试验，美国公司 {c['hq'][1]}%。", f"Ten years ago it was {sh[0]:.0f}%. For ADCs it is {ad[-2]:.0f}%. Counting by sponsor, Chinese companies started {c['hq'][0]}% of the world's trials in 2025 and American ones {c['hq'][1]}%."), svg("sh", T("在中国有试验点的比例", "Share with a site in China"), True, " tall"), "sh", True)
        kd = sorted(((self.cell["." + k][3] / sum(self.cell["." + k][:3]) * 100, k) for k, *_ in KINDS), reverse=True)
        rr = [(self.kind(k), T(f"{self.cell['.' + k][3]:,} 项", f"{self.cell['.' + k][3]:,} trials"), v / kd[0][0], f"{v:.0f}%", "a" if v > 50 else "v") for v, k in kd]
        ch["kc"] = dict(t="rows", sub=T("正在进行的公司试验里，在中国有试验点的比例", "Share of company trials under way with a site in China"), r=[dict(n=r[0], s=r[1], v=r[2], t=r[3], c=r[4]) for r in rr], o=dict(val=60, lab=230))
        H += sec(T(f"中国最强的是{self.kind(kd[0][1])}和{self.kind(kd[1][1])}", f"China is strongest in {self.kind(kd[0][1])} and {self.kind(kd[1][1]).lower()}"), T("按技术看，正在进行的试验里有多少在中国有试验点。疫苗、基因治疗和小核酸仍以欧美公司为主。", "Share of trials under way with a site in China, by technology. Vaccines, gene therapy and RNA drugs are still led by Western companies."), bars(rr), "kc")
        A, N, I = c["app"], c["nrdl"], c["ipo"]
        ch["ap"] = dict(t="cols", f="n", lab=40, l=[a[0] for a in A[:-1]] + [T("2026 前 11 月", "2026 to Nov")], s=[dict(n=T("一类新药", "Class-1 drugs"), c="v", y=[a[1] for a in A])], sub=T("中国药监局每年批准的一类创新药", "Class-1 innovative drugs approved in China"))
        H += sec(T(f"国内：一年批 70 多个新药，医保一次收进 {N['new']} 个", f"At home: over 70 approvals a year, and {N['new']} added to public insurance at once"), T(f"2026 年前 11 个月批了 {A[-1][1]} 个一类新药，其中化学药 {c['app_split'][0]} 个、生物药 {c['app_split'][1]} 个。新药进了医保才卖得动。", f"{A[-1][1]} class-1 drugs were approved in the first eleven months of 2026, {c['app_split'][0]} chemical and {c['app_split'][1]} biological. Sales take off once public insurance pays."),
                 '<div class="tw2"><div>' + svg("ap", T("一类新药获批数量", "Class-1 approvals")) + "</div><div>" + tiles([(T("新版医保新增", "Added to insurance"), str(N["add"]), T(f"其中一类新药 {N['new']} 个，2027 年 1 月 1 日执行", f"{N['new']} of them class-1, from 1 January 2027"), ""), (T("一类新药谈成率", "Class-1 success rate"), T(f"约 {N['ok']}%", f"~{N['ok']}%"), T(f"去年是 {N['ok25']}%，谈判更难了", f"{N['ok25']}% a year ago: talks got harder"), "")])
                 + tiles([(T("港股生物科技新股", "Hong Kong biotech listings"), str(I["n"]), T("今年到 12 月 1 日，按 18A 规则上市", "this year to 1 December, under Chapter 18A"), ""), (T("跌破发行价", "Below issue price"), f"{I['below']}/{I['n']}", T("截至 12 月 1 日", "on 1 December"), "")]) + "</div></div>", "ap", True)
        me = [r for r in self.D["fda"]["rows"] if C["fda_names"].get(r[0], [""] * 7)[6] == "1"]
        nm = T("、", ", ").join(f"{r[0]}{T('（', ' (')}{C['fda_names'][r[0]][0 if self.zh else 1]}{T('）', ')')}" for r in me)
        H += sec(T("往外走的两道坎", "Two hurdles abroad"), "", '<div class="tw2"><div><h3>' + T("FDA 要看美国病人的数据", "The FDA wants data from American patients") + "</h3><p>" + T(f"2026 年 11 月，FDA 拒绝了康方的依沃西单抗，理由是没有证明延长总生存。这个药曾在中国的头对头试验里赢过 Keytruda。同一年也有通过的：{nm}。", f"In November 2026 the FDA refused Akeso's ivonescimab, saying longer survival was not shown. The drug had beaten Keytruda head to head in a Chinese trial. Others got through this year: {nm}.") + "</p></div><div><h3>"
                 + T("美国可能审查授权交易", "Washington may screen licences") + "</h3><p>" + T("《生物安全法》2025 年 12 月生效，限制的是联邦采购用中国代工，不管授权。2026 年 9 月媒体报道白宫在准备行政令，要求买中国在研药的交易先过外资审查。到 12 月底没有查到已经签署的消息。", "The BIOSECURE Act, law since December 2025, limits Chinese contractors in federal procurement and does not cover licences. In September 2026 the press reported a draft order that would send purchases of Chinese experimental drugs to foreign-investment review. We found no report of it being signed by late December.") + "</p></div></div>")
        qas = [(T("什么是对外授权（BD 出海）？", "What is out-licensing?"), T("中国公司把药在海外的开发和销售权卖给外国药企，先收一笔首付，之后按进度收里程碑付款，上市后再拿销售分成。总额里大部分取决于以后能不能做成。", "A Chinese company sells the rights to develop and sell its drug abroad. It gets cash at signing, more at each milestone, and a share of sales. Most of the headline value depends on success.")),
               (T("中国创新药公司里谁的管线最大？", "Which Chinese company has the largest pipeline?"), (lambda r: T(f"按正在进行的试验算是恒瑞医药，{sum(r[1])} 项，其中三期 {r[1][2]} 项。", f"By trials under way, Hengrui: {sum(r[1])}, of which {r[1][2]} in phase 3."))(next(r for r in self.t["co"] if r[0] == "Hengrui"))),
               (T("授权创纪录，为什么股价在跌？", "Why are shares falling with licensing at a record?"), T(f"2025 年已经涨过一轮。今年港股这一组的中位数是{pct(F['grp']['hk'], 0)}，A 股{pct(F['grp']['cn'], 0)}，再加上依沃西在美国被拒、新股供应多、政策不确定。", f"They had already run up in 2025. This year the median Hong Kong stock is {pct(F['grp']['hk'], 0)} and the median mainland one {pct(F['grp']['cn'], 0)}, after ivonescimab's refusal, many new listings and uncertain US policy."))]
        H += faq(qas, self.zh) + self.end([(BASE + "deals.html", T("并购与授权", "Deals")), (BASE + "stocks.html", T("创新药股票", "Drug stocks")), ("/hk/ipo/", T("港股新股", "Hong Kong listings"))] if self.zh else [(BASE + "deals.html", "Deals"), (BASE + "stocks.html", "Drug stocks")])
        return self.write(BASE + "china.html", T("中国创新药出海：对外授权金额、最大交易、临床试验占比和医保", "China's drug industry: licences abroad, largest deals, trial share and approvals"),
                          T(f"2026 年前 11 个月对外授权超过 {u(L[-1][1])}、{L[-1][3]} 笔。最大的授权交易、首付比例、中国占全球新药试验的比例、一类新药审批、医保谈判和 FDA 审批。", f"Licences abroad passed {u(L[-1][1])} in {L[-1][3]} deals by November 2026. The largest contracts, upfront cash, China's share of the world's trials, approvals, insurance and the FDA."), H, qas, ch)

    # ------------------------------------------------------------ approvals
    def approvals(self):
        T, F, C = self.T, self.F, self.C
        ch = {}
        n, s, x = self.says()["approvals"]
        H = head(T("新药审批", "New drug approvals"), x, n, s)
        fy = self.fy
        yy = list(fy)
        ch["fy"] = dict(t="cols", stack=1, f="n", l=yy, s=[dict(n=T("小分子和多肽", "Small molecules, peptides"), c="s", y=[fy[y][0] for y in yy]), dict(n=T("生物药", "Biologics"), c="v", y=[fy[y][1] for y in yy])], last=20, sub=T("FDA 药品中心每年批准的新药", "New drugs approved each year by the FDA's drug centre"), num=[str(F["fda"]), T(f"{F['fy']} 年到 {self.day(self.D['fda']['rows'][0][2])}", f"{F['fy']} to {self.day(self.D['fda']['rows'][0][2])}"), ""])
        a5 = sum(sum(fy[str(y)][:2]) for y in range(F["fy"] - 5, F["fy"])) / 5
        H += sec(T(f"今年 {F['fda']} 个，过去五年平均每年 {a5:.0f} 个", f"{F['fda']} this year, against {a5:.0f} a year over the past five"), T("疫苗、细胞和基因治疗由另一个部门批，不在这里面。2025 年从递交到获批的中位数是 11.7 个月，三十年前要两年多。", "Vaccines, cell and gene therapies are approved by another centre and are not counted. The median review took 11.7 months in 2025; thirty years ago it was over two years." if False else "Vaccines, cell and gene therapies are approved by another centre and are not counted. The median review took 11.7 months in 2025; around 1990 it was more than two years.").replace("三十年前", "1990 年前后"),
                 svg("fy", T("每年批准的新药", "New drugs a year"), True, " tall"), "fy").replace("<section>", "<section>" + ctl("fy", [("n20", T("近 20 年", "20 years")), ("n60", T("1985 年起", "Since 1985"))]), 1)
        rows, by, bk = [], {}, {}
        for r in self.D["fda"]["rows"]:
            m = C["fda_names"].get(r[0])
            if m:
                co, use, a, k, cn = m[0 if self.zh else 1], m[2 if self.zh else 3], m[4], m[5], m[6] == "1"
                by[a] = by.get(a, 0) + 1
                bk[k] = bk.get(k, 0) + 1
            else:
                co, use, a, k, cn = r[4], r[3][:90], None, None, False
                print(f"::warning::biotech: describe {r[0]} in content/biotech.json fda_names")
            rows.append([esc(r[0]) + (f'<em class="cn">{T("中国研发", "From China")}</em>' if cn else ""), esc(r[1]), esc(co), esc(use), self.kind(k, True) if k else "—", self.day(r[2])])
        o = sorted(by, key=by.get, reverse=True)
        rr = [(self.area(a), "", by[a] / by[o[0]], str(by[a]), "v") for a in o]
        ch["ba"] = dict(t="rows", sub=T(f"{F['fy']} 年 FDA 批准的新药，按疾病", f"New drugs of {F['fy']} by disease"), r=[dict(n=r[0], s="", v=r[2], t=r[3], c="v") for r in rr], o=dict(val=40, lab=190))
        canc = by.get("solid", 0) + by.get("blood", 0)
        H += sec(T(f"癌症 {canc} 个，罕见遗传病 {by.get('rare', 0)} 个", f"{canc} for cancer, {by.get('rare', 0)} for rare genetic disease"), T(f"罕见病药病人少，但审批快、定价高、竞争少，所以公司愿意做。{F['fda']} 个里有 {bk.get('small', 0)} 个是小分子或多肽，很多可以口服。", f"Rare diseases have few patients but quick review, high prices and little competition. {bk.get('small', 0)} of the {F['fda']} are small molecules or peptides, many of them pills."), bars(rr), "ba", True)
        H += sec(T(f"{F['fy']} 年获批的全部 {F['fda']} 个新药", f"All {F['fda']} new drugs of {F['fy']}"), T("从最近的开始排。", "Most recent first."), '<div class="tb2">' + table([T("药名", "Brand"), T("成分", "Ingredient"), T("公司", "Company"), T("用途", "Use"), T("技术", "Kind"), T("获批", "Approved")], rows, 5) + "</div>")
        cal = [r for r in C["calendar"] if r[0] >= self.now]
        W = C["watch"]
        so = [r for r in self.t["soon"] if r[6] in W]
        if len(so) < 6:
            print("::warning::biotech: add trials to content/biotech.json watch")
        H += (f'<section class="ev"><div><h2>{T("FDA 接下来要决定的", "Decisions the FDA owes")}</h2><p class="sub">{T("公司公布的审批期限。可能提前批，也可能推迟或拒绝。", "Deadlines announced by the companies. Approval can come early, late or not at all.")}</p><ol class="nws">' + "".join(f'<li><time>{self.day(r[0], True)}</time><p><b>{esc(r[2])}</b> {esc(self.co(r[1]))}{T("，", ", ")}{r[3] if self.zh else r[4]}</p></li>' for r in cal) + "</ol></div>"
              f'<aside><h2>{T("快出结果的三期", "Phase 3 results due")}</h2><p class="sub">{T("主要数据收集完的预计时间，结果通常在之后几个月公布。", "When the main data should be complete. Results usually follow within months.")}</p><ul class="nws">' + "".join(f'<li><time>{self.day(r[0][:7])}</time><p><b>{W[r[6]][0]}</b> {esc(self.co(r[1]))}{T("，", ", ")}{W[r[6]][1 if self.zh else 2]}{T(f"，{r[5]:,} 人", f", {r[5]:,} people")}</p></li>' for r in so) + "</ul></aside></section>")
        qas = [(T(f"{F['fy']} 年 FDA 批了多少新药？", f"How many new drugs did the FDA approve in {F['fy']}?"), T(f"截至 {self.day(self.D['fda']['rows'][0][2], True)}是 {F['fda']} 个，2025 年全年是 {sum(fy['2025'][:2])} 个。", f"{F['fda']} as of {self.day(self.D['fda']['rows'][0][2], True)}, against {sum(fy['2025'][:2])} in all of 2025.")),
               (T("FDA 审批要多久？", "How long does FDA review take?"), T("标准审查从递交算起约 12 个月，优先审查约 8 个月。之前的临床试验通常要六到十年。", "About 12 months from filing for a standard review and 8 for a priority one. The trials before that usually take six to ten years.")),
               (T("PDUFA 日期是什么？", "What is a PDUFA date?"), T("FDA 按法律给自己定的答复期限。到那天之前会批准、拒绝或延期，股价常在这一天大涨大跌。", "The deadline the FDA sets itself by law. By then it approves, refuses or extends, and the share price often moves sharply."))]
        H += faq(qas, self.zh) + self.end([(BASE + "tech.html", T("技术路线", "Technologies")), (BASE + "china.html", T("中国创新药", "China")), (VAX, T("癌症疫苗", "Cancer vaccines"))])
        return self.write(BASE + "approvals.html", T(f"FDA {F['fy']} 年新药名单：{F['fda']} 个获批新药和 2027 年审批日历", f"FDA approvals {F['fy']}: all {F['fda']} new drugs and the 2027 calendar"),
                          T(f"FDA {F['fy']} 年批准的 {F['fda']} 个新药全名单，含公司、用途和技术类型；1985 年以来每年数量；2027 年上半年 FDA 审批日期和三期结果时间表。", f"All {F['fda']} new drugs approved by the FDA in {F['fy']} with company, use and technology; yearly counts since 1985; decision dates and phase 3 readouts for the first half of 2027."), H, qas, ch)

    # ------------------------------------------------------------ deals
    def deals(self):
        T, F, C, u = self.T, self.F, self.C, self.usd
        ch, m, L = {}, C["ma"], C["deals"]
        n, s, x = self.says()["deals"]
        H = head(T("并购与授权", "Takeovers and licences"), x, n, s)
        mx = L[0][5]
        rr = [(esc(r[2]) + "", f"{r[0] if self.zh else r[1]}{' ' if self.zh and r[0].isascii() or r[0][-1].isascii() and self.zh else ''}{T('收购，', ', ')}{r[3] if self.zh else r[4]}", r[5] / mx, u(r[5]), "a" if r[7] == "p" else "v", self.day(r[6])) for r in L]
        ch["ma"] = dict(t="rows", sub=T("2026 年生物医药收购，含附条件付款", "Drug company takeovers of 2026, conditional payments included"), r=[dict(n=re.sub("<.*?>", "", r[0]), s=r[1], v=r[2], t=r[3], c=r[4]) for r in rr], o=dict(val=110, lab=300))
        H += sec(T(f"2026 年最大的 {len(L)} 笔收购", f"The {len(L)} largest takeovers of 2026"), T(f"全年 10 亿美元以上的有 {m['big']} 笔。礼来买得最多，{m['lly'][0]} 笔，约 {u(m['lly'][1])}。", f"{m['big']} were worth $1 billion or more. Lilly bought most often: {m['lly'][0]} deals, about {u(m['lly'][1])}."),
                 f'<div class="lg"><span><i style="background:var(--cv)"></i>{T("已完成", "Completed")}</span><span><i style="background:var(--ca)"></i>{T("还没完成", "Not yet closed")}</span></div>' + bars(rr, ["", "", T("金额", "Value"), T("宣布", "Announced")]), "ma")
        H += sec(T("为什么是现在买", "Why now"), "", '<div class="tw2"><div><h3>' + T("专利到期的时间表摆在那里", "The patent calendar is fixed") + "</h3><p>" + T(f"到 2030 年约有 {u(C['cliff']['by2030'])}的年销售额失去专利保护。自己从头研发要十年，来不及，所以买已经在三期或刚上市的药。", f"About {u(C['cliff']['by2030'])} of yearly sales lose protection by 2030. Starting from scratch takes a decade, so companies buy drugs in phase 3 or just approved.") + "</p></div><div><h3>" + T("买的是什么", "What they buy") + "</h3><p>"
                 + T("肺病、肺癌、长效皮炎针、内分泌，多半是一家公司一个快要成的药。另一类是平台：体内 CAR-T（Kelonia）、ADC（Tubulis）、核药（Lantheus）。", "Mostly single companies with one nearly finished drug: lung disease, lung cancer, long-acting eczema shots, hormone disorders. The rest are platforms: in-body CAR-T (Kelonia), ADCs (Tubulis), radiopharmaceuticals (Lantheus).") + "</p></div><div><h3>" + T("和授权有什么不同", "Takeover or licence") + "</h3><p>"
                 + T("收购是一次付清，买下整家公司。授权先付一小笔首付，药做成了再付大头。中国公司几乎都走授权。", "A takeover pays in full for the whole company. A licence pays a small sum first and the bulk if the drug succeeds. Chinese companies almost always license.") + "</p></div><div><h3>" + T("对股价意味着什么", "What it means for shares") + "</h3><p>"
                 + (lambda q: T(f"生物科技 ETF（XBI）今年 {pct(q['ytd'], 0)}，标普 500 是 {pct(self.D['stocks']['rows']['^GSPC']['ytd'], 0)}。被收购的预期撑住了小公司的估值，但买到哪家谁也猜不准。", f"The biotech ETF, XBI, is {pct(q['ytd'], 0)} this year against {pct(self.D['stocks']['rows']['^GSPC']['ytd'], 0)} for the S&P 500. Hopes of a bid support small companies, but nobody can predict which."))(self.D["stocks"]["rows"]["XBI"]) + "</p></div></div>", "", True)
        A = C["licences"]
        ch["up"] = dict(t="rows", sub=T("合同签下时付的现金，和最高总额", "Cash at signing against the maximum value"), r=[dict(n=f"{r[0] if self.zh else r[1]} → {r[2] if self.zh else r[3]}", s=T(f"最高 {u(r[7])}", f"up to {u(r[7])}"), v=r[6] / 1.3, t=u(r[6]), c="a") for r in sorted((r for r in A if r[6]), key=lambda r: -r[6])], o=dict(val=100, lab=300))
        H += sec(T("看授权要看首付，不看总额", "In a licence, look at the upfront"), T("总额是最好情况下的数字。首付才说明买方有多想要。下面按首付从高到低。", "The headline assumes everything works. The upfront shows how badly the buyer wants it. Highest first."),
                 bars([(f"{r[0] if self.zh else r[1]} → {r[2] if self.zh else r[3]}", r[4] if self.zh else r[5], r[6] / 1.3, u(r[6]), "a", T(f"占 {r[6] / r[7] * 100:.0f}%", f"{r[6] / r[7] * 100:.0f}%")) for r in sorted((r for r in A if r[6]), key=lambda r: -r[6])], ["", "", T("首付", "Upfront"), T("占总额", "Of total")]), "up")
        qas = [(T("2026 年最大的生物医药收购是哪一笔？", "What was the largest biotech takeover of 2026?"), T(f"赛诺菲收购 Insmed，{u(41.0)}，11 月 24 日宣布，预计 2027 年上半年完成。", f"Sanofi's purchase of Insmed for {u(41.0, 0)}, announced on 24 November and due to close in the first half of 2027.")),
               (T("中国最大的一笔对外授权是哪个？", "What is China's largest licence?"), T(f"石药集团把长效减肥多肽授权给阿斯利康，首付 {u(1.2)}，总额最高 {u(18.5)}。", f"CSPC's long-acting obesity peptides to AstraZeneca: {u(1.2)} upfront and up to {u(18.5)} in all."))]
        H += faq(qas, self.zh) + self.end([(BASE + "china.html", T("中国创新药", "China")), (BASE + "drugs.html", T("专利悬崖", "The patent cliff")), (BASE + "stocks.html", T("创新药股票", "Drug stocks"))])
        return self.write(BASE + "deals.html", T("2026 年医药并购和授权：最大收购、首付金额和买家", "Pharma deals of 2026: the largest takeovers and licences"),
                          T(f"2026 年前三季度生物医药并购首付 {u(m['q3'])}，已超过 2025 年全年。{len(L)} 笔最大收购和 {len(A)} 笔中国对外授权的金额、首付和进度。", f"Upfront takeover value reached {u(m['q3'])} in nine months, more than all of 2025. The {len(L)} largest takeovers and {len(A)} licences from China, with upfront cash and status."), H, qas, ch)

    # ------------------------------------------------------------ contract research and manufacturing
    def link(self, t):
        """A company's own page on this site, if there is one."""
        if os.path.exists(os.path.join(ROOT, "stock", t + ".html")):
            return f"{self.p}/stock/{t}.html"
        return f"/zh/a-share/stock/{t[:6]}.html" if self.zh and t[-3:] in (".SS", ".SZ") and os.path.exists(os.path.join(ROOT, "zh", "a-share", "stock", t[:6] + ".html")) else None

    def cxo(self):
        T, F, C, D = self.T, self.F, self.C, self.D
        X, CO, Q, R, N = C["cxo"], D["cxo"]["co"], D["cxo"]["q"], D["stocks"]["rows"], F["cx"]
        i = 1 if self.zh else 2
        nm = lambda t: N[t][i]  # noqa: E731
        r0 = lambda v: int(abs(v) + .5) * (1 if v > 0 else -1)  # noqa: E731  whole per cent, halves away from zero
        gr = lambda v: "" if v is None else pct(r0(v), 0)  # noqa: E731
        gc = lambda v: "" if v is None else cls(r0(v))  # noqa: E731
        ch = {}
        n, sm, x = self.says()["cxo"]
        H = head(T("医药外包 CRO / CDMO", "Drug contractors: CRO and CDMO"), x, n, sm)
        hand = {t: dict(yoy=v[4]) for t, v in X["fin"].items()}
        fin = lambda t: CO.get(t) or hand.get(t) or {}  # noqa: E731
        cap = lambda t: R.get(t, {}).get("cap") or 0  # noqa: E731

        # the chain: every company under each step it works in
        cols, pic = "", []
        for k, zn, en, zd, ed in STEPS:
            L = sorted((r for r in X["rows"] if k in r[5]), key=lambda r: (r[5][0] != k, -cap(r[0])))
            cols += f'<div><h3>{T(zn, en)}</h3><p>{T(zd, ed)}</p><ul>'
            for r in L:
                y = fin(r[0]).get("yoy")
                cols += f'<li><button type="button" data-c="{r[0]}"{"" if r[5][0] == k else " class=o"}><span>{esc(r[i])}</span><b class="{gc(y)}">{gr(y)}</b></button></li>'
            cols += "</ul></div>"
            pic.append([T(zn, en), [[r[i], int(r[5][0] == k), gr(fin(r[0]).get("yoy")), gc(fin(r[0]).get("yoy"))] for r in L]])
        info = {r[0]: [r[i], r[3 if self.zh else 4], len(r[5])] for r in X["rows"]}
        H += sec(T(f"从实验室到药厂：{len(X['rows'])} 家公司各做哪一步", f"From laboratory to factory: what {len(X['rows'])} companies do"),
                 T(f"亮的是主业，暗的是也在做。数字是最近一期财报的收入增速。康龙化成做其中五步，药明康德在 2025 年卖掉了临床业务。",
                   "Bright names are main businesses, dim ones are sidelines. Figures are revenue growth in the latest report. Pharmaron works at five steps; WuXi AppTec sold its clinical business in 2025."),
                 f'<p class="cnm" id="cnm" aria-live="polite">&nbsp;</p><div class="cn7" id="cn7">{cols}</div>', "cn7")

        # orders against revenue
        O = sorted(X["orders"], key=lambda r: -r[1])
        mx = max(r[1] for r in O)
        over = sum(r[1] > r[2] for r in O)
        ch["ord"] = dict(t="rows", r=[dict(n=nm(r[0]), v=r[1] / mx, t=gr(r[1]), u=T(f"收入 {gr(r[2])}", f"rev. {gr(r[2])}"), uc="#a684e6", c="a") for r in O], sub=T("订单同比增速，最右边是同期收入增速", "Growth in orders; far right: revenue growth"),
                         num=[f"{over} / {len(O)}", T("家公司订单比收入涨得快", "companies where orders outgrew revenue"), ""], o=dict(val=190, lab=200))
        dl = f'<div class="lg"><span><i style="background:var(--ca)"></i>{T("订单", "Orders")}</span><span><i style="background:var(--cv)"></i>{T("收入", "Revenue")}</span></div><div class="od">'
        for r in O:
            dl += (f'<div><span>{nm(r[0])}<small>{r[3 if self.zh else 4]}</small></span><i><u class="a" style="width:{r[1] / mx * 100:.1f}%"></u><u class="v" style="width:{max(r[2], .5) / mx * 100:.1f}%"></u></i><b><em>{gr(r[1])}</em><em>{gr(r[2])}</em></b></div>')
        dl += "</div>"
        bt = T("、", ", ").join(f"{nm(t)} {v:.2f}" for t, v in X["btb"])
        H += sec(T("订单涨得比收入快，明后年的收入有了底", "Orders are growing faster than revenue"),
                 T(f"外包公司先签单，几个月到两年后才算收入。公布了订单的 {len(O)} 家里，{over} 家订单涨得更快，做动物安全试验的三家翻了一倍以上。海外几家每确认 1 元收入新签的订单：{bt}，都超过 1。",
                   f"Contractors sign first and book the revenue months or years later. Of the {len(O)} that publish orders, {over} grew them faster than revenue, and three Chinese safety-testing companies more than doubled them. New orders per dollar of revenue abroad: {bt}, all above 1."),
                 dl, "ord")
        # eight quarters say recovery, the whole cycle says how deep it was
        cq = lambda e: f"{e[2:4]}Q{int(e[5:7]) // 3}"  # noqa: E731
        ch["cyc"] = dict(t="cols", f="p", lab=42, l=[cq(r[0]) for r in Q], s=[dict(n=T("收入增速中位数", "Median revenue growth"), c="a", y=[r[1] for r in Q])], sub=T(f"A 股 {Q[-1][3]} 家外包公司，单季收入同比的中位数", f"Median year-on-year growth of quarterly revenue, {Q[-1][3]} mainland contractors"),
                         notes=[T(f"{r[2]} / {r[3]} 家增长", f"{r[2]} of {r[3]} grew") for r in Q], num=[pct(Q[-1][1], 1), self.qt(Q[-1][0]), ""])
        hi = max(Q, key=lambda r: r[1])
        H += sec(T(f"这一轮低谷在 {self.qt(F['cl'][0])}，现在还没回到 2022 年的水平", f"The low was {self.qt(F['cl'][0])}, and 2022 growth is not back yet"),
                 T(f"单季收入增速的中位数从 {self.qt(hi[0])}的 {pct(hi[1], 0)} 降到 {pct(F['cl'][1], 0)}，{self.qt(Q[-1][0])}是 {pct(Q[-1][1], 0)}，{Q[-1][3]} 家里 {Q[-1][2]} 家在增长。",
                   f"The median company went from {pct(hi[1], 0)} in {self.qt(hi[0])} to {pct(F['cl'][1], 0)}. In {self.qt(Q[-1][0])} it was {pct(Q[-1][1], 0)}, with {Q[-1][2]} of {Q[-1][3]} growing."),
                 svg("cyc", T("外包公司收入增速", "Revenue growth of contractors"), False, " tall"), "cyc", True)

        # who depends on whom, and the law
        ab = sorted((r for r in X["rows"] if r[6] and r[6] >= 25), key=lambda r: -r[6])
        rr = [(nm(r[0]), "", r[6] / 100, f"{r[6]:.0f}%", "a" if r[0][:4] in ("6032", "2269", "3007", "0028") else "v") for r in ab]
        ch["abr"] = dict(t="rows", sub=T("2025 年来自境外客户的收入占比", "Share of 2025 revenue from clients abroad"), r=[dict(n=a, s="", v=v, t=t, c="a" if v >= .7 else "v") for a, _, v, t, _ in rr], o=dict(val=60, lab=190))
        H += sec(T("大公司的收入多半来自海外", "The large ones live on foreign clients"),
                 T("2025 年境外客户占收入的比例。做生产和化学合成的多在七成以上，做动物试验和临床的主要靠国内。药明生物是 2026 上半年的数字。", "Clients abroad as a share of 2025 revenue. Manufacturing and chemistry are mostly above 70%; animal testing and clinical work depend on clients at home. WuXi Biologics is the first half of 2026."),
                 '<div class="ab2">' + bars([(a, b, v, t, "a" if v >= .7 else "v") for a, b, v, t, _ in rr]) + "</div>", "abr")
        us = tiles([(nm(t), f"{v:.0f}%", (z if self.zh else e), "") for t, v, z, e in X["us"]])
        H += sec(T("最大的风险是美国的《生物安全法案》", "The largest risk is the American BIOSECURE Act"),
                 T("法案已经生效，但限制哪些公司的名单还没有公布。", "The law is in force, but the list of companies it restricts has not been published."),
                 us + f'<div class="lw"><div><h3>{T("事情到了哪一步", "Where it stands")}</h3>{self.news(X["law"])}</div><div><h3>{T("法案管什么", "What the law does")}</h3><p>'
                 + T("美国政府机构不能采购名单上公司的生物技术设备和服务，也不能把合同、贷款和拨款给在项目里用这些公司的企业。它没有直接禁止药企自费委托中国公司，但卖药给政府医保的大药企会担心受牵连。",
                     "US agencies may not buy biotechnology equipment or services from a listed company, nor give contracts, loans or grants to firms that use one for that work. It does not ban a drug company from hiring a Chinese contractor with its own money, though large companies that sell to the government worry about being caught.") + "</p><p>"
                 + T("名单出来后还要先改联邦采购规则，规则改完 60 到 90 天才生效，已经签的合同有最长五年的过渡期。", "After the list comes a change to federal purchasing rules; the ban starts 60 to 90 days after that, and contracts already signed get up to five years.") + "</p><p>"
                 + T("到目前为止订单没有减少：药明康德来自美国客户的收入占比从 2025 年的 72% 升到 2026 上半年的 77%。想接替的韩国和欧洲公司在扩产，三星生物正在收购瑞士多肽公司 PolyPeptide。",
                     "Orders have not suffered so far: US clients rose from 72% of WuXi AppTec's revenue in 2025 to 77% in the first half of 2026. Korean and European rivals are adding plants, and Samsung Biologics is buying the Swiss peptide maker PolyPeptide.") + "</p></div></div>")

        # monkeys
        M, J = X["monkey"], X["joinn"]
        KM = {"tender": T("中标价", "tender"), "budget": T("预算价", "budget"), "farm quote": T("猴场报价", "farm quote")}
        ch["mky"] = dict(t="cols", f="k", lab=38, hot=len(M) - 1, l=[m[0] if len(m[0]) == 4 else m[0][2:].replace("-", ".") for m in M], s=[dict(n=T("每只价格，元", "Price each, yuan"), c="a", y=[m[1] * 1e4 for m in M])], notes=[KM[m[3]] for m in M], sub=T("食蟹猴每只价格，元。2020 年是预算价，2026 年 11 月是报价，其余是中标价", "One long-tailed macaque, in yuan. 2020: budget; November 2026: asking price; others: public tenders"),
                         num=[T(f"{M[-1][1]:g} 万元", f"¥{M[-1][1] * 10:g}k"), T("11 月猴场报价", "farm quote, Nov"), ""])
        H += sec(T("一只实验猴报价 25 万元，一年半涨了近两倍", "A laboratory monkey is now quoted at about ¥255,000"),
                 T(f"新药上人体之前要先在猴子身上测毒性。食蟹猴 2022 年涨到近 20 万元，2025 年跌回 {M[4][1]} 万元，猴场那几年不愿留种，现在订单回来却没有猴了。2020 年是预算价，2026 年 11 月是猴场报价，其余是政府采购的中标价。",
                   f"Toxicity is tested in monkeys before people. A long-tailed macaque cost almost ¥200,000 in 2022 and ¥{M[4][1] * 10:.0f},000 in 2025, when farms stopped keeping breeding stock. Now orders are back and the animals are not. 2020 is a budget, November 2026 a farm's asking price, the rest public tenders."),
                 svg("mky", T("食蟹猴价格", "Monkey prices"), False, " tall"), "mky", True)
        yi = lambda v, d=2: T(f"{v:.{d}f} 亿元", f"¥{v * 100:,.0f}M")  # noqa: E731
        H += sec(T("昭衍新药的利润，九成多来自猴子涨价", "Most of Joinn's profit is the rising value of its monkeys"),
                 T("昭衍自己养猴，猴价涨了要计入利润。看它的主业要看实验室服务这一项。", "Joinn owns monkey farms, and a higher price counts as profit. Its actual business is the laboratory line."),
                 tiles([(T("前三季度净利润", "Net profit, nine months"), yi(J["np"]), T(f"扣除一次性项目后 {yi(J['core'])}", f"{yi(J['core'])} excluding one-off items"), ""),
                        (T("其中：猴子涨价", "Of which: monkeys"), yi(J["ape"]), T("只是账面上重新估价", "a revaluation on paper"), ""),
                        (T("实验室服务", "Laboratory services"), yi(J["lab"]), T(f"去年同期亏损 {yi(-J['lab0'])}", f"a loss of {yi(-J['lab0'])} a year earlier"), "")]))

        # money
        B = X["fund"]
        ch["fnd"] = dict(t="cols", f="m", lab=30, l=[b[0] for b in B], s=[dict(n=T("融资额，美元", "Raised"), c="s", y=[b[1] * 1000 for b in B])], sub=T("全球生物医药公司每年前三季度的融资额，美元", "Raised by drug companies worldwide in the first nine months"),
                         num=[self.usd(B[-1][1]), T(f"{B[-1][0]} 年前三季度", f"nine months of {B[-1][0]}"), ""])
        H += sec(T("订单从哪来：药企重新有钱了", "Where the orders come from: drug companies have money again"),
                 T(f"生物医药公司今年前三季度融资 {self.usd(B[-1][1])}，比去年同期多 {(B[-1][1] / B[-2][1] - 1) * 100:.0f}%，仅次于 2020 和 2021 年。小公司多半没有自己的实验室和工厂，拿到钱后要把研究、试验和生产交给外包公司，订单会晚一步跟上。",
                   f"Drug companies raised {self.usd(B[-1][1])} in nine months, {(B[-1][1] / B[-2][1] - 1) * 100:.0f}% more than a year earlier and behind only 2020 and 2021. Most small companies have no laboratories or plants of their own, so research, trials and production go to contractors, and orders follow the money."),
                 svg("fnd", T("生物医药融资额", "Drug company fundraising"), False, " tall"), "fnd")

        # everyone
        CUR = {"USD": ("亿美元", "$"), "CNY": ("亿元", "¥"), "CHF": ("亿瑞郎", "CHF "), "KRW": ("亿韩元", "₩")}

        def rev(t):
            f = CO.get(t)
            if f:
                v, c, k = f["rev"], f["cur"], int(f["e"][5:7])
                per = {3: T("一季度", "Q1"), 6: T("上半年", "H1"), 9: T("前三季度", "9 months"), 12: T("全年", "Full year")}.get(k, f["e"][:7])
            elif t in X["fin"]:
                a, b, v, c, _ = X["fin"][t]
                per = a if self.zh else b
            else:
                return "—"
            return (f"{v / 100:,.{0 if v >= 100000 else 1}f} {CUR[c][0]}" if self.zh else f"{CUR[c][1]}{v / 1000:,.{0 if v >= 100000 else 1 if v >= 1000 else 2}f}B") + f"<small>{per}</small>"
        td = lambda v: "—" if v is None else f'<span class="{gc(v)}">{gr(v)}</span>'  # noqa: E731
        md = lambda L: statistics.median(L) if L else None  # noqa: E731
        body = ""
        for k, zn, en, zd, ed in STEPS:
            L = sorted((r for r in X["rows"] if r[5][0] == k), key=lambda r: -cap(r[0]))
            if not L:
                continue
            y = md([R[r[0]]["ytd"] for r in L if r[0] in R])
            body += f'<tr class="gh"><td class="l" colspan="8"><b>{T(zn, en)}</b><span>{T(f"{len(L)} 家，今年股价中位数 {pct(y, 0)}", f"{len(L)} companies, median share price {pct(y, 0)} this year")}</span></td></tr>'
            for r in L:
                f, z, u = fin(r[0]), R.get(r[0], {}), self.link(r[0])
                c = z.get("cap")
                body += (f'<tr><td class="l">{f"<a href={chr(34)}{u}{chr(34)}>{esc(r[i])}</a>" if u else esc(r[i])}<small>{esc(r[3 if self.zh else 4])}</small></td><td>{rev(r[0])}</td><td>{td(f.get("yoy"))}{"*" if r[0] in ("1548.HK", "688293.SS", "CRL") else ""}</td><td>{"—" if f.get("gm") is None else f"{f["gm"]:.0f}%"}</td>'
                         f'<td>{"—" if r[6] is None else f"{r[6]:.0f}%"}</td><td>{td(z.get("ytd"))}</td><td>{td(z.get("y3"))}</td><td>{"—" if not c else T(f"{c * 10:,.0f} 亿", f"${c:,.1f}B")}</td></tr>')
        H += sec(T(f"{len(X['rows'])} 家公司一览", f"All {len(X['rows'])} companies"), T("按主业分组，组内按市值从大到小，市值折算成美元。", "Grouped by main business, largest first; market values in US dollars."),
                 '<div class="tw"><table class="tb stt cxt"><thead><tr>' + "".join(f'<th{" class=l" if j == 0 else ""}>{h}</th>' for j, h in enumerate([T("公司", "Company"), T("收入", "Revenue"), T("同比", "Growth"), T("毛利率", "Gross margin"), T("境外收入", "From abroad"), T("今年股价", "Shares, 2026"), T("三年", "3 years"), T("市值", "Value")])) + f"</tr></thead><tbody>{body}</tbody></table></div>"
                 + '<p class="nt">' + T("* 金斯瑞上年同期有一大笔授权收入，按可比口径增长 27.3%；奥浦迈并入了澎立生物；Charles River 卖掉了部分业务，三季度内生增长 4.7%。没上市的大公司还有 Syneos、Parexel、Catalent，赛默飞旗下的 PPD 也是临床 CRO 前几名。",
                                       "* GenScript booked a large licence fee a year earlier and grew 27.3% on a comparable basis; OPM consolidated a preclinical CRO; Charles River sold businesses and grew 4.7% organically in Q3. Large private companies: Syneos, Parexel and Catalent. Thermo Fisher owns PPD, another of the leading clinical CROs.") + "</p>")
        qas = [(T("CRO、CDMO 和 CXO 有什么区别？", "What is the difference between a CRO and a CDMO?"), T("CRO 替药企做研究和试验，按项目收费。CDMO 替药企开发工艺和生产，药卖得越好订单越多。CXO 是中文里对两者的统称。", "A CRO does research and trials for a drug company and is paid by the project. A CDMO develops the process and makes the drug, so it earns more when the drug sells. CXO is a Chinese umbrella term for both.")),
               (T("药明康德、药明生物、药明合联是什么关系？", "How are the three WuXi companies related?"), T("药明康德做化学药和多肽，药明生物做抗体，是两家分别上市的公司。药明合联做 ADC，是药明生物的控股子公司。", "WuXi AppTec works on chemistry and peptides, WuXi Biologics on antibodies; they are separate listed companies. WuXi XDC makes ADCs and is a controlled subsidiary of WuXi Biologics.")),
               (T("《生物安全法案》已经限制药明康德了吗？", "Does the BIOSECURE Act already restrict WuXi AppTec?"), T(f"还没有。法案没有点名公司，名单到 {self.day(X['law'][0][0], True)}还没公布。药明康德 6 月被列入国防部的 1260H 名单，8 月法院叫停，11 月被移出。", f"Not yet. The law names no company and its list had not appeared by {self.day(X['law'][0][0], True)}. WuXi AppTec was put on the Pentagon's 1260H list in June, a court suspended that in August, and it was removed in November.")),
               (T("外包公司比创新药公司安全吗？", "Are contractors safer than drug developers?"), T("不赌单个药的成败，收入更稳，但会跟着药企的融资一起涨落。2022 到 2024 年收入增速大幅下滑，股价跌得也很深。", "They do not depend on a single drug, so revenue is steadier, but it rises and falls with the funding of their clients. Growth collapsed between 2022 and 2024 and so did the shares."))]
        H += faq(qas, self.zh) + foot(T("收入来自公司财报，每日检查更新；订单、境外占比和猴价按公告和政府采购结果手工整理。", "Revenue comes from company reports and is checked daily; orders, foreign shares and monkey prices are compiled from filings and public tenders."), [(BASE + "stocks.html", T("创新药股票", "Drug stocks")), (BASE + "china.html", T("中国创新药", "China")), (BASE + "deals.html", T("并购与授权", "Deals"))], self.zh)
        return self.write(BASE + "cxo.html", T(f"CXO 板块：{len(X['rows'])} 家 CRO、CDMO 公司的订单、收入和生物安全法案", "CRO and CDMO companies: orders, revenue and the BIOSECURE Act"),
                          T(f"药明康德、药明生物、康龙化成、昭衍新药等 {len(X['rows'])} 家 CRO 和 CDMO 公司：各做哪一步、订单和收入增速、境外收入占比、实验猴价格、《生物安全法案》最新进展，和股价市值一览。",
                            f"{len(X['rows'])} contract research and manufacturing companies, from WuXi AppTec and Samsung Biologics to IQVIA and Lonza: what each does, orders against revenue, dependence on US clients, monkey prices and the BIOSECURE Act."), H, qas, ch, js={"cx": {"co": info, "pic": pic, "st": {r[0]: r[5] for r in X["rows"]}, "nm": {k: T(z, e) for k, z, e, *_ in STEPS}}})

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
        n, sm, x = self.says()["stocks"]
        H = head(T("创新药股票", "Drug stocks"), x, n, sm)
        e = dt.date.fromisoformat(X[-1])
        for k, d0, w, we in (("y1", (e - dt.timedelta(days=364)).isoformat(), "一年前", "a year ago"), ("y3", X[0], "三年前", "three years ago")):
            i0 = next(i for i, d in enumerate(X) if d >= d0)
            i0 = max(i0, 1) if k == "y3" else i0
            s = []
            for g in C["stocks"]:
                m = [W[r[0]] for r in g["rows"] if W.get(r[0]) and W[r[0]][i0]]
                s.append(dict(n=g[z], c=g["c"], y=[round(sum(a[i] / a[i0] for a in m) / len(m) * 100, 1) for i in range(i0, len(X))]))
            s.append(dict(n=T("标普 500", "S&P 500"), c="#f0f1ff", dash=1, w=1.8, y=[round(v / W["^GSPC"][i0] * 100, 1) for v in W["^GSPC"][i0:]]))
            s.append(dict(n=T("生物科技 ETF XBI", "Biotech ETF XBI"), c="#5f8ff0", dash=1, w=1.8, y=[round(v / W["XBI"][i0] * 100, 1) for v in W["XBI"][i0:]]))
            b = max(s[:-2], key=lambda q: q["y"][-1])
            top = max(((W[r[0]][-1] / W[r[0]][i0], names[r[0]]) for g in C["stocks"] if g[z] == b["n"] for r in g["rows"] if W.get(r[0]) and W[r[0]][i0]))
            solo = T(f"其中 {top[1]} 一只变成 {top[0]:.1f} 倍，拉高了整组。", f" {top[1]} alone went up {top[0]:.1f}-fold and lifts the whole group.") if top[0] > 4 else ""
            alt.setdefault("run", {})[k] = dict(x=X[i0:], s=s, num=[pct(b["y"][-1] - 100, 0), b["n"], T(f"从{w}起", f"since {we}")],
                                               sub=T(f"每组里各投一样多，{w}投 100，现在值多少。最好的是{b['n']}，{b['y'][-1]:,.0f}；标普 500 是 {s[-2]['y'][-1]:,.0f}。按当地货币算。{solo}", f"Equal amounts in each stock of a group: what 100 invested {we} is worth now. {b['n']} did best at {b['y'][-1]:,.0f}, against {s[-2]['y'][-1]:,.0f} for the S&P 500. In local currencies.{solo}"))
        ch["run"] = dict(t="line", f="n", **alt["run"]["y1"])
        H += f'<section class="tp">{ctl("run", [("y1", T("一年", "1 year")), ("y3", T("三年", "3 years"))])}<h2 data-s="run">{T("五组放在一起比", "Five groups side by side")}</h2><p class="sub" id="run-t">{alt["run"]["y1"]["sub"]}</p>' + svg("run", T("五组创新药股票走势", "Five groups of drug stocks"), True, " tall") + "</section>"
        CUR = {"USD": "$", "HKD": "HK$", "CNY": "¥", "KRW": "₩", "CHF": "CHF "}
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
        H += sec(T(f"{len(L)} 只创新药相关股票", f"{len(L)} drug stocks"), T("分五组，组内按市值从大到小，市值折算成美元。", "In five groups, largest first; market values in US dollars."),
                 '<div class="tw"><table class="tb stt"><thead><tr>' + "".join(f'<th{" class=l" if i == 0 else ""}>{h}</th>' for i, h in enumerate([T("公司", "Company"), T("股价", "Price"), T("今日", "Day"), T("近 1 月", "1 month"), T("今年", "This year"), T("三年", "3 years"), T("距一年高点", "From high"), T("预期市盈率", "Forward P/E"), T("市值", "Value")])) + f"</tr></thead><tbody>{body}</tbody></table></div>", "all")
        O = sorted(L, reverse=True)
        mm = max(abs(v) for v, _ in O)
        ch["all"] = dict(t="rows", sub=T("今年涨跌", "This year"), r=[dict(n=names[t], v=abs(v) / mm, t=pct(v, 0), s="", c="a" if v > 0 else "g") for v, t in [*O[:7], *O[-5:]]], o=dict(val=80, lab=180))
        far = [t for v, t in O if v > 200]
        P = [q for q in O if q[1] not in far]
        ch["yt"] = dict(t="cols", f="p", neg=1, l=[names[t] for v, t in P], s=[dict(n=T("今年", "This year"), c="a", y=[v for v, _ in P])], sub=T("今年以来涨跌，从高到低", "Change this year, best to worst"))
        nup = sum(v > 0 for v, _ in O)
        H += sec(T(f"今年 {nup} 只涨、{len(O) - nup} 只跌，最好和最差差了 {hi[0] - lo[0]:.0f} 个百分点", f"{nup} up, {len(O) - nup} down, and {hi[0] - lo[0]:.0f} points between best and worst"),
                 T(f"{names[hi[1]]} {pct(hi[0], 0)}，{names[lo[1]]} {pct(lo[0], 0)}。一个试验结果就能让股价翻倍或腰斩，单只的风险远大于一般行业。鼠标放上去看每一只" + (f"，{'、'.join(names[t] for t in far)}涨得太多，没有画进来" if far else "") + "。", f"{names[hi[1]]} {pct(hi[0], 0)}, {names[lo[1]]} {pct(lo[0], 0)}. One trial result can double or halve a share price, so single names carry far more risk than in most industries. Hover for each name." + (f" {', '.join(names[t] for t in far)} is off the scale and left out." if far else "")),
                 svg("yt", T("今年涨跌", "Change this year"), False, " tall"), "yt", True)
        G = {g["k"]: g for g in C["stocks"]}
        gd = lambda k: [G[k][z], G[k]["zd" if self.zh else "ed"]]  # noqa: E731
        H += sec(T("五组公司，赚的是五种钱", "Five groups, five ways to earn"), "", table([T("分组", "Group"), T("怎么赚钱", "How it earns"), T("怕什么", "What hurts"), T("今年中位数", "Median this year")], [
            [*gd("big"), T("专利到期，美国压价", "Patent expiry, US price cuts"), td(F["grp"]["big"])], [*gd("us"), T("试验失败，融资稀释", "Failed trials, share sales"), td(F["grp"]["us"])], [*gd("hk"), T("海外权益被退回，美国限制授权", "Licences handed back, US limits on them"), td(F["grp"]["hk"])],
            [*gd("cn"), T("医保谈判降价", "Price cuts for insurance listing"), td(F["grp"]["cn"])], [*gd("cxo"), T("药企削减开支，美国限制中国代工", "Spending cuts, US limits on Chinese contractors"), td(F["grp"]["cxo"])]], 3))
        qas = [(T("创新药股票和普通医药股有什么不同？", "How do drug-development stocks differ from other health stocks?"), T("股价主要看试验结果和审批，而不是当年利润。很多公司还没有盈利，靠增发和授权收入活着。", "They move on trial results and approvals rather than on this year's profit. Many are not yet profitable and live on share sales and licence income.")),
               (T("有哪些创新药 ETF？", "Which ETFs cover the sector?"), T(f"美股有 XBI（中小公司为主，今年 {pct(R['XBI']['ytd'], 0)}）和 IBB（大公司为主），港股和 A 股有跟踪恒生生物科技、中证创新药等指数的基金。", f"In the US, XBI (mostly small and mid-sized companies, {pct(R['XBI']['ytd'], 0)} this year) and IBB (larger ones). Hong Kong and the mainland have funds on the Hang Seng Biotech and CSI innovative drug indexes."))]
        H += faq(qas, self.zh) + self.end([(BASE + "deals.html", T("并购与授权", "Deals")), ("/stock/LLY.html", T("礼来个股页", "Eli Lilly")), ("/stock/MRNA.html", T("Moderna 个股页", "Moderna"))])
        return self.write(BASE + "stocks.html", T(f"创新药股票一览：{len(L)} 只大药企、生物科技、港股和 A 股创新药", f"Drug stocks: {len(L)} pharma, biotech, Hong Kong and mainland names"),
                          T(f"{len(L)} 只创新药股票的股价、涨跌、估值和市值，分全球大药企、欧美生物科技、港股、A 股和研发生产外包五组。更新到 {S['day']}。", f"Prices, returns, valuations and size of {len(L)} drug stocks in five groups: large pharma, Western biotech, Hong Kong, mainland China and contract makers. Updated {S['day']}."), H, qas, ch, alt)

    def all(self):
        return [self.overview(), self.drugs(), self.glp1(), self.tech(), self.china(), self.approvals(), self.deals(), self.cxo(), self.stocks()]


def main():
    te.g.OUT = ROOT
    load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))  # noqa: E731
    D, C = load("data", "biotech.json"), load("content", "biotech.json")
    for lang in ("en", "zh"):
        print("wrote", *Section(lang, D, C).all())


if __name__ == "__main__":
    main()
