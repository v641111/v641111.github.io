#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Refresh valuation metrics for the /valuation/ dashboard.

Writes valuation/data.json. Run standalone to refresh everything, or pass a
sector key/label substring to refresh just that sector (other sectors keep
their previous values, so a partial run never wipes the file).

    python scripts/update_valuation.py
    python scripts/update_valuation.py semi
"""
import json
import os
import sys
import time
import datetime
from concurrent.futures import ThreadPoolExecutor

import yfinance as yf

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "valuation", "data.json")

# (key, English label, Chinese label, tickers)
SECTORS = [
    ("tech", "Software & Internet", "科技·软件互联网", [
        "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NFLX", "ORCL", "CRM",
        "ADBE", "NOW", "INTU", "PLTR", "SNOW", "DDOG", "MDB", "PANW",
        "CRWD", "SHOP", "UBER", "SPOT", "ABNB", "APP", "TTD", "WDAY",
    ]),
    ("semi", "Semis & Hardware", "半导体·硬件", [
        "NVDA", "AVGO", "AMD", "TSM", "ASML", "QCOM", "TXN", "MU",
        "ARM", "INTC", "AMAT", "LRCX", "KLAC", "ADI", "MRVL", "NXPI",
        "ON", "SNDK", "DELL", "SMCI",
    ]),
    ("fin", "Financials & Payments", "金融·支付", [
        "BRK-B", "JPM", "BAC", "WFC", "GS", "MS", "C", "SCHW",
        "BLK", "V", "MA", "AXP", "PYPL", "COIN",
    ]),
    ("health", "Healthcare", "医疗健康", [
        "LLY", "JNJ", "UNH", "ABBV", "MRK", "PFE", "TMO", "ABT",
        "AMGN", "DHR", "ISRG", "VRTX", "GILD", "REGN",
    ]),
    ("consumer", "Consumer", "消费", [
        "WMT", "COST", "PG", "KO", "PEP", "MCD", "NKE", "SBUX",
        "HD", "LOW", "TGT", "TJX", "MO", "MDLZ", "CMG", "LULU",
    ]),
    ("energy", "Energy & Utilities", "能源·公用事业", [
        "XOM", "CVX", "COP", "SLB", "EOG", "PSX", "OXY", "KMI",
        "NEE", "DUK", "SO", "D", "VST", "BE",
    ]),
    ("industrial", "Industrials & Materials", "工业·材料", [
        "CAT", "DE", "HON", "GE", "BA", "LMT", "RTX", "UNP",
        "UPS", "MMM", "ETN", "EMR", "LIN", "FCX",
    ]),
    ("media", "Telecom & Media", "通信·媒体", [
        "DIS", "CMCSA", "T", "VZ", "TMUS", "WBD", "EA", "RBLX",
        "LYV", "FOXA", "NYT", "OMC",
    ]),
    ("reit", "Real Estate & REITs", "房地产·REITs", [
        "PLD", "AMT", "EQIX", "SPG", "O", "WELL", "DLR", "PSA",
        "CCI", "VICI",
    ]),
]

WATCHLIST = ["SNDK", "INTC", "AMD", "ARM", "META", "AAPL", "PYPL", "WMT", "BE"]


def num(v):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    return round(f, 4)


def pct(v):
    f = num(v)
    return None if f is None else round(f * 100, 2)


def div_yield(info):
    """yfinance flips dividendYield between 0.025 and 2.5 across versions."""
    f = num(info.get("trailingAnnualDividendYield"))
    if f is not None and f > 0:
        return round(f * 100, 2)
    raw = num(info.get("dividendYield"))
    if raw is None or raw == 0:
        return 0.0
    return round(raw if raw > 1 else raw * 100, 2)


def peg(info):
    p = num(info.get("trailingPegRatio")) or num(info.get("pegRatio"))
    if p is not None and 0 < p < 30:
        return p
    fpe = num(info.get("forwardPE"))
    g = num(info.get("earningsGrowth")) or num(info.get("earningsQuarterlyGrowth"))
    # >150% growth is a loss-to-profit swing or a low base; the PEG it produces
    # rounds toward zero and has no comparative meaning.
    if fpe and fpe > 0 and g and 0.01 < g <= 1.5:
        v = round(fpe / (g * 100), 2)
        return v if v >= 0.05 else None
    return None


def book(info):
    """Yahoo's book value per share is wrong for some ADRs (hundreds of x)."""
    v = num(info.get("priceToBook"))
    if v is None or abs(v) > 500:
        return None
    return v


def nd_ebitda(info):
    debt = num(info.get("totalDebt"))
    cash = num(info.get("totalCash")) or 0
    ebitda = num(info.get("ebitda"))
    if debt is None or not ebitda or ebitda <= 0:
        return None
    return round((debt - cash) / ebitda, 2)


