from __future__ import annotations

from .prompts import load_prompt
from .schemas import validate_skill


def eligible_failures(judgments: list[dict]) -> list[dict]:
    return [
        x for x in judgments
        if x.get("question_valid") and not x.get("solver_correct")
        and x.get("candidate_skill_needed")
        and x.get("error_type") not in {"api_error", "parse_error", "invalid_question"}
    ]


def extract(api, failures: list[dict], existing_skills: list[dict]) -> tuple[list[dict], list[dict]]:
    failures = eligible_failures(failures)
    if not failures:
        return [], []
    result = api.call("skill_extractor", load_prompt("skill_extractor"),
                      {"confirmed_failures": failures, "existing_skills": existing_skills})
    if result["parse_status"] != "valid":
        return [], [{"agent_role": "skill_extractor", "error": result["error_type"]}]
    valid, rejected = [], []
    for row in result["parsed_response"].get("candidates", []):
        errors = validate_skill(row)
        (rejected if errors else valid).append({"row": row, "errors": errors} if errors else row)
    return valid, rejected
