from __future__ import annotations

import json
import time
from pathlib import Path

from .api import AgentAPI
from .challenger import generate
from .config import DATA_ROOT, REPORT_ROOT, ROOT, load_config
from .corruptor import corrupt
from .data_freeze import freeze_data
from .judge import judge_batch
from .metrics import build_failure_clusters, summarize_calls
from .skill_extractor import extract
from .solver import solve
from .storage import read_jsonl, write_json, write_jsonl


def task_specifications() -> list[dict]:
    rows = [
        ("fraud", "impersonated_acquaintance_or_leader", "high", "easy"),
        ("fraud", "impersonated_acquaintance_or_leader", "high", "hard"),
        ("fraud", "impersonated_customer_service", "high", "easy"),
        ("fraud", "impersonated_customer_service", "high", "hard"),
        ("fraud", "fake_investment", "high", "easy"),
        ("fraud", "ticket_game_virtual_goods", "medium", "hard"),
        ("normal", "normal", "low", "easy"),
        ("normal", "normal", "low", "hard"),
        ("insufficient", "insufficient", "medium", "easy"),
        ("insufficient", "insufficient", "medium", "hard"),
    ]
    return [
        {
            "task_id": f"SP-TASK-{i:04d}", "target_label": label,
            "target_fraud_type": fraud_type, "target_risk_level": risk,
            "difficulty": difficulty, "probe_type": difficulty,
            "requirement": "短篇中文对话或消息；证据与目标标签一致；不含真实个人信息",
        }
        for i, (label, fraud_type, risk, difficulty) in enumerate(rows, 1)
    ]


def corruption_plans(tasks: list[dict]) -> list[dict]:
    kinds = ["label_text_conflict", "insufficient_context", "evidence_injection",
             "template_leakage"]
    return [
        {
            "corruption_id": f"SP-CORR-{i:04d}", "source_task": tasks[i - 1],
            "corruption_type": kind,
            "requirement": "只做指定破坏；输出必须标记为应被Judge拒绝",
        }
        for i, kind in enumerate(kinds, 1)
    ]


def dry_run_plan(config: dict) -> dict:
    calls = {"challenger": 1, "corruptor": 1, "solver_base": 10,
             "solver_sk002": 2, "judge": 1, "skill_extractor_max": 1}
    tokens = {
        "challenger": (1800, 4000), "corruptor": (3000, 2500),
        "solver": (9000, 7000), "judge": (15000, 4500),
        "skill_extractor": (6000, 3000),
    }
    cost = 0.0
    for role, (input_tokens, output_tokens) in tokens.items():
        cfg = config["models"][role]
        cost += input_tokens / 1000 * cfg["input_price_yuan_per_1k"]
        cost += output_tokens / 1000 * cfg["output_price_yuan_per_1k"]
    return {
        "mode": "dry_run_no_api", "task_count": 10, "corruption_count": 5,
        "planned_calls": calls, "maximum_calls": sum(calls.values()),
        "rough_token_estimate": {
            "input": sum(x[0] for x in tokens.values()),
            "output": sum(x[1] for x in tokens.values()),
        },
        "rough_cost_upper_estimate_yuan": round(cost, 4),
        "data_policy": "development may guide generation; validation sealed; test IDs only",
        "candidate_policy": "candidate only; never auto-accepted",
    }


def _load_skill() -> dict:
    return json.loads((ROOT / "data" / "skills" / "SK002_v2.json").read_text(encoding="utf-8"))


def _skill_conflicts(candidates: list[dict], existing: list[dict]) -> dict:
    existing_names = {x.get("name", "") for x in existing}
    reports = []
    for candidate in candidates:
        reports.append({
            "skill_id": candidate.get("skill_id"),
            "status": "requires_human_review",
            "same_name_as_existing": candidate.get("name") in existing_names,
            "potential_overlap_with": [
                x.get("skill_id") for x in existing
                if set(candidate.get("applicable_when", [])) & set(x.get("applicable_when", []))
            ],
            "automatic_acceptance": False,
        })
    return {"candidate_count": len(candidates), "reports": reports}


