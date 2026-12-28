"""Convertible-bond pages: /zh/cb/ (and /cb/ for completeness), built daily.

The old pages pulled a quote list from Eastmoney's push2 server in the
visitor's browser and read its fields in the wrong order: conversion value was
shown as premium, pure-bond value as conversion value, the conversion price as
remaining size. Everything downstream (double-low, every screen) was off.

This script reads Eastmoney's data centre instead (one report with the bond
terms plus live quote columns), works out the numbers once, and writes static
pages with the tables already in them. The data centre answers from outside
China, so it runs in Actions after the A-share close.

    python scripts/gen_cb.py            # fetch, write data/cb.json and 16 pages
    python scripts/gen_cb.py --offline  # rebuild pages from data/cb.json
"""
import datetime
import json
import math
import os
import re
import statistics
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_cb"]
import gen_home as gh  # noqa: E402
import zx_ui as zui  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc

DATA = os.path.join(ROOT, "data", "cb.json")
CN = datetime.timezone(datetime.timedelta(hours=8))

COLUMNS = ("SECURITY_CODE,SECURITY_NAME_ABBR,CONVERT_STOCK_CODE,SECURITY_SHORT_NAME,RATING,"
           "EXPIRE_DATE,VALUE_DATE,PAY_INTEREST_DAY,INTEREST_RATE_EXPLAIN,REDEEM_CLAUSE,"
           "ACTUAL_ISSUE_SCALE,LISTING_DATE,DELIST_DATE,TRANSFER_START_DATE,"
           "NOTICE_DATE_SH,RECORD_DATE_SH,EXECUTE_PRICE_SH,EXECUTE_REASON_SH")
QUOTES = ("f2~01~CONVERT_STOCK_CODE~CONVERT_STOCK_PRICE,f3~01~CONVERT_STOCK_CODE~STOCK_CHG,"
          "f2~10~SECURITY_CODE~CURRENT_BOND_PRICE,f3~10~SECURITY_CODE~BOND_CHG,"
          "f235~10~SECURITY_CODE~TRANSFER_PRICE,f236~10~SECURITY_CODE~TRANSFER_VALUE,"
          "f237~10~SECURITY_CODE~TRANSFER_PREMIUM_RATIO,f239~10~SECURITY_CODE~RESALE_TRIG_PRICE,"
          "f240~10~SECURITY_CODE~REDEEM_TRIG_PRICE")
URL = ("https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_BOND_CB_LIST"
       f"&columns={COLUMNS}&quoteColumns={QUOTES}&pageSize=500&pageNumber={{}}"
       "&sortColumns=PUBLIC_START_DATE&sortTypes=-1&source=WEB&client=WEB")

RATING_ORDER = ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-",
                "BB+", "BB", "BB-", "B+", "B", "B-", "CCC", "CC", "C"]


def rating_rank(r):
    return RATING_ORDER.index(r) if r in RATING_ORDER else 99


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def day(v):
    return v[:10] if isinstance(v, str) and len(v) >= 10 else None


# ---------------------------------------------------------------- fetch + derive
def fetch():
    rows = []
    for page in range(1, 6):
        req = urllib.request.Request(URL.format(page), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=40) as r:
            res = json.load(r).get("result") or {}
        rows += res.get("data") or []
        if page >= (res.get("pages") or 1):
            break
    return rows


def redeem_price(clause):
    """Maturity redemption price per 100 face, from the redemption clause."""
    c = clause or ""
    m = (re.search(r"(?:期满|到期)[^。]*?(\d{3}(?:\.\d+)?)\s*%", c)
         or re.search(r"(?:期满|到期)[^。]*?(\d{3}(?:\.\d+)?)\s*元", c))
    if not m:
        return None
    v = float(m.group(1))
    return v if 100 <= v <= 130 else None


def coupons(text):
    v = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", text or "")]
    return [x for x in v if 0 <= x <= 10] or None


def ytm(price, today, value_date, expire, pay_day, cps, redeem):
    """Pre-tax yield to maturity, annual compounding. Chinese convertibles trade
    on full price, so the quote is what you pay."""
    if not (price and value_date and expire and cps and redeem):
        return None
    try:
        vd = datetime.date.fromisoformat(value_date)
        ex = datetime.date.fromisoformat(expire)
    except ValueError:
        return None
    if ex <= today:
        return None
    flows = []
    n = ex.year - vd.year
    for k in range(1, n + 1):
        try:
            d = vd.replace(year=vd.year + k)
        except ValueError:  # 29 Feb
            d = vd.replace(year=vd.year + k, day=28)
        if d <= today:
            continue
        cpn = cps[k - 1] if k - 1 < len(cps) else cps[-1]
        amt = redeem if k == n else cpn
        flows.append(((d - today).days / 365.0, amt))
    if not flows:
        return None

    def pv(r):
        return sum(a / (1 + r) ** t for t, a in flows) - price
    lo, hi = -0.9, 3.0
    if pv(lo) * pv(hi) > 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        if pv(lo) * pv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return round(mid * 100, 2)


