"""The optical-module page of the industry section: /industry/optical/ (+ /zh/). AI compute is gen_industry_compute.py, power gen_industry_power.py.

    python scripts/gen_industry_ai.py

Reads data/industry_ai.json (update_industry_ai.py) and content/industry_ai.json
(hand-kept facts with sources).
"""
import datetime
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_industry_ai"]
import gen_industry as gi  # noqa: E402
import zx_read  # noqa: E402
import zx_ui  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
gh, ui, g, esc, T = gi.gh, gi.ui, gi.g, gi.esc, gi.T
h2, chart, lg, seg, kpis, pc = gi.h2, gi.chart, gi.lg, gi.seg, gi.kpis, gi.pc

CSS = """
.ai-chain{display:flex;flex-wrap:wrap;align-items:stretch;gap:8px;margin:4px 0 18px}
.ai-chain a,.ai-chain span.k{flex:1 1 130px;display:block;background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:12px 14px;color:#cbd5e1;font-size:13px;line-height:1.55}
.ai-chain a:hover{border-color:#00dc82}.ai-chain b{display:block;color:#f1f5f9;font-size:14.5px;margin-bottom:3px}
.ai-chain i{align-self:center;color:#334155;font-style:normal;font-size:18px}
.ai-chain .on{border-color:#00dc82;background:linear-gradient(180deg,rgba(0,220,130,.08),#0b0f16)}
.ai-q{border-left:3px solid #a78bfa;background:#0b0f16;border-radius:0 12px 12px 0;padding:12px 16px;margin:6px 0 16px;color:#cbd5e1;font-size:14px;line-height:1.8}
.ai-q small{display:block;color:#64748b;font-size:12px;margin-top:4px}
.ai-verdict{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:6px 0 16px}
.ai-verdict div{background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:14px 16px;font-size:13.5px;line-height:1.75;color:#94a3b8}
.ai-verdict b{display:block;color:#f1f5f9;font-size:14.5px;margin-bottom:4px}
.ai-verdict em{font-style:normal;font-size:11.5px;padding:1px 7px;border-radius:6px;margin-left:6px;vertical-align:1px}
.ai-verdict .ok{border:1px solid #00dc82;color:#00dc82}.ai-verdict .mid{border:1px solid #f0a050;color:#f0a050}.ai-verdict .no{border:1px solid #f04a5a;color:#f04a5a}
.ai-gen{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:6px 0 16px}
.ai-gen div{background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:14px 16px}
.ai-gen b{display:block;font-family:'Space Mono',monospace;color:#00dc82;font-size:20px}
.ai-gen small{display:block;color:#64748b;font-size:12px;margin:2px 0 8px}
.ai-gen p{margin:0;color:#94a3b8;font-size:13px;line-height:1.7}
.sv .s6{fill:none;stroke:#f472b6;stroke-width:1.5}#op-us .s3,#op-cn .s3,#ai-capex .s3{stroke-dasharray:none}.zt .c6{background:#f472b6}.sv .s7{fill:none;stroke:#facc15;stroke-width:1.5}
.sv .lp{fill:none;stroke:#a78bfa;stroke-width:2;stroke-dasharray:6 5}.sv .pj{fill:none;stroke:#00dc82;stroke-width:2;stroke-dasharray:3 4;opacity:.8}
.sv .ga{fill:url(#zxg);stroke:none}.sv .b2{fill:#f0a050}.sv .b2.cap{fill:#f04a5a}
.ai-tb td.nm{font-family:inherit;text-align:left;color:#e2e8f0;white-space:nowrap}.ai-tb td.nm small{display:block;color:#64748b;font-size:11px}
.ai-tb td.tx{font-family:inherit;text-align:left;color:#94a3b8;white-space:normal;min-width:120px}
@media(max-width:860px){.ai-verdict,.ai-gen{grid-template-columns:1fr}.ai-chain i{display:none}}
"""

