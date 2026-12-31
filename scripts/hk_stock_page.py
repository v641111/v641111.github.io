# -*- coding: utf-8 -*-
"""One Hong Kong share's page, in the design of the US pages (stock_page.py; assets/zx/stock.css, stock.js, day.js).

gen_hk_stocks.py calls write() per share and language with what its facts() worked out. English only for companies that
content/leaders_hk.txt describes in English; lines of business come in Chinese only, so the English pages leave them out.
"""
import datetime as dt
import statistics

import leaders_cn as lc
import seo
import stock_page as sp
import zx_ui as ui

esc = ui.esc
DOMAIN = "https://zxcapitalgroup.com"
D = dt.date.fromisoformat
UNIT = {"HKD": ("港元", "HK$"), "CNY": ("人民币", "CNY "), "USD": ("美元", "US$"), "SGD": ("新加坡元", "S$"), "GBP": ("英镑", "£"), "EUR": ("欧元", "€"), "JPY": ("日元", "JPY "), "AUD": ("澳元", "A$"),
        "CAD": ("加元", "C$"), "MYR": ("马来西亚林吉特", "MYR "), "MOP": ("澳门元", "MOP "), "THB": ("泰铢", "THB "), "IDR": ("印尼卢比", "IDR "), "CHF": ("瑞士法郎", "CHF ")}
IND = {"药品及生物科技": ("医药生物", "Biotech and drugs"), "工业工程": ("工业机械", "Machinery"), "软件服务": ("软件服务", "Software"), "地产": ("地产", "Property"), "资讯科技器材": ("科技硬件", "IT hardware"),
       "食物饮品": ("食品饮料", "Food"), "公用事业": ("公用事业", "Utilities"), "工用运输": ("交通运输", "Transport"), "其他金融": ("金融服务", "Other financials"), "其他医疗保健": ("医疗服务", "Health care"),
       "半导体": ("半导体", "Semiconductors"), "旅游及消闲设施": ("旅游休闲", "Travel"), "银行": ("银行", "Banks"), "汽车": ("汽车", "Autos"), "一般金属及矿石": ("金属矿业", "Mining"),
       "媒体及娱乐": ("传媒娱乐", "Media"), "家庭电器及用品": ("家电用品", "Household"), "建筑": ("建筑", "Construction"), "纺织及服饰": ("纺织服饰", "Apparel"), "保险": ("保险", "Insurance"),
       "原材料": ("原材料", "Materials"), "石油及天然气": ("石油天然气", "Oil and gas"), "专业零售": ("零售", "Retail"), "电讯": ("电讯", "Telecoms"), "黄金及贵金属": ("黄金", "Gold"),
       "综合企业": ("综合企业", "Conglomerates"), "煤炭": ("煤炭", "Coal"), "消费者主要零售商": ("商超零售", "Groceries"), "农业产品": ("农业产品", "Agriculture"), "支援服务": ("商业服务", "Services"),
       "工用支援": ("工业支援", "Industrial support")}          # Eastmoney's name: short ones for a chart's label


def ind(x, zh):
    return IND.get(x["ind"], (x["ind"] or "其他", "Other"))[0 if zh else 1]


def px(v):
    """A price as the exchange writes it: three decimals only where the tick is that fine."""
    s = f"{v:,.3f}" if v < 10 else f"{v:,.2f}"
    return s[:-1] if v < 10 and s[-1] == "0" else s


def pc(v, d=1):
    return "—" if v is None else f"{v:+.{d}f}%".replace("-", "−") if abs(v) >= .5 * 10 ** -d else "0%"


def cls(v):
    return "" if not v else "up" if v > 0 else "dn"


def cash(v, cur, zh):
    a, u = abs(v), UNIT.get(cur, (cur, cur + " "))
    if zh:
        return (f"{a / 1e12:.2f} 万亿" if a >= 1e12 else f"{a / 1e8:,.0f} 亿" if a >= 1e10 else f"{a / 1e8:.1f} 亿" if a >= 1e8 else f"{a / 1e4:,.0f} 万") + u[0]
    return u[1] + (f"{a / 1e12:.2f}T" if a >= 1e12 else f"{a / 1e9:,.0f}B" if a >= 1e11 else f"{a / 1e9:.1f}B" if a >= 1e9 else f"{a / 1e6:,.0f}M")


def rep(r, zh):
    """The period of a report in words."""
    if r["n"] > 350:
        return (f"{r['e'][:4]} 年全年" if r["e"][5:] == "12-31" else f"截至 {r['e'][:4]} 年 {int(r['e'][5:7])} 月的一年") if zh else (r["e"][:4] if r["e"][5:] == "12-31" else f"Year to {D(r['e']):%b %Y}")
    return sp.period(r["s"], r["e"], zh)


def day(d, zh):
    return f"{int(d[5:7])} 月 {int(d[8:10])} 日" if zh else f"{D(d):%b} {int(d[8:10])}"


def profit(R):
    """(words zh, en) for how the latest profit compares with a year earlier."""
    r = R[-1]
    old = lc.near({(x["s"], x["e"]): x for x in R}, lc.before(r["s"]), lc.before(r["e"]))
    n, p = r["np"], old and old["np"]
    if p is None:
        return ("最近赚了钱", "In profit") if n > 0 else ("还在亏损", "Still losing money")
    if n > 0 >= p:
        return "扭亏为盈", "Back in profit"
    if n <= 0 < p:
        return "由盈转亏", "Swung to a loss"
    g = (n / p - 1) * 100
    if n <= 0:
        return (("亏损和上年差不多", "Losses about level") if abs(g) < 3 else (f"亏损少了 {-g:.0f}%", f"Loss down {-g:.0f}%") if g < 0 else (f"亏损多了 {g:.0f}%", f"Loss up {g:.0f}%") if g < 300 else ("亏损扩大", "Losses widened"))
    if g > 300:
        return f"利润是一年前的 {g / 100 + 1:.0f} 倍", f"Profit {g / 100 + 1:.0f}× a year ago"
    return ("利润和上年差不多", "Profit about level") if abs(g) < 3 else (f"利润{'增长' if g > 0 else '下降'} {abs(g):.0f}%", f"Profit {'up' if g > 0 else 'down'} {abs(g):.0f}%")


