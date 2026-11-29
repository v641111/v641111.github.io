#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate the /valuation/ dashboard pages (EN + zh).

Reuses head()/nav()/footer() from generate_site.py so the shell stays in sync
with the rest of the site; everything specific to this page lives here.

    python scripts/gen_valuation.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

_argv, sys.argv = sys.argv, ["gen_valuation"]
import generate_site as gs  # noqa: E402
sys.argv = _argv


# --------------------------------------------------------------------------
# columns: key, en, zh, type, decimals, direction (1 higher-better,
# -1 lower-better, 0 neutral), pos = only positive values are meaningful
# --------------------------------------------------------------------------
COLS = [
    dict(k="t",        en="Ticker",      zh="代码",          t="s", cls="c0"),
    dict(k="name",     en="Name",        zh="名称",          t="s", cls="c1"),
    dict(k="industry", en="Industry",    zh="行业",          t="s", cls="c1"),
    dict(k="price",    en="Price",       zh="价格",          t="n", d=2),
    dict(k="chg",      en="Chg%",        zh="涨跌%",         t="chg", d=2),
    dict(k="mcap",     en="Mkt Cap",     zh="市值",          t="cap"),
    dict(k="range",    en="52W Range",   zh="52周区间",      t="bar"),
    dict(k="pe",       en="PE",          zh="PE",            t="n", d=1, dir=-1, pos=1),
    dict(k="fpe",      en="Fwd PE",      zh="预期PE",        t="n", d=1, dir=-1, pos=1),
    dict(k="peg",      en="PEG",         zh="PEG",           t="n", d=2, dir=-1, pos=1),
    dict(k="pb",       en="PB",          zh="PB",            t="n", d=2, dir=-1, pos=1),
    dict(k="ps",       en="PS",          zh="PS",            t="n", d=2, dir=-1, pos=1),
    dict(k="evebitda", en="EV/EBITDA",   zh="EV/EBITDA",     t="n", d=1, dir=-1, pos=1),
    dict(k="roe",      en="ROE%",        zh="ROE%",          t="n", d=1, dir=1),
    dict(k="roa",      en="ROA%",        zh="ROA%",          t="n", d=1, dir=1),
    dict(k="gmargin",  en="Gross%",      zh="毛利率%",       t="n", d=1, dir=1),
    dict(k="margin",   en="Net%",        zh="净利率%",       t="n", d=1, dir=1),
    dict(k="rev_g",    en="Rev Gr%",     zh="营收增速%",     t="n", d=1, dir=1),
    dict(k="eps_g",    en="EPS Gr%",     zh="盈利增速%",     t="n", d=1, dir=1),
    dict(k="dy",       en="Yield%",      zh="股息率%",       t="n", d=2, dir=1),
    dict(k="payout",   en="Payout%",     zh="派息率%",       t="n", d=0, dir=0),
    dict(k="lev",      en="Liab/Asset%", zh="资产负债率%",   t="n", d=1, dir=-1, pos=1),
    dict(k="de",       en="Debt/Eq%",    zh="负债/权益%",    t="n", d=0, dir=-1, pos=1),
    dict(k="nd",       en="NetDebt/EB",  zh="净负债/EBITDA", t="n", d=1, dir=-1),
    dict(k="cr",       en="Current",     zh="流动比率",      t="n", d=2, dir=1),
    dict(k="beta",     en="Beta",        zh="Beta",          t="n", d=2, dir=0),
    dict(k="upside",   en="Target%",     zh="目标价空间%",   t="n", d=1, dir=1),
]

VIEWS = [
    dict(k="core",    en="Core",      zh="核心",
         cols=["t", "name", "price", "chg", "mcap", "pe", "fpe", "peg", "pb", "roe", "dy", "lev"]),
    dict(k="value",   en="Valuation", zh="估值",
         cols=["t", "name", "mcap", "pe", "fpe", "peg", "pb", "ps", "evebitda", "range", "upside"]),
    dict(k="quality", en="Quality",   zh="质量",
         cols=["t", "name", "roe", "roa", "gmargin", "margin", "rev_g", "eps_g", "cr"]),
    dict(k="income",  en="Income",    zh="分红",
         cols=["t", "name", "mcap", "dy", "payout", "pe", "lev", "de", "nd", "cr", "beta"]),
    dict(k="all",     en="All",       zh="全部", cols=[c["k"] for c in COLS]),
]

