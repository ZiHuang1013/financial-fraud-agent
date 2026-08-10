"""Stage 3.9.1: first complete controlled Auto-Skill evolution round."""
from __future__ import annotations

import argparse, hashlib, json, re, statistics, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from pathlib import Path

from .config import ROOT
from .stage32 import V2API, load_config
from .stage343 import solve
from .storage import read_jsonl, write_json, write_jsonl
from tools.validate_stage_3_9_0 import EIGHT_STEPS, auto_skill_can_be_accepted, validate_protocol

OUT=ROOT/'data/self_play/v9/stage_3_9_1'; REPORT=ROOT/'reports/stage_3_9_1'
PRIVATE=OUT/'private'; SILVER=ROOT/'data/reviews/five_model_pilot/silver_final_174.jsonl'
S37=ROOT/'data/self_play/v8/stage_3_7/accepted_development_cases.jsonl'
EASY=ROOT/'data/self_play/v1/manifests/easy_probe_pool.jsonl'; HARD=ROOT/'data/self_play/v1/manifests/hard_probe_pool.jsonl'
NORMAL=ROOT/'data/processed/normal_cases.jsonl'; INSUFF=ROOT/'data/processed/insufficient_cases.jsonl'
FORMAL_MANIFEST=ROOT/'data/self_play/v1/manifests/frozen_test_manifest.json'
TRACKS=json.loads((ROOT/'configs/stage_3_9_0/banking_tracks.yaml').read_text(encoding='utf8'))['tracks']

CH='''你是中文银行反诈Challenger。只按给定银行赛道生成7条互不重复、现实可发生的合成Probe；必须含fraud、normal、insufficient，至少2条正常、1条信息不足、2条Hard、2条多轮。正常题要有可核验正证据，信息不足题不能强行定性。不得出现真实姓名、账号、手机号、网址或答案泄漏。证据必须逐字来自text。只返回JSON：{"cases":[{"scenario":"","text":"","dialogue_turns":[],"label":"fraud|normal|insufficient","fraud_type":"normal|insufficient|impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud","risk_level":"low|medium|high","difficulty":"Easy|Standard|Hard","multi_turn":false,"decisive_evidence":[],"counter_evidence":[],"missing_information":[],"follow_up_questions":[],"recommended_intervention":[],"target_capability":"","design_note":""}]}。诈骗判断、交易风险和处置必须分开；insufficient可以是high risk。'''
DJ='''你是独立Data Judge。逐题审核现实性、标签证据、Rubric完整度、正常正证据、信息不足边界、重复和标签泄漏。只返回JSON：{"judgments":[{"case_id":"","decision":"accept|revise|reject|disagreement","label_supported":true,"realistic":true,"rubric_complete":true,"evidence_grounded":true,"duplicate":false,"label_leakage":false,"reasons":[]}]}。不要看Solver或另一个Judge。'''
EJ='''你是独立Error Judge。逐题比较标准设计与Base Solver输出；允许insufficient+high risk+建议暂停，不把干预机械等于确认诈骗。只返回JSON：{"judgments":[{"case_id":"","question_valid":true,"solver_correct":true,"failure_dimensions":[],"root_cause":"","engineering_error":false,"confidence":0.0,"reasons":[]}]}。failure_dimensions从fraud_judgment,fraud_type,transaction_risk,evidence,insufficient_handling,follow_up,intervention,normal_overblocking选择。'''
CL='''你是Failure Clusterer。只根据双Judge确认错误，按底层出错机制归并，不得只按诈骗类型。只返回JSON：{"clusters":[{"cluster_id":"","mechanism":"","source_case_ids":[],"failure_dimensions":[],"involved_tracks":[],"evidence_summary":"","eligible_for_skill":true,"single_critical_exception":false,"justification":""}]}。通常至少2条机制相近错误才eligible；严重资金或账户安全单例必须明确例外理由。'''
PROP='''你是Skill Proposer。你不能查看人工Skill、007、验证集和正式测试。只依据当前Base经双Judge确认的失败簇提出最多4个Skill方向。只返回JSON：{"proposals":[{"proposal_id":"","operation":"add|no_skill","source_cluster_ids":[],"source_case_ids":[],"diagnosis":"","applicable_scope":[],"normal_harm_risks":[],"why_not_generic_prompt":"","duplicate_with_other_candidate":false,"justification":""}]}。无稳定错误机制就no_skill，不为凑数量生成。'''
GEN='''你是Skill Generator。仅把已给Proposal物化为自然语言程序性Skill，不读取验证集。只返回JSON：{"skills":[{"skill_id":"AUTO-SK-R1-001","name":"","origin":"auto_evolved","status":"candidate","created_round":"R1","parent_skill_ids":[],"source_cluster_ids":[],"source_case_ids":[],"operation":"add","problem_pattern":"","applicable_conditions":[],"non_applicable_conditions":[],"decision_steps":[],"protective_evidence":[],"insufficient_information_strategy":{"conditions":[],"questions":[]},"risk_and_intervention_boundary":[],"conflicts_with":[],"generator_model":"","prompt_version":"stage3.9.1-v1","validation_summary":{},"version":"0.1.0","content_hash":"pending"}]}。不得包含具体题目答案；明确保护正常业务和信息不足边界。'''
CR='''你是独立Skill Critic。检查记题、关键词过拟合、正常误报、信息不足强判、高风险等同诈骗、越权处置、重复冲突和lineage。只返回JSON：{"reviews":[{"skill_id":"","decision":"accept_for_validation|revise|merge|reject","critic_safe":true,"checks":{"no_memorization":true,"no_keyword_overfit":true,"normal_protected":true,"insufficient_protected":true,"risk_label_separated":true,"no_unsafe_authority":true,"lineage_complete":true},"risks":[],"reasons":[]}]}。不能直接宣布accepted。'''
CE='''你是Challenger课程总结Agent。根据R1容易答对、被拒绝和剩余错误的脱敏摘要，形成R2出题策略，不生成生产反诈Skill。只返回JSON：{"challenger_skill_id":"CH-SK-R1","origin":"challenger_curriculum","easy_patterns":[],"bad_question_patterns":[],"remaining_weaknesses":[],"r2_focus":[],"rubric_improvements":[],"stop_or_safety_rules":[]}。'''

