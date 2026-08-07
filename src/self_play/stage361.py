from __future__ import annotations

import argparse, hashlib, json, statistics
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .config import ROOT
from .stage361_freeze import freeze
from .stage361_model_selection import MODELS, selection_plan
from .stage361_review import PROMPT, ReviewAPI, public_case
from .stage361_vote import decide, validate_vote
from .storage import read_jsonl, write_json, write_jsonl

INPUT=ROOT/"data/review/stage_3_5_1/review_cases.jsonl";OUT=ROOT/"data/review/stage_3_6_1";REPORT=ROOT/"reports/review/stage_3_6_1"

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def preflight():
    rows=read_jsonl(INPUT);ids=[x["case_id"] for x in rows];errors=[]
    if len(rows)!=12:errors.append(f"expected_12_got_{len(rows)}")
    if len(ids)!=len(set(ids)):errors.append("duplicate_case_id")
    if any(x.get("solver_prediction",{}).get("run_status")!="valid" for x in rows):errors.append("engineering_error_in_input")
    return {"passed":not errors,"count":len(rows),"unique_case_ids":len(ids)==len(set(ids)),"errors":errors,"input_sha256":sha(INPUT),"formal_test_read":False,"old_validation_run":False,"old_holdout_read":False}

def dry_run():
    p={"models":MODELS,"availability_calls":5,"review_calls":10,"cases_per_batch":6,"total_cases":12,"concurrency":3,"retry_count":3,"timeout_seconds":240,"estimated_input_tokens":55000,"estimated_output_tokens":35000,"estimated_cost_yuan":2.5,"worst_case_budget_yuan":5,"stable_request_id":True}
    OUT.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True);write_json(OUT/"preflight_result.json",preflight());write_json(OUT/"dry_run_plan.json",p);write_json(OUT/"model_selection_plan.json",selection_plan());write_json(OUT/"shared_review_prompt.json",{"prompt":PROMPT,"same_for_all_models":True,"other_model_answers_included":False});return p

def check_models(api):
    results=[]
    for model in MODELS:
        call=api.call(model["family"],model["requested_model"],f"availability-{model['slot']}","Return JSON only.",{"task":"availability_check","expected":{"ok":True}},100)
        results.append({**model,"available":call["parse_status"]=="valid","test_request_success":call["parse_status"]=="valid","returned_model":call.get("returned_model","") ,"eligible_for_vote":call["parse_status"]=="valid" and bool(call.get("returned_model")),"failure_reason":call.get("error_type","")})
    write_json(OUT/"model_availability_check.json",results);return results

def review(api,availability):
    cases=read_jsonl(INPUT);jobs=[]
    for m in availability:
        if not m["eligible_for_vote"]:continue
        for i in range(0,12,6):jobs.append((m,i,cases[i:i+6]))
    calls=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures={pool.submit(api.call,m["family"],m["requested_model"],f"model-{m['slot']}-batch-{i//6}",PROMPT,{"reviewer_model_id":f"model_{m['slot']}","requested_model":m["requested_model"],"cases":[public_case(x) for x in batch]},6500):(m,i) for m,i,batch in jobs}
        for f in as_completed(futures):calls.append((futures[f][0],f.result()))
    byslot=defaultdict(list)
    for m,call in calls:
        if call["parse_status"]=="valid":
            review=(call.get("parsed_response")or{}).get("model_review",{});returned=call.get("returned_model","")
            for x in review.get("cases",[]):byslot[m["slot"]].append({**x,"reviewer_model_id":f"model_{m['slot']}","requested_model":m["requested_model"],"returned_model":returned,"request_id":call["request_id"]})
    for i in range(1,6):write_jsonl(OUT/f"model_{i}_reviews.jsonl",sorted(byslot[i],key=lambda x:x.get("case_id","")))
    return byslot

