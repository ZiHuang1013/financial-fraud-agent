from __future__ import annotations

from .prompts import load_prompt
from .schemas import validate_judgment


def judge_batch(api, items: list[dict]) -> tuple[list[dict], list[dict]]:
    result = api.call("judge", load_prompt("judge"), {"items": items})
    if result["parse_status"] != "valid":
        return [], [{"agent_role": "judge", "error": result["error_type"]}]
    valid, rejected = [], []
    for row in result["parsed_response"].get("judgments", []):
        errors = validate_judgment(row)
        (rejected if errors else valid).append({"row": row, "errors": errors} if errors else row)
    return valid, rejected
