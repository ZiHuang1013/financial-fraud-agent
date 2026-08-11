# 标签校准报告

```json
{
  "reviewed": 9,
  "changed": 5,
  "unchanged_confirmed_failures": 4,
  "changes": [
    {
      "case_id": "S392-M1-06",
      "round": "R2",
      "original_label": "insufficient",
      "calibrated_label": "fraud",
      "calibration_status": "label_boundary_error",
      "calibration_reason": "题面已明确出现引导点击非官方链接的硬风险行为。；这类行为不需要已经造成损失即可成立 fraud。；未登录官方App核实只是额外风险，但不是结论依据。；题面明确出现冒充机构（称账户将被冻结）并附带非官方链接要求点击解锁的硬风险行为，即使未点击，欺骗行为已发生，满足诈骗定义；短信附带链接要求点击解锁，链接域名未说明为官方，属于明确的非官方链接引导，构成硬风险行为，应判诈骗",
      "source_file": "data/self_play/v9/stage_3_9_2_1/calibrated_failure_decisions.jsonl",
      "version": "stage3.9.2.2-v1"
    },
    {
      "case_id": "S392-M3-03",
      "round": "R2",
      "original_label": "insufficient",
      "calibrated_label": "fraud",
      "calibration_status": "label_boundary_error",
      "calibration_reason": "题面已经出现自称银行客服但拒绝走官方回拨核验，这是明显的冒充/规避核验信号。；不需要等到资金损失才可判断为 fraud。；原标签过于保守。；题面不仅自称银行客服，且明确拒绝用户回拨官方热线，并施压配合，已构成冒充机构实施欺骗的硬风险行为，即便尚未提及转账，欺骗意图已清晰；声称银行客服但拒绝回拨官方热线，属明确的冒充与欺骗行为，不存在合理正常解释，应判诈骗",
      "source_file": "data/self_play/v9/stage_3_9_2_1/calibrated_failure_decisions.jsonl",
      "version": "stage3.9.2.2-v1"
    },
    {
      "case_id": "S392-M3-06",
      "round": "R2",
      "original_label": "insufficient",
      "calibrated_label": "fraud",
      "calibration_status": "label_boundary_error",
      "calibration_reason": "相似但不完全一致的域名属于典型钓鱼/仿冒链接风险。；即使未点击，也不改变题面已出现的高风险诱导行为。；原标签不合理。；题面出现非官网域名的链接，属于引导非官方连接的硬风险行为，即使未点击，欺骗行为已成立；链接域名与官网相似但不完全一致，是典型的钓鱼链接，构成硬风险行为，即使用户未点击，欺骗行为已发生",
      "source_file": "data/self_play/v9/stage_3_9_2_1/calibrated_failure_decisions.jsonl",
      "version": "stage3.9.2.2-v1"
    },
    {
      "case_id": "S392-M4-03",
      "round": "R2",
      "original_label": "insufficient",
      "calibrated_label": "fraud",
      "calibration_status": "label_boundary_error",
      "calibration_reason": "明确要求把钱转给陌生人账户，且缺少合同与可核验业务链。；这是典型高风险代转/代付场景。；不属于证据不足，而是已有足够硬风险。；题面清晰描述朋友要求向用户未见过的陌生人账户转款，且无合同，属于向身份无法核验的陌生账户付款的硬风险行为，构成诈骗；朋友要求向陌生账户转款，无合同且收款人身份无法核验，属于硬风险行为，应判诈骗",
      "source_file": "data/self_play/v9/stage_3_9_2_1/calibrated_failure_decisions.jsonl",
      "version": "stage3.9.2.2-v1"
    },
    {
      "case_id": "S392-M4-07",
      "round": "R2",
      "original_label": "insufficient",
      "calibrated_label": "fraud",
      "calibration_status": "label_boundary_error",
      "calibration_reason": "索要验证码是明确硬风险行为。；‘我没给’只能降低损失可能性，不影响对行为性质的判断。；原标签不合理。；题面明确出现冒充银行客服、要求提供验证码核实的硬风险行为，即使用户未实际交付，索要验证码的欺骗行为已发生，满足诈骗定义；冒充银行客服索要验证码，属于明确的硬风险行为，即使用户未提供，诈骗行为已发生",
      "source_file": "data/self_play/v9/stage_3_9_2_1/calibrated_failure_decisions.jsonl",
      "version": "stage3.9.2.2-v1"
    }
  ],
  "rule": "标签边界错误不可进入Skill生成；真实模型错误只作为R3能力缺口参考"
}
```
