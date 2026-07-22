from __future__ import annotations

import argparse
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.data_review.schemas import validate_review
from src.data_review.select_subset import read_jsonl, write_jsonl
from src.detector.llm_client import load_dotenv

WRITE_LOCK = threading.Lock()


def compact_case(row):
    keys = ["case_id", "source_id", "source_group_id", "construction_type", "text", "binary_label",
            "fraud_type", "risk_level", "risk_stage", "evidence", "missing_information", "probe_type",
            "difficulty", "split", "human_review_status", "fact_alignment", "review_selection_reasons"]
    return {k: row.get(k) for k in keys}


def call_api(batch, reviewer, prompt, retries=3):
    load_dotenv(); key = os.getenv("CHATANYWHERE_API_KEY", "")
    base = os.getenv("CHATANYWHERE_BASE_URL", "https://api.chatanywhere.tech/v1").rstrip("/")
    model = os.getenv("CHATANYWHERE_MODEL", "deepseek-v3.2")
    if not key: raise RuntimeError("CHATANYWHERE_API_KEY未配置")
    payload = {"model": model, "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": json.dumps({"cases": [compact_case(x) for x in batch]}, ensure_ascii=False)}], "temperature": 0, "max_tokens": 5000, "response_format": {"type": "json_object"}}
    last = None; started = time.perf_counter()
    for attempt in range(retries):
        try:
            req = Request(base + "/chat/completions", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
            with urlopen(req, timeout=120) as response: raw = json.loads(response.read().decode("utf-8"), strict=False)
            content = raw["choices"][0]["message"]["content"].strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(content, strict=False); reviews = data.get("reviews", [])
            expected = [x["case_id"] for x in batch]
            if [x.get("case_id") for x in reviews] != expected: raise ValueError("case_id sequence mismatch")
            for case, review in zip(batch, reviews):
                review.update({"reviewed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model": model, "api_usage": raw.get("usage", {}), "batch_latency_seconds": time.perf_counter() - started})
                errs = validate_review(review, reviewer)
                if errs: raise ValueError("schema:" + ",".join(errs))
                for field in ("label", "fraud_type", "risk_level"):
                    if review.get("original_" + field) != case.get("binary_label" if field == "label" else field): raise ValueError("original field mismatch")
            return reviews
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            last = exc; time.sleep(min(2 ** attempt, 4))
    raise RuntimeError(f"batch failed after retries: {type(last).__name__}: {last}")


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--reviewer", choices=["A", "B"], required=True); parser.add_argument("--batch-size", type=int, default=6); parser.add_argument("--workers", type=int, default=3); args = parser.parse_args()
    prompt = Path(f"prompts/review/reviewer_{args.reviewer.lower()}_system.txt").read_text(encoding="utf-8")
    rows = read_jsonl("data/reviews/ai_dual_review/review_subset.jsonl")
    out = Path(f"data/reviews/ai_dual_review/reviewer_{args.reviewer.lower()}_reviews.jsonl")
    existing = {x["case_id"]: x for x in read_jsonl(out)} if out.exists() else {}
    pending = [x for x in rows if x["case_id"] not in existing]
    batches = [pending[i:i + args.batch_size] for i in range(0, len(pending), args.batch_size)]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(call_api, batch, args.reviewer, prompt): batch for batch in batches}
        completed = 0
        for future in as_completed(futures):
            reviews = future.result(); existing.update({x["case_id"]: x for x in reviews}); completed += len(reviews)
            with WRITE_LOCK: write_jsonl(out, [existing[x["case_id"]] for x in rows if x["case_id"] in existing])
            print(f"reviewer {args.reviewer}: {len(existing)}/{len(rows)} (+{completed})", flush=True)
    print(f"reviewer {args.reviewer} complete: {len(existing)}")


if __name__ == "__main__": main()
