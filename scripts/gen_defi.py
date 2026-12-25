"""DeFi pages (64: index, protocols, chains, guides, in two languages).

Words live in data/defi_pages.json; every number is read in the visitor's browser from
DeFiLlama (assets/zx/defi.js). Run after changing the words, the look or the site menu:
    python scripts/gen_defi.py
Needs no network. Not part of a scheduled job.
"""
import html
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
import generate_site as g  # noqa: E402
import gen_btc  # noqa: E402
import zx_ui  # noqa: E402

esc = html.escape
D = json.load(open(os.path.join(ROOT, "data", "defi_pages.json"), encoding="utf-8"))
CAT = {"Lending": "借贷", "DEX": "去中心化交易所", "Yield": "收益聚合", "Liquid Staking": "流动性质押", "Derivatives": "衍生品", "CDP": "稳定币抵押", "Perpetuals": "永续合约", "Yield Aggregator": "收益聚合", "Perps DEX": "永续合约"}
SITE = "https://zxcapitalgroup.com"


class Page:
    def __init__(self, lang):
        self.zh, self.lang, self.p = lang == "zh", lang, "/zh" if lang == "zh" else ""

    def T(self, a, b):
        return a if self.zh else b

    def crumbs(self, *more):
        """more: (name, path or None)."""
        items = [(self.T("首页", "Home"), self.p + "/"), ("DeFi", self.p + "/defi/")] + list(more)
        h = " <span>/</span> ".join(f'<a href="{u}">{esc(n)}</a>' if u and i < len(items) - 1 else f"<span>{esc(n)}</span>" for i, (n, u) in enumerate(items))
        ld = {"@type": "BreadcrumbList", "itemListElement": [dict({"@type": "ListItem", "position": i + 1, "name": n}, **({"item": SITE + u} if u and i < len(items) - 1 else {}))
                                                            for i, (n, u) in enumerate(items)]}
        return f'<div class="bc">{h}</div>', ld

    def dash(self, crumb, h1, sub, extra="", key=""):
        """First screen with every pool drawn, filters, figures and the table."""
        T = self.T
        opt = lambda xs: "".join(f'<option value="{v}"{" selected" if v == "10000000" else ""}>{t}</option>' for v, t in xs)  # noqa: E731
        f = (f'<div class="flt" id="flt"><input type="search" id="df-search" placeholder="{T("搜索代币或协议", "Token or protocol")}" aria-label="{T("搜索", "Search")}">'
             f'<select id="df-chain" aria-label="{T("链", "Chain")}"><option value="">{T("所有链", "All chains")}</option></select>'
             f'<select id="df-proto" aria-label="{T("协议", "Protocol")}"><option value="">{T("所有协议", "All protocols")}</option></select>'
             f'<select id="df-tvl" aria-label="TVL">{opt([("0", T("不限规模", "Any size")), ("1000000", T("锁仓 100 万美元以上", "TVL over $1M")), ("10000000", T("锁仓 1000 万美元以上", "TVL over $10M")), ("100000000", T("锁仓 1 亿美元以上", "TVL over $100M"))])}</select>'
             f'<select id="df-ptype" aria-label="{T("管理方式", "Management")}">{opt([("", T("被动与主动", "Passive and active")), ("passive", T("只看被动", "Passive only")), ("active", T("只看主动", "Active only"))])}</select>'
             f'<label><input type="checkbox" id="df-stable">{T("仅稳定币", "Stablecoins only")}</label><label><input type="checkbox" id="df-reliable">{T("仅高评分", "High score only")}</label></div>')
        th = "".join(f'<th{f" data-sort={k}" if k else ""}>{t}</th>' for k, t in
                     (("symbol", T("资金池", "Pool")), ("chain", T("链", "Chain")), ("apy", "APY"), ("tvlUsd", T("锁仓", "TVL")), ("score", T("评分", "Score")), ("", T("对比", "Compare"))))
        return (f'<header class="dtop"><div>{crumb}<h1>{esc(h1)}</h1><p class="sub">{esc(sub)}</p>{extra}</div>'
                f'<div class="dfig"><b class="n" id="fg">–</b><small>{T("筛选后的锁仓总额", "locked in the pools shown")}</small></div></header>{f}'
                f'<div class="sct" id="df-app"{key}><canvas id="sc" role="img" aria-label="{T("每个点是一个资金池，横轴锁仓规模，纵轴年化收益", "Every dot is a pool: size across, yield up")}"></canvas><p id="ld">{T("正在读取 DeFiLlama 的资金池数据", "Reading pools from DeFiLlama")}</p></div>'
                f'<div class="lgd"><span><i style="background:var(--sky)"></i>{T("稳定币池", "Stablecoin pools")}</span><span><i style="background:var(--violet)"></i>{T("其他资金池", "Other pools")}</span>'
                f'<span class="r">{T("越靠右规模越大，越靠上年化越高。点一个圆看详情。", "Further right is bigger, higher is richer. Pick a dot for details.")}</span></div>'
                f'<section class="tbl"><div class="kp" id="kp"><div><small>{T("资金池", "Pools")}</small><b>–</b></div><div><small>{T("按锁仓加权的年化", "TVL-weighted APY")}</small><b>–</b></div>'
                f'<div><small>{T("年化中位数", "Median APY")}</small><b>–</b></div><div><small>{T("最高年化", "Highest APY")}</small><b>–</b></div></div>'
                f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody id="tb"></tbody></table></div><div class="pag" id="pg"></div>'
                f'<p class="nt">{T("年化条的紫色是基础收益，黄色是代币奖励。评分满分 6：规模三档各 1 分，有基础收益、稳定币、7 日无常损失低各 1 分。", "In the APY bar, violet is the base yield and amber is token rewards. The score is out of 6: one point for each of three size steps, a base yield, stablecoins, and a low 7-day impermanent loss.")}</p></section>'
                '<dialog id="dg"></dialog><div class="cmp" id="cmp"></div>')

    def protos(self, rows, h=2):
        return '<div class="lst">' + "".join(
            f'<a href="{self.p}/defi/protocol/{x["slug"]}.html" data-k="project:{x["key"]}"><h{h + 1}>{esc(x[self.lang]["h1"])}</h{h + 1}><span class="n"></span><small>{CAT.get(x["cat"], x["cat"]) if self.zh else x["cat"]}</small>'
            f'<p>{esc(x[self.lang]["about"])}</p></a>' for x in rows) + "</div>"

    def chains(self, h=2):
        return '<div class="lst">' + "".join(
            f'<a href="{self.p}/defi/chain/{x["slug"]}.html" data-k="chain:{x["key"]}"><h{h + 1}>{esc(x[self.lang]["name"])}</h{h + 1}><span class="n"></span>'
            f'<p>{esc(x[self.lang]["about"])}</p></a>' for x in D["chains"]) + "</div>"

    def guides(self, skip="", h=2):
        return '<div class="lst gd">' + "".join(
            f'<a href="{self.p}/defi/guide/{x["slug"]}.html"><h{h + 1}>{esc(x[self.lang]["h1"])}</h{h + 1}><p>{esc(x[self.lang]["sub"])}</p></a>'
            for x in D["guides"] if x["slug"] != skip) + "</div>"

    def risk(self):
        return ('<p class="rk">' + self.T("流动性池和 DeFi 协议有智能合约漏洞、无常损失、价格波动和协议本身的风险。数据来自 DeFiLlama，过去的收益不代表未来，只投入亏得起的钱。仅供研究参考，不构成投资建议。",
                                          "Liquidity pools and DeFi protocols carry contract, impermanent-loss, price and protocol risk. Data from DeFiLlama; past yields say nothing certain about future ones. Only commit money you can afford to lose. For research only, not investment advice.") + "</p>")

    def write(self, rel, m, body, crumb_ld):
        path = f"{self.p}/defi/" + ("" if rel == "index.html" else rel[:-10] if rel.endswith("/index.html") else rel)
        ld = {"@context": "https://schema.org", "@graph": [crumb_ld] + [{k: v for k, v in x.items() if k != "@context"} for x in m["ld"]]}
        zx_ui.page(self.lang, m["title"], m["desc"], path, f'<main class="df">{gen_btc.tabs("/defi/", self.zh, rel == "index.html") if rel == "index.html" else ""}{body}{self.risk()}</main>', "defi", {}, current="/defi/", ld=ld, css=("btabs.css", "shr.css"))

    def il_chart(self):
        """Loss against simply holding, for a 50/50 pool: 2*sqrt(r)/(1+r)-1."""
        T, W, H = self.T, 1000, 300
        X = lambda r: math.log(r * 7) / math.log(49) * W  # noqa: E731
        f = lambda r: (2 * math.sqrt(r) / (1 + r) - 1) * 100  # noqa: E731
        Y = lambda v: 30 - v / 36 * (H - 40)  # noqa: E731
        rs = [49 ** (i / 120) / 7 for i in range(121)]
        line = " ".join(f"{X(r):.1f},{Y(f(r)):.1f}" for r in rs)
        mark = "".join(f'<span style="left:{X(r) / 10:.1f}%;top:{Y(f(r)) / H * 100:.1f}%"><b class="n">{f"−{-f(r):.1f}" if f(r) < -.01 else "0"}%</b><small>{t}</small></span>' for r, t in
                       ((.25, T("跌 75%", "down 75%")), (.5, T("跌一半", "halves")), (1, T("价格不变", "unchanged")), (2, T("翻倍", "doubles")), (4, T("涨到 4 倍", "4x"))))
        return (f'<div class="il" role="img" aria-label="{T("无常损失随价格变化的曲线", "Impermanent loss against the price move")}"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none">'
                f'<polygon points="0,30 {line} {W},30"/><line x1="0" x2="{W}" y1="30" y2="30"/><polyline points="{line}"/></svg>{mark}</div>'
                f'<p class="cap">{T("两种代币各一半的池子里，其中一种价格变动之后，比单纯拿着少赚多少（不计手续费）。", "In a 50/50 pool, how much less you end up with than by simply holding, after one token moves in price (before fees).")}</p>')

    def run(self):
        T, L = self.T, self.lang
        P = D["pages"]
        sec = lambda t, body, more="", cls="": f'<section{f" class={cls}" if cls else ""}><div class="hd"><h2>{t}</h2>{more}</div>{body}</section>'  # noqa: E731
        go = lambda u, t: f'<a class="go" href="{self.p}{u}">{t}</a>'  # noqa: E731
        m = P["index.html"][L]
        c, ld = self.crumbs()
        self.write("index.html", m, self.dash("", m["h1"], m["sub"]) + f'<section class="tl"><h2 id="tlh">{T("DeFi 锁仓总额", "Value locked in DeFi")}</h2><p class="sub" id="tls"></p><svg id="tlv" role="img" aria-label="{T("DeFi 锁仓总额走势", "Value locked in DeFi over time")}"></svg></section>' + sec(T("按链看", "By chain"), self.chains())
                   + sec(T("按协议看", "By protocol"), self.protos(D["protocols"][:6]), go("/defi/protocol/", T("全部协议", "All protocols")), "light")
                   + sec(T("先弄懂再投", "Understand it first"), self.guides()), ld)
        for kind, name, rows in (("protocol", T("协议", "Protocols"), self.protos(D["protocols"], 1)), ("chain", T("链", "Chains"), self.chains(1)), ("guide", T("指南", "Guides"), self.guides(h=1))):
            m = P[f"{kind}/index.html"][L]
            c, ld = self.crumbs((name, None))
            self.write(f"{kind}/index.html", m, f'<header class="dtop"><div>{c}<h1>{esc(m["h1"])}</h1><p class="sub">{esc(m["sub"])}</p></div></header><section class="one">{rows}</section>', ld)
            for x in D[kind + "s"]:
                m = x[L]
                c, ld = self.crumbs((name, f"{self.p}/defi/{kind}/"), (x[L].get("name") or m["h1"], None))
                if kind == "guide":
                    b = (f'<header class="dtop"><div>{c}<h1>{esc(m["h1"])}</h1><p class="sub">{esc(m["sub"])}</p></div></header>'
                         + (self.il_chart() if x["slug"] == "impermanent-loss" else "") + f'<article class="art">{m["body"]}</article>'
                         + sec(T("更多指南", "More guides"), self.guides(x["slug"]), go("/defi/", T("看实时收益", "See live yields")), "light"))
                else:
                    ex = f'<a class="go" href="{x["url"]}" target="_blank" rel="nofollow noopener">{T("访问官网", "Official site")}</a>' if kind == "protocol" else ""
                    same = [y for y in D["protocols"] if y["cat"] == x.get("cat") and y is not x] if kind == "protocol" else []
                    b = self.dash(c, m["h1"], m["about"], ex, f' data-{kind}="{esc(x["key"])}"')
                    if len(same) >= 2:
                        b += sec(T("同类协议", "Similar protocols"), self.protos(same[:4]), go("/defi/protocol/", T("全部协议", "All protocols")), "light")
                self.write(f'{kind}/{x["slug"]}.html', m, b, ld)


if __name__ == "__main__":
    g.OUT = ROOT
    for _l in ("zh", "en"):
        Page(_l).run()
