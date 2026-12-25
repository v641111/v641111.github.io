# -*- coding: utf-8 -*-
"""Compound interest, FIRE and cost of living under /calculator/. Called by gen_tools.py; shared pieces in calc_kit.py.
Each page's sums run in assets/zx/<compound|fire|living>.js; the few here are for the questions at the foot of the page."""
import math

import calc_kit

VIO, BLU, AMB = "#9b72e8", "#2b9fc4", "#c08f1c"


def _fv(p, m, r, n):
    b = p
    for _ in range(n * 12):
        b = b * (1 + r / 12) + m
    return b


def compound(lang):
    k = calc_kit.Kit(lang, "compound.html")
    T, zh = k.T, k.zh
    title = T("复利计算器", "Compound interest calculator")
    a, b = _fv(100000, 0, .07, 30), _fv(0, 2000, .07, 30)
    m1 = next(x for x in range(1, 99999) if _fv(0, x, .07, 20) >= 1e6)
    cy = "¥" if zh else "$"
    desc = T(f"本金、每月投入、年化收益、年限，知道三个就能算第四个。看清多少是自己投的，多少是复利赚的，扣掉通胀还剩多少。例：10 万按年化 7% 放 30 年，变成 {a / 1e4:.0f} 万。",
             f"Know any three of starting sum, monthly saving, return and years, and get the fourth. See what you put in, what compounding added and what is left after inflation. $100,000 at 7% for 30 years becomes ${a:,.0f}.")
    modes = "".join(f'<button type="button" data-v="{v}">{t}</button>' for v, t in (("fv", T("最后有多少", "How much I end with")), ("years", T("要几年", "How many years")),
                                                                                 ("pmt", T("每月要投多少", "How much a month")), ("rate", T("要多高收益", "What return"))))
    ctl = (k.knob(T("目标金额", "Target"), k.money("t", T("目标金额", "Target"), 1000000), "t", AMB) + k.knob(T("先投", "Starting sum"), k.money("p", T("先投", "Starting sum"), 100000), "p", BLU)
           + k.knob(T("每月再投", "Added each month"), k.money("m", T("每月再投", "Added each month"), 2000), "m", BLU)
           + k.knob(T("年化收益", "Return a year"), k.num("r", T("年化收益", "Return a year"), 7, "%", .5), "r", VIO, (0, 20, .5))
           + k.knob(T("放多久", "For how long"), k.num("n", T("年限", "Years"), 30, T("年", "years")), "n", VIO, (1, 60, 1)))
    f = k.sel("f", T("复利频率", "Compounding"), [("12", T("每月", "monthly")), ("4", T("每季", "quarterly")), ("1", T("每年", "yearly")), ("365", T("每天", "daily"))])
    g, inf = k.num("g", T("每月投入每年提高", "Yearly raise in additions"), 0, "%"), k.num("inf", T("通胀", "Inflation"), 2.5, "%", .5)
    say = T(f"每月投的钱每年多 {g}，{f} 计一次利息，通胀按每年 {inf} 算，金额用 {k.cur()}。", f"Monthly additions rise {g} a year, interest is added {f}, inflation runs at {inf} a year, amounts in {k.cur()}.")
    body = (k.head(T("复利计算器", "Compound interest"), T("看清多少是你投的，多少是复利赚的。", "See what you put in, and what compounding added."))
            + f'<div class="md"><div class="sg" id="mode_s" role="group" aria-label="{T("要算什么", "Solve for")}">{modes}</div>'
            f'<select id="mode" hidden aria-hidden="true">' + "".join(f'<option value="{v}"></option>' for v in ("fv", "years", "pmt", "rate")) + "</select></div>"
            f'<div class="wk"><div class="kbs">{ctl}<p class="say sm">{say}</p></div><div class="out"><div class="res"><div><p class="lb" id="lb"></p><p class="big n" id="big"></p></div><p class="gain" id="gain" aria-live="polite"></p><span id="b_main"></span></div>'
            f'<div class="cv">{k.chart("ch", T("每年的投入和收益", "Money put in and growth, year by year"))}</div></div></div><div class="stx" id="stx"></div>'
            + k.sec("dbl", f'<div class="cv">{k.chart("dbl", T("本金翻倍", "The first sum doubling"))}</div>')
            + k.sec("late", f'<div class="cv">{k.chart("late", T("晚几年开始", "Starting later"))}</div>', "light")
            + k.sec("grid", f'<div class="gw"><table class="gr" id="grid"></table></div><details class="yt"><summary>{T("看每一年的明细", "Every year in a table")}</summary><div class="gw"><table class="tb" id="yt"></table></div></details>'))
    if zh:
        qas = [("10 万元按年化 7% 放 30 年，变成多少？", f"按月复利是 {a / 1e4:.1f} 万元。如果不放本金，改成每月投 2000 元，30 年一共投 72 万元，最后有 {b / 1e4:.0f} 万元。"),
               ("20 年攒到 100 万，每月要投多少？", f"从零开始、年化 7%，每月投 {m1:,} 元左右。选上面的“每月要投多少”，可以换成你的目标和年限。"),
               ("72 法则是什么？", f"用 72 除以年收益率，大约就是翻一倍要几年。年化 7% 约 {72 / 7:.1f} 年，精确算（按年复利）是 {math.log(2) / math.log(1.07):.1f} 年。"),
               ("复利频率影响大吗？", f"不大。同样是 7%，按年复利一年赚 7.00%，按月是 {((1 + .07 / 12) ** 12 - 1) * 100:.2f}%，按天是 {((1 + .07 / 365) ** 365 - 1) * 100:.2f}%。收益率和年限的影响大得多。"),
               ("扣掉通胀后是怎么算的？", "把将来的金额除以（1＋通胀率）的年数次方，得到的是它在今天能买多少东西。"),
               ("有什么没算进去？", "没有算税、手续费和收益的起伏。真实市场每年涨跌不一，想看历史上的真实波动，用投资组合回测。")]
    else:
        qas = [("What does $100,000 grow to at 7% over 30 years?", f"${a:,.0f}, compounded monthly. Putting in $2,000 a month instead, with nothing to start, adds up to $720,000 paid in and ${b:,.0f} at the end."),
               ("How much a month to reach $1 million in 20 years?", f"About ${m1:,} a month from zero at 7% a year. Pick “How much a month” above to use your own target."),
               ("What is the rule of 72?", f"72 divided by the yearly return is roughly how many years money takes to double: {72 / 7:.1f} years at 7%. The exact figure with yearly compounding is {math.log(2) / math.log(1.07):.1f}."),
               ("Does compounding frequency matter?", f"Not much. At 7%, a year earns 7.00% compounded yearly, {((1 + .07 / 12) ** 12 - 1) * 100:.2f}% monthly and {((1 + .07 / 365) ** 365 - 1) * 100:.2f}% daily. Return and time matter far more."),
               ("How is inflation taken off?", "The future amount is divided by (1 + inflation) to the power of the years, which gives what it would buy today."),
               ("What is left out?", "Tax, fees and the ups and downs of real returns. The portfolio backtest shows what real history looked like.")]
    return k.write("compound", T("复利计算器：最后有多少、要几年、每月投多少、要多高收益", "Compound interest calculator: final value, years, monthly saving or return"), title, desc, body, {}, qas, "cmp")