def derive(rows, today):
    out = []
    for r in rows:
        price = num(r.get("CURRENT_BOND_PRICE"))
        if r.get("DELIST_DATE") or not r.get("LISTING_DATE") or not price:
            continue
        exp = day(r.get("EXPIRE_DATE"))
        years = None
        if exp:
            years = round((datetime.date.fromisoformat(exp) - today).days / 365.25, 2)
            if years < 0:
                continue
        conv = num(r.get("TRANSFER_PRICE"))
        stock = num(r.get("CONVERT_STOCK_PRICE"))
        value = num(r.get("TRANSFER_VALUE"))
        prem = num(r.get("TRANSFER_PREMIUM_RATIO"))
        if value is None and conv and stock:
            value = 100 * stock / conv
        if prem is None and value:
            prem = (price / value - 1) * 100
        red = redeem_price(r.get("REDEEM_CLAUSE"))
        reason = r.get("EXECUTE_REASON_SH")
        rec = day(r.get("RECORD_DATE_SH"))
        status = None
        if reason == "4" and (not rec or rec >= today.isoformat()):
            status = ["called", rec, num(r.get("EXECUTE_PRICE_SH"))]
        elif reason == "6" and day(r.get("NOTICE_DATE_SH")):
            status = ["waived", day(r.get("NOTICE_DATE_SH")), None]
        elif reason == "5" and (not rec or rec >= today.isoformat()):
            status = ["maturing", rec, num(r.get("EXECUTE_PRICE_SH"))]
        out.append({
            "code": r["SECURITY_CODE"], "name": r["SECURITY_NAME_ABBR"],
            "stock_code": r.get("CONVERT_STOCK_CODE"), "stock": r.get("SECURITY_SHORT_NAME"),
            "price": round(price, 3), "chg": num(r.get("BOND_CHG")),
            "sp": stock, "schg": num(r.get("STOCK_CHG")),
            "conv": conv, "value": round(value, 2) if value else None,
            "prem": round(prem, 2) if prem is not None else None,
            "dl": round(price + prem, 2) if prem is not None else None,
            "ratio": round(stock / conv * 100, 1) if stock and conv else None,
            "put_trig": num(r.get("RESALE_TRIG_PRICE")), "call_trig": num(r.get("REDEEM_TRIG_PRICE")),
            "rating": r.get("RATING") or "-", "years": years, "expire": exp,
            "scale": num(r.get("ACTUAL_ISSUE_SCALE")), "redeem": red,
            "ytm": ytm(price, today, day(r.get("VALUE_DATE")), exp, r.get("PAY_INTEREST_DAY"),
                       coupons(r.get("INTEREST_RATE_EXPLAIN")), red),
            "conv_start": day(r.get("TRANSFER_START_DATE")),
            "status": status,
        })
    return out


# ---------------------------------------------------------------- screens
def ok_credit(b):
    return rating_rank(b["rating"]) <= RATING_ORDER.index("A-")


def live(b):
    return not b["status"] or b["status"][0] == "waived"


def s_tanbing(bs, today):
    x = [b for b in bs if b["price"] <= 110 and ok_credit(b) and live(b) and (b["years"] or 0) >= 0.5]
    return sorted(x, key=lambda b: b["price"])


def s_shuangdi(bs, today):
    x = [b for b in bs if b["dl"] is not None and ok_credit(b) and live(b) and (b["years"] or 0) >= 0.5]
    return sorted(x, key=lambda b: b["dl"])[:30]


def s_zhuangu(bs, today):
    t = today.isoformat()
    x = [b for b in bs if b["prem"] is not None and b["prem"] < 0 and b["conv_start"] and b["conv_start"] <= t]
    return sorted(x, key=lambda b: b["prem"])


def s_qiangshu(bs, today):
    x = [b for b in bs if (b["status"] and b["status"][0] == "called") or (b["ratio"] or 0) >= 120]
    return sorted(x, key=lambda b: (not (b["status"] and b["status"][0] == "called"), -(b["ratio"] or 0)))


def s_xiaxiu(bs, today):
    x = [b for b in bs if (b["ratio"] or 999) < 85 and b["price"] < 115 and live(b) and (b["years"] or 0) >= 0.5]
    return sorted(x, key=lambda b: b["ratio"])


def s_huishou(bs, today):
    x = [b for b in bs if b["put_trig"] and b["sp"] and (b["years"] or 99) <= 2.2
         and b["sp"] <= b["put_trig"] * 1.15 and live(b)]
    return sorted(x, key=lambda b: b["sp"] / b["put_trig"])


def s_wangge(bs, today):
    x = [b for b in bs if 100 <= b["price"] <= 130 and ok_credit(b) and live(b) and (b["years"] or 0) >= 1]
    return sorted(x, key=lambda b: b["dl"] if b["dl"] is not None else 999)


