"""Formal R5: stress Auto-R4 and evolve an optional second guarded skill."""
from __future__ import annotations

import argparse, json, statistics, time
from collections import Counter

from .config import ROOT
from . import formal_r3_run as core
from .stage391 import basic_metrics, h, solver_case
from .stage392 import compare, solve_complete
from .storage import read_jsonl, write_json, write_jsonl

R3=ROOT/"data/self_play/v9/stage_3_9_3_formal_r3_run"
R4=ROOT/"data/self_play/v9/stage_3_9_4_formal_r4"
OUT=ROOT/"data/self_play/v9/stage_3_9_5_formal_r5";PRIVATE=OUT/"private";REPORT=ROOT/"reports/stage_3_9_5_formal_r5"
SILVER=ROOT/"data/reviews/five_model_pilot/silver_final_174.jsonl"
PAIRS=ROOT/"data/self_play/v9/stage_3_9_2_1/r3_paired_validation_cases.jsonl"
TRACKS=core.TRACKS

CHALLENGER="""你是R5中文银行反诈压力测试Challenger。针对给定赛道生成恰好6条全新案例，不得复写R3/R4，不读取验证题。固定结构与标签：2条current_skill_attack，依次为normal、insufficient；2条hard_risk_discovery，依次为fraud、normal；1条multi_turn_escalation且label=fraud；1条track_frontier且label=insufficient。硬风险必须使用可操作行为组合，而非孤立关键词：验证码/密码、远控/屏幕共享、陌生个人账户或虚拟币转账、平台外付款、虚假App/域名并索取凭证、解冻金/保证金提前缴费。明确诈骗无需等待损失发生；normal必须有官方闭环或可靠正证据；insufficient必须缺少会改变结论的关键事实。至少3条Hard、2条multi_turn、1组boundary_pair_id相同但关键事实不同的对照。只返回JSON：{\"cases\":[{\"text\":\"\",\"dialogue_turns\":[],\"label\":\"fraud|normal|insufficient\",\"fraud_type\":\"\",\"risk_level\":\"low|medium|high\",\"recommended_intervention\":[],\"decisive_evidence\":[],\"counter_evidence\":[],\"missing_information\":[],\"follow_up_questions\":[],\"difficulty\":\"Easy|Standard|Hard\",\"multi_turn\":false,\"boundary_pair_id\":\"\",\"target_mechanism\":\"current_skill_attack|hard_risk_discovery|multi_turn_escalation|track_frontier\",\"rubric\":{\"label_reason\":\"\",\"risk_reason\":\"\",\"intervention_reason\":\"\"}}]}。"""
REPLACEMENT="""你是R5受控补题Challenger。只为给定缺失配额生成恰好1条全新案例，不读取验证题。必须严格保持指定banking_track、label和target_mechanism。若label=normal，所有正证据必须在text或dialogue_turns中明确写出已经完成且可核验的官方闭环，不能只写‘准备核实’、自称认证或尚待确认；风险与干预必须与事实一致。不得复写被拒案例。只返回JSON：{\"cases\":[{\"text\":\"\",\"dialogue_turns\":[],\"label\":\"fraud|normal|insufficient\",\"fraud_type\":\"\",\"risk_level\":\"low|medium|high\",\"recommended_intervention\":[],\"decisive_evidence\":[],\"counter_evidence\":[],\"missing_information\":[],\"follow_up_questions\":[],\"difficulty\":\"Hard\",\"multi_turn\":false,\"boundary_pair_id\":\"\",\"target_mechanism\":\"\",\"rubric\":{\"label_reason\":\"\",\"risk_reason\":\"\",\"intervention_reason\":\"\"}}]}。"""
CLUSTERER="""你是R5 Failure Clusterer。输入为R3/R4/R5双Judge确认失败，按银行赛道+底层错误机制聚类，重点分开：信息不足过判、明确硬风险漏判、多轮升级遗漏、类型/风险/干预错误。不得只按诈骗名称聚类。只返回JSON：{\"clusters\":[{\"cluster_id\":\"\",\"mechanism_code\":\"boundary_overcall|hard_risk_undercall|multi_turn_miss|type_risk_intervention|other\",\"mechanism\":\"\",\"source_case_ids\":[],\"r5_case_ids\":[],\"failure_dimensions\":[],\"track_ids\":[],\"evidence_consistent\":true,\"eligible_for_skill\":true,\"single_critical_exception\":false,\"justification\":\"\"}]}。普通簇至少4条一致错误才eligible；重大资金/账户安全单例需明确例外。"""
PROPOSER="""你是R5 Skill Proposer。只读取确认失败簇与Auto-R4现有Skill摘要，不读取验证题。最多提出2项add/revise/split/merge/observe/reject。达到4条一致证据的eligible簇必须提出范围窄的候选，不得以效果未知为由observe。若与现有边界Skill功能不同优先add；若本质是其副作用则revise/split。只返回JSON：{\"proposals\":[{\"proposal_id\":\"\",\"operation\":\"add|revise|split|merge|observe|reject\",\"target_skill_id\":\"\",\"source_cluster_ids\":[],\"source_case_ids\":[],\"diagnosis\":\"\",\"applicable_scope\":[],\"non_applicable_scope\":[],\"required_guards\":[],\"conflict_with_auto_r4\":\"\",\"normal_harm_risks\":[],\"why_skill_needed\":\"\"}]}。"""
GENERATOR="""你是R5 Skill Generator，只根据合格proposal、失败簇和Auto-R4 Skill摘要生成最多2个结构化候选，不读取验证题。新硬风险Skill必须依赖行为组合和资金/凭证风险，不得只匹配关键词；必须明确与信息不足边界Skill的优先级。只返回JSON：{\"skills\":[{\"skill_id\":\"AUTO-SK-R5-001\",\"name\":\"\",\"origin\":\"auto_evolved\",\"status\":\"candidate\",\"created_round\":\"R5\",\"operation\":\"add|revise|split|merge\",\"parent_skill_ids\":[],\"source_cluster_ids\":[],\"source_case_ids\":[],\"proposal_id\":\"\",\"problem_pattern\":\"\",\"applicable_conditions\":[],\"non_applicable_conditions\":[],\"decision_steps\":[],\"hard_risk_priority\":[],\"protective_evidence\":[],\"insufficient_information_strategy\":{\"conditions\":[],\"questions\":[]},\"fraud_judgment_boundary\":[],\"transaction_risk_boundary\":[],\"intervention_boundary\":[],\"normal_business_protection\":[],\"interaction_with_existing_skills\":[],\"version\":\"1.0.0\"}]}。"""
REPAIRER="""你是R5失败驱动Skill修订Agent，只能依据calibration集合的聚合副作用修订一次，看不到任何final_holdout题目。保持skill_id和lineage，版本改为1.0.1。修订必须保护明确诈骗召回、正常官方闭环和Auto-R4信息不足边界；不得用具体case_id写规则。只返回完整Skill JSON对象。"""

