"""Blog: content/blog/*.md -> /zh/blog/, plus feed.xml, llms.txt and sitemap.

Write a post as content/blog/2026-12-08-some-slug.md:

    ---
    title: 文章标题
    date: 2026-12-08
    summary: 一两句话概括，会显示在列表页、搜索结果和分享卡片上
    tags: 港股打新, 美股
    ---
    正文用 Markdown……

Optional front-matter keys: slug (defaults to the file name without the
date), updated (YYYY-MM-DD), draft: true (skipped). Files whose names start
with "_" are skipped. Put images in assets/blog/ and link them as
/assets/blog/name.png.

    python scripts/gen_blog.py
"""
import datetime
import html
import json
import math
import os
import re
import sys

import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_blog"]
import gen_home as gh  # noqa: E402
import blog_ui as ui  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc
SRC = os.path.join(ROOT, "content", "blog")
OUT = os.path.join(ROOT, "zh", "blog")
DOMAIN = "https://zxcapitalgroup.com"
QR = "https://zxcapitalgroup.com/assets/wechat-qr.png"


def front(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta, text[m.end():]


def load():
    posts = []
    if not os.path.isdir(SRC):
        return posts
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith(".md") or fn.startswith("_") or fn.lower() == "readme.md":
            continue
        with open(os.path.join(SRC, fn), encoding="utf-8") as fh:
            meta, body = front(fh.read())
        if meta.get("draft", "").lower() in ("true", "yes", "1"):
            continue
        m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)\.md$", fn)
        date = meta.get("date") or (m.group(1) if m else None)
        if not date or not meta.get("title"):
            print(f"skip {fn}: needs a title and a date")
            continue
        slug = meta.get("slug") or (m.group(2) if m else fn[:-3])
        slug = re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-")
        md = markdown.Markdown(extensions=["extra", "toc", "sane_lists"],
                               extension_configs={"toc": {"slugify": _slug, "toc_depth": "2-3"}})
        body_html = md.convert(body)
        tags = [t.strip() for t in re.split(r"[,，、]", meta.get("tags", "").strip("[]")) if t.strip()]
        text = re.sub(r"<[^>]+>", "", body_html)
        cjk = len(re.findall(r"[一-鿿]", text))
        words = len(re.findall(r"[A-Za-z0-9]+", text))
        posts.append(dict(file=fn, slug=slug, title=meta["title"], date=date, updated=meta.get("updated") or date,
                          summary=meta.get("summary") or text.strip()[:110], tags=tags, html=body_html,
                          toc=md.toc_tokens, minutes=max(1, math.ceil(cjk / 450 + words / 220))))
    posts.sort(key=lambda p: (p["date"], p["file"]), reverse=True)
    return posts


def _slug(value, sep):
    s = re.sub(r"[^\w一-鿿-]+", "-", value.strip().lower()).strip("-")
    return s or "s"


def zh_only(h):
    """These pages exist only in Chinese: drop the English alternates."""
    h = re.sub(r'<link rel="alternate" hreflang="(en|x-default)"[^>]*>\n?', "", h)
    return h


def shell(title, desc, path, extra_head=""):
    h = gh.shell("zh", title, desc[:155], path, "/blog/")
    h = zh_only(h).replace("</head>", f"<style>{ui.CSS}</style>{extra_head}</head>")
    return h + '<div class="hx bl">'


def finish(h, ld):
    h += "</div>"
    h = gh.close(h, "zh", ld)
    return h.replace("</body>", f"<script>{ui.JS}</script></body>")


def meta_line(p, date=True):
    t = "".join(f'<span class="t">{esc(x)}</span>' for x in p["tags"])
    d = f'<time datetime="{p["date"]}">{p["date"]}</time><span>·</span>' if date else ""
    return f'<div class="bmeta">{d}<span>约 {p["minutes"]} 分钟</span>{t}</div>'


def follow():
    return ('<div class="bfollow"><img src="' + QR + '" alt="微信公众号「珍兴资本」二维码" loading="lazy">'
            '<div><b>关注公众号「珍兴资本」</b><p>美股每日复盘、港股打新分析第一时间推送。网站上的数据工具：'
            '<a href="/zh/hk/ipo/">港股打新日历</a> · <a href="/zh/valuation/">美股估值看板</a> · <a href="/zh/calculator/">投资工具</a></p></div></div>')


