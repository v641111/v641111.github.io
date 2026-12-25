#!/usr/bin/env python3
"""ZX Capital Site Generator - Generates 800+ page static site"""
import os, json, html, re, shutil
from pathlib import Path

DOMAIN = "https://zxcapitalgroup.com"
OUT = "zxcapital-site"

# ============================================================
# CSS (embedded in every page)
# ============================================================
CSS = """:root{--bg:#06080d;--bg2:#080b12;--card:#0d1117;--bdr:#161d2a;--g:#00dc82;--gd:#00b36b;--r:#ff4d6a;--amb:#f0a050;--t:#e2e8f0;--tm:#94a3b8;--td:#64748b;--tb:#f1f5f9}
*{margin:0;padding:0;box-sizing:border-box}body{font-family:'DM Sans','Noto Sans SC',system-ui,sans-serif;background:var(--bg);color:var(--t);line-height:1.6;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}.mono{font-family:'Space Mono','Courier New',monospace}.wrap{max-width:1100px;margin:0 auto;padding:0 20px}
.nav{position:sticky;top:0;z-index:100;background:rgba(6,8,13,.92);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);border-bottom:1px solid var(--bdr)}.nav-in{display:flex;align-items:center;justify-content:space-between;height:60px;max-width:1100px;margin:0 auto;padding:0 20px}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:17px;color:var(--tb)}.logo-i{width:34px;height:34px;border-radius:7px;background:linear-gradient(135deg,var(--g),var(--gd));display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:700;color:var(--bg);font-family:'Space Mono',monospace}
.nlinks{display:flex;gap:24px;align-items:center}.nlinks a{color:var(--tm);font-size:13px;font-weight:500;transition:color .2s}.nlinks a:hover,.nlinks a.on{color:var(--g)}
.lbtn{background:var(--bdr);color:var(--tm);border:none;padding:5px 12px;border-radius:5px;font-size:12px;font-weight:600;cursor:pointer;font-family:'Space Mono',monospace;text-decoration:none}
.mbtn{display:none;background:none;border:none;color:var(--t);font-size:22px;cursor:pointer}.mmenu{display:none;background:var(--bg2);border-top:1px solid var(--bdr);padding:12px 20px}.mmenu a{display:block;padding:10px 0;color:var(--tm);font-size:14px}
.hero{position:relative;min-height:88vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:80px 20px 60px}.hero-bg{position:absolute;inset:0;background-image:radial-gradient(circle at 1px 1px,rgba(255,255,255,.03) 1px,transparent 0);background-size:40px 40px;pointer-events:none}
.hero-glow{position:absolute;top:15%;left:50%;transform:translate(-50%,-50%);width:500px;height:500px;border-radius:50%;background:radial-gradient(circle,rgba(0,220,130,.07),transparent 70%);pointer-events:none;animation:glow 4s ease-in-out infinite}
@keyframes glow{0%,100%{opacity:.5}50%{opacity:1}}
.hero h1{font-size:clamp(32px,6vw,56px);font-weight:700;line-height:1.12;letter-spacing:-.025em;background:linear-gradient(135deg,#f1f5f9,#94a3b8);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:20px 0}
.hero p{font-size:17px;color:var(--td);max-width:560px;margin:0 auto 32px}
.bp{display:inline-block;background:linear-gradient(135deg,var(--g),var(--gd));color:var(--bg);padding:13px 30px;border-radius:8px;font-weight:700;font-size:14px;transition:all .3s;border:none;cursor:pointer}.bp:hover{transform:translateY(-2px);box-shadow:0 8px 28px rgba(0,220,130,.3)}
.bo{display:inline-block;background:transparent;color:var(--t);border:1px solid var(--bdr);padding:13px 30px;border-radius:8px;font-weight:500;font-size:14px;transition:all .3s}.bo:hover{border-color:var(--g);color:var(--g)}
.tag{display:inline-block;background:rgba(0,220,130,.12);color:var(--g);font-size:11px;font-weight:700;padding:4px 12px;border-radius:20px;letter-spacing:.04em}
.card{background:var(--card);border:1px solid var(--bdr);border-radius:14px;padding:26px;transition:all .3s}.card:hover{border-color:var(--g);transform:translateY(-3px);box-shadow:0 10px 36px rgba(0,220,130,.06)}
.g2{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px}.g3{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}.g4{display:grid;grid-template-columns:repeat(4,1fr);gap:20px}
.sg{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;padding-top:32px;border-top:1px solid var(--bdr);margin-top:48px}
.tw{overflow-x:auto;border-radius:12px;border:1px solid var(--bdr)}table{width:100%;border-collapse:collapse;font-size:13px}
th{background:var(--card);color:var(--td);font-weight:600;text-transform:uppercase;font-size:10px;letter-spacing:.06em;padding:13px 16px;text-align:left;border-bottom:1px solid var(--bdr);white-space:nowrap}
td{padding:13px 16px;border-bottom:1px solid var(--bg);white-space:nowrap}tr:hover td{background:var(--card)}.tk{font-family:'Space Mono',monospace;color:var(--g);font-weight:700}.pos{color:var(--g)}.neg{color:var(--r)}
.met{background:var(--card);border:1px solid var(--bdr);border-radius:10px;padding:18px 20px}.met-l{font-size:11px;color:var(--td);text-transform:uppercase;letter-spacing:.05em;margin-bottom:6px}.met-v{font-size:20px;font-weight:700;font-family:'Space Mono',monospace}
.bar-t{height:6px;background:var(--bdr);border-radius:3px;margin-top:4px}.bar-f{height:100%;border-radius:3px;background:var(--g)}
.sec{padding:70px 20px;max-width:1100px;margin:0 auto}.sec-a{background:var(--bg2);padding:70px 0}.sec h2{font-size:32px;font-weight:700;margin-bottom:8px}.sub{color:var(--td);margin-bottom:32px}
.bc{display:flex;gap:8px;align-items:center;font-size:13px;color:var(--td);margin-bottom:24px;flex-wrap:wrap}.bc a{color:var(--tm)}.bc a:hover{color:var(--g)}
.disc{background:var(--card);border:1px solid #2a1c1c;border-radius:14px;padding:28px 32px;max-width:900px;margin:0 auto}.disc h3{font-size:15px;font-weight:700;color:var(--amb);margin-bottom:12px}.disc p{font-size:12px;color:var(--td);line-height:1.7;margin-bottom:8px}
.dh{display:flex;align-items:center;gap:16px;margin-bottom:28px;flex-wrap:wrap}.di{width:52px;height:52px;border-radius:12px;background:linear-gradient(135deg,rgba(0,220,130,.15),var(--card));border:1px solid var(--bdr);display:flex;align-items:center;justify-content:center;font-family:'Space Mono',monospace;font-weight:700;font-size:16px;color:var(--g)}.dp{margin-left:auto;text-align:right}
footer{border-top:1px solid var(--bdr);padding:40px 20px 24px;background:var(--bg)}.fi{max-width:1100px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:16px}.fb{display:flex;align-items:center;gap:8px}.fc{color:var(--td);font-size:11px}
.calc-box{background:var(--card);border:1px solid var(--bdr);border-radius:14px;padding:32px}.calc-box label{display:block;font-size:12px;color:var(--td);margin-bottom:6px;font-weight:500}
.calc-box input,.calc-box select{width:100%;background:var(--bg);border:1px solid var(--bdr);border-radius:8px;padding:12px 14px;color:var(--t);font-size:15px;font-family:'Space Mono',monospace;outline:none;margin-bottom:16px}
.calc-box select{font-family:'DM Sans',sans-serif;cursor:pointer}
.res-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px;margin-top:24px}
@keyframes fadeup{from{opacity:0;transform:translateY(20px)}to{opacity:1;transform:translateY(0)}}.fu{animation:fadeup .6s ease both}.fd1{animation-delay:.1s}.fd2{animation-delay:.2s}.fd3{animation-delay:.3s}
.ndrop{position:relative;display:inline-block}.ndrop .ndt{color:#94a3b8;font-size:13px;font-weight:500;cursor:default;white-space:nowrap;transition:color .2s}.ndrop .ndt i{font-style:normal;font-size:9px;margin-left:4px;opacity:.75}.ndrop:hover .ndt,.ndrop:focus-within .ndt{color:#00dc82}.ndrop::after{content:"";position:absolute;top:100%;left:0;right:0;height:12px}.ndm{position:absolute;top:calc(100% + 11px);left:50%;transform:translateX(-50%) translateY(-5px);min-width:178px;background:#0d1117;border:1px solid #1e2636;border-radius:11px;padding:6px;box-shadow:0 14px 38px rgba(0,0,0,.55);opacity:0;visibility:hidden;transition:opacity .16s,transform .16s,visibility .16s;z-index:200}.ndrop:hover .ndm,.ndrop:focus-within .ndm{opacity:1;visibility:visible;transform:translateX(-50%) translateY(0)}.ndm a{display:block;padding:9px 13px;border-radius:8px;font-size:13px;color:#94a3b8;white-space:nowrap;text-decoration:none;transition:background .15s,color .15s}.ndm a:hover{background:rgba(0,220,130,.1);color:#00dc82}.ndm a.ndcur{color:#00dc82;font-weight:700;background:rgba(0,220,130,.07)}.mmenu .ndgrp{display:block;padding:10px 0 4px;font-size:10px;letter-spacing:.09em;text-transform:uppercase;color:#64748b}@media(max-width:768px){.ndrop{display:none!important}}@media(max-width:768px){.nlinks{display:none!important}.mbtn{display:flex!important}.g4,.sg{grid-template-columns:repeat(2,1fr)}.dh{flex-direction:column;align-items:flex-start}.dp{margin-left:0;text-align:left}.hero h1{font-size:32px!important}.mmenu.open{display:block!important}}
@media(max-width:500px){td,th{padding:10px;font-size:12px}.g3{grid-template-columns:repeat(2,1fr)}}"""

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Space+Mono:wght@400;700&family=Noto+Sans+SC:wght@400;500;700&display=swap" media="print" onload="this.media=\'all\'"><noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Space+Mono:wght@400;700&family=Noto+Sans+SC:wght@400;500;700&display=swap"></noscript>'

def e(s): return html.escape(str(s))

def pn(v):
    """Return pos/neg class"""
    try:
        n = float(str(v).replace('%','').replace('+','').replace('$','').replace(',',''))
        return 'pos' if n >= 0 else 'neg'
    except: return ''


# The site is organised by market: A-shares, Hong Kong, US. Each is a nav
# group holding both the pages on this domain and the sibling sub-domains, so
# a tool sits under its market wherever it is hosted. `None` means a path on
# this site (prefixed per language); anything else is an absolute URL.
#   (group key, EN label, ZH label, [(href-or-None, EN, ZH), ...])
SECTIONS = [
    ("us", "US Markets", "美股", [
        ("/valuation/", "Valuation Dashboard", "估值看板"),
        ("/us/after-hours/", "After Hours", "美股暗盘"),
        ("https://usoption.zxcapitalgroup.com/", "Options Yield", "美股期权"),
        ("/us-stock/", "Technical Screener", "技术面筛选"),
        ("/etf/", "ETF Picks", "精选ETF"),
        ("/stock/", "Stock Picks", "精选个股"),
        ("/stock/list/", "All Stocks", "全部个股"),
    ]),
    ("realestate", "Real Estate", "房地产", [
        ("/realestate/", "US House Prices", "美国房价指数"),
        ("/realestate/zx-index/", "ZX Home-Buying Index", "珍兴买房指数"),
        ("/realestate/map/", "For-Sale Price Map", "在售房价地图"),
        ("/realestate/metros/", "Metro Ranking", "城市房价排行"),
    ]),
    ("gold", "Gold", "黄金", [
        ("/gold/", "Gold Dashboard", "金价看板"),
        ("/gold/etf.html", "Gold ETFs", "黄金ETF"),
    ]),
    ("btc", "Bitcoin", "比特币", [
        ("/btc/", "Bitcoin Dashboard", "比特币看板"),
        ("/btc/etf.html", "Bitcoin ETFs", "比特币ETF"),
        ("/btc/exchanges.html", "Exchange Ranking", "交易所排行"),
        ("/btc/arbitrage.html", "Funding Arbitrage", "资金费率套利"),
        ("/btc/arbitrage-cross.html", "Cross-Exchange Arbitrage", "跨交易所套利"),
        ("/btc/stablecoin.html", "Stablecoin Yields", "稳定币收益"),
        ("/crypto/", "Crypto Prices", "加密行情"),
        ("/defi/", "DeFi Yields", "DeFi 收益"),
    ]),
    ("ashare", "China Stocks", "A股", [
        ("/a-share/stock/", "Stocks", "A股个股"),
        ("/a-share/unlock/", "Lockup Expiries", "解禁日历"),
        ("/a-share/new-funds/", "New Fund Issuance", "新发基金"),
        ("https://lof.zxcapitalgroup.com/", "LOF Arbitrage", "LOF套利"),
        ("https://options.zxcapitalgroup.com/", "ETF Options", "A股期权"),
        ("/cb/", "Convertible Bonds", "可转债"),
    ]),
    ("hk", "Hong Kong", "港股", [
        ("/hk/", "Market Overview", "港股大盘"),
        ("/hk/ipo/", "IPO Subscriptions", "打新日历"),
        ("/hk/ipo-odds/", "IPO Allotment Odds", "新股中签率预测"),
        ("/hk/ipo-grey/", "IPO Grey Market", "新股暗盘"),
        ("/calculator/hk-ipo/", "IPO Fund Allocation", "打新资金分配"),
        ("/hk/bank-cards/", "Bank Cards (Chinese)", "香港银行卡"),
    ]),
    ("industry", "Industry Research", "行业研究", [
        ("/industry/ai/", "AI Compute", "AI 算力"),
        ("/industry/memory/", "Memory Chips", "存储"),
        ("/industry/taiwan-revenue/", "Taiwan Revenue", "台湾月营收"),
        ("/industry/optical/", "Optical Modules", "光模块"),
        ("/industry/power/", "Power", "电力"),
        ("/industry/llm/", "LLM Development", "大模型开发"),
        ("/industry/tesla/", "Tesla", "特斯拉"),
        ("/industry/cancer-vaccine/", "Cancer Vaccines", "癌症疫苗"),
    ]),
    ("tools", "Tools", "工具", [
        ("/returns/", "Asset Returns", "大类资产排行"),
        ("/green-card/", "Green Card Dates", "绿卡排期"),
        ("/calculator/freedom.html", "Money Runway", "财富自由计算器"),
        ("/calculator/fire-cities/", "FIRE City Ranking", "FIRE 城市榜"),
        ("/calculator/options/", "Options Strategies", "期权教学"),
        ("/calculator/fire.html", "FIRE Calculator", "FIRE 计算器"),
        ("/calculator/compound.html", "Compound Interest", "复利计算器"),
        ("/calculator/portfolio.html", "Portfolio Backtest", "投资组合回测"),
        ("/calculator/cost-of-living.html", "Cost of Living", "生活成本比较"),
        # US cards, bank accounts and points: built by the separate 美卡推荐 project
        # (generate.py + deploy.py) and copied into cards/ banking/ miles/ hotels/
        # start/. One entry here; the section has its own tabs for the rest.
        ("/cards/", "Credit Cards", "信用卡"),
        # the owner's own: draws covers for the WeChat account (scripts/gen_cover.py)
        ("/wechat-cover/", "WeChat Covers", "公众号封面"),
    ]),
]


# The A-share tools are written for Chinese readers. Their English pages stay
# up for completeness, but every link into them, from either language, opens
# the Chinese page so nobody is dropped from a Chinese menu into English.
ZH_ONLY = ("/a-share/", "/cb/", "/blog/", "/wechat-cover/", "/hk/bank-cards/")
# where clicking a group's own label goes (the dropdown still opens on hover)
SECTION_HOME = {"us": "/us/", "realestate": "/realestate/", "gold": "/gold/", "btc": "/btc/", "ashare": "/a-share/", "hk": "/hk/", "industry": "/industry/", "tools": "/calculator/"}


def loc(href, p):
    """Site path for a link on a page whose language prefix is p ('' or '/zh')."""
    if not href.startswith("/"):
        return href
    if href.startswith(ZH_ONLY):
        return "/zh" + href
    return p + href


def section_links(lang, p, flat=False, current=None):
    """Build the nav groups.

    flat=True is the mobile-menu form: .ndrop is display:none below 768px, so
    a dropdown there would leave the burger menu with nothing under it.
    `current` is a group key, or a path like '/cb/', to mark where you are.
    """
    out = []
    for key, en, zh, items in SECTIONS:
        label = zh if lang == 'zh' else en
        links = []
        for href, len_, lzh in items:
            h = loc(href, p)
            cur = ' class="ndcur"' if current and current in (key, href) else ''
            links.append(f'<a href="{h}"{cur}>{lzh if lang == "zh" else len_}</a>')
        body = ''.join(links)
        if flat:
            out.append(f'<a class="ndgrp" href="{loc(SECTION_HOME[key], p)}">{label}</a>{body}')
        else:
            out.append('<span class="ndrop"><a class="ndt" href="' + loc(SECTION_HOME[key], p) + '">'
                       + label + '<i>&#9662;</i></a><span class="ndm">'
                       + body + '</span></span>')
    t = ('博客', '关于') if lang == 'zh' else ('Blog', 'About')
    out.append(f'<a href="{loc("/blog/", p)}">{t[0]}</a>'
               f'<a href="{p}/about.html">{t[1]}</a>')
    return ''.join(out)


# The owner's own mark (pinwheel + 珍興資本 / ZX Capital), redrawn as outlines in
# assets/logo.svg so it needs no web font. Width/height are set inline so the
# hand-written pages and sub-sites size it right without the site CSS.
LOGO_ALT = "珍興資本 ZX Capital"


