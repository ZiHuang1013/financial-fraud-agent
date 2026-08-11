"""Frozen Router-Auto + Agent adapter used by the local competition sandbox."""
from __future__ import annotations
import json,os
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
from src.detector.llm_client import load_dotenv
from src.router.auto_skill_router import route,SKILL_ID

ROOT=Path(__file__).resolve().parents[1]
SKILL_PATH=ROOT/"data/self_play/v9/stage_3_9_4_formal_r4/candidate_skill_v1.0.1.json"
SYSTEM_PATH=ROOT/"prompts/sandbox_agent_system.txt"

class SandboxAgent:
    def __init__(self):
        load_dotenv();self.key=os.getenv("CHATANYWHERE_API_KEY","");self.base=os.getenv("CHATANYWHERE_BASE_URL","https://api.chatanywhere.tech/v1").rstrip("/");self.model=os.getenv("CHATANYWHERE_MODEL","deepseek-v4-pro");self.skill=json.loads(SKILL_PATH.read_text(encoding="utf8"));self.system=SYSTEM_PATH.read_text(encoding="utf8")
    @property
    def configured(self):return bool(self.key)
    def _signals(self,data):
        return {k:bool(data.get(k)) for k in ("transaction_initiated","unknown_payee","credential_shared","screen_sharing","remote_control_active","crypto_payment","advance_fee","officially_verified")}
    def _route(self,text,data):
        s=self._signals(data);tx={"unknown_payee":s["unknown_payee"],"crypto_payment":s["crypto_payment"],"advance_fee":s["advance_fee"]};terminal={"credential_shared":s["credential_shared"],"screen_sharing":s["screen_sharing"],"remote_control_active":s["remote_control_active"]};d=route(text,transaction_signals=tx,terminal_signals=terminal)
        if s["officially_verified"] and not d["hard_risk_signals"]:d.update(action="do_not_load",skill_ids=[],reason_code="verified_normal_closed_loop",verified_normal_signals=sorted(set(d["verified_normal_signals"]+["user_confirmed_official_verification"])))
        return d,s
    def _local(self,text,d,s):
        hard=d["hard_risk_signals"]
        if hard:label,risk,reason="fraud","high","检测到明确的可操作硬风险行为，优先按高风险诈骗处理。"
        elif d["reason_code"]=="verified_normal_closed_loop":label,risk,reason="normal","low","存在已完成的官方核验闭环，当前未发现明确诈骗行为。"
        elif d["action"]=="load":label,risk,reason="insufficient","medium","当前只有可疑线索，关键事实不足，需要进一步核实。"
        else:label,risk,reason="insufficient","medium","现有事实不足以稳定区分正常与诈骗，建议补充核验。"
        return {"fraud_judgment":label,"transaction_risk":risk,"confidence":.92 if hard else .72 if label=="normal" else .58,"fraud_type":"硬风险行为" if hard else "信息不足" if label=="insufficient" else "未发现明确诈骗","evidence":hard or d["verified_normal_signals"] or d["ambiguity_signals"],"missing_information":[] if label!="insufficient" else ["对方真实身份与官方渠道核验结果","是否提出转账、验证码、远控或平台外操作"],"follow_up_questions":[] if label!="insufficient" else ["是否已通过官方客服电话或App核实？","对方是否要求转账、提供验证码或开启屏幕共享？"],"recommended_intervention":["recommend_pause","manual_review"] if risk=="high" else ["allow"] if risk=="low" else ["targeted_question","step_up_authentication"],"reason":reason,"engine":"local_demo_rules","model":"","usage":{}}
    def _call(self,text,amount,d,s):
        system=self.system
        if d["action"]=="load":system+="\n\n本次路由器允许加载以下Auto-Evolved Skill。严格遵守其适用和不适用边界：\n"+json.dumps(self.skill,ensure_ascii=False)
        payload={"model":self.model,"messages":[{"role":"system","content":system},{"role":"user","content":json.dumps({"text":text,"amount":amount,"simulated_signals":s,"router_decision":d},ensure_ascii=False)}],"temperature":0,"max_tokens":1200,"response_format":{"type":"json_object"}}
        req=Request(self.base+"/chat/completions",data=json.dumps(payload,ensure_ascii=False).encode("utf8"),headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"},method="POST")
        try:
            with urlopen(req,timeout=90) as resp:raw=json.loads(resp.read().decode("utf8"))
        except (HTTPError,URLError,TimeoutError) as exc:raise RuntimeError(f"模型接口调用失败：{exc}") from exc
        content=raw["choices"][0]["message"]["content"].strip().replace("```json","").replace("```","");x=json.loads(content);x.update(engine="router_auto_llm",model=self.model,usage=raw.get("usage",{}));return x
    def analyze(self,data):
        text=str(data.get("text","")).strip();amount=float(data.get("amount",0) or 0);d,s=self._route(text,data);mode=data.get("engine","auto");warning=""
        if mode!="simulation" and self.configured:
            try:x=self._call(text,amount,d,s)
            except Exception as exc:
                if mode=="llm":raise
                x=self._local(text,d,s);warning=f"模型调用失败，已回退本地演示模式：{exc}"
        else:
            x=self._local(text,d,s);warning="当前使用本地演示模式，不代表大模型实测结果" if mode=="simulation" or not self.configured else ""
        if d["hard_risk_signals"]:
            x["fraud_judgment"]="fraud";x["transaction_risk"]="high";iv=set(x.get("recommended_intervention",[]));iv.update({"recommend_pause","manual_review"});x["recommended_intervention"]=sorted(iv);x["safety_override"]="deterministic_hard_risk_guard"
        x["router_decision"]=d;x["simulated_signals"]=s;x["skills_loaded"]=d["skill_ids"];x["warning"]=warning;x["prototype_notice"]="比赛原型；模拟信号；不执行真实冻结或止付";return x

