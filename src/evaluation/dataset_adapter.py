import json
from pathlib import Path
from .label_mapping import RISK_MAP, TYPE_MAP


def load_cases(paths: list[str | Path]) -> list[dict]:
    rows = []
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip(): rows.append(adapt_case(json.loads(line)))
    return rows


def adapt_case(row: dict) -> dict:
    conversation = row.get("conversation") or []
    text = row["text"]
    if conversation:
        rendered = "\n".join(f"{turn.get('role','角色')}：{turn.get('content','')}" for turn in conversation)
        if rendered and rendered not in text: text = rendered + "\n" + text
    return {
        "case_id": row["case_id"], "source_id": row["source_id"], "source_group_id": row["source_group_id"],
        "split": row["split"], "text": text, "conversation": conversation,
        "expected_label": row["binary_label"], "expected_risk_level": RISK_MAP[row["risk_level"]],
        "expected_fraud_type": TYPE_MAP[row["fraud_type"]], "risk_stage": row["risk_stage"],
        "probe_type": row["probe_type"], "difficulty": row["difficulty"],
        "construction_type": row["construction_type"], "multi_actor": bool(row["multi_actor"]),
        "human_review_status": row["human_review_status"],
    }

