from __future__ import annotations

import json
from pathlib import Path


def validation_gate(decisions: list[dict], frozen_manifest: Path, access_log: Path) -> tuple[bool, str]:
    if not frozen_manifest.exists():
        return False, "candidate_not_frozen"
    if not any(x.get("development_gate_passed") for x in decisions):
        return False, "no_candidate_passed_development_gate"
    if access_log.exists() and json.loads(access_log.read_text(encoding="utf-8")).get("validation_accessed"):
        return False, "validation_already_accessed"
    return True, "gate_passed"


def confirmed_failure(primary: dict, secondary: dict | None, solver: dict,
                      source_kind: str = "challenger") -> bool:
    return bool(
        source_kind == "challenger"
        and solver.get("run_status") == "valid"
        and primary.get("question_valid") and secondary
        and not primary.get("solver_correct") and not secondary.get("solver_correct")
        and primary.get("error_type") == secondary.get("error_type")
        and primary.get("candidate_skill_needed") is True
        and secondary.get("candidate_skill_needed") is True
    )


def cluster_eligible(task_ids: list[str], scenario_ids: list[str]) -> bool:
    return len(set(task_ids)) >= 2 and len(set(scenario_ids)) >= 2
