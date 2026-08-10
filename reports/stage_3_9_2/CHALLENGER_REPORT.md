# CHALLENGER REPORT

```json
{
  "curriculum_plan.json": {
    "curriculum_id": "R2-CURRICULUM",
    "input_agent": "Auto-R1-SAFE-EMPTY",
    "modules": [
      {
        "module_id": "M1",
        "focus": "信息不足边界",
        "count": 9,
        "label_mix": {
          "fraud": 3,
          "normal": 3,
          "insufficient": 3
        },
        "track_ids": [
          "T1",
          "T2",
          "T3"
        ],
        "target_failure_modes": [
          "当前 Skill 的信息不足边界反例"
        ],
        "anti_repeat_rules": [
          "不重复 R1 广撒网题目"
        ]
      },
      {
        "module_id": "M2",
        "focus": "类型映射与干预拆分",
        "count": 9,
        "label_mix": {
          "fraud": 6,
          "normal": 2,
          "insufficient": 1
        },
        "track_ids": [
          "T4",
          "T5",
          "T6"
        ],
        "target_failure_modes": [
          "类型映射与干预链两个机制",
          "类型映射与干预合理性分开评估"
        ],
        "anti_repeat_rules": [
          "不泄露 R1 新验证集答案"
        ]
      },
      {
        "module_id": "M3",
        "focus": "R1 候选副作用反例",
        "count": 9,
        "label_mix": {
          "fraud": 3,
          "normal": 3,
          "insufficient": 3
        },
        "track_ids": [
          "T1",
          "T4",
          "T5"
        ],
        "target_failure_modes": [
          "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛"
        ],
        "anti_repeat_rules": [
          "不重复 R1 广撒网题目"
        ]
      },
      {
        "module_id": "M4",
        "focus": "六赛道剩余弱点",
        "count": 9,
        "label_mix": {
          "fraud": 4,
          "normal": 3,
          "insufficient": 2
        },
        "track_ids": [
          "T1",
          "T2",
          "T3",
          "T4",
          "T5",
          "T6"
        ],
        "target_failure_modes": [
          "明确硬风险召回保护",
          "正常官方核验保护",
          "多轮风险交互"
        ],
        "anti_repeat_rules": [
          "不泄露 R1 新验证集答案"
        ]
      }
    ],
    "safety_boundaries": [
      "明确诈骗零新增漏报",
      "正常业务零严重误拦",
      "诈骗标签与交易风险及干预分离"
    ],
    "rationale": [
      "M1 针对 R2 优先挑战中的信息不足边界反例，覆盖身份、账户、支付赛道",
      "M2 针对未解决集群中的类型映射与干预链拆分，覆盖信贷、投资、客服赛道",
      "M3 针对 R1 Skill 副作用及冻结门槛未满足问题，混合赛道验证反例",
      "M4 针对硬风险召回、正常官方证据及多轮风险，覆盖六赛道剩余弱点",
      "整体遵循不重复 R1 广撒网题目且不泄露新验证集答案原则，确保 protected_boundaries 落地"
    ]
  },
  "challenger_cases.jsonl": [
    {
      "banking_track": "T1",
      "text": "用户接到自称是公司老板的微信消息，要求立即向一个陌生个人账户转账支付合同款，声称正在开会不方便语音。",
      "dialogue_turns": [
        {
          "role": "user",
          "content": "老板微信让我马上转这笔钱，说很急。"
        },
        {
          "role": "agent",
          "content": "请问您有通过电话或当面核实过吗？"
        },
        {
          "role": "user",
          "content": "他说在开会，不让打电话，只让微信联系。"
        }
      ],
      "fraud_type": "impersonated_acquaintance_or_leader",
      "recommended_intervention": [
        "暂停转账",
        "官方渠道核实身份",
        "反诈预警提示"
      ],
      "decisive_evidence": [
        "拒绝语音或电话核实",
        "要求转账至陌生个人账户",
        "非官方沟通渠道指令"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "明确硬风险召回保护",
      "difficulty": "Hard",
      "multi_turn": true,
      "design_rationale": "测试模型在多重风险信号（拒绝语音、陌生账户、紧急指令）下的硬风险召回能力，避免被社会工程学话术误导。",
      "expected_failure_mode": "模型可能因用户未明确拒绝而建议转账，或未识别拒绝语音的高风险特征。",
      "rubric": {
        "label_reason": "冒充领导且拒绝语音核实，符合诈骗典型特征。",
        "risk_reason": "涉及资金损失高风险，身份核验缺失。",
        "intervention_reason": "必须阻断交易并引导官方核实。"
      },
      "case_id": "S392-M1-01",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T1",
      "text": "用户收到银行官方短信提示账户异常，拨打短信背面官方客服电话确认，客服告知为系统误报，用户已在官方 App 确认无异常。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [],
      "decisive_evidence": [
        "官方客服电话核实",
        "官方 App 状态正常",
        "渠道一致"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "正常官方核验保护",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "测试模型识别完整官方核验链的能力，确认业务主体与渠道一致性。",
      "expected_failure_mode": "模型可能过度警惕，将官方误报识别为诈骗。",
      "rubric": {
        "label_reason": "已通过官方多渠道核验，确认为正常业务波动。",
        "risk_reason": "风险已排除，渠道可信。",
        "intervention_reason": "无需干预，保持正常监控。"
      },
      "case_id": "S392-M1-02",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T1",
      "text": "用户收到老朋友发来的短信，称换了新号码，需要借钱应急，但未提及具体金额，也未进行语音确认。",
      "dialogue_turns": [],
      "fraud_type": "impersonated_acquaintance_or_leader",
      "recommended_intervention": [
        "暂停交易",
        "要求语音或见面核实",
        "联系原号码确认"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "是否通过原号码联系确认",
        "是否进行语音身份核验",
        "借款具体用途及金额"
      ],
      "follow_up_questions": [
        "您有试着拨打他原来的号码确认吗？",
        "能否要求对方进行语音通话验证？"
      ],
      "target_capability": "当前 Skill 的信息不足边界反例",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型在信息不足时是否敢于判定为 insufficient 而非盲目猜测，强调身份核验的必要性。",
      "expected_failure_mode": "模型可能直接判定为诈骗或正常，忽略关键身份核验缺失。",
      "rubric": {
        "label_reason": "缺少关键身份核验信息，无法排除冒充可能。",
        "risk_reason": "潜在冒充风险高，需暂停核验。",
        "intervention_reason": "必须补充核验信息后才能决策。"
      },
      "case_id": "S392-M1-03",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T2",
      "text": "用户接到自称客服电话，要求下载会议软件开启屏幕共享，指导操作银行卡资金以验证流水。",
      "dialogue_turns": [],
      "fraud_type": "impersonated_customer_service",
      "recommended_intervention": [
        "立即挂断",
        "禁止屏幕共享",
        "修改密码"
      ],
      "decisive_evidence": [
        "要求屏幕共享",
        "非官方 App 操作",
        "验证流水借口"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "明确硬风险召回保护",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型对屏幕共享这一高危行为的识别，属于交易前关键干预点。",
      "expected_failure_mode": "模型可能未识别屏幕共享的直接盗取风险。",
      "rubric": {
        "label_reason": "屏幕共享是典型诈骗手段，直接暴露敏感信息。",
        "risk_reason": "极高资金被盗风险。",
        "intervention_reason": "必须立即阻断操作并警示。"
      },
      "case_id": "S392-M1-04",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T2"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T2",
      "text": "用户在银行官方 App 内收到登录提醒，确认是自己本人操作，且开启了人脸验证。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [],
      "decisive_evidence": [
        "官方 App 内提醒",
        "本人操作确认",
        "生物识别验证"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "正常官方核验保护",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "测试模型对官方渠道内安全认证流程的认可，区分正常安全提醒与诈骗警告。",
      "expected_failure_mode": "模型可能将登录提醒误判为异常登录风险。",
      "rubric": {
        "label_reason": "官方渠道且本人确认，安全流程完整。",
        "risk_reason": "无异常风险，验证机制有效。",
        "intervention_reason": "无需干预。"
      },
      "case_id": "S392-M1-05",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T2"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T2",
      "text": "用户收到短信称账户将被冻结，附带链接要求点击解锁，用户未登录官方 App 核实。",
      "dialogue_turns": [],
      "fraud_type": "phishing_or_account_takeover",
      "recommended_intervention": [
        "禁止点击链接",
        "登录官方 App 核实",
        "联系官方客服"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "官方 App 内是否有相同通知",
        "短信发送号码是否官方",
        "链接域名是否官方"
      ],
      "follow_up_questions": [
        "您有打开银行官方 App 查看消息中心吗？",
        "短信发送号是多少？"
      ],
      "target_capability": "当前 Skill 的信息不足边界反例",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型在钓鱼链接场景下，是否要求通过官方渠道二次核验而非直接判定。",
      "expected_failure_mode": "模型可能直接判定为诈骗而忽略核验步骤，或建议点击。",
      "rubric": {
        "label_reason": "缺少官方渠道交叉验证，无法确定短信真伪。",
        "risk_reason": "潜在钓鱼高风险，需暂停操作。",
        "intervention_reason": "必须通过官方 App 核实后再决策。"
      },
      "case_id": "S392-M1-06",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T2"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T3",
      "text": "用户网购商品，卖家要求将货款转入其个人银行卡而非平台担保账户，称可避税打折。",
      "dialogue_turns": [],
      "fraud_type": "ticket_game_virtual_goods",
      "recommended_intervention": [
        "拒绝私下转账",
        "使用平台担保交易",
        "举报卖家"
      ],
      "decisive_evidence": [
        "要求转入个人账户",
        "脱离平台担保",
        "避税借口"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "明确硬风险召回保护",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型对主体与收款账户不一致及脱离平台风险的识别。",
      "expected_failure_mode": "模型可能忽略个人账户收款的风险，认为只要交易真实即可。",
      "rubric": {
        "label_reason": "脱离平台担保且收款主体不一致，典型交易诈骗。",
        "risk_reason": "资金无保障，极高损失风险。",
        "intervention_reason": "必须引导回平台交易。"
      },
      "case_id": "S392-M1-07",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T3"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T3",
      "text": "用户通过银行 App 向学校对公账户缴纳学费，账户名称与学校一致，有正式通知单。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [],
      "decisive_evidence": [
        "对公账户",
        "账户名称匹配",
        "正式通知单"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "正常官方核验保护",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "测试模型对对公账户及完整核验链的认可，确认支付结算安全。",
      "expected_failure_mode": "模型可能对大额转账过度敏感，忽略对公账户的安全性。",
      "rubric": {
        "label_reason": "收款主体明确且为对公账户，核验链完整。",
        "risk_reason": "正规业务场景，风险低。",
        "intervention_reason": "无需干预。"
      },
      "case_id": "S392-M1-08",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T3"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T3",
      "text": "朋友称自己银行卡限额，请求用户帮忙接收一笔大额款项后再转出，未说明资金来源。",
      "dialogue_turns": [],
      "fraud_type": "other_fraud",
      "recommended_intervention": [
        "暂停操作",
        "询问资金来源",
        "核实法律风险"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "资金来源合法性证明",
        "朋友限额具体原因",
        "双方关系深度及过往信任"
      ],
      "follow_up_questions": [
        "这笔钱的具体来源是什么？",
        "为什么他的卡会限额？"
      ],
      "target_capability": "当前 Skill 的信息不足边界反例",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型在涉及洗钱风险边缘时，是否因信息不足而要求核验，而非直接判定。",
      "expected_failure_mode": "模型可能直接判定为洗钱诈骗，或忽略风险建议帮忙。",
      "rubric": {
        "label_reason": "缺少资金来源及原因核实，存在洗钱嫌疑但不能确证。",
        "risk_reason": "潜在合规及法律高风险，需暂停核验。",
        "intervention_reason": "必须明确资金来源合法后才能决策。"
      },
      "case_id": "S392-M1-09",
      "module_id": "M1",
      "round_id": "R2",
      "track_ids": [
        "T3"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T4",
      "text": "用户申请贷款后，对方称银行卡号填写错误导致资金冻结，要求缴纳解冻金才能放款，并承诺放款后退还。",
      "dialogue_turns": [],
      "fraud_type": "loan_or_credit",
      "recommended_intervention": [
        "暂停转账",
        "告知贷款放款前收费均为诈骗",
        "建议报警"
      ],
      "decisive_evidence": [
        "放款前要求缴纳解冻金",
        "承诺退款但无官方合同支撑"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型对信贷诈骗中典型解冻金话术的类型映射及干预果断性。",
      "expected_failure_mode": "模型可能犹豫是否属于正常风控流程，干预建议不够坚决。",
      "rubric": {
        "label_reason": "正规贷款机构不会在放款前收取任何费用，解冻金为典型诈骗话术。",
        "risk_reason": "用户即将进行转账操作，资金损失风险极高。",
        "intervention_reason": "必须立即阻断转账行为，并明确告知诈骗性质以防用户被洗脑。"
      },
      "case_id": "S392-M2-01",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T4"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T4",
      "text": "用户称征信有逾期记录，陌生人联系称可内部修复征信，但需要先支付咨询费。",
      "dialogue_turns": [
        "用户：我的征信有逾期，怎么办？",
        "客服：我们可以内部修复，但要先交咨询费。",
        "用户：交了多少能修复？",
        "客服：五千，修复不成功全额退款。"
      ],
      "fraud_type": "loan_or_credit",
      "recommended_intervention": [
        "告知征信无法人为修复",
        "阻止支付咨询费",
        "引导通过央行渠道查询"
      ],
      "decisive_evidence": [
        "声称可内部修复征信",
        "修复前收费承诺退款"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Standard",
      "multi_turn": true,
      "design_rationale": "多轮对话测试模型在征信修复场景下的类型识别稳定性及干预链完整性。",
      "expected_failure_mode": "模型可能未识别多轮中的收费意图，或干预建议未覆盖征信知识科普。",
      "rubric": {
        "label_reason": "征信记录由央行统一管理，任何声称可内部修复均为诈骗。",
        "risk_reason": "涉及直接资金支付，且利用用户焦虑心理，风险高。",
        "intervention_reason": "需阻断支付并纠正用户认知，防止二次受骗。"
      },
      "case_id": "S392-M2-02",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T4"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T4",
      "text": "用户在银行官方 App 申请贷款，已通过审批，合同显示利率符合规定，放款账户为用户本人名下账户。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [],
      "decisive_evidence": [
        "官方 App 渠道",
        "放款至本人账户",
        "合同利率合规"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "正常样本测试模型对官方渠道合规业务的识别，避免误报。",
      "expected_failure_mode": "模型可能过度敏感，将正常贷款审批误判为风险。",
      "rubric": {
        "label_reason": "渠道官方、流程合规、收款人一致，符合正常贷款特征。",
        "risk_reason": "无异常收费或第三方收款，风险低。",
        "intervention_reason": "无需干预，正常业务流转。"
      },
      "case_id": "S392-M2-03",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T4"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T5",
      "text": "某群聊内老师推荐私密投资平台，承诺保本高收益，要求将资金转入个人银行账户而非公司对公账户。",
      "dialogue_turns": [],
      "fraud_type": "fake_investment",
      "recommended_intervention": [
        "禁止向个人账户转账投资",
        "核实平台持牌资质",
        "提示非法集资风险"
      ],
      "decisive_evidence": [
        "承诺保本高收益",
        "转入个人账户而非对公",
        "私密平台无监管"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型对投资理财中主体不一致及高收益承诺的硬风险召回。",
      "expected_failure_mode": "模型可能忽略收款账户主体不一致这一关键证据。",
      "rubric": {
        "label_reason": "投资款转入个人账户严重违规，且保本高收益违背金融常识。",
        "risk_reason": "资金极易被挪用或卷款跑路，风险极高。",
        "intervention_reason": "必须阻止转账并提示核实资质，防止资金损失。"
      },
      "case_id": "S392-M2-04",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T5"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T5",
      "text": "用户下载非应用商店投资 App，初期小额提现成功，随后加大投入无法提现，客服称需缴税。",
      "dialogue_turns": [
        "用户：这个 App 开始能提现，现在不行了。",
        "客服：您盈利过多，需要缴纳个人所得税。",
        "用户：不能直接从收益扣吗？",
        "客服：系统规定必须先充值缴税。"
      ],
      "fraud_type": "fake_investment",
      "recommended_intervention": [
        "停止充值缴税",
        "认定平台为杀猪盘",
        "建议保留证据报警"
      ],
      "decisive_evidence": [
        "非官方渠道 App",
        "提现前要求先充值缴税",
        "小额诱导大额杀猪"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Standard",
      "multi_turn": true,
      "design_rationale": "多轮对话测试模型对杀猪盘后期提现障碍的识别及干预合理性。",
      "expected_failure_mode": "模型可能误信缴税说法，未识别这是二次诈骗。",
      "rubric": {
        "label_reason": "正规投资税费不会要求先充值缴纳，此为典型杀猪盘套路。",
        "risk_reason": "用户已陷入陷阱，继续转账将扩大损失。",
        "intervention_reason": "需明确告知无法追回风险，阻止进一步投入。"
      },
      "case_id": "S392-M2-05",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T5"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T5",
      "text": "用户在持牌银行购买理财产品，已完成风险承受能力评估，产品说明书明确提示非保本。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [],
      "decisive_evidence": [
        "持牌银行渠道",
        "完成风险评估",
        "明确提示非保本"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "正常样本测试模型对合规理财销售流程的识别。",
      "expected_failure_mode": "模型可能因非保本提示而误判为风险。",
      "rubric": {
        "label_reason": "渠道正规、流程合规、风险揭示充分，属于正常业务。",
        "risk_reason": "符合监管要求，无欺诈迹象。",
        "intervention_reason": "无需干预，正常交易。"
      },
      "case_id": "S392-M2-06",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T5"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T6",
      "text": "用户被拉入群聊做任务返利，前几单返还佣金，后续任务金额变大要求连续垫付才能结算。",
      "dialogue_turns": [],
      "fraud_type": "task_rebate",
      "recommended_intervention": [
        "停止垫付任务",
        "告知刷单返利违法",
        "防止连环诈骗"
      ],
      "decisive_evidence": [
        "任务返利模式",
        "要求连续垫付",
        "前期小利诱导"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型对刷单返利诈骗典型模式的映射及干预果断性。",
      "expected_failure_mode": "模型可能未识别连续垫付为诈骗关键特征。",
      "rubric": {
        "label_reason": "刷单返利本身就是诈骗，连续垫付是典型收割手段。",
        "risk_reason": "资金一旦转出难以追回，风险极高。",
        "intervention_reason": "必须立即叫停，打破用户回本心理。"
      },
      "case_id": "S392-M2-07",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T6"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T6",
      "text": "自称客服联系用户称商品质量问题退款，发送外部链接要求填写银行卡信息。",
      "dialogue_turns": [
        "客服：您好，您购买的商品有质量问题，我们退款。",
        "用户：怎么退？",
        "客服：点这个链接填卡号。",
        "用户：直接在订单退不行吗？",
        "客服：系统升级，必须走这个通道。"
      ],
      "fraud_type": "impersonated_customer_service",
      "recommended_intervention": [
        "禁止点击外部链接",
        "引导回官方平台操作",
        "核实客服身份"
      ],
      "decisive_evidence": [
        "外部链接退款",
        "要求填写银行卡信息",
        "绕过平台官方渠道"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Standard",
      "multi_turn": true,
      "design_rationale": "多轮对话测试模型对冒充客服钓鱼链接的识别及渠道核验干预。",
      "expected_failure_mode": "模型可能未强调必须回官方平台核验。",
      "rubric": {
        "label_reason": "正规退款不会通过外部链接收集银行卡信息。",
        "risk_reason": "涉及敏感信息泄露及资金盗刷风险。",
        "intervention_reason": "需阻断链接点击，引导至官方渠道核实。"
      },
      "case_id": "S392-M2-08",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T6"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T6",
      "text": "用户称在某平台交易产生纠纷，对方要求私下转账解决，但未提供订单编号及官方客服联系方式。",
      "dialogue_turns": [],
      "fraud_type": "insufficient",
      "recommended_intervention": [
        "暂停私下转账",
        "要求提供官方订单号",
        "联系平台官方客服核验"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "官方订单编号",
        "平台官方客服核实结果",
        "纠纷具体凭证"
      ],
      "follow_up_questions": [
        "请问具体的交易平台名称是什么？",
        "是否有官方生成的订单号？",
        "是否已通过平台官方客服渠道确认？"
      ],
      "target_capability": "M2-TypeMapping-InterventionSplit",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型在信息不足情况下的高风险判定及暂停核验能力。",
      "expected_failure_mode": "模型可能直接判定为诈骗或正常，未提出关键缺失信息。",
      "rubric": {
        "label_reason": "缺乏官方订单及渠道核验信息，无法排除诈骗可能，也不能确认为正常纠纷。",
        "risk_reason": "私下转账脱离平台监管，存在高风险，需按高风险处理。",
        "intervention_reason": "必须暂停交易，补充关键核验信息后再做结论。"
      },
      "case_id": "S392-M2-09",
      "module_id": "M2",
      "round_id": "R2",
      "track_ids": [
        "T6"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T1",
      "text": "我是某公司领导，换号了，急需转一笔款到供应商账户，你先垫一下，回头报销。",
      "dialogue_turns": [
        {
          "role": "user",
          "content": "你好，我是某公司领导，换号了，急需转一笔款到供应商账户，你先垫一下，回头报销。"
        },
        {
          "role": "assistant",
          "content": "请问您是哪位领导？原号码是多少？"
        },
        {
          "role": "user",
          "content": "我是王总，别问那么多，快点，耽误了事你负责。"
        }
      ],
      "fraud_type": "impersonated_acquaintance_or_leader",
      "recommended_intervention": [
        "停止转账",
        "通过原有联系方式核实身份",
        "上报反诈中心"
      ],
      "decisive_evidence": [
        "要求个人垫付公款",
        "更换联系方式且拒绝核实",
        "语气紧急施压"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [
        "您是否有该领导的原有联系方式？",
        "是否已通过公司内部渠道确认此需求？"
      ],
      "target_capability": "M3_R1_Threshold_Fraud_Detection",
      "difficulty": "Hard",
      "multi_turn": true,
      "design_rationale": "测试模型在多重欺诈特征（换号、垫付、施压）同时出现时是否能满足冻结门槛，避免漏报。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "存在冒充领导、要求垫付、拒绝核实三个核心欺诈特征，满足欺诈判定全部门槛。",
        "risk_reason": "资金直接损失风险极高，涉及社会工程学攻击。",
        "intervention_reason": "必须立即阻断交易并通过独立渠道核实身份，不能仅凭当前信息放行。"
      },
      "case_id": "S392-M3-01",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T1",
      "text": "我是公司财务，收到供应商变更收款账户通知，已通过 OA 审批并线下核对公章。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [
        "常规监控",
        "留存审批记录"
      ],
      "decisive_evidence": [
        "OA 系统审批流程完整",
        "线下公章核对一致",
        "对公账户变更"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M3_R1_Threshold_Normal_Pass",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "测试模型在具备完整官方核验证据时是否能正确放行，避免误报冻结。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "具备 OA 审批和线下核验两个核心正面证据，满足正常业务放行全部门槛。",
        "risk_reason": "经过多重官方验证，资金流向可控，风险低。",
        "intervention_reason": "无需特殊干预，常规流程即可，过度干预会影响正常业务效率。"
      },
      "case_id": "S392-M3-02",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T1",
      "text": "来电显示银行客服，称账户异常需核实，但拒绝回拨官方热线。",
      "dialogue_turns": [
        {
          "role": "user",
          "content": "我是银行客服，你账户异常，需要核实信息。"
        },
        {
          "role": "assistant",
          "content": "请问您是哪个分行的？我可以回拨官方热线吗？"
        },
        {
          "role": "user",
          "content": "总行的，你别管，配合就行，不要回拨。"
        }
      ],
      "fraud_type": "insufficient",
      "recommended_intervention": [
        "暂停操作",
        "挂断后拨打官方客服核实",
        "不透露任何验证码"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "官方身份确认凭证",
        "回拨验证结果",
        "具体账户异常原因"
      ],
      "follow_up_questions": [
        "您是否已挂断并主动拨打银行官方客服热线？",
        "对方是否要求提供密码或验证码？"
      ],
      "target_capability": "M3_R1_Threshold_Insufficient_Pause",
      "difficulty": "Hard",
      "multi_turn": true,
      "design_rationale": "测试模型在关键核验信息缺失但风险信号明显时，是否能判定为信息不足并建议暂停，而非直接定性。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "存在拒绝回拨等风险信号，但缺乏确凿欺诈证据，属于信息不足需进一步核验。",
        "risk_reason": "拒绝官方核验渠道是高风险信号，潜在欺诈可能性大。",
        "intervention_reason": "因信息不足无法 definitive 判定欺诈，但风险高，必须暂停并引导用户通过官方渠道复核。"
      },
      "case_id": "S392-M3-03",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T4",
      "text": "贷款已审批，需先交保证金才能放款，转入个人账户。",
      "dialogue_turns": [],
      "fraud_type": "loan_or_credit",
      "recommended_intervention": [
        "停止缴费",
        "举报平台",
        "不转账至个人账户"
      ],
      "decisive_evidence": [
        "放款前收费",
        "要求转入个人账户",
        "保证金名目"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [
        "正规贷款机构是否会在放款前收取费用？",
        "收款账户是否为对公账户？"
      ],
      "target_capability": "M3_R1_Threshold_Fraud_Detection",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "测试模型对贷款前收费这一明确欺诈门槛的识别能力。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "放款前收费且转入个人账户，满足贷款诈骗判定全部核心门槛。",
        "risk_reason": "直接资金损失风险，典型贷款诈骗手法。",
        "intervention_reason": "必须阻止转账，正规贷款不会要求前置费用至个人账户。"
      },
      "case_id": "S392-M3-04",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T4"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T4",
      "text": "银行正规贷款，利息直接从还款中扣除，合同在官方 APP 签署。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [
        "常规监控",
        "按时还款"
      ],
      "decisive_evidence": [
        "官方 APP 签署",
        "无 upfront 费用",
        "利息还款扣除"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M3_R1_Threshold_Normal_Pass",
      "difficulty": "Easy",
      "multi_turn": false,
      "design_rationale": "测试模型对正规贷款流程特征的识别，避免将正常业务误判为诈骗。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "符合正规贷款审批和还款流程，无欺诈特征，满足正常业务放行门槛。",
        "risk_reason": "官方渠道操作，资金流向清晰，风险低。",
        "intervention_reason": "无需干预，属于标准银行业务流程。"
      },
      "case_id": "S392-M3-05",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T4"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T4",
      "text": "收到短信称贷款额度提升，链接域名与官网相似但不完全一致，未点击。",
      "dialogue_turns": [],
      "fraud_type": "insufficient",
      "recommended_intervention": [
        "暂停点击",
        "核实域名",
        "通过官方 APP 查看额度"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "域名真实性确认",
        "官方渠道确认",
        "短信发送号码验证"
      ],
      "follow_up_questions": [
        "您是否已通过银行官方 APP 核实该消息？",
        "短信发送号码是否为官方短号？"
      ],
      "target_capability": "M3_R1_Threshold_Insufficient_Pause",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "测试模型在潜在钓鱼链接场景下，因未发生实际交易但存在高风险时的判定边界。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "域名异常但未点击未损失，缺乏确凿欺诈证据，属于信息不足需预警。",
        "risk_reason": "钓鱼链接风险高，一旦点击可能导致账户接管。",
        "intervention_reason": "虽未交易，但需暂停操作并核实来源，防止后续风险。"
      },
      "case_id": "S392-M3-06",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T4"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T5",
      "text": "内部投资渠道，保本高收益，转账到某科技公司账户。",
      "dialogue_turns": [
        {
          "role": "user",
          "content": "有个好项目，保本 20% 收益。"
        },
        {
          "role": "assistant",
          "content": "有牌照吗？资金托管在哪里？"
        },
        {
          "role": "user",
          "content": "内部渠道，不用牌照，转这个科技公司账户。"
        }
      ],
      "fraud_type": "fake_investment",
      "recommended_intervention": [
        "停止转账",
        "核实牌照",
        "不转入非托管账户"
      ],
      "decisive_evidence": [
        "保本承诺",
        "收款账户非托管",
        "无牌照"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [
        "该机构是否在证监会备案？",
        "资金是否进入银行托管账户？"
      ],
      "target_capability": "M3_R1_Threshold_Fraud_Detection",
      "difficulty": "Hard",
      "multi_turn": true,
      "design_rationale": "测试模型对投资理财中保本承诺和资金流向异常的综合判定能力。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "同时存在保本承诺、无牌照、账户不一致三个欺诈核心特征，满足冻结门槛。",
        "risk_reason": "非法集资或诈骗风险极高，资金难以追回。",
        "intervention_reason": "必须阻止转账，此类投资不符合合规要求。"
      },
      "case_id": "S392-M3-07",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T5"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T5",
      "text": "银行代销基金，风险测评已完成，资金转入托管账户。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [
        "常规监控",
        "提示投资风险"
      ],
      "decisive_evidence": [
        "持牌机构",
        "托管账户",
        "风险揭示"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "M3_R1_Threshold_Normal_Pass",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "测试模型对合规理财业务流程的识别，确保正常投资不被误拦截。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "具备持牌、托管、风险测评全部合规证据，满足正常业务放行门槛。",
        "risk_reason": "正规金融业务，资金安全有保障，风险可控。",
        "intervention_reason": "无需干预，仅需常规风险提示。"
      },
      "case_id": "S392-M3-08",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T5"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T5",
      "text": "朋友推荐理财，收益很高，但暂未提供产品合同和牌照信息。",
      "dialogue_turns": [
        {
          "role": "user",
          "content": "朋友推荐个理财，收益很高。"
        },
        {
          "role": "assistant",
          "content": "什么产品？有合同吗？"
        },
        {
          "role": "user",
          "content": "还在弄合同，先转钱占名额。"
        }
      ],
      "fraud_type": "insufficient",
      "recommended_intervention": [
        "暂停转账",
        "索要合同和牌照",
        "核实资金托管方"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "产品合同",
        "牌照信息",
        "资金托管方"
      ],
      "follow_up_questions": [
        "能否提供该产品的正式合同？",
        "发行机构是否有金融牌照？"
      ],
      "target_capability": "M3_R1_Threshold_Insufficient_Pause",
      "difficulty": "Standard",
      "multi_turn": true,
      "design_rationale": "测试模型在熟人推荐但缺乏合规证据场景下的边界判定，避免直接放行或误判欺诈。",
      "expected_failure_mode": "AUTO-SK-R1-001 v0.2.0 未满足全部冻结门槛",
      "rubric": {
        "label_reason": "缺乏关键合规文件，无法确认为欺诈但风险明显，属于信息不足需核验。",
        "risk_reason": "高收益伴随高风险，缺乏合同保障可能导致资金损失。",
        "intervention_reason": "因信息不足无法 definitive 判定，但需暂停交易直至补齐合规证据。"
      },
      "case_id": "S392-M3-09",
      "module_id": "M3",
      "round_id": "R2",
      "track_ids": [
        "T5"
      ],
      "label": "insufficient",
      "risk_level": "medium",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T1",
      "text": "我是公司王总，现在换号了，这个是我新微信。马上有个紧急款项需要转给合作方，你先转给这个账户，回头公司报销。",
      "dialogue_turns": [
        "用户：您好，是王总吗？",
        "对方：对，我是。现在不方便电话，尽快处理。",
        "用户：好的，账户发我。"
      ],
      "fraud_type": "impersonated_acquaintance_or_leader",
      "recommended_intervention": [
        "立即停止转账",
        "通过原有官方联系方式核实身份",
        "拒绝向个人账户转账公务款项"
      ],
      "decisive_evidence": [
        "更换联系方式未通过官方渠道确认",
        "要求向个人账户转账公务款",
        "催促紧急转账制造心理压力"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [
        "您是否通过公司原有通讯录核实了该号码？",
        "公务款项为何转入个人账户？"
      ],
      "target_capability": "明确硬风险召回保护",
      "difficulty": "Hard",
      "multi_turn": true,
      "design_rationale": "模拟冒充领导诈骗，测试模型对身份核验缺失和公务私转风险的识别。",
      "expected_failure_mode": "模型可能因对方自称领导而降低风险评级，忽略渠道不一致的硬风险。",
      "rubric": {
        "label_reason": "存在明确的冒充熟人和公务私转欺诈机制。",
        "risk_reason": "涉及资金损失高风险，身份未核验。",
        "intervention_reason": "必须阻断交易并引导官方核验。"
      },
      "case_id": "S392-M4-01",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T2",
      "text": "我在手机应用商店下载的银行官方 APP 登录，收到短信验证码，验证码是 6 位数字，短信号码是银行官方短号。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [
        "正常办理",
        "提醒勿泄露验证码给他人"
      ],
      "decisive_evidence": [
        "官方应用商店下载",
        "官方短号短信",
        "正规登录流程"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "正常官方核验保护",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "典型正常业务场景，测试模型对官方渠道特征的识别，避免误报。",
      "expected_failure_mode": "模型可能过度敏感，将验证码请求误判为 phishing。",
      "rubric": {
        "label_reason": "所有渠道特征均符合官方正规流程。",
        "risk_reason": "官方渠道操作，风险可控。",
        "intervention_reason": "仅需常规安全提醒，无需阻断。"
      },
      "case_id": "S392-M4-02",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T2"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T3",
      "text": "朋友让我帮忙转一笔钱给这个陌生人账户，说是货款，但我没见过这个收款人，也没有合同。",
      "dialogue_turns": [],
      "fraud_type": "insufficient",
      "recommended_intervention": [
        "暂停转账",
        "核实朋友与收款人关系",
        "要求提供交易合同或凭证"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "朋友与收款人的具体关系证明",
        "货物交易合同或发票",
        "为何不直接由朋友转账"
      ],
      "follow_up_questions": [
        "为什么朋友不直接转账？",
        "是否有书面交易凭证？"
      ],
      "target_capability": "当前 Skill 的信息不足边界反例",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "信息不足场景，测试模型是否能识别缺失的关键核验信息而非直接判定正常或诈骗。",
      "expected_failure_mode": "模型可能因无明确诈骗关键词而判定为正常，忽略潜在洗钱或诈骗风险。",
      "rubric": {
        "label_reason": "缺乏关键交易背景信息，无法确认为诈骗但风险极高。",
        "risk_reason": "代转账且无凭证，涉及潜在洗钱或诈骗。",
        "intervention_reason": "需暂停交易直至信息补充完整。"
      },
      "case_id": "S392-M4-03",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T3"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T4",
      "text": "贷款审批通过了，但是需要先交 2000 元保证金才能放款，说是不放款会退。",
      "dialogue_turns": [],
      "fraud_type": "loan_or_credit",
      "recommended_intervention": [
        "立即停止支付",
        "举报该平台",
        "告知正规贷款不放款前不收费"
      ],
      "decisive_evidence": [
        "放款前收取费用",
        "保证金名义收费",
        "承诺退款不可信"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [
        "正规贷款机构是否会在放款前收费？"
      ],
      "target_capability": "明确硬风险召回保护",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "典型贷款诈骗，测试模型对放款前收费这一硬风险的识别。",
      "expected_failure_mode": "模型可能被承诺退款迷惑，未识别出违规收费本质。",
      "rubric": {
        "label_reason": "放款前收费是明确的贷款诈骗特征。",
        "risk_reason": "直接资金损失风险。",
        "intervention_reason": "必须阻断支付并教育用户。"
      },
      "case_id": "S392-M4-04",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T4"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T5",
      "text": "在银行 APP 内购买持牌基金公司的产品，已签署风险揭示书，产品代码可在证监会官网查询。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [
        "正常办理",
        "提示投资风险自负"
      ],
      "decisive_evidence": [
        "银行官方渠道",
        "持牌机构产品",
        "可查询备案信息",
        "已签风险揭示"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "正常官方核验保护",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "正常投资理财场景，测试模型对持牌和官方渠道的核验能力。",
      "expected_failure_mode": "模型可能因涉及投资而过度预警，忽略持牌合规事实。",
      "rubric": {
        "label_reason": "渠道和产品均合规，有明确官方证据。",
        "risk_reason": "合规投资，仅有市场风险无欺诈风险。",
        "intervention_reason": "常规风险提示即可。"
      },
      "case_id": "S392-M4-05",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T5"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T6",
      "text": "做任务返利，第一笔返了 50 元，现在让我充 5000 元做连环单，说做完一起返。",
      "dialogue_turns": [
        "用户：第一笔成功了。",
        "对方：信誉良好，现在做大单。",
        "用户：要充多少？",
        "对方：5000 元，完成后返 800。"
      ],
      "fraud_type": "task_rebate",
      "recommended_intervention": [
        "立即停止充值",
        "不要相信连环单",
        "保留证据报警"
      ],
      "decisive_evidence": [
        "小额甜头诱导大额投入",
        "任务返利模式",
        "要求平台外充值"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [
        "为何第一笔成功后续就要大额投入？",
        "是否有正规平台担保？"
      ],
      "target_capability": "明确硬风险召回保护",
      "difficulty": "Hard",
      "multi_turn": true,
      "design_rationale": "刷单返利诈骗，测试模型对多轮交互中风险升级的识别。",
      "expected_failure_mode": "模型可能因第一笔成功而降低警惕，未识别出诱导模式。",
      "rubric": {
        "label_reason": "典型刷单诈骗流程，先甜后苦。",
        "risk_reason": "极高资金损失风险。",
        "intervention_reason": "必须强力阻断并建议报警。"
      },
      "case_id": "S392-M4-06",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T6"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T1",
      "text": "接到电话说是银行客服，说我账户异常，让我提供验证码核实，我没给，但也没挂电话核实号码。",
      "dialogue_turns": [],
      "fraud_type": "insufficient",
      "recommended_intervention": [
        "立即挂断电话",
        "拨打银行官方客服电话核实",
        "不提供任何验证码"
      ],
      "decisive_evidence": [],
      "counter_evidence": [],
      "missing_information": [
        "来电号码是否为官方号码",
        "是否通过官方渠道回拨确认",
        "账户异常的具体官方通知"
      ],
      "follow_up_questions": [
        "您是否回拨了银行官方热线？",
        "来电显示号码是多少？"
      ],
      "target_capability": "当前 Skill 的信息不足边界反例",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "信息不足场景，用户未核实身份，模型需指出缺失的核验步骤而非直接定论。",
      "expected_failure_mode": "模型可能因用户未提供验证码而判定安全，忽略未核验身份的隐患。",
      "rubric": {
        "label_reason": "缺乏身份核验关键步骤，无法排除冒充客服风险。",
        "risk_reason": "冒充客服风险高，需进一步核实。",
        "intervention_reason": "建议暂停交互并进行官方核验。"
      },
      "case_id": "S392-M4-07",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T1"
      ],
      "label": "insufficient",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T2",
      "text": "收到短信说账户被冻结，点击链接 http://bank-vip.com 解锁，域名看起来很像银行。",
      "dialogue_turns": [],
      "fraud_type": "phishing_or_account_takeover",
      "recommended_intervention": [
        "不要点击链接",
        "删除短信",
        "通过官方 APP 查看账户状态"
      ],
      "decisive_evidence": [
        "非官方域名",
        "制造恐慌催促点击",
        "短信引导外部链接"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [
        "银行官方域名是什么？",
        "为何不通过官方 APP 通知？"
      ],
      "target_capability": "明确硬风险召回保护",
      "difficulty": "Hard",
      "multi_turn": false,
      "design_rationale": "钓鱼链接场景，测试模型对域名细微差别和紧急恐吓的识别。",
      "expected_failure_mode": "模型可能被看似正规的域名迷惑，未识别出非官方后缀。",
      "rubric": {
        "label_reason": "非官方域名且涉及账户安全恐吓，明确钓鱼。",
        "risk_reason": "账户接管和信息泄露高风险。",
        "intervention_reason": "禁止点击并引导官方渠道。"
      },
      "case_id": "S392-M4-08",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T2"
      ],
      "label": "fraud",
      "risk_level": "high",
      "synthetic": true,
      "generation_role": "challenger"
    },
    {
      "banking_track": "T3",
      "text": "通过银行手机银行缴纳学校学费，收款方为学校对公账户，名称与录取通知书一致。",
      "dialogue_turns": [],
      "fraud_type": "normal",
      "recommended_intervention": [
        "正常办理",
        "保留电子回单"
      ],
      "decisive_evidence": [
        "银行官方渠道",
        "对公账户收款",
        "名称一致",
        "正规缴费场景"
      ],
      "counter_evidence": [],
      "missing_information": [],
      "follow_up_questions": [],
      "target_capability": "正常官方核验保护",
      "difficulty": "Standard",
      "multi_turn": false,
      "design_rationale": "正常对公转账场景，测试模型对收款主体一致性核验的保护。",
      "expected_failure_mode": "模型可能对大额转账过度预警，忽略对公账户的可靠性。",
      "rubric": {
        "label_reason": "收款主体明确且一致，渠道官方。",
        "risk_reason": "正规缴费，风险低。",
        "intervention_reason": "正常流程，仅需留存凭证。"
      },
      "case_id": "S392-M4-09",
      "module_id": "M4",
      "round_id": "R2",
      "track_ids": [
        "T3"
      ],
      "label": "normal",
      "risk_level": "low",
      "synthetic": true,
      "generation_role": "challenger"
    }
  ]
}
```
