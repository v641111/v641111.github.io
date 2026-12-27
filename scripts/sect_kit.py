# -*- coding: utf-8 -*-
"""Parts shared by the newer industry sections (gen_industry_commodities.py, gen_industry_spacex.py).

A section subclasses Sect, sets base, pages, name, title and file, and writes each page with self.write(). Page parts
come from gen_industry_tesla.py; charts are data drawn by assets/zx/plot.js; styles are tesla.css and sect.css.
"""
import datetime as dt
import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
import gen_industry_tesla as te  # noqa: E402

esc = html.escape
sec, svg, ctl, tiles, bars, table, head, faq, foot, pct, cls = te.sec, te.svg, te.ctl, te.tiles, te.bars, te.table, te.head, te.faq, te.foot, te.pct, te.cls
CUR = {"USD": "$", "EUR": "€", "JPY": "¥", "CNY": "¥", "HKD": "HK$", "GBp": "£"}


class Sect:
    base = "/industry/x/"
    pages = []                                                          # [(path, English, Chinese)], the first is the overview
    name = "x"                                                          # assets/zx/<name>.js and .css
    title = ("x", "x")                                                  # Chinese, English

    def __init__(self, lang):
        self.lang, self.zh, self.p = lang, lang == "zh", "/zh" if lang == "zh" else ""
        self.asof = ""

    def T(self, a, b):
        return a if self.zh else b

    def day(self, s, year=False):
        return te.day(s, self.zh, year) if len(s) == 10 else te.month(s, self.zh) if len(s) == 7 else s

    def col(self, v, d=0, t=None):
        """A change, coloured."""
        return "—" if v is None else f'<span class="{cls(v)}">{t or pct(v, d)}</span>'

    def link(self, u, t):
        return f'<a href="{u if u.startswith("http") else self.p + u}">{t}</a>'

    def tabs(self, cur):
        p, T = self.p, self.T
        nm, sn = next(c if self.zh else e for u, e, c in self.pages if u == cur), T(*self.title)
        bc = f'<a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/industry/">{T("行业研究", "Industry")}</a><span>/</span>' + (f'<a href="{p}{self.base}">{sn}</a><span>/</span>{nm}' if cur != self.base else sn)
        return (f'<div class="bar1"><div class="cr">{bc}</div><nav class="btb" aria-label="{sn}">' + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{c if self.zh else e}</a>' for u, e, c in self.pages) + "</nav></div>"
                "<script>(function(n){var a=n.querySelector('[aria-current]');n.scrollLeft=a.offsetLeft-n.offsetLeft-(n.clientWidth-a.offsetWidth)/2})(document.querySelector('.btb'))</script>")

    def write(self, cur, title, desc, body, qas, ch=None, alt=None, js=None):
        p, T = self.p, self.T
        path = p + cur
        nm = next(c if self.zh else e for u, e, c in self.pages if u == cur)
        trail = [(T("首页", "Home"), p + "/"), (T("行业研究", "Industry"), p + "/industry/"), (T(*self.title), p + self.base)] + ([(nm, path)] if cur != self.base else [])
        title += T(" | 珍兴资本", " | ZX Capital")
        ld = te.seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": te.DOMAIN + path, "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "ZX Capital"}}, trail, qas, self.asof)
        data = dict(js or {}, ch=ch or {}, file="zx-" + self.name)
        if alt:
            data["alt"] = alt
        te.zx_ui.page(self.lang, title, desc if self.zh else desc[:300], path, f'<main class="tl {self.name}">{self.tabs(cur)}{body}</main>', self.name, data, cur if cur == self.base else "industry", ld,
                      extra_js=("plot.js",), css=("btabs.css", "shr.css", "tesla.css", "sect.css"))
        return path

    def entries(self, W):
        """The overview's rows, one for each page: W[page] = (figure, line under it, sentence)."""
        h = ""
        for u, e, c in self.pages[1:]:
            n, s, t = W[u.split("/")[-1][:-5]]
            h += f'<a href="{self.p}{u}"><h3>{c if self.zh else e}</h3><p>{t}</p><span><b class="n">{n}</b><small>{s}</small></span></a>'
        return f'<section class="es"><h2>{self.T("先看结论", "The short version")}</h2><div class="ent">{h}</div></section>'

    def news(self, rows):
        return '<ul class="nws">' + "".join(f'<li><time>{r["date"]}</time><p>{r["zh" if self.zh else "en"]}' + (f' <a href="{r["url"]}" target="_blank" rel="noopener">{esc(r["src"])}</a>' if r.get("url") else "") + "</p></li>" for r in rows) + "</ul>"

    def two(self, a, b, light=True):
        """Two columns: (heading, body) each."""
        return f'<section{" class=light" if light else ""}><div class="tw2">' + "".join(f"<div><h2>{h}</h2>{x}</div>" for h, x in (a, b)) + "</div></section>"

    def stocktable(self, groups, R, cid="stk", title=None, sub=None, light=False, ch=None):
        """Quotes of the companies in `groups` (content/*.json), largest first; R is update_power.stocks()['rows']."""
        T, z = self.T, "zh" if self.zh else "en"
        td = lambda v, d=0: "—" if v is None else self.col(v, d)  # noqa: E731
        body, L = "", []
        for g in groups:
            ss = sorted((s for s in g["rows"] if s[0] in R), key=lambda s: -(R[s[0]].get("cap") or 0))
            if len(groups) > 1:
                body += f'<tr class="gh"><td class="l" colspan="9"><b>{g[z]}</b><span>{g["zd" if self.zh else "ed"]}</span></td></tr>'
            for s in ss:
                r, n = R[s[0]], esc(s[1 if self.zh else 2])
                a = os.path.join("zh", "a-share", "stock", s[0][:6] + ".html")
                u = f"{self.p}/stock/{s[0]}.html" if os.path.exists(os.path.join(ROOT, "stock", s[0] + ".html")) else "/" + a.replace(os.sep, "/") if self.zh and s[0][-3:] in (".SS", ".SZ") and os.path.exists(os.path.join(ROOT, a)) else None
                cap = r.get("cap")
                L.append((r["ytd"], n))
                body += (f'<tr><td class="l">{f"<a href={chr(34)}{u}{chr(34)}>{n}</a>" if u else n}<small>{esc(s[3 if self.zh else 4])}</small></td><td>{CUR.get(r["cur"], "")}{r["px"]:,.{0 if r["px"] >= 1000 else 2}f}</td><td>{td(r["d1"], 1)}</td><td>{td(r["m1"])}</td><td>{td(r["ytd"])}</td><td>{td(r["y3"])}</td><td>{td(r["dd"])}</td>'
                         f'<td>{r["fpe"] or "—"}</td><td>{"—" if not cap else T(f"{cap * 10:,.0f} 亿", f"${cap:,.0f}B" if cap >= 10 else f"${cap:.1f}B")}</td></tr>')
        L = sorted((x for x in L if x[0] is not None), reverse=True)
        if ch is not None and L:
            m = max(abs(v) for v, _ in L) or 1
            ch[cid] = dict(t="rows", sub=T("今年涨跌", "This year"), r=[dict(n=n, v=abs(v) / m, t=pct(v, 0), s="", c="a" if v > 0 else "g") for v, n in (L if len(L) < 11 else [*L[:6], *L[-4:]])], o=dict(val=80, lab=190))
        hd = [T("公司", "Company"), T("股价", "Price"), T("最近一天", "Last day"), T("近 1 月", "1 month"), T("今年", "This year"), T("三年", "3 years"), T("距一年高点", "From high"), T("预期市盈率", "Forward P/E"), T("市值", "Value")]
        return sec(title, sub or T("市值折算成美元。", "Market values in US dollars."), '<div class="tw"><table class="tb stt"><thead><tr>' + "".join(f'<th{" class=l" if i == 0 else ""}>{h}</th>' for i, h in enumerate(hd)) + f"</tr></thead><tbody>{body}</tbody></table></div>", cid if ch is not None else None, light)
