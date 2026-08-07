from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .config import ROOT
from .stage36_gate import preflight, require_ready
from .stage36_planner import dry_budget, dry_plans
from .storage import write_json, write_jsonl

OUT=ROOT/"data/self_play/v7/stage_3_6"; REPORT=ROOT/"reports/self_play/stage_3_6"
SK002=ROOT/"data/skills/SK002_v2.json"; S344=ROOT/"data/self_play/v6/stage_3_4_4"
JSONL_FILES=["targeted_candidates","untargeted_candidates","corruptor_cases","local_validation_results","local_rejected","pii_blocked","label_leakage_blocked","primary_data_judgments","secondary_data_judgments","data_judge_disagreements","data_adjudication_results","accepted_round2_cases","rejected_round2_cases","disputed_round2_cases","base_solver_outputs","sk002_solver_outputs","old_007_outputs","revised_007_outputs","old_008_outputs","revised_or_merged_008_outputs","new_candidate_outputs","skill_combination_outputs","suspected_errors","primary_error_judgments","secondary_error_judgments","error_adjudication_results","confirmed_errors","rejected_error_claims","engineering_errors","round2_error_clusters","new_candidate_skills","skill_critic_reviews","paired_comparisons","regression_cases","conflict_cases","api_calls","api_failures"]
JSON_FILES=["capability_gap_map","planner_output","challenger_prompts","duplicate_report","revised_candidate_skill_007","candidate_skill_008_decision","per_skill_metrics","combination_metrics","round_comparison_metrics","cost_latency","cache_summary","decision_results"]
REPORTS=["STAGE_3_6_REPORT","PREFLIGHT_AND_GATE_REPORT","ROUND2_PLANNER_REPORT","TARGETED_CHALLENGER_REPORT","TARGETED_VS_UNTARGETED_REPORT","ROUND2_DATA_QUALITY_AUDIT","ROUND2_ERROR_DISCOVERY_REPORT","SKILL_007_REVISION_REPORT","SKILL_008_DECISION_REPORT","NEW_CANDIDATE_SKILLS_REPORT","PER_SKILL_VALIDATION_REPORT","SKILL_COMBINATION_REPORT","REGRESSION_ANALYSIS","ROUND0_ROUND1_ROUND2_COMPARISON","COST_AND_LATENCY_REPORT","DATA_ISOLATION_AUDIT","NEXT_STAGE_READINESS"]

def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def scaffold() -> dict:
    OUT.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True);gate=preflight();targeted,control=dry_plans()
    plan={"stage":"3.6","mode":"dry_run_no_api","gate":gate,"targeted_plan":targeted,"control_plan":control,
          "budget":dry_budget(),"planned_candidate_total":90,"minimum_accepted":60,"formal_test_reads":0,
          "old_validation_runs":0,"old_holdout_reads":0,"api_calls_executed":0}
    write_json(OUT/"preflight_result.json",gate);write_json(OUT/"dry_run_plan.json",plan)
    write_json(OUT/"human_review_input_manifest.json",{"status":gate["status"],"human_confirmed_error_count":gate["human_confirmed_error_count"]})
    write_json(OUT/"input_hashes.json",gate["input_hashes"]);write_json(OUT/"targeted_generation_plan.json",targeted);write_json(OUT/"untargeted_control_plan.json",control)
    write_json(OUT/"data_access_audit.json",{"formal_test_read":False,"old_validation_run":False,"old_holdout_read":False,"external_api_calls":0})
    write_json(OUT/"skill_hash_audit.json",{"sk002_sha256":sha(SK002),"sk002_modified":False,
      "candidate_007_sha256":sha(S344/"candidate_skill_007.json"),"candidate_008_sha256":sha(S344/"candidate_skill_008.json")})
    for name in JSONL_FILES:
        path=OUT/(name+".jsonl")
        if not path.exists():write_jsonl(path,[])
    blocked={"status":"ready_for_execution" if gate["gate_passed"] else "blocked_by_review","reason":gate.get("human_errors",[])+gate.get("consensus_errors",[]),"review_basis":gate.get("review_basis","none"),"not_executed":["planner_api","challenger","judges","solver","skill_extraction","skill_validation"],"accepted_skill_created":False,"sk002_modified":False}
    for name in JSON_FILES: write_json(OUT/(name+".json"),blocked)
    write_json(OUT/"run_manifest.json",{**blocked,"stage":"3.6","engineering_scaffold_complete":True,"api_calls":0,"estimated_cost_yuan":0})
    for name in REPORTS:
        title=name.replace("_"," ");(REPORT/(name+".md")).write_text(f"# {title}\n\n3.6门禁状态：{gate["status"]}；依据：{gate.get("review_basis","none")}。工程框架和Dry Run已完成；本次未执行正式3.6 API调用。\n",encoding="utf-8")
    write_json(REPORT/"stage_3_6_metrics.json",{"status":"blocked_by_human_review","human_confirmed_errors":0,"api_calls":0,"cost_yuan":0,"formal_test_read":False,"accepted_skill_created":False})
    return plan

def run_all() -> dict:
    plan=scaffold();gate=preflight()
    if not gate["gate_passed"]: return {"status":"blocked_by_human_review","errors":gate["errors"],"api_calls":0,"cost_yuan":0,"engineering_scaffold_complete":True}
    require_ready()
    raise NotImplementedError("Gate passed: formal stage 3.6 API execution must be started in a reviewed follow-up run")

def main():
    parser=argparse.ArgumentParser()
    for name in ("preflight","dry-run","plan","generate","judge","solve","extract-skills","validate-skills","summarize","resume","run-all"):parser.add_argument("--"+name,action="store_true")
    args=parser.parse_args()
    if args.preflight: result=preflight()
    elif args.summarize and (OUT/"run_manifest.json").exists(): result=json.loads((OUT/"run_manifest.json").read_text(encoding="utf-8"))
    elif args.run_all: result=run_all()
    else: result=scaffold()
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
