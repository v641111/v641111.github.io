"""Classic stock screens over the A-share pages: /zh/a-share/stock/<key>.html.

    python scripts/gen_a_screens.py            # fetch the latest data, write pages
    python scripts/gen_a_screens.py --offline  # rebuild from data/a_screen.json

Universe: every stock that has a page under /zh/a-share/stock/ (the 1,000
largest A-shares plus those with a convertible bond or a near lockup; see
gen_a_stocks.py), minus ST and delisting names.

Inputs, all from Eastmoney's data centre (reachable from GitHub Actions):
  RPT_VALUEANALYSIS_DET  today's price, market value, PE TTM, PB, industry
  RPT_LICO_FN_CPD        the last five annual reports and this year's interim
                         reports: ROE, profit and revenue growth, EPS,
                         operating cash flow per share, dividend plan
Each stock page also carries its own weekly price and PE history (the "hd"
JSON block), which gives the 5-year PE percentile, one-year return and
one-year volatility without another request.

Dividend yield here is trailing: the cash dividend in the latest annual plan
plus any interim plans announced after it, divided by today's price.

gen_a_stocks.py calls run() with the data it has just downloaded (it fetches
the extra interim periods for this), so the screens refresh with the pages and
cost no extra requests. Run this file directly only to rebuild by hand. Chinese only, like the rest of /a-share/.
"""
import datetime
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_a_screens"]
import gen_a_stocks as A  # noqa: E402
import gen_cb as cb  # noqa: E402
import gen_us_stocks as us  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
gh, g, esc = A.gh, A.g, A.esc

DATA = os.path.join(ROOT, "data", "a_screen.json")
STOCKS = os.path.join(ROOT, "data", "a_stocks.json")
DOMAIN = "https://zxcapitalgroup.com"
BASE = "/zh/a-share/stock/"
FIN = re.compile(r"银行|保险|证券|多元金融|信托|期货")


# ---------------------------------------------------------------- data
def dps_of(plan):
    """Cash dividend per share from a plan such as '10派2.8元(含税)' or '10送3转2派1元'."""
    if not plan:
        return 0.0
    m = re.search(r"10[^派]{0,12}派\s*([\d.]+)\s*元", plan)
    return float(m.group(1)) / 10 if m else 0.0


def periods(today):
    """Five year-ends, plus this year's interim reports that are at least a month old."""
    y = today.year
    ends = [f"{y - k}-12-31" for k in range(1, 6)]
    cut = (today - datetime.timedelta(days=30)).isoformat()
    mids = [d for d in (f"{y}-03-31", f"{y}-06-30", f"{y}-09-30") if d <= cut]
    return ends + mids


def weekly_stats(h):
    """From a page's weekly history: one-year return and annualised one-year volatility."""
    if not h or len(h.get("p") or []) < 54:
        return None, None
    p = [x for x in h["p"][-53:] if x]
    if len(p) < 50:
        return None, None
    r = [p[i] / p[i - 1] - 1 for i in range(1, len(p))]
    return (p[-1] / p[0] - 1) * 100, statistics.pstdev(r) * (52 ** 0.5) * 100


