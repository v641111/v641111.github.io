#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build the three market sections and the A-share lockup-expiry page.

    /a-share/          /a-share/unlock/          /hk/          /us/
    plus the /zh/ mirror of each.

The charts are server-rendered SVG: the data changes once a day, so there is
nothing for the browser to fetch, the numbers are in the HTML for search
engines, and the page works with scripting off.

    python scripts/gen_sections.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_argv, sys.argv = sys.argv, ["gen_sections"]
os.chdir(ROOT)
import generate_site as g  # noqa: E402
sys.argv = _argv

UNLOCK = os.path.join(ROOT, "data", "unlock.json")

# One hue throughout. Five boards cannot be told apart by colour on this dark
# surface — no five-way subset of a validated categorical palette clears the
# colour-blindness threshold — so identity is carried by position and labels,
# and the bars stay a single green.
INK = "#00dc82"
INK_DIM = "rgba(0,220,130,.28)"



PAGE_CSS = """
.statbar .k{font-size:10px;color:var(--td);text-transform:uppercase;letter-spacing:.07em;
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.statbar .v{font-size:19px;font-weight:700;margin-top:7px;color:var(--tb);
 font-family:'Space Mono',monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.statbar > div{padding:16px 18px;border-left:1px solid var(--bdr)}
.statbar > div:first-child{border-left:none}
@media(max-width:760px){
  .statbar{grid-template-columns:repeat(2,1fr)!important}
  .statbar > div:nth-child(odd){border-left:none}
  .statbar > div:nth-child(-n+2){border-bottom:1px solid var(--bdr)}
  .statbar .v{font-size:16px}
}
"""


def esc(s):
    return g.e(str(s))


# ----------------------------------------------------------------- charts
def bar_chart_months(d, lang):
    """Monthly totals: when the supply actually lands."""
    months, totals = d["months"], d["month_total"]
    W, H = 920, 300
    ml, mr, mt, mb = 56, 16, 22, 46
    iw, ih = W - ml - mr, H - mt - mb
    top = max(totals.values()) or 1
    step = iw / len(months)
    bw = min(44, step * 0.62)

    # aim for four to six gridlines, not the two a bare power of ten gives
    import math
    raw = top / 5
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    tstep = next((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), 10 * mag)
    ticks, t = [], 0.0
    while t <= top * 1.001:
        ticks.append(t)
        t += tstep

    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="'
         f'{"每月解禁规模" if lang == "zh" else "Monthly lockup expiries"}">']
    for v in ticks:
        y = mt + ih - v / top * ih
        s.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+iw}" y2="{y:.1f}" '
                 f'stroke="rgba(255,255,255,.055)" stroke-width="1"/>')
        s.append(f'<text x="{ml-9}" y="{y+3.5:.1f}" text-anchor="end" '
                 f'fill="#64748b" font-size="10" font-family="monospace">'
                 f'{v:,.0f}</text>')
    for i, mo in enumerate(months):
        v = totals[mo]
        h = v / top * ih
        x = ml + i * step + (step - bw) / 2
        y = mt + ih - h
        s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" '
                 f'height="{max(h,1):.1f}" rx="4" fill="{INK}" opacity=".82">'
                 f'<title>{mo}  {v:,.0f} {"亿元" if lang=="zh" else "亿 CNY"}</title></rect>')
        if v > top * 0.06:
            s.append(f'<text x="{x+bw/2:.1f}" y="{y-6:.1f}" text-anchor="middle" '
                     f'fill="#cbd5e1" font-size="10" font-family="monospace">'
                     f'{v:,.0f}</text>')
        s.append(f'<text x="{x+bw/2:.1f}" y="{mt+ih+16:.1f}" text-anchor="middle" '
                 f'fill="#64748b" font-size="9.5" font-family="monospace">'
                 f'{mo[2:]}</text>')
    s.append(f'<line x1="{ml}" y1="{mt+ih}" x2="{ml+iw}" y2="{mt+ih}" '
             f'stroke="rgba(255,255,255,.14)"/>')
    s.append(f'<text x="{ml+iw/2}" y="{H-8}" text-anchor="middle" fill="#94a3b8" '
             f'font-size="11">{"解禁市值（亿元）" if lang=="zh" else "Unlock value (100M CNY)"}</text>')
    s.append('</svg>')
    return ''.join(s)


