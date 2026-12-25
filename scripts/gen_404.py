"""Site 404 page (GitHub Pages serves /404.html for any missing path).

    python scripts/gen_404.py

Bilingual, noindex, with the full nav and a link list of every section, so a
dead link still lands somewhere useful.

Before anything else (analytics included) FIX runs: chat assistants glue their
citation mark or closing punctuation onto our links, such as
/industry/memory/[8], so the address is cut at the first character no page of
ours uses and the reader is sent there. The cleaned address never changes when
cleaned again, so a page that truly does not exist still ends up here, once.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_404"]
import gen_home as gh  # noqa: E402
sys.argv = _argv
g = gh.g
import zx_ui  # noqa: E402

# The new page sees this one as the referrer, so a visit from an assistant keeps its
# source through utm_source (most of their links carry it already).
FIX = r"""<script>(function(){var l=location,p=l.pathname,d=p,q=l.search,r='';try{d=decodeURIComponent(p)}catch(e){}
var c=d.replace(/[^\w\-.\/~][\s\S]*$/,'').replace(/[._]+$/,'').replace(/\/{2,}/g,'/');if(!c||c===p)return;
try{r=new URL(document.referrer).hostname}catch(e){}
if(!/[?&]utm_source=/.test(q)&&/(^|\.)(chatgpt\.com|perplexity\.ai)$/.test(r))q+=(q?'&':'?')+'utm_source='+r.replace(/^www\./,'');
l.replace(c+q+l.hash)})()</script>"""


def main():
    g.OUT = ROOT
    h = gh.shell("zh", "页面不存在 · Page not found | ZX Capital", "页面不存在。", "/404.html", None)
    h = h.replace("</head>", '<meta name="robots" content="noindex"></head>', 1)
    cols = ""
    for key, en, zh, items in g.SECTIONS:
        links = "".join(f'<a href="{g.loc(href, "/zh")}">{lzh}</a>' for href, _, lzh in items)
        cols += f'<div><h3><a href="{g.loc(g.SECTION_HOME[key], "/zh")}">{zh}</a></h3><span>{links}</span></div>'
    h += ('<div class="e4"><div class="c">404</div><h1>这个页面不存在</h1>'
          '<p>链接可能写错了，或者页面已经搬家。下面是全站所有板块。<br>This page does not exist. The link may be mistyped, or the page has moved.</p>'
          f'<div class="g4"><a href="/zh/">回到首页</a><a href="/">English home</a></div><div class="dir">{cols}</div></div>')
    out = zx_ui.reskin(gh.close(h, "zh", None), "zh", "/404.html", None, css=("text.css",), other="/")
    assert out.count("<head>") == 1
    g.page("404.html", out.replace("<head>", "<head>" + FIX, 1))
    print("wrote /404.html")


if __name__ == "__main__":
    main()
