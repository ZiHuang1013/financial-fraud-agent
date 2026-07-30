import json

from src.self_play.stage343 import (
    cluster_errors, dry_run, error_types, solver_payload,
    skill_directions, validate_input,
)


def test_input_is_exactly_150_and_isolated():
    rows, manifest = validate_input()
    assert len(rows) == 150
    assert manifest["disputed_overlap"] == 0
    assert manifest["rejected_overlap"] == 0
    assert not manifest["validation_errors"]


def test_solver_payload_contains_no_hidden_design():
    rows, _ = validate_input()
    payload = solver_payload(rows[:2], "test")
    forbidden = {
        "label", "fraud_type", "risk_level", "decisive_evidence",
        "counter_evidence", "missing_information", "curriculum_id",
        "target_weakness", "blueprint_id",
    }
    assert all(not (forbidden & set(item)) for item in payload["items"])
    assert set(payload["items"][0]) == {"task_id", "text", "dialogue_turns"}


def test_api_and_parse_errors_are_not_model_error_clusters():
    case, _ = validate_input()
    assert error_types(case[0], {"run_status": "api_error"}) == ["api_error"]
    assert error_types(case[0], {"run_status": "parse_error"}) == ["parse_error"]
    clusters = cluster_errors([])
    assert clusters == []


def test_skill_direction_requires_three_confirmed_errors():
    rows, _ = validate_input()
    small = [{
        "case_id": rows[i]["case_id"], "curriculum_id": rows[i]["curriculum_id"],
        "expected_label": rows[i]["label"], "expected_fraud_type": rows[i]["fraud_type"],
        "error_types": ["wrong_risk_level"], "root_cause": "risk",
    } for i in range(2)]
    clusters = cluster_errors(small)
    assert not clusters[0]["eligible_for_skill"]
    assert skill_directions(clusters, rows) == []


def test_dry_run_stays_under_budget():
    plan = dry_run()
    assert plan["estimated_cost_upper_yuan"] <= plan["budget_yuan"]
    assert plan["formal_test_reads"] == 0


def test_stage343_outputs_parse_if_present():
    from src.self_play.stage343 import OUT
    for path in OUT.glob("*.json"):
        json.loads(path.read_text(encoding="utf-8-sig"))
    for path in OUT.glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                json.loads(line)
