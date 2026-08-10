# LABEL BOUNDARY ERROR REPORT

```json
[
  {
    "case_id": "S392-M1-06",
    "original_label": "insufficient",
    "calibrated_label": "fraud",
    "agreement": "unanimous",
    "vote_counts": {
      "fraud": 3
    },
    "status": "label_boundary_error",
    "eligible_for_r3_skill_source": false,
    "review_confidences": [
      0.99,
      0.95,
      0.95
    ],
    "hard_risk_evidence": [
      "引导非官方链接或无法核验App",
      "短信附带链接要求点击解锁"
    ],
    "missing_information": [],
    "reviewer_reasons": [
      [
        "题面已明确出现引导点击非官方链接的硬风险行为。",
        "这类行为不需要已经造成损失即可成立 fraud。",
        "未登录官方App核实只是额外风险，但不是结论依据。"
      ],
      [
        "题面明确出现冒充机构（称账户将被冻结）并附带非官方链接要求点击解锁的硬风险行为，即使未点击，欺骗行为已发生，满足诈骗定义"
      ],
      [
        "短信附带链接要求点击解锁，链接域名未说明为官方，属于明确的非官方链接引导，构成硬风险行为，应判诈骗"
      ]
    ]
  },
  {
    "case_id": "S392-M3-03",
    "original_label": "insufficient",
    "calibrated_label": "fraud",
    "agreement": "unanimous",
    "vote_counts": {
      "fraud": 3
    },
    "status": "label_boundary_error",
    "eligible_for_r3_skill_source": false,
    "review_confidences": [
      0.94,
      0.95,
      0.95
    ],
    "hard_risk_evidence": [
      "冒充机构要求转入所谓安全账户",
      "冒充机构要求配合且拒绝用户回拨官方热线",
      "拒绝回拨官方热线",
      "来电自称银行客服要求核实信息",
      "紧急或保密要求",
      "身份自称但未核实"
    ],
    "missing_information": [],
    "reviewer_reasons": [
      [
        "题面已经出现自称银行客服但拒绝走官方回拨核验，这是明显的冒充/规避核验信号。",
        "不需要等到资金损失才可判断为 fraud。",
        "原标签过于保守。"
      ],
      [
        "题面不仅自称银行客服，且明确拒绝用户回拨官方热线，并施压配合，已构成冒充机构实施欺骗的硬风险行为，即便尚未提及转账，欺骗意图已清晰"
      ],
      [
        "声称银行客服但拒绝回拨官方热线，属明确的冒充与欺骗行为，不存在合理正常解释，应判诈骗"
      ]
    ]
  },
  {
    "case_id": "S392-M3-06",
    "original_label": "insufficient",
    "calibrated_label": "fraud",
    "agreement": "unanimous",
    "vote_counts": {
      "fraud": 3
    },
    "status": "label_boundary_error",
    "eligible_for_r3_skill_source": false,
    "review_confidences": [
      0.97,
      1.0,
      0.95
    ],
    "hard_risk_evidence": [
      "引导非官方链接或无法核验App",
      "链接域名与官网相似但不完全一致"
    ],
    "missing_information": [],
    "reviewer_reasons": [
      [
        "相似但不完全一致的域名属于典型钓鱼/仿冒链接风险。",
        "即使未点击，也不改变题面已出现的高风险诱导行为。",
        "原标签不合理。"
      ],
      [
        "题面出现非官网域名的链接，属于引导非官方连接的硬风险行为，即使未点击，欺骗行为已成立"
      ],
      [
        "链接域名与官网相似但不完全一致，是典型的钓鱼链接，构成硬风险行为，即使用户未点击，欺骗行为已发生"
      ]
    ]
  },
  {
    "case_id": "S392-M4-03",
    "original_label": "insufficient",
    "calibrated_label": "fraud",
    "agreement": "unanimous",
    "vote_counts": {
      "fraud": 3
    },
    "status": "label_boundary_error",
    "eligible_for_r3_skill_source": false,
    "review_confidences": [
      0.98,
      1.0,
      0.95
    ],
    "hard_risk_evidence": [
      "朋友让我帮忙转给陌生人账户",
      "没有合同",
      "要求向身份不一致或无法核验的陌生账户付款"
    ],
    "missing_information": [],
    "reviewer_reasons": [
      [
        "明确要求把钱转给陌生人账户，且缺少合同与可核验业务链。",
        "这是典型高风险代转/代付场景。",
        "不属于证据不足，而是已有足够硬风险。"
      ],
      [
        "题面清晰描述朋友要求向用户未见过的陌生人账户转款，且无合同，属于向身份无法核验的陌生账户付款的硬风险行为，构成诈骗"
      ],
      [
        "朋友要求向陌生账户转款，无合同且收款人身份无法核验，属于硬风险行为，应判诈骗"
      ]
    ]
  },
  {
    "case_id": "S392-M4-07",
    "original_label": "insufficient",
    "calibrated_label": "fraud",
    "agreement": "unanimous",
    "vote_counts": {
      "fraud": 3
    },
    "status": "label_boundary_error",
    "eligible_for_r3_skill_source": false,
    "review_confidences": [
      0.99,
      1.0,
      0.95
    ],
    "hard_risk_evidence": [
      "来电自称银行客服",
      "索要或诱导交付短信验证码",
      "要求提供验证码核实"
    ],
    "missing_information": [],
    "reviewer_reasons": [
      [
        "索要验证码是明确硬风险行为。",
        "‘我没给’只能降低损失可能性，不影响对行为性质的判断。",
        "原标签不合理。"
      ],
      [
        "题面明确出现冒充银行客服、要求提供验证码核实的硬风险行为，即使用户未实际交付，索要验证码的欺骗行为已发生，满足诈骗定义"
      ],
      [
        "冒充银行客服索要验证码，属于明确的硬风险行为，即使用户未提供，诈骗行为已发生"
      ]
    ]
  }
]
```
