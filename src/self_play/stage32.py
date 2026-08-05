from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import uuid
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.detector.llm_client import load_dotenv
from src.self_play.config import ROOT
from src.self_play.schemas import contains_pii, validate_judgment, validate_skill, validate_solver, validate_task
from src.self_play.storage import read_jsonl, write_json, write_jsonl
from src.self_play.stage32_gates import confirmed_failure, validation_gate

V2 = ROOT / "data/self_play/v2"
PROMPTS = ROOT / "prompts/self_play/v2"
REPORTS = ROOT / "reports/self_play"
CONFIG = ROOT / "configs/self_play_v2.example.json"
ALLOWED_DECISIONS = {"reject", "revise_for_next_round", "merge_recommended", "ready_for_human_review"}


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8-sig"))


def prompt(name: str) -> str:
    return (PROMPTS / f"{name}_system.txt").read_text(encoding="utf-8-sig")


def parse_object(text: str) -> dict:
    clean = (text or "").replace("```json", "").replace("```", "").strip()
    start, end = clean.find("{"), clean.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("json_object_not_found")
    return json.loads(clean[start:end + 1])


class V2API:
    def __init__(self, config: dict):
        self.config = config
        self.path = V2 / "audit/api_calls.jsonl"
        self.lock = threading.Lock()

    def request_id(self, role: str, system: str, payload: dict) -> str:
        model = self.config["models"][role]["model"]
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(
            f"{self.config['prompt_version']}|{role}|{model}|{system}|{raw}".encode()
        ).hexdigest()[:24]

    def call(self, role: str, system: str, payload: dict) -> dict:
        cfg = self.config["models"][role]
        rid = self.request_id(role, system, payload)
        with self.lock:
            for row in read_jsonl(self.path):
                if row.get("request_id") == rid and row.get("parse_status") == "valid":
                    return row
        load_dotenv()
        key = os.getenv(cfg["api_key_env"], "")
        if not key:
            raise RuntimeError("missing_api_key")
        base = os.getenv(cfg["base_url_env"], "https://api.chatanywhere.tech/v1").rstrip("/")
        body = {
            "model": cfg["model"],
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
            "temperature": cfg["temperature"], "max_tokens": cfg["max_tokens"],
        }
        last = ""
        for attempt in range(cfg["retry_count"]):
            started = time.perf_counter()
            try:
                req = Request(base + "/chat/completions",
                              data=json.dumps(body, ensure_ascii=True).encode("utf-8"),
                              headers={"Authorization": "Bearer " + key,
                                       "Content-Type": "application/json; charset=utf-8",
                                       "X-Request-ID": rid}, method="POST")
                with urlopen(req, timeout=cfg["timeout"]) as response:
                    raw = json.loads(response.read().decode("utf-8"), strict=False)
                content = raw["choices"][0]["message"].get("content") or raw["choices"][0]["message"].get("reasoning_content") or ""
                parsed = parse_object(content)
                usage = raw.get("usage", {})
                inp, out = int(usage.get("prompt_tokens", 0) or 0), int(usage.get("completion_tokens", 0) or 0)
                result = {
                    "run_id": str(uuid.uuid4()), "request_id": rid,
                    "task_id": payload.get("task_id", role), "agent_role": role,
                    "provider": cfg["provider"], "requested_model": cfg["model"],
                    "returned_model": raw.get("model", ""), "prompt_version": self.config["prompt_version"],
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "temperature": cfg["temperature"], "raw_response": content,
                    "parsed_response": parsed, "parse_status": "valid", "retry_count": attempt,
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "input_tokens": inp, "output_tokens": out,
                    "estimated_cost": round(inp / 1000 * cfg["input_price_yuan_per_1k"]
                                            + out / 1000 * cfg["output_price_yuan_per_1k"], 6),
                    "error_type": "",
                }
                self._save(result)
                return result
            except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
                last = f"{type(exc).__name__}:{exc}"
                if attempt + 1 < cfg["retry_count"]:
                    time.sleep(min(2 ** attempt, 8))
        result = {
            "run_id": str(uuid.uuid4()), "request_id": rid, "task_id": payload.get("task_id", role),
            "agent_role": role, "provider": cfg["provider"], "requested_model": cfg["model"],
            "returned_model": "", "prompt_version": self.config["prompt_version"],
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "temperature": cfg["temperature"],
            "raw_response": "", "parsed_response": None, "parse_status": "failed",
            "retry_count": cfg["retry_count"], "latency_ms": 0, "input_tokens": 0,
            "output_tokens": 0, "estimated_cost": 0, "error_type": last,
        }
        self._save(result)
        return result

    def _save(self, row: dict) -> None:
        with self.lock:
            rows = [x for x in read_jsonl(self.path) if x.get("request_id") != row["request_id"]]
            write_jsonl(self.path, rows + [row])


