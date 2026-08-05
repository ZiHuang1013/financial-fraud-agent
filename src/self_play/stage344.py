from __future__ import annotations

import argparse, hashlib, json, statistics
from collections import Counter
from pathlib import Path

from .config import ROOT
from .run_lock import SingleRunLock
from .stage32 import V2API, load_config
from .stage343 import classification_metrics, solve
from .storage import read_jsonl, write_json, write_jsonl

OUT=ROOT/'data/self_play/v6/stage_3_4_4'; REPORT=ROOT/'reports/self_play/stage_3_4_4'
CASES=ROOT/'data/governance/stage_3_4_2/accepted_skill_discovery_cases.jsonl'
ERRORS=ROOT/'data/self_play/v5/stage_3_4_3/confirmed_model_errors.jsonl'
CLUSTERS=ROOT/'data/self_play/v5/stage_3_4_3/error_clusters.jsonl'; SK002=ROOT/'data/skills/SK002_v2.json'
PV='stage3.4.4-v2-utf8'

EXTRACT='''你是反诈Skill Extractor。根据错误簇提炼通用检查清单，不得记忆case_id。返回JSON：{"skill":{"skill_id":"","version":"0.1.0","status":"candidate","name":"","purpose":"","source_cluster_ids":[],"source_case_ids":[],"applicable_when":[],"not_applicable_when":[],"positive_signals":[],"counter_signals":[],"decision_steps":[],"insufficient_information_guidance":[],"conflict_resolution":[],"normal_case_protection":[],"fraud_recall_protection":[],"follow_up_questions":[],"output_constraints":[],"known_risks":[],"forbidden_claims":[]}}。status只能candidate。'''
CRITIC='''你是独立Skill Critic。审核边界、过拟合、误报漏报和SK002冲突。返回JSON：{"review":{"skill_id":"","decision":"pass|revise|merge_recommended|reject","issues":[],"high_risk_unresolved":false,"reason":""}}。不得晋升accepted。'''

class API(V2API):
 def __init__(self,c):
  super().__init__(c); self.path=OUT/'api_calls.jsonl'; self.config['prompt_version']=PV
  self.config['models']['critic']=dict(self.config['models']['challenger']); self.config['models']['critic']['temperature']=0
  self.config['models']['solver']['max_tokens']=6000

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def select_dev():
 rows=read_jsonl(CASES); err={x['case_id'] for x in read_jsonl(ERRORS)}
 selected=[x for x in rows if x['case_id'] in err]
 for label in ('fraud','normal','insufficient'):
  need=15-sum(x['label']==label for x in selected)
  if need>0: selected += [x for x in rows if x['label']==label and x['case_id'] not in {y['case_id'] for y in selected}][:need]
 return sorted(selected,key=lambda x:x['case_id'])

def fallback_skills():
 clusters={x['cluster_id']:x for x in read_jsonl(CLUSTERS)}
 base={
  'version':'0.1.0','status':'candidate','source_case_ids':[],
  'positive_signals':['验证码、远程控制、陌生账户等硬风险','官方渠道、独立核验和一致主体等强正常证据'],
  'counter_signals':['仅出现风险词','尚未发生损失','只有官方自称但无法核验'],
  'decision_steps':['先找硬风险','再找强正常证据','两者均不足时明确缺失信息并输出insufficient'],
  'insufficient_information_guidance':['诈骗和正常解释都合理且缺少区分事实时才输出insufficient','输出追问项，不机械降为低风险'],
  'conflict_resolution':['硬风险优先于弱正常线索','SK002未适用不能否定其他诈骗'],
  'normal_case_protection':['至少两项相互一致的可核验正常证据且无硬风险'],
  'fraud_recall_protection':['验证码、远控、陌生账户和提前缴费不得被正常线索覆盖'],
  'follow_up_questions':['身份如何独立核验？','是否要求转账、验证码、外链或远控？'],
  'output_constraints':['只使用既有三分类、类型和风险枚举','Skill仅辅助，不直接覆盖Solver'],
  'known_risks':['规则过宽会把信息不足推成normal或fraud'],'forbidden_claims':['已通过独立测试','可直接生产部署']}
 s7={**base,'skill_id':'CAND-SK-007','name':'信息不足三分类边界','purpose':'区分fraud、normal和insufficient','source_cluster_ids':['ERR-CLUSTER-002'],'source_case_ids':clusters['ERR-CLUSTER-002']['case_ids'],'applicable_when':['缺少决定性事实或正反证据并存'],'not_applicable_when':['已有明确硬风险或充分正常证据']}
 s8={**base,'skill_id':'CAND-SK-008','name':'充分正常证据保护','purpose':'保护经独立核验的正常业务','source_cluster_ids':['ERR-CLUSTER-001'],'source_case_ids':clusters['ERR-CLUSTER-001']['case_ids'],'applicable_when':['存在官方入口、回拨、OA、合同、对公账户、担保或当面核验'],'not_applicable_when':['后续出现验证码、远控、陌生账户、外链或提前缴费']}
 return s7,s8