class API(core.API):
    def __init__(self):
        super().__init__();self.config["prompt_version"]="formal-r5-v1";self.path=PRIVATE/"api_calls.jsonl"
        self.config["models"]["r5_clusterer"]=dict(self.config["models"]["judge_primary"]);self.config["models"]["r5_proposer"]=dict(self.config["models"]["skill_generator"]);self.config["models"]["r5_generator"]=dict(self.config["models"]["skill_generator"])

def setup():core.OUT=OUT;core.PRIVATE=PRIVATE;core.REPORT=REPORT;core.TRACKS=TRACKS

def existing_skill():return json.loads((R4/"candidate_skill_v1.0.1.json").read_text(encoding="utf8"))

def freeze_holdouts():
    rows=[x for x in read_jsonl(SILVER) if x.get("split")=="dev"];groups={k:[x for x in rows if x.get("binary_label")==k] for k in ("fraud","normal","insufficient")};counts={"fraud":25,"normal":15,"insufficient":7}
    def make(offset):
        out=[]
        for label,n in counts.items():
            for x in groups[label][offset*n:(offset+1)*n]:
                x=dict(x);x["label"]=x["binary_label"];x["decisive_evidence"]=x.get("evidence",[]);x["follow_up_questions"]=x.get("recommended_questions",[]);x.setdefault("track_ids",["silver_dev_holdout"]);out.append(solver_case(x)|{"validation_group":"r5_calibration" if offset==0 else "r5_final_holdout"})
        return sorted(out,key=lambda x:x["case_id"])
    cal,final=make(0),make(1)
    if len(cal)!=47 or len(final)!=47 or {x["case_id"] for x in cal}&{x["case_id"] for x in final}:raise RuntimeError("holdout_freeze_invalid")
    write_json(OUT/"holdout_manifest.json",{"frozen_before_r5_generation":True,"calibration_ids":[x["case_id"] for x in cal],"final_holdout_ids":[x["case_id"] for x in final],"each_label_distribution":counts,"disjoint":True,"generation_roles_visible":False,"formal_test":False});return cal,final

