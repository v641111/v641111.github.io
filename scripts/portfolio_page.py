# -*- coding: utf-8 -*-
"""/calculator/portfolio.html: a mix of eight assets run through real monthly returns. Called by gen_tools.py.

The page is assets/zx/portfolio.css and portfolio.js; the same sums are done here once, for the figures in the questions.
Weights and settings live in the address (w_spx=60, p, m, start, rb, real, cur): other pages link to mixes that way.
"""
import seo
import zx_ui

DOMAIN, URL = "https://zxcapitalgroup.com", "/calculator/portfolio.html"
# told apart by colour-blind readers when next to each other; cash is grey on purpose
COLOURS = dict(spx="#9b72e8", ndx="#d9589a", intl="#d96a2b", hsi="#23a07a", csi="#5468ea", bond="#2b9fc4", gold="#c08f1c", cash="#7b7ea8")
START = dict(spx=60, bond=40)


def _i(ym):
    y, m = ym.split("-")
    return int(y) * 12 + int(m) - 1


def run(R, w, since=None):
    """One sum, back to target every December: (first month, last month, % a year, deepest fall in %)."""
    tot = sum(w.values())
    w = {k: v / tot for k, v in w.items() if v}
    lo = max([_i(R[k][0]) for k in w] + ([since] if since else []))
    hi = min(_i(R[k][0]) + len(R[k][1]) - 1 for k in w)
    h, top, dd = dict(w), 1.0, 0.0
    for i in range(lo, hi + 1):
        for k in h:
            h[k] *= 1 + R[k][1][i - _i(R[k][0])] / 100
        b = sum(h.values())
        top = max(top, b)
        dd = min(dd, b / top - 1)
        if i % 12 == 11:
            h = {k: b * w[k] for k in w}
    return lo, hi, (b ** (12 / (hi - lo + 1)) - 1) * 100, dd * 100