def _real(R):
    """Monthly real returns of US stocks and bonds from the months all three series have."""
    at = {x: int(R[x][0][:4]) * 12 + int(R[x][0][5:]) - 1 for x in ("spx", "bond", "cpi")}
    lo, hi = max(at.values()), min(at[x] + len(R[x][1]) for x in at)
    return lo, hi - 1


def fire(lang, R):
    k = calc_kit.Kit(lang, "fire.html")
    T, zh = k.T, k.zh
    lo, hi = _real(R)
    mon = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    lab = lambda i: T(f"{i // 12} 年 {i % 12 + 1} 月", f"{mon[i % 12]} {i // 12}")  # noqa: E731

    def years(save):
        a, n = 0.0, 0
        while a < (1 - save) / .04:
            a, n = a * 1.05 + save, n + 1
        return n
    y = {s: years(s / 100) for s in (20, 30, 50, 70)}
    desc = T(f"几岁可以不上班：按你的收入、开支和存款算出 FIRE 需要多少钱、几岁攒够，再用 {lo // 12} 年以来美股美债的真实收益重演 1000 次退休，看钱会不会花光。",
             f"Work out how much you need to stop working and when you get there, then replay 1,000 retirements on real US stock and bond returns since {lo // 12} to see whether the money lasts.")
    m = lambda i, label, v: k.money(i, label, v)  # noqa: E731
    names = dict(a=T("已经攒了", "Saved so far"), inc=T("一年税后收入", "Take-home pay a year"), exp=T("现在一年花", "Spending a year now"), rexp=T("退休后一年花", "Spending a year in retirement"))
    ctl = "".join(k.knob(names[i], m(i, names[i], v), i, c) for i, v, c in (("a", 200000, BLU), ("inc", 200000, BLU), ("exp", 100000, VIO), ("rexp", 100000, VIO)))
    n = lambda i, label, v, u="", s=1: k.num(i, label, v, u, s)  # noqa: E731
    age, end = n("age", T("现在年龄", "Age now"), 30, T("岁", "")), n("end", T("准备到几岁", "Plan to age"), 90, T("岁", ""))
    ig, r = n("ig", T("收入每年涨", "Pay rise a year"), 1, "%", .5), n("r", T("攒钱时年化", "Return while saving"), 5, "%", .5)
    st, wr = n("st", T("退休后股票比例", "Stocks in retirement"), 60, "%", 5), n("wr", T("提取率", "Withdrawal rate"), 4, "%", .5)
    say = (f'我今年 {age}，收入每年涨 {ig}，攒的钱每年赚 {r}。退休后 {st} 放股票、其余放债券，第一年取出 {wr}，要够用到 {end}。金额用 {k.cur()}，涨幅和收益都是扣掉通胀后的。' if zh else
           f'I am {age}, my pay rises {ig} a year and savings earn {r} a year. In retirement {st} stays in stocks, the rest in bonds; I take out {wr} in the first year and it has to last to age {end}. Amounts in {k.cur()}; raises and returns are after inflation.')
    body = (k.head(T("FIRE 计算器", "FIRE calculator"), T("几岁可以不上班，攒的钱够不够花到老。", "When you can stop working, and whether the money lasts."))
            + f'<div class="wk"><div class="kbs">{ctl}<p class="say sm">{say}</p></div><div class="out"><div class="res"><div><p class="lb" id="lb"></p><p class="big n" id="big"></p></div><p class="gain" id="gain" aria-live="polite"></p><span id="b_main"></span></div>'
            f'<div class="cv">{k.chart("ch", T("攒钱和退休后的资产", "Money while saving and in retirement"))}</div></div></div><div class="stx" id="stx"></div>'
            + k.sec("lives", f'<div class="cv">{k.chart("lives", T("1000 次退休的结局", "How 1,000 retirements ended"))}</div>', "light")
            + k.sec("wr", '<div class="wr" id="wrt"></div>') + k.sec("sr", f'<div class="cv">{k.chart("srt", T("储蓄率和要工作的年数", "Savings rate and years of work"))}</div>'))
    span = T(f"{lab(lo)}到 {lab(hi)}", f"{lab(lo)} to {lab(hi)}")
    if zh:
        qas = [("FIRE 需要多少钱？", "退休后一年的开支除以提取率。按 4% 取，就是年开支的 25 倍：一年花 10 万要 250 万，一年花 20 万要 500 万。"),
               ("4% 法则靠谱吗？", "它来自 1998 年的 Trinity 研究：美股美债组合第一年取 4%，以后按通胀调整，美国历史上大多数 30 年都没取完。提前退休往往要撑 40、50 年，取 3% 到 3.5% 更稳。"),
               ("存下多少收入，多少年能退休？", f"从零开始、每年扣通胀后赚 5%、按 4% 取：存 20% 要 {y[20]} 年，存 30% 要 {y[30]} 年，存 50% 要 {y[50]} 年，存 70% 要 {y[70]} 年。"),
               ("1000 次退休是怎么算的？", f"用 {span}标普500 和美国债券基金的真实月度收益，扣掉美国 CPI。每次退休的每一年，都从历史里随机抽一段连续的 12 个月，按你的股债比例算。同样的输入，结果每次都一样。"),
               ("成功率会不会偏高？", f"可能会。数据从 {lo // 12} 年开始，这段时间美股比更长期的平均要好。提取率最好留点余量。"),
               ("Coast FIRE 是什么？", "现在有了这笔钱，以后一分不存，只靠收益增长，到 65 岁也能达到 FIRE 目标。"),
               ("有什么没算进去？", "税、社保和养老金、大额医疗、房贷。它们可能让目标变高，也可能变低。")]
    else:
        qas = [("How much do I need for FIRE?", "A year's spending in retirement divided by the withdrawal rate. At 4% that is 25 times spending: $1 million for $40,000 a year."),
               ("Is the 4% rule safe?", "It comes from the 1998 Trinity study: a US stock and bond mix paying out 4% in the first year, then rising with inflation, lasted through most 30-year spells. An early retirement may need 40 or 50 years, so 3% to 3.5% is safer."),
               ("How many years at my savings rate?", f"From zero, at 5% a year after inflation and a 4% withdrawal: {y[20]} years if you save 20%, {y[30]} at 30%, {y[50]} at 50% and {y[70]} at 70%."),
               ("How are the 1,000 retirements run?", f"On real monthly returns of the S&P 500 and a US bond fund from {span}, less US CPI. Each year of each retirement is a random run of 12 consecutive months from that history, mixed at your stock share. The same inputs always give the same result."),
               ("Could the success rate be too high?", f"It could. The data starts in {lo // 12}, a period when US stocks did better than their longer average, so leave a margin."),
               ("What is Coast FIRE?", "Enough today that you could stop saving and still reach the FIRE number by 65 on growth alone."),
               ("What is left out?", "Tax, pensions and social security, large medical bills and mortgages, which can move the target either way.")]
    return k.write("fire", T("FIRE 计算器：几岁能退休、要攒多少钱、会不会花光", "FIRE calculator: when you can retire, how much you need, whether it lasts"), T("FIRE 计算器", "FIRE calculator"), desc, body,
                   dict(r={x: R[x] for x in ("spx", "bond", "cpi")}), qas, "fir")