GRAD = ('<svg width="0" height="0" style="position:absolute"><defs><linearGradient id="zxg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#00dc82" stop-opacity=".3"/><stop offset="1" stop-color="#00dc82" stop-opacity="0"/></linearGradient></defs></svg>')

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,A=window.AI,R=[];
function nn(a){return a.map(function(v){return v===null||v===undefined?NaN:v})}
function tabs(id,fn){var el=$(id);if(!el)return;el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});fn(b.dataset.v)})}
function mw(v){return v>=1000?(v/1000).toFixed(v>=10000?0:1).replace('.0','')+' GW':v.toFixed(0)+' MW'}
function ym(s){return Z?s.slice(0,4)+'年'+(+s.slice(5,7))+'月':s.slice(0,7)}
function q(s){return Z?s.slice(2,4)+'年Q'+s.slice(5):s.slice(2)}
if($('ai-largest')){var L=A.lg;R.push(function(){
 ZT.line($('ai-largest'),{n:L.d.length,h:window.innerWidth<560?260:340,log:true,zero:false,xfmt:function(i){return L.d[i].slice(0,4)},yfmt:mw,
  series:[{ys:nn(L.leo),cls:'lp'},{ys:nn(L.proj),cls:'pj'},{ys:nn(L.act),cls:'s1'}],
  tip:function(i){var a=L.act[i],p=L.proj[i],v=a!==null?a:p;return '<b>'+ym(L.d[i])+'</b>'+(v!==null?'<br><i class="c1"></i>'+(a!==null?(Z?'实际最大 ':'Largest built '):(Z?'Epoch 预估 ':'Epoch estimate '))+'<b>'+mw(v)+'</b><br><span style="color:#94a3b8">'+L.n[i]+'</span>':'')
   +'<br><i class="c4"></i>'+(Z?'Leopold 路径 ':'Leopold path ')+'<b>'+mw(L.leo[i])+'</b>'}})})}
if($('ai-capex')){var C=A.cx,cl=['s2','s3','s4','s6','s5'];R.push(function(){
 var tot=nn(C.total),lo=Math.min.apply(null,tot.filter(isFinite));
 ZT.line($('ai-capex'),{n:C.q.length,h:300,zero:true,xfmt:function(i){return q(C.q[i])},yfmt:function(v){return '$'+v.toFixed(0)+'B'},
  series:[{ys:tot,cls:'ga',area:true,nodot:true},{ys:nn(C.leo),cls:'lp'}].concat(C.cos.map(function(c,j){return {ys:nn(c.v),cls:cl[j]}})).concat([{ys:tot,cls:'s1'}]),
  tip:function(i){return '<b>'+q(C.q[i])+'</b><br><i class="c1"></i>'+(Z?'合计 ':'Total ')+'<b>$'+(+C.total[i]).toFixed(1)+'B</b>'+(C.leo[i]!==null?'<br><i class="c4"></i>Leopold <b>$'+C.leo[i].toFixed(0)+'B</b>':'')
   +C.cos.map(function(c,j){return c.v[i]===null?'':'<br><i class="c'+[2,3,4,6,5][j]+'"></i>'+c.n+' <b>$'+c.v[i].toFixed(1)+'B</b>'}).join('')}})})}
function qline(id,D,unit,cls){if(!$(id))return;R.push(function(){
 ZT.line($(id),{n:D.q.length,h:280,zero:true,xfmt:function(i){return q(D.q[i])},yfmt:function(v){return unit==='cny'?v.toFixed(0)+(Z?'亿':''):'$'+v.toFixed(1)+'B'},
  series:D.cos.map(function(c,j){return {ys:nn(c.v),cls:cls[j]}}),
  tip:function(i){return '<b>'+q(D.q[i])+'</b>'+D.cos.map(function(c,j){return c.v[i]===null?'':'<br><i class="c'+cls[j].slice(1)+'"></i>'+c.n+' <b>'+(unit==='cny'?(Z?c.v[i].toFixed(1)+' 亿元':(c.v[i]/10).toFixed(1)+' bn yuan'):'$'+c.v[i].toFixed(2)+'B')+'</b>'}).join('')}})})}
if(A.cn)qline('op-cn',A.cn,'cny',['s1','s2','s3','s4','s6']);
if(A.us)qline('op-us',A.us,'usd',['s3','s4','s2']);
function pline(id,P){if(!$(id))return;var st='lin';function d(){
 ZT.line($(id),{n:P.d.length,h:280,log:st==='log',zero:false,xfmt:function(i){return P.d[i].slice(2,7)},yfmt:function(v){return v.toFixed(0)},
  series:[{ys:nn(P.bench),cls:'s5'},{ys:nn(P.sp),cls:'spx'},{ys:nn(P.bk),cls:'s1'}],refs:[{y:100,t:''}],
  tip:function(i){return '<b>'+P.d[i]+'</b><br><i class="c1"></i>'+P.bn+' <b>'+(+P.bk[i]).toFixed(0)+'</b><br><i class="c5"></i>'+P.benchn+' <b>'+(+P.bench[i]).toFixed(0)+'</b><br><i class="cpx"></i>'+(Z?'标普500 ':'S&P 500 ')+'<b>'+(+P.sp[i]).toFixed(0)+'</b>'}})}
 R.push(d);tabs(id+'-s',function(v){st=v;d()})}
