# -*- coding: utf-8 -*-
"""/us/unlock/ and /zh/us/unlock/: when the lock-ups of US IPOs end, month by month and company by company.

    python scripts/gen_us_unlock.py      reads data/us_unlock.json (us_unlock.py makes it)
"""
import datetime as dt
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_us_unlock"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import unlock_table as ut  # noqa: E402
import zx_data as zd  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, URL = "https://zxcapitalgroup.com", "/us/unlock/"
BIG = {"ANT": ("Anthropic", "#f2b56b"), "SPCX": ("SpaceX", "#7cd6f0")}
REST = "#a684e6"


def add(ym, k):
    t = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + k
    return f"{t // 12}-{t % 12 + 1:02d}"


def page(lang, D):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p, path = T("/zh", ""), T("/zh", "") + URL
    R, day = D["rows"], D["day"]
    today = dt.date.fromisoformat(day)
    this = day[:7]
    usd = lambda v: ((f"{v / 1e3:,.2f} 万亿美元" if v >= 1e3 else f"{v * 10:,.0f} 亿美元" if v >= 1 else f"{v * 10:.1f} 亿美元" if v >= .01 else f"{v * 1e5:,.0f} 万美元") if zh  # noqa: E731
                     else (f"${v / 1e3:,.2f}tn" if v >= 1e3 else f"${v:,.0f}bn" if v >= 100 else f"${v:,.1f}bn" if v >= 1 else f"${v * 1e3:,.0f}m"))
    num = lambda n: (f"{n / 100:,.1f} 亿股" if n >= 100 else f"{n * 100:,.0f} 万股") if zh else (f"{n / 1e3:,.2f}bn" if n >= 1e3 else f"{n:,.1f}m")  # noqa: E731
    date = lambda d: (f"{d[:4]} 年 {int(d[5:7])} 月" if zh else dt.date.fromisoformat(d + "-01").strftime("%b %Y")) if len(d) == 7 else d  # noqa: E731
    long = lambda d: f"{d.year} 年 {d.month} 月 {d.day} 日" if zh else f"{d:%B} {d.day}, {d.year}"  # noqa: E731
    name = lambda r: r["zh"] if zh else r["en"]  # noqa: E731
    pct = lambda v: f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:+.1f}%</span>'.replace("-", "−")  # noqa: E731
    have = lambda t: os.path.exists(os.path.join(ROOT, p.strip("/"), "stock", t + ".html"))  # noqa: E731

    fut, past = [r for r in R if not r.get("past")], [r for r in R if r.get("past")]
    in30 = [r for r in fut if len(r["d"]) == 10 and dt.date.fromisoformat(r["d"]) <= today + dt.timedelta(30)]
    ago30 = [r for r in past if dt.date.fromisoformat(r["d"]) >= today - dt.timedelta(30)]
    S = lambda rs: sum(r["v"] for r in rs)  # noqa: E731
    co = lambda rs: len({r["t"] for r in rs})  # noqa: E731
    v30, a30 = S(in30), S(ago30)
    lead = {}
    for r in in30:
        lead[r["t"]] = lead.get(r["t"], 0) + r["v"]
    top = max(lead, key=lead.get)
    topn = name(next(r for r in in30 if r["t"] == top))
    other = lambda rs: [r for r in rs if r["t"] not in BIG]  # noqa: E731
    months = [add(this, k) for k in range(-12, 12)]
    M = {m: [r for r in R if r["d"][:7] == m] for m in months}
    lede = T(f"截至 {long(today)}，未来 30 天美股有 {co(in30)} 家新上市公司解禁，按最新股价最多约 {usd(v30)}，其中 {topn} 占 {lead[top] / v30 * 100:.0f}%；过去 30 天是 {usd(a30)}。",
             f"As of {long(today)}, lock-ups at {co(in30)} newly listed US companies end in the next 30 days, covering up to {usd(v30)} of stock at the latest price, {lead[top] / v30 * 100:.0f}% of it {topn}; the past 30 days freed up to {usd(a30)}.")
    title = T("美股解禁日历：每月解禁规模和新股解禁公司明细 | 珍兴资本", "US IPO Lock-Up Expiration Calendar: Monthly Totals and Companies | ZX Capital")
    big = (f'{v30 * 10:,.0f}<span>亿</span>' if v30 < 1e3 else f'{v30 / 1e3:,.2f}<span>万亿</span>') if zh else f'${v30:,.0f}<span>bn</span>'
    h = gh.shell(lang, title, lede, path, URL) + '<div class="hx">'
    h += zd.top([f'<a href="{p}/">{T("首页", "Home")}</a>', f'<a href="{p}/us/">{T("美股", "US")}</a>', f'<span>{T("解禁日历", "Lock-up calendar")}</span>'],
                T("美股解禁日历", "US Lock-Up Calendar"), esc(lede), big, T("未来 30 天最多解禁，美元", "at most, next 30 days"))

    def chart(rows, keys, aria):
        tot = {m: S(rows(m)) for m in months}
        ms = [m for m in months if m <= max(x for x in months if tot[x])]
        pk = max(ms, key=tot.get)
        k = 10 if zh else 1
        C = []
        for i, m in enumerate(ms):
            part = [(c, sum(r["v"] for r in rows(m) if (r["t"] if r["t"] in BIG else "") == t) * k) for t, c in keys]
            tip = f"<b>{date(m)}</b>" + "".join(f"\n{BIG[t][0] if t else T('其他公司', 'Others')} {usd(v / k)}" for (t, _), (_, v) in zip(keys, part) if v) + T(f"\n{co(rows(m))} 家公司", f"\n{co(rows(m))} companies")
            cls = " ".join(x for x, on in (("past", m < this), ("at", m == this), ("pk", m == pk), ("q", (i - 12) % 4)) if on)
            C.append(dict(parts=part, ax=T("今天", "Today") if m == this else m[2:], top=usd(tot[m]).replace(T(" 亿美元", "\0"), "").replace("美元", "") if m == pk else "", cls=cls, tip=tip))
        return zd.cols(C, aria, unit=T(" 亿", "bn")).replace('class="dch', 'class="dch ucx', 1)

    lg = lambda ks: '<div class="dlg">' + "".join(f'<span><i style="--c:{c}"></i>{esc(t)}</span>' for t, c in ks) + "</div>"  # noqa: E731
    h += lg([(BIG["SPCX"][0], BIG["SPCX"][1]), (BIG["ANT"][0], BIG["ANT"][1]), (T("其他公司", "Others"), REST)]).replace("</div>", f'<span>{T("浅色是已经解禁的", "Faded: already ended")}</span></div>')
    h += chart(lambda m: M[m], [("", REST), ("ANT", BIG["ANT"][1]), ("SPCX", BIG["SPCX"][1])], T("每月解禁规模，含 SpaceX 和 Anthropic", "Value unlocking each month, with SpaceX and Anthropic"))

    nxt = min((r for r in other(fut) if r["v"] >= 1 and len(r["d"]) == 10), key=lambda r: (r["d"], -r["v"]), default=None)
    y = [r for r in past if r["d"][:7] >= months[0]]
    aft = [r["aft"] for r in other(past) if "aft" in r]
    down = sum(v < 0 for v in aft)
    kp = [(T("过去 12 个月", "Past 12 months"), usd(S(y)), T(f"{co(y)} 家公司", f"{co(y)} companies")), (T("其中 SpaceX 和 Anthropic 以外", "Without SpaceX and Anthropic"), usd(S(other(y))), T(f"{co(other(y))} 家公司", f"{co(other(y))} companies"))]
    if nxt:
        kp.append((T("下一家 10 亿美元以上的", "Next above $1bn"), name(nxt), f'{nxt["d"]}{T("，", ", ")}{usd(nxt["v"])}'))
    h += '<div class="statbar">' + "".join(f'<div><div class="k">{esc(a)}</div><div class="v">{esc(b)}</div><div class="s">{esc(c)}</div></div>' for a, b, c in kp) + "</div>"

    link = lambda r: f'<a href="{p}/stock/{r["t"]}.html">{esc(name(r))}</a>' if have(r["t"]) else f"<b>{esc(name(r))}</b>"  # noqa: E731

    def merge(rs, ahead):
        """One line per company; those that release in steps carry the sum and the nearest date."""
        by = {}
        for r in rs:
            by.setdefault(r["t"], []).append(r)
        out = []
        for t, x in by.items():
            x.sort(key=lambda r: r["d"] + ("-99" if len(r["d"]) == 7 else ""))
            r = dict(x[0 if ahead else -1], n=sum(a["n"] for a in x), v=S(x), pc=sum(a["pc"] for a in x), k=len(x), a=x[0]["d"], z=x[-1]["d"])
            out.append(r)
        return sorted(out, key=lambda r: -r["v"])

    def cells(r, ahead):
        when = r["d"]
        if r["k"] > 1:
            note = T(f'分 {r["k"]} 批，到 {date(r["z"])}' if ahead else f'已解禁 {r["k"]} 批', f'{r["k"]} steps to {date(r["z"])}' if ahead else f'{r["k"]} steps so far')
        else:
            note = T("有提前解禁条款", "early-release terms") if r.get("early") else ""
        c = [(f'{link(r)}<small>{r["t"]}</small>', name(r)), (date(when) + (f"<small>{esc(note)}</small>" if note else ""), when), (usd(r["v"]), r["v"]), (num(r["n"]), r["n"]),
             (f'{r["pc"]:.0f}%' if r["pc"] <= 100 else "—", r["pc"] if r["pc"] <= 100 else "")]
        gain = (r["px"] / r["px0"] - 1) * 100
        if ahead:
            return c + [(f'${r["px"]:,.2f}', r["px"]), (pct(gain), round(gain, 1)), (r["ipo"], r["ipo"])]
        return c + [(pct(r["aft"]) if "aft" in r and r["k"] == 1 else "—", r["aft"] if "aft" in r and r["k"] == 1 else ""), (pct(gain), round(gain, 1)), (r["ipo"], r["ipo"])]

    A, B = merge(fut, True), merge(y, False)
    hd = T(["公司", "解禁日", "解禁市值", "解禁股数", "占总股本", "股价", "较发行价", "上市日"], ["Company", "Date", "Value", "Shares", "% of company", "Price", "Since IPO", "Listed"])
    hp = T(["公司", "解禁日", "解禁市值", "解禁股数", "占总股本", "解禁后 20 个交易日", "较发行价", "上市日"], ["Company", "Date", "Value", "Shares", "% of company", "20 sessions after", "Since IPO", "Listed"])
    cl = ["n", "", "on", "s", "s", "s", "s", "s"]
    o3 = other(A)[:3]
    say = T("、", ", ").join(f'{name(r)}{T("（", " (")}{r["d"]}{T("，", ", ")}{usd(r["v"])}{T("）", ")")}' for r in o3)
    sec = lambda i, t, s, b, c="ucard": f'<section class="{c}" id="{i}"><h2>{t}</h2><p class="sub">{s}</p>{b}</section>'  # noqa: E731
    h += sec("next", T("还没解禁的公司", "Still locked up"),
             T(f"共 {len(A)} 家，按解禁市值排序，按 {D['px']} 收盘价计算。SpaceX 和 Anthropic 以外，最大的是 {say}。", f"{len(A)} companies, largest first, at the {D['px']} close. Besides SpaceX and Anthropic the largest are {say}."),
             ut.table(lang, "unext", list(zip(hd, cl)), [dict(c=cells(r, True)) for r in A]))

    steps = ""
    for t in sorted({r["t"] for r in fut} & set(BIG), key=lambda t: -S([r for r in fut if r["t"] == t])):
        x = sorted((r for r in R if r["t"] == t), key=lambda r: r["d"] + ("-99" if len(r["d"]) == 7 else ""))
        rows = "".join(f'<tr><td class="n">{date(r["d"])}{"<small>" + T("已解禁", "done") + "</small>" if r.get("past") else ""}</td><td>{num(r["n"])}</td><td>{usd(r["v"])}</td><td class="t s">{esc(r.get("szh" if zh else "sen", ""))}</td></tr>' for r in x)
        steps += (f'<div><h3>{BIG[t][0]}</h3><div class="ulk ust"><div class="utw"><table><thead><tr>' + "".join(f'<th class="{c}"><span>{a}</span></th>' for a, c in zip(T(["日期", "最多", "市值", "说明"], ["Date", "At most", "Value", "Who and when"]), ["n", "", "", "t s"]))
                  + f"</tr></thead><tbody>{rows}</tbody></table></div></div></div>")
    h += sec("steps", T("SpaceX 和 Anthropic 分批解禁时间表", "SpaceX and Anthropic, step by step"),
             T(f'招股书写明分批解禁，每批是上限。只写月份的要等财报日期公布，是估计。Anthropic 各批上限相加比现有股本还多，所以不会每批都到上限。SpaceX 的详细情况见<a href="{p}/industry/spacex/unlock.html">SpaceX 解禁时间表</a>。',
               f'Both prospectuses release shares in steps, and each figure is a ceiling. Dates given as a month depend on results days not yet announced and are estimates. Anthropic\'s ceilings add up to more than its shares outstanding, so not every step can reach its limit. More on <a href="{p}/industry/spacex/unlock.html">SpaceX\'s schedule</a>.'),
             f'<div class="u2">{steps}</div>')

    h += sec("trend", T("SpaceX 和 Anthropic 以外，每月解禁多少", "Month by month, without SpaceX and Anthropic"),
             T("后面几个月只包括已经上市的公司，之后的新股会陆续加进来，所以越往后越少。", "Later months hold only companies already listed; new IPOs will add to them, which is why the bars shrink."),
             chart(lambda m: other(M[m]), [("", REST)], T("每月解禁规模，不含 SpaceX 和 Anthropic", "Value unlocking each month, without SpaceX and Anthropic")))
    rows = ""
    for m in [m for m in months if m <= max(k for k in months if M[k])]:
        x = M[m]
        t = max(x, key=lambda r: r["v"], default=None)
        v = {k: S([r for r in x if r["t"] == k]) for k in BIG}
        rows += (f'<tr><td class="n">{date(m)}</td><td>{usd(S(x)) if x else "—"}</td>' + "".join(f'<td class="s">{usd(v[k]) if v[k] else "—"}</td>' for k in ("SPCX", "ANT"))
                 + f'<td>{usd(S(other(x))) if other(x) else "—"}</td><td class="s">{co(x)}</td><td class="t s">{esc(name(max(other(x), key=lambda r: r["v"]))) if other(x) else "—"}</td></tr>')
    th = T(["月份", "合计", "SpaceX", "Anthropic", "其他公司", "公司数", "其他公司里最大的"], ["Month", "Total", "SpaceX", "Anthropic", "Others", "Companies", "Largest of the others"])
    h += '<div class="ulk ust"><div class="utw"><table><thead><tr>' + "".join(f'<th class="{c}"><span>{a}</span></th>' for a, c in zip(th, ["n", "", "s", "s", "", "s", "t s"])) + f"</tr></thead><tbody>{rows}</tbody></table></div></div>"

    med = statistics.median(aft)
    h += sec("done", T("过去 12 个月已经解禁的公司", "Ended in the past 12 months"),
             T(f"共 {len(B)} 家，按解禁市值排序，用解禁当天收盘价计算。解禁后 20 个交易日，{len(aft)} 家里有 {down} 家下跌，中位数 {med:+.1f}%，涨跌差不多各半。".replace("-", "−"),
               f"{len(B)} companies, largest first, at the closing price of the day. Twenty sessions later {down} of {len(aft)} were lower, with a median move of {med:+.1f}%: close to an even split.".replace("+-", "-")),
             ut.table(lang, "udone", list(zip(hp, cl)), [dict(c=cells(r, False)) for r in B]))
    lost = len(D["lost"]) + len(D["merged"])
    h += '<p class="unote">' + T(
        f"怎么算：美国没有官方的解禁表。上市日和发行股数来自东方财富，锁定天数来自 SEC 网站上的招股书（多数是 180 天），股价和总股本来自雅虎财经。解禁股数是总股本减去发行股数，是上限：有的股东没签锁定协议，高管和大股东卖出还有数量限制，解禁前增发卖出的老股也没有扣除。"
        f"没有包括：SPAC、基金、在别国已经上市的公司、增发带来的锁定，以及锁定天数查不到或之后并过股的 {lost} 家小公司。",
        f"How it is worked out: there is no official US table. Listing dates and shares offered come from Eastmoney, the length of each lock-up from the prospectus on the SEC's site (180 days for most), prices and shares outstanding from Yahoo Finance. Shares unlocking are shares outstanding less shares offered, a ceiling: some holders never signed, executives and large holders face volume limits, and stock sold in follow-on offerings before the date is not deducted. "
        f"Left out: SPACs, funds, companies already listed abroad, lock-ups from follow-on offerings, and {lost} small companies whose lock-up length could not be found or whose shares were since consolidated.") + "</p>"
    h += f'<p class="unote">{T("更新于", "Updated")} {day}{T("，股价截至", ", prices of")} {D["px"]}{T("，每个交易日更新。A股见", ", every trading day. For China see the")} <a href="{p}/a-share/unlock/">{T("A股解禁日历", "A-share lock-up calendar")}</a>{T("。仅供研究参考，不构成投资建议。", ". For research, not investment advice.")}</p></div>'
    h = gh.close(h, lang, seo.ld({"@type": "Dataset", "name": T("美股解禁日历", "US IPO lock-up expiration calendar"), "description": lede, "url": DOMAIN + path, "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                                 [(T("首页", "Home"), f"{p}/"), (T("美股", "US"), f"{p}/us/"), (T("解禁日历", "Lock-up calendar"), path)], (), day))
    h = zx_ui.reskin(h, lang, path, URL, **ut.FILES)
    g.page(path.strip("/") + "/index.html", h)
    return path


def main():
    g.OUT = ROOT
    with open(os.path.join(ROOT, "data", "us_unlock.json"), encoding="utf-8") as f:
        D = json.load(f)
    print("wrote", *[page(x, D) for x in ("zh", "en")])


if __name__ == "__main__":
    main()
