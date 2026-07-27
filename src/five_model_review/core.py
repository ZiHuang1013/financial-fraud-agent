from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import random
import re
import statistics
import threading
import time
import uuid
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.detector.llm_client import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "reviews" / "five_model_pilot"
REPORTS = ROOT / "reports" / "data_review"
PROMPT = ROOT / "prompts" / "review" / "five_model_reviewer_system_v1.txt"
CONFIG = ROOT / "configs" / "five_model_review.example.yaml"
SEED = 20260727
LABELS = {"fraud", "normal", "insufficient"}
TYPES = {
    "impersonated_customer_service", "fake_investment", "task_rebate",
    "impersonated_acquaintance_or_leader", "impersonated_law_enforcement",
    "loan_or_credit", "phishing_or_account_takeover", "ticket_game_virtual_goods",
    "romance_or_trust_fraud", "ai_impersonation", "other_fraud", "normal", "insufficient",
}
RISKS = {"low", "medium", "high"}
SUFFICIENCY = {"sufficient", "insufficient", "disputed"}
WRITE_LOCK = threading.Lock()


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    tmp.replace(path)


def load_config(path: Path = CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def source_map() -> dict[str, dict]:
    return {x["source_id"]: x for x in read_jsonl(ROOT / "data" / "sources" / "source_registry.jsonl")}


def build_pilot() -> list[dict]:
    review_rows = read_jsonl(ROOT / "data" / "reviews" / "ai_dual_review" / "review_subset.jsonl")
    by_id = {x["case_id"]: x for x in review_rows}
    disputed_ids = [x["case_id"] for x in read_jsonl(ROOT / "data" / "reviews" / "ai_dual_review" / "human_review_queue.jsonl")]
    agreed_ids = [x["case_id"] for x in read_jsonl(ROOT / "data" / "reviews" / "ai_dual_review" / "agreed_cases.jsonl")]
    rng = random.Random(SEED)

    selected = list(disputed_ids)
    remaining = [by_id[x] for x in agreed_ids if x in by_id and x not in selected and by_id[x].get("split") != "test"]

    def choose(pool: list[dict], n: int) -> list[dict]:
        pool = pool[:]
        rng.shuffle(pool)
        chosen, labels = [], Counter()
        while pool and len(chosen) < n:
            pool.sort(key=lambda x: (labels[x.get("binary_label")], x.get("case_id")))
            item = pool.pop(0)
            chosen.append(item)
            labels[item.get("binary_label")] += 1
        return chosen

    easy_pool = [x for x in remaining if x.get("probe_type") == "easy" or x.get("difficulty") == "easy"]
    easy = choose(easy_pool, 8)
    easy_ids = {x["case_id"] for x in easy}
    hard_pool = [x for x in remaining if x["case_id"] not in easy_ids and
                 (x.get("probe_type") == "hard" or x.get("difficulty") == "hard" or
                  x.get("binary_label") in {"normal", "insufficient"})]
    hard = choose(hard_pool, 8)
    selected.extend(x["case_id"] for x in easy + hard)
    if len(selected) != 50 or len(set(selected)) != 50:
        raise ValueError(f"pilot selection expected 50 unique cases, got {len(selected)}/{len(set(selected))}")

    reasons = {x: "dual_model_dispute" for x in disputed_ids}
    reasons.update({x["case_id"]: "stratified_easy_agreed" for x in easy})
    reasons.update({x["case_id"]: "stratified_hard_or_boundary_agreed" for x in hard})
    rows = []
    for cid in selected:
        row = dict(by_id[cid])
        row["selection_reason"] = reasons[cid]
        rows.append(row)
    write_jsonl(OUT / "pilot_subset.jsonl", rows)
    build_manifest(rows)
    return rows


def build_manifest(rows: list[dict]) -> None:
    sources = source_map()
    fields = ["case_id", "split", "binary_label_original", "fraud_type_original", "risk_level_original",
              "construction_type", "source_type", "source_url", "is_real_case", "is_synthetic",
              "is_hard_probe", "is_easy_probe", "is_sk002", "selection_reason"]
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "pilot_manifest.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            src = sources.get(row.get("source_id"), {})
            ct = row.get("construction_type", "")
            writer.writerow({
                "case_id": row["case_id"], "split": row.get("split", ""),
                "binary_label_original": row.get("binary_label", ""),
                "fraud_type_original": row.get("fraud_type", ""),
                "risk_level_original": row.get("risk_level", ""),
                "construction_type": ct, "source_type": src.get("source_type", ""),
                "source_url": src.get("url", ""),
                "is_real_case": ct == "public_case_rewritten",
                "is_synthetic": ct in {"synthetic", "controlled_synthetic"},
                "is_hard_probe": row.get("probe_type") == "hard" or row.get("difficulty") == "hard",
                "is_easy_probe": row.get("probe_type") == "easy" or row.get("difficulty") == "easy",
                "is_sk002": row["case_id"].startswith("SK2-"), "selection_reason": row["selection_reason"],
            })


def validate_vote(vote: dict, text: str, case_id: str) -> tuple[dict, list[str]]:
    errors = []
    required = {"case_id", "binary_label", "fraud_type", "risk_level", "evidence_sufficiency",
                "evidence_spans", "reason", "quality_flags", "source_claim_supported", "confidence"}
    if missing := required - set(vote):
        errors.append("missing:" + ",".join(sorted(missing)))
    if vote.get("case_id") != case_id: errors.append("case_id_mismatch")
    if vote.get("binary_label") not in LABELS: errors.append("bad_label")
    if vote.get("fraud_type") not in TYPES: errors.append("bad_type")
    if vote.get("risk_level") not in RISKS: errors.append("bad_risk")
    if vote.get("evidence_sufficiency") not in SUFFICIENCY: errors.append("bad_sufficiency")
    label, ftype = vote.get("binary_label"), vote.get("fraud_type")
    if label == "fraud" and ftype in {"normal", "insufficient"}: errors.append("label_type_conflict")
    if label in {"normal", "insufficient"} and ftype != label: errors.append("label_type_conflict")
    spans = vote.get("evidence_spans")
    if not isinstance(spans, list): errors.append("bad_evidence_spans")
    elif any(not isinstance(x, str) or x not in text for x in spans): errors.append("evidence_not_in_text")
    try:
        if not 0 <= float(vote.get("confidence")) <= 1: errors.append("bad_confidence")
    except (TypeError, ValueError): errors.append("bad_confidence")
    if not isinstance(vote.get("quality_flags"), list): errors.append("bad_quality_flags")
    return vote, errors


def parse_json(content: str) -> dict:
    cleaned = content.strip().replace("```json", "").replace("```", "").strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("json_object_not_found")
    return json.loads(cleaned[start:end + 1])


def source_quality_flags(case: dict) -> list[str]:
    flags = []
    if case.get("construction_type") == "public_case_rewritten":
        src = source_map().get(case.get("source_id"), {})
        required = ["url", "title", "publisher", "publish_date", "access_date"]
        if any(not src.get(k) for k in required) or not case.get("fact_alignment"):
            flags.append("missing_source_traceability")
        if src.get("verification_status") != "verified":
            flags.append("source_unverified")
    return flags


def request_vote(case: dict, model_cfg: dict, prompt: str, dry_run: bool = False) -> dict:
    load_dotenv()
    key = os.getenv(model_cfg["api_key_env"], "")
    base = os.getenv(model_cfg.get("base_url_env", "CHATANYWHERE_BASE_URL"),
                     "https://api.chatanywhere.tech/v1").rstrip("/")
    request_id = hashlib.sha256(f'{case["case_id"]}|{model_cfg["reviewer_id"]}|five-model-review-v1'.encode()).hexdigest()[:24]
    user = json.dumps({"case_id": case["case_id"], "text": case["text"]}, ensure_ascii=False)
    estimated_input = math.ceil((len(prompt) + len(user)) / 2)
    if dry_run:
        return {"request_id": request_id, "case_id": case["case_id"], "reviewer_id": model_cfg["reviewer_id"],
                "requested_model": model_cfg["model"], "estimated_input_tokens": estimated_input}
    if not key:
        raise RuntimeError(f'missing_api_key_env:{model_cfg["api_key_env"]}')

    payload = {"model": model_cfg["model"], "messages": [{"role": "system", "content": prompt},
               {"role": "user", "content": user}], "temperature": model_cfg["temperature"],
               "max_tokens": model_cfg["max_tokens"]}
    last_error = None
    last_raw_response = ""
    last_latency_ms = 0
    for attempt in range(model_cfg["retry_count"]):
        started = time.perf_counter()
        try:
            req = Request(base + "/chat/completions",
                          data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                          headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                   "X-Request-ID": request_id}, method="POST")
            with urlopen(req, timeout=model_cfg["timeout"]) as response:
                raw_text = response.read().decode("utf-8")
            raw = json.loads(raw_text)
            message = raw["choices"][0]["message"]
            content = message.get("content") or message.get("reasoning_content") or ""
            last_raw_response = content
            vote = parse_json(content)
            vote, errors = validate_vote(vote, case["text"], case["case_id"])
            if errors:
                raise ValueError("|".join(errors))
            usage = raw.get("usage", {})
            inp = int(usage.get("prompt_tokens", estimated_input))
            out = int(usage.get("completion_tokens", math.ceil(len(content) / 2)))
            return {
                "run_id": str(uuid.uuid4()), "request_id": request_id, "case_id": case["case_id"],
                "reviewer_id": model_cfg["reviewer_id"], "provider": model_cfg["provider"],
                "requested_model": model_cfg["model"], "returned_model": raw.get("model", ""),
                "prompt_version": "five-model-review-v1", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "temperature": model_cfg["temperature"], "raw_response": content,
                "parsed_response": vote, "parse_status": "valid", "retry_count": attempt,
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "input_tokens": inp, "output_tokens": out,
                "estimated_cost": round(inp / 1000 * model_cfg["input_price_yuan_per_1k"] +
                                        out / 1000 * model_cfg["output_price_yuan_per_1k"], 6),
                "error_type": "", "source_quality_flags": source_quality_flags(case),
            }
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            last_latency_ms = round((time.perf_counter() - started) * 1000)
            last_error = f"{type(exc).__name__}:{exc}"
            if attempt + 1 < model_cfg["retry_count"]:
                time.sleep(min(2 ** attempt, 8))
    return {
        "run_id": str(uuid.uuid4()), "request_id": request_id, "case_id": case["case_id"],
        "reviewer_id": model_cfg["reviewer_id"], "provider": model_cfg["provider"],
        "requested_model": model_cfg["model"], "returned_model": "", "prompt_version": "five-model-review-v1",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "temperature": model_cfg["temperature"],
        "raw_response": last_raw_response, "parsed_response": None, "parse_status": "failed",
        "retry_count": model_cfg["retry_count"], "latency_ms": last_latency_ms, "input_tokens": 0, "output_tokens": 0,
        "estimated_cost": 0, "error_type": last_error or "unknown", "source_quality_flags": source_quality_flags(case),
    }


