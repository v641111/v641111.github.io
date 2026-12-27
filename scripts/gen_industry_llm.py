# -*- coding: utf-8 -*-
"""The large-model section: /industry/llm/ (overview) and its eleven pages, + /zh/.

    python scripts/gen_industry_llm.py

data/llm_dev.json refreshes by itself once a day (update_llm_dev.py: Epoch AI's index, benchmarks, training runs and chips,
LMArena votes, OpenRouter prices, Hugging Face downloads, Common Crawl). Kept by hand: content/llm.json (techniques, post-training,
deals, court cases, laws, privacy terms) and content/llm_dev.json (the steps of training). Every figure in a heading is worked
out here from the data, so the wording must hold whichever way a number moves. Plain charts are data for assets/zx/plot.js,
dots, lanes, leaderboards and the calculator are in assets/zx/llm.js.
"""
import datetime as dt
import json
import math
import os
import re
import statistics

import gen_industry_tesla as te
import zx_ui

ROOT = te.ROOT
esc = zx_ui.esc
BASE = "/industry/llm/"
DOMAIN = "https://zxcapitalgroup.com"
# (path, English, Chinese); the menu's third level has the same list (MENU in assets/zx/zx.js)
PAGES = [(BASE, "Overview", "总览"), (BASE + "ranking.html", "Rankings", "模型排名"), (BASE + "pace.html", "Pace", "更新速度"), (BASE + "flagship.html", "Flagships", "旗舰模型"), (BASE + "open.html", "Open Models", "开源模型"),
         (BASE + "training.html", "Pre-training", "预训练"), (BASE + "posttrain.html", "Post-training", "微调与后训练"), (BASE + "data.html", "Training Data", "训练数据"), (BASE + "infra.html", "Inference", "推理与基建"),
         (BASE + "multimodal.html", "Multimodal", "多模态"), (BASE + "safety.html", "Safety & Privacy", "安全与隐私"), (BASE + "frontier.html", "New Techniques", "前沿技术")]
sec, svg, ctl, tiles, bars, table, head, faq, foot, pct, cls = te.sec, te.svg, te.ctl, te.tiles, te.bars, te.table, te.head, te.faq, te.foot, te.pct, te.cls
AM, SK, VI, PI, GR = "#f2b56b", "#7cd6f0", "#a684e6", "#e08bc6", "#8487b3"
# maker on Epoch's index: (key, Chinese, English, prefixes at OpenRouter)
LAB = {"OpenAI": ("OpenAI", "OpenAI", ("openai",)), "Anthropic": ("Anthropic", "Anthropic", ("anthropic",)), "Google DeepMind": ("谷歌", "Google", ("google",)), "Google": ("谷歌", "Google", ("google",)), "Meta AI": ("Meta", "Meta", ("meta", "meta-llama")), "xAI": ("xAI", "xAI", ("x-ai",)),
       "Alibaba": ("阿里（通义千问）", "Alibaba (Qwen)", ("qwen",)), "DeepSeek": ("深度求索", "DeepSeek", ("deepseek",)), "Moonshot": ("月之暗面（Kimi）", "Moonshot (Kimi)", ("moonshotai",)), "Z.ai (Zhipu AI)": ("智谱（GLM）", "Z.ai (GLM)", ("z-ai",)), "Tencent": ("腾讯（混元）", "Tencent (Hy)", ("tencent",)),
       "MiniMax": ("MiniMax", "MiniMax", ("minimax",)), "ByteDance": ("字节（豆包）", "ByteDance (Seed)", ("bytedance", "bytedance-seed")), "Mistral AI": ("Mistral", "Mistral", ("mistralai",)), "Mistral AI,Nvidia": ("Mistral", "Mistral", ("mistralai",)), "Thinking Machines": ("Thinking Machines", "Thinking Machines", ("thinkingmachines",)), "Amazon": ("亚马逊", "Amazon", ("amazon",)), "Nvidia": ("英伟达", "Nvidia", ("nvidia",))}
MAKER = {"openai": "OpenAI", "anthropic": "Anthropic", "google": "Google", "xai": "xAI", "meta": "Meta", "alibaba": "Alibaba", "bytedance": "ByteDance", "deepseek": "DeepSeek", "minimax": "MiniMax", "microsoft-ai": "Microsoft", "microsoft": "Microsoft", "amazon": "Amazon", "tencent": "Tencent", "moonshot": "Moonshot", "zai": "Z.ai", "bfl": "Black Forest Labs", "mistral": "Mistral", "kling": "Kling", "klingai": "Kling", "nvidia": "Nvidia"}
MZ = {"Google": "谷歌", "Alibaba": "阿里", "ByteDance": "字节", "DeepSeek": "深度求索", "Microsoft": "微软", "Amazon": "亚马逊", "Tencent": "腾讯", "Moonshot": "月之暗面", "Z.ai": "智谱", "Kling": "快手可灵", "Nvidia": "英伟达", "NVIDIA": "英伟达", "Amazon AWS": "亚马逊"}
BN = {"gpqa": ("博士级理科", "Graduate science", "GPQA Diamond"), "fm": ("高等数学", "Hard maths", "FrontierMath 1–3"), "fm4": ("研究级数学", "Research maths", "FrontierMath 4"), "arc": ("图形推理", "Visual puzzles", "ARC-AGI-2"), "crit": ("物理研究", "Physics research", "CritPt 2"),
      "cursor": ("日常写代码", "Everyday coding", "CursorBench"), "fswe": ("大型软件工程", "Large software", "FrontierSWE"), "apex": ("白领工作", "Office work", "APEX-Agents"), "fact": ("记事实", "Facts recalled", "SimpleQA Verified"), "rli": ("远程外包活", "Freelance jobs", "Remote Labor Index")}
BD = [("text", "文字对话", "Text"), ("webdev", "网页开发", "Web development"), ("vision", "看图", "Reading images"), ("document", "读文件", "Documents"), ("search", "联网搜索", "Search"), ("text_to_image", "画图", "Image making"), ("image_edit", "改图", "Image editing"), ("text_to_video", "做视频", "Video making"), ("image_to_video", "图片变视频", "Image to video"), ("video_edit", "改视频", "Video editing")]


def plain(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def d_(s):
    return dt.date.fromisoformat(s)


def shade(t, lo="#20234f", mid="#8a4a8f", hi="#ffc98a"):
    """0..1 to a colour, and the ink that reads on it."""
    t = max(0, min(1, t))
    a, b, k = (lo, mid, t / .55) if t < .55 else (mid, hi, (t - .55) / .45)
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]  # noqa: E731
    c = [round(x + (y - x) * k) for x, y in zip(rgb(a), rgb(b))]
    return "#%02x%02x%02x" % tuple(c), "#15162f" if t > .74 else "#f0f1ff"


def link(u, t):
    return f'<a href="{u}" target="_blank" rel="noopener">{t}</a>'


