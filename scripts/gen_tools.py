"""The four calculators under /calculator/ and /zh/calculator/.

    python scripts/gen_tools.py                       # fetch data, write 12 pages
    TOOLS_CACHE=tools.pkl python scripts/gen_tools.py # reuse / save a local download

Data (tools_data.py): real monthly total returns for eight assets, US CPI,
World Bank PPP and exchange rates. The calculators are written by portfolio_page.py and
calc_pages.py (shared pieces in calc_kit.py), the /calculator/ index by tools_hub.py; their
scripts and styles are in assets/zx.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_tools"]
import tools_data as td  # noqa: E402
import zx_ui  # noqa: E402
import calc_pages  # noqa: E402
import cashflow_page  # noqa: E402
import tools_hub  # noqa: E402
import portfolio_page  # noqa: E402
sys.argv = _argv
g = zx_ui.g

PRESETS = [
    ("全仓标普500", "All S&P 500", {"spx": 100}),
    ("经典股债 60/40", "Classic 60/40", {"spx": 60, "bond": 40}),
    ("三基金", "Three-fund", {"spx": 50, "intl": 30, "bond": 20}),
    ("全天候（简化）", "All-weather (simple)", {"spx": 30, "bond": 55, "gold": 15}),
    ("永久组合", "Permanent portfolio", {"spx": 25, "bond": 25, "gold": 25, "cash": 25}),
    ("科技成长", "Tech growth", {"ndx": 70, "bond": 30}),
    ("中美港均衡", "US · China · HK", {"spx": 40, "csi": 20, "hsi": 20, "bond": 20}),
]
QUICK = ["CHN", "HKG", "MAC", "USA", "JPN", "KOR", "SGP", "MYS", "THA", "GBR", "DEU", "FRA", "CHE", "AUS", "NZL", "CAN", "ARE"]

TOOLS = [("compound.html", "复利计算器", "Compound interest"), ("portfolio.html", "投资组合回测", "Portfolio backtest"),
         ("fire.html", "FIRE 计算器", "FIRE calculator"), ("fire-cashflow.html", "FIRE 现金流", "FIRE cash flow"), ("cost-of-living.html", "生活成本比较", "Cost of living")]


def ym(p):
    return f"{p.year}-{p.month:02d}"


def payload(d):
    r = {k: [ym(s.index[0]), [round(float(x) * 100, 3) for x in s.values]] for k, s in d["rets"].items()}
    r["cpi"] = [ym(d["cpi"].index[0]), [round(float(x) * 100, 4) for x in d["cpi"].values]]
    return r


def tool_page(lang, d, R, f):
    if f == "compound.html":
        return calc_pages.compound(lang)
    if f == "fire.html":
        return calc_pages.fire(lang, R)
    if f == "fire-cashflow.html":
        return cashflow_page.page(lang)
    if f == "cost-of-living.html":
        return calc_pages.living(lang, d["countries"], QUICK)
    return portfolio_page.page(lang, R, td.ASSETS, PRESETS)


def main():
    g.OUT = ROOT
    d = td.load()
    if len(d["countries"]) < 40 or len(d["rets"]["spx"]) < 400:
        sys.exit("data looks incomplete; keeping the old pages")
    R = payload(d)
    made = []
    for lang in ("zh", "en"):
        made.append(tools_hub.page(lang, d, R))
        for t in TOOLS:
            made.append(tool_page(lang, d, R, t[0]))
    print("wrote", len(made), "pages:", ", ".join(made))


if __name__ == "__main__":
    main()
