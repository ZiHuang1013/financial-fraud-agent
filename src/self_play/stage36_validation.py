from __future__ import annotations

import re
from difflib import SequenceMatcher


def validate_case(case: dict, existing_texts: list[str]) -> list[str]:
    errors=[]; text=case.get("text", "")
    if not isinstance(text, str): return ["schema_text_not_string"]
    for key in ("case_id", "generation_group", "text", "label", "fraud_type", "risk_level", "difficulty"):
        if not case.get(key): errors.append("missing:"+key)
    if re.search(r"1[3-9]\d{9}|\d{15,19}|https?://\S+", text): errors.append("pii_or_real_url")
    if any(x in text for x in ("这是诈骗", "正确答案", "标签是")): errors.append("label_leakage")
    if any(span not in text for span in case.get("decisive_evidence", []) + case.get("counter_evidence", [])): errors.append("ungrounded_evidence")
    compact=re.sub(r"\W", "", text)
    for old in existing_texts:
        ratio=SequenceMatcher(None, compact, re.sub(r"\W", "", old)).ratio()
        if ratio == 1: errors.append("exact_duplicate"); break
        if ratio >= .9: errors.append("near_duplicate"); break
    return sorted(set(errors))


def development_passed(source_total: int, source_fixed: int, improved: int, regressed: int,
                       fraud_recall_drop: float, false_normal_increase: int, normal_accuracy_drop: float,
                       risk_materially_worse: bool, critic_safe: bool) -> bool:
    if source_total < 5: return False
    return (source_fixed/source_total >= .5 and improved > regressed and improved-regressed >= 2 and regressed <= 1
            and fraud_recall_drop <= .02 and false_normal_increase <= 0 and normal_accuracy_drop <= .02
            and not risk_materially_worse and critic_safe)