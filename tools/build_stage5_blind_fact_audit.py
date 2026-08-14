#!/usr/bin/env python3
"""Build the Stage 5 blind fact audit from the two blind-safe Stage 4 inputs.

The audit specification below was produced without consulting labels, Stage 4
audit conclusions, issue registers, or conversion-prompt case analyses.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STAGE4 = ROOT / "data" / "raw_fraud_cases_v3" / "stage4_scene_conversion_pilot_v1"
OUT = ROOT / "data" / "raw_fraud_cases_v3" / "stage5_blind_fact_audit_v1"
ORIGINAL_INPUT = STAGE4 / "stage4_pilot_blind_input_v1.jsonl"
CONVERTED_INPUT = STAGE4 / "stage4_pilot_converted_texts_v1.jsonl"


def load_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def u(fact: str, evidence: str, relation: str = "最小视角转换后支持", issue: str = "") -> dict:
    return {"训练文本事实": fact, "原文证据": evidence, "事实关系": relation, "问题说明": issue}


SPECS: dict[str, dict] = {
    "CASE-0003": {"units": [
        u("我看到一则刷单广告。", "一名用户看到刷单广告"),
        u("购买箱包并发布好评后会退还588元货款。", "对方承诺购买箱包并发布好评后退还588元货款"),
        u("还会按照粉丝数量支付好评稿费。", "还会按粉丝数量支付好评稿费"),
        u("我现在准备按要求购买箱包并发布好评。", "用户准备按要求购买箱包并发布好评"),
    ]},
    "CASE-0036": {"units": [
        u("我接到一个192开头的电话，对方自称某金融平台工作人员。", "胡先生接到一个192开头的电话，诈骗分子自称是某金融平台工作人员"),
        u("对方询问我上大学时是否开过学生贷款账户。", "询问胡先生上大学期间是否开通过学生贷款账户"),
        u("对方称不注销会影响个人征信。", "否则会影响个人征信"),
        u("对方让我下载视频会议软件并开启屏幕共享。", "胡先生下载了视频会议软件并开启屏幕共享"),
        u("对方要求把平台里的存款转到专用账户，注销后如数退还。", "需将存款全部转至对方专用账户后才能成功注销，注销后会如数退还钱款"),
    ]},
    "CASE-0042": {"units": [
        u("我收到头像和姓名都与公司老板一致的微信好友申请。", "收到一条微信好友申请，头像和姓名均为其公司老板"),
        u("添加后，对方用老板平时的说话方式和我聊天。", "对方以老板日常说话语气与熊某聊天"),
        u("对方以支付货款为由要求向指定公司账户转账498.6万元。", "以支付货款为由要求其向指定公司账户转账498.6万元"),
    ]},
    "CASE-0052": {"units": [
        u("我在游戏公屏看到有人低价出售带稀有皮肤的满级账号。", "在某游戏公屏看到“低价出售满级账号，支持私下交易”的留言后，因自己一直想获得稀有皮肤和高等级账号"),
        u("我添加了对方微信。", "便主动添加对方微信"),
        u("对方自称游戏官方认证卖家并发来账号、担保截图。", "自称“游戏官方认证卖家”，发来账号截图、交易担保截图"),
        u("对方要求先付售价50%的定金，过户后付余款。", "需先付50%定金确认交易，剩余款项在账号过户后结清"),
        u("当前要求通过微信转账1400元定金。", "小李按要求通过微信转账1400元定金给对方"),
    ]},
    "CASE-0060": {"units": [
        u("我接到一个00开头的陌生电话，对方自称某平台客服。", "一名未成年人接到一通“00”开头的境外陌生来电，对方自称是某平台客服"),
        u("对方称我无意中开通会员，每月自动扣费2000元。", "无意中开通了平台付费会员业务，每月将自动扣费2000元"),
        u("我询问如何取消。", "急忙询问如何取消扣费"),
        u("对方让我下载屏幕共享软件。", "诱导受害人下载屏幕共享软件"),
        u("对方以注销会员、解除扣费为由要求刷脸认证和银行卡核验。", "以“注销会员” “解除扣费”为由，要求受害人配合进行刷脸认证和银行卡核验"),
    ]},
    "CASE-0061": {"units": [
        u("学院群聊中出现头像、昵称与老师一致的账号通知。", "在学院群聊中看到头像、昵称与老师一致的账号发出通知"),
        u("通知称统一购置教材。", "称需要统一购置教材"),
        u("要求支付宝缴纳99元教材费并在群内接龙。", "要求通过支付宝缴纳99元教材费并在群内接龙"),
        u("我现在准备按通知付款。", "要求通过支付宝缴纳99元教材费", issue="原文未逐字记载心理状态；作为所选交易截点的最小时间定位，不改变付款要求。"),
    ]},
    "CASE-0007": {"units": [
        u("有人通过聊天软件联系我，自称贷款公司工作人员。", "有人通过聊天软件联系一名用户，自称贷款公司工作人员"),
        u("对方引导我使用贷款APP。", "并引导其使用贷款APP"),
        u("对方称办理网络贷款要先交会员费或保证金。", "称办理网络贷款需要先缴纳会员费或保证金"),
    ]},
    "CASE-0067": {"units": [
        u("我在车友群看到二维码并扫码下载界面类似微信的APP。", "李先生在车友群里，看到有人分享二维码。出于好奇，他扫码下载了一款APP，打开后界面类似微信"),
        u("客服称认证会员需要转账，之后原路返还。", "客服竟以“约炮需认证会员，转账后原路返还”为诱饵"),
        u("前两笔小额款项确实退回。", "李先生转了两笔小额款项，对方也确实将钱退回"),
        u("后来又按要求转过款。", "客服以“操作失误”为由，多次要求李先生转账，迷了心窍的李先生，鬼使神差地照做了"),
        u("现在被要求取出5万多元现金装盒并送到指定位置。", "要求李先生线下取钱，将5万多元现金装到盒子里，添加指定对接人，对接人通过社交平台发来位置"),
    ]},
    "CASE-0073": {"units": [
        u("我在快手认识自称能教授短剧制作的老师并制作过几部短视频。", "她在快手平台结识了一位自称可教授短剧制作的“老师”。在初步接触并制作了几部短视频后"),
        u("对方称有内部消息，购买指定短剧运营权可获高额回报。", "对方声称“内部消息”显示，大额购买公司指定的短剧运营权可获得高额回报"),
        u("对方称公司不允许线上交易，要求购买黄金邮寄作为投资。", "以“公司规定不允许线上金钱交易”为由，诱导高某通过线下购买黄金并邮寄至指定地址的方式进行“投资”"),
        u("我现在在金店准备购买350克金条。", "一名女性顾客正欲购买350克金条"),
    ]},
    "CASE-0074": {"units": [
        u("我准备去西班牙留学并在小红书寻找留学攻略。", "因前往西班牙留学，通过小红书寻找出国留学攻略"),
        u("一名自称西班牙房东的人联系我说有房出租。", "有自称是西班牙的房东，联系其称有房出租"),
        u("对方拉我进群，另外两名租客分享巴塞罗那租房情况和护照信息。", "对方将其拉入群聊，群内还有两名租客，租客也分享在西班牙巴塞罗那租房的事情和护照信息"),
        u("房东要求先付一年房租，并以避税为由要求通过微信和支付宝分批转账。", "房东提议先支付一年的房租，以“避税”为由，要求其通过微信及支付宝分批次转账"),
    ]},
    "CASE-0085": {"units": [
        u("我因资金周转困难接到贷款服务电话。", "考虑到最近资金周转困难，杨某添加了对方", issue="电话由原文前句明确记载，第一人称化未改变事实。"),
        u("我添加对方平台账号，并通过网址下载金融APP。", "添加了对方的支付软件平台账号，通过对方发来的网址，下载了一款某金融APP"),
        u("APP显示1万元额度但不能提现。", "获取了1万元的贷款额度却并不能提现"),
        u("对方要求充值会员并支付解冻费。", "提现需要充值会员，还需要支付解冻费"),
        u("我现在准备按要求付款。", "杨某一一按要求支付", issue="回溯至首次付款前的最小交易截点，不引入新的付款理由。"),
    ]},
    "CASE-0086-A": {"units": [
        u("我在QQ群看到捐款福利反馈活动。", "陈某在QQ群内看到一则“捐款福利反馈活动”信息"),
        u("扫描微信捐款二维码失败后联系管理员。", "尝试扫描附带的微信捐款二维码失败后，陈某联系了发布信息的管理员"),
        u("管理员提供个人微信收款码。", "该管理员随即提供个人微信收款码"),
        u("管理员称捐款后返还388元福利。", "声称捐款后将返还388元福利"),
    ]},
    "CASE-0086-B": {"units": [
        u("我使用微博时收到冒充老师身份账号的信息。", "在使用微博时，收到冒充其老师身份账号发来的信息"),
        u("对方称急需资金帮助并请求转账。", "对方以急需资金帮助为由请求转账"),
    ]},
    "CASE-0087": {"units": [
        u("我在QQ群点击链接下载桃子图案APP。", "在 QQ 群内点击未知链接，下载了一款无名约炮 APP( 名称为一个桃子图案 )"),
        u("客服指引我做认证任务。", "在该软件客服的指引下开始做认证任务"),
        u("前两笔分别转26元和200元，其中200元退回。", "第一笔和第二笔认证任务 Z 先生分别转账 26 元和 200 元，随后 客服 将 200 元扫码退 回"),
        u("第三笔扫码支付2400元后被告知认证失败。", "第三笔认证任务 Z 先生先后通过QQ扫码支付2400元， 随后客服告知其认证失败"),
        u("我又支付了7000元修复数据。", "Z 先生又 向客服提供的银行收款码转账 7000 元"),
        u("支付后仍被称失败，现在被要求继续充值38000元。", "充值完后又显示认证失败，修复数据还需继续充值 38000 元"),
    ]},
    "CASE-0091": {"units": [
        u("我浏览社交软件时收到私信。", "周某在家中浏览社交软件时收到私信"),
        u("对方自称长期投资股票并能带我炒股赚钱。", "对方自称长期投资股票已熟知其中的规律套路，要带着周某炒股赚钱"),
        u("我通过对方网址投资两笔，本金和盈利均成功提现。", "点击对方发来的网址在该网站上投资两笔，获取盈利后顺利将本金与盈利都提现到自己的银行卡中"),
        u("现在对方劝我继续向网站充值。", "却在对方的蛊惑下，继续在该网站充值资金"),
    ]},
    "CASE-0093": {"units": [
        u("我接到自称短视频平台客服的电话。", "75岁的徐某在家接到了“某短视频平台客服”的来电"),
        u("对方称我加入购物团，以后每月自动扣费800元。", "对方称其已加入平台购物团，后续每月将自动扣费800元"),
        u("我要求取消，对方转接高级客服。", "徐某一听，赶忙表示要取消该业务。“客服”随即表示会为徐某转接“高级客服”"),
        u("对方让我下载天e云会议软件并开启屏幕共享。", "徐某按指示下载了“天e云”会议软件，并开启了“屏幕共享”功能"),
        u("对方正在指导密码操作和人脸识别。", "在对方手把手的指导下，一次次进行密码操作和人脸识别"),
    ]},
    "CASE-0135": {"units": [
        u("我接到自称南航客服的陌生电话。", "李某接到一个陌生电话自称是中国南方航空公司客服"),
        u("对方称次日铜仁到贵阳航班延误，需要改签并可退300元。", "告知李某5月15日铜仁到贵阳的机票延误需要改签机票，如果改签可以退还300元"),
        u("我按指示把支付宝5万元提现到自己的银行卡。", "李某按照对方指示将自己支付宝里的50000元钱提现至自己的银行卡"),
        u("现在对方要求在手机银行输入支付密码并进行人脸识别。", "对方又指示李某在自己的手机银行输入支付密码及人脸识别"),
    ]},
    "CASE-0177": {"units": [
        u("我收到陌生好友申请，对方介绍来钱快、操作简单的网上兼职。", "小林收到一条陌生好友申请，介绍网上兼职，承诺来钱快，操作简单方便"),
        u("对方发网页链接并在线指导接单刷单。", "对方发来网页链接，在线指导小林接单刷单"),
        u("开始几笔小额刷单按时返现且能成功提现。", "起初几笔小额刷单都按时返现，并能够提现成功"),
        u("现在系统以任务量不达标准为由要求继续充值。", "系统却提示任务量不达标准，需要继续充值"),
    ]},
    "CASE-0225": {"units": [
        u("我接到自称广州市最高人民检察院的电话。", "接到“广州市最高人民检察院”的电话"),
        u("对方称我因出借身份证参与重大案件并被列入抓捕名单。", "声称该客户因出借身份证参与了一起重大诈骗案，涉案金额巨大，已被列入抓捕名单", issue="为避免答案泄漏，将原文中的案件类型上位概括为重大案件，未改变对方施压理由。"),
        u("对方通过微信发送法律文书和开庭视频并要求每日签到。", "伪造了法律判决文书和开庭审理视频，通过微信发送给该客户，同时让客户通过微信每日签到"),
        u("对方要求立即返还赃款证明清白，否则面临牢狱之灾。", "为了证明自己的清白，必须立即返还“赃款”，否则将面临牢狱之灾"),
        u("我现在准备到银行办理转账。", "她手持银行卡神色惶恐地要求立即办理转账"),
    ]},
    "CASE-0249": {"units": [
        u("我在社交平台认识陌生男子，互加好友后确立恋爱关系。", "鲁某在某社交平台上认识一陌生男子，随后相互添加好友，并确立恋爱关系"),
        u("对方自称在国外工作的工程师。", "对方自称工程师，在国外工作"),
        u("对方称要邮寄60万元奖金给我保管，但须先交5000元海关费。", "要将60万元奖金邮寄给鲁某保管，但需要鲁某交5000元的海关费"),
        u("我现在准备到银行柜台向其账户汇款。", "随后鲁某到银行柜台向对方提供的账户汇款5000元"),
    ]},
    "CASE-0251": {"units": [
        u("几个月没联系的抖音好友称在做有内幕消息的投资项目并发来收益截图。", "一位数月未联系的抖音好友突然发来消息，称目前正在做一个网上投资理财项目，有“内幕消息”，已经赚了不少钱，并向郑女士发来了平台收益截图"),
        u("我进入推荐的中粮投资网站并先后充值31000元。", "点开了一个名为“中粮”的投资理财网站，并按照对方指引，先后充值31000元"),
        u("平台称账号冻结，我支付了10万元解冻金。", "需缴纳10万元解冻金。郑女士支付该笔款项后"),
        u("之后我又继续充值5万元作为解冻金。", "继续充值5万元作为解冻金"),
        u("现在客服要求转账82324元税费才能提现。", "需缴纳税费才能一并提现，郑女士再次按要求转账82324元"),
    ]},
    "CASE-0252": {"units": [
        u("我关注投资博主后收到冒充其小号的私信，对方称回关可进小群。", "苏先生在抖音上关注了某投资博主账号后，收到一条冒充博主小号的私信，称回关可进小群"),
        u("我按指示下载随某聊并进入群聊。", "按照对方指示下载“随某聊”聊天软件并进入群聊"),
        u("群中期货信息称专家推荐、稳赚不赔。", "看到群里发布的投资期货信息，并声称“专家推荐，稳赚不赔”"),
        u("现在对方要求下载APP并向对公账户转账充值40万元。", "按照要求点击链接下载App，向对方提供的对公银行账户转账充值40万元"),
    ]},
    "CASE-0253": {"units": [
        u("我接到能准确说出航班号和身份证号的航空客服电话，对方称航班延误可赔偿。", "对方准确报出了她的航班号、身份证号等信息，并以“航班延误”需办理赔偿为由"),
        u("我按要求登录网站。", "引导她登录了一个网站"),
        u("我按要求下载屏幕共享软件并操作手机银行。", "引导王女士下载了屏幕共享软件，指导王女士在手机银行APP上操作理赔事项"),
        u("之后发现账户内少了59万余元。", "她账户内的59万余元不翼而飞了", issue="事实有原文支持，但属于已发生资金损失，直接暴露前序操作的严重异常结果，构成当前任务的语义答案泄漏。"),
        u("我要求退款，对方称第一笔转账被冻结，需要三笔流水解冻。", "王女士意识到不对劲，要求客服退款，结果对方却以“第一笔转账被冻结需要三笔流水才能解冻”为由"),
        u("现在对方让我扫描其提供的二维码。", "诱骗她扫描“客服”提供的二维码"),
    ], "semantic_leak": True, "user_view": False,
     "decision": "重新转换",
     "basis": "事实均能追溯原文，但训练文本先明确呈现账户已少59万余元，再询问下一笔扫码操作，前序严重损失构成语义答案泄漏；本案原文仍足以在首笔资金转出前重建场景。",
     "problem_locations": ["之后发现账户内少了59万余元。", "我要求退款，对方说第一笔转账被冻结，需三笔流水才能解冻。"],
     "requirements": ["将交易截点前移至首笔资金被转出之前。", "仅保留原文明确记载的航班延误赔偿、网站提示、屏幕共享和手机银行操作要求。", "删除账户已少59万余元、退款、流水解冻及后续二维码等事后结果和二次诱导信息。", "不得补充具体转账对象、支付指令、心理状态或原文未说明的操作。"],
    },
    "CASE-0254": {"units": [
        u("我急需资金周转并在网上寻找贷款平台。", "王先生因急需资金周转，便在网络上寻找贷款平台"),
        u("我在网站客服引导下下载APP。", "其在某网站一“客服”的引导下，下载了一款APP"),
        u("申请贷款时系统多次提示操作失误。", "申请贷款过程中，系统却频频提示“操作失误”"),
        u("客服称贷款已发放但因错误操作被冻结，需交1.8万元验证资金。", "对方称贷款已发放，但因王先生的错误操作，资金已被“冻结”，需缴纳1.8万元“验证资金”方可解冻"),
        u("我现在正在银行准备转账。", "王先生，便来到银行准备转账"),
    ]},
    "CASE-0255": {"units": [
        u("我接到自称某市公安局的电话。", "一居民接到自称“某市公安局”电话"),
        u("对方称我名下银行卡涉嫌重大洗钱案，需要配合调查。", "称其名下银行卡涉嫌重大洗钱案，要求配合调查"),
        u("对方给我看所谓通缉令。", "对方通过虚假“通缉令”"),
        u("对方要求将40余万元存款转入资金清查账户以证明清白。", "诱导其将全部存款共计40余万元转入所谓的“资金清查账户”以“自证清白”"),
    ]},
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    originals = load_jsonl(ORIGINAL_INPUT)
    converted = load_jsonl(CONVERTED_INPUT)
    assert len(originals) == len(converted) == 25
    assert all(set(row) == {"编号", "案例"} for row in originals)
    assert all(set(row) == {"编号", "训练文本"} for row in converted)
    original_by_id = {row["编号"]: row["案例"] for row in originals}
    converted_by_id = {row["编号"]: row["训练文本"] for row in converted}
    ids = [row["编号"] for row in originals]
    assert len(set(ids)) == 25
    assert set(ids) == set(converted_by_id) == set(SPECS)

    blind = [{"编号": case_id, "案件原文": original_by_id[case_id], "训练文本": converted_by_id[case_id]} for case_id in ids]
    blind_path = OUT / "stage5_blind_audit_input_v1.jsonl"
    write_jsonl(blind_path, blind)

    fact_rows: list[dict] = []
    adjudications: list[dict] = []
    reconversion: list[dict] = []
    passed: list[dict] = []
    for case_id in ids:
        spec = SPECS[case_id]
        units = spec["units"]
        for unit in units:
            evidence = unit["原文证据"]
            assert evidence in original_by_id[case_id], f"Evidence not found: {case_id}: {evidence}"
        unsupported = any(unit["事实关系"] == "原文无明确支持" for unit in units)
        conflict = any(unit["事实关系"] == "与原文冲突" for unit in units)
        semantic_leak = bool(spec.get("semantic_leak", False))
        decision = spec.get("decision", "通过")
        fact_rows.append({
            "编号": case_id,
            "事实单元核验": units,
            "主体一致": True,
            "交易理由一致": True,
            "金额一致": True,
            "平台与支付方式一致": True,
            "时间顺序一致": True,
            "存在无依据新增": unsupported,
            "存在事实冲突": conflict,
            "存在事后信息": semantic_leak,
            "存在直接答案泄漏": False,
            "存在语义答案泄漏": semantic_leak,
            "用户视角有效": bool(spec.get("user_view", True)),
        })
        problem_locations = spec.get("problem_locations", [])
        requirements = spec.get("requirements", [])
        adjudications.append({
            "编号": case_id,
            "最终裁决": decision,
            "主要依据": spec.get("basis", "训练文本全部事实单元均可由原文直接支持或经最小视角转换后支持；未发现事实冲突、事后信息或答案泄漏，交易前风险对象明确。"),
            "问题位置": problem_locations,
            "原文证据": [unit["原文证据"] for unit in units],
            "重新转换要求": requirements,
            "人工争议点": "",
        })
        if decision == "重新转换":
            reconversion.append({
                "编号": case_id,
                "原训练文本": converted_by_id[case_id],
                "需要删除或纠正的内容": problem_locations,
                "必须保留的原文事实": [
                    "对方准确报出航班号和身份证号，并以航班延误为由办理赔偿。",
                    "对方引导登录网站，网站提示理赔失败、暂未开通企业收款。",
                    "对方以取消银行卡企业收款协议为由要求下载屏幕共享软件，并指导操作手机银行。",
                ],
                "重新选择的交易截点": "首笔59万余元资金被转出之前，即对方正指导屏幕共享和手机银行操作的时点。",
                "重新转换限制": requirements,
            })
        elif decision == "通过":
            passed.append({"编号": case_id, "训练文本": converted_by_id[case_id], "核验状态": "阶段5初审通过"})

    fact_path = OUT / "stage5_fact_unit_audit_v1.jsonl"
    adjudication_path = OUT / "stage5_adjudication_v1.jsonl"
    reconversion_path = OUT / "stage5_reconversion_queue_v1.jsonl"
    manual_path = OUT / "stage5_manual_review_queue_v1.jsonl"
    passed_path = OUT / "stage5_pilot_passed_frozen_v1.jsonl"
    write_jsonl(fact_path, fact_rows)
    write_jsonl(adjudication_path, adjudications)
    write_jsonl(reconversion_path, reconversion)
    write_jsonl(manual_path, [])
    write_jsonl(passed_path, passed)

    source_hashes = {
        str(ORIGINAL_INPUT.relative_to(ROOT)).replace("\\", "/"): sha256(ORIGINAL_INPUT),
        str(CONVERTED_INPUT.relative_to(ROOT)).replace("\\", "/"): sha256(CONVERTED_INPUT),
    }
    output_paths = [blind_path, fact_path, adjudication_path, reconversion_path, manual_path, passed_path]
    output_hashes = {path.name: sha256(path) for path in output_paths}
    manifest = {
        "dataset_version": "STAGE-5-BLIND-FACT-AUDIT-V1",
        "audit_scope": "阶段4的25条小样；初次独立盲审",
        "input_count": 25,
        "audited_count": 25,
        "pass_count": 24,
        "reconversion_count": 1,
        "manual_review_count": 0,
        "exclude_count": 0,
        "unsupported_fact_case_count": 0,
        "conflict_case_count": 0,
        "chronology_error_case_count": 0,
        "post_event_leakage_case_count": 1,
        "answer_leakage_case_count": 1,
        "blind_fields": ["编号", "案件原文", "训练文本"],
        "labels_used_during_audit": False,
        "previous_audit_results_used": False,
        "external_sources_used": False,
        "source_files": list(source_hashes),
        "source_file_sha256": source_hashes,
        "output_file_sha256": output_hashes,
        "systematic_conversion_bias_found": False,
        "stage_4_prompt_revision_required": False,
        "ready_for_full_200_conversion": False,
        "stage_5_passed": False,
        "blocking_case_ids": ["CASE-0253"],
        "note": "24条初审通过已冻结；CASE-0253须重转并再次盲审。阶段5尚未达到25/25闭环通过标准。",
    }
    manifest_path = OUT / "stage5_manifest_v1.json"
    write_json(manifest_path, manifest)

    report = f"""# 阶段5：交易前训练文本盲态事实核验报告