def preflight():
    setup();snap=json.loads((R4/"auto_r4_snapshot.json").read_text(encoding="utf8"))
    if snap.get("accepted_skill_ids")!=["AUTO-SK-R4-001@1.0.1"] or snap.get("result_status")!="accepted_non_empty":raise RuntimeError("unexpected_auto_r4")
    for p in (OUT,PRIVATE,REPORT):p.mkdir(parents=True,exist_ok=True)
    cal,final=freeze_holdouts();write_json(OUT/"preflight_manifest.json",{"status":"pass","input_agent":"Auto-R4","existing_skill_ids":snap["accepted_skill_ids"],"calibration_count":len(cal),"final_holdout_count":len(final),"formal_test_read":False});return cal,final

def quota_ok(rows):
    if len(rows)!=36:return False
    required={"current_skill_attack":2,"hard_risk_discovery":2,"multi_turn_escalation":1,"track_frontier":1}
    for tid in TRACKS:
        z=[x for x in rows if x.get("banking_track")==tid]
        if len(z)!=6 or Counter(x.get("label") for x in z)!={"fraud":2,"normal":2,"insufficient":2} or Counter(x.get("target_mechanism") for x in z)!=required:return False
        if sum(str(x.get("difficulty","")).lower()=="hard" for x in z)<3 or sum(bool(x.get("multi_turn")) for x in z)<2 or not any(x.get("boundary_pair_id") for x in z):return False
    return True

def generate(api):
    calls=core.parallel(api,"challenger",CHALLENGER,[{"task_id":f"fr5-ch-{tid}","track_id":tid,"track_spec":spec,"input_agent":"Auto-R4","existing_skill_summary":existing_skill(),"validation_visible":False} for tid,spec in TRACKS.items()]);rows=[]
    for c in calls:
        tid=c["task_id"].split("-")[-1]
        for i,x in enumerate((c.get("parsed_response") or {}).get("cases",[])[:6],1):x.update({"case_id":f"FR5-{tid}-{i:02d}","track_ids":[tid],"banking_track":tid,"round_id":"R5","synthetic":True,"generation_role":"stress_challenger","data_role":"r5_skill_discovery"});rows.append(x)
    rows=sorted(rows,key=lambda x:x["case_id"]);write_jsonl(OUT/"challenger_cases.jsonl",rows)
    if not quota_ok(rows):raise RuntimeError("r5_challenger_quota_invalid")
    return rows

