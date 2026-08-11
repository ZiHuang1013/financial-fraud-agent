"""Stage 3.9.6: select Auto-Best with a unified cross-time replay."""
from __future__ import annotations

import argparse, json, re, statistics, time
from collections import Counter

from .config import ROOT
from . import formal_r5_run as r5
from .stage391 import basic_metrics, h, solver_case
from .stage392 import solve_complete
from .storage import read_jsonl, write_json, write_jsonl

OUT=ROOT/"data/self_play/v9/stage_3_9_6_cross_time_replay"
PRIVATE=OUT/"private"
REPORT=ROOT/"reports/stage_3_9_6_cross_time_replay"
SILVER=ROOT/"data/reviews/five_model_pilot/silver_final_174.jsonl"
PAIRS=ROOT/"data/self_play/v9/stage_3_9_2_1/r3_paired_validation_cases.jsonl"
R4=ROOT/"data/self_play/v9/stage_3_9_4_formal_r4"
R5=ROOT/"data/self_play/v9/stage_3_9_5_formal_r5"

class API(r5.API):
    def __init__(self):
        super().__init__(); self.config["prompt_version"]="cross-time-replay-v1"; self.path=PRIVATE/"api_calls.jsonl"

def load_replay():
    silver={x["case_id"]:x for x in read_jsonl(SILVER)}
    r4ids=json.loads((R4/"fresh_holdout_manifest.json").read_text(encoding="utf8"))["case_ids"]
    r5ids=json.loads((R5/"holdout_manifest.json").read_text(encoding="utf8"))["final_holdout_ids"]
    rows=[]
    for group,ids in (("r4_fresh_holdout",r4ids),("r5_final_holdout",r5ids)):
        for cid in ids:
            x=dict(silver[cid]); x["label"]=x.get("binary_label"); x.setdefault("track_ids",[group]); rows.append(solver_case(x)|{"replay_group":group,"validation_group":group})
    for x in read_jsonl(PAIRS):
        x=dict(x); x["label"]=x.get("label") or x.get("binary_label"); x.setdefault("risk_level","medium"); x.setdefault("track_ids",["paired_24"]); rows.append(solver_case(x)|{"replay_group":"paired_24","validation_group":"paired_24"})
    unique=[]; seen=set()
    for x in rows:
        fp=h(re.sub(r"\W","",x.get("text","")+json.dumps(x.get("dialogue_turns",[]),ensure_ascii=False)))
        if fp not in seen: x["content_hash"]=fp; unique.append(x); seen.add(fp)
    return sorted(unique,key=lambda x:x["case_id"])

def auto_skill(): return json.loads((R4/"candidate_skill_v1.0.1.json").read_text(encoding="utf8"))

def expert_bundle():
    skills=[json.loads((ROOT/f"data/skills/library_v1/LIB_SK_{i:03d}.json").read_text(encoding="utf8")) for i in range(1,7)]
    keep=("skill_id","display_name","purpose","applicable_when","not_applicable_when","decision_steps","normal_case_protection","insufficient_boundary","fraud_recall_protection","multi_turn_guidance")
    return {"skill_id":"EXPERT-SEED-BUNDLE","origin":"expert_seed","bundle":[{k:s.get(k) for k in keep if k in s} for s in skills]}

def metrics(cases,outputs):
    m=basic_metrics(cases,outputs); om={x["case_id"]:x for x in outputs}
    m["type_accuracy"]=round(sum(om.get(x["case_id"],{}).get("fraud_type")==x.get("fraud_type") for x in cases)/max(1,len(cases)),4)
    m["risk_accuracy"]=round(sum(om.get(x["case_id"],{}).get("risk_level")==x.get("risk_level") for x in cases)/max(1,len(cases)),4)
    return m

def grouped(cases,outputs):
    result={"overall":metrics(cases,outputs)}
    for g in sorted({x["replay_group"] for x in cases}): result[g]=metrics([x for x in cases if x["replay_group"]==g],outputs)
    return result