def factors(asof, V, R, codes, today):
    """One row of screening inputs per stock."""
    out = []
    for c in codes:
        v = V.get(c)
        if not v:
            continue
        name = v["SECURITY_NAME_ABBR"]
        if "ST" in name.upper() or "退" in name:
            continue
        rep = R.get(c, {})
        years = sorted((d for d in rep if d.endswith("12-31")), reverse=True)
        if not years:
            continue
        yr = years[0]
        last3 = years[:3]
        interim = sorted(d for d in rep if not d.endswith("12-31") and d > yr)
        latest = interim[-1] if interim else yr
        a, q = rep[yr], rep[latest]
        p = A.num(v["CLOSE_PRICE"])
        if not p:
            continue
        dps = dps_of(a.get("ASSIGNDSCRPT")) + sum(dps_of(rep[d].get("ASSIGNDSCRPT")) for d in interim)
        paid = 0
        for d in years[:5]:
            if dps_of(rep[d].get("ASSIGNDSCRPT")) > 0:
                paid += 1
            else:
                break
        months = int(latest[5:7])
        roe_q = A.num(q.get("WEIGHTAVG_ROE"))
        eps = A.num(a.get("BASIC_EPS"))
        ocf = A.num(a.get("MGJYXJJE"))
        h = A.old_hist(c)
        r1y, vol = weekly_stats(h)
        pe = A.num(v["PE_TTM"])
        out.append(dict(
            c=c, n=name, ind=v.get("BOARD_NAME") or "", p=p, mc=A.num(v["TOTAL_MARKET_CAP"]),
            pe=pe, pb=A.num(v["PB_MRQ"]), yr=yr[:4], q=latest,
            roe=[A.num(rep[d].get("WEIGHTAVG_ROE")) for d in last3],
            np_pos=[(A.num(rep[d].get("PARENT_NETPROFIT")) or 0) > 0 for d in last3],
            roe_q=roe_q, roe_qa=(roe_q * 12 / months if roe_q is not None and latest != yr else roe_q),
            g_y=A.num(a.get("SJLTZ")), g_q=A.num(q.get("SJLTZ")), rev_q=A.num(q.get("YSTZ")),
            eps=eps, ocf=ocf, dps=round(dps, 4), dy=(dps / p * 100 if dps else 0.0), paid=paid,
            payout=(dps / eps * 100 if eps and eps > 0 and dps else None),
            pep=A.pctl(h["e"], pe) if h else None, r1y=r1y, vol=vol))
    return out


# ---------------------------------------------------------------- screens
def ok(x, *keys):
    return all(x.get(k) is not None for k in keys)


def s_gaoxi(F):
    xs = [x for x in F if x["dy"] >= 4 and x["paid"] >= 5 and x["roe"][0] is not None and x["roe"][0] >= 8
          and x["ocf"] is not None and x["ocf"] >= x["dps"] and (x["payout"] or 999) <= 100]
    return sorted(xs, key=lambda x: -x["dy"])


def s_roe(F):
    xs = [x for x in F if len(x["roe"]) == 3 and all(r is not None and r >= 15 for r in x["roe"])
          and (x["roe_qa"] is None or x["roe_qa"] >= 12) and (x["pe"] or 0) > 0]
    return sorted(xs, key=lambda x: -sum(x["roe"]))


def s_mofa(F, n=30):
    xs = [x for x in F if not FIN.search(x["ind"]) and (x["pe"] or 0) > 0 and x["roe"][0] is not None
          and x["roe"][0] > 0 and (x["mc"] or 0) >= 5e9]
    by_roe = {x["c"]: i for i, x in enumerate(sorted(xs, key=lambda x: -x["roe"][0]))}
    by_ey = {x["c"]: i for i, x in enumerate(sorted(xs, key=lambda x: x["pe"]))}
    for x in xs:
        x["mf"] = by_roe[x["c"]] + by_ey[x["c"]] + 2
    return sorted(xs, key=lambda x: (x["mf"], x["pe"]))[:n]


def s_graham(F):
    xs = [x for x in F if 0 < (x["pe"] or 0) <= 15 and 0 < (x["pb"] or 0) <= 1.5 and x["pe"] * x["pb"] <= 22.5
          and len(x["np_pos"]) == 3 and all(x["np_pos"]) and x["paid"] >= 1]
    return sorted(xs, key=lambda x: x["pe"] * x["pb"])


def s_peg(F):
    xs = [x for x in F if ok(x, "g_y", "g_q", "rev_q") and x["g_y"] >= 15 and 20 <= x["g_q"] <= 100
          and x["rev_q"] >= 10 and 0 < (x["pe"] or 0) <= 40]
    for x in xs:
        x["peg"] = x["pe"] / x["g_q"]
    return sorted((x for x in xs if x["peg"] < 1), key=lambda x: x["peg"])


def s_diwei(F):
    xs = [x for x in F if x["pep"] is not None and x["pep"] <= 20 and (x["pe"] or 0) > 0
          and x["roe"][0] is not None and x["roe"][0] >= 10 and (x["g_q"] is None or x["g_q"] >= -10)]
    return sorted(xs, key=lambda x: x["pep"])


def s_hldb(F, n=30):
    xs = [x for x in F if x["dy"] >= 3 and x["paid"] >= 3 and x["vol"] is not None]
    return sorted(xs, key=lambda x: x["vol"])[:n]


