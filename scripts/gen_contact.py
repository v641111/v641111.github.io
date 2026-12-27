"""Contact page: /contact.html and /zh/contact.html.

    python scripts/gen_contact.py

The form posts to /api/contact, a Cloudflare Worker in workers/contact that stores the
message and mails it to the owner. assets/zx/contact.js does the sending.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
_argv, sys.argv = sys.argv, ["gen_contact"]
import gen_home as gh  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g = gh.g
MAIL = "contact@zxcapitalgroup.com"  # public mailbox; the one the form mails to is a Worker secret and stays out of here


def build(lang):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    T = lambda a, b: a if zh else b  # noqa: E731
    path = f"{p}/contact.html"
    name = T("联系我们", "Contact us")
    title = T("联系我们：商务合作与数据授权 | 珍兴资本", "Contact us: partnerships and data licensing | ZX Capital")
    lede = T("商务合作、数据授权，或者发现数据有误，都可以在这里留言，或者直接发邮件。",
             "For partnerships, data licensing or a figure that looks wrong, leave a message here or send an email.")
    topics = [("business", T("商务合作", "Partnership")), ("license", T("数据授权", "Data licensing")),
              ("bug", T("数据有误或页面问题", "Wrong data or page problem")), ("other", T("其他", "Something else"))]
    radios = "".join(f'<label><input type="radio" name="topic" value="{k}"{" checked" if i == 0 else ""}><span>{v}</span></label>' for i, (k, v) in enumerate(topics))
    aside = [
        (T("商务合作", "Partnership"), T("写明公司名称、想怎么合作、大概什么时候开始。", "Say which company you are with, what you have in mind and roughly when.")),
        (T("数据授权", "Data licensing"), T(f'写明需要哪些页面或数据、多久取一次、用在哪里。哪些内容可以授权，见<a href="{p}/license.html">转载与数据授权</a>。',
                                       f'Say which pages or data you need, how often and what for. <a href="{p}/license.html">Reuse and data licensing</a> explains what can be licensed.')),
        (T("数据有误", "Wrong data"), T("写明是哪一页、哪个数字，最好附上你看到的正确来源。", "Say which page and which figure, with the correct source if you have it.")),
    ]
    b = (f'<header class="ch"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a><span>/</span><span>{name}</span></div><h1>{name}</h1><p class="sub">{lede}</p></header>'
         f'<div class="cg"><form id="cf" novalidate>'
         f'<fieldset class="tp"><legend>{T("想聊什么", "What is it about")}</legend>{radios}</fieldset>'
         f'<div class="two"><label class="f"><span>{T("怎么称呼你", "Your name")}</span><input name="name" maxlength="60" autocomplete="name" required aria-describedby="e-name"><small class="er" id="e-name"></small></label>'
         f'<label class="f"><span>{T("公司（选填）", "Company (optional)")}</span><input name="company" maxlength="100" autocomplete="organization"></label></div>'
         f'<label class="f"><span>{T("联系方式：邮箱、微信或电话", "Email, WeChat or phone")}</span><input name="contact" maxlength="120" autocomplete="email" required aria-describedby="e-contact"><small class="er" id="e-contact"></small></label>'
         f'<label class="f"><span>{T("留言内容", "Message")}</span><textarea name="message" rows="7" maxlength="3000" required aria-describedby="e-message"></textarea><small class="er" id="e-message"></small></label>'
         # people never see this field; form-filling scripts do
         f'<div class="hp" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>'
         f'<div class="sd"><button type="submit" id="sb">{T("发送留言", "Send message")}</button><p id="st" role="status" aria-live="polite"></p></div>'
         f'<p class="nt">{T("填写的内容只用来回复你，不会公开，也不会转给别人。请不要填写密码、银行卡或证件号码。详见<a href=\"/zh/privacy.html\">隐私说明</a>。", "What you enter is used only to reply to you. It is not published or passed on. Please do not include passwords, card numbers or ID numbers. See the <a href=\"/privacy.html\">privacy policy</a>.")}</p></form>'
         f'<div class="ok" id="ok" hidden tabindex="-1"><h2>{T("留言收到了", "Message received")}</h2><p class="sub">{T("我们会按你留的联系方式回复。", "We will reply using the contact details you left.")}</p><button type="button" id="again">{T("再写一条", "Write another")}</button></div>'
         f'<aside><section class="em"><h2>{T("直接发邮件", "Email us")}</h2><p><a id="ml" href="mailto:{MAIL}">{MAIL}</a></p><button type="button" id="mc" data-m="{MAIL}">{T("复制邮箱", "Copy address")}</button></section><h2>{T("写清楚这些，回复更快", "What helps us reply faster")}</h2><dl>' + "".join(f"<div><dt>{a}</dt><dd>{c}</dd></div>" for a, c in aside) + "</dl></aside></div>")
    ld = {"@context": "https://schema.org", "@type": "ContactPage", "name": title, "url": "https://zxcapitalgroup.com" + path,
          "mainEntity": {"@type": "Organization", "name": "ZX Capital", "url": "https://zxcapitalgroup.com/", "email": MAIL}}
    zx_ui.page(lang, title, lede, path, b, "contact", {}, ld=ld)
    return path


def main():
    g.OUT = ROOT
    print("wrote", build("zh"), build("en"))


if __name__ == "__main__":
    main()