def ago(w, n):
    """The holding n weeks before the last point."""
    return w[-1 - n] if len(w) > n else None


def answers(x, peer, T, zh):
    out, ph, lang = [], x["ph"], "zh" if zh else "en"
    med = T(f"，同行中位数 {peer:.1f} 倍", f", peers {peer:.1f}") if peer else ""
    q = T("现在贵不贵", "Cheap or dear")
    if ph and ph["below"] is not None:
        b, y = ph["below"], sp.SPAN[lang][ph["span"]]
        big = (T(f"接近{y}里最便宜", f"Near its cheapest in {y}") if b < 5 else T(f"比{y}里多数时候便宜", f"Cheaper than most of {y}") if b < 30 else T(f"在{y}的中间位置", f"Mid-range over {y}") if b <= 70 else
               T(f"比{y}里多数时候贵", f"Dearer than most of {y}") if b < 95 else T(f"接近{y}里最贵", f"Near its dearest in {y}"))
        out.append((q, big, T(f"市盈率 {x['pe']:.1f} 倍，自己的中位数 {ph['md']:.1f} 倍{med}。", f"P/E {x['pe']:.1f}, own median {ph['md']:.1f}{med}.")))
    elif x["pe"]:
        out.append((q, T(f"市盈率 {x['pe']:.1f} 倍", f"P/E of {x['pe']:.1f}"), T(f"{'同行中位数 %.1f 倍。' % peer if peer else ''}盈利的历史不够长，没法和自己的过去比。", f"{'Peers: %.1f. ' % peer if peer else ''}Too short a record of profits to compare with its own past.")))
    else:
        out.append((q, T("还在亏损，没有市盈率", "No P/E: it loses money") if x["loss"] else T("没有市盈率数据", "No P/E available"), T(f"市净率 {x['pb']:.1f} 倍。", f"Price to book {x['pb']:.1f}.") + (T("地产公司的盈亏包含物业重估。", " Property companies' results include revaluations.") if x["ind"] == "地产" else "") if x["pb"] else ""))
    v = x["dv"]
    if v["dy"]:
        d = v["n"][0] if v["n"] else None
        out.append((T("分红多少", "Dividends"), T(f"股息率 {v['dy']:.1f}%", f"Yield {v['dy']:.1f}%"), T(f"过去 12 个月每股派 {px(v['ttm'])} 港元" + (f"，最近一次 {day(d[0], True)}除息。" if d else "。"), f"HK${px(v['ttm'])} a share in 12 months" + (f", last ex-dividend {day(d[0], False)}." if d else "."))))
    else:
        d = v["n"][0] if v["n"] else None
        out.append((T("分红多少", "Dividends"), T("过去一年没有分红", "None in the past year"), T(f"上一次是 {d[0][:4]} 年 {int(d[0][5:7])} 月。", f"The last was in {D(d[0]):%B %Y}.") if d else T("最近几年都没有派过现金。", "No cash paid in recent years.")))
    if x["R"]:
        r = x["R"][-1]
        g = r["gy"]
        rev = "" if g is None or abs(g) > 1e3 else T(f"，收入{'增长' if g >= 0 else '下降'} {abs(g):.0f}%", f", revenue {'up' if g >= 0 else 'down'} {abs(g):.0f}%")
        out.append((T("业绩好不好", "Results"), T(*profit(x["R"])), T(f"{rep(r, True)}净{'赚' if r['np'] >= 0 else '亏'} {cash(r['np'], r['cur'], True)}{rev}。", f"{rep(r, False)}: net {'income' if r['np'] >= 0 else 'loss'} {cash(r['np'], r['cur'], False)}{rev}.")))
    s = x["sb"]
    q = T("内地资金在买吗", "Mainland investors")
    if s:
        w = s["w"]
        a, y = ago(w, 4), ago(w, 52)
        c = None if a is None else w[-1] - a
        big = T(f"持有 {s['now']:.1f}%", f"Hold {s['now']:.1f}%") if c is None else T("一个月来在买", "Buying this month") if c > .2 else T("一个月来在卖", "Selling this month") if c < -.2 else T("一个月来变化不大", "Little change in a month")
        past = [z for z in ((T(f"一个月前 {a:.1f}%", f"{a:.1f}% a month ago") if a is not None else ""), (T(f"一年前 {y:.1f}%", f"{y:.1f}% a year ago") if y is not None else "")) if z]
        out.append((q, big, T(f"通过港股通持有 {s['now']:.1f}%" + "".join("，" + z for z in past) + "。", f"{s['now']:.1f}% through Stock Connect" + "".join(", " + z for z in past) + ".")))
    elif not x["gt"] and x["prof"].get("SH"):
        out.append((q, T("港股通买不到", "Not on Stock Connect"), T("内地投资者要有香港证券账户才能买。", "Mainland investors need a Hong Kong account to buy it.")))
    return out


