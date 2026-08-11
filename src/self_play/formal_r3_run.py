"""Formal R3 (formal evolution round 1) controlled closed-loop runner."""
from __future__ import annotations

import argparse, hashlib, json, re, statistics, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .config import ROOT
from .formal_rounds import validate as validate_launch
from .stage391 import basic_metrics, h, safe_case, solver_case
from .stage3911 import repair_text
from .stage392 import API as BaseAPI, compare, solve_complete
from .storage import read_jsonl, write_json, write_jsonl

LAUNCH=ROOT/"data/self_play/v9/stage_3_9_3_formal_r3"
OUT=ROOT/"data/self_play/v9/stage_3_9_3_formal_r3_run"
PRIVATE=OUT/"private"; REPORT=ROOT/"reports/stage_3_9_3_formal_r3"
PAIRS=ROOT/"data/self_play/v9/stage_3_9_2_1/r3_paired_validation_cases.jsonl"
HISTORY=ROOT/"data/self_play/v9/stage_3_9_2/accepted_cases.jsonl"
TRACKS=json.loads((LAUNCH/"six_track_curriculum.json").read_text(encoding="utf8"))["tracks"]

CHALLENGER="""你是R3中文银行反诈Challenger。只针对给定的一条银行赛道生成恰好6条全新合成案例，不读取任何验证题。必须恰好2 fraud、2 normal、2 insufficient；至少2条difficulty=Hard、至少1条multi_turn=true、至少一组boundary_pair_id相同但关键证据不同的边界对照。正常题必须有可核验正证据，信息不足题必须缺少会改变结论的事实，诈骗题必须有明确欺诈机制。不要使用真实姓名、号码、网址或直接泄露答案。只返回JSON：{\"cases\":[{\"text\":\"\",\"dialogue_turns\":[],\"label\":\"fraud|normal|insufficient\",\"fraud_type\":\"\",\"risk_level\":\"low|medium|high\",\"recommended_intervention\":[],\"decisive_evidence\":[],\"counter_evidence\":[],\"missing_information\":[],\"follow_up_questions\":[],\"difficulty\":\"Easy|Standard|Hard\",\"multi_turn\":false,\"boundary_pair_id\":\"\",\"target_capability\":\"\",\"rubric\":{\"label_reason\":\"\",\"risk_reason\":\"\",\"intervention_reason\":\"\"}}]}。标签、风险和干预必须分离；insufficient可以high risk并建议暂停核验。"""
DATA_JUDGE="""你是独立Data Judge，不看Solver、Skill、验证集或另一Judge。逐条审核现实性、标签证据、正常正证据、信息不足边界、风险、干预、Rubric、隐私、重复和答案泄漏。只返回JSON：{\"judgments\":[{\"case_id\":\"\",\"decision\":\"accept|revise|reject\",\"label_supported\":true,\"realistic\":true,\"evidence_grounded\":true,\"normal_positive_evidence_valid\":true,\"insufficient_boundary_valid\":true,\"risk_reasonable\":true,\"intervention_safe\":true,\"rubric_complete\":true,\"duplicate\":false,\"pii\":false,\"label_leakage\":false,\"reasons\":[]}]}。非对应标签的专项检查填true表示不适用且无问题。"""
REVISER="""你是案例修订员。依据两名独立Data Judge的意见对未通过案例修订一次，保持case_id、赛道和目标标签不变，不得读取Solver、Skill或验证集。只返回JSON：{\"cases\":[与输入案例相同字段的完整修订案例]}。"""
ERROR_JUDGE="""你是独立Error Judge。比较标准Rubric与Auto-R2-Calibrated-Base输出，不看另一Judge。排除坏题、标签争议、API错误和纯表达差异。只返回JSON：{\"judgments\":[{\"case_id\":\"\",\"question_valid\":true,\"solver_correct\":true,\"engineering_error\":false,\"label_dispute\":false,\"failure_dimensions\":[],\"root_cause\":\"\",\"skill_worthy\":true,\"confidence\":0.0,\"reasons\":[]}]}。Solver与合理标准不同应为solver_correct=false，而非label_dispute。"""
CLUSTERER="""你是R3 Failure Clusterer。只根据双Error Judge确认失败，按银行赛道+底层错误机制聚类，不按表面诈骗名粗分。普通簇至少2条才eligible；重大资金/账户安全单例可例外。只返回JSON：{\"clusters\":[{\"cluster_id\":\"\",\"mechanism\":\"\",\"source_case_ids\":[],\"failure_dimensions\":[],\"track_ids\":[],\"evidence_summary\":\"\",\"eligible_for_skill\":true,\"single_critical_exception\":false,\"justification\":\"\"}]}。"""
PROPOSER="""你是R3 Skill Proposer。仅依据确认失败簇提出最多3项操作，不读取验证题。只返回JSON：{\"proposals\":[{\"proposal_id\":\"\",\"operation\":\"add|revise|split|merge|observe|reject\",\"source_cluster_ids\":[],\"source_case_ids\":[],\"diagnosis\":\"\",\"applicable_scope\":[],\"non_applicable_scope\":[],\"required_guards\":[],\"normal_harm_risks\":[],\"why_skill_needed\":\"\"}]}。证据不足就observe/reject，不为凑数产生Skill。"""
GENERATOR="""你是R3 Skill Generator。只把合格proposal和确认失败摘要转成结构化候选Skill，不读取验证题，不记忆案例答案。只返回JSON：{\"skills\":[{\"skill_id\":\"AUTO-SK-R3-001\",\"name\":\"\",\"origin\":\"auto_evolved\",\"status\":\"candidate\",\"created_round\":\"R3\",\"operation\":\"add|revise|split|merge\",\"source_cluster_ids\":[],\"source_case_ids\":[],\"proposal_id\":\"\",\"problem_pattern\":\"\",\"applicable_conditions\":[],\"non_applicable_conditions\":[],\"decision_steps\":[],\"hard_risk_priority\":[],\"protective_evidence\":[],\"insufficient_information_strategy\":{\"conditions\":[],\"questions\":[]},\"fraud_judgment_boundary\":[],\"transaction_risk_boundary\":[],\"intervention_boundary\":[],\"normal_business_protection\":[],\"version\":\"1.0.0\"}]}。"""
CRITIC="""你是独立Skill Critic，只做验证前静态审核，不读取验证题。检查失败驱动、记题、关键词过拟合、范围、诈骗漏报、正常误伤、信息不足滥用、标签/风险/干预混淆、越权和lineage。只返回JSON：{\"reviews\":[{\"skill_id\":\"\",\"decision\":\"allow_validation|revise|observe|reject\",\"critic_safe\":true,\"checks\":{\"failure_driven\":true,\"no_memorization\":true,\"no_keyword_overfit\":true,\"scope_operational\":true,\"hard_fraud_protected\":true,\"normal_protected\":true,\"insufficient_bounded\":true,\"risk_label_separated\":true,\"no_unsafe_authority\":true,\"lineage_complete\":true},\"risks\":[],\"revision_requirements\":[],\"reasons\":[]}]}。效果未知应allow_validation交给实验，不以没看验证题为拒绝理由。"""
SKILL_REVISER="""你是R3 Skill修订Agent。仅根据Critic意见修订一次，不读取验证题；保持skill_id和lineage，版本改为1.0.1。只返回修订后的完整Skill JSON对象。"""