def page(lang, R, assets, presets):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    esc = zx_ui.esc
    p = "/zh" if zh else ""
    path = p + URL
    mon = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    lab = lambda i: T(f"{i // 12} 年 {i % 12 + 1} 月", f"{mon[i % 12]} {i // 12}")  # noqa: E731
    by = {b: w for _, b, w in presets}
    a = run(R, by["Classic 60/40"])
    s = run(R, by["All S&P 500"], a[0])
    g0 = _i(R["gold"][0])
    late = [run(R, by[k], g0) for k in ("Permanent portfolio", "All-weather (simple)", "Classic 60/40", "All S&P 500")]
    f = lambda v: f"{v:.1f}%".replace("-", "−")  # noqa: E731
    src = T("；", "; ").join(f"{x[4 if zh else 5]}{T('：', ': ')}{x[6 if zh else 7]}" for x in assets)
    if zh:
        qas = [("60/40 股债组合，历史上每年赚多少？", f"{lab(a[0])}到 {lab(a[1])}，60% 标普500 加 40% 美国债券，每年调回一次比例，年化 {f(a[2])}，最深跌过 {f(abs(a[3]))}。同一段时间全仓标普500 年化 {f(s[2])}，但最深跌过 {f(abs(s[3]))}。"),
               ("永久组合和全天候，比 60/40 好吗？", f"从 {lab(g0)}（黄金数据的起点）算到现在：永久组合年化 {f(late[0][2])}、最深跌 {f(abs(late[0][3]))}；全天候（简化）年化 {f(late[1][2])}、最深跌 {f(abs(late[1][3]))}；60/40 年化 {f(late[2][2])}、最深跌 {f(abs(late[2][3]))}；全仓标普500 年化 {f(late[3][2])}、最深跌 {f(abs(late[3][3]))}。跌得少的，赚得也少。"),
               ("为什么有的组合不能从更早开始？", "每种资产的数据起点不同，比如沪深300 ETF 2012 年才上市。组合要等里面每一种都有数据，才能开始算。"),
               ("“组合年化”和“你的年化”有什么不同？", "组合年化不管你什么时候投了多少，适合比较不同配置。你的年化按你实际投钱的时间算，定投时后面投的钱只涨了几年，所以两个数会不一样。"),
               ("用的是什么数据？", f"Yahoo Finance 的真实月度总回报，分红算再投资；通胀用美国 CPI。{src}。"),
               ("有什么没算进去？", "没有算税、交易费用和汇率变化：恒指按港元、沪深300按人民币，其余按美元。用的是每月月底的数字，月中跌得更深的时候看不到。过去的收益不代表以后。")]
    else:
        qas = [("What has a 60/40 portfolio returned?", f"From {lab(a[0])} to {lab(a[1])}, 60% S&P 500 and 40% US bonds, rebalanced once a year, returned {f(a[2])} a year with a deepest fall of {f(abs(a[3]))}. Over the same months the S&P 500 alone returned {f(s[2])} a year, but fell as much as {f(abs(s[3]))}."),
               ("Do the permanent or all-weather portfolios beat 60/40?", f"Since {lab(g0)}, when the gold data starts: permanent portfolio {f(late[0][2])} a year, deepest fall {f(abs(late[0][3]))}; all-weather (simple) {f(late[1][2])} and {f(abs(late[1][3]))}; 60/40 {f(late[2][2])} and {f(abs(late[2][3]))}; S&P 500 alone {f(late[3][2])} and {f(abs(late[3][3]))}. The mixes that fell less also earned less."),
               ("Why can't some mixes start earlier?", "Each asset's history begins at a different time; the CSI 300 ETF, for one, listed in 2012. A mix starts when everything in it has data."),
               ("How do the mix's return and your return differ?", "The mix's return ignores when money went in, so it is the one for comparing mixes. Your return follows your own payments: with monthly additions the later money has had fewer years to grow."),
               ("Which data is used?", f"Real monthly total returns from Yahoo Finance with dividends reinvested, and US CPI for inflation. {src}."),
               ("What is left out?", "Tax, trading costs and exchange rates: Hang Seng is in Hong Kong dollars, CSI 300 in yuan, the rest in US dollars. Figures are month-end, so deeper falls within a month do not show. Past returns do not predict future ones.")]
    title = T("投资组合回测", "Portfolio backtest")
    desc = T(f"拖动圆环配出你的组合，用 1988 年以来的真实月度回报算收益、回撤和回本时间。60/40 组合年化 {f(a[2])}，最深跌过 {f(abs(a[3]))}。标普500、纳指、恒指、沪深300、美债、黄金、现金随意搭配。",
             f"Build a mix and run it through real monthly returns since 1988: growth, falls and time to recover. 60/40 returned {f(a[2])} a year; deepest fall {f(abs(a[3]))}.")
    opt = lambda o: "".join(f'<option value="{v}">{t}</option>' for v, t in o)  # noqa: E731
    sel = lambda i, label, o: f'<select id="{i}" aria-label="{label}">{opt(o)}</select>'  # noqa: E731
    inp = lambda i, label, v: f'<span class="mo"><i class="cy"></i><input id="{i}" aria-label="{label}" inputmode="numeric" autocomplete="off" value="{v:,}"></span>'  # noqa: E731
    cur = sel("cur", T("货币符号", "Currency sign"), [("¥", "¥"), ("$", "$"), ("HK$", "HK$")] if zh else [("$", "$"), ("¥", "¥"), ("HK$", "HK$")])
    st = sel("start", T("起始年份", "Start"), [("", "")])
    rb = sel("rb", T("再平衡", "Rebalancing"), [("y", T("每年", "yearly")), ("q", T("每季", "quarterly")), ("n", T("从不", "never"))])
    real = sel("real", T("收益口径", "Inflation"), [("0", T("不扣通胀", "before inflation")), ("1", T("扣掉美国通胀", "after US inflation"))])
    say = (f'从 {st} 起，先投 {inp("p", "初始投入", 100000)}，每月再投 {inp("m", "每月定投", 1000)}，{rb} 调回原比例，{real}。' if zh else
           f'From {st}, put in {inp("p", "Starting amount", 100000)}, then {inp("m", "Added each month", 1000)} a month, rebalance {rb}, {real}.')
    sec = lambda k, body, cls="": f'<section class="{cls}" id="s_{k}"><div class="shead"><div><h2 id="h_{k}"></h2><p class="sub" id="t_{k}"></p></div><span id="b_{k}"></span></div>{body}</section>'  # noqa: E731
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(q)}</summary><p>{esc(x)}</p></details>' for i, (q, x) in enumerate(qas))
    more = [("compound.html", "复利计算器", "Compound interest"), ("fire.html", "FIRE 计算器", "FIRE calculator"), ("freedom.html", "财富自由计算器", "Money runway"), ("", "全部工具", "All tools")]
    h = (f'<main class="pfm"><header class="ph"><h1>{title}</h1><p>{T("拖动圆环配比例，看它在真实历史里能涨多少、会跌多深。", "Drag the ring to set the mix, then see how it grew and how far it fell in real history.")}</p></header>'
         f'<div class="pre" id="pre" role="group" aria-label="{T("常见配置", "Common mixes")}"></div>'
         f'<div class="wk"><div class="mix"><svg id="ring" viewBox="0 0 300 300" role="img" aria-label="{T("资产比例圆环，可拖动", "Ring of weights; drag to change")}"></svg><div class="ws" id="ws"></div><div class="sl" id="sl"></div></div>'
         f'<div class="out"><p class="say">{say}</p><div class="res"><div><p class="lb" id="lb"></p><p class="big n" id="big"></p></div><p class="gain" id="gain" aria-live="polite"></p><span id="b_main"></span></div>'
         f'<div class="cv"><svg id="ch" class="pc"></svg></div><p class="nt" id="lim"></p></div></div><div class="stx" id="stx"></div>'
         + sec("dd", '<div class="ep" id="ep"></div>') + sec("yr", '<div class="cv"><svg id="yr" class="pc"></svg></div>', "light") + sec("hold", '<div class="cv"><svg id="hold" class="pc"></svg></div>')
         + sec("vs", '<div class="vs"><div class="cv"><svg id="vs" class="pc"></svg></div><div><table id="tb"></table><p class="nt" id="miss"></p></div></div>')
         + f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>{faq}<p class="lk">' + "".join(f'<a class="go" href="{p}/calculator/{u}">{T(x, y)}</a>' for u, x, y in more)
         + f'</p><p class="nt">{T("只用于学习和参考，不构成投资建议。", "For learning only, not investment advice.")}</p></div></section></main>')
    # the currency sign is chosen on the first amount and repeated on the second
    h = h.replace('<i class="cy"></i>', cur, 1)
    data = dict(r=R, a=[dict(k=x[0], n=x[4 if zh else 5], c=COLOURS[x[0]], w=START.get(x[0], 0)) for x in assets], p=[dict(n=z if zh else e, w=w) for z, e, w in presets])
    ld = seo.ld({"@type": "WebApplication", "name": title, "description": desc, "url": DOMAIN + path, "applicationCategory": "FinanceApplication", "operatingSystem": "Web",
                 "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}, [(T("首页", "Home"), p + "/"), (T("工具", "Tools"), p + "/calculator/"), (title, path)], qas)
    zx_ui.page(lang, T("投资组合回测：60/40、永久组合、全天候的真实收益和回撤 | 珍兴资本", "Portfolio backtest: 60/40, permanent and all-weather on real returns | ZX Capital"), desc[:155], path, h, "portfolio", data, URL, ld)
    return path