def toc_html(tokens):
    items = []
    for t in tokens:
        items.append(f'<a href="#{t["id"]}">{esc(html.unescape(t["name"]))}</a>')
        for c in t.get("children", []):
            items.append(f'<a class="l3" href="#{c["id"]}">{esc(html.unescape(c["name"]))}</a>')
    return ('<nav class="btoc"><b>目录</b>' + "".join(items) + "</nav>") if len(items) >= 3 else '<div></div>'


def post_page(p, prev, nxt):
    path = f"/zh/blog/{p['slug']}.html"
    head = (f'<meta property="article:published_time" content="{p["date"]}">'
            f'<link rel="alternate" type="application/rss+xml" title="珍兴资本博客" href="{DOMAIN}/zh/blog/feed.xml">')
    h = shell(f"{p['title']} | 珍兴资本博客", p["summary"], path, head).replace('og:type" content="website"', 'og:type" content="article"')
    bc = '<a href="/zh/">首页</a> <span>/</span> <a href="/zh/blog/">博客</a>'
    h += (f'<div class="bwrap"><article class="bart"><div class="bc" style="margin:26px 0 0">{bc}</div>'
          f'<h1>{esc(p["title"])}</h1>{meta_line(p)}<div class="prose">{p["html"]}</div>')
    nav = ""
    if nxt or prev:
        nav = '<div class="bnext">' + (f'<a href="/zh/blog/{nxt["slug"]}.html"><small>← 较新</small><span>{esc(nxt["title"])}</span></a>' if nxt else "<div></div>")
        nav += (f'<a class="r" href="/zh/blog/{prev["slug"]}.html"><small>较早 →</small><span>{esc(prev["title"])}</span></a>' if prev else "<div></div>") + "</div>"
    h += follow() + nav + "</article>" + toc_html(p["toc"]) + "</div>"
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["summary"],
          "datePublished": p["date"], "dateModified": p["updated"], "inLanguage": "zh-CN", "url": DOMAIN + path,
          "mainEntityOfPage": DOMAIN + path, "keywords": ", ".join(p["tags"]),
          "author": {"@type": "Organization", "name": "珍兴资本 ZX Capital", "url": DOMAIN + "/zh/"},
          "publisher": {"@type": "Organization", "name": "珍兴资本 ZX Capital",
                        "logo": {"@type": "ImageObject", "url": DOMAIN + "/apple-touch-icon.png"}}}
    g.page(path.lstrip("/"), finish(h, ld))
    return path


def index_page(posts):
    path = "/zh/blog/"
    lede = "市场观察、港股打新复盘、投资方法与工具用法。每篇都写明数据的来源和时点。"
    head = f'<link rel="alternate" type="application/rss+xml" title="珍兴资本博客" href="{DOMAIN}/zh/blog/feed.xml">'
    h = shell("博客 | 珍兴资本 ZX Capital", lede, path, head)
    n = len(posts)
    h += (f'<header class="hub-h"><div class="bc" style="margin:0"><a href="/zh/">首页</a> <span>/</span> '
          f'<span style="color:var(--t)">博客</span></div><h1>博客</h1><p>{lede}</p>'
          f'<div class="meta">{"共 " + str(n) + " 篇" if n else "即将开始更新"} · <a href="/zh/blog/feed.xml" style="color:#94a3b8">RSS 订阅</a></div></header>')
    if posts:
        tags = sorted({t for p in posts for t in p["tags"]}, key=lambda t: -sum(t in p["tags"] for p in posts))
        if tags:
            h += '<div class="btags"><button type="button" class="on" data-t="">全部</button>' + "".join(
                f'<button type="button" data-t="{esc(t)}">{esc(t)}</button>' for t in tags) + "</div>"
        h += '<div class="bposts">' + "".join(
            f'<a class="bcard" href="/zh/blog/{p["slug"]}.html" data-tags="{esc("|".join(p["tags"]))}"><time datetime="{p["date"]}">{p["date"]}</time>'
            f'<div><h2>{esc(p["title"])}</h2><p>{esc(p["summary"])}</p>{meta_line(p, False)}</div></a>' for p in posts) + "</div>"
    else:
        h += ('<div class="bempty"><b>第一篇文章即将上线</b>这里会发布市场观察、港股打新复盘和投资方法。<br>'
              '想第一时间看到，可以先关注公众号「珍兴资本」。</div>')
    h += follow()
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "珍兴资本博客", "description": lede,
          "url": DOMAIN + path, "inLanguage": "zh-CN",
          "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "datePublished": p["date"],
                        "url": f"{DOMAIN}/zh/blog/{p['slug']}.html"} for p in posts[:30]]}
    g.page("zh/blog/index.html", finish(h, ld))
    return path


