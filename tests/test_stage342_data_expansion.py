import json
from pathlib import Path

from src.data_governance.stage342 import build_candidates, local_validate
from src.data_governance.stage342_schema import validate_case


def test_candidates_are_balanced_and_unique():
    rows = build_candidates()
    assert len(rows) == 181
    assert len({x["case_id"] for x in rows}) == 181
    for curriculum in "ABCDE":
        subset = [x for x in rows if x["curriculum_id"] == curriculum]
        assert len(subset) == (37 if curriculum == "A" else 36)
        assert {label: sum(x["label"] == label for x in subset) for label in
                ("fraud", "normal", "insufficient")} == {
                    "fraud": 12, "normal": 13 if curriculum == "A" else 12, "insufficient": 12}


def test_schema_and_usage_isolation():
    rows = build_candidates()
    valid, rejected = local_validate(rows)
    assert len(valid) == 181
    assert not rejected
    assert all(validate_case(x).valid for x in rows)
    assert all(x["allowed_usage"] == ["skill_discovery"] for x in rows)
    assert all("formal_test" in x["forbidden_usage"] for x in rows)


def test_bad_label_and_missing_information_are_rejected():
    row = build_candidates()[0]
    row["label"] = "normal"
    assert not validate_case(row).valid
    insuff = next(x for x in build_candidates() if x["label"] == "insufficient")
    insuff["missing_information"] = []
    assert "insufficient_missing_information" in validate_case(insuff).errors


def test_output_json_and_jsonl_parse_if_present():
    root = Path("data/governance/stage_3_4_2")
    for path in root.glob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    for path in root.glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                json.loads(line)




def test_evidence_spans_are_verbatim():
    for row in build_candidates():
        for span in row["decisive_evidence"] + row["counter_evidence"]:
            assert span in row["text"]
