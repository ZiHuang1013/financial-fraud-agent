from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from .config import ROOT
from .storage import read_jsonl, write_json, write_jsonl

SOURCE = ROOT / "data/self_play/v6/stage_3_5"
OUT = ROOT / "data/review/stage_3_5_1"
REPORT = ROOT / "reports/review/stage_3_5_1"

INPUTS = [
    "confirmed_new_errors.jsonl", "suspected_new_errors.jsonl",
    "accepted_challenger_cases.jsonl", "solver_outputs.jsonl",
    "error_primary_judgments.jsonl", "error_secondary_judgments.jsonl",
    "error_confirmation_disagreements.jsonl", "existing_cluster_matches.jsonl",
    "new_cluster_candidates.jsonl", "run_manifest.json",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_and_validate() -> tuple[list[dict], dict]:
    confirmed = read_jsonl(SOURCE / "confirmed_new_errors.jsonl")
    accepted = {x["case_id"]: x for x in read_jsonl(SOURCE / "accepted_challenger_cases.jsonl")}
    solver = {x["case_id"]: x for x in read_jsonl(SOURCE / "solver_outputs.jsonl")}
    primary = {x["case_id"]: x for x in read_jsonl(SOURCE / "error_primary_judgments.jsonl")}
    secondary = {x["case_id"]: x for x in read_jsonl(SOURCE / "error_secondary_judgments.jsonl")}
    matched = {x["case_id"]: x.get("matched_cluster_id", "") for x in read_jsonl(SOURCE / "existing_cluster_matches.jsonl")}
    errors = []
    ids = [x.get("case_id") for x in confirmed]
    if len(confirmed) != 12: errors.append(f"expected_12_got_{len(confirmed)}")
    if len(ids) != len(set(ids)): errors.append("duplicate_case_id")
    rows = []
    for index, item in enumerate(confirmed, 1):
        cid = item["case_id"]
        if cid not in accepted: errors.append(f"missing_accepted:{cid}")
        if cid not in solver: errors.append(f"missing_solver:{cid}")
        if cid not in primary: errors.append(f"missing_primary:{cid}")
        if cid not in secondary: errors.append(f"missing_secondary:{cid}")
        pred = solver.get(cid, item.get("solver_output", {}))
        if pred.get("run_status") != "valid": errors.append(f"engineering_error:{cid}")
        source = accepted.get(cid, item)
        rows.append({
            "review_id": f"HREV-{index:03d}", "case_id": cid,
            "direction": source.get("direction"), "text": source.get("text"),
            "dialogue_turns": source.get("dialogue_turns", []), "multi_turn": source.get("multi_turn", False),
            "difficulty": source.get("difficulty"), "distractor": source.get("distractor"),
            "reference_label": source.get("label"), "reference_fraud_type": source.get("fraud_type"),
            "reference_risk_level": source.get("risk_level"),
            "decisive_evidence": source.get("decisive_evidence", []),
            "counter_evidence": source.get("counter_evidence", []),
            "missing_information": source.get("missing_information", []),
            "solver_prediction": pred,
            "primary_model_judgment": primary.get(cid), "secondary_model_judgment": secondary.get(cid),
            "automatic_cluster_match": matched.get(cid, "new_cluster_candidate"),
            "current_error_type": (primary.get(cid) or {}).get("error_type", ""),
            "source_note": "stage3.5 synthetic Challenger development case; model-assisted error confirmation only",
            "allowed_usage": ["human_review"],
            "forbidden_usage": ["formal_test", "independent_holdout", "deployment_claim"],
        })
    manifest = {"count": len(rows), "unique_case_ids": len(ids) == len(set(ids)),
                "validation_errors": errors, "files": {n: sha256(SOURCE / n) for n in INPUTS}}
    if errors: raise RuntimeError("input_validation_failed:" + "|".join(errors))
    return rows, manifest


def blank_template(rows: list[dict], reviewer_role: str) -> list[dict]:
    return [{"review_id": x["review_id"], "case_id": x["case_id"], "reviewer_role": reviewer_role,
             "question_validity": "", "reference_label_correctness": "", "suggested_label": "",
             "suggested_fraud_type": "", "suggested_risk_level": "", "solver_really_wrong": "",
             "error_types": [], "evidence_sufficiency": "", "cluster_assignment": "",
             "skill_discovery_usable": "", "change_required": "", "review_reason": "",
             "reviewer_id": "", "review_time": "", "completed": False} for x in rows]


def prepare() -> dict:
    rows, manifest = load_and_validate(); OUT.mkdir(parents=True, exist_ok=True); REPORT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "input_manifest.json", manifest); write_jsonl(OUT / "review_cases.jsonl", rows)
    for role in "abc":
        template = blank_template(rows, f"reviewer_{role}") if role != "c" else []
        write_jsonl(OUT / f"reviewer_{role}_template.jsonl", template)
        result = OUT / f"reviewer_{role}_results.jsonl"
        if not result.exists(): write_jsonl(result, [])
    for name in ("human_confirmed_errors.jsonl", "human_rejected_errors.jsonl", "human_disputed_errors.jsonl", "final_cluster_assignments.jsonl", "review_audit.jsonl"):
        path = OUT / name
        if not path.exists(): write_jsonl(path, [])
    write_json(OUT / "human_review_status.json", {"status": "awaiting_human_review", "total": 12, "reviewer_a_completed": 0, "reviewer_b_completed": 0, "disputed": 0, "human_confirmed": 0})
    write_json(OUT / "data_access_audit.json", {"formal_test_read": False, "old_validation_run": False, "old_holdout_read": False, "external_api_calls": 0})
    write_json(OUT / "frozen_manifest.json", {"status": "not_frozen", "reason": "two independent human reviews not completed"})
    csv_path = OUT / "人工复核备用表.csv"
    fields = list(blank_template(rows, "reviewer_a")[0])
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader()
        for row in blank_template(rows, "reviewer_a"):
            row["error_types"] = ""; writer.writerow(row)
    (OUT / "人工复核说明.md").write_text("# 人工复核说明\n\n先由Reviewer A和B分别完成12条；两人不得复制答案。分歧再由Reviewer C裁决。模型Judge意见只供参考。\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--prepare", action="store_true"); parser.add_argument("--validate", action="store_true"); args = parser.parse_args()
    if args.validate: print(json.dumps(load_and_validate()[1], ensure_ascii=False, indent=2))
    else: print(json.dumps(prepare(), ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