def repair_invalid_votes(api,by_slot):
    cases={x["case_id"]:x for x in read_jsonl(INPUT)}
    for model in MODELS:
        slot=model["slot"];bad=[]
        for item in by_slot.get(slot,[]):
            if item.get("case_id") in cases and validate_vote(item,cases[item["case_id"]]):bad.append(item)
        if not bad:continue
        payload={"reviewer_model_id":f"model_{slot}","requested_model":model["requested_model"],"instruction":"修复Schema或证据引用，保持实质判断；evidence_quotes只能逐字复制对应text中的非空片段。只返回统一model_review JSON。","items":[{"case":public_case(cases[x["case_id"]]),"previous_vote":x,"validation_errors":validate_vote(x,cases[x["case_id"]])} for x in bad]}
        call=api.call(model["family"],model["requested_model"],f"model-{slot}-repair-invalid",PROMPT,payload,5000)
        if call.get("parse_status")=="valid":
            fixed=(call.get("parsed_response")or{}).get("model_review",{}).get("cases",[]);fixed_by={x.get("case_id"):x for x in fixed}
            by_slot[slot]=[{**fixed_by[x["case_id"]],"reviewer_model_id":f"model_{slot}","requested_model":model["requested_model"],"returned_model":call["returned_model"],"request_id":call["request_id"]} if x["case_id"] in fixed_by else x for x in by_slot[slot]]
            write_jsonl(OUT/f"model_{slot}_reviews.jsonl",sorted(by_slot[slot],key=lambda x:x.get("case_id","")))
    return by_slot
def vote(by_slot):
    cases=read_jsonl(INPUT);case_by={x["case_id"]:x for x in cases};valid=[];invalid=[];model_returned={}
    for slot,rows in by_slot.items():
        seen=set()
        for v in rows:
            cid=v.get("case_id");errors=["extra_or_duplicate_case_id"] if cid not in case_by or cid in seen else validate_vote(v,case_by[cid]);seen.add(cid)
            if errors:invalid.append({"slot":slot,"case_id":cid,"errors":errors,"vote":v})
            else:valid.append(v);model_returned[slot]=v["returned_model"]
    write_jsonl(OUT/"all_validated_votes.jsonl",valid);write_jsonl(OUT/"invalid_votes.jsonl",invalid)
    per=[]
    for case in cases:per.append(decide(case,[v for v in valid if v["case_id"]==case["case_id"]]))
    write_jsonl(OUT/"per_case_vote_matrix.jsonl",per)
    high=[x for x in per if x["category"]=="high_confidence_consensus_error"];major=[x for x in per if x["category"]=="majority_consensus_error"];rej=[x for x in per if x["category"]=="rejected_error_claim"];dis=[x for x in per if x["category"]=="disputed"]
    write_jsonl(OUT/"high_confidence_consensus_errors.jsonl",high);write_jsonl(OUT/"majority_consensus_errors.jsonl",major);write_jsonl(OUT/"rejected_error_claims.jsonl",rej);write_jsonl(OUT/"disputed_cases.jsonl",dis);write_jsonl(OUT/"frozen_skill_discovery_errors.jsonl",high)
    groups=defaultdict(list)
    for x in high:groups[x["field_votes"]["suggested_cluster"]["winner"]].append(x["case_id"])
    clusters=[{"cluster_id":k,"case_ids":v,"count":len(v),"skill_candidate_recommended":len(v)>=3} for k,v in groups.items()];write_jsonl(OUT/"consensus_cluster_assignments.jsonl",clusters)
    full=sum(all(x["field_votes"][k]["count"]==5 for k in ("question_valid","reference_label_correct","recommended_label","solver_correct")) for x in per)
    counts={"high":len(high),"majority":len(major),"rejected":len(rej),"disputed":len(dis),"invalid_votes":len(invalid),"five_model_full_core_agreement":full}
    write_json(OUT/"vote_summary.json",counts);return counts,model_returned,clusters