STRATS = [
    ("gaoxi", "高股息", "高股息策略", s_gaoxi,
     "股息率（近 12 个月）≥ 4% · 连续 5 年分红 · 最近年报 ROE ≥ 8% · 每股经营现金流 ≥ 每股分红 · 分红率 ≤ 100%",
     ["name", "ind", "p", "dy", "paid", "payout", "roe0", "pe", "r1y"],
     "买分红稳定、股息率高的公司，靠现金分红拿回报，股价不涨也有收益。要求连续五年分红、赚的钱够分（分红率不超过 100%）、"
     "经营现金流盖得住分红，是为了排除一次性高分红和借钱分红。",
     "股息率高有时是因为股价跌得多，周期股在景气顶点的分红也不可持续。看一下近一年涨跌和所在行业；分红按最近一次方案算，"
     "下一年未必一样。"),
    ("roe", "三年高ROE", "连续三年高 ROE", s_roe,
     "最近 3 个年报 ROE 都 ≥ 15% · 最新一期年化 ROE ≥ 12% · 盈利（PE > 0）",
     ["name", "ind", "roe2", "roe1", "roe0", "roeq", "pe", "pb", "dy"],
     "净资产收益率（ROE）长期保持在 15% 以上，说明公司用股东的钱赚钱的能力持续很强，巴菲特和很多价值投资者都把它当作好生意的第一道门槛。"
     "加一条最新一期的年化 ROE，是为了剔掉今年已经明显走弱的公司。",
     "高 ROE 可能来自高负债（尤其是地产链和部分金融股），也可能已经充分反映在估值里。同时看市盈率和市净率，别为好公司付太贵的价格。"),
    ("mofa", "神奇公式", "神奇公式", s_mofa,
     "剔除金融股 · 市值 ≥ 50 亿 · 按 ROE 排名 + 按盈利收益率（1/PE）排名 · 两项名次相加取前 30",
     ["rank", "name", "ind", "roe0", "pe", "ey", "mc", "r1y"],
     "格林布拉特在《股市稳赚》里提出：同时挑“好公司”（资本回报高）和“便宜”（盈利收益率高），两项排名相加，买综合名次最靠前的一篮子，"
     "持有一年后换仓。这里用 ROE 代替原文的资本回报率。",
     "公式单年跑输大盘很常见，原书也强调要坚持三到五年才看得出效果。一次性收益会让某年的 ROE 和市盈率失真，入选前看一眼利润构成。"),
    ("graham", "格雷厄姆", "格雷厄姆低估值", s_graham,
     "市盈率 0–15 · 市净率 ≤ 1.5 · 市盈率 × 市净率 ≤ 22.5 · 近 3 年都盈利 · 最近年报有分红",
     ["name", "ind", "pe", "pb", "pepb", "dy", "roe0", "r1y"],
     "本杰明·格雷厄姆在《聪明的投资者》里给防御型投资者的标准：市盈率不超过 15、市净率不超过 1.5，或者两者乘积不超过 22.5，"
     "并且连续盈利、持续分红。按乘积从低到高排。",
     "这份名单会被银行、钢铁、煤炭、建筑这类低估值行业占满，它们便宜有行业原因。低估值能提供安全边际，但不保证会涨回去。"),
    ("peg", "PEG 成长", "PEG 合理价成长", s_peg,
     "最近年报净利增速 ≥ 15% · 最新一期净利增速 20%–100% · 营收增速 ≥ 10% · 市盈率 0–40 · PEG < 1",
     ["name", "ind", "pe", "gq", "revq", "peg", "roe0", "r1y"],
     "彼得·林奇的 PEG = 市盈率 ÷ 盈利增速。PEG 小于 1，说明市场给的估值低于它的成长速度。这里用最新一期的累计净利同比增速，"
     "并要求营收也在增长，排除只靠降本或一次性收益撑起的利润。",
     "增速会回落，PEG 是用当下的增速去推未来。增速超过 100% 的已经剔除（多半是低基数），但 20%–100% 里仍有不少是从亏损边缘反弹。"),
    ("diwei", "估值低位", "估值处于历史低位", s_diwei,
     "市盈率在近 5 年的分位 ≤ 20% · 最近年报 ROE ≥ 10% · 最新一期净利增速 ≥ -10% · 盈利",
     ["name", "ind", "pe", "pep", "pb", "roe0", "gq", "r1y"],
     "同一家公司和自己的过去比：市盈率比近五年 80% 以上的时间都低，同时公司还在稳定赚钱、利润没有大幅下滑。"
     "这类股票常常是被市场情绪或行业逆风压低的好公司。",
     "估值低位也可能是新常态，行业见顶后估值中枢会长期下移。分位是按每周的市盈率算的，亏损周不计入。"),
    ("hldb", "红利低波", "红利低波", s_hldb,
     "股息率（近 12 个月）≥ 3% · 连续 3 年分红 · 按近 1 年周波动率从低到高取前 30",
     ["rank", "name", "ind", "dy", "vol", "paid", "pe", "r1y"],
     "红利低波是 A股指数化投资里很常见的做法（中证红利低波指数就是这个思路）：在高分红的公司里挑股价最稳的一批。"
     "分红提供现金回报，低波动让持有体验更好，回撤通常比大盘小。",
     "低波动股在牛市里往往跑输；名单里银行、公用事业和交通运输的占比会很高，行业集中。波动率是过去一年的，不代表未来。"),
]

