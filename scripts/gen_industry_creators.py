# -*- coding: utf-8 -*-
"""The creators section: /industry/creators/ (YouTube) and /industry/creators/x.html, + /zh/.

    python scripts/gen_industry_creators.py

Figures: data/creators.json (update_creators.py, daily). Who is listed, the rates and what creators have made public:
content/creators.json, kept by hand; its _doc says when. Pictures: assets/creators/ and its credits.json (creator_pics.py).

A month's views = the difference between two dated readings of the lifetime total; a channel read only once so far gets the
average since it started, marked as such. YouTube income = those views x the rate
for the kind of channel (dollars per thousand views after YouTube's cut) x a discount for where the audience lives, with
Shorts at a few percent of the long-video rate. X income is a line through the payouts five accounts made public together
with their followers. The whole table is in the HTML, with dates: assistants such as ChatGPT quote it from there.
"""
import datetime as dt
import json
import math
import os
import sys
from urllib.parse import quote, quote_plus

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
import sect_kit as k  # noqa: E402

g, esc = k.te.g, k.esc
BASE = "/industry/creators/"
TYPE = {"biz": ("财经", "Finance"), "news": ("时政", "Politics"), "tech": ("科技数码", "Tech"), "crypto": ("加密货币", "Crypto"), "mkt": ("营销创业", "Marketing"), "edu": ("知识科普", "Learning"), "ent": ("娱乐挑战", "Entertainment"),
        "game": ("游戏", "Gaming"), "comedy": ("搞笑", "Comedy"), "vlog": ("生活", "Lifestyle"), "food": ("美食", "Food"), "travel": ("旅行", "Travel"), "beauty": ("美妆", "Beauty"), "talk": ("访谈播客", "Talk"),
        "sport": ("运动健身", "Sport"), "music": ("音乐", "Music"), "kids": ("儿童", "Kids"), "car": ("汽车", "Cars")}
LAND = {"": ("", ""), "US": ("美国", "US"), "GB": ("英国", "UK"), "CA": ("加拿大", "Canada"), "AU": ("澳大利亚", "Australia"), "DE": ("德国", "Germany"), "NL": ("荷兰", "Netherlands"), "FR": ("法国", "France"), "SE": ("瑞典", "Sweden"),
        "IL": ("以色列", "Israel"), "TH": ("泰国", "Thailand"), "MY": ("马来西亚", "Malaysia"), "TW": ("台湾", "Taiwan"), "HK": ("香港", "Hong Kong"), "SG": ("新加坡", "Singapore"), "JP": ("日本", "Japan"), "CN": ("中国大陆", "Mainland China"),
        "ES": ("西班牙", "Spain"), "AR": ("阿根廷", "Argentina"), "UY": ("乌拉圭", "Uruguay"), "CL": ("智利", "Chile"), "SV": ("萨尔瓦多", "El Salvador"), "MX": ("墨西哥", "Mexico"), "BR": ("巴西", "Brazil"), "TR": ("土耳其", "Turkey"),
        "ID": ("印尼", "Indonesia"), "PH": ("菲律宾", "Philippines"), "IN": ("印度", "India"), "AE": ("阿联酋", "UAE"), "IT": ("意大利", "Italy"), "NZ": ("新西兰", "New Zealand"), "IE": ("爱尔兰", "Ireland"), "MO": ("澳门", "Macau"), "KR": ("韩国", "South Korea"),
        "PK": ("巴基斯坦", "Pakistan"), "BD": ("孟加拉国", "Bangladesh"), "LK": ("斯里兰卡", "Sri Lanka"), "VN": ("越南", "Vietnam"), "CO": ("哥伦比亚", "Colombia"), "VE": ("委内瑞拉", "Venezuela"), "CH": ("瑞士", "Switzerland"),
        "BE": ("比利时", "Belgium"), "NO": ("挪威", "Norway"), "FI": ("芬兰", "Finland"), "RU": ("俄罗斯", "Russia"), "UA": ("乌克兰", "Ukraine"), "BY": ("白俄罗斯", "Belarus"), "KG": ("吉尔吉斯斯坦", "Kyrgyzstan"), "EG": ("埃及", "Egypt"),
        "NG": ("尼日利亚", "Nigeria")}
FIRST = ("biz", "news", "tech", "crypto")                               # the kinds readers of this site look for, before the others
OLD = 550                                                                # days after which a reading is not shown


