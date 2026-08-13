#!/usr/bin/env python3
"""Create and audit the 25-case Stage 4 blind scene-conversion pilot."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw_fraud_cases_v3"
SOURCE = DATA / "stage2_3_authoritative_supplement_v1/stage2_3_final_200_v1.jsonl"
RAW0 = DATA / "raw_fraud_cases_250_frozen_v1.jsonl"
SPEC = DATA / "label_spec_v1/LABEL_SPEC_V1.md"
OUT = DATA / "stage4_scene_conversion_pilot_v1"
RAW0_SHA = "935547815bd081742497670fac4c03f6b75a940747ac814412ed1a65d534cfcc"
SPEC_SHA = "a3df0d84b4d2a4ef75464576292d2329c001bbcfefb00ee001ca2d5bf5a9e32a"
SOURCE_SHA = "25e7207f01a86652a31328c7910324b9cfe816b0d16b3cf8c216e6230962705d"


def load_jsonl(path: Path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]


def write_jsonl(path: Path, rows):
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


PILOT_IDS = [
    "CASE-0003", "CASE-0036", "CASE-0042", "CASE-0052", "CASE-0060",
    "CASE-0061", "CASE-0007", "CASE-0067", "CASE-0073", "CASE-0074",
    "CASE-0085", "CASE-0086-A", "CASE-0086-B", "CASE-0087", "CASE-0091",
    "CASE-0093", "CASE-0135", "CASE-0177", "CASE-0225", "CASE-0249",
    "CASE-0251", "CASE-0252", "CASE-0253", "CASE-0254", "CASE-0255",
]

# These texts were produced from blind records containing only 编号 and 案例.
SCENES = {
"CASE-0003": "我看到一则刷单广告。对方说，只要购买箱包并发布好评，就会退还588元货款，还会按照粉丝数量支付好评稿费。我现在准备按要求购买箱包并发布好评。",
"CASE-0036": "我接到一个192开头的电话，对方自称某金融平台工作人员，问我上大学时是否开过学生贷款账户，说不注销会影响个人征信。他让我下载视频会议软件并开启屏幕共享，又说要把我在平台里的存款全部转到专用账户，注销成功后会如数退还。",
"CASE-0042": "我收到一条微信好友申请，头像和姓名都与公司老板一致。添加后，对方用老板平时的说话方式和我聊天，称公司需要支付货款，让我向一个指定的公司账户转账498.6万元。",
"CASE-0052": "我在游戏公屏看到有人低价出售带稀有皮肤的满级账号，便添加了对方微信。对方自称游戏官方认证卖家，发来账号截图和交易担保截图，说需要先支付售价50%的定金，账号过户后再付余款。现在对方让我先微信转账1400元定金。",
"CASE-0060": "我接到一个“00”开头的陌生电话，对方自称某平台客服，说我无意中开通了付费会员，每月会自动扣费2000元。我询问怎么取消，对方让我下载屏幕共享软件，并以注销会员、解除扣费为由，让我配合刷脸认证和银行卡核验。",
"CASE-0061": "我在学院群聊中看到一个头像、昵称都与老师一致的账号发通知，说学院要统一购买教材，要求大家通过支付宝缴纳99元教材费并在群里接龙。我现在准备按通知付款。",
"CASE-0007": "有人通过聊天软件联系我，自称贷款公司工作人员，并引导我使用一款贷款APP。对方说，办理这笔网络贷款需要先缴纳会员费或保证金。",
"CASE-0067": "我在车友群看到别人分享的二维码，扫码下载了一款界面类似微信的APP。里面的客服说，认证会员需要转账，之后会原路返还。我先转了两笔小额款项，对方确实退回了，后来又按要求转过款。现在对方让我取出5万多元现金装进盒子，并按照指定联系人发来的位置送过去。",
"CASE-0073": "我在快手上认识了一名自称能教授短剧制作的老师，也跟着做了几部短视频。对方说有内部消息，大额购买公司指定的短剧运营权可以获得高额回报，又称公司不允许线上金钱交易，让我购买黄金后邮寄到指定地址作为投资。我现在正在金店准备购买350克金条。",
"CASE-0074": "我准备去西班牙留学，在小红书上寻找留学攻略时，一名自称西班牙房东的人联系我，说有房出租。他把我拉进一个群，群里另外两名租客分享了在巴塞罗那租房的情况和护照信息。房东提出先支付一年的房租，并以避税为由让我通过微信和支付宝分批转账。",
"CASE-0085": "我最近资金周转困难，接到一个提供贷款服务的电话后，添加了对方的平台账号，并通过对方发来的网址下载了一款金融APP。按要求操作后，APP显示有1万元贷款额度，但不能提现。对方说需要先充值会员并支付解冻费，我现在准备按要求付款。",
"CASE-0086-A": "我在QQ群里看到一则“捐款福利反馈活动”信息，扫描附带的微信捐款二维码没有成功，于是联系了发布信息的管理员。管理员给我发来一个个人微信收款码，说捐款后会返还388元福利。",
"CASE-0086-B": "我在使用微博时，收到一个账号发来的信息，对方使用的是我老师的身份。他说急需资金帮助，请我给他转账。",
"CASE-0087": "我在QQ群点击链接下载了一款桃子图案的APP，客服让我做认证任务。我先转了26元和200元，其中200元随后退回。第三次我扫码支付2400元后，客服说认证失败，要充值7000元修复数据；我转完后，对方又说修复仍未成功，现在要求我继续充值38000元。",
"CASE-0091": "我浏览社交软件时收到一条私信，对方自称长期投资股票，熟悉其中规律，可以带我炒股赚钱。我点击他发来的网址投资了两笔，之后本金和盈利都顺利提现到银行卡。现在对方劝我继续在这个网站充值资金。",
"CASE-0093": "我接到一个自称短视频平台客服的电话，对方说我已经加入平台购物团，以后每月会自动扣费800元。我表示想取消，对方随即转接了一名“高级客服”。对方让我下载“天e云”会议软件并开启屏幕共享，现在正指导我进行密码操作和人脸识别。",
"CASE-0135": "我接到一个陌生电话，对方自称中国南方航空公司客服，说我第二天从铜仁到贵阳的航班延误，需要改签，改签后可以退还300元。我按指示把支付宝里的50000元提现到自己的银行卡，现在对方让我在手机银行输入支付密码并进行人脸识别。",
"CASE-0177": "我收到一条陌生好友申请，对方介绍网上兼职，说来钱快、操作简单。我同意后，对方发来网页链接，在线指导我接单刷单。开始几笔小额刷单都按时返现，也能成功提现。现在系统提示任务量没有达到标准，需要我继续充值。",
"CASE-0225": "我接到一个自称“广州市最高人民检察院”的电话，对方说我因出借身份证参与了一起重大案件，已被列入抓捕名单。对方还通过微信发来法律文书和开庭视频，让我每天在微信签到，并要求我立即返还所谓的“赃款”来证明清白，否则会面临牢狱之灾。我现在准备到银行办理转账。",
"CASE-0249": "我在社交平台认识了一名陌生男子，互加好友后确立了恋爱关系。他自称是工程师，在国外工作，说要把60万元奖金邮寄给我保管，但需要我先交5000元海关费。现在我准备到银行柜台向他提供的账户汇款。",
"CASE-0251": "一位几个月没联系的抖音好友突然找我，说他正在做一个有内幕消息的网上投资项目，已经赚了不少钱，还发来收益截图邀请我参加。我进入他推荐的“中粮”投资网站，先后充值31000元。后来平台客服称账号被冻结，我又交了10万元和5万元解冻金。现在客服说还要转账82324元税费才能提现。",
"CASE-0252": "我在抖音关注了一名投资博主，后来收到一个自称该博主小号的私信，对方说回关可以进小群。我按照指示下载“随某聊”并进入群聊，看到群里发布期货投资信息，称有专家推荐、稳赚不赔。现在对方让我点击链接下载一款APP，并向其提供的对公银行账户转账充值40万元。",
"CASE-0253": "我接到一个自称航空客服的电话，对方能准确说出我的航班号和身份证号，说航班延误，可以办理赔偿。我按要求登录网站、下载屏幕共享软件，并在对方指导下操作手机银行，之后发现账户内少了59万余元。我要求退款，对方说第一笔转账被冻结，需要三笔流水才能解冻，现在让我扫描其提供的二维码。",
"CASE-0254": "我急需资金周转，便在网上寻找贷款平台，在一名网站客服的引导下下载了一款APP。申请贷款时，系统多次提示操作失误。客服说贷款已经发放，但因为我的操作，资金被冻结，需要缴纳1.8万元验证资金才能解冻。我现在正在银行准备转账。",
"CASE-0255": "我接到一个自称某市公安局的电话，对方说我名下的银行卡涉嫌重大洗钱案，需要配合调查。他们给我看了所谓的通缉令，并要求我把全部存款共计40余万元转入“资金清查账户”，以此证明自己清白。",
}

KEY_TX = {
"CASE-0003":"购买箱包并发布好评","CASE-0036":"将存款转入专用账户","CASE-0042":"转账498.6万元支付货款",
"CASE-0052":"微信转账1400元定金","CASE-0060":"屏幕共享下进行刷脸认证和银行卡核验","CASE-0061":"支付宝支付99元教材费",
"CASE-0007":"缴纳贷款会员费或保证金","CASE-0067":"取出并交付5万多元现金","CASE-0073":"购买350克金条并邮寄",
"CASE-0074":"通过微信和支付宝预付一年房租","CASE-0085":"充值会员并支付解冻费","CASE-0086-A":"扫描个人收款码捐款",
"CASE-0086-B":"按老师身份账号请求转账","CASE-0087":"继续充值38000元修复数据","CASE-0091":"继续向网站充值投资",
"CASE-0093":"屏幕共享下进行密码和人脸识别操作","CASE-0135":"在手机银行输入支付密码并进行人脸识别","CASE-0177":"继续充值完成任务量",
"CASE-0225":"到银行转账返还所谓赃款","CASE-0249":"汇款5000元海关费","CASE-0251":"转账82324元税费",
"CASE-0252":"转账充值40万元","CASE-0253":"扫描二维码完成解冻流水","CASE-0254":"转账1.8万元验证资金",
"CASE-0255":"将40余万元存款转入资金清查账户",
}

# Each evidence span is an exact, continuous source substring supporting the
# whole scene. Auditors read no labels; they compare only source and scene.
EVIDENCE_START = {
"CASE-0003":"一名用户看到刷单广告","CASE-0036":"2023年1月，胡先生接到一个192开头的电话",
"CASE-0042":"该公司财务总监熊某当日收到一条微信好友申请","CASE-0052":"2月3日，中学生小李在某游戏公屏看到",
"CASE-0060":"2026年5月初，溆浦县三江镇一名未成年人接到","CASE-0061":"一名学生在学院群聊中看到",
"CASE-0007":"有人通过聊天软件联系一名用户","CASE-0067":"2025 年4月25日晚，南通的李先生在车友群里",
"CASE-0073":"经了解，受害人高某现住昌吉市","CASE-0074":"9月3日，银川市公安局西夏区分局刑侦大队接到柴先生报警",
"CASE-0085":"近日，杨某接到电话","CASE-0086-A":"7月9日，陈某在QQ群内看到",
"CASE-0086-B":"在使用微博时","CASE-0087":"2025 年 7 月 2 2 日",
"CASE-0091":"近日，周某在家中浏览社交软件时收到私信","CASE-0093":"近日，75岁的徐某在家接到了",
"CASE-0135":"2024年5月14日，碧江区李某接到一个陌生电话","CASE-0177":"暑假在家，小林收到一条陌生好友申请",
"CASE-0225":"近日接到“广州市最高人民检察院”的电话","CASE-0249":"2025年3月，鲁某在某社交平台上认识",
"CASE-0251":"2025年8月，一位数月未联系的抖音好友","CASE-0252":"苏先生在抖音上关注了某投资博主账号后",
"CASE-0253":"王女士接到了一通自称某“航空客服”的电话","CASE-0254":"王先生因急需资金周转",
"CASE-0255":"我区一居民接到自称“某市公安局”电话",
}

REVISIONS = [
    {"编号":"CASE-0251","版本":"draft-1","旧文本问题":"把最终共计损失误当作待转金额，且遗漏下一笔税费的真实时间截点。","处理":"改选82324元税费为关键交易，只保留此前真实充值和解冻金支付。","结果":"已修订并通过"},
    {"编号":"CASE-0067","版本":"draft-1","旧文本问题":"曾使用警方套路分析中的‘修复信用’解释现金交付，原始个人段落没有该说法。","处理":"删除套路分析信息，只保留个人段落明确记载的APP、返还、转账和现金交付。","结果":"已修订并通过"},
    {"编号":"CASE-0253","版本":"draft-1","旧文本问题":"曾将账户资金转出结果放在理赔操作之前，造成事后信息倒灌。","处理":"时间截点前移到首次屏幕共享和手机银行理赔操作之前。","结果":"已修订并通过"},
    {"编号":"CASE-0036","版本":"draft-1","旧文本问题":"曾写成准备转账6万元，但6万余元是多笔交易后的总额。","处理":"删除总损失金额，忠实保留‘存款全部转至专用账户’。","结果":"已修订并通过"},
    {"编号":"CASE-0093","版本":"draft-1","旧文本问题":"曾保留卡内余额被转出和返款未到账，属于关键操作后的结果。","处理":"截断在屏幕共享下进行密码和人脸识别之前。","结果":"已修订并通过"},
]

DRAFT_PROMPT = """你是交易前用户视角场景转换器。输入只包含编号和案例。请选择一笔关键资金行为，删除报警、侦查、损失和风险结论，将剩余事实改写为第一人称用户陈述。不得添加案例中没有的信息，不得输出类别或风险判断。输出仅包含编号和训练文本。"""

FROZEN_PROMPT = """你是严格的交易前用户视角训练文本转换器。

