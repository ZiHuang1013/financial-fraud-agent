import hashlib
import json
import unittest

from src.self_play.config import DATA_ROOT, ROOT
from src.self_play.data_audit import run_extended_audit


class SelfPlayExtendedDataAuditTests(unittest.TestCase):
    def test_pairs_similarity_and_source_fields_do_not_cross(self):
        source = ROOT / "data/reviews/five_model_pilot/silver_final_174.jsonl"
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        result = run_extended_audit()
        self.assertFalse(result["pair_cross_split"])
        self.assertFalse(result["high_similarity_development_validation"])
        self.assertFalse(result["source_group_cross_split"])
        self.assertEqual(before, hashlib.sha256(source.read_bytes()).hexdigest())

    def test_extended_audit_never_emits_test_text(self):
        result = run_extended_audit()
        self.assertFalse(result["test_text_retained_or_emitted"])
        raw = (DATA_ROOT / "manifests/extended_leakage_audit.json").read_text(encoding="utf-8")
        self.assertNotIn("case_text", raw)
        json.loads(raw)


if __name__ == "__main__":
    unittest.main()
