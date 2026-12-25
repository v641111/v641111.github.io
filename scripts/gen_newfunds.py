"""New fund issuance: /a-share/new-funds/ and /zh/a-share/new-funds/.

    python scripts/update_newfunds.py   # data/newfunds.json
    python scripts/gen_newfunds.py      # the two pages

Static SVG charts; a small script only switches the month in the
top-launches table.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_newfunds"]
import gen_home as gh  # noqa: E402
import tools_ui as ui  # noqa: E402
import zx_data as zd  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc

COL = {"active": "#00dc82", "index": "#60a5fa", "overseas": "#a78bfa", "bond": "#475569", "other": "#f0a050"}
EQ = ("active", "index")


def T(zh, a, b):
    return a if zh else b


def fmt(v):
    return f"{v:,.0f}"


def bars(d, zh, cats, csi=False):
    months, S, cur = d["months"], d["size"], d["months"][-1]
    nm = {c["k"]: c["zh" if zh else "en"] for c in d["cats"]}
    tot = {mo: sum(S[mo][c] for c in cats) for mo in months}
    pk = max(months[:-1], key=lambda m: tot[m])
    u = (lambda v: f"{v:,.0f} 亿元") if zh else (lambda v: f"¥{v / 10:,.1f}bn")
    rows = []
    for i, mo in enumerate(months):
        ax = mo[:4] if mo.endswith("-01") or i == 0 else T(zh, f"{int(mo[5:])}月", mo[5:]) if mo.endswith(("-04", "-07", "-10")) else ""
        rows.append(dict(parts=[(COL[k], S[mo][k] if zh else S[mo][k] / 10) for k in cats], ax=ax, top=u(tot[mo]).split(" ")[0] if mo == pk else "",
                         cls=" ".join(x for x, on in (("part", mo == cur), ("pk", mo == pk), ("q", not mo.endswith("-01"))) if on),
                         tip=f"<b>{mo}</b>{T(zh, '（本月至今）', ' (month to date)') if mo == cur else ''}\n" + "\n".join(f"{nm[k]} {u(S[mo][k])}" for k in cats)
                         + T(zh, "\n合计 ", "\nTotal ") + u(tot[mo]) + (f"\n{T(zh, '沪深 300', 'CSI 300')} {d['csi300'][mo]:,.0f}" if csi and mo in d["csi300"] else "")))
    line = None
    if csi and d.get("csi300"):
        cv = d["csi300"]
        lo, hi = math.floor(min(cv.values()) / 500) * 500, math.ceil(max(cv.values()) / 500) * 500
        line = ([cv.get(m) for m in months], lo, hi, range(lo + 500, hi, 500))
    return zd.cols(rows, T(zh, "每月新发基金规模", "Monthly new fund issuance"), line, T(zh, " 亿", "bn"))


def legend(d, zh, cats, csi=False, partial=True):
    a = "".join(f'<span><i style="--c:{COL[k]}"></i>{c["zh"] if zh else c["en"]}</span>' for k in cats for c in d["cats"] if c["k"] == k)
    if csi:
        a += f'<span><i class="l" style="--c:#f0f1ff"></i>{T(zh, "沪深 300（右轴）", "CSI 300 (right)")}</span>'
    if partial:
        a += f'<span><i class="o"></i>{T(zh, "本月至今", "Month to date")}</span>'
    return f'<div class="dlg">{a}</div>'


def kind(d, zh, k):
    return next(c["zh" if zh else "en"] for c in d["cats"] if c["k"] == k)


def top_table(d, zh, mo):
    rows = d["top"].get(mo, [])
    if not rows:
        return f'<p class="tcap">{T(zh, "这个月没有权益类新基金成立。", "No equity funds launched this month.")}</p>'
    h = ('<div class="ut"><table><thead><tr><th>' + "</th><th>".join(
        T(zh, ["基金", "公司", "类别", "成立日", "募集（亿元）"], ["Fund", "Manager", "Kind", "Launched", "Raised (100M)"])) + "</th></tr></thead><tbody>")
    for r in rows:
        h += (f'<tr><td style="font-family:inherit"><a href="https://fund.eastmoney.com/{r["code"]}.html" target="_blank" rel="noopener">{esc(r["name"])}</a>'
              f' <small style="color:#475569">{r["code"]}</small></td><td style="font-family:inherit;text-align:left">{esc(r["co"])}</td>'
              f'<td style="font-family:inherit;text-align:left"><i class="nf-dot" style="background:{COL[r["cat"]]}"></i>{esc(kind(d, zh, r["cat"]))}</td>'
              f'<td>{r["date"][5:]}</td><td><b>{r["size"]:,.2f}</b></td></tr>')
    return h + "</tbody></table></div>"


def page(lang, d):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/a-share/new-funds/"
    months, S = d["months"], d["size"]
    cur, last = months[-1], months[-2]
    eq = {mo: sum(S[mo][k] for k in EQ) for mo in months}
    full = months[:-1]
    avg12 = sum(eq[m] for m in full[-12:]) / 12
    rank = sorted(full, key=lambda m: -eq[m]).index(last) + 1
    pct = 100 * sum(1 for m in full if eq[m] <= eq[last]) / len(full)
    temp = (T(zh, "偏热", "hot") if pct >= 80 else T(zh, "偏冷", "cold") if pct <= 20 else T(zh, "常温", "normal"))
    prev12 = sum(eq[m] for m in full[-24:-12]) / 12 if len(full) >= 24 else None
    act_share = S[last]["active"] / eq[last] * 100 if eq[last] else 0
    pk = max(full, key=lambda m: eq[m])
    raising = d["raising"]
    r_eq = [r for r in raising if r["cat"] in EQ]
    title = T(zh, "新发基金", "New fund issuance")
    lede = T(zh, "每月新成立了多少基金、募到多少钱，按主动权益、指数与 ETF、债券等拆开。偏股类新发是观察场外增量资金和市场情绪的常用指标：和解禁日历一起看，一个是潜在的卖盘，一个是新进场的买盘。",
             "How much money new Chinese mutual funds raise each month, split into active equity, index and ETF, bonds and the rest. Equity launches are a common read on fresh money and sentiment; read with the lockup calendar, one is potential supply, the other new demand.")
    h = gh.shell(lang, T(zh, "新发基金：每月新基金募集规模与增量资金 | ZX Capital", "New fund issuance in China: monthly raises and fresh money | ZX Capital"),
                 lede[:155], path, "/a-share/new-funds/")
    h = h.replace("</head>", f"<style>{ui.CSS}{CSS}</style></head>") + '<div class="hx zt">'
    h += zd.top([f'<a href="{p}/">{T(zh, "首页", "Home")}</a>', f'<a href="{p}/a-share/">{T(zh, "A股", "China")}</a>', f"<span>{title}</span>"], title, esc(lede),
                T(zh, f"{fmt(eq[last])}<span>亿</span>", f"¥{eq[last] / 10:,.1f}<span>bn</span>"),
                T(zh, f"{int(last[5:])} 月权益类新发，元", f"equity funds, raised in {last}"),
                f'{T(zh, "数据截至", "Data to")} {d["asof"]}{T(zh, "，天天基金新成立基金，2023 年 1 月起，", ". Eastmoney new-fund records from Jan 2023, ")}{d["funds"]:,} {T(zh, "只基金（A/C 等份额已合并），每日更新", "funds with share classes merged, updated daily")}')
    h += legend(d, zh, EQ, csi=True) + bars(d, zh, list(EQ), csi=True)
    h += '<p class="dnt">' + T(zh, "柱子是每月新成立的主动权益与指数（含 ETF）基金募集规模，白线是沪深 300 月末收盘。新发高峰往往出现在上涨后段，冰点多出现在下跌末段；它更像情绪温度计，而不是买卖信号。",
              "Bars: money raised each month by new active-equity and index (incl. ETF) funds. White line: CSI 300 at month end. Launch peaks tend to come late in rallies and troughs late in declines; read it as a sentiment gauge, not a trading signal.") + '</p>'

    find = T(zh,
             f"上个月（{last}）权益类基金新发 <b>{fmt(eq[last])} 亿元</b>，其中主动权益占 {act_share:.0f}%。这是近 12 个月月均（{fmt(avg12)} 亿）的 {eq[last] / avg12 * 100:.0f}%，在 2023 年以来 {len(full)} 个完整月份里排第 {rank}，温度<b>{temp}</b>。"
             + (f"近 12 个月合计 {fmt(avg12 * 12)} 亿，前 12 个月是 {fmt(prev12 * 12)} 亿。" if prev12 else ""),
             f"Last month ({last}) equity funds raised <b>¥{eq[last] / 10:,.1f}bn</b>, {act_share:.0f}% of it active. That is {eq[last] / avg12 * 100:.0f}% of the 12-month average (¥{avg12 / 10:,.1f}bn) and ranks {rank} of {len(full)} full months since 2023: <b>{temp}</b>."
             + (f" The last 12 months raised ¥{avg12 * 1.2:,.0f}bn, against ¥{prev12 * 1.2:,.0f}bn the year before." if prev12 else ""))
    k = [(T(zh, "上月主动 / 指数", "Last month, active / index"), T(zh, f"{fmt(S[last]['active'])} / {fmt(S[last]['index'])}", f"¥{S[last]['active'] / 10:,.1f} / {S[last]['index'] / 10:,.1f}bn"), T(zh, "亿元", f"{act_share:.0f}% active")),
         (T(zh, "近 12 个月月均", "12-month average"), T(zh, f"{fmt(avg12)} 亿", f"¥{avg12 / 10:,.1f}bn"), T(zh, f"峰值 {pk}：{fmt(eq[pk])} 亿", f"peak {pk}: ¥{eq[pk] / 10:,.0f}bn")),
         (T(zh, "2023 年以来分位", "Percentile since 2023"), f"{pct:.0f}%", T(zh, f"第 {rank} / {len(full)} 个月 · {temp}", f"rank {rank} of {len(full)} · {temp}")),
         (T(zh, "本月至今", "This month so far"), T(zh, f"{fmt(eq[cur])} 亿", f"¥{eq[cur] / 10:,.1f}bn"), T(zh, f"{cur} · 权益类", f"{cur} · equity")),
         (T(zh, "正在募集的权益基金", "Equity funds raising now"), f"{len(r_eq)} {T(zh, '只', '')}", T(zh, f"全部在募 {len(raising)} 只", f"{len(raising)} funds raising in all"))]
    h += '<div class="nf-kp">' + "".join(f"<div><small>{a}</small><b>{b}</b><span>{c}</span></div>" for a, b, c in k) + "</div>"
    h += f'<p class="find">{find}</p>'

    h += h2(T(zh, "全部新发：钱去了哪里", "All launches: where the money went"),
            T(zh, "多数月份债券基金和偏债 FOF 才是新发的大头，这部分钱不进股市。只看「新发基金总规模」会把债基热误读成股市增量。",
              "In most months bond funds and conservative FOFs raise the most, and that money does not go into stocks. Headline totals can mistake a bond-fund boom for equity inflows."))
    allc = ["active", "index", "overseas", "bond", "other"]
    h += legend(d, zh, allc) + bars(d, zh, allc)

    # top launches with a month picker
    opts = "".join(f'<option value="{mo}"{" selected" if mo == last else ""}>{mo}{T(zh, "（本月至今）", " (to date)") if mo == cur else ""}</option>' for mo in reversed(list(d["top"])))
    h += h2(T(zh, "当月募集最多的权益基金", "Largest equity launches by month"),
            T(zh, "主动权益、指数/ETF 与 QDII，按募集规模排序，最多 12 只。点基金名到天天基金看详情。", "Active, index/ETF and QDII funds, largest first, up to 12. Names link to Eastmoney."))
    h += f'<div class="nf-pick"><label>{T(zh, "月份", "Month")} <select id="nf-mo">{opts}</select></label></div><div id="nf-top">{top_table(d, zh, last)}</div>'

    # raising now
    order = {"active": 0, "index": 1, "overseas": 2, "other": 3, "bond": 4}
    rs = sorted(raising, key=lambda r: (order[r["cat"]], r["period"]))
    h += h2(T(zh, f"正在募集（{len(raising)} 只）", f"Raising now ({len(raising)})"),
            T(zh, "认购期内、还没成立的新基金，权益类排前面。募集规模要等成立公告才知道。", "Funds in their subscription window, equity first. Size is known only once they launch."))
    h += ('<div class="ut nf-rs"><table><thead><tr><th>' + "</th><th>".join(T(zh, ["基金", "公司", "类别", "募集期", "基金经理"], ["Fund", "Manager", "Kind", "Window", "PM"]))
          + "</th></tr></thead><tbody>" + "".join(
              f'<tr><td><a href="https://fund.eastmoney.com/{r["code"]}.html" target="_blank" rel="noopener">{esc(r["name"])}</a></td><td>{esc(r["co"])}</td>'
              f'<td><i class="nf-dot" style="background:{COL[r["cat"]]}"></i>{esc(kind(d, zh, r["cat"]))}</td><td>{esc(r["period"])}</td><td>{esc(r["mgr"])}</td></tr>' for r in rs)
          + "</tbody></table></div>")

    # biggest months
    big = sorted(full, key=lambda m: -eq[m])[:8]
    h += h2(T(zh, "2023 年以来权益类新发最多的月份", "Biggest equity months since 2023"))
    h += ('<div class="ut"><table><thead><tr><th>' + "</th><th>".join(T(zh, ["月份", "权益类合计", "主动", "指数/ETF", "20 亿以上新基金", "沪深 300 月末"], ["Month", "Equity total", "Active", "Index/ETF", "Funds ≥20亿", "CSI 300"]))
          + "</th></tr></thead><tbody>" + "".join(
              f'<tr><td>{m}</td><td><b>{fmt(eq[m])}</b></td><td>{fmt(S[m]["active"])}</td><td>{fmt(S[m]["index"])}</td><td>{d["big"][m]}</td><td>{d["csi300"].get(m, 0):,.0f}</td></tr>' for m in big)
          + "</tbody></table></div>")

    h += ('<div class="nf-note">' + T(zh,
          "<b>怎么读：</b>新发基金只是增量资金的一个侧面。它不等于净流入——老基金同时可能在被赎回；新基金一般有 1–6 个月建仓期，钱不是成立当天就买进股票；ETF 新发之后的份额增减、两融余额、保险与养老金入市，这里都没算。指数型里也包括投资港股的产品。"
          "<br><b>口径：</b>按成立日归月；同一只基金的 A/C/E/I/Y 份额合并为一只；「主动权益」= 普通股票型 + 偏股混合 + 灵活配置 + 平衡混合 + 主动管理 ETF；「指数与 ETF」= 股票指数基金、ETF 及其联接基金（REITs 指数归入其他）；「其他」主要是 FOF（多数偏债）和 REITs。新基金面值 1 元，所以募集份额（亿份）≈ 募集金额（亿元）。2023、2024 年合计与业内统计（Wind）相差约 5% 以内。",
          "<b>How to read it:</b> launches are one side of fresh money. They are not net inflows, since older funds can be redeemed at the same time; new funds take one to six months to invest; and ETF share changes after launch, margin debt and insurance or pension money are not counted here. Index funds include some that buy Hong Kong stocks."
          "<br><b>Definitions:</b> months by launch date; A/C/E/I/Y share classes merged into one fund; active equity = stock, equity-tilted hybrid, flexible and balanced hybrid, plus actively managed ETFs; index & ETF = stock index funds, ETFs and their feeder funds (REIT indexes go to other); other is mostly FOFs (largely bond-heavy) and REITs. Units launch at ¥1, so 亿份 raised ≈ 亿 CNY. Totals for 2023 and 2024 are within about 5% of industry (Wind) counts.") + "</div>")
    h += ('<ul class="nf-src"><li><a href="https://fund.eastmoney.com/data/xinfound.html" target="_blank" rel="noopener">' + T(zh, "天天基金 · 新发基金（新成立与在售）", "Eastmoney · new funds (launched and on sale)")
          + '</a></li><li><a href="https://quote.eastmoney.com/zs000300.html" target="_blank" rel="noopener">' + T(zh, "东方财富 · 沪深 300 指数月线", "Eastmoney · CSI 300 monthly") + "</a></li></ul>")
    h += '<p class="tdisc">' + T(zh, "仅供研究参考，不构成投资建议。", "For research only, not investment advice.") + "</p></div>"
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": title, "description": lede,
          "url": "https://zxcapitalgroup.com" + path, "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True}
    out = gh.close(h, lang, ld)
    tops = {mo: [[r["code"], r["name"], r["co"], r["cat"], r["date"][5:], r["size"]] for r in rows] for mo, rows in d["top"].items()}
    kinds = {c["k"]: [c["zh" if zh else "en"], COL[c["k"]]] for c in d["cats"]}
    head = "".join(f"<th>{x}</th>" for x in T(zh, ["基金", "公司", "类别", "成立日", "募集（亿元）"], ["Fund", "Manager", "Kind", "Launched", "Raised (100M)"]))
    js = ("<script>(function(){var T=" + json.dumps(tops, ensure_ascii=False, separators=(",", ":")) + ",K=" + json.dumps(kinds, ensure_ascii=False)
          + ",H=" + json.dumps(head, ensure_ascii=False) + ",E=" + json.dumps(T(zh, "这个月没有权益类新基金成立。", "No equity funds launched this month."), ensure_ascii=False)
          + ",s=document.getElementById('nf-mo'),b=document.getElementById('nf-top');"
          "function e(x){return String(x).replace(/[&<>]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;'}[c]})}"
          "s.addEventListener('change',function(){try{window.gtag&&gtag('event','newfunds_month',{month:s.value})}catch(e){}var r=T[s.value]||[];if(!r.length){b.innerHTML='<p class=\"tcap\">'+E+'</p>';return}"
          "b.innerHTML='<div class=\"ut\"><table><thead><tr>'+H+'</tr></thead><tbody>'+r.map(function(x){var k=K[x[3]];"
          "return '<tr><td style=\"font-family:inherit\"><a href=\"https://fund.eastmoney.com/'+x[0]+'.html\" target=\"_blank\" rel=\"noopener\">'+e(x[1])+'</a> <small style=\"color:#475569\">'+x[0]+'</small></td>'"
          "+'<td style=\"font-family:inherit;text-align:left\">'+e(x[2])+'</td><td style=\"font-family:inherit;text-align:left\"><i class=\"nf-dot\" style=\"background:'+k[1]+'\"></i>'+e(k[0])+'</td>'"
          "+'<td>'+x[4]+'</td><td><b>'+x[5].toFixed(2)+'</b></td></tr>'}).join('')+'</tbody></table></div>'})})();</script>")
    out = out.replace("</body>", js + "</body>")
    out = zx_ui.reskin(out, lang, path, "/a-share/new-funds/", **zd.FILES)
    g.page(path.lstrip("/") + "index.html", out)
    return path


def h2(t, sub=""):
    return f"<h2>{t}</h2>" + (f'<p class="tcap">{sub}</p>' if sub else "")


CSS = r"""
.nf-find{background:linear-gradient(90deg,rgba(0,220,130,.07),transparent);border:1px solid #163226;border-radius:14px;padding:14px 18px;margin:0 0 16px;color:#cbd5e1;font-size:14.5px;line-height:1.85}
.nf-find b{color:#f1f5f9}
.nf-kp{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-bottom:8px}
.nf-kp>div{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:12px 14px}
.nf-kp small{display:block;color:#64748b;font-size:12px}.nf-kp b{display:block;font-family:'Space Mono',monospace;color:#00dc82;font-size:22px;margin:4px 0}
.nf-kp span{display:block;color:#64748b;font-size:11.5px;line-height:1.5}
.nf-card{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:12px 12px 6px}
.nf-card svg{display:block;width:100%;height:auto}
.nf-lg{display:flex;flex-wrap:wrap;gap:14px;color:#94a3b8;font-size:12px;margin:2px 4px 6px}
.nf-lg i,.nf-dot{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.nf-pick{margin:0 2px 10px}.nf-pick select{font:inherit;font-size:13px;color:#e2e8f0;background:#0b0f16;border:1px solid #1c2433;border-radius:8px;padding:6px 10px;margin-left:6px}
.zt .ut td a{color:#e2e8f0}.zt .ut td a:hover{color:#00dc82}
.nf-rs td{font-family:inherit!important;text-align:left!important}
.nf-rs{max-height:520px}
.nf-note{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:16px 18px;margin:22px 0 12px;font-size:13.5px;line-height:1.85;color:#94a3b8}
.nf-note b{color:#e2e8f0}
.nf-src{font-size:12px;line-height:1.9;color:#64748b;margin:8px 2px 0;padding-left:18px}.nf-src a{color:#94a3b8}
@media(max-width:860px){.nf-kp{grid-template-columns:1fr 1fr}.nf-kp>div:last-child{grid-column:1/-1}.nf-kp b{font-size:19px}}
"""


def main():
    g.OUT = ROOT
    d = json.load(open(os.path.join(ROOT, "data", "newfunds.json"), encoding="utf-8"))
    print("wrote", *[page(lang, d) for lang in ("zh", "en")])


if __name__ == "__main__":
    main()
