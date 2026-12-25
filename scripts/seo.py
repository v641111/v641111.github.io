"""Shared search helpers for the generated per-security pages.

faq_html(qas)    a visible "常见问题" section (Google only honours FAQ markup
                 whose questions and answers are on the page itself)
ld(main, crumbs, qas, modified)
                 one JSON-LD @graph: the page's own node, a BreadcrumbList and,
                 when there are questions, an FAQPage
"""
import html as _html

DOMAIN = "https://zxcapitalgroup.com"

FAQ_CSS = (".faq{margin-top:34px}.faq h2{font-size:18px;color:#f1f5f9;margin-bottom:12px}"
           ".faq details{border:1px solid #1e293b;border-radius:10px;padding:12px 16px;margin-bottom:8px;background:#0b111c}"
           ".faq summary{cursor:pointer;color:#e2e8f0;font-size:14.5px;font-weight:500}"
           ".faq details p{margin:10px 0 2px;color:#94a3b8;font-size:14px;line-height:1.75}")


def faq_html(qas, title="常见问题"):
    qas = [(q, a) for q, a in qas if q and a]
    if not qas:
        return ""
    items = "".join(f"<details><summary>{_html.escape(q)}</summary><p>{_html.escape(a)}</p></details>" for q, a in qas)
    return f'<style>{FAQ_CSS}</style><section class="faq"><h2>{title}</h2>{items}</section>'


def ld(main, crumbs, qas=(), modified=None):
    """main: dict without @context; crumbs: [(name, path)], last one is the page."""
    node = {k: v for k, v in main.items() if k != "@context"}
    if modified:
        node["dateModified"] = modified
    graph = [node, {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + p} for i, (n, p) in enumerate(crumbs)]}]
    qas = [(q, a) for q, a in qas if q and a]
    if qas:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qas]})
    return {"@context": "https://schema.org", "@graph": graph}


# ---------------------------------------------------------------- Dataset rich results
_DS_PAD = {"zh": "由珍兴资本（ZX Capital）根据公开数据整理并定期更新，仅供研究参考，不构成投资建议。",
           "en": " Compiled by ZX Capital from public sources and updated regularly; for research only, not investment advice."}


def dataset_fix(ld, lang="en"):
    """Bring every Dataset node up to Google's Dataset rules, in place.

    description must be 50-5000 characters (short Chinese ledes fall under 50),
    and creator and license are expected. license points to the About page,
    whose disclaimer sets the terms of use; the underlying data stays its
    third-party owners'."""
    zh = lang == "zh"
    nodes = ld.get("@graph", [ld]) if isinstance(ld, dict) else (ld or [])
    for n in nodes:
        if not isinstance(n, dict) or n.get("@type") != "Dataset":
            continue
        d = (n.get("description") or n.get("name") or "").strip()
        if len(d) < 50:
            d = (d + ("。" if zh and d and d[-1] not in "。！？." else "") + _DS_PAD["zh" if zh else "en"]).strip()
        n["description"] = d[:5000]
        n.setdefault("creator", {"@type": "Organization", "name": "ZX Capital", "url": DOMAIN + "/"})
        n.setdefault("license", DOMAIN + ("/zh/about.html" if zh else "/about.html"))
        n.setdefault("isAccessibleForFree", True)
    return ld


# ---------------------------------------------------------------- related stocks
import json as _json  # noqa: E402
import os as _os  # noqa: E402
import re as _re  # noqa: E402

_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
# Chinese short names the research pages use for US-listed companies
US_ALIAS = {"英伟达": "NVDA", "美光": "MU", "博通": "AVGO", "微软": "MSFT", "谷歌": "GOOGL", "亚马逊": "AMZN", "Meta": "META",
            "AMD": "AMD", "Coherent": "COHR", "Lumentum": "LITE", "台积电": "TSM", "苹果": "AAPL", "特斯拉": "TSLA",
            "甲骨文": "ORCL", "英特尔": "INTC", "高通": "QCOM", "西部数据": "WDC", "希捷": "STX", "闪迪": "SNDK",
            "Vertiv": "VRT", "GE Vernova": "GEV", "Constellation": "CEG", "Vistra": "VST", "思科": "CSCO", "Arista": "ANET",
            "安费诺": "APH", "超微电脑": "SMCI", "戴尔": "DELL", "应用材料": "AMAT", "泛林": "LRCX", "科磊": "KLAC"}
US_ALIAS.update({"Nvidia": "NVDA", "NVIDIA": "NVDA", "Micron": "MU", "Broadcom": "AVGO", "Microsoft": "MSFT", "Alphabet": "GOOGL",
                 "Google": "GOOGL", "Amazon": "AMZN", "Apple": "AAPL", "Tesla": "TSLA", "Oracle": "ORCL", "Intel": "INTC",
                 "Qualcomm": "QCOM", "Western Digital": "WDC", "Seagate": "STX", "SanDisk": "SNDK", "Sandisk": "SNDK", "Cisco": "CSCO",
                 "Amphenol": "APH", "Supermicro": "SMCI", "Applied Materials": "AMAT", "Lam Research": "LRCX", "TSMC": "TSM"})


def _names():
    out = {}
    f = _os.path.join(_ROOT, "data", "a_stocks.json")
    if _os.path.exists(f):
        for c, n in (_json.load(open(f, encoding="utf-8")).get("names") or {}).items():
            if len(n) >= 3 and _os.path.exists(_os.path.join(_ROOT, "zh", "a-share", "stock", f"{c}.html")):
                out[n] = ("a", c)
    for n, t in US_ALIAS.items():
        if _os.path.exists(_os.path.join(_ROOT, "stock", f"{t}.html")):
            out[n] = ("us", t)
    return out


def related(page_html, lang, limit=18):
    """Chips linking every company the page names that has a page of its own."""
    zh = lang == "zh"
    body = page_html.split("</nav>", 1)[-1]
    text = _html.unescape(_re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", body, flags=_re.S))
    hits = []
    for n, (kind, c) in _names().items():
        k = len(_re.findall(r"\b" + _re.escape(n) + r"\b", text)) if n.isascii() else text.count(n)
        if k and (kind == "us" or zh):  # A-share pages are Chinese only
            hits.append((k, n, kind, c))
    if not hits:
        return ""
    seen, chips = set(), []
    for k, n, kind, c in sorted(hits, key=lambda x: -x[0]):
        if c in seen:
            continue
        seen.add(c)
        url = f"/zh/a-share/stock/{c}.html" if kind == "a" else f"{'/zh' if zh else ''}/stock/{c}.html"
        if zh and n.isascii():  # prefer the Chinese short name on Chinese pages
            n = next((k for k, v in US_ALIAS.items() if v == c and not k.isascii()), n)
        chips.append(f'<a href="{url}">{_html.escape(n)} <span>{c}</span></a>')
        if len(chips) >= limit:
            break
    return ('<style>.rel-st{max-width:1180px;margin:10px auto 34px;padding:0 24px}.rel-st h2{font-size:16px;color:#94a3b8;margin-bottom:10px}'
            '.rel-st div{display:flex;flex-wrap:wrap;gap:8px}.rel-st a{padding:6px 12px;border:1px solid #1e293b;border-radius:8px;'
            'color:#e2e8f0;font-size:13.5px;text-decoration:none}.rel-st a span{color:#64748b;font-family:Space Mono,monospace;font-size:12px}'
            '.rel-st a:hover{border-color:#00dc82}</style>'
            f'<section class="rel-st"><h2>{"文中提到的公司" if zh else "Companies mentioned"}</h2><div>{"".join(chips)}</div></section>')
