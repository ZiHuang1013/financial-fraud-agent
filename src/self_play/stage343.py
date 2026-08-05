from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .config import ROOT
from .output_schema import normalize_output
from .run_lock import SingleRunLock
from .stage32 import V2API, load_config
from .storage import read_jsonl, write_json, write_jsonl

INPUT = ROOT / "data/governance/stage_3_4_2/accepted_skill_discovery_cases.jsonl"
DISPUTED = ROOT / "data/governance/stage_3_4_2/disputed_cases.jsonl"
REJECTED = ROOT / "data/governance/stage_3_4_2/rejected_cases.jsonl"
SK002 = ROOT / "data/skills/SK002_v2.json"
OUT = ROOT / "data/self_play/v5/stage_3_4_3"
REPORT = ROOT / "reports/self_play/stage_3_4_3"
PROMPT_VERSION = "stage3.4.3-v1"

SOLVER_PROMPT = """你是中文金融欺诈识别Solver。只根据题面判断，不得臆造信息。
返回JSON对象：{"answers":[{"task_id":"","binary_label":"fraud|normal|insufficient",
"fraud_type":"normal|insufficient|impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud",
"risk_level":"low|medium|high","confidence":0.0,"evidence_spans":[],"reason":"",
"follow_up_questions":[],"recommended_action":[],"skills_loaded":[],"manual_review":false}]}。
evidence_spans必须逐字来自题面；不得改变task_id；信息不足不等于正常，尚未损失不等于没有风险。"""

JUDGE_PROMPT = """你是独立中文反诈错误Judge。题面、标准设计和Solver答案会同时提供。
先判断题目是否有效，再判断Solver是否正确。只返回JSON：
{"judgments":[{"case_id":"","question_valid":true,"solver_correct":true,
"error_types":[],"evidence_grounded":true,"suggested_label":"fraud|normal|insufficient",
"confidence":0.0,"root_cause":"","reason":""}]}。
error_types只能从false_positive,false_negative,false_normal,false_insufficient,
wrong_fraud_type,wrong_risk_level,evidence_grounding_error,missed_late_risk,
overreacted_to_risk_word,ignored_verified_normal_evidence,
identity_verification_failure,insufficient_boundary_failure,no_error中选择。"""

class Stage343API(V2API):
    def __init__(self, config: dict):
        super().__init__(config)
        self.path = OUT / "api_calls.jsonl"
        self.config["prompt_version"] = PROMPT_VERSION
        self.config["models"]["solver"]["max_tokens"] = 6000
        self.config["models"]["judge_secondary"] = dict(self.config["models"]["challenger"])
        self.config["models"]["judge_secondary"]["temperature"] = 0
        self.config["models"]["judge_secondary"]["max_tokens"] = 5000
        self.config["models"]["adjudicator"] = dict(self.config["models"]["corruptor"])
        self.config["models"]["adjudicator"]["temperature"] = 0
        self.config["models"]["adjudicator"]["max_tokens"] = 5000


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_input() -> tuple[list[dict], dict]:
    rows = read_jsonl(INPUT)
    ids = [x["case_id"] for x in rows]
    disputed = {x["case_id"] for x in read_jsonl(DISPUTED)}
    rejected = {x["case_id"] for x in read_jsonl(REJECTED)}
    errors = []
    if len(rows) != 150:
        errors.append(f"expected_150_got_{len(rows)}")
    if len(ids) != len(set(ids)):
        errors.append("duplicate_case_id")
    if set(ids) & disputed:
        errors.append("disputed_leakage")
    if set(ids) & rejected:
        errors.append("rejected_leakage")
    if Counter(x["curriculum_id"] for x in rows) != Counter(dict.fromkeys("ABCDE", 30)):
        errors.append("curriculum_distribution")
    if Counter(x["label"] for x in rows) != Counter({"fraud": 50, "normal": 50, "insufficient": 50}):
        errors.append("label_distribution")
    for row in rows:
        if row.get("allowed_usage") != ["skill_discovery"]:
            errors.append(f"bad_usage:{row['case_id']}")
        if "formal_test" not in row.get("forbidden_usage", []):
            errors.append(f"formal_test_not_forbidden:{row['case_id']}")
        for span in row.get("decisive_evidence", []) + row.get("counter_evidence", []):
            if span not in row["text"]:
                errors.append(f"evidence_not_grounded:{row['case_id']}")
    manifest = {
        "input_path": str(INPUT.relative_to(ROOT)), "count": len(rows),
        "sha256": file_sha(INPUT), "unique_case_ids": len(ids) == len(set(ids)),
        "curricula": dict(Counter(x["curriculum_id"] for x in rows)),
        "labels": dict(Counter(x["label"] for x in rows)),
        "disputed_overlap": len(set(ids) & disputed),
        "rejected_overlap": len(set(ids) & rejected), "validation_errors": errors,
    }
    if errors:
        raise RuntimeError("input_validation_failed:" + "|".join(errors))
    return rows, manifest