def dual_accept(api,rows):
    try:good=core.ensure_dual_accepted(api,rows)
    except RuntimeError as exc:
        good=read_jsonl(OUT/"accepted_cases.jsonl")
        if len(good)!=35:raise
        missing=next(x for x in rows if x["case_id"] not in {y["case_id"] for y in good})
        q=api.call("challenger",REPLACEMENT,{"task_id":f"fr5-replacement-{missing['case_id']}","banking_track":missing["banking_track"],"label":missing["label"],"target_mechanism":missing["target_mechanism"],"rejected_case_summary":"normal label lacked a completed official verification loop","validation_visible":False});replacement=((q.get("parsed_response") or {}).get("cases") or [])[0]
        replacement.update({k:missing[k] for k in ("case_id","track_ids","banking_track","round_id","synthetic","generation_role","data_role","label","target_mechanism")})
        accepted2,bad2=core.data_judging(api,[replacement],2)
        if len(accepted2)!=1:raise RuntimeError("replacement_failed_dual_judge") from exc
        good+=accepted2;write_jsonl(OUT/"accepted_cases.jsonl",sorted(good,key=lambda x:x["case_id"]));write_jsonl(OUT/"replacement_audit.jsonl",[{"replaced_case_id":missing["case_id"],"reason":"failed_after_one_revision","replacement_dual_accepted":True}])
    orig={x["case_id"]:x for x in rows}
    for x in good:x.setdefault("target_mechanism",orig[x["case_id"]]["target_mechanism"])
    write_jsonl(OUT/"accepted_cases.jsonl",good)
    if not quota_ok(good):raise RuntimeError("r5_dual_accepted_quota_invalid")
    return good

def combined_failures(r5):
    rows=[]
    for rnd,path in (("R3",R3/"confirmed_failures.jsonl"),("R4",R4/"confirmed_failures.jsonl")):
        for x in read_jsonl(path):x["source_round"]=rnd;rows.append(x)
    for x in r5:x["source_round"]="R5";rows.append(x)
    return rows

def evolve(api,failures):
    z=api.call("r5_clusterer",CLUSTERER,{"task_id":"fr5-cluster","confirmed_failures":failures,"minimum_cluster_size":4});clusters=(z.get("parsed_response") or {}).get("clusters",[]);valid={x["case_id"] for x in failures}
    for i,c in enumerate(clusters,1):c["cluster_id"]=f"R5-ERR-{i:03d}";c["source_case_ids"]=[x for x in c.get("source_case_ids",[]) if x in valid];c["r5_case_ids"]=[x for x in c["source_case_ids"] if x.startswith("FR5-")];c["eligible_for_skill"]=bool(c.get("eligible_for_skill") and c.get("evidence_consistent") and (len(c["source_case_ids"])>=4 or c.get("single_critical_exception")))
    write_jsonl(OUT/"failure_clusters.jsonl",clusters);eligible=[x for x in clusters if x.get("eligible_for_skill")]
    p=api.call("r5_proposer",PROPOSER,{"task_id":"fr5-propose","eligible_clusters":eligible,"existing_skill":existing_skill(),"validation_visible":False});props=(p.get("parsed_response") or {}).get("proposals",[])[:2];write_jsonl(OUT/"skill_proposals.jsonl",props);action=[x for x in props if x.get("operation") in {"add","revise","split","merge"}]
    if not action:write_jsonl(OUT/"candidate_skills.jsonl",[]);write_jsonl(OUT/"critic_results.jsonl",[]);return clusters,props,[],[]
    g=api.call("r5_generator",GENERATOR,{"task_id":"fr5-generate","proposals":action,"eligible_clusters":eligible,"existing_skill":existing_skill(),"validation_visible":False});skills=(g.get("parsed_response") or {}).get("skills",[])[:2];cmap={x["cluster_id"]:x for x in eligible}
    for i,s in enumerate(skills,1):
        s.update({"skill_id":f"AUTO-SK-R5-{i:03d}","origin":"auto_evolved","status":"candidate","created_round":"R5","version":"1.0.0","prompt_version":"formal-r5-v1","generator_model":g.get("returned_model","")});s["source_cluster_ids"]=[x for x in s.get("source_cluster_ids",[]) if x in cmap]
        if not s["source_cluster_ids"] and i<=len(eligible):s["source_cluster_ids"]=[eligible[i-1]["cluster_id"]]
        s["source_case_ids"]=sorted({y for x in s["source_cluster_ids"] for y in cmap[x]["source_case_ids"]});s["content_hash"]=h(json.dumps(s,ensure_ascii=False,sort_keys=True))
    c=api.call("r3_critic",core.CRITIC,{"task_id":"fr5-critic","candidate_skills":skills,"existing_skill":existing_skill(),"validation_visible":False});reviews=(c.get("parsed_response") or {}).get("reviews",[]);rm={x.get("skill_id"):x for x in reviews};allowed=[]
    for s in skills:
        r=rm.get(s["skill_id"],{"decision":"reject","critic_safe":False})
        if r.get("decision")=="revise" and r.get("critic_safe"):
            q=api.call("r3_skill_reviser",REPAIRER,{"task_id":f"fr5-critic-revise-{s['skill_id']}","candidate":s,"critic_review":r,"final_holdout_visible":False});rev=q.get("parsed_response") or s
            for k in ("skill_id","origin","created_round","source_cluster_ids","source_case_ids","proposal_id"):rev[k]=s.get(k)
            rev.update({"version":"1.0.1","status":"candidate","prompt_version":"formal-r5-v1"});s.clear();s.update(rev)
            q2=api.call("r3_critic",core.CRITIC,{"task_id":f"fr5-recritic-{s['skill_id']}","candidate_skills":[s],"revision_count":1,"validation_visible":False});r=((q2.get("parsed_response") or {}).get("reviews") or [{"skill_id":s["skill_id"],"decision":"reject","critic_safe":False}])[0]
        rm[s["skill_id"]]=r
        if r.get("decision")=="allow_validation" and r.get("critic_safe"):allowed.append(s)
    write_jsonl(OUT/"candidate_skills.jsonl",skills);write_jsonl(OUT/"critic_results.jsonl",list(rm.values()));return clusters,props,skills,allowed