# where each place sits on the map of tiles: region, column, row
TILES = {
    "am": "CAN21 USA22 MEX13 CRI14 PAN24 PER15 COL25 BRA35 CHL16 ARG26",
    "eu": "ISL11 NOR31 SWE41 FIN51 IRL12 GBR22 DNK32 EST52 RUS62 NLD23 DEU33 POL43 CZE53 BEL24 LUX34 AUT44 HUN54 ROU64 FRA25 CHE35 SVN45 HRV55 BGR65 PRT16 ESP26 ITA36 MLT46 GRC56 CYP66",
    "me": "TUR21 ISR22 KWT32 MAR13 EGY23 SAU33 QAT24 ARE34 NGA15 KEN25 ZAF26",
    "as": "KAZ11 MNG31 KOR41 JPN51 PAK12 CHN32 IND13 BGD23 MAC33 HKG43 LKA14 THA24 KHM34 VNM44 PHL54 MYS25 SGP35 IDN45 AUS46 NZL56"}
COLS = dict(am=3, eu=6, me=3)
COLS["as"] = 5
SHORT = {"zh": {"CHN": "中国内地", "HKG": "香港", "MAC": "澳门", "IDN": "印尼", "SAU": "沙特", "CRI": "哥斯达黎加", "KAZ": "哈萨克", "SVN": "斯洛文尼亚", "BGD": "孟加拉"},
         "en": {"HKG": "Hong Kong", "MAC": "Macao", "USA": "US", "GBR": "UK", "ARE": "UAE", "SAU": "Saudi", "ZAF": "S. Africa", "KOR": "S. Korea", "NZL": "NZ", "LUX": "Lux.", "CHE": "Swiss", "BGD": "B’desh", "KAZ": "Kazakh.", "IDN": "Indon.", "PHL": "Philipp.",
                "NLD": "Neth.", "AUS": "Austral.", "CRI": "C. Rica", "SVN": "Slovenia"}}