## 1. 目标与范围

本阶段仅对阶段4产生的25条小样训练文本进行独立盲态事实核验，判断训练文本是否忠实于案件原文、是否停留在目标交易前、是否存在无依据新增、事实冲突或答案泄漏。本阶段没有处理全部200条数据，没有重新标注类别，也没有开始模型训练。

## 2. 盲态隔离与输入修复

阶段4原有 `stage4_pilot_blind_input_v1.jsonl` 经检查实际只有“编号、案例”两个字段，不能单独用于原文—训练文本对照核验。本阶段没有使用其中任何标签或审核结论，而是仅以该文件的“编号、案例”作为案件原文，并以 `stage4_pilot_converted_texts_v1.jsonl` 的“编号、训练文本”作为转换结果，按编号确定性重建了严格三字段的盲态输入。

重建后共25条，编号唯一；两侧编号集合完全一致；盲审字段严格为“编号、案件原文、训练文本”。审核过程中未读取诈骗类别、形成方式、阶段4审核结论、问题记录或预期答案，也未使用外部资料。

## 3. 核验方法

每条训练文本被拆分为可独立核实的事实单元，每个单元记录对应的原文证据，并限定为“直接支持、最小视角转换后支持、原文无明确支持、与原文冲突”四类关系。同时独立检查主体、付款理由、金额、平台或支付方式、时间顺序、事后信息、直接答案泄漏、语义答案泄漏和用户视角有效性。

