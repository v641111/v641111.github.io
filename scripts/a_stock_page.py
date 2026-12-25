# -*- coding: utf-8 -*-
"""The individual A-share page in the new design; shares assets/zx/stock.css and stock.js with the US pages.

gen_a_stocks.py calls write() per stock. The weekly price, PE and PB history sits in
its own <script id="hd"> block because tomorrow's build reads it back from the page.
"""
import json
import re

import zx_ui as ui
import seo
import stock_page as sp
import a_stock_more as more

esc = ui.esc
DOMAIN = "https://zxcapitalgroup.com"


def _ym(s):
    return f"{int(s[:4])} 年 {int(s[5:7])} 月"


def _rep(r, d=""):
    """东方财富's report name in plain words."""
    x = re.match(r"(\d{4})年\s*(一季报|中报|半年报|半年度报告|三季报|年报)", r.get("DATATYPE") or "")
    return f"{x[1]} 年" + {"一": "一季度", "中": "上半年", "半": "上半年", "三": "前三季度", "年": "全年"}[x[2][0]] if x else r.get("DATATYPE") or d


def _g(x):
    """A growth rate for a sentence: no decimals unless it would round to nothing."""
    return f"{abs(x):.{1 if abs(x) < 1 else 0}f}%"


def _pct(b):
    return f"{b:.{1 if b < 10 or b > 90 else 0}f}%"


def _desc(name, c, ans, story):
    """The search-result text: the answers first, as many as fit."""
    s = f"{name}（{c}）"
    for i, (_, b, w) in enumerate(ans):
        t = b + "：" + w.split("。")[0] + "。" if w else b + "。"
        if len(s + t) > 155:
            break
        s += t
    return s if ans else story[:155]


