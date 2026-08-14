from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "data/raw_fraud_cases_v3/stage2_3_authoritative_supplement_v1/stage2_3_final_200_v1.jsonl"
FROZEN = ROOT / "data/raw_fraud_cases_v3/stage6_full_conversion_audit_v1/stage6_final_200_converted_frozen_v1.jsonl"
TRAIN6 = ROOT / "data/raw_fraud_cases_v3/stage6_full_conversion_audit_v1/stage6_final_200_training_v1.jsonl"
MANIFEST6 = ROOT / "data/raw_fraud_cases_v3/stage6_full_conversion_audit_v1/stage6_manifest_v1.json"
CHECKSUM6 = ROOT / "data/raw_fraud_cases_v3/stage6_full_conversion_audit_v1/stage6_checksums_v1.sha256"
OLD25 = ROOT / "data/raw_fraud_cases_v3/stage5_1_case0253_closure_v1/stage5_1_final_25_frozen_v1.jsonl"
OUT = ROOT / "data/raw_fraud_cases_v3/stage7_dataset_merge_v1"


def sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number} JSON解析失败：{exc}") from exc
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    text = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def canonical_record_hash(row: dict) -> str:
    fixed = {key: row[key] for key in ("编号", "诈骗类别", "原始文本", "训练文本")}
    return sha_text(json.dumps(fixed, ensure_ascii=False, separators=(",", ":")))


def verify_stage6_checksums() -> int:
    mismatches = 0
    base = CHECKSUM6.parent
    for line in CHECKSUM6.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        path = base / relative
        if not path.is_file() or sha_file(path) != expected:
            mismatches += 1
    return mismatches