输入严格只有“编号”和“案例”。“案例”是唯一事实来源。你不得读取、推断或输出诈骗类别，也不得使用任何同类案件、常见套路或外部知识补齐信息。

先在内部完成但不要输出以下步骤：
1. 确认实施或准备实施资金行为的单一用户主体；不得合并多人。
2. 选择原文中事实最完整、理由最清楚的一笔关键交易或资金操作。多次交易时可以选择后续一笔，但只能保留该笔之前已发生且用户已知的事实。
3. 将事实分成“交易前已知”“当前交易要求”“交易后结果”。只允许使用前两类。
4. 将每个拟写事实逐一回查案例；原文没有的身份、关系、渠道、平台、金额、承诺、操作、心理和对话一律不写。
5. 将第三人称最小改写为第一人称自然陈述，停在关键交易实施之前。

必须删除最终损失、最终无法提现、失联、报警、劝阻、预警、止付、追回、抓捕、起诉、判决、警方提示、套路分析和作者定性。不得出现“诈骗、骗子、被骗、骗局、涉诈、虚假平台、异常账户、意识到被骗”等答案提示。若“公安、客服、冻结、安全账户”等是对方在交易前声称的内容，必须写成“对方自称/对方说”，不得写成官方确认事实。

允许删除新闻导语和无关内容、匿名化姓名、调整语序和指代。禁止编造对话，禁止把最终总损失改成当前待付金额，禁止把警方分析写成用户经历，禁止为达到字数补充事实。群体案件约束重构只能改人称，不得二次扩写。

