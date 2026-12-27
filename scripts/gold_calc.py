# -*- coding: utf-8 -*-
"""Sums behind the gold sub-pages, from data/gold_more.json and content/gold_monthly.csv. Used by gold_more.py."""
import bisect
import csv
import datetime as dt
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T_OZ = 0.0311034768          # tonnes in 1,000 ounces; 10,000 ounces are ten of these


def ym(k, n):
    """The month n months after k ("2020-05")."""
    a = int(k[:4]) * 12 + int(k[5:7]) - 1 + n
    return f"{a // 12}-{a % 12 + 1:02d}"


def monthly(px):
    """Gold by month, average of the month: the old tables, then futures; the last month is the average so far."""
    out = {}
    with open(os.path.join(ROOT, "content", "gold_monthly.csv"), encoding="utf-8") as f:
        for r in list(csv.reader(f))[1:]:
            out[r[0][:7]] = float(r[1])
    acc = {}
    for d, v in zip(px["d"], px["g"]):
        acc.setdefault(d[:7], []).append(v)
    for k, v in acc.items():
        if k > "2000-08":
            out[k] = round(sum(v) / len(v), 1)
    return out


def cpi_at(cpi, k):
    """The price index of a month, or the newest one before it."""
    return cpi.get(k) or cpi[max(m for m in cpi if m <= k)]


def real(m, cpi, start="1913-01"):
    """[(month, dollars then, today's dollars)]"""
    last = cpi[max(cpi)]
    return [(k, v, v * last / cpi_at(cpi, k)) for k, v in sorted(m.items()) if k >= start]


def swings(m, start="1968-01", turn=.25):
    """Rises and falls of at least `turn` between monthly averages: [(from, to, price from, price to)]"""
    S = [(k, v) for k, v in sorted(m.items()) if k >= start]
    out, a, hi, lo, up = [], S[0], S[0], S[0], None
    for q in S[1:]:
        if up is None:
            hi, lo = max(hi, q, key=lambda x: x[1]), min(lo, q, key=lambda x: x[1])
            if q[1] >= lo[1] * (1 + turn):
                up, a, hi = True, lo, q
            elif q[1] <= hi[1] * (1 - turn):
                up, a, lo = False, hi, q
        elif up:
            if q[1] > hi[1]:
                hi = q
            elif q[1] <= hi[1] * (1 - turn):
                out.append((a, hi))
                up, a, lo = False, hi, q
        else:
            if q[1] < lo[1]:
                lo = q
            elif q[1] >= lo[1] * (1 + turn):
                out.append((a, lo))
                up, a, hi = True, lo, q
    out.append((a, hi if up else lo))
    return [(x[0], y[0], x[1], y[1]) for x, y in out]


def between(m, a, b):
    return (m[b] / m[a] - 1) * 100


def decades(m, sp, cpi):
    """Ten-year stretches: gold, US stocks without dividends, consumer prices, in percent over the whole stretch."""
    last = min(max(m), max(sp))
    out = []
    for y in range(1970, int(last[:4]) + 1, 10):
        a, b = f"{y - 1}-12", min(f"{y + 9}-12", last)
        c = (cpi_at(cpi, b) / cpi_at(cpi, a) - 1) * 100
        out.append((y, b, between(m, a, b), between(sp, a, b), c))
    return out


def recessions(m, sp, rec):
    """What gold and stocks did from the month before each US recession to its last month."""
    out, run = [], []
    for k in rec + ["9999-01"]:
        if run and k != ym(run[-1], 1):
            if run[0] >= "1969-01":
                a, b = ym(run[0], -1), run[-1]
                out.append((run[0], b, len(run), between(m, a, b), between(sp, a, b)))
            run = []
        run.append(k)
    return out


BANDS = ((None, 2), (2, 4), (4, 6), (6, None))


def inflation(m, cpi, start="1971-08"):
    """Twelve-month windows sorted by how much prices rose in them: windows, gold's median, share up, median after inflation."""
    rows = []
    for k in sorted(m):
        b = ym(k, 12)
        if k >= start and b in m and b <= max(cpi):
            c, g = cpi_at(cpi, b) / cpi_at(cpi, k), m[b] / m[k]
            rows.append(((c - 1) * 100, (g - 1) * 100, (g / c - 1) * 100))
    out = []
    for lo, hi in BANDS:
        q = [r for r in rows if (lo is None or r[0] >= lo) and (hi is None or r[0] < hi)]
        out.append(dict(lo=lo, hi=hi, n=len(q), med=st.median(r[1] for r in q), up=sum(r[1] > 0 for r in q) / len(q) * 100, real=st.median(r[2] for r in q), beat=sum(r[2] > 0 for r in q) / len(q) * 100))
    return out


def net(c):
    """Managed money: long minus short, and that as a part of open interest, in percent."""
    n = [a - b for a, b in zip(c["ml"], c["ms"])]
    return n, [x / o * 100 for x, o in zip(n, c["oi"])]


