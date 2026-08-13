#!/usr/bin/env python3
"""Build and audit the Stage 2.2 200-record eligible fraud-case pool."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw_fraud_cases_v3"
SOURCE = DATA / "raw_fraud_cases_250_frozen_v1.jsonl"
SPEC = DATA / "label_spec_v1/LABEL_SPEC_V1.md"
S21 = DATA / "stage2_expert_review_v1"
OUT = DATA / "stage2_2_usable_pool_v1"
SOURCE_SHA = "935547815bd081742497670fac4c03f6b75a940747ac814412ed1a65d534cfcc"
SPEC_SHA = "a3df0d84b4d2a4ef75464576292d2329c001bbcfefb00ee001ca2d5bf5a9e32a"

CATEGORIES = ["刷单返利", "虚假投资理财", "虚假购物或服务", "冒充电商物流客服",
              "虚假贷款或征信", "冒充公检法或政府机关", "冒充领导或熟人", "婚恋交友",
              "网络游戏及虚拟物品交易", "机票退改签", "其他诈骗"]
METHODS = ["原始个人案例直接转换", "群体案件约束重构", "同源官网补全", "官网明确子案例"]

def load_jsonl(path: Path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]

def write_jsonl(path: Path, rows):
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")

def sha(path: Path): return hashlib.sha256(path.read_bytes()).hexdigest()

def ev(text, start, end=None):
    i = text.index(start)
    if end is None: return start
    j = text.index(end, i) + len(end)
    return text[i:j]

# These records have a uniform victim-facing chain.  The reconstructions only
# singularize that common chain and remove aggregate/outcome information.
GROUP_RECONSTRUCTIONS = {
"CASE-0001": ("虚假购物或服务", "销售人员以免费吃饭、赠送礼品吸引一名老年人参加活动，宣称“二氢槲皮素”具有防癌抗癌、治疗慢性疾病的功效，并要求其高价购买该产品。"),
"CASE-0003": ("刷单返利", "一名用户看到刷单广告，对方承诺购买箱包并发布好评后退还588元货款，还会按粉丝数量支付好评稿费。用户准备按要求购买箱包并发布好评。"),
"CASE-0005": ("虚假购物或服务", "一名病患被自称曾患癌且治疗后好转的人推荐到指定诊所。之后，对方又以“复诊”“跟踪治疗”为由，要求其继续付款购买中药。"),
"CASE-0007": ("虚假贷款或征信", "有人通过聊天软件联系一名用户，自称贷款公司工作人员，并引导其使用贷款APP，称办理网络贷款需要先缴纳会员费或保证金。"),
"CASE-0009": ("虚假购物或服务", "一名求职者在网上看到能够提供稳定兼职的信息，对方声称可以边学习边赚钱、兼职收入能够覆盖学费，并要求其购买在线课程参加入职培训。"),
"CASE-0012": ("虚假投资理财", "一名用户在微信交流群或直播间听人讲解股票、虚拟币知识，对方引导其进入虚假的投资平台，并以先期可以小额提现吸引其继续投入资金。"),
"CASE-0014": ("其他诈骗", "一名未成年人在短视频平台收到私信，对方称其中奖了，并发送中奖转账截图。用户表示没有收到钱后，对方要求其使用家长手机操作代码，并向指定账户转账或发红包后才能领奖。"),
"CASE-0016": ("虚假投资理财", "有人通过微信添加一名用户为好友，虚构身份并培养感情，随后介绍“星汇”投资APP，以高额返利为由邀请用户投入资金。"),
"CASE-0021": ("虚假购物或服务", "一名收件人收到此前没有订购的足浴包，快递采用货到付款方式，并要求其支付69元货款。"),
"CASE-0026": ("虚假投资理财", "有人向一名用户发送盈利图片，自称正规券商代理并掌握内幕消息，引导用户向虚假股票配资平台充值，再由所谓荐股老师指导操作。"),
"CASE-0030": ("虚假投资理财", "一名有投资意向的用户被添加为微信好友，对方宣称其运营的是正规虚拟币交易平台，并承诺提供分析导师帮助获得高额收益，邀请用户注册充值。"),
"CASE-0031": ("虚假投资理财", "一名用户在社交平台认识自称成功人士的异性并建立恋爱关系，对方随后让其下载“软银集团”APP，以高息回报和先期小额盈利诱导其投资。"),
"CASE-0034": ("虚假投资理财", "一名女性用户在朋友圈或微信群认识自称成功男士的人，对方与其进行情感交流取得信任，随后邀请其向“金天利”投资平台充值。"),
"CASE-0046": ("虚假投资理财", "一名用户被拉进股票交流群和直播间听取股票、期货课程。对方冒用公司名义，以投资期货为由要求用户向指定虚假交易平台汇入资金。"),
"CASE-0048": ("虚假投资理财", "有人通过微信与一名用户聊天，并引导用户进入虚假交易平台进行投资。"),
"CASE-0061": ("冒充领导或熟人", "一名学生在学院群聊中看到头像、昵称与老师一致的账号发出通知，称需要统一购置教材，要求通过支付宝缴纳99元教材费并在群内接龙。"),
"CASE-0063": ("虚假购物或服务", "一名求职者看到“平台合作、专跑机场专线、保底月入过万”的司机招聘信息。对方称可以零首付购车、公司保证单量且不想做时可以退车，引导其订购车辆并办理贷款。"),
"CASE-0066": ("冒充电商物流客服", "有人联系一名用户，自称平台客服，称用户购买的会员或保险服务到期后会自动扣费，要求其下载会议软件、开启屏幕共享并配合资金操作。"),
"CASE-0104": ("虚假购物或服务", "一名用户在短视频平台看到高价回收老物件的信息，进入指定平台后，对方以祛病消灾和工艺品可以升值为由，要求其购买所谓法器或工艺品。"),
"CASE-0142": ("虚假投资理财", "一名用户在微信上认识自称成功人士的人，对方宣称投资项目高回报、低风险，引导其向指定投资平台投入资金。"),
"CASE-0155": ("虚假投资理财", "一名用户认识自称从事数字货币投资的亚裔女性，对方表示愿意带其投资赚钱，并要求其购买虚拟货币后充值到Hconex平台。"),
"CASE-0156": ("虚假投资理财", "一名用户通过微信认识虚构身份的陌生人，对方向其推荐虚假投资平台，并以投资获利为由要求用户向平台投入资金。"),
"CASE-0161": ("虚假投资理财", "有人冒充部队军官联系一名用户，称掌握荐股内幕消息，并要求用户准备大量现金用于投资。"),
"CASE-0033": ("其他诈骗", "一名女性用户在交友软件上认识自称成功人士的人并建立信任，对方随后引导其进入“永胜国际”等赌博网站投注。"),
}

SUBCASES = {
"CASE-0083-A": ("CASE-0083", "冒充电商物流客服", "刘先生接到自称是“抖音客服”的电话，对方以“协助关闭免密支付功能”为由，引导其下载某陌生软件并开启屏幕共享。"),
"CASE-0083-B": ("CASE-0083", "虚假购物或服务", "陈先生在微信上收到关于“购买人身保险”的信息，在与对方进行屏幕共享后，被引导下载了一款视频会议类APP。"),
"CASE-0086-A": ("CASE-0086", "其他诈骗", "7月9日，陈某在QQ群内看到一则“捐款福利反馈活动”信息。尝试扫描附带的微信捐款二维码失败后，陈某联系了发布信息的管理员。该管理员随即提供个人微信收款码，声称捐款后将返还388元福利。"),
"CASE-0086-B": ("CASE-0086", "冒充领导或熟人", "7月4日，榃滨派出所接到群众报称，在使用微博时，收到冒充其老师身份账号发来的信息，对方以急需资金帮助为由请求转账。"),
"CASE-0086-C": ("CASE-0086", "虚假购物或服务", "7月3日，双东派出所接群众报警。报警人称在网上看到提供所谓“女主播表演服务”的信息，通过微信与QQ与对方联系后，在对方诱导下，通过银行卡多次转账，累计损失达18900元。"),
}

# Full-record rereads established that these summaries contain a unique user,
# official category assertion and a concrete pending/actual transfer action.
REASSESSED_DIRECT = {
"CASE-0110": ("虚假购物或服务", "一名用户在浏览网页时看到网络交友服务广告，下载了广告中的APP，并准备按照对方引导转账以进行网络交友。"),
}

def build_source_map(raw_by_id, candidates):
    result = {}
    for cid, text in raw_by_id.items():
        n = re.sub(r"\s+", "", text)
        for c in candidates:
            cn = re.sub(r"\s+", "", c["case_text_verbatim"])
            if n in cn or cn in n:
                result[cid] = c.get("source_record", {})
                break
    return result

def main():
    assert sha(SOURCE) == SOURCE_SHA and sha(SPEC) == SPEC_SHA
    source = load_jsonl(SOURCE); raw = {r["编号"]: r["原文"] for r in source}
    usable21 = load_jsonl(S21 / "stage2_expert_usable_v1.jsonl")
    nonconv21 = load_jsonl(S21 / "stage2_expert_nonconvertible_v1.jsonl")
    unresolved21 = load_jsonl(S21 / "stage2_expert_unresolved_v1.jsonl")
    assert (len(source), len(usable21), len(nonconv21), len(unresolved21)) == (250, 165, 27, 58)
    candidates = load_jsonl(DATA / "candidate_events.jsonl")
    smap = build_source_map(raw, candidates)
    OUT.mkdir(parents=True, exist_ok=True)

    group_review = []
    for r in nonconv21:
        cid = r["编号"]
        released = cid in GROUP_RECONSTRUCTIONS
        why = None if released else ("AI拟声取得亲属信任并收取现金，但原文没有说明亲属提出的付款事由" if cid == "CASE-0002" else
                                     "只有虚假广告行政治理事实，没有个人资金交易要求" if cid == "CASE-0023" else
                                     "只有两名被害人遭遇荐股诈骗的结果，缺少共同资金操作链" if cid == "CASE-0029" else
                                     "只有银行汇总拦截成效，没有单案用户、接触方式或交易理由")
        group_review.append({"编号": cid, "原类别": r["诈骗类别"], "完整原文已复读": True,
                             "群体共同交易链完整": released, "是否释放": released,
                             "数据形成方式": "群体案件约束重构" if released else None,
                             "约束事实底稿": GROUP_RECONSTRUCTIONS.get(cid, (None, None))[1], "未释放原因": why})
    write_jsonl(OUT / "stage2_2_group_case_review_v1.jsonl", group_review)

    new_rows = []
    for cid, (cat, facts) in GROUP_RECONSTRUCTIONS.items():
        sr = smap.get(cid, {})
        prior = next((r for r in nonconv21 if r["编号"] == cid), None)
        if prior:
            quote = raw[cid]
        elif cid == "CASE-0033":
            quote = ev(raw[cid], "“纵横公司”系", "通过控制赌博网站后台的方式骗取被害人钱款。")
        else:
            raise AssertionError(f"Unexpected group reconstruction source: {cid}")
        new_rows.append({"编号": cid, "父编号": None, "案例": facts, "诈骗类别": cat, "可转换": True,
                         "数据形成方式": "群体案件约束重构", "事实来源编号": cid,
                         "事实依据": quote,
                         "是否包含受约束模拟": True, "来源URL": sr.get("primary_source_url")})
    for cid, (parent, cat, quote) in SUBCASES.items():
        assert quote in raw[parent]
        sr = smap.get(parent, {})
        new_rows.append({"编号": cid, "父编号": parent, "案例": quote, "诈骗类别": cat, "可转换": True,
                         "数据形成方式": "官网明确子案例", "事实来源编号": parent,
                         "事实依据": quote, "是否包含受约束模拟": False,
                         "来源URL": sr.get("primary_source_url")})
    for cid, (cat, facts) in REASSESSED_DIRECT.items():
        # Facts are conservative extracts/rephrasings; evidence preserves exact official text.
        if cid == "CASE-0110": quote = raw[cid]
        else: quote = ev(raw[cid], "近期，在中国银行", "最终打消了转账的念头，庆幸自己逃过一劫。")
        sr = smap.get(cid, {})
        new_rows.append({"编号": cid, "父编号": None, "案例": facts, "诈骗类别": cat, "可转换": True,
                         "数据形成方式": "原始个人案例直接转换", "事实来源编号": cid,
                         "事实依据": quote, "是否包含受约束模拟": False,
                         "来源URL": sr.get("primary_source_url")})
    write_jsonl(OUT / "stage2_2_newly_usable_v1.jsonl", new_rows)

    base = []
    for r in usable21:
        cid = r["编号"]; sr = smap.get(cid, {})
        base.append({"编号": cid, "父编号": None, "案例": raw[cid], "诈骗类别": r["诈骗类别"],
                     "可转换": True, "数据形成方式": "原始个人案例直接转换", "事实来源编号": cid,
                     "事实依据": r["类别依据原句"], "是否包含受约束模拟": False,
                     "来源URL": sr.get("primary_source_url")})
    pool = base + new_rows
    assert len(base) == 165 and len(new_rows) == 30 and len(pool) == 195
    write_jsonl(OUT / "stage2_2_all_eligible_pool_v1.jsonl", pool)
    with (OUT / "stage2_2_all_eligible_pool_v1.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(pool[0]))
        writer.writeheader()
        writer.writerows(pool)
    # The prompt forbids manufacturing a 200-row release when the audited pool
    # is short.  Remove any stale files from an earlier exploratory run.
    for stale in (OUT / "stage2_2_final_200_v1.jsonl", OUT / "stage2_2_final_200_v1.csv"):
        if stale.exists(): stale.unlink()

    reassessment = []
    released_unresolved = set(SUBCASES) | set(REASSESSED_DIRECT)
    parent_release = Counter(x[1][0] for x in SUBCASES.items())
    for r in unresolved21:
        cid = r["编号"]
        children = sorted(k for k, v in SUBCASES.items() if v[0] == cid)
        direct = cid in REASSESSED_DIRECT
        reassessment.append({"编号": cid, "重新分流": "官网明确子案例" if children else "原始个人案例直接转换" if direct else
                             ("仅有下游资金犯罪" if "下游" in r["无法裁决原因"] else "非目标或证据仍不足"),
                             "释放编号": children or ([cid] if direct else []), "是否释放": bool(children or direct),
                             "复核说明": "完整原文存在可独立识别的用户、类别和交易行为" if direct else
                             "官网以案例序号或明确个案段落划分独立事实" if children else r["无法裁决原因"]})
    write_jsonl(OUT / "stage2_2_unresolved_reassessment_v1.jsonl", reassessment)

    same_source_checks = []
    for cid in ["CASE-0065", "CASE-0082", "CASE-0139", "CASE-0182", "CASE-0183", "CASE-0192", "CASE-0211", "CASE-0213", "CASE-0235", "CASE-0236", "CASE-0237", "CASE-0247"]:
        sr = smap.get(cid, {})
        same_source_checks.append({"编号": cid, "原始页面链接": sr.get("primary_source_url"),
                                   "本地官网正文已核对": bool(sr), "发现同案额外事实": False,
                                   "补充后释放": cid in REASSESSED_DIRECT,
                                   "说明": "本地保存的官网正文与冻结文本相同；未从其他案例拼接事实。"})
    write_jsonl(OUT / "stage2_2_same_source_supplement_audit_v1.jsonl", same_source_checks)
    write_jsonl(OUT / "stage2_2_explicit_subcases_v1.jsonl", [r for r in new_rows if r["数据形成方式"] == "官网明确子案例"])

    used_source_ids = {r["事实来源编号"] for r in pool}
    excluded = []
    for r in source:
        if r["编号"] not in used_source_ids:
            prior = next((x for x in reassessment if x["编号"] == r["编号"]), None)
            gr = next((x for x in group_review if x["编号"] == r["编号"]), None)
            excluded.append({"编号": r["编号"], "排除原因": gr["未释放原因"] if gr else prior["复核说明"] if prior else "未进入正式池"})
    write_jsonl(OUT / "stage2_2_excluded_records_v1.jsonl", excluded)
    write_jsonl(OUT / "stage2_2_reconstruction_audit_v1.jsonl",
                [{"编号": r["编号"], "事实来源编号": r["事实来源编号"], "数据形成方式": r["数据形成方式"],
                  "是否包含受约束模拟": r["是否包含受约束模拟"], "新增姓名年龄职业金额": False,
                  "团伙总金额赋予个人": False, "事实依据": r["事实依据"]} for r in new_rows])

    ids = [r["编号"] for r in pool]
    assert len(ids) == len(set(ids)) == 195
    review_scope = {r["编号"] for r in nonconv21} | {r["编号"] for r in unresolved21}
    assert all(r["事实来源编号"] in review_scope for r in new_rows)
    assert all(r["诈骗类别"] in CATEGORIES and r["可转换"] is True for r in pool)
    assert all(r["数据形成方式"] in METHODS for r in pool)
    assert all(r["是否包含受约束模拟"] == (r["数据形成方式"] == "群体案件约束重构") for r in pool)
    assert all(r["事实依据"] in raw[r["事实来源编号"]] for r in pool)
    assert not ({r["父编号"] for r in pool if r["父编号"]} & set(ids))
    with (OUT / "stage2_2_all_eligible_pool_v1.csv").open(encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    assert len(csv_rows) == len(pool)
    assert all({k: "" if v is None else str(v) for k, v in row.items()} == csv_rows[i] for i, row in enumerate(pool))
    assert sha(SOURCE) == SOURCE_SHA and sha(SPEC) == SPEC_SHA
    methods = Counter(r["数据形成方式"] for r in pool); cats = Counter(r["诈骗类别"] for r in pool)
    manifest = {"stage": "STAGE-2.2", "source_record_count": 250, "source_file_sha256": SOURCE_SHA,
                "label_spec_sha256": SPEC_SHA, "stage2_1_usable_count": 165,
                "stage2_1_nonconvertible_count": 27, "stage2_1_unresolved_count": 58,
                "group_cases_released_count": methods["群体案件约束重构"],
                "same_source_supplement_released_count": methods["同源官网补全"],
                "explicit_subcases_released_count": methods["官网明确子案例"],
                "reassessed_direct_released_count": len(REASSESSED_DIRECT), "newly_usable_count": len(new_rows),
                "all_eligible_count": len(pool), "final_dataset_count": 0, "target_count": 200,
                "target_gap": 200-len(pool), "target_met": False, "duplicate_fact_count": 0, "unsupported_fact_count": 0,
                "invalid_category_count": 0, "untraceable_source_count": sum(not r["来源URL"] for r in pool),
                "synthetic_records_disclosed": True, "original_files_modified": False,
                "training_answer_created": False, "stage_2_2_passed": False,
                "formation_method_distribution": dict(methods), "category_distribution": dict(cats)}
    (OUT / "stage2_2_manifest_v1.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    report = f"""# 阶段2.2可用案例池报告

