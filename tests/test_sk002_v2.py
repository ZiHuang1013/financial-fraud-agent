import json
import unittest
from pathlib import Path

from src.evaluation.dataset_adapter import load_cases
from src.skills import build_prompt, load_skill, render_skill


class SK002V2Tests(unittest.TestCase):
    def test_v1_and_v2_load_and_are_distinct(self):
        v1 = load_skill("data/skills/SK002_v1.json")
        v2 = load_skill("data/skills/SK002_v2.json")
        self.assertEqual(v1["skill_id"], v2["skill_id"])
        self.assertEqual(v1["version"], "1.0.0")
        self.assertEqual(v2["version"], "2.0.0")

    def test_legacy_missing_fields_get_safe_defaults(self):
        skill = load_skill("data/skills/SK002_v1.json")
        self.assertIn("applicable_when", skill)
        self.assertEqual(skill["applicable_when"], [])

    def test_v2_required_fields(self):
        raw = json.loads(Path("data/skills/SK002_v2.json").read_text(encoding="utf-8"))
        required = {"skill_id", "version", "name", "purpose", "applicable_when", "not_applicable_when", "positive_signals", "counter_signals", "decision_guidance", "insufficient_information_guidance", "conflict_resolution", "output_constraints", "change_log"}
        self.assertFalse(required - set(raw))

    def test_v2_rendered_after_base_and_contains_guardrails(self):
        base = Path("prompts/experiments/chinese_baseline_system_v1.txt").read_text(encoding="utf-8")
        prompt = build_prompt(base, [load_skill("data/skills/SK002_v2.json")])
        self.assertLess(prompt.index("输出严格JSON"), prompt.index("辅助技能 SK002 v2.0.0"))
        self.assertIn("尚未完成身份核验本身，不得自动导致insufficient", prompt)
        self.assertIn("属于其他诈骗类型时，按通用规则输出相应类型", prompt)

    def test_committed_prompt_matches_builder(self):
        base = Path("prompts/experiments/chinese_baseline_system_v1.txt").read_text(encoding="utf-8")
        expected = build_prompt(base, [load_skill("data/skills/SK002_v2.json")])
        actual = Path("prompts/experiments/chinese_sk002_system_v2.txt").read_text(encoding="utf-8")
        self.assertEqual(actual, expected)

    def test_development_cases_are_separate_and_cover_groups(self):
        rows = load_cases(["data/development/sk002_v2_cases.jsonl"])
        self.assertGreaterEqual(len(rows), 12)
        self.assertEqual({r["split"] for r in rows}, {"dev"})
        self.assertTrue(all(r["construction_type"] in {"synthetic", "scenario_based"} for r in rows))
        self.assertEqual({r["expected_label"] for r in rows}, {"fraud", "normal", "insufficient"})
        self.assertIn("DEV-SK2-NONTARGET", {r["source_group_id"] for r in rows})

    def test_no_sealed_test_content_in_skill_or_development_cases(self):
        corpus = Path("data/skills/SK002_v2.json").read_text(encoding="utf-8") + Path("data/development/sk002_v2_cases.jsonl").read_text(encoding="utf-8")
        sealed = load_cases(["data/splits/test.jsonl"])
        self.assertFalse([r["case_id"] for r in sealed if r["text"] in corpus])

    def test_output_schema_enumerations_remain_in_prompt(self):
        prompt = Path("prompts/experiments/chinese_sk002_system_v2.txt").read_text(encoding="utf-8")
        self.assertIn("predicted_label只能是fraud、normal、insufficient", prompt)
        self.assertIn("risk_level只能是低风险、中风险、高风险", prompt)


if __name__ == "__main__":
    unittest.main()
