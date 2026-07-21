from src.data.pipeline import validate
import json
if __name__ == "__main__":
    errors = validate(); print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2)); raise SystemExit(1 if errors else 0)

