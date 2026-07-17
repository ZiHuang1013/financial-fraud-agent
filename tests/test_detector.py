import unittest
from src.detector import FraudDetector

class FraudDetectorTests(unittest.TestCase):
    def setUp(self): self.detector = FraudDetector()

    def test_high_risk_investment(self):
        result = self.detector.analyze("内部消息，稳赚，要求立刻转账且不要告诉家人", 10000)
        self.assertEqual(result.risk_level, "高风险")
        self.assertEqual(result.fraud_type, "虚假投资理财诈骗")

    def test_normal_transfer_is_low_risk(self):
        self.assertEqual(self.detector.analyze("给同学转聚餐费用，已当面确认", 80).risk_level, "低风险")

    def test_output_is_serializable(self):
        data = self.detector.analyze("客服退款要求屏幕共享", 3000).to_dict()
        self.assertIsInstance(data, dict); self.assertIn("intervention", data)

    def test_score_is_bounded(self):
        result = self.detector.analyze("退款 屏幕共享 立刻转账 验证码 陌生账户", 50000)
        self.assertLessEqual(result.risk_score, 100)

if __name__ == "__main__": unittest.main()