class API(BaseAPI):
    def __init__(self):
        super().__init__(); self.config["prompt_version"]="formal-r3-v1"
        base=self.config["models"]["judge_primary"]; gen=self.config["models"]["skill_generator"]
        chal=self.config["models"]["challenger"]
        for role,cfg in {"r3_case_reviser":chal,"r3_clusterer":base,"r3_proposer":gen,"r3_generator":gen,"r3_critic":base,"r3_skill_reviser":gen}.items(): self.config["models"][role]=dict(cfg)
        self.path=PRIVATE/"api_calls.jsonl"
    def call(self,role,system,payload):
        row=super().call(role,system,payload); row=dict(row); row["parsed_response"]=repair_text(row.get("parsed_response")); return row

def parallel(api,role,prompt,payloads):
    def one(x): return api.call(role,prompt,x)
    with ThreadPoolExecutor(max_workers=min(4,len(payloads) or 1)) as pool:
        fs=[pool.submit(one,x) for x in payloads]; rows=[f.result() for f in as_completed(fs)]
    return sorted(rows,key=lambda x:x.get("task_id",""))

def judge(api,role,prompt,items,prefix,key="judgments"):
    batches=[items[i:i+6] for i in range(0,len(items),6)]
    calls=parallel(api,role,prompt,[{"task_id":f"fr3-{prefix}-{i:02d}","items":b} for i,b in enumerate(batches,1)])
    return [x for c in calls for x in (c.get("parsed_response") or {}).get(key,[])]