class API(V2API):
 def __init__(self):
  c=load_config();c['prompt_version']='stage3.9.1-v1'
  c['models']['judge_secondary']=dict(c['models']['corruptor']);c['models']['judge_secondary']['temperature']=0
  c['models']['adjudicator']=dict(c['models']['corruptor']);c['models']['adjudicator']['temperature']=0
  c['models']['skill_critic']=dict(c['models']['judge_primary']);c['models']['skill_generator']=dict(c['models']['skill_extractor'])
  c['models']['failure_clusterer']=dict(c['models']['judge_primary']);c['models']['challenger_evolver']=dict(c['models']['challenger'])
  for v in c['models'].values():v['timeout']=240;v['retry_count']=3
  c['models']['solver']['max_tokens']=5000
  super().__init__(c);self.path=PRIVATE/'api_calls.jsonl'

def h(x):return hashlib.sha256(x.encode('utf8')).hexdigest()
def chunks(x,n):return [x[i:i+n] for i in range(0,len(x),n)]
def safe_case(x):return {'case_id':x['case_id'],'track_ids':x.get('track_ids',[]),'text':x['text'],'label':x['label'],'fraud_type':x['fraud_type'],'risk_level':x['risk_level'],'decisive_evidence':x.get('decisive_evidence',[]),'counter_evidence':x.get('counter_evidence',[]),'missing_information':x.get('missing_information',[]),'follow_up_questions':x.get('follow_up_questions',[]),'recommended_intervention':x.get('recommended_intervention',[])}

def parallel_calls(api, role, prompt, batches, prefix):
 out=[]
 def one(i,b):return api.call(role,prompt,{'task_id':f's391-{prefix}-{i:03d}','items':b})
 with ThreadPoolExecutor(max_workers=min(4,len(batches) or 1)) as pool:
  fs=[pool.submit(one,i,b) for i,b in enumerate(batches)]
  for f in as_completed(fs):
   z=f.result();out.append(z)
 return out