# key, zh name, en name, zh rule, en rule, columns, zh text, en text
STRATS = [
    ("tanbing", "摊大饼", "Low-price basket",
     "价格 ≤ 110 · 评级 A- 及以上 · 剩余期限半年以上 · 未公告强赎",
     "Price ≤ 110 · rated A- or better · over six months left · not called",
     ["name", "price", "chg", "prem", "ytm", "years", "rating"],
     ("把钱平均分给一篮子低价转债，单只不重仓。低价转债离到期赎回价不远，只要发行人不违约，持有到期大体能拿回本金和利息；正股一旦大涨，转股价值会把债价带上去。",
      "低价往往有原因。评级下调、正股退市风险（名字带 ST 的）和临近回售期的转债要逐只看公告，分散只是降低单只踩雷的影响，不能消除它。"),
     ("Spread money evenly across many cheap bonds. A low price sits close to the maturity redemption price, so held to term you mostly get principal and coupons back unless the issuer defaults, and a stock rally lifts the bond through its conversion value.",
      "Cheap usually has a reason. Check downgrades, delisting risk (names with ST) and issuers near the put window one by one; spreading out limits the damage from one default, it does not remove it.")),
    ("shuangdi", "双低", "Double-low",
     "按 价格 + 溢价率 从低到高 · 取前 30 · 评级 A- 及以上 · 未公告强赎",
     "Ranked by price + premium · top 30 · rated A- or better · not called",
     ["rank", "name", "price", "prem", "dl", "ytm", "years", "rating"],
     ("双低值 = 转债价格 + 转股溢价率（百分点）。价格低意味着下跌空间有限，溢价率低意味着正股上涨时转债跟得上。按双低值排序取前若干只，定期（常见是每周或每月）轮动换仓。",
      "双低只看价格结构，不看基本面；排名靠前的常有信用或退市风险。轮动的交易成本、强赎导致的被动卖出，都会吃掉一部分收益。"),
     ("Double-low = bond price + conversion premium (in points). A low price limits the downside; a low premium means the bond follows the stock up. Hold the lowest-ranked bonds and rotate on a schedule, weekly or monthly.",
      "The ranking looks only at price structure, not at the business; the top of the list often carries credit or delisting risk. Trading costs and forced sales on calls eat into returns.")),
    ("zhuangu", "转股套利", "Conversion arbitrage",
     "转股溢价率 < 0 · 已进入转股期",
     "Conversion premium below zero · conversion period open",
     ["name", "price", "value", "prem", "sp", "schg", "conv_start"],
     ("转股溢价率为负，说明按转股价把转债换成股票更值钱。T 日买入转债并申请转股，T+1 日拿到股票卖出，赚的是两者之差。",
      "股票要到下一个交易日才能卖，隔夜正股下跌可能吃掉全部价差；负溢价通常只在正股大涨或接近强赎时短暂出现。这里是收盘数据，盘中的价差会不同。"),
     ("A negative premium means the shares you get on conversion are worth more than the bond. Buy the bond, convert the same day, and sell the shares the next trading day.",
      "The shares arrive a day later, and an overnight drop can wipe out the spread. Negative premiums show up briefly, usually in sharp rallies or near a call. These are closing prices; intraday spreads differ.")),
    ("qiangshu", "强赎", "Calls",
     "已公告强赎，或正股价 ≥ 转股价的 120%",
     "Call announced, or stock at 120% of the conversion price or more",
     ["name", "price", "prem", "ratio", "call_trig", "status"],
     ("多数转债约定：转股期内正股连续 30 个交易日中有 15 天收盘不低于转股价的 130%，公司可以按约 100 元加利息提前赎回。公告强赎后，转债价格会向转股价值收敛。",
      "持有人要在最后转股日前卖出或转股，否则只能按约 100 元被赎回，高价转债可能因此损失三成以上。“公告不强赎”的转债会在承诺期满后重新计算。"),
     ("Most bonds let the issuer redeem early at about 100 plus interest once the stock closes at 130% of the conversion price on 15 of 30 trading days. After a call the bond converges to its conversion value.",
      "Holders must sell or convert before the last conversion day or be redeemed at about 100, which can cost a third of a high-priced bond. Bonds whose issuers waived the call are re-tested when the waiver period ends.")),
    ("xiaxiu", "下修", "Reset candidates",
     "正股价 < 转股价的 85% · 价格 < 115 · 剩余期限半年以上 · 未公告强赎",
     "Stock below 85% of the conversion price · price under 115 · over six months left · not called",
     ["name", "price", "ratio", "prem", "ytm", "years", "rating"],
     ("正股长期低于转股价的 85%（常见条款，具体以募集说明书为准）时，董事会可以提议向下修正转股价。下修后转股价值上升，转债价格通常随之上涨。公司临近回售期、不想还钱时更有动力下修。",
      "下修要股东大会通过，大股东可能否决；下修幅度也受净资产等下限约束。条件满足不等于一定会下修。"),
     ("When the stock stays below 85% of the conversion price (a common clause; check each prospectus) the board may propose a lower conversion price, which lifts conversion value and usually the bond. Issuers facing the put window have the most reason to do it.",
      "A reset needs shareholder approval and can be voted down, and floors such as book value limit how far it can go. Meeting the condition does not mean it will happen.")),
    ("huishou", "回售", "Put-back",
     "剩余期限约 2 年以内 · 正股价 ≤ 回售触发价的 115%",
     "About two years or less left · stock at or below 115% of the put trigger",
     ["name", "price", "sp", "put_trig", "putdist", "years", "ytm"],
     ("多数转债在最后两个计息年度设有条件回售：正股连续 30 个交易日低于转股价的 70% 时，持有人可按面值加利息卖回给公司。回售价给价格提供了一个底。",
      "回售通常每年只能行使一次，且只在申报期内有效；发行人也可能抢先下修转股价，让回售条件失效。以公司公告为准。"),
     ("In the last two coupon years most bonds carry a conditional put: if the stock closes below 70% of the conversion price for 30 straight trading days, holders can sell back at par plus interest, which puts a floor under the price.",
      "The put can usually be used once a year, only in the filing window, and the issuer can pre-empt it by resetting the conversion price. Go by the issuer's announcements.")),
    ("wangge", "网格", "Grid candidates",
     "价格 100–130 · 评级 A- 及以上 · 剩余期限一年以上 · 未公告强赎 · 按双低排序",
     "Price 100–130 · rated A- or better · over a year left · not called · ranked by double-low",
     ["name", "price", "prem", "dl", "rating", "years", "scale"],
     ("网格交易在价格区间内分档挂单，下跌分批买、上涨分批卖。转债下有债底、上不封顶，价格在 100–130 之间、期限还长的品种比较适合来回做。",
      "单边上涨会过早卖光，单边下跌会买满后被套；网格间距和仓位要按自己的资金定。这里只是候选池，不是买卖信号。"),
     ("A grid places staggered orders in a band: buy in steps on the way down, sell in steps on the way up. Bonds between 100 and 130 with time left have a floor below and room above, which suits it.",
      "A one-way rally sells you out early and a one-way fall fills every order; size the grid to your own money. This is a candidate list, not a trade signal.")),
]
FULL = {"tanbing": ("摊大饼策略", "Low-price basket"), "shuangdi": ("双低策略", "Double-low"),
        "zhuangu": ("转股套利", "Conversion arbitrage"), "qiangshu": ("强赎博弈", "Forced calls"),
        "xiaxiu": ("下修博弈", "Conversion-price resets"), "huishou": ("回售博弈", "Put-back"),
        "wangge": ("网格交易", "Grid candidates")}
SCREEN = {"tanbing": s_tanbing, "shuangdi": s_shuangdi, "zhuangu": s_zhuangu, "qiangshu": s_qiangshu,
          "xiaxiu": s_xiaxiu, "huishou": s_huishou, "wangge": s_wangge}

