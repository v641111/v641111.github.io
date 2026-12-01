#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Put the four data tools into one navigation group across every ZX Capital
property, so they sit at the same level wherever you are:

    估值看板 / A股期权 / 美股期权 / LOF套利

On the main site the existing "Valuation" nav item becomes a hover dropdown
holding all four (keeping the top row at nine items); the three sub-sites get
the same dropdown spliced into their own nav. The sub-sites carry a different
token set (--sf/--tx/#22e09a) from the main site (--card/--tm/#00dc82), so the
dropdown CSS uses literal colours rather than variables and looks identical on
both.

    python scripts/patch_screener_nav.py [--check]

Idempotent: safe to re-run after the site is regenerated.
"""
import os
import re
import sys

CHECK = "--check" in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # zxcapital-site
DESKTOP = os.path.dirname(ROOT)

VALUATION = "https://zxcapitalgroup.com/valuation/"
OPTIONS = "https://options.zxcapitalgroup.com/"
USOPTION = "https://usoption.zxcapitalgroup.com/"
LOF = "https://lof.zxcapitalgroup.com/"

LABELS = {
    "en": dict(group="Screeners", val="Valuation", opt="A-Share Options",
               us="US Options", lof="LOF Arbitrage"),
    "zh": dict(group="筛选器", val="估值看板", opt="A股期权",
               us="美股期权", lof="LOF套利"),
}

CSS = """
.ndrop{position:relative;display:inline-block}
.ndrop .ndt{color:#94a3b8;font-size:13px;font-weight:500;cursor:default;white-space:nowrap;transition:color .2s}
.ndrop .ndt i{font-style:normal;font-size:9px;margin-left:4px;opacity:.75}
.ndrop:hover .ndt,.ndrop:focus-within .ndt{color:#00dc82}
.ndrop::after{content:"";position:absolute;top:100%;left:0;right:0;height:12px}
.ndm{position:absolute;top:calc(100% + 11px);left:50%;transform:translateX(-50%) translateY(-5px);
min-width:178px;background:#0d1117;border:1px solid #1e2636;border-radius:11px;padding:6px;
box-shadow:0 14px 38px rgba(0,0,0,.55);opacity:0;visibility:hidden;
transition:opacity .16s,transform .16s,visibility .16s;z-index:200}
.ndrop:hover .ndm,.ndrop:focus-within .ndm{opacity:1;visibility:visible;transform:translateX(-50%) translateY(0)}
.ndm a{display:block;padding:9px 13px;border-radius:8px;font-size:13px;color:#94a3b8;
white-space:nowrap;text-decoration:none;transition:background .15s,color .15s}
.ndm a:hover{background:rgba(0,220,130,.1);color:#00dc82}
.ndm a.ndcur{color:#00dc82;font-weight:700;background:rgba(0,220,130,.07)}
.mmenu .ndgrp{display:block;padding:10px 0 4px;font-size:10px;letter-spacing:.09em;
text-transform:uppercase;color:#64748b}
@media(max-width:768px){.ndrop{display:none!important}}
"""
CSS_MARK = ".ndrop{position:relative"


def dropdown(lang, current=None, val_href=VALUATION):
    """The desktop nav item. `current` marks the site you are already on."""
    L = LABELS[lang]
    items = [("val", val_href, L["val"]), ("opt", OPTIONS, L["opt"]),
             ("us", USOPTION, L["us"]), ("lof", LOF, L["lof"])]
    links = "".join(
        f'<a href="{href}"{" class=\"ndcur\"" if key == current else ""}>{text}</a>'
        for key, href, text in items)
    return (f'<span class="ndrop" tabindex="0"><span class="ndt">{L["group"]}<i>&#9662;</i></span>'
            f'<span class="ndm">{links}</span></span>')


def flat(lang, current=None, val_href=VALUATION):
    """The mobile-menu equivalent: a labelled group of plain links."""
    L = LABELS[lang]
    items = [("val", val_href, L["val"]), ("opt", OPTIONS, L["opt"]),
             ("us", USOPTION, L["us"]), ("lof", LOF, L["lof"])]
    links = "".join(
        f'<a href="{href}"{" class=\"ndcur\"" if key == current else ""}>{text}</a>'
        for key, href, text in items)
    return f'<span class="ndgrp">{L["group"]}</span>{links}'


def add_css(src):
    if CSS_MARK in src:
        return src
    i = src.find("</style>")
    return src if i < 0 else src[:i] + CSS + src[i:]


# ---------------------------------------------------------------- main site
# the per-page nav currently holds a single Valuation anchor, inserted by
# patch_nav_valuation.py; swap it for the group
MAIN_RE = re.compile(r'<a href="(/zh)?/valuation/">(?:Valuation|估值)</a>')


def patch_main():
    changed = skipped = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", ".claude")]
        for fn in filenames:
            if not fn.endswith(".html"):
                continue
            p = os.path.join(dirpath, fn)
            src = out = open(p, encoding="utf-8").read()

            if MAIN_RE.search(out):
                # the mobile menu is the tail of the markup; the desktop row
                # gets a dropdown, the mobile menu a flat labelled group
                cut = out.find('class="mmenu"')
                if cut < 0:
                    cut = len(out)
                head, tail = out[:cut], out[cut:]

                def sub(txt, builder):
                    def one(m):
                        lang = "zh" if m.group(1) else "en"
                        vh = f'{m.group(1) or ""}/valuation/'
                        return builder(lang, current="val", val_href=vh)
                    return MAIN_RE.sub(one, txt)

                out = sub(head, dropdown) + sub(tail, flat)

            if "ndrop" in out:
                out = add_css(out)

            if out != src:
                if not CHECK:
                    open(p, "w", encoding="utf-8", newline="").write(out)
                changed += 1
            else:
                skipped += 1
    print(f"main site html: {changed} patched, {skipped} skipped")


def patch_generator():
    """Keep generate_site.py in step, since the site is regenerated piecemeal."""
    p = os.path.join(ROOT, "generate_site.py")
    src = open(p, encoding="utf-8").read()
    out = src

    # nav() is itself an f-string, so the group can be interpolated directly
    nav_old = """<a href="{p}/valuation/">{lbl['val']}</a>"""
    if nav_old in out:
        out = out.replace(nav_old, "{dropdown_nav(lang, p)}")

    # the footer is a flat list; give it the other three alongside Valuation
    foot_old = '<a href="{p}/valuation/">{"估值" if lang=="zh" else "Valuation"}</a>'
    foot_new = (foot_old +
                '<a href="https://options.zxcapitalgroup.com/">{"A股期权" if lang=="zh" else "A-Share Options"}</a>'
                '<a href="https://usoption.zxcapitalgroup.com/">{"美股期权" if lang=="zh" else "US Options"}</a>'
                '<a href="https://lof.zxcapitalgroup.com/">{"LOF套利" if lang=="zh" else "LOF Arbitrage"}</a>')
    if foot_old in out and "usoption.zxcapitalgroup.com" not in out:
        out = out.replace(foot_old, foot_new)

    helper = '''
SCREENER_LINKS = [
    ("val", None, "Valuation", "估值看板"),
    ("opt", "https://options.zxcapitalgroup.com/", "A-Share Options", "A股期权"),
    ("us",  "https://usoption.zxcapitalgroup.com/", "US Options", "美股期权"),
    ("lof", "https://lof.zxcapitalgroup.com/", "LOF Arbitrage", "LOF套利"),
]


def dropdown_nav(lang, p, flat=False):
    """The four data tools as one nav group (see scripts/patch_screener_nav.py).

    flat=True is the mobile-menu form: the dropdown is display:none below
    768px, so the burger menu needs plain links instead of the hover panel.
    """
    grp = "筛选器" if lang == "zh" else "Screeners"
    out = []
    for key, href, en, zh in SCREENER_LINKS:
        h = f"{p}/valuation/" if href is None else href
        cur = ' class="ndcur"' if key == "val" else ""
        out.append(f'<a href="{h}"{cur}>{zh if lang == "zh" else en}</a>')
    if flat:
        return f'<span class="ndgrp">{grp}</span>' + "".join(out)
    return ('<span class="ndrop" tabindex="0"><span class="ndt">' + grp +
            '<i>&#9662;</i></span><span class="ndm">' + "".join(out) + '</span></span>')

'''
    if "def dropdown_nav(" not in out:
        anchor = "def nav(lang='en', prefix=''):"
        out = out.replace(anchor, helper + anchor, 1)
    else:
        # keep an already-inserted helper in step with this file
        out = re.sub(r"def dropdown_nav\(lang, p\):.*?\n\n\ndef nav\(",
                     helper.lstrip("\n") + "\ndef nav(", out, count=1, flags=re.S)

    # the mobile menu must use the flat form: .ndrop is hidden under 768px,
    # so a dropdown there leaves the burger menu with no screener links at all
    mm = re.search(r'(<div id="mm" class="mmenu">.*?)\{dropdown_nav\(lang, p\)\}', out, re.S)
    if mm:
        out = out[:mm.start()] + mm.group(1) + "{dropdown_nav(lang, p, True)}" + out[mm.end():]

    if "ndrop{position:relative" not in out:
        # the shared CSS blob every generated page inlines
        out = out.replace("@media(max-width:768px){.nlinks{display:none!important}",
                          CSS.strip().replace("\n", "") +
                          "@media(max-width:768px){.nlinks{display:none!important}", 1)

    if out == src:
        print("generate_site.py: already patched")
        return
    if not CHECK:
        open(p, "w", encoding="utf-8", newline="").write(out)
    print("generate_site.py: patched")


# ---------------------------------------------------------------- sub-sites
SUBS = [
    ("options-site", "opt"),
    ("usoption-site", "us"),
    ("lof-site", "lof"),
]
NLINKS_RE = re.compile(r'(<div class="nlinks">)(.*?)(</div>)', re.S)
MMENU_RE = re.compile(r'(<div id="mm" class="mmenu">)(.*?)(</div>)', re.S)

SUB_BASE = ('<a href="https://zxcapitalgroup.com/etf/">ETF</a>'
            '<a href="https://zxcapitalgroup.com/stock/">Stocks</a>'
            '<a href="https://zxcapitalgroup.com/crypto/">Crypto</a>')
SUB_TAIL = '<a href="https://zxcapitalgroup.com/calculator/">Tools</a>'


def patch_subs():
    for folder, key in SUBS:
        p = os.path.join(DESKTOP, folder, "index.html")
        if not os.path.exists(p):
            print(f"{folder}: index.html not found, skipped")
            continue
        src = open(p, encoding="utf-8").read()

        nav_body = SUB_BASE + dropdown("zh", current=key) + SUB_TAIL
        menu_body = SUB_BASE + flat("zh", current=key) + SUB_TAIL

        out = NLINKS_RE.sub(lambda m: m.group(1) + nav_body + m.group(3), src, count=1)
        out = MMENU_RE.sub(lambda m: m.group(1) + menu_body + m.group(3), out, count=1)
        out = add_css(out)

        if out == src:
            print(f"{folder}: already patched")
            continue
        if not CHECK:
            open(p, "w", encoding="utf-8", newline="").write(out)
        print(f"{folder}: nav replaced")


if __name__ == "__main__":
    if CHECK:
        print("--- dry run ---")
    patch_generator()
    patch_main()
    patch_subs()
