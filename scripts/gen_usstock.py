"""US stock technical screens with real backtests: /us-stock/ and /zh/us-stock/.

The old pages showed fixed win rates (76%, 79% ...) that no script ever
computed. This one downloads three years of daily bars for about a hundred
large caps from Yahoo Finance, runs each pattern in usstock_bt.py over every
stock and day, and writes what actually happened afterwards: win rate, average
and median return over 5, 10 and 20 trading days, for signals in the last
three months and the last year, next to the same numbers for buying on any day.

    python scripts/gen_usstock.py                 # download, write pages + us-stock/data.json
    USSTOCK_CACHE=bars.pkl python scripts/gen_usstock.py   # reuse / save a local download
"""
import datetime
import json
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_usstock"]
import gen_home as gh  # noqa: E402
import usstock_bt as bt  # noqa: E402
import zx_data as zd  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc

DATA = os.path.join(ROOT, "us-stock", "data.json")
H = bt.HORIZONS
WINS = ("3m", "1y")
WIN_DAYS = {"3m": 91, "1y": 365}

UNIVERSE = """AAPL MSFT NVDA AMZN GOOGL META BRK-B AVGO TSLA LLY JPM V UNH XOM MA JNJ PG HD COST ABBV
MRK WMT NFLX BAC CVX KO AMD PEP CRM ORCL ADBE TMO LIN ACN MCD CSCO ABT WFC DHR DIS INTU QCOM TXN IBM
VZ AMGN CAT PFE GE NOW CMCSA PM UNP NEE SPGI LOW RTX ISRG HON INTC GS T BKNG AXP BLK PLTR UBER MS
SCHW DE ELV LMT SBUX MDT BA ADP GILD C MO BMY CVS MDLZ SO DUK USB TGT MMM COP CL PYPL F GM EMR AIG
MET COF NKE TMUS AMT SPG COIN XYZ ANET MU PANW""".split()

# ---------------------------------------------------------------- patterns
# key: names, rule chips, how it works, what to watch, example-chart spec
L_SMA20, L_SMA50, L_SMA200 = ("20 日均线", "20-day SMA"), ("50 日均线", "50-day SMA"), ("200 日均线", "200-day SMA")
BB = [("bbu", "o3", ("布林上轨", "Upper band")), ("bbm", "o4", ("中轨", "Middle")), ("bbl", "o3", ("布林下轨", "Lower band"))]
CANDLE_SPEC = dict(before=40, over=[("sma20", "o1", L_SMA20)])
CANDLE_WARN = ("K 线形态各家定义不一，本站用的是上面这组量化条件；“短期下跌中”统一指前一日收盘低于 20 日均线。"
               "形态只看一两天的价格，单独使用时和随便哪天买的差别通常不大。",
               "Candle patterns are defined differently everywhere; these are the exact rules used here, and "
               "\"after a decline\" always means yesterday's close was under the 20-day average. A pattern reads one "
               "to three days of prices, and on its own it rarely differs much from buying on any day.")
SIG = {
    "rsi": dict(
        zh="RSI(2) 超卖回归", en="RSI(2) pullback",
        rz=["两日 RSI < 10", "收盘价在 200 日均线上方", "次日开盘买入"],
        re=["2-day RSI below 10", "Close above the 200-day SMA", "Buy next open"],
        hz="长期上升趋势里的短线急跌。两日 RSI 跌破 10，说明最近两天几乎全是下跌；均值回归的思路是，"
           "上升趋势中的这种急跌常被很快买回来。",
        he="A sharp two-day drop inside a long-term uptrend. A 2-day RSI under 10 means almost all of the last "
           "two days was selling; the mean-reversion idea is that such drops in an uptrend tend to be bought back quickly.",
        wz="趋势只用 200 日线判断。趋势真正转向时，这个信号会在下跌途中一次次出现。",
        we="The trend filter is just the 200-day average. When the trend really turns, the signal keeps firing on the way down.",
        spec=dict(before=60, over=[("sma200", "o2", L_SMA200)], sub=("line", "rsi2", (0, 100), [10], ("RSI(2)", "RSI(2)")))),
    "golden": dict(
        zh="金叉", en="Golden cross",
        rz=["50 日均线上穿 200 日均线", "只算上穿的当天"],
        re=["50-day SMA crosses above the 200-day", "Counted on the day of the cross"],
        hz="中期均线追上长期均线，常被当作趋势由弱转强的确认。",
        he="The medium-term average catching the long-term one, read as confirmation that a weak trend has turned.",
        wz="均线滞后，金叉出现时股价往往已从低点涨了一段。每只股票一年最多一两次，样本少，胜率波动大。",
        we="Averages lag: by the cross the stock has usually come well off its low. Each stock crosses once or twice "
           "a year at most, so samples are small and the win rate swings.",
        spec=dict(before=120, over=[("sma50", "o1", L_SMA50), ("sma200", "o2", L_SMA200)])),
    "macd": dict(
        zh="MACD 翻红 + RSI < 50", en="MACD turn, RSI < 50",
        rz=["MACD 柱由负转正（12, 26, 9）", "RSI(14) < 50"],
        re=["MACD histogram turns positive (12, 26, 9)", "RSI(14) below 50"],
        hz="动能刚刚转正、价格还没进入强势区，也就是“刚开始转强”的位置。",
        he="Momentum has just turned up while price is not yet strong: the very start of a turn.",
        wz="横盘时 MACD 柱会反复翻正翻负，带出很多假信号。",
        we="In a sideways market the histogram flips back and forth and throws off many false starts.",
        spec=dict(before=60, over=[], sub=("bars", "macdh", None, [0], ("MACD 柱", "MACD histogram")))),
    "bb_squeeze": dict(
        zh="布林收口突破", en="Bollinger squeeze breakout",
        rz=["前一日布林带宽 < 8%", "收盘站上布林上轨", "布林带 20 日、2 倍标准差"],
        re=["Prior-day band width under 8%", "Close above the upper band", "Bands: 20 days, 2 standard deviations"],
        hz="波动收得很窄之后向上放大，常被视为新一段行情的起点。",
        he="Volatility contracts to a tight range and then expands upward, often read as the start of a new move.",
        wz="8% 的带宽门槛对低波动的大盘股容易满足，对高波动股很少触发；突破后又回到带内的情况很多。",
        we="An 8% width is easy for quiet large caps and rare for volatile names. Plenty of breakouts fall back inside the bands.",
        spec=dict(before=60, over=BB, sub=("line", "bbw", None, [8], ("布林带宽 %", "Band width %")))),
    "bb_bounce": dict(
        zh="布林下轨回收", en="Bollinger lower-band bounce",
        rz=["前一日收盘在下轨或下轨以下", "当日收回下轨之上"],
        re=["Prior close at or below the lower band", "Today's close back above it"],
        hz="跌出两倍标准差以外，又重新收回带内，属于超跌反弹。",
        he="Price falls outside two standard deviations and closes back inside: an oversold bounce.",
        wz="下跌趋势里股价可以贴着下轨走很久，“收回”可能只维持一天。",
        we="In a downtrend price can ride the lower band for weeks, and the bounce may last a day.",
        spec=dict(before=60, over=BB)),
    "volume": dict(
        zh="放量突破", en="Volume breakout",
        rz=["收盘高于前 20 日最高价", "成交量 ≥ 前 20 日均量的 1.5 倍"],
        re=["Close above the prior 20-day high", "Volume at least 1.5× the prior 20-day average"],
        hz="有成交量配合的新高，被认为是真金白银推出来的突破。",
        he="A new high on heavy volume, read as a breakout backed by real buying.",
        wz="财报日的跳空也满足条件，这类突破之后怎么走主要取决于财报本身。",
        we="Earnings-day gaps qualify too, and what follows those depends mostly on the results themselves.",
        spec=dict(before=60, over=[("hi20", "o2", ("前 20 日最高价", "Prior 20-day high"))],
                  sub=("vol", "v", None, [], ("成交量（虚线为 1.5 倍均量）", "Volume (dashed: 1.5× average)")))),
    "stoch": dict(
        zh="随机指标超卖拐头", en="Stochastic oversold turn",
        rz=["%K(14) < 20", "前一日 %K 也 < 20", "%K 比前一日上升"],
        re=["%K(14) below 20", "Prior-day %K also below 20", "%K higher than the day before"],
        hz="收盘价落在近 14 日区间的底部五分之一，并开始拐头向上。",
        he="The close sits in the bottom fifth of its 14-day range and has started to turn up.",
        wz="不看趋势，下跌趋势里会反复出现。",
        we="No trend filter, so it fires again and again in a downtrend.",
        spec=dict(before=60, over=[], sub=("line", "k", (0, 100), [20], ("%K(14)", "%K(14)")))),
    "k_hammer": dict(
        zh="锤子线", en="Hammer",
        rz=["下影线 ≥ 实体的 2 倍", "上影线 ≤ 全日振幅的 25%", "出现在短期下跌中"],
        re=["Lower shadow at least twice the body", "Upper shadow at most 25% of the range", "After a short decline"],
        hz="盘中被大幅打低、收盘又拉回来，说明低位有买盘接。",
        he="Sold down hard during the day and pulled back by the close: buyers stepped in lower down.",
        wz=CANDLE_WARN[0], we=CANDLE_WARN[1], spec=CANDLE_SPEC),
    "k_engulf": dict(
        zh="看涨吞没", en="Bullish engulfing",
        rz=["前一日阴线", "当日阳线实体完全包住前一日实体", "出现在短期下跌中"],
        re=["Prior day closes down", "Today's up body covers yesterday's body", "After a short decline"],
        hz="前一天还在跌，第二天的涨幅把前一天整根阴线吃掉。",
        he="One down day, then an up day whose body swallows it whole.",
        wz=CANDLE_WARN[0], we=CANDLE_WARN[1], spec=CANDLE_SPEC),
    "k_piercing": dict(
        zh="刺透形态", en="Piercing line",
        rz=["前一日长阴线", "低开后收在前一日实体中点之上", "但没收复前一日开盘价"],
        re=["Long down day", "Opens lower, closes above its midpoint", "But below its open"],
        hz="低开之后收复了前一天跌幅的一半以上，比吞没弱一档。",
        he="Gaps down, then recovers more than half of the prior day's drop: a weaker cousin of the engulfing.",
        wz=CANDLE_WARN[0], we=CANDLE_WARN[1], spec=CANDLE_SPEC),
    "k_morning": dict(
        zh="早晨之星", en="Morning star",
        rz=["第一日长阴线（下跌中）", "第二日小实体，≤ 第一日实体的 30%", "第三日阳线，收过第一日实体中点"],
        re=["Day 1: long down day in a decline", "Day 2: small body, ≤30% of day 1", "Day 3: up day closing past day 1's midpoint"],
        hz="大跌、停顿、反攻三天连起来，是最常被引用的底部形态之一。",
        he="A big drop, a pause, then a push back: one of the most quoted bottoming patterns.",
        wz=CANDLE_WARN[0], we=CANDLE_WARN[1], spec=CANDLE_SPEC),
    "k_harami": dict(
        zh="看涨孕线", en="Bullish harami",
        rz=["前一日长阴线", "当日阳线实体落在前一日实体之内", "实体 ≤ 前一日的 60%"],
        re=["Long down day", "Today's up body sits inside it", "Body at most 60% of yesterday's"],
        hz="大阴线之后一根小阳线，下跌的力度明显减弱。",
        he="A small up day inside a big down day: the selling is losing force.",
        wz=CANDLE_WARN[0], we=CANDLE_WARN[1], spec=CANDLE_SPEC),
    "k_soldiers": dict(
        zh="红三兵", en="Three white soldiers",
        rz=["连续三根阳线，收盘逐日走高", "每天开在前一日实体之内", "上影线短", "起点在 20 日均线下方"],
        re=["Three up days, each closing higher", "Each opens inside the prior body", "Short upper shadows",
            "Starting under the 20-day SMA"],
        hz="连续三天稳步上攻，常被看作由跌转涨的确认。",
        he="Three steady up days in a row, read as confirmation of a turn.",
        wz=CANDLE_WARN[0] + "这个形态条件严，一年里只有几十次。",
        we=CANDLE_WARN[1] + " The rules are strict, so it only fires a few dozen times a year.",
        spec=CANDLE_SPEC),
}
KEYS = list(SIG)
CANDLES = [k for k in KEYS if k.startswith("k_")]