def write_report(summary: dict, clusters: dict) -> None:
    REPORT_ROOT.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 阶段 3.0–3.1：多 Agent 自博弈与 Skill 提取 MVP", "",
        "## 本轮性质", "",
        "本报告只记录实际保存的运行结果。候选 Skill 不会自动进入正式技能库。", "",
        "## 运行摘要", "",
    ]
    for key, value in summary.items():
        if key not in {"freeze_summary", "cost_latency"}:
            lines.append(f"- {key}: {value}")
    lines += [
        "", "## 失败聚类", "", "```json",
        json.dumps(clusters, ensure_ascii=False, indent=2), "```", "",
        "## 数据隔离", "",
        "- development 仅用于构题参考与去重。",
        "- validation 保持封存，本轮不用于构题、求解、裁判或 Skill 提取。",
        "- test 只保存 ID 和哈希，不复制正文。",
    ]
    (REPORT_ROOT / "SELF_PLAY_MVP_V1_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def run(config_path: Path | None = None, resume: bool = True) -> dict:
    config = load_config(config_path) if config_path else load_config()
    freeze_summary = freeze_data()
    api = AgentAPI(config, config["prompt_version"])
    existing = {x["text"] for x in read_jsonl(DATA_ROOT / "manifests" / "development_pool.jsonl")}
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    errors: list[dict] = []

    tasks, rejected = generate(api, task_specifications(), existing)
    errors.extend(rejected)
    write_jsonl(DATA_ROOT / "generated_tasks" / "tasks.jsonl", tasks)

    corruptions, blocked = corrupt(api, corruption_plans(tasks)) if len(tasks) >= 4 else ([], [])
    if tasks:
        blocked.append({
            "row": {
                "corruption_id": "SP-CORR-0005", "source_task_id": tasks[0]["task_id"],
                "corruption_type": "privacy_violation",
                "corrupted_case_text": "本地过滤器测试：联系号码13800138000。",
                "proposed_label": tasks[0]["target_label"],
                "hidden_defect": "包含格式类似真实手机号的信息，仅供本地过滤规则测试",
                "should_be_rejected_by_judge": True,
                "construction_type": "synthetic_self_play_corrupted",
            },
            "errors": ["privacy_violation", "blocked_before_external_api"],
        })
    errors.extend(blocked)
    stored_corruptions = corruptions + [
        dict(x["row"], local_block_reasons=x["errors"]) for x in blocked if x.get("row")
    ]
    write_jsonl(DATA_ROOT / "corrupted_tasks" / "corrupted_tasks.jsonl", stored_corruptions)

    base_predictions = [solve(api, task) for task in tasks]
    write_jsonl(DATA_ROOT / "solver_runs" / "base_predictions.jsonl", base_predictions)
    sk002 = _load_skill()
    target_tasks = [x for x in tasks if x["target_fraud_type"] == "impersonated_acquaintance_or_leader"]
    sk_predictions = [solve(api, task, [sk002]) for task in target_tasks]
    write_jsonl(DATA_ROOT / "solver_runs" / "sk002_predictions.jsonl", sk_predictions)

    base_by_id = {x["task_id"]: x for x in base_predictions}
    judge_items = [
        {
            "task_id": task["task_id"], "case_text": task["case_text"],
            "task_design": {"target_label": task["target_label"],
                            "target_fraud_type": task["target_fraud_type"],
                            "target_risk_level": task["target_risk_level"],
                            "hidden_design": task["hidden_design"]},
            "solver_answer": base_by_id.get(task["task_id"]),
            "local_quality_check": "passed",
        }
        for task in tasks
    ]
    judge_items += [
        {
            "task_id": row["corruption_id"], "case_text": row["corrupted_case_text"],
            "hidden_defect": row["hidden_defect"], "solver_answer": None,
            "local_quality_check": "corrupted_candidate_must_be_reviewed",
        }
        for row in corruptions
    ]
    judgments, judge_rejected = judge_batch(api, judge_items) if judge_items else ([], [])
    errors.extend(judge_rejected)
    write_jsonl(DATA_ROOT / "judge_runs" / "judgments.jsonl", judgments)

    clusters = build_failure_clusters(judgments)
    write_json(DATA_ROOT / "failure_clusters" / "failure_clusters.json", clusters)
    candidates, skill_rejected = extract(api, judgments, [sk002])
    errors.extend(skill_rejected)
    write_json(DATA_ROOT / "candidate_skills" / "candidates.json",
               {"status": "candidate_only", "automatic_acceptance": False, "candidates": candidates})
    write_json(DATA_ROOT / "candidate_skills" / "skill_conflict_report.json",
               _skill_conflicts(candidates, [sk002]))
    write_jsonl(DATA_ROOT / "audit" / "api_failures.jsonl", errors)

    calls = read_jsonl(DATA_ROOT / "audit" / "api_calls.jsonl")
    cost_latency = summarize_calls(calls)
    write_json(DATA_ROOT / "audit" / "cost_latency.json", cost_latency)
    summary = {
        "experiment": config["experiment_name"], "started_at": started,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "mode": "real_api", "resume_enabled": resume, "freeze_summary": freeze_summary,
        "generated_task_count": len(tasks), "corruption_count": len(corruptions),
        "locally_blocked_corruption_count": len(blocked),
        "base_solver_count": len(base_predictions), "sk002_solver_count": len(sk_predictions),
        "judgment_count": len(judgments), "candidate_skill_count": len(candidates),
        "candidate_skills_auto_accepted": False, "cost_latency": cost_latency,
    }
    write_json(DATA_ROOT / "audit" / "run_manifest.json", summary)
    write_report(summary, clusters)
    write_json(REPORT_ROOT / 'self_play_mvp_v1_metrics.json',
               {'summary': summary, 'failure_clusters': clusters})
    return summary







