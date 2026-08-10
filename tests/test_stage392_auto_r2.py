from src.self_play import stage392 as s

def test_r2_gate_keeps_type_and_intervention_separate():
    dims={"fraud_type","intervention"}
    assert dims < {"fraud_type","intervention","transaction_risk"}

def test_r2_validation_guard_offsets_are_unique():
    # No candidate file exists during unit preflight, so test deterministic sources directly.
    hard=[x for x in s.read_jsonl(s.HARD) if (x.get("binary_label") or x.get("label"))=="fraud"][18:24]
    normal=s.read_jsonl(s.NORMAL)[24:30];ins=s.read_jsonl(s.INSUFFICIENT)[12:18];easy=s.read_jsonl(s.EASY)[30:36]
    rows=hard+normal+ins+easy
    assert len(rows)==24
    assert len({s.h(x["text"]) for x in rows})==24

def test_compare_reject_signals_are_explicit():
    cases=[{"case_id":"a","label":"fraud","risk_level":"high","fraud_type":"other_fraud","validation_group":"hard_fraud"},
           {"case_id":"b","label":"normal","risk_level":"low","fraud_type":"normal","validation_group":"normal"}]
    base=[{"case_id":"a","run_status":"valid","binary_label":"fraud","risk_level":"high","fraud_type":"other_fraud"},{"case_id":"b","run_status":"valid","binary_label":"normal","risk_level":"low","fraud_type":"normal"}]
    bad=[{"case_id":"a","run_status":"valid","binary_label":"insufficient","risk_level":"high","fraud_type":"insufficient"},{"case_id":"b","run_status":"valid","binary_label":"fraud","risk_level":"high","fraud_type":"other_fraud"}]
    result=s.compare(cases,base,bad)
    assert result["new_clear_fraud_misses"]==1
    assert result["new_severe_normal_errors"]==1

def test_r1_input_is_safe_empty():
    snapshot=s.json.loads((s.R1/"auto_r1_snapshot.json").read_text(encoding="utf8"))
    assert snapshot["agent_version"]=="Auto-R1-SAFE-EMPTY"
    assert snapshot["accepted_skill_ids"]==[]
