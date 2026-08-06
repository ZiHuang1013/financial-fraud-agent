from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .config import ROOT
from .storage import read_jsonl

REVIEW = ROOT / "data/review/stage_3_5_1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preflight() -> dict:
    manifest_path = REVIEW / "frozen_manifest.json"
    errors = []
    if not manifest_path.exists():
        manifest = {}; errors.append("missing_frozen_manifest")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "frozen": errors.append("human_review_not_frozen")
    status_path = REVIEW / "human_review_status.json"
    status = json.loads(status_path.read_text(encoding="utf-8")) if status_path.exists() else {}
    if status.get("reviewer_a_completed") != 12: errors.append("reviewer_a_incomplete")
    if status.get("reviewer_b_completed") != 12: errors.append("reviewer_b_incomplete")
    if status.get("unresolved_disputes"): errors.append("unresolved_human_disputes")
    confirmed_path = REVIEW / "human_confirmed_errors.jsonl"
    confirmed = read_jsonl(confirmed_path) if confirmed_path.exists() else []
    if not confirmed: errors.append("no_human_confirmed_errors")
    hashes = manifest.get("file_sha256", {})
    if manifest.get("status") == "frozen":
        expected = hashes.get("human_confirmed_errors.jsonl")
        if not expected or expected != sha(confirmed_path): errors.append("confirmed_hash_mismatch")
    return {"gate_passed": not errors, "status": "ready" if not errors else "blocked_by_human_review",
            "errors": errors, "human_confirmed_error_count": len(confirmed),
            "reviewer_a_completed": status.get("reviewer_a_completed", 0),
            "reviewer_b_completed": status.get("reviewer_b_completed", 0),
            "external_api_calls_allowed": not errors,
            "input_hashes": {p.name: sha(p) for p in (manifest_path, status_path, confirmed_path) if p.exists()},
            "formal_test_read": False, "old_validation_run": False, "old_holdout_read": False}


def require_ready() -> dict:
    result = preflight()
    if not result["gate_passed"]: raise RuntimeError("stage36_gate_blocked:" + "|".join(result["errors"]))
    return result
