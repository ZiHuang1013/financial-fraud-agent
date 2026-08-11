from src.self_play.stage3922 import OUT, TRACKS, build_overrides, capability_map, preflight, r2_recompute, run, validate


def test_preflight_frozen_inputs():
    assert preflight()["r2_snapshot"]["agent_version"] == "Auto-R2-SAFE-INHERIT"


def test_boundary_counts_and_r2_improvement_are_evidence_based():
    rows, changes = build_overrides()
    assert len(rows) == 9 and len(changes) == 5
    result = r2_recompute(rows)
    assert result["calibrated_metrics"]["three_class_accuracy"] > result["original_metrics"]["three_class_accuracy"]


def test_six_track_map_complete_without_forcing_skills():
    rows, _ = build_overrides(); _, result = capability_map(rows)
    assert set(result["tracks"]) == set(TRACKS)
    assert all(x["validated_auto_skill_count"] == 0 for x in result["tracks"].values())


def test_run_and_validate():
    summary = run()
    assert summary["r3_status"] == "R3_READY"
    assert summary["api_calls"] == 0
    assert not validate()
    assert (OUT / "auto_r2_calibrated_base.json").exists()