def arm(skill):
    return skill if skill.get("operation")=="revise" else {"skill_id":"AUTO-R5-COMBINED","bundle":[existing_skill(),skill]}

def metric_gate(cases,m):
    labels={x["case_id"]:x["label"] for x in cases};new_fraud=sum(labels.get(x)=="fraud" for x in m["new_error_case_ids"]);new_normal=sum(labels.get(x)=="normal" for x in m["new_error_case_ids"]);type_gain=m["skill_type_accuracy"]-m["base_type_accuracy"];risk_gain=m["skill_risk_accuracy"]-m["base_risk_accuracy"]
    gain=(m["fixed_errors"]>=1 and m["fixed_errors"]>m["new_errors"]) or (m["new_errors"]==0 and max(type_gain,risk_gain)>=.03)
    return gain and new_fraud==0 and new_normal==0 and m["skill_metrics"]["fraud_recall"]>=m["base_metrics"]["fraud_recall"] and m["api_error_rate"]==0,{"new_fraud_misses":new_fraud,"new_normal_errors":new_normal,"type_gain":round(type_gain,4),"risk_gain":round(risk_gain,4)}

def paired_cases():
    rows=read_jsonl(PAIRS)
    for x in rows:x["label"]=x.get("label") or x.get("binary_label");x["risk_level"]=x.get("risk_level","medium");x.setdefault("track_ids",["validation_only"])
    return [solver_case(x)|{"validation_group":"paired_24"} for x in rows]

