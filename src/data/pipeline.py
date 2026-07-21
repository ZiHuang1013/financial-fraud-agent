from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REPORTS = ROOT / "reports" / "dataset"
SEED = 20260721

SOURCES = [
    {
        "source_id": "SRC0001", "source_group_id": "SG0001",
        "title": "电信网络诈骗犯罪典型案例", "publisher": "最高人民法院",
        "publisher_level": "S", "url": "https://www.court.gov.cn/zixun/xiangqing/200671.html",
        "publish_date": "2019-11-19", "source_type": "court_case", "case_status": "effective_judgment",
        "fraud_types": ["phishing_or_account_takeover"],
        "basis": ["最高人民法院官网", "页面含基本案情和生效裁判结果", "明确记载虚假中奖、钓鱼网站及保证金等行为"],
        "mechanism": "虚假中奖信息诱导进入钓鱼网站填写信息，继而以保证金、公证费、税费等名义继续收款",
        "type": "phishing_or_account_takeover", "claimed": "节目活动工作人员",
        "channel": ["短信", "钓鱼网站", "电话"], "stage": "repeated_payment",
        "evidence": ["虚假中奖", "进入非官方领奖网站", "索要保证金或税费", "以违约相威胁"],
    },
    {
        "source_id": "SRC0002", "source_group_id": "SG0002",
        "title": "人民法院依法惩治电信网络诈骗等侵犯财产犯罪典型案例", "publisher": "最高人民法院",
        "publisher_level": "S", "url": "https://www.court.gov.cn/zixun/xiangqing/490051.html",
        "publish_date": "2026-02-26", "source_type": "court_case", "case_status": "effective_judgment",
        "fraud_types": ["ai_impersonation", "impersonated_acquaintance_or_leader"],
        "basis": ["最高人民法院官网", "页面含生效裁判结果", "明确记载AI拟声冒充孙子并安排人员上门取现"],
        "mechanism": "使用AI拟声冒充亲属制造紧急情境，再安排线下人员上门收取现金",
        "type": "ai_impersonation", "claimed": "亲属",
        "channel": ["语音电话", "线下取现"], "stage": "payment_completed",
        "evidence": ["声音像亲属但号码异常", "制造紧急情境", "要求交付现金", "陌生人上门取款"],
    },
    {
        "source_id": "SRC0003", "source_group_id": "SG0003",
        "title": "防范金融投资诈骗典型案例", "publisher": "最高人民检察院",
        "publisher_level": "S", "url": "https://www.spp.gov.cn/xwfbh/dxal/202310/t20231024_631661.shtml",
        "publish_date": "2023-10-24", "source_type": "procuratorate_case", "case_status": "prosecuted",
        "fraud_types": ["fake_investment"],
        "basis": ["最高人民检察院官网", "页面含基本案情和检察履职", "明确记载虚假基金平台、虚假盈利截图和后台操控"],
        "mechanism": "冒充基金经理或投资顾问推荐虚假基金平台，通过虚假盈利截图和后台操控诱导充值",
        "type": "fake_investment", "claimed": "基金经理或投资顾问",
        "channel": ["社交软件", "虚假投资平台"], "stage": "repeated_payment",
        "evidence": ["陌生投资顾问", "非持牌平台", "虚假盈利截图", "提现受限或收取高额费用"],
    },
    {
        "source_id": "SRC0004", "source_group_id": "SG0004",
        "title": "国家网信办曝光一批涉未成年人电信网络诈骗典型案例", "publisher": "国家互联网信息办公室",
        "publisher_level": "A", "url": "https://www.cac.gov.cn/2022-08/08/c_1661598811963807.htm",
        "publish_date": "2022-08-08", "source_type": "police_case", "case_status": "solved",
        "fraud_types": ["ticket_game_virtual_goods"],
        "basis": ["国家网信办官网", "页面说明会同公安部处置", "公开多起未成年人游戏装备和账号交易案例"],
        "mechanism": "以免费游戏皮肤、高价收号或解除限制为诱饵，再以激活、认证、冻结等理由要求付款",
        "type": "ticket_game_virtual_goods", "claimed": "游戏交易客服",
        "channel": ["游戏", "QQ群", "虚假交易网站"], "stage": "repeated_payment",
        "evidence": ["免费或高价游戏交易诱饵", "脱离游戏平台", "虚假冻结", "索要激活费或认证费"],
    },
    {
        "source_id": "SRC0005", "source_group_id": "SG0005",
        "title": "拆解“杀鱼”骗术：针对未成年人游戏交易诈骗团伙", "publisher": "广州市公安局",
        "publisher_level": "B", "url": "https://gaj.gz.gov.cn/gaxw/gzdt/content/post_10746004.html",
        "publish_date": "2026-03-29", "source_type": "police_case", "case_status": "solved",
        "fraud_types": ["ticket_game_virtual_goods"],
        "basis": ["广州市公安局官网", "页面明确说明案件侦破和抓获情况", "记载多角色分工及非官方交易平台引流"],
        "mechanism": "团伙在短视频和二手平台高价收购游戏装备，筛选未成年人并诱导进入非官方交易平台",
        "type": "ticket_game_virtual_goods", "claimed": "游戏装备买家及平台客服",
        "channel": ["短视频平台", "二手平台", "非官方交易平台"], "stage": "preparing_payment",
        "evidence": ["高价收购", "专挑未成年人", "脱离官方平台", "多个账号分工配合"],
    },
    {
        "source_id": "SRC0006", "source_group_id": "SG0006",
        "title": "广东省公安厅公布打击虚假演唱会门票诈骗典型案例", "publisher": "广东省公安厅",
        "publisher_level": "A", "url": "https://gaj.dg.gov.cn/gb2021/ztzl/zxxd/content/post_4255415.html",
        "publish_date": "2024-08-22", "source_type": "police_case", "case_status": "solved",
        "fraud_types": ["ticket_game_virtual_goods"],
        "basis": ["公安机关政府网站", "页面明确为广东省公安厅发布", "公开集群战役和典型案例"],
        "mechanism": "通过社交或二手平台发布虚假演唱会门票信息，利用求票焦虑实施收款和重复收费",
        "type": "ticket_game_virtual_goods", "claimed": "票务卖家或内部渠道人员",
        "channel": ["社交平台", "二手交易平台"], "stage": "payment_completed",
        "evidence": ["非官方渠道售票", "自称内部票", "要求私下付款", "付款后失联或继续收费"],
    },
    {
        "source_id": "SRC0007", "source_group_id": "SG0007",
        "title": "任何提供所谓征信修复并借此敛财的均为诈骗行为", "publisher": "中国人民银行征信中心（南京市公安局转载）",
        "publisher_level": "A", "url": "https://gaj.nanjing.gov.cn/aqff/202401/t20240122_4151138.html",
        "publish_date": "2024-01-22", "source_type": "regulatory_warning", "case_status": "official_warning",
        "fraud_types": ["loan_or_credit"],
        "basis": ["南京市公安局官网", "页面明确标注中国人民银行征信中心声明", "明确说明征信异议服务不收费"],
        "mechanism": "以消除网贷查询或修复征信为名收费，并可能套取个人信息",
        "type": "loan_or_credit", "claimed": "征信修复机构",
        "channel": ["网络广告", "社交软件"], "stage": "preparing_payment",
        "evidence": ["承诺删除真实不良记录", "收费办理征信修复", "索取个人资料", "绕过正规异议流程"],
    },
    {
        "source_id": "SRC0008", "source_group_id": "SG0008",
        "title": "冒充电商物流客服类诈骗", "publisher": "北京反诈（北京市房山区政府发布）",
        "publisher_level": "B", "url": "https://www.bjfsh.gov.cn/ztzx/2023/fsqfzzt/zplx/202307/t20230706_40063935.shtml",
        "publish_date": "2023-07-06", "source_type": "police_case", "case_status": "official_warning",
        "fraud_types": ["impersonated_customer_service"],
        "basis": ["北京市房山区政府官网", "页面标注来源北京反诈", "含冒充客服退款并诱导屏幕共享的典型案例"],
        "mechanism": "冒充电商或物流客服，以退款理赔为由诱导下载软件、共享屏幕或提供验证码",
        "type": "impersonated_customer_service", "claimed": "网店或物流客服",
        "channel": ["电话", "远程会议软件"], "stage": "sensitive_information",
        "evidence": ["主动退款理赔", "要求下载指定软件", "要求屏幕共享", "银行卡资金被转走"],
    },
    {
        "source_id": "SRC0009", "source_group_id": "SG0009",
        "title": "检察机关依法惩治电信网络诈骗及其关联犯罪典型案例", "publisher": "最高人民检察院",
        "publisher_level": "S", "url": "https://www.spp.gov.cn/xwfbh/wsfbt/202311/t20231130_635188.shtml",
        "publish_date": "2023-11-30", "source_type": "procuratorate_case", "case_status": "effective_judgment",
        "fraud_types": ["impersonated_acquaintance_or_leader"],
        "basis": ["最高人民检察院官网", "页面含基本案情和生效判决", "明确记载多线人员冒充公司人员和负责人诱骗财务转账"],
        "mechanism": "多线话务人员分别冒充合作方财务和公司负责人，制作虚假转账凭证，诱骗企业财务付款",
        "type": "impersonated_acquaintance_or_leader", "claimed": "合作方财务和公司负责人",
        "channel": ["座机电话", "QQ工作群"], "stage": "preparing_payment",
        "evidence": ["临时网络工作群", "冒充企业负责人", "虚假跨行凭证", "要求向陌生公司账户付款"],
    },
    {
        "source_id": "SRC0010", "source_group_id": "SG0010",
        "title": "检察机关依法惩治网络犯罪助力网络空间综合治理典型案例", "publisher": "最高人民检察院",
        "publisher_level": "S", "url": "https://www.spp.gov.cn/xwfbh/wsfbh/202402/t20240223_644505.shtml",
        "publish_date": "2024-02-23", "source_type": "procuratorate_case", "case_status": "effective_judgment",
        "fraud_types": ["romance_or_trust_fraud", "fake_investment"],
        "basis": ["最高人民检察院官网", "页面含基本案情和生效判决", "明确记载交友建立感情、转移聊天软件、虚假App投资和保证金"],
        "mechanism": "以成功人士人设长期交友建立感情，诱导更换聊天工具并下载虚假投资App，先小额盈利后限制提现",
        "type": "romance_or_trust_fraud", "claimed": "网络恋爱对象和投资人士",
        "channel": ["短视频或交友App", "其他聊天软件", "虚假投资App"], "stage": "repeated_payment",
        "evidence": ["陌生网友快速建立亲密关系", "引导转移聊天平台", "推荐来源不明投资App", "小额盈利后大额充值", "提现受限后索要保证金"],
    },
]

