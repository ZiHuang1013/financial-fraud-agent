import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from src.self_play.config import ROOT
from src.self_play.schemas import contains_pii, validate_skill, validate_solver
from src.self_play.stage32 import V2API, blueprints, dry_run, load_config, prompt
from src.self_play.stage32_gates import cluster_eligible, confirmed_failure, validation_gate


class Stage32Tests(unittest.TestCase):
    def test_blueprints_are_40_and_balanced(self):
        rows = blueprints()
        self.assertEqual(40, len(rows))
        self.assertEqual(40, len({x["task_id"] for x in rows}))
        self.assertEqual({"fraud", "normal", "insufficient"}, {x["target_label"] for x in rows})
        self.assertEqual(6, len({x["target_weakness"] for x in rows}))

    def test_no_test_or_validation_payload_in_challenger_prompt(self):
        text = prompt("challenger")
        self.assertNotIn("validation_pool", text)
        self.assertNotIn("test.jsonl", text)

    def test_solver_prompt_hides_design_and_label(self):
        text = prompt("solver_base")
        self.assertNotIn("hidden_design", text)
        self.assertNotIn("target_label", text)

    def test_secondary_prompt_does_not_expose_primary_answer(self):
        text = prompt("judge_secondary")
        self.assertIn("看不到Primary Judge结论", text)
        self.assertNotIn("primary_judgment", text)

    def test_privacy_filter(self):
        self.assertTrue(contains_pii("联系13800138000"))

    def test_dry_run_is_under_budget_and_no_api(self):
        plan = dry_run()
        self.assertEqual("dry_run_no_api", plan["mode"])
        self.assertLess(plan["estimated_cost_yuan_upper_bound"], 5)
        self.assertFalse(plan["validation_accessed"])

    def test_request_id_stable_and_prompt_sensitive(self):
        api = V2API(load_config())
        payload = {"task_id": "T", "case_text": "文本"}
        a = api.request_id("solver", "A", payload)
        self.assertEqual(a, api.request_id("solver", "A", payload))
        self.assertNotEqual(a, api.request_id("solver", "B", payload))

    def test_solver_evidence_and_enum(self):
        row = {"task_id":"T","binary_label":"normal","fraud_type":"normal","risk_level":"low",
               "confidence":.9,"evidence_spans":["官方"],"reason":"","follow_up_questions":[],
               "recommended_action":[],"skills_loaded":[],"manual_review":False}
        self.assertEqual([], validate_solver(row, "官方流程", []))
        row["fraud_type"] = "CEO_fraud"
        self.assertIn("bad_type", validate_solver(row, "官方流程", []))

    def test_skill_dedup_is_required_by_loaded_list(self):
        row = {"task_id":"T","binary_label":"normal","fraud_type":"normal","risk_level":"low",
               "confidence":.9,"evidence_spans":[],"reason":"","follow_up_questions":[],
               "recommended_action":[],"skills_loaded":["SK002"],"manual_review":False}
        self.assertEqual([], validate_solver(row, "文本", ["SK002"]))
        row["skills_loaded"] = ["SK002", "SK002"]
        self.assertIn("skills_loaded_mismatch", validate_solver(row, "文本", ["SK002"]))

    def test_confirmed_failure_requires_two_judges(self):
        p = {"question_valid":True,"solver_correct":False,"error_type":"false_positive",
             "candidate_skill_needed":True}
        s = dict(p)
        solver = {"run_status":"valid"}
        self.assertTrue(confirmed_failure(p, s, solver))
        self.assertFalse(confirmed_failure(p, None, solver))
        self.assertFalse(confirmed_failure(p, s, solver, "corruptor"))
        self.assertFalse(confirmed_failure(p, dict(s, error_type="false_negative"), solver))

    def test_engineering_error_not_confirmed(self):
        j = {"question_valid":True,"solver_correct":False,"error_type":"false_positive",
             "candidate_skill_needed":True}
        self.assertFalse(confirmed_failure(j, j, {"run_status":"api_error"}))
        self.assertFalse(confirmed_failure(j, j, {"run_status":"parse_error"}))

    def test_cluster_needs_two_independent_scenarios(self):
        self.assertFalse(cluster_eligible(["A"], ["S1"]))
        self.assertFalse(cluster_eligible(["A","B"], ["S1","S1"]))
        self.assertTrue(cluster_eligible(["A","B"], ["S1","S2"]))

    def test_validation_requires_frozen_candidate_and_single_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frozen, access = root/"frozen.json", root/"access.json"
            decisions = [{"development_gate_passed":True}]
            self.assertEqual("candidate_not_frozen", validation_gate(decisions, frozen, access)[1])
            frozen.write_text("{}", encoding="utf-8")
            self.assertTrue(validation_gate(decisions, frozen, access)[0])
            access.write_text('{"validation_accessed":true}', encoding="utf-8")
            self.assertEqual("validation_already_accessed", validation_gate(decisions, frozen, access)[1])

    def test_failed_development_gate_blocks_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            frozen = Path(directory)/"frozen.json"
            frozen.write_text("{}", encoding="utf-8")
            self.assertEqual("no_candidate_passed_development_gate",
                             validation_gate([{"development_gate_passed":False}], frozen,
                                             Path(directory)/"access.json")[1])

    def test_candidate_schema_cannot_accept_or_overwrite_sk002(self):
        base = {"skill_id":"CAND-SK-001","version":"0.1.0","name":"x","status":"candidate",
                "evidence_level":"multi_case","purpose":"","applicable_when":[],"not_applicable_when":[],
                "positive_signals":[],"counter_signals":[],"decision_guidance":[],
                "insufficient_information_guidance":[],"conflict_resolution":[],"output_constraints":[],
                "source_failures":[],"source_task_ids":["A","B"],"known_risks":[],
                "validation_requirements":[],"created_by":{}}
        self.assertEqual([], validate_skill(base))
        self.assertIn("reserved_skill_id", validate_skill(dict(base, skill_id="SK002")))
        self.assertIn("not_candidate", validate_skill(dict(base, status="accepted")))

    def test_source_and_sk002_hashes_are_stable_contracts(self):
        files = [ROOT/"data/reviews/five_model_pilot/silver_final_174.jsonl",
                 ROOT/"data/skills/SK002_v1.json", ROOT/"data/skills/SK002_v2.json"]
        hashes = [hashlib.sha256(x.read_bytes()).hexdigest() for x in files]
        self.assertEqual(3, len(set(hashes)))

    def test_config_has_separate_judges(self):
        models = load_config()["models"]
        self.assertIn("judge_primary", models)
        self.assertIn("judge_secondary", models)

    def test_all_structures_are_json_serializable(self):
        json.dumps(blueprints(), ensure_ascii=False)
        json.dumps(dry_run(), ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()

