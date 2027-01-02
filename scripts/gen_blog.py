"""Blog: content/blog/*.md -> /zh/blog/ and content/blog/en/*.md -> /blog/, plus feeds, llms.txt and sitemap.

The English version of a post has the same file name in content/blog/en/. Without one, the
post's English address leads to the Chinese page and the post is not on the English list.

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
/assets/blog/name.png. `cover: /assets/blog/name.jpg` is the picture on the
list, the homepage and shared links (scripts/blog_cover.py draws one).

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
import zx_ui  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc
SRC = os.path.join(ROOT, "content", "blog")
DOMAIN = "https://zxcapitalgroup.com"
QR = "https://zxcapitalgroup.com/assets/wechat-qr.png"


def load(zh=True):
    """The posts with their text turned into HTML, newest first."""
    posts = []
    for f in ui.files(zh):
        meta = f["meta"]
        md = markdown.Markdown(extensions=["extra", "toc", "sane_lists"],
                               extension_configs={"toc": {"slugify": _slug, "toc_depth": "2-3"}})
        body_html = md.convert(f["body"])
        # two-column tables turn into a plain list on phones
        body_html = re.sub(r"<table>(?=\s*<thead>\s*<tr>\s*(?:<th[^>]*>[^<]*</th>\s*){2}</tr>)", '<table class="w2">', body_html)
        text = re.sub(r"<[^>]+>", "", body_html)
        cjk = len(re.findall(r"[一-鿿]", text))
        words = len(re.findall(r"[A-Za-z0-9]+", text))
        posts.append(dict(f, updated=meta.get("updated") or f["date"], summary=f["summary"] or text.strip()[:110], html=body_html,
                          toc=md.toc_tokens, minutes=max(1, math.ceil(cjk / 450 + words / 220))))
    return posts


def _slug(value, sep):
    s = re.sub(r"[^\w一-鿿-]+", "-", value.strip().lower()).strip("-")
    return s or "s"


def rss(zh):
    return f'<link rel="alternate" type="application/rss+xml" title="{"珍兴资本博客" if zh else "ZX Capital Blog"}" href="{DOMAIN}{base(zh)}feed.xml">'


def base(zh):
    return "/zh/blog/" if zh else "/blog/"


def write(zh, title, desc, path, body, ld, head="", image=None, other=None):
    """One page in the site's design; `head` and the post's own share picture go in afterwards."""
    zx_ui.page("zh" if zh else "en", title, desc[:155], path, body, "blog", {}, "/blog/", ld=ld, other=other)
    f = os.path.join(ROOT, path.strip("/") + ("" if path.endswith(".html") else "/index.html"))
    with open(f, encoding="utf-8") as fh:
        h = fh.read()
    if image:
        h = h.replace('og:type" content="website"', 'og:type" content="article"')
        h = re.sub(r'(<meta (?:property|name)="(?:og|twitter):image" content=")[^"]*', lambda m: m[1] + DOMAIN + image, h)
        h = h.replace('og:image:width" content="1200"', 'og:image:width" content="1280"').replace('og:image:height" content="630"', 'og:image:height" content="720"')
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(h.replace("</head>", head + "</head>", 1))


def follow(zh):
    x = '<a data-x="blog" href="https://x.com/SiliconValQuant" target="_blank" rel="me noopener">@SiliconValQuant</a>'
    if not zh:
        return ('<div class="fo"><img class="av" src="/assets/x/avatar.jpg" alt="" width="92" height="92" loading="lazy">'
                f'<div><b>Follow Silicon Valley Quant on X</b><p>{x}: one real account, posted with screenshots, losing days included.</p>'
                '<p>Tools on this site: <a href="/valuation/">US valuation dashboard</a>, <a href="/us/fear-index/">Fear Index</a>, <a href="/us/unlock/">US lock-up calendar</a>, <a href="/calculator/">calculators</a>.</p></div></div>')
    return ('<div class="fo"><img src="' + QR + '" alt="微信公众号「珍兴资本」二维码" width="92" height="92" loading="lazy">'
            '<div><b>关注公众号「珍兴资本」</b><p>美股每日复盘、港股打新分析第一时间推送。网站上的数据工具：'
            '<a href="/zh/hk/ipo/">港股打新日历</a>、<a href="/zh/valuation/">美股估值看板</a>、<a href="/zh/calculator/">投资工具</a>。</p>'
            f'<p>英文看 X：{x}，公开实盘记录。</p></div></div>')


def toc_html(tokens, zh):
    t = "目录" if zh else "Contents"
    items = [f'<a href="#{t_["id"]}">{esc(html.unescape(t_["name"]))}</a>' for t_ in tokens]
    return (f'<nav class="toc" aria-label="{t}"><b>{t}</b>' + "".join(items) + "</nav>") if len(items) >= 3 else ""


def org(zh):
    return {"@type": "Organization", "name": "珍兴资本 ZX Capital" if zh else "ZX Capital", "url": DOMAIN + ("/zh/" if zh else "/")}


def post_page(p, more, twins):
    zh = p["zh"]
    T = lambda a, b: a if zh else b  # noqa: E731
    path = f"{base(zh)}{p['slug']}.html"
    upd = f'<span>{T(ui.day(p["updated"]) + "更新", "Updated " + ui.day(p["updated"], False))}</span>' if p["updated"] != p["date"] else ""
    h = (f'<header class="ah"><div><div class="bc"><a href="{T("/zh/", "/")}">{T("首页", "Home")}</a> / <a href="{base(zh)}">{T("博客", "Blog")}</a></div><h1>{esc(p["title"])}</h1>'
         f'<p class="su">{esc(p["summary"])}</p><div class="me"><time datetime="{p["date"]}">{ui.day(p["date"], zh)}</time>{upd}<span>{T(f"约 {p['minutes']} 分钟读完", f"{p['minutes']} min read")}</span>'
         + "".join(f"<i>{esc(t)}</i>" for t in p["tags"]) + f'</div></div><div class="im"><img src="{p["cover"]}" alt="" width="1280" height="720" fetchpriority="high"></div></header>'
         f'<div class="ab"><article><div class="pr">{p["html"]}</div>{follow(zh)}</article>{toc_html(p["toc"], zh)}</div>')
    if more:
        h += (f'<section class="nx"><h2>{T("接着读", "Read next")}</h2><div class="pcs{" two" if len(more) == 2 else ""}">'
              + "".join(ui.card(x, tag="h3") for x in more) + "</div></section>")
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["summary"], "image": DOMAIN + p["cover"],
          "datePublished": p["date"], "dateModified": p["updated"], "inLanguage": T("zh-CN", "en"), "url": DOMAIN + path,
          "mainEntityOfPage": DOMAIN + path, "keywords": ", ".join(p["tags"]), "author": org(zh),
          "publisher": {k: v for k, v in org(zh).items() if k != "url"} | {"logo": {"@type": "ImageObject", "url": DOMAIN + "/apple-touch-icon.png"}}}
    write(zh, f"{p['title']} | {T('珍兴资本博客', 'ZX Capital')}", p["summary"], path, h, ld,
          f'<meta property="article:published_time" content="{p["date"]}">' + rss(zh), p["cover"], None if p["slug"] in twins else base(not zh))
    return path


def index_page(posts, zh):
    T = lambda a, b: a if zh else b  # noqa: E731
    path = base(zh)
    lede = T("市场观察、港股打新复盘和投资方法，数据写明来源和日期。", "Notes on markets, companies and protecting your money, with sources and dates for the figures.")
    n = {t: sum(t in p["tags"] for p in posts) for p in posts for t in p["tags"]}
    tags = sorted((t for t in n if n[t] > 1), key=lambda t: -n[t])[:12]   # a tag used once filters nothing
    bar = ""
    if tags:
        bar = f'<div class="bt"><button type="button" class="on" data-t="" aria-pressed="true">{T("全部", "All")}</button>' + "".join(
            f'<button type="button" data-t="{esc(t)}" aria-pressed="false">{esc(t)}</button>' for t in tags) + "</div>"
    h = (f'<header class="bh"><div class="r"><div><h1>{T("博客", "Blog")}</h1><p class="sub">{lede}</p></div><a class="rss" href="{path}feed.xml">{T("RSS 订阅", "RSS feed")}</a></div>{bar}</header>'
         f'<div class="bl"><div class="pcs{" two" if len(posts) == 3 else ""}">' + "".join(ui.card(p, big=i == 0) for i, p in enumerate(posts)) + f"</div>{follow(zh)}</div>")
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": T("珍兴资本博客", "ZX Capital Blog"), "description": lede,
          "url": DOMAIN + path, "inLanguage": T("zh-CN", "en"),
          "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "datePublished": p["date"],
                        "url": f"{DOMAIN}{path}{p['slug']}.html"} for p in posts[:30]]}
    write(zh, T("博客 | 珍兴资本 ZX Capital", "Blog: markets, companies and money | ZX Capital"), lede, path, h, ld, rss(zh))
    return path


def stubs(slugs):
    """English addresses of posts without an English version; send them to the Chinese page."""
    for slug in slugs:
        target = f"/zh/blog/{slug}.html"
        g.page(f"blog/{slug}.html", f'<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>Blog (in Chinese) | ZX Capital</title>'
                                    f'<meta name="robots" content="noindex"><link rel="canonical" href="{DOMAIN}{target}">'
                                    f'<meta http-equiv="refresh" content="0;url={target}"></head><body><p>This post is written in Chinese: '
                                    f'<a href="{target}">{DOMAIN}{target}</a></p></body></html>')


def feed(posts, zh):
    b = DOMAIN + base(zh)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items = "".join(
        f"<item><title>{esc(p['title'])}</title><link>{b}{p['slug']}.html</link>"
        f"<guid>{b}{p['slug']}.html</guid><pubDate>{datetime.datetime.strptime(p['date'], '%Y-%m-%d').strftime('%a, %d %b %Y 00:00:00 +0800')}</pubDate>"
        f"<description>{esc(p['summary'])}</description></item>" for p in posts[:50])
    g.page(base(zh).strip("/") + "/feed.xml", '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
           f"<title>{'珍兴资本博客' if zh else 'ZX Capital Blog'}</title><link>{b}</link><description>{'市场观察、港股打新复盘、投资方法' if zh else 'Notes on markets, companies and protecting your money'}</description>"
           f"<language>{'zh-cn' if zh else 'en'}</language><lastBuildDate>{now}</lastBuildDate>{items}</channel></rss>")


def sitemap(langs):
    p = os.path.join(ROOT, "sitemap.xml")
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    s = re.sub(r"\s*<url><loc>https://zxcapitalgroup\.com(?:/zh)?/blog/[^<]*</loc>.*?</url>", "", s)
    add = []
    for zh, posts in langs:
        b = DOMAIN + base(zh)
        add += [f"  <url><loc>{b}</loc><changefreq>weekly</changefreq><priority>0.8</priority></url>"]
        add += [f"  <url><loc>{b}{x['slug']}.html</loc><lastmod>{x['updated']}</lastmod>"
                f"<changefreq>monthly</changefreq><priority>0.7</priority></url>" for x in posts]
    s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s)


LLMS_HEAD = """# 珍兴资本 ZX Capital

