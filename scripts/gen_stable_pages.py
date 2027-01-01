# -*- coding: utf-8 -*-
"""/btc/stablecoin/<platform>.html (+ /zh/): one page for each place that pays interest on dollar stablecoins.

    python scripts/gen_stable_pages.py     offline, from data/stable.json and data/stable_more.json; gen_stable.py runs it too

Rates, averages, monthly figures, collateral and cash are worked out afresh each time. What is written by hand comes from the
platforms' own pages, read on 1 January 2027 (the links at the foot of each page), and wants another look when one of them
changes its product: fees, who can use it, how long a withdrawal takes, Coinbase One's price (PLAN below).
"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_arb  # noqa: E402
import gen_btc as B  # noqa: E402
import gen_stable as G  # noqa: E402

BASE = "/btc/stablecoin/"
ORDER = ["robinhood", "coinbase", "kraken", "ethena", "maple", "sky", "spark", "aave", "jupiter"]
SLUG = {"robinhood": "robinhood-usdg", "coinbase": "coinbase-usdc", "kraken": "kraken-usdc", "ethena": "ethena-susde", "maple": "maple-syrupusdc",
        "sky": "sky-susds", "spark": "spark-usdt", "aave": "aave-usdc-usdt", "jupiter": "jupiter-lend-usdc"}
KEYS = {"robinhood": ["rh"], "coinbase": ["cbo", "cbh", "cbp"], "kraken": ["kra", "krb", "kro"], "ethena": ["ena"], "maple": ["mapg", "map"],
        "sky": ["sky"], "spark": ["spt"], "aave": ["aac", "aat"], "jupiter": ["jup"]}
NAME = {"robinhood": "Robinhood", "coinbase": "Coinbase", "kraken": "Kraken", "ethena": "Ethena", "maple": "Maple", "sky": "Sky", "spark": "Spark", "aave": "Aave", "jupiter": "Jupiter"}
OF = {k: pl for pl, ks in KEYS.items() for k in ks}
PLAN = (4.99, 49.99, "1 月 1 日", "January 1")   # Coinbase One Basic: dollars a month, a year, when coinbase.com/one was read

COL = {"USDe": ("Ethena 发行的美元稳定币", "Ethena's dollar stablecoin"), "mGLO": ("Midas 代币，底层是 Fasanara 的私募信贷", "Midas token on Fasanara's private credit"),
       "wFalconX": ("借给券商 FalconX 的贷款份额", "A share of loans to the broker FalconX"), "PRIME": ("Hastra 代币，底层是 Figure 的房屋净值贷款", "Hastra token on Figure's home-equity loans"),
       "syrupUSDG": ("Maple 的机构贷款份额", "A share of Maple's loans to institutions"), "syrupUSDC": ("Maple 的机构贷款份额", "A share of Maple's loans to institutions"),
       "spUSDG": ("Spark 的储蓄份额", "Spark's savings token"), "sUSDe": ("质押后的 USDe", "Staked USDe"),
       "cbBTC": ("Coinbase 托管的比特币", "Bitcoin held by Coinbase"), "cbETH": ("Coinbase 质押的以太坊", "Ether staked by Coinbase"), "WETH": ("以太坊", "Ether"),
       "wstETH": ("Lido 质押的以太坊", "Ether staked through Lido"), "cbXRP": ("Coinbase 托管的瑞波币", "XRP held by Coinbase"), "cbZEC": ("Coinbase 托管的大零币", "Zcash held by Coinbase"),
       "JitoSOL": ("Jito 质押的 SOL", "SOL staked through Jito")}
COIN = {"cbBTC", "cbETH", "WETH", "wstETH", "cbXRP", "cbZEC", "JitoSOL", "cbDOGE", "cbADA", "cbLTC"}


def url(pl):
    return BASE + SLUG[pl] + ".html"


def series(q):
    """(day number, interest, rewards) for each day on record, without the zeros some begin with or the days DefiLlama missed."""
    d = [(i, x, y or 0) for i, (x, y) in enumerate(zip(q["b"], q["r"])) if x is not None]
    while d and d[0][1] + d[0][2] <= 0:
        d.pop(0)
    if d:   # the day still running: the rate shown at the top
        d[-1] = (d[-1][0], q["apy"] - d[-1][2], d[-1][2])
    return d


def avg(v):
    return sum(v) / len(v) if v else None


class C:
    """What a page needs: the figures, the language, and short ways to write them."""

    def __init__(self, lang, D, M):
        self.zh, self.D, self.M = lang == "zh", D, M
        self.P = {k: D["p"][k] for k in G.R if k in D["p"]}
        self.P["cbo"] = G.members(D)
        self.tb = gen_arb.cash()
        self.when = dt.datetime.strptime(D["updated"], "%Y-%m-%dT%H:%MZ")
        self.bj = self.when + dt.timedelta(hours=8)
        self.d0 = dt.date(1970, 1, 1) + dt.timedelta(days=D["first"])
        self.now = (self.bj if self.zh else self.when).date()

    def T(self, a, b):
        return a if self.zh else b

    def day(self, d, year=True):
        return (f"{d.year} 年 " if year else "") + f"{d.month} 月 {d.day} 日" if self.zh else f"{d:%B} {d.day}" + (f", {d.year}" if year else "")

    def nm(self, k):
        n = self.T(*G.R[k][0])
        return n if G.R[k][1] in n else f"{n} {G.R[k][1]}"

    def apy(self, k):
        return G.two(self.P[k]["apy"]) + "%"

    def mean(self, k, w):
        """Average of the last w days; None when the product is younger."""
        d, n = series(self.P[k]), len(self.P[k]["b"])
        return avg([x + y for i, x, y in d if i >= n - w]) if d and d[0][0] <= n - w else None

    def start(self, k):
        return self.d0 + dt.timedelta(days=series(self.P[k])[0][0])

    def ends(self, k):
        """Lowest and highest day on record (a year at most): ((rate, date), (rate, date))."""
        t = [(round(x + y, 2), self.d0 + dt.timedelta(days=i)) for i, x, y in series(self.P[k])]
        return min(t), max(t), len(t)

    def fresh(self, x):
        """A part of stable_more.json, unless it is missing or older than four days."""
        if not x or not x.get("at"):
            return None
        return x if (self.when - dt.datetime.strptime(x["at"], "%Y-%m-%dT%H:%MZ")).total_seconds() < 4 * 86400 else None

    def vault(self, k):
        return self.fresh(self.M.get("v", {}).get(k))

    def usd(self, v):
        return B.usd(v, self.zh)


def stats(c, k):
    """One sentence on how the rate has behaved."""
    (lo, ld), (hi, hd), n = c.ends(k)
    a30, a90 = c.mean(k, 30), c.mean(k, 90)
    span = c.T("过去一年" if n > 360 else f"{c.day(c.start(k))}有记录以来", "Over the past year" if n > 360 else f"Since records begin on {c.day(c.start(k))}")
    av = [x for x in ((c.T("近 30 天平均", "30-day average"), a30), (c.T("近 90 天平均", "90-day average"), a90)) if x[1] is not None]
    s = c.T("，", ", ").join(f"{t} {G.two(v)}%" for t, v in av)
    return ((s + c.T("。", ". ")) if s else "") + c.T(f"{span}，最低 {G.two(lo)}%（{c.day(ld)}），最高 {G.two(hi)}%（{c.day(hd)}）。", f"{span}, the low was {G.two(lo)}% ({c.day(ld)}) and the high {G.two(hi)}% ({c.day(hd)}).")


def months(c, ks):
    """Month by month, newest first. One product: average, low, high, interest, rewards. Several: an average each."""
    T, S = c.T, {k: series(c.P[k]) for k in ks}
    M = {}
    for k, v in S.items():
        for i, x, y in v:
            d = c.d0 + dt.timedelta(days=i)
            M.setdefault((d.year, d.month), {}).setdefault(k, []).append((x, y))
    keys = sorted(M, reverse=True)[:12]
    last = c.d0 + dt.timedelta(days=len(c.P[ks[0]]["b"]) - 1)

    def lab(m):
        s = T(f"{m[0]} 年 {m[1]} 月", f"{dt.date(m[0], m[1], 1):%b %Y}")
        return s + (T(f"<small>到 {last.day} 日</small>", f"<small>to the {last.day}{'th' if 10 < last.day < 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(last.day % 10, 'th')}</small>") if m == (last.year, last.month) else "")
    if len(ks) == 1:
        k = ks[0]
        rew = any(y >= .05 for m in keys for _x, y in M[m].get(k, []))
        head = [T("月份", "Month"), T("平均", "Average"), T("最低", "Low"), T("最高", "High")] + ([T("利息", "Interest"), T("奖励", "Rewards")] if rew else []) + [T("一万美元当月赚", "$10,000 earned")]
        body = []
        for m in keys:
            v = M[m].get(k)
            if not v:
                continue
            t = [x + y for x, y in v]
            body.append([lab(m), f"<b>{avg(t):.2f}%</b>", f"{min(t):.2f}%", f"{max(t):.2f}%"] + ([f"{avg([x for x, _ in v]):.2f}%", f"{avg([y for _, y in v]):.2f}%"] if rew else []) + [f"${sum(t) / 365 * 100:,.1f}"])
    else:
        def short(k):   # the platform is in the page's heading
            n = T(*G.R[k][0]).replace(NAME[OF[k]], "").strip()
            return n[:1].upper() + n[1:] if n and not n.startswith("syrup") else n or G.R[k][1]
        head = [T("月份", "Month")] + [short(k) for k in ks]
        body = [[lab(m)] + [(f"<b>{avg([x + y for x, y in M[m][k]]):.2f}%</b>" if k in M[m] else "—") for k in ks] for m in keys]
    return ('<div class="ymw"><table class="ym"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<{'th' if not i else 'td'}>{x}</{'th' if not i else 'td'}>" for i, x in enumerate(r)) + "</tr>" for r in body) + "</tbody></table></div>")


def lent(c, k):
    """Bars: what the vault's borrowers have pledged, largest first."""
    v = c.vault(k)
    if not v or not v["m"]:
        return ""
    T, tot = c.T, v["assets"]
    top = [m for m in v["m"] if m[2] / tot >= .002]
    mx = top[0][2]
    rows = "".join(f'<div><span><b>{s or T("无抵押品", "No collateral")}</b><small>{T(*COL.get(s, ("", "")))}</small></span><i><u style="width:{u / mx * 100:.1f}%"></u></i><b class="t">{u / tot * 100:.1f}%</b>'
                   f'<span class="n">{c.usd(u)}</span><span class="n" data-l="{T("清算线 ", "Sold at ")}">{lt:g}%</span><span class="n">{ut:.0f}%</span></div>' for s, lt, u, ut in top)
    return (f'<div class="yb"><div class="h"><span>{T("借款人押的是什么", "What borrowers pledged")}</span><span></span><span>{T("占金库", "Share")}</span><span>{T("金额", "Amount")}</span><span>{T("清算线", "Sold at")}</span><span>{T("已借出", "Lent out")}</span></div>{rows}</div>')


