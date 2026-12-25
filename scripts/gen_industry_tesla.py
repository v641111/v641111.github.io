"""Tesla page of the industry section: /industry/tesla/ (+ /zh/).

    python scripts/gen_industry_tesla.py

Reads data/tesla.json (update_tesla.py, refreshed daily: robotaxi fleet, China
and Europe monthly sales, TSLA) and content/tesla.json (hand-kept quarterly
deliveries, FSD customers, market notes and news). The photo and its credit are
in assets/industry/ (cybercab.jpg, credits.json).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_industry_tesla"]
import gen_industry as gi  # noqa: E402
import zx_read  # noqa: E402
import zx_ui  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
gh, ui, g, esc, T = gi.gh, gi.ui, gi.g, gi.esc, gi.T
h2, chart, lg, seg, kpis = gi.h2, gi.chart, gi.lg, gi.seg, gi.kpis

CSS = """
.ts-hero{position:relative;border-radius:16px;overflow:hidden;border:1px solid #161d2a;margin:4px 0 6px;background:#0b0f16}
.ts-hero img{display:block;width:100%;height:auto;aspect-ratio:16/7;object-fit:cover;max-width:none}
.ts-hero figcaption{position:absolute;left:0;right:0;bottom:0;padding:40px 18px 14px;background:linear-gradient(180deg,transparent,rgba(6,8,13,.92));color:#cbd5e1;font-size:13px;line-height:1.6}
.ts-hero figcaption b{display:block;color:#f1f5f9;font-size:17px;margin-bottom:2px}
.ts-tb td.nm{font-family:inherit;text-align:left;color:#e2e8f0;white-space:nowrap}
.ts-tb td.tx{font-family:inherit;text-align:left;color:#94a3b8;white-space:normal;min-width:180px;line-height:1.65}
.ts-st{display:inline-block;font-size:11.5px;padding:1px 8px;border-radius:6px;white-space:nowrap}
.ts-st.on{border:1px solid #00dc82;color:#00dc82}.ts-st.mid{border:1px solid #f0a050;color:#f0a050}.ts-st.soon{border:1px solid #64748b;color:#94a3b8}
.sv .bt{fill:#60a5fa}.sv .bt2{fill:#00dc82}.sv .bt3{fill:#a78bfa}
#ts-fleet .s3,#ts-cn .s3,#ts-eu .s3{stroke-dasharray:none}
@media(max-width:560px){.ts-hero img{aspect-ratio:4/3}.ts-hero figcaption{font-size:12px;padding:30px 12px 10px}}
"""

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,D=window.TS,R=[];
function fmt(v){return Math.round(v).toLocaleString(Z?'zh-CN':'en-US')}
function k(v){return v>=1e6?(v/1e6).toFixed(2).replace(/\.?0+$/,'')+'M':v>=1e3?(v/1e3).toFixed(v>=1e4?0:1).replace('.0','')+'k':String(Math.round(v))}
function tabs(id,fn){var el=$(id);if(!el)return;el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});fn(b.dataset.v)})}
var MN=Z?['1月','2月','3月','4月','5月','6月','7月','8月','9月','10月','11月','12月']:['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
/* robotaxi fleet */
var F=D.fleet,fs='lin';
if(F&&$('ts-fleet')){var my=F.a.map(function(v,i){return v-F.c[i]});R.push(function(){
 ZT.line($('ts-fleet'),{n:F.d.length,h:window.innerWidth<560?240:300,log:fs==='log',zero:fs!=='log',
  xfmt:function(i){var d=F.d[i];return Z?d.slice(0,4)+'.'+(+d.slice(5,7)):MN[+d.slice(5,7)-1]+' '+d.slice(2,4)},yfmt:k,
  series:[{ys:F.a.map(function(v){return v||NaN}),cls:'s1'},{ys:my.map(function(v){return v||NaN}),cls:'s2'},{ys:F.c.map(function(v){return v||NaN}),cls:'s3'}],
  tip:function(i){return F.d[i]+'<br><i class="c1"></i>'+(Z?'在运营 ':'Active ')+'<b>'+fmt(F.a[i])+'</b><br><i class="c2"></i>Model Y <b>'+fmt(my[i])+'</b><br><i class="c3"></i>Cybercab <b>'+fmt(F.c[i])+'</b>'}})});
 tabs('ts-fleet-s',function(v){fs=v;draw()})}
/* by-year monthly lines */
function yearly(id,M,V,src){var ys={};M.forEach(function(m,i){var y=m.slice(0,4);(ys[y]=ys[y]||[null,null,null,null,null,null,null,null,null,null,null,null])[+m.slice(5,7)-1]=V[i]});
 var yr=Object.keys(ys).sort().slice(-3),cl=['s5','s2','s1'].slice(3-yr.length);
 R.push(function(){ZT.line($(id),{n:12,h:window.innerWidth<560?220:260,zero:true,xfmt:function(i){return MN[i]},yfmt:k,
  series:yr.map(function(y,j){return {ys:ys[y].map(function(v){return v===null?NaN:v}),cls:cl[j]}}),
  tip:function(i){return MN[i]+yr.slice().reverse().map(function(y){var j=yr.indexOf(y),v=ys[y][i];return v===null?'':'<br><i class="c'+[5,2,1].slice(3-yr.length)[j]+'"></i>'+y+' <b>'+fmt(v)+'</b>'+(src&&src[y+'-'+('0'+(i+1)).slice(-2)]?' *':'')}).join('')}})});
 return yr}
if(D.cn&&$('ts-cn'))yearly('ts-cn',D.cn.m,D.cn.v);
if(D.eu&&$('ts-eu'))yearly('ts-eu',D.eu.m,D.eu.v,D.eu.dv);
/* quarterly deliveries */
var Q=D.q;if(Q&&$('ts-del'))R.push(function(){ZT.bars($('ts-del'),{n:Q.q.length,h:window.innerWidth<560?220:260,ys:Q.v,
 xfmt:function(i){return Q.q[i].replace('Q',' Q')},yfmt:k,cls:function(i){return i===Q.q.length-1?'bt2':'bt'},
 tip:function(i){var y=i>=4?(Q.v[i]/Q.v[i-4]*100-100):null;return Q.q[i]+'<br>'+(Z?'交付 ':'Deliveries ')+'<b>'+fmt(Q.v[i])+'</b>'+(y===null?'':'<br>'+(Z?'同比 ':'y/y ')+'<b>'+(y>0?'+':'')+y.toFixed(1)+'%</b>')}})});
if(Q&&$('ts-ess'))R.push(function(){ZT.bars($('ts-ess'),{n:Q.q.length,h:window.innerWidth<560?200:230,ys:Q.s,
 xfmt:function(i){return Q.q[i].replace('Q',' Q')},yfmt:function(v){return v+' GWh'},cls:function(){return 'bt3'},
 tip:function(i){return Q.q[i]+'<br>'+(Z?'储能部署 ':'Storage deployed ')+'<b>'+Q.s[i]+' GWh</b>'}})});
/* FSD */
var S=D.fsd;if(S&&$('ts-fsd'))R.push(function(){ZT.bars($('ts-fsd'),{n:S.q.length,h:window.innerWidth<560?210:240,ys:S.v,
 xfmt:function(i){return S.q[i].replace('Q',' Q')},yfmt:function(v){return v.toFixed(1)+'M'},cls:function(i){return i===S.q.length-1?'bt2':'bt'},
 tip:function(i){return S.q[i]+'<br>'+(Z?'FSD 有效客户 ':'Active FSD customers ')+'<b>'+(Z?Math.round(S.v[i]*100)+' 万':S.v[i].toFixed(2)+'M')+'</b><br>'+(Z?'占累计交付 ':'Share of all cars delivered ')+'<b>'+S.p[i].toFixed(1)+'%</b>'}})});
/* TSLA */
var P=D.px;if(P&&$('ts-px'))R.push(function(){ZT.line($('ts-px'),{n:P.d.length,h:window.innerWidth<560?200:230,zero:false,
 xfmt:function(i){var d=P.d[i];return Z?d.slice(0,4)+'.'+(+d.slice(5,7)):MN[+d.slice(5,7)-1]+' '+d.slice(2,4)},yfmt:function(v){return '$'+Math.round(v)},
 series:[{ys:P.v,cls:'s1'}],tip:function(i){return P.d[i]+'<br>TSLA <b>$'+P.v[i].toFixed(2)+'</b>'}})});
function draw(){R.forEach(function(f){f()})}draw();
var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;draw()}});
})();
"""


def ymz(s, zh):
    return f"{s[:4]}年{int(s[5:7])}月" if zh else s


def n0(v):
    return f"{v:,.0f}"


def yoy(a, b):
    return None if not a or not b else a / b * 100 - 100


def pcs(v):
    return "—" if v is None else f"{v:+.1f}%"


def tesla_page(lang, D, C, cr):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/tesla/"
    R, CN, EU, PX = D.get("robotaxi") or {}, D.get("china") or {}, D.get("europe") or {}, D.get("tsla") or {}
    dl = C["deliveries"]
    title = T(zh, "特斯拉：Robotaxi、FSD 与销量", "Tesla: robotaxi, FSD and sales")
    lede = T(zh, "跟踪特斯拉自动驾驶从卖软件到跑出租车的进度：Robotaxi 车队逐日规模、FSD 付费客户和各市场开通情况、全球与中国欧美的销量，以及储能和股价。",
             "Tracking Tesla's autonomy from selling software to running a taxi fleet: the robotaxi fleet day by day, paying FSD customers and where FSD is live, sales worldwide and by market, plus energy storage and the share price.")
    meta = T(zh, f"<b>Robotaxi 截至 {R.get('day', '—')}</b> · 中国销量截至 {ymz(CN['months'][-1], zh) if CN.get('months') else '—'} · 欧洲截至 {ymz(EU['last'], zh) if EU.get('last') else '—'} · 季度数据截至 {dl[-1][0]} · 每日自动更新",
             f"<b>Robotaxi to {R.get('day', '—')}</b> · China sales to {CN['months'][-1] if CN.get('months') else '—'} · Europe to {EU.get('last') or '—'} · quarterly data to {dl[-1][0]} · refreshed daily")
    h = gi.shell(lang, T(zh, "特斯拉", "Tesla"), lede, path).replace("</style></head>", CSS + "</style></head>")
    h += (f'<header class="hub-h">{gi.crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, T(zh, "特斯拉", "Tesla"))])}'
          f'<h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')

    # ---- hero photo
    h += (f'<figure class="ts-hero"><img src="/assets/industry/cybercab.jpg" alt="Tesla Cybercab" width="1024" height="768" loading="eager">'
          f'<figcaption><b>{T(zh, "迈阿密街头的 Cybercab", "A Cybercab on the street in Miami")}</b>'
          + T(zh, "没有方向盘和踏板的两座 Robotaxi 专用车。2026 年下半年起在得州和佛州成批投入运营，目前已占 Robotaxi 在运营车队的近一半。",
              "Tesla's two-seat robotaxi with no steering wheel or pedals. It joined the Texas and Florida fleets in numbers from the second half of 2026 and is now close to half the active fleet.")
          + "</figcaption></figure>")
    h += (f'<p class="tcap" style="margin-top:6px">{T(zh, "图片来自 Wikimedia Commons · ", "Photo via Wikimedia Commons · ")}'
          f'<a href="{cr["page"]}" target="_blank" rel="noopener">{esc(cr["artist"])}</a>, {esc(cr["license"])}</p>')

    # ---- KPIs
    fsd = C["fsd"]
    cum = C["cum_before_2023"]
    cumq = {}
    for q, v, _ in dl:
        cum += v
        cumq[q] = cum
    pen = [(q, v, v * 1e6 / cumq[q] * 100) for q, v in fsd if q in cumq]
    act, cyb = R.get("active") or 0, R.get("cybercab") or 0
    mi = (R.get("miles") or {}).get("reported")
    reg = (R.get("registry") or {}).get("total")
    last_q, last_v = dl[-1][0], dl[-1][1]
    yq = next((v for q, v, _ in dl if q == f"{int(last_q[:4]) - 1}{last_q[4:]}"), None)
    items = [
        (T(zh, "Robotaxi 在运营车队", "Robotaxi fleet, active"), n0(act), T(zh, f"Cybercab 占 {cyb / act * 100:.0f}% · {R.get('day')}", f"{cyb / act * 100:.0f}% Cybercab · {R.get('day')}") if act else "", "g"),
        (T(zh, "州政府登记的 Robotaxi", "Robotaxis on state lists"), n0(reg) if reg else "—", T(zh, "得州 + 佛州，含未上线车辆", "Texas + Florida, incl. not yet running"), ""),
        (T(zh, "Robotaxi 累计里程", "Robotaxi miles to date"), (f"{mi / 1e4:,.0f} 万" if zh else f"{mi / 1e6:.2f}M") if mi else "—", T(zh, f"特斯拉公布 · {(R.get('miles') or {}).get('day', '')}", f"Tesla's counter · {(R.get('miles') or {}).get('day', '')}"), ""),
        (T(zh, "FSD 有效付费客户", "Active paying FSD customers"), T(zh, f"{fsd[-1][1] * 100:.0f} 万", f"{fsd[-1][1]:.2f}M"), T(zh, f"{fsd[-1][0]} · 占累计交付 {pen[-1][2]:.0f}%", f"{fsd[-1][0]} · {pen[-1][2]:.0f}% of all cars sold"), ""),
        (T(zh, f"{last_q} 全球交付", f"{last_q} deliveries"), n0(last_v), T(zh, f"同比 {pcs(yoy(last_v, yq))}", f"{pcs(yoy(last_v, yq))} y/y"), ""),
        (T(zh, "中国批发（含出口）", "China wholesale incl. exports"), n0(CN["wholesale"][-1]) if CN.get("wholesale") else "—", ymz(CN["months"][-1], zh) if CN.get("months") else "", ""),
        (T(zh, "欧洲注册（EU+EFTA+UK）", "Europe registrations (EU+EFTA+UK)"), n0(EU["ytd"]) if EU.get("ytd") else "—", T(zh, f"{EU['last'][:4]} 年 1–{int(EU['last'][5:])} 月 · 同比 {pcs(yoy(EU['ytd'], EU['ytd_prev']))}", f"Jan–{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(EU['last'][5:]) - 1]} {EU['last'][:4]} · {pcs(yoy(EU['ytd'], EU['ytd_prev']))} y/y") if EU.get("last") else "", ""),
        ("TSLA", f"${PX['close']:.2f}" if PX.get("close") else "—", T(zh, f"市值 {PX['mcap'] / 1e12:.2f} 万亿美元 · 一年 {pcs(yoy(PX['close'], PX['y1']))}", f"cap ${PX['mcap'] / 1e12:.2f}T · {pcs(yoy(PX['close'], PX['y1']))} 1y") if PX.get("mcap") else PX.get("date", ""), ""),
    ]
    h += kpis(items[:4]) + kpis(items[4:])

    # ---- robotaxi
    h += h2(T(zh, "Robotaxi 车队规模", "The robotaxi fleet"),
            T(zh, "特斯拉不公布 Robotaxi 车队数。这里用 The Robotaxi Log 逐辆按车牌记录的车队：只算无安全员运营、且 VIN 在州政府名单上被读到在运营的车。曲线按每辆车首次和最后被看到的日期重建，所以是下限。",
              "Tesla does not publish its robotaxi fleet. This is The Robotaxi Log's car-by-car record by licence plate: only driverless cars count, and a car whose VIN is on a state list counts only when read in service. The line is rebuilt from when each car was first and last seen, so it is a floor."))
    ser = R.get("series") or {}
    if ser.get("days"):
        i0 = next((i for i, v in enumerate(ser["active"]) if v), 0)
        h += chart(T(zh, "在运营的 Robotaxi（辆，逐日）", "Robotaxis in service (daily)"), "ts-fleet",
                   T(zh, f"从 2025 年 6 月奥斯汀十来辆试运营开始，2026 年 8 月后随 Cybercab 量产和进入达拉斯、休斯敦、迈阿密等城市快速扩张，目前 {n0(act)} 辆，其中 Cybercab {n0(cyb)} 辆。",
                     f"From about a dozen cars in Austin in June 2025, the fleet grew fast after August 2026 as Cybercab production ramped and service reached Dallas, Houston, Miami and more. It now stands at {n0(act)}, {n0(cyb)} of them Cybercabs."),
                   seg("ts-fleet-s", [("lin", T(zh, "线性坐标", "Linear")), ("log", T(zh, "对数坐标", "Log scale"))], "lin")
                   + lg([("c1", T(zh, "合计", "Total")), ("c2", "Model Y"), ("c3", "Cybercab")]))
    if R.get("cities"):
        h += ('<div class="ut ts-tb"><table><thead><tr><th>' + T(zh, "城市", "City") + "</th><th>" + T(zh, "州", "State") + "</th><th>"
              + T(zh, "在运营", "Active") + "</th><th>Cybercab</th><th>Model Y</th></tr></thead><tbody>")
        for c, st, a, cc, y in R["cities"]:
            h += f'<tr><td class="nm">{esc(c)}</td><td>{st}</td><td>{n0(a)}</td><td>{n0(cc)}</td><td>{n0(y)}</td></tr>'
        h += "</tbody></table></div>"
    rg, fr = R.get("registry") or {}, R.get("fare") or {}
    note = T(zh, f"<b>登记数比在运营数大得多：</b>得州和佛州官方名单上共有 {n0(rg.get('total') or 0)} 辆 Robotaxi（Cybercab {n0(rg.get('cybercab') or 0)} 辆），多出来的是已登记、还没被看到在跑的车，可以看作接下来几个月车队的上限。",
             f"<b>Registered is well above running:</b> the Texas and Florida lists hold {n0(rg.get('total') or 0)} robotaxis ({n0(rg.get('cybercab') or 0)} Cybercabs). The gap is cars registered but not yet seen in service, a rough ceiling for the next few months.")
    if fr.get("robotaxi") and fr.get("uber"):
        note += T(zh, f" 价格方面，近 {fr['days']} 天同一段长途行程 Robotaxi 平均 {fr['robotaxi']}，{fr['uberName']} 为 {fr['uber']}。",
                  f" On price, the same long trip over the last {fr['days']} days averaged {fr['robotaxi']} by robotaxi against {fr['uber']} on {fr['uberName']}.")
    note += T(zh, " 旧金山湾区的车目前仍有安全员，不在统计内。", " Bay Area cars still carry a safety driver and are not counted.")
    h += f'<div class="mm-note">{note}</div>'

    # ---- FSD
    h += h2(T(zh, "FSD 付费客户", "Paying FSD customers"),
            T(zh, "特斯拉从 2025 年四季度起公布有效 FSD 客户数，口径是一次性买断加月度订阅、不含免费试用，正是马斯克 2025 年薪酬方案里“1,000 万 FSD 订阅”目标用的口径。占比用 2012 年以来累计交付的车辆数做分母，是对存量车队渗透率的近似。",
              "Tesla began reporting active FSD customers with Q4 2025: upfront buyers plus monthly subscribers, free trials excluded, the same measure as the 10 million FSD subscriptions goal in Musk's 2025 pay package. The share uses every car delivered since 2012 as the base, a rough guide to penetration of the fleet."))
    h += chart(T(zh, "有效 FSD 客户（百万）", "Active FSD customers (millions)"), "ts-fsd",
               T(zh, f"一年里从 {fsd[0][1]:.2f} 百万涨到 {fsd[-1][1]:.2f} 百万，占累计交付从 {pen[0][2]:.1f}% 升到 {pen[-1][2]:.1f}%。三季度时一半客户是按月订阅，另一半是一次性买断。",
                 f"From {fsd[0][1]:.2f}M to {fsd[-1][1]:.2f}M in a year, or from {pen[0][2]:.1f}% to {pen[-1][2]:.1f}% of all cars delivered. By Q3 half were monthly subscribers and half had bought outright."))
    h += ('<div class="ut ts-tb"><table><thead><tr><th>' + T(zh, "市场", "Market") + "</th><th>" + T(zh, "状态", "Status") + "</th><th>"
          + T(zh, "说明", "Notes") + "</th></tr></thead><tbody>")
    for m in C["fsd_markets"]:
        h += (f'<tr><td class="nm">{esc(m["zh"] if zh else m["en"])}</td><td><span class="ts-st {m["st"]}">{esc(m["s_zh"] if zh else m["s_en"])}</span></td>'
              f'<td class="tx">{esc(m["n_zh"] if zh else m["n_en"])}</td></tr>')
    h += "</tbody></table></div>"
    h += ('<p class="tcap">' + T(zh, "特斯拉只公布全球 FSD 客户总数，不按市场拆分；北美的开通率来自三季度业绩会。",
                                 "Tesla reports only a global FSD total, not by market; the North American take-up comes from the Q3 earnings call.") + "</p>")

    # ---- sales
    h += h2(T(zh, "销量", "Sales"),
            T(zh, "全球交付来自特斯拉季报；中国是乘联会的批发数（含上海工厂出口）；欧洲是 ACEA 的新车注册数（欧盟 + EFTA + 英国）；美国特斯拉不公布，用 Cox Automotive / KBB 的估算。",
              "Global deliveries are Tesla's quarterly figures; China is CPCA wholesale (including exports from Shanghai); Europe is ACEA new registrations (EU + EFTA + UK); Tesla does not report the US, so that is Cox Automotive / KBB's estimate."))
    h += chart(T(zh, "全球季度交付（辆）", "Quarterly deliveries worldwide"), "ts-del",
               T(zh, f"{last_q} 交付 {n0(last_v)} 辆，同比 {pcs(yoy(last_v, yq))}。2023 年全年 181 万辆是高点，2024、2025 年连续两年下滑。",
                 f"{last_q} deliveries were {n0(last_v)}, {pcs(yoy(last_v, yq))} y/y. The 1.81 million of 2023 is still the annual high; 2024 and 2025 both fell."))
    if CN.get("months"):
        h += chart(T(zh, "特斯拉中国月度批发（含出口，辆）", "Tesla China monthly wholesale, incl. exports"), "ts-cn",
                   T(zh, "乘联会数据，经 CnEVPost 整理，每月初自动更新。", "CPCA data compiled by CnEVPost, updated automatically early each month."),
                   lg([("c5", "2024"), ("c2", "2025"), ("c1", "2026")]))
    if EU.get("months"):
        dv = EU.get("derived") or []
        h += chart(T(zh, "特斯拉欧洲月度新车注册（EU+EFTA+UK，辆）", "Tesla Europe monthly registrations (EU+EFTA+UK)"), "ts-eu",
                   T(zh, "ACEA 月度新闻稿，每月下旬自动更新。季末月份（3、6、9、12 月）是交付高峰。", "ACEA's monthly release, updated automatically late each month. Quarter-end months carry the delivery peaks.")
                   + (T(zh, f" * {'、'.join(ymz(x, True) for x in dv)} 的 ACEA 原文缺失，由前后月份的年初至今累计倒推。", f" * {', '.join(dv)}: ACEA's release is missing; worked back from the year-to-date totals either side.") if dv else ""),
                   lg([("c5", "2024"), ("c2", "2025"), ("c1", "2026")]))
    # Q3 by market
    qm = {"Q1": ["01", "02", "03"], "Q2": ["04", "05", "06"], "Q3": ["07", "08", "09"], "Q4": ["10", "11", "12"]}
    rows = []

    def qsum(series_m, series_v, y, q):
        mm = dict(zip(series_m, series_v))
        ks = [f"{y}-{m}" for m in qm[q]]
        return sum(mm[k] for k in ks) if all(k in mm for k in ks) else None
    y, q = last_q[:4], last_q[4:]
    rows.append((T(zh, "全球交付", "Global deliveries"), last_v, yq, T(zh, "特斯拉季报", "Tesla")))
    if CN.get("months"):
        rows.append((T(zh, "中国批发（含出口）", "China wholesale incl. exports"), qsum(CN["months"], CN["wholesale"], y, q), qsum(CN["months"], CN["wholesale"], int(y) - 1, q), T(zh, "乘联会；出口部分销往欧洲和亚太，与下两行有重叠", "CPCA; exports go to Europe and Asia-Pacific, overlapping the rows below")))
    if EU.get("months"):
        rows.append((T(zh, "欧洲注册（EU+EFTA+UK）", "Europe registrations (EU+EFTA+UK)"), qsum(EU["months"], EU["units"], y, q), qsum(EU["months"], EU["units"], int(y) - 1, q), "ACEA"))
    us = dict((a, b) for a, b in C.get("us_kbb", []))
    if last_q in us:
        rows.append((T(zh, "美国（估算）", "United States (estimate)"), us[last_q], us.get(f"{int(y) - 1}{q}"), "Cox Automotive / KBB"))
    h += ('<div class="ut ts-tb"><table><thead><tr><th>' + T(zh, f"{last_q} 分市场", f"{last_q} by market") + "</th><th>" + T(zh, "辆", "Units") + "</th><th>"
          + T(zh, "同比", "y/y") + "</th><th>" + T(zh, "占全球", "Of global") + "</th><th>" + T(zh, "来源", "Source") + "</th></tr></thead><tbody>")
    for nm, v, pv, src in rows:
        if v is None:
            continue
        h += (f'<tr><td class="nm">{nm}</td><td>{n0(v)}</td>{gi.pc(yoy(v, pv))}<td>{v / last_v * 100:.0f}%</td>'
              f'<td class="tx">{src}</td></tr>')
    h += "</tbody></table></div>"

    # ---- other: storage, share price
    h += h2(T(zh, "储能与股价", "Energy storage and the share price"))
    h += chart(T(zh, "储能部署（GWh，季度）", "Energy storage deployed (GWh, quarterly)"), "ts-ess",
               T(zh, f"Megapack 和 Powerwall 合计。{dl[-1][0]} 部署 {dl[-1][2]} GWh，一年前是 {dl[-5][2]} GWh，2023 年同期只有 {dl[-13][2]} GWh。",
                 f"Megapack and Powerwall combined: {dl[-1][2]} GWh in {dl[-1][0]}, against {dl[-5][2]} GWh a year earlier and {dl[-13][2]} GWh in the same quarter of 2023."))
    if PX.get("weekly"):
        h += chart(T(zh, "TSLA 股价（周线，两年）", "TSLA share price (weekly, two years)"), "ts-px",
                   T(zh, f"{PX['date']} 收盘 ${PX['close']:.2f}。", f"Closed at ${PX['close']:.2f} on {PX['date']}."))

    # ---- news
    news = C.get("news") or []
    if news:
        h += h2(T(zh, "近期动态", "Latest developments"), T(zh, f"人工整理，截至 {C['updated']}。", f"Kept by hand, as of {C['updated']}."))
        h += '<ul class="mm-news">'
        for n in news:
            h += (f'<li><time>{esc(n["date"])}</time>{esc(n["zh"] if zh else n["en"])}'
                  f'<a href="{n["url"]}" target="_blank" rel="noopener">{esc(n["src"])} ↗</a></li>')
        h += "</ul>"

    # ---- sources
    h += h2(T(zh, "数据来源", "Sources"))
    h += '<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in C["sources"]) + "</ul>"
    h += ('<p class="tdisc">' + T(zh, "Robotaxi 车队数据来自 The Robotaxi Log（robotaxilog.com，Abhimanyu Yadav 整理，注明出处即可使用），是社区按车牌逐辆记录，并非特斯拉官方数字。仅供研究参考，不构成投资建议。",
                                  "Robotaxi fleet data is from The Robotaxi Log (robotaxilog.com, kept by Abhimanyu Yadav, free to use with credit), a community record by licence plate, not an official Tesla figure. For research only, not investment advice.") + "</p></div>")
    h += seo.related(h, lang)
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": lede,
                           "url": "https://zxcapitalgroup.com" + path, "author": {"@type": "Organization", "name": "ZX Capital"}})
    data = {
        "fleet": {"d": ser.get("days", [])[i0:] if ser.get("days") else [], "a": ser.get("active", [])[i0:] if ser.get("days") else [],
                  "c": ser.get("cybercab", [])[i0:] if ser.get("days") else []},
        "cn": {"m": CN.get("months", []), "v": CN.get("wholesale", [])} if CN.get("months") else None,
        "eu": {"m": EU.get("months", []), "v": EU.get("units", []), "dv": {k: 1 for k in EU.get("derived") or []}} if EU.get("months") else None,
        "q": {"q": [r[0] for r in dl], "v": [r[1] for r in dl], "s": [r[2] for r in dl]},
        "fsd": {"q": [r[0] for r in pen], "v": [r[1] for r in pen], "p": [round(r[2], 2) for r in pen]},
        "px": {"d": [r[0] for r in PX["weekly"]], "v": [r[1] for r in PX["weekly"]]} if PX.get("weekly") else None,
    }
    js = "<script>window.TS=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + f";</script><script>{ui.JS}</script><script>{JS}</script>"
    g.page(path.lstrip("/") + "index.html", zx_ui.reskin(zx_read.report(h.replace("</body>", js + "</body>"), lang, photo=True, light=(4,)), lang, path, path.replace("/zh/", "/"), css=zx_read.CSS, js=zx_read.JS))
    return path


def hub_card(zh, p, D):
    """Card for the /industry/ hub: robotaxi fleet over time."""
    R = (D or {}).get("robotaxi") or {}
    s = R.get("series") or {}
    a = [v for v in s.get("active", []) if v]
    if not a:
        return None
    pts = a[::max(1, len(a) // 40)] + [a[-1]]
    return (f"{p}/industry/tesla/", gi.fig(pts, "#f472b6", f"{R['active']:,}", T(zh, f"Robotaxi 在运营车队 · {R['day']}", f"Robotaxis in service · {R['day']}"), log=True),
            T(zh, "特斯拉", "Tesla"),
            T(zh, "Robotaxi 车队逐日规模、FSD 付费客户和各市场开通情况、全球与中欧美销量。", "The robotaxi fleet day by day, paying FSD customers by market, and sales worldwide, in China, Europe and the US."))


def main():
    g.OUT = ROOT
    D = json.load(open(os.path.join(ROOT, "data", "tesla.json"), encoding="utf-8"))
    C = json.load(open(os.path.join(ROOT, "content", "tesla.json"), encoding="utf-8"))
    cr = json.load(open(os.path.join(ROOT, "assets", "industry", "credits.json"), encoding="utf-8"))["cybercab"]
    out = [tesla_page(lang, D, C, cr) for lang in ("en", "zh")]
    print("wrote", *out)


if __name__ == "__main__":
    main()
