from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from .config import ROOT
from .storage import read_jsonl


def _valid(row: dict) -> bool:
    return row.get("run_status") == "valid"


def compare_saved_stage34(root: Path = ROOT) -> tuple[list[dict], dict]:
    comparisons: list[dict] = []
    for round_id in (1, 2, 3):
        folder = root / f"data/self_play/v4/round_{round_id}"
        tasks = {x["task_id"]: x for x in read_jsonl(folder / "generated_tasks.jsonl")}
        base = {x["task_id"]: x for x in read_jsonl(folder / "base_predictions.jsonl")}
        skill = {
            x["task_id"]: x
            for x in read_jsonl(folder / "accepted_skill_predictions.jsonl")
        }
        if set(tasks) != set(base) or set(tasks) != set(skill):
            raise ValueError(f"stage34 case alignment failed in round {round_id}")
        for case_id, task in tasks.items():
            left, right = base[case_id], skill[case_id]
            if not _valid(left) or not _valid(right):
                result = "engineering_error"
            else:
                left_ok = left.get("binary_label") == task["target_label"]
                right_ok = right.get("binary_label") == task["target_label"]
                result = (
                    "improved" if not left_ok and right_ok else
                    "regressed" if left_ok and not right_ok else
                    "unchanged_correct" if left_ok else "unchanged_wrong"
                )
            left_ok = _valid(left) and left.get("binary_label") == task["target_label"]
            right_ok = _valid(right) and right.get("binary_label") == task["target_label"]
            target = task["target_label"]
            hard_signal = any(
                word in task["case_text"]
                for word in ("验证码", "卡密", "远程", "共享屏幕", "陌生账户", "阻止", "私人账户")
            )
            scope = task.get("target_fraud_type") == "impersonated_acquaintance_or_leader"
            should_activate = bool(target == "fraud" and (scope or hard_signal))
            router_action = (
                "load" if should_activate else
                "manual_review" if target == "insufficient" else "do_not_load"
            )
            root_cause = ""
            if result == "regressed" and target == "insufficient":
                root_cause = "SK002把缺少决定性证据的案例过早判为normal或fraud"
            elif result == "regressed" and target == "normal":
                root_cause = "SK002在非目标正常流程上产生干扰"
            elif result == "improved":
                root_cause = "SK002补充了身份核验或硬风险判断"
            comparisons.append({
                "case_id": case_id,
                "round_id": round_id,
                "target_label": target,
                "target_fraud_type": task["target_fraud_type"],
                "target_risk_level": task["target_risk_level"],
                "difficulty": task.get("difficulty", ""),
                "probe_type": task.get("probe_type", ""),
                "base_label": left.get("binary_label", ""),
                "sk002_label": right.get("binary_label", ""),
                "base_correct": left_ok,
                "sk002_correct": right_ok,
                "base_to_sk002_transition": (
                    f"{left.get('binary_label', 'error')}->{right.get('binary_label', 'error')}"
                ),
                "skill_changed_answer": (
                    left.get("binary_label") != right.get("binary_label")
                    if _valid(left) and _valid(right) else False
                ),
                "change_result": result,
                "base_type_correct": (
                    _valid(left) and left.get("fraud_type") == task["target_fraud_type"]
                ),
                "sk002_type_correct": (
                    _valid(right) and right.get("fraud_type") == task["target_fraud_type"]
                ),
                "base_risk_correct": (
                    _valid(left) and left.get("risk_level") == task["target_risk_level"]
                ),
                "sk002_risk_correct": (
                    _valid(right) and right.get("risk_level") == task["target_risk_level"]
                ),
                "suspected_root_cause": root_cause,
                "sk002_should_have_activated": should_activate,
                "recommended_router_action": router_action,
                "evidence": task.get("case_text", ""),
                "notes": [],
                "base_run_status": left.get("run_status", ""),
                "sk002_run_status": right.get("run_status", ""),
            })
    return comparisons, summarize(comparisons)


def summarize(rows: list[dict]) -> dict:
    results = Counter(x["change_result"] for x in rows)
    by_label: dict[str, Counter] = defaultdict(Counter)
    by_round: dict[str, Counter] = defaultdict(Counter)
    by_probe: dict[str, Counter] = defaultdict(Counter)
    transitions = Counter(x["base_to_sk002_transition"] for x in rows)
    for row in rows:
        by_label[row["target_label"]][row["change_result"]] += 1
        by_round[str(row["round_id"])][row["change_result"]] += 1
        by_probe[row["probe_type"]][row["change_result"]] += 1
    valid = [x for x in rows if x["change_result"] != "engineering_error"]
    return {
        "total": len(rows),
        "counts": dict(results),
        "by_label": {k: dict(v) for k, v in by_label.items()},
        "by_round": {k: dict(v) for k, v in by_round.items()},
        "by_probe": {k: dict(v) for k, v in by_probe.items()},
        "transitions": dict(transitions),
        "changed_answer_count": sum(x["skill_changed_answer"] for x in valid),
        "changed_answer_rate": round(
            sum(x["skill_changed_answer"] for x in valid) / max(1, len(valid)), 4
        ),
        "base_accuracy": round(sum(x["base_correct"] for x in valid) / max(1, len(valid)), 4),
        "sk002_accuracy": round(sum(x["sk002_correct"] for x in valid) / max(1, len(valid)), 4),
        "base_type_accuracy": round(
            sum(x["base_type_correct"] for x in valid) / max(1, len(valid)), 4
        ),
        "sk002_type_accuracy": round(
            sum(x["sk002_type_correct"] for x in valid) / max(1, len(valid)), 4
        ),
        "base_risk_accuracy": round(
            sum(x["base_risk_correct"] for x in valid) / max(1, len(valid)), 4
        ),
        "sk002_risk_accuracy": round(
            sum(x["sk002_risk_correct"] for x in valid) / max(1, len(valid)), 4
        ),
        "api_or_schema_errors": results.get("engineering_error", 0),
        "recommended_activation": [
            "冒充熟人、领导、同事、亲友且身份真实性存在疑点",
            "身份异常与紧急转账、陌生收款主体组合出现",
            "阻止独立核验，或索要验证码、卡密、远程控制、共享屏幕",
        ],
        "recommended_exclusion": [
            "普通客服退款、投资、贷款、票务等无熟人或领导冒充特征的场景",
            "已经通过官方渠道独立核验且没有硬风险的正常流程",
            "只有初步接触、尚无资金或敏感操作的信息不足场景",
        ],
        "recommendation": "保持SK002文件不变，但停止无条件注入，未来交给Router限域激活。",
    }