def bar_chart_boards(d, lang):
    """Twelve-month total per board, with each board's share spelled out."""
    boards = sorted(d["boards"], key=lambda b: -d["board_total"][b])
    W = 920
    row, gap = 42, 12
    ml, mr, mt = 108, 150, 10
    H = mt + len(boards) * (row + gap)
    iw = W - ml - mr
    top = max(d["board_total"].values()) or 1

    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="'
         f'{"各板块解禁规模" if lang == "zh" else "Lockup expiries by board"}">']
    for i, b in enumerate(boards):
        v = d["board_total"][b]
        share = d["board_share"][b]
        y = mt + i * (row + gap)
        w = max(v / top * iw, 2)
        name = b if lang == "zh" else d["boards_en"][b]
        s.append(f'<text x="{ml-12}" y="{y+row/2+4:.1f}" text-anchor="end" '
                 f'fill="#e2e8f0" font-size="12.5">{esc(name)}</text>')
        s.append(f'<rect x="{ml}" y="{y}" width="{iw}" height="{row}" rx="5" '
                 f'fill="rgba(255,255,255,.035)"/>')
        s.append(f'<rect x="{ml}" y="{y}" width="{w:.1f}" height="{row}" rx="5" '
                 f'fill="{INK}" opacity=".8"><title>{esc(name)}  {v:,.0f} '
                 f'{"亿元" if lang=="zh" else "亿 CNY"}  {share:.1f}%</title></rect>')
        s.append(f'<text x="{ml+iw+12}" y="{y+row/2+5:.1f}" fill="#f1f5f9" '
                 f'font-size="13" font-family="monospace" font-weight="700">'
                 f'{v:,.0f}</text>')
        s.append(f'<text x="{ml+iw+96}" y="{y+row/2+5:.1f}" fill="{INK}" '
                 f'font-size="12" font-family="monospace">{share:.1f}%</text>')
    s.append('</svg>')
    return ''.join(s)


def matrix_table(d, lang):
    boards = sorted(d["boards"], key=lambda b: -d["board_total"][b])
    zh = lang == "zh"
    h = ['<div class="tw"><table><thead><tr>']
    h.append(f'<th style="text-align:left">{"板块" if zh else "Board"}</th>')
    for mo in d["months"]:
        h.append(f'<th style="text-align:right">{mo[2:]}</th>')
    h.append(f'<th style="text-align:right">{"合计" if zh else "Total"}</th>')
    h.append(f'<th style="text-align:right">{"占比" if zh else "Share"}</th>')
    h.append('</tr></thead><tbody>')
    for b in boards:
        name = b if zh else d["boards_en"][b]
        h.append(f'<tr><td style="font-weight:600">{esc(name)}</td>')
        for mo in d["months"]:
            v = d["matrix"][b][mo]
            cls = '' if v else ' style="color:#3f4a5a"'
            h.append(f'<td class="mono" style="text-align:right"{cls}>'
                     f'{v:,.0f}</td>' if v else '<td class="mono" '
                     'style="text-align:right;color:#3f4a5a">—</td>')
        h.append(f'<td class="mono" style="text-align:right;font-weight:700">'
                 f'{d["board_total"][b]:,.0f}</td>')
        h.append(f'<td class="mono" style="text-align:right;color:var(--g)">'
                 f'{d["board_share"][b]:.1f}%</td></tr>')
    h.append(f'<tr><td style="font-weight:700">{"合计" if zh else "Total"}</td>')
    for mo in d["months"]:
        h.append(f'<td class="mono" style="text-align:right;font-weight:700">'
                 f'{d["month_total"][mo]:,.0f}</td>')
    h.append(f'<td class="mono" style="text-align:right;font-weight:700">'
             f'{d["grand_total"]:,.0f}</td><td></td></tr>')
    h.append('</tbody></table></div>')
    return ''.join(h)


