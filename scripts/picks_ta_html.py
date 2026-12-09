"""HTML for the technical section of a stock-pick page. G is the gen_picks module (helpers)."""
import json

import picks_ta as ta

CSS = r"""
.sigp{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:14px;margin:4px 0 16px}
.sigc{border:1px solid #1c2433;border-radius:16px;padding:18px 20px;background:#0b0f16;position:relative;overflow:hidden}
.sigc .lab{font-size:24px;font-weight:700;letter-spacing:-.01em;margin:2px 0 2px}
.sigc .sc{font:700 15px 'Space Mono',monospace;color:#cbd5e1}
.sigc small{display:block;font-size:12px;color:#64748b}
.sigc .since{font-size:13.5px;color:#cbd5e1;margin-top:12px;line-height:1.7}
.gauge{position:relative;height:10px;border-radius:5px;margin:14px 0 6px;background:linear-gradient(90deg,var(--gs) 0%,#334155 50%,var(--gb) 100%)}
html[lang=zh] .gauge{--gb:#f04a5a;--gs:#16c784}html[lang=en] .gauge{--gb:#16c784;--gs:#f04a5a}
.gauge i{position:absolute;top:-5px;width:4px;height:20px;border-radius:2px;background:#fff;box-shadow:0 0 0 2px #06080d;transform:translateX(-2px)}
.gauge+div{display:flex;justify-content:space-between;font:11px 'Space Mono',monospace;color:#64748b}
html[lang=zh] .tb2,html[lang=zh] .tb1{color:#f04a5a}html[lang=zh] .ts1,html[lang=zh] .ts2{color:#16c784}
html[lang=en] .tb2,html[lang=en] .tb1{color:#16c784}html[lang=en] .ts1,html[lang=en] .ts2{color:#f04a5a}
.tn0{color:#cbd5e1}
.sigf{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:#161d2a;border:1px solid #161d2a;border-radius:16px;overflow:hidden}
.sigf div{background:#0b0f16;padding:12px 14px}
.sigf small{display:block;font-size:11.5px;color:#64748b;margin-bottom:4px}
.sigf b{font:600 15px 'Space Mono',monospace;color:#e2e8f0}
.chip{display:inline-block;font-size:11.5px;font-weight:600;border-radius:999px;padding:3px 9px;border:1px solid currentColor;line-height:1.2;white-space:nowrap}
.pcard>.chip,.pcard.ph>.chip{position:absolute;top:14px;right:14px;background:rgba(6,8,13,.8);z-index:2}
.recl{font-size:13.5px;color:#94a3b8;line-height:1.85;background:#0b0f16;border:1px solid #161d2a;border-left:3px solid #60a5fa;border-radius:12px;padding:12px 16px;margin:-6px 0 16px}
.recl b{color:#e2e8f0;font-family:'Space Mono',monospace}
.lv2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.lv2 .ut{margin-bottom:12px}
.ut td.now{color:#fff;font-weight:700;background:rgba(96,165,250,.1)}
.anb{display:flex;height:12px;border-radius:6px;overflow:hidden;margin:8px 0 6px}
.anb span{display:block}
html[lang=zh] .anb{--ab:#f04a5a;--as:#16c784}html[lang=en] .anb{--ab:#16c784;--as:#f04a5a}
.faq details{border:1px solid #161d2a;border-radius:12px;background:#0b0f16;margin-bottom:8px;padding:0 16px}
.faq summary{cursor:pointer;font-size:14.5px;color:#e2e8f0;padding:13px 0;font-weight:600}
.faq p{font-size:14px;color:#cbd5e1;line-height:1.85;margin:0 0 14px}
@media(max-width:760px){.sigp,.lv2{grid-template-columns:1fr}}
"""

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,D=window.PD&&window.PD.ta,P=ZT.pct;if(!D||!$('tac'))return;
function fd(s){return Z?s.slice(0,4)+'年'+(+s.slice(5,7))+'月'+(+s.slice(8,10))+'日':s}
var rg=(document.querySelector('#tac_r button.on')||{dataset:{v:'1'}}).dataset.v,W=D.why;
function cut(){var ds=D.d,last=ds[ds.length-1],y=+last.slice(0,4),m=+last.slice(5,7),lim;
 if(rg==='0.5'){m-=6;if(m<1){m+=12;y-=1}lim=y+'-'+(m<10?'0':'')+m+last.slice(7)}else lim=(y-(+rg))+last.slice(4);
 var i=0;while(i<ds.length&&ds[i]<lim)i++;return i}
