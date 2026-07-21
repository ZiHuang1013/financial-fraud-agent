"""Resume a partially completed deterministic smoke run without paying twice."""
import argparse, json
from pathlib import Path
from src.evaluation.dataset_adapter import load_cases
from src.evaluation.experiment_runner import dump_json, dump_jsonl, llm_record, sample_smoke
from src.evaluation.metrics import compute_metrics
from src.evaluation.error_analysis import errors

def read(path):
    p=Path(path)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []

def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); p.add_argument("--skills",default="none"); p.add_argument("--size",type=int,default=40); args=p.parse_args()
    cases=sample_smoke(load_cases(["data/splits/dev.jsonl","data/splits/validation.jsonl"]),args.size)
    out=Path(args.output); pred=out/"predictions.jsonl"; rows=read(pred); done={x["case_id"] for x in rows}
    skills=[] if args.skills.lower()=="none" else ["SK002"]
    prompt="prompts/experiments/chinese_sk002_system_v1.txt" if skills else "prompts/experiments/chinese_baseline_system_v1.txt"
    for case in cases:
        if case["case_id"] in done: continue
        rows.append(llm_record(case,prompt,skills)); dump_jsonl(pred,rows); print(f"progress {len(rows)}/{len(cases)}",flush=True)
    dump_json(out/"metrics.json",compute_metrics(rows)); dump_jsonl(out/"errors.jsonl",errors(rows))
if __name__=="__main__": main()
