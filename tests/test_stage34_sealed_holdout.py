import json

from src.self_play import stage34_holdout


def test_sealed_holdout_refuses_second_access(monkeypatch, tmp_path):
    v4 = tmp_path / "v4"
    path = v4 / "candidate_validation/CAND-SK-006"
    path.mkdir(parents=True)
    (path / "holdout_access_log.json").write_text("{}", encoding="utf-8")
    (path / "holdout_metrics.json").write_text(
        json.dumps({"decision": "blocked_by_engineering_error"}), encoding="utf-8")
    monkeypatch.setattr(stage34_holdout, "V4", v4)

    def forbidden(*args, **kwargs):
        raise AssertionError("sealed holdout attempted an API call")

    monkeypatch.setattr(stage34_holdout, "Stage34API", forbidden)
    result = stage34_holdout.run()
    assert result["holdout_accessed"] is False
    assert result["reason"] == "sealed_holdout_already_accessed"
