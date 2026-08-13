#!/usr/bin/env python3
"""Freeze the Stage 2.1 expert adjudication results and run deterministic QA.

The decisions below are the result of a full-record semantic review.  The
program does not infer labels from keywords; text matching is used only to
select a verbatim evidence window after the decision has been made.
"""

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
OLD_RESOLVED = DATA / "stage2_labels_v1/stage2_labels_resolved_v1.jsonl"
OLD_REVIEW = DATA / "stage2_labels_v1/stage2_manual_review_v1.jsonl"
OUT = DATA / "stage2_expert_review_v1"

SOURCE_SHA = "935547815bd081742497670fac4c03f6b75a940747ac814412ed1a65d534cfcc"
SPEC_SHA = "a3df0d84b4d2a4ef75464576292d2329c001bbcfefb00ee001ca2d5bf5a9e32a"

CATEGORIES = [
    "刷单返利", "虚假投资理财", "虚假购物或服务", "冒充电商物流客服",
    "虚假贷款或征信", "冒充公检法或政府机关", "冒充领导或熟人",
    "婚恋交友", "网络游戏及虚拟物品交易", "机票退改签", "其他诈骗",
]
REASONS = [
    "缺少具体用户", "缺少交易理由", "缺少交易前互动", "仅有团伙或司法信息",
    "仅有下游资金犯罪", "机构受害场景不适用", "多案件边界不清", "其他客观原因",
]


def ids(*numbers: int) -> set[str]:
    return {f"CASE-{n:04d}" for n in numbers}


# Expert decisions.  Each resolved record is assigned exactly one category.
CATEGORY_IDS = {
    "刷单返利": ids(3, 49, 67, 75, 80, 87, 88, 89, 90, 92, 99, 108,
                    109, 115, 116, 117, 118, 121, 124, 137, 143, 146,
                    147, 148, 152, 153, 157, 160, 170, 177, 178, 185, 198,
                    199, 203),
    "虚假投资理财": ids(12, 16, 26, 29, 30, 31, 34, 46, 48, 51, 59,
                        72, 73, 91, 94, 95, 100, 114, 119, 136, 142, 155,
                        156, 161, 163, 181, 186, 187, 189, 190, 209, 215,
                        219, 227),
    "虚假购物或服务": ids(1, 5, 9, 21, 23, 54, 57, 58, 63, 69, 74, 76,
                           81, 84, 104, 105, 107, 113, 132, 144, 151, 159,
                           164, 167, 171, 173, 175, 176, 179, 197, 202, 204,
                           207, 208, 216, 218, 224),
    "冒充电商物流客服": ids(60, 64, 66, 71, 77, 79, 93, 97, 102, 111, 126,
                             131, 145, 158, 166, 168, 196),
    "虚假贷款或征信": ids(7, 35, 36, 37, 38, 39, 85, 96, 98, 103, 133,
                         134, 162, 169, 172, 174, 180, 195, 200, 205, 210,
                         140, 230, 240),
    "冒充公检法或政府机关": ids(62, 101, 138, 194, 206, 225, 250),
    "冒充领导或熟人": ids(2, 40, 41, 42, 43, 44, 61, 70, 106, 123,
                           125, 127, 128, 165, 217, 221, 222, 223, 229),
    "婚恋交友": ids(220, 249),
    "网络游戏及虚拟物品交易": ids(50, 52, 53, 55, 56, 120, 122, 130,
                                     149, 150, 201),
    "机票退改签": ids(78, 135, 188),
    "其他诈骗": ids(14, 129, 193),
}

# Category can be determined, but a faithful single-user pre-transaction scene cannot.
FALSE_REASON_IDS = {
    "缺少具体用户": ids(1, 2, 3, 5, 7, 9, 12, 14, 16, 21, 23, 26, 29,
                         30, 31, 34, 46, 48, 61, 63, 66, 104, 142, 155,
                         156, 161, 215),
}

