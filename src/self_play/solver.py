from __future__ import annotations

import json

from .prompts import load_prompt
from .schemas import validate_solver


def solve(api, task: dict, skills: list[dict] | None = None) -> dict:
    skills = skills or []
    prompt = load_prompt("solver_skill" if skills else "solver_base")
    if skills:
        prompt += "\n\n实际加载的 Skill：\n" + json.dumps(skills, ensure_ascii=False)
    expected = list(dict.fromkeys(x["skill_id"] for x in skills))
    result = api.call("solver", prompt, {"task_id": task["task_id"], "case_text": task["case_text"],
                                         "skills_loaded": expected})
    if result["parse_status"] != "valid":
        return {"task_id": task["task_id"], "run_status": "api_error",
                "error_type": result["error_type"], "skills_loaded": expected}
    row = result["parsed_response"]
    errors = validate_solver(row, task["case_text"], expected)
    row["run_status"] = "valid" if not errors else "parse_error"
    row["validation_errors"] = errors
    row["requested_model"] = result["requested_model"]
    row["returned_model"] = result["returned_model"]
    return row