def share(c, k, sym=None):
    """Share of the vault lent against crypto coins, or against one collateral."""
    v = c.vault(k)
    if not v or not v["assets"]:
        return None
    return sum(m[2] for m in v["m"] if (m[0] == sym if sym else m[0] in COIN)) / v["assets"] * 100


def cash(c, k):
    v = c.vault(k)
    return None if not v or v.get("cash") is None else (v["cash"], v["cash"] / v["assets"] * 100)


# ---------------------------------------------------------------- the words, platform by platform
def robinhood(c):
    T, q = c.T, c.P["rh"]
    ue, ca = share(c, "rh", "USDe"), cash(c, "rh")
    sy = share(c, "rh", "syrupUSDG")
    return dict(
        h1=T("Robinhood Earn USDG 收益率", "Robinhood Earn USDG rate"),
        title=T("Robinhood Earn USDG 收益率今日多少：年化、历史走势、风险 | 珍兴资本", "Robinhood Earn USDG Rate Today: APY, History and Risks | ZX Capital"),
        desc=T(f"Robinhood Earn 的 USDG 现在年化 {c.apy('rh')}，其中利息 {G.one(q['base'])}%、奖励 {G.one(q['rew'])}%。每月平均、最高最低、钱借给了谁、怎么取出、风险和常见问题，每几小时更新。",
               f"Robinhood Earn pays {c.apy('rh')} a year on USDG now: {G.one(q['base'])}% interest plus {G.one(q['rew'])}% rewards. Monthly history, who borrows the money, withdrawals and risks. Updated every few hours."),
        lead=T(f"截至 {c.day(c.now)}，在 Robinhood 里借出 USDG，年化是 {c.apy('rh')}：借款人付的利息 {G.one(q['base'])}%，平台加的奖励 {G.one(q['rew'])}%。官网写的是“约 7%”，这里是链上金库每天的实际数。",
               f"As of {c.day(c.now)}, lending USDG through Robinhood pays {c.apy('rh')} a year: {G.one(q['base'])}% is interest from borrowers and {G.one(q['rew'])}% is rewards on top. Robinhood quotes an estimated 7%; these are the vault's actual daily figures."),
        money=T("你的 USDG 进了 Morpho 上的一个金库，由 Steakhouse Financial 管理，在 Robinhood 自己的链上。借款人必须押上比借款更值钱的东西，跌破清算线就会被卖掉还钱。"
                + (f"现在 {ue:.0f}% 的钱借给了押 USDe 的人，{sy:.0f}% 借给了押 Maple 贷款份额的人，几乎没有比特币和以太坊。也就是说，这份利息主要靠 Ethena 和 Maple 这两家站得住。" if ue and sy else ""),
                "Your USDG goes into a vault on Morpho, run by Steakhouse Financial on Robinhood's own chain. Borrowers must pledge something worth more than the loan, which is sold to repay you if it falls to the line shown."
                + (f" Right now {ue:.0f}% of the money is lent against USDe and {sy:.0f}% against a share of Maple's loans, with almost no bitcoin or ether. So this interest rests mainly on Ethena and Maple holding up." if ue and sy else "")),
        how=[(T("1. 买 USDG", "1. Buy USDG"), T("USDG 是 Paxos 发行的美元稳定币。用账户里的现金买，或者用已有的 USDG。", "USDG is a dollar stablecoin issued by Paxos. Use cash in the account, or USDG you already hold.")),
             (T("2. 转进自管钱包", "2. Move it to a self-custody wallet"), T("App 会替你建一个自管钱包，密钥由第三方 Privy 的安全环境保管。从这一步起，币不在 Robinhood 手里，它也没法替你撤回。", "The app creates one for you, with the key kept in a secure enclave run by a third party, Privy. From here on Robinhood does not hold the coins and cannot reverse anything.")),
             (T("3. 每天计息", "3. Earn every day"), T("利息实时累计，自动滚进本金。没有锁定期，随时可以申请取出。", "Interest builds up in real time and compounds. There is no lock-up and you can ask for it back at any time."))],
        facts=[(T("金库", "Vault"), "Steakhouse USDG, Morpho, Robinhood Chain"), (T("合约地址", "Contract"), "0xBeEff033F34C046626B8D0A041844C5d1A5409dd"),
               (T("费用", "Fees"), T("Robinhood 写明不收费，链上这个金库的管理费也是零", "Robinhood says none, and the vault's own fee on chain is zero")),
               (T("锁定期", "Lock-up"), T("没有", "None")),
               (T("多久能取", "Getting out"), T("随时申请，金库里要有余钱", "Any time, if the vault has cash") + (T(f"。现在有 {c.usd(ca[0])}，占 {ca[1]:.0f}%", f". It has {c.usd(ca[0])} now, {ca[1]:.0f}% of the money in it") if ca else "")),
               (T("谁能用", "Who can use it"), T("美国用户，纽约州除外", "US customers, except in New York")),
               (T("保险", "Insurance"), T("有一份伦敦劳合社和 RELM 承保的保险，只管黑客攻击和合约漏洞，有上限和除外条款；借贷亏损不赔。没有 FDIC 和 SIPC 保障", "A policy underwritten by Lloyd's of London and RELM may cover hacks and contract exploits, within limits; lending losses are not covered. No FDIC or SIPC protection")),
               (T("关账户", "Closing the account"), T("钱还借在外面时不能关闭 Robinhood 账户", "You cannot close a Robinhood account while money is still lent out"))],
        risks=[(T("奖励一停，收益少一半", "Without rewards it is about half"), T(f"现在收益的 {q['rew'] / q['apy'] * 100:.0f}% 是奖励，不是借款人付的。奖励停了，就只剩 {G.one(q['base'])}% 左右。Robinhood 在披露里写明，利率不固定，可能降到零。", f"Rewards make up {q['rew'] / q['apy'] * 100:.0f}% of the yield now and do not come from borrowers. Without them about {G.one(q['base'])}% is left. Robinhood's disclosure says the rate is not fixed and can drop to zero.")),
               (T("抵押品集中", "Few kinds of collateral"), T("大部分贷款押的是 USDe 这类带收益的美元代币。它们平时很稳，可一旦脱钩，会同时影响所有贷款。", "Most loans are backed by yield-bearing dollar tokens such as USDe. They are steady in normal times, but if one loses its peg, many loans are hit at once.")),
               (T("挤兑时取不出", "A rush for the exit"), T("金库平时只留一成左右的现金。很多人同时取，就要等借款人还钱。", "The vault usually keeps about a tenth in cash. If many people leave together, you wait for borrowers to repay."))],
        qas=[(T("Robinhood Earn 的 7% 是固定的吗？", "Is the 7% on Robinhood Earn fixed?"), T(f"不是。Robinhood 写的是“估计”，并说明利率随时会变。{stats(c, 'rh')}", f"No. Robinhood calls it an estimate and says it can change at any time. {stats(c, 'rh')}")),
             (T("一万美元放一年能赚多少？", "What does $10,000 earn in a year?"), T(f"按现在的 {c.apy('rh')} 算，约 {q['apy'] * 100:,.0f} 美元；只算利息、不算奖励，约 {q['base'] * 100:,.0f} 美元。利率会变，这只是按今天的数推算。", f"About ${q['apy'] * 100:,.0f} at today's {c.apy('rh')}, or about ${q['base'] * 100:,.0f} from interest alone. The rate moves, so treat it as today's figure carried forward.")),
             (T("纽约州能用吗？", "Does it work in New York?"), T("不能。Robinhood 说明 USDG 在纽约州不可用，当地用户的 App 里看不到这个功能。", "No. Robinhood says USDG is not available in New York, and the feature does not appear in the app there.")),
             (T("和 Coinbase 借出 USDC 比，哪个高？", "How does it compare with lending USDC on Coinbase?"), T(f"现在 Robinhood 是 {c.apy('rh')}，Coinbase 高收益档是 {c.apy('cbh')}，Coinbase One 会员约 {c.apy('cbo')}。两家的金库都由 Steakhouse 管理，抵押品也很像，都以 USDe 为主。", f"Robinhood is at {c.apy('rh')}, Coinbase's high-yield option at {c.apy('cbh')}, and about {c.apy('cbo')} for Coinbase One members. Steakhouse runs both vaults and the collateral is similar, mostly USDe.")),
             (T("这是存款吗，有没有保险？", "Is it a deposit? Is it insured?"), T("不是存款。没有 FDIC、SIPC 保障。Robinhood 买的商业保险只针对黑客和合约漏洞，不赔借贷亏损。", "It is not a deposit and has no FDIC or SIPC protection. The commercial policy Robinhood describes is for hacks and contract exploits, not for loans that go bad."))],
        src=[("Robinhood Earn", "https://robinhood.com/us/en/support/articles/crypto-earn/"), ("Steakhouse USDG", "https://www.steakhouse.financial/docs/products/robinhood/steakhouse-usdg")])