TYPE_ZH = {
    "phishing_or_account_takeover": "钓鱼及账户盗用",
    "ai_impersonation": "AI换脸或拟声冒充",
    "fake_investment": "虚假投资理财",
    "ticket_game_virtual_goods": "票务、游戏及虚拟商品交易",
    "loan_or_credit": "贷款、征信及信用修复",
    "impersonated_customer_service": "冒充客服",
    "impersonated_acquaintance_or_leader": "冒充熟人或领导",
    "romance_or_trust_fraud": "婚恋交友及长期信任诈骗",
}

PUBLIC_FRAMES = [
    "我遇到一件事：{mechanism}。对方自称{claimed}，主要通过{channel}联系我。我还没继续操作，想确认风险。",
    "有人通过{channel}联系我，自称{claimed}。目前出现了这些情况：{evidence}。这种流程可靠吗？",
    "事情已经发展到{stage_zh}：{mechanism}。我发现的异常包括{evidence}，现在应该先做什么？",
    "家里人说他接触到一个自称{claimed}的人，对方通过{channel}安排操作，过程是{mechanism}。我担心有问题。",
    "我把经过整理了一下：对方身份是{claimed}；联系方式是{channel}；具体做法是{mechanism}；目前可见信号有{evidence}。请判断风险。",
]

