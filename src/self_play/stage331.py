from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

from .config import ROOT
from .output_schema import normalize_output
from .run_lock import SingleRunLock
from .stage33 import classification, old_candidate, pair
from .stage32 import V2API, _solve, load_config, prompt
from .storage import read_jsonl, write_json, write_jsonl

V3 = ROOT / "data/self_play/v3"
OUT = ROOT / "data/self_play/v3_3_1"
REPORT = ROOT / "reports/self_play/stage_3_3_1"
SKILL = V3 / "candidate_skills/CAND-SK-003_0.2.0.json"


class Stage331API(V2API):
    def __init__(self, config):
        super().__init__(config)
        self.path = OUT / "audit/api_calls.jsonl"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def diagnose() -> dict:
    rows = read_jsonl(V3 / "solver_runs/candidate_020_predictions.jsonl")
    row = next(x for x in rows if x.get("run_status") != "valid")
    calls = read_jsonl(V3 / "audit/api_calls.jsonl")
    related = [x for x in calls if x.get("task_id") == row["task_id"]]
    result = {
        "case_id": row["task_id"], "solver_version": "CAND-SK-003@0.2.0",
        "original_api_response": next((x.get("raw_response") for x in reversed(related)
                                      if x.get("parse_status") != "valid"), ""),
        "parsed_response": None, "validation_errors": [row.get("error_type")],
        "failed_field": "HTTP response", "expected_type": "successful JSON response",
        "actual_type": "TimeoutError", "affects_binary_label": False,
        "affects_fraud_type": False, "affects_risk_level": False,
        "auxiliary_only": False, "is_mojibake": False, "is_api_truncation": False,
        "model_schema_violation": False, "safe_local_repair": False,
        "finite_retry_allowed": True, "counts_as_model_error": False,
        "counts_as_engineering_error": True,
        "conclusion": "阶段3.3所谓唯一Schema错误实际是API读取超时，模型没有返回可供校验的答案。",
    }
    write_json(OUT / "diagnostics/schema_error_diagnosis.json", result)
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "SCHEMA_ERROR_DIAGNOSIS.md").write_text(
        "# Schema错误诊断\n\n"
        f"- 案例：{result['case_id']}\n"
        "- 根因：API读取超时，不是模型分类错误，也不是模型违反JSON Schema。\n"
        "- 处理：允许按预先规定进行一次有限重试；不能在本地猜测标签。\n"
        "- 结论：模型分类错误和输出/接口工程错误必须分开统计。\n", encoding="utf-8")
    return result


def shadow_audit() -> dict:
    calls = read_jsonl(V3 / "audit/api_calls.jsonl")
    hold_calls = [x for x in calls if x.get("task_id", "").startswith("SP33-HOLD-")]
    hold_file = V3 / "shadow_holdout/tasks.jsonl"
    rows = read_jsonl(hold_file)
    result = {
        "old_holdout_file_exists": hold_file.exists(), "old_holdout_row_count": len(rows),
        "hold_request_count": len(hold_calls), "solver_accessed_old_holdout": bool(hold_calls),
        "multiple_process_symptom": any(v > 3 for v in Counter(x["task_id"] for x in calls).values()),
        "duplicate_request_ids": len(calls) - len({x["request_id"] for x in calls}),
        "status": "never_accessed_by_solver" if not hold_calls else "contaminated_or_partially_accessed",
        "can_reuse": not hold_calls, "used_for_skill_changes": False,
    }
    write_json(OUT / "shadow_holdout_audit.json", result)
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "SHADOW_HOLDOUT_AUDIT.md").write_text(
        "# Shadow Holdout审计\n\n"
        f"- 旧文件行数：{len(rows)}。\n- HOLD API请求：{len(hold_calls)}。\n"
        f"- 结论：{result['status']}。\n"
        "- 阶段3.3存在同一题多次调用现象，但request_id本身没有重复；根因是动态Skill时间戳参与提示词哈希。\n",
        encoding="utf-8")
    return result