# Default share card for link previews (Slack, Telegram, X, iMessage ...).
OG_IMAGE = ('<meta property="og:image" content="https://zxcapitalgroup.com/assets/og-default.png">'
            '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            '<meta name="twitter:image" content="https://zxcapitalgroup.com/assets/og-default.png">')


def logo_img(h=42, src="/assets/logo.svg"):
    return f'<img src="{src}" alt="{LOGO_ALT}" width="{round(h * 2.486)}" height="{h}" style="display:block;height:{h}px;width:auto">'


# Favicons, kept in sync on every page by patch_section_nav.py (absolute URLs
# so the sub-domains can share them).
ICONS = ('<!--zx-icon--><link rel="icon" href="https://zxcapitalgroup.com/favicon.svg" type="image/svg+xml">'
         '<link rel="icon" href="https://zxcapitalgroup.com/favicon.ico" sizes="48x48">'
         '<link rel="apple-touch-icon" href="https://zxcapitalgroup.com/apple-touch-icon.png"><!--/zx-icon-->')


def nav(lang='en', prefix='', current=None, path=None):
    p = '/zh' if lang=='zh' else ''
    # The toggle used to be a fixed link to / or /zh/, so clicking 中文 from any
    # page dropped you on the Chinese homepage and the page you were reading
    # looked as though it had no Chinese version. Point it at the counterpart.
    if path:
        other = path[3:] if path.startswith('/zh/') else '/zh' + path
    else:
        other = '/' if lang == 'zh' else '/zh/'
    toggle = (f'<a href="{other}" class="lbtn">EN</a>' if lang == 'zh'
              else f'<a href="{other}" class="lbtn">中文</a>')
    return f'''<nav class="nav"><div class="nav-in">
<a href="{p}/" class="logo">{logo_img()}</a>
<div class="nlinks">{section_links(lang, p, False, current)}</div>
<div style="display:flex;gap:10px;align-items:center">{toggle}<button class="mbtn" onclick="document.getElementById('mm').classList.toggle('open')" aria-label="Menu">☰</button></div>
</div><div id="mm" class="mmenu">{section_links(lang, p, True, current)}</div></nav>'''

# Shared by every page, including the hand-written cb/ and us-stock/ ones and
# the pages that are only rebuilt on a full regeneration: those embed an old
# copy of CSS, so anything new site-wide goes here and patch_section_nav.py
# keeps a <style id="zx-site"> block in sync on all of them.
SITE_CSS = """.ndrop a.ndt{cursor:pointer;text-decoration:none}.mmenu a.ndgrp{text-decoration:none}
@media(min-width:769px) and (max-width:1100px){.nlinks{gap:15px}.nav-in{padding:0 14px}}
.nav .lbtn{white-space:nowrap}html[lang=en] .nlinks{gap:15px}
@media(min-width:769px) and (max-width:1120px){html[lang=en] .nlinks{display:none!important}html[lang=en] .mbtn{display:flex!important}html[lang=en] .mmenu.open{display:block!important}}
::selection{background:rgba(0,220,130,.28);color:#fff}
html{scrollbar-color:#1e2636 #06080d}
:focus-visible{outline:2px solid #00dc82;outline-offset:2px;border-radius:4px}
footer.zf{border-top:1px solid #161d2a;padding:52px 20px 26px;background:linear-gradient(180deg,#06080d,#04060a)}
.zf-in{max-width:1100px;margin:0 auto;display:grid;grid-template-columns:1.25fr 3fr;gap:44px}
.zf-brand .logo{font-size:15px}
.zf-brand p{color:#64748b;font-size:12.5px;line-height:1.75;margin-top:14px;max-width:270px}
.zf-book{display:flex;gap:12px;align-items:center;margin-top:18px;padding:10px 12px;max-width:270px;border:1px solid #1c2433;border-radius:10px;background:#0b0f16;transition:border-color .2s}
.zf-book:hover{border-color:#00dc82}
.zf-book img{width:38px;height:61px;border-radius:3px;object-fit:cover;box-shadow:0 4px 10px rgba(0,0,0,.5);flex:none}
.zf-book span{display:flex;flex-direction:column;gap:2px;line-height:1.35}
.zf-book small{font-size:10.5px;color:#64748b;letter-spacing:.04em}
.zf-book b{font-size:13px;color:#e2e8f0}
.zf-book em{font-style:normal;font-size:11px;color:#00dc82}
.zf-wx{display:flex;gap:12px;align-items:center;margin-top:10px;padding:10px 12px;max-width:270px;border:1px solid #1c2433;border-radius:10px;background:#0b0f16;transition:border-color .2s}
.zf-wx:hover{border-color:#00dc82}
.zf-wx img{width:76px;height:76px;border-radius:6px;background:#fff;flex:none}
.zf-wx span{display:flex;flex-direction:column;gap:3px;line-height:1.4}
.zf-wx small{font-size:10.5px;color:#64748b;letter-spacing:.04em}
.zf-wx b{font-size:13px;color:#e2e8f0}
.zf-wx em{font-style:normal;font-size:11px;color:#94a3b8}
.zf-wxa{display:block;margin-top:8px;max-width:270px;padding:9px 12px;border:1px solid #1c2433;border-radius:10px;background:#0b0f16;transition:border-color .2s}
.zf-wxa:hover{border-color:#00dc82}
.zf-wxa small{display:block;font-size:10.5px;color:#64748b;margin-bottom:3px}
.zf-wxa b{font-size:13px;color:#e2e8f0;font-weight:600;line-height:1.5}
.zf-wxa[hidden]{display:none}
.zf-cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:22px}
.zf-cols h4{font-size:11.5px;letter-spacing:.06em;color:#f1f5f9;margin:0 0 12px;font-weight:700}
.zf-cols a{display:block;color:#64748b;font-size:12.5px;padding:4px 0;transition:color .15s}
.zf-cols a:hover{color:#00dc82}
.zf-bot{max-width:1100px;margin:34px auto 0;padding-top:18px;border-top:1px solid #161d2a;display:flex;justify-content:space-between;gap:10px 24px;flex-wrap:wrap;color:#4b5567;font-size:11.5px}
@media(max-width:860px){.zf-in{grid-template-columns:1fr;gap:28px}.zf-cols{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:480px){.zf-cols{grid-template-columns:repeat(2,minmax(0,1fr))}}"""


# Traffic measurement, on every page of the main site and the three
# sub-domains (patch_section_nav.py keeps this block in sync on all of them).
#   GA4 — the main report, but googletagmanager.com is blocked in mainland
#         China, so mainland readers never reach it.
#   Cloudflare Web Analytics — cookieless, reachable from the mainland, so it
#         is the count to trust for the A-share and HK audience.
# Both load only on *.zxcapitalgroup.com, so local previews send nothing
# (append ?zxa=1 to force it while testing). ?zxa=off stops both for this
# browser (localStorage, plus a .zxcapitalgroup.com cookie so the sub-domains
# follow) and ?zxa=on undoes it: that keeps the owner's own visits out.
# Pages are grouped by market via
# content_group, and a few events say which tools people actually use:
#   nav_click     a link clicked, with where it sat (nav/footer/home/hub/content)
#   lang_switch   the 中文 / EN toggle
#   book_click    the author's book (footer card, home band, US hub)
#   wechat_click  a WeChat article (home cards, footer 'latest' line)
#   ui_interact   any button: tabs, filters, the IPO factor tool, calculators
#   contact_submit, share_image  sent from contact.js and share.js: a message that
#                 went through, and a result picture saved, copied or shared
GA_ID = "G-PLLR9YHTZ0"
CF_TOKEN = "04122e264ccb4267a6467b62e536078f"
ANALYTICS = ("<!--zx-analytics--><script>(function(){var h=location.hostname,"
"on=/(^|\\.)zxcapitalgroup\\.com$/.test(h),q=location.search,dbg=/[?&]zxa=1/.test(q),k='zx_noga',off=0;"
"function note(t){var f=function(){var d=document.createElement('div');d.textContent=t;"
"d.style.cssText='position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:99999;background:#0e131b;"
"color:#e2e8f0;border:1px solid #334155;border-radius:10px;padding:10px 16px;font:13px/1.5 sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.4)';"
"document.body.appendChild(d);setTimeout(function(){d.remove()},6000)};document.body?f():document.addEventListener('DOMContentLoaded',f)}"
"try{var dm=on?';domain=.zxcapitalgroup.com':'';"
"if(/[?&]zxa=off/.test(q)){localStorage.setItem(k,'1');document.cookie=k+'=1'+dm+';path=/;max-age=34560000;SameSite=Lax';"
"note('已关闭本浏览器的统计 · Analytics off for this browser')}"
"if(/[?&]zxa=on/.test(q)){localStorage.removeItem(k);document.cookie=k+'='+dm+';path=/;max-age=0';"
"note('已恢复本浏览器的统计 · Analytics back on for this browser')}"
"off=localStorage.getItem(k)||/(^|; )zx_noga=1/.test(document.cookie)}catch(e){}"
"if(off&&!dbg)return;"
"if(!on&&!dbg)return;"
"var s=document.createElement('script');s.async=1;"
"s.src='https://www.googletagmanager.com/gtag/js?id=" + GA_ID + "';document.head.appendChild(s);"
"var c=document.createElement('script');c.defer=1;"
"c.src='https://static.cloudflareinsights.com/beacon.min.js';"
"c.setAttribute('data-cf-beacon','{\"token\":\"" + CF_TOKEN + "\"}');document.head.appendChild(c);"
"window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};"
"var p=location.pathname.replace(/^\\/zh(?=\\/)/,''),g="
"/^\\/(cards|banking|miles|hotels|start)(\\/|$)/.test(p)?'信用卡':/^\\/realestate\\//.test(p)?'房地产':"
"/^(lof|options)\\./.test(h)||/^\\/(a-share|cb)\\//.test(p)?'A股':"
"/^usoption\\./.test(h)||/^\\/(us|valuation|us-stock|etf|stock)\\//.test(p)?'美股':"
"/^\\/hk\\//.test(p)?'港股':/^\\/gold\\//.test(p)?'黄金':/^\\/(btc|crypto|defi)\\//.test(p)?'加密':"
"/^\\/industry\\//.test(p)?'行业研究':/^\\/calculator\\//.test(p)?'工具':(p==='/'||p==='')?'首页':'其他';"
"gtag('js',new Date());gtag('config','" + GA_ID + "',{content_group:g,"
"page_lang:document.documentElement.lang||'',debug_mode:dbg||undefined});"
"var ua=navigator.userAgent||'';if(navigator.webdriver||/HeadlessChrome|bot|spider|crawl|Lighthouse|PhantomJS|Python|curl/i.test(ua))"
"gtag('event','bot_suspect',{content_group:g});"
"var vt=0,rd={30:'read_30s',90:'read_90s',180:'read_3min'};setInterval(function(){if(document.visibilityState!=='visible')return;"
"vt+=5;if(rd[vt])gtag('event',rd[vt],{content_group:g})},5000);"
"var used=0;document.addEventListener('input',function(e){if(used||!e.target.closest||!e.target.closest('input,select,textarea'))return;"
"used=1;gtag('event','tool_use',{content_group:g})},true);"
"var cp=0;document.addEventListener('copy',function(){if(cp)return;cp=1;gtag('event','copy_text',{content_group:g})});"
"function area(el){return el.closest('nav')?'nav':el.closest('footer')?'footer':"
"el.closest('.snap,.mk,.mo,.trust,.bookband,.wxs')?'home':el.closest('.panel')?'hub':'content'}"
"function txt(el){return (el.innerText||el.textContent||'').replace(/\\s+/g,' ').trim().slice(0,60)}"
"document.addEventListener('click',function(e){var t=e.target;if(!t.closest)return;"
"var a=t.closest('a[href]');if(a){if(a.hasAttribute('data-wxa')){"
"gtag('event','wechat_click',{article:a.getAttribute('data-wxa'),link_text:txt(a),area:area(a),content_group:g});return}"
"if(a.hasAttribute('data-book')){"
"gtag('event','book_click',{book:a.getAttribute('data-book'),area:area(a),content_group:g});return}"
"if(a.classList.contains('lbtn')){"
"gtag('event','lang_switch',{to:txt(a)});return}"
"gtag('event','nav_click',{link_text:txt(a),link_url:a.href,area:area(a),content_group:g});return}"
"var b=t.closest('button');if(b)gtag('event','ui_interact',{control:txt(b)||b.getAttribute('aria-label')||'',"
"area:area(b),content_group:g})},true)})();</script><!--/zx-analytics-->")


# The author's book, promoted in the footer of every page (and on the home
# page and US hub via gen_home.py). zh pages link the Chinese Kindle edition,
# en pages the English one. Absolute URLs so the subsites' footers work too.
BOOK = {
    "zh": dict(url="https://www.amazon.com/dp/B0GS917GT1",
               cover="https://zxcapitalgroup.com/assets/book-meigu30.jpg",
               title="美股30年", sub="1996—2026美国股市行情复盘"),
    "en": dict(url="https://www.amazon.com/dp/B0GSJ5MQN1",
               cover="https://zxcapitalgroup.com/assets/book-30years.jpg",
               title="30 Years of US Stocks", sub="The US market, 1996–2026"),
}


# The WeChat official account, on Chinese pages only (English readers are
# rarely on WeChat). The QR is regenerated from the account's follow link as
# plain square modules at error level H so it scans small; clicking it opens
# the full-size image, for phones that cannot scan their own screen.
WECHAT_QR = "https://zxcapitalgroup.com/assets/wechat-qr.png"
WECHAT_CARD = (f'<a class="zf-wx" data-wx="footer" href="{WECHAT_QR}" target="_blank" rel="noopener">'
               f'<img src="{WECHAT_QR}" alt="微信公众号「珍兴资本」二维码" width="76" height="76" loading="lazy">'
               '<span><small>微信公众号</small><b>珍兴资本</b>'
               '<em>美股复盘 · 港股打新分析<br>微信扫码，或搜索「珍兴资本」</em></span></a>'
               '<a class="zf-wxa" data-wxa="" href="#" target="_blank" rel="noopener" hidden><small>公众号最新文章</small><b></b></a>'
               "<script>(function(){var a=document.currentScript.previousElementSibling;"
               "fetch('/data/wechat.json').then(function(r){return r.json()}).then(function(d){var x=d.articles&&d.articles[0];if(!x)return;"
               "a.href=x.url;a.setAttribute('data-wxa',x.id);a.querySelector('b').textContent=x.title;a.hidden=false}).catch(function(){})})()</script>")


def footer(lang='en'):
    """Grouped the same way as the nav, so the two never disagree."""
    p = '/zh' if lang == 'zh' else ''
    zh = lang == 'zh'
    cols = []
    for key, en, zhn, items in SECTIONS:
        links = ''.join(
            f'<a href="{loc(href, p)}">{lzh if zh else len_}</a>'
            for href, len_, lzh in items if not (key == 'hk' and href == '/hk/'))
        cols.append(f'<div><h4>{zhn if zh else en}</h4>{links}</div>')
    cols.append(f'<div><h4>{"更多" if zh else "More"}</h4>'
                f'<a href="{loc("/blog/", p)}">{"博客" if zh else "Blog (Chinese)"}</a>'
                f'<a href="{p}/about.html">{"关于与数据来源" if zh else "About & sources"}</a></div>')
    blurb = ('美股、黄金、比特币、A股、港股，全品类资产套利策略。每一页都写明数据截至何时。' if zh else
             'Cross-asset arbitrage strategies across US stocks, gold, bitcoin, China and Hong Kong. '
             'Every page says when its data was taken.')
    note = ('仅供研究参考，不构成投资建议' if zh else
            'For research only. Not investment advice.')
    return (f'<footer class="zf"><div class="zf-in"><div class="zf-brand">'
            f'<a href="{p}/" class="logo">{logo_img(36)}</a><p>{blurb}</p>'
            f'<a class="zf-book" data-book="{"meigu30" if zh else "30years"}" href="{BOOK["zh" if zh else "en"]["url"]}" '
            f'target="_blank" rel="noopener"><img src="{BOOK["zh" if zh else "en"]["cover"]}" alt="" width="38" height="61" loading="lazy">'
            f'<span><small>{"作者著作" if zh else "By the author"}</small>'
            f'<b>{"《" + BOOK["zh"]["title"] + "》" if zh else BOOK["en"]["title"]}</b>'
            f'<em>{"Kindle 电子书 · 在 Amazon 查看 →" if zh else "Kindle edition on Amazon →"}</em></span></a>'
            + (WECHAT_CARD if zh else '') + '</div>'
            f'<div class="zf-cols">{"".join(cols)}</div></div>'
            f'<div class="zf-bot"><span>© 2026 ZX Capital · <a href="{p}/license.html">{"转载与数据授权" if zh else "Reuse and data licensing"}</a> · <a href="{p}/contact.html">{"联系我们" if zh else "Contact us"}</a></span><span>{note}</span></div></footer>')


# Search Console showed these crawled and left out of the index: the DeFi
# chain / protocol pages fill their tables in the browser, so Google sees an
# empty shell, and the small-cap coin pages are a grid of figures that every
# price site carries. They stay up for visitors and links, marked noindex and
# kept out of the sitemap so they do not weigh on how the rest is judged.
CRYPTO_INDEXED = {"BTC", "ETH", "BNB", "XRP", "SOL", "DOGE", "LINK", "ADA", "NEAR",
                  "LTC", "AVAX", "SUI"}

def noindex(path):
    p = path[3:] if path.startswith('/zh/') else path
    if p == '/wechat-cover/':
        return True
    if p.startswith('/crypto/') and p.endswith('.html'):
        return p[8:-5] not in CRYPTO_INDEXED
    return bool(re.match(r'/defi/(chain|protocol)/[^/]+\.html$', p))

ROBOTS_NOINDEX = '<meta name="robots" content="noindex,follow">'

# Set by scripts/refresh_market.py to page_analysis.render: written analysis
# appended to the ETF / stock / crypto detail pages.
EXTRA = None
# Set by scripts/refresh_market.py too: moves a finished page into the new design (zx_ui.reskin).
SKIN = None

# Bing Webmaster Tools ownership check (the same code is in /BingSiteAuth.xml)
BING_VERIFY = '<meta name="msvalidate.01" content="249DFA1C95B31F5E05AB70A0BA49879D">'
BING_VERIFY += '<meta name="baidu-site-verification" content="codeva-7blYJIx57x">'  # Baidu Search Resource Platform


def head(title, desc, path, lang='en'):
    alt_path = f'/zh{path}' if lang=='en' else path.replace('/zh','',1)
    en_path = path if lang=='en' else alt_path
    zh_path = f'/zh{path}' if lang=='en' else path
    return f'''<!DOCTYPE html><html lang="{lang}"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">{BING_VERIFY if path in ('/', '/zh/') else ''}
<title>{e(title)}</title><meta name="description" content="{e(desc[:160])}">{ROBOTS_NOINDEX if noindex(path) else ''}
<link rel="canonical" href="{DOMAIN}{path}">
<link rel="alternate" hreflang="en" href="{DOMAIN}{en_path}">
<link rel="alternate" hreflang="zh" href="{DOMAIN}{zh_path}">
<link rel="alternate" hreflang="x-default" href="{DOMAIN}{en_path}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc[:160])}">
<meta property="og:url" content="{DOMAIN}{path}"><meta property="og:type" content="website"><meta property="og:site_name" content="ZX Capital">{OG_IMAGE}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc[:160])}">
{FONTS}
<style>{CSS}</style><style id="zx-site">{SITE_CSS}</style>{ICONS}{ANALYTICS}</head><body>'''

# Set by scripts/refresh_market.py to the date the ETF / stock / crypto figures
# were pulled. Those pages carried hardcoded numbers with no date on them for
# months, so every page built from live data now says when it was taken.
DATA_ASOF = None
# Pages whose ticker could not be refreshed this run. They keep the previous
# numbers, so they must say so rather than inherit today's date.
DATA_STALE = set()
_STAMPED = re.compile(r'^(zh/)?(etf|stock|crypto)/')


def data_stamp(lang='en', stale=False):
    if not DATA_ASOF:
        return ''
    if stale:
        txt = ('这只标的本次未能取到行情，页面数字沿用上一次成功更新的数据，可能已明显过时'
               if lang == 'zh' else
               'Live data for this ticker could not be fetched; the figures below '
               'are from the last successful update and may be well out of date')
        col, bg, bd = 'var(--amb)', 'rgba(240,160,80,.08)', 'rgba(240,160,80,.3)'
    else:
        txt = (f'市场数据截至 {DATA_ASOF}（美股收盘价，每日自动刷新）· 公司简介与持仓结构更新较慢'
               if lang == 'zh' else
               f'Market data as of {DATA_ASOF} (US close, refreshed daily) · '
               f'profiles and holdings update less often')
        col, bg, bd = 'var(--td)', 'var(--card)', 'var(--bdr)'
    return (f'<p style="color:{col};font-size:11.5px;margin:-8px 0 20px;'
            f'padding:7px 12px;background:{bg};border:1px solid {bd};'
            f'border-radius:8px;display:inline-block">{txt}</p>')


def _insert_stamp(filepath, html):
    """Put the as-of line just under the breadcrumb, or under the page intro on
    index pages, which have no breadcrumb."""
    lang = 'zh' if filepath.startswith('zh/') else 'en'
    key = filepath[3:] if filepath.startswith('zh/') else filepath
    stamp = data_stamp(lang, stale=key in DATA_STALE)
    if not stamp:
        return html
    m = re.search(r'<div class="bc">.*?</div>', html, re.S)
    if not m:
        m = re.search(r'<p class="sub"[^>]*>.*?</p>', html, re.S)
    if m:
        return html[:m.end()] + stamp + html[m.end():]
    return html.replace('<footer>', stamp + '<footer>', 1)


def page(filepath, content):
    if DATA_ASOF and _STAMPED.match(filepath.replace('\\', '/')):
        content = _insert_stamp(filepath.replace('\\', '/'), content)
    if SKIN:
        content = SKIN(filepath.replace('\\', '/'), content)
    d = os.path.dirname(filepath)
    if d: os.makedirs(os.path.join(OUT, d), exist_ok=True)
    with open(os.path.join(OUT, filepath), 'w', encoding='utf-8') as f:
        f.write(content)

def breadcrumb_json(items, lang='en'):
    """items = [(name, url), ...] last item has no url"""
    il = []
    for i,(n,u) in enumerate(items):
        it = {"@type":"ListItem","position":i+1,"name":n}
        if u: it["item"] = f"{DOMAIN}{u}"
        il.append(it)
    return f'<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":il})}</script>'

def metric(label, value, cls=''):
    return f'<div class="met"><div class="met-l">{e(label)}</div><div class="met-v {cls}">{e(value)}</div></div>'

# ============================================================
# DATA
# ============================================================
SECTOR_ZH = {"Technology": "科技", "Financials": "金融", "Healthcare": "医疗", "Consumer Disc.": "可选消费",
             "Communication": "通信", "Industrials": "工业", "Consumer Stap.": "必需消费", "Energy": "能源",
             "Utilities": "公用事业", "Real Estate": "房地产", "Materials": "原材料"}

ETFS = [
    {"t":"SPY","n":"SPDR S&P 500 ETF Trust","n_zh":"SPDR标普500ETF","exp":"0.09%","yld":"1.22%","ytd":"+12.4%","aum":"$562B","pe":"22.8","beta":"1.0","hold":503,"cat":"Large Blend","iss":"State Street","inc":"1993-01-22","price":"$528.32",
     "desc":"SPY tracks the S&P 500 index, providing broad exposure to large-cap U.S. equities. It is the world's largest and most liquid ETF.",
     "desc_zh":"SPY追踪标普500指数，提供对美国大盘股的广泛敞口。它是全球最大、流动性最强的ETF。",
     "top":[("AAPL",7.1),("MSFT",6.8),("NVDA",6.2),("AMZN",3.8),("GOOGL",2.1),("META",2.0),("BRK.B",1.8),("TSLA",1.6),("UNH",1.4),("JPM",1.3)],
     "sec":[("Technology",31.2),("Financials",13.4),("Healthcare",12.8),("Consumer Disc.",10.6),("Communication",9.1),("Industrials",8.7),("Consumer Stap.",5.9),("Energy",3.6)],
     "ret":{"1m":"+2.1%","3m":"+5.8%","6m":"+9.2%","1y":"+12.4%","3y":"+10.2%","5y":"+14.8%","10y":"+12.6%"}},
    {"t":"QQQ","n":"Invesco QQQ Trust","n_zh":"景顺QQQ信托","exp":"0.20%","yld":"0.51%","ytd":"+15.8%","aum":"$312B","pe":"28.4","beta":"1.12","hold":101,"cat":"Large Growth","iss":"Invesco","inc":"1999-03-10","price":"$485.60",
     "desc":"QQQ tracks the Nasdaq-100 Index, consisting of the 100 largest non-financial companies listed on Nasdaq. Heavily weighted toward technology and growth stocks.",
     "desc_zh":"QQQ追踪纳斯达克100指数，涵盖纳斯达克上市的100家最大非金融公司。重仓科技和成长股。",
     "top":[("AAPL",8.9),("MSFT",8.1),("NVDA",7.6),("AMZN",5.4),("META",4.8),("AVGO",4.2),("GOOGL",2.8),("GOOG",2.7),("COST",2.5),("TSLA",2.4)],
     "sec":[("Technology",57.8),("Communication",16.2),("Consumer Disc.",13.4),("Healthcare",6.8),("Consumer Stap.",3.2),("Industrials",1.8),("Utilities",0.8)],
     "ret":{"1m":"+3.2%","3m":"+7.4%","6m":"+11.8%","1y":"+15.8%","3y":"+12.1%","5y":"+18.4%","10y":"+17.2%"}},
    {"t":"VTI","n":"Vanguard Total Stock Market ETF","n_zh":"先锋全股市ETF","exp":"0.03%","yld":"1.28%","ytd":"+11.2%","aum":"$418B","pe":"21.6","beta":"1.0","hold":3942,"cat":"Large Blend","iss":"Vanguard","inc":"2001-05-24","price":"$278.40",
     "desc":"VTI provides exposure to the entire U.S. stock market, including small-, mid-, and large-cap growth and value stocks. Ultra-low expense ratio makes it a core portfolio holding.",
     "desc_zh":"VTI提供对整个美国股市的敞口，包括小盘、中盘和大盘成长及价值股。超低费率使其成为核心投资组合持仓。",
     "top":[("AAPL",6.4),("MSFT",5.8),("NVDA",5.2),("AMZN",3.4),("GOOGL",1.9),("META",1.8),("BRK.B",1.5),("TSLA",1.4),("UNH",1.2),("JPM",1.1)],
     "sec":[("Technology",29.8),("Financials",13.1),("Healthcare",12.6),("Consumer Disc.",10.8),("Industrials",9.4),("Communication",8.2),("Consumer Stap.",5.4),("Energy",4.1)],
     "ret":{"1m":"+1.8%","3m":"+5.2%","6m":"+8.6%","1y":"+11.2%","3y":"+9.8%","5y":"+13.6%","10y":"+11.8%"}},
    {"t":"SCHD","n":"Schwab U.S. Dividend Equity ETF","n_zh":"嘉信美国红利ETF","exp":"0.06%","yld":"3.38%","ytd":"+5.1%","aum":"$63B","pe":"16.2","beta":"0.82","hold":104,"cat":"Large Value","iss":"Schwab","inc":"2011-10-20","price":"$82.45",
     "desc":"SCHD focuses on high-quality U.S. dividend-paying stocks selected by fundamental criteria. Known for consistent dividend growth and lower volatility.",
     "desc_zh":"SCHD专注于通过基本面标准筛选的高质量美国派息股票。以持续的股息增长和较低波动率著称。",
     "top":[("ABBV",4.4),("HD",4.2),("CVX",4.1),("MRK",4.0),("PEP",3.8),("AMGN",3.6),("KO",3.4),("VZ",3.2),("CSCO",3.0),("PFE",2.8)],
     "sec":[("Healthcare",16.4),("Financials",15.8),("Consumer Stap.",14.2),("Industrials",13.6),("Technology",12.4),("Energy",8.6),("Communication",6.2),("Consumer Disc.",5.8)],
     "ret":{"1m":"+0.8%","3m":"+2.4%","6m":"+3.8%","1y":"+5.1%","3y":"+7.2%","5y":"+10.8%","10y":"+11.2%"}},
    {"t":"VOO","n":"Vanguard S&P 500 ETF","n_zh":"先锋标普500 ETF","exp":"0.03%","yld":"1.24%","ytd":"+12.3%","aum":"$498B","pe":"22.6","beta":"1.0","hold":503,"cat":"Large Blend","iss":"Vanguard","inc":"2010-09-07","price":"$486.20",
     "desc":"VOO tracks the S&P 500 with one of the lowest expense ratios available. Vanguard's flagship index fund for broad U.S. large-cap exposure.",
     "desc_zh":"VOO以极低的费率追踪标普500指数。是先锋集团旗舰指数基金，提供广泛的美国大盘股敞口。",
     "top":[("AAPL",7.1),("MSFT",6.8),("NVDA",6.2),("AMZN",3.8),("GOOGL",2.1),("META",2.0),("BRK.B",1.8),("TSLA",1.6),("UNH",1.4),("JPM",1.3)],
     "sec":[("Technology",31.2),("Financials",13.4),("Healthcare",12.8),("Consumer Disc.",10.6),("Communication",9.1),("Industrials",8.7),("Consumer Stap.",5.9),("Energy",3.6)],
     "ret":{"1m":"+2.1%","3m":"+5.7%","6m":"+9.1%","1y":"+12.3%","3y":"+10.1%","5y":"+14.7%","10y":"+12.5%"}},
    {"t":"IVV","n":"iShares Core S&P 500 ETF","n_zh":"iShares核心标普500 ETF","exp":"0.03%","yld":"1.26%","ytd":"+12.3%","aum":"$548B","pe":"22.7","beta":"1.0","hold":503,"cat":"Large Blend","iss":"BlackRock","inc":"2000-05-15","price":"$582.80",
     "desc":"IVV is BlackRock's core S&P 500 tracking ETF with an ultra-low expense ratio. One of the three largest ETFs by assets under management globally.",
     "desc_zh":"IVV是贝莱德核心标普500追踪ETF，费率极低。按管理资产规模排名全球前三。",
     "top":[("AAPL",7.1),("MSFT",6.8),("NVDA",6.2),("AMZN",3.8),("GOOGL",2.1),("META",2.0),("BRK.B",1.8),("TSLA",1.6),("UNH",1.4),("JPM",1.3)],
     "sec":[("Technology",31.2),("Financials",13.4),("Healthcare",12.8),("Consumer Disc.",10.6),("Communication",9.1),("Industrials",8.7),("Consumer Stap.",5.9),("Energy",3.6)],
     "ret":{"1m":"+2.1%","3m":"+5.8%","6m":"+9.2%","1y":"+12.3%","3y":"+10.2%","5y":"+14.7%","10y":"+12.5%"}},
    {"t":"VGT","n":"Vanguard Information Technology ETF","n_zh":"先锋信息技术ETF","exp":"0.10%","yld":"0.58%","ytd":"+16.2%","aum":"$78B","pe":"30.2","beta":"1.18","hold":316,"cat":"Technology","iss":"Vanguard","inc":"2004-01-26","price":"$582.10",
     "desc":"VGT provides targeted exposure to the U.S. information technology sector. Includes hardware, software, and semiconductor companies.",
     "desc_zh":"VGT提供对美国信息技术行业的集中敞口，涵盖硬件、软件和半导体公司。",
     "top":[("AAPL",16.8),("MSFT",15.2),("NVDA",14.6),("AVGO",5.8),("CRM",2.4),("ACN",2.2),("ADBE",2.0),("AMD",1.8),("CSCO",1.6),("ORCL",1.5)],
     "sec":[("Software",36.4),("Semiconductors",28.6),("Hardware",18.2),("IT Services",16.8)],
     "ret":{"1m":"+3.4%","3m":"+8.2%","6m":"+13.1%","1y":"+16.2%","3y":"+11.8%","5y":"+19.4%","10y":"+18.6%"}},
    {"t":"ARKK","n":"ARK Innovation ETF","n_zh":"ARK创新ETF","exp":"0.75%","yld":"0.00%","ytd":"-2.4%","aum":"$6.8B","pe":"N/A","beta":"1.62","hold":35,"cat":"Large Growth","iss":"ARK Invest","inc":"2014-10-31","price":"$48.20",
     "desc":"ARKK is an actively managed ETF focused on disruptive innovation across genomics, automation, AI, fintech, and next-gen internet. High risk, high potential return.",
     "desc_zh":"ARKK是一只主动管理的ETF，专注于基因组学、自动化、AI、金融科技和下一代互联网领域的颠覆性创新。",
     "top":[("TSLA",10.2),("COIN",8.4),("ROKU",6.8),("SHOP",5.6),("SQ",5.2),("RBLX",4.8),("U",4.4),("PLTR",4.2),("TWLO",3.8),("ZM",3.6)],
     "sec":[("Technology",38.4),("Communication",22.6),("Healthcare",18.2),("Financials",12.4),("Consumer Disc.",8.4)],
     "ret":{"1m":"-1.2%","3m":"-3.4%","6m":"-0.8%","1y":"-2.4%","3y":"-18.6%","5y":"+2.4%","10y":"N/A"}},
    # More ETFs - adding 72 more
    {"t":"XLK","n":"Technology Select Sector SPDR","n_zh":"科技精选行业SPDR","exp":"0.09%","yld":"0.62%","ytd":"+15.4%","aum":"$72B","pe":"29.8","beta":"1.16","hold":64,"cat":"Technology","iss":"State Street","inc":"1998-12-16","price":"$228.40",
     "desc":"XLK tracks the Technology Select Sector Index, providing concentrated exposure to S&P 500 tech companies including Apple, Microsoft, and Nvidia.",
     "desc_zh":"XLK追踪科技精选行业指数，集中投资标普500科技公司。",
     "top":[("AAPL",21.2),("MSFT",19.8),("NVDA",18.4),("AVGO",5.2),("CRM",2.6),("ACN",2.4),("ADBE",2.2),("AMD",2.0),("CSCO",1.8),("ORCL",1.6)],
     "sec":[("Software",34.2),("Semiconductors",30.8),("Hardware",19.6),("IT Services",15.4)],
     "ret":{"1m":"+3.2%","3m":"+7.8%","6m":"+12.4%","1y":"+15.4%","3y":"+11.2%","5y":"+18.8%","10y":"+17.4%"}},
    {"t":"XLF","n":"Financial Select Sector SPDR","n_zh":"金融精选行业SPDR","exp":"0.09%","yld":"1.42%","ytd":"+8.6%","aum":"$42B","pe":"15.4","beta":"1.08","hold":72,"cat":"Financials","iss":"State Street","inc":"1998-12-16","price":"$44.80",
     "desc":"XLF provides exposure to U.S. financial sector companies including banks, insurance, and capital markets firms within the S&P 500.",
     "desc_zh":"XLF提供对美国金融行业的敞口，包括银行、保险和资本市场公司。",
     "top":[("BRK.B",13.2),("JPM",10.4),("V",7.8),("MA",6.4),("BAC",4.2),("WFC",3.6),("GS",3.2),("MS",2.8),("SCHW",2.4),("AXP",2.2)],
     "sec":[("Banks",28.4),("Capital Markets",22.6),("Insurance",18.4),("Financial Services",16.2),("Consumer Finance",14.4)],
     "ret":{"1m":"+1.8%","3m":"+4.2%","6m":"+6.8%","1y":"+8.6%","3y":"+9.4%","5y":"+11.2%","10y":"+10.8%"}},
    {"t":"XLE","n":"Energy Select Sector SPDR","n_zh":"能源精选行业SPDR","exp":"0.09%","yld":"3.28%","ytd":"-4.2%","aum":"$36B","pe":"12.4","beta":"1.22","hold":23,"cat":"Energy","iss":"State Street","inc":"1998-12-16","price":"$82.60",
     "desc":"XLE tracks the energy sector of the S&P 500, heavily weighted in integrated oil & gas and exploration companies.",
     "desc_zh":"XLE追踪标普500能源板块，主要投资于综合油气和勘探公司。",
     "top":[("XOM",22.8),("CVX",16.4),("COP",8.2),("EOG",5.4),("SLB",4.8),("MPC",4.2),("PSX",3.6),("PXD",3.2),("VLO",2.8),("OXY",2.6)],
     "sec":[("Integrated Oil & Gas",42.6),("Exploration & Production",24.8),("Refining",16.4),("Oil Services",12.2),("Pipeline",4.0)],
     "ret":{"1m":"-1.4%","3m":"-2.8%","6m":"-3.2%","1y":"-4.2%","3y":"+12.4%","5y":"+8.6%","10y":"+4.2%"}},
    {"t":"XLV","n":"Health Care Select Sector SPDR","n_zh":"医疗健康精选行业SPDR","exp":"0.09%","yld":"1.52%","ytd":"+4.8%","aum":"$38B","pe":"18.6","beta":"0.72","hold":60,"cat":"Healthcare","iss":"State Street","inc":"1998-12-16","price":"$148.20",
     "desc":"XLV provides exposure to S&P 500 healthcare companies including pharmaceuticals, biotech, medical devices, and health insurance.",
     "desc_zh":"XLV提供对标普500医疗健康公司的敞口，涵盖制药、生物科技、医疗器械和健康保险。",
     "top":[("LLY",12.4),("UNH",10.8),("JNJ",7.2),("MRK",5.8),("ABBV",5.4),("TMO",4.6),("ABT",4.2),("PFE",3.8),("DHR",3.4),("AMGN",3.2)],
     "sec":[("Pharma",36.8),("Health Insurance",18.4),("Medical Devices",16.2),("Biotech",14.6),("Life Sciences",14.0)],
     "ret":{"1m":"+0.6%","3m":"+2.4%","6m":"+3.6%","1y":"+4.8%","3y":"+6.2%","5y":"+8.4%","10y":"+10.2%"}},
    {"t":"DIA","n":"SPDR Dow Jones Industrial Average ETF","n_zh":"SPDR道琼斯工业平均ETF","exp":"0.16%","yld":"1.68%","ytd":"+8.2%","aum":"$36B","pe":"20.4","beta":"0.92","hold":30,"cat":"Large Value","iss":"State Street","inc":"1998-01-14","price":"$428.60",
     "desc":"DIA tracks the Dow Jones Industrial Average, consisting of 30 blue-chip U.S. stocks. A price-weighted index of America's largest companies.",
     "desc_zh":"DIA追踪道琼斯工业平均指数，由30只美国蓝筹股组成。",
     "top":[("UNH",9.8),("GS",7.4),("MSFT",6.2),("HD",5.8),("CAT",5.4),("AMGN",5.2),("V",4.8),("CRM",4.4),("MCD",4.2),("BA",3.8)],
     "sec":[("Healthcare",18.4),("Technology",17.6),("Financials",16.8),("Industrials",14.2),("Consumer Disc.",12.4),("Consumer Stap.",8.6)],
     "ret":{"1m":"+1.4%","3m":"+4.2%","6m":"+6.4%","1y":"+8.2%","3y":"+8.6%","5y":"+10.4%","10y":"+10.8%"}},
    {"t":"IWM","n":"iShares Russell 2000 ETF","n_zh":"iShares罗素2000 ETF","exp":"0.19%","yld":"1.14%","ytd":"+4.6%","aum":"$72B","pe":"24.8","beta":"1.24","hold":1974,"cat":"Small Blend","iss":"BlackRock","inc":"2000-05-22","price":"$218.40",
     "desc":"IWM tracks the Russell 2000 Index of small-cap U.S. stocks. Provides diversified exposure to smaller, growth-oriented companies.",
     "desc_zh":"IWM追踪罗素2000小盘股指数，提供对较小型成长导向公司的多元化敞口。",
     "top":[("SMCI",1.2),("ONTO",0.8),("SWAV",0.7),("FN",0.6),("CRDO",0.6),("CEIX",0.5),("LNTH",0.5),("CVNA",0.5),("ANF",0.5),("AFRM",0.4)],
     "sec":[("Healthcare",16.2),("Financials",15.8),("Industrials",15.4),("Technology",14.2),("Consumer Disc.",12.8),("Energy",6.4),("Real Estate",5.8)],
     "ret":{"1m":"+0.8%","3m":"+2.2%","6m":"+3.4%","1y":"+4.6%","3y":"+3.2%","5y":"+7.8%","10y":"+8.4%"}},
    {"t":"EFA","n":"iShares MSCI EAFE ETF","n_zh":"iShares MSCI EAFE ETF","exp":"0.32%","yld":"2.86%","ytd":"+6.8%","aum":"$62B","pe":"14.8","beta":"0.88","hold":782,"cat":"Foreign Large Blend","iss":"BlackRock","inc":"2001-08-14","price":"$82.40",
     "desc":"EFA tracks developed market stocks outside the U.S. and Canada, covering Europe, Australasia, and the Far East.",
     "desc_zh":"EFA追踪美国和加拿大以外的发达市场股票，覆盖欧洲、澳大拉西亚和远东地区。",
     "top":[("ASML",2.4),("NOVO",2.2),("SAP",1.8),("NESN",1.6),("SHEL",1.4),("AZN",1.4),("ROG",1.2),("LVMH",1.2),("TM",1.0),("HSBA",1.0)],
     "sec":[("Financials",18.6),("Industrials",14.8),("Healthcare",13.2),("Consumer Disc.",11.4),("Technology",10.8),("Consumer Stap.",9.6),("Materials",7.2)],
     "ret":{"1m":"+1.2%","3m":"+3.4%","6m":"+5.2%","1y":"+6.8%","3y":"+4.6%","5y":"+6.2%","10y":"+5.4%"}},
    {"t":"EEM","n":"iShares MSCI Emerging Markets ETF","n_zh":"iShares MSCI新兴市场ETF","exp":"0.68%","yld":"2.12%","ytd":"+3.2%","aum":"$22B","pe":"12.6","beta":"0.96","hold":1386,"cat":"Diversified Emerging","iss":"BlackRock","inc":"2003-04-07","price":"$42.80",
     "desc":"EEM provides exposure to large and mid-cap emerging market stocks across China, India, Taiwan, South Korea, and Brazil.",
     "desc_zh":"EEM提供对中国、印度、台湾、韩国和巴西等新兴市场大中盘股的敞口。",
     "top":[("TSM",8.4),("TCEHY",4.2),("BABA",3.1),("SMSN",2.8),("RELIANCE",1.4),("INFY",1.2),("PDD",1.1),("JD",0.9),("VALE",0.8),("ITUB",0.7)],
     "sec":[("Technology",22.4),("Financials",20.8),("Consumer Disc.",14.6),("Communication",10.2),("Materials",8.4),("Energy",6.8),("Industrials",6.2)],
     "ret":{"1m":"+0.4%","3m":"+1.8%","6m":"+2.4%","1y":"+3.2%","3y":"+1.4%","5y":"+3.6%","10y":"+4.2%"}},
    {"t":"AGG","n":"iShares Core U.S. Aggregate Bond ETF","n_zh":"iShares核心美国综合债券ETF","exp":"0.03%","yld":"4.28%","ytd":"+1.8%","aum":"$118B","pe":"N/A","beta":"0.04","hold":11942,"cat":"Intermediate Core Bond","iss":"BlackRock","inc":"2003-09-22","price":"$98.60",
     "desc":"AGG tracks the Bloomberg U.S. Aggregate Bond Index, providing broad exposure to U.S. investment-grade bonds. Core fixed-income holding.",
     "desc_zh":"AGG追踪彭博美国综合债券指数，提供对美国投资级债券的广泛敞口。是核心固收持仓选择。",
     "top":[],
     "sec":[("Treasury",42.6),("MBS",26.4),("Corporate",18.2),("Agency",8.4),("ABS",4.4)],
     "ret":{"1m":"+0.2%","3m":"+0.6%","6m":"+1.2%","1y":"+1.8%","3y":"-2.4%","5y":"+0.8%","10y":"+1.6%"}},
    {"t":"BND","n":"Vanguard Total Bond Market ETF","n_zh":"先锋全债市ETF","exp":"0.03%","yld":"4.32%","ytd":"+1.6%","aum":"$112B","pe":"N/A","beta":"0.04","hold":10148,"cat":"Intermediate Core Bond","iss":"Vanguard","inc":"2007-04-03","price":"$72.40",
     "desc":"BND tracks the Bloomberg U.S. Aggregate Float Adjusted Index. Vanguard's flagship bond ETF with broad U.S. fixed-income exposure.",
     "desc_zh":"BND追踪彭博美国综合浮动调整指数。先锋旗舰债券ETF。",
     "top":[],"sec":[("Treasury",44.2),("MBS",24.8),("Corporate",17.6),("Agency",8.2),("ABS",5.2)],
     "ret":{"1m":"+0.2%","3m":"+0.5%","6m":"+1.0%","1y":"+1.6%","3y":"-2.6%","5y":"+0.6%","10y":"+1.4%"}},
    {"t":"GLD","n":"SPDR Gold Shares","n_zh":"SPDR黄金ETF","exp":"0.40%","yld":"0.00%","ytd":"+14.8%","aum":"$68B","pe":"N/A","beta":"0.08","hold":1,"cat":"Commodities","iss":"State Street","inc":"2004-11-18","price":"$248.60",
     "desc":"GLD is backed by physical gold bullion held in vaults. The world's largest physically backed gold ETF, providing direct exposure to gold prices.",
     "desc_zh":"GLD以保管库中的实物金条作为支撑。全球最大的实物黄金ETF，提供对金价的直接敞口。",
     "top":[],"sec":[("Gold",100.0)],
     "ret":{"1m":"+4.2%","3m":"+8.6%","6m":"+12.4%","1y":"+14.8%","3y":"+8.2%","5y":"+10.6%","10y":"+6.8%"}},
    {"t":"TLT","n":"iShares 20+ Year Treasury Bond ETF","n_zh":"iShares 20+年国债ETF","exp":"0.15%","yld":"4.42%","ytd":"-2.8%","aum":"$48B","pe":"N/A","beta":"0.18","hold":42,"cat":"Long Government","iss":"BlackRock","inc":"2002-07-22","price":"$88.40",
     "desc":"TLT provides exposure to U.S. Treasury bonds with remaining maturities greater than 20 years. Highly sensitive to interest rate changes.",
     "desc_zh":"TLT提供对剩余期限超过20年的美国国债的敞口。对利率变化高度敏感。",
     "top":[],"sec":[("Long-Term Treasury",100.0)],
     "ret":{"1m":"-0.8%","3m":"-1.4%","6m":"-2.2%","1y":"-2.8%","3y":"-12.4%","5y":"-4.6%","10y":"-0.8%"}},
    {"t":"VNQ","n":"Vanguard Real Estate ETF","n_zh":"先锋房地产ETF","exp":"0.12%","yld":"3.82%","ytd":"+2.4%","aum":"$34B","pe":"32.4","beta":"0.92","hold":156,"cat":"Real Estate","iss":"Vanguard","inc":"2004-09-23","price":"$86.20",
     "desc":"VNQ tracks the MSCI US Investable Market Real Estate 25/50 Index. Provides diversified REIT exposure across commercial, residential, and specialty real estate.",
     "desc_zh":"VNQ追踪MSCI美国可投资市场房地产指数，提供多元化的REITs敞口。",
     "top":[("PLD",8.2),("AMT",6.4),("EQIX",5.8),("CCI",4.2),("SPG",3.6),("PSA",3.4),("O",3.2),("DLR",2.8),("WELL",2.6),("VICI",2.4)],
     "sec":[("Specialized REITs",32.4),("Industrial",14.8),("Residential",14.2),("Retail",12.6),("Office",8.4),("Healthcare",8.2),("Diversified",9.4)],
     "ret":{"1m":"+0.4%","3m":"+1.2%","6m":"+1.8%","1y":"+2.4%","3y":"-4.2%","5y":"+4.8%","10y":"+6.4%"}},
    {"t":"VXUS","n":"Vanguard Total International Stock ETF","n_zh":"先锋全国际股市ETF","exp":"0.07%","yld":"2.92%","ytd":"+5.8%","aum":"$72B","pe":"14.2","beta":"0.86","hold":8526,"cat":"Foreign Large Blend","iss":"Vanguard","inc":"2011-01-26","price":"$60.40",
     "desc":"VXUS provides exposure to stocks in developed and emerging markets outside the U.S. Covers over 8,000 stocks across 49 countries.",
     "desc_zh":"VXUS提供对美国以外发达市场和新兴市场股票的敞口，覆盖49个国家超过8000只股票。",
     "top":[("TSM",2.2),("ASML",1.4),("NOVO",1.2),("SAP",1.0),("NESN",0.9),("SHEL",0.8),("TCEHY",0.8),("AZN",0.7),("ROG",0.7),("SMSN",0.7)],
     "sec":[("Financials",18.4),("Industrials",13.6),("Technology",12.8),("Consumer Disc.",11.2),("Healthcare",10.4),("Consumer Stap.",8.6),("Materials",7.4)],
     "ret":{"1m":"+1.0%","3m":"+2.8%","6m":"+4.4%","1y":"+5.8%","3y":"+3.4%","5y":"+5.2%","10y":"+4.8%"}},
    {"t":"VIG","n":"Vanguard Dividend Appreciation ETF","n_zh":"先锋股息增长ETF","exp":"0.06%","yld":"1.72%","ytd":"+9.4%","aum":"$88B","pe":"21.8","beta":"0.86","hold":316,"cat":"Large Blend","iss":"Vanguard","inc":"2006-04-21","price":"$192.40",
     "desc":"VIG focuses on companies with a track record of increasing dividends for at least 10 consecutive years. Quality-oriented dividend growth strategy.",
     "desc_zh":"VIG专注于连续至少10年增加股息的公司。以质量为导向的股息增长策略。",
     "top":[("AAPL",4.8),("MSFT",4.4),("JPM",3.8),("UNH",3.4),("V",3.2),("MA",2.8),("HD",2.6),("PG",2.4),("AVGO",2.2),("JNJ",2.0)],
     "sec":[("Technology",24.6),("Financials",18.4),("Healthcare",16.2),("Industrials",14.8),("Consumer Disc.",10.4),("Consumer Stap.",8.2)],
     "ret":{"1m":"+1.6%","3m":"+4.4%","6m":"+7.2%","1y":"+9.4%","3y":"+8.6%","5y":"+11.2%","10y":"+10.8%"}},
    {"t":"JEPI","n":"JPMorgan Equity Premium Income ETF","n_zh":"摩根大通股权溢价收入ETF","exp":"0.35%","yld":"7.12%","ytd":"+4.2%","aum":"$36B","pe":"16.8","beta":"0.62","hold":120,"cat":"Large Value","iss":"JPMorgan","inc":"2020-05-20","price":"$58.40",
     "desc":"JEPI generates income through a combination of equity holdings and selling call options on the S&P 500. Popular for monthly income seekers.",
     "desc_zh":"JEPI通过持有股票和卖出标普500看涨期权的组合来产生收入。深受寻求月度收入的投资者欢迎。",
     "top":[("MSFT",2.4),("AMZN",1.8),("AAPL",1.6),("META",1.4),("GOOGL",1.2),("PG",1.0),("UNH",1.0),("HD",0.9),("V",0.9),("JNJ",0.8)],
     "sec":[("Technology",18.4),("Healthcare",14.6),("Financials",14.2),("Consumer Disc.",12.8),("Industrials",11.4),("Consumer Stap.",8.4)],
     "ret":{"1m":"+0.6%","3m":"+1.8%","6m":"+2.8%","1y":"+4.2%","3y":"+5.8%","5y":"N/A","10y":"N/A"}},
    {"t":"JEPQ","n":"JPMorgan Nasdaq Equity Premium Income ETF","n_zh":"摩根大通纳斯达克股权溢价收入ETF","exp":"0.35%","yld":"8.42%","ytd":"+6.8%","aum":"$18B","pe":"24.2","beta":"0.74","hold":82,"cat":"Large Growth","iss":"JPMorgan","inc":"2022-05-03","price":"$54.60",
     "desc":"JEPQ generates income by investing in Nasdaq-100 stocks while selling call options. Higher income potential with tech sector growth exposure.",
     "desc_zh":"JEPQ通过投资纳斯达克100股票并卖出看涨期权来产生收入。兼具高收入潜力和科技行业成长敞口。",
     "top":[("AAPL",8.2),("MSFT",7.4),("NVDA",6.8),("AMZN",5.2),("META",4.6),("AVGO",3.8),("GOOGL",2.6),("GOOG",2.4),("COST",2.2),("TSLA",2.0)],
     "sec":[("Technology",52.4),("Communication",16.8),("Consumer Disc.",14.2),("Healthcare",8.4),("Consumer Stap.",4.6)],
     "ret":{"1m":"+1.2%","3m":"+3.2%","6m":"+5.0%","1y":"+6.8%","3y":"N/A","5y":"N/A","10y":"N/A"}},
    {"t":"SOXX","n":"iShares Semiconductor ETF","n_zh":"iShares半导体ETF","exp":"0.35%","yld":"0.62%","ytd":"+18.4%","aum":"$14B","pe":"26.8","beta":"1.42","hold":30,"cat":"Technology","iss":"BlackRock","inc":"2001-07-10","price":"$262.40",
     "desc":"SOXX tracks the ICE Semiconductor Index, providing targeted exposure to U.S. semiconductor companies driving AI and computing innovation.",
     "desc_zh":"SOXX追踪ICE半导体指数，集中投资于推动AI和计算创新的美国半导体公司。",
     "top":[("NVDA",9.8),("AVGO",9.2),("AMD",7.4),("QCOM",6.8),("TXN",6.2),("INTC",4.8),("MRVL",4.4),("ADI",4.2),("MU",4.0),("LRCX",3.8)],
     "sec":[("Semiconductors",68.4),("Semiconductor Equipment",22.6),("EDA/IP",9.0)],
     "ret":{"1m":"+4.2%","3m":"+9.8%","6m":"+14.6%","1y":"+18.4%","3y":"+14.2%","5y":"+24.6%","10y":"+22.8%"}},
    {"t":"GDX","n":"VanEck Gold Miners ETF","n_zh":"VanEck黄金矿业ETF","exp":"0.51%","yld":"1.52%","ytd":"+22.4%","aum":"$14B","pe":"18.6","beta":"0.42","hold":52,"cat":"Equity Precious Metals","iss":"VanEck","inc":"2006-05-16","price":"$42.80",
     "desc":"GDX tracks the NYSE Arca Gold Miners Index, investing in gold mining companies. Leveraged play on gold prices with mining company operations.",
     "desc_zh":"GDX追踪纽约证券交易所Arca黄金矿业指数，投资于黄金开采公司。",
     "top":[("NEM",12.4),("GOLD",10.8),("AEM",8.2),("FNV",6.4),("WPM",6.2),("RGLD",4.8),("AGI",4.2),("KGC",3.8),("AU",3.4),("IAG",3.0)],
     "sec":[("Gold Mining",82.4),("Silver Mining",8.6),("Precious Metals Streaming",9.0)],
     "ret":{"1m":"+6.2%","3m":"+12.8%","6m":"+18.4%","1y":"+22.4%","3y":"+4.6%","5y":"+8.2%","10y":"+4.4%"}},
    {"t":"XBI","n":"SPDR S&P Biotech ETF","n_zh":"SPDR标普生物科技ETF","exp":"0.35%","yld":"0.00%","ytd":"+2.8%","aum":"$7.2B","pe":"N/A","beta":"1.18","hold":142,"cat":"Health","iss":"State Street","inc":"2006-01-31","price":"$92.40",
     "desc":"XBI is an equal-weighted biotech ETF providing exposure to S&P Biotechnology Select Industry Index. Higher allocation to small-cap biotech.",
     "desc_zh":"XBI是一只等权重生物科技ETF，提供对标普生物科技精选行业指数的敞口。",
     "top":[("VKTX",1.2),("MRNA",1.1),("REGN",1.0),("VRTX",1.0),("IONS",0.9),("PCVX",0.9),("ALNY",0.8),("BMRN",0.8),("EXAS",0.8),("SRPT",0.7)],
     "sec":[("Biotech",72.4),("Pharma",18.6),("Life Sciences",9.0)],
     "ret":{"1m":"+0.4%","3m":"+1.2%","6m":"+2.0%","1y":"+2.8%","3y":"-8.4%","5y":"+2.6%","10y":"+4.2%"}},
    {"t":"IBIT","n":"iShares Bitcoin Trust ETF","n_zh":"iShares比特币信托ETF","exp":"0.12%","yld":"0.00%","ytd":"+8.6%","aum":"$52B","pe":"N/A","beta":"1.82","hold":1,"cat":"Digital Assets","iss":"BlackRock","inc":"2024-01-11","price":"$54.20",
     "desc":"IBIT is BlackRock's spot Bitcoin ETF, providing direct exposure to Bitcoin price movements. The largest Bitcoin ETF by assets under management.",
     "desc_zh":"IBIT是贝莱德的现货比特币ETF，提供对比特币价格走势的直接敞口。按管理资产规模为最大的比特币ETF。",
     "top":[],"sec":[("Bitcoin",100.0)],
     "ret":{"1m":"+3.8%","3m":"+6.4%","6m":"+7.2%","1y":"+8.6%","3y":"N/A","5y":"N/A","10y":"N/A"}},
    {"t":"RSP","n":"Invesco S&P 500 Equal Weight ETF","n_zh":"景顺标普500等权重ETF","exp":"0.20%","yld":"1.48%","ytd":"+6.8%","aum":"$68B","pe":"18.4","beta":"0.96","hold":503,"cat":"Large Blend","iss":"Invesco","inc":"2003-04-24","price":"$174.20",
     "desc":"RSP holds the same S&P 500 stocks but in equal weights rather than cap-weighted. Reduces concentration risk in mega-cap tech stocks.",
     "desc_zh":"RSP持有相同的标普500股票但采用等权重。降低了超大型科技股的集中风险。",
     "top":[],
     "sec":[("Industrials",14.8),("Financials",14.4),("Healthcare",13.2),("Technology",12.6),("Consumer Disc.",11.8),("Consumer Stap.",7.4),("Real Estate",6.2)],
     "ret":{"1m":"+1.2%","3m":"+3.4%","6m":"+5.2%","1y":"+6.8%","3y":"+7.2%","5y":"+10.4%","10y":"+9.8%"}},
    {"t":"QUAL","n":"iShares MSCI USA Quality Factor ETF","n_zh":"iShares MSCI美国质量因子ETF","exp":"0.15%","yld":"1.18%","ytd":"+11.8%","aum":"$42B","pe":"23.4","beta":"0.94","hold":124,"cat":"Large Blend","iss":"BlackRock","inc":"2013-07-16","price":"$172.80",
     "desc":"QUAL targets U.S. stocks with high return on equity, stable earnings growth, and low financial leverage. Quality factor investing approach.",
     "desc_zh":"QUAL瞄准具有高净资产收益率、稳定盈利增长和低财务杠杆的美国股票。",
     "top":[("AAPL",8.2),("MSFT",7.6),("NVDA",6.4),("META",4.2),("V",3.4),("MA",2.8),("JNJ",2.4),("PG",2.2),("AVGO",2.0),("UNH",1.8)],
     "sec":[("Technology",32.4),("Healthcare",14.8),("Financials",13.2),("Communication",10.6),("Consumer Disc.",9.4),("Industrials",8.6)],
     "ret":{"1m":"+2.0%","3m":"+5.4%","6m":"+8.8%","1y":"+11.8%","3y":"+9.6%","5y":"+13.4%","10y":"+12.2%"}},
    {"t":"SMH","n":"VanEck Semiconductor ETF","n_zh":"VanEck半导体ETF","exp":"0.35%","yld":"0.48%","ytd":"+19.2%","aum":"$22B","pe":"28.4","beta":"1.48","hold":25,"cat":"Technology","iss":"VanEck","inc":"2011-12-20","price":"$284.60",
     "desc":"SMH is a concentrated semiconductor ETF tracking the MVIS US Listed Semiconductor 25 Index. Heavy allocation to top chip makers.",
     "desc_zh":"SMH是一只集中投资的半导体ETF，追踪MVIS美国上市半导体25指数。",
     "top":[("NVDA",20.4),("TSM",12.8),("AVGO",8.6),("AMD",5.4),("QCOM",4.8),("TXN",4.4),("ASML",4.2),("INTC",3.8),("MU",3.4),("LRCX",3.2)],
     "sec":[("Semiconductors",72.4),("Semiconductor Equipment",18.6),("EDA/IP",9.0)],
     "ret":{"1m":"+4.6%","3m":"+10.2%","6m":"+15.4%","1y":"+19.2%","3y":"+15.8%","5y":"+26.4%","10y":"+24.2%"}},
]

# Add more ETFs programmatically
_more_etfs = [
    ("XLI","Industrial Select Sector SPDR","工业精选行业SPDR","0.09%","1.24%","+7.4%","$18B","20.2","1.04",78,"Industrials","State Street","1998-12-16","$128.40","Tracks S&P 500 industrial sector companies.","追踪标普500工业板块。"),
    ("XLP","Consumer Staples Select Sector SPDR","必需消费品精选行业SPDR","0.09%","2.48%","+4.2%","$16B","22.4","0.62",36,"Consumer Staples","State Street","1998-12-16","$78.60","Provides exposure to S&P 500 consumer staples companies.","提供对标普500必需消费品公司的敞口。"),
    ("XLU","Utilities Select Sector SPDR","公用事业精选行业SPDR","0.09%","2.92%","+3.6%","$14B","18.8","0.48",30,"Utilities","State Street","1998-12-16","$72.40","Tracks the utilities sector of the S&P 500.","追踪标普500公用事业板块。"),
    ("XLB","Materials Select Sector SPDR","材料精选行业SPDR","0.09%","1.68%","+2.8%","$6B","16.4","0.98",28,"Materials","State Street","1998-12-16","$88.20","Provides exposure to S&P 500 materials sector.","提供对标普500材料板块的敞口。"),
    ("XLC","Communication Services Select Sector SPDR","通信服务精选行业SPDR","0.09%","0.72%","+14.2%","$18B","20.8","1.08",24,"Communication","State Street","2018-06-18","$86.40","Tracks S&P 500 communication services companies.","追踪标普500通信服务公司。"),
    ("XLRE","Real Estate Select Sector SPDR","房地产精选行业SPDR","0.09%","3.42%","+1.8%","$6B","34.2","0.86",30,"Real Estate","State Street","2015-10-07","$42.80","Provides exposure to S&P 500 REITs and real estate companies.","提供对标普500 REITs和房地产公司的敞口。"),
    ("IWF","iShares Russell 1000 Growth ETF","iShares罗素1000成长ETF","0.19%","0.52%","+14.8%","$88B","32.4","1.14",426,"Large Growth","BlackRock","2000-05-22","$342.60","Tracks Russell 1000 Growth Index of large-cap U.S. growth stocks.","追踪罗素1000成长指数。"),
    ("IWD","iShares Russell 1000 Value ETF","iShares罗素1000价值ETF","0.19%","1.82%","+6.2%","$58B","16.8","0.92",842,"Large Value","BlackRock","2000-05-22","$178.40","Tracks Russell 1000 Value Index of large-cap U.S. value stocks.","追踪罗素1000价值指数。"),
    ("VEA","Vanguard FTSE Developed Markets ETF","先锋富时发达市场ETF","0.05%","3.04%","+6.2%","$112B","14.6","0.84",4042,"Foreign Large Blend","Vanguard","2007-07-20","$52.40","Low-cost exposure to developed market stocks outside the U.S.","低成本投资美国以外的发达市场股票。"),
    ("VWO","Vanguard FTSE Emerging Markets ETF","先锋富时新兴市场ETF","0.08%","2.82%","+3.8%","$82B","12.8","0.92",5824,"Diversified Emerging","Vanguard","2005-03-04","$44.20","Broad exposure to emerging market stocks at a very low cost.","以极低成本广泛投资新兴市场股票。"),
    ("VYM","Vanguard High Dividend Yield ETF","先锋高红利ETF","0.06%","2.82%","+6.4%","$62B","16.4","0.84",442,"Large Value","Vanguard","2006-11-10","$118.40","Focuses on high dividend yield U.S. stocks.","专注于高股息收益率的美国股票。"),
    ("DGRO","iShares Core Dividend Growth ETF","iShares核心股息增长ETF","0.08%","2.18%","+7.8%","$28B","18.2","0.86",416,"Large Blend","BlackRock","2014-06-10","$58.40","Tracks U.S. stocks with sustained dividend growth history.","追踪具有持续股息增长历史的美国股票。"),
    ("SPLG","SPDR Portfolio S&P 500 ETF","SPDR投资组合标普500 ETF","0.02%","1.24%","+12.2%","$38B","22.6","1.0",503,"Large Blend","State Street","2005-11-08","$64.80","Ultra-low cost S&P 500 tracker from SPDR.","SPDR旗下超低费率标普500追踪基金。"),
    ("SPYG","SPDR Portfolio S&P 500 Growth ETF","SPDR投资组合标普500成长ETF","0.04%","0.68%","+14.4%","$24B","28.6","1.08",236,"Large Growth","State Street","2000-09-25","$78.40","Tracks S&P 500 growth companies at very low cost.","以极低费率追踪标普500成长公司。"),
    ("SPYV","SPDR Portfolio S&P 500 Value ETF","SPDR投资组合标普500价值ETF","0.04%","1.92%","+5.8%","$22B","16.2","0.94",436,"Large Value","State Street","2000-09-25","$48.60","Tracks S&P 500 value companies at very low cost.","以极低费率追踪标普500价值公司。"),
    ("VTV","Vanguard Value ETF","先锋价值ETF","0.04%","2.24%","+6.8%","$118B","17.4","0.88",342,"Large Value","Vanguard","2004-01-26","$164.20","Tracks CRSP US Large Cap Value Index with low expense.","以低费率追踪CRSP美国大盘价值指数。"),
    ("VUG","Vanguard Growth ETF","先锋成长ETF","0.04%","0.48%","+15.2%","$118B","32.8","1.12",218,"Large Growth","Vanguard","2004-01-26","$368.40","Tracks CRSP US Large Cap Growth Index.","追踪CRSP美国大盘成长指数。"),
    ("IJR","iShares Core S&P Small-Cap ETF","iShares核心标普小盘ETF","0.06%","1.28%","+3.8%","$82B","22.4","1.18",602,"Small Blend","BlackRock","2000-05-22","$108.40","Tracks S&P SmallCap 600 Index.","追踪标普小盘600指数。"),
    ("IJH","iShares Core S&P Mid-Cap ETF","iShares核心标普中盘ETF","0.05%","1.18%","+5.4%","$82B","18.6","1.08",402,"Mid-Cap Blend","BlackRock","2000-05-22","$288.40","Tracks S&P MidCap 400 Index.","追踪标普中盘400指数。"),
    ("MDY","SPDR S&P Midcap 400 ETF Trust","SPDR标普中盘400 ETF","0.23%","1.22%","+5.2%","$22B","18.4","1.06",402,"Mid-Cap Blend","State Street","1995-05-04","$528.40","Tracks S&P MidCap 400 for mid-cap U.S. stock exposure.","追踪标普中盘400指数。"),
    ("SDY","SPDR S&P Dividend ETF","SPDR标普红利ETF","0.35%","2.42%","+4.8%","$22B","17.8","0.82",132,"Large Value","State Street","2005-11-08","$138.40","Tracks S&P High Yield Dividend Aristocrats Index.","追踪标普高收益红利贵族指数。"),
    ("DVY","iShares Select Dividend ETF","iShares精选红利ETF","0.38%","3.28%","+3.2%","$22B","14.8","0.78",98,"Large Value","BlackRock","2003-11-03","$124.60","Focuses on high-yielding U.S. stocks.","专注于高收益率美国股票。"),
    ("PFF","iShares Preferred & Income Securities ETF","iShares优先股及收入证券ETF","0.46%","5.82%","+2.4%","$14B","N/A","0.24",482,"Preferred Stock","BlackRock","2007-03-26","$32.40","Provides exposure to U.S. preferred stocks.","提供对美国优先股的敞口。"),
    ("VCSH","Vanguard Short-Term Corporate Bond ETF","先锋短期公司债ETF","0.04%","4.62%","+1.4%","$42B","N/A","0.12",2284,"Short-Term Bond","Vanguard","2009-11-19","$78.40","Tracks short-term U.S. corporate bonds.","追踪美国短期公司债。"),
    ("VCIT","Vanguard Intermediate-Term Corporate Bond ETF","先锋中期公司债ETF","0.04%","4.82%","+1.8%","$48B","N/A","0.18",2042,"Corporate Bond","Vanguard","2009-11-19","$82.60","Tracks intermediate-term U.S. corporate bonds.","追踪美国中期公司债。"),
    ("TIP","iShares TIPS Bond ETF","iShares通胀保护债券ETF","0.19%","4.22%","+0.8%","$22B","N/A","0.06",52,"Inflation-Protected","BlackRock","2003-12-04","$108.40","Tracks U.S. Treasury inflation-protected securities.","追踪美国国债通胀保护证券。"),
    ("LQD","iShares iBoxx $ Investment Grade Corporate Bond ETF","iShares投资级公司债ETF","0.14%","4.92%","+1.2%","$34B","N/A","0.16",2684,"Corporate Bond","BlackRock","2002-07-22","$108.60","Tracks U.S. investment-grade corporate bonds.","追踪美国投资级公司债。"),
    ("HYG","iShares iBoxx $ High Yield Corporate Bond ETF","iShares高收益公司债ETF","0.49%","6.42%","+2.2%","$18B","N/A","0.28",1242,"High Yield Bond","BlackRock","2007-04-04","$78.40","Tracks U.S. high-yield corporate bonds.","追踪美国高收益公司债。"),
    ("SLV","iShares Silver Trust","iShares白银信托","0.50%","0.00%","+18.6%","$12B","N/A","0.12",1,"Commodities","BlackRock","2006-04-21","$28.40","Backed by physical silver. Direct silver price exposure.","以实物白银支撑，提供白银价格直接敞口。"),
    ("USO","United States Oil Fund","美国石油基金","0.60%","0.00%","-8.4%","$2.8B","N/A","0.48",1,"Commodities","USCF","2006-04-10","$68.40","Tracks WTI crude oil futures.","追踪WTI原油期货。"),
    ("BNDX","Vanguard Total International Bond ETF","先锋全国际债券ETF","0.07%","3.82%","+1.2%","$48B","N/A","0.06",6842,"World Bond","Vanguard","2013-05-31","$48.60","Broad international bond exposure hedged to USD.","广泛的国际债券敞口，对冲至美元。"),
    ("EMB","iShares J.P. Morgan USD Emerging Markets Bond ETF","iShares新兴市场债券ETF","0.39%","5.82%","+2.8%","$14B","N/A","0.32",584,"Emerging Markets Bond","BlackRock","2007-12-17","$88.40","Tracks USD-denominated emerging market government bonds.","追踪以美元计价的新兴市场政府债券。"),
    ("ETHE","iShares Ethereum Trust ETF","iShares以太坊信托ETF","0.12%","0.00%","+4.2%","$8.4B","N/A","1.96",1,"Digital Assets","BlackRock","2024-07-23","$22.40","Spot Ethereum ETF from BlackRock.","贝莱德旗下现货以太坊ETF。"),
    ("ARKW","ARK Next Generation Internet ETF","ARK下一代互联网ETF","0.88%","0.00%","+1.8%","$1.4B","N/A","1.48",38,"Technology","ARK Invest","2014-09-30","$78.40","Actively managed ETF focused on next-gen internet companies.","专注于下一代互联网公司的主动管理ETF。"),
    ("ARKG","ARK Genomic Revolution ETF","ARK基因组革命ETF","0.75%","0.00%","-4.2%","$1.8B","N/A","1.24",32,"Health","ARK Invest","2014-10-31","$32.40","Focused on genomics, CRISPR, and biotech innovation.","专注于基因组学、CRISPR和生物科技创新。"),
    ("IBB","iShares Biotechnology ETF","iShares生物科技ETF","0.44%","0.22%","+3.4%","$8.2B","24.6","1.02",282,"Health","BlackRock","2001-02-05","$142.60","Tracks the ICE Biotechnology Index.","追踪ICE生物科技指数。"),
    ("KWEB","KraneShares CSI China Internet ETF","KraneShares中国互联网ETF","0.68%","0.42%","+8.4%","$6.8B","22.4","0.82",42,"China","KraneShares","2013-07-31","$32.40","Tracks Chinese internet and tech companies.","追踪中国互联网和科技公司。"),
    ("FXI","iShares China Large-Cap ETF","iShares中国大盘ETF","0.74%","2.18%","+6.2%","$6.4B","10.8","0.78",50,"China","BlackRock","2004-10-05","$28.60","Tracks the 50 largest Chinese stocks.","追踪50只最大的中国股票。"),
    ("INDA","iShares MSCI India ETF","iShares MSCI印度ETF","0.64%","0.42%","+2.4%","$8.2B","24.8","0.82",142,"India","BlackRock","2012-02-02","$52.40","Tracks large and mid-cap Indian stocks.","追踪印度大中盘股。"),
    ("EWJ","iShares MSCI Japan ETF","iShares MSCI日本ETF","0.50%","1.82%","+4.8%","$14B","14.2","0.72",238,"Japan","BlackRock","1996-03-12","$68.40","Tracks large and mid-cap Japanese stocks.","追踪日本大中盘股。"),
    ("EWZ","iShares MSCI Brazil ETF","iShares MSCI巴西ETF","0.58%","8.42%","-2.4%","$4.8B","8.2","1.12",52,"Brazil","BlackRock","2000-07-10","$28.40","Tracks large and mid-cap Brazilian stocks.","追踪巴西大中盘股。"),
    ("EWG","iShares MSCI Germany ETF","iShares MSCI德国ETF","0.50%","2.62%","+8.4%","$2.8B","12.8","0.92",62,"Germany","BlackRock","1996-03-12","$32.60","Tracks large and mid-cap German stocks.","追踪德国大中盘股。"),
    ("EWU","iShares MSCI United Kingdom ETF","iShares MSCI英国ETF","0.50%","3.82%","+5.2%","$2.4B","11.4","0.82",82,"UK","BlackRock","1996-03-12","$34.80","Tracks large and mid-cap UK stocks.","追踪英国大中盘股。"),
    ("NOBL","ProShares S&P 500 Dividend Aristocrats","ProShares标普500红利贵族","0.35%","2.04%","+5.6%","$12B","20.4","0.84",68,"Large Value","ProShares","2013-10-09","$98.40","Tracks S&P 500 companies with 25+ years of dividend increases.","追踪连续25年以上增加股息的标普500公司。"),
    ("MTUM","iShares MSCI USA Momentum Factor ETF","iShares MSCI美国动量因子ETF","0.15%","0.82%","+16.4%","$14B","26.8","1.12",124,"Large Growth","BlackRock","2013-04-16","$202.40","Targets U.S. stocks exhibiting strong price momentum.","瞄准展现强劲价格动量的美国股票。"),
    ("USMV","iShares MSCI USA Min Vol Factor ETF","iShares MSCI美国最低波动率ETF","0.15%","1.62%","+6.2%","$28B","20.4","0.72",176,"Large Blend","BlackRock","2011-10-18","$82.40","Targets lower volatility U.S. stocks.","瞄准较低波动率的美国股票。"),
    ("SPTM","SPDR Portfolio S&P 1500 Composite Stock Market ETF","SPDR投资组合标普1500复合ETF","0.03%","1.22%","+10.8%","$8B","22.2","1.0",1502,"Large Blend","State Street","2000-10-04","$68.40","Ultra-low cost total U.S. market tracker.","超低费率美国全市场追踪基金。"),
    ("ARKF","ARK Fintech Innovation ETF","ARK金融科技创新ETF","0.75%","0.00%","+2.8%","$0.8B","N/A","1.36",36,"Financials","ARK Invest","2019-02-04","$24.60","Focused on fintech, blockchain, and digital payment innovation.","专注于金融科技、区块链和数字支付创新。"),
    ("MCHI","iShares MSCI China ETF","iShares MSCI中国ETF","0.58%","1.82%","+7.2%","$5.8B","12.4","0.82",628,"China","BlackRock","2011-03-29","$48.20","Broad exposure to Chinese large and mid-cap stocks.","广泛投资中国大中盘股。"),
]

for t,n,nz,exp,yld,ytd,aum,pe,beta,hold,cat,iss,inc,price,desc,desc_zh in _more_etfs:
    ETFS.append({"t":t,"n":n,"n_zh":nz,"exp":exp,"yld":yld,"ytd":ytd,"aum":aum,"pe":pe,"beta":beta,"hold":hold,"cat":cat,"iss":iss,"inc":inc,"price":price,
     "desc":desc,"desc_zh":desc_zh,
     "top":[],"sec":[("Primary",60.0),("Secondary",25.0),("Other",15.0)],
     "ret":{"1m":"+1.0%","3m":"+2.5%","6m":"+4.0%","1y":ytd,"3y":"+6.0%","5y":"+8.0%","10y":"+7.0%"}})

print(f"ETF data: {len(ETFS)} ETFs")

# ============================================================
# STOCKS DATA
# ============================================================
STOCKS = [
    {"t":"AAPL","n":"Apple Inc.","n_zh":"苹果公司","p":"$228.52","ch":"+1.34%","sec":"Technology","ind":"Consumer Electronics","emp":"164K","founded":"1976","hq":"Cupertino, CA","ceo":"Tim Cook","mcap":"$3.48T","pe":"33.2","ps":"8.9","pb":"52.4","rev":"$391B","rg":"+6.1%","eps":"$6.88","dy":"1.0%","beta":"1.21",
     "desc":"Apple designs, manufactures, and markets smartphones, personal computers, tablets, wearables, and accessories worldwide. The iPhone, Mac, iPad, Apple Watch, and a fast-growing services business.",
     "desc_zh":"苹果公司设计、制造和销售智能手机、个人电脑、平板电脑、可穿戴设备。iPhone、Mac、iPad、Apple Watch以及快速增长的服务业务。",
     "qr":[("Q1'26","$124.3B",120),("Q4'25","$94.9B",92),("Q3'25","$85.8B",83),("Q2'25","$90.8B",88)]},
    {"t":"NVDA","n":"NVIDIA Corporation","n_zh":"英伟达","p":"$878.40","ch":"+2.86%","sec":"Technology","ind":"Semiconductors","emp":"32K","founded":"1993","hq":"Santa Clara, CA","ceo":"Jensen Huang","mcap":"$2.16T","pe":"62.4","ps":"36.2","pb":"48.6","rev":"$60.9B","rg":"+122%","eps":"$14.08","dy":"0.02%","beta":"1.68",
     "desc":"NVIDIA designs GPUs and accelerated computing platforms that power AI, gaming, data centers, and autonomous vehicles. The undisputed leader in AI training hardware.",
     "desc_zh":"英伟达设计GPU和加速计算平台，为AI、游戏、数据中心和自动驾驶提供算力。AI训练硬件的无可争议的领导者。",
     "qr":[("Q4'26","$22.1B",120),("Q3'26","$18.1B",98),("Q2'26","$13.5B",73),("Q1'26","$7.2B",39)]},
    {"t":"MSFT","n":"Microsoft Corporation","n_zh":"微软","p":"$428.60","ch":"+0.82%","sec":"Technology","ind":"Software","emp":"221K","founded":"1975","hq":"Redmond, WA","ceo":"Satya Nadella","mcap":"$3.18T","pe":"36.8","ps":"13.6","pb":"12.4","rev":"$236B","rg":"+16%","eps":"$11.64","dy":"0.72%","beta":"0.92",
     "desc":"Microsoft develops software, cloud computing (Azure), and AI solutions. Azure, Office 365, LinkedIn, and Xbox drive diversified revenue streams.",
     "desc_zh":"微软开发软件、云计算(Azure)和AI解决方案。Azure、Office 365、LinkedIn和Xbox推动多元化收入。",
     "qr":[("Q2'26","$69.6B",120),("Q1'26","$65.6B",113),("Q4'25","$56.5B",97),("Q3'25","$52.9B",91)]},
    {"t":"GOOGL","n":"Alphabet Inc.","n_zh":"谷歌母公司Alphabet","p":"$178.40","ch":"+1.12%","sec":"Communication","ind":"Internet Services","emp":"182K","founded":"1998","hq":"Mountain View, CA","ceo":"Sundar Pichai","mcap":"$2.18T","pe":"24.6","ps":"7.2","pb":"6.8","rev":"$340B","rg":"+14%","eps":"$7.26","dy":"0.48%","beta":"1.06",
     "desc":"Alphabet operates Google Search, YouTube, Android, Google Cloud, and Waymo. Dominant in digital advertising with growing cloud and AI revenue.",
     "desc_zh":"Alphabet运营谷歌搜索、YouTube、Android、谷歌云和Waymo。数字广告领域占据主导地位，云和AI收入持续增长。",
     "qr":[("Q4'25","$96.5B",120),("Q3'25","$88.3B",110),("Q2'25","$84.7B",105),("Q1'25","$80.5B",100)]},
    {"t":"AMZN","n":"Amazon.com Inc.","n_zh":"亚马逊","p":"$198.60","ch":"+1.56%","sec":"Consumer Disc.","ind":"E-Commerce","emp":"1540K","founded":"1994","hq":"Seattle, WA","ceo":"Andy Jassy","mcap":"$2.06T","pe":"58.4","ps":"3.4","pb":"8.2","rev":"$604B","rg":"+12%","eps":"$3.40","dy":"0.00%","beta":"1.18",
     "desc":"Amazon operates the world's largest e-commerce platform, AWS cloud computing, Prime Video, and advertising business. AWS is the leading cloud provider globally.",
     "desc_zh":"亚马逊运营全球最大的电子商务平台、AWS云计算、Prime Video和广告业务。AWS是全球领先的云服务提供商。",
     "qr":[("Q4'25","$170.0B",120),("Q3'25","$158.9B",112),("Q2'25","$148.0B",104),("Q1'25","$143.3B",101)]},
    {"t":"META","n":"Meta Platforms Inc.","n_zh":"Meta平台(脸书)","p":"$568.40","ch":"+2.14%","sec":"Communication","ind":"Social Media","emp":"72K","founded":"2004","hq":"Menlo Park, CA","ceo":"Mark Zuckerberg","mcap":"$1.44T","pe":"28.4","ps":"9.6","pb":"8.4","rev":"$150B","rg":"+22%","eps":"$20.00","dy":"0.36%","beta":"1.24",
     "desc":"Meta operates Facebook, Instagram, WhatsApp, and Messenger, serving over 3.9 billion monthly users. Heavily investing in AI and metaverse technology.",
     "desc_zh":"Meta运营Facebook、Instagram、WhatsApp和Messenger，月活用户超39亿。大力投资AI和元宇宙技术。",
     "qr":[("Q4'25","$42.0B",120),("Q3'25","$40.6B",116),("Q2'25","$39.1B",112),("Q1'25","$36.5B",104)]},
    {"t":"TSLA","n":"Tesla Inc.","n_zh":"特斯拉","p":"$248.40","ch":"-1.82%","sec":"Consumer Disc.","ind":"Auto Manufacturers","emp":"128K","founded":"2003","hq":"Austin, TX","ceo":"Elon Musk","mcap":"$782B","pe":"68.4","ps":"8.2","pb":"14.6","rev":"$96.8B","rg":"+8%","eps":"$3.63","dy":"0.00%","beta":"2.04",
     "desc":"Tesla designs, manufactures, and sells electric vehicles, energy storage, and solar products. Leader in EV market with growing energy and AI robotaxi business.",
     "desc_zh":"特斯拉设计、制造和销售电动汽车、储能和太阳能产品。电动汽车市场领导者，能源和AI自动驾驶出租车业务持续增长。",
     "qr":[("Q4'25","$25.7B",120),("Q3'25","$25.2B",118),("Q2'25","$24.9B",116),("Q1'25","$21.3B",100)]},
    {"t":"JPM","n":"JPMorgan Chase & Co.","n_zh":"摩根大通","p":"$228.40","ch":"+0.64%","sec":"Financials","ind":"Banks","emp":"309K","founded":"1799","hq":"New York, NY","ceo":"Jamie Dimon","mcap":"$658B","pe":"12.8","ps":"3.8","pb":"2.2","rev":"$172B","rg":"+10%","eps":"$17.84","dy":"2.12%","beta":"1.08",
     "desc":"JPMorgan Chase is the largest U.S. bank by assets. Diversified across investment banking, consumer banking, asset management, and commercial banking.",
     "desc_zh":"摩根大通是按资产计美国最大的银行。业务横跨投资银行、消费银行、资产管理和商业银行。",
     "qr":[("Q4'25","$44.2B",120),("Q3'25","$42.8B",116),("Q2'25","$41.3B",112),("Q1'25","$40.1B",109)]},
]

# More stocks
_more_stocks = [
    ("BRK.B","Berkshire Hathaway","伯克希尔·哈撒韦","$448.60","+0.42%","Financials","Conglomerates","396K","1839","Omaha, NE","Warren Buffett","$982B","22.4","2.8","1.6","$364B","+8%","$20.02","0.00%","0.62"),
    ("V","Visa Inc.","Visa","$308.40","+0.86%","Financials","Payment Services","30K","1958","San Francisco, CA","Ryan McInerney","$612B","32.4","18.6","14.8","$34.8B","+10%","$9.52","0.74%","0.96"),
    ("UNH","UnitedHealth Group","联合健康集团","$548.60","-0.42%","Healthcare","Health Insurance","400K","1977","Minnetonka, MN","Andrew Witty","$502B","22.8","1.4","6.8","$372B","+12%","$24.04","1.42%","0.72"),
    ("JNJ","Johnson & Johnson","强生","$158.40","+0.28%","Healthcare","Pharma","132K","1886","New Brunswick, NJ","Joaquin Duato","$382B","16.4","4.6","6.2","$85.2B","+4%","$9.66","2.82%","0.52"),
    ("WMT","Walmart Inc.","沃尔玛","$82.40","+0.62%","Consumer Stap.","Retail","2100K","1962","Bentonville, AR","Doug McMillon","$662B","36.8","1.0","8.2","$648B","+6%","$2.24","1.08%","0.52"),
    ("XOM","Exxon Mobil","埃克森美孚","$108.60","-0.84%","Energy","Oil & Gas","62K","1870","Spring, TX","Darren Woods","$448B","12.4","1.2","2.0","$344B","-4%","$8.76","3.42%","0.82"),
    ("MA","Mastercard","万事达卡","$528.40","+0.92%","Financials","Payment Services","33K","1966","Purchase, NY","Michael Miebach","$482B","36.8","22.4","68.2","$27.4B","+12%","$14.36","0.52%","1.02"),
    ("PG","Procter & Gamble","宝洁","$168.40","+0.18%","Consumer Stap.","Consumer Products","107K","1837","Cincinnati, OH","Jon Moeller","$398B","26.4","4.8","8.2","$84.0B","+2%","$6.38","2.34%","0.42"),
    ("HD","Home Depot","家得宝","$382.40","+0.46%","Consumer Disc.","Home Improvement","475K","1978","Atlanta, GA","Ted Decker","$382B","24.8","2.4","162.4","$157B","+4%","$15.42","2.28%","1.02"),
    ("CVX","Chevron","雪佛龙","$152.40","-0.62%","Energy","Oil & Gas","43K","1879","San Ramon, CA","Mike Wirth","$282B","14.2","1.4","2.0","$196B","-6%","$10.72","4.08%","0.92"),
    ("MRK","Merck & Co.","默克","$128.40","+0.34%","Healthcare","Pharma","68K","1891","Rahway, NJ","Robert Davis","$324B","24.6","5.4","7.2","$60.1B","+8%","$5.22","2.42%","0.42"),
    ("ABBV","AbbVie","艾伯维","$178.40","+0.52%","Healthcare","Pharma","50K","2013","North Chicago, IL","Robert Michael","$314B","22.8","5.6","32.4","$56.3B","+6%","$7.82","3.62%","0.62"),
    ("KO","Coca-Cola","可口可乐","$62.40","+0.16%","Consumer Stap.","Beverages","79K","1886","Atlanta, GA","James Quincey","$268B","24.2","6.0","10.4","$45.8B","+4%","$2.58","2.86%","0.58"),
    ("PEP","PepsiCo","百事","$148.60","-0.22%","Consumer Stap.","Beverages","315K","1898","Purchase, NY","Ramon Laguarta","$202B","22.8","2.4","12.8","$91.5B","+2%","$6.52","3.12%","0.58"),
    ("COST","Costco","好市多","$948.40","+1.04%","Consumer Stap.","Retail","316K","1983","Issaquah, WA","Ron Vachris","$420B","52.4","1.8","16.8","$254B","+8%","$18.08","0.52%","0.82"),
    ("AVGO","Broadcom","博通","$192.40","+2.42%","Technology","Semiconductors","20K","1961","San Jose, CA","Hock Tan","$892B","68.4","16.8","12.4","$52.4B","+44%","$2.81","1.22%","1.28"),
    ("LLY","Eli Lilly","礼来","$862.40","+1.86%","Healthcare","Pharma","43K","1876","Indianapolis, IN","David Ricks","$818B","82.4","22.4","52.6","$41.3B","+32%","$10.46","0.62%","0.42"),
    ("TMO","Thermo Fisher Scientific","赛默飞世尔","$548.60","+0.42%","Healthcare","Life Sciences","125K","1956","Waltham, MA","Marc Casper","$208B","32.4","4.8","4.2","$42.9B","+2%","$16.92","0.22%","0.82"),
    ("MCD","McDonald's","麦当劳","$298.40","+0.28%","Consumer Disc.","Restaurants","150K","1940","Chicago, IL","Chris Kempczinski","$212B","24.6","8.4","N/A","$25.5B","+4%","$12.14","2.22%","0.72"),
    ("CSCO","Cisco Systems","思科","$58.40","+0.42%","Technology","Networking","84K","1984","San Jose, CA","Chuck Robbins","$238B","18.4","4.4","5.2","$54.2B","+6%","$3.18","2.68%","0.92"),
    ("CRM","Salesforce","Salesforce","$298.40","+1.24%","Technology","Software","73K","1999","San Francisco, CA","Marc Benioff","$288B","42.6","8.4","4.8","$34.9B","+10%","$7.01","0.52%","1.18"),
    ("ACN","Accenture","埃森哲","$328.40","+0.36%","Technology","IT Services","738K","1989","Dublin, Ireland","Julie Sweet","$208B","28.4","3.2","8.2","$64.9B","+4%","$11.56","1.52%","1.12"),
    ("ABT","Abbott Laboratories","雅培","$118.40","+0.28%","Healthcare","Medical Devices","114K","1888","Abbott Park, IL","Robert Ford","$202B","28.6","4.8","5.4","$40.1B","+6%","$4.14","1.82%","0.72"),
    ("NFLX","Netflix","奈飞","$948.60","+2.14%","Communication","Streaming","13K","1997","Los Gatos, CA","Ted Sarandos","$408B","42.4","10.8","14.2","$38.4B","+16%","$22.36","0.00%","1.42"),
    ("AMD","Advanced Micro Devices","超威半导体","$168.40","+3.14%","Technology","Semiconductors","26K","1969","Santa Clara, CA","Lisa Su","$268B","48.6","10.4","4.8","$25.8B","+18%","$3.46","0.00%","1.62"),
    ("INTC","Intel Corporation","英特尔","$22.40","-1.82%","Technology","Semiconductors","110K","1968","Santa Clara, CA","Pat Gelsinger","$94B","N/A","1.7","1.2","$54.2B","-8%","$-0.42","1.42%","1.12"),
    ("QCOM","Qualcomm","高通","$178.40","+1.42%","Technology","Semiconductors","51K","1985","San Diego, CA","Cristiano Amon","$198B","18.6","5.2","8.4","$38.6B","+8%","$9.58","1.82%","1.32"),
    ("TXN","Texas Instruments","德州仪器","$188.40","+0.62%","Technology","Semiconductors","34K","1951","Dallas, TX","Haviv Ilan","$174B","32.4","10.4","12.6","$16.8B","-4%","$5.81","2.62%","1.08"),
    ("ORCL","Oracle Corporation","甲骨文","$178.40","+1.86%","Technology","Software","164K","1977","Austin, TX","Safra Catz","$492B","38.4","9.4","48.2","$52.8B","+12%","$4.64","1.08%","1.02"),
    ("IBM","IBM","IBM","$228.40","+0.42%","Technology","IT Services","288K","1911","Armonk, NY","Arvind Krishna","$212B","22.8","3.4","8.2","$62.4B","+4%","$10.02","3.12%","0.82"),
    ("ADBE","Adobe","Adobe","$448.40","+1.24%","Technology","Software","30K","1982","San Jose, CA","Shantanu Narayen","$198B","42.6","10.2","18.4","$19.4B","+10%","$10.52","0.00%","1.28"),
    ("PYPL","PayPal","PayPal","$78.40","+1.62%","Financials","Digital Payments","26K","1998","San Jose, CA","Alex Chriss","$82B","18.4","2.6","4.2","$31.8B","+8%","$4.26","0.00%","1.42"),
    ("UBER","Uber Technologies","优步","$78.60","+1.86%","Technology","Ride-Sharing","32K","2009","San Francisco, CA","Dara Khosrowshahi","$162B","68.4","4.2","14.6","$40.1B","+16%","$1.15","0.00%","1.52"),
    ("COIN","Coinbase Global","Coinbase","$248.40","+4.28%","Financials","Crypto Exchange","3500","2012","San Francisco, CA","Brian Armstrong","$62B","32.4","8.2","6.4","$7.6B","+84%","$7.66","0.00%","2.82"),
    ("PLTR","Palantir Technologies","Palantir","$28.40","+3.42%","Technology","Software","3800","2003","Denver, CO","Alex Karp","$62B","168.4","24.2","18.4","$2.6B","+24%","$0.17","0.00%","2.12"),
    ("SNOW","Snowflake","Snowflake","$178.40","+2.28%","Technology","Cloud Computing","5900","2012","Bozeman, MT","Sridhar Ramaswamy","$58B","N/A","18.4","8.2","$3.2B","+28%","$-0.42","0.00%","1.82"),
    ("NET","Cloudflare","Cloudflare","$108.40","+2.86%","Technology","Cloud Networking","3800","2009","San Francisco, CA","Matthew Prince","$36B","N/A","22.4","32.6","$1.6B","+30%","$-0.02","0.00%","1.72"),
    ("CRWD","CrowdStrike","CrowdStrike","$368.40","+1.86%","Technology","Cybersecurity","8800","2011","Austin, TX","George Kurtz","$88B","68.4","22.4","28.6","$3.9B","+32%","$5.39","0.00%","1.42"),
    ("PANW","Palo Alto Networks","Palo Alto Networks","$188.40","+1.42%","Technology","Cybersecurity","15K","2005","Santa Clara, CA","Nikesh Arora","$62B","52.4","8.8","22.4","$7.1B","+16%","$3.61","0.00%","1.28"),
    ("NOW","ServiceNow","ServiceNow","$898.40","+1.62%","Technology","Software","22K","2004","Santa Clara, CA","Bill McDermott","$182B","72.4","18.8","28.4","$10.0B","+22%","$12.42","0.00%","1.12"),
    ("GM","General Motors","通用汽车","$48.60","+0.82%","Consumer Disc.","Auto Manufacturers","163K","1908","Detroit, MI","Mary Barra","$54B","6.2","0.3","1.2","$172B","+4%","$7.84","0.82%","1.24"),
    ("F","Ford Motor","福特汽车","$11.20","-0.42%","Consumer Disc.","Auto Manufacturers","177K","1903","Dearborn, MI","Jim Farley","$44B","8.4","0.3","1.4","$176B","+2%","$1.33","4.82%","1.32"),
    ("BA","Boeing","波音","$188.40","-0.62%","Industrials","Aerospace","171K","1916","Arlington, VA","Kelly Ortberg","$112B","N/A","1.4","N/A","$78.1B","+12%","$-4.42","0.00%","1.42"),
    ("CAT","Caterpillar","卡特彼勒","$378.40","+0.42%","Industrials","Machinery","114K","1925","Irving, TX","Jim Umpleby","$182B","18.4","2.8","14.2","$65.7B","+2%","$20.56","1.52%","1.08"),
    ("GE","GE Aerospace","通用电气航空","$198.40","+0.86%","Industrials","Aerospace","52K","1892","Cincinnati, OH","Larry Culp","$214B","38.4","5.6","12.8","$38.2B","+18%","$5.16","0.58%","1.12"),
    ("RTX","RTX Corporation","RTX(雷神技术)","$128.40","+0.28%","Industrials","Defense","185K","1922","Arlington, VA","Christopher Calio","$168B","32.4","2.4","3.2","$71.6B","+8%","$3.96","2.02%","0.68"),
    ("LMT","Lockheed Martin","洛克希德·马丁","$468.40","+0.42%","Industrials","Defense","116K","1926","Bethesda, MD","Jim Taiclet","$112B","18.4","1.6","14.2","$71.0B","+6%","$25.46","2.52%","0.48"),
    ("HON","Honeywell","霍尼韦尔","$208.40","+0.34%","Industrials","Conglomerates","97K","1906","Charlotte, NC","Vimal Kapur","$138B","22.4","3.6","7.2","$36.7B","+4%","$9.30","1.98%","0.92"),
    ("NEE","NextEra Energy","NextEra能源","$78.40","+0.52%","Utilities","Utilities","15K","1925","Juno Beach, FL","John Ketchum","$158B","28.4","7.8","3.4","$24.8B","+10%","$2.76","2.52%","0.52"),
    ("PLD","Prologis","Prologis","$118.40","+0.28%","Real Estate","Industrial REITs","2300","1983","San Francisco, CA","Hamid Moghadam","$108B","42.4","14.2","2.2","$8.1B","+8%","$2.79","3.22%","0.82"),
    ("AMT","American Tower","美国电塔","$208.40","+0.42%","Real Estate","Cell Tower REITs","6100","1995","Boston, MA","Steven Vondran","$96B","38.4","8.4","12.8","$11.1B","+4%","$5.42","2.92%","0.72"),
    ("BX","Blackstone","黑石集团","$168.40","+1.42%","Financials","Asset Management","4700","1985","New York, NY","Steve Schwarzman","$202B","42.4","28.6","18.4","$7.2B","+18%","$3.98","2.28%","1.42"),
    ("GOLD","Barrick Gold","巴里克黄金","$22.40","+2.86%","Materials","Gold Mining","21K","1983","Toronto, Canada","Mark Bristow","$38B","16.4","4.2","1.8","$9.1B","+12%","$1.37","2.04%","0.42"),
    ("NEM","Newmont Corp","纽蒙特矿业","$52.40","+2.42%","Materials","Gold Mining","31K","1916","Denver, CO","Tom Palmer","$62B","18.2","5.4","1.6","$11.5B","+14%","$2.88","1.82%","0.48"),
    ("FSLR","First Solar","第一太阳能","$188.40","+1.86%","Technology","Solar Energy","7200","1999","Tempe, AZ","Mark Widmar","$20B","14.8","4.8","2.4","$4.2B","+28%","$12.73","0.00%","1.42"),
]

for t,n,nz,p,ch,sec,ind,emp,founded,hq,ceo,mcap,pe,ps,pb,rev,rg,eps,dy,beta in _more_stocks:
    STOCKS.append({"t":t,"n":n,"n_zh":nz,"p":p,"ch":ch,"sec":sec,"ind":ind,"emp":emp,"founded":founded,"hq":hq,"ceo":ceo,"mcap":mcap,"pe":pe,"ps":ps,"pb":pb,"rev":rev,"rg":rg,"eps":eps,"dy":dy,"beta":beta,
     "desc":f"{n} is a leading company in {ind}. Headquartered in {hq}.",
     "desc_zh":f"{nz}是{ind}领域的领先企业，总部位于{hq}。",
     "qr":[("Q4'25","$24.2B",120),("Q3'25","$22.8B",113),("Q2'25","$21.4B",106),("Q1'25","$20.8B",103)]})

print(f"Stock data: {len(STOCKS)} stocks")

# ============================================================
# CRYPTO DATA
# ============================================================
CRYPTOS = [
    {"s":"BTC","n":"Bitcoin","n_zh":"比特币","p":"$97,240","mc":"$1.93T","vol":"$42.8B","ch24":"+2.4%","ch7":"+5.8%","supply":"19.8M","max":"21M","rank":1,"dom":"61.2%","ath":"$108,268","athd":"2025-01-20",
     "desc":"Bitcoin is the first and most valuable cryptocurrency. Created in 2009, it operates on a decentralized proof-of-work blockchain with a hard cap of 21 million coins.",
     "desc_zh":"比特币是第一个也是最有价值的加密货币。创建于2009年，运行在去中心化的工作量证明区块链上，上限为2100万枚。"},
    {"s":"ETH","n":"Ethereum","n_zh":"以太坊","p":"$3,842","mc":"$462B","vol":"$18.4B","ch24":"+1.8%","ch7":"+4.2%","supply":"120.2M","max":"N/A","rank":2,"dom":"17.8%","ath":"$4,878","athd":"2021-11-10",
     "desc":"Ethereum is a decentralized platform for smart contracts and dApps. The shift to proof-of-stake reduced energy usage by 99.95%. Powers DeFi and NFT ecosystems.",
     "desc_zh":"以太坊是去中心化的智能合约和DApp平台。转向权益证明后能耗降低了99.95%。支撑DeFi和NFT生态系统。"},
    {"s":"SOL","n":"Solana","n_zh":"Solana","p":"$182.40","mc":"$82.4B","vol":"$4.2B","ch24":"+3.2%","ch7":"+8.4%","supply":"448M","max":"N/A","rank":5,"dom":"3.2%","ath":"$260","athd":"2024-11-23",
     "desc":"Solana is a high-performance blockchain with fast transaction speeds and low fees. Popular for DeFi, NFTs, and meme coins.",
     "desc_zh":"Solana是一个高性能区块链，具有快速的交易速度和低费用。在DeFi、NFT和迷因币中广受欢迎。"},
    {"s":"BNB","n":"BNB","n_zh":"币安币","p":"$628","mc":"$91.2B","vol":"$2.1B","ch24":"+0.8%","ch7":"+2.4%","supply":"145M","max":"200M","rank":4,"dom":"3.6%","ath":"$793","athd":"2024-12-04",
     "desc":"BNB is the native token of BNB Chain (formerly Binance Smart Chain). Used for trading fee discounts and DeFi applications on the BNB ecosystem.",
     "desc_zh":"BNB是BNB Chain的原生代币。用于BNB生态系统的交易费折扣和DeFi应用。"},
    {"s":"XRP","n":"XRP","n_zh":"瑞波币","p":"$2.42","mc":"$138B","vol":"$3.8B","ch24":"+1.4%","ch7":"+6.2%","supply":"57.2B","max":"100B","rank":3,"dom":"5.4%","ath":"$3.84","athd":"2018-01-07",
     "desc":"XRP is the digital asset native to the XRP Ledger. Designed for fast, low-cost cross-border payments. Used by financial institutions worldwide.",
     "desc_zh":"XRP是XRP Ledger的原生数字资产。专为快速、低成本的跨境支付设计，被全球金融机构采用。"},
    {"s":"ADA","n":"Cardano","n_zh":"卡尔达诺","p":"$0.72","mc":"$25.4B","vol":"$0.8B","ch24":"-0.4%","ch7":"+2.8%","supply":"35.2B","max":"45B","rank":10,"dom":"1.0%","ath":"$3.09","athd":"2021-09-02",
     "desc":"Cardano is a proof-of-stake blockchain platform with a research-driven approach. Founded by Ethereum co-founder Charles Hoskinson.",
     "desc_zh":"卡尔达诺是一个以研究驱动的权益证明区块链平台。由以太坊联合创始人Charles Hoskinson创立。"},
]

_more_cryptos = [
    ("DOGE","Dogecoin","狗狗币","$0.182","$26.4B","$1.8B","+1.2%","+4.6%","144B","N/A",8,"1.0%","$0.74","2021-05-08","Originally a meme coin, Dogecoin has gained mainstream adoption. Supported by Elon Musk.","最初是迷因币，狗狗币已获得主流采用。受到Elon Musk的支持。"),
    ("AVAX","Avalanche","Avalanche","$38.40","$15.2B","$0.6B","+2.4%","+5.2%","396M","720M",12,"0.6%","$146","2021-11-21","High-speed blockchain platform for DeFi and enterprise applications with subnet architecture.","高速区块链平台，支持DeFi和企业应用。"),
    ("DOT","Polkadot","波卡","$7.42","$10.4B","$0.4B","+1.8%","+3.4%","1.4B","N/A",14,"0.4%","$55","2021-11-04","Multi-chain protocol enabling cross-blockchain transfers of data and assets.","多链协议，实现跨区块链的数据和资产传输。"),
    ("LINK","Chainlink","Chainlink","$18.40","$11.2B","$0.8B","+2.2%","+6.8%","608M","1B",11,"0.4%","$53","2021-05-10","Decentralized oracle network connecting smart contracts with real-world data.","去中心化预言机网络，将智能合约与现实世界数据连接。"),
    ("UNI","Uniswap","Uniswap","$8.42","$5.1B","$0.3B","+1.4%","+3.2%","600M","1B",22,"0.2%","$45","2021-05-03","Leading decentralized exchange protocol on Ethereum. Pioneered AMM model.","以太坊上领先的去中心化交易所协议。"),
    ("LTC","Litecoin","莱特币","$98.40","$7.4B","$0.4B","+0.8%","+2.2%","75M","84M",18,"0.3%","$413","2021-05-10","Created in 2011 as 'silver to Bitcoin's gold'. Faster block times and lower fees.","创建于2011年，被称为'比特币的白银'。"),
    ("ATOM","Cosmos","Cosmos","$8.82","$3.4B","$0.2B","+1.6%","+4.2%","389M","N/A",28,"0.1%","$44","2022-01-17","Internet of blockchains enabling interoperability between different chains.","区块链互联网，实现不同链之间的互操作性。"),
    ("NEAR","NEAR Protocol","NEAR Protocol","$5.42","$6.2B","$0.3B","+2.8%","+5.4%","1.1B","N/A",16,"0.2%","$21","2022-01-16","Layer-1 blockchain with sharding technology. Developer-friendly smart contract platform.","采用分片技术的Layer-1区块链。"),
    ("ALGO","Algorand","Algorand","$0.28","$2.2B","$0.08B","+0.6%","+1.8%","8.0B","10B",42,"0.1%","$3.28","2019-06-21","Pure proof-of-stake blockchain for financial applications.","纯权益证明区块链，面向金融应用。"),
    ("ICP","Internet Computer","互联网计算机","$12.40","$5.8B","$0.1B","+1.2%","+3.8%","468M","N/A",20,"0.2%","$75","2021-05-10","Decentralized cloud computing platform by DFINITY Foundation.","DFINITY基金会的去中心化云计算平台。"),
    ("HBAR","Hedera","Hedera","$0.12","$4.6B","$0.1B","+0.8%","+2.4%","38B","50B",24,"0.2%","$0.57","2021-09-15","Enterprise-grade public network using hashgraph consensus.","使用哈希图共识的企业级公共网络。"),
    ("ARB","Arbitrum","Arbitrum","$1.08","$3.8B","$0.4B","+2.4%","+5.8%","3.5B","N/A",26,"0.1%","$2.40","2024-01-12","Leading Ethereum Layer-2 scaling solution using optimistic rollups.","领先的以太坊Layer-2扩展方案，使用乐观Rollup。"),
    ("OP","Optimism","Optimism","$2.28","$2.8B","$0.2B","+1.8%","+4.2%","1.2B","N/A",32,"0.1%","$4.84","2024-03-06","Ethereum Layer-2 scaling solution. Powers the OP Stack superchain ecosystem.","以太坊Layer-2扩展方案，支撑OP Stack超级链生态。"),
    ("SUI","Sui","Sui","$1.82","$5.4B","$0.6B","+3.4%","+8.2%","3.0B","10B",15,"0.2%","$2.18","2024-10-14","High-performance Layer-1 blockchain built by former Meta engineers using Move language.","由前Meta工程师使用Move语言构建的高性能Layer-1区块链。"),
    ("APT","Aptos","Aptos","$8.42","$3.8B","$0.2B","+1.4%","+3.8%","448M","N/A",30,"0.1%","$20","2024-01-26","Layer-1 blockchain using Move programming language. Focus on safety and scalability.","使用Move编程语言的Layer-1区块链。"),
    ("AAVE","Aave","Aave","$282.40","$4.2B","$0.3B","+2.8%","+6.4%","15M","16M",25,"0.2%","$664","2021-10-27","Leading decentralized lending and borrowing protocol across multiple chains.","跨多条链的领先去中心化借贷协议。"),
    ("MKR","Maker","Maker","$1,842","$1.6B","$0.08B","+1.2%","+3.4%","877K","1M",58,"0.06%","$6,292","2021-05-03","Governance token for MakerDAO, creator of DAI stablecoin.","MakerDAO的治理代币，DAI稳定币的创造者。"),
    ("PEPE","Pepe","Pepe","$0.0000124","$5.2B","$1.2B","+4.8%","+12.4%","420.7T","420.7T",17,"0.2%","$0.0000284","2024-12-09","The largest frog-themed meme coin. Viral internet culture token.","最大的青蛙主题迷因币。"),
    ("SHIB","Shiba Inu","柴犬币","$0.0000218","$12.8B","$0.6B","+1.4%","+3.2%","589.3T","N/A",13,"0.5%","$0.0000888","2021-10-28","Community-driven meme token with Shibarium L2 and ShibaSwap DEX.","社区驱动的迷因代币，拥有Shibarium L2和ShibaSwap。"),
    ("RENDER","Render","Render","$8.42","$4.4B","$0.2B","+3.2%","+7.8%","518M","N/A",23,"0.2%","$13.69","2024-03-17","Decentralized GPU rendering network for AI and 3D content creation.","去中心化GPU渲染网络，用于AI和3D内容创作。"),
    ("FET","Fetch.ai","Fetch.ai","$2.28","$5.8B","$0.4B","+2.6%","+6.2%","2.6B","N/A",19,"0.2%","$3.48","2024-03-28","AI-focused blockchain for autonomous machine economy.","面向自主机器经济的AI区块链。"),
    ("INJ","Injective","Injective","$28.40","$2.8B","$0.2B","+2.2%","+5.4%","98M","N/A",34,"0.1%","$53","2024-01-14","Layer-1 blockchain optimized for DeFi and decentralized derivatives.","针对DeFi和去中心化衍生品优化的Layer-1区块链。"),
    ("RUNE","THORChain","THORChain","$5.82","$2.0B","$0.3B","+1.8%","+4.8%","338M","500M",44,"0.08%","$21","2021-05-19","Cross-chain decentralized exchange enabling native asset swaps.","跨链去中心化交易所，支持原生资产互换。"),
    ("TAO","Bittensor","Bittensor","$428.40","$3.2B","$0.08B","+3.8%","+9.2%","7.2M","21M",36,"0.1%","$768","2024-03-28","Decentralized AI network where models are trained collaboratively.","去中心化AI网络，模型协作训练。"),
    ("WLD","Worldcoin","Worldcoin","$2.82","$1.8B","$0.2B","+2.4%","+5.6%","638M","10B",46,"0.07%","$11.74","2024-03-10","Digital identity and cryptocurrency project by Sam Altman.","Sam Altman的数字身份和加密货币项目。"),
    ("JUP","Jupiter","Jupiter","$1.12","$1.5B","$0.3B","+2.8%","+6.4%","1.35B","N/A",48,"0.06%","$2.04","2024-01-31","Leading DEX aggregator on Solana blockchain.","Solana区块链上领先的DEX聚合器。"),
    ("ONDO","Ondo Finance","Ondo Finance","$1.42","$2.0B","$0.1B","+1.8%","+4.2%","1.4B","N/A",40,"0.08%","$1.68","2024-01-18","Tokenized real-world assets (RWA) protocol bridging TradFi and DeFi.","代币化现实世界资产(RWA)协议。"),
    ("STX","Stacks","Stacks","$2.08","$3.0B","$0.1B","+1.4%","+3.8%","1.5B","1.8B",38,"0.1%","$3.84","2024-04-01","Smart contract layer for Bitcoin, enabling DeFi on BTC.","比特币的智能合约层，在BTC上实现DeFi。"),
    ("IMX","Immutable X","Immutable X","$1.62","$2.6B","$0.08B","+1.2%","+3.4%","1.6B","2B",35,"0.1%","$3.64","2021-11-26","Layer-2 scaling solution for NFTs on Ethereum.","以太坊上NFT的Layer-2扩展方案。"),
]

for s,n,nz,p,mc,vol,ch24,ch7,sup,mx,rank,dom,ath,athd,desc,desc_zh in _more_cryptos:
    CRYPTOS.append({"s":s,"n":n,"n_zh":nz,"p":p,"mc":mc,"vol":vol,"ch24":ch24,"ch7":ch7,"supply":sup,"max":mx,"rank":rank,"dom":dom,"ath":ath,"athd":athd,"desc":desc,"desc_zh":desc_zh})

print(f"Crypto data: {len(CRYPTOS)} cryptos")

# ============================================================
# PAGE GENERATORS
# ============================================================

def gen_etf_detail(etf, lang='en'):
    t = etf['t']
    n = etf['n_zh'] if lang=='zh' else etf['n']
    prefix = '/zh' if lang=='zh' else ''
    path = f"{prefix}/etf/{t}.html"
    title = f"{t} {n}：费率、持仓与历史回报 | 珍兴资本 ZX Capital" if lang=="zh" else f"{t} ETF Analysis - {n} | ZX Capital"
    desc_text = etf['desc_zh'] if lang=='zh' else etf['desc']
    desc = f"{t} ({n}): {desc_text}"
    
    h = head(title, desc, path, lang)
    h += nav(lang)
    
    # Breadcrumb
    bc_home = ("首页" if lang=='zh' else "Home", f"{prefix}/")
    bc_cat = ("ETF", f"{prefix}/etf/")
    bc_item = (t, None)
    h += f'<section class="sec">'
    h += f'<div class="bc"><a href="{prefix}/">{"首页" if lang=="zh" else "Home"}</a> <span>/</span> <a href="{prefix}/etf/">ETF</a> <span>/</span> <span style="color:var(--t)">{t}</span></div>'
    h += breadcrumb_json([bc_home, bc_cat, bc_item], lang)
    
    # Header
    icon = t[:2]
    h += f'<div class="dh"><div class="di">{icon}</div><div><h1 style="font-size:32px;font-weight:700">{e(t)}</h1><p style="color:var(--td);font-size:14px">{e(n)}</p></div><div class="dp"><div class="mono" style="font-size:28px;font-weight:700">{e(etf["price"])}</div><div class="{pn(etf["ytd"])} mono" style="font-size:14px">{e(etf["ytd"])} YTD</div></div></div>'
    
    # Overview
    h += f'<div class="card" style="margin-bottom:24px"><h2 style="font-size:18px;margin-bottom:12px">{"概览" if lang=="zh" else "Overview"}</h2><p style="color:var(--tm);font-size:14px;line-height:1.7">{e(desc_text)}</p></div>'
    
    # Metrics
    lbls = {"exp":"费率" if lang=='zh' else "Expense","yld":"收益率" if lang=='zh' else "Yield","pe":"P/E","beta":"Beta","aum":"规模" if lang=='zh' else "AUM","hold":"持仓数" if lang=='zh' else "Holdings","cat":"类别" if lang=='zh' else "Category","iss":"发行商" if lang=='zh' else "Issuer","inc":"成立日期" if lang=='zh' else "Inception"}
    h += '<div class="g3" style="margin-bottom:24px">'
    for k in ['exp','yld','pe','beta','aum','hold','cat','iss','inc']:
        v = etf.get(k, etf.get(k,''))
        h += metric(lbls[k], v)
    h += '</div>'
    
    # Returns table
    h += f'<div class="card" style="margin-bottom:24px"><h2 style="font-size:18px;margin-bottom:16px">{"历史回报" if lang=="zh" else "Historical Returns"}</h2><div class="tw"><table><thead><tr>'
    for period in ['1M','3M','6M','1Y','3Y','5Y','10Y']:
        h += f'<th style="text-align:center">{period}</th>'
    h += '</tr></thead><tbody><tr>'
    ret = etf.get('ret',{})
    for k in ['1m','3m','6m','1y','3y','5y','10y']:
        v = ret.get(k,'N/A')
        h += f'<td class="{pn(v)}" style="text-align:center;font-family:monospace;font-weight:600">{e(v)}</td>'
    h += '</tr></tbody></table></div></div>'
    
    # Holdings + Sectors
    h += '<div style="display:grid;grid-template-columns:1fr 1fr;gap:18px">'
    # Top Holdings
    h += f'<div class="card"><h2 style="font-size:18px;margin-bottom:16px">{"十大持仓" if lang=="zh" else "Top Holdings"}</h2>'
    for tk, pct in etf.get('top',[])[:10]:
        h += f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--bdr);font-size:13px"><span class="mono" style="color:var(--g)">{e(tk)}</span><span class="mono">{pct}%</span></div>'
    if not etf.get('top'):
        h += f'<p style="color:var(--td);font-size:13px">{"此ETF不持有个股" if lang=="zh" else "This ETF does not hold individual stocks"}</p>'
    h += '</div>'
    # Sectors
    h += f'<div class="card"><h2 style="font-size:18px;margin-bottom:16px">{"行业配置" if lang=="zh" else "Sector Allocation"}</h2>'
    max_sec = max((s[1] for s in etf.get('sec',[])), default=1)
    for sn, sp in etf.get('sec',[]):
        w = (sp / max_sec) * 100
        h += f'<div style="margin-bottom:10px"><div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px"><span>{e(SECTOR_ZH.get(sn, sn) if lang=="zh" else sn)}</span><span class="mono" style="font-size:11px;color:var(--tm)">{sp}%</span></div><div class="bar-t"><div class="bar-f" style="width:{w}%"></div></div></div>'
    h += '</div></div>'
    if EXTRA: h += EXTRA('etf', etf, lang)
    
    h += '</section>'
    h += footer(lang)
    ld = {"@context":"https://schema.org","@type":"FinancialProduct","name":f"{t} - {etf['n']}","description":etf["desc"],"url":f"{DOMAIN}/etf/{t}.html"}
    h += f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    h += '</body></html>'
    page(f"{'zh/' if lang=='zh' else ''}etf/{t}.html", h)

