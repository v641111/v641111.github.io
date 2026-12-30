"""Market pages /us/ and /a-share/ (called by gen_home.gen_hub); gen_hk.py makes /hk/ in the same look.

The market itself comes first, from data/<us|a>_market.json (market_board.py): indexes, map, sectors, well-known shares,
drawn by mkt_page.py and assets/zx/mkt.js. Then the tools, each with a figure from its own data file (hub.js, hub.css).
"""
import json
import os
import re

import market_board as mb
import mkt_page as mp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEC = {"Information Technology": "信息技术", "Financials": "金融", "Industrials": "工业", "Health Care": "医疗保健", "Consumer Discretionary": "可选消费",
       "Consumer Staples": "必需消费", "Utilities": "公用事业", "Real Estate": "房地产", "Materials": "材料", "Communication Services": "通信服务", "Energy": "能源"}
IND = {"银行": "Banks", "电子": "Electronics", "非银金融": "Brokers & insurers", "通信": "Telecom", "石油石化": "Oil & petrochemicals", "医药生物": "Health care",
       "电力设备": "Power equipment", "食品饮料": "Food & drink", "有色金属": "Metals", "公用事业": "Utilities", "机械设备": "Machinery", "汽车": "Autos",
       "交通运输": "Transport", "计算机": "Computing", "基础化工": "Chemicals", "煤炭": "Coal", "国防军工": "Defence", "家用电器": "Appliances",
       "建筑装饰": "Construction", "农林牧渔": "Farming", "传媒": "Media", "钢铁": "Steel", "建筑材料": "Building materials", "房地产": "Property",
       "商贸零售": "Retail", "轻工制造": "Light industry", "环保": "Environment", "纺织服饰": "Textiles", "社会服务": "Services", "综合": "Conglomerates", "美容护理": "Beauty"}
SCREENS = [("gaoxi", "高股息", "High dividend"), ("roe", "三年高 ROE", "High ROE, three years"), ("mofa", "神奇公式", "Magic formula"), ("graham", "格雷厄姆", "Graham"),
           ("peg", "PEG", "PEG"), ("diwei", "估值低位", "Low against own history"), ("hldb", "红利低波", "Dividend, low volatility")]
EN = {"601398": "ICBC", "601288": "AgBank", "601988": "Bank of China", "601939": "CCB", "601328": "BoCom", "600036": "CMB", "601658": "PSBC", "601166": "Industrial Bank",
      "600519": "Moutai", "000858": "Wuliangye", "601628": "China Life", "601318": "Ping An", "601857": "PetroChina", "600938": "CNOOC", "600028": "Sinopec", "600941": "China Mobile",
      "601728": "China Telecom", "300750": "CATL", "002594": "BYD", "601088": "Shenhua", "688981": "SMIC", "601138": "Foxconn FII", "600900": "Yangtze Power", "601899": "Zijin Mining",
      "688256": "Cambricon", "688041": "Hygon", "000333": "Midea", "002475": "Luxshare", "002371": "NAURA", "600030": "CITIC Sec", "300059": "East Money", "300308": "Innolight"}
SHORT = {"AMD": ("AMD", "AMD"), "MU": ("美光", "Micron"), "PANW": ("派拓网络", "Palo Alto"), "BRK.B": ("伯克希尔", "Berkshire"), "TMUS": ("T-Mobile", "T-Mobile"), "GEV": ("GE Vernova", "GE Vernova"), "LRCX": ("拉姆研究", "Lam Research")}
SAME = {"GOOG", "FOX", "NWS"}   # second share class: the first one already carries the whole company


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def stock_names(m, zh):
    """{code: (name, page)} for every stock on the map."""
    p = "/zh" if zh else ""
    if m == "us":
        pages = set(os.listdir(os.path.join(ROOT, "stock")))
        link = lambda t: f"{p}/stock/{t}.html" if t + ".html" in pages else f"{p}/stock/{t}/" if t in pages else f"{p}/stock/list/"  # noqa: E731
        tail = r",?\s+(?:Inc|Incorporated|Corp|Corporation|Holdings?|plc|Ltd|Co|Company|Technologies|Platforms|ADR)\b\.?|\(.*?\)|-[A-C]$|（.*?）"
        out = {}
        for r in load("data/us_stocks.json")["rows"]:
            n = r["zh"] if zh else r["en"]
            out[r["t"]] = (SHORT[r["t"]][0 if zh else 1] if r["t"] in SHORT else re.sub(tail, "", n).strip() or n, link(r["t"]))
        return out
    A = load("data/a_stocks.json")["prof"]
    out = {}
    for r in load("data/a_screen.json")["factors"]:
        n = r["n"]
        if not zh:
            n = EN.get(r["c"]) or re.split(r",|\b(?:Co|Corp|Corporation|Company|Group|Limited|Ltd|Inc|Holdings?)\b", (A.get(r["c"]) or {}).get("ORG_NAME_EN") or n, flags=re.I)[0].strip() or n
            n = n.title() if n.isupper() and len(n) > 5 else n
        out[r["c"]] = (n.strip(), f'/zh/a-share/stock/{r["c"]}.html')
    return out