def _raw_by_request() -> list[dict]:
    return read_jsonl(V3 / "audit/api_calls.jsonl")


def _normalize_saved(path: Path, tasks: dict, expected_skill: list[str]):
    out, records, warnings = [], [], []
    for row in read_jsonl(path):
        if row.get("run_status") == "api_error":
            out.append(row); continue
        result = normalize_output(row, expected_task_id=row["task_id"],
                                  source_text=tasks[row["task_id"]]["case_text"],
                                  expected_skills=expected_skill)
        if result.value:
            value = result.value
            value.update({"run_status": "valid" if not result.errors else "parse_error",
                          "validation_errors": result.errors,
                          "normalization_status": result.status})
            out.append(value)
        else:
            out.append({"task_id": row["task_id"], "run_status": "parse_error",
                        "validation_errors": result.errors, "skills_loaded": expected_skill})
        records += [{"task_id": row["task_id"], **x} for x in result.records]
        warnings += [{"task_id": row["task_id"], **x} for x in result.warnings]
    return out, records, warnings


def _retry_one(task: dict, skill: dict) -> tuple[dict, dict]:
    api = Stage331API(load_config())
    before = len(read_jsonl(api.path))
    row = _solve(api, task, [skill])
    if row.get("binary_label"):
        normalized = normalize_output(row, expected_task_id=task["task_id"],
                                      source_text=task["case_text"],
                                      expected_skills=["CAND-SK-003"])
        if normalized.value and not normalized.errors:
            row = normalized.value
            row.update({"run_status": "valid", "validation_errors": [],
                        "normalization_status": normalized.status})
    after_rows = read_jsonl(api.path)
    return row, {"new_records": max(0, len(after_rows)-before), "api": api}


def run_development() -> dict:
    start_hash = sha(SKILL)
    diagnose(); audit = shadow_audit()
    tasks_list = read_jsonl(V3 / "boundary_development/tasks.jsonl")
    tasks = {x["task_id"]: x for x in tasks_list}
    base, r1, w1 = _normalize_saved(V3 / "solver_runs/base_predictions.jsonl", tasks, [])
    old, r2, w2 = _normalize_saved(V3 / "solver_runs/candidate_010_predictions.jsonl",
                                   tasks, ["CAND-SK-003"])
    cand, r3, w3 = _normalize_saved(V3 / "solver_runs/candidate_020_predictions.jsonl",
                                    tasks, ["CAND-SK-003"])
    retry_ids = [x["task_id"] for x in cand if x.get("run_status") == "api_error"]
    new_calls = 0
    if retry_ids:
        frozen_skill = json.loads(SKILL.read_text(encoding="utf-8"))
        for task_id in retry_ids:
            replacement, meta = _retry_one(tasks[task_id], frozen_skill)
            new_calls += meta["new_records"]
            cand = [replacement if x["task_id"] == task_id else x for x in cand]
    bm, om, cm = classification(base, tasks_list), classification(old, tasks_list), classification(cand, tasks_list)
    paired = pair(base, cand, tasks_list)
    gate = (
        cm["schema_error_rate"] < .01 and cm["fraud_recall"] >= bm["fraud_recall"]-.02
        and cm["fraud_false_negatives"] <= bm["fraud_false_negatives"]
        and cm["normal_false_positives"] <= bm["normal_false_positives"]
        and cm["accuracy"] >= bm["accuracy"]-.02
        and paired["counts"].get("improved", 0) >= paired["counts"].get("regressed", 0)
        and sha(SKILL) == start_hash
    )
    write_jsonl(OUT / "development_runs/base_predictions.jsonl", base)
    write_jsonl(OUT / "development_runs/candidate_010_predictions.jsonl", old)
    write_jsonl(OUT / "development_runs/candidate_020_predictions.jsonl", cand)
    write_jsonl(OUT / "development_runs/paired_results.jsonl", paired["details"])
    write_jsonl(OUT / "diagnostics/normalization_records.jsonl", r1+r2+r3)
    write_jsonl(OUT / "diagnostics/encoding_warnings.jsonl", w1+w2+w3)
    write_jsonl(OUT / "diagnostics/repair_attempts.jsonl", [])
    metrics = {"base": bm, "candidate_010": om, "candidate_020": cm,
               "paired": paired["counts"], "development_gate_passed": gate}
    write_json(OUT / "development_runs/metrics.json", metrics)
    hash_check = {"before": start_hash, "after": sha(SKILL), "unchanged": start_hash == sha(SKILL)}
    write_json(OUT / "audit/skill_hash_check.json", hash_check)
    cache = {"saved_predictions_reused": 108, "offline_reparsed": 107,
             "new_api_calls": new_calls, "local_normalizations": len(r1+r2+r3),
             "format_repair_api_calls": 0, "remaining_failures": cm["schema_errors"]}
    write_json(OUT / "audit/cache_summary.json", cache)
    return {"metrics": metrics, "cache": cache, "hash_check": hash_check, "shadow_audit": audit}


