"""The gold section: /gold/ (dashboard) and /gold/etf.html. /gold/signals.html comes from gen_btc.signals, and so do the
page shell, the menu and most of the look (assets/zx/btc.css and btc.js). Called by gen_assets.py every day.
"""
import html
import statistics

import pandas as pd

import assets_calc as ac
import assets_data as ad
import gen_btc as gb
import gold_more
import zx_ui
from gen_btc import cls, day, faq, pct, tabs, tone, usd

esc = html.escape
ERAS = (("2003", "2012"), ("2012", "2022"), ("2022", None))
RATIO = ((0, 55), (55, 65), (65, 75), (75, 85), (85, None))
SPANS = ((30, "1 个月", "1 month"), (90, "3 个月", "3 months"), (365, "1 年", "1 year"), (1095, "3 年", "3 years"), (1825, "5 年", "5 years"), (3650, "10 年", "10 years"))
MIX = (0, 10, 20, 30, 50, 100)


def yuan(d):
    """Gold in yuan a gram, from the dollar price and the exchange rate."""
    g = ac.s_(d, "GC=F")
    return (g * ac.s_(d, "CNY=X").reindex(g.index, method="ffill") / ac.OZ_G).dropna()


def eras(d):
    """Correlation of weekly moves with the real yield and with the dollar, in three stretches of time."""
    w = pd.concat([ac.weekly(ac.s_(d, "GC=F")).pct_change(), ac.weekly(d["tips"]).diff(), ac.weekly(ac.s_(d, "DX-Y.NYB")).pct_change()], axis=1, keys="gtx").dropna()
    out = []
    for a, b in ERAS:
        q = w[w.index >= a]
        if b:
            q = q[q.index < b]
        out.append((a, b, float(q.g.corr(q.t)), float(q.g.corr(q.x))))
    return out


def after_ratio(d):
    """What silver and gold did in the year after each level of the gold/silver ratio: days, medians, how often silver won."""
    g, s = (ac.s_(d, t).resample("D").last().ffill() for t in ("GC=F", "SI=F"))
    x = pd.concat([g, s], axis=1, keys="gs").ffill().dropna()
    r = x.g / x.s
    y = (x.shift(-365) / x - 1) * 100
    out = []
    for lo, hi in RATIO:
        k = (r >= lo) & (r < (hi or 1e9))
        q = y[k].dropna()
        out.append(dict(n=int(k.sum()), s=float(q.s.median()) if len(q) else None, g=float(q.g.median()) if len(q) else None, win=float((q.s > q.g).mean() * 100) if len(q) else None))
    return out


def mix(d):
    """The S&P 500 with a share of gold since the end of 2000, put back to that share each new year."""
    x = pd.concat([ac.s_(d, "GC=F"), ac.s_(d, "^SP500TR")], axis=1, keys="gs").ffill().dropna()
    x = x[x.index >= x.index[x.index.year == 2000][-1]]
    yrs = (x.index[-1] - x.index[0]).days / 365.25
    out = []
    for w in MIX:
        v, base, parts = 1.0, x.iloc[0], []
        for y, q in x.iloc[1:].groupby(x.index[1:].year):
            p = v * (w / 100 * q.g / base.g + (1 - w / 100) * q.s / base.s)
            parts.append(p)
            v, base = float(p.iloc[-1]), q.iloc[-1]
        p = pd.concat(parts)
        ye = p.groupby(p.index.year).last()
        r = (ye / ye.shift(1).fillna(1) - 1) * 100
        out.append(dict(w=w, a=(v ** (1 / yrs) - 1) * 100, dd=float((p / p.cummax().clip(lower=1) - 1).min() * 100), wy=int(r.idxmin()), wv=float(r.min()), x=v))
    return out