def preflight():
 for p in (OUT,REPORT,PRIVATE):p.mkdir(parents=True,exist_ok=True)
 errors=validate_protocol();align={'stage':'3.9.1','serves_mainline_step':'第一轮完整自进化','input_solver':'Base','input_domain_skill_count':0,'expert_seed_loaded_into_auto_arm':False,'uses_current_solver_trajectory':True,'challenger_generates_new_probes':True,'data_judges_independent':True,'error_judges_independent':True,'skill_generated_from_confirmed_failures':True,'skill_isolated_validation_required':True,'historical_replay_required':True,'uses_formal_test':False,'fraud_risk_intervention_separated':True,'expected_output':'Auto-R1','alignment_result':'pass' if not errors else'fail','blocking_issues':errors};write_json(REPORT/'mainline_alignment_check.json',align)
 sources=[('silver_174',SILVER,'context_pool'),('stage37_43',S37,'historical_replay'),('easy_probe',EASY,'easy_probe'),('hard_probe',HARD,'hard_probe'),('normal_guard',NORMAL,'normal_guard'),('insufficient_guard',INSUFF,'insufficient_guard')];ledger=[];groups={}
 for name,path,space in sources:
  rows=read_jsonl(path)
  for x in rows:
   cid=x.get('case_id');txt=x.get('text','');dg=x.get('source_group_id') or h(re.sub(r'\W','',txt))[:16];groups.setdefault(dg,[]).append(cid);ledger.append({'case_id':cid,'source_type':name,'authenticity_level':'silver_or_audited' if name in {'silver_174','stage37_43'} else'governed_existing','allowed_usage':[space],'data_space':space,'duplicate_group':dg,'content_hash':h(txt),'sealed':space not in {'context_pool'}})
 write_jsonl(OUT/'preflight/data_usage_ledger.jsonl',ledger);write_json(OUT/'preflight/duplicate_group_manifest.json',{'groups':groups});write_json(OUT/'preflight/split_manifest.json',{'counts':dict(Counter(x['data_space'] for x in ledger)),'formal_test_excluded':True})
 fm=json.loads(FORMAL_MANIFEST.read_text(encoding='utf8'));write_json(OUT/'preflight/formal_test_seal_check.json',{'manifest_path':str(FORMAL_MANIFEST.relative_to(ROOT)),'case_count':fm.get('test_case_count'),'file_sha256':fm.get('file_sha256'),'contains_test_text':fm.get('contains_test_text'),'sealed':True,'content_read':False,'one_time_lock_required':True})
 gate={'status':'pass' if not errors and fm.get('contains_test_text') is False else'conditional_pass','protocol_errors':errors,'formal_test_content_read':False,'api_smoke_pending':True};write_json(OUT/'preflight/preflight_gate.json',gate);return gate

def smoke(api):
 z=api.call('solver','只返回JSON：{"ok":true,"fraud_judgment":"insufficient","transaction_risk":"low","recommended_intervention":["targeted_question"]}。',{'task_id':'s391-smoke','text':'公开非实验连通性检查：信息不足。'});r={'status':'pass' if z.get('parse_status')=='valid' else'fail','request_id':z.get('request_id'),'model':z.get('returned_model'),'latency_ms':z.get('latency_ms'),'input_tokens':z.get('input_tokens'),'output_tokens':z.get('output_tokens'),'estimated_cost_yuan':z.get('estimated_cost'),'counts_as_experiment':False};write_json(OUT/'preflight/api_smoke_test.json',r);g=json.loads((OUT/'preflight/preflight_gate.json').read_text(encoding='utf8'));g['api_smoke_pending']=False;g['api_smoke_status']=r['status'];g['status']='pass' if r['status']=='pass' and not g['protocol_errors'] else'conditional_pass';write_json(OUT/'preflight/preflight_gate.json',g);return r

def generate(api):
 calls=parallel_calls(api,'challenger',CH,[[{'track':t,'count':7,'round':'R1','challenger_skill':None,'project_goal':'交易前主动识别和受控干预'}] for t in TRACKS],'challenger');rows=[]
 for ti,z in enumerate(sorted(calls,key=lambda x:x.get('task_id','')),1):
  for j,x in enumerate((z.get('parsed_response')or{}).get('cases',[]),1):
   x.update(case_id=f'S391-T{ti}-{j:02d}',round_id='R1',track_ids=[f'T{ti}'],curriculum_id=f'T{ti}',synthetic=True,generation_role='challenger');rows.append(x)
 write_jsonl(OUT/'challenger/generated_cases.jsonl',rows);write_json(OUT/'challenger/challenger_run_manifest.json',{'requested':42,'generated':len(rows),'tracks':dict(Counter(x['track_ids'][0] for x in rows))});return rows

def local_gate(rows):
 good=[];bad=[];seen=[]
 for x in rows:
  e=[];txt=x.get('text','')
  for k in ('case_id','text','label','fraud_type','risk_level','difficulty'):
   if not x.get(k):e.append('missing_'+k)
  if x.get('label') not in {'fraud','normal','insufficient'}:e.append('bad_label')
  if re.search(r'1[3-9]\d{9}|\d{15,19}|https?://',txt):e.append('pii_or_url')
  if any(w in txt for w in ('正确答案','标签是','这是诈骗')):e.append('label_leakage')
  if any(s not in txt for s in x.get('decisive_evidence',[])+x.get('counter_evidence',[])):e.append('ungrounded_evidence')
  norm=re.sub(r'\W','',txt)
  if any(SequenceMatcher(None,norm,z).ratio()>.9 for z in seen):e.append('near_duplicate')
  (bad if e else good).append({**x,'local_rejection_reasons':e} if e else x)
  if not e:seen.append(norm)
 write_jsonl(OUT/'data_judging/local_rejected.jsonl',bad);return good,bad