def market(m, zh, T):
    """(the market's file, the page's data for mkt.js, names)"""
    d, N, IX = load(f"data/{m}_market.json"), stock_names(m, zh), mb.INDEX[m]
    i = 2 if zh else 3
    names = SEC if m == "us" else IND
    sn = lambda k: k if (m == "us") != zh else names.get(k, k)  # noqa: E731
    st = {c: v for c, v in d["st"].items() if c in N}
    val = {k: sum(v[3] for v in st.values() if v[0] == k) for k in d["sec"]}
    order = sorted(val, key=lambda k: -val[k])
    M = dict(us=dict(k="us", n=T("美股", "US"), on=["spx", "ixic", "dji"], ref="spx", mark="AAPL", tz="America/New_York", open=[570, 965], pe=T("远期市盈率", "Forward P/E")),
             a=dict(k="a", n=T("A股", "China A-share"), on=["sse", "szc", "cyb"], ref="hs300", mark="600519", tz="Asia/Shanghai", open=[555, 905], pe=T("市盈率", "P/E")))[m]
    M |= dict(q={v[1]: k for k, v in IX.items() if v[1]}, w=T("按市值加权", "Weighted by market value"), lines=f"/data/{m}_lines.json")
    if m == "us":
        M["b"] = dict(k="mag7", c=mb.MAG7)
    L = set(load(f"data/{m}_lines.json")["c"])
    D = dict(m=M, asof=d["asof"], ver=d["updated"], ix={k: dict(n=IX[k][i], **d["ix"][k]) for k in IX if k in d["ix"]},
             sec=[[k, sn(k), d["sec"][k]["pe"], d["sec"][k]["r"] if d["sec"][k]["n"] > 2 else None] for k in order],
             s={c: [order.index(v[0]), N[c][0], v[1], v[2], v[3], v[3], v[4], v[5], v[6], v[7], N[c][1]] for c, v in sorted(st.items(), key=lambda x: -x[1][3])},
             cards=[c for c in mb.CARDS[m] if c in st and c in L], sets=[x[2] for x in mb.SETS[m]])
    groups = [(sn(k), [(c, N[c][0]) for c in D["s"] if c in L and st[c][0] == k]) for k in order]
    return D, [(all(c in st and c in L for c in x[2]) and x[0 if zh else 1]) for x in mb.SETS[m]], [x for x in groups if x[1]]


def head(m, zh, p, name, D, note):
    return mp.top(zh, crumbs(p, zh, name), name, [(k, D["ix"][k]["n"], D["ix"][k]["p"], D["ix"][k]["chg"]) for k in D["m"]["on"]], note)