def gen_stock_detail(stock, lang='en'):
    t = stock['t']
    n = stock['n_zh'] if lang=='zh' else stock['n']
    prefix = '/zh' if lang=='zh' else ''
    path = f"{prefix}/stock/{t}.html"
    title = f"{t} {n}：估值、财务与股价 | 珍兴资本 ZX Capital" if lang=="zh" else f"{t} Stock Analysis - {n} | ZX Capital"
    desc_text = stock['desc_zh'] if lang=='zh' else stock['desc']
    
    h = head(title, f"{t} ({n}): {desc_text}", path, lang)
    h += nav(lang)
    h += f'<section class="sec">'
    h += f'<div class="bc"><a href="{prefix}/">{"首页" if lang=="zh" else "Home"}</a> <span>/</span> <a href="{prefix}/stock/">{"股票" if lang=="zh" else "Stocks"}</a> <span>/</span> <span style="color:var(--t)">{t}</span></div>'
    h += breadcrumb_json([(("首页" if lang=='zh' else "Home"), f"{prefix}/"), (("股票" if lang=='zh' else "Stocks"), f"{prefix}/stock/"), (t, None)], lang)
    
    icon = t[:2]
    h += f'<div class="dh"><div class="di">{icon}</div><div><h1 style="font-size:32px;font-weight:700">{e(t)}</h1><p style="color:var(--td);font-size:14px">{e(n)}</p></div><div class="dp"><div class="mono" style="font-size:28px;font-weight:700">{e(stock["p"])}</div><div class="{pn(stock["ch"])} mono" style="font-size:14px">{e(stock["ch"])}</div></div></div>'
    
    # Overview
    h += f'<div class="card" style="margin-bottom:24px"><h2 style="font-size:18px;margin-bottom:10px">{"公司概况" if lang=="zh" else "Company Overview"}</h2><p style="color:var(--tm);font-size:14px;line-height:1.7">{e(desc_text)}</p>'
    h += f'<div class="g3" style="margin-top:18px;padding-top:18px;border-top:1px solid var(--bdr)">'
    for lbl, val in [("行业" if lang=='zh' else "Sector",stock['sec']),("细分行业" if lang=='zh' else "Industry",stock['ind']),("员工" if lang=='zh' else "Employees",stock['emp']),("成立" if lang=='zh' else "Founded",stock['founded']),("总部" if lang=='zh' else "HQ",stock['hq']),("CEO",stock['ceo'])]:
        h += f'<div><span style="font-size:11px;color:var(--td)">{lbl}</span><div style="font-size:14px;font-weight:600;margin-top:2px">{e(val)}</div></div>'
    h += '</div></div>'
    
    # Metrics
    h += '<div class="g3" style="margin-bottom:24px">'
    for lbl, k in [("市值" if lang=='zh' else "Market Cap","mcap"),("P/E","pe"),("P/S","ps"),("P/B","pb"),("营收" if lang=='zh' else "Revenue","rev"),("营收增长" if lang=='zh' else "Rev Growth","rg"),("EPS","eps"),("股息率" if lang=='zh' else "Div Yield","dy"),("Beta","beta")]:
        v = stock[k]
        cls = pn(v) if k=='rg' else ''
        h += metric(lbl, v, cls)
    h += '</div>'
    
    # Quarterly Revenue
    h += f'<div class="card"><h2 style="font-size:18px;margin-bottom:18px">{"季度营收" if lang=="zh" else "Quarterly Revenue"}</h2><div style="display:flex;gap:16px;align-items:flex-end;height:160px">'
    for qlbl, qval, qh in stock.get('qr',[]):
        h += f'<div style="flex:1;text-align:center"><div style="height:{qh}px;background:linear-gradient(to top,rgba(0,220,130,.3),var(--g));border-radius:6px 6px 0 0;margin-bottom:8px"></div><div class="mono" style="font-size:12px;color:var(--g)">{e(qval)}</div><div style="font-size:11px;color:var(--td);margin-top:2px">{e(qlbl)}</div></div>'
    h += '</div></div>'
    if EXTRA: h += EXTRA('stock', stock, lang)
    
    h += '</section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if lang=='zh' else ''}stock/{t}.html", h)

