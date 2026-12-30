# -*- coding: utf-8 -*-
"""The eight US stock screens: conditions, order, map and wording, in both languages (used by gen_us_screens.py).

A condition is ((zh, en), test, (zh, en) of its figure, figure). The figure explains a change in the list: "ROE 19.8% → 20.3%".
Adding a screen = one more entry in RULES; the pages, the tabs and the menu order follow this list (the menu itself is in assets/zx/zx.js).
"""


def f(v, nd=1, unit="", sign=False):
    return "—" if v is None else f"{v:{'+' if sign else ''}.{nd}f}{unit}".replace("-", "−")


def ge(k, v):
    return lambda x: x[k] is not None and x[k] >= v


def le(k, v):
    return lambda x: x[k] is not None and x[k] <= v


def fig(k, unit="%", nd=1):
    return lambda x, n: f(x[k], nd + n, unit)


def both(*t):
    return lambda x: all(q(x) for q in t)


def peg(x):
    return x["fpe"] / x["ng3"] if x["fpe"] and (x["ng3"] or 0) > 0 else None


def r40(x):
    return x["rg"] + x["fm"] if x["rg"] is not None and x["fm"] is not None else None


NOFIN = (("非金融、地产、公用事业", "Not a financial, property or utility company"), lambda x: x["sec"] not in ("Financials", "Real Estate", "Utilities"), ("行业", "sector"), lambda x, n: x["sec"])
PROFIT = (("最近四个季度合计盈利", "Profitable over the last four quarters"), ge("nm", 1e-9), ("净利率", "net margin"), fig("nm"))
CHEAPER = (("预期市盈率不高于现在的市盈率", "Forward P/E no higher than today's P/E"), lambda x: x["pe"] is not None and x["fpe"] is not None and x["fpe"] <= x["pe"], ("预期市盈率", "forward P/E"), fig("fpe", ""))

