"""Oncology pages of the industry section ("肿瘤新药"):

    /industry/cancer-vaccine/     personalised cancer vaccines, Moderna/Merck's
                                  intismeran first, cancer by cancer
    /industry/pancreatic-cancer/  Revolution Medicines' daraxonrasib and the
                                  vaccines being tried in pancreatic cancer
    (+ /zh/ for both)

    python scripts/gen_industry_onco.py

Reads content/oncology.json (hand-kept results, settings, news and sources,
each with a link) and data/oncology.json (update_oncology.py: trial status,
phase, enrolment and dates from ClinicalTrials.gov, share prices from Yahoo).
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
h2, kpis, pc, spark = gi.h2, gi.kpis, gi.pc, gi.spark

VAX, PAN = "/industry/cancer-vaccine/", "/industry/pancreatic-cancer/"

CSS = """
.on-warn{background:#0b0f16;border:1px solid rgba(240,160,80,.45);border-left:3px solid #f0a050;border-radius:12px;padding:12px 16px;margin:4px 0 18px;font-size:13px;line-height:1.8;color:#94a3b8}
.on-warn b{color:#f0a050}
.on-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin:6px 0 16px}
.on-c{background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:13px 15px;display:flex;flex-direction:column;gap:7px}
.on-c h3{margin:0;font-size:16px;color:#f1f5f9;display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.on-c h3 small{font-size:11.5px;color:#64748b;font-weight:500;white-space:nowrap}
.on-c p{margin:0;font-size:12.5px;line-height:1.7;color:#94a3b8}
.on-c .tg{display:flex;flex-wrap:wrap;gap:5px}
.on-g{display:inline-block;font-size:11px;padding:1px 7px;border-radius:6px;white-space:nowrap;border:1px solid #334155;color:#94a3b8;line-height:18px}
.on-g.pos{border-color:#00dc82;color:#00dc82}.on-g.neg{border-color:#f04a5a;color:#f04a5a}.on-g.early{border-color:#f0a050;color:#f0a050}.on-g.stop{border-color:#64748b;color:#64748b}
.on-st{font-size:12px;white-space:nowrap}.on-st.r{color:#00dc82}.on-st.a{color:#60a5fa}.on-st.t{color:#f04a5a}.on-st.c{color:#a78bfa}.on-st.n{color:#94a3b8}
.on-tb td{vertical-align:top}
.on-tb td small{display:block;color:#64748b;font-size:11px;font-weight:400;margin-top:2px}
.on-tb td.nm{font-family:inherit;text-align:left;white-space:nowrap}
.on-tb td.nm a{color:#e2e8f0;font-weight:600;border-bottom:1px dashed #334155}.on-tb td.nm a:hover{color:#00dc82}
.on-tb td.nm small,.on-tb td.tx small{display:block;color:#64748b;font-size:11px;font-weight:400;margin-top:2px}
.on-tb td.tx{font-family:inherit;text-align:left;color:#94a3b8;white-space:normal;min-width:260px;line-height:1.7;font-size:12.5px}
.on-tb td.tx a{color:#64748b;font-size:11.5px;white-space:nowrap}
.on-tb td.ce{font-family:inherit;text-align:left;white-space:normal;min-width:120px;color:#cbd5e1;font-size:12.5px}
.on-tb td.ce small{display:block;color:#64748b;font-size:11px}
.on-ex{list-style:none;counter-reset:s;margin:6px 0 16px;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.on-ex li{counter-increment:s;background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:12px 14px;font-size:12.5px;line-height:1.75;color:#94a3b8}
.on-ex li:before{content:counter(s);display:inline-flex;width:22px;height:22px;border-radius:50%;align-items:center;justify-content:center;background:rgba(0,220,130,.12);color:#00dc82;font-weight:700;font-size:12px;margin-bottom:6px}
.on-ex li b{display:block;color:#e2e8f0;font-size:13.5px;margin-bottom:2px}
.on-bars{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:4px 0 6px}
.on-bars h4{margin:0 0 8px;font-size:13px;color:#cbd5e1;font-weight:600}
.on-bar{display:grid;grid-template-columns:96px 1fr;align-items:center;gap:10px;margin:7px 0;font-size:12.5px;color:#94a3b8}
.on-bar span.t{height:22px;border-radius:0 4px 4px 0;position:relative;min-width:2px}
.on-bar span.t em{position:absolute;left:calc(100% + 8px);top:0;line-height:22px;font-style:normal;font-family:'Space Mono',monospace;color:#e2e8f0;font-size:12.5px;white-space:nowrap}
.on-bar .d{background:#00dc82}.on-bar .c{background:#475569}
.on-next{margin:6px 0 16px;padding-left:20px;color:#94a3b8;font-size:13.5px;line-height:1.85}
.on-next li{margin:4px 0}
.on-x{display:flex;gap:14px;align-items:center;background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:14px 18px;margin:28px 0 8px;transition:border-color .2s}
.on-x:hover{border-color:#00dc82}.on-x b{color:#f1f5f9;font-size:15px;display:block;margin-bottom:2px}.on-x span{color:#94a3b8;font-size:13px;line-height:1.7}
.on-x i{font-style:normal;color:#00dc82;font-size:20px;margin-left:auto}
@media(max-width:860px){.on-ex{grid-template-columns:1fr 1fr}.on-bars{grid-template-columns:1fr}}
@media(max-width:520px){.on-ex{grid-template-columns:1fr}.on-bar{grid-template-columns:80px 1fr}}
"""

STATUS = {
    "RECRUITING": ("招募中", "Recruiting", "r"),
    "NOT_YET_RECRUITING": ("尚未开始招募", "Not yet recruiting", "n"),
    "ACTIVE_NOT_RECRUITING": ("进行中，已停止招募", "Active, not recruiting", "a"),
    "ENROLLING_BY_INVITATION": ("受邀入组", "Enrolling by invitation", "r"),
    "COMPLETED": ("已完成", "Completed", "c"),
    "TERMINATED": ("已终止", "Terminated", "t"),
    "SUSPENDED": ("暂停", "Suspended", "t"),
    "WITHDRAWN": ("已撤回", "Withdrawn", "t"),
    "APPROVED_FOR_MARKETING": ("已批准上市", "Approved for marketing", "c"),
}
GRADE = {"pos": ("达到主要终点", "Met primary endpoint"), "early": ("早期信号", "Early signal"),
         "neg": ("未达终点 / 不利", "Missed / unfavourable"), "stop": ("已终止", "Stopped")}
GORDER = ["pos", "early", "neg", "stop"]


def phase(ph, zh):
    n = [x.replace("PHASE", "") for x in ph or [] if x.startswith("PHASE")]
    if not n:
        return "—"
    return ("/".join(n) + " 期") if zh else ("Phase " + "/".join(n))


def ymd(s, zh):
    if not s:
        return "—"
    p = s.split("-")
    if zh:
        return f"{p[0]}年{int(p[1])}月" if len(p) >= 2 else f"{p[0]}年"
    return s[:7]


def status(tr, R, zh):
    st = tr.get("status") or (R or {}).get("status")
    a, b, c = STATUS.get(st, (st or "—", st or "—", "n"))
    note = ""
    if tr.get("status") and R and R.get("status") != tr["status"]:
        note = T(zh, "<small>公司已宣布，登记尚未更新</small>", "<small>Announced; registry not yet updated</small>")
    return f'<span class="on-st {c}">{T(zh, a, b)}</span>{note}'


def grade_tag(g_, zh):
    if not g_:
        return ""
    return f'<span class="on-g {g_}">{T(zh, *GRADE[g_])}</span>'


def enrol(R, zh):
    if not R or R.get("n") is None:
        return "—"
    est = R.get("n_type") == "ESTIMATED"
    return f'{R["n"]:,}' + (T(zh, "<small>计划</small>", "<small>planned</small>") if est else T(zh, "<small>实际</small>", "<small>actual</small>"))


def ct(nct):
    return f"https://clinicaltrials.gov/study/{nct}"


def result_cell(tr, zh):
    r = tr.get("result_zh" if zh else "result_en")
    if not r:
        return f'<td class="tx mut">{T(zh, "尚未公布疗效数据", "No efficacy data yet")}</td>'
    src = f' <a href="{tr["url"]}" target="_blank" rel="noopener">{esc(tr.get("src", T(zh, "来源", "source")))} ↗</a>' if tr.get("url") else ""
    return f'<td class="tx">{grade_tag(tr.get("grade"), zh)} {esc(r)}{src}</td>'


def header(zh, p, path, title, lede, meta, short):
    h = gi.shell("zh" if zh else "en", short, lede, path).replace("</style></head>", CSS + "</style></head>")
    h += (f'<header class="hub-h">{gi.crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, short)])}'
          f'<h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')
    h += ('<div class="on-warn">' + T(zh, "<b>不是医疗建议。</b>本页整理已公开的临床试验结果，用来理解相关公司和行业，不能用来做治疗决定。除特别注明已获批的药物外，这里的疗法都还在试验阶段。患者请与主治医生讨论，或在 ClinicalTrials.gov 查找可以参加的试验。",
                                      "<b>Not medical advice.</b> This page collects published trial results to help understand the companies and the field; it is not a basis for treatment decisions. Apart from drugs marked as approved, everything here is still experimental. Patients should talk to their oncologist or look for open trials on ClinicalTrials.gov.") + "</div>")
    return h


def meta_line(zh, D, C):
    tf = (D.get("trials_fetched") or "")[:10] or "—"
    asof = max((x["asof"] for x in (D.get("stocks") or {}).values()), default="—")
    return T(zh, f"<b>试验状态截至 {tf}</b>（ClinicalTrials.gov）· 股价截至 {asof} · 疗效数据人工整理截至 {C['updated']} · 每天自动更新",
             f"<b>Trial status to {tf}</b> (ClinicalTrials.gov) · prices to {asof} · efficacy data hand-checked to {C['updated']} · refreshed daily")


def stocks_table(zh, p, rows, S):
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
        pxs = f"${px:,.2f}" if px >= 1 else f"${px:.3f}"
        h += (f'<tr><td>{esc(T(zh, nz, ne))} <span class="mut" style="font-family:\'Space Mono\',monospace;font-size:11px">{t}</span>'
              f'<small class="mm-biz">{esc(T(zh, bz, be))}</small></td><td>{pxs}</td>{pc(x["d1"])}{pc(x["m1"])}{pc(x["ytd"])}{pc(x["y1"])}{pc(x["dd"])}'
              f'<td>{caps}</td><td>{x.get("next") or "—"}</td><td class="sp">{spark(x["spark"], x["y1"] if x.get("y1") is not None else None)}</td></tr>')
    h += "</tbody></table></div>"
    h += '<p class="tcap">' + T(zh, "Yahoo Finance 收盘价，每天自动更新。生物科技股常因单次数据公布单日涨跌几成，走势线为一年周收盘、对数刻度。财报日期以公司公告为准。",
                                "Yahoo Finance closes, refreshed daily. Biotech shares often move by tens of percent on a single data readout; the sparkline is a year of weekly closes on a log scale. Report dates are as the companies announce them.") + "</p>"
    return h


def news(zh, items):
    h = '<ul class="mm-news">'
    for n in items:
        h += (f'<li><time>{esc(n["date"])}</time>{esc(n["zh"] if zh else n["en"])}'
              f'<a href="{n["url"]}" target="_blank" rel="noopener">{esc(n["src"])} ↗</a></li>')
    return h + "</ul>"


def sources(zh, src, extra):
    h = h2(T(zh, "数据来源", "Sources"))
    h += '<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in src) + "</ul>"
    h += ('<p class="tdisc">' + extra + T(zh, "试验状态、期别、入组人数和日期每天从 ClinicalTrials.gov 读取；疗效数字来自公司公告、学术会议和期刊论文，逐条注明出处。风险比（HR）小于 1 表示试验组的风险更低，例如 HR 0.58 即风险降低 42%。本页仅供研究参考，不是医疗建议，也不构成投资建议。",
                                          "Trial status, phase, enrolment and dates are read daily from ClinicalTrials.gov; efficacy numbers come from company releases, meetings and journals, each linked. A hazard ratio (HR) below 1 means lower risk in the treatment arm: HR 0.58 is a 42% reduction. For research only; not medical or investment advice.") + "</p></div>")
    return h


def close(h, zh, path, title, lede):
    lang = "zh" if zh else "en"
    h += seo.related(h, lang)
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": lede,
                           "url": "https://zxcapitalgroup.com" + path, "dateModified": datetime.date.today().isoformat(),
                           "author": {"@type": "Organization", "name": "ZX Capital"}})
    g.page(path.lstrip("/") + "index.html", h)
    return path


def trial_rows(zh, trials, R, drugs, first_col):
    h = ""
    for tr in trials:
        r = R.get(tr["nct"]) or {}
        nm = tr.get("name_en") if (not zh and tr.get("name_en")) else tr["name"]
        d = drugs[tr["drug"]]
        h += (f'<tr><td class="nm"><a href="{ct(tr["nct"])}" target="_blank" rel="noopener">{esc(nm)}</a><small>{tr["nct"]}</small></td>'
              + first_col(tr, d)
              + f'<td>{phase(r.get("phases"), zh)}</td><td>{enrol(r, zh)}</td><td class="ce">{status(tr, r, zh)}'
              + (f'<small>{T(zh, "主要完成", "Primary completion")} {ymd(r.get("pcd"), zh)}{T(zh, "（预计）", " (est.)") if r.get("pcd_type") == "ESTIMATED" else ""}</small>' if r.get("pcd") else "")
              + "</td>" + result_cell(tr, zh) + "</tr>")
    return h


def stock_lead(zh, S, t, nz, ne):
    x = S.get(t)
    if not x or x.get("ytd") is None:
        return ""
    up = x["ytd"] >= 0
    return T(zh, f"{nz}今年以来{'上涨' if up else '下跌'} {abs(x['ytd']):.0f}%，一年高点在 {x['hi_date']}（${x['hi']:,.2f}），目前比高点{'低' if x['dd'] < 0 else '高'} {abs(x['dd']):.0f}%。",
             f"{ne} is {'up' if up else 'down'} {abs(x['ytd']):.0f}% this year; its one-year high was ${x['hi']:,.2f} on {x['hi_date']}, and it is now {abs(x['dd']):.0f}% {'below' if x['dd'] < 0 else 'above'} that.")


# ---------------------------------------------------------------- cancer vaccine
def vaccine_page(lang, C, D):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = p + VAX
    V, R, S = C["vaccine"], D.get("trials") or {}, D.get("stocks") or {}
    short = T(zh, "癌症疫苗", "Cancer vaccines")
    title = T(zh, "癌症疫苗：Moderna 的个体化 mRNA 疫苗在各类癌症里的进展", "Cancer vaccines: how Moderna's personalised mRNA vaccine is doing, cancer by cancer")
    lede = T(zh, "以 Moderna 和默沙东的 intismeran autogene 为主线，逐个癌种整理个体化癌症疫苗的试验结果和进度，同时对照 BioNTech 和 Elicio 的同类疫苗，以及相关公司股价。",
             "Following Moderna and Merck's intismeran autogene cancer by cancer, with trial results and progress for personalised cancer vaccines, BioNTech's and Elicio's rival vaccines alongside, and the companies' share prices.")
    h = header(zh, p, path, title, lede, meta_line(zh, D, C), short)

    it = [t for t in V["trials"] if t["drug"] == "intismeran"]
    p3 = [t for t in it if "PHASE3" in ((R.get(t["nct"]) or {}).get("phases") or [])]
    kinds = {t["group"] for t in it}
    mx = S.get("MRNA") or {}
    h += kpis([
        (T(zh, "黑色素瘤三期 · 复发或死亡风险", "Melanoma phase 3 · recurrence or death"), "−42%", "HR 0.58 · INTerpath-001", ""),
        (T(zh, "本页跟踪的 intismeran 试验", "intismeran trials tracked here"), str(len(it)), T(zh, f"其中三期 {len(p3)} 项", f"{len(p3)} in phase 3"), ""),
        (T(zh, "覆盖癌种", "Cancer types"), str(len(kinds)), T(zh, "黑色素瘤以外尚无三期结果", "No phase 3 result outside melanoma yet"), ""),
        (T(zh, "Moderna 今年以来", "Moderna this year"), (f"{'+' if mx.get('ytd', 0) >= 0 else ''}{mx['ytd']:.0f}%" if mx.get("ytd") is not None else "—"),
         T(zh, f"收盘 ${mx['px']:,.2f} · {mx['asof']}", f"Close ${mx['px']:,.2f} · {mx['asof']}") if mx else "", "up" if mx.get("ytd", 0) >= 0 else "dn"),
    ])

    # ---- how it works
    h += h2(T(zh, "个体化癌症疫苗怎么做", "How a personalised cancer vaccine is made"),
            T(zh, "和预防传染病的疫苗不同，它是给已经确诊、做完手术的患者用的治疗手段，目标是防止复发。", "Unlike vaccines against infections, it is a treatment for patients already diagnosed and operated on, meant to stop the cancer coming back."))
    steps = [
        (T(zh, "测序", "Sequence"), T(zh, "手术切下的肿瘤和一管血分别做基因测序，比对出只在肿瘤里出现的突变。", "The removed tumour and a blood sample are both sequenced to find mutations present only in the tumour.")),
        (T(zh, "挑新抗原", "Pick neoantigens"), T(zh, "算法从这些突变里挑出最可能被免疫系统认出来的片段，intismeran 每人最多 34 个。", "An algorithm picks the fragments the immune system is most likely to recognise; up to 34 per patient for intismeran.")),
        (T(zh, "做成 mRNA", "Make the mRNA"), T(zh, "把这些片段编码进一条 mRNA，按这一位患者单独生产，别人不能用。", "The fragments are encoded into one mRNA strand, made for that patient alone.")),
        (T(zh, "配合免疫药", "Pair with a checkpoint drug"), T(zh, "疫苗教会 T 细胞认出癌细胞，Keytruda 这类 PD-1 抑制剂松开免疫系统的刹车，两者一起用。", "The vaccine trains T cells to spot the cancer, and a PD-1 drug such as Keytruda takes the brakes off the immune system; they are given together.")),
    ]
    h += '<ol class="on-ex">' + "".join(f"<li><b>{a}</b>{b}</li>" for a, b in steps) + "</ol>"
    h += '<p class="mm-lead">' + T(zh, "它先在黑色素瘤里成功，原因不难理解：黑色素瘤的突变多、可选的新抗原多，而且本来就对免疫治疗敏感。肺癌、肾癌、膀胱癌的突变少一些，胰腺癌更少，所以每个癌种都要单独做试验，一个癌种的结果不能直接套到另一个上。",
                                   "It worked first in melanoma for a simple reason: melanoma carries many mutations, so there are many neoantigens to choose from, and it already responds to immunotherapy. Lung, kidney and bladder tumours carry fewer, pancreatic tumours fewer still, so every cancer needs its own trial and one result cannot be carried over to another.") + "</p>"

    # ---- cancer by cancer
    h += h2(T(zh, "各癌种一览", "Cancer by cancer"),
            T(zh, "每张卡片汇总该癌种的所有疫苗试验：登记了几项、最高到了几期、已经公布的结果是好是坏。", "Each card sums up every vaccine trial in that cancer: how many are registered, the furthest phase reached, and whether published results were good or bad."))
    h += '<div class="on-grid">'
    for gk, gz, ge in V["groups"]:
        ts = [t for t in V["trials"] if t["group"] == gk]
        if not ts:
            continue
        top = max((int(x.replace("PHASE", "")) for t in ts for x in (R.get(t["nct"]) or {}).get("phases") or [] if x.startswith("PHASE")), default=0)
        gs = [x for x in GORDER if any(t.get("grade") == x for t in ts)]
        tags = "".join(grade_tag(x, zh) for x in gs) or f'<span class="on-g">{T(zh, "尚无结果", "No results yet")}</span>'
        drugs = sorted({V["drugs"][t["drug"]]["co_zh" if zh else "co_en"] for t in ts})
        best = next((t for x in GORDER for t in ts if t.get("grade") == x), None)
        line = (best.get("result_zh" if zh else "result_en") or "").split("。")[0].split(". ")[0] if best else ""
        line = (line + ("。" if zh else ".")) if line else T(zh, "试验进行中，尚未公布疗效。", "Trials under way; no efficacy reported yet.")
        h += (f'<div class="on-c"><h3>{T(zh, gz, ge)}<small>{T(zh, f"{len(ts)} 项试验 · 最高 {top} 期", f"{len(ts)} trial{'s' if len(ts) > 1 else ''} · up to phase {top}")}</small></h3>'
              f'<div class="tg">{tags}</div><p>{esc(line)}</p><p class="mut" style="font-size:11.5px;color:#64748b">{esc(" · ".join(drugs))}</p></div>')
    h += "</div>"

    # ---- trial table
    h += h2(T(zh, "全部试验", "Every trial"),
            T(zh, "状态、期别、入组人数和主要完成日每天从 ClinicalTrials.gov 读取；点试验名可以看登记原文。", "Status, phase, enrolment and primary completion date are read from ClinicalTrials.gov every day; click a trial for its registry entry."))
    h += ('<div class="ut zx-tb on-tb"><table><thead><tr><th>' + T(zh, "试验", "Trial") + '</th><th class="l">' + T(zh, "癌种 / 用法", "Cancer / setting")
          + "</th><th>" + T(zh, "期别", "Phase") + "</th><th>" + T(zh, "入组", "Patients") + '</th><th class="l">' + T(zh, "状态", "Status")
          + '</th><th class="l">' + T(zh, "结果", "Result") + "</th></tr></thead><tbody>")
    for dk in ("intismeran", "cevumeran", "eli002"):
        d = V["drugs"][dk]
        ts = [t for t in V["trials"] if t["drug"] == dk]
        h += f'<tr class="gp"><td colspan="6">{esc(d["zh" if zh else "en"])} · {esc(d["co_zh" if zh else "co_en"])} — {esc(d["what_zh" if zh else "what_en"])}</td></tr>'
        h += trial_rows(zh, ts, R, V["drugs"], lambda tr, d: f'<td class="ce">{esc(T(zh, tr["cancer_zh"], tr["cancer_en"]))}<small>{esc(T(zh, tr["setting_zh"], tr["setting_en"]))}</small></td>')
    h += "</tbody></table></div>"
    h += '<p class="tcap">' + T(zh, "“主要完成”是登记的主要终点数据收集完成日期，公司可以在此之前按预设的中期分析公布结果，INTerpath-001 就是这样。",
                                "'Primary completion' is when the registry says primary-endpoint data collection ends; companies can report earlier at a prespecified interim analysis, as INTerpath-001 did.") + "</p>"

    # ---- stocks
    h += h2(T(zh, "相关公司股价", "The companies' shares"))
    h += '<p class="mm-lead">' + stock_lead(zh, S, "MRNA", "Moderna ", "Moderna") + " " + stock_lead(zh, S, "BNTX", "BioNTech ", "BioNTech") + "</p>"
    h += stocks_table(zh, p, V["stocks"], S)

    # ---- news + next
    h += h2(T(zh, "大事记", "Timeline"))
    h += news(zh, V["news"])
    h += h2(T(zh, "接下来看什么", "What to watch"))
    h += '<ul class="on-next">' + "".join(f"<li>{esc(x)}</li>" for x in V["next_zh" if zh else "next_en"]) + "</ul>"

    h += (f'<a class="on-x" href="{p}{PAN}"><div><b>{T(zh, "胰腺癌：疫苗以外的突破", "Pancreatic cancer: the breakthrough that is not a vaccine")}</b>'
          f'<span>{T(zh, "Revolution Medicines 的口服 RAS 抑制剂 daraxonrasib 让二线胰腺癌的中位生存几乎翻倍，2026 年 8 月获 FDA 批准。疫苗在胰腺癌里的进展也放在那一页。", "Revolution Medicines' oral RAS inhibitor daraxonrasib nearly doubled median survival in second-line pancreatic cancer and won FDA approval in August 2026. Vaccine progress in pancreatic cancer is on that page too.")}</span></div><i>→</i></a>')
    h += sources(zh, V["sources"], "")
    return close(h, zh, path, title, lede)


# ---------------------------------------------------------------- pancreatic cancer
def bars(zh):
    rows = [(T(zh, "中位总生存", "Median overall survival"), 13.2, 6.7), (T(zh, "中位无进展生存", "Median progression-free survival"), 7.2, 3.6)]
    mx = 14.0
    h = '<div class="uch"><h4>' + T(zh, "RASolute 302：daraxonrasib 对比化疗（月）", "RASolute 302: daraxonrasib vs chemotherapy (months)") + "</h4>"
    h += '<p class="tcap">' + T(zh, "既往治疗过的转移性胰腺导管腺癌，500 人随机开放标签三期，全部患者。", "Previously treated metastatic pancreatic ductal adenocarcinoma; 500-patient randomised open-label phase 3, all patients.") + "</p>"
    h += gi.lg([("c1", "daraxonrasib"), ("c5", T(zh, "化疗", "Chemotherapy"))]).replace('class="c5"', 'class="c5" style="background:#475569"').replace('class="c1"', 'class="c1" style="background:#00dc82"')
    h += '<div class="on-bars">'
    for lab, a, b in rows:
        h += (f'<div><h4>{lab}</h4>'
              f'<div class="on-bar" title="daraxonrasib {a}"><span>daraxonrasib</span><span class="t d" style="width:{a / mx * 82:.1f}%"><em>{a}</em></span></div>'
              f'<div class="on-bar" title="{T(zh, "化疗", "Chemotherapy")} {b}"><span>{T(zh, "化疗", "Chemotherapy")}</span><span class="t c" style="width:{b / mx * 82:.1f}%"><em>{b}</em></span></div></div>')
    h += "</div></div>"
    return h


def pancreatic_page(lang, C, D):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = p + PAN
    P, V, R, S = C["pancreatic"], C["vaccine"], D.get("trials") or {}, D.get("stocks") or {}
    short = T(zh, "胰腺癌", "Pancreatic cancer")
    title = T(zh, "胰腺癌：Revolution Medicines 的 RAS 抑制剂，以及疫苗的尝试", "Pancreatic cancer: Revolution Medicines' RAS inhibitor, and the vaccine attempts")
    lede = T(zh, "2026 年胰腺癌最大的进展不是疫苗，而是一种口服靶向药：Revolution Medicines 的 daraxonrasib 直接关掉驱动肿瘤生长的 RAS 蛋白，让二线患者的中位生存几乎翻倍。本页跟踪它的试验、获批进度和股价，并对照胰腺癌疫苗的结果。",
             "Pancreatic cancer's biggest advance of 2026 is not a vaccine but an oral targeted drug: Revolution Medicines' daraxonrasib switches off the RAS protein that drives the tumour and nearly doubled median survival in second-line patients. This page tracks its trials, approvals and share price, alongside the results for pancreatic cancer vaccines.")
    h = header(zh, p, path, title, lede, meta_line(zh, D, C), short)
    rx = S.get("RVMD") or {}
    h += kpis([
        (T(zh, "中位总生存", "Median overall survival"), T(zh, "13.2 月", "13.2 mo"), T(zh, "化疗 6.7 月", "Chemo 6.7 mo"), ""),
        (T(zh, "死亡风险", "Risk of death"), "−60%", "HR 0.40 · RASolute 302", ""),
        (T(zh, "FDA 批准", "FDA approval"), "2026-08-26", T(zh, "比审评期限早约半年", "About six months early"), ""),
        (T(zh, "RVMD 今年以来", "RVMD this year"), (f"{'+' if rx.get('ytd', 0) >= 0 else ''}{rx['ytd']:.0f}%" if rx.get("ytd") is not None else "—"),
         T(zh, f"收盘 ${rx['px']:,.2f} · {rx['asof']}", f"Close ${rx['px']:,.2f} · {rx['asof']}") if rx else "", "up" if rx.get("ytd", 0) >= 0 else "dn"),
    ])

    h += h2(T(zh, "为什么是 RAS", "Why RAS"))
    h += '<p class="mm-lead">' + T(zh, "超过九成的胰腺导管腺癌带有 KRAS 基因突变。RAS 蛋白像细胞里的生长开关，突变后一直卡在“开”的位置。它表面光滑、缺少药物能结合的口袋，几十年里被认为“无法成药”。早几年获批的 KRAS 药只针对 G12C 一种突变，而这种突变在胰腺癌里很少见。",
                                   "More than nine in ten pancreatic ductal adenocarcinomas carry a KRAS mutation. RAS proteins act as growth switches inside the cell, and a mutation jams them in the 'on' position. Smooth and lacking pockets for a drug to grip, RAS was called 'undruggable' for decades. The first KRAS drugs, approved a few years ago, hit only the G12C mutation, which is rare in pancreatic cancer.") + "</p>"
    h += '<p class="mm-lead">' + T(zh, "daraxonrasib 换了一个思路：它先和细胞里的一种伴侣蛋白结合，再一起卡住处于“开”状态的 RAS，而且不挑突变类型，G12D、G12V、G12R 等常见突变都能覆盖。它是每天口服的药片，不是疫苗；疫苗是训练免疫系统去找癌细胞，两者原理完全不同，但在胰腺癌里都在往更早期的患者推进。",
                                   "Daraxonrasib takes another route: it first binds a helper protein inside the cell, and the pair then clamps RAS in its 'on' state, whatever the mutation, covering common ones such as G12D, G12V and G12R. It is a daily pill, not a vaccine; vaccines train the immune system to find cancer cells. The two work in entirely different ways, but in pancreatic cancer both are moving towards earlier-stage patients.") + "</p>"

    h += h2(T(zh, "关键三期结果", "The pivotal phase 3"))
    h += bars(zh)
    h += '<p class="tcap">' + T(zh, "RAS G12 突变亚组结果相近：中位总生存 13.2 对 6.6 个月，无进展生存 7.3 对 3.5 个月。来源：《新英格兰医学杂志》NEJMoa2605555、FDA。",
                                "The RAS G12-mutant subgroup looked much the same: median overall survival 13.2 vs 6.6 months, progression-free survival 7.3 vs 3.5. Sources: NEJM (NEJMoa2605555) and the FDA.") + "</p>"

    h += h2(T(zh, "在研试验", "Trials"),
            T(zh, "从二线往一线、再往术后推进。状态每天从 ClinicalTrials.gov 读取。", "Moving from second line to first line and then to after surgery. Status is read from ClinicalTrials.gov every day."))
    h += ('<div class="ut zx-tb on-tb"><table><thead><tr><th>' + T(zh, "试验", "Trial") + '</th><th class="l">' + T(zh, "药物 / 用法", "Drug / setting")
          + "</th><th>" + T(zh, "期别", "Phase") + "</th><th>" + T(zh, "入组", "Patients") + '</th><th class="l">' + T(zh, "状态", "Status")
          + '</th><th class="l">' + T(zh, "结果", "Result") + "</th></tr></thead><tbody>")
    groups = [(T(zh, "RAS 抑制剂 · Revolution Medicines", "RAS inhibitors · Revolution Medicines"), ("daraxonrasib", "zoldonrasib")),
              (T(zh, "癌症疫苗", "Cancer vaccines"), ("cevumeran", "eli002"))]
    for lab, ds in groups:
        ts = [t for t in P["trials"] if t["drug"] in ds]
        h += f'<tr class="gp"><td colspan="6">{lab}</td></tr>'
        h += trial_rows(zh, ts, R, P["drugs"], lambda tr, d: f'<td class="ce">{esc(T(zh, d["zh"], d["en"]).split("（")[0].split(" (")[0])} · {esc(T(zh, tr["line_zh"], tr["line_en"]))}<small>{esc(T(zh, tr["vs_zh"], tr["vs_en"]))}</small></td>')
    h += "</tbody></table></div>"

    # vaccines in pancreatic cancer, from the vaccine page's data
    pv = [t for t in V["trials"] if t["group"] == "pancreas" and t.get("result_zh")]
    h += h2(T(zh, "疫苗在胰腺癌里走到哪一步", "Where vaccines stand in pancreatic cancer"))
    h += '<p class="mm-lead">' + T(zh, "胰腺癌的突变少、肿瘤周围的免疫环境又“冷”，一直被认为是疫苗最难攻的癌种之一。目前的结果有好有坏：",
                                   "Pancreatic tumours carry few mutations and sit in an immunologically 'cold' environment, long seen as among the hardest cancers for a vaccine. The results so far are mixed:") + "</p>"
    def pvline(t):
        nm = esc(t.get("name_en") if (not zh and t.get("name_en")) else t["name"])
        co = esc(V["drugs"][t["drug"]]["co_zh" if zh else "co_en"])
        r = esc(t["result_zh" if zh else "result_en"])
        return f'<li><b style="color:#e2e8f0">{nm}</b>（{co}）：{r}</li>' if zh else f'<li><b style="color:#e2e8f0">{nm}</b> ({co}): {r}</li>'
    h += '<ul class="on-next">' + "".join(pvline(t) for t in pv) + "</ul>"

    h += h2(T(zh, "相关公司股价", "The companies' shares"))
    h += '<p class="mm-lead">' + stock_lead(zh, S, "RVMD", "Revolution Medicines ", "Revolution Medicines") + "</p>"
    h += stocks_table(zh, p, P["stocks"], S)

    h += h2(T(zh, "大事记", "Timeline"))
    h += news(zh, P["news"])
    h += (f'<a class="on-x" href="{p}{VAX}"><div><b>{T(zh, "癌症疫苗：各癌种进展", "Cancer vaccines, cancer by cancer")}</b>'
          f'<span>{T(zh, "Moderna 和默沙东的个体化 mRNA 疫苗在黑色素瘤三期成功，膀胱癌出现早期信号，肺癌、肾癌三期仍在进行。", "Moderna and Merck's personalised mRNA vaccine succeeded in a melanoma phase 3, shows an early signal in bladder cancer, and has lung and kidney trials under way.")}</span></div><i>→</i></a>')
    h += sources(zh, P["sources"], "")
    return close(h, zh, path, title, lede)


def main():
    g.OUT = ROOT
    C = json.load(open(os.path.join(ROOT, "content", "oncology.json"), encoding="utf-8"))
    D = json.load(open(os.path.join(ROOT, "data", "oncology.json"), encoding="utf-8"))
    out = []
    for lang in ("en", "zh"):
        out += [vaccine_page(lang, C, D), pancreatic_page(lang, C, D)]
    print("wrote", *out)


if __name__ == "__main__":
    main()
