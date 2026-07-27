import hashlib
import json
import unittest
from pathlib import Path

from src.self_play.config import DATA_ROOT, ROOT, load_config
from src.self_play.data_freeze import freeze_data
from src.self_play.orchestrator import corruption_plans, dry_run_plan, task_specifications
from src.self_play.schemas import (
    contains_pii, validate_corruption, validate_judgment, validate_solver,
    validate_skill, validate_task,
)
from src.self_play.skill_extractor import eligible_failures
from src.self_play.storage import read_jsonl


class SelfPlayMVPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = ROOT / "data/reviews/five_model_pilot/silver_final_174.jsonl"
        cls.before = hashlib.sha256(cls.source.read_bytes()).hexdigest()
        cls.summary = freeze_data()

    @classmethod
    def tearDownClass(cls):
        assert cls.before == hashlib.sha256(cls.source.read_bytes()).hexdigest()

    def test_frozen_source_unchanged(self):
        self.assertEqual(self.before, self.summary["source_sha256"])

    def test_split_ids_do_not_overlap(self):
        dev = {x["case_id"] for x in read_jsonl(DATA_ROOT / "manifests/development_pool.jsonl")}
        val = {x["case_id"] for x in read_jsonl(DATA_ROOT / "manifests/validation_pool.jsonl")}
        manifest = json.loads((DATA_ROOT / "manifests/frozen_test_manifest.json").read_text(encoding="utf-8"))
        test_hashes = set(manifest["case_id_hashes"])
        self.assertFalse(dev & val)
        self.assertFalse({hashlib.sha256(x.encode()).hexdigest() for x in dev} & test_hashes)
        self.assertFalse({hashlib.sha256(x.encode()).hexdigest() for x in val} & test_hashes)

    def test_frozen_test_manifest_has_no_text(self):
        raw = (DATA_ROOT / "manifests/frozen_test_manifest.json").read_text(encoding="utf-8")
        self.assertNotIn("case_text", raw)
        self.assertNotIn('"text"', raw)
        self.assertFalse(self.summary["sealed_test_text_copied"])

    def test_no_source_group_cross_split(self):
        self.assertFalse(self.summary["leakage_checks"]["source_group_cross_split"])

    def test_challenger_specs_are_ten_and_balanced(self):
        specs = task_specifications()
        self.assertEqual(10, len(specs))
        self.assertEqual(2, sum(x["target_label"] == "normal" for x in specs))
        self.assertEqual(2, sum(x["target_label"] == "insufficient" for x in specs))

    def test_task_validation_rejects_leak_pii_duplicate(self):
        base = {
            "task_id": "T", "generator_role": "challenger", "target_label": "fraud",
            "target_fraud_type": "fake_investment", "target_risk_level": "high",
            "difficulty": "hard", "probe_type": "hard", "case_text": "请转账",
            "hidden_design": {}, "quality_constraints": [],
            "construction_type": "synthetic_self_play", "privacy_status": "passed",
        }
        self.assertEqual([], validate_task(base))
        leaked = dict(base, case_text="这是诈骗，请转账")
        self.assertIn("label_leakage", validate_task(leaked))
        pii = dict(base, case_text="联系13800138000")
        self.assertIn("privacy_violation", validate_task(pii))
        self.assertIn("exact_duplicate", validate_task(base, {"请转账"}))

    def test_privacy_plan_never_sent_to_corruptor(self):
        plans = corruption_plans([{"task_id": str(i)} for i in range(10)])
        self.assertNotIn("privacy_violation", {x["corruption_type"] for x in plans})

    def test_corruption_schema_and_pii_filter(self):
        row = {
            "corruption_id": "C", "source_task_id": "T",
            "corruption_type": "label_text_conflict", "corrupted_case_text": "普通文本",
            "proposed_label": "normal", "hidden_defect": "标签矛盾",
            "should_be_rejected_by_judge": True,
            "construction_type": "synthetic_self_play_corrupted",
        }
        self.assertEqual([], validate_corruption(row))
        self.assertTrue(contains_pii("号码13800138000"))

    def test_solver_evidence_and_skill_dedup(self):
        row = {
            "task_id": "T", "binary_label": "fraud", "fraud_type": "fake_investment",
            "risk_level": "high", "confidence": .9, "evidence_spans": ["转账"],
            "reason": "", "follow_up_questions": [], "recommended_action": [],
            "skills_loaded": ["SK002"], "manual_review": False,
        }
        self.assertEqual([], validate_solver(row, "请立即转账", ["SK002"]))
        row["evidence_spans"] = ["不存在"]
        self.assertIn("fabricated_evidence", validate_solver(row, "请立即转账", ["SK002"]))

    def test_judge_invalid_or_engineering_error_cannot_trigger_skill(self):
        required = {
            "task_id": "T", "question_valid": False, "question_quality_score": 0,
            "solver_answer_valid": False, "solver_correct": False, "field_results": {},
            "error_type": "api_error", "error_reason": "", "skill_related": False,
            "candidate_skill_needed": True, "judge_confidence": 1,
            "recommended_route": "human_review",
        }
        errors = validate_judgment(required)
        self.assertIn("invalid_question_skill", errors)
        self.assertIn("engineering_error_skill", errors)
        self.assertEqual([], eligible_failures([required]))

    def test_only_confirmed_failure_is_eligible(self):
        row = {
            "task_id": "T", "question_valid": True, "solver_correct": False,
            "candidate_skill_needed": True, "error_type": "false_negative",
        }
        self.assertEqual([row], eligible_failures([row]))

    def test_candidate_never_accepted_or_overwrites_sk002(self):
        row = {
            "skill_id": "CAND-SK-001", "version": "0.1.0", "name": "边界判断",
            "status": "candidate", "evidence_level": "single_case", "purpose": "",
            "applicable_when": [], "not_applicable_when": [], "positive_signals": [],
            "counter_signals": [], "decision_guidance": [],
            "insufficient_information_guidance": [], "conflict_resolution": [],
            "output_constraints": [], "source_failures": ["F"], "source_task_ids": ["T"],
            "known_risks": [], "validation_requirements": [], "created_by": {},
        }
        self.assertEqual([], validate_skill(row))
        self.assertIn("reserved_skill_id", validate_skill(dict(row, skill_id="SK002")))
        self.assertIn("not_candidate", validate_skill(dict(row, status="accepted")))

    def test_dry_run_is_api_free_and_serializable(self):
        plan = dry_run_plan(load_config())
        self.assertEqual("dry_run_no_api", plan["mode"])
        self.assertEqual(16, plan["maximum_calls"])
        json.dumps(plan)

    def test_no_api_key_in_outputs(self):
        for path in (DATA_ROOT / "manifests").glob("*"):
            if path.is_file():
                self.assertNotIn("CHATANYWHERE_API_KEY=", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

