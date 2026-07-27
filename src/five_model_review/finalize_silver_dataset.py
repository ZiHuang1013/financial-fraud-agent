from __future__ import annotations

import json
from collections import Counter

from .core import OUT, ROOT, read_jsonl, write_jsonl

RISK_ORDER = {"low": 0, "medium": 1, "high": 2}


def plurality(values: list[str], original: str | None = None) -> tuple[str, dict[str, int], str]:
    counts = Counter(values)
    if not counts:
        if original is None:
            raise ValueError("cannot adjudicate an empty vote set")
        return original, {}, "no_valid_vote_fallback_to_original"
    top = max(counts.values())
    tied = sorted(k for k, v in counts.items() if v == top)
    if len(tied) == 1:
        return tied[0], dict(counts), "plurality"
    if original in tied:
        return original, dict(counts), "tie_original_label"
    return tied[0], dict(counts), "tie_lexicographic"


def adjudicate_pilot_case(case: dict, model_rows: list[dict]) -> dict:
    valid = [x["parsed_response"] for x in model_rows if x.get("parse_status") == "valid"]
    if len(valid) < 3:
        raise ValueError(f'{case["case_id"]}: fewer than three valid model votes')

    label, label_counts, label_rule = plurality(
        [x["binary_label"] for x in valid], case["binary_label"]
    )
    if label in {"normal", "insufficient"}:
        fraud_type = label
        type_counts = Counter(x["fraud_type"] for x in valid if x["binary_label"] == label)
        type_rule = "forced_by_final_label"
    else:
        fraud_votes = [
            x["fraud_type"] for x in valid
            if x["binary_label"] == "fraud"
            and x["fraud_type"] not in {"normal", "insufficient"}
        ]
        fraud_type, type_counts, type_rule = plurality(fraud_votes, case["fraud_type"])

    risk_counts = Counter(x["risk_level"] for x in valid)
    top_risk_count = max(risk_counts.values())
    tied_risks = [k for k, v in risk_counts.items() if v == top_risk_count]
    if len(tied_risks) == 1:
        risk_level = tied_risks[0]
        risk_rule = "plurality"
    else:
        # Financial-safety tie-break: choose the more conservative risk among tied top options.
        risk_level = max(tied_risks, key=lambda x: RISK_ORDER[x])
        risk_rule = "tie_choose_higher_risk"

    return {
        "case_id": case["case_id"],
        "binary_label": label,
        "fraud_type": fraud_type,
        "risk_level": risk_level,
        "valid_model_votes": len(valid),
        "vote_counts": {
            "binary_label": label_counts,
            "fraud_type_conditional": dict(type_counts),
            "risk_level": dict(risk_counts),
        },
        "decision_rules": {
            "binary_label": label_rule,
            "fraud_type": type_rule,
            "risk_level": risk_rule,
        },
        "label_source": "five_model_plurality_silver",
        "human_gold_confirmed": False,
    }


def build_silver_dataset() -> tuple[list[dict], dict]:
    source_rows = read_jsonl(
        ROOT / "data" / "reviews" / "ai_dual_review" / "review_subset.jsonl"
    )
    dual_a = {
        x["case_id"]: x
        for x in read_jsonl(
            ROOT / "data" / "reviews" / "ai_dual_review" / "reviewer_a_reviews.jsonl"
        )
    }
    dual_b = {
        x["case_id"]: x
        for x in read_jsonl(
            ROOT / "data" / "reviews" / "ai_dual_review" / "reviewer_b_reviews.jsonl"
        )
    }
    model_votes = read_jsonl(OUT / "model_votes.jsonl")
    votes_by_case: dict[str, list[dict]] = {}
    for row in model_votes:
        votes_by_case.setdefault(row["case_id"], []).append(row)

    silver_rows = []
    source_counts = Counter()
    changed_counts = Counter()
    for source in source_rows:
        row = dict(source)
        case_id = row["case_id"]
        original = {
            "binary_label": row["binary_label"],
            "fraud_type": row["fraud_type"],
            "risk_level": row["risk_level"],
        }
        if case_id in votes_by_case:
            decision = adjudicate_pilot_case(row, votes_by_case[case_id])
        else:
            a, b = dual_a[case_id], dual_b[case_id]
            if (
                a["reviewed_label"] != b["reviewed_label"]
                or a["reviewed_fraud_type"] != b["reviewed_fraud_type"]
                or a["reviewed_risk_level"] != b["reviewed_risk_level"]
            ):
                raise ValueError(f"{case_id}: non-pilot dual-model disagreement cannot be finalized")
            decision = {
                "case_id": case_id,
                "binary_label": a["reviewed_label"],
                "fraud_type": a["reviewed_fraud_type"],
                "risk_level": a["reviewed_risk_level"],
                "valid_model_votes": 2,
                "vote_counts": {},
                "decision_rules": {
                    "binary_label": "dual_model_agreement",
                    "fraud_type": "dual_model_agreement",
                    "risk_level": "dual_model_agreement",
                },
                "label_source": "dual_model_agreement_silver",
                "human_gold_confirmed": False,
            }

        row["original_labels_before_silver_adjudication"] = original
        row["binary_label"] = decision["binary_label"]
        row["fraud_type"] = decision["fraud_type"]
        row["risk_level"] = decision["risk_level"]
        row["silver_adjudication"] = decision
        row["review_status"] = "model_consensus_silver_final"
        row["human_review_status"] = "model_consensus_not_human_gold"
        row["quality_status"] = "silver_ready_for_experiment"
        source_counts[decision["label_source"]] += 1
        for field in ("binary_label", "fraud_type", "risk_level"):
            if original[field] != row[field]:
                changed_counts[field] += 1
        silver_rows.append(row)

    if len(silver_rows) != 174 or len({x["case_id"] for x in silver_rows}) != 174:
        raise ValueError("silver dataset must contain 174 unique cases")
    if any(x.get("split") == "test" for x in silver_rows):
        raise ValueError("sealed test must not enter silver dataset")
    if any(x["review_status"] != "model_consensus_silver_final" for x in silver_rows):
        raise ValueError("all cases must be finalized")

    write_jsonl(OUT / "silver_final_174.jsonl", silver_rows)
    summary = {
        "total": 174,
        "unique_case_ids": 174,
        "sealed_test_included": False,
        "unresolved_cases": 0,
        "label_sources": dict(source_counts),
        "changed_from_original": dict(changed_counts),
        "final_label_counts": dict(Counter(x["binary_label"] for x in silver_rows)),
        "final_type_counts": dict(Counter(x["fraud_type"] for x in silver_rows)),
        "final_risk_counts": dict(Counter(x["risk_level"] for x in silver_rows)),
        "human_gold_confirmed": 0,
        "dataset_grade": "model_consensus_silver",
        "note": (
            "50条由五模型多数投票裁决；124条由双模型一致结果裁决。"
            "全部无待处理状态，但仍不是两名真人确认的金标准。"
        ),
    }
    (OUT / "silver_final_174_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return silver_rows, summary


if __name__ == "__main__":
    _, result = build_silver_dataset()
    print(json.dumps(result, ensure_ascii=False, indent=2))