> 面向中文投资者的市场数据与研究网站：美股、美国房地产、黄金、比特币、A股、港股和行业研究的一手数据、真实回测与计算器。每个页面都写明数据来源和截止时间，数据每日自动更新。网站免费、无需注册，内容仅供研究参考，不构成投资建议。

English pages exist for most sections under the same paths without /zh (A-share pages are Chinese only). Data comes from exchanges, company filings, Yahoo Finance, FRED, Realtor.com, Epoch AI and the World Bank, as stated on each page.
"""

# One line per page, keyed by the path used in generate_site.SECTIONS. The
# page list itself comes from SECTIONS, so a page added to the navigation
# shows up here even before it gets a description (as a bare link).
LLMS_DESC = {
    "/valuation/": "138 只美股、9 大板块的估值筛选：PE、预期PE、PEG、PB、ROE、股息率",
    "/returns/": "黄金、比特币、石油、全球股指、A 股指数、贵州茅台、LV 等 44 种资产按今年、近一年、三年、五年、十年涨跌排名，附 2017 年以来每年的名次",
    "/green-card/": "美国绿卡排期：职业类 EB-1 到 EB-5 和亲属类 F1 到 F4 最新的表 A、表 B 日期，按出生地分；填优先日可估算等待时间，附 2015 年以来历史",
    "/us/after-hours/": "盘后、周末和假期里个股与指数的实时报价，对照最近一个正式收盘的涨跌",
    "https://usoption.zxcapitalgroup.com/": "165 个美股标的卖出期权的年化收益率",
    "/us-stock/": "13 种技术形态在约 100 只大盘股上的真实回测胜率（近三个月、近一年）",
    "/etf/": "11 只 ETF（VOO、VT、QQQ、SCHD、SPYI、QQQI、JEPQ、JEPI、SOXX、SMH、SGOV）的特点、回测、定投收益与美国税务",
    "/stock/": "长期持有型个股与季节限定周期股：公司介绍、看点风险、10 年回测、财务与技术分析",
    "/stock/list/": "标普 500 与纳斯达克 100 全部个股的行情、估值与公司资料，每只一页",
    "/realestate/": "Case-Shiller 全美与 20 城房价指数（1987 年起）、扣通胀房价、房贷利率与月供占收入",
    "/realestate/zx-index/": "按租售比和房贷利率估算现在买房（首付 20%）的 10 年预期回报在历史上的分位",
    "/realestate/map/": "全美县与邮编在售房价地图（Realtor.com 月度数据）",
    "/realestate/metros/": "935 个都市区的房价、租金与租售比排行，每个城市一页",
    "/gold/": "国际金价与人民币克价、历次回撤、实际利率、金银比，和标普500、比特币对比",
    "/gold/etf.html": "美股、港股、A股黄金 ETF 与金矿股 ETF 的费率、规模、收益",
    "/btc/": "比特币价格与 200 周均线、恐惧贪婪指数、四年减半周期、每月涨跌、定投和持有结果、历次回撤、算力",
    "/btc/etf.html": "美国现货比特币 ETF 的规模、费率、成交额和持币数，港股比特币 ETF、比特币概念股、上市公司持币排名",
    "/btc/exchanges.html": "加密货币交易所合约和现货成交额排行，币安、OKX、Bybit 与 Hyperliquid 对比，每几小时更新",
    "/btc/arbitrage.html": "加密套利回测：买现货、做空等量永续合约，BTC、ETH 等币种一周到三年的资金费年化收益，各大交易所当前费率，期现套利年化",
    "/btc/arbitrage-cross.html": "跨交易所套利：比特币和以太坊在币安、OKX、Bybit、Coinbase 等交易所的现货价差、合约价差、资金费率差，扣掉手续费还剩多少，韩国溢价，每小时更新",
    "/btc/stablecoin.html": "稳定币收益对比：Robinhood 的 USDG、Coinbase 和 Kraken 的 USDC，以及 Aave、Sky、Ethena、Maple 的年化，利息和平台奖励分开列，含一年走势、取出条件和风险，每几小时更新",
    "/crypto/": "主要加密货币行情",
    "/defi/": "DeFi 协议与链的收益和锁仓数据",
    "/a-share/stock/": "约 1,500 只 A股的市盈率、股息率、估值分位与业绩，外加高股息、ROE、格雷厄姆等 7 种选股策略",
    "/a-share/unlock/": "A股限售股解禁规模，未来与过去 12 个月对照，1 亿元以上的公司明细表（解禁日、市值、股数、占流通股），按月有明细页",
    "/a-share/new-funds/": "公募新发基金按月统计（2023 年起），分主动权益、指数、债券，并与沪深300对照",
    "https://lof.zxcapitalgroup.com/": "LOF 基金场内溢价率实时监控",
    "https://options.zxcapitalgroup.com/": "9 只 A股 ETF 期权卖出认沽/认购的年化收益率、安全垫与行权概率",
    "/cb/": "沪深在市可转债的价格、转股溢价率、到期收益率与七种常用筛选（双低、强赎、下修等），每只转债一页",
    "/hk/ipo/": "正在招股的港股新股：孖展倍数（每 30 分钟更新）、入场费区间、公配手数（含 18C 回拨）、发行方案，以及近三个月新股的超购倍数、中签率和首日表现。每只新股另有单独页面 /zh/hk/ipo/<五位代码>.html：孖展走势、预计或实际中签率、上市后股价",
    "/hk/stock/": "约 690 只港股的单独页面（港股通持有的全部股票，加上京东、携程等热门公司）：当天和十年走势、市盈率历史分位、历年业绩、分红记录、内地资金持股比例、A/H 差价、同行对比，每个交易日更新",
    "/hk/ipo-grey/": "今年港股新股的暗盘盘初价、暗盘收盘价（利弗莫尔证券报价，经智通财经报道）与上市首日开盘、收盘的对比，按暗盘涨幅分档和按月份的汇总，单只新股从招股价到暗盘再到上市后的走势，以及接下来的暗盘日期",
    "/hk/ipo-odds/": "预测正在招股的港股新股中签率，分一手、甲尾、乙头三档；附今年每只新股的官方实际中签率、孖展倍数与金额、最终认购倍数，以及模型误差",
    "/hk/bank-cards/": "15 家香港银行对比：内地身份证开户条件、月费与免月费条件、在内地取现和消费的收费",
    "/hk/": "港股大盘：恒生指数、恒生科技、国企指数走势，约 150 只港股热力图，14 个板块从一天到一年的涨跌，腾讯、阿里、智谱、MiniMax 等明星股对比，南向资金每日净买入",
    "/industry/ai/": "各公司历年持有的 AI 算力排名（可播放），和资本开支、芯片出货、芯片公司、算力归谁、租赁价格、算力大合同、供应链、中国算力、算力股九个板块各一句结论，每日更新",
    "/industry/memory/": "珍兴存储价格指数，和 DRAM、NAND、HBM、供需周期、厂商财报、存储股、动态七个板块各一句结论，每日更新",
    "/industry/taiwan-revenue/": "台积电、鸿海、广达等 32 家台湾芯片和 AI 服务器公司的逐月营收（2015 年起），每月 10 日前更新，分七组看同比",
    "/industry/optical/": "需求、价格与 A股光模块公司",
    "/industry/power/": "美国 2,300 多座电厂和约 100 座大型 AI 数据中心的分布地图（可按时间播放），和电价、发电结构、数据中心、用电影响、供给与设备、电力股六个板块各一句结论，每日更新",
    "/industry/llm/": "近 300 个大模型的综合能力分数按发布日期排开，和排名、更新速度、旗舰模型、开源模型、预训练、后训练、数据、推理、多模态、安全、前沿技术十一个板块各一句结论，每日更新",
    "/industry/tesla/": "特斯拉数据总览：Robotaxi、估值、马斯克薪酬、销量、FSD、财报、股价七个板块各一句结论，每日更新",
    "/industry/commodities/": "23 种大宗商品（能源、贵金属、工业金属、粮食、软商品和牲畜）从一周到十年的涨跌、历年排行、扣除通胀后的历史位置，和白银、石油、天然气、铜、其他金属、粮食、咖啡等软商品七个板块各一句结论，每日更新",
    "/industry/spacex/": "SpaceX（SPCX）股价与各业务收入，和火箭发射、星舰、星链、AI 算力、财报、估值拆解、解禁和马斯克、太空概念股八个板块各一句结论，每日更新",
    "/industry/rare-earths/": "稀土总览：十七种元素哪些受出口管制、中国在开采、分离、磁铁三步的份额、每月磁铁出口量，和元素、产量储量、价格、出口管制、磁铁需求、海外供应链、龙头财报、稀土股八个板块各一句结论",
    "/industry/macro/": "美国经济现在处在增长和物价的哪一格（1948 年以来每个季度），和 M2、印钱与 GDP、利率周期、各国央行、通胀、GDP、政府债务、就业与衰退、资产表现、中国宏观十个板块各一句结论，附经济数据公布日历，每日更新",
    "/industry/creators/": "850 多个 YouTube 频道按估算月收入排行：粉丝数、近期每月播放、总播放、收入区间和数据日期，可按财经、时政、科技、游戏等 16 个类别单独看排行，也可单看中文区，附博主公开过的收入和估算方法，每日更新",
    "/industry/biotech/": "全球药企约 1.2 万项在研新药试验，按 14 类疾病和 11 类技术画成一张版图，和重磅药、减肥药、技术路线、中国创新药、新药审批、并购与授权、CRO/CDMO、创新药股票各一句结论，每日更新",
    "/industry/cancer-vaccine/": "27 个癌种的五年生存率与各疫苗项目最新临床结果（不构成医疗建议）",
    "/cards/": "48 张美国信用卡按第一年价值排行，公式和点数估值公开；另有银行账户、里程、酒店和新手指南",
    "/calculator/hk-ipo/": "填入对每只在招新股的预测涨幅，比较从一手到顶格的所有申购档位，算出每只该打多少手、总预期收益最高",
    "/calculator/fire-cities/": "全球 FIRE 城市榜：房租、生活成本、税、气候、空气、医疗、安全等 9 项打分",
    "/calculator/options/": "18 种期权策略的盈亏图、最大盈亏、盈亏平衡与希腊字母",
    "/calculator/freedom.html": "有多少钱、每年花多少、可以用多少年的对照表，收益率和花费涨幅可调",
    "/calculator/fire-cashflow.html": "像打牌一样规划每一年：上班、低薪轻松工作、不上班各几年，看每年收入、开支、税和净资产，算出最早几岁能停",
    "/calculator/fire.html": "财务自由目标与基于真实历史的退休成功率",
    "/calculator/compound.html": "终值、所需年限、月供、收益率四种反推",
    "/calculator/portfolio.html": "8 类资产真实月度总回报回测，含回撤与滚动收益",
    "/calculator/cost-of-living.html": "世界银行购买力平价，70 个国家和地区",
}


# Pages one level below an entry of the menu
LLMS_SUB = {"/green-card/": [
    ("perm.html", "PERM 申请趋势", "美国职业绿卡第一步 PERM 每月获批和递交数量、从递交到获批的天数，按职业、行业、国籍、身份、地点、年薪看构成，3,100 多家公司的排名、职位和年薪"),
    ("h1b.html", "H-1B 工作趋势", "H-1B 换雇主和新签每月数量，区分抽签和免抽签雇主，按职业、行业、地点、年薪看构成，3,200 多家公司的排名")],
    "/industry/ai/": [
    ("capex.html", "云厂商资本开支", "亚马逊、谷歌、微软、Meta、甲骨文每季度资本开支，占经营现金流的比例，折旧、云收入增速、手里的订单，2026 和 2027 年指引"),
    ("chips.html", "AI 芯片出货", "英伟达、谷歌 TPU、亚马逊、AMD、华为每季度出货的算力、块数、耗电和金额，各型号价格与性价比，未来两年的新芯片"),
    ("makers.html", "AI 芯片公司", "英伟达、博通、AMD 的 AI 收入、毛利率、库存和指引，按算力计算的市场份额"),
    ("owners.html", "算力归谁", "谷歌、微软、亚马逊、Meta 等各持有多少算力、用谁的芯片，OpenAI 和 Anthropic 实际能用多少，芯片运去了哪些国家"),
    ("rent.html", "GPU 租赁价格", "H100、H200、B200、B300 每小时租金，Azure 和甲骨文标价，买卡出租多久回本的计算器，CoreWeave 的账"),
    ("deals.html", "算力大合同", "OpenAI、Anthropic、微软、Meta、谷歌二十多份算力合同的金额、规模、期限和状态，附原始来源"),
    ("supply.html", "AI 芯片供应链", "一块 B300 的成本拆解，HBM、CoWoS 封装和电力哪里最紧，台积电"),
    ("china.html", "中国 AI 算力", "中国每季度新增算力，华为昇腾路线图，寒武纪、海光、摩尔线程、沐曦的收入，美国出口管制的变化"),
    ("stocks.html", "AI 算力股", "芯片、云、算力租赁、服务器和中国 AI 芯片五组股票的涨跌、估值和市值")],
    "/industry/llm/": [
    ("ranking.html", "大模型排名", "前 25 名的综合分和误差范围，十项测试分开比较，十个用户投票榜，文字榜第一换过几次手"),
    ("pace.html", "大模型更新速度", "过去一年各家发布和刷新自己纪录的日期，最高分每年涨多少，模型能独立完成多长时间的工作"),
    ("flagship.html", "旗舰模型价格", "17 家公司最强模型的综合分、每百万 token 价格和上下文，同样能力的最低价，按自己用量算账单"),
    ("open.html", "开源模型", "开源比闭源晚几个月，24 个最强可下载模型的参数、显存要求和协议，各家下载量"),
    ("training.html", "预训练和训练成本", "历年训练计算量，七个步骤，最贵的十次训练，用了多少芯片和天数"),
    ("posttrain.html", "微调与后训练", "RLHF、DPO、GRPO、同步蒸馏四代方法，SFT 和 LoRA 怎么选，什么时候值得自己训练"),
    ("data.html", "训练数据", "各模型用了多少 token，授权和版权和解金额，相关诉讼结果，强化学习环境的价格"),
    ("infra.html", "推理与基建", "缓存折扣、专家混合、量化、投机解码，主要 AI 芯片的算力、显存、带宽对比"),
    ("multimodal.html", "多模态", "各家模型能看图、看视频、听声音、画图、说话的对照表，图片和视频投票榜"),
    ("safety.html", "大模型安全与隐私", "ChatGPT、Claude、Gemini、Grok、DeepSeek、Mistral 是否用对话训练和怎么关掉，提示词注入成功率，各国法律"),
    ("frontier.html", "大模型前沿技术", "稀疏注意力、循环结构、查表记忆、扩散语言模型、世界模型等 14 项新技术，哪些模型在用")],
    "/industry/biotech/": [
    ("drugs.html", "全球重磅药", "全球最畅销的 30 种药：2025 年销售额、2026 年前三季度增速、美国专利到期时间，2028 年专利悬崖"),
    ("glp1.html", "减肥药", "替尔泊肽、司美格鲁肽季度销售额，七种减肥药的减重幅度、用法、价格和进度"),
    ("tech.html", "新药技术路线", "ADC、双抗、细胞治疗、基因编辑、小核酸、核药、蛋白降解等 11 类技术的在研试验、阶段、代表药和领先公司，新药成功率"),
    ("china.html", "中国创新药", "对外授权金额与最大交易，中国占全球新药试验的比例，一类新药审批、医保谈判、FDA 审批"),
    ("approvals.html", "FDA 新药审批", "今年获批新药全名单，1985 年以来每年数量，FDA 审批日历，快出结果的三期试验"),
    ("deals.html", "医药并购与授权", "2026 年最大的收购和中国公司对外授权，首付与总额"),
    ("cxo.html", "CRO / CDMO（CXO）", "药明康德、药明生物、康龙化成、昭衍新药等 55 家医药外包公司：各做哪一步、订单与收入增速、境外收入占比、《生物安全法案》进展、实验猴价格"),
    ("stocks.html", "创新药股票", "89 只大药企、生物科技、港股、A 股创新药和外包公司的涨跌、估值和市值")],
    "/industry/power/": [
    ("prices.html", "美国电价", "居民电价分四大区走势，50 个州的居民、商业、工业电价与涨幅，PJM 容量拍卖价格，欧洲 12 国批发电价，天然气价格"),
    ("mix.html", "发电结构", "美国各州和 15 个国家地区的天然气、煤、核电、水电、风电、光伏占比，各类电源的利用率"),
    ("datacenters.html", "AI 数据中心分布", "约 100 座大型站点的位置、现在与 2028 年底功率，按州和按公司排名"),
    ("demand.html", "数据中心用电影响", "占全国和各州用电的比例，与居民电价涨幅的相关性，得州与 PJM 的需求预测，中国数据中心用电，用电计算器"),
    ("supply.html", "新增电力供给", "美国 2026 年计划新增装机，燃气轮机三大厂排单，核电重启与签约，变压器价格"),
    ("stocks.html", "电力股", "近 30 只发电商、设备、电力公司、核电与储能、A股电力股的涨跌、估值和市值")],
    "/industry/commodities/": [
    ("silver.html", "白银", "现货与历史价格、金银比、供需和产地、银币与克价换算、银矿股和白银 ETF"),
    ("oil.html", "石油", "WTI 与布伦特价格、历次油价危机、各国产量份额、美国库存、汽油价格、石油股和基金"),
    ("gas.html", "天然气", "美国、欧洲、日本价格对比，美国每周库存，UNG 的长期损耗"),
    ("copper.html", "铜", "每磅与每吨价格、矿产与精炼份额、用途、铜矿股"),
    ("metals.html", "其他金属", "铝、钢、铂、钯、镍、锂、钴、稀土的价格与主要产地占比"),
    ("grains.html", "粮食", "小麦、玉米、大豆、大米价格，全球产量、库存消费比和主要出口国，中国进口"),
    ("softs.html", "咖啡等软商品", "咖啡、可可、糖、棉花、橙汁、活牛价格与全球库存，一杯咖啡里的豆子值多少钱")],
    "/industry/spacex/": [
    ("launches.html", "SpaceX 火箭发射", "今年发射次数与全球占比、每季度用途、助推器复用次数、最近和接下来的发射"),
    ("starship.html", "星舰试飞记录", "每次试飞助推器和飞船的结果、还没过的难关、运力对比、每公斤发射成本计算器"),
    ("starlink.html", "星链", "用户数、每户每月收入、收入与利润率、在轨卫星数量、手机直连"),
    ("ai.html", "SpaceX 的 AI 算力", "在用算力与 2027 年目标、收入与投入、主要客户和合同、Colossus 数据中心"),
    ("earnings.html", "SpaceX 财报", "三块业务每季度收入、营业利润、EBITDA、资本开支，现金流、分析师预期、下次财报时间"),
    ("valuation.html", "SpaceX 估值拆解", "按业务设定用户、算力、利润率和市盈率，算出占现在市值的比例"),
    ("unlock.html", "SpaceX 解禁时间表", "每次解禁的日期、股数和之后股价变化，马斯克持股与奖励，纳入纳斯达克 100 和标普 500 的时间"),
    ("peers.html", "太空概念股", "17 只火箭、卫星和太空服务股票的涨跌、估值和市值，谁持有 SpaceX")],
    "/industry/rare-earths/": [
    ("elements.html", "十七种稀土元素", "每种元素的用途、2021 到 2025 年价格、是否在中国出口管制清单上"),
    ("supply.html", "稀土产量和储量", "1995 年以来各国产量，2025 年产量与储量排名，缅甸重稀土，中国开采指标"),
    ("prices.html", "稀土价格", "镨钕氧化物最新价、北方稀土精矿季度价、2010 年以来钕镝铽铕价格、中国与欧洲价差、美国 110 美元保底价计算器"),
    ("controls.html", "中国稀土出口管制", "2010 年以来的时间线、现在管制的元素、每月磁铁出口量和去向、美国 2027 年国防采购新规"),
    ("magnets.html", "稀土磁铁和需求", "钕铁硼用途占比、每辆电动车和每台风机的磁铁用量、机器人需求计算器、替代与回收"),
    ("projects.html", "海外稀土项目", "14 个矿、分离厂和磁铁厂的地点、产能与进度，海外自给率"),
    ("earnings.html", "稀土公司财报", "MP Materials、Lynas 逐季产量、收入、利润，九家 A 股公司单季和累计利润"),
    ("stocks.html", "稀土股", "21 只全球稀土股的涨跌、估值和市值，按产业链分组")],
    "/industry/creators/": [
    ("x.html", "X（推特）博主收入排行", "400 多个 X 账号的粉丝数、每条帖子浏览和估算月收入，可按财经、时政、加密、科技等类别单独看排行，也可单看中文区，附公开过的收款和估算方法")],
    "/industry/macro/": [
    ("money.html", "M2 和印钱", "美国 M2 总量和增速（1959 年起），疫情后钱去了哪里，美联储资产负债表，中美欧日 M2 对比"),
    ("money-gdp.html", "印钱和 GDP 的关系", "每个年代多印的钱变成了增长还是通胀，货币流通速度，M2 领先物价多久，114 个国家的对比"),
    ("rates.html", "美联储利率周期", "1983 年以来每一轮加息和降息的时间、幅度，之后标普 500 的走势，收益率曲线，房贷利率，美联储预测"),
    ("central-banks.html", "各国央行利率", "20 家央行的利率、近一年变化和最近一次变动，美日利差，实际有效汇率"),
    ("inflation.html", "通胀", "1914 年以来的美国物价，CPI、核心 CPI 和核心 PCE，各类商品涨幅，以前的钱现在值多少的计算器"),
    ("gdp.html", "GDP 和增长", "1960 年以来 GDP 前十名的变化，中国和日本相当于美国的比例，前二十大经济体的增长和人均"),
    ("debt.html", "政府债务", "美国国债总额、利息占收入、赤字、谁持有美债，各国政府、企业和居民债务，债务比例计算器"),
    ("jobs.html", "就业和衰退", "六个衰退信号的读数，失业率、新增就业、工资，1948 年以来 12 次衰退的长度和股市跌幅"),
    ("assets.html", "宏观和资产", "增长和物价四种组合下股票、国债、黄金、现金的年化涨幅，加息和降息期间的表现，股市市值占 GDP"),
    ("china.html", "中国宏观", "出口、零售、CPI、PPI、M1、M2、LPR、存款准备金率、GDP 和 PMI")],
    "/industry/tesla/": [
    ("robotaxi.html", "特斯拉 Robotaxi", "每天在运营的车辆数、每周新增、各城市数量、登记量、车费与 UberX 对比、上报的事故"),
    ("valuation.html", "特斯拉估值拆解", "按业务设定销量、利润率和市盈率，算出占现在市值的比例；历史市销率，与六家车企的市值对比"),
    ("musk-pay.html", "马斯克薪酬进度", "2025 年方案 12 批的市值目标与经营目标，各自完成了多少"),
    ("sales.html", "特斯拉销量", "全球季度交付，欧洲、中国工厂和美国的销量，库存与储能部署"),
    ("fsd.html", "特斯拉 FSD", "付费客户数、已开通的国家和地区、各地价格"),
    ("earnings.html", "特斯拉财报", "各业务收入与毛利、利润率、研发、现金流"),
    ("stock.html", "特斯拉股价与大事", "财报与交付公布后的涨跌、历年涨跌、历次大跌")],
    "/gold/": [
    ("central-banks.html", "央行买金", "中国央行每月增持吨数和平均成本（按央行账面计算），各国买入均价估算，各国黄金储备排名与近 1 到 25 年的增减，黄金占外汇储备比例，美国黄金存放地"),
    ("history.html", "黄金历史价格与通胀", "1913 年以来的金价与扣除通胀后的金价，1968 年以来历次牛熊，各年代、衰退和高通胀时的表现，标普500 与金价之比"),
    ("positions.html", "黄金期货持仓", "投机资金净多单每周变化与历史位置，五类交易者多空，拥挤与冷清之后的金价"),
    ("miners.html", "金矿股与黄金产量", "国际矿商、特许权公司、中国矿商和金店的涨跌、估值、跟随金价的倍数，各国产量与储量"),
    ("signals.html", "黄金技术信号", "均线、动量、支撑阻力，以及信号的历史胜率"),
    ("convert.html", "金价换算", "克、盎司、香港两互换，足金、22K、18K 算价，买实物黄金的回本涨幅")],
    "/industry/memory/": [
    ("dram.html", "DRAM 内存价格", "DDR5、DDR4、GDDR6 每日现货价与合约价，两年每月涨跌，一条内存条的芯片成本，2027 年价格预测"),
    ("nand.html", "NAND 闪存价格", "晶圆现货价与合约价，1TB 固态硬盘的颗粒成本，两年每月涨跌，2027 年价格预测"),
    ("hbm.html", "HBM 高带宽内存", "每 GB 价格，三星、SK 海力士、美光份额预测，各款 AI 芯片的 HBM 容量，各代带宽"),
    ("cycle.html", "存储供需周期", "美光 2009 年以来的毛利率与库存天数，股价和利润见顶的先后，新厂投产时间表，韩国芯片月度出口，1990 年以来每 GB 价格"),
    ("makers.html", "存储厂商财报", "三星、SK 海力士、美光、铠侠、闪迪、长鑫、南亚科的营收、利润率、库存天数与市场份额，美光分业务，长期供货协议"),
    ("stocks.html", "存储股", "12 只存储股的涨跌、估值与市值，股价与芯片价格的先后，美光历次大跌和财报后的涨跌"),
    ("news.html", "存储行业动态", "近期消息、财报与合约价日历、这一轮行情时间线、术语解释")]}


def llms_sections():
    out = ""
    for _k, _en, zh, items in g.SECTIONS:
        out += f"\n## {zh}\n"
        for href, _ien, izh in items:
            if g.noindex(href):
                continue
            url = href if href.startswith("http") else DOMAIN + "/zh" + href
            d = LLMS_DESC.get(href)
            out += f"- [{izh}]({url})" + (f": {d}\n" if d else "\n")
            out += "".join(f"- [{t}]({url}{n}): {x}\n" for n, t, x in LLMS_SUB.get(href, []))
    return out


def llms(posts, english):
    t = LLMS_HEAD + llms_sections()
    t += "\n## 量化\n- [量化策略实测](https://zxcapitalgroup.com/zh/quant/): 36 个经典规则（均线、动量轮动、海龟突破、控波动、资产配置）在美股、A股、港股、比特币、黄金的回测，和一直持有比收益与最大回撤，每天更新今天的仓位；美股四因子自由组合\n"
    # sections the menu inside the pages does not have
    for h, a in (("/industry/biotech/", "创新药"), ("/industry/commodities/", "大宗商品"), ("/industry/spacex/", "SpaceX"), ("/industry/rare-earths/", "稀土"), ("/industry/macro/", "宏观经济"), ("/industry/creators/", "自媒体")):
        t += f"\n## {a}\n- [{a}总览](https://zxcapitalgroup.com/zh{h}): {LLMS_DESC[h]}\n" + "".join(f"- [{b}](https://zxcapitalgroup.com/zh{h}{n}): {x}\n" for n, b, x in LLMS_SUB[h])
    t += f"\n## FIRE\n- [FIRE 现金流](https://zxcapitalgroup.com/zh/calculator/fire-cashflow.html): {LLMS_DESC['/calculator/fire-cashflow.html']}\n"
    t += "\n## 美股板块龙头\n- [板块龙头](https://zxcapitalgroup.com/zh/us/leaders/): 美股 11 个板块、74 个子板块的龙一、龙二、龙三，按市值或该业务年收入排名，每天更新；附每家公司靠什么赚钱、优势和风险\n"
    t += "\n## 美股解禁日历\n- [美股解禁日历](https://zxcapitalgroup.com/zh/us/unlock/): 美股新股锁定期到期日，每月解禁规模，约 170 家公司的解禁日、股数和市值，SpaceX 和 Anthropic 分批解禁时间表，英文版 https://zxcapitalgroup.com/us/unlock/\n"
    t += "\n## 美股选股策略\n- [美股选股策略](https://zxcapitalgroup.com/zh/us/screens/): 约 590 只美股按 8 种策略筛选：回购大户、现金牛、高质量、合理价成长、软件股 40 法则、估值低位、分红连涨、动量；每个交易日重算，写明新进、调出和原因，可以叠加几个策略，附同类基金和标普 500 的长期回报对比\n"
    t += f"\n## 港股个股\n- [港股个股](https://zxcapitalgroup.com/zh/hk/stock/): {LLMS_DESC['/hk/stock/']}\n"
    t += "\n## A股和港股板块龙头\n- [A股板块龙头](https://zxcapitalgroup.com/zh/a-share/leaders/): A股 13 个板块、约 100 个子板块的龙一、龙二、龙三，按市值或该业务年收入排名，每天更新；附每家公司靠什么赚钱、优势和风险\n- [港股板块龙头](https://zxcapitalgroup.com/zh/hk/leaders/): 港股 10 个板块、约 70 个子板块的龙一、龙二、龙三，同样的排法，中英文\n"
    t += "\n## 博客\n- [博客首页](https://zxcapitalgroup.com/zh/blog/): 市场观察、港股打新复盘、投资方法\n"
    t += "".join(f"- [{p['title']}](https://zxcapitalgroup.com/zh/blog/{p['slug']}.html) ({p['date']}): {p['summary']}\n" for p in posts[:40])
    t += "\n## Blog in English\n- [Blog](https://zxcapitalgroup.com/blog/): markets, companies and protecting your money\n"
    t += "".join(f"- [{p['title']}](https://zxcapitalgroup.com/blog/{p['slug']}.html) ({p['date']}): {p['summary']}\n" for p in english[:40])
    t += "\n## 关于\n- [关于与数据来源](https://zxcapitalgroup.com/zh/about.html)\n- [站点地图](https://zxcapitalgroup.com/sitemap.xml)\n"
    # the credit card section keeps its own detailed block here (deploy.py of the
    # 美卡推荐 project writes it between these markers): carry it over
    try:
        with open(os.path.join(ROOT, "llms.txt"), encoding="utf-8") as fh:
            m = re.search(r"<!-- >>> zx-cards section.*?<!-- <<< zx-cards section <<< -->", fh.read(), re.S)
    except OSError:
        m = None
    if m:
        t += "\n" + m.group(0) + "\n"
    g.page("llms.txt", t)


def main():
    g.OUT = ROOT
    langs = [(zh, load(zh)) for zh in (True, False)]
    have = [{p["slug"] for p in posts} for _, posts in langs]
    made = []
    for zh, posts in langs:
        made.append(index_page(posts, zh))
        for p in posts:   # below each: the three others that share most tags, newest first among equals
            made.append(post_page(p, sorted((x for x in posts if x is not p), key=lambda x: -len(set(x["tags"]) & set(p["tags"])))[:3], have[0] & have[1]))
        feed(posts, zh)
        # remove pages of posts that were deleted or renamed
        d = os.path.join(ROOT, base(zh).strip("/"))
        for fn in os.listdir(d):
            if fn.endswith(".html") and fn != "index.html" and fn[:-5] not in have[0] | (set() if zh else have[1]):
                os.remove(os.path.join(d, fn))
    stubs(sorted(have[0] - have[1]))
    sitemap(langs)
    llms(langs[0][1], langs[1][1])
    ui.patch_home()
    print(f"{len(have[0])} posts, {len(have[1])} in English; wrote {len(made)} pages, feeds, llms.txt, sitemap entries")


if __name__ == "__main__":
    main()
