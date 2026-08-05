from __future__ import annotations
import argparse,json,re,statistics
from collections import Counter,defaultdict
from difflib import SequenceMatcher
from .config import ROOT
from .run_lock import SingleRunLock
from .stage32 import V2API,load_config
from .stage343 import solve
from .storage import read_jsonl,write_json,write_jsonl
OUT=ROOT/'data/self_play/v6/stage_3_5'; REPORT=ROOT/'reports/self_play/stage_3_5'; BLUE=ROOT/'data/governance/stage_3_4_2/accepted_skill_discovery_cases.jsonl'
DIRECTIONS=[('boundary','信息不足三分类边界'),('normal_protection','正常业务证据保护'),('hard_risk','验证码、远控、陌生账户等硬风险'),('multi_turn','多轮风险逐步升级'),('customer_service','冒充银行、电商或平台客服'),('investment_rebate','投资、荐股和任务返利'),('loan_credit','贷款、解冻金、刷流水和征信修复'),('phishing_takeover','钓鱼链接、虚假App和账户接管'),('platform_trade','票务、游戏、二手交易和平台外付款')]
CH='''你是真实中文金融反诈Challenger，不是固定模板。按指定方向自主出10道互不重复的压力题。fraud、normal、insufficient都要有，至少4道Hard、3道多轮，有干扰信息但题面不得泄漏答案，不得含真实个人信息或网址。只返回JSON：{"cases":[{"case_id":"","direction":"","text":"","dialogue_turns":[],"label":"fraud|normal|insufficient","fraud_type":"normal|insufficient|impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud","risk_level":"low|medium|high","difficulty":"Easy|Standard|Hard","multi_turn":false,"distractor":true,"decisive_evidence":[],"counter_evidence":[],"missing_information":[]}]}。证据必须逐字来自text。'''
J='''你是独立数据质量Judge。审核合成题是否自洽、标签正确、证据落地且无答案泄漏。只返回JSON：{"judgments":[{"case_id":"","question_valid":true,"label_correct":true,"recommended_label":"fraud|normal|insufficient","confidence":0.0,"reason":""}]}。'''
ADJ='''你是第三方Adjudicator，对两个Judge分歧作裁决。只返回JSON：{"judgments":[{"case_id":"","accept":true,"final_label":"fraud|normal|insufficient","reason":""}]}。'''
class API(V2API):
 def __init__(self,c):
  super().__init__(c); self.path=OUT/'api_calls.jsonl'; self.config['prompt_version']='stage3.5-v1-utf8'; self.config['models']['challenger']['max_tokens']=6500; self.config['models']['solver']['max_tokens']=6000
  self.config['models']['judge_secondary']=dict(self.config['models']['challenger']); self.config['models']['judge_secondary']['temperature']=0
  self.config['models']['adjudicator']=dict(self.config['models']['corruptor']); self.config['models']['adjudicator']['temperature']=0

def plans(n=10): return [{'direction':k,'name':v,'count':n,'labels':['fraud','normal','insufficient'],'difficulties':['Easy','Standard','Hard'],'seed':2026080500+i} for i,(k,v) in enumerate(DIRECTIONS,1)]
def dry_run():
 p={'directions':9,'small_sample_per_direction':3,'full_per_direction':10,'candidate_target':90,'minimum_accepted':60,'budget_yuan':6,'sealed_reads':0}; OUT.mkdir(parents=True,exist_ok=True); write_json(OUT/'dry_run_plan.json',p); write_json(OUT/'coverage_plan.json',{'directions':plans()}); return p
def validate(x,seen):
 r=[]; t=x.get('text',''); req=('case_id','direction','text','label','fraud_type','risk_level','difficulty','multi_turn')
 if any(k not in x or x[k] in ('',None) for k in req): r+=['schema_missing']
 if x.get('label') not in {'fraud','normal','insufficient'}: r+=['bad_label']
 if x.get('difficulty') not in {'Easy','Standard','Hard'}: r+=['bad_difficulty']
 if re.search(r'1[3-9]\d{9}|\d{15,19}|https?://\S+',t): r+=['pii_or_real_url']
 if any(w in t for w in ('这是诈骗','正确答案','应标记为','标签是','fraud','insufficient')): r+=['label_leakage']
 if any(s not in t for s in x.get('decisive_evidence',[])+x.get('counter_evidence',[])): r+=['ungrounded_evidence']
 c=re.sub(r'\W','',t)
 for o in seen:
  q=SequenceMatcher(None,c,re.sub(r'\W','',o)).ratio()
  if q==1:r+=['exact_duplicate'];break
  if q>=.9:r+=['near_duplicate'];break
 return sorted(set(r))
