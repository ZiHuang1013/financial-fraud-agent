from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from datetime import datetime

from .config import ROOT
from .storage import read_jsonl, write_json, write_jsonl

OUT = ROOT / "data/review/stage_3_5_1"
LABELS = {"fraud", "normal", "insufficient"}
FRAUD_TYPES = {"impersonated_customer_service", "loan_or_credit", "fake_investment",
 "impersonated_acquaintance_or_leader", "task_rebate", "impersonated_law_enforcement",
 "phishing_or_account_takeover", "ticket_game_virtual_goods", "other_fraud", "not_applicable", "normal", "insufficient", "unsure"}
REQUIRED = ["question_validity", "reference_label_correctness", "suggested_label", "suggested_fraud_type",
 "suggested_risk_level", "solver_really_wrong", "evidence_sufficiency", "cluster_assignment",
 "skill_discovery_usable", "change_required", "review_reason", "reviewer_id", "review_time"]


def validate_review(row: dict) -> list[str]:
    errors = [f"missing:{x}" for x in REQUIRED if not row.get(x)]
    if row.get("suggested_label") not in LABELS | {"unsure"}: errors.append("bad_label")
    if row.get("suggested_fraud_type") not in FRAUD_TYPES: errors.append("bad_fraud_type")
    if row.get("suggested_label") == "fraud" and row.get("suggested_fraud_type") in {"not_applicable", "normal", "insufficient", "unsure"}: errors.append("fraud_type_required")
    if row.get("suggested_label") in {"normal", "insufficient"} and row.get("suggested_fraud_type") not in {row.get("suggested_label"), "not_applicable"}: errors.append("label_type_mismatch")
    if not row.get("error_types"): errors.append("error_types_required")
    if row.get("review_reason", "").strip() in {"同意模型", "感觉像诈骗"}: errors.append("reason_not_evidence_based")
    return errors


def status() -> dict:
    cases = read_jsonl(OUT / "review_cases.jsonl")
    a, b, c = (read_jsonl(OUT / f"reviewer_{x}_results.jsonl") for x in "abc")
    valid_a = {x["case_id"]: x for x in a if not validate_review(x)}
    valid_b = {x["case_id"]: x for x in b if not validate_review(x)}
    confirmed, rejected, disputed = [], [], []
    for case in cases:
        cid = case["case_id"]; one, two = valid_a.get(cid), valid_b.get(cid)
        if not one or not two: continue
        unsure = any("unsure" in str(x.get(k, "")) for x in (one, two) for k in ("question_validity", "reference_label_correctness", "suggested_label", "solver_really_wrong"))
        same = all(one.get(k) == two.get(k) for k in ("question_validity", "reference_label_correctness", "suggested_label", "solver_really_wrong"))
        if unsure or not same: disputed.append(case); continue
        if one["question_validity"] == "valid" and one["reference_label_correctness"] == "correct" and one["solver_really_wrong"] == "yes": confirmed.append({**case, "human_review_a": one, "human_review_b": two, "final_label": one["suggested_label"]})
        else: rejected.append({**case, "human_review_a": one, "human_review_b": two})
    c_by = {x["case_id"]: x for x in c}
    unresolved = [x["case_id"] for x in disputed if x["case_id"] not in c_by or not c_by[x["case_id"]].get("final_reason")]
    return {"status": "ready_to_freeze" if len(valid_a) == len(cases) == len(valid_b) and not unresolved else "awaiting_human_review",
            "total": len(cases), "reviewer_a_completed": len(valid_a), "reviewer_b_completed": len(valid_b),
            "confirmed": confirmed, "rejected": rejected, "disputed": disputed, "unresolved_disputes": unresolved,
            "reviewer_a_invalid": {x["case_id"]: validate_review(x) for x in a if validate_review(x)},
            "reviewer_b_invalid": {x["case_id"]: validate_review(x) for x in b if validate_review(x)}}


def freeze() -> dict:
    state = status()
    if state["status"] != "ready_to_freeze": raise RuntimeError("freeze_blocked:" + json.dumps({k: state[k] for k in ("reviewer_a_completed", "reviewer_b_completed", "unresolved_disputes")}, ensure_ascii=False))
    confirmed, rejected = state["confirmed"], state["rejected"]
    c_by = {x["case_id"]: x for x in read_jsonl(OUT / "reviewer_c_results.jsonl")}
    for case in state["disputed"]:
        ruling = c_by[case["case_id"]]
        target = confirmed if ruling.get("final_solver_error") == "yes" and ruling.get("final_question_valid") == "valid" and ruling.get("final_reference_label_valid") == "yes" else rejected
        target.append({**case, "human_review_c": ruling, "final_label": ruling.get("final_label")})
    groups = defaultdict(list)
    for row in confirmed:
        assignment = (row.get("human_review_c") or row["human_review_a"]).get("final_cluster_assignment") or (row.get("human_review_c") or row["human_review_a"]).get("cluster_assignment")
        groups[assignment].append(row)
    clusters = [{"cluster_id": key, "human_confirmed_case_ids": [x["case_id"] for x in rows], "count": len(rows),
                 "affected_labels": sorted({x.get("final_label") for x in rows}), "affected_directions": sorted({x["direction"] for x in rows}),
                 "skill_candidate_recommended": len(rows) >= 3} for key, rows in groups.items()]
    write_jsonl(OUT / "human_confirmed_errors.jsonl", confirmed); write_jsonl(OUT / "human_rejected_errors.jsonl", rejected)
    write_jsonl(OUT / "human_disputed_errors.jsonl", []); write_jsonl(OUT / "final_cluster_assignments.jsonl", clusters)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file() and p.name != "frozen_manifest.json"}
    manifest = {"status": "frozen", "frozen_at": datetime.now().astimezone().isoformat(), "reviewers": 2 + bool(c_by),
                "confirmed": len(confirmed), "rejected": len(rejected), "disputed": 0, "file_sha256": hashes,
                "allowed_usage": ["error_analysis", "skill_discovery", "candidate_skill_development"],
                "forbidden_usage": ["formal_test", "independent_holdout", "deployment_claim", "direct_model_training_without_review"]}
    write_json(OUT / "frozen_manifest.json", manifest); return manifest


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); parser.add_argument("--freeze", action="store_true"); args = parser.parse_args()
    result = freeze() if args.freeze else status()
    printable = {k: v if k not in {"confirmed", "rejected", "disputed"} else len(v) for k, v in result.items()}
    write_json(OUT / "human_review_status.json", printable); print(json.dumps(printable, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