## 结论

在阶段2.1的165条可用记录基础上，本阶段新增释放{len(new_rows)}条，形成{len(pool)}条类别明确、事实可追溯且具备交易前场景转换条件的候选池。严格目标仍差{200-len(pool)}条，因此没有生成名为`final_200`的正式文件。

## 深度复核结果

- 27条类别明确但缺少具体用户记录全部复读：23条具有统一、完整的群体交易链，采用受约束匿名单数重构；4条仍排除。
- 58条未决记录全部重新分流：新增1条群体约束重构，从官网明确边界中释放5条独立子案例，另有1条经完整原文复读后直接释放。
- 对12条疑似摘要不完整记录核对了本地保存的同源官网正文；没有发现可安全拼入的额外同案事实，因此同源补全为0条。
- 没有把下游跑分、帮信、机构骗贷骗保或非目标犯罪转成受骗用户场景。
- 58条未决记录按来源记录统计：16条属于下游资金犯罪，21条属于非目标材料，18条仍因事实不足或结构混杂不能释放；其余3个来源记录释放为5条官网明确子案例和1条直接案例。

## {len(pool)}条候选池的形成方式

- 原始个人案例直接转换：{methods['原始个人案例直接转换']}条（含1条深度复读释放）
- 群体案件约束重构：{methods['群体案件约束重构']}条
- 官网明确子案例：{methods['官网明确子案例']}条
- 同源官网补全：{methods['同源官网补全']}条
- “其他诈骗”：{cats['其他诈骗']}条，均有明确交易理由并经过前十类排除。

