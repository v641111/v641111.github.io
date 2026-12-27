# -*- coding: utf-8 -*-
"""/calculator/fire-cashflow.html: a life laid out in cards (work, barista, not working, events), with every year's money.

    python scripts/cashflow_page.py     # both languages; no data needed

gen_tools.py also calls page() each day. The sums, the cards and the walk are in assets/zx/cashflow.js;
scripts/check_cashflow.py works the sums out again on its own.
"""
import calc_kit

INV, T4, R4, PAY, BAR, PEN, OUT, TAX = "#8a68e4", "#e0609a", "#f7b3cd", "#2f9fd0", "#e8a453", "#7cd6f0", "#6a6ea6", "#ff8a70"
TOKEN = ('<svg viewBox="0 0 24 34" aria-hidden="true"><ellipse cx="12" cy="31" rx="9" ry="2.6" fill="#000" opacity=".35"/><path d="M5 30c0-3 3-4 4-9l1-5h4l1 5c1 5 4 6 4 9z" fill="#fff"/>'
         '<circle cx="12" cy="10" r="7" fill="#fff"/><circle cx="12" cy="10" r="3" fill="#7cd6f0"/></svg>')


def page(lang):
    k = calc_kit.Kit(lang, "fire-cashflow.html")
    T = k.T

    def money(i, label, v, more=""):
        return f'<div class="f"><label for="{i}">{label}{more}</label>{k.money(i, label, v, chr(60) + "i>$</i>")}</div>'

    def num(i, label, v, unit, step=1):
        return f'<div class="f"><label for="{i}">{label}</label>{k.num(i, label, v, unit, step)}</div>'

    def group(name, rows):
        return f'<fieldset><legend>{name}</legend>{"".join(rows)}</fieldset>'

    def legend(name, items):
        return f'<div class="lg"><b>{name}</b>' + "".join(f'<span><i style="background:{c}"></i>{t}</span>' for t, c in items) + "</div>"

    old = T("岁", "")
    two = (f'</label><span class="two" role="group" aria-label="{T("存进哪种 401k", "Which 401(k)")}"><button type="button" data-v="T">{T("传统", "Trad.")}</button>'
           '<button type="button" data-v="R">Roth</button></span><label hidden>')
    me = (f'<div class="me"><h2>{T("我的数字", "My numbers")}</h2>'
          + group(T("我", "Me"), [num("age", T("今年", "Age now"), 30, old), num("end", T("算到", "Plan to age"), 90, old), money("exp", T("一年花", "Spending a year"), 50000),
                                 money("inc", T("上班一年赚（税前）", "Full-time pay, pre-tax"), 100000), money("bar", T("咖啡师一年赚", "Barista pay"), 28000)])
          + group(T("已经攒了", "Saved so far"), [money("a", T("投资和存款", "Investments, cash"), 100000), money("t4", T("传统 401k", "Traditional 401(k)"), 60000), money("r4", "Roth 401k" if k.zh else "Roth 401(k)", 20000),
                                               money("sv", T("每年再存", "Add a year"), 15000, two)])
          + group(T("退休金、回报和税", "Pension, return and tax"), [num("ssa", T("退休金几岁领", "Pension from age"), 67, old), money("ss", T("一年领", "Pension a year"), 24000), num("r", T("每年回报", "Return a year"), 5, "%", .5),
                                                       money("free", T("不用交税的收入", "Tax-free income"), 80000), num("tax", T("超出部分交税", "Tax above that"), 24, "%")])
          + "</div>")
    plans = '<div class="plans"><button type="button" id="p_w"></button><button type="button" id="p_b"></button><button type="button" id="p_o"></button></div>'
    head = k.head(T("FIRE 现金流", "FIRE cash flow"), T("把日子当牌打，看每一年的钱从哪来、花到哪去。", "Lay your life out in cards and follow the money, year by year.")).replace("</header>", plans + "</header>")
    board = ('<div class="bd" id="bd"><div class="col" id="col"></div><div class="dead" id="dead" hidden></div><div class="cover" id="cover"></div>'
             f'<div class="walk"><button type="button" class="go3" id="play">▶ {T("过一生", "Live it")}</button><button type="button" id="spd" aria-label="{T("速度", "Speed")}">1×</button></div>'
             + legend(T("年底有多少", "Year-end money"), [(T("投资", "Investments"), INV), (T("传统 401k", "Traditional 401(k)"), T4), (T("Roth 401k", "Roth 401(k)"), R4)])
             + f'<svg id="v1" role="img" aria-label="{T("每年年底有多少钱", "Money left at the end of each year")}"></svg>'
             + legend(T("每年进来和出去", "In and out"), [(T("工资", "Pay"), PAY), (T("咖啡师", "Barista"), BAR), (T("退休金", "Pension"), PEN), (T("花掉", "Spent"), OUT), (T("税和罚金", "Tax, penalty"), TAX)])
             + f'<svg id="v2" role="img" aria-label="{T("每年进来和出去的钱", "Money in and out each year")}"></svg><svg id="v3" aria-hidden="true"></svg>'
             f'<div class="lane" id="lane"></div><div class="evl" id="evl"></div><div class="tok" id="tok">{TOKEN}</div>'
             f'<div class="hud" id="hud"><button type="button" class="x" id="hx" aria-label="{T("关上", "Close")}">×</button><p id="ha"></p><p id="hw"></p>'
             f'<dl><dt>{T("收入", "Income")}</dt><dd id="hi"></dd><dt>{T("开支和税", "Spending, tax")}</dt><dd id="ho"></dd><dt>{T("投资涨跌", "Investments")}</dt><dd id="hg"></dd></dl>'
             f'<p class="nw">{T("净资产", "Net worth")}<b id="hn"></b></p></div><div class="drop" id="drop"><b></b></div><div class="pop" id="pop" hidden></div></div>')
    hand = (f'<div class="hand"><h2>{T("手里的牌", "Your hand")}</h2><div class="hs"><div class="life" id="life"></div><div class="evs" id="evs"></div></div>'
            f'<p class="say2"><span id="say2" aria-live="polite"></span><button type="button" id="clr">{T("重新开局", "Start over")}</button></p></div>')
    bill = (f'<div class="yr"><div class="top"><h2 id="yh"></h2><div class="pl"><button type="button" id="prev" aria-label="{T("上一年", "Year before")}">‹</button>'
            f'<button type="button" id="next" aria-label="{T("下一年", "Next year")}">›</button></div></div><ul id="yl"></ul></div>')
    body = (head + f'<div class="gm">{me}<div class="out"><div class="ans" id="ans"><p class="big n" id="big" aria-live="polite"></p><p class="gain" id="gain"></p><span id="b_main"></span></div>{board}{hand}</div>{bill}</div>'
            f'<section class="tab"><details class="yt" id="ytd"><summary>{T("看每一年的明细", "Every year in a table")}</summary><div class="gw"><table class="tb" id="yt"></table></div></details></section>')
    if k.zh:
        qas = [("什么是咖啡师自由（Barista FIRE）？", "存款还不够完全不工作，但已经够让你换一份轻松、低薪的工作，用工资付一部分开支，剩下的从存款里取。把“咖啡师”牌放到时间轴上，就能看到最早几岁可以换。"),
               ("不够花的时候，先动哪笔钱？", "60 岁前先花投资和存款，花完了才动 401k。60 岁后先从传统 401k 取，取到不用交税为止，再花投资，然后是 Roth 401k，最后才多取传统 401k。"),
               ("税怎么算？", "工资、传统 401k 取出的钱和 85% 的退休金算收入。一年加起来不到免税线就当不用交税，超出的部分按你填的比例交。存进传统 401k 的钱当年不算收入。这是简化算法，没有单独算工资税、州税和卖投资的税，实际会交得更多。"),
               ("60 岁前取 401k 会怎样？", "实际的线是 59 岁半，这里按 60 岁算。提前取，另外扣 10% 罚金。Roth 401k 提前取也按扣 10% 算。"),
               ("金额要算通胀吗？", "都按今天的钱算，所以每年回报要填扣掉通胀以后的数。"),
               ("钱真的能撑到那么久吗？", "这里每年回报都一样，真实的股市有好有坏。放几张“股市大跌”试试，尤其是刚不上班的那几年。想看历史行情下的成功率，用 FIRE 计算器。")]
    else:
        qas = [("What is Barista FIRE?", "Your savings cannot yet carry you alone, but they are enough for you to swap a full-time job for an easier, lower-paid one: the pay covers part of your spending and savings cover the rest. Put the Barista card on the years to see how early you could switch."),
               ("Which money is spent first?", "Before 60, investments and cash go first, and the 401(k) only when they are gone. From 60 on, the traditional 401(k) comes first up to the tax-free line, then investments, then the Roth 401(k), and last the rest of the traditional one."),
               ("How is tax worked out?", "Pay, traditional 401(k) withdrawals and 85% of the pension count as income. Below the tax-free line there is no tax; above it, the rate you enter applies. Money put into a traditional 401(k) does not count that year. This is a simplification: payroll tax, state tax and capital gains are not counted, so real tax will be higher."),
               ("What if I take 401(k) money before 60?", "The real line is 59½; this page uses 60. Earlier withdrawals lose another 10% as a penalty. Early Roth 401(k) withdrawals are also charged 10% here."),
               ("Do I need to think about inflation?", "Everything is in today's money, so enter a yearly return after inflation."),
               ("Will the money really last that long?", "Returns here are the same every year, while real markets rise and fall. Try a few Crash cards, above all in the first years without work. For success rates on real market history, use the FIRE calculator.")]
    desc = T("像打牌一样规划 FIRE：把上班、咖啡师、不上班、生孩子、股市大跌这些牌放到时间轴上，看每一年的收入、开支、税和净资产，算出最早几岁可以换成轻松工作或完全不工作。",
             "Plan FIRE like a hand of cards: lay work, barista, not working, a baby or a market crash on the years and see each year's income, spending, tax and net worth, and how early you could stop.")
    k.url = "/calculator/"  # the menu written into the pages has no entry for this page; its heading is lit instead
    return k.write("cashflow", T("FIRE 现金流：像打牌一样规划几岁不上班，看每年的钱够不够", "FIRE cash flow planner: lay out work, barista years and early retirement"), T("FIRE 现金流", "FIRE cash flow"), desc, body, {}, qas, "fc")


def main():
    import os
    import sys
    argv, sys.argv = sys.argv, ["cashflow_page"]
    import zx_ui
    sys.argv = argv
    zx_ui.g.OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print("wrote", ", ".join(page(lang) for lang in ("zh", "en")))


if __name__ == "__main__":
    main()
