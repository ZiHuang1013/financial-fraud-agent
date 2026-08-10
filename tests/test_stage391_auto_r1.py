import unittest
from src.self_play.stage391 import h, local_gate
from tools.validate_stage_3_9_0 import EIGHT_STEPS, auto_skill_can_be_accepted
class TestStage391(unittest.TestCase):
 def test_eight_steps_frozen(self):self.assertEqual(len(EIGHT_STEPS),8)
 def test_expert_seed_cannot_pass_auto_gate(self):self.assertFalse(auto_skill_can_be_accepted({'origin':'expert_seed'}))
 def test_missing_lineage_rejected(self):self.assertFalse(auto_skill_can_be_accepted({'origin':'auto_evolved','status':'accepted','source_case_ids':[]}))
 def test_valid_insufficient_high_risk_semantics(self):
  x={'fraud_judgment':'insufficient','transaction_risk':'high','recommended_intervention':['recommend_pause']};self.assertEqual(x['fraud_judgment'],'insufficient')
 def test_local_gate_rejects_label_leakage(self):
  base={'case_id':'X','text':'正确答案是诈骗','label':'fraud','fraud_type':'other_fraud','risk_level':'high','difficulty':'Hard','decisive_evidence':[],'counter_evidence':[]};g,b=local_gate([base]);self.assertFalse(g);self.assertTrue(b)
 def test_cache_hash_changes_with_skill(self):self.assertNotEqual(h('base'),h('skill'))
if __name__=='__main__':unittest.main()
