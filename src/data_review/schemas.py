LABELS = {"fraud", "normal", "insufficient"}
TYPES = {
    "impersonated_customer_service", "fake_investment", "task_rebate",
    "impersonated_acquaintance_or_leader", "impersonated_law_enforcement",
    "loan_or_credit", "phishing_or_account_takeover", "ticket_game_virtual_goods",
    "romance_or_trust_fraud", "ai_impersonation", "other_fraud", "normal", "insufficient",
}
RISKS = {"low", "medium", "high"}
DECISIONS = {"accept", "revise", "reject", "needs_human_review"}


def validate_review(row: dict, reviewer: str) -> list[str]:
    errors = []
    required = {
        "case_id", "reviewer_id", "review_type", "original_label", "reviewed_label",
        "original_fraud_type", "reviewed_fraud_type", "original_risk_level",
        "reviewed_risk_level", "confidence", "decision", "reasons", "recommended_changes",
    }
    if missing := required - set(row): errors.append("missing:" + ",".join(sorted(missing)))
    if row.get("reviewer_id") != f"AI_REVIEWER_{reviewer}": errors.append("wrong_reviewer")
    if row.get("review_type") != "independent_ai_review": errors.append("wrong_review_type")
    if row.get("reviewed_label") not in LABELS: errors.append("bad_label")
    if row.get("reviewed_fraud_type") not in TYPES: errors.append("bad_type")
    if row.get("reviewed_risk_level") not in RISKS: errors.append("bad_risk")
    if row.get("decision") not in DECISIONS: errors.append("bad_decision")
    try:
        if not 0 <= float(row.get("confidence")) <= 1: errors.append("bad_confidence")
    except (TypeError, ValueError): errors.append("bad_confidence")
    if "human_reviewed" in str(row).lower(): errors.append("false_human_claim")
    return errors
