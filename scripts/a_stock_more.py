# -*- coding: utf-8 -*-
"""What the A-share pages say before the charts: is it dear, what does it pay,
is profit growing, what is coming up. Plus the dividend record and where the
last years' price move came from.

fetch() downloads, for the whole market and in about a minute (Eastmoney data centre):
  RPT_SHAREBONUS_DET        every cash dividend since five year-ends ago, with ex-dates
  RPT_PUBLIC_BS_APPOIN      the day each company has booked for its next report
  RPT_PUBLIC_OP_NEWPREDICT  profit forecasts the companies themselves published
  RPT_HOLDERNUMLATEST       number of shareholders
Only the dividends matter to more than one line; if any of them fails the page
is written without it. Every sentence is picked by fixed rules from the numbers;
none of them says buy or sell.
"""
import concurrent.futures as cf
import datetime
import re

import zx_ui as ui

esc = ui.esc


# ---------------------------------------------------------------- data
def next_reports(today):
    """[(period end, plain name, legal deadline)]: the report due now and the one after it."""
    y, m = today.year, today.month
    if m <= 4:
        return [(f"{y - 1}-12-31", "年报", f"{y}-04-30"), (f"{y}-03-31", "一季报", f"{y}-04-30")]
    if m <= 8:
        return [(f"{y}-06-30", "中报", f"{y}-08-31"), (f"{y}-09-30", "三季报", f"{y}-10-31")]
    if m <= 10:
        return [(f"{y}-09-30", "三季报", f"{y}-10-31"), (f"{y}-12-31", "年报", f"{y + 1}-04-30")]
    return [(f"{y}-12-31", "年报", f"{y + 1}-04-30")]


def year_ago(today):
    """The same period last year of the two newest interim reports there can be."""
    y = today.year
    ends = [d for k in (y, y - 1) for d in (f"{k}-09-30", f"{k}-06-30", f"{k}-03-31") if d < today.isoformat()][:2]
    return [f"{int(d[:4]) - 1}{d[4:]}" for d in ends]