def facts(key, zh, u, us):
    """One figure per tool, from its own data file: {path: (figure, what it is)}."""
    T = lambda a, b: a if zh else b  # noqa: E731
    out = {}
    if key == "us":
        s, n = load("us-stock/data.json"), len(load("data/us_stocks.json")["rows"])
        out = {"/valuation/": (f'{us["med"]:.1f}x', T("远期市盈率中位数", "median forward P/E")) if us else None,
               "/us/after-hours/": ("", T("标普 500，相对收盘", "S&P 500 since the close")),
               "/us-stock/": (str(len(s["recent"])), T("个信号，最近 5 个交易日", "signals in five trading days")),
               "/stock/list/": (str(n), T("只股票", "stocks"))}
    if key == "ashare":
        N, c = load("data/newfunds.json"), load("data/cb.json")
        mo = N["months"][-2]
        eq = N["size"][mo]["active"] + N["size"][mo]["index"]
        out = {"/a-share/stock/": (f'{len(load("data/a_stocks.json")["codes"]):,}', T("只个股页面", "stock pages")),
               "/a-share/futures/": (f'{load("data/ixf/meta.json")["ic"]:+.1f}%'.replace("-", "−"), T("IC 贴水折合一年", "IC discount, a year")),
               "/a-share/unlock/": (T(f'{u["fwd"] / 1e4:.2f} 万亿', f'¥{u["fwd"] / 1e4:.2f}tn') if u else "", T("未来 12 个月解禁", "unlocking in 12 months")),
               "/a-share/new-funds/": (T(f"{eq:.0f} 亿", f"¥{eq / 10:.0f}bn"), T(f"{int(mo[5:])} 月权益类新发", f"equity raised, {mo}")),
               "/cb/": (str(len(c["bonds"])), T("只在市转债", "bonds listed"))}
    return {k: v for k, v in out.items() if v}


def tools(gh, key, p, zh, u, us):
    F = facts(key, zh, u, us)
    h = ""
    for x in gh.MARKETS[key][2]:
        name, desc = gh.TOOLS[x]["zh" if zh else "en"]
        v = F.get(x)
        fig = f'<span class="fg"{" id=ahv" if x == "/us/after-hours/" else ""}><b class="n">{v[0]}</b><small>{v[1]}</small></span>' if v else ""
        chip = gh.fresh_chip(x, zh)
        if gh.TOOLS[x].get("src") in ("/data/a_stocks.json", "/data/us_stocks.json", "/data/market.json"):   # large files: the date is known here
            t = load(gh.TOOLS[x]["src"][1:])["fetched_utc"]
            chip = f'<span class="fr" data-t="{t}" data-stale="{gh.TOOLS[x]["stale"]}"></span>'
        h += (f'<a href="{gh.href(x, p)}"{"" if x.startswith("/") else " target=_blank rel=noopener"}><h3>{gh.esc(name)}</h3>{fig}'
              f'<p>{gh.esc(desc)}</p>{chip}</a>')
    return h


def crumbs(p, zh, name):
    return f'<div class="bc"><a href="{p}/">{"首页" if zh else "Home"}</a> <span>/</span> <span>{name}</span></div>'


def book(gh, zh, T):
    bk = gh.g.BOOK["zh" if zh else "en"]
    t = f"《{bk['title']}》" if zh else bk["title"]
    tag = "meigu30" if zh else "30years"
    return (f'<section class="bk"><a data-book="{tag}" href="{bk["url"]}" target="_blank" rel="noopener"><img src="/assets/{bk["cover"].rsplit("/", 1)[1]}" alt="{gh.esc(t)}" width="250" height="400" loading="lazy"></a>'
            f'<div><h2>{gh.esc(t)}</h2><p>{T("从科网泡沫、2008 年金融危机、量化宽松、新冠熔断到 AI 浪潮，十一篇、三十七章，把美国股市三十年按时间顺序重新走一遍。", "The dot-com bubble, 2008, QE, the Covid crash and the AI boom: three decades of the US stock market, retold in thirty-seven chapters.")}</p>'
            f'<a class="bt" data-book="{tag}" href="{bk["url"]}" target="_blank" rel="noopener">{T("在 Amazon 阅读", "Read on Amazon")}</a></div></section>')


