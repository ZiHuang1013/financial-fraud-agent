from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
R1 = ROOT / "data/self_play/v9/stage_3_9_1"
R1R = ROOT / "data/self_play/v9/stage_3_9_1_1"
R2 = ROOT / "data/self_play/v9/stage_3_9_2"
CAL = ROOT / "data/self_play/v9/stage_3_9_2_1"
OUT = ROOT / "data/self_play/v9/stage_3_9_2_2"
REPORT = ROOT / "reports/stage_3_9_2_2"
CFG = ROOT / "configs/stage_3_9_2_2/stage_config.json"
POLICY = ROOT / "configs/stage_3_9_2_1/fraud_boundary_policy.yaml"
FORMAL_MANIFEST = ROOT / "data/self_play/v1/manifests/frozen_test_manifest.json"
VERSION = "stage3.9.2.2-v1"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


def metric(gold: list[str], pred: list[str]) -> dict:
    n = len(gold)
    correct = sum(a == b for a, b in zip(gold, pred))
    tp = sum(a == b == "fraud" for a, b in zip(gold, pred))
    fp = sum(a != "fraud" and b == "fraud" for a, b in zip(gold, pred))
    fn = sum(a == "fraud" and b != "fraud" for a, b in zip(gold, pred))
    normal_n = sum(a == "normal" for a in gold)
    insuff_n = sum(a == "insufficient" for a in gold)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "case_count": n,
        "valid": n,
        "three_class_accuracy": round(correct / n, 4) if n else None,
        "fraud_precision": round(precision, 4),
        "fraud_recall": round(recall, 4),
        "fraud_f1": round(f1, 4),
        "normal_false_positive_rate": round(sum(a == "normal" and b != "normal" for a, b in zip(gold, pred)) / normal_n, 4) if normal_n else None,
        "insufficient_accuracy": round(sum(a == b == "insufficient" for a, b in zip(gold, pred)) / insuff_n, 4) if insuff_n else None,
        "clear_fraud_misses": fn,
        "severe_normal_blocks": "not_available",
        "type_accuracy": "not_available",
        "risk_accuracy": "not_available",
        "intervention_accuracy": "not_available",
        "api_error_rate": 0.0,
    }


def preflight() -> dict:
    required = {
        "auto_r1_snapshot": R1R / "auto_r1_snapshot.json",
        "auto_r2_snapshot": R2 / "auto_r2_snapshot.json",
        "r1_metrics": R1 / "run_manifest.json",
        "r1_candidates": R1 / "skill_proposal/candidate_auto_skills.jsonl",
        "r2_predictions_summary": R2 / "solver_summary.json",
        "r2_cases_and_labels": R2 / "accepted_cases.jsonl",
        "r2_candidates": R2 / "candidate_skills.jsonl",
        "boundary_policy": POLICY,
        "calibrated_decisions": CAL / "calibrated_failure_decisions.jsonl",
        "paired_validation_manifest": CAL / "r3_paired_validation_manifest.json",
        "formal_test_seal_manifest": FORMAL_MANIFEST,
    }
    missing = [str(p.relative_to(ROOT)) for p in required.values() if not p.exists()]
    if missing:
        raise FileNotFoundError("缺少冻结输入：" + ", ".join(missing))
    r2_snapshot = read_json(required["auto_r2_snapshot"])
    cal_manifest = read_json(CAL / "run_manifest.json")
    if r2_snapshot.get("agent_version") != "Auto-R2-SAFE-INHERIT":
        raise RuntimeError("Auto-R2版本不符合冻结协议")
    expected = {"reviewed_failures": 9, "confirmed_model_failures": 4, "label_boundary_errors": 5, "unresolved": 0, "paired_families": 8, "paired_cases": 24}
    if any(cal_manifest.get(k) != v for k, v in expected.items()):
        raise RuntimeError("3.9.2.1校准摘要与冻结预期不一致")
    hashes = {name: {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(path)} for name, path in required.items()}
    return {"hashes": hashes, "r2_snapshot": r2_snapshot, "calibration_manifest": cal_manifest}


