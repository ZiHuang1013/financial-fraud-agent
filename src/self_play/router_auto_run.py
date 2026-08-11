"""Stage 3.10 offline evaluation of no/all/routed Skill loading."""
from __future__ import annotations
import argparse,json,time
from collections import Counter
from .config import ROOT
from .cross_time_replay import load_replay,grouped
from .storage import read_jsonl,write_json,write_jsonl
from src.router.auto_skill_router import route,SKILL_ID

CTR=ROOT/"data/self_play/v9/stage_3_9_6_cross_time_replay"
OUT=ROOT/"data/self_play/v9/stage_3_10_router_auto"; REPORT=ROOT/"reports/stage_3_10_router_auto"

def preflight():
    for p in (OUT,REPORT):p.mkdir(parents=True,exist_ok=True)
    snap=json.loads((CTR/"auto_best_snapshot.json").read_text(encoding="utf8"))
    if SKILL_ID not in snap.get("available_router_candidate_skill_ids",[]):raise RuntimeError("router_candidate_not_frozen")
    write_json(OUT/"mainline_alignment_check.json",{"stage":"3.10-router-auto","creates_or_modifies_skill":False,"input_agent":"Auto-Best","candidate_skill_id":SKILL_ID,"formal_test_read":False,"supports_pre_transaction_app":True,"stop_condition":"freeze router or rollback to no_skill"})
    return load_replay()

def errors(cases,outputs):
    om={x["case_id"]:x for x in outputs};return [{"case_id":x["case_id"],"expected":x["label"],"predicted":om[x["case_id"]].get("binary_label"),"replay_group":x["replay_group"]} for x in cases if om[x["case_id"]].get("binary_label")!=x["label"]]

def run():
    cases=preflight(); base=read_jsonl(CTR/"outputs_base_majority.jsonl"); allskill=read_jsonl(CTR/"outputs_auto_r4_majority.jsonl"); bm={x["case_id"]:x for x in base};am={x["case_id"]:x for x in allskill}; decisions=[]; routed=[]
    for case in cases:
        d=route(case.get("text",""),case.get("dialogue_turns"),case.get("transaction_signals"),case.get("terminal_signals"));d.update({"case_id":case["case_id"],"replay_group":case["replay_group"]});decisions.append(d);src=am if d["action"]=="load" else bm;row=dict(src[case["case_id"]]);row["router_decision"]=d;row["skills_loaded"]=d["skill_ids"];routed.append(row)
    table={"no_skill":grouped(cases,base),"all_skill":grouped(cases,allskill),"routed_skill":grouped(cases,routed)}; b=table["no_skill"]["overall"];r=table["routed_skill"]["overall"]
    gate=r["fraud_recall"]>=b["fraud_recall"] and r["normal_false_positive_rate"]<=b["normal_false_positive_rate"] and r["accuracy"]>b["accuracy"] and r["insufficient_accuracy"]>b["insufficient_accuracy"] and r["api_error_rate"]<=b["api_error_rate"]
    load_count=sum(x["action"]=="load" for x in decisions); reasons=Counter(x["reason_code"] for x in decisions)
    write_jsonl(OUT/"router_decisions.jsonl",decisions);write_jsonl(OUT/"routed_outputs.jsonl",routed);write_json(OUT/"three_arm_metrics.json",table);write_json(OUT/"error_cases.json",{k:errors(cases,v) for k,v in {"no_skill":base,"all_skill":allskill,"routed_skill":routed}.items()})
    contract={"version":"router-auto-v1","input_agent":"Auto-Best","candidate_skill_ids":[SKILL_ID],"max_loaded_skills":1,"priority":["hard_risk_do_not_load","verified_normal_do_not_load","ambiguity_load","default_do_not_load"],"formal_test_validated":False};write_json(OUT/"router_contract.json",contract)
    snap={"agent_version":"Router-Auto","parent_agent":"Auto-Best","router_version":"router-auto-v1","default_skill_ids":[],"routed_skill_ids":[SKILL_ID] if gate else [],"gate_passed":gate,"status":"frozen_for_formal_test" if gate else "rollback_to_no_skill","load_rate":round(load_count/len(cases),4),"formal_test_read":False,"created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")};write_json(OUT/"router_auto_snapshot.json",snap);write_json(OUT/"rollback_manifest.json",{"from":"Router-Auto","to":"Auto-Best-no-skill","available":True});write_json(OUT/"data_leakage_audit.json",{"formal_test_read":False,"reused_cross_time_outputs":True,"new_api_calls":0,"skill_modified":False,"replay_is_development_selection":True})
    summary={"stage":"3.10-router-auto","status":"completed","case_count":len(cases),"three_arm_metrics":table,"router_gate_passed":gate,"load_count":load_count,"load_rate":round(load_count/len(cases),4),"reason_counts":dict(reasons),"new_api_calls":0,"formal_test_read":False,"next_stage":"freeze_and_run_formal_test_once" if gate else "router_error_analysis"};write_json(OUT/"run_manifest.json",summary)
    (REPORT/"OBJECTIVE_RESULT_ASSESSMENT.md").write_text("# Router-Auto客观结果评估\n\n```json\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8");return summary

def validate_only():
    req=["mainline_alignment_check.json","router_decisions.jsonl","routed_outputs.jsonl","three_arm_metrics.json","error_cases.json","router_contract.json","router_auto_snapshot.json","rollback_manifest.json","data_leakage_audit.json","run_manifest.json"]
    e=["missing:"+x for x in req if not(OUT/x).exists()]
    if not e and json.loads((OUT/"data_leakage_audit.json").read_text(encoding="utf8"))["formal_test_read"]:e.append("formal_test_leak")
    return e

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["dry-run","run","validate-only"],nargs="?",default="run");a=p.parse_args()
    if a.command=="dry-run":result={"status":"ready","case_count":len(preflight()),"formal_test_read":False}
    elif a.command=="validate-only":
        e=validate_only();result={"status":"pass" if not e else "fail","errors":e};print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(1 if e else 0)
    else:result=run()
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()

