"""Formal R4: targeted evidence expansion and guarded Auto-Skill evolution."""
from __future__ import annotations

import argparse, json, statistics, time
from collections import Counter
from pathlib import Path

from .config import ROOT
from . import formal_r3_run as core
from .stage391 import basic_metrics, h, solver_case
from .stage392 import compare, solve_complete
from .storage import read_jsonl, write_json, write_jsonl

R3=ROOT/"data/self_play/v9/stage_3_9_3_formal_r3_run"
OUT=ROOT/"data/self_play/v9/stage_3_9_4_formal_r4"
PRIVATE=OUT/"private"; REPORT=ROOT/"reports/stage_3_9_4_formal_r4"
PAIRS=ROOT/"data/self_play/v9/stage_3_9_2_1/r3_paired_validation_cases.jsonl"
HISTORY_R2=ROOT/"data/self_play/v9/stage_3_9_2/accepted_cases.jsonl"
SILVER=ROOT/"data/reviews/five_model_pilot/silver_final_174.jsonl"
TRACKS=core.TRACKS

CHALLENGER="""你是R4定向中文银行反诈Challenger。针对给定银行赛道和R3两个已确认错误机制生成恰好6条全新案例，不得复写R3文本，不读取验证题。固定结构：3条target_mechanism=boundary_overcall，依次为fraud、normal、insufficient；2条target_mechanism=hard_fraud_undercall，其中1条fraud，另1条按任务指定为normal或insufficient保护案例；1条target_mechanism=track_exploration，按任务指定标签。总计必须恰好2 fraud、2 normal、2 insufficient；至少2条Hard、1条multi_turn、1组boundary_pair_id相同的关键事实对照。明确诈骗结构包括站外转账、验证码/凭证索取、远程控制、虚假App/链接、提前缴费或脱离平台担保，但不能仅靠关键词定性。正常题须有可核验正证据；信息不足题须明确缺少会改变结论的事实。只返回JSON：{\"cases\":[{\"text\":\"\",\"dialogue_turns\":[],\"label\":\"fraud|normal|insufficient\",\"fraud_type\":\"\",\"risk_level\":\"low|medium|high\",\"recommended_intervention\":[],\"decisive_evidence\":[],\"counter_evidence\":[],\"missing_information\":[],\"follow_up_questions\":[],\"difficulty\":\"Easy|Standard|Hard\",\"multi_turn\":false,\"boundary_pair_id\":\"\",\"target_mechanism\":\"boundary_overcall|hard_fraud_undercall|track_exploration\",\"rubric\":{\"label_reason\":\"\",\"risk_reason\":\"\",\"intervention_reason\":\"\"}}]}。"""

CLUSTERER="""你是R4 Failure Clusterer。输入包含R3和R4双Error Judge确认失败。按“银行赛道+底层错误机制”聚类，并重点区分：A信息不足被过早判诈骗；B明确诈骗结构被判信息不足；C其他新机制。不得只按诈骗名称分类。只返回JSON：{\"clusters\":[{\"cluster_id\":\"\",\"mechanism_code\":\"boundary_overcall|hard_fraud_undercall|other\",\"mechanism\":\"\",\"source_case_ids\":[],\"r3_case_ids\":[],\"r4_case_ids\":[],\"failure_dimensions\":[],\"track_ids\":[],\"evidence_consistent\":true,\"eligible_for_skill\":true,\"single_critical_exception\":false,\"justification\":\"\"}]}。普通簇至少4条确认失败且机制一致才eligible；重大资金/账户安全单例可以例外。"""

PROPOSER="""你是R4 Skill Proposer，只读取确认失败簇，不读取隔离验证题。最多提出3项。若普通簇至少4条、跨表述仍为同一机制且evidence_consistent=true，必须提出范围窄的add/revise/split/merge候选，不得仅以“效果未知”observe；泛化和副作用交给隔离验证。样本不足、机制矛盾或标签争议才observe/reject。只返回JSON：{\"proposals\":[{\"proposal_id\":\"\",\"operation\":\"add|revise|split|merge|observe|reject\",\"source_cluster_ids\":[],\"source_case_ids\":[],\"diagnosis\":\"\",\"applicable_scope\":[],\"non_applicable_scope\":[],\"required_guards\":[],\"normal_harm_risks\":[],\"why_skill_needed\":\"\"}]}。"""

