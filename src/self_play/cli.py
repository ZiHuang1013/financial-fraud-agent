from __future__ import annotations

import argparse
import json

from .config import DATA_ROOT, load_config
from .data_freeze import freeze_data
from .orchestrator import dry_run_plan, run
from .storage import read_jsonl, write_json


def main() -> None:
    parser = argparse.ArgumentParser(description="阶段3.0-3.1多Agent自博弈MVP")
    parser.add_argument("command", choices=["prepare", "dry-run", "smoke", "resume", "summarize"])
    args = parser.parse_args()
    if args.command == "prepare":
        result = freeze_data()
    elif args.command == "dry-run":
        result = dry_run_plan(load_config())
        write_json(DATA_ROOT / "audit" / "dry_run_plan.json", result)
    elif args.command in {"smoke", "resume"}:
        result = run(resume=args.command == "resume")
    else:
        path = DATA_ROOT / "audit" / "run_manifest.json"
        result = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "status": "not_run",
            "cached_api_calls": len(read_jsonl(DATA_ROOT / "audit" / "api_calls.jsonl")),
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
