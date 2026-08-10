"""Stage 3.8.2: paired development validation for the six competition Skills."""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .config import ROOT
from .output_schema import normalize_output
from .stage32 import V2API, load_config
from .stage343 import SOLVER_PROMPT
from .storage import read_jsonl, write_json, write_jsonl

LIB = ROOT / "data/skills/library_v1"
ASSIGN = LIB / "skill_case_assignments.jsonl"
DEV = ROOT / "data/splits/dev.jsonl"
S37 = ROOT / "data/self_play/v8/stage_3_7/accepted_development_cases.jsonl"
OUT = ROOT / "data/skill_validation/stage_3_8_2"
REPORT = ROOT / "reports/skill_library/stage_3_8_2"
SKILL_IDS = [f"LIB-SK-{i:03d}" for i in range(1, 7)]
PROJECTION_FIELDS = [
    "skill_id", "display_name", "purpose", "applicable_when", "not_applicable_when",
    "required_input_signals", "optional_input_signals", "decision_steps",
    "positive_risk_signals", "counter_signals", "normal_case_protection",
    "insufficient_boundary", "fraud_recall_protection", "multi_turn_guidance",
    "follow_up_questions", "risk_level_guidance", "conflict_resolution",
    "router_metadata", "prohibited_actions",
]


class API(V2API):
    def __init__(self):
        cfg = load_config()
        cfg["prompt_version"] = "stage3.8.2-v1"
        cfg["models"]["solver"]["temperature"] = 0
        cfg["models"]["solver"]["max_tokens"] = 6500
        cfg["models"]["solver"]["timeout"] = 240
        cfg["models"]["solver"]["retry_count"] = 3
        super().__init__(cfg)
        self.path = OUT / "api_calls_private.jsonl"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_cases() -> dict[str, dict]:
    result = {}
    for row in read_jsonl(DEV):
        result[row["case_id"]] = {
            **row, "label": row["binary_label"],
            "dialogue_turns": row.get("conversation", []), "multi_turn": bool(row.get("conversation")),
            "source_dataset": "dev_120",
        }
    for row in read_jsonl(S37):
        result[row["case_id"]] = {**row, "source_dataset": "stage_3_7_dual_judge_accepted"}
    return result


def load_skills() -> tuple[dict[str, dict], dict]:
    skills, hashes, projections = {}, {}, {}
    for sid in SKILL_IDS:
        path = LIB / f"{sid.replace('-', '_')}.json"
        hashes[sid] = sha(path)
        skill = json.loads(path.read_text(encoding="utf-8"))
        skills[sid] = skill
        projection = {k: skill[k] for k in PROJECTION_FIELDS}
        projection["character_count"] = len(json.dumps(projection, ensure_ascii=False))
        projection["estimated_tokens"] = round(projection["character_count"] / 1.8)
        projections[sid] = projection
    return skills, {"before": hashes, "runtime_projections": projections}


def prepare() -> tuple[dict, dict, dict, dict]:
    cases, assignments = load_cases(), read_jsonl(ASSIGN)
    dev_ids = sorted({x["case_id"] for x in assignments if x["data_role"] == "development_validation"})
    conflict_ids = sorted({x["case_id"] for x in assignments if x["data_role"] == "conflict_validation"})
    construction_ids = sorted({x["case_id"] for x in assignments if x["data_role"] == "construction_support"})
    per_skill, probes = {}, {}
    for sid in SKILL_IDS:
        primary = sorted({x["case_id"] for x in assignments if x["primary_skill_id"] == sid and x["data_role"] == "development_validation"})
        unsuitable = sorted({x["case_id"] for x in assignments if x["data_role"] == "development_validation" and x["primary_skill_id"] != sid and sid not in x.get("secondary_skill_ids", []) and x["case_id"] not in primary})[:3]
        per_skill[sid] = primary + unsuitable
        probes[sid] = {"applicable_case_ids": primary, "non_applicable_case_ids": unsuitable}
    if set(construction_ids) & (set(dev_ids) | set(conflict_ids)):
        raise RuntimeError("data_role_leakage")
    for cid in set(dev_ids + conflict_ids):
        if cid not in cases:
            raise RuntimeError("missing_case:" + cid)
    manifest = {"development_case_ids": dev_ids, "development_count": len(dev_ids), "conflict_case_ids": conflict_ids, "conflict_count": len(conflict_ids), "construction_excluded_count": len(construction_ids), "formal_test_read": False, "validation_read": False, "holdout_read": False}
    return cases, per_skill, probes, manifest


