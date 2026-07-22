from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from src.data_review.select_subset import read_jsonl, write_jsonl


def kappa(a, b):
    if not a: return None
    labels = sorted(set(a) | set(b)); n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum((ca[x] / n) * (cb[x] / n) for x in labels)
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def internal_warnings(review):
    warnings = []
    changes = review.get("recommended_changes") or {}
    mapping = {"reviewed_label": "reviewed_label", "reviewed_fraud_type": "reviewed_fraud_type", "reviewed_risk_level": "reviewed_risk_level"}
    for change_key, value_key in mapping.items():
        proposed = changes.get(change_key)
        if proposed and proposed != review.get(value_key): warnings.append(f"recommended_{change_key}_contradicts_structured_field")
    return warnings


def compare(a_rows, b_rows, cases):
    a, b, source = ({x["case_id"]: x for x in xs} for xs in (a_rows, b_rows, cases))
    if set(a) != set(b) or set(a) != set(source): raise ValueError("Reviewer/case ID sets differ")
    results = []
    for cid in sorted(source):
        x, y, case = a[cid], b[cid], source[cid]
        label = x["reviewed_label"] == y["reviewed_label"]
        ftype = x["reviewed_fraud_type"] == y["reviewed_fraud_type"]
        risk = x["reviewed_risk_level"] == y["reviewed_risk_level"]
        evidence = x.get("evidence_sufficient") == y.get("evidence_sufficient")
        decision = x["decision"] == y["decision"]
        warnings = internal_warnings(x) + internal_warnings(y)
        if not label: status = "label_disagreement"
        elif not ftype: status = "type_disagreement"
        elif not risk: status = "risk_disagreement"
        elif not evidence: status = "evidence_disagreement"
        elif x["decision"] == y["decision"] == "accept" and not warnings: status = "agreed_accept"
        elif x["decision"] == y["decision"] == "revise" and not warnings: status = "agreed_revise"
        else: status = "human_review_required"
        human = status != "agreed_accept"
        results.append({
            "case_id": cid, "split": case["split"], "construction_type": case["construction_type"], "original_label": case["binary_label"],
            "reviewer_a_label": x["reviewed_label"], "reviewer_b_label": y["reviewed_label"],
            "reviewer_a_type": x["reviewed_fraud_type"], "reviewer_b_type": y["reviewed_fraud_type"],
            "reviewer_a_risk": x["reviewed_risk_level"], "reviewer_b_risk": y["reviewed_risk_level"],
            "reviewer_a_decision": x["decision"], "reviewer_b_decision": y["decision"],
            "label_agreement": label, "type_agreement": ftype, "risk_agreement": risk,
            "evidence_agreement": evidence, "decision_agreement": decision, "agreement_status": status,
            "internal_warnings": warnings, "ai_review_status": "ai_agreed_accept" if not human else "ai_disputed",
            "final_action": "usable_after_human_policy_check" if not human else "needs_human_review",
        })
    return results


def main():
    root = Path("data/reviews/ai_dual_review")
    cases = read_jsonl(root / "review_subset.jsonl"); a = read_jsonl(root / "reviewer_a_reviews.jsonl"); b = read_jsonl(root / "reviewer_b_reviews.jsonl")
    rows = compare(a, b, cases); write_jsonl(root / "agreement_results.jsonl", rows)
    write_jsonl(root / "agreed_cases.jsonl", [x for x in rows if x["agreement_status"] == "agreed_accept"])
    write_jsonl(root / "disputed_cases.jsonl", [x for x in rows if x["agreement_status"] != "agreed_accept"])
    by_id = {x["case_id"]: x for x in cases}; ar = {x["case_id"]: x for x in a}; br = {x["case_id"]: x for x in b}
    queue = []
    for x in rows:
        if x["agreement_status"] == "agreed_accept": continue
        cid = x["case_id"]; case = by_id[cid]
        queue.append({"case_id": cid, "text": case["text"], "original": {"label": case["binary_label"], "fraud_type": case["fraud_type"], "risk_level": case["risk_level"]},
                      "reviewer_a": {"label": ar[cid]["reviewed_label"], "fraud_type": ar[cid]["reviewed_fraud_type"], "risk_level": ar[cid]["reviewed_risk_level"], "decision": ar[cid]["decision"], "reasons": ar[cid]["reasons"], "recommended_changes": ar[cid]["recommended_changes"]},
                      "reviewer_b": {"label": br[cid]["reviewed_label"], "fraud_type": br[cid]["reviewed_fraud_type"], "risk_level": br[cid]["reviewed_risk_level"], "decision": br[cid]["decision"], "reasons": br[cid]["reasons"], "recommended_changes": br[cid]["recommended_changes"]},
                      "disagreement": x["agreement_status"], "internal_warnings": x["internal_warnings"], "human_questions": ["三分类标签是否有充分文本证据？", "风险等级是否符合项目统一标尺？", "evidence字段是否逐项可由当前文本支持？"]})
    write_jsonl(root / "human_review_queue.jsonl", queue)
    labels_a, labels_b = [x["reviewed_label"] for x in a], [x["reviewed_label"] for x in b]
    types_a, types_b = [x["reviewed_fraud_type"] for x in a], [x["reviewed_fraud_type"] for x in b]
    risks_a, risks_b = [x["reviewed_risk_level"] for x in a], [x["reviewed_risk_level"] for x in b]
    summary = {
        "review_type": "independent_dual_model_ai_prereview", "human_review_completed": False, "total": len(rows),
        "reviewer_models": {"A": sorted({x["model"] for x in a}), "B": sorted({x["model"] for x in b})},
        "reviewer_decisions": {"A": Counter(x["decision"] for x in a), "B": Counter(x["decision"] for x in b)},
        "agreement_status": Counter(x["agreement_status"] for x in rows),
        "label_agreement_rate": sum(x["label_agreement"] for x in rows) / len(rows),
        "type_agreement_rate": sum(x["type_agreement"] for x in rows) / len(rows),
        "risk_agreement_rate": sum(x["risk_agreement"] for x in rows) / len(rows),
        "complete_agreement_rate": sum(x["label_agreement"] and x["type_agreement"] and x["risk_agreement"] and x["decision_agreement"] and not x["internal_warnings"] for x in rows) / len(rows),
        "cohen_kappa": {"label": kappa(labels_a, labels_b), "fraud_type": kappa(types_a, types_b), "risk": kappa(risks_a, risks_b)},
        "agreed_accept_count": sum(x["agreement_status"] == "agreed_accept" for x in rows),
        "needs_human_review_count": len(queue), "sealed_test_read": False, "original_data_modified": False,
    }
    out = Path("reports/data_review"); out.mkdir(parents=True, exist_ok=True)
    (out / "ai_dual_review_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    for filename, fields in {
        "label_confusion.csv": ["case_id", "original_label", "reviewer_a_label", "reviewer_b_label", "agreement_status"],
        "risk_disagreement.csv": ["case_id", "reviewer_a_risk", "reviewer_b_risk", "agreement_status"],
        "fraud_type_disagreement.csv": ["case_id", "reviewer_a_type", "reviewer_b_type", "agreement_status"],
    }.items():
        chosen = rows if filename == "label_confusion.csv" else [x for x in rows if x["agreement_status"] == ("risk_disagreement" if filename.startswith("risk") else "type_disagreement")]
        with (out / filename).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); writer.writeheader(); writer.writerows(chosen)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
