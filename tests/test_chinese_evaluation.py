import json
import tempfile
import unittest
from pathlib import Path
from src.evaluation.dataset_adapter import adapt_case, load_cases
from src.evaluation.experiment_runner import rule_record, sample_smoke
from src.evaluation.label_mapping import RISK_MAP, TYPE_MAP, normalize_type
from src.evaluation.metrics import compute_metrics, percentile, safe_div
from src.evaluation.paired_analysis import compare


class ChineseEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_cases(["data/splits/dev.jsonl", "data/splits/validation.jsonl"])

    def test_adapter_required_fields(self):
        required={"case_id","source_id","source_group_id","split","text","conversation","expected_label","expected_risk_level","expected_fraud_type","risk_stage","probe_type","difficulty","construction_type","multi_actor","human_review_status"}
        self.assertFalse(required-set(self.rows[0]))

    def test_risk_and_type_mapping(self):
        self.assertEqual(RISK_MAP["high"],"高风险"); self.assertEqual(TYPE_MAP["ai_impersonation"],"AI冒充诈骗")

    def test_insufficient_is_preserved(self):
        row=next(x for x in self.rows if x["expected_label"]=="insufficient"); self.assertEqual(row["expected_label"],"insufficient")

    def test_conversation_roles_preserved(self):
        row=next(x for x in self.rows if x["conversation"]); self.assertIn("引流账号：",row["text"]); self.assertIn("用户：",row["text"])

    def test_rule_schema(self):
        out=rule_record(self.rows[0]); self.assertIn(out["predicted_label"],{"fraud","normal","insufficient"}); self.assertEqual(out["skills_loaded"],[])

    def test_binary_metrics(self):
        base={"expected_risk_level":"高风险","risk_level":"高风险","expected_fraud_type":"冒充客服诈骗","predicted_fraud_type":"冒充客服诈骗","probe_type":"hard","api_error":"","parse_error":"","usage":{},"latency_seconds":1,"estimated_cost_yuan":0,"follow_up_questions":[],"manual_review":False}
        rows=[{**base,"expected_label":"fraud","predicted_label":"fraud"},{**base,"expected_label":"normal","predicted_label":"fraud","expected_risk_level":"低风险"}]
        m=compute_metrics(rows); self.assertEqual(m["binary"]["precision"],.5); self.assertEqual(m["binary"]["recall"],1); self.assertAlmostEqual(m["binary"]["f1"],2/3); self.assertEqual(m["binary"]["false_positive_rate"],1)

    def test_zero_denominator(self): self.assertIsNone(safe_div(1,0))
    def test_p95(self): self.assertAlmostEqual(percentile([1,2,3,4,5],.95),4.8)

    def test_smoke_is_deterministic_and_no_test(self):
        a=sample_smoke(self.rows,40); b=sample_smoke(self.rows,40); self.assertEqual([x["case_id"] for x in a],[x["case_id"] for x in b]); self.assertNotIn("test",{x["split"] for x in a})

    def test_pair_requires_same_ids(self):
        with self.assertRaises(ValueError): compare([{"case_id":"A"}],[{"case_id":"B"}])

    def test_prompt_does_not_contain_test_text(self):
        corpus=Path("prompts/experiments/chinese_baseline_system_v1.txt").read_text(encoding="utf-8")+Path("prompts/experiments/chinese_sk002_system_v1.txt").read_text(encoding="utf-8")
        tests=load_cases(["data/splits/test.jsonl"]); self.assertFalse([x["case_id"] for x in tests if x["text"] in corpus])

    def test_skill_prompt_contains_only_sk002(self):
        text=Path("prompts/experiments/chinese_sk002_system_v1.txt").read_text(encoding="utf-8"); self.assertIn("SK002",text); self.assertNotIn("SK001",text); self.assertNotIn("SK003",text)


if __name__ == "__main__": unittest.main()