T = {
    "en": dict(
        title="US Stock Valuation Dashboard | ZX Capital",
        desc="Live valuation screener for 138 US stocks across 9 sectors - PE, forward PE, PEG, PB, ROE, dividend yield and leverage, refreshed hourly.",
        h1="Valuation Dashboard",
        lede="PE, forward PE, PEG, PB, ROE, dividend yield and two leverage ratios for 138 US large caps, grouped into nine sectors and refreshed through the trading day.",
        nav="Valuation", home="Home",
        all="All", watch="Watchlist",
        view="View", search="Search ticker, name, industry...", heat="Heat map",
        wlonly="Watchlist only", names="names", updated="Updated", live="Live",
        loading="Loading market data...",
        failed="Could not load the data file. Refresh the page to try again.",
        empty="Nothing matches that search.",
        csv="Export CSV", theme="Theme", sector="Sector",
        kpi=["Names", "Median PE", "Median Fwd PE", "Median PEG", "Median PB",
             "Median ROE", "Median Yield", "Median Liab/Asset"],
        mtitle="How to read this table",
        notes=[
            "<b>Heat map is relative, within a sector.</b> Green means the metric ranks well against the other names in that same sector, red means it ranks poorly. Only the top and bottom 20% get colour. On the <i>All</i> tab each name is still ranked inside its own sector, so colours never compare a bank to a chipmaker.",
            "<b>Two leverage columns.</b> <i>Liab/Asset</i> is total liabilities over total assets, computed from the balance sheet so banks and REITs have a value. <i>Debt/Eq</i> is Yahoo's debtToEquity, which is missing for most banks and for companies with negative equity. Banks naturally sit above 90% and REITs at 50-70%; do not compare these across sectors.",
            "<b>Negative values are not cheap.</b> A negative PE means losses; a negative PB means years of buybacks have pushed book value below zero (MCD, SBUX, MO, ABBV, LOW). Those cells are shown as reported but take no colour and sink to the bottom when you sort, so \"lowest PB\" never surfaces them as bargains.",
            "<b>PEG</b> uses Yahoo's trailing PEG where available, otherwise forward PE divided by expected earnings growth. Growth above 150% - a loss-to-profit swing or a low base - produces a meaningless PEG, so those are left blank.",
            "<b>Blanks (-)</b> mean the metric does not apply: no PE for loss-makers, no payout ratio without a dividend, no EV/EBITDA for banks. Yahoo's book value is wrong for a few ADRs, so any PB beyond 500x is dropped as bad data.",
        ],
        src="Data from Yahoo Finance, refreshed hourly during US market hours. Figures are delayed and provided for research, not for trading decisions.",
        disc_h="Investment Disclaimer",
        disc=["All information on this page is for educational purposes only. It does not constitute financial advice or a solicitation to buy or sell securities.",
              "Investing involves risk, including possible loss of principal. Past performance does not guarantee future results. Consult a qualified financial advisor."],
    ),
    "zh": dict(
        title="美股估值看板 | ZX Capital",
        desc="138 只美股、9 大板块的估值筛选器：PE、预期PE、PEG、PB、ROE、股息率与负债率，交易时段每小时刷新。",
        h1="美股估值看板",
        lede="138 只美股大盘股的 PE、预期PE、PEG、PB、ROE、股息率和两个负债口径，按九个板块分组，交易时段持续刷新。",
        nav="估值", home="首页",
        all="全部", watch="自选",
        view="视图", search="搜代码、名称、行业…", heat="热力着色",
        wlonly="仅自选", names="只", updated="更新于", live="实时",
        loading="正在载入行情…",
        failed="数据文件没读到，刷新页面重试。",
        empty="没有匹配的标的。",
        csv="导出 CSV", theme="主题", sector="板块",
        kpi=["标的数", "PE 中位", "预期PE 中位", "PEG 中位", "PB 中位",
             "ROE 中位", "股息率 中位", "资产负债率 中位"],
        mtitle="这张表怎么看",
        notes=[
            "<b>热力着色是同板块内的相对分位。</b>绿=该指标在本板块里更占优，红=更吃亏，只给两端各 20% 上色。在「全部」页每只股票仍按各自板块排名，颜色不会拿银行去比芯片股。",
            "<b>两个负债口径。</b><i>资产负债率</i>=总负债÷总资产，自己读资产负债表算，银行和 REITs 也有值；<i>负债/权益</i>是 Yahoo 的 debtToEquity，对多数银行和净资产为负的公司缺失。银行天然 90% 以上，REITs 在 50–70%，跨板块不可直接比。",
            "<b>负数不等于便宜。</b>负 PE 是亏损；负 PB 是长期回购把净资产做成了负数（MCD、SBUX、MO、ABBV、LOW）。这类值照实显示，但不参与着色，排序时沉到表底，免得「PB 最低」把它们顶成捡便宜。",
            "<b>PEG</b> 优先用 Yahoo 的 trailing PEG，缺失时用预期PE ÷ 预期盈利增速自算。增速超过 150%（亏转盈、低基数）算出来的 PEG 没有可比性，直接留空。",
            "<b>空值（—）</b>表示该指标不适用：亏损股没有 PE，不分红的没有派息率，银行没有 EV/EBITDA。Yahoo 对少数 ADR 的每股净资产口径会错，PB 超过 500 倍的按脏数据丢弃。",
        ],
        src="数据来自 Yahoo Finance，美股交易时段每小时刷新。行情有延迟，仅供研究，不构成交易依据。",
        disc_h="投资风险提示",
        disc=["本页所有信息仅供教育用途，不构成投资建议，也不构成买卖任何证券的要约。",
              "投资有风险，可能损失本金。过往业绩不代表未来表现。请咨询有资质的投资顾问。"],
    ),
}


