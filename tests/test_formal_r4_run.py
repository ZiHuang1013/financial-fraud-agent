from src.self_play import formal_r4_run as r

def test_r4_preflight_and_prompt():
    r.preflight()
    assert "定向补证" in (r.ROOT/"prompts/formal_r4_targeted_evolution_prompt.md").read_text(encoding="utf8")

def test_r4_quota():
    rows=[]
    labels=["fraud","normal","insufficient","fraud","normal","insufficient"]
    mechs=["boundary_overcall"]*3+["hard_fraud_undercall"]*2+["track_exploration"]
    for tid in r.TRACKS:
        for i,(label,mech) in enumerate(zip(labels,mechs)):rows.append({"banking_track":tid,"label":label,"target_mechanism":mech,"difficulty":"Hard" if i<2 else "Standard","multi_turn":i==2,"boundary_pair_id":"P" if i<2 else ""})
    assert r.quota_ok(rows)