def write(c, v, prof, res, lift, bond, st, h, peers, asof, A, X, dy, plan, picks):
    """A is gen_a_stocks: its number formats and percentile. X is what a_stock_more.fetch() got;
    dy, plan: trailing dividend yield and its plan; picks: the screens this stock is in today."""
    num, yi, pc, xx, cls, wan = A.num, A.yi, A.pc, A.xx, A.cls, A.wan
    m_ = lambda x, k=1: pc(x, k).replace("-", "−")  # noqa: E731
    name, path = v["SECURITY_NAME_ABBR"], f"/zh/a-share/stock/{c}.html"
    price, chg = num(v["CLOSE_PRICE"]), num(v["CHANGE_RATE"])
    mcap, fmc = num(v["TOTAL_MARKET_CAP"]), num(v["NOTLIMITED_MARKETCAP_A"])
    pe, pb, ps = num(v["PE_TTM"]), num(v["PB_MRQ"]), num(v["PS_TTM"])
    ind3 = [prof.get(k) for k in ("BOARD_NAME_1LEVEL", "BOARD_NAME_2LEVEL", "BOARD_NAME_3LEVEL") if prof.get(k)]
    ind3 = list(dict.fromkeys(re.sub("[ⅡⅢ]$", "", x) for x in ind3))
    board = prof.get("TRADE_MARKET") or A.market_of(v["SECUCODE"])
    pe_p, pb_p = A.pctl(h["e"], pe), A.pctl(h["b"], pb)
    rk = sorted(res.items(), reverse=True)                     # [(date, row)]
    rk = rk[:1] + [x for x in rk[1:] if x[0].endswith("12-31")]  # latest report and the year-ends
    last = rk[0][1] if rk else None
    listed = (prof.get("LISTING_DATE") or "")[:10]
    vals = sorted(x for x in h["e"] if x and x > 0)
    med = vals[len(vals) // 2] if vals else None
    span = max(1, min(5, round((int(h["d"][-1][:4]) - int(h["d"][0][:4])) + (int(h["d"][-1][5:7]) - int(h["d"][0][5:7])) / 12)))
    yrs = sp.SPAN["zh"][span]
    ys = more.by_year(X, c, res, A)
    pp = sorted(x["pe"] for x in peers if x["pe"] and x["pe"] > 0)
    ans = more.answers(c, name, dict(pe=pe, pb=pb, pe_p=pe_p, pb_p=pb_p, med=med, yrs=yrs, peer=pp[len(pp) // 2] if len(pp) >= 3 else None, ys=ys, dy=dy, streak=more.streak(ys, res),
                                     was_loss=bool(rk) and more.was_loss(X, c, rk[0][0], res), last=last, rep=_rep(last, rk[0][0]) if last else "", rep_d=rk[0][0] if rk else "", lift=lift), X, A)

    # ---- paragraph
    s = f"{name}（{c}）在{board}上市" + (f"（{listed[:4]} 年）" if listed else "")
    if ind3:
        s += f"，属于{'-'.join(ind3)}行业"
    if prof.get("PROVINCE"):
        s += f"，公司在{prof['PROVINCE']}"
    s += f"。最近收盘价 {price:.2f} 元，总市值 {yi(mcap)}元"
    if pe is not None:
        s += (f"，市盈率（TTM）{pe:.1f} 倍" if pe > 0 else "，过去 12 个月亏损、市盈率不适用") + (f"，处在近{yrs} {pe_p:.0f}% 分位" if pe_p is not None else "")
    if pb:
        s += f"，市净率 {pb:.2f} 倍" + (f"（近{yrs} {pb_p:.0f}% 分位）" if pb_p is not None else "")
    s += "。"
    if last and num(last.get("TOTAL_OPERATE_INCOME")):
        s += (f"{_rep(last)}营收 {yi(num(last['TOTAL_OPERATE_INCOME']))}元"
              + (f"，同比 {pc(num(last.get('YSTZ')))}" if last.get("YSTZ") is not None else "")
              + (f"；归母净利润 {yi(num(last.get('PARENT_NETPROFIT')))}元" if last.get("PARENT_NETPROFIT") is not None else "")
              + (f"，同比 {pc(num(last.get('SJLTZ')))}" if last.get("SJLTZ") is not None else "")
              + (f"；加权 ROE {num(last['WEIGHTAVG_ROE']):.2f}%" if last.get("WEIGHTAVG_ROE") is not None else "") + "。")
    if st and st.get("r1y") is not None:
        s += f"近一年股价（前复权）{'涨' if st['r1y'] >= 0 else '跌'} {abs(st['r1y']):.1f}%。"
    if plan:
        s += f"最近一次分红方案：{plan}" + (f"，股息率约 {dy:.2f}%" if dy else "") + "。"
    if lift:
        x = lift[0]
        s += f"{x['FREE_DATE'][:10]} 有一批限售股解禁，市值约 {yi(wan(x.get('LIFT_MARKET_CAP')))}元。"
    story = s
    title = f"{name}（{c}）市盈率、股息率与估值分位，业绩和分红 | 珍兴资本"

    # ---- first screen
    H = [f'<header><div class="bcr"><a href="/zh/">首页</a><span>/</span><a href="/zh/a-share/">A股</a><span>/</span><a href="/zh/a-share/stock/">A股个股</a></div>']
    import datetime as dt
    end = dt.date.fromisoformat(h["d"][-1])
    R, btn = {}, []
    for k, lab, words, mo in (("6m", "半年", "近半年", 6), ("1y", "1 年", "近一年", 12), ("3y", "3 年", "近三年", 36)):
        day = sp._minus(end, m=mo).isoformat()
        i = max((j for j, d in enumerate(h["d"]) if d <= day), default=None)
        if i is not None:
            R[k] = [words, "w", i, round(st["r1y"], 1) if k == "1y" and st and st.get("r1y") is not None else None]
            btn.append((k, lab))
    if len(h["d"]) > 1:
        full = (end - dt.date.fromisoformat(h["d"][0])).days > 4.8 * 365
        R["all"] = ["近五年" if full else "上市以来", "w", 0, None]
        btn.append(("all", "5 年" if full else "上市以来"))
    r0 = "1y" if "1y" in R else btn[-1][0] if btn else None
    when = dt.date.fromisoformat(asof)
    note = [f"{when.month} 月 {when.day} 日收盘价"]
    if bond:
        note.append(f'<a href="/zh/cb/{bond["code"]}/">可转债 {esc(bond["name"])} {bond["price"]:.2f}</a>')
    if lift:
        x = lift[0]["FREE_DATE"]
        note.append(f'<a href="/zh/a-share/unlock/">{int(x[5:7])} 月 {int(x[8:10])} 日有限售股解禁</a>')
    H.append(f'<div class="top"><div><h1>{esc(name)}<span>{c}</span></h1><div class="pr n"><b>{price:,.2f}</b><span class="{cls(chg)}">{m_(chg, 2)}</span></div><p class="ah" id="ah">{" · ".join(note)}</p></div>'
             '<div class="cx"><div class="lg n" id="lg"></div><div class="sg n" id="sg">' + "".join(f'<button data-v="{k}"{" class=on" if k == r0 else ""}>{x}</button>' for k, x in btn)
             + f'</div></div></div>{more.strip(ans, picks)}<svg class="c" id="pc" role="img" aria-label="{esc(name)}股价走势"></svg><div class="rl">')
    if st:
        q = h["p"][-1] or price
        lo, hi = min(st["lo"], q), max(st["hi"], q)
        H.append(sp._bar("过去一年的价格区间" if st.get("r1y") is not None else "上市以来的价格区间", ("就在最高点" if q >= hi * .9995 else f"离最高点 {m_((q / hi - 1) * 100)}") + f"，离最低点 {m_((q / lo - 1) * 100)}",
                         (q - lo) / ((hi - lo) or 1) * 100, None, [f"最低 {lo:,.2f}", "", f"最高 {hi:,.2f}"]))
    for lab, x, p_, k, d in (("市盈率", pe, pe_p, "e", 1), ("市净率", pb, pb_p, "b", 2)):
        if p_ is None:
            continue
        xs = sorted(y for y in h[k] if y and y > 0)
        H.append(sp._bar(f"过去{yrs}的{lab}", f"现在 {x:.{d}f} 倍，" + ("就在最低附近" if p_ < 1 else "就在最高附近" if p_ > 99 else f"{_pct(p_)} 的时间不高于现在" if p_ < 50 else f"{_pct(100 - p_)} 的时间比现在高"), p_, 50,
                         [f"最低 {xs[0]:.{d}f}", f"中位数 {xs[len(xs) // 2]:.{d}f}", f"最高 {xs[-1]:,.{d}f}"]))
    H.append(f'</div></header><script type="application/json" id="hd">{json.dumps(h, separators=(",", ":"))}</script>')

    # ---- price-earnings history
    loss = sum(1 for x in h["e"] if x is not None and x <= 0)
    known = sum(1 for x in h["e"] if x is not None)
    show_pe = len(vals) >= 50 and len(vals) >= .4 * known
    if show_pe:
        if not pe or pe <= 0:
            h2, sub = "过去 12 个月亏损，现在没有市盈率", f"有盈利的那些周，市盈率中位数是 {med:.1f} 倍。"
        else:
            h2 = (f"按市盈率看，现在差不多是{yrs}里最便宜的时候" if pe_p < 1 else f"按市盈率看，现在差不多是{yrs}里最贵的时候" if pe_p > 99 else
                  f"按市盈率看，{yrs}里只有 {_pct(pe_p)} 的时间比现在便宜" if pe_p < 30 else f"按市盈率看，{yrs}里有 {_pct(pe_p)} 的时间比现在便宜")
            sub = f"现在 {pe:.1f} 倍，{yrs}中位数 {med:.1f} 倍，最高到过 {vals[-1]:,.1f} 倍。"
            sub += "市盈率低，也可能是市场不相信现在的利润能一直保持下去。" if pe_p < 20 else "市盈率高，可能是市场看好以后的增长，也可能只是最近利润偏低。" if pe_p > 90 else ""
        if loss and loss / known > .01:
            sub += f"图上断开的地方是亏损期，占 {loss / known * 100:.0f}% 的时间。"
        H.append(f'<section class="light"><h2>{h2}</h2><p class="sub">{sub}</p><div class="fig"><svg class="c" id="pe" role="img" aria-label="{esc(name)}过去{yrs}的市盈率"></svg></div>'
                 '<p class="nt">市盈率 TTM = 总市值 ÷ 最近 12 个月归母净利润，按每周数据计算。纵轴每格翻倍。</p></section>')

    # ---- where the move came from
    src = more.source(name, h, pe, yrs, A)
    if src:
        H.append(src)

    # ---- peers
    top = "" if show_pe and not src else ' style="padding-top:0"'
    if len(peers) >= 3:
        me = dict(c=c, n=name, p=price, r1y=(st or {}).get("r1y"), mc=mcap, pe=pe, pb=pb)
        rows = sorted(peers[:8] + [me], key=lambda x: (not (x["pe"] and x["pe"] > 0), x["pe"] or 0))
        pos = [x for x in rows if x["pe"] and x["pe"] > 0]
        N, neg = len(rows), len(rows) - len(pos)
        if me in pos:
            k = pos.index(me) + 1
            h2 = f"{N} 家同行里，它的市盈率最低" if k == 1 else f"{N} 家同行里，它的市盈率最高" if k == N else f"{N} 家同行里，它的市盈率从低到高排第 {k}"
        else:
            h2 = f"{N} 家同行里，有 {neg} 家亏损，它是其中之一" if neg > 1 else f"{N} 家同行里，只有它在亏损"
        cap = min(150, max([x["pe"] for x in pos] or [1]))
        mb, mm = max([x["pb"] or 0 for x in rows]) or 1, max([x["mc"] or 0 for x in rows]) or 1
        cell = lambda a, b, t: f'<td><div><i style="width:{max(1, min(100, a / b * 100)) if a and a > 0 else 0:.0f}%"></i><span>{t}</span></div></td>'  # noqa: E731
        body = "".join(f'<tr{" class=me" if x is me else ""}><td><a href="/zh/a-share/stock/{x["c"]}.html">{esc(x["n"])}</a><span>{x["c"]}</span></td>' + cell(x["pe"], cap, xx(x["pe"])) + cell(x["pb"], mb, xx(x["pb"], 2))
                       + cell(x["mc"], mm, yi(x["mc"])) + f'<td class="{cls(x.get("r1y"))}">{m_(x.get("r1y"))}</td></tr>' for x in rows)
        H.append(f'<section{top}><h2>{h2}</h2><p class="sub">都是同行业{esc("（" + re.sub("[ⅡⅢ]$", "", v["BOARD_NAME"]) + "）" if v.get("BOARD_NAME") else "")}里市值相近的公司。</p><div class="pt n" tabindex="0" role="region" aria-label="同行对比表"><table>'
                 f'<tr><th>公司</th><th>市盈率（低到高）</th><th>市净率</th><th>总市值（元）</th><th>近一年</th></tr>{body}</table></div>' + ('<p class="nt">市盈率超过 150 倍的，色条画到头为止。</p>' if any(x["pe"] > 150 for x in pos) else "") + "</section>")

    # ---- results
    ann = [[d, round(num(r["TOTAL_OPERATE_INCOME"]) / 1e6, 2), round((num(r.get("PARENT_NETPROFIT")) or 0) / 1e6, 2)] for d, r in sorted(rk) if d.endswith("12-31") and num(r.get("TOTAL_OPERATE_INCOME"))]
    ann = ann if len(ann) >= 3 else []
    if rk:
        inc, np_ = num(last.get("TOTAL_OPERATE_INCOME")), num(last.get("PARENT_NETPROFIT"))
        lab = _rep(last, rk[0][0])
        h2 = (f"{esc(lab)}收入 {yi(inc)}元" + (f"，{'净赚' if np_ >= 0 else '亏损'} {yi(abs(np_))}元" if np_ is not None else "")) if inc else "业绩"
        g1, g2 = num(last.get("YSTZ")), num(last.get("SJLTZ"))
        sub = "，".join(x for x in (f"收入比上年同期{'多' if g1 >= 0 else '少'} {_g(g1)}" if g1 is not None else "", (f"净利润{'多' if g2 >= 0 else '少'} {_g(g2)}" if np_ and np_ > 0 and g2 < 1000 else f"净利润同比 {m_(g2, 0)}") if g2 is not None and abs(g2) < 1e4 else "") if x)
        body = "".join(f'<tr><td>{esc(_rep(r, d))}</td><td>{yi(num(r.get("TOTAL_OPERATE_INCOME")))}</td><td class="{cls(num(r.get("YSTZ")))}">{m_(num(r.get("YSTZ")))}</td><td>{yi(num(r.get("PARENT_NETPROFIT")))}</td>'
                       f'<td class="{cls(num(r.get("SJLTZ")))}">{m_(num(r.get("SJLTZ")))}</td><td>{pc(num(r.get("WEIGHTAVG_ROE")), 2, False)}</td><td>{pc(num(r.get("XSMLL")), 1, False)}</td>'
                       f'<td>{"—" if r.get("BASIC_EPS") is None else format(num(r["BASIC_EPS"]), ".2f")}</td></tr>' for d, r in rk)
        H.append(f'<section style="padding-top:{"0" if len(peers) >= 3 or src or not show_pe else ""}"><div class="hd"><div><h2>{h2}</h2>' + (f'<p class="sub">{sub}。</p>' if sub else "") + "</div>"
                 + ('<div class="lg n"><span><i style="background:var(--violet);height:10px;vertical-align:-1px"></i>全年营收</span><span><i style="background:var(--sky);height:10px;vertical-align:-1px"></i>其中归母净利润</span></div>' if ann else "") + "</div>"
                 + (f'<div class="fig"><svg class="c" id="rv" role="img" aria-label="近几年营收与净利润，单位亿元"></svg></div>' if ann else "")
                 + '<div class="tb n" tabindex="0" role="region" aria-label="业绩表"><table><tr><th>报告期</th><th>营业总收入</th><th>同比</th><th>归母净利润</th><th>同比</th><th>加权 ROE</th><th>毛利率</th><th>每股收益</th></tr>'
                 + body + f'</table></div><p class="nt">{"柱子的单位是亿元。" if ann else ""}季报为年初至报告期末的累计数，增速为同比。</p></section>')
    # ---- revenue mix
    if prof.get("INCOME_STRU_NAMENEW") and prof.get("INCOME_STRU_RATIONEW"):
        items = []
        for a, b in zip(re.split(r"[；;]", prof["INCOME_STRU_NAMENEW"]), re.split(r"[；;]", prof["INCOME_STRU_RATIONEW"])):
            try:
                items.append((a.strip(), float(b.strip().rstrip("%"))))
            except ValueError:
                pass
        if items:
            mx = max(b for _, b in items) or 1
            a, b = max(items, key=lambda x: x[1])
            H.append(f'<section style="padding-top:0"><h2>{b:.0f}% 的收入来自{esc(a)}</h2><p class="sub">按产品或业务划分，{esc((prof.get("MAX_DATE") or "")[:10])} 报告期。</p><div class="mix n">'
                     + "".join(f'<div><span>{esc(a)}</span><i style="width:{max(0, b) / mx * 100:.0f}%"></i><b>{b:.1f}%</b></div>' for a, b in items[:8] if b >= .05) + "</div></section>")
    H.append(more.dividends(ys, dy, more.streak(ys, res)[0], A))
    # ---- lockups
    if lift:
        body = "".join(f'<tr><td>{x["FREE_DATE"][:10]}</td><td>{esc(x.get("FREE_SHARES_TYPE") or "-")}</td><td>{yi(wan(x.get("CURRENT_FREE_SHARES")))}股</td><td>{yi(wan(x.get("LIFT_MARKET_CAP")))}元</td>'
                       f'<td>{pc(num(x.get("FREE_RATIO")) * 100 if num(x.get("FREE_RATIO")) is not None else None, 1, False)}</td></tr>' for x in lift[:8])
        x = lift[0]["FREE_DATE"]
        H.append(f'<section style="padding-top:0"><h2>未来一年有 {len(lift)} 批限售股解禁，最近一批在 {int(x[5:7])} 月 {int(x[8:10])} 日</h2><p class="sub">解禁市值按最近收盘价估算。</p><div class="tb n" tabindex="0" role="region" aria-label="解禁表"><table>'
                 f'<tr><th>解禁日</th><th>类型</th><th>解禁数量</th><th>解禁市值</th><th>占解禁前流通股</th></tr>{body}</table></div><p class="nt"><a class="go" href="/zh/a-share/unlock/">全市场解禁日历</a></p></section>')
    # ---- risk
    if st and len(h["d"]) > 26:
        mdd = abs(st["mdd"])
        h2 = f"{yrs}里最惨的一次跌了 {mdd:.0f}%，" + (f"{max(1, round(st['rec_days'] / 30.44))} 个月才回到原位" if st.get("rec_days") else "到现在还没回到原位")
        sub = (f"高点和低点都在 {_ym(st['mdd_p'])}。" if st["mdd_p"][:7] == st["mdd_t"][:7] else f"从 {_ym(st['mdd_p'])}跌到 {_ym(st['mdd_t'])}。")
        sub += "现在就在最高点。" if st["now_dd"] > -.05 else f'现在离前高 <b class="n {cls(st["now_dd"])}">{m_(st["now_dd"])}</b>。'
        if st.get("cagr") is not None:
            sub += f"{yrs}下来，平均每年 {m_(st['cagr'])}。"
        H.append(f'<section style="padding-top:0"><h2>{h2}</h2><p class="sub">{sub}</p><div class="two"><div><h3>离前高有多远</h3><p>0% 表示正在创新高。</p><svg class="c" id="dd" role="img" aria-label="距最高点的跌幅"></svg></div>'
                 + ('<div><h3>每年的涨跌</h3><p>最后一根是今年到现在。</p><svg class="c" id="yr" role="img" aria-label="每年涨跌幅"></svg></div>' if st.get("years") else "")
                 + '</div><p class="nt">按前复权价计算，已计入分红送转。曲线按周收盘价画。过去的表现不代表未来。</p></section>')

    # ---- company
    facts = [("总市值", yi(mcap) + "元" if mcap else None), ("流通市值", yi(fmc) + "元" if fmc else None), ("市盈率 TTM", xx(pe) if pe is not None else None), ("市净率", xx(pb, 2) if pb is not None else None), ("市销率 TTM", xx(ps, 2) if ps is not None else None),
             ("股息率", f"{dy:.2f}%" if dy else None), ("今年以来", m_(st["ytd"]) if st and st.get("ytd") is not None else None), ("员工", f'{prof["TOTAL_NUM"]:,} 人' if isinstance(prof.get("TOTAL_NUM"), (int, float)) else None)]
    hd = X["hold"].get(c)
    if hd:
        facts.append(("股东户数", f'{hd["n"] / 1e4:,.1f} 万' if hd["n"] >= 1e4 else f'{hd["n"]:,}'))
        if hd["g"] is not None and abs(hd["g"]) < 200:
            facts.append(("户数比上期", m_(hd["g"])))
    text = [("全称", prof.get("ORG_NAME")), ("英文名", prof.get("ORG_NAME_EN")), ("成立", (prof.get("FOUND_DATE") or "")[:10]), ("上市", listed), ("董事长", prof.get("CHAIRMAN")), ("实际控制人", prof.get("REAL_CONTROLER")),
            ("控股股东", (prof.get("CONTROL_HOLDER") or "") + (f"（{prof['CONTROL_DIRECT_RATIO']}）" if prof.get("CONTROL_DIRECT_RATIO") and prof.get("CONTROL_HOLDER") else ""))]
    tags = [board] + ind3 + ([f"H 股 {prof['STR_CODEH']}"] if prof.get("STR_CODEH") else [])
    tags += [x for x in (prof.get("BLGAINIAN") or "").split(",") if x and x not in tags][:16]
    H.append(f'<section class="light fx"><h2>公司</h2><div><p>{esc(story)}</p>' + "<p>" + "；".join(f"{a}：{esc(str(b))}" for a, b in text if b) + "。</p>"
             + f'<div class="tags">{"".join(f"<span>{esc(x)}</span>" for x in tags if x)}</div><dl>' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in facts if b) + "</dl></div></section>")

    # ---- questions people search for, answered from the numbers above
    qas = []
    if ans:
        qas.append((f"{name}现在怎么样？", "".join(f"{a}：{b}，{w}" if w else f"{a}：{b}。" for a, b, w in ans)))
    if pe is not None:
        a = f"截至 {asof}，{name}的市盈率（TTM）为 {pe:.1f} 倍" if pe > 0 else f"截至 {asof}，{name}过去 12 个月归母净利润为负，市盈率不适用"
        if pe_p is not None:
            a += f"，处在近{yrs} {pe_p:.0f}% 分位（即近{yrs}有 {pe_p:.0f}% 的周估值不高于现在）"
        if med:
            a += f"，{yrs}中位数约 {med:.1f} 倍"
        if pb:
            a += f"；市净率 {pb:.2f} 倍" + (f"，{pb_p:.0f}% 分位" if pb_p is not None else "")
        qas.append((f"{name}现在的市盈率是多少，历史上算高还是低？", a + "。"))
    a = next((w for q, _, w in ans if q == "分红多少"), "")
    if dy or a:
        qas.append((f"{name}的股息率是多少？最近怎么分红？", (f"按最近一次年报的分红加上之后的中期分红，除以现价，股息率约 {dy:.2f}%。" if dy else "最近一次年报没有分红。") + a))
    if last and num(last.get("TOTAL_OPERATE_INCOME")):
        a = f"{_rep(last)}营业总收入 {yi(num(last['TOTAL_OPERATE_INCOME']))}元" + (f"，同比 {pc(num(last.get('YSTZ')))}" if last.get("YSTZ") is not None else "")
        a += f"；归母净利润 {yi(num(last.get('PARENT_NETPROFIT')))}元" if last.get("PARENT_NETPROFIT") is not None else ""
        a += f"，同比 {pc(num(last.get('SJLTZ')))}" if last.get("SJLTZ") is not None else ""
        qas.append((f"{name}最近的业绩怎么样？", a + "。"))
    if lift:
        x = lift[0]
        qas.append((f"{name}近期有限售股解禁吗？", f"有。最近一批在 {x['FREE_DATE'][:10]} 解禁，类型为{x.get('FREE_SHARES_TYPE') or '限售股'}，按最近收盘价约 {yi(wan(x.get('LIFT_MARKET_CAP')))}元" + (f"；未来一年共 {len(lift)} 批" if len(lift) > 1 else "") + "。"))
    else:
        qas.append((f"{name}近期有限售股解禁吗？", f"按东方财富的解禁数据，{name}未来一年没有限售股解禁安排。"))
    d = more.due_of(X, c)
    if d:
        qas.append((f"{name}什么时候公布{d[0]}？", f"{name}预约在 {d[1]} 披露{d[0]}，公司可能改期。" if d[2] else f"公司还没有公布预约日期。按规定，{d[0]}最晚在 {d[1]} 前披露。"))
    if bond:
        qas.append((f"{name}有可转债吗？", f"有：{bond['name']}（{bond['code']}），最近收盘 {bond['price']:.2f} 元" + (f"，转股溢价率 {bond['prem']:.1f}%" if bond.get("prem") is not None else "") + "。条款、强赎和回售进度见可转债单券页。"))
    if st and st.get("r1y") is not None:
        qas.append((f"{name}近一年涨了多少？", f"按前复权价计算，近一年{'上涨' if st['r1y'] >= 0 else '下跌'} {abs(st['r1y']):.1f}%" + (f"，今年以来 {pc(st['ytd'])}" if st.get("ytd") is not None else "")
                    + (f"；近{yrs}年化 {pc(st['cagr'])}，期间最大回撤 {pc(st['mdd'], 1, False)}" if st.get("cagr") is not None else "") + "。"))
    H.append('<section class="qa"><h2>常见问题</h2><div>' + "".join(f"<details{'' if i else ' open'}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>" for i, (a, b) in enumerate(qas)) + "</div></section>")
    H.append('<section class="cl"><div class="lk"><a class="go" href="/zh/a-share/stock/">全部 A股个股</a><a class="go" href="/zh/a-share/unlock/">解禁日历</a><a class="go" href="/zh/cb/">可转债</a><a class="go" href="/zh/a-share/new-funds/">新发基金</a>'
             f'<a class="go" href="https://quote.eastmoney.com/{v["SECUCODE"].split(".")[1].lower()}{c}.html" target="_blank" rel="noopener nofollow">东方财富行情</a></div>'
             f'<p class="nt">数据截至 {asof}，每个交易日更新。估值、业绩、分红、公司资料和解禁来自东方财富数据中心，前复权行情来自腾讯证券。仅供研究参考，不构成投资建议。</p></section>')

    D = dict(nm=name, cur="", hd=1, asof=asof, price=price, rg=R, r0=r0, mdd=round(st["mdd"], 1) if st else 0, yr=(st or {}).get("years"))
    if show_pe:
        D.update(md=round(med, 1), pn=round(pe, 1) if pe and pe > 0 else None)
    if ann:
        D.update(q=ann, ann=1)
    ld = seo.ld({"@type": "Corporation", "name": prof.get("ORG_NAME") or name, "alternateName": name, "tickerSymbol": c, "url": DOMAIN + path, "description": story[:300]},
                [("首页", "/zh/"), ("A股", "/zh/a-share/"), ("A股个股", "/zh/a-share/stock/"), (name, path)], qas, asof)
    ui.page("zh", title, _desc(name, c, ans, story), path, "".join(H), "stock", D, "/a-share/stock/", ld, other="/a-share/")
