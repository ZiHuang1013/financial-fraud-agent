from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1];manifest=ROOT/"configs/frozen_release/router_agent_v1/freeze_manifest.json"
m=json.loads(manifest.read_text(encoding="utf8"));errors=[]
for row in m["files"]:
    p=ROOT/row["path"]
    if not p.exists():errors.append("missing:"+row["path"])
    elif hashlib.sha256(p.read_bytes()).hexdigest()!=row["sha256"]:errors.append("hash_mismatch:"+row["path"])
if m.get("formal_test_read"):errors.append("formal_test_marked_read")
print(json.dumps({"status":"pass" if not errors else "fail","release_id":m.get("release_id"),"errors":errors},ensure_ascii=False,indent=2));raise SystemExit(1 if errors else 0)