PAGES = [  # file, zh, en, keys, zh title, en title
    ("index.html", "概览", "Overview", KEYS, "美股技术面筛选与回测", "US technical screens, backtested"),
    ("rsi.html", "RSI(2) 回归", "RSI(2)", ["rsi"], "RSI(2) 超卖回归", "RSI(2) pullback in an uptrend"),
    ("golden-cross.html", "金叉", "Golden cross", ["golden"], "金叉：50 日均线上穿 200 日均线", "Golden cross"),
    ("macd-rsi.html", "MACD + RSI", "MACD + RSI", ["macd"], "MACD 翻红 + RSI 低于 50", "MACD turn with RSI below 50"),
    ("bollinger.html", "布林带", "Bollinger", ["bb_squeeze", "bb_bounce"], "布林带：收口突破与下轨回收", "Bollinger bands: squeeze and bounce"),
    ("volume.html", "放量突破", "Volume", ["volume"], "放量突破 20 日新高", "Volume breakout to a 20-day high"),
    ("oversold.html", "随机指标", "Stochastic", ["stoch"], "随机指标超卖拐头", "Stochastic oversold turn"),
    ("kline.html", "K 线形态", "Candles", CANDLES, "六种看涨 K 线形态", "Six bullish candle patterns"),
]
PAGE_OF = {k: f for f, _, _, ks, *_ in PAGES[1:] for k in ks}


# ---------------------------------------------------------------- data
def download():
    cache = os.environ.get("USSTOCK_CACHE")
    if cache and os.path.exists(cache):
        return pd.read_pickle(cache)
    import yfinance as yf
    df = yf.download(UNIVERSE, period="3y", interval="1d", auto_adjust=True, group_by="ticker",
                     progress=False, threads=True)
    if cache:
        df.to_pickle(cache)
    return df


def drop_partial(df):
    """Running during the US session would treat today's half-day as a close."""
    now = datetime.datetime.now(datetime.timezone.utc)
    if df.index[-1].date() == now.date() and now.weekday() < 5 and now.hour < 21:
        return df.iloc[:-1]
    return df


def analyse(df):
    last = df.index[-1]
    start = {w: last - pd.Timedelta(days=WIN_DAYS[w]) for w in WINS}
    rets = {k: {w: {h: [] for h in H} for w in WINS} for k in ["base"] + KEYS}
    paths = {k: [] for k in ["base"] + KEYS}
    events = {k: [] for k in KEYS}
    frames, used = {}, []
    for t in UNIVERSE:
        if t not in df.columns.get_level_values(0):
            continue
        d = df[t].dropna(subset=["Open", "High", "Low", "Close"])
        d = d[d["Close"] > 0]
        if len(d) < 450 or d.index[-1] != last:
            continue
        used.append(t)
        x = bt.indicators(d)
        S = bt.signals(x)
        frames[t] = x
        idx, n, c = x.index, len(x), x["c"].to_numpy()
        masks = [("base", pd.Series(True, index=idx))] + [(k, bt.debounce(S[k])) for k in KEYS]
        for k, m in masks:
            for tr in bt.trades(x, m):
                dt = idx[tr["i"]]
                for w in WINS:
                    if dt > start[w]:
                        for h in H:
                            if tr["rets"][h] is not None:
                                rets[k][w][h].append(tr["rets"][h])
                if dt > start["1y"] and len(tr["path"]) == bt.PATH_LEN:
                    paths[k].append(tr["path"])
                if k != "base":
                    events[k].append(dict(t=t, i=tr["i"], date=dt, entry=tr["entry"], close=float(c[tr["i"]]),
                                          rets=tr["rets"], now=float(c[-1] / tr["entry"] - 1), left=n - 1 - tr["i"]))
            if k != "base" and m.iloc[-1]:  # fired on the last bar: no entry yet
                events[k].append(dict(t=t, i=n - 1, date=idx[-1], entry=None, close=float(c[-1]), rets={},
                                      now=None, left=0))
    stats = {k: {w: {h: bt.summarise(rets[k][w][h]) for h in H} for w in WINS} for k in rets}
    pstats = {}
    for k, ps in paths.items():
        if not ps:
            continue
        a = np.array(ps) * 100
        pstats[k] = dict(n=len(a), mean=a.mean(0).round(3).tolist(), lo=np.percentile(a, 25, 0).round(3).tolist(),
                         hi=np.percentile(a, 75, 0).round(3).tolist())
    r10 = {k: rets[k]["1y"][10] for k in rets}
    return dict(last=last, used=used, stats=stats, paths=pstats, events=events, frames=frames, r10=r10,
                dates=list(df.index))


# ---------------------------------------------------------------- formatting
def pct(v, d=1, sign=True):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "–"
    return f"{v:+.{d}f}%" if sign else f"{v:.{d}f}%"


def cls(v):
    return "" if v is None else "up" if v > 0 else "dn" if v < 0 else ""


def edge_cls(e):
    return "" if e is None else "up" if e >= 3 else "dn" if e <= -3 else "mut"


def lin(a0, a1, b0, b1):
    return lambda v: (b0 + b1) / 2 if a1 == a0 else b0 + (v - a0) / (a1 - a0) * (b1 - b0)


def ticks(lo, hi, n=5):
    raw = (hi - lo) / n or 1
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    v, out = math.ceil(lo / step) * step, []
    while v <= hi + 1e-9:
        out.append(round(v, 10))
        v += step
    return out, step


def fmt_tick(v, step):
    return f"{v:.0f}" if step >= 1 and float(step).is_integer() else f"{v:.1f}" if step >= .1 else f"{v:.2f}"


def poly(pts):
    """Polyline(s) through finite points, broken at gaps."""
    segs, cur = [], []
    for x, y in pts:
        if y is None or not math.isfinite(y):
            if len(cur) > 1:
                segs.append(cur)
            cur = []
        else:
            cur.append(f"{x:.1f},{y:.1f}")
    if len(cur) > 1:
        segs.append(cur)
    return segs


