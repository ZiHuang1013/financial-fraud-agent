import argparse
from pathlib import Path
from src.evolution.skill_validation import validate

parser = argparse.ArgumentParser(description="逐条验证V1候选技能")
parser.add_argument("report_dir", nargs="?", default="")
args = parser.parse_args()
if args.report_dir:
    folder = Path(args.report_dir)
else:
    folder = sorted(Path("outputs").glob("v1_strict_*"), key=lambda p: p.stat().st_mtime)[-1]
validate(folder)
