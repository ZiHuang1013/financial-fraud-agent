def failure_types(r: dict) -> list[str]:
    out = []
    if r.get("api_error"): return ["api_error"]
    if r.get("parse_error"): return ["parse_error"]
    exp, pred = r["expected_label"], r["predicted_label"]
    if exp == "fraud" and pred != "fraud": out.append("fraud_missed")
    if exp == "normal" and pred == "fraud": out.append("normal_false_positive")
    if exp == "insufficient" and pred == "fraud": out.append("insufficient_overclassified")
    if exp == "insufficient" and pred == "normal": out.append("insufficient_underclassified")
    if exp == "fraud" and r["predicted_fraud_type"] != r["expected_fraud_type"]: out.append("fraud_type_error")
    if r["expected_risk_level"] == "高风险" and r["risk_level"] == "中风险": out.append("high_to_medium")
    if r["expected_risk_level"] == "高风险" and r["risk_level"] == "低风险": out.append("high_to_low")
    if exp == "normal" and r["risk_level"] == "中风险": out.append("normal_to_medium")
    if exp == "normal" and r["risk_level"] == "高风险": out.append("normal_to_high")
    if exp == "fraud" and not r.get("intervention"): out.append("missing_intervention")
    return out


def errors(records: list[dict]) -> list[dict]:
    result = []
    for r in records:
        ft = failure_types(r)
        if ft:
            keys = ["case_id","source_id","source_group_id","split","probe_type","construction_type","human_review_status","engine","model","skills_loaded","expected_label","predicted_label","expected_risk_level","risk_level","expected_fraud_type","predicted_fraud_type","hit_signals","risk_reason","missing_information","follow_up_questions","api_error","parse_error","latency_seconds","estimated_cost_yuan"]
            row = {k: r.get(k) for k in keys}; row["predicted_risk_level"] = row.pop("risk_level"); row["failure_types"] = ft; row["needs_data_review"] = r.get("human_review_status") == "unreviewed"
            result.append(row)
    return result