def living(lang, countries, quick):
    k = calc_kit.Kit(lang, "cost-of-living.html")
    T, zh = k.T, k.zh
    by = {c["iso"]: c for c in countries}
    nm = lambda i: by[i]["zh" if zh else "en"]  # noqa: E731
    a, b, amt = ("CHN", "USA", 10000) if zh else ("USA", "GBR", 5000)
    yr, n = max(c["year"] for c in countries), len(countries)
    ratio = lambda x, y: by[y]["level"] / by[x]["level"]  # noqa: E731
    need = lambda v, x, y: v / by[x]["ppp"] * by[y]["ppp"]  # noqa: E731
    top = sorted(countries, key=lambda c: -c["level"])
    lst = lambda L: T("、", ", ").join(nm(c["iso"]) for c in L)  # noqa: E731
    desc = T(f"同样的生活搬到另一个国家要花多少钱。世界银行 {yr} 年数据，{n} 个国家和地区：在{nm(a)}每月花 1 万元的日子，到美国要 {need(10000, a, b):,.0f} 美元，到日本要 {need(10000, a, 'JPN') / 1e4:.1f} 万日元。",
             f"What the same life costs in another country, from World Bank {yr} data for {n} places. Living in the UK the way $5,000 a month buys in the US takes about £{need(5000, a, b):,.0f}.")
    pos = {}
    for reg, s in TILES.items():
        for t in s.split():
            pos[t[:3]] = (reg, int(t[3]), int(t[4]))
    sh = SHORT[lang]
    data = dict(c=[dict(i=c["iso"], n=nm(c["iso"]), s=sh.get(c["iso"], nm(c["iso"])), u=c["cur"], y=c["sym"], p=c["ppp"], f=c["fx"], l=c["level"], g=c["gdp"], t=pos.get(c["iso"])) for c in countries],
                q=[q for q in quick if q in by], cols=COLS, a=a, b=b)
    names = sorted(countries, key=lambda c: c["zh"].encode("gb18030", "replace") if zh else c["en"])
    opts = lambda d: "".join(f'<option value="{c["iso"]}"{" selected" if c["iso"] == d else ""}>{nm(c["iso"])}</option>' for c in names)  # noqa: E731
    sel = lambda i, lb, d: f'<select id="{i}" aria-label="{lb}">{opts(d)}</select>'  # noqa: E731
    money = f'<span class="mo"><i id="sa"></i><input id="amt" data-m="1" aria-label="{T("每月花费", "Monthly spending")}" inputmode="numeric" autocomplete="off" value="{amt:,}"></span>'
    say = T(f"在 {sel('ca', '现在住在', a)} 每月花 {money}，<br>同样的日子搬到 {sel('cb', '搬到', b)} 要花", f"Living in {sel('ca', 'Where you live', a)} on {money} a month,<br>the same life in {sel('cb', 'Where to', b)} costs")
    regs = "".join(f'<div class="rgn" id="g_{r}" style="--n:{COLS[r]}"><h3>{t}</h3><div class="tl"></div></div>' for r, t in
                   (("am", T("美洲", "Americas")), ("eu", T("欧洲", "Europe")), ("me", T("中东和非洲", "Middle East, Africa")), ("as", T("亚太", "Asia-Pacific"))))
    body = (k.head(T("生活成本比较", "Cost of living"), T("同样的日子，换个地方过要花多少钱。", "What the same life costs somewhere else."))
            + f'<div class="hero"><div class="l"><p class="say">{say}</p><p class="big n" id="big"></p><p class="gain" id="gain" aria-live="polite"></p>'
            f'<button type="button" class="swap" id="swap"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4.5 13V3M2 5.5 4.5 3 7 5.5M11.5 3v10M9 10.5l2.5 2.5 2.5-2.5"/></svg>{T("两边互换", "Swap the two")}</button></div>'
            f'<div class="cv">{k.chart("sq", T("要花的钱和按汇率能换到的钱", "What it costs and what the exchange rate gives"))}</div></div>'
            + k.sec("map", f'<div class="wmap" id="wmap">{regs}</div><div class="key" id="key"></div>')
            + k.sec("rk", f'<div class="sg" id="rk_s" role="group"><button type="button" data-v="q" class="on">{T("常去的地方", "Common choices")}</button><button type="button" data-v="all">{T(f"全部 {n} 个", f"All {n}")}</button></div><div class="rk" id="rk"></div>', "light")
            + k.sec("gdp", f'<div class="cv">{k.chart("gdp", T("人均收入和物价", "Income per head and prices"))}</div>'))
    if zh:
        qas = [("在中国每月花 1 万元，到美国要多少？", f"大约 {need(10000, 'CHN', 'USA'):,.0f} 美元。按汇率 1 万元只能换到 {10000 / by['CHN']['fx']:,.0f} 美元，美国的物价是中国内地的 {ratio('CHN', 'USA'):.2f} 倍。"),
               ("香港的生活成本比内地高多少？", f"按居民日常消费算，香港的物价是内地平均的 {ratio('CHN', 'HKG'):.2f} 倍。内地每月花 1 万元的日子，到香港大约要 {need(10000, 'CHN', 'HKG'):,.0f} 港元。"),
               ("哪里物价最高，哪里最低？", f"这 {n} 个地方里，最贵的是{lst(top[:3])}，最便宜的是{lst(top[-3:][::-1])}。"),
               ("这些数字怎么来的？", f"来自世界银行国际比较项目 {yr} 年的居民消费购买力平价，和当年的平均汇率。比的是一整篮子日常消费：食品、交通、服务和住房租金。"),
               ("能代表北京、上海、纽约这样的大城市吗？", "不能直接代表。这是全国平均，大城市通常更贵，房租差得最多。"),
               ("可以用来换算工资吗？", "可以。把每月花费换成月薪，得到的就是在另一个地方维持同样生活水平需要的工资。")]
    else:
        qas = [("How does the UK compare with the US?", f"Everyday prices in the UK are {ratio('USA', 'GBR'):.2f} times those in the US. A life that costs $5,000 a month in the US takes about £{need(5000, 'USA', 'GBR'):,.0f}."),
               ("How far does a US dollar go in China?", f"Prices in mainland China are {ratio('USA', 'CHN') * 100:.0f}% of the US level. What $1,000 buys in the US costs about ¥{need(1000, 'USA', 'CHN'):,.0f}, or ${need(1000, 'USA', 'CHN') / by['CHN']['fx']:,.0f} at the exchange rate."),
               ("Where are prices highest and lowest?", f"Of these {n} places, the dearest are {lst(top[:3])}; the cheapest are {lst(top[-3:][::-1])}."),
               ("Where do the numbers come from?", f"World Bank International Comparison Program, {yr}: purchasing-power parity for household spending, and that year's average exchange rate. It covers a whole basket: food, transport, services and rent."),
               ("Do they describe big cities?", "Not directly. These are national averages; Shanghai, New York or London usually cost more, rent above all."),
               ("Can I convert a salary this way?", "Yes. Enter a monthly salary and you get the pay that keeps the same standard of living there.")]
    return k.write("living", T(f"生活成本比较：同样的生活在 {n} 个国家和地区要花多少", f"Cost of living: what the same life costs in {n} countries"), T("生活成本比较", "Cost of living comparison"), desc, body, data, qas, "liv",
                   extra=(("/calculator/fire-cities/", "FIRE 城市榜", "FIRE city ranking"), ("/realestate/metros/", "美国城市房价排行", "US metro home prices")))