# ----------------------------------------------------------------- pages
T = {
    "en": dict(
        u_title="A-Share Lockup Expiries - Next 12 Months | ZX Capital",
        u_desc="How much restricted A-share stock unlocks over the next 12 months, "
               "split across the Shanghai and Shenzhen main boards, ChiNext, the "
               "STAR Market and the BSE.",
        u_h1a="Lockup", u_h1b="Expiries",
        u_lede="Restricted shares coming free over the next twelve months, by board. "
               "Size is the market value on the expiry date, so it moves with prices; "
               "treat it as the scale of potential supply, not as shares that will be sold.",
        u_c1="When it lands", u_c1s="Monthly total across all boards, 100M CNY",
        u_c2="Where it comes from", u_c2s="Twelve-month total per board, with each board's share",
        u_tbl="Board by month", u_tblsub="100M CNY; — means nothing scheduled",
        kpi=["12-month total", "Heaviest month", "Largest board", "Companies"],
        src="Source: Eastmoney 限售股解禁. Rebuilt daily; expiry dates and sizes are "
            "revised by the exchanges as company announcements land.",
        hub_a="A-Shares", hub_h="Hong Kong", hub_u="US Markets",
        hub_a_lede="Mainland China tools: lockup supply, LOF arbitrage, ETF options and convertible bonds.",
        hub_u_lede="US tools: a valuation screener across 138 large caps, options seller yields, "
                   "technical screens, plus ETF and single-stock pages.",
        hk_h1a="Hong Kong", hk_h1b="Coming soon",
        hk_lede="This section is being built. The first tool will cover Hong Kong IPO "
                "subscriptions — allocation odds, margin cost and the grey market.",
        hk_plan="Planned", hk_items=["IPO subscription analysis and allocation odds",
                                     "Southbound Stock Connect eligibility",
                                     "AH premium tracking"],
        back="Back to home", explore="Open",
    ),
    "zh": dict(
        u_title="A股限售解禁日历 - 未来12个月 | ZX Capital",
        u_desc="未来 12 个月 A 股限售股解禁规模，按沪市主板、深市主板、创业板、科创板、北交所分板块统计。",
        u_h1a="A股", u_h1b="解禁日历",
        u_lede="未来十二个月将要解除限售的股份，按板块拆分。规模按解禁当日市值计算，会随股价变动；"
               "它衡量的是潜在供给的量级，不代表这些股份一定会被卖出。",
        u_c1="什么时候来", u_c1s="全市场每月合计，单位亿元",
        u_c2="来自哪个板块", u_c2s="各板块 12 个月合计及占比",
        u_tbl="板块 × 月份明细", u_tblsub="单位亿元；— 表示该月无解禁安排",
        kpi=["12个月合计", "最重的月份", "规模最大板块", "涉及公司"],
        src="数据来源：东方财富「限售股解禁」。每日重建；解禁日期与规模会随上市公司公告调整。",
        hub_a="A股", hub_h="港股", hub_u="美股",
        hub_a_lede="A股工具：解禁供给、LOF 溢价套利、ETF 期权卖方收益率、可转债策略。",
        hub_u_lede="美股工具：138 只大盘股估值筛选、期权卖方收益率、技术面选股，以及 ETF 与个股资料页。",
        hk_h1a="港股", hk_h1b="建设中",
        hk_lede="这个板块正在搭建。第一个工具会做港股打新——中签率、孖展成本和暗盘表现。",
        hk_plan="规划中", hk_items=["新股申购分析与中签率测算", "港股通准入标的跟踪", "AH 股溢价监控"],
        back="返回首页", explore="打开",
    ),
}


def shell(lang, title, desc, path, current):
    h = g.head(title, desc, path, lang)
    h = h.replace("</head>", f"<style>{PAGE_CSS}</style></head>")
    h += g.nav(lang, current=current)
    return h


def card(href, title, sub, lang):
    return (f'<a href="{href}" class="card" style="text-decoration:none;display:block">'
            f'<h3 style="font-size:16px;font-weight:700;margin-bottom:6px">{esc(title)}</h3>'
            f'<p style="color:var(--td);font-size:13px;line-height:1.6">{esc(sub)}</p></a>')