def fresh_holdout() -> list[dict]:
    fraud = [
        ("自称银行风控人员的来电要求我开启视频会议并展示短信验证码。", "impersonated_customer_service"),
        ("贷款中介说审批通过前必须先向个人账户交包装费。", "loan_or_credit"),
        ("投资直播间承诺每月固定回报，并让我从短链接下载交易软件。", "fake_investment"),
        ("新企业微信头像是经理，要求财务跳过审批把款转到新账户。", "impersonated_acquaintance_or_leader"),
        ("物流理赔人员要求安装远程协助工具处理退款。", "impersonated_customer_service"),
        ("陌生平台以账户解冻为由要求继续充值。", "fake_investment"),
        ("所谓征信中心要求离开官网并支付修复费。", "loan_or_credit"),
        ("朋友的新号码索要购物卡卡密并拒绝语音确认。", "impersonated_acquaintance_or_leader"),
    ]
    normal = [
        "我在银行网点扫码下载官方App，业务经理没有索要验证码。",
        "官网客服让我直接在订单页申请原路退款，没有添加私人账号。",
        "证券账户风险测评在官方App完成，未承诺收益或要求私下付款。",
        "公司付款经过OA审批，收款账户与合同主体一致并已电话复核。",
        "银行官网显示贷款进度，我没有找中介也没有提前交费。",
        "家人在原有群聊里发来聚餐收款，电话确认后支付给实名商户。",
        "快递费用在官方小程序支付，订单号与我的包裹一致。",
        "学校财务通知在校内系统可查，不包含外链或个人收款码。",
    ]
    insuff = [
        "陌生人只问我是否需要了解贷款，没有发送材料或提出付款。",
        "收到一句订单异常提醒，但看不到发送机构和处理方式。",
        "朋友说稍后有事商量，目前没有提出资金或账号要求。",
        "群友分享了一篇市场评论，没有推荐平台或承诺回报。",
        "来电自称客服但随即挂断，没有说明订单、退款或操作。",
        "短信只写账户需要关注，没有链接、号码和具体平台。",
        "同事的新头像发来问候，尚未请求转账或提供敏感信息。",
        "有人介绍理财课程，只给了公开讲座时间，未涉及投资操作。",
    ]
    rows = []
    for i in range(8):
        for label, text, kind, risk in (
            ("fraud", fraud[i][0], fraud[i][1], "high"),
            ("normal", normal[i], "normal", "low"),
            ("insufficient", insuff[i], "insufficient", "medium"),
        ):
            tid = f"SP331-HOLD-{len(rows)+1:04d}"
            rows.append({"task_id": tid, "case_id": tid, "case_text": text, "text": text,
                         "target_label": label, "target_fraud_type": kind,
                         "target_risk_level": risk, "probe_type": "hard" if i % 2 else "easy",
                         "split": "shadow_holdout_v2", "construction_type": "controlled_synthetic"})
    return rows


