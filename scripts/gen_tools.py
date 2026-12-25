"""The four calculators under /calculator/ and /zh/calculator/.

    python scripts/gen_tools.py                       # fetch data, write 10 pages
    TOOLS_CACHE=tools.pkl python scripts/gen_tools.py # reuse / save a local download

Data (tools_data.py): real monthly total returns for eight assets, US CPI,
World Bank PPP and exchange rates. The calculators are written by portfolio_page.py and
calc_pages.py (shared pieces in calc_kit.py), the /calculator/ index by tools_hub.py; their
scripts and styles are in assets/zx. The header pieces below, with the older tools_ui.py
styles, are for gen_fire_cities.py and gen_options_edu.py.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_tools"]
import gen_home as gh  # noqa: E402
import tools_data as td  # noqa: E402
import tools_ui as ui  # noqa: E402
import calc_pages  # noqa: E402
import tools_hub  # noqa: E402
import portfolio_page  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc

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
         ("fire.html", "FIRE 计算器", "FIRE calculator"), ("cost-of-living.html", "生活成本比较", "Cost of living")]

# pages built by their own generators but listed with the calculators
EXTRA = [("fire-cities/", "FIRE 城市榜", "FIRE city ranking"), ("options/", "期权教学", "Options strategies"), ("freedom.html", "财富自由计算器", "Money runway")]


def T(zh, a, b):
    return a if zh else b


def ym(p):
    return f"{p.year}-{p.month:02d}"


def payload(d):
    r = {k: [ym(s.index[0]), [round(float(x) * 100, 3) for x in s.values]] for k, s in d["rets"].items()}
    r["cpi"] = [ym(d["cpi"].index[0]), [round(float(x) * 100, 4) for x in d["cpi"].values]]
    return r


def tnav(cur, zh, p):
    a = [f'<a href="{p}/calculator/" class="{"on" if cur == "index.html" else ""}">{T(zh, "全部工具", "All tools")}</a>']
    for f, z, e in TOOLS + EXTRA:
        a.append(f'<a href="{p}/calculator/{f}" class="{"on" if f == cur else ""}">{z if zh else e}</a>')
    a.append(f'<a href="{p}/cards/" class="">{T(zh, "信用卡", "Credit cards")}</a>')
    return '<nav class="tnav">' + "".join(a) + "</nav>"


def header(zh, p, title, lede, metaline, crumb=True):
    bc = f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> '
    bc += (f'<a href="{p}/calculator/">{T(zh, "工具", "Tools")}</a> <span>/</span> <span style="color:var(--t)">{esc(title)}</span>'
           if crumb else f'<span style="color:var(--t)">{T(zh, "工具", "Tools")}</span>')
    return (f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div><h1>{esc(title)}</h1>'
            f'<p>{esc(lede)}</p><div class="meta">{metaline}</div></header>')


def disc(zh):
    return ('<p class="tdisc">' + T(zh, "本页计算只用于学习和规划参考，不构成投资建议。历史收益不代表未来，实际结果会受税费、汇率和个人情况影响。",
                                     "For learning and planning only, not investment advice. Past returns do not predict future ones; tax, fees, currency and your own situation will change the outcome.") + "</p>")


def shell(lang, title, desc, path):
    h = gh.shell(lang, title, desc[:155], path, "/calculator/")
    return h.replace("</head>", f"<style>{ui.CSS}</style></head>") + '<div class="hx zt">'


def tool_page(lang, d, R, f):
    if f == "compound.html":
        return calc_pages.compound(lang)
    if f == "fire.html":
        return calc_pages.fire(lang, R)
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