def fetch(A, today):
    """{'div': {code: [row]}, 'due': {code: (name, day, booked?)}, 'fc': {code: row}, 'hold': {code: row}}"""
    due = next_reports(today)
    ends = [f"{today.year - k}-12-31" for k in range(5, -1, -1)]
    cols = "SECURITY_CODE,REPORT_DATE,PRETAX_BONUS_RMB,EX_DIVIDEND_DATE,ASSIGN_PROGRESS,TOTAL_SHARES,PLAN_NOTICE_DATE"
    jobs = {("div", b): ("RPT_SHAREBONUS_DET", f"(REPORT_DATE>'{a}')(REPORT_DATE<='{b}')", cols) for a, b in zip(ends, ends[1:])}
    jobs[("div", ends[0])] = ("RPT_SHAREBONUS_DET", f"(REPORT_DATE='{ends[0]}')", cols)
    for d, _, _ in due:
        jobs[("due", d)] = ("RPT_PUBLIC_BS_APPOIN", f"(REPORT_DATE='{d}')", "SECURITY_CODE,APPOINT_PUBLISH_DATE,ACTUAL_PUBLISH_DATE")
    jobs[("fc", due[0][0])] = ("RPT_PUBLIC_OP_NEWPREDICT", f"(REPORT_DATE='{due[0][0]}')",
                               "SECURITY_CODE,NOTICE_DATE,PREDICT_FINANCE,PREDICT_AMT_LOWER,PREDICT_AMT_UPPER,PREDICT_TYPE,IS_LATEST")
    jobs[("hold", "")] = ("RPT_HOLDERNUMLATEST", "(HOLDER_NUM>0)", "SECURITY_CODE,HOLDER_NUM,HOLDER_NUM_RATIO,END_DATE,PRE_END_DATE")
    for d in year_ago(today):
        jobs[("prev", d)] = ("RPT_LICO_FN_CPD", f"(REPORTDATE='{d}')", "SECURITY_CODE,PARENT_NETPROFIT")
    got = {}
    with cf.ThreadPoolExecutor(5) as ex:
        fs = {k: ex.submit(A.em, *v) for k, v in jobs.items()}
        for k, f in fs.items():
            try:
                got[k] = f.result()
            except Exception as e:  # noqa: BLE001
                print(f"::warning::{k[0]} {k[1]} not available: {str(e)[:80]}")
    out = dict(div={}, due={}, fc={}, hold={}, prev={}, today=today.isoformat())
    for (k, d), rows in got.items():
        for r in rows if k == "prev" else []:
            out["prev"][(r["SECURITY_CODE"], d)] = r.get("PARENT_NETPROFIT")
    if all(k in got for k in jobs if k[0] == "div"):
        for k, rows in got.items():
            for r in rows if k[0] == "div" else []:
                if (r.get("PRETAX_BONUS_RMB") or 0) > 0 and not re.search("取消|否决|未通过", r.get("ASSIGN_PROGRESS") or ""):
                    out["div"].setdefault(r["SECURITY_CODE"], []).append(
                        dict(d=r["REPORT_DATE"][:10], x=r["PRETAX_BONUS_RMB"] / 10, ex=(r.get("EX_DIVIDEND_DATE") or "")[:10], sh=r.get("TOTAL_SHARES")))
    for d, nm, _ in reversed(due):                       # the nearest report is written last and wins
        for r in got.get(("due", d), []):
            if not r.get("ACTUAL_PUBLISH_DATE") and (r.get("APPOINT_PUBLISH_DATE") or "")[:10] >= today.isoformat():
                out["due"][r["SECURITY_CODE"]] = (nm, r["APPOINT_PUBLISH_DATE"][:10], True)
            elif r.get("ACTUAL_PUBLISH_DATE") and d == due[0][0] and len(due) == 1:
                out["due"][r["SECURITY_CODE"]] = None
    out["last"] = (due[0][1], due[0][2], False)
    out["done"] = [r["SECURITY_CODE"] for r in got.get(("due", due[0][0]), []) if r.get("ACTUAL_PUBLISH_DATE")]
    if len(due) > 1:
        out["last2"] = (due[1][1], due[1][2], False)
    for r in got.get(("fc", due[0][0]), []):
        if r.get("IS_LATEST") == "T" and r.get("PREDICT_FINANCE") in ("净利润", "归属于上市公司股东的净利润") and r.get("PREDICT_AMT_LOWER") is not None:
            out["fc"][r["SECURITY_CODE"]] = dict(lo=r["PREDICT_AMT_LOWER"], hi=r.get("PREDICT_AMT_UPPER") or r["PREDICT_AMT_LOWER"], nm=due[0][1], d=due[0][0])
    for r in got.get(("hold", ""), []):
        out["hold"][r["SECURITY_CODE"]] = dict(n=r["HOLDER_NUM"], g=r.get("HOLDER_NUM_RATIO"), d=(r.get("END_DATE") or "")[:10])
    return out


def due_of(X, c):
    """The next report of one company: (name, day, booked?) or None."""
    if c in X["due"]:
        return X["due"][c]
    return X.get("last2") if c in X.get("done", ()) else X.get("last")


def was_loss(X, c, d, res):
    """Did the company lose money in the same period a year before the report of day d?"""
    p = f"{int(d[:4]) - 1}{d[4:]}"
    v = (res.get(p) or {}).get("PARENT_NETPROFIT") if d.endswith("12-31") else X["prev"].get((c, p))
    return v is not None and v < 0


def by_year(X, c, res, A):
    """Dividend record by financial year, newest first."""
    ys = {}
    for r in X["div"].get(c, []):
        y = ys.setdefault(r["d"][:4], dict(y=r["d"][:4], dps=0, cash=0, ex=[], full=False))
        y["dps"] += r["x"]
        y["cash"] += r["x"] * (r["sh"] or 0)
        y["full"] = y["full"] or r["d"].endswith("12-31")
        y["ex"].append(r["ex"])
    for k, y in ys.items():
        rep = res.get(f"{k}-12-31")
        np_ = A.num(rep.get("PARENT_NETPROFIT")) if rep else None
        y["np"] = np_
        y["pay"] = y["cash"] / np_ * 100 if np_ and np_ > 0 and y["cash"] else None
        y["ex"].sort()
    return [ys[k] for k in sorted(ys, reverse=True)]


def streak(ys, res):
    """Years in a row with a dividend, counted back from the last annual report."""
    ends = sorted((d[:4] for d in res if d.endswith("12-31")), reverse=True)
    have, n = {y["y"] for y in ys}, 0
    for y in ends[:5]:
        if y not in have:
            break
        n += 1
    return n, len(ends[:5])