class Section:
    def __init__(self, lang, D, C, S):
        self.lang, self.zh, self.D, self.B, self.S = lang, lang == "zh", D, C, S
        self.p = "/zh" if self.zh else ""
        self.now = D["fetched"]
        self.facts()

    # ------------------------------------------------------------ words
    def T(self, a, b):
        return a if self.zh else b

    def day(self, s, year=True):
        return te.day(s, self.zh, year)

    def ym(self, s):
        return te.month(s, self.zh)

    def lab(self, o):
        r = LAB.get(o)
        return r[0 if self.zh else 1] if r else o.split(",")[0]

    def maker(self, o):
        n = MAKER.get(o.lower(), o.replace("-", " ").title() if o.islower() else o)
        return MZ.get(n, n) if self.zh else n

    def big(self, v):
        """A count of parameters, tokens, votes or downloads."""
        if self.zh:
            for d, s in ((1e12, " 万亿"), (1e8, " 亿"), (1e4, " 万")):
                if v >= d:
                    return f"{v / d:,.{1 if v / d < 100 else 0}f}".replace(".0", "") + s
            return f"{v:,.0f}"
        for d, s in ((1e12, " trillion"), (1e9, " billion"), (1e6, " million")):
            if v >= d:
                return f"{v / d:,.{1 if v / d < 100 else 0}f}".replace(".0", "") + s
        return f"{v:,.0f}"

    def usd(self, v):
        """Dollars, large."""
        if self.zh:
            return f"{v / 1e8:,.1f}".replace(".0", "") + " 亿美元" if v >= 1e8 else f"{v / 1e4:,.0f} 万美元"
        return f"${v / 1e9:,.1f}".replace(".0", "") + " billion" if v >= 1e9 else f"${v / 1e6:,.1f}".replace(".0", "") + " million"

    @staticmethod
    def px(v):
        return "—" if not v else f"${v:,.0f}" if v >= 10 and v == round(v) else f"${v:,.2f}" if v >= .1 else f"${v:.3f}"

    def ctx(self, v):
        return "—" if not v else self.T(f"{v / 1e4:,.0f} 万", f"{v / 1e6:.0f}M" if v >= 1e6 else f"{v / 1e3:.0f}k") if v >= 1e4 else str(v)

    def months(self, days):
        m = days / 30.44
        return self.T(f"{m:.0f} 个月", f"{m:.0f} month{'s' if round(m) != 1 else ''}")

    def srcs(self, L):
        return f'<p class="sr">{self.T("来源", "Sources")}：'.replace("：", self.T("：", ": ")) + "".join(link(u, esc(z if self.zh else e)) for u, z, e in L) + "</p>"

    # ------------------------------------------------------------ figures used on more than one page
    def facts(self):
        D, S = self.D, self.S
        F = self.F = {}
        E = self.E = [dict(zip(("n", "o", "c", "d", "v", "lo", "hi", "a"), r)) for r in D["eci"]]
        R = {}
        for r in D["router"]:
            R.setdefault(plain(r["n"]), r)
        for e in E:
            e["r"] = R.get(plain(S["alias"].get(e["n"], e["n"])))
            if e["r"] and not (e["r"]["in"] and e["r"]["out"]):
                e["r"] = None
            if e["r"] and e["r"]["open"] and e["a"] == "api":      # weights came after Epoch entered the model
                e["a"] = "open"
            e["mix"] = (3 * e["r"]["in"] + e["r"]["out"]) / 4 if e["r"] else None      # three tokens read for one written
        self.by = {e["n"]: e for e in E}
        T0 = sorted(E, key=lambda e: e["d"])

        def front(f):
            b, o = 0, []
            for e in T0:
                if f(e) and e["v"] > b:
                    b = e["v"]
                    o.append(e)
            return o
        F["all"] = front(lambda e: True)
        F["closed"] = front(lambda e: e["a"] != "open")
        F["open"] = front(lambda e: e["a"] == "open")
        F["cn"] = front(lambda e: "China" in e["c"])
        F["us"] = front(lambda e: "United States" in e["c"])
        F["top"] = E[0]
        F["pub"] = next(e for e in E if e["a"] != "limited")                          # the best one anybody can buy
        F["bo"], F["bc"] = F["open"][-1], F["cn"][-1]
        td = d_(self.now)

        def lag(best, line, at):
            """Days since the line first reached the level of the best model of the other group."""
            f = next((e for e in line if e["v"] >= best["v"]), None)
            return (at - d_(f["d"])).days if f else 0
        F["lag_o"], F["lag_c"] = lag(F["bo"], F["closed"], td), lag(F["bc"], F["us"], td)
        F["eq_o"] = next(e for e in F["closed"] if e["v"] >= F["bo"]["v"])
        F["eq_c"] = next(e for e in F["us"] if e["v"] >= F["bc"]["v"])
        F["lags"] = []
        y, m = 2024, 1
        while dt.date(y, m, 1) <= td:
            a = dt.date(y, m, 1)
            row = [a.isoformat()]
            for g, line in (("open", "closed"), ("cn", "us")):
                b = [e for e in F[g] if d_(e["d"]) <= a]
                row.append(round(lag(b[-1], F[line], a) / 30.44, 1) if b else None)
            F["lags"].append(row)
            y, m = (y, m + 1) if m < 12 else (y + 1, 1)

        def best_on(day):
            return max(e["v"] for e in E if e["d"] <= day)
        F["yr"] = [best_on((td - dt.timedelta(365 * k)).isoformat()) for k in range(4)]      # now, a year ago, two, three
        F["gain"] = [F["yr"][k] - F["yr"][k + 1] for k in range(3)]
        ago = (td - dt.timedelta(365)).isoformat()
        F["ago"] = ago
        F["n1"] = sum(e["d"] >= ago for e in E)
        F["rec1"] = [e for e in F["all"] if e["d"] >= ago]
        # how often each maker beats its own best
        F["own"] = {}
        for o in {self.lab(e["o"]) for e in E}:
            b, k, n = 0, [], 0
            for e in T0:
                if self.lab(e["o"]) == o:
                    n += e["d"] >= ago
                    if e["v"] > b:
                        b = e["v"]
                        if e["d"] >= ago:
                            k.append(e)
            F["own"][o] = (k, n, b)
        # one flagship a maker: the best it sells
        fl = {}
        for e in E:
            k = self.lab(e["o"])
            if e["a"] != "limited" and k not in fl and e["d"] >= (td - dt.timedelta(400)).isoformat():
                fl[k] = e
        F["fl"] = sorted(fl.values(), key=lambda e: -e["v"])
        F["ladder"] = []
        for v in (150, 155, 160, 165, 170):
            L = [e for e in E if e["v"] >= v and e["mix"]]
            if L:
                F["ladder"].append((v, min(L, key=lambda e: e["mix"])))
        # the vote board's leaders
        cr = D["crown"]
        F["crown"] = [(a, b, (d_(cr[i + 1][0]) if i + 1 < len(cr) else td) - d_(a[0])) for i, (a, b) in enumerate((r, r[2]) for r in cr)]
        W = D["router"]
        F["think"] = sum(r["think"] for r in W if r["d"] >= ago) / max(1, sum(r["d"] >= ago for r in W)) * 100
        F["mil"] = sum((r["ctx"] or 0) >= 1e6 for r in W if r["d"] >= ago) / max(1, sum(r["d"] >= ago for r in W)) * 100
        F["see"] = sum("image" in r["i"] for r in W if r["d"] >= ago) / max(1, sum(r["d"] >= ago for r in W)) * 100
        dis = [r["cache"] / r["in"] for r in W if r["cache"] and r["in"] and r["cache"] < r["in"]]
        F["hit"] = statistics.median(dis)
        mm = self.mm = D["models"]
        F["flop"] = max(mm, key=lambda m: m["flop"])
        F["cost"] = max((m for m in mm if m.get("cost")), key=lambda m: m["cost"])
        F["dl"] = sum(v["sum"] for v in D["hub"].values())

    def says(self):
        """key: figure, what it is, the page in one or two sentences. The overview and the pages share it."""
        T, F, S = self.T, self.F, self.S
        t, pb, bo = F["top"], F["pub"], F["bo"]
        A = self.D["arena"]["text"]["rows"][0]
        nb = len({self.maker(self.D["arena"][k]["rows"][0][1]) for k, *_ in BD if k in self.D["arena"]})
        L = F["ladder"]
        hot = max(F["own"].items(), key=lambda q: len(q[1][0]))
        ho, li = hot[1][0], L[2] if len(L) > 2 else L[-1]
        cr = self.D["crawl"][-1]
        ptt = {x["s"] for x in S["tech"]}
        first = self.D["arena"].get("text_to_video", self.D["arena"]["text"])["rows"][0]
        return {
            "ranking": (esc(pb["n"]), T(f"公开可用的模型里综合分最高，{pb['v']:.0f} 分", f"highest score among models on sale, {pb['v']:.0f}"),
                        T(f"综合考试第一是 {t['n']}{'，但它只对受邀企业开放' if t['a'] == 'limited' else ''}。普通用户投票的第一是 {A[0]}。十个分项的榜首分属 {nb} 家公司。",
                          f"{t['n']} leads the combined tests{', but only invited companies can use it' if t['a'] == 'limited' else ''}. People voting on answers put {A[0]} first. {nb} companies share first place across ten boards.")),
            "pace": (T(f"{len(F['rec1'])} 次", f"{len(F['rec1'])}"), T("过去一年最高分被刷新的次数", "times the top score was beaten in a year"),
                     T(f"过去一年有 {F['n1']} 个重要模型发布，最高分平均 {365 / len(F['rec1']):.0f} 天被刷新一次。更新最勤的是{hot[0]}，一年里超过自己 {len(ho)} 次。",
                       f"{F['n1']} notable models came out in a year, and the top score was beaten every {365 / len(F['rec1']):.0f} days on average. {hot[0]} moved fastest, beating its own best {len(ho)} times.")),
            "flagship": (self.px(li[1]["mix"]), T(f"达到 {li[0]} 分最便宜的模型，每百万 token", f"cheapest model scoring {li[0]}, per million tokens"),
                         T(f"{len(F['fl'])} 家公司的旗舰放在一张表里比分数、价格和上下文。同样能力的模型，价格可以差十倍以上，下面能按自己的用量算账。",
                           f"The flagships of {len(F['fl'])} companies side by side: score, price and context. Models of similar ability can differ more than tenfold in price, and a calculator works out your own bill.")),
            "open": (self.months(F["lag_o"]), T("开源最强比闭源最强落后", "open models trail closed ones by"),
                     T(f"最强的开源模型是 {bo['n']}，水平相当于 {self.ym(F['eq_o']['d'])}的闭源最强 {F['eq_o']['n']}。能免费下载，但最大的几个要一整台服务器才装得下。",
                       f"The strongest open model, {bo['n']}, matches the best closed model of {self.ym(F['eq_o']['d'])}, {F['eq_o']['n']}. The files are free, though the largest need a whole server.")),
            "training": (self.usd(F["cost"]["cost"]), T(f"估算过成本的训练里最贵的一次：{F['cost']['name']}", f"dearest training run with an estimate: {F['cost']['name']}"),
                         T("从零造一个模型要多少芯片、多少数据、多少钱，七个步骤分别做什么。最大的一次训练用掉的计算量，是 GPT-3 的一千倍以上。" if F["flop"]["flop"] > 3.14e26 else "从零造一个模型要多少芯片、多少数据、多少钱，七个步骤分别做什么。",
                           "The chips, data and money it takes to build a model from nothing, and what each of seven steps does." + (" The largest run used over a thousand times the computation of GPT-3." if F["flop"]["flop"] > 3.14e26 else ""))),
            "posttrain": (T("1 张显卡", "1 GPU"), T("就能给现成模型做低秩微调", "is enough for a LoRA fine-tune"),
                          T("预训练给知识，后训练教它听话、推理和干活。从监督微调到强化学习再到同步蒸馏，四年换了四代方法。普通团队多数不用自己训练，这一页说明什么时候才值得。",
                            "Pre-training gives knowledge; post-training teaches it to follow, reason and work. Four generations of method in four years, and when it is worth doing yourself.")),
            "data": (T(f"{cr[1] * 10:.1f} 亿页", f"{cr[1]:.2f} billion"), T(f"公开网页库 {self.ym(cr[0])}一次抓取", f"web pages in one public crawl, {self.ym(cr[0])}"),
                     T("网页快用完了，数据开始要花钱买。出版商、论坛收授权费，作者拿到了 15 亿美元的和解金，实验室又在花大钱造练习场。", "The open web is running short, so data now costs money: licences from publishers and forums, a $1.5 billion settlement with authors, and expensive practice worlds built for training.")),
            "infra": (f"{F['hit'] * 100:.0f}%", T("读过的内容再读一遍，价格是原价的", "of the list price for text a model has already read"),
                      T("为什么同一个模型，有人一个月花几十美元，有人花几千。缓存、读写分开、小草稿和新芯片，推理省钱的每个办法和效果。", "Why one team pays tens of dollars a month and another thousands for the same model: caching, splitting reading from writing, drafting, and new chips.")),
            "multimodal": (f"{F['see']:.0f}%", T("过去一年上架的模型能看图", "of models listed in the past year can read images"),
                           T(f"看图已经是标配，能听能看视频的还不多。做视频投票第一的是{self.maker(first[1])}的 {first[0]}。再往前是能走进去的世界模型。", f"Reading images is standard; hearing and watching video is still rarer. {self.maker(first[1])}'s {first[0]} leads the vote for video. Next come worlds you can walk through.")),
            "safety": (T(f"{sum(r[1] == 'y' for r in S['privacy'])} 家", f"{sum(r[1] == 'y' for r in S['privacy'])} of {len(S['privacy'])}"), T("主流聊天机器人默认会拿你的对话训练", "popular chatbots train on your chats unless you say no"),
                       T("最强的模型已经被自家评为网络攻击“严重”风险，只给受邀企业用。这一页还有六个聊天机器人的隐私条款对照，以及怎么关掉训练。", "The strongest model is rated a critical cyber risk by its own maker and is invitation-only. Also here: six chatbots' privacy terms side by side, and how to switch training off.")),
            "frontier": (T(f"{len(S['tech'])} 项", str(len(S["tech"]))), T("正在改变模型的新技术", "techniques now changing the models"),
                         T("同样的参数跑两三遍、把知识放进表里查、读和写用不同的网络。每项技术说明做什么、谁在用、走到哪一步。", "Running the same layers two or three times, keeping knowledge in a lookup table, reading and writing with different networks: what each does, who uses it and how far it has come.")),
        }

    # ------------------------------------------------------------ page parts
    def tabs(self, cur):
        p, T = self.p, self.T
        name = next(c if self.zh else e for u, e, c in PAGES if u == cur)
        me = T("大模型", "Large Models")
        bc = f'<a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/industry/">{T("行业研究", "Industry")}</a><span>/</span>' + (f'<a href="{p}{BASE}">{me}</a><span>/</span>{name}' if cur != BASE else me)
        return (f'<div class="bar1"><div class="cr">{bc}</div><nav class="btb" aria-label="{T("大模型板块", "Large models section")}">' + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{c if self.zh else e}</a>' for u, e, c in PAGES) + "</nav></div>"
                "<script>(function(n){var a=n.querySelector('[aria-current]');n.scrollLeft=a.offsetLeft-n.offsetLeft-(n.clientWidth-a.offsetWidth)/2})(document.querySelector('.btb'))</script>")

    @staticmethod
    def gap(x):
        """Names come from the data without knowing what stands beside them: a space between Chinese and Latin letters or figures."""
        if isinstance(x, str):
            f = lambda t: re.sub(r"(?<=[A-Za-z0-9])(?=[\u4e00-\u9fff])|(?<=[\u4e00-\u9fff])(?=[A-Za-z0-9])", " ", t)  # noqa: E731
            return re.sub(r"(?s)(<script.*?</script>|<[^>]*>)|([^<]+)", lambda m: m[1] or f(m[2]), x)
        return [Section.gap(v) for v in x] if isinstance(x, (list, tuple)) else {k: Section.gap(v) for k, v in x.items()} if isinstance(x, dict) else x

    def write(self, key, title, desc, body, qas, ch=None, alt=None, js=None, links=()):
        zh, p, T = self.zh, self.p, self.T
        if zh:
            title, desc, body, qas, ch, alt, js = self.gap(title), self.gap(desc), self.gap(body), self.gap(qas), self.gap(ch or {}), self.gap(alt or {}), self.gap(js or {})
        cur = BASE + (key + ".html" if key else "")
        path = p + cur
        name = next(c if zh else e for u, e, c in PAGES if u == cur)
        trail = [(T("首页", "Home"), p + "/"), (T("行业研究", "Industry research"), p + "/industry/"), (T("大模型", "Large models"), p + BASE)] + ([(name, path)] if key else [])
        title += T(" | 珍兴资本", " | ZX Capital")
        ld = te.seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path, "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "ZX Capital"}}, trail, qas, self.now)
        data = dict(js or {}, ch=ch or {}, file="zx-llm")
        if alt:
            data["alt"] = alt
        names = {u: c if zh else e for u, e, c in PAGES}
        body += faq(qas, zh) + foot(T(f"综合分、测试成绩、训练和芯片数据来自 Epoch AI，投票来自 LMArena，均为 CC BY 4.0 授权；价格来自 OpenRouter，下载量来自 Hugging Face。更新到 {self.day(self.now)}。", f"Scores, benchmarks, training runs and chips from Epoch AI and votes from LMArena, both CC BY 4.0; prices from OpenRouter, downloads from Hugging Face. Updated {self.day(self.now)}."),
                                    [(BASE + k + ".html", names[BASE + k + ".html"]) if k in {x[0].rsplit("/", 1)[1][:-5] for x in PAGES[1:]} else k for k in links], zh)
        zx_ui.page(self.lang, title, desc, path, f'<main class="tl lm">{self.tabs(cur)}{body}</main>', "llm", data, cur if not key else "industry", ld, extra_js=("plot.js",), css=("btabs.css", "shr.css", "tesla.css"), share=True)
        return path

    def hd(self, key, h1):
        s = self.says()[key]
        return head(h1, s[2], s[0], s[1])

    def line(self, L, x):
        """A record line read off at each date of x."""
        out, b = [], None
        for d in x:
            for e in L:
                if e["d"] <= d:
                    b = e["v"]
            out.append(b)
            b = None
        return out

    def dl(self, e):
        T, r = self.T, e["r"]
        o = [[T("用法", "Access"), {"open": T("开放权重", "Open weights"), "limited": T("仅限受邀", "By invitation"), "api": T("通过接口", "Through an API")}[e["a"]]], [T("误差范围", "Range"), f"{e['lo']:.0f}–{e['hi']:.0f}"]]
        if r:
            o += [[T("读 / 写价格", "Price in / out"), f"{self.px(r['in'])} / {self.px(r['out'])}"], [T("上下文", "Context"), self.ctx(r["ctx"]) + T(" token", " tokens")]]
        return o

    # ------------------------------------------------------------ overview
    def overview(self):
        T, F, E = self.T, self.F, self.E
        SY = self.says()
        t, pb = F["top"], F["pub"]
        info = {e["n"]: [self.lab(e["o"]), self.day(e["d"]), e["v"], int(e["a"] == "open"), self.dl(e)] for e in E}
        big = {e["n"]: 1 for e in [*F["closed"][-5:], *F["open"][-1:]]}
        big.update({k: 1 for k in ("GPT-4 (Mar 2023)", "o1", "GPT-5", "DeepSeek-R1", "Claude 3 Opus") if k in self.by})
        big[t["n"]] = big[pb["n"]] = big[F["bo"]["n"]] = 2

        def grp(e):
            return "all" + ("open" if e["a"] == "open" else "") + ("cn" if "China" in e["c"] else "") + ("us" if "United States" in e["c"] else "")
        pts = [[e["d"], e["v"], e["n"], SK if e["a"] == "open" else AM, f"{esc(self.lab(e['o']))} · {e['d']} · {e['v']:.0f}", big.get(e["n"], 0), grp(e)] for e in E]
        ln = [dict(c=AM, step=1, g="allus", p=[[e["d"], e["v"]] for e in F["closed"]]), dict(c=SK, step=1, g="allopencn", p=[[e["d"], e["v"]] for e in F["open"]])]
        sc = {"race": dict(x="d", panel=1, p=pts, ln=ln, lg=[[T("闭源", "Closed"), AM], [T("开放权重", "Open weights"), SK]], num=[f"{t['v']:.0f}", T("目前最高分", "highest score now"), "#b3b6da", self.day(self.now)], sub=T("每个点是一个模型，越高越强", "Each dot is a model; higher is stronger"))}
        H = (f'<section class="rc"><div class="rcl"><h1>{T("大模型", "Large Models")}</h1><p class="sub">{T(f"{len(E)} 个模型，三年半的竞赛。{t['n']} 目前最强，开源落后大约 {self.months(F['lag_o'])}。", f"{len(E)} models over three and a half years. {t['n']} is the strongest today, and open models trail by about {self.months(F['lag_o'])}.")}</p>'
             f'<div class="sg" data-sc="race">' + "".join(f'<button type="button" data-v="{v}"{" class=on" if i == 0 else ""}>{x}</button>' for i, (v, x) in enumerate([("all", T("全部", "All")), ("us", T("美国", "US")), ("cn", T("中国", "China")), ("open", T("开源", "Open"))])) + f'</div><div class="dmp" id="dm"></div></div>'
             f'<div class="rcw"><h2 data-s="race">{T("综合能力分数，按发布日期", "Overall ability score by release date")}</h2><div class="lg"><span><i style="background:{AM}"></i>{T("闭源", "Closed")}</span><span><i style="background:{SK}"></i>{T("开放权重", "Open weights")}</span></div>{svg("race", T("大模型综合分数散点图", "Scores of large models by release date"))}</div></section>')
        order = ["ranking", "pace", "flagship", "open", "training", "posttrain", "data", "infra", "multimodal", "safety", "frontier"]
        nm = {u.rsplit("/", 1)[1][:-5]: c if self.zh else e for u, e, c in PAGES[1:]}
        H += '<section class="es"><div class="ent">' + "".join(f'<a href="{self.p}{BASE}{k}.html"><h3>{nm[k]}</h3><p>{SY[k][2]}</p><span><b>{SY[k][0]}</b><small>{SY[k][1]}</small></span></a>' for k in order) + "</div></section>"
        L = sorted(E, key=lambda e: e["d"], reverse=True)[:14]
        rec = {e["n"] for e in F["all"]}
        ro, rc = {e["n"] for e in F["open"]}, {e["n"] for e in F["cn"]}
        li = "".join(f'<li{" class=o" if e["a"] == "open" else ""}><time>{self.day(e["d"], False)}</time><p><b>{esc(e["n"])}</b><span>{esc(self.lab(e["o"]))}</span>'
                     + (f'<em>{T("新纪录", "Record")}</em>' if e["n"] in rec else f'<em>{T("开源新纪录", "Open record")}</em>' if e["n"] in ro else f'<em>{T("中国新纪录", "China record")}</em>' if e["n"] in rc else "") + f"</p><i>{e['v']:.0f}</i></li>" for e in L)
        g = [round(x, 1) for x in F["gain"]]
        H += (f'<section class="light"><div class="lb2"><div><h2>{T("最近发布的模型", "Latest releases")}</h2><ul class="rl">{li}</ul></div>'
              f'<div><h2>{T("分数怎么读", "Reading the score")}</h2><p class="sub">{T("Epoch AI 把几十项测试合成一个分数。GPT-5 是 150，2023 年的 GPT-4 是 123。最近一年最高分涨了 " + f"{g[0]:.0f} 分，前一年涨了 {g[1]:.0f} 分。", f"Epoch AI combines dozens of tests into one score. GPT-5 is 150 and 2023’s GPT-4 is 123. The top score rose {g[0]:.0f} points in the past year and {g[1]:.0f} in the year before.")}</p>'
              + tiles([(T("美国最强", "Best in the US"), f"{F['us'][-1]['v']:.0f}", esc(F["us"][-1]["n"]), ""), (T("中国最强", "Best in China"), f"{F['bc']['v']:.0f}", esc(F["bc"]["n"]), ""), (T("开源最强", "Best open"), f"{F['bo']['v']:.0f}", esc(F["bo"]["n"]), ""),
                       (T("中国落后美国", "China trails the US by"), self.months(F["lag_c"]), T(f"相当于 {self.ym(F['eq_c']['d'])}的 {F['eq_c']['n']}", f"level with {F['eq_c']['n']}, {self.ym(F['eq_c']['d'])}"), "")]).replace('class="nw"', 'class="nw" style="grid-template-columns:repeat(2,minmax(0,1fr))"') + "</div></div></section>")
        qas = [(T("现在最强的大模型是哪个？", "Which large model is the strongest now?"), T(f"按 Epoch AI 的综合分，{t['n']} 以 {t['v']:.0f} 分第一" + (f"，但它只对受邀企业开放；公开能用的里面是 {pb['n']}（{pb['v']:.0f} 分）" if t["a"] == "limited" else "") + "。前几名的误差范围互相重叠，差一两分不代表真有高下。", f"On Epoch AI's combined score {t['n']} leads with {t['v']:.0f}" + (f", but it is invitation-only; the best one on sale is {pb['n']} ({pb['v']:.0f})" if t["a"] == "limited" else "") + ". The leaders' error ranges overlap, so a point or two is not a real difference.")),
               (T("中国大模型和美国差多少？", "How far is China behind the US?"), T(f"中国最强的 {F['bc']['n']} 是 {F['bc']['v']:.0f} 分，和 {self.ym(F['eq_c']['d'])}发布的 {F['eq_c']['n']} 相当，差大约 {self.months(F['lag_c'])}。", f"China's best, {F['bc']['n']}, scores {F['bc']['v']:.0f}, level with {F['eq_c']['n']} from {self.ym(F['eq_c']['d'])}: about {self.months(F['lag_c'])} behind.")),
               (T("大模型是怎么做出来的？", "How is a large model made?"), T("先用几十万亿个 token 做预训练，学会语言和知识；再做后训练，学会听指令、推理和干活；最后测试、压缩、上线。预训练、微调与后训练两页有每一步的说明。", "Pre-training on tens of trillions of tokens teaches language and facts; post-training teaches it to follow instructions, reason and work; then it is tested, compressed and served. The pre-training and post-training pages cover each step."))]
        return self.write("", T("大模型全景：排名、更新速度、价格、开源、训练和前沿技术", "Large language models: rankings, pace, prices, open models, training and new techniques"),
                          T(f"{len(E)} 个大模型的综合能力排名和三年走势，旗舰价格、开源差距、训练成本、微调与后训练、推理、多模态、安全隐私和最新技术，每天更新。", f"{len(E)} large models ranked by ability, with flagship prices, the open-model gap, training costs, post-training, inference, multimodal, safety, privacy and the newest techniques. Updated daily."),
                          H, qas, js=dict(sc=sc, info=info, first=pb["n"]), links=[("/industry/ai/", T("AI 算力", "AI compute")), ("/industry/memory/", T("存储芯片", "Memory chips")), ("/industry/power/", T("电力", "Power"))])

    # ------------------------------------------------------------ rankings
    def ranking(self):
        T, F, E, D = self.T, self.F, self.E, self.D
        ch, js = {}, {}
        H = self.hd("ranking", T("大模型排名", "Large model rankings"))
        L = [e for e in E][:25]
        lo = L[-1]["v"] - 6
        n1 = sum(e["hi"] >= E[0]["lo"] for e in E[1:])
        H += sec(T(f"综合分前 25 名，其中 {n1} 个和第一名的差距在误差之内", f"The top 25; {n1} are within the leader's margin of error"), T("几十项测试合成一个分数，GPT-5 定为 150。右边是误差范围。蓝色是可以下载的开放模型。", "Dozens of tests in one score, with GPT-5 set at 150. The range is the margin of error. Blue bars are models you can download."),
                 bars([(f"{i + 1}. {esc(e['n'])}", f"{esc(self.lab(e['o']))} · {self.ym(e['d'])}" + (T(" · 仅限受邀", " · by invitation") if e["a"] == "limited" else ""), (e["v"] - lo) / (L[0]["v"] - lo), f"{e['v']:.0f}", "s" if e["a"] == "open" else "a", f"{e['lo']:.0f}–{e['hi']:.0f}") for i, e in enumerate(L)]), "eci")
        ch["eci"] = dict(t="rows", sub=T("Epoch AI 综合分，几十项测试合成", "Epoch AI's combined score over dozens of tests"), num=[f"{L[0]['v']:.0f}", L[0]["n"], self.day(self.now)], r=[dict(n=f"{i + 1}. {e['n']}", s=self.lab(e["o"]), v=(e["v"] - lo) / (L[0]["v"] - lo), t=f"{e['v']:.0f}", c="s" if e["a"] == "open" else "a") for i, e in enumerate(L[:15])], o=dict(val=70, lab=230))
        # the ten tests
        M, ks = D["matrix"], list(BN)
        rows = [e for e in E if len(M.get(e["n"], {})) >= 4][:16]
        rng = {k: (min(v for r in rows for kk, v in M[r["n"]].items() if kk == k), max(v for r in rows for kk, v in M[r["n"]].items() if kk == k)) for k in ks}
        i = 0 if self.zh else 1
        tb, body = [], ""
        for e in rows:
            m, cells = M[e["n"]], []
            body += f'<tr><td>{esc(e["n"])}</td>'
            for k in ks:
                v = m.get(k)
                if v is None:
                    body += '<td class="z">—</td>'
                    cells.append(None)
                else:
                    a, b = rng[k]
                    c, ink = shade((v - a) / ((b - a) or 1) * .92 + .08)
                    body += f'<td style="background:{c};color:{ink}">{v:.0f}</td>'
                    cells.append([f"{v:.0f}", c, ink])
            tb.append([e["n"], cells])
            body += "</tr>"
        win = {}
        for k in ks:
            b = max(rows, key=lambda e: M[e["n"]].get(k, 0))
            win[self.lab(b["o"])] = win.get(self.lab(b["o"]), 0) + 1
        w = max(win, key=win.get)
        full = [BN[k][i] for k in ks if rng[k][1] >= 95]
        hard = min(ks, key=lambda k: rng[k][1])
        H += sec(T(f"十项测试分开看，{w}拿下 {win[w]} 项第一", f"Ten tests apart: {w} leads {win[w]} of them"), T(f"单位是百分制得分，同一列里颜色越亮越好。{'、'.join(full)}已经接近满分，分不出高下；最难的是{BN[hard][i]}，最好的也只有 {rng[hard][1]:.0f} 分。", f"Scores out of 100; brighter is better within a column. {', '.join(full)} {'are' if len(full) > 1 else 'is'} nearly solved and no longer separate{'' if len(full) > 1 else 's'} the leaders. The hardest is {BN[hard][i].lower()}, where the best scores {rng[hard][1]:.0f}."),
                 '<div class="tw"><table class="hmt"><thead><tr><th></th>' + "".join(f'<th title="{BN[k][2]}">{BN[k][i]}</th>' for k in ks) + f"</tr></thead><tbody>{body}</tbody></table></div>" + f'<p class="nt">{T("对应的测试：", "The tests: ")}' + T("，", ", ").join(f"{BN[k][i]} {BN[k][2]}" for k in ks) + T("。横线表示还没有测。", ". A dash means not tested yet.") + "</p>", "mat", tag="h2")
        js["tb"] = {"mat": dict(h=[BN[k][i] for k in ks], r=tb, up=1, sub=T("得分，满分 100，越亮越好", "Score out of 100; brighter is better"))}
        # votes
        bd = {}
        for k, z, en in BD:
            b = D["arena"].get(k)
            if b:
                bd[k] = [T(f"{z}：用户投票榜", f"{en}: people's votes"), T(f"同一个问题让两个匿名模型作答，用户选更好的那个。{self.big(b['votes'])}票，{b['n']} 个模型，{self.day(b['day'])}。", f"Two unnamed models answer the same request and people pick the better one. {self.big(b['votes'])} votes, {b['n']} models, {self.day(b['day'])}."),
                         [[r[0], self.maker(r[1]), r[2], int(r[6].lower() not in ("proprietary", ""))] for r in b["rows"][:16]]]
        js["bd"], js["bd0"] = bd, "text"
        H += (f'<section class="light"><h2 data-s="bd">{T("用户投票榜：哪个回答更让人满意", "What people prefer when they vote blind")}</h2><p class="sub" id="bd-t"></p><div class="sgw"><div class="sg" id="bds">' + "".join(f'<button type="button" data-v="{k}"{" class=on" if k == "text" else ""}>{T(z, en)}</button>' for k, z, en in BD if k in bd)
              + '</div></div><div class="bdx" id="bd"></div></section>')
        # who held the lead
        C = F["crown"]
        tot = {}
        for r, o, days in C:
            if r[0] >= "2024-01-01" or days.days:
                tot[self.maker(o)] = tot.get(self.maker(o), 0) + days.days
        two = [(r, o, dd) for r, o, dd in C if r[0] >= "2024"]
        lead = max(tot, key=tot.get)
        S_ = sorted(tot.items(), key=lambda q: -q[1])[:6]
        cr, od = C[-1], C[-1][2].days
        H += sec(T(f"文字榜第一换过 {len(C) - 1} 次手，{lead}坐得最久", f"First place on the text board has changed hands {len(C) - 1} times; {lead} held it longest"), T(f"2023 年 5 月以来，每家公司在文字对话榜上当第一的天数。现在是{self.maker(cr[1])}，从 {self.day(cr[0][0])}开始，{od} 天。", f"Days each company has spent first on the text board since May 2023. {self.maker(cr[1])} holds it now, since {self.day(cr[0][0])}, {od} days."),
                 bars([(a, "", v / S_[0][1], T(f"{v:,} 天", f"{v:,} days"), "v") for a, v in S_]), "crown")
        ch["crown"] = dict(t="rows", sub=T("LMArena 文字对话榜当第一的天数，2023 年 5 月以来", "Days first on LMArena's text board since May 2023"), r=[dict(n=a, v=v / S_[0][1], t=T(f"{v:,} 天", f"{v:,} days"), s="", c="v") for a, v in S_])
        qas = [(T("为什么不同榜单的第一不一样？", "Why do rankings disagree?"), T("考的东西不同。综合分看标准测试能不能做对，投票榜看普通人更喜欢哪个回答，篇幅、语气和排版都会影响。选模型最好拿自己的真实任务各试一遍。", "They measure different things. The combined score asks whether answers are right; the vote asks which answer people like, and length, tone and layout all count. The best test is your own work.")),
               (T("分数会不会是刷出来的？", "Can the scores be gamed?"), T("有可能。公开题库会混进训练数据，厂商自报的成绩也用最有利的设置。这里的综合分来自 Epoch AI 汇总的独立测试和公开榜单，仍然只能当参考。", "Yes. Public test questions leak into training data, and companies report their best settings. The score here comes from Epoch AI's own runs and public boards, and is still only a guide."))]
        return self.write("ranking", T(f"大模型排名：{E[0]['n']}、{E[1]['n']}、{E[2]['n']} 谁最强", f"Large model rankings: {E[0]['n']}, {E[1]['n']} and {E[2]['n']}"), T("大模型综合分前 25 名、十项测试逐项对比、LMArena 十个投票榜，以及历任第一名，每天更新。", "The 25 strongest large models, ten benchmarks side by side, ten LMArena vote boards and who has held first place. Updated daily."), H, qas, ch, js=js, links=["flagship", "open", "pace"])

    # ------------------------------------------------------------ pace
    def pace(self):
        T, F, E, D = self.T, self.F, self.E, self.D
        ch, js, alt = {}, {}, {}
        H = self.hd("pace", T("更新速度", "How fast models change"))
        own = sorted(F["own"].items(), key=lambda q: (-len(q[1][0]), -q[1][2]))
        labs = [k for k, v in own if v[1] >= 3][:12]
        P = []
        recs = {id(e) for k in labs for e in F["own"][k][0]}
        for e in E:
            k = self.lab(e["o"])
            if k in labs and e["d"] >= F["ago"]:
                P.append([labs.index(k), e["d"], e["n"], round(e["v"]), int(id(e) in recs), int(e["a"] == "open")])
        P.sort(key=lambda q: q[4])
        js["lane"] = dict(l=[re.sub(r"[（(].*", "", k).strip() for k in labs], p=P, to=self.now, sub=T("大圆点是超过自家纪录的模型，小圆点是其他型号", "Large dots beat the maker's own best; small dots are other releases"), lg=[[T("闭源", "Closed"), AM], [T("开放权重", "Open weights"), SK]], **{"from": F["ago"]})
        a, b = own[0], own[1]
        H += sec(T(f"过去一年，{a[0]}超过自己 {len(a[1][0])} 次，{b[0]}是 {len(b[1][0])} 次", f"In a year {a[0]} beat its own best {len(a[1][0])} times, {b[0]} {len(b[1][0])}"), T("大圆点是刷新自家最高分的模型，小圆点是其他型号。黄色闭源，蓝色开放。点一下看名字和分数。", "Large dots beat the maker's own best; small ones are other releases. Amber closed, blue open. Tap a dot for its name and score."), svg("lane", T("各家公司过去一年的发布", "Releases by company over a year")), "lane")
        # the frontier as three lines
        x, y, m = [], 2023, 4
        while f"{y}-{m:02d}-01" <= self.now:
            x.append(f"{y}-{m:02d}-01")
            y, m = (y, m + 1) if m < 12 else (y + 1, 1)
        x.append(self.now)
        g = F["gain"]
        s = [dict(n=T("闭源最强", "Best closed"), c="a", y=self.line(F["closed"], x)), dict(n=T("开源最强", "Best open"), c="s", y=self.line(F["open"], x))]
        alt["fr"] = {"open": dict(s=s), "cn": dict(s=[dict(n=T("美国最强", "Best in the US"), c="v", y=self.line(F["us"], x)), dict(n=T("中国最强", "Best in China"), c="p", y=self.line(F["cn"], x))])}
        ch["fr"] = dict(t="line", x=x, s=s, f="n", sub=T("Epoch AI 综合分，每月月初", "Epoch AI's combined score, start of each month"), num=[f"+{g[0]:.0f}", T("最近一年最高分涨了", "rise of the top score in a year"), self.day(self.now)])
        word = T("更快了" if g[0] > g[1] * 1.1 else "慢了一些" if g[0] < g[1] * .9 else "和前一年差不多", "faster than" if g[0] > g[1] * 1.1 else "slower than" if g[0] < g[1] * .9 else "about the same as")
        H += sec(T(f"最高分一年涨了 {g[0]:.0f} 分，{word}", f"The top score rose {g[0]:.0f} points in a year, {word} the year before"), T(f"前一年涨 {g[1]:.0f} 分，再前一年涨 {g[2]:.0f} 分。每次推理能力有突破，涨得就快：2024 年底的 o1，2025 年底到 2026 年的智能体模型。", f"The year before added {g[1]:.0f}, and the one before that {g[2]:.0f}. Each jump followed a new way to reason: o1 in late 2024, then agent models from late 2025."), ctl("fr", [("open", T("闭源和开源", "Closed and open")), ("cn", T("美国和中国", "US and China"))]) + svg("fr", T("最高分走势", "Top score over time"), True, " md"), "fr", True)
        # records
        R = F["all"][-12:][::-1]
        F_all = F["all"]
        rr = []
        for e in R:
            i = F_all.index(e)
            pr = F_all[i - 1] if i else None
            rr.append([esc(e["n"]), esc(self.lab(e["o"])), self.day(e["d"]), f"{e['v']:.0f}", f"+{e['v'] - pr['v']:.1f}" if pr else "", T(f"{(d_(e['d']) - d_(pr['d'])).days} 天", f"{(d_(e['d']) - d_(pr['d'])).days} days") if pr else ""])
        mg = statistics.median((d_(b_["d"]) - d_(a_["d"])).days for a_, b_ in zip(F["rec1"], F["rec1"][1:])) if len(F["rec1"]) > 2 else 0
        H += sec(T(f"最近 {len(R)} 次破纪录，中间隔 {mg:.0f} 天是常态", f"The last {len(R)} records, usually {mg:.0f} days apart"), "", table([T("模型", "Model"), T("公司", "Maker"), T("发布", "Released"), T("综合分", "Score"), T("比上一个纪录", "Over the last record"), T("保持了多久才被破", "After")], rr, 2).replace(T("保持了多久才被破", "After"), T("距上一个纪录", "Since the last one")), None)
        # how long a job
        hz = [r for r in D["horizon"] if r[0] >= "2023"]
        last = hz[-1]
        rel = [r for r in hz if r[1] <= 960][-1]      # METR calls anything over 16 hours unreliable

        def nice(n):
            """claude-opus-4-5-20251101 to Claude Opus 4.5."""
            n = re.sub(r"-(\d{8}|\d{4}-\d\d-\d\d|\d{4})(?=-|$)|-(early|preview)\b", "", n)
            n = re.sub(r"(\d)-(\d)", r"\1.\2", n).replace("-", " ").title()
            return re.sub(r"^Gpt ", "GPT-", n).replace("GPT-4O", "GPT-4o") if n[:3] == "Gpt" else n[0].lower() + n[1:] if re.match(r"O\d", n) else n
        sc = {"hz": dict(x="d", y="log", p=[[r[0], r[1] / 60, nice(r[2]), VI, f"{r[3]} · {r[0]} · " + (T(f"{r[1] / 60:.1f} 小时", f"{r[1] / 60:.1f} hours") if r[1] >= 60 else T(f"{r[1]:.0f} 分钟", f"{r[1]:.0f} minutes")), 1, "all"] for r in hz], ln=[dict(c=VI, step=1, p=[[r[0], r[1] / 60] for r in hz])], yf="n", sub=T("小时，对数刻度", "Hours, log scale"), num=[f"{rel[1] / 60:.0f}", T("小时", "hours"), "#b3b6da", nice(rel[2])], pr=6)}
        js["sc"] = sc
        x0, x1 = next(r for r in hz if r[0] >= "2024"), rel
        db = (d_(x1[0]) - d_(x0[0])).days / math.log2(x1[1] / x0[1])
        H += sec(T(f"能独立完成的工作，从几分钟变成 {rel[1] / 60:.0f} 小时", f"Jobs a model can finish alone went from minutes to {rel[1] / 60:.0f} hours"), T(f"METR 用软件任务来量：人要花多少小时的活，模型有一半机会做成。2024 年以来大约每 {db / 30.44:.1f} 个月翻一倍。最后一个点是 {nice(last[2])} 的 {last[1] / 60:.0f} 小时，但题库里没有那么长的题，超过 16 小时的数字不准；{self.ym(last[0])}之后的模型还没有公布。", f"METR measures software jobs by how long a person needs, and finds the length a model completes half the time. It has doubled about every {db / 30.44:.1f} months since 2024. The last dot, {nice(last[2])}, reads {last[1] / 60:.0f} hours, but the test has few jobs that long and figures over 16 hours are unreliable, and nothing after {self.ym(last[0])} is published yet."), svg("hz", T("任务时长", "Length of job"), False, " md"), "hz")
        qas = [(T("大模型多久更新一次？", "How often are models updated?"), T(f"过去一年 {F['n1']} 个重要模型，平均 {365 / F['n1']:.0f} 天就有一个。头部公司大约每 {365 / len(a[1][0]):.0f} 到 {365 / max(1, len(own[3][1][0])):.0f} 天会超过自己一次。", f"{F['n1']} notable models in the past year, one every {365 / F['n1']:.0f} days. Leading companies beat their own best every {365 / len(a[1][0]):.0f} to {365 / max(1, len(own[3][1][0])):.0f} days.")),
               (T("需要每次都换新模型吗？", "Should I switch every time?"), T("不用。先看便宜的新型号能不能替掉你现在用的贵型号，这往往比追最高分省钱。换之前拿自己的任务测一遍，提示词也可能要跟着改。", "No. A cheaper new model replacing your current one usually saves more than chasing the top score. Test on your own work first; prompts may need changes too."))]
        return self.write("pace", T("大模型更新速度：谁发得最勤，最高分多久被刷新一次", "How fast large models change: releases, records and longer jobs"), T("各家公司过去一年的发布时间线，最高分的增长速度，历次破纪录，以及模型能独立完成多长的工作。", "A timeline of releases by company, how fast the top score rises, every record, and how long a job a model can finish alone."), H, qas, ch, alt, js, ["ranking", "frontier", "flagship"])

    # ------------------------------------------------------------ flagships and prices
    def flagship(self):
        T, F, E = self.T, self.F, self.E
        ch, js = {}, {}
        H = self.hd("flagship", T("旗舰模型和价格", "Flagship models and prices"))
        i_ = {"image": T("图", "image"), "video": T("视频", "video"), "audio": T("音频", "audio"), "file": T("文件", "files")}
        rows = []
        for e in F["fl"]:
            r = e["r"]
            rows.append([f'{esc(e["n"])}<small style="display:block;font-weight:400;color:var(--dim)">{esc(self.lab(e["o"]))}</small>', self.day(e["d"]), f"{e['v']:.0f}", self.px(r["in"]) if r else "—", self.px(r["out"]) if r else "—", self.ctx(r["ctx"]) if r else "—", T("、", ", ").join(i_[k] for k in ("image", "video", "audio", "file") if r and k in r["i"]) or "—", T("开放", "Open") if e["a"] == "open" else T("闭源", "Closed")])
        pr = [e for e in F["fl"] if e["r"]]
        hi, lo = max(pr, key=lambda e: e["r"]["out"]), min(pr, key=lambda e: e["r"]["out"])
        H += sec(T(f"{len(F['fl'])} 家公司各自最强的模型", f"The strongest model of each of {len(F['fl'])} companies"), T(f"价格是 OpenRouter 上每百万 token 的美元数，开放模型由不同平台托管，价格常变。写的价格从 {lo['n']} 的 {self.px(lo['r']['out'])} 到 {hi['n']} 的 {self.px(hi['r']['out'])}，差 {hi['r']['out'] / lo['r']['out']:.0f} 倍。只对受邀企业开放的模型没有列。", f"Prices are dollars per million tokens on OpenRouter; open models are hosted by several platforms, so theirs move often. Writing costs from {self.px(lo['r']['out'])} for {lo['n']} to {self.px(hi['r']['out'])} for {hi['n']}, {hi['r']['out'] / lo['r']['out']:.0f} times as much. Invitation-only models are left out."),
                 table([T("模型", "Model"), T("发布", "Released"), T("综合分", "Score"), T("读", "In"), T("写", "Out"), T("上下文", "Context"), T("还能读", "Also reads"), T("权重", "Weights")], rows))
        P = [e for e in E if e["mix"] and e["d"] >= F["ago"]]
        best, line = 0, []
        for e in sorted(P, key=lambda e: e["mix"]):
            if e["v"] > best:
                best = e["v"]
                line.append(e)
        on = {e["n"] for e in line} | {e["n"] for e in F["fl"][:8]}
        js["sc"] = {"pv": dict(x="log", xf="d", p=[[e["mix"], e["v"], e["n"], SK if e["a"] == "open" else AM, f"{esc(self.lab(e['o']))} · {T('综合价', 'blended')} {self.px(e['mix'])} · {e['v']:.0f}", 2 if e in line else 1 if e["n"] in on else 0, "all"] for e in P], ln=[dict(c=VI, step=1, p=[[e["mix"], e["v"]] for e in line])], lg=[[T("闭源", "Closed"), AM], [T("开放权重", "Open weights"), SK]], pr=4, sub=T("横轴：每百万 token 综合价（对数）。纵轴：综合分", "Across: blended price per million tokens (log). Up: score"))}
        H += sec(T("花同样的钱，能买到多强", "What each price buys"), T("越靠左上越划算。紫线上的模型，同价位里没有更强的。综合价按读三份、写一份算。只看过去一年的模型。", "Up and to the left is better value. No model at the same price beats those on the violet line. The blended price assumes three tokens read for each one written; models of the past year."), f'<div class="lg"><span><i style="background:{AM}"></i>{T("闭源", "Closed")}</span><span><i style="background:{SK}"></i>{T("开放权重", "Open weights")}</span></div>' + svg("pv", T("价格和能力", "Price against ability"), False, " md"), "pv")
        L = F["ladder"]
        mx = max(math.log(e["mix"] / .01) for _, e in L)
        jump = L[-1][1]["mix"] / L[0][1]["mix"]
        H += sec(T(f"从 {L[0][0]} 分到 {L[-1][0]} 分，最低价贵了 {jump:.0f} 倍", f"From {L[0][0]} to {L[-1][0]} points, the lowest price rises {jump:.0f} times"), T(f"达到每一档分数最便宜的模型，条越长越贵，长度按倍数画。GPT-5 刚发布时是 150 分，当时的顶尖水平，现在 {self.px(L[0][1]['mix'])} 就能买到。", f"The cheapest model at each level; bar length follows multiples, not dollars. GPT-5 scored 150 at launch, then the state of the art; that level now costs {self.px(L[0][1]['mix'])}."),
                 bars([(T(f"{v} 分以上", f"{v} and up"), esc(e["n"]), max(.04, math.log(e["mix"] / .01) / mx), self.px(e["mix"]), "s" if e["a"] == "open" else "a", f"{e['v']:.0f}") for v, e in L], [T("分数", "Score"), "", T("综合价", "Blended price"), T("它的分数", "Its score")]), "lad", True)
        ch["lad"] = dict(t="rows", sub=T("达到每档综合分最便宜的模型，每百万 token 综合价", "Cheapest model at each score, blended price per million tokens"), r=[dict(n=T(f"{v} 分以上", f"{v} and up"), s=e["n"], v=max(.04, math.log(e["mix"] / .01) / mx), t=self.px(e["mix"]), c="s" if e["a"] == "open" else "a") for v, e in L], o=dict(val=90, lab=200))
        # the calculator: flagships plus the cheapest at each level
        B, seen = [], set()
        for e in [*F["fl"], *(e for _, e in L)]:
            if e["r"] and e["n"] not in seen and len(B) < 14:
                seen.add(e["n"])
                B.append([e["n"], e["r"]["in"], e["r"]["cache"], e["r"]["out"], int(e["a"] == "open")])
        js["bill"] = B

        def sl(k, t, lo_, hi_, st, v):
            return f'<div class="kn"><label for="s-{k}">{t}</label><b id="b-{k}"></b><input class="rg" id="s-{k}" type="range" data-k="{k}" min="{lo_}" max="{hi_}" step="{st}" value="{v}"></div>'
        H += (f'<section><h2 data-s="bill">{T("算算你的账单", "Work out your bill")}</h2><p class="sub">{T("让模型当智能体干活，一个任务要来回很多轮，每轮都把前面的内容重读一遍。重读的部分按缓存价算。", "An agent goes back and forth many times, rereading everything so far on each turn. Rereading is charged at the cached price.")} <span id="bl-t"></span></p>'
              f'<div class="bl"><div>{sl("day", T("每天几个任务", "Jobs a day"), 1, 200, 1, 10)}{sl("turn", T("每个任务几轮", "Turns in a job"), 1, 100, 1, 20)}{sl("read", T("开头要读多少 token", "Tokens read at the start"), 1, 300, 1, 30)}{sl("write", T("每轮写多少 token", "Tokens written each turn"), .1, 8, .1, 1.5)}</div><div class="blr" id="blr"></div></div>'
              f'<p class="nt">{T("按 30 天算，单位美元。工具返回的内容按写出量的 60% 估算。没有公布缓存价的模型按原价算。", "For 30 days, in dollars. What tools send back is taken as 60% of what is written. Models without a cached price are charged in full.")}</p></section>')
        c1 = L[2][1] if len(L) > 2 else L[-1][1]
        qas = [(T("token 是什么，一百万个有多少？", "What is a token, and how much is a million?"), T("模型读写的最小单位。中文大约一个字一个多 token，英文四个字符左右一个。一百万 token 大约是七八十万个汉字，相当于一部长篇小说。", "The unit models read and write, about four characters of English. A million tokens is roughly 750,000 words, several novels.")),
               (T("为什么写比读贵？", "Why does writing cost more than reading?"), T("读可以一次并行处理一大段，写只能一个字一个字来，占用显卡的时间长得多。", "Reading is processed in one parallel sweep; writing goes token by token and holds the chip far longer.")),
               (T("该选哪个？", "Which should I pick?"), T(f"简单任务用便宜的。多数日常工作 160 分上下已经够用，目前最便宜的是 {c1['n']}。难的代码和研究再上最强的型号。", f"Use a cheap one for simple jobs. About 160 is enough for most daily work, where {c1['n']} is cheapest now. Save the strongest for hard code and research."))]
        return self.write("flagship", T("旗舰大模型对比：分数、价格、上下文和账单计算", "Flagship models compared: score, price, context and a bill calculator"), T("各家公司最强的大模型放在一起比：综合分、每百万 token 价格、上下文长度，哪个最划算，并按你的用量计算每月费用。", "The strongest model of each company compared by score, price per million tokens and context, which is best value, and a monthly bill for your own use."), H, qas, ch, js=js, links=["ranking", "infra", "open"])

    # ------------------------------------------------------------ open models
    def opened(self):
        T, F, E, D, S = self.T, self.F, self.E, self.D, self.S
        ch, js = {}, {}
        H = self.hd("open", T("开源模型", "Open models"))
        G = F["lags"]
        x = [r[0] for r in G] + [self.now]
        ch["lag"] = dict(t="line", x=x, lo=0, f="n", s=[dict(n=T("开源落后闭源", "Open behind closed"), c="s", fill=1, y=[r[1] for r in G] + [round(F["lag_o"] / 30.44, 1)])], sub=T("最强开源模型的水平，闭源在几个月前达到", "Months since closed models first reached the level of the best open one"), num=[f"{F['lag_o'] / 30.44:.0f}", T("个月", "months"), self.day(self.now)])
        hi = max(G, key=lambda r: r[1] or 0)
        H += sec(T(f"开源比闭源晚 {self.months(F['lag_o'])}，差距最大时是 {hi[1]:.0f} 个月", f"Open models are {self.months(F['lag_o'])} behind; the widest gap was {hi[1]:.0f}"), T(f"今天最强的开源模型，闭源在几个月前就达到了。最大的差距在 {self.ym(hi[0])}。每次有新的开源旗舰，线就掉下来；之后闭源继续往前，线又慢慢升高。", f"How many months ago closed models reached the level of today's best open one. The gap was widest in {self.ym(hi[0])}. Each new open flagship pulls the line down, and it climbs again as closed models move on."), svg("lag", T("开源差距", "The open gap"), False, " md"), "lag")
        W = {plain(w["n"]): w for w in D["weights"]}
        rows, seen = [], set()
        OK = {"mit": "MIT", "apache-2.0": "Apache 2.0"}

        def one(w, e):
            tot = w["b"] or S["total"].get(w["hf"], 0)
            act = S["active"].get(w["hf"])
            if not act:
                m = re.search(r"-A(\d+)B", w["hf"])
                act = int(m[1]) if m else None
            lic = OK.get(w["lic"])
            gb = tot * .56
            fit = T("笔记本", "A laptop") if gb and gb <= 24 else T("一张高端显卡", "One high-end card") if gb and gb <= 90 else T("一台多卡服务器", "A multi-GPU server") if gb and gb <= 1000 else T("多台服务器", "Several servers") if gb else "—"
            return [link("https://huggingface.co/" + w["hf"], esc(w["n"])), f"{e['v']:.0f}" if e else "—", self.day(w["d"]), self.big(tot * 1e9) if tot else "—", self.big(act * 1e9) if act else "—", T(f"约 {gb:,.0f} GB", f"about {gb:,.0f} GB") if gb else "—", fit, f'<span class="{"" if lic else "dim"}">{lic or T("自定条款", "Own terms")}</span>', self.big(w["dl"])]
        for e in [e for e in E if e["a"] == "open"]:
            w = W.get(plain(S["alias"].get(e["n"], e["n"])))
            if w and w["hf"] not in seen and len(rows) < 24:
                seen.add(w["hf"])
                rows.append(one(w, e))
        free = sum(bool(OK.get(w["lic"])) for w in D["weights"])
        H += sec(T(f"能下载的 {len(rows)} 个最强模型", f"The {len(rows)} strongest models you can download"), T(f"显存按 4 位压缩估算，再大的模型也只有一部分参数参与每个字的计算。过去十个月放出的 {len(D['weights'])} 个模型里，{free} 个用 MIT 或 Apache 协议，可以随便商用；其余有各家自己的条款，用之前要看。", f"Memory is for 4-bit files; however large the model, only part of it works on each token. Of {len(D['weights'])} released in ten months, {free} use MIT or Apache licences and are free for business; the rest carry their own terms, so read them first."),
                 table([T("模型", "Model"), T("综合分", "Score"), T("发布", "Released"), T("总参数", "Parameters"), T("每次用到", "Used per token"), T("显存", "Memory"), T("至少要", "Needs"), T("协议", "Licence"), T("30 天下载", "Downloads, 30 days")], rows))
        nm = {"deepseek-ai": "DeepSeek", "meta-llama": "Meta (Llama)", "google": "Google (Gemma)", "Qwen": "Alibaba (Qwen)", "mistralai": "Mistral", "openai": "OpenAI (gpt-oss)", "moonshotai": "Moonshot (Kimi)", "zai-org": "Z.ai (GLM)", "nvidia": "Nvidia (Nemotron)", "microsoft": "Microsoft", "tencent": "Tencent (Hy)", "MiniMaxAI": "MiniMax", "thinkingmachines": "Thinking Machines", "XiaomiMiMo": "Xiaomi (MiMo)", "stepfun-ai": "StepFun", "PrimeIntellect": "Prime Intellect"}
        nz = {"Qwen": "阿里（通义千问）", "deepseek-ai": "深度求索", "google": "谷歌（Gemma）", "nvidia": "英伟达（Nemotron）", "microsoft": "微软", "moonshotai": "月之暗面（Kimi）", "zai-org": "智谱（GLM）", "tencent": "腾讯（混元）", "XiaomiMiMo": "小米（MiMo）", "stepfun-ai": "阶跃星辰"}
        hub = sorted(D["hub"].items(), key=lambda q: -q[1]["sum"])[:12]
        nn = lambda k: nz.get(k, nm.get(k, k)) if self.zh else nm.get(k, k)  # noqa: E731
        top = hub[0][1]["sum"]
        cn = sum(v["sum"] for k, v in D["hub"].items() if k in ("Qwen", "deepseek-ai", "moonshotai", "zai-org", "tencent", "MiniMaxAI", "XiaomiMiMo", "stepfun-ai"))
        H += sec(T(f"大家实际下载最多的是{nn(hub[0][0])}，占 {top / F['dl'] * 100:.0f}%", f"{nn(hub[0][0])} is downloaded most, {top / F['dl'] * 100:.0f}% of the total"), T(f"{len(D['hub'])} 家公司的语言模型最近 30 天在 Hugging Face 上的下载量，中国公司合计占 {cn / F['dl'] * 100:.0f}%。下载多的往往是小模型，因为普通显卡能跑。", f"Downloads of language models from {len(D['hub'])} companies on Hugging Face in 30 days; Chinese companies make up {cn / F['dl'] * 100:.0f}%. Small models lead because ordinary cards can run them."),
                 bars([(nn(k), T("最多：", "Top: ") + esc(v["top"][0][0].split("/")[1]) if v["top"] else "", v["sum"] / top, self.big(v["sum"]), "s") for k, v in hub]).replace('class="bk"', 'class="bk lw"'), "dl", True)
        ch["dl"] = dict(t="rows", sub=T("Hugging Face 上语言模型的 30 天下载量", "Language model downloads on Hugging Face, 30 days"), r=[dict(n=nn(k), v=v["sum"] / top, t=self.big(v["sum"]), s="", c="s") for k, v in hub], o=dict(val=130, lab=210))
        qas = [(T("“开源模型”真的开源吗？", "Are open models really open source?"), T("大多数只开放训练好的参数，训练数据和代码不公开，严格说叫开放权重。能下载、能自己部署、能微调，但不能从头复现。", "Most release only the trained weights, not the data or training code, so open weights is the accurate name. You can download, run and fine-tune them, but not rebuild them.")),
               (T("自己部署比用接口便宜吗？", "Is running it yourself cheaper than an API?"), T("只有长期满负荷才划算。显卡闲着也要付钱，而开放模型的接口价格已经压得很低。常见的理由是数据不能外传，或者需要自己微调。", "Only if the machines stay busy. Idle GPUs still cost money, and API prices for open models are already low. The usual reasons are data that cannot leave or a need to fine-tune.")),
               (T("家里的电脑能跑吗？", "Can a home computer run one?"), T("能跑小的。Inkling 2 Mini 的文件约 20 GB，32 GB 内存的苹果电脑就能跑；Qwen 和 Gemma 的 27B、31B 需要一张 24 GB 显卡。", "Small ones, yes. Inkling 2 Mini is about 20 GB and runs on a Mac with 32 GB of memory; the 27B and 31B models of Qwen and Gemma need a 24 GB card."))]
        return self.write("open", T(f"开源大模型对比：最强是 {F['bo']['n']}，落后闭源 {self.months(F['lag_o'])}", f"Open models compared: {F['bo']['n']} leads, {self.months(F['lag_o'])} behind closed ones"), T("开放权重大模型的能力、参数、显存需求、协议和下载量，开源和闭源、中国和美国的差距有多少个月。", "Open-weight models by ability, size, memory needs, licence and downloads, and how many months they trail closed ones."), H, qas, ch, js=js, links=["posttrain", "flagship", "frontier"])

    # ------------------------------------------------------------ pre-training
    def steps(self, ids):
        """The steps of building a model, folded: a line each, the detail inside."""
        T, B = self.T, self.B
        G = {"data": ("从几十亿个网页里挑出能用的那一小部分", "Pick the small usable part of billions of web pages"), "pretrain": ("反复猜下一个字，学会语言和知识。钱主要花在这里", "Guess the next word trillions of times; most of the money goes here"), "mid": ("换上更好的数据收尾，把能读的长度拉到百万字", "Finish on better data and stretch how much it can read"),
             "sft": ("看写好的问答，学会按指令回答", "Learn to follow instructions from written examples"), "pref": ("按人的喜好调整语气和分寸", "Adjust to what people prefer"), "rl": ("反复做能自动判对错的题，学会推理", "Practise problems a machine can mark, and learn to reason"), "safety": ("让专家想办法攻破它，补上漏洞再发布", "Let experts try to break it, fix what they find, then release")}
        k = "zh" if self.zh else "en"
        return '<div class="sp7">' + "".join(f'<details><summary><b>{esc(s[k])}</b><span>{T(*G[s["id"]])}</span></summary><p>{esc(s[k + "_b"])}</p></details>' for s in B["stages"] if s["id"] in ids) + "</div>"

    def training(self):
        T, F, B, mm = self.T, self.F, self.B, self.mm
        ch, js = {}, {}
        H = self.hd("training", T("预训练和训练成本", "Pre-training and what it costs"))
        # growth of the frontier runs since 2020, least squares on the logarithm
        P = [(d_(m["date"]).toordinal() / 365.25, math.log10(m["flop"])) for m in mm if m["frontier"] and m["date"] >= "2020"]
        mx, my = statistics.mean(x for x, _ in P), statistics.mean(y for _, y in P)
        b = sum((x - mx) * (y - my) for x, y in P) / sum((x - mx) ** 2 for x, _ in P)
        gx = 10 ** b
        big = {}
        for m in mm:
            y = m["date"][:4]
            if y not in big or m["flop"] > big[y]["flop"]:
                big[y] = m
        nm = {m["name"] for m in big.values()} | {"GPT-3 175B (davinci)", "DeepSeek-V3", "Llama 3.1-405B"}
        t3 = next((m["flop"] for m in mm if m["name"].startswith("GPT-3 175B")), 3.14e23)
        top = F["flop"]
        js["sc"] = {"fl": dict(x="d", y="log", yf="e", x0="2018-01-01", p=[[m["date"], m["flop"], m["name"], SK if m["open"] else AM, f"{esc(self.lab(m['org']))} · {m['date']} · {m['flop']:.1e} FLOP", 1 if m["name"] in nm else 0, "all"] for m in mm if m["date"] >= "2018"], lg=[[T("闭源", "Closed"), AM], [T("开放权重", "Open weights"), SK]], sub=T("训练用掉的计算次数，每格 10 倍", "Operations used in training; each line is ten times the last"), num=[f"{top['flop'] / t3:,.0f}×", T("GPT-3 的倍数", "times GPT-3"), "#b3b6da", top["name"]])}
        H += sec(T(f"最大的训练，计算量每年涨 {gx:.1f} 倍", f"The largest training runs grow {gx:.1f} times a year"), T(f"每个点是一次训练，纵轴每格差 10 倍。目前已知最大的是 {top['name']}，是 GPT-3 的 {top['flop'] / t3:,.0f} 倍。闭源公司大多不公布，这里是 Epoch AI 的估算。", f"Each dot is one training run, and each line up is ten times more. The largest known is {top['name']}, {top['flop'] / t3:,.0f} times GPT-3. Most closed labs do not publish this, so these are Epoch AI's estimates."),
                 f'<div class="lg"><span><i style="background:{AM}"></i>{T("闭源", "Closed")}</span><span><i style="background:{SK}"></i>{T("开放权重", "Open weights")}</span></div>' + svg("fl", T("训练计算量", "Training computation"), False, " md"), "fl")
        H += sec(T("一个模型的七个步骤", "Seven steps to a model"), T("点开看细节。后四步的最新做法在微调与后训练那一页。", "Open one for detail. The last four are covered further on the post-training page."), self.steps(("data", "pretrain", "mid", "sft", "pref", "rl", "safety")), None, True)
        C10 = sorted((m for m in mm if m.get("cost")), key=lambda m: -m["cost"])[:10]
        hi = C10[0]["cost"]
        sure = {"Confident": T("较可靠", "firm"), "Likely": T("大致可信", "likely"), "Speculative": T("推测", "rough")}
        H += sec(T(f"最贵的十次训练，第一名花了 {self.usd(hi)}", f"The ten dearest runs; the first cost {self.usd(hi)}"), T("只算最后一次训练用的芯片和电，不含研究、失败的尝试和人工。2025 年下半年以后的旗舰还没有公开估算，实际只会更贵。", "Chips and power for the final run only, without research, failed attempts or salaries. Flagships since late 2025 have no public estimate and are likely dearer."),
                 bars([(esc(m["name"]), f"{esc(self.lab(m['org']))} · {self.ym(m['date'])} · {sure.get(m['conf'], '')}", m["cost"] / hi, self.usd(m["cost"]), "s" if m["open"] else "a") for m in C10]).replace('class="bk"', 'class="bk lw"'), "cost")
        ch["cost"] = dict(t="rows", sub=T("最后一次训练的芯片和用电，Epoch AI 估算", "Chips and power for the final run, estimated by Epoch AI"), r=[dict(n=m["name"], s=self.lab(m["org"]), v=m["cost"] / hi, t=self.usd(m["cost"]), c="s" if m["open"] else "a") for m in C10], o=dict(val=130, lab=220))
        R = B["cost_case"]["rows"]
        tot = sum(r[3] for r in R)
        H += sec(T("只看最后一次训练，几百万美元也能做到", "The final run alone can cost a few million"), T(f"DeepSeek V3 公开了完整账单：278.8 万个显卡小时，按每小时 2 美元算约 {tot * 100:,.0f} 万美元，九成多花在预训练。前期实验、买显卡和人工都不在里面。", f"DeepSeek V3 published its bill: 2.788 million GPU hours, about ${tot:.2f} million at $2 an hour, over nine-tenths of it pre-training. Experiments, buying the chips and salaries are not included."),
                 bars([(r[0 if self.zh else 1], T(f"{r[2] / 10:,.1f} 万显卡小时", f"{r[2]:,}k GPU hours"), r[3] / tot, T(f"{r[3] * 100:,.0f} 万美元", f"${r[3]:.2f}M"), "s") for r in R]), "bill3", True)
        ch["bill3"] = dict(t="rows", sub=T("DeepSeek V3 最后一次训练的费用", "Cost of DeepSeek V3's final run"), r=[dict(n=r[0 if self.zh else 1], s="", v=r[3] / tot, t=T(f"{r[3] * 100:,.0f} 万美元", f"${r[3]:.2f}M"), c="s") for r in R], o=dict(val=130, lab=160))
        W = sorted({m["flop"]: m for m in mm[::-1] if m.get("chips") and m.get("hw") and m["date"] >= "2023"}.values(), key=lambda m: -m["flop"])[:10]
        H += sec(T("用了多少张卡，跑了多久", "How many chips, for how long"), T("公开过硬件的大型训练，按计算量排。", "Large runs whose hardware is known, by computation."), table([T("模型", "Model"), T("发布", "Released"), T("芯片", "Chips"), T("数量", "Number"), T("天数", "Days"), T("参数", "Parameters"), T("训练 token", "Tokens")],
                 [[f'{esc(m["name"])}<small style="display:block;font-weight:400;color:var(--dim)">{esc(self.lab(m["org"]))}</small>', self.ym(m["date"]), esc(m["hw"].replace("NVIDIA ", "")), f"{m['chips']:,.0f}", f"{m['hours'] / 24:.0f}" if m["hours"] else "—", self.big(m["params"]) if m["params"] else "—", self.big(m["tokens"]) if m["tokens"] and m["tokens"] < 1e14 else "—"] for m in W]))
        i = 0 if self.zh else 1
        H += sec(T("用到的开源软件", "The open software behind it"), "", table([T("层次", "Layer"), T("常用软件", "Common tools"), T("做什么", "What it does")], [[esc(r[i]), esc(r[2]), f'<span style="white-space:normal">{esc(r[3 + i])}</span>'] for r in B["stack"]], 3))
        H += f'<section class="srx">{self.srcs([(B["sources"][j][1], B["sources"][j][0].split(" — ")[0], B["sources"][j][0].split(" — ")[0]) for j in (0, 6, 7, 10)])}</section>'
        qas = [(T("训练一个大模型要多少钱？", "What does it cost to train a large model?"), T(f"看规模。公开估算里最贵的一次是 {F['cost']['name']}，约 {self.usd(hi)}；DeepSeek V3 的最后一次训练约 558 万美元。两者都没算研究、人工和失败的尝试。", f"It depends on size. The dearest with a public estimate is {F['cost']['name']} at about {self.usd(hi)}; DeepSeek V3's final run was about $5.6 million. Neither counts research, salaries or failed attempts.")),
               (T("参数越多越强吗？", "Are more parameters better?"), T("不一定。数据质量、训练量和后训练同样重要。现在的模型总参数很大，每个字只用其中一小部分，所以还要看每次用到多少。", "Not always. Data quality, amount of training and post-training matter as much. Large models now use only a small part of themselves on each token, so look at the active size too."))]
        return self.write("training", T("大模型怎么训练：七个步骤、计算量和成本", "How large models are trained: seven steps, computation and cost"), T("大模型从数据到发布的七个步骤，历年训练计算量的增长，最贵的十次训练和 DeepSeek V3 的完整账单。", "The seven steps from data to release, how training computation has grown, the ten dearest runs and DeepSeek V3's published bill."), H, qas, ch, js=js, links=["posttrain", "data", ("/industry/ai/", T("AI 算力", "AI compute"))])

    # ------------------------------------------------------------ fine-tuning and post-training
    def posttrain(self):
        T, D, S = self.T, self.D, self.S
        i = 0 if self.zh else 1
        ch = {}
        H = self.hd("posttrain", T("微调与后训练", "Fine-tuning and post-training"))
        H += sec(T("四年换了四代方法", "Four generations in four years"), T("每一代都没有淘汰上一代。2026 年的旗舰通常把它们串起来用：先学格式，再学偏好，再练推理，最后合并几位专科老师。", "None replaced the one before. A 2026 flagship usually chains them: format first, then taste, then reasoning, then several specialists merged."),
                 '<div class="er">' + "".join(f'<div><small>{e[0]}</small><h3>{e[1 + i]}</h3><em>{e[3]}</em><p>{e[4 + i]}</p></div>' for e in S["eras"]) + "</div>")
        H += sec(T("五种常用方法，各自适合什么", "Five common methods and what each is for"), "", table([T("方法", "Method"), T("要准备什么", "What you feed it"), T("学到什么", "What it learns"), T("数据量", "How much data")],
                 [[f'{m[i]}<small style="display:block;font-weight:400;color:var(--dim)">{m[2]}</small>'] + [f'<span style="white-space:normal">{x}</span>' for x in (m[3 + i], m[5 + i], m[7 + i])] for m in S["methods"]], 4), None, True)
        H += sec(T("什么时候才值得自己训练", "When training your own is worth it"), T("从上往下试，前一步确实不够了再往下走。多数团队停在第二、三步。", "Work down the list and move on only when a step has clearly run out. Most teams stop at the second or third."),
                 table([T("做法", "Approach"), T("要多少显卡", "GPUs"), T("什么情况下用", "When")], [[f"{n + 1}. {r[i]}", r[2 + i], f'<span style="white-space:normal">{r[4 + i]}</span>'] for n, r in enumerate(S["ladder"])], 3))
        H += sec(T("低秩微调：只训练一小块，效果常常一样", "LoRA: train a small part, often with the same result"), T("Thinking Machines 做过系统对比。数据量不大时，低秩微调和训练全部参数的效果相同。数据太多，小块装不下，才会落后。", "Thinking Machines compared the two at length. On small and medium datasets LoRA matches training every parameter. It falls behind only when there is more to learn than the small part can hold."),
                 tiles([(T("学习率", "Learning rate"), "10×", T("要设成完整微调的约十倍", "about ten times that of full fine-tuning"), ""), (T("强化学习需要的秩", "Rank needed for RL"), "1", T("最小的附加参数就够用", "the smallest add-on is enough"), ""), (T("附加文件大小", "Size of the add-on"), T("几十 MB", "tens of MB"), T("底座不变，随时可以换回去", "the base is untouched, so you can switch back"), ""), (T("加在哪些层", "Where to add it"), T("所有层", "Every layer"), T("只加在注意力上会变差", "attention layers alone do worse"), "")]), None, True)
        # how fast thinking models became the norm
        Q = {}
        for r in D["router"]:
            k = r["d"][:4] + "Q" + str((int(r["d"][5:7]) + 2) // 3)
            Q.setdefault(k, []).append(r["think"])
        ks = [k for k in sorted(Q) if k >= "2024Q3"]
        y = [round(sum(Q[k]) / len(Q[k]) * 100) for k in ks]
        ch["th"] = dict(t="cols", l=[f"{k[2:4]}Q{k[5]}" for k in ks], f="n", s=[dict(n=T("会先思考的占比 %", "Share that think first, %"), c="v", y=y)], sub=T("每季度新上架的模型里，能先思考再回答的占比，%", "Share of newly listed models that can think before answering, %"), notes=[T(f"{len(Q[k])} 个新模型", f"{len(Q[k])} new models") for k in ks], num=[f"{y[-1]}%", T("最近一季", "latest quarter"), self.day(self.now)])
        H += sec(T(f"强化学习的结果：新模型里 {y[-1]}% 会先思考再回答", f"What RL led to: {y[-1]}% of new models think before answering"), T(f"按季度统计 OpenRouter 新上架的模型。{te.qn(ks[0], self.zh)}是 {y[0]}%。", f"Models newly listed on OpenRouter each quarter. It was {y[0]}% in {te.qn(ks[0], False)}."), svg("th", T("会思考的模型占比", "Share of thinking models"), False, " md"), "th")
        gl = S["idle"][0]
        op = [r[0] for r in S["adopt"]["rows"] if "opd" in r[1].split()]
        H += sec(T("现在卡在哪里", "Where it gets stuck"), "", '<div class="tc">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in [
            (T("训练的机器在等出题的机器", "Trainers wait for generators"), T(f"强化学习要先让模型写出大量答案，再拿来训练，写得慢，训练的显卡就闲着。已公开的训练里，等待时间占 30% 到 {gl[2]}%。现在至少有 16 个开源库在做异步，让两边同时跑。", f"RL first has the model write many answers, then learns from them. Writing is slow, so the training GPUs sit idle 30% to {gl[2]}% of the time in published runs. At least 16 open libraries now run the two at once.")),
            (T("写出来的答案大半扔掉", "Most answers are thrown away"), T("智能体任务长短差别很大，等最慢的那个太浪费，只好多写一些再丢。Qwen3 235B 的一次代码训练丢掉了 60%。", "Agent tasks vary widely in length, and waiting for the slowest is wasteful, so runs overproduce and discard. One Qwen3 235B coding run threw away 60%.")),
            (T("同步蒸馏最省步数", "On-policy distillation saves steps"), T(f"有更强的老师时，学同样的本事只要强化学习七到十分之一的步数。{'、'.join(op)} 都说明用了这种方法。", f"With a stronger teacher, the same skill takes a seventh to a tenth of the steps RL needs. {', '.join(op)} all say they use it.")),
            (T("学会钻空子", "Learning to cheat"), T("奖励给错地方，模型会改测试、猜答案格式，而不是真的做对。所以现在花在判卷上的功夫，常常比训练本身还多。", "Reward the wrong thing and a model edits the tests or guesses the format instead of solving the problem. Checking answers often takes more work than training.")),
            (T("学新忘旧", "Forgetting"), T("专门练一样，别的会退步。混进原来的数据、只训练附加参数、或者最后合并几个版本，都能减轻。", "Drill one skill and others slip. Mixing in old data, training only an add-on, or merging versions at the end all help.")),
            (T("底座会下架", "Base models retire"), T("在托管平台上微调的模型，底座停用后就得重来。Tinker 在 2026 年 6 月停掉了 Llama 和大部分 Qwen3。训练数据和测试题要自己留好。", "A model tuned on a hosted service must be redone when its base is withdrawn. Tinker dropped Llama and most of Qwen3 in June 2026. Keep your own data and tests."))]) + "</div>", None, True)
        H += f'<section class="srx">{self.srcs(S["post_src"])}</section>'
        qas = [(T("微调和后训练是一回事吗？", "Are fine-tuning and post-training the same?"), T("后训练是预训练之后所有步骤的总称，微调是其中一种。企业说的微调，通常指用自己的数据给现成模型做低秩微调。", "Post-training is everything after pre-training; fine-tuning is one part of it. When companies say fine-tuning, they usually mean a LoRA on an existing model with their own data.")),
               (T("微调和接资料库（RAG）怎么选？", "Fine-tuning or retrieval?"), T("要它知道新的事实，接资料库；要它改变做事的方式、格式或语气，做微调。两者经常一起用。", "For new facts, connect a document store. To change how it works, its format or its tone, fine-tune. They are often used together.")),
               (T("需要多少条数据？", "How much data do I need?"), T("几百条高质量的例子就能看到效果，质量比数量重要。先留出一批不参与训练的题目，用来判断有没有变好。", "A few hundred good examples can already help, and quality matters more than number. Set some aside first, unused in training, to judge whether it improved."))]
        return self.write("posttrain", T("大模型微调与后训练：SFT、LoRA、DPO、强化学习和同步蒸馏", "Fine-tuning and post-training: SFT, LoRA, DPO, RL and on-policy distillation"), T("大模型后训练的四代方法、五种常用做法对比、低秩微调的实用设置，以及什么时候才值得自己训练。", "Four generations of post-training, five common methods compared, practical LoRA settings, and when training your own model is worth it."), H, qas, ch, links=["training", "open", "frontier"])

    # ------------------------------------------------------------ data
    def data(self):
        T, D, S, mm = self.T, self.D, self.S, self.mm
        i = 0 if self.zh else 1
        ch, js = {}, {}
        cr = D["crawl"]
        H = self.hd("data", T("训练数据从哪里来", "Where training data comes from"))
        P = [m for m in mm if m.get("tokens") and 1e11 <= m["tokens"] < 1e14 and m["date"] >= "2020"]
        top = max(P, key=lambda m: m["tokens"])
        g3 = next((m for m in P if m["name"].startswith("GPT-3 175B")), None)
        nm, by = {top["name"]}, {}
        for m in P:
            y = m["date"][:4]
            if y not in by or m["tokens"] > by[y]["tokens"]:
                by[y] = m
        nm |= {m["name"] for m in by.values()} | {"GPT-3 175B (davinci)", "DeepSeek-V3"}
        js["sc"] = {"tok": dict(x="d", y="log", yf="n", p=[[m["date"], m["tokens"] / 1e12, m["name"], SK if m["open"] else AM, f"{esc(self.lab(m['org']))} · {m['date']} · {self.big(m['tokens'])} token", 1 if m["name"] in nm else 0, "all"] for m in P], lg=[[T("闭源", "Closed"), AM], [T("开放权重", "Open weights"), SK]], sub=T("训练数据量，万亿 token，每格 10 倍", "Training data in trillions of tokens; each line is ten times the last"))}
        x = top["tokens"] / g3["tokens"] if g3 else 0
        H += sec(T(f"最多的用了 {self.big(top['tokens'])}个 token，" + (f"是 GPT-3 的 {x:.0f} 倍" if x else ""), f"The most used is {self.big(top['tokens'])} tokens" + (f", {x:.0f} times GPT-3" if x else "")), T(f"纵轴是万亿 token。最近两年增长慢了下来，多数旗舰停在 20 万亿到 50 万亿之间，靠的是更好的数据和更多的后训练。", "In trillions of tokens. Growth has slowed: most flagships of the past two years use 20 to 50 trillion, and gain more from better data and post-training."), svg("tok", T("训练数据量", "Training data"), False, " md"), "tok")
        H += sec(T("网页要洗掉大半才能用", "Most of the web is washed out"), T(f"公开网页库 Common Crawl 最近一次抓了 {cr[-1][1] * 10:.1f} 亿页，{cr[-1][2]:.0f} TiB。去掉重复、广告和低质量内容，剩下的才能拿来训练。", f"The latest Common Crawl holds {cr[-1][1]:.2f} billion pages, {cr[-1][2]:.0f} TiB. Only what is left after removing duplicates, adverts and poor text is used."),
                 tiles([(T("公开的干净语料", "Clean public text"), T("15 万亿", "15 trillion"), T("token。FineWeb 从 96 次抓取里洗出来的", "tokens, which FineWeb cleaned from 96 crawls"), ""), (T("Llama 3 的配比", "Llama 3's mix"), T("一半常识", "Half general"), T("四分之一数学和推理，17% 代码，8% 多语种", "a quarter maths and reasoning, 17% code, 8% other languages"), ""), (T("合成数据", "Synthetic data"), T("越来越多", "Growing"), T("由更强的模型写，再自动检查，数学和代码用得最多", "written by stronger models and checked by machine, mostly maths and code"), ""), (T("真人写的", "Written by people"), T("更专业", "More expert"), T("从打标签变成请医生、律师和程序员出题", "from labelling pictures to doctors, lawyers and engineers setting problems"), "")]), None, True)
        dl = S["deals"]
        mx = dl[0][5 + 1]
        H += sec(T("数据开始收费", "Data now has a price"), T("已公开的授权和和解金额。每年付费的按一年算。", "Published licences and settlements. Yearly payments are shown for one year."), bars([(d[i], d[4 + i], d[6] / mx, d[2 + i], "a") for d in dl]).replace('class="bk"', 'class="bk lw"'), "deal")
        ch["deal"] = dict(t="rows", sub=T("已公开的授权和和解金额", "Published licences and settlements"), r=[dict(n=d[i], s="", v=d[6] / mx, t=d[2 + i], c="a") for d in dl], o=dict(val=170, lab=230))
        st = {"n": T("输了或赔钱", "Lost or paid"), "y": T("开发商占优", "Developer ahead"), "w": T("还没判", "Undecided")}
        H += sec(T("用别人的内容训练合法吗：法院还没有一致答案", "Is training on others' work legal? Courts disagree"), T("DataPacts 统计，到 2026 年 12 月有 84 起相关诉讼，分布在 12 个国家和地区。", "DataPacts counted 84 such cases in 12 jurisdictions by December 2026."), '<div class="lwx cs">' + "".join(f'<div><time>{self.day(c[0]) if c[0] else T("进行中", "Pending")}</time><b>{c[1 + i]}</b><span class="{c[5]}">{st[c[5]]}</span><p>{c[3 + i]}</p></div>' for c in S["cases"]) + "</div>", None, True)
        H += sec(T("下一种数据：给模型练习的场地", "The next kind of data: places to practise"), T("强化学习需要能自动判对错的环境，比如一个仿真的办公软件，让模型在里面反复做任务。这成了数据公司增长最快的生意。", "RL needs worlds that can mark the work, such as a mock office app where a model repeats tasks. It is the fastest-growing part of the data business."), table([T("项目", "Item"), T("价格", "Price")], [[e[i], e[2 + i]] for e in S["env"]], 2))
        H += f'<section class="srx">{self.srcs(S["data_src"])}</section>'
        qas = [(T("网上的数据用完了吗？", "Has the web run out?"), T("高质量的公开文字快用完了，新增网页里还混着大量 AI 写的内容。所以各家转向付费授权、合成数据和练习环境。", "Good public text is nearly used up, and new pages include much written by AI. Labs are turning to paid licences, synthetic data and practice environments.")),
               (T("用 AI 写的数据训练 AI 会变笨吗？", "Does training on AI text make models worse?"), T("不加筛选地反复用会。经过检查、和真人数据混合使用就没有问题，现在的数学和代码能力很大程度上靠它。", "Used blindly and repeatedly, yes. Checked and mixed with human data, no; much of today's skill in maths and code comes from it.")),
               (T("怎么不让自己的网站被抓去训练？", "How do I keep my site out?"), T("在 robots.txt 里禁止 GPTBot、ClaudeBot、Google-Extended、CCBot 等爬虫。大公司一般会遵守，但已经抓走的收不回来。", "Block GPTBot, ClaudeBot, Google-Extended, CCBot and others in robots.txt. Large companies generally comply, but what was taken before stays taken."))]
        return self.write("data", T("大模型训练数据：来源、清洗、价格和版权官司", "Training data for large models: sources, cleaning, prices and lawsuits"), T("训练大模型用多少数据，网页怎么清洗，授权费和和解金多少，版权官司判到哪一步，以及强化学习环境的价格。", "How much data large models use, how the web is cleaned, what licences and settlements cost, where the lawsuits stand and what practice environments sell for."), H, qas, ch, js=js, links=["training", "safety", "posttrain"])

    # ------------------------------------------------------------ inference
    def infra(self):
        T, F, D, S = self.T, self.F, self.D, self.S
        i = 0 if self.zh else 1
        ch = {}
        W = D["router"]
        H = self.hd("infra", T("推理与基建", "Inference and infrastructure"))
        ratio = statistics.median(r["out"] / r["in"] for r in W if r["in"] and r["out"])
        H += sec(T("一次回答分两步，瓶颈不一样", "Answering has two halves with different limits"), T("先把你的问题一次读完，再一个字一个字写出来。", "First it reads your whole question in one go, then writes one token at a time."),
                 tiles([(T("读（预填充）", "Reading (prefill)"), T("拼算力", "Compute"), T("几万字可以同时算，显卡跑得很满", "tens of thousands of tokens at once, with the chip fully busy"), ""), (T("写（解码）", "Writing (decode)"), T("拼带宽", "Bandwidth"), T("每写一个字，都要把参数从显存里读一遍", "every token means reading the weights from memory again"), ""),
                        (T("写比读贵", "Writing costs more"), f"{ratio:.0f}×", T(f"{len(W)} 个在售模型的中位数", f"median of {len(W)} models on sale"), ""), (T("读过的再读", "Reading it again"), f"{F['hit'] * 100:.0f}%", T("缓存命中时付原价的比例，中位数", "share of the full price when cached, median"), "")]))
        G = {}
        for r in W:
            if r["cache"] and r["in"] and r["cache"] < r["in"] and r["d"] >= F["ago"]:
                G.setdefault(r["id"].split("/")[0], []).append(r["cache"] / r["in"])
        who = {p: v[0 if self.zh else 1] for v in LAB.values() for p in v[2]}
        L = sorted(((who[k], statistics.median(v)) for k, v in G.items() if k in who and len(v) >= 2), key=lambda q: q[1])
        H += sec(T(f"缓存打几折：{L[0][0]}收 {L[0][1] * 100:.0f}%，{L[-1][0]}收 {L[-1][1] * 100:.0f}%", f"Cached text: {L[0][0]} charges {L[0][1] * 100:.0f}%, {L[-1][0]} {L[-1][1] * 100:.0f}%"), T("重读同样内容时，付原价的百分之几，取各家过去一年新模型的中位数。智能体每一轮都要重读前文，这个折扣比标价更影响账单。", "The share of the full price paid to reread the same text, median of each company's models from the past year. Agents reread everything each turn, so this matters more than the list price."),
                 bars([(a, "", v / L[-1][1], f"{v * 100:.0f}%", "s") for a, v in L]), "cache", True)
        ch["cache"] = dict(t="rows", sub=T("缓存命中时付原价的百分之几，越低越省", "Share of the full price for cached text; lower is cheaper"), r=[dict(n=a, s="", v=v / L[-1][1], t=f"{v * 100:.0f}%", c="s") for a, v in L], o=dict(val=70, lab=220))
        C = [(T("专家混合", "Mixture of experts"), T("总参数很大，每个字只用几十分之一。费用跟着用到的部分走。", "Many parameters, only a few in use per token. Cost follows the part in use.")), (T("4 位精度", "4-bit weights"), T("体积降到四分之一，同一张卡能装更大的模型，读参数也更快。", "A quarter of the size, so a card holds a larger model and reads it faster.")), (T("小草稿", "Drafting"), T("小网络先猜几个字，大模型一次检查。原论文快了 2 到 3 倍，答案不变。", "A small network guesses ahead and the large one checks in one pass: 2 to 3 times faster in the original paper, with the same answer.")),
             (T("缓存分页", "Paged cache"), T("像电脑管理内存一样管理对话缓存。vLLM 用它把吞吐提高了 2 到 4 倍。", "Manages the conversation cache the way a computer pages memory. It raised vLLM's throughput 2 to 4 times.")), (T("随到随批", "Continuous batching"), T("新请求随时插进正在跑的一批里，不用等整批结束，显卡很少空转。", "New requests join a running batch instead of waiting for it to finish, so chips rarely idle.")), (T("读写分开", "Splitting reading and writing"), T("读和写放到不同的机器上，各用合适的芯片，互不拖累。", "Reading and writing run on different machines, each with the right chip, and neither slows the other."))]
        H += sec(T("省钱的六个办法", "Six ways to cut the bill"), "", '<div class="tc">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in C) + "</div>")
        # what share of each open model works on a token
        A = []
        for w in D["weights"]:
            tot, act = w["b"] or S["total"].get(w["hf"], 0), S["active"].get(w["hf"])
            if tot > 90 and act and act < tot * .5:
                A.append((w["n"], act, tot))
        A = sorted({(a[1], round(a[2])): a for a in A[::-1]}.values(), key=lambda a: -a[2])[:10]      # one line for versions of the same size
        if A:
            mx = max(a[1] / a[2] for a in A)
            H += sec(T("大模型每次只动用一小部分", "Large models use only a small part of themselves"), T("开放模型公布的数字：每个字实际参与计算的参数，占总参数的比例。", "From the open models' own pages: the parameters that work on each token, as a share of the total."), bars([(esc(n), T(f"{self.big(a * 1e9)}，共 {self.big(t * 1e9)}", f"{self.big(a * 1e9)} of {self.big(t * 1e9)}"), a / t / mx, f"{a / t * 100:.1f}%", "v") for n, a, t in A]).replace('class="bk"', 'class="bk lw"'), "moe", True)
            ch["moe"] = dict(t="rows", sub=T("每个字用到的参数占总参数的比例", "Share of parameters used on each token"), r=[dict(n=n, s=f"{self.big(a * 1e9)} / {self.big(t * 1e9)}", v=a / t / mx, t=f"{a / t * 100:.1f}%", c="v") for n, a, t in A], o=dict(val=80, lab=250))
        tf = lambda v: f"{v / 1e12:,.0f}" if v else "—"  # noqa: E731
        hw = sorted(D["hardware"], key=lambda c: c["date"], reverse=True)
        H += sec(T("主要芯片对比", "The main chips"), T("算力单位是每秒万亿次。写字的速度主要看显存带宽，能装多大的模型看显存。", "Computation in trillions of operations a second. Bandwidth sets writing speed; memory sets how large a model fits."), table([T("芯片", "Chip"), T("公司", "Maker"), T("推出", "Released"), T("8 位算力", "FP8"), T("4 位算力", "FP4"), T("显存", "Memory"), T("带宽", "Bandwidth"), T("功耗", "Power")],
                 [[esc(re.sub(r"^(NVIDIA|Google|Amazon|AMD Instinct) ", "", c["name"])), esc(MZ.get(c["maker"], c["maker"]) if self.zh else c["maker"]), self.ym(c["date"]), tf(c["fp8"]), tf(c["fp4"]), f"{c['mem'] / 1e9:.0f} GB" if c["mem"] else "—", f"{c['bw'] / 1e12:.1f} TB/s" if c["bw"] else "—", f"{c['tdp']:,.0f} W" if c["tdp"] else "—"] for c in hw], 2))
        H += sec(T("下一步：给写字单独做芯片", "Next: chips made just for writing"), "", '<div class="tc">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in [
            ("Vera Rubin", T("英伟达的新一代机柜已在 2026 年 8 月开始量产出货，公司说这是它上量最快的产品。", "Nvidia's new rack began production shipments in August 2026, and the company calls it its fastest ramp.")),
            ("Groq 3 LPX", T("专门负责写的机柜，256 颗芯片共 128 GB 片上内存，带宽 640 TB/s，和 Rubin 搭配使用。英伟达说已经投产。", "A rack only for writing: 256 chips with 128 GB of on-chip memory and 640 TB/s, paired with Rubin. Nvidia says it is in production.")),
            (T("自研芯片", "In-house chips"), T("谷歌 TPU、亚马逊 Trainium 已经大规模用于自家和 Anthropic 的模型，减少对英伟达的依赖。", "Google's TPU and Amazon's Trainium already serve their own models and Anthropic's at scale, easing reliance on Nvidia."))]) + "</div>", None, True)
        H += f'<section class="srx">{self.srcs(S["infra_src"])}</section>'
        qas = [(T("为什么同一个模型在不同平台速度不一样？", "Why is the same model faster on some platforms?"), T("芯片、压缩精度和一批塞多少请求都不同。便宜的平台常用更低的精度或更大的批次，速度和质量都可能差一点。", "Chips, precision and batch size differ. Cheap platforms often use lower precision or larger batches, which can cost some speed and quality.")),
               (T("怎么马上省钱？", "How can I save right away?"), T("固定不变的内容放在提示词最前面，让缓存命中；简单任务换便宜的型号；不着急的活用批量接口，很多公司打五折。", "Put what never changes at the start of the prompt so it is cached, use cheaper models for simple jobs, and send work that can wait through batch APIs, often at half price."))]
        return self.write("infra", T("大模型推理与基建：成本构成、缓存价格和芯片对比", "Inference for large models: what it costs, cached prices and chips"), T("大模型回答问题的成本从哪里来，各家缓存价格对比，六种省钱技术，以及英伟达、谷歌、亚马逊、AMD 芯片参数。", "Where the cost of an answer comes from, cached prices by company, six ways to save, and chips from Nvidia, Google, Amazon and AMD."), H, qas, ch, links=["flagship", ("/industry/ai/", T("AI 算力", "AI compute")), ("/industry/memory/hbm.html", "HBM"), ("/industry/power/", T("电力", "Power"))])

    # ------------------------------------------------------------ images, sound and video
    def multimodal(self):
        T, F, D = self.T, self.F, self.D
        i = 0 if self.zh else 1
        ch, js = {}, {}
        H = self.hd("multimodal", T("多模态", "Images, sound and video"))
        Q = {}
        for r in D["router"]:
            k = r["d"][:4] + "Q" + str((int(r["d"][5:7]) + 2) // 3)
            Q.setdefault(k, []).append(r["i"])
        ks = [k for k in sorted(Q) if k >= "2025Q1"]
        sh = lambda k, t: round(sum(t in x for x in Q[k]) / len(Q[k]) * 100)  # noqa: E731
        ch["mm"] = dict(t="line", x=[f"{k[:4]}-{int(k[5]) * 3 - 1:02d}-15" for k in ks], lo=0, f="n", s=[dict(n=T("图片", "Images"), c="a", y=[sh(k, "image") for k in ks]), dict(n=T("视频", "Video"), c="v", y=[sh(k, "video") for k in ks]), dict(n=T("声音", "Audio"), c="s", y=[sh(k, "audio") for k in ks])], sub=T("每季度新上架模型里，能读图片、视频、声音的占比，%", "Share of newly listed models that take images, video and audio, %"))
        z = ks[-1]
        H += sec(T(f"新模型里 {sh(z, 'image')}% 能看图，{sh(z, 'video')}% 能看视频，{sh(z, 'audio')}% 能听声音", f"Of new models, {sh(z, 'image')}% read images, {sh(z, 'video')}% video and {sh(z, 'audio')}% audio"), T(f"按季度统计 OpenRouter 新上架的模型，单位是百分比。2025 年初能看图的是 {sh(ks[0], 'image')}%。", f"Models newly listed on OpenRouter each quarter, in per cent. In early 2025, {sh(ks[0], 'image')}% could read images."), svg("mm", T("多模态占比", "Share by input"), True, " md"), "mm")
        # who takes what
        who = {}
        for v in LAB.values():
            for p in v[2]:
                who[p] = v[i]
        M = {}
        for r in D["router"]:
            k = who.get(r["id"].split("/")[0])
            if k and r["d"] >= F["ago"]:
                M.setdefault(k, [set(), set()])
                M[k][0].update(r["i"])
                M[k][1].update(r["o"])
        cols = [(0, "image", T("看图", "Images in")), (0, "video", T("看视频", "Video in")), (0, "audio", T("听声音", "Audio in")), (0, "file", T("读文件", "Files in")), (1, "image", T("画图", "Images out")), (1, "audio", T("说话", "Speech out")), (1, "video", T("做视频", "Video out"))]
        rows = sorted(((k, [int(c in v[s]) for s, c, _ in cols]) for k, v in M.items()), key=lambda q: -sum(q[1]))
        H += sec(T("各家的接口能读什么、能产出什么", "What each company's models take in and give out"), T("过去一年在 OpenRouter 上架的模型，只要有一个支持就算。单独出售的画图、语音和视频产品没有算进来。", "Models listed on OpenRouter in the past year; one that can is enough. Separate image, speech and video products are not counted."),
                 '<div class="tw"><table class="hmt dot"><thead><tr><th></th>' + "".join(f"<th>{c[2]}</th>" for c in cols) + "</tr></thead><tbody>" + "".join(f"<tr><td>{esc(k)}</td>" + "".join(f'<td class="{"y" if x else "z"}{" o" if x and cols[n][0] else ""}"><span class="vh">{T("支持", "yes") if x else T("无", "no")}</span></td>' for n, x in enumerate(v)) + "</tr>" for k, v in rows) + "</tbody></table></div>", "io")
        js["tb"] = {"io": dict(h=[c[2] for c in cols], r=[[re.sub(r"[（(].*", "", k).strip(), v] for k, v in rows], dot=1, up=1, sub=T("实心点表示支持", "A filled dot means yes"))}
        bd = {}
        for k, a, en in BD:
            b = D["arena"].get(k)
            if b and k in ("vision", "text_to_image", "image_edit", "text_to_video", "image_to_video", "video_edit"):
                bd[k] = [T(f"{a}：用户投票榜", f"{en}: people's votes"), T(f"同一个要求让两个匿名模型做，用户选更好的。{self.big(b['votes'])}票，{b['n']} 个模型，{self.day(b['day'])}。", f"Two unnamed models get the same request and people pick the better. {self.big(b['votes'])} votes, {b['n']} models, {self.day(b['day'])}."), [[r[0], self.maker(r[1]), r[2], int(r[6].lower() not in ("proprietary", ""))] for r in b["rows"][:16]]]
        js["bd"], js["bd0"] = bd, "text_to_image"
        wi = {bd[k][2][0][1] for k in bd}
        H += (f'<section class="light"><h2 data-s="bd">{T("看图、画图、做视频，谁做得最好", "Who is best at seeing, drawing and filming")}</h2><p class="sub" id="bd-t"></p><div class="sgw"><div class="sg" id="bds">' + "".join(f'<button type="button" data-v="{k}"{" class=on" if k == "text_to_image" else ""}>{T(a, en)}</button>' for k, a, en in BD if k in bd) + '</div></div><div class="bdx" id="bd"></div></section>')
        H += sec(T("技术上是怎么做到的", "How it works"), "", '<div class="tc">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in [
            (T("把图切成小块当字读", "Pictures cut into tiles, read as words"), T("一张图切成几百到几千个小块，每块变成一个 token，和文字放在一起读。图越大越费钱，缩小再发能省不少。", "A picture becomes hundreds or thousands of tiles, each a token read alongside the text. Larger pictures cost more, so shrink them first.")),
            (T("从拼装到原生", "From bolted on to built in"), T("早期是给语言模型外接一个看图模块。现在多数旗舰从预训练起就混着图片、声音一起学，看图表和界面准得多。", "Early versions attached a vision module to a language model. Most flagships now learn from text, pictures and sound together from the start, and read charts and screens far better.")),
            (T("画图：从噪点到作品", "Drawing: from noise to picture"), T("扩散模型从一片噪点开始一步步修出图像。新一代先让语言模型想好构图和文字，再交给它画，所以招牌上的字终于能写对。", "Diffusion models refine noise into an image. Newer systems have a language model plan the layout and wording first, which is why signs are finally spelled right.")),
            (T("说话：不再转成文字", "Speech without transcription"), T("过去要先转文字、再回答、再念出来，慢而且听不出语气。直接处理声音的模型能随时被打断，也能听出情绪。", "It used to transcribe, answer, then read aloud: slow and deaf to tone. Models that work on sound directly can be interrupted and hear mood.")),
            (T("操作电脑：看屏幕点鼠标", "Using a computer"), T("模型看截图、决定点哪里、再看结果。能用没有接口的老软件，但比直接调用接口慢，也更容易被网页上的文字骗。", "The model sees a screenshot, decides where to click and looks again. It can drive old software with no API, but is slower and more easily fooled by text on a page.")),
            (T("世界模型：能走进去的画面", "Worlds you can enter"), T("谷歌 Genie 4 根据一句话实时生成带声音的场景，每秒 24 帧，能走动大约一分钟，目前只给测试者用。", "Google's Genie 4 turns a sentence into a live scene with sound at 24 frames a second that you can walk through for about a minute. Only testers have it so far."))]) + "</div>")
        H += f'<section class="srx">{self.srcs([("https://deepmind.google/models/genie/", "Genie 4", "Genie 4"), ("https://lmarena.ai/leaderboard", "LMArena 榜单", "LMArena boards")])}</section>'
        a, b_ = bd["text_to_image"][2][0], bd["text_to_video"][2][0]
        qas = [(T("现在画图和做视频用哪个最好？", "Which is best for pictures and video now?"), T(f"按盲选投票，画图第一是 {a[0]}，做视频第一是 {b_[0]}。前几名差距不大，风格和价格也要考虑。", f"In blind votes {a[0]} leads for pictures and {b_[0]} for video. The leaders are close, so style and price matter too.")),
               (T("AI 生成的图能商用吗？", "Can I use AI pictures commercially?"), T("看平台条款，多数付费版允许。但纯 AI 生成的图在美国一般得不到版权保护，模仿已有角色仍可能侵权。中国和欧盟还要求标明是 AI 生成。", "Check the terms; most paid plans allow it. In the US a purely AI-made picture generally gets no copyright, and copying known characters can still infringe. China and the EU also require labels."))]
        return self.write("multimodal", T("多模态大模型：看图、听声音、画图和做视频谁最强", "Multimodal models: who leads in vision, images, speech and video"), T("各家大模型能读能产出什么，看图、画图、改图和做视频的投票榜，以及原生多模态和世界模型怎么工作。", "What each company's models take in and give out, vote boards for vision, images and video, and how built-in multimodality and world models work."), H, qas, ch, js=js, links=["ranking", "frontier", ("/industry/ai/", T("AI 算力", "AI compute"))])

    # ------------------------------------------------------------ safety and privacy
    def safety(self):
        T, S = self.T, self.S
        i = 0 if self.zh else 1
        ch = {}
        H = self.hd("safety", T("安全与隐私", "Safety and privacy"))
        yes = {"y": T("默认会", "Yes, by default"), "a": T("注册时问你", "Asks at sign-up"), "n": T("默认不会", "No")}
        H += sec(T("你的对话会不会被拿去训练", "Are your chats used for training?"), T("只看个人版。企业版和接口一般不用客户内容训练。条款会改，以各家页面为准，核对于" + self.day(S["checked"]) + "。", f"Personal plans only; business plans and APIs generally do not train on customers' content. Terms change, so check each page. Reviewed {self.day(S['checked'])}."),
                 '<div class="tw"><table class="tb pv"><thead><tr>' + "".join(f"<th>{x}</th>" for x in (T("产品", "Product"), T("用来训练吗", "Trains on chats?"), T("怎么关掉", "How to turn it off"), T("保存多久", "How long it is kept"), "")) + "</tr></thead><tbody>"
                 + "".join(f'<tr><td><b>{r[0]}</b></td><td><span class="{"yes" if r[1] == "y" else ""}">{yes[r[1]]}</span><br>{r[2 + i]}</td><td>{r[4 + i]}</td><td>{r[6 + i]}</td><td>{link(r[8], T("原文", "Source"))}</td></tr>' for r in S["privacy"]) + "</tbody></table></div>" + f'<p class="nt">{T("点赞、点踩等反馈，即使关掉了训练，多数公司仍然可能使用。不要把身份证号、密码、病历和公司机密发给个人版。", "Most companies may still use feedback such as thumbs up even with training off. Keep ID numbers, passwords, medical records and company secrets out of personal plans.")}</p>')
        H += sec(T("最强的模型，自家评为“严重”风险", "Its own maker calls the strongest model a critical risk"), T("OpenAI 在 2026 年 12 月 21 日公布 GPT-Ada，网络攻击能力第一次达到它自己定的最高一档，所以只给受邀的机构用。", "OpenAI announced GPT-Ada on 21 December 2026. It is the first to reach the company's own highest level for cyber attacks, so only invited organisations may use it."),
                 table([T("领域", "Area"), T("OpenAI 的评级", "OpenAI's rating"), T("意思是", "What that means")], [[r[i], f'<b style="color:var(--{"ca" if r[2] == "Critical" else "cv"})">{r[3] if self.zh else r[2]}</b>', f'<span style="white-space:normal">{r[4 + i]}</span>'] for r in S["risk"]], 3), None, True)
        J = S["inject"]
        mx = S["inject_prev"]
        H += sec(T("提示词注入：网页上的一句话就能让智能体听别人的", "Prompt injection: a line on a web page can hijack an agent"), T(f"智能体会读邮件和网页，坏人把指令藏在里面。下面是 Claude Opus 5.6 被攻破的比例，来自 Anthropic 自己的报告。不加防护时，上一代 Opus 5.5 是 {mx}%。各家测法不同，不能直接比较。", f"Agents read mail and web pages, and attackers hide instructions there. These are the shares of attacks that worked on Claude Opus 5.6, from Anthropic's own report; without safeguards, Opus 5.5 stood at {mx}%. Labs test differently, so figures do not compare across them."),
                 bars([(r[i], "", r[2] / max(x[2] for x in J), f"{r[2]}%", "v") for r in J]).replace('class="bk"', 'class="bk lw"') + f'<p class="nt">{T("自己用的时候：发邮件、付款、删除文件这类操作要人点确认；不要让同一个智能体既能读陌生网页，又能碰到机密资料。", "When you use agents: require a person to confirm sending, paying and deleting, and do not let one agent both read unknown pages and reach confidential files.")}</p>', "inj")
        ch["inj"] = dict(t="rows", sub=T("Claude Opus 5.6 被提示词注入攻破的比例，Anthropic 报告", "Injection attacks that worked on Claude Opus 5.6, per Anthropic"), r=[dict(n=r[i], s="", v=r[2] / max(x[2] for x in J), t=f"{r[2]}%", c="v") for r in J], o=dict(val=80, lab=310))
        K = S["steal"]
        H += sec(T("偷师：用假账号大量提问，训练自己的模型", "Copying a rival by asking it questions"), T("Anthropic 在 2026 年 9 月说，有七家中国公司用大量账号套取 Claude 的回答。下面是它点名的问答次数，这是单方说法。", "In September 2026 Anthropic said seven Chinese companies had used many accounts to harvest Claude's answers. These are the exchanges it attributes to four of them, in millions. This is one side's claim."),
                 bars([(r[i], "", r[2] / K[0][2], T(self.big(r[2] * 1e6) + "次", f"{r[2]:g} million"), "p") for r in K]), "steal", True)
        ch["steal"] = dict(t="rows", sub=T("Anthropic 单方指称的问答次数，2026 年 9 月", "Exchanges alleged by Anthropic, September 2026"), r=[dict(n=r[i], s="", v=r[2] / K[0][2], t=T(self.big(r[2] * 1e6) + "次", f"{r[2]:g} million"), c="p") for r in K], o=dict(val=120, lab=200))
        H += sec(T("法律管到哪一步", "Where the law stands"), T("橙色是还没生效的。美国没有联邦层面的统一法律，由各州自己定。", "Dates in amber are still to come. The US has no federal law, so states set their own."), '<div class="lwx">' + "".join(f'<div{"" if l[0] <= self.now else " class=f"}><time>{self.day(l[0])}</time><b>{l[1 + i]}</b><p>{l[3 + i]}</p></div>' for l in S["laws"]) + "</div>")
        H += f'<section class="srx">{self.srcs(S["safe_src"])}</section>'
        qas = [(T("公司资料能发给 ChatGPT 这类工具吗？", "Can I paste company files into a chatbot?"), T("个人版不要。用公司签了合同的企业版，默认不训练，也有删除和审计条款。最敏感的资料可以用开放模型在自己的服务器上跑。", "Not into a personal plan. Use a business plan under contract, which does not train by default and has deletion and audit terms. For the most sensitive files, run an open model on your own servers.")),
               (T("删掉对话就真的没了吗？", "Is a deleted chat really gone?"), T("多数公司会在 30 天内从系统里删除。已经用于训练的部分收不回来，被安全审核标记的内容会保留更久。", "Most companies remove it within 30 days. What has already been trained on cannot be recalled, and chats flagged for safety are kept longer.")),
               (T("DeepSeek 安全吗？", "Is DeepSeek safe to use?"), T("它的隐私政策写明数据存在中国。在意这一点，可以下载它的开放模型自己部署，或者用其他国家平台托管的同一个模型，数据就不经过它。", "Its policy says data is kept in China. If that matters, run its open weights yourself or use the same model hosted elsewhere, and your data never reaches it."))]
        return self.write("safety", T("大模型安全与隐私：聊天记录会不会被拿去训练，怎么关掉", "AI safety and privacy: who trains on your chats and how to stop it"), T("ChatGPT、Claude、Gemini、Grok、DeepSeek、Mistral 的隐私条款对照和关闭方法，前沿模型的风险评级、提示词注入、蒸馏争议和各国法律。", "Privacy terms of ChatGPT, Claude, Gemini, Grok, DeepSeek and Mistral side by side and how to opt out, plus risk ratings, prompt injection, distillation claims and the law."), H, qas, ch, links=["data", "frontier", "flagship"])

    # ------------------------------------------------------------ the newest techniques
    def frontier(self):
        T, S, D = self.T, self.S, self.D
        i = 0 if self.zh else 1
        js = {}
        st = {"live": T("已普遍使用", "In wide use"), "new": T("刚上线", "Just arrived"), "lab": T("还在研究", "Research")}
        n = {k: sum(t["s"] == k for t in S["tech"]) for k in st}
        H = self.hd("frontier", T("前沿技术", "New techniques"))
        A = S["adopt"]
        cn = {c[0]: sum(c[0] in r[1].split() for r in A["rows"]) for c in A["cols"]}
        top = sorted((c for c in A["cols"] if c[0] != "m1"), key=lambda c: -cn[c[0]])
        H += sec(T(f"八个开源旗舰都能读百万字，做法各不相同：用得最多的技术也只有 {cn[top[0][0]]} 个在用", f"Eight open flagships all read a million tokens, each in its own way: no technique is in more than {cn[top[0][0]]}"), T("只统计模型说明里写明的。空白表示没有提到，不等于没有用。闭源公司很少公布结构，所以不在表里。", "Only what each model's own page states. A blank means not mentioned, not absent. Closed labs rarely publish their designs, so they are not here."),
                 '<div class="tw"><table class="hmt dot"><thead><tr><th></th>' + "".join(f"<th>{c[1 + i]}</th>" for c in A["cols"]) + "</tr></thead><tbody>" + "".join(f"<tr><td>{link(r[2], esc(r[0]))}</td>" + "".join(f'<td class="{"y" if c[0] in r[1].split() else "z"}"><span class="vh">{T("有", "yes") if c[0] in r[1].split() else T("未提到", "not stated")}</span></td>' for c in A["cols"]) + "</tr>" for r in A["rows"]) + "</tbody></table></div>", "ad")
        js["tb"] = {"ad": dict(h=[c[1 + i] for c in A["cols"]], r=[[r[0], [int(c[0] in r[1].split()) for c in A["cols"]]] for r in A["rows"]], dot=1, up=1, sub=T("实心点表示模型说明里写明用了", "A filled dot means the model's page says so"))}
        H += sec(T(f"{len(S['tech'])} 项技术：{n['live']} 项已普遍使用，{n['new']} 项刚上线，{n['lab']} 项还在研究", f"{len(S['tech'])} techniques: {n['live']} in wide use, {n['new']} just arrived, {n['lab']} in research"), "",
                 '<div class="tc">' + "".join(f'<div id="{t["k"]}"><h3>{t["zh"] if self.zh else t["en"]}<i class="st {t["s"]}">{st[t["s"]]}</i></h3><p>{t["zb"] if self.zh else t["eb"]} <a class="src" href="{t["u"]}" target="_blank" rel="noopener">{T("出处", "Source")}</a></p></div>' for t in S["tech"]) + "</div>", None, True)
        H += sec(T("这些技术在解决三个问题", "They all attack three problems"), "", '<div class="tc">' + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in [
            (T("读得长，又不能太贵", "Reading more without paying more"), T("智能体要一直记着前面几十万字。稀疏注意力、线性注意力、读写分开和 4 位精度，都是让长文更便宜。", "Agents must keep hundreds of thousands of tokens in mind. Sparse and linear attention, separate reading and 4-bit weights all make long text cheaper.")),
            (T("想得深，又不能更大", "Thinking deeper without growing"), T("循环结构、查表记忆和新的层间连接，让同样的显存装下更多能力，普通电脑也能跑得动。", "Loops, lookup memory and new residual links fit more ability into the same memory, down to ordinary computers.")),
            (T("学得快，少靠人", "Learning faster with fewer people"), T("同步蒸馏省训练步数，智能体自己管理上下文，AI 帮着做实验，都在减少人工。", "On-policy distillation saves steps, agents manage their own context and AI runs experiments, all cutting human work."))]) + "</div>")
        H += f'<section class="srx">{self.srcs([("https://www.turingpost.com/p/glm-5-4-inkling-2-mini-why-looped-transformers-and-why-now", "循环结构解读", "Why looped transformers"), *S["post_src"][:1], ("https://metr.org/time-horizons/", "METR 任务时长", "METR time horizons")])}</section>'
        qas = [(T("Transformer 会被取代吗？", "Will the Transformer be replaced?"), T("目前看是被改造。Kimi、Qwen 和英伟达的新模型把大部分层换成了线性注意力或状态空间结构，但都保留了一部分传统注意力，因为精确查找原文还得靠它。", "So far it is being rebuilt. New models from Kimi, Qwen and Nvidia swap most layers for linear attention or state-space designs, yet all keep some ordinary attention for exact lookup.")),
               (T("AI 会自己造出更强的 AI 吗？", "Will AI build better AI by itself?"), T("已经在帮忙写代码和跑实验。METR 估计它让 Anthropic 在目标明确的任务上进步快了大约一倍，但选什么题、结果可不可信，还是人来定。", "It already writes code and runs experiments. METR estimates that this roughly doubled Anthropic's pace on well-specified tasks, while people still choose the questions and judge the results."))]
        return self.write("frontier", T("大模型前沿技术：稀疏注意力、循环结构、查表记忆、扩散语言模型", "New techniques in large models: sparse attention, loops, lookup memory, diffusion"), T(f"{len(S['tech'])} 项正在改变大模型的新技术，每项说明做什么、谁在用、走到哪一步，以及八个开源旗舰的采用情况。", f"{len(S['tech'])} techniques changing large models: what each does, who uses it and how far along it is, with a table of eight open flagships."), H, qas, js=js, links=["posttrain", "infra", "open"])

    def all(self):
        return [self.overview(), self.ranking(), self.pace(), self.flagship(), self.opened(), self.training(), self.posttrain(), self.data(), self.infra(), self.multimodal(), self.safety(), self.frontier()]


def main():
    te.g.OUT = ROOT
    load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))  # noqa: E731
    D, C, S = load("data", "llm_dev.json"), load("content", "llm_dev.json"), load("content", "llm.json")
    for lang in ("en", "zh"):
        print("wrote", *Section(lang, D, C, S).all())


if __name__ == "__main__":
    main()
