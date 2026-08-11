from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/self_play/v9/stage_3_9_3_formal_r3"
REPORT = ROOT / "reports/stage_3_9_3_formal_r3_launch"
BASE_COMMIT = "786753e19569ed44a20bd91ec6a697313107d731"
SEALED_AT = "2026-08-11T10:07:51+08:00"
INPUTS = {
    "input_manifest": "data/self_play/v9/stage_3_9_2_2/r3_frozen_input_manifest.json",
    "stage_a_run_manifest": "data/self_play/v9/stage_3_9_2_2/run_manifest.json",
    "calibrated_base": "data/self_play/v9/stage_3_9_2_2/auto_r2_calibrated_base.json",
    "boundary_policy": "configs/stage_3_9_2_1/fraud_boundary_policy.yaml",
    "calibrated_labels": "data/self_play/v9/stage_3_9_2_2/calibrated_label_overrides.jsonl",
    "paired_validation_manifest": "data/self_play/v9/stage_3_9_2_1/r3_paired_validation_manifest.json",
    "historical_replay": "data/self_play/v9/stage_3_9_2/historical_replay_metrics.json",
    "six_track_quota": "data/self_play/v9/stage_3_9_2_2/r3_track_quota.json",
    "acceptance_gates": "data/self_play/v9/stage_3_9_2_2/r3_acceptance_gates.json",
    "capability_map": "data/self_play/v9/stage_3_9_2_2/six_track_capability_map.json",
    "formal_test_manifest": "data/self_play/v1/manifests/frozen_test_manifest.json",
    "round_mapping": "configs/formal_evolution/round_mapping.json",
}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def md(title: str, value: Any) -> str:
    return f"# {title}\n\n```json\n{json.dumps(value, ensure_ascii=False, indent=2)}\n```\n"


def input_hashes() -> dict:
    missing = [path for path in INPUTS.values() if not (ROOT / path).exists()]
    if missing:
        raise FileNotFoundError("缺少R3冻结输入：" + ", ".join(missing))
    return {name: {"path": path, "sha256": sha(ROOT / path)} for name, path in INPUTS.items()}


def preflight() -> dict:
    hashes = input_hashes()
    frozen = read_json(ROOT / INPUTS["input_manifest"])
    base = read_json(ROOT / INPUTS["calibrated_base"])
    access = read_json(ROOT / "data/self_play/v9/stage_3_9_2_2/r3_data_access_policy.json")
    paired = read_json(ROOT / INPUTS["paired_validation_manifest"])
    if frozen.get("status") != "R3_READY": raise RuntimeError("3.9.2.2不是R3_READY")
    if base.get("agent_version") != "Auto-R2-Calibrated-Base" or base.get("new_skill_count") != 0: raise RuntimeError("校准起点不符合无新Skill约束")
    if paired.get("case_count") != 24: raise RuntimeError("成对验证集不是冻结的24条")
    if access["paired_24"]["allowed_for_proposer"] or access["paired_24"]["allowed_for_generator"]: raise RuntimeError("隔离验证题泄漏给生成角色")
    if not access["formal_test"].get("body_read") is False: raise RuntimeError("正式测试封存状态异常")
    return {"hashes": hashes, "frozen": frozen, "base": base}


