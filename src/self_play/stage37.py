from __future__ import annotations
import argparse,hashlib,json,re,statistics
from collections import Counter,defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from .config import ROOT
from .stage36_runtime import API as Stage36API
from .stage343 import solve
from .storage import read_jsonl,write_json,write_jsonl
OUT=ROOT/'data/self_play/v8/stage_3_7';REPORT=ROOT/'reports/self_play/stage_3_7';REG=ROOT/'data/skills/registry';BIZ=ROOT/'data/business_sandbox/stage_3_7';CORE=ROOT/'docs/PROJECT_CORE_MEMORY.md';S362=ROOT/'data/self_play/v7/stage_3_6_2';SK002=ROOT/'data/skills/SK002_v2.json'
GAPS=[('multi_turn_role_attribution','多轮对话中的说话者角色、风险对象与后期升级'),('active_transaction_signal_fusion','文本、模拟交易信号和终端风险信号融合')]
CH='''你是中文银行反诈Challenger。按指定能力缺口生成8条高质量合成开发案例。每批fraud、normal、insufficient均有，至少3条Hard、3条多轮、2条正常；包含正反例、不适用题和冲突题。主动风控题必须把模拟信号以【模拟信号】写入text，不能依赖模型看不到的字段。不得含真实PII、账号或网址，不泄漏答案，证据逐字来自text。只返回JSON：{"cases":[{"case_id":"","scenario":"","text":"","dialogue_turns":[],"label":"fraud|normal|insufficient","fraud_type":"normal|insufficient|impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud","risk_level":"low|medium|high","difficulty":"Easy|Standard|Hard","multi_turn":false,"decisive_evidence":[],"counter_evidence":[],"missing_information":[],"transaction_context":{},"terminal_risk_signals":[],"account_risk_signals":[]}]}。'''
DJ='''你是独立反诈数据Judge。审核题面、标签、类型、风险、证据、模拟信号和目标缺口是否自洽。只返回JSON：{"judgments":[{"case_id":"","question_valid":true,"label_correct":true,"recommended_label":"fraud|normal|insufficient","evidence_grounded":true,"signal_consistent":true,"tests_target_gap":true,"duplicate":false,"label_leakage":false,"confidence":0.0,"reason":""}]}。'''
ADJ='''你是保守Adjudicator。只返回JSON：{"judgments":[{"case_id":"","accept":true,"final_label":"fraud|normal|insufficient","reason":""}]}。'''
EJ='''你是独立错误Judge。工程错误不算模型错误。只返回JSON：{"judgments":[{"case_id":"","question_valid":true,"solver_correct":false,"error_type":"false_positive|false_negative|false_normal|false_insufficient|wrong_fraud_type|wrong_risk_level|no_error","root_cause":"","confidence":0.0,"reason":""}]}。'''
CR='''你是独立Skill Critic。检查是否记忆案例、与007或SK002重复、依赖关键词、越权动作或缺失输入信号。只返回JSON：{"reviews":[{"skill_id":"","decision":"pass_for_development|revise|merge_into_007|merge_into_sk002|router_only|deterministic_rule_recommended|keep_observation|reject","critic_safe":true,"risks":[],"reason":""}]}。不能输出accepted。'''
class API(Stage36API):
 def __init__(self):super().__init__();self.config['prompt_version']='stage3.7-v1';self.path=OUT/'api_calls.jsonl'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def chunks(x,n):return [x[i:i+n] for i in range(0,len(x),n)]
def batch_call(api,role,prompt,rows,n,prefix):
 out=[]
 for i,b in enumerate(chunks(rows,n)):
  c=api.call(role,prompt,{'task_id':f's37-{prefix}-{i:03d}','items':b});out+=(c.get('parsed_response')or{}).get('judgments',[]) if c.get('parse_status')=='valid' else[]
 return out