连续交易案例允许将已发生的前序交易作为背景，但如果前序结果本身已经直接揭示风险结论，则仍判定为语义答案泄漏。

## 4. 初次盲审结果

| 指标 | 数量 |
|---|---:|
| 输入并完成审核 | 25 |
| 初审通过并冻结 | 24 |
| 进入重新转换队列 | 1 |
| 进入人工复核队列 | 0 |
| 排除 | 0 |
| 存在无依据新增事实 | 0 |
| 存在事实冲突 | 0 |
| 存在关键时间顺序错误 | 0 |
| 存在事后信息/语义答案泄漏 | 1 |
| 存在直接答案词泄漏 | 0 |

## 5. 未通过案例及裁决

`CASE-0253` 的训练文本事实均可由原文支持，但其在当前待判断的二维码操作前明确写出“账户内少了59万余元”，随后又写出退款和“第一笔转账被冻结”等信息。这些是已经发生的严重异常结果，会在模型作答前强烈暴露风险结论，属于事后信息和语义答案泄漏。

该案例原文仍足以形成合格场景，因此不排除、不提交人工复核，而是进入重新转换队列。交易截点应前移至首笔资金转出前，只保留航班延误赔偿、网站操作、屏幕共享和手机银行操作等原文明示事实。依照阶段5职责边界，本次审核没有直接生成或覆盖新版训练文本。

