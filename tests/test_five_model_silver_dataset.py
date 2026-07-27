import unittest

from src.five_model_review.finalize_silver_dataset import (
    adjudicate_pilot_case,
    build_silver_dataset,
)


class FiveModelSilverDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.summary = build_silver_dataset()

    def test_all_174_cases_are_finalized(self):
        self.assertEqual(len(self.rows), 174)
        self.assertEqual(len({x["case_id"] for x in self.rows}), 174)
        self.assertEqual(self.summary["unresolved_cases"], 0)
        self.assertTrue(
            all(x["review_status"] == "model_consensus_silver_final" for x in self.rows)
        )

    def test_test_split_remains_sealed(self):
        self.assertFalse(self.summary["sealed_test_included"])
        self.assertFalse(any(x.get("split") == "test" for x in self.rows))

    def test_five_and_dual_model_sources_cover_all_cases(self):
        self.assertEqual(
            self.summary["label_sources"],
            {
                "five_model_plurality_silver": 50,
                "dual_model_agreement_silver": 124,
            },
        )

    def test_silver_provenance_is_explicit(self):
        self.assertEqual(self.summary["dataset_grade"], "model_consensus_silver")
        self.assertEqual(self.summary["human_gold_confirmed"], 0)
        self.assertTrue(
            all("original_labels_before_silver_adjudication" in x for x in self.rows)
        )

    def test_label_type_consistency(self):
        for row in self.rows:
            if row["binary_label"] in {"normal", "insufficient"}:
                self.assertEqual(row["fraud_type"], row["binary_label"])
            else:
                self.assertNotIn(row["fraud_type"], {"normal", "insufficient"})

    def test_three_way_plurality_tie_uses_original_label(self):
        case = {
            "case_id": "X", "binary_label": "fraud",
            "fraud_type": "other_fraud", "risk_level": "high",
        }
        parsed = [
            ("fraud", "other_fraud", "medium"),
            ("fraud", "other_fraud", "low"),
            ("normal", "normal", "medium"),
            ("normal", "normal", "low"),
            ("insufficient", "insufficient", "high"),
        ]
        votes = [
            {
                "parse_status": "valid",
                "parsed_response": {
                    "binary_label": label, "fraud_type": ftype, "risk_level": risk
                },
            }
            for label, ftype, risk in parsed
        ]
        result = adjudicate_pilot_case(case, votes)
        self.assertEqual(result["binary_label"], "fraud")
        self.assertEqual(result["risk_level"], "medium")
        self.assertEqual(result["decision_rules"]["binary_label"], "tie_original_label")
        self.assertEqual(result["decision_rules"]["risk_level"], "tie_choose_higher_risk")


if __name__ == "__main__":
    unittest.main()
