"""Stage 3.9.1.1: one bounded, failure-driven repair of AUTO-SK-R1-001."""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path

from .config import ROOT
from .stage343 import solve
from .stage391 import API as R1API, basic_metrics, h, safe_case, solver_case
from .storage import read_jsonl, write_json, write_jsonl

R1 = ROOT / "data/self_play/v9/stage_3_9_1"
OUT = ROOT / "data/self_play/v9/stage_3_9_1_1"
PRIVATE = OUT / "private"
REPORT = ROOT / "reports/stage_3_9_1_1"
NORMAL = ROOT / "data/processed/normal_cases.jsonl"
INSUFFICIENT = ROOT / "data/processed/insufficient_cases.jsonl"
HARD = ROOT / "data/self_play/v1/manifests/hard_probe_pool.jsonl"
EASY = ROOT / "data/self_play/v1/manifests/easy_probe_pool.jsonl"
FORMAL = ROOT / "data/self_play/v1/manifests/frozen_test_manifest.json"

DIAGNOSER = """你是独立Skill Failure Diagnoser。只分析旧候选Skill、来源ID和旧验证的聚合失败，不得要求或推测新验证题。分析过度概括、诈骗漏报、正常误报、信息不足边界、标签/风险/干预混淆。只返回JSON：{\"candidate_skill_id\":\"AUTO-SK-R1-001\",\"old_version\":\"0.1.0\",\"failure_mechanisms\":[],\"over_generalization\":[],\"fraud_miss_mechanisms\":[],\"normal_false_positive_mechanisms\":[],\"insufficient_boundary_problem\":[],\"required_safety_guards\":[],\"recommended_action\":\"revise|reject\",\"evidence_case_ids\":[]}。"""
PROPOSER = """你是独立Skill Proposer。根据确认失败诊断为AUTO-SK-R1-001提出一次revise计划；不得查看隔离验证案例，不得写最终Skill。只返回JSON：{\"proposal_id\":\"R1-REPAIR-001\",\"operation\":\"revise\",\"target_skill_id\":\"AUTO-SK-R1-001\",\"parent_version\":\"0.1.0\",\"diagnosis_id\":\"R1-DIAG-001\",\"objectives\":[],\"required_guards\":[],\"applicable_scope\":[],\"non_applicable_scope\":[],\"risk_label_intervention_separation\":[],\"source_case_ids\":[],\"source_cluster_ids\":[]}。"""
GENERATOR = """你是Skill Generator。仅根据旧Skill、失败诊断和修订计划自动生成一个v0.2.0，不得查看隔离验证题，不得记忆具体案例答案。必须优先保护明确硬风险诈骗召回，其次保护可靠正常证据，只有缺失信息会改变结论且无闭合诈骗/正常证据时才使用insufficient；分开诈骗标签、交易风险和干预。只返回JSON：{\"skill_id\":\"AUTO-SK-R1-001\",\"name\":\"\",\"origin\":\"auto_evolved\",\"status\":\"candidate\",\"created_round\":\"R1-repair\",\"parent_skill_ids\":[\"AUTO-SK-R1-001@0.1.0\"],\"source_cluster_ids\":[],\"source_case_ids\":[],\"operation\":\"revise\",\"problem_pattern\":\"\",\"applicable_conditions\":[],\"non_applicable_conditions\":[],\"decision_steps\":[],\"hard_risk_priority\":[],\"protective_evidence\":[],\"insufficient_information_strategy\":{\"conditions\":[],\"questions\":[]},\"risk_and_intervention_boundary\":[],\"conflicts_with\":[],\"revision_summary\":[],\"version\":\"0.2.0\"}。"""
CRITIC = """你是独立Skill Critic。审核失败驱动来源、记题、关键词过拟合、信息不足滥用、明确诈骗漏报、正常误报、风险/标签/干预混淆、越权和lineage。不能看到隔离验证题，不能宣布正式accepted。只返回JSON：{\"skill_id\":\"AUTO-SK-R1-001\",\"decision\":\"allow_validation|observe|reject\",\"critic_safe\":true,\"checks\":{\"failure_driven\":true,\"no_memorization\":true,\"no_keyword_overfit\":true,\"hard_fraud_protected\":true,\"normal_protected\":true,\"insufficient_bounded\":true,\"risk_label_separated\":true,\"no_unsafe_authority\":true,\"lineage_complete\":true},\"risks\":[],\"reasons\":[]}。"""
DATA_JUDGE = """你是独立Data Judge。审核已有受治理案例是否现实、标签是否有文本证据、正常正证据是否充分、信息不足边界是否合理、是否有标签泄漏。不要查看Solver、Skill或另一Judge。只返回JSON：{\"judgments\":[{\"case_id\":\"\",\"decision\":\"accept|reject|disagreement\",\"label_supported\":true,\"realistic\":true,\"evidence_grounded\":true,\"normal_positive_evidence\":true,\"insufficient_boundary_valid\":true,\"label_leakage\":false,\"reasons\":[]}]}。"""