COLS = {  # key: (zh, en, numeric?)
    "rank": ("#", "#", True), "name": ("转债", "Bond", False), "price": ("现价", "Price", True),
    "chg": ("涨跌", "Chg", True), "stock": ("正股", "Stock", False), "schg": ("正股涨跌", "Stock chg", True),
    "sp": ("正股价", "Stock", True), "value": ("转股价值", "Conv. value", True),
    "prem": ("溢价率", "Premium", True), "dl": ("双低", "Double-low", True),
    "ytm": ("到期收益率", "YTM", True), "years": ("剩余年限", "Years left", True),
    "rating": ("评级", "Rating", True), "scale": ("发行规模(亿)", "Issue (bn)", True),
    "ratio": ("正股/转股价", "Stock/conv.", True), "call_trig": ("强赎触发价", "Call trigger", True),
    "put_trig": ("回售触发价", "Put trigger", True), "putdist": ("距回售触发", "To put trigger", True),
    "status": ("状态", "Status", False), "conv_start": ("转股起始日", "Conversion from", False),
}


def f2(v, d=2):
    return "-" if v is None else f"{v:,.{d}f}"


def cell(k, b, zh, rank=None):
    def sign(v, suffix="%"):
        if v is None:
            return '<td data-v="">-</td>'
        cls = "up" if v > 0 else "dn" if v < 0 else ""
        return f'<td data-v="{v}" class="{cls}">{v:+.2f}{suffix}</td>'
    if k == "rank":
        return f'<td data-v="{rank}" class="mut">{rank}</td>'
    if k == "name":
        tag = ""
        if b["status"]:
            t = {"called": ("已公告强赎", "Called"), "maturing": ("到期赎回", "Maturing"),
                 "waived": ("", "")}[b["status"][0]]
            if t[0]:
                tag = f' <span class="tag {b["status"][0]}">{t[0] if zh else t[1]}</span>'
        # Chinese tables link to this site's page for the bond (gen_cb_bonds.py);
        # the English ones keep the Eastmoney quote
        link = (f'href="/zh/cb/{b["code"]}/"' if zh else
                f'href="https://quote.eastmoney.com/bond/{"sh" if b["code"].startswith("11") else "sz"}'
                f'{b["code"]}.html" target="_blank" rel="noopener"')
        return (f'<td data-v="{esc(b["name"])}" class="nm"><a class="bn" {link}>'
                f'{esc(b["name"])}</a>{tag}<span class="cd">{b["code"]} · {esc(b["stock"] or "")}</span></td>')
    if k in ("chg", "schg"):
        return sign(b[k])
    if k == "prem":
        v = b["prem"]
        return f'<td data-v="{"" if v is None else v}">{f2(v)}%</td>' if v is not None else '<td data-v="">-</td>'
    if k == "ytm":
        v = b["ytm"]
        cls = "neg" if v is not None and v < 0 else ""
        return f'<td data-v="{"" if v is None else v}" class="{cls}">{"-" if v is None else f"{v:.2f}%"}</td>'
    if k == "rating":
        return f'<td data-v="{rating_rank(b["rating"])}">{esc(b["rating"])}</td>'
    if k == "ratio":
        v = b["ratio"]
        return f'<td data-v="{"" if v is None else v}">{"-" if v is None else f"{v:.0f}%"}</td>'
    if k == "putdist":
        v = (b["sp"] / b["put_trig"] - 1) * 100 if b["sp"] and b["put_trig"] else None
        return f'<td data-v="{"" if v is None else round(v, 2)}">{"-" if v is None else f"{v:+.1f}%"}</td>'
    if k == "status":
        s = b["status"]
        if s and s[0] == "called":
            txt = (f'已公告强赎{"，登记日 " + s[1][5:] if s[1] else ""}' if zh else
                   f'Called{", record date " + s[1][5:] if s[1] else ""}')
            return f'<td data-v="0"><span class="tag called">{txt}</span></td>'
        if s and s[0] == "waived":
            txt = f'{s[1]} 公告不强赎' if zh else f'Call waived {s[1]}'
            return f'<td data-v="2" class="mut">{txt}</td>'
        hit = b["sp"] and b["call_trig"] and b["sp"] >= b["call_trig"]
        txt = ("正股已在触发价上方" if hit else "接近触发价") if zh else ("Stock above trigger" if hit else "Near trigger")
        return f'<td data-v="{1 if hit else 3}">{txt}</td>'
    if k == "conv_start":
        return f'<td data-v="{b["conv_start"] or ""}" class="mut">{b["conv_start"] or "-"}</td>'
    if k == "price":
        return f'<td data-v="{b["price"]}">{b["price"]:.3f}</td>'
    if k in ("years",):
        return f'<td data-v="{"" if b[k] is None else b[k]}">{f2(b[k])}</td>'
    v = b.get(k)
    return f'<td data-v="{"" if v is None else v}">{f2(v)}</td>'


def table(bs, cols, zh, tid="t"):
    th = "".join(f'<th data-k="{i}" class="{"nm" if k == "name" else ""}">{COLS[k][0 if zh else 1]}</th>'
                 for i, k in enumerate(cols))
    rows = "".join("<tr>" + "".join(cell(k, b, zh, i + 1) for k in cols) + "</tr>"
                   for i, b in enumerate(bs))
    if not bs:
        rows = (f'<tr><td colspan="{len(cols)}" class="empty">'
                f'{"今天没有符合条件的转债。" if zh else "Nothing meets the rules today."}</td></tr>')
    long = len(bs) > 25
    more = f'<button type="button" class="cbmore">{f"展开全部 {len(bs)} 只" if zh else f"Show all {len(bs)}"}</button>' if long else ""
    return f'<div class="cbt{" cut" if long else ""}"><table id="{tid}"><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div>{more}'


# ---------------------------------------------------------------- chart
GROUPS = (("AAA / AA+", "AAA / AA+"), ("AA / AA-", "AA / AA-"), ("A+ 到 A-", "A+ to A-"), ("BBB+ 及以下", "BBB+ and below"))