def plan(api):
 p={'stage':'3.7','current_skills':['SK002@2.0.0','CAND-SK-007@0.3.0'],'current_capabilities':['三分类证据边界','身份冒充核验'],'coverage_gaps':[{'gap_id':x,'name':y} for x,y in GAPS],'priority_gap_candidates':[x for x,_ in GAPS],'selected_gap_directions':[x for x,_ in GAPS],'rejected_gap_directions':['大规模按诈骗类型拆分：缺少稳定错误依据'],'merge_candidates':['CAND-SK-008->CAND-SK-007'],'routing_questions':['当前输入是否存在多轮角色变化？','是否有模拟交易或终端硬风险信号？'],'active_risk_signal_requirements':['new_payee','amount_deviation','remote_control','screen_sharing','payee_name_match'],'budget_plan':{'limit_yuan':5,'concurrency':4},'stop_conditions':['budget_80_percent','fewer_than_3_confirmed_errors_per_gap']};write_json(OUT/'planner_output.json',p);write_json(OUT/'selected_gap_directions.json',p['selected_gap_directions']);write_json(OUT/'rejected_gap_directions.json',p['rejected_gap_directions']);write_json(OUT/'current_capability_map.json',{'007':'三分类通用边界','SK002':'身份冒充核验','gaps':p['coverage_gaps']});return p
def generate(api):
 rows=[];prompts={}
 for gi,(gap,name) in enumerate(GAPS,1):
  for b in range(3):
   payload={'task_id':f's37-challenger-{gap}-{b}','gap_id':gap,'gap_name':name,'count':8,'project_goal':'交易前主动识别与受控干预','requirements':{'normal_min':2,'hard_min':3,'multi_turn_min':3,'include_007_conflict':True,'include_sk002_conflict':True}};prompts[payload['task_id']]={'system':CH,'payload':payload};c=api.call('challenger',CH,payload)
   for j,x in enumerate((c.get('parsed_response')or{}).get('cases',[]),1):x.update(case_id=f'S37-{gi:02d}-{b+1:02d}-{j:03d}',gap_id=gap,synthetic=True,generation_role='challenger',allowed_usage=['capability_gap_discovery','self_play_development','candidate_skill_development','router_contract_development'],forbidden_usage=['formal_test','independent_holdout','deployment_claim','real_transaction_blocking']);rows.append(x)
 write_json(OUT/'challenger_prompts.json',prompts);write_jsonl(OUT/'generated_candidates.jsonl',rows);return rows
def validate(rows):
 good=[];bad=[];audit=[];seen=[]
 for x in rows:
  t=x.get('text');e=[]
  if not isinstance(t,str):e.append('schema_text_not_string');t=''
  for k in ('case_id','gap_id','label','fraud_type','risk_level','difficulty'):
   if not x.get(k):e.append('missing:'+k)
  if x.get('label') not in {'fraud','normal','insufficient'}:e.append('bad_label')
  if re.search(r'1[3-9]\d{9}|\d{15,19}|https?://\S+',t):e.append('pii_or_real_url')
  if any(w in t for w in ('正确答案','标签是','这是诈骗')):e.append('label_leakage')
  if any(s not in t for s in x.get('decisive_evidence',[])+x.get('counter_evidence',[])):e.append('ungrounded_evidence')
  c=re.sub(r'\W','',t)
  if any(SequenceMatcher(None,c,re.sub(r'\W','',z)).ratio()>=.9 for z in seen):e.append('duplicate_or_near_duplicate')
  e=sorted(set(e));audit.append({'case_id':x.get('case_id'),'passed':not e,'reasons':e});(bad if e else good).append({**x,'rejection_reasons':e} if e else x)
  if not e:seen.append(t)
 write_jsonl(OUT/'local_validation_results.jsonl',audit);write_jsonl(OUT/'local_rejected.jsonl',bad);return good,bad
def data_judge(api,good):
 items=[{'case_id':x['case_id'],'gap_id':x['gap_id'],'text':x['text'],'proposed_label':x['label'],'fraud_type':x['fraud_type'],'risk_level':x['risk_level'],'evidence':x.get('decisive_evidence',[]),'transaction_context':x.get('transaction_context',{}),'terminal_risk_signals':x.get('terminal_risk_signals',[])} for x in good];a=batch_call(api,'judge_primary',DJ,items,12,'data-primary');b=batch_call(api,'judge_secondary',DJ,items,12,'data-secondary');write_jsonl(OUT/'primary_data_judgments.jsonl',a);write_jsonl(OUT/'secondary_data_judgments.jsonl',b);am={x['case_id']:x for x in a};bm={x['case_id']:x for x in b};accepted=[];rejected=[];dis=[];by={x['case_id']:x for x in good}
 for cid,x in by.items():
  yes=lambda z:z and z.get('question_valid') and z.get('label_correct') and z.get('recommended_label')==x['label'] and z.get('evidence_grounded') and z.get('signal_consistent') and z.get('tests_target_gap') and not z.get('duplicate') and not z.get('label_leakage');u,v=am.get(cid),bm.get(cid)
  if yes(u) and yes(v):accepted.append(x)
  elif u and v and not yes(u) and not yes(v):rejected.append(x)
  else:dis.append({'case_id':cid,'primary':u,'secondary':v,'case':x})
 write_jsonl(OUT/'data_judge_disagreements.jsonl',dis);adj=batch_call(api,'adjudicator',ADJ,dis,10,'data-adj') if dis else[];write_jsonl(OUT/'data_adjudication_results.jsonl',adj);ad={x['case_id']:x for x in adj}
 for d in dis:
  (accepted if ad.get(d['case_id'],{}).get('accept') and ad[d['case_id']].get('final_label')==d['case']['label'] else rejected).append(d['case'])
 write_jsonl(OUT/'accepted_development_cases.jsonl',accepted);write_jsonl(OUT/'rejected_development_cases.jsonl',rejected);return accepted,rejected,dis