def us_page(gh, zh, p, name, u, us, T):
    import gen_fear
    D, sets, groups = market("us", zh, T)
    ix, n = D["ix"], len(D["s"])
    y = lambda k: mp.pc(ix[k]["r"][3])  # noqa: E731
    best = max(ix, key=lambda k: ix[k]["r"][3])
    b = head("us", zh, p, name, D, T(f"{n} 只标普 500 与纳斯达克 100 成分股，面积是市值，颜色是涨跌。点方块看个股。", f"{n} S&amp;P 500 and Nasdaq-100 stocks. Area is market value, colour is the move. Pick a tile for the stock."))
    b += gen_fear.strip(zh, p)
    b += mp.indexes(zh, T(f"今年到现在，标普 500 {y('spx')}，纳斯达克 {y('ixic')}，科技七姐妹合起来 {y('mag7')}。涨得最多的是{ix[best]['n']}，{y(best)}。",
                          f"This year the S&amp;P 500 is {y('spx')}, the Nasdaq {y('ixic')} and the Magnificent 7 together {y('mag7')}. The best of these is {ix[best]['n']}, {y(best)}."))
    b += mp.sectors(zh, T("十一个标准行业，按市值加权。市盈率是行业内盈利公司远期市盈率的中位数。点表头排序。", "The eleven standard sectors, weighted by market value. P/E is the median forward P/E of the profitable companies. Click a heading to sort."),
                    mp.leaders(zh, f"{p}/us/leaders/") + f'<a class="go" href="{p}/valuation/">{T("打开估值看板", "Open the valuation dashboard")}</a>')
    b += mp.shares(zh, sets, groups)
    try:
        sc = load("data/us_screen.json")["top"]
    except (OSError, KeyError, ValueError):
        sc = []
    if sc:
        k = 0 if zh else 1
        b += (f'<section class="light"><h2><a href="{p}/us/screens/">{T("八个选股策略，各选出多少只", "Eight stock screens, and how many pass")}</a></h2><p class="sub">'
              + T("每个交易日收盘后重算，下面是排在前面的三只。", "Worked out again after every trading day; the first three of each are shown.") + '</p><div class="scr">'
              + "".join(f'<a href="{p}/us/screens/{x["id"]}.html"><b class="n">{x["n"]}</b><h3>{x["name"][k]}</h3><p>{gh.esc(T("、", ", ").join(x["top"][k]))}</p></a>' for x in sc) + "</div></section>")
    b += f'<section class="dirs"><h2>{T("美股工具", "US tools")}</h2><div class="hdir">{tools(gh, "us", p, zh, u, us)}</div></section>'
    src = T("行情来自腾讯，历史收盘价来自雅虎财经。涨跌不含分红，七姐妹按市值加权。仅供参考，不构成投资建议。", "Quotes from Tencent, closing prices from Yahoo Finance. Moves exclude dividends; the Magnificent 7 are weighted by market value. For information only, not investment advice.")
    return b + f'<section class="src"><p class="nt">{src}</p></section>' + book(gh, zh, T), dict(f=gen_fear.kit(gen_fear.load(), zh), **D)