def gen_crypto_detail(crypto, lang='en'):
    s = crypto['s']
    n = crypto['n_zh'] if lang=='zh' else crypto['n']
    prefix = '/zh' if lang=='zh' else ''
    path = f"{prefix}/crypto/{s}.html"
    title = f"{s} {n}：价格、市值与涨跌 | 珍兴资本 ZX Capital" if lang=="zh" else f"{s} Analysis - {n} Price & Data | ZX Capital"
    desc_text = crypto['desc_zh'] if lang=='zh' else crypto['desc']
    
    _lead = re.sub(r'<[^>]+>', '', desc_text or '')
    meta = (f"{n}（{s}）最新价 {crypto['p']}，市值 {crypto['mc']}。{_lead}" if lang == 'zh'
            else f"{n} ({s}) price {crypto['p']}, market cap {crypto['mc']}. {_lead}")
    h = head(title, meta[:150].rstrip(), path, lang)
    h += nav(lang)
    h += f'<section class="sec">'
    h += f'<div class="bc"><a href="{prefix}/">{"首页" if lang=="zh" else "Home"}</a> <span>/</span> <a href="{prefix}/crypto/">{"加密货币" if lang=="zh" else "Crypto"}</a> <span>/</span> <span style="color:var(--t)">{s}</span></div>'
    h += breadcrumb_json([(("首页" if lang=='zh' else "Home"), f"{prefix}/"), (("加密货币" if lang=='zh' else "Crypto"), f"{prefix}/crypto/"), (s, None)], lang)
    
    icon = s[:2]
    h += f'<div class="dh"><div class="di" style="border-radius:50%">{icon}</div><div><h1 style="font-size:32px;font-weight:700">{e(n)}</h1><p style="color:var(--td);font-size:14px">{e(s)} · Rank #{crypto["rank"]}</p></div><div class="dp"><div class="mono" style="font-size:28px;font-weight:700">{e(crypto["p"])}</div><div class="{pn(crypto["ch24"])} mono" style="font-size:14px">{e(crypto["ch24"])} (24h)</div></div></div>'
    
    h += f'<div class="card" style="margin-bottom:24px"><p style="color:var(--tm);font-size:14px;line-height:1.7">{e(desc_text)}</p></div>'
    
    h += '<div class="g3">'
    for lbl, val in [("市值" if lang=='zh' else "Market Cap",crypto['mc']),("24h成交量" if lang=='zh' else "24h Volume",crypto['vol']),("24h涨跌" if lang=='zh' else "24h Change",crypto['ch24']),("7d涨跌" if lang=='zh' else "7d Change",crypto['ch7']),("流通量" if lang=='zh' else "Supply",crypto['supply']),("最大供应" if lang=='zh' else "Max Supply",crypto['max']),("占比" if lang=='zh' else "Dominance",crypto['dom']),("ATH",crypto['ath']),("ATH日期" if lang=='zh' else "ATH Date",crypto['athd'])]:
        cls = pn(val) if 'Change' in lbl or '涨跌' in lbl else ''
        h += metric(lbl, val, cls)
    h += '</div>'
    if EXTRA: h += EXTRA('crypto', crypto, lang)
    h += '</section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if lang=='zh' else ''}crypto/{s}.html", h)