def coinbase(c):
    T, h, m = c.T, c.P["cbh"], c.P["cbo"]
    ue, co = share(c, "cbh", "USDe"), share(c, "cbh")
    ca, cp = cash(c, "cbh"), cash(c, "cbp")
    gap = m["apy"] - h["apy"]
    need = PLAN[1] / (gap / 100) if gap > .05 else None
    return dict(
        h1=T("Coinbase USDC 借出利率", "Coinbase USDC lending rate"),
        title=T("Coinbase USDC 借出利率今日多少：会员、高收益、稳健三档对比 | 珍兴资本", "Coinbase USDC Lending Rate Today: APY, History, Coinbase One Boost | ZX Capital"),
        desc=T(f"Coinbase 借出 USDC：高收益档 {c.apy('cbh')}，稳健档 {c.apy('cbp')}，Coinbase One 会员约 {c.apy('cbo')}。每月平均、会员费多少能回本、钱借给了谁、怎么取，每几小时更新。",
               f"Lending USDC on Coinbase pays {c.apy('cbh')} in the high-yield vault, {c.apy('cbp')} in the standard one and about {c.apy('cbo')} for Coinbase One members. History, collateral, break-even."),
        lead=T(f"截至 {c.day(c.now)}，在 Coinbase 借出 USDC，高收益档年化 {c.apy('cbh')}，稳健档 {c.apy('cbp')}，Coinbase One 会员约 {c.apy('cbo')}。利率一直在浮动，随借款需求变化。",
               f"As of {c.day(c.now)}, lending USDC on Coinbase pays {c.apy('cbh')} a year in the high-yield vault, {c.apy('cbp')} in the standard vault, called Prime, and about {c.apy('cbo')} for Coinbase One members. The rate floats with borrowing demand."),
        money=T("两档都是 Morpho 上的金库，在 Base 链上，由 Steakhouse Financial 管理，差别在于借给谁。"
                + (f"高收益档现在 {ue:.0f}% 的钱借给了押 USDe 的人，其余多是私募信贷代币，押比特币等加密货币的只占 {co:.0f}%。" if ue is not None else "")
                + "稳健档只接受比特币和以太坊一类的抵押，所以利率低一截。",
                "Both options are vaults on Morpho, on the Base chain, run by Steakhouse Financial. The difference is who they lend to."
                + (f" The high-yield vault has {ue:.0f}% of its money lent against USDe and most of the rest against private-credit tokens; bitcoin and other coins back only {co:.0f}%." if ue is not None else "")
                + " The standard vault takes only bitcoin and ether as collateral, which is why it pays less."),
        lent2=("cbp", T("稳健档", "Standard vault (Prime)"), T("高收益档", "High-yield vault")),
        how=[(T("1. 选一个金库", "1. Pick a vault"), T("App 里进“现金”，找到“借出”，选稳健或高收益。每个金库页都写着余钱和抵押品。", "In the app open Cash, then Lending, and choose the standard or the high-yield vault. Each page lists its cash and collateral.")),
             (T("2. 存入 USDC", "2. Deposit USDC"), T("第一次会建一个自管钱包，用来签交易。每人最多同时借出 500 万 USDC。", "The first time, it sets up a self-custody wallet to sign with. The limit is $5 million USDC lent out at any time.")),
             (T("3. 领奖励", "3. Collect rewards"), T("利息自动累计。Coinbase 加的 USDC 奖励直接进余额；MORPHO 代币满 1 美元后要自己点领取，也可以打开自动换成 USDC 再借出。", "Interest adds up by itself. Coinbase's USDC boost goes straight to your balance. MORPHO tokens have to be claimed once they reach $1, or set to convert and lend automatically."))],
        facts=[(T("高收益档金库", "High-yield vault"), "Steakhouse High Yield USDC Edition, 0xbeeff2490FEffa212faC2f6553682C219E6a8845"), (T("稳健档金库", "Standard vault (Prime)"), "Steakhouse USDC, 0xbeeF010f9cb27031ad51e3333f9aF9C6B1228183"),
               (T("费用", "Fees"), T("两个金库都从利息里抽 25%，页面上的利率已经扣掉", "Both vaults keep 25% of the interest; the rates here are after that")),
               (T("上限", "Limit"), T("同时最多借出 500 万 USDC", "$5 million USDC lent out at any time")),
               (T("多久能取", "Getting out"), T("通常即时，余钱不够就要等", "Usually at once; you wait if the vault is short of cash")
                + (T(f"。现在能取的：高收益档 {c.usd(ca[0])}（{ca[1]:.0f}%）", f". Available now: {c.usd(ca[0])} in high yield ({ca[1]:.0f}%)") if ca else "") + (T(f"，稳健档 {c.usd(cp[0])}（{cp[1]:.0f}%）", f", {c.usd(cp[0])} in standard ({cp[1]:.0f}%)") if cp else "")),
               (T("谁能用", "Who can use it"), T("看所在地区，纽约州居民不能用，加拿大部分用户可以", "Depends on where you live. Not New York residents; some customers in Canada can")),
               (T("报税", "Tax"), T("Coinbase 不为这部分收益出 1099，要自己记账", "Coinbase issues no 1099 for these rewards, so keep your own records")),
               (T("Coinbase One 价格", "Coinbase One price"), T(f"Basic 每月 {PLAN[0]} 美元或每年 {PLAN[1]} 美元（{PLAN[2]}官网）", f"Basic is ${PLAN[0]} a month or ${PLAN[1]} a year ({PLAN[3]}, coinbase.com)"))],
        extra=(T("开会员划不划算", "Is Coinbase One worth it for the rate?"),
               T(f"会员利率现在比链上高收益档高 {G.two(gap)} 个百分点。按 Basic 年费 {PLAN[1]} 美元算，存入超过约 {need:,.0f} 美元，多出来的利息才够付会员费。存 1 万美元，一年多赚约 {gap * 100:,.0f} 美元，扣掉年费剩约 {gap * 100 - PLAN[1]:,.0f} 美元。会员另外还有免交易费等权益，没有算进来。开通前先在 App 里确认你的档位包含借出加成。",
                 f"Members now get {G.two(gap)} points more than the high-yield vault pays on chain. At the Basic plan's ${PLAN[1]} a year, the extra interest covers the fee once you lend more than about ${need:,.0f}. On $10,000 it adds about ${gap * 100:,.0f} a year, or about ${gap * 100 - PLAN[1]:,.0f} after the fee. Other perks, such as zero trading fees, are not counted. Check in the app that your plan includes the lending boost before you pay for it.")) if need and gap * 100 > PLAN[1] else None,
        risks=[(T("高收益档不是押比特币", "High yield is not backed by bitcoin"), T("它主要借给押 USDe 和私募信贷代币的人。Coinbase 自己也写明，这类抵押品有脱钩、信用和波动风险，亏损可能比稳健档大。", "It lends mostly against USDe and private-credit tokens. Coinbase itself says such assets carry peg, credit and volatility risk, and a higher risk of loss than bitcoin and ether.")),
               (T("坏账由存款人分摊", "Lenders share bad debt"), T("抵押品跌得太快、来不及卖，亏空按比例摊给金库里所有人，你的余额会变少。", "If collateral falls faster than it can be sold, the shortfall is spread over everyone in the vault and your balance goes down.")),
               (T("奖励会变", "Rewards change"), T(f"链上利率里有 {G.one(h['rew'])} 个百分点是 USDC 和 MORPHO 奖励，会员加成也是推广。两样都可能随时调整。", f"{G.one(h['rew'])} points of the on-chain rate are USDC and MORPHO rewards, and the member boost is a promotion too. Either can change at any time."))],
        qas=[(T("Coinbase 借出 USDC 现在多少利率？", "What is the Coinbase USDC lending rate now?"), T(f"截至 {c.day(c.now)}，高收益档 {c.apy('cbh')}，稳健档 {c.apy('cbp')}，Coinbase One 会员约 {c.apy('cbo')}。高收益档{stats(c, 'cbh')}", f"As of {c.day(c.now)}: {c.apy('cbh')} in the high-yield vault, {c.apy('cbp')} in the standard vault and about {c.apy('cbo')} for Coinbase One members. For high yield: {stats(c, 'cbh')}")),
             (T("会员利率为什么写“约”？", "Why is the member rate marked as about?"), T("会员加成不在链上，Coinbase 也没有公布算法。我们用链上利率推算：不扣金库 25% 的管理费，加上奖励，再按复利算。拿 2026 年 11 月以来官网标过的 15 天数字对过，13 天相差不到 0.25 个百分点，最多的一天差 0.8。以 App 里显示的为准。", "The boost is not on chain and Coinbase does not publish how it is set. We work it out from the vault: interest before the 25% fee, plus rewards, compounded. Against 15 figures on Coinbase's own site since November 2026 it was within 0.25 points on 13 days and 0.8 off on the worst. Go by the app.")),
             (T("借出和直接拿着 USDC 有什么区别？", "How is lending different from just holding USDC?"), T("直接持有，Coinbase One 会员有 3.90% 的 USDC 奖励（1 月 1 日官网），钱不借出去。借出的利率更高，但钱真的借给了别人，可能要等才能取，也可能亏本金。", "Coinbase One members get 3.90% in rewards just for holding USDC (coinbase.com, January 1), and the coins are not lent. Lending pays more, but the money really is out on loan: you may have to wait for it and can lose principal.")),
             (T("最高见过多少？", "How high has it been?"), T("2025 年 9 月刚推出时，Coinbase 宣传的是最高 10.8%，之后随借款需求回落。", "At launch in September 2025 Coinbase advertised up to 10.8%. It has come down with borrowing demand since.")),
             (T("有存款保险吗？", "Is it insured?"), T("没有。这不是银行存款，钱在公开的智能合约里，坏账由金库里的人按比例承担。", "No. It is not a bank deposit. The money sits in public smart contracts and losses are shared by everyone in the vault."))],
        src=[("Coinbase Help", "https://help.coinbase.com/en/coinbase/trading-and-funding/loan/lending-intro"), ("Coinbase One", "https://www.coinbase.com/one"), ("Steakhouse", "https://www.steakhouse.financial/docs/products/coinbase")])


