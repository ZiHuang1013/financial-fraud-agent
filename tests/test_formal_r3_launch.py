from src.self_play.formal_rounds import OUT, preflight, run, validate


def test_preflight_uses_calibrated_empty_start():
    result = preflight()
    assert result["base"]["agent_version"] == "Auto-R2-Calibrated-Base"
    assert result["base"]["new_skill_count"] == 0


def test_launch_is_deterministic_and_not_training():
    first = run(); first_seal = (OUT / "launch_seal.json").read_bytes()
    second = run(); second_seal = (OUT / "launch_seal.json").read_bytes()
    assert first == second and first_seal == second_seal
    assert first["r3_self_evolution_completed"] is False
    assert first["api_calls"] == 0


def test_launch_validation_passes():
    run()
    assert validate() == []
