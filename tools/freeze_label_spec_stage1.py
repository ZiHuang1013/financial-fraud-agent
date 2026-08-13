from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw_fraud_cases_v3"
STAGE1 = DATA / "label_spec_v1"
SPEC = STAGE1 / "LABEL_SPEC_V1.md"
MANIFEST = STAGE1 / "LABEL_SPEC_V1_MANIFEST.json"
REPORT = STAGE1 / "STAGE_1_ACCEPTANCE_REPORT.md"
STAGE0_MANIFEST = DATA / "raw_fraud_cases_250_frozen_v1_manifest.json"
STAGE0_FROZEN = DATA / "raw_fraud_cases_250_frozen_v1.jsonl"

VERSION = "LABEL-SPEC-V1"
CATEGORIES = [
    "刷单返利",
    "虚假投资理财",
    "虚假购物或服务",
    "冒充电商物流客服",
    "虚假贷款或征信",
    "冒充公检法或政府机关",
    "冒充领导或熟人",
    "婚恋交友",
    "网络游戏及虚拟物品交易",
    "机票退改签",
    "其他诈骗",
]
NONCONVERTIBLE_REASONS = [
    "缺少具体用户",
    "缺少交易理由",
    "缺少交易前互动",
    "仅有团伙或司法信息",
    "仅有下游资金犯罪",
    "机构受害场景不适用",
    "多案件边界不清",
    "其他客观原因",
]
ALLOWED_FIELDS = ["编号", "诈骗类别", "可转换", "类别依据原句", "不可转换原因"]
CONTENT_LABEL_FIELDS = ["诈骗类别"]
PROCESSING_STATUS_FIELDS = ["可转换"]
AUDIT_ONLY_FIELDS = ["类别依据原句", "不可转换原因"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numbered_items(text: str, heading: str) -> list[str]:
    match = re.search(
        rf"{re.escape(heading)}\n\n(?P<body>(?:\d+\. .+\n)+)", text
    )
    if not match:
        return []
    return [re.sub(r"^\d+\. ", "", line) for line in match.group("body").splitlines()]


def main() -> int:
    issues: list[str] = []
    for path in (SPEC, STAGE0_MANIFEST, STAGE0_FROZEN):
        if not path.exists():
            issues.append(f"必需文件不存在：{path.relative_to(ROOT).as_posix()}")
    if issues:
        print(json.dumps({"stage_1_passed": False, "issues": issues}, ensure_ascii=False, indent=2))
        return 2

    stage0_manifest = json.loads(STAGE0_MANIFEST.read_text(encoding="utf-8"))
    stage0_hash_before = sha256(STAGE0_FROZEN)
    if stage0_manifest.get("stage_0_passed") is not True:
        issues.append("阶段0清单未显示验收通过")
    if stage0_manifest.get("record_count") != 250:
        issues.append("阶段0冻结记录数不是250")
    if stage0_manifest.get("fields") != ["编号", "原文"]:
        issues.append("阶段0冻结字段不是仅有编号和原文")
    if stage0_manifest.get("frozen_file_sha256") != stage0_hash_before:
        issues.append("阶段0冻结文件当前哈希与阶段0清单不一致")

    spec_text = SPEC.read_text(encoding="utf-8")
    if VERSION not in spec_text:
        issues.append(f"规范缺少版本号{VERSION}")
    if "用户为什么准备进行当前这笔关键交易？" not in spec_text:
        issues.append("规范缺少统一的直接交易理由分类问题")
    if "只能输出一个主类别" not in spec_text:
        issues.append("规范缺少单一主类别约束")

    category_items = numbered_items(spec_text, "固定顺序和精确取值如下，禁止新建一级类别、使用近义词替换或用斜杠组合多个类别：")
    if category_items != CATEGORIES:
        issues.append(f"固定类别词表或顺序不正确：{category_items}")
    for index, category in enumerate(CATEGORIES, 1):
        if f"### 5.{index} {category}" not in spec_text:
            issues.append(f"缺少类别定义章节：{category}")

    reason_items = numbered_items(spec_text, "`可转换=false`时只能选择一个最直接的主原因：")
    if reason_items != NONCONVERTIBLE_REASONS:
        issues.append(f"不可转换原因词表或顺序不正确：{reason_items}")

    required_phrases = [
        "**纳入条件：**",
        "**排除条件：**",
        "明确的交易理由 + 至少一个具体交易前事实",
        "必须逐字、连续摘录自阶段0冻结原文",
        "不得静默修改",
        "没有对250条案件执行实际标注",
        "没有生成训练文本",
        "没有修改原始案件",
    ]
    for phrase in required_phrases:
        if phrase not in spec_text:
            issues.append(f"规范缺少必要约束：{phrase}")

    if len(re.findall(r"\*\*纳入条件：\*\*", spec_text)) != 11:
        issues.append("11个类别未全部给出纳入条件")
    if len(re.findall(r"\*\*排除条件：\*\*", spec_text)) != 11:
        issues.append("11个类别未全部给出排除条件")

    # Stage 1 must contain rules only, never case-level labels or training data.
    if re.search(r"CASE-\d{4}", spec_text):
        issues.append("规范中出现具体案件编号，疑似混入实际标注")
    data_outputs = [p.name for p in STAGE1.glob("*") if p.suffix.lower() in {".jsonl", ".csv", ".xlsx"}]
    if data_outputs:
        issues.append(f"阶段1目录出现案件级数据文件：{data_outputs}")

    stage0_hash_after = sha256(STAGE0_FROZEN)
    if stage0_hash_after != stage0_hash_before:
        issues.append("验收期间阶段0冻结文件发生变化")

    if issues:
        print(json.dumps({"stage_1_passed": False, "issues": issues}, ensure_ascii=False, indent=2))
        return 2

    spec_hash = sha256(SPEC)
    manifest = {
        "spec_version": VERSION,
        "status": "frozen",
        "frozen_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "authoritative_spec": SPEC.relative_to(ROOT).as_posix(),
        "spec_sha256": spec_hash,
        "stage_0_dataset_version": stage0_manifest.get("dataset_version"),
        "stage_0_record_count": stage0_manifest.get("record_count"),
        "stage_0_frozen_file_sha256": stage0_hash_after,
        "stage_0_original_data_modified": False,
        "allowed_annotation_fields": ALLOWED_FIELDS,
        "content_label_fields": CONTENT_LABEL_FIELDS,
        "processing_status_fields": PROCESSING_STATUS_FIELDS,
        "audit_only_fields": AUDIT_ONLY_FIELDS,
        "fraud_category_count": len(CATEGORIES),
        "fraud_categories": CATEGORIES,
        "nonconvertible_reason_count": len(NONCONVERTIBLE_REASONS),
        "nonconvertible_reasons": NONCONVERTIBLE_REASONS,
        "case_level_labels_created": False,
        "training_text_created": False,
        "data_conversion_executed": False,
        "stage_1_passed": True,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = f"""# 阶段1：最小标签体系与标注规则冻结验收报告

## 验收结论

**阶段1通过。**

## 前置条件

- 阶段0状态：通过
- 阶段0记录数：250
- 阶段0字段：仅“编号”“原文”
- 阶段0冻结JSONL SHA256：`{stage0_hash_after}`
- 阶段0冻结文件发生修改：否

## 规则验收

- 规范版本：`{VERSION}`
- 规范状态：冻结
- 正式内容标签：仅“诈骗类别”
- 数据处理状态：仅“可转换”（非训练标签）
- 审计字段：类别依据原句、不可转换原因（均不进入最终训练数据）
- 一级诈骗类别数：{len(CATEGORIES)}
- 分类轴：关键交易的直接理由
- 复合案件：只保留一个主类别
- 每类均有定义、纳入条件和排除条件：是
- 可转换最低标准：明确的交易理由 + 至少一个具体交易前事实
- 固定不可转换原因数：{len(NONCONVERTIBLE_REASONS)}
- 边界问题处理：停止强行标注并进入人工复核
- 风险等级、强度、难度等多余标签：未设计
- 对250条案件实际标注：未执行
- 用户视角训练文本：未生成
- 后续数据转换、训练或自进化：未执行

## 冻结成果

- 权威规范：`{SPEC.relative_to(ROOT).as_posix()}`
- 冻结清单：`{MANIFEST.relative_to(ROOT).as_posix()}`
- 规范SHA256：`{spec_hash}`

## 范围声明

阶段1只完成最小诈骗类别体系和标注规则的制定与冻结。没有对250条案件执行实际标注，没有生成训练文本，没有修改原始案件，也没有执行后续数据转换工作。
"""
    REPORT.write_text(report, encoding="utf-8")
    print(
        json.dumps(
            {
                "stage_1_passed": True,
                "spec_sha256": spec_hash,
                "stage_0_hash_unchanged": True,
                "outputs": [
                    SPEC.relative_to(ROOT).as_posix(),
                    MANIFEST.relative_to(ROOT).as_posix(),
                    REPORT.relative_to(ROOT).as_posix(),
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
