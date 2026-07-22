import json
import unittest
from pathlib import Path

from src.data_review.compare_reviews import compare, kappa
from src.data_review.schemas import validate_review
from src.data_review.select_subset import read_jsonl, select


class AIDualReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path("data/reviews/ai_dual_review")
        cls.cases = read_jsonl(root / "review_subset.jsonl")
        cls.a = read_jsonl(root / "reviewer_a_reviews.jsonl")
        cls.b = read_jsonl(root / "reviewer_b_reviews.jsonl")

    def test_selection_never_contains_test(self):
        self.assertNotIn("test", {x["split"] for x in self.cases})
        self.assertEqual(len(self.cases), 174)

    def test_selection_is_deterministic(self):
        self.assertEqual([x["case_id"] for x in select()], [x["case_id"] for x in self.cases])

    def test_reviewers_cover_same_unique_cases(self):
        expected = {x["case_id"] for x in self.cases}
        self.assertEqual({x["case_id"] for x in self.a}, expected)
        self.assertEqual({x["case_id"] for x in self.b}, expected)
        self.assertEqual(len(self.a), len(expected)); self.assertEqual(len(self.b), len(expected))

    def test_all_reviews_validate(self):
        self.assertFalse([(x["case_id"], validate_review(x, "A")) for x in self.a if validate_review(x, "A")])
        self.assertFalse([(x["case_id"], validate_review(x, "B")) for x in self.b if validate_review(x, "B")])

    def test_distinct_models_and_roles(self):
        self.assertEqual({x["model"] for x in self.a}, {"gpt-5.4-mini"})
        self.assertEqual({x["model"] for x in self.b}, {"gpt-4.1-mini"})
        self.assertFalse(any(x["reviewer_id"] == "AI_REVIEWER_B" for x in self.a))
        self.assertFalse(any(x["reviewer_id"] == "AI_REVIEWER_A" for x in self.b))

    def test_b_prompt_does_not_contain_a_conclusions(self):
        prompt = Path("prompts/review/reviewer_b_system.txt").read_text(encoding="utf-8")
        self.assertNotIn("reviewer_a_reviews.jsonl", prompt)
        self.assertNotIn("AI_REVIEWER_A的结论", prompt)

    def test_original_fields_are_unchanged_in_reviews(self):
        source = {x["case_id"]: x for x in self.cases}
        for rows in (self.a, self.b):
            for x in rows:
                case = source[x["case_id"]]
                self.assertEqual(x["original_label"], case["binary_label"])
                self.assertEqual(x["original_fraud_type"], case["fraud_type"])
                self.assertEqual(x["original_risk_level"], case["risk_level"])

    def test_disputes_go_to_human_queue(self):
        results = compare(self.a, self.b, self.cases)
        queue = read_jsonl("data/reviews/ai_dual_review/human_review_queue.jsonl")
        self.assertEqual({x["case_id"] for x in queue}, {x["case_id"] for x in results if x["agreement_status"] != "agreed_accept"})
        self.assertTrue(all(x["final_action"] == "needs_human_review" for x in results if x["agreement_status"] != "agreed_accept"))

    def test_kappa(self):
        self.assertEqual(kappa(["a", "b"], ["a", "b"]), 1.0)

    def test_no_false_human_claim(self):
        corpus = json.dumps(self.a + self.b, ensure_ascii=False).lower()
        self.assertNotIn("human_reviewed", corpus)


if __name__ == "__main__": unittest.main()
