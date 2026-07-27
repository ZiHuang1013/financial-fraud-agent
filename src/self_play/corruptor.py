from __future__ import annotations

from .prompts import load_prompt
from .schemas import contains_pii, validate_corruption


def corrupt(api, plans: list[dict]) -> tuple[list[dict], list[dict]]:
    result = api.call("corruptor", load_prompt("corruptor"), {"corruption_plans": plans})
    if result["parse_status"] != "valid":
        return [], [{"agent_role": "corruptor", "error": result["error_type"]}]
    accepted, blocked = [], []
    for row in result["parsed_response"].get("corrupted_tasks", []):
        errors = validate_corruption(row)
        if row.get("corruption_type") == "privacy_violation" or contains_pii(row.get("corrupted_case_text", "")):
            errors.append("blocked_before_external_judge")
        (blocked if errors else accepted).append({"row": row, "errors": errors} if errors else row)
    return accepted, blocked
