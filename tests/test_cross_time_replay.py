from src.self_play import cross_time_replay as r

def test_replay_freeze_and_labels():
    rows=r.load_replay()
    assert rows
    assert len({x["content_hash"] for x in rows})==len(rows)
    assert {x["label"] for x in rows}=={"fraud","normal","insufficient"}

def test_snapshot_preflight():
    rows=r.preflight()
    assert len(rows)>=80

def test_majority_vote():
    cases=[{"case_id":"x"}]
    runs=[[{"case_id":"x","run_status":"valid","binary_label":"fraud"}],[{"case_id":"x","run_status":"valid","binary_label":"normal"}],[{"case_id":"x","run_status":"valid","binary_label":"fraud"}]]
    assert r.majority_outputs(cases,runs)[0]["binary_label"]=="fraud"