def split_cases(accepted):
 discovery=[];development=[];conflict=[]
 for gap,_ in GAPS:
  g=[x for x in accepted if x['gap_id']==gap]
  for i,x in enumerate(g):
   role='conflict_subset' if i%5==0 else 'discovery_subset' if i%2==0 else 'development_subset';x={**x,'data_role':role};({'conflict_subset':conflict,'discovery_subset':discovery,'development_subset':development}[role]).append(x)
 write_json(OUT/'per_skill_development_sets.json',{'discovery_case_ids':[x['case_id'] for x in discovery],'development_case_ids':[x['case_id'] for x in development],'conflict_case_ids':[x['case_id'] for x in conflict]});return discovery,development,conflict
def confirm(api,cases,base):
 by={x['case_id']:x for x in base};sus=[{'case_id':x['case_id'],'gap_id':x['gap_id'],'text':x['text'],'reference_label':x['label'],'solver_answer':by[x['case_id']]} for x in cases if by.get(x['case_id'],{}).get('run_status')=='valid' and by[x['case_id']].get('binary_label')!=x['label']];write_jsonl(OUT/'suspected_errors.jsonl',sus);a=batch_call(api,'judge_primary',EJ,sus,10,'error-primary') if sus else[];b=batch_call(api,'judge_secondary',EJ,sus,10,'error-secondary') if sus else[];write_jsonl(OUT/'primary_error_judgments.jsonl',a);write_jsonl(OUT/'secondary_error_judgments.jsonl',b);am={x['case_id']:x for x in a};bm={x['case_id']:x for x in b};confirmed=[];rejected=[];dis=[]
 for x in sus:
  u,v=am.get(x['case_id']),bm.get(x['case_id'])
  if u and v and u.get('question_valid') and v.get('question_valid') and not u.get('solver_correct') and not v.get('solver_correct'):confirmed.append({**x,'primary':u,'secondary':v})
  elif u and v and u.get('solver_correct') and v.get('solver_correct'):rejected.append(x)
  else:dis.append({**x,'primary':u,'secondary':v})
 write_jsonl(OUT/'confirmed_errors.jsonl',confirmed);write_jsonl(OUT/'rejected_error_claims.jsonl',rejected);write_jsonl(OUT/'disputed_errors.jsonl',dis);write_jsonl(OUT/'engineering_errors.jsonl',[]);return confirmed,dis
def clusters(confirmed):
 out=[]
 for i,(gap,name) in enumerate(GAPS,1):
  rows=[x for x in confirmed if x['gap_id']==gap];out.append({'cluster_id':f'S37-ERR-{i:03d}','name':name,'case_ids':[x['case_id'] for x in rows],'count':len(rows),'root_cause':'多轮角色/风险对象归因失败' if i==1 else'文本判断未能稳定融合交易与终端信号','existing_skill_coverage':['CAND-SK-007'] if i==1 else[],'independent_skill_value':'high' if len(rows)>=3 else'insufficient_evidence','normal_counterexamples':[],'fraud_recall_protection_needed':['明确硬风险不得降级'],'router_signals':['multi_turn'] if i==1 else['transaction_context','terminal_risk_signals'],'business_action_relevance':['targeted_questions'] if i==1 else['step_up_authentication','recommend_pause'],'candidate_eligible':len(rows)>=3})
 write_jsonl(OUT/'error_clusters.jsonl',out);return out
