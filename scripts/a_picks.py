"""What changed in each A-share screen since the trading day before (used by gen_a_screens.py).

data/a_picks.json keeps the last few trading days:
  last  {"d": day, "lists": {screen: [codes]}}      the newest lists
  prev  the same for the trading day before it, so a second run on one day compares with the right list
  days  newest first: {"d", "p" (day compared with), "in"/"out": {screen: [[code, name, why], ...]}}
"why" is the first condition whose answer changed, as "股息率 3.98% → 4.02%". It needs both days'
factors, and only the run that first sees a new day has them, so later runs on that day keep the text.
"""
import json
import os

KEEP = 8


def _f(v, nd=1, unit=""):
    return "—" if v is None else f"{v:.{nd}f}{unit}".replace("-", "−")


# The figure behind each condition, in the order of gen_a_screens.STEPS.
FIG = {
    "gaoxi": [("股息率", lambda x, n: _f(x["dy"], 1 + n, "%")), ("连续分红", lambda x, n: f'{x["paid"]} 年'), ("最近年报 ROE", lambda x, n: _f(x["roe"][0], n, "%")),
              ("每股经营现金流", lambda x, n: _f(x["ocf"], 1 + n, " 元")), ("分红率", lambda x, n: _f(x["payout"], n, "%"))],
    "roe": [("3 年里最低的 ROE", lambda x, n: _f(min(x["roe"]) if x["roe"] and None not in x["roe"] else None, n, "%")),
            ("最新年化 ROE", lambda x, n: _f(x["roe_qa"], n, "%")), ("市盈率", lambda x, n: _f(x["pe"], 1 + n))],
    "mofa": [("行业", lambda x, n: x["ind"]), ("市盈率", lambda x, n: _f(x["pe"], 1 + n)), ("总市值", lambda x, n: _f((x["mc"] or 0) / 1e8, n, " 亿"))],
    "graham": [("市盈率", lambda x, n: _f(x["pe"], 1 + n)), ("市净率", lambda x, n: _f(x["pb"], 1 + n)),
               ("近 3 年盈利", lambda x, n: f'{sum(x["np_pos"])} 年'), ("连续分红", lambda x, n: f'{x["paid"]} 年')],
    "peg": [("年报净利增速", lambda x, n: _f(x["g_y"], n, "%")), ("最新净利增速", lambda x, n: _f(x["g_q"], n, "%")), ("营收增速", lambda x, n: _f(x["rev_q"], n, "%")),
            ("市盈率", lambda x, n: _f(x["pe"], 1 + n)), ("PEG", lambda x, n: _f(x["pe"] / x["g_q"] if x["pe"] and x["g_q"] else None, 1 + n))],
    "diwei": [("市盈率分位", lambda x, n: _f(x["pep"], n, "%")), ("最近年报 ROE", lambda x, n: _f(x["roe"][0], n, "%")), ("最新净利增速", lambda x, n: _f(x["g_q"], n, "%"))],
    "hldb": [("股息率", lambda x, n: _f(x["dy"], 1 + n, "%")), ("连续分红", lambda x, n: f'{x["paid"]} 年'), ("行情", lambda x, n: "满一年" if x["vol"] is not None else "不满一年")],
}


def why(key, c, A, B, steps, ranks):
    """Why stock c's place in the list changed between factor maps A (before) and B (after)."""
    a, b = A.get(c), B.get(c)
    if not a:
        return "新加入股票池"
    if not b:
        return "移出股票池"
    for (_label, test), (name, fig) in zip(steps, FIG[key]):
        if bool(test(a)) != bool(test(b)):
            for n in (1, 2, 3):  # more decimals when the two would print the same
                u, v = fig(a, n), fig(b, n)
                if u != v:
                    break
            return f"{name} {u} → {v}"
    if ranks:
        return f"排名 {ranks[0].get(c, '—')} → {ranks[1].get(c, '—')}"
    return ""


def changes(old, new, F0, F1, screens, steps, ranked, names):
    """({screen: [[code, name, why]]} that came in, the same for those that left). F0 is None when it is no longer at hand."""
    A = {x["c"]: x for x in F0} if F0 else None
    B = {x["c"]: x for x in F1}
    came, left = {}, {}
    for key in new:
        o, n = old.get(key), new[key]
        if o is None:
            continue
        ranks = [{x["c"]: i for i, x in enumerate(ranked[key](F), 1)} for F in (F0, F1)] if A and key in ranked else None
        for box, codes in ((came, [c for c in n if c not in set(o)]), (left, [c for c in o if c not in set(n)])):
            box[key] = [[c, names.get(c, c), why(key, c, A, B, steps[key], ranks) if A else ""] for c in codes]
    return came, left


def update(path, asof, lists, F1, F0, d0, steps, ranked):
    """Record the lists of trading day `asof`; F0 and d0 are the factors and day of the run before. Returns the store."""
    st = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"last": None, "prev": None, "days": []}
    if st["last"] and asof < st["last"]["d"]:
        return st  # an older day never overwrites a newer one
    fresh = not st["last"] or asof > st["last"]["d"]
    base = st["last"] if fresh else st["prev"]
    st["last"], st["prev"] = {"d": asof, "lists": lists}, base
    if base:
        names = {x["c"]: x["n"] for F in (F0 or [], F1) for x in F}
        kept = {} if fresh else {(k, r[0]): r for d in st["days"][:1] for box in ("in", "out") for k, rs in d[box].items() for r in rs}
        names = {**{c: r[1] for (_k, c), r in kept.items()}, **names}
        came, left = changes(base["lists"], lists, F0 if d0 == base["d"] else None, F1, lists, steps, ranked, names)
        for box in (came, left):
            for k, rs in box.items():
                for r in rs:
                    r[2] = r[2] or (kept.get((k, r[0])) or ["", "", ""])[2]
        st["days"] = ([{"d": asof, "p": base["d"], "in": came, "out": left}] + [d for d in st["days"] if d["d"] != asof])[:KEEP]
    json.dump(st, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return st
