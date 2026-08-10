# R3 READINESS

```json
{
  "input_agent": "Auto-R2-SAFE-INHERIT",
  "r3_ready": true,
  "calibrated_failure_mechanisms": [
    {
      "case_id": "S392-M1-03",
      "calibrated_label": "insufficient"
    },
    {
      "case_id": "S392-M1-09",
      "calibrated_label": "insufficient"
    },
    {
      "case_id": "S392-M2-02",
      "calibrated_label": "fraud"
    },
    {
      "case_id": "S392-M3-09",
      "calibrated_label": "insufficient"
    }
  ],
  "removed_label_boundary_errors": [
    "S392-M1-06",
    "S392-M3-03",
    "S392-M3-06",
    "S392-M4-03",
    "S392-M4-07"
  ],
  "unresolved_case_count": 0,
  "hard_risk_priority": [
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
  "reliable_normal_protection": [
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
  "insufficient_boundary": [
    "无足以确认诈骗的明确行为证据",
    "无足以确认正常的可靠正证据",
    "缺失具体关键事实",
    "缺失事实会改变结论",
    "可通过1至3个针对性问题补足"
  ],
  "r3_challenger_focus": [
    "硬风险覆盖信息不足",
    "可靠正常正证据保护",
    "成对边界但不得读取冻结题",
    "多轮风险累积",
    "标签风险干预分离"
  ],
  "forbidden_broad_skills": [
    "信息不足时保持谨慎",
    "证据链未闭合时不要判断",
    "建议进一步核实",
    "高风险但信息不足时统一降级"
  ],
  "allowed_skill_operations": [
    "add",
    "revise",
    "split",
    "merge",
    "observe",
    "reject"
  ],
  "validation_gates": [
    "至少修复1条未见目标错误",
    "修复数大于新增错误",
    "新增明确诈骗漏报为0",
    "新增严重正常误拦为0",
    "高风险召回不下降"
  ],
  "r3_stop_conditions": [
    "单候选最多修订一次",
    "候选最多3个",
    "安全硬门槛失败立即拒绝",
    "费用上限",
    "正式测试或数据泄漏风险"
  ]
}
```
