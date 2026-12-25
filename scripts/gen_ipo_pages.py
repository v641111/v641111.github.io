"""One page per Hong Kong IPO: /hk/ipo/<code>.html and /zh/hk/ipo/<code>.html.

    python scripts/gen_ipo_pages.py          open and recent IPOs, plus any whose figures moved
    python scripts/gen_ipo_pages.py --all    every page (after a change of layout)

While a book is open: margin multiple through the offer, forecast odds, the
application sizes that matter, and how earlier IPOs with similar cover did.
After listing: price since the first day, official allotment odds, and the
forecast that was made. AAStocks and the prospectus stop showing an IPO once it
lists, so what was known is kept in data/hkipo_pages.json, one line per IPO.

Prices come from Yahoo: daily for the first 60 days, then weekly, so old pages
do not change every day. The odds come from the private model when it is checked
out; without it the last saved forecast stays.
"""
import concurrent.futures as cf
import datetime
import json
import math
import os
import re
import statistics
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts"), os.path.join(ROOT, "private")]
_argv, sys.argv = sys.argv, ["gen_ipo_pages"]
import gen_sections as gs  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
from t2s import t2s  # noqa: E402
try:
    import gen_ipo_odds as go  # noqa: E402
    import update_hkipo_odds as uo  # noqa: E402
except ImportError:
    go = uo = None
sys.argv = _argv
g, esc = zx_ui.g, zx_ui.esc
OUT = os.path.join(ROOT, "data", "hkipo_pages.json")
DOMAIN = "https://zxcapitalgroup.com"
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
try:                                             # grey-market prices, hk_grey.py
    GREY = json.load(open(os.path.join(ROOT, "data", "hk_grey.json"), encoding="utf-8"))
except FileNotFoundError:
    GREY = {}
TIER = ("#3fa9cc", "#c98a35", "#9a78e0")       # as on /hk/ipo-odds/
FEE = 1.0100865                                  # brokerage and levies on an application
FRESH, NEAR = 60, 10
HK = datetime.timezone(datetime.timedelta(hours=8))
NOW = datetime.datetime.now(HK)
TODAY = NOW.date().isoformat()


# ---------------------------------------------------------------- data
def load():
    try:
        with open(OUT, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save(A):
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(c)}: {json.dumps(A[c], ensure_ascii=False, separators=(',', ':'))}" for c in sorted(A)) + "\n}\n")


def iso(d):
    return (d or "").replace("/", "-") or None


def collect(A):
    """Everything known today about each IPO, laid over what was known before."""
    d = gs.merge_margin(json.load(open(gs.HKIPO, encoding="utf-8")))
    odds = json.load(open(os.path.join(ROOT, "data", "hkipo_odds.json"), encoding="utf-8")).get("open", {})
    for r in d["upcoming"]:
        a = A.setdefault(r["code"], {})
        lots, pct, lots0, pct0 = gs.public_tranche(r)
        a.update({k: v for k, v in dict(
            name=r["name"], ind=r.get("industry"), lo=r.get("price_lo"), hi=r.get("price_hi"), lot=int(r["lot"]) if r.get("lot") else None, fee=r.get("entry_fee"),
            close=iso(r.get("close_date")), grey=iso(r.get("grey_date")), list=iso(r.get("list_date")), scheme=r.get("scheme"), chapter=r.get("chapter"),
            mc=[round(r["mcap_lo"], 2), round(r["mcap_hi"], 2)] if r.get("mcap_lo") else None, offer=r.get("offer_shares"),
            pub=[lots, pct, lots0, pct0] if lots else None, pdf=r.get("prospectus"), m=r.get("margin"), hist=r.get("margin_hist")).items() if v is not None})
        o = odds.get(r["code"])
        if o:
            a["top"] = [o["top"][1], o["top"][2], o["sizes"][-1]]
    M = json.load(open(gs.HKMARGIN, encoding="utf-8")).get("rows", {})
    for c, x in M.items():                       # last readings of books that have closed
        if c in A and x.get("hist"):
            A[c].update(hist=x["hist"], m=x["rate"], pdf=x.get("prospectus") or A[c].get("pdf"))
    for r in d["listed"]:
        if r["code"] in A or r.get("oversub"):
            a = A.setdefault(r["code"], dict(name=r["name"], list=iso(r["list_date"]), lot=int(r["lot"]) if r.get("lot") else None))
            a.update({k: v for k, v in dict(list=iso(r["list_date"]), px=r.get("list_price"), sub=r.get("oversub"), d1a=r.get("day1")).items() if v is not None})
            if r.get("mcap_hi") and "mc" not in a:
                a["mc"] = [r["mcap_lo"], r["mcap_hi"]]
    if uo:
        full = uo.load()
        for o in go.open_cards(full, True)[1]:
            A[o["c"]].update(fc=[x[:3] for x in o["t"]], fs=o["s"])
        for r in full["rows"]:
            a = A.setdefault(r["code"], {})
            a.setdefault("hi", r["px"])          # the allotment model works with the top of the range
            a.update(name=r["name"], en=r.get("en") or a.get("en"), list=r["list"], lot=r["lot"], sub=r["sub"], pr=int(bool(r["pr"])),
                     got=[[r[t][0], round(r[t][2], 5), round(r[t][3], 5)] for t in uo.TIERS], pubn=round(r["pub"] / r["lot"]), apps=r.get("apps"))
            guess = (r.get("fc") or {}).get("avg") or r.get("bt")
            if guess:
                a["bt"] = [round(x, 5) for x in guess]
            if r["mh"]:
                a["m"] = r["mh"][-1][1]
        for c, a in A.items():
            if not a.get("en"):
                try:
                    a["en"] = uo.english(c)
                except Exception as e:  # noqa: BLE001
                    print(f"  no English name for {c}: {str(e)[:60]}")
    return d


