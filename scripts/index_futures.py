# -*- coding: utf-8 -*-
"""Index futures (IF, IH, IC, IM): daily closes from the exchange (CFFEX), and the backtests on the pages in
/zh/a-share/futures/ (gen_futures.py).

data/ixf/<year>.json   {day: {c: {contract: [close, settlement, open interest]}, x: [four index closes],
                        n: {fund code: total-return factor}, r: {product: {leg: option}}, o: {option: [close, settlement]}}}
data/ixf/meta.json     last trading days of listed contracts, margin and fees
data/ixf/funds.json    hedge funds, weekly factors

python scripts/index_futures.py            adds the sessions since the last one (run by hkipo_loop.py after the close)
"""
import bisect
import datetime as dt
import glob
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data", "ixf")
P = ("IF", "IH", "IC", "IM")
INDEX = {"IF": "sh000300", "IH": "sh000016", "IC": "sh000905", "IM": "sh000852"}
ETF = {"IF": "510300", "IH": "510050", "IC": "510500", "IM": "512100"}
ENH = ("161017", "000478", "001556")                                    # three CSI 500 enhanced index funds with a record since 2015
CASH = "511990"
HEDGE = "519062 000753 000667 000762 000992 005280 000585 000844 001073 001641 001791 002224 008851".split()
OPT = {"IM": "MO", "IF": "IO", "IH": "HO"}
LEGS = {"C5": ("C", .05), "C0": ("C", 0), "P5": ("P", -.05)}
FEE, SLIP, OSLIP = .23e-4, 1e-4, .03                                     # a side, of value; options: 3% of the premium
MULT = {"IF": 300, "IH": 300, "IC": 200, "IM": 200}


def get(u, enc="utf-8", tries=3):
    for i in range(tries):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read()
            if enc == "auto":
                try:
                    return b.decode("utf-8")
                except UnicodeDecodeError:
                    return b.decode("gbk", "replace")
            return b.decode(enc, "replace")
        except Exception as e:                                          # noqa: BLE001
            err = e
            time.sleep(2 * i + 1)
    raise err


def num(s):
    try:
        return float(s)
    except ValueError:
        return None


def parse(text):
    """One day's file: {contract: [close, settlement, open interest]} for futures and for options."""
    L = text.splitlines()
    H = [h.strip() for h in L[0].split(",")]
    i, j, k = H.index("今收盘"), H.index("今结算"), H.index("持仓量")
    f, o = {}, {}
    for ln in L[1:]:
        q = [x.strip() for x in ln.split(",")]
        if len(q) > max(i, j, k):
            if re.fullmatch(r"I[FHCM]\d{4}", q[0]):
                f[q[0]] = [num(q[i]), num(q[j]), int(num(q[k]) or 0)]
            elif re.fullmatch(r"[IMH]O\d{4}-[CP]-\d+", q[0]):
                o[q[0]] = [num(q[i]), num(q[j])]
    return f, o


def third(c):
    d = dt.date(2000 + int(c[2:4]), int(c[4:]), 1)
    return (d + dt.timedelta((4 - d.weekday()) % 7 + 14)).isoformat()


def add(c, k):
    y, m = int(c[2:4]), int(c[4:]) + k
    return f"{c[:2]}{y + (m - 1) // 12:02d}{(m - 1) % 12 + 1:02d}"


def pick(p, listed, exp, nd, kind):
    """The contract a rule holds after the close; nd is the next session. kind: m1 front, m2 next month, q1 and q2 the two quarter months after them."""
    L = sorted(c for c in listed if c[:2] == p and exp[c] > nd)
    if not L:
        return None
    f = L[0]
    if kind == "m1":
        return f
    if kind == "m2":
        return add(f, 1)
    q = [c for c in (add(f, i) for i in range(2, 9)) if int(c[4:]) % 3 == 0]
    return q[0 if kind == "q1" else 1]


def nextday(d):
    d = dt.date.fromisoformat(d) + dt.timedelta(1)
    while d.weekday() > 4:
        d += dt.timedelta(1)
    return d.isoformat()


def legs(o, p, month, spot):
    """The options sold or bought at a roll: nearest strike to 5% out of the money, and at the money."""
    r = {}
    for k, (typ, m) in LEGS.items():
        c = [x for x in o if x.startswith(f"{OPT[p]}{month}-{typ}-") and o[x][0]]
        if c:
            r[k] = min(c, key=lambda x: abs(int(x.split("-")[2]) - spot * (1 + m)))
    return r


