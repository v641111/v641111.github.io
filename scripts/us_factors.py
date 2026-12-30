# -*- coding: utf-8 -*-
"""The figures behind the US stock screens, one dict per stock (used by gen_us_screens.py).

Prices, valuation and quarterly results come from data/us_stocks.json and data/us_quarters.json, which gen_us_stocks.py
keeps. What those lack is read here and kept in data/us_cash.json: operating cash, capital spending, buybacks and share
counts from SEC filings, checked against Yahoo's cash flow statement; debt and cash from Yahoo; and for how many years the dividend has gone up. A company is read
again when it has reported a new quarter, or after a week.
"""
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import statistics
import zlib

import gen_us_stocks as us
import sec_quarters as sq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "data", "us_cash.json")
D = dt.date.fromisoformat
TWIN = {"GOOG", "FOX", "NWS"}                       # the second share class of a company already in the pool
NOFCF = {"Financials", "Real Estate", "Utilities"}  # free cash flow says little about these
YEAR = {"cfo": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
        "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets", "PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssets",
                  "PaymentsForCapitalImprovements", "PaymentsToAcquireOtherPropertyPlantAndEquipment", "PaymentsToAcquireOtherProductiveAssets"],
        "buy": ["PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity"]}


def year_to(F, tag):
    """(four quarters to the latest report, its last day) of a flow: the last full year, plus this year so far, minus the
    same stretch a year earlier. Cash flow statements are only filed from the start of the year, so this is exact."""
    P = {}
    for e in F.get(tag, {}).get("units", {}).get("USD", []):
        if "start" in e and e["form"].startswith(("10-Q", "10-K")):
            k = (e["start"], e["end"])
            if k not in P or e["filed"] > P[k][1]:
                P[k] = (e["val"], e["filed"])
    if not P:
        return None, ""
    days = lambda a, b: (D(b) - D(a)).days  # noqa: E731
    end = max(k[1] for k in P)
    start, v = min((k[0], x[0]) for k, x in P.items() if k[1] == end)
    if days(start, end) >= 350:
        return v, end
    full = [x[0] for k, x in P.items() if days(*k) >= 350 and abs(days(k[1], start)) <= 8]
    ago = [x[0] for k, x in P.items() if abs(days(k[0], start) - 365) <= 8 and abs(days(k[1], end) - 365) <= 8]
    return (full[0] + v - ago[0], end) if full and ago else (None, "")


def filings(F, splits, today):
    """Cash flows over four quarters in millions, and the change in diluted shares over one and three years in today's shares."""
    recent, out = (today - dt.timedelta(days=200)).isoformat(), {}
    for k, tags in YEAR.items():
        got = [x for x in (year_to(F, t) for t in tags) if x[0] is not None and x[1] > recent]
        if got:
            out[k] = round(max(got, key=lambda x: (x[1], x[0]))[0] / 1e6, 1)
    for tag in sq.SH:
        sh = {}
        for e in F.get(tag, {}).get("units", {}).get("shares", []):
            if "start" in e and 70 <= (D(e["end"]) - D(e["start"])).days <= 125 and e["val"] > 0:
                f = math.prod(r for d, r in splits if d > e["filed"])
                if e["end"] not in sh or e["filed"] > sh[e["end"]][1]:
                    sh[e["end"]] = (e["val"] * f, e["filed"])
        if not sh or max(sh) < recent:
            continue
        end = max(sh)
        for y in (1, 3):
            b = min(sh, key=lambda d: abs((D(end) - D(d)).days - 365 * y))
            c = (sh[end][0] / sh[b][0] - 1) * 100
            if abs((D(end) - D(b)).days - 365 * y) <= 12 and abs(c) < 60:      # beyond that it is a merger or a change of units
                out[f"sh{y}"] = round(c, 2)
        break
    return out


