from src.self_play.sk002_diagnostics import compare_saved_stage34, summarize


def test_saved_stage34_cases_align_and_partition():
    rows, metrics = compare_saved_stage34()
    assert len(rows) == 54
    assert len({x["case_id"] for x in rows}) == 54
    assert sum(metrics["counts"].values()) == 54


def test_engineering_errors_are_not_counted_as_model_regressions():
    rows = [
        {
            "change_result": "engineering_error",
            "target_label": "fraud",
            "round_id": 1,
            "probe_type": "hard",
            "base_to_sk002_transition": "error->error",
            "skill_changed_answer": False,
            "base_correct": False,
            "sk002_correct": False,
            "base_type_correct": False,
            "sk002_type_correct": False,
            "base_risk_correct": False,
            "sk002_risk_correct": False,
        }
    ]
    metrics = summarize(rows)
    assert metrics["api_or_schema_errors"] == 1
    assert metrics["counts"].get("regressed", 0) == 0


def test_improved_and_regressed_are_computed_from_saved_predictions():
    rows, metrics = compare_saved_stage34()
    improved = sum(x["change_result"] == "improved" for x in rows)
    regressed = sum(x["change_result"] == "regressed" for x in rows)
    assert improved == metrics["counts"].get("improved", 0)
    assert regressed == metrics["counts"].get("regressed", 0)
