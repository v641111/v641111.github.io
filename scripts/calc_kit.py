# -*- coding: utf-8 -*-
"""Pieces shared by the calculator pages (portfolio_page.py, calc_pages.py, gen_fire_cities.py, gen_options_edu.py): settings written into a sentence, sliders
with a number beside them, sections with a share button, questions and links. Looks: assets/zx/calc.css; script: calc.js."""
import seo
import zx_ui

DOMAIN = "https://zxcapitalgroup.com"
esc = zx_ui.esc
TOOLS = [("compound.html", "复利计算器", "Compound interest"), ("portfolio.html", "投资组合回测", "Portfolio backtest"), ("fire.html", "FIRE 计算器", "FIRE calculator"), ("fire-cashflow.html", "FIRE 现金流", "FIRE cash flow"),
         ("freedom.html", "财富自由计算器", "Money runway"), ("cost-of-living.html", "生活成本比较", "Cost of living"), ("", "全部工具", "All tools")]


class Kit:
    def __init__(self, lang, file):
        self.lang, self.zh, self.file = lang, lang == "zh", file
        self.p = "/zh" if self.zh else ""
        self.url = "/calculator/" + file
        self.path = self.p + self.url

    def T(self, a, b):
        return a if self.zh else b

    def sel(self, i, label, options):
        return f'<select id="{i}" aria-label="{label}">' + "".join(f'<option value="{v}">{t}</option>' for v, t in options) + "</select>"

    def cur(self):
        s = [("¥", "¥"), ("$", "$"), ("HK$", "HK$")] if self.zh else [("$", "$"), ("¥", "¥"), ("HK$", "HK$")]
        return self.sel("cur", self.T("货币符号", "Currency sign"), s)

    def money(self, i, label, v, sign='<i class="cy"></i>'):
        return f'<span class="mo">{sign}<input id="{i}" aria-label="{label}" data-m="1" inputmode="numeric" autocomplete="off" value="{v:,}"></span>'

    def num(self, i, label, v, unit="", step=1):
        return f'<span class="mo"><input id="{i}" aria-label="{label}" data-s="{step}" inputmode="decimal" autocomplete="off" value="{v}">{f"<i>{unit}</i>" if unit else ""}</span>'

    def knob(self, label, field, i, colour, rng=None):
        """A named number with a slider under it; rng is (min, max, step), or None for money, whose steps calc.js sets."""
        a = 'min="{}" max="{}" step="{}"'.format(*rng) if rng else 'data-m="1"'
        return (f'<div class="kn" id="k_{i}" style="--c:{colour}"><label for="{i}">{label}</label>{field}'
                f'<input type="range" class="rg" id="r_{i}" aria-label="{label}" {a}></div>')

    def head(self, title, line):
        return f'<header class="ph"><h1>{title}</h1><p>{line}</p></header>'

    def sec(self, k, body, cls=""):
        return f'<section class="{cls}" id="s_{k}"><div class="shead"><div><h2 id="h_{k}"></h2><p class="sub" id="t_{k}"></p></div><span id="b_{k}"></span></div>{body}</section>'

    def chart(self, i, label):
        return f'<svg id="{i}" class="pc" role="img" aria-label="{label}"></svg>'

    def faq(self, qas, extra=(), raw=""):
        """raw: more <details> with markup of their own, after the plain questions."""
        q = "".join(f'<details{"" if i else " open"}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>' for i, (a, b) in enumerate(qas))
        k = [(u, self.T(a, b)) for u, a, b in extra] + [(f"/calculator/{f}", self.T(a, b)) for f, a, b in TOOLS if f != self.file]
        return (f'<section class="qa"><h2>{self.T("常见问题", "Questions")}</h2><div>{q}{raw}<p class="lk">' + "".join(f'<a class="go" href="{self.p}{u}">{t}</a>' for u, t in k)
                + f'</p><p class="nt">{self.T("只用于学习和参考，不构成投资建议。", "For learning only, not investment advice.")}</p></div></section>')

    def write(self, name, seo_title, title, desc, body, data, qas, cls="", extra=(), raw="", ld=None):
        ld = seo.ld(ld or {"@type": "WebApplication", "name": title, "description": desc, "url": DOMAIN + self.path, "applicationCategory": "FinanceApplication", "operatingSystem": "Web",
                     "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
                    [(self.T("首页", "Home"), self.p + "/"), (self.T("工具", "Tools"), self.p + "/calculator/"), (title, self.path)], qas)
        zx_ui.page(self.lang, f'{seo_title} | {self.T("珍兴资本", "ZX Capital")}', desc[:155], self.path, f'<main class="cal {cls}">{body}{self.faq(qas, extra, raw)}</main>', name, data, self.url, ld,
                   extra_js=("calc.js",), css=("calc.css",))
        return self.path