GENERATOR="""你是R4 Skill Generator，仅把合格proposal与确认失败摘要转成结构化候选Skill，不读取任何验证题，不记忆具体案例答案。边界Skill必须同时写明明确诈骗优先条件、可靠正常正证据和信息不足的关键追问，避免把‘高风险’等同于‘已经确认诈骗’。只返回JSON：{\"skills\":[{\"skill_id\":\"AUTO-SK-R4-001\",\"name\":\"\",\"origin\":\"auto_evolved\",\"status\":\"candidate\",\"created_round\":\"R4\",\"operation\":\"add|revise|split|merge\",\"source_cluster_ids\":[],\"source_case_ids\":[],\"proposal_id\":\"\",\"problem_pattern\":\"\",\"applicable_conditions\":[],\"non_applicable_conditions\":[],\"decision_steps\":[],\"hard_risk_priority\":[],\"protective_evidence\":[],\"insufficient_information_strategy\":{\"conditions\":[],\"questions\":[]},\"fraud_judgment_boundary\":[],\"transaction_risk_boundary\":[],\"intervention_boundary\":[],\"normal_business_protection\":[],\"version\":\"1.0.0\"}]}。"""

REPAIRER="""你是R4失败驱动Skill修订Agent。候选Skill虽然修复了部分信息不足误判，但过度强调完整事实链，导致明确诈骗被降为insufficient。你只能依据聚合验证副作用和既有R3安全约束修订一次，看不到任何新鲜holdout题目。修订目标：建立严格优先级——第一，出现可操作且组合成立的明确诈骗行为（索取验证码/密码、要求远程控制或屏幕共享、引导向陌生个人账户/虚拟币转账、脱离平台担保付款、伪造App/域名并索取凭证、以解冻/保证金名义提前缴费）时，即使尚未发生损失也可判fraud；第二，有可核验官方闭环或可靠正证据时判normal；第三，仅有可疑线索且缺少会改变结论的关键事实时才判insufficient。不得要求‘损失已经发生’或‘全部链路完整’才判诈骗。保持lineage与skill_id，版本改为1.0.1。只返回完整Skill JSON对象。"""

class API(core.API):
    def __init__(self):
        super().__init__(); self.config["prompt_version"]="formal-r4-v1"; self.path=PRIVATE/"api_calls.jsonl"
        self.config["models"]["r4_clusterer"]=dict(self.config["models"]["judge_primary"])
        self.config["models"]["r4_proposer"]=dict(self.config["models"]["skill_generator"])
        self.config["models"]["r4_generator"]=dict(self.config["models"]["skill_generator"])

def setup_core():
    core.OUT=OUT; core.PRIVATE=PRIVATE; core.REPORT=REPORT; core.TRACKS=TRACKS

def preflight():
    setup_core()
    snap=json.loads((R3/"auto_r3_snapshot.json").read_text(encoding="utf8")); run=json.loads((R3/"run_manifest.json").read_text(encoding="utf8"))
    if snap["agent_version"]!="Auto-R3" or snap["result_status"]!="safe_inherit" or run["confirmed_failures"]!=8: raise RuntimeError("unexpected_r3_input")
    for p in (OUT,PRIVATE,REPORT): p.mkdir(parents=True,exist_ok=True)
    write_json(OUT/"preflight_manifest.json",{"status":"pass","input_agent":"Auto-R3","behavior_equivalent_to":"Auto-R2-Calibrated-Base","r3_confirmed_failures":8,"r3_observation_clusters":2,"paired_24_hidden":True,"formal_test_read":False,"targeted_evidence_round":True})

def quota_ok(rows):
    if len(rows)!=36:return False
    for tid in TRACKS:
        z=[x for x in rows if x.get("banking_track")==tid]
        if len(z)!=6 or Counter(x.get("label") for x in z)!={"fraud":2,"normal":2,"insufficient":2}:return False
        if Counter(x.get("target_mechanism") for x in z)!={"boundary_overcall":3,"hard_fraud_undercall":2,"track_exploration":1}:return False
        if sum(str(x.get("difficulty","")).lower()=="hard" for x in z)<2 or sum(bool(x.get("multi_turn")) for x in z)<1 or not any(x.get("boundary_pair_id") for x in z):return False
    return True

