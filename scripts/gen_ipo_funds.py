"""Hong Kong IPO fund allocation: /calculator/hk-ipo/ and /zh/calculator/hk-ipo/.

    python scripts/gen_ipo_funds.py

The page holds no market data. The browser reads data/hkipo.json,
hkipo_margin.json, hkipo_prospectus.json and hkipo_odds.json from this site, which the HK IPO
job keeps current, so this only needs a rerun when the text, the
styles or the menu change. The arithmetic is in assets/zx/funds.js.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_ipo_funds"]
import gen_home as gh  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g = gh.g


def build(lang):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    T = lambda a, b: a if zh else b  # noqa: E731
    path = f"{p}/calculator/hk-ipo/"
    name = T("港股打新资金分配", "HK IPO fund allocation")
    odds = json.load(open(os.path.join(ROOT, "data", "hkipo_odds.json"), encoding="utf-8"))
    n_pts = odds.get("n_pts") or sum(bool(r.get("pts")) for r in odds["rows"])
    lede = T("给每只正在招股的新股填一个预测涨幅，页面比较从一手到顶格的每个申购档位，算出每只该打多少手，让总的预期收益最高。",
             "Enter the gain you expect from each open IPO. The page compares every application size, from one lot to the largest allowed, and works out how many lots of each to apply for so that total expected profit is highest.")
    title = T("港股打新资金分配：每只新股该打多少手 | 珍兴资本", "HK IPO fund allocation: how many lots of each to apply for | ZX Capital")
    head = "".join(f"<span>{x}</span>" for x in (
        ["新股", "预测涨幅", "市值（港元）", "一手价格", "公配手数", "申购倍数（孖展）", "建议申购", "中签率", "预期收益", "占用本金（10 倍孖展）"] if zh else
        ["IPO", "Your expected gain", "Market cap (HK$)", "Price of one lot", "Public lots", "Margin cover", "Suggested size", "Odds", "Expected profit", "Own money at 10x margin"]))
    notes = ([("怎么分配", "每只新股可以不打、打一手、打甲组任意一档，或者打乙组任意一档，只能选一档。页面把同一天截止的新股放在一起，比较所有搭配，选本金够用、预期收益合计最高的一种。剩下的零钱也会用上，只要还能增加预期收益。截止日不同就当作资金可以接着用；如果你的券商退款慢，关掉“资金可接力”。"),
              ("优先风控", "冷门新股更容易跌破招股价，所以这个选项先看热度、再看预期收益。热门新股也会破发，热度不是保证。孖展超过 200 倍的新股才能上乙组。如果有一只孖展已到 500 倍，而且预计最终认购倍数是其他每一只的 2 倍以上，就先给它打乙头，哪怕预期收益不是最高；剩下的钱按预计最终倍数从高到低分给其他新股，还有余钱再按同样顺序加码。没有这样一只时，在 200 倍的限制内选预期收益最高的搭配。预测涨幅填 0 的不参与比较。"),
              ("预期收益", "一手价格 × 预测涨幅 × 人均中签手数，再减去你填的孖展成本。同一只新股，每档的预测涨幅相同，差别只在能中多少。它是平均值，实际结果可能差很多。"),
              ("各档中签率", f"用今年 {n_pts} 只新股的完整配发表，在甲组取 6 个点、乙组取 4 个点分别建模，中间的档位按对数插值。不到一手是中签率，超过一手是人均手数。误差范围来自没见过的新股，离截止越远范围越宽。点“看各档位”可以逐档比较。"),
              ("甲组和乙组", "认购额不超过 500 万港元是甲组，超过是乙组，各分一半公配股份。乙组人少，每一手本金中得更多，但门槛高。本金不够上乙组，或者分散打几只甲组更划算时，页面会选甲组。乙头再往上，多花七成本金，中签手数通常只多三成，所以两只冷热差不多时，常见的最优是乙头加另一只；一只明显好中时，加码那只更划算。"),
              ("占用本金", "统一按 10 倍孖展计算：认购金额（含手续费）÷ 10。可申购的档位取自招股书，最大一档是初始公开发售股数的一半。"),
              ("按人数算", "不想用模型时，可以自己填甲组和乙组的申购人数，公配手数两组各一半。乙头中签率 = 乙组手数 ÷ 乙组人数。甲组手数 ÷ 甲组人数是甲组的人均手数，对应甲组中间偏小的档位。其他档位按模型的比例推算。"),
              ("申购倍数", "大字是券商孖展目前的认购倍数，小字是模型估计的最终认购倍数，后者包括截止前还会增加的孖展和现金认购。"),
              ("公配手数", "公开发售的股数 ÷ 每手股数，甲组和乙组各一半。18C 新股按预计的最终认购倍数算上回拨：10 倍起公配占全球发售的 10%，50 倍起占 20%，小字是回拨前的手数。中签率就是按回拨后的手数算的。"),
              ("市值", "总股本 × 招股价，招股价有区间时给出上下限。总股本取自招股书。"),
              ("按比例分配的新股", "这里按多数新股的做法估算，也就是照顾小额申购。约六只里有一只严格按比例分，那时小额申购几乎不中，甲尾会好一些，招股时看不出来。")] if zh else
             [("How money is placed", "For each IPO you can skip, apply for one lot, or pick any size in pool A or pool B, but only one. IPOs closing on the same day are taken together, every combination is compared, and the affordable one with the highest total expected profit wins. Spare cash is used too, as long as it still adds to the expected profit. Different closing days are assumed to reuse the money; switch that off if your broker refunds slowly."),
              ("Caution first", "Cold IPOs fall below the offer price more often, so this option looks at heat before expected profit. Hot ones can fall too; heat is no guarantee. Only IPOs whose margin has passed 200 times may go into pool B. If one is at 500 times or more and its forecast final cover is at least twice that of every other one, it gets the first line of pool B even when that is not the most profitable plan. The rest goes to the others from the hottest down, and spare cash then raises the sizes in the same order. Without such an IPO the page picks the most profitable plan within the 200-times limit. IPOs left at zero are not compared."),
              ("Expected profit", "Price of one lot × your expected gain × average lots received, less any margin cost you enter. The gain is the same at every size of an IPO; what differs is how much you are allotted. It is an average, and actual results can be far from it."),
              ("Odds at each size", f"Fitted on the full allotment tables of {n_pts} IPOs this year at ten sizes, six in pool A and four in pool B, with the sizes between interpolated on a log scale. Below one lot it is a chance, above it the average number of lots. Ranges come from IPOs the model had not seen and widen the further the close is. Open “All sizes” to compare."),
              ("Pool A and pool B", "Applications up to HK$5 million are pool A, larger ones pool B, and each pool gets half of the public shares. Pool B has fewer applicants, so money there earns more, but the entry is high. When you cannot reach it, or several pool-A applications earn more, the page picks pool A. Above the first line of pool B, 70% more money usually brings only 30% more lots, so with two similar IPOs the best plan is often that first line plus the other IPO; when one is clearly easier to get, adding to it wins."),
              ("Own money", "Everything assumes 10x margin: the application amount, fees included, divided by ten. Permitted sizes come from the prospectus; the largest is half of the initial public tranche."),
              ("By headcount", "If you would rather not use the model, enter the applicants in pool A and pool B; each pool has half of the public lots. Odds at the first line of pool B are pool-B lots ÷ pool-B applicants. Pool-A lots ÷ pool-A applicants is the pool-A average, which belongs to a size somewhat below the middle of the pool. Other sizes keep the proportions of the model."),
              ("Margin cover", "The large figure is how many times the public shares are covered by broker margin so far. The small one is the model's estimate of final cover, with margin still to come and cash orders included."),
              ("Public lots", "Shares in the public offer ÷ shares per lot, half for each pool. Chapter 18C listings include the clawback expected at final cover: 10% of the global offering from 10 times, 20% from 50 times, with the lots before clawback in small print. The odds are worked out on the number after clawback."),
              ("Market cap", "All shares in issue after the offer × the offer price, from the low to the high end of the range. The share count comes from the prospectus."),
              ("Pro-rata IPOs", "Estimates follow what most IPOs do, which is to favour small applications. About one in six deals strictly pro rata: small sizes then get almost nothing and the top of pool A does better. Nothing shows this in advance.")])
    b = (f'<header class="fh"><div><div class="bc"><a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/hk/">{T("港股", "Hong Kong")}</a><span>/</span><span>{name}</span></div>'
         f'<h1>{name}</h1><p class="sub">{lede}</p></div>'
         f'<div class="ff"><b class="n" id="sum">–</b><small id="sumc">{T("预期收益合计，港元", "total expected profit, HK$")}</small></div>{zx_ui.share_button(lang)}</header>'
         f'<form class="fc" id="fc" onsubmit="return false">'
         f'<label>{T("可用资金（港元）", "Your money (HK$)")}<input id="cap" inputmode="numeric" autocomplete="off" value="1,000,000"></label>'
         f'<div class="lb"><span>{T("中签率", "Odds")}</span><div class="sg" id="src"><button data-v="model" class="on">{T("模型预测", "Forecast")}</button><button data-v="ppl">{T("按人数算", "By headcount")}</button></div></div>'
         f'<div class="lb"><span>{T("风险偏好", "Priority")}</span><div class="sg" id="risk"><button data-v="safe">{T("优先风控", "Caution")}</button><button data-v="gain" class="on">{T("优先收益", "Profit")}</button></div></div>'
         f'<label hidden>{T("甲组申购人数", "Pool-A applicants")}<input id="pa" inputmode="numeric" autocomplete="off" value="200,000"></label>'
         f'<label id="pw" hidden>{T("乙组申购人数", "Pool-B applicants")}<input id="ppl" inputmode="numeric" autocomplete="off" value="30,000"></label>'
         f'<label>{T("每只孖展成本（港元）", "Margin cost per IPO (HK$)")}<input id="cost" inputmode="numeric" autocomplete="off" value="0"></label>'
         f'<label class="ck"><input type="checkbox" id="reuse" checked>{T("不同截止日资金可接力", "Reuse money across closing days")}</label></form>'
         f'<p class="nt fn" id="ph" hidden>{T("两个人数会用在每只新股上。今年新股的实际人数（中位数）：截止时孖展 30 至 300 倍，甲组约 7.8 万、乙组约 1,500；300 至 1,000 倍，约 15 万和 8,700；1,000 至 3,000 倍，约 16 万和 1.2 万；3,000 倍以上，约 22 万和 2.8 万。", "Both numbers apply to every IPO. Median applicants this year, by margin multiple at the close: 30 to 300 times, about 78,000 in pool A and 1,500 in pool B; 300 to 1,000 times, 150,000 and 8,700; 1,000 to 3,000 times, 160,000 and 12,000; above 3,000 times, 220,000 and 28,000.")}</p>'
         f'<div class="ft"><div class="r h">{head}</div><div id="rows"><p class="ld">{T("正在读取招股中的新股", "Reading open IPOs")}</p></div></div>'
         f'<p class="nt fn" id="asof"></p>'
         f'<section class="light" id="plan"><h2>{T("钱这样排", "Where the money goes")}</h2><p class="sub" id="say"></p><div id="bars"></div>'
         f'<div id="cb" hidden><h3 id="ct"></h3><p class="sub" id="cs"></p><p class="lg" id="cl" hidden></p><div id="cv" role="img" aria-label="{T("每只新股投入本金和预期收益的曲线，数值见上表各档位", "Own money against expected profit for each IPO; the figures are under All sizes in the table above")}"></div></div></section>'
         f'<section class="how"><h2>{T("怎么算的", "How it is worked out")}</h2><dl>' + "".join(f"<div><dt>{a}</dt><dd>{c}</dd></div>" for a, c in notes) + "</dl>"
         f'<p class="nt">{T("预测涨幅由你自己填，本站不预测涨跌。计算只供参考，不构成投资建议；新股可能破发，孖展会放大亏损。填写的内容只保存在你的浏览器里。", "The expected gains are yours; this site does not supply any. For reference only, not investment advice: IPOs can fall on day one and margin magnifies losses. What you enter stays in your browser.")}</p>'
         f'<a class="go" href="{p}/hk/ipo/">{T("看打新日历和孖展走势", "IPO calendar and margin trends")}</a> <a class="go" style="margin-left:28px" href="{p}/hk/ipo-odds/">{T("看新股中签率预测", "Allotment odds forecast")}</a></section>')
    ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": name, "description": lede, "applicationCategory": "FinanceApplication",
          "operatingSystem": "Any", "url": "https://zxcapitalgroup.com" + path, "offers": {"@type": "Offer", "price": "0"},
          "creator": {"@type": "Organization", "name": "ZX Capital"}}
    zx_ui.page(lang, title, lede, path, b, "funds", {}, current="/calculator/hk-ipo/", ld=ld, share=True)
    return path


def main():
    g.OUT = ROOT
    print("wrote", build("zh"), build("en"))


if __name__ == "__main__":
    main()