# id, short and full names, conditions, order (key; lowest first), how many at most, columns (the first is drawn as a bar), map, fund, how, careful
RULES = [
    dict(id="buyback", n=("回购大户", "Buybacks"), full=("回购大户", "Buyback leaders"),
         steps=[(("一年里股本减少 ≥ 3%", "Share count down 3% or more in a year"), le("sh1", -3), ("一年股本变化", "share count, 1 year"), fig("sh1")),
                (("三年里股本减少 ≥ 6%", "Share count down 6% or more in three years"), le("sh3", -6), ("三年股本变化", "share count, 3 years"), fig("sh3")),
                PROFIT,
                (("收入还在增长", "Revenue still growing"), ge("rg", 1e-9), ("收入增速", "revenue growth"), fig("rg")),
                (("回购花的钱不超过自己赚的", "Buybacks no larger than what it earned"), le("bo", 100), ("回购占所赚现金", "buybacks to cash earned"), fig("bo", "%", 0))],
         key=lambda x: x["sh1"], by=("一年股本减少最多", "Largest cut in share count"), val=lambda x: f(x["sh1"], 1, "%"),
         cols=["cut", "sh3", "by", "bo", "rg", "pe", "r1y"],
         map=dict(x=lambda x: x["sh1"], y=lambda x: x["by"], xd=[-15, 9], yd=[0, 14], xl=("一年股本变化（越靠左减得越多）", "Share count, 1 year (further left = more retired)"), yl=("一年回购占市值", "Buybacks as a share of market value"), xu="%", yu="%",
                  zone=[[-99, 0], [-3, 0], [-3, None], [-99, None]], th=[["x", -3, "−3%"]]),
         etf="PKW",
         how=("公司拿现金买回自己的股票再注销，总股本变少，剩下每一股分到的利润就变多。美国大公司很多把回购当成主要的回报方式，花的钱常常比分红还多。这里看的是稀释后总股本真的少了多少，不看公告说要回购多少：有些公司年年回购，但发给员工的新股更多，股本并没有减少。",
              "A company that buys back and retires its own shares leaves each remaining share with a larger part of the profit. Many large US companies return more this way than through dividends. This screen looks at how far the diluted share count really fell, not at what was announced: some companies buy back every year and still issue more to staff."),
         warn=("回购本身不保证股价上涨。股价很高时回购，花的是冤枉钱。最后一个条件排除了靠借钱回购的公司；金融公司没有可比的自由现金流，用净利润代替。分拆业务也会让股本变化，少数公司要自己核对。",
               "Buybacks do not guarantee a rising price, and buying at a high price wastes money. The last condition removes companies that borrow to buy back; for financial companies net income stands in for free cash flow. Spin-offs can also change the share count, so check the odd case.")),
    dict(id="cash-flow", n=("现金牛", "Cash cows"), full=("高自由现金流", "Free cash flow yield"),
         steps=[NOFIN, PROFIT,
                (("自由现金流为正", "Free cash flow above zero"), ge("fm", 1e-9), ("自由现金流占收入", "free cash flow margin"), fig("fm")),
                (("收入没有下滑", "Revenue not shrinking"), ge("rg", 0), ("收入增速", "revenue growth"), fig("rg")),
                (("自由现金流不超过净利润的 3 倍", "Free cash flow at most three times net income"), le("fn", 3), ("自由现金流是净利润的", "free cash flow to net income"), lambda x, n: f(x["fn"], n, "x")),
                (("能算出企业价值", "Debt and cash known"), ge("fy", -1e9), ("自由现金流收益率", "free cash flow yield"), fig("fy"))],
         key=lambda x: -x["fy"], top=30, rank=("按自由现金流收益率从高到低，取前 30", "Highest free cash flow yield, first 30"),
         by=("自由现金流收益率最高", "Highest free cash flow yield"), val=lambda x: f(x["fy"], 1, "%"),
         cols=["fy", "fm", "rg", "pe", "by", "mc", "r1y"],
         map=dict(x=lambda x: x["fy"], y=lambda x: x["rg"], xd=[-4, 20], yd=[-20, 60], xl=("自由现金流收益率", "Free cash flow yield"), yl=("收入增速", "Revenue growth"), xu="%", yu="%", zone="cut", th=[["y", 0, ("收入不下滑", "No decline")]]),
         etf="COWZ",
         how=("自由现金流是经营收进来的现金减去买设备、盖厂房的钱，是公司真正能自由支配的部分，可以拿去分红、回购或还债。用它除以企业价值（市值加有息负债、减现金），相当于把整家公司买下来，一年能收回百分之几。",
              "Free cash flow is the cash from operations minus spending on plant and equipment: what is left for dividends, buybacks or paying down debt. Divided by enterprise value (market value plus debt minus cash), it shows what share of the price of the whole company comes back in a year."),
         warn=("收益率高，有时是因为市场认为现金流会变少，能源、存储芯片、汽车这类周期行业在景气高点看起来最便宜。自由现金流没有扣掉发给员工的股票，软件公司的数字会偏好看。替客户保管资金的公司现金流会虚高，已经用第五个条件排除。",
               "A high yield can mean the market expects the cash to shrink; energy, memory chips and cars look cheapest at the top of their cycle. Free cash flow does not subtract stock paid to staff, which flatters software companies. Companies that hold customers' money show inflated cash flow and are removed by the fifth condition.")),
    dict(id="quality", n=("高质量", "Quality"), full=("高质量公司", "Quality companies"),
         steps=[(("ROE ≥ 20%", "Return on equity 20% or more"), ge("roe", 20), ("ROE", "return on equity"), fig("roe")),
                (("净利率 ≥ 15%", "Net margin 15% or more"), ge("nm", 15), ("净利率", "net margin"), fig("nm")),
                (("最近 12 个季度都盈利", "Profitable in each of the last 12 quarters"), ge("win", 12), ("盈利的季度", "profitable quarters"), lambda x, n: "—" if x["win"] is None else f'{x["win"]}/12'),
                (("负债不超过净资产", "Debt no larger than equity"), le("de", 100), ("负债除以净资产", "debt to equity"), fig("de", "%", 0)),
                (("三年收入年均增长 ≥ 5%", "Revenue up 5% a year or more over three years"), ge("rg3", 5), ("三年收入年均增速", "revenue growth, 3 years"), fig("rg3"))],
         key=lambda x: -x["nm"], by=("净利率最高", "Highest net margin"), val=lambda x: f(x["nm"], 1, "%"),
         cols=["nm", "roe", "de", "rg3", "pe", "mc", "r1y"],
         map=dict(x=lambda x: x["roe"], y=lambda x: x["nm"], xd=[3, 200], yd=[-10, 60], xlog=1, xl=("ROE", "Return on equity"), yl=("净利率", "Net margin"), xu="%", yu="%",
                  zone=[[20, 15], [None, 15], [None, None], [20, None]], th=[["x", 20, "ROE 20%"], ["y", 15, ("净利率 15%", "Net margin 15%")]]),
         etf="QUAL",
         how=("赚钱多、赚得稳、少借钱，还在长大。ROE 是每 100 元股东的钱一年赚多少，净利率是每卖 100 元能留下多少利润。两项都高，一般说明产品有定价权。负债的条件用来排除靠借钱把 ROE 撑高的公司。",
              "High and steady profits, little debt, still growing. Return on equity is what each $100 of shareholders' money earns in a year; net margin is what is left of each $100 of sales. When both are high the company can usually set its prices. The debt condition removes companies whose return on equity comes from borrowing."),
         warn=("这里不看价格贵不贵，好公司买贵了一样会亏。芯片公司在景气年份的利润率和 ROE 都偏高，周期转弱时会掉出名单。有些公司因为多年回购，净资产很小甚至为负，ROE 算不出来，也不在名单里。",
               "Price plays no part here, and a good company bought too dear can still lose money. Chip makers look their best in boom years and drop out when the cycle turns. After years of buybacks some companies have little or negative equity, so return on equity cannot be measured and they are missing.")),
    dict(id="garp", n=("合理价成长", "GARP"), full=("合理价格的成长股", "Growth at a reasonable price"),
         steps=[(("三年收入年均增长 ≥ 8%", "Revenue up 8% a year or more over three years"), ge("rg3", 8), ("三年收入年均增速", "revenue growth, 3 years"), fig("rg3")),
                (("三年利润年均增长 12%–60%", "Profit up 12% to 60% a year over three years"), both(ge("ng3", 12), le("ng3", 60)), ("三年利润年均增速", "profit growth, 3 years"), fig("ng3")),
                (("最近一年利润还在增长", "Profit still growing in the last year"), ge("ng", 1e-9), ("一年利润增速", "profit growth, 1 year"), fig("ng")),
                (("预期市盈率 ≤ 30", "Forward P/E of 30 or less"), le("fpe", 30), ("预期市盈率", "forward P/E"), fig("fpe", "")),
                CHEAPER,
                (("PEG ≤ 1", "PEG of 1 or less"), lambda x: peg(x) is not None and peg(x) <= 1, ("PEG", "PEG"), lambda x, n: f(peg(x), 1 + n))],
         key=lambda x: peg(x), by=("PEG 最低", "Lowest PEG"), val=lambda x: f(peg(x), 2),
         cols=["peg", "fpe", "ng3", "ng", "rg3", "pe", "r1y"],
         map=dict(x=lambda x: x["ng3"], y=lambda x: x["fpe"], xd=[-10, 70], yd=[0, 60], xl=("三年利润年均增速", "Profit growth a year, over three years"), yl=("预期市盈率", "Forward P/E"), xu="%", yu="",
                  zone=[[12, 0], [60, 0], [60, 30], [30, 30], [12, 12]], th=[["x", 12, "12%"], ["x", 60, "60%"], ["l", ("PEG = 1", "PEG = 1"), 0, 0, 60, 60]]),
         etf="SPGP",
         how=("PEG 是市盈率除以利润增速，彼得·林奇用它比较成长股贵不贵，小于 1 表示价格没有跟上成长。这里的市盈率用分析师对未来一年的预期，增速用过去三年真实的年均增长，再要求收入同时在长，避免只靠裁员或一次性收益撑起来的利润。",
              "PEG is the P/E divided by profit growth. Peter Lynch used it to compare growth stocks; below 1 the price has not caught up with the growth. The P/E here uses analysts' estimates for the next year and the growth is what really happened over three years. Revenue has to grow too, so profits lifted only by cuts or one-off gains do not count."),
         warn=("过去三年的增速不等于以后的增速。三年前刚好是低谷的公司，增速会被算高，所以超过 60% 的已经排除。预期利润是分析师的估计，经常要下调。",
               "Three years of growth say little about the next three. A company that was in a slump three years ago shows too high a figure, which is why anything above 60% is left out. Expected profits are estimates and are often cut.")),
    dict(id="rule-of-40", n=("40 法则", "Rule of 40"), full=("软件股 40 法则", "Rule of 40 for software"),
         steps=[(("软件公司", "Software company"), ge("soft", 1), ("行业", "industry"), lambda x, n: str(x["soft"])),
                (("收入在增长", "Revenue growing"), ge("rg", 1e-9), ("收入增速", "revenue growth"), fig("rg")),
                (("自由现金流为正", "Free cash flow above zero"), ge("fm", 1e-9), ("自由现金流占收入", "free cash flow margin"), fig("fm")),
                (("收入增速 + 自由现金流率 ≥ 40%", "Revenue growth + free cash flow margin of 40% or more"), lambda x: r40(x) is not None and r40(x) >= 40, ("两项相加", "the two together"), lambda x, n: f(r40(x), n, "%"))],
         key=lambda x: -r40(x), by=("两项相加最高", "Highest total"), val=lambda x: f(r40(x), 0, "%"),
         cols=["r40", "rg", "fm", "nm", "fpe", "mc", "r1y"],
         map=dict(x=lambda x: x["rg"], y=lambda x: x["fm"], xd=[-10, 90], yd=[-10, 65], xl=("收入增速", "Revenue growth"), yl=("自由现金流占收入", "Free cash flow margin"), xu="%", yu="%", pool=lambda x: x["soft"],
                  zone=[[0, 40], [40, 0], [None, 0], [None, None], [0, None]], th=[["l", ("相加 = 40%", "Total = 40%"), -10, 50, 50, -10]]),
         etf=None,
         how=("软件公司可以选择少赚钱、快扩张，也可以选择慢一点、多赚钱，只看增速或只看利润都不公平。40 法则把两项加起来：收入增速加上自由现金流占收入的比例，达到 40% 就算健康。风险投资和分析师常用这个标准。",
              "A software company can grow fast and earn little, or slow down and earn more, so neither growth nor profit alone is fair. The rule of 40 adds the two: revenue growth plus free cash flow as a share of revenue. A total of 40% counts as healthy. Venture investors and analysts use it widely."),
         warn=("这个标准只说明生意好不好，不说明股价便不便宜，名单里不少公司的市盈率很高。靠收购长大的公司，增速会偏高。自由现金流没有扣掉发给员工的股票，这在软件公司是一笔大开支。",
               "It says whether the business is healthy, not whether the shares are cheap; several here trade on very high multiples. Growth bought through acquisitions counts in full. Free cash flow leaves out stock paid to staff, a large cost in software.")),
    dict(id="low-pe", n=("估值低位", "Low vs history"), full=("估值处于自己的低位", "Cheap against its own past"),
         steps=[(("市盈率在自己过去的最低两成", "P/E in the lowest fifth of its own past"), le("pep", 20), ("市盈率分位", "P/E percentile"), fig("pep", "%", 0)),
                (("一年收入增长 ≥ 5%", "Revenue up 5% or more in a year"), ge("rg", 5), ("收入增速", "revenue growth"), fig("rg")),
                (("一年利润还在增长", "Profit still growing in the last year"), ge("ng", 1e-9), ("利润增速", "profit growth"), fig("ng")),
                CHEAPER],
         key=lambda x: (x["pep"], x["pe"]), by=("市盈率分位最低", "Lowest P/E percentile"), val=lambda x: f(x["pep"], 0, "%"),
         cols=["pep", "pe", "fpe", "rg", "ng", "mc", "r1y"],
         map=dict(x=lambda x: x["pep"], y=lambda x: x["rg"], xd=[0, 100], yd=[-20, 60], xl=("市盈率在自己过去里的位置（越靠左越便宜）", "P/E against its own past (further left = cheaper)"), yl=("收入增速", "Revenue growth"), xu="%", yu="%",
                  zone=[[0, 5], [20, 5], [20, None], [0, None]], th=[["x", 20, "20%"], ["y", 5, "5%"]]),
         etf=None,
         how=("同一家公司和自己的过去比：市盈率比最多十年里八成以上的日子都低，但收入和利润还在增长。常见的原因是市场担心它以后会变差，或者整个板块不受欢迎。每只股票自己的市盈率走势在个股页里。",
              "Each company is compared with itself: the P/E is lower than on at least 80% of days in up to ten years, while revenue and profit still grow. Usually the market fears worse to come, or the whole sector is out of favour. Each stock's own page shows its P/E over time."),
         warn=("便宜可能是对的：市场常常比财报先看到问题。最后一个条件用来排除一次性收益，这种收益会让市盈率一时变得很低。过去的市盈率按当时已经公布的财报计算，上市不久或者亏损过久的公司算不出来。",
               "The market may be right: prices often see trouble before the reports do. The last condition removes one-off gains, which push the P/E down for a while. Past P/Es use only the results public on each day; companies that listed recently or lost money for long cannot be placed.")),
    dict(id="dividend", n=("分红连涨", "Dividend growth"), full=("连年涨分红", "Rising dividends"),
         steps=[(("连续 10 年以上每年多分", "Dividend raised 10 years in a row or more"), ge("yrs", 10), ("连涨年数", "years of increases"), lambda x, n: "40+" if x["yrs"] >= 40 else str(x["yrs"])),
                (("股息率 ≥ 2.5%", "Yield of 2.5% or more"), ge("dy", 2.5), ("股息率", "yield"), fig("dy")),
                (("不是地产信托", "Not a property trust"), lambda x: x["sec"] != "Real Estate", ("行业", "sector"), lambda x, n: x["sec"]),
                (("分红不超过利润的 75%", "Dividend at most 75% of profit"), le("payout", 75), ("分红占利润", "payout"), fig("payout", "%", 0))],
         key=lambda x: (-x["yrs"], -x["dy"]), by=("连涨年数最多", "Longest run of increases"), val=lambda x: ("40 年以上", "40+ years") if x["yrs"] >= 40 else (f"{x['yrs']} 年", f"{x['yrs']} years"),
         cols=["yrs", "dy", "payout", "rg3", "pe", "mc", "r1y"],
         map=dict(x=lambda x: x["yrs"] or None, y=lambda x: x["dy"] or None, xd=[0, 50], yd=[0, 8], xl=("分红连续上涨的年数", "Years of rising dividends"), yl=("股息率", "Yield"), xu="", yu="%",
                  zone=[[10, 2.5], [None, 2.5], [None, None], [10, None]], th=[["x", 10, ("10 年", "10 years")], ["y", 2.5, "2.5%"]]),
         etf="NOBL",
         how=("美国公司把每年涨分红看得很重，不到万不得已不会停。能连涨十年以上，说明生意经得起衰退。再要求股息率不能太低、分红不超过利润的四分之三，给以后继续涨留出空间。",
              "US companies take the yearly increase seriously and stop only under pressure. Ten years or more shows a business that has come through a recession. The yield must also be worth having, and the payout below three quarters of profit leaves room for the next increase."),
         warn=("年数按每个自然年实际付出的分红统计，派息日跨年时可能比公司自己宣布的少几年；数据最早到约 40 年前，更久的写作 40+。股息率偏高，常常是因为股价跌了。美国对外国投资者的分红一般预扣 10% 到 30% 的税，中国大陆居民通常是 10%。",
               "Years are counted from what was paid in each calendar year, so the number can be a few years short of the company's own when a payment moves across New Year; records go back about forty years, so longer runs read 40+. A high yield is often a fallen price. Dividends to foreign holders are taxed at source, usually at 10% to 30%.")),
    dict(id="momentum", n=("动量", "Momentum"), full=("强势股动量", "Momentum"),
         steps=[(("有满一年的行情", "A full year of prices"), ge("mom", -1e9), ("行情", "price history"), fig("mom")),
                (("股价在 200 日均线上方", "Price above its 200-day average"), ge("ma", 1e-9), ("离 200 日均线", "from 200-day average"), fig("ma")),
                (("离一年最高价不超过 25%", "Within 25% of the one-year high"), ge("hi", -25), ("离一年最高价", "from one-year high"), fig("hi"))],
         key=lambda x: -x["mom"], top=30, rank=("按动量从高到低，取前 30", "Highest momentum, first 30"), by=("动量最强", "Strongest momentum"), val=lambda x: f(x["mom"], 0, "%", True),
         cols=["mom", "hi", "ma", "rg", "fpe", "mc", "r1y"],
         map=dict(x=lambda x: x["hi"], y=lambda x: x["mom"], xd=[-60, 0], yd=[-60, 140], xl=("离一年最高价", "Below the one-year high"), yl=("动量", "Momentum"), xu="%", yu="%", zone="cut", th=[["x", -25, "−25%"]]),
         etf="MTUM",
         how=("过去一年涨得好的股票，接下来几个月往往继续跑赢，这是学术研究里证据最多的现象之一。动量用的是一年前到一个月前的涨幅，最近一个月不算，因为短期涨得太急的容易回落。",
              "Stocks that did well over the past year tend to keep doing better for some months, one of the best documented patterns in market research. Momentum here is the gain from a year ago to a month ago; the latest month is left out because sharp short-term gains often reverse."),
         warn=("动量在市场急转弯时最容易吃亏，2009 年春天就是例子：前期强势股反而大幅落后。名单换得快，每天都可能有进有出，交易成本和短期资本利得税都不能忽略。",
               "Momentum suffers most when the market turns sharply, as in spring 2009, when the former leaders fell far behind. The list changes quickly, so trading costs and short-term capital gains tax matter.")),
]
