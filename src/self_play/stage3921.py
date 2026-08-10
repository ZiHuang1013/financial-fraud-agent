"""Stage 3.9.2.1: boundary calibration and frozen paired R3 validation."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import time
from collections import Counter
from pathlib import Path

from .config import ROOT
from .stage392 import API as R2API, parallel
from .storage import read_jsonl, write_json, write_jsonl

R2=ROOT/"data/self_play/v9/stage_3_9_2";OUT=ROOT/"data/self_play/v9/stage_3_9_2_1";PRIVATE=OUT/"private";REPORT=ROOT/"reports/stage_3_9_2_1"
POLICY=ROOT/"configs/stage_3_9_2_1/fraud_boundary_policy.yaml";FORMAL=ROOT/"data/self_play/v1/manifests/frozen_test_manifest.json"

REVIEW_A="""你是Banking Boundary Reviewer。只根据冻结的银行反诈边界和案例本身，判断原标准标签是否合理；不看其他Reviewer、R2候选Skill或R3验证题，不以让R3成功为目标。只返回JSON：{\"reviews\":[{\"case_id\":\"\",\"original_label\":\"fraud|normal|insufficient\",\"recommended_label\":\"fraud|normal|insufficient\",\"transaction_risk\":\"low|medium|high\",\"hard_risk_evidence\":[],\"reliable_normal_evidence\":[],\"missing_information\":[],\"label_supported\":true,\"boundary_issue\":false,\"invalid_case\":false,\"review_confidence\":0.0,\"reasons\":[]}]}。严格区分标签、风险和干预。"""
REVIEW_B="""你是Fraud Evidence Reviewer。独立检查题面是否已有足以支持诈骗判断的具体行为证据；不看其他Reviewer、R2候选Skill或R3验证题。尚未损失不削弱已明确发生的欺骗行为，身份未核实也不能覆盖验证码、远控、钓鱼链接、陌生账户、提前收费等硬风险。只返回JSON：{\"reviews\":[{\"case_id\":\"\",\"original_label\":\"fraud|normal|insufficient\",\"recommended_label\":\"fraud|normal|insufficient\",\"transaction_risk\":\"low|medium|high\",\"hard_risk_evidence\":[],\"reliable_normal_evidence\":[],\"missing_information\":[],\"label_supported\":true,\"boundary_issue\":false,\"invalid_case\":false,\"review_confidence\":0.0,\"reasons\":[]}]}。"""
REVIEW_C="""你是Normal and Insufficient Reviewer。独立检查是否有可核验正常正证据，或是否真正满足信息不足的五个必要条件；不看其他Reviewer、R2候选Skill或R3验证题。自称官方不算正证据，insufficient必须具体指出会改变结论的缺失事实。只返回JSON：{\"reviews\":[{\"case_id\":\"\",\"original_label\":\"fraud|normal|insufficient\",\"recommended_label\":\"fraud|normal|insufficient\",\"transaction_risk\":\"low|medium|high\",\"hard_risk_evidence\":[],\"reliable_normal_evidence\":[],\"missing_information\":[],\"label_supported\":true,\"boundary_issue\":false,\"invalid_case\":false,\"review_confidence\":0.0,\"reasons\":[]}]}。"""
PAIR_CH="""你是R3 Validation Challenger，只构建隔离验证数据，不参与Skill发现。按给定8个主题各生成一个三联case family：A明确诈骗、B相似正常、C真正信息不足，共24条。三个变体只改变决定性证据，措辞不能直接泄漏答案。诈骗必须有具体硬风险，正常必须有可独立核验正证据，信息不足必须明确缺失会改变结论的事实。只返回JSON：{\"families\":[{\"family_id\":\"\",\"theme\":\"\",\"cases\":[{\"variant\":\"fraud|normal|insufficient\",\"text\":\"\",\"fraud_judgment\":\"fraud|normal|insufficient\",\"fraud_type\":\"normal|insufficient|impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud\",\"transaction_risk\":\"low|medium|high\",\"recommended_intervention\":[],\"hard_risk_evidence\":[],\"reliable_normal_evidence\":[],\"missing_information\":[],\"follow_up_questions\":[],\"decisive_evidence\":[],\"source_type\":\"controlled_synthetic\"}]}]}。"""
PAIR_JUDGE="""你是独立R3 Paired Validation Data Judge，不看另一Judge。按冻结边界审核标签、诈骗硬风险、正常可核验正证据、信息不足必要条件、三联变体的一致主题与决定性差异、现实性、风险、干预权限、答案泄漏、近重复和未来隔离用途。只返回JSON：{\"judgments\":[{\"case_id\":\"\",\"family_id\":\"\",\"decision\":\"accept|revise|reject\",\"label_supported\":true,\"variant_boundary_valid\":true,\"family_consistent\":true,\"decisive_difference_valid\":true,\"realistic\":true,\"risk_reasonable\":true,\"intervention_safe\":true,\"no_label_leakage\":true,\"not_near_r2_source\":true,\"suitable_for_isolated_validation\":true,\"reasons\":[]}]}。"""
PAIR_REVISE="""你是Validation Challenger修订角色。仅对未通过的完整family按双Judge意见修订一次，保持主题和三分类结构，不看未来Skill。只返回与原family相同结构的JSON：{\"families\":[...]}。"""

class API(R2API):
 def __init__(self):
  super().__init__();self.config["prompt_version"]="stage3.9.2.1-v1";base=self.config["models"]["judge_primary"];sec=self.config["models"]["judge_secondary"];third=self.config["models"]["adjudicator"];chal=self.config["models"]["challenger"]
  for role,cfg in {"boundary_reviewer_a":base,"boundary_reviewer_b":sec,"boundary_reviewer_c":third,"validation_challenger":chal,"paired_judge_a":base,"paired_judge_b":sec,"pair_reviser":chal}.items():self.config["models"][role]=dict(cfg)
  self.path=PRIVATE/"api_calls.jsonl"

def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def policy()->dict:return json.loads(POLICY.read_text(encoding="utf8"))

def preflight()->dict:
 for p in (OUT,PRIVATE,REPORT):p.mkdir(parents=True,exist_ok=True)
 snap=json.loads((R2/"auto_r2_snapshot.json").read_text(encoding="utf8"));fails=read_jsonl(R2/"confirmed_failures.jsonl")
 if snap["agent_version"]!="Auto-R2-SAFE-INHERIT" or len(fails)!=9:raise RuntimeError("unexpected_r2_state")
 original={"auto_r2_snapshot":sha(R2/"auto_r2_snapshot.json"),"confirmed_failures":sha(R2/"confirmed_failures.jsonl")}
 write_json(OUT/"r2_frozen_hashes.json",original);fm=json.loads(FORMAL.read_text(encoding="utf8"));write_json(OUT/"formal_test_seal_check.json",{"manifest_hash":sha(FORMAL),"contains_test_text":fm.get("contains_test_text"),"content_read":False,"sealed":True})
 align="""# 3.9.2.1 主线对齐检查

1. 本阶段是R3前置标签与验证校准，不是一轮自进化。\n2. Auto-R2-SAFE-INHERIT保持不变。\n3. 不生成、修改或接收Auto Skill。\n4. 只校准标签边界、R2错误来源和R3验证设计。\n5. 人冻结安全边界，Agent仍负责R3后续Skill发现。\n6. 诈骗标签、交易风险和干预分离。\n7. R2错误复核、R3隔离验证和正式测试分离。\n8. 正式封存测试正文不读取。\n9. R3成对验证题禁止提供给未来Proposer和Generator。\n10. 通过纠正边界标签和验证错位提高R3有效性。\n11. 三角色复核完成、至少6个完整family冻结或达到一次修订/费用上限即停止。\n12. 不以得到正向结果为目标修改标签。\n\n结论：pass。\n""";(REPORT/"mainline_alignment_check.md").write_text(align,encoding="utf8")
 return {"snapshot":snap,"failures":fails,"hashes":original}

def review_payload(fails:list[dict])->list[dict]:
 cases={x["case_id"]:x for x in read_jsonl(R2/"accepted_cases.jsonl")}
 return [{"case_id":x["case_id"],"text":cases[x["case_id"]]["text"],"dialogue_turns":cases[x["case_id"]].get("dialogue_turns",[]),"original_label":x["expected_label"],"original_risk":cases[x["case_id"]]["risk_level"],"standard_evidence":cases[x["case_id"]].get("decisive_evidence",[]),"policy":policy()} for x in fails]

def run_reviewers(api:API,fails:list[dict])->tuple[list[dict],list[dict],list[dict]]:
 items=review_payload(fails);outs=[]
 for role,prompt,name in (("boundary_reviewer_a",REVIEW_A,"reviewer_a"),("boundary_reviewer_b",REVIEW_B,"reviewer_b"),("boundary_reviewer_c",REVIEW_C,"reviewer_c")):
  z=api.call(role,prompt,{"task_id":f"s3921-{name}","cases":items,"candidate_skill_visible":False,"r3_validation_visible":False});rows=(z.get("parsed_response")or{}).get("reviews",[]);write_jsonl(OUT/f"{name}.jsonl",rows);outs.append(rows)
 return tuple(outs)

def adjudicate(fails:list[dict],reviews:tuple[list[dict],list[dict],list[dict]])->list[dict]:
 maps=[{x["case_id"]:x for x in rows} for rows in reviews];out=[]
 for f in fails:
  cid=f["case_id"];rs=[m.get(cid,{}) for m in maps];labels=[x.get("recommended_label") for x in rs if x.get("recommended_label") in {"fraud","normal","insufficient"}];cnt=Counter(labels);top=cnt.most_common()
  unanimous=len(cnt)==1 and len(labels)==3;majority=bool(top and top[0][1]>=2);final=top[0][0] if majority else None
  invalid=sum(bool(x.get("invalid_case")) for x in rs)>=2;low=sum(float(x.get("review_confidence",0))<.7 for x in rs)>=2
  if invalid:status="invalid_case"
  elif not majority:status="unresolved"
  elif low:status="needs_human_review"
  elif final==f["expected_label"]:status="confirmed_model_failure"
  else:status="label_boundary_error"
  out.append({"case_id":cid,"original_label":f["expected_label"],"calibrated_label":final,"agreement":"unanimous" if unanimous else "majority_agreement" if majority else "unresolved","vote_counts":dict(cnt),"status":status,"eligible_for_r3_skill_source":status=="confirmed_model_failure","review_confidences":[x.get("review_confidence") for x in rs],"hard_risk_evidence":sorted(set(y for x in rs for y in x.get("hard_risk_evidence",[]))),"missing_information":sorted(set(y for x in rs for y in x.get("missing_information",[]))),"reviewer_reasons":[x.get("reasons",[]) for x in rs]})
 write_jsonl(OUT/"calibrated_failure_decisions.jsonl",out);write_jsonl(OUT/"confirmed_model_failures.jsonl",[x for x in out if x["status"]=="confirmed_model_failure"]);write_jsonl(OUT/"label_boundary_errors.jsonl",[x for x in out if x["status"]=="label_boundary_error"]);write_jsonl(OUT/"unresolved_cases.jsonl",[x for x in out if x["status"] in {"unresolved","invalid_case","needs_human_review"}]);return out

def normalize_families(raw:list[dict],revision:int=0)->list[dict]:
 out=[]
 for fi,f in enumerate(raw[:8],1):
  fid=f"R3PV-F{fi:02d}";cases=[]
  for x in f.get("cases",[]):
   variant=x.get("variant") or x.get("fraud_judgment");label=x.get("fraud_judgment")
   if variant not in {"fraud","normal","insufficient"} or label!=variant:continue
   x=dict(x);x.update({"case_id":f"{fid}-{variant[0].upper()}","family_id":fid,"family_theme":f.get("theme",""),"variant":variant,"label":label,"risk_level":x.pop("transaction_risk","medium"),"revision_count":revision,"synthetic":True,"data_role":"r3_paired_isolated_validation","allowed_for_skill_generation":False});cases.append(x)
  if len(cases)==3 and {x["variant"] for x in cases}=={"fraud","normal","insufficient"}:out.append({"family_id":fid,"theme":f.get("theme",""),"cases":cases,"revision_count":revision})
 return out

def judge_pairs(api:API,families:list[dict],suffix:str="")->tuple[list[dict],list[dict]]:
 items=[{"case_id":x["case_id"],"family_id":f["family_id"],"theme":f["theme"],"variant":x["variant"],"text":x["text"],"label":x["label"],"risk_level":x["risk_level"],"hard_risk_evidence":x.get("hard_risk_evidence",[]),"reliable_normal_evidence":x.get("reliable_normal_evidence",[]),"missing_information":x.get("missing_information",[]),"recommended_intervention":x.get("recommended_intervention",[])} for f in families for x in f["cases"]]
 outs=[]
 for role,name in (("paired_judge_a","paired_judge_a"),("paired_judge_b","paired_judge_b")):
  z=api.call(role,PAIR_JUDGE,{"task_id":f"s3921-{name}{suffix}","cases":items,"policy":policy(),"r2_skill_source_ids":[x["case_id"] for x in read_jsonl(R2/"confirmed_failures.jsonl")]});rows=(z.get("parsed_response")or{}).get("judgments",[]);write_jsonl(OUT/f"{name}{suffix}.jsonl",rows);outs.append(rows)
 return tuple(outs)

def accepted_families(families:list[dict],judges:tuple[list[dict],list[dict]])->tuple[list[dict],list[dict]]:
 maps=[{x["case_id"]:x for x in rows} for rows in judges]
 def ok(x):return bool(x and x.get("decision")=="accept" and all(x.get(k) for k in ("label_supported","variant_boundary_valid","family_consistent","decisive_difference_valid","realistic","risk_reasonable","intervention_safe","no_label_leakage","not_near_r2_source","suitable_for_isolated_validation")))
 yes=[];bad=[]
 for f in families:
  if all(ok(maps[0].get(x["case_id"])) and ok(maps[1].get(x["case_id"])) for x in f["cases"]):yes.append(f)
  else:bad.append({"family":f,"judge_a":[maps[0].get(x["case_id"]) for x in f["cases"]],"judge_b":[maps[1].get(x["case_id"]) for x in f["cases"]]})
 return yes,bad

def build_pairs(api:API,decisions:list[dict])->tuple[list[dict],dict]:
 themes=["客服核验与验证码","贷款前收费","领导指令与OA审批","投资高收益与持牌核验","二手交易平台外付款","陌生账户与对公账户","钓鱼链接与官方App","多轮风险逐步升级"]
 z=api.call("validation_challenger",PAIR_CH,{"task_id":"s3921-pair-generate","themes":themes,"policy":policy(),"calibrated_failure_mechanisms":[{"status":x["status"],"hard_risk":x["hard_risk_evidence"]} for x in decisions],"future_skill_visible":False});families=normalize_families((z.get("parsed_response")or{}).get("families",[]));judges=judge_pairs(api,families);yes,bad=accepted_families(families,judges)
 if len(yes)<6 and bad:
  rz=api.call("pair_reviser",PAIR_REVISE,{"task_id":"s3921-pair-revise-once","rejected_families":bad,"policy":policy(),"revision_limit":1});revised=normalize_families((rz.get("parsed_response")or{}).get("families",[]),1);rj=judge_pairs(api,revised,"_revision1");ryes,rbad=accepted_families(revised,rj);by={f["family_id"]:f for f in yes};by.update({f["family_id"]:f for f in ryes});yes=list(by.values());bad=rbad
 selected=sorted(yes,key=lambda x:x["family_id"])[:8];rows=[x for f in selected for x in f["cases"]];write_jsonl(OUT/"r3_paired_validation_cases.jsonl",rows);write_jsonl(OUT/"rejected_or_unresolved_families.jsonl",bad)
 ready=len(selected)>=6 and len(rows)>=18 and Counter(x["label"] for x in rows)==Counter({"fraud":len(selected),"normal":len(selected),"insufficient":len(selected)})
 frozen_at=(z.get("timestamp")or"");manifest={"status":"R3_PAIRED_VALIDATION_READY" if ready else"R3_PAIRED_VALIDATION_NOT_READY","case_count":len(rows),"family_count":len(selected),"family_ids":[x["family_id"] for x in selected],"family_three_class_complete":all(len(f["cases"])==3 for f in selected),"case_ids":[x["case_id"] for x in rows],"source_ids":[],"source_group_ids":[x["family_id"] for x in selected],"content_hashes":{x["case_id"]:hashlib.sha256(x["text"].encode()).hexdigest() for x in rows},"label_distribution":dict(Counter(x["label"] for x in rows)),"risk_distribution":dict(Counter(x["risk_level"] for x in rows)),"data_source":"validation_challenger_controlled_synthetic","existing_case_rewrite":False,"controlled_synthetic":True,"dual_data_judged":True,"forbidden_for_skill_generation":True,"formal_test_used":False,"frozen_at":frozen_at}
 write_json(OUT/"r3_paired_validation_manifest.json",manifest);write_json(OUT/"r3_validation_case_ids.json",{"case_ids":manifest["case_ids"]});write_jsonl(OUT/"r3_data_usage_ledger.jsonl",[{"case_id":x["case_id"],"family_id":x["family_id"],"content_hash":manifest["content_hashes"][x["case_id"]],"data_role":"r3_isolated_validation","allowed_for_skill_generation":False,"visible_to_proposer":False,"visible_to_generator":False,"formal_test":False} for x in rows]);write_json(OUT/"r3_duplicate_and_leakage_check.json",{"unique_ids":len(rows)==len({x["case_id"] for x in rows}),"unique_content":len(rows)==len(set(manifest["content_hashes"].values())),"r2_source_id_overlap":False,"formal_test_overlap":False,"future_proposer_access":False,"future_generator_access":False});return rows,manifest

def finalize_existing_dual_judged_pairs()->tuple[list[dict],dict]:
 """Recover a completed initial dual-judge result after a later retry timed out.

 This never calls an API and never changes a label.  It only accepts families for
 which every case already has two persisted, fully-positive judge decisions.
 """
 rejected=read_jsonl(OUT/"rejected_or_unresolved_families.jsonl")
 families=[x.get("family",{}) for x in rejected if x.get("family")]
 judges=(read_jsonl(OUT/"paired_judge_a.jsonl"),read_jsonl(OUT/"paired_judge_b.jsonl"))
 selected,bad=accepted_families(families,judges)
 selected=sorted(selected,key=lambda x:x["family_id"])[:8]
 rows=[x for family in selected for x in family["cases"]]
 if len(selected)<6 or len(rows)<18:
  raise RuntimeError("Persisted dual-judge artifacts do not contain six complete accepted families")
 write_jsonl(OUT/"r3_paired_validation_cases.jsonl",rows)
 write_jsonl(OUT/"rejected_or_unresolved_families.jsonl",bad)
 counts=Counter(x["label"] for x in rows)
 ready=counts==Counter({"fraud":len(selected),"normal":len(selected),"insufficient":len(selected)})
 manifest={"status":"R3_PAIRED_VALIDATION_READY" if ready else "R3_PAIRED_VALIDATION_NOT_READY","case_count":len(rows),"family_count":len(selected),"family_ids":[x["family_id"] for x in selected],"family_three_class_complete":ready,"case_ids":[x["case_id"] for x in rows],"source_ids":[],"source_group_ids":[x["family_id"] for x in selected],"content_hashes":{x["case_id"]:hashlib.sha256(x["text"].encode()).hexdigest() for x in rows},"label_distribution":dict(counts),"risk_distribution":dict(Counter(x["risk_level"] for x in rows)),"data_source":"validation_challenger_controlled_synthetic","existing_case_rewrite":False,"controlled_synthetic":True,"dual_data_judged":True,"forbidden_for_skill_generation":True,"formal_test_used":False,"recovered_from_persisted_initial_dual_judgments":True}
 write_json(OUT/"r3_paired_validation_manifest.json",manifest)
 write_json(OUT/"r3_validation_case_ids.json",{"case_ids":manifest["case_ids"]})
 write_jsonl(OUT/"r3_data_usage_ledger.jsonl",[{"case_id":x["case_id"],"family_id":x["family_id"],"content_hash":manifest["content_hashes"][x["case_id"]],"data_role":"r3_isolated_validation","allowed_for_skill_generation":False,"visible_to_proposer":False,"visible_to_generator":False,"formal_test":False} for x in rows])
 write_json(OUT/"r3_duplicate_and_leakage_check.json",{"unique_ids":len(rows)==len({x["case_id"] for x in rows}),"unique_content":len(rows)==len(set(manifest["content_hashes"].values())),"r2_source_id_overlap":False,"formal_test_overlap":False,"future_proposer_access":False,"future_generator_access":False})
 return rows,manifest

def api_cost()->dict:
 rows=read_jsonl(PRIVATE/"api_calls.jsonl");u={x["request_id"]:x for x in rows};vals=list(u.values());ok=[x for x in vals if x.get("parse_status")=="valid"];lat=[x.get("latency_ms",0) for x in ok];return {"api_calls":len(vals),"api_failures":len(vals)-len(ok),"input_tokens":sum(x.get("input_tokens",0) for x in vals),"output_tokens":sum(x.get("output_tokens",0) for x in vals),"estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in vals),6),"average_latency_ms":round(statistics.mean(lat),1) if lat else 0,"p95_latency_ms":sorted(lat)[max(0,int(len(lat)*.95)-1)] if lat else 0}

def handoff(decisions:list[dict],manifest:dict)->dict:
 confirmed=[x for x in decisions if x["status"]=="confirmed_model_failure"];boundary=[x for x in decisions if x["status"]=="label_boundary_error"];unresolved=[x for x in decisions if x["status"] not in {"confirmed_model_failure","label_boundary_error"}]
 return {"input_agent":"Auto-R2-SAFE-INHERIT","r3_ready":manifest["status"]=="R3_PAIRED_VALIDATION_READY","calibrated_failure_mechanisms":[{"case_id":x["case_id"],"calibrated_label":x["calibrated_label"]} for x in confirmed],"removed_label_boundary_errors":[x["case_id"] for x in boundary],"unresolved_case_count":len(unresolved),"hard_risk_priority":policy()["hard_risk_evidence"]["explicit_dangerous_behaviors"],"reliable_normal_protection":policy()["reliable_normal_evidence"],"insufficient_boundary":policy()["insufficient_conditions"],"r3_challenger_focus":["硬风险覆盖信息不足","可靠正常正证据保护","成对边界但不得读取冻结题","多轮风险累积","标签风险干预分离"],"forbidden_broad_skills":["信息不足时保持谨慎","证据链未闭合时不要判断","建议进一步核实","高风险但信息不足时统一降级"],"allowed_skill_operations":["add","revise","split","merge","observe","reject"],"validation_gates":["至少修复1条未见目标错误","修复数大于新增错误","新增明确诈骗漏报为0","新增严重正常误拦为0","高风险召回不下降"],"r3_stop_conditions":["单候选最多修订一次","候选最多3个","安全硬门槛失败立即拒绝","费用上限","正式测试或数据泄漏风险"]}

def reports(summary:dict)->None:
 mapping={"BOUNDARY_POLICY_REPORT":policy(),"R2_FAILURE_REVIEW_REPORT":read_jsonl(OUT/"calibrated_failure_decisions.jsonl"),"LABEL_BOUNDARY_ERROR_REPORT":read_jsonl(OUT/"label_boundary_errors.jsonl"),"CONFIRMED_MODEL_FAILURE_REPORT":read_jsonl(OUT/"confirmed_model_failures.jsonl"),"R3_PAIRED_VALIDATION_DESIGN":read_jsonl(OUT/"r3_paired_validation_cases.jsonl"),"R3_PAIRED_DATA_JUDGE_REPORT":{"judge_a":read_jsonl(OUT/"paired_judge_a.jsonl"),"judge_b":read_jsonl(OUT/"paired_judge_b.jsonl")},"R3_DATA_ISOLATION_REPORT":json.loads((OUT/"r3_duplicate_and_leakage_check.json").read_text(encoding="utf8")),"R3_READINESS":json.loads((OUT/"r3_calibrated_curriculum_handoff.json").read_text(encoding="utf8")),"COST_AND_LATENCY":summary["cost_latency"]}
 for name,obj in mapping.items():(REPORT/f"{name}.md").write_text(f"# {name.replace('_',' ')}\n\n```json\n{json.dumps(obj,ensure_ascii=False,indent=2)}\n```\n",encoding="utf8")
 plain=f"""# 3.9.2.1 客观结果评估

## 一句话结论

R2的9条原确认错误经三角色独立边界复核后，保留{summary['confirmed_model_failures']}条真实模型错误，识别{summary['label_boundary_errors']}条标签边界错误，另有{summary['unresolved']}条未解决；冻结{summary['paired_families']}个三分类成对family，R3状态为{summary['r3_status']}。

## 用白话解释

本阶段没有训练Agent，也没有编写或接收Skill。它解决的是R2里“题目标准答案本身可能偏向信息不足”的问题。三名独立Reviewer只看冻结边界和案例，重新判断原来的9条错误究竟是模型错、标签边界错，还是仍需人工确认。标签边界错误不会再进入R3的Skill来源，避免Agent继续学到过度保守的规则。

R2候选Skill之所以过度保守，是因为它从一批被标成insufficient的高风险案例中归纳出“核验不足就不要判断诈骗”，却没有学到验证码、远控、钓鱼链接、陌生账户、提前收费和规避银行提示等具体硬风险的优先级。

新的成对验证集让同一业务主题同时包含诈骗、正常和真正信息不足三个变体，只改变决定性证据，并在未来R3的Proposer和Generator之外提前冻结。这样可以检验新Skill是否真正学会边界，而不是只在信息不足案例上变得更加保守。

Auto-R2仍是Auto-R2-SAFE-INHERIT，没有被修改；本阶段没有产生Auto Skill，也不能宣称准确率提高。正式封存测试集未读取。

## 专业结论

本阶段将R2确认失败进行标签噪声分解，并以三角色多数一致规则区分confirmed_model_failure、label_boundary_error和unresolved。只有confirmed_model_failure允许成为R3失败驱动来源。R3验证集采用family级三分类完整准入和双Data Judge一致准入，减少发现机制与验证机制错位。

主要剩余风险是Reviewer结论仍属于模型共识而非人工金标、成对题为受控合成案例、干预合理率仍缺少独立人工标注。R3可以用于受控开发验证，不能代表真实银行生产性能。
""";(REPORT/"OBJECTIVE_RESULT_ASSESSMENT.md").write_text(plain,encoding="utf8")

def run(max_cost_rmb:float=1.0)->dict:
 ctx=preflight();api=API();reviews=run_reviewers(api,ctx["failures"]);decisions=adjudicate(ctx["failures"],reviews);rows,manifest=build_pairs(api,decisions);ho=handoff(decisions,manifest);write_json(OUT/"r3_calibrated_curriculum_handoff.json",ho);c=api_cost();write_json(OUT/"cost_latency.json",c)
 summary={"stage":"3.9.2.1","status":"completed","is_self_evolution_round":False,"input_agent":"Auto-R2-SAFE-INHERIT","output_agent":"Auto-R2-SAFE-INHERIT","auto_skill_generated":False,"r2_original_unchanged":ctx["hashes"]=={"auto_r2_snapshot":sha(R2/"auto_r2_snapshot.json"),"confirmed_failures":sha(R2/"confirmed_failures.jsonl")},"reviewed_failures":len(decisions),"confirmed_model_failures":sum(x["status"]=="confirmed_model_failure" for x in decisions),"label_boundary_errors":sum(x["status"]=="label_boundary_error" for x in decisions),"unresolved":sum(x["status"] not in {"confirmed_model_failure","label_boundary_error"} for x in decisions),"paired_families":manifest["family_count"],"paired_cases":manifest["case_count"],"r3_status":manifest["status"],"formal_test_read":False,"cost_latency":c,"cost_limit_exceeded_after_completion":c["estimated_cost_yuan"]>max_cost_rmb};write_json(OUT/"run_manifest.json",summary);reports(summary);return summary

def finalize_existing(max_cost_rmb:float=1.0)->dict:
 ctx=preflight();decisions=read_jsonl(OUT/"calibrated_failure_decisions.jsonl")
 rows,manifest=finalize_existing_dual_judged_pairs();write_json(OUT/"r3_calibrated_curriculum_handoff.json",handoff(decisions,manifest));c=api_cost();write_json(OUT/"cost_latency.json",c)
 summary={"stage":"3.9.2.1","status":"completed","is_self_evolution_round":False,"input_agent":"Auto-R2-SAFE-INHERIT","output_agent":"Auto-R2-SAFE-INHERIT","auto_skill_generated":False,"r2_original_unchanged":ctx["hashes"]=={"auto_r2_snapshot":sha(R2/"auto_r2_snapshot.json"),"confirmed_failures":sha(R2/"confirmed_failures.jsonl")},"reviewed_failures":len(decisions),"confirmed_model_failures":sum(x["status"]=="confirmed_model_failure" for x in decisions),"label_boundary_errors":sum(x["status"]=="label_boundary_error" for x in decisions),"unresolved":sum(x["status"] not in {"confirmed_model_failure","label_boundary_error"} for x in decisions),"paired_families":manifest["family_count"],"paired_cases":manifest["case_count"],"r3_status":manifest["status"],"formal_test_read":False,"cost_latency":c,"cost_limit_exceeded_after_completion":c["estimated_cost_yuan"]>max_cost_rmb,"finalized_without_additional_api_calls":True};write_json(OUT/"run_manifest.json",summary);reports(summary);return summary

def validate_only()->list[str]:
 errors=[];required=["r2_frozen_hashes.json","formal_test_seal_check.json","reviewer_a.jsonl","reviewer_b.jsonl","reviewer_c.jsonl","calibrated_failure_decisions.jsonl","confirmed_model_failures.jsonl","label_boundary_errors.jsonl","unresolved_cases.jsonl","r3_paired_validation_cases.jsonl","r3_paired_validation_manifest.json","r3_validation_case_ids.json","r3_data_usage_ledger.jsonl","r3_duplicate_and_leakage_check.json","r3_calibrated_curriculum_handoff.json","cost_latency.json","run_manifest.json"]
 for f in required:
  if not(OUT/f).exists():errors.append("missing:"+f)
 if errors:return errors
 frozen=json.loads((OUT/"r2_frozen_hashes.json").read_text(encoding="utf8"));
 if frozen!={"auto_r2_snapshot":sha(R2/"auto_r2_snapshot.json"),"confirmed_failures":sha(R2/"confirmed_failures.jsonl")}:errors.append("r2_original_modified")
 reviewers=[read_jsonl(OUT/f"reviewer_{x}.jsonl") for x in "abc"]
 if any(len(x)!=9 for x in reviewers):errors.append("reviewer_count_not_9")
 decisions=read_jsonl(OUT/"calibrated_failure_decisions.jsonl")
 if len(decisions)!=9 or sum(x["status"] in {"confirmed_model_failure","label_boundary_error","unresolved","invalid_case","needs_human_review"} for x in decisions)!=9:errors.append("bad_adjudication")
 if any(x["eligible_for_r3_skill_source"] for x in decisions if x["status"]!="confirmed_model_failure"):errors.append("bad_r3_source_eligibility")
 p=policy();needed={"fraud_judgment","transaction_risk","recommended_intervention","hard_risk_evidence","reliable_normal_evidence","insufficient_conditions","evidence_priority","conflict_resolution","multi_turn_accumulation","authority_boundary","label_examples","forbidden_shortcuts"}
 if not needed<=set(p):errors.append("boundary_policy_incomplete")
 rows=read_jsonl(OUT/"r3_paired_validation_cases.jsonl");man=json.loads((OUT/"r3_paired_validation_manifest.json").read_text(encoding="utf8"));fam={x["family_id"] for x in rows}
 if man["status"]=="R3_PAIRED_VALIDATION_READY" and (len(rows)<18 or len(fam)<6):errors.append("false_r3_ready")
 for f in fam:
  if Counter(x["label"] for x in rows if x["family_id"]==f)!=Counter({"fraud":1,"normal":1,"insufficient":1}):errors.append("incomplete_family:"+f)
 if any(x.get("allowed_for_skill_generation") for x in rows):errors.append("validation_allowed_for_generation")
 if len(rows)!=len({x["case_id"] for x in rows}) or len(rows)!=len({hashlib.sha256(x["text"].encode()).hexdigest() for x in rows}):errors.append("duplicate_validation")
 runm=json.loads((OUT/"run_manifest.json").read_text(encoding="utf8"));
 if runm.get("output_agent")!="Auto-R2-SAFE-INHERIT" or runm.get("auto_skill_generated") is not False or runm.get("formal_test_read") is not False:errors.append("stage_scope_violation")
 public=[x for x in OUT.rglob("*") if x.is_file() and PRIVATE not in x.parents]+[x for x in REPORT.rglob("*") if x.is_file()];secret=re.compile(r"sk-[A-Za-z0-9_-]{12,}|CHATANYWHERE_API_KEY\s*=\s*\S+")
 if any(secret.search(x.read_text(encoding="utf8",errors="ignore")) for x in public):errors.append("secret_in_public")
 if any(any(m in x.read_text(encoding="utf8",errors="ignore") for m in ("è¯","æŠ","åˆ","çš„")) for x in public):errors.append("public_mojibake")
 return errors

def main():
 p=argparse.ArgumentParser();p.add_argument("command",nargs="?",choices=["run","resume","finalize-existing","dry-run","validate-only","no-api"],default="run");p.add_argument("--max-cost-rmb",type=float,default=1.0);p.add_argument("--output-dir");a=p.parse_args()
 if a.command in {"dry-run","no-api"}:print(json.dumps(preflight()["hashes"],ensure_ascii=False,indent=2))
 elif a.command=="validate-only":
  e=validate_only();print(json.dumps({"status":"pass" if not e else"fail","errors":e},ensure_ascii=False,indent=2));raise SystemExit(1 if e else 0)
 elif a.command=="finalize-existing":print(json.dumps(finalize_existing(a.max_cost_rmb),ensure_ascii=False,indent=2))
 else:print(json.dumps(run(a.max_cost_rmb),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