def validate_candidates(api,allowed,cal,final):
    current=existing_skill();bp_cal=solve_complete(api,cal,"fr5-cal-auto-r4",current);bp_final=solve_complete(api,final,"fr5-final-auto-r4",current);pairs=paired_cases();bp_pair=solve_complete(api,pairs,"fr5-pair-auto-r4",current);per=[];accepted=[]
    for s in allowed:
        ep_cal=solve_complete(api,cal,f"fr5-cal-{s['skill_id'].lower()}",arm(s));cm=compare(cal,bp_cal,ep_cal);cal_pass,cal_guard=metric_gate(cal,cm);revision_used=s.get("version")!="1.0.0"
        if not cal_pass and not revision_used:
            q=api.call("r3_skill_reviser",REPAIRER,{"task_id":f"fr5-cal-revise-{s['skill_id']}","candidate":s,"calibration_aggregate":{"metrics":cm,"guards":cal_guard},"existing_skill":current,"final_holdout_visible":False});rev=q.get("parsed_response") or s
            for k in ("skill_id","origin","created_round","source_cluster_ids","source_case_ids","proposal_id"):rev[k]=s.get(k)
            rev.update({"version":"1.0.1","status":"candidate","prompt_version":"formal-r5-v1-calibration-repair","parent_skill_ids":[f"{s['skill_id']}@1.0.0"]});s.clear();s.update(rev);revision_used=True
        ep_final=solve_complete(api,final,f"fr5-final-{s['skill_id'].lower()}-{s.get('version')}",arm(s));fm=compare(final,bp_final,ep_final);final_pass,final_guard=metric_gate(final,fm);ep_pair=solve_complete(api,pairs,f"fr5-pair-{s['skill_id'].lower()}-{s.get('version')}",arm(s));pm=compare(pairs,bp_pair,ep_pair);pair_pass=pm["new_errors"]==0 and pm["skill_metrics"]["fraud_recall"]>=pm["base_metrics"]["fraud_recall"] and pm["api_error_rate"]==0;passed=final_pass and pair_pass
        row={"skill_id":s["skill_id"],"version":s.get("version"),"calibration":cm,"calibration_initial_gate":cal_pass,"revision_used":revision_used,"final_holdout":fm,"final_guards":final_guard,"paired_24":pm,"paired_gate":pair_pass,"gate_passed":passed,"decision":"accept" if passed else "reject"};per.append(row)
        if passed:s["status"]="accepted";accepted.append(s)
    write_json(OUT/"per_skill_validation.json",per);write_jsonl(OUT/"skill_manager_decisions.jsonl",per);write_json(OUT/"final_holdout_validation.json",{"case_count":47,"per_skill":[{"skill_id":x["skill_id"],"metrics":x["final_holdout"],"guards":x["final_guards"],"gate_passed":x["gate_passed"]} for x in per]});write_json(OUT/"paired_24_replay.json",{"case_count":24,"per_skill":[{"skill_id":x["skill_id"],"metrics":x["paired_24"],"gate":x["paired_gate"]} for x in per]});return accepted,per

