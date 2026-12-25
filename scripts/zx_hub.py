"""Market hubs in the new design: /us/ and /a-share/ (called by gen_home.gen_hub); gen_hk.py makes /hk/ in the same look.

Both open on a map of the whole market (area = market value, colour = move). Look and script:
assets/zx/hub.css, hub.js. Everything is read from the data files the tools use.
"""
import json
import os
import re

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
SAME = {"GOOG", "FOX", "NWS"}   # second share class: the first one already carries the whole company


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def _map(rows, secs, zh):
    """rows: (sector, ticker, name, value, day, year, link); sectors largest first."""
    val = {}
    for r in rows:
        val[r[0]] = val.get(r[0], 0) + r[3]
    order = sorted(val, key=lambda s: -val[s])
    tot = sum(r[3] for r in rows)
    day = sum(r[3] * r[4] for r in rows) / tot
    return dict(s=[s if (s in SEC) != zh else secs.get(s, s) for s in order],
                r=[[order.index(r[0]), *r[1:]] for r in sorted(rows, key=lambda r: -r[3])],
                up=sum(r[4] > 0 for r in rows), dn=sum(r[4] < 0 for r in rows), day=round(day, 2), n=len(rows))


def us_map(zh):
    U = load("data/us_stocks.json")
    pages = set(os.listdir(os.path.join(ROOT, "stock")))
    p = "/zh" if zh else ""
    link = lambda t: f"{p}/stock/{t}.html" if t + ".html" in pages else f"{p}/stock/{t}/" if t in pages else f"{p}/stock/list/"  # noqa: E731
    rows = [(r["sec"], r["t"], r["zh"] if zh else r["en"], round(r["mcap"] / 1e9, 1), round(r["chg"], 2), r["r1y"] and round(r["r1y"], 1), link(r["t"]))
            for r in U["rows"] if r.get("mcap") and r.get("chg") is not None and r["t"] not in SAME]
    return _map(rows, SEC, zh), U["asof"]


def a_map(zh):
    F, A = load("data/a_screen.json"), load("data/a_stocks.json")["prof"]
    rows = []
    for r in F["factors"]:
        q = A.get(r["c"]) or {}
        if not r.get("mc") or r.get("chg") is None or not q.get("BOARD_NAME_1LEVEL"):
            continue
        name = r["n"] if zh else EN.get(r["c"]) or re.split(r",|\b(?:Co|Corp|Corporation|Company|Group|Limited|Ltd|Inc|Holdings?)\b", q.get("ORG_NAME_EN") or r["n"])[0].strip() or r["n"]
        rows.append((q["BOARD_NAME_1LEVEL"], r["c"], name.strip(), round(r["mc"] / 1e8), round(r["chg"], 2),
                     None if r.get("r1y") is None else round(r["r1y"], 1), f'/zh/a-share/stock/{r["c"]}.html'))
    rows.sort(key=lambda r: -r[3])
    return _map(rows[:600], IND, zh), F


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


def map_top(zh, p, name, lede, M, note, T):
    return (f'<header class="htop"><div>{crumbs(p, zh, name)}<h1>{name}</h1><p class="sub">{lede}</p></div><div class="hr"><div class="hk3">'
            f'<div><small>{T("市值加权涨跌", "Weighted by value")}</small><b class="n {"up" if M["day"] > 0 else "dn"}">{"+" if M["day"] > 0 else "−"}{abs(M["day"]):.2f}%</b></div>'
            f'<div><small>{T("上涨", "Up")}</small><b class="n">{M["up"]}</b></div><div><small>{T("下跌", "Down")}</small><b class="n">{M["dn"]}</b></div></div>'
            f'<div class="sg" id="sg"><button class="on" data-v="4">{T("今日", "Day")}</button><button data-v="5">{T("近一年", "One year")}</button></div></div></header>'
            f'<div class="tm" id="tm"></div><p class="nt hn">{note}</p>')


def book(gh, zh, T):
    bk = gh.g.BOOK["zh" if zh else "en"]
    t = f"《{bk['title']}》" if zh else bk["title"]
    tag = "meigu30" if zh else "30years"
    return (f'<section class="bk"><a data-book="{tag}" href="{bk["url"]}" target="_blank" rel="noopener"><img src="/assets/{bk["cover"].rsplit("/", 1)[1]}" alt="{gh.esc(t)}" width="250" height="400" loading="lazy"></a>'
            f'<div><h2>{gh.esc(t)}</h2><p>{T("从科网泡沫、2008 年金融危机、量化宽松、新冠熔断到 AI 浪潮，十一篇、三十七章，把美国股市三十年按时间顺序重新走一遍。", "The dot-com bubble, 2008, QE, the Covid crash and the AI boom: three decades of the US stock market, retold in thirty-seven chapters.")}</p>'
            f'<a class="bt" data-book="{tag}" href="{bk["url"]}" target="_blank" rel="noopener">{T("在 Amazon 阅读", "Read on Amazon")}</a></div></section>')


def us_page(gh, zh, p, name, lede, u, us, T):
    M, asof = us_map(zh)
    b = map_top(zh, p, name, lede, M, T(f"{M['n']} 只标普 500 与纳斯达克 100 成分股，面积是市值，颜色是涨跌。收盘数据，{asof}。点方块看个股。",
                                        f"{M['n']} S&amp;P 500 and Nasdaq-100 stocks. Area is market value, colour is the move. Closing prices, {asof}. Pick a tile for the stock."), T)
    import gen_fear
    b += gen_fear.strip(zh, p)
    b += f'<section class="dirs"><h2>{T("美股工具", "US tools")}</h2><div class="hdir">{tools(gh, "us", p, zh, u, us)}</div></section>'
    if us:
        top = us["sectors"][0]["med"]
        rows = "".join(f'<div><span>{gh.esc(x["zh"] if zh else x["en"])}</span><i style="width:{x["med"] / top * 100:.1f}%"></i><b class="n">{x["med"]:.1f}x</b></div>' for x in us["sectors"])
        b += (f'<section class="light two"><div><h2>{T("哪个板块更贵", "Which sector is dearer")}</h2><p class="sub">{T("各板块大盘股的远期市盈率中位数，不含房地产信托。", "Median forward P/E of the large caps in each sector, without REITs.")}</p>'
              f'<a class="go" href="{p}/valuation/">{T("打开估值看板", "Open the valuation dashboard")}</a></div><div class="hb2">{rows}</div></section>')
    return b + book(gh, zh, T), dict(k="us", f=gen_fear.kit(gen_fear.load(), zh), **M)


def a_page(gh, zh, p, name, lede, u, us, T):
    M, F = a_map(zh)
    b = map_top(zh, p, name, lede, M, T(f"市值最大的 {M['n']} 只 A股，按申万一级行业分组，面积是市值，颜色是涨跌。收盘数据，{F['asof']}。点方块看个股。",
                                        f"The {M['n']} largest A-shares by industry. Area is market value, colour is the move. Closing prices, {F['asof']}. Tiles open the stock page (in Chinese)."), T)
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
    return b, dict(k="a", **M)


def render(gh, lang, key, path, name, lede, u, us, ld):
    import zx_ui
    zh, p = lang == "zh", "/zh" if lang == "zh" else ""
    T = lambda a, b: a if zh else b  # noqa: E731
    body, data = {"us": us_page, "ashare": a_page}[key](gh, zh, p, name, lede, u, us, T)
    zx_ui.page(lang, f"{name} - ZX Capital", lede, path, body, "hub", data, current=key, ld=ld,
               **(dict(extra_js=("fear-kit.js",), css=("fear-kit.css",)) if key == "us" else {}))