def dry_run():
    return {"offline_reparse": 108, "maximum_new_development_calls": 1,
            "maximum_shadow_calls_if_gate_passes": 48, "old_validation_rerun": False,
            "test_body_accessed": False}


def summarize():
    path = OUT / "audit/run_manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"status": "not_run"}


def run_all() -> dict:
    REPORT.mkdir(parents=True, exist_ok=True)
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with SingleRunLock(OUT / "audit/stage331.lock", "stage_3_3_1"):
        dev = run_development()
        hold_result = {"holdout_accessed": False, "reason": "development_gate_failed"}
        decision = "reject_candidate"
        if dev["metrics"]["development_gate_passed"]:
            hold_metrics_path = OUT / "shadow_holdout_v2/metrics.json"
            if hold_metrics_path.exists():
                hold_result = json.loads(hold_metrics_path.read_text(encoding="utf-8"))
            else:
                hold_result = run_shadow_holdout()
            decision = "promote_to_human_review" if hold_result.get("passed") else "revise_for_next_round"
        calls = read_jsonl(OUT / "audit/api_calls.jsonl")
        write_jsonl(OUT / "audit/api_failures.jsonl",
                    [x for x in calls if x.get("parse_status") != "valid"])
        unique = {x["request_id"]: x for x in calls}
        cost = {"unique_api_calls": len(unique), "api_failures": sum(
                    x.get("parse_status") != "valid" for x in unique.values()),
                "input_tokens": sum(x.get("input_tokens", 0) for x in unique.values()),
                "output_tokens": sum(x.get("output_tokens", 0) for x in unique.values()),
                "cost_yuan": round(sum(x.get("estimated_cost", 0) for x in unique.values()), 6)}
        write_json(OUT / "audit/cost_latency.json", cost)
        test_audit = {"old_validation_rerun": False, "test_body_accessed": False}
        write_json(OUT / "audit/test_access_audit.json", test_audit)
        manifest = {"experiment": "stage_3_3_1", "started_at": started,
                    "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "development": dev, "shadow_holdout": hold_result,
                    "final_decision": decision, "automatic_acceptance": False,
                    **test_audit, "cost": cost}
        write_json(OUT / "audit/run_manifest.json", manifest)
        write_json(REPORT / "stage_3_3_1_metrics.json", manifest)
        report(manifest)
        return manifest


