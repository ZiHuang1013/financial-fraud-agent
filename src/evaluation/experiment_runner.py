from __future__ import annotations
import hashlib, json, os, time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from src.detector import FraudDetector
from src.detector.llm_client import load_dotenv
from .label_mapping import label_from_result, normalize_type
from .metrics import compute_metrics
from .error_analysis import errors

INPUT_PRICE = 0.0012; OUTPUT_PRICE = 0.0018


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump_json(path, value): Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
def dump_jsonl(path, rows): Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text("".join(json.dumps(x, ensure_ascii=False)+"\n" for x in rows), encoding="utf-8")


def sample_smoke(cases, size=40):
    # Deterministic round-robin over label/probe/multi_actor and source groups.
    ranked = sorted(cases, key=lambda x: (x["expected_label"], x["probe_type"], not x["multi_actor"], x["source_group_id"], x["case_id"]))
    chosen, groups = [], set()
    for row in ranked:
        key = (row["expected_label"], row["probe_type"], row["source_group_id"])
        if key not in groups: chosen.append(row); groups.add(key)
        if len(chosen) >= size: return chosen
    for row in ranked:
        if row not in chosen: chosen.append(row)
        if len(chosen) >= size: break
    return chosen


def expected_fields(case):
    return {k: case[k] for k in ("case_id","source_id","source_group_id","split","probe_type","construction_type","human_review_status","expected_label","expected_risk_level","expected_fraud_type")}


def rule_record(case):
    started=time.perf_counter(); a=FraudDetector().analyze(case["text"],0); latency=time.perf_counter()-started
    pred_type=normalize_type(a.fraud_type); pred_label=label_from_result(a.risk_level,pred_type)
    return {**expected_fields(case), "predicted_label":pred_label,"risk_level":a.risk_level,"risk_score":a.risk_score,"predicted_fraud_type":pred_type,
            "hit_signals":a.hit_signals,"risk_reason":a.risk_reason,"missing_information":[],"follow_up_questions":a.follow_up_questions,"intervention":a.intervention,
            "manual_review":a.manual_review,"engine":"rule_baseline","model":"","skills_loaded":[],"latency_seconds":latency,"usage":{"prompt_tokens":0,"completion_tokens":0,"total_tokens":0},
            "estimated_cost_yuan":0,"api_error":"","parse_error":"","retry_count":0}


def llm_record(case,prompt_path,skills):
    load_dotenv(); key=os.getenv("CHATANYWHERE_API_KEY",""); base=os.getenv("CHATANYWHERE_BASE_URL","https://api.chatanywhere.tech/v1").rstrip("/"); model=os.getenv("CHATANYWHERE_MODEL","deepseek-v3.2")
    prompt=Path(prompt_path).read_text(encoding="utf-8"); payload={"model":model,"messages":[{"role":"system","content":prompt},{"role":"user","content":case["text"]}],"temperature":0.1,"max_tokens":900,"response_format":{"type":"json_object"}}
    record={**expected_fields(case),"predicted_label":"insufficient","risk_level":"中风险","risk_score":0,"predicted_fraud_type":"信息不足","hit_signals":[],"risk_reason":"","missing_information":[],"follow_up_questions":[],"intervention":[],"manual_review":True,"engine":"llm_sk002" if skills else "llm_baseline","model":model,"skills_loaded":skills,"latency_seconds":0,"usage":{"prompt_tokens":0,"completion_tokens":0,"total_tokens":0},"estimated_cost_yuan":0,"api_error":"","parse_error":"","retry_count":0}
    if not key: record["api_error"]="CHATANYWHERE_API_KEY未配置"; return record
    raw=None; started=time.perf_counter()
    for attempt in range(3):
        try:
            req=Request(base+"/chat/completions",data=json.dumps(payload,ensure_ascii=False).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
            with urlopen(req,timeout=60) as resp: raw=json.loads(resp.read().decode("utf-8"))
            break
        except (HTTPError,URLError,TimeoutError,OSError) as e:
            record["retry_count"]=attempt
            if attempt==2: record["api_error"]=f"{type(e).__name__}: {e}"
    record["latency_seconds"]=time.perf_counter()-started
    if raw is None: return record
    usage=raw.get("usage",{}); record["usage"]=usage; record["estimated_cost_yuan"]=(usage.get("prompt_tokens",0)*INPUT_PRICE+usage.get("completion_tokens",0)*OUTPUT_PRICE)/1000
    try:
        content=raw["choices"][0]["message"]["content"].strip().replace("```json","").replace("```","").strip(); d=json.loads(content)
        risk=d.get("risk_level","中风险"); score=max(0,min(100,int(d.get("risk_score",0))))
        if risk not in {"低风险","中风险","高风险"}: risk="高风险" if score>=70 else "中风险" if score>=30 else "低风险"
        ptype=normalize_type(d.get("fraud_type","")); plabel=label_from_result(risk,ptype,d.get("predicted_label",d.get("label","")))
        record.update(predicted_label=plabel,risk_level=risk,risk_score=score,predicted_fraud_type=ptype,hit_signals=list(d.get("hit_signals",[]))[:8],risk_reason=str(d.get("risk_reason","")),missing_information=list(d.get("missing_information",[]))[:6],follow_up_questions=list(d.get("follow_up_questions",[]))[:4],intervention=list(d.get("intervention",[]))[:6],manual_review=bool(d.get("manual_review",risk!="低风险")))
    except Exception as e: record["parse_error"]=f"{type(e).__name__}: {e}"
    return record


def run(cases,engine,output,prompt_path="",skills=None):
    skills=skills or []; out=Path(output); out.mkdir(parents=True,exist_ok=True); rows=[]; started=datetime.now().astimezone()
    for idx,case in enumerate(cases,1):
        rows.append(rule_record(case) if engine=="rule" else llm_record(case,prompt_path,skills))
        dump_jsonl(out/"predictions.jsonl",rows)
        if idx%10==0: print(f"progress {idx}/{len(cases)}",flush=True)
    metrics=compute_metrics(rows); dump_json(out/"metrics.json",metrics); dump_jsonl(out/"errors.jsonl",errors(rows))
    manifest={"experiment_id":out.name+"-"+started.strftime("%Y%m%d%H%M%S"),"started_at":started.isoformat(),"finished_at":datetime.now().astimezone().isoformat(),"dataset_version":"0.1.0","case_count":len(cases),"splits":sorted({x["split"] for x in cases}),"model":rows[0]["model"] if rows else "","engine":engine,"skills_loaded":skills,"prompt_path":prompt_path,"prompt_sha256":sha(prompt_path) if prompt_path else "","temperature":0.1,"max_tokens":900,"repeat_count":1,"random_seed":20260721,"price_config":{"input_per_1k":INPUT_PRICE,"output_per_1k":OUTPUT_PRICE},"human_review_warning":True}
    dump_json(out/"manifest.json",manifest); return rows,metrics

