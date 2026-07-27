from __future__ import annotations

import argparse
import json

from .core import aggregate, build_pilot, duplicate_report, estimate_cost, generate_report, metrics, run_reviews


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "estimate", "dry-run", "run", "aggregate"])
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()
    if args.command == "prepare":
        print(json.dumps({"pilot_cases": len(build_pilot()), "duplicates": duplicate_report()}, ensure_ascii=False, indent=2))
    elif args.command == "estimate":
        print(json.dumps(estimate_cost(), ensure_ascii=False, indent=2))
    elif args.command == "dry-run":
        print(json.dumps({"planned_requests": len(run_reviews(resume=not args.no_resume, dry_run=True))}, ensure_ascii=False))
    elif args.command == "run":
        votes = run_reviews(resume=not args.no_resume)
        aggregated = aggregate(votes)
        dup = duplicate_report()
        m = metrics(votes, aggregated)
        generate_report(votes, aggregated, m, dup)
        print(json.dumps(m, ensure_ascii=False, indent=2))
    else:
        from .core import read_jsonl, OUT
        votes = read_jsonl(OUT / "model_votes.jsonl")
        aggregated = aggregate(votes)
        dup = duplicate_report()
        m = metrics(votes, aggregated)
        generate_report(votes, aggregated, m, dup)
        print(json.dumps(m, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
