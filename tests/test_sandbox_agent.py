from src.sandbox_agent import SandboxAgent

def agent():
    x=SandboxAgent();x.key="";return x

def test_hard_risk_guard():
    x=agent().analyze({"text":"对方要求开启屏幕共享并把验证码告诉他","engine":"simulation"})
    assert x["fraud_judgment"]=="fraud" and x["transaction_risk"]=="high" and not x["skills_loaded"]

def test_ambiguous_loads_skill():
    x=agent().analyze({"text":"自称客服的人说稍后说明，目前没有提出转账或验证码要求","engine":"simulation"})
    assert x["fraud_judgment"]=="insufficient" and x["skills_loaded"]

def test_official_verified_normal():
    x=agent().analyze({"text":"已通过官方客服核实确认业务真实","officially_verified":True,"engine":"simulation"})
    assert x["fraud_judgment"]=="normal" and not x["skills_loaded"]