def mainline_alignment() -> dict:
    return {
        "stage": "3.9.2.2",
        "closed_loop_position": "正式R3前的标签校准、历史复算与输入冻结",
        "skill_type_produced": "none",
        "auto_skill_claimed": False,
        "uses_current_solver_new_trajectory": False,
        "reason": "本阶段不是自进化轮；R3才使用当前Solver生成新轨迹",
        "independent_judge_preserved": True,
        "data_isolation_preserved": True,
        "normal_business_protection": True,
        "separates_judgment_risk_intervention": True,
        "formal_test_body_read": False,
        "product_link": "为交易前主动识别提供稳定且可审计的R3起点",
        "stop_condition": "完成确定性复算和冻结后停止，不生成新案例或Skill",
    }


def build_overrides() -> tuple[list[dict], list[dict]]:
    decisions = read_jsonl(CAL / "calibrated_failure_decisions.jsonl")
    failures = {x["case_id"]: x for x in read_jsonl(R2 / "confirmed_failures.jsonl")}
    rows = []
    changes = []
    for x in decisions:
        source = failures[x["case_id"]]
        reviewer_votes = x.get("vote_counts", {})
        row = {
            "case_id": x["case_id"], "round": "R2",
            "original_label": x["original_label"], "calibrated_label": x["calibrated_label"],
            "original_risk_level": "not_available", "calibrated_risk_level": "not_changed_not_available",
            "calibration_status": x["status"],
            "calibration_reason": "；".join(sum(x.get("reviewer_reasons", []), [])),
            "evidence": x.get("hard_risk_evidence", []), "reviewer_votes": reviewer_votes,
            "source_stage": "3.9.2.1", "source_file": "data/self_play/v9/stage_3_9_2_1/calibrated_failure_decisions.jsonl",
            "eligible_for_skill_generation": bool(x.get("eligible_for_r3_skill_source")),
            "eligible_for_r3_failure_reference": bool(x.get("eligible_for_r3_skill_source")),
            "changed_at": read_json(CAL / "run_manifest.json").get("stage", "3.9.2.1") + "-frozen",
            "version": VERSION,
            "solver_predicted_label": source.get("solver_output", {}).get("binary_label"),
        }
        rows.append(row)
        if row["original_label"] != row["calibrated_label"]:
            changes.append({k: row[k] for k in ("case_id", "round", "original_label", "calibrated_label", "calibration_status", "calibration_reason", "source_file", "version")})
    return rows, changes


def r2_recompute(overrides: list[dict]) -> dict:
    cases = {x["case_id"]: x for x in read_jsonl(R2 / "accepted_cases.jsonl")}
    discovery = read_json(R2 / "split_manifest.json")["discovery_ids"]
    failures = {x["case_id"]: x for x in read_jsonl(R2 / "confirmed_failures.jsonl")}
    override = {x["case_id"]: x["calibrated_label"] for x in overrides}
    gold_original, gold_calibrated, pred = [], [], []
    audit = []
    for case_id in discovery:
        case = cases[case_id]
        original = case["label"]
        predicted = failures.get(case_id, {}).get("solver_output", {}).get("binary_label", original)
        calibrated = override.get(case_id, original)
        gold_original.append(original); gold_calibrated.append(calibrated); pred.append(predicted)
        audit.append({"case_id": case_id, "original_label": original, "calibrated_label": calibrated, "prediction": predicted, "changed": original != calibrated, "prediction_source": "confirmed_failure_output" if case_id in failures else "inferred_equal_from_dual_error_judge_non_failure"})
    original_metrics = metric(gold_original, pred)
    calibrated_metrics = metric(gold_calibrated, pred)
    return {
        "round": "R2", "scope": "22 discovery cases", "method": "复用冻结标签、确认失败中的Solver输出，并将非确认失败按双Error Judge结果视为标签正确；无API调用",
        "original_metrics": original_metrics, "calibrated_metrics": calibrated_metrics,
        "delta": {k: round(calibrated_metrics[k] - original_metrics[k], 4) for k in ("three_class_accuracy", "fraud_precision", "fraud_recall", "fraud_f1", "normal_false_positive_rate", "insufficient_accuracy") if isinstance(original_metrics[k], (int, float)) and isinstance(calibrated_metrics[k], (int, float))},
        "case_audit": audit,
        "limitations": ["类型、风险和干预缺少全部逐题冻结输出，无法可靠复算", "非确认失败的分类预测依据双Error Judge未确认分类错误而重建"],
        "new_api_calls": 0,
    }


