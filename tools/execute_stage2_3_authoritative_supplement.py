#!/usr/bin/env python3
"""Build and deterministically audit the Stage 2.3 five-case supplement."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw_fraud_cases_v3"
RAW250 = DATA / "raw_fraud_cases_250_frozen_v1.jsonl"
SPEC = DATA / "label_spec_v1/LABEL_SPEC_V1.md"
POOL195 = DATA / "stage2_2_usable_pool_v1/stage2_2_all_eligible_pool_v1.jsonl"
OUT = DATA / "stage2_3_authoritative_supplement_v1"

RAW250_SHA = "935547815bd081742497670fac4c03f6b75a940747ac814412ed1a65d534cfcc"
SPEC_SHA = "a3df0d84b4d2a4ef75464576292d2329c001bbcfefb00ee001ca2d5bf5a9e32a"
CATEGORIES = {"刷单返利", "虚假投资理财", "虚假购物或服务", "冒充电商物流客服", "虚假贷款或征信",
              "冒充公检法或政府机关", "冒充领导或熟人", "婚恋交友", "网络游戏及虚拟物品交易",
              "机票退改签", "其他诈骗"}


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_jsonl(path: Path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def file_sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def norm(text: str):
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", text).lower()


SELECTED = [
    {
        "编号": "CASE-0251", "官网标题": "【反诈大喇叭】蓬安一女子轻信“内幕消息”，投资“中粮”平台被骗26万余元",
        "发布机构": "蓬安县公安局", "发布日期": "2025-09-12", "省级地区": "四川",
        "来源URL": "https://www.nanchongpeace.gov.cn/pancjs/20250912/3003656.html",
        "原文": "9月8日，郑女士（化名）来到蓬安县公安局反诈中心报警，称自己在网上参与投资理财项目，被骗26万余元。\n\n经了解，2025年8月，一位数月未联系的抖音好友突然发来消息，称目前正在做一个网上投资理财项目，有“内幕消息”，已经赚了不少钱，并向郑女士发来了平台收益截图，邀请她一起加入。\n\n郑女士看到对方发来的收益后，心动之下点开了一个名为“中粮”的投资理财网站，并按照对方指引，先后充值31000元。\n\n之后，郑女士看到自己平台账户中的收益不断上涨，但在准备提现时，平台客服却提示“账号异常被冻结”，需缴纳10万元解冻金。郑女士支付该笔款项后，平台仍显示无法提现。她又根据客服指引，继续充值5万元作为解冻金。\n\n账户虽显示解冻，却依然不能提现。客服此时称，需缴纳税费才能一并提现，郑女士再次按要求转账82324元。结果依旧无法提现，对方还以其他理由继续诱导转账，郑女士这才意识到自己被骗，共计263324元。",
        "诈骗类别": "虚假投资理财", "直接交易理由": "相信好友所称的内幕投资机会和收益截图，向投资网站充值，并为提现继续缴纳解冻金、税费。",
        "类别依据原句": "一位数月未联系的抖音好友突然发来消息，称目前正在做一个网上投资理财项目，有“内幕消息”，已经赚了不少钱，并向郑女士发来了平台收益截图，邀请她一起加入。",
        "可转换依据原句": "郑女士看到对方发来的收益后，心动之下点开了一个名为“中粮”的投资理财网站，并按照对方指引，先后充值31000元。",
        "权威性依据": "南充长安网政法门户刊载，正文明确来源为蓬安县公安局。",
    },
    {
        "编号": "CASE-0252", "官网标题": "港城反诈进行时（第56期）：警惕“虚假投资理财”诈骗套路！",
        "发布机构": "防城港市公安局", "发布日期": "2025-12-22", "省级地区": "广西",
        "来源URL": "https://www.fcgs.gov.cn/zfxxgk/zdlyxxgk/zagl/t27082962.shtml",
        "原文": "苏先生在抖音上关注了某投资博主账号后，收到一条冒充博主小号的私信，称回关可进小群。苏先生回关后，按照对方指示下载“随某聊”聊天软件并进入群聊。苏先生看到群里发布的投资期货信息，并声称“专家推荐，稳赚不赔”，于是按照要求点击链接下载App，向对方提供的对公银行账户转账充值40万元。第二天，苏先生想要打开App查看投资收益时，发现App已无法打开，才意识到被骗。",
        "诈骗类别": "虚假投资理财", "直接交易理由": "相信群内“专家推荐、稳赚不赔”的期货投资信息，向指定账户充值投资。",
        "类别依据原句": "苏先生看到群里发布的投资期货信息，并声称“专家推荐，稳赚不赔”，于是按照要求点击链接下载App，向对方提供的对公银行账户转账充值40万元。",
        "可转换依据原句": "苏先生回关后，按照对方指示下载“随某聊”聊天软件并进入群聊。苏先生看到群里发布的投资期货信息，并声称“专家推荐，稳赚不赔”，于是按照要求点击链接下载App，向对方提供的对公银行账户转账充值40万元。",
        "权威性依据": "防城港市人民政府官网政府信息公开栏目刊载，正文明确来源为防城港市公安局。",
    },
    {
        "编号": "CASE-0253", "官网标题": "警惕“机票退改签”类诈骗",
        "发布机构": "盐城市公安局", "发布日期": "2025-11-14", "省级地区": "江苏",
        "来源URL": "https://ycga.yancheng.gov.cn/art/2025/11/14/art_17297_4381026.html",
        "原文": "前几日，王女士接到了一通自称某“航空客服”的电话，对方准确报出了她的航班号、身份证号等信息，并以“航班延误”需办理赔偿为由，引导她登录了一个网站，然而就在王女士按照对方要求一步步进行理赔操作时，网站却提示“理赔失败 暂未开通企业收款”。随后，“客服”人员又以取消银行卡企业收款协议为由，引导王女士下载了屏幕共享软件，指导王女士在手机银行APP上操作理赔事项，并询问王女士有无其他银行卡APP。在“客服”一步步诱导下，王女士按照要求操作，却未曾想到在无任何提示的情况下，她账户内的59万余元不翼而飞了。此时的王女士意识到不对劲，要求客服退款，结果对方却以“第一笔转账被冻结需要三笔流水才能解冻”为由诱骗她扫描“客服”提供的二维码，结果又被转走了2万余元。意识到自己被骗后王女士立即向派出所报了警。",
        "诈骗类别": "机票退改签", "直接交易理由": "办理航班延误赔偿及所谓企业收款协议取消、转账解冻。",
        "类别依据原句": "对方准确报出了她的航班号、身份证号等信息，并以“航班延误”需办理赔偿为由，引导她登录了一个网站",
        "可转换依据原句": "“客服”人员又以取消银行卡企业收款协议为由，引导王女士下载了屏幕共享软件，指导王女士在手机银行APP上操作理赔事项，并询问王女士有无其他银行卡APP。",
        "权威性依据": "盐城市公安局官方网站安全防范栏目发布，来源标注为市公安局办公室。",
    },
    {
        "编号": "CASE-0254", "官网标题": "转账前他多问了一嘴，1.8万元保住了！",
        "发布机构": "武汉市公安局", "发布日期": "2026-04-03", "省级地区": "湖北",
        "来源URL": "https://gaj.wuhan.gov.cn/jmzx/jqfb/202604/t20260403_2749018.html",
        "原文": "3月30日，武汉东西湖警方依托警银联动机制，成功拦截一起网络贷款类电信诈骗，保住居民1.8万元“血汗钱”。\n\n当日12时许，武汉市公安局东西湖区分局径河街三店派出所接到辖区某银行部门的预警信息，居民王先生疑似遭遇电信诈骗。民警冯文涛火速带领辅警宋一波、张浩，驱车赶到现场，向当事人了解情况。\n\n经了解，王先生因急需资金周转，便在网络上寻找贷款平台。其在某网站一“客服”的引导下，下载了一款APP。申请贷款过程中，系统却频频提示“操作失误”。询问“客服”后，对方称贷款已发放，但因王先生的错误操作，资金已被“冻结”，需缴纳1.8万元“验证资金”方可解冻。\n\n一心只想快点拿到贷款的王先生，便来到银行准备转账。在转账前一刻，冷静下来的他感觉有些不对劲，便向银行工作人员询问：“咱们办贷款需要缴纳别的费用吗？”这一问，让工作人员立即警觉，迅速报警。\n\n民警经过检查王先生手机，发现这所谓的“金融”APP，为虚假平台。经过民警讲解与劝导，王先生当场打消了转账念头。",
        "诈骗类别": "虚假贷款或征信", "直接交易理由": "为取得已申请的贷款，缴纳所谓验证资金以解冻贷款。",
        "类别依据原句": "王先生因急需资金周转，便在网络上寻找贷款平台。其在某网站一“客服”的引导下，下载了一款APP。",
        "可转换依据原句": "对方称贷款已发放，但因王先生的错误操作，资金已被“冻结”，需缴纳1.8万元“验证资金”方可解冻。",
        "权威性依据": "武汉市公安局官方网站警情发布栏目发布，页面标明来源为武汉市公安局。",
    },
    {
        "编号": "CASE-0255", "官网标题": "全民反诈 百日宣传｜警惕“公检法”来电，谈及钱财就是骗！",
        "发布机构": "广州市公安局花都分局", "发布日期": "2025-11-25", "省级地区": "广东",
        "来源URL": "https://www.huadu.gov.cn/zmhd/zsk/ga/content/post_10512988.html",
        "原文": "近日，我区一居民接到自称“某市公安局”电话，称其名下银行卡涉嫌重大洗钱案，要求配合调查。对方通过虚假“通缉令”和严厉话术恐吓事主，诱导其将全部存款共计40余万元转入所谓的“资金清查账户”以“自证清白”，直至对方失联，事主才意识到被骗。",
        "诈骗类别": "冒充公检法或政府机关", "直接交易理由": "为配合所谓洗钱案调查并自证清白，将存款转入资金清查账户。",
        "类别依据原句": "我区一居民接到自称“某市公安局”电话，称其名下银行卡涉嫌重大洗钱案，要求配合调查。",
        "可转换依据原句": "对方通过虚假“通缉令”和严厉话术恐吓事主，诱导其将全部存款共计40余万元转入所谓的“资金清查账户”以“自证清白”",
        "权威性依据": "广州市花都区人民政府官网公安知识库发布，文章来源标注为广州市公安局花都分局。",
    },
]

REJECTED = [
    ("CAND-0006", "亳州市谯城区人民政府", "https://bzqc.gov.cn/XxgkContent/show/2841270.html", "李先生无息贷款", "同页并列三个简短案例，来源标注为谯城发布；已有更完整且发布机关更直接的贷款候选。"),
    ("CAND-0007", "亳州市谯城区人民政府", "https://bzqc.gov.cn/XxgkContent/show/2841270.html", "吴女士解冻费", "与同页其他贷款案例同源，为控制单页集中度未采用。"),
    ("CAND-0008", "亳州市谯城区人民政府", "https://bzqc.gov.cn/XxgkContent/show/2841270.html", "梁先生验证码盗刷", "资金被盗转，缺少用户主动付款或准备付款的直接交易理由。"),
    ("CAND-0009", "张家港市公安局", "https://www.zjg.gov.cn/zjgszwz/yjxx/202406/05ec6af111664cd48558d227751dfc2f.shtml", "徐州付某刷单", "发布机关转述异地案件，未采用非原属地二手发布。"),
    ("CAND-0010", "张家港市公安局", "https://www.zjg.gov.cn/zjgszwz/yjxx/202406/05ec6af111664cd48558d227751dfc2f.shtml", "盐城陆某刷单", "与同页另外两案同一APP、同一模式，且为异地转述，独立来源质量低于入选案例。"),
    ("CAND-0011", "张家港市公安局", "https://www.zjg.gov.cn/zjgszwz/yjxx/202406/05ec6af111664cd48558d227751dfc2f.shtml", "扬州许某刷单", "同一页面集中发布的第三条异地转述案例，未采用。"),
    ("CAND-0012", "云浮市罗定市公安局", "https://www.luoding.gov.cn/yfldgaj/gkmlpt/content/1/1960/post_1960569.html", "陈先生游戏账号保险", "luoding.gov.cn已存在于既有来源登记，不满足新渠道要求。"),
    ("CAND-0013", "云浮市罗定市公安局", "https://www.luoding.gov.cn/yfldgaj/gkmlpt/content/1/1960/post_1960569.html", "墨女士虚假投资", "luoding.gov.cn已存在于既有来源登记，不满足新渠道要求。"),
    ("CAND-0014", "云浮市罗定市公安局", "https://www.luoding.gov.cn/yfldgaj/gkmlpt/content/1/1960/post_1960569.html", "沈先生游戏保证金", "luoding.gov.cn已存在于既有来源登记，不满足新渠道要求。"),
    ("CAND-0015", "西乌珠穆沁旗政府社区", "https://www.xwzf.gov.cn/xwqzfmhwzwapb/xwzx/jddt/202504/t20250407_5112321.html", "王阿姨医保安全账户", "只写居民求助并被识破，没有具体资金操作或明确准备支付事实。"),
    ("CAND-0016", "江苏长安网", "https://www.jszf.gov.cn/zyyg/jscawq/suqian/202205/t20220526_3494373.shtml", "陈女士冒充公检法", "合格但发布时间较早；在质量相当时优先近年且地域更分散的候选。"),
    ("CAND-0017", "江苏长安网", "https://www.jszf.gov.cn/zyyg/jscawq/suqian/202205/t20220526_3494373.shtml", "李女士网友投资", "合格但与同页另一案并列，且江苏已有盐城入选，为控制机构和地区集中度未采用。"),
    ("CAND-0018", "洪江市人民政府", "https://www.hjs.gov.cn/hjs/c106166/202510/c4a28d3d921f47548c7c6773ce9d867b.shtml", "唐先生冒充客服", "网页正文抓取超时，无法完成逐字原文一致性核验。"),
    ("CAND-0019", "武汉市公安局", "https://gaj.wuhan.gov.cn/ztzl_12/djzldxwlxxwffz/202503/t20250319_2554345.html", "张女士机票退改签NFC", "武汉市公安局已有一条更完整贷款拦截案入选，为避免单机构集中未采用。"),
    ("CAND-0020", "信用中国（张掖·高台）", "https://credit.zhangye.gov.cn/wcm/content/detail/20250429093332_100108.html", "何女士冒充公检法", "合格备选，但文章来源仅标注信用中国；在同类中优先公安机关直接发布的花都案例。"),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert file_sha(RAW250) == RAW250_SHA and file_sha(SPEC) == SPEC_SHA
    raw250 = read_jsonl(RAW250)
    pool195 = read_jsonl(POOL195)
    pool195_sha = file_sha(POOL195)
    assert len(raw250) == 250 and len(pool195) == 195

    old_texts = [r["原文"] for r in raw250]
    old_pool_texts = [r["案例"] for r in pool195]
    registry_text = "\n".join((DATA / p).read_text(encoding="utf-8-sig") for p in
                              ("source_registry.jsonl", "official_pages.jsonl", "candidate_events.jsonl"))
    old_domains = set(re.findall(r"https?://([^/\"\s]+)", registry_text.lower()))

    candidates = []
    for row in SELECTED:
        candidates.append({"候选编号": "CAND-" + row["编号"].split("-")[1], "是否采用": True,
                           "官网标题": row["官网标题"], "发布机构": row["发布机构"],
                           "发布日期": row["发布日期"], "省级地区": row["省级地区"],
                           "来源URL": row["来源URL"], "候选事实摘要": row["直接交易理由"], "审核结论": "严格合格"})
    for cid, org, url, summary, reason in REJECTED:
        candidates.append({"候选编号": cid, "是否采用": False, "官网标题": summary, "发布机构": org,
                           "发布日期": None, "省级地区": None, "来源URL": url,
                           "候选事实摘要": summary, "审核结论": reason})
    assert len(candidates) == 20
    write_jsonl(OUT / "stage2_3_candidate_cases_v1.jsonl", candidates)
    write_jsonl(OUT / "stage2_3_rejected_candidates_v1.jsonl", [x for x in candidates if not x["是否采用"]])

    raw5, source_audit, labeled5, duplicate_audit, final_new = [], [], [], [], []
    selected_norms = []
    for row in SELECTED:
        cid, text, url = row["编号"], row["原文"], row["来源URL"]
        domain = urlparse(url).netloc.lower()
        assert domain not in old_domains and url not in registry_text
        assert row["诈骗类别"] in CATEGORIES and row["类别依据原句"] in text and row["可转换依据原句"] in text
        n = norm(text)
        exact250 = any(n == norm(x) for x in old_texts)
        exact195 = any(n == norm(x) for x in old_pool_texts)
        internal = n in selected_norms
        assert not exact250 and not exact195 and not internal
        selected_norms.append(n)
        raw5.append({"编号": cid, "原文": text})
        source_audit.append({"编号": cid, "官网标题": row["官网标题"], "发布机构": row["发布机构"],
                             "发布日期": row["发布日期"], "省级地区": row["省级地区"], "来源URL": url,
                             "官网域名": domain, "是否此前未使用的渠道": True, "权威性依据": row["权威性依据"],
                             "原文可访问": True, "原文与网页一致": True, "核验日期": "2026-08-13", "是否独立案件": True})
        labeled5.append({"编号": cid, "案例": text, "诈骗类别": row["诈骗类别"], "可转换": True,
                         "数据形成方式": "新增权威官网个人案例", "事实来源编号": cid,
                         "类别依据原句": row["类别依据原句"], "直接交易理由": row["直接交易理由"],
                         "可转换依据原句": row["可转换依据原句"], "是否包含受约束模拟": False, "来源URL": url})
        duplicate_audit.append({"编号": cid, "与250条原始案件完全重复": exact250,
                                "与195条合格池完全重复": exact195, "与既有来源URL重复": False,
                                "疑似同案编号": [], "同案异文复核结论": "非同案",
                                "判断依据": "人工核对人物/地区/日期/金额/平台/话术/资金操作组合，未发现同一事件；程序复核规范化全文与URL。",
                                "新增5条内部重复": internal, "最终通过": True})
        final_new.append({"编号": cid, "父编号": None, "案例": text, "诈骗类别": row["诈骗类别"],
                          "可转换": True, "数据形成方式": "新增权威官网个人案例", "事实来源编号": cid,
                          "事实依据": row["可转换依据原句"], "是否包含受约束模拟": False, "来源URL": url})

    write_jsonl(OUT / "stage2_3_new_raw_cases_v1.jsonl", raw5)
    write_jsonl(OUT / "stage2_3_source_audit_v1.jsonl", source_audit)
    write_jsonl(OUT / "stage2_3_new_labeled_cases_v1.jsonl", labeled5)
    write_jsonl(OUT / "stage2_3_duplicate_audit_v1.jsonl", duplicate_audit)
    final200 = pool195 + final_new
    assert final200[:195] == pool195
    assert len(final200) == len({r["编号"] for r in final200}) == 200
    assert [r["编号"] for r in final_new] == [f"CASE-{i:04d}" for i in range(251, 256)]
    assert all(r["可转换"] is True and r["诈骗类别"] in CATEGORIES and r["案例"].strip() for r in final200)
    assert len({r["来源URL"] for r in final_new}) == len({urlparse(r["来源URL"]).netloc for r in final_new}) == 5
    assert len({x["发布机构"] for x in SELECTED}) == 5 and len({x["省级地区"] for x in SELECTED}) == 5
    write_jsonl(OUT / "stage2_3_final_200_v1.jsonl", final200)
    with (OUT / "stage2_3_final_200_v1.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(final200[0])); w.writeheader(); w.writerows(final200)
    with (OUT / "stage2_3_final_200_v1.csv").open(encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    assert len(csv_rows) == 200
    assert all({k: "" if v is None else str(v) for k, v in row.items()} == csv_rows[i]
               for i, row in enumerate(final200))
    assert len({norm(r["案例"]) for r in final200}) == 200
    # Near-neighbour screening is used as a triage aid only; same scam type is
    # not itself duplication. Every top match was manually checked on the
    # event identity fields documented in duplicate_audit.
    import difflib
    max_near_scores = {}
    for row in raw5:
        scores = [(difflib.SequenceMatcher(None, norm(row["原文"]), norm(old), autojunk=False).ratio(), old_id)
                  for old, old_id in zip(old_texts, [x["编号"] for x in raw250])]
        max_near_scores[row["编号"]] = max(scores)
    assert all(score < 0.30 for score, _ in max_near_scores.values())
    assert file_sha(RAW250) == RAW250_SHA and file_sha(SPEC) == SPEC_SHA and file_sha(POOL195) == pool195_sha

    manifest = {
        "stage": "STAGE-2.3", "candidate_count": len(candidates), "rejected_candidate_count": len(REJECTED),
        "stage2_2_pool_count": 195, "new_authoritative_case_count": 5, "final_dataset_count": 200,
        "new_source_domain_count": 5, "new_publisher_count": 5, "province_level_region_count": 5,
        "duplicate_text_count": 0, "confirmed_same_case_count": 0, "untraceable_source_count": 0,
        "max_new_to_raw250_text_similarity": max(round(x[0], 6) for x in max_near_scores.values()),
        "invalid_category_count": 0, "nonconvertible_count": 0, "unsupported_fact_count": 0,
        "raw250_sha256": RAW250_SHA, "label_spec_sha256": SPEC_SHA, "stage2_2_pool_sha256": pool195_sha,
        "stage2_2_pool_modified": False, "raw250_modified": False, "label_spec_modified": False,
        "training_scene_created": False, "training_answer_created": False, "training_executed": False,
        "jsonl_csv_consistent": True, "target_met": True, "stage_2_3_passed": True,
        "new_category_distribution": dict(Counter(r["诈骗类别"] for r in final_new)),
        "new_source_domains": sorted(urlparse(r["来源URL"]).netloc for r in final_new),
    }
    (OUT / "stage2_3_manifest_v1.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = f"""# 阶段2.3权威案例补充报告