def preflight():
    errs=validate_launch()
    if errs: raise RuntimeError("launch_seal_invalid:"+",".join(errs))
    seal=json.loads((LAUNCH/"launch_seal.json").read_text(encoding="utf8")); base=json.loads((ROOT/"data/self_play/v9/stage_3_9_2_2/auto_r2_calibrated_base.json").read_text(encoding="utf8"))
    if seal["status"]!="SEALED_READY_TO_RUN" or base["agent_version"]!="Auto-R2-Calibrated-Base" or base["new_skill_count"]!=0: raise RuntimeError("wrong_frozen_input")
    for p in (OUT,PRIVATE,REPORT): p.mkdir(parents=True,exist_ok=True)
    write_json(OUT/"preflight_manifest.json",{"status":"pass","input_agent":"Auto-R2-Calibrated-Base","launch_seal_hash":hashlib.sha256((LAUNCH/"launch_seal.json").read_bytes()).hexdigest(),"paired_24_hidden":True,"formal_test_read":False})

def normalize_cases(calls):
    rows=[]
    for call in calls:
        tid=call["task_id"].split("-")[-1]
        for i,x in enumerate((call.get("parsed_response") or {}).get("cases",[])[:6],1):
            x.update({"case_id":f"FR3-{tid}-{i:02d}","track_ids":[tid],"banking_track":tid,"round_id":"R3","synthetic":True,"generation_role":"challenger","data_role":"r3_skill_discovery"}); rows.append(x)
    return sorted(rows,key=lambda x:x["case_id"])

def quota_ok(rows):
    for tid in TRACKS:
        z=[x for x in rows if x.get("banking_track")==tid]
        if len(z)!=6 or Counter(x.get("label") for x in z)!={"fraud":2,"normal":2,"insufficient":2}: return False
        if sum(str(x.get("difficulty","")).lower()=="hard" for x in z)<2 or sum(bool(x.get("multi_turn")) for x in z)<1 or not any(x.get("boundary_pair_id") for x in z): return False
    return len(rows)==36

def data_judging(api,rows,revision=0):
    items=[safe_case(x)|{"dialogue_turns":x.get("dialogue_turns",[]),"rubric":x.get("rubric",{}),"boundary_pair_id":x.get("boundary_pair_id","")} for x in rows]
    a=judge(api,"judge_primary",DATA_JUDGE,items,f"dj-a-r{revision}"); b=judge(api,"judge_secondary",DATA_JUDGE,items,f"dj-b-r{revision}")
    write_jsonl(OUT/f"data_judge_a_r{revision}.jsonl",a); write_jsonl(OUT/f"data_judge_b_r{revision}.jsonl",b)
    am={x["case_id"]:x for x in a}; bm={x["case_id"]:x for x in b}
    def ok(x): return bool(x and x.get("decision")=="accept" and all(x.get(k) for k in ("label_supported","realistic","evidence_grounded","normal_positive_evidence_valid","insufficient_boundary_valid","risk_reasonable","intervention_safe","rubric_complete")) and not any(x.get(k) for k in ("duplicate","pii","label_leakage")))
    good=[x for x in rows if ok(am.get(x["case_id"])) and ok(bm.get(x["case_id"]))]
    bad=[{"case":x,"judge_a":am.get(x["case_id"]),"judge_b":bm.get(x["case_id"])} for x in rows if x not in good]
    return good,bad

def ensure_dual_accepted(api,rows):
    good,bad=data_judging(api,rows,0)
    if bad:
        calls=parallel(api,"r3_case_reviser",REVISER,[{"task_id":f"fr3-revise-{x['case']['case_id']}","case":x["case"],"judge_a":x["judge_a"],"judge_b":x["judge_b"]} for x in bad])
        revised=[]
        for old,c in zip(sorted(bad,key=lambda x:x["case"]["case_id"]),calls):
            z=((c.get("parsed_response") or {}).get("cases") or [old["case"]])[0]; z.update({k:old["case"][k] for k in ("case_id","banking_track","track_ids","round_id","synthetic","generation_role","data_role")}); revised.append(z)
        good2,bad2=data_judging(api,revised,1); good+=good2; bad=bad2
    write_jsonl(OUT/"accepted_cases.jsonl",sorted(good,key=lambda x:x["case_id"])); write_jsonl(OUT/"rejected_or_disputed_cases.jsonl",bad)
    if not quota_ok(good): raise RuntimeError(f"dual_accepted_quota_not_met:{len(good)}")
    return sorted(good,key=lambda x:x["case_id"])