# ---------------------------------------------------------------- words
def md(s, today=None):
    y = "" if not today or s[:4] == today[:4] else f"{s[:4]} 年 " if int(s[:4]) != int(today[:4]) + 1 else "明年 "
    return f"{y}{int(s[5:7])} 月 {int(s[8:10])} 日"


def money(v):
    """Per-share cash: as many decimals as the plan has, at least two."""
    s = f"{v:.4f}".rstrip("0")
    return s + "0" * max(0, 2 - len(s.split(".")[1]))


def _share(r):
    """A lockup's size against the float."""
    return "不到 0.1%" if r < .001 else f"{r:.1f} 倍" if r >= 2 else f"{r * 100:.{1 if r < .1 else 0}f}%"


def answers(c, name, x, X, A):
    """Four (question, short answer, reason). x holds the page's own numbers."""
    yi, wan, num = A.yi, A.wan, A.num
    today, yrs, out = X["today"], x["yrs"], []
    pe, pp, bp = x["pe"], x["pe_p"], x["pb_p"]
    # dear or cheap, against its own past and against its peers
    peer = f"，同行中位数 {x['peer']:.1f} 倍" if x.get("peer") else ""
    if pe and pe > 0 and pp is not None:
        big = (f"接近{yrs}里最便宜" if pp < 10 else f"比{yrs}里多数时候便宜" if pp < 40 else f"在{yrs}的中间位置" if pp <= 60 else
               f"比{yrs}里多数时候贵" if pp <= 90 else f"接近{yrs}里最贵")
        why = f"市盈率 {pe:.1f} 倍，自己的中位数 {x['med']:.1f} 倍{peer}。"
        if pp < 30 and bp is not None and bp > 70:
            why += "市净率却在高位，要留意利润是不是正处在高点。"
        elif pp > 70 and bp is not None and bp < 30:
            why += "市净率却在低位，利润可能正处在低点。"
    elif pe is not None and pe <= 0 and x["pb"] and x["pb"] < 0:
        big, why = "亏损中，净资产为负", "市盈率和市净率都用不上。"
    elif pe is not None and pe <= 0 and x["pb"]:
        big = ("亏损中，市净率在低位" if bp < 30 else "亏损中，市净率在高位" if bp > 70 else "亏损中，市净率居中") if bp is not None else f"亏损中，市净率 {x['pb']:.2f} 倍"
        why = "过去 12 个月亏损，市盈率用不上。" + (f"市净率 {x['pb']:.2f} 倍，{yrs}里 {bp:.0f}% 的时间不高于现在。" if bp is not None else "")
    elif pe and pe > 0:
        big, why = f"市盈率 {pe:.1f} 倍", (f"同行中位数 {x['peer']:.1f} 倍。" if x.get("peer") else "") + "历史还短，没法和自己的过去比。"
    else:
        big = None
    if big:
        out.append(("现在贵不贵", big, why))
    # dividends
    ys, dy, (n, of) = x["ys"], x["dy"], x["streak"]
    paid = sorted((r for r in X["div"].get(c, []) if r["ex"] and r["ex"] <= today), key=lambda r: r["ex"])
    ahead = sorted((r for r in X["div"].get(c, []) if r["ex"] > today), key=lambda r: r["ex"])
    if dy:
        why = (f"至少连续 {n} 年分红" if n >= 5 else f"连续 {n} 年分红" if n >= 2 else "")
        r = ahead[0] if ahead else paid[-1] if paid else None
        if r:
            why += ("，" if why else "") + f"{'下一次' if ahead else '最近一次'}每股 {money(r['x'])} 元，{md(r['ex'], today) if r['ex'] >= today[:4] else r['ex'][:4] + ' 年 ' + md(r['ex'])}除息"
        out.append(("分红多少", f"股息率 {dy:.1f}%" if dy >= .95 else f"股息率 {dy:.2f}%", why + "。" if why else "按最近一次年报的分红和现价计算。"))
    elif X["div"]:
        out.append(("分红多少", "最近一次年报没有分红", f"上一次是 {ys[0]['y']} 年度{'' if ys[0]['full'] else '的中期分红'}，每股 {money(ys[0]['dps'])} 元。" if ys else f"最近 {of} 个年度都没有分过现金。" if of >= 2 else "上市以来还没有分过现金。"))
    # profit
    last, rep = x["last"], x["rep"]
    np_, g1, g2 = (num(last.get(k)) for k in ("PARENT_NETPROFIT", "YSTZ", "SJLTZ")) if last else (None, None, None)
    if np_ is not None:
        if np_ < 0:
            big = f"亏损 {yi(-np_)}元"
            why = f"{rep}" + ("，比上年同期亏得少" if g2 and g2 > 0 else "，比上年同期更差" if g2 and g2 < 0 else "")
        elif x["was_loss"]:
            big, why = "扭亏为盈", f"{rep}净赚 {yi(np_)}元，上年同期亏损"
        elif g2 is None:
            big, why = f"净赚 {yi(np_)}元", rep
        else:
            k = f"{abs(g2):.{1 if abs(g2) < 1 else 0}f}%"
            big = "利润和上年差不多" if abs(g2) < 3 else "利润成倍增长" if g2 >= 200 else f"利润增长 {k}" if g2 > 0 else f"利润下降 {k}"
            why = f"{rep}净赚 {yi(np_)}元"
        if g1 is not None and abs(g1) < 1000:
            why += f"，收入{'增长' if g1 >= 0 else '下降'} {abs(g1):.{1 if abs(g1) < 1 else 0}f}%"
        fc = X["fc"].get(c)
        if fc and fc["d"] > x["rep_d"]:
            lo, hi = sorted((fc["lo"], fc["hi"]))
            r = f"{yi(lo)}元" if abs(hi - lo) < 1e4 else f"{yi(lo)}至 {yi(hi)}元"
            why += f"。公司预计{'全年' if fc['nm'] == '年报' else fc['nm'] + '期内'}" + (f"净赚 {r}" if lo >= 0 else f"亏损 {yi(-hi)}至 {yi(-lo)}元" if hi < 0 and hi - lo >= 1e4 else f"亏损 {yi(-lo)}元" if hi < 0 else "盈亏在零附近")
        out.append(("业绩好不好", big, why + "。"))
    # what is coming
    d = due_of(X, c)
    rpt = "" if not d else f"{d[0]}预约在 {md(d[1], today)}公布。" if d[2] else f"{d[0]}最晚 {md(d[1], today)}公布。"
    if x["lift"]:
        l0 = x["lift"][0]
        r = num(l0.get("FREE_RATIO"))
        cap = wan(l0.get("LIFT_MARKET_CAP"))
        big_ = max(x["lift"], key=lambda q: num(q.get("FREE_RATIO")) or 0)
        rb = num(big_.get("FREE_RATIO")) or 0
        more_ = f"更大的一次在 {md(big_['FREE_DATE'][:10], today)}，相当于 {_share(rb)}。" if rb >= .05 and rb > 2 * (r or 0) else ""
        out.append(("接下来有什么事", f"{md(l0['FREE_DATE'][:10], today)}解禁" + (f" {yi(cap)}元" if cap else ""),
                    (f"相当于现有流通股的 {_share(r)}。" if r else "") + more_ + rpt))
    else:
        out.append(("接下来有什么事", "一年内没有解禁", rpt))
    # no gap between two Chinese characters where a date or a share starts with a word
    return [tuple(re.sub(r"(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])", "", s) for s in a) for a in out]