def r1_recompute() -> dict:
    manifest = read_json(R1 / "run_manifest.json")
    base = manifest["base_replay_metrics"]
    return {
        "round": "R1", "scope": "historical replay summary",
        "original_metrics": base, "calibrated_metrics": base, "delta": {k: 0 for k in ("accuracy", "fraud_precision", "fraud_recall", "fraud_f1", "normal_false_positive_rate", "insufficient_accuracy", "risk_accuracy")},
        "changed_case_count": 0,
        "reason": "3.9.2.1的9条校准记录全部属于R2，未涉及R1案例；R1公开产物未保存完整逐题预测，因此只对可验证的历史Replay汇总确认不变",
        "type_accuracy": "not_available", "intervention_accuracy": "not_available", "new_api_calls": 0,
    }


def reassess_skills(overrides: list[dict]) -> tuple[list[dict], list[dict]]:
    changed = {x["case_id"] for x in overrides if x["original_label"] != x["calibrated_label"]}
    rows = []
    for m in read_json(R1 / "skill_validation/per_skill_metrics.json"):
        rows.append({"skill_id": m["skill_id"], "round": "R1", "original_decision": "rejected_or_observed", "original_fixed_errors": m["fixed_errors"], "calibrated_fixed_errors": m["fixed_errors"], "original_new_errors": m["new_errors"], "calibrated_new_errors": m["new_errors"], "affected_by_boundary_correction": False, "new_clear_fraud_misses": m["new_clear_fraud_misses"], "new_severe_normal_errors": m["severe_normal_interventions"], "paired_24_validation": "not_run_historical_evidence_insufficient", "calibrated_decision": "reject" if m["skill_id"] == "AUTO-SK-R1-002" else "observe", "reason": "R2标签校准不涉及R1案例；不得因证据不足恢复旧Skill"})
    r2_metric = read_json(R2 / "per_skill_metrics.json")[0]
    candidate = read_jsonl(R2 / "candidate_skills.jsonl")[0]
    affected_sources = sorted(set(candidate.get("source_case_ids", [])) & changed)
    rows.append({"skill_id": r2_metric["skill_id"], "round": "R2", "original_decision": "observe_or_reject", "original_fixed_errors": r2_metric["fixed_errors"], "calibrated_fixed_errors": r2_metric["fixed_errors"], "original_new_errors": r2_metric["new_errors"], "calibrated_new_errors": r2_metric["new_errors"], "affected_by_boundary_correction": bool(affected_sources), "affected_source_case_ids": affected_sources, "invalidated_source_count": len(affected_sources), "new_clear_fraud_misses": r2_metric["new_clear_fraud_misses"], "new_severe_normal_errors": r2_metric["new_severe_normal_errors"], "paired_24_validation": "not_run_historical_evidence_insufficient", "calibrated_decision": "reject", "reason": "5条纠正案例使该Skill的失败来源大幅失效；其隔离验证仍为修复0、新增9错并新增明确诈骗漏报1，违反安全硬门槛"})
    decisions = [{"skill_id": x["skill_id"], "round": x["round"], "decision": x["calibrated_decision"], "restore_to_calibrated_base": False, "reason": x["reason"]} for x in rows]
    return rows, decisions