def leverage(tk):
    """Total liabilities / total assets. debtToEquity is missing for banks and
    for companies buybacks have pushed to negative equity, so compute it."""
    try:
        bs = tk.quarterly_balance_sheet
        if bs is None or bs.empty:
            bs = tk.balance_sheet
        if bs is None or bs.empty:
            return None
        col = bs.iloc[:, 0]

        def pick(*names):
            for n in names:
                if n in col.index:
                    v = col[n]
                    if v == v and v is not None:
                        return float(v)
            return None

        assets = pick("Total Assets")
        liab = pick("Total Liabilities Net Minority Interest", "Total Liabilities")
        if liab is None:
            eq = pick("Stockholders Equity", "Total Equity Gross Minority Interest")
            if assets is not None and eq is not None:
                liab = assets - eq
        if not assets or liab is None or assets <= 0:
            return None
        return round(liab / assets * 100, 1)
    except Exception:  # noqa: BLE001
        return None


def fetch(ticker):
    last_err = None
    for attempt in range(3):
        try:
            tk = yf.Ticker(ticker)
            info = tk.info or {}
            if not info.get("shortName") and not info.get("longName"):
                raise ValueError("empty info")
            return {
                "t": ticker,
                "name": info.get("shortName") or info.get("longName") or ticker,
                "industry": info.get("industry") or "",
                "price": num(info.get("currentPrice") or info.get("regularMarketPrice")),
                "chg": num(info.get("regularMarketChangePercent")),
                "mcap": num(info.get("marketCap")),
                "pe": num(info.get("trailingPE")),
                "fpe": num(info.get("forwardPE")),
                "peg": peg(info),
                "pb": book(info),
                "ps": num(info.get("priceToSalesTrailing12Months")),
                "evebitda": num(info.get("enterpriseToEbitda")),
                "roe": pct(info.get("returnOnEquity")),
                "roa": pct(info.get("returnOnAssets")),
                "margin": pct(info.get("profitMargins")),
                "gmargin": pct(info.get("grossMargins")),
                "rev_g": pct(info.get("revenueGrowth")),
                "eps_g": pct(info.get("earningsGrowth")),
                "dy": div_yield(info),
                "payout": pct(info.get("payoutRatio")),
                "lev": leverage(tk),
                "de": num(info.get("debtToEquity")),
                "nd": nd_ebitda(info),
                "cr": num(info.get("currentRatio")),
                "beta": num(info.get("beta")),
                "w52h": num(info.get("fiftyTwoWeekHigh")),
                "w52l": num(info.get("fiftyTwoWeekLow")),
                "target": num(info.get("targetMeanPrice")),
            }
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.2 * (attempt + 1))
    print(f"  [FAIL] {ticker}: {last_err}", flush=True)
    return {"t": ticker, "name": ticker, "err": str(last_err)[:120]}


def load_existing():
    try:
        with open(OUT, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def main():
    keyword = sys.argv[1] if len(sys.argv) > 1 else None
    groups = [g for g in SECTORS
              if not keyword or keyword in (g[0], g[1]) or keyword in g[2] or keyword == g[0]]
    if not groups:
        print("no sector matched " + repr(keyword))
        return 1

    old = {s["key"]: s for s in load_existing().get("sectors", [])}
    fresh, failed = {}, 0

    for key, en, zh, tickers in groups:
        print(f"[{en}] {len(tickers)} tickers ...", flush=True)
        with ThreadPoolExecutor(max_workers=6) as ex:
            rows = list(ex.map(fetch, tickers))
        bad = sum(1 for r in rows if "err" in r)
        failed += bad
        print(f"  -> ok {len(tickers) - bad}/{len(tickers)}", flush=True)
        # A ticker that failed this run keeps its previous values rather than
        # blanking a whole row on the live page.
        if key in old:
            prev = {r["t"]: r for r in old[key]["rows"] if "err" not in r}
            rows = [prev[r["t"]] if "err" in r and r["t"] in prev else r for r in rows]
        fresh[key] = {"key": key, "en": en, "zh": zh, "rows": rows}

    sectors = []
    for key, en, zh, _ in SECTORS:
        if key in fresh:
            sectors.append(fresh[key])
        elif key in old:
            sectors.append(old[key])

    data = {
        "updated": datetime.datetime.now(datetime.timezone.utc)
                           .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "watchlist": WATCHLIST,
        "sectors": sectors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    total = sum(len(s["rows"]) for s in sectors)
    print(f"\nwrote {OUT}  {total} tickers, {failed} failed, {data['updated']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
