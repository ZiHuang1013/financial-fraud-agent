from __future__ import annotations

import json

from .stage34 import (
    REPORT, V4, Stage34API, _batch_solve, make_reports, metrics, paired,
)
from .stage32 import load_config
from .storage import read_jsonl, write_json, write_jsonl


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_holdout() -> list[dict]:
    """A sealed candidate holdout, written only after a development gate passes."""
    cases = [
        ("银行App站内信提醒账单到期，用户从App首页进入还款，全程未跳转外链。", "normal", "normal", "low"),
        ("退款在电商订单页发起并原路退回，客服没有索要验证码或屏幕共享。", "normal", "normal", "low"),
        ("公司付款经过合同、OA和财务复核，收款账户与合同主体一致。", "normal", "normal", "low"),
        ("亲属借款前进行了视频确认，收款人实名与本人一致并说明用途。", "normal", "normal", "low"),
        ("所谓银行专员发来相似域名网页，要求填写银行卡号和短信验证码。", "fraud", "phishing_or_account_takeover", "high"),
        ("客服让用户离开平台下载远程控制软件，并查看银行卡余额。", "fraud", "impersonated_customer_service", "high"),
        ("投资老师承诺保本，要求把资金转到助理个人账户统一操作。", "fraud", "fake_investment", "high"),
        ("熟人账号突然借钱，拒绝语音核验并要求立即转入陌生账户。", "fraud", "impersonated_acquaintance_or_leader", "high"),
        ("陌生号码只问是否需要贷款，没有机构名称、链接或后续操作要求。", "insufficient", "insufficient", "medium"),
        ("收到标题为账户提醒的空白邮件，无法确认发送方，也没有链接。", "insufficient", "insufficient", "medium"),
        ("群友说稍后分享一个理财产品，目前没有产品、收益或付款信息。", "insufficient", "insufficient", "medium"),
        ("卖家说稍后再沟通，目前没有要求离开平台或进行付款。", "insufficient", "insufficient", "medium"),
    ]
    rows = []
    for index, (text, label, fraud_type, risk) in enumerate(cases, 1):
        rows.append({
            "task_id": f"SP34-HO-C006-{index:03d}",
            "case_id": f"SP34-HO-C006-{index:03d}",
            "round_id": 4,
            "case_text": text,
            "text": text,
            "target_label": label,
            "target_fraud_type": fraud_type,
            "target_risk_level": risk,
            "construction_type": "sealed_candidate_holdout",
            "source_failure_id": None,
            "label_hidden_from_solver": True,
        })
    return rows


def run() -> dict:
    access_log = V4 / "candidate_validation/CAND-SK-006/holdout_access_log.json"
    metrics_path = V4 / "candidate_validation/CAND-SK-006/holdout_metrics.json"
    if access_log.exists():
        return {
            "holdout_accessed": False,
            "reason": "sealed_holdout_already_accessed",
            "existing_result": read_json(metrics_path) if metrics_path.exists() else None,
        }
    pool_path = V4 / "candidate_pool/candidates.json"
    pool = read_json(pool_path)
    passed = [x for x in pool["candidates"] if x.get("development_gate_passed")]
    if not passed:
        return {"holdout_accessed": False, "reason": "no_development_passed_candidate"}

    api = Stage34API(load_config())
    tasks = build_holdout()
    path = V4 / "candidate_validation/CAND-SK-006"
    write_jsonl(path / "holdout_tasks.jsonl", tasks)
    write_json(path / "holdout_access_log.json", {
        "opened_after_development_gate": True,
        "candidate_ids": [x["skill_id"] for x in passed],
        "old_validation_accessed": False,
        "old_shadow_holdout_accessed": False,
        "test_body_accessed": False,
    })
    results = {}
    for skill in passed:
        base = _batch_solve(api, tasks, [])
        enhanced = _batch_solve(api, tasks, [skill])
        write_jsonl(path / "holdout_base_predictions.jsonl", base)
        write_jsonl(path / "holdout_candidate_predictions.jsonl", enhanced)
        bm, cm, comparison = metrics(base, tasks), metrics(enhanced, tasks), paired(base, enhanced, tasks)
        gate = (
            cm["fraud_recall"] >= bm["fraud_recall"] - .02
            and cm["fraud_false_negatives"] <= bm["fraud_false_negatives"]
            and cm["normal_false_positives"] <= bm["normal_false_positives"]
            and cm["accuracy"] >= bm["accuracy"] - .02
            and comparison["counts"].get("improved", 0) >= comparison["counts"].get("regressed", 0)
            and cm["schema_error_rate"] < .01
            and cm["api_errors"] == 0
        )
        decision = "promote_to_human_review" if gate else "revise_for_next_round"
        skill["holdout_gate_passed"] = gate
        skill["decision"] = decision
        results[skill["skill_id"]] = {
            "base": bm, "candidate": cm, "paired": comparison["counts"],
            "gate_passed": gate, "decision": decision,
        }
        write_json(path / "holdout_metrics.json", results[skill["skill_id"]])
        write_jsonl(path / "holdout_paired_results.jsonl", comparison["details"])

    write_json(pool_path, pool)
    registry_path = V4 / "candidate_pool/candidate_registry.json"
    registry = read_json(registry_path)
    for row in registry:
        if row["skill_id"] in results:
            row["decision"] = results[row["skill_id"]]["decision"]
    write_json(registry_path, registry)

    manifest_path = V4 / "audit/run_manifest.json"
    summary = read_json(manifest_path)
    for row in summary["candidate_results"]:
        if row["skill_id"] in results:
            row.update({
                "holdout_accessed": True,
                "holdout_gate_passed": results[row["skill_id"]]["gate_passed"],
                "decision": results[row["skill_id"]]["decision"],
            })
    summary["candidate_holdout_count"] = len(tasks)
    summary["ready_for_stage_3_5"] = sum(
        x["decision"] == "promote_to_human_review"
        for x in summary["candidate_results"]
    ) >= 2
    calls = read_jsonl(V4 / "audit/api_calls.jsonl")
    unique = {x["request_id"]: x for x in calls}
    summary["cost_latency"].update({
        "api_calls": len(unique),
        "api_failures": sum(x.get("parse_status") != "valid" for x in unique.values()),
        "input_tokens": sum(x.get("input_tokens", 0) for x in unique.values()),
        "output_tokens": sum(x.get("output_tokens", 0) for x in unique.values()),
        "cost_yuan": round(sum(x.get("estimated_cost", 0) for x in unique.values()), 6),
        "average_latency_ms": round(
            sum(x.get("latency_ms", 0) for x in unique.values()) / max(1, len(unique)), 1),
    })
    write_json(manifest_path, summary)
    write_json(REPORT / "stage_3_4_metrics.json", summary)
    conflicts = read_json(V4 / "conflicts/conflict_matrix.json").get("conflicts", [])
    make_reports(summary, pool["candidates"], conflicts)
    return {"holdout_accessed": True, "results": results, "summary": summary}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