def rgroup(rating):
    rk = rating_rank(rating)
    return 0 if rk <= 1 else 1 if rk <= 3 else 2 if rk <= 6 else 3


def dots(bs):
    """What cb-hero.js draws; the safest ratings last, so they stay on top."""
    return [[b["name"], round(b["price"], 2), round(b["prem"], 1), b["code"], rgroup(b["rating"]), b["rating"], round(b["dl"], 1)]
            for b in sorted(bs, key=lambda b: -rating_rank(b["rating"])) if b["prem"] is not None and b["dl"] is not None]


# ---------------------------------------------------------------- pages
CB_CSS = """
.cb .hub-h{padding:40px 0 18px}
.cb .meta{font-size:12.5px;color:#64748b;margin-top:10px}
.cb .meta b{color:#94a3b8;font-weight:500}
.cbnav{display:flex;gap:6px;flex-wrap:wrap;margin:4px 0 26px;padding-bottom:18px;border-bottom:1px solid #161d2a}
.cbnav a{font-size:13px;color:#94a3b8;padding:7px 14px;border-radius:999px;border:1px solid #1c2433;background:#0b0f16;transition:all .15s}
.cbnav a:hover{color:#e2e8f0;border-color:#2a3446}
.cbnav a.on{color:#06080d;background:#e2e8f0;border-color:#e2e8f0;font-weight:600}
.cbnav a span{font-family:'Space Mono',monospace;font-size:11px;opacity:.65;margin-left:6px}
.kp{display:grid;grid-template-columns:repeat(5,1fr);background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;margin-bottom:22px}
.kp div{padding:16px 18px;box-shadow:inset -1px -1px 0 #161d2a}
.kp small{display:block;font-size:12px;color:#64748b;margin-bottom:6px}
.kp b{font-family:'Space Mono',monospace;font-size:22px;color:#f1f5f9;font-weight:700;letter-spacing:-.02em}
.kp em{font-style:normal;font-size:12px;color:#64748b;margin-left:4px}
.cbsec{margin:34px 0}
.cbsec>h2{font-size:20px;color:#f1f5f9;letter-spacing:-.02em;margin-bottom:6px}
.cbsec>p.sub{font-size:13.5px;color:#64748b;margin-bottom:16px}
.chart{padding:18px 18px 8px}
.leg{display:flex;flex-wrap:wrap;gap:16px;font-size:12px;color:#94a3b8;margin:0 0 8px 4px}
.leg i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:0}
.cbg{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.cbg a{display:flex;flex-direction:column;gap:6px;padding:16px 18px;border:1px solid #161d2a;border-radius:14px;background:#0b0f16;transition:border-color .15s,transform .15s}
.cbg a:hover{border-color:#2a3446;transform:translateY(-2px)}
.cbg .n{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.cbg h3{font-size:16px;color:#f1f5f9;font-weight:600}
.cbg .c{font-family:'Space Mono',monospace;font-size:22px;color:#f1f5f9;font-weight:700}
.cbg .c small{font-size:11px;color:#64748b;font-weight:400;margin-left:3px}
.cbg p{font-size:12.5px;color:#64748b;line-height:1.65}
.cbg .all{background:transparent;border-style:dashed;justify-content:center}
.cbg .all h3{color:#94a3b8}
.tool{display:flex;gap:10px;align-items:center;margin-bottom:12px}
.tool input{flex:1;max-width:320px;background:#0b0f16;border:1px solid #1c2433;border-radius:10px;padding:10px 14px;color:#e2e8f0;font-size:14px;outline:none}
.tool input:focus{border-color:#334155}
.tool span{font-size:12.5px;color:#64748b}
.cbt{border:1px solid #161d2a;border-radius:14px;overflow:auto;max-height:720px;background:#0b0f16}
.cbt table{width:100%;border-collapse:collapse;font-size:13px;min-width:760px}
.cbt th{text-transform:none;letter-spacing:0;position:sticky;top:0;z-index:2;background:#0e131b;text-align:right;font-size:12px;font-weight:500;color:#64748b;padding:11px 14px;border-bottom:1px solid #1c2433;white-space:nowrap;cursor:pointer;user-select:none}
.cbt th:first-child,.cbt td:first-child,.cbt .nm{text-align:left}
.cbt th:hover{color:#e2e8f0}
.cbt th.s1::after{content:" ↑";color:#e2e8f0}.cbt th.s2::after{content:" ↓";color:#e2e8f0}
.cbt td{text-align:right;padding:10px 14px;border-bottom:1px solid rgba(22,29,42,.8);color:#cbd5e1;font-family:'Space Mono',monospace;font-size:12.5px;white-space:nowrap}
.cbt td.nm{font-family:inherit;position:sticky;left:0;background:#0b0f16;z-index:1}.cbt th.nm{left:0;z-index:3}
.cbt tr:hover td{background:#0f141d}
.cbt .bn{color:#f1f5f9;font-weight:600;font-size:13.5px}
.cbt .bn:hover{color:#00dc82}
.cbt .cd{display:block;font-size:11px;color:#64748b;margin-top:2px;font-family:'Space Mono',monospace}
.cbt .mut{color:#64748b}.cbt .neg{color:#94a3b8}
.cbt .empty{text-align:center;color:#64748b;padding:34px;font-family:inherit}
.tag{display:inline-block;font-family:inherit;font-size:11px;font-weight:600;padding:2px 7px;border-radius:6px;margin-left:6px;vertical-align:1px}
.tag.called{background:rgba(240,160,80,.14);color:#f0a050}.tag.maturing{background:rgba(148,163,184,.14);color:#94a3b8}
html[lang=zh] .up{color:#f04a5a}html[lang=zh] .dn{color:#16c784}
html[lang=en] .up{color:#16c784}html[lang=en] .dn{color:#f04a5a}
.rules{display:flex;flex-wrap:wrap;gap:8px;margin:2px 0 20px}
.rules span{font-size:12.5px;color:#cbd5e1;background:#0e131b;border:1px solid #1c2433;border-radius:8px;padding:6px 11px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:26px}
.two div{border:1px solid #161d2a;border-radius:14px;padding:18px 20px;background:#0b0f16}
.two h3{font-size:13px;color:#94a3b8;font-weight:600;margin-bottom:8px;letter-spacing:.02em}
.two p{font-size:14px;color:#cbd5e1;line-height:1.85}
.two .warn h3{color:#f0a050}
.defs{display:grid;grid-template-columns:repeat(2,1fr);gap:10px 28px;font-size:13.5px;color:#94a3b8;line-height:1.8}
.defs b{color:#e2e8f0;font-weight:600;margin-right:6px}
.cbdisc{font-size:12.5px;color:#64748b;line-height:1.8;border-top:1px solid #161d2a;padding-top:18px;margin:30px 0 50px}
@media(max-width:900px){.kp{grid-template-columns:repeat(3,1fr)}.cbg{grid-template-columns:repeat(2,1fr)}.two,.defs{grid-template-columns:1fr}}
@media(max-width:560px){.kp{grid-template-columns:repeat(2,1fr)}.kp b{font-size:19px}.cbg{grid-template-columns:1fr}.chart{padding:12px 6px 4px}.cbnav a{padding:6px 11px}}
"""