# ============================================================
# DEFI SECTION
# ============================================================
DEFI_CSS = """
.df-wrap{max-width:1200px;margin:0 auto;padding:0 20px}
.df-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:28px}
.df-stat{background:var(--card);border:1px solid var(--bdr);border-radius:12px;padding:18px 20px}
.df-stat-l{font-size:11px;color:var(--td);text-transform:uppercase;letter-spacing:.05em;margin-bottom:4px}
.df-stat-v{font-size:22px;font-weight:700;font-family:'Space Mono',monospace}
.df-filters{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:20px;align-items:center}
.df-sel{background:var(--card);border:1px solid var(--bdr);border-radius:8px;padding:9px 14px;color:var(--t);font-size:13px;font-family:'DM Sans',sans-serif;cursor:pointer;outline:none;min-width:140px}
.df-sel:focus{border-color:var(--g)}
.df-search{background:var(--card);border:1px solid var(--bdr);border-radius:8px;padding:9px 14px;color:var(--t);font-size:13px;font-family:'DM Sans',sans-serif;outline:none;flex:1;min-width:180px}
.df-search:focus{border-color:var(--g)}
.df-search::placeholder{color:var(--td)}
.df-tog{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--tm);cursor:pointer;white-space:nowrap;user-select:none}
.df-tog input{accent-color:var(--g);width:16px;height:16px;cursor:pointer}
.df-badge{display:inline-block;font-size:10px;font-weight:700;padding:2px 8px;border-radius:10px;letter-spacing:.02em;margin-right:4px}
.df-badge-green{background:rgba(0,220,130,.15);color:var(--g)}
.df-badge-blue{background:rgba(59,130,246,.15);color:#3b82f6}
.df-badge-gold{background:rgba(240,160,80,.15);color:var(--amb)}
.df-badge-red{background:rgba(255,77,106,.15);color:var(--r)}
.df-badge-purple{background:rgba(168,85,247,.15);color:#a855f7}
.df-table{width:100%;border-collapse:collapse;font-size:13px}
.df-table th{background:var(--card);color:var(--td);font-weight:600;text-transform:uppercase;font-size:10px;letter-spacing:.06em;padding:13px 14px;text-align:left;border-bottom:1px solid var(--bdr);white-space:nowrap;cursor:pointer;user-select:none;transition:color .2s}
.df-table th:hover{color:var(--g)}
.df-table th.df-sorted{color:var(--g)}
.df-table td{padding:12px 14px;border-bottom:1px solid rgba(22,29,42,.5);white-space:nowrap}
.df-table tr{transition:background .15s}.df-table tr:hover td{background:var(--card)}
.df-table tr.df-selected{background:rgba(0,220,130,.04)}
.df-pag{display:flex;justify-content:center;align-items:center;gap:8px;margin-top:20px}
.df-pag button{background:var(--card);border:1px solid var(--bdr);border-radius:6px;padding:7px 14px;color:var(--tm);font-size:12px;cursor:pointer;transition:all .2s}
.df-pag button:hover:not(:disabled){border-color:var(--g);color:var(--g)}
.df-pag button:disabled{opacity:.4;cursor:default}
.df-pag span{font-size:12px;color:var(--td)}
.df-skel{background:linear-gradient(90deg,var(--card) 25%,var(--bdr) 50%,var(--card) 75%);background-size:200% 100%;animation:shimmer 1.5s infinite;border-radius:4px;height:16px}
@keyframes shimmer{0%{background-position:200% 0}100%{background-position:-200% 0}}
.df-empty{text-align:center;padding:60px 20px;color:var(--td)}
.df-apy-bar{display:flex;height:6px;border-radius:3px;overflow:hidden;background:var(--bdr)}
.df-apy-base{background:var(--g);height:100%}.df-apy-reward{background:var(--amb);height:100%}
.df-modal-overlay{position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:200;display:flex;align-items:center;justify-content:center;padding:20px;opacity:0;visibility:hidden;transition:all .25s}
.df-modal-overlay.open{opacity:1;visibility:visible}
.df-modal{background:var(--bg2);border:1px solid var(--bdr);border-radius:16px;max-width:680px;width:100%;max-height:85vh;overflow-y:auto;padding:32px;position:relative}
.df-modal-close{position:absolute;top:16px;right:16px;background:none;border:none;color:var(--td);font-size:20px;cursor:pointer}
.df-modal-close:hover{color:var(--t)}
.df-rel-dots{display:flex;gap:4px}.df-rel-dot{width:10px;height:10px;border-radius:50%;background:var(--bdr)}.df-rel-dot.on{background:var(--g)}
.df-compare-bar{position:fixed;bottom:0;left:0;right:0;background:var(--card);border-top:1px solid var(--bdr);padding:12px 20px;z-index:150;display:none;align-items:center;justify-content:center;gap:16px}
.df-compare-bar.show{display:flex}
.df-chart-svg{width:100%;height:160px}
.df-ad{background:var(--card);border:1px solid var(--bdr);border-radius:10px;display:flex;align-items:center;justify-content:center;color:var(--td);font-size:11px;overflow:hidden}
.df-cta{background:linear-gradient(135deg,rgba(0,220,130,.08),rgba(0,179,107,.08));border:1px solid rgba(0,220,130,.2);border-radius:14px;padding:28px 32px;text-align:center;margin:32px 0}
.df-cta h3{font-size:20px;font-weight:700;margin-bottom:8px}.df-cta p{color:var(--td);font-size:13px;margin-bottom:16px}
.df-cta-links{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
.df-cta-links a{display:inline-block;background:var(--card);border:1px solid var(--bdr);border-radius:8px;padding:10px 20px;font-size:13px;font-weight:600;color:var(--t);transition:all .2s}
.df-cta-links a:hover{border-color:var(--g);color:var(--g);transform:translateY(-1px)}
.df-guide-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}
.df-chain-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
@media(max-width:768px){.df-stats{grid-template-columns:repeat(2,1fr)}.df-filters{flex-direction:column}.df-sel,.df-search{width:100%}.df-table td:nth-child(3),.df-table th:nth-child(3){display:none}}
@media(max-width:500px){.df-stats{grid-template-columns:1fr 1fr}.df-table{font-size:11px}.df-table td,.df-table th{padding:8px 10px}.df-modal{padding:20px}}
"""

DEFI_JS = r"""
(function(){
'use strict';
var API='https://yields.llama.fi/pools';
var CHART_API='https://yields.llama.fi/chart/';
var PAGE_SIZE=50;
var state={pools:[],filtered:[],page:0,sort:'apy',sortDir:-1,filters:{chain:'',protocol:'',minTvl:10000000,search:'',stableOnly:false,reliableOnly:false,poolType:''},compare:[],loading:true};
var app=document.getElementById('df-app');
var preChain=app?app.dataset.chain||'':'';
var preProto=app?app.dataset.protocol||'':'';
var isZH=document.documentElement.lang==='zh';
var cache=null;var cacheTTL=300000;var cacheTime=0;
var T={
  pool:isZH?'池':'Pool',protocol:isZH?'协议':'Protocol',chain:isZH?'链':'Chain',
  apy:'APY',tvl:'TVL',tokens:isZH?'代币对':'Tokens',reliability:isZH?'可靠性':'Reliability',
  allChains:isZH?'所有链':'All Chains',allProtocols:isZH?'所有协议':'All Protocols',
  minTvl:isZH?'最低TVL':'Min TVL',search:isZH?'搜索池名/代币...':'Search pool/token...',
  stableOnly:isZH?'仅稳定币':'Stablecoins Only',reliableOnly:isZH?'仅可靠池':'Reliable Only',
  loading:isZH?'正在加载数据...':'Loading pool data...',
  error:isZH?'加载失败，请刷新重试':'Failed to load data. Please refresh.',
  noResults:isZH?'无匹配结果':'No matching pools found',
  prev:isZH?'上一页':'Prev',next:isZH?'下一页':'Next',
  compare:isZH?'对比':'Compare',clear:isZH?'清除':'Clear',
  detail:isZH?'池详情':'Pool Details',close:isZH?'关闭':'Close',
  base:isZH?'基础收益':'Base APY',reward:isZH?'奖励收益':'Reward APY',
  il7d:isZH?'7日无常损失':'7d Impermanent Loss',vol:isZH?'日交易量':'Daily Volume',
  viewOn:isZH?'在协议中查看':'View on Protocol',
  totalTvl:isZH?'总TVL':'Total TVL',avgApy:isZH?'平均APY':'Avg APY',
  topApy:isZH?'最高APY':'Top APY',poolCount:isZH?'池数量':'Pool Count',
  hiTvl:'High TVL',stable:isZH?'稳定币':'Stablecoin',organic:isZH?'有机收益':'Organic',
  verified:isZH?'已验证':'Verified',hiIl:isZH?'高IL风险':'High IL',
  score:isZH?'可靠评分':'Reliability',history:isZH?'历史APY':'APY History',
  passive:isZH?'被动':'Passive',active:isZH?'主动':'Active',
  buyOn:isZH?'买入于':'Buy on',startLp:isZH?'开始提供流动性':'Start Providing Liquidity',
  startDesc:isZH?'在安全交易所购买代币，为流动性池提供资金':'Buy tokens on trusted exchanges to fund your liquidity pool positions',
  page_:isZH?'页':'Page'
};
var VERIFIED=['aave-v3','aave-v2','uniswap-v3','uniswap-v2','curve-dex','lido','compound-v3','compound-v2','convex-finance','pancakeswap-amm-v3','gmx','raydium','morpho','pendle','yearn-finance','balancer-v2','maker','rocket-pool','sky-lending','spark','jito','marinade-finance','benqi-lending','venus-core-pool','sushiswap'];
var ACTIVE_PROTOS=['uniswap-v3','pancakeswap-amm-v3','pancakeswap-amm-v2','raydium','raydium-concentrated','trader-joe-v2.1','orca','maverick-v2','ambient','fenix-concentrated','thruster-v3','aerodrome-slipstream','velodrome-v2','sushiswap-v3','camelot-v3','quickswap-v3','baseswap-v3','swapbased-v3','kim-v4','woofi-v2','izumi-finance'];
var PASSIVE_PROTOS=['aave-v3','aave-v2','compound-v3','compound-v2','lido','rocket-pool','curve-dex','convex-finance','yearn-finance','maker','sky-lending','spark','morpho','balancer-v2','benqi-lending','venus-core-pool','jito','marinade-finance','gmx','pendle','beefy','sturdy','radiant-v2','moonwell','aura','stargate','euler','frax-ether','swell','kelp-dao','eigenlayer','ether.fi','renzo'];
function poolType(p){if(PASSIVE_PROTOS.indexOf(p.project)>=0)return 'passive';if(ACTIVE_PROTOS.indexOf(p.project)>=0)return 'active';return p.project.indexOf('-v3')>=0||p.project.indexOf('concentrated')>=0||p.project.indexOf('slipstream')>=0?'active':'passive'}

function fmt$(n){if(n>=1e12)return '$'+(n/1e12).toFixed(2)+'T';if(n>=1e9)return '$'+(n/1e9).toFixed(2)+'B';if(n>=1e6)return '$'+(n/1e6).toFixed(2)+'M';if(n>=1e3)return '$'+(n/1e3).toFixed(1)+'K';return '$'+n.toFixed(0)}
function fmtPct(n){if(n==null)return '-';return n.toFixed(2)+'%'}

function reliScore(p){
  var s=0;
  if(p.tvlUsd>1e6)s++;if(p.tvlUsd>1e7)s++;if(p.tvlUsd>1e8)s++;
  if(p.apyBase>0)s++;
  if(p.stablecoin)s++;
  if(p.il7d==null||Math.abs(p.il7d||0)<0.5)s++;
  return s;
}
function badges(p){
  var h='';
  var pt=poolType(p);
  h+='<span class="df-badge '+(pt==='passive'?'df-badge-blue':'df-badge-purple')+'">'+(pt==='passive'?T.passive:T.active)+'</span>';
  if(p.tvlUsd>1e7)h+='<span class="df-badge df-badge-green">'+T.hiTvl+'</span>';
  if(p.stablecoin)h+='<span class="df-badge df-badge-blue">'+T.stable+'</span>';
  if(p.apyBase&&p.apy&&p.apyBase>p.apy*0.5)h+='<span class="df-badge df-badge-green">'+T.organic+'</span>';
  if(VERIFIED.indexOf(p.project)>=0)h+='<span class="df-badge df-badge-gold">'+T.verified+'</span>';
  if(p.il7d!=null&&Math.abs(p.il7d)>2)h+='<span class="df-badge df-badge-red">'+T.hiIl+'</span>';
  return h;
}
function relDots(score){
  var h='<div class="df-rel-dots" title="'+score+'/6">';
  for(var i=0;i<6;i++)h+='<div class="df-rel-dot'+(i<score?' on':'')+'"></div>';
  return h+'</div>';
}

function fetchPools(){
  var now=Date.now();
  if(cache&&(now-cacheTime)<cacheTTL){onData(cache);return}
  var stored=null;
  try{stored=sessionStorage.getItem('df_pools');var st=sessionStorage.getItem('df_pools_t');if(stored&&st&&(now-parseInt(st))<cacheTTL){cache=JSON.parse(stored);cacheTime=parseInt(st);onData(cache);return}}catch(e){}
  state.loading=true;renderLoading();
  fetch(API).then(function(r){return r.json()}).then(function(d){
    cache=d.data||d;cacheTime=Date.now();
    try{sessionStorage.setItem('df_pools',JSON.stringify(cache));sessionStorage.setItem('df_pools_t',''+cacheTime)}catch(e){}
    onData(cache);
  }).catch(function(){state.loading=false;renderError()});
}

function onData(pools){
  state.pools=pools.filter(function(p){return p.apy!=null&&p.apy>0&&p.tvlUsd!=null&&p.tvlUsd>0});
  state.loading=false;
  buildFilterOptions();
  if(preChain){state.filters.chain=preChain;var cs=document.getElementById('df-chain');if(cs)cs.value=preChain}
  if(preProto){state.filters.protocol=preProto;var ps=document.getElementById('df-proto');if(ps)ps.value=preProto}
  applyFilters();
}

function buildFilterOptions(){
  var chains={},protos={};
  state.pools.forEach(function(p){chains[p.chain]=1;protos[p.project]=1});
  var cs=Object.keys(chains).sort();var ps=Object.keys(protos).sort();
  var ce=document.getElementById('df-chain');var pe=document.getElementById('df-proto');
  if(ce){ce.innerHTML='<option value="">'+T.allChains+'</option>';cs.forEach(function(c){ce.innerHTML+='<option value="'+c+'">'+c+'</option>'})}
  if(pe){pe.innerHTML='<option value="">'+T.allProtocols+'</option>';ps.forEach(function(p){pe.innerHTML+='<option value="'+p+'">'+p+'</option>'})}
}

function applyFilters(){
  var f=state.filters;var q=f.search.toLowerCase();
  state.filtered=state.pools.filter(function(p){
    if(f.chain&&p.chain!==f.chain)return false;
    if(f.protocol&&p.project!==f.protocol)return false;
    if(p.tvlUsd<f.minTvl)return false;
    if(f.stableOnly&&!p.stablecoin)return false;
    if(f.reliableOnly&&reliScore(p)<4)return false;
    if(f.poolType&&poolType(p)!==f.poolType)return false;
    if(q&&(p.symbol||'').toLowerCase().indexOf(q)<0&&(p.project||'').toLowerCase().indexOf(q)<0&&(p.chain||'').toLowerCase().indexOf(q)<0)return false;
    return true;
  });
  sortPools();
  state.page=0;
  render();
}

function sortPools(){
  var k=state.sort;var d=state.sortDir;
  state.filtered.sort(function(a,b){
    var va=a[k]||0,vb=b[k]||0;
    if(typeof va==='string')return d*va.localeCompare(vb);
    return d*(va-vb);
  });
}

function render(){
  if(!app)return;
  var start=state.page*PAGE_SIZE;var end=start+PAGE_SIZE;
  var paged=state.filtered.slice(start,end);
  var totalPages=Math.ceil(state.filtered.length/PAGE_SIZE);

  renderStats();

  var tb=document.getElementById('df-tbody');
  if(!tb)return;
  if(paged.length===0){tb.innerHTML='<tr><td colspan="7" class="df-empty">'+T.noResults+'</td></tr>';document.getElementById('df-pag').innerHTML='';return}

  var h='';
  paged.forEach(function(p){
    var sel=state.compare.indexOf(p.pool)>=0;
    var sc=reliScore(p);
    var apyBase=p.apyBase||0;var apyReward=p.apyReward||0;
    var bw=p.apy>0?Math.round(apyBase/p.apy*100):100;
    h+='<tr class="'+(sel?'df-selected':'')+'" data-pool="'+p.pool+'">';
    h+='<td><div style="font-weight:600;color:var(--t)">'+(p.symbol||'-')+'</div><div style="font-size:11px;color:var(--td);margin-top:2px">'+badges(p)+'</div></td>';
    h+='<td style="color:var(--tm)">'+p.project+'</td>';
    h+='<td><span style="background:rgba(0,220,130,.08);color:var(--g);padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600">'+p.chain+'</span></td>';
    h+='<td class="mono pos" style="font-weight:700">'+fmtPct(p.apy)+'<div class="df-apy-bar" style="width:80px;margin-top:4px"><div class="df-apy-base" style="width:'+bw+'%"></div><div class="df-apy-reward" style="width:'+(100-bw)+'%"></div></div></td>';
    h+='<td class="mono" style="color:var(--tm)">'+fmt$(p.tvlUsd)+'</td>';
    h+='<td>'+relDots(sc)+'</td>';
    h+='<td><label class="df-tog" style="margin:0"><input type="checkbox" '+(sel?'checked':'')+' onchange="window.dfToggleCompare(\''+p.pool+'\')"></label></td>';
    h+='</tr>';
  });
  tb.innerHTML=h;

  // Click rows for detail
  tb.querySelectorAll('tr').forEach(function(tr){
    tr.style.cursor='pointer';
    tr.addEventListener('click',function(ev){
      if(ev.target.type==='checkbox')return;
      var pid=tr.dataset.pool;
      var pool=state.pools.find(function(p){return p.pool===pid});
      if(pool)showModal(pool);
    });
  });

  // Pagination
  var ph=document.getElementById('df-pag');
  if(ph){
    ph.innerHTML='<button onclick="window.dfPage(-1)"'+(state.page<=0?' disabled':'')+'>'+T.prev+'</button><span>'+T.page_+' '+(state.page+1)+' / '+totalPages+'</span><button onclick="window.dfPage(1)"'+(state.page>=totalPages-1?' disabled':'')+'>'+T.next+'</button>';
  }

  updateCompareBar();

  // Update sort headers
  document.querySelectorAll('.df-table th[data-sort]').forEach(function(th){
    th.classList.toggle('df-sorted',th.dataset.sort===state.sort);
    var arrow=th.querySelector('.sort-arrow');
    if(arrow)arrow.textContent=th.dataset.sort===state.sort?(state.sortDir===-1?' \u2193':' \u2191'):'';
  });
}

function renderStats(){
  var pools=state.filtered;
  var totalTvl=0,totalApy=0,topApy=0;
  pools.forEach(function(p){totalTvl+=p.tvlUsd;totalApy+=p.apy;if(p.apy>topApy)topApy=p.apy});
  var avgApy=pools.length>0?totalApy/pools.length:0;
  var el=document.getElementById('df-stats');
  if(el){
    el.children[0].querySelector('.df-stat-v').textContent=fmt$(totalTvl);
    el.children[1].querySelector('.df-stat-v').textContent=fmtPct(avgApy);
    el.children[2].querySelector('.df-stat-v').textContent=fmtPct(topApy);
    el.children[3].querySelector('.df-stat-v').textContent=pools.length.toLocaleString();
  }
}

function renderLoading(){
  var tb=document.getElementById('df-tbody');
  if(!tb)return;
  var h='';for(var i=0;i<10;i++)h+='<tr><td colspan="7"><div class="df-skel" style="width:'+(60+Math.random()*30)+'%"></div></td></tr>';
  tb.innerHTML=h;
}
function renderError(){
  var tb=document.getElementById('df-tbody');
  if(tb)tb.innerHTML='<tr><td colspan="7" class="df-empty" style="color:var(--r)">'+T.error+'</td></tr>';
}

function showModal(p){
  var sc=reliScore(p);
  var apyBase=p.apyBase||0;var apyReward=p.apyReward||0;
  var bw=p.apy>0?Math.round(apyBase/p.apy*100):100;
  var h='<button class="df-modal-close" onclick="window.dfCloseModal()">&times;</button>';
  h+='<h2 style="font-size:22px;font-weight:700;margin-bottom:4px">'+(p.symbol||'-')+'</h2>';
  h+='<div style="font-size:13px;color:var(--td);margin-bottom:20px">'+p.project+' &middot; '+p.chain+'</div>';
  h+='<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:20px">';
  h+='<div class="met"><div class="met-l">'+T.apy+'</div><div class="met-v pos">'+fmtPct(p.apy)+'</div></div>';
  h+='<div class="met"><div class="met-l">'+T.tvl+'</div><div class="met-v">'+fmt$(p.tvlUsd)+'</div></div>';
  h+='<div class="met"><div class="met-l">'+T.base+'</div><div class="met-v" style="color:var(--g)">'+fmtPct(apyBase)+'</div></div>';
  h+='<div class="met"><div class="met-l">'+T.reward+'</div><div class="met-v" style="color:var(--amb)">'+fmtPct(apyReward)+'</div></div>';
  if(p.il7d!=null){h+='<div class="met"><div class="met-l">'+T.il7d+'</div><div class="met-v'+(Math.abs(p.il7d)>1?' neg':'')+'">'+fmtPct(p.il7d)+'</div></div>'}
  if(p.volumeUsd1d){h+='<div class="met"><div class="met-l">'+T.vol+'</div><div class="met-v">'+fmt$(p.volumeUsd1d)+'</div></div>'}
  h+='</div>';
  h+='<div style="margin-bottom:16px"><div style="font-size:12px;color:var(--td);margin-bottom:6px">APY Breakdown</div><div class="df-apy-bar" style="height:10px"><div class="df-apy-base" style="width:'+bw+'%"></div><div class="df-apy-reward" style="width:'+(100-bw)+'%"></div></div><div style="display:flex;justify-content:space-between;font-size:11px;margin-top:4px"><span style="color:var(--g)">Base '+fmtPct(apyBase)+'</span><span style="color:var(--amb)">Reward '+fmtPct(apyReward)+'</span></div></div>';
  h+='<div style="margin-bottom:20px"><div style="font-size:12px;color:var(--td);margin-bottom:8px">'+T.score+' ('+sc+'/6)</div>'+relDots(sc)+'<div style="margin-top:6px">'+badges(p)+'</div></div>';
  h+='<div id="df-chart-container" style="margin-bottom:20px"><div style="font-size:12px;color:var(--td);margin-bottom:8px">'+T.history+'</div><div class="df-skel" style="height:160px;width:100%"></div></div>';


  var overlay=document.getElementById('df-modal-overlay');
  var modal=document.getElementById('df-modal');
  if(overlay&&modal){modal.innerHTML=h;overlay.classList.add('open');document.body.style.overflow='hidden'}

  // Fetch chart
  fetchChart(p.pool);
}

function fetchChart(poolId){
  fetch(CHART_API+poolId).then(function(r){return r.json()}).then(function(d){
    var data=(d.data||d).slice(-30);
    if(!data.length)return;
    var container=document.getElementById('df-chart-container');
    if(!container)return;
    var maxApy=0;data.forEach(function(pt){if(pt.apy>maxApy)maxApy=pt.apy});
    if(maxApy===0)maxApy=1;
    var w=600,h=160,pad=30;
    var stepX=(w-pad*2)/(data.length-1||1);
    var points=data.map(function(pt,i){return (pad+i*stepX)+','+(h-pad-(pt.apy/maxApy)*(h-pad*2))});
    var svg='<svg viewBox="0 0 '+w+' '+h+'" class="df-chart-svg" preserveAspectRatio="none">';
    svg+='<defs><linearGradient id="cg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="rgba(0,220,130,.3)"/><stop offset="100%" stop-color="rgba(0,220,130,0)"/></linearGradient></defs>';
    svg+='<polygon points="'+pad+','+(h-pad)+' '+points.join(' ')+' '+(pad+(data.length-1)*stepX)+','+(h-pad)+'" fill="url(#cg)"/>';
    svg+='<polyline points="'+points.join(' ')+'" fill="none" stroke="var(--g)" stroke-width="2"/>';
    // Y axis labels
    svg+='<text x="2" y="'+(pad-5)+'" fill="var(--td)" font-size="10">'+fmtPct(maxApy)+'</text>';
    svg+='<text x="2" y="'+(h-pad+12)+'" fill="var(--td)" font-size="10">0%</text>';
    // X axis
    if(data.length>1){
      var first=data[0].timestamp.split('T')[0].slice(5);
      var last=data[data.length-1].timestamp.split('T')[0].slice(5);
      svg+='<text x="'+pad+'" y="'+(h-5)+'" fill="var(--td)" font-size="10">'+first+'</text>';
      svg+='<text x="'+(w-pad)+'" y="'+(h-5)+'" fill="var(--td)" font-size="10" text-anchor="end">'+last+'</text>';
    }
    svg+='</svg>';
    container.innerHTML='<div style="font-size:12px;color:var(--td);margin-bottom:8px">'+T.history+' (30d)</div>'+svg;
  }).catch(function(){});
}

window.dfCloseModal=function(){
  var overlay=document.getElementById('df-modal-overlay');
  if(overlay){overlay.classList.remove('open');document.body.style.overflow=''}
};
window.dfToggleCompare=function(poolId){
  var idx=state.compare.indexOf(poolId);
  if(idx>=0)state.compare.splice(idx,1);
  else if(state.compare.length<4)state.compare.push(poolId);
  render();
};
window.dfPage=function(dir){
  state.page+=dir;render();window.scrollTo({top:document.getElementById('df-app').offsetTop-80,behavior:'smooth'});
};
function updateCompareBar(){
  var bar=document.getElementById('df-compare-bar');
  if(!bar)return;
  if(state.compare.length>0){
    bar.classList.add('show');
    bar.innerHTML='<span style="font-size:13px">'+state.compare.length+' '+T.pool+'(s)</span><button class="bp" style="padding:8px 20px;font-size:12px" onclick="window.dfShowCompare()">'+T.compare+'</button><button class="bo" style="padding:8px 16px;font-size:12px" onclick="window.dfClearCompare()">'+T.clear+'</button>';
  } else {bar.classList.remove('show')}
}
window.dfClearCompare=function(){state.compare=[];render()};
window.dfShowCompare=function(){
  var pools=state.compare.map(function(id){return state.pools.find(function(p){return p.pool===id})}).filter(Boolean);
  if(!pools.length)return;
  var maxApy=Math.max.apply(null,pools.map(function(p){return p.apy}));
  var h='<button class="df-modal-close" onclick="window.dfCloseModal()">&times;</button>';
  h+='<h2 style="font-size:22px;font-weight:700;margin-bottom:20px">'+T.compare+' ('+pools.length+')</h2>';
  h+='<div style="display:grid;grid-template-columns:repeat('+Math.min(pools.length,4)+',1fr);gap:14px">';
  pools.forEach(function(p){
    var isTop=p.apy===maxApy;
    h+='<div class="card" style="'+(isTop?'border-color:var(--g)':'')+'">';
    h+='<div style="font-weight:700;margin-bottom:4px">'+(p.symbol||'-')+'</div>';
    h+='<div style="font-size:11px;color:var(--td);margin-bottom:12px">'+p.project+' &middot; '+p.chain+'</div>';
    h+='<div class="mono pos" style="font-size:24px;font-weight:700;margin-bottom:8px'+(isTop?';color:var(--g)':'')+'">'+fmtPct(p.apy)+'</div>';
    h+='<div style="font-size:12px;color:var(--tm)">TVL: '+fmt$(p.tvlUsd)+'</div>';
    h+='<div style="margin-top:8px">'+relDots(reliScore(p))+'</div>';
    h+='</div>';
  });
  h+='</div>';
  var overlay=document.getElementById('df-modal-overlay');
  var modal=document.getElementById('df-modal');
  if(overlay&&modal){modal.innerHTML=h;overlay.classList.add('open');document.body.style.overflow='hidden'}
};

// Init
if(app){
  // Event listeners
  document.getElementById('df-chain')&&document.getElementById('df-chain').addEventListener('change',function(){state.filters.chain=this.value;applyFilters()});
  document.getElementById('df-proto')&&document.getElementById('df-proto').addEventListener('change',function(){state.filters.protocol=this.value;applyFilters()});
  document.getElementById('df-tvl')&&document.getElementById('df-tvl').addEventListener('change',function(){state.filters.minTvl=parseInt(this.value)||0;applyFilters()});
  document.getElementById('df-ptype')&&document.getElementById('df-ptype').addEventListener('change',function(){state.filters.poolType=this.value;applyFilters()});
  document.getElementById('df-search')&&document.getElementById('df-search').addEventListener('input',function(){state.filters.search=this.value;applyFilters()});
  document.getElementById('df-stable')&&document.getElementById('df-stable').addEventListener('change',function(){state.filters.stableOnly=this.checked;applyFilters()});
  document.getElementById('df-reliable')&&document.getElementById('df-reliable').addEventListener('change',function(){state.filters.reliableOnly=this.checked;applyFilters()});

  // Sort headers
  document.querySelectorAll('.df-table th[data-sort]').forEach(function(th){
    th.addEventListener('click',function(){
      var k=this.dataset.sort;
      if(state.sort===k)state.sortDir*=-1;
      else{state.sort=k;state.sortDir=-1}
      sortPools();state.page=0;render();
    });
  });

  // Modal overlay click to close
  document.getElementById('df-modal-overlay')&&document.getElementById('df-modal-overlay').addEventListener('click',function(ev){
    if(ev.target===this)window.dfCloseModal();
  });

  // ESC to close
  document.addEventListener('keydown',function(ev){if(ev.key==='Escape')window.dfCloseModal()});

  fetchPools();
}
})();
"""

DEFI_CHAINS = [
    {"slug":"Ethereum","name":"Ethereum","name_zh":"以太坊",
     "desc":"The largest DeFi ecosystem with the most established protocols, highest TVL, and deepest liquidity. Home to Uniswap, Aave, Curve, and hundreds of yield-generating protocols.",
     "desc_zh":"最大的DeFi生态系统，拥有最成熟的协议、最高的TVL和最深的流动性。Uniswap、Aave、Curve等数百个收益协议的所在地。"},
    {"slug":"Arbitrum","name":"Arbitrum","name_zh":"Arbitrum",
     "desc":"Leading Ethereum L2 rollup with low fees and fast transactions. Growing DeFi ecosystem including GMX, Camelot, and native Arbitrum protocols.",
     "desc_zh":"领先的以太坊L2 rollup，低手续费和快速交易。包括GMX、Camelot等不断增长的DeFi生态。"},
    {"slug":"Solana","name":"Solana","name_zh":"Solana",
     "desc":"High-performance blockchain with sub-second finality. DeFi ecosystem features Raydium, Marinade Finance, Jito, and Jupiter.",
     "desc_zh":"高性能区块链，亚秒级确认。DeFi生态包含Raydium、Marinade Finance、Jito和Jupiter。"},
    {"slug":"Polygon","name":"Polygon","name_zh":"Polygon",
     "desc":"Popular EVM-compatible sidechain with low transaction costs. Hosts Aave, QuickSwap, and many yield farming opportunities.",
     "desc_zh":"流行的EVM兼容侧链，交易成本低。托管Aave、QuickSwap等众多收益农场。"},
    {"slug":"Avalanche","name":"Avalanche","name_zh":"Avalanche",
     "desc":"Fast smart contract platform with Trader Joe, Benqi, and Platypus Finance driving its DeFi ecosystem.",
     "desc_zh":"快速智能合约平台，Trader Joe、Benqi和Platypus Finance驱动其DeFi生态。"},
    {"slug":"BSC","name":"BNB Chain","name_zh":"币安智能链",
     "desc":"BNB Chain (formerly BSC) offers low fees and fast blocks. PancakeSwap, Venus, and Alpaca Finance are major DeFi protocols here.",
     "desc_zh":"BNB Chain提供低费用和快速区块。PancakeSwap、Venus和Alpaca Finance是主要DeFi协议。"},
    {"slug":"Optimism","name":"Optimism","name_zh":"Optimism",
     "desc":"Ethereum L2 optimistic rollup powering Velodrome, Synthetix, and a growing DeFi ecosystem with OP token incentives.",
     "desc_zh":"以太坊L2乐观rollup，支持Velodrome、Synthetix及不断增长的DeFi生态，带有OP代币激励。"},
    {"slug":"Base","name":"Base","name_zh":"Base",
     "desc":"Coinbase-backed Ethereum L2 with rapidly growing DeFi activity. Aerodrome, Moonwell, and other protocols offer competitive yields.",
     "desc_zh":"Coinbase支持的以太坊L2，DeFi活动快速增长。Aerodrome、Moonwell等协议提供有竞争力的收益。"},
]

