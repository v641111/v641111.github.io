# ZX Capital 珍兴资本

Data and tools for A-shares, Hong Kong and US markets — https://zxcapitalgroup.com

Static site on GitHub Pages (built from `main`, repo root). English at `/`,
Chinese mirror at `/zh/`.

## Sections

| Market | Pages on this site | Sub-domains |
|---|---|---|
| A-shares | `/a-share/` hub, `/a-share/unlock/`, `/cb/` | lof., options. |
| Hong Kong | `/hk/` hub, `/hk/ipo/` | |
| US | `/us/` hub, `/valuation/`, `/us-stock/`, `/etf/`, `/stock/` | usoption. |
| Crypto | `/crypto/`, `/defi/` | |

Plus `/calculator/` and `/about.html` (sources and refresh cadence per tool).

## How pages are built

Do **not** run `python generate_site.py` directly: its `OUT` points at a
sub-folder and its page list predates cb/, us-stock/, valuation/ and the
market sections. The scripts below import it, point `OUT` at the repo root and
call only the builders they need.

| Script | Builds | Run by |
|---|---|---|
| `scripts/refresh_market.py` | etf/, stock/, crypto/ from yfinance and CoinGecko | `market.yml`, daily |
| `scripts/update_unlock.py` → `gen_sections.py` | `/a-share/unlock/` | `market.yml`, daily |
| `scripts/update_hkipo.py`, `extract_hkipo_facts.py` → `gen_sections.py` | `/hk/ipo/` | `market.yml`, daily |
| `scripts/gen_home.py` | homepage, the three hubs, About, sitemap.xml | `market.yml`, daily |
| `scripts/update_valuation.py` | `valuation/data.json` | `valuation.yml`, hourly in session |
| `scripts/gen_valuation.py` | `/valuation/` page shell | by hand |
| `scripts/patch_section_nav.py` | nav, footer and site CSS on every page | by hand, after changing `SECTIONS`, `footer()` or `SITE_CSS` |

The nav and footer both come from `SECTIONS` in `generate_site.py`.
