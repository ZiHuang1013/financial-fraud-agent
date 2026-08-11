from src.router.auto_skill_router import route,SKILL_ID

def test_loads_for_missing_facts():
    x=route("一个自称客服的人联系我，目前还没有收到链接或付款要求，只让我保持电话畅通。")
    assert x["action"]=="load" and x["skill_ids"]==[SKILL_ID]

def test_hard_risk_blocks_boundary_skill():
    x=route("对方要求我开启屏幕共享，并把银行卡验证码告诉他。")
    assert x["action"]=="do_not_load" and x["reason_code"]=="hard_risk_priority"

def test_verified_normal_not_loaded():
    x=route("我通过银行官方客服核实确认业务真实，已经验证通过。")
    assert x["action"]=="do_not_load"

def test_negation_not_hard_risk():
    x=route("新号码自称同学，目前没有提出转账、验证码或链接要求。")
    assert x["action"]=="load" and not x["hard_risk_signals"]