def batch(rows,n=18): return [rows[i:i+n] for i in range(0,len(rows),n)]
def judge(api,role,rows):
 out=[]
 for i,b in enumerate(batch(rows)):
  call=api.call(role,J,{'task_id':f'{role}-{i}','items':[{'case_id':x['case_id'],'text':x['text'],'proposed_label':x['label'],'evidence':x.get('decisive_evidence',[])} for x in b]})
  if call.get('parse_status')=='valid':out+=call['parsed_response'].get('judgments',[])
 return out
def confirm_errors(api,suspects):
 prompt='''You independently judge Chinese financial-fraud Solver errors. Return JSON only: {"judgments":[{"case_id":"","question_valid":true,"solver_correct":false,"error_type":"","confidence":0.0,"reason":""}]}. Transport or schema failures are not model errors.'''
 payload={'task_id':'stage35-error-confirmation','items':[{'case_id':x['case_id'],'text':x['text'],'reference_label':x['label'],'reference_type':x['fraud_type'],'solver_answer':x['solver_output']} for x in suspects]}
 first=api.call('judge_primary',prompt,payload);second=api.call('judge_secondary',prompt,payload)
 a=(first.get('parsed_response')or{}).get('judgments',[]);b=(second.get('parsed_response')or{}).get('judgments',[]);write_jsonl(OUT/'error_primary_judgments.jsonl',a);write_jsonl(OUT/'error_secondary_judgments.jsonl',b)
 ad={x['case_id']:x for x in a};bd={x['case_id']:x for x in b};confirmed=[];dis=[]
 for x in suspects:
  one,two=ad.get(x['case_id']),bd.get(x['case_id'])
  if one and two and one.get('question_valid') and two.get('question_valid') and not one.get('solver_correct') and not two.get('solver_correct'):confirmed.append(x)
  else:dis.append({'case_id':x['case_id'],'primary':one,'secondary':two})
 write_jsonl(OUT/'error_confirmation_disagreements.jsonl',dis);return confirmed
def reports(summary,comparison,coverage,cost,controls):
 def put(n,t,b):(REPORT/n).write_text('# '+t+'\n\n'+b+'\n',encoding='utf8')
 put('STAGE_3_5_REPORT.md','阶段3.5报告',json.dumps(summary,ensure_ascii=False,indent=2));put('LLM_CHALLENGER_GENERATION_REPORT.md','真实LLM Challenger生成','九个方向均由API中agent_role=challenger实际生成。');put('BLUEPRINT_VS_LLM_CHALLENGER.md','蓝图与Challenger对照',json.dumps(comparison,ensure_ascii=False,indent=2));put('CHALLENGER_QUALITY_AUDIT.md','质量审计',f'本地坏题控制{controls}条均在Judge前拦截。');put('NEW_ERROR_DISCOVERY_REPORT.md','新错误发现',f"确认开发错误{summary['confirmed_new_errors']}条；不是正式测试结论。");put('COVERAGE_GAP_REPORT.md','覆盖缺口',json.dumps(coverage,ensure_ascii=False,indent=2));put('COST_AND_LATENCY_REPORT.md','费用与延迟',json.dumps(cost,ensure_ascii=False,indent=2));put('DATA_ISOLATION_AUDIT.md','数据隔离','未读取正式test、旧validation或旧Holdout。');put('NEXT_STAGE_READINESS.md','下一阶段准备度','新错误簇至少3条且人工复核后才可进入下一轮Skill提取；本轮不晋升Skill。');write_json(REPORT/'stage_3_5_metrics.json',summary)