def stubs(posts):
    """English URLs the language toggle points at; send them to the Chinese page."""
    for slug in ["index"] + [p["slug"] for p in posts]:
        target = "/zh/blog/" + ("" if slug == "index" else f"{slug}.html")
        g.page(f"blog/{slug}.html", f'<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>Blog (in Chinese) | ZX Capital</title>'
                                    f'<meta name="robots" content="noindex"><link rel="canonical" href="{DOMAIN}{target}">'
                                    f'<meta http-equiv="refresh" content="0;url={target}"></head><body><p>The blog is written in Chinese: '
                                    f'<a href="{target}">{DOMAIN}{target}</a></p></body></html>')


def feed(posts):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items = "".join(
        f"<item><title>{esc(p['title'])}</title><link>{DOMAIN}/zh/blog/{p['slug']}.html</link>"
        f"<guid>{DOMAIN}/zh/blog/{p['slug']}.html</guid><pubDate>{datetime.datetime.strptime(p['date'], '%Y-%m-%d').strftime('%a, %d %b %Y 00:00:00 +0800')}</pubDate>"
        f"<description>{esc(p['summary'])}</description></item>" for p in posts[:50])
    g.page("zh/blog/feed.xml", '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
           f"<title>珍兴资本博客</title><link>{DOMAIN}/zh/blog/</link><description>市场观察、港股打新复盘、投资方法</description>"
           f"<language>zh-cn</language><lastBuildDate>{now}</lastBuildDate>{items}</channel></rss>")


def sitemap(posts):
    p = os.path.join(ROOT, "sitemap.xml")
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    s = re.sub(r"\s*<url><loc>https://zxcapitalgroup\.com/zh/blog/[^<]*</loc>.*?</url>", "", s)
    add = [f"  <url><loc>{DOMAIN}/zh/blog/</loc><changefreq>weekly</changefreq><priority>0.8</priority></url>"]
    add += [f"  <url><loc>{DOMAIN}/zh/blog/{x['slug']}.html</loc><lastmod>{x['updated']}</lastmod>"
            f"<changefreq>monthly</changefreq><priority>0.7</priority></url>" for x in posts]
    s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s)