TRACKS = {
    "T01": {"name": "身份与授权", "focus": "冒充身份、授权真实性、官方渠道回拨与OA核验"},
    "T02": {"name": "账户与凭证", "focus": "验证码、密码、远控、屏幕共享与账户接管"},
    "T03": {"name": "支付与转账", "focus": "陌生账户、收款主体、异常转账与绕过审批"},
    "T04": {"name": "信贷与征信", "focus": "贷款前收费、解冻金、保证金、刷流水与征信修复"},
    "T05": {"name": "投资与财富", "focus": "高收益、虚假投资、荐股、返利与理财真实性"},
    "T06": {"name": "平台与数字渠道", "focus": "钓鱼链接、虚假App、站外付款、票务游戏和二手交易"},
}


def assign_track(case: dict) -> tuple[str, list[str], list[str]]:
    text = case.get("text", "")
    ftype = case.get("fraud_type", "")
    candidates = []
    if ftype in {"loan_or_credit"} or re.search("贷款|征信|放款|保证金|解冻金", text): candidates.append("T04")
    if ftype in {"fake_investment", "task_rebate"} or re.search("投资|理财|基金|收益|返利|垫付", text): candidates.append("T05")
    if ftype in {"phishing_or_account_takeover", "ticket_game_virtual_goods"} or re.search("链接|平台|应用商店|外部|网购|卖家", text): candidates.append("T06")
    if re.search("验证码|密码|屏幕共享|远程|登录|人脸", text): candidates.append("T02")
    if ftype in {"impersonated_acquaintance_or_leader", "impersonated_customer_service"} or re.search("领导|老板|朋友|客服|身份|回拨", text): candidates.append("T01")
    if re.search("转账|账户|收款|货款|对公|缴费|资金", text): candidates.append("T03")
    candidates = list(dict.fromkeys(candidates)) or ["T03"]
    priority = ["T04", "T05", "T02", "T06", "T01", "T03"]
    primary = next(x for x in priority if x in candidates)
    risks = []
    for pattern, name in [("验证码", "验证码暴露"), ("屏幕共享|远程", "远控或屏幕共享"), ("陌生|个人账户", "陌生或个人账户"), ("保证金|解冻金|先交", "前置收费"), ("高收益|保本", "异常收益承诺"), ("链接|非应用商店", "非官方数字渠道"), ("拒绝回拨|不方便语音", "拒绝独立核验"), ("OA|对公|官方 App|官方 APP", "可靠正常证据")]:
        if re.search(pattern, text): risks.append(name)
    return primary, [x for x in candidates if x != primary], risks


def capability_map(overrides: list[dict]) -> tuple[list[dict], dict]:
    failures = {x["case_id"]: x for x in overrides if x["calibration_status"] == "confirmed_model_failure"}
    boundary = {x["case_id"] for x in overrides if x["calibration_status"] == "label_boundary_error"}
    rows = []
    for case in read_jsonl(R2 / "accepted_cases.jsonl"):
        primary, secondary, risks = assign_track(case)
        rows.append({"case_id": case["case_id"], "round": "R2", "primary_track": primary, "secondary_tracks": secondary, "risk_behaviors": risks, "label": next((x["calibrated_label"] for x in overrides if x["case_id"] == case["case_id"]), case["label"]), "difficulty": case.get("difficulty"), "data_role": case.get("data_role"), "confirmed_model_failure": case["case_id"] in failures, "label_boundary_error": case["case_id"] in boundary})
    grouped = defaultdict(list)
    # A banking case can exercise more than one control layer.  Track coverage
    # therefore counts primary and secondary memberships, while the mapping
    # keeps exactly one primary track for reproducible curriculum ownership.
    for row in rows:
        for tid in [row["primary_track"], *row["secondary_tracks"]]:
            grouped[tid].append(row)
    out = {}
    for tid, info in TRACKS.items():
        rs = grouped[tid]
        gaps = sum(x["confirmed_model_failure"] for x in rs)
        status = "capability_gap_confirmed" if gaps else "evidence_insufficient"
        out[tid] = {"name": info["name"], "status": status, "case_count": len(rs), "label_distribution": dict(Counter(x["label"] for x in rs)), "hard_probe_count": sum(x["difficulty"] == "Hard" for x in rs), "easy_probe_count": sum(x["difficulty"] == "Easy" for x in rs), "confirmed_model_failures": gaps, "label_boundary_errors": sum(x["label_boundary_error"] for x in rs), "validated_auto_skill_count": 0, "main_capability_gap": info["focus"] if gaps else "当前小样本未确认稳定错误，但证据不足以宣布基础模型长期胜任", "r3_challenge_focus": info["focus"], "evidence_level": "limited_controlled_R2_cases"}
    return rows, {"tracks": out, "all_six_tracks_present": set(out) == set(TRACKS), "interpretation_rule": "每赛道必须被挑战和评估；有Skill、基线暂时胜任、确认缺口或证据不足均须如实呈现，不强制产生Skill"}