def a_page(gh, zh, p, name, u, us, T):
    F = load("data/a_screen.json")
    D, sets, groups = market("a", zh, T)
    ix, n = D["ix"], len(D["s"])
    y = lambda k: mp.pc(ix[k]["r"][3])  # noqa: E731
    best, worst = (f(ix, key=lambda k: ix[k]["r"][3]) for f in (max, min))
    b = head("a", zh, p, name, D, T(f"市值最大的 {n} 只 A股，按申万一级行业分组，面积是市值，颜色是涨跌。点方块看个股。", f"The {n} largest A-shares by industry. Area is market value, colour is the move. Tiles open the stock page (in Chinese)."))
    b += mp.indexes(zh, T(f"今年到现在，上证指数 {y('sse')}，沪深 300 {y('hs300')}。八个指数里最好的是{ix[best]['n']}，{y(best)}，最差的是{ix[worst]['n']}，{y(worst)}。",
                          f"This year the SSE Composite is {y('sse')} and the CSI 300 {y('hs300')}. Of the eight, the best is {ix[best]['n']}, {y(best)}, and the worst {ix[worst]['n']}, {y(worst)}."))
    b += mp.sectors(zh, T(f"申万一级行业，按市值加权，只算市值最大的 {n} 只；不足 3 只的行业不列。市盈率是盈利公司的中位数，过半亏损的不列。点表头排序。", f"Shenwan level-one industries, weighted by market value, from the {n} largest stocks; those with fewer than three are left out. P/E is the median of the profitable ones. Click a heading to sort."), mp.leaders(zh, "/zh/a-share/leaders/"))
    b += mp.shares(zh, sets, groups)
    b += f'<section class="dirs"><h2>{T("A股工具", "China tools")}</h2><div class="hdir">{tools(gh, "ashare", p, zh, u, us)}</div></section>'
    if u:
        mx = max(u["vals"])
        yi = lambda v: T(f"{v:,.0f} 亿", f"¥{v / 10:,.0f}bn")  # noqa: E731
        cols = "".join(f'<a href="{p}/a-share/unlock/" class="{"pk" if i == u["peak"] else ""}" title="{m} · {yi(v)}"><b class="n">{yi(v)}</b><i style="height:{v / mx * 100:.1f}%"></i>'
                       f'<small>{T(f"{int(m[5:])} 月", m[2:])}</small></a>' for i, (m, v) in enumerate(zip(u["months"], u["vals"])))
        pk = u["months"][u["peak"]]
        b += (f'<section class="ulk"><div class="hd"><div><h2>{T("未来一年的解禁", "Lock-ups ending in the next year")}</h2><p class="sub">'
              + T(f"未来 12 个月合计 {u['fwd'] / 1e4:.2f} 万亿元，最集中的是 {int(pk[:4])} 年 {int(pk[5:])} 月。", f"¥{u['fwd'] / 1e4:.2f} trillion over twelve months, heaviest in {pk}.")
              + f'</p></div><a class="go" href="{p}/a-share/unlock/">{T("打开解禁日历", "Open the calendar")}</a></div><div class="cols">{cols}</div></section>')
    sc = "".join(f'<a href="/zh/a-share/stock/{k}.html"><b class="n">{F["counts"][k]}</b><h3>{a if zh else e}</h3>' + (f'<p>{"、".join(F["top"][k])}</p>' if zh else "") + "</a>"
                 for k, a, e in SCREENS if k in F.get("counts", {}))
    b += (f'<section class="light"><h2>{T("七个经典选股策略，今天选出多少只", "Seven classic screens, and how many pass today")}</h2><p class="sub">'
          + T("按最新财报每日重算，下面是排在前面的三只。", "Recomputed daily from the latest filings. The lists are in Chinese.") + f'</p><div class="scr">{sc}</div></section>')
    src = T("行情和市值来自腾讯，个股历史价格按前复权计算，指数不含分红。仅供参考，不构成投资建议。", "Quotes, values and prices from Tencent. Past share prices are adjusted for dividends and splits; the indexes exclude dividends. For information only, not investment advice.")
    return b + f'<section class="src"><p class="nt">{src}</p></section>', D


TITLE = {"us": ("美股大盘", "US Stock Market", "美股大盘：标普 500、纳斯达克走势，板块涨跌与科技七姐妹对比 | 珍兴资本", "US stock market today: S&P 500, Nasdaq, sectors, Magnificent 7 | ZX Capital",
                "标普 500、纳斯达克、道琼斯和费城半导体走势，五百多只美股热力图，11 个板块从一天到一年的涨跌和市盈率，英伟达、苹果、特斯拉等明星股对比，以及珍兴恐慌指数。",
                "The S&P 500, Nasdaq, Dow and semiconductor indexes, a map of 500 stocks, 11 sectors from one day to one year, Nvidia, Apple and Tesla side by side, and a fear index."),
         "ashare": ("A股大盘", "China A-share Market", "A股大盘：上证指数、创业板走势，行业涨跌与茅台、宁德时代对比 | 珍兴资本", "China A-share market today: SSE Composite, ChiNext, industries | ZX Capital",
                    "上证指数、创业板指、科创 50、沪深 300 和中证红利走势，600 只 A股热力图，申万行业从一天到一年的涨跌和市盈率，茅台、宁德时代、长鑫科技等明星股对比，附解禁和选股策略。",
                    "The SSE Composite, ChiNext, STAR 50 and CSI 300, a map of 600 A-shares, industries from one day to one year, Moutai, CATL and CXMT side by side.")}


def render(gh, lang, key, path, name, lede, u, us, ld):
    import zx_ui
    zh, p = lang == "zh", "/zh" if lang == "zh" else ""
    T = lambda a, b: a if zh else b  # noqa: E731
    t = TITLE[key]
    name, title, desc = T(*t[:2]), T(*t[2:4]), T(*t[4:])
    body, data = {"us": us_page, "ashare": a_page}[key](gh, zh, p, name, u, us, T)
    ld = {**ld, "name": name, "description": desc}
    zx_ui.page(lang, title, desc, path, body, "mkt", data, current=key, ld=ld, share="chart",
               extra_js=(*(["fear-kit.js"] if key == "us" else []), "hub.js"), css=("hub.css", *(["fear-kit.css"] if key == "us" else [])))