# phones: the long table shows its first rows, the seven screens stand two abreast
LONG_CSS = """
.cbmore{display:none}
@media(max-width:560px){
.old .cbt.cut tbody tr:nth-child(n+21){display:none}
.old .cbt.cut+.cbmore{display:block;width:100%;margin:4px 0 26px;padding:12px;border:0;border-radius:var(--r3);background:var(--ink3);color:var(--tx);font:500 var(--s2)/1.4 inherit;cursor:pointer}
.old .cb .cbg{grid-template-columns:1fr 1fr;gap:0 22px}.old .cb .cbg a{padding:12px 0 14px}.old .cb .cbg p{font-size:var(--s1);line-height:1.6;margin:2px 0 0}.old .cb .cbg .c{font-size:var(--s4)}
}
"""

CB_JS = """
(function(){
document.querySelectorAll('.cbt table').forEach(function(t){
 var tb=t.tBodies[0],ths=t.tHead.rows[0].cells;
 Array.prototype.forEach.call(ths,function(th,i){th.addEventListener('click',function(){
  var dir=th.classList.contains('s1')?-1:1;
  Array.prototype.forEach.call(ths,function(x){x.classList.remove('s1','s2')});
  th.classList.add(dir>0?'s1':'s2');
  var rows=Array.prototype.slice.call(tb.rows);
  rows.sort(function(a,b){var x=a.cells[i].getAttribute('data-v'),y=b.cells[i].getAttribute('data-v');
   if(x===''||x===null)return 1;if(y===''||y===null)return -1;
   var nx=parseFloat(x),ny=parseFloat(y);
   if(!isNaN(nx)&&!isNaN(ny))return (nx-ny)*dir;return x.localeCompare(y,'zh')*dir});
  rows.forEach(function(r){tb.appendChild(r)});
 })});
});
var q=document.getElementById('cbq');
if(q){var tb=document.querySelector('#all tbody'),n=document.getElementById('cbn');
 q.addEventListener('input',function(){var s=q.value.trim().toLowerCase(),c=0;
  Array.prototype.forEach.call(tb.rows,function(r){var hit=!s||r.cells[0].textContent.toLowerCase().indexOf(s)>=0;
   r.style.display=hit?'':'none';if(hit)c++});
  if(n)n.textContent=c});}
})();
"""

LONG_JS = """
document.querySelectorAll('.cbmore').forEach(function(b){b.addEventListener('click',function(){b.previousElementSibling.classList.remove('cut')})});
(function(){var q=document.getElementById('cbq');if(q)q.addEventListener('input',function(){if(q.value)document.querySelector('#all').parentNode.classList.remove('cut')})})();
"""


def subnav(cur, zh, counts, p):
    items = [("", "概览" if zh else "Overview", None)] + \
            [(k, z if zh else e, counts[k]) for k, z, e, *_ in STRATS]
    out = []
    for k, label, n in items:
        href = f'{p}/cb/{k + ".html" if k else ""}'
        cnt = f"<span>{n}</span>" if n is not None else ""
        out.append(f'<a href="{href}" class="{"on" if k == cur else ""}">{label}{cnt}</a>')
    return '<nav class="cbnav">' + "".join(out) + "</nav>"


def header(zh, p, crumbs, title, lede, d):
    bc = (f'<a href="{p}/">{"首页" if zh else "Home"}</a> <span>/</span> '
          f'<a href="/zh/a-share/">{"A股" if zh else "A-shares"}</a> <span>/</span> ')
    bc += " <span>/</span> ".join(crumbs)
    when = d["fetched_cn"]
    meta = (f'<b>最近一个交易日收盘</b> · 抓取于 {when}（北京时间）· 东方财富数据中心 · 每个交易日更新' if zh else
            f'<b>Last trading day close</b> · fetched {when} Beijing time · Eastmoney data centre · updated each trading day')
    return (f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div>'
            f'<h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')


def disclaimer(zh):
    return ('<p class="cbdisc">' + (
        "本页数据来自东方财富数据中心的公开接口，到期收益率由本站按募集说明书中的票息和到期赎回价计算（税前、年复利），"
        "可能与其他来源略有差异。筛选条件是常见做法的简化版，不构成投资建议；交易前请以交易所行情和公司公告为准。"
        if zh else
        "Data from Eastmoney's public data centre. Yield to maturity is computed here from the coupons and maturity "
        "redemption price in each prospectus (pre-tax, annual compounding) and may differ slightly from other sources. "
        "The screens are simplified versions of common practice, not advice; check exchange quotes and company "
        "announcements before trading.") + "</p>")