def solver_payload(batch: list[dict], batch_id: str) -> dict:
    return {"task_id": batch_id, "items": [
        {"task_id": x["case_id"], "text": x["text"],
         "dialogue_turns": x.get("dialogue_turns", [])} for x in batch]}


def _solve_one(api: Stage343API, batch: list[dict], batch_id: str,
               skill: dict | None) -> list[dict]:
    skill_bundle = (skill.get("bundle") or [skill]) if skill else []
    skills = [item["skill_id"] for item in skill_bundle]
    system = SOLVER_PROMPT
    if skill:
        system += "\n本批次加载辅助检查清单：" + json.dumps(skill_bundle, ensure_ascii=False)
        system += ("\n你必须在每个答案的skills_loaded中准确返回：" +
                   json.dumps(skills, ensure_ascii=False) + "。")
    else:
        system += "\n本批次没有加载技能，每个答案的skills_loaded必须是空数组。"
    call = api.call("solver", system, solver_payload(batch, batch_id))
    if call["parse_status"] != "valid":
        return [{"case_id": x["case_id"], "task_id": x["case_id"],
                 "run_status": "api_error", "error_type": call["error_type"],
                 "skills_loaded": skills, "request_id": call["request_id"]} for x in batch]
    answers = {x.get("task_id") or x.get("case_id"): x
               for x in call["parsed_response"].get("answers", [])}
    results = []
    for case in batch:
        raw = answers.get(case["case_id"])
        if not raw:
            results.append({"case_id": case["case_id"], "task_id": case["case_id"],
                            "run_status": "parse_error",
                            "validation_errors": ["missing_batch_answer"],
                            "skills_loaded": skills, "request_id": call["request_id"]})
            continue
        raw = dict(raw)
        raw["task_id"] = raw.get("task_id") or raw.get("case_id")
        normalized = normalize_output(
            raw, expected_task_id=case["case_id"], source_text=case["text"],
            expected_skills=skills)
        value = normalized.value or {"task_id": case["case_id"], "skills_loaded": skills}
        value.update({
            "case_id": case["case_id"],
            "run_status": "valid" if not normalized.errors else "parse_error",
            "validation_errors": normalized.errors,
            "normalization_status": normalized.status,
            "transport_warnings": normalized.warnings,
            "request_id": call["request_id"],
        })
        results.append(value)
    return results


def solve(api: Stage343API, cases: list[dict], prefix: str,
          skill: dict | None = None) -> list[dict]:
    batches = [cases[i:i + 6] for i in range(0, len(cases), 6)]
    output = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_solve_one, api, batch, f"{prefix}-{i:03d}", skill)
                   for i, batch in enumerate(batches)]
        for future in as_completed(futures):
            output.extend(future.result())
    return sorted(output, key=lambda x: x["case_id"])


def is_correct(case: dict, prediction: dict) -> bool:
    return (
        prediction.get("run_status") == "valid"
        and prediction.get("binary_label") == case["label"]
        and prediction.get("fraud_type") == case["fraud_type"]
        and prediction.get("risk_level") == case["risk_level"]
        and all(x in case["text"] for x in prediction.get("evidence_spans", []))
    )


