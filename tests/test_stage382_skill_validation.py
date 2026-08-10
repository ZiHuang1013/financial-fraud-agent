from src.self_play import stage382


def test_prepare_excludes_construction_and_has_six_skills():
    _, per_skill, probes, manifest = stage382.prepare()
    assert len(per_skill) == 6 and len(probes) == 6
    assert manifest["formal_test_read"] is False and manifest["validation_read"] is False


def test_runtime_projection_excludes_case_ids():
    _, meta = stage382.load_skills()
    for projection in meta["runtime_projections"].values():
        assert "support_case_ids" not in projection
        assert "decision_steps" in projection


def test_measure_tracks_improvement_and_regression():
    cases = {"a": {"case_id": "a", "label": "fraud", "fraud_type": "other_fraud", "risk_level": "high"}, "b": {"case_id": "b", "label": "normal", "fraud_type": "normal", "risk_level": "low"}}
    base = [{"case_id": "a", "run_status": "valid", "binary_label": "normal"}, {"case_id": "b", "run_status": "valid", "binary_label": "normal"}]
    skill = [{"case_id": "a", "run_status": "valid", "binary_label": "fraud"}, {"case_id": "b", "run_status": "valid", "binary_label": "fraud"}]
    result = stage382.measure(["a", "b"], cases, skill, base)
    assert result["improved"] == 1 and result["regressed"] == 1 and result["net_improvement"] == 0


def test_parse_error_is_not_counted_as_regression():
    cases = {"a": {"case_id": "a", "label": "normal", "fraud_type": "normal", "risk_level": "low"}}
    base = [{"case_id": "a", "run_status": "valid", "binary_label": "normal"}]
    skill = [{"case_id": "a", "run_status": "parse_error", "binary_label": "fraud"}]
    result = stage382.measure(["a"], cases, skill, base)
    assert result["regressed"] == 0 and result["api_error_rate"] == 1.0