def streak(pay, today):
    """Full calendar years in a row in which more was paid per share than the year before; 0 after a cut this year."""
    yr, by = {}, {}
    for m, v in pay:
        yr[int(m[:4])] = yr.get(int(m[:4]), 0) + v
        by.setdefault(int(m[:4]), []).append(v)
    y, n = today.year - 1, 0
    if by.get(y) and by.get(y + 1) and statistics.median(by[y + 1]) < statistics.median(by[y]) * .98:
        return 0
    if not by.get(y + 1) and today.month > 6:
        return 0
    while yr.get(y) and yr.get(y - 1) and yr[y] > yr[y - 1] * 1.0005:
        n, y = n + 1, y - 1
    return n


def kept(uni, qtr, splits, today, log=print):
    """data/us_cash.json, with the companies due read again."""
    import yfinance as yf
    old = json.load(open(FILE, encoding="utf-8")) if os.path.exists(FILE) else {"t": {}, "div": {}, "div_day": ""}
    K, day = old["t"], today.isoformat()

    def due(t):
        o = K.get(t)
        q = (qtr.get(t, {}).get("q") or [[""]])[-1][0]
        return not o or o.get("q") != q or (today - D(o["d"])).days >= 7 + zlib.crc32(t.encode()) % 4
    todo = [u for u in uni if due(u["t"])]

    def one(u):
        t, r = u["t"], {}
        if u.get("cik"):
            F = sq.fetch(u["cik"])
            if F is None:
                return t, None
            if t in sq.BEFORE:
                for tag, x in (sq.fetch(sq.BEFORE[t]) or {}).items():
                    for un, rows in x["units"].items():
                        F.setdefault(tag, {"units": {}})["units"].setdefault(un, []).extend(rows)
            r = filings(F, splits.get(t, []), today)
        # Oil producers, airlines and software companies book part of their capital spending, and some their buybacks, under
        # tags of their own, which left EOG with $0.5bn instead of $6.7bn. Yahoo's statement gathers them all but can be a
        # quarter late, so the larger of the two counts. Yahoo adds redeemed preferred shares to a bank's buybacks: not used there.
        try:
            y = yf.Ticker(us.yahoo(t))
            i = y.info or {}
            if i.get("financialCurrency") == "USD":
                r.update({k: round(i[f] / 1e6) for k, f in (("debt", "totalDebt"), ("cash", "totalCash")) if i.get(f) is not None})
                c = y.ttm_cashflow
                for k, f, sign in (("cfo", "Operating Cash Flow", 1), ("capex", "Capital Expenditure", -1), ("buy", "Repurchase Of Capital Stock", -1)):
                    v = float(c.loc[f].iloc[0]) * sign / 1e6 if f in c.index else None
                    if v is None or v != v or k == "buy" and i.get("sector") == "Financial Services":
                        continue
                    r[k] = round(r.get(k, v) if k == "cfo" else max(r.get(k, 0), v), 1)
        except Exception:  # noqa: BLE001
            r = {**{k: v for k, v in K.get(t, {}).items() if k not in ("q", "d")}, **r}
            r.update({k: max(r[k], K[t][k]) for k in ("capex", "buy") if k in r and k in K.get(t, {})})
        return t, dict(r, q=(qtr.get(t, {}).get("q") or [[""]])[-1][0], d=day)
    bad = 0
    with cf.ThreadPoolExecutor(5) as ex:
        for t, r in ex.map(one, todo):
            if r:
                K[t] = r
            else:
                bad += 1
    if not old["div_day"] or (today - D(old["div_day"])).days >= 7 or D(old["div_day"]).year != today.year:
        syms, got = [us.yahoo(u["t"]) for u in uni], {}
        for i in range(0, len(syms), 150):
            df = yf.download(syms[i:i + 150], period="max", interval="1mo", auto_adjust=False, actions=True, progress=False, group_by="ticker")
            for s, u in zip(syms[i:i + 150], uni[i:i + 150]):
                try:
                    p = df[s]["Dividends"].dropna()
                except KeyError:
                    continue
                got[u["t"]] = streak([(k.strftime("%Y-%m"), float(v)) for k, v in p.items() if v], today)
        if len(got) > .8 * len(uni):
            old.update(div=got, div_day=day)
    old["t"] = {u["t"]: K[u["t"]] for u in uni if u["t"] in K}
    json.dump(old, open(FILE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log(f"cash flows read for {len(todo)} companies, {bad} failed; dividends as of {old['div_day']}")
    return old


def _r(v, n=2):
    return None if v is None else round(v, n)


def factors(d, qtr, K, px):
    """px: {ticker: (days, adjusted closes, closes)}, about two years of them."""
    out = []
    for r in d["rows"] + d["more"]:
        t, i = r["t"], d["info"].get(r["t"]) or {}
        if t in TWIN or t not in px or not i.get("marketCap"):
            continue
        a, c = px[t][1:]
        k, q = K["t"].get(t, {}), qtr.get(t, {}).get("q") or []
        mc = i["marketCap"] / 1e6
        x = dict(c=t, zh=r["zh"], en=r["en"], sec=r["sec"], mc=round(mc), pe=_r(r.get("pe")), fpe=_r(r.get("fpe")), dy=_r(r.get("dy") or 0), pep=_r(r.get("pep"), 1),
                 roe=_r(i["returnOnEquity"] * 100, 1) if i.get("returnOnEquity") is not None else None, de=_r(i.get("debtToEquity"), 1),
                 soft=int((i.get("industry") or "").startswith("Software")), r1y=_r(r.get("r1y"), 1), yrs=K["div"].get(t, 0))
        for f in ("pe", "fpe"):
            if (x[f] or 0) <= 0:
                x[f] = None
        rev = [v[1] for v in q]
        ni = [v[2] for v in q]
        four = lambda v, n: sum(v[len(v) - 4 * n - 4:len(v) - 4 * n]) if len(v) >= 4 * n + 4 else None  # noqa: E731
        r0, r1, r3, n0, n1, n3 = (four(v, y) for v in (rev, ni) for y in (0, 1, 3))
        x["rg"] = _r((r0 / r1 - 1) * 100, 1) if r1 and r1 > 0 else None
        x["rg3"] = _r(((r0 / r3) ** (1 / 3) - 1) * 100, 1) if r3 and r3 > 0 and r0 > 0 else None
        x["ng"] = _r((n0 / n1 - 1) * 100, 1) if n1 and n1 > 0 else None
        x["ng3"] = _r(((n0 / n3) ** (1 / 3) - 1) * 100, 1) if n3 and n3 > 0 and n0 > 0 else None
        x["nm"] = _r(n0 / r0 * 100, 1) if r0 and r0 > 0 else None
        x["win"] = sum(v > 0 for v in ni[-12:]) if len(ni) >= 12 else None
        fcf = k["cfo"] - k["capex"] if "cfo" in k and "capex" in k and r["sec"] not in NOFCF else None
        x["fm"] = _r(fcf / r0 * 100, 1) if fcf is not None and r0 and r0 > 0 else None
        ev = mc + k["debt"] - k["cash"] if "debt" in k and "cash" in k else None
        x["fy"] = _r(fcf / ev * 100, 1) if fcf is not None and ev and ev > .2 * mc else None
        x["fn"] = _r(fcf / n0, 2) if fcf is not None and n0 and n0 > 0 else None         # free cash per dollar of profit
        x["sh1"], x["sh3"] = k.get("sh1"), k.get("sh3")
        own = fcf if fcf is not None else n0
        x["by"] = _r(k["buy"] / mc * 100, 1) if k.get("buy") is not None else None
        x["bo"] = _r(k["buy"] / own * 100, 0) if k.get("buy") is not None and own and own > 0 else None   # buybacks as a share of what it earned
        x["payout"] = _r(x["dy"] * x["pe"], 0) if x["pe"] and x["dy"] else None
        if len(a) >= 253:
            x["mom"], x["hi"], x["ma"] = _r((a[-22] / a[-253] - 1) * 100, 1), _r((c[-1] / max(c[-252:]) - 1) * 100, 1), _r((c[-1] / (sum(c[-200:]) / 200) - 1) * 100, 1)
        else:
            x["mom"] = x["hi"] = x["ma"] = None
        out.append(x)
    return out
