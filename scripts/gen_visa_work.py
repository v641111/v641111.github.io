# -*- coding: utf-8 -*-
"""/green-card/h1b.html and /green-card/perm.html, English and Chinese: H-1B filings and PERM cases by month.

    python scripts/gen_visa_work.py     writes the four pages (offline)

Counts come from the Labor Department's quarterly disclosure files, tallied outside this repository into
data/h1b.json, data/perm.json and the company lists data/{h1b,perm}_co.{zh,en}.json, which the pages fetch.
Not part of the daily run: the files change once a quarter. The figures typed in below (PERM) are the
department's own totals and change with the same release; the queue figures change every month.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_visa_work"]
import gen_home as gh  # noqa: E402
import gen_visa  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, UPDATED = "https://zxcapitalgroup.com", "2026-12-27"
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
# PERM Selected Statistics, FY2025 Q4 and FY2026 Q4: cases received per quarter from October, the year before and the last year
RCV = [(("10–12月", "Oct–Dec"), 34187, 30757), (("1–3月", "Jan–Mar"), 21167, 24604), (("4–6月", "Apr–Jun"), 28383, 26872), (("7–9月", "Jul–Sep"), 34112, 28576)]
QUEUE, AVG = (90121, 157669), (300, 11, "November")          # PERM cases pending at the end of September and a year before; average days, and the month they were given for
PWD = [(8, 5090), (9, 14365), (10, 13123), (11, 11199)]          # prevailing wage requests pending on 2026-11-30, by month received


def load(n):
    with open(os.path.join(ROOT, "data", n), encoding="utf-8") as f:
        return json.load(f)


def series(s):
    """'3:5,,2' -> 7: a company's monthly counts from month 3 on"""
    return {int(s.split(":")[0]) + i: int(v) for i, v in enumerate(s.split(":")[1].split(",")) if v} if s else {}


