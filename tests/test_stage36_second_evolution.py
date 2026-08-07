import json

from src.self_play.stage36 import OUT, run_all, scaffold
from src.self_play.stage36_gate import preflight
from src.self_play.stage36_skill_extractor import candidate_status, extraction_allowed
from src.self_play.stage36_validation import development_passed, validate_case


def test_five_model_consensus_opens_gate_without_faking_human_review():
    gate=preflight(); assert gate["gate_passed"] and gate["review_basis"]=="five_model_consensus"
    assert gate["five_model_consensus_frozen"] and not gate["human_review_frozen"]


def test_gate_uses_only_six_high_confidence_cases():
    assert preflight()["consensus_error_count"]==6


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

def test_local_validator_rejects_non_string_text_without_crashing():
    case={"case_id":"X2","generation_group":"targeted","text":["bad"],"label":"fraud","fraud_type":"other_fraud","risk_level":"high","difficulty":"Hard"}
    assert validate_case(case,[]) == ["schema_text_not_string"]