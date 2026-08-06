import json

from src.self_play.stage36 import OUT, run_all, scaffold
from src.self_play.stage36_gate import preflight
from src.self_play.stage36_skill_extractor import candidate_status, extraction_allowed
from src.self_play.stage36_validation import development_passed, validate_case


def test_unfrozen_human_review_blocks_stage36_and_api():
    gate=preflight();assert not gate["gate_passed"] and gate["status"]=="blocked_by_human_review"
    assert not gate["external_api_calls_allowed"] and "human_review_not_frozen" in gate["errors"]


def test_run_all_is_zero_api_when_blocked():
    result=run_all();assert result["status"]=="blocked_by_human_review" and result["api_calls"]==0
    assert (OUT/"api_calls.jsonl").read_text(encoding="utf8")==""


def test_scaffold_never_reads_sealed_data_or_modifies_sk002():
    scaffold();audit=json.loads((OUT/"data_access_audit.json").read_text(encoding="utf8"));skills=json.loads((OUT/"skill_hash_audit.json").read_text(encoding="utf8"))
    assert not audit["formal_test_read"] and not audit["old_validation_run"] and not audit["old_holdout_read"]
    assert not skills["sk002_modified"]


def test_local_validator_blocks_pii_leak_and_ungrounded_evidence():
    case={"case_id":"X","generation_group":"targeted","text":"正确答案是诈骗，电话13800138000","label":"fraud","fraud_type":"other_fraud","risk_level":"high","difficulty":"Hard","decisive_evidence":["原文没有"]}
    errors=validate_case(case,[]);assert "pii_or_real_url" in errors and "label_leakage" in errors and "ungrounded_evidence" in errors


def test_skill_extraction_and_development_gates_are_strict():
    assert not extraction_allowed({"count":2,"human_or_dual_judge_confirmed":True})
    assert extraction_allowed({"count":3,"human_or_dual_judge_confirmed":True})
    assert candidate_status()=="candidate"
    assert not development_passed(4,4,4,0,0,0,0,False,True)
    assert development_passed(6,4,4,1,.01,0,.01,False,True)