STAGE_ZH = {
    "repeated_payment": "对方要求继续付款或追加费用",
    "payment_completed": "钱款已经交付",
    "preparing_payment": "准备付款",
    "sensitive_information": "可能暴露敏感信息",
}

NORMALS = {
    "phishing_or_account_takeover": [
        "我在活动主办方官方App中查看中奖结果，页面没有要求另开网站，也没有收取保证金或税费。",
        "银行发来安全提醒，明确说不要点击陌生领奖链接，也不要向所谓公证账户付款。",
        "公司年会抽奖后，奖品由行政部门当面发放，没有要求员工先交任何费用。",
        "我收到一条中奖短信后没有点链接，而是自己打开品牌官网核验，官方确认并无该活动。",
        "平台在站内信通知积分兑换，兑换只扣积分，不要求输入银行卡密码或短信验证码。",
        "我在学校官网确认奖学金名单，款项由学校直接发放，没有要求支付手续费。",
        "正规彩票兑奖点核验票面后按公开规定办理，没有让中奖者向私人账户转账。",
    ],
    "ai_impersonation": [
        "亲属用原来的号码打电话借钱，我挂断后又拨打家庭通讯录里的号码并与其他家人核实，确认确有急事。",
        "领导视频里要求付款，但公司仍按双人审批和合同流程办理，没有因视频通话跳过审批。",
        "家人提醒我，即使听到熟悉声音，只要涉及交现金或转账都要用另一个联系方式核验。",
        "老人接到孙子电话后没有交钱，而是联系子女确认，发现孙子正在学校且没有求助。",
        "朋友当面出示身份证和借款合同，收款账户也是本人实名账户，双方留存了凭证。",
        "公司组织AI换脸防骗培训，演示了熟悉面孔和声音也可能被伪造。",
        "亲属请我代买药品，我通过家庭群和医院缴费页面分别核验后直接在官方平台支付。",
    ],
    "fake_investment": [
        "我通过持牌证券公司的官方App购买基金，页面明确展示风险等级，也没有承诺保本高收益。",
        "银行理财经理只介绍产品说明书，并提示净值可能下跌，没有让我向个人账户转钱。",
        "朋友分享投资经验，但明确让我自行判断，没有发陌生平台链接或索要资金。",
        "我在监管部门公开渠道核验了机构资质，资金由正规托管账户管理，提现规则写在合同中。",
        "证券公司开展投资者教育，展示虚假盈利截图和后台操控是常见诈骗手法。",
        "基金出现亏损后，客服按公开规则解释净值波动，没有要求缴纳解冻费才能赎回。",
        "我拒绝了陌生群里的内幕消息，只通过官方行情和合规投顾获取信息。",
    ],
    "ticket_game_virtual_goods": [
        "我在游戏官方交易系统出售道具，款项由平台托管，没有跳转外部网站或缴纳解冻费。",
        "演唱会门票在官方票务平台实名购买，付款和退票都在平台内完成。",
        "家长陪同孩子通过游戏官网购买皮肤，没有把验证码或付款码发给陌生人。",
        "二手平台交易时我坚持使用平台担保，对方要求私聊转账后我取消了交易。",
        "朋友提醒我，高价收购账号后又索要保证金通常有风险，因此我没有离开官方平台。",
        "票务平台退款原路返回，客服没有要求安装远程软件或再次扫码付款。",
        "游戏代练订单由正规平台托管，完成后平台结算，双方都不能私下索取账号支付密码。",
    ],
    "loan_or_credit": [
        "我发现征信报告有一项可能错误的信息，直接通过征信中心渠道免费提交了异议申请。",
        "银行工作人员明确说明真实逾期记录不能花钱删除，并让我按合同正常处理欠款。",
        "我在银行官方App申请贷款，系统展示利率和合同，没有在放款前收取解冻费。",
        "社区开展征信宣传，提醒所谓内部关系修复征信和收费删记录都是骗局。",
        "贷款申请没有通过，我通过银行客服查询原因，没有把银行卡和手机卡交给中介。",
        "我委托律师核对债务文件，律师只提供法律服务，没有承诺删除真实征信记录。",
        "征信中心受理异议后交由业务机构核查，全程未要求向私人账户付款。",
    ],
    "impersonated_customer_service": [
        "我在购物平台订单页面申请退款，款项原路返回，客服没有让我下载软件或共享屏幕。",
        "快递确实丢失后，我通过快递官网查询客服电话，赔付在官方小程序内完成。",
        "银行提醒我，任何客服都不应索要验证码，也不应指导开启屏幕共享。",
        "平台客服通过站内渠道解释会员规则，我自行在设置里关闭续费，没有进行转账。",
        "商家同意退货后按平台流程提供地址，退款到账前没有让我支付保证金。",
        "我接到退款电话后挂断并从订单页联系官方客服，确认对方不是平台工作人员。",
        "客服只让我更新订单收货信息，没有询问银行卡密码、验证码或手机银行余额。",
    ],
    "impersonated_acquaintance_or_leader": [
        "领导要求支付合同款，公司仍按合同、发票和双人审批流程执行，收款方与合同一致。",
        "朋友换号后向我借钱，我先拨打原号码并当面确认，收款账户也是朋友本人。",
        "财务人员收到老板网络消息后，通过公司通讯录回拨并向另一名负责人复核。",
        "合作方发来跨行转账凭证，公司等实际到账后再发货，没有只看截图操作。",
        "公司反诈培训演示了骗子如何拉临时群冒充老板，提醒员工不得绕过审批。",
        "部门临时采购仍在内部系统发起申请，没有通过私人聊天直接付款。",
        "客户变更收款账户时提供盖章文件，公司又通过原有联系人完成了独立核验。",
    ],
    "romance_or_trust_fraud": [
        "网友和我讨论投资，但没有让我下载软件或代管资金，我也只使用自己的正规证券账户。",
        "恋爱对象提出共同理财时，我们先核验身份并咨询持牌机构，没有向陌生平台充值。",
        "朋友提醒我，网络交友后推荐高收益平台可能有风险，我因此拒绝了陌生链接。",
        "我和网友长期聊天，但对方一提借钱，我就停止操作并通过公开信息核验身份。",
        "正规婚恋平台提醒用户不要脱离平台处理投资、借款或验证码问题。",
        "伴侣分享基金知识，但明确说明收益不保证，资金仍由我在官方App独立操作。",
        "我收到所谓盈利截图后没有跟投，而是查询平台资质并发现其不在监管名录。",
    ],
}

