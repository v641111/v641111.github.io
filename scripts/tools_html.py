"""HTML pieces for the /calculator/ pages: form fields and page bodies."""


def T(zh, a, b):
    return a if zh else b


def fld(label, id_, val, pre=None, suf=None, note=None, step="any", cls="", disabled=False):
    p = f'<span class="cs">{pre}</span>' if pre == "$" else (f"<span>{pre}</span>" if pre else "")
    p = p.replace('class="cs">$', 'class="cs">') if pre == "$" else p
    s = f"<span>{suf}</span>" if suf else ""
    n = f"<em>{note}</em>" if note else ""
    return (f'<div class="fld {cls}"><label for="{id_}">{label}{n}</label><div class="inp">{p}'
            f'<input id="{id_}" data-k="{id_}" type="number" inputmode="decimal" step="{step}" value="{val}">{s}</div></div>')


def selfld(label, id_, opts, note=None, cls=""):
    n = f"<em>{note}</em>" if note else ""
    o = "".join(f'<option value="{v}">{t}</option>' for v, t in opts)
    return (f'<div class="fld {cls}"><label for="{id_}">{label}{n}</label><div class="inp">'
            f'<select id="{id_}" data-k="{id_}">{o}</select></div></div>')


def segfld(label, id_, val, opts):
    b = "".join(f'<button type="button" data-v="{v}">{t}</button>' for v, t in opts)
    return (f'<div class="fld"><label>{label}</label><input type="hidden" id="{id_}" data-k="{id_}" value="{val}">'
            f'<div class="seg" id="{id_}_s" data-for="{id_}">{b}</div></div>')


def cur(zh):
    o = [("¥", "¥ 人民币"), ("$", "$ 美元"), ("HK$", "HK$ 港元")] if zh else [("$", "$ US dollar"), ("¥", "¥ yuan"), ("HK$", "HK$ HK dollar")]
    return selfld(T(zh, "货币符号", "Currency"), "cur", o, T(zh, "只换符号，不换算", "label only"))


def kpi_out():
    return '<div class="ukp" id="kpi"></div>'


def chart(title, id_, cap="", legend=""):
    c = f'<p class="tcap">{cap}</p>' if cap else ""
    return f'<div class="uch"><h4>{title}</h4>{c}{legend}<div class="ct" id="{id_}"></div></div>'


def legend(items):
    return '<div class="lg">' + "".join(f'<span><i class="{c}"></i>{t}</span>' for c, t in items) + "</div>"


def table(title, id_, cap=""):
    c = f'<p class="tcap" style="margin:0 2px 8px">{cap}</p>' if cap else ""
    return f'<h4 style="font-size:13.5px;color:#cbd5e1;margin:22px 2px 8px">{title}</h4>{c}<div class="ut" id="{id_}"></div>'


def notes(zh, items):
    return ('<section class="notes"><h2>' + T(zh, "怎么算的", "How it works") + "</h2>"
            + "".join(f"<div><b>{a}</b>{b}</div>" for a, b in items) + "</section>")


# ------------------------------------------------------------------ compound
def compound_body(zh):
    form = (segfld(T(zh, "我想算", "Solve for"), "mode", "fv",
                   [("fv", T(zh, "终值", "Final value")), ("years", T(zh, "要几年", "Years")),
                    ("pmt", T(zh, "月供", "Monthly")), ("rate", T(zh, "收益率", "Return"))])
            + fld(T(zh, "目标金额", "Target"), "t", 1000000, "$", cls="only-t")
            + fld(T(zh, "初始本金", "Starting amount"), "p", 100000, "$")
            + fld(T(zh, "每月追加", "Added each month"), "m", 2000, "$")
            + fld(T(zh, "追加额每年提高", "Raise additions by"), "g", 0, suf="%", note=T(zh, "比如随工资涨", "e.g. with pay"))
            + fld(T(zh, "年化收益率", "Annual return"), "r", 7, suf="%", step="0.1")
            + fld(T(zh, "年限", "Years"), "n", 30, suf=T(zh, "年", "yrs"), step="1")
            + selfld(T(zh, "复利频率", "Compounding"), "f", [("12", T(zh, "按月", "Monthly")), ("4", T(zh, "按季", "Quarterly")),
                                                         ("1", T(zh, "按年", "Yearly")), ("365", T(zh, "按日", "Daily"))])
            + fld(T(zh, "通胀率", "Inflation"), "inf", 2.5, suf="%", step="0.1", note=T(zh, "用来折算购买力", "for today's money"))
            + cur(zh))
    out = ('<div class="verdict" id="verdict"></div>' + kpi_out()
           + chart(T(zh, "账户怎么长大", "How the account grows"), "ch",
                   T(zh, "浅蓝是你投进去的钱，紫色是复利赚的钱；橙色虚线是扣掉通胀后的购买力。把鼠标移到图上看每一年。",
                     "Sky blue is money you put in, violet is growth; the orange dashes are today's purchasing power. Hover for each year."),
                   legend([("ca1", T(zh, "累计投入", "Put in")), ("ca2", T(zh, "复利收益", "Growth")), ("c3", T(zh, "扣通胀后", "Real value"))]))
           + table(T(zh, "收益率和年限，各差一点会怎样", "A little more return, a few more years"), "grid",
                   T(zh, "其他条件不变，只改收益率和年限。高亮格是你现在的设置。", "Everything else held; only return and years change. The highlighted cell is your setting."))
           + '<details class="yt"><summary>' + T(zh, "逐年明细", "Year by year") + '</summary><div class="ut" id="yt"></div></details>')
    nt = notes(zh, [
        (T(zh, "复利", "Compounding"), T(zh, "每个月先按月利率计息，再加上这个月的追加。按季、按年、按日复利时，先换算成等效的月利率，所以四种频率可以直接比。",
                                         "Each month earns interest at the monthly rate, then the month's addition goes in. Quarterly, yearly and daily compounding are turned into the equivalent monthly rate, so the four can be compared directly.")),
        (T(zh, "有效年利率", "Effective rate"), T(zh, "名义年利率在一年里复利之后真正得到的收益。比如 7% 按月复利，有效年利率是 7.23%。",
                                                 "What a nominal rate really earns over a year once compounded: 7% compounded monthly is 7.23%.")),
        (T(zh, "72 法则", "Rule of 72"), T(zh, "用 72 除以年收益率（%），大致就是翻一倍要几年。这里同时给出精确值 ln2 ÷ ln(1+r)。",
                                          "72 divided by the yearly return in % is roughly how many years it takes to double; the exact figure, ln 2 ÷ ln(1+r), is shown too.")),
        (T(zh, "反推", "Solving backwards"), T(zh, "选“要几年 / 月供 / 收益率”时，输入目标金额，工具会用二分法反推出那一项，并把结果填回左边的输入框。",
                                              "Pick years, monthly or return, enter a target, and the tool solves for that one by bisection and fills it in on the left.")),
        (T(zh, "通胀", "Inflation"), T(zh, "扣通胀后的金额 = 名义金额 ÷ (1+通胀率)^年数，回答“这笔钱相当于今天的多少钱”。",
                                       "Real value = nominal ÷ (1 + inflation)^years: what the money would buy today.")),
        (T(zh, "没算进去的", "Left out"), T(zh, "税、手续费、收益率的波动。真实市场每年收益忽高忽低，想看真实历史的起伏，用投资组合回测。",
                                            "Tax, fees and the ups and downs of real returns. For real history, use the portfolio backtest."))])
    return form, out, nt


# ------------------------------------------------------------------ portfolio
