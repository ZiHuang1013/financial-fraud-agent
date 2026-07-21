"""Resume smoke calls with tolerant JSON transport parsing.

The gateway occasionally emits literal control characters inside JSON string
values. Python's strict=False accepts that transport quirk without changing
labels, scores, or model content.
"""
import argparse, json
from pathlib import Path
import src.evaluation.experiment_runner as runner
from src.evaluation.dataset_adapter import load_cases
from src.evaluation.metrics import compute_metrics
from src.evaluation.error_analysis import errors

_strict_loads = json.loads
def tolerant_loads(value, *args, **kwargs):
    kwargs.setdefault("strict", False)
    return _strict_loads(value, *args, **kwargs)
runner.json.loads = tolerant_loads

def read(path):
    p=Path(path)
    return [_strict_loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []

def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); p.add_argument("--skills",default="none"); p.add_argument("--size",type=int,default=40); args=p.parse_args()
    cases=runner.sample_smoke(load_cases(["data/splits/dev.jsonl","data/splits/validation.jsonl"]),args.size)
    out=Path(args.output); pred=out/"predictions.jsonl"; old=read(pred)
    rows=[x for x in old if not x.get("api_error") and not x.get("parse_error")]; done={x["case_id"] for x in rows}
    skills=[] if args.skills.lower()=="none" else ["SK002"]
    prompt="prompts/experiments/chinese_sk002_system_v1.txt" if skills else "prompts/experiments/chinese_baseline_system_v1.txt"
    for case in cases:
        if case["case_id"] in done: continue
        rows.append(runner.llm_record(case,prompt,skills)); runner.dump_jsonl(pred,rows); print(f"progress {len(rows)}/{len(cases)}",flush=True)
    runner.dump_json(out/"metrics.json",compute_metrics(rows)); runner.dump_jsonl(out/"errors.jsonl",errors(rows))
if __name__=="__main__": main()