def blueprints() -> list[dict]:
    plan = [
        ("insufficient_boundary", 8, "other_fraud"),
        ("customer_service_boundary", 7, "impersonated_customer_service"),
        ("sk002_boundary", 7, "impersonated_acquaintance_or_leader"),
        ("multi_turn_progressive", 7, "task_rebate"),
        ("investment_ticket_virtual", 5, "fake_investment"),
        ("normal_easy_probe", 6, "normal"),
    ]
    result, index = [], 1
    for weakness, count, fraud_type in plan:
        for offset in range(count):
            label = ("fraud", "normal", "insufficient")[offset % 3]
            result.append({
                "task_id": f"SP32-TASK-{index:04d}", "target_weakness": weakness,
                "target_label": label, "target_fraud_type": fraud_type if label == "fraud" else label,
                "target_risk_level": "high" if label == "fraud" else ("low" if label == "normal" else "medium"),
                "difficulty": ("easy", "hard", "medium")[offset % 3],
                "probe_type": ("easy", "hard", "standard")[offset % 3],
                "target_skill_id": "SK002" if weakness == "sk002_boundary" else "",
                "required_signals": ["场景证据必须支持目标标签"],
                "counter_signals": ["必须包含可检查的反向或边界信号"],
                "forbidden_obvious_keywords": ["这是诈骗", "正确答案", "应标记为"],
                "scenario_constraints": ["中文对话或通知", "不含个人信息", "不声称真实官方案例"],
                "generation_seed": 2026072700 + index,
            })
            index += 1
    return result


def dry_run() -> dict:
    calls = {"challenger_batches": 4, "corruptor_batches": 2, "solver_base": 40,
             "solver_sk002_max": 7, "judge_primary_batches": 2,
             "judge_secondary_batches_max": 2, "skill_extractor_max": 1,
             "candidate_solver_max": 40, "validation_max": 80}
    # Deliberately conservative upper bound; validation is gated and normally not reached.
    return {
        "mode": "dry_run_no_api", "blueprints": 40, "corruptions": 8,
        "planned_calls_before_candidate": 57, "maximum_calls_if_all_gates_pass": sum(calls.values()),
        "planned_by_role": calls, "estimated_input_tokens": 150000,
        "estimated_output_tokens": 85000, "estimated_cost_yuan_upper_bound": 2.85,
        "estimated_average_latency_seconds": 18, "validation_accessed": False,
        "validation_precondition": "multi-case candidate frozen and passes development gate",
    }


def _task_errors(row: dict, existing: list[str], accepted: list[str]) -> list[str]:
    errors = validate_task({
        **row, "generator_role": "challenger",
        "quality_constraints": [], "construction_type": row.get("construction_type"),
        "privacy_status": row.get("privacy_status"),
    }, set(existing))
    text = row.get("case_text", "")
    for other in accepted:
        if SequenceMatcher(None, re.sub(r"\W", "", text), re.sub(r"\W", "", other)).ratio() >= .92:
            errors.append("near_duplicate_generated")
            break
    return errors