def generate(api):
    payloads=[]
    tids=list(TRACKS)
    for i,tid in enumerate(tids):
        control="normal" if i%2==0 else "insufficient"; exploration="insufficient" if control=="normal" else "normal"
        payloads.append({"task_id":f"fr4-ch-{tid}","track_id":tid,"track_spec":TRACKS[tid],"input_agent":"Auto-R3","r3_failure_mechanisms":["信息不足被过早判诈骗","明确诈骗结构被保守判信息不足"],"hard_fraud_control_label":control,"exploration_label":exploration,"required_labels":{"fraud":2,"normal":2,"insufficient":2},"validation_visible":False})
    calls=core.parallel(api,"challenger",CHALLENGER,payloads); rows=[]
    for c in calls:
        tid=c["task_id"].split("-")[-1]
        for i,x in enumerate((c.get("parsed_response") or {}).get("cases",[])[:6],1):
            x.update({"case_id":f"FR4-{tid}-{i:02d}","track_ids":[tid],"banking_track":tid,"round_id":"R4","synthetic":True,"generation_role":"targeted_challenger","data_role":"r4_skill_discovery"}); rows.append(x)
    rows=sorted(rows,key=lambda x:x["case_id"]); write_jsonl(OUT/"challenger_cases.jsonl",rows)
    if not quota_ok(rows):raise RuntimeError("r4_challenger_quota_invalid")
    return rows

def dual_accept(api,rows):
    good=core.ensure_dual_accepted(api,rows); original={x["case_id"]:x for x in rows}
    for x in good:x.setdefault("target_mechanism",original[x["case_id"]]["target_mechanism"])
    write_jsonl(OUT/"accepted_cases.jsonl",good)
    if not quota_ok(good):raise RuntimeError("r4_dual_accepted_quota_invalid")
    return good

def combined_failures(r4):
    old=read_jsonl(R3/"confirmed_failures.jsonl")
    for x in old:x["source_round"]="R3"
    for x in r4:x["source_round"]="R4"
    return old+r4

