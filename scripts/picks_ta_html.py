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
.evk{font-size:12px;color:#94a3b8;display:flex;flex-wrap:wrap;gap:4px 12px;margin:2px 0 6px}
.evk i{display:inline-grid;place-items:center;width:17px;height:17px;border-radius:50%;border:1px solid #64748b;font:600 9.5px system-ui,sans-serif;font-style:normal;color:#cbd5e1;margin-right:4px;background:#111827}
.evk i.eE{border-color:#a78bfa}.evk i.eH{border-color:#f0a050}.evk i.eL{border-color:#60a5fa}
.mac3{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:#161d2a;border:1px solid #161d2a;border-radius:16px;overflow:hidden}
.mac3 div{background:#0b0f16;padding:14px 16px}.mac3 small{display:block;font-size:11.5px;color:#64748b;margin-bottom:4px}
.mac3 b{font:600 17px 'Space Mono',monospace;color:#e2e8f0;margin-right:8px}.mac3 span{font-size:12px;font-weight:600}.mac3 p{font-size:12.5px;color:#94a3b8;margin:6px 0 0;line-height:1.6}
.zt .ph2{font-size:20px;color:#f1f5f9;margin:40px 2px 8px;letter-spacing:-.01em;scroll-margin-top:80px}
.pz p{font-size:15.5px;color:#cbd5e1;line-height:1.95;margin:0 0 14px}
.mgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:#161d2a;border:1px solid #161d2a;border-radius:14px;overflow:hidden;margin-bottom:16px}
.mgrid div{background:#0b0f16;padding:12px 14px}.mgrid small{display:block;font-size:11.5px;color:#64748b;margin-bottom:4px}.mgrid b{font:600 14.5px 'Space Mono',monospace;color:#e2e8f0}
@media(max-width:760px){.mac3,.mgrid{grid-template-columns:1fr 1fr}}
.faq details{border:1px solid #161d2a;border-radius:12px;background:#0b0f16;margin-bottom:8px;padding:0 16px}
.faq summary{cursor:pointer;font-size:14.5px;color:#e2e8f0;padding:13px 0;font-weight:600}
.faq p{font-size:14px;color:#cbd5e1;line-height:1.85;margin:0 0 14px}
@media(max-width:760px){.sigp,.lv2{grid-template-columns:1fr}}
"""

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,D=window.PD&&window.PD.ta,P=ZT.pct;if(!D||!$('tac'))return;
function fd(s){return Z?s.slice(0,4)+'年'+(+s.slice(5,7))+'月'+(+s.slice(8,10))+'日':s}
var rg=(document.querySelector('#tac_r button.on')||{dataset:{v:'3'}}).dataset.v;
var EL=Z?{E:'财',H:'高',L:'低',G:'金',D:'死'}:{E:'E',H:'H',L:'L',G:'G',D:'D'};
function cut(){var ds=D.d,last=ds[ds.length-1],y=+last.slice(0,4),lim=(y-(+rg))+last.slice(4);
 var i=0;while(i<ds.length&&ds[i]<lim)i++;return i}
var AN={up:['超跌反弹','Oversold rebound'],mup:['美元与利率转为顺风','Dollar and rates turn supportive'],mdn:['美元与利率转为逆风','Dollar and rates turn adverse'],dtr:['下跌趋势中走弱','Weakening in a downtrend'],m200:['跌破 200 日均线','Broke below the 200-day']};
function nm(a){if(a.w.mac)return (a.u?'▲ ':'▽ ')+AN[a.w.k][Z?0:1]+(a.u?'':(Z?'（风险提示）':' (risk marker)'));return a.u?(Z?'▲ 超跌反弹':'▲ Oversold rebound'):(Z?'▽ 急跌风险提示':'▽ Sharp-drop risk')}
function mline(m){var s=function(v){return v>0?(Z?'有利':'helps'):v<0?(Z?'不利':'hurts'):(Z?'中性':'neutral')};
 return Z?'美元 '+s(m.usd)+'，实际利率 '+s(m.rr)+'，降息预期 '+s(m.fed)+'（合计 '+(m.m>0?'+':'')+m.m+'）':'Dollar '+s(m.usd)+', real yield '+s(m.rr)+', rate path '+s(m.fed)+' (total '+(m.m>0?'+':'')+m.m+')'}
function why(a){var w=a.w;
 if(w.k==='mup')return Z?'美元、实际利率和降息预期的综合分升到 +'+w.mac.m:'Macro score rose to +'+w.mac.m;
 if(w.k==='mdn')return Z?'美元、实际利率和降息预期的综合分降到 '+w.mac.m:'Macro score fell to '+w.mac.m;
 if(w.k==='dtr')return Z?'下降趋势中 RSI 跌破 50，宏观综合分为负':'RSI broke 50 in a downtrend with the macro score negative';
 if(w.k==='m200')return Z?'价格跌破 200 日均线':'Price fell through the 200-day average';
 if(a.u)return (Z?'RSI 低至 '+w.rsi.toFixed(1)+' 后首次收涨':'RSI fell to '+w.rsi.toFixed(1)+', then the first up close')+(a.st?(w.vix>30?(Z?'，VIX '+w.vix.toFixed(0)+'，市场恐慌':', VIX '+w.vix.toFixed(0)+', market panic'):(Z?'，标普 500 在 200 日线下':', S&P 500 under its 200-day')):'');
 if(w.k==='mkt')return Z?'个股与标普 500 都处在下降趋势，RSI 跌破 50':'Stock and S&P 500 both in downtrends, RSI broke below 50';
 if(w.k==='vix')return Z?'个股处在下降趋势，VIX 升到 '+w.vix.toFixed(0)+'，股价在 50 日线下':'Stock in a downtrend, VIX up to '+w.vix.toFixed(0)+', price under the 50-day';
 return Z?'波动率升到平时的 '+w.vr.toFixed(1)+' 倍，股价在 50 日线下且收跌':'Volatility at '+w.vr.toFixed(1)+'x its usual level, price under the 50-day, down close'}
function evt(e){if(e.k==='E')return (Z?'财报发布':'Earnings release')+(e.m===null||e.m===undefined?'':(Z?'，前后两日股价 ':', two-day move ')+'<b>'+P(e.m,1,1)+'</b>');
 return {H:Z?'创 52 周新高（$'+ZT.grp(e.p,2)+'）':'New 52-week high ($'+ZT.grp(e.p,2)+')',L:Z?'创 52 周新低（$'+ZT.grp(e.p,2)+'）':'New 52-week low ($'+ZT.grp(e.p,2)+')',
  G:Z?'50 日线上穿 200 日线（金叉）':'50-day crossed above the 200-day',D:Z?'50 日线下穿 200 日线（死叉）':'50-day crossed below the 200-day'}[e.k]}
function draw(){var i0=cut(),ds=D.d.slice(i0),c=D.c.slice(i0),m50=D.m50.slice(i0).map(function(v){return v===null?NaN:v}),m200=D.m200.slice(i0).map(function(v){return v===null?NaN:v}),
 sc=D.s.slice(i0).map(function(v){return v===null?NaN:v}),AR=[],EV=[],marks=[],evs=[],n=ds.length,tol=Math.max(1,Math.round(n/160));
 D.ar.forEach(function(a,k){if(a.i>=i0){var b=Object.assign({},a,{j:a.i-i0});AR.push(b);marks.push({i:b.j,up:!!a.u,st:!!a.st&&!!a.u,risk:!a.u,last:k===D.ar.length-1})}});
 (D.ev||[]).forEach(function(e){if(e.i>=i0){var b=Object.assign({},e,{j:e.i-i0});EV.push(b);evs.push({i:b.j,t:EL[e.k],cls:'e'+e.k})}});
 function near(L,i){var best=null,bd=tol+1;L.forEach(function(a){var dd=Math.abs(a.j-i);if(dd<bd){bd=dd;best=a}});return best}
 var mo=function(i){return ds[i].slice(2,7)};
 ZT.line($('tac'),{n:n,h:340,zero:false,xfmt:mo,yfmt:function(v){return '$'+ZT.grp(v,v<10?2:0)},marks:marks,events:evs,
  series:[{ys:c,cls:'spx'},{ys:m50,cls:'s2',nodot:true},{ys:m200,cls:'s3',nodot:true}],
  tip:function(i){var a=near(AR,i),e=near(EV,i),t;if(a)i=a.j;else if(e)i=e.j;
   t=fd(ds[i])+'<br>'+(Z?'收盘 ':'Close ')+'<b>$'+ZT.grp(c[i],2)+'</b>';
   if(a){t+='<br><b>'+nm(a)+(a.st&&a.u?(Z?'（大箭头）':' (big arrow)'):'')+'</b><br>'+(Z?'依据：':'On: ')+why(a)+(a.w.mac?'<br><span class="mut">'+mline(a.w.mac)+'</span>':'')+
    '<br>'+(a.u?(Z?'此后 60 个交易日 ':'Next 60 sessions '):(Z?'此后 40 日内最大跌幅 ':'Worst drop in next 40 sessions '))+'<b>'+(a.f===null?(Z?'观察期未满':'still open'):P(a.f,1,1))+'</b>'+'<br>'+(Z?'至今 ':'Since ')+'<b>'+P(a.n,1,1)+'</b>'}
   if(e&&e.j===i)t+='<br><span class="mut">'+evt(e)+'</span>';return t}});
 if(D.mc&&$('tam')){var mc=D.mc.slice(i0).map(function(v){return v===null?NaN:v});
  ZT.line($('tam'),{n:n,h:140,xfmt:mo,yfmt:function(v){return (v>0?'+':'')+v.toFixed(0)},refs:[{y:2,t:''},{y:-2,t:''}],
   series:[{ys:mc,cls:'a1',area:true,nodot:true},{ys:mc,cls:'s2'}],tip:function(i){return fd(ds[i])+'<br>'+(Z?'宏观综合分 ':'Macro score ')+'<b>'+(isFinite(mc[i])?(mc[i]>0?'+':'')+mc[i]:'—')+'</b>'}})}
 ZT.line($('tas'),{n:n,h:150,xfmt:mo,yfmt:function(v){return v.toFixed(0)},refs:[{y:1,t:''},{y:-1,t:''}],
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
    if dv is not None and not r.get("cfg"):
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


ANAME = {"up": ("超跌反弹", "Oversold rebound"), "mup": ("美元与利率转为顺风", "Dollar and rates turn supportive"),
         "mdn": ("美元与利率转为逆风", "Dollar and rates turn adverse"), "dtr": ("下跌趋势中走弱", "Weakening in a downtrend"),
         "m200": ("跌破 200 日均线", "Broke below the 200-day average")}


def arrow_name(a, zh):
    w = a.get("why", {})
    if "mac" in w:
        return ("▲ " if a["up"] else "▽ ") + ANAME[w["k"]][0 if zh else 1] + ("" if a["up"] else ("（风险提示）" if zh else " (risk marker)"))
    return ("▲ 超跌反弹" if a["up"] else "▽ 急跌风险提示") if zh else ("▲ oversold rebound" if a["up"] else "▽ sharp-drop risk marker")


def macro_panel(G, zh, r, name):
    T, M = G.T, r["macro"]
    if not M or M.get("m") is None:
        return ""
    m = int(M["m"])
    lab = T(zh, "顺风" if m >= 2 else "逆风" if m <= -2 else "偏顺风" if m == 1 else "偏逆风" if m == -1 else "中性", "Supportive" if m >= 2 else "Adverse" if m <= -2 else "Leaning supportive" if m == 1 else "Leaning adverse" if m == -1 else "Neutral")
    cls = "tb1" if m >= 1 else "ts1" if m <= -1 else "tn0"
    st = lambda v: (T(zh, "有利", "supportive"), "up") if v > 0 else (T(zh, "不利", "adverse"), "dn") if v < 0 else (T(zh, "中性", "neutral"), "")
    u, rr, fd = st(M["usd"]), st(M["rr"]), st(M["fed"])
    cards = [
        (T(zh, "美元指数 DXY", "Dollar index (DXY)"), f'{M["dxy"]:.1f}',
         T(zh, f"200 日均线 {M['dxy200']:.1f}，6 个月 {M['dxy126']:+.1f}%：美元{'走弱' if M['usd'] > 0 else '走强' if M['usd'] < 0 else '方向不明'}", f"200-day {M['dxy200']:.1f}, 6 months {M['dxy126']:+.1f}%: dollar {'weakening' if M['usd'] > 0 else 'strengthening' if M['usd'] < 0 else 'mixed'}"), u),
        (T(zh, "10 年期实际利率", "10-year real yield"), f'{M["ry"]:.2f}%',
         T(zh, f"3 个月 {M['ry63']:+.2f} 个百分点：{'下降' if M['rr'] > 0 else '上升' if M['rr'] < 0 else '变化不大'}", f"3 months {M['ry63']:+.2f} pt: {'falling' if M['rr'] > 0 else 'rising' if M['rr'] < 0 else 'little changed'}"), rr),
        (T(zh, "2 年期美债收益率", "2-year Treasury yield"), f'{M["y2"]:.2f}%',
         T(zh, f"6 个月 {M['y2126']:+.2f} 个百分点：{'市场在押降息' if M['fed'] > 0 else '降息预期退潮或押加息' if M['fed'] < 0 else '利率预期变化不大'}", f"6 months {M['y2126']:+.2f} pt: {'cuts being priced in' if M['fed'] > 0 else 'cuts priced out or hikes priced in' if M['fed'] < 0 else 'little change in rate expectations'}"), fd)]
    h = G.h2(T(zh, "美元与利率环境", "The dollar and rates"),
             T(zh, f"{name}以美元计价、本身不生息，美元走弱、实际利率下降、市场押降息时通常更有利。三项各记 +1、0 或 −1，合计就是下面的综合分；图上的箭头会参考它。",
               f"{name} is priced in dollars and pays no yield, so a weaker dollar, falling real yields and expected rate cuts usually help. Each counts +1, 0 or −1; the total below feeds into the arrows."))
    h += (f'<div class="sigp" style="grid-template-columns:minmax(0,.8fr) minmax(0,2fr)"><div class="sigc"><small>{T(zh, "综合分（−3 到 +3）", "Macro score (−3 to +3)")}</small>'
          f'<div class="lab {cls}">{lab}</div><span class="sc">{m:+d} / 3</span>'
          f'<div class="gauge"><i style="left:{(m + 3) / 6 * 100:.1f}%"></i></div><div><span>−3</span><span>0</span><span>+3</span></div></div>'
          '<div class="mac3">' + "".join(f'<div><small>{a}</small><b>{b}</b><span class="{x[1]}">{x[0]}</span><p>{c}</p></div>' for a, b, c, x in cards) + "</div></div>")
    return h


def section(G, lang, t, d, r, name):
    zh = lang == "zh"
    cf = r.get("cfg")
    T, esc, pv, pt = G.T, G.esc, G.pv, G.pt
    z, e, cls = ta.grade(r["score"])
    la = r["last_arrow"]
    pos = (r["score"] + 10) / 20 * 100
    s = r["sess"]
    since = T(zh, "近十年没有出现过信号箭头。", "No signal arrow in the past ten years.")
    if la:
        cl = "up" if la["since"] > 0 else "dn"
        since = T(zh, f"最近一次信号：<b>{arrow_name(la, zh)}{'（大箭头）' if la['st'] and la['up'] else ''}</b>，{la['d'].year} 年 {_d(la['d'], zh)}（${la['px']:,.2f}），此后 <b class=\"{cl}\">{la['since']:+.1f}%</b>。",
                  f"Latest signal: <b>{arrow_name(la, zh)}{' (big arrow)' if la['st'] and la['up'] else ''}</b> on {_d(la['d'], zh)}, {la['d'].year} (${la['px']:,.2f}); <b class=\"{cl}\">{la['since']:+.1f}%</b> since.")
    h = G.h2(T(zh, "技术分析", "Technical analysis"), T(zh, f"根据截至 {_d(s['d'], zh)} 收盘的数据每天更新。评分方法和历史表现见本节末尾。", f"Updated daily from data to the {_d(s['d'], zh)} close. Method and track record at the end of this section."), "ta")
    h += (f'<div class="sigp"><div class="sigc"><small>{T(zh, "技术评分（−10 到 +10）", "Technical score (−10 to +10)")}</small>'
          f'<div class="lab t{cls}">{T(zh, z, e)}</div><span class="sc">{fs(r["score"])} / 10</span>'
          f'<div class="gauge"><i style="left:{pos:.1f}%"></i></div><div><span>−10</span><span>0</span><span>+10</span></div>'
          f'<div class="since">{since}</div></div>'
          f'<div class="sigf"><div><small>{T(zh, "收盘", "Close")}</small><b>${s["c"]:,.2f}</b></div><div><small>{T(zh, "当日", "Day")}</small><b>{pv(s["chg"], 2)}</b></div>'
          f'<div><small>RSI(14)</small><b>{r["vals"]["rsi"]:.0f}</b></div><div><small>{T(zh, "距 52 周高点", "From 52-week high")}</small><b>{pv((s["c"] / r["hi52"] - 1) * 100)}</b></div>'
          f'<div><small>{T(zh, "50 日均线", "50-day avg")}</small><b>${r["vals"]["ma50"]:,.2f}</b></div><div><small>{T(zh, "200 日均线", "200-day avg")}</small><b>${r["vals"]["ma200"]:,.2f}</b></div></div></div>')
    h += '<div class="pz">' + "".join(f"<p>{x}</p>" for x in narrative(G, zh, name, r)) + "</div>"
    if cf:
        h += macro_panel(G, zh, r, name)
    rng = [("1", T(zh, "1 年", "1Y")), ("3", T(zh, "3 年", "3Y")), ("10", T(zh, "10 年", "10Y"))]
    cap = T(zh, "▲ 只标历史胜率（60 天后上涨）达到 60% 以上的看多信号，参考美元和利率；大 ▲ 更少见、胜率 70% 以上。灰色空心 ▽ 是风险提示：之后急跌的概率比平时高，但不代表会跌，不按胜率算。白框是最近一次。底部圆圈是事件，不代表预测。鼠标移上去看详情。",
            "▲ marks only bullish signals that were higher 60 days later at least 60% of the time, weighing the dollar and rates; the rarer big ▲ cleared 70%. Grey hollow ▽ are risk markers: sharp drops were more likely than usual afterwards, but they are not a call that the price will fall and carry no win rate. The outlined one is the latest. Circles along the bottom are events, not predictions. Hover for details.") if cf else None
    evk = T(zh, "<i class=eH>高</i>52 周新高 <i class=eL>低</i>52 周新低 <i class=eH>金</i>金叉 <i class=eL>死</i>死叉",
            "<i class=eH>H</i>52-week high <i class=eL>L</i>52-week low <i class=eH>G</i>Golden cross <i class=eL>D</i>Death cross") if cf else None
    h += G.chart(T(zh, "走势与信号箭头", "Price with signal arrows"), "tac",
                 cap or T(zh, "▲ 超跌反弹，历史上 60 天后上涨的约占 65%；大 ▲ 出现在市场恐慌时（VIX 高于 30，或标普 500 跌破 200 日线时个股 RSI 低于 25），更少见，胜率 70% 以上。灰色空心 ▽ 是风险提示：之后 40 天内急跌 8% 以上的概率比平时高，但不代表会跌。白框是最近一次。底部圆圈是事件，不代表预测。鼠标移上去看详情。",
                   "▲ oversold rebound, higher 60 sessions later about 65% of the time; the big ▲ fires in market panics (VIX above 30, or RSI under 25 while the S&P 500 is below its 200-day), is rarer and won over 70%. Grey hollow ▽ are risk markers: an 8%+ drop within 40 sessions was more likely than usual, but they are not a call that the price will fall. The outlined one is the latest. Circles along the bottom are events, not predictions. Hover for details."),
                 G.seg("tac_r", rng, "3"), G.lg([("cpx", T(zh, "收盘价", "Close")), ("c2", T(zh, "50 日均线", "50-day")), ("c3", T(zh, "200 日均线", "200-day"))])
                 + '<div class="evk">' + (evk or T(zh, "<i class=eE>财</i>财报 <i class=eH>高</i>52 周新高 <i class=eL>低</i>52 周新低 <i class=eH>金</i>金叉 <i class=eL>死</i>死叉",
                                         "<i class=eE>E</i>Earnings <i class=eH>H</i>52-week high <i class=eL>L</i>52-week low <i class=eH>G</i>Golden cross <i class=eL>D</i>Death cross")) + "</div>")
    rc = r["rec"]

    def rline():
        P = ta.POOL
        a = T(zh, f"<b>这些箭头准不准？</b>规则是用 68 只美股大盘股 2005–2017 年的数据定下的，再用 2018–2026 年的数据检验。"
                  f"▲ 之后 60 个交易日上涨的概率：前一段 <b>{P['up'][0][2]}%</b>（随便哪天买入是 {P['up'][0][3]}%），检验段 <b>{P['up'][1][2]}%</b>（随便买 {P['up'][1][3]}%）。"
                  f"其中大 ▲ 前一段 <b>{P['big'][0][2]}%</b>、检验段 <b>{P['big'][1][2]}%</b>，普通 ▲ {P['nor'][0][2]}% 和 {P['nor'][1][2]}%。"
                  f"▽ 之后 40 个交易日内跌破信号价 8% 以上的概率：前一段 {P['dn'][0][2]}%（平时 {P['dn'][0][3]}%），检验段 {P['dn'][1][2]}%（平时 {P['dn'][1][3]}%）。",
               f"<b>How accurate are they?</b> The rules were set on 68 US large caps over 2005–2017 and tested on 2018–2026. "
               f"After a ▲ the stock was higher 60 sessions later <b>{P['up'][0][2]}%</b> of the time in the first period (any day: {P['up'][0][3]}%) and <b>{P['up'][1][2]}%</b> in the test (any day: {P['up'][1][3]}%): "
               f"big ▲ <b>{P['big'][0][2]}%</b> and <b>{P['big'][1][2]}%</b>, normal ▲ {P['nor'][0][2]}% and {P['nor'][1][2]}%. "
               f"After a ▽ it fell 8%+ below the signal price within 40 sessions {P['dn'][0][2]}% of the time (normally {P['dn'][0][3]}%) and {P['dn'][1][2]}% in the test (normally {P['dn'][1][3]}%). ")
        if rc["since"]:
            a += "<br>" + T(zh, f"单看{name}（{rc['since']} 年以来）：", f"{name} alone since {rc['since']}: ")
            if rc["n_up"]:
                bg = T(zh, f"，其中大 ▲ {rc['n_big']} 次、上涨的占 {rc['big_hit']:.0f}%", f"; {rc['n_big']} big ▲, {rc['big_hit']:.0f}% higher") if rc.get("n_big") else ""
                a += T(zh, f"▲ 出现 {rc['n_up']} 次，之后 60 天上涨的占 <b>{rc['up_hit']:.0f}%</b>、平均 {rc['up_avg']:+.1f}%（随便买 {rc['base_hit']:.0f}%、平均 {rc['base_avg']:+.1f}%）{bg}；",
                       f"{rc['n_up']} ▲, higher 60 sessions later <b>{rc['up_hit']:.0f}%</b> of the time, averaging {rc['up_avg']:+.1f}% (any day: {rc['base_hit']:.0f}%, {rc['base_avg']:+.1f}%){bg}; ")
            else:
                a += T(zh, "没有出现过 ▲；", "no ▲; ")
            if rc["n_dn"]:
                a += T(zh, f"▽ 出现 {rc['n_dn']} 次，之后 40 天内大跌 8% 以上的占 {rc['dn_hit']:.0f}%（平时 {rc['base_dd']:.0f}%）。",
                       f"{rc['n_dn']} ▽, followed by an 8%+ drop within 40 sessions {rc['dn_hit']:.0f}% of the time (normally {rc['base_dd']:.0f}%).")
            else:
                a += T(zh, "没有出现过 ▽。", "no ▽.")
        a += "<br>" + T(zh, "为什么下跌只做风险提示：我们测过的所有看空信号，之后 20 天股价更低的只有 41%–53%，达不到箭头的胜率标准。它们多在波动放大时出现，之后大跌和大涨都更常见，所以 ▽ 只说明风险变大，适合用来控制仓位，而不是做空。",
                        "Why falls are only flagged as risk: every bearish signal we tested was followed by a lower price 20 sessions later only 41–53% of the time, short of the arrow standard. They fire when volatility is up, after which both sharp drops and sharp rebounds are more common, so a ▽ only says risk is higher: a reason to size down, not to go short.")
        return a
    def rline_asset():
        P, X = cf["pool"], cf["cross"]
        dd = cf["dm"] == "dd"
        dtxt = T(zh, f"之后 40 个交易日内跌破信号价 {abs(cf['ddx']):.0f}% 以上" if dd else "之后 60 天价格低于信号价", f"fell {abs(cf['ddx']):.0f}%+ below the signal price within 40 sessions" if dd else "was lower 60 days later")
        a = T(zh, f"<b>这些箭头准不准？</b>只有一个品种，样本少，所以我们把历史分成两段分别检验，并用{X['zh']}做交叉验证。"
                  f"▲ 之后 60 天上涨的概率：{P['up'][0][0]} <b>{P['up'][0][1]}%</b>（平时 {P['up'][0][2]}%），{P['up'][1][0]} <b>{P['up'][1][1]}%</b>（平时 {P['up'][1][2]}%）；"
                  f"其中大 ▲ 两段各 {P['big'][0][1]} 次和 {P['big'][1][1]} 次，上涨的占 {P['big'][0][2]}% 和 {P['big'][1][2]}%" + ("，次数很少，只能参考。" if P['big'][0][1] + P['big'][1][1] < 10 else "。") +
                  f"▽ {dtxt}的概率：{P['dn'][0][0]} {P['dn'][0][1]}%（平时 {P['dn'][0][2]}%），{P['dn'][1][0]} {P['dn'][1][1]}%（平时 {P['dn'][1][2]}%）。"
                  f"同样的规则用在{X['zh']}上：▲ {X['up'][0][1]}%（平时 {X['up'][0][2]}%）和 {X['up'][1][1]}%（平时 {X['up'][1][2]}%），▽ {X['dn'][0][1]}%（平时 {X['dn'][0][2]}%）和 {X['dn'][1][1]}%（平时 {X['dn'][1][2]}%）。",
               f"<b>How accurate are they?</b> With a single asset the sample is small, so history is split into two periods and the same rules are checked on {X['en']}. "
               f"After a ▲ the price was higher 60 days later {P['up'][0][0]} <b>{P['up'][0][1]}%</b> of the time (normally {P['up'][0][2]}%) and {P['up'][1][0]} <b>{P['up'][1][1]}%</b> (normally {P['up'][1][2]}%); "
               f"the big ▲ fired {P['big'][0][1]} and {P['big'][1][1]} times, {P['big'][0][2]}% and {P['big'][1][2]}% higher" + (", too few to lean on. " if P['big'][0][1] + P['big'][1][1] < 10 else ". ") +
               f"After a ▽ it {dtxt} {P['dn'][0][0]} {P['dn'][0][1]}% of the time (normally {P['dn'][0][2]}%) and {P['dn'][1][0]} {P['dn'][1][1]}% (normally {P['dn'][1][2]}%). "
               f"On {X['en']}: ▲ {X['up'][0][1]}% (normally {X['up'][0][2]}%) and {X['up'][1][1]}% ({X['up'][1][2]}%); ▽ {X['dn'][0][1]}% ({X['dn'][0][2]}%) and {X['dn'][1][1]}% ({X['dn'][1][2]}%). ")
        weak = [p for p in P["up"] + P["dn"] if p[1] <= p[2]]
        if weak:
            a += T(zh, "其中 " + "、".join(f"{p[0]} 的 {p[1]}% 对 {p[2]}%" for p in weak) + " 并不比平时好，说明这些规则在不同年代并不总是有效。",
                   "Note " + ", ".join(f"{p[0]} ({p[1]}% vs {p[2]}%)" for p in weak) + " did no better than usual: the rules have not worked in every era. ")
        if rc["since"]:
            a += "<br>" + T(zh, f"{rc['since']} 年以来合计：▲ {rc['n_up']} 次，之后 60 天上涨的占 <b>{rc['up_hit']:.0f}%</b>（平时 {rc['base_hit']:.0f}%）；▽ {rc['n_dn']} 次，{dtxt}的占 {rc['dn_hit']:.0f}%（平时 {rc['base_dd']:.0f}%）。",
                            f"All signals since {rc['since']}: {rc['n_up']} ▲, higher 60 days later <b>{rc['up_hit']:.0f}%</b> of the time (normally {rc['base_hit']:.0f}%); {rc['n_dn']} ▽, which {dtxt} {rc['dn_hit']:.0f}% of the time (normally {rc['base_dd']:.0f}%).") if rc["n_up"] and rc["n_dn"] else ""
        a += "<br>" + T(zh, "为什么下跌只做风险提示：看空信号之后价格真正更低的只有一半左右，达不到箭头的胜率标准；▽ 只说明急跌风险变大，不代表会跌。箭头只看价格、美元和利率，不考虑央行购金、ETF 资金流、监管和地缘事件。",
                        "Why falls are only flagged as risk: after bearish signals the price was lower only about half the time, short of the arrow standard, so a ▽ says sharp-drop risk is higher, not that the price will fall. The signals look only at price, the dollar and rates, not central-bank buying, ETF flows, regulation or geopolitics.")
        return a
    h += f'<div class="recl">{rline_asset() if cf else rline()}</div>'
    h += G.chart(T(zh, "技术评分的变化", "The score over time"), "tas", T(zh, "虚线是 ±1：高于 +1 为偏多，低于 −1 为偏空。", "Dashed lines at ±1: above +1 reads bullish, below −1 bearish."))
    if cf:
        h += G.chart(T(zh, "美元与利率综合分的变化", "The macro score over time"), "tam", T(zh, "+2 以上为顺风，−2 以下为逆风；综合分升到 +2 的那天在走势图上画 ▲（需达到胜率标准），降到 −2 的那天画 ▽ 风险提示。", "+2 and above is supportive, −2 and below adverse; the day it reaches +2 gets a ▲ on the price chart (if it meets the win-rate standard), and the day it reaches −2 a ▽ risk marker."))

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
    if cf:
        gold = cf["rules"] == "gold"
        h += ('<section class="notes"><h2>' + T(zh, "评分与信号方法", "How the score and arrows work") + "</h2>"
              + "<div><b>" + T(zh, "技术评分", "Technical score") + "</b>" + T(zh, "和个股页相同的 8 项指标加权，−10 到 +10，只描述当前的价格状态。", "The same eight weighted indicators as the stock pages, −10 to +10, describing the current state only.") + "</div>"
              + "<div><b>" + T(zh, "美元与利率综合分", "Macro score") + "</b>" + T(zh, "美元指数低于 200 日均线且比半年前低记 +1，反之 −1；10 年期实际利率 3 个月下降超过 0.15 个百分点记 +1，上升超过 0.15 记 −1；2 年期美债收益率半年下降超过 0.25 个百分点（市场押降息）记 +1，上升超过 0.25 记 −1。数据来自 Yahoo Finance 与 FRED，一律用前一交易日的数值，避免用到当天还没公布的数据。",
                                                                    "Dollar index under its 200-day and lower than six months ago +1, the reverse −1; 10-year real yield down more than 0.15 pt over three months +1, up more than 0.15 −1; 2-year Treasury yield down more than 0.25 pt over six months (cuts priced in) +1, up more than 0.25 −1. Yahoo Finance and FRED data, always the previous session's value so nothing unpublished is used.") + "</div>"
              + "<div><b>▲</b>" + T(zh, "综合分升到 +2 以上的那天；或 RSI(14) 跌破 30 后首次收涨" + ("，且当时综合分不低于 0（美元和利率不是逆风）。两种都只在 200 日均线向上时才标：200 日线向下时的 ▲ 历史胜率只有一半，达不到标准。" if gold else "。"),
                                   "The day the macro score reaches +2; or the first up close after RSI(14) fell below 30" + (", provided the macro score is not negative. Either is drawn only while the 200-day average is rising: with it falling, ▲ won only half the time, below the standard." if gold else ".")) + "</div>"
              + "<div><b>" + T(zh, "胜率标准", "Win-rate standard") + "</b>" + T(zh, "普通 ▲ 要求历史上 60 天后上涨的比例不低于 60%（两段检验都不低于 55%）；大 ▲ 要不低于 70%，而且少见。" + ("大 ▲：美元、实际利率、降息预期三项全部有利（综合分 +3）。" if gold else "大 ▲：200 日均线向上的长期上升趋势里，RSI 跌破 30 后的超跌反弹。"),
                                   "A normal ▲ must have been higher 60 days later at least 60% of the time (55% in each test period); a big ▲ at least 70%, and rare. " + ("Big ▲: the dollar, real yields and rate expectations all supportive (macro score +3)." if gold else "Big ▲: an RSI-below-30 rebound while the 200-day average is rising, a dip inside a long uptrend.")) + "</div>"
              + "<div><b>▽</b>" + T(zh, "风险提示，不是看空箭头。综合分降到 −2 以下的那天；或" + ("处在下降趋势（低于向下的 200 日线）时 RSI 跌破 50，且综合分为负。" if gold else "价格跌破 200 日均线。"),
                                   "A risk marker, not a bearish arrow. The day the macro score falls to −2; or " + ("RSI dropping through 50 in a downtrend (below a falling 200-day) while the macro score is negative." if gold else "the price falling through its 200-day average.")) + "</div>"
              + "<div><b>" + T(zh, "间隔", "Spacing") + "</b>" + T(zh, "同方向两个标记至少隔 15 个交易日，10 天内出现过反向标记的不标。", "Same-direction marks are at least 15 sessions apart, and one is skipped if the opposite fired within 10.") + "</div>"
              + "<div><b>" + T(zh, "不是买卖建议", "Not a recommendation") + "</b>" + T(zh, "这些规则只有一个品种的历史可以检验，样本比个股页少得多。2022 年以后金价和实际利率的关系明显变弱（见下方「金价和实际利率」），宏观规则也可能失效。" if gold else "比特币只有十来年的历史，样本很少；它和美元、利率的关系也在变化，规则可能失效。",
                                                                         "Only one asset's history is available to test, far fewer cases than for stocks. Since 2022 gold's link with real yields has weakened (see below), so the macro rules may stop working." if gold else "Bitcoin has only about a decade of history and its link with the dollar and rates keeps shifting, so the rules may stop working.") + "</div></section>")
    else:
        h += ('<section class="notes"><h2>' + T(zh, "评分与信号方法", "How the score and arrows work") + "</h2>"
              + "<div><b>" + T(zh, "8 项指标加权", "Eight weighted indicators") + "</b>" + T(zh, "价格与 20 日、50 日均线，50 日与 200 日均线，MACD，60 日趋势斜率各占 ±1.5 分；RSI 和最近确认的拐点各占 ±1 分；量价配合占 ±0.5 分，合计 ±10 分。", "Price vs the 20- and 50-day averages, the 50- vs 200-day, MACD and the 60-day slope count ±1.5 each; RSI and the latest confirmed pivot ±1; price-volume ±0.5; ±10 in all.") + "</div>"
              + "<div><b>" + T(zh, "▲ 超跌反弹", "▲ Oversold rebound") + "</b>" + T(zh, "RSI(14) 在最近 3 个交易日内跌到 30 以下，随后第一次收涨、RSI 回升。同一方向两个箭头至少隔 15 个交易日。", "RSI(14) below 30 within the last three sessions, then the first up close with RSI turning up. Same-direction arrows are at least 15 sessions apart.") + "</div>"
              + "<div><b>" + T(zh, "大小两档", "Two sizes") + "</b>" + T(zh, "普通 ▲ 要求历史上 60 天后上涨的比例不低于 60%（两段检验都不低于 55%），实际约 65%。大 ▲ 要不低于 70% 而且少见：反弹发生在市场恐慌时，即 VIX 高于 30，或个股 RSI 跌到 25 以下而标普 500 在 200 日线下；平均每只股票每 4 年左右一次，胜率 71%–73%。", "A normal ▲ must have been higher 60 sessions later at least 60% of the time (55% in each test period); in practice about 65%. A big ▲ must clear 70% and be rare: the rebound comes in a market panic, with VIX above 30, or RSI under 25 while the S&P 500 is below its 200-day. That is about once every four years per stock, winning 71–73%.") + "</div>"
              + "<div><b>" + T(zh, "▽ 急跌风险提示", "▽ Sharp-drop risk marker") + "</b>" + T(zh, "不是看空箭头，所以画成灰色空心小三角。触发条件：个股处在下降趋势（低于向下的 200 日线，50 日线在 200 日线下），并且标普 500 也处在下降趋势、个股 RSI 跌破 50，或 VIX 高于 25 且在上升、股价在 50 日线下；或者近 20 日波动率升到过去一年的 1.5 倍以上，股价在 50 日线下且当天收跌。若 10 个交易日内刚出现过反向箭头，则不标。", "Not a bearish arrow, so it is drawn as a small grey hollow triangle. It fires when the stock is in a downtrend (below a falling 200-day, 50-day under the 200-day) and either the S&P 500 is in a downtrend and RSI drops through 50, or VIX is above 25 and rising with the price under its 50-day; or when 20-day volatility is above 1.5x its one-year level, price under the 50-day, down close. Skipped if the opposite arrow fired in the last 10 sessions.") + "</div>"
              + "<div><b>" + T(zh, "为什么不标得更多", "Why not more") + "</b>" + T(zh, "我们测试过技术评分越过 ±1、±3、±5，均线交叉、跌破 200 日线、超买回落，以及用统计模型给每天打分：信号一多（每年 6 个左右），准确率就和随便哪天买入几乎一样。所以箭头控制在每年 3 个左右，其余的用事件圆圈标注。", "We tested score crossings at ±1, ±3 and ±5, moving-average crosses, 200-day breaks, overbought reversals and a statistical model scoring every day: at around six signals a year the accuracy falls to that of a random day. So arrows are kept to about three a year, and the rest is shown as event circles.") + "</div>"
              + "<div><b>" + T(zh, "不看未来", "No look-ahead") + "</b>" + T(zh, "每一天的评分只用当天收盘前已知的数据；拐点要等之后 5 个交易日确认后才计入。所以图上每个箭头都是当天就能看到的，历史表现是真实记录。", "Each day's score uses only data known by that close, and a pivot counts only after five more sessions confirm it, so every arrow was visible on its day and the record is genuine.") + "</div>"
              + "<div><b>" + T(zh, "它不是买卖建议", "Not a recommendation") + "</b>" + T(zh, "技术评分只描述价格和成交量的状态，不考虑估值、财报和新闻。从历史表现看，大多数时候它并不比随便买入强多少。", "The score describes price and volume only, not valuation, earnings or news, and its record mostly shows little edge over a random entry.") + "</div>"
              + "<div><b>" + T(zh, "持续调整", "Work in progress") + "</b>" + T(zh, "2026 年 12 月 9 日起改用现在的箭头规则（原来按评分越过 ±1 标注，每年 15 个以上，且不比随便买入更准），并加入事件标记；同日加上胜率标准，▲ 分大小两档，看空信号改为 ▽ 风险提示。以后的调整也会在这里说明。", "Since 9 Dec 2026 the arrows use the rules above (they used to mark every ±1 score crossing, 15+ a year and no better than chance), with event markers; the same day a win-rate standard was added, ▲ split into two sizes, and bearish signals became ▽ risk markers. Future changes will be noted here.") + "</div></section>")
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
    if cf:
        data.update(dm=cf["dm"], ddx=cf["ddx"], mc=(r.get("macro") or {}).get("series"), ast=1)
    return h, data