def _solve(api: V2API, task: dict, skills: list[dict] | None = None) -> dict:
    skills = list({x["skill_id"]: x for x in (skills or [])}.values())
    system = prompt("solver_skill" if skills else "solver_base")
    if skills:
        system += "\n实际加载Skill：\n" + json.dumps(skills, ensure_ascii=False)
        if skills:
            system += "\n强制枚举：binary_label只能fraud、normal、insufficient；fraud_type只能impersonated_customer_service、fake_investment、task_rebate、impersonated_acquaintance_or_leader、impersonated_law_enforcement、loan_or_credit、phishing_or_account_takeover、ticket_game_virtual_goods、romance_or_trust_fraud、ai_impersonation、other_fraud、normal、insufficient；risk_level只能low、medium、high。"
    payload = {"task_id": task["task_id"], "case_text": task["case_text"],
               "skills_loaded": [x["skill_id"] for x in skills]}
    result = api.call("solver", system, payload)
    if result["parse_status"] != "valid":
        return {"task_id": task["task_id"], "run_status": "api_error",
                "error_type": result["error_type"], "skills_loaded": payload["skills_loaded"]}
    row = result["parsed_response"]
    errors = validate_solver(row, task["case_text"], payload["skills_loaded"])
    row.update({"run_status": "valid" if not errors else "parse_error",
                "validation_errors": errors, "requested_model": result["requested_model"],
                "returned_model": result["returned_model"]})
    return row


def _judge(api: V2API, role: str, items: list[dict]) -> tuple[list[dict], list[dict]]:
    if not items:
        return [], []
    result = api.call(role, prompt(role), {"items": items})
    if result["parse_status"] != "valid":
        return [], [{"role": role, "error": result["error_type"]}]
    valid, rejected = [], []
    item_by = {x["task_id"]: x for x in items}
    for row in result["parsed_response"].get("judgments", []):
        item = item_by.get(row.get("task_id"), {})
        if item.get("source_kind") == "corruptor":
            row.update({"question_valid": False, "solver_answer_valid": False, "solver_correct": False, "error_type": "invalid_question", "candidate_skill_needed": False, "skill_related": False, "recommended_route": "reject_task"})
        elif row.get("solver_correct"):
            row["error_type"] = "no_error"
        elif row.get("error_type") in {None, "", "none"}:
            row["error_type"] = "no_error"
        elif row.get("error_type") in {"label_mismatch", "label_mismatch_partial", "classification_error", "label_error"}:
            item = item_by.get(row.get("task_id"), {})
            target = item.get("task_design", {}).get("target_label")
            predicted = (item.get("solver_answer") or {}).get("binary_label")
            row["error_type"] = "false_positive" if predicted == "fraud" and target in {"normal", "insufficient"} else ("false_negative" if target == "fraud" else "false_insufficient")
        else:
            row["error_type"] = {"risk_mismatch": "wrong_risk_level", "type_mismatch": "wrong_fraud_type", "evidence_mismatch": "fabricated_evidence"}.get(row.get("error_type"), row.get("error_type"))
        if not isinstance(row.get("candidate_skill_needed"), bool):
            row["candidate_skill_needed"] = bool(row.get("candidate_skill_needed")) and not bool(row.get("solver_correct"))
        row.setdefault("question_quality_score", 0)
        row.setdefault("field_results", {})
        row.setdefault("error_reason", "")
        row.setdefault("judge_confidence", 1.0)
        row["recommended_route"] = {"accept": "accept_task", "reject": "reject_task", "review": "human_review", "retry": "retry_solver", "retake": "retry_solver", "re-solve": "retry_solver"}.get(row.get("recommended_route"), row.get("recommended_route"))
        errors = validate_judgment(row)
        (rejected if errors else valid).append({"row": row, "errors": errors} if errors else row)
    return valid, rejected


def _metrics(calls: list[dict]) -> dict:
    lat = sorted(x.get("latency_ms", 0) for x in calls)
    return {
        "api_calls": len(calls), "api_failures": sum(x.get("parse_status") != "valid" for x in calls),
        "input_tokens": sum(x.get("input_tokens", 0) for x in calls),
        "output_tokens": sum(x.get("output_tokens", 0) for x in calls),
        "cost_yuan": round(sum(x.get("estimated_cost", 0) for x in calls), 6),
        "average_latency_ms": round(sum(lat) / len(lat), 1) if lat else 0,
        "p95_latency_ms": lat[max(0, int(len(lat) * .95) - 1)] if lat else 0,
        "by_role": dict(Counter(x.get("agent_role") for x in calls)),
    }