def main() -> None:
    for path in (POOL, FROZEN, TRAIN6, MANIFEST6, CHECKSUM6, OLD25):
        if not path.is_file():
            raise FileNotFoundError(path)

    pool = read_jsonl(POOL)
    frozen = read_jsonl(FROZEN)
    train6 = read_jsonl(TRAIN6)
    old25 = read_jsonl(OLD25)
    manifest6 = json.loads(MANIFEST6.read_text(encoding="utf-8"))

    assert len(pool) == len(frozen) == len(train6) == 200
    assert len(old25) == 25
    pool_ids = [x["编号"] for x in pool]
    frozen_ids = [x["编号"] for x in frozen]
    train6_ids = [x["编号"] for x in train6]
    assert len(set(pool_ids)) == len(set(frozen_ids)) == len(set(train6_ids)) == 200
    assert set(pool_ids) == set(frozen_ids) == set(train6_ids)
    assert all(x.get("案例", "").strip() and x.get("诈骗类别", "").strip() for x in pool)
    assert all(x.get("训练文本", "").strip() and x.get("盲审状态") == "通过" for x in frozen)
    assert all(sha_text(x["训练文本"]) == x["训练文本SHA256"] for x in frozen)
    assert manifest6["final_200_count"] == 200 and manifest6["manual_review_count"] == 0 and manifest6["exclude_count"] == 0
    assert verify_stage6_checksums() == 0

    pool_by_id = {x["编号"]: x for x in pool}
    frozen_by_id = {x["编号"]: x for x in frozen}
    train6_by_id = {x["编号"]: x for x in train6}
    for cid in pool_ids:
        assert train6_by_id[cid]["诈骗类别"] == pool_by_id[cid]["诈骗类别"]
        assert train6_by_id[cid]["训练文本"] == frozen_by_id[cid]["训练文本"]
    for item in old25:
        assert frozen_by_id[item["编号"]]["训练文本"] == item["训练文本"]
        assert frozen_by_id[item["编号"]]["训练文本SHA256"] == item["训练文本SHA256"]

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    master = []
    training = []
    audit = []
    for case in pool:  # Preserve the authoritative pool order.
        cid = case["编号"]
        merged = {
            "编号": cid,
            "诈骗类别": case["诈骗类别"],
            "原始文本": case["案例"],
            "训练文本": frozen_by_id[cid]["训练文本"],
        }
        minimal = {"编号": cid, "诈骗类别": case["诈骗类别"], "训练文本": frozen_by_id[cid]["训练文本"]}
        master.append(merged)
        training.append(minimal)
        audit.append({
            "编号": cid,
            "原始文本SHA256": sha_text(merged["原始文本"]),
            "训练文本SHA256": sha_text(merged["训练文本"]),
            "诈骗类别SHA256": sha_text(merged["诈骗类别"]),
            "合并记录SHA256": canonical_record_hash(merged),
            "原始文本一致": merged["原始文本"] == case["案例"],
            "训练文本一致": merged["训练文本"] == frozen_by_id[cid]["训练文本"],
            "诈骗类别一致": merged["诈骗类别"] == case["诈骗类别"],
            "编号连接唯一": pool_ids.count(cid) == frozen_ids.count(cid) == 1,
            "合并状态": "通过",
        })

    contract = {
        "dataset_file": "stage7_final_200_training_v1.jsonl",
        "record_id_field": "编号",
        "model_input_field": "训练文本",
        "target_label_field": "诈骗类别",
        "audit_only_fields": ["原始文本"],
        "fields_forbidden_in_model_input": ["编号", "诈骗类别", "原始文本", "盲审状态", "训练文本版本", "来源URL", "事实依据"],
        "label_used_as_input": False,
        "original_text_used_as_input": False,
        "note": "训练加载器必须显式读取训练文本作为唯一语义输入，诈骗类别仅作为监督目标，编号仅用于追踪。",
    }
    write_jsonl(OUT / "stage7_final_200_master_v1.jsonl", master)
    write_jsonl(OUT / "stage7_final_200_training_v1.jsonl", training)
    write_jsonl(OUT / "stage7_merge_audit_v1.jsonl", audit)
    write_json(OUT / "stage7_training_loading_contract_v1.json", contract)

    assert len(master) == len(training) == len(audit) == 200
    assert [x["编号"] for x in master] == pool_ids
    assert all(list(x) == ["编号", "诈骗类别", "原始文本", "训练文本"] for x in master)
    assert all(list(x) == ["编号", "诈骗类别", "训练文本"] for x in training)
    assert all(x["合并状态"] == "通过" and x["原始文本一致"] and x["训练文本一致"] and x["诈骗类别一致"] and x["编号连接唯一"] for x in audit)

    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True, encoding="utf-8").strip()
    source_paths = (POOL, FROZEN, TRAIN6, MANIFEST6, CHECKSUM6, OLD25)
    source_hashes = {str(p.relative_to(ROOT)).replace("\\", "/"): sha_file(p) for p in source_paths}
    data_outputs = (
        OUT / "stage7_final_200_master_v1.jsonl",
        OUT / "stage7_final_200_training_v1.jsonl",
        OUT / "stage7_merge_audit_v1.jsonl",
        OUT / "stage7_training_loading_contract_v1.json",
    )
    output_hashes = {p.name: sha_file(p) for p in data_outputs}
    manifest = {
        "dataset_version": "STAGE-7-DATASET-MERGE-V1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "source_pool_count": 200,
        "source_frozen_training_count": 200,
        "source_pool_unique_id_count": 200,
        "source_training_unique_id_count": 200,
        "id_sets_consistent": True,
        "master_dataset_count": 200,
        "training_dataset_count": 200,
        "master_dataset_fields": ["编号", "诈骗类别", "原始文本", "训练文本"],
        "training_dataset_fields": ["编号", "诈骗类别", "训练文本"],
        "empty_original_text_count": 0,
        "empty_training_text_count": 0,
        "empty_label_count": 0,
        "duplicate_id_count": 0,
        "missing_join_count": 0,
        "extra_join_count": 0,
        "original_text_mismatch_count": 0,
        "training_text_mismatch_count": 0,
        "label_mismatch_count": 0,
        "training_text_hash_mismatch_count": 0,
        "previous_25_modified": False,
        "original_cases_modified": False,
        "labels_modified": False,
        "training_texts_modified": False,
        "label_used_to_generate_text": False,
        "original_text_used_as_model_input": False,
        "label_used_as_model_input": False,
        "stage6_data_quality_ready": True,
        "stage6_git_push_succeeded": bool(manifest6.get("git_push_succeeded")),
        "stage6_unclosed_reason": "仅GitHub网络同步失败" if not manifest6.get("git_push_succeeded") else "无",
        "source_file_sha256": source_hashes,
        "output_file_sha256": output_hashes,
        "git_branch": branch,
        "git_commit": "PENDING_STAGE7_COMMIT",
        "git_push_succeeded": False,
        "ready_for_dataset_split": False,
        "stage_7_passed": False,
    }
    write_json(OUT / "stage7_manifest_v1.json", manifest)

    report = f"""# 阶段7：确定性数据合并与正式数据集冻结报告

## 结论

阶段7的数据合并质量门已通过，Git同步完成前阶段整体仍保持未通过。正式200条案件与阶段6冻结200条训练文本仅以编号一对一连接，形成四字段完整主数据和三字段最小训练数据；没有修改任何上游内容。

## 输入与状态

- 正式案件池：200条；阶段6冻结训练文本：200条；两侧唯一编号：各200个；编号集合完全一致。
- 阶段6数据质量条件已满足；其清单中的未闭合原因仅为GitHub网络推送失败。
- 输入文件SHA256完整记录在 `stage7_manifest_v1.json`。

## 合并方法

编号是跨阶段冻结且唯一的稳定主键，因此只能使用编号连接。诈骗类别和文本内容既不保证唯一，也可能相似，禁止作为连接键或用于猜测匹配。

逐条从正式池原样读取“案例”和“诈骗类别”，将“案例”仅改名映射为“原始文本”；从阶段6冻结文件原样读取“训练文本”。输出顺序保持正式案件池原始顺序。

## 一致性结果

- 完整主数据：200条；字段为“编号、诈骗类别、原始文本、训练文本”。
- 最小训练数据：200条；字段为“编号、诈骗类别、训练文本”。
- 编号错配、重复、遗漏、额外连接、空字段：均为0。
- 原始文本、诈骗类别、训练文本修改或错配：均为0。
- 训练文本哈希错误：0；原冻结25条修改：0。
- 每条合并记录均保存原文、标签、训练文本和固定字段顺序记录哈希。

## 模型加载边界

- 唯一语义输入：`训练文本`。
- 监督目标：`诈骗类别`。
- 样本追踪：`编号`，不作为语义输入。
- `原始文本`只用于事实追溯和质量审计，不得进入模型输入。

## Git与下一阶段

当前分支：`{branch}`。本报告生成时尚未创建阶段7提交，因此阶段状态保持 `stage_7_passed=false`、`ready_for_dataset_split=false`。只有实际提交并成功推送后才更新为通过。

## 尚未解决的问题

数据合并层面无未解决问题。外部问题仅为此前GitHub网络连接失败；本阶段完成后将重新尝试推送。

## 最终执行声明

阶段7只使用编号作为唯一连接键，将正式案件池中的诈骗类别和原始文本，与阶段6审核通过的训练文本进行确定性合并。该阶段没有重新判断或修改诈骗类别，没有修改原始案件，没有改写训练文本，也没有利用标签反向影响训练文本。完整主数据集中的原始文本仅用于事实追溯和质量审计，不作为模型输入；实际监督学习仅使用训练文本作为模型输入、诈骗类别作为监督目标、编号作为样本追踪字段。只有在200条记录全部一一对应、所有内容逐字一致、文件校验通过并成功同步到Git后，阶段7才判定通过并进入数据集划分阶段。
"""
    (OUT / "STAGE_7_DATASET_MERGE_REPORT.md").write_text(report, encoding="utf-8", newline="\n")
    checksum_paths = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "stage7_checksums_v1.sha256")
    checksum_text = "\n".join(f"{sha_file(p)}  {p.name}" for p in checksum_paths) + "\n"
    (OUT / "stage7_checksums_v1.sha256").write_text(checksum_text, encoding="utf-8", newline="\n")
    print(json.dumps({"status": "DATA_QUALITY_PASS_GIT_PENDING", "master": 200, "training": 200, "audit": 200}, ensure_ascii=False))


if __name__ == "__main__":
    main()