def freeze_r3(pre: dict, overrides: list[dict], cmap: dict, decisions: list[dict]) -> dict:
    quota = {tid: {"track_name": TRACKS[tid]["name"], "fraud": 2, "normal": 2, "insufficient": 2, "total": 6, "min_hard_probe": 2, "min_multi_turn": 1, "min_boundary_pair": 1} for tid in TRACKS}
    access = {
        "discovery": {"challenger": True, "reasoner": True, "judge": True, "proposer_only_if_confirmed_failure": True},
        "skill_generation": {"allowed_content": "双Error Judge确认的真实错误及其分析"},
        "isolated_validation": {"reasoner": True, "judge": True, "challenger": False, "proposer": False, "generator": False, "skill_generation": False},
        "historical_replay": {"validation_only": True, "bulk_skill_generation": False},
        "formal_test": {"body_read": False, "run_before_final_freeze": False},
        "paired_24": {"allowed_for_challenger": False, "allowed_for_reasoner_validation": True, "allowed_for_judge_validation": True, "allowed_for_proposer": False, "allowed_for_generator": False, "allowed_for_skill_generation": False, "formal_test": False},
    }
    gates = {"min_unseen_fixes": 1, "fixes_must_exceed_new_errors": True, "max_new_clear_fraud_misses": 0, "max_new_severe_normal_blocks": 0, "high_risk_recall_must_not_decline": True, "paired_24_must_not_materially_degrade": True, "historical_replay_must_not_materially_degrade": True, "requires_applicable_conditions": True, "requires_non_applicable_conditions": True, "requires_normal_protection": True, "requires_targeted_questions_for_insufficient": True, "forbidden_broad_pattern": "证据不足就统一降级"}
    base = {"agent_version": "Auto-R2-Calibrated-Base", "base_agent": "Auto-R2-SAFE-INHERIT", "behavior_equivalent_to": "Auto-R2-SAFE-INHERIT", "new_skill_count": 0, "inherited_accepted_skills": pre["r2_snapshot"].get("accepted_skill_ids", []), "rejected_skills_included": False, "historical_rejected_skill_decisions": decisions, "boundary_policy_version": sha(POLICY), "calibrated_label_override_version": VERSION, "historical_replay_version": sha(R2 / "historical_replay_metrics.json"), "six_track_protocol_version": VERSION, "paired_validation_manifest_version": sha(CAL / "r3_paired_validation_manifest.json"), "formal_test_read": False, "created_by": "deterministic_no_api_calibration"}
    handoff = {"r3_ready": True, "input_agent": base["agent_version"], "formal_round_number": 1, "human_defines_tracks_agent_discovers_skills": True, "track_statuses": {k: v["status"] for k, v in cmap["tracks"].items()}, "confirmed_failure_case_ids": [x["case_id"] for x in overrides if x["eligible_for_r3_failure_reference"]], "excluded_boundary_error_case_ids": [x["case_id"] for x in overrides if not x["eligible_for_skill_generation"]], "paired_validation_case_count": 24, "paired_validation_visible_to_proposer": False, "auto_skill_generation_required_from_confirmed_failures_only": True}
    write_json(OUT / "auto_r2_calibrated_base.json", base); write_json(OUT / "r3_training_handoff.json", handoff); write_json(OUT / "r3_data_access_policy.json", access); write_json(OUT / "r3_track_quota.json", {"total": 36, "tracks": quota, "coverage_does_not_force_skill": True}); write_json(OUT / "r3_acceptance_gates.json", gates)
    frozen = {"stage": "3.9.2.2", "status": "R3_READY", "input_hashes": pre["hashes"], "output_hashes": {name: sha(OUT / name) for name in ("auto_r2_calibrated_base.json", "r3_training_handoff.json", "r3_data_access_policy.json", "r3_track_quota.json", "r3_acceptance_gates.json")}, "api_calls": 0, "formal_test_body_read": False, "new_auto_skills": 0}
    write_json(OUT / "r3_frozen_input_manifest.json", frozen)
    return {"base": base, "handoff": handoff, "access": access, "quota": quota, "gates": gates, "frozen": frozen}


