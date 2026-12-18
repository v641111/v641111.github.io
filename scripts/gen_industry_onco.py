"""Cancer vaccine page of the industry section: /industry/cancer-vaccine/ (+ /zh/).

    python scripts/gen_industry_onco.py

The major cancers ranked by how deadly they are (US five-year survival from
ACS Cancer statistics 2026, world deaths from GLOBOCAN 2024, China from the
NCC 2022 report), how survival and death rates have moved, and one tab per
cancer with the latest result of every vaccine (or, for pancreatic cancer,
the RAS inhibitor that is not a vaccine) and the live registry status of its
trials.

Reads content/oncology.json (hand-kept, every result linked to its source) and
data/oncology.json (update_oncology.py: ClinicalTrials.gov status and Yahoo
quotes). /industry/pancreatic-cancer/ was merged into this page; its old URL is
written as a redirect stub to the pancreatic tab.
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_industry_onco"]
import gen_industry as gi  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
gh, ui, g, esc, T = gi.gh, gi.ui, gi.g, gi.esc, gi.T
h2, pc, spark = gi.h2, gi.pc, gi.spark

VAX, OLD_PAN = "/industry/cancer-vaccine/", "/industry/pancreatic-cancer/"
RANK = ["approved", "prevent", "pos", "early", "ongoing", "neg", "stop", "none"]
COL = {"approved": "#22d3ee", "prevent": "#22d3ee", "pos": "#00dc82", "early": "#f0a050", "ongoing": "#60a5fa",
       "neg": "#f04a5a", "stop": "#64748b", "none": "#475569"}

CSS = """
.oc-warn{display:flex;gap:14px;align-items:flex-start;background:linear-gradient(90deg,rgba(240,74,90,.12),rgba(240,74,90,.03));border:1px solid rgba(240,74,90,.55);border-radius:14px;padding:16px 18px;margin:6px 0 22px}
.oc-warn i{font-style:normal;flex:none;width:30px;height:30px;border-radius:50%;background:#f04a5a;color:#0b0f16;font-weight:800;display:flex;align-items:center;justify-content:center;font-size:17px}
.oc-warn b{display:block;color:#fecdd3;font-size:16px;margin-bottom:4px}
.oc-warn p{margin:0;color:#cbd5e1;font-size:13.5px;line-height:1.8}
.oc-kpi{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:0 0 8px}
.oc-kpi div{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:14px 16px}
.oc-kpi small{display:block;color:#64748b;font-size:12px;margin-bottom:6px}
.oc-kpi b{display:block;font-family:'Space Mono',monospace;font-size:26px;color:#f1f5f9;line-height:1.15;letter-spacing:-.02em}
.oc-kpi b s{text-decoration:none;color:#64748b;font-size:18px}
.oc-kpi em{display:block;font-style:normal;color:#94a3b8;font-size:12px;margin-top:5px;line-height:1.5}
.oc-sort{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 10px;font-size:12.5px;color:#64748b}
.oc-sort button{background:#0b0f16;border:1px solid #1c2433;color:#94a3b8;border-radius:999px;padding:5px 12px;font-size:12.5px;cursor:pointer}
.oc-sort button.on{border-color:#00dc82;color:#00dc82;background:rgba(0,220,130,.08)}
.oc-rk{border:1px solid #161d2a;border-radius:14px;background:#0b0f16;overflow:auto;margin-bottom:8px}
.oc-rk table{width:100%;border-collapse:collapse;font-size:13px;min-width:760px}
.oc-rk th{text-align:left;font-weight:500;color:#64748b;font-size:12px;padding:10px 12px;border-bottom:1px solid #1c2433;white-space:nowrap;background:#0e131b}
.oc-rk td{padding:10px 12px;border-bottom:1px solid rgba(28,36,51,.6);vertical-align:middle}
.oc-rk tbody tr{cursor:pointer;transition:background .15s}.oc-rk tbody tr:hover td{background:rgba(255,255,255,.025)}
.oc-rk td.n{color:#475569;font-family:'Space Mono',monospace;width:28px}
.oc-rk td.c b{color:#f1f5f9;font-size:14px;font-weight:600;white-space:nowrap}
.oc-rk td.c small{display:block;color:#64748b;font-size:11px}
.oc-num{font-family:'Space Mono',monospace;color:#e2e8f0;white-space:nowrap}
.oc-bar{height:6px;border-radius:0 3px 3px 0;background:#f04a5a;opacity:.75;margin-top:5px;min-width:2px}
.oc-trk{position:relative;height:18px;min-width:180px}
.oc-trk:before{content:"";position:absolute;left:0;right:0;top:8px;height:2px;background:#1c2433;border-radius:2px}
.oc-trk .ln{position:absolute;top:8px;height:2px;background:linear-gradient(90deg,#475569,#00dc82)}
.oc-trk .d0,.oc-trk .d1,.oc-trk .d2{position:absolute;top:4px;width:10px;height:10px;border-radius:50%;margin-left:-5px}
.oc-trk .d0{border:2px solid #64748b;background:#0b0f16}.oc-trk .d1{background:#64748b;width:6px;height:6px;top:6px;margin-left:-3px}.oc-trk .d2{background:#00dc82;box-shadow:0 0 0 2px #0b0f16}
.oc-sv{display:flex;align-items:center;gap:10px}.oc-sv span{font-family:'Space Mono',monospace;font-size:12px;color:#94a3b8;white-space:nowrap;min-width:78px}.oc-sv span b{color:#f1f5f9;font-size:13.5px}
.oc-tr{font-family:'Space Mono',monospace;font-size:12.5px;white-space:nowrap}
.oc-st{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;padding:2px 9px;border-radius:999px;border:1px solid;white-space:nowrap;line-height:18px}
.oc-st:before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.oc-cap{font-size:12px;color:#64748b;line-height:1.75;margin:6px 2px 0}
.oc-leg{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:#94a3b8;margin:0 2px 10px}
.oc-leg span{display:inline-flex;align-items:center;gap:6px}.oc-leg i{display:inline-block;width:10px;height:10px;border-radius:50%}
.oc-tabs{display:flex;gap:6px;overflow-x:auto;padding:2px 0 10px;margin:4px 0 0;scrollbar-width:thin;position:sticky;top:60px;z-index:5;background:#06080d}
.oc-tabs button{flex:none;background:#0b0f16;border:1px solid #1c2433;color:#94a3b8;border-radius:10px;padding:8px 13px;font-size:13px;cursor:pointer;display:flex;align-items:center;gap:7px}
.oc-tabs button i{width:7px;height:7px;border-radius:50%;flex:none}
.oc-tabs button.on{border-color:#00dc82;color:#f1f5f9;background:rgba(0,220,130,.08)}
.oc-pn{display:none;border:1px solid #161d2a;border-radius:16px;background:linear-gradient(180deg,#0d131c,#0a0e14);padding:20px 20px 16px;margin-bottom:10px}
.oc-pn.on{display:block}
.oc-ph{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px;margin-bottom:12px}
.oc-ph h3{margin:0;font-size:24px;color:#f8fafc}
.oc-ph h3 small{display:block;font-size:12px;color:#64748b;font-weight:500;margin-top:4px}
.oc-big{display:flex;gap:10px;flex-wrap:wrap}
.oc-big div{background:rgba(6,8,13,.6);border:1px solid #1c2433;border-radius:12px;padding:8px 12px;min-width:110px}
.oc-big small{display:block;font-size:11px;color:#64748b;margin-bottom:2px}
.oc-big b{font-family:'Space Mono',monospace;font-size:17px;color:#f1f5f9}
.oc-na{color:#475569;font-size:12px}.oc-sv span small{display:block;font-size:10.5px;color:#64748b;font-family:inherit}.oc-big b.na{color:#64748b;font-size:14px}.oc-big b.g{color:#00dc82}.oc-big b.r{color:#f04a5a}
.oc-txt{color:#cbd5e1;font-size:14px;line-height:1.9;margin:4px 0 14px}
.oc-stg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0 0 16px}
.oc-stg div{font-size:12px;color:#94a3b8}
.oc-stg div b{font-family:'Space Mono',monospace;color:#f1f5f9;font-size:15px;margin-left:6px}
.oc-stg span{display:block;height:6px;border-radius:3px;background:#1c2433;margin-top:6px;overflow:hidden}
.oc-stg span i{display:block;height:100%;background:#00dc82;border-radius:3px}
.oc-h4{font-size:13px;color:#94a3b8;font-weight:600;margin:4px 0 10px;letter-spacing:.02em}
.oc-pg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.oc-pg>div{background:#0b0f16;border:1px solid #161d2a;border-left:3px solid var(--c);border-radius:12px;padding:13px 15px;display:flex;flex-direction:column;gap:7px}
.oc-pg>div.w{grid-column:1/-1}
.oc-pg h5{margin:0;font-size:15px;color:#f1f5f9;display:flex;justify-content:space-between;gap:10px;align-items:flex-start}
.oc-pg h5 small{display:block;font-size:11.5px;color:#64748b;font-weight:500;margin-top:2px}
.oc-pg p{margin:0;font-size:13px;line-height:1.8;color:#94a3b8}
.oc-pg a.s{font-size:11.5px;color:#64748b}.oc-pg a.s:hover{color:#00dc82}
.oc-bars{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:4px 0 2px}
.oc-bars h6{margin:0 0 6px;font-size:12px;color:#cbd5e1;font-weight:600}
.oc-b{display:grid;grid-template-columns:92px 1fr;align-items:center;gap:8px;margin:5px 0;font-size:12px;color:#94a3b8}
.oc-b span.t{height:18px;border-radius:0 4px 4px 0;position:relative}
.oc-b span.t em{position:absolute;left:calc(100% + 6px);top:0;line-height:18px;font-style:normal;font-family:'Space Mono',monospace;color:#e2e8f0;font-size:12px}
details.oc-tr2{margin-top:12px}
details.oc-tr2 summary{cursor:pointer;color:#64748b;font-size:12.5px}
details.oc-tr2 summary:hover{color:#00dc82}
.oc-tt{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:8px}
.oc-tt td{padding:7px 8px;border-bottom:1px solid rgba(28,36,51,.6);color:#94a3b8;vertical-align:top}
.oc-tt td a{color:#e2e8f0;font-weight:600}.oc-tt td small{display:block;color:#64748b;font-size:11px}
.oc-tt .r{color:#00dc82}.oc-tt .a{color:#60a5fa}.oc-tt .t{color:#f04a5a}.oc-tt .c{color:#a78bfa}
@media(max-width:860px){.oc-kpi{grid-template-columns:1fr 1fr}.oc-pg,.oc-bars{grid-template-columns:1fr}}
@media(max-width:520px){.oc-kpi b{font-size:21px}.oc-pn{padding:14px 12px}.oc-ph h3{font-size:20px}.oc-stg{grid-template-columns:1fr}.oc-tabs{top:56px}}
"""

JS = r"""
(function(){
var tabs=document.querySelectorAll('.oc-tabs button'),pns=document.querySelectorAll('.oc-pn');
function show(k,scroll){var ok=false;tabs.forEach(function(b){var on=b.dataset.k===k;b.classList.toggle('on',on);if(on){ok=true;var bar=b.parentNode;bar.scrollLeft=b.offsetLeft-bar.clientWidth/2+b.clientWidth/2}});
 if(!ok)return;pns.forEach(function(p){p.classList.toggle('on',p.id==='c-'+k)});
 if(scroll){var t=document.getElementById('oc-cancers');if(t)window.scrollTo({top:t.getBoundingClientRect().top+window.scrollY-70,behavior:scroll==='jump'?'auto':'smooth'})}}
tabs.forEach(function(b){b.addEventListener('click',function(){show(b.dataset.k);history.replaceState(null,'','#'+b.dataset.k)})});
document.querySelectorAll('.oc-rk tbody tr').forEach(function(r){r.addEventListener('click',function(){show(r.dataset.k,true);history.replaceState(null,'','#'+r.dataset.k)})});
var h=location.hash.slice(1);if(h){show(h);window.addEventListener('load',function(){setTimeout(function(){show(h,'jump')},150)})}
window.addEventListener('hashchange',function(){var k=location.hash.slice(1);if(k)show(k,true)});
var sb=document.querySelectorAll('.oc-sort button'),tb=document.querySelector('.oc-rk tbody');
sb.forEach(function(b){b.addEventListener('click',function(){sb.forEach(function(x){x.classList.toggle('on',x===b)});
 var key=b.dataset.s,dir=key==='surv'?1:-1,rows=Array.prototype.slice.call(tb.children);
 rows.sort(function(a,c){return dir*(+a.dataset[key]-(+c.dataset[key]))});
 rows.forEach(function(r,i){r.querySelector('.n').textContent=i+1;tb.appendChild(r)})})});
})();
"""

TT = {"RECRUITING": ("招募中", "Recruiting", "r"), "NOT_YET_RECRUITING": ("尚未招募", "Not yet recruiting", ""),
      "ACTIVE_NOT_RECRUITING": ("进行中，停止招募", "Active, not recruiting", "a"), "COMPLETED": ("已完成", "Completed", "c"),
      "TERMINATED": ("已终止", "Terminated", "t"), "WITHDRAWN": ("已撤回", "Withdrawn", "t"), "UNKNOWN": ("状态未知", "Unknown", ""),
      "SUSPENDED": ("暂停", "Suspended", "t")}


def st_chip(C, s, zh):
    return f'<span class="oc-st" style="color:{COL[s]};border-color:{COL[s]}66">{C["status"][s][0 if zh else 1]}</span>'


def best(c):
    return min((p["st"] for p in c["programs"]), key=RANK.index)


def wan(v, zh):
    """People count: 万 in Chinese, k/M in English."""
    if zh:
        return f"{v / 1e4:,.1f} 万" if v < 1e6 else f"{v / 1e4:,.0f} 万"
    return f"{v / 1e6:.2f}M" if v >= 1e6 else f"{v / 1e3:,.0f}k"


def cnw(v, zh):
    """China figures are given in units of 10,000 people."""
    return wan(v * 1e4, zh)


def phase(ph, zh):
    n = [x.replace("PHASE", "") for x in ph or [] if x.startswith("PHASE")]
    return ("—" if not n else ("/".join(n) + " 期") if zh else "Phase " + "/".join(n))


def pct(v):
    return ">99%" if v >= 99 else f"{v}%"


def stocks_table(zh, rows, S):
    h = ('<div class="ut zx-tb"><table><thead><tr><th>' + T(zh, "公司", "Company") + "</th><th>" + T(zh, "股价", "Price") + "</th><th>" + T(zh, "今日", "Day")
         + "</th><th>" + T(zh, "近1月", "1M") + "</th><th>" + T(zh, "今年", "YTD") + "</th><th>" + T(zh, "近1年", "1Y") + "</th><th>"
         + T(zh, "距一年高点", "From 1Y high") + "</th><th>" + T(zh, "市值", "Mkt cap") + "</th><th>" + T(zh, "下次财报", "Next report")
         + '</th><th class="l">' + T(zh, "近一年走势", "Past year") + "</th></tr></thead><tbody>")
    for t, nz, ne, bz, be in rows:
        x = S.get(t)
        if not x:
            continue
        cap = x.get("mcap_usd")
        if not cap:
            caps = "—"
        elif zh:
            caps = f"${cap / 1e8:,.0f} 亿" if cap >= 1e9 else f"${cap / 1e8:.1f} 亿" if cap >= 1e8 else f"${cap / 1e4:,.0f} 万"
        else:
            caps = f"${cap / 1e12:.2f}T" if cap >= 1e12 else f"${cap / 1e9:,.0f}B" if cap >= 1e10 else f"${cap / 1e9:,.1f}B" if cap >= 1e9 else f"${cap / 1e6:,.0f}M"
        px = x["px"]
        h += (f'<tr><td>{esc(T(zh, nz, ne))} <span class="mut" style="font-family:\'Space Mono\',monospace;font-size:11px">{t}</span>'
              f'<small class="mm-biz">{esc(T(zh, bz, be))}</small></td><td>{f"${px:,.2f}" if px >= 1 else f"${px:.3f}"}</td>{pc(x["d1"])}{pc(x["m1"])}{pc(x["ytd"])}{pc(x["y1"])}{pc(x["dd"])}'
              f'<td>{caps}</td><td>{x.get("next") or "—"}</td><td class="sp">{spark(x["spark"], x["y1"] if x.get("y1") is not None else None)}</td></tr>')
    h += "</tbody></table></div>"
    return h + '<p class="oc-cap">' + T(zh, "Yahoo Finance 收盘价，每天自动更新。生物科技股常因一次数据公布单日涨跌几成；走势线为一年周收盘、对数刻度。",
                                       "Yahoo Finance closes, refreshed daily. Biotech shares often move by tens of percent on a single readout; sparklines are a year of weekly closes on a log scale.") + "</p>"


def program(C, p, R, zh):
    nm = esc(p.get("name_en") if (not zh and p.get("name_en")) else p["name"])
    co = esc(p.get("co_en") if (not zh and p.get("co_en")) else p["co"])
    kind = esc(p["kind_zh" if zh else "kind_en"])
    if p["st"] == "none":
        return f'<div class="w" style="--c:{COL["none"]}"><p>{esc(p["zh" if zh else "en"])}</p></div>'
    src = ""
    if p.get("url"):
        src = f'<a class="s" href="{p["url"]}" target="_blank" rel="noopener">{esc(p.get("src_en") if (not zh and p.get("src_en")) else p.get("src", ""))} ↗</a>'
    h = (f'<div class="{"w" if p.get("bars") else ""}" style="--c:{COL[p["st"]]}"><h5><span>{nm}<small>{co}{" · " + kind if kind else ""}</small></span>{st_chip(C, p["st"], zh)}</h5>'
         f'<p>{esc(p["zh" if zh else "en"])}</p>')
    if p.get("bars"):
        rows = [(T(zh, "中位总生存（月）", "Median overall survival (months)"), 13.2, 6.7), (T(zh, "中位无进展生存（月）", "Median progression-free survival (months)"), 7.2, 3.6)]
        h += '<div class="oc-bars">'
        for lab, a, b in rows:
            h += (f'<div><h6>{lab}</h6><div class="oc-b"><span>daraxonrasib</span><span class="t" style="width:{a / 14 * 80:.1f}%;background:#00dc82"><em>{a}</em></span></div>'
                  f'<div class="oc-b"><span>{T(zh, "化疗", "Chemotherapy")}</span><span class="t" style="width:{b / 14 * 80:.1f}%;background:#475569"><em>{b}</em></span></div></div>')
        h += "</div>"
    return h + src + "</div>"


def trials_table(c, R, zh):
    rows = [(t, p) for p in c["programs"] for t in p.get("trials", [])]
    if not rows:
        return ""
    h = (f'<details class="oc-tr2"><summary>{T(zh, f"登记的试验（{len(rows)} 项，状态每天从 ClinicalTrials.gov 更新）", f"Registered trials ({len(rows)}, status updated daily from ClinicalTrials.gov)")}</summary>'
         '<table class="oc-tt"><tbody>')
    for t, p in rows:
        nct, nz, ne, sz, se = t[:5]
        r = R.get(nct) or {}
        st = t[5] if len(t) > 5 else r.get("status")
        a, b, k = TT.get(st, (st or "—", st or "—", ""))
        n = r.get("n")
        ns = "—" if n is None else (f"{n:,}" + T(zh, " 人（计划）", " planned") if r.get("n_type") == "ESTIMATED" else f"{n:,}" + T(zh, " 人", " enrolled"))
        h += (f'<tr><td><a href="https://clinicaltrials.gov/study/{nct}" target="_blank" rel="noopener">{esc(T(zh, nz, ne))}</a><small>{nct}</small></td>'
              f'<td>{esc(T(zh, sz, se))}<small>{esc(p.get("name_en") if (not zh and p.get("name_en")) else p["name"])}</small></td>'
              f'<td>{phase(r.get("phases"), zh)}<small>{ns}</small></td><td class="{k}">{T(zh, a, b)}</td></tr>')
    return h + "</tbody></table></details>"


def page(lang, C, D):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = p + VAX
    R, S, O = D.get("trials") or {}, D.get("stocks") or {}, C["overall"]
    title = T(zh, "癌症疫苗", "Cancer vaccines")
    desc = T(zh, "主要癌症的死亡人数、五年生存率和几十年来的变化，按致死程度排序，以及各癌种疫苗和新药的最新试验结果：Moderna/默沙东 mRNA 疫苗、HPV 和乙肝疫苗、胰腺癌 RAS 抑制剂等。",
             "Deaths, five-year survival and decades of change for the major cancers, ranked by how deadly they are, with the latest trial results for vaccines and new drugs in each: Moderna/Merck's mRNA vaccine, HPV and hepatitis B vaccines, a RAS inhibitor for pancreatic cancer and more.")
    tf = (D.get("trials_fetched") or "")[:10] or "—"
    asof = max((x["asof"] for x in S.values()), default="—")
    meta = T(zh, f"统计：ACS 2026 · GLOBOCAN 2024 · 中国国家癌症中心 2022 · 试验状态截至 {tf} · 股价截至 {asof} · 疗效数据人工核对至 {C['updated']}",
             f"Statistics: ACS 2026 · GLOBOCAN 2024 · China NCC 2022 · trial status to {tf} · prices to {asof} · results checked to {C['updated']}")
    h = gi.shell(lang, title, desc, path).replace("</style></head>", CSS + "</style></head>")
    h += (f'<header class="hub-h">{gi.crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, title)])}'
          f'<h1>{esc(title)}</h1><div class="meta">{meta}</div></header>')
    warn = ('<div class="oc-warn"><i>!</i><div><b>' + T(zh, "仅供研究参考，不是医疗建议，也不是投资建议", "For research only: not medical advice, not investment advice")
            + "</b><p>" + T(zh, "本页整理公开的统计数据和临床试验结果，用来理解疾病负担和相关公司，不能用来做任何治疗或投资决定。除标注“已获批”的产品外，这里的疗法都还在试验阶段，试验结果也可能被后续数据推翻。患者请与主治医生讨论，或在 ClinicalTrials.gov 查找可以参加的试验。",
                            "This page collects published statistics and trial results to help understand the disease burden and the companies involved. It is not a basis for any treatment or investment decision. Apart from products marked approved, everything here is experimental, and results can be overturned by later data. Patients should talk to their oncologist or look for open trials on ClinicalTrials.gov.") + "</p></div></div>")
    h += warn

    # ---- headline numbers
    h += ('<div class="oc-kpi">'
          + f'<div><small>{T(zh, "全球每年癌症死亡", "Cancer deaths worldwide, per year")}</small><b>{wan(O["global_deaths"], zh)}</b><em>{T(zh, "新发 " + wan(O["global_cases"], zh) + " · GLOBOCAN 2024", wan(O["global_cases"], zh) + " new cases · GLOBOCAN 2024")}</em></div>'
          + f'<div><small>{T(zh, "中国癌症死亡（2022）", "Cancer deaths in China (2022)")}</small><b>{cnw(O["cn_deaths"], zh)}</b><em>{T(zh, "新发 " + cnw(O["cn_cases"], zh) + " · 国家癌症中心", cnw(O["cn_cases"], zh) + " new cases · NCC")}</em></div>'
          + f'<div><small>{T(zh, "美国五年生存率", "US five-year survival")}</small><b>{O["us_surv"][0]}<s>% → </s>{O["us_surv"][2]}<s>%</s></b><em>{T(zh, "1975–77 → 2015–21 确诊", "Diagnosed 1975–77 → 2015–21")}</em></div>'
          + f'<div><small>{T(zh, "美国癌症死亡率", "US cancer death rate")}</small><b>−{O["us_decline"]}<s>%</s></b><em>{T(zh, f"较 1991 年峰值 · 累计少死约 {O['us_averted'] * 100:.0f} 万人", f"Since the 1991 peak · about {O['us_averted']} million deaths averted")}</em></div>'
          + "</div>")

    cs = sorted(C["cancers"], key=lambda c: (c["surv"][2] is None, c["surv"][2] or 0, -((c["global"] or [1, 0])[1])))
    mx = max(c["global"][1] for c in cs if c["global"])
    dash = '<span class="oc-na">—</span>'
    nsep = T(zh, "未单列", "not reported separately")

    # ---- ranking
    h += h2(T(zh, "主要癌症有多致命", "How deadly the major cancers are"))
    h += ('<div class="oc-sort">' + T(zh, "排序：", "Sort by:")
          + f'<button type="button" class="on" data-s="surv">{T(zh, "五年生存率（低→高）", "Five-year survival (low → high)")}</button>'
          + f'<button type="button" data-s="deaths">{T(zh, "全球死亡人数", "Deaths worldwide")}</button>'
          + f'<button type="button" data-s="mi">{T(zh, "死亡/新发比", "Deaths per new case")}</button></div>')
    h += ('<div class="oc-leg"><span><i style="border:2px solid #64748b;width:6px;height:6px"></i>1975–77</span><span><i style="background:#64748b;width:6px;height:6px"></i>1995–97</span>'
          f'<span><i style="background:#00dc82"></i>2015–21</span><span>{T(zh, "（美国五年相对生存率）", "(US five-year relative survival)")}</span></div>')
    h += ('<div class="oc-rk"><table><thead><tr><th>#</th><th>' + T(zh, "癌种", "Cancer") + "</th><th>" + T(zh, "全球每年死亡", "Deaths worldwide")
          + "</th><th>" + T(zh, "死亡/新发", "Deaths per case") + "</th><th>" + T(zh, "五年生存率变化（美国）", "Five-year survival over time (US)")
          + "</th><th>" + T(zh, "近十年死亡率", "Death rate, last decade") + "</th><th>" + T(zh, "疫苗/新药进展", "Vaccines / new drugs") + "</th></tr></thead><tbody>")
    for i, c in enumerate(cs):
        gc, gd = c["global"] or (None, None)
        mi = gd / gc * 100 if gc else None
        s0, s1, s2 = c["surv"]
        a = c["aapc"]
        note = c.get("surv_note_zh" if zh else "surv_note_en")
        if s2 is None:
            sv = f'<span class="oc-na">{T(zh, "美国未公布总体生存率", "No overall US figure")}</span>'
        elif s0 is None:
            sv = (f'<div class="oc-sv"><div class="oc-trk" style="flex:1"><div class="d2" style="left:{s2}%"></div></div>'
                  f'<span><b>{s2}%</b>{f"<small>{note}</small>" if note else ""}</span></div>')
        else:
            lo, hi = min(s0, s2), max(s0, s2)
            sv = (f'<div class="oc-sv"><div class="oc-trk" style="flex:1"><div class="ln" style="left:{lo}%;width:{hi - lo}%"></div>'
                  f'<div class="d0" style="left:{s0}%"></div><div class="d1" style="left:{s1}%"></div><div class="d2" style="left:{s2}%"></div></div>'
                  f'<span>{s0}% → <b>{s2}%</b></span></div>')
        cnd = f'{T(zh, "中国每年死亡 ", "China: ")}{cnw(c["cn"][1], zh)}{T(zh, "", " deaths")}' if c["cn"] else T(zh, "中国：未单列", "China: not reported separately")
        ac = "—" if a is None else (f'<span class="oc-tr" style="color:{"#00dc82" if a < -0.5 else "#f04a5a" if a > 0.5 else "#94a3b8"}">{"+" if a > 0 else ""}{a:.1f}%{T(zh, "/年", "/yr")}</span>')
        h += (f'<tr data-k="{c["key"]}" data-surv="{999 if s2 is None else s2}" data-deaths="{gd or -1}" data-mi="{-1 if mi is None else round(mi, 1)}"><td class="n">{i + 1}</td>'
              f'<td class="c"><b>{esc(T(zh, c["zh"], c["en"]))}</b><small>{cnd}</small></td>'
              + (f'<td><span class="oc-num">{wan(gd, zh)}</span><div class="oc-bar" style="width:{gd / mx * 100:.1f}%"></div></td><td class="oc-num">{mi:.0f}%</td>' if gd else f'<td>{dash}</td><td>{dash}</td>')
              + f'<td>{sv}</td><td>{ac}</td><td>{st_chip(C, best(c), zh)}</td></tr>')
    h += "</tbody></table></div>"
    h += ('<p class="oc-cap">' + T(zh, "全球死亡和新发为 GLOBOCAN 2024 估算；“死亡/新发”是同一年死亡人数除以新发病例，粗略反映一种癌症有多难治。五年生存率是美国 SEER 数据（ACS 2026，表 6），中国整体五年生存率明显更低。近十年死亡率为美国 2014–2023 年年均变化（ACS 2026，表 8），报告未单列的癌种留空。中国死亡人数来自国家癌症中心 2022 年数据。鼻咽癌、胆囊癌和间皮瘤的分期生存率取自美国癌症协会各癌种页面，骨癌取自 SEER；骨癌没有全球数据，鼻咽癌和胆囊癌没有美国总体生存率，排在最后。点击任一行查看该癌种的疫苗进展。",
                                  "World deaths and new cases are GLOBOCAN 2024 estimates; 'deaths per case' divides one by the other as a rough gauge of how hard a cancer is to treat. Five-year survival is US SEER data (ACS 2026, Table 6); survival in China is markedly lower. The last-decade death rate is the US average annual change for 2014–2023 (ACS 2026, Table 8), blank where the report does not break it out. China deaths are from the National Cancer Center's 2022 data. Stage survival for nasopharyngeal, gallbladder and mesothelioma comes from the ACS pages for each cancer, and bone from SEER; bone has no world figure, and nasopharyngeal and gallbladder have no overall US survival, so they sit at the bottom. Click a row for that cancer's vaccine progress.") + "</p>")

    # ---- per-cancer tabs
    h += f'<div id="oc-cancers"></div>' + h2(T(zh, "各癌种：疫苗和新药进展", "Cancer by cancer: vaccines and new drugs"))
    h += '<p class="oc-cap" style="margin:-4px 2px 10px">' + T(zh, "每个项目只写最新的一次结果：已经有三期数据的，不再列早期试验。", "Each program shows only its latest result: where there are phase 3 data, earlier trials are not repeated.") + "</p>"
    h += '<div class="oc-tabs" role="tablist">' + "".join(
        f'<button type="button" role="tab" data-k="{c["key"]}" class="{"on" if j == 0 else ""}"><i style="background:{COL[best(c)]}"></i>{esc(T(zh, c["zh"], c["en"]))}</button>'
        for j, c in enumerate(cs)) + "</div>"
    for j, c in enumerate(cs):
        gc, gd = c["global"] or (None, None)
        uc, ud = c["us"] or (None, None)
        s0, s1, s2 = c["surv"]
        sub = (T(zh, f"全球每年新发 {wan(gc, zh)}，死亡 {wan(gd, zh)}", f"{wan(gc, zh)} new cases and {wan(gd, zh)} deaths a year worldwide") if gc
               else T(zh, f"美国 2026 年预计新发 {uc:,}，死亡 {ud:,}", f"US 2026 estimate: {uc:,} new cases, {ud:,} deaths"))
        note = c.get("surv_note_zh" if zh else "surv_note_en")
        h += (f'<section class="oc-pn{" on" if j == 0 else ""}" id="c-{c["key"]}" role="tabpanel"><div class="oc-ph"><h3>{esc(T(zh, c["zh"], c["en"]))}'
              f'<small>{sub}</small></h3><div class="oc-big">'
              f'<div><small>{T(zh, "五年生存率（美国）", "Five-year survival (US)")}{f" · {note}" if note else ""}</small>'
              + (f'<b class="{"r" if s2 < 40 else "g" if s2 >= 75 else ""}">{s2}%</b>' if s2 is not None else f'<b class="na">—</b>') + '</div>'
              + (f'<div><small>{T(zh, "1975–77 时", "In 1975–77")}</small><b>{s0}%</b></div>' if s0 is not None else
                 f'<div><small>{T(zh, "全球死亡/新发", "Deaths per case, world")}</small><b>{gd / gc * 100:.0f}%</b></div>' if gc else "")
              + f'<div><small>{T(zh, "中国每年死亡", "Deaths in China")}</small><b{"" if c["cn"] else " class=na"}>{cnw(c["cn"][1], zh) if c["cn"] else nsep}</b></div>'
              + (f'<div><small>{T(zh, "美国 2026 年预计死亡", "US deaths, 2026 est.")}</small><b>{ud:,}</b></div>' if ud else
                 f'<div><small>{T(zh, "全球每年死亡", "Deaths worldwide")}</small><b>{wan(gd, zh)}</b></div>')
              + '</div></div>')
        h += f'<p class="oc-txt">{esc(c["trend_zh" if zh else "trend_en"])}</p>'
        if c.get("stage"):
            lab = [T(zh, "局部期", "Localised"), T(zh, "区域转移", "Regional"), T(zh, "远处转移", "Distant")]
            h += f'<div class="oc-h4">{T(zh, "按确诊时分期的五年生存率（美国 2015–21 确诊）", "Five-year survival by stage at diagnosis (US, 2015–21)")}</div><div class="oc-stg">'
            for l, v in zip(lab, c["stage"]):
                h += f'<div>{l}<b>{pct(v)}</b><span><i style="width:{min(v, 100)}%;background:{"#00dc82" if v >= 60 else "#f0a050" if v >= 25 else "#f04a5a"}"></i></span></div>'
            h += "</div>"
        h += f'<div class="oc-h4">{T(zh, "疫苗和新药", "Vaccines and new drugs")}</div><div class="oc-pg">'
        h += "".join(program(C, pr, R, zh) for pr in sorted(c["programs"], key=lambda q: RANK.index(q["st"])))
        h += "</div>" + trials_table(c, R, zh) + "</section>"

    # ---- stocks, news, sources
    h += h2(T(zh, "相关公司股价", "The companies' shares"))
    h += stocks_table(zh, C["stocks"], S)
    h += h2(T(zh, "大事记", "Timeline"))
    h += '<ul class="mm-news">' + "".join(
        f'<li><time>{esc(n["date"])}</time>{esc(n["zh"] if zh else n["en"])}<a href="{n["url"]}" target="_blank" rel="noopener">{esc(n["src"])} ↗</a></li>'
        for n in C["news"]) + "</ul>"
    h += h2(T(zh, "数据来源", "Sources"))
    h += '<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in C["sources"]) + "</ul>"
    h += ('<p class="tdisc">' + T(zh, "风险比（HR）小于 1 表示试验组风险更低，例如 HR 0.58 即风险降低 42%。五年相对生存率是与同龄普通人群相比的生存比例。试验状态、期别和入组人数每天从 ClinicalTrials.gov 读取；疗效数字来自公司公告、学术会议和期刊论文，逐条注明出处。本页仅供研究参考，不是医疗建议，也不构成投资建议。",
                                  "A hazard ratio (HR) below 1 means lower risk in the treatment arm: HR 0.58 is a 42% reduction. Five-year relative survival compares patients with people of the same age in the general population. Trial status, phase and enrolment are read daily from ClinicalTrials.gov; efficacy figures come from company releases, meetings and journals, each linked. For research only; not medical or investment advice.") + "</p></div>")
    h += seo.related(h, lang)
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
                           "url": "https://zxcapitalgroup.com" + path, "dateModified": datetime.date.today().isoformat(),
                           "author": {"@type": "Organization", "name": "ZX Capital"}})
    g.page(path.lstrip("/") + "index.html", h.replace("</body>", f"<script>{JS}</script></body>"))
    return path


def redirect_stub(lang):
    """The old pancreatic page now lives in the pancreatic tab."""
    zh = lang == "zh"
    p = "/zh" if zh else ""
    to = f"{p}{VAX}#pancreas"
    html = (f'<!doctype html><html lang="{"zh" if zh else "en"}"><head><meta charset="utf-8">'
            f'<title>{T(zh, "胰腺癌 → 癌症疫苗", "Pancreatic cancer → Cancer vaccines")} | ZX Capital</title>'
            f'<link rel="canonical" href="https://zxcapitalgroup.com{p}{VAX}"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0;url={to}"><script>location.replace("{to}")</script></head>'
            f'<body><p><a href="{to}">{T(zh, "胰腺癌内容已并入“癌症疫苗”页面", "Pancreatic cancer has moved to the Cancer vaccines page")}</a></p></body></html>')
    out = os.path.join(ROOT, (p + OLD_PAN).lstrip("/"), "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return p + OLD_PAN


def main():
    g.OUT = ROOT
    C = json.load(open(os.path.join(ROOT, "content", "oncology.json"), encoding="utf-8"))
    D = json.load(open(os.path.join(ROOT, "data", "oncology.json"), encoding="utf-8"))
    out = []
    for lang in ("en", "zh"):
        out += [page(lang, C, D), redirect_stub(lang)]
    print("wrote", *out)


if __name__ == "__main__":
    main()