class Book:
    def __init__(self):
        self.Y = {}
        for f in sorted(glob.glob(os.path.join(DIR, "20*.json"))):
            with open(f, encoding="utf-8") as h:
                self.Y[os.path.basename(f)[:4]] = json.load(h)
        self.R = {d: r for y in self.Y.values() for d, r in y.items()}
        self.D = sorted(self.R)
        try:
            with open(os.path.join(DIR, "meta.json"), encoding="utf-8") as h:
                self.meta = json.load(h)
        except FileNotFoundError:
            self.meta = {"exp": {}}
        self.index()

    def index(self):
        last = {}
        for d in self.D:
            for c in self.R[d]["c"]:
                last[c] = d
        end = self.D[-1] if self.D else ""
        self.exp = {c: d if d < end else self.meta["exp"].get(c) or third(c) for c, d in last.items()}

    def held(self, p, i):
        """Options held over day i for product p: those chosen at the last roll."""
        for d in reversed(self.D[max(0, i - 40):i + 1]):
            if p in self.R[d].get("r", {}):
                return self.R[d]["r"][p]
        return {}

    def store(self, d, f, o, x):
        """Add one session."""
        r = self.R[d] = {"c": f, "x": x}
        self.Y.setdefault(d[:4], {})[d] = r
        self.D = sorted(self.R)
        self.index()

    def options(self, i, o):
        d = self.D[i]
        r = self.R[d]
        nd = self.D[i + 1] if i + 1 < len(self.D) else nextday(d)
        pd = self.D[i - 1] if i else d
        keep = {}
        for p in OPT:
            for c in self.held(p, i - 1).values() if i else ():
                if c in o:
                    keep[c] = o[c]
            a, b = pick(p, self.R[pd]["c"], self.exp, d, "m1"), pick(p, r["c"], self.exp, nd, "m1")
            if b and b in r["c"] and (a != b or not self.held(p, i - 1)):
                g = legs(o, p, b[2:], r["x"][P.index(p)])
                if len(g) == len(LEGS):
                    r.setdefault("r", {})[p] = g
                    keep.update({c: o[c] for c in g.values()})
        if keep:
            r["o"] = keep

    def save(self, years=None):
        for y in years or self.Y:
            with open(os.path.join(DIR, f"{y}.json"), "w", encoding="utf-8", newline="\n") as f:
                f.write("{" + ",\n".join(f'"{d}":' + json.dumps(self.Y[y][d], separators=(",", ":")) for d in sorted(self.Y[y])) + "}\n")
        with open(os.path.join(DIR, "meta.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(self.meta, f, separators=(",", ":"), sort_keys=True)


def nav(code):
    """A fund's total-return factor by day (dividends counted)."""
    s = get(f"https://fund.eastmoney.com/pingzhongdata/{code}.js")
    day = lambda t: (dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=t, hours=8)).date().isoformat()  # noqa: E731
    v, o = 1, {}
    m = re.search(r"Data_netWorthTrend = (\[.*?\]);", s)
    if m:
        for x in json.loads(m[1]):
            v *= 1 + (x["equityReturn"] or 0) / 100
            o[day(x["x"])] = v
    else:
        for t, y in json.loads(re.search(r"Data_millionCopiesIncome = (\[.*?\]);", s)[1]):
            v *= 1 + (y or 0) / 1e4
            o[day(t)] = v
    return re.search(r'fS_name = "([^"]+)"', s)[1], o


def closes(p, n=30):
    j = json.loads(get(f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={INDEX[p]},day,,,{n},"))
    return {k[0]: float(k[2]) for k in j["data"][INDEX[p]]["day"]}


def fill(B, days):
    """Fund factors for `days`, on the scale already in the files."""
    base = next(d for d in reversed(B.D) if d < min(days) and len(B.R[d].get("n", {})) == 8)
    for c in (*ETF.values(), *ENH, CASH):
        N = nav(c)[1]
        if base not in N:
            continue
        for d in days:
            if d in N:
                B.R[d].setdefault("n", {})[c] = round(B.R[base]["n"][c] * N[d] / N[base], 5)


def params(B):
    """Last trading days from the daily parameter file; margin and fees from the weekly one."""
    d = B.D[-1].replace("-", "")
    t = get(f"http://www.cffex.com.cn/sj/jycs/{d[:6]}/{d[6:]}/{d}_1.csv", "auto")
    E = {q[0]: f"{q[4][:4]}-{q[4][4:6]}-{q[4][6:]}" for q in (ln.split(",") for ln in t.splitlines()) if re.fullmatch(r"I[FHCM]\d{4}", q[0])}
    if E:
        B.meta["exp"] = E
        B.meta["cap"] = {q[0][:2]: int(q[9]) for q in (ln.split(",") for ln in t.splitlines()) if re.fullmatch(r"I[FHCM]\d{4}", q[0])}
    u = re.search(r'"(/sj/jscs/\d+/\d+/\d+_1\.csv)"', get("http://www.cffex.com.cn/cn/jscs.html"))
    if u:
        t = get("http://www.cffex.com.cn" + u[1], "auto")
        for q in (ln.split(",") for ln in t.splitlines()):
            if re.fullmatch(r"I[FHCM]\d{4}", q[0]):
                B.meta.setdefault("m", {})[q[0][:2]] = [float(q[1].strip("%")), float(q[3].replace("万分之", "")), float(q[5].strip("%")) / 100]
        B.meta["md"] = re.search(r"/(\d{8})_1", u[1])[1]


def hedge(force=False):
    f = os.path.join(DIR, "funds.json")
    old = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {"x": ["2000-01-01"]}
    if not force and old["x"][-1] > (dt.date.today() - dt.timedelta(8)).isoformat():
        return
    N = {c: nav(c) for c in HEDGE}
    N["cash"] = nav(CASH)
    end = min(max(o) for _, o in N.values())
    w, X = dt.date(2015, 12, 31), []
    while w.isoformat() < end:
        X.append(w.isoformat())
        w = max(w + dt.timedelta(7), w) if w != dt.date(2015, 12, 31) else dt.date(2016, 1, 8)
        for y in range(2016, 2060):                                     # keep each year's last day, for returns by year
            e = f"{y}-12-31"
            if X[-1] < e < w.isoformat():
                X.append(e)
    X.append(end)
    out = {}
    for c, (nm, o) in N.items():
        k = sorted(o)
        out[c] = {"n": nm, "y": [round(o[k[bisect.bisect_right(k, d) - 1]], 4) if k[0] <= d else None for d in X]}
    with open(f, "w", encoding="utf-8", newline="\n") as h:
        json.dump({"x": X, "f": out}, h, ensure_ascii=False, separators=(",", ":"))


def update():
    B = Book()
    X = {p: closes(p) for p in P}
    cn = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    todo = [d for d in sorted(X["IF"]) if d > B.D[-1] and (d < cn.date().isoformat() or cn.hour >= 15) and all(d in X[p] for p in P)]
    ys = set()
    for d in todo:
        s = d.replace("-", "")
        try:
            t = get(f"http://www.cffex.com.cn/sj/hqsj/rtj/{s[:6]}/{s[6:]}/{s}_1.csv", "auto")
            f, o = parse(t)
        except (ValueError, IndexError, OSError) as e:                   # an error page: not published yet
            print(d, "not published", str(e)[:60])
            break
        if len(f) < 12 or any(v[0] is None or not v[1] for v in f.values()):
            print(d, "incomplete")
            break
        B.store(d, f, o, [X[p][d] for p in P])
        B.options(len(B.D) - 1, o)
        ys.add(d[:4])
    late = [d for d in B.D[-15:] if len(B.R[d].get("n", {})) < 8]
    if late:
        fill(B, late)
        ys |= {d[:4] for d in late}
    if todo:
        params(B)
    d = B.D[-1]
    c = pick("IC", B.R[d]["c"], B.exp, d, "q1")
    n = (dt.date.fromisoformat(B.exp[c]) - dt.date.fromisoformat(d)).days
    B.meta.update(asof=d, ic=round((B.R[d]["c"][c][0] / B.R[d]["x"][2] - 1) * 36500 / n, 1))
    if ys or "fetched_utc" not in B.meta:
        B.meta["fetched_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    B.save(ys)
    hedge()
    print("index futures to", B.D[-1], "added", len(ys and todo))
    return B.D[-1]


# ------------------------------------------------------------ backtests
class Test(Book):
    def __init__(self):
        super().__init__()
        self.i = {d: i for i, d in enumerate(self.D)}
        self.nd = {d: self.D[i + 1] if i + 1 < len(self.D) else nextday(d) for i, d in enumerate(self.D)}
        v, self.cash = 1, {}
        for d in self.D:
            v = self.R[d].get("n", {}).get(CASH, v)
            self.cash[d] = v

    def days(self, p, a, b="9999"):
        return [d for d in self.D if a <= d <= b and any(c[:2] == p for c in self.R[d]["c"])]

    def spot(self, p, d):
        return self.R[d]["x"][P.index(p)]

    def fund(self, c, ds):
        """A fund's factor over ds, from 1."""
        v, o = None, []
        for d in ds:
            v = self.R[d].get("n", {}).get(c, v)
            o.append(v)
        return [x / o[0] for x in o]

    def roll(self, p, kind="m1", side=1, a="2016-01-04", cash=.7, log=None):
        """Futures worth exactly the account, reset at each roll; `cash` of the account sits in a money fund."""
        ds = self.days(p, a)
        E, held, q, prev, out = 1.0, None, 0, 0, []
        for i, d in enumerate(ds):
            f = self.R[d]["c"]
            if held:
                px = f[held][0] if d < self.exp[held] else f[held][1]
                E += side * q * (px - prev) + E * cash * (self.cash[d] / self.cash[ds[i - 1]] - 1)
                prev = px
            t = pick(p, f, self.exp, self.nd[d], kind)
            if t and t in f and f[t][0] and t != held:
                E -= q * prev * (FEE + SLIP)
                held, prev = t, f[t][0]
                q = E / prev
                E -= E * (FEE + SLIP)
                if log is not None:
                    log.append((d, t, prev, self.spot(p, d)))
            out.append(E)
        return ds, out

    def neutral(self, funds, p, kind="q1", a="2016-01-04", w=.8):
        """w of the account in the funds, the same value of futures sold, the rest in cash; reset at each roll."""
        ds = [d for d in self.days(p, a) if all(c in self.R[d].get("n", {}) for c in funds)]
        g = {d: 1.0 for d in ds}
        L = [self.fund(c, ds) for c in funds]
        for i in range(1, len(ds)):
            g[ds[i]] = g[ds[i - 1]] * (1 + sum(x[i] / x[i - 1] - 1 for x in L) / len(L))
        E, held, q, u, c, prev, out = 1.0, None, 0, 0, 0, 0, []
        for i, d in enumerate(ds):
            f = self.R[d]["c"]
            if held:
                px = f[held][0] if d < self.exp[held] else f[held][1]
                c = c * self.cash[d] / self.cash[ds[i - 1]] - q * (px - prev)
                prev, E = px, u * g[d] + c
            t = pick(p, f, self.exp, self.nd[d], kind)
            if t and t in f and f[t][0] and t != held:
                E -= abs(E * w - u * g[d]) * 1e-3 + E * w * 2 * (FEE + SLIP)
                u, held, prev = E * w / g[d], t, f[t][0]
                c, q = E - u * g[d], E * w / prev
            out.append(E)
        return ds, out

    def pair(self, a, ka, b, kb, start):
        """Long a, short b, each worth the account, kept equal daily."""
        da, x = self.roll(a, ka, 1, start, 0)
        db, y = self.roll(b, kb, -1, start, 0)
        X, Y = dict(zip(da, x)), dict(zip(db, y))
        ds = [d for d in da if d in Y]
        o = [1.0]
        for u, v in zip(ds, ds[1:]):
            o.append(o[-1] * (1 + X[v] / X[u] - 1 + Y[v] / Y[u] - 1 + .7 * (self.cash[v] / self.cash[u] - 1)))
        return ds, o

    def option(self, p, sell=(), buy=(), fut=True, a="2022-07-22"):
        """The front future with options of the same value and expiry, chosen anew at each roll and held to the next."""
        ds = [d for d in self.days(p, a)]
        while ds and p not in self.R[ds[0]].get("r", {}):
            ds.pop(0)
        E, held, q, prev, L, out, log = 1.0, None, 0, 0, [], [], []
        for i, d in enumerate(ds):
            f, o = self.R[d]["c"], self.R[d].get("o", {})
            if held:
                px = f[held][0] if d < self.exp[held] else f[held][1]
                g = q * (px - prev) if fut else 0
                prev = px
                for x in L:
                    v = o[x[0]][1] if x[0] in o and o[x[0]][1] is not None else x[2]
                    g += x[1] * q * (v - x[2])
                    x[2] = v
                E += g + E * .7 * (self.cash[d] / self.cash[ds[i - 1]] - 1)
            r = self.R[d].get("r", {}).get(p)
            t = pick(p, f, self.exp, self.nd[d], "m1")
            if r and t in f and t != held:
                if held and fut:
                    E -= q * prev * (FEE + SLIP)
                E -= sum(q * x[2] * OSLIP for x in L)
                held, prev, S = t, f[t][0], self.spot(p, d)
                q = E / (prev if fut else S)
                if fut:
                    E -= E * (FEE + SLIP)
                L = []
                for s, ks in ((-1, sell), (1, buy)):
                    for k in ks:
                        v = o[r[k]][0]
                        L.append([r[k], s, v])
                        E -= q * (v * OSLIP + .15)
                        log.append((d, r[k], v, S))
            out.append(E)
        return ds, out, log


def stat(ds, v):
    """Yearly return, worst fall and total, in percent."""
    y = (dt.date.fromisoformat(ds[-1]) - dt.date.fromisoformat(ds[0])).days / 365.25
    top = low = 0
    for x in v:
        top = max(top, x)
        low = min(low, x / top - 1)
    return ((v[-1] / v[0]) ** (1 / y) - 1) * 100, low * 100, (v[-1] / v[0] - 1) * 100


def years(ds, v):
    o, p = {}, v[0]
    for i, d in enumerate(ds):
        if i + 1 == len(ds) or ds[i + 1][:4] != d[:4]:
            o[d[:4]], p = (v[i] / p - 1) * 100, v[i]
    return o


if __name__ == "__main__":
    update() if len(sys.argv) < 2 else hedge(True)