def kraken(c):
    T = c.T
    ks = sorted(KEYS["kraken"], key=lambda k: -c.P[k]["apy"])
    L = T("，", ", ").join(f"{T(*G.R[k][0]).split(' ')[1]} {c.apy(k)}" for k in ks)
    top = T(*G.R[ks[0]][0]).split(" ")[1]
    return dict(
        h1=T("Kraken DeFi Earn USDC 收益率", "Kraken DeFi Earn USDC rates"),
        title=T("Kraken USDC 收益率：Balanced、Boosted、Advanced 三档对比 | 珍兴资本", "Kraken DeFi Earn USDC Rates: Balanced, Boosted and Advanced APY | ZX Capital"),
        desc=T(f"Kraken DeFi Earn 的 USDC 三个金库现在年化：{L}。每月平均、25% 手续费、多久能取、哪些州能用、风险，每几小时更新。", f"Kraken DeFi Earn pays on USDC now: {L}. Month by month, the 25% fee, withdrawal times, which states can use it, and the risks. Updated every few hours."),
        lead=T(f"截至 {c.day(c.now)}，Kraken 的三个 USDC 金库年化分别是 {L}。名字代表风险高低，不代表收益高低，现在最高的是 {top}。", f"As of {c.day(c.now)}, Kraken's three USDC vaults pay {L}. The names describe risk, not yield; {top} pays most at the moment."),
        money=T("金库由 Sentora 管理，把 USDC 分到 Aave、Morpho、Tydro 等借贷协议，借款人付利息。Balanced 只用老牌协议，Boosted 风险高一点，Advanced 会用比较新的机会，波动最大。底层的金库技术来自 Veda，跑在 Kraken 自己的 Ink 链上。",
                "Sentora runs the vaults and spreads the USDC over lending protocols such as Aave, Morpho and Tydro, where borrowers pay interest. Balanced keeps to established protocols, Boosted takes a little more risk, and Advanced uses newer opportunities and swings the most. The vaults are built by Veda on Ink, Kraken's own chain."),
        how=[(T("1. 选金库", "1. Choose a vault"), T("在 Kraken、Kraken Pro 或 Krak 的“赚取”里选一档。页面会显示当前利率、规模和马上能取的金额。", "Open Earn in Kraken, Kraken Pro or Krak and pick one. It shows the rate, the size and how much can leave at once.")),
             (T("2. 存入", "2. Deposit"), T("存别的币会先换成 USDC，按标准费率收换币费。Krak 里美元换 USDC，24 小时内 15 万美元以下免费。", "Other assets are converted to USDC at the standard fee. In Krak, dollars convert free up to $150,000 in 24 hours.")),
             (T("3. 自动滚存", "3. It compounds"), T("收益实时加进余额。Kraken 替你建一个自管钱包，不用记助记词。", "Earnings are added to the balance in real time. Kraken sets up a self-custody wallet for you, with no seed phrase to keep."))],
        facts=[(T("谁在管", "Run by"), T("Sentora 管风险，Veda 提供金库", "Sentora manages the risk, Veda built the vaults")), (T("费用", "Fees"), T("从收益里抽 25%，不碰本金；显示的利率已经扣掉。取出不收费", "25% of the earnings, never the deposit; shown rates are after it. Withdrawals are free")),
               (T("最低金额", "Minimum"), T("Krak 里 1 美元起", "$1 in Krak")), (T("多久能取", "Getting out"), T("通常即时；余钱紧时要等，Krak 的估计是最多 24 小时，Advanced 在借出比例高时可能要 1～5 天", "Usually at once. When cash is tight you wait: Krak's estimate is up to 24 hours, and Advanced can take one to five days when most of its money is lent out")),
               (T("谁能用", "Who can use it"), T("美国 48 个州（纽约州、缅因州除外）、加拿大、欧洲经济区；英国、澳大利亚、阿联酋不行", "48 US states (not New York or Maine), Canada and the European Economic Area; not the UK, Australia or the UAE")),
               (T("保险", "Insurance"), T("没有存款保险。另有一个 Protected Strategies 金库，带第三方 Firelight 的有限保障，不在这里的三档之内", "No deposit insurance. A separate Protected Strategies vault has limited cover from a third party, Firelight; it is not one of the three here"))],
        risks=[(T("记录还短", "A short record"), T(f"我们从 {c.day(c.start('kra'))}开始有这三个金库的每日数字。几周的平均数不说明长期水平。", f"Our daily figures for these vaults start on {c.day(c.start('kra'))}. An average over a few weeks says little about the long run.")),
               (T("多了几层", "More layers"), T("钱经过 Kraken 的钱包、Veda 的金库、Sentora 的选择，再到多个借贷协议。哪一层出问题都可能亏本金。", "The money passes through Kraken's wallet, Veda's vault, Sentora's choices and several lending protocols. Trouble in any of them can cost principal.")),
               (T("利率跳动大", "Rates jump"), T("换一次投向，利率一天就能差出一两个百分点。看平均数比看当天的数靠谱。", "A change in where the money sits can move the rate by a point or two in a day. Averages tell you more than a single day."))],
        qas=[(T("Balanced、Boosted、Advanced 选哪个？", "Balanced, Boosted or Advanced?"), T(f"按 Kraken 的说明，风险从低到高是 Balanced、Boosted、Advanced。收益不一定跟着风险走：现在是 {L}。先看你能接受多大的风险，再看几个月的平均。", f"Kraken ranks them Balanced, Boosted, Advanced from lower to higher risk. Yield does not always follow: now it is {L}. Decide how much risk you can take, then look at the averages.")),
             (T("页面上的利率扣了手续费吗？", "Are these rates after fees?"), T("扣了。数字按过去 7 天金库份额价格的实际涨幅折成一年，25% 的手续费已经扣过。", "Yes. They are the growth of the vault's share price over the last seven days, turned into a yearly rate, with the 25% fee already taken.")),
             (T("纽约能用吗？", "Can I use it in New York?"), T("不能。Kraken 列出的美国范围不含纽约州和缅因州。", "No. Kraken's list of US states leaves out New York and Maine.")),
             (T("和 Coinbase、Robinhood 比呢？", "How does it compare with Coinbase and Robinhood?"), T(f"现在 Robinhood 的 USDG 是 {c.apy('rh')}，Coinbase 高收益档 {c.apy('cbh')}。那两家有一部分是奖励，Kraken 这三档全是利息。", f"USDG on Robinhood pays {c.apy('rh')} and Coinbase's high-yield vault {c.apy('cbh')}. Part of both is rewards; all of Kraken's is interest."))],
        src=[("Kraken Vaults", "https://www.kraken.com/defi-earn"), (T("费用说明", "Fees"), "https://support.kraken.com/articles/defi-earn-rewards-fees"), ("Krak Vaults", "https://support.kraken.com/articles/krak-vaults")])


def ethena(c):
    T, q = c.T, c.P["ena"]
    a, b = share(c, "rh", "USDe"), share(c, "cbh", "USDe")
    return dict(
        h1=T("Ethena sUSDe 收益率", "Ethena sUSDe yield"),
        title=T("Ethena sUSDe 收益率今日多少：年化、历史、7 天解锁 | 珍兴资本", "Ethena sUSDe Yield Today: APY, History and the 7-Day Wait | ZX Capital"),
        desc=T(f"Ethena 质押 USDe（sUSDe）现在年化 {c.apy('ena')}。每月平均、收益从哪来、为什么会降到零、7 天冷却期、哪些地区不能用，每几小时更新。", f"Staked USDe (sUSDe) from Ethena pays {c.apy('ena')} a year now. Monthly history, where the yield comes from, why it can fall to zero, the 7-day wait and who cannot use it."),
        lead=T(f"截至 {c.day(c.now)}，质押 USDe 换成 sUSDe，年化 {c.apy('ena')}。只拿着 USDe 没有收益，必须质押。取回要等 7 天。", f"As of {c.day(c.now)}, staking USDe into sUSDe pays {c.apy('ena')} a year. Holding plain USDe pays nothing; it has to be staked, and getting it back takes 7 days."),
        money=T("USDe 背后不是银行里的美元，而是一组投资：持有比特币、以太坊等现货，同时做空等量合约，赚资金费和期现价差；另一部分钱拿去放贷、买短期国债类资产、持有其他稳定币。赚到的钱定期打进质押合约，sUSDe 就慢慢变贵。炒币的人越想加杠杆做多，资金费越高，收益也越高；行情冷下来就会掉。",
                "USDe is not backed by dollars in a bank but by a set of investments. Ethena holds coins such as bitcoin and ether and shorts the same amount of futures to collect funding and the gap between the two; the rest is lent out, held in short-term government debt or kept in other stablecoins. What it earns is paid into the staking contract, so sUSDe slowly gains value. Yields rise when traders want leverage and fall when markets cool."),
        how=[(T("1. 先有 USDe", "1. Get USDe"), T("从市场上买，或通过身份审核后直接向 Ethena 铸造。", "Buy it on the market, or mint it from Ethena after identity checks.")), (T("2. 质押成 sUSDe", "2. Stake it"), T("USDe 进合约，换回 sUSDe。收益每 8 小时进一次账，再用 8 小时慢慢释放，没有最短质押时间。", "USDe goes into the contract and you receive sUSDe. Earnings arrive every 8 hours and are released over the next 8. There is no minimum time.")),
             (T("3. 解除质押", "3. Unstake"), T("申请后等 7 天才能拿回 USDe。不想等，可以在市场上直接卖掉 sUSDe，价格可能略低。", "After asking you wait 7 days for your USDe. To skip the wait you can sell sUSDe on the market, perhaps at a small discount."))],
        facts=[(T("代币", "Token"), T("sUSDe，以太坊上", "sUSDe, on Ethereum")), (T("多久能取", "Getting out"), T("7 天冷却期，或在市场上卖出", "A 7-day wait, or sell it on the market")), (T("收益可能为负吗", "Can it be negative?"), T("Ethena 说明奖励只会是正数或零；亏钱的时期由储备金承担", "Ethena says rewards are positive or zero; loss-making periods are meant to fall on its reserve fund")),
               (T("储备金", "Reserve fund"), T("目前没有从收入里继续往里放钱，比例是 0%", "No revenue is being added to it at present; the share is set at 0%")), (T("谁不能用", "Who cannot use it"), T("Ethena 说明美国用户不能使用它的应用，sUSDe 也不向欧盟和欧洲经济区居民提供", "Ethena says US users cannot access its app, and sUSDe is not offered to residents of the EU or EEA")),
               (T("保险", "Insurance"), T("没有", "None"))],
        risks=[(T("资金费转负", "Funding turns negative"), T("做空一方平时收钱，行情大跌时反过来要付钱。收益会掉，严重时质押的人一分钱也拿不到。", "Shorts usually collect funding, but in a sell-off they pay it. The yield drops and, at worst, stakers get nothing for a while.")),
               (T("脱钩", "Losing the dollar"), T("交易所出事、托管出问题，或者大家同时赎回，USDe 都可能跌破 1 美元。取回要等 7 天，这段时间价格风险是你的。", "Trouble at an exchange or custodian, or a rush to redeem, could push USDe below a dollar. During the 7-day wait that price risk is yours.")),
               (T("牵连很广", "It is used everywhere"), T((f"Robinhood 金库 {a:.0f}%、Coinbase 高收益金库 {b:.0f}% 的钱，是借给押 USDe 的人。" if a and b else "不少借贷金库接受 USDe 作抵押。") + "USDe 出问题，那些产品也会受影响，同时持有几样并不算分散。", (f"{a:.0f}% of Robinhood's vault and {b:.0f}% of Coinbase's high-yield vault is lent against USDe. " if a and b else "Many lending vaults take USDe as collateral. ") + "Trouble with USDe would reach those products too, so holding several of them is not diversification."))],
        qas=[(T("sUSDe 的收益稳定吗？", "Is the sUSDe yield steady?"), stats(c, "ena") + T("它跟着合约市场走，没有人保证。", " It follows the futures market and nobody guarantees it.")),
             (T("USDe 和 USDC 有什么不同？", "How is USDe different from USDC?"), T("USDC 背后是现金和短期国债，能按 1 美元赎回。USDe 背后是对冲过的加密资产等投资，价格靠对冲和套利维持，风险更高。", "USDC is backed by cash and short-term Treasuries and redeems at a dollar. USDe is backed by hedged crypto and other investments, and hedging and arbitrage keep its price. It carries more risk.")),
             (T("和资金费率套利是一回事吗？", "Is this the same as funding-rate arbitrage?"), T("核心是同一件事：拿现货，做空等量合约，收资金费。Ethena 替你做，并分散到别的资产上。本站的资金费率套利页有各币种的回测。", "At its heart, yes: hold the coin, short the same amount, collect funding. Ethena does it for you and spreads some of the money elsewhere. Our funding-rate page has back-tests by coin.")),
             (T("美国人能买 sUSDe 吗？", "Can people in the US use it?"), T("Ethena 说明美国用户不能使用它的应用。是否适用于你，请看它的条款。", "Ethena says US users are not able to access its app. Check its terms for your own case."))],
        src=[(T("质押说明", "Staking USDe"), "https://docs.ethena.fi/technical-design/staking-usde"), (T("收入来源", "Protocol revenue"), "https://docs.ethena.fi/backing-assets/protocol-revenue"), (T("储备金", "Reserve fund"), "https://docs.ethena.fi/protocol-overview/reserve-fund")])


