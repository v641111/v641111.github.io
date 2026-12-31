# -*- coding: utf-8 -*-
"""/hk/ and /zh/hk/: the Hong Kong market: indexes, a map of 150 shares, sectors, well-known shares, Southbound money.

    python scripts/hk_market.py    refreshes data/hk_market.json and data/hk_lines.json
    python scripts/gen_hk.py       writes the two pages (offline)

New listings have their own pages (/hk/ipo/ and the rest); here they are only linked. Look and script: scripts/mkt_page.py,
assets/zx/mkt.css, mkt.js and hub.css, shared with /us/ and /a-share/.
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_hk"]
import gen_home as gh  # noqa: E402
import hk_market as hm  # noqa: E402
import mkt_page as mp  # noqa: E402
import seo  # noqa: E402
import zx_hub  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, URL = "https://zxcapitalgroup.com", "/hk/"
SEC = {"net": ("互联网平台", "Internet"), "ai": ("AI 与机器人", "AI and robots"), "chip": ("半导体与硬件", "Chips and hardware"), "car": ("汽车与电池", "Cars and batteries"),
       "cons": ("消费", "Consumer"), "game": ("博彩与酒店", "Casinos and hotels"), "med": ("医药", "Health care"), "bank": ("银行", "Banks"), "ins": ("保险与券商", "Insurers and brokers"),
       "prop": ("地产", "Property"), "tel": ("电信与公用", "Telecom and utilities"), "oil": ("石油与煤炭", "Oil and coal"), "metal": ("有色与黄金", "Metals and gold"), "ind": ("工业与物流", "Industry and logistics")}
INDEX = {"hsi": ("恒生指数", "Hang Seng"), "hstech": ("恒生科技", "Hang Seng Tech"), "hscei": ("国企指数", "China Enterprises"),
         "fin": ("恒生金融", "HS Finance"), "util": ("恒生公用", "HS Utilities"), "prop": ("恒生地产", "HS Properties"), "comm": ("恒生工商", "HS Commerce")}
CARDS = ["00700", "09988", "02513", "00100", "03690", "01810", "09618", "01211", "03750", "00981", "09992", "00388"]
SETS = [("互联网龙头", "Internet leaders", ["00700", "09988", "03690", "09618"]), ("大模型双雄", "Two model makers", ["02513", "00100"]), ("造车", "Car makers", ["01211", "02015", "09868", "09863"]),
        ("芯片与硬件", "Chips, hardware", ["00981", "01347", "01810", "00992"]), ("新消费", "New consumer", ["09992", "02097", "06181"]), ("金融", "Finance", ["00005", "00939", "01299", "00388"])]


pc = mp.pc


def build(lang, d, hk):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    i = 0 if zh else 1
    p = "/zh" if zh else ""
    path = p + URL
    en = {c: n for m in hm.SEC.values() for c, n in m.items()}
    nm = lambda c: d["st"][c]["n"] if zh else en[c]  # noqa: E731
    name = T("港股大盘", "Hong Kong Market")
    ix, st = d["ix"], d["st"]
    title = T("港股大盘：恒生指数、恒生科技走势，板块涨跌与腾讯、阿里、智谱、MiniMax 对比 | 珍兴资本", "Hong Kong market today: Hang Seng, tech index, sectors, Tencent, Alibaba | ZX Capital")
    desc = T(f"恒生指数、恒生科技和国企指数走势，{len(st)} 只港股热力图，14 个板块从一天到一年的涨跌，腾讯、阿里、智谱、MiniMax 等明星股对比，以及南向资金每天的净买入。",
             f"The Hang Seng, tech and China Enterprises indexes, a map of {len(st)} shares, 14 sectors from one day to one year, Tencent, Alibaba, Zhipu and MiniMax side by side.")

    # ---- the market now: three indexes, then the map
    H = [mp.top(zh, zx_hub.crumbs(p, zh, name), name, [(k, INDEX[k][i], ix[k]["p"], ix[k]["chg"]) for k in ("hsi", "hstech", "hscei") if k in ix],
                T("面积是在港股上市部分的市值，颜色是涨跌。点一只股票，打开它的页面。", "Area is the value of the Hong Kong listed shares, colour is the move. Tiles open the page of the share."))]

    # ---- the indexes over time
    y = lambda k: ix[k]["r"][3]  # noqa: E731
    best = max((k for k in ("fin", "util", "prop", "comm") if k in ix), key=y)
    say = T(f"今年到现在，恒生指数 {pc(y('hsi'))}，恒生科技 {pc(y('hstech'))}，比一年高点低 {abs(ix['hstech']['hi']):.0f}%。四个分类指数里最好的是{INDEX[best][0][2:]}，{pc(y(best))}。",
            f"This year the Hang Seng is {pc(y('hsi'))} and the tech index {pc(y('hstech'))}, {abs(ix['hstech']['hi']):.0f}% off its one-year high. The best of the four sub-indexes is {INDEX[best][1][3:]}, {pc(y(best))}.") if "hstech" in ix else ""
    H.append(mp.indexes(zh, say))
    H.append(mp.sectors(zh, T("板块由本站按主营业务划分，每组 5 到 17 只，按港股市值加权。市盈率是组内盈利公司的中位数，过半亏损的不列。点表头排序。", "Sectors are our own grouping by main business, 5 to 17 shares each, weighted by value listed in Hong Kong. P/E is the median of the profitable ones, left out where most lose money. Click a heading to sort."), mp.leaders(zh, f"{p}/hk/leaders/") + f'<a class="go" href="{p}/hk/stock/">{T("全部港股个股", "All Hong Kong stocks")}</a>'))
    H.append(mp.shares(zh, [all(c in st for c in x[2]) and x[i] for x in SETS], [(SEC[k][i], [(c, nm(c)) for c in m if c in st]) for k, m in hm.SEC.items()]))

    # ---- mainland money
    sb = d.get("sb")
    if sb:
        v, dd = sb["v"], sb["d"]
        amt = lambda x: T(f"{abs(x):,.0f} 亿港元" if abs(x) >= 10 else f"{abs(x):.1f} 亿港元", f"HK${abs(x) / 10:,.1f}bn")  # noqa: E731
        act = lambda x: T("净买入 " if x >= 0 else "净卖出 ", "net bought " if x >= 0 else "net sold ") + amt(x)  # noqa: E731
        ytd = sum(x for a, x in zip(dd, v) if a[:4] == dd[-1][:4])
        md = T(f"{int(dd[-1][5:7])} 月 {int(dd[-1][8:])} 日", datetime.date.fromisoformat(dd[-1]).strftime("%b %d").replace(" 0", " "))
        H.append(f'<section class="light"><h2 id="bh">{T("南向资金", "Southbound money")}</h2><p class="sub">'
                 + T(f"内地资金通过港股通，{md}{act(v[-1])}，近 20 个交易日{act(sum(v[-20:]))}，今年累计{act(ytd)}。", f"Mainland investors, through Stock Connect, {act(v[-1])} on {md}, {act(sum(v[-20:]))} over 20 trading days and {act(ytd)} this year.")
                 + f'</p><div class="cts"><div class="lgd"><span><i class="u"></i>{T("净买入", "Net buying")}</span><span><i class="d"></i>{T("净卖出", "Net selling")}</span></div><div class="sg" id="br"><button class="on" data-v="60">{T("60 天", "60 days")}</button><button data-v="250">{T("一年", "One year")}</button></div></div>'
                 f'<svg class="pl" id="bp" role="img" aria-label="{T("南向资金每日净买入", "Daily net buying")}"></svg><h3 class="t3">{T(f"{md}成交最活跃的几只", f"Most active shares, {md}")}</h3><div class="sbt" id="bt"></div>'
                 f'<p class="nt">{T("只含沪、深两路当天公布的十大成交活跃股。", "Only the ten most active shares published for each of the Shanghai and Shenzhen routes.")}</p></section>')

    # ---- new listings and the other tools
    tl = "".join(f'<a href="{g.loc(u, p)}"><h3>{T(*n)}</h3>{f}<p>{T(*x)}</p></a>' for u, n, x, f in (
        ("/hk/ipo/", ("打新日历", "IPO calendar"), ("正在招股的新股、孖展倍数和入场费，近三个月新股的超购和首日表现。", "What is open, margin demand and entry cost, and how the last three months of listings traded."),
         f'<span class="fg"><b class="n" id="ipn">—</b><small>{T("只正在招股", "open now")}</small></span>'),
        ("/hk/ipo-odds/", ("新股中签率预测", "Allotment odds"), ("一手、甲尾、乙头分别有多大机会，和官方配发结果对比。", "The chance of a lot at three order sizes, checked against official results."), ""),
        ("/hk/ipo-grey/", ("新股暗盘", "Grey market"), ("上市前一晚的暗盘价，和首日表现对比。", "Prices the evening before listing, against the first day."), ""),
        ("/calculator/hk-ipo/", ("打新资金分配", "Plan your money"), ("几只新股同时招股时，资金怎么分。", "How to split your money when several books are open."), ""),
        ("/hk/bank-cards/", ("香港银行卡", "Bank cards (Chinese)"), ("15 家银行的开户条件、月费和在内地的用法。", "Fifteen banks: opening an account, monthly fees, use in the mainland."), "")))
    H.append(f'<section class="dirs"><h2>{T("打新和开户", "New listings and accounts")}</h2><div class="hdir">{tl}</div></section>'
             f'<section class="src"><p class="nt">{T("行情和市值来自腾讯，历史收盘价来自雅虎财经，恒生科技历史和南向资金来自东方财富。涨跌不含分红。仅供参考，不构成投资建议。", "Quotes and market values from Tencent, closing prices from Yahoo Finance, Hang Seng Tech history and Southbound figures from Eastmoney. Moves exclude dividends. For information only, not investment advice.")}</p></section>')

    page = lambda c: next((f"{q}/hk/stock/{c}.html" for q in (p, "/zh") if os.path.exists(os.path.join(ROOT, *f"{q}/hk/stock/{c}.html".strip("/").split("/")))), None)  # noqa: E731
    order = list(hm.SEC)
    M = dict(k="hk", n=T("港股", "Hong Kong"), on=["hsi", "hstech", "hscei"], ref="hsi", q=dict(hkHSI="hsi", hkHSTECH="hstech", hkHSCEI="hscei"), mark="00700", tz="Asia/Hong_Kong", open=[560, 975],
             w=T("按港股市值加权", "Weighted by value listed in Hong Kong"), pe=T("市盈率", "P/E"), lines="/data/hk_lines.json")
    D = dict(m=M, asof=d["asof"], ix={k: dict(n=INDEX[k][i], **{a: b for a, b in v.items()}) for k in INDEX if (v := ix.get(k))}, sec=[[k, SEC[k][i], d["sec"][k]["pe"], d["sec"][k]["r"]] for k in order],
             s={c: [order.index(k), nm(c), v["p"], v["chg"], v["mc"], v["tm"], v["pe"], v["r"], v["hi"], v.get("sl"), u] for k, m in hm.SEC.items() for c in m if (v := st.get(c)) for u in [page(c)]},
             cards=[c for c in CARDS if c in st], sets=[x[2] for x in SETS], ver=d["updated"],
             sb=sb and dict(d=sb["d"], v=sb["v"], td=sb["td"], top=[[c, (en.get(c) or c) if not zh else hm.NAME.get(c) or hm.name(n), v, x] for c, n, v, x in sb["top"]]),
             ipo=[[str(r["_close"] or ""), str(r["_list"] or "")] for r in (hk or {}).get("rows", [])])
    ld = seo.ld({"@type": "Dataset", "name": title, "description": desc, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (name, path)], [], datetime.date.today().isoformat())
    zx_ui.page(lang, title, desc, path, "".join(H), "mkt", D, current="/hk/", ld=ld, css=("hub.css",), share="chart")


def main():
    g.OUT = ROOT
    with open(hm.FILE, encoding="utf-8") as f:
        d = json.load(f)
    hk = gh.hk_facts(datetime.datetime.now(hm.HK).date())
    for lang in ("en", "zh"):
        build(lang, d, hk)
    print("wrote /hk/ and /zh/hk/:", len(d["st"]), "shares,", d["asof"])


if __name__ == "__main__":
    main()
