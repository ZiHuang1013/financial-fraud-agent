import json
from src.self_play.stage362 import OUT,compact_skill
def test_compact_skill_is_candidate_and_has_no_case_memory():
 s=compact_skill();assert s['version']=='0.3.0' and s['status']=='candidate' and 'case_id' not in json.dumps(s)
def test_revision_set_is_frozen_and_bounded():
 m=json.loads((OUT/'revision_manifest.json').read_text(encoding='utf8'));assert m['status']=='frozen' and 20<=m['count']<=30 and m['groups']['source_error']==6 and m['groups']['v02_regression']==2
def test_data_isolation_and_same_cases():
 a=json.loads((OUT/'data_access_audit.json').read_text(encoding='utf8'));assert not a['formal_test_read'] and not a['old_validation_run'] and not a['holdout_read']
 ids=[]
 for n in ('base','old_007','compact_007'):ids.append({json.loads(x)['case_id'] for x in (OUT/(n+'_outputs.jsonl')).read_text(encoding='utf8').splitlines() if x})
 assert ids[0]==ids[1]==ids[2]
def test_decision_never_accepts_skill():
 d=json.loads((OUT/'decision.json').read_text(encoding='utf8'));assert not d['accepted'] and d['status'] in {'development_passed','development_usable','keep_observation'}