def gen_unlock(lang):
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    path = f'{p}/a-share/unlock/'
    d = json.load(open(UNLOCK, encoding="utf-8"))
    zh = lang == 'zh'

    heaviest = max(d["month_total"], key=lambda m: d["month_total"][m])
    biggest = max(d["board_total"], key=lambda b: d["board_total"][b])
    firms = sum(sum(v.values()) for v in d["counts"].values())  # batches
    kpis = [
        f'{d["grand_total"]:,.0f}' + (" 亿元" if zh else " 亿 CNY"),
        f'{heaviest[2:]} · {d["month_total"][heaviest]:,.0f}',
        (biggest if zh else d["boards_en"][biggest]) + f' · {d["board_share"][biggest]:.0f}%',
        f'{d.get("companies", firms):,}',
    ]

    h = shell(lang, L["u_title"], L["u_desc"], path, '/a-share/unlock/')
    h += '<div class="vp" style="max-width:1100px;margin:0 auto;padding:0 24px">'
    h += (f'<div class="bc" style="margin:22px 0 0"><a href="{p}/">'
          f'{esc(L["back"])}</a> <span>/</span> <span>{esc(L["hub_a"])}</span>'
          f' <span>/</span> <span>{esc(L["u_h1b"])}</span></div>')
    h += ('<header style="padding:26px 0 24px">'
          f'<h1 style="font-size:clamp(28px,4vw,40px);font-weight:700;letter-spacing:-.03em;'
          f'line-height:1.12;margin-bottom:12px">{esc(L["u_h1a"])} '
          f'<span style="color:var(--g)">{esc(L["u_h1b"])}</span></h1>'
          f'<p style="color:var(--tm);font-size:14.5px;line-height:1.75;max-width:720px">'
          f'{esc(L["u_lede"])}</p></header>')

    h += '<div class="statbar" style="display:grid;grid-template-columns:repeat(4,1fr);background:var(--card);border:1px solid var(--bdr);border-radius:14px;overflow:hidden;margin-bottom:26px">'
    for lab, val in zip(L["kpi"], kpis):
        h += (f'<div><div class="k">{esc(lab)}</div>'
              f'<div class="v">{esc(val)}</div></div>')
    h += '</div>'

    for title, sub, svg in ((L["u_c1"], L["u_c1s"], bar_chart_months(d, lang)),
                            (L["u_c2"], L["u_c2s"], bar_chart_boards(d, lang))):
        h += ('<section class="card" style="margin-bottom:22px;padding:20px 22px">'
              f'<h2 style="font-size:16px;font-weight:700;margin-bottom:3px">{esc(title)}</h2>'
              f'<p style="color:var(--td);font-size:12px;margin-bottom:14px">{esc(sub)}</p>'
              f'<div style="overflow-x:auto">{svg}</div></section>')

    h += ('<section class="card" style="margin-bottom:22px;padding:20px 22px">'
          f'<h2 style="font-size:16px;font-weight:700;margin-bottom:3px">{esc(L["u_tbl"])}</h2>'
          f'<p style="color:var(--td);font-size:12px;margin-bottom:14px">{esc(L["u_tblsub"])}</p>'
          + matrix_table(d, lang) + '</section>')

    h += (f'<p style="color:var(--td);font-size:11.5px;line-height:1.7;margin:0 0 10px">'
          f'{esc(L["src"])}</p>'
          f'<p style="color:var(--td);font-size:11.5px;margin:0">'
          f'{"数据截至" if zh else "Data as of"} {d["asof"]} · '
          f'{d["records"]:,} {"条解禁记录" if zh else "expiry records"}</p>')
    h += '</div>'
    h += g.footer(lang)
    h += ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": L["u_title"].split(" | ")[0], "description": L["u_desc"],
        "url": f"https://zxcapitalgroup.com{path}",
        "creator": {"@type": "Organization", "name": "ZX Capital"},
        "isAccessibleForFree": True,
    }, ensure_ascii=False) + '</script></body></html>')
    g.page(path.strip('/') + '/index.html' if lang == 'en'
           else path.strip('/') + '/index.html', h)
    return path


def gen_hub(lang, key):
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    zh = lang == 'zh'
    sect = next(s for s in SECT_BY_KEY if s[0] == key)
    _, en, zhn, items = sect
    name = zhn if zh else en
    path = f'{p}/a-share/' if key == 'ashare' else f'{p}/us/'
    lede = L["hub_a_lede"] if key == 'ashare' else L["hub_u_lede"]
    title = f'{name} - ZX Capital'
    h = shell(lang, title, lede, path, key)
    h += '<section class="sec" style="max-width:1100px;margin:0 auto;padding:40px 24px 70px">'
    h += (f'<div class="bc"><a href="{p}/">{esc(L["back"])}</a> <span>/</span> '
          f'<span>{esc(name)}</span></div>')
    h += (f'<h1 style="font-size:clamp(28px,4vw,40px);font-weight:700;'
          f'letter-spacing:-.03em;margin:14px 0 12px">{esc(name)}</h1>'
          f'<p style="color:var(--tm);font-size:14.5px;line-height:1.75;'
          f'max-width:720px;margin-bottom:30px">{esc(lede)}</p>')
    h += '<div class="g2">'
    for href, len_, lzh in items:
        hh = f'{p}{href}' if href.startswith('/') else href
        h += card(hh, lzh if zh else len_, DESCS[lang].get(href, ''), lang)
    h += '</div></section>'
    h += g.footer(lang)
    h += '</body></html>'
    g.page(path.strip('/') + '/index.html', h)
    return path