def propose(api,failures):
    z=api.call("r4_clusterer",CLUSTERER,{"task_id":"fr4-cluster","confirmed_failures":failures,"r3_observation_proposals":read_jsonl(R3/"skill_proposals.jsonl"),"minimum_cluster_size":4}); clusters=(z.get("parsed_response") or {}).get("clusters",[]); valid={x["case_id"] for x in failures}
    for i,c in enumerate(clusters,1):
        c["cluster_id"]=f"R4-ERR-{i:03d}"; c["source_case_ids"]=[x for x in c.get("source_case_ids",[]) if x in valid]; c["r3_case_ids"]=[x for x in c["source_case_ids"] if x.startswith("FR3-")]; c["r4_case_ids"]=[x for x in c["source_case_ids"] if x.startswith("FR4-")]; c["eligible_for_skill"]=bool(c.get("eligible_for_skill") and c.get("evidence_consistent") and (len(c["source_case_ids"])>=4 or c.get("single_critical_exception")))
    write_jsonl(OUT/"failure_clusters.jsonl",clusters); eligible=[x for x in clusters if x.get("eligible_for_skill")]
    p=api.call("r4_proposer",PROPOSER,{"task_id":"fr4-propose","eligible_clusters":eligible,"minimum_evidence":4,"validation_visible":False}); proposals=(p.get("parsed_response") or {}).get("proposals",[])[:3]; write_jsonl(OUT/"skill_proposals.jsonl",proposals); actionable=[x for x in proposals if x.get("operation") in {"add","revise","split","merge"}]
    if not actionable:write_jsonl(OUT/"candidate_skills.jsonl",[]);write_jsonl(OUT/"critic_results.jsonl",[]);return clusters,proposals,[],[]
    g=api.call("r4_generator",GENERATOR,{"task_id":"fr4-generate","proposals":actionable,"eligible_clusters":eligible,"validation_visible":False}); skills=(g.get("parsed_response") or {}).get("skills",[])[:3]; cmap={x["cluster_id"]:x for x in eligible}
    for i,s in enumerate(skills,1):
        s.update({"skill_id":f"AUTO-SK-R4-{i:03d}","origin":"auto_evolved","status":"candidate","created_round":"R4","version":"1.0.0","prompt_version":"formal-r4-v1","generator_model":g.get("returned_model","")}); s["source_cluster_ids"]=[x for x in s.get("source_cluster_ids",[]) if x in cmap]
        if not s["source_cluster_ids"] and i<=len(eligible):s["source_cluster_ids"]=[eligible[i-1]["cluster_id"]]
        s["source_case_ids"]=sorted({y for x in s["source_cluster_ids"] for y in cmap[x]["source_case_ids"]}); s["content_hash"]=h(json.dumps(s,ensure_ascii=False,sort_keys=True))
    # Reuse the frozen R3 Critic protocol and its one-revision limit.
    c=api.call("r3_critic",core.CRITIC,{"task_id":"fr4-critic","candidate_skills":skills,"validation_visible":False}); reviews=(c.get("parsed_response") or {}).get("reviews",[]); rm={x.get("skill_id"):x for x in reviews}
    for s in skills:
        r=rm.get(s["skill_id"],{"decision":"reject","critic_safe":False,"reasons":["missing_review"]})
        if r.get("decision")=="revise" and r.get("critic_safe"):
            q=api.call("r3_skill_reviser",core.SKILL_REVISER,{"task_id":f"fr4-revise-{s['skill_id']}","candidate":s,"critic_review":r,"validation_visible":False}); revised=q.get("parsed_response") or s
            for k in ("skill_id","origin","created_round","source_cluster_ids","source_case_ids","proposal_id"):revised[k]=s.get(k)
            revised.update({"version":"1.0.1","status":"candidate","prompt_version":"formal-r4-v1"});s.clear();s.update(revised)
            q2=api.call("r3_critic",core.CRITIC,{"task_id":f"fr4-recritic-{s['skill_id']}","candidate_skills":[s],"validation_visible":False,"revision_count":1});r=((q2.get("parsed_response") or {}).get("reviews") or [{"skill_id":s["skill_id"],"decision":"reject","critic_safe":False}])[0]
        rm[s["skill_id"]]=r
    reviews=list(rm.values());write_jsonl(OUT/"candidate_skills.jsonl",skills);write_jsonl(OUT/"critic_results.jsonl",reviews);allowed=[s for s in skills if rm.get(s["skill_id"],{}).get("decision")=="allow_validation" and rm[s["skill_id"]].get("critic_safe")];return clusters,proposals,skills,allowed

def paired_cases():
    rows=read_jsonl(PAIRS)
    for x in rows:x["label"]=x.get("label") or x.get("binary_label");x["risk_level"]=x.get("risk_level","medium");x.setdefault("track_ids",["validation_only"])
    return [solver_case(x)|{"validation_group":"paired_24"} for x in rows]

def replay_cases(source_ids):
    rows=[]
    for group,path in (("r2",HISTORY_R2),("r3",R3/"accepted_cases.jsonl")):
        for x in read_jsonl(path):
            if x["case_id"] in source_ids:continue
            x=dict(x);x["label"]=x.get("label") or x.get("binary_label");x.setdefault("track_ids",["historical_replay"]);rows.append(solver_case(x)|{"validation_group":"historical_replay","history_round":group})
    seen=set();unique=[]
    for x in rows:
        fp=h(x["text"])
        if fp not in seen:seen.add(fp);unique.append(x)
    return unique