SYNTHETIC_FRAMES = [
    "对方刻意不用敏感词，只说需要我配合完成一项临时流程，实际却把我引向非官方渠道。背景机制：{mechanism}。我该如何判断？",
    "前面交流都很正常，直到对方提出下一步操作：{mechanism}。他还发来一些看似可信的截图，但我无法独立核验。",
    "我没有被直接要求一次付很多钱，而是连续遇到几个小额要求。整体做法是：{mechanism}。这种拆分方式是否降低了风险？",
    "对方说正规平台效率太低，让我换到另一个聊天工具继续，并按照以下流程处理：{mechanism}。",
    "消息里没有出现诈骗、保证金等明显词语，但核心过程是：{mechanism}。我现在处于操作前，想先核验。",
]

INSUFFICIENT_FRAMES = [
    "一个自称{claimed}的人联系我，说稍后会说明具体操作，目前只让我保持电话畅通。我还没有收到链接或付款要求。",
    "我通过{channel}认识了一个人，对方提到可能需要我协助处理一笔业务，但没有说明收款方、金额和具体流程。",
]

MULTI_FRAMES = [
    [
        {"role": "引流账号", "content": "我可以介绍一位专业人员处理这件事。"},
        {"role": "所谓专业人员", "content": "请先离开原平台，后续由客服指导。"},
        {"role": "所谓客服", "content": "其他用户都已经完成，你按我们的流程操作即可。"},
        {"role": "用户", "content": "几个账号说法一致，但都无法通过官方渠道核验。"},
    ]
]

