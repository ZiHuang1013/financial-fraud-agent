import argparse, json
from pathlib import Path
from src.evaluation.dataset_adapter import load_cases
from src.evaluation.experiment_runner import run, sample_smoke, dump_json, dump_jsonl
from src.evaluation.paired_analysis import compare

def main():
    p=argparse.ArgumentParser(); p.add_argument("--engine",choices=["rule","llm"]); p.add_argument("--split",nargs="+",default=["dev","validation"]); p.add_argument("--mode",choices=["full","smoke"],default="full"); p.add_argument("--sample-size",type=int,default=40); p.add_argument("--skills",default="none"); p.add_argument("--output"); p.add_argument("--compare",nargs=2); args=p.parse_args()
    if args.compare:
        def read(path): return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
        rows,summary=compare(read(args.compare[0]),read(args.compare[1])); out=Path("outputs/chinese_baseline_v1/paired"); dump_jsonl(out/"baseline_vs_sk002.jsonl",rows); dump_json(out/"paired_summary.json",summary); print(json.dumps(summary,ensure_ascii=False,indent=2)); return
    paths=[f"data/splits/{s}.jsonl" for s in args.split]; cases=load_cases(paths); cases=sample_smoke(cases,args.sample_size) if args.mode=="smoke" else cases
    skill_ids=[] if args.skills.lower()=="none" else [x.strip() for x in args.skills.split(",")]
    prompt="prompts/experiments/chinese_sk002_system_v1.txt" if skill_ids else "prompts/experiments/chinese_baseline_system_v1.txt"
    _,metrics=run(cases,args.engine,args.output,prompt if args.engine=="llm" else "",skill_ids); print(json.dumps(metrics,ensure_ascii=False,indent=2))
if __name__=="__main__": main()