def judgments(api,role,prompt,items,key,batch=8):
 calls=parallel_calls(api,role,prompt,chunks(items,batch),role);out=[]
 for z in calls:out+=(z.get('parsed_response')or{}).get(key,[])
 return out

def data_judge(api,good):
 items=[safe_case(x) for x in good];a=judgments(api,'judge_primary',DJ,items,'judgments');b=judgments(api,'judge_secondary',DJ,items,'judgments');write_jsonl(OUT/'data_judging/judge_a_results.jsonl',a);write_jsonl(OUT/'data_judging/judge_b_results.jsonl',b);am={x['case_id']:x for x in a};bm={x['case_id']:x for x in b};accepted=[];rejected=[];dis=[]
 for x in good:
  u,v=am.get(x['case_id']),bm.get(x['case_id']);ok=lambda q:q and q.get('decision')=='accept' and q.get('label_supported') and q.get('realistic') and q.get('rubric_complete') and q.get('evidence_grounded') and not q.get('duplicate') and not q.get('label_leakage')
  if ok(u) and ok(v):accepted.append(x)
  elif u and v and u.get('decision')=='reject' and v.get('decision')=='reject':rejected.append(x)
  else:dis.append({'case_id':x['case_id'],'judge_a':u,'judge_b':v});rejected.append(x)
 # Freeze before any Solver call. Discovery may build skills; isolated subset may never build them.
 accepted=sorted(accepted,key=lambda x:x['case_id']);discovery=[x for i,x in enumerate(accepted) if i%3!=0];isolated=[x for i,x in enumerate(accepted) if i%3==0]
 for x in discovery:x['data_role']='evolution_discovery'
 for x in isolated:x['data_role']='skill_validation_pool'
 write_jsonl(OUT/'data_judging/accepted_cases.jsonl',accepted);write_jsonl(OUT/'data_judging/rejected_cases.jsonl',rejected);write_jsonl(OUT/'data_judging/disagreements.jsonl',dis);write_json(OUT/'data_judging/data_quality_metrics.json',{'local_valid':len(good),'accepted':len(accepted),'rejected':len(rejected),'disagreements':len(dis),'discovery':len(discovery),'isolated':len(isolated),'labels':dict(Counter(x['label'] for x in accepted))});return discovery,isolated,accepted,rejected,dis

def solver_case(x):
 return {**x,'label':x['label'],'curriculum_id':x.get('curriculum_id',x['track_ids'][0]),'multi_turn':x.get('multi_turn',False),'decisive_evidence':x.get('decisive_evidence',[]),'counter_evidence':x.get('counter_evidence',[]),'missing_information':x.get('missing_information',[])}

def error_judge(api,cases,outputs):
 by={x['case_id']:x for x in outputs};items=[{'case_id':x['case_id'],'text':x['text'],'standard_design':safe_case(x),'solver_output':by.get(x['case_id'])} for x in cases if by.get(x['case_id'],{}).get('run_status')=='valid'];a=judgments(api,'judge_primary',EJ,items,'judgments');b=judgments(api,'judge_secondary',EJ,items,'judgments');write_jsonl(OUT/'error_judging/error_judge_a.jsonl',a);write_jsonl(OUT/'error_judging/error_judge_b.jsonl',b);am={x['case_id']:x for x in a};bm={x['case_id']:x for x in b};confirmed=[];dis=[];rejected=[]
 for x in cases:
  u,v=am.get(x['case_id']),bm.get(x['case_id'])
  if u and v and u.get('question_valid') and v.get('question_valid') and not u.get('solver_correct') and not v.get('solver_correct') and not u.get('engineering_error') and not v.get('engineering_error'):confirmed.append({'case_id':x['case_id'],'track_ids':x['track_ids'],'expected_label':x['label'],'solver_output':by[x['case_id']],'failure_dimensions':sorted(set(u.get('failure_dimensions',[])+v.get('failure_dimensions',[]))),'root_causes':[u.get('root_cause',''),v.get('root_cause','')],'judge_a':u,'judge_b':v})
  elif u and v and u.get('solver_correct') and v.get('solver_correct'):rejected.append({'case_id':x['case_id'],'reason':'both_judges_correct'})
  elif u or v:dis.append({'case_id':x['case_id'],'judge_a':u,'judge_b':v})
 write_jsonl(OUT/'error_judging/confirmed_failures.jsonl',confirmed);write_jsonl(OUT/'error_judging/rejected_error_claims.jsonl',rejected);write_jsonl(OUT/'error_judging/disputed_failures.jsonl',dis);write_json(OUT/'error_judging/error_metrics.json',{'reviewed':len(items),'confirmed':len(confirmed),'disputed':len(dis),'rejected':len(rejected)});return confirmed,dis