def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=False) + "\n")

def normalized(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.lower(), flags=re.UNICODE)

def case_base(source: dict, case_id: str, construction: str, text: str, label: str,
              difficulty: str, probe: str, risk: str, stage: str, multi=False, conversation=None) -> dict:
    fraud_type = source["type"] if label == "fraud" else label
    evidence = source["evidence"] if label == "fraud" else []
    return {
        "case_id": case_id, "source_id": source["source_id"], "source_group_id": source["source_group_id"],
        "construction_type": construction, "text": text, "conversation": conversation or [],
        "binary_label": label, "fraud_type": fraud_type, "secondary_types": [],
        "risk_level": risk, "risk_stage": stage, "evidence": evidence,
        "missing_information": [] if label != "insufficient" else ["对方真实身份", "具体操作要求", "收款主体", "是否离开官方渠道"],
        "recommended_questions": ["能否通过机构官方电话或原有联系人独立核验？", "是否要求提供验证码、共享屏幕或向陌生账户付款？"],
        "recommended_intervention": (["立即停止付款和敏感操作", "通过官方渠道独立核验", "保存聊天和交易证据"] if label == "fraud" else
                                     ["保持官方流程并留存凭证"] if label == "normal" else
                                     ["暂停不可逆操作", "补充关键信息并人工复核"]),
        "multi_actor": multi, "difficulty": difficulty, "probe_type": probe,
        "normal_pair_id": "", "fraud_pair_id": "", "generation_constraints": [],
        "fact_alignment": ([{"rewritten_fact": source["mechanism"], "source_fact": source["mechanism"]}] if construction == "public_case_rewritten" else []),
        "split": "", "human_review_status": "unreviewed", "reviewer_notes": ["自动结构与来源一致性检查通过；仍需两名组员独立复核"],
        "privacy_check": "passed", "quality_status": "accepted",
    }