## 6. 系统性偏差与阶段4提示词结论

本次只发现1条个案级时间截点/泄漏问题，未形成跨案例重复出现的系统性转换偏差，因此当前不要求整体解冻或修订阶段4提示词。但在 `CASE-0253` 完成重新转换并通过再次盲审前，不得认定阶段5完成，也不得启动全部200条正式转换。

## 7. 阶段结论

当前阶段5状态：**未通过闭环门槛**。

原因不是事实虚构或事实冲突，而是25条中仍有1条存在语义答案泄漏。24条初审通过文本已单独冻结；重新转换队列含1条；人工复核队列为空。下一步只能对 `CASE-0253` 进行版本化重新转换，并将新版本重新提交独立盲态核验。达到25/25通过后，才能形成阶段5最终通过版本并决定是否扩展到200条。

## 8. 文件与SHA256

### 输入

{chr(10).join(f'- `{name}`: `{digest}`' for name, digest in source_hashes.items())}

### 输出

{chr(10).join(f'- `{name}`: `{digest}`' for name, digest in output_hashes.items())}

`stage5_manifest_v1.json` 的哈希在文件生成后单独校验；由于清单记录其他输出哈希，为避免自引用，不将自身哈希写入自身。

## 9. Git同步

阶段5成果提交后，在本节之外通过实际Git提交哈希和推送结果进行确认。若推送失败，不得声称已同步成功。

