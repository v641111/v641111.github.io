"""Gold and bitcoin sections: the dashboard, signals.html and etf.html of /gold/ and /btc/ (+ /zh/).

The look and words live in gen_gold.py and gen_btc.py.

    python scripts/gen_assets.py            # ASSETS_CACHE=x.pkl to reuse a download
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts"), ROOT]
_argv, sys.argv = sys.argv, ["gen_assets"]
import generate_site as g  # noqa: E402
import assets_data as ad  # noqa: E402
import assets_calc as ac  # noqa: E402
import picks_ta as ta  # noqa: E402
import gen_btc  # noqa: E402
import gen_gold  # noqa: E402
sys.argv = _argv


def T(zh, a, b):
    return a if zh else b


def pct(v, d=1):
    return "—" if v is None else f'{"+" if v > 0 else ""}{v:.{d}f}%'


def rank(xs, v):
    """Share of past readings below v, in percent."""
    xs = [x for x in xs if x is not None and x == x]
    return sum(x < v for x in xs) / len(xs) * 100


def standing(zh, r, since):
    if r < .5:
        return T(zh, f"{since} 年以来最低", f"the lowest since {since}")
    if r > 99.5:
        return T(zh, f"{since} 年以来最高", f"the highest since {since}")
    return T(zh, f"比 {since} 年以来 {r:.0f}% 的时间高", f"higher than {r:.0f}% of the time since {since}")


def clamp_last(ws, asof):
    """Weekly points are labelled with the week's Friday; the running week gets the real date."""
    ws[0][-1] = min(ws[0][-1], asof)
    return ws


def hero(zh, name, code, nav, ranges, r0, aria, currencies=None):
    """First screen: the caller gets back a function of (breadcrumb, source line)."""
    seg_ = lambda i, opts, on: f'<div class="sg n" id="{i}">' + "".join(f'<button data-v="{v}"{" class=on" if v == on else ""}>{t}</button>' for v, t in opts) + "</div>"
    return lambda bc, note: (f'<header class="fst"><div class="bar0"><div class="bc">{bc}</div>{nav}</div><div class="ftop"><div><h1>{name}<span>{code}</span></h1>'
            f'<div class="fpr n" id="fpr"></div><p class="fah" id="fwh"></p></div><div class="fctl"><div class="lg n" id="flg"></div>'
            + (seg_("fcu", currencies, "usd") if currencies else "") + seg_("frg", ranges, r0)
            + f'</div></div><svg id="fpc" role="img" aria-label="{aria}"></svg><div class="frl" id="frl"></div></header><div class="meta">{note}</div>')


RN = lambda zh: {"1": T(zh, "近 1 年", "1 year"), "5": T(zh, "近 5 年", "5 years"), "10": T(zh, "近 10 年", "10 years"), "all": T(zh, "有数据以来", "All")}


