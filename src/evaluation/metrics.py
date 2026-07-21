from collections import Counter, defaultdict
from statistics import mean, median


def safe_div(a, b): return a / b if b else None


def percentile(values, q):
    if not values: return None
    xs = sorted(values); pos = (len(xs) - 1) * q; lo = int(pos); hi = min(lo + 1, len(xs) - 1); frac = pos - lo
    return xs[lo] * (1 - frac) + xs[hi] * frac


def confusion(rows, labels, expected_key, predicted_key):
    matrix = {a: {b: 0 for b in labels} for a in labels}
    for r in rows:
        a, b = r[expected_key], r[predicted_key]
        if a in matrix and b in matrix[a]: matrix[a][b] += 1
    return matrix


def class_metrics(matrix, labels):
    result = {}
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[x][label] for x in labels if x != label)
        fn = sum(matrix[label][x] for x in labels if x != label)
        p, r = safe_div(tp, tp + fp), safe_div(tp, tp + fn)
        f1 = safe_div(2 * p * r, p + r) if p is not None and r is not None else None
        result[label] = {"precision": p, "recall": r, "f1": f1, "support": sum(matrix[label].values())}
    return result


def compute_metrics(records: list[dict]) -> dict:
    valid = [r for r in records if not r.get("api_error") and not r.get("parse_error")]
    fraud = [r for r in valid if r["expected_label"] == "fraud"]
    normal = [r for r in valid if r["expected_label"] == "normal"]
    insufficient = [r for r in valid if r["expected_label"] == "insufficient"]
    tp = sum(r["predicted_label"] == "fraud" for r in fraud); fn = len(fraud) - tp
    fp = sum(r["predicted_label"] == "fraud" for r in normal); tn = sum(r["predicted_label"] == "normal" for r in normal)
    precision, recall = safe_div(tp, tp + fp), safe_div(tp, tp + fn)
    f1 = safe_div(2 * precision * recall, precision + recall) if precision is not None and recall is not None else None
    labels = ["fraud", "normal", "insufficient"]; lm = confusion(valid, labels, "expected_label", "predicted_label"); per_class = class_metrics(lm, labels)
    macro = mean([x["f1"] for x in per_class.values() if x["f1"] is not None]) if per_class else None
    risk_labels = ["低风险", "中风险", "高风险"]; rm = confusion(valid, risk_labels, "expected_risk_level", "risk_level")
    lat = [float(r.get("latency_seconds", 0)) for r in records if not r.get("api_error")]
    total_prompt = sum(int(r.get("usage", {}).get("prompt_tokens", 0) or 0) for r in records)
    total_completion = sum(int(r.get("usage", {}).get("completion_tokens", 0) or 0) for r in records)
    hard = [r for r in valid if r["probe_type"] == "hard"]; easy = [r for r in valid if r["probe_type"] == "easy"]
    type_all = safe_div(sum(r["predicted_fraud_type"] == r["expected_fraud_type"] for r in fraud), len(fraud))
    predicted_fraud = [r for r in fraud if r["predicted_label"] == "fraud"]
    type_detected = safe_div(sum(r["predicted_fraud_type"] == r["expected_fraud_type"] for r in predicted_fraud), len(predicted_fraud))
    return {
        "counts": {"total": len(records), "valid": len(valid), "fraud": len(fraud), "normal": len(normal), "insufficient": len(insufficient)},
        "binary": {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "precision": precision, "recall": recall, "f1": f1, "false_positive_rate": safe_div(fp, fp + tn)},
        "three_class": {"accuracy": safe_div(sum(r["expected_label"] == r["predicted_label"] for r in valid), len(valid)), "macro_f1": macro, "per_class": per_class, "confusion_matrix": lm},
        "fraud_type": {"all_fraud_accuracy": type_all, "detected_fraud_accuracy": type_detected,
                       "by_type": {t: {"support": len(xs), "accuracy": safe_div(sum(r["predicted_fraud_type"] == r["expected_fraud_type"] for r in xs), len(xs))} for t, xs in _group(fraud, "expected_fraud_type").items()}},
        "risk": {"accuracy": safe_div(sum(r["risk_level"] == r["expected_risk_level"] for r in valid), len(valid)), "confusion_matrix": rm,
                 "high_risk_recall": safe_div(sum(r["risk_level"] == "高风险" for r in fraud), len(fraud)),
                 "high_to_medium": sum(r["risk_level"] == "中风险" for r in fraud), "high_to_low": sum(r["risk_level"] == "低风险" for r in fraud),
                 "normal_to_medium": sum(r["risk_level"] == "中风险" for r in normal), "normal_to_high": sum(r["risk_level"] == "高风险" for r in normal)},
        "insufficient": {"recall": safe_div(sum(r["predicted_label"] == "insufficient" for r in insufficient), len(insufficient)),
                         "as_fraud_rate": safe_div(sum(r["predicted_label"] == "fraud" for r in insufficient), len(insufficient)),
                         "as_normal_rate": safe_div(sum(r["predicted_label"] == "normal" for r in insufficient), len(insufficient)),
                         "with_questions_rate": safe_div(sum(bool(r.get("follow_up_questions")) for r in insufficient), len(insufficient)),
                         "manual_review_rate": safe_div(sum(bool(r.get("manual_review")) for r in insufficient), len(insufficient))},
        "probes": {"hard_recall": safe_div(sum(r["predicted_label"] == "fraud" for r in hard if r["expected_label"] == "fraud"), sum(r["expected_label"] == "fraud" for r in hard)),
                   "hard_high_risk_recall": safe_div(sum(r["risk_level"] == "高风险" for r in hard if r["expected_label"] == "fraud"), sum(r["expected_label"] == "fraud" for r in hard)),
                   "easy_false_positive_rate": safe_div(sum(r["predicted_label"] == "fraud" for r in easy if r["expected_label"] == "normal"), sum(r["expected_label"] == "normal" for r in easy)),
                   "easy_high_risk_count": sum(r["risk_level"] == "高风险" for r in easy)},
        "engineering": {"requests": len(records), "success": len(valid), "api_errors": sum(bool(r.get("api_error")) for r in records),
                        "api_error_rate": safe_div(sum(bool(r.get("api_error")) for r in records), len(records)),
                        "parse_errors": sum(bool(r.get("parse_error")) for r in records), "parse_error_rate": safe_div(sum(bool(r.get("parse_error")) for r in records), len(records)),
                        "prompt_tokens": total_prompt, "completion_tokens": total_completion, "total_tokens": total_prompt + total_completion,
                        "total_cost_yuan": sum(float(r.get("estimated_cost_yuan", 0)) for r in records),
                        "average_cost_yuan": safe_div(sum(float(r.get("estimated_cost_yuan", 0)) for r in records), len(records)),
                        "average_latency_seconds": mean(lat) if lat else None, "median_latency_seconds": median(lat) if lat else None,
                        "p95_latency_seconds": percentile(lat, .95), "max_latency_seconds": max(lat) if lat else None},
    }


def _group(rows, key):
    out = defaultdict(list)
    for r in rows: out[r[key]].append(r)
    return out

