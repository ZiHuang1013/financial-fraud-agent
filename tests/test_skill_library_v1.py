import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/skills/library_v1"


def test_library_has_six_unapproved_candidates():
    skills = [json.loads((OUT / f"LIB_SK_00{i}.json").read_text(encoding="utf-8")) for i in range(1, 7)]
    assert len({x["skill_id"] for x in skills}) == 6
    assert all(x["status"] == "candidate" and not x["formal_test_validated"] and not x["production_ready"] for x in skills)


def test_roles_are_isolated_and_high_impact_action_is_constrained():
    for i in range(1, 7):
        skill = json.loads((OUT / f"LIB_SK_00{i}.json").read_text(encoding="utf-8"))
        assert not set(skill["construction_case_ids"]) & set(skill["development_case_ids"])
        assert any("生成式模型单独冻结" in x for x in skill["prohibited_actions"])


def test_manifest_records_no_api_or_test_access():
    manifest = json.loads((OUT / "data_usage_manifest.json").read_text(encoding="utf-8"))
    assert manifest["formal_test_read"] is False
    assert manifest["holdout_read"] is False
    assert manifest["source_skill_hashes_before"] == manifest["source_skill_hashes_after"]


def test_shared_cases_keep_one_global_data_role():
    assignments = [json.loads(x) for x in (OUT / "skill_case_assignments.jsonl").read_text(encoding="utf-8").splitlines() if x]
    roles = {}
    for row in assignments:
        roles.setdefault(row["case_id"], set()).add(row["data_role"])
    assert all(len(value) == 1 for value in roles.values())
