import argparse
import json
from pathlib import Path

from src.evaluation.dataset_adapter import load_cases
from src.evaluation.experiment_runner import dump_json, dump_jsonl, run
from src.evaluation.paired_analysis import compare


VARIANTS = {
    "baseline": ("prompts/experiments/chinese_baseline_system_v1.txt", []),
    "v1": ("prompts/experiments/chinese_sk002_system_v1.txt", ["SK002@1.0.0"]),
    "v2": ("prompts/experiments/chinese_sk002_system_v2.txt", ["SK002@2.0.0"]),
}


def specialty_metrics(rows):
    valid = [r for r in rows if not r.get("api_error") and not r.get("parse_error")]
    target = [r for r in valid if r["source_group_id"] == "DEV-SK2-TARGET"]
    normal = [r for r in valid if r["expected_label"] == "normal"]
    non_target = [r for r in valid if r["source_group_id"] == "DEV-SK2-NONTARGET"]
    high = [r for r in valid if r["expected_risk_level"] == "高风险"]
    div = lambda a, b: a / b if b else None
    return {
        "target_label_recall": div(sum(r["predicted_label"] == "fraud" for r in target), len(target)),
        "target_type_accuracy": div(sum(r["predicted_fraud_type"] == r["expected_fraud_type"] for r in target), len(target)),
        "normal_false_positive_rate": div(sum(r["predicted_label"] == "fraud" for r in normal), len(normal)),
        "non_target_label_recall": div(sum(r["predicted_label"] == "fraud" for r in non_target), len(non_target)),
        "insufficient_output_rate": div(sum(r["predicted_label"] == "insufficient" for r in valid), len(valid)),
        "high_risk_to_insufficient": sum(r["predicted_label"] == "insufficient" for r in high),
        "high_risk_to_low": sum(r["risk_level"] == "低风险" for r in high),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=[*VARIANTS, "all"], default="all")
    parser.add_argument("--output", default="reports/sk002_v2/api")
    args = parser.parse_args()
    cases = load_cases(["data/development/sk002_v2_cases.jsonl"])
    selected = VARIANTS if args.variant == "all" else {args.variant: VARIANTS[args.variant]}
    root = Path(args.output)
    summary = {}
    predictions = {}
    for name, (prompt, skills) in selected.items():
        rows, metrics = run(cases, "llm", root / name, prompt, skills)
        predictions[name] = rows
        summary[name] = {"metrics": metrics, "specialty": specialty_metrics(rows)}
    if len(predictions) > 1:
        for left, right in (("baseline", "v1"), ("baseline", "v2"), ("v1", "v2")):
            if left in predictions and right in predictions:
                rows, paired = compare(predictions[left], predictions[right])
                dump_jsonl(root / f"paired_{left}_vs_{right}.jsonl", rows)
                summary[f"paired_{left}_vs_{right}"] = paired
    dump_json(root / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