def system_prompt(bundle: list[dict]) -> str:
    prompt = SOLVER_PROMPT + "\n所有版本遵守相同规则。只使用输入中明确提供的文本、对话和模拟信号；不得假设可访问银行内部字段；生成式模型不得单独冻结账户。"
    if bundle:
        prompt += "\n本次加载以下运行时Skill。仅在适用条件和所需信号满足时使用，不适用时不得强行套用：\n" + json.dumps(bundle, ensure_ascii=False)
        prompt += "\nskills_loaded必须严格返回：" + json.dumps([x["skill_id"] for x in bundle], ensure_ascii=False)
    else:
        prompt += "\n本次不加载Skill，skills_loaded必须是空数组。"
    return prompt


def solve_batch(api: API, cases: list[dict], variant: str, bundle: list[dict], index: int) -> list[dict]:
    expected = [x["skill_id"] for x in bundle]
    items = [{"task_id": x["case_id"], "text": x["text"], "dialogue_turns": x.get("dialogue_turns", x.get("conversation", [])), "transaction_context": x.get("transaction_context", {}), "terminal_risk_signals": x.get("terminal_risk_signals", []), "account_risk_signals": x.get("account_risk_signals", [])} for x in cases]
    call = api.call("solver", system_prompt(bundle), {"task_id": f"s382-{variant}-{index:03d}", "items": items})
    if call.get("parse_status") != "valid":
        return [{"case_id": x["case_id"], "task_id": x["case_id"], "run_status": "api_error", "error_type": call.get("error_type", "api_error"), "skills_loaded": expected, "request_id": call.get("request_id")} for x in cases]
    answers = {x.get("task_id") or x.get("case_id"): x for x in (call.get("parsed_response") or {}).get("answers", [])}
    out = []
    for case in cases:
        raw = answers.get(case["case_id"])
        if not raw:
            out.append({"case_id": case["case_id"], "task_id": case["case_id"], "run_status": "parse_error", "validation_errors": ["missing_batch_answer"], "skills_loaded": expected, "request_id": call["request_id"]})
            continue
        raw = dict(raw)
        repairs = []
        # skills_loaded describes what the runner injected, even if the model decides
        # that the Skill is not applicable. Repair this transport metadata only.
        if raw.get("skills_loaded") != expected:
            raw["skills_loaded"] = expected; repairs.append("skills_loaded_from_runner")
        full_input = case["text"] + "\n" + json.dumps({"dialogue_turns": case.get("dialogue_turns", case.get("conversation", [])), "transaction_context": case.get("transaction_context", {}), "terminal_risk_signals": case.get("terminal_risk_signals", []), "account_risk_signals": case.get("account_risk_signals", [])}, ensure_ascii=False)
        spans = raw.get("evidence_spans", [])
        if isinstance(spans, list):
            grounded = [x for x in spans if isinstance(x, str) and x in full_input]
            if grounded != spans:
                raw["evidence_spans"] = grounded; repairs.append("drop_ungrounded_evidence_span")
        normalized = normalize_output(raw, expected_task_id=case["case_id"], source_text=full_input, expected_skills=expected)
        value = normalized.value or {"task_id": case["case_id"], "skills_loaded": expected}
        value.update({"case_id": case["case_id"], "run_status": "valid" if not normalized.errors else "parse_error", "validation_errors": normalized.errors, "format_repairs": repairs, "request_id": call["request_id"]})
        out.append(value)
    return out


def solve_variant(api: API, case_ids: list[str], cases: dict, variant: str, bundle: list[dict]) -> list[dict]:
    source = [cases[x] for x in sorted(set(case_ids))]
    batches = [source[i:i + 6] for i in range(0, len(source), 6)]
    output = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(solve_batch, api, batch, variant, bundle, i) for i, batch in enumerate(batches)]
        for future in as_completed(futures):
            output.extend(future.result())
    return sorted(output, key=lambda x: x["case_id"])


