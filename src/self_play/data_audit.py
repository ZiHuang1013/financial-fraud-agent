from __future__ import annotations

import json
from collections import defaultdict
from difflib import SequenceMatcher

from .config import DATA_ROOT, ROOT
from .data_freeze import normalized
from .storage import read_jsonl, write_json


def run_extended_audit() -> dict:
    dev = read_jsonl(DATA_ROOT / "manifests/development_pool.jsonl")
    validation = read_jsonl(DATA_ROOT / "manifests/validation_pool.jsonl")
    # Test content is never retained or emitted. Only isolation metadata is projected.
    test_projection = [
        {
            key: row.get(key)
            for key in ("case_id", "source_group_id", "normal_pair_id", "fraud_pair_id")
        }
        for row in read_jsonl(ROOT / "data/splits/test.jsonl")
    ]
    sets = {"development": dev, "validation": validation, "test": test_projection}

    pair_splits, pair_cases = defaultdict(set), defaultdict(list)
    source_splits = defaultdict(set)
    for split, rows in sets.items():
        for row in rows:
            if row.get("source_group_id"):
                source_splits[row["source_group_id"]].add(split)
            for field in ("normal_pair_id", "fraud_pair_id"):
                if row.get(field):
                    pair_splits[row[field]].add(split)
                    pair_cases[row[field]].append(row["case_id"])

    source_field_duplicates = {}
    for field in ("source_url", "original_excerpt", "generation_template"):
        values = defaultdict(list)
        for row in dev + validation:
            if row.get(field):
                value = json.dumps(row[field], ensure_ascii=False, sort_keys=True)
                values[value].append(row["case_id"])
        source_field_duplicates[field] = [
            ids for ids in values.values() if len(ids) > 1
        ]

    projected = [
        (row["case_id"], normalized(row["text"]), split)
        for split, rows in (("development", dev), ("validation", validation))
        for row in rows
    ]
    high_similarity = []
    for index, (left_id, left_text, left_split) in enumerate(projected):
        for right_id, right_text, right_split in projected[index + 1:]:
            if left_split == right_split or not left_text or not right_text:
                continue
            ratio = SequenceMatcher(None, left_text, right_text).ratio()
            if ratio >= 0.92:
                high_similarity.append({
                    "left_case_id": left_id, "right_case_id": right_id,
                    "similarity": round(ratio, 4),
                })

    result = {
        "source_group_cross_split": {
            key: sorted(value) for key, value in source_splits.items() if len(value) > 1
        },
        "pair_cross_split": {
            key: {"splits": sorted(pair_splits[key]), "case_ids": sorted(pair_cases[key])}
            for key in pair_splits if len(pair_splits[key]) > 1
        },
        "high_similarity_development_validation": high_similarity,
        "duplicate_source_fields_development_validation": source_field_duplicates,
        "test_text_retained_or_emitted": False,
        "policy": "Issues are reported for blocking; original data is never deleted.",
    }
    write_json(DATA_ROOT / "manifests/extended_leakage_audit.json", result)
    return result


if __name__ == "__main__":
    print(json.dumps(run_extended_audit(), ensure_ascii=False, indent=2))
