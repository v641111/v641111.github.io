# -*- coding: utf-8 -*-
"""/green-card/ and /zh/green-card/: green card cut-off dates, and when a given priority date may be reached.

    python scripts/visa_data.py    adds the newest Visa Bulletin to data/visa.json
    python scripts/gen_visa.py     writes the two pages (offline)

The estimate itself runs in assets/zx/green-card.js; how it is worked out is described in visa_data.py.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_visa"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import visa_data as vd  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, URL = "https://zxcapitalgroup.com", "/green-card/"
AREA = {"CN": ("中国大陆", "China"), "IN": ("印度", "India"), "MX": ("墨西哥", "Mexico"), "PH": ("菲律宾", "Philippines"), "ROW": ("其他地区", "Elsewhere")}


def tabs(cur, zh):
    """The three pages under this heading (gen_visa_work.py writes the other two)."""
    p, T = "/zh" if zh else "", lambda a, b: a if zh else b
    L = [(URL, T("绿卡排期", "Green card dates")), (URL + "h1b.html", T("H-1B 工签", "H-1B")), (URL + "perm.html", T("PERM 申请", "PERM"))]
    home, name = T("首页", "Home"), dict(L)[cur]
    return (f'<div class="bar1"><div class="cr"><a href="{p}/">{home}</a><span>/</span>{name}</div><nav class="btb" aria-label="{T("绿卡工签", "Green card and visa")}">'
            + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{n}</a>' for u, n in L) + "</nav></div>")


def build(lang, d):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path, n = p + URL, vd.number(d["last"]) + 1
    y, m = d["last"].split("-")
    mon = T(f"{y} 年 {int(m)} 月", f"{vd.MONTHS[int(m) - 1]} {y}")
    here = "CN" if zh else "IN"

    def at(k, c, a, back=0):
        return next((v for i, v in reversed(d["hist"][k][c][a]) if i < n - back), None)

    def say(v):
        if v in ("C", None):
            return T("无需排队", "current")
        if v == "U":
            return T("暂停", "paused")
        a, b, c = v.split("-")
        return T(f"{a} 年 {int(b)} 月 {int(c)} 日", f"{vd.MONTHS[int(b) - 1][:3]} {int(c)}, {a}")

    def line(k, cats, a):
        return T("，", ", ").join(f"{c.replace('EB', 'EB-')} {say(at(k, c, a))}" for c in cats)

    eb, fam = ("EB1", "EB2", "EB3"), ("F1", "F2A", "F2B", "F3", "F4")
    title = T("绿卡排期", "Green Card Dates")
    use = d["use"].get(d["last"])
    names = {"FA": T("表 A", "chart A"), "DF": T("表 B", "chart B")}
    if use and use[0] and use[0] == use[1]:
        rule = T(f"在美国境内递交 I-485，移民局 {int(m)} 月看{names[use[0]]}。", f"To file an I-485 inside the US, USCIS goes by {names[use[0]]} for {mon}.")
    elif use and all(use):
        rule = T(f"在美国境内递交 I-485，移民局 {int(m)} 月职业类看{names[use[1]]}，亲属类看{names[use[0]]}。", f"To file an I-485 inside the US in {mon}, USCIS goes by {names[use[1]]} for employment and {names[use[0]]} for family cases.")
    else:
        rule = T("在美国境内递交 I-485 看哪张表，由移民局每月公布。", "USCIS announces each month which chart applies to an I-485 filed inside the US.")
    lead = T(f"{mon}的签证公告。优先日早于表里的日期，就轮到你了。", f"The {mon} Visa Bulletin. A priority date earlier than the one listed has been reached.")
    warn = T("国务院在这期公告里说明，近几个月日期前进较多，是因为移民签证发放量下降；如果需求回升，日期可能倒退。",
             " The State Department says dates moved up in recent months because fewer immigrant visas were being issued, and that they may go back if demand picks up.") if d.get("warn") else ""
    ex = "，".join(f"{c.replace('EB', 'EB-')} 表 A {say(at('FA', c, 'CN'))}" for c in eb)
    q = d["q"]["CN" if zh else "IN"]["18"]
    cn = AREA[here][0 if zh else 1]
    qas = [(T("表 A 和表 B 有什么区别？", "What is the difference between chart A and chart B?"),
            T("表 A 是最终裁定日期，优先日早于它，绿卡才能批下来。表 B 是递交日期，优先日早于它，可以先把材料交上去。人在美国境内时，只有移民局宣布当月接受表 B，才能按表 B 递交 I-485；递交后可以申请工卡和回美证，但绿卡仍要等表 A 排到。",
              "Chart A lists final action dates: a green card can be issued once your priority date is earlier. Chart B lists dates for filing: you may hand in the paperwork once your priority date is earlier. Inside the US you can file an I-485 by chart B only in months when USCIS accepts it. After filing you can apply for a work permit and travel document, but the green card still waits for chart A.")),
           (T("优先日是哪一天？", "What is my priority date?"),
            T("要做 PERM 的职业类申请，是劳工部收到 PERM 的那天。EB-1 和 NIW 这类不用 PERM 的，是移民局收到 I-140 的那天。亲属类是收到 I-130 的那天。可以在 I-797 批准通知上找到。",
              "With PERM, it is the day the Labor Department received the PERM application. Without PERM, as in EB-1 and NIW, it is the day USCIS received the I-140. For family cases it is the day the I-130 was received. It is printed on the I-797 notice.")),
           (T("国家或地区按国籍算吗？", "Is the country my citizenship?"),
            T("按出生地算，不看国籍。香港、澳门和台湾出生的人不算中国大陆，看「其他地区」。如果配偶出生在别的国家或地区，通常可以改用配偶的出生地。",
              "It goes by place of birth, not citizenship. People born in Hong Kong, Macau or Taiwan do not count under mainland China. If your spouse was born elsewhere, you can usually use your spouse's place of birth.")),
           (T(f"{mon}{cn}排到哪天？", f"Where do dates for {cn} stand in {mon}?"),
            T(f"表 A：{line('FA', eb, here)}。表 B：{line('DF', eb, here)}。亲属类表 A：{line('FA', fam, here)}。", f"Chart A: {line('FA', eb, here)}. Chart B: {line('DF', eb, here)}. Family, chart A: {line('FA', fam, here)}.")),
           (T("预估时间是怎么算的，准吗？", "How is the estimate made, and how good is it?"),
            T(f"用还差的时间，除以这个类别 2015 年 10 月以来的平均前进速度，再按过去的实际情况修正。把同样的算法放回过去每个月检验：以{cn} EB-1 到 EB-3 还差一两年的情况为例，十次里大约有六次，实际等待落在直接估算值的 {q[0]:g} 到 {q[2]:g} 倍之间，页面上的时间范围就是这样来的。排期会突然前进、停住或倒退，每年 10 月换财年时变化最大，所以只能当参考。",
              f"The distance left is divided by the category's average speed since October 2015, then corrected by what happened in the past. The same method was replayed for every past month: for {cn} EB-1 to EB-3 with one to two years to go, the real wait fell between {q[0]:g} and {q[2]:g} times the plain estimate about six times in ten. That is the range shown. Dates can jump, stall or go back, most of all in October when the fiscal year starts, so treat it as a guide.")),
           (T("为什么日期会倒退？", "Why do dates go back?"),
            T("每年的名额有限，单个国家或地区也有上限。申请的人多过剩下的名额时，国务院就把日期往回调，通常发生在财年末的 7 到 9 月，10 月有新名额后再恢复。",
              "Visa numbers are capped each year, in total and per country. When demand runs ahead of what is left, the State Department moves a date back, usually from July to September. It tends to recover in October with the new year's numbers."))]
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>' for i, (a, b) in enumerate(qas))
    seg = lambda i, o: f'<div class="sg" id="{i}">' + "".join(f'<button data-v="{v}"{"" if k else " class=on"}>{t}</button>' for k, (v, t) in enumerate(o)) + "</div>"  # noqa: E731
    order = ["CN", "IN", "MX", "PH", "ROW"] if zh else ["IN", "CN", "MX", "PH", "ROW"]
    field = lambda i: f'<label class="pd">{T("优先日", "Priority date")}<input type="date" id="{i}" min="1985-01-01"></label>'  # noqa: E731
    h = (tabs(URL, zh) + f'<header class="gc"><h1>{title}</h1><p class="st">{lead}{T("", " ")}{rule}</p>'
         f'<div class="cb" id="cb">{seg("ar", [(a, AREA[a][0 if zh else 1]) for a in order])}{seg("kd", [("E", T("职业类", "Employment")), ("F", T("亲属类", "Family"))])}{field("pd")}</div>'
         f'<div class="ln" id="ln"></div><p class="nt">{T("按出生地选。点一行，下面就看这个类别。", "Choose by place of birth. Click a row to see that category below.")}{warn}</p></header>'
         f'<section class="me" id="me"><div class="hd" id="mh"><h2>{T("什么时候轮到我", "When is it my turn")}</h2></div><p class="sub" id="mt"></p>'
         f'<div class="cb">{field("pd2")}{seg("cs", [])}</div><div class="rs" id="rs"></div><div class="ch" id="ch"></div>'
         f'<p class="nt">{T("实线是过去每月排到的日期，断开的地方是当时无需排队，虚线和浅色区域是预估。按过去的检验，实际大约有六成落在这个范围里。排期会突然停住或倒退，仅供参考，不是法律意见。", "Solid lines are past cut-off dates, with gaps when the category was current; dashed lines and shading are the estimate. Judged on the past, about six in ten land inside the range. Dates can stall or go back. For reference only, not legal advice.")}</p></section>'
         f'<section class="light"><h2 id="ht"></h2><table class="hs" id="hs"></table>'
         f'<p class="nt">{T("日期来自美国国务院每月的签证公告，通常在前一个月中旬公布。", "Dates come from the US State Department Visa Bulletin, usually published in the middle of the month before.")}</p></section>'
         f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>{faq}</div></section>')
    data = dict(n=n, last=d["last"], hist=d["hist"], q=d["q"], use=use or [], miss=[vd.number(x) for x in d["miss"]])
    desc = T(f"{mon}绿卡排期表 A 和表 B：中国大陆{ex}。选优先日、类别和出生地，看大约还要等多久。",
             f"{mon} Visa Bulletin charts A and B for employment and family green cards. Enter your priority date, category and country to see roughly how long the wait is.")
    ld = seo.ld({"@type": "WebApplication", "name": title, "description": desc, "url": DOMAIN + path, "applicationCategory": "UtilitiesApplication", "operatingSystem": "Web",
                 "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
                [(T("首页", "Home"), p + "/"), (title, path)], qas, d["updated"][:10])
    zx_ui.page(lang, T(f"绿卡排期 {mon}：表 A、表 B 和排期预估 | 珍兴资本", f"Green card priority dates, {mon}: charts A and B, wait estimate | ZX Capital"),
               desc[:155], path, h, "green-card", data, URL, ld, css=("btabs.css",))


def sitemap():
    f = os.path.join(ROOT, "sitemap.xml")
    s = old = open(f, encoding="utf-8").read()
    for u in (URL, "/zh" + URL):
        if f"<loc>{DOMAIN}{u}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url><loc>{DOMAIN}{u}</loc><changefreq>weekly</changefreq><priority>0.8</priority></url>\n</urlset>")
    if s != old:
        open(f, "w", encoding="utf-8", newline="\n").write(s)


def main():
    g.OUT = ROOT
    d = json.load(open(vd.OUT, encoding="utf-8"))
    for lang in ("en", "zh"):
        build(lang, d)
    sitemap()
    print("wrote /green-card/ and /zh/green-card/")


if __name__ == "__main__":
    main()