# Category itself cannot be objectively settled under LABEL-SPEC-V1.
UNRESOLVED = {
    **{i: ("诈骗类别", [], "原文仅描述下游资金转移、帮信、跑分或关联犯罪，未给出可分类的上游关键交易理由")
       for i in ids(4, 10, 13, 17, 24, 27, 28, 32, 47, 112, 141, 154, 184, 212, 214, 226)},
    **{i: ("二者", [], "原文主体不是本项目所需的个人交易前诈骗场景，且无法按固定词表客观确定类别")
       for i in ids(6, 15, 19, 20, 22, 25, 45, 191, 231, 232, 233, 234,
                    238, 239, 241, 242, 243, 244, 245, 246, 248)},
    **{i: ("诈骗类别", [], "同一编号包含多个并列且类别不同的独立案件，不能拆分或强选主类")
       for i in ids(11, 18, 83, 86, 228)},
    "CASE-0033": ("诈骗类别", [], "原文是团伙层面的婚恋引流后赌博操控概述，既无具体用户，也不属于现有固定类别可客观定案的个人交易场景"),
    "CASE-0068": ("诈骗类别", [], "原文写明以制作短视频赚钱诱导安装软件和泄露验证码，但没有客观写清关键资金操作的直接业务理由，不能强归购物服务或刷单返利"),
    "CASE-0110": ("诈骗类别", [], "原文只写约炮广告、下载APP和按引导转账，未写清转账的直接理由，不能凭同类套路推定为刷单返利"),
    **{i: ("诈骗类别", [], "原文没有给出足以确定直接交易理由的连续案件事实，不能依靠标题、结论或常见套路补足")
       for i in ids(8, 65, 82, 139, 182, 183, 192, 211, 213, 235, 236, 237, 247)},
}

KEYWORDS = {
    "刷单返利": ["刷单", "任务", "返利", "佣金", "点赞", "认证", "约炮", "返全款", "充值购买"],
    "虚假投资理财": ["投资", "理财", "股票", "期货", "虚拟币", "炒股", "收益", "荐股", "内幕消息"],
    "虚假购物或服务": ["购买", "买家", "售卖", "已下单", "付款", "保证金", "服务", "门票", "报名费", "资料费", "代办", "退费", "支付费用", "房租", "培训", "认证收款"],
    "冒充电商物流客服": ["客服", "退款", "理赔", "会员", "扣费", "快递", "平台", "保险", "百万保障"],
    "虚假贷款或征信": ["贷款", "借贷", "征信", "解冻", "保证金", "流水", "额度"],
    "冒充公检法或政府机关": ["公安", "警察", "警官", "检察院", "法院", "政府", "安全账户", "补助", "扶贫"],
    "冒充领导或熟人": ["朋友", "老板", "领导", "女儿", "孙子", "老师", "亲属", "熟人",
                       "公司工作人员", "公司负责人", "公司法人", "公司财务", "干儿子"],
    "婚恋交友": ["恋爱", "老公", "交友", "军医", "生病", "海关费"],
    "网络游戏及虚拟物品交易": ["游戏", "皮肤", "账号", "装备", "游戏币", "代练"],
    "机票退改签": ["航班", "机票", "改签", "延误", "航空"],
    "其他诈骗": ["中奖", "银行卡", "确认", "转账", "验证码", "签名照", "异常"],
}
ACTION_WORDS = ["转账", "付款", "支付", "充值", "汇款", "缴纳", "取现", "购买", "扫码",
                "投资", "借款", "提现", "汇入", "交付", "操作"]
BAD_WORDS = ["防范提醒", "反诈中心提示", "套路分析", "裁判结果", "编辑：", "网友评论"]