def correct(case: dict, pred: dict) -> bool:
    return pred.get("run_status") == "valid" and pred.get("binary_label") == case["label"]


def macro_f1(cases: list[dict], by: dict) -> float:
    scores = []
    for label in ("fraud", "normal", "insufficient"):
        tp = sum(x["label"] == label and by[x["case_id"]].get("binary_label") == label for x in cases)
        fp = sum(x["label"] != label and by[x["case_id"]].get("binary_label") == label for x in cases)
        fn = sum(x["label"] == label and by[x["case_id"]].get("binary_label") != label for x in cases)
        scores.append(2 * tp / max(1, 2 * tp + fp + fn))
    return round(statistics.mean(scores), 4)


def measure(case_ids: list[str], cases: dict, predictions: list[dict], base: list[dict]) -> dict:
    by, bb = {x["case_id"]: x for x in predictions}, {x["case_id"]: x for x in base}
    selected = [cases[x] for x in case_ids if x in by and x in bb]
    valid = [x for x in selected if by[x["case_id"]].get("run_status") == "valid"]
    fraud = [x for x in valid if x["label"] == "fraud"]; normal = [x for x in valid if x["label"] == "normal"]; insuff = [x for x in valid if x["label"] == "insufficient"]
    hard = [x for x in valid if str(x.get("difficulty", "")).lower() == "hard"]; multi = [x for x in valid if x.get("multi_turn") or x.get("dialogue_turns") or x.get("conversation")]
    comparable = [x for x in selected if by[x["case_id"]].get("run_status") == "valid" and bb[x["case_id"]].get("run_status") == "valid"]
    improved = [x["case_id"] for x in comparable if not correct(x, bb[x["case_id"]]) and correct(x, by[x["case_id"]])]
    regressed = [x["case_id"] for x in comparable if correct(x, bb[x["case_id"]]) and not correct(x, by[x["case_id"]])]
    return {"case_count": len(selected), "valid_count": len(valid), "label_counts": dict(Counter(x["label"] for x in valid)), "base_correct_count": sum(correct(x, bb[x["case_id"]]) for x in comparable), "skill_correct_count": sum(correct(x, by[x["case_id"]]) for x in comparable), "valid_output_rate": round(len(valid) / max(1, len(selected)), 4), "accuracy": round(sum(correct(x, by[x["case_id"]]) for x in valid) / max(1, len(valid)), 4), "macro_f1": macro_f1(valid, by), "fraud_recall": round(sum(by[x["case_id"]].get("binary_label") == "fraud" for x in fraud) / max(1, len(fraud)), 4), "normal_false_positive_rate": round(sum(by[x["case_id"]].get("binary_label") == "fraud" for x in normal) / max(1, len(normal)), 4), "insufficient_accuracy": round(sum(correct(x, by[x["case_id"]]) for x in insuff) / max(1, len(insuff)), 4), "fraud_type_accuracy": round(sum(by[x["case_id"]].get("fraud_type") == x.get("fraud_type") for x in valid) / max(1, len(valid)), 4), "risk_level_accuracy": round(sum(by[x["case_id"]].get("risk_level") == x.get("risk_level") for x in valid) / max(1, len(valid)), 4), "hard_accuracy": round(sum(correct(x, by[x["case_id"]]) for x in hard) / max(1, len(hard)), 4), "multi_turn_accuracy": round(sum(correct(x, by[x["case_id"]]) for x in multi) / max(1, len(multi)), 4), "api_error_rate": round((len(selected) - len(valid)) / max(1, len(selected)), 4), "improved": len(improved), "regressed": len(regressed), "net_improvement": len(improved) - len(regressed), "improved_case_ids": improved, "regressed_case_ids": regressed, "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."}