def last_close():
    """Date of the newest Hong Kong daily bar that should exist by now (holidays not known)."""
    t = NOW - datetime.timedelta(hours=16, minutes=45)
    while t.weekday() > 4:
        t -= datetime.timedelta(days=1)
    return t.date().isoformat()


def days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


def bars(c, a, want):
    """Yahoo's daily bars of one stock since it listed, or None."""
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{c.lstrip('0').zfill(4)}.HK?range=2y&interval=1d&events=split"
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
            x = json.load(r)["chart"]["result"][0]
        day = lambda t: datetime.datetime.fromtimestamp(t, HK).date().isoformat()  # noqa: E731
        got = {day(t): float(f"{v:.5g}") for t, v in zip(x["timestamp"], x["indicators"]["quote"][0]["close"]) if v and a["list"] <= day(t) <= want}
    except Exception as e:  # noqa: BLE001
        print(f"  price {c}: {str(e)[:70]}")
        return None
    f = 1.0
    for sp in ((x.get("events") or {}).get("splits") or {}).values():
        f *= 1 if day(sp["date"]) <= a["list"] else sp["numerator"] / sp["denominator"]
    return got, f


def prices(A):
    """Daily closes since listing. Returns the codes whose series moved."""
    want, moved, todo = last_close(), set(), []
    for c, a in A.items():
        if not (a.get("px") and a.get("list") and a["list"] <= want):
            continue
        s = a.get("s")
        if s and (s["end"] >= want or (days(a["list"], want) > FRESH and days(s["end"], want) < 7) or s.get("tried", "") > (NOW - datetime.timedelta(hours=5)).isoformat()):
            continue
        todo.append(c)
    with cf.ThreadPoolExecutor(4) as ex:
        for c, r in zip(todo, ex.map(lambda c: bars(c, A[c], want), todo)):
            if not r or not r[0]:
                continue
            got, f = r
            D = sorted(got)
            new = dict(start=D[0], end=D[-1], k=[days(p, q) for p, q in zip(D, D[1:])], c=[got[k] for k in D], tried=NOW.isoformat(timespec="minutes"))
            if f != 1:
                new["f"] = f
            if (A[c].get("s") or {}).get("c") != new["c"]:
                moved.add(c)
            A[c]["s"] = new
    return moved


def results(A):
    """First-day and total return against the offer price, for the pages and the comparisons."""
    for c, a in A.items():
        a.pop("d1", None)
        a.pop("cum", None)
        s = a.get("s")
        if s:
            px = a["px"] / s.get("f", 1)
            a["cum"] = round((s["c"][-1] / px - 1) * 100, 1)
        if a.get("d1a") is not None:
            a["d1"] = round(a["d1a"], 1)
        elif s and s["start"] == a["list"]:
            a["d1"] = round((s["c"][0] / px - 1) * 100, 1)


# ---------------------------------------------------------------- words
def T_(zh):
    return lambda a, b: a if zh else b


def day(s, zh, y=False):
    Y, m, d = map(int, s.split("-"))
    return (f"{Y} 年 " if y else "") + f"{m} 月 {d} 日" if zh else f"{d} {MON[m - 1]}" + (f" {Y}" if y else "")


def times(v, zh):
    return (f"{v:,.0f}" if v >= 100 else f"{v:.1f}" if v >= 10 else f"{v:.2f}") + (" 倍" if zh else "x")


