from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")


def select():
    # Deliberately never opens data/splits/test.jsonl.
    rows = read_jsonl("data/splits/dev.jsonl") + read_jsonl("data/splits/validation.jsonl")
    reasons = defaultdict(set)
    by_id = {x["case_id"]: x for x in rows}
    for x in rows:
        cid = x["case_id"]
        if x["split"] == "validation": reasons[cid].add("all_validation")
        if x["split"] == "dev" and x["binary_label"] == "fraud" and x["risk_level"] == "high": reasons[cid].add("dev_high_risk_fraud")
        if x["binary_label"] == "normal": reasons[cid].add("all_normal")
        if x["binary_label"] == "insufficient": reasons[cid].add("all_insufficient")
        if x["fraud_type"] == "impersonated_acquaintance_or_leader": reasons[cid].add("sk002_related")
        if x["probe_type"] in {"hard", "easy"}: reasons[cid].add(x["probe_type"] + "_probe")
    selected = []
    for cid in sorted(reasons):
        row = dict(by_id[cid]); row["review_selection_reasons"] = sorted(reasons[cid]); selected.append(row)
    for row in read_jsonl("data/development/sk002_v2_cases.jsonl"):
        item = dict(row); item["review_selection_reasons"] = ["sk002_specialty_development"]
        selected.append(item)
    return selected


def main():
    rows = select(); write_jsonl("data/reviews/ai_dual_review/review_subset.jsonl", rows)
    summary = {
        "total": len(rows), "sealed_test_read": False,
        "labels": Counter(x["binary_label"] for x in rows),
        "splits": Counter(x["split"] for x in rows),
        "construction_types": Counter(x["construction_type"] for x in rows),
        "selection_reasons": Counter(r for x in rows for r in x["review_selection_reasons"]),
    }
    Path("reports/data_review").mkdir(parents=True, exist_ok=True)
    Path("reports/data_review/selection_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
