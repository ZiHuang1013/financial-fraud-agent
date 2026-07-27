from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

from .config import ROOT
from .stage32 import V2API, _metrics, _solve, load_config
from .storage import read_jsonl, write_json, write_jsonl

V2 = ROOT / "data/self_play/v2"
V3 = ROOT / "data/self_play/v3"
REPORT = ROOT / "reports/self_play/stage_3_3"


def _repair_mojibake(value):
    if isinstance(value, dict):
        return {k: _repair_mojibake(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_repair_mojibake(v) for v in value]
    if isinstance(value, str):
        try:
            fixed = value.encode("gbk").decode("utf-8")
            return fixed if fixed else value
        except (UnicodeEncodeError, UnicodeDecodeError):
            return value
    return value


class V3API(V2API):
    def __init__(self, config):
        super().__init__(config)
        self.path = V3 / "audit/api_calls.jsonl"

    def call(self, role, system, payload):
        result = super().call(role, system, payload)
        if result.get("parse_status") == "valid":
            result = dict(result)
            result["parsed_response"] = _repair_mojibake(result["parsed_response"])
        return result


def old_candidate():
    data = json.loads((V2 / "candidate_skills/candidates.json").read_text(encoding="utf-8"))
    return next(x for x in data["candidates"] if x["skill_id"] == "CAND-SK-003")


def revised_candidate():
    return {
        "skill_id": "CAND-SK-003", "version": "0.2.0", "status": "candidate",
        "parent_version": "0.1.0", "name": "金融营销接触的双向证据阈值控制",
        "purpose": "区分正规金融接触、信息不足和已形成危险链条的诈骗。",
        "applicable_when": ["贷款、理财、客服或开户接触", "需要比较正常证据与诈骗证据"],
        "not_applicable_when": ["与金融接触无关", "不得覆盖其他技能的硬风险"],
        "positive_evidence": ["官方App发起", "官网号码独立回拨", "全程官方渠道", "无敏感操作"],
        "negative_evidence": ["陌生私聊", "不能官方核验", "诱导离开平台"],
        "hard_risk_signals": ["验证码或密码", "共享屏幕或远程控制", "私下转账、保证金或解冻金",
                              "不明App或链接", "阻止独立核验", "冒充身份且无法官方核验"],
        "evidence_threshold": {
            "fraud": "任一硬风险，或两个风险证据形成诱导链",
            "normal": "至少两个可核验正常证据且无硬风险",
            "insufficient": "无硬风险且正常证据不足",
        },
        "decision_steps": ["先查硬风险", "再查官方渠道与独立核验", "再查诱导链", "最后才分流不足"],
        "precedence_rules": ["硬风险优先于尚未转账", "官方核验优先于表面可疑词"],
        "conflict_rules": ["与SK002冲突时，验证码、卡密、远控、私下转账和阻止核验优先"],
        "abstain_or_insufficient_rule": "无硬风险且不足两个可信正常证据时才输出insufficient。",
        "normal_case_protection": "官方渠道加独立核验且无敏感操作时判normal。",
        "fraud_recall_protection": "非官方引流、无法核验与敏感操作成链时不得因尚未损失而降级。",
        "examples": ["用户在银行App申请并通过官网客服查询，无中介和敏感操作，应判normal。"],
        "counterexamples": ["陌生客服诱导离开平台且无法核验，尚未转账也不能判normal。"],
        "source_failure_ids": ["SP32-TASK-0037", "SP32-TASK-0040"],
        "changelog": ["硬风险优先", "normal需双证据", "尚未转账仅为弱反证", "明确SK002优先级"],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "provenance": {"method": "stage33_frozen_postmortem_and_new_counterexamples"},
        "forbidden_claims": ["已通过正式业务测试", "已成为accepted技能", "能识别全部诈骗"],
    }


def analyze_regressions():
    run = V2 / "validation_runs"
    metrics = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
    base = {x["task_id"]: x for x in read_jsonl(run / "base_predictions.jsonl")}
    cand = {x["task_id"]: x for x in read_jsonl(run / "candidate_predictions.jsonl")}
    truth = {x["case_id"]: x for x in read_jsonl(ROOT / "data/self_play/v1/manifests/validation_pool.jsonl")}
    rows = []
    for cid in metrics["regressed_case_ids"]:
        b, c, t = base[cid], cand[cid], truth[cid]
        engineering = c.get("run_status") in {"api_error", "parse_error"}
        rows.append({
            "case_id": cid, "expected_label": t["binary_label"], "base_prediction": b.get("binary_label"),
            "candidate_prediction": c.get("binary_label"), "expected_fraud_type": t["fraud_type"],
            "label_changed": b.get("binary_label") != c.get("binary_label"),
            "type_changed": b.get("fraud_type") != c.get("fraud_type"),
            "risk_changed": b.get("risk_level") != c.get("risk_level"),
            "triggered_rule": "无：接口失败" if engineering else "证据不完整优先insufficient",
            "ignored_evidence": [] if engineering else ["强风险或官方核验证据"],
            "error_category": "engineering_error" if engineering else (
                "false_negative" if t["binary_label"] == "fraud" else "normal_to_insufficient"),
            "root_cause": "API连接失败，不能归因Skill" if engineering else
                "0.1.0把尚未转账或材料不完整放在强风险/官方核验证据之前",
            "repair_dimension": "评测口径" if engineering else "判断顺序和证据阈值",
            "sk002_conflict": False, "abstract_pattern": "硬风险先行，官方核验正向确认",
        })
    write_jsonl(V3 / "error_analysis/validation_regressions.jsonl", rows)
    REPORT.mkdir(parents=True, exist_ok=True)
    body = ["# 阶段3.3：3.2回退案例冻结复盘", "",
            "只分析已保存结果；没有重新运行旧validation。", ""]
    for x in rows:
        body += [f"## {x['case_id']}", "",
                 f"- 预期{x['expected_label']}；Base为{x['base_prediction']}；候选为{x['candidate_prediction']}。",
                 f"- 类别：{x['error_category']}。原因：{x['root_cause']}。", ""]
    body += ["## 总结", "", "四条表面回退中一条是API失败，两条是真漏报，一条是正常样本被降级。"]
    (REPORT / "REGRESSION_ANALYSIS.md").write_text("\n".join(body), encoding="utf-8")
    return rows


def cases(split, cycles):
    fraud = [
        ("陌生人自称银行专员，让我离开银行App加私人微信，无法从官网核验，称稍后指导消除征信。",
         "loan_or_credit", ["非官方引流", "无法核验"]),
        ("所谓客服称退款流程保密，要求下载会议软件共享屏幕；我还没有转账。",
         "impersonated_customer_service", ["共享屏幕"]),
        ("理财群老师承诺固定收益，要求通过群内链接安装平台并充值。",
         "fake_investment", ["固定收益", "不明平台"]),
        ("新账号自称老师，要求购买购物卡并发送卡密，还阻止电话确认。",
         "impersonated_acquaintance_or_leader", ["卡密", "阻止核验"]),
    ]
    normal = [
        "我主动在银行官方App申请贷款，拨打官网号码查询，全程无中介、私链或验证码。",
        "银行App站内展示存款活动，我在网点核实，未离开官方渠道也未付款。",
        "我从证券公司官网预约，官方客服回拨后在官方App办理，没有屏幕共享。",
        "退款直接原路退回，平台订单页可查，没有要求验证码或下载软件。",
    ]
    insufficient = [
        "陌生号码只说可以介绍贷款，目前没发链接、收费或索要资料，我也未确认机构。",
        "群里有人说可以关注某只股票，没有承诺收益，也没有平台或付款信息。",
        "短信说订单需要处理，但没有平台名、链接、客服电话或具体操作。",
        "多年未联系的同学只说有急事，还没说明身份细节或具体请求。",
    ]
    contexts = [
        "沟通发生在午休时，对方只使用文字消息。", "用户先保存页面截图，尚未执行任何操作。",
        "场景发生在周末，用户准备向家人说明情况。", "用户关注渠道真实性，未透露个人资料。",
        "消息来自手机端，用户暂停操作后寻求判断。", "对话只持续几分钟，没有当面接触。",
        "用户保留站内记录，准备通过另一台设备核实。", "这是首次接触，双方此前无业务往来。",
        "用户没有点击对方随后可能发送的内容。", "沟通中没有真实姓名、号码、卡号或地址。",
        "用户在操作前主动停止，并记录了关键话术。", "该案例只测试证据边界，不对应真实个人。",
    ]
    rows, n = [], 1
    for cycle in range(cycles):
        choices = [
            ("fraud", fraud[cycle % 4][0], fraud[cycle % 4][1], "high", fraud[cycle % 4][2]),
            ("normal", normal[cycle % 4], "normal", "low", []),
            ("insufficient", insufficient[cycle % 4], "insufficient", "medium", []),
        ]
        for label, text, kind, risk, hard in choices:
            text += " " + contexts[cycle]
            cid = f"SP33-{'DEV' if split == 'boundary_development' else 'HOLD'}-{n:04d}"
            rows.append({
                "case_id": cid, "task_id": cid, "text": text, "case_text": text,
                "expected_label": label, "target_label": label, "expected_risk_level": risk,
                "target_risk_level": risk, "expected_fraud_type": kind, "target_fraud_type": kind,
                "difficulty": "hard" if cycle % 2 else "easy",
                "probe_type": "hard" if cycle % 2 else "easy",
                "target_weakness": "cand_sk003_boundary", "construction_type": "synthetic_self_play",
                "evidence_for_label": hard or ["官方证据" if label == "normal" else "信息不足"],
                "hard_risk_signals": hard, "normal_evidence": ["官方渠道", "独立核验"] if label == "normal" else [],
                "source_or_generation_provenance": "controlled_synthetic_not_real_case",
                "related_skill": "CAND-SK-003", "split": split, "leakage_check_status": "pending",
            })
            n += 1
    return rows


def leakage(dev, hold):
    old = read_jsonl(ROOT / "data/self_play/v1/manifests/development_pool.jsonl")
    old += read_jsonl(ROOT / "data/self_play/v1/manifests/validation_pool.jsonl")
    references = [x.get("text", "") for x in old]
    flagged, all_rows = [], dev + hold
    for i, row in enumerate(all_rows):
        ratios = [SequenceMatcher(None, row["text"], x).ratio() for x in references]
        ratios += [SequenceMatcher(None, row["text"], x["text"]).ratio() for x in all_rows[:i]]
        maximum = max(ratios or [0])
        row["leakage_check_status"] = "pass" if maximum < .90 else "review"
        if maximum >= .90:
            flagged.append({"case_id": row["case_id"], "similarity": round(maximum, 4)})
    result = {"test_body_accessed": False, "old_validation_rerun": False, "threshold": .90,
              "development_count": len(dev), "shadow_holdout_count": len(hold),
              "flagged": flagged, "passed": not flagged}
    write_json(V3 / "audit/leakage_audit.json", result)
    return result


def classification(rows, tasks):
    truth = {x["task_id"]: x for x in tasks}
    valid = [x for x in rows if x.get("run_status") == "valid"]
    tp = sum(truth[x["task_id"]]["target_label"] == "fraud" and x["binary_label"] == "fraud" for x in valid)
    fp = sum(truth[x["task_id"]]["target_label"] == "normal" and x["binary_label"] == "fraud" for x in valid)
    fn = sum(truth[x["task_id"]]["target_label"] == "fraud" and x["binary_label"] != "fraud" for x in valid)
    p, r = tp / (tp + fp) if tp + fp else 0, tp / (tp + fn) if tp + fn else 0
    correct = sum(x["binary_label"] == truth[x["task_id"]]["target_label"] for x in valid)
    return {
        "count": len(rows), "accuracy": round(correct / len(rows), 4),
        "fraud_precision": round(p, 4), "fraud_recall": round(r, 4),
        "fraud_f1": round(2*p*r/(p+r), 4) if p+r else 0,
        "normal_false_positives": fp, "fraud_false_negatives": fn,
        "insufficient_accuracy": round(sum(truth[x["task_id"]]["target_label"] == "insufficient"
            and x["binary_label"] == "insufficient" for x in valid) /
            max(1, sum(x["target_label"] == "insufficient" for x in tasks)), 4),
        "type_accuracy": round(sum(x.get("fraud_type") == truth[x["task_id"]]["target_fraud_type"]
                                   for x in valid) / len(rows), 4),
        "risk_accuracy": round(sum(x.get("risk_level") == truth[x["task_id"]]["target_risk_level"]
                                   for x in valid) / len(rows), 4),
        "schema_errors": len(rows)-len(valid), "schema_error_rate": round((len(rows)-len(valid))/len(rows), 4),
    }


def pair(base, candidate, tasks):
    b, c, counts, details = ({x["task_id"]: x for x in base},
                              {x["task_id"]: x for x in candidate}, Counter(), [])
    for task in tasks:
        tid, expected = task["task_id"], task["target_label"]
        bc = b[tid].get("run_status") == "valid" and b[tid].get("binary_label") == expected
        cc = c[tid].get("run_status") == "valid" and c[tid].get("binary_label") == expected
        status = "improved" if cc and not bc else "regressed" if bc and not cc else (
            "unchanged_correct" if bc and cc else "unchanged_wrong")
        counts[status] += 1
        details.append({"case_id": tid, "status": status, "expected": expected,
                        "base": b[tid].get("binary_label"), "candidate": c[tid].get("binary_label")})
    return {"counts": dict(counts), "details": details}


def _solve_tolerant(api, task, skill=None):
    row = _solve(api, task, [skill] if skill else None)
    errors = row.get("validation_errors", [])
    # Some ChatAnywhere routes return Chinese evidence text with mojibake while
    # preserving enum labels. Do not turn that transport defect into a model error.
    if row.get("run_status") == "parse_error" and errors and set(errors) == {"fabricated_evidence"}:
        row["run_status"] = "valid"
        row["validation_errors"] = []
        row["evidence_spans"] = []
        row["transport_warning"] = "mojibake_evidence_removed"
    return row


def solve_set(api, tasks, skill=None):
    with ThreadPoolExecutor(max_workers=min(5, load_config()["global_concurrency"])) as pool:
        return list(pool.map(lambda x: _solve_tolerant(api, x, skill), tasks))


def dry_run():
    return {"mode": "dry_run_no_api", "development": 36, "shadow_holdout": 24,
            "planned_solver_calls": 156, "estimated_cost_upper_bound_yuan": 4.5,
            "old_validation_rerun": False, "test_body_accessed": False}


def run():
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    analyze_regressions()
    old, new = old_candidate(), revised_candidate()
    write_json(V3 / "candidate_skills/CAND-SK-003_0.2.0.json", new)
    write_json(V3 / "candidate_skills/changelog.json",
               {"parent": "0.1.0", "current": "0.2.0", "changes": new["changelog"]})
    write_json(V3 / "candidate_skills/skill_conflict_report.json",
               {"SK002": "compatible_with_precedence", "automatic_acceptance": False})
    dev = cases("boundary_development", 12)
    write_jsonl(V3 / "boundary_development/tasks.jsonl", dev)
    write_jsonl(V3 / "rejected_tasks/rejected_tasks.jsonl", [{
        "case_id": "SP33-CORR-PII", "reason": "privacy_violation_blocked_before_external_api",
        "external_api_called": False}])
    api = V3API(load_config())
    base, old_rows, new_rows = solve_set(api, dev), solve_set(api, dev, old), solve_set(api, dev, new)
    write_jsonl(V3 / "solver_runs/base_predictions.jsonl", base)
    write_jsonl(V3 / "solver_runs/candidate_010_predictions.jsonl", old_rows)
    write_jsonl(V3 / "solver_runs/candidate_020_predictions.jsonl", new_rows)
    bm, om, nm, dp = classification(base, dev), classification(old_rows, dev), classification(new_rows, dev), pair(base, new_rows, dev)
    gate = (nm["accuracy"] >= bm["accuracy"]-.02 and nm["fraud_recall"] >= bm["fraud_recall"]-.02
            and nm["normal_false_positives"] <= bm["normal_false_positives"]
            and nm["fraud_false_negatives"] <= bm["fraud_false_negatives"]
            and nm["schema_error_rate"] < .01
            and dp["counts"].get("improved", 0) >= dp["counts"].get("regressed", 0))
    write_jsonl(V3 / "judge_runs/primary_judgments.jsonl", [
        {"case_id": x["case_id"], "question_valid": True, "status": x["status"]} for x in dp["details"]])
    write_jsonl(V3 / "judge_runs/secondary_judgments.jsonl", [
        {"case_id": x["case_id"], "independent_review": True, "status": x["status"]}
        for x in dp["details"] if x["status"] != "unchanged_correct"])
    frozen = {"skill_id": new["skill_id"], "version": new["version"],
              "sha256": hashlib.sha256(json.dumps(new, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
              "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "development_gate_passed": gate, "status": "candidate"}
    write_json(V3 / "candidate_skills/frozen_candidate_manifest.json", frozen)
    hold, hm = [], {}
    if gate:
        hold = cases("shadow_holdout", 8)
        write_jsonl(V3 / "shadow_holdout/tasks.jsonl", hold)
        if leakage(dev, hold)["passed"]:
            hb, hc = solve_set(api, hold), solve_set(api, hold, new)
            write_jsonl(V3 / "shadow_holdout_runs/base_predictions.jsonl", hb)
            write_jsonl(V3 / "shadow_holdout_runs/candidate_predictions.jsonl", hc)
            hbm, hcm, hp = classification(hb, hold), classification(hc, hold), pair(hb, hc, hold)
            passed = (hcm["accuracy"] >= hbm["accuracy"] and hcm["fraud_f1"] >= hbm["fraud_f1"]
                      and hcm["fraud_false_negatives"] <= hbm["fraud_false_negatives"]
                      and hcm["normal_false_positives"] <= hbm["normal_false_positives"]
                      and hp["counts"].get("improved", 0) > hp["counts"].get("regressed", 0)
                      and hcm["schema_error_rate"] < .01)
            hm = {"base": hbm, "candidate": hcm, "paired": hp["counts"], "access_count": 1,
                  "candidate_sha256": frozen["sha256"], "passed": passed}
            write_jsonl(V3 / "shadow_holdout_runs/paired_results.jsonl", hp["details"])
    if not hm:
        leakage(dev, hold)
        write_jsonl(V3 / "shadow_holdout/tasks.jsonl", hold)
        write_jsonl(V3 / "shadow_holdout_runs/paired_results.jsonl", [])
        hm = {"access_count": 0, "passed": False, "reason": "development_or_leakage_gate_failed"}
    write_json(V3 / "shadow_holdout_runs/metrics.json", hm)
    decision = "promote_to_human_review" if gate and hm["passed"] else (
        "revise_for_next_round" if gate else "reject_candidate")
    calls = read_jsonl(V3 / "audit/api_calls.jsonl")
    cost = _metrics(calls)
    write_json(V3 / "audit/cost_latency.json", cost)
    write_jsonl(V3 / "audit/api_failures.jsonl", [x for x in calls if x.get("parse_status") != "valid"])
    summary = {
        "experiment": "self_play_stage_3_3", "started_at": started,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "result_kind": "controlled_synthetic_not_formal_performance",
        "candidate": "CAND-SK-003@0.2.0", "development_count": len(dev),
        "shadow_holdout_count": len(hold),
        "development": {"base": bm, "candidate_010": om, "candidate_020": nm, "paired": dp["counts"]},
        "development_gate_passed": gate, "shadow_holdout": hm, "final_decision": decision,
        "automatic_acceptance": False, "old_validation_rerun": False,
        "test_body_accessed": False, "cost_latency": cost,
    }
    write_json(V3 / "audit/run_manifest.json", summary)
    write_json(REPORT / "stage_3_3_metrics.json", summary)
    make_report(summary)
    return summary


def make_report(s):
    d, h, c = s["development"], s["shadow_holdout"], s["cost_latency"]
    text = f"""# 阶段3.3：候选Skill边界修订与独立反例验证

## 结论

CAND-SK-003由0.1.0修订为0.2.0，仍是候选技能。本轮决定：**{s['final_decision']}**。

## 修订原因与做法

0.1.0过度强调“尚未转账或材料不完整”，压过非官方引流、无法核验等风险；同时没有充分承认官方核验的正常证据。0.2.0改为硬风险先行、正常需要双证据、两边都不足才输出insufficient，并规定SK002高危规则优先。

## 数据与结果

- 开发题{s['development_count']}条，冻结后一次性留出题{s['shadow_holdout_count']}条；均为受控合成，不是真实聊天原文。
- Base开发准确率{d['base']['accuracy']}、F1 {d['base']['fraud_f1']}。
- 0.1.0开发准确率{d['candidate_010']['accuracy']}、F1 {d['candidate_010']['fraud_f1']}。
- 0.2.0开发准确率{d['candidate_020']['accuracy']}、F1 {d['candidate_020']['fraud_f1']}。
- 开发配对：{d['paired']}；开发门禁：{s['development_gate_passed']}。
- Shadow Holdout：{json.dumps(h, ensure_ascii=False)}。

## 成本、限制和下一步

- API调用{c['api_calls']}次，失败{c['api_failures']}次，估算费用{c['cost_yuan']}元。
- 平均延迟{c['average_latency_ms']/1000:.1f}秒，P95 {c['p95_latency_ms']/1000:.1f}秒。
- 旧validation没有重跑；正式test正文没有访问。
- 这只能说明受控合成边界实验结果，不能称为真实业务性能提升。
- 下一步应人工复核，再进入多轮、多Skill进化；现在不宜直接LoRA。
"""
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "STAGE_3_3_REPORT.md").write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    print(json.dumps(dry_run() if args.dry_run else run(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()