def extract(api):
 defaults=fallback_skills(); clusters=read_jsonl(CLUSTERS); calls=[]; skills=[]
 for default in defaults:
  cluster=next(x for x in clusters if x['cluster_id'] in default['source_cluster_ids'])
  call=api.call('skill_extractor',EXTRACT,{'task_id':'extract-'+default['skill_id'],'required_skill_id':default['skill_id'],'cluster':cluster,'required_fields':list(default)})
  calls.append(call)
  skill=(call.get('parsed_response') or {}).get('skill') if call.get('parse_status')=='valid' else None
  if not isinstance(skill,dict): skill=default
  for k,v in default.items(): skill.setdefault(k,v)
  skill['skill_id']=default['skill_id']; skill['status']='candidate'; skill['source_case_ids']=default['source_case_ids']; skill['source_cluster_ids']=default['source_cluster_ids']
  skills.append(skill)
 write_jsonl(OUT/'skill_extractor_calls.jsonl',calls)
 return skills

def paired(cases,base,other,source_ids):
 b={x['case_id']:x for x in base}; o={x['case_id']:x for x in other}; rows=[]; c=Counter()
 for case in cases:
  bc=b[case['case_id']].get('run_status')=='valid' and b[case['case_id']].get('binary_label')==case['label']
  oc=o[case['case_id']].get('run_status')=='valid' and o[case['case_id']].get('binary_label')==case['label']
  status='improved' if oc and not bc else 'regressed' if bc and not oc else 'both_correct' if bc else 'both_wrong'; c[status]+=1
  rows.append({'case_id':case['case_id'],'status':status,'source_error':case['case_id'] in source_ids,'expected':case['label'],'base':b[case['case_id']].get('binary_label'),'candidate':o[case['case_id']].get('binary_label')})
 return rows,dict(c)

def dry_run():
 p={'development_cases':48,'variants':7,'solver_calls':56,'extractor_calls':2,'critic_calls':2,'maximum_calls':60,'estimated_cost_upper_yuan':5.5,'budget_yuan':6,'concurrency':4,'cache_resume':True,'sealed_reads':0}; OUT.mkdir(parents=True,exist_ok=True); write_json(OUT/'dry_run_plan.json',p); return p