def run_reviews(resume: bool = True, dry_run: bool = False) -> list[dict]:
    cases = build_pilot()
    config = load_config()
    models = [x for x in config["models"] if x.get("enabled")]
    prompt = PROMPT.read_text(encoding="utf-8")
    out_file = OUT / ("dry_run_plan.jsonl" if dry_run else "model_votes.jsonl")
    existing_rows = read_jsonl(out_file) if resume else []
    existing = {(x["case_id"], x["reviewer_id"]): x for x in existing_rows
                if dry_run or x.get("parse_status") == "valid"}
    tasks = [(case, model) for case in cases for model in models
             if (case["case_id"], model["reviewer_id"]) not in existing]
    if dry_run:
        rows = existing_rows + [request_vote(c, m, prompt, True) for c, m in tasks]
        rows.sort(key=lambda x: (x["case_id"], x["reviewer_id"]))
        write_jsonl(out_file, rows)
        return rows
    with ThreadPoolExecutor(max_workers=config["global_concurrency"]) as pool:
        futures = {pool.submit(request_vote, case, model, prompt, False): (case, model) for case, model in tasks}
        for future in as_completed(futures):
            result = future.result()
            existing[(result["case_id"], result["reviewer_id"])] = result
            with WRITE_LOCK:
                write_jsonl(out_file, sorted(existing.values(), key=lambda x: (x["case_id"], x["reviewer_id"])))
            print(f'{result["case_id"]}/{result["reviewer_id"]}: {result["parse_status"]}', flush=True)
    return sorted(existing.values(), key=lambda x: (x["case_id"], x["reviewer_id"]))


