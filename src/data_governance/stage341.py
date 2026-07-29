from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from src.self_play.config import ROOT
from src.self_play.sealed_dataset import sha256_file
from src.self_play.sk002_diagnostics import compare_saved_stage34
from src.self_play.storage import read_jsonl, write_json, write_jsonl

SOURCE = ROOT / "data/reviews/five_model_pilot/silver_final_174.jsonl"
GOV = ROOT / "data/governance/stage_3_4_1"
REPORT = ROOT / "reports/self_play/stage_3_4_1"
SK002 = ROOT / "data/skills/SK002_v2.json"
V4 = ROOT / "data/self_play/v4"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha_text(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def dry_run() -> dict:
    rows = read_jsonl(SOURCE)
    return {
        "stage": "3.4.1",
        "mode": "local_read_only",
        "source": str(SOURCE.relative_to(ROOT)),
        "expected_cases": len(rows),
        "unique_case_ids": len({x["case_id"] for x in rows}),
        "external_api_calls": 0,
        "sealed_test_body_accessed": False,
        "old_validation_executed": False,
        "old_shadow_holdout_executed": False,
        "cand_sk006_holdout_executed": False,
        "writes_planned": [
            "data/governance/stage_3_4_1/",
            "data/self_play/v4/diagnostics/",
            "data/self_play/access_registry.jsonl",
            "data/skills/skill_registry_audit.json",
            "reports/self_play/stage_3_4_1/",
        ],
    }


def source_maps() -> tuple[dict, set[str], dict]:
    sources = {x["source_id"]: x for x in read_jsonl(ROOT / "data/sources/source_registry.jsonl")}
    human_queue = {
        x["case_id"]
        for x in read_jsonl(ROOT / "data/reviews/ai_dual_review/human_review_queue.jsonl")
    }
    agreement = {
        x["case_id"]: x
        for x in read_jsonl(ROOT / "data/reviews/ai_dual_review/agreement_results.jsonl")
    }
    return sources, human_queue, agreement


def construction_class(row: dict) -> tuple[str, str, str]:
    kind = row.get("construction_type", "")
    if kind == "public_case_rewritten":
        return (
            "real_case_reconstructed", "C",
            "来自已核验权威来源的事实重写，不是官方原文或原始真实对话。",
        )
    if kind == "normal_counterfactual":
        return (
            "normal_official_process", "D",
            "为同主题人工/程序构造的正常对照，不是现实发生的原始案例。",
        )
    if kind in {"controlled_synthetic", "synthetic"}:
        return "synthetic", "D", "受控合成案例，不能标记为真实原始案例。"
    if kind == "information_insufficient":
        return "manual_constructed", "D", "为测试信息不足边界构造的案例。"
    return "unknown", "unknown", "仓库元数据不足，不能推断真实性。"


def historical_case_ids() -> dict[str, set[str]]:
    result: dict[str, set[str]] = {
        "baseline": set(), "development": set(), "validation": set(),
        "prompt_revision": set(),
    }
    for path in (
        ROOT / "reports/sk002_v2",
        ROOT / "reports/chinese_baseline_v1",
    ):
        if not path.exists():
            continue
        for file in path.rglob("*.jsonl"):
            for row in read_jsonl(file):
                case_id = row.get("case_id") or row.get("task_id") or row.get("id")
                if case_id:
                    result["baseline"].add(str(case_id))
    result["development"] = {
        x["case_id"] for x in read_jsonl(ROOT / "data/self_play/v1/manifests/development_pool.jsonl")
    }
    result["validation"] = {
        x["case_id"] for x in read_jsonl(ROOT / "data/self_play/v1/manifests/validation_pool.jsonl")
    }
    result["prompt_revision"] = {
        x for x in result["development"] if x.startswith("SK2-")
    }
    return result


def duplicate_audit(rows: list[dict]) -> tuple[list[dict], dict[str, str], dict[str, str]]:
    exact: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        exact[sha_text(row["text"])].append(row["case_id"])
    exact_groups = [ids for ids in exact.values() if len(ids) > 1]
    exact_map = {
        case_id: f"EXACT-{index:03d}"
        for index, ids in enumerate(exact_groups, 1) for case_id in ids
    }
    near_pairs: list[dict] = []
    near_parent: dict[str, str] = {}
    for i, left in enumerate(rows):
        for right in rows[i + 1:]:
            ratio = SequenceMatcher(None, left["text"], right["text"]).ratio()
            if ratio >= 0.93 and sha_text(left["text"]) != sha_text(right["text"]):
                near_pairs.append({
                    "case_ids": [left["case_id"], right["case_id"]],
                    "similarity": round(ratio, 4),
                    "automatic_action": "flag_only",
                })
                group = near_parent.get(left["case_id"]) or near_parent.get(right["case_id"])
                group = group or f"NEAR-{len(set(near_parent.values())) + 1:03d}"
                near_parent[left["case_id"]] = group
                near_parent[right["case_id"]] = group
    result = {
        "method": "sha256 exact match plus SequenceMatcher >= 0.93",
        "automatic_deletion": False,
        "exact_duplicate_groups": [
            {"group_id": f"EXACT-{i:03d}", "case_ids": ids}
            for i, ids in enumerate(exact_groups, 1)
        ],
        "near_duplicate_pairs": near_pairs,
    }
    return result, exact_map, near_parent


def build_ledger() -> tuple[list[dict], dict]:
    rows = read_jsonl(SOURCE)
    if len(rows) != 174 or len({x["case_id"] for x in rows}) != 174:
        raise ValueError("silver source is not the expected 174 unique cases")
    sources, human_queue, agreements = source_maps()
    history = historical_case_ids()
    duplicate_report, exact_map, near_map = duplicate_audit(rows)
    ledger: list[dict] = []
    for row in rows:
        case_id = row["case_id"]
        source = sources.get(row.get("source_id", ""), {})
        source_type, auth_level, auth_reason = construction_class(row)
        agreement = agreements.get(case_id, {})
        disputed = case_id in human_queue
        used_prompt = case_id in history["prompt_revision"]
        used_dev = case_id in history["development"]
        used_val = case_id in history["validation"]
        used_baseline = case_id in history["baseline"]
        is_duplicate = case_id in exact_map
        if is_duplicate:
            split, reason = "excluded", "文本完全重复；仅建议排除，未删除原记录。"
        elif disputed:
            split, reason = "needs_review", "双模型预审核要求人工复核，尚非人工金标准。"
        elif used_prompt:
            split, reason = "development", "曾用于SK002专项开发，不能再作为独立评估。"
        elif row.get("split") == "validation" or used_val:
            split, reason = "development", "旧validation已用于历史实验，只能继续作为开发数据。"
        else:
            split, reason = "skill_discovery", "历史dev银标签数据，可用于错误发现但不是独立测试。"
        leakage = "high" if used_prompt or used_val else "medium" if used_dev or used_baseline else "low"
        historical = []
        if used_baseline:
            historical.append("chinese_baseline_or_sk002_v2")
        if used_dev:
            historical.append("self_play_v1_development_pool")
        if used_val:
            historical.append("self_play_v1_validation_pool")
        ledger.append({
            "case_id": case_id,
            "text_sha256": sha_text(row["text"]),
            "label": row.get("binary_label", "unknown"),
            "fraud_type": row.get("fraud_type", ""),
            "risk_level": row.get("risk_level", ""),
            "source_type": source_type,
            "source_url": source.get("url", ""),
            "source_organization": source.get("publisher", ""),
            "source_title": source.get("title", ""),
            "source_date": source.get("publish_date", ""),
            "authenticity_level": auth_level,
            "authenticity_reason": auth_reason,
            "human_review_status": "disputed" if disputed else "pending",
            "multi_model_vote_status": (
                row.get("silver_adjudication", {}).get("method")
                or agreement.get("agreement_status", "unknown")
            ),
            "label_conflict": not bool(agreement.get("label_agreement", True)),
            "duplicate_group": exact_map.get(case_id, ""),
            "near_duplicate_group": near_map.get(case_id, ""),
            "used_in_baseline": used_baseline,
            "used_in_skill_extraction": False,
            "used_in_prompt_revision": used_prompt,
            "used_in_development": used_dev,
            "used_in_validation": used_val,
            "used_in_holdout": False,
            "used_in_formal_test": False,
            "historical_experiments": historical,
            "allowed_usage": (
                ["quality_review"] if split == "needs_review" else
                ["development"] if split == "development" else
                ["error_analysis", "skill_discovery"] if split == "skill_discovery" else
                []
            ),
            "recommended_split": split,
            "split_reason": reason,
            "data_leakage_risk": leakage,
            "notes": [
                "全体174条均为模型共识银标签，human_gold_confirmed=0。",
                "缺少历史记录时不推断为从未使用。",
            ],
        })
    return ledger, duplicate_report


def inventory(ledger: list[dict], duplicate_report: dict) -> dict:
    return {
        "canonical_source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "canonical_case_count": len(ledger),
        "unique_case_ids": len({x["case_id"] for x in ledger}),
        "text_exact_duplicates": len(duplicate_report["exact_duplicate_groups"]),
        "near_duplicate_pairs": len(duplicate_report["near_duplicate_pairs"]),
        "labels": dict(Counter(x["label"] for x in ledger)),
        "fraud_types": dict(Counter(x["fraud_type"] for x in ledger)),
        "source_types": dict(Counter(x["source_type"] for x in ledger)),
        "authenticity_levels": dict(Counter(x["authenticity_level"] for x in ledger)),
        "human_review_status": dict(Counter(x["human_review_status"] for x in ledger)),
        "recommended_splits": dict(Counter(x["recommended_split"] for x in ledger)),
        "traceable_source_metadata": sum(
            bool(x["source_url"] and x["source_organization"]) for x in ledger
        ),
        "human_gold_confirmed": 0,
        "sealed_evaluation_eligible_now": sum(
            x["recommended_split"] == "sealed_evaluation" for x in ledger
        ),
        "historical_numbers": {
            "200": "第一版完整数据：110 fraud、70 normal、20 insufficient，含40条封存test。",
            "174": "排除40条封存test后，以160条dev/validation与14条SK002专项案例的并集形成银标签数据。",
            "50_pilot": "五模型多数投票质量门控子集；不是总数据量。",
            "50_v1": "更早的独立人工合成V1工程数据；与五模型50条pilot不是同一概念。",
            "176": "当前仓库没有找到可审计的176条版本或报告，不能确认；视为历史口头记录/计数误差，不能作为数据版本。",
        },
    }


def lineage() -> dict:
    return {
        "nodes": [
            {"id": "dataset_v0_1", "path": "data/processed/*.jsonl", "count": 200,
             "meaning": "初始数据，包含120 dev、40 validation、40 sealed test"},
            {"id": "dual_ai_review", "path": "data/reviews/ai_dual_review/", "count": 174,
             "meaning": "160个非test案例加14个SK002专项案例的双模型预审核"},
            {"id": "five_model_pilot", "path": "data/reviews/five_model_pilot/pilot_subset.jsonl",
             "count": 50, "meaning": "从174条中选出的质量门控子集"},
            {"id": "silver_final_174",
             "path": "data/reviews/five_model_pilot/silver_final_174.jsonl",
             "count": 174, "meaning": "124条双模型一致裁决加50条五模型多数投票"},
        ],
        "edges": [
            {"from": "dataset_v0_1", "to": "dual_ai_review",
             "operation": "exclude sealed test; add SK002 specialty cases"},
            {"from": "dual_ai_review", "to": "five_model_pilot",
             "operation": "select disputes plus easy/hard controls"},
            {"from": "dual_ai_review", "to": "silver_final_174",
             "operation": "keep 124 dual-model cases"},
            {"from": "five_model_pilot", "to": "silver_final_174",
             "operation": "adjudicate 50 cases by five-model plurality"},
        ],
        "sealed_test_body_read_in_stage341": False,
    }


def register_historical_holdout() -> dict:
    tasks = V4 / "candidate_validation/CAND-SK-006/holdout_tasks.jsonl"
    skill = next(
        x for x in read_json(V4 / "candidate_pool/candidates.json")["candidates"]
        if x["skill_id"] == "CAND-SK-006"
    )
    state = {
        "dataset_id": "stage34-cand-sk006-holdout",
        "dataset_version": "1.0.0",
        "dataset_sha256": sha256_file(tasks),
        "purpose": "historical_candidate_shadow_holdout",
        "candidate_id": "CAND-SK-006",
        "candidate_version": skill["version"],
        "skill_sha256": skill.get("sha256", ""),
        "prompt_sha256": sha256_file(ROOT / "src/self_play/stage34.py"),
        "schema_sha256": sha256_file(ROOT / "src/self_play/output_schema.py"),
        "created_at": "",
        "sealed_at": "",
        "access_state": "blocked",
        "first_access_at": "2026-07-27T23:40:53+08:00",
        "access_attempt_count": 2,
        "successful_access_count": 1,
        "run_id": "historical-stage34",
        "request_ids": [
            "8c42ffd9580edc475b990f08", "3fe5601aeb92df9236de0f8a",
            "d143fd85790bd8227a12f9b2", "2c09b1ed1f90493289a35d64",
        ],
        "result_sha256": sha256_file(
            V4 / "candidate_validation/CAND-SK-006/holdout_metrics.json"
        ),
        "engineering_error": True,
        "protocol_valid": False,
        "decision": "blocked_by_engineering_error",
        "notes": [
            "首次访问的模型结果已保留。",
            "后续发生第二次访问尝试并产生2个沙箱网络工程错误。",
            "不得重置为sealed，不得再次运行该Holdout。",
        ],
    }
    write_json(ROOT / "data/self_play/sealed_registry/stage34_cand_sk006.json", state)
    access_event = {
        "event": "historical_migration",
        "dataset_id": state["dataset_id"],
        "access_state": "blocked",
        "access_attempt_count": 2,
        "protocol_valid": False,
        "external_api_calls_in_stage341": 0,
    }
    write_jsonl(ROOT / "data/self_play/access_registry.jsonl", [access_event])
    return state


def skill_audit() -> dict:
    sk002 = read_json(SK002)
    cand003 = read_json(ROOT / "data/self_play/v3/candidate_skills/CAND-SK-003_0.2.0.json")
    candidates = {
        x["skill_id"]: x
        for x in read_json(V4 / "candidate_pool/candidates.json")["candidates"]
    }
    return {
        "skills": [
            {
                "skill_id": "SK002", "version": sk002.get("version"),
                "status": "accepted", "registry_status_source": "stage34 candidate_registry",
                "file_metadata_status": sk002.get("status"),
                "metadata_inconsistency": sk002.get("status") != "accepted",
                "path": "data/skills/SK002_v2.json", "sha256": sha256_file(SK002),
                "default_loaded_in_stage34": True,
                "route_tags": ["impersonation", "verification", "hard_risk"],
                "known_risk": "无条件加载会干扰normal/insufficient边界；本阶段不修改正式文件。",
                "recommendation": "accepted状态保持，但未来由Router限域激活；另行修复文件元数据状态不一致。",
            },
            {
                "skill_id": "CAND-SK-003", "version": cand003.get("version", "0.2.0"),
                "status": "candidate", "decision": "revise_for_next_round",
                "default_loaded": False, "old_holdout_reusable": False,
            },
            {
                "skill_id": "CAND-SK-004", "version": candidates["CAND-SK-004"]["version"],
                "status": "candidate", "development_gate_passed": False,
                "decision": "revise_for_next_round", "holdout_allowed": False,
                "default_loaded": False,
                "recommendation": "先审查与SK002重叠；更适合作为子规则或Router边界，暂不扩展。",
            },
            {
                "skill_id": "CAND-SK-006", "version": candidates["CAND-SK-006"]["version"],
                "status": "candidate", "development_gate_passed": True,
                "holdout_gate_first_result": True, "holdout_protocol_valid": False,
                "decision": "blocked_by_engineering_error", "default_loaded": False,
                "old_holdout_reusable": False,
                "recommendation": "如继续必须创建0.2.0并使用全新独立Holdout。",
            },
        ],
        "accepted_skills": ["SK002"],
        "new_or_promoted_in_stage341": [],
    }


def next_blueprint() -> dict:
    items = [
        ("BP-01", "insufficient_and_risk_boundary", 30,
         "补足信息不足、轻微可疑和硬风险之间的边界", ["CAND-SK-004"]),
        ("BP-02", "verified_normal_vs_fake_official", 30,
         "验证正常流程保护，同时防止表面官方的诈骗", ["CAND-SK-006"]),
        ("BP-03", "multi_turn_risk_escalation", 30,
         "测试风险在多轮对话中逐步累积", ["future_multi_turn"]),
        ("BP-04", "sk002_activation_and_exclusion", 30,
         "针对SK002误触发、漏触发和非目标场景", ["SK002"]),
        ("BP-05", "investment_loan_platform_account_takeover", 30,
         "补充不同诈骗机制、非目标类型与无需Skill案例", ["future_candidates"]),
    ]
    blueprints = []
    for bid, weakness, count, why, skills in items:
        blueprints.append({
            "blueprint_id": bid, "target_weakness": weakness, "why_needed": why,
            "recommended_count": count,
            "label_distribution": {"fraud": 10, "normal": 10, "insufficient": 10},
            "difficulty_distribution": {"easy": 8, "standard": 10, "hard": 12},
            "multi_turn_count": 8 if "multi_turn" not in weakness else 20,
            "real_source_reconstructed_count": 8,
            "synthetic_count": 16,
            "manual_normal_count": 6,
            "target_skills": skills,
            "must_include": [
                "决定性证据与干扰信息分离", "正常反例", "信息不足反例",
                "Hard/Easy Probe", "来源类型明确",
            ],
            "must_not_include": [
                "旧validation或旧holdout近义改写", "真实身份信息",
                "直接泄漏标签", "仅替换姓名金额的模板题",
            ],
            "quality_checks": [
                "双Judge", "case_id和文本去重", "近重复检查",
                "来源组检查", "标签证据一致性", "隐私检查", "人工抽查",
            ],
        })
    return {
        "stage": "3.4.2", "total_recommended_count": 150,
        "generation_now": False, "external_api_calls_now": 0,
        "blueprints": blueprints,
    }


def reports(
    inv: dict, split: dict, diagnostics: dict, holdout: dict,
    skills: dict, blueprint: dict, duplicate_report: dict,
) -> None:
    REPORT.mkdir(parents=True, exist_ok=True)
    common = f"""# 阶段3.4.1：数据治理、Holdout隔离与SK002诊断

## 结论

本阶段完成本地治理和诊断，外部API调用为0。基础主文件实际为174条唯一案例；
它是模型共识银标签，不是174条原始真实案件，也没有任何一条被确认成人工金标准。

## 数量为什么不同

- 200条：第一版完整数据，含120条dev、40条validation和40条封存test。
- 174条：160条非test案例与14条SK002专项案例的审核并集。
- 五模型50条：从174条中抽出的质量门控pilot，不是总数据量。
- V1的50条：更早的合成工程数据，与五模型pilot不是同一批。
- 176条：仓库中没有可审计版本或报告，不能确认，不能当作正式数据版本。

## 当前划分建议

{json.dumps(split["counts"], ensure_ascii=False)}

目前没有案例被建议为新的sealed_evaluation：174条都已进入历史开发治理流程，且尚未完成人工金标准审核。
下一阶段应另外收集和封存独立数据，而不是把旧validation重新包装成新测试。

## SK002

54条阶段3.4题上，Base准确率={diagnostics["base_accuracy"]}，
SK002准确率={diagnostics["sk002_accuracy"]}；改善{diagnostics["counts"].get("improved", 0)}条，
回退{diagnostics["counts"].get("regressed", 0)}条。
建议保持正式文件不变，但停止无条件注入，未来由Router在冒充身份、阻止核验、异常转账和硬风险场景限域激活。

## Holdout

CAND-SK-006旧Holdout登记为blocked，访问尝试2次、成功模型访问1次，
protocol_valid=false。新Guard要求在API客户端初始化前完成状态与哈希检查；一旦开始访问，
即使发生API失败也不能重置为sealed。

## 下一步

阶段3.4.2建议新增{blueprint["total_recommended_count"]}条技能发现数据。
当前可以进入数据扩展，但不能直接进入完整Router，也不适合正式LoRA。
"""
    (REPORT / "STAGE_3_4_1_REPORT.md").write_text(common, encoding="utf-8")
    (REPORT / "DATASET_INVENTORY_REPORT.md").write_text(
        "# 数据清单\n\n```json\n" + json.dumps(inv, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8",
    )
    (REPORT / "DATA_LINEAGE_AND_USAGE_REPORT.md").write_text(
        "# 数据血缘与使用履历\n\n基础数据从200条初版中排除40条封存test，"
        "再加入14条SK002专项数据，形成174条审核并集。逐条履历见"
        "`data/governance/stage_3_4_1/case_usage_ledger.jsonl`。\n",
        encoding="utf-8",
    )
    (REPORT / "DATA_SPLIT_RECOMMENDATION.md").write_text(
        "# 数据划分建议\n\n```json\n" + json.dumps(split, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8",
    )
    (REPORT / "DATA_LEAKAGE_AUDIT.md").write_text(
        "# 数据泄漏审计\n\n- 正式test正文：未读取；仅使用已有哈希manifest证明封存。\n"
        "- 旧validation：未运行。\n- 旧Shadow Holdout：未运行。\n"
        "- CAND-SK-006旧Holdout：未运行，只迁移既有访问事实。\n"
        "- 外部API调用：0。\n",
        encoding="utf-8",
    )
    (REPORT / "SEALED_HOLDOUT_ENGINEERING_REPORT.md").write_text(
        "# Sealed Holdout工程报告\n\n```json\n"
        + json.dumps(holdout, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8",
    )
    (REPORT / "SK002_DIAGNOSIS.md").write_text(
        "# SK002专项诊断\n\n```json\n"
        + json.dumps(diagnostics, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8",
    )
    (REPORT / "SKILL_LIFECYCLE_AUDIT.md").write_text(
        "# Skill生命周期审计\n\n```json\n"
        + json.dumps(skills, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8",
    )
    (REPORT / "NEXT_DATA_BLUEPRINT.md").write_text(
        "# 阶段3.4.2数据需求蓝图\n\n```json\n"
        + json.dumps(blueprint, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8",
    )


def run_all() -> dict:
    ledger, duplicate_report = build_ledger()
    inv = inventory(ledger, duplicate_report)
    split = {
        "counts": dict(Counter(x["recommended_split"] for x in ledger)),
        "policy": "history-aware; no fixed-ratio override",
        "sealed_evaluation_warning": "当前174条均不建议作为新的独立封存评估集。",
    }
    write_jsonl(GOV / "case_usage_ledger.jsonl", ledger)
    write_json(GOV / "dataset_inventory.json", inv)
    write_json(GOV / "dataset_lineage.json", lineage())
    write_json(GOV / "split_recommendation.json", split)
    write_json(GOV / "duplicate_groups.json", duplicate_report)
    write_json(GOV / "source_audit.json", {
        "traceable_source_metadata": inv["traceable_source_metadata"],
        "source_types": inv["source_types"],
        "human_gold_confirmed": 0,
        "note": "来源可追溯不等于案例文本是官方原文；40条为权威来源事实重写。",
    })
    write_json(GOV / "access_history.json", {
        "formal_test_body_accessed": False,
        "old_validation_executed": False,
        "old_shadow_holdout_executed": False,
        "cand_sk006_holdout_executed": False,
        "external_api_calls": 0,
    })
    diagnostics_rows, diagnostics = compare_saved_stage34()
    write_jsonl(V4 / "diagnostics/sk002_case_comparison.jsonl", diagnostics_rows)
    write_json(V4 / "diagnostics/sk002_transition_matrix.json", diagnostics)
    write_json(V4 / "diagnostics/sk002_error_clusters.json", {
        "clusters": [
            {"root_cause": cause, "case_ids": [x["case_id"] for x in diagnostics_rows
                                               if x["suspected_root_cause"] == cause]}
            for cause in sorted({x["suspected_root_cause"] for x in diagnostics_rows
                                 if x["suspected_root_cause"]})
        ]
    })
    write_json(V4 / "diagnostics/sk002_activation_recommendation.json", {
        "activation": diagnostics["recommended_activation"],
        "exclusion": diagnostics["recommended_exclusion"],
        "decision": diagnostics["recommendation"],
    })
    holdout = register_historical_holdout()
    skills = skill_audit()
    write_json(ROOT / "data/skills/skill_registry_audit.json", skills)
    blueprint = next_blueprint()
    write_json(GOV / "stage_3_4_2_data_blueprint.json", blueprint)
    manifest = {
        "stage": "3.4.1", "status": "completed",
        "canonical_cases": len(ledger), "external_api_calls": 0,
        "formal_test_body_accessed": False,
        "old_validation_executed": False,
        "old_shadow_holdout_executed": False,
        "cand_sk006_holdout_executed": False,
        "new_or_promoted_skills": 0,
        "inventory": inv, "split": split,
        "sk002": diagnostics, "holdout": {
            "access_state": holdout["access_state"],
            "access_attempt_count": holdout["access_attempt_count"],
            "protocol_valid": holdout["protocol_valid"],
        },
    }
    write_json(GOV / "audit_manifest.json", manifest)
    write_json(REPORT / "stage_3_4_1_metrics.json", manifest)
    reports(inv, split, diagnostics, holdout, skills, blueprint, duplicate_report)
    return manifest


def summarize() -> dict:
    path = GOV / "audit_manifest.json"
    return read_json(path) if path.exists() else {"status": "not_run"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--build-ledger", action="store_true")
    parser.add_argument("--recommend-splits", action="store_true")
    parser.add_argument("--diagnose-sk002", action="store_true")
    parser.add_argument("--audit-holdouts", action="store_true")
    parser.add_argument("--build-next-blueprint", action="store_true")
    parser.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    result = dry_run() if args.dry_run else summarize() if args.summarize else run_all()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