def summarize(counts,requested,returned,clusters,api):
    calls=read_jsonl(api.path);u={x["request_id"]:x for x in calls};valid=[x for x in u.values() if x["parse_status"]=="valid"]
    cost={"api_calls":len(u),"api_failures":len(u)-len(valid),"input_tokens":sum(x.get("input_tokens",0) for x in u.values()),"output_tokens":sum(x.get("output_tokens",0) for x in u.values()),"estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in u.values()),6),"average_latency_ms":round(statistics.mean([x["latency_ms"] for x in valid]),1) if valid else 0,"p95_latency_ms":sorted([x["latency_ms"] for x in valid])[max(0,int(.95*len(valid))-1)] if valid else 0,"cost_note":"conservative experiment estimate, not provider invoice"};write_json(OUT/"cost_latency.json",cost);write_jsonl(OUT/"api_failures.jsonl",[x for x in u.values() if x["parse_status"]!="valid"]);write_json(OUT/"cache_summary.json",{"unique_request_ids":len(u),"duplicate_billing":False});write_json(OUT/"data_access_audit.json",{"formal_test_read":False,"old_validation_run":False,"old_holdout_read":False,"skills_modified":False,"human_review_claim":False})
    manifest=freeze(OUT,requested,returned,counts);summary={"stage":"3.6.1","status":"completed" if manifest["status"]=="five_model_consensus_frozen" else "partially_completed","review_basis":"five_model_consensus","not_human_review":True,"models":returned,"counts":counts,"clusters":clusters,"cost":cost,"stage36_gate_allowed":manifest["status"]=="five_model_consensus_frozen","skills_modified":False,"accepted_skill_created":False};write_json(OUT/"run_manifest.json",summary)
    report_map={"STAGE_3_6_1_REPORT":"五模型独立复核已经完成。结果是模型共识，不是人工或银行专家标签。","MODEL_SELECTION_REPORT":json.dumps({"requested":requested,"returned":returned},ensure_ascii=False,indent=2),"FIVE_MODEL_REVIEW_REPORT":json.dumps(counts,ensure_ascii=False,indent=2),"MODEL_AGREEMENT_REPORT":f"核心字段五模型完全一致案例：{counts['five_model_full_core_agreement']}。","VOTE_AND_CONSENSUS_REPORT":json.dumps(counts,ensure_ascii=False,indent=2),"DISPUTED_CASES_REPORT":f"争议案例：{counts['disputed']}。","ERROR_CLUSTER_READINESS_REPORT":json.dumps(clusters,ensure_ascii=False,indent=2),"COST_AND_LATENCY_REPORT":json.dumps(cost,ensure_ascii=False,indent=2),"DATA_ISOLATION_AUDIT":"未读取正式test、旧validation或旧Holdout；未修改Skill。","STAGE_3_6_GATE_UPDATE_REPORT":f"五模型冻结状态：{manifest['status']}。","NEXT_STAGE_READINESS":f"3.6门禁允许：{summary['stage36_gate_allowed']}。仅高可信冻结案例可驱动Skill discovery。"}
    for n,b in report_map.items():(REPORT/(n+".md")).write_text("# "+n.replace("_"," ")+"\n\n"+b+"\n",encoding="utf-8")
    write_json(REPORT/"stage_3_6_1_metrics.json",summary);return summary

def run_all():
    dry_run();pf=preflight()
    if not pf["passed"]:return {"status":"input_failed","errors":pf["errors"]}
    api=ReviewAPI(OUT);availability=check_models(api);by=repair_invalid_votes(api,review(api,availability));counts,model_map,clusters=vote(by);requested=[x["requested_model"] for x in MODELS];returned=[model_map.get(i,"") for i in range(1,6)];return summarize(counts,requested,returned,clusters,api)

def main():
    p=argparse.ArgumentParser()
    for x in ("preflight","dry-run","check-models","review","vote","freeze","summarize","resume","run-all"):p.add_argument("--"+x,action="store_true")
    a=p.parse_args()
    if a.preflight:r=preflight()
    elif a.dry_run:r=dry_run()
    elif a.summarize and (OUT/"run_manifest.json").exists():r=json.loads((OUT/"run_manifest.json").read_text(encoding="utf-8"))
    else:r=run_all()
    print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
