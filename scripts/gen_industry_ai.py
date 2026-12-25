"""AI pages of the industry section: /industry/ai/, /industry/optical/, /industry/power/ (+ /zh/).

    python scripts/gen_industry_ai.py

Reads data/industry_ai.json (update_industry_ai.py) and content/industry_ai.json
(hand-kept facts with sources). The frame is Leopold Aschenbrenner's June 2024
essay "Situational Awareness": his forecasts are set against what has actually
been built, spent and priced since.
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


def leo_quote(zh, F):
    L = F["leopold"]
    return ('<div class="ai-q">' + T(zh,
            "Leopold Aschenbrenner 在 2024 年 6 月的长文《Situational Awareness》里做了一张粗算表：最大的训练集群每两年放大约 10 倍，从 2022 年的约 1 万张 H100、10 兆瓦，到 2026 年约 100 万张、1 吉瓦，再到 2030 年约 1 亿张、100 吉瓦、超过美国发电量的五分之一。他认为卡脖子的不是芯片，而是电。",
            "In his June 2024 essay Situational Awareness, Leopold Aschenbrenner sketched a back-of-the-envelope table: the largest training cluster grows about 10× every two years, from ~10k H100s and 10 MW in 2022 to ~1M and 1 GW in 2026, and ~100M and 100 GW by 2030, more than a fifth of US electricity output. The binding constraint, he argued, is power, not chips.")
            + f'<small><a href="{L["url"]}" target="_blank" rel="noopener" style="color:#a78bfa">Situational Awareness · Racing to the Trillion-Dollar Cluster</a>'
            + T(zh, "（本站转述，非原文）", " (paraphrased)") + "</small></div>")


def interp_log(points, xs):
    """Log-linear interpolation (and extrapolation from the end segments) of (x, y) points at xs."""
    out = []
    for x in xs:
        a, b = (points[0], points[1]) if x <= points[0][0] else (points[-2], points[-1]) if x >= points[-1][0] else \
            next((points[i], points[i + 1]) for i in range(len(points) - 1) if points[i][0] <= x <= points[i + 1][0])
        t = (x - a[0]) / (b[0] - a[0])
        out.append(math.exp(math.log(a[1]) + t * (math.log(b[1]) - math.log(a[1]))))
    return out


def yfrac(d):
    d = datetime.date.fromisoformat(d)
    return d.year + (d.timetuple().tm_yday - 1) / 365.25


def shell(lang, title, desc, path):
    h = gh.shell(lang, f"{title} | ZX Capital", desc[:155], path, "industry")
    return h.replace("</head>", f"<style>{ui.CSS}{gi.CSS}{CSS}</style></head>") + '<div class="hx zt">' + GRAD


def header(zh, p, title, lede, meta):
    return (f'<header class="hub-h">{gi.crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, title)])}'
            f'<h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')


# first screen of each report: which chart opens it, which figure leads, which chapters sit on the light ground
FIRST = {"ai": dict(chart="ai-largest", light=(3,)), "optical": dict(chart="op-cn", kpi=2, light=(0,)), "power": dict(chart="pw-pjm", light=(3,))}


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
def capex_series(D, F):
    cx = D["capex"]
    qs = sorted({k for v in cx.values() for k in v["q"]})
    # keep quarters where every company has reported
    qs = [k for k in qs if k >= "2022Q1" and all(k in v["q"] for v in cx.values())]
    tot = [round(sum(v["q"][k] for v in cx.values()), 2) for k in qs]
    pts = [(int(r["year"].strip("~")) + 0.5, r["usd_bn"] / 4) for r in F["leopold"]["invest"]]
    xs = [int(k[:4]) + (int(k[5]) - 0.5) / 4 for k in qs]
    leo = [round(v, 1) if x >= 2024.4 else None for x, v in zip(xs, interp_log(pts, xs))]
    cos = [{"n": v["zh"], "en": v["en"], "v": [v["q"].get(k) for k in qs]} for v in cx.values()]
    return {"q": qs, "total": tot, "leo": leo, "cos": cos}


def ai_page(lang, D, F):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/ai/"
    title = T(zh, "AI 算力集群", "AI compute build-out")
    lede = T(zh, "用 Leopold Aschenbrenner《Situational Awareness》的预测做尺子，对照 Epoch AI 跟踪的真实数据中心和五大云厂商的资本开支：AI 算力到底建到了哪一步。",
             "Leopold Aschenbrenner's Situational Awareness forecasts held up against the data centres Epoch AI tracks and the five largest cloud spenders' capital spending: how far the AI build-out has actually got.")
    E, today = D["epoch"], datetime.date.today().isoformat()
    meta = T(zh, f"<b>数据截至 {D['updated']}</b> · Epoch AI 前沿数据中心库（CC BY）· SEC 财报 · 每周一至五自动更新",
             f"<b>Data to {D['updated']}</b> · Epoch AI Frontier Data Centers (CC BY) · SEC filings · refreshed every weekday")
    h = shell(lang, title, lede, path) + header(zh, p, title, lede, meta) + chain(zh, p, "ai") + leo_quote(zh, F)

    top = E["sites"][0]
    tot_now = next((v for d, v in reversed(E["total"]) if d <= today), 0)
    cx = capex_series(D, F)
    last4 = sum(cx["total"][-4:])
    prev4 = sum(cx["total"][-8:-4])
    h += kpis([
        (T(zh, "最大单体 AI 数据中心", "Largest AI data centre"), f"{top['now_mw'] / 1000:.2f} GW",
         T(zh, f"{top['name']} · 约 {top['now_h100e'] / 1e6:.2f} 百万张 H100 当量 · 设施总功率", f"{top['name']} · ~{top['now_h100e'] / 1e6:.2f}M H100-equivalents · facility power"), "g"),
        (T(zh, "Leopold 对 2026 年的预测", "Leopold's 2026 call"), "~1 GW", T(zh, "约 100 万张 H100 · 数百亿美元", "~1M H100s · $10s of billions"), ""),
        (T(zh, "Epoch 跟踪的 AI 数据中心合计", "Tracked AI data centres, total"), f"{tot_now / 1000:.1f} GW",
         T(zh, f"{E['n_sites']} 个前沿站点 · 当前在运容量", f"{E['n_sites']} frontier sites · capacity running now"), ""),
        (T(zh, "五大云厂商近 4 季资本开支", "Big-5 capex, last 4 quarters"), f"${last4:,.0f}B",
         T(zh, f"同比 {last4 / prev4 * 100 - 100:+.0f}% · 截至 {cx['q'][-1]}", f"{last4 / prev4 * 100 - 100:+.0f}% y/y · to {cx['q'][-1]}"), ""),
    ])

    # largest site vs Leopold
    lgst = E["largest"]
    ds = [r[0] for r in lgst]
    leo_pts = [(int(r["year"].strip("~")) + 0.5, r["mw"]) for r in F["leopold"]["clusters"]]
    leo = [round(v, 1) for v in interp_log(leo_pts, [yfrac(d) for d in ds])]
    act = [r[2] if r[0] <= today and r[2] > 0 else None for r in lgst]
    last_act = max(i for i, v in enumerate(act) if v is not None)
    proj = [r[2] if (i >= last_act and r[2] > 0) else None for i, r in enumerate(lgst)]
    names = [r[1] for r in lgst]
    h += h2(T(zh, "最大单体数据中心：预测与现实", "The largest single site: forecast and reality"),
            T(zh, "紫色实线是 Epoch AI 认定的、当时在运的最大 AI 数据中心（总用电容量）；紫色虚线是 Epoch 根据施工进度、许可和设备订单估算的未来规模；粉色虚线是 Leopold 表格的对数插值。",
              "Solid violet: the largest AI data centre running at the time, by total power capacity, per Epoch AI. Dashed violet: Epoch's estimate of future size from construction, permits and equipment orders. Dashed pink: Leopold's table, interpolated on a log scale."))
    i26 = next(i for i, d in enumerate(ds) if d >= "2026-06-30")
    ahead = act[last_act] / leo[last_act]
    rel = (T(zh, f"是 Leopold 路径同期值的 {ahead:.1f} 倍", f"{ahead:.1f}× Leopold's path for the date") if ahead >= 1.1 else
           T(zh, "与 Leopold 路径同期值基本持平", "about level with Leopold's path for the date") if ahead > 0.9 else
           T(zh, f"只有 Leopold 路径同期值的 {ahead:.0%}", f"only {ahead:.0%} of Leopold's path for the date"))
    h += chart(T(zh, "最大单体 AI 数据中心设施总功率（对数坐标）", "Largest AI data centre by facility power (log scale)"), "ai-largest",
               T(zh, f"截至 {ds[last_act][:7]}，最大的 {names[last_act]} 约 {act[last_act] / 1000:.2f} GW，{rel}。"
                     f"Epoch 统计的是整个园区，Leopold 说的是单个训练集群，所以现实曲线一直略高于他的表，两者增速大体一致：约每两年 10 倍。但 Epoch 的在建清单里，2028 年最大单体约 {max(v for v in proj if v) / 1000:.1f} GW，远低于他说的 10 GW：单体扩张开始让位于多园区联网。",
                 f"At {ds[last_act][:7]} the largest site, {names[last_act]}, runs about {act[last_act] / 1000:.2f} GW, {rel}. "
                 f"Epoch counts whole campuses while Leopold meant one training cluster, so the real line sits a little above his table, but the pace matches: about 10× every two years. Epoch's pipeline, though, tops out near {max(v for v in proj if v) / 1000:.1f} GW for a single site by 2028, far below his 10 GW: growth is shifting from one giant site to linked campuses."),
               lg([("c1", T(zh, "已建成最大", "Largest built")), ("c1", T(zh, "Epoch 预估（虚线）", "Epoch estimate (dashed)")), ("c4", T(zh, "Leopold 路径（虚线）", "Leopold path (dashed)"))]))
    _ = i26

    # Leopold table vs reality
    def at_year(y):
        rows = [r for r in lgst if r[0][:4] == y and (y != today[:4] or r[0] <= today)]
        return rows[-1] if rows else None
    h += h2(T(zh, "Leopold 的集群表，逐行对照", "Leopold's cluster table, row by row"))
    h += ('<div class="ut ai-tb"><table><thead><tr><th style="text-align:left">' + T(zh, "年份", "Year") + "</th><th>" + T(zh, "预测：H100 当量", "Forecast: H100e")
          + "</th><th>" + T(zh, "预测：成本", "Forecast: cost") + "</th><th>" + T(zh, "预测：功率", "Forecast: power") + '</th><th style="text-align:left">'
          + T(zh, "现实（Epoch AI）", "Reality (Epoch AI)") + "</th></tr></thead><tbody>")
    for r in F["leopold"]["clusters"]:
        y = r["year"].strip("~")
        a = at_year(y)
        if a and a[2]:
            fut = a[0] > today
            real = (T(zh, "规划中：" if fut else "", "Planned: " if fut else "") + f"{esc(a[1])} · {a[2]:,} MW · " + T(zh, f"约 {a[3] / 1e4:,.0f} 万张 H100 当量", f"~{a[3]:,} H100e")
                    + (f" · ${a[4]:.0f}B" if a[4] else "") + (T(zh, f"（截至 {a[0][:7]}）", f" (at {a[0][:7]})") if a[0][:4] == today[:4] else T(zh, f"（{a[0][:4]} 年末）", f" (end {a[0][:4]})")))
        else:
            real = T(zh, "超出 Epoch 的跟踪范围", "Beyond Epoch's horizon")
        h += (f'<tr><td class="nm">{r["year"]}<small>{esc(r["ref_zh"] if zh else r["ref_en"])}</small></td><td>{r["h100e_t"]}</td>'
              f'<td>{esc(r["cost_zh"] if zh else r["cost_en"])}</td><td>{r["power_t"]}</td><td class="tx">{real}</td></tr>')
    h += "</tbody></table></div>"

    # capex
    lq = cx["q"][-1]
    h += h2(T(zh, "谁在买单：五大云厂商的资本开支", "Who pays: the five biggest cloud spenders"),
            T(zh, "微软、谷歌、亚马逊、Meta、甲骨文现金流量表里“购置物业和设备”的支出，按季度，单位十亿美元（不含融资租赁）。各家财年不同，按财季截止月归入日历季度。粉色虚线是 Leopold 对全球 AI 年投资的路径（2024 年 1,500 亿、2026 年 5,000 亿、2028 年 2 万亿美元）除以 4。",
              "Cash paid for property and equipment by Microsoft, Alphabet, Amazon, Meta and Oracle, by quarter, in billions of dollars (finance leases excluded). Fiscal quarters are placed in the calendar quarter they mostly cover. Dashed pink: Leopold's path for total world AI investment ($150B in 2024, $500B in 2026, $2T in 2028), divided by four."))
    h += chart(T(zh, "季度资本开支（十亿美元）", "Quarterly capital spending ($ billions)"), "ai-capex",
               T(zh, f"{lq} 五家合计 ${cx['total'][-1]:.0f}B，年化约 ${cx['total'][-1] * 4:,.0f}B，已经高于 Leopold 给 2026 年全球 AI 投资的 5,000 亿美元。这还只是五家公司的全部资本开支，其中一部分不是 AI。",
                 f"In {lq} the five spent ${cx['total'][-1]:.0f}B, about ${cx['total'][-1] * 4:,.0f}B a year, already above the $500B Leopold put on all world AI investment for 2026. This is the five companies' total capex, not all of it AI."),
               lg([("c1", T(zh, "五家合计", "Five combined"))] + [(f"c{c}", co["n"] if zh else co["en"]) for c, co in zip([2, 3, 4, 6, 5], cx["cos"])] + [("c4", "Leopold")]))

    # top sites
    h += h2(T(zh, "最大的 AI 数据中心", "The largest AI data centres"),
            T(zh, f"Epoch AI 跟踪的 {E['n_sites']} 个前沿站点中当前用电容量最大的 15 个。“规划”是 Epoch 根据公开信息估算的满建规模与时间。", f"The 15 biggest of the {E['n_sites']} frontier sites Epoch AI tracks, by power running now. “Planned” is Epoch's estimate of full build-out and when."))
    h += ('<div class="ut ai-tb"><table><thead><tr><th style="text-align:left">' + T(zh, "数据中心", "Site") + '</th><th style="text-align:left">' + T(zh, "所有者", "Owner")
          + "</th><th>" + T(zh, "当前功率", "Power now") + "</th><th>" + T(zh, "H100 当量", "H100e") + "</th><th>" + T(zh, "总投资", "Capital cost")
          + "</th><th>" + T(zh, "规划功率", "Planned") + "</th></tr></thead><tbody>")
    for s in E["sites"][:15]:
        h += (f'<tr><td class="nm">{esc(s["name"])}<small>{esc(s["country"])} · {esc(s["chips"].replace(",", ", "))}</small></td><td class="tx">{esc(s["owner"] or "—")}</td>'
              f'<td>{s["now_mw"]:,.0f} MW</td><td>{s["now_h100e"] / 1e3:,.0f}k</td><td>${s["now_cost"]:.0f}B</td>'
              f'<td>{s["plan_mw"]:,} MW<small style="display:block;color:#64748b;font-size:11px">{s["plan_date"][:7]}</small></td></tr>')
    h += "</tbody></table></div>"

    # verdict
    h += h2(T(zh, "两年半后看 Leopold", "Leopold, two and a half years on"))
    V = [("ok", T(zh, "电力是瓶颈", "Power is the bottleneck"), T(zh, "应验", "Held"),
          T(zh, "美国 PJM 电网容量电价三年涨了 11 倍，连续三次触及上限；燃气轮机排单到数年之后。详见电力页。", "PJM capacity prices rose elevenfold in three years and hit the cap three times running; gas turbines are booked years out. See the power page.")),
         ("ok", T(zh, "单体规模", "Single-site scale"), T(zh, "2026 年达标", "On track for 2026"),
          T(zh, "2026 年的 1 GW、百万张 H100 级集群已经出现，而且不止一个；但 2028 年 10 GW 单体在 Epoch 的清单里还看不到。", "The 1 GW, million-H100 cluster he expected for 2026 exists, more than once; a 10 GW single site for 2028 is not yet in Epoch's pipeline.")),
         ("ok", T(zh, "投资规模", "Investment"), T(zh, "超出预期", "Ahead"),
          T(zh, "仅五家云厂商的资本开支年化就超过他给全球 AI 投资的 2026 年数字。", "The five largest cloud spenders alone are running above his 2026 figure for all world AI investment.")),
         ("mid", T(zh, "芯片不是主要约束", "Chips are not the main constraint"), T(zh, "部分应验", "Partly"),
          T(zh, "台积电先进封装和 HBM 扩产跟上了，但 HBM 和普通 DRAM 一起涨价，见存储页；光模块的激光芯片也一度紧缺。", "TSMC packaging and HBM scaled, but HBM pulled ordinary DRAM prices up with it (see the memory page), and optical laser chips ran short.")),
         ("mid", T(zh, "AI 收入", "AI revenue"), T(zh, "最弱的一环", "Weakest call"),
          T(zh, "第三方回顾认为收入翻倍的速度慢于他假设的半年一倍。", "Retrospectives find revenue doubling more slowly than the six months he assumed.")),
         ("no", T(zh, "政治与国家项目", "Politics and a national project"), T(zh, "未应验", "Missed"),
          T(zh, "没有出现国家主导的“曼哈顿计划”，对华出口管制反而有所放松，中东也拿到了大批芯片。", "No state-led Manhattan Project; export controls on China loosened rather than tightened, and the Gulf got large chip allocations."))]
    h += '<div class="ai-verdict">' + "".join(f'<div><b>{t}<em class="{c}">{tag}</em></b>{d}</div>' for c, t, tag, d in V) + "</div>"
    h += '<p class="tcap">' + T(zh, "判断综合了下列两篇第三方回顾和本页数据，是本站观点。", "Our judgement, drawing on the two retrospectives below and the data on this page.") + "</p>"

    h += h2(T(zh, "数据来源", "Sources"))
    h += src_list([("Leopold Aschenbrenner, Situational Awareness (2024-06)", F["leopold"]["url"]),
                   ("Epoch AI, Frontier Data Centers Hub (CC BY 4.0)" + stale(zh, E), E["url"]),
                   ("SEC EDGAR company facts (capital expenditures)", "https://www.sec.gov/edgar/sec-api-documentation"),
                   ("Situational Awareness: a one-year retrospective (LessWrong, 2025-06)", "https://www.lesswrong.com/posts/EGGruXRxGQx6RQt8x/situational-awareness-a-one-year-retrospective"),
                   ("Aschenbrenner's Receipts (2026-05)", "https://philippdubach.com/posts/aschenbrenners-receipts/")])
    h += '<p class="tdisc">' + T(zh, "数据中心数据由 Epoch AI 依据卫星图像、许可文件和公开报道整理并按 CC BY 4.0 授权发布，功率是含冷却等在内的总设施容量，未来值为其估算。仅供研究参考，不构成投资建议。",
                                  "Data-centre figures are compiled by Epoch AI from satellite imagery, permits and public reports and published under CC BY 4.0; power is total facility capacity including cooling, and future values are its estimates. For research only, not investment advice.") + "</p>"
    data = {"lg": {"d": ds, "leo": leo, "act": act, "proj": proj, "n": names}, "cx": {**cx, "cos": [{"n": c["n"] if zh else c["en"], "v": c["v"]} for c in cx["cos"]]}}
    return finish(h, lang, path, title, lede, data)


# ------------------------------------------------------------------ prices helper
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


# ------------------------------------------------------------------ /industry/power/
def power_page(lang, D, F):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/power/"
    W = F["power"]
    title = T(zh, "电力", "Power")
    lede = T(zh, "Leopold 认为 AI 最终卡在电上。美国数据中心用电、电网容量电价、电价和燃气轮机订单，看看这条判断走到了哪一步。",
             "Leopold argued AI would end up limited by power. US data-centre demand, grid capacity prices, electricity prices and gas-turbine orders show how far that has come true.")
    meta = T(zh, f"<b>数据截至 {D['updated']}</b> · LBNL · IEA · EIA · PJM · FRED · Epoch AI · 每周一至五自动更新",
             f"<b>Data to {D['updated']}</b> · LBNL · IEA · EIA · PJM · FRED · Epoch AI · refreshed every weekday")
    h = shell(lang, title, lede, path) + header(zh, p, title, lede, meta) + chain(zh, p, "power")
    pj, lb, ie, gv = W["pjm"], W["lbnl"], W["iea"], W["gev"]
    h += kpis([
        (T(zh, "PJM 容量电价", "PJM capacity price"), f"${pj['rows'][-1][1]:.0f}", T(zh, f"{pj['rows'][-1][0]} · {pj['rows'][0][0]} 为 ${pj['rows'][0][1]:.0f}（美元/兆瓦·天）", f"{pj['rows'][-1][0]} · ${pj['rows'][0][1]:.0f} in {pj['rows'][0][0]} ($/MW-day)"), "g"),
        (T(zh, "美国数据中心用电占比", "US data centres' share of power"), f"{lb['points'][-1][2]}%", T(zh, f"2023 年 · 2028 年预计 {lb['pct2028_lo']}–{lb['pct2028_hi']}%（LBNL）", f"2023 · {lb['pct2028_lo']}–{lb['pct2028_hi']}% by 2028 (LBNL)"), ""),
        (T(zh, "全球数据中心用电", "World data-centre use"), f"{ie['y2025']} TWh", T(zh, f"2025 年 +{ie['growth2025']}% · 2030 年约 {ie['y2030']} TWh（IEA）", f"2025, +{ie['growth2025']}% · ~{ie['y2030']} TWh by 2030 (IEA)"), ""),
        (T(zh, "GE Vernova 燃机积压+预留", "GE Vernova gas backlog + slots"), f"{gv['gw_q3']} GW", T(zh, f"2026 年三季度末 · 年底目标 {gv['gw_target_2026']} GW 以上", f"end Q3 2026 · aiming for {gv['gw_target_2026']}+ GW by year end"), ""),
    ])
    h += leo_quote(zh, F)

    eg = W["eia_gen"]["rows"]
    g26 = next(v for y, v, _ in eg if y == "2026")
    h += h2(T(zh, "100 GW 有多大", "How big 100 GW is"),
            T(zh, f"一座 1 GW 的数据中心满负荷运行一年用电 8.76 TWh。EIA 预计美国 2026 年发电量 {g26:,} TWh，平均负荷约 {g26 / 8.76:,.0f} GW。",
              f"A 1 GW data centre running flat out for a year uses 8.76 TWh. The EIA expects US generation of {g26:,} TWh in 2026, an average load of about {g26 / 8.76:,.0f} GW."))
    h += ('<div class="ut ai-tb"><table><thead><tr><th style="text-align:left">' + T(zh, "Leopold 的集群", "Leopold's cluster") + "</th><th>" + T(zh, "全年用电", "Energy a year")
          + "</th><th>" + T(zh, "占美国 2026 年发电量", "Share of US 2026 generation") + "</th></tr></thead><tbody>")
    for r in F["leopold"]["clusters"][2:]:
        twh = r["mw"] * 8.76 / 1000
        h += f'<tr><td class="nm">{r["year"]} · {r["power_t"]}</td><td>{twh:,.0f} TWh</td><td>{twh / g26 * 100:.1f}%</td></tr>'
    h += "</tbody></table></div>"

    E, today = D["epoch"], datetime.date.today().isoformat()
    ds = [d for d, _ in E["total"]]
    tv = [v / 1000 for _, v in E["total"]]
    act = [round(v, 2) if d <= today else None for d, v in zip(ds, tv)]
    li = max(i for i, v in enumerate(act) if v is not None)
    proj = [round(v, 2) if i >= li else None for i, v in enumerate(tv)]
    # Leopold's invest table: share of US electricity -> average GW (2024 1.5%, 2026 5%, 2028 20%)
    pts = [(2024.5, 0.015 * g26 / 8.76), (2026.5, 0.05 * g26 / 8.76), (2028.5, 0.20 * g26 / 8.76)]
    leo = [round(v, 1) if yfrac(d) >= 2024.4 else None for d, v in zip(ds, interp_log(pts, [yfrac(d) for d in ds]))]
    h += chart(T(zh, "Epoch 跟踪的 AI 数据中心总功率（GW）", "Total power of AI data centres Epoch tracks (GW)"), "pw-gw",
               T(zh, f"{E['n_sites']} 个前沿站点合计已到约 {act[li]:.0f} GW。粉线是 Leopold 投资表里“占美国发电量 1.5% → 5% → 20%”换算成的平均功率（全球 AI，不只这些站点）。现实大致贴着他的 2026 年数字，但 Epoch 的在建清单显示增速在 2027 年后放缓。",
                 f"The {E['n_sites']} frontier sites add up to about {act[li]:.0f} GW. The pink line turns Leopold's '1.5% → 5% → 20% of US electricity' into average power (all AI worldwide, not just these sites). Reality is close to his 2026 figure, but Epoch's pipeline slows after 2027."),
               lg([("c1", T(zh, "已建成", "Built")), ("c1", T(zh, "Epoch 预估（虚线）", "Epoch estimate (dashed)")), ("c4", T(zh, "Leopold 路径", "Leopold path"))]))

    lbp = lb["points"]
    h += h2(T(zh, "美国数据中心用电", "US data-centre electricity"),
            T(zh, f"劳伦斯伯克利国家实验室（LBNL）为美国能源部做的报告：美国数据中心用电从 {lbp[0][0]} 年的 {lbp[0][1]} TWh 增加到 {lbp[1][0]} 年的 {lbp[1][1]} TWh，占全国 {lbp[1][2]}%；预计 2028 年达到 {lb['y2028_lo']}–{lb['y2028_hi']} TWh，占 {lb['pct2028_lo']}–{lb['pct2028_hi']}%。"
                  f"国际能源署（IEA）估计全球数据中心 2024 年用电 {ie['y2024']} TWh，2025 年增长 {ie['growth2025']}% 到 {ie['y2025']} TWh，2030 年约 {ie['y2030']} TWh，约占全球用电 {ie['share2030']}%。",
              f"Lawrence Berkeley National Laboratory's report for the DOE: US data centres used {lbp[0][1]} TWh in {lbp[0][0]} and {lbp[1][1]} TWh in {lbp[1][0]}, {lbp[1][2]}% of the total, and could reach {lb['y2028_lo']}–{lb['y2028_hi']} TWh ({lb['pct2028_lo']}–{lb['pct2028_hi']}%) by 2028. "
              f"The IEA puts world data-centre use at {ie['y2024']} TWh in 2024, up {ie['growth2025']}% to {ie['y2025']} TWh in 2025 and about {ie['y2030']} TWh by 2030, some {ie['share2030']}% of world demand."))

    yrs = [r[0] for r in pj["rows"]]
    h += h2(T(zh, "电网先感到压力：PJM 容量拍卖", "The grid feels it first: PJM's capacity auction"),
            T(zh, "PJM 覆盖美国东部 13 个州和华盛顿特区，包括全球数据中心最密集的北弗吉尼亚。容量拍卖决定发电厂为三年后“随时可用”获得多少钱，最终摊进居民电费。",
              "PJM runs the grid for 13 eastern states and Washington DC, including northern Virginia, the densest data-centre cluster on earth. Its capacity auction sets what plants are paid to be available three years out, and the cost lands on household bills."))
    h += chart(T(zh, "PJM 基本剩余拍卖出清价（美元/兆瓦·天，按交付年度）", "PJM base residual auction price ($/MW-day, by delivery year)"), "pw-pjm",
               T(zh, f"三年涨了 {pj['rows'][-1][1] / pj['rows'][0][1]:.0f} 倍，最近三次都顶在监管设定的价格上限（红色）。2027/28 年度采购量比可靠性要求少 {pj['short_2728_mw']:,.0f} MW，备用率 {pj['irm_2728']}%，目标 {pj['irm_target']}%；"
                     f"2028/29 年度又少 {pj['short_2829_mw']:,} MW，PJM 测算若无上限将出清在 ${pj['uncapped_2829']:.0f}，总成本约 {pj['cost_2829_bn'] * 10:.0f} 亿美元。PJM 明确把数据中心负荷列为需求预测上调的主因。",
                 f"Up {pj['rows'][-1][1] / pj['rows'][0][1]:.0f}× in three years, and the last three auctions all hit the regulated cap (red). The 2027/28 auction came up {pj['short_2728_mw']:,.0f} MW short of the reliability requirement, a {pj['irm_2728']}% reserve margin against a {pj['irm_target']}% target; "
                 f"2028/29 was {pj['short_2829_mw']:,} MW short, and PJM estimates it would have cleared at ${pj['uncapped_2829']:.0f} without the cap, for a bill of ${pj['cost_2829_bn']}B. PJM names data-centre load as the main driver of the higher forecast."))

    ep = D["elec_price"]
    er = W["eia_price"]["rows"]
    h += h2(T(zh, "电价", "Electricity prices"))
    h += chart(T(zh, "美国城市居民平均电价（美元/千瓦时，月度）", "US city average residential electricity price ($/kWh, monthly)"), "pw-price",
               T(zh, f"美国劳工统计局数据（FRED：{ep['series']}），最新 {ep['m'][-1][0]} 为 {ep['m'][-1][1] * 100:.1f} 美分。EIA 口径的全行业平均电价从 2020 年的 {er[0][1]} 美分涨到 2025 年的 {er[5][1]} 美分，居民电价从 {er[0][2]} 涨到 {er[5][2]} 美分；2026 年前 9 个月居民 {er[6][2]} 美分。" + stale(zh, ep),
                 f"BLS data (FRED {ep['series']}); {ep['m'][-1][0]}: {ep['m'][-1][1] * 100:.1f}¢. On EIA figures the all-sector average went from {er[0][1]}¢ in 2020 to {er[5][1]}¢ in 2025 and residential from {er[0][2]}¢ to {er[5][2]}¢; {er[6][2]}¢ in the first nine months of 2026." + stale(zh, ep)))

    h += h2(T(zh, "燃气轮机：Leopold 押注的答案", "Gas turbines: the answer Leopold bet on"),
            T(zh, f"Leopold 认为只有美国页岩气能在几年内撑起 100 GW：约 1,200 口新井，40 台钻机不到一年就能打完。现实中燃机成了新的瓶颈：GE Vernova 燃机订单积压加预留在 2026 年三季度从 {gv['gw_q2']} GW 增至 {gv['gw_q3']} GW，公司全部在手订单约 {gv['rpo_bn'] * 10:,.0f} 亿美元，交付排到数年之后。",
              f"Leopold reckoned only US shale gas could back 100 GW within a few years: about 1,200 new wells, drilled by 40 rigs in under a year. In practice the turbines became the new bottleneck: GE Vernova's gas backlog plus slot reservations rose from {gv['gw_q2']} GW to {gv['gw_q3']} GW in Q3 2026, against a total order book of ${gv['rpo_bn']}B, with deliveries years out."))

    if D.get("prices"):
        h += h2(T(zh, "电力股表现", "Power stocks"))
        h += chart(T(zh, f"电力与电气设备七家等权组合（{D['prices']['power']['dates'][0][:7]} = 100）", f"Seven power and equipment names, equal weight ({D['prices']['power']['dates'][0][:7]} = 100)"), "pw-px",
                   T(zh, "GE Vernova 做燃机和电网设备；Vistra、Constellation、Talen、NRG 拥有发电厂（Constellation 以核电为主）；Vertiv 和伊顿做数据中心供电与散热设备。", "GE Vernova makes turbines and grid gear; Vistra, Constellation, Talen and NRG own power plants (Constellation mostly nuclear); Vertiv and Eaton supply data-centre power and cooling equipment."),
                   seg("pw-px-s", [("lin", T(zh, "线性", "Linear")), ("log", T(zh, "对数", "Log"))], "lin")
                   + lg([("c1", T(zh, "等权组合", "Basket")), ("c5", T(zh, "公用事业 ETF", "XLU")), ("cpx", T(zh, "标普500", "S&P 500"))]))
        h += ret_table(zh, D["prices"]["power"])
    h += h2(T(zh, "数据来源", "Sources"))
    h += src_list([("DOE / LBNL, 2024 US Data Center Energy Usage Report", lb["url"]), ("IEA, Key Questions on Energy and AI", ie["url"]),
                   ("EIA, Short-Term Energy Outlook (2026-12-08)", W["eia_gen"]["url"]), ("EIA, Electric Power Monthly Table 5.3", W["eia_price"]["url"])]
                  + [(f"PJM {r[0]} BRA", r[4]) for r in pj["rows"]]
                  + [("GE Vernova Q3 2026 results", gv["url"]), ("FRED APU000072610", "https://fred.stlouisfed.org/series/APU000072610"), ("Epoch AI, Frontier Data Centers Hub (CC BY 4.0)", E["url"])])
    h += '<p class="tdisc">' + T(zh, "仅供研究参考，不构成投资建议。", "For research only, not investment advice.") + "</p>"
    data = {"pjm": {"y": yrs, "v": [r[1] for r in pj["rows"]], "cap": [bool(r[2]) for r in pj["rows"]]},
            "ep": {"m": [m for m, _ in ep["m"]], "v": [v for _, v in ep["m"]]}, "gw": {"d": ds, "act": act, "proj": proj, "leo": leo}}
    if D.get("prices"):
        data["pp"] = basket(D["prices"], "power", zh, "XLU")
    return finish(h, lang, path, title, lede, data)


def main():
    g.OUT = ROOT
    D = json.load(open(os.path.join(ROOT, "data", "industry_ai.json"), encoding="utf-8"))
    F = json.load(open(os.path.join(ROOT, "content", "industry_ai.json"), encoding="utf-8"))
    out = []
    for lang in ("en", "zh"):
        out += [ai_page(lang, D, F), optical_page(lang, D, F), power_page(lang, D, F)]
    print("wrote", *out)


if __name__ == "__main__":
    main()