def majority(items: list[str]) -> tuple[str | None, int, dict]:
    counts = Counter(items)
    if not counts:
        return None, 0, {}
    value, count = counts.most_common(1)[0]
    return value, count, dict(counts)


def aggregate(votes: list[dict] | None = None) -> list[dict]:
    votes = votes if votes is not None else read_jsonl(OUT / "model_votes.jsonl")
    cases = {x["case_id"]: x for x in read_jsonl(OUT / "pilot_subset.jsonl")}
    grouped = defaultdict(list)
    for row in votes:
        if row.get("parse_status") == "valid":
            grouped[row["case_id"]].append(row)
    results = []
    for cid, case in cases.items():
        rows = grouped[cid]
        parsed = [x["parsed_response"] for x in rows]
        label, label_n, label_votes = majority([x["binary_label"] for x in parsed])
        ftype, type_n, type_votes = majority([x["fraud_type"] for x in parsed])
        risk, risk_n, risk_votes = majority([x["risk_level"] for x in parsed])
        suff, suff_n, suff_votes = majority([x["evidence_sufficiency"] for x in parsed])
        valid = len(rows)
        if valid < 4: agreement = "invalid_or_incomplete"
        elif label_n == 5: agreement = "unanimous"
        elif label_n == 4: agreement = "strong_majority"
        elif label_n == 3: agreement = "weak_majority"
        else: agreement = "invalid_or_incomplete"
        flags = set(source_quality_flags(case))
        for row in rows:
            returned = row["returned_model"]
            requested = row["requested_model"]
            snapshot_alias = returned.startswith(requested + "-20")
            if returned and returned != requested and not snapshot_alias:
                flags.add("returned_model_mismatch")
        reasons = []
        if agreement in {"weak_majority", "invalid_or_incomplete"}: reasons.append(agreement)
        if label == "insufficient": reasons.append("insufficient_label")
        if type_n < 4: reasons.append("type_below_4")
        if risk_n < 4: reasons.append("risk_below_4")
        if suff_n < 4 or suff != "sufficient": reasons.append("evidence_disputed")
        reasons.extend(sorted(flags))
        action = "human_review" if reasons else "auto_candidate"
        results.append({
            "case_id": cid, "valid_votes": valid, "agreement": agreement,
            "binary_label": label, "binary_label_count": label_n, "binary_label_votes": label_votes,
            "fraud_type": ftype, "fraud_type_count": type_n, "fraud_type_votes": type_votes,
            "risk_level": risk, "risk_level_count": risk_n, "risk_level_votes": risk_votes,
            "evidence_sufficiency": suff, "evidence_sufficiency_count": suff_n,
            "evidence_sufficiency_votes": suff_votes, "quality_flags": sorted(flags),
            "routing_reasons": sorted(set(reasons)), "final_action": action,
            "selection_reason": case.get("selection_reason"),
        })
    write_jsonl(OUT / "aggregated_votes.jsonl", results)
    write_jsonl(OUT / "human_review_queue.jsonl", [x for x in results if x["final_action"] == "human_review"])
    write_jsonl(OUT / "auto_candidate_queue.jsonl", [x for x in results if x["final_action"] == "auto_candidate"])
    write_jsonl(OUT / "api_failures.jsonl", [x for x in votes if x.get("parse_status") != "valid"])
    return results