def maple(c):
    T = c.T
    m = c.fresh(c.M.get("maple"))
    cr = m["coll"] / m["loans"] * 100 if m and m["loans"] else None
    return dict(
        h1=T("Maple syrupUSDC 和 syrupUSDG 收益率", "Maple syrupUSDC and syrupUSDG yield"),
        title=T("Maple syrupUSDC、syrupUSDG 收益率：年化、抵押率、多久能取 | 珍兴资本", "Maple syrupUSDC and syrupUSDG Yield: APY, Collateral, Withdrawals | ZX Capital"),
        desc=T(f"Maple 现在年化：syrupUSDG {c.apy('mapg')}，syrupUSDC {c.apy('map')}。" + (f"贷款 {c.usd(m['loans'])}，抵押率 {cr:.0f}%。" if cr else "") + "每月平均、借给了谁、取出要排多久、风险。", f"Maple pays {c.apy('mapg')} on syrupUSDG and {c.apy('map')} on syrupUSDC now. " + (f"Loans of {c.usd(m['loans'])} with {cr:.0f}% collateral. " if cr else "") + "Monthly history, borrowers, withdrawal queue and risks."),
        lead=T(f"截至 {c.day(c.now)}，Maple 的 syrupUSDG 年化 {c.apy('mapg')}，syrupUSDC {c.apy('map')}。钱借给做市商、交易公司这类机构，利率比 Aave 稳。", f"As of {c.day(c.now)}, Maple pays {c.apy('mapg')} on syrupUSDG and {c.apy('map')} on syrupUSDC. The money goes to institutions such as market makers and trading firms, and the rate is steadier than Aave's."),
        money=(T(f"Maple 现在借出 {c.usd(m['loans'])}，借款人押了 {c.usd(m['coll'])} 的资产，抵押率约 {cr:.0f}%。另外有 {c.usd(m['strat'])} 放在别的收益策略里，{c.usd(m['assets'])} 是没动用的现金。", f"Maple has {c.usd(m['loans'])} out on loan against {c.usd(m['coll'])} of collateral, about {cr:.0f}%. Another {c.usd(m['strat'])} sits in other yield strategies and {c.usd(m['assets'])} is unused cash. ") if cr else "")
        + T("贷款期限短、利率固定，由 Maple 审核借款人。和 Coinbase、Aave 那种谁都能借、自动清算的做法不同，这里更像一家放贷机构，借款人还不还得上很关键。", "Loans are short, at fixed rates, to borrowers Maple has vetted. Unlike Aave or Morpho, where anyone can borrow and software sells the collateral, this works more like a lender, so the borrower's ability to repay matters."),
        how=[(T("1. 连钱包", "1. Connect a wallet"), T("在 Maple 网站存入 USDC、USDT 或 USDG，部分地区不能用。", "Deposit USDC, USDT or USDG on Maple's site. Some jurisdictions are excluded.")), (T("2. 拿到 syrup 代币", "2. Receive the syrup token"), T("它代表你在贷款池里的份额，随着借款人付息慢慢变贵。", "It is your share of the loan pool and gains value as borrowers pay interest.")),
             (T("3. 取出要排队", "3. Queue to leave"), T("先到先得，排队期间继续计息。不想等，可以在 Uniswap 上直接换掉，价格看市场。", "First come, first served, and it earns while it waits. To leave at once you can swap it on Uniswap at the market price."))],
        facts=[(T("多久能取", "Getting out"), T("Maple 说明多数在 24 小时内完成，最长可能 30 天", "Maple says most are done within 24 hours but can take up to 30 days")), (T("借款人", "Borrowers"), T("机构，超额抵押，固定利率短期贷款", "Institutions, over-collateralized, short fixed-rate loans"))]
        + ([(T("抵押率", "Collateral"), T(f"约 {cr:.0f}%", f"About {cr:.0f}% of the loans")), (T("现金", "Unused cash"), c.usd(m["assets"]))] if cr else [])
        + [(T("代币", "Tokens"), T("syrupUSDC、syrupUSDT、syrupUSDG，以太坊上", "syrupUSDC, syrupUSDT and syrupUSDG, on Ethereum")), (T("和 USDC 的关系", "Link with USDC"), T("syrupUSDC 不是由 USDC 支撑，价值来自贷款；和发行 USDC 的 Circle 没有关系", "syrupUSDC is not backed by USDC; its value comes from the loans, and Circle has no part in it")), (T("保险", "Insurance"), T("没有", "None"))],
        risks=[(T("借款人违约", "A borrower fails"), T("机构还不上、抵押又不够，亏的是存款人的本金。", "If an institution cannot repay and the collateral falls short, depositors lose principal.")), (T("取钱要等", "You may wait"), T("贷款没到期，钱就回不来。平时很快，紧张时最长可能一个月。", "Money on loan comes back when loans end. It is quick in normal times and can take a month when things are tight.")),
               (T("市场价可能打折", "A discount on the market"), T("急着在交易所卖 syrup 代币，价格可能低于它的实际价值。", "If you sell the token in a hurry, you may get less than its share of the loans."))],
        qas=[(T("syrupUSDC 和 syrupUSDG 差在哪？", "syrupUSDC or syrupUSDG?"), T(f"存的币不同，池子也分开。现在 syrupUSDG 是 {c.apy('mapg')}，syrupUSDC 是 {c.apy('map')}。syrupUSDG 推出得晚，记录短一些。", f"They take different coins and have separate pools. syrupUSDG pays {c.apy('mapg')} now and syrupUSDC {c.apy('map')}. syrupUSDG is newer and has a shorter record.")),
             (T("Maple 的收益稳定吗？", "How steady is the yield?"), T("syrupUSDC ", "For syrupUSDC: ") + stats(c, "map")), (T("真的要等 30 天吗？", "Does it really take 30 days?"), T("30 天是 Maple 写的上限，多数在 24 小时内。等的时候照样计息。", "That is Maple's upper limit; most are processed within 24 hours, and the money earns while it waits.")),
             (T("为什么 Robinhood 的金库里也有 syrupUSDG？", "Why is syrupUSDG in Robinhood's vault?"), T("有人拿 syrupUSDG 作抵押借 USDG，赚两边的利差。所以 Maple 的贷款出问题，也会影响 Robinhood Earn。", "People pledge syrupUSDG to borrow USDG and keep the difference in rates. So trouble in Maple's loans would also reach Robinhood Earn."))],
        src=[(T("常见问题", "Maple FAQ"), "https://docs.maple.finance/syrupusdc-usdt-usdg-for-lenders/faq"), (T("取出说明", "Withdrawals"), "https://docs.maple.finance/syrupusdc-usdt-usdg-for-lenders/risk"), (T("抵押和收益数据", "Collateral data"), "https://app.maple.finance/earn/details")])


