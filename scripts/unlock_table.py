"""The company tables of the two lock-up calendars (A-shares in gen_sections.py, US in gen_us_unlock.py).
Look and behaviour: assets/zx/unlock.css, unlock.js. Every row is in the HTML; the script hides those past the first 30."""
import html

esc = html.escape
SHOW = 30
FILES = dict(css=("data.css", "unlock.css"), js=("data.js", "pshare.js", "unlock.js"))


def table(lang, key, cols, rows, filters=(), find=True):
    """cols: (title, class). rows: dict(c=[(html, sort value or None)], f=[value per filter]). filters: (label for all, [(value, label)]).
    Class "s" hides a column on a phone; the sorted column is the one marked "on"."""
    zh = lang == "zh"
    ctl = "".join(f'<select data-f="{i}" aria-label="{esc(a)}"><option value="">{esc(a)}</option>' + "".join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in o) + "</select>" for i, (a, o) in enumerate(filters))
    if find:
        ph = "代码或公司名" if zh else "Ticker or name"
        ctl += f'<input type="search" placeholder="{ph}" aria-label="{ph}">'
    head = "".join(f'<th class="{c.replace("on", "").strip()}"{" aria-sort=descending" if "on" in c.split() else ""}><button type="button">{esc(t)}</button></th>' for t, c in cols)
    body = ""
    for i, r in enumerate(rows):
        tds = "".join(f'<td class="{k.replace("on", "").strip()}"' + (f' data-v="{esc(str(v), quote=True)}"' if v is not None else "") + f">{h}</td>" for (h, v), (_, k) in zip(r["c"], cols))
        body += f'<tr{" class=x" if i >= SHOW else ""} data-f="{esc("|".join(r.get("f", [])), quote=True)}">{tds}</tr>'
    n = len(rows)
    more = f'<button type="button" class="umore"{" hidden" if n <= SHOW else ""}>{f"显示全部 {n} 条" if zh else f"Show all {n}"}</button>'
    return (f'<div class="ulk" id="{key}">' + (f'<div class="uct">{ctl}<span><b>{n}</b> {"条" if zh else "rows"}</span></div>' if ctl else "")
            + f'<div class="utw"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>{more}</div>')