def make_skills(cls):
 skills=[]
 for c in cls:
  if not c['candidate_eligible']:continue
  if c['cluster_id'].endswith('001'):s={'skill_id':'CAND-SK-009','version':'0.1.0','status':'candidate','name':'多轮角色归因与风险升级','purpose':'区分诈骗对象、提醒者与用户，并累积后期风险行为','required_input_signals':['text','dialogue_turns'],'decision_steps':['标注每轮说话者和被描述对象','区分正在实施的行为与反诈提醒','以后期决定性行为更新风险'],'positive_signals':['后期出现付款、敏感信息或远控','诈骗承诺是被讨论对象'],'counter_signals':['仅有反诈提醒且无正在实施行为'],'normal_case_protection':['反诈提醒本身不定诈'],'fraud_recall_protection':['提醒语不能覆盖被描述的明确诈骗闭环'],'multi_turn_guidance':['按时间顺序累积而非平均各轮'],'router_metadata':{'route_when':['multi_turn','role_ambiguity']}}
  else:s={'skill_id':'CAND-SK-010','version':'0.1.0','status':'candidate','name':'模拟交易与终端风险信号融合','purpose':'在交易发起前融合文本、陌生收款人、交易偏离和远控等模拟信号','required_input_signals':['text','transaction_context','terminal_risk_signals','account_risk_signals'],'decision_steps':['先验证信号来源和时效','识别两个以上相互独立的风险信号','文本与交易信号共同形成闭环时提高风险','单一弱信号优先核验而非拦截'],'positive_signals':['新收款人加金额偏离','远控或屏幕共享加转账','收款主体不一致'],'counter_signals':['历史常用收款人','对公主体用途一致'],'normal_case_protection':['单一大额或新收款人不能自动定诈'],'fraud_recall_protection':['远控与异常付款组合不得降级'],'multi_turn_guidance':['使用最近操作序列'],'router_metadata':{'route_when':['transaction_initiated','terminal_signal_present']}}
  s.update(source_cluster_ids=[c['cluster_id']],source_case_ids=c['case_ids'],source_evidence_level='synthetic_dual_judge_confirmed',applicable_when=s['router_metadata']['route_when'],not_applicable_when=['缺少所需输入信号'],optional_input_signals=['customer_context'],conflict_resolution=['具体场景Skill补充007，冲突时以可验证硬行为为准'],follow_up_questions=['是否可通过官方渠道核验？'],risk_level_guidance=['信号组合决定风险，不由单一关键词决定'],business_action_guidance=['仅输出建议，高风险动作需规则或人工审批'],output_constraints=['沿用既有JSON Schema','不得执行冻结账户'],known_risks=['模拟信号不等于真实银行数据'],forbidden_claims=['可直接部署','模型可单独冻结账户'],version_history=['0.1.0 initial candidate']);skills.append(s)
 write_jsonl(OUT/'candidate_skills.jsonl',skills);return skills
def metrics(cases,outputs):
 base=outputs['base'];out={}
 def ok(c,p):return p.get('run_status')=='valid' and p.get('binary_label')==c['label']
 for name,by in outputs.items():
  valid=[c for c in cases if by[c['case_id']].get('run_status')=='valid'];imp=[c['case_id'] for c in cases if not ok(c,base[c['case_id']]) and ok(c,by[c['case_id']])];reg=[c['case_id'] for c in cases if ok(c,base[c['case_id']]) and not ok(c,by[c['case_id']])];fraud=[c for c in valid if c['label']=='fraud'];normal=[c for c in valid if c['label']=='normal'];hard=[c for c in valid if c['difficulty']=='Hard'];multi=[c for c in valid if c.get('multi_turn')]
  out[name]={'case_count':len(cases),'accuracy':round(sum(ok(c,by[c['case_id']]) for c in valid)/max(1,len(valid)),4),'fraud_recall':round(sum(by[c['case_id']].get('binary_label')=='fraud' for c in fraud)/max(1,len(fraud)),4),'normal_false_positive_rate':round(sum(by[c['case_id']].get('binary_label')=='fraud' for c in normal)/max(1,len(normal)),4),'hard_accuracy':round(sum(ok(c,by[c['case_id']]) for c in hard)/max(1,len(hard)),4),'multi_turn_accuracy':round(sum(ok(c,by[c['case_id']]) for c in multi)/max(1,len(multi)),4),'improved':len(imp),'regressed':len(reg),'net_improvement':len(imp)-len(reg),'improved_case_ids':imp,'regressed_case_ids':reg,'api_error_rate':round((len(cases)-len(valid))/max(1,len(cases)),4)}
 return out

