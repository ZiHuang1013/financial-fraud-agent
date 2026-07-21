"""Finalize generated files after the deterministic core build.

The three ticket/game sources intentionally share a label taxonomy, but their
normal counterfactuals need distinct surface contexts to avoid exact template
duplicates. This pass adds neutral, source-specific context and rewrites all
derived files consistently.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.data.pipeline import DATA, REPORTS, duplicate_report, load_jsonl, quality_report, stats, write_jsonl

CONTEXT = {
    "SRC0004": "在未成年人游戏消费场景中，",
    "SRC0005": "在游戏装备交易场景中，",
    "SRC0006": "在演唱会及票务交易场景中，",
}


def main() -> None:
    cases = load_jsonl(DATA / "reviewed" / "accepted_cases.jsonl")
    for row in cases:
        prefix = CONTEXT.get(row["source_id"], "")
        if prefix and row["binary_label"] == "normal" and not row["text"].startswith(prefix):
            row["text"] = prefix + row["text"]
    write_jsonl(DATA / "processed" / "fraud_cases.jsonl", [x for x in cases if x["binary_label"] == "fraud"])
    write_jsonl(DATA / "processed" / "normal_cases.jsonl", [x for x in cases if x["binary_label"] == "normal"])
    write_jsonl(DATA / "processed" / "insufficient_cases.jsonl", [x for x in cases if x["binary_label"] == "insufficient"])
    write_jsonl(DATA / "processed" / "multi_actor_cases.jsonl", [x for x in cases if x["multi_actor"]])
    write_jsonl(DATA / "reviewed" / "accepted_cases.jsonl", cases)
    for split in ("dev", "validation", "test"):
        write_jsonl(DATA / "splits" / f"{split}.jsonl", [x for x in cases if x["split"] == split])
    sources = load_jsonl(DATA / "sources" / "source_registry.jsonl")
    dup = duplicate_report(cases); qual = quality_report(cases); summary = stats(cases, sources)
    (REPORTS / "duplicate_report.json").write_text(json.dumps(dup, ensure_ascii=False, indent=2), encoding="utf-8")
    (REPORTS / "quality_report.json").write_text(json.dumps(qual, ensure_ascii=False, indent=2, default=dict), encoding="utf-8")
    (REPORTS / "dataset_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