def gen_index(lang, d, bs, res, today):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/cb/"
    counts = {k: len(v) for k, v in res.items()}
    prices = [b["price"] for b in bs]
    prems = [b["prem"] for b in bs if b["prem"] is not None]
    under = sum(1 for x in prices if x < 100)
    title = "可转债" if zh else "Convertible bonds"
    lede = (f"沪深两市 {len(bs)} 只在市可转债的价格、转股溢价率和到期收益率，以及七种常用筛选。"
            "点表头可以排序，点转债名称看单券详情（强赎、下修、回售进度和历史走势）。" if zh else
            f"Price, conversion premium and yield to maturity for all {len(bs)} listed convertibles in "
            "Shanghai and Shenzhen, with seven common screens. Click a header to sort.")
    h = gh.shell(lang, ("可转债：双低、强赎、下修、回售筛选与全市场数据 | 珍兴资本" if zh else
                        "China convertible bonds: screens and full market data | ZX Capital"),
                 lede, path, "/cb/")
    h = h.replace("</head>", f"<style>{CB_CSS}{LONG_CSS}</style></head>")
    h += '<div class="hx cb">'
    med = statistics.median(prices)
    h += (f'<header class="fst"><div class="bar0"><div class="bc"><a href="{p}/">{"首页" if zh else "Home"}</a> <span>/</span> <a href="/zh/a-share/">{"A股" if zh else "A-shares"}</a> <span>/</span> <span>{title}</span></div></div>'
          f'<div class="ftop"><div><h1>{title}</h1><div class="fpr n"><b>{med:.1f}</b><small>{"元，全市场价格中位数" if zh else "yuan, median price"}</small></div>'
          f'<p class="fah">{esc(lede)}</p></div><div class="fctl"><div class="cbg0" id="cbg" role="group" aria-label="{"按评级高亮" if zh else "Highlight a rating"}">'
          + "".join(f'<button data-v="{i}" aria-pressed="false"><i></i>{a if zh else b}</button>' for i, (a, b) in enumerate(GROUPS))
          + f'</div></div></div><svg id="cbh" role="img" aria-label="{"转债价格与转股溢价率散点图" if zh else "Bonds by price and conversion premium"}"></svg></header>'
          f'<p class="tcap cbcap">{"每个点是一只转债，点一下看单券详情。左下角又便宜、又跟得上正股；右上角价格高、溢价也高。超出坐标的点画在边上。" if zh else "Each dot is a bond; click for its page (in Chinese). Bottom left is cheap and tracks the stock, top right is expensive on both counts. Points off the scale sit on the edge."}</p>')
    h += subnav("", zh, counts, p)
    kp = [("在市转债" if zh else "Listed", f'{len(bs)}', "只" if zh else ""),
          ("溢价率中位数" if zh else "Median premium", f'{statistics.median(prems):.1f}', "%"),
          ("低于面值" if zh else "Below par", f'{under}', "只" if zh else ""),
          ("已公告强赎" if zh else "Called", f'{sum(1 for b in bs if b["status"] and b["status"][0] == "called")}', "只" if zh else "")]
    h += '<div class="kp">' + "".join(f'<div><small>{a}</small><b>{b}</b><em>{c}</em></div>' for a, b, c in kp) + '</div>'
    cards = []
    for k, z, e, rz, re_, *_ in STRATS:
        cards.append(f'<a href="{p}/cb/{k}.html"><div class="n"><h3>{z if zh else e}</h3>'
                     f'<span class="c">{counts[k]}<small>{"只" if zh else ""}</small></span></div>'
                     f'<p>{esc(rz if zh else re_)}</p></a>')
    cards.append(f'<a href="#all" class="all"><h3>{"全部转债 ↓" if zh else "All bonds ↓"}</h3>'
                 f'<p>{"按任意一列排序、按名称或代码搜索" if zh else "Sort by any column, search by name or code"}</p></a>')
    h += (f'<section class="cbsec"><h2>{"七种筛选" if zh else "Seven screens"}</h2>'
          f'<p class="sub">{"数字是今天符合条件的转债只数。" if zh else "The number is how many bonds qualify today."}</p>'
          f'<div class="cbg">{"".join(cards)}</div></section>')
    allcols = ["name", "price", "chg", "schg", "value", "prem", "dl", "ytm", "years", "rating", "scale"]
    h += (f'<section class="cbsec" id="allsec"><h2>{"全部转债" if zh else "All bonds"}</h2>'
          f'<p class="sub">{"默认按双低值从低到高排列。" if zh else "Sorted by double-low, lowest first."}</p>'
          f'<div class="tool"><input id="cbq" type="search" placeholder="{"搜索名称、代码或正股" if zh else "Search name, code or stock"}">'
          f'<span><b id="cbn">{len(bs)}</b> {"只" if zh else "bonds"}</span></div>'
          + table(sorted(bs, key=lambda b: b["dl"] if b["dl"] is not None else 9e9), allcols, zh, "all")
          + '</section>')
    defs = ([("转股价值", "正股价 ÷ 转股价 × 100，即现在转股能换到的股票值多少钱。"),
             ("转股溢价率", "转债价格比转股价值贵多少。越低，转债越跟正股走。"),
             ("双低值", "转债价格 + 转股溢价率（百分点），越低越“便宜”。"),
             ("到期收益率", "按现价买入、持有到期，收到全部票息和到期赎回价的年化收益（税前）。负数说明到期拿回的比现价少。"),
             ("正股/转股价", "正股价占转股价的比例。≥130% 接近强赎，<85% 可能下修，<70% 可能触发回售。"),
             ("发行规模", "发行时的总额（亿元）。已转股的部分不扣除。")] if zh else
            [("Conversion value", "Stock price ÷ conversion price × 100: what the shares are worth if you convert now."),
             ("Premium", "How much more the bond costs than its conversion value. Lower tracks the stock more closely."),
             ("Double-low", "Bond price + premium in points; lower is cheaper."),
             ("YTM", "Annual return, pre-tax, if bought at today's price and held to maturity for all coupons and the redemption price. Negative means you get back less than you pay."),
             ("Stock/conv.", "Stock price as a share of the conversion price. 130%+ is call territory, under 85% invites a reset, under 70% can trigger the put."),
             ("Issue size", "Amount issued, in CNY bn. Bonds already converted are not deducted.")])
    h += (f'<section class="cbsec"><h2>{"指标说明" if zh else "Definitions"}</h2><div class="defs">'
          + "".join(f'<div><b>{a}</b>{esc(b)}</div>' for a, b in defs) + '</div></section>')
    when = d["fetched_cn"]
    h += f'<p class="tcap">{"最近一个交易日收盘，" + when + "（北京时间）抓取自东方财富数据中心，每个交易日更新。" if zh else "Last trading day close, fetched " + when + " Beijing time from the Eastmoney data centre; updated each trading day."}</p>'
    h += disclaimer(zh) + "</div>"
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "Dataset", "name": title,
                           "description": lede, "url": "https://zxcapitalgroup.com" + path,
                           "dateModified": d["fetched_utc"]})
    h = h.replace("</body>", f"<script>{CB_JS}{LONG_JS}</script></body>")
    g.page(path.strip("/") + "/index.html", zui.reskin(h, lang, path, "/cb/", js=("cb-hero.js",), data=dict(b=dots(bs))))
    return path


