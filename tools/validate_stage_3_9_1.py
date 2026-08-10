import json
from pathlib import Path
from tools.validate_stage_3_9_0 import EIGHT_STEPS
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/self_play/v9/stage_3_9_1'
def validate():
 e=[]
 required=['preflight/preflight_gate.json','challenger/generated_cases.jsonl','data_judging/accepted_cases.jsonl','error_judging/confirmed_failures.jsonl','clustering/failure_clusters.jsonl','skill_proposal/candidate_auto_skills.jsonl','skill_validation/accepted_auto_skills.jsonl','auto_r1/auto_r1_skill_snapshot.json','auto_r1/round_completion_manifest.json','run_manifest.json']
 for x in required:
  if not (OUT/x).exists():e.append('missing:'+x)
 if e:return e
 m=json.loads((OUT/'auto_r1/round_completion_manifest.json').read_text(encoding='utf8'));s=m.get('step_status',{})
 if not all(s.get(x)=='completed' for x in EIGHT_STEPS):e.append('incomplete_eight_step_loop')
 if m.get('input_solver')!='Base' or m.get('output_solver')!='Auto-R1':e.append('bad_transition')
 r=json.loads((OUT/'run_manifest.json').read_text(encoding='utf8'))
 if r.get('formal_test_read') or r.get('expert_seed_loaded') or r.get('historical_007_loaded'):e.append('isolation_violation')
 return e
if __name__=='__main__':
 e=validate();print(json.dumps({'stage':'3.9.1','status':'pass' if not e else'fail','errors':e},ensure_ascii=False,indent=2));raise SystemExit(bool(e))
