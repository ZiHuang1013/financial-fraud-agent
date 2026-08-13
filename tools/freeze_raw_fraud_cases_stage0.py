from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw_fraud_cases_v3"
SOURCE_JSONL = DATA / "fraud_cases_250_id_text.jsonl"
SOURCE_CSV = DATA / "fraud_cases_250_id_text.csv"
FROZEN = DATA / "raw_fraud_cases_250_frozen_v1.jsonl"
MANIFEST = DATA / "raw_fraud_cases_250_frozen_v1_manifest.json"
REPORT = DATA / "STAGE_0_ACCEPTANCE_REPORT.md"

EXPECTED_FIELDS = ["编号", "原文"]
EXPECTED_IDS = [f"CASE-{i:04d}" for i in range(1, 251)]
MOJIBAKE_MARKERS = ("锟斤拷", "ï¿½", "â€™", "â€œ", "â€", "æ¡ˆä¾‹", "ç¼–å·")
ERROR_MARKERS = ("404 Not Found", "Access Denied", "Internal Server Error", "页面不存在", "系统错误")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compact(text: str) -> str:
    return re.sub(r"\s+", "", text)


def load_jsonl(raw: bytes) -> tuple[list[dict], list[str]]:
    issues: list[str] = []
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        return [], [f"JSONL不是有效UTF-8：{exc}"]
    rows = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            issues.append(f"JSONL第{line_no}行为空白行")
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(f"JSONL第{line_no}行无法解析：{exc}")
            continue
        if not isinstance(value, dict):
            issues.append(f"JSONL第{line_no}行不是对象")
            continue
        rows.append(value)
    return rows, issues


def load_csv(raw: bytes) -> tuple[list[dict], list[str], list[str]]:
    issues: list[str] = []
    try:
        text = raw.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        return [], [f"CSV不是有效UTF-8：{exc}"], []
    try:
        reader = csv.DictReader(text.splitlines(keepends=True))
        rows = list(reader)
        fields = reader.fieldnames or []
    except csv.Error as exc:
        return [], [f"CSV无法解析：{exc}"], []
    if None in fields:
        issues.append("CSV表头包含空字段")
    for index, row in enumerate(rows, 2):
        if None in row:
            issues.append(f"CSV第{index}条出现表头之外的列")
    return rows, issues, fields


def duplicates(values: list[str]) -> list[str]:
    counts = Counter(values)
    return sorted(value for value, count in counts.items() if count > 1)