def pct(v):
    v = min(v, 1) * 100
    return "100%" if v >= 99.5 else f"{v:.0f}%" if v >= 10 else f"{v:.1f}%" if v >= 1 else f"{v:.2f}%"


def share(v, zh):
    n = f"{v:,.0f}" if v >= 10 else f"{v:.1f}"
    return pct(v) if v < 1 else n + (" 手" if zh else " lots")


def mv(v):
    return f"{v:+.1f}%".replace("-", "−")


def cls(v):
    return "up" if v > 0 else "dn" if v < 0 else ""


def hk(v, d=None):
    return f"{v:,.{d}f}" if d is not None else f"{v:,.3f}".rstrip("0").rstrip(".") if v % 1 else f"{v:,.0f}"


def names(c, a, zh):
    """(name on the page, the other spelling)"""
    s = re.sub("[－-]([ＢＰＷＳbpws])$", lambda m: "-" + chr(ord(m.group(1)) - 0xFEE0 if ord(m.group(1)) > 0xFF00 else ord(m.group(1))), t2s(a["name"]))
    return (s, a["name"] if t2s(a["name"]) != a["name"] else "") if zh else (a.get("en") or a["name"], a["name"])


def similar(A, c, sub):
    """Listed IPOs with the closest final cover, within a factor of two and a half."""
    if not sub:
        return []
    near = sorted((abs(math.log(b["sub"] / sub)), k) for k, b in A.items() if k != c and b.get("sub") and b.get("d1") is not None and b.get("got"))
    return [k for x, k in near[:NEAR] if x < math.log(2.5)]