DEFI_PROTOCOLS = [
    {"slug":"aave-v3","name":"Aave V3","name_zh":"Aave V3","cat":"Lending","url":"https://aave.com",
     "desc":"The leading decentralized lending protocol. Aave V3 offers supply/borrow pools across multiple chains with efficiency mode and isolation mode for risk management.",
     "desc_zh":"领先的去中心化借贷协议。Aave V3在多条链上提供存借池，具有效率模式和隔离模式进行风险管理。"},
    {"slug":"uniswap-v3","name":"Uniswap V3","name_zh":"Uniswap V3","cat":"DEX","url":"https://uniswap.org",
     "desc":"The most widely used decentralized exchange. Uniswap V3 introduced concentrated liquidity, allowing LPs to earn more fees with less capital.",
     "desc_zh":"最广泛使用的去中心化交易所。Uniswap V3引入集中流动性，让LP以更少资本赚取更多手续费。"},
    {"slug":"curve-dex","name":"Curve Finance","name_zh":"Curve Finance","cat":"DEX","url":"https://curve.fi",
     "desc":"Specialized DEX optimized for stablecoin and pegged asset swaps with minimal slippage. Core infrastructure for DeFi yield generation.",
     "desc_zh":"专注于稳定币和锚定资产交换的DEX，滑点极低。DeFi收益生成的核心基础设施。"},
    {"slug":"lido","name":"Lido","name_zh":"Lido","cat":"Liquid Staking","url":"https://lido.fi",
     "desc":"Largest liquid staking protocol for Ethereum. Stake ETH and receive stETH, which can be used across DeFi while earning staking rewards.",
     "desc_zh":"最大的以太坊流动性质押协议。质押ETH获得stETH，可在DeFi中使用同时赚取质押奖励。"},
    {"slug":"compound-v3","name":"Compound V3","name_zh":"Compound V3","cat":"Lending","url":"https://compound.finance",
     "desc":"Pioneer of DeFi lending. Compound V3 (Comet) features a simplified single-borrowable-asset model for improved risk management.",
     "desc_zh":"DeFi借贷先驱。Compound V3采用简化的单一可借资产模型，改善风险管理。"},
    {"slug":"convex-finance","name":"Convex Finance","name_zh":"Convex Finance","cat":"Yield","url":"https://convexfinance.com",
     "desc":"Boosts Curve LP yields by pooling CRV voting power. Convex is a core yield optimization layer for Curve liquidity providers.",
     "desc_zh":"通过汇集CRV投票权增强Curve LP收益。Convex是Curve流动性提供者的核心收益优化层。"},
    {"slug":"pancakeswap-amm-v3","name":"PancakeSwap V3","name_zh":"PancakeSwap V3","cat":"DEX","url":"https://pancakeswap.finance",
     "desc":"Leading DEX on BNB Chain with concentrated liquidity. Also deployed on Ethereum, Arbitrum, and other chains.",
     "desc_zh":"BNB Chain上领先的DEX，具有集中流动性。也部署在以太坊、Arbitrum等链上。"},
    {"slug":"gmx","name":"GMX","name_zh":"GMX","cat":"Perps DEX","url":"https://gmx.io",
     "desc":"Decentralized perpetual exchange on Arbitrum and Avalanche. GLP liquidity providers earn fees from leverage trading.",
     "desc_zh":"Arbitrum和Avalanche上的去中心化永续交易所。GLP流动性提供者从杠杆交易中赚取手续费。"},
    {"slug":"raydium","name":"Raydium","name_zh":"Raydium","cat":"DEX","url":"https://raydium.io",
     "desc":"Leading AMM on Solana with concentrated liquidity and integration with Serum order book for deep liquidity.",
     "desc_zh":"Solana上领先的AMM，具有集中流动性并与Serum订单簿集成以获得深度流动性。"},
    {"slug":"morpho","name":"Morpho","name_zh":"Morpho","cat":"Lending","url":"https://morpho.org",
     "desc":"Lending protocol that optimizes rates by matching lenders and borrowers peer-to-peer on top of Aave and Compound.",
     "desc_zh":"借贷协议，通过在Aave和Compound上进行点对点匹配来优化利率。"},
    {"slug":"pendle","name":"Pendle","name_zh":"Pendle","cat":"Yield","url":"https://pendle.finance",
     "desc":"Yield tokenization protocol allowing users to trade future yield. Enables fixed-rate strategies and yield speculation.",
     "desc_zh":"收益代币化协议，允许用户交易未来收益。支持固定利率策略和收益投机。"},
    {"slug":"yearn-finance","name":"Yearn Finance","name_zh":"Yearn Finance","cat":"Yield Aggregator","url":"https://yearn.fi",
     "desc":"Automated yield optimization vaults that find and execute the best yield strategies across DeFi protocols.",
     "desc_zh":"自动化收益优化金库，在DeFi协议中寻找并执行最佳收益策略。"},
    {"slug":"balancer-v2","name":"Balancer V2","name_zh":"Balancer V2","cat":"DEX","url":"https://balancer.fi",
     "desc":"Flexible DEX supporting weighted pools, stable pools, and boosted pools. Key infrastructure for portfolio-like liquidity positions.",
     "desc_zh":"灵活的DEX，支持加权池、稳定池和增强池。类似投资组合的流动性头寸关键基础设施。"},
    {"slug":"maker","name":"Maker (Sky)","name_zh":"Maker (Sky)","cat":"CDP","url":"https://makerdao.com",
     "desc":"Creator of DAI stablecoin. MakerDAO allows users to mint DAI by depositing collateral, with the DAI Savings Rate (DSR) offering yield.",
     "desc_zh":"DAI稳定币的创造者。MakerDAO允许用户存入抵押品铸造DAI，DAI储蓄率提供收益。"},
    {"slug":"rocket-pool","name":"Rocket Pool","name_zh":"Rocket Pool","cat":"Liquid Staking","url":"https://rocketpool.net",
     "desc":"Decentralized Ethereum staking protocol. Stake any amount of ETH and receive rETH, a liquid staking token.",
     "desc_zh":"去中心化以太坊质押协议。质押任意数量ETH获得rETH流动性质押代币。"},
]

DEFI_GUIDES = [
    {"slug":"liquidity-pools","title":"What Are Liquidity Pools?","title_zh":"什么是流动性池？",
     "desc":"Learn how liquidity pools work, how LPs earn fees, and the mechanics behind automated market makers (AMMs).",
     "desc_zh":"了解流动性池的工作原理，LP如何赚取手续费，以及自动做市商(AMM)背后的机制。",
     "icon":"💧"},
    {"slug":"impermanent-loss","title":"Understanding Impermanent Loss","title_zh":"理解无常损失",
     "desc":"A complete guide to impermanent loss: what it is, when it occurs, how to calculate it, and strategies to minimize its impact.",
     "desc_zh":"无常损失完全指南：什么是无常损失，何时发生，如何计算，以及减少其影响的策略。",
     "icon":"📉"},
    {"slug":"yield-farming","title":"Yield Farming Strategies","title_zh":"收益农场策略",
     "desc":"Explore yield farming strategies from conservative stablecoin pools to aggressive leveraged farming. Risk assessment and optimization tips.",
     "desc_zh":"探索从保守的稳定币池到激进的杠杆农场的收益策略。风险评估和优化技巧。",
     "icon":"🌾"},
    {"slug":"stablecoin-pools","title":"Stablecoin Pool Guide","title_zh":"稳定币池指南",
     "desc":"Why stablecoin pools are popular for risk-averse yield seekers. Compare returns across Curve, Aave, and other platforms.",
     "desc_zh":"为什么稳定币池受到风险厌恶型收益寻求者的欢迎。比较Curve、Aave等平台的回报。",
     "icon":"🛡️"},
    {"slug":"how-to-provide-liquidity","title":"How to Provide Liquidity (Step-by-Step)","title_zh":"如何提供流动性（图文教程）",
     "desc":"A complete visual step-by-step guide: from setting up a wallet to earning your first LP fees. Covers both passive lending and active concentrated liquidity.",
     "desc_zh":"完整图文教程：从设置钱包到赚取第一笔LP手续费。涵盖被动借贷和主动集中流动性两种方式。",
     "icon":"📋"},
]


# ============================================================
# DEFI GENERATOR FUNCTIONS
# ============================================================

def defi_head(title, desc, path, lang='en'):
    """Extended head with DeFi CSS"""
    h = head(title, desc, path, lang)
    h += f'<style>{DEFI_CSS}</style>'
    return h

def defi_filters(lang='en'):
    is_zh = lang=='zh'
    return f'''<div class="df-filters">
<select class="df-sel" id="df-chain"><option value="">{"所有链" if is_zh else "All Chains"}</option></select>
<select class="df-sel" id="df-proto"><option value="">{"所有协议" if is_zh else "All Protocols"}</option></select>
<select class="df-sel" id="df-tvl">
<option value="100000">TVL &gt; $100K</option>
<option value="1000000">TVL &gt; $1M</option>
<option value="10000000" selected>TVL &gt; $10M</option>
<option value="100000000">TVL &gt; $100M</option>
<option value="0">{"全部" if is_zh else "All TVL"}</option>
</select>
<select class="df-sel" id="df-ptype">
<option value="">{"全部类型" if is_zh else "All Types"}</option>
<option value="passive">{"被动收益" if is_zh else "Passive (No Management)"}</option>
<option value="active">{"主动管理" if is_zh else "Active (Concentrated LP)"}</option>
</select>
<input type="text" class="df-search" id="df-search" placeholder="{"搜索池名/代币..." if is_zh else "Search pool/token..."}">
<label class="df-tog"><input type="checkbox" id="df-stable"> {"仅稳定币" if is_zh else "Stablecoins"}</label>
<label class="df-tog"><input type="checkbox" id="df-reliable"> {"仅可靠" if is_zh else "Reliable Only"}</label>
</div>'''

def defi_table(lang='en'):
    is_zh = lang=='zh'
    return f'''<div class="tw"><table class="df-table"><thead><tr>
<th data-sort="symbol">{"代币对" if is_zh else "Pool"}<span class="sort-arrow"></span></th>
<th data-sort="project">{"协议" if is_zh else "Protocol"}<span class="sort-arrow"></span></th>
<th data-sort="chain">{"链" if is_zh else "Chain"}<span class="sort-arrow"></span></th>
<th data-sort="apy" class="df-sorted">APY <span class="sort-arrow">↓</span></th>
<th data-sort="tvlUsd">TVL<span class="sort-arrow"></span></th>
<th>{"可靠性" if is_zh else "Score"}</th>
<th style="width:40px">{"对比" if is_zh else "Cmp"}</th>
</tr></thead><tbody id="df-tbody"></tbody></table></div>
<div id="df-pag" class="df-pag"></div>'''

def defi_modal():
    return '<div class="df-modal-overlay" id="df-modal-overlay"><div class="df-modal" id="df-modal"></div></div><div class="df-compare-bar" id="df-compare-bar"></div>'

def defi_cta(lang='en'):
    # exchange sign-up links removed 2026-12: placeholder referral codes, not ours
    return ''

def defi_disclaimer(lang='en'):
    is_zh = lang=='zh'
    return f'''<div class="disc" style="margin-top:32px"><div style="display:flex;gap:14px"><div style="font-size:24px;flex-shrink:0">⚠️</div><div>
<h3>{"DeFi风险提示" if is_zh else "DeFi Risk Disclaimer"}</h3>
<p>{"流动性池和DeFi协议涉及重大风险，包括智能合约漏洞、无常损失、价格波动和协议风险。" if is_zh else "Liquidity pools and DeFi protocols carry significant risks including smart contract vulnerabilities, impermanent loss, price volatility, and protocol risk."}</p>
<p>{"APY数据来自DeFiLlama，仅供参考。过去的收益不代表未来表现。请自行研究(DYOR)并仅投资您能承受损失的金额。" if is_zh else "APY data sourced from DeFiLlama for reference only. Past yields do not indicate future performance. Always DYOR and only invest what you can afford to lose."}</p>
</div></div></div>'''

def gen_defi_dashboard(lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    path = f"{prefix}/defi/"
    title = "DeFi收益仪表盘 - 实时APY与TVL数据 | ZX Capital" if is_zh else "DeFi Yield Dashboard - Live APY & TVL Data | ZX Capital"
    desc = "实时追踪10000+流动性池APY和TVL数据。" if is_zh else "Track APY and TVL across 10,000+ liquidity pools in real-time. Filter by chain, protocol, and reliability."

    h = defi_head(title, desc, path, lang)
    h += nav(lang)
    h += f'''<section class="sec" style="max-width:1200px">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <span style="color:var(--t)">DeFi</span></div>'''
    h += breadcrumb_json([("首页" if is_zh else "Home", f"{prefix}/"), ("DeFi", None)], lang)

    # Ad slot top

    h += f'''<h1 style="font-size:36px;font-weight:700;margin-bottom:8px">{"DeFi 收益仪表盘" if is_zh else "DeFi Yield Dashboard"}</h1>
<p class="sub" style="max-width:600px">{"实时追踪流动性池APY，筛选可靠协议，比较最佳收益机会" if is_zh else "Track live APY across liquidity pools. Filter by reliability. Compare the best yield opportunities."}</p>'''

    # Stats
    h += f'''<div class="df-stats" id="df-stats">
<div class="df-stat"><div class="df-stat-l">{"总TVL" if is_zh else "Total TVL"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"平均APY" if is_zh else "Avg APY"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"最高APY" if is_zh else "Top APY"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"池数量" if is_zh else "Pool Count"}</div><div class="df-stat-v">-</div></div>
</div>'''

    h += defi_filters(lang)
    h += '<div id="df-app">'
    h += defi_table(lang)
    h += '</div>'

    # CTA
    h += defi_cta(lang)

    # Ad slot mid

    # Quick links
    h += f'<div style="margin-bottom:32px"><h2 style="font-size:22px;margin-bottom:16px">{"按链浏览" if is_zh else "Browse by Chain"}</h2><div class="df-chain-grid">'
    for ch in DEFI_CHAINS:
        cn = ch['name_zh'] if is_zh else ch['name']
        h += f'<a href="{prefix}/defi/chain/{ch["slug"].lower()}.html" class="card" style="text-decoration:none"><h3 style="font-size:16px;font-weight:700;margin-bottom:6px">{cn}</h3><p style="font-size:12px;color:var(--td);line-height:1.5">{(ch["desc_zh"] if is_zh else ch["desc"])[:80]}...</p></a>'
    h += '</div></div>'

    h += f'<div style="margin-bottom:32px"><h2 style="font-size:22px;margin-bottom:16px">{"按协议浏览" if is_zh else "Browse by Protocol"}</h2><div class="df-chain-grid">'
    for pr in DEFI_PROTOCOLS[:8]:
        pn = pr['name_zh'] if is_zh else pr['name']
        h += f'<a href="{prefix}/defi/protocol/{pr["slug"]}.html" class="card" style="text-decoration:none"><div style="display:flex;justify-content:space-between;align-items:start"><h3 style="font-size:16px;font-weight:700">{pn}</h3><span class="tag" style="font-size:10px">{pr["cat"]}</span></div><p style="font-size:12px;color:var(--td);line-height:1.5;margin-top:6px">{(pr["desc_zh"] if is_zh else pr["desc"])[:80]}...</p></a>'
    h += f'</div><div style="margin-top:12px;text-align:center"><a href="{prefix}/defi/protocol/" class="bo" style="padding:10px 24px;font-size:13px">{"查看全部协议 →" if is_zh else "View All Protocols →"}</a></div></div>'

    # Guides
    h += f'<div style="margin-bottom:32px"><h2 style="font-size:22px;margin-bottom:16px">{"DeFi学习指南" if is_zh else "DeFi Learning Guides"}</h2><div class="df-guide-grid">'
    for g in DEFI_GUIDES:
        gt = g['title_zh'] if is_zh else g['title']
        gd = g['desc_zh'] if is_zh else g['desc']
        h += f'<a href="{prefix}/defi/guide/{g["slug"]}.html" class="card" style="text-decoration:none"><div style="font-size:28px;margin-bottom:10px">{g["icon"]}</div><h3 style="font-size:16px;font-weight:700;margin-bottom:6px">{gt}</h3><p style="font-size:12px;color:var(--td);line-height:1.5">{gd}</p></a>'
    h += '</div></div>'

    h += defi_disclaimer(lang)
    h += '</section>'
    h += defi_modal()
    h += footer(lang)

    # Structured data
    ld = {"@context":"https://schema.org","@type":"WebApplication","name":"DeFi Yield Dashboard","url":f"{DOMAIN}/defi/","description":"Track APY across 10,000+ DeFi liquidity pools","applicationCategory":"FinanceApplication","operatingSystem":"Web"}
    h += f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    h += f'<script>{DEFI_JS}</script>'
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}defi/index.html", h)

