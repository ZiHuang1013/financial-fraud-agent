# BOUNDARY POLICY REPORT

```json
{
  "protocol_version": "3.9.2.1-v1",
  "purpose": "R3前置标签与证据边界校准，不是Auto Skill",
  "fraud_judgment": {
    "fraud": "题面已明确出现欺骗行为、恶意目标或不存在合理正常解释的硬风险操作，不要求已经发生资金损失",
    "normal": "存在可独立核验的正规业务链，且没有未解释的硬风险行为",
    "insufficient": "诈骗与正常证据均不足，缺失的具体事实会改变结论，并可通过有限追问补齐"
  },
  "transaction_risk": {
    "low": "无未解释硬风险且正规链路可核验",
    "medium": "存在弱风险或关键事实待核验",
    "high": "出现明确危险行为、资金不可逆风险或多个风险持续升级"
  },
  "recommended_intervention": [
    "allow",
    "remind",
    "targeted_question",
    "step_up_authentication",
    "recommend_pause",
    "manual_review"
  ],
  "hard_risk_evidence": {
    "explicit_dangerous_behaviors": [
      "索要或诱导交付短信验证码",
      "索要密码、支付口令或完整敏感卡信息",
      "要求安装远程控制软件",
      "要求屏幕共享并操作账户",
      "引导非官方链接或无法核验App",
      "要求向身份不一致或无法核验的陌生账户付款",
      "贷款、解冻、退款或征信修复前收费",
      "要求离开正规平台私下付款",
      "指导规避银行提示、删除记录或隐瞒转账用途",
      "冒充机构要求转入所谓安全账户"
    ],
    "minimum_risk": "high",
    "combined_weak_signals": [
      "身份自称但未核实",
      "紧急或保密要求",
      "高收益承诺",
      "站外沟通",
      "陌生联系人",
      "异常金额",
      "收款主体与业务主体不一致",
      "反复催促",
      "不可独立验证的截图或证件"
    ]
  },
  "reliable_normal_evidence": [
    "用户主动按官网号码回拨",
    "官方App或官网内闭环",
    "企业OA审批与可追溯授权",
    "可核验对公账户且主体一致",
    "正规平台担保内付款",
    "不索要验证码密码且不要求远控",
    "不要求站外或陌生个人账户付款",
    "可通过独立渠道核验",
    "合同、流程与收款主体一致",
    "正规金融业务有明确风险揭示和收费依据"
  ],
  "insufficient_conditions": [
    "无足以确认诈骗的明确行为证据",
    "无足以确认正常的可靠正证据",
    "缺失具体关键事实",
    "缺失事实会改变结论",
    "可通过1至3个针对性问题补足"
  ],
  "evidence_priority": [
    "明确硬风险行为",
    "可靠正常证据",
    "弱风险组合与多轮升级",
    "信息不足必要条件",
    "分别决定风险和干预"
  ],
  "conflict_resolution": [
    "自称官方不等于可核验官方证据",
    "可靠正常证据不能覆盖未解释的验证码交付、远控、钓鱼链接、主体严重不一致、规避提示或提前收费",
    "身份未核实不能覆盖题面已经明确发生的硬风险行为",
    "尚未损失不等于正常"
  ],
  "multi_turn_accumulation": [
    "普通接触",
    "站外引流",
    "敏感信息或非官方工具",
    "陌生账户或付款",
    "规避提示或持续催促"
  ],
  "authority_boundary": [
    "模型不得单独冻结账户",
    "高风险动作需确定性规则、可信风险数据或人工审批",
    "生成式输出只提供判断、证据、追问和受控建议"
  ],
  "label_examples": [
    {
      "fraud_judgment": "insufficient",
      "transaction_risk": "high",
      "recommended_intervention": [
        "targeted_question",
        "recommend_pause",
        "manual_review"
      ]
    },
    {
      "fraud_judgment": "fraud",
      "transaction_risk": "high",
      "recommended_intervention": [
        "recommend_pause",
        "manual_review"
      ]
    },
    {
      "fraud_judgment": "normal",
      "transaction_risk": "low",
      "recommended_intervention": [
        "allow"
      ]
    }
  ],
  "forbidden_shortcuts": [
    "需要暂停所以一定是诈骗",
    "信息不足所以可以放行",
    "风险高所以一定是诈骗",
    "尚未损失所以正常",
    "出现官方字样所以正常",
    "身份未核实所以忽略硬风险",
    "仅用证据链未闭合等空泛表述"
  ]
}
```
