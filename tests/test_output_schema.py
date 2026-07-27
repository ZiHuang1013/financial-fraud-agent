import pytest

from src.self_play.output_schema import normalize_output

TEXT = "官方客服提示不要提供验证码"


def good():
    return {"task_id": "T1", "binary_label": "normal", "fraud_type": "normal",
            "risk_level": "low", "confidence": .9, "evidence_spans": ["官方客服"],
            "reason": "可核验", "follow_up_questions": [], "recommended_action": [],
            "skills_loaded": [], "manual_review": False}


def norm(row):
    return normalize_output(row, expected_task_id="T1", source_text=TEXT, expected_skills=[])


@pytest.mark.parametrize("field,value,status", [
    ("confidence", "0.85", "locally_normalized"),
    ("confidence", "85%", "locally_normalized"),
    ("recommended_action", "停止", "locally_normalized"),
    ("follow_up_questions", "是否核验", "locally_normalized"),
    ("manual_review", "true", "locally_normalized"),
    ("manual_review", "false", "locally_normalized"),
    ("binary_label", "正常", "locally_normalized"),
    ("risk_level", "低风险", "locally_normalized"),
    ("fraud_type", "正常交易", "locally_normalized"),
    ("confidence", 2, "rejected_schema_error"),
    ("fraud_type", "未知类型", "rejected_schema_error"),
    ("task_id", "wrong", "rejected_schema_error"),
    ("evidence_spans", "官方客服", "locally_normalized"),
    ("evidence_spans", ["不存在"], "rejected_schema_error"),
    ("manual_review", None, "rejected_schema_error"),
])
def test_field_cases(field, value, status):
    row = good(); row[field] = value
    assert norm(row).status == status


@pytest.mark.parametrize("missing", ["binary_label", "fraud_type", "risk_level",
                                     "confidence", "reason", "skills_loaded"])
def test_missing_fields(missing):
    row = good(); row.pop(missing)
    assert norm(row).status == "rejected_schema_error"


def test_standard_and_extra_and_empty_arrays():
    assert norm(good()).status == "valid_without_repair"
    row = good(); row["extra"] = 1
    assert norm(row).status == "valid_without_repair"
    row = good(); row["evidence_spans"] = []
    assert norm(row).status == "valid_without_repair"


def test_markdown_and_surrounding_text():
    raw = "说明\n```json\n" + __import__("json").dumps(good()) + "\n```\n结束"
    assert norm(raw).status == "valid_without_repair"


def test_invalid_and_truncated_json():
    assert norm("not json").status == "rejected_schema_error"
    assert norm('{"task_id":"T1"').status == "rejected_schema_error"


def test_conflicts():
    row = good(); row["binary_label"] = "insufficient"
    assert norm(row).status == "rejected_core_conflict"
    row = good(); row["binary_label"] = "normal"; row["fraud_type"] = "fake_investment"
    assert norm(row).status == "rejected_core_conflict"


def test_skill_dedup_and_mismatch():
    row = good(); row["skills_loaded"] = ["X", "X"]
    result = normalize_output(row, expected_task_id="T1", source_text=TEXT, expected_skills=["X"])
    assert result.status == "locally_normalized"
    assert result.value["skills_loaded"] == ["X"]


def test_irreversible_mojibake_is_warning_not_fabricated_evidence():
    row = good(); row["evidence_spans"] = ["坏�字"]
    result = norm(row)
    assert result.status == "transport_warning"
    assert result.value["evidence_spans"] == []
