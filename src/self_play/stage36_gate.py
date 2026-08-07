from __future__ import annotations
import hashlib,json
from pathlib import Path
from .config import ROOT
from .storage import read_jsonl
REVIEW=ROOT/'data/review/stage_3_5_1';CONSENSUS=ROOT/'data/review/stage_3_6_1'
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def preflight()->dict:
 human_manifest_path=REVIEW/'frozen_manifest.json';human_status_path=REVIEW/'human_review_status.json';human_cases_path=REVIEW/'human_confirmed_errors.jsonl'
 hm=json.loads(human_manifest_path.read_text(encoding='utf-8'))if human_manifest_path.exists()else{};hs=json.loads(human_status_path.read_text(encoding='utf-8'))if human_status_path.exists()else{};human_cases=read_jsonl(human_cases_path)if human_cases_path.exists()else[];human_errors=[]
 if hm.get('status')!='frozen':human_errors.append('human_review_not_frozen')
 if hs.get('reviewer_a_completed')!=12:human_errors.append('reviewer_a_incomplete')
 if hs.get('reviewer_b_completed')!=12:human_errors.append('reviewer_b_incomplete')
 if hs.get('unresolved_disputes'):human_errors.append('unresolved_human_disputes')
 if not human_cases:human_errors.append('no_human_confirmed_errors')
 if hm.get('status')=='frozen' and hm.get('file_sha256',{}).get('human_confirmed_errors.jsonl')!=sha(human_cases_path):human_errors.append('confirmed_hash_mismatch')
 cm_path=CONSENSUS/'frozen_manifest.json';cc_path=CONSENSUS/'frozen_skill_discovery_errors.jsonl';rm_path=CONSENSUS/'run_manifest.json';cm=json.loads(cm_path.read_text(encoding='utf-8'))if cm_path.exists()else{};rm=json.loads(rm_path.read_text(encoding='utf-8'))if rm_path.exists()else{};cc=read_jsonl(cc_path)if cc_path.exists()else[];consensus_errors=[]
 if cm.get('status')!='five_model_consensus_frozen':consensus_errors.append('five_model_consensus_not_frozen')
 if cm.get('review_basis')!='five_distinct_llm_majority_vote':consensus_errors.append('invalid_consensus_review_basis')
 if not cm.get('five_distinct_models')or len(set(cm.get('returned_models',[])))!=5:consensus_errors.append('five_distinct_models_required')
 if rm.get('review_basis')!='five_model_consensus':consensus_errors.append('run_manifest_basis_mismatch')
 if not cc:consensus_errors.append('no_high_confidence_consensus_errors')
 expected=cm.get('file_sha256',{}).get('frozen_skill_discovery_errors.jsonl')
 if not expected or not cc_path.exists()or expected!=sha(cc_path):consensus_errors.append('consensus_hash_mismatch')
 human_ready=not human_errors;consensus_ready=not consensus_errors;ready=human_ready or consensus_ready;basis='human_review'if human_ready else'five_model_consensus'if consensus_ready else'none'
 return {'gate_passed':ready,'status':'ready'if ready else'blocked_by_review','review_basis':basis,'human_review_frozen':human_ready,'five_model_consensus_frozen':consensus_ready,'human_errors':human_errors,'consensus_errors':consensus_errors,'human_confirmed_error_count':len(human_cases),'consensus_error_count':len(cc),'reviewer_a_completed':hs.get('reviewer_a_completed',0),'reviewer_b_completed':hs.get('reviewer_b_completed',0),'external_api_calls_allowed':ready,'input_hashes':{p.name:sha(p)for p in(human_manifest_path,human_status_path,human_cases_path,cm_path,cc_path,rm_path)if p.exists()},'formal_test_read':False,'old_validation_run':False,'old_holdout_read':False}
def require_ready()->dict:
 result=preflight()
 if not result['gate_passed']:raise RuntimeError('stage36_gate_blocked:'+'|'.join(result['human_errors']+result['consensus_errors']))
 return result