if(A.px)pline('op-px',A.px);if(A.pp)pline('pw-px',A.pp);
if($('pw-pjm')){var J=A.pjm;R.push(function(){ZT.bars($('pw-pjm'),{n:J.y.length,ys:J.v,h:260,xfmt:function(i){return J.y[i]},yfmt:function(v){return '$'+v.toFixed(0)},
 cls:function(i){return 'b2'+(J.cap[i]?' cap':'')},tip:function(i){return '<b>'+J.y[i]+'</b><br>$'+J.v[i].toFixed(2)+(Z?' /兆瓦·天':' /MW-day')+(J.cap[i]?(Z?'（触及价格上限）':' (at the cap)'):'')}})})}
if($('pw-price')){var E=A.ep;R.push(function(){ZT.line($('pw-price'),{n:E.m.length,h:260,zero:false,xfmt:function(i){return E.m[i].slice(0,4)},yfmt:function(v){return (v*100).toFixed(0)+'¢'},
 series:[{ys:E.v,base:E.v.map(function(){return Math.min.apply(null,E.v)}),cls:'ga',area:true,nodot:true},{ys:E.v,cls:'s1'}],
 tip:function(i){return '<b>'+ym(E.m[i])+'</b><br>'+(E.v[i]*100).toFixed(1)+(Z?' 美分/千瓦时':'¢ per kWh')}})})}
if($('pw-gw')){var W=A.gw;R.push(function(){ZT.line($('pw-gw'),{n:W.d.length,h:280,zero:true,xfmt:function(i){return W.d[i].slice(0,4)},yfmt:function(v){return v.toFixed(0)+' GW'},
 series:[{ys:nn(W.act),cls:'s1'},{ys:nn(W.proj),cls:'pj'},{ys:W.leo,cls:'lp'}],
 tip:function(i){var a=W.act[i],p=W.proj[i];return '<b>'+ym(W.d[i])+'</b><br><i class="c1"></i>'+(a!==null?(Z?'已建成 ':'Built '):(Z?'Epoch 预估 ':'Epoch estimate '))+'<b>'+(a!==null?a:p).toFixed(1)+' GW</b>'+(W.leo[i]===W.leo[i]?'<br><i class="c4"></i>'+(Z?'Leopold 路径 ':'Leopold path ')+'<b>'+W.leo[i].toFixed(0)+' GW</b>':'')}})})}