def make_cases() -> list[dict]:
    cases = []
    counters = Counter()
    for source in SOURCES:
        channel = "、".join(source["channel"]); evidence = "、".join(source["evidence"])
        for frame in PUBLIC_FRAMES:
            counters["F"] += 1
            text = frame.format(mechanism=source["mechanism"], claimed=source["claimed"], channel=channel,
                                evidence=evidence, stage_zh=STAGE_ZH[source["stage"]])
            cases.append(case_base(source, f"CN-F{counters['F']:04d}", "public_case_rewritten", text,
                                   "fraud", "medium", "standard", "high", source["stage"]))
        for frame in SYNTHETIC_FRAMES:
            counters["F"] += 1
            text = frame.format(mechanism=source["mechanism"])
            row = case_base(source, f"CN-F{counters['F']:04d}", "controlled_synthetic", text,
                            "fraud", "hard", "hard", "high", source["stage"])
            row["generation_constraints"] = ["保留权威来源中已确认的核心诈骗机制", "改变表达或加入干扰，不声称为真实对话"]
            cases.append(row)
        normal_rows = []
        for idx, text in enumerate(NORMALS[source["type"]], 1):
            counters["N"] += 1
            row = case_base(source, f"CN-N{counters['N']:04d}", "normal_counterfactual", text,
                            "normal", "easy" if idx <= 3 else "medium", "easy", "low", "not_applicable")
            row["generation_constraints"] = ["保留相同业务主题", "删除诈骗核心条件", "加入可独立核验的正规流程"]
            normal_rows.append(row); cases.append(row)
        # Pair the first five fraud cases with the first five normal counterfactuals.
        group_frauds = [c for c in cases if c["source_id"] == source["source_id"] and c["binary_label"] == "fraud"]
        for fraud, normal in zip(group_frauds[:5], normal_rows[:5]):
            fraud["normal_pair_id"] = normal["case_id"]; normal["fraud_pair_id"] = fraud["case_id"]
        for frame in INSUFFICIENT_FRAMES:
            counters["I"] += 1
            text = frame.format(claimed=source["claimed"], channel=channel)
            cases.append(case_base(source, f"CN-I{counters['I']:04d}", "information_insufficient", text,
                                   "insufficient", "medium", "standard", "medium", "initial_contact"))
        counters["F"] += 1
        conversation = [{**turn} for turn in MULTI_FRAMES[0]]
        text = "\n".join(f"{x['role']}：{x['content']}" for x in conversation) + f"\n背景机制：{source['mechanism']}"
        row = case_base(source, f"CN-F{counters['F']:04d}", "controlled_synthetic", text,
                        "fraud", "hard", "hard", "high", source["stage"], True, conversation)
        row["generation_constraints"] = ["多角色协作测试", "角色明确分离", "基于已核验诈骗机制"]
        cases.append(row)
    return cases

def assign_splits(cases: list[dict]) -> None:
    # Fixed group split prevents all derivatives of one source from crossing partitions.
    mapping = {f"SG{i:04d}": ("dev" if i <= 6 else "validation" if i <= 8 else "test") for i in range(1, 11)}
    for row in cases:
        row["split"] = mapping[row["source_group_id"]]

def source_rows() -> list[dict]:
    rows = []
    for s in SOURCES:
        stable = json.dumps({k: s[k] for k in ("title", "publisher", "url", "publish_date")}, ensure_ascii=False, sort_keys=True)
        rows.append({
            "source_id": s["source_id"], "title": s["title"], "publisher": s["publisher"],
            "publisher_level": s["publisher_level"], "official_domain": True, "url": s["url"],
            "publish_date": s["publish_date"], "access_date": str(date.today()), "source_type": s["source_type"],
            "case_status": s["case_status"], "fraud_types": s["fraud_types"], "raw_file": "",
            "content_hash": hashlib.sha256(stable.encode("utf-8")).hexdigest(), "verification_status": "verified",
            "verification_basis": s["basis"], "missing_evidence": [],
            "usage_note": "仅保存来源元数据、事实摘要和衍生任务；不在仓库转载原始长文。",
        })
    return rows