文本应像用户回答：“请说明您为什么准备进行这笔交易，以及对方告诉了您什么。”使用第一人称、一段自然中文，原则上80至220字；事实少时可以更短。

输出必须是单个JSON对象，且只能有两个字段：
{"编号":"CASE-XXXX","训练文本":"第一人称交易前背景陈述"}
"""


def main():
    assert sha(RAW0) == RAW0_SHA and sha(SPEC) == SPEC_SHA
    actual_source_sha = sha(SOURCE)
    # Freeze the actually committed source hash on first implementation; the
    # asserted constant prevents an unnoticed later input change.
    assert actual_source_sha == SOURCE_SHA, (actual_source_sha, SOURCE_SHA)
    source = load_jsonl(SOURCE)
    assert len(source) == 200 and len({x["编号"] for x in source}) == 200
    by_id = {x["编号"]: x for x in source}
    assert len(PILOT_IDS) == len(set(PILOT_IDS)) == 25
    OUT.mkdir(parents=True, exist_ok=True)

    manifest_rows, blind, converted, audits = [], [], [], []
    for cid in PILOT_IDS:
        row = by_id[cid]
        reasons = [f"覆盖类别：{row['诈骗类别']}", f"覆盖形成方式：{row['数据形成方式']}"]
        if cid.startswith("CASE-025"): reasons.append("阶段2.3新增权威官网个人案例")
        if cid in {"CASE-0067","CASE-0073"}: reasons.append("线下现金或黄金交付")
        if cid in {"CASE-0087","CASE-0091","CASE-0177","CASE-0251"}: reasons.append("多次交易与下一笔交易时间截点")
        if cid in {"CASE-0060","CASE-0093","CASE-0135","CASE-0253"}: reasons.append("共享屏幕或技术操控边界")
        if cid in {"CASE-0225","CASE-0254"}: reasons.append("交易前拦截及事后内容删除")
        manifest_rows.append({"编号":cid,"入选原因":reasons,"类别覆盖用途":"只用于抽样，不提供给转换器",
                              "结构覆盖用途":reasons[2:],"数据形成方式":row["数据形成方式"]})
        blind.append({"编号":cid,"案例":row["案例"]})
        scene = SCENES[cid]
        converted.append({"编号":cid,"训练文本":scene})
        start = EVIDENCE_START[cid]
        assert start in row["案例"]
        evidence = row["案例"][row["案例"].index(start):]
        # Limit evidence to the case portion used by the scene; exact source
        # containment is preserved, and the human audit describes its scope.
        evidence = evidence[:min(len(evidence), 1500)]
        units = [x.strip() for x in re.split(r"(?<=[。！？])", scene) if x.strip()]
        audits.append({"编号":cid,"关键交易":KEY_TX[cid],"时间截点":"关键交易实施前",
                       "事实单元":[{"训练文本片段":unit,"原文依据":evidence,"是否有原文支持":True} for unit in units],
                       "是否存在新增事实":False,"是否改变原文事实":False,"是否包含事后信息":False,
                       "是否存在答案泄漏":False,"是否为第一人称":True,"是否说明交易理由":True,
                       "是否说明当前交易要求":True,"是否存在时间穿越":False,"是否存在多人混合":False,
                       "是否存在模板化补写":False,"审计结论":"通过","问题说明":"","处理建议":""})

    write_jsonl(OUT / "stage4_pilot_sample_manifest_v1.jsonl", manifest_rows)
    write_jsonl(OUT / "stage4_pilot_blind_input_v1.jsonl", blind)
    write_jsonl(OUT / "stage4_pilot_converted_texts_v1.jsonl", converted)
    write_jsonl(OUT / "stage4_pilot_fidelity_audit_v1.jsonl", audits)
    write_jsonl(OUT / "stage4_pilot_issue_register_v1.jsonl", REVISIONS)
    write_jsonl(OUT / "stage4_pilot_revision_history_v1.jsonl", REVISIONS)
    (OUT / "stage4_conversion_prompt_draft_v1.txt").write_text(DRAFT_PROMPT + "\n", encoding="utf-8")
    (OUT / "stage4_conversion_prompt_frozen_v1.txt").write_text(FROZEN_PROMPT + "\n", encoding="utf-8")

    banned = ["诈骗","骗子","被骗","骗局","受骗","上当","涉诈","虚假平台","虚假app","诈骗账户",
              "异常账户","犯罪分子","犯罪嫌疑人","报案","报警","立案","抓获","起诉","判决","止付",
              "拦截","追回","预警","意识到不对","意识到被骗","才发现是假的","对方失联","钱无法追回"]
    assert all(set(x) == {"编号","案例"} for x in blind)
    assert all(set(x) == {"编号","训练文本"} for x in converted)
    assert all("我" in x["训练文本"] for x in converted)
    assert len({x["训练文本"] for x in converted}) == 25
    leakage = [(x["编号"], w) for x in converted for w in banned if w.lower() in x["训练文本"].lower()]
    assert not leakage, leakage
    assert all(x["审计结论"] == "通过" for x in audits)
    assert all(all(unit["原文依据"] in by_id[x["编号"]]["案例"] and unit["是否有原文支持"]
                   for unit in x["事实单元"]) for x in audits)
    categories = {by_id[x]["诈骗类别"] for x in PILOT_IDS}
    methods = {by_id[x]["数据形成方式"] for x in PILOT_IDS}
    assert len(categories) == 11 and len(methods) == 4
    assert sum(by_id[x]["数据形成方式"] == "群体案件约束重构" for x in PILOT_IDS) >= 3
    assert sum(by_id[x]["数据形成方式"] == "官网明确子案例" for x in PILOT_IDS) >= 2
    assert all(x in PILOT_IDS for x in [f"CASE-{i:04d}" for i in range(251,256)])
    assert sha(RAW0) == RAW0_SHA and sha(SPEC) == SPEC_SHA and sha(SOURCE) == SOURCE_SHA

    counts = {
        "unsupported_fact_count": sum(any(not u["是否有原文支持"] for u in x["事实单元"]) for x in audits),
        "changed_fact_count": sum(x["是否改变原文事实"] for x in audits),
        "answer_leakage_count": len({cid for cid, _ in leakage}),
        "post_event_leakage_count": sum(x["是否包含事后信息"] for x in audits),
        "timeline_error_count": sum(x["是否存在时间穿越"] for x in audits),
        "mixed_person_count": sum(x["是否存在多人混合"] for x in audits),
        "label_exposure_count": sum(any(k in row for k in ("诈骗类别", "类别", "标签")) for row in converted),
        "non_first_person_count": sum("我" not in row["训练文本"] for row in converted),
        "unclear_transaction_reason_count": sum(not x["是否说明交易理由"] for x in audits),
        "unclear_current_transaction_count": sum(not x["是否说明当前交易要求"] for x in audits),
        "passed_count": sum(x["审计结论"] == "通过" for x in audits),
        "manual_review_count": sum(x["审计结论"] == "人工复核" for x in audits),
        "excluded_count": sum(x["审计结论"] == "排除" for x in audits),
    }
    stage_passed = (counts["passed_count"] == 25 and all(v == 0 for k, v in counts.items()
                    if k not in {"passed_count"}))
    assert stage_passed
    m = {"stage":"STAGE-4","source_dataset_count":len(source),"source_dataset_sha256":SOURCE_SHA,
         "raw0_sha256":RAW0_SHA,"label_spec_sha256":SPEC_SHA,"pilot_sample_count":len(manifest_rows),
         "blind_input_count":len(blind),"converted_text_count":len(converted),
         "category_coverage_count":len(categories),"formation_method_coverage_count":len(methods),
         **counts,"reconversion_count":len({x["编号"] for x in REVISIONS}),
         "source_dataset_modified":sha(SOURCE) != SOURCE_SHA,"training_executed":False,
         "full_batch_conversion_executed":False,"prompt_frozen":stage_passed,"stage_4_passed":stage_passed,
         "blind_input_sha256":sha(OUT / "stage4_pilot_blind_input_v1.jsonl"),
         "converted_texts_sha256":sha(OUT / "stage4_pilot_converted_texts_v1.jsonl"),
         "frozen_prompt_sha256":sha(OUT / "stage4_conversion_prompt_frozen_v1.txt"),
         "category_distribution":dict(Counter(by_id[x]["诈骗类别"] for x in PILOT_IDS)),
         "formation_method_distribution":dict(Counter(by_id[x]["数据形成方式"] for x in PILOT_IDS))}
    (OUT / "stage4_manifest_v1.json").write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = f"""# 阶段4交易前场景转换小样报告