def sky(c):
    T = c.T
    v = series(c.P["sky"])
    ch = [(c.d0 + dt.timedelta(days=b[0]), a[1], b[1]) for a, b in zip(v, v[1:]) if abs(b[1] - a[1]) >= .03]
    L = T("；", "; ").join(T(f"{c.day(d)}从 {G.two(x)}% 到 {G.two(y)}%", f"{c.day(d)}, from {G.two(x)}% to {G.two(y)}%") for d, x, y in ch[::-1][:6])
    return dict(
        h1=T("Sky 储蓄利率（sUSDS）", "Sky Savings Rate (sUSDS)"),
        title=T("Sky 储蓄利率今日多少：sUSDS 年化和历次调整 | 珍兴资本", "Sky Savings Rate Today: sUSDS APY and Every Change | ZX Capital"),
        desc=T(f"Sky 储蓄利率现在 {c.apy('sky')}，过去一年调整过 {len(ch)} 次。sUSDS 怎么拿、钱从哪来、和美国国债比怎么样、风险，自动更新。", f"The Sky Savings Rate is {c.apy('sky')} now, with {len(ch)} changes in the past year. How sUSDS works, who pays for it, how it compares with Treasury bills, and the risks."),
        lead=T(f"截至 {c.day(c.now)}，Sky 储蓄利率是 {c.apy('sky')}。它由投票决定，不随每天的借款需求跳动，过去一年只调整过 {len(ch)} 次。" + (f"美国短期国债近一年是 {G.one(c.tb)}%。" if c.tb else ""), f"As of {c.day(c.now)}, the Sky Savings Rate is {c.apy('sky')}. It is set by vote instead of moving with daily demand, and has changed only {len(ch)} times in the past year." + (f" US Treasury bills returned {G.one(c.tb)}% over the same time." if c.tb else "")),
        money=T("Sky 就是以前的 MakerDAO，发行稳定币 USDS。它把钱放进国债、贷款和各种借贷协议，赚到的盈余拿出一部分付给存 USDS 的人。利率由持有 SKY 代币的人投票定，不对应某一笔贷款，所以变得慢，大体跟着美国利率走。", "Sky, formerly MakerDAO, issues the stablecoin USDS. It earns on Treasuries, loans and lending protocols and pays part of the surplus to people who save USDS. Holders of its SKY token vote on the rate. It is not tied to any one loan, so it moves slowly and broadly follows US interest rates."),
        changes=(T("历次调整", "Every change in the past year"), L) if ch else None,
        how=[(T("1. 换成 USDS", "1. Get USDS"), T("USDC 可以 1 比 1 换成 USDS，Sky 不收费，只付网络费。", "USDC converts to USDS one for one. Sky charges nothing; you pay the network fee.")), (T("2. 存成 sUSDS", "2. Turn it into sUSDS"), T("sUSDS 随时间慢慢变贵，不用手动领利息。", "sUSDS gains value over time, with nothing to claim.")), (T("3. 随时换回", "3. Change back at any time"), T("没有锁定期，也没有取出费。", "There is no lock-up and no exit fee."))],
        facts=[(T("谁定利率", "Who sets it"), T("SKY 代币持有人投票", "A vote by holders of SKY")), (T("费用", "Fees"), T("Sky 不收费，链上要付网络费", "None from Sky; the network fee applies")), (T("多久能取", "Getting out"), T("随时", "Any time")), (T("代币", "Token"), T("sUSDS，以太坊等链上", "sUSDS, on Ethereum and other chains")), (T("地区", "Where"), T("Sky.money 说明部分功能在一些地区受限，先看它的条款", "Sky.money says some features are restricted in some places; check its terms")), (T("保险", "Insurance"), T("没有", "None"))],
        risks=[(T("稳定币本身", "The stablecoin itself"), T("USDS 靠超额抵押维持 1 美元，抵押品里有加密资产和贷款。抵押品出大问题，币价可能跌破 1 美元。", "USDS holds its dollar through collateral worth more than the coins, which includes crypto and loans. A large failure there could push it below a dollar.")), (T("利率会降", "The rate can be cut"), T("投票就能改，不需要你同意。美国降息时，它通常也会跟着降。", "A vote can change it without your consent, and it usually follows US rates down.")), (T("合约风险", "Contract risk"), T("代码有漏洞就可能亏本金。项目从 2017 年运行至今，时间较长，但不等于没有风险。", "A bug can cost principal. The project has run since 2017, which is long in this field but no guarantee."))],
        qas=[(T("Sky 储蓄利率多久变一次？", "How often does the rate change?"), T(f"不定期，要投票。过去一年调整过 {len(ch)} 次{'：' + L if L else ''}。", f"Irregularly, by vote. There were {len(ch)} changes in the past year{': ' + L if L else ''}.")), (T("sUSDS 和 sUSDC 有什么关系？", "How is sUSDS related to sUSDC?"), T("sUSDC 是 Spark 做的旧版产品，存 USDC 就能拿到 Sky 储蓄利率，省掉换成 USDS 这一步。", "sUSDC is an older Spark product that lets you deposit USDC and earn the Sky Savings Rate without converting to USDS first.")),
             (T("和国债基金比呢？", "How does it compare with a Treasury-bill fund?"), T(f"现在 Sky 是 {c.apy('sky')}，美国短期国债近一年 {G.one(c.tb)}%。差距不大，国债的风险小得多；sUSDS 的好处是随时能转、能在链上继续使用。" if c.tb else "利率接近时，国债的风险小得多；sUSDS 的好处是随时能转、能在链上继续使用。", (f"Sky pays {c.apy('sky')} and US Treasury bills returned {G.one(c.tb)}% over the past year. " if c.tb else "") + "When the two are close, Treasuries carry far less risk. What sUSDS adds is that it moves at any hour and can be used on chain."))],
        src=[("Sky.money", "https://sky.money/"), (T("风险说明", "User risks"), "https://docs.sky.money/legal/skybase-international/user-risks")])


def spark(c):
    T = c.T
    return dict(
        h1=T("Spark Savings USDT 收益率", "Spark Savings USDT rate"),
        title=T("Spark Savings USDT 收益率今日多少：spUSDT 年化和历史 | 珍兴资本", "Spark Savings USDT Rate Today: spUSDT APY and History | ZX Capital"),
        desc=T(f"Spark Savings 的 USDT 现在年化 {c.apy('spt')}。每月平均、利率由谁定、钱投到哪里、大额怎么取、出事时谁先亏，自动更新。", f"Spark Savings pays {c.apy('spt')} on USDT now. Monthly history, who sets the rate, where the money goes, large withdrawals, and who takes losses first."),
        lead=T(f"截至 {c.day(c.now)}，在 Spark 存 USDT 年化 {c.apy('spt')}。想用 USDT 又不想换币的话，它比直接存 Aave 的 {c.apy('aat')} {'高' if c.P['spt']['apy'] > c.P['aat']['apy'] else '低'}。", f"As of {c.day(c.now)}, saving USDT with Spark pays {c.apy('spt')} a year, {'more' if c.P['spt']['apy'] > c.P['aat']['apy'] else 'less'} than the {c.apy('aat')} from supplying USDT to Aave directly."),
        money=T("利率由 Spark 定，不是市场每天撮合出来的。它看三样：投出去能赚多少、存款人的构成、链上借 USDT 的需求。存进来的 USDT 会放到 SparkLend 和 Morpho 这类借贷市场、Uniswap 上的稳定币池，闲钱换成 sUSDS 拿 Sky 储蓄利率，并留一部分现金应付取款。", "Spark sets the rate itself instead of letting a market move it every day. It looks at what the money earns, who the depositors are and how much demand there is to borrow USDT. Deposits go to lending markets such as SparkLend and Morpho and a stablecoin pool on Uniswap, idle money goes into sUSDS for the Sky Savings Rate, and some is kept in cash for withdrawals."),
        how=[(T("1. 存 USDT", "1. Deposit USDT"), T("在 Spark 网站连钱包存入，换回 spUSDT。以太坊、Arbitrum 和 X Layer 上都有，这里的利率是以太坊的。", "Connect a wallet on Spark's site and receive spUSDT. It runs on Ethereum, Arbitrum and X Layer; the rate here is Ethereum's.")), (T("2. 自动计息", "2. It earns by itself"), T("spUSDT 按秒变贵，不用领取。", "spUSDT gains value every second, with nothing to claim.")), (T("3. 取出", "3. Withdraw"), T("金库有现金就立刻到账。金额太大时可以提交一个取款请求，通常几分钟内完成，但不保证。", "It is immediate while the vault has cash. For larger sums you file a request, usually met within minutes but not guaranteed."))],
        facts=[(T("谁定利率", "Who sets it"), T("Spark 治理", "Spark governance")), (T("锁定期", "Lock-up"), T("没有", "None")), (T("多久能取", "Getting out"), T("现金够就即时，大额要排请求", "At once while there is cash; large sums by request")), (T("背后的资产", "What backs it"), T("借贷市场里的 USDT，也可能部分或全部由 USDS 支撑", "USDT in lending markets; it can also be partly or fully backed by USDS")), (T("代币", "Token"), "spUSDT"), (T("保险", "Insurance"), T("没有存款保险。亏损先由 Spark 自己的资本承担，再到 Sky 的盈余", "No deposit insurance. Losses fall first on Spark's own capital, then on Sky's surplus"))],
        risks=[(T("和 Sky 绑在一起", "Tied to Sky"), T("存的是 USDT，背后却可能是 USDS。USDS 出问题，这里也会受影响。", "You deposit USDT but may be backed by USDS, so trouble there would reach you.")), (T("存款集中", "Large depositors"), T("Spark 说明它按最大一位存款人的规模留现金。大户一起走，仍然可能要等。", "Spark says it sizes its cash to the largest single depositor. If several leave together you may still wait.")), (T("借贷市场风险", "Lending-market risk"), T("抵押品暴跌来不及清算、报价出错、合约漏洞，都可能造成亏损。", "Collateral that falls too fast, a wrong price feed or a bug could all cause losses."))],
        qas=[(T("Spark 的 USDT 利率稳定吗？", "How steady is the rate?"), stats(c, "spt")), (T("Spark 和 Sky 是什么关系？", "What is Spark's link to Sky?"), T("Spark 是 Sky 体系里的一个独立项目，用 Sky 的资金和规则运作，亏损缓冲也靠 Sky 的盈余兜着一层。", "Spark is a separate project inside the Sky system. It works with Sky's money and rules, and Sky's surplus is one of the layers that absorb losses.")), (T("存 USDT 还是 USDC？", "USDT or USDC?"), T(f"这一页只跟踪 USDT。USDC 可以看 Coinbase（{c.apy('cbh')}）、Kraken 和 Aave（{c.apy('aac')}）。", f"This page follows USDT. For USDC see Coinbase ({c.apy('cbh')}), Kraken and Aave ({c.apy('aac')})."))],
        src=[("Spark Savings", "https://docs.spark.finance/products/spark-savings"), (T("USDT 策略", "USDT strategy"), "https://docs.spark.finance/products/spark-savings/risk-architecture/usdt-strategy")])


