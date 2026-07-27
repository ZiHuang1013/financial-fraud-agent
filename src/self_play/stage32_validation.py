from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .stage32 import V2, V2API, _solve, load_config
from .storage import read_jsonl, write_json, write_jsonl
from .config import ROOT


def _classification(rows: list[dict], truth: dict[str, dict]) -> dict:
    valid = [x for x in rows if x.get("run_status") == "valid"]
    correct = sum(x.get("binary_label") == truth[x["task_id"]]["binary_label"] for x in valid)
    normal_ids = {k for k, v in truth.items() if v["binary_label"] == "normal"}
    fraud_ids = {k for k, v in truth.items() if v["binary_label"] == "fraud"}
    tp = sum(x["task_id"] in fraud_ids and x.get("binary_label") == "fraud" for x in valid)
    fp = sum(x["task_id"] in normal_ids and x.get("binary_label") == "fraud" for x in valid)
    fn = sum(x["task_id"] in fraud_ids and x.get("binary_label") != "fraud" for x in valid)
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    return {
        "count": len(rows), "schema_valid": len(valid), "schema_errors": len(rows) - len(valid),
        "binary_correct": correct, "binary_accuracy": round(correct / len(rows), 4) if rows else 0,
        "fraud_precision": round(precision, 4), "fraud_recall": round(recall, 4),
        "fraud_f1": round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0,
        "normal_false_positives": fp,
        "type_correct": sum(x.get("fraud_type") == truth[x["task_id"]]["fraud_type"] for x in valid),
        "risk_correct": sum(x.get("risk_level") == truth[x["task_id"]]["risk_level"] for x in valid),
    }


def run_validation_once() -> dict:
    access_path = V2 / "validation_runs/validation_access_log.json"
    access = json.loads(access_path.read_text(encoding="utf-8"))
    if access.get("actual_execution_complete"):
        return json.loads((V2 / "validation_runs/metrics.json").read_text(encoding="utf-8"))
    frozen_path = V2 / "candidate_skills/frozen_candidate_manifest.json"
    frozen_hash = hashlib.sha256(frozen_path.read_bytes()).hexdigest()
    if not access.get("validation_accessed") or access.get("access_count") != 1:
        raise RuntimeError("validation_gate_not_open")
    if frozen_hash != access.get("candidate_manifest_sha256"):
        raise RuntimeError("candidate_changed_after_gate")
    candidates = json.loads((V2 / "candidate_skills/candidates.json").read_text(encoding="utf-8"))["candidates"]
    decisions = json.loads((V2 / "candidate_skills/decision.json").read_text(encoding="utf-8"))["decisions"]
    selected_id = next(x["skill_id"] for x in decisions if x["development_gate_passed"])
    candidate = next(x for x in candidates if x["skill_id"] == selected_id)
    validation = read_jsonl(ROOT / "data/self_play/v1/manifests/validation_pool.jsonl")
    tasks = [{"task_id": x["case_id"], "case_text": x["text"]} for x in validation]
    cfg, api = load_config(), V2API(load_config())
    with ThreadPoolExecutor(max_workers=cfg["global_concurrency"]) as pool:
        base = list(pool.map(lambda x: _solve(api, x), tasks))
    with ThreadPoolExecutor(max_workers=cfg["global_concurrency"]) as pool:
        enhanced = list(pool.map(lambda x: _solve(api, x, [candidate]), tasks))
    write_jsonl(V2 / "validation_runs/base_predictions.jsonl", base)
    write_jsonl(V2 / "validation_runs/candidate_predictions.jsonl", enhanced)
    truth = {x["case_id"]: x for x in validation}
    base_metrics, candidate_metrics = _classification(base, truth), _classification(enhanced, truth)
    base_by, candidate_by = {x["task_id"]: x for x in base}, {x["task_id"]: x for x in enhanced}
    improved, regressed, unchanged = [], [], []
    for case_id, target in truth.items():
        b = base_by[case_id].get("binary_label") == target["binary_label"]
        c = candidate_by[case_id].get("binary_label") == target["binary_label"]
        (improved if c and not b else regressed if b and not c else unchanged).append(case_id)
    result = {
        "result_kind": "one_time_model_consensus_silver_validation",
        "candidate_id": selected_id, "candidate_manifest_sha256": frozen_hash,
        "base": base_metrics, "candidate": candidate_metrics,
        "delta_binary_accuracy": round(candidate_metrics["binary_accuracy"] - base_metrics["binary_accuracy"], 4),
        "delta_fraud_f1": round(candidate_metrics["fraud_f1"] - base_metrics["fraud_f1"], 4),
        "delta_normal_false_positives": candidate_metrics["normal_false_positives"] - base_metrics["normal_false_positives"],
        "improved_case_ids": improved, "regressed_case_ids": regressed,
        "unchanged_case_ids": unchanged, "validation_reused_for_tuning": False,
        "decision": "ready_for_human_review" if
            candidate_metrics["fraud_f1"] >= base_metrics["fraud_f1"] - .02
            and candidate_metrics["normal_false_positives"] <= base_metrics["normal_false_positives"] + 1
            else "revise_for_next_round",
    }
    write_json(V2 / "validation_runs/metrics.json", result)
    access.update({"actual_execution_complete": True,
                   "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                   "validation_case_count": len(validation),
                   "candidate_id": selected_id})
    write_json(access_path, access)
    return result


if __name__ == "__main__":
    print(json.dumps(run_validation_once(), ensure_ascii=False, indent=2))