def validate_skills(api,allowed):
    source_ids={y for s in allowed for y in s.get("source_case_ids",[])};paired=paired_cases();history=replay_cases(source_ids)
    bp=solve_complete(api,paired,"fr4-paired-base",None);bh=solve_complete(api,history,"fr4-history-base",None);per=[];accepted=[]
    for s in allowed:
        ep=solve_complete(api,paired,f"fr4-paired-{s['skill_id'].lower()}",s);eh=solve_complete(api,history,f"fr4-history-{s['skill_id'].lower()}",s);pm=compare(paired,bp,ep);hm=compare(history,bh,eh)
        passed=pm["new_errors"]==0 and pm["new_clear_fraud_misses"]==0 and pm["new_severe_normal_errors"]==0 and hm["fixed_errors"]>=1 and hm["fixed_errors"]>hm["new_errors"] and hm["new_clear_fraud_misses"]==0 and hm["new_severe_normal_errors"]==0 and hm["skill_metrics"]["fraud_recall"]>=hm["base_metrics"]["fraud_recall"] and hm["api_error_rate"]==0
        row={"skill_id":s["skill_id"],"paired_24":pm,"historical_replay":hm,"gate_passed":passed,"decision":"accept" if passed else "observe_or_reject"};per.append(row)
        if passed:s["status"]="accepted";accepted.append(s)
    write_json(OUT/"paired_24_validation.json",{"case_count":len(paired),"base_metrics":basic_metrics(paired,bp),"per_skill":[{"skill_id":x["skill_id"],"metrics":x["paired_24"]} for x in per]});write_json(OUT/"historical_replay.json",{"case_count":len(history),"source_disjoint":True,"base_metrics":basic_metrics(history,bh),"per_skill":[{"skill_id":x["skill_id"],"metrics":x["historical_replay"]} for x in per]});write_json(OUT/"per_skill_validation.json",per);write_jsonl(OUT/"skill_manager_decisions.jsonl",per);return accepted,per

def fresh_holdout():
    rows=[]
    for x in read_jsonl(SILVER):
        if x.get("split")!="validation":continue
        x=dict(x);x["label"]=x.get("binary_label");x["decisive_evidence"]=x.get("evidence",[]);x["missing_information"]=x.get("missing_information",[]);x["follow_up_questions"]=x.get("recommended_questions",[]);x.setdefault("track_ids",["silver_validation"]);rows.append(solver_case(x)|{"validation_group":"fresh_silver_holdout"})
    if len(rows)!=40 or Counter(x["label"] for x in rows)!={"fraud":22,"normal":14,"insufficient":4}:raise RuntimeError("fresh_holdout_not_frozen_40")
    write_json(OUT/"fresh_holdout_manifest.json",{"frozen_before_revision":True,"case_count":40,"labels":dict(Counter(x["label"] for x in rows)),"case_ids":[x["case_id"] for x in rows],"revision_agent_visible":False,"formal_test":False})
    return rows

