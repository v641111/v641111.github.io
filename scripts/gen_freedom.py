# -*- coding: utf-8 -*-
"""/calculator/freedom.html: the classic table of savings against yearly spending, and how many years the money lasts.

    python scripts/gen_freedom.py

No data to refresh; run it again after changing the page or the menu. The sums are repeated in assets/zx/freedom.js.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_freedom"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, URL = "https://zxcapitalgroup.com", "/calculator/freedom.html"
RET, INF = 4, 2   # the page opens on these


def years(w, s, ret=RET, inf=INF):
    """Whole years of spending s, raised by inf% a year, that w pays for; None when it never runs out."""
    r = (1 + ret / 100) / (1 + inf / 100)
    if r > 1 and (w - s) * r >= w - 1e-9:
        return None
    for n in range(100):
        if w < s - 1e-9:
            return n
        w = (w - s) * r
    return 100


def need(n, s, ret=RET, inf=INF):
    r = (1 + ret / 100) / (1 + inf / 100)
    return sum(s / r ** k for k in range(n))


def build(lang):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path = p + URL
    data = (dict(w=500, s=20, W=[100, 200, 300, 500, 800, 1000, 2000, 3000, 5000, 10000], S=[5, 10, 15, 20, 30, 50, 80, 100]) if zh else
            dict(w=1000000, s=40000, W=[100000, 250000, 500000, 750000, 1000000, 1500000, 2000000, 3000000, 5000000, 10000000], S=[20000, 30000, 40000, 60000, 80000, 100000, 150000, 200000]))
    data.update(g=RET, i=INF)
    r = (1 + RET / 100) / (1 + INF / 100)
    ever = 10 * r / (r - 1) if zh else 40000 * r / (r - 1)
    title = T("财富自由计算器", "How Long Will Your Money Last?")
    if zh:
        ex = [years(100, 10), years(300, 10), years(500, 20), years(1000, 30)]
        assert None not in ex
        qas = [("100 万每年花 10 万，可以用多少年？", f"按年收益 {RET}%、花费每年涨 {INF}% 算，大约 {ex[0]} 年。同样的假设下，300 万每年花 10 万大约 {ex[1]} 年，500 万每年花 20 万大约 {ex[2]} 年，1000 万每年花 30 万大约 {ex[3]} 年。"),
               ("有多少钱才算财富自由？", f"看你每年花多少。按上面的假设，每年花 10 万，准备 {need(30, 10):.0f} 万能用 30 年，{need(50, 10):.0f} 万能用 50 年；想一直花不完，大约要 {round(ever, -1):.0f} 万。花费翻倍，需要的钱也翻倍。"),
               ("表格是怎么算的？", "每年年初先取出当年的花费，剩下的钱按年收益增长，第二年的花费再按涨幅提高，一直取到不够一整年为止，只数整年。没有算税、社保养老金和其他收入。"),
               ("年收益填多少合适？", "存银行就填存款利率。股票的长期收益更高，但每年波动很大，刚开始取钱就遇到大跌，能用的年数会比表里少很多。拿不准就填低一点。"),
               ("和 FIRE 计算器有什么不同？", "这里假设每年收益都一样，适合快速心里有数。FIRE 计算器用美股和美债的真实历史模拟 1000 次，能看到运气不好时钱会不会提前花完，也能算还要攒几年。")]
    else:
        qas = [("How long does $1 million last at $40,000 a year?", f"With returns of {RET}% a year and spending that rises {INF}% a year, about {years(1e6, 4e4)} years. At $60,000 a year it is about {years(1e6, 6e4)} years, and at $80,000 about {years(1e6, 8e4)}."),
               ("How much do I need for financial freedom?", f"It depends on what you spend. On the same assumptions, spending $40,000 a year takes about ${need(30, 40000):,.0f} for 30 years and ${need(50, 40000):,.0f} for 50 years. To never run out takes about ${round(ever, -4):,.0f}. Double the spending and you need double the money."),
               ("How is the table worked out?", "Each year's spending comes out at the start of the year, the rest grows at the return you set, and spending then rises for the next year. It stops when a full year can no longer be paid for, and counts whole years. Tax, pensions and other income are left out."),
               ("What return should I use?", "For cash, use the savings rate. Stocks have returned more over the long run but swing a lot, and a fall in the first years can cut the number of years sharply. If unsure, go lower."),
               ("How is this different from the FIRE calculator?", "This page assumes the same return every year, which is good for a quick idea. The FIRE calculator runs 1,000 retirements on real US stock and bond history, so it shows what bad luck does, and how long you still need to save.")]
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>' for i, (a, b) in enumerate(qas))

    def amount(i, label):
        a, b = ("", "<span>万</span>") if zh else ("<span>$</span>", "")
        return f'<label>{label}<span class="bx">{a}<input type="text" id="{i}" inputmode="decimal" autocomplete="off">{b}</span></label>'

    def slide(i, label, top, v):
        return f'<label>{label}<output id="{i}o">{v}%</output><input type="range" id="{i}" min="0" max="{top}" step="0.5" value="{v}"></label>'

    h = (f'<header class="fw"><div><h1>{title}</h1><p class="sub">{T("有多少钱，每年花多少，看看可以用多少年。", "What you have, what you spend a year, and how many years it covers.")}</p>'
         f'<div class="fi">{amount("w", T("我有", "I have"))}{amount("s", T("每年花", "I spend a year"))}'
         f'{slide("g", T("年收益", "Return a year"), 12, RET)}{slide("i", T("花费每年涨", "Spending rises a year"), 8, INF)}</div></div>'
         f'<div class="fa" aria-live="polite"><p id="a1"></p><b class="big" id="an"></b><p id="a2"></p><div class="nd" id="nd"></div></div></header>'
         f'<section class="ft"><h2 id="th">{T("一张表看能用几年", "Years your money lasts")}</h2>'
         f'<p class="cap"><span>{T("↓ 有多少钱", "↓ What you have")}</span><span>{T("每年花多少<em>（万）</em> →", "What you spend a year<em> ($)</em> →")}</span></p><table id="tb"></table>'
         f'<p class="nt">{T("格子里是能用的整年数，「永远」是每年的收益够花，本金不会变少。点任意一格，上面就按它算。人民币、美元都可以用。分享图只有标准表格，不带你填的数字。", "Boxes show whole years; ∞ means the returns cover the spending. Click any box to use its amounts above. The shared picture carries the standard table only, not the amounts you typed.")}</p></section>'
         f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>{faq}<p class="nt"><a class="go" href="{p}/calculator/fire.html">{T("用真实历史再算一遍：FIRE 计算器", "Test it on real history: FIRE calculator")}</a></p>'
         f'<p class="nt">{T("只用于学习和规划参考，不构成投资建议。", "For learning and planning only, not investment advice.")}</p></div></section>')
    desc = T(f"有多少钱、每年花多少，一张表看可以用多少年。100 万到 1 亿，每年花 5 万到 100 万，收益率和花费涨幅可调。100 万每年花 10 万，大约用 {years(100, 10)} 年。",
             f"Savings against yearly spending in one table: how many years your money lasts, with your own return and inflation. $1 million at $40,000 a year lasts about {years(1e6, 4e4)} years.") if zh or years(1e6, 4e4) else ""
    ld = seo.ld({"@type": "WebApplication", "name": title, "description": desc, "url": DOMAIN + path, "applicationCategory": "FinanceApplication", "operatingSystem": "Web",
                 "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
                [(T("首页", "Home"), p + "/"), (T("工具", "Tools"), p + "/calculator/"), (title, path)], qas)
    zx_ui.page(lang, T("财富自由计算器：你的钱可以用多少年 | 珍兴资本", "How long will your money last? Savings and spending table | ZX Capital"), desc[:155], path, h, "freedom", data, URL, ld)


def main():
    g.OUT = ROOT
    for lang in ("en", "zh"):
        build(lang)
    f = os.path.join(ROOT, "sitemap.xml")
    s = old = open(f, encoding="utf-8").read()
    for u in (URL, "/zh" + URL):
        if f"<loc>{DOMAIN}{u}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url><loc>{DOMAIN}{u}</loc><changefreq>monthly</changefreq><priority>0.8</priority></url>\n</urlset>")
    if s != old:
        open(f, "w", encoding="utf-8", newline="\n").write(s)
    print("wrote /calculator/freedom.html and /zh/calculator/freedom.html")


if __name__ == "__main__":
    main()
