import json
from pathlib import Path

from src.self_play.stage33 import cases, classification, pair, revised_candidate


def test_candidate_version_and_rules():
    skill = revised_candidate()
    assert skill["version"] == "0.2.0" and skill["parent_version"] == "0.1.0"
    assert skill["status"] == "candidate"
    assert "SK002" in " ".join(skill["conflict_rules"])


def test_dataset_separation_and_balance():
    dev, hold = cases("boundary_development", 12), cases("shadow_holdout", 8)
    assert len(dev) == 36 and len(hold) == 24
    assert not ({x["case_id"] for x in dev} & {x["case_id"] for x in hold})
    assert {x["target_label"] for x in dev} == {"fraud", "normal", "insufficient"}


def test_metrics_exclude_schema_error():
    tasks = cases("shadow_holdout", 1)
    rows = [{"task_id": x["task_id"], "run_status": "valid", "binary_label": x["target_label"],
             "fraud_type": x["target_fraud_type"], "risk_level": x["target_risk_level"]} for x in tasks]
    broken = [dict(rows[0], run_status="parse_error"), *rows[1:]]
    assert classification(rows, tasks)["accuracy"] == 1
    assert classification(broken, tasks)["schema_errors"] == 1
    assert pair(broken, rows, tasks)["counts"]["improved"] == 1


def test_no_secret_and_env_ignored():
    assert "Authorization" not in json.dumps(revised_candidate())
    assert ".env" in Path(".gitignore").read_text(encoding="utf-8")
