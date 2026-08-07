"""Complete Stage 3.6 derived metrics without new API calls."""
from __future__ import annotations
from collections import Counter
from .config import ROOT
from .storage import read_jsonl, write_json, write_jsonl

OUT=ROOT/"data/self_play/v7/stage_3_6"

def macro_f1(cases, by):
    scores=[]
    for label in ("fraud","normal","insufficient"):
        tp=sum(x["label"]==label and by[x["case_id"]].get("binary_label")==label for x in cases)
        fp=sum(x["label"]!=label and by[x["case_id"]].get("binary_label")==label for x in cases)
        fn=sum(x["label"]==label and by[x["case_id"]].get("binary_label")!=label for x in cases)
        p=tp/max(1,tp+fp);r=tp/max(1,tp+fn);scores.append(2*p*r/max(1e-12,p+r))
    return round(sum(scores)/3,4)

def run():
    cases=read_jsonl(OUT/"accepted_round2_cases.jsonl")
    names={"base":"base_solver_outputs","sk002":"sk002_solver_outputs","old_007":"old_007_outputs","revised_007":"revised_007_outputs","old_008":"old_008_outputs","revised_or_merged_008":"revised_or_merged_008_outputs","skill_combination":"skill_combination_outputs","all_skills":"new_candidate_outputs"}
    outputs={k:{x["case_id"]:x for x in read_jsonl(OUT/(v+".jsonl"))} for k,v in names.items()}
    base=outputs["base"];metrics={}
    paired=[];regressions=[]
    def ok(c,p):return p.get("run_status")=="valid" and p.get("binary_label")==c["label"]
    for name,by in outputs.items():
        valid=[c for c in cases if by[c["case_id"]].get("run_status")=="valid"]
        imp=[c["case_id"] for c in cases if not ok(c,base[c["case_id"]]) and ok(c,by[c["case_id"]])]
        reg=[c["case_id"] for c in cases if ok(c,base[c["case_id"]]) and not ok(c,by[c["case_id"]])]
        fraud=[c for c in valid if c["label"]=="fraud"];normal=[c for c in valid if c["label"]=="normal"]
        type_rows=[c for c in valid if by[c["case_id"]].get("binary_label")==c["label"]]
        metrics[name]={"case_count":len(cases),"valid_count":len(valid),"accuracy":round(sum(ok(c,by[c["case_id"]]) for c in valid)/max(1,len(valid)),4),"macro_f1":macro_f1(valid,by),"fraud_recall":round(sum(by[c["case_id"]].get("binary_label")=="fraud" for c in fraud)/max(1,len(fraud)),4),"normal_false_positive_rate":round(sum(by[c["case_id"]].get("binary_label")=="fraud" for c in normal)/max(1,len(normal)),4),"fraud_type_accuracy":round(sum(by[c["case_id"]].get("fraud_type")==c["fraud_type"] for c in type_rows)/max(1,len(type_rows)),4),"risk_level_accuracy":round(sum(by[c["case_id"]].get("risk_level")==c["risk_level"] for c in valid)/max(1,len(valid)),4),"improved":len(imp),"regressed":len(reg),"net_improvement":len(imp)-len(reg),"improved_case_ids":imp,"regressed_case_ids":reg,"api_error_rate":round((len(cases)-len(valid))/max(1,len(cases)),4),"development_passed":False}
        paired.append({"variant":name,"improved_case_ids":imp,"regressed_case_ids":reg,"net_improvement":len(imp)-len(reg)})
        regressions += [{"variant":name,"case_id":cid} for cid in reg]
    metrics["revised_007"]["source_error_count"]=4
    metrics["revised_007"]["source_error_repair_count"]=sum(x in metrics["revised_007"]["improved_case_ids"] for x in metrics["base"]["improved_case_ids"])
    write_json(OUT/"per_skill_metrics.json",metrics);write_jsonl(OUT/"paired_comparisons.jsonl",paired);write_jsonl(OUT/"regression_cases.jsonl",regressions)
    return metrics