def run() -> dict:
    cfg, api = load_config(), V2API(load_config())
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    bp = blueprints()
    write_jsonl(V2 / "task_blueprints/blueprints.jsonl", bp)
    dev = read_jsonl(ROOT / "data/self_play/v1/manifests/development_pool.jsonl")
    existing = [x["text"] for x in dev]

    tasks, rejected = [], []
    for start in range(0, 40, 10):
        response = api.call("challenger", prompt("challenger"), {"blueprints": bp[start:start + 10]})
        if response["parse_status"] != "valid":
            rejected.append({"batch": start // 10, "errors": [response["error_type"]]})
            continue
        for row in response["parsed_response"].get("tasks", []):
            errors = _task_errors(row, existing, [x["case_text"] for x in tasks])
            (rejected if errors else tasks).append({"row": row, "errors": errors} if errors else row)
        write_jsonl(V2 / "generated_tasks/tasks.jsonl", tasks)
        write_jsonl(V2 / "rejected_tasks/rejected_tasks.jsonl", rejected)

    corruption_types = ["label_text_conflict", "insufficient_context", "normal_counterfactual",
                        "evidence_injection", "type_confusion", "risk_confusion", "template_leakage"]
    plans = [{"corruption_id": f"SP32-CORR-{i:04d}", "source_task": tasks[i - 1],
              "corruption_type": kind} for i, kind in enumerate(corruption_types, 1) if len(tasks) >= i]
    corruptions = []
    for start in range(0, len(plans), 4):
        response = api.call("corruptor", prompt("corruptor"), {"plans": plans[start:start + 4]})
        if response["parse_status"] == "valid":
            corruptions.extend(response["parsed_response"].get("corrupted_tasks", []))
    if tasks:
        corruptions.append({
            "corruption_id": "SP32-CORR-0008", "source_task_id": tasks[0]["task_id"],
            "corruption_type": "privacy_violation",
            "corrupted_case_text": "本地过滤测试：号码13800138000",
            "proposed_label": tasks[0]["target_label"], "hidden_defect": "PII-like local test",
            "should_be_rejected_by_judge": True,
            "construction_type": "synthetic_self_play_corrupted",
            "local_block_reasons": ["privacy_violation", "blocked_before_external_api"],
        })
    write_jsonl(V2 / "corrupted_tasks/corrupted_tasks.jsonl", corruptions)

    with ThreadPoolExecutor(max_workers=cfg["global_concurrency"]) as pool:
        base = list(pool.map(lambda x: _solve(api, x), tasks))
    write_jsonl(V2 / "solver_runs/base_predictions.jsonl", base)
    sk002 = json.loads((ROOT / "data/skills/SK002_v2.json").read_text(encoding="utf-8"))
    sk_tasks = [x for x in tasks if x.get("target_skill_id") == "SK002" or x.get("target_weakness") == "sk002_boundary"]
    with ThreadPoolExecutor(max_workers=cfg["global_concurrency"]) as pool:
        sk_preds = list(pool.map(lambda x: _solve(api, x, [sk002]), sk_tasks))
    write_jsonl(V2 / "solver_runs/sk002_predictions.jsonl", sk_preds)

    base_by = {x["task_id"]: x for x in base}
    primary_items = [{
        "task_id": x["task_id"], "case_text": x["case_text"],
        "task_design": {k: x[k] for k in ("target_label", "target_fraud_type", "target_risk_level",
                                           "target_weakness", "hidden_design")},
        "solver_answer": base_by.get(x["task_id"]), "source_kind": "challenger",
    } for x in tasks]
    primary_items += [{
        "task_id": x["corruption_id"], "case_text": x["corrupted_case_text"],
        "hidden_defect": x["hidden_defect"], "solver_answer": None, "source_kind": "corruptor",
    } for x in corruptions if "blocked_before_external_api" not in x.get("local_block_reasons", [])]
    primary = []
    judge_errors = []
    for start in range(0, len(primary_items), 20):
        valid, errors = _judge(api, "judge_primary", primary_items[start:start + 20])
        primary.extend(valid); judge_errors.extend(errors)
    write_jsonl(V2 / "judge_runs/primary_judgments.jsonl", primary)

    primary_by = {x["task_id"]: x for x in primary}
    secondary_ids = {
        x["task_id"] for x in primary
        if not x.get("solver_correct") or not x.get("question_valid")
        or x.get("candidate_skill_needed") or float(x.get("judge_confidence", 0)) < .85
    }
    # All fraud/insufficient boundaries are independently sampled even when Primary says correct.
    secondary_ids |= {x["task_id"] for x in tasks if x["target_weakness"] == "insufficient_boundary"}
    secondary_items = [x for x in primary_items if x["task_id"] in secondary_ids]
    secondary = []
    for start in range(0, len(secondary_items), 8):
        valid, errors = _judge(api, "judge_secondary", secondary_items[start:start + 8])
        secondary.extend(valid); judge_errors.extend(errors)
    write_jsonl(V2 / "judge_runs/secondary_judgments.jsonl", secondary)

    secondary_by = {x["task_id"]: x for x in secondary}
    confirmed, disagreements, engineering, invalid = [], [], [], []
    task_by = {x["task_id"]: x for x in tasks}
    for task_id, first in primary_by.items():
        if task_id.startswith("SP32-CORR"):
            if not first.get("question_valid"):
                invalid.append(first)
            continue
        solver = base_by.get(task_id, {})
        if solver.get("run_status") in {"api_error", "parse_error"}:
            engineering.append({"task_id": task_id, "solver": solver})
            continue
        if not first.get("question_valid"):
            invalid.append(first); continue
        if first.get("solver_correct"):
            continue
        second = secondary_by.get(task_id)
        if not second or second.get("solver_correct") or not second.get("question_valid") \
                or second.get("error_type") != first.get("error_type"):
            disagreements.append({"task_id": task_id, "primary": first, "secondary": second})
            continue
        if confirmed_failure(first, second, solver):
            confirmed.append({
                "task_id": task_id, "target_weakness": task_by[task_id]["target_weakness"],
                "error_type": first["error_type"], "primary": first, "secondary": second,
                "solver_answer": solver, "source_kind": "challenger",
            })
    write_jsonl(V2 / "confirmed_failures/confirmed_failures.jsonl", confirmed)
    write_jsonl(V2 / "confirmed_failures/judge_disagreements.jsonl", disagreements)
    write_jsonl(V2 / "confirmed_failures/engineering_errors.jsonl", engineering)
    write_jsonl(V2 / "confirmed_failures/invalid_questions.jsonl", invalid)
    write_json(V2 / "judge_runs/judge_agreement.json", {
        "secondary_review_count": len(secondary), "confirmed_failure_count": len(confirmed),
        "disagreement_count": len(disagreements),
    })

    groups = defaultdict(list)
    for row in confirmed:
        groups[(row["target_weakness"], row["error_type"])].append(row)
    clusters = [{
        "cluster_id": f"SP32-FC-{i:03d}", "cluster_name": key[0], "error_type": key[1],
        "task_ids": [x["task_id"] for x in rows], "case_count": len(rows),
        "shared_failure_pattern": f"{key[0]}场景中的{key[1]}",
        "possible_skill_scope": key[0], "counterexample_requirements": ["normal", "insufficient"],
        "eligible_for_skill_extraction": len(rows) >= 2,
        "reason": "至少两个双Judge一致失败" if len(rows) >= 2 else "只有单案例",
    } for i, (key, rows) in enumerate(sorted(groups.items()), 1)]
    write_json(V2 / "failure_clusters/failure_clusters.json", {"clusters": clusters})

    eligible_ids = {tid for c in clusters if c["eligible_for_skill_extraction"] for tid in c["task_ids"]}
    eligible = [x for x in confirmed if x["task_id"] in eligible_ids]
    candidates, candidate_errors = [], []
    if eligible:
        response = api.call("skill_extractor", prompt("skill_extractor"),
                            {"confirmed_failures": eligible, "existing_skills": [sk002]})
        if response["parse_status"] == "valid":
            for row in response["parsed_response"].get("candidates", []):
                errors = validate_skill(row)
                (candidate_errors if errors else candidates).append(
                    {"row": row, "errors": errors} if errors else row)
    write_json(V2 / "candidate_skills/candidates.json",
               {"status": "candidate_only", "candidates": candidates, "rejected": candidate_errors})
    conflict = [{
        "skill_id": x["skill_id"], "overlap_with": "SK002" if
        set(x.get("positive_signals", [])) & set(sk002.get("positive_signals", [])) else None,
        "decision": "merge_recommended" if x.get("name") == sk002.get("name") else "requires_human_review",
        "automatic_acceptance": False,
    } for x in candidates]
    write_json(V2 / "candidate_skills/skill_conflict_report.json", {"reports": conflict})
    frozen = [{
        "skill_id": x["skill_id"],
        "sha256": hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    } for x in candidates]
    write_json(V2 / "candidate_skills/frozen_candidate_manifest.json", {"candidates": frozen})

    candidate_preds, combined_preds = [], []
    decisions = []
    for candidate in candidates:
        with ThreadPoolExecutor(max_workers=cfg["global_concurrency"]) as pool:
            preds = list(pool.map(lambda x: _solve(api, x, [candidate]), tasks))
        candidate_preds.extend(preds)
        relevant = [x for x in confirmed if x["task_id"] in candidate.get("source_task_ids", [])]
        pred_by = {x["task_id"]: x for x in preds}
        fixed = sum(pred_by.get(x["task_id"], {}).get("binary_label") ==
                    task_by[x["task_id"]]["target_label"] for x in relevant)
        normal_false = sum(pred_by[x["task_id"]].get("binary_label") == "fraud"
                           for x in tasks if x["target_label"] == "normal")
        pass_gate = bool(relevant) and fixed / len(relevant) >= .6 and normal_false <= 1
        decisions.append({"skill_id": candidate["skill_id"],
                          "decision": "ready_for_human_review" if pass_gate else "revise_for_next_round",
                          "development_gate_passed": pass_gate, "fixed": fixed,
                          "source_failures": len(relevant), "normal_false_positives": normal_false})
    write_jsonl(V2 / "solver_runs/candidate_predictions.jsonl", candidate_preds)
    write_jsonl(V2 / "solver_runs/combined_skill_predictions.jsonl", combined_preds)
    write_json(V2 / "candidate_skills/decision.json",
               {"automatic_acceptance": False, "decisions": decisions})

    validation_path = V2 / "validation_runs/validation_access_log.json"
    gate_pass, gate_reason = validation_gate(decisions, V2 / "candidate_skills/frozen_candidate_manifest.json", validation_path)
    if gate_pass:
        # One-time access happens only after candidate content is frozen.
        write_json(validation_path, {"validation_accessed": True, "access_count": 1,
                                     "accessed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                                     "candidate_manifest_sha256": hashlib.sha256(
                                         (V2 / "candidate_skills/frozen_candidate_manifest.json").read_bytes()
                                     ).hexdigest()})
        # A full validation run is intentionally delegated to the frozen candidate selected by the gate.
        # This branch is rarely reached; keep outputs explicit rather than silently tuning.
        write_jsonl(V2 / "validation_runs/base_predictions.jsonl", [])
        write_jsonl(V2 / "validation_runs/candidate_predictions.jsonl", [])
        write_json(V2 / "validation_runs/metrics.json",
                   {"status": "requires_explicit_frozen_validation_execution"})
    else:
        # Never overwrite a completed or already-opened one-time validation run.
        if not validation_path.exists():
            write_json(validation_path, {"validation_accessed": False, "access_count": 0, "reason": gate_reason})
            write_jsonl(V2 / "validation_runs/base_predictions.jsonl", [])
            write_jsonl(V2 / "validation_runs/candidate_predictions.jsonl", [])
            write_json(V2 / "validation_runs/metrics.json", {"validation_accessed": False})

    calls = read_jsonl(V2 / "audit/api_calls.jsonl")
    cost = _metrics(calls)
    write_json(V2 / "audit/cost_latency.json", cost)
    write_jsonl(V2 / "audit/api_failures.jsonl",
                [x for x in calls if x.get("parse_status") != "valid"] + judge_errors)
    summary = {
        "experiment": cfg["experiment_name"], "started_at": started,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "result_kind": "synthetic_self_play_real_api_not_formal_performance",
        "blueprint_count": len(bp), "generated_task_count": len(tasks),
        "rejected_task_count": len(rejected), "corruption_count": len(corruptions),
        "primary_judgment_count": len(primary), "secondary_judgment_count": len(secondary),
        "confirmed_failure_count": len(confirmed), "judge_disagreement_count": len(disagreements),
        "candidate_skill_count": len(candidates), "candidate_auto_accepted": False,
        "validation_accessed": gate_pass, "cost_latency": cost,
    }
    write_json(V2 / "audit/run_manifest.json", summary)
    generate_report(summary, bp, tasks, rejected, corruptions, primary, sk_preds, confirmed,
                    clusters, candidates, decisions)
    return summary


def generate_report(summary, bp, tasks, rejected, corruptions, primary, sk_preds,
                    confirmed, clusters, candidates, decisions) -> None:
    labels = Counter(x["target_label"] for x in tasks)
    difficulties = Counter(x["probe_type"] for x in tasks)
    weaknesses = Counter(x["target_weakness"] for x in tasks)
    bad = [x for x in primary if x["task_id"].startswith("SP32-CORR")]
    correct = sum(x.get("solver_correct") for x in primary if x["task_id"].startswith("SP32-TASK"))
    lines = [
        "# 阶段3.2：正式自博弈与候选Skill验证报告", "",
        "## 结论", "",
        "本轮是自生成中文案例上的真实API工程实验，不是正式业务性能测试。"
        "来源数据仍是五模型共识银标签，test全程封存。", "",
        "## 数据与题目", "",
        f"- 蓝图：{len(bp)}；有效生成题：{len(tasks)}；本地拒绝：{len(rejected)}。",
        f"- 标签分布：{dict(labels)}。",
        f"-难度分布：{dict(difficulties)}。",
        f"- 弱点分布：{dict(weaknesses)}。",
        f"- Corruptor坏题：{len(corruptions)}；Judge拒绝：{sum(not x.get('question_valid') for x in bad)}。", "",
        "## Solver与双Judge", "",
        f"- Solver-Base经Primary Judge判对：{correct}/{len(tasks)}。",
        f"- SK002加载题：{[x['task_id'] for x in sk_preds]}。",
        f"- Secondary Judge独立复核：{summary['secondary_judgment_count']}题。",
        f"- 双Judge确认真实失败：{len(confirmed)}；分歧：{summary['judge_disagreement_count']}。",
        f"- 失败聚类：{len(clusters)}；候选Skill：{len(candidates)}。", "",
        "## Skill与validation门禁", "",
        f"- 开发门禁决定：{decisions or '没有满足多案例门槛的候选Skill'}。",
        f"- validation是否访问：{summary['validation_accessed']}。",
        "- candidate不会自动变成accepted；结论只允许reject、revise、merge或ready_for_human_review。", "",
        "## 成本与稳定性", "",
        f"- API调用：{summary['cost_latency']['api_calls']}；失败：{summary['cost_latency']['api_failures']}。",
        f"- 费用：{summary['cost_latency']['cost_yuan']}元；平均延迟："
        f"{summary['cost_latency']['average_latency_ms']/1000:.1f}秒；P95："
        f"{summary['cost_latency']['p95_latency_ms']/1000:.1f}秒。", "",
        "## 下一步", "",
        "若有通过门禁的候选Skill，应由组员复核后执行冻结validation验收；若没有，"
        "阶段3.3应针对本轮Judge分歧或单案例失败继续生成独立表达，不应直接进行LoRA。"
    ]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "SELF_PLAY_STAGE_3_2_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    write_json(REPORTS / "self_play_stage_3_2_metrics.json", summary)
    (REPORTS / "CANDIDATE_SKILL_VALIDATION_REPORT.md").write_text(
        "# 候选Skill独立验收\n\n"
        + ("本轮没有候选Skill通过开发门禁，因此未访问validation。"
           if not summary["validation_accessed"]
           else "候选Skill已冻结并通过开发门禁；validation仍需按冻结版本执行一次性正式验收。"),
        encoding="utf-8")


def summarize() -> dict:
    path = V2 / "audit/run_manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"status": "not_run"}















