import json
from collections import Counter
from src.self_play import stage3921 as s

def test_policy_has_operational_boundaries():
 p=s.policy();assert len(p["hard_risk_evidence"]["explicit_dangerous_behaviors"])>=10;assert len(p["reliable_normal_evidence"])>=10;assert len(p["insufficient_conditions"])==5

def test_adjudication_separates_boundary_error(tmp_path,monkeypatch):
 monkeypatch.setattr(s,"OUT",tmp_path)
 fails=[{"case_id":"x","expected_label":"insufficient"}]
 review=lambda label:{"case_id":"x","recommended_label":label,"review_confidence":.9,"hard_risk_evidence":[],"missing_information":[]}
 out=s.adjudicate(fails,([review("fraud")],[review("fraud")],[review("insufficient")]))
 assert out[0]["status"]=="label_boundary_error";assert out[0]["eligible_for_r3_skill_source"] is False

def test_normalize_family_requires_three_classes():
 raw=[{"theme":"x","cases":[{"variant":x,"fraud_judgment":x,"text":x,"transaction_risk":"high" if x=="fraud" else"low","fraud_type":x,"recommended_intervention":[]} for x in ("fraud","normal","insufficient")]}]
 out=s.normalize_families(raw);assert len(out)==1;assert Counter(x["label"] for x in out[0]["cases"])==Counter({"fraud":1,"normal":1,"insufficient":1})

def test_r2_snapshot_is_safe_inherit():
 snap=json.loads((s.R2/"auto_r2_snapshot.json").read_text(encoding="utf8"));assert snap["agent_version"]=="Auto-R2-SAFE-INHERIT"