def ticker_link(t, p):
    f = os.path.join(ROOT, "stock", f"{t}.html")
    return f'<a href="{p}/stock/{t}.html" class="tkr">{t}</a>' if os.path.exists(f) else f'<span class="tkr">{t}</span>'


# ---------------------------------------------------------------- charts
def edge_chart(A, zh, h):
    """How far each pattern's last-year win rate sits from buying on any day; dot = last three months."""
    B, S = A["stats"]["base"], A["stats"]
    edge = lambda k, w: S[k][w][h]["win"] - B[w][h]["win"] if S[k][w][h]["n"] else None  # noqa: E731
    keys = sorted(KEYS, key=lambda k: -(edge(k, "1y") if edge(k, "1y") is not None else -99))
    xs = [e for k in keys for w in ("1y", "3m") for e in [edge(k, w)] if e is not None]
    lo, hi = max(-30, min(xs + [-6])) * 1.05, min(30, max(xs + [6])) * 1.05
    X = lambda v: (max(lo, min(hi, v)) - lo) / (hi - lo) * 100  # noqa: E731
    z = X(0)
    o = (f'<div class="ed" style="--z:{z:.1f}%"><div class="h"><span></span><span class="t"><em>{"随便哪天买" if zh else "Any day"} {B["1y"][h]["win"]:.1f}%</em></span>'
         f'<b>{"胜率" if zh else "Win rate"}<small>{"样本" if zh else "trades"}</small></b></div>')
    for k in keys:
        s1, e, e3 = S[k]["1y"][h], edge(k, "1y"), edge(k, "3m")
        href = f'{"/zh" if zh else ""}/us-stock/{PAGE_OF[k]}' + (f"#{k}" if PAGE_OF[k] in ("bollinger.html", "kline.html") else "")
        c = ("" if e is None else "hi" if e >= 3 else "lo" if e <= -3 else "") + (" few" if s1["n"] < 30 else "")
        tip = "" if e is None else (f"近一年 {s1['win']:.1f}%，比随便买 {e:+.1f}" if zh else f"Last year {s1['win']:.1f}%, {e:+.1f} vs any day")
        tip += "" if e3 is None else (f"；近三个月 {S[k]['3m'][h]['win']:.1f}%（{S[k]['3m'][h]['n']} 笔）" if zh else f"; three months {S[k]['3m'][h]['win']:.1f}% ({S[k]['3m'][h]['n']} trades)")
        bar = "" if e is None else f'<u style="--l:{min(z, X(e)):.1f}%;--w:{max(abs(X(e) - z), .25):.1f}%"></u>'
        dot = "" if e3 is None else f'<s style="--d:{X(e3):.1f}%"></s>'
        o += (f'<a href="{href}" class="{c.strip()}" title="{esc(tip)}"><span>{esc(SIG[k]["zh" if zh else "en"])}</span><span class="t">{bar}{dot}</span>'
              f'<b>{"–" if e is None else f"{s1["win"]:.1f}%"}<small>{s1["n"]}</small></b></a>')
    return o + "</div>"


def path_chart(k, A, zh):
    P, B = A["paths"].get(k), A["paths"]["base"]
    if not P:
        return ""
    W, Hh, L, R, T, Bm = 540, 300, 46, 92, 16, 36
    mean, lo, hi, base = [0] + P["mean"], [0] + P["lo"], [0] + P["hi"], [0] + B["mean"]
    y0, y1 = min(lo + base), max(hi + base)
    pad = (y1 - y0) * .08 or 1
    y0, y1 = y0 - pad, y1 + pad
    X, Y = lin(0, 20, L, W - R), lin(y0, y1, Hh - Bm, T)
    tk, st = ticks(y0, y1, 5)
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="sv" role="img" aria-label="{"信号后平均走势" if zh else "Average path after the signal"}">']
    for v in tk:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="{"ax" if abs(v) < 1e-9 else "gl"}"/>'
                 f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" class="tx" text-anchor="end">{fmt_tick(v, st)}%</text>')
    for dd in (0, 5, 10, 15, 20):
        o.append(f'<text x="{X(dd):.1f}" y="{Hh - Bm + 16}" class="tx" text-anchor="middle">{dd}</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{Hh - 4}" class="al" text-anchor="middle">{"买入后第几个交易日" if zh else "Trading days after entry"}</text>')
    band = [f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(hi)] + [f"{X(i):.1f},{Y(v):.1f}" for i, v in reversed(list(enumerate(lo)))]
    o.append(f'<polygon points="{" ".join(band)}" class="band"/>')
    o.append(f'<polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(base))}" class="lbase"/>')
    o.append(f'<polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(mean))}" class="lsig"/>')
    ya, yb = Y(mean[-1]), Y(base[-1])
    if abs(ya - yb) < 15:
        ya, yb = (ya - 8, yb + 8) if mean[-1] >= base[-1] else (ya + 8, yb - 8)
    o.append(f'<text x="{W - R + 6}" y="{ya + 4:.1f}" class="vs">{pct(mean[-1])}</text>')
    o.append(f'<text x="{W - R + 6}" y="{yb + 4:.1f}" class="vb">{pct(base[-1])}</text>')
    o.append("</svg>")
    leg = (f'<div class="lg"><span><i class="ks"></i>{"信号后平均" if zh else "Signal average"}</span>'
           f'<span><i class="kb"></i>{"中间一半的交易" if zh else "Middle half of trades"}</span>'
           f'<span><i class="kd"></i>{"随便哪天买" if zh else "Any day"}</span></div>')
    return leg + "".join(o)


