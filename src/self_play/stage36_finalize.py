"""Refresh Stage 3.6 reports after source-error paired evaluation."""
from __future__ import annotations
import json,statistics
from .config import ROOT
from .stage36_postprocess import run as derived
from .storage import read_jsonl,write_json
OUT=ROOT/"data/self_play/v7/stage_3_6";REPORT=ROOT/"reports/self_play/stage_3_6"
def run():
 m=derived();source=json.loads((OUT/"source_error_repair_metrics.json").read_text(encoding="utf8"))
 for name,value in source.items():
  if name in m:m[name].update(value)
 # Revised 007 fails because it does not beat old 007 on source repair, has two regressions,
 # and drops fraud recall on the new development set.
 m["revised_007"]["development_passed"]=False
 write_json(OUT/"per_skill_metrics.json",m)
 raw=read_jsonl(OUT/"api_calls.jsonl");u={x["request_id"]:x for x in raw};ok=[x for x in u.values() if x.get("parse_status")=="valid"];lat=sorted(x["latency_ms"] for x in ok);cost={"api_calls":len(u),"api_failures":len(u)-len(ok),"input_tokens":sum(x.get("input_tokens",0) for x in u.values()),"output_tokens":sum(x.get("output_tokens",0) for x in u.values()),"estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in u.values()),6),"average_latency_ms":round(statistics.mean(lat),1) if lat else 0,"p95_latency_ms":lat[max(0,int(.95*len(lat))-1)] if lat else 0};write_json(OUT/"cost_latency.json",cost)
 summary=json.loads((OUT/"run_manifest.json").read_text(encoding="utf8"));summary["skill_metrics"]=m;summary["source_error_repair_metrics"]=source;summary["cost"]=cost;summary["decision"].update(candidate_007="revise",recommend_stage37=False);summary["professional_conclusion"]="定向Challenger有效发现错误，但修订007未优于旧007修复来源错误，并产生回退及诈骗召回下降；先做3.6.2修订，不进入3.7。";write_json(OUT/"run_manifest.json",summary);write_json(REPORT/"stage_3_6_metrics.json",summary)
 (REPORT/"PER_SKILL_VALIDATION_REPORT.md").write_text("# PER SKILL VALIDATION REPORT\n\n```json\n"+json.dumps({"development":m,"source_errors":source},ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8")
 (REPORT/"NEXT_STAGE_READINESS.md").write_text("# NEXT STAGE READINESS\n\n当前不建议进入3.7。定向Challenger有效，但修订007仅修复来源错误2/6，低于旧007的3/6；同时在47条新开发题上产生2条回退并使诈骗召回从1.00降至0.96。下一步应做3.6.2：简化007规则、修复两条回退、重新复测来源错误与小型独立开发集。\n",encoding="utf8")
 (REPORT/"COST_AND_LATENCY_REPORT.md").write_text("# COST AND LATENCY REPORT\n\n```json\n"+json.dumps(cost,ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8")
 (REPORT/"STAGE_3_6_REPORT.md").write_text("# STAGE 3 6 REPORT\n\n```json\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\n```\n",encoding="utf8")
 return summary