def gen_strategy(lang, d, bs, res, today, s):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    key, nz, ne, rz, ren, cols, tz, te = s
    name = nz if zh else ne
    path = f"{p}/cb/{key}.html"
    counts = {k: len(v) for k, v in res.items()}
    rows = res[key]
    lede = (f"今天符合条件的有 {len(rows)} 只。" if zh else f"{len(rows)} bonds qualify today. ") + \
           (tz[0] if zh else te[0])
    SEOT = {"tanbing": "低价可转债一览（摊大饼策略）", "shuangdi": "双低可转债排名（双低策略）",
            "zhuangu": "负溢价可转债一览（转股套利）", "qiangshu": "可转债强赎一览：已公告强赎与接近强赎",
            "xiaxiu": "可转债下修一览：满足下修条件的转债", "huishou": "可转债回售一览：接近回售触发价的转债",
            "wangge": "可转债网格交易标的"}
    title = (f"{SEOT[key]}，今日 {len(rows)} 只，每日更新 | 珍兴资本" if zh else
             f"Convertible bonds, {ne.lower()} screen | ZX Capital")
    h = gh.shell(lang, title, lede[:150], path, "/cb/")
    h = h.replace("</head>", f"<style>{CB_CSS}{LONG_CSS}</style></head>")
    h += '<div class="hx cb">'
    h += header(zh, p, [f'<a href="{p}/cb/">{"可转债" if zh else "Convertibles"}</a>', f"<span>{esc(name)}</span>"],
                FULL[key][0 if zh else 1], (f"今天符合条件的有 {len(rows)} 只。" if zh else f"{len(rows)} bonds qualify today."), d)
    h += subnav(key, zh, counts, p)
    rules = (rz if zh else ren).split(" · ")
    h += '<div class="rules">' + "".join(f"<span>{esc(r)}</span>" for r in rules) + "</div>"
    a, b = (tz if zh else te)
    h += (f'<div class="two"><div><h3>{"怎么用" if zh else "How it works"}</h3><p>{esc(a)}</p></div>'
          f'<div class="warn"><h3>{"要注意" if zh else "Watch out"}</h3><p>{esc(b)}</p></div></div>')
    h += table(rows, cols, zh, "s")
    h += disclaimer(zh) + "</div>"
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "Dataset", "name": name, "description": lede,
                           "url": "https://zxcapitalgroup.com" + path, "dateModified": d["fetched_utc"]})
    h = h.replace("</body>", f"<script>{CB_JS}{LONG_JS}</script></body>")
    g.page(path.lstrip("/"), zui.reskin(h, lang, path, "/cb/"))
    return path


def main():
    g.OUT = ROOT
    now = datetime.datetime.now(CN)
    today = now.date()
    if "--offline" in sys.argv:
        with open(DATA, encoding="utf-8") as f:
            d = json.load(f)
        today = datetime.date.fromisoformat(d["today"])
        bs = d["bonds"]
    else:
        bs = derive(fetch(), today)
        if len(bs) < 100:
            sys.exit(f"only {len(bs)} bonds came back; keeping the old pages")
        if "--closed" in sys.argv:        # on the evening of a session: the source must hold that day's prices by now
            from hk_market import quotes
            Q = quotes([("sh" if b["stock_code"][0] == "6" else "sz") + b["stock_code"] for b in bs[:120] if b["stock_code"][0] in "036"])
            ok = [abs(b["sp"] / float(q[3]) - 1) < .003 for b in bs[:120] if b["sp"] and (q := next((Q[p + b["stock_code"]] for p in ("sh", "sz") if p + b["stock_code"] in Q), None))]
            print(f"{sum(ok)} of {len(ok)} share prices match the close")
            if len(ok) < 60 or sum(ok) < .9 * len(ok):
                sys.exit("the source still has the session before; keeping the old pages")
        d = {"today": today.isoformat(), "fetched_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
             "fetched_cn": now.strftime("%Y-%m-%d %H:%M"), "source": "Eastmoney data centre", "bonds": bs}
        os.makedirs(os.path.dirname(DATA), exist_ok=True)
        with open(DATA, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    res = {k: fn(bs, today) for k, fn in SCREEN.items()}
    made = []
    for lang in ("zh", "en"):
        made.append(gen_index(lang, d, bs, res, today))
        for s in STRATS:
            made.append(gen_strategy(lang, d, bs, res, today, s))
    print(f"{len(bs)} bonds; screens: " + ", ".join(f"{k} {len(v)}" for k, v in res.items()))
    print(f"wrote {len(made)} pages and {os.path.relpath(DATA, ROOT)}")


if __name__ == "__main__":
    main()