def gold_page(lang, G, d):
    zh = lang == "zh"
    yr = G["series"]["usd_d"][1][-252:]
    lo, hi = min(yr), max(yr)
    tips = G["series"]["real"][2]
    first = (hero(zh, T(zh, "黄金", "Gold"), T(zh, "美元/盎司", "$/oz"), "", [("1", T(zh, "1 年", "1Y")), ("5", T(zh, "5 年", "5Y")), ("10", T(zh, "10 年", "10Y")), ("all", T(zh, "全部", "All"))], "1",
                  T(zh, "金价走势", "Gold price"), [("usd", T(zh, "美元/盎司", "$/oz")), ("cny", T(zh, "人民币/克", "¥/gram"))]),
             dict(price=G["price"], chg=round(G["chg"], 2), dp=1, k=G["fx"] / ac.OZ_G, src="gold", live="https://api.gold-api.com/price/XAU", rn=RN(zh), r0="1",
                  when=T(zh, f"{int(G['asof'][5:7])} 月 {int(G['asof'][8:])} 日期货价", f"Futures, {G['asof']}"),
                  main=dict(usd=dict(w=clamp_last(G["series"]["usd_w"], G["asof"]), d=G["series"]["usd_d"], sym="$"), cny=dict(w=clamp_last(G["series"]["cny_w"], G["asof"]), d=G["series"]["cny_d"], sym="¥", dp=1)),
                  rulers=[[T(zh, "过去一年的价格区间", "Range of the past year"), T(zh, f"离最高点 {pct((G['price'] / hi - 1) * 100)}，离最低点 {pct((G['price'] / lo - 1) * 100)}", f"{pct((G['price'] / hi - 1) * 100)} from the high, {pct((G['price'] / lo - 1) * 100)} from the low"),
                           (G["price"] - lo) / (hi - lo) * 100, None, [T(zh, "最低 ", "Low ") + f"{lo:,.0f}", "", T(zh, "最高 ", "High ") + f"{hi:,.0f}"]],
                          [T(zh, "金银比", "Gold/silver ratio"), T(zh, "现在 ", "") + f"{G['ratio']:.1f}" + T(zh, "，", " now, ") + standing(zh, G["ratio_pct"], "2000"),
                           G["ratio_pct"], 50, [f"{min(G['series']['ratio'][1]):.0f}", T(zh, "中位数 ", "Median ") + f"{G['ratio_med']:.0f}", f"{max(G['series']['ratio'][1]):.0f}"]],
                          [T(zh, "美国 10 年期实际利率", "US 10-year real yield"), T(zh, "现在 ", "") + f"{G['tips']:.2f}%" + T(zh, "，", " now, ") + standing(zh, rank(tips, G["tips"]), G["series"]["real"][0][0][:4]),
                           rank(tips, G["tips"]), 50, [f"{min(tips):.1f}%", T(zh, "中位数 ", "Median ") + f"{sorted(tips)[len(tips) // 2]:.1f}%", f"{max(tips):.1f}%"]]]))
    head = first[0]("", "").replace('<div class="bar0"><div class="bc"></div></div>', gen_btc.tabs("/gold/", zh)).replace('<div class="meta"></div>', "")
    return gen_gold.build(lang, G, d, (head, first[1]))


def gold_etf_page(lang, d, G):
    zh = lang == "zh"
    g_usd = ac.s_(d, "GC=F")
    bench = {"USD": g_usd, "HKD": (g_usd * ac.s_(d, "HKD=X").reindex(g_usd.index, method="ffill")).dropna()}
    since = ac.s_(d, "GDXJ").index[0]
    q = ac.norm_since(d, ["GC=F", "GDX", "GDXJ"], since)
    perf = dict(d=q["dates"], v=q["s"], s=["GC=F", "GDX", "GDXJ"], n={"GC=F": T(zh, "黄金", "Gold"), "GDX": "GDX", "GDXJ": "GDXJ"}, c={"GC=F": "#9a6b00", "GDX": "#5a3fb0", "GDXJ": "#0f7ea3"},
                cd={"GC=F": "#e9cb62", "GDX": "#a684e6", "GDXJ": "#7cd6f0"}, since=since.strftime("%Y-%m-%d"))
    return gen_gold.etf(lang, d, G, ac.etf_rows(d, ad.GOLD_ETFS, bench), perf)


def btc_page(lang, B, d):
    """The dashboard: this makes the first screen, gen_btc the rest."""
    zh = lang == "zh"
    title = T(zh, "比特币", "Bitcoin")
    c3 = B["cycles"][-1]
    s = B["series"]
    yr = s["d"][1][-365:]
    lo, hi = min(yr), max(yr)
    xs = [w / m for w, m in zip(s["w"][1], s["sma"]) if m]
    x = B["price"] / B["sma200w"]
    days = c3["now_days"]
    first = (hero(zh, title, "BTC", "", [("1", T(zh, "1 年", "1Y")), ("5", T(zh, "5 年", "5Y")), ("all", T(zh, "全部", "All"))], "all", T(zh, "比特币价格走势", "Bitcoin price")),
             dict(price=B["price"], chg=round(B["chg"], 2), dp=0, k=0, src="cb", live="https://api.exchange.coinbase.com/products/BTC-USD/stats", rn=RN(zh), r0="all",
                  when=T(zh, f"{int(B['asof'][5:7])} 月 {int(B['asof'][8:])} 日价格", f"Price on {B['asof']}"), ovn=T(zh, "200 周均线", "200-week average"),
                  main=dict(usd=dict(w=clamp_last(s["w"], B["asof"]), d=s["d"], sym="$", ov=s["sma"])),
                  rulers=[[T(zh, "过去一年的价格区间", "Range of the past year"), T(zh, f"离最高点 {pct((B['price'] / hi - 1) * 100)}，离最低点 {pct((B['price'] / lo - 1) * 100)}", f"{pct((B['price'] / hi - 1) * 100)} from the high, {pct((B['price'] / lo - 1) * 100)} from the low"),
                           (B["price"] - lo) / (hi - lo) * 100, None, [T(zh, "最低 ", "Low ") + f"{lo:,.0f}", "", T(zh, "最高 ", "High ") + f"{hi:,.0f}"]],
                          [T(zh, "现价和 200 周均线的比值", "Price against the 200-week average"), T(zh, "现在 ", "") + f"{x:.2f}" + T(zh, " 倍，", "× now, ") + standing(zh, rank(xs, x), next(d for d, m in zip(s["w"][0], s["sma"]) if m)[:4]),
                           rank(xs, x), 50, [f"{min(xs):.2f}×", T(zh, "中位数 ", "Median ") + f"{sorted(xs)[len(xs) // 2]:.2f}×", f"{max(xs):.1f}×"]],
                          [T(zh, "四年减半周期走到哪了", "Where the four-year cycle stands"), T(zh, f"减半后第 {days} 天，价格是减半当天的 {c3['now_x']:.2f} 倍", f"Day {days} after the halving, at {c3['now_x']:.2f}× the halving price"),
                           days / 1461 * 100, None, [T(zh, f"{c3['h'][:4]} 年 {int(c3['h'][5:7])} 月减半", f"Halving {c3['h'][:7]}"), "", T(zh, "下一次约在 4 年后", "Next, about 4 years on")]]]))
    head = first[0]("", "").replace('<div class="bar0"><div class="bc"></div></div>', gen_btc.tabs("/btc/", zh)).replace('<div class="meta"></div>', "")
    return gen_btc.build(lang, B, d, (head, first[1]))


