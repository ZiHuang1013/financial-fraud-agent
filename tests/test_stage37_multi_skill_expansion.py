import json
from src.self_play import stage37
def test_scope(): assert len(stage37.GAPS)<=2
def test_metrics():
 cases=[{'case_id':'a','label':'fraud','difficulty':'Hard','multi_turn':True},{'case_id':'b','label':'normal','difficulty':'Easy','multi_turn':False}];base={'a':{'run_status':'valid','binary_label':'normal'},'b':{'run_status':'valid','binary_label':'normal'}};skill={'a':{'run_status':'valid','binary_label':'fraud'},'b':{'run_status':'valid','binary_label':'fraud'}};got=stage37.metrics(cases,{'base':base,'skill':skill})['skill'];assert (got['improved'],got['regressed'])==(1,1)
def test_business(tmp_path,monkeypatch):
 monkeypatch.setattr(stage37,'BIZ',tmp_path);assert len(stage37.business())==16;policy=json.loads((tmp_path/'constrained_intervention_policy.json').read_text());assert 'LLM-only account freeze' in policy['prohibited']
