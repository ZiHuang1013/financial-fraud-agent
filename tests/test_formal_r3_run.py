import json
from src.self_play import formal_r3_run as r

def test_prompt_and_isolation_contract():
    assert "24条冻结" in (r.ROOT/"prompts/formal_r3_full_evolution_prompt.md").read_text(encoding="utf8")
    assert r.validate_launch()==[]
    assert len(json.loads((r.LAUNCH/"six_track_curriculum.json").read_text(encoding="utf8"))["tracks"])==6

def test_quota_gate():
    rows=[]
    for tid in r.TRACKS:
        for i,label in enumerate(["fraud","fraud","normal","normal","insufficient","insufficient"]):
            rows.append({"banking_track":tid,"label":label,"difficulty":"Hard" if i<2 else "Standard","multi_turn":i==2,"boundary_pair_id":"P" if i>3 else ""})
    assert r.quota_ok(rows)