LLMS_HEAD = """# 珍兴资本 ZX Capital

> 面向中文投资者的市场数据与研究网站：A股、港股、美股的一手数据、真实回测与计算器。每个页面都写明数据来源和截止时间，数据每日自动更新。网站免费、无需注册，内容仅供研究参考，不构成投资建议。

English pages exist for most sections under the same paths without /zh. Data comes from exchanges, company filings, Yahoo Finance, FRED and the World Bank, as stated on each page.

## 港股
- [港股打新日历](https://zxcapitalgroup.com/zh/hk/ipo/): 正在招股的新股（入场费、招股价、关键日期）与近期新股的超购倍数、中签率和首日表现
- [港股板块概览](https://zxcapitalgroup.com/zh/hk/)

## A股
- [A股解禁日历](https://zxcapitalgroup.com/zh/a-share/unlock/): A股限售股解禁规模，未来与过去 12 个月对照，分板块并折算为占流通市值比例
- [可转债](https://zxcapitalgroup.com/zh/cb/): 沪深在市可转债的价格、转股溢价率、到期收益率与七种常用筛选（双低、强赎、下修等）
- [LOF 套利](https://lof.zxcapitalgroup.com/): LOF 基金场内溢价率实时监控
- [A股 ETF 期权](https://options.zxcapitalgroup.com/): 9 只 A 股 ETF 期权卖出认沽/认购的年化收益率、安全垫与行权概率

## 美股
- [美股估值看板](https://zxcapitalgroup.com/zh/valuation/): 138 只美股、9 大板块的估值筛选：PE、预期PE、PEG、PB、ROE、股息率
- [美股技术面筛选](https://zxcapitalgroup.com/zh/us-stock/): 13 种技术形态在约 100 只大盘股上的真实回测胜率（近三个月、近一年）
- [美股期权收益率](https://usoption.zxcapitalgroup.com/): 60 个美股标的卖出期权的年化收益率
- [精选 ETF](https://zxcapitalgroup.com/zh/etf/): VOO、VT、QQQ、SCHD、SPYI、QQQI、JEPQ、SOXX、SMH、SGOV 的特点、成立以来回测、定投收益、美国税务（1256 条款、ROC、ELN、州税豁免）与中国投资者的处理
- [精选个股](https://zxcapitalgroup.com/zh/stock/): 苹果、谷歌、Meta、特斯拉、摩根大通、伯克希尔、强生、万豪的公司介绍、看点风险、10 年回测与财务

## 工具
- [复利计算器](https://zxcapitalgroup.com/zh/calculator/compound.html): 终值、所需年限、月供、收益率四种反推
- [投资组合回测](https://zxcapitalgroup.com/zh/calculator/portfolio.html): 8 类资产真实月度总回报回测，含回撤与滚动收益
- [FIRE 计算器](https://zxcapitalgroup.com/zh/calculator/fire.html): 财务自由目标与基于真实历史的退休成功率
- [生活成本比较](https://zxcapitalgroup.com/zh/calculator/cost-of-living.html): 世界银行购买力平价，70 个国家和地区

## 加密
- [金价看板](https://zxcapitalgroup.com/zh/gold/): 国际金价与人民币克价、历次回撤、实际利率、金银比，和标普500、比特币对比
- [黄金 ETF](https://zxcapitalgroup.com/zh/gold/etf.html): 美股、港股、A股黄金 ETF 与金矿股 ETF 的费率、规模、收益
- [比特币看板](https://zxcapitalgroup.com/zh/btc/): 价格与 200 周均线、四年减半周期、梅耶倍数、历次回撤
- [比特币 ETF](https://zxcapitalgroup.com/zh/btc/etf.html): 美股、港股现货比特币 ETF、期货 ETF 与比特币概念股
- [加密行情](https://zxcapitalgroup.com/zh/crypto/) 与 [DeFi 收益](https://zxcapitalgroup.com/zh/defi/)
"""


def llms(posts):
    t = LLMS_HEAD + "\n## 博客\n- [博客首页](https://zxcapitalgroup.com/zh/blog/): 市场观察、港股打新复盘、投资方法\n"
    t += "".join(f"- [{p['title']}](https://zxcapitalgroup.com/zh/blog/{p['slug']}.html) ({p['date']}): {p['summary']}\n" for p in posts[:40])
    t += "\n## 关于\n- [关于与数据来源](https://zxcapitalgroup.com/zh/about.html)\n- [站点地图](https://zxcapitalgroup.com/sitemap.xml)\n"
    g.page("llms.txt", t)


def main():
    g.OUT = ROOT
    posts = load()
    made = [index_page(posts)]
    for i, p in enumerate(posts):
        made.append(post_page(p, posts[i + 1] if i + 1 < len(posts) else None, posts[i - 1] if i else None))
    # remove pages of posts that were deleted or renamed
    keep = {f"{p['slug']}.html" for p in posts} | {"index.html", "feed.xml"}
    for d in (OUT, os.path.join(ROOT, "blog")):
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn not in keep and fn.endswith(".html"):
                    os.remove(os.path.join(d, fn))
    stubs(posts)
    feed(posts)
    sitemap(posts)
    llms(posts)
    print(f"{len(posts)} posts; wrote {len(made)} pages, feed.xml, llms.txt, sitemap entries")


if __name__ == "__main__":
    main()