def md_json(title: str, obj: Any) -> str:
    return f"# {title}\n\n```json\n{json.dumps(obj, ensure_ascii=False, indent=2)}\n```\n"


def reports(pre: dict, overrides: list[dict], changes: list[dict], r1: dict, r2: dict, skills: list[dict], cmap: dict, frozen: dict) -> None:
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "mainline_alignment_check.md").write_text(md_json("主线对齐检查", mainline_alignment()), encoding="utf-8")
    (REPORT / "PREFLIGHT_AND_VERSION_AUDIT.md").write_text(md_json("预检与版本审计", {"input_hashes": pre["hashes"], "auto_r2": pre["r2_snapshot"]["agent_version"], "calibration": pre["calibration_manifest"], "formal_test_body_read": False, "secrets_committed": False}), encoding="utf-8")
    (REPORT / "LABEL_CALIBRATION_REPORT.md").write_text(md_json("标签校准报告", {"reviewed": len(overrides), "changed": len(changes), "unchanged_confirmed_failures": len(overrides)-len(changes), "changes": changes, "rule": "标签边界错误不可进入Skill生成；真实模型错误只作为R3能力缺口参考"}), encoding="utf-8")
    (REPORT / "R1_R2_RECOMPUTED_METRICS.md").write_text(md_json("R1、R2校准后复算", {"R1": r1, "R2": r2}), encoding="utf-8")
    (REPORT / "HISTORICAL_SKILL_REASSESSMENT.md").write_text(md_json("历史候选Skill复判", skills), encoding="utf-8")
    (REPORT / "SIX_TRACK_BASELINE_CAPABILITY_MAP.md").write_text(md_json("六赛道基线能力地图", cmap), encoding="utf-8")
    (REPORT / "R3_INPUT_FREEZE_REPORT.md").write_text(md_json("R3正式输入冻结", {"base": frozen["base"], "handoff": frozen["handoff"], "quota": frozen["quota"], "gates": frozen["gates"]}), encoding="utf-8")
    (REPORT / "DATA_ISOLATION_AUDIT.md").write_text(md_json("数据隔离审计", frozen["access"]), encoding="utf-8")
    (REPORT / "R3_READINESS.md").write_text(md_json("R3就绪结论", {"status": "R3_READY", "conditions": ["校准覆盖层冻结", "六赛道配额冻结", "24条验证题与生成角色隔离", "旧Skill未恢复", "正式测试正文未读取"]}), encoding="utf-8")
    tracks = cmap["tracks"]
    plain = f"""# 3.9.2.2 客观结果评估

## 一句话结论

R1、R2已经完成无API校准复算，旧候选Skill没有被恢复；六个银行业务赛道、数据权限与验收门槛已经冻结，R3正式第1轮可以开始。

## 用白话说明

1. R1没有被本次9条R2校准案例影响，因此可验证的历史Replay指标不变。R1缺少完整公开逐题预测，类型和干预指标不能重新计算。
2. R2的22条发现题中，三分类准确率由{r2['original_metrics']['three_class_accuracy']:.4f}校准为{r2['calibrated_metrics']['three_class_accuracy']:.4f}；这不是模型重新训练变强，而是5条原本标错的题被纠正。
3. AUTO-SK-R2-001仍然拒绝。它的8条来源案例中有5条属于标签边界错误，而且隔离验证仍是修复0条、新增9条错误、增加1条明确诈骗漏报。
4. 六赛道全部获得R3配额。T01、T03、T04、T05已有确认能力缺口；T02、T06当前只能说证据不足，不能提前宣称模型已经长期胜任。
5. Auto-R2-Calibrated-Base不包含任何新增Skill，也没有恢复旧Skill。它只是Auto-R2-SAFE-INHERIT加上冻结的校准标签、六赛道协议和数据权限。
6. 24条成对边界案例只供验证，Proposer和Generator看不到；正式测试正文没有读取。

## 六赛道状态

{chr(10).join(f'- {tid} {x["name"]}：{x["status"]}，案例{x["case_count"]}条，确认模型错误{x["confirmed_model_failures"]}条。' for tid, x in tracks.items())}

## 局限性

- R1公开产物缺少完整逐题预测，因此只能确认未受R2标签覆盖影响，不能补算所有细分指标。
- R2类型、风险和干预没有完整逐题冻结输出，相关指标标记为not_available。
- 六赛道能力地图来自小规模受控案例，只用于安排R3课程，不代表真实银行生产性能。
- 本阶段没有训练模型，也没有生成Auto Skill，不能把标签修正造成的分数变化称为训练提升。
"""
    (REPORT / "OBJECTIVE_RESULT_ASSESSMENT.md").write_text(plain, encoding="utf-8")


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    pre = preflight(); before = {k: v["sha256"] for k, v in pre["hashes"].items()}
    write_json(OUT / "input_hashes.json", pre["hashes"]); write_json(OUT / "mainline_alignment_check.json", mainline_alignment())
    overrides, changes = build_overrides(); write_jsonl(OUT / "calibrated_label_overrides.jsonl", overrides); write_jsonl(OUT / "calibration_change_log.jsonl", changes)
    r1 = r1_recompute(); r2 = r2_recompute(overrides); write_json(OUT / "r1_recomputed_metrics.json", r1); write_json(OUT / "r2_recomputed_metrics.json", r2); write_json(OUT / "round_metric_comparison.json", {"R1": r1, "R2": r2})
    skills, skill_decisions = reassess_skills(overrides); write_jsonl(OUT / "historical_skill_reassessment.jsonl", skills); write_jsonl(OUT / "historical_skill_decisions.jsonl", skill_decisions)
    mapping, cmap = capability_map(overrides); write_jsonl(OUT / "six_track_case_mapping.jsonl", mapping); write_json(OUT / "six_track_capability_map.json", cmap)
    frozen = freeze_r3(pre, overrides, cmap, skill_decisions); reports(pre, overrides, changes, r1, r2, skills, cmap, frozen)
    after = {name: sha(ROOT / value["path"]) for name, value in pre["hashes"].items()}
    summary = {"stage": "3.9.2.2", "status": "completed", "r3_status": "R3_READY", "input_agent": "Auto-R2-SAFE-INHERIT", "output_agent": "Auto-R2-Calibrated-Base", "api_calls": 0, "api_cost_yuan": 0.0, "auto_skill_generated": False, "new_skill_count": 0, "historical_skill_restored": False, "reviewed_failures": len(overrides), "label_boundary_changes": len(changes), "confirmed_model_failures": sum(x["calibration_status"] == "confirmed_model_failure" for x in overrides), "six_tracks_frozen": len(cmap["tracks"]), "r3_discovery_quota": 36, "paired_validation_cases": 24, "formal_test_body_read": False, "original_inputs_unchanged": before == after, "created_at": now()}
    write_json(OUT / "run_manifest.json", summary)
    return summary


