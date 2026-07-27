from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .schemas import LABELS, RISKS, TYPES

REQUIRED = {
    "task_id", "binary_label", "fraud_type", "risk_level", "confidence",
    "evidence_spans", "reason", "follow_up_questions", "recommended_action",
    "skills_loaded", "manual_review",
}
CORE = ("binary_label", "fraud_type", "risk_level")
LABEL_MAP = {"诈骗": "fraud", "正常": "normal", "信息不足": "insufficient"}
RISK_MAP = {"低风险": "low", "中风险": "medium", "高风险": "high"}
TYPE_MAP = {
    "冒充客服诈骗": "impersonated_customer_service", "虚假投资理财诈骗": "fake_investment",
    "冒充熟人或领导诈骗": "impersonated_acquaintance_or_leader", "贷款诈骗": "loan_or_credit",
    "正常交易": "normal", "信息不足": "insufficient",
}


@dataclass
class NormalizationResult:
    status: str
    value: dict | None
    errors: list[str]
    records: list[dict]
    warnings: list[dict]


def extract_object(text: str) -> dict:
    clean = (text or "").strip().replace("```json", "").replace("```", "").strip()
    start, end = clean.find("{"), clean.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("json_object_not_found")
    return json.loads(clean[start:end + 1])


def _record(records, field, before, after, rule):
    records.append({"field": field, "before": before, "after": after,
                    "repair_rule": rule, "semantic_change": False})


def normalize_output(raw: str | dict, *, expected_task_id: str, source_text: str,
                     expected_skills: list[str]) -> NormalizationResult:
    records, warnings, errors = [], [], []
    try:
        row = dict(raw if isinstance(raw, dict) else extract_object(raw))
    except (ValueError, json.JSONDecodeError, TypeError):
        return NormalizationResult("rejected_schema_error", None, ["invalid_json"], [], [])
    for field, mapping in (("binary_label", LABEL_MAP), ("risk_level", RISK_MAP),
                           ("fraud_type", TYPE_MAP)):
        if row.get(field) in mapping:
            before = row[field]; row[field] = mapping[before]
            _record(records, field, before, row[field], "equivalent_enum_mapping")
    confidence = row.get("confidence")
    if isinstance(confidence, str):
        before = confidence
        categorical = {"high": 0.9, "medium": 0.7, "low": 0.5,
                       "高": 0.9, "中": 0.7, "低": 0.5}
        if confidence.lower() in categorical:
            confidence = categorical[confidence.lower()]
            row["confidence"] = confidence
            _record(records, "confidence", before, confidence, "equivalent_confidence_category")
        else:
            try:
                confidence = float(confidence.rstrip("%")) / (100 if confidence.endswith("%") else 1)
                row["confidence"] = confidence
                _record(records, "confidence", before, confidence, "numeric_string")
            except ValueError:
                errors.append("bad_confidence")
    for field in ("evidence_spans", "follow_up_questions", "recommended_action"):
        if isinstance(row.get(field), str):
            before = row[field]; row[field] = [before]
            _record(records, field, before, row[field], "string_to_singleton_list")
    if isinstance(row.get("skills_loaded"), list):
        before = row["skills_loaded"]; row["skills_loaded"] = list(dict.fromkeys(before))
        if before != row["skills_loaded"]:
            _record(records, "skills_loaded", before, row["skills_loaded"], "stable_deduplicate")
    if isinstance(row.get("manual_review"), str) and row["manual_review"].lower() in {"true", "false"}:
        before = row["manual_review"]; row["manual_review"] = before.lower() == "true"
        _record(records, "manual_review", before, row["manual_review"], "boolean_string")
    missing = REQUIRED - row.keys()
    if missing:
        errors.append("missing:" + ",".join(sorted(missing)))
    if row.get("task_id") != expected_task_id: errors.append("task_id_mismatch")
    if row.get("binary_label") not in LABELS: errors.append("bad_label")
    if row.get("fraud_type") not in TYPES: errors.append("bad_type")
    if row.get("risk_level") not in RISKS: errors.append("bad_risk")
    if not isinstance(row.get("confidence"), (int, float)) or not 0 <= row.get("confidence", -1) <= 1:
        errors.append("bad_confidence")
    if (row.get("binary_label") in {"normal", "insufficient"}
            and row.get("fraud_type") in TYPES
            and row.get("fraud_type") != row.get("binary_label")):
        errors.append("core_field_conflict")
    for field in ("evidence_spans", "follow_up_questions", "recommended_action", "skills_loaded"):
        if not isinstance(row.get(field), list) or any(not isinstance(x, str) for x in row.get(field, [])):
            errors.append("bad_list:" + field)
    if row.get("skills_loaded") != list(dict.fromkeys(expected_skills)):
        errors.append("skills_loaded_mismatch")
    if not isinstance(row.get("manual_review"), bool): errors.append("bad_manual_review")
    spans = row.get("evidence_spans", [])
    bad_spans = [x for x in spans if isinstance(x, str) and x not in source_text]
    if bad_spans:
        if any("�" in x or re.search("[\ue000-\uf8ff]", x) for x in bad_spans):
            warnings.append({"field": "evidence_spans", "kind": "irreversible_transport_mojibake",
                             "count": len(bad_spans)})
            row["evidence_spans"] = [x for x in spans if x in source_text]
            _record(records, "evidence_spans", spans, row["evidence_spans"],
                    "remove_unrecoverable_auxiliary_spans")
        else:
            errors.append("fabricated_evidence")
    errors = list(dict.fromkeys(errors))
    if "core_field_conflict" in errors:
        status = "rejected_core_conflict"
    elif errors:
        status = "rejected_schema_error"
    elif warnings:
        status = "transport_warning"
    elif records:
        status = "locally_normalized"
    else:
        status = "valid_without_repair"
    return NormalizationResult(status, row, errors, records, warnings)


def core_unchanged(before: dict, after: dict) -> bool:
    return all(before.get(x) == after.get(x) for x in CORE)


