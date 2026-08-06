from __future__ import annotations

DIRECTIONS = ["boundary", "normal_protection", "hard_risk", "multi_turn", "customer_service", "investment_rebate", "loan_credit", "phishing_takeover", "platform_trade"]


def dry_plans() -> tuple[dict, dict]:
    targeted = {"group": "targeted", "planned_candidates": 72, "minimum_per_priority_cluster": 12,
                "required_labels": ["fraud", "normal", "insufficient"], "hard_min_rate": .4, "multi_turn_min_rate": .3}
    control = {"group": "untargeted_control", "planned_candidates": 18, "directions": DIRECTIONS,
               "must_not_receive_error_cluster_details": True}
    return targeted, control


def build_plan(human_errors: list[dict]) -> dict:
    if not human_errors: raise ValueError("human_confirmed_errors_required")
    return {"round_id": "SELF-EVO-R2", "human_confirmed_error_count": len(human_errors),
            "priority_clusters": [], "skill_actions": [], "budget_plan": dry_budget(),
            "stop_conditions": ["budget_90_percent", "quality_gate_failure", "api_failure_spike"]}


def dry_budget() -> dict:
    return {"budget_yuan": 8, "estimated_cost_yuan": 4.5, "worst_case_yuan": 8,
            "planned_calls": {"planner": 1, "challenger": 10, "corruptor": 2, "data_judges": 12,
                              "solver": 80, "error_judges": 8, "skill_extractor": 3, "skill_critic": 3},
            "concurrency": 4, "timeout_seconds": 180, "retry_count": 3, "cache": "stable_request_id"}