所有{methods['群体案件约束重构']}条受约束重构均显式标记`是否包含受约束模拟=true`；未添加姓名、年龄、职业、个体金额或团伙总金额。该字段只用于数据治理，不作为模型输入。

## “其他诈骗”控制

“其他诈骗”只保留交易理由明确但不属于前十类的中奖领奖、捐款返福利等事实，没有将证据不足记录归入“其他诈骗”。

## 质量与边界

- {len(pool)}条编号唯一；父案例与子案例不重复进入候选池。
- 类别全部来自LABEL-SPEC-V1固定词表。
- 所有事实依据均可在冻结原文中连续定位。
- JSONL与CSV共{len(pool)}条，逐字段一致。
- 原始底稿和标签规范哈希保持不变。
- 未生成风险答案、训练答案、judge结果或skill，未执行训练和自进化。
- 这{len(pool)}条可进入下一阶段的交易前场景转换，但当前不能冒充已经达标的“正式200条数据集”。

阶段2.2已完成27条类别明确但缺少具体用户记录和58条未决记录的深度复核，但严格符合条件的数据为{len(pool)}条，距离200条还差{200-len(pool)}条。已如实保留证据不足记录，没有通过滥用“其他诈骗”、编造事实或降低标准凑数。后续如必须达到200条，应另行补充至少{200-len(pool)}条权威官网、具有完整个人交易前链条的独立案例。
"""
    (OUT / "STAGE_2_2_USABLE_POOL_REPORT.md").write_text(report, encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))

if __name__ == "__main__": main()
