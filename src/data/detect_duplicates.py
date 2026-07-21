from src.data.pipeline import DATA, duplicate_report, load_jsonl
import json
if __name__ == "__main__":
    print(json.dumps(duplicate_report(load_jsonl(DATA/'reviewed'/'accepted_cases.jsonl')), ensure_ascii=False, indent=2))

