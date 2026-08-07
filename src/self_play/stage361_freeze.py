from __future__ import annotations

import hashlib, json
from datetime import datetime
from pathlib import Path

from .storage import write_json

def sha(p:Path):return hashlib.sha256(p.read_bytes()).hexdigest()

def freeze(out:Path,requested:list[str],returned:list[str],counts:dict):
    distinct=len(returned)==5 and len(set(returned))==5;high=out/"high_confidence_consensus_errors.jsonl";status="five_model_consensus_frozen" if distinct and counts.get("high",0)>0 else "partially_completed_not_frozen"
    files={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name not in {"frozen_manifest.json","run_manifest.json"}}
    manifest={"status":status,"review_basis":"five_distinct_llm_majority_vote","human_review_completed":False,"five_distinct_models":distinct,"requested_models":requested,"returned_models":returned,"input_case_count":12,"high_confidence_error_count":counts.get("high",0),"majority_error_count":counts.get("majority",0),"rejected_count":counts.get("rejected",0),"disputed_count":counts.get("disputed",0),"file_sha256":files,"allowed_usage":["error_analysis","skill_discovery","candidate_skill_development"],"forbidden_usage":["formal_test","independent_holdout","expert_label_claim","human_review_claim","deployment_claim"],"frozen_at":datetime.now().astimezone().isoformat() if status.startswith("five_model") else ""};write_json(out/"frozen_manifest.json",manifest);return manifest