# ---------------------------------------------------------------- page
def build(lang, c, A):
    zh = lang == "zh"
    T, a, p = T_(zh), A[c], "/zh" if zh else ""
    path = f"{p}/hk/ipo/{c}.html"
    nm, alt = names(c, a, zh)
    listed = bool(a.get("s") and a.get("px"))    # px is the final offer price
    got, sub = a.get("got"), a.get("sub")
    gy = GREY.get(c) or {}
    gc = (gy["c"][1] / gy["px"] - 1) * 100 if "c" in gy else None    # grey-market close against the offer
    lot, px = a.get("lot"), a.get("hi") or a.get("px")
    rng = hk(a["lo"]) if a.get("lo") and a["lo"] == a["hi"] else f'{hk(a["lo"])}{T(" 至 ", " to ")}{hk(a["hi"])}' if a.get("lo") else hk(px)
    ind = t2s(a["ind"]) if a.get("ind") and zh else ""
    kind = {"18C": T("18C 特专科技", "Chapter 18C"), "18A": T("18A 生物科技", "Chapter 18A")}.get(a.get("chapter")) or (T(f"机制{a['scheme']}", f"Mechanism {a['scheme']}") if a.get("scheme") else "")
    hist = a.get("hist") or []
    stamp = ""
    if hist:
        t = datetime.datetime.strptime(hist[-1][0], "%Y-%m-%dT%H:%MZ") + datetime.timedelta(hours=8)
        stamp = T(f"{t.month} 月 {t.day} 日 {t:%H:%M}", f"{t.day} {MON[t.month - 1]} {t:%H:%M} HKT")
    tiers = T(["一手", "甲尾", "乙头"], ["One lot", "Top of pool A", "First of pool B"])
    F = []

    def fact(k, v, s=""):
        if v:
            F.append(f"<div><dt>{k}</dt><dd class=n>{v}</dd>" + (f"<dd><small>{s}</small></dd>" if s else "") + "</div>")

    # ---- first screen
    bc = (f'<div class="bc"><a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/hk/">{T("港股", "Hong Kong")}</a><span>/</span>'
          f'<a href="{p}/hk/ipo/">{T("打新日历", "IPO calendar")}</a><span>/</span><span>{esc(nm)}</span></div>')
    if listed:
        s = a["s"]
        state = T(f"{day(a['list'], 1, True)}上市", f"Listed {day(a['list'], 0, True)}")
        big = (f'<div class="bg"><b class="n">{hk(s["c"][-1])}</b><span class="n {cls(a["cum"])}">{T("比发行价 ", "")}{mv(a["cum"])}{T("", " vs offer")}</span></div>'
               f'<p class="cp">{T(f"港元，{day(s["end"], 1)}收盘价", f"HK$, close of {day(s["end"], 0)}")}</p>')
        fact(T("发行价", "Offer price"), hk(a["px"]), T("港元", "HK$"))
        if a.get("d1") is not None:
            fact(T("首日收盘", "First-day close"), f'<i class="{cls(a["d1"])}">{mv(a["d1"])}</i>', T(f"暗盘收盘 {mv(gc)}", f"grey market {mv(gc)}") if gc is not None else T("和发行价比", "against the offer"))
        fact(T("最终认购", "Final cover"), times(sub, zh) if sub else "", T(f"孖展最后读数 {times(a['m'], 1)}", f"margin last read {times(a['m'], 0)}") if a.get("m") else "")
        if got:
            fact(T("一手中签率", "One-lot odds"), pct(got[0][2]), T(f"{a['apps']:,} 人申购", f"{a['apps']:,} applicants") if a.get("apps") else "")
        fact(T("一手", "One lot"), T(f"{lot:,} 股", f"{lot:,} shares"), T(f"{lot * a['px']:,.0f} 港元", f"HK${lot * a['px']:,.0f}"))
        fact(T("公配手数", "Public lots"), f'{a["pubn"]:,}' if a.get("pubn") else "")
    else:
        # past the close the script says so; nothing here depends on when the page was built
        state = T("配发结果已公布", "Results are out") if got else (f'<i data-close="{a["close"]}">{T(f"{day(a["close"], 1)}中午截止", f"Closes {day(a["close"], 0)}, noon")}</i>' if a.get("close") else "")
        big = (f'<div class="bg"><b class="n">{times(a["m"], zh)}</b><span>{T("孖展认购", "margin cover")}</span></div><p class="cp">{T(f"香港时间 {stamp} 读数", f"Read {stamp}")}</p>' if a.get("m") is not None else
               f'<div class="bg"><b class="n">{rng}</b><span>{T("港元招股价", "HK$ offer price")}</span></div><p class="cp">{T("还没有读到孖展数据", "No margin reading yet")}</p>')
        fact(T("招股价", "Offer price"), rng, T("港元", "HK$"))
        fact(T("入场费", "Entry fee"), f'{a["fee"]:,.0f}' if a.get("fee") else "", T(f"一手 {lot:,} 股", f"{lot:,} shares a lot") if lot else "")
        if a.get("pub"):
            n, q, n0, q0 = a["pub"]
            fact(T("公配手数", "Public lots"), f"{n:,}", T(f"回拨到 {q:g}%，原来 {n0:,}", f"clawed back to {q:g}%, from {n0:,}") if n != n0 else T(f"占发售 {q:g}%", f"{q:g}% of the offer"))
        if a.get("mc"):
            x, y = a["mc"]
            z = (lambda v: f"{v:,.1f}") if zh else (lambda v: f"{v / 10:,.1f}")
            fact(T("市值", "Market cap"), z(x) if round(x, 1) == round(y, 1) else f"{z(x)}{T(' 至 ', ' to ')}{z(y)}", T("亿港元", "HK$ billion"))
        fact(T("截止申购", "Applications close"), day(a["close"], zh) if a.get("close") else "", T("孖展一般上午 10 点前", "margin usually by 10:00"))
        fact(T("上市", "Lists"), day(a["list"], zh) if a.get("list") else "", T(f"暗盘收盘 {mv(gc)}", f"grey market {mv(gc)}") if gc is not None else T(f"{day(a['grey'], 1)}暗盘", f"grey market {day(a['grey'], 0)}") if a.get("grey") else "")
    sub1 = " · ".join(x for x in (esc(alt) if alt else "", ind, kind, state) if x)
    H = [f'<header class="fh">{bc}<div class="tp"><div><h1>{esc(nm)}<span class="n">{c}</span></h1><p class="sub">{sub1}</p>{big}</div><dl>{"".join(F)}</dl></div>{zx_ui.share_button(lang)}</header>']
    if listed:
        s = a["s"]
        if len(s["c"]) > 2 and s["start"] == a["list"]:   # Yahoo misses the first weeks of some
            H.append(f'<section class="ch"><div class="hd"><h2>{T("上市以来的股价", "Price since listing")}</h2><p class="nt">{T("虚线是发行价", "The dashed line is the offer price")}</p></div>'
                     f'<svg class="c" id="px" role="img" aria-label="{esc(T(f"{nm}上市以来每日收盘价", f"{nm} daily close since listing"))}"></svg></section>')
    if len(hist) > 2:
        note = T("纵轴每格翻 10 倍。", "Each gridline is ten times the last.") + (T("18C 新股按最终认购倍数回拨：10 倍起公配 10%，50 倍起 20%。", " Chapter 18C clawback follows the final cover: 10% public from 10x, 20% from 50x.") if a.get("chapter") == "18C" else "")
        H.append(f'<section class="ch"><div class="hd"><h2>{T("招股期的孖展倍数", "Margin cover through the offer")}</h2><p class="nt">{note}</p></div>'
                 f'<svg class="c" id="mg" role="img" aria-label="{esc(T(f"{nm}招股期孖展认购倍数走势", f"{nm} margin cover through the offer"))}"></svg></section>')

    # ---- odds
    show = [x[1] for x in got] if got else [x[0] for x in a["fc"]] if a.get("fc") else None
    if show:
        cells = ""
        for i, v in enumerate(show):
            if got:
                small = T(f"{got[i][0]:,} 手起，中签率 {pct(got[i][2])}", f"{got[i][0]:,} lots, {pct(got[i][2])} got shares") if i else T(f"{pct(got[0][2])} 的人中签", f"{pct(got[0][2])} got a lot")
                if a.get("bt"):
                    small += T(f"<br>招股时模型预测 {share(a['bt'][i], 1)}", f"<br>model said {share(a['bt'][i], 0)}")
            else:
                small = f'{share(a["fc"][i][1], zh)}{T(" 至 ", " to ")}{share(a["fc"][i][2], zh)}'
            cells += (f'<div><canvas class="dm" data-v="{v:.5f}" data-k="{TIER[i]}" aria-hidden="true"></canvas><span><i style="background:{TIER[i]}"></i>{tiers[i]}</span><b class="n">{share(v, zh)}</b><small class="n">{small}</small></div>')
        if got:
            h2 = T("实际中签情况", "How the shares were dealt")
            say = T("来自港交所的配发结果公告。100 个点代表 100 个申购人，亮着的分到了股份；平均一手以上写人均手数。", "From the allotment results filed with HKEX. The 100 dots stand for 100 applicants and the lit ones got shares; from one lot up the average is shown.")
            say += T("这只按申购量比例分配，一手没有得到照顾。", " Shares were dealt pro rata, with no favour to one-lot applicants.") if a.get("pr") else T("这只照顾了小额申购。", " Small applications were favoured.")
        else:
            h2 = T("预计能中多少", "Expected allotment")
            say = T(f"按现在的孖展推算，最终认购大约 {times(a['fs'], 1)}。100 个点代表 100 个申购人，亮着的能中签；小字是误差范围。", f"At this margin level the final cover comes out near {times(a['fs'], 0)}. The 100 dots stand for 100 applicants and the lit ones get shares; the small line is the error range.")
        H.append(f'<section class="od"><h2>{h2}</h2><p class="sub">{say}</p><div class="ts">{cells}</div>')
        if not got and a.get("top") and lot:
            A1, B1, mx = a["top"]
            rows = ""
            for lab, n, v in ((tiers[0], 1, show[0]), (T("甲尾", "Top of pool A"), A1, show[1]), (T("乙头", "First of pool B"), B1, show[2]), (T("顶头槌", "Largest allowed"), mx, None)):
                amt = n * lot * px
                rows += f'<tr><th>{lab}</th><td>{n:,}</td><td>{n * lot:,}</td><td>{amt * FEE:,.0f}</td><td>{amt * FEE / 10:,.0f}</td><td>{share(v, zh) if v else "—"}</td></tr>'
            H.append(f'<div class="tw"><table class="tt n"><thead><tr><th>{T("申购档位", "Application")}</th><th>{T("手数", "Lots")}</th><th>{T("股数", "Shares")}</th><th>{T("金额（港元）", "Amount, HK$")}</th><th>{T("10 倍孖展本金", "Own cash at 10x margin")}</th><th>{T("预计获配", "Expected")}</th></tr></thead><tbody>{rows}</tbody></table></div>'
                     f'<p class="nt">{T("金额按招股价上限计算，已含约 1% 的经纪佣金和征费，未含孖展利息。各档中签率预测的方法和误差见", "Amounts use the top of the price range and include about 1% in brokerage and levies, not margin interest. For method and errors see ")}<a href="{p}/hk/ipo-odds/">{T("新股中签率预测", "IPO allotment odds")}</a>{T("。", ".")}</p>')
        H.append("</section>")

    # ---- earlier IPOs with similar cover
    ref = sub or a.get("fs")
    L = similar(A, c, ref)
    if len(L) >= 5:
        d1 = [A[k]["d1"] for k in L]
        up = sum(v > 0 for v in d1)
        med = statistics.median(d1)
        rows = ""
        for k in sorted(L, key=lambda k: -A[k]["sub"]):
            b = A[k]
            rows += (f'<tr><th><a href="{p}/hk/ipo/{k}.html">{esc(names(k, b, zh)[0])}</a><small>{day(b["list"], zh)}</small></th><td>{times(b["sub"], zh)}</td><td>{pct(b["got"][0][2])}</td>'
                     f'<td class="{cls(b["d1"])}">{mv(b["d1"])}</td><td class="{cls(b.get("cum") or 0)}">{mv(b["cum"]) if b.get("cum") is not None else "—"}</td></tr>')
        H.append(f'<section class="light sm"><h2>{T(f"认购倍数相近的 {len(L)} 只，首日 {up} 只上涨", f"Of {len(L)} IPOs with similar cover, {up} rose on day one")}</h2>'
                 f'<p class="sub">{T(f"首日涨跌的中位数是 {mv(med)}。都是今年上市的新股，按最终认购倍数和这只最接近来挑。热度相近不代表表现会一样。", f"The median first day was {mv(med)}. These are the listings since January whose final cover came closest. Similar demand does not mean similar results.")}</p>'
                 f'<div class="tw"><table class="tt n"><thead><tr><th>{T("新股", "IPO")}</th><th>{T("最终认购", "Final cover")}</th><th>{T("一手中签率", "One-lot odds")}</th><th>{T("首日", "Day one")}</th><th>{T("至今", "Since")}</th></tr></thead><tbody>{rows}</tbody></table></div>'
                 f'<p class="nt">{T("涨跌按收盘价和发行价比较，不含费用和分红。", "Close against offer price, before costs and dividends.")}</p></section>')

    # ---- questions; the same facts in sentences, for search
    qa, code = [], f"{c}.HK"
    if listed:
        qa.append((T(f"{nm}的发行价是多少？现在涨了还是跌了？", f"What was the {nm} IPO price, and where is it now?"),
                   T(f"发行价 {hk(a['px'])} 港元。{day(s['end'], 1, True)}收盘 {hk(s['c'][-1])} 港元，比发行价{'涨' if a['cum'] >= 0 else '跌'} {abs(a['cum']):.1f}%。" + (f"上市首日{'涨' if a['d1'] >= 0 else '跌'} {abs(a['d1']):.1f}%。" if a.get("d1") is not None else ""),
                     f"It was offered at HK${hk(a['px'])}. On {day(s['end'], 0, True)} it closed at HK${hk(s['c'][-1])}, {abs(a['cum']):.1f}% {'above' if a['cum'] >= 0 else 'below'} the offer." + (f" The first day ended {mv(a['d1'])}." if a.get("d1") is not None else ""))))
        if got:
            qa.append((T(f"{nm}一手中签率是多少？", f"What were the odds of one lot of {nm}?"),
                       T(f"一手中签率 {pct(got[0][2])}。最终认购 {times(sub, 1)}，" + (f"共 {a['apps']:,} 人申购，" if a.get("apps") else "") + f"甲尾人均 {share(got[1][1], 1) if got[1][1] >= 1 else '中签率 ' + pct(got[1][1])}，乙头人均 {share(got[2][1], 1) if got[2][1] >= 1 else '中签率 ' + pct(got[2][1])}。",
                         f"{pct(got[0][2])} of one-lot applicants received shares. The public offer was covered {times(sub, 0)}" + (f" by {a['apps']:,} applicants" if a.get("apps") else "") + ".")))
        desc = T(f"{nm}（{code}）{day(a['list'], 1, True)}在港上市，发行价 {hk(a['px'])} 港元" + (f"，首日{mv(a['d1'])}" if a.get("d1") is not None else "") + f"，至今 {mv(a['cum'])}。" + (f"最终认购 {times(sub, 1)}" if sub else "") + (f"，一手中签率 {pct(got[0][2])}" if got else "") + "，附上市以来股价走势和认购热度相近新股的表现。",
                 f"{nm} ({code}) listed in Hong Kong on {day(a['list'], 0, True)} at HK${hk(a['px'])}" + (f"; first day {mv(a['d1'])}" if a.get("d1") is not None else "") + f", {mv(a['cum'])} to date." + (f" Cover {times(sub, 0)}" if sub else "") + (f", one-lot odds {pct(got[0][2])}." if got else "."))
        title = T(f"{nm}（{c}）首日表现、中签率与上市后股价 | 珍兴资本", f"{nm} ({c}) IPO: first day, allotment odds, price since | ZX Capital")
    else:
        if a.get("close"):
            qa.append((T(f"{nm}什么时候截止申购？什么时候上市？", f"When does the {nm} IPO close and list?"),
                       T(f"{day(a['close'], 1, True)}中午截止申购" + (f"，{day(a['grey'], 1)}暗盘" if a.get("grey") else "") + (f"，预计 {day(a['list'], 1)}在港交所上市" if a.get("list") else "") + "。多数券商的孖展在截止日上午 10 点前结束。",
                         f"Applications close at noon on {day(a['close'], 0, True)}" + (f" and trading is due to start on {day(a['list'], 0)}" if a.get("list") else "") + ". Most brokers stop margin orders by 10:00 that morning.")))
        if a.get("fee"):
            qa.append((T(f"{nm}的入场费是多少？", f"How much is one lot of {nm}?"), T(f"一手 {lot:,} 股，按招股价上限 {hk(a['hi'])} 港元计算，连同费用是 {a['fee']:,.2f} 港元。", f"One lot is {lot:,} shares: HK${a['fee']:,.2f} with fees at the top price of HK${hk(a['hi'])}.")))
        if a.get("m") is not None:
            qa.append((T(f"{nm}孖展认购多少倍？中签率大概多少？", f"How far is {nm} covered, and what are the odds?"),
                       T(f"截至香港时间 {stamp}，孖展认购 {times(a['m'], 1)}。" + (f"预计一手中签率约 {share(show[0], 1)}，甲尾{'约 ' if show[1] < 1 else '人均约 '}{share(show[1], 1)}，乙头{'约 ' if show[2] < 1 else '人均约 '}{share(show[2], 1)}。孖展会一直变到截止，预测也会跟着变。" if show else ""),
                         f"Margin cover was {times(a['m'], 0)} as of {stamp}." + (f" One lot has roughly a {share(show[0], 0)} chance; the figure moves with margin until the close." if show and show[0] < 1 else ""))))
        desc = T(f"{nm}（{code}）港股招股资料：招股价 {rng} 港元" + (f"，入场费 {a['fee']:,.0f} 港元" if a.get("fee") else "") + (f"，{day(a['close'], 1)}截止" if a.get("close") else "") + (f"，{day(a['list'], 1)}上市" if a.get("list") else "") + (f"。孖展认购 {times(a['m'], 1)}" if a.get("m") is not None else "") + (f"，预计一手中签率 {share(show[0], 1)}" if show else "") + "，每 30 分钟更新。",
                 f"{nm} ({code}) Hong Kong IPO: offer price HK${rng}" + (f", entry fee HK${a['fee']:,.0f}" if a.get("fee") else "") + (f", closes {day(a['close'], 0)}" if a.get("close") else "") + (f", lists {day(a['list'], 0)}" if a.get("list") else "") + (f". Margin cover {times(a['m'], 0)}" if a.get("m") is not None else "") + ", updated every 30 minutes.")
        title = T(f"{nm}（{c}）招股：孖展倍数、中签率预测、入场费与上市日 | 珍兴资本", f"{nm} ({c}) Hong Kong IPO: margin cover, odds, key dates | ZX Capital")
    if gc is not None:
        d, br = gy.get("d"), ("富途", "Futu") if len(gy["c"]) > 3 else ("利弗莫尔证券", "Livermore Securities")
        qa.append((T(f"{nm}暗盘涨了多少？", f"How did {nm} trade in the grey market?"),
                   T(f"{day(gy['date'], 1, True)}暗盘收盘报 {hk(gy['c'][1])} 港元，比招股价{'涨' if gc >= 0 else '跌'} {abs(gc):.1f}%，一手账面{'赚' if gc >= 0 else '亏'} {abs(gy['c'][1] - gy['px']) * gy['lot']:,.0f} 港元（{br[0]}报价，未计费用）。" + (f"首日开盘 {hk(d[0])} 港元，收盘 {hk(d[3])} 港元。" if d and d[0] else ""),
                     f"It closed at HK${hk(gy['c'][1])} in the grey market on {day(gy['date'], 0, True)}, {abs(gc):.1f}% {'above' if gc >= 0 else 'below'} the offer ({br[1]} quote)." + (f" The first day opened at HK${hk(d[0])} and closed at HK${hk(d[3])}." if d and d[0] else ""))))
    H.append(f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details{'' if i else ' open'}><summary>{esc(x)}</summary><p>{esc(y)}</p></details>" for i, (x, y) in enumerate(qa)) + "</div></section>")
    pdf = f'<a class="go" href="{esc(a["pdf"])}" target="_blank" rel="noopener">{T("招股章程（PDF）", "Prospectus (PDF)")}</a>' if a.get("pdf") else ""
    H.append(f'<section class="cl"><div class="lk">{pdf}' + (f'<a class="go" href="{p}/hk/ipo-grey/#{c}">{T("暗盘走势", "Grey-market path")}</a>' if "c" in gy else "") + f'<a class="go" href="{p}/hk/ipo/">{T("打新日历", "IPO calendar")}</a><a class="go" href="{p}/hk/ipo-odds/">{T("新股中签率预测", "Allotment odds")}</a><a class="go" href="{p}/calculator/hk-ipo/">{T("打新资金分配", "Plan your IPO money")}</a></div>'
             f'<p class="nt">{T("招股资料来自阿思达克和招股章程，孖展来自华盛证券和智通财经，配发结果来自港交所，上市后股价来自雅虎财经。仅供参考，不构成投资建议。", "Offer details from AAStocks and the prospectus, margin from Vbkr and Zhitong Finance, allotment results from HKEX, prices from Yahoo Finance. For reference only, not investment advice.")}</p></section>')

    D = dict(n=nm, c=c, st=1 if listed else 0)
    if listed:
        D["s"] = dict(s=s["start"], k=s["k"], c=s["c"], o=round(a["px"] / s.get("f", 1), 4))
    if len(hist) > 2:
        D["h"] = hist
        D["cc"] = int(a.get("chapter") == "18C")
    if show:                                     # the picture to save or share
        D["sh"] = dict(right=mv(a["cum"]) if listed else times(a["m"], zh), rsub=T("比发行价", "vs offer price") if listed else T("孖展认购", "margin cover"),
                       t=[[v, share(v, zh), (T(f"中签率 {pct(got[i][2])}", f"{pct(got[i][2])} got shares") if got else f'{share(a["fc"][i][1], zh)}{T(" 至 ", " to ")}{share(a["fc"][i][2], zh)}'), TIER[i]] for i, v in enumerate(show)],
                       foot=(T(f"发行价 {hk(a['px'])} 港元" + (f"，首日 {mv(a['d1'])}" if a.get("d1") is not None else "") + (f"，最终认购 {times(sub, 1)}" if sub else ""), f"Offer HK${hk(a['px'])}" + (f", first day {mv(a['d1'])}" if a.get("d1") is not None else "")) if listed else
                             T(f"招股价 {rng} 港元，一手 {lot * px:,.0f} 港元，预计最终认购 {times(a['fs'], 1)}", f"Offer HK${rng}, one lot HK${lot * px:,.0f}") if a.get("fs") else ""),
                       stamp=T(f"股价截至 {day(s['end'], 1)}", f"Price of {day(s['end'], 0)}") if listed else T(f"孖展读数 {stamp}", f"Margin read {stamp}"))
        D["got"] = int(bool(got))
    ld = seo.ld({"@type": "WebPage", "name": title, "description": desc, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("港股", "Hong Kong"), f"{p}/hk/"), (T("打新日历", "IPO calendar"), f"{p}/hk/ipo/"), (nm, path)], qa, TODAY)
    zx_ui.page(lang, title, desc, path, "".join(H), "ipo", D, current="/hk/ipo/", ld=ld, share=True)