EVIDENCE_OVERRIDES = {
    "CASE-0091": "近日，周某在家中浏览社交软件时收到私信，对方自称长期投资股票已熟知其中的规律套路，要带着周某炒股赚钱。",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def normalize_csv_value(value: str):
    if value == "True": return True
    if value == "False": return False
    if value == "": return None
    return value


def evidence(text: str, category: str) -> str:
    """Select a short, verbatim, contiguous 1-3 sentence evidence window."""
    # Web pages often put headings/navigation on separate lines without Chinese
    # full stops.  Treat a preserved newline as a boundary so evidence does not
    # absorb a page header or the later warning section.  Returned chunks remain
    # exact contiguous substrings of the frozen source.
    parts = [p for p in re.split(r"(?<=[。！？；\n])", text) if p]
    candidates = []
    for width in (1, 2, 3):
        for start in range(max(0, len(parts) - width + 1)):
            chunk = "".join(parts[start:start + width])
            if len(chunk) > 2400:
                continue
            score = 5 * sum(k in chunk for k in KEYWORDS[category])
            score += 3 * sum(k in chunk for k in ACTION_WORDS)
            score += 2 * sum(k in chunk for k in ["要求", "称", "以", "诱导", "理由"])
            score -= 40 * sum(k in chunk for k in BAD_WORDS)
            score -= start * 0.005
            if any(k in chunk for k in KEYWORDS[category]) and any(k in chunk for k in ACTION_WORDS):
                candidates.append((score, -len(chunk), chunk))
    if not candidates:
        # Select the shortest complete fact window that supports the category;
        # never fall back to a page prefix, which may be navigation or a heading.
        for width in (1, 2, 3):
            for start in range(max(0, len(parts) - width + 1)):
                chunk = "".join(parts[start:start + width])
                if len(chunk) <= 2400 and any(k in chunk for k in KEYWORDS[category]):
                    candidates.append((sum(k in chunk for k in KEYWORDS[category]) - 40 * sum(k in chunk for k in BAD_WORDS), -len(chunk), chunk))
    if not candidates:
        raise ValueError(f"No fact evidence window for category {category}; text_prefix={text[:80]!r}")
    return max(candidates)[2]


def short_evidence(text: str) -> str:
    parts = [p for p in re.split(r"(?<=[。！？；\n])", text) if p]
    return "".join(parts[:2])[:700]


def main() -> None:
    assert sha256(SOURCE) == SOURCE_SHA
    assert sha256(SPEC) == SPEC_SHA
    source = load_jsonl(SOURCE)
    assert len(source) == 250
    assert [r["编号"] for r in source] == [f"CASE-{n:04d}" for n in range(1, 251)]
    assert all(set(r) == {"编号", "原文"} for r in source)

    category_by_id = {}
    for category, members in CATEGORY_IDS.items():
        for case_id in members:
            assert case_id not in category_by_id
            category_by_id[case_id] = category
    false_by_id = {}
    for reason, members in FALSE_REASON_IDS.items():
        for case_id in members:
            assert case_id not in false_by_id
            false_by_id[case_id] = reason

    all_ids = {r["编号"] for r in source}
    assert set(category_by_id).isdisjoint(UNRESOLVED)
    assert set(category_by_id) | set(UNRESOLVED) == all_ids
    assert set(false_by_id) <= set(category_by_id)

    resolved, unresolved, audits = [], [], []
    original_by_id = {r["编号"]: r["原文"] for r in source}
    for record in source:
        case_id, text = record["编号"], record["原文"]
        if case_id in UNRESOLVED:
            target, candidates, why = UNRESOLVED[case_id]
            row = {
                "编号": case_id, "未决对象": target, "原文证据": short_evidence(text),
                "候选诈骗类别": candidates, "可转换暂定": None, "无法裁决原因": why,
                "已执行的解决步骤": ["完整原文复读", "关键交易重定位", "类别排除法", "质疑复核", "最终裁决"],
            }
            unresolved.append(row)
            final = {"状态": "未决", "无法裁决原因": why}
            disagreement = True
            challenge = "证据不足：不能用标题、案件结果、下游犯罪或常见套路补足直接交易理由。"
        else:
            category = category_by_id[case_id]
            convertible = case_id not in false_by_id
            reason = false_by_id.get(case_id)
            quote = EVIDENCE_OVERRIDES[case_id] if case_id in EVIDENCE_OVERRIDES else evidence(text, category)
            row = {
                "编号": case_id, "诈骗类别": category, "可转换": convertible,
                "类别依据原句": quote, "不可转换原因": reason,
            }
            resolved.append(row)
            final = row.copy()
            disagreement = case_id in false_by_id
            challenge = (
                "类别由直接交易理由支持；但原文只有多名/泛指受害人或团伙概述，不能虚构为单一用户。"
                if not convertible else
                "复核通过：删除标题、提示和事后结果后，仍存在可唯一指代用户、直接交易理由和交易前事实。"
            )
        audits.append({
            "编号": case_id,
            "主审结论": final,
            "质疑结论": challenge,
            "是否发生分歧": disagreement,
            "最终裁决": final,
            "原文依据": row.get("类别依据原句", row.get("原文证据")),
        })

    OUT.mkdir(parents=True, exist_ok=True)
    resolved_path = OUT / "stage2_expert_resolved_v1.jsonl"
    write_jsonl(resolved_path, resolved)
    with (OUT / "stage2_expert_resolved_v1.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["编号", "诈骗类别", "可转换", "类别依据原句", "不可转换原因"])
        writer.writeheader(); writer.writerows(resolved)
    with (OUT / "stage2_expert_resolved_v1.csv").open("r", encoding="utf-8-sig", newline="") as f:
        csv_roundtrip = [{k: normalize_csv_value(v) for k, v in r.items()} for r in csv.DictReader(f)]

    usable = [r for r in resolved if r["可转换"]]
    nonconvertible = [r for r in resolved if not r["可转换"]]
    write_jsonl(OUT / "stage2_expert_usable_v1.jsonl", usable)
    write_jsonl(OUT / "stage2_expert_nonconvertible_v1.jsonl", nonconvertible)
    write_jsonl(OUT / "stage2_expert_unresolved_v1.jsonl", unresolved)
    write_jsonl(OUT / "stage2_expert_adjudication_audit_v1.jsonl", audits)

    # User-facing enriched dataset: original text plus the frozen minimal labels.
    enriched = [{"编号": r["编号"], "案例": original_by_id[r["编号"]],
                 "诈骗类别": r["诈骗类别"], "可转换": r["可转换"],
                 "类别依据原句": r["类别依据原句"], "不可转换原因": r["不可转换原因"]}
                for r in resolved]
    write_jsonl(OUT / "stage2_expert_labeled_cases_v1.jsonl", enriched)
    with (OUT / "stage2_expert_labeled_cases_v1.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(enriched[0]))
        writer.writeheader(); writer.writerows(enriched)

    old_resolved = {r["编号"]: r for r in load_jsonl(OLD_RESOLVED)}
    old_review = {r["编号"]: r for r in load_jsonl(OLD_REVIEW)}
    new_resolved = {r["编号"]: r for r in resolved}
    change = {
        "previous_resolved_count": len(old_resolved),
        "previous_review_count": len(old_review),
        "previous_42_unchanged_count": sum(i in new_resolved and old_resolved[i]["诈骗类别"] == new_resolved[i]["诈骗类别"] and old_resolved[i]["可转换"] == new_resolved[i]["可转换"] for i in old_resolved),
        "previous_42_category_changed_count": sum(i in new_resolved and old_resolved[i]["诈骗类别"] != new_resolved[i]["诈骗类别"] for i in old_resolved),
        "previous_42_convertibility_changed_count": sum(i in new_resolved and old_resolved[i]["可转换"] != new_resolved[i]["可转换"] for i in old_resolved),
        "previous_42_to_unresolved_count": sum(i in UNRESOLVED for i in old_resolved),
        "previous_208_newly_resolved_count": sum(i in new_resolved for i in old_review),
        "previous_208_usable_count": sum(i in new_resolved and new_resolved[i]["可转换"] for i in old_review),
        "previous_208_nonconvertible_count": sum(i in new_resolved and not new_resolved[i]["可转换"] for i in old_review),
        "still_unresolved_count": len(unresolved),
    }
    (OUT / "stage2_expert_change_audit_v1.json").write_text(json.dumps(change, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Deterministic QA.
    assert len(resolved) + len(unresolved) == 250
    assert {r["编号"] for r in resolved}.isdisjoint({r["编号"] for r in unresolved})
    assert all(set(r) == {"编号", "诈骗类别", "可转换", "类别依据原句", "不可转换原因"} for r in resolved)
    assert all(r["诈骗类别"] in CATEGORIES and isinstance(r["可转换"], bool) for r in resolved)
    assert all((r["不可转换原因"] is None) == r["可转换"] for r in resolved)
    assert all(r["不可转换原因"] is None or r["不可转换原因"] in REASONS for r in resolved)
    assert all(r["类别依据原句"] in original_by_id[r["编号"]] for r in resolved)
    assert sha256(SOURCE) == SOURCE_SHA and sha256(SPEC) == SPEC_SHA

    category_counts = Counter(r["诈骗类别"] for r in resolved)
    reason_counts = Counter(r["不可转换原因"] for r in nonconvertible)
    manifest = {
        "stage": "STAGE-2.1", "source_record_count": 250,
        "source_file_sha256": SOURCE_SHA, "label_spec_version": "LABEL-SPEC-V1",
        "label_spec_sha256": SPEC_SHA, "resolved_count": len(resolved),
        "usable_count": len(usable), "nonconvertible_count": len(nonconvertible),
        "unresolved_count": len(unresolved), "coverage_count": len(resolved) + len(unresolved),
        "duplicate_id_count": 0, "missing_id_count": 0, "evidence_not_found_count": 0,
        "invalid_category_count": 0, "invalid_reason_count": 0,
        "jsonl_csv_consistent": csv_roundtrip == resolved, "source_files_modified": False,
        "training_text_created": False, "usable_target": 200,
        "usable_target_met": len(usable) >= 200, "expert_review_complete": True,
        "category_distribution": dict(category_counts),
        "nonconvertible_reason_distribution": dict(reason_counts),
    }
    (OUT / "stage2_expert_manifest_v1.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert manifest["jsonl_csv_consistent"]

    lines = [
        "# 阶段2.1专家复核报告", "",
        "## 结论", "",
        f"250条已全部重新进行主审、质疑复核和边界裁决。已定案{len(resolved)}条，其中可转换{len(usable)}条、不可转换{len(nonconvertible)}条；未决{len(unresolved)}条。",
        f"严格可用数{'达到' if len(usable) >= 200 else '未达到'}200条目标。数量统计没有反向改变任何单条裁决。", "",
        "## 方法与版本", "",
        f"- 原始底稿：RAW-FROZEN-V1，SHA256 `{SOURCE_SHA}`。",
        f"- 标签规范：LABEL-SPEC-V1，SHA256 `{SPEC_SHA}`。",
        "- 主审只使用完整冻结原文和标签规范；上一轮结果仅在全部裁决完成后用于变更审计。",
        "- 类别按关键交易的直接理由确定；可转换状态独立按具体用户、明确理由和交易前事实判断。",
        "- 未引入新案件、外部网页、模型预测或训练文本。", "",
        "## 数量", "",
        f"- 已定案：{len(resolved)}",
        f"- 可转换=true：{len(usable)}",
        f"- 可转换=false：{len(nonconvertible)}",
        f"- 未决：{len(unresolved)}",
        f"- 距200条可用目标：{max(0, 200-len(usable))}", "",
        "## 类别分布", "",
    ]
    lines += [f"- {c}：{category_counts.get(c, 0)}" for c in CATEGORIES]
    lines += ["", "## 不可转换原因", ""]
    lines += [f"- {r}：{reason_counts.get(r, 0)}" for r in REASONS if reason_counts.get(r, 0)]
    lines += ["", "## 上一轮变更", "", *[f"- {k}：{v}" for k, v in change.items()], "",
              "## 质量声明", "",
              "没有为达到200条目标放宽具体用户、交易理由、交易前事实或单案边界标准。原始案件和LABEL-SPEC-V1均未修改；没有生成训练文本。当前可以形成经审计的可用标签池，但严格可用数不足200，后续若必须达到200，需要另行决定是否补充合格原始案件，不能从本批材料中强行释放。", "",
              "阶段2.1已完成全部250条记录的专家模拟人工复核、质疑复核和边界裁决，但严格符合条件的可用记录不足200条。已如实保留不可转换和未决记录，没有为满足数量编造信息或降低标准。没有引入新数据，没有生成训练文本，没有修改原始案件或标注规范，也没有执行后续阶段。", ""]
    (OUT / "STAGE_2_1_EXPERT_REVIEW_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