def gen_hk(lang):
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    path = f'{p}/hk/'
    h = shell(lang, f'{L["hub_h"]} - ZX Capital', L["hk_lede"], path, 'hk')
    h += '<section class="sec" style="max-width:860px;margin:0 auto;padding:40px 24px 80px">'
    h += (f'<div class="bc"><a href="{p}/">{esc(L["back"])}</a> <span>/</span> '
          f'<span>{esc(L["hub_h"])}</span></div>')
    h += (f'<h1 style="font-size:clamp(28px,4vw,40px);font-weight:700;letter-spacing:-.03em;'
          f'margin:14px 0 12px">{esc(L["hk_h1a"])} '
          f'<span style="color:var(--amb)">{esc(L["hk_h1b"])}</span></h1>'
          f'<p style="color:var(--tm);font-size:14.5px;line-height:1.8;margin-bottom:28px">'
          f'{esc(L["hk_lede"])}</p>')
    h += ('<div class="card" style="padding:24px 26px">'
          f'<h2 style="font-size:14px;font-weight:700;margin-bottom:14px;color:var(--amb)">'
          f'{esc(L["hk_plan"])}</h2><ul style="margin:0;padding-left:18px;color:var(--tm);'
          f'font-size:13.5px;line-height:2">')
    for it in L["hk_items"]:
        h += f'<li>{esc(it)}</li>'
    h += '</ul></div></section>'
    h += g.footer(lang)
    h += '</body></html>'
    g.page(path.strip('/') + '/index.html', h)
    return path


DESCS = {
    "en": {
        "/a-share/unlock/": "How much restricted stock comes free each month, by board.",
        "https://lof.zxcapitalgroup.com/": "Live premium and discount across 350 LOF funds.",
        "https://options.zxcapitalgroup.com/": "Seller yields on A-share ETF options.",
        "/cb/": "Seven convertible-bond strategies on live Eastmoney data.",
        "/valuation/": "PE, PEG, ROE and leverage for 138 US large caps.",
        "https://usoption.zxcapitalgroup.com/": "Seller yields across 60 US names, every expiry.",
        "/us-stock/": "Seven classic technical screens over 50 US stocks.",
        "/etf/": "81 ETFs: expense, yield, flows and returns.",
        "/stock/": "63 US companies: multiples, margins and growth.",
    },
    "zh": {
        "/a-share/unlock/": "未来 12 个月各板块每月解禁规模与占比。",
        "https://lof.zxcapitalgroup.com/": "350 只 LOF 基金的实时溢价与套利空间。",
        "https://options.zxcapitalgroup.com/": "A股 ETF 期权卖方收益率。",
        "/cb/": "七套可转债策略，东方财富实时数据。",
        "/valuation/": "138 只美股大盘股的 PE、PEG、ROE 与负债率。",
        "https://usoption.zxcapitalgroup.com/": "60 只美股、全部到期日的期权卖方收益率。",
        "/us-stock/": "50 只美股上的七套经典技术面筛选。",
        "/etf/": "81 只 ETF 的费率、收益率、规模与历史回报。",
        "/stock/": "63 家美国公司的估值倍数、利润率与增速。",
    },
}

SECT_BY_KEY = g.SECTIONS


def main():
    g.OUT = ROOT
    made = []
    for lang in ("en", "zh"):
        made.append(gen_unlock(lang))
        made.append(gen_hub(lang, "ashare"))
        made.append(gen_hub(lang, "us"))
        made.append(gen_hk(lang))
    for m in made:
        print(f"  wrote {m}")
    print(f"\n{len(made)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
