from __future__ import annotations

import argparse
import json

from .stage32 import V2, blueprints, dry_run, run, summarize
from .storage import write_json, write_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(description="阶段3.2自博弈与Skill验证")
    parser.add_argument("command", choices=["prepare", "dry-run", "smoke", "resume", "summarize"])
    args = parser.parse_args()
    if args.command == "prepare":
        write_jsonl(V2 / "task_blueprints/blueprints.jsonl", blueprints())
        result = {"prepared_blueprints": 40}
    elif args.command == "dry-run":
        result = dry_run()
        write_json(V2 / "audit/dry_run_plan.json", result)
    elif args.command in {"smoke", "resume"}:
        result = run()
    else:
        result = summarize()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
