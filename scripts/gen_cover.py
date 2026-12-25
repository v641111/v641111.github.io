# -*- coding: utf-8 -*-
"""/zh/wechat-cover/: draws covers for the WeChat account (HK IPOs, US stocks, A-shares). Chinese only.

    python scripts/gen_cover.py

A tool for the site's owner: last in the Tools menu, kept out of search (generate_site.noindex) and of llms.txt.
All drawing is in assets/zx/cover.js.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_cover"]
import gen_home as gh  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv


def main():
    gh.g.OUT = ROOT
    body = ('<header class="cv"><h1>公众号封面</h1><p class="sub">改字，封面马上跟着变；标题里换行，封面也换行。</p>'
            '<div class="cp"><div class="sg" id="col"><button data-v="hk">港股打新</button><button data-v="us">美股</button><button data-v="cn">A股</button></div></div>'
            '<div class="cg"><canvas id="c-head" width="1800" height="766" role="img" aria-label="首图"></canvas><canvas id="c-square" width="766" height="766" role="img" aria-label="方图"></canvas></div>'
            '<p id="er" class="nt" hidden>图案没有载入，请刷新再试。</p>'
            '<div class="ce"><label>标题<textarea id="t" rows="2"></textarea></label><div><label>副标题<input id="s"></label><button id="rst" type="button">恢复默认文字</button></div>'
            '<div><div class="cs" id="cp"><button type="button" data-v="both">复制二合一</button><button type="button" data-v="head">复制首图</button><button type="button" data-v="square">复制方图</button></div>'
            '<p class="cd" id="sv">存成文件：<button type="button" data-v="both">二合一</button><button type="button" data-v="head">首图</button><button type="button" data-v="square">方图</button></p>'
            '<p class="cd" id="ce" role="status" hidden>这个浏览器不让网页复制图片，请用上面的「存成文件」。</p></div></div>'
            '<p class="nt">二合一的左边是首图，右边是方图。封面只用这一张，再分别框选 2.35:1 和 1:1。图片在浏览器里生成，不会上传。</p></header>')
    zx_ui.page("zh", "公众号封面 | 珍兴资本", "公众号封面制作：港股打新、美股、A股。", "/zh/wechat-cover/", body, "cover", {}, "/wechat-cover/", links=True, other="/calculator/")
    print("wrote /zh/wechat-cover/")


if __name__ == "__main__":
    main()