def aave(c):
    T = c.T
    L = {k: c.fresh(c.M.get("lend", {}).get(k)) for k in ("aac", "aat")}
    ut = {k: v["bor"] / v["sup"] * 100 for k, v in L.items() if v and v["sup"]}
    (_lo, _ld), (hi, hd), _n = c.ends("aac")
    return dict(
        h1=T("Aave USDC 和 USDT 存款利率", "Aave USDC and USDT supply rates"),
        title=T("Aave USDC、USDT 存款利率今日多少：年化、借出比例、历史 | 珍兴资本", "Aave USDC and USDT Supply Rates Today: APY, Utilization, History | ZX Capital"),
        desc=T(f"Aave 以太坊主池存 USDC 现在年化 {c.apy('aac')}，USDT {c.apy('aat')}。" + (f"USDC 借出比例 {ut['aac']:.0f}%。" if "aac" in ut else "") + "每月平均、利率怎么算、什么时候会飙升、取不出来的情况。", f"Supplying USDC to Aave V3 on Ethereum pays {c.apy('aac')} now and USDT {c.apy('aat')}. " + (f"{ut['aac']:.0f}% of the USDC is lent out. " if "aac" in ut else "") + "Monthly history, how the rate is set, why it spikes."),
        lead=T(f"截至 {c.day(c.now)}，在 Aave 以太坊主池存 USDC 年化 {c.apy('aac')}，存 USDT {c.apy('aat')}。没有额外奖励，全是借款人付的利息。", f"As of {c.day(c.now)}, supplying USDC to Aave V3 on Ethereum pays {c.apy('aac')} a year and USDT {c.apy('aat')}. There are no extra rewards; all of it is interest from borrowers."),
        money=T("Aave 是最大的链上借贷市场。大家把币存进同一个池子，借款人押上更值钱的资产来借。利率由借出比例决定：池子借空得越多，利率越高。", "Aave is the largest lending market on chain. Everyone supplies to one pool and borrowers pledge assets worth more than they take. The share lent out sets the rate: the emptier the pool, the higher it goes.")
        + (T(f"现在 USDC 池有 {c.usd(L['aac']['sup'])}，借出 {ut['aac']:.0f}%，借款人付 {G.two(L['aac']['rate'])}%；USDT 池有 {c.usd(L['aat']['sup'])}，借出 {ut['aat']:.0f}%，借款人付 {G.two(L['aat']['rate'])}%。存款人拿到的比借款人付的少，差额是没借出去的部分和协议抽成。", f" The USDC pool holds {c.usd(L['aac']['sup'])} with {ut['aac']:.0f}% lent out at {G.two(L['aac']['rate'])}%; the USDT pool holds {c.usd(L['aat']['sup'])} with {ut['aat']:.0f}% lent out at {G.two(L['aat']['rate'])}%. Suppliers get less than borrowers pay because part of the pool is idle and the protocol keeps a cut.") if len(ut) == 2 else ""),
        how=[(T("1. 连钱包", "1. Connect a wallet"), T("在 Aave 网站或 App 里选 USDC 或 USDT。以太坊上每一步都要付网络费，金额小不划算。", "Choose USDC or USDT on Aave's site or app. Every step on Ethereum costs a network fee, which hurts small amounts.")), (T("2. 存入", "2. Supply"), T("余额每秒都在涨，也可以把存款当抵押，再借别的币。", "The balance grows every second. The deposit can also serve as collateral for borrowing.")), (T("3. 取出", "3. Withdraw"), T("池子里有没借出去的钱，就能马上取。", "You can withdraw at once as long as the pool has money that is not lent out."))],
        facts=[(T("市场", "Market"), T("Aave V3，以太坊主池", "Aave V3, main market on Ethereum")), (T("锁定期", "Lock-up"), T("没有", "None"))]
        + ([(T("池里余钱", "Cash in the pools"), T(f"USDC {c.usd(L['aac']['sup'] - L['aac']['bor'])}，USDT {c.usd(L['aat']['sup'] - L['aat']['bor'])}", f"USDC {c.usd(L['aac']['sup'] - L['aac']['bor'])}, USDT {c.usd(L['aat']['sup'] - L['aat']['bor'])}"))] if len(ut) == 2 else [])
        + [(T("奖励", "Rewards"), T("这两个池子现在没有", "None on these two pools now")), (T("费用", "Fees"), T("存取不收手续费，要付以太坊网络费", "No fee to supply or withdraw beyond Ethereum's network fee")), (T("保险", "Insurance"), T("没有存款保险", "No deposit insurance"))],
        risks=[(T("利率飙升不是好事", "A spike is a warning"), T(f"USDC 过去一年最高到过 {G.two(hi)}%（{c.day(hd)}）。利率冲高说明池子快借空了，这时候往往也取不出来。", f"USDC reached {G.two(hi)}% on {c.day(hd)}. A rate that high means the pool is nearly empty, which is also when withdrawals can stall.")), (T("清算跟不上", "Late liquidations"), T("抵押品跌得太快，卖掉也不够还，亏空可能落到存款人头上。", "If collateral falls faster than it is sold, the shortfall can land on suppliers.")), (T("合约和报价", "Code and price feeds"), T("Aave 运行多年、审计很多，但合约和价格来源出错的可能一直都在。", "Aave has run for years with many audits, yet a fault in the code or a price feed is always possible."))],
        qas=[(T("Aave 利率多久变一次？", "How often does the rate change?"), T("每次有人存、取、借、还都会变，这里每隔几小时更新。USDC ", "With every deposit, withdrawal, loan and repayment. We refresh it every few hours. For USDC: ") + stats(c, "aac")), (T("Aave 为什么比 Robinhood、Coinbase 低？", "Why is Aave lower than Robinhood or Coinbase?"), T(f"那两家有奖励，抵押品的风险也更高。去掉奖励，Robinhood 的利息是 {G.one(c.P['rh']['base'])}%，Coinbase 高收益档是 {G.one(c.P['cbh']['base'])}%，和 Aave 差不多。", f"Those two add rewards and take riskier collateral. Without rewards Robinhood pays {G.one(c.P['rh']['base'])}% and Coinbase's high-yield vault {G.one(c.P['cbh']['base'])}%, close to Aave.")), (T("存 USDC 好还是 USDT 好？", "USDC or USDT?"), T(f"看当时哪边借的人多。现在 USDC {c.apy('aac')}，USDT {c.apy('aat')}；近 90 天平均分别是 {G.two(c.mean('aac', 90))}% 和 {G.two(c.mean('aat', 90))}%。", f"It depends on which is in demand. USDC pays {c.apy('aac')} now and USDT {c.apy('aat')}; the 90-day averages are {G.two(c.mean('aac', 90))}% and {G.two(c.mean('aat', 90))}%."))],
        src=[(T("存款说明", "Supplying"), "https://aave.com/help/supplying/supply-tokens"), (T("取款说明", "Withdrawing"), "https://aave.com/help/supplying/withdraw-tokens")])


def jupiter(c):
    T = c.T
    (_lo, _ld), (hi, hd), _n = c.ends("jup")
    return dict(
        h1=T("Jupiter Lend USDC 收益率", "Jupiter Lend USDC rate"),
        title=T("Jupiter Lend USDC 收益率今日多少：年化、取款限额、历史 | 珍兴资本", "Jupiter Lend USDC Rate Today: APY, Withdrawal Limits, History | ZX Capital"),
        desc=T(f"在 Solana 上用 Jupiter Lend 存 USDC，现在年化 {c.apy('jup')}。每月平均、利率怎么定、取款为什么有限额、jlUSDC 是什么、风险，每几小时更新。", f"Jupiter Lend on Solana pays {c.apy('jup')} on USDC now. Monthly history, how the rate is set, why withdrawals have limits, what jlUSDC is, and the risks."),
        lead=T(f"截至 {c.day(c.now)}，在 Jupiter Lend 存 USDC 年化 {c.apy('jup')}。它在 Solana 上，网络费很低，小额也能用。", f"As of {c.day(c.now)}, supplying USDC to Jupiter Lend pays {c.apy('jup')} a year. It runs on Solana, where network fees are tiny, so small amounts make sense too."),
        money=T("存进去的 USDC 借给在 Jupiter 上押 SOL、质押 SOL 或带收益美元代币的人，不少人借来加杠杆。借的人越多利率越高。借款人付的利息，九成给存款人，一成归协议。", "Your USDC is lent to people on Jupiter who pledge SOL, staked SOL or yield-bearing dollar tokens, many of them to add leverage. The more is borrowed, the higher the rate. Suppliers receive 90% of what borrowers pay and the protocol keeps 10%."),
        how=[(T("1. 存 USDC", "1. Supply USDC"), T("在 Jupiter 网站或手机 App 里进 Lend，选 Earn。存款没有上限。", "Open Lend, then Earn, on Jupiter's site or app. There is no limit on deposits.")), (T("2. 保管好 jlUSDC", "2. Keep the jlUSDC"), T("这是存款凭证，会慢慢变贵。谁拿着它谁就能取钱，别当垃圾币清理掉。", "This token is your deposit and gains value over time. Whoever holds it can withdraw, so do not let a wallet clean-up remove it.")), (T("3. 取出有动态限额", "3. Withdrawals have a moving limit"), T("单次能取多少会随时间放宽，防止资金突然大量流出。平时小额感觉不到。", "How much can leave at one moment grows over time, to stop sudden outflows. Small amounts rarely notice."))],
        facts=[(T("链", "Chain"), "Solana"), (T("费用", "Fees"), T("从借款利息里抽 10%，显示的利率已扣；另有 Solana 网络费", "10% of borrowers' interest, already taken from the rate shown; plus Solana's network fee")), (T("存款上限", "Deposit limit"), T("没有", "None")), (T("多久能取", "Getting out"), T("限额之内即时，限额逐步恢复", "At once within the limit, which refills over time")), (T("凭证", "Token"), "jlUSDC"), (T("保险", "Insurance"), T("没有", "None"))],
        risks=[(T("杠杆需求大", "Driven by leverage"), T(f"有记录以来最高到过 {G.two(hi)}%（{c.day(hd)}）。利率跳得比 Aave 厉害，行情冷了也掉得快。", f"The highest day on record was {G.two(hi)}% ({c.day(hd)}). It swings more than Aave and drops quickly when markets cool.")), (T("抵押品脱钩", "Collateral losing its peg"), T("一些贷款押的是带收益的美元代币，按兑换比例定价。它们一旦脱钩，亏损可能来不及处理。", "Some loans are backed by yield-bearing dollars priced at their exchange rate. If one loses its peg, losses may come too fast to handle.")), (T("合约和网络", "Code and network"), T("合约经过多家审计，仍可能有漏洞；Solana 出现拥堵或中断时，取款也会受影响。", "The contracts have several audits and can still have flaws, and trouble on Solana itself would delay withdrawals."))],
        qas=[(T("Jupiter Lend 的 USDC 利率波动大吗？", "How much does the rate move?"), stats(c, "jup")), (T("和 Aave 比哪个高？", "Is it higher than Aave?"), T(f"现在 Jupiter {c.apy('jup')}，Aave {c.apy('aac')}。近 90 天平均分别是 {G.two(c.mean('jup', 90))}% 和 {G.two(c.mean('aac', 90))}%。", f"Jupiter pays {c.apy('jup')} now and Aave {c.apy('aac')}. The 90-day averages are {G.two(c.mean('jup', 90))}% and {G.two(c.mean('aac', 90))}%.")), (T("jlUSDC 丢了怎么办？", "What if I lose the jlUSDC?"), T("就取不出来了。它代表存款本身，转给别人等于把存款送出去。", "You cannot withdraw. It is the deposit, so sending it to someone gives the deposit away.")), (T("显示的利率包含奖励吗？", "Does the rate include rewards?"), T("现在这个池子没有额外奖励，全是利息。Jupiter 说明，有活动时会把奖励算进去，随时可能结束。", "This pool has none at the moment; all of it is interest. Jupiter says active incentives are included when there are any, and can end at any time."))],
        src=[(T("Earn 说明", "Earn on Jupiter Lend"), "https://docs.jup.ag/user-docs/earn/lend/earn"), (T("常见问题", "FAQ"), "https://docs.jup.ag/user-docs/earn/lend/faq")])