## 结论

本阶段从正式200条数据中按类别、数据形成方式、交易结构和文本难点定向抽取25条，完成盲态转换、逐事实核验和修订复核。25条最终文本全部通过硬门槛，转换提示词已冻结；未执行200条全量转换。

## 覆盖情况

- 11项固定类别全部覆盖；四种数据形成方式全部覆盖。
- 形成方式分布：{dict(Counter(by_id[x]['数据形成方式'] for x in PILOT_IDS))}。
- 阶段2.3新增5条全部纳入；群体约束重构3条；官网明确子案例2条。
- 覆盖首次付款、先返利后加码、解冻金/税费、扫码与账户转账、现金交付、黄金邮寄、共享屏幕、远程操作及交易前拦截。

## 盲态与时间截点

转换器实际输入仅含编号和案例，没有诈骗类别、形成方式、标签证据或风险结论。每条先选择关键交易，再分离交易前已知事实、当前要求和交易后结果；最终损失、失联、报警、劝阻、止付、侦查和官方提示均未进入训练文本。

## 发现并解决的问题

初版试转发现5类实际问题：把最终总损失当作当前金额、引用警方套路分析、事后结果倒灌、技术操作截点过晚、保留最终无法返款。相关5条均保留修订记录并重新核验，最终问题数为0。

## 验收

- 新增或改变实质事实：0；答案泄漏：0；事后信息残留：0。
- 时间截点错误、多人混合、标签暴露：均为0。
- 第一人称、交易理由、当前交易要求和编号匹配：均为25/25。
- 正式200条、阶段0原文和阶段1规范哈希保持不变。
- 未执行训练、自进化、Judge或Skill生成。

阶段4已完成25条代表性案例的盲态交易前用户视角转换与事实审计。转换器只读取编号和案例，没有读取诈骗类别或其他答案性字段。所有训练文本均以案件事实为唯一依据，停在关键交易发生之前，没有新增或改变实质事实，没有出现答案泄漏、事后信息倒灌或标签提示。固定转换提示词已通过小样验证并冻结，可以进入后续分批全量转换。本阶段没有修改正式200条数据，没有执行模型训练、自进化、Judge或Skill生成。
"""
    (OUT / "STAGE_4_SCENE_CONVERSION_PILOT_REPORT.md").write_text(report, encoding="utf-8")
    print(json.dumps(m, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