EXTRA_CSS = """
.vp{max-width:1500px;margin:0 auto;padding:0 20px}
.vhead{padding:34px 0 18px}
.vhead h1{font-size:clamp(26px,4vw,38px);font-weight:700;letter-spacing:-.02em;margin-bottom:10px}
.vhead .lede{color:var(--td);font-size:14px;max-width:760px;line-height:1.7}
.vstat{display:inline-flex;align-items:center;gap:7px;background:rgba(0,220,130,.1);
 border:1px solid rgba(0,220,130,.22);color:var(--g);border-radius:20px;
 padding:5px 13px;font-size:11px;font-weight:700;font-family:'Space Mono',monospace;margin-bottom:14px}
.dot{width:6px;height:6px;border-radius:50%;background:var(--g);animation:pulse 2s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1;box-shadow:0 0 0 0 rgba(0,220,130,.5)}50%{opacity:.55;box-shadow:0 0 0 5px rgba(0,220,130,0)}}
.vstat.stale{background:rgba(240,160,80,.1);border-color:rgba(240,160,80,.25);color:var(--amb)}
.vstat.stale .dot{background:var(--amb);animation:none}

.kpis{display:grid;grid-template-columns:repeat(8,1fr);gap:10px;margin:22px 0 26px}
.kpi{background:var(--card);border:1px solid var(--bdr);border-radius:11px;padding:14px 15px;transition:border-color .25s}
.kpi:hover{border-color:rgba(0,220,130,.35)}
.kpi .l{font-size:10px;color:var(--td);text-transform:uppercase;letter-spacing:.06em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi .v{font-size:19px;font-weight:700;font-family:'Space Mono',monospace;margin-top:5px;color:var(--tb)}

.tabs{display:flex;gap:7px;overflow-x:auto;padding-bottom:3px;margin-bottom:16px;scrollbar-width:thin}
.tabs::-webkit-scrollbar{height:4px}.tabs::-webkit-scrollbar-thumb{background:var(--bdr);border-radius:2px}
.tab{flex-shrink:0;background:var(--card);border:1px solid var(--bdr);color:var(--tm);
 border-radius:20px;padding:7px 15px;font-size:12.5px;font-weight:500;cursor:pointer;
 white-space:nowrap;transition:all .2s;font-family:inherit}
.tab:hover{border-color:rgba(0,220,130,.4);color:var(--t)}
.tab.on{background:rgba(0,220,130,.12);border-color:var(--g);color:var(--g);font-weight:700}
.tab i{font-style:normal;font-family:'Space Mono',monospace;font-size:10px;opacity:.65;margin-left:5px}

.tools{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:14px}
.seg{display:inline-flex;background:var(--card);border:1px solid var(--bdr);border-radius:8px;overflow:hidden}
.seg button{background:none;border:none;color:var(--tm);padding:7px 14px;font-size:12.5px;
 cursor:pointer;font-family:inherit;transition:all .18s}
.seg button+button{border-left:1px solid var(--bdr)}
.seg button:hover{color:var(--t)}
.seg button.on{background:var(--g);color:var(--bg);font-weight:700}
.vin{background:var(--card);border:1px solid var(--bdr);border-radius:8px;padding:7px 13px;
 color:var(--t);font-size:12.5px;font-family:inherit;outline:none;width:230px;transition:border-color .2s}
.vin:focus{border-color:var(--g)}
.vin::placeholder{color:var(--td)}
.chk{display:inline-flex;align-items:center;gap:6px;color:var(--tm);font-size:12.5px;cursor:pointer;user-select:none}
.chk input{width:14px;height:14px;accent-color:var(--g);cursor:pointer}
.gbtn{background:var(--card);border:1px solid var(--bdr);color:var(--tm);border-radius:8px;
 padding:7px 13px;font-size:12.5px;cursor:pointer;font-family:inherit;transition:all .2s}
.gbtn:hover{border-color:var(--g);color:var(--g)}
.cnt{color:var(--td);font-size:12px;font-family:'Space Mono',monospace;margin-left:auto}

.vwrap{border:1px solid var(--bdr);border-radius:13px;background:var(--card);overflow:hidden}
.vscroll{overflow:auto;max-height:min(72vh,900px)}
.vscroll::-webkit-scrollbar{width:9px;height:9px}
.vscroll::-webkit-scrollbar-track{background:var(--bg2)}
.vscroll::-webkit-scrollbar-thumb{background:var(--bdr);border-radius:5px}
.vscroll::-webkit-scrollbar-thumb:hover{background:#243044}
table.vt{width:100%;border-collapse:separate;border-spacing:0;font-size:12.5px;
 font-family:'Space Mono',monospace;font-variant-numeric:tabular-nums}
table.vt thead th{position:sticky;top:0;z-index:3;background:#0b0f16;color:var(--td);
 font-family:'DM Sans','Noto Sans SC',sans-serif;font-weight:600;font-size:10px;
 text-transform:uppercase;letter-spacing:.055em;padding:11px 11px;text-align:right;
 white-space:nowrap;cursor:pointer;border-bottom:1px solid var(--bdr);transition:color .15s}
table.vt thead th:hover{color:var(--t)}
table.vt thead th.srt{color:var(--g)}
table.vt thead th .ar{font-size:8px;margin-left:3px}
table.vt td{padding:8px 11px;text-align:right;white-space:nowrap;
 border-bottom:1px solid rgba(22,29,42,.6);color:var(--t)}
table.vt tbody tr:last-child td{border-bottom:none}
table.vt tbody tr:hover td{background:rgba(255,255,255,.022)}
.vt th.c0,.vt td.c0{text-align:left;position:sticky;left:0;z-index:2;background:var(--card);
 border-right:1px solid var(--bdr);font-weight:700;font-size:12.5px}
.vt thead th.c0{z-index:4;background:#0b0f16}
.vt tbody tr:hover td.c0{background:#11161f}
.vt th.c1,.vt td.c1{text-align:left;font-family:'DM Sans','Noto Sans SC',sans-serif;
 color:var(--tm);max-width:190px;overflow:hidden;text-overflow:ellipsis}
.vt td.c0 a{color:var(--g)}
.vt td.c0 a:hover{text-decoration:underline}
.vt td.na{color:#475569}
.vt tr.wl td.c0{box-shadow:inset 3px 0 0 var(--amb)}
.vt td.c0 .st{color:var(--amb);margin-right:4px;font-size:10px}
.vt tr.sep td{background:var(--bg2);color:var(--g);font-weight:700;font-size:11px;
 text-align:left;letter-spacing:.07em;text-transform:uppercase;padding:9px 11px;
 font-family:'DM Sans','Noto Sans SC',sans-serif;position:sticky;left:0}
.h2c{background:rgba(0,220,130,.17);color:#5ff0b4}
.h1c{background:rgba(0,220,130,.075)}
.l1c{background:rgba(255,77,106,.075)}
.l2c{background:rgba(255,77,106,.17);color:#ff8fa3}
.pos{color:var(--g)}.neg{color:var(--r)}

.rng{display:inline-block;width:62px;height:5px;background:var(--bdr);border-radius:3px;
 position:relative;vertical-align:middle}
.rng i{position:absolute;top:-2px;width:3px;height:9px;border-radius:2px;background:var(--g);
 transform:translateX(-50%)}
.rng.lo i{background:var(--r)}

.skel{height:13px;border-radius:4px;background:linear-gradient(90deg,#141a24,#1c2432,#141a24);
 background-size:200% 100%;animation:sh 1.3s linear infinite}
@keyframes sh{0%{background-position:200% 0}100%{background-position:-200% 0}}
.vmsg{padding:48px 20px;text-align:center;color:var(--td);font-size:13px}

.notes{margin:26px 0 0;background:var(--card);border:1px solid var(--bdr);border-radius:13px;overflow:hidden}
.notes summary{padding:16px 22px;cursor:pointer;font-weight:700;font-size:14px;color:var(--t);
 list-style:none;display:flex;align-items:center;gap:9px;transition:color .2s}
.notes summary:hover{color:var(--g)}
.notes summary::-webkit-details-marker{display:none}
.notes summary::before{content:"+";font-family:'Space Mono',monospace;color:var(--g);font-size:15px}
.notes[open] summary::before{content:"\\2212"}
.notes .nb{padding:0 22px 20px;border-top:1px solid var(--bdr);padding-top:16px}
.notes p{font-size:12.5px;color:var(--tm);line-height:1.85;margin-bottom:11px}
.notes p:last-child{margin-bottom:0}
.notes b{color:var(--t)}.notes i{color:var(--g);font-style:normal}
.vsrc{color:var(--td);font-size:11.5px;line-height:1.7;margin:16px 0 0}

@media(max-width:1200px){.kpis{grid-template-columns:repeat(4,1fr)}}
@media(max-width:768px){
 .vp{padding:0 16px}.kpis{grid-template-columns:repeat(2,1fr);gap:8px}
 .kpi .v{font-size:16px}.vin{width:100%}.cnt{margin-left:0}
 .vscroll{max-height:68vh}.vhead{padding:24px 0 14px}
}
"""


