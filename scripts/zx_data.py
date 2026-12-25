"""Pieces the data pages share in the new design: first screen, column chart, bar rows.
Look: assets/zx/data.css; tooltips: assets/zx/data.js. Plain HTML, so labels keep their size on a phone."""
import html
import math

esc = html.escape
FILES = dict(css=("data.css",), js=("data.js", "pshare.js"))


def top(crumbs, h1, lede, fig="", cap="", meta="", cls=""):
    """Crumbs, title and lede on the left; the one figure of the page on the right."""
    f = f'<div class="dfig"><b class="{cls}">{fig}</b><small>{cap}</small></div>' if fig else ""
    return (f'<header class="dtop"><div><div class="bc">{" <span>/</span> ".join(crumbs)}</div><h1>{h1}</h1><p class="lede">{lede}</p>'
            + (f'<div class="meta">{meta}</div>' if meta else "") + f"</div>{f}</header>")


def ticks(mx):
    raw = mx / 4
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    st = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    return [st * i for i in range(1, 6) if st * i <= mx * 1.02]


def cols(rows, aria, line=None, unit=""):
    """rows: dict(tip, parts=[(colour, value)], ax=axis label, top=label over the column, cls). line: (values, low, high, ticks)."""
    mx = max(sum(v for _, v in r["parts"]) for r in rows) * 1.09 or 1
    grid = "".join(f'<i style="bottom:{t / mx * 100:.2f}%"><span>{t:,.0f}{unit if i == len(ticks(mx)) - 1 else ""}</span></i>' for i, t in enumerate(ticks(mx)))
    bars = ""
    for r in rows:
        seg = "".join(f'<i style="height:{v / mx * 100:.2f}%;--c:{c}"></i>' for c, v in reversed(r["parts"]) if v > 0)
        bars += (f'<div class="{r.get("cls", "")}" data-tip="{esc(r["tip"], quote=True)}">' + (f'<b>{r["top"]}</b>' if r.get("top") else "") + seg
                 + (f'<small>{r["ax"]}</small>' if r.get("ax") else "") + "</div>")
    over = ""
    if line:
        vals, lo, hi, tk = line
        n = len(rows)
        pts = " ".join(f"{(i + .5) / n * 1000:.1f},{(hi - v) / (hi - lo) * 100:.2f}" for i, v in enumerate(vals) if v is not None)
        over = (f'<svg class="cl" viewBox="0 0 1000 100" preserveAspectRatio="none"><polyline points="{pts}"/></svg><div class="cr">'
                + "".join(f'<span style="bottom:{(t - lo) / (hi - lo) * 100:.2f}%">{t:,}</span>' for t in tk) + "</div>")
    return f'<div class="dch{" ln" if line else ""}{" many" if len(rows) > 30 else ""}" role="img" aria-label="{esc(aria, quote=True)}"><div class="gy">{grid}</div><div class="bs">{bars}</div>{over}</div>'


def rows(items, first=True):
    """items: (name, share of the longest 0-1 or None, value, note)."""
    return '<div class="brw">' + "".join(
        f'<div><span>{n}</span>' + (f'<i{" class=m" if first and i == 0 else ""}><u style="width:{max(w, .003) * 100:.1f}%"></u></i>' if w is not None else "<i></i>") + f"<b>{v}</b><em>{e}</em></div>"
        for i, (n, w, v, e) in enumerate(items)) + "</div>"
