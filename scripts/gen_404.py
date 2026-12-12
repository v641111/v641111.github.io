"""Site 404 page (GitHub Pages serves /404.html for any missing path).

    python scripts/gen_404.py

Bilingual, noindex, with the full nav and a link list of every section, so a
dead link still lands somewhere useful.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_404"]
import gen_home as gh  # noqa: E402
sys.argv = _argv
g = gh.g


def main():
    g.OUT = ROOT
    h = gh.shell("zh", "页面不存在 · Page not found | ZX Capital", "页面不存在。", "/404.html", None)
    h = h.replace("</head>", '<meta name="robots" content="noindex"></head>', 1)
    cols = ""
    for key, en, zh, items in g.SECTIONS:
        links = "".join(f'<a href="{g.loc(href, "/zh")}">{lzh}</a>' for href, _, lzh in items)
        cols += f'<div><h3>{zh}</h3>{links}</div>'
    h += ('<style>.e4{max-width:1000px;margin:0 auto;padding:70px 20px 40px}.e4 h1{font-size:44px;color:#f1f5f9;margin:0 0 6px}'
          '.e4 .c{font-family:"Space Mono",monospace;color:#00dc82;font-size:15px;letter-spacing:.1em}.e4 p{color:#94a3b8;font-size:15px;line-height:1.8}'
          '.e4 .go{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0 36px}.e4 .go a{padding:10px 18px;border-radius:999px;border:1px solid #1c2433;color:#e2e8f0;font-size:14px}'
          '.e4 .go a:first-child{background:#00dc82;color:#04110a;border-color:#00dc82;font-weight:600}'
          '.e4 .gr{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:22px;border-top:1px solid #161d2a;padding-top:26px}'
          '.e4 h3{font-size:12px;color:#64748b;letter-spacing:.08em;margin:0 0 8px}.e4 .gr a{display:block;color:#cbd5e1;font-size:13.5px;padding:4px 0}.e4 .gr a:hover{color:#00dc82}</style>'
          '<div class="e4"><div class="c">404</div><h1>这个页面不存在</h1>'
          '<p>链接可能写错了，或者页面已经搬家。下面是全站所有板块。<br>This page does not exist. The link may be mistyped, or the page has moved.</p>'
          '<div class="go"><a href="/zh/">回到首页</a><a href="/">English home</a><a href="/zh/calculator/">工具</a></div>'
          f'<div class="gr">{cols}</div></div>')
    out = gh.close(h, "zh", None).replace('href="/zh/404.html" class="lbtn"', 'href="/" class="lbtn"')
    g.page("404.html", out)
    print("wrote /404.html")


if __name__ == "__main__":
    main()
