from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw_fraud_cases_v3"
SOURCE = DATA / "raw_fraud_cases_250_frozen_v1.jsonl"
SOURCE_MANIFEST = DATA / "raw_fraud_cases_250_frozen_v1_manifest.json"
SPEC = DATA / "label_spec_v1" / "LABEL_SPEC_V1.md"
SPEC_MANIFEST = DATA / "label_spec_v1" / "LABEL_SPEC_V1_MANIFEST.json"
OUT = DATA / "stage2_labels_v1"
RESOLVED_JSONL = OUT / "stage2_labels_resolved_v1.jsonl"
RESOLVED_CSV = OUT / "stage2_labels_resolved_v1.csv"
REVIEW_JSONL = OUT / "stage2_manual_review_v1.jsonl"
MANIFEST = OUT / "stage2_manifest_v1.json"
REPORT = OUT / "STAGE_2_ACCEPTANCE_REPORT.md"
FROZEN = OUT / "stage2_labels_250_frozen_v1.jsonl"
FROZEN_MANIFEST = OUT / "stage2_labels_250_frozen_v1_manifest.json"

EXPECTED_SOURCE_SHA = "935547815bd081742497670fac4c03f6b75a940747ac814412ed1a65d534cfcc"
EXPECTED_SPEC_SHA = "a3df0d84b4d2a4ef75464576292d2329c001bbcfefb00ee001ca2d5bf5a9e32a"
FIELDS = ["编号", "诈骗类别", "可转换", "类别依据原句", "不可转换原因"]
REVIEW_FIELDS = ["编号", "复核对象", "疑问原文", "候选诈骗类别", "候选可转换", "冲突说明", "需人工决定"]
CATEGORIES = [
    "刷单返利", "虚假投资理财", "虚假购物或服务", "冒充电商物流客服",
    "虚假贷款或征信", "冒充公检法或政府机关", "冒充领导或熟人",
    "婚恋交友", "网络游戏及虚拟物品交易", "机票退改签", "其他诈骗",
]
REASONS = [
    "缺少具体用户", "缺少交易理由", "缺少交易前互动", "仅有团伙或司法信息",
    "仅有下游资金犯罪", "机构受害场景不适用", "多案件边界不清", "其他客观原因",
]

CAT_PATTERNS = {
    "刷单返利": [r"刷单", r"做.{0,4}任务", r"任务单", r"点赞.{0,8}(佣金|返利|赚钱)", r"垫资.{0,6}(返利|佣金|任务)", r"充值.{0,8}(返利|返现|任务)"],
    "虚假投资理财": [r"投资理财", r"虚假投资", r"投资.{0,10}(股票|期货|外汇|虚拟币|项目|平台)", r"(炒股|荐股|股票|期货|外汇|虚拟货币|虚拟币).{0,12}(投资|充值|转账|入金|盈利|收益)", r"高息回报", r"高额回报"],
    "虚假购物或服务": [r"购买.{0,20}(商品|产品|保健品|药|课程|服务|设备|门票|收藏品)", r"付款购买", r"支付.{0,10}(代办费|培训费|学费|服务费|货款)", r"高价购买", r"购买在线课程", r"办理.{0,12}(业务|手续).{0,12}(费用|付款|转账)"],
    "冒充电商物流客服": [r"(自称|冒充).{0,12}(电商|平台|商家|物流|快递|抖音|微信|短视频).{0,8}客服", r"(平台|快递|物流).{0,12}(退款|理赔|取消|扣费|会员|关闭).{0,20}(转账|资金|操作|验证|贷款)"],
    "虚假贷款或征信": [r"(贷款|借款|放款|征信|信用记录|借贷账户|校园贷).{0,30}(保证金|会员费|解冻|验资|刷流水|清零|注销|修复|转账|缴纳|付款)", r"(保证金|会员费|解冻费).{0,15}(贷款|放款|提现)", r"消除.{0,8}(不良记录|征信)", r"影响.{0,6}征信"],
    "冒充公检法或政府机关": [r"(冒充|自称).{0,12}(公安|检察|法院|公检法|政府|财政部|监管机关|政府部门|国家机关|警察|民警)", r"(安全账户|资金核查|配合调查|取保候审保证金|政府补贴|扶贫资金).{0,25}(转账|缴纳|汇款|手续费|资金操作)"],
    "冒充领导或熟人": [r"(冒充|伪装成|假冒|盗用|伪装的|假).{0,12}(老板|领导|亲属|亲友|朋友|老师|同学|同事|客户|公司负责人)", r"(老板|领导|亲友|亲属|老师|同学|朋友).{0,25}(要求|请求|让|以).{0,18}(转账|代付|汇款|付款|借款|缴费|支付货款)"],
    "婚恋交友": [r"(网恋|恋爱|婚恋|男女朋友|恋人|交友对象).{0,30}(转账|付款|借款|周转|生病|礼物|关税|生活困难)", r"以.{0,8}(恋爱|婚恋|交友).{0,12}(索要|骗取).{0,8}(钱|财物|转账)"],
    "网络游戏及虚拟物品交易": [r"(游戏账号|游戏装备|游戏币|点卡|皮肤|虚拟道具|游戏卡片|游戏陪玩).{0,30}(购买|出售|交易|充值|付款|转账)", r"(购买|出售|交易).{0,15}(游戏账号|游戏装备|游戏币|点卡|皮肤|虚拟道具|游戏卡片)"],
    "机票退改签": [r"(航班|机票|航空).{0,15}(取消|延误|退票|改签|赔偿|退款).{0,30}(转账|资金|账户|操作|赔偿)", r"(退票|改签|航空赔偿).{0,20}(转账|资金|账户|操作)"],
}

