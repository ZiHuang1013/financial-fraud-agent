from __future__ import annotations

import json
from pathlib import Path

from src.data_review.select_subset import read_jsonl, write_jsonl


def main():
    root = Path("data/reviews/ai_dual_review")
    cases = {x["case_id"]: x for x in read_jsonl(root / "review_subset.jsonl")}
    a = {x["case_id"]: x for x in read_jsonl(root / "reviewer_a_reviews.jsonl")}
    b = {x["case_id"]: x for x in read_jsonl(root / "reviewer_b_reviews.jsonl")}
    queue = read_jsonl(root / "human_review_queue.jsonl")
    rows = []
    for item in queue:
        cid = item["case_id"]; case = cases[cid]
        rows.append({
            "case_id": cid,
            "before": {"binary_label": case["binary_label"], "fraud_type": case["fraud_type"], "risk_level": case["risk_level"], "evidence": case.get("evidence", []), "risk_stage": case.get("risk_stage", "")},
            "reviewer_a_proposal": {"reviewed_label": a[cid]["reviewed_label"], "reviewed_fraud_type": a[cid]["reviewed_fraud_type"], "reviewed_risk_level": a[cid]["reviewed_risk_level"], "recommended_changes": a[cid]["recommended_changes"]},
            "reviewer_b_proposal": {"reviewed_label": b[cid]["reviewed_label"], "reviewed_fraud_type": b[cid]["reviewed_fraud_type"], "reviewed_risk_level": b[cid]["reviewed_risk_level"], "recommended_changes": b[cid]["recommended_changes"]},
            "review_basis": ["AI_REVIEWER_A", "AI_REVIEWER_B"],
            "requires_human_confirmation": True,
            "apply_automatically": False,
        })
    write_jsonl(root / "proposed_revisions.jsonl", rows)
    print(json.dumps({"proposed_revision_records": len(rows), "automatically_applied": 0}, ensure_ascii=False))


if __name__ == "__main__": main()