def mix_of(x):
    """[(line of business, % of revenue, on the year)], period; from the latest report that lists two or more."""
    for k in sorted(x["M"], key=lambda k: (k[1], k[0]), reverse=True):
        m = {a: v for a, v in x["M"][k].items() if v[1] > .4 and not any(w in a for w in ("抵销", "抵消", "合计", "对销"))}
        if len(m) >= 2:
            old = lc.near(x["M"], lc.before(k[0]), lc.before(k[1])) or {}
            rows = sorted(((a, v[1], (v[0] / old[a][0] - 1) * 100 if a in old and old[a][0] > 0 else None) for a, v in m.items()), key=lambda r: -r[1])
            return rows[:8], k
    return [], None


def write(lang, x, peers, group, intro, spot, weeks, FX, asof, a_page, ipo, english):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p, c, st = "/zh" if zh else "", x["c"], x["st"]
    nm = x["n"][0 if zh else 1]
    show = c if zh else c[1:] + ".HK"
    path = f"{p}/hk/stock/{c}.html"
    price, ph, dv, sb, R = x["price"], x["ph"], x["dv"], x["sb"], x["R"]
    sec = ind(x, zh)
    low = sec if sec[:2] == "IT" else sec.lower()
    trade = sec + ("业" if sec in ("银行", "保险", "地产", "零售", "黄金", "煤炭", "建筑", "电讯", "汽车") else "行业")
    pes = sorted(y["pe"] for y in group if y["pe"])
    peer = statistics.median(pes) if len(pes) >= 4 else None
    ans = answers(x, peer, T, zh)
    mix, mk = mix_of(x) if zh else ([], None)
    one = intro["w"][0 if zh else 1] if intro else ""
    if not one and mix:
        one = f"收入主要来自{mix[0][0]}（{mix[0][1]:.0f}%）" + (f"和{mix[1][0]}（{mix[1][1]:.0f}%）" if mix[1][1] >= 10 and mix[0][1] < 80 else "") + "。"
    last = R[-1] if R else None
    listed = (x["prof"].get("LISTING_DATE") or "")[:10]
    r1, s1 = st["r1y"], st["s1y"]

    # ---- one paragraph, also what a search result shows
    if zh:
        s = f"{nm}（{c}）{listed[:4] + ' 年' if listed else ''}在香港上市，属于{trade}。最近收盘价 {px(price)} 港元，市值 {cash(x['mc'], 'HKD', True)}"
        s += f"，市盈率 {x['pe']:.1f} 倍" if x["pe"] else "，过去 12 个月亏损" if x["loss"] else ""
        s += (f"，股息率 {dv['dy']:.1f}%" if dv["dy"] else "") + "。"
        s += f"近一年{'涨' if r1 >= 0 else '跌'} {abs(r1):.1f}%（含分红），同期恒生指数{'涨' if s1 >= 0 else '跌'} {abs(s1):.1f}%。" if r1 is not None else ""
        s += f"内地资金通过港股通持有 {sb['now']:.1f}%。" if sb else ""
    else:
        s = f"{nm} ({show}) listed in Hong Kong{' in ' + listed[:4] if listed else ''} and is grouped under {low}. Last close HK${px(price)}, market value {cash(x['mc'], 'HKD', False)}"
        s += f", trailing P/E {x['pe']:.1f}" if x["pe"] else ", with a loss over the past 12 months" if x["loss"] else ""
        s += (f", dividend yield {dv['dy']:.1f}%" if dv["dy"] else "") + ". "
        s += f"Over the past year it returned {pc(r1)} with dividends, against {pc(s1)} for the Hang Seng Index. " if r1 is not None else ""
        s += f"Mainland investors hold {sb['now']:.1f}% through Stock Connect." if sb else ""
    story = s.strip()
    title = T(f"{nm}（{c}）港股股价、市盈率、股息率和港股通持股 | 珍兴资本", f"{nm} ({show}) Stock Price, P/E Ratio, Dividend Yield | ZX Capital")

    # ---- first screen
    H = [f'<header><div class="bcr"><a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/hk/">{T("港股", "Hong Kong")}</a><span>/</span><a href="{p}/hk/stock/">{T("港股个股", "Hong Kong stocks")}</a></div>']
    G, btn, r0 = sp.ranges(st, T)
    note = [T(f"{day(asof, True)}收盘价", f"Close of {day(asof, False)}, {asof[:4]}")]
    ah = x["ah"]
    if ah:
        w = T(f"A股 {ah['a']} 比港股{'贵' if ah['p'] >= 0 else '便宜'} {abs(ah['p']):.0f}%", f"Its A-share {ah['a']} costs {abs(ah['p']):.0f}% {'more' if ah['p'] >= 0 else 'less'}")
        note.append(f'<a href="/zh/a-share/stock/{ah["a"]}.html">{w}</a>' if a_page and zh else w)
    if dv["kind"]:
        note.append(T(f"{day(dv['kind'], True)}分派过其他公司的股份，涨跌里没有算进去", f"It handed out shares of another company on {day(dv['kind'], False)}; the returns here leave that out"))
    if ipo:
        note.append(f'<a href="{p}/hk/ipo/{c}.html">{T("看打新结果和首日表现", "Its IPO and first day")}</a>')
    H.append(f'<div class="top"><div><h1>{esc(nm)}<span>{show}</span></h1>' + (f'<p class="wt">{esc(one)}</p>' if one else "") + f'<div class="pr n"><b>HK${px(price)}</b><span class="{cls(x["chg"])}">{pc(x["chg"], 2)}</span></div>'
             f'<p class="ah" id="ah">{" · ".join(note)}</p></div><div class="cx"><div class="lg n" id="lg"></div><div class="sg n" id="sg">' + "".join(f'<button data-v="{k}"{" class=on" if k == r0 else ""}>{w}</button>' for k, w in btn) + "</div></div></div>"
             '<div class="an">' + "".join(f"<div><h2>{a}</h2><p>{esc(b)}</p><span>{esc(w)}</span></div>" for a, b, w in ans) + "</div>"
             f'<svg class="c" id="pc" role="img" aria-label="{esc(T(f"{nm}股价走势，与恒生指数对比", f"{nm} share price against the Hang Seng Index"))}"></svg><div class="rl">')
    lo, hi = min(st["lo"], price), max(st["hi"], price)
    full = st["at"]["1y"] is not None
    H.append(sp._bar(T("过去一年的价格区间" if full else "上市以来的价格区间", "52-week range" if full else "Range since listing"),
                     T(("就在最高点" if price >= hi * .9995 else f"离最高点 {pc((price / hi - 1) * 100)}") + f"，离最低点 {pc((price / lo - 1) * 100)}", ("At the high" if price >= hi * .9995 else f"{pc((price / hi - 1) * 100)} from the high") + f", {pc((price / lo - 1) * 100)} from the low"),
                     (price - lo) / ((hi - lo) or 1) * 100, None, [T("最低 ", "Low ") + px(lo), "", T("最高 ", "High ") + px(hi)]))
    x_ = lambda v: f"{v:.1f}" if v < 1000 else f"{v:,.0f}"  # noqa: E731
    pp = lambda b: f"{b:.{1 if b < 10 or b > 90 else 0}f}%"  # noqa: E731
    if ph and ph["below"] is not None:
        y, b = sp.SPAN[lang][ph["span"]], ph["below"]
        H.append(sp._bar(T(f"过去{y}的市盈率", f"P/E over {y}"), T(f"现在 {ph['now']:.1f} 倍，" + (f"{pp(b)} 的时间比现在低" if b < 50 else f"{pp(100 - b)} 的时间比现在高"), f"Now {ph['now']:.1f}, " + (f"lower {pp(b)} of the time" if b < 50 else f"higher {pp(100 - b)} of the time")),
                         b, 50, [T("最低 ", "Low ") + x_(ph["lo"]), T("中位数 ", "Median ") + x_(ph["md"]), T("最高 ", "High ") + x_(ph["hi"])]))
    elif x["pe"] and len(pes) >= 8:
        k = sum(v < x["pe"] for v in pes) / len(pes) * 100
        H.append(sp._bar(T(f"市盈率在{sec}里的位置", f"P/E within {low}"), T(f"现在 {x['pe']:.1f} 倍，同行里 {k:.0f}% 的公司比它低", f"Now {x['pe']:.1f}; {k:.0f}% of peers are lower"), k, 50,
                         [T("最低 ", "Low ") + x_(pes[0]), T("中位数 ", "Median ") + x_(peer), T("最高 ", "High ") + x_(pes[-1])]))
    ws = [v for v in sb["w"] if v is not None] if sb else []
    if len(ws) >= 26 and max(ws) - min(ws) > .3:
        a, b = min(ws), max(ws)
        yr2 = len(ws) >= 100
        H.append(sp._bar(T(f"过去{'两年' if yr2 else '一段时间'}的港股通持股", "Mainland holding" + (" over two years" if yr2 else "")), T(f"现在持有 {ws[-1]:.1f}%，一年前 {ago(sb['w'], 52):.1f}%", f"Now {ws[-1]:.1f}%, a year ago {ago(sb['w'], 52):.1f}%") if ago(sb["w"], 52) is not None else T(f"现在持有 {ws[-1]:.1f}%", f"Now {ws[-1]:.1f}%"),
                         (ws[-1] - a) / (b - a) * 100, None, [T("最少 ", "Low ") + f"{a:.1f}%", "", T("最多 ", "High ") + f"{b:.1f}%"]))
    H.append("</div></header>")

    # ---- what it does
    left = ""
    if mix:
        mx = max(r[1] for r in mix)
        head = f"{mix[0][1]:.0f}% 的收入来自{mix[0][0]}" if mix[0][1] >= 50 else f"最大的收入来源是{mix[0][0]}，占 {mix[0][1]:.0f}%"
        gro = lambda v: "—" if v is None else f"{v / 100 + 1:.0f} 倍" if v > 300 else pc(v, 0)  # noqa: E731
        left = (f'<div><h2>{esc(head)}</h2><p class="sub">{rep(dict(s=mk[0], e=mk[1], n=(D(mk[1]) - D(mk[0])).days), True)}，按产品或业务划分。</p><div class="mo n"><div class="h"><span>业务</span><u></u><b>占收入</b><em>比一年前</em></div>'
                + "".join(f'<div><span>{esc(a)}</span><u><i style="width:{max(1, v / mx * 100):.0f}%"></i></u><b>{v:.0f}%</b><em class="{cls(g) if g is not None and abs(g) >= .5 else ""}">{gro(g)}</em></div>' for a, v, g in mix) + "</div></div>")
    right = ""
    if intro:
        k = 0 if zh else 1
        chips = "".join(f'<a href="{p}/hk/leaders/{a}.html#{b}">{esc(n[k])}<b>{T("龙" + "一二三"[i], f"No. {i + 1}")}</b></a>' for a, b, n, i in spot)
        right = (f'<div class="er"><div><h3>{T("优势", "Strengths")}</h3><p>{esc(intro["w"][2 + k])}</p></div><div><h3>{T("风险", "Risks")}</h3><p>{esc(intro["w"][4 + k])}</p></div>' + (f'<div><h3>{T("所在龙头榜", "Where it ranks")}</h3><div class="ch">{chips}</div></div>' if chips else "") + "</div>")
    if left or right:
        H.append(f'<section class="biz{"" if right and left else " one" if left else " alone"}" id="biz">{left}{right}</section>')

    # ---- price-earnings history
    if ph:
        y, now, b = sp.SPAN[lang][ph["span"]], ph["now"], ph["below"]
        if now is None:
            h2, sub = T("过去 12 个月亏损，现在没有市盈率", "A loss over the past 12 months, so no P/E today"), T(f"有盈利的那些时候，市盈率中位数是 {x_(ph['md'])} 倍。", f"In profitable times the median P/E was {x_(ph['md'])}.")
        else:
            h2 = (T(f"按市盈率看，现在差不多是{y}里最便宜的时候", f"By P/E, about the cheapest in {y}") if b < 1 else T(f"按市盈率看，现在差不多是{y}里最贵的时候", f"By P/E, about the most expensive in {y}") if b > 99 else
                  T(f"按市盈率看，{y}里{'只有' if b < 30 else '有'} {pp(b)} 的时间比现在便宜", f"By P/E, {'only ' if b < 30 else ''}{pp(b)} of the past {y} was cheaper"))
            sub = T(f"现在 {now:.1f} 倍，{y}中位数 {x_(ph['md'])} 倍，最高到过 {x_(ph['hi'])} 倍。", f"Now {now:.1f}, against a median of {x_(ph['md'])} and a high of {x_(ph['hi'])}.")
            sub += T("市盈率低，也可能是市场不相信现在的利润能一直保持下去。", " A low ratio can also mean the market doubts today's profits will last.") if b < 20 else T("市盈率高，可能是市场看好以后的增长，也可能只是最近利润偏低。", " A high ratio can mean growth is expected, or just that recent profits are thin.") if b > 90 else ""
        if ph["loss"] > 1:
            sub += T(f"图上断开的地方是亏损期，占 {ph['loss']:.0f}% 的时间。", f" Gaps are loss-making periods, {ph['loss']:.0f}% of the time.")
        H.append(f'<section class="light"><h2>{h2}</h2><p class="sub">{sub}</p><div class="fig"><svg class="c" id="pe" role="img" aria-label="{esc(T(f"{nm}过去{y}的市盈率", f"{nm} P/E over {y}"))}"></svg></div><p class="nt">'
                 + T("市盈率 = 收盘价 ÷ 最近 12 个月的每股收益，按每周数据计算。利润从公布后才计入，按当时汇率折成港元，拆股已调整。纵轴每格翻倍。",
                     "P/E = close ÷ earnings per share over the latest 12 months, weekly. Profits count from when they were published, converted at the rate of the time and adjusted for splits. Each gridline is double the one below.") + "</p></section>")

    # ---- mainland money
    south = None
    if len(ws) >= 26:
        w = sb["w"]
        i = next(i for i, v in enumerate(w) if v is not None)
        y = ago(w, 52)
        d = None if y is None else ws[-1] - y
        h2 = (T(f"内地资金持有 {ws[-1]:.1f}%", f"Mainland investors hold {ws[-1]:.1f}%") + ("" if d is None else T("，和一年前差不多", ", about the same as a year ago") if abs(d) < .3 else
              T(f"，一年里{'多' if d > 0 else '少'}了 {abs(d):.1f} 个百分点", f", {abs(d):.1f} points {'more' if d > 0 else 'less'} than a year ago")))
        south = dict(d=weeks[i:], v=w[i:])
        H.append(f'<section{"" if ph else " style=padding-top:0"}><h2>{h2}</h2><p class="sub">' + T(f"通过港股通持有的部分现在值 {cash(sb['v'], 'HKD', True)}，占公司在香港上市股份的 {ws[-1]:.1f}%。", f"The shares held through Stock Connect are worth {cash(sb['v'], 'HKD', False)}, {ws[-1]:.1f}% of those listed in Hong Kong.")
                 + f'</p><div class="fig"><svg class="c" id="sb" style="height:300px" role="img" aria-label="{esc(T(f"{nm}港股通持股比例", f"{nm}: share held through Stock Connect"))}"></svg></div><p class="nt">'
                 + T(f"港交所每个交易日公布，图上每周一个点，最新是 {day(weeks[-1], True)}。", f"Published by the exchange every trading day; one point a week here, latest {day(weeks[-1], False)}.") + "</p></section>")

    # ---- peers
    if len(peers) >= 3:
        rows = sorted(peers + [x], key=lambda y: (not y["pe"], y["pe"] or 0, -y["mc"]))
        pos = [y for y in rows if y["pe"]]
        N = len(rows)
        if x["pe"]:
            k = pos.index(x) + 1
            h2 = T(f"{N} 家同行里，它的市盈率最低", f"The lowest P/E of {N} peers") if k == 1 else T(f"{N} 家同行里，它的市盈率最高", f"The highest P/E of {N} peers") if k == N else T(f"{N} 家同行里，它的市盈率从低到高排第 {k}", f"Number {k} of {N} peers by P/E, lowest first")
        else:
            h2 = T(f"{N} 家同行里，有 {N - len(pos)} 家没有盈利，它是其中之一", f"{N - len(pos)} of {N} peers are losing money, this one included") if N - len(pos) > 1 else T(f"{N} 家同行里，只有它没有盈利", f"The only one of {N} peers losing money")
        cap = min(150, max([y["pe"] for y in pos] or [1]))
        top = lambda f: max([f(y) or 0 for y in rows]) or 1  # noqa: E731
        mb, mm, ms = top(lambda y: y["pb"]), top(lambda y: y["mc"]), top(lambda y: y["sb"] and y["sb"]["now"])
        cell = lambda a, b, t: f'<td><div><i style="width:{max(1, min(100, a / b * 100)) if a and a > 0 else 0:.0f}%"></i><span>{t}</span></div></td>'  # noqa: E731
        body = ""
        for y in rows:
            r = y["st"]["r1y"]
            body += (f'<tr{" class=me" if y is x else ""}><td><a href="{p}/hk/stock/{y["c"]}.html">{esc(y["n"][0 if zh else 1])}</a><span>{y["c"]}</span></td>' + cell(y["pe"], cap, x_(y["pe"]) if y["pe"] else T("亏损", "Loss") if y["loss"] else "—")
                     + cell(y["pb"], mb, f'{y["pb"]:.1f}' if y["pb"] else "—") + cell(y["mc"], mm, cash(y["mc"], "HKD", zh).replace("港元", "")) + cell(y["sb"] and y["sb"]["now"], ms, f'{y["sb"]["now"]:.1f}%' if y["sb"] else "—") + f'<td class="{cls(r)}">{pc(r)}</td></tr>')
        H.append(f'<section{"" if ph and not south else " style=padding-top:0"}><h2>{h2}</h2><p class="sub">{T(f"{trade}里市值最接近的几家公司。", f"The companies closest in size within {low}.")}</p><div class="pt n" tabindex="0" role="region" aria-label="{T("同行对比表", "Peer comparison")}"><table><tr><th>{T("公司", "Company")}</th>'
                 f'<th>{T("市盈率（低到高）", "P/E, low to high")}</th><th>{T("市净率", "Price/book")}</th><th>{T("总市值（港元）", "Market value")}</th><th>{T("港股通持股", "Mainland holding")}</th><th>{T("近一年", "1 year")}</th></tr>{body}</table></div>'
                 + (f'<p class="nt">{T("市盈率超过 150 倍的，色条画到头为止。", "Bars stop at a P/E of 150.")}</p>' if any(y["pe"] > 150 for y in pos) else "") + "</section>")

    # ---- results
    q = []
    if last:
        years = {}
        for r in R:
            if r["n"] > 350 and r["cur"] == last["cur"]:
                years[r["e"][:4]] = r
        years = [years[k] for k in sorted(years)][-8:]
        ys = [r for r in years if r["rev"]]
        q = [[r["e"], round(r["rev"] / 1e6, 2), round(r["np"] / 1e6, 2)] for r in ys] if len(ys) >= 3 and len(ys) == len(years) else []
        rows = ([last] if last["n"] <= 350 else []) + years[::-1][:5]
        cu, lab = last["cur"], rep(last, zh)
        n = last["np"]
        h2 = (T(f"{lab}收入 {cash(last['rev'], cu, True)}，净{'赚' if n >= 0 else '亏'} {cash(n, cu, True)}", f"{lab}: revenue {cash(last['rev'], cu, False)}, net {'income' if n >= 0 else 'loss'} {cash(n, cu, False)}") if last["rev"] else
              T(f"{lab}净{'赚' if n >= 0 else '亏'} {cash(n, cu, True)}", f"{lab}: net {'income' if n >= 0 else 'loss'} {cash(n, cu, False)}"))
        gy = last["gy"]
        sub = (T(f"收入比上年同期{'多' if gy >= 0 else '少'} {abs(gy):.0f}%，", f"Revenue {'up' if gy >= 0 else 'down'} {abs(gy):.0f}% on a year earlier. ") if gy is not None and abs(gy) < 1e3 else "") + T(*profit(R)) + T("。", ".")
        f1 = lambda v, k=1: "—" if v is None else f"{v:.{k}f}%".replace("-", "−")  # noqa: E731
        g1 = lambda v: "—" if v is None or abs(v) > 1e3 else pc(v)  # noqa: E731
        num = lambda v: "—" if v is None else f"{v / (1e8 if zh else 1e9):,.{1 if abs(v) >= 1e10 or not zh else 2}f}".replace("-", "−")  # noqa: E731
        gm = any(r["gm"] is not None for r in rows)
        body = "".join(f'<tr><td>{rep(r, zh)}</td><td>{num(r["rev"])}</td><td class="{cls(r["gy"])}">{g1(r["gy"])}</td><td>{num(r["np"])}</td><td class="{cls(r["gp"])}">{g1(r["gp"]) if r["np"] > 0 else "—"}</td>' + (f'<td>{f1(r["gm"])}</td>' if gm else "")
                       + f'<td>{f1(r["roe"]) if r["n"] > 350 else "—"}</td><td>{"—" if r["eps"] is None else f"{r["eps"]:.2f}".replace("-", "−")}</td></tr>' for r in rows)
        u = T("元人民币" if cu == "CNY" else UNIT.get(cu, (cu,))[0], cu)
        H.append(f'<section style="padding-top:0"><div class="hd"><div><h2>{esc(h2)}</h2><p class="sub">{sub}</p></div>' + (f'<div class="lg n"><span><i style="background:var(--violet);height:10px;vertical-align:-1px"></i>{T("全年收入", "Revenue, full years")}</span><span><i style="background:var(--sky);height:10px;vertical-align:-1px"></i>{T("其中净利润", "Of which net income")}</span></div>' if q else "") + "</div>"
                 + (f'<div class="fig"><svg class="c" id="rv" role="img" aria-label="{T("近几年收入与净利润", "Revenue and net income by year")}"></svg></div>' if q else "")
                 + f'<div class="tb n" tabindex="0" role="region" aria-label="{T("业绩表", "Results")}"><table><tr><th>{T("报告期", "Period")}</th><th>{T("收入", "Revenue")}</th><th>{T("同比", "y/y")}</th><th>{T("净利润", "Net income")}</th><th>{T("同比", "y/y")}</th>' + (f'<th>{T("毛利率", "Gross margin")}</th>' if gm else "")
                 + f'<th>{T("净资产收益率", "Return on equity")}</th><th>{T("每股收益", "EPS")}</th></tr>{body}</table></div><p class="nt">' + T(f"收入和净利润的单位是亿{u}，每股收益的单位是{u}。净利润指归属股东的部分。", f"Revenue and net income in billions of {u}, EPS in {u}. Net income is the part belonging to shareholders.") + "</p></section>")

    # ---- dividends
    if dv["y"]:
        ys = sorted(dv["y"], reverse=True)[:6]
        mx = max(dv["y"][k] for k in ys)
        h2 = T(f"过去 12 个月每股派 {px(dv['ttm'])} 港元，股息率 {dv['dy']:.1f}%", f"HK${px(dv['ttm'])} a share over 12 months, a yield of {dv['dy']:.1f}%") if dv["dy"] else T("过去 12 个月没有派息", "No dividend in the past 12 months")
        nxt, mo = dv["next"], dv["more"]
        H.append(f'<section style="padding-top:0"><h2>{h2}</h2><p class="sub">' + (T(f"下一次除息日是 {nxt[0][:4]} 年 {day(nxt[0], True)}，每股 {px(nxt[1])} 港元。", f"Next ex-dividend date: {day(nxt[0], False)}, {nxt[0][:4]}, HK${px(nxt[1])} a share. ") if nxt else "")
                 + (T(f"这 12 个月里除息 {mo[0]} 次，再往前一年是 {mo[1]} 次，所以股息率可能比平时高。", f"It went ex-dividend {mo[0]} times in these 12 months, against {mo[1]} in the year before, so the yield may be higher than usual. ") if mo and dv["dy"] else "")
                 + T("按除息日所在的年份加总，单位是每股港元。", "HK$ a share, by the year of the ex-dividend date.") + '</p><div class="mix n">' + "".join(f'<div><span>{k}{T(" 年至今", " so far") if k == asof[:4] and asof[5:] < "12-20" else T(" 年", "")}</span><i style="width:{dv["y"][k] / mx * 100:.0f}%"></i><b>{px(dv["y"][k])}</b></div>' for k in ys) + "</div></section>")
    H.append(sp.risk(st, nm, T, cls, pc, bn=T("恒生指数", "the Hang Seng"), proxy=("恒生指数用盈富基金（02800）代表。", " The Tracker Fund (2800) stands in for the Hang Seng Index.")))

    # ---- company
    lot = x["lot"]
    P = x["prof"]
    fx = [(T("市值", "Market value"), cash(x["mc"], "HKD", zh)), (T("其中港股部分", "Of which listed in Hong Kong"), cash(x["hmc"], "HKD", zh) if x["hmc"] and x["hmc"] < x["mc"] * .98 else None), (T("市盈率", "P/E"), x_(x["pe"]) if x["pe"] else T("亏损", "Loss") if x["loss"] else None),
          (T("市净率", "Price/book"), f'{x["pb"]:.2f}' if x["pb"] else None), (T("股息率", "Dividend yield"), f'{dv["dy"]:.2f}%' if dv["dy"] else T("过去一年没有", "None")), (T("一手股数", "Shares in a lot"), f"{lot:,}" if lot else None),
          (T("买一手要", "Cost of one lot"), f"HK${lot * price:,.0f}" if lot else None), (T("港股通持股", "Held through Stock Connect"), f"{sb['now']:.1f}%" if sb else None), (T("A股比港股", "A-share against H-share"), pc(ah["p"]) if ah else None),
          (T("上市", "Listed"), listed or None), (T("员工", "Employees"), f'{int(P["EMP_NUM"]):,}' if P.get("EMP_NUM") else None)]
    tags = [f"<span>{esc(sec)}</span>"] + ([f'<span>{T("港股通标的", "On Stock Connect")}</span>'] if x["gt"] else []) + ([f'<span>{T("创业板", "GEM")}</span>'] if P.get("BOARD") == "创业板" else [])
    if zh:
        extra = "；".join(f"{a}：{esc(str(b))}" for a, b in (("全称", P.get("ORG_NAME")), ("英文名", P.get("ORG_EN_ABBR")), ("成立", (P.get("FOUND_DATE") or "")[:10]), ("董事长", P.get("CHAIRMAN"))) if b)
        extra = f"<p>{extra}。</p>" if extra else ""
    else:
        extra = f"<p>Full name: {esc(P['ORG_EN_ABBR'].rstrip('.'))}.</p>" if P.get("ORG_EN_ABBR") else ""
    H.append(f'<section class="light fx"><h2>{T("公司", "Company")}</h2><div><p>{esc(story)}</p>{extra}<div class="tags">{"".join(tags)}</div><dl>' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in fx if b) + "</dl></div></section>")

    # ---- questions
    who, qas = T(f"{nm}（{c}）", f"{nm} ({show})"), []
    if one:
        qas.append((T(f"{who}是做什么的？", f"What does {who} do?"), one))
    if x["pe"] or x["loss"]:
        a = T(f"截至 {asof}，" + (f"{nm}的市盈率（最近 12 个月）是 {x['pe']:.1f} 倍" if x["pe"] else f"{nm}过去 12 个月亏损，没有市盈率"), f"As of {asof}, " + (f"it trades at {x['pe']:.1f} times trailing earnings" if x["pe"] else "it has no trailing P/E because it lost money over the past 12 months"))
        if ph and ph["below"] is not None:
            y = sp.SPAN[lang][ph["span"]]
            a += T(f"，{y}中位数是 {x_(ph['md'])} 倍，{y}里有 {pp(ph['below'])} 的时间比现在低", f"; its median over {y} is {x_(ph['md'])}, and it was lower {pp(ph['below'])} of the time")
        qas.append((T(f"{nm}的市盈率是多少，算高还是低？", f"What is the P/E ratio of {who}?"), a + T("。", ".")))
    qas.append((T(f"{nm}的股息率是多少？", f"Does {who} pay a dividend?"), T(f"过去 12 个月每股派息 {px(dv['ttm'])} 港元，按现价算股息率约 {dv['dy']:.1f}%。", f"Yes: HK${px(dv['ttm'])} a share over the past 12 months, a yield of about {dv['dy']:.1f}%.") if dv["dy"] else T(f"{nm}过去 12 个月没有派息。", "It has not paid a dividend in the past 12 months.")))
    if P.get("SH"):
        qas.append((T(f"港股通能买{nm}吗？", f"Can mainland investors buy {nm} through Stock Connect?"),
                    (T("可以，它在港股通名单里。", "Yes, it is on the Stock Connect list.") if x["gt"] else T("目前不在港股通名单里。", "It is not on the Stock Connect list at present.")) + (T(f"截至 {day(weeks[-1], True)}，内地资金通过港股通持有 {sb['now']:.1f}%。", f" As of {day(weeks[-1], False)} they held {sb['now']:.1f}%.") if sb else "")))
    if lot:
        qas.append((T(f"买一手{nm}要多少钱？", f"How much does one lot of {nm} cost?"), T(f"一手 {lot:,} 股，按收盘价 {px(price)} 港元算，约 {lot * price:,.0f} 港元，不含手续费。", f"One lot is {lot:,} shares, about HK${lot * price:,.0f} at the last close of HK${px(price)}, before fees.")))
    if ah:
        qas.append((T(f"{nm}的 A股和港股差多少？", f"How do the A-share and H-share prices of {nm} compare?"), T(f"A股代码 {ah['a']}，按最新汇率折算，A股比港股{'贵' if ah['p'] >= 0 else '便宜'} {abs(ah['p']):.1f}%。", f"The A-share ({ah['a']}) costs {abs(ah['p']):.1f}% {'more' if ah['p'] >= 0 else 'less'} than the Hong Kong share at the latest exchange rate.")))
    if r1 is not None:
        qas.append((T(f"{nm}过去一年跑赢恒生指数了吗？", f"Did {nm} beat the Hang Seng Index over the past year?"), T(f"{'跑赢了' if r1 > s1 else '没有'}。截至 {asof} 的一年，含股息回报 {pc(r1)}，恒生指数是 {pc(s1)}。", f"{'Yes' if r1 > s1 else 'No'}. In the year to {asof} it returned {pc(r1)} with dividends, against {pc(s1)} for the index.")))
    H.append(f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details{'' if i else ' open'}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>" for i, (a, b) in enumerate(qas)) + "</div></section>")
    H.append(f'<section class="cl"><div class="lk"><a class="go" href="{p}/hk/stock/">{T("全部港股个股", "All Hong Kong stocks")}</a><a class="go" href="{p}/hk/">{T("港股大盘", "Hong Kong market")}</a><a class="go" href="{p}/hk/leaders/">{T("板块龙头", "Sector leaders")}</a><a class="go" href="{p}/hk/ipo/">{T("打新日历", "IPO calendar")}</a>'
             f'<a class="go" href="https://finance.yahoo.com/quote/{c[1:]}.HK" target="_blank" rel="noopener nofollow">Yahoo Finance</a></div><p class="nt">'
             + T(f"数据截至 {asof}，每个交易日收盘后更新。当天走势和报价来自腾讯，历史股价来自雅虎财经，业绩、分红、公司资料和港股通持股来自东方财富。仅供研究参考，不构成投资建议。",
                 f"Data to {asof}, updated after each close. Today's prices from Tencent, price history from Yahoo Finance; results, dividends, company facts and Stock Connect holdings from Eastmoney. For research, not investment advice.") + "</p></section>")

    data = dict(nm=nm, cur="HK$", bn=T("恒生指数", "Hang Seng"), asof=asof, price=price, rg=G, r0=r0, w=st["w"], d=st["d"], mdd=round(st["mdd"], 1), yr=st["years"])
    if ph:
        data.update(pe=ph["v"], md=round(ph["md"], 1), pn=round(ph["now"], 1) if ph["now"] else None)
    if q:
        data.update(q=q, ann=1)
    if south:
        data["sb"] = south
    crumbs = [(T("首页", "Home"), f"{p}/"), (T("港股", "Hong Kong"), f"{p}/hk/"), (T("港股个股", "Hong Kong stocks"), f"{p}/hk/stock/"), (nm, path)]
    ld = seo.ld({"@type": "Corporation", "name": P.get("ORG_EN_ABBR") or x["n"][1] or nm, "alternateName": x["n"][0], "tickerSymbol": c[1:] + ".HK", "url": DOMAIN + path, "description": (one + T("", " ") + story).strip()[:300]}, crumbs, qas, asof)
    ui.page(lang, title, (one + T("", " ") + story).strip()[:155], path, "".join(H), "stock", data, "/hk/stock/", ld, other=None if english else "/hk/stock/")
