import unittest

from src.detector import FraudDetector


class FraudDetectorTests(unittest.TestCase):
    def setUp(self):
        self.detector = FraudDetector()

    def test_high_risk_investment(self):
        result = self.detector.analyze("内部消息，稳赚不赔，要求立刻转账且不要告诉家人", 10000)
        self.assertEqual(result.risk_level, "高风险")
        self.assertEqual(result.fraud_type, "虚假投资诈骗")

    def test_normal_transfer_is_not_high_risk(self):
        result = self.detector.analyze("给同学转聚餐费用，已经当面确认", 80)
        self.assertEqual(result.risk_level, "低风险")

    def test_output_is_serializable(self):
        result = self.detector.analyze("客服退款要求屏幕共享", 3000)
        self.assertIsInstance(result.to_dict(), dict)
        self.assertIn("intervention", result.to_dict())


if __name__ == "__main__":
    unittest.main()