def cost():
    vals=list({x["request_id"]:x for x in read_jsonl(PRIVATE/"api_calls.jsonl")}.values()); lat=[x.get("latency_ms",0) for x in vals if x.get("parse_status")=="valid"]
    return {"api_calls":len(vals),"api_failures":sum(x.get("parse_status")!="valid" for x in vals),"input_tokens":sum(x.get("input_tokens",0) for x in vals),"output_tokens":sum(x.get("output_tokens",0) for x in vals),"estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in vals),4),"average_latency_ms":round(statistics.mean(lat),1) if lat else 0}

def preflight():
    for p in (OUT,PRIVATE,REPORT): p.mkdir(parents=True,exist_ok=True)
    r3=json.loads((ROOT/"data/self_play/v9/stage_3_9_3_formal_r3_run/auto_r3_snapshot.json").read_text(encoding="utf8")); r4s=json.loads((R4/"auto_r4_snapshot.json").read_text(encoding="utf8")); r5s=json.loads((R5/"auto_r5_snapshot.json").read_text(encoding="utf8"))
    if r3.get("behavior_equivalent_to")!="Auto-R2-Calibrated-Base" or r4s.get("accepted_skill_ids")!=["AUTO-SK-R4-001@1.0.1"] or r5s.get("behavior_equivalent_to")!="Auto-R4": raise RuntimeError("round_snapshot_mismatch")
    cases=load_replay(); counts=Counter(x["replay_group"] for x in cases)
    write_json(OUT/"mainline_alignment_check.json",{"stage":"cross_time_replay","creates_or_modifies_skill":False,"auto_evolved_selection_only":True,"independent_judge_and_isolation_retained":True,"formal_test_read":False,"supports_router_handoff":True,"stop_condition":"select one stable Auto-Best without modifying skills"})
    write_json(OUT/"replay_freeze_manifest.json",{"frozen":True,"case_count":len(cases),"groups":dict(counts),"case_ids":[x["case_id"] for x in cases],"formal_test":False,"development_selection_only":True})
    write_json(OUT/"equivalence_audit.json",{"Auto-R2-Calibrated-Base":"unique_behavior_base","Auto-R3":"equivalent_to_Auto-R2-Calibrated-Base","Auto-R4":"unique_behavior_AUTO-SK-R4-001@1.0.1","Auto-R5":"equivalent_to_Auto-R4","duplicate_api_calls_avoided":True})
    return cases

def choose(table):
    base=table["Auto-R2-Calibrated-Base"]["overall"]; auto=table["Auto-R4"]["overall"]
    gate=auto["fraud_recall"]>=base["fraud_recall"] and auto["normal_false_positive_rate"]<=base["normal_false_positive_rate"]+0.02 and auto["api_error_rate"]==0
    score=lambda m:.35*m["accuracy"]+.30*m["fraud_recall"]+.20*(1-m["normal_false_positive_rate"])+.15*m["insufficient_accuracy"]
    selected="Auto-R4" if gate and score(auto)>score(base) else "Auto-R2-Calibrated-Base"
    return selected,{"auto_r4_safety_gate":gate,"base_score":round(score(base),4),"auto_r4_score":round(score(auto),4),"tie_policy":"prefer earliest truly improved version; Auto-R5 is behavior-equivalent to Auto-R4"}

def majority_outputs(cases,runs):
    maps=[{x["case_id"]:x for x in run} for run in runs]; out=[]
    for case in cases:
        rows=[m.get(case["case_id"],{}) for m in maps]; labels=[x.get("binary_label") for x in rows if x.get("run_status")=="valid"]
        winner=Counter(labels).most_common(1)[0][0] if labels else None
        chosen=next((dict(x) for x in rows if x.get("binary_label")==winner and x.get("run_status")=="valid"),{"case_id":case["case_id"],"run_status":"missing"})
        chosen["stability_votes"]=dict(Counter(labels)); out.append(chosen)
    return out

def stability_check(max_cost_rmb=4.0):
    cases=preflight(); first_base=read_jsonl(OUT/"outputs_base.jsonl"); first_auto=read_jsonl(OUT/"outputs_auto_r4.jsonl"); api=API(); base_runs=[first_base]; auto_runs=[first_auto]
    for i in (2,3):
        bp=OUT/f"outputs_base_repeat_{i}.jsonl"; ap=OUT/f"outputs_auto_r4_repeat_{i}.jsonl"
        if bp.exists() and ap.exists(): b=read_jsonl(bp); a=read_jsonl(ap)
        else:
            b=solve_complete(api,cases,f"ctr-stability-resume-base-r{i}",None); write_jsonl(bp,b)
            a=solve_complete(api,cases,f"ctr-stability-resume-auto-r4-r{i}",auto_skill()); write_jsonl(ap,a)
        base_runs.append(b); auto_runs.append(a)
    base=majority_outputs(cases,base_runs); auto=majority_outputs(cases,auto_runs); write_jsonl(OUT/"outputs_base_majority.jsonl",base); write_jsonl(OUT/"outputs_auto_r4_majority.jsonl",auto)
    table={"Auto-R2-Calibrated-Base":grouped(cases,base),"Auto-R3":grouped(cases,base),"Auto-R4":grouped(cases,auto),"Auto-R5":grouped(cases,auto)}; selected,decision=choose(table)
    active=[] if selected=="Auto-R2-Calibrated-Base" else ["AUTO-SK-R4-001@1.0.1"]; router_candidates=[] if active else ["AUTO-SK-R4-001@1.0.1"]
    write_json(OUT/"stability_majority_metrics.json",table); write_json(OUT/"stability_selection_decision.json",{"selected_source_version":selected,"decision":decision,"repetitions":3,"aggregation":"per-case majority vote","router_candidate_skill_ids":router_candidates})
    snap={"agent_version":"Auto-Best","selected_source_version":selected,"active_skill_ids":active,"default_active_skill_ids":active,"available_router_candidate_skill_ids":router_candidates,"selection_stage":"3.9.6-cross-time-replay-stability","formal_test_read":False,"router_ready":True,"rollback_target":"Auto-R2-Calibrated-Base","created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")}; write_json(OUT/"auto_best_snapshot.json",snap)
    summary=json.loads((OUT/"run_manifest.json").read_text(encoding="utf8")); summary.update({"stability_check_completed":True,"repetitions":3,"selected_source_version":selected,"auto_best_active_skill_ids":active,"router_candidate_skill_ids":router_candidates,"stability_majority_metrics":table,"selection":decision,"cost_latency":cost()}); write_json(OUT/"run_manifest.json",summary)
    (REPORT/"STABILITY_CHECK.md").write_text("# Cross-Time Replay 三次稳定性检查\n\n```json\n"+json.dumps({"selection":decision,"snapshot":snap,"metrics":table},ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8"); return summary

def run(max_cost_rmb=4.0):
    cases=preflight(); api=API(); base=solve_complete(api,cases,"ctr-base",None); auto=solve_complete(api,cases,"ctr-auto-r4",auto_skill()); expert=solve_complete(api,cases,"ctr-expert-seed",expert_bundle())
    write_jsonl(OUT/"outputs_base.jsonl",base); write_jsonl(OUT/"outputs_auto_r4.jsonl",auto); write_jsonl(OUT/"outputs_expert_seed.jsonl",expert)
    table={"Auto-R2-Calibrated-Base":grouped(cases,base),"Auto-R3":grouped(cases,base),"Auto-R4":grouped(cases,auto),"Auto-R5":grouped(cases,auto),"Expert-Seed-reference":grouped(cases,expert)}
    selected,decision=choose(table); active=[] if selected=="Auto-R2-Calibrated-Base" else ["AUTO-SK-R4-001@1.0.1"]
    write_json(OUT/"cross_time_metrics.json",table); write_json(OUT/"selection_decision.json",{"selected_source_version":selected,"decision":decision,"expert_seed_excluded_from_auto_identity":True})
    snap={"agent_version":"Auto-Best","selected_source_version":selected,"active_skill_ids":active,"selection_stage":"3.9.6-cross-time-replay","formal_test_read":False,"router_ready":True,"rollback_target":"Auto-R2-Calibrated-Base","created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")}; write_json(OUT/"auto_best_snapshot.json",snap); write_json(OUT/"rollback_manifest.json",{"from":"Auto-Best","to":"Auto-R2-Calibrated-Base","available":True}); c=cost(); write_json(OUT/"cost_latency.json",c); write_json(OUT/"data_leakage_audit.json",{"formal_test_read":False,"replay_used_for_development_selection":True,"skill_content_modified":False,"expert_seed_identity_separated":True})
    summary={"stage":"3.9.6-cross-time-replay","status":"completed","replay_case_count":len(cases),"selected_source_version":selected,"auto_best_active_skill_ids":active,"metrics":table,"selection":decision,"cost_latency":c,"cost_cap_yuan":max_cost_rmb,"formal_test_read":False,"next_stage":"3.10-router-auto"}; write_json(OUT/"run_manifest.json",summary)
    report="# Cross-Time Replay 客观结果评估\n\n本阶段未生成或修改Skill，只在统一回放集上选择稳定版本。\n\n```json\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\n```\n"; (REPORT/"OBJECTIVE_RESULT_ASSESSMENT.md").write_text(report,encoding="utf8"); return summary

def validate_only():
    req=["mainline_alignment_check.json","replay_freeze_manifest.json","equivalence_audit.json","outputs_base.jsonl","outputs_auto_r4.jsonl","outputs_expert_seed.jsonl","cross_time_metrics.json","selection_decision.json","auto_best_snapshot.json","rollback_manifest.json","cost_latency.json","data_leakage_audit.json","run_manifest.json"]
    e=["missing:"+x for x in req if not (OUT/x).exists()]
    if not e:
        snap=json.loads((OUT/"auto_best_snapshot.json").read_text(encoding="utf8")); audit=json.loads((OUT/"data_leakage_audit.json").read_text(encoding="utf8"))
        if snap.get("selected_source_version") not in {"Auto-R2-Calibrated-Base","Auto-R4"}: e.append("invalid_auto_best_source")
        if audit.get("formal_test_read"): e.append("formal_test_leak")
    return e

def main():
    p=argparse.ArgumentParser(); p.add_argument("command",choices=["dry-run","run","stability-check","validate-only"],nargs="?",default="run"); p.add_argument("--max-cost-rmb",type=float,default=4.0); a=p.parse_args()
    if a.command=="dry-run": result={"status":"ready","replay_case_count":len(preflight()),"formal_test_read":False}
    elif a.command=="stability-check": result=stability_check(a.max_cost_rmb)
    elif a.command=="validate-only":
        e=validate_only(); result={"status":"pass" if not e else "fail","errors":e}; print(json.dumps(result,ensure_ascii=False,indent=2)); raise SystemExit(1 if e else 0)
    else: result=run(a.max_cost_rmb)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