TEXT = dict(robinhood=robinhood, coinbase=coinbase, kraken=kraken, ethena=ethena, maple=maple, sky=sky, spark=spark, aave=aave, jupiter=jupiter)


def chips(c, cur):
    """All nine platforms with their best rate, highest first; the page one is on is marked."""
    p = "/zh" if c.zh else ""
    best = {pl: max(c.P[k]["apy"] for k in KEYS[pl] if k in c.P) for pl in ORDER if any(k in c.P for k in KEYS[pl])}
    return ('<nav class="ypn" aria-label="' + c.T("各平台", "Platforms") + '">' + "".join(
        f'<a href="{p}{url(pl)}"{" aria-current=page" if pl == cur else ""}>{G.logo(KEYS[pl][0])}<b>{NAME[pl]}</b><span>{G.two(best[pl])}%</span></a>' for pl in sorted(best, key=lambda x: -best[x])) + "</nav>")


def page(lang, pl, D, M):
    c = C(lang, D, M)
    T, zh, p = c.T, c.zh, "/zh" if lang == "zh" else ""
    ks = sorted([k for k in KEYS[pl] if k in c.P], key=lambda k: -c.P[k]["apy"])
    if not ks:
        return None
    X = TEXT[pl](c)
    path = p + url(pl)
    k0 = ks[0]
    H = B.tabs("/btc/arbitrage.html", zh) + B.subtabs(G.PATH, zh)
    sm = T("Coinbase One 会员，约", "Coinbase One members, about") if k0 == "cbo" else T(f"{c.nm(k0)}，现在年化", f"{c.nm(k0)}, a year")
    H += (f'<header class="ph yph"><div><h1>{G.logo(k0)}{X["h1"]}</h1><p class="sub">{X["lead"]}</p></div><div class="pf"><b class="n">{c.apy(k0)}</b><small>{sm}</small></div></header>')

    # ---- this platform's products, then the others for comparison
    others = [k for k in ("rh", "cbh", "sky", "aac") if k not in ks][:3]
    show = ks + others
    low = {k: min(x + y for _i, x, y in series(c.P[k])[-90:]) for k in show}
    full = max([c.P[k]["apy"] for k in show] + [c.tb or 0])
    L = ""
    for k in sorted(show, key=lambda k: -c.P[k]["apy"]):
        L += G.row(k, c.P[k], zh, full, low[k], "" if k in ks else p + url(OF[k]), k in ks)
    if c.tb:
        L += G.tbill(c.tb, full, zh)
    H += (f'<section class="dk"><h2 data-s="syr" data-at="syb">{T("存多少，一年赚多少", "What your money earns in a year")}</h2><p class="sub">{T("改金额看结果。下面几行是别家，方便对比。", "Change the amount. Other platforms are listed for comparison.")}</p>'
          f'<div class="cts ain dki" style="margin-top:16px">{B.seg("sya", [(w, T(a, z)) for w, a, z in G.W])}<label>{T("存入", "Put in")}<input id="syi" type="number" inputmode="numeric" min="0" step="1000" value="10000"><span>{T("美元", "USD")}</span></label><span class="r" id="syb"></span></div>'
          f'<div class="lg"><span><i style="background:#a684e6"></i>{T("利息", "Interest")}</span><span><i style="background:#f2b56b"></i>{T("平台奖励，随时可能停", "Rewards, which can stop")}</span></div>'
          f'<div class="sy" id="syl">{G.header(zh)}{L}</div></section>')
    if X.get("extra"):
        H += f'<section class="dk yx" style="padding-top:0"><h2>{X["extra"][0]}</h2><p>{X["extra"][1]}</p></section>'

    # ---- history
    on = ks[:4] if len(ks) > 1 else ks + others[:1]
    lead = "cbh" if pl == "coinbase" else k0
    H += (f'<section class="dk" style="padding-top:0"><h2 data-s="syh" data-at="syhb">{T("利率走势", "Rate history")}</h2><p class="sub">{(c.nm(lead) + T("：", ": ")) if len(ks) > 1 else ""}{stats(c, lead)}</p>'
          f'<div class="cts" style="margin-top:16px">{B.seg("syw", [("90", T("90 天", "90 days")), ("365", T("1 年", "1 year"))], 1)}{f"""<span class="syt">{T("美国短期国债", "US T-bills")} {G.one(c.tb)}%</span>""" if c.tb else ""}<span class="r" id="syhb"></span></div>'
          f'<div class="syk" id="syk">' + "".join(f'<button type="button" data-k="{k}" aria-pressed="{"true" if k in on else "false"}"><i></i>{c.nm(k)}</button>' for k in show)
          + f'</div><svg class="ch" id="syc" role="img" style="height:340px" aria-label="{T("年化收益走势", "Yield over time")}"></svg>'
          f'<h3 class="yh3">{T("每个月平均多少", "Month by month")}</h3>{months(c, ks)}</section>')
    if X.get("changes"):
        H += f'<section class="dk yx" style="padding-top:0"><h2>{X["changes"][0]}</h2><p>{X["changes"][1]}{T("。", ".")}</p></section>'

    # ---- where the money is
    H += f'<section class="dk yx" style="padding-top:0"><h2>{T("钱借给了谁", "Who borrows the money")}</h2><p>{X["money"]}</p>'
    vk = "cbh" if pl == "coinbase" else k0
    a = lent(c, vk)
    if a:
        two = X.get("lent2")
        H += (f'<h3 class="yh3">{two[2]}</h3>' if two else "") + a + (f'<h3 class="yh3">{two[1]}</h3>{lent(c, two[0])}' if two and lent(c, two[0]) else "")
        H += f'<p class="nt">{T("清算线：借款额达到抵押品价值的这个比例，抵押品就会被卖掉还钱。已借出：这个市场里借走的比例，剩下的是能取的现金。", "Sold at: when the loan reaches this share of the collateral, the collateral is sold. Lent out: how much of that market is borrowed; the rest is cash that can leave.")}</p>'
    H += "</section>"

    H += f'<section class="dk" style="padding-top:0"><h2>{T("怎么用", "How it works")}</h2><div class="fl" data-noshare>' + "".join(f'<div><b class="tt">{h}</b><p>{t}</p></div>' for h, t in X["how"]) + "</div></section>"
    H += f'<section class="dk" style="padding-top:0"><h2>{T("要点一览", "The details")}</h2><dl class="yk">' + "".join(f"<div><dt>{h}</dt><dd>{t}</dd></div>" for h, t in X["facts"]) + "</dl></section>"
    H += f'<section class="dk" style="padding-top:0"><h2>{T("会在哪里亏钱", "How you could lose money")}</h2><div class="fl" data-noshare>' + "".join(f'<div><b class="tt">{h}</b><p>{t}</p></div>' for h, t in X["risks"]) + "</div></section>"
    H += f'<section class="dk" style="padding-top:0"><h2>{T("看别的平台", "Other platforms")}</h2>{chips(c, pl)}</section>'
    H += B.faq(T("常见问题", "Questions"), X["qas"])
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"利率来自 DefiLlama，更新于北京时间 {c.bj:%Y-%m-%d %H:%M}，每隔几小时一次。", f"Rates from DefiLlama, updated {c.when:%Y-%m-%d %H:%M} UTC, every few hours. ")}'
          + (T("抵押品和余钱来自 Morpho。", "Collateral and cash from Morpho. ") if a else "") + (T("贷款和抵押来自 Maple。", "Loans and collateral from Maple. ") if pl == "maple" else "") + T("产品规则看的是官方说明：", "Product rules from the platform's own pages: ")
          + T("、", ", ").join(f'<a href="{u}" rel="nofollow noopener" target="_blank">{n}</a>' for n, u in X["src"]) + T("（2027 年 1 月 1 日）。利率随时变动，过去的数不代表以后。仅供参考，不构成投资建议。", " (January 1, 2027). Rates change at any time and past figures do not predict future ones. For reference only, not investment advice.")
          + f'</p><p class="lk"><a class="go" href="{p}{G.PATH}">{T("全部平台对比", "Compare every platform")}</a><a class="go" href="{p}/btc/arbitrage.html">{T("资金费率套利", "Funding-rate arbitrage")}</a><a class="go" href="{p}/defi/">{T("更多 DeFi 收益", "More DeFi yields")}</a></p></section>')
    data = dict(stable=G.pack(c.D, {k: c.P[k] for k in show}, c.tb, on, zh, NAME[pl]))
    return B.write(lang, path, X["title"], X["desc"], X["h1"], H, data, X["qas"], D["updated"][:10], mid=[(T("稳定币收益", "Stablecoin yields"), p + G.PATH)])


def sitemap(paths):
    f = os.path.join(B.ROOT, "sitemap.xml")
    s0 = s = open(f, encoding="utf-8").read()
    for u in paths:
        if f"<loc>{B.DOMAIN}{u}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url><loc>{B.DOMAIN}{u}</loc><changefreq>daily</changefreq><priority>0.8</priority></url>\n</urlset>")
    if s != s0:
        open(f, "w", encoding="utf-8", newline="\n").write(s)


def main():
    B.g.OUT = B.ROOT
    D = B.read("stable.json")
    M = B.read("stable_more.json") if os.path.exists(os.path.join(B.ROOT, "data", "stable_more.json")) else {}
    made = [u for lang in ("en", "zh") for pl in ORDER for u in [page(lang, pl, D, M)] if u]
    sitemap(made)
    print("wrote", len(made), "platform pages")


if __name__ == "__main__":
    main()
