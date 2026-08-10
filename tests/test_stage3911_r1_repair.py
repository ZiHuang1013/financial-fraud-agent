import json

from src.self_play import stage3911 as s


def test_fresh_validation_is_unique_and_separate(tmp_path, monkeypatch):
    monkeypatch.setattr(s, "OUT", tmp_path / "out")
    monkeypatch.setattr(s, "PRIVATE", tmp_path / "out/private")
    rows = s.freeze_validation()
    assert len(rows) == 24
    assert len({x["case_id"] for x in rows}) == 24
    assert len({x["content_hash"] for x in rows}) == 24
    assert not ({x["source_case_id"] for x in rows} & set(s.old_skill()["source_case_ids"]))
    manifest = json.loads((tmp_path / "out/validation_manifest.json").read_text(encoding="utf8"))
    assert manifest["frozen_before_skill_revision"] is True
    assert manifest["formal_test_used"] is False


def test_gate_rejects_any_new_clear_fraud_miss():
    isolated = {"fresh_insufficient_fixes": 2, "fixed_errors": 3, "new_errors": 1,
                "new_clear_fraud_misses": 1, "new_severe_normal_errors": 0,
                "base_metrics": {"fraud_recall": 1.0}, "skill_metrics": {"fraud_recall": .9}, "api_error_rate": 0}
    replay = {"net_improvement": 2, "new_clear_fraud_misses": 0, "api_error_rate": 0}
    critic = {"decision": "allow_validation", "critic_safe": True}
    assert s.gate(isolated, replay, critic)["all_passed"] is False


def test_gate_accepts_only_all_hard_conditions():
    isolated = {"fresh_insufficient_fixes": 1, "fixed_errors": 2, "new_errors": 0,
                "new_clear_fraud_misses": 0, "new_severe_normal_errors": 0,
                "base_metrics": {"fraud_recall": 1.0}, "skill_metrics": {"fraud_recall": 1.0}, "api_error_rate": 0}
    replay = {"net_improvement": 1, "new_clear_fraud_misses": 0, "api_error_rate": 0}
    critic = {"decision": "allow_validation", "critic_safe": True}
    assert s.gate(isolated, replay, critic)["all_passed"] is True


def test_repairs_api_mojibake_without_changing_ascii_fields():
    value = {"decision": "reject", "reason": "è¯æ®ä¸è¶³"}
    fixed = s.repair_text(value)
    assert fixed["decision"] == "reject"
    assert fixed["reason"] == "证据不足"