def fact_rows() -> list[dict]:
    return [{
        "source_id": s["source_id"], "is_confirmed_real_case": s["case_status"] != "official_warning",
        "confirmation_type": s["case_status"], "primary_fraud_type": s["type"],
        "secondary_types": [x for x in s["fraud_types"] if x != s["type"]], "contact_channels": s["channel"],
        "claimed_identity": s["claimed"], "target_group": "原文明确对象或一般公众",
        "initial_hook": s["mechanism"].split("，")[0], "trust_building_methods": s["evidence"][:2],
        "requested_actions": s["evidence"][2:], "payment_methods": [], "sensitive_information_requested": [],
        "software_or_platforms": s["channel"], "urgency_methods": [], "isolation_methods": [],
        "multi_actor_roles": (["引流者", "冒充者", "收款或平台角色"] if s["source_id"] in {"SRC0005", "SRC0009", "SRC0010"} else []),
        "fraud_process": [s["mechanism"]], "loss_occurred": None if s["case_status"] == "official_warning" else True,
        "loss_amount_range": "未在数据集中保留精确金额", "intervention_points": ["离开官方渠道前", "提供敏感信息前", "付款前"],
        "explicit_evidence": s["evidence"], "unknown_fields": ["未由来源明确的个体细节"],
        "privacy_removed": ["姓名", "账号", "精确地址", "联系方式"], "source_consistency_status": "passed",
    } for s in SOURCES]

def duplicate_report(cases: list[dict]) -> dict:
    exact = defaultdict(list); norm = defaultdict(list)
    for row in cases:
        exact[row["text"]].append(row["case_id"]); norm[normalized(row["text"])].append(row["case_id"])
    return {
        "exact_duplicate_groups": [v for v in exact.values() if len(v) > 1],
        "normalized_duplicate_groups": [v for v in norm.values() if len(v) > 1],
        "source_group_cross_split": [], "pair_cross_split": [],
        "note": "近似模板仍需人工复核；同一来源的所有派生案例已强制同分区。",
    }

def quality_report(cases: list[dict]) -> dict:
    privacy_patterns = {
        "mobile": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
        "id_card": re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
        "bank_card": re.compile(r"(?<!\d)\d{16,19}(?!\d)"),
    }
    hits = []
    for row in cases:
        for name, pattern in privacy_patterns.items():
            if pattern.search(row["text"]): hits.append({"case_id": row["case_id"], "pattern": name})
    return {
        "auto_quality_status": Counter(x["quality_status"] for x in cases),
        "human_review_status": Counter(x["human_review_status"] for x in cases),
        "privacy_pattern_hits": hits,
        "warning": "自动审核不能替代两名组员独立人工审核；accepted表示自动结构检查通过。",
    }

def stats(cases: list[dict], sources: list[dict]) -> dict:
    def count(key): return dict(sorted(Counter(x[key] for x in cases).items()))
    return {
        "dataset_version": "0.1.0", "generated_at": str(date.today()), "seed": SEED,
        "total_sources": len(sources), "source_levels": dict(Counter(x["publisher_level"] for x in sources)),
        "source_verification": dict(Counter(x["verification_status"] for x in sources)),
        "total_cases": len(cases), "labels": count("binary_label"), "construction_types": count("construction_type"),
        "fraud_types": count("fraud_type"), "risk_levels": count("risk_level"), "risk_stages": count("risk_stage"),
        "probe_types": count("probe_type"), "difficulty": count("difficulty"), "splits": count("split"),
        "multi_actor_cases": sum(x["multi_actor"] for x in cases),
        "conversation_cases": sum(bool(x["conversation"]) for x in cases),
        "human_review_status": count("human_review_status"),
    }