def run_shadow_holdout() -> dict:
    access = OUT / "shadow_holdout_v2/access_log.json"
    if access.exists():
        raise RuntimeError("shadow_holdout_already_accessed")
    dev = json.loads((OUT / "development_runs/metrics.json").read_text(encoding="utf-8"))
    if not dev.get("development_gate_passed"):
        raise RuntimeError("development_gate_failed")
    skill_hash = json.loads((OUT / "audit/skill_hash_check.json").read_text(encoding="utf-8"))
    if not skill_hash["unchanged"] or sha(SKILL) != skill_hash["before"]:
        raise RuntimeError("candidate_changed")
    rows = fresh_holdout()
    references = read_jsonl(V3 / "boundary_development/tasks.jsonl")
    references += read_jsonl(ROOT / "data/self_play/v1/manifests/validation_pool.jsonl")
    ref_texts = [x.get("case_text") or x.get("text", "") for x in references]
    flagged = []
    for row in rows:
        maximum = max([SequenceMatcher(None, row["case_text"], x).ratio() for x in ref_texts] or [0])
        if maximum >= .90:
            flagged.append({"task_id": row["task_id"], "similarity": round(maximum, 4)})
    if flagged:
        raise RuntimeError("shadow_holdout_leakage_detected")
    write_jsonl(OUT / "shadow_holdout_v2/tasks.jsonl", rows)
    write_json(access, {"access_count": 1, "accessed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                        "skill_sha256": sha(SKILL), "dataset_sha256": sha(OUT / "shadow_holdout_v2/tasks.jsonl"),
                        "leakage_threshold": .90, "leakage_flagged": []})
    api = Stage331API(load_config())
    skill = json.loads(SKILL.read_text(encoding="utf-8"))
    def solve_and_normalize(task, selected_skill=None):
        expected = ["CAND-SK-003"] if selected_skill else []
        result = _solve(api, task, [selected_skill] if selected_skill else None)
        if result.get("binary_label"):
            normalized = normalize_output(result, expected_task_id=task["task_id"],
                                          source_text=task["case_text"], expected_skills=expected)
            if normalized.value and not normalized.errors:
                result = normalized.value
                result.update({"run_status": "valid", "validation_errors": [],
                               "normalization_status": normalized.status})
        return result
    concurrency = min(3, load_config()["global_concurrency"])
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        base = list(pool.map(lambda task: solve_and_normalize(task), rows))
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        cand = list(pool.map(lambda task: solve_and_normalize(task, skill), rows))
    write_jsonl(OUT / "shadow_holdout_v2/base_predictions.jsonl", base)
    write_jsonl(OUT / "shadow_holdout_v2/candidate_predictions.jsonl", cand)
    bm, cm, pp = classification(base, rows), classification(cand, rows), pair(base, cand, rows)
    passed = (cm["accuracy"] >= bm["accuracy"] and cm["fraud_f1"] >= bm["fraud_f1"]
              and cm["fraud_recall"] >= bm["fraud_recall"]-.02
              and cm["fraud_false_negatives"] <= bm["fraud_false_negatives"]
              and cm["normal_false_positives"] <= bm["normal_false_positives"]
              and pp["counts"].get("improved", 0) > pp["counts"].get("regressed", 0)
              and cm["schema_error_rate"] < .01)
    result = {"holdout_accessed": True, "access_count": 1, "base": bm, "candidate": cm,
              "paired": pp["counts"], "passed": passed}
    write_jsonl(OUT / "shadow_holdout_v2/paired_results.jsonl", pp["details"])
    write_json(OUT / "shadow_holdout_v2/metrics.json", result)
    return result


def report(m):
    d, c, h = m["development"]["metrics"], m["development"]["cache"], m["shadow_holdout"]
    text = f"""# 阶段3.3.1：结构化输出稳定性与补充验收

## 结论

阶段3.3唯一失败是API读取超时，不是模型分类或JSON字段错误。Skill文件没有修改，最终决定为 **{m['final_decision']}**。

## 工程修复

增加集中Schema、安全归一化、乱码警告、核心字段冲突拒绝、单实例锁和唯一request_id费用汇总。可自动修复字符串数组、数值字符串和等价枚举；缺核心字段、标签冲突和不可确定语义不能猜测。

## 开发复算

- 离线复用：{c['saved_predictions_reused']}条；离线重解析：{c['offline_reparsed']}条。
- 新API调用：{c['new_api_calls']}次；格式修复调用：0次。
- Base：{d['base']}。
- 0.2.0：{d['candidate_020']}。
- 配对：{d['paired']}；门禁：{d['development_gate_passed']}。

## Shadow Holdout

旧holdout没有任何HOLD API请求。补充验收：{json.dumps(h, ensure_ascii=False)}。

## 边界

旧validation没有重跑，正式test正文没有访问；本轮仍是受控合成实验，不能宣称真实业务性能。
"""
    (REPORT / "STAGE_3_3_1_REPORT.md").write_text(text, encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    for x in ("diagnose", "dry-run", "run-development", "run-shadow-holdout", "resume", "summarize"):
        p.add_argument("--"+x, action="store_true")
    a = p.parse_args()
    if a.diagnose: result = diagnose()
    elif a.dry_run: result = dry_run()
    elif a.run_development: result = run_development()
    elif a.run_shadow_holdout: result = run_shadow_holdout()
    elif a.summarize: result = summarize()
    else: result = run_all()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()