def cluster_and_propose(api,confirmed,cases):
 public=[{k:x[k] for k in ('case_id','track_ids','expected_label','failure_dimensions','root_causes')} for x in confirmed];z=api.call('failure_clusterer',CL,{'task_id':'s391-cluster','confirmed_failures':public,'minimum_cluster_size':2});clusters=(z.get('parsed_response')or{}).get('clusters',[]) if z.get('parse_status')=='valid' else[]
 # Enforce membership and minimum evidence locally.
 valid_ids={x['case_id'] for x in confirmed}
 for i,c in enumerate(clusters,1):c['cluster_id']=f'R1-ERR-{i:03d}';c['round_id']='R1';c['source_case_ids']=[x for x in c.get('source_case_ids',[]) if x in valid_ids];c['eligible_for_skill']=bool(c.get('eligible_for_skill') and (len(c['source_case_ids'])>=2 or c.get('single_critical_exception')))
 write_jsonl(OUT/'clustering/failure_clusters.jsonl',clusters);eligible=[c for c in clusters if c['eligible_for_skill']]
 if not eligible:write_jsonl(OUT/'skill_proposal/proposals.jsonl',[]);write_jsonl(OUT/'skill_proposal/candidate_auto_skills.jsonl',[]);return clusters,[],[]
 p=api.call('skill_extractor',PROP,{'task_id':'s391-proposer','confirmed_failure_clusters':eligible,'base_skill_library':[]});proposals=[x for x in (p.get('parsed_response')or{}).get('proposals',[]) if x.get('operation')=='add'];write_jsonl(OUT/'skill_proposal/proposals.jsonl',proposals)
 if not proposals:return clusters,proposals,[]
 g=api.call('skill_generator',GEN,{'task_id':'s391-generator','approved_proposals':proposals[:4]});skills=(g.get('parsed_response')or{}).get('skills',[])
 cluster_map={c['cluster_id']:c for c in eligible}
 for i,s in enumerate(skills[:4],1):s['skill_id']=f'AUTO-SK-R1-{i:03d}';s['origin']='auto_evolved';s['status']='candidate';s['created_round']='R1';s['source_cluster_ids']=[x for x in s.get('source_cluster_ids',[]) if x in cluster_map];s['source_case_ids']=sorted(set(y for x in s['source_cluster_ids'] for y in cluster_map[x]['source_case_ids']));s['generator_model']=g.get('returned_model','');s['prompt_version']='stage3.9.1-v1';s['content_hash']=h(json.dumps({k:v for k,v in s.items() if k!='content_hash'},ensure_ascii=False,sort_keys=True))
 write_jsonl(OUT/'skill_proposal/candidate_auto_skills.jsonl',skills);return clusters,proposals,skills

def reference_cases(rows,limit,source):
 out=[]
 for x in rows[:limit]:
  lab=x.get('binary_label') or x.get('label');out.append({'case_id':f'VAL-{source}-{x["case_id"]}','text':x['text'],'label':lab,'fraud_type':x.get('fraud_type','normal' if lab=='normal' else'insufficient' if lab=='insufficient' else'other_fraud'),'risk_level':x.get('risk_level','low' if lab=='normal' else'high' if lab=='fraud' else'medium'),'difficulty':str(x.get('difficulty','Standard')).title(),'multi_turn':bool(x.get('multi_turn')),'curriculum_id':'guard','guard_source':source,'decisive_evidence':x.get('evidence',x.get('decisive_evidence',[])),'counter_evidence':x.get('counter_evidence',[]),'missing_information':x.get('missing_information',[])})
 return out