COLS = {  # key: (header, numeric?)
    "rank": "#", "name": "公司", "ind": "行业", "p": "股价", "dy": "股息率", "paid": "连续分红",
    "payout": "分红率", "roe0": "ROE", "roe1": "ROE", "roe2": "ROE", "roeq": "最新年化ROE", "pe": "市盈率",
    "pb": "市净率", "pepb": "PE×PB", "ey": "盈利收益率", "mc": "总市值", "r1y": "近1年", "gq": "净利增速",
    "revq": "营收增速", "peg": "PEG", "pep": "PE 5年分位", "vol": "年化波动",
}


def head(k, x0):
    if k in ("roe0", "roe1", "roe2"):
        i = int(k[-1])
        return f'{int(x0["yr"]) - i} ROE' if x0 else "ROE"
    if k in ("gq", "revq"):
        return COLS[k] + (f'（{x0["q"][:7]}）' if x0 else "")
    return COLS[k]


def cell(k, x, i):
    def td(txt, v, c=""):
        v = "" if v is None else (round(v, 4) if isinstance(v, float) else v)
        return f'<td data-v="{v}" class="{c}">{txt}</td>'
    roe = x["roe"]
    if k == "rank":
        return td(str(i), i)
    if k == "name":
        return (f'<td class="nm" data-v="{esc(x["n"])}"><a class="bn" href="{BASE}{x["c"]}.html">{esc(x["n"])}</a>'
                f'<span class="cd">{x["c"]}</span></td>')
    if k == "ind":
        return f'<td class="mut" data-v="{esc(x["ind"])}">{esc(x["ind"] or "—")}</td>'
    if k == "p":
        return td(f'{x["p"]:.2f}', x["p"])
    if k == "dy":
        return td(f'{x["dy"]:.2f}%' if x["dy"] else "—", x["dy"] or None)
    if k == "paid":
        return td(f'{x["paid"]} 年' + ("+" if x["paid"] >= 5 else ""), x["paid"])
    if k == "payout":
        return td(A.pc(x["payout"], 0, False), x["payout"])
    if k in ("roe0", "roe1", "roe2"):
        j = int(k[-1])
        v = roe[j] if j < len(roe) else None
        return td(A.pc(v, 1, False), v)
    if k == "roeq":
        return td(A.pc(x["roe_qa"], 1, False), x["roe_qa"])
    if k == "pe":
        return td(A.xx(x["pe"]), x["pe"] if (x["pe"] or 0) > 0 else None)
    if k == "pb":
        return td(A.xx(x["pb"], 2), x["pb"])
    if k == "pepb":
        v = x["pe"] * x["pb"]
        return td(f"{v:.1f}", v)
    if k == "ey":
        v = 100 / x["pe"]
        return td(f"{v:.1f}%", v)
    if k == "mc":
        return td(A.yi(x["mc"]), x["mc"])
    if k == "r1y":
        return td(A.pc(x["r1y"]), x["r1y"], A.cls(x["r1y"]))
    if k == "gq":
        return td(A.pc(x["g_q"]), x["g_q"], A.cls(x["g_q"]))
    if k == "revq":
        return td(A.pc(x["rev_q"]), x["rev_q"], A.cls(x["rev_q"]))
    if k == "peg":
        return td(f'{x["peg"]:.2f}', x["peg"])
    if k == "pep":
        return td(f'{x["pep"]:.0f}%', x["pep"])
    if k == "vol":
        return td(f'{x["vol"]:.1f}%', x["vol"])
    raise KeyError(k)