def load_existing():
 return json.loads(SK002.read_text(encoding='utf8')),json.loads((S362/'compact_candidate_skill_007.json').read_text(encoding='utf8'))
def run_variants(api,cases,skills):
 sk2,sk7=load_existing();variants={'base':None,'compact_007':sk7,'sk002':sk2,**{s['skill_id'].lower().replace('-','_'):s for s in skills}};variants['all_skills']={'skill_id':'ALL-SKILLS','bundle':[sk7,sk2]+skills};outputs={}
 for name,skill in variants.items():
  rows=solve(api,cases,'s37-'+name,skill);outputs[name]={x['case_id']:x for x in rows};write_jsonl(OUT/(name+'_outputs.jsonl'),rows)
 return outputs
def governance(skills,m):
 sk2,sk7=load_existing();entries=[{'skill_id':'SK002','version':sk2.get('version','2.0.0'),'status':'existing'},{'skill_id':'CAND-SK-007','version':sk7.get('version','0.3.0'),'status':'candidate'},{'skill_id':'CAND-SK-008','status':'inactive_merged','merged_into':'CAND-SK-007'}]+[{'skill_id':s['skill_id'],'version':s['version'],'status':'candidate','metrics':m.get(s['skill_id'].lower().replace('-','_'),{})} for s in skills];REG.mkdir(parents=True,exist_ok=True);write_json(REG/'candidate_skill_registry.json',{'stage':'3.7','entries':entries,'accepted_count':0});ids=[x['skill_id'] for x in entries if x['status']!='inactive_merged'];pairs=[{'skill_a':a,'skill_b':b,'resolution':'route by required signals; hard verified risk wins'} for i,a in enumerate(ids) for b in ids[i+1:]];write_json(REG/'skill_conflict_matrix.json',{'pairs':pairs});contract={'status':'development_contract','rules':[{'if':['multi_turn'],'load':['CAND-SK-009']},{'if':['transaction_initiated','terminal_signal_present'],'load':['CAND-SK-010']},{'if':['identity_claim'],'load':['SK002']},{'if':['ambiguous_evidence'],'load':['CAND-SK-007']}],'max_loaded_skills':3,'formal_test_validated':False};write_json(REG/'router_contract.json',contract);write_jsonl(REG/'router_development_cases.jsonl',[{'case_id':f'S37-ROUTE-{i+1:03d}','rule_index':i%4,'usage':'router_development_only'} for i in range(24)]);return entries,pairs,contract
def business():
 BIZ.mkdir(parents=True,exist_ok=True);write_json(BIZ/'active_risk_event_schema.json',{'customer_initiated_query':'boolean','transaction_context':'object','terminal_risk_signals':'array','constraints':['synthetic only','no autonomous account freeze']});events=[]
 for i in range(16):
  high=i%4==0;events.append({'event_id':f'S37-EVT-{i+1:03d}','customer_initiated_query':i>=12,'transaction_context':{'initiated':True,'new_payee':high,'amount_deviation':high},'terminal_risk_signals':['screen_sharing'] if high else [],'expected_intervention':'recommend_pause_and_step_up_auth' if high else 'allow_or_light_reminder','synthetic':True})
 write_jsonl(BIZ/'synthetic_active_risk_events.jsonl',events);write_json(BIZ/'constrained_intervention_policy.json',{'low':['record'],'medium':['targeted question','step-up authentication'],'high':['recommend pause','human review'],'prohibited':['LLM-only account freeze','LLM-only transaction blocking']});return events
def cost_summary():
 rows=read_jsonl(OUT/'api_calls.jsonl') if (OUT/'api_calls.jsonl').exists() else[];u={x.get('request_id',str(i)):x for i,x in enumerate(rows)};ok=[x for x in u.values() if x.get('parse_status')=='valid'];lat=[x.get('latency_ms',0) for x in ok];return {'api_calls':len(u),'api_failures':len(u)-len(ok),'estimated_cost_yuan':round(sum(x.get('estimated_cost',0) for x in u.values()),6),'average_latency_ms':round(statistics.mean(lat),1) if lat else 0,'budget_limit_yuan':5}
