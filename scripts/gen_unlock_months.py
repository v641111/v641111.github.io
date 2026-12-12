"""One page per month of A-share lockup expiries: /zh/a-share/unlock/YYYY-MM/.

    python scripts/gen_unlock_months.py

The calendar at /zh/a-share/unlock/ shows totals by board. These pages list
the individual expiries of each month (six back, twelve ahead), largest first,
for searches like "2026年12月解禁". Stocks with their own page
(/zh/a-share/stock/<code>.html) are linked.

Source: Eastmoney data centre RPT_LIFT_STAGE; shares and market value are in
万 there (market value at the latest close).
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_unlock_months"]
import gen_home as gh  # noqa: E402
import gen_cb as cb  # noqa: E402
import gen_us_stocks as us  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc

DOMAIN = "https://zxcapitalgroup.com"
EM = "https://datacenter-web.eastmoney.com/api/data/v1/get"
UA = {"User-Agent": "Mozilla/5.0 (compatible; ZXCapital research; static site build)",
      "Referer": "https://data.eastmoney.com/"}
CN = datetime.timezone(datetime.timedelta(hours=8))
BACK, AHEAD = 6, 12
STOCKDIR = os.path.join(ROOT, "zh", "a-share", "stock")
OUTDIR = os.path.join(ROOT, "zh", "a-share", "unlock")
MIX = (".mix{display:flex;flex-direction:column;gap:6px}"
       ".mix div{display:grid;grid-template-columns:110px 1fr 90px;gap:12px;align-items:center;font-size:13.5px;color:#cbd5e1}"
       ".mix i{display:block;height:8px;border-radius:4px;background:#00dc82;opacity:.8}"
       ".mix b{font-family:'Space Mono',monospace;font-weight:500;color:#e2e8f0;text-align:right}")


def fetch(start, end):
    rows, page = [], 1
    while True:
        q = dict(reportName="RPT_LIFT_STAGE", pageSize=500, pageNumber=page, source="WEB", client="WEB",
                 columns="SECURITY_CODE,SECURITY_NAME_ABBR,FREE_DATE,CURRENT_FREE_SHARES,LIFT_MARKET_CAP,"
                         "FREE_SHARES_TYPE,FREE_RATIO,TOTALSHARES_RATIO,BATCH_HOLDER_NUM",
                 sortColumns="FREE_DATE", sortTypes=1, filter=f"(FREE_DATE>='{start}')(FREE_DATE<'{end}')")
        for i in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(EM + "?" + urllib.parse.urlencode(q, safe="(),'="),
                                                                   headers=UA), timeout=40) as r:
                    res = json.loads(r.read().decode("utf-8", errors="replace")).get("result") or {}
                break
            except Exception:  # noqa: BLE001
                if i == 2:
                    raise
                time.sleep(2 * (i + 1))
        rows += res.get("data") or []
        if page >= (res.get("pages") or 1):
            return rows
        page += 1


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def board(code):
    if code.startswith("68"):
        return "科创板"
    if code.startswith("6"):
        return "沪市主板"
    if code.startswith("30"):
        return "创业板"
    if code.startswith(("00", "001", "002", "003")):
        return "深市主板"
    return "北交所"


def yi(v):
    if v is None:
        return "—"
    if v >= 1e12:
        return f"{v / 1e12:.2f} 万亿"
    if v >= 1e8:
        return f"{v / 1e8:,.1f} 亿" if v < 1e10 else f"{v / 1e8:,.0f} 亿"
    return f"{v / 1e4:,.0f} 万"


def madd(y, m, k):
    t = y * 12 + m - 1 + k
    return t // 12, t % 12 + 1


def page(ym, rows, months, today, fetched):
    y, m = int(ym[:4]), int(ym[5:])
    path = f"/zh/a-share/unlock/{ym}/"
    tot = sum(r["mv"] for r in rows)
    cos = len({r["c"] for r in rows})
    past = ym < today.strftime("%Y-%m")
    now = ym == today.strftime("%Y-%m")
    days, brd = {}, {}
    for r in rows:
        days[r["d"]] = days.get(r["d"], 0) + r["mv"]
        brd[r["b"]] = brd.get(r["b"], 0) + r["mv"]
    peak = max(days.items(), key=lambda x: x[1]) if days else None
    top = sorted(rows, key=lambda r: -r["mv"])
    i = months.index(ym)
    prev_, next_ = (months[i - 1] if i > 0 else None), (months[i + 1] if i + 1 < len(months) else None)

    verb = "解禁了" if past else "解禁（含本月已解禁的批次）" if now else "将解禁"
    lede = (f"{y} 年 {m} 月 A股共有 {cos} 家公司的 {len(rows)} 批限售股{verb}，按最近收盘价计算合计约 {yi(tot)}元"
            + (f"；单日最多的是 {peak[0]}，约 {yi(peak[1])}元" if peak else "")
            + (f"；市值最大的一批是{top[0]['n']}（{top[0]['c']}），约 {yi(top[0]['mv'])}元" if top else "") + "。")
    title = f"{y}年{m}月A股限售股解禁一览：{cos} 家公司、合计 {yi(tot)}元 | 珍兴资本"
    out = gh.shell("zh", title, lede, path, "/a-share/unlock/")
    out = re.sub(r'<link rel="alternate" hreflang="(?:en|x-default)"[^>]*>\n?', "", out)
    out = out.replace(f'href="/a-share/unlock/{ym}/" class="lbtn"', 'href="/a-share/unlock/" class="lbtn"')
    out = out.replace("</head>", f"<style>{cb.CB_CSS}{us.CSS}{MIX}</style></head>")
    out += '<div class="hx cb us">'
    out += ('<header class="hub-h"><div class="bc" style="margin:0"><a href="/zh/">首页</a> <span>/</span> <a href="/zh/a-share/">A股</a>'
            f' <span>/</span> <a href="/zh/a-share/unlock/">解禁日历</a> <span>/</span> <span>{y}年{m}月</span></div>'
            f'<h1>{y} 年 {m} 月 A股解禁</h1><p>{esc(lede)}</p>'
            f'<div class="meta"><b>{fetched} 更新（北京时间）</b> · 东方财富数据中心 · 每个交易日更新' + ("（本月尚未结束，后续批次可能增减）" if now else "")
            + "</div></header>")
    nav = '<div class="chipz" style="margin:14px 0 6px">'
    if prev_:
        nav += f'<a href="/zh/a-share/unlock/{prev_}/">← {int(prev_[:4])}年{int(prev_[5:])}月</a>'
    nav += '<a href="/zh/a-share/unlock/">全年解禁日历</a>'
    if next_:
        nav += f'<a href="/zh/a-share/unlock/{next_}/">{int(next_[:4])}年{int(next_[5:])}月 →</a>'
    nav += "</div>"
    out += nav
    kp = [("解禁市值", yi(tot).replace(" ", ""), "元"), ("公司数", f"{cos}", "家"), ("批次", f"{len(rows)}", "批")]
    for b in ("沪市主板", "深市主板", "科创板", "创业板", "北交所"):
        if brd.get(b):
            kp.append((b, yi(brd[b]).replace(" ", ""), "元"))
    out += '<div class="kp">' + "".join(f"<div><small>{a}</small><b>{b}</b><em>{c}</em></div>" for a, b, c in kp) + "</div>"
    # by day
    mx = max(days.values()) if days else 1
    out += ('<section class="cbsec"><h2>按日分布</h2><div class="mix">'
            + "".join(f'<div><span>{d}</span><i style="width:{v / mx * 100:.0f}%"></i><b>{yi(v)}</b></div>' for d, v in sorted(days.items()))
            + "</div></section>")
    # list
    th = "".join(f'<th data-k="{i}" class="{"nm" if i == 0 else ""}">{c}</th>' for i, c in
                 enumerate(["公司", "解禁日", "板块", "类型", "解禁数量", "解禁市值", "占解禁前流通股"]))
    body = ""
    for r in top:
        nm = (f'<a class="bn" href="/zh/a-share/stock/{r["c"]}.html">{esc(r["n"])}</a>' if r["page"] else f'<span class="bn">{esc(r["n"])}</span>')
        body += (f'<tr><td class="nm" data-v="{esc(r["n"])}">{nm}<span class="cd">{r["c"]}</span></td><td data-v="{r["d"]}">{r["d"][5:]}</td>'
                 f'<td class="mut">{r["b"]}</td><td class="mut">{esc(r["t"])}</td><td data-v="{r["sh"] or 0}">{yi(r["sh"])}股</td>'
                 f'<td data-v="{r["mv"]}">{yi(r["mv"])}元</td><td data-v="{r["fr"] or ""}">{"—" if r["fr"] is None else f"{r["fr"]:.1f}%"}</td></tr>')
    out += ('<section class="cbsec"><h2>全部批次（按解禁市值排序）</h2>'
            '<p class="sub">点表头排序。解禁市值按最近收盘价估算；“占解禁前流通股”越高，对流通盘的冲击越大。</p>'
            '<div class="tool"><input id="usq" type="search" placeholder="搜索代码或名称"><span><b id="cbn">'
            f'{len(top)}</b> 批</span></div><div class="cbt" style="max-height:none"><table id="all"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div></section>')
    qas = [(f"{y}年{m}月A股解禁市值有多少？", lede),
           (f"{y}年{m}月哪天解禁最多？", f"{peak[0]}，当天约 {yi(peak[1])}元。" if peak else "")]
    if top:
        qas.append((f"{y}年{m}月解禁市值最大的是哪些公司？",
                    "、".join(f"{r['n']}（{r['d'][5:]}，约 {yi(r['mv'])}元）" for r in top[:5]) + "。"))
    out += seo.faq_html(qas)
    out += nav
    out += ('<p class="src">数据来源：东方财富数据中心限售股解禁表。解禁市值按最近收盘价估算，实际减持规模取决于股东意愿和减持规则。'
            '仅供研究参考，不构成投资建议。</p></div>')
    out = gh.close(out, "zh", seo.ld({"@type": "Dataset", "name": f"{y}年{m}月A股限售股解禁", "description": lede, "url": DOMAIN + path,
                                      "creator": {"@type": "Organization", "name": "ZX Capital"}},
                                     [("首页", "/zh/"), ("A股", "/zh/a-share/"), ("解禁日历", "/zh/a-share/unlock/"), (f"{y}年{m}月", path)],
                                     qas, fetched))
    search = """(function(){var q=document.getElementById('usq'),tb=document.querySelector('#all tbody'),n=document.getElementById('cbn');
q.addEventListener('input',function(){var s=q.value.trim().toLowerCase(),c=0;Array.prototype.forEach.call(tb.rows,function(r){
var hit=!s||r.cells[0].textContent.toLowerCase().indexOf(s)>=0;r.style.display=hit?'':'none';if(hit)c++});n.textContent=c});})();"""
    out = out.replace("</body>", f"<script>{cb.CB_JS}{search}</script></body>")
    g.page(path.lstrip("/") + "index.html", out)
    return path


def main():
    g.OUT = ROOT
    today = datetime.datetime.now(CN).date()
    sy, sm = madd(today.year, today.month, -BACK)
    ey, em = madd(today.year, today.month, AHEAD + 1)
    raw = fetch(f"{sy}-{sm:02d}-01", f"{ey}-{em:02d}-01")
    pages = {f[:6] for f in os.listdir(STOCKDIR)} if os.path.isdir(STOCKDIR) else set()
    by = {}
    for r in raw:
        mv = num(r.get("LIFT_MARKET_CAP"))
        if not mv or not r.get("FREE_DATE"):
            continue
        c = r["SECURITY_CODE"]
        fr = num(r.get("FREE_RATIO"))
        sh = num(r.get("CURRENT_FREE_SHARES"))
        by.setdefault(r["FREE_DATE"][:7], []).append(dict(
            c=c, n=r.get("SECURITY_NAME_ABBR") or c, d=r["FREE_DATE"][:10], b=board(c), t=r.get("FREE_SHARES_TYPE") or "-",
            sh=sh * 1e4 if sh is not None else None, mv=mv * 1e4, fr=fr * 100 if fr is not None else None, page=c in pages))
    months = sorted(k for k, v in by.items() if len(v) >= 10)
    fetched = datetime.datetime.now(CN).strftime("%Y-%m-%d")
    paths = [page(ym, by[ym], months, today, fetched) for ym in months]
    keep = set(months)
    for f in os.listdir(OUTDIR):
        if re.fullmatch(r"\d{4}-\d\d", f) and f not in keep:
            import shutil
            shutil.rmtree(os.path.join(OUTDIR, f))
    sm_ = os.path.join(ROOT, "sitemap.xml")
    s = open(sm_, encoding="utf-8").read()
    s = re.sub(r"\s*<url><loc>https://zxcapitalgroup\.com/zh/a-share/unlock/\d{4}-\d\d/</loc>.*?</url>", "", s)
    s = s.replace("</urlset>", "\n".join(f"  <url><loc>{DOMAIN}{p}</loc><changefreq>daily</changefreq><priority>0.6</priority></url>"
                                         for p in paths) + "\n</urlset>")
    open(sm_, "w", encoding="utf-8").write(s)
    json.dump({"months": months, "fetched": fetched}, open(os.path.join(ROOT, "data", "unlock_months.json"), "w"))
    print(f"{len(paths)} month pages ({months[0]} … {months[-1]}), {len(raw)} expiries")


if __name__ == "__main__":
    main()
