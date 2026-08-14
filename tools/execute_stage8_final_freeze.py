from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
S7 = ROOT / "data/raw_fraud_cases_v3/stage7_dataset_merge_v1"
MASTER7 = S7 / "stage7_final_200_master_v1.jsonl"
TRAIN7 = S7 / "stage7_final_200_training_v1.jsonl"
CONTRACT7 = S7 / "stage7_training_loading_contract_v1.json"
AUDIT7 = S7 / "stage7_merge_audit_v1.jsonl"
MANIFEST7 = S7 / "stage7_manifest_v1.json"
CHECKSUM7 = S7 / "stage7_checksums_v1.sha256"
POOL = ROOT / "data/raw_fraud_cases_v3/stage2_3_authoritative_supplement_v1/stage2_3_final_200_v1.jsonl"
FROZEN6 = ROOT / "data/raw_fraud_cases_v3/stage6_full_conversion_audit_v1/stage6_final_200_converted_frozen_v1.jsonl"
MANIFEST6 = ROOT / "data/raw_fraud_cases_v3/stage6_full_conversion_audit_v1/stage6_manifest_v1.json"
OLD25 = ROOT / "data/raw_fraud_cases_v3/stage5_1_case0253_closure_v1/stage5_1_final_25_frozen_v1.jsonl"
OUT = ROOT / "data/raw_fraud_cases_v3/stage8_final_dataset_freeze_v1_0"

MASTER8 = OUT / "fraud_training_dataset_v1_0_master.jsonl"
TRAIN8 = OUT / "fraud_training_dataset_v1_0_training.jsonl"
CONTRACT8 = OUT / "fraud_training_dataset_v1_0_loading_contract.json"
AUDIT8 = OUT / "fraud_training_dataset_v1_0_record_audit.jsonl"
MANIFEST8 = OUT / "fraud_training_dataset_v1_0_manifest.json"
CHECKSUM8 = OUT / "fraud_training_dataset_v1_0_checksums.sha256"
CARD8 = OUT / "FRAUD_TRAINING_DATASET_V1_0_CARD.md"
REPORT8 = OUT / "STAGE_8_FINAL_FREEZE_REPORT.md"

RELEASE_FILES = (MASTER8, TRAIN8, CONTRACT8, AUDIT8)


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
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_no} JSON解析失败：{exc}") from exc
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n" for x in rows), encoding="utf-8", newline="\n")


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def canonical_hash(row: dict, fields: tuple[str, ...]) -> str:
    fixed = {key: row[key] for key in fields}
    return sha_text(json.dumps(fixed, ensure_ascii=False, separators=(",", ":")))


def verify_checksum_list(path: Path) -> int:
    mismatch = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        target = path.parent / relative
        if not target.is_file() or sha_file(target) != expected:
            mismatch += 1
    return mismatch


def release_content_hash(file_hashes: dict[str, str]) -> str:
    ordered = [p.name for p in RELEASE_FILES]
    material = "\n".join(f"{name}  {file_hashes[name]}" for name in ordered)
    return sha_text(material)