def table(rows, cols):
    x0 = rows[0] if rows else None
    th = "".join(f'<th data-k="{i}" class="{"nm" if k == "name" else ""}">{head(k, x0)}</th>' for i, k in enumerate(cols))
    body = "".join("<tr>" + "".join(cell(k, x, i + 1) for k in cols) + "</tr>" for i, x in enumerate(rows))
    if not rows:
        body = f'<tr><td colspan="{len(cols)}" class="empty">今天没有符合条件的股票。</td></tr>'
    return f'<div class="cbt" style="max-height:none"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


# ---------------------------------------------------------------- pages
CSS = (".as-lead{color:#94a3b8;font-size:13.5px;line-height:1.85;margin:-6px 0 18px;max-width:900px}"
       ".asg{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px;margin:0 0 30px}"
       ".asg a{display:block;border:1px solid #1c2433;border-radius:14px;padding:16px 18px;background:#0b0f16;color:inherit;transition:border-color .15s}"
       ".asg a:hover{border-color:#334155}"
       ".asg .t{display:flex;justify-content:space-between;align-items:baseline;gap:10px}"
       ".asg b{color:#f1f5f9;font-size:15px}.asg em{font-style:normal;font-family:'Space Mono',monospace;color:#00dc82;font-size:13px}"
       ".asg p{color:#94a3b8;font-size:12.5px;line-height:1.7;margin:8px 0 0}"
       ".asg .ex{color:#64748b;font-size:12px;margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}")


def subnav(cur, counts):
    items = [("", "全部个股", None)] + [(s[0], s[1], counts.get(s[0])) for s in STRATS]
    out = []
    for k, label, n in items:
        href = BASE + (f"{k}.html" if k else "")
        cnt = f"<span>{n}</span>" if n is not None else ""
        out.append(f'<a href="{href}" class="{"on" if k == cur else ""}">{label}{cnt}</a>')
    return '<nav class="cbnav">' + "".join(out) + "</nav>"


