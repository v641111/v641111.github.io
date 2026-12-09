"""蚶江问卜: /fortune/ and /zh/fortune/ from assets/fortune/template.html.

    python scripts/gen_fortune.py

The page is static; readings come from the Cloudflare Worker in workers/fortune/.
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets", "fortune")

BRUSH = "古地心诚自灵定杯先知空蚶江问卜欧氏谢宗祠求签第上中下吉平事业财富姻缘要算命吗生辰八字入镇祖德流芳远宗功世泽长0123456789"

TEXT = {
    "zh": dict(
        HTMLLANG="zh-CN", LANG="zh", PATH="/zh/fortune/",
        TITLE="蚶江问卜 · 八字求签 | ZX Capital",
        DESC="走进泉州石狮蚶江的老街广场，在蚶江古地的签摊跋桮求签，由 AI 按你的公历生辰排八字、写签诗，问事业、财富、姻缘。仅供娱乐。",
        TOOLS="/zh/calculator/", BACK="工具", MUSIC="背景音乐", OTHER="/fortune/", OTHERLABEL="EN",
        BIGTITLE="蚶江", SUBTITLE="泉州 · 石狮 · 海边古镇", ENTER="入镇", NOTE="建议打开声音 · 仅供娱乐",
        HINT="点击画面 · 问一支签",
        ASKTITLE="要算命吗？", ASKLEAD="蚶江古地的这个签摊，摆了几十年了。<br>想问哪一件事？",
        T1="事业", T1S="前程 · 升迁 · 转行", T2="财富", T2S="进财 · 守财 · 机缘", T3="姻缘", T3S="桃花 · 婚配 · 感情",
        LATER="先在广场走走",
        BIRTHTITLE="生辰八字", BIRTHLEAD="请按公历（西元）填写出生时间，<br>系统会按节气换算成八字。",
        DATE="出生日期（公历）", TIME="出生时间", GENDER="性别", MALE="男", FEMALE="女", TZ="出生地时区",
        TZNOTE="八字按出生地当地时间排。不记得时辰也可以，只以年、月、日三柱论。",
        ASKBTN="求签", BACKPLAZA="回到广场",
    ),
    "en": dict(
        HTMLLANG="en", LANG="en", PATH="/fortune/",
        TITLE="Hanjiang Fortune Lots: a Four Pillars Reading | ZX Capital",
        DESC="Walk into the old square of Hanjiang, a seaside town in Quanzhou, cast the moon blocks at the old Hanjiang lot stall and draw a lot. AI reads your Four Pillars chart on career, wealth or love. For fun only.",
        TOOLS="/calculator/", BACK="Tools", MUSIC="Music", OTHER="/zh/fortune/", OTHERLABEL="中文",
        BIGTITLE="蚶江", SUBTITLE="HANJIANG · QUANZHOU · BY THE SEA", ENTER="Enter", NOTE="Best with sound · for fun only",
        HINT="Tap the square · draw a lot",
        ASKTITLE="Your fortune?", ASKLEAD="This lot stall in old Hanjiang has been here for decades.<br>What would you like to ask about?",
        T1="事业", T1S="Career", T2="财富", T2S="Wealth", T3="姻缘", T3S="Love",
        LATER="Keep wandering",
        BIRTHTITLE="生辰", BIRTHLEAD="Enter your birth date and time (Gregorian).<br>It is converted to a Four Pillars chart by the solar terms.",
        DATE="Date of birth", TIME="Time of birth", GENDER="Gender", MALE="Male", FEMALE="Female", TZ="Time zone of birthplace",
        TZNOTE="The chart uses local time where you were born. If you don't know the hour, the reading uses three pillars.",
        ASKBTN="求签", BACKPLAZA="Back to the square",
    ),
}


def site_head():
    """Favicons and the GA4 / Cloudflare analytics block shared by every page."""
    sys.path.insert(0, ROOT)
    argv, sys.argv = sys.argv, ["gen_fortune"]
    cwd = os.getcwd()
    os.chdir(ROOT)
    import generate_site as g  # noqa: E402
    os.chdir(cwd)
    sys.argv = argv
    return g.ICONS + g.ANALYTICS


def main():
    head = site_head()
    tpl = open(os.path.join(A, "template.html"), encoding="utf-8").read()
    v = hashlib.md5(b"".join(open(os.path.join(A, f), "rb").read() for f in sorted(os.listdir(A)))).hexdigest()[:8]
    for lang, t in TEXT.items():
        h = tpl
        for k, val in dict(t, V=v, BRUSHTEXT=BRUSH).items():
            h = h.replace("{{" + k + "}}", val)
        h = h.replace("</head>", head + "</head>", 1)
        assert "{{" not in h, h[h.index("{{"):h.index("{{") + 30]
        out = os.path.join(ROOT, t["PATH"].strip("/"), "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(h)
    print("wrote /fortune/ /zh/fortune/")


if __name__ == "__main__":
    main()