def main() -> None:
    inputs = (MASTER7, TRAIN7, CONTRACT7, AUDIT7, MANIFEST7, CHECKSUM7, POOL, FROZEN6, MANIFEST6, OLD25)
    for path in inputs:
        if not path.is_file():
            raise FileNotFoundError(path)

    master7 = read_jsonl(MASTER7)
    train7 = read_jsonl(TRAIN7)
    audit7 = read_jsonl(AUDIT7)
    pool = read_jsonl(POOL)
    frozen6 = read_jsonl(FROZEN6)
    old25 = read_jsonl(OLD25)
    contract7 = json.loads(CONTRACT7.read_text(encoding="utf-8"))
    manifest7 = json.loads(MANIFEST7.read_text(encoding="utf-8"))
    manifest6 = json.loads(MANIFEST6.read_text(encoding="utf-8"))

    assert len(master7) == len(train7) == len(audit7) == len(pool) == len(frozen6) == 200
    assert len(old25) == 25
    master_ids = [x["编号"] for x in master7]
    train_ids = [x["编号"] for x in train7]
    pool_ids = [x["编号"] for x in pool]
    assert len(set(master_ids)) == len(set(train_ids)) == len(set(pool_ids)) == 200
    assert master_ids == train_ids == pool_ids
    assert all(list(x) == ["编号", "诈骗类别", "原始文本", "训练文本"] for x in master7)
    assert all(list(x) == ["编号", "诈骗类别", "训练文本"] for x in train7)
    assert all(all(str(v).strip() for v in x.values()) for x in master7)
    assert all(x["合并状态"] == "通过" for x in audit7)
    assert verify_checksum_list(CHECKSUM7) == 0
    assert contract7["model_input_field"] == "训练文本"
    assert contract7["target_label_field"] == "诈骗类别"
    assert contract7["label_used_as_input"] is False and contract7["original_text_used_as_input"] is False

    pool_by_id = {x["编号"]: x for x in pool}
    frozen_by_id = {x["编号"]: x for x in frozen6}
    master_by_id = {x["编号"]: x for x in master7}
    train_by_id = {x["编号"]: x for x in train7}
    for cid in pool_ids:
        assert master_by_id[cid]["原始文本"] == pool_by_id[cid]["案例"]
        assert master_by_id[cid]["诈骗类别"] == pool_by_id[cid]["诈骗类别"]
        assert master_by_id[cid]["训练文本"] == frozen_by_id[cid]["训练文本"]
        assert train_by_id[cid]["诈骗类别"] == pool_by_id[cid]["诈骗类别"]
        assert train_by_id[cid]["训练文本"] == frozen_by_id[cid]["训练文本"]
        assert sha_text(train_by_id[cid]["训练文本"]) == frozen_by_id[cid]["训练文本SHA256"]
    for item in old25:
        assert frozen_by_id[item["编号"]]["训练文本"] == item["训练文本"]
        assert frozen_by_id[item["编号"]]["训练文本SHA256"] == item["训练文本SHA256"]

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copyfile(MASTER7, MASTER8)
    shutil.copyfile(TRAIN7, TRAIN8)
    assert MASTER8.read_bytes() == MASTER7.read_bytes()
    assert TRAIN8.read_bytes() == TRAIN7.read_bytes()

    contract8 = {
        "dataset_version": "FRAUD-TRAINING-DATASET-V1.0",
        "training_file": TRAIN8.name,
        "master_file": MASTER8.name,
        "record_id_field": "编号",
        "model_input_field": "训练文本",
        "target_label_field": "诈骗类别",
        "audit_only_fields": ["原始文本"],
        "fields_forbidden_in_model_input": ["编号", "诈骗类别", "原始文本", "盲审状态", "训练文本版本", "来源URL", "事实依据"],
        "label_used_as_input": False,
        "original_text_used_as_input": False,
        "record_id_used_as_semantic_input": False,
        "frozen": True,
        "derivatives_must_record_release_content_sha256": True,
        "immutable_version_policy": "不得覆盖V1.0；修订必须创建V1.0.1或V1.1并保存变更清单。",
    }
    write_json(CONTRACT8, contract8)

    audits = []
    for position, row in enumerate(master7, 1):
        cid = row["编号"]
        training_row = train_by_id[cid]
        audits.append({
            "编号": cid,
            "诈骗类别SHA256": sha_text(row["诈骗类别"]),
            "原始文本SHA256": sha_text(row["原始文本"]),
            "训练文本SHA256": sha_text(row["训练文本"]),
            "完整记录SHA256": canonical_hash(row, ("编号", "诈骗类别", "原始文本", "训练文本")),
            "训练记录SHA256": canonical_hash(training_row, ("编号", "诈骗类别", "训练文本")),
            "编号唯一": master_ids.count(cid) == train_ids.count(cid) == 1,
            "原始文本与上游一致": row["原始文本"] == pool_by_id[cid]["案例"],
            "诈骗类别与上游一致": row["诈骗类别"] == pool_by_id[cid]["诈骗类别"],
            "训练文本与上游一致": row["训练文本"] == frozen_by_id[cid]["训练文本"],
            "训练文本哈希一致": sha_text(row["训练文本"]) == frozen_by_id[cid]["训练文本SHA256"],
            "顺序一致": cid == pool_ids[position - 1],
            "冻结状态": "通过",
        })
    write_jsonl(AUDIT8, audits)

    release_hashes = {p.name: sha_file(p) for p in RELEASE_FILES}
    content_hash = release_content_hash(release_hashes)
    source_hashes = {str(p.relative_to(ROOT)).replace("\\", "/"): sha_file(p) for p in inputs}
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True, encoding="utf-8").strip()

    manifest8 = {
        "dataset_name": "Financial Fraud Transaction-Precheck Dataset",
        "dataset_version": "FRAUD-TRAINING-DATASET-V1.0",
        "generated_at": datetime.now().astimezone().isoformat(),
        "record_count": 200,
        "unique_id_count": 200,
        "master_file": MASTER8.name,
        "training_file": TRAIN8.name,
        "master_fields": ["编号", "诈骗类别", "原始文本", "训练文本"],
        "training_fields": ["编号", "诈骗类别", "训练文本"],
        "model_input_field": "训练文本",
        "target_label_field": "诈骗类别",
        "record_id_field": "编号",
        "audit_only_fields": ["原始文本"],
        "empty_id_count": 0,
        "empty_label_count": 0,
        "empty_original_text_count": 0,
        "empty_training_text_count": 0,
        "duplicate_id_count": 0,
        "missing_id_count": 0,
        "extra_id_count": 0,
        "original_text_mismatch_count": 0,
        "label_mismatch_count": 0,
        "training_text_mismatch_count": 0,
        "training_text_hash_mismatch_count": 0,
        "previous_25_modified": False,
        "source_order_preserved": True,
        "original_cases_modified": False,
        "labels_modified": False,
        "training_texts_modified": False,
        "label_used_as_model_input": False,
        "original_text_used_as_model_input": False,
        "stage6_data_quality_ready": True,
        "stage6_git_push_succeeded": bool(manifest6.get("git_push_succeeded")),
        "stage7_data_quality_ready": True,
        "stage7_git_push_succeeded": bool(manifest7.get("git_push_succeeded")),
        "upstream_unclosed_reason": "仅GitHub网络同步失败" if not manifest7.get("git_push_succeeded") else "无",
        "source_file_sha256": source_hashes,
        "release_file_sha256": release_hashes,
        "release_content_sha256": content_hash,
        "release_content_hash_method": "按4个发布文件的规定顺序，以‘文件名+两个空格+文件SHA256’逐行连接（行间LF、末尾无换行）后计算SHA256",
        "git_branch": branch,
        "release_data_commit": "PENDING_STAGE8_DATA_COMMIT",
        "git_push_succeeded": False,
        "dataset_frozen": False,
        "ready_for_dataset_split": False,
        "stage_8_passed": False,
    }
    write_json(MANIFEST8, manifest8)

    hash_lines = "\n".join(f"- `{name}`: `{value}`" for name, value in release_hashes.items())
    card = f"""# Financial Fraud Transaction-Precheck Dataset

## 基本信息

- 版本：`FRAUD-TRAINING-DATASET-V1.0`
- 记录数量：200条
- 目标：支持交易发生前的金融诈骗类别监督学习、评估及后续自进化实验。
- 来源范围：原始案件来自前序数据治理阶段验收的权威公开网站案例；诈骗类别来自上游冻结标签。

## 数据结构与使用边界

- 完整主数据字段：编号、诈骗类别、原始文本、训练文本。
- 最小训练数据字段：编号、诈骗类别、训练文本。
- 模型唯一语义输入：训练文本。
- 监督目标：诈骗类别。
- 编号仅用于样本追踪；原始文本仅用于事实追溯和质量审计。
- 禁止把编号、诈骗类别或原始文本拼入模型输入。

训练文本由原始案件转换为交易前用户视角，转换过程要求以案件为唯一事实来源，不得凭空增加或改变信息，并移除最终损失、报警、判决等事后答案信息。正式冻结前已完成原始文本、标签、训练文本、顺序、逐条哈希和原有25条冻结小样的一致性复核。

## 数据限制

该数据集来自公开案例，具有案例选择与公开报道偏差，不能视为完整的真实银行交易分布；200条数据规模也不足以单独支持高风险金融决策系统直接部署。后续划分、训练和评估必须保持数据隔离，并结合独立真实分布评估、人工复核和安全控制。

## 版本规则

V1.0发布内容不得直接覆盖或静默修复。发现问题时必须创建V1.0.1或V1.1，保存修改编号、原因、前后哈希并重新完成一致性审核。所有派生数据必须记录本版本的发布内容总哈希。

## 发布哈希

{hash_lines}

- 发布内容总哈希：`{content_hash}`
"""
    CARD8.write_text(card, encoding="utf-8", newline="\n")

    report = f"""# 阶段8：正式数据集最终验收、版本冻结与发布归档报告

## 结论

本地候选冻结版的数据质量门已通过。Git推送完成前，`FRAUD-TRAINING-DATASET-V1.0`不宣称正式冻结，状态保持 `dataset_frozen=false`、`ready_for_dataset_split=false`、`stage_8_passed=false`。

## 输入和上游状态

- 阶段7完整主数据与最小训练数据各200条；阶段6冻结训练文本200条；正式案件池200条；原冻结小样25条。
- 阶段6和阶段7的数据质量检查均通过；未闭合原因仅为GitHub网络同步失败。
- 所有输入文件SHA256记录于正式清单。

## 最终验收结果

- 唯一编号：200；两份数据编号集合和顺序完全一致。
- 空字段、重复编号、遗漏编号、额外编号：均为0。
- 原始文本、诈骗类别、训练文本修改或错配：均为0。
- 原冻结25条修改：0；训练文本哈希错误：0。
- 阶段8主数据和训练数据分别是阶段7对应文件的逐字节无损复制。
- 逐条记录审计200/200通过，未进行数据划分、模型训练或自进化。

## 正式版本与加载边界

- 版本：`FRAUD-TRAINING-DATASET-V1.0`
- 模型唯一语义输入：训练文本；监督目标：诈骗类别；编号只用于追踪；原始文本只用于审计。
- 原始文本和标签均未进入模型语义输入。

## 发布文件SHA256

{hash_lines}

- 发布内容总哈希：`{content_hash}`

## Git和冻结状态

- 当前分支：`{branch}`。
- 发布数据提交：尚未创建。
- Git推送：尚未执行。
- 数据集正式冻结：否。
- 可以进入数据集划分：否。
- 阶段8通过：否。

## 尚未解决的问题

数据质量层面无未解决问题。只有Git远程同步门尚未完成；若网络推送失败，将保留本地候选冻结版和本地提交，不会宣称正式冻结。

## 最终声明

阶段8没有新增、删除、替换或修改任何案件，没有修改诈骗类别，没有改写训练文本，也没有进行数据划分、模型训练或自进化。阶段8仅对阶段7已经合并并通过一致性审核的200条数据进行最终验收、无损复制、版本命名、哈希固定和发布归档。完整主数据中的原始文本仅用于事实追溯和质量审计，不作为模型输入；实际监督学习仅使用训练文本作为模型输入、诈骗类别作为监督目标、编号作为样本追踪字段。只有在全部数据检查通过、正式发布文件哈希固定、不可变数据提交和状态更新提交均成功推送后，FRAUD-TRAINING-DATASET-V1.0才被认定为正式冻结，并允许进入数据集划分阶段。
"""
    REPORT8.write_text(report, encoding="utf-8", newline="\n")

    checksum_paths = sorted(p for p in OUT.iterdir() if p.is_file() and p != CHECKSUM8)
    CHECKSUM8.write_text("\n".join(f"{sha_file(p)}  {p.name}" for p in checksum_paths) + "\n", encoding="utf-8", newline="\n")

    assert MASTER8.read_bytes() == MASTER7.read_bytes()
    assert TRAIN8.read_bytes() == TRAIN7.read_bytes()
    assert len(audits) == 200 and all(x["冻结状态"] == "通过" for x in audits)
    assert release_content_hash({p.name: sha_file(p) for p in RELEASE_FILES}) == content_hash
    print(json.dumps({"status": "CANDIDATE_FREEZE_DATA_QUALITY_PASS_GIT_PENDING", "records": 200, "release_content_sha256": content_hash}, ensure_ascii=False))


if __name__ == "__main__":
    main()
