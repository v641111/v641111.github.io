# -*- coding: utf-8 -*-
"""Page shell of the 2026-12 redesign: head, navigation, footer, shared files.

    assets/zx/zx.css, zx.js   shared look and helpers, one copy for every page
    assets/zx/<page>.css, .js what only that page needs

Pages built here carry no inline copy of the old CSS and no `.nlinks`, so
patch_section_nav.py leaves them alone: the menu comes from
generate_site.SECTIONS each time the page is rebuilt.
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402

g, esc = gh.g, gh.esc
_F = "https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..125,400..800"
FONTS = {"zh": _F + "&family=Noto+Sans+SC:wght@400;500;700;900&display=swap", "en": _F + "&display=swap"}


def asset(name):
    """URL of a file in assets/zx with a content hash, so an edit reaches readers at once."""
    with open(os.path.join(ROOT, "assets", "zx", name), "rb") as f:
        return f"/assets/zx/{name}?v={hashlib.md5(f.read().replace(bytes([13, 10]), bytes([10]))).hexdigest()[:8]}"


def dumps(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def nav(lang, path, current=None, other=None):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    desk, flat = [], []
    for key, en, zhn, items in g.SECTIONS:
        home, label = g.loc(g.SECTION_HOME[key], p), zhn if zh else en
        links = "".join(f'<a href="{g.loc(h, p)}"{" aria-current=page" if h == current else ""}>{b if zh else a}</a>' for h, a, b in items)
        on = ' class="on"' if current in (key, g.SECTION_HOME[key]) or any(h == current for h, *_ in items) else ""
        desk.append(f'<div><a{on} href="{home}">{label}</a><div class="dd">{links}</div></div>')
        flat.append(f'<div><a href="{home}">{label}</a><span>{links}</span></div>')
    flat.append(f'<div><a href="{p}/about.html">{"关于" if zh else "About"}</a><span><a href="/zh/blog/">{"博客" if zh else "Blog (Chinese)"}</a><a href="{p}/contact.html">{"联系我们" if zh else "Contact us"}</a></span></div>')
    other = other or (path[3:] if zh else "/zh" + path)
    return (f'<nav id="nav"><a href="{p}/" class="logo" aria-label="{"珍興資本首页" if zh else "ZX Capital home"}">{g.logo_img(40)}</a>'
            f'<div class="mn">{"".join(desk)}</div><a class="ct" href="{p}/contact.html">{"联系我们" if zh else "Contact us"}</a><a class="lbtn" href="{other}">{"EN" if zh else "中文"}</a>'
            f'<button class="mb" id="mbt" aria-expanded="false" aria-controls="sheet">{"菜单" if zh else "Menu"}</button></nav>'
            f'<div class="sheet" id="sheet">{"".join(flat)}</div>')


def footer(lang, links=True):
    """The site footer; links=False drops the link columns (the homepage lists every tool just above)."""
    f = g.footer(lang)
    if not links:
        f = re.sub(r'<div class="zf-cols">.*?</div></div></div>(?=<div class="zf-bot">)', "</div>", f, count=1, flags=re.S)
        assert "zf-cols" not in f
        f = f.replace('class="zf"', 'class="zf zf-none"', 1)
    return f


def _head(lang, *css):
    """Fonts and stylesheets of the new design, in place of the old inline copy."""
    return ('<meta name="theme-color" content="#0c0d20"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            f'<link rel="stylesheet" href="{FONTS[lang]}" media="print" onload="this.media=\'all\'">'
            f'<noscript><link rel="stylesheet" href="{FONTS[lang]}"></noscript>'
            + "".join(f'<link rel="stylesheet" href="{asset(c)}">' for c in css))


def _old_head():
    return f'{g.FONTS}\n<style>{g.CSS}</style><style id="zx-site">{g.SITE_CSS}</style>'


# ---------------------------------------------------------------- pages still built from the old markup
_HEX = {}
for _to, _from in {
    "#0c0d20": "06080d 04060a 080b12 080b11 0a0d13 0a0e15", "#15172f": "0b0f16 0d1117 0e131b 0f141d 0d1219 11161f 0d1520 0b111c 141a24 121824",
    "#20234a": "111827 111824 1b2333 1b2231 202838 1d2534", "#2b2e58": "161d2a 1c2433 1e2636 223049 1e293b 263041 243041",
    "#3d4178": "2a3446 334155 3a4556 2a3344 2c3850 2a3a4c 3f4a5a", "#f0f1ff": "f1f5f9 e2e8f0 e8edf5", "#d3d5f0": "cbd5e1 d5dde8",
    "#b3b6da": "94a3b8 a8b3c4 7c8798", "#8487b3": "64748b 5d6b7f 5a6678 4b5567 475569",
    "#a684e6": "00dc82", "#c3aef0": "5ff0b4", "#8f6fd6": "00b36b 39b98a", "#0c0d21": "04120b",
    "#f2b56b": "f0a050 fbbf24", "#7cd6f0": "60a5fa 22d3ee", "#e08bc6": "a78bfa f472b6", "#ff5f6e": "f45c74 f04a5a ff4d6a", "#2ecf90": "16c784",
}.items():
    _HEX.update({"#" + _k: _to for _k in _from.split()})
_RGB = {"0,220,130": "166,132,230", "95,240,180": "195,174,240", "22,29,42": "43,46,88", "148,163,184": "179,182,218", "100,116,139": "132,135,179",
        "6,8,13": "12,13,32", "8,11,17": "12,13,32", "10,14,21": "12,13,32", "11,15,22": "21,23,47", "13,17,24": "21,23,47",
        "240,160,80": "242,181,107", "96,165,250": "124,214,240", "240,74,90": "255,95,110", "244,92,116": "255,95,110"}
_PAT = re.compile(r"#[0-9a-fA-F]{6}\b|rgba\(\s*\d+\s*,\s*\d+\s*,\s*\d+")
_MONO = re.compile(r"""\\?['"]?(?:Space Mono|Playfair Display)\\?['"]?(?:\s*,\s*(?:\\?['"]Courier New\\?['"]|monospace|Georgia|serif))*""")


def recolour(s):
    """Old palette and typefaces to the new ones, in CSS, markup and scripts alike."""
    def sub(m):
        t = m.group(0)
        if t[0] == "#":
            return _HEX.get(t.lower(), t)
        k = ",".join(x.strip() for x in t[5:].split(","))
        return "rgba(" + _RGB.get(k, k)
    return _MONO.sub("var(--num)", _PAT.sub(sub, s)).replace("'DM Sans',", "'Archivo',")


def reskin(h, lang, path, current=None, css=(), js=(), other=None, data=None, share=False):
    """A finished page in the old markup, moved into the new design.

    Head, menu and colours are swapped here; assets/zx/old.css holds the rules the old
    markup relies on and board.css lays them out in the new look. The page's own
    <style> and <script> stay, recoloured. `css`/`js` name extra files in assets/zx.
    `share` puts a save-and-share button beside the title of every ZT chart (rshare.js).
    """
    if share:
        h = re.sub(r'(<div class="uch">)(<h4>(.*?)</h4>)', lambda m: f'{m[1]}<div class="uhd">{m[2]}{share_button(lang, "live", re.sub(r"<[^>]+>", "", m[3]))}</div>', h)
        css, js = ("shr.css", *css), (*js, "share.js", "rshare.js")
    assert _old_head() in h
    h = h.replace(_old_head(), "@@HEAD@@").replace(f"<style>{gh.HOME_CSS}</style>", "")
    a, z = h.index('<nav class="nav">'), h.index('<footer class="zf">')
    main = h[h.index("</nav>", a) + 6:z]
    h = h[:a] + "@@NAV@@" + '<main class="old">' + main + "</main>" + h[z:]
    # data blocks keep their bytes: gen_cb_bonds reads its own page back tomorrow
    parts = re.split(r'(<script type="application/(?:ld\+)?json".*?</script>)', h, flags=re.S)
    h = "".join(x if i % 2 else recolour(x) for i, x in enumerate(parts))
    h = h.replace("@@HEAD@@", _head(lang, "zx.css", "old.css")).replace("@@NAV@@", nav(lang, path, current, other))
    h = h.replace("</head>", "".join(f'<link rel="stylesheet" href="{asset(c)}">' for c in ("board.css", *css)) + "</head>", 1)
    return h.replace("</footer>", '</footer><div class="tip n" id="tip"></div>' + (f"<script>var HD={dumps(data)}</script>" if data is not None else "") + "".join(f'<script src="{asset(x)}"></script>' for x in ("zx.js", *js)), 1)


def share_button(lang, key=None, label=""):
    """Top right of the page header, or, with a key, in the flow beside one chart of several;
    what it draws is up to the page's own script."""
    at = f'class="shr in" data-s="{key}" aria-label="{("保存或分享：" if lang == "zh" else "Save or share: ") + label}"' if key else 'class="shr" id="shr"'
    return (f'<button {at} type="button"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 10V1.8M4.8 4.8 8 1.6l3.2 3.2M2 9v4.2A1.3 1.3 0 0 0 3.3 14.5h9.4a1.3 1.3 0 0 0 1.3-1.3V9"/></svg>'
            f'{"保存 / 分享" if lang == "zh" else "Save / share"}</button>')


def page(lang, title, desc, path, body, name, data, current=None, ld=None, extra_js=(), links=True, other=None, share=False, css=()):
    """Write one page. `name` is the pair assets/zx/<name>.css and .js; `data` becomes the global D.
    `other` is where the language switch leads when the page exists in one language only.
    `share` adds the save-and-share picture (share.js); the body then holds share_button(). "chart" leaves
    out share.css, which also styles the IPO tools' header."""
    h = g.head(title, desc, path, lang)
    if other:
        h = re.sub(r'<link rel="alternate" hreflang="[^"]*"[^>]*>\n?', "", h)
    assert _old_head() in h
    h = h.replace(_old_head(), _head(lang, "zx.css", *css, name + ".css", *(["shr.css" if share == "chart" else "share.css"] if share else [])))
    extra_js = (*extra_js, *(["share.js"] if share else []))
    h += nav(lang, path, current, other) + body + footer(lang, links) + '<div class="tip n" id="tip"></div>'
    h += f"<script>var D={dumps(data)}</script>"
    h += "".join(f'<script src="{asset(x)}"></script>' for x in ("zx.js", *extra_js, name + ".js"))
    if ld:
        h += '<script type="application/ld+json">' + json.dumps(seo.dataset_fix(ld, lang), ensure_ascii=False).replace("</", "<\\/") + "</script>"
    g.page(path.strip("/") if path.endswith(".html") else path.strip("/") + "/index.html" if path != "/" else "index.html", h + "</body></html>")