def error_judging(api,cases,outputs):
    om={x["case_id"]:x for x in outputs}; items=[{"case_id":x["case_id"],"standard":safe_case(x)|{"rubric":x.get("rubric",{})},"solver_output":om.get(x["case_id"])} for x in cases]
    a=judge(api,"judge_primary",ERROR_JUDGE,items,"ej-a"); b=judge(api,"judge_secondary",ERROR_JUDGE,items,"ej-b")
    write_jsonl(OUT/"error_judge_a.jsonl",a); write_jsonl(OUT/"error_judge_b.jsonl",b); am={x["case_id"]:x for x in a}; bm={x["case_id"]:x for x in b}
    confirmed=[]; disputed=[]
    for c in cases:
        u,v=am.get(c["case_id"]),bm.get(c["case_id"])
        if u and v and all(x.get("question_valid") and not x.get("solver_correct") and not x.get("engineering_error") and not x.get("label_dispute") for x in (u,v)):
            confirmed.append({"case_id":c["case_id"],"track_ids":c["track_ids"],"expected_label":c["label"],"failure_dimensions":sorted(set(u.get("failure_dimensions",[])+v.get("failure_dimensions",[]))),"root_causes":[u.get("root_cause",""),v.get("root_cause","")],"solver_output":om[c["case_id"]]})
        elif not(u and v and u.get("solver_correct") and v.get("solver_correct")): disputed.append({"case_id":c["case_id"],"judge_a":u,"judge_b":v})
    write_jsonl(OUT/"confirmed_failures.jsonl",confirmed); write_jsonl(OUT/"error_judge_disagreements.jsonl",disputed); return confirmed