function draw(){R.forEach(function(f){f()})}draw();
var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;draw()}});
})();
"""

PAGES = [("ai", "AI 算力集群", "AI compute"), ("optical", "光模块", "Optical modules"), ("power", "电力", "Power")]


def chain(zh, p, on):
    items = [("/industry/memory/", "memory", T(zh, "芯片与存储", "Chips & memory"), T(zh, "GPU 要配 HBM，DRAM/NAND 跟着涨", "GPUs need HBM; DRAM and NAND follow")),
             ("/industry/optical/", "optical", T(zh, "光模块", "Optical"), T(zh, "数万张卡要靠光连成一台机器", "Light ties tens of thousands of chips into one machine")),
             ("/industry/ai/", "ai", T(zh, "数据中心", "Data centres"), T(zh, "单体从 10 MW 走向 GW 级", "From 10 MW sites to gigawatt campuses")),
             ("/industry/power/", "power", T(zh, "电力", "Power"), T(zh, "最难扩张的一环", "The hardest link to grow"))]
    h = '<nav class="ai-chain">'
    for k, (href, key, t, d) in enumerate(items):
        if k:
            h += "<i>→</i>"
        h += f'<a href="{p}{href}" class="{"on" if key == on else ""}"><b>{t}</b>{d}</a>'
    return h + "</nav>"


def shell(lang, title, desc, path):
    h = gh.shell(lang, f"{title} | ZX Capital", desc[:155], path, "industry")
    return h.replace("</head>", f"<style>{ui.CSS}{gi.CSS}{CSS}</style></head>") + '<div class="hx zt">' + GRAD


def header(zh, p, title, lede, meta):
    return (f'<header class="hub-h">{gi.crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, title)])}'
            f'<h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')


# first screen of each report: which chart opens it, which figure leads, which chapters sit on the light ground
FIRST = {"ai": dict(chart="ai-largest", light=(3,)), "optical": dict(chart="op-cn", kpi=2, light=(0,))}


def finish(h, lang, path, title, lede, data):
    h += "</div>"
    h += seo.related(h, lang)
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": lede,
                           "url": "https://zxcapitalgroup.com" + path, "author": {"@type": "Organization", "name": "ZX Capital"}})
    js = "<script>window.AI=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + f";</script><script>{ui.JS}</script><script>{JS}</script>"
    g.page(path.lstrip("/") + "index.html", zx_ui.reskin(zx_read.report(h.replace("</body>", js + "</body>"), lang, **FIRST[path.strip("/").split("/")[-1]]), lang, path, path.replace("/zh/", "/"), css=zx_read.CSS, js=zx_read.JS))
    return path


def src_list(items):
    return '<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in items) + "</ul>"


def stale(zh, blk):
    return T(zh, "（本次未能更新，显示上次数据）", " (not refreshed this run; last good data shown)") if blk and blk.get("stale") else ""


# ------------------------------------------------------------------ /industry/ai/
def basket(P, grp, zh, bench_t):
    blk = P[grp]
    d = blk["dates"]
    rel = []
    for it in blk["items"]:
        c = it["c"]
        f = next((v for v in c if v), None)
        rel.append([v / f * 100 if (v and f) else None for v in c])
    bk = []
    for i in range(len(d)):
        vs = [r[i] for r in rel if r[i] is not None]
        bk.append(round(sum(vs) / len(vs), 1) if vs else None)
    B = {it["t"]: it for it in P["bench"]["items"]}

    def reb(t):
        c = B[t]["c"]
        f = next((v for v in c if v), None)
        return [round(v / f * 100, 1) if (v and f) else None for v in c]
    return {"d": d, "bk": bk, "bench": reb(bench_t), "sp": reb("^GSPC"), "bn": T(zh, "等权组合", "Equal-weight basket"),
            "benchn": B[bench_t]["zh"] if zh else B[bench_t]["en"]}


def ret_table(zh, blk):
    d = blk["dates"]
    i1 = max(0, len(d) - 53)
    h = ('<div class="ut ai-tb"><table><thead><tr><th style="text-align:left">' + T(zh, "公司", "Company") + "</th><th>" + T(zh, "代码", "Ticker") + "</th><th>"
         + T(zh, "最新价", "Last") + "</th><th>" + T(zh, "1 年涨跌", "1 year") + "</th><th>" + T(zh, f"自 {d[0][:7]}", f"Since {d[0][:7]}") + "</th></tr></thead><tbody>")
    for it in blk["items"]:
        c = it["c"]
        last = next((v for v in reversed(c) if v), None)
        if last is None:
            continue
        f = next((v for v in c if v), None)
        y1 = next((v for v in c[i1:] if v), None)
        h += (f'<tr><td class="nm">{esc(it["zh"] if zh else it["en"])}</td><td>{it["t"].replace(".SZ", "")}</td><td>{last:,.2f}</td>'
              f'{pc((last / y1 - 1) * 100 if y1 else None)}{pc((last / f - 1) * 100 if f else None)}</tr>')
    return h + "</tbody></table></div>"


def qseries(blk, keys, zh, val=lambda x: x, since="2022Q1"):
    qs = sorted({k for c in keys for k in blk[c]["q"] if k >= since})
    return {"q": qs, "cos": [{"n": blk[c]["zh"] if zh else blk[c]["en"], "v": [val(blk[c]["q"].get(k)) for k in qs]} for c in keys]}


# ------------------------------------------------------------------ /industry/optical/
def optical_page(lang, D, F):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/optical/"
    O = F["optical"]
    title = T(zh, "光模块", "Optical modules")
    lede = T(zh, "AI 集群里把成千上万张 GPU 连成一台机器的光收发模块：它是什么、为什么跟着算力翻倍、谁在做，以及龙头公司逐季收入。",
             "The optical transceivers that tie thousands of GPUs into one machine: what they are, why they grow with compute, who makes them, and the leaders' revenue quarter by quarter.")
    meta = T(zh, f"<b>财报数据截至 {D['updated']}</b> · 东方财富 · SEC · LightCounting / TrendForce 公开数据 · 每周一至五自动更新",
             f"<b>Filings to {D['updated']}</b> · East Money · SEC · LightCounting / TrendForce public figures · refreshed every weekday")
    h = shell(lang, title, lede, path) + header(zh, p, title, lede, meta) + chain(zh, p, "optical")
    cn = D["cn_optical"]
    inno = cn["300308"]["q"]
    lq = max(inno)
    yq = f"{int(lq[:4]) - 1}{lq[4:]}"
    lm, tu = O["lc_market"]["rows"], O["tf_units"]
    h += kpis([
        (T(zh, "AI 集群光模块市场", "AI-cluster optics market"), f"${lm[-1][1]:.0f}B", T(zh, f"{lm[-1][0]} 年预测 · {lm[0][0]} 年 ${lm[0][1]}B（LightCounting）", f"{lm[-1][0]} forecast · ${lm[0][1]}B in {lm[0][0]} (LightCounting)"), "g"),
        (T(zh, "800G 及以上出货", "800G+ shipments"), T(zh, f"{tu['u2026']} 百万只", f"{tu['u2026']}M units"), T(zh, f"2026 年 · 2025 年 {tu['u2025']} 百万只（TrendForce）", f"2026 · {tu['u2025']}M in 2025 (TrendForce)"), ""),
        (T(zh, f"中际旭创 {lq} 营收", f"Innolight revenue {lq}"), T(zh, f"{inno[lq][0]:.0f} 亿元", f"¥{inno[lq][0] / 10:.1f}bn"),
         T(zh, f"同比 {inno[lq][0] / inno[yq][0] * 100 - 100:+.0f}% · 净利 {inno[lq][1]:.0f} 亿", f"{inno[lq][0] / inno[yq][0] * 100 - 100:+.0f}% y/y · profit ¥{inno[lq][1] / 10:.1f}bn"), ""),
        (T(zh, "800G+ 占出货比重", "800G+ share of units"), f"{tu['share2026']:.0f}%+", T(zh, f"2026 年 · 2024 年 {tu['share2024']}%", f"2026 · {tu['share2024']}% in 2024"), ""),
    ])
    h += h2(T(zh, "光模块是什么", "What an optical module is"),
            T(zh, "GPU 之间、交换机之间的数据，跑几米以上就得从电信号变成光信号走光纤。光模块就是插在交换机和网卡上的“翻译器”：一端是电，一端是激光和光纤。训练集群越大，GPU 之间的网络层数越多，需要的光模块数量增长得比 GPU 本身还快。",
              "Beyond a few metres, data between GPUs and switches has to turn from electrical signals into light on fibre. An optical module is the plug-in translator on each switch and network card: electrons on one side, a laser and fibre on the other. The bigger the training cluster, the more network layers it needs, so module counts grow faster than GPU counts."))
    gens = [("400G", T(zh, "2019–2023 主力", "mainstay 2019–2023"), T(zh, "云计算时代的数据中心主力规格，H100 早期集群也大量使用。", "The cloud-era workhorse, also widely used in early H100 clusters.")),
            ("800G", T(zh, "2023 年起放量", "ramping since 2023"), T(zh, "H100/H200 和 Blackwell 集群的主力；单通道 100G，8 路并行。", "The mainstay of H100/H200 and Blackwell clusters: eight lanes of 100G.")),
            ("1.6T", T(zh, "2025–2026 年起量", "ramping 2025–2026"), T(zh, "单通道 200G。LightCounting 预计 2026 年 1.6T 芯片组销售额超过 20 亿美元。", "200G per lane. LightCounting expects 1.6T chipset sales above $2B in 2026.")),
            ("3.2T / CPO", T(zh, "下一代", "next"), T(zh, "速率再翻倍；共封装光学（CPO）把光引擎直接放到交换芯片旁边，省电但难维修，和可插拔模块并存。", "Double again; co-packaged optics put the optical engine next to the switch chip, saving power at the cost of serviceability, alongside pluggables."))]
    h += '<div class="ai-gen">' + "".join(f"<div><b>{a}</b><small>{b}</small><p>{c}</p></div>" for a, b, c in gens) + "</div>"
    h += ('<div class="mm-note">' + T(zh,
          f"<b>几个常见名词：</b>EML 是传统的磷化铟激光芯片，速率高但产能紧；<b>硅光</b>用硅晶圆做调制器、外接激光器，便于大规模制造；<b>LPO</b> 去掉模块里的 DSP 芯片以省电；<b>CPO</b> 是共封装光学。TrendForce 估算谷歌 2026 年约 400 万颗 TPU 将带来 {tu['tpu_2026_m']} 百万只以上 800G+ 模块需求，约每颗芯片 1.5 只。",
          f"<b>Terms:</b> EML is the classic indium-phosphide laser chip, fast but capacity-constrained; <b>silicon photonics</b> builds modulators on silicon wafers with an external laser, easier to make at scale; <b>LPO</b> drops the module's DSP chip to save power; <b>CPO</b> is co-packaged optics. TrendForce reckons Google's ~4M TPUs in 2026 need more than {tu['tpu_2026_m']}M 800G+ modules, about 1.5 per chip.") + "</div>")

    keys = ["300308", "300502", "002281", "000988", "300394"]
    h += h2(T(zh, "龙头公司逐季收入", "Leaders' revenue by quarter"),
            T(zh, "A 股五家单季营业收入（亿元，由累计数相减得出）。" + O["ranking_2025"]["note_zh"], "Quarterly revenue of five A-share makers (100m yuan, from cumulative filings). " + O["ranking_2025"]["note_en"]))
    cnq = qseries(cn, keys, zh, val=lambda x: x[0] if x else None)
    h += chart(T(zh, "A 股光模块公司单季营收（亿元）", "A-share optical makers, quarterly revenue (100m yuan)"), "op-cn",
               T(zh, f"中际旭创 {lq} 单季营收 {inno[lq][0]:.0f} 亿元，是 2023 年同季的 {inno[lq][0] / inno[f'2023{lq[4:]}'][0]:.0f} 倍；新易盛同期 {cn['300502']['q'][lq][0]:.0f} 亿元。" + stale(zh, cn),
                 f"Innolight booked ¥{inno[lq][0] / 10:.1f}bn in {lq}, {inno[lq][0] / inno[f'2023{lq[4:]}'][0]:.0f}× the same quarter of 2023; Eoptolink ¥{cn['300502']['q'][lq][0] / 10:.1f}bn." + stale(zh, cn)),
               lg([(f"c{c}", s["n"]) for c, s in zip(["1", "2", "3", "4", "6"], cnq["cos"])]))
    h += ('<div class="ut ai-tb"><table><thead><tr><th style="text-align:left">' + T(zh, "公司", "Company") + "</th><th>" + T(zh, f"{lq} 营收", f"Revenue {lq}") + "</th><th>"
          + T(zh, "同比", "y/y") + "</th><th>" + T(zh, f"{lq} 净利润", f"Profit {lq}") + "</th><th>" + T(zh, "同比", "y/y") + "</th><th>" + T(zh, "净利率", "Margin") + "</th></tr></thead><tbody>")
    for c in keys:
        qq = cn[c]["q"]
        if lq not in qq:
            continue
        r, n = qq[lq]
        ry, ny = (qq.get(yq) or [None, None])
        h += (f'<tr><td class="nm">{esc(cn[c]["zh"] if zh else cn[c]["en"])}<small>{c}</small></td><td>{r:,.1f}</td>{pc((r / ry - 1) * 100 if ry else None)}'
              f'<td>{n:,.1f}</td>{pc((n / ny - 1) * 100 if (ny and ny > 0) else None)}<td>{n / r * 100:.0f}%</td></tr>')
    h += "</tbody></table></div><p class='tcap'>" + T(zh, "单位：亿元人民币。", "In 100 million yuan.") + "</p>"
    us = D["us_optical"]
    usq = qseries(us, ["COHR", "LITE", "FN"], zh)
    h += chart(T(zh, "美股光通信公司单季营收（十亿美元）", "US optical companies, quarterly revenue ($ billions)"), "op-us",
               T(zh, "Coherent 和 Lumentum 既做模块也做激光芯片（EML），Fabrinet 是英伟达等客户的光模块代工厂。Coherent 2022 年三季度的跳升是 II-VI 收购 Coherent 后合并报表。财年不同，按财季截止月归入日历季度。" + stale(zh, us),
                 "Coherent and Lumentum make both modules and laser chips (EMLs); Fabrinet is the contract manufacturer for Nvidia and others. Coherent's jump in Q3 2022 is II-VI consolidating Coherent after buying it. Fiscal quarters are placed in the calendar quarter they mostly cover." + stale(zh, us)),
               lg([(f"c{c}", s["n"]) for c, s in zip(["3", "4", "2"], usq["cos"])]))

    chainrows = [(T(zh, "光芯片（激光器/EML）", "Laser chips (EML)"), "Lumentum, Coherent, " + T(zh, "源杰科技、博通", "Yuanjie, Broadcom")),
                 (T(zh, "DSP 电芯片", "DSP chips"), T(zh, "博通、Marvell", "Broadcom, Marvell")),
                 (T(zh, "光器件/无源", "Optical components"), T(zh, "天孚通信、Coherent", "TFC Optical, Coherent")),
                 (T(zh, "光模块", "Modules"), T(zh, "中际旭创、新易盛、Coherent、光迅科技、华工科技（华工正源）", "Innolight, Eoptolink, Coherent, Accelink, HGTECH")),
                 (T(zh, "代工", "Contract manufacturing"), "Fabrinet"),
                 (T(zh, "客户", "Buyers"), T(zh, "英伟达、谷歌、亚马逊、Meta、微软", "Nvidia, Google, Amazon, Meta, Microsoft"))]
    h += h2(T(zh, "产业链", "Supply chain"))
    h += '<div class="ut ai-tb"><table><tbody>' + "".join(f'<tr><td class="nm">{a}</td><td class="tx">{b}</td></tr>' for a, b in chainrows) + "</tbody></table></div>"

    if D.get("prices"):
        h += h2(T(zh, "股价表现", "Share prices"))
        h += chart(T(zh, f"光模块六家等权组合（{D['prices']['optical']['dates'][0][:7]} = 100）", f"Six optical names, equal weight ({D['prices']['optical']['dates'][0][:7]} = 100)"), "op-px", "",
                   seg("op-px-s", [("lin", T(zh, "线性", "Linear")), ("log", T(zh, "对数", "Log"))], "lin")
                   + lg([("c1", T(zh, "等权组合", "Basket")), ("c5", T(zh, "费城半导体 ETF", "SOXX")), ("cpx", T(zh, "标普500", "S&P 500"))]))
        h += ret_table(zh, D["prices"]["optical"])
    h += h2(T(zh, "数据来源", "Sources"))
    h += src_list([("LightCounting, Optics for AI Clusters (2026-01)", O["lc_market"]["url"]), ("LightCounting, Market Forecast (2026-04)", O["lc_growth"]["url"]),
                   ("TrendForce, 800G+ optical transceivers (2026-02-10)", tu["url"]), (T(zh, "LightCounting 2025 年供应商排名（凤凰网转引）", "LightCounting 2025 vendor ranking (via ifeng)"), O["ranking_2025"]["url"]),
                   (T(zh, "东方财富数据中心 · 业绩报表", "East Money data centre, results"), "https://data.eastmoney.com/bbsj/"), ("SEC EDGAR company facts", "https://www.sec.gov/edgar/sec-api-documentation")])
    h += '<p class="tdisc">' + T(zh, "市场规模和出货量为研究机构的公开预测，不同机构口径不同。仅供研究参考，不构成投资建议。", "Market sizes and unit counts are research firms' public forecasts and scopes differ between firms. For research only, not investment advice.") + "</p>"
    data = {"cn": cnq, "us": usq}
    if D.get("prices"):
        data["px"] = basket(D["prices"], "optical", zh, "SOXX")
    return finish(h, lang, path, title, lede, data)


def main():
    g.OUT = ROOT
    D = json.load(open(os.path.join(ROOT, "data", "industry_ai.json"), encoding="utf-8"))
    F = json.load(open(os.path.join(ROOT, "content", "industry_ai.json"), encoding="utf-8"))
    out = []
    for lang in ("en", "zh"):
        out.append(optical_page(lang, D, F))
    print("wrote", *out)


if __name__ == "__main__":
    main()
