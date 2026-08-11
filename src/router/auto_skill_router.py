"""Deterministic, auditable router for AUTO-SK-R4-001."""
from __future__ import annotations
import re

SKILL_ID="AUTO-SK-R4-001@1.0.1"

HARD_PATTERNS={
    "credential_request":r"(?:索要|提供|输入|告诉|获取).{0,8}(?:验证码|银行卡密码|登录密码|支付密码)",
    "remote_control":r"(?:开启|打开|要求|诱导|下载).{0,10}(?:屏幕共享|远程控制|会议软件|远控软件)",
    "abnormal_payment":r"(?:要求|诱导|必须|让.{0,3})(?:转账|付款|汇款|充值|购买.{0,3}虚拟币)|(?:安全账户|个人账户|USDT|虚拟币钱包)",
    "advance_fee":r"(?:缴纳|支付|收取).{0,8}(?:保证金|解冻金|认证金|刷流水|公证费|税费)",
    "phishing_credentials":r"(?:非官方|钓鱼|陌生).{0,12}(?:链接|网站|App|APP).{0,16}(?:输入|填写|提供).{0,8}(?:密码|验证码|银行卡|身份信息)",
}
NORMAL_PATTERNS={
    "official_verified":r"(?:官方App|官方APP|官方客服|银行柜台|官网).{0,20}(?:确认|核实|验证).{0,8}(?:真实|正常|无异常|通过|确有)",
    "business_closed_loop":r"(?:OA审批|数字签名|白名单|实名账户|对公账户).{0,20}(?:通过|一致|核验|留存|合同)",
}
AMBIGUITY_PATTERNS={
    "identity_unverified":r"(?:自称|身份不明|身份未核实|无法确认身份)",
    "no_action_yet":r"(?:尚未|还没有|没有|未).{0,14}(?:转账|付款|链接|验证码|密码|具体操作|敏感信息)",
    "details_pending":r"(?:稍后|之后).{0,8}(?:说明|告知).{0,8}(?:操作|流程|要求)|只让我保持电话畅通",
    "verification_pending":r"(?:待核实|需要核实|无法确认|尚不清楚|不确定).{0,16}(?:链接|域名|身份|资质|牌照|收款|平台|用途)?",
}

def _hits(patterns,text): return [name for name,p in patterns.items() if re.search(p,text,re.I)]

def route(text:str, dialogue_turns=None, transaction_signals=None, terminal_signals=None):
    full=" ".join([text or ""]+[str(x) for x in (dialogue_turns or [])])
    hard=_hits(HARD_PATTERNS,full); normal=_hits(NORMAL_PATTERNS,full); ambiguous=_hits(AMBIGUITY_PATTERNS,full)
    # Explicit negation of future actions is ambiguity evidence, not a hard-risk event.
    if re.search(r"(?:没有|尚未|未).{0,12}(?:要求|提出|收到|发生).{0,8}(?:转账|付款|验证码|密码|链接)",full):
        hard=[]; ambiguous=sorted(set(ambiguous+["explicit_absence_of_action"]))
    external=[]
    for key,val in {**(transaction_signals or {}),**(terminal_signals or {})}.items():
        if val and key in {"credential_shared","remote_control_active","screen_sharing","unknown_payee","crypto_payment","advance_fee"}: external.append(key)
    hard=sorted(set(hard+external))
    if hard: action="do_not_load"; reason="hard_risk_priority"
    elif normal: action="do_not_load"; reason="verified_normal_closed_loop"
    elif ambiguous: action="load"; reason="missing_decisive_facts"
    else: action="do_not_load"; reason="default_safe_no_route"
    return {"action":action,"skill_ids":[SKILL_ID] if action=="load" else [],"hard_risk_signals":hard,"verified_normal_signals":normal,"ambiguity_signals":ambiguous,"reason_code":reason,"max_loaded_skills":1,"audit_explanation":f"{reason}; hard={hard}; normal={normal}; ambiguous={ambiguous}"}

