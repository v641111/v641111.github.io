# -*- coding: utf-8 -*-
"""/zh/hk/bank-cards/: Hong Kong bank accounts and cards for mainland Chinese ID holders. Chinese only.

    python scripts/gen_bank_cards.py

Kept by hand: every figure below was read from the bank's own tariff or account page on CHECKED (links in `src`).
`tips` is what published guides report and the bank does not say: keep it apart from the bank's own figures.
Logos in assets/banks/ are the banks' own app or site icons. Look again when a tariff changes, and move CHECKED only after doing so. Known change ahead: Hang Seng, 1 April 2027.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_bank_cards"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, PATH = "https://zxcapitalgroup.com", "/hk/bank-cards/"
CHECKED = "2026-12-24"

# tags: app = opened on the phone; free = no monthly fee whatever the balance; cash = some mainland ATM costs nothing;
# fx = no foreign-currency fee on purchases. Cells: (big, small, good?)
BANKS = [
    dict(id="boc", name="中银香港", acc="自在理财", tags="app free fx",
         open=("手机开户", "人要在香港"), fee=("免", "没有最低存款要求"), cash=("50 元", "每次"), pay=("Mastercard", "免外币费"),
         need=["年满 18 岁，没有中银香港的个人储蓄或往来账户", "内地身份证和往来港澳通行证，有效期都还有 30 天以上", "7 天内开出的出入境记录电子文件", "内地手机号、内地地址、邮箱"],
         cost=["一般账户的低结余月费在 2019 年取消", "「自在理财」要求综合理财总值 1 万港元；不到的话，银行可以调整级别，收费表里没有因此加收月费"],
         use=["中银卡走银联取现，在内地每次收 50 港元，从人民币账户取收 50 元人民币", "Mastercard 扣账卡在内地取现也是每次 50 元，刷卡和网购免外币交易费", "手机开户先拿到的是中银卡，Mastercard 扣账卡要另外申请"],
         tips=["今年用 App 开户被拒的人变多了，可以带住址证明和投资证明再去分行试", "新户口的转账额度低，要转给没登记过的人，得去分行办", "有人反映，2026 年 9 月 8 日以后新发的卡加不进 Apple Pay"],
         src=[("收费表 2026.11", "https://www.bochk.com/dam/document/TnC/DEP/servicecharge_tc.pdf"), ("手机开户问答", "https://www.bochk.com/dam/more/accountopening/images/faq_sc.pdf")]),
    dict(id="hsbc", name="汇丰", acc="汇丰 One", tags="app cash fx",
         open=("手机开户", "人在内地也能申请"), fee=("100 港元", "留够 1 万港元就免"), cash=("免 / 40 港元", "汇丰取款机免，其他每次 40"), pay=("Mastercard", "免外币费"),
         need=["18 到 75 岁，没有汇丰的理财、投资户口或信用卡", "往来港澳通行证", "也可以去数码银行站自助开，或者到指定分行开"],
         cost=["2026 年 1 月 1 日以后新开、不是用香港身份证开的户口：最近三个月平均不到 1 万港元，每月收 100 港元", "存款、股票、基金都算进这 1 万", "2026 年以前开的户口免月费"],
         use=["Mastercard 扣账卡：内地汇丰取款机免手续费，其他银行每次 40 港元；消费和取现都免外币交易费", "银联提款卡：内地汇丰取款机每次 20 港元，其他银联取款机每次 50 港元", "不是用香港身份证开的新户口，头 6 个月转账和取现额度较低"],
         tips=["人在内地交完资料，要在 90 天内到香港激活", "不想等预约，可以早上直接去分行排队"],
         src=[("收费简介 2026.11", "https://www.hsbc.com.hk/content/dam/hsbc/hk/tc/docs/ways-to-bank/bank-tariff/20261101-guide.pdf"), ("手机开户", "https://www.hsbc.com.hk/zh-hk/ways-to-bank/mobile-apps/banking/account-opening/")]),
    dict(id="hase", name="恒生", acc="优进理财", tags="app free cash fx",
         open=("手机开户", "人要在香港，资料可以先交"), fee=("免", "2027 年 4 月起新开户有变"), cash=("免 / 40 港元", "汇丰取款机免，其他每次 40"), pay=("Mastercard", "免外币费"),
         need=["年满 18 岁，住在内地，办理时人在香港", "往来港澳通行证（要用手机 NFC 读取）", "出入境记录", "人在内地可以先在 App 交资料，通过后 90 天内到香港完成，不用去分行"],
         cost=["现在不收月费", "2027 年 4 月 1 日起新开、不是用香港身份证开的户口：不到 1 万港元，每月收 100 港元", "在那之前开的户口继续免"],
         use=["多货币 Mastercard 扣账卡：汇丰集团的境外取款机免手续费，其他每次 40 港元；消费和取现免外币交易费", "银联提款卡：内地银联取款机每次 40 港元，单笔超过 5,000 港元收 60 港元", "境外取现要先在银行设好每日额度", "新户口前 6 个月每天最多转 10 万港元"],
         src=[("收费简介", "https://www.hangseng.com/content/dam/wpb/hase/config/bde/pws/personal/servicecharges/pdfs/zh_HK/tariff_personal_c.pdf"), ("2027 年新收费", "https://www.hangseng.com/content/dam/wpb/hase/config/bde/pws/personal/servicecharges/pdfs/zh_HK/tariff_personal_c_revised.pdf"), ("手机开户", "https://www.hangseng.com/zh-hk/personal/banking/account-opening/mobile/")]),
    dict(id="scb", name="渣打", acc="快易理财", tags="free",
         open=("去分行", "手机开户只收香港身份证"), fee=("免", "优先理财才收费"), cash=("15 港元", "银联另收 0.5%"), pay=("Mastercard", "没有人民币余额收 0.95%"),
         need=["手机开户要有香港身份证，内地居民要去分行", "带身份证、通行证和入境凭证，还需要什么先打电话问分行"],
         cost=["快易理财和 Premium 理财免服务费", "优先理财不到 100 万港元，每季收 900 港元"],
         use=["银联提款卡在内地取现每次 15 港元，银联再收 0.5%", "多货币 Mastercard 扣账卡在内地取现每次 47 元人民币", "刷 Mastercard 扣账卡，户口里人民币够就免外币费，不够收 0.95%；但综合户口里的人民币储蓄户口只开给有香港身份证的人"],
         tips=["有人先在 App 里填好资料，再到香港分行面签，能省时间"],
         src=[("收费表 2026.10", "https://av.sc.com/hk/zh/content/docs/hk-service-charges-zh.pdf"), ("手机开户", "https://www.sc.com/hk/deposits/savings-accounts/mobile-account-opening/")]),
    dict(id="icbc", name="工银亚洲", acc="综合账户", tags="free cash",
         open=("去分行", "内地工行网点也能见证"), fee=("免", "开户先存 1 万港元"), cash=("免 / 15 港元", "工行取款机免，其他每次 15"), pay=("银联", "刷卡或扫码"),
         need=["往来港澳通行证和内地身份证原件", "不去香港的话，可以在内地指定工行网点见证开户，通行证上要有三个月以上的长期签注", "开投资服务另外要近三个月的住址证明"],
         cost=["综合账户、理财 e 时代都免月费；最低开户金额 1 万港元", "理财金账户不到 80 万港元收月费：50 万以上 30 港元，50 万以下 300 港元", "开户不满三个月就销户，收 200 港元"],
         use=["港币借记卡在内地工行取款机免手续费，其他银联取款机每次 15 港元", "每天最多取 2 万港元等值", "另办人民币借记卡，每年收 50 元人民币", "要先开通境外取款", "有银联标志的卡可以在内地银联商户刷"],
         tips=["港铁罗湖站和落马洲站有远程柜员机，早 8 点到晚 8 点，不用预约，当场拿卡", "其实是真人视频面签，一个人要 40 分钟到 1 小时，前面排几个人就别等了", "带上近三个月的住址证明，成功率高一些", "有人反映，内地身份证现在只能开储蓄户口"],
         src=[("收费表 2026.9", "https://v.icbc.com.cn/userfiles/resources/icbc/haiwai/asia/download/tc/2026/general_services_charges_260901_tc.pdf"), ("借记卡", "https://www.icbcasia.com/hk/tc/personal/banking/others/debit-card/default.html"), ("见证开户", "https://www.icbcasia.com/hk/tc/cross-border/cross-border-account-opening/account-opening-witness-service/default.html")]),
    dict(id="ccb", name="建行亚洲", acc="智选理财", tags="app free",
         open=("手机开户", "人要在香港"), fee=("免", "个人低结余不收费"), cash=("15 元", "每次"), pay=("银联", "刷卡"),
         need=["年满 18 岁，没有开过建行亚洲的户口", "内地身份证、往来港澳通行证和出入境记录", "手机要能定位，有 NFC", "App 叫「建行（港澳）」；没通过验证的，可以改去分行"],
         cost=["收费表里，月费只对私人财富和贵宾理财收，智选理财没有", "贵宾理财连续三个月不到 100 万港元，每月收 300 港元", "手机开户不收手续费"],
         use=["银联双币提款卡在银联取款机取现，每次 15 港元或 15 元人民币", "手机开的户口，一开始不能转账给别人，要带证明文件去分行开通"],
         tips=["十分钟左右填完，快的第二天早上就开好", "9 月以后审核变严，银行会打电话回访，漏接可能被拒，留意香港来电"],
         src=[("收费表", "https://www.asia.ccb.com/hongkong_tc/doc/about_us/F1168-banking-services.pdf"), ("手机开户", "https://www.asia.ccb.com/hongkong_sc/personal/accounts/eaccount.html"), ("开户文件", "https://www.asia.ccb.com/hongkong_tc/doc/personal/accounts/account_opening_document_requirement.pdf")]),
    dict(id="cmb", name="招商永隆", acc="一卡通", tags="",
         open=("去分行", "带通行证和身份证"), fee=("100 港元", "留够 1 万港元就免"), cash=("25 元", "每次"), pay=("银联", "刷卡"),
         need=["往来港澳通行证或中国护照，加内地身份证", "开理财或证券账户另外要近三个月的住址证明"],
         cost=["最近三个月平均不到 1 万港元，每个账户每月收 100 港元", "证券账户里有持仓、有理财、有贷款或用来发工资，也可以免", "18 岁以下、65 岁以上免"],
         use=["提款卡走银联取现，每次 25 港元或 25 元人民币，收费表没有给招商银行的取款机单独免费"],
         src=[("收费手册 2026.6", "https://www.cmbwinglungbank.com/wlb_corporate/files/hk/upload/service-guide/service-fee/Notice-of-Revision.pdf"), ("开户文件", "https://www.cmbwinglungbank.com/wlb_corporate/files/hk/upload/personal/deposits/identity-document-list01.pdf")]),
    dict(id="ds", name="大新银行", acc="优易理财", tags="app free cash fx",
         open=("手机开户", "支持访港旅客"), fee=("免", "没有最低结余要求"), cash=("免", "Mastercard 取款机"), pay=("Mastercard", "人民币免外币费"),
         need=["内地身份证和往来港澳通行证", "内地实名登记的手机号，内地住址", "一张有效的内地银联卡"],
         cost=["优易理财不到 1 万港元也不收低额结存月费", "2027 年 2 月 1 日起，优易理财的提款卡每年收 50 港元", "开户三个月内销户收 200 港元"],
         use=["多货币 Mastercard 扣账卡没有年费，在香港和境外取现，大新都不收手续费", "用人民币等 11 种货币消费，免外币交易费；别的货币收 1.95%"],
         tips=["在内地先填资料的，要在 90 天内到香港激活", "2026 年 12 月有人反映，现在 App 里就能选内地身份证"],
         src=[("手机开户", "https://www.dahsing.com/html/tc/digital/e_express_application.html"), ("扣账卡", "https://www.dahsing.com/html/tc/deposit/mcy_debit_card.html"), ("收费表", "https://www.dahsing.com/pdf/common/fees/fee_iaccount_tc.pdf")]),
    dict(id="citic", name="信银国际", acc="inMotion 动感银行", tags="app cash fx", short="先问银行",
         open=("手机开户", "人要在香港"), fee=("先问银行", "攻略说不收"), cash=("免", "Mastercard 取款机"), pay=("Mastercard", "人民币免外币费"),
         need=["内地身份证，自拍", "往来港澳通行证，还要填赴港签注的资料", "手机号和邮箱"],
         cost=["网上攻略说 inMotion 没有最低存款，也不收月费；没找到银行现在的公布，开户时问清楚"],
         use=["多币 Mastercard 扣账卡，走银通或 Mastercard 网络取现，信银不收手续费", "人民币等 10 种货币的消费免外币交易费，别的货币收 1.95%", "银联提款卡在香港以外取现，每次 50 港元或 50 元人民币"],
         tips=["用香港的手机流量，打开定位，十几分钟填完，1 到 5 个工作日批", "银联提款卡要等开户约一周后去分行申请，会寄到内地", "也有报道说 2025 年 8 月起收紧，要去柜台补证明，出发前先打电话"],
         src=[("手机开户", "https://www.cncbinternational.com/personal/e-banking/inmotion/tc/support/index.html"), ("多币扣账卡", "https://www.cncbinternational.com/personal/multi-currency-debit-card/tc/index.html"), ("扣账卡收费", "https://www.cncbinternational.com/_document/debit-card-fees-and-charges/tc/debit-card-fees-and-charges.pdf")]),
    dict(id="cmbc", name="民生香港", acc="民生银行香港分行", tags="", short="留 10 万免",
         open=("去分行", "先打电话预约"), fee=("10～50 港元", "留够 10 万港元就免"), cash=("不能", "没有银行卡"), pay=("不能", "没有银行卡"),
         need=["年满 18 岁，只能开个人户口，不开联名", "要达到分行的私人银行客户标准，先打 +852 2519 5568 问", "带证件原件，本人到香港分行办，最快约一周"],
         cost=["看最近三个月的平均总值：不到 1 万港元，每月 50 港元；1 万到 10 万，每月 10 港元；10 万以上免", "开户满三个月后才开始收", "三个月内销户收 150 港元"],
         use=["香港分行不办银行卡，也不办现金，内地的民生网点也不能代办存取款", "转数快免费，每天最多 15 万港元", "网上转到内地民生银行，每笔 60 港元；汇款进来不收费", "绑定第一家券商做银证转账免费"],
         src=[("收费表 2025.4", "https://hk.cmbc.com.cn/upload/Personal_Service_Charges.pdf"), ("开户须知", "https://hk.cmbc.com.cn/personal/account/mustknow/index.htm"), ("常见问题", "https://hk.cmbc.com.cn/personal/faq/index.htm")]),
    dict(id="za", name="ZA Bank", acc="众安银行，数字银行", tags="app free",
         open=("手机开户", "人要在香港"), fee=("免", "没有最低存款要求"), cash=("50 港元", "另加 1.95%"), pay=("Visa", "外币收 1.95%"),
         need=["年满 18 岁，内地身份证原件，有效期还有 30 天以上", "内地手机号，在香港能收短信", "一张内地储蓄卡，绑定的手机号和开户的一样", "国家移民管理局的出入境证明"],
         cost=["开户不用存钱，ZA Card 没有年费"],
         use=["在内地取现每次 50 港元，另加 1.95%", "刷卡走 Visa，人民币消费按外币算", "先给虚拟卡，实体卡在 App 里申请"],
         tips=["现在不是当场就批，要等审核", "实体卡工本费 35 港元"],
         src=[("内地旅客开户", "https://bank.za.group/hk/faqs/Individuals/Account_opening/Open_an_account_for_a_visitor_in_HongKong/66503e51b359be4a195230e8"), ("取现收费", "https://bank.za.group/hk/faqs/Individuals/ZA_Card/ATM/6650360fb359be4a195230b2")]),
    dict(id="welab", name="汇立银行", acc="WeLab Bank，数字银行", tags="app free fx",
         open=("手机开户", "人在香港，还要推荐码"), fee=("免", "没有最低存款要求"), cash=("1.5%", "每次最少 25 港元"), pay=("Mastercard", "人民币免外币费"),
         need=["年满 18 岁，内地身份证原件", "开户当天开出的出入境记录", "内地或香港的手机号和地址", "有效的推荐码"],
         cost=["开户免费，收费表里没有月费，扣账卡没有年费"],
         use=["在内地取现收 1.5%，最少 25 港元", "扣账卡支持人民币，消费免外币交易费", "实体卡寄到内地收 35 港元"],
         src=[("收费表 2026.10", "https://www.welab.bank/uploads/welab-general-service-charges-tc-20261024-clean.pdf"), ("内地旅客开户", "https://www.welab.bank/zh/support/account-opening-mcv/as-a-mainland-chinese-visitor-in-hong-kong-what-is-the-eligibility-to-open-a-welab-bank-account/")]),
    dict(id="ele", name="大象银行", acc="原天星银行，数字银行", tags="app free",
         open=("手机开户", "人要在香港"), fee=("免", "没有最低存款要求"), cash=("3%", "按取款金额"), pay=("Visa", "外币收 1.95%"),
         need=["银行没有公布内地居民的完整要求", "攻略里用的是内地身份证、往来港澳通行证和出入境记录，在香港用 App 办"],
         cost=["没有账户管理费，活期没有最低结余要求", "第一张实体卡 50 港元，没有年费"],
         use=["在香港以外取现收 3%", "刷 Visa，外币收 1.95%；打开「多币种交易」，用支持的货币付同一种货币就免", "可以汇款到内地的微信零钱或银行卡，收款人不用付费"],
         tips=["有内地新客户被要求证明在内地以外有 10 万港元资产，比如券商或银行结单", "汇到微信，每笔约 30 港元"],
         src=[("卡收费 2026.4", "https://foss-astr-sec-hk.platform.elebank.com/customer_file_service/prod/disclosure_1787104535118_38738939.pdf"), ("取现收费", "https://support.platform.elebank.com/personal/zh-hk/topic15_359"), ("官网", "https://www.elebank.com/zh-cn/index")]),
    dict(id="pa", name="平安数字银行", acc="平安集团，数字银行", tags="app free",
         open=("手机开户", "人要在香港"), fee=("免", "没有最低结余要求"), cash=("不能", "没有银行卡"), pay=("不能", "没有银行卡"),
         need=["年满 18 岁，第二代内地身份证", "最近三个月的出入境记录", "在香港能收短信的内地或香港手机号"],
         cost=["开户免费，余额少也不收费", "纸质月结单每份 100 港元，用电子的就行"],
         use=["不发银行卡，主要用来转账和存款"],
         tips=["内地客户也有人开通了港股、美股和基金户口"],
         src=[("开户问答", "https://www.pingandb.com/tc/faq.html"), ("收费", "https://www.pingandb.com/tc/charges_prime-rate.html")]),
    dict(id="ant", name="蚂蚁银行香港", acc="蚂蚁集团，数字银行", tags="app free",
         open=("手机开户", "官网只写了香港居民"), fee=("免", "没有最低结余要求"), cash=("不能", "没有银行卡"), pay=("扫码", "绑 AlipayHK"),
         need=["官网列的是香港居民的条件，没提内地居民", "今年的攻略说，人在香港可以选「内地居民身份证」开户，要手机号、邮箱和出入境记录"],
         cost=["开户免费，没有最低结余收费"],
         use=["证券户口只开给香港居民"],
         tips=["可以把港币汇到自己内地的支付宝", "绑定 AlipayHK 后，能直接用户口里的钱扫码", "交完资料，要在 60 天内把出入境记录发到银行指定的邮箱，不然申请会取消"],
         src=[("个人银行", "https://www.antbank.hk/personal-banking-services?lang=zh_hk")]),
]
PICK = [("", "全部", "点一家银行，看开户要带什么和完整收费。"),
        ("app", "手机就能开", "不用去分行。多数要求人已经在香港，还要有出入境记录。"),
        ("free", "不收月费", "余额再少也不收月费。"),
        ("cash", "内地取现免费", "用对应银行的取款机，不收手续费。"),
        ("fx", "消费免外币费", "在内地刷卡，银行不加收外币交易费。")]


def build():
    y, m, d = CHECKED.split("-")
    day = f"{y} 年 {int(m)} 月 {int(d)} 日"
    good = lambda b, k: k in b["tags"].split()  # noqa: E731
    cell = lambda t, on, lab: f'<span class="c{" ok" if on else ""}"><em>{lab}</em><b>{esc(t[0])}</b><small>{esc(t[1])}</small></span>'  # noqa: E731
    ul = lambda t, xs: f'<div><h3>{t}</h3><ul>' + "".join(f"<li>{esc(x)}</li>" for x in xs) + "</ul></div>"  # noqa: E731
    rows = ""
    for b in BANKS:
        links = "".join(f'<a href="{u}" target="_blank" rel="noopener nofollow">{esc(t)}</a>' for t, u in b["src"])
        rows += (f'<details class="bk" id="{b["id"]}" data-t="{b["tags"]}"><summary><span class="nm"><img src="/assets/banks/{b["id"]}.{"svg" if b["id"] == "scb" else "webp"}" alt="{esc(b["name"])}标志" width="44" height="44"><span><b>{esc(b["name"])}</b><small>{esc(b["acc"])}</small></span></span>'
                 f'{cell(b["open"], good(b, "app"), "内地身份证开户")}{cell(b["fee"], good(b, "free"), "月费")}{cell(b["cash"], good(b, "cash"), "内地取现")}{cell(b["pay"], good(b, "fx"), "内地消费")}</summary>'
                 f'<div class="dt{" d4" if b.get("tips") else ""}">{ul("开户条件", b["need"])}{ul("月费和免月费", b["cost"])}{ul("在内地使用", b["use"])}{ul("开过的人怎么说", b["tips"]) if b.get("tips") else ""}<p class="sr">银行原文：{links}</p></div></details>')
    seg = "".join(f'<button data-v="{v}"{"" if v else " class=on"}>{t}</button>' for v, t, _ in PICK)
    qas = [("内地居民现在还能开香港银行账户吗？", "可以。金管局 2026 年 6 月表示，内地客户仍可申请开户。不过各家审核比以前严，会问开户用途和资金来源，也可能不批。"),
           ("开户一般要带什么？", "往来港澳通行证、内地身份证、入境香港的凭证。用手机开户，多数银行还要国家移民管理局开出的出入境记录，微信里的国家移民管理局小程序可以申请。有的银行只认当天或 7 天内开出的，到了香港再开最稳妥。"),
           ("哪些香港银行不收月费？", "中银香港、渣打快易理财、工银亚洲综合账户、建行亚洲智选理财、ZA Bank、汇立银行、大新优易理财、大象银行、平安数字银行和蚂蚁银行，余额少也不收。恒生现在不收，2027 年 4 月 1 日起新开的户口不到 1 万港元，每月收 100 港元。汇丰 2026 年以后新开的户口和招商永隆，要留 1 万港元才免。民生香港要留 10 万。"),
           ("香港银行卡能在内地取现吗？", "能。有银联标志的卡，可以在内地的银联取款机取人民币；Mastercard 和 Visa 卡要找贴有相应标志的取款机。手续费从免费到每次 50 多港元。取之前先在银行 App 里打开境外取款并设好额度。"),
           ("香港银行卡能绑支付宝和微信吗？", "都可以绑境外的银联、Visa 和 Mastercard 卡，开户姓名要和 App 里的实名一致。不过不是每张卡都绑得上，汇丰的银联提款卡就有用户说绑不上。能不能绑，以 App 显示为准。"),
           ("绑支付宝、微信，借记卡是不是都免手续费？", "不是，看卡上的标志，不看是借记卡还是信用卡。银联国际公布，境外发行的银联卡在推广期内免手续费，没有写截止日期。Mastercard 和 Visa 卡，单笔 200 元以内免，超过 200 元按整笔收 3%，汇丰、恒生、ZA Bank 的扣账卡都算在内。付款前，App 会显示收多少。"),
           ("开户被拒了怎么办？", "先换一家，别在同一家连着重试。App 被拒的，可以带上住址证明、收入或投资证明去分行；分行约不到的，可以试 App。开户用途和资金来源照实说，不要用假资料，也不要找人代办。"),
           ("香港银行卡多久不用会停？", "各家不同，一般一到两年没有自己主动的交易，就会变成不动户，要联系银行才能恢复。每三到六个月自己转一笔就够了，利息入账不算。"),
           ("开了银行卡，可以直接买港股和打新吗？", "银行卡只是储蓄户口，买股票还要另开证券或投资户口。2026 年 5 月起，内地投资者在香港银行新开投资户口，要书面声明资金来自内地以外的合法来源。")]
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(a)}</summary><p>{esc(b)}</p></details>' for i, (a, b) in enumerate(qas))
    h = (f'<header class="bc"><h1>香港银行卡</h1><p class="sub">拿内地身份证去开户，15 家银行，看哪家能开、收不收月费、回内地怎么用。</p>'
         f'<div class="cb" id="cb"><div class="sg" id="pk">{seg}</div></div><p class="wy" id="wy" aria-live="polite">{PICK[0][2]}</p>'
         f'<div class="bl" id="bl"><div class="bh"><span>银行</span><span>内地身份证开户</span><span>月费</span><span>内地取现手续费</span><span>内地消费</span></div>{rows}</div>'
         f'<p class="nt">收费是最普通的户口，{day}按各银行公布的资料核对。银行随时会改，开户前再看一眼原文。「开过的人怎么说」来自网上公开的攻略，银行没有公布，可能已经变了。渣打、招商永隆、大象和蚂蚁没有公布针对内地居民的完整要求，去之前先问。</p></header>'
         f'<section class="us"><h2>先开哪家</h2><div class="u3">'
         f'<div><h3>只开一张</h3><p>选汇丰或中银香港，都能用手机开，有实体卡，多数港美股券商都接。汇丰要留 1 万港元，中银香港不收月费。</p></div>'
         f'<div><h3>常在内地用</h3><p>大新和信银国际的 Mastercard 扣账卡，取现和人民币消费银行都不收手续费。扫码多的话，再配一张银联卡，支付宝、微信免手续费。</p></div>'
         f'<div><h3>再配一张数字银行</h3><p>ZA Bank 和汇立有卡，手机就能开。想把港币转回内地，攻略里常用蚂蚁银行转到支付宝，或用大象银行转到微信。</p></div></div></section>'
         f'<section class="us st"><h2>去一趟香港，把卡办好</h2><div class="u3">'
         f'<div><h3>出发前</h3><ul><li>身份证和通行证，有效期最好都还有半年以上</li><li>内地手机号开国际漫游，在香港要收短信、接电话</li><li>装好银行 App，苹果手机要用香港区的 App Store；不少银行要用手机 NFC 读证件</li><li>备一份近三个月的信用卡账单当住址证明，再备一份券商或基金结单，去分行时可能用到</li><li>一张自己名下的内地储蓄卡</li><li>过关以后，在微信小程序「移民局12367」里申请出入境记录，要包含这次入境</li></ul></div>'
         f'<div><h3>开好以后</h3><ul><li>登记转数快，香港的银行之间转账实时到账，不收费</li><li>把转账额度调高，常用的收款人先登记好，有的银行要去分行，趁人在香港一起办</li><li>打开境外取款，设好额度和到期日，在内地取钱也算境外</li><li>月结单改成电子版，纸质的多半要收钱</li><li>绑支付宝、微信，先付一笔小的试试</li><li>实体卡一般用平邮寄到内地，留意信箱，四周还没到就找客服补寄</li></ul></div>'
         f'<div><h3>别让卡停掉</h3><ul><li>每三到六个月自己转一笔账，长期不动会变成不动户</li><li>换了通行证、手机号或住址，马上去更新</li><li>银行来信问资金来源、税务资料，按期回</li><li>不要帮别人收钱、转钱，也不要把卡借出去</li><li>不用的户口主动销掉，不过开户三个月内销户，多数要收 50 到 200 港元</li><li>存款保障是每人每家银行最多 80 万港元</li></ul></div></div></section>'
         f'<section class="us"><h2>回内地怎么花</h2><div class="u3">'
         f'<div><h3>取现金</h3><p>工银亚洲的卡去工行取，网点多，不收手续费。汇丰、恒生的 Mastercard 扣账卡去汇丰取，也不收。大新和信银国际的 Mastercard 扣账卡，找贴着 Mastercard 标志的取款机。取款机问用哪种货币结算时，选人民币。</p></div>'
         f'<div><h3>刷卡</h3><p>刷实体卡没有支付宝、微信那 3% 的手续费。银联卡能刷的地方最多；Mastercard 和 Visa 要看商户收不收外卡，大商场、酒店多半可以，小店常常不行。</p></div>'
         f'<div><h3>扫码</h3><p>绑支付宝或微信，收不收费看卡上的标志。银联卡免手续费；Mastercard 和 Visa 单笔 200 元以内免，超过就按整笔收 3%，借记卡也一样。汇丰的银联提款卡，有用户说绑不上。</p></div></div></section>'
         f'<section class="ot"><h2>没有放进表里的</h2><p>Mox 收内地旅客，但只限收到邀请的客户，开好还要从自己名下的银行卡转 1,000 港元进去。理慧银行（livi）要有邀请码，而且只给开企业户口的新客户。富融银行去年底起要推荐码或指定公司邮箱。</p><p>星展的普通户口不到 20 万港元，每月收 200 港元。交通银行香港不收月费，但有人在自助柜员机上开不成，被要求先预约。花旗免月费的 Citi Plus 只给本地客户。东亚的手机开户要香港身份证。</p></section>'
         f'<section class="qa"><h2>常见问题</h2><div>{faq}<p class="nt"><a class="go" href="/zh/hk/ipo/">有了港股账户，看打新日历</a></p><p class="nt">仅供参考，不是开户或投资建议。本站和这些银行没有合作关系，标志归各银行所有，只用来辨认。</p></div></section>')
    short = [dict(i=b["id"], n=b["name"], a=b["open"][0], f=b.get("short") or (b["fee"][0] if b["fee"][0] == "免" else "留 1 万免"), c=b["cash"][0], p=b["pay"][0], t=b["tags"]) for b in BANKS]
    title = "香港银行卡对比：内地居民开户条件、月费、内地取现和消费 | 珍兴资本"
    desc = f"{len(BANKS)} 家香港银行对比：中银香港、汇丰、恒生、渣打、工银亚洲、建行亚洲、招商永隆、大新、信银国际、民生香港、ZA Bank、汇立、大象等。内地身份证怎么开户，月费多少、怎么免，在内地取现和消费收多少钱。"
    ld = seo.ld({"@type": "WebPage", "name": "香港银行卡对比", "description": desc, "url": DOMAIN + "/zh" + PATH, "inLanguage": "zh-CN"},
                [("首页", "/zh/"), ("港股", "/zh/hk/"), ("香港银行卡", "/zh" + PATH)], qas, CHECKED)
    zx_ui.page("zh", title, desc[:155], "/zh" + PATH, h, "bank-cards", dict(rows=short, why={v: w for v, _, w in PICK}, day=CHECKED), PATH, ld, other="/hk/")


def main():
    g.OUT = ROOT
    build()
    f = os.path.join(ROOT, "sitemap.xml")
    s = old = open(f, encoding="utf-8").read()
    u = f"{DOMAIN}/zh{PATH}"
    if f"<loc>{u}</loc>" not in s:
        s = s.replace("</urlset>", f"  <url><loc>{u}</loc><changefreq>monthly</changefreq><priority>0.8</priority></url>\n</urlset>")
    if s != old:
        open(f, "w", encoding="utf-8", newline="\n").write(s)
    print("wrote /zh/hk/bank-cards/")


if __name__ == "__main__":
    main()
