"""Layout of the industry reports in the new design (called just before zx_ui.reskin).

The generators write one flat run of headings, notes, charts and tables. `report`
turns that into: a first screen with the topic, one headline figure and one chart
edge to edge; a chapter bar that stays in view; one section per heading, one of
them on the light ground.
"""
import re

import zx_ui

JS = ("read.js", "share.js", "rshare.js")
CSS = ("shr.css", "read.css")


def _block(h, start, tag="div"):
    """End index of the element that opens at `start`."""
    d = 0
    for m in re.compile(rf"<(/?){tag}\b").finditer(h, start):
        d += -1 if m[1] else 1
        if d == 0:
            return h.index(">", m.start()) + 1
    raise ValueError("unclosed " + tag)


def _take(h, start, tag="div"):
    e = _block(h, start, tag)
    return h[start:e], h[:start] + h[e:]


def titled(lang, tag, kind, label, cls="uhd"):
    """A chart's title with its save-and-share button; assets/zx/rshare.js draws a picture for each kind."""
    return f'<div class="{cls}">{tag}{zx_ui.share_button(lang, kind, re.sub(r"<[^>]+>", "", label))}</div>'


def report(h, lang, chart=None, kpis="ukp", kpi=0, light=(), photo=False, short=None):
    """chart: id inside the .uch holder to lift into the first screen, or a regex that finds its holder.
    kpi: which figure of the first .`kpis` row is the headline. light: numbers (from 0) of the chapters on
    the light ground. photo: the report opens on a figure. short: {heading: shorter name for the bar}."""
    zh = lang == "zh"
    h = re.sub(r'(<div class="(uch|lm-ch)[^"]*">)(<h4>(.*?)</h4>)',
               lambda m: m[1] + titled(lang, m[3], "live" if m[2] == "uch" else "drawn", m[4]), h)
    a = h.index('<header class="hub-h">')
    ends = [i for i in (h.find("<style>.rel-st"), h.find('<footer class="zf">')) if i > 0]
    z = h.rindex("</div>", 0, min(ends))
    body = h[a:z]
    head, body = _take(body, 0, "header")

    big = row = top = pic = ""
    if kpis:
        i = body.index(f'<div class="{kpis}">')
        row, body = _take(body, i)
        cells = re.findall(r"<div>.*?</div>", row, flags=re.S)
        while body.find(f'<div class="{kpis}">') in range(body.index("<h2")):  # a second row joins the first
            row, body = _take(body, body.index(f'<div class="{kpis}">'))
            cells += re.findall(r"<div>.*?</div>", row, flags=re.S)
        big = cells.pop(kpi).replace("<div>", '<div class="rbig">', 1)
        row = f'<div class="ukp">{"".join(cells)}</div>'
    if chart:
        m = re.search(chart, body) if not re.fullmatch(r"[\w-]+", chart) else None
        i = m.start() if m else body.rindex('<div class="uch">', 0, body.index(f'id="{chart}"'))
        home = re.findall(r"<h2[^>]*>([^<]*)", body[:i])[-1:]
        top, body = _take(body, i)
        # a chapter that held nothing but this chart goes with it, its note under the chart
        rest = [c for c in re.split(r"(?=<h2[ >])", body) if re.fullmatch(r'<h2[^>]*>[^<]*</h2><p class="tcap"[^>]*>(?:(?!<p|<div).)*</p>\s*', c, flags=re.S)]
        old = f'id="{chart}"' in top and next((c for c in rest if re.match(r"<h2[^>]*>([^<]*)", c)[1] in home), "")
        if old:
            body = body.replace(old, "", 1)
            top += old[old.index("</h2>") + 5:]
        top = f'<div class="rch">{top}</div>'
    if photo:
        i = body.index("<figure")
        pic, body = _take(body, i, "figure")
        j = body.index('<p class="tcap"')
        cred, body = _take(body, j, "p")
        pic += cred.replace('class="tcap"', 'class="rcred"', 1)

    if '<div class="oc-warn">' in body:  # the medical warning stays above every figure
        warn, body = _take(body, body.index('<div class="oc-warn">'))
        top = warn + top
    if '<section class="zx-hero">' in body:  # the memory page draws its own first chart
        top, body = _take(body, body.index('<section class="zx-hero">'), "section")

    parts = re.split(r"(?=<h2[ >])", body)
    lead, chap = parts[0], parts[1:]
    names = [re.sub(r"<[^>]+>", "", re.match(r"<h2[^>]*>(.*?)</h2>", c, flags=re.S)[1]) for c in chap]
    short = short or {}
    bar = "".join(f'<a href="#c{i + 1}">{short.get(n, re.split("[：:]", n)[0])}</a>' for i, n in enumerate(names))
    secs = "".join(f'<section class="rs{" light" if i in light else ""}" id="c{i + 1}">{re.sub(r"^<h2[^>]*>", "<h2>", c)}</section>'
                   for i, c in enumerate(chap))
    out = (f'<div class="rtop{" pic" if photo else ""}">{pic}{head}{big}</div>{top}{row}'
           f'<nav class="rnav" aria-label="{"本页目录" if zh else "On this page"}">{bar}</nav><div class="rlead">{lead}</div>{secs}')
    return h[:a] + out + h[z:]
