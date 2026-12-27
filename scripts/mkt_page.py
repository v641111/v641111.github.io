# -*- coding: utf-8 -*-
"""The parts a market's page is made of: /hk/ (gen_hk.py), /us/ and /a-share/ (zx_hub.py). Look and script: assets/zx/mkt.css, mkt.js, on top of hub.css."""
import html

esc = html.escape


def pc(v, d=1):
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.{d}f}%"


def cls(v):
    return "up" if v > 0 else "dn" if v < 0 else ""


def _t(zh):
    return lambda a, b: a if zh else b


def rng(n, on, zh):
    names = _t(zh)(["1 月", "3 月", "6 月", "今年", "1 年"], ["1M", "3M", "6M", "YTD", "1Y"])
    return f'<div class="sg" id="{n}">' + "".join(f'<button{" class=on" if v == on else ""} data-v="{v}">{x}</button>' for v, x in zip(("30", "91", "182", "ytd", "365"), names)) + "</div>"


def top(zh, crumbs, name, ix, note):
    """ix: [(key, name, level, day %)], three of them; then the map."""
    T = _t(zh)
    head = "".join(f'<div data-ix="{k}"><small>{n}</small><b class="n">{p:,.0f}</b><span class="n {cls(c)}">{pc(c, 2)}</span></div>' for k, n, p, c in ix)
    per = T(["今日", "近一周", "近一月", "近三月", "今年", "近一年"], ["Day", "Week", "Month", "3 months", "This year", "1 year"])
    return (f'<header class="htop hkm"><div>{crumbs}<h1>{name}</h1><p class="sub" id="now"></p></div><div class="ixs">{head}</div></header>'
            f'<div class="mct"><div class="sg" id="sg">' + "".join(f'<button{" class=on" if not n else ""} data-v="{n}">{x}</button>' for n, x in enumerate(per)) + '</div><span id="ms"></span></div>'
            f'<div class="tm" id="tm"></div><p class="nt hn">{note}</p>')


def indexes(zh, say):
    T = _t(zh)
    return f'<section><h2 id="ih">{T("指数走势", "The indexes")}</h2><p class="sub">{say}</p><div class="cts"><div class="ch" id="ik"></div>{rng("ir", "365", zh)}</div><svg class="pl" id="ip" role="img" aria-label="{T("指数走势", "Index lines")}"></svg></section>'


def sectors(zh, note, more=""):
    return f'<section class="light"><h2 id="sh">{_t(zh)("板块涨跌", "Sectors")}</h2><p class="sub" id="ss"></p><div class="tbw"><table class="n st" id="st"></table></div><p class="nt">{note}</p>{more}</section>'


def leaders(zh, url):
    return f'<a class="go" style="margin-right:28px" href="{url}">{_t(zh)("看各板块的龙头股", "See the leaders of each sector")}</a> '


def shares(zh, sets, groups):
    """sets: [names of the ready-made comparisons]; groups: [(sector, [(code, name)])] for the picker."""
    T = _t(zh)
    return (f'<section><h2 id="star">{T("明星股", "Shares people watch")}</h2><div class="cds" id="cd"></div>'
            f'<div class="cmp"><div class="cts"><h3 id="ch">{T("放在一起比", "Side by side")}</h3>{rng("cr", "ytd", zh)}</div>'
            f'<div class="cts"><div class="ch" id="ps">' + "".join(f'<button data-i="{n}">{x}</button>' for n, x in enumerate(sets) if x) + '</div>'
            f'<select id="ad" aria-label="{T("加一只股票", "Add a share")}"><option value="">{T("加一只股票", "Add a share")}</option>'
            + "".join(f'<optgroup label="{esc(s)}">' + "".join(f'<option value="{c}">{esc(n)}{"" if n == c else " " + c}</option>' for c, n in m) + "</optgroup>" for s, m in groups)
            + f'</select></div><svg class="pl" id="cp" role="img" aria-label="{T("个股走势对比", "Share price comparison")}"></svg><div class="tbw"><table class="n cpt" id="ct"></table></div><p class="nt" id="cn"></p></div></section>')