def nav_from_file(cur=""):
    """The strategy bar for the list page, from the last run's counts (gen_a_stocks.py calls this)."""
    try:
        d = json.load(open(DATA, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return subnav(cur, d.get("counts", {})) + cards(d)


def cards(d):
    """Strategy cards for the list page: count and the top three names."""
    out = '<div class="asg">'
    for s in STRATS:
        k = s[0]
        top = d.get("top", {}).get(k, [])
        ex = "、".join(top[:3]) if top else "今天没有符合条件的股票"
        out += (f'<a href="{BASE}{k}.html"><div class="t"><b>{s[2]}</b><em>{d["counts"].get(k, 0)} 只</em></div>'
                f'<p>{esc(s[4])}</p><div class="ex">{esc(ex)}</div></a>')
    return out + "</div>"


def page(s, rows, counts, asof, yr):
    key, short, full, _f, rules, cols, how, warn = s
    path = f"{BASE}{key}.html"
    n = len(rows)
    title = f"A股{full}选股：今日 {n} 只，每个交易日更新 | 珍兴资本"
    lede = f"今天符合条件的 A股有 {n} 只（按 {asof} 收盘价和最新财报计算）。{how}"
    h = gh.shell("zh", title, lede[:150], path, "/a-share/stock/")
    h = re.sub(r'<link rel="alternate" hreflang="(?:en|x-default)"[^>]*>\n?', "", h)
    h = h.replace("</head>", f"<style>{cb.CB_CSS}{us.CSS}{CSS}</style></head>")
    h += '<div class="hx cb us">'
    h += ('<header class="hub-h"><div class="bc" style="margin:0"><a href="/zh/">首页</a> <span>/</span> '
          f'<a href="/zh/a-share/">A股</a> <span>/</span> <a href="{BASE}">A股个股</a> <span>/</span> <span>{esc(full)}</span></div>'
          f'<h1>{esc(full)}</h1><p>今天符合条件的有 {n} 只。</p>'
          f'<div class="meta"><b>{asof} 收盘</b> · 财报截至 {yr} 年报及之后的季报 · 东方财富数据中心 · 每个交易日更新</div></header>')
    h += subnav(key, counts)
    h += '<div class="rules">' + "".join(f"<span>{esc(r)}</span>" for r in rules.split(" · ")) + "</div>"
    h += (f'<div class="two"><div><h3>怎么用</h3><p>{esc(how)}</p></div>'
          f'<div class="warn"><h3>要注意</h3><p>{esc(warn)}</p></div></div>')
    h += table(rows, cols)
    h += ('<p class="src">股息率 = 最近一个年报的现金分红方案加上之后公布的中期分红，除以最新收盘价。ROE 为加权平均净资产收益率；'
          '“最新年化ROE”把季报的累计 ROE 按月份折成全年。净利增速为归母净利润同比。PE 分位、近 1 年涨跌和波动率按每周收盘计算。'
          '名称带 ST 的股票不参与筛选。筛选条件是经典方法的简化版，只是候选名单，不构成投资建议；交易前请以公司公告和交易所行情为准。</p></div>')
    h = gh.close(h, "zh", seo.ld({"@type": "Dataset", "name": f"A股{full}选股", "description": lede, "url": DOMAIN + path},
                                 [("首页", "/zh/"), ("A股", "/zh/a-share/"), ("A股个股", BASE), (full, path)], (), asof))
    h = h.replace("</body>", f"<script>{cb.CB_JS}</script></body>")
    g.page(path.lstrip("/"), h)


def patch_list(counts, d):
    """Refresh the strategy bar on the list page without rebuilding it."""
    f = os.path.join(ROOT, "zh", "a-share", "stock", "index.html")
    if not os.path.exists(f):
        return
    s = open(f, encoding="utf-8").read()
    block = subnav("", counts) + cards(d)
    new, n = re.subn(r'<!--screens-->.*?<!--/screens-->', f"<!--screens-->{block}<!--/screens-->", s, flags=re.S)
    if n:
        open(f, "w", encoding="utf-8").write(new)


def sitemap():
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    add = []
    for st in STRATS:
        loc = f"{DOMAIN}{BASE}{st[0]}.html"
        if loc not in s:
            add.append(f"  <url><loc>{loc}</loc><changefreq>daily</changefreq><priority>0.8</priority></url>")
    if add:
        s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
        open(p, "w", encoding="utf-8").write(s)


def build(asof, F):
    res = {s[0]: s[3](F) for s in STRATS}
    counts = {k: len(v) for k, v in res.items()}
    yr = max((x["yr"] for x in F), default="")
    d = dict(asof=asof, counts=counts, top={k: [x["n"] for x in v[:3]] for k, v in res.items()})
    for s in STRATS:
        page(s, res[s[0]], counts, asof, yr)
    return res, d


def run(asof, V, R, codes, today, write_list=False):
    F = factors(asof, V, R, codes, today)
    if len(F) < 500:
        raise RuntimeError(f"only {len(F)} stocks with data; keeping the old screens")
    res, d = build(asof, F)
    d["factors"] = F
    d["fetched_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    json.dump(d, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if write_list:
        patch_list(d["counts"], d)
    sitemap()
    print(f"A-share screens ({asof}, {len(F)} stocks): " + ", ".join(f"{s[1]} {d['counts'][s[0]]}" for s in STRATS))


def main():
    """Standalone run (normally gen_a_stocks.py calls run() with its own downloads)."""
    g.OUT = ROOT
    today = datetime.datetime.now(A.CN).date()
    if "--offline" in sys.argv:
        d = json.load(open(DATA, encoding="utf-8"))
        res, d2 = build(d["asof"], d["factors"])
        patch_list(d2["counts"], d2)
        return
    codes = json.load(open(STOCKS, encoding="utf-8"))["codes"]
    asof, V = A.latest_valuation()
    A.log(f"valuation {asof}: {len(V)} stocks")
    R = A.results(periods(today))
    A.log(f"results for {len(R)} stocks")
    run(asof, V, R, codes, today, write_list=True)


if __name__ == "__main__":
    main()