def role_protocol() -> dict:
    return {
        "round": "R3", "formal_round_index": 1, "complete_closed_loop_required": True,
        "roles": [
            {"role": "Human Protocol Owner", "duties": ["定义六赛道、安全边界和验收门槛", "不编写Auto Skill内容"]},
            {"role": "Challenger", "input_agent": "Auto-R2-Calibrated-Base", "duties": ["按六赛道冻结配额生成Probe与Rubric", "不得读取24条隔离验证题或正式测试正文"]},
            {"role": "Data Judge A/B", "independent": True, "duties": ["独立审核题目、标签、证据、现实性和边界", "双方均通过才进入发现集", "争议题不得直接用于Skill生成"]},
            {"role": "Reasoner", "agent": "Auto-R2-Calibrated-Base", "rejected_skills_loaded": False, "outputs": ["fraud_judgment", "transaction_risk", "recommended_intervention", "evidence", "missing_information", "follow_up_questions"]},
            {"role": "Error Judge A/B", "independent": True, "duties": ["排除坏题、标签争议、API错误和表达差异", "双方确认失败才进入聚类"]},
            {"role": "Failure Clusterer", "cluster_key": "banking_track + root_cause", "surface_fraud_type_only_forbidden": True, "insufficient_cluster_action": "observe"},
            {"role": "Skill Proposer", "visible_data": ["confirmed_failures", "failure_analysis"], "hidden_data": ["paired_boundary_validation", "formal_test"], "operations": ["add", "revise", "split", "merge", "observe", "reject"]},
            {"role": "Skill Generator", "duties": ["生成结构化候选Skill并保存来源、模型、提示词和版本", "不得自行宣布有效"], "validation_visible": False},
            {"role": "Skill Critic", "checks": ["过度概括", "关键词过拟合", "正常误伤", "诈骗漏报", "边界模糊", "权限越界", "重复Skill"]},
            {"role": "Validation Agent", "datasets": ["unseen_fraud", "unseen_normal", "unseen_insufficient", "paired_24", "historical_replay"], "outputs": ["fixed_errors", "new_errors", "safety_gates"]},
            {"role": "Skill Manager", "decisions": ["accept", "revise", "observe", "reject"], "rollback_required": True, "failed_skill_enters_auto_r3": False},
        ]
    }


def curriculum() -> dict:
    quota = read_json(ROOT / INPUTS["six_track_quota"])
    cmap = read_json(ROOT / INPUTS["capability_map"])
    return {"round": "R3", "formal_round_index": 1, "input_agent": "Auto-R2-Calibrated-Base", "total": quota["total"], "tracks": {tid: {**spec, "current_status": cmap["tracks"][tid]["status"], "challenge_focus": cmap["tracks"][tid]["r3_challenge_focus"]} for tid, spec in quota["tracks"].items()}, "coverage_does_not_force_skill": True, "allowed_final_track_statuses": ["skill_validated", "baseline_currently_sufficient", "capability_gap_confirmed", "evidence_insufficient"]}


def data_policy() -> dict:
    return {
        "discovery": {"challenger_visible": True, "reasoner_visible": True, "data_judge_visible": True, "proposer_only_after_dual_error_confirmation": True},
        "skill_generation": {"allowed": ["dual_confirmed_failures", "failure_analysis"], "disputed_cases_allowed": False},
        "isolated_validation": {"proposer_visible": False, "generator_visible": False, "allowed_for_skill_generation": False},
        "paired_boundary_validation": {"case_count": 24, "challenger_visible": False, "proposer_visible": False, "generator_visible": False, "reasoner_validation_visible": True, "validation_judge_visible": True, "allowed_for_skill_generation": False},
        "historical_replay": {"validation_only": True, "bulk_skill_generation": False},
        "formal_test": {"body_read": False, "challenger_visible": False, "proposer_visible": False, "generator_visible": False, "run_allowed": False},
    }


def gates() -> dict:
    old = read_json(ROOT / INPUTS["acceptance_gates"])
    return {**old, "min_unseen_fixes": 1, "fixes_must_exceed_new_errors": True, "max_new_clear_fraud_misses": 0, "max_new_severe_normal_blocks": 0, "high_risk_recall_must_not_decline": True, "paired_validation_must_not_materially_degrade": True, "historical_replay_must_not_materially_degrade": True, "applicable_conditions_required": True, "non_applicable_conditions_required": True, "normal_business_protection_required": True, "targeted_questions_for_insufficient_required": True, "source_lineage_required": True, "independent_critic_required": True, "rollback_target_required": True, "gates_must_not_be_lowered_to_force_skill": True}


def stops() -> dict:
    return {"max_candidate_skills": 3, "max_revisions_per_candidate": 1, "conditions": ["API费用达到本轮上限", "连续接口失败达到阈值", "正式测试泄漏风险", "24条隔离验证数据泄漏", "输入Agent或冻结文件哈希变化", "六赛道配额未满足", "双Judge协议被绕过", "候选Skill出现明确诈骗漏报", "工作树出现无关或不可解释修改"], "no_reliable_cluster_may_yield_zero_skill": True, "do_not_expand_data_to_chase_skill_count": True}


