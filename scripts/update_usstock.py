"""Prefetch quotes and daily history for the /us-stock/ technical screens.

The screens used to call Financial Modeling Prep from the visitor's browser,
which meant shipping the API key inside every page. This script pulls the same
data from Yahoo Finance once a day in Actions and writes one static file,
us-stock/data.json, that all 16 pages (en + zh) read. No key anywhere.

Layout is columnar to keep the file small:
  {"asof": "...", "quotes": {SYM: {symbol, name, price, changesPercentage, volume}},
   "hist": {SYM: {"d": [dates], "o": [...], "h": [...], "l": [...], "c": [...], "v": [...]}}}
"""
import datetime
import json
import os
import sys

import yfinance as yf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "us-stock", "data.json")

NAMES = {
    "AAPL": "Apple", "MSFT": "Microsoft", "GOOGL": "Alphabet", "AMZN": "Amazon",
    "META": "Meta Platforms", "NVDA": "NVIDIA", "TSLA": "Tesla", "JPM": "JPMorgan Chase",
    "JNJ": "Johnson & Johnson", "V": "Visa", "PG": "Procter & Gamble",
    "UNH": "UnitedHealth", "HD": "Home Depot", "MA": "Mastercard", "DIS": "Disney",
    "BAC": "Bank of America", "NFLX": "Netflix", "ADBE": "Adobe", "CRM": "Salesforce",
    "AMD": "AMD", "INTC": "Intel", "QCOM": "Qualcomm", "COST": "Costco",
    "PEP": "PepsiCo", "CSCO": "Cisco", "AVGO": "Broadcom", "KO": "Coca-Cola",
    "PFE": "Pfizer", "MRK": "Merck", "ABT": "Abbott", "ORCL": "Oracle",
    "WMT": "Walmart", "XOM": "Exxon Mobil", "CVX": "Chevron", "LLY": "Eli Lilly",
    "TMO": "Thermo Fisher", "LOW": "Lowe's", "NKE": "Nike", "SBUX": "Starbucks",
    "GS": "Goldman Sachs", "MS": "Morgan Stanley", "BA": "Boeing",
    "CAT": "Caterpillar", "IBM": "IBM", "GE": "GE Aerospace", "PYPL": "PayPal",
    "NOW": "ServiceNow", "UBER": "Uber", "XYZ": "Block", "COIN": "Coinbase",
}
SYMS = list(NAMES)


def main():
    df = yf.download(SYMS, period="15mo", interval="1d", group_by="ticker",
                     auto_adjust=False, progress=False, threads=True)
    quotes, hist = {}, {}
    for s in SYMS:
        try:
            t = df[s].dropna(subset=["Close"])
        except KeyError:
            continue
        if len(t) < 30:
            continue
        t = t.tail(260)  # SMA200 needs 200; a little slack for the cross screens
        r = lambda col: [round(float(x), 2) for x in t[col]]
        hist[s] = {
            "d": [d.strftime("%Y-%m-%d") for d in t.index],
            "o": r("Open"), "h": r("High"), "l": r("Low"), "c": r("Close"),
            "v": [int(x) for x in t["Volume"]],
        }
        c, p = float(t["Close"].iloc[-1]), float(t["Close"].iloc[-2])
        quotes[s] = {"symbol": s, "name": NAMES[s], "price": round(c, 2),
                     "changesPercentage": round((c / p - 1) * 100, 2),
                     "volume": int(t["Volume"].iloc[-1])}
    if len(quotes) < 40:
        sys.exit(f"only {len(quotes)} symbols came back; keeping the old file")
    last = max(h["d"][-1] for h in hist.values())
    out = {"asof": last,
           "fetched_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "source": "Yahoo Finance", "quotes": quotes, "hist": hist}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"wrote {OUT}: {len(quotes)} symbols, as of {last}, {os.path.getsize(OUT)//1024} KB")


if __name__ == "__main__":
    main()