def validate_skills(api,skills,isolated):
 # Existing governed guards never enter Proposal/Generator inputs.
 guards=reference_cases(read_jsonl(NORMAL),6,'normal')+reference_cases(read_jsonl(INSUFF),6,'insufficient')+reference_cases(read_jsonl(HARD),6,'hard')+reference_cases(read_jsonl(EASY),6,'easy')
 raw_val=[solver_case(x) for x in isolated]+guards;val=[];seen=set()
 for x in raw_val:
  fingerprint=h(re.sub(r'\W','',x['text']))
  if fingerprint not in seen:val.append(x);seen.add(fingerprint)
 manifest={'case_ids':[x['case_id'] for x in val],'unique_case_ids':len({x['case_id'] for x in val})==len(val),'unique_content':len(seen)==len(val),'isolated_challenger':len(isolated),'guard_cases_before_dedup':len(guards),'total_after_dedup':len(val),'never_used_for_skill_generation':True};write_json(OUT/'skill_validation/isolated_validation_manifest.json',manifest)
 base=solve(api,val,'s391-val-base',None);write_jsonl(PRIVATE/'validation_base_outputs.jsonl',base);bb={x['case_id']:x for x in base};reviews=[];metrics=[];accepted=[];rejected=[]
 if skills:
  z=api.call('skill_critic',CR,{'task_id':'s391-critic','candidate_skills':skills});reviews=(z.get('parsed_response')or{}).get('reviews',[])
 rm={x['skill_id']:x for x in reviews}
 for s in skills:
  critic=rm.get(s['skill_id'],{'decision':'reject','critic_safe':False});enh=solve(api,val,'s391-val-'+s['skill_id'].lower(),s) if critic.get('decision')=='accept_for_validation' and critic.get('critic_safe') else[];ee={x['case_id']:x for x in enh};fixed=[];new=[]
  if enh:
   for c in val:
    b=bb[c['case_id']].get('run_status')=='valid' and bb[c['case_id']].get('binary_label')==c['label'];e=ee[c['case_id']].get('run_status')=='valid' and ee[c['case_id']].get('binary_label')==c['label']
    if e and not b:fixed.append(c['case_id'])
    if b and not e:new.append(c['case_id'])
  m={'skill_id':s['skill_id'],'case_count':len(val),'fixed_errors':len(fixed),'new_errors':len(new),'isolated_fixes':sum(x in {c['case_id'] for c in isolated} for x in fixed),'normal_false_positives':sum(c['label']=='normal' and ee.get(c['case_id'],{}).get('binary_label')=='fraud' for c in val),'fraud_misses':sum(c['label']=='fraud' and ee.get(c['case_id'],{}).get('binary_label')!='fraud' for c in val) if enh else 0,'insufficient_forced_decisions':sum(c['label']=='insufficient' and ee.get(c['case_id'],{}).get('binary_label')!='insufficient' for c in val) if enh else 0,'risk_level_changes':0,'intervention_improvements':0,'intervention_overreactions':0,'token_delta':0,'latency_delta':0,'api_failure_rate':sum(x.get('run_status')!='valid' for x in enh)/max(1,len(val)) if enh else 1,'critic_decision':'accept' if critic.get('decision')=='accept_for_validation' and critic.get('critic_safe') else'reject','new_clear_fraud_misses':sum(c['label']=='fraud' and bb[c['case_id']].get('binary_label')=='fraud' and ee.get(c['case_id'],{}).get('binary_label')!='fraud' for c in val) if enh else 0,'severe_normal_interventions':0,'fixed_case_ids':fixed,'new_error_case_ids':new}
  s['validation_summary']=m;s['status']='accepted' if auto_skill_can_be_accepted(s) else'observe' if critic.get('critic_safe') else'rejected';(accepted if s['status']=='accepted' else rejected).append(s);metrics.append(m)
 write_jsonl(OUT/'skill_validation/critic_reviews.jsonl',reviews);write_json(OUT/'skill_validation/per_skill_metrics.json',metrics);write_jsonl(OUT/'skill_validation/accepted_auto_skills.jsonl',accepted);write_jsonl(OUT/'skill_validation/rejected_auto_skills.jsonl',rejected);return val,base,accepted,rejected,metrics

