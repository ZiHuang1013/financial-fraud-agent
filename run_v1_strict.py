import argparse
from src.evolution.v1_strict import run_strict

parser = argparse.ArgumentParser(description="运行青盾 V1 正式实验")
parser.add_argument("--engine", choices=["rules", "llm"], default="llm")
parser.add_argument("--repeats", type=int, default=1)
parser.add_argument("--limit", type=int, default=0)
args = parser.parse_args()
run_strict(args.engine, max(1, args.repeats), max(0, args.limit))