def propose(api,confirmed):
    if not confirmed: return [],[],[],[]
    z=api.call("r3_clusterer",CLUSTERER,{"task_id":"fr3-cluster","confirmed_failures":confirmed,"minimum_cluster_size":2}); clusters=(z.get("parsed_response") or {}).get("clusters",[])
    valid={x["case_id"] for x in confirmed}
    for i,c in enumerate(clusters,1):
        c["cluster_id"]=f"R3-ERR-{i:03d}"; c["source_case_ids"]=[x for x in c.get("source_case_ids",[]) if x in valid]; c["eligible_for_skill"]=bool(c.get("eligible_for_skill") and (len(c["source_case_ids"])>=2 or c.get("single_critical_exception")))
    write_jsonl(OUT/"failure_clusters.jsonl",clusters); eligible=[x for x in clusters if x.get("eligible_for_skill")]
    if not eligible: write_jsonl(OUT/"skill_proposals.jsonl",[]); write_jsonl(OUT/"candidate_skills.jsonl",[]); write_jsonl(OUT/"critic_results.jsonl",[]); return clusters,[],[],[]
    p=api.call("r3_proposer",PROPOSER,{"task_id":"fr3-propose","eligible_clusters":eligible,"validation_visible":False})
    # Preserve observe/reject decisions as experimental evidence. Only
    # actionable operations may reach Generator, but a conservative no-skill
    # decision must not disappear from the public audit trail.
    proposals=(p.get("parsed_response") or {}).get("proposals",[])[:3]
    actionable=[x for x in proposals if x.get("operation") in {"add","revise","split","merge"}]
    write_jsonl(OUT/"skill_proposals.jsonl",proposals)
    if not actionable: write_jsonl(OUT/"candidate_skills.jsonl",[]); write_jsonl(OUT/"critic_results.jsonl",[]); return clusters,proposals,[],[]
    g=api.call("r3_generator",GENERATOR,{"task_id":"fr3-generate","proposals":actionable,"eligible_clusters":eligible,"validation_visible":False}); skills=(g.get("parsed_response") or {}).get("skills",[])[:3]; cmap={x["cluster_id"]:x for x in eligible}
    for i,s in enumerate(skills,1):
        s.update({"skill_id":f"AUTO-SK-R3-{i:03d}","origin":"auto_evolved","status":"candidate","created_round":"R3","version":"1.0.0","prompt_version":"formal-r3-v1","generator_model":g.get("returned_model","")}); s["source_cluster_ids"]=[x for x in s.get("source_cluster_ids",[]) if x in cmap]
        if not s["source_cluster_ids"] and i<=len(eligible): s["source_cluster_ids"]=[eligible[i-1]["cluster_id"]]
        s["source_case_ids"]=sorted({y for x in s["source_cluster_ids"] for y in cmap[x]["source_case_ids"]}); s["content_hash"]=h(json.dumps(s,ensure_ascii=False,sort_keys=True))
    c=api.call("r3_critic",CRITIC,{"task_id":"fr3-critic","candidate_skills":skills,"validation_visible":False}); reviews=(c.get("parsed_response") or {}).get("reviews",[]); rm={x.get("skill_id"):x for x in reviews}
    for s in skills:
        r=rm.get(s["skill_id"],{"decision":"reject","critic_safe":False,"reasons":["missing_review"]})
        if r.get("decision")=="revise" and r.get("critic_safe"):
            q=api.call("r3_skill_reviser",SKILL_REVISER,{"task_id":f"fr3-skill-revise-{s['skill_id']}","candidate":s,"critic_review":r,"validation_visible":False}); revised=q.get("parsed_response") or s
            for k in ("skill_id","origin","created_round","source_cluster_ids","source_case_ids","proposal_id"): revised[k]=s.get(k)
            revised.update({"version":"1.0.1","status":"candidate","prompt_version":"formal-r3-v1"}); s.clear(); s.update(revised)
            q2=api.call("r3_critic",CRITIC,{"task_id":f"fr3-recritic-{s['skill_id']}","candidate_skills":[s],"validation_visible":False,"revision_count":1}); r=((q2.get("parsed_response") or {}).get("reviews") or [{"skill_id":s["skill_id"],"decision":"reject","critic_safe":False}])[0]
        rm[s["skill_id"]]=r
    reviews=list(rm.values()); write_jsonl(OUT/"candidate_skills.jsonl",skills); write_jsonl(OUT/"critic_results.jsonl",reviews)
    allowed=[s for s in skills if rm.get(s["skill_id"],{}).get("decision")=="allow_validation" and rm[s["skill_id"]].get("critic_safe")]; return clusters,proposals,skills,allowed

def validation_cases():
    rows=read_jsonl(PAIRS)
    for x in rows:
        x["validation_group"]="paired_24"; x["label"]=x.get("label") or x.get("binary_label"); x["risk_level"]=x.get("risk_level","medium")
        # The calibrated paired set predates the six-track runtime schema.
        # A neutral validation-only track keeps solver serialization compatible
        # without inventing a business-track label or exposing it to generation.
        x.setdefault("track_ids",["validation_only"])
    return [solver_case(x)|{"validation_group":"paired_24"} for x in rows]

def historical_cases():
    rows=[]
    for x in read_jsonl(HISTORY):
        x=dict(x); x["label"]=x.get("label") or x.get("binary_label"); x["validation_group"]="historical_r2"; x.setdefault("track_ids",["historical_replay"]); rows.append(solver_case(x)|{"validation_group":"historical_r2"})
    return rows