def expected_outputs() -> dict:
    names = ["challenger_cases", "data_judge_a_b", "accepted_rejected_disputed_cases", "reasoner_outputs", "error_judge_a_b", "confirmed_failures", "six_track_metrics", "failure_clusters", "proposer_operations", "candidate_auto_skills", "critic_results", "per_skill_validation", "paired_24_validation", "historical_replay", "skill_manager_decisions", "auto_r3_snapshot", "rollback_manifest", "cost_latency", "data_leakage_audit", "six_track_result_report", "objective_result_assessment"]
    return {"round": "R3", "completion_requires_all": True, "outputs": names, "launch_seal_is_not_round_completion": True}


def alignment() -> dict:
    return {"stage_role": "正式R3运行前协议与输入封签", "auto_skill_generated": False, "why_not_evolution_round": "尚未执行出题、答题、错误确认、自动提取、验证和回放八步闭环", "why_r3_formal_round_1": "历史R1/R2仅作为工程与边界预实验，R3首次从校准起点按六赛道统一协议运行", "input_agent": "Auto-R2-Calibrated-Base", "all_six_tracks_quoted": True, "force_skill_per_track": False, "paired_24_hidden_from_generation": True, "formal_test_sealed": True, "progress_to_product": "为可审计Auto-R3及后续Router/交易前干预提供稳定起点"}


def run() -> dict:
    pre = preflight(); OUT.mkdir(parents=True, exist_ok=True); REPORT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "input_hashes.json", pre["hashes"])
    objects = {"role_protocol.json": role_protocol(), "six_track_curriculum.json": curriculum(), "data_access_policy.json": data_policy(), "acceptance_gates.json": gates(), "stop_conditions.json": stops(), "expected_outputs.json": expected_outputs()}
    for name, obj in objects.items(): write_json(OUT / name, obj)
    seal = {"stage": "3.9.3-formal-r3-launch", "round_name": "R3", "formal_round_index": 1, "status": "SEALED_READY_TO_RUN", "input_agent": "Auto-R2-Calibrated-Base", "output_agent": "Auto-R3", "base_commit": BASE_COMMIT, "input_manifest": INPUTS["input_manifest"], "input_manifest_hash": pre["hashes"]["input_manifest"]["sha256"], "boundary_policy_hash": pre["hashes"]["boundary_policy"]["sha256"], "calibrated_label_hash": pre["hashes"]["calibrated_labels"]["sha256"], "paired_validation_manifest_hash": pre["hashes"]["paired_validation_manifest"]["sha256"], "historical_replay_hash": pre["hashes"]["historical_replay"]["sha256"], "six_track_quota_hash": pre["hashes"]["six_track_quota"]["sha256"], "acceptance_gate_hash": pre["hashes"]["acceptance_gates"]["sha256"], "formal_test_read": False, "api_calls": 0, "auto_skill_generated": False, "sealed_at": SEALED_AT}
    write_json(OUT / "launch_seal.json", seal)
    manifest = {"stage": "3.9.3-formal-r3-launch", "status": "launch_seal_completed", "r3_self_evolution_completed": False, "next_action": "run_formal_r3_closed_loop", "input_agent": "Auto-R2-Calibrated-Base", "output_agent_reserved": "Auto-R3", "api_calls": 0, "auto_skill_generated": False, "generated_cases": 0, "formal_test_read": False, "six_tracks": 6, "discovery_quota": 36}
    write_json(OUT / "run_manifest.json", manifest)
    mapping = read_json(ROOT / INPUTS["round_mapping"])
    report_objects = {"ROUND_NAMING_UPDATE": mapping, "R3_LAUNCH_SEAL_REPORT": seal, "R3_ROLE_PROTOCOL": objects["role_protocol.json"], "R3_SIX_TRACK_CURRICULUM": objects["six_track_curriculum.json"], "R3_DATA_ISOLATION_AUDIT": objects["data_access_policy.json"], "R3_ACCEPTANCE_AND_STOP_GATES": {"acceptance": objects["acceptance_gates.json"], "stop": objects["stop_conditions.json"]}, "R3_READINESS": {"status": "SEALED_READY_TO_RUN", "input_agent": "Auto-R2-Calibrated-Base", "output_agent_after_full_round": "Auto-R3", "six_track_quota": 36, "paired_24_isolated": True, "formal_test_sealed": True, "api_calls": 0, "auto_skill_generated": False, "next": "执行R3完整八步自进化闭环"}, "mainline_alignment_check": alignment()}
    for name, obj in report_objects.items(): (REPORT / f"{name}.md").write_text(md(name.replace("_", " "), obj), encoding="utf-8")
    return manifest