def build(lang, G, d, hero):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    g, spx, btc, cny, si = ac.s_(d, "GC=F"), ac.s_(d, "^SP500TR"), ac.s_(d, "BTC-USD"), yuan(d), ac.s_(d, "SI=F")
    per = dict(G["per"], cny=ac.periods(cny))
    yt, yc = per["gold"]["ytd"], per["cny"]["ytd"]
    wd = lambda v: T("涨" if v >= 0 else "跌", "up" if v >= 0 else "down")  # noqa: E731
    H = hero[0]
    fx = T(f"，因为人民币{'升值' if yc < yt else '贬值'}了", f" because the yuan has {'risen' if yc < yt else 'fallen'}") if abs(yc - yt) >= 1 else ""
    H += (f'<p class="vd">{T("金价今年", "Gold is ")}<b class="{cls(yt)}">{pct(yt)}</b>{T("，折成人民币是 ", " this year in dollars, and ")}<b class="{cls(yc)}">{pct(yc)}</b>{T(fx, " in yuan" + fx)}{T("。", ". ")}'
          + T(f'它比 {day(G["ath_d"], 1)}的历史高点 <b>${G["ath"]:,.0f}</b> 低 <b>{abs(G["from_ath"]):.1f}%</b>。近一年的年化波动率是 <b>{G["vol1y"]:.0f}%</b>，标普500 是 {ac.vol(spx, 252, 252):.0f}%，比特币是 {ac.vol(btc, 365, 365):.0f}%。',
              f'It is <b>{abs(G["from_ath"]):.1f}%</b> below the record of <b>${G["ath"]:,.0f}</b> set on {day(G["ath_d"], 0)}. Its volatility over the past year is <b>{G["vol1y"]:.0f}%</b>, against {ac.vol(spx, 252, 252):.0f}% for the S&P 500 and {ac.vol(btc, 365, 365):.0f}% for bitcoin.') + "</p>")

    fees = [r["fee"] for r in (d.get("cn") or [])] if zh else [r["fee"] for r in ac.etf_rows(d, [e for e in ad.GOLD_ETFS if e[3] == "us"], {})]
    H += gold_more.entries(lang, G, min((f for f in fees if f is not None), default=.15 if zh else .1))

    # ---- real yields
    E = eras(d)
    dt_, dg = G["tips"] - G["tips_2021"], (G["price"] / G["gold_2021"] - 1) * 100
    en = lambda a, b: f"{a}–{int(b) - 1}" if b else T(f"{a} 年以来", f"Since {a}")  # noqa: E731
    cards = "".join(f'<div><dt><span>{en(a, b)}</span><b>{t:.2f}</b></dt><dd>{T("和美元指数是 ", "With the dollar index: ")}{x:.2f}</dd></div>'.replace("-", "−") for a, b, t, x in E)
    H += (f'<section><h2 data-s="real">{T(f"2021 年底以来，实际利率{"升" if dt_ > 0 else "降"}了 {abs(dt_):.1f} 个百分点，金价{wd(dg)}了 {abs(dg):.0f}%", f"Since the end of 2021 real yields are {wd(dt_)} {abs(dt_):.1f} points and gold is {wd(dg)} {abs(dg):.0f}%")}</h2>'
          f'<p class="sub" id="rsay">{T(f"黄金不付利息，所以扣掉通胀后的国债利率越高，拿黄金越不划算，两者通常反着走。2022 年以后这层关系{"松了不少" if E[2][2] - E[1][2] > .1 else "还在"}。", f"Gold pays no interest, so the more Treasuries earn after inflation, the less attractive it is, and the two usually move in opposite directions. {"Since 2022 that link has loosened." if E[2][2] - E[1][2] > .1 else "That link still holds."}")}</p>'
          f'<div class="cy rl"><div><h3>{T("金价，美元/盎司", "Gold, $ an ounce")}</h3><svg class="ch" id="rg" role="img" aria-label="{T("2003 年以来的金价", "Gold since 2003")}"></svg><h3>{T("美国 10 年期实际利率", "US 10-year real yield")}</h3><svg class="ch" id="rt" role="img" aria-label="{T("2003 年以来的实际利率", "Real yield since 2003")}"></svg></div>'
          f'<div><h3>{T("金价和实际利率的相关性", "Correlation with real yields")}</h3><p class="nt">{T("按每周涨跌算。−1 是完全反着走，0 是没有关系。", "From weekly moves. −1 is exactly opposite, 0 is no link.")}</p><dl>{cards}</dl></div></div></section>')

    # ---- months
    mon = [r for r in gb.months(g) if r[0] > 2000]
    ms = [[r[1][i] for r in mon if r[1][i] is not None] for i in range(12)]
    med, win = [statistics.median(x) for x in ms], [sum(v > 0 for v in x) / len(x) * 100 for x in ms]
    best, worst = max(range(12), key=lambda i: med[i]), min(range(12), key=lambda i: med[i])
    MN = [f"{i + 1} 月" if zh else gb.dt.date(2020, i + 1, 1).strftime("%b") for i in range(12)]
    td = lambda v, f=12, c="": f'<td class="e{c}"></td>' if v is None else f'<td class="{c.strip()}" style="background:{tone(v, f, zh)}">{pct(v, 1).rstrip("%") if not c else pct(v, 0)}</td>'  # noqa: E731
    show = mon[:12]
    H += (f'<section class="light"><h2 data-s="mon">{T(f"每个月涨跌多少：{MN[best]}最好，{MN[worst]}最差", f"Month by month: {MN[best]} has been best, {MN[worst]} worst")}</h2>'
          f'<p class="sub" id="msay">{T(f"2001 年以来的中位数，{MN[best]}是 {pct(med[best])}，{MN[worst]}是 {pct(med[worst])}。格子里的单位是 %，列出最近 {len(show)} 年，本月和今年算到最新一天。", f"Since 2001 the median {MN[best]} is {pct(med[best])} and the median {MN[worst]} {pct(med[worst])}. Cells are in percent for the last {len(show)} years; the running month and year count to the latest close.")}</p>'
          f'<div class="hw"><table class="hm n"><thead><tr><th></th>{"".join(f"<th>{m}</th>" for m in MN)}<th class="y">{T("全年", "Year")}</th></tr></thead><tbody>'
          + "".join(f'<tr><th>{y}</th>{"".join(td(v) for v in r)}{td(t, 40, " y")}</tr>' for y, r, t in show)
          + f'<tr class="f"><th>{T("中位数", "Median")}</th>{"".join(f"<td>{pct(v)}</td>" for v in med)}<td></td></tr><tr class="f"><th>{T("上涨占比", "Up")}</th>{"".join(f"<td>{v:.0f}%</td>" for v in win)}<td></td></tr></tbody></table></div></section>')

    # ---- gold against silver
    R = after_ratio(d)
    band = next(i for i, (lo, hi) in enumerate(RATIO) if lo <= G["ratio"] < (hi or 1e9))
    hx = 100 - G["ratio_pct"]
    q, mx = R[band], max(r["n"] for r in R)
    nm = lambda lo, hi: T(f"{lo} 以上" if not hi else f"{hi} 以下" if not lo else f"{lo} 到 {hi}", f"Above {lo}" if not hi else f"Below {hi}" if not lo else f"{lo} to {hi}")  # noqa: E731
    HC = ["#4fa8cc", "#6f8ecf", "#8f74d2", "#c28ca9", "#e9cb62"]
    rows = "".join(f'<div{" class=on" if i == band else ""}><span>{nm(*RATIO[i])}{f"<em>{T('现在', 'now')}</em>" if i == band else ""}</span><i class="b" style="width:{r["n"] / mx * 100:.1f}%;--c:{HC[i]}"></i>'
                   f'<b class="{cls(r["s"])}">{pct(r["s"], 0)}</b><b class="{cls(r["g"])}">{pct(r["g"], 0)}</b><b>{r["win"]:.0f}%</b></div>' for i, r in enumerate(R))
    H += (f'<section><h2 data-s="ratio">{T(f"金银比 {G["ratio"]:.0f}，" + (f"2000 年以来只有 {hx:.0f}% 的时间比现在高" if hx < 50 else f"2000 年以来有 {hx:.0f}% 的时间比现在高"), f"Gold/silver ratio {G["ratio"]:.0f}: higher only {hx:.0f}% of the time since 2000" if hx < 50 else f"Gold/silver ratio {G["ratio"]:.0f}: higher {hx:.0f}% of the time since 2000")}</h2>'
          f'<p class="sub" id="qsay">{T(f"一盎司黄金能换多少盎司白银，越高说明白银相对越便宜，中位数是 {G["ratio_med"]:.0f}。比值在 {nm(*RATIO[band])}时买入，一年后白银中位数{wd(q["s"])} {abs(q["s"]):.0f}%，黄金{wd(q["g"])} {abs(q["g"]):.0f}%。", f"How many ounces of silver one ounce of gold buys; the higher, the cheaper silver is by comparison. The median is {G["ratio_med"]:.0f}. A year after readings {nm(*RATIO[band]).lower()}, the median change was {pct(q["s"], 0)} for silver and {pct(q["g"], 0)} for gold.")}</p>'
          f'<svg class="ch" id="rat" style="margin-top:22px" role="img" aria-label="{T("金银比走势", "Gold/silver ratio over time")}"></svg>'
          f'<div class="bk"><div class="h"><span>{T("当天的金银比", "Ratio that day")}</span><span>{T("出现的天数", "Days")}</span><span>{T("一年后白银", "Silver, 1 year on")}</span><span>{T("一年后黄金", "Gold, 1 year on")}</span><span>{T("白银跑赢", "Silver won")}</span></div>{rows}</div>'
          f'<p class="nt">{T("中位数。相邻日子的结果高度重叠，比值很高的时候其实只有几段行情，不能当成概率。", "Medians. Neighbouring days overlap heavily and very high readings come from only a few episodes, so these are not odds.")}</p></section>')

    # ---- holding and monthly buying
    HO = gb.holding(g.resample("D").last().ffill(), SPANS)
    hs = "".join(f'<div><span>{T("拿 " + h["z"], h["e"])}</span><i><u style="width:{h["up"]:.1f}%"></u></i><b>{h["up"]:.0f}%</b><small>{T("中位数", "Median")} {pct(h["med"], 0)}{T("，最差", ", worst")} {pct(h["lo"], 0)}{T("，最好", ", best")} {pct(h["hi"], 0)}</small></div>' for h in HO)
    dca = [(y, [gb.monthly_buy(s, y) for s in (g, si, spx)]) for y in (1, 3, 5, 10, 15, 20)]
    h1, h5 = HO[2], HO[4]
    hsay = T(f"2000 年 9 月以来的任何一天买入，拿一年有 {h1['up']:.0f}% 的机会不亏，拿五年是 {h5['up']:.0f}%，但最差的一次拿了五年还亏 {abs(h5['lo']):.0f}%。", f"Bought on any day since September 2000, {h1['up']:.0f}% were in profit after a year and {h5['up']:.0f}% after five, though the worst five years still lost {abs(h5['lo']):.0f}%.")
    d10 = next(x for x in dca if x[0] == 10)[1]
    val = lambda x: f"{x[0] * x[1] * 100:,.0f}"  # noqa: E731
    dsay = T(f"每月第一天买 100 美元。十年投入 {d10[0][1] * 100:,} 美元，黄金变成 {val(d10[0])}，白银 {val(d10[1])}，标普500 {val(d10[2])}。",
             f"$100 on the first day of every month. Ten years put in ${d10[0][1] * 100:,}: now ${val(d10[0])} in gold, ${val(d10[1])} in silver, ${val(d10[2])} in the S&P 500.")
    ct = lambda q: f'<td><b class="{"up" if q[0] > 1 else "dn"}">{q[0]:.2f}×</b><small>${val(q)}</small></td>'  # noqa: E731
    yl = lambda y: T(f"投 {y} 年", f"{y} year" + ("s" if y > 1 else ""))  # noqa: E731
    dn = [T("黄金", "Gold"), T("白银", "Silver"), T("标普500", "S&P 500")]
    rows = "".join(f'<tr><td>{yl(y)}<small>{T("投入 ", "put in ")}${q[0][1] * 100:,}</small></td>{"".join(ct(x) for x in q)}</tr>' for y, q in dca)
    H += (f'<section class="light"><div class="tw2"><div><h2 data-s="hold">{T("拿多久才不亏", "How long to hold")}</h2><p class="sub" id="hsay">{hsay}</p><div class="hl">{hs}</div></div>'
          f'<div><h2 data-s="dca">{T("每月定投的结果", "Buying every month")}</h2><p class="sub" id="dsay">{dsay}</p><table class="dc"><thead><tr><th></th>{"".join(f"<th>{n}</th>" for n in dn)}</tr></thead><tbody>{rows}</tbody></table></div></div>'
          f'<p class="nt">{T("长条是到期时赚钱的买入日占比。标普500 含分红，都没有扣手续费和税。过去赚钱不代表以后也会。", "Bars show the share of purchase days in profit at the end. The S&P 500 includes dividends; no fees or taxes. Past results do not carry over.")}</p></section>')

    # ---- falls
    deep = ac.drawdowns(g, 6, 12)
    slow = max((e for e in deep if e["rec"] is not None), key=lambda e: e["rec"] - e["peak"])
    yrs = lambda e: (e["rec"] - e["peak"]).days / 365.25  # noqa: E731
    big = "".join(f'<div><b class="dn">{pct(e["depth"], 0)}</b><p>{T(f"{e["peak"]:%Y-%m} 的 ${e["peakv"]:,.0f} 跌到 {e["trough"]:%Y-%m} 的 ${e["troughv"]:,.0f}，", f"${e["peakv"]:,.0f} in {e["peak"]:%b %Y} to ${e["troughv"]:,.0f} in {e["trough"]:%b %Y}, ")}'
                  + (T(f"{yrs(e):.1f} 年后收复。", f"recovered after {yrs(e):.1f} years.") if e["rec"] is not None else T("还没有收复。", "not yet recovered.")) + "</p></div>" for e in deep)
    H += (f'<section><h2 data-s="dd">{T(f"跌下来可能要等很久：{slow["peak"]:%Y} 年的高点，{yrs(slow):.0f} 年后才回去", f"A fall can last: the {slow["peak"]:%Y} high took {yrs(slow):.0f} years to win back")}</h2>'
          f'<p class="sub">{T("从前一个高点算起跌了多少，按每天的收盘价。", "How far below the last high, on daily closes.")}</p>'
          f'<svg class="ch" id="ddc" style="margin-top:22px" role="img" aria-label="{T("距历史高点的跌幅", "Distance below the previous high")}"></svg><div class="fl">{big}</div></section>')

    # ---- year by year
    cal = dict(G["cal"], cny=ac.calendar(cny))
    ks = ("gold", "cny", "spx", "btc")
    vsn = [T("黄金", "Gold"), T("黄金（人民币）", "Gold in yuan"), T("标普500", "S&P 500"), T("比特币", "Bitcoin")]
    ys = sorted(cal["gold"], reverse=True)[:10]
    won = sum(cal["gold"][y] > cal["spx"][y] for y in ys)
    vsy = [[y, [round(cal[k][y], 1) if y in cal[k] else None for k in ks]] for y in ys]
    pk = [("1m", T("近 1 月", "1M")), ("3m", T("近 3 月", "3M")), ("1y", T("近 1 年", "1Y")), ("3y", T("3 年年化", "3Y a year")), ("5y", T("5 年年化", "5Y a year")), ("10y", T("10 年年化", "10Y a year"))]
    H += (f'<section class="light"><h2 data-s="vs">{T(f"和美股比：十年里黄金赢了 {won} 年", f"Against US stocks: gold won {won} of the last ten years")}</h2>'
          f'<p class="sub">{T(f"近一年的日涨跌，黄金和标普500 的相关性是 {ac.corr(g, spx):.2f}，和比特币是 {ac.corr(g, btc):.2f}。1 是完全同步，0 是没有关系。".replace("-", "−"), f"Over the past year the correlation of daily moves is {ac.corr(g, spx):.2f} with the S&P 500 and {ac.corr(g, btc):.2f} with bitcoin; 1 is in step, 0 unrelated.")}</p>'
          f'<div class="hw"><table class="hm n vs"><thead><tr><th></th>{"".join(f"<th>{y}{T(" 至今", " YTD") if i == 0 else ""}</th>" for i, y in enumerate(ys))}</tr></thead><tbody>'
          + "".join(f'<tr><th>{n}</th>' + "".join('<td class="e"></td>' if r[1][i] is None else f'<td style="background:{tone(r[1][i], 50, zh)}">{pct(r[1][i], 0)}</td>' for r in vsy) + "</tr>" for i, n in enumerate(vsn))
          + f'</tbody></table></div><div class="hw"><table class="hm n vs" style="min-width:620px"><thead><tr><th></th>{"".join(f"<th>{n}</th>" for _k, n in pk)}</tr></thead><tbody>'
          + "".join(f'<tr class="f"><th>{n}</th>{"".join(f"<td class={cls(per[k].get(q)) or "z"}>{pct(per[k].get(q))}</td>" for q, _n in pk)}</tr>' for n, k in zip(vsn, ks))
          + "</tbody></table></div></section>")

    # ---- a share of gold among stocks
    X = mix(d)
    m0, m2 = X[0], X[2]
    wn = lambda w: T("全部标普500" if not w else "全部黄金" if w == 100 else f"{w}% 黄金", "All S&P 500" if not w else "All gold" if w == 100 else f"{w}% gold")  # noqa: E731
    dm = max(abs(x["dd"]) for x in X)
    rows = "".join(f'<tr><td><b>{wn(x["w"])}</b></td><td>{pct(x["a"])}</td><td style="text-align:left;width:34%"><span class="fb" style="width:{abs(x["dd"]) / dm * 66:.1f}%"></span>{pct(x["dd"], 0)}</td><td>{pct(x["wv"], 0)}<small>{x["wy"]}{T(" 年", "")}</small></td><td>{T(f"{x["x"]:.1f} 万", f"${x["x"] * 1e4:,.0f}")}</td></tr>' for x in X)
    H += (f'<section><h2 data-s="mix">{T(f"股票里放两成黄金，最大回撤从 {abs(m0["dd"]):.0f}% 降到 {abs(m2["dd"]):.0f}%", f"A fifth in gold cuts the worst fall of a stock portfolio from {abs(m0["dd"]):.0f}% to {abs(m2["dd"]):.0f}%")}</h2>'
          f'<p class="sub" id="xsay">{T(f"2001 年以来，标普500（含分红）配一部分黄金，每年年初调回原来的比例。放两成黄金，年化收益从 {m0["a"]:.1f}% 变成 {m2["a"]:.1f}%。", f"The S&P 500 with dividends since 2001, with a share of gold put back to its weight each new year. A fifth in gold takes the yearly return from {m0["a"]:.1f}% to {m2["a"]:.1f}%.")}</p>'
          f'<div class="hw"><table class="ft"><thead><tr><th>{T("组合", "Mix")}</th><th>{T("年化收益", "A year")}</th><th style="text-align:left">{T("最大回撤", "Worst fall")}</th><th>{T("最差的一年", "Worst year")}</th><th>{T("一万美元变成", "$10,000 became")}</th></tr></thead><tbody>{rows}</tbody></table></div>'
          f'<p class="nt">{T("没有扣手续费和税。这段时间从 2001 年的低金价算起，黄金本身涨得多，换一个起点结果会差一些。", "No fees or taxes. The period starts from the low gold price of 2001, which flatters gold; another start would look less good.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/calculator/portfolio.html?w_spx=25&amp;w_bond=25&amp;w_gold=25&amp;w_cash=25">{T("换成自己的比例算一算", "Try your own mix")}</a></p></section>')

    qas = [(T("黄金历史最高价是多少？", "What is gold's all-time high?"), T(f"按期货每天的收盘价是 ${G['ath']:,.0f} 一盎司，出现在 {day(G['ath_d'], 1)}。现在比它低 {abs(G['from_ath']):.1f}%。", f"${G['ath']:,.0f} an ounce on the futures' daily close, on {day(G['ath_d'], 0)}. The price is now {abs(G['from_ath']):.1f}% below it.")),
           (T("人民币金价怎么算？", "How is the yuan price worked out?"), T(f"美元金价乘以汇率，再除以 31.1035，因为一盎司是 31.1035 克。现在约 ¥{G['cny']:,.0f} 一克。上海黄金交易所的报价会比它高一点或低一点，金店的首饰价还要加上工费和品牌溢价。", f"The dollar price times the exchange rate, divided by 31.1035, the grams in an ounce: about ¥{G['cny']:,.0f} a gram now. The Shanghai Gold Exchange trades slightly above or below that, and jewellers add making charges on top.")),
           (T("为什么人民币金价和美元金价涨跌不一样？", "Why do the yuan and dollar prices move differently?"), T(f"差别来自汇率。人民币升值时，同样的美元金价换成人民币就变少。今年美元金价 {pct(yt)}，人民币金价 {pct(yc)}。", f"The exchange rate. When the yuan rises, the same dollar price is worth fewer yuan. This year gold is {pct(yt)} in dollars and {pct(yc)} in yuan.")),
           (T("金银比高就该买白银吗？", "Does a high ratio mean buy silver?"), T("不一定。比值高多半出现在经济不好的时候，白银的工业需求也弱，高位可以维持好几年。白银的波动也比黄金大得多。", "Not necessarily. High readings tend to come in weak economies, when industrial demand for silver is poor too, and can last for years. Silver also swings much more than gold."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"价格截至 {G["asof"]}，是纽约黄金期货近月合约的收盘价，来自雅虎财经；实际利率来自 FRED，截至 {G["tips_d"]}。每个交易日自动更新。仅供研究参考，不构成投资建议。", f"Prices to {G["asof"]}: closes of the front-month New York gold future, from Yahoo Finance. Real yields from FRED, to {G["tips_d"]}. Updated every trading day. For research only, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/gold/signals.html">{T("看技术信号", "Technical signals")}</a><a class="go" href="{p}/gold/etf.html">{T("黄金 ETF 怎么选", "Choosing a gold ETF")}</a><a class="go" href="{p}/returns/">{T("和其他资产比收益", "Against other assets")}</a></p></section>')
    s = G["series"]
    data = dict(real=s["real"], ratio=s["ratio"], med=round(G["ratio_med"], 1), dd=s["dd"], ddlo=-50, mon=show, mf=12, yf=40, md=1, vs=dict(n=vsn, y=vsy, f=50),
                era=[[en(a, b), round(t, 2)] for a, b, t, _x in E], band=[[nm(*RATIO[i]), round(r["s"]), round(r["g"]), round(r["win"])] for i, r in enumerate(R)], bnow=band,
                mix=[[wn(x["w"]), round(x["a"], 1), round(x["dd"])] for x in X],
                hold=[[T(h["z"], h["e"]), round(h["up"], 1), pct(h["med"], 0)] for h in HO], dca=[[yl(y), [round(x[0], 3) for x in q]] for y, q in dca], dcam=max(x[0] for _y, q in dca for x in q), dcn=dn)
    title = T("黄金价格走势：美元和人民币金价、实际利率、金银比、月度涨跌 | 珍兴资本", "Gold price: dollars and yuan, real yields, gold/silver ratio, monthly returns | ZX Capital")
    desc = T(f"国际金价 ${G['price']:,.0f}，约 ¥{G['cny']:,.0f} 一克，今年 {pct(yt)}，距历史高点 {pct(G['from_ath'])}。每月涨跌、持有多久不亏、每月定投结果、金银比、实际利率，以及股票里配多少黄金。",
             f"Gold is ${G['price']:,.0f} an ounce, {pct(yt)} this year and {pct(G['from_ath'])} from its record. Monthly returns, holding periods, monthly buying, the silver ratio, real yields and gold in a stock portfolio.")
    H = f"<script>var HD={zx_ui.dumps(hero[1])}</script>" + H
    return gb.write(lang, f"{p}/gold/", title, desc, T("黄金", "Gold"), H, data, qas, G["asof"], js=("price-hero.js",), css=("gold.css",))


# ---------------------------------------------------------------- funds
def etf(lang, d, G, rows, perf):
    """rows: assets_calc.etf_rows for the US, Hong Kong and mining funds; d["cn"]: the mainland funds."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    us = sorted((r for r in rows if r["mkt"] == "us" and r["aum"] and r["fee"] is not None), key=lambda r: -r["aum"])
    cn = sorted(d.get("cn") or [], key=lambda r: -r["cap"])
    ton = lambda v: v / G["price"] * ac.OZ_G / 1e6  # dollars -> tonnes  # noqa: E731
    tu, tc = sum(ton(r["aum"]) for r in us), sum(ton(r["cap"] / G["fx"]) for r in cn)
    y = lambda v: (f"{v / 1e8:,.0f} 亿元" if v >= 1e9 else f"{v / 1e8:,.1f} 亿元") if zh else f"¥{v / 1e9:,.1f}B" if v >= 1e9 else f"¥{v / 1e6:,.0f}M"  # noqa: E731
    H = tabs("/gold/etf.html", zh)
    H += (f'<header class="ph"><div><h1>{T("黄金 ETF", "Gold ETFs")}</h1><p class="sub">'
          + T(f"美股 {len(us)} 只一共约有 <b>{tu:,.0f} 吨</b>黄金，{us[0]['t']} 一家占 {ton(us[0]['aum']) / tu * 100:.0f}%。" + (f"A 股 {len(cn)} 只约 <b>{tc:,.0f} 吨</b>，{cn[0]['zh']}一家占 {cn[0]['cap'] / sum(r['cap'] for r in cn) * 100:.0f}%。" if cn else "") + "它们跟的是同一个金价，差别主要在费率。",
              f"{len(us)} US funds hold about <b>{tu:,.0f} tonnes</b> of gold, {ton(us[0]['aum']) / tu * 100:.0f}% of it in {us[0]['t']}." + (f" {len(cn)} mainland Chinese funds hold about <b>{tc:,.0f} tonnes</b>." if cn else "") + " They all follow the same price; the difference is mostly the fee.")
          + f'</p></div><div class="pf"><b class="n">{tu + tc:,.0f}</b><small>{T("吨黄金，按规模折算", "tonnes of gold, from fund assets")}</small></div></header>')
    lg = [(T("美股", "US"), "#a37a1f"), (T("A 股", "Mainland China"), "#5b62b8")]
    H += (f'<section style="padding-top:26px"><h2 data-s="funds">{T("黄金在哪几只基金里", "Where the gold sits")}</h2><div class="lg" style="margin-top:10px">{"".join(f"<span><i style=background:{c}></i>{n}</span>" for n, c in lg[:1 + bool(cn)])}</div><div class="tm2" id="tmap" style="margin-top:12px"></div></section>')

    def table(L, unit, k, big):
        """k: how much of the unit is a sum people put in (100,000 yuan or 10,000 dollars)"""
        fm = max(r["fee"] for r in L)
        out = ""
        for r in sorted(L, key=lambda r: (r["fee"], -big(r))):
            c = "cap" in r
            nm = (r["zh"] + "黄金 ETF" if zh else r["en"] + " gold ETF") if c else (r["zh"] if zh else r["en"])
            out += (f'<tr><td><b>{r["t"]}</b><small>{esc(nm)}</small></td><td style="text-align:left;width:32%"><span class="fb" style="width:{r["fee"] / fm * 68:.1f}%"></span>{r["fee"]:.2f}%</td><td><b>{unit}{r["fee"] / 100 * k:,.0f}</b></td>'
                    f'<td>{y(r["cap"]) if c else usd(r["aum"], zh)}</td>' + (f'<td>{y(r["amt"])}</td>' if c else "") + f'<td class="{cls(r["ytd"])}">{pct(r["ytd"])}</td><td class="{cls(r["y1"])}">{pct(r["y1"])}</td></tr>')
        h = [T("基金", "Fund"), T("年费率", "Yearly fee"), T("放 10 万元一年", "On ¥100,000") if "cap" in L[0] else T("放一万美元一年", "On $10,000"), T("规模", "Assets")] + ([T("一天成交", "Traded a day")] if "cap" in L[0] else []) + [T("今年", "This year"), T("近 1 年", "1 year")]
        return f'<div class="hw"><table class="ft fe{" cn" if "cap" in L[0] else ""}"><thead><tr>{"".join(f"<th{" style=text-align:left" if i == 1 else ""}>{x}</th>" for i, x in enumerate(h))}</tr></thead><tbody>{out}</tbody></table></div>'

    mainland = american = ""
    if cn:
        lo, hi = min(r["fee"] for r in cn), max(r["fee"] for r in cn)
        cheap = [r for r in cn if r["fee"] == lo]
        c0 = cheap[0]
        ahead = [i for i, r in enumerate(cn) if r["fee"] == lo][0]
        mainland = (f'<section class="{{0}}"><h2 data-s="feec">{T(f"A 股：同样的黄金，管理费一年从 {lo:.2f}% 到 {hi:.2f}%", f"Mainland China: the same gold for {lo:.2f}% to {hi:.2f}% a year")}</h2>'
                    f'<p class="sub">{T(f"放 10 万元，一年最多差 {(hi - lo) * 1000:,.0f} 元。" + (f"规模最大的 {ahead} 只都收 {cn[0]["fee"]:.2f}%。" if ahead > 1 and len({r["fee"] for r in cn[:ahead]}) == 1 else "") + f"最便宜的一档里，规模最大的是{c0["zh"]} {c0["t"]}，{y(c0["cap"])}。买卖金额很大的话，也要看成交是不是活跃。", f"On ¥100,000 that is up to ¥{(hi - lo) * 1000:,.0f} a year." + (f" The {ahead} largest all charge {cn[0]["fee"]:.2f}%." if ahead > 1 and len({r["fee"] for r in cn[:ahead]}) == 1 else "") + f" The largest in the cheapest group is {c0["en"]} {c0["t"]}, with {y(c0["cap"])}. For large orders, turnover matters too.")}</p>'
                    + table(cn, "¥", 1e5, lambda r: r["cap"]) + f'<p class="nt">{T(f"费率是管理费加托管费，从基金净值里每天扣，不用另外交。规模按收盘价乘份额算，截至 {max(r["asof"] for r in cn)}。", f"Fees are management plus custody, taken from the fund daily. Assets are units times the closing price, to {max(r["asof"] for r in cn)}.")}</p></section>')
    f0, f1 = min(us, key=lambda r: r["fee"]), max(us, key=lambda r: r["fee"])
    american = (f'<section class="{{1}}"><h2 data-s="fee">{T(f"美股：放一万美元，一年管理费从 ${f0["fee"] * 100:.0f} 到 ${f1["fee"] * 100:.0f}", f"United States: on $10,000, a year costs from ${f0["fee"] * 100:.0f} to ${f1["fee"] * 100:.0f}")}</h2>'
                f'<p class="sub">{T(f"最便宜的是 {f0["t"]}，最贵的是 {f1["t"]}。{f1["t"]} 成交最活跃，适合短线和期权，长期拿着费率更要紧。" if f1["t"] == "GLD" else f"最便宜的是 {f0["t"]}，最贵的是 {f1["t"]}。", f"{f0["t"]} is the cheapest and {f1["t"]} the dearest." + (" GLD trades the most, which suits short-term trades and options; for holding, the fee matters more." if f1["t"] == "GLD" else ""))}</p>'
                + table(us, "$", 1e4, lambda r: r["aum"]) + "</section>")
    H += (mainland.format("light", "") + american.format("", "")) if zh else (american.format("", "light") + mainland.format("", ""))

    e = {k: [v for v in perf["v"][k] if v is not None][-1] for k in perf["s"]}
    dd = {k: float(((lambda s: s / s.cummax() - 1)(ac.s_(d, k)[lambda s: s.index >= perf["since"]])).min() * 100) for k in ("GC=F", "GDX", "GDXJ")}
    H += (f'<section class="light"><h2 data-s="perf">{T("买黄金，还是买金矿股", "Gold or gold miners")}</h2>'
          f'<p class="sub" id="psay">{T(f"{day(perf["since"], 1)}投 100：黄金现在是 {e["GC=F"]:.0f}，大型金矿股 GDX 是 {e["GDX"]:.0f}，小型金矿股 GDXJ 是 {e["GDXJ"]:.0f}。中途最多跌过 {abs(dd["GC=F"]):.0f}%、{abs(dd["GDX"]):.0f}% 和 {abs(dd["GDXJ"]):.0f}%。", f"100 invested on {day(perf["since"], 0)}: gold {e["GC=F"]:.0f} now, large miners (GDX) {e["GDX"]:.0f}, small miners (GDXJ) {e["GDXJ"]:.0f}. On the way they fell as much as {abs(dd["GC=F"]):.0f}%, {abs(dd["GDX"]):.0f}% and {abs(dd["GDXJ"]):.0f}%.")}</p>'
          f'<div class="lg" id="plg" style="margin-top:14px"></div><svg class="ch" id="perf" style="height:380px;margin-top:10px" role="img" aria-label="{T("黄金和金矿股走势", "Gold and miners over time")}"></svg></section>')

    size = lambda r: "—" if not r["aum"] else (usd(r["aum"], 1).replace("美元", "港元") if zh else usd(r["aum"], 0).replace("$", "HK$")) if r["cur"] == "HKD" else usd(r["aum"], zh)  # noqa: E731
    tb = ""
    for k, n, c in (("hk", T("港股", "Hong Kong"), T("2840 就是美股的 GLD，同一只基金在香港挂牌，规模看 GLD。", "2840 is GLD itself, listed in Hong Kong as well; see GLD for its size.")),
                    ("miner", T("金矿股基金", "Gold miners"), T("持有的是矿业公司的股票，不是黄金，涨跌都比金价大。", "They hold shares in mining companies, not gold, and swing more than the metal."))):
        tb += f'<tr class="g"><th colspan="7">{n}<small>{c}</small></th></tr>'
        for r in (r for r in rows if r["mkt"] == k):
            tb += (f'<tr><td><b>{r["t"]}</b><small>{esc(r["zh"] if zh else r["en"])}</small></td><td>{r["price"]:,.2f} {r["cur"]}</td>' + "".join(f'<td class="{cls(r[q])}">{pct(r[q])}</td>' for q in ("d1", "ytd", "y1"))
                   + f'<td>{"—" if r["fee"] is None else f"{r["fee"]:.2f}%"}</td><td>{size(r)}</td></tr>')
    H += (f'<section><h2>{T("港股和金矿股", "Hong Kong and miners")}</h2><div class="hw" style="margin-top:0"><table class="ft"><thead><tr><th></th><th>{T("价格", "Price")}</th><th>{T("当日", "Day")}</th><th>{T("今年", "This year")}</th><th>{T("近 1 年", "1 year")}</th><th>{T("费率", "Fee")}</th><th>{T("规模", "Assets")}</th></tr></thead><tbody>{tb}</tbody></table></div></section>')

    pc = ac.periods(yuan(d))
    qas = [(T("A 股黄金 ETF 和美股的有什么不同？", "How do mainland funds differ from US ones?"), T(f"A 股的持有上海黄金交易所的现货合约，用人民币计价，所以还受汇率影响。近一年美元金价 {pct(G['per']['gold']['1y'])}，折成人民币是 {pct(pc['1y'])}。美股的持有存放在金库里的金条，用美元计价。", f"Mainland funds hold spot contracts of the Shanghai Gold Exchange and are priced in yuan, so the exchange rate matters too. Over the past year gold is {pct(G['per']['gold']['1y'])} in dollars and {pct(pc['1y'])} in yuan. US funds hold bars in vaults and are priced in dollars.")),
           (T("费率差这么多，买最便宜的就行吗？", "Should I just buy the cheapest?"), T("长期拿着，费率低的更划算。如果金额大或者经常买卖，还要看成交额，成交少的基金买卖差价会大一些，可能抵消省下的费用。", "For holding, lower fees win. For large sums or frequent trades look at turnover as well: thinly traded funds have wider spreads that can cancel out the saving.")),
           (T("黄金 ETF 和买金条、首饰比呢？", "ETF, bars or jewellery?"), T("ETF 没有工费，随时能按市价卖出。金条要付加工费，回收时还有折价。首饰的工费和品牌溢价最高，更适合佩戴，不适合投资。", "A fund has no making charge and sells at the market price at any time. Bars carry a premium when bought and a discount when sold back. Jewellery costs the most over the metal and is better for wearing than investing.")),
           (T("在美国买黄金 ETF 怎么交税？", "How are gold ETFs taxed in the United States?"), T("持有实物黄金的基金按收藏品征税，拿满一年后卖出赚的钱，联邦税率最高 28%，比股票的 20% 高。金矿股基金按普通股票算。具体情况请问税务师。", "Funds holding physical gold are taxed as collectibles: gains after a year are taxed at up to 28% federally, against 20% for shares. Miners' funds are taxed like ordinary shares. Ask a tax adviser about your own case."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"美股和港股数据截至 {G["asof"]}，来自雅虎财经；A 股价格来自腾讯行情，费率来自天天基金。每个交易日自动更新。仅供研究参考，不构成投资建议。", f"US and Hong Kong data to {G["asof"]}, from Yahoo Finance; mainland prices from Tencent, fees from Eastmoney. Updated every trading day. For research only, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/gold/">{T("金价看板", "Gold dashboard")}</a><a class="go" href="{p}/btc/etf.html">{T("比特币 ETF", "Bitcoin ETFs")}</a></p></section>')
    tn = lambda v: f"{v:,.0f} 吨" if zh else f"{v:,.0f} t"  # noqa: E731
    share = lambda v: f"{v / (tu + tc) * 100:.1f}%"  # noqa: E731
    F = [dict(n=r["t"], v=ton(r["aum"]), l=r["zh"] if zh else r["en"], c=lg[0][1]) for r in us] + [dict(n=r["zh"] if zh else r["t"], v=ton(r["cap"] / G["fx"]), l=f'{r["zh"] if zh else r["en"]} {r["t"]}', c=lg[1][1]) for r in cn]
    fd = lambda L: [[(r["zh"] if zh else r["en"]) + " " + r["t"] if "cap" in r else r["t"], r["fee"], f'{r["fee"]:.2f}%', y(r["cap"]) if "cap" in r else r["zh"] if zh else r["en"]] for r in sorted(L, key=lambda r: (r["fee"], -(r.get("cap") or r.get("aum"))))]  # noqa: E731
    data = dict(zh=zh, funds=[dict(f, v=round(f["v"], 2), a=tn(f["v"]), p=share(f["v"])) for f in F], flg=lg[:1 + bool(cn)], aum=tn(tu + tc), aumn=T(f"{len(us) + len(cn)} 只基金合计", f"in {len(us) + len(cn)} funds"),
                fees=fd(us), feem=max(r["fee"] for r in us), feec=fd(cn), feecm=max([r["fee"] for r in cn] or [1]), perf={k: v for k, v in perf.items() if k != "since"})
    title = T(f"黄金 ETF 怎么选：{len(us) + len(cn)} 只基金的费率、规模和收益对比 | 珍兴资本", f"Gold ETFs compared: fees, size and returns of {len(us) + len(cn)} funds | ZX Capital")
    desc = T((f"A 股 {len(cn)} 只黄金 ETF 的费率从 {min(r['fee'] for r in cn):.2f}% 到 {max(r['fee'] for r in cn):.2f}%，" if cn else "") + f"518880、518850、159934 和 GLD、IAU、GLDM、IAUM 的费率、规模、成交额和近一年收益对比，附港股黄金 ETF 和金矿股基金。",
             f"Fees, size and returns of GLD, IAU, GLDM, IAUM and other US gold ETFs, {len(cn)} mainland Chinese gold funds, Hong Kong funds and the miners' funds GDX and GDXJ.")
    return gb.write(lang, f"{p}/gold/etf.html", title, desc, T("黄金 ETF", "Gold ETFs"), H, data, qas, G["asof"])
