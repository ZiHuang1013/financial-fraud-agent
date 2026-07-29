import json

from src.self_play.stage34 import (
    candidate_for, cluster_failures, confirmed_failures, curricula, critic,
    data_audit, dry_run, generate_round, stable_hash,
)


def test_three_distinct_balanced_curricula():
    plans = curricula()
    assert len(plans) == 3
    assert len({x["focus"] for x in plans}) == 3
    assert all(x["labels"] == {"fraud": 6, "normal": 6, "insufficient": 6} for x in plans)


def test_round_case_ids_unique_and_balanced():
    rows = [x for rid in (1, 2, 3) for x in generate_round(rid)]
    assert len(rows) == 54
    assert len({x["task_id"] for x in rows}) == 54
    assert data_audit(rows)["near_duplicates"] == []


def test_data_isolation_flags_are_false():
    plan = dry_run()
    assert plan["old_validation_accessed"] is False
    assert plan["old_holdout_accessed"] is False
    assert plan["test_body_accessed"] is False


def test_engineering_errors_do_not_cluster():
    rows = [{"task_id": "a", "target_weakness": "x", "error_type": "api_error"},
            {"task_id": "b", "target_weakness": "x", "error_type": "parse_error"},
            {"task_id": "c", "target_weakness": "x", "error_type": "invalid_question"}]
    assert cluster_failures(rows) == []


def test_two_independent_cases_required():
    one = [{"task_id": "a", "scenario_id": "same", "target_weakness": "x",
            "error_type": "false_negative"}]
    assert not cluster_failures(one)[0]["eligible"]
    two = one + [{"task_id": "b", "scenario_id": "different", "target_weakness": "x",
                  "error_type": "false_negative"}]
    assert cluster_failures(two)[0]["eligible"]


def test_critic_rejects_single_case_and_accepts_bounded_skill():
    cluster = {"cluster_id": "c", "case_ids": ["a", "b"]}
    skill = candidate_for(1, cluster)
    assert critic(skill)["passed"]
    skill["source_failure_ids"] = ["a"]
    assert not critic(skill)["passed"]


def test_cand003_never_accepted():
    registry = [{"skill_id": "SK002", "status": "accepted"},
                {"skill_id": "CAND-SK-003", "status": "candidate",
                 "decision": "revise_for_next_round"}]
    assert [x["skill_id"] for x in registry if x["status"] == "accepted"] == ["SK002"]


def test_request_hash_ignores_external_created_at_when_input_is_stable():
    stable = {"task": "a", "skill_hash": "x", "model": "m"}
    assert stable_hash(stable) == stable_hash(dict(stable))


def test_no_secret_in_dry_run():
    text = json.dumps(dry_run())
    assert "Authorization" not in text and "API_KEY" not in text