def normalize_text(text: str) -> str:
    return re.sub(r"[\W_]+", "", text, flags=re.UNICODE).lower()


def ngrams(text: str, n: int = 3) -> set[str]:
    t = normalize_text(text)
    return {t[i:i+n] for i in range(max(0, len(t)-n+1))}


def duplicate_report(rows: list[dict] | None = None) -> dict:
    rows = rows or read_jsonl(OUT / "pilot_subset.jsonl")
    exact, normalized, near = [], [], []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if a["text"] == b["text"]: exact.append([a["case_id"], b["case_id"]])
            elif normalize_text(a["text"]) == normalize_text(b["text"]):
                normalized.append([a["case_id"], b["case_id"]])
            else:
                ga, gb = ngrams(a["text"]), ngrams(b["text"])
                sim = len(ga & gb) / max(1, len(ga | gb))
                if sim >= 0.85: near.append({"cases": [a["case_id"], b["case_id"]], "jaccard": round(sim, 4)})
    groups = defaultdict(list)
    for row in rows: groups[row.get("source_group_id", "")].append((row["case_id"], row.get("split")))
    cross = {k: v for k, v in groups.items() if k and len({x[1] for x in v}) > 1}
    report = {"exact_duplicate_groups": exact, "normalized_duplicate_groups": normalized,
              "near_duplicate_pairs": near, "source_group_cross_split": cross, "sealed_test_included": any(x.get("split") == "test" for x in rows)}
    (OUT / "duplicate_leakage_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def fleiss_kappa(votes: list[dict], categories: list[str]) -> float | None:
    grouped = defaultdict(list)
    for row in votes:
        if row.get("parse_status") == "valid":
            grouped[row["case_id"]].append(row["parsed_response"]["binary_label"])
    matrix = [[vals.count(c) for c in categories] for vals in grouped.values() if len(vals) == 5]
    if not matrix: return None
    n, N = 5, len(matrix)
    p = [sum(row[j] for row in matrix) / (N * n) for j in range(len(categories))]
    p_bar = sum((sum(x*x for x in row)-n)/(n*(n-1)) for row in matrix)/N
    p_e = sum(x*x for x in p)
    return round((p_bar-p_e)/(1-p_e), 6) if p_e != 1 else 1.0


def metrics(votes: list[dict], aggregated: list[dict]) -> dict:
    valid = [x for x in votes if x.get("parse_status") == "valid"]
    lat = [x["latency_ms"] for x in valid]
    agreements = Counter(x["agreement"] for x in aggregated)
    by_model = {}
    for rid in sorted({x["reviewer_id"] for x in votes}):
        rows = [x for x in votes if x["reviewer_id"] == rid]
        ok = [x for x in rows if x.get("parse_status") == "valid"]
        by_model[rid] = {
            "requested_model": rows[0]["requested_model"] if rows else "",
            "returned_models": sorted({x["returned_model"] for x in ok}),
            "valid": len(ok), "failures": len(rows)-len(ok),
            "label_distribution": dict(Counter(x["parsed_response"]["binary_label"] for x in ok)),
            "input_tokens": sum(x["input_tokens"] for x in ok), "output_tokens": sum(x["output_tokens"] for x in ok),
            "estimated_cost_yuan": round(sum(x["estimated_cost"] for x in ok), 4),
        }
    result = {
        "pilot_cases": len(aggregated), "valid_model_votes": len(valid), "expected_model_votes": len(aggregated)*5,
        "agreement_counts": dict(agreements),
        "unanimous_rate": agreements["unanimous"]/max(1, len(aggregated)),
        "strong_majority_rate": agreements["strong_majority"]/max(1, len(aggregated)),
        "weak_majority_rate": agreements["weak_majority"]/max(1, len(aggregated)),
        "human_review_count": sum(x["final_action"] == "human_review" for x in aggregated),
        "human_review_rate": sum(x["final_action"] == "human_review" for x in aggregated)/max(1, len(aggregated)),
        "fleiss_kappa_label": fleiss_kappa(votes, ["fraud", "normal", "insufficient"]),
        "api_error_rate": (len(votes)-len(valid))/max(1, len(votes)),
        "latency_ms": {"mean": round(statistics.mean(lat), 2) if lat else None,
                       "p50": round(statistics.median(lat), 2) if lat else None,
                       "p95": round(sorted(lat)[min(len(lat)-1, math.ceil(.95*len(lat))-1)], 2) if lat else None},
        "total_input_tokens": sum(x["input_tokens"] for x in valid),
        "total_output_tokens": sum(x["output_tokens"] for x in valid),
        "total_estimated_cost_yuan": round(sum(x["estimated_cost"] for x in valid), 4),
        "by_model": by_model,
    }
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "five_model_pilot_metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def estimate_cost() -> dict:
    cases = build_pilot()
    cfg = load_config()
    prompt = PROMPT.read_text(encoding="utf-8")
    estimates = []
    for model in [x for x in cfg["models"] if x.get("enabled")]:
        input_tokens = sum(math.ceil((len(prompt) + len(json.dumps({"case_id": c["case_id"], "text": c["text"]}, ensure_ascii=False))) / 2) for c in cases)
        output_tokens = len(cases) * 450
        cost = input_tokens/1000*model["input_price_yuan_per_1k"] + output_tokens/1000*model["output_price_yuan_per_1k"]
        estimates.append({"reviewer_id": model["reviewer_id"], "model": model["model"], "requests": len(cases),
                          "estimated_input_tokens": input_tokens, "budgeted_output_tokens": output_tokens,
                          "estimated_cost_yuan": round(cost, 4)})
    result = {"cases": len(cases), "requests": len(cases)*len(estimates), "by_model": estimates,
              "total_estimated_cost_yuan": round(sum(x["estimated_cost_yuan"] for x in estimates), 4)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cost_estimate.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def generate_report(votes: list[dict], aggregated: list[dict], m: dict, duplicates: dict) -> None:
    selection = Counter(x["selection_reason"] for x in read_jsonl(OUT / "pilot_subset.jsonl"))
    dual = [x for x in aggregated if x["selection_reason"] == "dual_model_dispute"]
    dual_agree = Counter(x["agreement"] for x in dual)
    lines = [
        "# 中文金融欺诈数据五模型协同标注 Pilot 报告", "",
        "## 结论先行", "",
        f"本轮实际审核{m['pilot_cases']}条案例，产生{m['valid_model_votes']}/{m['expected_model_votes']}条有效独立模型意见。"
        f"共有{m['human_review_count']}条被路由至真人复核。多数投票是高置信候选标签，不是真实金标准。", "",
        "当前数据仍不适合直接开展正式LoRA：pilot规模有限，且争议案例仍需两名真实组员复核。可在完成人工确认、扩充正常与困难负样本并完成事件级隔离后做小规模LoRA对照实验。", "",
        "## Pilot构成", "", f"- 固定随机种子：{SEED}", f"- 选择构成：{dict(selection)}",
        "- 封存test未读取、未纳入、未用于调参。", "",
        "## 五模型与实际版本", "",
    ]
    for rid, x in m["by_model"].items():
        lines.append(f"- Reviewer {rid}: 请求`{x['requested_model']}`；接口返回{', '.join(x['returned_models']) or '无有效返回'}；有效{x['valid']}条，失败{x['failures']}条。")
    lines += ["", "## 投票结果", "",
              f"- unanimous（5票一致）：{m['agreement_counts'].get('unanimous', 0)}",
              f"- strong_majority（4票一致）：{m['agreement_counts'].get('strong_majority', 0)}",
              f"- weak_majority（3票一致）：{m['agreement_counts'].get('weak_majority', 0)}",
              f"- invalid_or_incomplete：{m['agreement_counts'].get('invalid_or_incomplete', 0)}",
              f"- 标签Fleiss' Kappa：{m['fleiss_kappa_label']}", "",
              "## 双模型34条争议与五模型对比", "",
              f"- 五模型分布：{dict(dual_agree)}",
              "- 五模型投票可缩小争议范围，但3:2、类型/风险不足4票、证据或来源异常仍必须人工复核。", "",
              "## 来源真实性与数据泄漏", "",
              "- 五模型只审核文本，不能证明现实来源真实性。",
              f"- 完全重复：{len(duplicates['exact_duplicate_groups'])}组；归一化重复：{len(duplicates['normalized_duplicate_groups'])}组；近重复：{len(duplicates['near_duplicate_pairs'])}对。",
              f"- 封存test是否误纳入：{duplicates['sealed_test_included']}。", "",
              "## API费用与延迟", "",
              f"- 总输入Token：{m['total_input_tokens']}",
              f"- 总输出Token：{m['total_output_tokens']}",
              f"- 估算费用：{m['total_estimated_cost_yuan']}元",
              f"- API错误率：{m['api_error_rate']:.2%}",
              f"- 平均/P50/P95延迟：{m['latency_ms']['mean']}/{m['latency_ms']['p50']}/{m['latency_ms']['p95']} ms", "",
              "## 是否立即LoRA", "",
              "不建议立即正式LoRA。原因是本轮仅50条pilot，且多数投票不能代替人工金标准。下一步应完成真人双审、解决来源/证据争议、扩充类别并冻结事件级隔离测试集；随后再比较普通LLM、Skill、LoRA、LoRA+Skill和完整Agent。", "",
              "## 下一步", "",
              "1. 两名组员独立填写人工复核表。",
              "2. 将最终人工结论合并为reviewed数据版本。",
              "3. 若pilot质量稳定，再扩展五模型流程到全部非测试开发数据。",
              "4. 建立不少于500条的初步LoRA训练池，并保留完全独立的test。",
              "",
              "## 能力边界", "",
              "- 与多数一致率不能称为准确率；只有人工确认标签才能计算精确率、召回率和F1。",
              "- 五个模型经同一转发平台调用，虽属于不同模型家族，仍不能证明完全统计独立。",
              "- 费用来自接口usage与公开单价估算，不等同于最终账单。", ""]
    (REPORTS / "FIVE_MODEL_PILOT_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