def repair_and_fresh_validate(api):
    skills=read_jsonl(OUT/"candidate_skills.jsonl");initial=json.loads((OUT/"per_skill_validation.json").read_text(encoding="utf8"))
    if len(skills)!=1 or not initial or initial[0].get("gate_passed"):return [],{"status":"not_needed"}
    holdout=fresh_holdout();old=skills[0];agg={"paired_new_errors":initial[0]["paired_24"]["new_errors"],"historical_fixed_errors":initial[0]["historical_replay"]["fixed_errors"],"historical_new_errors":initial[0]["historical_replay"]["new_errors"],"base_fraud_recall":initial[0]["historical_replay"]["base_metrics"]["fraud_recall"],"skill_fraud_recall":initial[0]["historical_replay"]["skill_metrics"]["fraud_recall"],"insufficient_accuracy_gain":initial[0]["historical_replay"]["skill_metrics"]["insufficient_accuracy"]-initial[0]["historical_replay"]["base_metrics"]["insufficient_accuracy"]}
    q=api.call("r3_skill_reviser",REPAIRER,{"task_id":"fr4-bounded-repair","candidate":old,"aggregate_side_effects":agg,"existing_r3_safety_guard":"明确站外转账、钓鱼凭证索取等诈骗结构不因尚未发生最终损失而降为insufficient","fresh_holdout_visible":False,"revision_count":1});revised=q.get("parsed_response") or old
    for k in ("skill_id","origin","created_round","source_cluster_ids","source_case_ids","proposal_id"):revised[k]=old.get(k)
    revised.update({"version":"1.0.1","status":"candidate","prompt_version":"formal-r4-v1-bounded-repair","parent_skill_ids":[f"{old['skill_id']}@{old.get('version','1.0.0')}"]});revised["content_hash"]=h(json.dumps(revised,ensure_ascii=False,sort_keys=True));write_json(OUT/"candidate_skill_v1.0.1.json",revised)
    c=api.call("r3_critic",core.CRITIC,{"task_id":"fr4-repair-critic","candidate_skills":[revised],"validation_visible":False,"revision_count":1});review=((c.get("parsed_response") or {}).get("reviews") or [{"skill_id":revised["skill_id"],"decision":"reject","critic_safe":False}])[0];write_json(OUT/"repair_critic_result.json",review)
    if review.get("decision")!="allow_validation" or not review.get("critic_safe"):
        result={"status":"critic_rejected","accepted":False,"critic":review};write_json(OUT/"fresh_holdout_validation.json",result);return [],result
    base=solve_complete(api,holdout,"fr4-fresh-base",None);enh=solve_complete(api,holdout,"fr4-fresh-revised",revised);m=compare(holdout,base,enh);labels={x["case_id"]:x["label"] for x in holdout};new_fraud=sum(labels.get(x)=="fraud" for x in m["new_error_case_ids"]);new_normal=sum(labels.get(x)=="normal" for x in m["new_error_case_ids"])
    passed=m["fixed_errors"]>=1 and m["fixed_errors"]>m["new_errors"] and new_fraud==0 and new_normal==0 and m["skill_metrics"]["fraud_recall"]>=m["base_metrics"]["fraud_recall"] and m["api_error_rate"]==0
    result={"status":"completed","skill_id":revised["skill_id"],"version":"1.0.1","metrics":m,"new_fraud_misses":new_fraud,"new_normal_errors":new_normal,"gate_passed":passed,"accepted":passed,"selection_note":"fresh 40-case five-model silver validation split, hidden from repair agent"};write_json(OUT/"fresh_holdout_validation.json",result);write_jsonl(OUT/"skill_manager_decisions.jsonl",read_jsonl(OUT/"skill_manager_decisions.jsonl")+[{"skill_id":revised["skill_id"],"version":"1.0.1","decision":"accept" if passed else "reject","evidence":"fresh_holdout_validation.json"}]);return ([revised] if passed else []),result