def main() -> int:
    issues: list[str] = []
    if not SOURCE_JSONL.exists():
        issues.append(f"输入文件不存在：{SOURCE_JSONL}")
    if not SOURCE_CSV.exists():
        issues.append(f"输入文件不存在：{SOURCE_CSV}")
    if issues:
        print(json.dumps({"stage_0_passed": False, "issues": issues}, ensure_ascii=False, indent=2))
        return 2

    jsonl_raw_before = SOURCE_JSONL.read_bytes()
    csv_raw_before = SOURCE_CSV.read_bytes()
    source_jsonl_hash = sha256_bytes(jsonl_raw_before)
    source_csv_hash = sha256_bytes(csv_raw_before)
    json_rows, json_issues = load_jsonl(jsonl_raw_before)
    csv_rows, csv_issues, csv_fields = load_csv(csv_raw_before)
    issues.extend(json_issues)
    issues.extend(csv_issues)

    if len(json_rows) != 250:
        issues.append(f"JSONL记录数应为250，实际为{len(json_rows)}")
    if len(csv_rows) != 250:
        issues.append(f"CSV记录数应为250，实际为{len(csv_rows)}")
    if csv_fields != EXPECTED_FIELDS:
        issues.append(f"CSV字段应为{EXPECTED_FIELDS}，实际为{csv_fields}")

    bad_field_rows = []
    for index, row in enumerate(json_rows, 1):
        if list(row.keys()) != EXPECTED_FIELDS:
            bad_field_rows.append({"row": index, "id": row.get("编号"), "fields": list(row.keys())})
    if bad_field_rows:
        issues.append(f"JSONL存在{len(bad_field_rows)}条字段不合格记录：{bad_field_rows[:10]}")

    json_ids = [row.get("编号") for row in json_rows]
    csv_ids = [row.get("编号") for row in csv_rows]
    duplicate_ids = duplicates([value for value in json_ids if isinstance(value, str)])
    missing_ids = sorted(set(EXPECTED_IDS) - set(json_ids))
    unexpected_ids = sorted(value for value in set(json_ids) - set(EXPECTED_IDS) if value is not None)
    format_errors = [value for value in json_ids if not isinstance(value, str) or not re.fullmatch(r"CASE-\d{4}", value)]
    order_ok = json_ids == EXPECTED_IDS
    if duplicate_ids:
        issues.append(f"JSONL存在重复编号：{duplicate_ids}")
    if missing_ids:
        issues.append(f"JSONL存在缺失编号：{missing_ids}")
    if unexpected_ids:
        issues.append(f"JSONL存在非预期编号：{unexpected_ids}")
    if format_errors:
        issues.append(f"JSONL存在格式错误编号：{format_errors}")
    if not order_ok:
        issues.append("JSONL编号顺序不是CASE-0001至CASE-0250")
    if csv_ids != EXPECTED_IDS:
        issues.append("CSV编号不完整、非连续或顺序错误")

    empty_ids = []
    short_or_title_only_ids = []
    mojibake_ids = []
    error_page_ids = []
    texts = []
    for row in json_rows:
        case_id = row.get("编号")
        text = row.get("原文")
        if not isinstance(text, str) or not compact(text):
            empty_ids.append(case_id)
            texts.append("")
            continue
        texts.append(text)
        if len(compact(text)) < 40:
            short_or_title_only_ids.append(case_id)
        if "\ufffd" in text or any(marker in text for marker in MOJIBAKE_MARKERS):
            mojibake_ids.append(case_id)
        if any(marker in text for marker in ERROR_MARKERS):
            error_page_ids.append(case_id)
    if empty_ids:
        issues.append(f"存在空原文：{empty_ids}")
    if short_or_title_only_ids:
        issues.append(f"存在疑似仅标题或过短原文：{short_or_title_only_ids}")
    if mojibake_ids:
        issues.append(f"存在明显乱码标记：{mojibake_ids}")
    if error_page_ids:
        issues.append(f"存在疑似错误页面文本：{error_page_ids}")

    exact_duplicate_groups = duplicates(texts)
    compact_duplicate_groups = duplicates([compact(text) for text in texts])
    if exact_duplicate_groups:
        duplicate_pairs = [[row["编号"] for row in json_rows if row.get("原文") == text] for text in exact_duplicate_groups]
        issues.append(f"存在原始字符串完全重复：{duplicate_pairs}")
    if compact_duplicate_groups:
        duplicate_pairs = [[row["编号"] for row in json_rows if compact(row.get("原文", "")) == text] for text in compact_duplicate_groups]
        issues.append(f"存在去空白后完全重复：{duplicate_pairs}")

    json_map = {row.get("编号"): row.get("原文") for row in json_rows}
    csv_map = {row.get("编号"): row.get("原文") for row in csv_rows}
    id_sets_equal = set(json_map) == set(csv_map)
    mismatched_ids = sorted(case_id for case_id in set(json_map) & set(csv_map) if json_map[case_id] != csv_map[case_id])
    jsonl_csv_consistent = id_sets_equal and not mismatched_ids and len(json_rows) == len(csv_rows)
    if not id_sets_equal:
        issues.append("JSONL与CSV编号集合不一致")
    if mismatched_ids:
        issues.append(f"JSONL与CSV原文不一致：{mismatched_ids}")

    # Re-read both inputs before writing to prove that the audit did not mutate them.
    source_unchanged_during_audit = (
        sha256_bytes(SOURCE_JSONL.read_bytes()) == source_jsonl_hash
        and sha256_bytes(SOURCE_CSV.read_bytes()) == source_csv_hash
    )
    if not source_unchanged_during_audit:
        issues.append("检查期间输入文件发生变化")

    passed = not issues
    if not passed:
        print(json.dumps({"stage_0_passed": False, "issues": issues}, ensure_ascii=False, indent=2))
        return 2

    # Byte-for-byte copy: no parsing/re-serialization and therefore no text changes.
    FROZEN.write_bytes(jsonl_raw_before)
    frozen_hash = sha256_bytes(FROZEN.read_bytes())
    if frozen_hash != source_jsonl_hash:
        FROZEN.unlink(missing_ok=True)
        print(json.dumps({"stage_0_passed": False, "issues": ["冻结文件哈希与原始JSONL不一致"]}, ensure_ascii=False, indent=2))
        return 2

    manifest = {
        "dataset_version": "RAW-FROZEN-V1",
        "frozen_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "record_count": len(json_rows),
        "fields": EXPECTED_FIELDS,
        "first_id": json_ids[0],
        "last_id": json_ids[-1],
        "empty_text_count": len(empty_ids),
        "duplicate_id_count": len(duplicate_ids),
        "missing_id_count": len(missing_ids),
        "exact_duplicate_text_count": len(compact_duplicate_groups),
        "jsonl_csv_consistent": jsonl_csv_consistent,
        "encoding": "UTF-8",
        "source_jsonl_sha256": source_jsonl_hash,
        "source_csv_sha256": source_csv_hash,
        "frozen_file_sha256": frozen_hash,
        "original_text_modified": False,
        "source_files_unchanged_during_audit": source_unchanged_during_audit,
        "stage_0_passed": True,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = f"""# 阶段0：原始案件数据验收与冻结报告

## 验收结论

**阶段0通过。**

## 检查结果

- JSONL记录数：{len(json_rows)}
- CSV记录数：{len(csv_rows)}
- 字段：编号、原文
- 编号完整、连续、唯一：是
- 首个编号：{json_ids[0]}
- 最后编号：{json_ids[-1]}
- 空文本数量：{len(empty_ids)}
- 疑似仅标题或过短文本数量：{len(short_or_title_only_ids)}
- 原始字符串完全重复组数：{len(exact_duplicate_groups)}
- 去除空白后完全重复组数：{len(compact_duplicate_groups)}
- JSONL与CSV逐编号原文一致：是
- 中文UTF-8解析正常：是
- 明显乱码记录数量：{len(mojibake_ids)}
- 疑似错误页面记录数量：{len(error_page_ids)}
- 检查期间输入文件发生修改：否
- 冻结副本与原始JSONL逐字节一致：是
- 需要人工处理的问题：无

## 冻结文件

- 冻结数据：`{FROZEN.relative_to(ROOT).as_posix()}`
- 冻结清单：`{MANIFEST.relative_to(ROOT).as_posix()}`
- 原始JSONL SHA256：`{source_jsonl_hash}`
- 原始CSV SHA256：`{source_csv_hash}`
- 冻结JSONL SHA256：`{frozen_hash}`

## 范围声明

阶段0仅完成原始数据检查、验收和冻结。没有打任何标签，没有生成训练文本，没有转换用户视角，没有修改任何案件原文，也没有执行阶段1或其他后续工作。
"""
    REPORT.write_text(report, encoding="utf-8")
    print(json.dumps({"stage_0_passed": True, "manifest": manifest, "outputs": [str(FROZEN), str(MANIFEST), str(REPORT)]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