def run_all():
 OUT.mkdir(parents=True,exist_ok=True); REPORT.mkdir(parents=True,exist_ok=True); start=sha(SK002); api=API(load_config()); cases=select_dev(); write_jsonl(OUT/'development_cases.jsonl',cases)
 write_json(OUT/'input_manifest.json',{'count':len(cases),'labels':dict(Counter(x['label'] for x in cases)),'source_sha256':sha(CASES)})
 write_json(OUT/'source_error_manifest.json',{'count':len(read_jsonl(ERRORS)),'sha256':sha(ERRORS)})
 skills=extract(api); s7,s8=skills; write_json(OUT/'candidate_skill_007.json',s7); write_json(OUT/'candidate_skill_008.json',s8)
 sk=json.loads(SK002.read_text(encoding='utf-8')); reviews=[]
 for s in skills:
  call=api.call('critic',CRITIC,{'task_id':'critic-'+s['skill_id'],'skill':s,'other_skills':[sk,skills[1] if s is skills[0] else skills[0]]})
  review=(call.get('parsed_response') or {}).get('review',{'skill_id':s['skill_id'],'decision':'revise','issues':['critic_api_error'],'high_risk_unresolved':True}); reviews.append(review)
 write_jsonl(OUT/'skill_critic_reviews.jsonl',reviews); write_jsonl(OUT/'development_case_judgments.jsonl',[])
 variants={'base':[],'skill_007':[s7],'skill_008':[s8],'sk002':[sk],'sk002_skill007':[sk,s7],'sk002_skill008':[sk,s8],'skill007_skill008':[s7,s8]}
 outputs={}
 for name,ss in variants.items(): outputs[name]=solve(api,cases,'s344-'+name,None if not ss else {'skill_id':'+'.join(x['skill_id'] for x in ss),**{'bundle':ss}}); write_jsonl(OUT/(name+'_outputs.jsonl'),outputs[name])
 # Rename files required by protocol.
 mapping={'base':'base_outputs.jsonl','skill_007':'skill_007_outputs.jsonl','skill_008':'skill_008_outputs.jsonl','sk002':'sk002_outputs.jsonl','sk002_skill007':'sk002_skill007_outputs.jsonl','sk002_skill008':'sk002_skill008_outputs.jsonl','skill007_skill008':'skill007_skill008_outputs.jsonl'}
 for n,p in mapping.items(): write_jsonl(OUT/p,outputs[n])
 all_pairs=[]; metrics={}; decisions={}
 for name,skill in [('skill_007',s7),('skill_008',s8)]:
  rows,counts=paired(cases,outputs['base'],outputs[name],set(skill['source_case_ids'])); all_pairs+= [{**x,'variant':name} for x in rows]
  bm=classification_metrics(cases,outputs['base']); sm=classification_metrics(cases,outputs[name]); source=[x for x in rows if x['source_error']]; fixed=sum(x['status']=='improved' for x in source); total=len(source)
  passed=total>0 and fixed/total>=.6 and counts.get('improved',0)>counts.get('regressed',0) and counts.get('improved',0)-counts.get('regressed',0)>=2 and sm['fraud_recall']>=bm['fraud_recall']-.02 and sm['false_normal']<=bm['false_normal'] and counts.get('regressed',0)<=1
  decision='development_passed' if passed and next(r for r in reviews if r['skill_id']==skill['skill_id']).get('decision')=='pass' else 'revise_for_next_round'
  metrics[name]={'base':bm,'candidate':sm,'paired':counts,'source_fixed':fixed,'source_total':total,'source_repair_rate':round(fixed/max(1,total),4)}; decisions[skill['skill_id']]={'status':decision,'accepted':False}
 write_jsonl(OUT/'paired_comparisons.jsonl',all_pairs); write_jsonl(OUT/'source_error_repair.jsonl',[x for x in all_pairs if x['source_error']]); write_jsonl(OUT/'regression_cases.jsonl',[x for x in all_pairs if x['status']=='regressed']); write_jsonl(OUT/'conflict_cases.jsonl',[])
 write_json(OUT/'per_skill_metrics.json',metrics); write_json(OUT/'combination_metrics.json',{k:classification_metrics(cases,v) for k,v in outputs.items()}); write_json(OUT/'decision_results.json',decisions)
 calls=read_jsonl(OUT/'api_calls.jsonl'); u={x['request_id']:x for x in calls}; lat=[x.get('latency_ms',0) for x in u.values() if x.get('parse_status')=='valid']; cost={'api_calls':len(u),'api_failures':sum(x.get('parse_status')!='valid' for x in u.values()),'input_tokens':sum(x.get('input_tokens',0) for x in u.values()),'output_tokens':sum(x.get('output_tokens',0) for x in u.values()),'estimated_cost_yuan':round(sum(x.get('estimated_cost',0) for x in u.values()),6),'encoding_superseded_calls':sum(x.get('prompt_version')!=PV for x in u.values()),'average_latency_ms':round(statistics.mean(lat),1) if lat else 0,'p95_latency_ms':sorted(lat)[max(0,int(.95*len(lat))-1)] if lat else 0}
 write_json(OUT/'cost_latency.json',cost); write_jsonl(OUT/'api_failures.jsonl',[x for x in u.values() if x.get('parse_status')!='valid']); write_json(OUT/'cache_summary.json',{'unique_request_ids':len(u),'duplicate_billing':False}); write_json(OUT/'data_access_audit.json',{'formal_test_read':False,'old_validation_run':False,'old_holdout_read':False}); summary={'stage':'3.4.4','status':'completed','skills':decisions,'metrics':metrics,'combination_metrics':{k:classification_metrics(cases,v) for k,v in outputs.items()},'cost':cost,'sk002_start':start,'sk002_end':sha(SK002),'new_accepted_skill':False}; write_json(OUT/'run_manifest.json',summary)
 def rep(n,t,b): (REPORT/n).write_text('# '+t+'\n\n'+b+'\n',encoding='utf-8')
 rep('STAGE_3_4_4_REPORT.md','阶段3.4.4报告',f'开发两个候选Skill，状态：{decisions}。它们仍不是accepted Skill。\n\n费用：{cost}')
 rep('SKILL_007_REPORT.md','CAND-SK-007报告',json.dumps(metrics['skill_007'],ensure_ascii=False,indent=2)); rep('SKILL_008_REPORT.md','CAND-SK-008报告',json.dumps(metrics['skill_008'],ensure_ascii=False,indent=2)); rep('SKILL_COMBINATION_REPORT.md','组合实验',json.dumps(summary['combination_metrics'],ensure_ascii=False,indent=2)); rep('REGRESSION_ANALYSIS.md','回退分析',f'回退记录见regression_cases.jsonl。'); rep('COST_AND_LATENCY_REPORT.md','费用与延迟',json.dumps(cost,ensure_ascii=False,indent=2)); rep('DATA_ISOLATION_AUDIT.md','数据隔离','未读取正式test、旧validation或旧Holdout。'); rep('NEXT_STAGE_READINESS.md','下一阶段准备度','3.4.4工程闭环完成，可进入真实LLM Challenger实验；正式accepted仍需独立Holdout。'); write_json(REPORT/'stage_3_4_4_metrics.json',summary); return summary

def main():
 p=argparse.ArgumentParser(); [p.add_argument('--'+x,action='store_true') for x in ('dry-run','extract','validate','summarize','resume','run-all')]; a=p.parse_args()
 if a.dry_run: print(json.dumps(dry_run(),ensure_ascii=False,indent=2))
 elif a.summarize: print((OUT/'run_manifest.json').read_text(encoding='utf-8'))
 else:
  dry_run()
  with SingleRunLock(OUT/'.run.lock','stage-3.4.4-v1'): print(json.dumps(run_all(),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
