from src.data_governance.stage341 import build_ledger, construction_class, dry_run


def test_ledger_has_174_unique_hashed_cases():
    ledger, _ = build_ledger()
    assert len(ledger) == 174
    assert len({x["case_id"] for x in ledger}) == 174
    assert all(len(x["text_sha256"]) == 64 for x in ledger)


def test_unknown_and_synthetic_are_not_authoritative_real():
    assert construction_class({"construction_type": "unknown"})[0] == "unknown"
    assert construction_class({"construction_type": "synthetic"})[0] == "synthetic"
    assert construction_class({"construction_type": "public_case_rewritten"})[0] == (
        "real_case_reconstructed"
    )


def test_used_development_data_is_not_recommended_as_sealed():
    ledger, _ = build_ledger()
    assert not any(
        x["recommended_split"] == "sealed_evaluation"
        and (x["used_in_development"] or x["used_in_prompt_revision"])
        for x in ledger
    )


def test_disputes_are_routed_to_review_and_duplicates_are_not_deleted():
    ledger, duplicates = build_ledger()
    assert all(
        x["recommended_split"] == "needs_review"
        for x in ledger if x["human_review_status"] == "disputed"
    )
    assert duplicates["automatic_deletion"] is False


def test_dry_run_declares_zero_external_calls_and_sealed_isolation():
    plan = dry_run()
    assert plan["external_api_calls"] == 0
    assert plan["sealed_test_body_accessed"] is False
    assert plan["old_validation_executed"] is False
    assert plan["old_shadow_holdout_executed"] is False
    assert plan["cand_sk006_holdout_executed"] is False