function draw(){var i0=cut(),ds=D.d.slice(i0),c=D.c.slice(i0),m50=D.m50.slice(i0).map(function(v){return v===null?NaN:v}),m200=D.m200.slice(i0).map(function(v){return v===null?NaN:v}),
 sc=D.s.slice(i0).map(function(v){return v===null?NaN:v}),AR={},marks=[];
 D.ar.forEach(function(a,k){if(a.i>=i0){AR[a.i-i0]=a;marks.push({i:a.i-i0,up:!!a.u,last:k===D.ar.length-1})}});
 var mo=function(i){return ds[i].slice(2,7)};
 ZT.line($('tac'),{n:ds.length,h:330,zero:false,xfmt:mo,yfmt:function(v){return '$'+ZT.grp(v,v<10?2:0)},marks:marks,
  series:[{ys:c,cls:'spx'},{ys:m50,cls:'s2',nodot:true},{ys:m200,cls:'s3',nodot:true}],
  tip:function(i){var a=AR[i],t=fd(ds[i])+'<br>'+(Z?'收盘 ':'Close ')+'<b>$'+ZT.grp(c[i],2)+'</b>'+(isFinite(sc[i])?'<br>'+(Z?'技术评分 ':'Score ')+'<b>'+(sc[i]>0?'+':'')+sc[i].toFixed(1)+'</b>':'');
   if(a){t+='<br><b>'+(a.u?(Z?'▲ 转为偏多':'▲ Turned bullish'):(Z?'▼ 转为偏空':'▼ Turned bearish'))+'</b>'+(a.w.length?'<br>'+(Z?'依据：':'On: ')+a.w.map(function(k){return W[k]}).join(Z?'、':', '):'')+
    '<br>'+(Z?'此后 20 个交易日 ':'Next 20 sessions ')+'<b>'+(a.f===null?(Z?'未满 20 天':'not yet'):P(a.f,1,1))+'</b>'+'<br>'+(Z?'至今 ':'Since ')+'<b>'+P(a.n,1,1)+'</b>'}return t}});
 ZT.line($('tas'),{n:ds.length,h:150,xfmt:mo,yfmt:function(v){return v.toFixed(0)},refs:[{y:1,t:''},{y:-1,t:''}],
  series:[{ys:sc,cls:'a1',area:true,nodot:true},{ys:sc,cls:'s2'}],tip:function(i){return fd(ds[i])+'<br>'+(Z?'技术评分 ':'Score ')+'<b>'+(isFinite(sc[i])?(sc[i]>0?'+':'')+sc[i].toFixed(1):'—')+'</b>'}})}