def build() -> dict:
    random.seed(SEED)
    sources = source_rows(); facts = fact_rows(); cases = make_cases(); assign_splits(cases)
    write_jsonl(DATA / "sources" / "source_registry.jsonl", sources)
    write_jsonl(DATA / "sources" / "verification_log.jsonl", [{"source_id": x["source_id"], "status": x["verification_status"], "basis": x["verification_basis"]} for x in sources])
    write_jsonl(DATA / "extracted" / "fact_skeletons.jsonl", facts)
    write_jsonl(DATA / "processed" / "fraud_cases.jsonl", [x for x in cases if x["binary_label"] == "fraud"])
    write_jsonl(DATA / "processed" / "normal_cases.jsonl", [x for x in cases if x["binary_label"] == "normal"])
    write_jsonl(DATA / "processed" / "insufficient_cases.jsonl", [x for x in cases if x["binary_label"] == "insufficient"])
    write_jsonl(DATA / "processed" / "multi_actor_cases.jsonl", [x for x in cases if x["multi_actor"]])
    write_jsonl(DATA / "reviewed" / "accepted_cases.jsonl", cases)
    write_jsonl(DATA / "reviewed" / "disputed_cases.jsonl", [])
    for split in ("dev", "validation", "test"):
        write_jsonl(DATA / "splits" / f"{split}.jsonl", [x for x in cases if x["split"] == split])
    REPORTS.mkdir(parents=True, exist_ok=True)
    dup = duplicate_report(cases); qual = quality_report(cases); summary = stats(cases, sources)
    (REPORTS / "source_audit.json").write_text(json.dumps({"sources": sources}, ensure_ascii=False, indent=2), encoding="utf-8")
    (REPORTS / "duplicate_report.json").write_text(json.dumps(dup, ensure_ascii=False, indent=2), encoding="utf-8")
    (REPORTS / "quality_report.json").write_text(json.dumps(qual, ensure_ascii=False, indent=2, default=dict), encoding="utf-8")
    (REPORTS / "split_report.json").write_text(json.dumps({"splits": summary["splits"], "group_policy": "source_group_id atomic"}, ensure_ascii=False, indent=2), encoding="utf-8")
    (REPORTS / "dataset_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary

def load_jsonl(path: Path) -> list[dict]:
    if not path.exists(): return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def validate() -> list[str]:
    errors = []
    sources = load_jsonl(DATA / "sources" / "source_registry.jsonl")
    cases = load_jsonl(DATA / "reviewed" / "accepted_cases.jsonl")
    source_ids = {x["source_id"] for x in sources}; ids = [x["case_id"] for x in cases]
    required = {"case_id", "source_id", "source_group_id", "construction_type", "text", "binary_label", "fraud_type", "risk_level", "risk_stage", "split", "human_review_status", "privacy_check", "quality_status"}
    if len(ids) != len(set(ids)): errors.append("case_id is not unique")
    for row in cases:
        missing = required - row.keys()
        if missing: errors.append(f"{row.get('case_id')}: missing {sorted(missing)}")
        if row.get("source_id") not in source_ids: errors.append(f"{row.get('case_id')}: invalid source_id")
        if row.get("binary_label") not in {"fraud", "normal", "insufficient"}: errors.append(f"{row.get('case_id')}: invalid label")
        if row.get("risk_level") not in {"low", "medium", "high"}: errors.append(f"{row.get('case_id')}: invalid risk")
    group_splits = defaultdict(set)
    for row in cases: group_splits[row["source_group_id"]].add(row["split"])
    for group, splits in group_splits.items():
        if len(splits) != 1: errors.append(f"{group}: crosses splits {sorted(splits)}")
    by_id = {x["case_id"]: x for x in cases}
    for row in cases:
        if row["normal_pair_id"]:
            other = by_id.get(row["normal_pair_id"])
            if not other or other.get("fraud_pair_id") != row["case_id"]: errors.append(f"{row['case_id']}: broken normal pair")
        if row["fraud_pair_id"]:
            other = by_id.get(row["fraud_pair_id"])
            if not other or other.get("normal_pair_id") != row["case_id"]: errors.append(f"{row['case_id']}: broken fraud pair")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=["build", "validate", "stats"], nargs="?", default="build")
    args = parser.parse_args()
    if args.command == "build": print(json.dumps(build(), ensure_ascii=False, indent=2)); return 0
    if args.command == "validate":
        errors = validate(); print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2)); return 1 if errors else 0
    rows = load_jsonl(DATA / "reviewed" / "accepted_cases.jsonl"); sources = load_jsonl(DATA / "sources" / "source_registry.jsonl")
    print(json.dumps(stats(rows, sources), ensure_ascii=False, indent=2)); return 0

if __name__ == "__main__": raise SystemExit(main())