class Page:
    def __init__(self, lang):
        self.lang, self.zh = lang, lang == "zh"
        self.p = "/zh" if self.zh else ""

    def T(self, a, b):
        return a if self.zh else b

    def seg(self, i, L):
        return f'<div class="sg2" id="{i}">' + "".join(f'<button type="button" data-v="{a}">{b}</button>' for a, b in L) + "</div>"

    def qb(self, L, top):
        """groups of columns: [(label, [(class, value, text)])]"""
        return '<div class="qb">' + "".join('<div><div class="bx">' + "".join(f'<i class="{c}" style="height:{v / top * 100:.1f}%"><u>{t}</u></i>' for c, v, t in B) + f"</div><span>{n}</span></div>" for n, B in L) + "</div>"

    def middle(self, k):
        """trend, (waiting time,) breakdown and companies: filled in by workvisa.js"""
        T = self.T
        cut = [("occ", T("职业", "Job")), ("ind", T("行业", "Industry"))] + ([("cit", T("国籍", "Nationality")), ("cls", T("身份", "Status"))] if k == "perm" else []) + [("stt", T("地点", "State")), ("pay", T("年薪", "Pay"))]
        return (f'<section class="hx k"><div class="hd"><h2 id="ht"></h2></div><div class="lg"><span><i class="ka"></i><em id="la"></em></span><span><i class="kb"></i><em id="lb"></em></span></div><div class="mc" id="mc"></div><p class="ft2" id="hn"></p></section>'
                + (f'<section class="hx"><div class="hd"><h2 id="wh"></h2></div><p id="ws"></p><div class="wt" id="wt"></div></section>' if k == "perm" else "")
                + f'<section class="hx{" k" if k == "perm" else ""}"><div class="hd"><h2 id="pt"></h2></div><div class="cs2">{self.seg("fp", [("ytd", ""), ("y1", ""), ("all", "")])}<select id="ps" aria-label="{T("选单个月份", "Pick one month")}"></select></div>'
                f'<div class="cs2">{self.seg("pg", cut)}</div><div class="pw"><svg id="pv" viewBox="-110 -110 220 220" role="img" aria-label="{T("构成", "Breakdown")}"></svg><ul class="pl" id="pl"></ul></div><p class="ft2" id="pn"></p>'
                f'<div class="ch2"><h3 id="ct"></h3><label class="sr"><input id="cq" type="search" placeholder="{T("搜公司名，中英文都行", "Search a company")}" aria-label="{T("搜公司名", "Search a company")}" autocomplete="off"></label></div><div class="cap" id="cc"></div><div class="cl" id="cl"></div><button type="button" class="mr" id="mr" style="display:none"></button></section>')

    def write(self, k, name, title, desc, h, data, qas):
        T = self.T
        path = f"{self.p}/green-card/{k}.html"
        faq = "".join(f'<details{"" if i else " open"}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>' for i, (a, b) in enumerate(qas))
        h += f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>{faq}</div></section>'
        ld = seo.ld({"@type": "Dataset", "name": name, "description": desc, "url": DOMAIN + path, "temporalCoverage": "2022-10/2026-09" if k == "perm" else "2024-10/2026-08"},
                    [(T("首页", "Home"), self.p + "/"), (T("绿卡排期", "Green Card Dates"), self.p + "/green-card/"), (name, path)], qas, UPDATED)
        zx_ui.page(self.lang, title, desc if self.zh else desc[:158], path, gen_visa.tabs(f"/green-card/{k}.html", self.zh) + h, "workvisa", data, "/green-card/", ld, css=("btabs.css", "green-card.css"))

    def h1b(self):
        T, D = self.T, load("h1b.json")
        t, mo = D["t"], D["mo"]
        n = lambda w, a, b, e="re": sum(sum(t[w][x]["occ"][i]) for x in e for i, m in enumerate(mo) if a <= m <= b)  # noqa: E731
        c1, c0, w1, w0 = n("chg", 2601, 2608), n("chg", 2501, 2508), n("new", 2601, 2608), n("new", 2501, 2508)
        ch = lambda a, b: T(f"{'多' if a > b else '少'} {abs(a / b - 1) * 100:.0f}%", f"{'up' if a > b else 'down'} {abs(a / b - 1) * 100:.0f}%")  # noqa: E731
        I = [i for i, m in enumerate(mo) if 2601 <= m <= 2608]
        num = lambda s: sum(int(x) for i, x in enumerate(s.split(",")) if x and i in I)  # noqa: E731
        best = sorted(((num(c[3]), c[0]) for c in load(f"h1b_co.{self.lang}.json")), reverse=True)[:5]
        tops = T("、", ", ").join(f"{b}{T(' ', ' (')}{a:,}{T(' 份', ')')}" for a, b in best)
        m = D["mini"]
        mini = lambda v, mk: '<div class="mnt">' + "".join(f'<div><div class="bx"><i class="v" title="{T(f"{j + 1} 月", MON[j])} {x:.1f}%" style="height:{x / 78 * 100:.1f}%">{f"<u>{x:.0f}%</u>" if j + 1 in mk else ""}</i></div><span>{T(j + 1, MON[j][0])}</span></div>' for j, x in enumerate(v)) + "</div>"  # noqa: E731
        name = T("H-1B 工作趋势", "H-1B Trends")
        box = lambda a, v, mk, s: f'<div data-pic="{a}{T("，几月开始工作", ": when the job starts")}" data-sub="{s}"><h3>{a}</h3>{mini(v, mk)}</div>'  # noqa: E731
        s = T("各月开始工作的占比，2024 年 10 月到 2025 年 9 月递交的备案。", "Share of jobs starting in each month, filings from October 2024 to September 2025.")
        h = (f'<header class="gc"><h1>{name}</h1><p class="st">{T("公司雇 H-1B 员工前，要先向劳工部备案。这里数每月获批的备案。", "A company must file with the Labor Department before it employs an H-1B worker. These are the approved filings, month by month.")}</p>'
             f'<div class="cs2">{self.seg("fw", [("chg", T("换雇主", "Changing employers")), ("new", T("新签", "New hires"))])}{self.seg("fe", [("a", T("全部雇主", "All")), ("r", T("常规（要抽签）", "Lottery")), ("e", T("免抽签", "Exempt"))])}</div><p class="hint" id="hint"></p><div class="kp" id="kp"></div></header>'
             + self.middle("h1b")
             + f'<section class="hx k"><h2>{T("三种备案，开工月份很不一样", "Three kinds of filing, three start dates")}</h2><p>{T("常规新签要抽签，七成以上从 10 月开始工作。免抽签雇主和换雇主全年都有。", "Over seven in ten lottery hires start in October. Exempt hires and people changing employers start all year round.")}</p>'
             f'<div class="tr3">{box(T("常规新签", "New hires, lottery"), m[0], [10], s)}{box(T("免抽签新签", "New hires, exempt"), m[1], [7], s)}{box(T("换雇主", "Changing employers"), m[2], [2, 7], s)}</div><p class="ft2">{s}{T("一份备案不等于一个人，办了也不一定入职。", " One filing is not always one person, and not every filing ends in a job.")}</p></section>')
        qas = [(T("2026 年 H-1B 换雇主的人多吗？", "Are more H-1B workers changing employers in 2026?"),
                T(f"2026 年 1 到 8 月有 {c1:,} 份换雇主的备案，比上年同期{ch(c1, c0)}。同期新签 {w1:,} 份，{ch(w1, w0)}。备案增加不等于岗位增加，被裁后换公司的人也算在里面。",
                  f"There were {c1:,} filings for a change of employer from January to August 2026, {ch(c1, c0)} on a year earlier. New hires came to {w1:,}, {ch(w1, w0)}. More filings do not mean more jobs: people who move after a layoff are counted too.")),
               (T("哪些公司接收 H-1B 换雇主最多？", "Which companies take on the most H-1B workers from other employers?"),
                T(f"2026 年 1 到 8 月最多的五家是 {tops}。", f"From January to August 2026: {tops}.")),
               (T("哪些雇主不用抽签？", "Which employers are exempt from the lottery?"),
                T("大学、和大学有关联的非营利机构（比如附属医院）、非营利研究机构、政府研究机构。从这些地方换到普通公司，通常要重新参加抽签。备案里没有注明是否免抽签，页面按雇主名称、行业和开工月份判断，个别会分错。",
                  "Universities, nonprofits tied to them such as teaching hospitals, nonprofit research bodies and government research bodies. Moving from one of these to an ordinary company usually means entering the lottery. Filings do not say who is exempt; this page judges by the employer's name, industry and start dates, and a few will be wrong.")),
               (T("备案（LCA）和 H-1B 批准是一回事吗？", "Is a filing the same as an H-1B approval?"),
                T("不是。劳工部的备案叫 LCA，是第一步，通常 7 个工作日出结果。之后公司还要向移民局递交 I-129。一份备案可以包含几个人，也可能备案了没有递交，所以页面上的数字看趋势，不等于实际人数。",
                  "No. The filing, called an LCA, is the first step and usually takes seven working days. The company then sends form I-129 to USCIS. One filing can cover several people and some are never used, so read the numbers as a trend, not a head count.")),
               (T("数据多久更新？", "How often is this updated?"),
                T("劳工部每个季度公开一次，页面随后更新。现在的数据到 2026 年 8 月。只计 H-1B，不含 H-1B1 和 E-3，公司重组带来的批量转移已经剔除。",
                  "The Labor Department publishes once a quarter and the page follows. It now runs to August 2026. H-1B only, without H-1B1 or E-3; mass transfers from company reorganisations are taken out."))]
        desc = T(f"H-1B 换雇主和新签每月数量：2026 年 1 到 8 月换雇主 {c1:,} 份，比上年同期{ch(c1, c0)}。按职业、行业、地点、年薪看构成，区分抽签和免抽签，可搜 3,200 多家公司。",
                 f"H-1B transfers and new hires by month: {c1:,} transfers from January to August 2026, {ch(c1, c0)}. By job, industry, state and pay, with 3,200 companies.")
        self.write("h1b", name, T("H-1B 换雇主和新签每月趋势，公司排名（2026） | 珍兴资本", "H-1B transfers and new hires by month, with company ranking (2026) | ZX Capital"), desc, h,
                   dict(k="h1b", mo=mo, t=t, co=f"/data/h1b_co.{self.lang}.json?v={UPDATED}"), qas)

    def perm(self):
        T, D = self.T, load("perm.json")
        t, mo, r = D["t"]["dec"], D["mo"], D["r"]
        rg = lambda a, b: [i for i, m in enumerate(mo) if a <= m <= b]  # noqa: E731
        n = lambda a, b, e="a": sum(sum(t[e]["occ"][i]) for i in rg(a, b))  # noqa: E731
        den = lambda e, a, b: (lambda no: no / (no + n(a, b, e)) * 100)(sum(r[e]["den"][i] for i in rg(a, b)))  # noqa: E731
        y1, y0, w, w0 = n(2601, 2609), n(2501, 2509), r["a"]["wait"][-1], r["a"]["wait"][-13]
        S = set(rg(2601, 2609))
        best = sorted(((sum(v for q in c[2:4] for i, v in series(q).items() if i in S), c[0]) for c in load(f"perm_co.{self.lang}.json")), reverse=True)[:5]
        tops = T("、", ", ").join(f"{b}{T(' ', ' (')}{a:,}{T(' 份', ')')}" for a, b in best)
        tot, prev = sum(x[2] for x in RCV), sum(x[1] for x in RCV)
        big = lambda v: T(f"{v / 1e4:.1f}", f"{v / 1e3:.0f}")  # noqa: E731
        q1 = self.qb([(T(*l), [("a", a, big(a)), ("b", b, big(b))]) for l, a, b in RCV], 37000)
        dv = [(f"20{y}", den("p", y * 100 - 90, y * 100 + 9), den("o", y * 100 - 90, y * 100 + 9)) for y in (23, 24, 25, 26)]
        q2 = self.qb([(l, [("b", a, f"{a:.1f}"), ("v", b, f"{b:.1f}")]) for l, a, b in dv], max(max(x[1:]) for x in dv) * 1.14)
        q3 = self.qb([(T(f"{m}月", MON[m - 1]), [("v", v, T(f"{v / 1e4:.1f}", f"{v / 1e3:.1f}"))]) for m, v in PWD], 15600)
        unit = T("万份", "thousands")
        name = T("PERM 申请趋势", "PERM Trends")
        s1 = T(f"最近一年 {tot:,} 份，{'多' if tot > prev else '少'} {abs(tot / prev - 1) * 100:.0f}%。", f"{tot:,} in the last year, {'up' if tot > prev else 'down'} {abs(tot / prev - 1) * 100:.0f}%.")
        s2 = T("按财年，10 月到次年 9 月。", "By fiscal year, October to September.")
        s3 = T("递交 PERM 前，要先向劳工部申请核定工资。", "Before PERM, the Labor Department has to set the wage for the job.")
        key = lambda *L: '<div class="lg">' + "".join(f'<span>{f"<i class={c}></i>" if c else ""}{x}</span>' for c, x in L) + "</div>"  # noqa: E731
        box = lambda a, u, s, q, l, t="": f'<div data-pic="{t or a}{T("（" + u + "）", " (" + u + ")")}" data-sub="{s}"><h3>{a}<small>{u}</small></h3><p>{s}</p>{q}{l}</div>'  # noqa: E731
        h = (f'<header class="gc"><h1>{name}</h1><p class="st">{T("公司替员工办绿卡，多数要先过劳工部这一关。这里看每月批了多少、等了多久、是哪些公司。", "Most employer-sponsored green cards start with a Labor Department case called PERM. See how many are approved each month, how long they take and which companies file them.")}</p>'
             f'<div class="cs2">{self.seg("fw", [("dec", T("获批", "Approved")), ("rec", T("递交", "Filed"))])}{self.seg("fe", [("a", T("全部岗位", "All jobs")), ("p", T("专业岗位", "Professional")), ("o", T("其他岗位", "Other"))])}</div><p class="hint" id="hint"></p><div class="kp" id="kp"></div></header>'
             + self.middle("perm")
             + f'<section class="hx"><h2>{T("新递交在减少，排队在变短", "Fewer new cases, a shorter queue")}</h2><div class="tr3">'
             + box(T("每季新递交", "New cases per quarter"), unit, s1, q1, key(("ka", T("上年同期", "Year before")), ("kb", T("最近一年", "Last 12 months"))))
             + box(T("被拒的比例", "Share denied"), "%", s2, q2, key(("kb", T("专业岗位", "Professional jobs")), ("kv", T("其他岗位", "Other jobs"))))
             + box(T("前一步还在排队的", "Still waiting for a wage ruling"), unit, s3, q3, key(("", T("按申请月份，截至 2026 年 11 月 30 日", "By month requested, as of November 30, 2026"))), T("前的工资核定还在排队", "wage rulings still pending"))
             + "</div></section>")
        qas = [(T("PERM 现在要等多久？", "How long does PERM take now?"),
                T(f"2026 年 9 月获批的申请，一半等了不到 {w[1]} 天，八成在 {w[0]} 到 {w[2]} 天之间；上年 9 月的中间值是 {w0[1]} 天。劳工部公布的 {AVG[1]} 月平均数是 {AVG[0]} 天。这只算 PERM 本身，前面还有核定工资和招聘广告两步。",
                  f"Of cases approved in September 2026, half took under {w[1]} days and eight in ten took {w[0]} to {w[2]}; a year earlier the midpoint was {w0[1]}. The Labor Department's average for {AVG[2]} is {AVG[0]} days. That is PERM alone: the wage ruling and the recruitment ads come first.")),
               (T("哪些公司 PERM 获批最多？", "Which companies get the most PERM approvals?"),
                T(f"2026 年 1 到 9 月最多的五家是 {tops}。点公司名可以看职位、年薪、地点和国籍。", f"From January to September 2026: {tops}. Click a company for its jobs, pay, places and nationalities.")),
               (T("PERM 数量在增加还是减少？", "Is the number of PERM cases rising or falling?"),
                T(f"2026 年 1 到 9 月获批 {y1:,} 份，比上年同期{'多' if y1 > y0 else '少'} {abs(y1 / y0 - 1) * 100:.0f}%，主要是劳工部在消化积压。新递交反而少了：截至 2026 年 9 月的一年收到 {tot:,} 份，少 {abs(tot / prev - 1) * 100:.0f}%。",
                  f"Approvals came to {y1:,} from January to September 2026, {'up' if y1 > y0 else 'down'} {abs(y1 / y0 - 1) * 100:.0f}% on a year earlier, mostly because the department is working through its backlog. New cases fell: {tot:,} arrived in the year to September 2026, down {abs(tot / prev - 1) * 100:.0f}%.")),
               (T("PERM 获批以后还有哪些步骤？", "What comes after PERM?"),
                T("公司要在 180 天内向移民局递交 I-140。I-140 批准后，等优先日排到，再递交 I-485 或走领事馆。优先日就是劳工部收到 PERM 的那天，可以在绿卡排期页估算还要等多久。",
                  "The company has 180 days to file form I-140 with USCIS. Once that is approved and the priority date is reached, the worker files form I-485 or goes through a consulate. The priority date is the day the Labor Department received the PERM case; the green card dates page estimates the wait.")),
               (T("专业岗位和其他岗位怎么分？", "What counts as a professional job?"),
                T("按劳工部的规定，通常要求大学学历的职业算专业岗位，招聘广告的要求更多。其他岗位不要求大学学历，比如食品加工、餐饮、保洁和护理。",
                  "Under Labor Department rules, jobs that normally need a degree are professional and need more recruitment steps. The rest need no degree, such as food plants, restaurants, cleaning and care.")),
               (T("数据多久更新？", "How often is this updated?"),
                T("劳工部每个季度公开一次，页面随后更新。现在的审批数据到 2026 年 9 月。", "The Labor Department publishes once a quarter and the page follows. Decisions now run to September 2026."))]
        desc = T(f"美国职业绿卡 PERM 每月获批数量和等待天数：2026 年 9 月获批的一半等了不到 {w[1]} 天。按职业、行业、国籍、身份、年薪看构成，可搜 3,100 多家公司。",
                 f"PERM approvals and waiting times by month: half of the cases approved in September 2026 took under {w[1]} days. By job, nationality and pay, with 3,100 companies.")
        self.write("perm", name, T("PERM 每月获批趋势、等待天数和公司排名（2026） | 珍兴资本", "PERM approvals by month, waiting times and company ranking (2026) | ZX Capital"), desc, h,
                   dict(k="perm", mo=mo, t=D["t"], r={e: {"wait": r[e]["wait"]} for e in r}, q=QUEUE, avg=AVG, co=f"/data/perm_co.{self.lang}.json?v={UPDATED}"), qas)


def main():
    g.OUT = ROOT
    for lang in ("en", "zh"):
        P = Page(lang)
        P.h1b()
        P.perm()
    print("wrote /green-card/h1b.html, /green-card/perm.html and their Chinese versions")


if __name__ == "__main__":
    main()
