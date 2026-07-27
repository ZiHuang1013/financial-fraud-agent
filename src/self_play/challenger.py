from __future__ import annotations

from .prompts import load_prompt
from .schemas import validate_task


def generate(api, specifications: list[dict], existing_texts: set[str]) -> tuple[list[dict], list[dict]]:
    result = api.call("challenger", load_prompt("challenger"), {"specifications": specifications})
    if result["parse_status"] != "valid":
        return [], [{"agent_role": "challenger", "error": result["error_type"]}]
    rows = result["parsed_response"].get("tasks", [])
    valid, rejected = [], []
    for row in rows:
        errors = validate_task(row, existing_texts)
        (rejected if errors else valid).append({"row": row, "errors": errors} if errors else row)
    return valid, rejected
