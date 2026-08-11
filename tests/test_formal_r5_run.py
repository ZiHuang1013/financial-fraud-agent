from src.self_play import formal_r5_run as r

def test_preflight_and_holdout_isolation():
    cal,final=r.preflight();assert len(cal)==47 and len(final)==47;assert not({x["case_id"] for x in cal}&{x["case_id"] for x in final})

def test_quota():
    rows=[];labels=["normal","insufficient","fraud","normal","fraud","insufficient"];mechs=["current_skill_attack"]*2+["hard_risk_discovery"]*2+["multi_turn_escalation","track_frontier"]
    for tid in r.TRACKS:
        for i,(label,mech) in enumerate(zip(labels,mechs)):rows.append({"banking_track":tid,"label":label,"target_mechanism":mech,"difficulty":"Hard" if i<3 else "Standard","multi_turn":i in (0,4),"boundary_pair_id":"P" if i<2 else ""})
    assert r.quota_ok(rows)