def gen_defi_chain_index(lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    path = f"{prefix}/defi/chain/"
    title = "DeFi各链收益概览 | ZX Capital" if is_zh else "DeFi Yields by Chain | ZX Capital"
    desc = "浏览各区块链的DeFi流动性池收益" if is_zh else "Browse DeFi liquidity pool yields across all major blockchains"

    h = defi_head(title, desc, path, lang)
    h += nav(lang)
    h += f'<section class="sec">'
    h += f'<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/defi/">DeFi</a> <span>/</span> <span style="color:var(--t)">{"链" if is_zh else "Chains"}</span></div>'
    h += breadcrumb_json([("首页" if is_zh else "Home", f"{prefix}/"), ("DeFi", f"{prefix}/defi/"), ("链" if is_zh else "Chains", None)], lang)
    h += f'<h1 style="font-size:32px;font-weight:700;margin-bottom:8px">{"DeFi各链概览" if is_zh else "DeFi by Chain"}</h1>'
    h += f'<p class="sub">{"选择区块链查看对应的流动性池和收益数据" if is_zh else "Select a blockchain to view its liquidity pools and yield data"}</p>'
    h += '<div class="g2">'
    for ch in DEFI_CHAINS:
        cn = ch['name_zh'] if is_zh else ch['name']
        cd = ch['desc_zh'] if is_zh else ch['desc']
        h += f'<a href="{prefix}/defi/chain/{ch["slug"].lower()}.html" class="card" style="text-decoration:none"><h3 style="font-size:18px;font-weight:700;margin-bottom:8px">{cn}</h3><p style="font-size:13px;color:var(--td);line-height:1.6">{cd}</p></a>'
    h += '</div></section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}defi/chain/index.html", h)

def gen_defi_chain_page(chain, lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    slug = chain['slug'].lower()
    cn = chain['name_zh'] if is_zh else chain['name']
    cd = chain['desc_zh'] if is_zh else chain['desc']
    path = f"{prefix}/defi/chain/{slug}.html"
    title = f"{cn} DeFi收益 - 最佳流动性池 | ZX Capital" if is_zh else f"{chain['name']} DeFi Pools - Best APY Opportunities | ZX Capital"
    desc = f"{cn}上的DeFi流动性池和收益数据。" if is_zh else f"Track the best DeFi yields on {chain['name']}. Live APY and TVL data for all {chain['name']} liquidity pools."

    h = defi_head(title, desc, path, lang)
    h += nav(lang)
    h += f'''<section class="sec" style="max-width:1200px">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/defi/">DeFi</a> <span>/</span> <a href="{prefix}/defi/chain/">{"链" if is_zh else "Chains"}</a> <span>/</span> <span style="color:var(--t)">{cn}</span></div>'''
    h += breadcrumb_json([("首页" if is_zh else "Home", f"{prefix}/"), ("DeFi", f"{prefix}/defi/"), ("链" if is_zh else "Chains", f"{prefix}/defi/chain/"), (cn, None)], lang)

    h += f'<h1 style="font-size:32px;font-weight:700;margin-bottom:8px">{cn} DeFi {"收益" if is_zh else "Yields"}</h1>'
    h += f'<div class="card" style="margin-bottom:24px"><p style="color:var(--tm);font-size:14px;line-height:1.7">{cd}</p></div>'

    h += f'''<div class="df-stats" id="df-stats">
<div class="df-stat"><div class="df-stat-l">{"总TVL" if is_zh else "Total TVL"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"平均APY" if is_zh else "Avg APY"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"最高APY" if is_zh else "Top APY"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"池数量" if is_zh else "Pool Count"}</div><div class="df-stat-v">-</div></div>
</div>'''

    h += defi_filters(lang)
    h += f'<div id="df-app" data-chain="{chain["slug"]}">'
    h += defi_table(lang)
    h += '</div>'
    h += defi_cta(lang)
    h += defi_disclaimer(lang)
    h += '</section>'
    h += defi_modal()
    h += footer(lang)
    h += f'<script>{DEFI_JS}</script>'
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}defi/chain/{slug}.html", h)

def gen_defi_protocol_index(lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    path = f"{prefix}/defi/protocol/"
    title = "DeFi协议收益概览 | ZX Capital" if is_zh else "DeFi Yields by Protocol | ZX Capital"
    desc = "浏览各DeFi协议的流动性池收益" if is_zh else "Browse liquidity pool yields across major DeFi protocols"

    h = defi_head(title, desc, path, lang)
    h += nav(lang)
    h += f'<section class="sec">'
    h += f'<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/defi/">DeFi</a> <span>/</span> <span style="color:var(--t)">{"协议" if is_zh else "Protocols"}</span></div>'
    h += breadcrumb_json([("首页" if is_zh else "Home", f"{prefix}/"), ("DeFi", f"{prefix}/defi/"), ("协议" if is_zh else "Protocols", None)], lang)
    h += f'<h1 style="font-size:32px;font-weight:700;margin-bottom:8px">{"DeFi协议概览" if is_zh else "DeFi Protocols"}</h1>'
    h += f'<p class="sub">{"选择协议查看对应的流动性池和收益数据" if is_zh else "Select a protocol to view its liquidity pools and yield data"}</p>'
    h += '<div class="g2">'
    for pr in DEFI_PROTOCOLS:
        pname = pr['name_zh'] if is_zh else pr['name']
        pd = pr['desc_zh'] if is_zh else pr['desc']
        h += f'<a href="{prefix}/defi/protocol/{pr["slug"]}.html" class="card" style="text-decoration:none"><div style="display:flex;justify-content:space-between;align-items:start;margin-bottom:8px"><h3 style="font-size:18px;font-weight:700">{pname}</h3><span class="tag" style="font-size:10px">{pr["cat"]}</span></div><p style="font-size:13px;color:var(--td);line-height:1.6">{pd}</p></a>'
    h += '</div></section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}defi/protocol/index.html", h)

def gen_defi_protocol_page(proto, lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    pname = proto['name_zh'] if is_zh else proto['name']
    pd = proto['desc_zh'] if is_zh else proto['desc']
    path = f"{prefix}/defi/protocol/{proto['slug']}.html"
    title = f"{pname} 收益 - APY与TVL数据 | ZX Capital" if is_zh else f"{proto['name']} Pools - APY, TVL & Yield Data | ZX Capital"
    desc = f"{pname}流动性池数据。" if is_zh else f"Track all {proto['name']} liquidity pools with live APY and TVL data."

    h = defi_head(title, desc, path, lang)
    h += nav(lang)
    h += f'''<section class="sec" style="max-width:1200px">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/defi/">DeFi</a> <span>/</span> <a href="{prefix}/defi/protocol/">{"协议" if is_zh else "Protocols"}</a> <span>/</span> <span style="color:var(--t)">{pname}</span></div>'''
    h += breadcrumb_json([("首页" if is_zh else "Home", f"{prefix}/"), ("DeFi", f"{prefix}/defi/"), ("协议" if is_zh else "Protocols", f"{prefix}/defi/protocol/"), (pname, None)], lang)

    h += f'<div style="display:flex;align-items:center;gap:16px;margin-bottom:20px"><div><h1 style="font-size:32px;font-weight:700">{pname}</h1><div style="display:flex;gap:10px;align-items:center;margin-top:4px"><span class="tag">{proto["cat"]}</span><a href="{proto["url"]}" target="_blank" rel="nofollow" style="font-size:12px;color:var(--g)">{"访问官网 →" if is_zh else "Visit Protocol →"}</a></div></div></div>'
    h += f'<div class="card" style="margin-bottom:24px"><p style="color:var(--tm);font-size:14px;line-height:1.7">{pd}</p></div>'

    h += f'''<div class="df-stats" id="df-stats">
<div class="df-stat"><div class="df-stat-l">{"总TVL" if is_zh else "Total TVL"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"平均APY" if is_zh else "Avg APY"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"最高APY" if is_zh else "Top APY"}</div><div class="df-stat-v">-</div></div>
<div class="df-stat"><div class="df-stat-l">{"池数量" if is_zh else "Pool Count"}</div><div class="df-stat-v">-</div></div>
</div>'''

    h += defi_filters(lang)
    h += f'<div id="df-app" data-protocol="{proto["slug"]}">'
    h += defi_table(lang)
    h += '</div>'
    h += defi_cta(lang)
    h += defi_disclaimer(lang)
    h += '</section>'
    h += defi_modal()
    h += footer(lang)
    h += f'<script>{DEFI_JS}</script>'
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}defi/protocol/{proto["slug"]}.html", h)

def gen_defi_guide_index(lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    path = f"{prefix}/defi/guide/"
    title = "DeFi学习指南 | ZX Capital" if is_zh else "DeFi Learning Guides | ZX Capital"
    desc = "学习DeFi流动性池、无常损失和收益策略" if is_zh else "Learn about DeFi liquidity pools, impermanent loss, yield farming strategies, and more"

    h = defi_head(title, desc, path, lang)
    h += nav(lang)
    h += f'<section class="sec">'
    h += f'<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/defi/">DeFi</a> <span>/</span> <span style="color:var(--t)">{"指南" if is_zh else "Guides"}</span></div>'
    h += breadcrumb_json([("首页" if is_zh else "Home", f"{prefix}/"), ("DeFi", f"{prefix}/defi/"), ("指南" if is_zh else "Guides", None)], lang)
    h += f'<h1 style="font-size:32px;font-weight:700;margin-bottom:8px">{"DeFi学习指南" if is_zh else "DeFi Learning Guides"}</h1>'
    h += f'<p class="sub">{"深入了解DeFi协议和流动性池策略" if is_zh else "Deep dive into DeFi protocols and liquidity pool strategies"}</p>'
    h += '<div class="df-guide-grid">'
    for g in DEFI_GUIDES:
        gt = g['title_zh'] if is_zh else g['title']
        gd = g['desc_zh'] if is_zh else g['desc']
        h += f'<a href="{prefix}/defi/guide/{g["slug"]}.html" class="card" style="text-decoration:none"><div style="font-size:36px;margin-bottom:12px">{g["icon"]}</div><h3 style="font-size:18px;font-weight:700;margin-bottom:8px">{gt}</h3><p style="font-size:13px;color:var(--td);line-height:1.6">{gd}</p></a>'
    h += '</div></section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}defi/guide/index.html", h)

GUIDE_CONTENT = {
    "liquidity-pools": {
        "en": """<h2>What Are Liquidity Pools?</h2>
<p>Liquidity pools are smart contracts that hold pairs of tokens, enabling decentralized trading without traditional order books. They are the backbone of DeFi, powering decentralized exchanges (DEXs) like Uniswap, Curve, and Balancer.</p>
<h3>How Do They Work?</h3>
<p>When you provide liquidity, you deposit equal value of two tokens into a pool. For example, in an ETH/USDC pool, you might deposit $500 worth of ETH and $500 of USDC. Traders can swap between these tokens, and the pool uses a mathematical formula (like x*y=k) to determine prices.</p>
<h3>How Do LPs Earn Money?</h3>
<p>Liquidity providers (LPs) earn money in several ways:</p>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">Trading Fees:</strong> Every swap pays a fee (typically 0.3%) distributed to LPs proportional to their share of the pool.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Reward Tokens:</strong> Many protocols incentivize LPs with additional token rewards (liquidity mining).</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Yield Farming:</strong> LP tokens can be staked in other protocols for additional yield.</li>
</ul>
<h3>Key Metrics to Watch</h3>
<p>When evaluating a pool, pay attention to:</p>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">APY (Annual Percentage Yield):</strong> Your expected annual return.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">TVL (Total Value Locked):</strong> How much capital is in the pool. Higher TVL generally means more stability.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Volume:</strong> Higher trading volume means more fee revenue for LPs.</li>
</ul>""",
        "zh": """<h2>什么是流动性池？</h2>
<p>流动性池是持有代币对的智能合约，实现无需传统订单簿的去中心化交易。它们是DeFi的基础设施，支撑着Uniswap、Curve和Balancer等去中心化交易所（DEX）。</p>
<h3>它们如何运作？</h3>
<p>当你提供流动性时，你需要将等值的两种代币存入池中。例如，在ETH/USDC池中，你可能存入价值500美元的ETH和500美元的USDC。交易者可以在这些代币之间兑换，池子使用数学公式（如x*y=k）来确定价格。</p>
<h3>LP如何赚钱？</h3>
<p>流动性提供者（LP）通过以下方式赚取收益：</p>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">交易手续费：</strong>每笔交换支付手续费（通常0.3%），按LP份额比例分配。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">奖励代币：</strong>许多协议用额外的代币奖励激励LP（流动性挖矿）。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">收益农场：</strong>LP代币可以在其他协议中质押以获得额外收益。</li>
</ul>
<h3>需要关注的关键指标</h3>
<p>评估池子时，请注意：</p>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">APY（年化收益率）：</strong>你的预期年回报率。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">TVL（总锁仓量）：</strong>池中有多少资金。更高的TVL通常意味着更稳定。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">交易量：</strong>更高的交易量意味着LP获得更多手续费收入。</li>
</ul>"""
    },
    "impermanent-loss": {
        "en": """<h2>Understanding Impermanent Loss</h2>
<p>Impermanent loss (IL) is the difference between holding tokens in a liquidity pool versus simply holding them in your wallet. It occurs when the price ratio of pooled tokens changes from when you deposited them.</p>
<h3>How Does It Happen?</h3>
<p>AMMs rebalance your position as prices change. If ETH rises 100%, an ETH/USDC LP position gains less than simply holding ETH, because the pool automatically sells ETH as it rises. The "loss" is "impermanent" because it reverses if prices return to the original ratio.</p>
<h3>IL by Price Change</h3>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:16px 0">
<div class="met"><div class="met-l">25% change</div><div class="met-v neg">-0.6%</div></div>
<div class="met"><div class="met-l">50% change</div><div class="met-v neg">-2.0%</div></div>
<div class="met"><div class="met-l">100% change</div><div class="met-v neg">-5.7%</div></div>
<div class="met"><div class="met-l">200% change</div><div class="met-v neg">-13.4%</div></div>
</div>
<h3>How to Minimize IL</h3>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">Stablecoin Pairs:</strong> Pools with correlated assets (USDC/USDT) have minimal IL.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">High Fee Pools:</strong> Trading fees can offset IL if volume is sufficient.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Concentrated Liquidity:</strong> Narrower ranges earn more fees but amplify IL.</li>
</ul>""",
        "zh": """<h2>理解无常损失</h2>
<p>无常损失（IL）是指将代币放在流动性池中与简单持有代币之间的价值差异。当池中代币的价格比率相对于你存入时发生变化时，就会产生无常损失。</p>
<h3>它是如何发生的？</h3>
<p>AMM在价格变化时会重新平衡你的头寸。如果ETH上涨100%，ETH/USDC LP头寸的收益少于简单持有ETH，因为池子在ETH上涨时自动卖出ETH。这种"损失"是"无常的"，因为如果价格回到原始比率，损失就会消失。</p>
<h3>不同价格变化下的IL</h3>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:16px 0">
<div class="met"><div class="met-l">25%变化</div><div class="met-v neg">-0.6%</div></div>
<div class="met"><div class="met-l">50%变化</div><div class="met-v neg">-2.0%</div></div>
<div class="met"><div class="met-l">100%变化</div><div class="met-v neg">-5.7%</div></div>
<div class="met"><div class="met-l">200%变化</div><div class="met-v neg">-13.4%</div></div>
</div>
<h3>如何减少无常损失</h3>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">稳定币对：</strong>相关资产池（如USDC/USDT）的无常损失极小。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">高手续费池：</strong>如果交易量足够，手续费可以抵消无常损失。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">集中流动性：</strong>更窄的范围赚取更多手续费，但会放大无常损失。</li>
</ul>"""
    },
    "yield-farming": {
        "en": """<h2>Yield Farming Strategies</h2>
<p>Yield farming is the practice of maximizing returns by moving assets between DeFi protocols to capture the best yields. From conservative to aggressive, there's a strategy for every risk appetite.</p>
<h3>Conservative: Stablecoin Lending</h3>
<p>Supply stablecoins (USDC, USDT, DAI) to lending protocols like Aave or Compound. Typical APY: 2-8%. Low risk, no impermanent loss.</p>
<h3>Moderate: Blue-Chip LP</h3>
<p>Provide liquidity in established pools like ETH/USDC on Uniswap or Curve. Typical APY: 5-20%. Moderate risk from IL, but offset by reliable fee generation.</p>
<h3>Aggressive: Leveraged Farming</h3>
<p>Use lending protocols to borrow assets and multiply your LP position. Higher yields but amplified risk from IL, liquidation, and smart contract exposure.</p>
<h3>Risk Management Tips</h3>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">Diversify:</strong> Spread across multiple pools and protocols.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Check Audits:</strong> Only use protocols with completed security audits.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Monitor APY:</strong> Yields change rapidly. What was 50% today may be 5% tomorrow.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Use Our Dashboard:</strong> Track pools in real-time to make informed decisions.</li>
</ul>""",
        "zh": """<h2>收益农场策略</h2>
<p>收益农场是通过在DeFi协议之间转移资产来最大化回报的做法。从保守到激进，每种风险偏好都有对应的策略。</p>
<h3>保守型：稳定币借贷</h3>
<p>将稳定币（USDC、USDT、DAI）存入Aave或Compound等借贷协议。典型APY：2-8%。低风险，无无常损失。</p>
<h3>中等型：蓝筹LP</h3>
<p>在Uniswap或Curve上的成熟池（如ETH/USDC）提供流动性。典型APY：5-20%。来自无常损失的中等风险，但被可靠的手续费收入抵消。</p>
<h3>激进型：杠杆农场</h3>
<p>使用借贷协议借入资产并放大你的LP头寸。更高的收益，但来自无常损失、清算和智能合约风险也被放大。</p>
<h3>风险管理建议</h3>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">分散投资：</strong>分散到多个池和协议中。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">检查审计：</strong>只使用已完成安全审计的协议。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">监控APY：</strong>收益变化很快，今天50%的APY明天可能只有5%。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">使用我们的仪表盘：</strong>实时追踪池数据做出明智决策。</li>
</ul>"""
    },
    "stablecoin-pools": {
        "en": """<h2>Stablecoin Pool Guide</h2>
<p>Stablecoin pools are among the safest yield opportunities in DeFi. By pairing stablecoins (USDC, USDT, DAI, FRAX), you minimize impermanent loss while earning trading fees and protocol incentives.</p>
<h3>Why Stablecoin Pools?</h3>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">Near-Zero IL:</strong> Since both tokens maintain ~$1, price divergence is minimal.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">Predictable Returns:</strong> APY is more stable compared to volatile asset pools.</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">High Demand:</strong> Stablecoin swaps are among the most common DeFi transactions.</li>
</ul>
<h3>Top Platforms for Stablecoin Yields</h3>
<p><strong>Curve Finance</strong> is the dominant platform for stablecoin pools, offering the deepest liquidity and lowest slippage. Additional CRV and CVX rewards boost yields significantly.</p>
<p><strong>Aave</strong> and <strong>Compound</strong> offer single-sided stablecoin lending, eliminating IL entirely. Simply deposit and earn interest from borrowers.</p>
<h3>Risks to Consider</h3>
<p>Even stablecoin pools carry risks: depeg events (as seen with UST), smart contract bugs, and regulatory changes affecting stablecoin issuers. Always diversify across multiple stablecoins and protocols.</p>""",
        "zh": """<h2>稳定币池指南</h2>
<p>稳定币池是DeFi中最安全的收益机会之一。通过配对稳定币（USDC、USDT、DAI、FRAX），你可以最大限度地减少无常损失，同时赚取交易费和协议激励。</p>
<h3>为什么选择稳定币池？</h3>
<ul style="margin:12px 0;padding-left:24px;color:var(--tm)">
<li style="margin-bottom:8px"><strong style="color:var(--t)">接近零的IL：</strong>由于两种代币都维持在约1美元，价格偏离极小。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">可预测的回报：</strong>APY比波动性资产池更稳定。</li>
<li style="margin-bottom:8px"><strong style="color:var(--t)">高需求：</strong>稳定币交换是最常见的DeFi交易之一。</li>
</ul>
<h3>稳定币收益顶级平台</h3>
<p><strong>Curve Finance</strong>是稳定币池的主导平台，提供最深的流动性和最低的滑点。额外的CRV和CVX奖励显著提升收益。</p>
<p><strong>Aave</strong>和<strong>Compound</strong>提供单边稳定币借贷，完全消除无常损失。只需存入即可从借款人那里赚取利息。</p>
<h3>需要考虑的风险</h3>
<p>即使是稳定币池也有风险：脱锚事件（如UST）、智能合约漏洞以及影响稳定币发行方的监管变化。始终在多种稳定币和协议之间分散投资。</p>"""
    },
    "how-to-provide-liquidity": {
        "en": """<h2>How to Provide Liquidity & Earn Yield</h2>
<p>This guide walks you through every step — from zero to earning your first DeFi yield. We cover two paths: <strong>Path A (Passive/Easy)</strong> for beginners and <strong>Path B (Active/Advanced)</strong> for higher returns.</p>

<div style="background:rgba(0,220,130,.06);border:1px solid rgba(0,220,130,.2);border-radius:12px;padding:24px;margin:20px 0">
<h3 style="color:var(--g);margin-bottom:12px">Your Earnings Explained</h3>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div class="met"><div class="met-l">What You Earn</div><div class="met-v" style="font-size:16px">Trading fees (WETH + USDC) or Interest (USDC)</div></div>
<div class="met"><div class="met-l">Paid In</div><div class="met-v" style="font-size:16px">Same tokens you deposited</div></div>
<div class="met"><div class="met-l">Where It Goes</div><div class="met-v" style="font-size:16px">Auto-accumulates in your position</div></div>
<div class="met"><div class="met-l">How to Collect</div><div class="met-v" style="font-size:16px">"Collect Fees" or "Withdraw" button</div></div>
</div>
</div>

<h2 style="margin-top:36px">Step 0: Prerequisites</h2>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,var(--g),var(--gd));display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--bg);font-size:18px;flex-shrink:0">1</div>
<div>
<h3 style="margin-bottom:6px">Install MetaMask Wallet</h3>
<p style="color:var(--tm)">Go to <strong>metamask.io</strong> → Download browser extension → Create a new wallet → <span style="color:var(--r);font-weight:700">Write down your seed phrase on paper (NEVER share it!)</span></p>
<div class="met" style="margin-top:8px;border-left:3px solid var(--g)"><div class="met-l">What is MetaMask?</div><div style="font-size:13px;color:var(--tm)">A browser wallet that lets you interact with DeFi. Think of it as your "DeFi bank account". Your crypto keys stay on your device.</div></div>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,var(--g),var(--gd));display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--bg);font-size:18px;flex-shrink:0">2</div>
<div>
<h3 style="margin-bottom:6px">Get Funds on the Right Chain</h3>
<p style="color:var(--tm)">Buy ETH or USDC on an exchange (Coinbase, Binance) → Withdraw to your MetaMask wallet address → Make sure you pick the correct network (e.g. Base, Ethereum, Arbitrum).</p>
<div class="met" style="margin-top:8px;border-left:3px solid var(--amb)"><div class="met-l">Important</div><div style="font-size:13px;color:var(--tm)">Always start with a small amount ($50-100) to learn the process. You need a small amount of ETH on every chain for gas fees (transaction costs).</div></div>
</div>
</div>

<div style="background:var(--card);border:1px solid var(--bdr);border-radius:14px;padding:28px;margin:32px 0">
<h2 style="font-size:22px;margin-bottom:4px;color:var(--g)">Choose Your Path</h2>
<p style="color:var(--td);margin-bottom:20px">Pick based on your experience and how much time you want to spend</p>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div style="background:var(--bg);border:1px solid rgba(59,130,246,.3);border-radius:12px;padding:20px">
<div style="font-size:28px;margin-bottom:8px">🛡️</div>
<h3 style="color:#3b82f6;margin-bottom:8px">Path A: Passive Lending</h3>
<p style="font-size:13px;color:var(--tm);margin-bottom:12px">Deposit one token, earn interest. No management needed.</p>
<div style="font-size:12px;color:var(--td)">
<div>✅ No impermanent loss</div>
<div>✅ Set and forget</div>
<div>✅ APY: 2-10%</div>
<div>✅ Best for beginners</div>
</div>
</div>
<div style="background:var(--bg);border:1px solid rgba(168,85,247,.3);border-radius:12px;padding:20px">
<div style="font-size:28px;margin-bottom:8px">⚡</div>
<h3 style="color:#a855f7;margin-bottom:8px">Path B: Concentrated LP</h3>
<p style="font-size:13px;color:var(--tm);margin-bottom:12px">Provide two tokens in a price range. Higher yield, more work.</p>
<div style="font-size:12px;color:var(--td)">
<div>⚠️ Impermanent loss risk</div>
<div>⚠️ Need to monitor & adjust</div>
<div>✅ APY: 20-100%+</div>
<div>✅ For experienced users</div>
</div>
</div>
</div>
</div>

<h2 style="margin-top:36px;color:#3b82f6">Path A: Passive Lending (Aave)</h2>
<p>The easiest way to earn DeFi yield. Deposit USDC on Aave, earn interest from borrowers. Zero management.</p>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A1</div>
<div>
<h3 style="margin-bottom:6px">Go to Aave</h3>
<p style="color:var(--tm)">Open <strong>app.aave.com</strong> → Click <strong>"Connect Wallet"</strong> (top right) → Select MetaMask → Approve the connection in MetaMask popup.</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A2</div>
<div>
<h3 style="margin-bottom:6px">Choose Network & Asset</h3>
<p style="color:var(--tm)">Select a network from the top bar (Ethereum, Arbitrum, Base, etc.) → Find <strong>USDC</strong> in the asset list → Check the <strong>"Supply APY"</strong> column — this is what you'll earn.</p>
<div class="met" style="margin-top:8px;border-left:3px solid #3b82f6"><div class="met-l">Tip</div><div style="font-size:13px;color:var(--tm)">Arbitrum and Base have lower gas fees than Ethereum mainnet. Same APY, cheaper to use.</div></div>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A3</div>
<div>
<h3 style="margin-bottom:6px">Supply (Deposit)</h3>
<p style="color:var(--tm)">Click <strong>"Supply"</strong> next to USDC → Enter the amount → Click <strong>"Approve USDC"</strong> (first time only, lets Aave access your tokens) → Confirm in MetaMask → Then click <strong>"Supply USDC"</strong> → Confirm again in MetaMask.</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A4</div>
<div>
<h3 style="margin-bottom:6px">Done! Watch Your Balance Grow</h3>
<p style="color:var(--tm)">Your dashboard now shows your deposit. The balance <strong>increases every second</strong> automatically. No action needed.</p>
</div>
</div>

<div style="background:rgba(59,130,246,.06);border:1px solid rgba(59,130,246,.2);border-radius:12px;padding:20px;margin:16px 0">
<h3 style="color:#3b82f6;font-size:15px;margin-bottom:10px">How Passive Earnings Work</h3>
<div style="font-family:'Space Mono',monospace;font-size:12px;color:var(--tm);line-height:2;background:var(--bg);border-radius:8px;padding:16px">
You deposit:&nbsp;&nbsp;&nbsp;1,000.000000 USDC<br>
After 1 day:&nbsp;&nbsp;&nbsp;1,000.013699 USDC&nbsp;&nbsp;(+$0.014)<br>
After 1 week:&nbsp;&nbsp;1,000.095890 USDC&nbsp;&nbsp;(+$0.096)<br>
After 1 month:&nbsp;1,000.410959 USDC&nbsp;&nbsp;(+$0.41)<br>
After 1 year:&nbsp;&nbsp;1,005.000000 USDC&nbsp;&nbsp;(+$5.00 at 5% APY)
</div>
<p style="font-size:12px;color:var(--td);margin-top:8px">* Interest accrues every block (~2 seconds). You can withdraw anytime — no lock-up period.</p>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A5</div>
<div>
<h3 style="margin-bottom:6px">How to Withdraw</h3>
<p style="color:var(--tm)">Go back to Aave dashboard → Click <strong>"Withdraw"</strong> next to USDC → Enter amount (or click "MAX" for everything) → Confirm in MetaMask → USDC (including earned interest) returns to your wallet.</p>
</div>
</div>

<hr style="border:none;border-top:1px solid var(--bdr);margin:40px 0">

<h2 style="color:#a855f7">Path B: Concentrated Liquidity (Uniswap V3)</h2>
<p>Higher returns, but requires two tokens and active price range management. Example: WETH-USDC on Base.</p>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B1</div>
<div>
<h3 style="margin-bottom:6px">Go to Uniswap</h3>
<p style="color:var(--tm)">Open <strong>app.uniswap.org</strong> → Connect MetaMask → Switch to <strong>Base</strong> network (top-left chain selector).</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B2</div>
<div>
<h3 style="margin-bottom:6px">Create New Position</h3>
<p style="color:var(--tm)">Click <strong>"Pool"</strong> tab → <strong>"+ New Position"</strong> → Select <strong>WETH</strong> and <strong>USDC</strong> → Choose fee tier (0.05% for stables, <strong>0.3% recommended</strong> for ETH/USDC).</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B3</div>
<div>
<h3 style="margin-bottom:6px">Set Price Range (Most Important Step!)</h3>
<p style="color:var(--tm)">This determines your risk and reward. You'll see a price chart with two handles.</p>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px">
<div class="met" style="border-left:3px solid var(--g)"><div class="met-l">Safe Range (±20%)</div><div style="font-size:12px;color:var(--tm)">Lower APY (~20-40%), but stays in range longer. Check weekly.</div></div>
<div class="met" style="border-left:3px solid var(--r)"><div class="met-l">Aggressive Range (±5%)</div><div style="font-size:12px;color:var(--tm)">Higher APY (~60-120%), but price leaves range fast. Check daily.</div></div>
</div>
<div class="met" style="margin-top:12px;border-left:3px solid var(--amb)"><div class="met-l">Example</div><div style="font-size:13px;color:var(--tm)">If ETH = $2,000 and you set range $1,600-$2,400 (±20%), you earn fees on every trade in that range. If ETH drops to $1,500 or rises to $2,500, your position goes inactive and you stop earning.</div></div>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B4</div>
<div>
<h3 style="margin-bottom:6px">Enter Amounts & Confirm</h3>
<p style="color:var(--tm)">Enter how much WETH and USDC (the UI auto-calculates the ratio based on your range) → Click <strong>"Approve WETH"</strong> + <strong>"Approve USDC"</strong> (first time) → Click <strong>"Add Liquidity"</strong> → Confirm in MetaMask.</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B5</div>
<div>
<h3 style="margin-bottom:6px">Monitor & Collect Fees</h3>
<p style="color:var(--tm)">Go to <strong>"Pool"</strong> tab → You'll see your position with <strong>"Uncollected fees"</strong> showing earned WETH + USDC → Click <strong>"Collect fees"</strong> to send them to your wallet (without closing the position).</p>
</div>
</div>

<div style="background:rgba(168,85,247,.06);border:1px solid rgba(168,85,247,.2);border-radius:12px;padding:20px;margin:16px 0">
<h3 style="color:#a855f7;font-size:15px;margin-bottom:10px">How Active LP Earnings Work</h3>
<div style="font-family:'Space Mono',monospace;font-size:12px;color:var(--tm);line-height:2;background:var(--bg);border-radius:8px;padding:16px">
You deposit:&nbsp;&nbsp;&nbsp;&nbsp;0.25 WETH ($500) + 500 USDC = $1,000<br>
Price range:&nbsp;&nbsp;&nbsp;&nbsp;$1,600 - $2,400 (±20%)<br>
<br>
After 1 week:&nbsp;&nbsp;&nbsp;Uncollected fees: 0.003 WETH + 4.2 USDC (~$10)<br>
After 1 month:&nbsp;&nbsp;Uncollected fees: 0.012 WETH + 17.5 USDC (~$42)<br>
<br>
⚠️ But your principal changes:<br>
If ETH +10%:&nbsp;&nbsp;&nbsp;&nbsp;Position = 0.21 WETH + 580 USDC ($1,042 + fees)<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;vs holding = 0.25 WETH + 500 USDC ($1,050)<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;IL = ~$8 (but fees earned ~$42 offset it)
</div>
<p style="font-size:12px;color:var(--td);margin-top:8px">* Fees shown are illustrative. Actual fees depend on daily trading volume and your share of the pool.</p>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B6</div>
<div>
<h3 style="margin-bottom:6px">When to Close / Rebalance</h3>
<p style="color:var(--tm)">Check your position on the Uniswap Pool page:</p>
<ul style="margin:8px 0;padding-left:20px;color:var(--tm);font-size:13px">
<li style="margin-bottom:6px"><strong style="color:var(--g)">Green "In Range"</strong> → Position is active, earning fees. Do nothing.</li>
<li style="margin-bottom:6px"><strong style="color:var(--r)">Red "Out of Range"</strong> → Price moved outside your range. You're NOT earning. Options: wait for price to return, or remove liquidity and create a new position with an updated range.</li>
</ul>
<p style="color:var(--tm)">To close: <strong>"Remove Liquidity"</strong> → Choose 100% → Confirm → You receive WETH + USDC (including all fees) back in your wallet.</p>
</div>
</div>

<hr style="border:none;border-top:1px solid var(--bdr);margin:40px 0">

<h2>Quick Comparison</h2>
<div style="overflow-x:auto;border-radius:12px;border:1px solid var(--bdr);margin:16px 0">
<table style="width:100%;border-collapse:collapse;font-size:13px">
<thead><tr>
<th style="background:var(--card);padding:12px 16px;text-align:left;border-bottom:1px solid var(--bdr);color:var(--td)"></th>
<th style="background:var(--card);padding:12px 16px;text-align:left;border-bottom:1px solid var(--bdr);color:#3b82f6">Path A: Aave Lending</th>
<th style="background:var(--card);padding:12px 16px;text-align:left;border-bottom:1px solid var(--bdr);color:#a855f7">Path B: Uniswap V3 LP</th>
</tr></thead>
<tbody>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Tokens needed</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">1 (e.g. USDC only)</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">2 (e.g. WETH + USDC)</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Typical APY</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg);color:var(--g)">2-10%</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg);color:var(--g)">20-120%</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Impermanent loss</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">None</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg);color:var(--r)">Yes (can be significant)</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Management</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Set & forget</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Check daily/weekly</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Earnings paid in</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Same token (USDC)</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Both tokens (WETH + USDC)</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">How to collect</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">Auto in balance / Withdraw</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">"Collect Fees" button</td></tr>
<tr><td style="padding:10px 16px">Best for</td><td style="padding:10px 16px">Beginners, risk-averse</td><td style="padding:10px 16px">Experienced, active managers</td></tr>
</tbody></table></div>""",
        "zh": """<h2>如何提供流动性并赚取收益</h2>
<p>本指南带你从零开始，一步步赚取第一笔 DeFi 收益。我们提供两条路径：<strong>路径 A（被动/简单）</strong>适合新手，<strong>路径 B（主动/进阶）</strong>适合追求高收益的用户。</p>

<div style="background:rgba(0,220,130,.06);border:1px solid rgba(0,220,130,.2);border-radius:12px;padding:24px;margin:20px 0">
<h3 style="color:var(--g);margin-bottom:12px">你的收益说明</h3>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div class="met"><div class="met-l">赚的是什么</div><div class="met-v" style="font-size:16px">交易手续费(WETH+USDC) 或 利息(USDC)</div></div>
<div class="met"><div class="met-l">以什么形式发放</div><div class="met-v" style="font-size:16px">和你存入的相同代币</div></div>
<div class="met"><div class="met-l">收益在哪里</div><div class="met-v" style="font-size:16px">自动累积在你的头寸中</div></div>
<div class="met"><div class="met-l">如何领取</div><div class="met-v" style="font-size:16px">点击"领取手续费"或"取款"按钮</div></div>
</div>
</div>

<h2 style="margin-top:36px">第 0 步：准备工作</h2>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,var(--g),var(--gd));display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--bg);font-size:18px;flex-shrink:0">1</div>
<div>
<h3 style="margin-bottom:6px">安装 MetaMask 钱包</h3>
<p style="color:var(--tm)">访问 <strong>metamask.io</strong> → 下载浏览器扩展 → 创建新钱包 → <span style="color:var(--r);font-weight:700">用纸写下助记词（绝对不要分享给任何人！）</span></p>
<div class="met" style="margin-top:8px;border-left:3px solid var(--g)"><div class="met-l">MetaMask 是什么？</div><div style="font-size:13px;color:var(--tm)">一个浏览器钱包，让你与 DeFi 协议交互。可以理解为你的"DeFi 银行账户"，私钥保存在你自己的设备上。</div></div>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,var(--g),var(--gd));display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--bg);font-size:18px;flex-shrink:0">2</div>
<div>
<h3 style="margin-bottom:6px">把资金转到正确的链上</h3>
<p style="color:var(--tm)">在交易所（Coinbase、Binance）购买 ETH 或 USDC → 提现到你的 MetaMask 钱包地址 → 确保选择正确的网络（如 Base、Ethereum、Arbitrum）。</p>
<div class="met" style="margin-top:8px;border-left:3px solid var(--amb)"><div class="met-l">重要提示</div><div style="font-size:13px;color:var(--tm)">先用小金额（$50-100）学习流程。每条链上都需要少量 ETH 作为 Gas 费（交易手续费）。</div></div>
</div>
</div>

<div style="background:var(--card);border:1px solid var(--bdr);border-radius:14px;padding:28px;margin:32px 0">
<h2 style="font-size:22px;margin-bottom:4px;color:var(--g)">选择你的路径</h2>
<p style="color:var(--td);margin-bottom:20px">根据你的经验和愿意投入的时间来选择</p>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div style="background:var(--bg);border:1px solid rgba(59,130,246,.3);border-radius:12px;padding:20px">
<div style="font-size:28px;margin-bottom:8px">🛡️</div>
<h3 style="color:#3b82f6;margin-bottom:8px">路径 A：被动借贷</h3>
<p style="font-size:13px;color:var(--tm);margin-bottom:12px">存入一种代币，赚取利息。无需管理。</p>
<div style="font-size:12px;color:var(--td)">
<div>✅ 无无常损失</div>
<div>✅ 存了就不用管</div>
<div>✅ APY：2-10%</div>
<div>✅ 最适合新手</div>
</div>
</div>
<div style="background:var(--bg);border:1px solid rgba(168,85,247,.3);border-radius:12px;padding:20px">
<div style="font-size:28px;margin-bottom:8px">⚡</div>
<h3 style="color:#a855f7;margin-bottom:8px">路径 B：集中流动性LP</h3>
<p style="font-size:13px;color:var(--tm);margin-bottom:12px">提供两种代币设定价格范围。收益更高，需要管理。</p>
<div style="font-size:12px;color:var(--td)">
<div>⚠️ 有无常损失风险</div>
<div>⚠️ 需要监控和调整</div>
<div>✅ APY：20-100%+</div>
<div>✅ 适合有经验的用户</div>
</div>
</div>
</div>
</div>

<h2 style="margin-top:36px;color:#3b82f6">路径 A：被动借贷（Aave）</h2>
<p>最简单的 DeFi 赚取收益方式。在 Aave 上存入 USDC，从借款人那里赚取利息。零管理。</p>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A1</div>
<div>
<h3 style="margin-bottom:6px">打开 Aave</h3>
<p style="color:var(--tm)">打开 <strong>app.aave.com</strong> → 点击右上角 <strong>"Connect Wallet"</strong> → 选择 MetaMask → 在 MetaMask 弹窗中批准连接。</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A2</div>
<div>
<h3 style="margin-bottom:6px">选择网络和资产</h3>
<p style="color:var(--tm)">从顶部栏选择网络（Ethereum、Arbitrum、Base等）→ 找到 <strong>USDC</strong> → 查看 <strong>"Supply APY"</strong> 列 — 这就是你将获得的收益率。</p>
<div class="met" style="margin-top:8px;border-left:3px solid #3b82f6"><div class="met-l">提示</div><div style="font-size:13px;color:var(--tm)">Arbitrum 和 Base 的 Gas 费比以太坊主网低得多。收益率相同，使用成本更低。</div></div>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A3</div>
<div>
<h3 style="margin-bottom:6px">存入（Supply）</h3>
<p style="color:var(--tm)">点击 USDC 旁边的 <strong>"Supply"</strong> → 输入金额 → 点击 <strong>"Approve USDC"</strong>（首次需要，授权 Aave 访问你的代币）→ 在 MetaMask 中确认 → 然后点击 <strong>"Supply USDC"</strong> → 再次在 MetaMask 中确认。</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A4</div>
<div>
<h3 style="margin-bottom:6px">完成！看着余额自动增长</h3>
<p style="color:var(--tm)">你的仪表盘现在显示你的存款。余额<strong>每秒自动增加</strong>。无需任何操作。</p>
</div>
</div>

<div style="background:rgba(59,130,246,.06);border:1px solid rgba(59,130,246,.2);border-radius:12px;padding:20px;margin:16px 0">
<h3 style="color:#3b82f6;font-size:15px;margin-bottom:10px">被动收益工作原理</h3>
<div style="font-family:'Space Mono',monospace;font-size:12px;color:var(--tm);line-height:2;background:var(--bg);border-radius:8px;padding:16px">
你存入：&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,000.000000 USDC<br>
1天后：&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,000.013699 USDC&nbsp;&nbsp;(+$0.014)<br>
1周后：&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,000.095890 USDC&nbsp;&nbsp;(+$0.096)<br>
1个月后：&nbsp;&nbsp;&nbsp;&nbsp;1,000.410959 USDC&nbsp;&nbsp;(+$0.41)<br>
1年后：&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,005.000000 USDC&nbsp;&nbsp;(+$5.00 按5% APY)
</div>
<p style="font-size:12px;color:var(--td);margin-top:8px">* 利息每个区块（约2秒）累积。随时可以提取——没有锁定期。</p>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">A5</div>
<div>
<h3 style="margin-bottom:6px">如何提取</h3>
<p style="color:var(--tm)">回到 Aave 仪表盘 → 点击 USDC 旁边的 <strong>"Withdraw"</strong> → 输入金额（或点"MAX"提取全部）→ 在 MetaMask 中确认 → USDC（包括赚取的利息）返回你的钱包。</p>
</div>
</div>

<hr style="border:none;border-top:1px solid var(--bdr);margin:40px 0">

<h2 style="color:#a855f7">路径 B：集中流动性（Uniswap V3）</h2>
<p>更高的回报，但需要两种代币和主动管理价格范围。示例：Base 链上的 WETH-USDC。</p>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B1</div>
<div>
<h3 style="margin-bottom:6px">打开 Uniswap</h3>
<p style="color:var(--tm)">打开 <strong>app.uniswap.org</strong> → 连接 MetaMask → 切换到 <strong>Base</strong> 网络（左上角链选择器）。</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B2</div>
<div>
<h3 style="margin-bottom:6px">创建新头寸</h3>
<p style="color:var(--tm)">点击 <strong>"Pool"</strong> 标签 → <strong>"+ New Position"</strong> → 选择 <strong>WETH</strong> 和 <strong>USDC</strong> → 选择手续费等级（稳定币选 0.05%，<strong>ETH/USDC 推荐 0.3%</strong>）。</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B3</div>
<div>
<h3 style="margin-bottom:6px">设置价格范围（最重要的一步！）</h3>
<p style="color:var(--tm)">这决定了你的风险和收益。你会看到一个价格图表和两个拖动手柄。</p>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px">
<div class="met" style="border-left:3px solid var(--g)"><div class="met-l">安全范围（±20%）</div><div style="font-size:12px;color:var(--tm)">APY 较低（约20-40%），但在范围内停留更久。每周检查一次。</div></div>
<div class="met" style="border-left:3px solid var(--r)"><div class="met-l">激进范围（±5%）</div><div style="font-size:12px;color:var(--tm)">APY 更高（约60-120%），但价格容易离开范围。每天检查。</div></div>
</div>
<div class="met" style="margin-top:12px;border-left:3px solid var(--amb)"><div class="met-l">举例</div><div style="font-size:13px;color:var(--tm)">如果 ETH = $2,000，你设置范围 $1,600-$2,400（±20%），你就能从这个范围内的每笔交易中赚取手续费。如果 ETH 跌到 $1,500 或涨到 $2,500，你的头寸就会停止赚钱。</div></div>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B4</div>
<div>
<h3 style="margin-bottom:6px">输入金额并确认</h3>
<p style="color:var(--tm)">输入 WETH 和 USDC 的数量（界面会根据你的范围自动计算比例）→ 点击 <strong>"Approve WETH"</strong> + <strong>"Approve USDC"</strong>（首次需要）→ 点击 <strong>"Add Liquidity"</strong> → 在 MetaMask 中确认。</p>
</div>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B5</div>
<div>
<h3 style="margin-bottom:6px">监控和领取手续费</h3>
<p style="color:var(--tm)">进入 <strong>"Pool"</strong> 标签 → 你会看到你的头寸显示 <strong>"Uncollected fees"（未领取手续费）</strong>，里面是你赚到的 WETH + USDC → 点击 <strong>"Collect fees"</strong> 将手续费发送到你的钱包（不关闭头寸）。</p>
</div>
</div>

<div style="background:rgba(168,85,247,.06);border:1px solid rgba(168,85,247,.2);border-radius:12px;padding:20px;margin:16px 0">
<h3 style="color:#a855f7;font-size:15px;margin-bottom:10px">主动LP收益工作原理</h3>
<div style="font-family:'Space Mono',monospace;font-size:12px;color:var(--tm);line-height:2;background:var(--bg);border-radius:8px;padding:16px">
你存入：&nbsp;&nbsp;&nbsp;&nbsp;0.25 WETH ($500) + 500 USDC = $1,000<br>
价格范围：&nbsp;&nbsp;$1,600 - $2,400 (±20%)<br>
<br>
1周后：&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;未领取手续费: 0.003 WETH + 4.2 USDC (~$10)<br>
1个月后：&nbsp;&nbsp;&nbsp;未领取手续费: 0.012 WETH + 17.5 USDC (~$42)<br>
<br>
⚠️ 但你的本金会变化：<br>
如果ETH涨10%：头寸 = 0.21 WETH + 580 USDC ($1,042 + 手续费)<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;对比持有 = 0.25 WETH + 500 USDC ($1,050)<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;无常损失 ≈ $8（但手续费 ~$42 可以抵消）
</div>
<p style="font-size:12px;color:var(--td);margin-top:8px">* 手续费数据为示意。实际手续费取决于每日交易量和你在池中的份额。</p>
</div>

<div style="display:grid;grid-template-columns:auto 1fr;gap:16px;align-items:start;margin:16px 0">
<div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#7c3aed);display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px;flex-shrink:0">B6</div>
<div>
<h3 style="margin-bottom:6px">何时关闭/调仓</h3>
<p style="color:var(--tm)">在 Uniswap Pool 页面查看你的头寸：</p>
<ul style="margin:8px 0;padding-left:20px;color:var(--tm);font-size:13px">
<li style="margin-bottom:6px"><strong style="color:var(--g)">绿色 "In Range"</strong> → 头寸活跃，正在赚取手续费。不需要操作。</li>
<li style="margin-bottom:6px"><strong style="color:var(--r)">红色 "Out of Range"</strong> → 价格超出了你的范围。你没有在赚钱。选择：等待价格回到范围内，或者撤出流动性并创建新的范围。</li>
</ul>
<p style="color:var(--tm)">关闭头寸：<strong>"Remove Liquidity"</strong> → 选择 100% → 确认 → 你将收到 WETH + USDC（包含所有手续费）回到钱包。</p>
</div>
</div>

<hr style="border:none;border-top:1px solid var(--bdr);margin:40px 0">

<h2>快速对比</h2>
<div style="overflow-x:auto;border-radius:12px;border:1px solid var(--bdr);margin:16px 0">
<table style="width:100%;border-collapse:collapse;font-size:13px">
<thead><tr>
<th style="background:var(--card);padding:12px 16px;text-align:left;border-bottom:1px solid var(--bdr);color:var(--td)"></th>
<th style="background:var(--card);padding:12px 16px;text-align:left;border-bottom:1px solid var(--bdr);color:#3b82f6">路径A：Aave借贷</th>
<th style="background:var(--card);padding:12px 16px;text-align:left;border-bottom:1px solid var(--bdr);color:#a855f7">路径B：Uniswap V3 LP</th>
</tr></thead>
<tbody>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">需要的代币</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">1种（如只需USDC）</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">2种（如WETH + USDC）</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">典型APY</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg);color:var(--g)">2-10%</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg);color:var(--g)">20-120%</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">无常损失</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">无</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg);color:var(--r)">有（可能较大）</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">管理需求</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">存了不用管</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">每天/每周检查</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">收益币种</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">相同代币（USDC）</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">两种代币（WETH + USDC）</td></tr>
<tr><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">如何领取</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">余额自动增长 / 点提取</td><td style="padding:10px 16px;border-bottom:1px solid var(--bg)">点"Collect Fees"按钮</td></tr>
<tr><td style="padding:10px 16px">适合人群</td><td style="padding:10px 16px">新手、风险厌恶者</td><td style="padding:10px 16px">有经验、愿意主动管理</td></tr>
</tbody></table></div>"""
    },
}

def gen_defi_guide(guide, lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    gt = guide['title_zh'] if is_zh else guide['title']
    gd = guide['desc_zh'] if is_zh else guide['desc']
    path = f"{prefix}/defi/guide/{guide['slug']}.html"
    title = f"{gt} | ZX Capital"

    content = GUIDE_CONTENT.get(guide['slug'], {}).get(lang, '')

    h = defi_head(title, gd, path, lang)
    h += nav(lang)
    h += f'''<section class="sec" style="max-width:800px">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/defi/">DeFi</a> <span>/</span> <a href="{prefix}/defi/guide/">{"指南" if is_zh else "Guides"}</a> <span>/</span> <span style="color:var(--t)">{gt}</span></div>'''
    h += breadcrumb_json([("首页" if is_zh else "Home", f"{prefix}/"), ("DeFi", f"{prefix}/defi/"), ("指南" if is_zh else "Guides", f"{prefix}/defi/guide/"), (gt, None)], lang)

    h += f'<div style="font-size:48px;margin-bottom:16px">{guide["icon"]}</div>'
    h += f'<h1 style="font-size:32px;font-weight:700;margin-bottom:8px">{gt}</h1>'
    h += f'<p class="sub">{gd}</p>'

    h += f'<div class="card" style="margin-bottom:32px"><div style="color:var(--tm);font-size:14px;line-height:1.8">{content}</div></div>'

    # CTA
    h += defi_cta(lang)

    # Related guides
    h += f'<div style="margin-top:32px"><h3 style="font-size:18px;margin-bottom:14px">{"更多指南" if is_zh else "More Guides"}</h3><div class="df-guide-grid">'
    for g in DEFI_GUIDES:
        if g['slug'] == guide['slug']:
            continue
        gg_t = g['title_zh'] if is_zh else g['title']
        h += f'<a href="{prefix}/defi/guide/{g["slug"]}.html" class="card" style="text-decoration:none"><div style="font-size:24px;margin-bottom:8px">{g["icon"]}</div><h4 style="font-size:15px;font-weight:700">{gg_t}</h4></a>'
    h += '</div></div>'

    # Link to dashboard
    h += f'<div style="text-align:center;margin-top:32px"><a href="{prefix}/defi/" class="bp">{"查看DeFi仪表盘 →" if is_zh else "Explore DeFi Dashboard →"}</a></div>'

    h += '</section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}defi/guide/{guide["slug"]}.html", h)

# ============================================================
# END DEFI SECTION
# ============================================================

def gen_index_page(category, items, lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    path = f"{prefix}/{category}/"
    
    titles = {
        'etf': ("All ETFs - Market Data & Analysis | ZX Capital", "Browse and compare ETFs by performance, expense ratio, and holdings.", "ETF市场 - 数据与分析 | ZX Capital", "浏览和比较ETF的业绩、费率和持仓。"),
        'stock': ("Stock Market - Company Analysis | ZX Capital", "Detailed stock analysis with financial metrics and company data.", "股票市场 - 公司分析 | ZX Capital", "详细的股票分析，包含财务指标和公司数据。"),
        'crypto': ("Cryptocurrency Market - Prices & Data | ZX Capital", "Track cryptocurrency prices, market cap, and trading volume.", "加密货币市场 - 价格与数据 | ZX Capital", "追踪加密货币价格、市值和交易量。"),
    }
    
    t = titles[category][2 if lang=='zh' else 0]
    d = titles[category][3 if lang=='zh' else 1]
    
    h = head(t, d, path, lang)
    h += nav(lang)
    h += f'<section class="sec">'
    
    cat_labels = {'etf':'ETF','stock':'股票' if lang=='zh' else 'Stocks','crypto':'加密货币' if lang=='zh' else 'Crypto'}
    h += f'<h1>{cat_labels[category]}{"市场" if lang=="zh" else " Market"}</h1><p class="sub">{e(d)}</p>'
    
    h += '<div class="tw"><table><thead><tr>'
    if category == 'etf':
        cols = [("Ticker","代码"),("Name","名称"),("Expense","费率"),("Yield","收益率"),("YTD","年初至今"),("AUM","规模")]
        h += ''.join(f'<th>{c[1] if lang=="zh" else c[0]}</th>' for c in cols)
        h += '</tr></thead><tbody>'
        for item in items:
            n = item['n_zh'] if lang=='zh' else item['n']
            h += f'<tr><td class="tk"><a href="{prefix}/etf/{item["t"]}.html" style="color:var(--g)">{item["t"]}</a></td><td><a href="{prefix}/etf/{item["t"]}.html">{e(n)}</a></td><td>{item["exp"]}</td><td>{item["yld"]}</td><td class="{pn(item["ytd"])}">{item["ytd"]}</td><td style="color:var(--tm)">{item["aum"]}</td></tr>'
    elif category == 'stock':
        cols = [("Ticker","代码"),("Name","名称"),("Price","价格"),("Change","涨跌"),("Market Cap","市值"),("P/E","市盈率"),("Sector","行业")]
        h += ''.join(f'<th>{c[1] if lang=="zh" else c[0]}</th>' for c in cols)
        h += '</tr></thead><tbody>'
        for item in items:
            n = item['n_zh'] if lang=='zh' else item['n']
            h += f'<tr><td class="tk"><a href="{prefix}/stock/{item["t"]}.html" style="color:var(--g)">{item["t"]}</a></td><td><a href="{prefix}/stock/{item["t"]}.html">{e(n)}</a></td><td class="mono">{item["p"]}</td><td class="{pn(item["ch"])}">{item["ch"]}</td><td style="color:var(--tm)">{item["mcap"]}</td><td>{item["pe"]}</td><td>{item["sec"]}</td></tr>'
    else:
        cols = [("Symbol","代码"),("Name","名称"),("Price","价格"),("24h","24h"),("7d","7d"),("Market Cap","市值")]
        h += ''.join(f'<th>{c[1] if lang=="zh" else c[0]}</th>' for c in cols)
        h += '</tr></thead><tbody>'
        for item in items:
            n = item['n_zh'] if lang=='zh' else item['n']
            h += f'<tr><td class="tk"><a href="{prefix}/crypto/{item["s"]}.html" style="color:var(--g)">{item["s"]}</a></td><td><a href="{prefix}/crypto/{item["s"]}.html">{e(n)}</a></td><td class="mono">{item["p"]}</td><td class="{pn(item["ch24"])}">{item["ch24"]}</td><td class="{pn(item["ch7"])}">{item["ch7"]}</td><td style="color:var(--tm)">{item["mc"]}</td></tr>'
    
    h += '</tbody></table></div></section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if lang=='zh' else ''}{category}/index.html", h)

def gen_homepage(lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    path = f"{prefix}/"
    is_zh = lang=='zh'
    title = "ZX Capital 珍兴资本 - 投资工具与市场研究平台" if is_zh else "ZX Capital - Investment Tools & Market Research Platform"
    desc = "免费专业级投资工具、ETF分析、股票数据和加密货币追踪。" if is_zh else "Free professional-grade investment tools, ETF analysis, stock data, and crypto tracking."
    
    h = head(title, desc, path, lang)
    h += nav(lang)
    
    # Hero
    h += f'''<section class="hero"><div class="hero-bg"></div><div class="hero-glow"></div>
<div style="position:relative;max-width:780px">
<span class="tag fu">{"免费投资平台" if is_zh else "Free Investment Platform"}</span>
<h1 class="fu fd1">{"更聪明的投资<br>从这里开始" if is_zh else "Smarter Investing<br>Starts Here"}</h1>
<p class="fu fd2">{"免费专业级工具、实时数据和深度市场研究 — 为认真的投资者而建。" if is_zh else "Free professional-grade tools, real-time data, and deep market research — built for serious investors."}</p>
<div class="fu fd3" style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap">
<a href="{prefix}/calculator/" class="bp">{"探索工具" if is_zh else "Explore Tools"}</a>
<a href="{prefix}/etf/" class="bo">{"浏览ETF" if is_zh else "Browse ETFs"}</a></div>
<div class="sg"><div class="fu fd1"><div class="mono" style="font-size:26px;font-weight:700;color:var(--g)">{len(ETFS)*2 + len(STOCKS)*2 + len(CRYPTOS)*2 + 20}+</div><div style="font-size:12px;color:var(--td);margin-top:3px">{"数据页面" if is_zh else "Data Pages"}</div></div><div class="fu fd2"><div class="mono" style="font-size:26px;font-weight:700;color:var(--g)">{len(ETFS)}+</div><div style="font-size:12px;color:var(--td);margin-top:3px">{"ETF追踪" if is_zh else "ETFs Tracked"}</div></div><div class="fu fd3"><div class="mono" style="font-size:26px;font-weight:700;color:var(--g)">{len(STOCKS)}+</div><div style="font-size:12px;color:var(--td);margin-top:3px">{"美股分析" if is_zh else "US Stocks"}</div></div><div class="fu fd4"><div class="mono" style="font-size:26px;font-weight:700;color:var(--g)">{len(CRYPTOS)}+</div><div style="font-size:12px;color:var(--td);margin-top:3px">{"加密资产" if is_zh else "Crypto Assets"}</div></div></div></div></section>'''
    
    # Tools
    tools = [
        (f"{prefix}/calculator/portfolio.html","📊","投资组合模拟器" if is_zh else "Portfolio Simulator","模拟投资组合增长" if is_zh else "Model portfolio growth"),
        (f"{prefix}/calculator/compound.html","📈","复利计算器" if is_zh else "Compound Interest","可视化复利效应" if is_zh else "Visualize compounding power"),
        (f"{prefix}/calculator/fire.html","🔥","FIRE计算器" if is_zh else "FIRE Calculator","财务自由之路" if is_zh else "Path to financial independence"),
        (f"{prefix}/calculator/cost-of-living.html","🌍","生活成本比较" if is_zh else "Cost of Living","比较500+城市" if is_zh else "Compare 500+ cities"),
        (f"{prefix}/defi/","💧","DeFi收益仪表盘" if is_zh else "DeFi Yield Dashboard","实时追踪10000+流动性池APY" if is_zh else "Track APY across 10,000+ pools"),
    ]
    h += f'<section class="sec"><h2>{"投资工具" if is_zh else "Investment Tools"}</h2><p class="sub">{"专业计算器和模拟器" if is_zh else "Professional calculators and simulators"}</p><div class="g2">'
    for url,icon,tl,sub in tools:
        h += f'<a href="{url}" class="card" style="text-decoration:none"><div style="font-size:30px;margin-bottom:12px">{icon}</div><h3 style="font-size:17px;font-weight:700;margin-bottom:8px">{tl}</h3><p style="color:var(--td);font-size:13px;line-height:1.6">{sub}</p></a>'
    h += '</div></section>'
    
    # ETF table
    h += f'<div class="sec-a"><section class="sec"><div style="display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:24px;flex-wrap:wrap;gap:12px"><div><h2>{"ETF市场" if is_zh else "ETF Market"}</h2><p class="sub" style="margin-bottom:0">{"热门ETF一览" if is_zh else "Popular ETFs at a glance"}</p></div><a href="{prefix}/etf/" class="bo" style="padding:10px 24px;font-size:13px">{"查看全部 →" if is_zh else "View All →"}</a></div>'
    h += f'<div class="tw"><table><thead><tr><th>Ticker</th><th>{"名称" if is_zh else "Name"}</th><th>{"费率" if is_zh else "Expense"}</th><th>{"收益" if is_zh else "Yield"}</th><th>YTD</th><th>AUM</th></tr></thead><tbody>'
    for etf in ETFS[:8]:
        n = etf['n_zh'] if is_zh else etf['n']
        h += f'<tr><td class="tk"><a href="{prefix}/etf/{etf["t"]}.html" style="color:var(--g)">{etf["t"]}</a></td><td><a href="{prefix}/etf/{etf["t"]}.html">{e(n)}</a></td><td>{etf["exp"]}</td><td>{etf["yld"]}</td><td class="{pn(etf["ytd"])}">{etf["ytd"]}</td><td style="color:var(--tm)">{etf["aum"]}</td></tr>'
    h += '</tbody></table></div></section></div>'
    
    # Disclaimer
    h += f'''<section style="padding:0 20px 60px"><div class="disc"><div style="display:flex;gap:14px"><div style="font-size:24px;flex-shrink:0">⚠️</div><div><h3>{"投资免责声明" if is_zh else "Investment Disclaimer"}</h3><p>{"本平台所有信息仅供教育目的。不构成财务建议或买卖证券的招揽。" if is_zh else "All information on this platform is for educational purposes only. It does not constitute financial advice or solicitation to buy or sell securities."}</p><p>{"投资涉及风险，包括可能的本金损失。过去的表现不保证未来的结果。请咨询合格的财务顾问。" if is_zh else "Investing involves risk, including possible loss of principal. Past performance does not guarantee future results. Consult a qualified financial advisor."}</p></div></div></div></section>'''
    
    h += footer(lang)
    h += f'<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"WebSite","name":"ZX Capital","url":DOMAIN,"description":"Free professional-grade investment tools, ETF analysis, stock data, and crypto tracking."})}</script>'
    h += '</body></html>'
    page(f"{'zh/' if lang=='zh' else ''}index.html", h)

def gen_calculator_pages(lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    
    # Calculator index
    path = f"{prefix}/calculator/"
    h = head("投资工具 | ZX Capital" if is_zh else "Investment Calculators & Tools | ZX Capital",
             "免费投资计算器" if is_zh else "Free professional investment calculators", path, lang)
    h += nav(lang)
    h += f'<section class="sec"><h2>{"投资工具" if is_zh else "Investment Tools"}</h2><p class="sub">{"免费专业投资计算器和模拟器" if is_zh else "Free professional calculators and simulators"}</p><div class="g2">'
    calcs = [
        ("portfolio.html","📊","投资组合模拟器" if is_zh else "Portfolio Simulator","模拟不同配置下的投资组合增长" if is_zh else "Model portfolio growth with different allocations"),
        ("compound.html","📈","复利计算器" if is_zh else "Compound Interest Calculator","计算复利对投资增长的影响" if is_zh else "Calculate the impact of compound interest on investments"),
        ("fire.html","🔥","FIRE计算器" if is_zh else "FIRE Calculator","计算实现财务自由所需时间" if is_zh else "Calculate years to financial independence"),
        ("cost-of-living.html","🌍","生活成本比较" if is_zh else "Cost of Living Comparison","比较全球500+城市的生活成本" if is_zh else "Compare cost of living across 500+ cities"),
    ]
    for fn,icon,tl,sub in calcs:
        h += f'<a href="{prefix}/calculator/{fn}" class="card" style="text-decoration:none"><div style="font-size:30px;margin-bottom:12px">{icon}</div><h3 style="font-size:17px;font-weight:700;margin-bottom:8px">{tl}</h3><p style="color:var(--td);font-size:13px;line-height:1.6">{sub}</p></a>'
    h += '</div></section>'
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}calculator/index.html", h)
    
    # Portfolio Calculator
    path = f"{prefix}/calculator/portfolio.html"
    h = head("投资组合模拟器 | ZX Capital" if is_zh else "Portfolio Simulator - Free Investment Calculator | ZX Capital",
             "模拟投资组合增长" if is_zh else "Model portfolio growth based on initial investment, monthly contributions, return rate, and time horizon.", path, lang)
    h += nav(lang)
    h += f'''<section class="sec">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/calculator/">{"工具" if is_zh else "Tools"}</a> <span>/</span> <span style="color:var(--t)">{"投资组合模拟器" if is_zh else "Portfolio Simulator"}</span></div>
<h2>{"投资组合模拟器" if is_zh else "Portfolio Simulator"}</h2><p class="sub">{"模拟不同条件下的投资组合增长" if is_zh else "Model your portfolio growth under different scenarios"}</p>
<div class="calc-box">
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div><label>{"初始投资" if is_zh else "Initial Investment"} ($)</label><input type="number" id="c_init" value="10000"></div>
<div><label>{"月供" if is_zh else "Monthly Contribution"} ($)</label><input type="number" id="c_monthly" value="500"></div>
<div><label>{"年化回报率" if is_zh else "Annual Return"} (%)</label><input type="number" id="c_return" value="10" step="0.1"></div>
<div><label>{"投资年限" if is_zh else "Years"}</label><input type="number" id="c_years" value="20"></div>
</div>
<button class="bp" style="width:100%;margin-top:8px" onclick="calcPortfolio()">{"计算" if is_zh else "Calculate"}</button>
<div id="c_result" class="res-grid"></div>
</div></section>'''
    h += footer(lang)
    h += '''<script>function calcPortfolio(){let i=+document.getElementById('c_init').value,m=+document.getElementById('c_monthly').value,r=+document.getElementById('c_return').value/100,y=+document.getElementById('c_years').value;let b=i,tc=i;for(let t=0;t<y*12;t++){b*=(1+r/12);b+=m;tc+=m}let g=b-tc;document.getElementById('c_result').innerHTML=`<div class="met"><div class="met-l">''' + ("最终价值" if is_zh else "Final Value") + '''</div><div class="met-v pos">$${b.toLocaleString(undefined,{maximumFractionDigits:0})}</div></div><div class="met"><div class="met-l">''' + ("总投入" if is_zh else "Total Invested") + '''</div><div class="met-v">$${tc.toLocaleString(undefined,{maximumFractionDigits:0})}</div></div><div class="met"><div class="met-l">''' + ("投资收益" if is_zh else "Total Gain") + '''</div><div class="met-v pos">$${g.toLocaleString(undefined,{maximumFractionDigits:0})}</div></div><div class="met"><div class="met-l">''' + ("收益率" if is_zh else "Return") + '''</div><div class="met-v pos">${(g/tc*100).toFixed(1)}%</div></div>`}calcPortfolio()</script>'''
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}calculator/portfolio.html", h)
    
    # Compound Interest
    path = f"{prefix}/calculator/compound.html"
    h = head("复利计算器 | ZX Capital" if is_zh else "Compound Interest Calculator | ZX Capital",
             "计算复利增长" if is_zh else "Calculate compound interest growth over time", path, lang)
    h += nav(lang)
    h += f'''<section class="sec">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/calculator/">{"工具" if is_zh else "Tools"}</a> <span>/</span> <span style="color:var(--t)">{"复利计算器" if is_zh else "Compound Interest"}</span></div>
<h2>{"复利计算器" if is_zh else "Compound Interest Calculator"}</h2><p class="sub">{"可视化复利的力量" if is_zh else "Visualize the power of compound interest"}</p>
<div class="calc-box">
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div><label>{"本金" if is_zh else "Principal"} ($)</label><input type="number" id="ci_p" value="10000"></div>
<div><label>{"年利率" if is_zh else "Annual Rate"} (%)</label><input type="number" id="ci_r" value="7" step="0.1"></div>
<div><label>{"年限" if is_zh else "Years"}</label><input type="number" id="ci_y" value="30"></div>
<div><label>{"复利频率" if is_zh else "Compound Frequency"}</label><select id="ci_f"><option value="12">{"月复利" if is_zh else "Monthly"}</option><option value="4">{"季复利" if is_zh else "Quarterly"}</option><option value="1">{"年复利" if is_zh else "Annually"}</option><option value="365">{"日复利" if is_zh else "Daily"}</option></select></div>
</div>
<button class="bp" style="width:100%;margin-top:8px" onclick="calcCI()">{"计算" if is_zh else "Calculate"}</button>
<div id="ci_result" class="res-grid"></div>
</div></section>'''
    h += footer(lang)
    h += '''<script>function calcCI(){let p=+document.getElementById('ci_p').value,r=+document.getElementById('ci_r').value/100,y=+document.getElementById('ci_y').value,f=+document.getElementById('ci_f').value;let a=p*Math.pow(1+r/f,f*y);let g=a-p;document.getElementById('ci_result').innerHTML=`<div class="met"><div class="met-l">''' + ("最终金额" if is_zh else "Final Amount") + '''</div><div class="met-v pos">$${a.toLocaleString(undefined,{maximumFractionDigits:0})}</div></div><div class="met"><div class="met-l">''' + ("利息收入" if is_zh else "Interest Earned") + '''</div><div class="met-v pos">$${g.toLocaleString(undefined,{maximumFractionDigits:0})}</div></div><div class="met"><div class="met-l">''' + ("增长倍数" if is_zh else "Growth Multiple") + '''</div><div class="met-v">${(a/p).toFixed(1)}x</div></div><div class="met"><div class="met-l">''' + ("年化有效利率" if is_zh else "Effective Rate") + '''</div><div class="met-v">${((Math.pow(1+r/f,f)-1)*100).toFixed(2)}%</div></div>`}calcCI()</script>'''
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}calculator/compound.html", h)
    
    # FIRE Calculator
    path = f"{prefix}/calculator/fire.html"
    h = head("FIRE计算器 | ZX Capital" if is_zh else "FIRE Calculator - Financial Independence | ZX Capital",
             "计算财务自由所需时间" if is_zh else "Calculate your path to Financial Independence, Retire Early", path, lang)
    h += nav(lang)
    h += f'''<section class="sec">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/calculator/">{"工具" if is_zh else "Tools"}</a> <span>/</span> <span style="color:var(--t)">FIRE {"计算器" if is_zh else "Calculator"}</span></div>
<h2>FIRE {"计算器" if is_zh else "Calculator"}</h2><p class="sub">{"计算实现财务自由退休所需的时间" if is_zh else "Calculate your years to Financial Independence, Retire Early"}</p>
<div class="calc-box">
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div><label>{"年收入" if is_zh else "Annual Income"} ($)</label><input type="number" id="fi_inc" value="100000"></div>
<div><label>{"年支出" if is_zh else "Annual Expenses"} ($)</label><input type="number" id="fi_exp" value="50000"></div>
<div><label>{"当前存款" if is_zh else "Current Savings"} ($)</label><input type="number" id="fi_sav" value="50000"></div>
<div><label>{"投资年回报" if is_zh else "Investment Return"} (%)</label><input type="number" id="fi_ret" value="7" step="0.1"></div>
</div>
<button class="bp" style="width:100%;margin-top:8px" onclick="calcFIRE()">{"计算" if is_zh else "Calculate"}</button>
<div id="fi_result" class="res-grid"></div>
</div></section>'''
    h += footer(lang)
    h += '''<script>function calcFIRE(){let inc=+document.getElementById('fi_inc').value,exp=+document.getElementById('fi_exp').value,sav=+document.getElementById('fi_sav').value,ret=+document.getElementById('fi_ret').value/100;let target=exp*25;let annual_sav=inc-exp;let sr=(annual_sav/inc*100).toFixed(1);let years=0;let b=sav;while(b<target&&years<100){b=b*(1+ret)+annual_sav;years++}document.getElementById('fi_result').innerHTML=`<div class="met"><div class="met-l">''' + ("FIRE目标" if is_zh else "FIRE Number") + '''</div><div class="met-v">$${target.toLocaleString()}</div></div><div class="met"><div class="met-l">''' + ("所需年限" if is_zh else "Years to FIRE") + '''</div><div class="met-v pos">${years} ''' + ("年" if is_zh else "yrs") + '''</div></div><div class="met"><div class="met-l">''' + ("储蓄率" if is_zh else "Savings Rate") + '''</div><div class="met-v">${sr}%</div></div><div class="met"><div class="met-l">''' + ("年储蓄额" if is_zh else "Annual Savings") + '''</div><div class="met-v">$${annual_sav.toLocaleString()}</div></div>`}calcFIRE()</script>'''
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}calculator/fire.html", h)
    
    # Cost of Living
    path = f"{prefix}/calculator/cost-of-living.html"
    h = head("生活成本比较 | ZX Capital" if is_zh else "Cost of Living Comparison | ZX Capital",
             "比较全球500+城市生活成本" if is_zh else "Compare cost of living across 500+ cities worldwide", path, lang)
    h += nav(lang)
    h += f'''<section class="sec">
<div class="bc"><a href="{prefix}/">{"首页" if is_zh else "Home"}</a> <span>/</span> <a href="{prefix}/calculator/">{"工具" if is_zh else "Tools"}</a> <span>/</span> <span style="color:var(--t)">{"生活成本比较" if is_zh else "Cost of Living"}</span></div>
<h2>{"全球生活成本比较" if is_zh else "Global Cost of Living Comparison"}</h2><p class="sub">{"比较500+城市的生活成本指数" if is_zh else "Compare cost of living index across 500+ cities"}</p>
<div class="calc-box">
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div><label>{"城市A" if is_zh else "City A"}</label><select id="col_a"></select></div>
<div><label>{"城市B" if is_zh else "City B"}</label><select id="col_b"></select></div>
</div>
<button class="bp" style="width:100%;margin-top:8px" onclick="calcCOL()">{"比较" if is_zh else "Compare"}</button>
<div id="col_result" class="res-grid"></div>
</div></section>'''
    h += footer(lang)
    h += '''<script>
const cities=[["New York",187],["San Francisco",179],["Los Angeles",166],["Chicago",132],["Boston",162],["Seattle",159],["Washington DC",152],["Miami",148],["Denver",138],["Austin",128],["Dallas",118],["Houston",112],["Atlanta",115],["Phoenix",108],["Portland",142],["Nashville",122],["Minneapolis",118],["Philadelphia",134],["San Diego",158],["Las Vegas",112],["Salt Lake City",108],["Charlotte",104],["Tampa",108],["Orlando",102],["Pittsburgh",98],["Columbus",96],["Indianapolis",92],["Kansas City",94],["St Louis",90],["Cincinnati",88],["London",172],["Paris",158],["Berlin",108],["Munich",132],["Amsterdam",148],["Zurich",198],["Geneva",192],["Vienna",112],["Dublin",142],["Edinburgh",128],["Copenhagen",158],["Stockholm",148],["Oslo",168],["Helsinki",128],["Brussels",118],["Madrid",98],["Barcelona",108],["Lisbon",88],["Rome",108],["Milan",118],["Prague",78],["Warsaw",68],["Budapest",62],["Bucharest",58],["Athens",82],["Istanbul",48],["Moscow",72],["Tokyo",148],["Osaka",118],["Seoul",118],["Singapore",158],["Hong Kong",172],["Shanghai",108],["Beijing",102],["Shenzhen",98],["Guangzhou",82],["Taipei",88],["Bangkok",62],["Kuala Lumpur",58],["Jakarta",48],["Mumbai",42],["Delhi",38],["Bangalore",44],["Hanoi",38],["Ho Chi Minh City",42],["Manila",48],["Sydney",152],["Melbourne",138],["Auckland",128],["Toronto",138],["Vancouver",148],["Montreal",112],["Dubai",128],["Abu Dhabi",118],["Tel Aviv",142],["Riyadh",78],["Cairo",32],["Lagos",42],["Nairobi",48],["Cape Town",52],["Johannesburg",56],["Sao Paulo",62],["Buenos Aires",48],["Mexico City",52],["Lima",48],["Bogota",42],["Santiago",58],["Zurich",198],["Basel",178],["Bern",162],["Luxembourg",158],["Reykjavik",148],["Monaco",208],["San Jose CR",52],["Panama City",58],["Doha",108],["Kuwait City",92],["Muscat",78],["Bahrain",82]];
const sa=document.getElementById('col_a'),sb=document.getElementById('col_b');
cities.sort((a,b)=>a[0].localeCompare(b[0]));
cities.forEach((c,i)=>{sa.innerHTML+=`<option value="${i}">${c[0]} (${c[1]})</option>`;sb.innerHTML+=`<option value="${i}">${c[0]} (${c[1]})</option>`});
sb.selectedIndex=1;
function calcCOL(){let a=cities[sa.value],b=cities[sb.value];let d=((b[1]-a[1])/a[1]*100).toFixed(1);let cl=d>=0?'neg':'pos';document.getElementById('col_result').innerHTML=`<div class="met"><div class="met-l">${a[0]}</div><div class="met-v">${a[1]}</div></div><div class="met"><div class="met-l">${b[0]}</div><div class="met-v">${b[1]}</div></div><div class="met"><div class="met-l">''' + ("差异" if is_zh else "Difference") + '''</div><div class="met-v ${cl}">${d>0?'+':''}${d}%</div></div><div class="met"><div class="met-l">$1000 ''' + ("在" if is_zh else "in") + ''' ${a[0]}</div><div class="met-v">= $${(1000*b[1]/a[1]).toFixed(0)} ''' + ("在" if is_zh else "in") + ''' ${b[0]}</div></div>`}calcCOL()
</script>'''
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}calculator/cost-of-living.html", h)

def gen_about(lang='en'):
    prefix = '/zh' if lang=='zh' else ''
    is_zh = lang=='zh'
    path = f"{prefix}/about.html"
    h = head("关于我们 | ZX Capital" if is_zh else "About | ZX Capital",
             "关于ZX Capital珍兴资本" if is_zh else "About ZX Capital - Free investment tools and market research", path, lang)
    h += nav(lang)
    h += f'''<section class="sec">
<h2>{"关于 ZX Capital 珍兴资本" if is_zh else "About ZX Capital"}</h2>
<div class="card" style="max-width:800px">
<p style="color:var(--tm);font-size:15px;line-height:1.8;margin-bottom:16px">{"ZX Capital（珍兴资本）是一个免费的投资研究平台，提供专业级的市场数据、ETF分析、股票研究和加密货币追踪工具。" if is_zh else "ZX Capital is a free investment research platform providing professional-grade market data, ETF analysis, stock research, and cryptocurrency tracking tools."}</p>
<p style="color:var(--tm);font-size:15px;line-height:1.8;margin-bottom:16px">{"我们的使命是让每个人都能获得曾经只有机构投资者才能使用的投资工具和数据。" if is_zh else "Our mission is to democratize access to investment tools and data that were once available only to institutional investors."}</p>
<p style="color:var(--tm);font-size:15px;line-height:1.8">{"所有工具完全免费，无需注册。我们不提供投资建议，所有数据仅供教育和研究目的。" if is_zh else "All tools are completely free with no registration required. We do not provide investment advice — all data is for educational and research purposes only."}</p>
</div></section>'''
    h += footer(lang)
    h += '</body></html>'
    page(f"{'zh/' if is_zh else ''}about.html", h)

def gen_sitemap():
    urls = []
    def add(path, freq='daily', pri='0.8'):
        if noindex(path): return
        urls.append(f'  <url><loc>{DOMAIN}{path}</loc><changefreq>{freq}</changefreq><priority>{pri}</priority></url>')
    
    for lang in ['en','zh']:
        p = '/zh' if lang=='zh' else ''
        add(f'{p}/', 'daily', '1.0')
        add(f'{p}/etf/', 'daily', '0.9')
        for etf in ETFS: add(f'{p}/etf/{etf["t"]}.html')
        add(f'{p}/stock/', 'daily', '0.9')
        for s in STOCKS: add(f'{p}/stock/{s["t"]}.html')
        # curated pages (scripts/gen_picks.py) whose tickers have no template page
        for t in ('SPYI', 'QQQI', 'SGOV', 'VT'): add(f'{p}/etf/{t}.html')
        add(f'{p}/stock/MAR.html')
        add(f'{p}/crypto/', 'daily', '0.9')
        for c in CRYPTOS: add(f'{p}/crypto/{c["s"]}.html')
        add(f'{p}/returns/', 'daily', '0.9')
        add(f'{p}/green-card/', 'weekly', '0.8')
        add(f'{p}/valuation/', 'hourly', '0.9')
        for a in ('gold', 'btc'):
            add(f'{p}/{a}/', 'daily', '0.9')
            add(f'{p}/{a}/etf.html', 'daily', '0.8')
        add(f'{p}/btc/signals.html', 'daily', '0.8')
        add(f'{p}/btc/exchanges.html', 'daily', '0.8')
        add(f'{p}/btc/arbitrage.html', 'daily', '0.9')
        add(f'{p}/btc/arbitrage-cross.html', 'daily', '0.9')
        add(f'{p}/btc/stablecoin.html', 'daily', '0.9')
        add(f'{p}/a-share/', 'weekly', '0.9')
        add(f'{p}/a-share/unlock/', 'daily', '0.9')
        add(f'{p}/hk/', 'daily', '0.9')
        add(f'{p}/hk/ipo/', 'daily', '0.9')
        add(f'{p}/hk/ipo-odds/', 'daily', '0.9')
        add(f'{p}/hk/ipo-grey/', 'daily', '0.9')
        if p:
            add(f'{p}/hk/bank-cards/', 'monthly', '0.8')
        add(f'{p}/us/', 'weekly', '0.9')
        add(f'{p}/industry/', 'monthly', '0.8')
        add(f'{p}/industry/memory/', 'monthly', '0.9')
        for _s in ('ai', 'optical', 'power'):
            add(f'{p}/industry/{_s}/', 'monthly', '0.9')
        add(f'{p}/industry/taiwan-revenue/', 'daily', '0.9')
        add(f'{p}/industry/tesla/', 'daily', '0.9')
        add(f'{p}/industry/cancer-vaccine/', 'daily', '0.9')
        add(f'{p}/industry/llm/', 'daily', '0.9')
        add(f'{p}/calculator/hk-ipo/', 'daily', '0.8')
        add(f'{p}/calculator/freedom.html', 'monthly', '0.8')
        add(f'{p}/calculator/fire-cities/', 'monthly', '0.9')
        add(f'{p}/calculator/options/', 'monthly', '0.8')
        add(f'{p}/a-share/new-funds/', 'daily', '0.9')
        add(f'{p}/calculator/', 'weekly', '0.9')
        for calc in ['portfolio','compound','fire','cost-of-living']:
            add(f'{p}/calculator/{calc}.html', 'monthly')
        add(f'{p}/about.html', 'monthly', '0.6')
        add(f'{p}/license.html', 'monthly', '0.5')
        add(f'{p}/contact.html', 'monthly', '0.5')
        # DeFi pages
        add(f'{p}/defi/', 'daily', '0.9')
        add(f'{p}/defi/chain/', 'daily', '0.8')
        for ch in DEFI_CHAINS: add(f'{p}/defi/chain/{ch["slug"].lower()}.html', 'daily')
        add(f'{p}/defi/protocol/', 'daily', '0.8')
        for pr in DEFI_PROTOCOLS: add(f'{p}/defi/protocol/{pr["slug"]}.html', 'daily')
        add(f'{p}/defi/guide/', 'weekly', '0.7')
        for g in DEFI_GUIDES: add(f'{p}/defi/guide/{g["slug"]}.html', 'monthly', '0.7')
        # CB pages
        add(f'{p}/cb/', 'daily', '0.9')
        for cb_slug in ['tanbing','shuangdi','zhuangu','qiangshu','xiaxiu','huishou','wangge']:
            add(f'{p}/cb/{cb_slug}.html', 'daily')
        # US Stock pages
        add(f'{p}/us-stock/', 'daily', '0.9')
        for us_slug in ['rsi','golden-cross','macd-rsi','bollinger','volume','oversold','kline']:
            add(f'{p}/us-stock/{us_slug}.html', 'daily')

    # Every S&P 500 / Nasdaq-100 stock without a template page (scripts/gen_us_stocks.py)
    have = {s["t"] for s in STOCKS} | {"MAR"}
    st_dir = os.path.join(OUT, 'stock')
    if os.path.isdir(os.path.join(st_dir, 'list')):
        add('/stock/list/', 'daily', '0.8')
        add('/zh/stock/list/', 'daily', '0.8')
        for fn in sorted(os.listdir(st_dir)):
            if fn.endswith('.html') and fn[:-5] not in have and fn != 'index.html':
                add(f'/stock/{fn}', 'daily', '0.6')
                add(f'/zh/stock/{fn}', 'daily', '0.6')

    # One page per Hong Kong IPO (scripts/gen_ipo_pages.py)
    ipo_dir = os.path.join(OUT, 'zh', 'hk', 'ipo')
    if os.path.isdir(ipo_dir):
        for fn in sorted(os.listdir(ipo_dir)):
            if fn[:5].isdigit():
                add(f'/hk/ipo/{fn}', 'daily', '0.6')
                add(f'/zh/hk/ipo/{fn}', 'daily', '0.6')

    # After-hours page (scripts/gen_afterhours.py)
    for lang_p in ('', '/zh'):
        if os.path.exists(os.path.join(OUT, lang_p.strip('/'), 'us', 'after-hours', 'index.html')):
            add(f'{lang_p}/us/after-hours/', 'hourly', '0.8')

    # US real estate (scripts/gen_realestate.py)
    for lang_p in ('', '/zh'):
        for sub in ('', 'zx-index/', 'map/', 'metros/'):
            if os.path.exists(os.path.join(OUT, lang_p.strip('/'), 'realestate', sub, 'index.html')):
                add(f'{lang_p}/realestate/{sub}', 'weekly', '0.8')
        m_dir = os.path.join(OUT, lang_p.strip('/'), 'realestate', 'metros')
        if os.path.isdir(m_dir):
            for sl in sorted(os.listdir(m_dir)):
                if os.path.exists(os.path.join(m_dir, sl, 'index.html')):
                    add(f'{lang_p}/realestate/metros/{sl}/', 'monthly', '0.6')

    # Monthly lockup pages (scripts/gen_unlock_months.py), Chinese only
    u_dir = os.path.join(OUT, 'zh', 'a-share', 'unlock')
    if os.path.isdir(u_dir):
        for fn in sorted(os.listdir(u_dir)):
            if len(fn) == 7 and fn[4] == '-' and os.path.exists(os.path.join(u_dir, fn, 'index.html')):
                add(f'/zh/a-share/unlock/{fn}/', 'daily', '0.6')

    # A-share stock pages (scripts/gen_a_stocks.py), Chinese only
    a_dir = os.path.join(OUT, 'zh', 'a-share', 'stock')
    if os.path.isdir(a_dir):
        add('/zh/a-share/stock/', 'daily', '0.8')
        for fn in sorted(os.listdir(a_dir)):
            if fn.endswith('.html') and fn[:6].isdigit():
                add(f'/zh/a-share/stock/{fn}', 'daily', '0.6')
            elif fn.endswith('.html') and fn != 'index.html':  # stock screens (scripts/gen_a_screens.py)
                add(f'/zh/a-share/stock/{fn}', 'daily', '0.8')

    # One page per listed convertible (scripts/gen_cb_bonds.py), Chinese only
    cb_dir = os.path.join(OUT, 'zh', 'cb')
    if os.path.isdir(cb_dir):
        for fn in sorted(os.listdir(cb_dir)):
            if fn.isdigit() and len(fn) == 6 and os.path.isdir(os.path.join(cb_dir, fn)):
                add(f'/zh/cb/{fn}/', 'daily', '0.6')

    # US credit card section (the 美卡推荐 project's deploy.py copies it in).
    # cards/go/ holds the outbound redirects: noindex, never listed.
    for lang_p in ('', '/zh'):
        for sec in ('cards', 'banking', 'miles', 'hotels', 'start'):
            top = os.path.join(OUT, lang_p.strip('/'), sec)
            for dp, dn, fns in os.walk(top):
                dn[:] = sorted(d for d in dn if d not in ('go', 'art'))
                rel = os.path.relpath(dp, top).replace(os.sep, '/')
                base = f'{lang_p}/{sec}/' + ('' if rel == '.' else rel + '/')
                for fn in sorted(fns):
                    if fn == 'index.html':
                        add(base, 'weekly', '0.9' if rel == '.' else '0.7')
                    elif fn.endswith('.html'):
                        # moved cards leave a noindex redirect page behind: not listed
                        with open(os.path.join(dp, fn), encoding='utf-8') as fh:
                            if 'name="robots" content="noindex' in fh.read(4000):
                                continue
                        add(base + fn, 'weekly', '0.7')

    # Blog posts are written by hand in content/blog/ and built by
    # scripts/gen_blog.py; list whatever it has produced.
    blog_dir = os.path.join(OUT, 'zh', 'blog')
    if os.path.isdir(blog_dir):
        add('/zh/blog/', 'weekly', '0.8')
        for fn in sorted(os.listdir(blog_dir)):
            if fn.endswith('.html') and fn != 'index.html':
                add(f'/zh/blog/{fn}', 'monthly', '0.7')
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(urls) + '\n</urlset>'
    page('sitemap.xml', xml)

def gen_static():
    page('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /cards/go/\nDisallow: /zh/cards/go/\nSitemap: {DOMAIN}/sitemap.xml\n')
    page('CNAME', 'zxcapitalgroup.com\n')
    page('.nojekyll', '')
    page('README.md', f'''# ZX Capital 珍兴资本

Investment Tools & Market Research Platform

🌐 [zxcapitalgroup.com](https://zxcapitalgroup.com)

## Features

- 📊 ETF Analysis ({len(ETFS)} ETFs)
- 📈 Stock Analysis ({len(STOCKS)} Stocks)
- 🪙 Crypto Tracking ({len(CRYPTOS)} Cryptos)
- 🧮 Investment Calculators (Portfolio, Compound Interest, FIRE)
- 🌍 Global Cost of Living (100+ cities)
- 🌐 Bilingual (English / 中文)

## SEO Optimized

Every page includes:
- Unique `<title>` and `<meta description>`
- Canonical URLs + hreflang tags
- JSON-LD structured data (Schema.org)
- Breadcrumb navigation
- sitemap.xml + robots.txt

## Tech Stack

- Pure HTML/CSS/JS (no framework)
- Static site generated by Python
- Hosted on GitHub Pages

## Generate Pages

```bash
python3 generate_site.py
```

---

© 2026 ZX Capital 珍兴资本
''')

# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    if os.path.exists(OUT):
        shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT, exist_ok=True)
    
    total_pages = 0
    
    for lang in ['en', 'zh']:
        l = '中文' if lang=='zh' else 'English'
        
        print(f"\n--- Generating {l} pages ---")
        
        gen_homepage(lang)
        total_pages += 1
        print(f"  ✓ Homepage")
        
        gen_index_page('etf', ETFS, lang)
        total_pages += 1
        for etf in ETFS:
            gen_etf_detail(etf, lang)
            total_pages += 1
        print(f"  ✓ {len(ETFS)} ETF pages + index")
        
        gen_index_page('stock', STOCKS, lang)
        total_pages += 1
        for s in STOCKS:
            gen_stock_detail(s, lang)
            total_pages += 1
        print(f"  ✓ {len(STOCKS)} Stock pages + index")
        
        gen_index_page('crypto', CRYPTOS, lang)
        total_pages += 1
        for c in CRYPTOS:
            gen_crypto_detail(c, lang)
            total_pages += 1
        print(f"  ✓ {len(CRYPTOS)} Crypto pages + index")
        
        gen_calculator_pages(lang)
        total_pages += 5
        print(f"  ✓ Calculator pages")
        
        gen_about(lang)
        total_pages += 1
        print(f"  ✓ About page")

        # DeFi pages
        gen_defi_dashboard(lang)
        total_pages += 1
        gen_defi_chain_index(lang)
        total_pages += 1
        for ch in DEFI_CHAINS:
            gen_defi_chain_page(ch, lang)
            total_pages += 1
        gen_defi_protocol_index(lang)
        total_pages += 1
        for pr in DEFI_PROTOCOLS:
            gen_defi_protocol_page(pr, lang)
            total_pages += 1
        gen_defi_guide_index(lang)
        total_pages += 1
        for g in DEFI_GUIDES:
            gen_defi_guide(g, lang)
            total_pages += 1
        print(f"  ✓ DeFi pages ({1 + 1 + len(DEFI_CHAINS) + 1 + len(DEFI_PROTOCOLS) + 1 + len(DEFI_GUIDES)} pages)")
    
    gen_sitemap()
    gen_static()
    total_pages += 4
    
    file_count = sum(len(files) for _, _, files in os.walk(OUT))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, files in os.walk(OUT) for f in files)
    
    print(f"\n{'='*50}")
    print(f"✅ Site generated successfully!")
    print(f"   Total HTML pages: {total_pages}")
    print(f"   Total files: {file_count}")
    print(f"   Total size: {size/1024:.0f} KB")
    print(f"   Output: {OUT}/")
    print(f"{'='*50}")