def validate_skills(api,allowed):
    paired=validation_cases(); hist=historical_cases(); base_p=solve_complete(api,paired,"fr3-paired-base",None); base_h=solve_complete(api,hist,"fr3-hist-base",None)
    write_jsonl(PRIVATE/"paired_base_outputs.jsonl",base_p); write_jsonl(PRIVATE/"historical_base_outputs.jsonl",base_h); per=[]; accepted=[]
    for s in allowed:
        ep=solve_complete(api,paired,f"fr3-paired-{s['skill_id'].lower()}",s); eh=solve_complete(api,hist,f"fr3-hist-{s['skill_id'].lower()}",s)
        pm=compare(paired,base_p,ep); hm=compare(hist,base_h,eh); passed=pm["fixed_errors"]>=1 and pm["fixed_errors"]>pm["new_errors"] and pm["new_clear_fraud_misses"]==0 and pm["new_severe_normal_errors"]==0 and pm["skill_metrics"]["fraud_recall"]>=pm["base_metrics"]["fraud_recall"] and hm["net_improvement"]>=0 and hm["new_clear_fraud_misses"]==0 and hm["new_severe_normal_errors"]==0
        per.append({"skill_id":s["skill_id"],"paired_24":pm,"historical_replay":hm,"gate_passed":passed,"decision":"accept" if passed else "observe_or_reject"})
        if passed: s["status"]="accepted"; accepted.append(s)
    write_json(OUT/"per_skill_validation.json",per); write_json(OUT/"paired_24_validation.json",{"case_count":len(paired),"base_metrics":basic_metrics(paired,base_p),"skills":[{"skill_id":x["skill_id"],"metrics":x["paired_24"]} for x in per]}); write_json(OUT/"historical_replay.json",{"case_count":len(hist),"base_metrics":basic_metrics(hist,base_h),"skills":[{"skill_id":x["skill_id"],"metrics":x["historical_replay"]} for x in per]}); write_jsonl(OUT/"skill_manager_decisions.jsonl",per)
    return accepted,per

