from __future__ import annotations

from dataclasses import dataclass

LABELS = {"fraud", "normal", "insufficient"}
FRAUD_TYPES = {
    "normal", "insufficient", "impersonated_customer_service", "loan_or_credit",
    "fake_investment", "impersonated_acquaintance_or_leader", "task_rebate",
    "impersonated_law_enforcement", "phishing_or_account_takeover",
    "ticket_game_virtual_goods", "other_fraud",
}
DIFFICULTIES = {"easy", "standard", "hard"}
CONSTRUCTION_TYPES = {
    "real_case_reconstructed", "controlled_synthetic", "manual_constructed"
}


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str]


REQUIRED = {
    "case_id", "dataset_version", "curriculum_id", "blueprint_id",
    "target_weakness", "construction_type", "authenticity_level", "source_id",
    "fact_alignment", "synthetic_detail", "text", "dialogue_turns", "label",
    "fraud_type", "risk_level", "difficulty", "probe_type", "decisive_evidence",
    "counter_evidence", "missing_information", "recommended_action",
    "generation_role", "generation_model", "primary_judge_status",
    "secondary_judge_status", "adjudication_status", "quality_score",
    "duplicate_status", "historical_similarity_status", "privacy_status",
    "allowed_usage", "forbidden_usage",
}


def validate_case(row: dict, known_sources: set[str] | None = None) -> ValidationResult:
    errors = [f"missing:{key}" for key in sorted(REQUIRED - row.keys())]
    label = row.get("label")
    fraud_type = row.get("fraud_type")
    if label not in LABELS:
        errors.append("invalid_label")
    if fraud_type not in FRAUD_TYPES:
        errors.append("invalid_fraud_type")
    if label == "normal" and fraud_type != "normal":
        errors.append("normal_type_mismatch")
    if label == "insufficient" and fraud_type != "insufficient":
        errors.append("insufficient_type_mismatch")
    if label == "fraud" and fraud_type in {"normal", "insufficient"}:
        errors.append("fraud_type_mismatch")
    if row.get("difficulty") not in DIFFICULTIES:
        errors.append("invalid_difficulty")
    if row.get("construction_type") not in CONSTRUCTION_TYPES:
        errors.append("invalid_construction_type")
    if row.get("construction_type") == "real_case_reconstructed":
        if row.get("authenticity_level") != "C":
            errors.append("reconstructed_requires_level_c")
        if known_sources is not None and row.get("source_id") not in known_sources:
            errors.append("unknown_source_id")
    elif row.get("authenticity_level") != "D":
        errors.append("constructed_requires_level_d")
    if label == "fraud" and not row.get("decisive_evidence"):
        errors.append("fraud_missing_decisive_evidence")
    if label == "normal" and not row.get("counter_evidence"):
        errors.append("normal_missing_positive_evidence")
    if label == "insufficient" and not row.get("missing_information"):
        errors.append("insufficient_missing_information")
    if row.get("allowed_usage") != ["skill_discovery"]:
        errors.append("invalid_allowed_usage")
    if "formal_test" not in row.get("forbidden_usage", []):
        errors.append("formal_test_not_forbidden")
    return ValidationResult(not errors, errors)
