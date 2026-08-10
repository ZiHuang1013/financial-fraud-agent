import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.self_play.stage3911 import validate_only

if __name__ == "__main__":
    errors = validate_only()
    print("PASS" if not errors else "FAIL: " + "; ".join(errors))
    raise SystemExit(1 if errors else 0)