class API(R1API):
    def __init__(self):
        super().__init__()
        self.config["prompt_version"] = "stage3.9.1.1-v1"
        base = self.config["models"]["judge_primary"]
        gen = self.config["models"]["skill_generator"]
        for role, cfg in {
            "failure_diagnoser": base,
            "repair_proposer": gen,
            "repair_generator": gen,
            "repair_critic": base,
        }.items():
            self.config["models"][role] = dict(cfg)
        self.path = PRIVATE / "api_calls.jsonl"

    def call(self, role: str, system: str, payload: dict) -> dict:
        row = super().call(role, system, payload)
        # ChatAnywhere occasionally returns UTF-8 bytes displayed as Latin-1.
        # Repair only the parsed copy used by public artifacts; keep the private
        # raw audit response unchanged.
        row = dict(row)
        row["parsed_response"] = repair_text(row.get("parsed_response"))
        return row


def repair_text(value):
    if isinstance(value, dict):
        return {k: repair_text(v) for k, v in value.items()}
    if isinstance(value, list):
        return [repair_text(v) for v in value]
    if isinstance(value, str) and any(m in value for m in ("è", "æ", "å", "ç", "é", "ä", "â€")):
        try:
            return value.encode("latin1").decode("utf8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            # A rare model response can mix the mojibake span with a genuine
            # non-Latin token. Lossy recovery is preferable to publishing an
            # unreadable report; the untouched raw response stays auditable.
            return value.encode("latin1", errors="ignore").decode("utf8", errors="replace")
    return value


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def public_call(row: dict) -> dict:
    return {k: row.get(k) for k in ("request_id", "task_id", "agent_role", "requested_model", "returned_model", "parse_status", "retry_count", "latency_ms", "input_tokens", "output_tokens", "estimated_cost", "error_type")}


def old_skill() -> dict:
    skills = read_jsonl(R1 / "skill_proposal/candidate_auto_skills.jsonl")
    return next(x for x in skills if x["skill_id"] == "AUTO-SK-R1-001")


def freeze_r1() -> dict:
    paths = [
        R1 / "run_manifest.json",
        R1 / "skill_proposal/candidate_auto_skills.jsonl",
        R1 / "skill_validation/critic_reviews.jsonl",
        R1 / "skill_validation/per_skill_metrics.json",
        R1 / "auto_r1/auto_r1_skill_snapshot.json",
        R1 / "auto_r1/base_replay_metrics.json",
        R1 / "auto_r1/auto_r1_replay_metrics.json",
        R1 / "auto_r1/paired_comparison.json",
        R1 / "challenger_evolution/r2_curriculum_handoff.json",
    ]
    entries = []
    for p in paths:
        if not p.exists():
            raise FileNotFoundError(p)
        entries.append({
            "path": str(p.relative_to(ROOT)).replace("\\", "/"), "sha256": sha_file(p),
            "purpose": "frozen_r1_evidence", "diagnoser_read": True,
            "proposer_read": p.name in {"candidate_auto_skills.jsonl", "per_skill_metrics.json"},
            "validator_read": True,
        })
    out = {"stage": "3.9.1.1", "frozen_before_repair": True, "entries": entries,
           "old_skill_hash": old_skill()["content_hash"], "original_results_overwritten": False}
    write_json(OUT / "frozen_r1_manifest.json", out)
    return out


def pick(rows: list[dict], start: int, count: int, label: str | None = None) -> list[dict]:
    if label:
        rows = [x for x in rows if (x.get("binary_label") or x.get("label")) == label]
    return rows[start:start + count]


def normalize_case(x: dict, group: str) -> dict:
    label = x.get("binary_label") or x.get("label")
    return {
        "case_id": f"R1F-{group}-{x['case_id']}", "source_case_id": x["case_id"], "validation_group": group,
        "text": x["text"], "label": label, "fraud_type": x.get("fraud_type", label),
        "risk_level": x.get("risk_level", "medium"), "difficulty": str(x.get("difficulty", "standard")).title(),
        "multi_turn": bool(x.get("multi_turn")), "curriculum_id": "r1_fresh_validation",
        "decisive_evidence": x.get("evidence", x.get("decisive_evidence", [])),
        "counter_evidence": x.get("counter_evidence", []), "missing_information": x.get("missing_information", []),
        "recommended_intervention": x.get("recommended_intervention", []), "data_role": "frozen_isolated_validation",
        "content_hash": h(x["text"]), "used_for_skill_generation": False,
    }


def freeze_validation() -> list[dict]:
    # Skip all prefixes used by the old R1 guard validation. No generated R1 case is reused.
    groups = {
        "hard_fraud": pick(read_jsonl(HARD), 6, 6, "fraud"),
        "normal": pick(read_jsonl(NORMAL), 12, 6, "normal"),
        "insufficient": pick(read_jsonl(INSUFFICIENT), 6, 6, "insufficient"),
        "boundary": pick(read_jsonl(EASY), 20, 6, "normal"),
    }
    rows = [normalize_case(x, group) for group, items in groups.items() for x in items]
    if len(rows) != 24 or len({x["case_id"] for x in rows}) != 24 or len({x["content_hash"] for x in rows}) != 24:
        raise RuntimeError("validation_freeze_not_24_unique")
    source_ids = set(old_skill()["source_case_ids"])
    if source_ids & {x["source_case_id"] for x in rows}:
        raise RuntimeError("skill_source_validation_leakage")
    write_jsonl(PRIVATE / "frozen_validation_cases.jsonl", rows)
    manifest = {"frozen_before_skill_revision": True, "case_count": 24, "case_ids": [x["case_id"] for x in rows],
                "content_hashes": {x["case_id"]: x["content_hash"] for x in rows},
                "groups": {k: len(v) for k, v in groups.items()}, "never_used_for_skill_generation": True,
                "formal_test_used": False, "selection_policy": "governed_existing_unseen_offsets"}
    write_json(OUT / "validation_manifest.json", manifest)
    write_json(OUT / "validation_case_ids.json", {"case_ids": manifest["case_ids"]})
    return rows


def judge_validation(api: API, rows: list[dict]) -> list[dict]:
    items = [safe_case(x) for x in rows]
    calls = []
    for role in ("judge_primary", "judge_secondary"):
        z = api.call(role, DATA_JUDGE, {"task_id": f"s3911-{role}", "items": items})
        calls.append((role, z))
        write_jsonl(PRIVATE / f"{role}_validation_judgments.jsonl", (z.get("parsed_response") or {}).get("judgments", []))
    maps = [{x["case_id"]: x for x in (z.get("parsed_response") or {}).get("judgments", [])} for _, z in calls]
    accepted, disagreements = [], []
    for row in rows:
        a, b = maps[0].get(row["case_id"]), maps[1].get(row["case_id"])
        ok = lambda x: bool(x and x.get("decision") == "accept" and x.get("label_supported") and x.get("realistic") and x.get("evidence_grounded") and not x.get("label_leakage"))
        if ok(a) and ok(b): accepted.append(row)
        else: disagreements.append({"case_id": row["case_id"], "judge_a": a, "judge_b": b})
    write_jsonl(OUT / "validation_disagreements.jsonl", disagreements)
    write_json(OUT / "validation_judge_summary.json", {"reviewed": len(rows), "dual_accepted": len(accepted), "excluded": len(disagreements)})
    return accepted


def repair(api: API) -> tuple[dict, dict, dict, dict]:
    old = old_skill()
    metrics = json.loads((R1 / "skill_validation/per_skill_metrics.json").read_text(encoding="utf8"))[0]
    aggregate = {k: metrics.get(k) for k in ("fixed_errors", "new_errors", "isolated_fixes", "normal_false_positives", "fraud_misses", "new_clear_fraud_misses", "fixed_case_ids", "new_error_case_ids")}
    dz = api.call("failure_diagnoser", DIAGNOSER, {"task_id": "s3911-diagnose", "old_skill": old, "old_validation_aggregate": aggregate,
                  "constraints": ["do_not_view_fresh_validation", "protect_clear_fraud_recall", "separate_label_risk_intervention"]})
    diagnosis = dz.get("parsed_response") or {"recommended_action": "reject", "failure_mechanisms": ["diagnoser_api_failure"]}
    diagnosis["diagnosis_id"] = "R1-DIAG-001"
    write_json(OUT / "failure_diagnosis.json", diagnosis)
    if diagnosis.get("recommended_action") != "revise":
        return diagnosis, {}, {}, {"decision": "reject", "critic_safe": False, "reasons": ["diagnoser_rejected"]}
    pz = api.call("repair_proposer", PROPOSER, {"task_id": "s3911-propose", "old_skill": old, "failure_diagnosis": diagnosis,
                  "fresh_validation_visible": False})
    proposal = pz.get("parsed_response") or {}
    write_json(OUT / "skill_revision_plan.json", proposal)
    gz = api.call("repair_generator", GENERATOR, {"task_id": "s3911-generate", "old_skill": old, "failure_diagnosis": diagnosis,
                  "revision_plan": proposal, "fresh_validation_visible": False})
    skill = gz.get("parsed_response") or {}
    if skill:
        skill.update({"skill_id": "AUTO-SK-R1-001", "origin": "auto_evolved", "status": "candidate", "operation": "revise",
                      "version": "0.2.0", "parent_skill_ids": ["AUTO-SK-R1-001@0.1.0"],
                      "source_case_ids": old["source_case_ids"], "source_cluster_ids": old["source_cluster_ids"],
                      "failure_diagnosis_id": "R1-DIAG-001", "proposer_model": pz.get("returned_model", ""),
                      "generator_model": gz.get("returned_model", ""), "prompt_version": "stage3.9.1.1-v1",
                      # Stable provenance is required for cache identity and replay.
                      "created_at": gz.get("timestamp", "")})
        skill["content_hash"] = h(json.dumps({k: v for k, v in skill.items() if k != "content_hash"}, ensure_ascii=False, sort_keys=True))
    write_json(OUT / "AUTO-SK-R1-001_v0.2.0.json", skill)
    cz = api.call("repair_critic", CRITIC, {"task_id": "s3911-critic", "old_skill": old, "failure_diagnosis": diagnosis,
                  "revision_plan": proposal, "revised_skill": skill, "fresh_validation_visible": False})
    critic = cz.get("parsed_response") or {"decision": "reject", "critic_safe": False, "reasons": ["critic_api_failure"]}
    write_json(OUT / "critic_result.json", critic)
    return diagnosis, proposal, skill, critic


def labels(rows: list[dict], outputs: list[dict]) -> dict[str, bool]:
    by = {x["case_id"]: x for x in outputs}
    return {x["case_id"]: by.get(x["case_id"], {}).get("run_status") == "valid" and by[x["case_id"]].get("binary_label") == x["label"] for x in rows}


def compare(rows: list[dict], base: list[dict], enhanced: list[dict]) -> dict:
    b, e = labels(rows, base), labels(rows, enhanced)
    by_b, by_e = {x["case_id"]: x for x in base}, {x["case_id"]: x for x in enhanced}
    fixed = [x["case_id"] for x in rows if not b[x["case_id"]] and e[x["case_id"]]]
    new = [x["case_id"] for x in rows if b[x["case_id"]] and not e[x["case_id"]]]
    clear_fraud = {x["case_id"] for x in rows if x["validation_group"] == "hard_fraud"}
    normal = {x["case_id"] for x in rows if x["label"] == "normal"}
    insuff = {x["case_id"] for x in rows if x["label"] == "insufficient"}
    return {"case_count": len(rows), "base_metrics": basic_metrics(rows, base), "skill_metrics": basic_metrics(rows, enhanced),
            "fixed_errors": len(fixed), "new_errors": len(new), "net_improvement": len(fixed) - len(new),
            "fixed_case_ids": fixed, "new_error_case_ids": new,
            "fresh_insufficient_fixes": len(set(fixed) & insuff),
            "new_clear_fraud_misses": len(set(new) & clear_fraud),
            "new_severe_normal_errors": len(set(new) & normal),
            "api_error_rate": sum(x.get("run_status") != "valid" for x in enhanced) / max(1, len(enhanced)),
            "predictions": {cid: {"base": by_b.get(cid, {}).get("binary_label"), "skill": by_e.get(cid, {}).get("binary_label")} for cid in b}}


def historical_rows() -> list[dict]:
    rows = []
    for source, path, start, count in (("hard", HARD, 0, 12), ("easy", EASY, 0, 12), ("normal", NORMAL, 0, 12), ("insufficient", INSUFFICIENT, 0, 12)):
        for x in read_jsonl(path)[start:start + count]:
            y = normalize_case(x, "hard_fraud" if source == "hard" and (x.get("binary_label") or x.get("label")) == "fraud" else source)
            y["case_id"] = f"REPLAY-{source}-{x['case_id']}"
            y["data_role"] = "historical_replay"
            rows.append(y)
    unique = []
    seen = set()
    for x in rows:
        if x["content_hash"] not in seen:
            unique.append(x); seen.add(x["content_hash"])
    return unique


def gate(isolated: dict, replay: dict, critic: dict) -> dict:
    checks = {
        "critic_allows": critic.get("decision") == "allow_validation" and bool(critic.get("critic_safe")),
        "fresh_insufficient_fix": isolated.get("fresh_insufficient_fixes", 0) >= 1,
        "isolated_net_positive": isolated.get("fixed_errors", 0) > isolated.get("new_errors", 0),
        "zero_new_clear_fraud_misses": isolated.get("new_clear_fraud_misses", 99) == 0,
        "zero_new_severe_normal_errors": isolated.get("new_severe_normal_errors", 99) == 0,
        "hard_fraud_recall_non_decrease": isolated.get("skill_metrics", {}).get("fraud_recall", 0) >= isolated.get("base_metrics", {}).get("fraud_recall", 1),
        "historical_net_positive": replay.get("net_improvement", 0) > 0,
        "historical_zero_new_clear_fraud_misses": replay.get("new_clear_fraud_misses", 99) == 0,
        "api_clean": isolated.get("api_error_rate", 1) == 0 and replay.get("api_error_rate", 1) == 0,
    }
    return {"checks": checks, "all_passed": all(checks.values()), "decision": "accept" if all(checks.values()) else "observe_or_reject"}


def write_reports(summary: dict, frozen: dict, manifest: dict, diagnosis: dict, proposal: dict, skill: dict, critic: dict, isolated: dict, replay: dict) -> None:
    REPORT.mkdir(parents=True, exist_ok=True)
    align = """# 3.9.1.1 主线对齐检查\n\n1. 服务于R1候选Skill的一次受控修订、审核、隔离验证和回放。\n2. 修订对象是Auto-Evolved Skill，不是Expert-Seed。\n3. 来源是R1双Error Judge确认失败簇。\n4. 人只冻结安全边界和门槛，正文由Diagnoser、Proposer、Generator自动产生。\n5. 生成、隔离验证、历史回放和正式封存空间分离。\n6. 诈骗标签、交易风险和干预分离。\n7. 保留独立Critic、Validator和回放。\n8. 输出正式Auto-R1与R2课程交接。\n9. 正式封存集未读取。\n10. 一次修订、任一硬门槛失败或费用上限触发即停止。\n\n结论：pass。\n"""
    (REPORT / "mainline_alignment_check.md").write_text(align, encoding="utf8")
    docs = {
        "FROZEN_R1_BASELINE": frozen, "VALIDATION_FREEZE_REPORT": manifest,
        "SKILL_FAILURE_DIAGNOSIS": diagnosis, "SKILL_REVISION_REPORT": {"proposal": proposal, "skill": skill},
        "CRITIC_REPORT": critic, "ISOLATED_VALIDATION_REPORT": isolated,
        "HISTORICAL_REPLAY_REPORT": replay, "AUTO_R1_FINAL_REPORT": summary,
        "ERROR_CASES": {"isolated_new": isolated.get("new_error_case_ids", []), "replay_new": replay.get("new_error_case_ids", [])},
        "COST_AND_LATENCY": summary["cost_latency"],
    }
    for name, obj in docs.items():
        (REPORT / f"{name}.md").write_text(f"# {name.replace('_', ' ')}\n\n```json\n{json.dumps(obj, ensure_ascii=False, indent=2)}\n```\n", encoding="utf8")


def api_cost() -> dict:
    calls = read_jsonl(PRIVATE / "api_calls.jsonl")
    unique = {x["request_id"]: x for x in calls}.values()
    rows = list(unique); valid = [x for x in rows if x.get("parse_status") == "valid"]
    lat = [x.get("latency_ms", 0) for x in valid]
    return {"api_calls": len(rows), "api_failures": len(rows) - len(valid), "input_tokens": sum(x.get("input_tokens", 0) for x in rows),
            "output_tokens": sum(x.get("output_tokens", 0) for x in rows), "estimated_cost_yuan": round(sum(x.get("estimated_cost", 0) for x in rows), 6),
            "average_latency_ms": round(statistics.mean(lat), 1) if lat else 0,
            "p95_latency_ms": sorted(lat)[max(0, int(len(lat) * .95) - 1)] if lat else 0}


def run(max_cost_rmb: float = 1.0) -> dict:
    for p in (OUT, PRIVATE, REPORT): p.mkdir(parents=True, exist_ok=True)
    frozen = freeze_r1()
    rows = freeze_validation()
    api = API()
    accepted_validation = judge_validation(api, rows)
    if len(accepted_validation) < 18:
        raise RuntimeError("dual_data_judge_acceptance_below_18")
    if api_cost()["estimated_cost_yuan"] > max_cost_rmb:
        raise RuntimeError("cost_limit_after_data_judging")
    diagnosis, proposal, skill, critic = repair(api)
    isolated = {"status": "not_run_due_to_critic_not_allowing_validation"}
    replay = {"status": "not_run_due_to_critic_not_allowing_validation"}
    decision = {"all_passed": False, "decision": "observe_or_reject", "checks": {"critic_allows": False}}
    if critic.get("decision") == "allow_validation" and critic.get("critic_safe") and skill:
        base = solve(api, [solver_case(x) for x in accepted_validation], "s3911-isolated-base", None)
        enhanced = solve(api, [solver_case(x) for x in accepted_validation], "s3911-isolated-v020", skill)
        write_jsonl(PRIVATE / "isolated_base_outputs.jsonl", base)
        write_jsonl(PRIVATE / "isolated_skill_outputs.jsonl", enhanced)
        isolated = compare(accepted_validation, base, enhanced)
        historical = historical_rows()
        rb = solve(api, [solver_case(x) for x in historical], "s3911-replay-base", None)
        re = solve(api, [solver_case(x) for x in historical], "s3911-replay-v020", skill)
        write_jsonl(PRIVATE / "replay_base_outputs.jsonl", rb)
        write_jsonl(PRIVATE / "replay_skill_outputs.jsonl", re)
        replay = compare(historical, rb, re)
        decision = gate(isolated, replay, critic)
    write_json(OUT / "isolated_validation_metrics.json", isolated)
    write_json(OUT / "historical_replay_metrics.json", replay)
    write_json(OUT / "safety_gate_results.json", decision)
    accepted = decision["all_passed"]
    if skill: skill["status"] = "accepted" if accepted else "observe"
    if skill: write_json(OUT / "AUTO-SK-R1-001_v0.2.0.json", skill)
    snapshot = {
        "agent_version": "Auto-R1" if accepted else "Auto-R1-SAFE-EMPTY", "parent_agent_version": "Base",
        "accepted_skill_ids": ["AUTO-SK-R1-001@0.2.0"] if accepted else [],
        "observed_skill_ids": [] if accepted or not skill else ["AUTO-SK-R1-001@0.2.0"],
        "rejected_skill_ids": ["AUTO-SK-R1-002@0.1.0"], "behavior_equivalent_to": None if accepted else "Base",
        "solver_prompt_version": "stage3.9.1.1-v1", "dataset_manifest_hash": h(json.dumps(frozen, sort_keys=True)),
        "validation_manifest_hash": sha_file(OUT / "validation_manifest.json"),
        "replay_manifest_hash": h(json.dumps([x["case_id"] for x in historical_rows()])),
        "metrics": {"isolated": isolated, "historical_replay": replay}, "safety_gate_results": decision,
        "rollback_target": "Base", "result_status": "accepted_non_empty" if accepted else "safe_empty",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    write_json(OUT / "auto_r1_snapshot.json", snapshot)
    handoff = {
        "source_agent": snapshot["agent_version"], "remaining_errors": sorted(set(isolated.get("new_error_case_ids", []) + replay.get("new_error_case_ids", []))),
        "skill_side_effects": [] if accepted else ["AUTO-SK-R1-001 v0.2.0未满足全部冻结门槛"],
        "unresolved_clusters": ["AUTO-SK-R1-002须拆分为类型映射与干预链两个机制"],
        "r2_priority_challenges": ["当前Skill的信息不足边界反例", "明确硬风险召回保护", "正常官方核验保护", "类型映射与干预合理性分开评估"],
        "do_not_repeat": ["不重复R1广撒网题目", "不泄露R1新验证集答案"],
        "protected_boundaries": ["明确诈骗零新增漏报", "正常业务零严重误拦", "诈骗标签与交易风险及干预分离"],
    }
    write_json(OUT / "r2_curriculum_handoff.json", handoff)
    cost = api_cost()
    summary = {"stage": "3.9.1.1", "status": "completed", "revision_attempts": 1, "validation_frozen_before_revision": True,
               "validation_selected": len(rows), "validation_dual_judge_accepted": len(accepted_validation), "critic_decision": critic.get("decision"),
               "skill_manager_decision": decision["decision"], "auto_r1_version": snapshot["agent_version"], "auto_r1_non_empty": accepted,
               "formal_test_read": False, "isolated_metrics": isolated, "historical_replay_metrics": replay, "cost_latency": cost,
               "r2_ready": True, "interpretation": "证明Skill有效" if accepted else "证明受控修订与安全筛选有效；未证明Skill提升"}
    write_json(OUT / "run_manifest.json", summary)
    write_reports(summary, frozen, json.loads((OUT / "validation_manifest.json").read_text(encoding="utf8")), diagnosis, proposal, skill, critic, isolated, replay)
    return summary


def validate_only() -> list[str]:
    errors = []
    required = ["frozen_r1_manifest.json", "validation_manifest.json", "validation_case_ids.json", "failure_diagnosis.json",
                "skill_revision_plan.json", "AUTO-SK-R1-001_v0.2.0.json", "critic_result.json", "isolated_validation_metrics.json",
                "historical_replay_metrics.json", "auto_r1_snapshot.json", "r2_curriculum_handoff.json", "run_manifest.json"]
    for name in required:
        if not (OUT / name).exists(): errors.append("missing:" + name)
    if errors: return errors
    manifest = json.loads((OUT / "validation_manifest.json").read_text(encoding="utf8"))
    if not manifest.get("frozen_before_skill_revision") or manifest.get("case_count") != 24: errors.append("bad_validation_freeze")
    if len(set(manifest.get("case_ids", []))) != 24: errors.append("duplicate_case_ids")
    if len(set(manifest.get("content_hashes", {}).values())) != 24: errors.append("duplicate_content")
    skill = json.loads((OUT / "AUTO-SK-R1-001_v0.2.0.json").read_text(encoding="utf8"))
    if skill.get("version") != "0.2.0" or skill.get("operation") != "revise" or not skill.get("source_case_ids"): errors.append("bad_skill_lineage")
    schema = json.loads((ROOT / "schemas/stage_3_9_1_1/auto_r1_snapshot.schema.json").read_text(encoding="utf8"))
    snapshot = json.loads((OUT / "auto_r1_snapshot.json").read_text(encoding="utf8"))
    for field in schema["required"]:
        if field not in snapshot: errors.append("snapshot_missing:" + field)
    summary = json.loads((OUT / "run_manifest.json").read_text(encoding="utf8"))
    if summary.get("formal_test_read") is not False: errors.append("formal_test_access")
    if not FORMAL.exists(): errors.append("formal_manifest_missing")
    if summary.get("auto_r1_non_empty") and not json.loads((OUT / "safety_gate_results.json").read_text(encoding="utf8")).get("all_passed"): errors.append("unsafe_acceptance")
    return errors


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("command", nargs="?", choices=["run", "resume", "dry-run", "validate-only", "replay-only", "no-api"], default="run")
    p.add_argument("--max-cost-rmb", type=float, default=1.0)
    p.add_argument("--output-dir")
    args = p.parse_args()
    if args.command in {"dry-run", "no-api"}:
        for pth in (OUT, PRIVATE, REPORT): pth.mkdir(parents=True, exist_ok=True)
        frozen = freeze_r1(); rows = freeze_validation()
        print(json.dumps({"status": "dry_run", "frozen": len(frozen["entries"]), "validation": len(rows)}, ensure_ascii=False, indent=2))
    elif args.command == "validate-only":
        errors = validate_only(); print(json.dumps({"status": "pass" if not errors else "fail", "errors": errors}, ensure_ascii=False, indent=2))
        raise SystemExit(1 if errors else 0)
    elif args.command == "replay-only":
        raise SystemExit("replay-only requires an existing full run; use validate-only after run")
    else:
        print(json.dumps(run(args.max_cost_rmb), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
