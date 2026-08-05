from src.self_play.stage344 import dry_run, fallback_skills, select_dev

def test_skill_provenance_and_boundaries():
 for s in fallback_skills():
  assert s['status']=='candidate' and s['source_cluster_ids'] and len(s['source_case_ids'])>=3
  assert s['applicable_when'] and s['not_applicable_when']
  assert s['normal_case_protection'] and s['fraud_recall_protection'] and s['insufficient_information_guidance']
  assert 'S342-' not in str(s['decision_steps'])

def test_development_set_balanced_and_not_holdout():
 rows=select_dev(); assert len(rows)==48
 assert {x:sum(r['label']==x for r in rows) for x in ('fraud','normal','insufficient')}=={'fraud':15,'normal':15,'insufficient':18}

def test_budget(): assert dry_run()['estimated_cost_upper_yuan']<=6