def btc_etf_page(lang, d, B):
    zh = lang == "zh"
    b = ac.s_(d, "BTC-USD")
    bench = {"USD": b, "HKD": (b * ac.s_(d, "HKD=X").reindex(b.index, method="ffill")).dropna()}
    q = ac.norm_since(d, ["BTC-USD", "IBIT", "GBTC", "MSTR", "COIN"], ac.pd.Timestamp("2024-01-11"))
    perf = dict(d=q["dates"], v=q["s"], s=["BTC-USD", "GBTC", "MSTR", "COIN"], n={"BTC-USD": T(zh, "比特币", "Bitcoin"), "GBTC": "GBTC", "MSTR": "MSTR", "COIN": "COIN"})
    return gen_btc.etf(lang, d, B, ac.etf_rows(d, ad.BTC_ETFS, bench), perf)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items() if k != "series"}
    if isinstance(o, list):
        return [_clean(v) for v in o]
    if hasattr(o, "strftime"):
        return o.strftime("%Y-%m-%d")
    if isinstance(o, float):
        return None if o != o else round(o, 4)
    return o


def main():
    g.OUT = ROOT
    d = ad.load()
    whole = ad.whole_days(d)
    G, B = ac.gold(d), ac.btc(d)
    TG = TB = None
    try:
        mk = dict(dxy=d["px"]["DX-Y.NYB"], ry=d["tips"], y2=d["y2"])
        if "GC=F" in d.get("ohlc", {}):
            TG = ta.analyse(d["ohlc"]["GC=F"], d["ohlc"]["GC=F"]["Close"], mk, None, ta.ASSET_CFG["gold"])
        if "BTC-USD" in d.get("ohlc", {}):
            TB = ta.analyse(whole, whole["Close"], mk, None, ta.ASSET_CFG["btc"])
    except Exception as e:  # noqa: BLE001
        print("technical section skipped:", e)
    out = []
    for lang in ("en", "zh"):
        out += [gold_page(lang, G, d), gold_etf_page(lang, d, G), btc_page(lang, B, d), btc_etf_page(lang, d, B)]
        if TB:
            out.append(gen_btc.signals(lang, whole, TB))
        if TG:
            out.append(gen_btc.signals(lang, d["ohlc"]["GC=F"], TG, au=True))
    for k, X in (("gold", G), ("btc", B)):
        X2 = {kk: vv for kk, vv in X.items() if kk not in ("series",)}
        if "cycles" in X2:
            X2["cycles"] = [{a: b for a, b in c.items() if a != "pts"} for c in X2["cycles"]]
        with open(os.path.join(ROOT, k, "data.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(fetched_utc=d["fetched"], **_clean(X2)), fh, ensure_ascii=False, separators=(",", ":"))
    print("wrote", *out)


if __name__ == "__main__":
    main()