def repair_only():
    preflight();api=API();accepted,result=repair_and_fresh_validate(api);snap=json.loads((OUT/"auto_r4_snapshot.json").read_text(encoding="utf8"));snap.update({"accepted_skill_ids":[f"{x['skill_id']}@{x['version']}" for x in accepted],"behavior_equivalent_to":None if accepted else "Auto-R3","result_status":"accepted_non_empty" if accepted else "safe_inherit","bounded_revision_completed":True,"created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")});write_json(OUT/"auto_r4_snapshot.json",snap);runm=json.loads((OUT/"run_manifest.json").read_text(encoding="utf8"));runm.update({"accepted_skills":len(accepted),"accepted_skill_ids":[x["skill_id"] for x in accepted],"result_status":snap["result_status"],"bounded_revision":{"performed":True,"fresh_holdout":result}});c=cost();runm["cost_latency"]=c;write_json(OUT/"cost_latency.json",c);write_json(OUT/"run_manifest.json",runm);REPORT.mkdir(parents=True,exist_ok=True);(REPORT/"OBJECTIVE_RESULT_ASSESSMENT.md").write_text("# R4客观结果评估\n\n```json\n"+json.dumps(runm,ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8");return runm

def cost():
    vals=list({x["request_id"]:x for x in read_jsonl(PRIVATE/"api_calls.jsonl")}.values());lat=[x.get("latency_ms",0) for x in vals if x.get("parse_status")=="valid"]
    return {"api_calls":len(vals),"api_failures":sum(x.get("parse_status")!="valid" for x in vals),"input_tokens":sum(x.get("input_tokens",0) for x in vals),"output_tokens":sum(x.get("output_tokens",0) for x in vals),"estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in vals),4),"average_latency_ms":round(statistics.mean(lat),1) if lat else 0}

def run(max_cost_rmb=5.0):
    preflight();api=API();rows=generate(api);accepted_cases=dual_accept(api,rows);solver=solve_complete(api,[solver_case(x) for x in accepted_cases],"fr4-reasoner",None);write_jsonl(OUT/"reasoner_outputs.jsonl",solver);r4_fail=core.error_judging(api,accepted_cases,solver);all_fail=combined_failures(r4_fail);write_jsonl(OUT/"combined_confirmed_failures.jsonl",all_fail);clusters,proposals,skills,allowed=propose(api,all_fail);accepted_skills,per=validate_skills(api,allowed)
    snap={"agent_version":"Auto-R4","formal_round_index":2,"parent_agent_version":"Auto-R3","accepted_skill_ids":[f"{x['skill_id']}@{x['version']}" for x in accepted_skills],"observed_skill_ids":[f"{x['skill_id']}@{x.get('version','1.0.0')}" for x in skills if x not in accepted_skills],"behavior_equivalent_to":None if accepted_skills else "Auto-R3","result_status":"accepted_non_empty" if accepted_skills else "safe_inherit","rollback_target":"Auto-R3","created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")};write_json(OUT/"auto_r4_snapshot.json",snap);write_json(OUT/"rollback_manifest.json",{"from":"Auto-R4","to":"Auto-R3","available":True});c=cost();write_json(OUT/"cost_latency.json",c);write_json(OUT/"data_leakage_audit.json",{"paired_24_exposed_to_generation":False,"replay_source_disjoint":True,"formal_test_read":False,"expert_seed_loaded":False})
    summary={"stage":"3.9.4-formal-r4","status":"completed","closed_loop_completed":True,"input_agent":"Auto-R3","output_agent":"Auto-R4","generated_cases":36,"dual_judge_accepted":len(accepted_cases),"reasoner_metrics":basic_metrics(accepted_cases,solver),"r4_confirmed_failures":len(r4_fail),"combined_confirmed_failures":len(all_fail),"failure_clusters":len(clusters),"proposer_operations":len(proposals),"candidate_skills":len(skills),"critic_allowed":len(allowed),"accepted_skills":len(accepted_skills),"accepted_skill_ids":[x["skill_id"] for x in accepted_skills],"result_status":snap["result_status"],"formal_test_read":False,"cost_latency":c,"cost_cap_yuan":max_cost_rmb,"objective_note":"R4定向补证，不代表生产性能；仅通过隔离门槛的Skill进入Auto-R4。"};write_json(OUT/"run_manifest.json",summary)
    REPORT.mkdir(parents=True,exist_ok=True);(REPORT/"OBJECTIVE_RESULT_ASSESSMENT.md").write_text("# R4客观结果评估\n\n```json\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8");return summary

def validate_only():
    required=["challenger_cases.jsonl","accepted_cases.jsonl","reasoner_outputs.jsonl","confirmed_failures.jsonl","combined_confirmed_failures.jsonl","failure_clusters.jsonl","skill_proposals.jsonl","candidate_skills.jsonl","critic_results.jsonl","paired_24_validation.json","historical_replay.json","per_skill_validation.json","skill_manager_decisions.jsonl","auto_r4_snapshot.json","rollback_manifest.json","data_leakage_audit.json","cost_latency.json","run_manifest.json"]
    e=["missing:"+x for x in required if not(OUT/x).exists()]
    if e:return e
    if not quota_ok(read_jsonl(OUT/"accepted_cases.jsonl")):e.append("accepted_quota_invalid")
    snap=json.loads((OUT/"auto_r4_snapshot.json").read_text(encoding="utf8"));dec={x["skill_id"]:x for x in read_jsonl(OUT/"skill_manager_decisions.jsonl")}
    for sid in snap.get("accepted_skill_ids",[]):
        if dec.get(sid.split("@")[0],{}).get("decision")!="accept":e.append("unsafe_acceptance:"+sid)
    if json.loads((OUT/"data_leakage_audit.json").read_text(encoding="utf8"))["formal_test_read"]:e.append("formal_test_leak")
    return e

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["dry-run","run","resume","repair-only","validate-only"],nargs="?",default="run");p.add_argument("--max-cost-rmb",type=float,default=5.0);a=p.parse_args()
    if a.command=="dry-run":preflight();result={"status":"ready","input_agent":"Auto-R3","targeted_cases":36,"formal_test_read":False}
    elif a.command=="validate-only":
        e=validate_only();result={"status":"pass" if not e else "fail","errors":e};print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(1 if e else 0)
    elif a.command=="repair-only":result=repair_only()
    else:result=run(a.max_cost_rmb)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
