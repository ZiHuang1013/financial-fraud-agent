from __future__ import annotations

import hashlib, json, os, threading, time, uuid
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv

from .stage32 import parse_object
from .stage361_model_selection import PRICE_YUAN_PER_1K
from .storage import read_jsonl, write_jsonl

PROMPT='''你是独立中文金融欺诈数据审核模型。只审核给定题面、参考设计与Solver答案；不得假设这些案例已经确认错误，不得参考其他模型。
对每条分别判断题目有效性、参考标签、Solver是否正确和错误类型。证据引用必须逐字来自text。
只返回JSON：{"model_review":{"reviewer_model_id":"","requested_model":"","returned_model":"","cases":[{"case_id":"","question_valid":true,"question_validity_confidence":0.0,"reference_label_correct":true,"recommended_label":"fraud|normal|insufficient","recommended_fraud_type":"impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud|normal|insufficient","recommended_risk_level":"low|medium|high","solver_correct":false,"solver_error_types":[],"evidence_grounded":true,"decisive_evidence_sufficient":true,"suggested_cluster":"ERR-CLUSTER-001|ERR-CLUSTER-002|ERR-CLUSTER-003|new_cluster_candidate|no_model_error","skill_discovery_usable":true,"confidence":0.0,"evidence_quotes":[],"reason":""}]}}。
error_types只能用false_positive,false_negative,false_normal,false_insufficient,wrong_fraud_type,wrong_risk_level,evidence_grounding_error,missed_late_risk,overreacted_to_risk_word,ignored_verified_normal_evidence,identity_verification_failure,insufficient_boundary_failure,no_error,question_invalid,label_problem,other。'''

class ReviewAPI:
    def __init__(self, out: Path, prompt_version="stage3.6.1-v1"):
        self.out=out;self.path=out/"api_calls.jsonl";self.prompt_version=prompt_version;self.lock=threading.Lock();load_dotenv()
        self.base=os.getenv("CHATANYWHERE_BASE_URL","https://api.chatanywhere.tech/v1").rstrip("/");self.key=os.getenv("CHATANYWHERE_API_KEY","")
        if not self.key: raise RuntimeError("missing_api_key")
    def request_id(self,model,task,system,payload):
        raw=json.dumps(payload,ensure_ascii=False,sort_keys=True)
        return hashlib.sha256(f"{self.prompt_version}|{model}|{task}|{system}|{raw}".encode()).hexdigest()[:24]
    def call(self,family,model,task,system,payload,max_tokens=6500):
        rid=self.request_id(model,task,system,payload)
        with self.lock:
            cached=next((x for x in read_jsonl(self.path) if x.get("request_id")==rid and x.get("parse_status")=="valid"),None)
        if cached:return cached
        body={"model":model,"messages":[{"role":"system","content":system},{"role":"user","content":json.dumps(payload,ensure_ascii=False)}],"temperature":0,"max_tokens":max_tokens}
        last=""
        for attempt in range(3):
            start=time.perf_counter()
            try:
                req=Request(self.base+"/chat/completions",data=json.dumps(body,ensure_ascii=True).encode("utf-8"),headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json; charset=utf-8","X-Request-ID":rid},method="POST")
                with urlopen(req,timeout=240) as response: raw=json.loads(response.read().decode("utf-8"),strict=False)
                content=raw["choices"][0]["message"].get("content") or raw["choices"][0]["message"].get("reasoning_content") or "";parsed=parse_object(content);usage=raw.get("usage",{});inp=int(usage.get("prompt_tokens",0)or 0);out=int(usage.get("completion_tokens",0)or 0);prices=PRICE_YUAN_PER_1K[family]
                result={"run_id":str(uuid.uuid4()),"request_id":rid,"task_id":task,"agent_role":"five_model_reviewer","provider_family":family,"requested_model":model,"returned_model":raw.get("model",model),"prompt_version":self.prompt_version,"timestamp":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"raw_response":content,"parsed_response":parsed,"parse_status":"valid","retry_count":attempt,"latency_ms":round((time.perf_counter()-start)*1000),"input_tokens":inp,"output_tokens":out,"estimated_cost":round(inp/1000*prices[0]+out/1000*prices[1],6),"error_type":""};self._save(result);return result
            except (HTTPError,URLError,TimeoutError,OSError,IncompleteRead,ValueError,KeyError,json.JSONDecodeError) as exc:
                last=f"{type(exc).__name__}:{exc}";time.sleep(min(2**attempt,4))
        result={"run_id":str(uuid.uuid4()),"request_id":rid,"task_id":task,"agent_role":"five_model_reviewer","provider_family":family,"requested_model":model,"returned_model":"","prompt_version":self.prompt_version,"timestamp":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"raw_response":"","parsed_response":None,"parse_status":"failed","retry_count":3,"latency_ms":0,"input_tokens":0,"output_tokens":0,"estimated_cost":0,"error_type":last};self._save(result);return result
    def _save(self,row):
        with self.lock:
            rows=[x for x in read_jsonl(self.path) if x.get("request_id")!=row["request_id"]];write_jsonl(self.path,rows+[row])

def public_case(row):
    return {"case_id":row["case_id"],"text":row["text"],"dialogue_turns":row.get("dialogue_turns",[]),"reference_label":row["reference_label"],"reference_fraud_type":row["reference_fraud_type"],"reference_risk_level":row["reference_risk_level"],"decisive_evidence":row.get("decisive_evidence",[]),"counter_evidence":row.get("counter_evidence",[]),"missing_information":row.get("missing_information",[]),"solver_output":row["solver_prediction"]}
