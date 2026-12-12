"""Industry research section: /industry/ hub and /industry/memory/ (+ /zh/).

    python scripts/gen_industry.py

Prices come from content/memory_prices.json, kept by hand: add a month after
DRAMeXchange's month-end contract release and re-run. Photos and their credits
are in assets/industry/.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_industry"]
import gen_home as gh  # noqa: E402
import tools_ui as ui  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc


def T(zh, a, b):
    return a if zh else b


CSS = """
.mm-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:6px 0 10px}
.mm-card{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.mm-card figure{margin:0;background:#fff;aspect-ratio:16/10;overflow:hidden}
.mm-card figure img{width:100%;height:100%;object-fit:cover;display:block;max-width:none}
.mm-card .bd{padding:16px 18px 18px;display:flex;flex-direction:column;gap:9px;flex:1}
.mm-card h3{margin:0;font-size:18px;color:#f1f5f9}
.mm-card h3 small{font-size:12px;color:#64748b;font-weight:500;margin-left:8px}
.mm-card p{margin:0;font-size:13.5px;line-height:1.75;color:#94a3b8}
.mm-card dl{margin:4px 0 0;display:grid;grid-template-columns:auto 1fr;gap:6px 12px;font-size:12.5px}
.mm-card dt{color:#64748b;white-space:nowrap}
.mm-card dd{margin:0;color:#cbd5e1;line-height:1.6}
.mm-card .px{margin-top:auto;padding-top:10px;border-top:1px solid #161d2a;font-size:12.5px;color:#94a3b8}
.mm-card .px b{font-family:'Space Mono',monospace;color:#00dc82;font-size:15px}
.mm-note{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:16px 18px;margin:6px 0 16px;font-size:13.5px;line-height:1.8;color:#94a3b8}
.mm-note b{color:#e2e8f0}
.mm-src{font-size:12px;line-height:1.9;color:#64748b;margin:8px 2px 0;padding-left:18px}
.mm-src a{color:#94a3b8}.mm-src a:hover{color:#00dc82}
.mm-tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:6px;border:1px solid #334155;color:#94a3b8;font-family:inherit}
.mm-tag.f{border-color:#f0a050;color:#f0a050}.mm-tag.a{border-color:#a78bfa;color:#a78bfa}
.ind-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:8px 0 40px}
.ind-card{display:block;background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;transition:border-color .2s}
.ind-card:hover{border-color:#00dc82}
.ind-grid{align-items:start}.ind-card img{width:100%;height:200px;object-fit:cover;display:block;background:#fff}
.ind-card div{padding:14px 16px 16px}
.ind-card b{display:block;color:#f1f5f9;font-size:17px;margin-bottom:6px}
.ind-card span{display:block;color:#94a3b8;font-size:13px;line-height:1.7}
.ind-card.soon{opacity:.55;pointer-events:none;border-style:dashed}
.ind-card.soon div{padding:22px 16px}
#mm-nand .s3,#mm-idx .s3,#mm-daily .s3{stroke-dasharray:none;stroke-width:2.2}#mm-nand .s4{stroke-width:1.9}
@media(max-width:860px){.mm-cards,.ind-grid{grid-template-columns:1fr}}
"""

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,D=window.MD,m=D.months;
function lab(i){var s=m[i];return Z?s.slice(2,4)+'年'+(+s.slice(5))+'月':s.slice(2)}
function tl(i){var s=m[i];return Z?s.slice(0,4)+'年'+(+s.slice(5))+'月':s}
function nn(a){return a.map(function(v){return v===null?NaN:v})}
function money(v){return '$'+(v>=10?v.toFixed(0):v>=1?v.toFixed(1):v.toFixed(2))}
function tabs(id,fn){var el=$(id);if(!el)return;el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});fn(b.dataset.v)})}
var st={d:'log',n:'lin'},R=[];
function dram(){var c=nn(D.dram_contract),s=nn(D.dram_spot);ZT.line($('mm-dram'),{n:m.length,h:260,log:st.d==='log',zero:false,xfmt:lab,yfmt:money,
 series:[{ys:s,cls:'s2'},{ys:c,cls:'s1'}],
 tip:function(i){return tl(i)+'<br><i class="c1"></i>'+(Z?'合约价 ':'Contract ')+'<b>$'+c[i].toFixed(2)+'</b>'+(isFinite(s[i])?'<br><i class="c2"></i>'+(Z?'现货价 ':'Spot ')+'<b>$'+s[i].toFixed(2)+'</b>':'')}})}
function nand(){var c=nn(D.nand_contract),s=nn(D.nand_spot||[]);ZT.line($('mm-nand'),{n:m.length,h:260,log:st.n==='log',zero:false,xfmt:lab,yfmt:money,
 series:[{ys:s,cls:'s4'},{ys:c,cls:'s3'}],
 tip:function(i){return tl(i)+'<br><i class="c3"></i>'+(Z?'合约价 128Gb MLC ':'Contract 128Gb MLC ')+(isFinite(c[i])?'<b>$'+c[i].toFixed(2)+'</b>'+(D.nand_derived.indexOf(m[i])>=0?(Z?'（由涨幅推算）':' (worked back)'):''):(Z?'未找到':'not found'))
  +(isFinite(s[i])?'<br><i class="c4"></i>'+(Z?'现货价 512Gb TLC 晶圆 ':'Spot 512Gb TLC wafer ')+'<b>$'+s[i].toFixed(2)+'</b>':'')}})}
function idx(){var a=nn(D.dram_contract),b=nn(D.nand_contract),fa=a.filter(isFinite)[0],fb=b.filter(isFinite)[0],A=a.map(function(v){return v/fa*100}),B=b.map(function(v){return v/fb*100});
 ZT.line($('mm-idx'),{n:m.length,h:230,log:true,zero:false,xfmt:lab,yfmt:function(v){return (v/100).toFixed(0)+'×'},series:[{ys:A,cls:'s1'},{ys:B,cls:'s3'}],refs:[{y:100,t:''}],
 tip:function(i){return tl(i)+'<br><i class="c1"></i>DRAM <b>'+(A[i]/100).toFixed(1)+'×</b>'+(isFinite(B[i])?'<br><i class="c3"></i>NAND <b>'+(B[i]/100).toFixed(1)+'×</b>':'')}})}
if($('mm-dram')){R.push(dram);tabs('mm-dram-s',function(v){st.d=v;dram()})}
if($('mm-nand')){R.push(nand);tabs('mm-nand-s',function(v){st.n=v;nand()})}
if($('mm-idx'))R.push(idx);
if($('mm-daily')&&D.daily){var Y=D.daily,dd=Y[0],nm=['DDR4 8Gb','DDR5 16Gb','DDR4 16Gb'],cl=['s1','s2','s3'];R.push(function(){
 ZT.line($('mm-daily'),{n:dd.length,h:230,zero:false,xfmt:function(i){return dd[i].slice(5)},yfmt:money,
  series:[1,2,3].map(function(k,j){return {ys:nn(Y[k]),cls:cl[j]}}),
  tip:function(i){return dd[i]+[1,2,3].map(function(k,j){var v=Y[k][i];return v===null?'':'<br><i class="c'+(j+1)+'"></i>'+nm[j]+' <b>$'+v.toFixed(2)+'</b>'}).join('')}})})}
function draw(){R.forEach(function(f){f()})}draw();
var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;draw()}});
})();
"""


def seg(id_, opts, on):
    return (f'<div class="seg" id="{id_}" style="display:inline-flex;margin:0 8px 10px 0">' +
            "".join(f'<button type="button" data-v="{v}" class="{"on" if v == on else ""}">{t}</button>' for v, t in opts) + "</div>")


def chart(title, id_, cap="", extra=""):
    c = f'<p class="tcap">{cap}</p>' if cap else ""
    return f'<div class="uch"><h4>{title}</h4>{c}{extra}<div class="ct" id="{id_}"></div></div>'


def lg(items):
    return '<div class="lg">' + "".join(f'<span><i class="{c}"></i>{t}</span>' for c, t in items) + "</div>"


def h2(t, sub=""):
    s = f'<p class="tcap" style="margin:0 2px 10px">{sub}</p>' if sub else ""
    return f'<h2 style="font-size:21px;color:#f1f5f9;margin:38px 2px 6px">{t}</h2>{s}'


def kpis(items):
    return '<div class="ukp">' + "".join(f'<div><small>{a}</small><b class="{c}">{b}</b><em>{e}</em></div>' for a, b, e, c in items) + "</div>"


def mom(a, i):
    if i == 0 or a[i] is None or a[i - 1] is None:
        return None
    return (a[i] / a[i - 1] - 1) * 100


def pc(v):
    if v is None:
        return '<td class="mut">—</td>'
    c = "up" if v > 0 else "dn" if v < 0 else ""
    return f'<td class="{c}">{"+" if v > 0 else ""}{v:.1f}%</td>'


def first(a):
    return next(i for i, v in enumerate(a) if v is not None)


def money2(v):
    return "—" if v is None else f"${v:.2f}"


def nand_story(zh, ms, nc):
    """Latest NAND move in words, worked out from the data so it never goes stale."""
    last = len(ms) - 1
    m = mom(nc, last)
    if m is None:
        return ""
    prev = [i for i in range(1, last) if (mom(nc, i) or 0) < 0]
    if m < 0 and (mom(nc, last - 1) or 0) >= 0:
        gap = last - (prev[-1] if prev else 0)
        s = T(zh, f"{ym(ms[last], zh)}环比下跌 {abs(m):.1f}%，为 {gap} 个月来首次下跌。", f"It fell {abs(m):.1f}% in {ms[last]}, the first fall in {gap} months.")
    else:
        run = 0
        while last - run >= 1 and mom(nc, last - run) is not None and (mom(nc, last - run) > 0) == (m > 0) and mom(nc, last - run) != 0:
            run += 1
        s = T(zh, f"{ym(ms[last], zh)}环比 {m:+.1f}%", f"{m:+.1f}% month on month in {ms[last]}")
        if run >= 2:
            s += T(zh, f"，已连续 {run} 个月{'上涨' if m > 0 else '下跌'}", f", {run} {'rises' if m > 0 else 'falls'} in a row")
        s += T(zh, "。", ".")
    pk = max((i for i in range(len(nc)) if nc[i] is not None), key=lambda i: nc[i])
    if pk < last:
        s += T(zh, f"高点是 {ym(ms[pk], zh)}的 ${nc[pk]:.2f}。", f" The high was ${nc[pk]:.2f} in {ms[pk]}.")
    if ms[last] < "2027-03":
        s += T(zh, "TrendForce 预计 2027 年一季度 NAND 合约价持平到下跌 5%。", " TrendForce expects NAND contract prices flat to 5% lower in Q1 2027.")
    gaps = [ms[i] for i in range(len(nc)) if nc[i] is None]
    if gaps:
        s += T(zh, "、".join(ym(g, zh) for g in gaps) + "数值未找到。", " Not found: " + ", ".join(gaps) + ".")
    return s


def ym(s, zh):
    return f"{s[:4]}年{int(s[5:])}月" if zh else s


def shell(lang, title, desc, path):
    h = gh.shell(lang, f"{title} | ZX Capital", desc[:155], path, "industry")
    return h.replace("</head>", f"<style>{ui.CSS}{CSS}</style></head>") + '<div class="hx zt">'


def crumbs(zh, p, items):
    out = [f'<a href="{p}/">{T(zh, "首页", "Home")}</a>']
    for href, name in items:
        out.append(f'<a href="{p}{href}">{esc(name)}</a>' if href else f'<span style="color:var(--t)">{esc(name)}</span>')
    return '<div class="bc" style="margin:0">' + " <span>/</span> ".join(out) + "</div>"


def credit_line(zh, C):
    parts = []
    for k, label in (("dram", "DRAM"), ("ssd", "NAND"), ("hbm", "HBM")):
        c = C[k]
        parts.append(f'{label}: <a href="{c["page"]}" target="_blank" rel="noopener">{esc(c["artist"])}</a>, {esc(c["license"])}')
    return '<p class="tcap" style="margin-top:6px">' + T(zh, "图片来自 Wikimedia Commons · ", "Photos via Wikimedia Commons · ") + " · ".join(parts) + "</p>"


def memory_page(lang, M, C, H):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/memory/"
    ms = M["months"]
    dc, ds, nc = M["dram_contract"], M["dram_spot"], M["nand_contract"]
    last = len(ms) - 1
    title = T(zh, "存储芯片", "Memory chips")
    lede = T(zh, "DRAM、NAND 闪存和 HBM 三类存储芯片是什么、用在哪里、谁在生产，以及近两年逐月合约价与现货价。",
             "What DRAM, NAND flash and HBM are, where they go and who makes them, with two years of monthly contract and spot prices.")
    meta = T(zh, f"<b>合约价截至 {ym(ms[last], zh)}</b> · 现货价截至 {M['spot_now']['date']} · TrendForce / DRAMeXchange（经韩国媒体转引）· 合约价每月更新，现货价每个交易日更新",
             f"<b>Contract prices to {ms[last]}</b> · spot to {M['spot_now']['date']} · TrendForce / DRAMeXchange, as reported by the Korean press · contract prices monthly, spot every trading day")
    d0, n0 = first(dc), first(nc)
    d_mult, n_mult = dc[last] / dc[d0], nc[last] / nc[n0]
    pk = max((i for i in range(len(ds)) if ds[i] is not None), key=lambda i: ds[i])
    spot_s = (T(zh, f"现货价在 {ym(ms[pk], zh)}见顶（${ds[pk]:.2f}），之后回落。", f"Spot peaked at ${ds[pk]:.2f} in {ms[pk]} and has eased since.")
              if pk < last else T(zh, "现货价仍在高位。", "Spot is still at its high."))
    auto = set(M.get("auto", []))
    d_m, n_m = mom(dc, last), mom(nc, last)
    spot8 = next(r for r in M["spot_now"]["rows"] if r[0].startswith("DDR4 8Gb (1Gx8) 3200"))

    h = shell(lang, title, lede, path)
    h += (f'<header class="hub-h">{crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, title)])}'
          f'<h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')
    h += kpis([
        (T(zh, "DDR4 8Gb 合约价", "DDR4 8Gb contract"), f"${dc[last]:.2f}",
         T(zh, f"环比 {d_m:+.1f}% · 两年 {d_mult:.1f} 倍", f"{d_m:+.1f}% m/m · {d_mult:.1f}× in two years"), ""),
        (T(zh, "NAND 128Gb MLC 合约价", "NAND 128Gb MLC contract"), f"${nc[last]:.2f}",
         T(zh, f"环比 {n_m:+.1f}% · 两年 {n_mult:.1f} 倍", f"{n_m:+.1f}% m/m · {n_mult:.1f}× in two years"), ""),
        (T(zh, "DDR4 8Gb 现货价", "DDR4 8Gb spot"), f"${spot8[1]:.2f}",
         T(zh, f"{M['spot_now']['date']} · 比月合约价高 {spot8[1] / dc[last] * 100 - 100:.0f}%", f"{M['spot_now']['date']} · {spot8[1] / dc[last] * 100 - 100:.0f}% above contract"), ""),
        (T(zh, "HBM4 2026 年价格", "HBM4, 2026"), "≈$16/GB",
         T(zh, "年度长约 · 无公开月价", "annual contracts · no public monthly price"), ""),
    ])

    # ---- the three products
    h += h2(T(zh, "三类主要产品", "The three main products"),
            T(zh, "按位计算，DRAM 和 NAND 占存储芯片市场的绝大部分；HBM 是把 DRAM 芯片垂直堆叠后的高端形态，专供 AI 加速卡。",
              "DRAM and NAND make up nearly all memory sold by the bit. HBM is DRAM stacked vertically, built for AI accelerators."))
    cards = [
        ("dram", "DRAM", T(zh, "动态随机存储器", "dynamic RAM"),
         T(zh, "电脑和手机的“工作台”：CPU 正在处理的数据放在这里，读写极快，但断电即失，需要不停刷新。",
           "The working memory of computers and phones: fast to read and write, but it forgets everything when the power goes and must be refreshed constantly."),
         [(T(zh, "主要规格", "Types"), "DDR4 · DDR5 · LPDDR5X · GDDR7"),
          (T(zh, "用途", "Used in"), T(zh, "服务器、PC、手机、显卡", "servers, PCs, phones, graphics cards")),
          (T(zh, "主要厂商", "Makers"), T(zh, "三星、SK 海力士、美光、长鑫存储", "Samsung, SK hynix, Micron, CXMT"))],
         T(zh, f"DDR4 8Gb 合约价 <b>${dc[last]:.2f}</b>（{ym(ms[last], zh)}）", f"DDR4 8Gb contract <b>${dc[last]:.2f}</b> ({ms[last]})")),
        ("ssd", "NAND Flash", T(zh, "闪存", "flash"),
         T(zh, "断电后数据不丢的“仓库”：固态硬盘、手机存储、U 盘和存储卡都用它。容量大、单位成本低，但比 DRAM 慢得多。",
           "Storage that keeps data with the power off: SSDs, phone storage, USB drives and memory cards. Dense and cheap per bit, but far slower than DRAM."),
         [(T(zh, "主要规格", "Types"), T(zh, "SLC · MLC · TLC · QLC，3D 堆叠 200–300 层以上", "SLC · MLC · TLC · QLC, 3D stacks of 200–300+ layers")),
          (T(zh, "用途", "Used in"), T(zh, "数据中心 SSD、PC、手机、存储卡", "data-centre SSDs, PCs, phones, memory cards")),
          (T(zh, "主要厂商", "Makers"), T(zh, "三星、SK 海力士（含 Solidigm）、铠侠、闪迪、美光、长江存储", "Samsung, SK hynix (incl. Solidigm), Kioxia, SanDisk, Micron, YMTC"))],
         T(zh, f"128Gb MLC 合约价 <b>${nc[last]:.2f}</b>（{ym(ms[last], zh)}）", f"128Gb MLC contract <b>${nc[last]:.2f}</b> ({ms[last]})")),
        ("hbm", "HBM", T(zh, "高带宽存储器", "high-bandwidth memory"),
         T(zh, "把 8–16 片 DRAM 用硅通孔叠在一起，紧贴 GPU 封装，带宽是普通内存的十几倍。英伟达、AMD 的 AI 加速卡离不开它。图中 GPU 四周的四个方块就是 HBM。",
           "Eight to sixteen DRAM dies stacked with through-silicon vias and packaged right next to the GPU, for many times the bandwidth of ordinary memory. AI accelerators from Nvidia and AMD depend on it. The four squares around the GPU in the photo are HBM stacks."),
         [(T(zh, "主要规格", "Types"), "HBM3 · HBM3E · HBM4（8/12/16-Hi）"),
          (T(zh, "用途", "Used in"), T(zh, "AI 训练和推理加速卡", "AI training and inference accelerators")),
          (T(zh, "主要厂商", "Makers"), T(zh, "SK 海力士、三星、美光", "SK hynix, Samsung, Micron"))],
         T(zh, "HBM4 2026 年约 <b>$16/GB</b>，按年签约", "HBM4 about <b>$16/GB</b> in 2026, priced yearly")),
    ]
    h += '<div class="mm-cards">'
    for img, name, sub, desc, dl, px in cards:
        h += (f'<article class="mm-card"><figure><img src="/assets/industry/{img}.jpg" alt="{esc(name)}" width="720" height="450" loading="lazy"></figure>'
              f'<div class="bd"><h3>{name}<small>{sub}</small></h3><p>{desc}</p><dl>'
              + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in dl) + f'</dl><div class="px">{px}</div></div></article>')
    h += "</div>" + credit_line(zh, C)

    # ---- DRAM
    h += h2(T(zh, "DRAM 逐月价格", "DRAM, month by month"),
            T(zh, "PC 用 DDR4 8Gb（1Gx8）颗粒，美元/颗。合约价是原厂与大客户每月议定的平均成交价，现货价是贸易商之间的即时报价，通常领先合约价。",
              "PC DDR4 8Gb (1Gx8) chips, dollars per chip. The contract price is the monthly average agreed between makers and large buyers; spot is what traders pay each other on the day and usually moves first."))
    h += chart(T(zh, "DDR4 8Gb 合约价与现货价", "DDR4 8Gb contract and spot"), "mm-dram",
               T(zh, f"两年里合约价从 ${dc[d0]:.2f} 涨到 ${dc[last]:.2f}，约 {d_mult:.0f} 倍。2025 年中原厂陆续停产 DDR4、产能转向 HBM 和 DDR5，现货价先涨，合约价随后追上。" + spot_s,
                 f"The contract price went from ${dc[d0]:.2f} to ${dc[last]:.2f} in two years, about {d_mult:.0f}×. Makers began ending DDR4 in mid-2025 and moved capacity to HBM and DDR5; spot jumped first and contracts followed. " + spot_s),
               seg("mm-dram-s", [("log", T(zh, "对数坐标", "Log scale")), ("lin", T(zh, "线性坐标", "Linear"))], "log")
               + lg([("c1", T(zh, "合约价", "Contract")), ("c2", T(zh, "现货价（月末附近）", "Spot (near month end)"))]))

    # ---- NAND
    h += h2(T(zh, "NAND 闪存逐月价格", "NAND flash, month by month"),
            T(zh, "合约价是存储卡和 U 盘用的通用型 128Gb（16Gx8）MLC 颗粒（美元/颗），这是 DRAMeXchange 唯一按月公开的 NAND 合约价。NAND 没有同一品项的现货价，现货价用 SSD 主力的 512Gb TLC 晶圆，两者是不同产品，看走势比看价差更有意义。",
              "The contract price is the general-purpose 128Gb (16Gx8) MLC chip for memory cards and USB drives (dollars per chip), the one NAND contract price DRAMeXchange publishes monthly. There is no spot price for that same part, so spot is the 512Gb TLC wafer used in SSDs. They are different products: compare the paths, not the levels."))
    nsp = M.get("nand_spot") or []
    sp_s = ""
    if any(v is not None for v in nsp):
        spk = max((i for i in range(len(nsp)) if nsp[i] is not None), key=lambda i: nsp[i])
        sl = max(i for i in range(len(nsp)) if nsp[i] is not None)
        sp_s = T(zh, f"现货价用 SSD 主力的 512Gb TLC 晶圆（美元/片当量），{ym(ms[spk], zh)}见顶 ${nsp[spk]:.2f}，{ym(ms[sl], zh)}为 ${nsp[sl]:.2f}；现货先于合约价见顶回落。",
                 f" Spot is the 512Gb TLC wafer that goes into SSDs ($ per 512Gb unit): it peaked at ${nsp[spk]:.2f} in {ms[spk]} and was ${nsp[sl]:.2f} in {ms[sl]}, turning down before the contract price.")
    h += chart(T(zh, "NAND 合约价与现货价", "NAND contract and spot"), "mm-nand",
               nand_story(zh, ms, nc) + sp_s,
               seg("mm-nand-s", [("lin", T(zh, "线性坐标", "Linear")), ("log", T(zh, "对数坐标", "Log scale"))], "lin")
               + lg([("c3", T(zh, "合约价（128Gb MLC 颗粒）", "Contract (128Gb MLC chip)")), ("c4", T(zh, "现货价（512Gb TLC 晶圆，每周报价取月末）", "Spot (512Gb TLC wafer, last weekly print of the month)"))]))
    h += chart(T(zh, f"两年涨幅对比（{ym(ms[0], zh)} = 1 倍，对数坐标）", f"Two-year rise compared ({ms[0]} = 1×, log scale)"), "mm-idx", "",
               lg([("c1", "DRAM DDR4 8Gb"), ("c3", "NAND 128Gb MLC")]))

    # ---- table
    h += h2(T(zh, "逐月数据", "Monthly data"))
    h += ('<div class="ut" style="max-height:460px"><table><thead><tr><th>' + T(zh, "月份", "Month") + "</th><th>" + T(zh, "DDR4 8Gb 合约", "DDR4 8Gb contract")
          + "</th><th>" + T(zh, "环比", "m/m") + "</th><th>" + T(zh, "DDR4 8Gb 现货", "DDR4 8Gb spot") + "</th><th>" + T(zh, "NAND 128Gb 合约", "NAND 128Gb contract")
          + "</th><th>" + T(zh, "环比", "m/m") + "</th><th>" + T(zh, "NAND 512Gb 晶圆现货", "NAND 512Gb wafer spot") + "</th></tr></thead><tbody>")
    for i in range(last, -1, -1):
        nv = nc[i]
        nd = "—" if nv is None else f"${nv:.2f}" + ("*" if ms[i] in M["nand_derived"] else "") + ("†" if f"{ms[i]}:nand_contract" in auto else "")
        dd = money2(dc[i]) + ("†" if f"{ms[i]}:dram_contract" in auto else "")
        h += (f"<tr><td>{ym(ms[i], zh)}</td><td>{dd}</td>{pc(mom(dc, i))}<td>{'—' if ds[i] is None else f'${ds[i]:.2f}'}</td>"
              f"<td{' class=\"mut\"' if nv is None else ''}>{nd}</td>{pc(mom(nc, i))}<td>{money2(nsp[i] if i < len(nsp) else None)}</td></tr>")
    h += "</tbody></table></div>"
    note = T(zh, "* 由当月公布的环比涨幅倒推。现货价为当月最后一个交易日附近的报价", "* Worked back from the reported month-on-month change. Spot is the last print of the month")
    if "2026-11" in ms:
        note += T(zh, "，2026 年 11 月为 17 日报价", "; November 2026 is the 17 November reading")
    note += T(zh, "。NAND 晶圆现货取 TrendForce 每周报价中当月最后一期", ". NAND wafer spot is the last weekly TrendForce print of each month")
    if "2026-04" in ms:
        note += T(zh, "，2026 年 4 月为 13 日报价", "; April 2026 is the 13 April reading")
    note += T(zh, "。", ".")
    if auto:
        note += T(zh, " † 由 TrendForce 公开价格页自动补入（比韩国媒体转引晚约一个月）。", " † Filled in automatically from TrendForce's public price page, which runs about a month behind the press.")
    h += '<p class="tcap">' + note + "</p>"

    # ---- spot snapshot
    S = M["spot_now"]
    h += h2(T(zh, "最新现货报价", "Latest spot quotes"),
            T(zh, f"DRAMeXchange 盘后均价，DRAM 截至 {S['date']}，NAND 晶圆截至 {S['wafer_date']}，每个交易日自动更新。eTT 是未经原厂完整测试的颗粒，价格低得多。",
              f"DRAMeXchange session averages: DRAM to {S['date']}, NAND wafers to {S['wafer_date']}, refreshed every trading day. eTT parts are not fully tested by the maker and sell far cheaper."))
    h += ('<div class="ut"><table><thead><tr><th>' + T(zh, "品项", "Item") + "</th><th>" + T(zh, "均价（美元）", "Average ($)") + "</th><th>"
          + T(zh, "较前一日/周", "Change") + "</th></tr></thead><tbody>")
    for name, v, c in S["rows"]:
        h += f"<tr><td>DRAM {esc(name)}</td><td>{v:.3f}</td>{pc(c)}</tr>"
    for name, v, c in S["wafer"]:
        h += f"<tr><td>NAND {T(zh, '晶圆', 'wafer')} {esc(name)}</td><td>{v:.3f}</td>{pc(c)}</tr>"
    h += "</tbody></table></div>"
    days = sorted(H)[-260:]
    if len(days) >= 5:
        h += chart(T(zh, f"DRAM 日度现货价（自 {days[0]} 起逐日记录）", f"Daily DRAM spot (recorded daily since {days[0]})"), "mm-daily", "",
                   lg([("c1", "DDR4 8Gb 3200"), ("c2", "DDR5 16Gb 4800/5600"), ("c3", "DDR4 16Gb 3200")]))

    # ---- HBM
    h += h2(T(zh, "HBM 价格", "HBM prices"),
            T(zh, "HBM 没有公开的月度报价：它由 SK 海力士、三星、美光与英伟达等少数客户逐年谈判、提前一年锁价，市场上看到的只有媒体报道和研究机构估算。下表统一折算成美元/GB。",
              "HBM has no public monthly price. SK hynix, Samsung and Micron negotiate it a year ahead with a handful of buyers such as Nvidia, so all that is visible are press reports and analyst estimates. All figures below are in dollars per GB."))
    kind = {"est": ("", T(zh, "估算", "estimate")), "report": ("", T(zh, "报道", "reported")),
            "fcst": ("f", T(zh, "预测", "forecast")), "ask": ("a", T(zh, "报价", "asking"))}
    h += ('<div class="ut"><table><thead><tr><th>' + T(zh, "代际", "Generation") + "</th><th>" + T(zh, "年份", "Year") + "</th><th>"
          + T(zh, "美元/GB", "$/GB") + "</th><th>" + T(zh, "性质", "Basis") + "</th><th>" + T(zh, "来源", "Source") + "</th></tr></thead><tbody>")
    for r in M["hbm"]:
        k, kl = kind[r["kind"]]
        h += (f'<tr><td><b>{r["gen"]}</b></td><td>{r["period"]}</td><td>{esc(r["usd_gb_zh"] if zh else r["usd_gb"])}</td><td><span class="mm-tag {k}">{kl}</span></td>'
              f'<td style="font-family:inherit;text-align:right"><a href="{r["url"]}" target="_blank" rel="noopener" style="color:#94a3b8">{esc(r["src_zh"] if zh else r["src"])}</a></td></tr>')
    h += "</tbody></table></div>"
    h += ('<div class="mm-note">' + T(zh,
          f"<b>一个反常现象：</b>8Gb 正好是 1GB，所以 DDR4 8Gb 合约价 ${dc[last]:.0f} 就是 ${dc[last]:.0f}/GB，已经高于 2026 年 HBM4 约 $16/GB 的报道价。"
          "HBM 价格一年一签，跟不上 2026 年普通 DRAM 的暴涨；这也是 2027 年 HBM 合约预计大幅上调的原因。不同来源的 HBM 口径差异很大，以上只作量级参考。",
          f"<b>An oddity:</b> 8Gb is exactly 1GB, so DDR4 8Gb at ${dc[last]:.0f} a chip is ${dc[last]:.0f}/GB, above the roughly $16/GB reported for HBM4 in 2026. "
          "HBM is priced once a year and missed 2026's surge in ordinary DRAM, which is why 2027 HBM contracts are expected to reprice sharply. Sources disagree widely on HBM, so treat these as orders of magnitude.") + "</div>")

    # ---- sources
    h += h2(T(zh, "数据来源", "Sources"))
    h += ('<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in M["sources"]) + "</ul>")
    h += '<p class="tdisc">' + T(zh, "TrendForce / DRAMeXchange 的完整价格库需要付费，这里的月度数据来自其每月月底公开发布、并被韩国主流媒体转引的数字。仅供研究参考，不构成投资建议。",
                                  "TrendForce / DRAMeXchange's full price database is paid. The monthly figures here are the ones it releases publicly at each month end and the Korean press reports. For research only, not investment advice.") + "</p></div>"
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": title, "description": lede, "url": "https://zxcapitalgroup.com" + path,
          "temporalCoverage": f"{ms[0]}/{ms[last]}", "creator": {"@type": "Organization", "name": "ZX Capital"}}
    h = gh.close(h, lang, ld)
    data = {k: M[k] for k in ("months", "dram_contract", "dram_spot", "nand_contract", "nand_derived", "nand_spot") if k in M}
    if len(days) >= 5:
        data["daily"] = [days] + [[H[d].get(k) for d in days] for k in ("DDR4 8Gb (1Gx8) 3200", "DDR5 16Gb (2Gx8) 4800/5600", "DDR4 16Gb (2Gx8) 3200")]
    js = "<script>window.MD=" + json.dumps(data, separators=(",", ":")) + f";</script><script>{ui.JS}</script><script>{JS}</script>"
    g.page(path.lstrip("/") + "index.html", h.replace("</body>", js + "</body>"))
    return path


def hub_page(lang, M):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/"
    title = T(zh, "行业研究", "Industry research")
    lede = T(zh, "按产业链拆解重点行业：产品是什么、谁在做、价格怎么走。第一个专题是存储芯片。",
             "Industries taken apart along the supply chain: what the products are, who makes them and where prices are going. Memory chips come first.")
    h = shell(lang, title, lede, path)
    h += f'<header class="hub-h">{crumbs(zh, p, [(None, title)])}<h1>{esc(title)}</h1><p>{esc(lede)}</p></header>'
    dc, nc = M["dram_contract"], M["nand_contract"]
    h += '<div class="ind-grid">'
    h += (f'<a class="ind-card" href="{p}/industry/memory/"><img src="/assets/industry/hbm.jpg" alt="" width="720" height="450" loading="lazy">'
          f'<div><b>{T(zh, "存储芯片", "Memory chips")}</b><span>'
          + T(zh, f"DRAM、NAND、HBM 三类产品与近两年逐月价格。两年里 DDR4 合约价涨了 {dc[-1] / dc[first(dc)]:.0f} 倍，NAND 涨了 {nc[-1] / nc[first(nc)]:.0f} 倍。",
              f"DRAM, NAND and HBM with two years of monthly prices. Over two years DDR4 contract prices rose {dc[-1] / dc[first(dc)]:.0f}× and NAND {nc[-1] / nc[first(nc)]:.0f}×.")
          + "</span></div></a>")
    h += f'<div class="ind-card soon"><div><b>{T(zh, "更多行业", "More to come")}</b><span>{T(zh, "陆续加入", "Being added")}</span></div></div>'
    h += "</div></div>"
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": lede,
                           "url": "https://zxcapitalgroup.com" + path})
    g.page(path.lstrip("/") + "index.html", h)
    return path


def main():
    g.OUT = ROOT
    M = json.load(open(os.path.join(ROOT, "content", "memory_prices.json"), encoding="utf-8"))
    C = json.load(open(os.path.join(ROOT, "assets", "industry", "credits.json"), encoding="utf-8"))
    hp = os.path.join(ROOT, "data", "memory_spot.json")
    H = json.load(open(hp, encoding="utf-8"))["days"] if os.path.exists(hp) else {}
    out = []
    for lang in ("en", "zh"):
        out += [hub_page(lang, M), memory_page(lang, M, C, H)]
    print("wrote", *out)


if __name__ == "__main__":
    main()
