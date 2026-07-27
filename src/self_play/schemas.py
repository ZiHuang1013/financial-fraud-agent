from __future__ import annotations

import re

LABELS = {"fraud", "normal", "insufficient"}
TYPES = {
    "impersonated_customer_service", "fake_investment", "task_rebate",
    "impersonated_acquaintance_or_leader", "impersonated_law_enforcement",
    "loan_or_credit", "phishing_or_account_takeover", "ticket_game_virtual_goods",
    "romance_or_trust_fraud", "ai_impersonation", "other_fraud", "normal", "insufficient",
}
RISKS = {"low", "medium", "high"}
ERROR_TYPES = {
    "no_error", "false_positive", "false_negative", "false_insufficient", "forced_fraud",
    "wrong_fraud_type", "wrong_risk_level", "fabricated_evidence", "skill_misapplication",
    "skill_missing", "invalid_question", "label_text_conflict", "api_error", "parse_error",
    "unstable_output",
}
ROUTES = {"accept_task", "reject_task", "retry_solver", "extract_skill", "human_review"}
CORRUPTIONS = {
    "label_text_conflict", "insufficient_context", "normal_counterfactual",
    "evidence_injection", "type_confusion", "risk_confusion", "template_leakage",
    "privacy_violation",
}
PII_PATTERNS = [
    re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
    re.compile(r"(?<!\d)\d{16,19}(?!\d)"),
]
LEAK_PATTERNS = ["这是诈骗", "正确答案", "应标记为", "标准答案"]


def contains_pii(text: str) -> bool:
    return any(p.search(text or "") for p in PII_PATTERNS)


def validate_task(row: dict, existing_texts: set[str] | None = None) -> list[str]:
    errors = []
    required = {
        "task_id", "generator_role", "target_label", "target_fraud_type",
        "target_risk_level", "difficulty", "probe_type", "case_text", "hidden_design",
        "quality_constraints", "construction_type", "privacy_status",
    }
    if missing := required - row.keys(): errors.append("missing:" + ",".join(sorted(missing)))
    if row.get("generator_role") != "challenger": errors.append("bad_generator_role")
    if row.get("construction_type") != "synthetic_self_play": errors.append("bad_construction_type")
    if row.get("target_label") not in LABELS: errors.append("bad_label")
    if row.get("target_fraud_type") not in TYPES: errors.append("bad_type")
    if row.get("target_risk_level") not in RISKS: errors.append("bad_risk")
    if row.get("target_label") in {"normal", "insufficient"} and row.get("target_fraud_type") != row.get("target_label"):
        errors.append("label_type_conflict")
    text = row.get("case_text", "")
    if contains_pii(text): errors.append("privacy_violation")
    if any(x in text for x in LEAK_PATTERNS): errors.append("label_leakage")
    if existing_texts and text in existing_texts: errors.append("exact_duplicate")
    if not isinstance(row.get("hidden_design"), dict): errors.append("bad_hidden_design")
    return errors


def validate_corruption(row: dict) -> list[str]:
    errors = []
    required = {"corruption_id", "source_task_id", "corruption_type", "corrupted_case_text",
                "proposed_label", "hidden_defect", "should_be_rejected_by_judge", "construction_type"}
    if missing := required - row.keys(): errors.append("missing:" + ",".join(sorted(missing)))
    if row.get("corruption_type") not in CORRUPTIONS: errors.append("bad_corruption_type")
    if row.get("construction_type") != "synthetic_self_play_corrupted": errors.append("bad_construction_type")
    if row.get("should_be_rejected_by_judge") is not True: errors.append("must_be_rejected")
    return errors


def validate_solver(row: dict, text: str, expected_skills: list[str]) -> list[str]:
    errors = []
    required = {"task_id", "binary_label", "fraud_type", "risk_level", "confidence",
                "evidence_spans", "reason", "follow_up_questions", "recommended_action",
                "skills_loaded", "manual_review"}
    if missing := required - row.keys(): errors.append("missing:" + ",".join(sorted(missing)))
    if row.get("binary_label") not in LABELS: errors.append("bad_label")
    if row.get("fraud_type") not in TYPES: errors.append("bad_type")
    if row.get("risk_level") not in RISKS: errors.append("bad_risk")
    if row.get("binary_label") in {"normal", "insufficient"} and row.get("fraud_type") != row.get("binary_label"):
        errors.append("label_type_conflict")
    spans = row.get("evidence_spans")
    if not isinstance(spans, list) or any(not isinstance(x, str) or x not in text for x in spans):
        errors.append("fabricated_evidence")
    skills = row.get("skills_loaded")
    if skills != list(dict.fromkeys(expected_skills)): errors.append("skills_loaded_mismatch")
    return errors


def validate_judgment(row: dict) -> list[str]:
    errors = []
    required = {"task_id", "question_valid", "question_quality_score", "solver_answer_valid",
                "solver_correct", "field_results", "error_type", "error_reason", "skill_related",
                "candidate_skill_needed", "judge_confidence", "recommended_route"}
    if missing := required - row.keys(): errors.append("missing:" + ",".join(sorted(missing)))
    if row.get("error_type") not in ERROR_TYPES: errors.append("bad_error_type")
    if row.get("recommended_route") not in ROUTES: errors.append("bad_route")
    if not isinstance(row.get("candidate_skill_needed"), bool): errors.append("candidate_skill_needed_not_boolean")
    if not isinstance(row.get("solver_correct"), bool): errors.append("solver_correct_not_boolean")
    if row.get("solver_correct") and row.get("candidate_skill_needed"): errors.append("unnecessary_candidate_skill")
    if not row.get("question_valid") and row.get("candidate_skill_needed"): errors.append("invalid_question_skill")
    if row.get("error_type") in {"api_error", "parse_error"} and row.get("candidate_skill_needed"):
        errors.append("engineering_error_skill")
    return errors


def validate_skill(row: dict) -> list[str]:
    errors = []
    required = {"skill_id", "version", "name", "status", "evidence_level", "purpose",
                "applicable_when", "not_applicable_when", "positive_signals", "counter_signals",
                "decision_guidance", "insufficient_information_guidance", "conflict_resolution",
                "output_constraints", "source_failures", "source_task_ids", "known_risks",
                "validation_requirements", "created_by"}
    if missing := required - row.keys(): errors.append("missing:" + ",".join(sorted(missing)))
    if row.get("status") != "candidate": errors.append("not_candidate")
    if row.get("evidence_level") not in {"single_case", "multi_case"}: errors.append("bad_evidence_level")
    if not re.fullmatch(r"CAND-SK-\d{3}", str(row.get("skill_id", ""))): errors.append("bad_candidate_skill_id")
    if row.get("version") != "0.1.0": errors.append("bad_candidate_version")
    if not isinstance(row.get("created_by"), dict): errors.append("bad_created_by")
    if row.get("skill_id") == "SK002": errors.append("reserved_skill_id")
    if len(row.get("source_task_ids", [])) == 1 and row.get("evidence_level") != "single_case":
        errors.append("single_case_mislabeled")
    return errors