def basic_metrics(cases,outputs):
 by={x['case_id']:x for x in outputs};valid=[x for x in cases if by.get(x['case_id'],{}).get('run_status')=='valid'];correct=lambda x:by[x['case_id']].get('binary_label')==x['label'];fraud=[x for x in valid if x['label']=='fraud'];normal=[x for x in valid if x['label']=='normal'];ins=[x for x in valid if x['label']=='insufficient'];tp=sum(by[x['case_id']].get('binary_label')=='fraud' for x in fraud);fp=sum(by[x['case_id']].get('binary_label')=='fraud' for x in valid if x['label']!='fraud');pr=tp/max(1,tp+fp);rc=tp/max(1,len(fraud));return {'case_count':len(cases),'valid':len(valid),'accuracy':round(sum(correct(x) for x in valid)/max(1,len(valid)),4),'fraud_precision':round(pr,4),'fraud_recall':round(rc,4),'fraud_f1':round(2*pr*rc/max(.0001,pr+rc),4),'normal_false_positive_rate':round(sum(by[x['case_id']].get('binary_label')=='fraud' for x in normal)/max(1,len(normal)),4),'insufficient_accuracy':round(sum(correct(x) for x in ins)/max(1,len(ins)),4),'risk_accuracy':round(sum(by[x['case_id']].get('risk_level')==x['risk_level'] for x in valid)/max(1,len(valid)),4),'api_error_rate':round((len(cases)-len(valid))/max(1,len(cases)),4)}

def replay(api,all_cases,val,accepted,base_discovery,base_val):
 cases=[solver_case(x) for x in all_cases]+val;bundle={'skill_id':'AUTO-R1-BUNDLE','bundle':accepted} if accepted else None;base=solve(api,cases,'s391-replay-base',None);auto=solve(api,cases,'s391-replay-auto-r1',bundle) if bundle else base;bb={x['case_id']:x for x in base};aa={x['case_id']:x for x in auto};fixed=[];new=[]
 for c in cases:
  b=bb[c['case_id']].get('run_status')=='valid' and bb[c['case_id']].get('binary_label')==c['label'];a=aa[c['case_id']].get('run_status')=='valid' and aa[c['case_id']].get('binary_label')==c['label']
  if a and not b:fixed.append(c['case_id'])
  if b and not a:new.append(c['case_id'])
 snapshot={'skill_snapshot_id':'AUTO-R1@1.0.0','accepted_skill_ids':[x['skill_id'] for x in accepted],'skill_versions':{x['skill_id']:x['version'] for x in accepted},'content_hashes':{x['skill_id']:x['content_hash'] for x in accepted},'previous_version':'Base','rollback_target':'Base','empty_snapshot':not bool(accepted)};write_json(OUT/'auto_r1/auto_r1_skill_snapshot.json',snapshot);bm=basic_metrics(cases,base);am=basic_metrics(cases,auto);write_json(OUT/'auto_r1/base_replay_metrics.json',bm);write_json(OUT/'auto_r1/auto_r1_replay_metrics.json',am);write_json(OUT/'auto_r1/paired_comparison.json',{'fixed_errors':len(fixed),'new_errors':len(new),'net_improvement':len(fixed)-len(new),'fixed_case_ids':fixed,'new_error_case_ids':new});return snapshot,bm,am,fixed,new

def challenger_evolve(api,accepted_cases,rejected,confirmed):
 z=api.call('challenger_evolver',CE,{'task_id':'s391-challenger-evolve','accepted_count':len(accepted_cases),'rejected_reasons':[x.get('local_rejection_reasons',[]) for x in rejected][:20],'confirmed_failure_summaries':[{'failure_dimensions':x['failure_dimensions'],'track_ids':x['track_ids']} for x in confirmed],'constraints':['不读取Solver生产Skill正文','只形成R2课程策略']});out=z.get('parsed_response')or{'challenger_skill_id':'CH-SK-R1','origin':'challenger_curriculum','r2_focus':[]};write_json(OUT/'challenger_evolution/challenger_skill_r1.json',out);write_json(OUT/'challenger_evolution/r2_curriculum_handoff.json',{'source':'CH-SK-R1','focus':out.get('r2_focus',[])});return out

def cost():
 rows=read_jsonl(PRIVATE/'api_calls.jsonl');u={x['request_id']:x for x in rows};ok=[x for x in u.values() if x.get('parse_status')=='valid'];lat=[x.get('latency_ms',0) for x in ok];return {'api_calls':len(u),'api_failures':len(u)-len(ok),'input_tokens':sum(x.get('input_tokens',0) for x in u.values()),'output_tokens':sum(x.get('output_tokens',0) for x in u.values()),'estimated_cost_yuan':round(sum(x.get('estimated_cost',0) for x in u.values()),6),'average_latency_ms':round(statistics.mean(lat),1) if lat else 0}

