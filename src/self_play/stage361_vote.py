from __future__ import annotations

from collections import Counter

LABELS={"fraud","normal","insufficient"};RISKS={"low","medium","high"};CLUSTERS={"ERR-CLUSTER-001","ERR-CLUSTER-002","ERR-CLUSTER-003","new_cluster_candidate","no_model_error"}
TYPES={"impersonated_customer_service","loan_or_credit","fake_investment","impersonated_acquaintance_or_leader","task_rebate","impersonated_law_enforcement","phishing_or_account_takeover","ticket_game_virtual_goods","other_fraud","normal","insufficient"}
ERRORS={"false_positive","false_negative","false_normal","false_insufficient","wrong_fraud_type","wrong_risk_level","evidence_grounding_error","missed_late_risk","overreacted_to_risk_word","ignored_verified_normal_evidence","identity_verification_failure","insufficient_boundary_failure","no_error","question_invalid","label_problem","other"}

def validate_vote(v,case):
    e=[];required=("case_id","question_valid","question_validity_confidence","reference_label_correct","recommended_label","recommended_fraud_type","recommended_risk_level","solver_correct","solver_error_types","evidence_grounded","decisive_evidence_sufficient","suggested_cluster","skill_discovery_usable","confidence","evidence_quotes","reason")
    if any(k not in v for k in required):e.append("missing_field")
    if v.get("case_id")!=case["case_id"]:e.append("case_id_mismatch")
    if v.get("recommended_label") not in LABELS:e.append("bad_label")
    if v.get("recommended_fraud_type") not in TYPES:e.append("bad_type")
    if v.get("recommended_risk_level") not in RISKS:e.append("bad_risk")
    if v.get("suggested_cluster") not in CLUSTERS:e.append("bad_cluster")
    if not set(v.get("solver_error_types",[]))<=ERRORS:e.append("bad_error_type")
    if not 0<=float(v.get("confidence",-1))<=1:e.append("bad_confidence")
    if any(q not in case["text"] for q in v.get("evidence_quotes",[])):e.append("ungrounded_quote")
    if v.get("recommended_label")=="normal" and v.get("recommended_fraud_type")!="normal":e.append("label_type_mismatch")
    if v.get("recommended_label")=="insufficient" and v.get("recommended_fraud_type")!="insufficient":e.append("label_type_mismatch")
    if v.get("recommended_label")=="fraud" and v.get("recommended_fraud_type") in {"normal","insufficient"}:e.append("label_type_mismatch")
    if v.get("solver_correct") and any(x not in {"no_error","label_problem","question_invalid"} for x in v.get("solver_error_types",[])):e.append("solver_error_contradiction")
    return sorted(set(e))

def top(votes,key):
    c=Counter(v[key] for v in votes);value,count=c.most_common(1)[0];return value,count,dict(c)

def decide(case,votes):
    n=len(votes);fields={k:top(votes,k) for k in ("question_valid","reference_label_correct","recommended_label","recommended_fraud_type","recommended_risk_level","solver_correct","suggested_cluster","skill_discovery_usable")};avg=sum(float(x["confidence"]) for x in votes)/max(1,n);err=Counter(y for x in votes for y in x.get("solver_error_types",[]));cons=[k for k,v in err.items() if v>=3 and k!="no_error"];minor=[k for k,v in err.items() if v==2]
    q=fields["question_valid"];ref=fields["reference_label_correct"];lab=fields["recommended_label"];sol=fields["solver_correct"]
    rejected=n>=3 and (q==(False,q[1],q[2]) or ref==(False,ref[1],ref[2]))
    rejected=n>=3 and ((q[0] is False and q[1]>=3) or (ref[0] is False and ref[1]>=3) or (sol[0] is True and sol[1]>=3))
    high=n==5 and q[0] is True and q[1]>=4 and ref[0] is True and ref[1]>=4 and lab[1]>=4 and sol[0] is False and sol[1]>=4 and avg>=.75 and not rejected
    majority=not high and not rejected and n==5 and q[0] is True and q[1]>=3 and ref[0] is True and ref[1]>=3 and lab[1]>=3 and sol[0] is False and sol[1]>=3
    category="high_confidence_consensus_error" if high else "majority_consensus_error" if majority else "rejected_error_claim" if rejected else "disputed"
    return {"case_id":case["case_id"],"category":category,"valid_vote_count":n,"field_votes":{k:{"winner":v[0],"count":v[1],"distribution":v[2]} for k,v in fields.items()},"average_confidence":round(avg,4),"consensus_error_types":cons,"minority_error_types":minor,"returned_models":[x["returned_model"] for x in votes],"reference_case":case}