def strip(ans, picks):
    h = "".join(f"<div><h2>{esc(a)}</h2><p>{esc(b)}</p><span>{esc(w)}</span></div>" for a, b, w in ans)
    if picks:
        h += '<p class="ins">今天也入选：' + "".join(f'<a href="/zh/a-share/stock/{k}.html">{esc(t)}</a>' for k, t in picks) + "</p>"
    return f'<div class="an">{h}</div>'


# ---------------------------------------------------------------- sections
def dividends(ys, dy, n, A):
    """Table of the dividend record."""
    ys = [y for y in ys if y["dps"] > 0][:6]
    if not ys:
        return ""
    h2 = (f"至少连续 {n} 年分红" if n >= 5 else f"连续 {n} 年分红" if n >= 2 else "分红记录") + (f"，现在股息率 {dy:.{1 if dy >= .95 else 2}f}%" if dy else "，最近一次年报没有分")
    f = next((y for y in ys if y["pay"] and y["full"]), None)
    sub = ""
    if f:
        sub = f"{f['y']} 年度每赚 100 元，拿出约 {f['pay']:.0f} 元分红。"
        sub += "分的比当年赚的还多，这个水平很难一直保持。" if f["pay"] > 100 else "大部分利润都分掉了，留下来扩张的不多。" if f["pay"] >= 70 else "大部分利润留在了公司里。" if f["pay"] < 25 else ""
    a, b = max(y["dps"] for y in ys), max(y["cash"] for y in ys) or 1
    cell = lambda v, m, t: f'<td><div><i style="width:{max(1, min(100, v / m * 100)) if v else 0:.0f}%"></i><span>{t}</span></div></td>'  # noqa: E731
    body = "".join(f'<tr><td>{y["y"]} 年度{"" if y["full"] else "（中期）"}</td>' + cell(y["dps"], a, money(y["dps"]) + " 元") + cell(y["cash"], b, A.yi(y["cash"]) + "元" if y["cash"] else "—")
                   + cell(y["pay"], 100, f'{y["pay"]:.0f}%' if y["pay"] else "—") + f'<td>{"、".join(e or "待定" for e in y["ex"])}</td></tr>' for y in ys)
    return (f'<section style="padding-top:0"><h2>{h2}</h2>' + (f'<p class="sub">{sub}</p>' if sub else "") + '<div class="pt dv n" tabindex="0" role="region" aria-label="分红记录"><table>'
            f'<tr><th>年度</th><th>每股分红（税前）</th><th>分红总额</th><th>占当年净利润</th><th>除息日</th></tr>{body}</table></div>'
            '<p class="nt">股息率 =（最近一次年报的分红 + 之后的中期分红）÷ 现价。分红总额按总股本估算。送股、转增以后，前后年份的每股分红不能直接比。</p></section>')