def cost() -> dict:
    rows = read_jsonl(OUT / "api_calls_private.jsonl") if (OUT / "api_calls_private.jsonl").exists() else []
    current = {x["request_id"]: x for x in rows}.values(); valid = [x for x in current if x.get("parse_status") == "valid"]
    lat = sorted(x.get("latency_ms", 0) for x in valid)
    return {"api_calls": len(list(current)), "api_failures": len(list(current)) - len(valid), "input_tokens": sum(x.get("input_tokens", 0) for x in current), "output_tokens": sum(x.get("output_tokens", 0) for x in current), "estimated_cost_yuan": round(sum(x.get("estimated_cost", 0) for x in current), 6), "average_latency_ms": round(statistics.mean(lat), 1) if lat else 0, "p95_latency_ms": lat[max(0, int(.95 * len(lat)) - 1)] if lat else 0, "budget_limit_yuan": 5}


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True); REPORT.mkdir(parents=True, exist_ok=True)
    skills, skill_meta = load_skills(); before = skill_meta["before"]; projections = skill_meta["runtime_projections"]
    cases, per_skill, probes, inputs = prepare(); write_json(OUT / "input_case_manifest.json", inputs); write_json(OUT / "runtime_skill_projections.json", projections); write_json(OUT / "non_applicable_probe_manifest.json", probes)
    api = API(); all_eval = sorted(set(inputs["development_case_ids"] + inputs["conflict_case_ids"]))
    base = solve_variant(api, all_eval, cases, "base", []); write_jsonl(OUT / "base_outputs.jsonl", base)
    outputs, metrics, paired, improved, regressed, engineering = {}, {}, [], [], [], []
    for sid in SKILL_IDS:
        bundle = [{k: v for k, v in projections[sid].items() if k not in {"character_count", "estimated_tokens"}}]
        out = solve_variant(api, per_skill[sid], cases, sid.lower().replace("-", "_"), bundle); outputs[sid] = out; write_jsonl(OUT / f"{sid.replace('-', '_')}_outputs.jsonl", out)
        applicable = probes[sid]["applicable_case_ids"]; nonapp = probes[sid]["non_applicable_case_ids"]
        item = measure(applicable, cases, out, base); item["non_applicable"] = measure(nonapp, cases, out, base); metrics[sid] = item
        om, bm = {x["case_id"]: x for x in out}, {x["case_id"]: x for x in base}
        for cid in per_skill[sid]:
            c, p, b = cases[cid], om[cid], bm[cid]
            state = "api_or_parse_error" if p.get("run_status") != "valid" or b.get("run_status") != "valid" else "both_correct" if correct(c, p) and correct(c, b) else "base_wrong_skill_correct" if correct(c, p) else "base_correct_skill_wrong" if correct(c, b) else "both_wrong"
            row = {"case_id": cid, "skill_id": sid, "data_role": "development_validation", "reference_label": c["label"], "base_output": b, "skill_output": p, "comparison": state, "hard": str(c.get("difficulty", "")).lower() == "hard", "multi_turn": bool(c.get("multi_turn") or c.get("conversation")), "missing_required_signal": any(not c.get(x) for x in skills[sid]["required_input_signals"] if x != "text")}
            paired.append(row)
            if state == "base_wrong_skill_correct": improved.append(row)
            if state == "base_correct_skill_wrong": regressed.append(row)
            if state == "api_or_parse_error": engineering.append(row)
    all_bundle = [{k: v for k, v in projections[sid].items() if k not in {"character_count", "estimated_tokens"}} for sid in SKILL_IDS]
    all_out = solve_variant(api, all_eval, cases, "all_skills", all_bundle); write_jsonl(OUT / "all_skill_outputs.jsonl", all_out)
    all_metrics = {"development": measure(inputs["development_case_ids"], cases, all_out, base), "conflict": measure(inputs["conflict_case_ids"], cases, all_out, base)}
    decisions = []
    for sid, m in metrics.items():
        if m["valid_output_rate"] < .95: decision = "observe"
        elif m["net_improvement"] > 0 and m["non_applicable"]["net_improvement"] >= 0 and m["normal_false_positive_rate"] <= .05: decision = "retain_for_router"
        elif m["improved"] > 0 and m["regressed"] > m["improved"]: decision = "revise"
        elif m["improved"] == 0 and m["regressed"] == 0: decision = "observe"
        else: decision = "revise"
        decisions.append({"skill_id": sid, "decision": decision, "accepted": False, "reason": f"development improved={m['improved']}, regressed={m['regressed']}, valid_rate={m['valid_output_rate']}"})
    c = cost(); after = {sid: sha(LIB / f"{sid.replace('-', '_')}.json") for sid in SKILL_IDS}; hashes = {"before": before, "after": after, "unchanged": before == after}; write_json(OUT / "skill_hash_manifest.json", hashes)
    write_json(OUT / "per_skill_metrics.json", metrics); write_json(OUT / "all_skill_metrics.json", all_metrics); write_jsonl(OUT / "paired_comparisons.jsonl", paired); write_jsonl(OUT / "improved_cases.jsonl", improved); write_jsonl(OUT / "regression_cases.jsonl", regressed); write_jsonl(OUT / "engineering_errors.jsonl", engineering); write_json(OUT / "skill_decisions.json", {"decisions": decisions, "accepted_skill_created": False}); write_json(OUT / "cost_latency.json", c)
    raw = read_jsonl(OUT / "api_calls_private.jsonl"); write_jsonl(OUT / "api_failures.jsonl", [{"request_id": x.get("request_id"), "task_id": x.get("task_id"), "agent_role": x.get("agent_role"), "error_type": x.get("error_type")} for x in raw if x.get("parse_status") != "valid"]); write_json(OUT / "cache_summary.json", {"unique_request_ids": len({x.get('request_id') for x in raw}), "successful_results_cached": True, "raw_api_log_private": True})
    isolation = {**inputs, "construction_used_for_performance": False, "test_read": False, "challenger_called": False, "new_cases_generated": 0, "skills_modified": not hashes["unchanged"], "accepted_skill_created": False}; write_json(OUT / "data_access_audit.json", isolation)
    repaired = sum(bool(x.get("format_repairs")) for group in [base, all_out, *outputs.values()] for x in group)
    summary = {"stage": "3.8.2", "status": "completed_with_limitations" if engineering else "completed", "scope": "small development validation, not formal test", "base_metrics": measure(inputs["development_case_ids"], cases, base, base), "per_skill_metrics": metrics, "all_skill_metrics": all_metrics, "decisions": decisions, "cost": c, "format_repair_count": repaired, "format_repair_policy": "Only runner-known skills_loaded metadata and ungrounded evidence spans were repaired; labels were never changed.", "quality": {"skill_count": 6, "hashes_unchanged": hashes["unchanged"], "construction_excluded": True, "formal_test_sealed": True, "budget_ok": c["estimated_cost_yuan"] <= 5, "accepted_skill_created": False}}
    write_json(OUT / "run_manifest.json", summary)
    reports = {"STAGE_3_8_2_REPORT": summary, "PER_SKILL_VALIDATION_REPORT": metrics, "ALL_SKILL_INTERFERENCE_REPORT": all_metrics, "IMPROVEMENT_AND_REGRESSION_ANALYSIS": {"improved_count": len(improved), "regressed_count": len(regressed), "engineering_error_count": len(engineering)}, "COST_AND_LATENCY_REPORT": c, "DATA_ISOLATION_AUDIT": isolation, "NEXT_STAGE_RECOMMENDATION": {"decisions": decisions, "router_ready_candidates": [x["skill_id"] for x in decisions if x["decision"] == "retain_for_router"], "do_not_expand_without_diagnosis": True}}
    for name, obj in reports.items():
        (REPORT / f"{name}.md").write_text("# " + name.replace("_", " ") + "\n\n```json\n" + json.dumps(obj, ensure_ascii=False, indent=2) + "\n```\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--run", action="store_true"); parser.add_argument("--dry-run", action="store_true"); args = parser.parse_args()
    if args.dry_run:
        cases, per_skill, probes, inputs = prepare(); print(json.dumps({"development": inputs["development_count"], "conflict": inputs["conflict_count"], "per_skill": {k: len(v) for k, v in per_skill.items()}, "planned_variants": 8, "budget_limit_yuan": 5}, ensure_ascii=False, indent=2))
    elif args.run: print(json.dumps(run(), ensure_ascii=False, indent=2))
    else: parser.print_help()


if __name__ == "__main__":
    main()
