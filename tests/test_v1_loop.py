import unittest
from src.evolution.v1_loop import RunRecord, classify_failures, estimate_cost, metrics, propose_skills

def record(case_id, expected, predicted, expected_type="正常交易", predicted_type="正常交易"):
    return RunRecord(case_id, 1, expected, expected_type, predicted, predicted_type, 10,
        "test", "deepseek-v3.2", {"prompt_tokens":1000,"completion_tokens":500,"total_tokens":1500},
        0.1, 0.0021, [], "", expected == predicted, expected_type == predicted_type)

class V1LoopTests(unittest.TestCase):
    def test_cost(self):
        self.assertAlmostEqual(estimate_cost("deepseek-v3.2", {"prompt_tokens":1000,"completion_tokens":500}), 0.0021)

    def test_binary_metrics(self):
        rows = [record("F1","高风险","高风险","冒充客服诈骗","冒充客服诈骗"),
                record("N1","低风险","中风险")]
        result = metrics(rows)
        self.assertEqual(result["tp"], 1); self.assertEqual(result["fp"], 1)

    def test_failure_produces_skill(self):
        cases = [{"id":"F1","label":"高风险","type":"冒充客服诈骗","tags":[],"text":"退款共享屏幕"}]
        failures = classify_failures(cases, [record("F1","高风险","低风险","冒充客服诈骗","未发现明确诈骗类型")])
        self.assertEqual(failures[0]["failure_type"], "漏报")
        self.assertEqual(propose_skills(failures)[0]["status"], "candidate")

if __name__ == "__main__": unittest.main()