var el=$('tac_r');if(el)el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});rg=b.dataset.v;draw()});
var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;draw()}});
draw()})();
"""


def fs(x):
    x = 0.0 if abs(x) < 0.05 else x
    return f"{x:+.1f}"


def chip(r, zh, compact=False):
    z, e, c = ta.grade(r["score"])
    sc = r["score"]
    if compact:
        sym = "▲" if sc >= ta.ON else "▼" if sc <= -ta.ON else "●"
        tip = z if zh else e
        return f'<span class="chip t{c}" title="{tip}">{sym} {fs(sc)}</span>'
    short = z.replace("技术面", "") if zh else e
    return f'<span class="chip t{c}">{short} {fs(sc)}</span>'


def _d(x, zh):
    return f"{x.month} 月 {x.day} 日" if zh else f"{x:%b} {x.day}"


def narrative(G, zh, name, r):
    T, s, v = G.T, r["sess"], r["vals"]
    up = s["chg"] >= 0
    dv = s["dv"]
    vol_word = ""
    if dv is not None:
        if zh:
            vol_word = (f"成交 {s['v'] / 1e6:,.1f} 百万股，比前一日{'增加' if dv >= 0 else '减少'} {abs(dv):.0f}%"
                        + ("，放量上涨" if up and s["v"] > s["v20"] else "，放量下跌" if not up and s["v"] > s["v20"] else "，量能低于 20 日平均" if s["v"] < s["v20"] else "") + "。")
        else:
            vol_word = (f"Volume was {s['v'] / 1e6:,.1f} million shares, {'up' if dv >= 0 else 'down'} {abs(dv):.0f}% on the previous day"
                        + ("; a rise on above-average volume." if up and s["v"] > s["v20"] else "; a fall on above-average volume." if not up and s["v"] > s["v20"] else "; below the 20-day average." if s["v"] < s["v20"] else "."))
    p1 = T(zh, f"{name}在 {_d(s['d'], zh)} 收于 ${s['c']:,.2f}，较前一交易日{'上涨' if up else '下跌'} {abs(s['chg']):.2f}%，盘中最高 ${s['h']:,.2f}、最低 ${s['l']:,.2f}，振幅 {s['rng']:.1f}%。{vol_word}"
                  f"过去 10 个交易日 {s['ups']} 涨 {s['dns']} 跌，累计{'上涨' if s['p10'] >= 0 else '下跌'} {abs(s['p10']):.1f}%。",
           f"{name} closed at ${s['c']:,.2f} on {_d(s['d'], zh)}, {'up' if up else 'down'} {abs(s['chg']):.2f}% from the previous close, trading between ${s['l']:,.2f} and ${s['h']:,.2f} (a {s['rng']:.1f}% range). {vol_word} "
           f"Over the last 10 sessions it rose {s['ups']} times and fell {s['dns']}, {'gaining' if s['p10'] >= 0 else 'losing'} {abs(s['p10']):.1f}% in all.")
    c = s["c"]
    pos20 = T(zh, "站在" if c > v["ma20"] else "跌破", "above" if c > v["ma20"] else "below")
    pos50 = T(zh, "之上" if c > v["ma50"] else "之下", "above" if c > v["ma50"] else "below")
    cross = v["ma50"] > v["ma200"]
    rsi = v["rsi"]
    rsi_w = T(zh, "，进入超买区" if rsi > 70 else "，进入超卖区" if rsi < 30 else "", ", overbought" if rsi > 70 else ", oversold" if rsi < 30 else "")
    pv = r["pivot"]
    pv_t = ""
    if pv:
        pv_t = T(zh, f"最近一个确认的拐点是 {_d(pv['d'], zh)} 的{'低点' if pv['kind'] == 'bot' else '高点'}（${pv['px']:,.2f}），此后{'上涨' if pv['move'] >= 0 else '下跌'} {abs(pv['move']):.1f}%。",
                 f"The latest confirmed pivot is the {'low' if pv['kind'] == 'bot' else 'high'} of {_d(pv['d'], zh)} (${pv['px']:,.2f}); the price has {'risen' if pv['move'] >= 0 else 'fallen'} {abs(pv['move']):.1f}% since. ")
    z, e, _ = ta.grade(r["score"])
    chg = r["score"] - r["score_prev"]
    p2 = T(zh, f"价格{pos20} 20 日均线（${v['ma20']:,.2f}），位于 50 日均线（${v['ma50']:,.2f}）{pos50}；50 日均线{'在 200 日均线之上，中长期是多头排列' if cross else '在 200 日均线之下，中长期是空头排列'}。"
                  f"MACD {'在信号线之上' if v['macd'] > v['sig'] else '在信号线之下'}，RSI 为 {rsi:.0f}{rsi_w}。60 日趋势的年化斜率为 {v['slope']:+.0f}%。{pv_t}"
                  f"综合 8 项指标，技术评分为 {r['score']:+.1f}（满分 ±10），属于「{z}」，比前一日{'上升' if chg >= 0 else '下降'} {abs(chg):.1f} 分。",
           f"The price is {pos20} its 20-day average (${v['ma20']:,.2f}) and {pos50} its 50-day (${v['ma50']:,.2f}); the 50-day is {'above the 200-day, an uptrend over the medium term' if cross else 'below the 200-day, a downtrend over the medium term'}. "
           f"MACD is {'above' if v['macd'] > v['sig'] else 'below'} its signal line and RSI is {rsi:.0f}{rsi_w}. The 60-day trend slope is {v['slope']:+.0f}% a year. {pv_t}"
           f"Across eight indicators the score is {r['score']:+.1f} out of ±10, which reads as {e.lower()}, {'up' if chg >= 0 else 'down'} {abs(chg):.1f} from the previous day.")
    sup = r["sup"][0] if r["sup"] else None
    res = r["res"][0] if r["res"] else None
    lo, hi = r["rng3"]
    p3 = T(zh, (f"下方最近的成交密集支撑在 ${sup:,.2f}（{(sup / c - 1) * 100:.1f}%）" if sup else "下方近半年没有明显的成交密集区")
                  + (f"，上方阻力在 ${res:,.2f}（+{(res / c - 1) * 100:.1f}%）。" if res else f"，上方是近半年的成交空白区，参考一年高点 ${r['hi52']:,.2f}。")
                  + f"按过去一年 {r['vol']:.0f}% 的年化波动率估算，三个月后价格有九成可能落在 ${lo:,.0f} 到 ${hi:,.0f} 之间。这是正常波动的范围，不是对方向的预测。",
           (f"The nearest volume support is ${sup:,.2f} ({(sup / c - 1) * 100:.1f}%)" if sup else "There is no clear volume support below in the last six months")
           + (f", with resistance at ${res:,.2f} (+{(res / c - 1) * 100:.1f}%). " if res else f"; above lies thin volume, with the one-year high at ${r['hi52']:,.2f}. ")
           + f"At last year's {r['vol']:.0f}% volatility, there is a nine-in-ten chance the price is between ${lo:,.0f} and ${hi:,.0f} in three months. That is a range of normal swings, not a forecast of direction.")
    return [p1, p2, p3]


def section(G, lang, t, d, r, name):
    zh = lang == "zh"
    T, esc, pv, pt = G.T, G.esc, G.pv, G.pt
    z, e, cls = ta.grade(r["score"])
    la = r["last_arrow"]
    pos = (r["score"] + 10) / 20 * 100
    s = r["sess"]
    since = ""
    if la:
        since = T(zh, f"最近一次信号：<b>{'▲ 转为偏多' if la['up'] else '▼ 转为偏空'}</b>，{_d(la['d'], zh)}（${la['px']:,.2f}），此后 <b class=\"{'up' if la['since'] > 0 else 'dn'}\">{la['since']:+.1f}%</b>。",
                  f"Latest signal: <b>{'▲ turned bullish' if la['up'] else '▼ turned bearish'}</b> on {_d(la['d'], zh)} (${la['px']:,.2f}); <b class=\"{'up' if la['since'] > 0 else 'dn'}\">{la['since']:+.1f}%</b> since.")
        if (la["up"] and r["score"] < ta.ON) or (not la["up"] and r["score"] > -ta.ON):
            since += T(zh, " 评分已回到中性区间，下一个箭头要等评分再次越过 ±1。", " The score has since drifted back to neutral; the next arrow needs it to cross ±1 again.")
    h = G.h2(T(zh, "技术分析", "Technical analysis"), T(zh, f"根据截至 {_d(s['d'], zh)} 收盘的数据每天更新。评分方法和历史表现见本节末尾。", f"Updated daily from data to the {_d(s['d'], zh)} close. Method and track record at the end of this section."), "ta")
    h += (f'<div class="sigp"><div class="sigc"><small>{T(zh, "技术评分（−10 到 +10）", "Technical score (−10 to +10)")}</small>'
          f'<div class="lab t{cls}">{T(zh, z, e)}</div><span class="sc">{fs(r["score"])} / 10</span>'
          f'<div class="gauge"><i style="left:{pos:.1f}%"></i></div><div><span>−10</span><span>0</span><span>+10</span></div>'
          f'<div class="since">{since}</div></div>'
          f'<div class="sigf"><div><small>{T(zh, "收盘", "Close")}</small><b>${s["c"]:,.2f}</b></div><div><small>{T(zh, "当日", "Day")}</small><b>{pv(s["chg"], 2)}</b></div>'
          f'<div><small>RSI(14)</small><b>{r["vals"]["rsi"]:.0f}</b></div><div><small>{T(zh, "距 52 周高点", "From 52-week high")}</small><b>{pv((s["c"] / r["hi52"] - 1) * 100)}</b></div>'
          f'<div><small>{T(zh, "50 日均线", "50-day avg")}</small><b>${r["vals"]["ma50"]:,.2f}</b></div><div><small>{T(zh, "200 日均线", "200-day avg")}</small><b>${r["vals"]["ma200"]:,.2f}</b></div></div></div>')
    h += '<div class="pz">' + "".join(f"<p>{x}</p>" for x in narrative(G, zh, name, r)) + "</div>"
    rng = [("0.5", T(zh, "6 个月", "6M")), ("1", T(zh, "1 年", "1Y")), ("3", T(zh, "3 年", "3Y"))]
    h += G.chart(T(zh, "走势与信号箭头", "Price with signal arrows"), "tac",
                 T(zh, "▲ 评分由中性或偏空转为偏多（≥ +1）的那天，▼ 转为偏空（≤ −1）的那天；两个箭头之间至少隔 10 个交易日。白框是最近一次。鼠标移到箭头上，可以看到当时的依据和之后 20 天的实际涨跌。",
                   "▲ marks the day the score turned bullish (≥ +1), ▼ the day it turned bearish (≤ −1), at least 10 sessions apart; the outlined one is the latest. Hover an arrow for the reasons and what followed over 20 sessions."),
                 G.seg("tac_r", rng, "1"), G.lg([("cpx", T(zh, "收盘价", "Close")), ("c2", T(zh, "50 日均线", "50-day")), ("c3", T(zh, "200 日均线", "200-day"))]))
    rc = r["rec"]

    def rline():
        a = T(zh, f"过去 3 年这只股票出现了 <b>{rc['n_up']}</b> 个 ▲ 和 <b>{rc['n_dn']}</b> 个 ▼。", f"In the last three years this stock had <b>{rc['n_up']}</b> ▲ and <b>{rc['n_dn']}</b> ▼ arrows. ")
        if rc["up_avg"] is not None:
            a += T(zh, f"▲ 之后 20 个交易日平均 <b>{rc['up_avg']:+.1f}%</b>，上涨的占 {rc['up_win']:.0f}%；",
                   f"After a ▲ the next 20 sessions averaged <b>{rc['up_avg']:+.1f}%</b>, rising {rc['up_win']:.0f}% of the time; ")
        if rc["dn_avg"] is not None:
            a += T(zh, f"▼ 之后平均 <b>{rc['dn_avg']:+.1f}%</b>，下跌的占 {rc['dn_win']:.0f}%。", f"after a ▼ they averaged <b>{rc['dn_avg']:+.1f}%</b>, falling {rc['dn_win']:.0f}% of the time. ")
        a += T(zh, f"作为对照，同期随便哪天买入、持有 20 天平均 <b>{rc['base']:+.1f}%</b>，上涨的占 {rc['base_win']:.0f}%。",
               f"For comparison, buying on any day and holding 20 sessions averaged <b>{rc['base']:+.1f}%</b>, rising {rc['base_win']:.0f}% of the time. ")
        good = rc["up_avg"] is not None and rc["up_avg"] > rc["base"] + 1
        a += T(zh, "这只股票上 ▲ 的表现好于随便买入。" if good else "▲ 并没有明显好于随便买入：在长期上涨的股票里，趋势信号常常只是跟着价格走。",
               "Here the ▲ beat a random entry." if good else "The ▲ did not clearly beat a random entry; in a stock that rises over time, trend signals often just follow the price.")
        return a
    h += f'<div class="recl">{rline()}</div>'
    h += G.chart(T(zh, "技术评分的变化", "The score over time"), "tas", T(zh, "虚线是 ±1：高于 +1 为偏多，低于 −1 为偏空。", "Dashed lines at ±1: above +1 reads bullish, below −1 bearish."))

    # components
    rows = ""
    vals = r["vals"]
    desc = {"ma20": f"${vals['ma20']:,.2f}", "ma50": f"${vals['ma50']:,.2f}", "cross": f"${vals['ma50']:,.0f} / ${vals['ma200']:,.0f}",
            "macd": f"{vals['macd']:+.2f} / {vals['sig']:+.2f}", "trend": f"{vals['slope']:+.0f}%", "rsi": f"{vals['rsi']:.0f}",
            "pivot": (T(zh, "低点 ", "low ") if r["pivot"] and r["pivot"]["kind"] == "bot" else T(zh, "高点 ", "high ")) + (_d(r["pivot"]["d"], zh) if r["pivot"] else ""),
            "vol": T(zh, f"{s['v'] / s['v20']:.1f} 倍均量", f"{s['v'] / s['v20']:.1f}× avg")}
    for k, w, zn, en in ta.COMP:
        cv = r["comp"][k]
        rd = T(zh, "偏多", "Bullish") if cv > 0.05 else T(zh, "偏空", "Bearish") if cv < -0.05 else T(zh, "中性", "Neutral")
        c2 = "up" if cv > 0.05 else "dn" if cv < -0.05 else ""
        rows += f'<tr><td>{T(zh, zn, en)}</td><td>{desc[k]}</td><td class="{c2}">{rd}</td><td>{cv * w:+.1f}</td><td class="mut">±{w:g}</td></tr>'
    h += ('<div class="ut"><table><thead><tr><th>' + T(zh, "指标", "Indicator") + "</th><th>" + T(zh, "当前值", "Now") + "</th><th>" + T(zh, "读数", "Reading")
          + "</th><th>" + T(zh, "得分", "Points") + "</th><th>" + T(zh, "满分", "Max") + f"</th></tr></thead><tbody>{rows}"
          + f'<tr class="me"><td>{T(zh, "合计", "Total")}</td><td></td><td class="t{cls}">{T(zh, z, e)}</td><td>{r["score"]:+.1f}</td><td class="mut">±10</td></tr></tbody></table></div>')

    # levels
    c = s["c"]
    lv = [(T(zh, f"阻力 {i + 1}", f"Resistance {i + 1}"), x) for i, x in enumerate(r["res"])][::-1] + [(T(zh, "现价", "Price"), c)] + [(T(zh, f"支撑 {i + 1}", f"Support {i + 1}"), x) for i, x in enumerate(r["sup"])]
    t1 = "".join(f'<tr><td{" class=now" if n_ == T(zh, "现价", "Price") else ""}>{n_}</td><td{" class=now" if n_ == T(zh, "现价", "Price") else ""}>${x:,.2f}</td><td>{"" if x == c else pt((x / c - 1) * 100)}</td></tr>' for n_, x in lv)
    pvt = r["piv"]
    t2 = "".join(f"<tr><td>{n_}</td><td>${pvt[k]:,.2f}</td><td>{pt((pvt[k] / c - 1) * 100)}</td></tr>" for k, n_ in (("R2", "R2"), ("R1", "R1"), ("P", T(zh, "枢轴 P", "Pivot P")), ("S1", "S1"), ("S2", "S2")))
    fib = "".join(f"<tr><td>{k}</td><td>${x:,.2f}</td><td>{pt((x / c - 1) * 100)}</td></tr>" for k, x in r["fib"].items())
    hd = lambda a: '<div class="ut"><table><thead><tr><th>' + a + "</th><th>" + T(zh, "价格", "Price") + "</th><th>" + T(zh, "距现价", "Distance") + "</th></tr></thead><tbody>"
    h += G.h2(T(zh, "支撑、阻力与波动区间", "Support, resistance and ranges"),
              T(zh, "成交密集区按近半年每个价位累计的成交量计算；枢轴点按最近一个交易日的高低收计算，常用来看下一交易日。", "Volume levels pile up six months of volume by price; pivot points use the last session's high, low and close and are read for the next session."))
    lo, hi = r["rng3"]
    h += (f'<div class="lv2"><div>{hd(T(zh, "成交密集区", "Volume levels"))}{t1}</tbody></table></div>{hd(T(zh, f"斐波那契回撤（52 周 ${r["lo52"]:,.0f}–${r["hi52"]:,.0f}）", f"Fibonacci (52-week ${r["lo52"]:,.0f}–${r["hi52"]:,.0f})"))}{fib}</tbody></table></div></div>'
          f'<div>{hd(T(zh, "下一交易日枢轴点", "Next-session pivots"))}{t2}</tbody></table></div>'
          f'<div class="mgrid" style="grid-template-columns:1fr 1fr">'
          f'<div><small>{T(zh, "下一交易日常见波动（±1 ATR）", "Typical next-day range (±1 ATR)")}</small><b>${c - r["atr"]:,.2f} – ${c + r["atr"]:,.2f}</b></div>'
          f'<div><small>{T(zh, "波动止损参考（现价 − 2 ATR）", "Volatility stop (price − 2 ATR)")}</small><b>${c - 2 * r["atr"]:,.2f}</b></div>'
          f'<div><small>{T(zh, "三个月 90% 区间", "Three-month 90% range")}</small><b>${lo:,.0f} – ${hi:,.0f}</b></div>'
          f'<div><small>{T(zh, "年化波动率（近一年）", "Volatility (1 year)")}</small><b>{r["vol"]:.0f}%</b></div></div></div></div>')

    # analysts
    st = d["street"].get(t, {})
    rat = st.get("ratings", [])
    tg = st.get("target", {})
    faq_an = ""
    if rat or tg:
        cnt = {"buy": 0, "hold": 0, "sell": 0}
        for x in rat:
            cnt[ta.grade_bucket(x["to"])] += 1
        tot = sum(cnt.values()) or 1
        h += G.h2(T(zh, "分析师评级", "Analyst ratings"), T(zh, "近 90 天内各家机构最新的一次评级，来自 Yahoo Finance。", "Each firm's latest rating in the past 90 days, via Yahoo Finance."))
        bar = (f'<div class="anb"><span style="width:{cnt["buy"] / tot * 100:.1f}%;background:var(--ab)"></span><span style="width:{cnt["hold"] / tot * 100:.1f}%;background:#475569"></span>'
               f'<span style="width:{cnt["sell"] / tot * 100:.1f}%;background:var(--as)"></span></div>')
        mean = tg.get("mean")
        h += (f'<div class="sigp" style="grid-template-columns:1fr 1fr"><div class="sigc"><small>{T(zh, f"{len(rat)} 家机构", f"{len(rat)} firms")}</small>'
              f'<div class="lab">{T(zh, f"{cnt["buy"]} 买入 · {cnt["hold"]} 持有 · {cnt["sell"]} 卖出", f"{cnt["buy"]} Buy · {cnt["hold"]} Hold · {cnt["sell"]} Sell")}</div>{bar}</div>'
              f'<div class="sigf"><div><small>{T(zh, "平均目标价", "Mean target")}</small><b>{f"${mean:,.0f}" if mean else "—"}</b></div>'
              f'<div><small>{T(zh, "较现价", "vs price")}</small><b>{pv((mean / c - 1) * 100) if mean else "—"}</b></div>'
              f'<div><small>{T(zh, "最高目标价", "High")}</small><b>{f"${tg["high"]:,.0f}" if tg.get("high") else "—"}</b></div>'
              f'<div><small>{T(zh, "最低目标价", "Low")}</small><b>{f"${tg["low"]:,.0f}" if tg.get("low") else "—"}</b></div></div></div>')
        act = {"up": T(zh, "上调", "Upgrade"), "down": T(zh, "下调", "Downgrade"), "main": T(zh, "维持", "Maintained"), "init": T(zh, "首次覆盖", "Initiated"), "reit": T(zh, "重申", "Reiterated")}
        rows = "".join(f'<tr><td>{x["date"]}</td><td>{esc(x["firm"])}</td><td>{esc(x["to"])}</td><td class="mut">{act.get(x["action"], esc(x["action"]))}{(" · " + esc(x["frm"])) if x["frm"] and x["frm"] != x["to"] else ""}</td><td>{f"${x["pt"]:,.0f}" if x["pt"] else "—"}</td></tr>' for x in rat[:15])
        if rows:
            h += ('<details class="yt"><summary>' + T(zh, f"查看 {len(rat)} 家机构的评级明细", f"All {len(rat)} ratings") + '</summary><div class="ut"><table><thead><tr><th>' + T(zh, "日期", "Date") + "</th><th>"
                  + T(zh, "机构", "Firm") + "</th><th>" + T(zh, "评级", "Rating") + "</th><th>" + T(zh, "动作", "Action") + "</th><th>" + T(zh, "目标价", "Target") + f"</th></tr></thead><tbody>{rows}</tbody></table></div></details>")
        faq_an = T(zh, f"近 90 天有 {len(rat)} 家机构给出评级：{cnt['buy']} 家买入、{cnt['hold']} 家持有、{cnt['sell']} 家卖出" + (f"，平均目标价 ${mean:,.0f}，较现价 {pt((mean / c - 1) * 100)}。" if mean else "。"),
                   f"{len(rat)} firms rated it in the past 90 days: {cnt['buy']} buy, {cnt['hold']} hold, {cnt['sell']} sell" + (f"; the mean target is ${mean:,.0f}, {pt((mean / c - 1) * 100)} from the price." if mean else "."))

    # insiders
    ins = st.get("insider", [])
    if ins:
        b = [x for x in ins if ta.insider_kind(x["text"]) == "buy"]
        sl = [x for x in ins if ta.insider_kind(x["text"]) == "sell"]
        h += G.h2(T(zh, "内部人交易（近 6 个月）", "Insider trades (6 months)"),
                  T(zh, "高管和董事按 SEC 规定披露的买卖（Form 4），来自 Yahoo Finance。大公司高管按计划定期卖股很常见，买入更值得留意。",
                    "Executives' and directors' Form 4 filings, via Yahoo Finance. Scheduled selling is routine at large companies; buying is the rarer signal."))
        h += (f'<div class="mgrid"><div><small>{T(zh, "买入笔数", "Buys")}</small><b>{len(b)}</b></div><div><small>{T(zh, "买入金额", "Bought")}</small><b>{G.money(sum(x["value"] for x in b), zh) if b else "—"}</b></div>'
              f'<div><small>{T(zh, "卖出笔数", "Sales")}</small><b>{len(sl)}</b></div><div><small>{T(zh, "卖出金额", "Sold")}</small><b>{G.money(sum(x["value"] for x in sl), zh) if sl else "—"}</b></div></div>')
        kind = {"buy": T(zh, "买入", "Buy"), "sell": T(zh, "卖出", "Sale"), "other": T(zh, "授予/其他", "Award/other")}
        rows = "".join(f'<tr><td>{x["date"]}</td><td>{esc(x["who"].title())}</td><td class="mut">{esc(x["pos"])}</td><td class="{"up" if ta.insider_kind(x["text"]) == "buy" else "dn" if ta.insider_kind(x["text"]) == "sell" else ""}">{kind[ta.insider_kind(x["text"])]}</td><td>{x["shares"]:,.0f}</td><td>{G.money(x["value"], zh) if x["value"] else "—"}</td></tr>' for x in ins[:12])
        h += ('<details class="yt"><summary>' + T(zh, "查看最近的交易明细", "Recent filings") + '</summary><div class="ut"><table><thead><tr><th>' + T(zh, "日期", "Date") + "</th><th>" + T(zh, "姓名", "Name") + "</th><th>" + T(zh, "职位", "Role")
              + "</th><th>" + T(zh, "类型", "Type") + "</th><th>" + T(zh, "股数", "Shares") + "</th><th>" + T(zh, "金额", "Value") + f"</th></tr></thead><tbody>{rows}</tbody></table></div></details>")

    # method + FAQ
    h += ('<section class="notes"><h2>' + T(zh, "评分方法", "How the score works") + "</h2>"
          + "<div><b>" + T(zh, "8 项指标加权", "Eight weighted indicators") + "</b>" + T(zh, "价格与 20 日、50 日均线，50 日与 200 日均线，MACD，60 日趋势斜率各占 ±1.5 分；RSI 和最近确认的拐点各占 ±1 分；量价配合占 ±0.5 分，合计 ±10 分。", "Price vs the 20- and 50-day averages, the 50- vs 200-day, MACD and the 60-day slope count ±1.5 each; RSI and the latest confirmed pivot ±1; price-volume ±0.5; ±10 in all.") + "</div>"
          + "<div><b>" + T(zh, "不看未来", "No look-ahead") + "</b>" + T(zh, "每一天的评分只用当天收盘前已知的数据；拐点要等之后 5 个交易日确认后才计入。所以图上的箭头就是当时评分给出的信号，历史表现是真实记录。", "Each day's score uses only data known by that close, and a pivot counts only after five more sessions confirm it, so the arrows are what the score said at the time and the record is genuine.") + "</div>"
          + "<div><b>" + T(zh, "它不是买卖建议", "Not a recommendation") + "</b>" + T(zh, "技术评分只描述价格和成交量的状态，不考虑估值、财报和新闻。从历史表现看，大多数时候它并不比随便买入强多少。", "The score describes price and volume only, not valuation, earnings or news, and its record mostly shows little edge over a random entry.") + "</div>"
          + "<div><b>" + T(zh, "持续调整", "Work in progress") + "</b>" + T(zh, "指标和权重会根据各只股票的历史表现继续调整，调整后会在这里说明。", "Indicators and weights will be tuned as the record builds; changes will be noted here.") + "</div></section>")
    faq = [(T(zh, f"{name}现在技术面偏多还是偏空？", f"Is {name} technically bullish or bearish now?"),
            T(zh, f"截至 {_d(s['d'], zh)} 收盘，技术评分为 {r['score']:+.1f}（−10 到 +10），属于「{z}」。", f"As of the {_d(s['d'], zh)} close the score is {r['score']:+.1f} on a −10 to +10 scale: {e.lower()}.") + " " + since.replace("<b>", "").replace("</b>", "").replace('<b class="up">', "").replace('<b class="dn">', "")),
           (T(zh, f"{name}的支撑位和阻力位在哪里？", f"Where are {name}'s support and resistance?"),
            T(zh, (f"最近的成交密集支撑在 ${r['sup'][0]:,.2f}" if r["sup"] else "下方近半年没有明显的成交密集支撑") + (f"，阻力在 ${r['res'][0]:,.2f}" if r["res"] else f"，上方参考一年高点 ${r['hi52']:,.2f}") + f"；下一交易日枢轴点 ${pvt['P']:,.2f}。",
              (f"Nearest volume support ${r['sup'][0]:,.2f}" if r["sup"] else "No clear volume support below") + (f", resistance ${r['res'][0]:,.2f}" if r["res"] else f", one-year high ${r['hi52']:,.2f}") + f"; next-session pivot ${pvt['P']:,.2f}.")),
           (T(zh, f"{name}的 52 周最高和最低价是多少？", f"What are {name}'s 52-week high and low?"),
            T(zh, f"52 周最高 ${r['hi52']:,.2f}，最低 ${r['lo52']:,.2f}，现价距最高点 {pt((c / r['hi52'] - 1) * 100)}。", f"High ${r['hi52']:,.2f}, low ${r['lo52']:,.2f}; the price is {pt((c / r['hi52'] - 1) * 100)} from the high."))]
    if faq_an:
        faq.append((T(zh, f"分析师怎么看{name}？", f"What do analysts say about {name}?"), faq_an))
    h += G.h2(T(zh, "常见问题", "FAQ")) + '<div class="faq">' + "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq) + "</div>"
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    h += '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
    why = {k: T(zh, zn, en) for k, w, zn, en in ta.COMP}
    data = dict(r["chart"], why=why)
    return h, data