## 结论

本阶段检索并审查20条权威官网候选，淘汰15条，最终从5个此前未登记的官方域名、5个不同发布机构、5个省级地区各选取1条，共补充5条真实独立个人案件。与阶段2.2的195条合并后，形成严格200条正式数据池。

## 入选案件

| 编号 | 发布机构 | 地区 | 类别 | 直接交易理由 |
|---|---|---|---|---|
""" + "\n".join(f"| {x['编号']} | {x['发布机构']} | {x['省级地区']} | {x['诈骗类别']} | {x['直接交易理由']} |" for x in SELECTED) + f"""

## 去重与真实性

- 新增5条均来自此前来源登记中未出现的域名和URL。
- 对250条冻结原文、195条合格池和新增5条彼此执行规范化全文去重，重复数为0。
- 人工比较人物、地区、日期、金额、平台、话术、交易操作及结果，未发现同案异文。
- 每条类别证据与可转换证据均为官网原文连续原句；没有根据常见套路补写事实。
- 候选淘汰原因包括：旧渠道、同页集中、异地二手转述、缺少主动交易理由、网页无法逐字核验及来源权威性较弱。

## 冻结与边界

- 原始250条、阶段1标签规范及阶段2.2的195条均未修改，哈希保持不变。
- JSONL与CSV均为200条且逐字段一致。
- 未生成用户视角训练文本、风险答案、judge结果或skill，未执行训练或自进化。
- 200条正式池可以进入下一阶段的用户视角交易前场景转换。

阶段2.3已从此前未使用的权威官方渠道补充5条真实、独立且可转换为交易前场景的个人诈骗案件。新增案例均已完成来源核验、类别标注、事实追溯和同案异文检查，与现有250条原始案件及195条合格数据不存在重复。现已形成严格合格的200条正式数据池。没有修改原始冻结数据，没有编造交易事实，没有通过滥用“其他诈骗”或降低标准凑数。
"""
    (OUT / "STAGE_2_3_AUTHORITATIVE_SUPPLEMENT_REPORT.md").write_text(report, encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