def sitemap(codes):
    pth = os.path.join(ROOT, "sitemap.xml")
    s = open(pth, encoding="utf-8").read()
    add = "".join(f"  <url><loc>{DOMAIN}{x}/hk/ipo/{c}.html</loc><changefreq>daily</changefreq><priority>0.6</priority></url>\n" for c in sorted(codes) for x in ("", "/zh") if f"{DOMAIN}{x}/hk/ipo/{c}.html<" not in s)
    if add:
        with open(pth, "w", encoding="utf-8", newline="\n") as f:
            f.write(s.replace("</urlset>", add + "</urlset>"))


def main():
    g.OUT = ROOT
    A = load()
    old = json.dumps(A, sort_keys=True)
    collect(A)
    moved = prices(A)
    results(A)
    if json.dumps(A, sort_keys=True) != old:
        save(A)
    ready = [c for c, a in A.items() if a.get("name") and a.get("lot") and (a.get("close") or a.get("s"))]
    made = 0
    for c in ready:
        a = A[c]
        if "--all" in sys.argv or c in moved or not a.get("list") or days(a["list"], TODAY) <= 7 or not os.path.exists(os.path.join(ROOT, "zh", "hk", "ipo", c + ".html")):
            for lang in ("en", "zh"):
                build(lang, c, A)
            made += 1
    sitemap(ready)
    print(f"IPO pages: {made} of {len(ready)} rebuilt, {len(moved)} price series moved")


if __name__ == "__main__":
    main()