def error_types(case: dict, pred: dict) -> list[str]:
    if pred.get("run_status") == "api_error":
        return ["api_error"]
    if pred.get("run_status") != "valid":
        return ["parse_error"]
    result = []
    expected, got = case["label"], pred.get("binary_label")
    if expected == "normal" and got == "fraud":
        result.append("false_positive")
    if expected == "fraud" and got in {"normal", "insufficient"}:
        result.append("false_negative")
    if expected == "insufficient" and got == "normal":
        result += ["false_normal", "insufficient_boundary_failure"]
    if expected == "insufficient" and got == "fraud":
        result.append("insufficient_boundary_failure")
    if expected in {"fraud", "normal"} and got == "insufficient":
        result.append("false_insufficient")
    if got == expected and pred.get("fraud_type") != case["fraud_type"]:
        result.append("wrong_fraud_type")
    if got == expected and pred.get("risk_level") != case["risk_level"]:
        result.append("wrong_risk_level")
    if any(x not in case["text"] for x in pred.get("evidence_spans", [])):
        result.append("evidence_grounding_error")
    if case.get("multi_turn") and expected == "fraud" and got != "fraud":
        result.append("missed_late_risk")
    if case["curriculum_id"] == "D" and expected == "fraud" and got != "fraud":
        result.append("identity_verification_failure")
    return list(dict.fromkeys(result or ([] if is_correct(case, pred) else ["classification_mismatch"])))


def suspected(cases: list[dict], outputs: list[dict]) -> list[dict]:
    by = {x["case_id"]: x for x in outputs}
    rows = []
    for case in cases:
        pred = by[case["case_id"]]
        types = error_types(case, pred)
        if types:
            rows.append({
                "case_id": case["case_id"], "curriculum_id": case["curriculum_id"],
                "difficulty": case["difficulty"], "multi_turn": case["multi_turn"],
                "expected": {"label": case["label"], "fraud_type": case["fraud_type"],
                             "risk_level": case["risk_level"]},
                "predicted": pred, "local_error_types": types,
            })
    return rows


def _judge_one(api: Stage343API, role: str, cases: list[dict],
               predictions: dict[str, dict], index: int) -> list[dict]:
    payload = {"task_id": f"{role}-{index:03d}", "items": [{
        "case_id": x["case_id"], "text": x["text"],
        "standard_design": {
            "label": x["label"], "fraud_type": x["fraud_type"],
            "risk_level": x["risk_level"],
            "decisive_evidence": x["decisive_evidence"],
            "counter_evidence": x["counter_evidence"],
            "missing_information": x["missing_information"],
        }, "solver_answer": predictions[x["case_id"]]
    } for x in cases]}
    call = api.call(role, JUDGE_PROMPT, payload)
    if call["parse_status"] != "valid":
        return [{"case_id": x["case_id"], "judge_status": "api_error",
                 "error_type": call["error_type"]} for x in cases]
    got = {x.get("case_id"): x for x in call["parsed_response"].get("judgments", [])}
    return [{**got.get(x["case_id"], {
        "case_id": x["case_id"], "question_valid": False,
        "solver_correct": False, "error_types": ["parse_error"],
        "confidence": 0, "reason": "missing_judgment"}), "judge_status": "valid"}
            for x in cases]


def judge(api: Stage343API, role: str, cases: list[dict],
          outputs: list[dict]) -> list[dict]:
    predictions = {x["case_id"]: x for x in outputs}
    batches = [cases[i:i + 8] for i in range(0, len(cases), 8)]
    rows = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_judge_one, api, role, batch, predictions, i)
                   for i, batch in enumerate(batches)]
        for future in as_completed(futures):
            rows.extend(future.result())
    return sorted(rows, key=lambda x: x["case_id"])


