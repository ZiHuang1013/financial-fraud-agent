from .error_analysis import failure_types


def compare(base: list[dict], skill: list[dict]):
    a, b = {x["case_id"]: x for x in base}, {x["case_id"]: x for x in skill}
    if set(a) != set(b): raise ValueError("paired runs must contain identical case_id sets")
    rows = []
    for case_id in sorted(a):
        x, y = a[case_id], b[case_id]
        xc = not failure_types(x); yc = not failure_types(y)
        status = "improved" if not xc and yc else "regressed" if xc and not yc else "unchanged_correct" if xc else "unchanged_wrong"
        rows.append({"case_id": case_id, "status": status, "base_label": x["predicted_label"], "skill_label": y["predicted_label"],
                     "base_risk": x["risk_level"], "skill_risk": y["risk_level"], "base_type": x["predicted_fraud_type"], "skill_type": y["predicted_fraud_type"],
                     "label_changed": x["predicted_label"] != y["predicted_label"], "risk_changed": x["risk_level"] != y["risk_level"], "type_changed": x["predicted_fraud_type"] != y["predicted_fraud_type"]})
    summary = {k: sum(r["status"] == k for r in rows) for k in ("improved","regressed","unchanged_correct","unchanged_wrong")}
    return rows, summary
