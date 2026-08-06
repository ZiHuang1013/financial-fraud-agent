import json

import pytest

from src.self_play.stage351_finalize import status, validate_review
from src.self_play.stage351_review_data import blank_template, load_and_validate, prepare


def valid_review(case_id="X", role="reviewer_a"):
    return {"review_id":"R","case_id":case_id,"reviewer_role":role,"question_validity":"valid",
      "reference_label_correctness":"correct","suggested_label":"insufficient","suggested_fraud_type":"insufficient",
      "suggested_risk_level":"medium","solver_really_wrong":"yes","error_types":["false_positive"],
      "evidence_sufficiency":"sufficient","cluster_assignment":"ERR-CLUSTER-002","skill_discovery_usable":"yes",
      "change_required":"no_change","review_reason":"题面明确缺少具体操作和身份核验信息","reviewer_id":"A","review_time":"2026-08-06T08:00:00+08:00","completed":True}


def test_input_has_exactly_twelve_traceable_cases():
    rows, manifest = load_and_validate()
    assert len(rows) == 12 and manifest["unique_case_ids"] and not manifest["validation_errors"]
    assert all(x["solver_prediction"]["run_status"] == "valid" for x in rows)


def test_blank_templates_never_prefill_human_conclusions():
    rows, _ = load_and_validate(); template = blank_template(rows, "reviewer_a")
    assert len(template) == 12
    assert all(not x["completed"] and not x["suggested_label"] and not x["review_reason"] for x in template)


def test_validation_requires_reason_and_consistent_type():
    row = valid_review(); assert not validate_review(row)
    row["review_reason"] = ""; assert "missing:review_reason" in validate_review(row)
    row = valid_review(); row["suggested_label"]="fraud"; row["suggested_fraud_type"]="not_applicable"
    assert "fraud_type_required" in validate_review(row)


def test_prepare_is_zero_api_and_not_frozen(tmp_path):
    prepare()
    from src.self_play.stage351_review_data import OUT
    frozen=json.loads((OUT/"frozen_manifest.json").read_text(encoding="utf8"))
    audit=json.loads((OUT/"data_access_audit.json").read_text(encoding="utf8"))
    assert frozen["status"] == "not_frozen" and audit["external_api_calls"] == 0
    assert not audit["formal_test_read"] and not audit["old_validation_run"] and not audit["old_holdout_read"]


def test_unfinished_reviews_block_freeze():
    state=status(); assert state["status"] == "awaiting_human_review"