TRANSACTION_WORDS = re.compile(r"转账|汇款|付款|支付|充值|垫付|缴纳|交付|取现|寄送现金|邮寄黄金|购买|借款|资金操作|银行卡|发红包|扫码")
SPECIFIC_USER = re.compile(r"(?:[\u4e00-\u9fffA-Z][某女士先生同学]|[A-Z][女士先生同学]|被害人[\u4e00-\u9fffA-Z]某|受害人[\u4e00-\u9fffA-Z]某|事主|报警人|公司财务[\u4e00-\u9fffA-Z]某)")
MULTI_CASE = re.compile(r"(?:案例[一二三四五六七八九十0-9]+).{0,20}(?:案例[一二三四五六七八九十0-9]+)", re.S)
DOWNSTREAM = re.compile(r"帮助信息网络犯罪活动|掩饰、隐瞒犯罪所得|跑分|洗钱团伙|提供银行卡|转移犯罪资金|取款车队|侵犯公民个人信息")
DOWNSTREAM_TITLE = re.compile(r"^(?:(?:案例|[一二三四五六七八九十]+、).{0,35})?(?:被告人.{0,20})?(?:帮助信息网络犯罪活动|掩饰、隐瞒犯罪所得|侵犯公民个人信息|行政公益诉讼)", re.S)
NON_FRAUD = re.compile(r"倒卖文物犯罪|盗窃案|毒品犯罪|非法集资.*机构受害")
BAD_EVIDENCE = re.compile(r"防骗|反诈中心提示|警方提示|提醒您|套路分析|凡是|切勿|谨防|警惕|高发诈骗类型|诈骗方式多种多样|反诈民警|民警.*拆解|警方.*宣传|案例概况|成功.*止损|成功.*挽回|^.{0,15}类(?:诈骗)?(?:案例)?(?:\d+起.*)?$|^案例[一二三四五六七八九十0-9.：: ]+$")
USER_CONTEXT = re.compile(r"(?:先生|女士|同学|阿姨|大爷|老人|学生|市民|居民|客户|事主|受害人|被害人|财务|员工).{0,80}(?:接到|收到|看到|浏览|添加|联系|信以为真|按照|准备|要求|转账|汇款|付款|支付|充值|购买|交付|邮寄|扫码|借款)|(?:报警称|报案称|反映称|求助称).{0,120}(?:转账|汇款|付款|支付|充值|购买|交付|邮寄|扫码|借款)", re.S)
INDIVIDUAL_USER_CONTEXT = re.compile(r"(?:[\u4e00-\u9fffA-Z][某女士先生同学阿姨大爷]|小[\u4e00-\u9fffA-Z]{1,3}|(?:一名|某位)(?:老人|学生|群众|客户|居民|用户|财务人员)|(?:客户|事主|受害人|被害人)[\u4e00-\u9fffA-Z]某).{0,180}(?:接到|收到|看到|浏览|添加|联系|信以为真|按照|准备|要求|转账|汇款|付款|支付|充值|购买|交付|邮寄|扫码|借款|提现|申请)", re.S)
DIRECT_REASON = re.compile(r"(?:以|称|告知|表示|承诺|许诺|要求|让|诱导|引导|为了|因|需要|需).{0,80}(?:转账|汇款|付款|支付|充值|垫付|缴纳|交付|取现|邮寄|购买|借款|资金操作|发红包|扫码)|(?:转账|汇款|付款|支付|充值|垫付|缴纳|交付|取现|邮寄|购买|借款|发红包|扫码).{0,80}(?:佣金|返利|投资|贷款|解冻|退款|理赔|货款|费用|保证金|服务|商品|游戏|机票|改签|征信|调查)", re.S)
FORCE_REVIEW_IDS = {
    "CASE-0001", "CASE-0011", "CASE-0018", "CASE-0026", "CASE-0034", "CASE-0040",
    "CASE-0043", "CASE-0056", "CASE-0059", "CASE-0064", "CASE-0065", "CASE-0067",
    "CASE-0069", "CASE-0070", "CASE-0071", "CASE-0072",
    "CASE-0074", "CASE-0076", "CASE-0082", "CASE-0097", "CASE-0107", "CASE-0119",
    "CASE-0088", "CASE-0103", "CASE-0121", "CASE-0124", "CASE-0136", "CASE-0140",
    "CASE-0147", "CASE-0148", "CASE-0149", "CASE-0161", "CASE-0163", "CASE-0169",
    "CASE-0171", "CASE-0176", "CASE-0177", "CASE-0189",
    "CASE-0190", "CASE-0192", "CASE-0193", "CASE-0196", "CASE-0197", "CASE-0200",
    "CASE-0201", "CASE-0202", "CASE-0204", "CASE-0209", "CASE-0215", "CASE-0227",
    "CASE-0228", "CASE-0233", "CASE-0239", "CASE-0240", "CASE-0242",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sentences(text: str) -> list[str]:
    parts = re.findall(r"[^。！？!?\n]+[。！？!?]?", text)
    return [part.strip() for part in parts if part.strip()]


def score_categories(text: str) -> dict[str, int]:
    scores: dict[str, int] = {}
    for category, patterns in CAT_PATTERNS.items():
        score = sum(1 for pattern in patterns if re.search(pattern, text, re.S))
        if score:
            scores[category] = score
    return scores


def choose_category(text: str, scores: dict[str, int]) -> tuple[str | None, list[str], str]:
    candidates = sorted(scores, key=lambda c: (-scores[c], CATEGORIES.index(c)))
    # Identity boundaries that are explicit in LABEL-SPEC-V1.
    if scores.get("冒充领导或熟人", 0) >= 1:
        return "冒充领导或熟人", candidates, "现实关系身份直接触发关键交易"
    # Direct-purpose boundaries frozen in LABEL-SPEC-V1.
    priority = ["机票退改签", "虚假贷款或征信", "刷单返利", "虚假投资理财", "网络游戏及虚拟物品交易"]
    for category in priority:
        if scores.get(category, 0) >= 1:
            return category, candidates, "按关键交易直接理由及固定复合边界确定"
    if scores.get("冒充公检法或政府机关", 0) >= 1 and TRANSACTION_WORDS.search(text):
        return "冒充公检法或政府机关", candidates, "官方身份与官方事项共同指向关键交易"
    if scores.get("冒充电商物流客服", 0) >= 1:
        return "冒充电商物流客服", candidates, "客服身份与平台业务理由共同指向关键交易"
    if scores.get("婚恋交友", 0) >= 1:
        return "婚恋交友", candidates, "关系内生活性索款直接触发关键交易"
    if scores.get("虚假购物或服务", 0) >= 1:
        return "虚假购物或服务", candidates, "商品或服务购买直接触发关键交易"
    return None, candidates, "现有原文无法按固定规则唯一确定前十类"


def choose_evidence(text: str, category: str) -> str | None:
    pats = CAT_PATTERNS[category]
    candidates: list[tuple[int, str]] = []
    for sentence in sentences(text):
        if len(sentence) < 12 or BAD_EVIDENCE.search(sentence):
            continue
        category_hit = any(re.search(p, sentence, re.S) for p in pats)
        purpose_hit = bool(TRANSACTION_WORDS.search(sentence))
        if category_hit and purpose_hit:
            direct_bonus = 0 if DIRECT_REASON.search(sentence) else 2000
            user_bonus = 0 if USER_CONTEXT.search(sentence) else 1000
            candidates.append((direct_bonus + user_bonus + len(sentence), sentence))
    if not candidates:
        for sentence in sentences(text):
            if not BAD_EVIDENCE.search(sentence) and any(re.search(p, sentence, re.S) for p in pats):
                direct_bonus = 0 if DIRECT_REASON.search(sentence) else 2000
                user_bonus = 0 if USER_CONTEXT.search(sentence) else 1000
                candidates.append((direct_bonus + user_bonus + len(sentence), sentence))
    return min(candidates, default=(0, None))[1]


def multiple_cases(text: str) -> bool:
    markers = re.findall(r"(?:^|\s)(?:真实案例\s*)?(?:0[1-9]\s*)?案例[一二三四五六七八九十0-9]+", text)
    return len(markers) >= 2 or bool(MULTI_CASE.search(text))


def process(row: dict) -> tuple[dict | None, dict | None]:
    case_id, text = row["编号"], row["原文"]
    scores = score_categories(text)
    category, candidates, rationale = choose_category(text, scores)

    if case_id in FORCE_REVIEW_IDS:
        return None, review(row, "二者", candidates, [], "第二轮语义反例审计发现类别依据或可转换条件不能由现有自动规则安全定案", "由真实人工回到完整冻结原文裁决，不得使用标题、统计或警方提示代替案件事实")

    if multiple_cases(text):
        return None, review(row, "二者", candidates, [], "同一记录包含多个案件，无法保证单一用户和关键交易边界", "确认是否应维持整条记录并选择唯一案件，或按阶段0治理规则另行处理")
    if DOWNSTREAM_TITLE.search(text):
        return None, review(row, "二者", candidates, [False], "原文主体为下游资金犯罪、个人信息犯罪或治理材料，不是具体受害用户交易场景", "确认该记录的诈骗类别；若无受害人直接交易理由则维持不可转换")
    if NON_FRAUD.search(text):
        return None, review(row, "二者", candidates, [], "原文主体不是个人用户交易前诈骗案件", "确认该记录是否误纳入诈骗案件底稿")
    if category is None:
        downstream_only = bool(DOWNSTREAM.search(text))
        detail = "原文主要是下游资金犯罪，未给出可分类的受害人交易理由" if downstream_only else rationale
        return None, review(row, "二者", candidates, [False] if downstream_only else [], detail, "依据冻结原文裁决诈骗类别与可转换状态")

    evidence = choose_evidence(text, category)
    if not evidence or evidence not in text:
        return None, review(row, "诈骗类别", candidates, [], "未找到同时支持直接交易理由且可原文精确匹配的依据句", "裁决类别并选取连续原文依据")
    if BAD_EVIDENCE.search(evidence) or not DIRECT_REASON.search(evidence):
        return None, review(row, "诈骗类别", candidates, [], "候选依据属于标题、提示、统计或未完整表达直接交易理由", "从案件事实中裁决类别并选取足以支持直接交易理由的连续原文")

    has_specific_user = bool(INDIVIDUAL_USER_CONTEXT.search(text))
    has_transaction = bool(TRANSACTION_WORDS.search(text))
    downstream_only = bool(DOWNSTREAM.search(text)) and not has_specific_user
    if downstream_only:
        convertible, reason = False, "仅有下游资金犯罪"
    elif not has_specific_user:
        convertible, reason = False, "缺少具体用户"
    elif not has_transaction:
        convertible, reason = False, "缺少交易前互动"
    else:
        convertible, reason = True, None

    # Other fraud is never automatically resolved under LABEL-SPEC-V1.
    if category == "其他诈骗":
        return None, review(row, "诈骗类别", [category], [convertible], "拟使用受约束兜底类别，必须真实人工复核", "确认前十类均不适用后再决定是否使用其他诈骗")

    return {
        "编号": case_id,
        "诈骗类别": category,
        "可转换": convertible,
        "类别依据原句": evidence,
        "不可转换原因": reason,
    }, None


def review(row: dict, target: str, categories: list[str], convertibles: list[bool], conflict: str, decision: str) -> dict:
    text = row["原文"]
    useful = []
    for sentence in sentences(text):
        if len(sentence) < 15 or BAD_EVIDENCE.search(sentence):
            continue
        relevance = 0
        if DIRECT_REASON.search(sentence):
            relevance += 4
        if TRANSACTION_WORDS.search(sentence):
            relevance += 2
        if USER_CONTEXT.search(sentence):
            relevance += 2
        if DOWNSTREAM.search(sentence) or NON_FRAUD.search(sentence):
            relevance += 2
        if any(any(re.search(pattern, sentence, re.S) for pattern in CAT_PATTERNS.get(cat, [])) for cat in categories):
            relevance += 2
        if relevance:
            useful.append((-relevance, len(sentence), sentence))
    excerpt = min(useful, default=(0, len(text), text[: min(350, len(text))]))[2]
    return {
        "编号": row["编号"],
        "复核对象": target,
        "疑问原文": excerpt,
        "候选诈骗类别": categories,
        "候选可转换": convertibles,
        "冲突说明": conflict,
        "需人工决定": decision,
    }


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def validate(source_rows: list[dict], resolved: list[dict], reviews: list[dict]) -> dict:
    source_map = {r["编号"]: r["原文"] for r in source_rows}
    resolved_ids = [r["编号"] for r in resolved]
    review_ids = [r["编号"] for r in reviews]
    all_ids = resolved_ids + review_ids
    invalid_categories = sum(r.get("诈骗类别") not in CATEGORIES for r in resolved)
    invalid_convertibles = sum(type(r.get("可转换")) is not bool for r in resolved)
    bad_evidence = sum(r.get("类别依据原句") not in source_map.get(r.get("编号"), "") for r in resolved)
    bad_reasons = sum(
        (r["可转换"] and r.get("不可转换原因") is not None)
        or (not r["可转换"] and r.get("不可转换原因") not in REASONS)
        for r in resolved
    )
    extra_fields = sum(set(r) != set(FIELDS) for r in resolved)
    invalid_review_fields = sum(list(r) != REVIEW_FIELDS for r in reviews)
    bad_review_excerpts = sum(r.get("疑问原文") not in source_map.get(r.get("编号"), "") for r in reviews)
    invalid_review_targets = sum(r.get("复核对象") not in {"诈骗类别", "可转换", "二者"} for r in reviews)
    invalid_review_candidates = sum(
        not isinstance(r.get("候选诈骗类别"), list)
        or any(category not in CATEGORIES for category in r.get("候选诈骗类别", []))
        or not isinstance(r.get("候选可转换"), list)
        or any(type(value) is not bool for value in r.get("候选可转换", []))
        for r in reviews
    )
    duplicate_ids = len(all_ids) - len(set(all_ids))
    missing_ids = len(set(source_map) - set(all_ids))
    overlap = len(set(resolved_ids) & set(review_ids))
    return {
        "resolved_and_review_union_count": len(set(all_ids)),
        "duplicate_id_count": duplicate_ids,
        "missing_id_count": missing_ids,
        "resolved_review_overlap_count": overlap,
        "invalid_category_count": invalid_categories,
        "invalid_convertible_value_count": invalid_convertibles,
        "evidence_not_found_in_source_count": bad_evidence,
        "invalid_nonconvertible_reason_count": bad_reasons,
        "extra_field_count": extra_fields,
        "invalid_manual_review_field_count": invalid_review_fields,
        "manual_review_excerpt_not_found_in_source_count": bad_review_excerpts,
        "invalid_manual_review_target_count": invalid_review_targets,
        "invalid_manual_review_candidate_count": invalid_review_candidates,
    }


def csv_matches_jsonl(resolved: list[dict]) -> bool:
    with RESOLVED_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        csv_rows = list(csv.DictReader(handle))
    normalized = []
    for row in csv_rows:
        normalized.append({
            "编号": row["编号"],
            "诈骗类别": row["诈骗类别"],
            "可转换": row["可转换"] == "true",
            "类别依据原句": row["类别依据原句"],
            "不可转换原因": row["不可转换原因"] or None,
        })
    return normalized == resolved


def main() -> int:
    source_hash_before, spec_hash_before = sha(SOURCE), sha(SPEC)
    if source_hash_before != EXPECTED_SOURCE_SHA or spec_hash_before != EXPECTED_SPEC_SHA:
        print(json.dumps({"stage_2_passed": False, "error": "冻结输入哈希不匹配"}, ensure_ascii=False))
        return 2
    source_manifest = json.loads(SOURCE_MANIFEST.read_text(encoding="utf-8"))
    spec_manifest = json.loads(SPEC_MANIFEST.read_text(encoding="utf-8"))
    if not source_manifest.get("stage_0_passed") or not spec_manifest.get("stage_1_passed"):
        print(json.dumps({"stage_2_passed": False, "error": "前置阶段未通过"}, ensure_ascii=False))
        return 2

    source_rows = [json.loads(line) for line in SOURCE.read_text(encoding="utf-8").splitlines()]
    if len(source_rows) != 250 or any(list(row) != ["编号", "原文"] for row in source_rows):
        print(json.dumps({"stage_2_passed": False, "error": "源数据数量或字段错误"}, ensure_ascii=False))
        return 2

    resolved, reviews = [], []
    for row in source_rows:
        result, review_row = process(row)
        (resolved if result else reviews).append(result or review_row)

    OUT.mkdir(parents=True, exist_ok=True)
    write_jsonl(RESOLVED_JSONL, resolved)
    write_jsonl(REVIEW_JSONL, reviews)
    with RESOLVED_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in resolved:
            csv_row = dict(row)
            csv_row["可转换"] = "true" if row["可转换"] else "false"
            csv_row["不可转换原因"] = row["不可转换原因"] or ""
            writer.writerow(csv_row)

    checks = validate(source_rows, resolved, reviews)
    jsonl_csv_consistent = csv_matches_jsonl(resolved)
    source_unchanged = sha(SOURCE) == source_hash_before and sha(SPEC) == spec_hash_before
    category_counts = Counter(row["诈骗类别"] for row in resolved)
    convertible_counts = Counter(str(row["可转换"]).lower() for row in resolved)
    reason_counts = Counter(row["不可转换原因"] for row in resolved if row["不可转换原因"])
    review_conflict_counts = Counter(row["冲突说明"] for row in reviews)
    sample_ids = [f"CASE-{i:04d}" for i in range(1, 251, 10)]
    sample_resolved = [case_id for case_id in sample_ids if case_id in {row["编号"] for row in resolved}]
    sample_review = [case_id for case_id in sample_ids if case_id in {row["编号"] for row in reviews}]
    complete = (
        len(resolved) == 250 and not reviews and source_unchanged
        and not any(checks.values()) and jsonl_csv_consistent
    )
    manifest = {
        "stage": "STAGE-2",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "execution_method": "conservative deterministic candidate extraction with semantic boundary review queue",
        "label_spec_version": "LABEL-SPEC-V1",
        "source_dataset_version": "RAW-FROZEN-V1",
        "source_record_count": len(source_rows),
        "source_file_sha256": source_hash_before,
        "label_spec_sha256": spec_hash_before,
        "systematic_calibration_sample_ids": sample_ids,
        "systematic_calibration_resolved_ids": sample_resolved,
        "systematic_calibration_manual_review_ids": sample_review,
        "resolved_count": len(resolved),
        "manual_review_count": len(reviews),
        **checks,
        "category_distribution_resolved_only": dict(category_counts),
        "convertible_distribution_resolved_only": dict(convertible_counts),
        "nonconvertible_reason_distribution_resolved_only": dict(reason_counts),
        "manual_review_conflict_distribution": dict(review_conflict_counts),
        "jsonl_csv_consistent": jsonl_csv_consistent,
        "source_files_modified": not source_unchanged,
        "case_level_training_text_created": False,
        "stage_2_final_frozen": complete,
        "stage_2_passed": complete,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if complete:
        shutil.copyfile(RESOLVED_JSONL, FROZEN)
        FROZEN_MANIFEST.write_text(json.dumps({
            "dataset_version": "STAGE2-LABELS-FROZEN-V1",
            "record_count": 250,
            "label_spec_version": "LABEL-SPEC-V1",
            "frozen_file_sha256": sha(FROZEN),
            "stage_2_passed": True,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        FROZEN.unlink(missing_ok=True)
        FROZEN_MANIFEST.unlink(missing_ok=True)

    category_lines = "\n".join(f"- {category}：{category_counts.get(category, 0)}" for category in CATEGORIES)
    reason_lines = "\n".join(f"- {reason}：{reason_counts.get(reason, 0)}" for reason in REASONS)
    review_lines = "\n".join(f"- {reason}：{count}" for reason, count in review_conflict_counts.most_common())
    status = "通过并冻结" if complete else "自动标注与审计分流完成，尚待真实人工复核"
    REPORT.write_text(f"""# 阶段2：基础标签标注验收报告

## 当前结论

**{status}。**

- 原始记录：{len(source_rows)}
- 已定案记录：{len(resolved)}
- 待人工复核：{len(reviews)}
- 两者互斥：{'是' if checks['resolved_review_overlap_count'] == 0 else '否'}
- 两者完整覆盖250个编号：{'是' if checks['resolved_and_review_union_count'] == 250 and checks['missing_id_count'] == 0 else '否'}
- 阶段2正式冻结：{'是' if complete else '否'}
- 允许进入阶段3：{'是' if complete else '否'}

## 输入与隔离

- 阶段0版本：`RAW-FROZEN-V1`
- 阶段0 SHA256：`{source_hash_before}`
- 阶段1版本：`LABEL-SPEC-V1`
- 阶段1 SHA256：`{spec_hash_before}`
- 阶段0原文或阶段1规范被修改：{'是' if not source_unchanged else '否'}
- 生成用户视角训练文本：否

## 已定案类别分布（不用于配平）

{category_lines}

## 已定案可转换分布

- true：{convertible_counts.get('true', 0)}
- false：{convertible_counts.get('false', 0)}

## 已定案不可转换原因分布

{reason_lines}

## 确定性校验

- 重复编号：{checks['duplicate_id_count']}
- 缺失编号：{checks['missing_id_count']}
- 无效类别：{checks['invalid_category_count']}
- 无效布尔值：{checks['invalid_convertible_value_count']}
- 证据无法在原文精确匹配：{checks['evidence_not_found_in_source_count']}
- 无效不可转换原因：{checks['invalid_nonconvertible_reason_count']}
- 多余字段：{checks['extra_field_count']}
- 人工复核字段错误：{checks['invalid_manual_review_field_count']}
- 人工复核疑问原文无法匹配：{checks['manual_review_excerpt_not_found_in_source_count']}
- 人工复核对象越界：{checks['invalid_manual_review_target_count']}
- 人工复核候选值越界：{checks['invalid_manual_review_candidate_count']}
- JSONL与CSV逐字段一致：{'是' if jsonl_csv_consistent else '否'}

## 人工复核说明

待复核记录主要包括：多案件混排、仅有下游资金犯罪、缺少具体用户交易理由、原文主体并非诈骗交易，以及按冻结词表只能考虑“其他诈骗”的边界案件。未将这些记录强行归类，也未冒充真实人工完成裁决。

### 固定25条小样

- 小样已定案：{len(sample_resolved)}条（{', '.join(sample_resolved) if sample_resolved else '无'}）
- 小样待复核：{len(sample_review)}条（{', '.join(sample_review) if sample_review else '无'}）

### 全量复核原因分布

{review_lines}

## 阶段声明

阶段2已完成基于冻结原文和LABEL-SPEC-V1的基础标注与审计分流，但仍有记录需要真实人工复核，因此尚未冻结250条正式标签表，尚未通过阶段2最终验收。没有生成训练文本，没有修改原始案件和标注规范，也没有执行后续阶段。
""", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
