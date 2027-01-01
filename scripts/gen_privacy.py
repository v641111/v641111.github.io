"""Privacy page: /privacy.html and /zh/privacy.html.

    python scripts/gen_privacy.py

gen_home.py calls build() each day beside the licence page. Say only what the site really
does: before adding advertising, a new tracker or a new form, change this page and DATE first.
The two statistics links use the ?zxa= switch of the analytics snippet in seo.py.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
_argv, sys.argv = sys.argv, ["gen_privacy"]
import gen_home as gh  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g = gh.g
DATE = ("2026 年 12 月 31 日", "December 31, 2026")
YT = "https://www.youtube.com/t/terms"
GP = "https://policies.google.com/privacy"
GA = "https://policies.google.com/technologies/partner-sites"
CF = "https://www.cloudflare.com/privacypolicy/"
ZO = "https://www.zoho.com/privacy.html"
GH = "https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement"


def ext(url, text):
    return f'<a href="{url}" target="_blank" rel="noopener">{text}</a>'


ZH = [
    ("", [f"这一页说明你访问珍兴资本（zxcapitalgroup.com 和它的子站）时，会留下哪些信息、用来做什么，以及怎么关掉。更新于 {DATE[0]}。"]),
    ("简单说", ["看网站不用注册，也不用登录。",
              "我们统计访问情况，用来改进页面，不会拿它去查你是谁。",
              "我们不出售个人信息。",
              "本站目前没有广告网络，也没有广告 Cookie。以后如果要放广告，会先更新这一页。"]),
    ("访问统计", ["本站用 Google Analytics 和 Cloudflare Web Analytics 了解哪些页面有人看。",
               "Google Analytics 会记录你打开的页面、停留多久、点了哪些按钮和链接、从哪个网站过来、大致在哪个城市，以及设备、浏览器和语言。它会在你的浏览器里放 Cookie（名字以 _ga 开头，最长保留 2 年），用来分辨是不是同一个浏览器再次访问。",
               "我们会记录有没有人使用计算器和表单，留言里写的内容不会发给统计工具。有些计算器会把参数写进网址，统计里记下的网址就可能带有这些数字。",
               f"数据由谷歌处理，见{ext(GA, '谷歌如何使用这些信息')}。Cloudflare 的统计不使用 Cookie。"]),
    ("怎么关掉统计", ["点<a href=\"/zh/privacy.html?zxa=off\" rel=\"nofollow\">关闭这个浏览器的统计</a>，之后本站和子站都不再加载上面两种统计工具。想恢复，点<a href=\"/zh/privacy.html?zxa=on\" rel=\"nofollow\">重新打开</a>。",
                 "这个选择存在你的浏览器里。换浏览器、换设备或清除浏览数据后，需要重新关一次。"]),
    ("你给我们的留言和邮件", ["在<a href=\"/zh/contact.html\">联系我们</a>留言时，我们会收到你填的称呼、公司、联系方式和内容，还有留言时间、国家或地区、页面语言，以及你是从本站哪一页过来的。",
                  "这些信息只用来回复你，不会公开，也不会转给别人。留言先存在 Cloudflare，再发到站长的邮箱；Cloudflare 上的那一份在发出约 90 天后删除，邮箱里的保留到不再需要为止。",
                  "为了挡住垃圾留言，系统会用加密处理过的 IP 地址计算当天的留言次数，不保存原始 IP。",
                  "想查看、更正或删除你的留言，在同一页再留一条，写明当时用的联系方式就行。",
                  f"发到 contact@zxcapitalgroup.com 的邮件由 {ext(ZO, 'Zoho')} 的邮箱服务接收和保存，我们会看到你的邮箱地址和邮件内容，同样只用来回复你。"]),
    ("存在你浏览器里的设置", ["一些计算器和工具会把你上次填的内容记在你自己的浏览器里，下次打开不用重填。这些内容不会传给我们，清除浏览数据就会删掉。",
                     "有的计算器会把参数写进网址，方便你收藏或分享。你把链接发给别人，对方就能看到这些参数。"]),
    ("为网站提供服务的公司", [f"网站放在 GitHub Pages 上，访问经过 Cloudflare。它们为了传送网页和防范攻击，会处理你的 IP 地址和浏览器信息，见 {ext(GH, 'GitHub')} 和 {ext(CF, 'Cloudflare')} 的隐私说明。",
                     "页面字体来自 Google Fonts。实时行情和地图由你的浏览器直接向数据方读取，例如腾讯财经、Hyperliquid、Coinbase、DefiLlama、Gold API 和 OpenFreeMap，它们也会看到你的 IP 地址。",
                     "页面上有通往亚马逊、微信公众号等网站的链接。点过去之后，按那些网站自己的隐私规则处理。"]),
    ("YouTube 数据", ["<a href=\"/zh/industry/creators/\">自媒体</a>板块用 YouTube 的官方接口（YouTube API Services）查找公开频道。我们的服务器每天查一次频道的名称、简介、地区、粉丝数和最近上传时间，不涉及你的任何信息，也不会读取你的 YouTube 账号。",
                   f"频道名称和网址每天更新，频道删除后我们也会删掉。YouTube 的内容和数据适用 {ext(YT, 'YouTube 服务条款')}和{ext(GP, '谷歌隐私权政策')}。"]),
    ("儿童", ["本站面向成年读者，不会有意收集 13 岁以下儿童的个人信息。"]),
    ("更改和联系", ["做法有变化时，我们会改这一页和上面的日期。有疑问，请到<a href=\"/zh/contact.html\">联系我们</a>留言或发邮件。"]),
]
EN = [
    ("", [f"This page explains what information is left behind when you visit ZX Capital (zxcapitalgroup.com and its subdomains), what it is used for and how to turn it off. Last updated {DATE[1]}."]),
    ("In short", ["You can read the site without an account or a login.",
                  "We measure visits to improve the pages, and do not use them to find out who you are.",
                  "We do not sell personal information.",
                  "The site currently has no ad network and no advertising cookies. If that changes, this page will be updated first."]),
    ("Visit statistics", ["The site uses Google Analytics and Cloudflare Web Analytics to see which pages are read.",
                          "Google Analytics records the pages you open, how long you stay, which buttons and links you use, the site you came from, your approximate city, and your device, browser and language. It places cookies in your browser (their names start with _ga and they last up to 2 years) to tell whether the same browser has been here before.",
                          "We record that a calculator or form was used. What you write in a message is never sent to the statistics tools. Some calculators put your inputs in the page address, so the address recorded in the statistics can contain those numbers.",
                          f"Google processes this data; see {ext(GA, 'how Google uses it')}. Cloudflare’s statistics do not use cookies."]),
    ("Turning statistics off", ["Choose <a href=\"/privacy.html?zxa=off\" rel=\"nofollow\">turn off statistics in this browser</a> and neither tool will load on this site or its subdomains. To undo it, <a href=\"/privacy.html?zxa=on\" rel=\"nofollow\">turn them back on</a>.",
                                "The choice is kept in your browser. You will need to make it again on another browser or device, or after clearing your browsing data."]),
    ("Messages and emails you send us", ["When you write to us on the <a href=\"/contact.html\">contact page</a>, we receive the name, company, contact details and message you enter, along with the time, your country or region, the page language and the page on this site you came from.",
                              "We use this only to reply to you. It is not published or passed on. The message is stored at Cloudflare and then sent to the site owner’s mailbox. The Cloudflare copy is deleted about 90 days after it is sent; the mailbox copy is kept until it is no longer needed.",
                              "To keep out spam, the system counts messages per day against a hashed IP address. It does not store the original address.",
                              "To see, correct or delete a message, send another one from the same page and mention the contact details you used.",
                              f"Email sent to contact@zxcapitalgroup.com is received and stored by {ext(ZO, 'Zoho')}, our mail provider. We see your address and what you write, and use them only to reply to you."]),
    ("Settings kept in your browser", ["Some calculators and tools remember what you last entered in your own browser, so you do not have to type it again. This is not sent to us, and clearing your browsing data removes it.",
                                       "Some calculators put your inputs in the page address so you can bookmark or share them. Anyone you send the link to can see those inputs."]),
    ("Companies that help run the site", [f"The site is hosted on GitHub Pages and delivered through Cloudflare. They process your IP address and browser details to deliver pages and stop attacks; see the privacy statements of {ext(GH, 'GitHub')} and {ext(CF, 'Cloudflare')}.",
                                          "Fonts come from Google Fonts. For live prices and maps, your browser asks the provider directly, for example Tencent Finance, Hyperliquid, Coinbase, DefiLlama, Gold API and OpenFreeMap, so they also see your IP address.",
                                          "Pages link to other sites such as Amazon and WeChat. Once you follow a link, that site’s own privacy rules apply."]),
    ("YouTube data", ["The <a href=\"/industry/creators/\">creators</a> section uses YouTube API Services to find public channels. Once a day our server looks up channel names, descriptions, regions, subscriber counts and the time of recent uploads. None of this involves your information, and we never read your YouTube account.",
                      f"Channel names and addresses are renewed daily and removed when a channel is gone. YouTube content and data are subject to the {ext(YT, 'YouTube Terms of Service')} and the {ext(GP, 'Google Privacy Policy')}."]),
    ("Children", ["The site is written for adults and does not knowingly collect personal information from children under 13."]),
    ("Changes and contact", ["If our practices change, we will update this page and the date above. For questions, please use the <a href=\"/contact.html\">contact page</a>."]),
]


def build(lang):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/privacy.html"
    name = "隐私说明" if zh else "Privacy"
    title = "隐私说明 | 珍兴资本" if zh else "Privacy Policy | ZX Capital"
    desc = ("珍兴资本网站会收集哪些信息、用来做什么、保存多久，以及怎么关闭访问统计。" if zh else
            "What information ZX Capital collects, what it is used for, how long it is kept, and how to turn visit statistics off.")
    h = gh.shell(lang, title, desc, path)
    h += (f'<div class="hx"><header class="hub-h"><div class="bc" style="margin:0"><a href="{p}/">{"首页" if zh else "Home"}</a> <span>/</span> '
          f'<span>{name}</span></div><h1>{name if zh else "Privacy policy"}</h1></header><div class="prose">')
    for i, (head, items) in enumerate(ZH if zh else EN):
        h += f"<h2>{head}</h2>" if head else ""
        h += '<ul style="padding-left:1.2em">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>" if i == 1 else "".join(f"<p>{x}</p>" for x in items)
    h += '</div><div style="height:50px"></div></div>'
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": "https://zxcapitalgroup.com" + path})
    g.page(path.strip("/"), zx_ui.reskin(h, lang, path, None, css=("text.css",)))
    return path


if __name__ == "__main__":
    g.OUT = ROOT
    print("wrote", build("zh"), build("en"))
