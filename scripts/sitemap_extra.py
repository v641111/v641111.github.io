"""Sitemap entries generate_site.gen_sitemap() does not know about, and a check for gaps.

    python scripts/sitemap_extra.py     # add what is missing, then list anything left out

gen_home.py calls add() after rebuilding sitemap.xml, so pages listed here
survive the daily rebuild. generate_site.py is part of every stock page's
fingerprint: editing it rewrites them all, so new pages go here instead.
"""
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://zxcapitalgroup.com"
FILE = os.path.join(ROOT, "sitemap.xml")
# path, how often it changes, priority; each exists in English and under /zh/
PAGES = (("/realestate/afford/", "weekly", "0.8"), ("/realestate/rent-or-buy/", "weekly", "0.8"),
         ("/realestate/compare/", "weekly", "0.8"), ("/gold/signals.html", "daily", "0.8"), ("/quant/", "daily", "0.8"),
         *((f"/gold/{n}.html", "daily", "0.8") for n in ("central-banks", "history", "positions", "miners", "convert")),
         ("/green-card/h1b.html", "monthly", "0.8"), ("/green-card/perm.html", "monthly", "0.8"),
         ("/privacy.html", "yearly", "0.3"), ("/calculator/fire-cashflow.html", "monthly", "0.8"),
         *((f"/us/leaders/{n}", "daily", "0.8") for n in ("", "chips.html", "infra.html", "software.html", "internet.html", "consumer.html", "auto.html", "health.html", "finance.html", "energy.html", "industry.html", "materials.html")),
         *((f"/a-share/leaders/{n}", "daily", "0.8") for n in ("", "chips.html", "ai.html", "software.html", "electronics.html", "newenergy.html", "energy.html", "consumer.html", "auto.html", "health.html", "finance.html", "industry.html", "transport.html", "materials.html")),
         *((f"/hk/leaders/{n}", "daily", "0.8") for n in ("", "internet.html", "tech.html", "consumer.html", "auto.html", "health.html", "finance.html", "property.html", "energy.html", "materials.html", "industry.html")),
         *((f"/industry/tesla/{n}.html", "daily", "0.8") for n in ("robotaxi", "valuation", "musk-pay", "sales", "fsd", "earnings", "stock")),
         *((f"/industry/memory/{n}.html", "daily", "0.8") for n in ("dram", "nand", "hbm", "cycle", "makers", "stocks", "news")),
         *((f"/industry/power/{n}.html", "daily", "0.8") for n in ("prices", "mix", "datacenters", "demand", "supply", "stocks")),
         *((f"/industry/llm/{n}", "daily", "0.8") for n in ("ranking.html", "pace.html", "flagship.html", "open.html", "training.html", "posttrain.html", "data.html", "infra.html", "multimodal.html", "safety.html", "frontier.html")),
         *((f"/industry/biotech/{n}", "daily", "0.8") for n in ("", "drugs.html", "glp1.html", "tech.html", "china.html", "approvals.html", "deals.html", "cxo.html", "stocks.html")))
UNLISTED = re.compile(r"^(zh/)?(404\.html|fortune/)")      # public but deliberately not announced


def add():
    s = old = open(FILE, encoding="utf-8").read()
    for path, freq, pri in PAGES:
        for u in (path, "/zh" + path):
            if f"<loc>{DOMAIN}{u}</loc>" not in s and os.path.exists(os.path.join(ROOT, u.strip("/"), "" if u.endswith(".html") else "index.html").rstrip("\\/")):
                s = s.replace("</urlset>", f"  <url><loc>{DOMAIN}{u}</loc><changefreq>{freq}</changefreq><priority>{pri}</priority></url>\n</urlset>")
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
    left = missing()
    for u in left[:20]:
        print(f"::warning::not in the sitemap: {u}")
    print(f"sitemap checked, {len(left)} pages left out")