def source(name, h, pe, yrs, A):
    """Splits the price move over the page's history into valuation and earnings; '' when it would mislead."""
    e0 = next((i for i, v in enumerate(h["e"][:8]) if v is not None), None)
    if e0 is None or not h["e"][e0] or not 0 < h["e"][e0] <= 150 or not pe or not 0 < pe <= 150 or not h["p"][e0] or not h["p"][-1] or h["p"][e0] <= 0:
        return ""
    days = (datetime.date.fromisoformat(h["d"][-1]) - datetime.date.fromisoformat(h["d"][e0])).days
    if days < 2.8 * 365:
        return ""
    t = h["p"][-1] / h["p"][e0]
    v = pe / h["e"][e0]
    e = t / v
    if not .1 < e < 10 or not .1 < t < 10:
        return ""
    T, V, E = (round((k - 1) * 100) for k in (t, v, e))
    w = f"{yrs}里股价" + ("几乎没动" if abs(T) < 3 else f"{'涨' if T > 0 else '跌'}了 {abs(T)}%")
    if abs(T) < 3:
        h2 = w + ("：业绩涨了，估值降了" if E > 3 and V < -3 else "：估值升了，业绩降了" if E < -3 and V > 3 else "")
    elif T > 0:
        h2 = w + ("，靠的是业绩，估值还降了" if V < -3 else "，靠的是估值，业绩没跟上" if E < 3 else "，几乎全靠业绩" if V <= 3 else "，业绩和估值都在推")
    else:
        h2 = w + ("，但公司赚得更多了：跌的是估值" if E > 3 else "，跌的几乎全是估值" if E >= -3 else "，业绩和估值一起往下" if V < -3 else "，主要是业绩变差")
    m = max(abs(T), abs(V), abs(E), 1)
    row = lambda a, b, k: (f'<div><span>{a}<em>{b}</em></span><u><i class="{"p" if k >= 0 else "m"}" style="width:{max(.6, abs(k) / m * 50):.1f}%"></i></u>'  # noqa: E731
                           f'<b class="{A.cls(k)}">{"+" if k > 0 else "−" if k < 0 else ""}{abs(k)}%</b></div>')
    pe_ = lambda q: f"{q:.1f}"  # noqa: E731
    return (f'<section><h2>{h2}</h2><p class="sub">把{esc(name)}这段时间的涨跌拆成两部分：市场愿意给多少倍市盈率，和公司自己赚多少钱。</p><div class="src n">'
            + row("股价", "含分红", T) + row("估值", f"市盈率 {pe_(h['e'][e0])} → {pe_(pe)} 倍", V) + row("业绩", "每股盈利和分红", E)
            + f'</div><p class="nt">从 {h["d"][e0]} 到 {h["d"][-1]}。股价按前复权价，两部分相乘等于股价的变化：{t:.2f} = {v:.2f} × {e:.2f}。</p></section>')