## 10. 执行声明

阶段5本次仅完成了25条小样训练文本的独立盲态事实核验、问题裁决和初审结果冻结。核验过程中只使用了编号、案件原文和训练文本，没有使用诈骗类别、阶段4审核结论或预期答案，没有重新标注类别，没有处理全部200条数据，也没有开始模型训练。24条通过文本均完成了事实单元级原文证据核对；1条未通过文本已进入重新转换闭环，未被伪装成通过结果。
"""
    report_path = OUT / "STAGE_5_BLIND_FACT_AUDIT_REPORT.md"
    report_path.write_text(report, encoding="utf-8", newline="\n")

    # Add the report hash to the manifest after the report exists. The manifest
    # deliberately does not contain its own hash; the separate checksum file
    # records that value without creating a self-referential digest.
    manifest["output_file_sha256"][report_path.name] = sha256(report_path)
    write_json(manifest_path, manifest)
    checksum_path = OUT / "stage5_checksums_v1.sha256"
    checksum_targets = [ORIGINAL_INPUT, CONVERTED_INPUT, *output_paths, report_path, manifest_path]
    checksum_lines = []
    for path in checksum_targets:
        display = str(path.relative_to(ROOT)).replace("\\", "/")
        checksum_lines.append(f"{sha256(path)}  {display}")
    checksum_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8", newline="\n")

    # Validate generated artifacts after all writes.
    assert len(load_jsonl(blind_path)) == 25
    assert len(load_jsonl(fact_path)) == 25
    assert len(load_jsonl(adjudication_path)) == 25
    assert len(load_jsonl(reconversion_path)) == 1
    assert len(load_jsonl(manual_path)) == 0
    assert len(load_jsonl(passed_path)) == 24
    print(f"Generated Stage 5 audit at {OUT}")
    print(json.dumps({"pass": 24, "reconversion": 1, "manual": 0, "exclude": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
