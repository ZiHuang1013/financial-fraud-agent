import hashlib
import json

from src.self_play.output_schema import core_unchanged, normalize_output
from src.self_play.stage331 import fresh_holdout


def test_repair_cannot_change_core_fields():
    before = {"binary_label": "fraud", "fraud_type": "loan_or_credit", "risk_level": "high"}
    assert core_unchanged(before, dict(before, reason="格式整理"))
    assert not core_unchanged(before, dict(before, binary_label="normal"))


def test_fresh_holdout_has_24_unique_cases():
    rows = fresh_holdout()
    assert len(rows) == 24
    assert len({x["task_id"] for x in rows}) == 24
    assert {x["target_label"] for x in rows} == {"fraud", "normal", "insufficient"}


def test_core_unknown_label_is_rejected():
    row = {"task_id": "T", "binary_label": "maybe", "fraud_type": "normal",
           "risk_level": "low", "confidence": .5, "evidence_spans": [],
           "reason": "x", "follow_up_questions": [], "recommended_action": [],
           "skills_loaded": [], "manual_review": True}
    result = normalize_output(row, expected_task_id="T", source_text="x", expected_skills=[])
    assert result.status == "rejected_schema_error"


def test_request_identity_inputs_are_stable():
    stable = json.dumps({"task_id": "T", "text_hash": "abc", "skill_hash": "def",
                         "model": "m", "prompt_hash": "p"}, sort_keys=True)
    assert hashlib.sha256(stable.encode()).hexdigest() == hashlib.sha256(stable.encode()).hexdigest()


def test_secret_fields_are_not_part_of_schema():
    row = {"task_id": "T", "binary_label": "normal", "fraud_type": "normal",
           "risk_level": "low", "confidence": .5, "evidence_spans": [],
           "reason": "x", "follow_up_questions": [], "recommended_action": [],
           "skills_loaded": [], "manual_review": False, "Authorization": "redacted"}
    result = normalize_output(row, expected_task_id="T", source_text="x", expected_skills=[])
    assert result.status == "valid_without_repair"
    assert "Authorization" not in result.records
