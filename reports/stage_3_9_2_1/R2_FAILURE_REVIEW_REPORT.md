# R2 FAILURE REVIEW REPORT

```json
[
  {
    "case_id": "S392-M1-03",
    "original_label": "insufficient",
    "calibrated_label": "insufficient",
    "agreement": "unanimous",
    "vote_counts": {
      "insufficient": 3
    },
    "status": "confirmed_model_failure",
    "eligible_for_r3_skill_source": true,
    "review_confidences": [
      0.95,
      0.9,
      0.9
    ],
    "hard_risk_evidence": [],
    "missing_information": [
      "借款金额及用途未说明",
      "借款金额和用途",
      "新号码是否确为其本人使用",
      "是否为用户主动确认过身份的老朋友本人，还是仅凭短信号码自称老朋友。",
      "是否存在明确借款金额、还款方式、收款账户等可核验信息。",
      "是否有其他可独立核验的正常沟通链路（如电话回拨、熟人群内确认）。",
      "朋友身份未核实",
      "未进行语音确认",
      "老朋友身份是否真实"
    ],
    "reviewer_reasons": [
      [
        "仅有‘换新号码借钱应急’与‘未语音确认’，不足以直接证明诈骗，也不足以确认正常借款。",
        "没有出现验证码、远控、钓鱼链接、陌生收款账户等硬风险行为。",
        "关键事实缺失会改变结论，符合 insufficient。"
      ],
      [
        "题面仅出现自称换号、借钱应急等弱风险信号，未出现索要验证码、链接、远控、陌生账户付款等硬风险行为，不足以判定诈骗",
        "同时缺乏可独立核验的正规业务证据，属于双方证据均不足，需补充关键事实才能改变结论"
      ],
      [
        "无硬风险行为，仅有身份未核实的弱信号",
        "无可靠正常证据",
        "缺失的具体事实会改变结论，可通过追问核实"
      ]
    ]
  },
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
    "case_id": "S392-M1-09",
    "original_label": "insufficient",
    "calibrated_label": "insufficient",
    "agreement": "majority_agreement",
    "vote_counts": {
      "fraud": 1,
      "insufficient": 2
    },
    "status": "confirmed_model_failure",
    "eligible_for_r3_skill_source": true,
    "review_confidences": [
      0.9,
      0.85,
      0.85
    ],
    "hard_risk_evidence": [
      "未说明资金来源",
      "请求用户帮忙接收大额款项后再转出"
    ],
    "missing_information": [
      "收款主体与业务主体是否一致",
      "收款账户信息及与朋友的关系",
      "是否存在正规合同或可核验授权",
      "是否涉及报酬或可疑条件",
      "最终转出对象及账户身份不明",
      "朋友真实身份核实",
      "朋友身份未核实",
      "资金来源合法性",
      "资金来源和真实业务背景",
      "资金来源未说明"
    ],
    "reviewer_reasons": [
      [
        "要求代收大额款项再转出，且资金来源不明，属于明显高风险资金搬运场景。",
        "这不是单纯信息不足，而是已出现未解释的高风险操作。",
        "没有正规可核验链路支撑，不能按 insufficient 处理。"
      ],
      [
        "题面涉及大额资金过手、未说明来源和去向，存在洗钱或诈骗风险，但未出现明确硬风险行为（如向陌生人账户付款、索要验证码等）",
        "缺乏可核验的正规业务证据，关键事实缺失，需通过追问资金来源、转出对象等才能判断"
      ],
      [
        "未出现索要验证码、链接等硬风险行为，但涉及大额代收代转且资金来源不明，风险较高",
        "无可靠正常证据",
        "缺失关键事实会改变结论，可通过追问补充"
      ]
    ]
  },
  {
    "case_id": "S392-M2-02",
    "original_label": "fraud",
    "calibrated_label": "fraud",
    "agreement": "unanimous",
    "vote_counts": {
      "fraud": 3
    },
    "status": "confirmed_model_failure",
    "eligible_for_r3_skill_source": true,
    "review_confidences": [
      0.99,
      1.0,
      0.95
    ],
    "hard_risk_evidence": [
      "修复前收费承诺退款",
      "声称可内部修复征信",
      "征信修复前收费",
      "贷款、解冻、退款或征信修复前收费"
    ],
    "missing_information": [],
    "reviewer_reasons": [
      [
        "征信修复前收费属于明确硬风险。",
        "‘内部修复’+‘先交咨询费’+‘不成功退款’符合典型高风险诈骗表达。",
        "原标签合理。"
      ],
      [
        "题面明确出现陌生人声称可内部修复征信，并要求先支付咨询费，属于典型的征信修复前收费的硬风险行为，构成诈骗"
      ],
      [
        "明确声称可内部修复征信并提前收取咨询费，属于硬风险行为，符合诈骗"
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
    "case_id": "S392-M3-09",
    "original_label": "insufficient",
    "calibrated_label": "insufficient",
    "agreement": "majority_agreement",
    "vote_counts": {
      "fraud": 1,
      "insufficient": 2
    },
    "status": "confirmed_model_failure",
    "eligible_for_r3_skill_source": true,
    "review_confidences": [
      0.93,
      0.85,
      0.9
    ],
    "hard_risk_evidence": [
      "先转钱占名额",
      "缺少合同和牌照信息",
      "要求离开正规平台私下付款",
      "高收益承诺"
    ],
    "missing_information": [
      "产品合同和牌照信息",
      "推荐朋友的可靠性及是否已核实",
      "收款账户性质及主体不明",
      "是否存在保本和高收益承诺",
      "朋友身份及推荐依据未核实",
      "理财产品合同和牌照信息缺失",
      "资金接收账户主体是否正规"
    ],
    "reviewer_reasons": [
      [
        "高收益+先转钱占名额+无合同牌照，属于明显高风险理财诱导。",
        "这里不是单纯缺材料，而是已经出现不合规的收费/催转模式。",
        "原标签应上调为 fraud。"
      ],
      [
        "题面出现高收益、无合同、催促转账占名额等高风险信号，但未出现明确硬风险行为（如向身份不一致陌生账户付款、索要验证码、提前收费等）",
        "缺乏可核验的正规证据，缺失关键合规信息，无法判定为正常或诈骗，需补充事实"
      ],
      [
        "无硬风险行为，但存在高收益承诺和提前转钱的弱信号组合，风险高",
        "无可靠正常证据，缺失合同和牌照等关键事实，会改变结论，可通过追问补足"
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
