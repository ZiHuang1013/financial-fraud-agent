from __future__ import annotations

from collections import Counter


def build_failure_clusters(judgments: list[dict]) -> dict:
    failures = [x for x in judgments if not x.get("solver_correct", False)]
    grouped: dict[str, list[str]] = {}
    for row in failures:
        grouped.setdefault(row.get("error_type", "unknown"), []).append(row["task_id"])
    return {
        "total_judgments": len(judgments),
        "confirmed_failure_count": len(failures),
        "error_distribution": dict(Counter(x.get("error_type", "unknown") for x in failures)),
        "clusters": [
            {"cluster_id": f"FC-{i:03d}", "error_type": name, "task_ids": ids}
            for i, (name, ids) in enumerate(sorted(grouped.items()), 1)
        ],
    }


def summarize_calls(calls: list[dict]) -> dict:
    valid = [x for x in calls if x.get("parse_status") == "valid"]
    roles = sorted({x.get("agent_role", "unknown") for x in calls})
    return {
        "api_call_count": len(calls),
        "successful_call_count": len(valid),
        "failed_call_count": len(calls) - len(valid),
        "input_tokens": sum(x.get("input_tokens", 0) for x in calls),
        "output_tokens": sum(x.get("output_tokens", 0) for x in calls),
        "estimated_cost_yuan": round(sum(x.get("estimated_cost", 0) for x in calls), 6),
        "average_latency_ms": round(sum(x.get("latency_ms", 0) for x in calls) / len(calls), 1) if calls else 0,
        "by_role": {role: len([x for x in calls if x.get("agent_role") == role]) for role in roles},
    }
