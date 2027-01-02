"""Sitemap entries generate_site.gen_sitemap() does not know about, and a check for gaps.

    python scripts/sitemap_extra.py     # add what is missing, date every page, then list anything left out

gen_home.py calls add() after rebuilding sitemap.xml, so pages listed here
survive the daily rebuild. generate_site.py is part of every stock page's
fingerprint: editing it rewrites them all, so new pages go here instead.

<lastmod> is the day a page's own words or figures last changed, kept with a hash of them
in data/sitemap_dates.json. A new menu, footer or file version leaves the date alone:
search engines stop trusting dates that move for nothing.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://zxcapitalgroup.com"
FILE = os.path.join(ROOT, "sitemap.xml")
DATES = os.path.join(ROOT, "data", "sitemap_dates.json")      # {path: [hash, day]}
# path, how often it changes, priority; each exists in English and under /zh/
PAGES = (("/realestate/afford/", "weekly", "0.8"), ("/realestate/rent-or-buy/", "weekly", "0.8"),
         ("/realestate/compare/", "weekly", "0.8"), ("/gold/signals.html", "daily", "0.8"), ("/quant/", "daily", "0.8"),
         *((f"/gold/{n}.html", "daily", "0.8") for n in ("central-banks", "history", "positions", "miners", "convert")),
         ("/green-card/h1b.html", "monthly", "0.8"), ("/green-card/perm.html", "monthly", "0.8"),
         ("/privacy.html", "yearly", "0.3"), ("/calculator/fire-cashflow.html", "monthly", "0.8"),
         *((f"/us/leaders/{n}", "daily", "0.8") for n in ("", "chips.html", "infra.html", "software.html", "internet.html", "consumer.html", "auto.html", "health.html", "finance.html", "energy.html", "industry.html", "materials.html")),
         ("/us/unlock/", "daily", "0.8"),
         *((f"/us/screens/{n}", "daily", "0.8") for n in ("", "buyback.html", "cash-flow.html", "quality.html", "garp.html", "rule-of-40.html", "low-pe.html", "dividend.html", "momentum.html")),
         *((f"/a-share/leaders/{n}", "daily", "0.8") for n in ("", "chips.html", "ai.html", "software.html", "electronics.html", "newenergy.html", "energy.html", "consumer.html", "auto.html", "health.html", "finance.html", "industry.html", "transport.html", "materials.html")),
         *((f"/a-share/futures/{n}", "daily", "0.8") for n in ("", "basis.html", "roll.html", "hedge.html", "spread.html", "options.html", "margin.html", "rules.html")),
         *((f"/hk/leaders/{n}", "daily", "0.8") for n in ("", "internet.html", "tech.html", "consumer.html", "auto.html", "health.html", "finance.html", "property.html", "energy.html", "materials.html", "industry.html")),
         *((f"/industry/tesla/{n}.html", "daily", "0.8") for n in ("robotaxi", "valuation", "musk-pay", "sales", "fsd", "earnings", "stock")),
         *((f"/industry/memory/{n}.html", "daily", "0.8") for n in ("dram", "nand", "hbm", "cycle", "makers", "stocks", "news")),
         *((f"/industry/power/{n}.html", "daily", "0.8") for n in ("prices", "mix", "datacenters", "demand", "supply", "stocks")),
         *((f"/industry/ai/{n}.html", "daily", "0.8") for n in ("capex", "chips", "makers", "owners", "rent", "deals", "supply", "china", "stocks")),
         *((f"/industry/llm/{n}", "daily", "0.8") for n in ("ranking.html", "pace.html", "flagship.html", "open.html", "training.html", "posttrain.html", "data.html", "infra.html", "multimodal.html", "safety.html", "frontier.html")),
         *((f"/industry/biotech/{n}", "daily", "0.8") for n in ("", "drugs.html", "glp1.html", "tech.html", "china.html", "approvals.html", "deals.html", "cxo.html", "stocks.html")),
         *((f"/industry/commodities/{n}", "daily", "0.8") for n in ("", "silver.html", "oil.html", "gas.html", "copper.html", "metals.html", "grains.html", "softs.html")),
         *((f"/industry/spacex/{n}", "daily", "0.8") for n in ("", "launches.html", "starship.html", "starlink.html", "ai.html", "earnings.html", "valuation.html", "unlock.html", "peers.html")),
         *((f"/industry/rare-earths/{n}", "daily", "0.8") for n in ("", "elements.html", "supply.html", "prices.html", "controls.html", "magnets.html", "projects.html", "earnings.html", "stocks.html")),
         *((f"/industry/macro/{n}", "daily", "0.8") for n in ("", "money.html", "money-gdp.html", "rates.html", "central-banks.html", "inflation.html", "gdp.html", "debt.html", "jobs.html", "assets.html", "china.html")),
         *((f"/industry/creators/{n}", "daily", "0.8") for n in ("", "x.html")))
def pages():
    """PAGES, and a page per Hong Kong share (gen_hk_stocks.py; English for some)."""
    try:
        with open(os.path.join(ROOT, "data", "hk_stocks.json"), encoding="utf-8") as f:
            hk = json.load(f)["codes"]
    except (OSError, ValueError):
        return PAGES
    return (*PAGES, ("/hk/stock/", "daily", "0.8"), *((f"/hk/stock/{c}.html", "daily", "0.6") for c in hk))


UNLISTED = re.compile(r"^(zh/)?(404\.html|fortune/)")      # public but deliberately not announced


def mark(h):
    """Hash of what a reader gets from a page: title, description, body text and the data its charts draw."""
    head = "".join(re.findall(r'<title>.*?</title>|<meta name="description"[^>]*>', h[:20000], re.S))
    data = "".join(re.findall(r"<script>\s*(?:var|const|let|window\.)\s*\w+\s*=\s*[\[{].*?</script>", h, re.S))
    a = h.find("<main")
    a, z = (a if a >= 0 else max(h.find("</nav>"), 0)), h.rfind('<footer class="zf')
    body = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", h[a:z if z > a else None], flags=re.S))
    t = re.sub(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d[\d:.]*Z?|[?&]v=\w+", "", head + body + data)   # when it was fetched, file versions
    return hashlib.sha1(re.sub(r"\s+", " ", t).encode()).hexdigest()[:10]


def dates():
    try:
        with open(DATES, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def stamp(s, d):
    """Write the known dates into the sitemap text; blog posts carry their own."""
    def one(m):
        x = d.get(m[1])
        return f"<loc>{DOMAIN}{m[1]}</loc><lastmod>{x[1]}</lastmod>" if x and x[1] and not m[1].startswith(("/zh/blog/", "/blog/")) else m[0]
    return re.sub(rf"<loc>{DOMAIN}([^<]*)</loc>(?:<lastmod>[^<]*</lastmod>)?", one, s)


def page_mark(u):
    try:
        with open(os.path.join(ROOT, *u.strip("/").split("/"), *([] if u.endswith(".html") else ["index.html"])), encoding="utf-8", errors="replace") as f:
            return mark(f.read())
    except OSError:
        return None


def redate():
    """Compare every listed page with its hash from last time; today's date where it differs."""
    s = old = open(FILE, encoding="utf-8").read()
    d, new, today = dates(), {}, datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    urls = re.findall(rf"<loc>{DOMAIN}([^<]*)</loc>", s)
    with ThreadPoolExecutor(16) as ex:                       # nearly all of the time is opening the files
        for u, k in zip(urls, ex.map(page_mark, urls)):
            if k:
                new[u] = d[u] if u in d and d[u][0] == k else [k, today]
    n = sum(new[u] != d.get(u) for u in new)
    if new != d:
        with open(DATES, "w", encoding="utf-8", newline="\n") as f:
            f.write("{\n" + ",\n".join(f"{json.dumps(u)}:{json.dumps(new[u], separators=(',', ':'))}" for u in sorted(new)) + "\n}\n")
    s = stamp(s, new)
    if s != old:
        with open(FILE, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    return n


def add():
    s = old = open(FILE, encoding="utf-8").read()
    have = set(re.findall(rf"<loc>{DOMAIN}([^<]*)</loc>", s))
    for path, freq, pri in pages():
        for u in (path, "/zh" + path):
            if u not in have and os.path.exists(os.path.join(ROOT, u.strip("/"), "" if u.endswith(".html") else "index.html").rstrip("\\/")):
                s = s.replace("</urlset>", f"  <url><loc>{DOMAIN}{u}</loc><changefreq>{freq}</changefreq><priority>{pri}</priority></url>\n</urlset>")
    s = stamp(s, dates())
    if s != old:
        open(FILE, "w", encoding="utf-8", newline="\n").write(s)


def missing():
    """Pages open to search engines, canonical to themselves, that the sitemap leaves out."""
    have = set(re.findall(r"<loc>(.*?)</loc>", open(FILE, encoding="utf-8").read()))
    out = []
    for f in subprocess.run(["git", "ls-files", "-z", "*.html"], cwd=ROOT, capture_output=True, check=True).stdout.decode().split("\0"):
        u = f"{DOMAIN}/{f[:-10] if f.endswith('index.html') else f}"
        if not f or u in have or UNLISTED.match(f) or not os.path.exists(os.path.join(ROOT, f)):
            continue
        h = open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read(30000)
        c = re.search(r'<link rel="canonical" href="([^"]+)"', h)
        if c and c[1] == u and not re.search(r'name="robots"[^>]*noindex|http-equiv="refresh"', h, re.I):
            out.append(u)
    return out


if __name__ == "__main__":
    add()
    print(f"{redate()} pages with new content since last time")
    left = missing()
    for u in left[:20]:
        print(f"::warning::not in the sitemap: {u}")
    print(f"sitemap checked, {len(left)} pages left out")
