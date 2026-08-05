from src.self_play.stage35 import DIRECTIONS,plans,validate

def good():
 return {'case_id':'X','direction':'boundary','text':'对方说稍后补充付款主体，目前没有账户信息。','label':'insufficient','fraud_type':'insufficient','risk_level':'medium','difficulty':'Hard','multi_turn':False,'decisive_evidence':['没有账户信息'],'counter_evidence':[]}

def test_nine_directions_and_no_sealed_source():
 assert len(DIRECTIONS)==9 and len(plans())==9
 assert all('formal_test' not in str(x) for x in plans())

def test_validator_blocks_pii_leak_and_duplicate():
 x=good();x['text']='正确答案是诈骗，电话13800138000';x['decisive_evidence']=[]
 r=validate(x,[]);assert 'pii_or_real_url'in r and'label_leakage'in r
 y=good();assert 'exact_duplicate'in validate(y,[y['text']])

def test_evidence_must_be_grounded():
 x=good();x['decisive_evidence']=['不存在的原文'];assert'ungrounded_evidence'in validate(x,[])
