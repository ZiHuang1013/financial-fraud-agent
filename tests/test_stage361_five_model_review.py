import json
from src.self_play.stage36_gate import preflight as stage36_preflight
from src.self_play.stage361 import INPUT, OUT, preflight
from src.self_play.stage361_review import PROMPT
from src.self_play.stage361_vote import decide, validate_vote
from src.self_play.storage import read_jsonl

def vote(model="m1",**changes):
 row={"case_id":"X","question_valid":True,"question_validity_confidence":.9,"reference_label_correct":True,"recommended_label":"insufficient","recommended_fraud_type":"insufficient","recommended_risk_level":"medium","solver_correct":False,"solver_error_types":["false_positive","insufficient_boundary_failure"],"evidence_grounded":True,"decisive_evidence_sufficient":False,"suggested_cluster":"ERR-CLUSTER-002","skill_discovery_usable":True,"confidence":.9,"evidence_quotes":["证据"],"reason":"题面证据不足","returned_model":model};row.update(changes);return row
def case():return {"case_id":"X","text":"证据仍不完整","reference_label":"insufficient"}

def test_input_is_exactly_twelve_unique_traceable_cases():
 r=preflight();assert r["passed"] and r["count"]==12 and r["unique_case_ids"]
 assert all(x["solver_prediction"]["run_status"]=="valid" for x in read_jsonl(INPUT))

def test_actual_audit_contains_five_distinct_returned_models():
 a=json.loads((OUT/"model_availability_check.json").read_text(encoding="utf8"));returned=[x["returned_model"] for x in a]
 assert len(returned)==len(set(returned))==5 and all(x["test_request_success"] for x in a)

def test_models_are_independent_and_other_answers_are_forbidden():
 assert "其他模型" in PROMPT and "不得参考" in PROMPT
 calls=read_jsonl(OUT/"api_calls.jsonl");review=[x for x in calls if "batch" in x["task_id"]]
 assert len({x["requested_model"] for x in review})==5

def test_schema_grounding_and_label_type_are_strict():
 assert not validate_vote(vote(),case())
 assert "ungrounded_quote" in validate_vote(vote(evidence_quotes=["不存在"]),case())
 assert "label_type_mismatch" in validate_vote(vote(recommended_label="normal",recommended_fraud_type="insufficient"),case())

def test_four_of_five_is_high_confidence():
 votes=[vote(f"m{i}") for i in range(4)]+[vote("m5",solver_correct=True,solver_error_types=["no_error"])]
 assert decide(case(),votes)["category"]=="high_confidence_consensus_error"

def test_three_of_five_is_majority():
 votes=[vote(f"m{i}") for i in range(3)]+[vote("m4",solver_correct=True,solver_error_types=["no_error"]),vote("m5",solver_correct=True,solver_error_types=["no_error"])]
 assert decide(case(),votes)["category"]=="majority_consensus_error"

def test_fewer_than_five_valid_votes_cannot_be_high_confidence():
 assert decide(case(),[vote(f"m{i}") for i in range(4)])["category"]=="disputed"

def test_excluded_categories_never_enter_frozen_set():
 frozen={x["case_id"] for x in read_jsonl(OUT/"frozen_skill_discovery_errors.jsonl")}
 excluded={x["case_id"] for n in ("rejected_error_claims.jsonl","disputed_cases.jsonl","majority_consensus_errors.jsonl") for x in read_jsonl(OUT/n)}
 assert frozen and not frozen&excluded

def test_manifest_is_not_human_review_and_gate_uses_consensus():
 m=json.loads((OUT/"frozen_manifest.json").read_text(encoding="utf8"));assert m["status"]=="five_model_consensus_frozen" and not m["human_review_completed"] and len(set(m["returned_models"]))==5
 gate=stage36_preflight();assert gate["gate_passed"] and gate["review_basis"]=="five_model_consensus" and gate["consensus_error_count"]==6

def test_no_sealed_data_or_skill_mutation():
 a=json.loads((OUT/"data_access_audit.json").read_text(encoding="utf8"));assert not a["formal_test_read"] and not a["old_validation_run"] and not a["old_holdout_read"] and not a["skills_modified"]

def test_request_ids_are_unique_and_cacheable():
 ids=[x["request_id"] for x in read_jsonl(OUT/"api_calls.jsonl")];assert len(ids)==len(set(ids))