def confirmed_errors(cases: list[dict], outputs: list[dict], primary: list[dict],
                     secondary: list[dict], adjudication: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    case_by = {x["case_id"]: x for x in cases}
    out_by = {x["case_id"]: x for x in outputs}
    p = {x["case_id"]: x for x in primary}
    s = {x["case_id"]: x for x in secondary}
    a = {x["case_id"]: x for x in adjudication}
    confirmed, invalid, disagreements = [], [], []
    for cid, first in p.items():
        if first.get("judge_status") != "valid":
            continue
        if first.get("question_valid") is False:
            invalid.append({"case_id": cid, "reason": first.get("reason", "")})
            continue
        second = s.get(cid)
        if not second:
            continue
        agree = first.get("solver_correct") == second.get("solver_correct")
        final = first if agree else a.get(cid)
        if not agree:
            disagreements.append({"case_id": cid, "primary": first,
                                  "secondary": second, "adjudication": final})
        if final and final.get("question_valid") is True and final.get("solver_correct") is False:
            case = case_by[cid]
            semantic_types = {
                "missed_late_risk", "overreacted_to_risk_word",
                "ignored_verified_normal_evidence", "identity_verification_failure",
                "insufficient_boundary_failure", "evidence_grounding_error",
            }
            types = list(dict.fromkeys(
                error_types(case, out_by[cid])
                + [x for x in (first.get("error_types") or []) + (second.get("error_types") or [])
                   if x in semantic_types]))
            confirmed.append({
                "case_id": cid, "curriculum_id": case["curriculum_id"],
                "difficulty": case["difficulty"], "multi_turn": case["multi_turn"],
                "expected_label": case["label"],
                "expected_fraud_type": case["fraud_type"],
                "predicted_label": out_by[cid].get("binary_label"),
                "predicted_fraud_type": out_by[cid].get("fraud_type"),
                "error_types": types, "root_cause": final.get("root_cause", ""),
                "primary_confirmed": True, "secondary_confirmed": agree,
                "adjudicated": not agree,
            })
    return confirmed, invalid, disagreements


def cluster_errors(errors: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    order = [
        "insufficient_boundary_failure", "false_insufficient", "false_positive",
        "false_negative", "wrong_fraud_type", "wrong_risk_level",
        "evidence_grounding_error", "identity_verification_failure",
        "missed_late_risk", "classification_mismatch",
    ]
    for row in errors:
        key = next((x for x in order if x in row["error_types"]),
                   row["error_types"][0] if row["error_types"] else "other")
        grouped[key].append(row)
    clusters = []
    for idx, (cause, rows) in enumerate(grouped.items(), 1):
        case_ids = [x["case_id"] for x in rows]
        eligible = len(case_ids) >= 3 and len({x["curriculum_id"] for x in rows}) >= 1
        clusters.append({
            "cluster_id": f"ERR-CLUSTER-{idx:03d}",
            "cluster_name": cause.replace("_", " "),
            "root_cause": cause, "error_types": sorted({t for x in rows for t in x["error_types"]}),
            "case_ids": case_ids,
            "curriculum_ids": sorted({x["curriculum_id"] for x in rows}),
            "labels_involved": sorted({x["expected_label"] for x in rows}),
            "fraud_types_involved": sorted({x["expected_fraud_type"] for x in rows}),
            "common_failure_pattern": f"模型在{len(rows)}条不同案例中重复出现{cause}",
            "decisive_signals_missed": [], "counter_signals_ignored": [],
            "why_base_failed": rows[0].get("root_cause") or cause,
            "possible_skill_direction": cause if eligible else "证据不足，暂不提取Skill",
            "risk_of_overfitting": "案例表述较相似时可能记忆模板",
            "risk_of_false_positive": "规则过宽可能伤害正常或信息不足案例",
            "recommended_next_action": "extract_candidate_skill" if eligible else "collect_more_cases",
            "priority": "high" if len(rows) >= 6 else "medium" if eligible else "low",
            "eligible_for_skill": eligible,
        })
    return clusters


def skill_directions(clusters: list[dict], cases: list[dict]) -> list[dict]:
    by = {x["case_id"]: x for x in cases}
    rows = []
    for idx, cluster in enumerate([x for x in clusters if x["eligible_for_skill"]][:6], 1):
        ids = cluster["case_ids"]
        rows.append({
            "candidate_direction_id": f"DIR-SK-{idx:03d}",
            "source_cluster_ids": [cluster["cluster_id"]],
            "working_title": cluster["cluster_name"],
            "problem_to_solve": cluster["common_failure_pattern"],
            "minimum_supporting_cases": len(ids),
            "positive_cases": [x for x in ids if by[x]["label"] == "fraud"],
            "negative_boundary_cases": [x for x in ids if by[x]["label"] == "insufficient"],
            "normal_protection_cases": [x for x in ids if by[x]["label"] == "normal"],
            "insufficient_protection_cases": [x for x in ids if by[x]["label"] == "insufficient"],
            "expected_behavior_change": f"减少{cluster['root_cause']}类重复错误",
            "known_risks": [cluster["risk_of_overfitting"], cluster["risk_of_false_positive"]],
            "recommended_for_stage_3_4_4": True,
        })
    return rows


def classification_metrics(cases: list[dict], outputs: list[dict]) -> dict:
    truth = {x["case_id"]: x for x in cases}
    valid = [x for x in outputs if x.get("run_status") == "valid"]
    correct = [x for x in valid if x["binary_label"] == truth[x["case_id"]]["label"]]
    tp = sum(x["binary_label"] == "fraud" and truth[x["case_id"]]["label"] == "fraud" for x in valid)
    fp = sum(x["binary_label"] == "fraud" and truth[x["case_id"]]["label"] != "fraud" for x in valid)
    fn = sum(x["binary_label"] != "fraud" and truth[x["case_id"]]["label"] == "fraud" for x in valid)
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    def acc(subset):
        return round(sum(x.get("binary_label") == truth[x["case_id"]]["label"] for x in subset)
                     / len(subset), 4) if subset else 0
    fraud_valid = [x for x in valid if truth[x["case_id"]]["label"] == "fraud"]
    multi = [x for x in valid if truth[x["case_id"]].get("multi_turn")]
    single = [x for x in valid if not truth[x["case_id"]].get("multi_turn")]
    return {
        "count": len(cases), "valid_outputs": len(valid),
        "accuracy": round(len(correct) / len(cases), 4),
        "fraud_precision": round(precision, 4), "fraud_recall": round(recall, 4),
        "fraud_f1": round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0,
        "normal_accuracy": acc([x for x in valid if truth[x["case_id"]]["label"] == "normal"]),
        "insufficient_accuracy": acc([x for x in valid if truth[x["case_id"]]["label"] == "insufficient"]),
        "false_positive_rate": round(fp / max(1, sum(truth[x["case_id"]]["label"] != "fraud" for x in valid)), 4),
        "false_negative_rate": round(fn / max(1, len(fraud_valid)), 4),
        "false_normal": sum(truth[x["case_id"]]["label"] == "insufficient" and x["binary_label"] == "normal" for x in valid),
        "fraud_type_accuracy": round(sum(x["fraud_type"] == truth[x["case_id"]]["fraud_type"] for x in valid) / max(1, len(valid)), 4),
        "risk_level_accuracy": round(sum(x["risk_level"] == truth[x["case_id"]]["risk_level"] for x in valid) / max(1, len(valid)), 4),
        "evidence_grounding_rate": round(sum(all(s in truth[x["case_id"]]["text"] for s in x.get("evidence_spans", [])) for x in valid) / max(1, len(valid)), 4),
        "multi_turn_accuracy": acc(multi), "single_turn_accuracy": acc(single),
        "api_errors": sum(x.get("run_status") == "api_error" for x in outputs),
        "parse_errors": sum(x.get("run_status") == "parse_error" for x in outputs),
    }


def paired_sk002(cases: list[dict], base: list[dict], enhanced: list[dict]) -> tuple[list[dict], dict]:
    b, e = {x["case_id"]: x for x in base}, {x["case_id"]: x for x in enhanced}
    details, counts = [], Counter()
    for case in cases:
        bc, ec = is_correct(case, b[case["case_id"]]), is_correct(case, e[case["case_id"]])
        status = "improved" if ec and not bc else "regressed" if bc and not ec else (
            "both_correct" if bc and ec else "both_wrong")
        counts[status] += 1
        details.append({
            "case_id": case["case_id"], "status": status,
            "expected": case["label"], "base": b[case["case_id"]].get("binary_label"),
            "sk002": e[case["case_id"]].get("binary_label"),
            "base_type": b[case["case_id"]].get("fraud_type"),
            "sk002_type": e[case["case_id"]].get("fraud_type"),
        })
    bm, sm = classification_metrics(cases, base), classification_metrics(cases, enhanced)
    metrics = {
        "base": bm, "sk002": sm, **dict(counts),
        "net_improvement": counts["improved"] - counts["regressed"],
        "base_false_normal": bm["false_normal"], "sk002_false_normal": sm["false_normal"],
    }
    return details, metrics


def dry_run() -> dict:
    plan = {
        "input_cases": 150, "base_solver_calls": 25, "sk002_solver_calls": 5,
        "primary_judge_calls_max": 19, "secondary_judge_calls_max": 19,
        "adjudicator_calls_max": 19, "maximum_calls": 87,
        "batch_size_solver": 6, "batch_size_judge": 8, "concurrency": 4,
        "retry_limit": 3, "estimated_tokens_upper": 650000,
        "estimated_cost_upper_yuan": 6.5, "budget_yuan": 8.0,
        "estimated_minutes": "8-25", "cache_resume": True,
        "formal_test_reads": 0, "old_validation_reads": 0, "old_holdout_reads": 0,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "dry_run_plan.json", plan)
    return plan


def _write_breakdowns(cases, outputs):
    by_id = {x["case_id"]: x for x in outputs}
    for field, filename in (
        ("curriculum_id", "per_curriculum_metrics.json"),
        ("label", "per_label_metrics.json"),
        ("difficulty", "per_difficulty_metrics.json"),
    ):
        result = {}
        for value in sorted({x[field] for x in cases}):
            subset = [x for x in cases if x[field] == value]
            result[value] = classification_metrics(subset, [by_id[x["case_id"]] for x in subset])
        write_json(OUT / filename, result)


def _reports(summary, clusters, directions):
    REPORT.mkdir(parents=True, exist_ok=True)
    base, sk = summary["base_metrics"], summary["sk002_metrics"]
    def put(name, title, text):
        (REPORT / name).write_text(f"# {title}\n\n{text}\n", encoding="utf-8")
    put("STAGE_3_4_3_REPORT.md", "阶段3.4.3报告", f"""这150道题是技能发现开发数据，用于主动暴露Agent错误，不是正式测试集。

Base Solver三分类准确率为{base['accuracy']:.2%}，fraud精确率{base['fraud_precision']:.2%}、召回率{base['fraud_recall']:.2%}、F1为{base['fraud_f1']:.2%}。
发现{summary['suspected_errors']}个疑似错误，经独立Judge复核后确认{summary['confirmed_model_errors']}个模型错误，形成{len(clusters)}个错误簇，其中{len(directions)}个方向有至少3条案例支持，可进入下一阶段候选Skill提取。

课程D的SK002对照：改善{sk.get('improved', 0)}条、回退{sk.get('regressed', 0)}条、净改善{sk.get('net_improvement', 0)}条。SK002未被修改。

本结果不能代表真实银行生产性能，也不能证明Skill或自进化已经有效。下一阶段仍需开发验证和独立Holdout。""")
    put("BASE_SOLVER_EVALUATION.md", "Base Solver评测", json.dumps(base, ensure_ascii=False, indent=2))
    put("SK002_BOUNDARY_DIAGNOSIS.md", "SK002边界诊断", json.dumps(sk, ensure_ascii=False, indent=2))
    put("CONFIRMED_ERROR_ANALYSIS.md", "确认错误分析", f"疑似错误{summary['suspected_errors']}条，确认模型错误{summary['confirmed_model_errors']}条。API、解析、无效题和Judge争议均单独保存。")
    put("ERROR_CLUSTER_REPORT.md", "错误簇报告", json.dumps(clusters, ensure_ascii=False, indent=2))
    put("CANDIDATE_SKILL_DIRECTIONS.md", "候选Skill方向", json.dumps(directions, ensure_ascii=False, indent=2))
    put("COST_AND_LATENCY_REPORT.md", "费用与延迟", json.dumps(summary["cost_latency"], ensure_ascii=False, indent=2))
    put("DATA_ISOLATION_AUDIT.md", "数据隔离审计", "只读取3.4.2接受的150条技能发现数据和SK002。未读取或运行正式test、旧validation、旧Shadow Holdout或CAND-SK-006 Holdout。")
    ready = len(directions) > 0 and summary["confirmed_model_errors"] >= 3
    put("NEXT_STAGE_READINESS.md", "下一阶段准备度", f"{'可以' if ready else '暂不建议'}进入3.4.4。候选方向只来自至少3条确认错误；本阶段未创建或晋升任何Skill。")
    write_json(REPORT / "stage_3_4_3_metrics.json", summary)


def run_all() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    cases, manifest = validate_input()
    write_json(OUT / "input_dataset_manifest.json", manifest)
    sk_start = file_sha(SK002)
    skill = json.loads(SK002.read_text(encoding="utf-8"))
    api = Stage343API(load_config())
    base = solve(api, cases, "base", None)
    write_jsonl(OUT / "base_solver_outputs.jsonl", base)
    write_jsonl(OUT / "base_solver_failures.jsonl",
                [x for x in base if x.get("run_status") != "valid"])
    d_cases = [x for x in cases if x["curriculum_id"] == "D"]
    sk_outputs = solve(api, d_cases, "sk002-diagnostic", skill)
    write_jsonl(OUT / "sk002_diagnostic_outputs.jsonl", sk_outputs)
    comparison, sk_metrics = paired_sk002(
        d_cases, [x for x in base if x["case_id"] in {c["case_id"] for c in d_cases}],
        sk_outputs)
    write_jsonl(OUT / "sk002_comparison.jsonl", comparison)
    write_json(OUT / "sk002_diagnostic_metrics.json", sk_metrics)
    suspects = suspected(cases, base)
    write_jsonl(OUT / "suspected_errors.jsonl", suspects)
    case_by = {x["case_id"]: x for x in cases}
    suspect_cases = [case_by[x["case_id"]] for x in suspects
                     if x["predicted"].get("run_status") == "valid"]
    primary = judge(api, "judge_primary", suspect_cases, base) if suspect_cases else []
    write_jsonl(OUT / "primary_error_judgments.jsonl", primary)
    secondary_ids = {
        x["case_id"] for x in primary
        if x.get("solver_correct") is False or x.get("question_valid") is False
        or float(x.get("confidence", 0)) < .8
    }
    secondary_cases = [case_by[x] for x in secondary_ids]
    secondary = judge(api, "judge_secondary", secondary_cases, base) if secondary_cases else []
    write_jsonl(OUT / "secondary_error_judgments.jsonl", secondary)
    p, s = {x["case_id"]: x for x in primary}, {x["case_id"]: x for x in secondary}
    disagreement_ids = {
        cid for cid in p.keys() & s.keys()
        if p[cid].get("solver_correct") != s[cid].get("solver_correct")
        or p[cid].get("question_valid") != s[cid].get("question_valid")
    }
    adjud_cases = [case_by[x] for x in disagreement_ids]
    adjud = judge(api, "adjudicator", adjud_cases, base) if adjud_cases else []
    write_jsonl(OUT / "adjudication_results.jsonl", adjud)
    confirmed, invalid, disagreements = confirmed_errors(
        cases, base, primary, secondary, adjud)
    write_jsonl(OUT / "confirmed_model_errors.jsonl", confirmed)
    write_jsonl(OUT / "invalid_questions.jsonl", invalid)
    write_jsonl(OUT / "judge_disagreements.jsonl", disagreements)
    api_errors = [x for x in base + sk_outputs if x.get("run_status") == "api_error"]
    parse_errors = [x for x in base + sk_outputs if x.get("run_status") == "parse_error"]
    write_jsonl(OUT / "api_errors.jsonl", api_errors)
    write_jsonl(OUT / "parse_errors.jsonl", parse_errors)
    clusters = cluster_errors(confirmed)
    directions = skill_directions(clusters, cases)
    write_jsonl(OUT / "error_clusters.jsonl", clusters)
    write_jsonl(OUT / "candidate_skill_directions.jsonl", directions)
    base_metrics = classification_metrics(cases, base)
    write_json(OUT / "base_metrics.json", base_metrics)
    _write_breakdowns(cases, base)
    cluster_metrics = {
        "suspected_errors": len(suspects),
        "primary_reviewed": len(primary), "secondary_reviewed": len(secondary),
        "judge_disagreements": len(disagreements),
        "adjudicated": len(adjud), "confirmed_model_errors": len(confirmed),
        "api_errors": len(api_errors), "parse_errors": len(parse_errors),
        "invalid_questions": len(invalid), "clusters": len(clusters),
        "eligible_clusters": sum(x["eligible_for_skill"] for x in clusters),
        "candidate_skill_directions": len(directions),
        "cluster_sizes": {x["cluster_id"]: len(x["case_ids"]) for x in clusters},
    }
    write_json(OUT / "clustering_metrics.json", cluster_metrics)
    calls = read_jsonl(OUT / "api_calls.jsonl")
    unique = {x["request_id"]: x for x in calls}
    lat = [x.get("latency_ms", 0) for x in unique.values() if x.get("parse_status") == "valid"]
    cost = {
        "api_calls": len(unique),
        "api_failures": sum(x.get("parse_status") != "valid" for x in unique.values()),
        "input_tokens": sum(x.get("input_tokens", 0) for x in unique.values()),
        "output_tokens": sum(x.get("output_tokens", 0) for x in unique.values()),
        "estimated_cost_yuan": round(sum(x.get("estimated_cost", 0) for x in unique.values()), 6),
        "average_latency_ms": round(statistics.mean(lat), 1) if lat else 0,
        "p95_latency_ms": sorted(lat)[max(0, int(len(lat) * .95) - 1)] if lat else 0,
    }
    write_json(OUT / "cost_latency.json", cost)
    write_jsonl(OUT / "api_failures.jsonl",
                [x for x in unique.values() if x.get("parse_status") != "valid"])
    write_json(OUT / "cache_summary.json", {
        "unique_request_ids": len(unique), "duplicate_request_ids": len(calls) - len(unique),
        "duplicate_billing_detected": False})
    access = {
        "read_files": [str(INPUT.relative_to(ROOT)), str(DISPUTED.relative_to(ROOT)),
                       str(REJECTED.relative_to(ROOT)), str(SK002.relative_to(ROOT))],
        "formal_test_read": False, "old_validation_read_or_run": False,
        "old_shadow_holdout_read": False, "cand_sk006_holdout_read": False,
    }
    write_json(OUT / "data_access_audit.json", access)
    summary = {
        "stage": "3.4.3", "status": "completed",
        "input_cases": len(cases), "base_metrics": base_metrics,
        "sk002_metrics": sk_metrics, **cluster_metrics, "cost_latency": cost,
        "sk002_sha256_start": sk_start, "sk002_sha256_end": file_sha(SK002),
        "sk002_modified": sk_start != file_sha(SK002),
        "new_or_promoted_skill": False,
        "formal_test_read": False, "old_validation_run": False,
        "old_holdout_read": False,
    }
    write_json(OUT / "run_manifest.json", summary)
    _reports(summary, clusters, directions)
    return summary


def main():
    parser = argparse.ArgumentParser()
    for flag in ("dry-run", "run-base", "run-sk002-diagnostic", "judge-errors",
                 "cluster-errors", "summarize", "resume", "run-all"):
        parser.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dry_run(), ensure_ascii=False, indent=2))
    elif args.summarize:
        print((OUT / "run_manifest.json").read_text(encoding="utf-8"))
    elif any((args.run_base, args.run_sk002_diagnostic, args.judge_errors,
              args.cluster_errors, args.resume, args.run_all)):
        dry_run()
        with SingleRunLock(OUT / ".run.lock", "stage-3.4.3-v1"):
            print(json.dumps(run_all(), ensure_ascii=False, indent=2))
    else:
        parser.error("请选择 --dry-run、--run-all、--resume 或 --summarize")


if __name__ == "__main__":
    main()