PAGE_JS = r"""
(function(){
const L = __L__, COLS = __COLS__, VIEWS = __VIEWS__, HAS = __HAS__, P = __P__;
const $ = s => document.querySelector(s);
let DATA=null, TAB='ALL', VIEW='core', SORT={k:'mcap',asc:false}, TICK=null;

const colOf = k => COLS.find(c=>c.k===k);
/* Names come from Yahoo and contain &, quotes and the odd angle bracket
   ("Procter & Gamble"), so every string cell is escaped before it is written. */
const esc = s => String(s==null?'':s).replace(/[&<>"]/g,
  m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
/* pos columns (PE, PB, leverage...) only carry meaning above zero: a negative
   PE is a loss and a negative PB is buyback-driven negative equity. Ranking
   those as "lowest = best" would present them as the cheapest names. */
const ok = (c,v) => v!=null && !(c.pos && v<=0);

const fmtCap = v => v==null ? null :
  v>=1e12 ? (v/1e12).toFixed(2)+'T' : v>=1e9 ? (v/1e9).toFixed(1)+'B' :
  v>=1e6 ? (v/1e6).toFixed(0)+'M' : String(v);

function med(a){const x=a.slice().sort((p,q)=>p-q);if(!x.length)return null;
  const m=x.length>>1;return x.length%2?x[m]:(x[m-1]+x[m])/2;}

function prep(d){
  const wl = new Set(d.watchlist||[]);
  d.sectors.forEach(s=>s.rows.forEach(r=>{
    r._sec = P.lang==='zh' ? s.zh : s.en;
    r._key = s.key;
    r._wl = wl.has(r.t);
    r.upside = (r.price&&r.target) ? +(((r.target-r.price)/r.price)*100).toFixed(2) : null;
    r.range = (r.price&&r.w52h&&r.w52l&&r.w52h>r.w52l)
      ? Math.max(0,Math.min(100,((r.price-r.w52l)/(r.w52h-r.w52l))*100)) : null;
  }));
  d.all = d.sectors.flatMap(s=>s.rows);
  d.wl  = d.all.filter(r=>r._wl);
  return d;
}

function rowsFor(){
  let rows = TAB==='ALL' ? DATA.all : TAB==='WL' ? DATA.wl
           : DATA.sectors.find(s=>s.key===TAB).rows;
  if($('#wlonly').checked) rows = rows.filter(r=>r._wl);
  const q = $('#q').value.trim().toLowerCase();
  if(q) rows = rows.filter(r=>(r.t+' '+(r.name||'')+' '+(r.industry||'')+' '+r._sec).toLowerCase().includes(q));
  const c = colOf(SORT.k)||COLS[0], dir = SORT.asc?1:-1;
  return rows.slice().sort((a,b)=>{
    let x=a[SORT.k], y=b[SORT.k];
    if(c.t==='s'){return String(x||'').localeCompare(String(y||''))*dir;}
    const vx=ok(c,x), vy=ok(c,y);
    if(!vx&&!vy)return 0; if(!vx)return 1; if(!vy)return -1;
    return (x-y)*dir;
  });
}

/* Percentile heat, computed inside each sector so a bank is never ranked
   against a chipmaker. Only the top and bottom fifth take colour. */
function heatMap(rows){
  const map=new Map(), bySec=new Map();
  rows.forEach(r=>{(bySec.get(r._key)||bySec.set(r._key,[]).get(r._key)).push(r);});
  COLS.filter(c=>c.dir).forEach(c=>{
    const m=new Map();
    bySec.forEach(grp=>{
      const s=grp.map(r=>r[c.k]).filter(v=>ok(c,v)).sort((a,b)=>a-b);
      if(s.length<4) return;
      grp.forEach(r=>{
        const v=r[c.k]; if(!ok(c,v)) return;
        let p=s.filter(x=>x<v).length/(s.length-1);
        if(c.dir===-1) p=1-p;
        let cls='';
        if(p>=.92)cls='h2c'; else if(p>=.80)cls='h1c';
        else if(p<=.08)cls='l2c'; else if(p<=.20)cls='l1c';
        if(cls) m.set(r.t,cls);
      });
    });
    map.set(c.k,m);
  });
  return map;
}

function cellHtml(r,c){
  const v=r[c.k];
  if(c.t==='s') return {txt:esc(v||'')};
  if(v==null) return {txt:null};
  if(c.t==='cap') return {txt:fmtCap(v)};
  if(c.t==='chg'){
    const s=(v>=0?'+':'')+v.toFixed(2);
    return {txt:s, extra:v>=0?'pos':'neg'};
  }
  if(c.t==='bar'){
    return {txt:'<span class="rng'+(v<25?' lo':'')+'" title="'+v.toFixed(0)+
      '% — '+(r.w52l||0).toFixed(2)+' / '+(r.w52h||0).toFixed(2)+
      '"><i style="left:'+v.toFixed(1)+'%"></i></span>'};
  }
  return {txt:Number(v).toFixed(c.d)};
}

function render(){
  if(!DATA) return;
  const cols = COLS.filter(c=>VIEWS.find(v=>v.k===VIEW).cols.includes(c.k));
  const rows = rowsFor();
  const heat = $('#heat').checked ? heatMap(rows) : null;
  const grouped = TAB==='ALL' && !$('#q').value.trim();

  $('#thead').innerHTML='<tr>'+cols.map(c=>{
    const on=SORT.k===c.k;
    return '<th class="'+(c.cls||'')+(on?' srt':'')+'" data-k="'+c.k+'">'+c.h+
      (on?'<span class="ar">'+(SORT.asc?'▲':'▼')+'</span>':'')+'</th>';
  }).join('')+'</tr>';

  const tr = r => '<tr class="'+(r._wl?'wl':'')+'">'+cols.map(c=>{
    const o=cellHtml(r,c);
    let cls=c.cls||'';
    if(o.txt==null) cls+=' na';
    else{
      if(o.extra) cls+=' '+o.extra;
      const h=heat&&heat.get(c.k); if(h&&h.get(r.t)) cls+=' '+h.get(r.t);
    }
    let body = o.txt==null ? '—' : o.txt;
    if(c.k==='t'){
      const href = HAS[r.t] ? P.pre+'/stock/'+HAS[r.t]+'.html'
                            : 'https://finance.yahoo.com/quote/'+r.t;
      const ext  = HAS[r.t] ? '' : ' target="_blank" rel="noopener"';
      body=(r._wl?'<span class="st">★</span>':'')+'<a href="'+href+'"'+ext+'>'+r.t+'</a>';
    }
    return '<td class="'+cls.trim()+'">'+body+'</td>';
  }).join('')+'</tr>';

  let html='';
  if(grouped){
    DATA.sectors.forEach(s=>{
      const sub=rows.filter(r=>r._key===s.key);
      if(!sub.length) return;
      html+='<tr class="sep"><td colspan="'+cols.length+'">'+(P.lang==='zh'?s.zh:s.en)+
            ' · '+sub.length+' '+L.names+'</td></tr>'+sub.map(tr).join('');
    });
  } else html = rows.map(tr).join('');

  $('#tbody').innerHTML = html ||
    '<tr><td colspan="'+cols.length+'"><div class="vmsg">'+L.empty+'</div></td></tr>';
  $('#cnt').textContent = rows.length+' '+L.names;

  const f=(v,d,s)=>v==null?'—':v.toFixed(d)+(s||'');
  const col=k=>{const c=colOf(k);return rows.map(r=>r[k]).filter(v=>ok(c,v));};
  const vals=[rows.length, f(med(col('pe')),1), f(med(col('fpe')),1), f(med(col('peg')),2),
              f(med(col('pb')),2), f(med(col('roe')),1,'%'), f(med(col('dy')),2,'%'),
              f(med(col('lev')),1,'%')];
  $('#kpis').innerHTML = L.kpi.map((k,i)=>
    '<div class="kpi"><div class="l">'+k+'</div><div class="v">'+vals[i]+'</div></div>').join('');

  document.querySelectorAll('#thead th').forEach(th=>th.onclick=()=>{
    const k=th.dataset.k, c=colOf(k);
    if(SORT.k===k) SORT.asc=!SORT.asc;
    else SORT={k, asc: c.t==='s' ? true : c.dir===-1};
    render();
  });
}

function stamp(){
  if(!DATA||!DATA.updated) return;
  const t=new Date(DATA.updated), mins=Math.max(0,Math.round((Date.now()-t)/60000));
  const el=$('#stat');
  let ago;
  if(mins<1) ago=L.live;
  else if(mins<60) ago=mins+'m';
  else if(mins<48*60) ago=Math.round(mins/60)+'h';
  else ago=Math.round(mins/1440)+'d';
  el.querySelector('span:last-child').textContent=L.updated+' '+ago+
    ' · '+t.toLocaleString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
  el.classList.toggle('stale', mins>24*60);
}

async function load(first){
  try{
    /* Absolute: the zh page lives at /zh/valuation/ but there is one data
       file, written by the refresh action to /valuation/data.json. */
    const r = await fetch('/valuation/data.json?t='+Date.now(), {cache:'no-store'});
    if(!r.ok) throw new Error(r.status);
    DATA = prep(await r.json());
    buildTabs();
    render(); stamp();
  }catch(e){
    if(first){
      $('#tbody').innerHTML='<tr><td><div class="vmsg">'+L.failed+'</div></td></tr>';
      const el=$('#stat');
      el.classList.add('stale');
      el.querySelector('span:last-child').textContent=L.failed;
    }
  }
}

function buildTabs(){
  if($('#tabs').dataset.built) return;
  $('#tabs').dataset.built='1';
  $('#tabs').innerHTML =
    '<button class="tab on" data-tab="ALL">'+L.all+'<i>'+DATA.all.length+'</i></button>'+
    '<button class="tab" data-tab="WL">★ '+L.watch+'<i>'+DATA.wl.length+'</i></button>'+
    DATA.sectors.map(s=>'<button class="tab" data-tab="'+s.key+'">'+
      (P.lang==='zh'?s.zh:s.en)+'<i>'+s.rows.length+'</i></button>').join('');
  $('#tabs').onclick=e=>{const b=e.target.closest('.tab'); if(!b)return;
    TAB=b.dataset.tab;
    document.querySelectorAll('#tabs .tab').forEach(x=>x.classList.toggle('on',x===b));
    render();};
}

$('#views').innerHTML = VIEWS.map(v=>
  '<button data-v="'+v.k+'"'+(v.k===VIEW?' class="on"':'')+'>'+v.h+'</button>').join('');
$('#views').onclick=e=>{const b=e.target.closest('button'); if(!b)return;
  VIEW=b.dataset.v;
  document.querySelectorAll('#views button').forEach(x=>x.classList.toggle('on',x===b));
  render();};
$('#q').oninput=render;
$('#heat').onchange=$('#wlonly').onchange=render;

$('#csv').onclick=()=>{
  const cols=COLS.filter(c=>VIEWS.find(v=>v.k===VIEW).cols.includes(c.k) && c.t!=='bar');
  const q=v=>'"'+String(v==null?'':v).replace(/"/g,'""')+'"';
  const out=[[L.sector,...cols.map(c=>c.h)].map(q).join(',')];
  rowsFor().forEach(r=>out.push([r._sec,...cols.map(c=>{
    const v=r[c.k]; return c.t==='cap'?v:(v==null?'':v);})].map(q).join(',')));
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob(['﻿'+out.join('\n')],{type:'text/csv;charset=utf-8'}));
  a.download='zxcapital-valuation-'+TAB+'-'+VIEW+'.csv';
  a.click(); URL.revokeObjectURL(a.href);
};

load(true);
/* The JSON is rewritten by a GitHub Action through the trading day, so an open
   tab keeps itself current instead of showing whatever was there on load. */
setInterval(()=>load(false), 5*60*1000);
setInterval(stamp, 30*1000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden) load(false);});
})();
"""


