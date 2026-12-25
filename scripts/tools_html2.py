"""HTML pieces for the FIRE and cost-of-living pages."""
from tools_html import T, fld, selfld, cur, kpi_out, chart, legend, table, notes


def fire_body(zh):
    form = ('<h3>' + T(zh, "现在", "Today") + '</h3>'
            + fld(T(zh, "当前年龄", "Age"), "age", 30, suf=T(zh, "岁", ""), step="1")
            + fld(T(zh, "已有投资资产", "Invested so far"), "a", 200000, "$")
            + fld(T(zh, "年税后收入", "Take-home pay a year"), "inc", 200000, "$")
            + fld(T(zh, "年支出", "Spending a year"), "exp", 100000, "$")
            + fld(T(zh, "收入每年实际增长", "Real pay growth"), "ig", 1, suf="%", step="0.5", note=T(zh, "扣通胀后", "after inflation"))
            + '<hr><h3>' + T(zh, "退休后", "Retired") + '</h3>'
            + fld(T(zh, "退休后每年花费", "Spending a year"), "rexp", 100000, "$", note=T(zh, "按今天的钱", "today's money"))
            + fld(T(zh, "提取率", "Withdrawal rate"), "wr", 4, suf="%", step="0.1", note=T(zh, "4% 即 25 倍年开支", "4% = 25× spending"))
            + fld(T(zh, "攒钱期实际年化", "Real return while saving"), "r", 5, suf="%", step="0.1", note=T(zh, "扣通胀后", "after inflation"))
            + fld(T(zh, "退休组合股票占比", "Stocks in retirement"), "st", 60, suf="%", step="5", note=T(zh, "其余为债券", "rest in bonds"))
            + fld(T(zh, "规划到", "Plan to age"), "end", 90, suf=T(zh, "岁", ""), step="1")
            + cur(zh))
    out = ('<div class="verdict" id="verdict"></div>' + kpi_out()
           + chart(T(zh, "资产路径", "Your money over time"), "ch",
                   T(zh, "达标之前按你填的实际年化增长；退休后按真实历史收益重抽样 1000 次，紫线是中位数，阴影是中间一半（25% 到 75%）的情形。",
                     "Until FIRE it grows at your real return; after that it follows 1,000 resamples of real history: the line is the median, the band the middle half (25th to 75th percentile)."),
                   legend([("c1", T(zh, "资产（中位）", "Assets (median)")), ("cbd", T(zh, "25%–75% 区间", "25th–75th")), ("c3", T(zh, "FIRE 目标", "FIRE number"))]))
           + table(T(zh, "提取率不同，结果差多少", "Different withdrawal rates"), "wrt",
                   T(zh, "提取率越低，要攒的越多、退得越晚，但钱更不容易花光。成功率用 <span class=\"hist-span\"></span> 美股和美债的真实月度收益计算。",
                     "A lower rate means a bigger target and a later date, but money that lasts. Success rates use real monthly US stock and bond returns, <span class=\"hist-span\"></span>."))
           + table(T(zh, "储蓄率决定还要工作几年", "Savings rate sets the years left"), "srt",
                   T(zh, "收入不变，只改储蓄率；退休后花费等于现在的开支。从你已有的资产起算。",
                     "Same pay, only the savings rate changes; retirement spending equals today's. Counted from what you already have.")))
    nt = notes(zh, [
        (T(zh, "全部按今天的钱", "Everything in today's money"), T(zh, "收入、支出、收益率都填扣通胀后的“实际”数字，结果也是今天的购买力，不用再单独考虑通胀。",
                                                                     "Pay, spending and returns are all after inflation, so the results are in today's money too.")),
        (T(zh, "FIRE 目标", "FIRE number"), T(zh, "退休后年开支 ÷ 提取率。4% 法则来自 1998 年 Trinity 研究：美股美债组合每年取初始资产的 4%（之后按通胀调整），历史上大多数 30 年都没取完。",
                                              "Retirement spending ÷ withdrawal rate. The 4% rule comes from the 1998 Trinity study: taking 4% of the starting balance a year, inflation-adjusted, lasted most 30-year spells in US history.")),
        (T(zh, "历史成功率", "Success rate"), T(zh, "把标普500全收益和美国债券基金的真实月度收益扣掉美国 CPI，按股债比例混合，每次随机抽连续 12 个月拼成一年，模拟 1000 条退休路径，数没有花光的比例。随机数种子固定，同样输入结果不变。",
                                                "Real monthly S&P 500 total returns and US bond fund returns, less US CPI, mixed at your stock share; each year is a random run of 12 consecutive months, 1,000 retirement paths, counting those that never ran dry. The seed is fixed, so the same inputs give the same answer.")),
        (T(zh, "数据区间偏乐观", "An optimistic stretch"), T(zh, "可用的总回报数据从 1988 年开始，这三十多年美股表现好于更长期的平均，成功率可能偏高。提取率留一点余量更稳妥。",
                                                         "Total-return data begins in 1988, a stretch when US stocks did better than their longer average, so success rates may run high. A little margin on the withdrawal rate is prudent.")),
        (T(zh, "Coast FIRE", "Coast FIRE"), T(zh, "如果现在手上有这个数，以后一分钱不存、只靠收益增长，65 岁时也能达到 FIRE 目标。",
                                              "With this much invested today you could stop saving and still reach the FIRE number by 65 on growth alone.")),
        (T(zh, "没算进去的", "Left out"), T(zh, "税、社保或养老金、医疗大额支出、房贷。它们可能让目标更高，也可能更低。",
                                            "Tax, pensions or social security, large medical costs and mortgages, which can move the target either way."))])
    return form, out, nt