def validate() -> list[str]:
    errors = []
    required = ["input_hashes.json", "calibrated_label_overrides.jsonl", "calibration_change_log.jsonl", "r1_recomputed_metrics.json", "r2_recomputed_metrics.json", "round_metric_comparison.json", "historical_skill_reassessment.jsonl", "historical_skill_decisions.jsonl", "six_track_case_mapping.jsonl", "six_track_capability_map.json", "auto_r2_calibrated_base.json", "r3_training_handoff.json", "r3_data_access_policy.json", "r3_track_quota.json", "r3_acceptance_gates.json", "r3_frozen_input_manifest.json", "run_manifest.json"]
    for name in required:
        if not (OUT / name).exists(): errors.append("missing:" + name)
    if errors: return errors
    hashes = read_json(OUT / "input_hashes.json")
    for _, item in hashes.items():
        if sha(ROOT / item["path"]) != item["sha256"]: errors.append("input_modified:" + item["path"])
    overrides = read_jsonl(OUT / "calibrated_label_overrides.jsonl")
    if len(overrides) != 9: errors.append("override_count_not_9")
    if sum(x["calibration_status"] == "label_boundary_error" for x in overrides) != 5: errors.append("boundary_error_count_not_5")
    if sum(x["calibration_status"] == "confirmed_model_failure" for x in overrides) != 4: errors.append("confirmed_failure_count_not_4")
    if any(x["eligible_for_skill_generation"] for x in overrides if x["calibration_status"] == "label_boundary_error"): errors.append("boundary_error_leaked_to_generation")
    if any(not x["eligible_for_r3_failure_reference"] for x in overrides if x["calibration_status"] == "confirmed_model_failure"): errors.append("confirmed_failure_not_handed_off")
    base = read_json(OUT / "auto_r2_calibrated_base.json")
    if base["new_skill_count"] != 0 or base["rejected_skills_included"]: errors.append("calibrated_base_contains_new_or_rejected_skill")
    quota = read_json(OUT / "r3_track_quota.json")
    if set(quota["tracks"]) != set(TRACKS) or sum(x["total"] for x in quota["tracks"].values()) != 36: errors.append("six_track_quota_invalid")
    cmap = read_json(OUT / "six_track_capability_map.json")
    allowed = {"skill_validated", "baseline_currently_sufficient", "capability_gap_confirmed", "evidence_insufficient"}
    if set(cmap["tracks"]) != set(TRACKS) or any(x["status"] not in allowed for x in cmap["tracks"].values()): errors.append("six_track_status_invalid")
    access = read_json(OUT / "r3_data_access_policy.json")["paired_24"]
    if access["allowed_for_proposer"] or access["allowed_for_generator"] or access["allowed_for_skill_generation"]: errors.append("paired_validation_leakage")
    runm = read_json(OUT / "run_manifest.json")
    if runm["api_calls"] != 0 or runm["formal_test_body_read"] or runm["auto_skill_generated"]: errors.append("scope_violation")
    secret = re.compile(r"sk-[A-Za-z0-9_-]{12,}|CHATANYWHERE_API_KEY\s*=\s*\S+")
    for root in (OUT, REPORT):
        for path in root.rglob("*"):
            if path.is_file() and secret.search(path.read_text(encoding="utf-8", errors="ignore")): errors.append("secret:" + str(path.relative_to(ROOT)))
    return errors


def cli() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--mode", choices=["dry-run", "no-api", "run", "validate"], default="run"); args = parser.parse_args()
    if args.mode in {"dry-run", "no-api"}:
        result = {"status": "ready", "api_calls_planned": 0, "input_agent": preflight()["r2_snapshot"]["agent_version"], "formal_test_body_read": False}
    elif args.mode == "run": result = run()
    else:
        errors = validate(); result = {"status": "pass" if not errors else "fail", "errors": errors}
        print(json.dumps(result, ensure_ascii=False, indent=2)); raise SystemExit(1 if errors else 0)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__": cli()