def hist_chart(k, A, zh):
    sig, base = A["r10"][k], A["r10"]["base"]
    if not sig:
        return ""
    edges = np.arange(-20, 21, 2)

    def share(r):
        a = np.clip(np.array(r) * 100, -19.999, 19.999)
        cnt, _ = np.histogram(a, bins=edges)
        return cnt / len(a) * 100

    s, b = share(sig), share(base)
    W, Hh, L, R, T, Bm = 540, 300, 40, 16, 16, 36
    ymax = max(s.max(), b.max()) * 1.12
    X, Y = lin(-20, 20, L, W - R), lin(0, ymax, Hh - Bm, T)
    tk, st = ticks(0, ymax, 4)
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="sv" role="img" aria-label="{"10 日收益分布" if zh else "10-day return distribution"}">']
    for v in tk:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="{"ax" if v == 0 else "gl"}"/>'
                 + (f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" class="tx" text-anchor="end">{fmt_tick(v, st)}%</text>' if v else ""))
    for j, v in enumerate(s):
        a = edges[j]
        o.append(f'<rect x="{X(a) + 1:.1f}" y="{Y(v):.1f}" width="{X(a + 2) - X(a) - 2:.1f}" height="{Y(0) - Y(v):.1f}" '
                 f'class="hg {"up" if a >= 0 else "dn"}"><title>{a:+d}% ~ {a + 2:+d}%: {v:.1f}%</title></rect>')
    step = []
    for j, v in enumerate(b):
        step += [f"{X(edges[j]):.1f},{Y(v):.1f}", f"{X(edges[j + 1]):.1f},{Y(v):.1f}"]
    o.append(f'<polyline points="{" ".join(step)}" class="lbase"/>')
    o.append(f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="{T}" y2="{Hh - Bm}" class="ax"/>')
    for v in (-20, -10, 0, 10, 20):
        lab = ("≤" if v == -20 else "≥" if v == 20 else "") + f"{v:+d}%" if v else "0"
        o.append(f'<text x="{X(v):.1f}" y="{Hh - Bm + 16}" class="tx" text-anchor="middle">{lab}</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{Hh - 4}" class="al" text-anchor="middle">{"持有 10 个交易日的收益" if zh else "Return after 10 trading days"}</text>')
    o.append("</svg>")
    leg = (f'<div class="lg"><span><i class="kh"></i>{"信号后（占比）" if zh else "After the signal (share)"}</span>'
           f'<span><i class="kd"></i>{"随便哪天买" if zh else "Any day"}</span></div>')
    return leg + "".join(o)


def pick_example(A, k):
    ev = [e for e in A["events"][k] if e["left"] >= 20]
    if not ev:
        ev = [e for e in A["events"][k] if e["entry"]]
    if not ev:
        return None
    order = {t: j for j, t in enumerate(UNIVERSE)}
    return max(ev, key=lambda e: (e["date"], -order[e["t"]]))


def example_chart(A, k, zh):
    e = pick_example(A, k)
    if not e:
        return ""
    spec = SIG[k]["spec"]
    x = A["frames"][e["t"]]
    n, i = len(x), e["i"]
    a, b = max(0, i - spec.get("before", 60)), min(n - 1, i + 20)
    seg = x.iloc[a:b + 1]
    m = len(seg)
    sub = spec.get("sub")
    W, L, R, T, H1, GAP, H2, Bm = 1080, 58, 14, 14, 280, 22, (100 if sub else 0), 26
    Hh = T + H1 + (GAP + H2 if sub else 0) + Bm
    X = lambda j: L + (j + .5) / m * (W - L - R)
    cw = max(1.6, (W - L - R) / m * .62)
    cols = ["l", "h"] + [c for c, *_ in spec.get("over", [])]
    lo, hi = float(np.nanmin(seg[cols].to_numpy())), float(np.nanmax(seg[cols].to_numpy()))
    pad = (hi - lo) * .06
    lo, hi = lo - pad, hi + pad
    Y = lin(lo, hi, T + H1, T)
    j0 = i - a
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="sv ex" role="img" aria-label="{e["t"]} {e["date"]:%Y-%m-%d}">']
    o.append(f'<rect x="{X(j0) + (W - L - R) / m / 2:.1f}" y="{T}" width="{W - R - X(j0) - (W - L - R) / m / 2:.1f}" '
             f'height="{H1 + (GAP + H2 if sub else 0)}" class="fw"/>')
    tk, st = ticks(lo, hi, 5)
    for v in tk:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/>'
                 f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" class="tx" text-anchor="end">{fmt_tick(v, st)}</text>')
    for j, (dt, r) in enumerate(seg.iterrows()):
        up = r["c"] >= r["o"]
        cx = X(j)
        o.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{Y(r["h"]):.1f}" y2="{Y(r["l"]):.1f}" class="{"cu" if up else "cd"}"/>')
        y_top, y_bot = Y(max(r["o"], r["c"])), Y(min(r["o"], r["c"]))
        o.append(f'<rect x="{cx - cw / 2:.1f}" y="{y_top:.1f}" width="{cw:.1f}" height="{max(y_bot - y_top, .8):.1f}" '
                 f'class="{"cu" if up else "cd"}{" hl" if j == j0 else ""}"/>')
    for c, kls, _ in spec.get("over", []):
        for s in poly([(X(j), Y(v) if v == v else None) for j, v in enumerate(seg[c].to_numpy())]):
            o.append(f'<polyline points="{" ".join(s)}" class="ov {kls}"/>')
    # signal day and entry
    o.append(f'<line x1="{X(j0):.1f}" x2="{X(j0):.1f}" y1="{T}" y2="{T + H1 + (GAP + H2 if sub else 0)}" class="sgl"/>')
    lab_x = X(j0) - 6 if j0 > m * .7 else X(j0) + 6
    anchor = "end" if j0 > m * .7 else "start"
    o.append(f'<text x="{lab_x:.1f}" y="{T + 14}" class="sgt" text-anchor="{anchor}">{"信号" if zh else "Signal"} {e["date"]:%Y-%m-%d}</text>')
    if e["entry"] and j0 + 1 < m:
        ye = Y(e["entry"])
        o.append(f'<path d="M{X(j0 + 1) - 7:.1f},{ye + 12:.1f} L{X(j0 + 1):.1f},{ye + 3:.1f} L{X(j0 + 1) + 7:.1f},{ye + 12:.1f}Z" class="ent"/>')
    # sub pane
    if sub:
        kind, col, rng, refs, _ = sub
        top = T + H1 + GAP
        vals = seg[col].to_numpy(dtype=float)
        if kind == "vol":
            thr = (seg["vavg20"] * 1.5).to_numpy(dtype=float)
            vmax = float(np.nanmax(np.concatenate([vals, thr]))) * 1.05
            Ys = lin(0, vmax, top + H2, top)
            for j, v in enumerate(vals):
                r = seg.iloc[j]
                o.append(f'<rect x="{X(j) - cw / 2:.1f}" y="{Ys(v):.1f}" width="{cw:.1f}" height="{top + H2 - Ys(v):.1f}" '
                         f'class="{"cu" if r["c"] >= r["o"] else "cd"} vb{" hl" if j == j0 else ""}"/>')
            for s in poly([(X(j), Ys(v) if v == v else None) for j, v in enumerate(thr)]):
                o.append(f'<polyline points="{" ".join(s)}" class="ref"/>')
        else:
            if rng:
                s0, s1 = rng
            else:
                fin = vals[np.isfinite(vals)]
                s0, s1 = min(fin.min(), *refs), max(fin.max(), *refs)
                p2 = (s1 - s0) * .1 or 1
                s0, s1 = s0 - p2, s1 + p2
            Ys = lin(s0, s1, top + H2, top)
            o.append(f'<line x1="{L}" x2="{W - R}" y1="{top + H2}" y2="{top + H2}" class="gl"/>')
            for rv in refs:
                o.append(f'<line x1="{L}" x2="{W - R}" y1="{Ys(rv):.1f}" y2="{Ys(rv):.1f}" class="ref"/>'
                         f'<text x="{L - 6}" y="{Ys(rv) + 4:.1f}" class="tx" text-anchor="end">{rv:g}</text>')
            if kind == "bars":
                for j, v in enumerate(vals):
                    if v == v:
                        o.append(f'<rect x="{X(j) - cw / 2:.1f}" y="{min(Ys(v), Ys(0)):.1f}" width="{cw:.1f}" '
                                 f'height="{abs(Ys(v) - Ys(0)):.1f}" class="{"cu" if v >= 0 else "cd"} vb{" hl" if j == j0 else ""}"/>')
            else:
                for s in poly([(X(j), Ys(v) if v == v else None) for j, v in enumerate(vals)]):
                    o.append(f'<polyline points="{" ".join(s)}" class="ov o1"/>')
                if vals[j0] == vals[j0]:
                    o.append(f'<circle cx="{X(j0):.1f}" cy="{Ys(vals[j0]):.1f}" r="4" class="pt"/>')
    # dates
    every = max(1, m // 7)
    for j in range(0, m, every):
        o.append(f'<text x="{X(j):.1f}" y="{Hh - 8}" class="tx" text-anchor="middle">{seg.index[j]:%m-%d}</text>')
    o.append("</svg>")
    leg = ['<div class="lg">']
    for _, kls, lab in spec.get("over", []):
        leg.append(f'<span><i class="kl {kls}"></i>{lab[0 if zh else 1]}</span>')
    if sub:
        leg.append(f'<span class="mut">{"下方：" if zh else "Below: "}{sub[4][0 if zh else 1]}</span>')
    leg.append(f'<span><i class="ke"></i>{"次日开盘买入" if zh else "Entry, next open"}</span></div>')
    # caption
    res = [(h, e["rets"].get(h)) for h in H if e["rets"].get(h) is not None]
    tl = ticker_link(e["t"], "/zh" if zh else "")
    if zh:
        cap = f'{tl}，{e["date"].year} 年 {e["date"].month} 月 {e["date"].day} 日触发。'
        if e["entry"]:
            cap += f'次日开盘 {e["entry"]:.2f} 美元买入，' + "，".join(f'{h} 日后 <b class="{cls(r)}">{pct(r * 100)}</b>' for h, r in res) + "。"
        cap += "这是全部股票里最近一次走完 20 个交易日的信号，不是挑出来的好例子。" if e["left"] >= 20 else "这是最近一次信号，持有期还没走完。"
    else:
        cap = f'{tl}, {e["date"]:%b} {e["date"].day}, {e["date"].year}. '
        if e["entry"]:
            cap += f'Bought at the next open, ${e["entry"]:.2f}: ' + ", ".join(f'<b class="{cls(r)}">{pct(r * 100)}</b> after {h} days' for h, r in res) + ". "
        cap += ("This is the most recent signal across all stocks with 20 days behind it, not a hand-picked one."
                if e["left"] >= 20 else "This is the most recent signal; its holding period has not finished.")
    return "".join(leg) + "".join(o) + f'<p class="uscap">{cap}</p>'


# ---------------------------------------------------------------- tables
def stats_table(k, A, zh):
    head = (["区间", "持有", "样本", "胜率", "随便哪天买", "差值", "平均收益", "中位数"] if zh else
            ["Window", "Hold", "Trades", "Win rate", "Any day", "Difference", "Average", "Median"])
    rows = []
    for w in ("1y", "3m"):
        for h in H:
            s, b = A["stats"][k][w][h], A["stats"]["base"][w][h]
            wl = ("近一年" if w == "1y" else "近三个月") if zh else ("Last year" if w == "1y" else "Last 3 months")
            if not s["n"]:
                rows.append(f'<tr><td class="nm">{wl}</td><td>{h}{"日" if zh else "d"}</td><td>0</td>'
                            + '<td class="mut">–</td>' * 5 + '</tr>')
                continue
            e = s["win"] - b["win"]
            small = ' <span class="sm">' + ("样本少" if zh else "few") + '</span>' if s["n"] < 30 else ""
            rows.append(f'<tr><td class="nm">{wl}</td><td>{h}{"日" if zh else "d"}</td><td>{s["n"]}{small}</td>'
                        f'<td><b>{s["win"]:.1f}%</b></td><td class="mut">{b["win"]:.1f}%</td>'
                        f'<td class="{edge_cls(e)}">{e:+.1f}</td><td class="{cls(s["avg"])}">{pct(s["avg"], 2)}</td>'
                        f'<td class="{cls(s["med"])}">{pct(s["med"], 2)}</td></tr>')
    return ('<div class="ut"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in head) + '</tr></thead><tbody>'
            + "".join(rows) + '</tbody></table></div>')


def matrix_table(A, zh):
    head = (["形态", "近一年样本", "5 日胜率", "10 日胜率", "20 日胜率", "10 日平均", "比随便买", "近三个月 10 日", "±误差"] if zh else
            ["Pattern", "Trades (1y)", "5d win", "10d win", "20d win", "10d avg", "vs any day", "3 months 10d", "± margin"])
    b = A["stats"]["base"]

    def row(k, name, href):
        s, s3 = A["stats"][k]["1y"], A["stats"][k]["3m"][10]
        n = s[10]["n"]
        e = s[10]["win"] - b["1y"][10]["win"] if n else None
        mg = 1.96 * math.sqrt(.25 / n) * 100 if n else None
        nm = f'<a href="{href}" class="bn">{esc(name)}</a>' if href else f'<b>{esc(name)}</b>'
        cells = [f'<td class="nm" data-v="{esc(name)}">{nm}</td>', f'<td data-v="{n}">{n}</td>']
        for h in H:
            v = s[h].get("win")
            ee = v - b["1y"][h]["win"] if v is not None and k != "base" else None
            cells.append(f'<td data-v="{v if v is not None else ""}" class="{edge_cls(ee)}">{"–" if v is None else f"{v:.1f}%"}</td>')
        av = s[10].get("avg")
        cells.append(f'<td data-v="{av if av is not None else ""}" class="{cls(av)}">{pct(av, 2)}</td>')
        cells.append(f'<td data-v="{e if e is not None else ""}" class="{edge_cls(e) if k != "base" else "mut"}">'
                     f'{"–" if e is None or k == "base" else f"{e:+.1f}"}</td>')
        v3 = s3.get("win")
        cells.append(f'<td data-v="{v3 if v3 is not None else ""}">{"–" if v3 is None else f"{v3:.1f}%"}'
                     f'<span class="cd2"> n={s3["n"]}</span></td>')
        cells.append(f'<td data-v="{mg or ""}" class="mut">{"–" if mg is None else f"±{mg:.1f}"}</td>')
        return f'<tr{" class=base" if k == "base" else ""}>' + "".join(cells) + "</tr>"

    p = "/zh" if zh else ""
    body = [row("base", "随便哪天买" if zh else "Any day (baseline)", None)]
    for k in KEYS:
        anchor = f"#{k}" if PAGE_OF[k] in ("bollinger.html", "kline.html") else ""
        body.append(row(k, SIG[k]["zh" if zh else "en"], f"{p}/us-stock/{PAGE_OF[k]}{anchor}"))
    return ('<div class="ut"><table class="srt"><thead><tr>' + "".join(f"<th>{c}</th>" for c in head)
            + '</tr></thead><tbody>' + "".join(body) + '</tbody></table></div>')


def recent_events(A, keys, days=5):
    cut = A["dates"][-days]
    out = [(k, e) for k in keys for e in A["events"][k] if e["date"] >= cut]
    order = {t: j for j, t in enumerate(UNIVERSE)}
    return sorted(out, key=lambda ke: (-ke[1]["date"].value, order[ke[1]["t"]]))


def recent_table(A, keys, zh, show_pattern):
    ev = recent_events(A, keys)
    p = "/zh" if zh else ""
    if not ev:
        return f'<p class="usempty">{"最近 5 个交易日没有股票触发这个信号。" if zh else "No stock triggered this in the last five trading days."}</p>'
    head = ["股票" if zh else "Stock", "信号日" if zh else "Signal date"]
    if show_pattern:
        head += ["形态" if zh else "Pattern", "近一年 10 日胜率" if zh else "1y 10d win"]
    head += ["信号日收盘" if zh else "Close", "次日开盘买入" if zh else "Entry (next open)", "至今" if zh else "Since entry"]
    rows = []
    for k, e in ev:
        r = [f'<td class="nm" data-v="{e["t"]}">{ticker_link(e["t"], p)}</td>',
             f'<td data-v="{e["date"]:%Y%m%d}">{e["date"]:%m-%d}</td>']
        if show_pattern:
            s = A["stats"][k]["1y"][10]
            ee = s["win"] - A["stats"]["base"]["1y"][10]["win"] if s["n"] else None
            anchor = f"#{k}" if PAGE_OF[k] in ("bollinger.html", "kline.html") else ""
            r += [f'<td data-v="{esc(SIG[k]["zh" if zh else "en"])}" class="pn"><a href="{p}/us-stock/{PAGE_OF[k]}{anchor}">'
                  f'{esc(SIG[k]["zh" if zh else "en"])}</a></td>',
                  f'<td data-v="{s.get("win", "")}" class="{edge_cls(ee)}">{"–" if not s["n"] else f"{s["win"]:.1f}%"}</td>']
        r += [f'<td data-v="{e["close"]:.2f}">{e["close"]:.2f}</td>',
              f'<td data-v="{e["entry"] or ""}">{"–" if not e["entry"] else f"{e["entry"]:.2f}"}</td>',
              (f'<td data-v="{e["now"] * 100:.2f}" class="{cls(e["now"])}">{pct(e["now"] * 100)}</td>' if e["entry"] else
               f'<td data-v="" class="mut">{"下一交易日开盘" if zh else "next open"}</td>')]
        rows.append("<tr>" + "".join(r) + "</tr>")
    return ('<div class="ut lim"><table class="srt"><thead><tr>' + "".join(f"<th>{c}</th>" for c in head)
            + '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')


# ---------------------------------------------------------------- pages
US_CSS = """
.us .hub-h{padding:40px 0 18px}
.us .meta{font-size:12.5px;color:#64748b;margin-top:10px;line-height:1.7}
.us .meta b{color:#94a3b8;font-weight:500}
.usnav{display:flex;gap:6px;flex-wrap:wrap;margin:4px 0 26px;padding-bottom:18px;border-bottom:1px solid #161d2a}
.usnav a{font-size:13px;color:#94a3b8;padding:7px 14px;border-radius:999px;border:1px solid #1c2433;background:#0b0f16;transition:all .15s}
.usnav a:hover{color:#e2e8f0;border-color:#2a3446}
.usnav a.on{color:#06080d;background:#e2e8f0;border-color:#e2e8f0;font-weight:600}
.usnav a span{font-family:'Space Mono',monospace;font-size:11px;opacity:.65;margin-left:6px}
.ukp{display:grid;grid-template-columns:repeat(4,1fr);background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;margin-bottom:22px}
.ukp div{padding:16px 18px;box-shadow:inset -1px -1px 0 #161d2a}
.ukp small{display:block;font-size:12px;color:#64748b;margin-bottom:6px}
.ukp b{font-family:'Space Mono',monospace;font-size:22px;color:#f1f5f9;font-weight:700;letter-spacing:-.02em}
.ukp em{font-style:normal;font-size:12px;color:#64748b;margin-left:5px}
.ukp b.up,.ukp b.dn{color:inherit}
.usec{margin:34px 0}
.usec>h2{font-size:20px;color:#f1f5f9;letter-spacing:-.02em;margin-bottom:6px}
.usec>h2 small{font-size:13px;color:#64748b;font-weight:400;margin-left:8px}
.usec>p.sub{font-size:13.5px;color:#64748b;margin-bottom:16px;line-height:1.75}
.usec h3.ush{font-size:14px;color:#94a3b8;font-weight:600;margin:22px 0 10px}
.verdict{font-size:15px;color:#e2e8f0;line-height:1.85;background:#0b0f16;border:1px solid #161d2a;border-left:3px solid #60a5fa;border-radius:10px;padding:14px 18px;margin:0 0 16px}
.uch{border:1px solid #161d2a;border-radius:14px;background:#0b0f16;padding:16px 16px 10px}
.ugrid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.ugrid h4{font-size:13px;color:#94a3b8;font-weight:600;margin:0 0 8px}
.sv{width:100%;height:auto;display:block}
.sv .gl{stroke:#161d2a;stroke-width:1}.sv .ax{stroke:#334155;stroke-width:1.2}
.sv .tx{fill:#64748b;font-size:11px;font-family:'Space Mono',monospace}
.sv .al{fill:#94a3b8;font-size:12px}
.sv .lb{fill:#cbd5e1;font-size:13px}.sv a:hover .lb{fill:#fff;text-decoration:underline}
.sv .tv{fill:#e2e8f0;font-size:12.5px;font-family:'Space Mono',monospace;font-weight:700}
.sv .tn{fill:#64748b;font-weight:400;font-size:11px}
.sv .wb1{fill:#60a5fa}.sv .wb2{fill:#475569}.sv .wb3{fill:#334155}.sv .sm{opacity:.45}
.sv .d3{fill:#06080d;stroke:#f0a050;stroke-width:2}
.sv .bl1{stroke:#e2e8f0;stroke-width:1.5;stroke-dasharray:5 4}.sv .bl3{stroke:#f0a050;stroke-width:1.2;stroke-dasharray:2 4}
.sv .bt{fill:#e2e8f0;font-size:12px}
.sv .band{fill:rgba(96,165,250,.14)}
.sv .lsig{fill:none;stroke:#60a5fa;stroke-width:2.4}
.sv .lbase{fill:none;stroke:#94a3b8;stroke-width:1.5;stroke-dasharray:5 4}
.sv .vs{fill:#60a5fa;font-size:12px;font-family:'Space Mono',monospace;font-weight:700}
.sv .vb{fill:#94a3b8;font-size:12px;font-family:'Space Mono',monospace}
.sv .hg{opacity:.85}
.sv .fw{fill:rgba(96,165,250,.05)}
.sv .ov{fill:none;stroke-width:1.5}.sv .o1{stroke:#60a5fa}.sv .o2{stroke:#f0a050}.sv .o3{stroke:#a78bfa;stroke-dasharray:4 3}.sv .o4{stroke:#64748b}
.sv .sgl{stroke:#e2e8f0;stroke-width:1;stroke-dasharray:3 3}.sv .sgt{fill:#e2e8f0;font-size:12px}
.sv .ent{fill:#f2b56b}.sv .pt{fill:#f2b56b}
.sv .ref{fill:none;stroke:#64748b;stroke-dasharray:4 3}
.sv .hl{stroke:#f2b56b;stroke-width:1.4}
html[lang=zh] .sv .up,html[lang=zh] .sv .cu{fill:#f04a5a;stroke:#f04a5a}html[lang=zh] .sv .dn,html[lang=zh] .sv .cd{fill:#16c784;stroke:#16c784}
html[lang=en] .sv .up,html[lang=en] .sv .cu{fill:#16c784;stroke:#16c784}html[lang=en] .sv .dn,html[lang=en] .sv .cd{fill:#f04a5a;stroke:#f04a5a}
.sv line.cu,.sv line.cd{stroke-width:1}.sv .vb{opacity:.6}.sv .vb.hl{opacity:1}
.lg{display:flex;flex-wrap:wrap;gap:16px;font-size:12px;color:#94a3b8;margin:0 0 8px 2px}
.lg i{display:inline-block;width:16px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
.lg .ks{background:#60a5fa}.lg .kb{background:rgba(96,165,250,.3);height:9px;vertical-align:0}
.lg .kd{background:repeating-linear-gradient(90deg,#94a3b8 0 5px,transparent 5px 9px)}
.lg .kh{background:linear-gradient(90deg,#16c784 50%,#f04a5a 50%);height:9px;vertical-align:0}
html[lang=en] .lg .kh{background:linear-gradient(90deg,#f04a5a 50%,#16c784 50%)}
.lg .kl.o1{background:#60a5fa}.lg .kl.o2{background:#f0a050}.lg .kl.o3{background:#a78bfa}.lg .kl.o4{background:#64748b}
.lg .ke{width:0;height:0;border:6px solid transparent;border-bottom:9px solid #f2b56b;border-top:0;border-radius:0;vertical-align:1px}
.lg .bk1{background:#60a5fa;height:9px;vertical-align:0}.lg .bk2{width:10px;height:10px;border-radius:50%;border:2px solid #f0a050;background:none;vertical-align:-1px}
.lg .bk3{background:repeating-linear-gradient(90deg,#e2e8f0 0 5px,transparent 5px 9px)}
.lg .mut{color:#64748b}
.uscap{font-size:13.5px;color:#94a3b8;line-height:1.8;margin:8px 2px 4px}
.uscap b{font-family:'Space Mono',monospace}
.tabs{display:inline-flex;gap:4px;background:#0b0f16;border:1px solid #1c2433;border-radius:999px;padding:3px;margin-bottom:12px}
.tabs button{font:inherit;font-size:12.5px;color:#94a3b8;background:none;border:0;border-radius:999px;padding:6px 14px;cursor:pointer}
.tabs button.on{background:#e2e8f0;color:#06080d;font-weight:600}
.hz{display:none}.hz.on{display:block}
.ut{border:1px solid #161d2a;border-radius:14px;overflow:auto;background:#0b0f16}
.ut.lim{max-height:600px}
.ut table{width:100%;border-collapse:collapse;font-size:13px;min-width:640px}
.ut th{text-transform:none;letter-spacing:0;position:sticky;top:0;z-index:2;background:#0e131b;text-align:right;font-size:12px;font-weight:500;color:#64748b;padding:11px 14px;border-bottom:1px solid #1c2433;white-space:nowrap}
.ut .srt th{cursor:pointer;user-select:none}.ut .srt th:hover{color:#e2e8f0}
.ut th.s1::after{content:" ↑";color:#e2e8f0}.ut th.s2::after{content:" ↓";color:#e2e8f0}
.ut th:first-child,.ut td.nm{text-align:left}
.ut td{text-align:right;padding:10px 14px;border-bottom:1px solid rgba(22,29,42,.8);color:#cbd5e1;font-family:'Space Mono',monospace;font-size:12.5px;white-space:nowrap}
.ut td.nm{font-family:inherit;position:sticky;left:0;background:#0b0f16;z-index:1;color:#e2e8f0}.ut th:first-child{left:0;z-index:3}
.ut td.pn{font-family:inherit;text-align:left}.ut td.pn a{color:#cbd5e1}.ut td.pn a:hover{color:#fff}
.ut tr:hover td{background:#0f141d}
.ut tr.base td{background:#0e131b;color:#94a3b8}
.ut .bn{color:#f1f5f9;font-weight:600}.ut .bn:hover{color:#60a5fa}
.ut .tkr,.uscap .tkr{font-family:'Space Mono',monospace;font-weight:700;color:#f1f5f9}.ut a.tkr:hover,.uscap a.tkr:hover{color:#60a5fa}
.ut .mut{color:#64748b}.ut .cd2{color:#64748b;font-size:11px}
.ut .sm,.sm{font-family:inherit;font-size:10.5px;color:#f0a050;background:rgba(240,160,80,.12);border-radius:5px;padding:1px 5px;margin-left:4px}
.usempty{font-size:13.5px;color:#64748b;border:1px dashed #1c2433;border-radius:12px;padding:18px;text-align:center}
html[lang=zh] .up{color:#f04a5a}html[lang=zh] .dn{color:#16c784}
html[lang=en] .up{color:#16c784}html[lang=en] .dn{color:#f04a5a}
.rules{display:flex;flex-wrap:wrap;gap:8px;margin:2px 0 18px}
.rules span{font-size:12.5px;color:#cbd5e1;background:#0e131b;border:1px solid #1c2433;border-radius:8px;padding:6px 11px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:20px}
.two>div{border:1px solid #161d2a;border-radius:14px;padding:18px 20px;background:#0b0f16}
.two h3{font-size:13px;color:#94a3b8;font-weight:600;margin-bottom:8px}
.two p{font-size:14px;color:#cbd5e1;line-height:1.85}
.two .warn h3{color:#f0a050}
.jump{display:flex;flex-wrap:wrap;gap:8px;margin:-8px 0 10px}
.jump a{font-size:13px;color:#cbd5e1;border-bottom:1px dashed #334155;padding-bottom:1px;margin-right:10px}
.jump a:hover{color:#fff}
.pat{border-top:1px solid #161d2a;padding-top:8px;margin-top:40px;scroll-margin-top:80px}
.defs{display:grid;grid-template-columns:repeat(2,1fr);gap:12px 28px;font-size:13.5px;color:#94a3b8;line-height:1.8}
.defs b{color:#e2e8f0;font-weight:600;margin-right:6px}
.usdisc{font-size:12.5px;color:#64748b;line-height:1.8;border-top:1px solid #161d2a;padding-top:18px;margin:30px 0 50px}
@media(max-width:900px){.ugrid,.two,.defs{grid-template-columns:1fr}.ukp{grid-template-columns:repeat(2,1fr)}}
@media(max-width:560px){.ukp b{font-size:19px}.uch{padding:10px 6px 6px}.usnav a{padding:6px 11px}}
"""

US_JS = """
(function(){
document.querySelectorAll('.ut table.srt').forEach(function(t){
 var tb=t.tBodies[0],ths=t.tHead.rows[0].cells;
 Array.prototype.forEach.call(ths,function(th,i){th.addEventListener('click',function(){
  var dir=th.classList.contains('s1')?-1:1;
  Array.prototype.forEach.call(ths,function(x){x.classList.remove('s1','s2')});
  th.classList.add(dir>0?'s1':'s2');
  var rows=Array.prototype.slice.call(tb.rows),base=rows.filter(function(r){return r.classList.contains('base')});
  rows=rows.filter(function(r){return !r.classList.contains('base')});
  rows.sort(function(a,b){var x=a.cells[i].getAttribute('data-v'),y=b.cells[i].getAttribute('data-v');
   if(x===''||x===null)return 1;if(y===''||y===null)return -1;
   var nx=parseFloat(x),ny=parseFloat(y);
   if(!isNaN(nx)&&!isNaN(ny))return (nx-ny)*dir;return x.localeCompare(y,'zh')*dir});
  base.concat(rows).forEach(function(r){tb.appendChild(r)});
 })});
});
document.querySelectorAll('.tabs').forEach(function(tb){
 var bs=tb.querySelectorAll('button');
 Array.prototype.forEach.call(bs,function(b){b.addEventListener('click',function(){
  Array.prototype.forEach.call(bs,function(x){x.classList.toggle('on',x===b)});
  document.querySelectorAll(tb.getAttribute('data-for')).forEach(function(p){p.classList.toggle('on',p.getAttribute('data-h')===b.getAttribute('data-h'))});
 })});
});
})();
"""


def subnav(cur, zh, A, p):
    out = []
    for f, z, e, keys, *_ in PAGES:
        n = len(recent_events(A, keys)) if f != "index.html" else None
        href = f'{p}/us-stock/{"" if f == "index.html" else f}'
        cnt = f"<span>{n}</span>" if n else ""
        out.append(f'<a href="{href}" class="{"on" if f == cur else ""}">{z if zh else e}{cnt}</a>')
    return '<nav class="usnav">' + "".join(out) + "</nav>"


def header(zh, p, crumbs, title, lede, d, fig="", cap="", cls=""):
    meta = (f'数据截至 {d["asof"]} 美股收盘，{d["universe"]} 只美股大盘股，Yahoo Finance 复权日线，每个交易日收盘后重算'
            if zh else
            f'Data to the {d["asof"]} US close. {d["universe"]} large caps, Yahoo Finance adjusted daily bars, recomputed after each close')
    return zd.top([f'<a href="{p}/">{"首页" if zh else "Home"}</a>', f'<a href="{p}/us/">{"美股" if zh else "US markets"}</a>', *crumbs], esc(title), esc(lede), fig, cap, meta, cls)


def disclaimer(zh):
    return ('<p class="usdisc">' + (
        "回测用的是今天的大盘股名单，过去三年里跌出名单或退市的公司不在里面（幸存者偏差），结果会偏乐观。"
        "胜率只说明过去这段时间、这批股票上发生了什么，不代表以后会重复；不含佣金、滑点和税。不构成投资建议。"
        if zh else
        "The backtest uses today's list of large caps, so companies that fell out of it or were delisted in the "
        "last three years are missing (survivorship bias), which flatters the results. A win rate describes what "
        "happened in this stretch on these stocks, not what will happen next; no commissions, slippage or tax. Not advice.")
        + "</p>")


def kpis(items):
    return '<div class="ukp">' + "".join(f'<div><small>{a}</small><b class="{c}">{b}</b><em>{e}</em></div>'
                                          for a, b, e, c in items) + "</div>"


def verdict(A, zh):
    b = A["stats"]["base"]["1y"][10]["win"]
    better, worse, flat = [], [], []
    for k in KEYS:
        s = A["stats"][k]["1y"][10]
        if not s["n"]:
            continue
        e = s["win"] - b
        name = SIG[k]["zh" if zh else "en"]
        (better if e >= 3 and s["n"] >= 30 else worse if e <= -3 and s["n"] >= 30 else flat).append((e, name))
    better.sort(reverse=True)
    worse.sort()
    if zh:
        t = f"过去一年，随便哪天买、持有 10 个交易日的胜率是 {b:.1f}%。"
        if better:
            t += f"{len(KEYS)} 种形态里，有 {len(better)} 种比它高出 3 个百分点以上：" + "、".join(
                f"{n}（{e:+.1f}）" for e, n in better) + "。"
        else:
            t += f"{len(KEYS)} 种形态里，没有一种比它高出 3 个百分点以上。"
        if worse:
            t += f"{len(worse)} 种明显更差：" + "、".join(f"{n}（{e:+.1f}）" for e, n in worse) + "。"
        t += f"其余 {len(flat)} 种和随便买的差别在 3 个百分点以内，或样本太少，说明不了什么。"
    else:
        t = f"Over the last year, buying on any day and holding 10 trading days won {b:.1f}% of the time. "
        if better:
            t += f"Of {len(KEYS)} patterns, {len(better)} beat that by more than 3 points: " + ", ".join(
                f"{n} ({e:+.1f})" for e, n in better) + ". "
        else:
            t += f"None of the {len(KEYS)} patterns beat that by more than 3 points. "
        if worse:
            t += f"{len(worse)} did clearly worse: " + ", ".join(f"{n} ({e:+.1f})" for e, n in worse) + ". "
        t += f"The other {len(flat)} were within 3 points or had too few trades to say."
    return t


def method(zh, d):
    defs = ([("信号", "用当天收盘后已知的数据判断，不偷看未来。同一只股票 5 个交易日内重复出现只算第一次。"),
             ("买入和卖出", "信号出现后的下一个交易日开盘买入，第 5、10、20 个交易日收盘卖出。收益为正算赢。"),
             ("随便哪天买", "同一批股票、同一段时间里，每只股票每一天都按同样规则买入。形态的胜率要和它比，"
                         "因为在上涨的市场里，随便买也有一半以上的胜率。"),
             ("近三个月 / 近一年", f"信号日落在 {d['asof']} 之前 91 天 / 365 天内，且持有期已经走完。"
                               "所以近三个月的 20 日持有只包含前两个月左右的信号。"),
             ("±误差", "按样本数算的 95% 抽样误差，只是下限。同一天很多股票一起触发，彼此并不独立，真实的不确定性更大。"),
             ("价格", "Yahoo Finance 的拆股和分红复权日线，下载最近三年，用于计算 200 日均线等指标。")] if zh else
            [("Signal", "Decided on data known at that day's close; nothing from the future. A repeat on the same stock "
                        "within five trading days counts once."),
             ("Entry and exit", "Buy at the next trading day's open, sell at the close 5, 10 or 20 trading days later. "
                                "A positive return is a win."),
             ("Any day", "The same rule applied to every day of every stock over the same stretch. Read a pattern "
                         "against it: in a rising market, buying at random wins more than half the time."),
             ("Last 3 months / year", f"Signal date within 91 / 365 days before {d['asof']}, with the holding period "
                                      "finished. So the 3-month 20-day figures only include signals from the first two months or so."),
             ("± margin", "The 95% sampling error from the trade count, and only a floor: many stocks fire on the same "
                          "day and are not independent, so the real uncertainty is larger."),
             ("Prices", "Yahoo Finance daily bars adjusted for splits and dividends, three years, enough for a 200-day average.")])
    return (f'<section class="usec"><h2>{"怎么算的" if zh else "How it is computed"}</h2><div class="defs">'
            + "".join(f'<div><b>{a}</b>{esc(b)}</div>' for a, b in defs) + '</div></section>')


def ld(name, desc, path, d):
    return {"@context": "https://schema.org", "@type": "Dataset", "name": name, "description": desc,
            "url": "https://zxcapitalgroup.com" + path, "dateModified": d["fetched_utc"],
            "creator": {"@type": "Organization", "name": "ZX Capital"}}


def page_shell(lang, title, desc, path):
    h = gh.shell(lang, title, desc[:155], path, "/us-stock/")
    return h.replace("</head>", f"<style>{US_CSS}</style></head>") + '<div class="hx us">'


def page_end(h, lang, ldj, rel, path):
    h += disclaimer(lang == "zh") + "</div>"
    h = gh.close(h, lang, ldj)
    h = h.replace("</body>", f"<script>{US_JS}</script></body>")
    h = zx_ui.reskin(h, lang, path, "/us-stock/", **zd.FILES)
    g.page(rel, h)


def gen_index(lang, A, d):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/us-stock/"
    f, _, _, _, tz, te = PAGES[0]
    title = tz if zh else te
    lede = (f"{d['universe']} 只美股大盘股、{len(KEYS)} 种技术形态，每一种都用过去三个月和一年的真实行情回测："
            "信号出现后下一个交易日开盘买入，持有 5、10、20 个交易日，胜率和平均收益与“随便哪天买”放在一起比。" if zh else
            f"{len(KEYS)} technical patterns over {d['universe']} US large caps, each backtested on real prices from the "
            "last three months and the last year: buy at the next open, hold 5, 10 or 20 trading days, and compare the "
            "win rate and average return with buying on any day.")
    h = page_shell(lang, (f"美股技术面筛选：{len(KEYS)} 种形态的真实回测胜率 | 珍兴资本" if zh else
                          f"US technical screener: real backtested win rates for {len(KEYS)} patterns | ZX Capital"), lede, path)
    b = A["stats"]["base"]["1y"][10]
    nsig = sum(A["stats"][k]["1y"][10]["n"] for k in KEYS)
    rec = recent_events(A, KEYS)
    beat = sum(A["stats"][k]["1y"][10]["n"] >= 30 and A["stats"][k]["1y"][10]["win"] - b["win"] >= 3 for k in KEYS)
    h += header(zh, p, [f'<span>{"技术面筛选" if zh else "Technical screener"}</span>'], title, lede, d, f"{beat}<span>/ {len(KEYS)}</span>",
                "种形态明显强过随便买" if zh else "patterns clearly beat any day")
    h += subnav(f, zh, A, p)
    tabs = "".join(f'<button data-h="{hh}" class="{"on" if hh == 10 else ""}">{f"持有 {hh} 日" if zh else f"{hh} days"}</button>' for hh in H)
    panes = "".join(f'<div class="hz{" on" if hh == 10 else ""}" data-h="{hh}">{edge_chart(A, zh, hh)}</div>' for hh in H)
    leg = (f'<div class="dlg"><span><i style="--c:#7cd6f0"></i>{"高出 3 个百分点以上" if zh else "3+ points better"}</span><span><i style="--c:#3f4384"></i>{"差不多" if zh else "About the same"}</span>'
           f'<span><i style="--c:#e08bc6"></i>{"低 3 个百分点以上" if zh else "3+ points worse"}</span><span><i style="background:none;border:2px solid #f2b56b;border-radius:50%"></i>{"近三个月" if zh else "Last three months"}</span></div>')
    h += (f'<div class="edh">{leg}<div class="tabs" data-for=".hz">{tabs}</div></div>{panes}'
          f'<p class="dnt">{"条形从“随便哪天买”的胜率画起：向右是更高，向左是更低，都是近一年。颜色浅的样本不足 30 笔。点一行看完整回测和真实案例。" if zh else "Bars start at the win rate of buying on any day: right is better, left is worse, all over the last year. Pale bars rest on fewer than 30 trades. Pick a row for the full backtest and a real example."}</p>'
          f'<p class="find">{esc(verdict(A, zh))}</p>')
    h += kpis([("股票池" if zh else "Universe", d["universe"], "只" if zh else "stocks", ""),
               ("近一年信号样本" if zh else "Signals, last year", f"{nsig:,}", "笔" if zh else "trades", ""),
               ("最近 5 个交易日信号" if zh else "Signals, last 5 days", len(rec), "个" if zh else "", ""),
               ("随便哪天买，10 日胜率" if zh else "Any day, 10-day win", f"{b['win']:.1f}", "%", "")])
    h += (f'<section class="usec"><h2>{"全部回测数字" if zh else "All the numbers"}</h2>'
          f'<p class="sub">{"颜色表示比随便哪天买高（或低）3 个百分点以上。点表头排序。" if zh else "Colour marks a win rate more than 3 points above (or below) buying on any day. Click a header to sort."}</p>'
          + matrix_table(A, zh) + '</section>')
    h += (f'<section class="usec"><h2>{"最近 5 个交易日的信号" if zh else "Signals in the last five trading days"}</h2>'
          f'<p class="sub">{"旁边是这个形态过去一年的 10 日胜率，作为参考，不是对这一次的预测。" if zh else "Next to each is the pattern last-year 10-day win rate, for reference, not a forecast for this one."}</p>'
          + recent_table(A, KEYS, zh, True) + '</section>')
    h += method(zh, d)
    page_end(h, lang, ld(title, lede, path, d), path.strip("/") + "/index.html", path)
    return path


def pattern_block(k, A, zh, multi, first=""):
    s = SIG[k]
    st, b = A["stats"][k], A["stats"]["base"]
    o = f'<section class="usec{" pat" if multi else ""}" id="{k}">'
    if multi:
        o += f'<h2>{esc(s["zh" if zh else "en"])}</h2>'
    o += '<div class="rules">' + "".join(f"<span>{esc(r)}</span>" for r in s["rz" if zh else "re"]) + "</div>"
    o += (f'<div class="two"><div><h3>{"在找什么" if zh else "What it looks for"}</h3><p>{esc(s["hz" if zh else "he"])}</p></div>'
          f'<div class="warn"><h3>{"要注意" if zh else "Watch out"}</h3><p>{esc(s["wz" if zh else "we"])}</p></div></div>')
    s1, s3 = st["1y"][10], st["3m"][10]
    e1 = s1["win"] - b["1y"][10]["win"] if s1["n"] else None
    e3 = s3["win"] - b["3m"][10]["win"] if s3["n"] else None
    o += kpis([("近一年 · 10 日胜率" if zh else "Last year · 10-day win", "–" if e1 is None else f'{s1["win"]:.1f}', "%" if e1 is not None else "", ""),
               ("比随便哪天买" if zh else "vs any day", "–" if e1 is None else f"{e1:+.1f}", "个百分点" if zh else "pts", edge_cls(e1)),
               ("近三个月 · 10 日胜率" if zh else "Last 3 months · 10-day win", "–" if e3 is None else f'{s3["win"]:.1f}',
                ("%" + (f"（随便买 {b['3m'][10]['win']:.0f}%）" if zh else f" (any day {b['3m'][10]['win']:.0f}%)")) if e3 is not None else "", ""),
               ("近一年样本" if zh else "Trades, last year", s1["n"], "笔" if zh else "", "")])
    o += f'<h3 class="ush">{"回测结果" if zh else "Backtest"}</h3>' + stats_table(k, A, zh)
    pc, hc = path_chart(k, A, zh), hist_chart(k, A, zh)
    if pc:
        o += (f'<h3 class="ush">{"信号之后通常怎么走（近一年）" if zh else "What usually happened next (last year)"}</h3>'
              f'<div class="ugrid"><div class="uch"><h4>{"平均累计收益，买入后 20 个交易日" if zh else "Average cumulative return, 20 days after entry"}</h4>{pc}</div>'
              f'<div class="uch"><h4>{"10 日收益分布" if zh else "Spread of 10-day returns"}</h4>{hc}</div></div>')
    ex = "" if first else example_chart(A, k, zh)
    if ex:
        o += f'<h3 class="ush">{"真实案例" if zh else "A real example"}</h3><div class="uch">{ex}</div>'
    o += f'<h3 class="ush">{"最近 5 个交易日触发的股票" if zh else "Stocks that fired in the last five trading days"}</h3>' + recent_table(A, [k], zh, False)
    return o + "</section>"


def gen_pattern(lang, A, d, pg):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    f, z, e, keys, tz, te = pg
    path = f"{p}/us-stock/{f}"
    title = tz if zh else te
    multi = len(keys) > 1
    b = A["stats"]["base"]["1y"][10]["win"]
    if multi:
        parts = [f'{SIG[k]["zh" if zh else "en"]} {A["stats"][k]["1y"][10].get("win", 0):.0f}%' for k in keys]
        lede = ((f"近一年持有 10 个交易日的胜率：" + "，".join(parts) + f"；随便哪天买是 {b:.0f}%。") if zh else
                (f"Last-year 10-day win rates: " + ", ".join(parts) + f"; buying on any day won {b:.0f}%."))
    else:
        s = A["stats"][keys[0]]["1y"][10]
        lede = (f"过去一年触发 {s['n']} 次，持有 10 个交易日的胜率 {s.get('win', 0):.1f}%，平均收益 {pct(s.get('avg'), 2)}；"
                f"同期随便哪天买的胜率是 {b:.1f}%。" if zh else
                f"Fired {s['n']} times in the last year; held 10 trading days it won {s.get('win', 0):.1f}% of the time, "
                f"averaging {pct(s.get('avg'), 2)}. Buying on any day won {b:.1f}%.")
    h = page_shell(lang, (f"{title}：真实回测胜率与案例 | 美股技术面 | 珍兴资本" if zh else
                          f"{title}: backtested win rate and examples | ZX Capital"), lede, path)
    fig = {}
    if not multi and A["stats"][keys[0]]["1y"][10]["n"]:
        w1 = A["stats"][keys[0]]["1y"][10]["win"]
        fig = dict(fig=f"{w1:.1f}<span>%</span>", cap=f"10 日胜率，比随便哪天买 {w1 - b:+.1f}" if zh else f"10-day win rate, {w1 - b:+.1f} vs any day")
    h += header(zh, p, [f'<a href="{p}/us-stock/">{"技术面筛选" if zh else "Technical screener"}</a>',
                        f"<span>{esc(z if zh else e)}</span>"], title, lede, d, **fig)
    h += subnav(f, zh, A, p)
    first = "" if multi else example_chart(A, keys[0], zh)   # one pattern: a real case is the first picture
    if first:
        h += f'<div class="exf">{first}</div>'
    if multi:
        h += '<div class="jump">' + "".join(f'<a href="#{k}">{esc(SIG[k]["zh" if zh else "en"])}</a>' for k in keys) + "</div>"
    for k in keys:
        h += pattern_block(k, A, zh, multi, first)
    h += method(zh, d)
    page_end(h, lang, ld(title, lede, path, d), path.lstrip("/"), path)
    return path


def main():
    g.OUT = ROOT
    df = drop_partial(download())
    A = analyse(df)
    if len(A["used"]) < 80:
        sys.exit(f"only {len(A['used'])} stocks usable; keeping the old pages")
    now = datetime.datetime.now(datetime.timezone.utc)
    d = {"fetched_utc": now.strftime("%Y-%m-%dT%H:%MZ"), "asof": f"{A['last']:%Y-%m-%d}", "universe": len(A["used"]),
         "source": "Yahoo Finance adjusted daily bars", "horizons": list(H), "windows": WIN_DAYS,
         "stats": A["stats"], "recent": [dict(pattern=k, ticker=e["t"], date=f"{e['date']:%Y-%m-%d}",
                                              entry=e["entry"], since=e["now"]) for k, e in recent_events(A, KEYS)]}
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, separators=(",", ":"))
    made = []
    for lang in ("zh", "en"):
        made.append(gen_index(lang, A, d))
        for pg in PAGES[1:]:
            made.append(gen_pattern(lang, A, d, pg))
    print(f"{len(A['used'])} stocks to {d['asof']}; 1y 10d win: base {A['stats']['base']['1y'][10]['win']}%, "
          + ", ".join(f"{k} {A['stats'][k]['1y'][10].get('win')}" for k in KEYS))
    print(f"wrote {len(made)} pages and {os.path.relpath(DATA, ROOT)}")


if __name__ == "__main__":
    main()
