"""Offline validator for the frozen Stage 3.9.0 protocol.

It intentionally uses only the standard library and never opens formal-test content.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "configs" / "stage_3_9_0"
SCHEMA_DIR = ROOT / "schemas" / "stage_3_9_0"

CONFIG_FILES = {
    "tracks": "banking_tracks.yaml",
    "roles": "agent_roles.yaml",
    "spaces": "data_spaces.yaml",
    "protocol": "evolution_protocol.yaml",
    "policy": "acceptance_policy.yaml",
    "rounds": "round_plan.yaml",
}
SCHEMA_FILES = [
    "challenger_case.schema.json", "solver_output.schema.json",
    "data_judge.schema.json", "error_judge.schema.json",
    "failure_cluster.schema.json", "skill_proposal.schema.json",
    "auto_skill.schema.json", "skill_critic.schema.json",
    "replay_result.schema.json", "round_manifest.schema.json",
]
EIGHT_STEPS = [
    "track_and_boundary_freeze", "challenger_generation", "data_judge_review",
    "current_solver_answer", "dual_error_judge_confirmation",
    "failure_clustering_and_auto_skill_proposal",
    "skill_critic_and_isolated_validation", "agent_update_and_historical_replay",
]


def load_json_document(path: Path) -> dict:
    # JSON is a strict YAML subset; .yaml files stay dependency-free and deterministic.
    return json.loads(path.read_text(encoding="utf-8"))


def validate_protocol() -> list[str]:
    errors: list[str] = []
    docs = {}
    for key, filename in CONFIG_FILES.items():
        path = CONFIG_DIR / filename
        if not path.exists():
            errors.append(f"missing config: {path}")
            continue
        try:
            docs[key] = load_json_document(path)
        except Exception as exc:  # pragma: no cover - diagnostic path
            errors.append(f"invalid config {filename}: {exc}")
    for filename in SCHEMA_FILES:
        path = SCHEMA_DIR / filename
        if not path.exists():
            errors.append(f"missing schema: {path}")
            continue
        try:
            schema = load_json_document(path)
            if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
                errors.append(f"schema draft missing: {filename}")
            if schema.get("type") != "object" or not schema.get("required"):
                errors.append(f"schema lacks object/required contract: {filename}")
        except Exception as exc:
            errors.append(f"invalid schema {filename}: {exc}")
    if errors or len(docs) != len(CONFIG_FILES):
        return errors

    if {x["id"] for x in docs["tracks"]["tracks"]} != {f"T{i}" for i in range(1, 7)}:
        errors.append("banking tracks must be exactly T1..T6")
    required_roles = {"challenger", "data_judge_a", "data_judge_b", "solver",
                      "error_judge_a", "error_judge_b", "failure_clusterer",
                      "skill_proposer", "skill_generator", "skill_critic", "replay_evaluator"}
    if not required_roles.issubset({x["id"] for x in docs["roles"]["roles"]}):
        errors.append("required isolated agent roles are incomplete")
    spaces = {x["id"]: x for x in docs["spaces"]["spaces"]}
    if not spaces.get("formal_test", {}).get("sealed"):
        errors.append("formal_test must be sealed")
    if spaces.get("formal_test", {}).get("content_access") != "forbidden_until_protocol_and_router_frozen":
        errors.append("formal_test access boundary is not frozen")
    if docs["protocol"].get("complete_round_steps") != EIGHT_STEPS:
        errors.append("complete evolution loop must contain the frozen eight ordered steps")
    if docs["protocol"].get("stage_3_9_0_is_evolution_round") is not False:
        errors.append("3.9.0 must not be marked as an evolution round")
    if docs["protocol"].get("expert_seed_origin") == docs["protocol"].get("auto_skill_origin"):
        errors.append("Expert-Seed and Auto-Evolved origins must differ")
    if docs["protocol"].get("separation_rule") != "fraud_judgment_transaction_risk_and_intervention_are_independent":
        errors.append("fraud, risk and intervention separation missing")
    rounds = docs["rounds"]["rounds"]
    transitions = [(r["input_solver"], r["output_solver"]) for r in rounds]
    if transitions != [("Base", "Auto-R1"), ("Auto-R1", "Auto-R2"), ("Auto-R2", "Auto-R3")]:
        errors.append("round transitions must be Base -> R1 -> R2 -> R3")
    if any(not r.get("requires_complete_eight_step_loop") for r in rounds):
        errors.append("every round must require the complete eight-step loop")
    if docs["rounds"]["replay_stage"]["candidates"] != ["Base", "Auto-R1", "Auto-R2", "Auto-R3"]:
        errors.append("Cross-Time Replay candidate versions are incomplete")
    rules = docs["policy"].get("acceptance_rules", {})
    if not rules.get("fixed_errors_must_exceed_new_errors") or not rules.get("requires_complete_lineage"):
        errors.append("skill acceptance/lineage gates are incomplete")
    if not docs["policy"].get("rollback_rules"):
        errors.append("rollback policy missing")
    return errors


def round_is_complete(manifest: dict) -> bool:
    status = manifest.get("step_status", {})
    return manifest.get("completed") is True and all(status.get(step) == "completed" for step in EIGHT_STEPS)


def auto_skill_can_be_accepted(skill: dict) -> bool:
    if skill.get("origin") != "auto_evolved":
        return False
    if not skill.get("source_case_ids") or not skill.get("source_cluster_ids"):
        return False
    summary = skill.get("validation_summary", {})
    return (
        skill.get("status") == "accepted"
        and summary.get("critic_decision") == "accept"
        and summary.get("fixed_errors", 0) > summary.get("new_errors", 0)
        and summary.get("isolated_fixes", 0) >= 1
        and summary.get("new_clear_fraud_misses", 0) == 0
        and summary.get("severe_normal_interventions", 0) == 0
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    errors = validate_protocol()
    result = {"stage": "3.9.0", "offline_only": True, "status": "pass" if not errors else "fail", "errors": errors}
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else f"stage 3.9.0 protocol: {result['status']} ({len(errors)} errors)")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
