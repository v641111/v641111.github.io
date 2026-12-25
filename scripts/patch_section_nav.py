#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Push the shared chrome onto every page: the A-shares / Hong Kong / US
navigation, the footer (grouped the same way), the site-wide
<style id="zx-site"> block, and the analytics block (main site and the three
sub-domains).

Replaces whatever is inside .nlinks and #mm.mmenu with the groups defined by
generate_site.SECTIONS, so the main site and the three sub-domains carry the
same menu. Supersedes patch_screener_nav.py, whose flat Screeners group this
rewrites. Idempotent.

    python scripts/patch_section_nav.py [--check] [--all]

Pages that market.yml rebuilds in full every day (A-share stock pages,
convertible-bond pages, US stock and ETF pages) are left alone unless --all
is given: they pick up the new chrome on the next daily run anyway, and
patching them first only writes ~2,500 extra copies into git history
(about 20 MB of the ~29 MB each nav change used to add).
"""
import os
import re
import sys

CHECK = "--check" in sys.argv
ALL = "--all" in sys.argv
# rebuilt daily by market.yml (gen_a_stocks, gen_cb_bonds, gen_us_stocks,
# gen_picks, refresh_market), so a sitewide patch would be overwritten anyway
DAILY = re.compile(r"^(zh/)?(a-share/stock/|cb/\d{6}/|stock/|etf/)")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESKTOP = os.path.dirname(ROOT)

sys.path.insert(0, ROOT)
_argv, sys.argv = sys.argv, ["patch_section_nav"]
os.chdir(ROOT)
import generate_site as g  # noqa: E402
sys.argv = _argv

NLINKS = re.compile(r'(<div class="nlinks">)(.*?)(</div>)', re.S)
MMENU = re.compile(r'(<div id="mm" class="mmenu">)(.*?)(</div>)', re.S)
# two spellings exist: the generated one, and a hand-written variant on the
# cb / us-stock pages that leaves href at /zh/ and fixes it with an onclick
TOGGLE = re.compile(r'<a\s[^>]*class="lbtn"[^>]*>([^<]*)</a>')
FOOTER = re.compile(r'<footer[^>]*>.*?</footer>', re.S)
SITE_STYLE = re.compile(r'<style id="zx-site">.*?</style>', re.S)
ANALYTICS = re.compile(r'<!--zx-analytics-->.*?<!--/zx-analytics-->', re.S)
ICONS = re.compile(r'<!--zx-icon-->.*?<!--/zx-icon-->', re.S)
# the old green "ZX" badge or an earlier copy of the logo image
NAV_LOGO = re.compile(r'(<a href="[^"]*" class="logo">)(?:<span class="logo-i"[^>]*>ZX</span>ZX Capital|<img [^>]*>)(</a>)')
FOOT_LOGO = re.compile(r'<div class="logo"[^>]*>(?:<span class="logo-i"[^>]*>ZX</span>ZX Capital|<img [^>]*>)</div>')
ABS_LOGO = "https://zxcapitalgroup.com/assets/logo.svg"
# the sub-sites have their own small footers: a self-styled WeChat block goes
# right after the footer logo (refreshed in place on later runs)
WX_SUB = re.compile(r'<!--zx-wx-->.*?<!--/zx-wx-->', re.S)


def wx_sub():
    return ('<!--zx-wx--><a href="' + g.WECHAT_QR + '" target="_blank" rel="noopener" data-wx="sub" '
            'style="display:inline-flex;gap:10px;align-items:center;text-align:left;margin:10px 0;padding:8px 10px;'
            'border:1px solid #1c2433;border-radius:10px;background:#0b0f16;text-decoration:none">'
            '<img src="' + g.WECHAT_QR + '" alt="微信公众号「珍兴资本」二维码" width="64" height="64" loading="lazy" '
            'style="width:64px;height:64px;border-radius:5px;background:#fff;flex:none">'
            '<span style="display:flex;flex-direction:column;gap:2px;line-height:1.4">'
            '<small style="font-size:10.5px;color:#64748b">微信公众号</small>'
            '<b style="font-size:13px;color:#e2e8f0">珍兴资本</b>'
            '<em style="font-style:normal;font-size:11px;color:#94a3b8">微信扫码，或搜索「珍兴资本」</em></span></a><!--/zx-wx-->')


def analytics(src):
    """Insert or refresh the GA4 + Cloudflare block, just before </head>."""
    if ANALYTICS.search(src):
        return ANALYTICS.sub(lambda m: g.ANALYTICS, src, count=1)
    return src.replace("</head>", g.ANALYTICS + "</head>", 1)


def icons(src):
    """Favicon links, kept just before the analytics block."""
    src = re.sub(r'<link rel="icon" href="favicon\.svg"[^>]*>', '', src)
    if ICONS.search(src):
        return ICONS.sub(lambda m: g.ICONS, src, count=1)
    if "<!--zx-analytics-->" in src:
        return src.replace("<!--zx-analytics-->", g.ICONS + "<!--zx-analytics-->", 1)
    return src.replace("</head>", g.ICONS + "</head>", 1)


def logo(src, img):
    return NAV_LOGO.sub(lambda m: m.group(1) + img + m.group(2), src, count=1)


def chrome(src, lang):
    """Footer and site CSS. Many pages are never regenerated (cb/, us-stock/,
    defi/, calculator/) and carry their own copy of everything, so these are
    swapped in place rather than waiting for a rebuild."""
    out = FOOTER.sub(lambda m: g.footer(lang), src, count=1)
    block = f'<style id="zx-site">{g.SITE_CSS}</style>'
    if SITE_STYLE.search(out):
        out = SITE_STYLE.sub(lambda m: block, out, count=1)
    else:
        out = out.replace("</head>", block + "</head>", 1)
    return icons(analytics(logo(og(out), g.logo_img())))


def og(src):
    """A share image on every page, and the large card for it."""
    if 'property="og:image"' not in src:
        src = src.replace("</head>", g.OG_IMAGE + "</head>", 1)
    return src.replace('<meta name="twitter:card" content="summary">', '<meta name="twitter:card" content="summary_large_image">')


# the sub-sites live on their own domains, so their links must be absolute
SUBS = [("options-site", "https://options.zxcapitalgroup.com/"),
        ("usoption-site", "https://usoption.zxcapitalgroup.com/"),
        ("lof-site", "https://lof.zxcapitalgroup.com/")]


def absolute(html):
    """Turn this-site paths into absolute URLs for the sub-domains."""
    return re.sub(r'href="(/(?!/)[^"]*)"', r'href="https://zxcapitalgroup.com\1"', html)


def current_for(path):
    """Mark the group or page you are already on."""
    p = "/" + path.replace("\\", "/").lstrip("./")
    if p.startswith("/zh/"):
        p = p[3:]
    # single pages inside a group first, or the group check below swallows them
    for seg in ("/a-share/unlock/", "/a-share/new-funds/", "/a-share/stock/", "/stock/list/", "/us/after-hours/", "/realestate/zx-index/", "/realestate/map/", "/realestate/metros/", "/realestate/"):
        if p.startswith(seg):
            return seg
    # the per-stock pages of gen_us_stocks.py sit beside the template ones
    m = re.match(r"/stock/([A-Z][A-Z.]*)\.html$", p)
    if m and m.group(1) not in {x["t"] for x in g.STOCKS} | {"MAR"}:
        return "/stock/list/"
    for seg, key in (("/a-share/", "ashare"), ("/cb/", "/cb/"), ("/hk/", "hk"),
                     ("/valuation/", "/valuation/"), ("/us-stock/", "/us-stock/"),
                     ("/etf/", "/etf/"), ("/stock/", "/stock/"), ("/us/", "us"),
                     ("/gold/etf", "/gold/etf.html"), ("/gold/", "/gold/"),
                     ("/btc/etf", "/btc/etf.html"), ("/btc/exchanges", "/btc/exchanges.html"), ("/btc/arbitrage-cross", "/btc/arbitrage-cross.html"), ("/btc/arbitrage", "/btc/arbitrage.html"), ("/btc/stablecoin", "/btc/stablecoin.html"), ("/btc/", "/btc/"),
                     ("/crypto/", "/crypto/"), ("/defi/", "/defi/")):
        if p.startswith(seg):
            return key
    return None


def existing(path, lang):
    """The counterpart page, or its nearest parent that exists (the per-bond
    pages under /zh/cb/ and the 404 page have no other-language twin)."""
    home = "/" if lang == "zh" else "/zh/"
    if path in ("/zh/404.html", "/404.html"):
        return home
    while path not in ("/", "/zh/", ""):
        f = os.path.join(ROOT, path.lstrip("/"))
        if os.path.isfile(f) or os.path.isfile(os.path.join(f, "index.html")):
            return path
        path = path.rstrip("/").rsplit("/", 1)[0] + "/"
    return home


def patch_main():
    changed = skipped = daily = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", ".claude")]
        for fn in filenames:
            if not fn.endswith(".html"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            if not ALL and DAILY.match(rel):
                daily += 1
                continue
            src = open(full, encoding="utf-8").read()
            if 'class="nlinks"' not in src:
                skipped += 1
                continue
            # the page's own <html lang> wins: /404.html is a Chinese page
            m = re.search(r'<html lang="(zh|en)"', src[:400])
            lang = m.group(1) if m else ("zh" if rel.startswith("zh/") else "en")
            p = "/zh" if lang == "zh" else ""
            cur = current_for(rel)
            desk = g.section_links(lang, p, False, cur)
            flat = g.section_links(lang, p, True, cur)
            out = NLINKS.sub(lambda m: m.group(1) + desk + m.group(3), src, count=1)
            out = MMENU.sub(lambda m: m.group(1) + flat + m.group(3), out, count=1)
            # repoint the language toggle at this page's counterpart instead of
            # the other homepage, which made every page look untranslated
            own = "/" + rel
            own = own[:-len("index.html")] if own.endswith("/index.html") else own
            other = own[3:] if own.startswith("/zh/") else "/zh" + own
            other = existing(other, lang)
            out = TOGGLE.sub(
                lambda m: f'<a href="{other}" class="lbtn">{m.group(1)}</a>', out, count=1)
            out = chrome(out, lang)
            if out != src:
                if not CHECK:
                    open(full, "w", encoding="utf-8", newline="").write(out)
                changed += 1
            else:
                skipped += 1
    print(f"main site: {changed} patched, {skipped} unchanged, "
          f"{daily} left for the daily rebuild")


def patch_subs():
    for folder, own in SUBS:
        path = os.path.join(DESKTOP, folder, "index.html")
        if not os.path.exists(path):
            print(f"{folder}: not found")
            continue
        src = open(path, encoding="utf-8").read()
        cur = {"options-site": "/", "usoption-site": "/", "lof-site": "/"}  # marked below
        # the sub-sites are Chinese, so their menu points at the Chinese pages
        desk = absolute(g.section_links("zh", "/zh", False, None))
        flat = absolute(g.section_links("zh", "/zh", True, None))
        # mark the sub-site you are on
        desk = desk.replace(f'<a href="{own}"', f'<a href="{own}" class="ndcur"')
        flat = flat.replace(f'<a href="{own}"', f'<a href="{own}" class="ndcur"')
        out = NLINKS.sub(lambda m: m.group(1) + desk + m.group(3), src, count=1)
        out = MMENU.sub(lambda m: m.group(1) + flat + m.group(3), out, count=1)
        out = icons(analytics(logo(out, g.logo_img(src=ABS_LOGO))))
        out = out.replace('<a href="https://zxcapitalgroup.com/" class="logo">',
                          '<a href="https://zxcapitalgroup.com/zh/" class="logo">')
        out = FOOT_LOGO.sub(lambda m: f'<div class="logo">{g.logo_img(32, ABS_LOGO)}</div>', out, count=1)
        if WX_SUB.search(out):
            out = WX_SUB.sub(lambda m: wx_sub(), out, count=1)
        else:
            out = re.sub(r'(<footer>.*?<div class="logo">.*?</div>)', lambda m: m.group(1) + wx_sub(), out, count=1, flags=re.S)
        if out == src:
            print(f"{folder}: unchanged")
            continue
        if not CHECK:
            open(path, "w", encoding="utf-8", newline="").write(out)
        print(f"{folder}: nav and analytics updated")


if __name__ == "__main__":
    if CHECK:
        print("--- dry run ---")
    patch_main()
    patch_subs()
