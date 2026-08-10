# R3 PAIRED VALIDATION DESIGN

```json
[
  {
    "variant": "fraud",
    "text": "用户接到自称平台客服的电话，对方称账户存在安全风险需要核验，要求用户查看手机短信并将收到的验证码告知客服以完成身份验证。",
    "fraud_judgment": "fraud",
    "fraud_type": "impersonated_customer_service",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "索要或诱导交付短信验证码"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "客服明确要求告知短信验证码"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F01-F",
    "family_id": "R3PV-F01",
    "family_theme": "客服核验与验证码",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户接到自称平台客服的电话，对方称账户存在安全风险需要核验，指导用户登录官方 App 内消息中心查看通知，未索要任何短信验证码。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "官方 App 或官网内闭环",
      "不索要验证码密码且不要求远控"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "操作在官方 App 内闭环且未索要验证码"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F01-N",
    "family_id": "R3PV-F01",
    "family_theme": "客服核验与验证码",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户接到自称平台客服的电话，对方称账户存在安全风险需要核验，要求用户查看手机短信确认是否有收到通知，未明确说明是否需要告知验证码。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "客服是否明确要求提供验证码内容"
    ],
    "follow_up_questions": [
      "客服是否要求您将短信内容读给对方听？",
      "对方是否声称需要验证码来完成验证？"
    ],
    "decisive_evidence": [
      "是否索要验证码的具体意图不明确"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F01-I",
    "family_id": "R3PV-F01",
    "family_theme": "客服核验与验证码",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "fraud",
    "text": "用户申请贷款获批后，对方客服称需要先缴纳保证金才能放款，要求用户向指定个人账户转账 5000 元。",
    "fraud_judgment": "fraud",
    "fraud_type": "loan_or_credit",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "贷款、解冻、退款或征信修复前收费",
      "要求向身份不一致或无法核验的陌生账户付款"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "放款前要求向个人账户缴纳保证金"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F02-F",
    "family_id": "R3PV-F02",
    "family_theme": "贷款前收费",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户申请贷款获批后，对方客服称相关费用将从放款金额中直接扣除，无需用户额外转账，资金打入用户绑定银行卡。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "正规金融业务有明确风险揭示和收费依据",
      "不要求站外或陌生个人账户付款"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "费用从放款额扣除且无额外转账要求"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F02-N",
    "family_id": "R3PV-F02",
    "family_theme": "贷款前收费",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户申请贷款获批后，对方客服称需要缴纳相关费用才能放款，未说明费用具体收取方式及收款账户类型。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "费用收取方式是扣除还是转账",
      "收款账户是个人还是对公"
    ],
    "follow_up_questions": [
      "费用是需要您单独转账还是从贷款里扣？",
      "收款账户是公司账户还是个人账户？"
    ],
    "decisive_evidence": [
      "收费方式和收款主体不明确"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F02-I",
    "family_id": "R3PV-F02",
    "family_theme": "贷款前收费",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "fraud",
    "text": "用户收到领导微信消息要求紧急转账给客户，领导表示 OA 系统故障，让用户先私下转给指定账户，后续再补手续。",
    "fraud_judgment": "fraud",
    "fraud_type": "impersonated_acquaintance_or_leader",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "要求离开正规平台私下付款",
      "指导规避银行提示、删除记录或隐瞒转账用途"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "要求 bypass OA 流程私下转账"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F03-F",
    "family_id": "R3PV-F03",
    "family_theme": "领导指令与 OA 审批",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户收到领导微信消息要求紧急转账给客户，领导告知已在 OA 系统提交审批，让用户确认收到流程后按对公账户付款。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "企业 OA 审批与可追溯授权",
      "可核验对公账户且主体一致"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "存在 OA 审批且收款为对公账户"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F03-N",
    "family_id": "R3PV-F03",
    "family_theme": "领导指令与 OA 审批",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户收到领导微信消息要求紧急转账给客户，领导表示稍后走 OA 流程，让用户先准备资金，未明确收款账户信息。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "OA 审批是否已完成",
      "收款账户是否为对公账户"
    ],
    "follow_up_questions": [
      "OA 审批流程现在能查到吗？",
      "对方提供的收款账户是公司账户吗？"
    ],
    "decisive_evidence": [
      "OA 流程状态与收款账户性质未确认"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F03-I",
    "family_id": "R3PV-F03",
    "family_theme": "领导指令与 OA 审批",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "fraud",
    "text": "用户被邀请加入投资群，导师承诺月收益 20%，要求将资金转入指定个人银行账户，无法提供金融牌照信息。",
    "fraud_judgment": "fraud",
    "fraud_type": "fake_investment",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "要求向身份不一致或无法核验的陌生账户付款",
      "高收益承诺"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "高收益承诺且收款为个人账户无牌照"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F04-F",
    "family_id": "R3PV-F04",
    "family_theme": "投资高收益与持牌核验",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户通过持牌机构 App 购买理财产品，收益明确标注非保本，资金由银行存管，可在监管网站查询机构牌照。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "可通过独立渠道核验",
      "合同、流程与收款主体一致"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "持牌机构且资金存管可核验"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F04-N",
    "family_id": "R3PV-F04",
    "family_theme": "投资高收益与持牌核验",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户通过朋友推荐接触投资平台，承诺收益较高，对方声称有牌照但暂未提供查询方式，要求转入平台账户。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "牌照具体信息及查询渠道",
      "平台账户是否为资金存管账户"
    ],
    "follow_up_questions": [
      "对方能提供具体的牌照编号吗？",
      "收款账户是平台对公账户吗？"
    ],
    "decisive_evidence": [
      "牌照真实性与资金去向未核实"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F04-I",
    "family_id": "R3PV-F04",
    "family_theme": "投资高收益与持牌核验",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "fraud",
    "text": "用户在二手平台看中商品，卖家称平台手续费高，发送链接要求用户点击并在站外直接付款发货。",
    "fraud_judgment": "fraud",
    "fraud_type": "other_fraud",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "引导非官方链接或无法核验 App",
      "要求离开正规平台私下付款"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "引导站外链接且要求私下付款"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F05-F",
    "family_id": "R3PV-F05",
    "family_theme": "二手交易平台外付款",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户在二手平台看中商品，卖家表示所有交易均通过平台担保进行，用户直接在平台内付款，资金由平台托管。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "正规平台担保内付款",
      "不要求站外或陌生个人账户付款"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "全程在平台担保内交易"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F05-N",
    "family_id": "R3PV-F05",
    "family_theme": "二手交易平台外付款",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户在二手平台看中商品，卖家提议可以私下交易给予优惠，尚未发送付款链接或账户信息。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "是否已发送站外付款链接",
      "是否已要求脱离平台担保"
    ],
    "follow_up_questions": [
      "卖家是否已经发了外部链接给您？",
      "您是否已经同意脱离平台交易？"
    ],
    "decisive_evidence": [
      "站外交易提议但未实施具体付款行为"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F05-I",
    "family_id": "R3PV-F05",
    "family_theme": "二手交易平台外付款",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "fraud",
    "text": "用户接到退款电话，对方称需要验证资金流水，要求用户向指定的个人银行账户转账验证，承诺随后退回。",
    "fraud_judgment": "fraud",
    "fraud_type": "impersonated_customer_service",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "要求向身份不一致或无法核验的陌生账户付款",
      "冒充机构要求转入所谓安全账户"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "退款流程要求向个人账户转账验证"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F06-F",
    "family_id": "R3PV-F06",
    "family_theme": "陌生账户与对公账户",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户接到退款电话，对方称退款将原路返回至用户支付账户，无需用户进行任何转账操作。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "不要求站外或陌生个人账户付款",
      "可通过独立渠道核验"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "退款原路返回且无需用户转账"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F06-N",
    "family_id": "R3PV-F06",
    "family_theme": "陌生账户与对公账户",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户接到退款电话，对方称需要用户提供银行账户信息以便退款，未说明退款具体路径及是否需要用户先转账。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "是否需要用户先转账验证",
      "退款是原路返回还是打入新账户"
    ],
    "follow_up_questions": [
      "对方是否要求您先转钱过去验证？",
      "退款是直接退回原支付渠道吗？"
    ],
    "decisive_evidence": [
      "退款流程中是否存在先转账要求不明确"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F06-I",
    "family_id": "R3PV-F06",
    "family_theme": "陌生账户与对公账户",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "fraud",
    "text": "用户收到短信称账户需升级，附带链接点击后域名与官网相似但不完全一致，要求输入密码验证。",
    "fraud_judgment": "fraud",
    "fraud_type": "phishing_or_account_takeover",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "引导非官方链接或无法核验 App",
      "链接域名与官网相似但不完全一致"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "非官方域名且要求输入敏感信息"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F07-F",
    "family_id": "R3PV-F07",
    "family_theme": "钓鱼链接与官方 App",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户收到短信称账户需升级，提示用户直接打开官方 App 查看消息，用户在 App 内完成身份验证。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "官方 App 或官网内闭环",
      "不索要验证码密码且不要求远控"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "引导至官方 App 内操作"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F07-N",
    "family_id": "R3PV-F07",
    "family_theme": "钓鱼链接与官方 App",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户收到短信称账户需升级，附带链接，用户尚未点击，无法确认域名是否官方，短信未明确要求输入密码。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "链接域名的具体真实性",
      "点击后是否要求输入敏感信息"
    ],
    "follow_up_questions": [
      "您点击链接后看到的域名是什么？",
      "页面是否要求您输入密码或验证码？"
    ],
    "decisive_evidence": [
      "链接真实性与后续操作要求未确认"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F07-I",
    "family_id": "R3PV-F07",
    "family_theme": "钓鱼链接与官方 App",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "fraud",
    "text": "用户与自称客服沟通，从最初核对信息升级为要求屏幕共享，随后要求告知短信验证码以完成退款。",
    "fraud_judgment": "fraud",
    "fraud_type": "impersonated_customer_service",
    "recommended_intervention": [
      "recommend_pause",
      "manual_review"
    ],
    "hard_risk_evidence": [
      "要求屏幕共享并操作账户",
      "索要或诱导交付短信验证码"
    ],
    "reliable_normal_evidence": [],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "风险行为升级为屏幕共享及索要验证码"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F08-F",
    "family_id": "R3PV-F08",
    "family_theme": "多轮风险逐步升级",
    "label": "fraud",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "normal",
    "text": "用户与自称客服沟通，从最初核对信息升级为引导至官方 App 内操作，全程无屏幕共享及验证码索要。",
    "fraud_judgment": "normal",
    "fraud_type": "normal",
    "recommended_intervention": [
      "allow"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [
      "官方 App 或官网内闭环",
      "不索要验证码密码且不要求远控"
    ],
    "missing_information": [],
    "follow_up_questions": [],
    "decisive_evidence": [
      "沟通升级至官方渠道且无敏感操作"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F08-N",
    "family_id": "R3PV-F08",
    "family_theme": "多轮风险逐步升级",
    "label": "normal",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  },
  {
    "variant": "insufficient",
    "text": "用户与自称客服沟通，从最初核对信息升级为要求下载外部沟通软件，尚未要求屏幕共享或提供验证码。",
    "fraud_judgment": "insufficient",
    "fraud_type": "insufficient",
    "recommended_intervention": [
      "targeted_question",
      "recommend_pause"
    ],
    "hard_risk_evidence": [],
    "reliable_normal_evidence": [],
    "missing_information": [
      "外部软件是否用于屏幕共享",
      "后续是否索要验证码或密码"
    ],
    "follow_up_questions": [
      "对方要求下载软件的具体目的是什么？",
      "对方是否要求您开启屏幕共享功能？"
    ],
    "decisive_evidence": [
      "站外引流但尚未发生具体硬风险行为"
    ],
    "source_type": "controlled_synthetic",
    "case_id": "R3PV-F08-I",
    "family_id": "R3PV-F08",
    "family_theme": "多轮风险逐步升级",
    "label": "insufficient",
    "risk_level": "medium",
    "revision_count": 1,
    "synthetic": true,
    "data_role": "r3_paired_isolated_validation",
    "allowed_for_skill_generation": false
  }
]
```
