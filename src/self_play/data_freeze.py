from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from .config import DATA_ROOT, ROOT
from .storage import read_jsonl, write_json, write_jsonl


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def normalized(text: str) -> str:
    return re.sub(r"[\W_]+", "", text, flags=re.UNICODE).lower()


def freeze_data() -> dict:
    source_path = ROOT / "data" / "reviews" / "five_model_pilot" / "silver_final_174.jsonl"
    rows = read_jsonl(source_path)
    dev = [x for x in rows if x.get("split") == "dev"]
    validation = [x for x in rows if x.get("split") == "validation"]
    if len(rows) != 174 or len({x["case_id"] for x in rows}) != 174:
        raise ValueError("silver source must contain 174 unique cases")
    if any(x.get("split") == "test" for x in rows):
        raise ValueError("silver source unexpectedly contains sealed test")

    manifests = DATA_ROOT / "manifests"
    write_jsonl(manifests / "development_pool.jsonl", dev)
    write_jsonl(manifests / "validation_pool.jsonl", validation)
    write_jsonl(manifests / "easy_probe_pool.jsonl", [x for x in dev if x.get("probe_type") == "easy"])
    write_jsonl(manifests / "hard_probe_pool.jsonl", [x for x in dev if x.get("probe_type") == "hard" or x.get("difficulty") == "hard"])
    write_jsonl(manifests / "sk002_probe_pool.jsonl", [x for x in dev if x["case_id"].startswith("SK2-")])
    write_json(manifests / "validation_access_manifest.json", {
        "count": len(validation),
        "case_id_hashes": [hashlib.sha256(x["case_id"].encode()).hexdigest() for x in validation],
        "content_access": "forbidden_to_self_play_orchestrator",
    })

    test_path = ROOT / "data" / "splits" / "test.jsonl"
    test_rows = read_jsonl(test_path)
    test_ids = [x["case_id"] for x in test_rows]
    write_json(manifests / "frozen_test_manifest.json", {
        "dataset_version": "0.1.0",
        "test_case_count": len(test_ids),
        "case_id_hashes": [hashlib.sha256(x.encode()).hexdigest() for x in test_ids],
        "file_sha256": file_sha256(test_path),
        "frozen_at": datetime.now().astimezone().isoformat(),
        "contains_test_text": False,
        "forbidden_uses": ["self_play_generation", "prompt_tuning", "skill_extraction",
                           "skill_acceptance", "threshold_selection", "lora_training"],
    })

    sets = {"development": dev, "validation": validation, "test": test_rows}
    ids = {k: {x["case_id"] for x in v} for k, v in sets.items()}
    overlaps = {
        "development_validation": sorted(ids["development"] & ids["validation"]),
        "development_test": sorted(ids["development"] & ids["test"]),
        "validation_test": sorted(ids["validation"] & ids["test"]),
    }
    group_splits = defaultdict(set)
    for split, items in sets.items():
        for row in items:
            if row.get("source_group_id"): group_splits[row["source_group_id"]].add(split)
    cross_groups = {k: sorted(v) for k, v in group_splits.items() if len(v) > 1}
    exact = Counter(x["text"] for x in rows)
    norm = Counter(normalized(x["text"]) for x in rows)
    leakage = {
        "split_overlaps": overlaps,
        "source_group_cross_split": cross_groups,
        "exact_duplicate_count": sum(v > 1 for v in exact.values()),
        "normalized_duplicate_count": sum(v > 1 for v in norm.values()),
    }
    summary = {
        "source": str(source_path.relative_to(ROOT)),
        "source_sha256": file_sha256(source_path),
        "source_grade": "model_consensus_silver",
        "development_count": len(dev),
        "validation_count": len(validation),
        "easy_probe_count": sum(x.get("probe_type") == "easy" for x in dev),
        "hard_probe_count": sum(x.get("probe_type") == "hard" or x.get("difficulty") == "hard" for x in dev),
        "sk002_probe_count": sum(x["case_id"].startswith("SK2-") for x in dev),
        "sealed_test_count": len(test_ids),
        "sealed_test_text_copied": False,
        "leakage_checks": leakage,
        "blocked_case_ids": sorted({cid for vals in overlaps.values() for cid in vals}),
    }
    write_json(manifests / "data_freeze_summary.json", summary)
    if any(overlaps.values()) or cross_groups:
        raise ValueError("data split leakage detected; see data_freeze_summary.json")
    return summary


if __name__ == '__main__':
    print(json.dumps(freeze_data(), ensure_ascii=False, indent=2))