def col_body(zh, d):
    a, b, amt = ("CHN", "USA", 10000) if zh else ("USA", "GBR", 5000)
    form = (f'<div class="fld"><label for="ca">{T(zh, "现在住在", "Where you live")}</label><div class="inp"><select id="ca" data-k="ca" data-d="{a}"></select></div></div>'
            + f'<button type="button" class="swap" id="swap">⇅ {T(zh, "互换", "Swap")}</button>'
            + f'<div class="fld"><label for="cb">{T(zh, "想比较的地方", "Compare with")}</label><div class="inp"><select id="cb" data-k="cb" data-d="{b}"></select></div></div>'
            + f'<div class="fld"><label for="amt">{T(zh, "每月花费（或收入）", "Spent (or earned) a month")}</label><div class="inp"><span id="amt_c"></span>'
              f'<input id="amt" data-k="amt" type="number" inputmode="decimal" value="{amt}"></div></div>')
    out = ('<div class="verdict" id="verdict"></div>' + kpi_out()
           + table(T(zh, "同样的生活，在这些地方要花多少", "The same life elsewhere"), "quick",
                   T(zh, "按购买力平价换算成当地货币，再按汇率折回你的货币。", "Converted at purchasing-power parity into local money, then back into yours at the exchange rate."))
           + f'<div class="uch"><h4>{T(zh, "各地物价水平（美国 = 100）", "Price levels (US = 100)")}</h4>'
             f'<p class="tcap">{T(zh, "紫色是你现在住的地方，浅蓝是对比的地方。点任意一行设为对比地。", "Violet is where you live, sky blue where you compare. Click any row to compare with it.")}</p>'
             '<div class="clist" id="list"></div></div>'
           + '<p class="tcap">' + T(zh, '想看具体城市：<a href="/zh/calculator/fire-cities/">FIRE 城市榜</a>比较 10 个城市的房租、物价和气候，<a href="/zh/realestate/metros/">美国城市房价排行</a>有 935 个都市区的房价和租金。',
                                    'For single cities: the <a href="/calculator/fire-cities/">FIRE city ranking</a> compares rent, prices and climate in ten of them, and the <a href="/realestate/metros/">US metro ranking</a> has house prices and rents for 935.') + '</p>')
    nt = notes(zh, [
        (T(zh, "数据来源", "Source"), T(zh, f"世界银行国际比较项目（ICP）的居民最终消费购买力平价（{d['ppp_year']} 年）和年平均官方汇率，共 {d['n']} 个国家和地区。",
                                        f"World Bank International Comparison Program: purchasing-power parity for household final consumption ({d['ppp_year']}) and the yearly average official exchange rate, {d['n']} countries and territories.")),
        (T(zh, "物价水平", "Price level"), T(zh, "购买力平价 ÷ 汇率 × 100。美国是 100；50 表示同样的东西，按汇率换算后只要美国一半的钱。",
                                             "Purchasing-power parity ÷ exchange rate × 100. The US is 100; 50 means the same things cost half as much at market exchange rates.")),
        (T(zh, "同等生活要花多少", "The same life"), T(zh, "花费 ÷ A 地的购买力平价 × B 地的购买力平价。它比较的是一整篮子日常消费，包括食品、交通、服务和住房租金。",
                                                       "Amount ÷ A's PPP × B's PPP, for a whole basket of household spending: food, transport, services and rent.")),
        (T(zh, "全国平均", "National averages"), T(zh, "这是全国平均水平。上海、北京、纽约、伦敦这样的大城市，尤其是房租，通常明显高于全国平均。",
                                                  "These are national averages. Big cities such as Shanghai, New York or London, rent above all, usually cost noticeably more.")),
        (T(zh, "为什么不是城市", "Why not cities"), T(zh, "城市级的生活成本数据大多来自商业网站的网友填报，没有公开授权；这里只用可以查证出处的官方数据。",
                                                       "City-level figures mostly come from crowd-sourced commercial sites without an open licence; this page uses only official data you can check.")),
        (T(zh, "收入也可以这样换算", "Pay works the same way"), T(zh, "把“每月花费”换成月薪，得到的就是在另一个地方维持同样生活水平需要的工资。",
                                                                  "Put a monthly salary in instead and you get the pay that keeps the same standard of living elsewhere."))])
    return form, out, nt