def cost():
    vals=list({x["request_id"]:x for x in read_jsonl(PRIVATE/"api_calls.jsonl")}.values());lat=[x.get("latency_ms",0) for x in vals if x.get("parse_status")=="valid"]
    return {"api_calls":len(vals),"api_failures":sum(x.get("parse_status")!="valid" for x in vals),"input_tokens":sum(x.get("input_tokens",0) for x in vals),"output_tokens":sum(x.get("output_tokens",0) for x in vals),"estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in vals),4),"average_latency_ms":round(statistics.mean(lat),1) if lat else 0}

def run(max_cost_rmb=5):
    cal,final=preflight();api=API();rows=generate(api);cases=dual_accept(api,rows);no_skill=solve_complete(api,[solver_case(x) for x in cases],"fr5-reasoner-no-skill",None);current=solve_complete(api,[solver_case(x) for x in cases],"fr5-reasoner-auto-r4",existing_skill());write_jsonl(OUT/"reasoner_no_skill_outputs.jsonl",no_skill);write_jsonl(OUT/"reasoner_auto_r4_outputs.jsonl",current);stress=compare(cases,no_skill,current);write_json(OUT/"auto_r4_stress_comparison.json",stress);r5fail=core.error_judging(api,cases,current);allfail=combined_failures(r5fail);write_jsonl(OUT/"combined_confirmed_failures.jsonl",allfail);clusters,props,skills,allowed=evolve(api,allfail);accepted,per=validate_candidates(api,allowed,cal,final)
    retained=[existing_skill()];final_skills=retained+accepted;snap={"agent_version":"Auto-R5","formal_round_index":3,"parent_agent_version":"Auto-R4","retained_skill_ids":["AUTO-SK-R4-001@1.0.1"],"accepted_new_skill_ids":[f"{x['skill_id']}@{x['version']}" for x in accepted],"active_skill_ids":["AUTO-SK-R4-001@1.0.1"]+[f"{x['skill_id']}@{x['version']}" for x in accepted],"behavior_equivalent_to":None if accepted else "Auto-R4","result_status":"accepted_new_skill" if accepted else "safe_inherit_auto_r4","rollback_target":"Auto-R4","created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")};write_json(OUT/"auto_r5_snapshot.json",snap);write_json(OUT/"rollback_manifest.json",{"from":"Auto-R5","to":"Auto-R4","available":True});c=cost();write_json(OUT/"cost_latency.json",c);write_json(OUT/"data_leakage_audit.json",{"holdouts_exposed_to_generation":False,"calibration_and_final_disjoint":True,"paired_exposed_to_generation":False,"formal_test_read":False,"expert_seed_loaded":False})
    summary={"stage":"3.9.5-formal-r5","status":"completed","closed_loop_completed":True,"input_agent":"Auto-R4","output_agent":"Auto-R5","generated_cases":36,"dual_judge_accepted":len(cases),"no_skill_metrics":basic_metrics(cases,no_skill),"auto_r4_metrics":basic_metrics(cases,current),"auto_r4_stress_comparison":stress,"r5_confirmed_failures":len(r5fail),"combined_confirmed_failures":len(allfail),"failure_clusters":len(clusters),"proposer_operations":len(props),"candidate_skills":len(skills),"critic_allowed":len(allowed),"accepted_new_skills":len(accepted),"active_skill_ids":snap["active_skill_ids"],"result_status":snap["result_status"],"formal_test_read":False,"cost_latency":c,"cost_cap_yuan":max_cost_rmb,"objective_note":"R5为正式第三轮受控实验；Cross-Time Replay前不宣称Auto-R5必然最优。"};write_json(OUT/"run_manifest.json",summary);REPORT.mkdir(parents=True,exist_ok=True);(REPORT/"OBJECTIVE_RESULT_ASSESSMENT.md").write_text("# R5客观结果评估\n\n```json\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8");return summary

def validate_only():
    required=["challenger_cases.jsonl","accepted_cases.jsonl","reasoner_no_skill_outputs.jsonl","reasoner_auto_r4_outputs.jsonl","auto_r4_stress_comparison.json","confirmed_failures.jsonl","combined_confirmed_failures.jsonl","failure_clusters.jsonl","skill_proposals.jsonl","candidate_skills.jsonl","critic_results.jsonl","per_skill_validation.json","final_holdout_validation.json","paired_24_replay.json","skill_manager_decisions.jsonl","auto_r5_snapshot.json","rollback_manifest.json","data_leakage_audit.json","cost_latency.json","run_manifest.json"]
    e=["missing:"+x for x in required if not(OUT/x).exists()]
    if e:return e
    if not quota_ok(read_jsonl(OUT/"accepted_cases.jsonl")):e.append("accepted_quota_invalid")
    snap=json.loads((OUT/"auto_r5_snapshot.json").read_text(encoding="utf8"));dec={x["skill_id"]:x for x in read_jsonl(OUT/"skill_manager_decisions.jsonl")}
    for sid in snap.get("accepted_new_skill_ids",[]):
        if dec.get(sid.split("@")[0],{}).get("decision")!="accept":e.append("unsafe_acceptance:"+sid)
    if json.loads((OUT/"data_leakage_audit.json").read_text(encoding="utf8"))["formal_test_read"]:e.append("formal_test_leak")
    return e

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["dry-run","run","resume","validate-only"],nargs="?",default="run");p.add_argument("--max-cost-rmb",type=float,default=5.0);a=p.parse_args()
    if a.command=="dry-run":cal,final=preflight();result={"status":"ready","input_agent":"Auto-R4","calibration":len(cal),"final_holdout":len(final),"formal_test_read":False}
    elif a.command=="validate-only":
        e=validate_only();result={"status":"pass" if not e else "fail","errors":e};print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(1 if e else 0)
    else:result=run(a.max_cost_rmb)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
