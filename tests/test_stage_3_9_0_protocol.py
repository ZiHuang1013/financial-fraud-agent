import json
import unittest

from tools.validate_stage_3_9_0 import (
    EIGHT_STEPS, ROOT, auto_skill_can_be_accepted, round_is_complete,
    validate_protocol,
)


class Stage390ProtocolTests(unittest.TestCase):
    def test_protocol_and_all_schema_documents_load_offline(self):
        self.assertEqual(validate_protocol(), [])
        for path in (ROOT / "schemas" / "stage_3_9_0").glob("*.json"):
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["type"], "object")

    def test_round_transition_and_eight_step_gate(self):
        plan = json.loads((ROOT / "configs" / "stage_3_9_0" / "round_plan.yaml").read_text(encoding="utf-8"))
        self.assertEqual([(x["input_solver"], x["output_solver"]) for x in plan["rounds"]], [
            ("Base", "Auto-R1"), ("Auto-R1", "Auto-R2"), ("Auto-R2", "Auto-R3")])
        manifest = {"completed": True, "step_status": {s: "completed" for s in EIGHT_STEPS}}
        self.assertTrue(round_is_complete(manifest))
        manifest["step_status"].pop("data_judge_review")
        self.assertFalse(round_is_complete(manifest))

    def test_expert_seed_is_not_auto_evolved(self):
        self.assertFalse(auto_skill_can_be_accepted({"origin": "expert_seed", "status": "accepted"}))

    def test_auto_skill_requires_lineage_and_isolated_net_gain(self):
        base = {"origin": "auto_evolved", "status": "accepted", "source_case_ids": ["C1"],
                "source_cluster_ids": ["CL1"], "validation_summary": {"critic_decision": "accept",
                "fixed_errors": 2, "new_errors": 0, "isolated_fixes": 1,
                "new_clear_fraud_misses": 0, "severe_normal_interventions": 0}}
        self.assertTrue(auto_skill_can_be_accepted(base))
        self.assertFalse(auto_skill_can_be_accepted({**base, "source_case_ids": []}))
        failed = {**base, "validation_summary": {**base["validation_summary"], "fixed_errors": 0}}
        self.assertFalse(auto_skill_can_be_accepted(failed))

    def test_solver_contract_separates_label_risk_and_intervention(self):
        schema = json.loads((ROOT / "schemas" / "stage_3_9_0" / "solver_output.schema.json").read_text(encoding="utf-8"))
        props = schema["properties"]
        self.assertEqual(props["fraud_judgment"]["enum"], ["fraud", "normal", "insufficient"])
        self.assertEqual(props["transaction_risk"]["enum"], ["low", "medium", "high"])
        self.assertIn("recommend_pause", props["recommended_intervention"]["items"]["enum"])

    def test_formal_test_is_sealed_and_replay_has_every_auto_round(self):
        spaces = json.loads((ROOT / "configs" / "stage_3_9_0" / "data_spaces.yaml").read_text(encoding="utf-8"))
        formal = next(x for x in spaces["spaces"] if x["id"] == "formal_test")
        self.assertTrue(formal["sealed"] and formal["may_build_skill"] is False)
        protocol = json.loads((ROOT / "configs" / "stage_3_9_0" / "evolution_protocol.yaml").read_text(encoding="utf-8"))
        self.assertEqual(protocol["cross_time_replay"]["candidate_versions"], ["Base", "Auto-R1", "Auto-R2", "Auto-R3"])


if __name__ == "__main__":
    unittest.main()
