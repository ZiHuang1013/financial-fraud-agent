"""Paired evaluation on the six frozen source errors (development use only)."""
from __future__ import annotations
import json
from .config import ROOT
from .stage343 import solve
from .stage36_runtime import API
from .storage import read_jsonl,write_json,write_jsonl

OUT=ROOT/"data/self_play/v7/stage_3_6";FROZEN=ROOT/"data/review/stage_3_6_1/frozen_skill_discovery_errors.jsonl";S344=ROOT/"data/self_play/v6/stage_3_4_4";SK002=ROOT/"data/skills/SK002_v2.json"
def cases():
 result=[]
 for x in read_jsonl(FROZEN):
  r=x["reference_case"]
  result.append({"case_id":x["case_id"],"text":r["text"],"dialogue_turns":r.get("dialogue_turns",[]),"label":x["field_votes"]["recommended_label"]["winner"],"fraud_type":x["field_votes"]["recommended_fraud_type"]["winner"],"risk_level":x["field_votes"]["recommended_risk_level"]["winner"],"difficulty":r.get("difficulty","Hard"),"multi_turn":r.get("multi_turn",False)})
 return result
def run():
 api=API();cs=cases();rev=json.loads((OUT/"revised_candidate_skill_007.json").read_text(encoding="utf8"));old7=json.loads((S344/"candidate_skill_007.json").read_text(encoding="utf8"));old8=json.loads((S344/"candidate_skill_008.json").read_text(encoding="utf8"));sk=json.loads(SK002.read_text(encoding="utf8"));variants={"base":None,"sk002":sk,"old_007":old7,"revised_007":rev,"old_008":old8,"skill_combination":{"skill_id":"COMBO-SK002-007","bundle":[sk,rev]},"all_skills":{"skill_id":"ALL-CANDIDATES","bundle":[sk,old7,old8,rev]}}
 metrics={};base=None
 for name,skill in variants.items():
  rows=solve(api,cs,"s36-source-"+name,skill);write_jsonl(OUT/("source_"+name+"_outputs.jsonl"),rows);by={x["case_id"]:x for x in rows};fixed=[c["case_id"] for c in cs if by[c["case_id"]].get("run_status")=="valid" and by[c["case_id"]].get("binary_label")==c["label"]];metrics[name]={"source_total":6,"source_fixed":len(fixed),"source_fixed_case_ids":fixed}
 write_json(OUT/"source_error_repair_metrics.json",metrics);return metrics
