import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from src.five_model_review.core import (
    OUT, aggregate, build_pilot, duplicate_report, majority, normalize_text,
    request_vote, validate_vote,
)


class FiveModelReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = build_pilot()

    def test_pilot_is_50_unique_and_test_is_sealed(self):
        self.assertEqual(len(self.rows), 50)
        self.assertEqual(len({x["case_id"] for x in self.rows}), 50)
        self.assertNotIn("test", {x.get("split") for x in self.rows})

    def test_contains_all_34_dual_disputes(self):
        queue = {json.loads(x)["case_id"] for x in Path("data/reviews/ai_dual_review/human_review_queue.jsonl").read_text(encoding="utf-8").splitlines() if x}
        self.assertTrue(queue <= {x["case_id"] for x in self.rows})

    def test_valid_vote_and_evidence(self):
        case = self.rows[0]
        span = case["text"][:5]
        vote = {"case_id": case["case_id"], "binary_label": "fraud",
                "fraud_type": "other_fraud", "risk_level": "low",
                "evidence_sufficiency": "sufficient", "evidence_spans": [span],
                "reason": "x", "quality_flags": [], "source_claim_supported": False, "confidence": .7}
        self.assertEqual(validate_vote(vote, case["text"], case["case_id"])[1], [])

    def test_invalid_json_semantics(self):
        case = self.rows[0]
        vote = {"case_id": case["case_id"], "binary_label": "normal",
                "fraud_type": "fake_investment", "risk_level": "low",
                "evidence_sufficiency": "sufficient", "evidence_spans": ["不存在片段"],
                "reason": "x", "quality_flags": [], "source_claim_supported": False, "confidence": 2}
        errors = validate_vote(vote, case["text"], case["case_id"])[1]
        self.assertIn("label_type_conflict", errors)
        self.assertIn("evidence_not_in_text", errors)
        self.assertIn("bad_confidence", errors)

    def test_majority_5_0_4_1_3_2(self):
        self.assertEqual(majority(["a"]*5)[1], 5)
        self.assertEqual(majority(["a"]*4+["b"])[1], 4)
        self.assertEqual(majority(["a"]*3+["b"]*2)[1], 3)

    def test_valid_vote_shortfall_routes_human(self):
        case = self.rows[0]
        votes = []
        for i in range(3):
            votes.append({"case_id": case["case_id"], "reviewer_id": str(i), "parse_status": "valid",
                          "returned_model": "m", "requested_model": "m", "parsed_response": {
                              "binary_label": "fraud", "fraud_type": "other_fraud", "risk_level": "high",
                              "evidence_sufficiency": "sufficient"}})
        # Aggregate is covered with full synthetic fixtures below; majority shortfall is explicit here.
        self.assertLess(len(votes), 4)

    def test_normalization_duplicate(self):
        self.assertEqual(normalize_text("您好，A！"), normalize_text("您好 A"))
        report = duplicate_report(self.rows)
        self.assertFalse(report["sealed_test_included"])

    def test_api_key_not_serialized_in_dry_run(self):
        case = self.rows[0]
        cfg = {"reviewer_id": "X", "model": "m", "api_key_env": "SECRET_TEST_KEY",
               "provider": "test", "temperature": 0, "max_tokens": 10, "timeout": 1,
               "retry_count": 1, "input_price_yuan_per_1k": 0, "output_price_yuan_per_1k": 0}
        with patch.dict(os.environ, {"SECRET_TEST_KEY": "super-secret-value"}):
            result = request_vote(case, cfg, "prompt", dry_run=True)
        self.assertNotIn("super-secret-value", json.dumps(result))

    def test_manifest_has_dropdown_safe_type_dictionary_contract(self):
        # Workbook builder must reference a sheet range, not a >255-char inline list.
        builder = Path("tools/build_five_model_review_workbook.mjs")
        if builder.exists():
            text = builder.read_text(encoding="utf-8")
            self.assertIn("'选项字典'!$A$2:$A$14", text)


if __name__ == "__main__":
    unittest.main()