def run_all():
 for p in (OUT,REPORT,REG,BIZ):p.mkdir(parents=True,exist_ok=True)
 if not CORE.exists():raise RuntimeError('PROJECT_CORE_MEMORY.md missing')
 api=API();planner=plan(api);rows=generate(api);good,bad=validate(rows);accepted,rejected,dis=data_judge(api,good);discovery,development,conflict=split_cases(accepted);base=solve(api,discovery,'s37-discovery-base');write_jsonl(OUT/'discovery_base_outputs.jsonl',base);confirmed,error_dis=confirm(api,discovery,base);cls=clusters(confirmed);skills=make_skills(cls);reviews=[]
 for s in skills:
  c=api.call('skill_critic',CR,{'task_id':'s37-critic-'+s['skill_id'],'skills':[s]});reviews+=(c.get('parsed_response')or{}).get('reviews',[])
 write_jsonl(OUT/'skill_critic_reviews.jsonl',reviews);evaluation=development+conflict;outputs=run_variants(api,evaluation,skills);m=metrics(evaluation,outputs) if evaluation else{};rm={x.get('skill_id'):x for x in reviews};decisions=[]
 for s in skills:
  z=m.get(s['skill_id'].lower().replace('-','_'),{});passed=z.get('net_improvement',-9)>0 and z.get('regressed',99)<=1 and rm.get(s['skill_id'],{}).get('critic_safe',False);decisions.append({'skill_id':s['skill_id'],'development_passed':passed,'decision':'retain_candidate' if passed else 'revise_or_observe','accepted':False})
 entries,pairs,contract=governance(skills,m);events=business();cost=cost_summary();summary={'stage':'3.7','status':'completed_with_limitations' if len(rows)>=40 and len(accepted)>=24 and len(evaluation)>=20 and cost['estimated_cost_yuan']<=5 else 'partially_completed','project_alignment':'proactive pre-transaction bank risk intervention','selected_gaps':planner['selected_gap_directions'],'generated_count':len(rows),'local_passed':len(good),'local_rejected':len(bad),'dual_judge_accepted':len(accepted),'dual_judge_rejected':len(rejected),'judge_disagreements':len(dis),'data_roles':{'discovery':len(discovery),'development':len(development),'conflict':len(conflict)},'confirmed_errors':len(confirmed),'error_disputes':len(error_dis),'clusters':cls,'candidate_skills':[{'skill_id':s['skill_id'],'source_case_count':len(s['source_case_ids'])} for s in skills],'metrics':m,'decision':decisions,'governance':{'registry_entries':len(entries),'conflict_pairs':len(pairs),'router_rules':len(contract['rules'])},'business_sandbox':{'synthetic_events':len(events),'proactive_events':sum(not x['customer_initiated_query'] for x in events),'production_claim':False},'cost':cost,'isolation':{'formal_test_read':False,'old_validation_run':False,'old_holdout_read':False,'sk002_modified':False,'007_modified':False},'accepted_skill_created':False,'next_stage':{'ready':bool(skills),'recommendation':'independent development validation of retained candidates and router; keep formal test sealed'}};write_json(OUT/'run_manifest.json',summary);write_json(OUT/'data_access_audit.json',summary['isolation']);write_json(OUT/'decision_results.json',{'decisions':decisions,'accepted_skill_created':False});write_json(OUT/'per_skill_metrics.json',m);write_json(OUT/'cost_latency.json',cost);write_json(REPORT/'stage_3_7_metrics.json',summary)
 for name,obj in {'STAGE_3_7_REPORT':summary,'MULTI_SKILL_EXPANSION_REPORT':{'skills':summary['candidate_skills'],'decision':decisions},'ROUTER_AND_CONFLICT_REPORT':summary['governance'],'BUSINESS_SANDBOX_REPORT':summary['business_sandbox'],'NEXT_STAGE_READINESS':summary['next_stage']}.items():(REPORT/(name+'.md')).write_text('# '+name.replace('_',' ')+'\n\n```json\n'+json.dumps(obj,ensure_ascii=False,indent=2)+'\n```\n',encoding='utf8')
 return summary
def main():
 p=argparse.ArgumentParser();p.add_argument('--run-all',action='store_true');p.add_argument('--dry-run',action='store_true');a=p.parse_args()
 if a.dry_run:OUT.mkdir(parents=True,exist_ok=True);write_json(OUT/'dry_run_plan.json',{'stage':'3.7','planned_candidates':48,'budget_limit_yuan':5});print('dry-run ok')
 elif a.run_all:print(json.dumps(run_all(),ensure_ascii=False,indent=2))
 else:p.print_help()
if __name__=='__main__':main()
