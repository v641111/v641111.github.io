# -*- coding: utf-8 -*-
"""Numbers behind /industry/rare-earths/, written to data/rare_earths.json.

    python scripts/update_rare_earths.py              # everything
    python scripts/update_rare_earths.py stocks cn    # only these parts

stocks  companies along the chain, Yahoo Finance, and a weekly line for four of them
cn      quarterly results of the Shanghai and Shenzhen companies, Eastmoney
A part that fails keeps the figures of the last run. Output, prices, export figures, MP's and Lynas's accounts and the
rules are in content/rare_earths.json, by hand.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
OUT = os.path.join(ROOT, "data", "rare_earths.json")
C = json.load(open(os.path.join(ROOT, "content", "rare_earths.json"), encoding="utf-8"))
LINE = ("MP", "LYC.AX", "600111.SS", "REMX")


def stocks(old):
    import update_power as up
    import yfinance as yf
    up.C = C
    st = up.stocks(old)
    fx = {"CNY": 1 / float(yf.Ticker("CNY=X").fast_info["lastPrice"])}
    for c in ("AUD", "CAD"):                                             # update_power.py knows neither and takes them for US dollars
        fx[c] = float(yf.Ticker(c + "USD=X").fast_info["lastPrice"])
        assert .4 < fx[c] < 1.2, (c, fx[c])
    for t, r in st["rows"].items():
        if r["cur"] in ("AUD", "CAD") and r["cap"]:
            was = (old or {}).get("rows", {}).get(t, {}).get("cap")
            r["cap"] = was if r["cap"] == was else round(r["cap"] * fx[r["cur"]], 1)
    i = next(k for k, d in enumerate(st["x"]) if d[:4] >= "2025")        # from the start of 2025, before the first licences
    return dict(rows=st["rows"], day=st["day"], fx={k: round(v, 5) for k, v in fx.items()}, x=st["x"][i:], line={t: st["week"][t][i:] for t in LINE if t in st["week"]})


def cn(old):
    """Cumulative accounts of each quarter turned into single quarters: revenue, profit, year on year, gross margin."""
    R = dict((old or {}).get("rows", {}))
    for code, *_ in C["cn"]:
        q = urllib.parse.urlencode(dict(reportName="RPT_LICO_FN_CPD", columns="ALL", filter=f'(SECURITY_CODE="{code}")', pageSize=14, pageNumber=1, sortColumns="REPORTDATE", sortTypes=-1))
        try:
            u = urllib.request.Request("https://datacenter-web.eastmoney.com/api/data/v1/get?" + q, headers={"User-Agent": "Mozilla/5.0"})
            L = {r["REPORTDATE"][:10]: r for r in json.load(urllib.request.urlopen(u, timeout=30))["result"]["data"]}
        except Exception as e:  # noqa: BLE001
            print("  results", code, repr(e)[:90])
            continue
        out = []
        for d in sorted(L):
            r, m = L[d], int(d[5:7])
            pv = {6: "03-31", 9: "06-30", 12: "09-30"}.get(m)
            b = L.get(f"{d[:4]}-{pv}") if pv else None
            if pv and not b:
                continue
            f = lambda k: round((r[k] - (b[k] if b else 0)) / 1e8, 3) if r.get(k) is not None and (not b or b.get(k) is not None) else None  # noqa: B023, E731
            out.append([d[:7], f("TOTAL_OPERATE_INCOME"), f("PARENT_NETPROFIT"), r["TOTAL_OPERATE_INCOME"] / 1e8, r["PARENT_NETPROFIT"] / 1e8, r.get("YSTZ"), r.get("SJLTZ"), r.get("XSMLL")])
        if out:
            R[code] = [[v if not isinstance(v, float) else round(v, 3) for v in r] for r in out[-9:]]
        time.sleep(.4)
    assert len(R) >= len(C["cn"]) - 2, len(R)
    return dict(rows=R, day=max(r[-1][0] for r in R.values()))


def main():
    D = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for f in (stocks, cn):
        if sys.argv[1:] and f.__name__ not in sys.argv[1:]:
            continue
        try:
            D[f.__name__] = f(D.get(f.__name__))
            print("ok", f.__name__)
        except Exception as e:  # noqa: BLE001
            print("kept the last", f.__name__, repr(e)[:200])
    json.dump(D, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