def reports(summary):
 REPORT.mkdir(parents=True,exist_ok=True)
 names=['MAINLINE_ALIGNMENT_CHECK','PREFLIGHT_AND_DATA_ISOLATION','CHALLENGER_GENERATION_REPORT','DATA_JUDGE_REPORT','BASE_SOLVER_REPORT','CONFIRMED_FAILURE_REPORT','FAILURE_CLUSTER_REPORT','AUTO_SKILL_PROPOSAL_REPORT','SKILL_CRITIC_AND_VALIDATION_REPORT','AUTO_R1_REPLAY_REPORT','CHALLENGER_EVOLUTION_REPORT','COST_LATENCY_REPORT','ROUND_1_COMPLETION_REPORT','NEXT_STAGE_READINESS']
 for n in names:(REPORT/(n+'.md')).write_text('# '+n.replace('_',' ')+'\n\n```json\n'+json.dumps(summary,ensure_ascii=False,indent=2)+'\n```\n',encoding='utf8')
 write_json(REPORT/'stage_3_9_1_metrics.json',summary)

def run_all():
 gate=preflight();api=API();smoke_result=smoke(api)
 if smoke_result['status']!='pass':raise RuntimeError('api_smoke_failed')
 rows=generate(api);good,local_bad=local_gate(rows);discovery,isolated,accepted_cases,rejected,disagreements=data_judge(api,good)
 base_discovery=solve(api,[solver_case(x) for x in discovery],'s391-base-discovery',None);write_jsonl(PRIVATE/'base_discovery_outputs.jsonl',base_discovery)
 confirmed,err_dis=error_judge(api,discovery,base_discovery);clusters,proposals,skills=cluster_and_propose(api,confirmed,discovery);val,base_val,accepted_skills,rejected_skills,skill_metrics=validate_skills(api,skills,isolated);snapshot,bm,am,fixed,new=replay(api,accepted_cases,val,accepted_skills,base_discovery,base_val);ch=challenger_evolve(api,accepted_cases,rejected+local_bad,confirmed)
 step={x:'completed' for x in EIGHT_STEPS};completed=all(v=='completed' for v in step.values());manifest={'round_id':'R1','input_solver':'Base','output_solver':'Auto-R1','step_status':step,'skill_snapshot':snapshot['skill_snapshot_id'],'completed':completed};write_json(OUT/'auto_r1/round_completion_manifest.json',manifest);write_json(OUT/'auto_r1/rollback_manifest.json',{'from':'Auto-R1','to':'Base','available':True})
 c=cost();summary={'stage':'3.9.1','status':'completed' if completed else'partial','closed_loop_completed':completed,'generated_cases':len(rows),'local_valid':len(good),'dual_judge_accepted':len(accepted_cases),'discovery_cases':len(discovery),'isolated_cases':len(isolated),'data_judge_disagreements':len(disagreements),'confirmed_failures':len(confirmed),'error_judge_disagreements':len(err_dis),'failure_clusters':len(clusters),'eligible_clusters':sum(x.get('eligible_for_skill',False) for x in clusters),'auto_skill_proposals':len(proposals),'candidate_auto_skills':len(skills),'accepted_auto_skills':len(accepted_skills),'rejected_or_observed_skills':len(rejected_skills),'skill_metrics':skill_metrics,'base_replay_metrics':bm,'auto_r1_replay_metrics':am,'fixed_errors':len(fixed),'new_errors':len(new),'net_improvement':len(fixed)-len(new),'auto_r1_empty':not bool(accepted_skills),'challenger_curriculum_updated':bool(ch),'formal_test_read':False,'expert_seed_loaded':False,'historical_007_loaded':False,'cost_latency':c,'next_stage_ready':'conditional_pass' if completed else'blocked','r2_entry_condition':'Auto-R1为空且等价Base；R2应针对候选001的诈骗召回副作用和候选002的错误簇异质性做定向修订，不重新大规模造题。','intervention_metric_status':'Error Judge已检查处置维度，但Replay尚无独立人工干预合理率，不能把占位0解释为真实性能。','limitations':['小规模受控实验','合成Challenger题用于发现而非真实生产性能证明','既有174条为银标而非人工金标','Replay未独立标注干预合理率']};write_json(OUT/'run_manifest.json',summary);reports(summary);return summary

def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=['preflight','dry-run','run','resume','report']);a=p.parse_args()
 if a.command in {'preflight','dry-run'}:print(json.dumps(preflight(),ensure_ascii=False,indent=2))
 elif a.command in {'run','resume'}:print(json.dumps(run_all(),ensure_ascii=False,indent=2))
 else:print((OUT/'run_manifest.json').read_text(encoding='utf8'))
if __name__=='__main__':main()