def after_cot(c, px):
    """What gold did after each fifth of the weekly readings. The figures of a Tuesday come out on the Friday, so the
    clock starts at the first close three days or more after it."""
    n, s = net(c)
    cut = [sorted(s)[int(len(s) * i / 5)] for i in range(1, 5)]
    D, G = px["d"], px["g"]

    def at(day):
        i = bisect.bisect_left(D, day)
        return G[i] if i < len(D) else None
    rows = [[] for _ in range(5)]
    for d, v in zip(c["d"], s):
        t = dt.date.fromisoformat(d) + dt.timedelta(days=3)
        p = at(t.isoformat())
        if p:
            rows[bisect.bisect_right(cut, v)].append([(q / p - 1) * 100 if q else None for q in (at((t + dt.timedelta(days=k)).isoformat()) for k in (91, 182, 365))])
    out = []
    for i, r in enumerate(rows):
        g = [[x[j] for x in r if x[j] is not None] for j in range(3)]
        out.append(dict(lo=cut[i - 1] if i else min(s), hi=cut[i] if i < 4 else max(s), n=len(r), med=[st.median(x) for x in g], up=[sum(v > 0 for v in x) / len(x) * 100 for x in g]))
    return out, bisect.bisect_right(cut, s[-1])


def streak(cn):
    """How many months in a row China has added, from the newest month back, and the month it began."""
    K = sorted(cn)
    n = 0
    while n + 1 < len(K) and cn[K[-1 - n]] > cn[K[-2 - n]]:
        n += 1
    return n, K[-n] if n else None


def cost(cn, bk):
    """China's gold at cost: (months, tonnes, 100 million yuan) for the months both tables have."""
    K = sorted(k for k in bk if k in cn)
    return K, [cn[k] * 10 * T_OZ for k in K], [bk[k] for k in K]


def cost_year(K, t, v, least=5):
    """What the last twelve months' purchases cost, yuan a gram, for each month: the rise in book value over the rise
    in tonnes. None where fewer than `least` tonnes were added."""
    ix, out = {k: i for i, k in enumerate(K)}, []
    for i, k in enumerate(K):
        j = ix.get(ym(k, -12))
        q = 0 if j is None else t[i] - t[j]
        out.append((v[i] - v[j]) * 100 / q if q >= least else None)
    return out


def paid(row, years, m):
    """What a country's additions cost, dollars an ounce: each year's rise in tonnes at that year's average price.
    Returns (tonnes added in the years it added, average price, net change). Years with sales are left out."""
    a = {y: sum(m[f"{y}-{i:02d}"] for i in range(1, 13)) / 12 for y in years}
    b = [(y, row[i] - row[i - 1]) for i, y in enumerate(years) if i and row[i] is not None and row[i - 1] is not None]
    up = [(y, d) for y, d in b if d > .5]
    t = sum(d for _y, d in up)
    return t, sum(a[y] * d for y, d in up) / t if t else None, sum(d for _y, d in b)


def change(row, years, span):
    """Tonnes now, and the change over `span` years to the newest year with a figure: (tonnes, change, year)."""
    i = max((i for i, v in enumerate(row) if v is not None), default=None)
    if i is None:
        return None
    y = years[i] - span if span else years[0]
    j = years.index(y) if y in years else None
    return row[i], (row[i] - row[j] if j is not None and row[j] is not None else None), years[i]


if __name__ == "__main__":
    import json
    X = json.load(open(os.path.join(ROOT, "data", "gold_more.json"), encoding="utf-8"))
    P = X["px"]
    m = monthly(P)
    R = real(m, P["cpi"])
    f = lambda L: [tuple(round(x, 1) if isinstance(x, float) else x for x in r) for r in L]  # noqa: E731
    print("real peaks", f(sorted(R, key=lambda r: -r[2])[:3]), "now", f(R[-1:]), "low", f(sorted((r for r in R if r[0] > "1971"), key=lambda r: r[2])[:2]), "cpi to", max(P["cpi"]))
    print("swings", *f(swings(m)), sep="\n  ")
    print("decades", *f(decades(m, P["sm"], P["cpi"])), sep="\n  ")
    print("recessions", *f(recessions(m, P["sm"], P["rec"])), sep="\n  ")
    print("inflation", *[{k: round(v, 1) if isinstance(v, float) else v for k, v in b.items()} for b in inflation(m, P["cpi"])], sep="\n  ")
    n, s = net(X["cot"])
    print("net", n[-1], round(s[-1], 1), "rank", round(sum(v < n[-1] for v in n) / len(n) * 100), "max", max(n), X["cot"]["d"][n.index(max(n))], "min", min(n), X["cot"]["d"][n.index(min(n))])
    A, w = after_cot(X["cot"], P)
    print("after", w, *[{k: [round(x, 1) for x in v] if isinstance(v, list) else round(v, 1) for k, v in a.items()} for a in A], sep="\n  ")
    print("streak", streak(X["cn"]))
    c = X["cb"]
    for sp in (1, 5, 10, 0):
        q = sorted(((change(r, c["y"], sp), k) for k, r in c["t"].items() if change(r, c["y"], sp)[1] is not None), key=lambda a: -a[0][1])
        print(sp, [(k, round(a[1], 1), a[2]) for a, k in q[:9]], [(k, round(a[1], 1), a[2]) for a, k in q[-5:]])
    print(sorted(((change(r, c["y"], 1)[0], k, change(r, c["y"], 1)[2]) for k, r in c["t"].items()), reverse=True)[:26])