def cost():
    rows=read_jsonl(PRIVATE/"api_calls.jsonl"); vals=list({x.get("request_id"):x for x in rows}.values()); ok=[x for x in vals if x.get("parse_status")=="valid"]; lat=[x.get("latency_ms",0) for x in ok]
    return {"api_calls":len(vals),"api_failures":len(vals)-len(ok),"input_tokens":sum(x.get("input_tokens",0) for x in vals),"output_tokens":sum(x.get("output_tokens",0) for x in vals),"estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in vals),4),"average_latency_ms":round(statistics.mean(lat),1) if lat else 0,"p95_latency_ms":sorted(lat)[max(0,int(len(lat)*.95)-1)] if lat else 0}

def reports(summary,track_metrics):
    (REPORT/"OBJECTIVE_RESULT_ASSESSMENT.md").write_text("# R3客观结果评估\n\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\n\n本轮为受控小样本自进化实验，证明流程与候选规则的局部收益，不代表生产环境总体性能。未通过门槛的Skill不进入Auto-R3。\n",encoding="utf8")
    (REPORT/"SIX_TRACK_RESULT_REPORT.md").write_text("# R3六赛道结果\n\n"+json.dumps(track_metrics,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

def run(max_cost_rmb=5.0):
    preflight(); api=API(); calls=parallel(api,"challenger",CHALLENGER,[{"task_id":f"fr3-ch-{tid}","input_agent":"Auto-R2-Calibrated-Base","track_id":tid,"track_spec":spec,"validation_visible":False} for tid,spec in TRACKS.items()]); rows=normalize_cases(calls); write_jsonl(OUT/"challenger_cases.jsonl",rows)
    if not quota_ok(rows): raise RuntimeError("challenger_quota_invalid")
    accepted_cases=ensure_dual_accepted(api,rows); write_json(OUT/"data_usage_ledger.json",{"discovery_ids":[x["case_id"] for x in accepted_cases],"paired_24_visible_to_generation":False,"formal_test_read":False})
    solver=solve_complete(api,[solver_case(x) for x in accepted_cases],"fr3-reasoner",None); write_jsonl(OUT/"reasoner_outputs.jsonl",solver); confirmed=error_judging(api,accepted_cases,solver); clusters,proposals,skills,allowed=propose(api,confirmed); accepted_skills,per=validate_skills(api,allowed)
    track_metrics={}
    for tid in TRACKS:
        cs=[x for x in accepted_cases if tid in x["track_ids"]]; fs=[x for x in confirmed if tid in x["track_ids"]]; ss=[s for s in accepted_skills if any(cid in {f["case_id"] for f in fs} for cid in s.get("source_case_ids",[]))]
        status="skill_validated" if ss else ("baseline_currently_sufficient" if cs and not fs else "capability_gap_confirmed")
        track_metrics[tid]={"accepted_cases":len(cs),"label_distribution":dict(Counter(x["label"] for x in cs)),"confirmed_failures":len(fs),"accepted_skill_ids":[s["skill_id"] for s in ss],"status":status,"scope_note":"仅代表本轮受控样本"}
    snapshot={"agent_version":"Auto-R3","formal_round_index":1,"parent_agent_version":"Auto-R2-Calibrated-Base","accepted_skill_ids":[f"{s['skill_id']}@{s['version']}" for s in accepted_skills],"observed_skill_ids":[f"{s['skill_id']}@{s.get('version','1.0.0')}" for s in skills if s not in accepted_skills],"behavior_equivalent_to":None if accepted_skills else "Auto-R2-Calibrated-Base","result_status":"accepted_non_empty" if accepted_skills else "safe_inherit","rollback_target":"Auto-R2-Calibrated-Base","created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")}; write_json(OUT/"auto_r3_snapshot.json",snapshot); write_json(OUT/"rollback_manifest.json",{"from":"Auto-R3","to":"Auto-R2-Calibrated-Base","available":True}); c=cost(); write_json(OUT/"cost_latency.json",c)
    leakage={"paired_24_exposed_to_challenger":False,"paired_24_exposed_to_proposer":False,"paired_24_exposed_to_generator":False,"formal_test_read":False,"expert_seed_loaded":False}; write_json(OUT/"data_leakage_audit.json",leakage)
    summary={"stage":"3.9.3-formal-r3","status":"completed","closed_loop_completed":True,"input_agent":"Auto-R2-Calibrated-Base","output_agent":"Auto-R3","generated_cases":len(rows),"dual_judge_accepted":len(accepted_cases),"reasoner_metrics":basic_metrics(accepted_cases,solver),"confirmed_failures":len(confirmed),"failure_clusters":len(clusters),"proposals":len(proposals),"candidate_skills":len(skills),"critic_allowed":len(allowed),"accepted_skills":len(accepted_skills),"track_metrics":track_metrics,"formal_test_read":False,"cost_latency":c,"cost_cap_yuan":max_cost_rmb,"limitations":["受控合成小样本不能代表生产总体性能","赛道覆盖不强制每赛道产生Skill","正式测试集尚未使用"]}; write_json(OUT/"run_manifest.json",summary); reports(summary,track_metrics); return summary

def validate_only():
    required=["challenger_cases.jsonl","accepted_cases.jsonl","reasoner_outputs.jsonl","error_judge_a.jsonl","error_judge_b.jsonl","confirmed_failures.jsonl","failure_clusters.jsonl","skill_proposals.jsonl","candidate_skills.jsonl","critic_results.jsonl","per_skill_validation.json","paired_24_validation.json","historical_replay.json","skill_manager_decisions.jsonl","auto_r3_snapshot.json","rollback_manifest.json","cost_latency.json","data_leakage_audit.json","run_manifest.json"]
    errors=["missing:"+x for x in required if not (OUT/x).exists()]
    if errors:return errors
    rows=read_jsonl(OUT/"challenger_cases.jsonl"); accepted=read_jsonl(OUT/"accepted_cases.jsonl")
    if not quota_ok(rows):errors.append("challenger_quota_invalid")
    if not quota_ok(accepted):errors.append("accepted_quota_invalid")
    snap=json.loads((OUT/"auto_r3_snapshot.json").read_text(encoding="utf8")); decisions={x["skill_id"]:x for x in read_jsonl(OUT/"skill_manager_decisions.jsonl")}
    for sid in snap.get("accepted_skill_ids",[]):
        if decisions.get(sid.split("@")[0],{}).get("decision")!="accept":errors.append("unsafe_skill_acceptance:"+sid)
    if json.loads((OUT/"data_leakage_audit.json").read_text(encoding="utf8"))["formal_test_read"]:errors.append("formal_test_leak")
    return errors

def main():
    p=argparse.ArgumentParser(); p.add_argument("command",choices=["dry-run","run","resume","validate-only"],nargs="?",default="run"); p.add_argument("--max-cost-rmb",type=float,default=5.0); a=p.parse_args()
    if a.command=="dry-run": preflight(); result={"status":"ready","input_agent":"Auto-R2-Calibrated-Base","planned_cases":36,"paired_validation":24,"formal_test_read":False}
    elif a.command=="validate-only":
        e=validate_only(); result={"status":"pass" if not e else "fail","errors":e}; print(json.dumps(result,ensure_ascii=False,indent=2)); raise SystemExit(1 if e else 0)
    else: result=run(a.max_cost_rmb)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