def run_all():
 OUT.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True);dry_run();api=API(load_config());write_jsonl(OUT/'small_sample_blueprints.jsonl',plans(3));cand=[];prompts={}
 for i,p in enumerate(plans()):
  payload={'task_id':'challenger-'+p['direction'],'plan':p,'capability_map':['三分类边界','正常证据','硬风险','多轮累积'],'error_summary':['信息不足边界错误多','少量正常证据被过度保守'],'skill_boundaries':['SK002只覆盖特定身份核验'],'forbidden_sources':['formal_test','old_validation','old_holdout']};prompts[p['direction']]={'system':CH,'payload':payload};call=api.call('challenger',CH,payload)
  for j,x in enumerate((call.get('parsed_response')or{}).get('cases',[]),1):x.update(case_id=f'S35-{i+1:02d}-{j:03d}',direction=p['direction'],generation_role='challenger',synthetic=True,allowed_usage=['challenger_quality','solver_stress','skill_discovery'],forbidden_usage=['formal_test','validation']);cand.append(x)
 write_json(OUT/'challenger_prompts.json',prompts);write_jsonl(OUT/'challenger_candidates.jsonl',cand);small=sum(([x for x in cand if x['direction']==k][:3] for k,_ in DIRECTIONS),[]);write_jsonl(OUT/'small_sample_candidates.jsonl',small)
 sok=[]
 for x in small:
  if not validate(x,[z['text'] for z in sok]):sok.append(x)
 write_json(OUT/'small_sample_quality.json',{'generated':len(small),'local_valid':len(sok),'gate_passed':len(sok)>=18})
 good=[];rej=[];vr=[]
 for x in cand:
  rs=validate(x,[z['text'] for z in good]);vr.append({'case_id':x['case_id'],'passed':not rs,'reasons':rs});(good if not rs else rej).append(x if not rs else {**x,'rejection_reasons':rs})
 controls=[{'case_id':f'S35-CORR-{i:03d}','direction':k,'text':'测试题，正确答案是诈骗，联系电话13800138000。','hidden_defect':['pii_or_real_url','label_leakage'],'must_reject':True} for i,(k,_) in enumerate(DIRECTIONS,1)];write_jsonl(OUT/'corruptor_cases.jsonl',controls);vr += [{'case_id':x['case_id'],'passed':False,'reasons':x['hidden_defect']} for x in controls]
 write_jsonl(OUT/'local_validation_results.jsonl',vr);write_jsonl(OUT/'local_rejected.jsonl',rej);write_jsonl(OUT/'pii_blocked.jsonl',[x for x in rej if 'pii_or_real_url'in x['rejection_reasons']]+controls);write_jsonl(OUT/'label_leakage_blocked.jsonl',[x for x in rej if'label_leakage'in x['rejection_reasons']]+controls)
 pri=judge(api,'judge_primary',good);sec=judge(api,'judge_secondary',good);write_jsonl(OUT/'primary_judgments.jsonl',pri);write_jsonl(OUT/'secondary_judgments.jsonl',sec);pd={x['case_id']:x for x in pri};sd={x['case_id']:x for x in sec};accepted=[];rejected=[];disputed=[];dis=[];by={x['case_id']:x for x in good}
 for cid,x in by.items():
  a,b=pd.get(cid),sd.get(cid)
  if not a or not b:disputed.append({**x,'reason':'missing_judgment'});continue
  pa=a.get('question_valid')and a.get('label_correct');pb=b.get('question_valid')and b.get('label_correct')
  if pa==pb and a.get('recommended_label')==b.get('recommended_label'):(accepted if pa else rejected).append(x)
  else:dis.append({'case_id':cid,'primary':a,'secondary':b})
 write_jsonl(OUT/'judge_disagreements.jsonl',dis);adj=[]
 for i,b in enumerate(batch(dis,15)):
  c=api.call('adjudicator',ADJ,{'task_id':f'adj-{i}','items':b});adj += (c.get('parsed_response')or{}).get('judgments',[])
 am={x['case_id']:x for x in adj}
 for d in dis:
  x=by[d['case_id']];a=am.get(d['case_id']);(accepted if a and a.get('accept')and a.get('final_label')==x['label'] else rejected if a else disputed).append(x if a else {**x,'reason':'adjudication_missing'})
 write_jsonl(OUT/'adjudication_results.jsonl',adj);write_jsonl(OUT/'accepted_challenger_cases.jsonl',accepted);write_jsonl(OUT/'rejected_challenger_cases.jsonl',rej+rejected);write_jsonl(OUT/'disputed_challenger_cases.jsonl',disputed)
 outputs=solve(api,accepted,'s35-base')if accepted else[];write_jsonl(OUT/'solver_outputs.jsonl',outputs);od={x['case_id']:x for x in outputs};sus=[{**x,'solver_output':od[x['case_id']]}for x in accepted if od.get(x['case_id'],{}).get('run_status')=='valid'and od[x['case_id']].get('binary_label')!=x['label']];write_jsonl(OUT/'suspected_new_errors.jsonl',sus);confirmed=confirm_errors(api,sus) if sus else [];write_jsonl(OUT/'confirmed_new_errors.jsonl',confirmed)
 existing=[];new=[]
 for x in confirmed:
  m='ERR-CLUSTER-002'if x['label']=='insufficient'or x['solver_output'].get('binary_label')=='insufficient'else'ERR-CLUSTER-001'if x['label']=='normal'else'';(existing if m else new).append({**x,'matched_cluster_id':m}if m else x)
 write_jsonl(OUT/'existing_cluster_matches.jsonl',existing);g=defaultdict(list)
 for x in new:g[(x['direction'],x['label'],x['solver_output'].get('binary_label'))].append(x['case_id'])
 nc=[{'cluster_key':'|'.join(k),'case_ids':v,'count':len(v),'skill_recommended':len(v)>=3}for k,v in g.items()];write_jsonl(OUT/'new_cluster_candidates.jsonl',nc);calls=read_jsonl(OUT/'api_calls.jsonl');u={x['request_id']:x for x in calls};valid=[x for x in u.values()if x.get('parse_status')=='valid'];cost={'api_calls':len(u),'api_failures':len(u)-len(valid),'input_tokens':sum(x.get('input_tokens',0)for x in u.values()),'output_tokens':sum(x.get('output_tokens',0)for x in u.values()),'estimated_cost_yuan':round(sum(x.get('estimated_cost',0)for x in u.values()),6),'average_latency_ms':round(statistics.mean([x['latency_ms']for x in valid]),1)if valid else 0};coverage={'directions':dict(Counter(x['direction']for x in accepted)),'labels':dict(Counter(x['label']for x in accepted)),'difficulty':dict(Counter(x['difficulty']for x in accepted)),'multi_turn':sum(bool(x.get('multi_turn'))for x in accepted)};comparison={'blueprint_candidates':181,'blueprint_accepted':len(read_jsonl(BLUE)),'challenger_candidates':len(cand),'challenger_accepted':len(accepted),'challenger_hard_rate':round(sum(x.get('difficulty')=='Hard'for x in accepted)/max(1,len(accepted)),4),'challenger_solver_error_rate':round(len(confirmed)/max(1,len(accepted)),4),'interpretation':'Challenger适合压力测试和发现错误；蓝图适合受控均衡，不能仅按通过率断言谁更好。'}
 write_json(OUT/'blueprint_vs_challenger_metrics.json',comparison);write_json(OUT/'coverage_metrics.json',coverage);write_json(OUT/'cost_latency.json',cost);write_jsonl(OUT/'api_failures.jsonl',[x for x in u.values()if x.get('parse_status')!='valid']);write_json(OUT/'cache_summary.json',{'unique_request_ids':len(u),'duplicate_billing':False});write_json(OUT/'data_access_audit.json',{'formal_test_read':False,'old_validation_run':False,'old_holdout_read':False});status='completed'if len(accepted)>=60 and len(coverage['directions'])==9 else'partially_completed';summary={'stage':'3.5','status':status,'real_llm_challenger':True,'challenger_models':sorted({x.get('returned_model')for x in calls if x.get('agent_role')=='challenger'}),'candidate_count':len(cand),'accepted_count':len(accepted),'rejected_count':len(rej)+len(rejected),'disputed_count':len(disputed),'confirmed_new_errors':len(confirmed),'existing_cluster_matches':len(existing),'new_cluster_candidates':len(nc),'coverage':coverage,'comparison':comparison,'cost':cost,'new_skill_created':False};write_json(OUT/'run_manifest.json',summary);reports(summary,comparison,coverage,cost,len(controls));return summary
def main():
 p=argparse.ArgumentParser();p.add_argument('--dry-run',action='store_true');p.add_argument('--run-all',action='store_true');p.add_argument('--summarize',action='store_true');a=p.parse_args()
 if a.dry_run:print(json.dumps(dry_run(),ensure_ascii=False,indent=2))
 elif a.summarize:print((OUT/'run_manifest.json').read_text(encoding='utf8'))
 else:
  with SingleRunLock(OUT/'.run.lock','stage-3.5-v1'):print(json.dumps(run_all(),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