def load(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- the sums
def grain(v):
    """What a total was rounded to when someone wrote it down: 2.5 billion -> 100 million."""
    s = str(v)
    return 10 ** (len(s) - len(s.rstrip("0")))


def month_views(h):
    """Views in 30 days between the last reading and the one nearest four months before it: (views, first day, last day).
    A difference that rounding alone could make up a quarter of is not used."""
    if len(h) < 2:
        return None
    end = dt.date.fromisoformat(h[-1][0])
    old = [(abs((end - dt.date.fromisoformat(r[0])).days - 120), r) for r in h[:-1] if 28 <= (end - dt.date.fromisoformat(r[0])).days <= 460 and h[-1][2] - r[2] > 2 * (grain(h[-1][2]) + grain(r[2]))]
    if not old:
        return None
    r = min(old)[1]
    return (h[-1][2] - r[2]) / (end - dt.date.fromisoformat(r[0])).days * 30, r[0], h[-1][0]


def api_views(h):
    """Views in 30 days from the daily figures of YouTube's own interface: against the reading nearest 30 days back, at least a week."""
    end = dt.date.fromisoformat(h[-1][0])
    old = [(abs(n - 30), n, r) for r in h[:-1] if 7 <= (n := (end - dt.date.fromisoformat(r[0])).days) <= 60 and h[-1][2] > r[2]]
    return ((h[-1][2] - min(old)[2][2]) / min(old)[1] * 30, min(old)[2][0], h[-1][0]) if old else None


def rate(C, typ, land, lang, form):
    """Low and high dollars per thousand views of this channel, Shorts and long videos together."""
    lo, mid, hi = C["rpm"][typ]
    lo, hi = math.sqrt(lo * mid), math.sqrt(mid * hi)
    f = (1 if typ == "kids" else C["lift"][lang]) if lang in ("en", "zh") else next((float(x) for x, v in C["region"].items() if x != "doc" and land in v), 1)
    a, b = C["format"][form]
    s0, s1 = C["format"]["shorts"]
    return lo * f * (1 - b + b * s0), hi * f * (1 - a + a * s1)


def fit(P):
    """Monthly payout = a x followers(M)^b, and the factor a typical account is off by. P: [followers in millions, dollars a month]."""
    X, Y = [math.log(p[0]) for p in P], [math.log(p[1]) for p in P]
    n, mx, my = len(P), sum(X) / len(P), sum(Y) / len(P)
    b = sum((x - mx) * (y - my) for x, y in zip(X, Y)) / sum((x - mx) ** 2 for x in X)
    a = my - b * mx
    sd = math.sqrt(sum((y - a - b * x) ** 2 for x, y in zip(X, Y)) / (n - 2))
    return math.exp(a), b, math.exp(sd)


def sp(s):
    """A name inside a Chinese sentence: a space before Latin letters."""
    return " " + s if s[0].isascii() else s


def two(v):
    """Two significant figures: the sums are no better than that."""
    if not v:
        return 0
    e = 10 ** (math.floor(math.log10(v)) - 1)
    return round(v / e) * e


# ---------------------------------------------------------------- the pages
class Creators(k.Sect):
    base, name, title = BASE, "creators", ("自媒体", "Creators")
    pages = [(BASE, "YouTube", "YouTube"), (BASE + "x.html", "X", "X")]

    def __init__(self, lang, C, D, P):
        super().__init__(lang)
        self.C, self.D, self.P = C, D, P

    def n(self, v, d=None):
        """A count, short: 5.33 亿 / 533M."""
        for u, s in (((1e8, " 亿"), (1e4, " 万")) if self.zh else ((1e9, "B"), (1e6, "M"), (1e3, "K"))):
            if v >= u:
                x = v / u
                return f"{x:,.{0 if x >= 100 else 1 if x >= 10 else 2}f}".rstrip("0").rstrip(".") + s if x < 100 else f"{x:,.0f}{s}"
        return f"{v:,.0f}"

    def usd(self, v):
        v = two(v)
        for u, s in (((1e8, " 亿"), (1e4, " 万")) if self.zh else ((1e6, "M"), (1e3, "K"))):
            if v >= u:
                return f"${v / u:,.10g}{s}"
        return f"${v:,.0f}"

    def rng(self, a, b):
        return f"{self.usd(a)}–{self.usd(b)}"

    def face(self, key, name):
        p = self.P.get(key)
        if p:
            return f'<img class="fc" src="/assets/creators/{p["file"]}" width="44" height="44" alt="" loading="lazy" decoding="async">'
        c = next((x for x in name if x.isalnum()), "?").upper()
        return f'<span class="fc" data-c="{sum(map(ord, name)) % 5}" data-l="{c}" aria-hidden="true"></span>'

    def controls(self, sorts, nrow, nzh, types, hint):
        T = self.T
        return ('<div class="cb" data-noshare>'
                f'<div class="sg" id="zone"><button type="button" data-v="" class="on">{T("全部", "All")} <i>{nrow}</i></button><button type="button" data-v="zh">{T("中文区", "Chinese-language")} <i>{nzh}</i></button></div>'
                f'<label><span>{T("排序", "Sort by")}</span><select id="by">' + "".join(f'<option value="{v}">{t}</option>' for v, t in sorts) + "</select></label>"
                f'<input id="q" type="search" placeholder="{hint}" aria-label="{T("搜索", "Search")}" autocomplete="off"><span class="ct0" id="cnt" aria-live="polite"></span></div>'
                f'<div class="kd" id="kd" role="group" aria-label="{T("类别", "Kind")}" data-noshare><button type="button" data-v="" class="on">{T("全部类别", "Every kind")}</button>'
                + "".join(f'<button type="button" data-v="{t}">{TYPE[t][0 if self.zh else 1]} <i>{n}</i></button>' for t, n in types) + "</div>")

    def kinds(self, R, f):
        """[(kind, how many)], finance and politics first, then the largest."""
        n = {}
        for r in R:
            n[r[f]] = n.get(r[f], 0) + 1
        return sorted(n.items(), key=lambda x: (FIRST.index(x[0]) if x[0] in FIRST else 9, -x[1]))

    def firsts(self, R, types, f, zf):
        """The first three of each kind, over all and in Chinese; R is in the order of income. A kind's name opens its ranking."""
        T, z = self.T, 0 if self.zh else 1

        def three(L):
            return "".join(f'<span>{esc(r["name"])} <i>{self.rng(r["lo"], r["hi"]) if r["mid"] else "—"}</i></span>' for r in L[:3]) or "—"
        rows = []
        for t, n in types:
            L = [r for r in R if r[f] == t]
            rows.append([f'<a href="#{t}" data-kind="{t}">{TYPE[t][z]}</a>', str(n), three(L), three([r for r in L if r[zf] == "zh"])])
        return ('<section class="rks">' + f'<h2>{T("各类别前三名", "The first three of each kind")}</h2><p class="sub">{T("按估算月收入排。点类别名看这一类的完整排行。", "By estimated income a month. A kind’s name opens its full ranking.")}</p>'
                + k.table([T("类别", "Kind"), T("收录", "Listed"), T("前三名", "First three"), T("中文区前三名", "First three in Chinese")], rows, 2).replace('class="tb"', 'class="tb kf"') + "</section>")

    def rank(self, hd, rows):
        """rows: (attributes, cells)."""
        return ('<div class="tw"><table class="tb crt" id="rk" data-by="s"><thead><tr>' + "".join(f'<th{f" class={c}" if c else ""}{f" data-k={s}" if s else ""}>{t}</th>' for t, c, s in hd) + "</tr></thead><tbody>"
                + "".join(f"<tr {a}>" + "".join(f'<td{f" class={c[1]}" if c[1] else ""}>{x}</td>' for x, c in zip(cells, hd)) + "</tr>" for a, cells in rows)
                + f'</tbody></table></div><button type="button" class="more" id="more" hidden data-noshare>{self.T("再显示 100 个", "Show 100 more")}</button>')

    def who(self, key, name, sub, url):
        return f'{self.face(key, name)}<div><a href="{esc(url)}" target="_blank" rel="noopener">{esc(name)}</a><small>{sub}</small></div>'

    def disclosed(self, rows):
        z = "zh" if self.zh else "en"
        return k.table([self.T("谁", "Who"), self.T("公开的数字", "Figure made public"), self.T("时间", "When"), self.T("谁说的", "Said by"), self.T("出处", "Source")],
                       [[esc(r["who_" + z]), r[z], r["when_" + z], r["by_" + z], f'<a href="{r["url"]}" target="_blank" rel="noopener">{esc(r["src"])}</a>'] for r in rows], 2).replace('class="tb"', 'class="tb dsc"')

    def credits(self, keys):
        L = [self.P[x] for x in keys if x in self.P]
        return (f'<details class="crs" data-noshare><summary>{self.T("头像出处", "Picture credits")}</summary><p>' + self.T("头像来自维基共享资源，裁成了方形。", "Pictures from Wikimedia Commons, cropped to a square. ")
                + self.T("；", "; ").join(f'{esc(p["name"])}: <a href="{esc(p["page"])}" target="_blank" rel="noopener">{esc(p["artist"])}</a>, {esc(p["license"])}' for p in L) + "</p></details>")

    # ------------------------------------------------------------ YouTube
    def rows_yt(self):
        R, today = [], dt.date.today()
        A = {k: h for k, h in self.D.get("api", {}).items() if h and (today - dt.date.fromisoformat(h[-1][0])).days <= 30}      # YouTube's figures may not be shown once they are older than that
        for r in self.C["yt_hand"]:                                      # finance and politics channels without a wiki page, copied by hand with the source
            a = A.get("h:" + r["k"])
            if a:
                v = api_views(a)
                r = {k: x for k, x in r.items() if k not in (("per", "n", "mv") if v else ())} | dict(d=a[-1][0], s=a[-1][1])
            elif "d" not in r or (today - dt.date.fromisoformat(r["d"])).days > OLD:
                continue
            lo, hi = rate(self.C, r["t"], r["land"], r["l"], "L" if a and v else "V")
            m = v if a and v else (r["mv"], r) if r.get("mv") else None
            R.append(dict(key="h:" + r["k"], name=r["zh" if self.zh else "en"], alt=r["en"] + " " + r["zh"], typ=r["t"], land=r["land"], lang=r["l"], form="V", day=r["d"], subs=r["s"], views=a[-1][2] if a else 0, m=m, avg=None, hand=None if a and (v or not m) else r, api=bool(a),
                          lo=m and m[0] / 1000 * lo, hi=m and m[0] / 1000 * hi, url="https://www.youtube.com/" + quote(r["u"], safe="@/") if r["u"] else "https://www.youtube.com/results?search_query=" + quote_plus(r["zh"])))
        for w, page, en, zh, typ, land, lang, form in self.C["youtube"]:
            key = f"{w}:{page}"
            h, a = self.D["yt"].get(key) or [], A.get(key)
            if a:
                h = [x for x in h if x[0] < a[-1][0]] + [a[-1]]
            if not h or (today - dt.date.fromisoformat(h[-1][0])).days > OLD:
                continue
            m = (a and api_views(a)) or month_views(h)
            y = None if m else self.D.get("since", {}).get(key)
            if y:
                m = h[-1][2] / max(12, (dt.date.fromisoformat(h[-1][0]) - dt.date(y, 7, 1)).days / 30), y
            lo, hi = rate(self.C, typ, land, lang, form)
            R.append(dict(key=key, name=zh if self.zh else en, alt=en + " " + zh, typ=typ, land=land, lang=lang, form=form, day=h[-1][0], subs=h[-1][1], views=h[-1][2], m=m, avg=y, api=bool(a),
                          lo=m[0] / 1000 * lo if m else None, hi=m[0] / 1000 * hi if m else None, url=self.D["url"].get(key) or "https://www.youtube.com/results?search_query=" + quote_plus(en)))
        for r in R:
            r["mid"] = math.sqrt(r["lo"] * r["hi"]) if r["m"] else 0
            if r["avg"]:
                r["mid"] /= 1e8                                          # a past average says little about today: below every recent figure, in its own order
        return sorted(R, key=lambda r: (-r["mid"], -r["subs"]))

    def youtube(self):
        T, C = self.T, self.C
        z = "zh" if self.zh else "en"
        R = self.rows_yt()
        self.asof = max(r["day"] for r in R)
        top, tz = R[0], [r for r in R if r["lang"] == "zh"]
        cz, big = tz[0], max(R, key=lambda r: r["subs"])
        tv = max((r for r in R if r["m"] and not r["avg"]), key=lambda r: r["m"][0])
        body = []
        for i, r in enumerate(R):
            tl, ll = TYPE[r["typ"]][0 if self.zh else 1], LAND[r["land"]][0 if self.zh else 1]
            m = r["m"]
            hand = r.get("hand")
            if hand and m:
                when = T(f"每期 {self.n(hand['per'])} × {hand['n']:g} 期", f"{self.n(hand['per'])} a video × {hand['n']:g}") if "per" in hand else T(f"到 {r['day'][2:7].replace('-', '/')} 一年平均", f"year to {r['day'][2:7].replace('-', '/')}")
            else:
                when = "" if not m else T(f"{r['avg']} 年至今平均", f"average since {r['avg']}") if r["avg"] else f'{m[1][5:].replace("-", "/")}–{m[2][5:].replace("-", "/")}' if (dt.date.fromisoformat(m[2]) - dt.date.fromisoformat(m[1])).days < 28 else f'{m[1][2:7].replace("-", "/")}–{m[2][2:7].replace("-", "/")}'
            cells = [str(i + 1), self.who(r["key"], r["name"], f'{tl} · {ll}' if ll else tl, r["url"]), f'{self.n(r["subs"])}<small>' + (f'<a href="{esc(hand["src"])}" target="_blank" rel="noopener">{r["day"]}</a>' if hand and not r["api"] else r["day"]) + "</small>",
                     f'{self.n(m[0])}<small>{when}</small>' if m else "—", self.n(r["views"]) if r["views"] else "—",
                     f'<b{" class=av" if r["avg"] else ""}>{self.rng(r["lo"], r["hi"])}</b><small>{T("一年约 ", "a year: ")}{self.rng(r["lo"] * 12, r["hi"] * 12)}</small>' if m else "—"]
            a = f'data-z="{r["lang"]}" data-t="{r["typ"]}" data-q="{esc((r["alt"] + " " + tl + " " + " ".join(LAND[r["land"]])).lower())}" data-i="{r["mid"]:.4g}" data-s="{r["subs"]}" data-m="{m[0] if m else 0:.0f}" data-v="{r["views"]}"'
            body.append((a, cells))
        hd = [("#", "", ""), (T("频道", "Channel"), "l", ""), (T("粉丝", "Subscribers"), "ks", "s"), (T("近期每月播放", "Views a month"), "km", "m"), (T("总播放", "Total views"), "kv", "v"), (T("估算月收入", "Estimated a month"), "", "i")]
        types = self.kinds(R, "typ")
        self.top = top
        h = k.head(T("YouTube 博主收入排行", "What YouTube creators earn"),
                   T(f"截至 {self.day(self.asof, True)}，{top['name']} 的 YouTube 分成估算每月 <b>{self.rng(top['lo'], top['hi'])}</b>，在 {len(R)} 个频道里排第一；中文区 {len(tz)} 个频道里第一是{sp(cz['name'])}，每月 <b>{self.rng(cz['lo'], cz['hi'])}</b>。粉丝和播放量是公开数字，收入是我们按播放量估算的，不含带货、赞助和自有品牌。",
                     f"As of {self.day(self.asof, True)}, {top['name']} leads {len(R)} channels with an estimated <b>{self.rng(top['lo'], top['hi'])}</b> a month from YouTube; {cz['name']} leads the {len(tz)} Chinese-language channels with <b>{self.rng(cz['lo'], cz['hi'])}</b>. Subscribers and views are public figures; income is our estimate from views, without sponsors, merchandise or other businesses."),
                   self.rng(top["lo"], top["hi"]), T(f"第一名 {top['name']} 估算月收入", f"a month, estimated: {top['name']}, first"))
        h += (f'<section class="rks"><h2 class="vh">{T("排行", "Ranking")}</h2>' + self.controls([("i", T("估算收入", "Estimated income")), ("s", T("粉丝", "Subscribers")), ("m", T("近期每月播放", "Views a month")), ("v", T("总播放", "Total views"))], len(R), len(tz), types, T("搜索名字或地区", "Search a name or country"))
              + self.rank(hd, body) + "</section>" + self.firsts(R, types, "typ", "lang"))
        # how it is worked out
        names = {}
        for t, (lo, mid, hi) in C["rpm"].items():
            if t in dict(types):
                names.setdefault((lo, mid, hi), []).append(TYPE[t][0 if self.zh else 1])
        rp = [[T("、", ", ").join(v), "${:.2f}–${:.2f}".format(*rate(C, next(t for t in C["rpm"] if tuple(C["rpm"][t]) == (a, b, c)), "US", "en", "V"))] for (a, b, c), v in sorted(names.items(), key=lambda x: -x[0][1])]
        chk = C["check"]
        lt = rate(C, "tech", "CA", "en", "L")
        h += self.two((T("收入怎么算", "How income is worked out"),
                       "<p>" + T("月收入 = 近期每月播放 × 千次播放收入。千次播放收入按内容类型取，已扣掉 YouTube 的分成；拉美、土耳其、东南亚和印度的频道按当地广告价打折；短视频只按长视频的 1.5% 到 5% 算。赞助、带货、会员和打赏都不在内，所以总收入会更高。",
                                 "Income = views a month × the rate for a thousand views. The rate depends on the kind of channel and is after YouTube’s cut. Channels in Latin America, Turkey, South-East Asia and India get a discount for local ad prices, and Shorts count at 1.5% to 5% of the long-video rate. Sponsors, merchandise, memberships and tips are not included, so a creator’s total income is higher.") + "</p><p>"
                       + T("近期每月播放 = 两个日期的总播放量之差，折成 30 天，日期写在数字下面。没有维基页的频道，多为财经和时政，用名录里过去 12 个月的长视频播放，或每期平均播放乘以每月更新期数，点日期看出处。只有一次读数的频道用开播以来的平均数，收入用灰字，排在后面。一个频道的真实收入落在区间外是正常的。",
                           "Views a month = the difference between two dated totals, scaled to 30 days; the dates are under the figure. Channels without a Wikipedia page, mostly finance and politics, use a directory’s long-video views of the last 12 months, or average views a video times videos a month; the date links to the source. A channel with one reading so far gets its average since it started; its income is in grey and ranked below the others. A channel’s real income can well fall outside its range.") + "</p><p>"
                       + T(f"验证：Linus Tech Tips 自己公开过，播放最高时每月约 6,000 万次、广告收入 12 万到 15 万美元；用同样的算法是 {self.rng(6e4 * lt[0], 6e4 * lt[1])}。",
                           f"A check: Linus Tech Tips said that at its peak it had about 60 million views a month and $120,000 to $150,000 of ad income; the same sum gives {self.rng(6e4 * lt[0], 6e4 * lt[1])}.") + "</p>"),
                      (T("每千次长视频播放的收入", "Income per thousand long-video views"),
                       k.table([T("类型", "Kind"), T("英文和中文频道", "English and Chinese channels")], rp) + f'<p class="nt">{T("依据 ", "Based on ")}<a href="{C["rpm_src"][1]}" target="_blank" rel="noopener">{T("AIR Media-Tech 300 个频道的后台数据", "studio data of 300 channels, AIR Media-Tech")}</a>{T("（2025 年 5 月到 2026 年 5 月），取中位数上下。", " (May 2025 to May 2026), around the median.")}{T("财经类和英文、中文频道的水平按 ", " Finance, and the level of English and Chinese channels, follow ")}<a href="{C["rpm_src2"][1]}" target="_blank" rel="noopener">{T("VIDIO 收集的博主公开收入", "the creator disclosures collected by VIDIO")}</a>{T("（2026 年 11 月）和中文博主公开的后台数据校准：约为全球平均的 1.8 倍，儿童频道除外。", " (November 2026) and Chinese creators’ own studio figures: about 1.8 times the world average, children’s channels aside.")}</p>'))
        h += k.sec(T("公开过的收入", "Income that has been made public"), T("博主自己说的，和媒体估算的全部收入。和上面的估算不是一回事：全部收入包括公司、赞助和带货。", "What creators said themselves, and what the press estimates for all their businesses together, which is a different thing from the YouTube income above."), self.disclosed(C["disclosed_yt"]))
        qas = [(T("YouTube 上收入最高的博主是谁？", "Which YouTube creator earns the most?"),
                T(f"按播放量估算，{top['name']} 的 YouTube 分成最高，每月约 {self.rng(top['lo'], top['hi'])}（{top['day']} 的数据）。算上公司和赞助，福布斯估算 MrBeast 一年总收入约 3 亿美元，也是第一。",
                  f"By our estimate from views, {top['name']}: about {self.rng(top['lo'], top['hi'])} a month from YouTube itself (figures of {top['day']}). Counting all businesses, Forbes puts MrBeast first with about $300 million in a year.")),
               (T("中文区谁的 YouTube 收入最高？", "Who earns the most among Chinese-language channels?"),
                T(f"估算最高的是{sp(cz['name'])}，每月约 {self.rng(cz['lo'], cz['hi'])}；其后是{'、'.join(r['name'] for r in tz[1:4])}。", f"{cz['name']} by our estimate, about {self.rng(cz['lo'], cz['hi'])} a month, followed by {', '.join(r['name'] for r in tz[1:4])}.")),
               (T("粉丝最多和播放最多的是谁？", "Who has the most subscribers and views?"),
                T(f"粉丝最多的是 {big['name']}，{self.n(big['subs'])}。近期每月播放最多的是 {tv['name']}，约 {self.n(tv['m'][0])} 次。", f"{big['name']} has the most subscribers, {self.n(big['subs'])}. {tv['name']} has the most views lately, about {self.n(tv['m'][0])} a month.")),
               (T("一百万播放能赚多少？", "What do a million views pay?"),
                T("长视频全球中位数约 2,300 美元，英文频道约 4,200 美元；中文财经和知识类博主公开过的在 3,000 到 13,000 美元之间；儿童内容约 330 美元；短视频一般只有几十到一百多美元。", "About $2,300 for long videos at the world median and $4,200 for English-language channels; Chinese finance and education creators have shown $3,000 to $13,000; children’s videos pay around $330, and Shorts usually tens of dollars to a little over a hundred."))]
        note = T("粉丝和播放量来自维基百科各博主页面（CC BY-SA 4.0）；没有维基页的来自 Streamforge、添达目录、中美舆论观察和 OrbitVibe。不收在任政界人物、政党、电视台、报社、唱片公司和影视明星。", "Subscribers and views from the creators’ Wikipedia pages (CC BY-SA 4.0); for channels without one, from Streamforge, Timway, ttn456.com and OrbitVibe. Politicians in office, parties, broadcasters, newspapers, record labels and film stars are not listed.")
        if any(r["api"] for r in R):
            note = T("粉丝和播放量每天从 YouTube 官方接口更新，个别频道来自维基百科（CC BY-SA 4.0）或公开名录。收入、分类和排名由珍兴资本估算，不是 YouTube 的数据，也未经 Google 认可。不收在任政界人物、政党、电视台、报社、唱片公司和影视明星。", "Subscribers and views come daily from YouTube API Services, for a few channels from Wikipedia (CC BY-SA 4.0) or published directories. Income, kinds and ranks are ZX Capital’s own estimates; they are not YouTube data and are not approved by Google. Politicians in office, parties, broadcasters, newspapers, record labels and film stars are not listed.")
        h += k.faq(qas, self.zh) + k.foot(note, [(BASE + "x.html", T("X 博主收入排行", "X creators")), ("/industry/", T("行业研究", "Industry research"))], self.zh).replace("</section>", self.credits([r["key"] for r in R]) + "</section>")
        return self.write(BASE, T("YouTube 博主收入排行：粉丝、播放量和估算月收入，含中文区", "YouTube creator income ranking: subscribers, views, estimated earnings"),
                          T(f"{len(R)} 个 YouTube 频道的收入排行：粉丝数、近期每月播放和估算月收入，可按财经、时政、科技等类别看，也可单看中文区 {len(tz)} 个频道。第一名 {top['name']} 估算每月 {self.rng(top['lo'], top['hi'])}。数据到 {self.asof}。",
                            f"{len(R)} YouTube channels ranked by estimated income, by kind (finance, politics, tech, gaming) with subscribers and monthly views, and a list of {len(tz)} Chinese-language channels. First: {top['name']}, about {self.rng(top['lo'], top['hi'])} a month. Data to {self.asof}."), h, qas)

    # ------------------------------------------------------------ X
    def src(self, r):
        """The day of a follower count, linked to where it was published if it was copied by hand."""
        return f'<a href="{esc(r["s"])}" target="_blank" rel="noopener">{r["day"]}</a>' if r.get("n") and r["n"][0] == r["day"] else r["day"]

    def x(self):
        T, C = self.T, self.C
        a, b, f = fit(C["x_fit"])
        R = []
        for r in C["x"]:
            d = self.D["x"].get(r["h"].lower())
            if not d:
                continue
            m = a * (d[1] / 1e6) ** b if r["e"] else None
            R.append(dict(r, day=d[0], fo=d[1], mid=m or 0, lo=m and m / f, hi=m and m * f, name=r["zh"] if self.zh else r["en"]))
        R.sort(key=lambda r: (-r["fo"]))
        self.asof = max(r["day"] for r in R)
        tz = [r for r in R if r["l"] == "zh"]
        E = [r for r in R if r["mid"]]
        body = []
        for i, r in enumerate(R):
            tl = TYPE[r["t"]][0 if self.zh else 1]
            cells = [str(i + 1), self.who("x:" + r["h"].lower(), r["name"], f'@{r["h"]} · {tl}', "https://x.com/" + r["h"]), f'{self.n(r["fo"])}<small>{self.src(r)}</small>',
                     self.n(r["v"]) if r.get("v") else "—",
                     f'<b>{self.rng(r["lo"], r["hi"])}</b><small>{T("一年约 ", "a year: ")}{self.rng(r["lo"] * 12, r["hi"] * 12)}</small>' if r["mid"] else f'<span class="na">{T("不估算", "Not estimated")}</span><small>{r["no_zh" if self.zh else "no_en"]}</small>']
            at = f'data-z="{r["l"]}" data-t="{r["t"]}" data-q="{esc((r["en"] + " " + r["zh"] + " " + r["h"] + " " + tl).lower())}" data-i="{r["mid"]:.0f}" data-s="{r["fo"]}" data-m="{r.get("v", 0)}"'
            body.append((at, cells))
        hd = [("#", "", ""), (T("账号", "Account"), "l", ""), (T("粉丝", "Followers"), "ks", "s"), (T("每条帖子浏览", "Views a post"), "km", "m"), (T("估算月收入", "Estimated a month"), "", "i")]
        types = self.kinds(R, "t")
        t0 = E[0]
        h = k.head(T("X 博主收入排行", "What X creators earn"),
                   T(f"截至 {self.day(self.asof, True)}，{len(R)} 个账号里粉丝最多的是{sp(R[0]['name'])}（<b>{self.n(R[0]['fo'])}</b>），估算 X 分成最高的是 {t0['name']}，每月 <b>{self.rng(t0['lo'], t0['hi'])}</b>；中文区 {len(tz)} 个账号里粉丝最多的是{sp(tz[0]['name'])}（<b>{self.n(tz[0]['fo'])}</b>）。收入按粉丝数估算，前提是参加分成并经常发原创，不含广告和付费订阅。",
                     f"As of {self.day(self.asof, True)}, {R[0]['name']} has the most followers of {len(R)} accounts (<b>{self.n(R[0]['fo'])}</b>) and {t0['name']} the highest estimated pay from X, <b>{self.rng(t0['lo'], t0['hi'])}</b> a month; {tz[0]['name']} leads the {len(tz)} Chinese-language accounts (<b>{self.n(tz[0]['fo'])}</b>). Income is estimated from followers, for accounts that take part and post original work often, without sponsors or subscriptions."),
                   self.rng(a / f, a * f), T("一百万粉丝的账号，估算每月分成", "a month for an account with a million followers"))
        h += (f'<section class="rks"><h2 class="vh">{T("排行", "Ranking")}</h2>' + self.controls([("s", T("粉丝", "Followers")), ("i", T("估算收入", "Estimated income")), ("m", T("每条帖子浏览", "Views a post"))], len(R), len(tz), types, T("搜索名字或账号", "Search a name or handle")) + self.rank(hd, body) + "</section>" + self.firsts([r for r in R if r["mid"]] , types, "t", "l"))
        pts = [[f"{p[2]}", T(f"{p[0] * 100:.0f} 万", f"{p[0]:g}M"), f"${p[3]:,}", f"${two(p[1]):,.0f}", self.usd(a * p[0] ** b)] for p in sorted(C["x_fit"], key=lambda p: -p[0])]
        h += self.two((T("收入怎么算", "How income is worked out"),
                       "<p>" + T(f"X 不公布单价。五个账号在 2023 年 7 月同时公开过收款额，当时的粉丝数也有报道，我们用它们画出粉丝和收入的关系：粉丝多一倍，收入约多 {(2 ** b - 1) * 100:.0f}%。区间是这五个账号的偏离程度，上下各 {f:.1f} 倍。",
                                 f"X publishes no rate. Five accounts made their payouts public in July 2023, with follower counts reported at the time; we draw the line through them: twice the followers, about {(2 ** b - 1) * 100:.0f}% more income. The range is how far those five are from the line, a factor of {f:.1f} either way.") + "</p><p>"
                       + T("2026 年 9 月起，X 用“原创内容奖励”取代了广告分成，只算付费用户在首页看到的原创帖，转载和搬运不计。据报道 2026 年的奖金池比上年多一倍以上，现在的数字可能比估算高。",
                           "In September 2026 X replaced ad revenue sharing with Original Content Rewards, which counts only original posts seen by paying users in their home feed. The 2026 pool is reported to be more than twice last year’s, so today’s figures may be higher than these.") + "</p><p>"
                       + T("每条帖子浏览是中位数，只有加密类账号有公开统计（Flexe，2026 年 11 月）；其他账号的发帖量和曝光量 X 只对付费接口开放。所有账号用同一个公式，只有马斯克不估算，因为平台是他的。", "Views a post are medians, published for crypto accounts only (Flexe, November 2026); for others X opens post counts and impressions only to its paid interface. One formula is used for everyone; only Elon Musk is not estimated, since he owns the platform.") + "</p>"),
                      (T("用来估算的五笔公开收款", "The five public payouts behind the estimate"),
                       k.table([T("账号", "Account"), T("当时粉丝", "Followers then"), T("公开的收款", "Payout"), T("折合每月", "A month"), T("按公式算", "By the line")], pts)
                       + f'<p class="nt">{T("收款是 2023 年 2 月到 7 月累计，按 5 个月折算。", "Payouts covered February to July 2023, taken as five months. ")}<a href="{C["x_src"]}" target="_blank" rel="noopener">TechCrunch</a>{T("、", ", ")}<a href="{C["x_src2"]}" target="_blank" rel="noopener">Salon</a></p>'))
        h += k.sec(T("公开过的收款", "Payouts that have been made public"), T("单笔收款差别很大：一条爆款视频可以抵普通账号很多年。", "Single payouts differ enormously: one hit video can pay what an ordinary account makes in years."), self.disclosed(C["disclosed_x"]))
        tzn = [r for r in tz if r["mid"]]
        qas = [(T("X 上一百万粉丝能赚多少？", "What does a million followers earn on X?"),
                T(f"按公开过的收款推算，经常发原创并参加分成的账号每月大约 {self.rng(a / f, a * f)}，不含广告合作和订阅。", f"Going by payouts that were made public, about {self.rng(a / f, a * f)} a month for an account that posts original work often and takes part, before sponsors and subscriptions.")),
               (T("这里收录的中文区 X 账号，谁粉丝最多？", "Which Chinese-language accounts on this list have the most followers?"),
                T("、".join(f"{r['name']}（{self.n(r['fo'])}）" for r in tz[:5]) + "。", ", ".join(f"{r['name']} ({self.n(r['fo'])})" for r in tz[:5]) + ".")),
               (T("X 分成现在怎么算？", "How does X pay creators now?"),
                T("2026 年 9 月起按“原创内容奖励”付款，每两周一次，只算付费用户在首页看到的原创帖。需要付费订阅、500 个认证粉丝，90 天内首页认证曝光 50 万次。", "Since September 2026 through Original Content Rewards, every two weeks, for original posts seen by paying users in the home feed. It takes a paid plan, 500 verified followers and 500,000 verified home-feed impressions in 90 days."))]
        note = T("粉丝数来自 Wikidata（CC0）、维基百科（CC BY-SA 4.0）和公开的名录、报道，点日期看出处。不收在任政界人物、政党、电视台和报社。", "Followers from Wikidata (CC0), Wikipedia (CC BY-SA 4.0) and published directories and reports; the date links to the source. Politicians in office, parties, broadcasters and newspapers are not listed.")
        h += k.faq(qas, self.zh) + k.foot(note, [(BASE, T("YouTube 博主收入排行", "YouTube creators")), ("/industry/", T("行业研究", "Industry research"))], self.zh).replace("</section>", self.credits(["x:" + r["h"].lower() for r in R]) + "</section>")
        return self.write(BASE + "x.html", T("X（推特）博主收入排行：粉丝数和估算月收入，含中文区", "X (Twitter) creator income ranking: followers and estimated earnings"),
                          T(f"{len(R)} 个 X 账号的粉丝数和估算月收入，可按财经、时政、加密等类别看，也可单看中文区 {len(tz)} 个账号。按公开收款推算，一百万粉丝每月约 {self.rng(a / f, a * f)}。数据到 {self.asof[:7]}。",
                            f"{len(R)} X accounts with followers and estimated monthly income, {len(tz)} of them in Chinese. Going by public payouts, a million followers earn about {self.rng(a / f, a * f)} a month. Data to {self.asof[:7]}."), h, qas)


def card(lang):
    """For the industry hub: (bars, figure, line under it)."""
    C, D = load("content", "creators.json"), load("data", "creators.json")
    c = Creators(lang, C, D, {})
    R = c.rows_yt()
    r = R[0]
    return [x["mid"] for x in R[:14]][::-1], c.rng(r["lo"], r["hi"]), c.T(f"{r['name']} 估算月收入 · 下方为前 14 名", f"{r['name']}, estimated a month · bars: the first 14")


def main():
    g.OUT = ROOT
    C, D = load("content", "creators.json"), load("data", "creators.json")
    P = load("assets", "creators", "credits.json")
    out = []
    for lang in ("en", "zh"):
        c = Creators(lang, C, D, P)
        out += [c.youtube(), c.x()]
    print("wrote", *out)


if __name__ == "__main__":
    main()
