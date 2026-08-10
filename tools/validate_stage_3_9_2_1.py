import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.self_play.stage3921 import validate_only
if __name__=="__main__":
 e=validate_only();print("PASS" if not e else"FAIL: "+"; ".join(e));raise SystemExit(1 if e else 0)