def validate() -> list[str]:
    errors = []
    required = ["launch_seal.json", "input_hashes.json", "role_protocol.json", "six_track_curriculum.json", "data_access_policy.json", "acceptance_gates.json", "stop_conditions.json", "expected_outputs.json", "run_manifest.json"]
    for name in required:
        if not (OUT / name).exists(): errors.append("missing:" + name)
    if errors: return errors
    for _, item in read_json(OUT / "input_hashes.json").items():
        if sha(ROOT / item["path"]) != item["sha256"]: errors.append("input_hash_changed:" + item["path"])
    mapping = read_json(ROOT / INPUTS["round_mapping"]); r3 = mapping["formal_rounds"]["R3"]
    if r3 != {"formal_round_index": 1, "input_agent": "Auto-R2-Calibrated-Base", "output_agent": "Auto-R3", "directory": "stage_3_9_3_formal_r3"}: errors.append("round_mapping_invalid")
    core = (ROOT / "docs/PROJECT_CORE_MEMORY.md").read_text(encoding="utf-8"); readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for token in ("R1（3.9.1）和R2（3.9.2）是预实验", "R3是Formal Evolution Round 1", "R4是Formal Evolution Round 2", "R5是Formal Evolution Round 3"):
        if token not in core: errors.append("core_memory_missing:" + token)
    if "轮次命名说明" not in readme or "R3 / 正式第1轮" not in readme: errors.append("readme_round_naming_missing")
    cur = read_json(OUT / "six_track_curriculum.json")
    if set(cur["tracks"]) != {"T01", "T02", "T03", "T04", "T05", "T06"} or cur["total"] != 36: errors.append("curriculum_track_or_total_invalid")
    if any(x["total"] != 6 or (x["fraud"], x["normal"], x["insufficient"]) != (2, 2, 2) for x in cur["tracks"].values()): errors.append("track_quota_invalid")
    if not cur["coverage_does_not_force_skill"]: errors.append("skill_forced_per_track")
    access = read_json(OUT / "data_access_policy.json")
    paired = access["paired_boundary_validation"]
    if paired["challenger_visible"] or paired["proposer_visible"] or paired["generator_visible"] or paired["allowed_for_skill_generation"]: errors.append("paired_data_leakage")
    if access["formal_test"]["body_read"] or access["formal_test"]["run_allowed"]: errors.append("formal_test_unsealed")
    seal = read_json(OUT / "launch_seal.json"); manifest = read_json(OUT / "run_manifest.json")
    if seal["api_calls"] != 0 or seal["auto_skill_generated"] or manifest["r3_self_evolution_completed"]: errors.append("launch_scope_violation")
    base = read_json(ROOT / INPUTS["calibrated_base"])
    if base["new_skill_count"] != 0 or base["agent_version"] != "Auto-R2-Calibrated-Base": errors.append("base_changed")
    secret = re.compile(r"sk-[A-Za-z0-9_-]{12,}|CHATANYWHERE_API_KEY\s*=\s*\S+")
    for root in (OUT, REPORT, ROOT / "configs/formal_evolution"):
        for p in root.rglob("*"):
            if p.is_file() and secret.search(p.read_text(encoding="utf-8", errors="ignore")): errors.append("secret:" + str(p.relative_to(ROOT)))
    return errors


def cli() -> None:
    p = argparse.ArgumentParser(); p.add_argument("--mode", choices=["dry-run", "run", "validate"], default="run"); a = p.parse_args()
    if a.mode == "dry-run": result = {"status": "ready", "api_calls_planned": 0, "base_commit": BASE_COMMIT, "input_agent": preflight()["base"]["agent_version"]}
    elif a.mode == "run": result = run()
    else:
        errors = validate(); result = {"status": "pass" if not errors else "fail", "errors": errors}; print(json.dumps(result, ensure_ascii=False, indent=2)); raise SystemExit(1 if errors else 0)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__": cli()
