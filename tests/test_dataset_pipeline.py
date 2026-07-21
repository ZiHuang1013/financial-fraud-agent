import json
import re
from collections import defaultdict
from pathlib import Path

from src.data.pipeline import DATA, load_jsonl, validate


def cases():
    return load_jsonl(DATA / "reviewed" / "accepted_cases.jsonl")


def test_dataset_validation_passes():
    assert validate() == []


def test_expected_size_and_unique_ids():
    rows = cases()
    assert len(rows) == 200
    assert len({x["case_id"] for x in rows}) == len(rows)


def test_source_groups_do_not_cross_splits():
    groups = defaultdict(set)
    for row in cases():
        groups[row["source_group_id"]].add(row["split"])
    assert all(len(splits) == 1 for splits in groups.values())


def test_no_exact_text_duplicates():
    texts = [x["text"] for x in cases()]
    assert len(texts) == len(set(texts))


def test_no_obvious_personal_identifiers():
    patterns = [re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"), re.compile(r"(?<!\d)\d{16,19}(?!\d)")]
    assert not [(x["case_id"], p.pattern) for x in cases() for p in patterns if p.search(x["text"])]


def test_pairs_are_bidirectional_and_same_split():
    by_id = {x["case_id"]: x for x in cases()}
    for row in by_id.values():
        if row["normal_pair_id"]:
            other = by_id[row["normal_pair_id"]]
            assert other["fraud_pair_id"] == row["case_id"]
            assert other["split"] == row["split"]
        if row["fraud_pair_id"]:
            other = by_id[row["fraud_pair_id"]]
            assert other["normal_pair_id"] == row["case_id"]
            assert other["split"] == row["split"]


def test_test_text_not_embedded_in_prompt_or_skill_files():
    corpus = ""
    for path in [Path("prompts/fraud_detector_system.txt"), Path("data/skills.json")]:
        corpus += path.read_text(encoding="utf-8")
    assert not [x["case_id"] for x in cases() if x["split"] == "test" and x["text"] in corpus]