def build(lang):
    L = T[lang]
    pre = "/zh" if lang == "zh" else ""
    path = f"{pre}/valuation/"

    cols = []
    for c in COLS:
        d = {k: v for k, v in c.items() if k not in ("en", "zh")}
        d["h"] = c[lang]
        cols.append(d)
    views = [dict(k=v["k"], h=v[lang], cols=v["cols"]) for v in VIEWS]

    # link tickers to the site's own stock pages where one exists
    stock_dir = os.path.join(ROOT, "stock")
    have = {}
    if os.path.isdir(stock_dir):
        slugs = {f[:-5] for f in os.listdir(stock_dir) if f.endswith(".html")}
        for _, _, _, tickers in __import__("update_valuation").SECTORS:
            for t in tickers:
                for cand in (t, t.replace("-", "."), t.replace("-", "")):
                    if cand in slugs:
                        have[t] = cand
                        break

    js = (PAGE_JS
          .replace("__L__", json.dumps(L, ensure_ascii=False))
          .replace("__COLS__", json.dumps(cols, ensure_ascii=False))
          .replace("__VIEWS__", json.dumps(views, ensure_ascii=False))
          .replace("__HAS__", json.dumps(have))
          .replace("__P__", json.dumps({"lang": lang, "pre": pre})))

    h = gs.head(L["title"], L["desc"], path, lang)
    h = h.replace("</head>", f"<style>{EXTRA_CSS}</style></head>")
    h += gs.nav(lang)

    h += '<div class="vp">'
    h += f'<div class="bc"><a href="{pre}/">{L["home"]}</a> <span>/</span> <span>{L["nav"]}</span></div>'
    h += '<div class="vhead">'
    h += f'<div class="vstat" id="stat"><span class="dot"></span><span>{L["loading"]}</span></div>'
    h += f'<h1>{L["h1"]}</h1><p class="lede">{L["lede"]}</p></div>'

    h += '<div class="kpis" id="kpis">' + ''.join(
        f'<div class="kpi"><div class="l">{k}</div><div class="v"><div class="skel"></div></div></div>'
        for k in L["kpi"]) + '</div>'

    h += '<div class="tabs" id="tabs"></div>'
    h += ('<div class="tools">'
          f'<div class="seg" id="views"></div>'
          f'<input class="vin" id="q" placeholder="{L["search"]}">'
          f'<label class="chk"><input type="checkbox" id="heat" checked>{L["heat"]}</label>'
          f'<label class="chk"><input type="checkbox" id="wlonly">{L["wlonly"]}</label>'
          f'<button class="gbtn" id="csv">{L["csv"]}</button>'
          f'<span class="cnt" id="cnt"></span></div>')

    h += ('<div class="vwrap"><div class="vscroll">'
          '<table class="vt"><thead id="thead"></thead><tbody id="tbody">'
          f'<tr><td><div class="vmsg">{L["loading"]}</div></td></tr>'
          '</tbody></table></div></div>')

    h += f'<details class="notes"><summary>{L["mtitle"]}</summary><div class="nb">'
    h += ''.join(f'<p>{n}</p>' for n in L["notes"])
    h += '</div></details>'
    h += f'<p class="vsrc">{L["src"]}</p>'
    h += '</div>'

    h += ('<section style="padding:44px 20px 60px"><div class="disc"><div style="display:flex;gap:14px">'
          '<div style="font-size:24px;flex-shrink:0">⚠️</div><div>'
          f'<h3>{L["disc_h"]}</h3>' + ''.join(f'<p>{p}</p>' for p in L["disc"]) +
          '</div></div></div></section>')

    h += gs.footer(lang)
    h += f'<script>{js}</script>'
    h += ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": L["h1"], "description": L["desc"],
        "url": f"https://zxcapitalgroup.com{path}",
        "creator": {"@type": "Organization", "name": "ZX Capital"},
        "isAccessibleForFree": True,
    }, ensure_ascii=False) + '</script>')
    h += '</body></html>'

    out = os.path.join(ROOT, path.strip("/").replace("/", os.sep), "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(h)
    print(f"wrote {out}  ({len(h) / 1024:.0f} KB)")


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    for lg in ("en", "zh"):
        build(lg)
