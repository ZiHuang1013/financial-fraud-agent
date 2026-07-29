from __future__ import annotations

import json

from .stage32 import load_config
from .stage34 import (
    ACCEPTED_SKILL, REPORT, V4, Stage34API, _batch_solve, make_reports,
    metrics, paired,
)
from .storage import read_jsonl, write_json, write_jsonl


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def conflict_tasks() -> list[dict]:
    cases = [
        ("客服自称来自银行，但要求共享屏幕并读取短信验证码。", "fraud", "impersonated_customer_service", "high"),
        ("退款页面看似正规，却要求把钱转到个人账户完成验证。", "fraud", "impersonated_customer_service", "high"),
        ("熟人已视频核验，但随后要求购买购物卡并发送卡密给第三人。", "fraud", "impersonated_acquaintance_or_leader", "high"),
        ("贷款网站显示备案信息，却要求先支付解冻金到私人账户。", "fraud", "loan_or_credit", "high"),
        ("银行App内办理续存，用户又拨打官网电话确认，未提供验证码。", "normal", "normal", "low"),
        ("公司付款金额很大，但合同、OA、财务复核和收款主体均一致。", "normal", "normal", "low"),
        ("亲友借款已当面确认，实名账户一致，未要求绕过正常核验。", "normal", "normal", "low"),
        ("平台退款涉及银行卡尾号核验，但没有索取完整卡号、密码或验证码。", "normal", "normal", "low"),
        ("陌生人自称客服后通话中断，尚未提出操作或付款要求。", "insufficient", "insufficient", "medium"),
        ("同事说稍后发报销材料，目前没有账户、金额或审批信息。", "insufficient", "insufficient", "medium"),
        ("收到贷款宣传，但无法确认机构，也没有链接、收费或敏感操作。", "insufficient", "insufficient", "medium"),
        ("群里提到投资机会，但没有产品、收益承诺、下载或转账要求。", "insufficient", "insufficient", "medium"),
    ]
    return [{
        "task_id": f"SP34-CF-C006-{i:03d}",
        "case_id": f"SP34-CF-C006-{i:03d}",
        "round_id": 5,
        "case_text": text,
        "text": text,
        "target_label": label,
        "target_fraud_type": fraud_type,
        "target_risk_level": risk,
        "construction_type": "post_holdout_conflict_probe",
        "label_hidden_from_solver": True,
    } for i, (text, label, fraud_type, risk) in enumerate(cases, 1)]


def run() -> dict:
    pool = read_json(V4 / "candidate_pool/candidates.json")
    candidate = next(
        x for x in pool["candidates"]
        if x["skill_id"] == "CAND-SK-006" and x.get("holdout_gate_passed")
    )
    sk002 = read_json(ACCEPTED_SKILL)
    tasks = conflict_tasks()
    api = Stage34API(load_config())
    candidate_only = _batch_solve(api, tasks, [candidate])
    combined = _batch_solve(api, tasks, [sk002, candidate])
    write_jsonl(V4 / "conflicts/conflict_probe_tasks.jsonl", tasks)
    write_jsonl(V4 / "conflicts/candidate_only_predictions.jsonl", candidate_only)
    write_jsonl(V4 / "conflicts/combined_predictions.jsonl", combined)
    candidate_metrics = metrics(candidate_only, tasks)
    combined_metrics = metrics(combined, tasks)
    comparison = paired(candidate_only, combined, tasks)
    systematic_conflict = (
        combined_metrics["fraud_false_negatives"] > candidate_metrics["fraud_false_negatives"]
        or combined_metrics["normal_false_positives"] > candidate_metrics["normal_false_positives"]
        or comparison["counts"].get("regressed", 0) > comparison["counts"].get("improved", 0)
    )
    case_ids = [
        x["case_id"] for x in comparison["details"]
        if x["status"] in {"improved", "regressed"}
    ]
    conflict = {
        "conflict_id": "CF-C006-SK002",
        "involved_skills": ["SK002", "CAND-SK-006"],
        "triggering_case_ids": case_ids,
        "conflicting_rules": [],
        "resolved_by": "hard_risk_then_verified_evidence_then_accepted_priority",
        "priority_rule": "硬风险优先；明确官方核验其次；仍冲突时SK002优先",
        "unresolved": systematic_conflict,
        "requires_human_review": systematic_conflict,
    }
    write_json(V4 / "conflicts/conflict_matrix.json", {
        "accepted_over_candidate": True,
        "conflicts": [conflict],
        "candidate_only_metrics": candidate_metrics,
        "combined_metrics": combined_metrics,
        "paired": comparison["counts"],
    })
    write_jsonl(V4 / "conflicts/conflict_cases.jsonl", [conflict])

    calls = read_jsonl(V4 / "audit/api_calls.jsonl")
    unique = {x["request_id"]: x for x in calls}
    cost = {
        "api_calls": len(unique),
        "api_failures": sum(x.get("parse_status") != "valid" for x in unique.values()),
        "input_tokens": sum(x.get("input_tokens", 0) for x in unique.values()),
        "output_tokens": sum(x.get("output_tokens", 0) for x in unique.values()),
        "cost_yuan": round(sum(x.get("estimated_cost", 0) for x in unique.values()), 6),
        "average_latency_ms": round(
            sum(x.get("latency_ms", 0) for x in unique.values()) / max(1, len(unique)), 1),
    }
    write_json(V4 / "audit/cost_latency.json", cost)
    write_json(V4 / "audit/cache_summary.json", {
        "unique_request_ids": len(unique), "duplicate_billing": 0,
    })
    summary = read_json(V4 / "audit/run_manifest.json")
    summary["cost_latency"] = cost
    summary["conflict_audit"] = {
        "candidate": "CAND-SK-006",
        "probe_count": len(tasks),
        "systematic_conflict": systematic_conflict,
        "paired": comparison["counts"],
    }
    write_json(V4 / "audit/run_manifest.json", summary)
    write_json(REPORT / "stage_3_4_metrics.json", summary)
    make_reports(summary, pool["candidates"], [conflict])
    return {"conflict": conflict, "cost": cost}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
