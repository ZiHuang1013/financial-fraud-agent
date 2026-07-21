from src.data.pipeline import DATA, load_jsonl, stats
import json
if __name__ == "__main__":
    print(json.dumps(stats(load_jsonl(DATA/'reviewed'/'accepted_cases.jsonl'), load_jsonl(DATA/'sources'/'source_registry.jsonl')), ensure_ascii=False, indent=2))

