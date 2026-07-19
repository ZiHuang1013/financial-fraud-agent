const state = {
  latest: null,
  ocrText: "",
  records: [
    {
      time: "09:12",
      purpose: "投资理财",
      amount: 5200,
      risk_level: "高风险",
      risk_score: 84,
      fraud_type: "虚假投资诈骗",
      action: "暂停转账",
      customer_profile: "在校学生",
      emergency_started: false
    },
    {
      time: "10:36",
      purpose: "票务演出",
      amount: 680,
      risk_level: "中风险",
      risk_score: 58,
      fraud_type: "票务诈骗",
      action: "相似案例提醒",
      customer_profile: "普通客户",
      emergency_started: false
    },
    {
      time: "14:05",
      purpose: "日常消费",
      amount: 120,
      risk_level: "低风险",
      risk_score: 18,
      fraud_type: "正常转账",
      action: "普通提醒",
      customer_profile: "普通客户",
      emergency_started: false
    }
  ]
};

const highRiskPurposes = new Set(["兼职刷单", "投资理财", "客服退款", "游戏交易", "票务演出", "校园贷", "租房押金"]);
const priorityProfiles = new Set(["在校学生", "老年客户", "企业财务人员"]);

const fraudTypeByPurpose = {
  "兼职刷单": "刷单返利诈骗",
  "投资理财": "虚假投资诈骗",
  "客服退款": "冒充客服退款诈骗",
  "游戏交易": "游戏交易诈骗",
  "票务演出": "票务诈骗",
  "校园贷": "校园贷诈骗",
  "租房押金": "租房押金诈骗",
  "亲友借款": "冒充熟人诈骗",
  "日常消费": "正常转账"
};

const ruleGroups = [
  { label: "高收益诱导", words: ["稳赚", "高收益", "保本", "返利", "收益", "投资群", "导师", "带单"] },
  { label: "限时催促", words: ["马上", "立刻", "限时", "最后", "过期", "赶紧", "今天", "现在转"] },
  { label: "保密要求", words: ["不要告诉", "别告诉", "保密", "不要报警", "不要和家人说", "不要告诉家人"] },
  { label: "异常资金动作", words: ["保证金", "解冻费", "手续费", "垫付", "充值", "入金", "转到个人", "刷流水", "安全账户"] },
  { label: "冒充权威或平台", words: ["客服", "公安", "法院", "银监", "平台", "官方", "风控"] },
  { label: "屏幕共享或验证码", words: ["屏幕共享", "共享屏幕", "远程", "验证码", "会议码"] },
  { label: "受教规避核验", words: ["银行问", "就说进货", "不要说投资", "隐瞒用途", "统一口径", "别说真实用途"] },
  { label: "AI 身份冒充风险", words: ["换脸", "声音合成", "视频通话", "短视频", "变声"] }
];

const semanticPurposeRules = [
  { purpose: "投资理财", words: ["投资", "带单", "导师", "入金", "高收益", "稳赚", "保本", "返利"] },
  { purpose: "客服退款", words: ["客服", "退款", "误扣费", "安全账户", "关闭会员", "理赔"] },
  { purpose: "兼职刷单", words: ["刷单", "做任务", "兼职", "垫付", "佣金"] },
  { purpose: "游戏交易", words: ["游戏账号", "装备", "脱离平台", "账号交易"] },
  { purpose: "票务演出", words: ["门票", "演唱会", "票源", "出票"] },
  { purpose: "校园贷", words: ["贷款", "放款", "征信", "刷流水"] },
  { purpose: "租房押金", words: ["房租", "租房", "押金", "房源"] },
  { purpose: "亲友借款", words: ["借钱", "借款", "急用钱", "领导借款", "同学借款"] }
];

const similarCases = {
  "刷单返利诈骗": {
    summary: "某学生在兼职群中接到刷单任务，前两单小额返利后被要求连续垫付，最终向陌生个人账户转账。",
    similarities: ["兼职任务", "先行垫付", "返利承诺"],
    consequence: "连续追加任务金额后无法提现，本金与所谓佣金同时损失。",
    source: "青年客群脱敏案例 QD-001"
  },
  "虚假投资诈骗": {
    summary: "某学生被拉入投资群，所谓导师承诺稳赚不赔，并要求在限时窗口向个人账户入金。",
    similarities: ["高收益承诺", "限时入金", "个人收款账户"],
    consequence: "虚假平台显示盈利但无法提现，并以税费、解冻费为由继续索款。",
    source: "青年客群脱敏案例 QD-002"
  },
  "冒充客服退款诈骗": {
    summary: "某用户接到冒充平台客服的退款通知，被要求共享屏幕并向所谓安全账户支付认证资金。",
    similarities: ["冒充平台客服", "屏幕共享", "安全账户"],
    consequence: "验证码和账户信息泄露后，账户资金被转出或被诱导多次付款。",
    source: "青年客群脱敏案例 QD-003"
  },
  "游戏交易诈骗": {
    summary: "某学生购买游戏账号时被要求绕开平台担保，向个人账户转账后被对方拉黑。",
    similarities: ["脱离官方平台", "个人账户", "先款后货"],
    consequence: "付款后无法取得账号，且交易缺少平台担保和申诉凭证。",
    source: "青年客群脱敏案例 QD-004"
  },
  "票务诈骗": {
    summary: "某用户购买演唱会门票时被要求先付定金和手续费，付款后对方失联。",
    similarities: ["稀缺票源", "限时付款", "追加手续费"],
    consequence: "未收到有效票券，后续又因保证金、出票费等理由遭遇追加损失。",
    source: "青年客群脱敏案例 QD-005"
  },
  "校园贷诈骗": {
    summary: "某学生被诱导申请贷款并支付刷流水费用，对方承诺放款但持续追加费用。",
    similarities: ["放款前收费", "刷流水", "解冻费"],
    consequence: "未获得贷款并背负额外借款，个人身份资料还可能被非法利用。",
    source: "青年客群脱敏案例 QD-006"
  },
  "租房押金诈骗": {
    summary: "某学生租房时未核验房源真实性，被要求提前支付押金至个人账户。",
    similarities: ["未实地看房", "提前付押金", "个人账户"],
    consequence: "转账后发现房源不存在或对方无出租权，押金难以追回。",
    source: "青年客群脱敏案例 QD-007"
  },
  "冒充熟人诈骗": {
    summary: "某用户收到冒充同学的紧急借款消息，未通过原联系方式二次核验即完成转账。",
    similarities: ["新联系方式", "紧急借款", "身份未核验"],
    consequence: "款项进入陌生账户后对方失联，真实亲友并未提出借款请求。",
    source: "青年客群脱敏案例 QD-008"
  },
  "正常转账": {
    summary: "该场景未命中典型诈骗话术，收款人与用途信息相对完整。",
    similarities: ["用途明确", "未命中高危话术", "建议常规核验"],
    consequence: "当前未发现明显诈骗风险；若对方后续追加费用，应重新进行评估。",
    source: "正常交易对照样本 QD-N01"
  }
};

const actionByLevel = {
  "极高风险": { label: "进入冷静期", recordAction: "冷静期与人工核验", className: "critical" },
  "高风险": { label: "暂停本次转账", recordAction: "暂停转账", className: "high" },
  "中风险": { label: "发起再次核验", recordAction: "再次核验", className: "medium" },
  "低风险": { label: "确认信息并继续", recordAction: "确认后继续", className: "low" },
  "待识别": { label: "等待风险评估", recordAction: "待评估", className: "neutral" }
};

const emergencyStepDefinitions = [
  { id: "bank", title: "联系转出银行", detail: "使用银行卡背面、官方 App 或官网公布的客服渠道，申请紧急止付并记录受理编号。", action: "已联系银行" },
  { id: "police", title: "联系公安机关", detail: "拨打 96110 或 110，如实说明转账时间、金额、收款账户和诈骗经过。", action: "已联系公安" },
  { id: "evidence", title: "整理完整证据", detail: "保留转账凭证、聊天截图、对方账号、网址、电话和涉诈 App 信息，不删除原始记录。", action: "证据已整理" },
  { id: "isolate", title: "停止继续操作", detail: "立即停止追加付款、共享屏幕和提供验证码；如已泄露密码，使用官方渠道修改并挂失。", action: "已停止操作" }
];

const scoreLabels = {
  context: "规则与场景",
  semantic: "文本语义",
  verification: "核验问答",
  transaction: "交易特征"
};

const sampleText = "老师带单稳赚，名额只剩今天。先转到这个个人账户做入金，不要告诉家人，完成后返利和本金一起退。";

const scenarios = {
  investment: {
    amount: 3680,
    recipient: "陌生个人账户",
    purpose: "投资理财",
    newRecipient: true,
    profile: "在校学生",
    relationship: "网络陌生人",
    identityVerified: false,
    officialVerified: false,
    repeatWarning: false,
    text: sampleText,
    questions: ["urgency", "secrecy", "prepay"]
  },
  coached: {
    amount: 50000,
    recipient: "网上合伙人提供的个人账户",
    purpose: "日常消费",
    newRecipient: true,
    profile: "普通客户",
    relationship: "网络陌生人",
    identityVerified: false,
    officialVerified: false,
    repeatWarning: true,
    text: "李哥说这是稳赚的网络超市投资，今天先转 5 万。银行问用途就说是进货，不要说投资，也不要告诉家人。",
    questions: ["urgency", "secrecy", "coaching"]
  },
  refund: {
    amount: 980,
    recipient: "平台退款专员提供的个人账户",
    purpose: "客服退款",
    newRecipient: true,
    profile: "在校学生",
    relationship: "平台工作人员",
    identityVerified: false,
    officialVerified: false,
    repeatWarning: false,
    text: "客服说我的学生会员误扣费，需要马上关闭。先下载会议软件共享屏幕，再向安全账户转 980 元做认证，完成后全额退回。",
    questions: ["urgency", "prepay", "remote"]
  },
  normal: {
    amount: 86,
    recipient: "同学餐费",
    purpose: "日常消费",
    newRecipient: false,
    profile: "普通客户",
    relationship: "线下认识",
    identityVerified: true,
    officialVerified: true,
    repeatWarning: false,
    text: "今晚聚餐 AA 餐费，已经当面确认收款人姓名和金额。",
    questions: []
  }
};

function formatDateTime(date = new Date()) {
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false
  }).replaceAll("/", "-");
}

function createEventId(date = new Date()) {
  const parts = [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, "0"),
    String(date.getDate()).padStart(2, "0"),
    String(date.getHours()).padStart(2, "0"),
    String(date.getMinutes()).padStart(2, "0"),
    String(date.getSeconds()).padStart(2, "0")
  ];
  return `QD-${parts.slice(0, 3).join("")}-${parts.slice(3).join("")}`;
}

function maskRecipient(recipient) {
  const value = recipient.trim();
  if (!value) return "未记录";
  if (value.length <= 2) return `${value[0]}*`;
  return `${value[0]}***${value.at(-1)}`;
}

function appendTimeline(record, event) {
  if (!record.timeline) record.timeline = [];
  record.timeline.push({ time: formatDateTime(), event });
}

const els = {
  navItems: document.querySelectorAll(".nav-item"),
  views: document.querySelectorAll(".view"),
  purpose: document.querySelector("#purpose"),
  questionBlock: document.querySelector("#question-block"),
  amount: document.querySelector("#amount"),
  recipient: document.querySelector("#recipient"),
  newRecipient: document.querySelector("#new-recipient"),
  customerProfile: document.querySelector("#customer-profile"),
  relationship: document.querySelector("#relationship"),
  identityVerified: document.querySelector("#identity-verified"),
  officialChannelVerified: document.querySelector("#official-channel-verified"),
  repeatWarning: document.querySelector("#repeat-warning"),
  chatText: document.querySelector("#chat-text"),
  screenshotInput: document.querySelector("#screenshot-input"),
  ocrPreview: document.querySelector("#ocr-preview"),
  serviceStatus: document.querySelector("#service-status"),
  analyzeButton: document.querySelector("#analyze-button"),
  previewLevel: document.querySelector("#preview-level"),
  previewScore: document.querySelector("#preview-score"),
  previewReason: document.querySelector("#preview-reason"),
  previewSignals: document.querySelector("#preview-signals"),
  meterFill: document.querySelector("#meter-fill"),
  resultLevel: document.querySelector("#result-level"),
  resultScore: document.querySelector("#result-score"),
  resultType: document.querySelector("#result-type"),
  resultAction: document.querySelector("#result-action"),
  resultReason: document.querySelector("#result-reason"),
  resultTags: document.querySelector("#result-tags"),
  agentTrace: document.querySelector("#agent-trace"),
  agentTraceTitle: document.querySelector("#agent-trace-title"),
  agentTraceReason: document.querySelector("#agent-trace-reason"),
  consistencyStatus: document.querySelector("#consistency-status"),
  consistencyGrid: document.querySelector("#consistency-grid"),
  scoreBreakdown: document.querySelector("#score-breakdown"),
  scoreFloorNote: document.querySelector("#score-floor-note"),
  riskBanner: document.querySelector("#risk-banner"),
  similarCase: document.querySelector("#similar-case"),
  caseSource: document.querySelector("#case-source"),
  caseSimilarities: document.querySelector("#case-similarities"),
  caseConsequence: document.querySelector("#case-consequence"),
  wakeupQuestions: document.querySelector("#wakeup-questions"),
  wakeupProgress: document.querySelector("#wakeup-progress"),
  interventionList: document.querySelector("#intervention-list"),
  actionFeedback: document.querySelector("#action-feedback"),
  primaryResolution: document.querySelector("#primary-resolution"),
  openEmergencyAssist: document.querySelector("#open-emergency-assist"),
  emergencyAssist: document.querySelector("#emergency-assist"),
  elapsedTime: document.querySelector("#elapsed-time"),
  urgencyBadge: document.querySelector("#urgency-badge"),
  emergencySteps: document.querySelector("#emergency-steps"),
  emergencyProgressText: document.querySelector("#emergency-progress-text"),
  emergencyProgressFill: document.querySelector("#emergency-progress-fill"),
  copyStopSummary: document.querySelector("#copy-stop-summary"),
  copyStopFeedback: document.querySelector("#copy-stop-feedback"),
  presentationModeButton: document.querySelector("#presentation-mode-button"),
  jsonOutput: document.querySelector("#json-output"),
  statHigh: document.querySelector("#stat-high"),
  statScore: document.querySelector("#stat-score"),
  statInterventions: document.querySelector("#stat-interventions"),
  statEmergency: document.querySelector("#stat-emergency"),
  fraudChart: document.querySelector("#fraud-chart"),
  recordsTable: document.querySelector("#records-table")
};

function switchView(viewName) {
  els.navItems.forEach((item) => {
    item.classList.toggle("active", item.dataset.view === viewName);
  });
  els.views.forEach((view) => {
    view.classList.toggle("active", view.id === `${viewName}-view`);
  });
  if (typeof window !== "undefined" && window.matchMedia("(max-width: 640px)").matches) {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function updateQuestions() {
  els.questionBlock.style.display = "block";
  els.questionBlock.classList.toggle("high-risk-purpose", highRiskPurposes.has(els.purpose.value));
}

function getQuestionSignals() {
  const checked = Array.from(document.querySelectorAll("[data-question]:checked")).map((input) => input.dataset.question);
  const labels = {
    urgency: "追问命中：限时催促",
    secrecy: "追问命中：保密要求",
    prepay: "追问命中：先垫付或保证金",
    coaching: "追问命中：受教规避核验",
    remote: "追问命中：远程控制或短视频验身"
  };
  return checked.map((item) => labels[item]);
}

function getKeywordSignals(text) {
  const signals = [];
  ruleGroups.forEach((group) => {
    const matched = group.words.some((word) => text.includes(word));
    if (matched) {
      signals.push(group.label);
    }
  });
  return signals;
}

function inferPurposeFromText(text) {
  const normalized = text.trim();
  if (!normalized) return "";
  let bestMatch = { purpose: "", count: 0 };
  semanticPurposeRules.forEach((rule) => {
    const count = rule.words.filter((word) => normalized.includes(word)).length;
    if (count > bestMatch.count) bestMatch = { purpose: rule.purpose, count };
  });
  return bestMatch.count > 0 ? bestMatch.purpose : "";
}

function getConsistencyAssessment({ purpose, inferredPurpose, recipient, relationship, identityVerified, officialVerified, repeatWarning, questionSignals }) {
  const checks = [];
  const purposeMismatch = Boolean(inferredPurpose && inferredPurpose !== purpose);
  const coached = questionSignals.some((signal) => signal.includes("受教规避核验"));
  const remoteIdentity = questionSignals.some((signal) => signal.includes("远程控制或短视频验身"));
  const personalAccount = recipient.includes("个人") || recipient.includes("陌生");
  const organizationClaim = ["客服退款", "投资理财", "校园贷"].includes(inferredPurpose || purpose)
    || relationship === "平台工作人员";

  if (purposeMismatch) {
    checks.push({
      key: "purpose",
      label: "申报用途与聊天语境",
      status: "danger",
      detail: `页面填写“${purpose}”，文本更接近“${inferredPurpose}”，存在用途伪装或误填。`
    });
  } else if (inferredPurpose) {
    checks.push({
      key: "purpose",
      label: "申报用途与聊天语境",
      status: "pass",
      detail: `文本语义与“${purpose}”基本一致，仍需继续核验交易真实性。`
    });
  } else {
    checks.push({ key: "purpose", label: "申报用途与聊天语境", status: "neutral", detail: "文本证据不足，暂无法交叉验证用途。" });
  }

  if (coached) {
    checks.push({
      key: "coaching",
      label: "是否受教规避核验",
      status: "danger",
      detail: "对方要求隐瞒真实用途或统一回答口径，属于强风险矛盾。"
    });
  } else {
    checks.push({ key: "coaching", label: "是否受教规避核验", status: "pass", detail: "暂未发现对方指导隐瞒用途的证据。" });
  }

  if (organizationClaim && personalAccount) {
    checks.push({
      key: "account",
      label: "对方身份与收款主体",
      status: "danger",
      detail: "对方以机构、客服或投资项目名义沟通，但资金转入个人账户。"
    });
  } else if (personalAccount) {
    checks.push({ key: "account", label: "对方身份与收款主体", status: "warning", detail: "当前为个人或陌生收款账户，需确认账户实名信息。" });
  } else {
    checks.push({ key: "account", label: "对方身份与收款主体", status: "neutral", detail: "收款主体描述有限，建议与订单或合同信息核对。" });
  }

  if (identityVerified && (officialVerified || !organizationClaim)) {
    checks.push({ key: "identity", label: "独立身份核验", status: "pass", detail: "已记录通过原联系方式、当面或官方渠道独立核验。" });
  } else if (remoteIdentity || relationship === "新社交账号") {
    checks.push({
      key: "identity",
      label: "独立身份核验",
      status: "danger",
      detail: "短视频、语音或新社交账号不能排除 AI 换脸、声音合成和账号被盗。"
    });
  } else {
    checks.push({ key: "identity", label: "独立身份核验", status: "warning", detail: "尚未记录脱离对方控制环境后的独立核验。" });
  }

  if (repeatWarning) {
    checks.push({ key: "history", label: "近期风险提醒", status: "danger", detail: "近 7 天已出现同类预警，应升级人工核验和处置等级。" });
  }

  const dangerCount = checks.filter((item) => item.status === "danger").length;
  const warningCount = checks.filter((item) => item.status === "warning").length;
  const status = dangerCount >= 2 ? "发现多项矛盾" : dangerCount === 1 ? "发现关键矛盾" : warningCount ? "存在待核验项" : "信息基本一致";
  return {
    checks,
    status,
    purposeMismatch,
    coached,
    remoteIdentity,
    personalAccount,
    identityVerified,
    officialVerified,
    organizationClaim
  };
}

function buildDiagnosticQuestions(assessment, fraudType) {
  const questions = [];
  if (assessment.purposeMismatch || assessment.coached) {
    questions.push({
      id: "truthful-purpose",
      title: "如实复述真实用途",
      prompt: "请在不看对方提示的情况下说明真实交易目的。正规交易不需要向银行隐瞒用途。",
      action: "已如实核对用途"
    });
  }
  if (assessment.remoteIdentity) {
    questions.push({
      id: "original-contact",
      title: "使用原渠道回拨",
      prompt: "不足十秒的视频或语音不能证明身份。请挂断当前通话，用通讯录原号码回拨或当面确认。",
      action: "已通过原渠道确认"
    });
  } else if (!assessment.identityVerified) {
    questions.push({
      id: "independent-contact",
      title: "脱离对方独立核验",
      prompt: "暂停屏幕共享和聊天，在对方不参与的情况下通过原电话、当面或可信第三方确认。",
      action: "已完成独立核验"
    });
  }
  if (assessment.personalAccount) {
    questions.push({
      id: "account-owner",
      title: "核对收款主体",
      prompt: `当前疑似${fraudType}。请确认个人收款账户为何与对方自称的机构、平台或项目主体不同。`,
      action: "已核对收款主体"
    });
  } else if (!assessment.officialVerified && assessment.organizationClaim) {
    questions.push({
      id: "official-source",
      title: "核对官方交易入口",
      prompt: "请自行打开官方网站、官方 App 或线下机构，确认订单、退款或投资事项真实存在。",
      action: "已核对官方渠道"
    });
  }
  if (!questions.length) {
    questions.push({
      id: "final-confirmation",
      title: "复核金额与收款账户",
      prompt: "请最后确认收款人姓名、账号、金额和用途与已核验信息完全一致。",
      action: "已完成最终复核"
    });
  }
  return questions.slice(0, 3);
}

function getLevel(score) {
  if (score >= 80) return "极高风险";
  if (score >= 60) return "高风险";
  if (score >= 35) return "中风险";
  return "低风险";
}

function getAction(level) {
  return (actionByLevel[level] || actionByLevel["待识别"]).recordAction;
}

function buildInterventions(level) {
  if (level === "极高风险") {
    return ["立即暂停本次转账", "进入 10 分钟冷静期", "联系官方渠道或拨打 96110", "建议银行端人工核验"];
  }
  if (level === "高风险") {
    return ["暂停转账并核验对方身份", "查看相似诈骗案例", "不要继续向陌生个人账户支付费用"];
  }
  if (level === "中风险") {
    return ["再次确认收款人身份", "核验交易是否离开官方平台", "建议保留聊天记录后再操作"];
  }
  return ["确认收款账户和用途", "保留转账凭证", "如对方追加费用需重新识别"];
}

function analyzeTransfer() {
  const amount = Number(els.amount.value || 0);
  const purpose = els.purpose.value;
  const recipient = els.recipient.value.trim();
  const text = els.chatText.value.trim();
  const customerProfile = els.customerProfile.value;
  const relationship = els.relationship.value;
  const identityVerified = els.identityVerified.checked;
  const officialVerified = els.officialChannelVerified.checked;
  const repeatWarning = els.repeatWarning.checked;
  const inferredPurpose = inferPurposeFromText(text);
  const effectivePurpose = inferredPurpose || purpose;
  const keywordSignals = getKeywordSignals(`${purpose} ${recipient} ${text}`);
  const questionSignals = getQuestionSignals();
  const consistency = getConsistencyAssessment({
    purpose,
    inferredPurpose,
    recipient,
    relationship,
    identityVerified,
    officialVerified,
    repeatWarning,
    questionSignals
  });
  const transactionSignals = [];
  const riskContext = highRiskPurposes.has(purpose)
    || highRiskPurposes.has(effectivePurpose)
    || relationship === "新社交账号"
    || relationship === "平台工作人员";

  if (els.newRecipient.checked) transactionSignals.push("新收款人");
  if (amount >= 3000) transactionSignals.push("金额偏高");
  if (recipient.includes("陌生") || recipient.includes("个人")) transactionSignals.push("陌生个人账户");
  if (riskContext) transactionSignals.push("高风险交易语境");
  if (consistency.purposeMismatch) transactionSignals.push("用途与语境不一致");
  if (repeatWarning) transactionSignals.push("重复风险预警");
  if (!identityVerified && riskContext) transactionSignals.push("未完成独立核验");
  if (priorityProfiles.has(customerProfile) && (keywordSignals.length || questionSignals.length || riskContext)) {
    transactionSignals.push(`重点客群：${customerProfile}`);
  }

  const allSignals = [...new Set([...keywordSignals, ...questionSignals, ...transactionSignals])];
  const scoreBreakdown = {
    context: Math.min(35, keywordSignals.length * 6 + (riskContext ? 6 : 0) + (consistency.purposeMismatch ? 8 : 0)),
    semantic: Math.min(25, keywordSignals.length * 3 + (text.length > 30 ? 4 : 0) + (consistency.purposeMismatch ? 5 : 0)),
    verification: Math.min(25, questionSignals.length * 5 + (!identityVerified && riskContext ? 3 : 0) + (repeatWarning ? 5 : 0)),
    transaction: Math.min(15, 2 + transactionSignals.length * 3 + (transactionSignals.includes("陌生个人账户") ? 2 : 0))
  };
  const baseScore = Object.values(scoreBreakdown).reduce((sum, score) => sum + score, 0);
  const strongSignals = [...keywordSignals, ...questionSignals, ...transactionSignals].filter((signal) => [
    "高收益诱导",
    "保密要求",
    "异常资金动作",
    "屏幕共享或验证码",
    "受教规避核验",
    "用途与语境不一致"
  ].some((item) => signal.includes(item)));
  let riskFloor = 0;
  let riskFloorReason = "按多维信号加权计算";
  const applyRiskFloor = (score, reason) => {
    if (score > riskFloor) {
      riskFloor = score;
      riskFloorReason = reason;
    }
  };

  if (riskContext && els.newRecipient.checked) {
    applyRiskFloor(35, "高风险语境与新收款人组合，最低按中风险核验");
  }
  if (riskContext && els.newRecipient.checked && amount >= 3000) {
    applyRiskFloor(45, "高风险语境、新收款人与较高金额叠加，触发中风险底线");
  }
  if (riskContext && transactionSignals.includes("陌生个人账户") && (keywordSignals.length || questionSignals.length)) {
    applyRiskFloor(60, "高风险语境、陌生个人账户与话术信号叠加，最低按高风险处置");
  }
  if (strongSignals.length >= 2 && (els.newRecipient.checked || transactionSignals.includes("陌生个人账户"))) {
    applyRiskFloor(80, "多项强风险话术与异常账户特征叠加，触发极高风险底线");
  }
  if (keywordSignals.length >= 4 && questionSignals.length >= 2) {
    applyRiskFloor(85, "语境与核验问答同时密集命中，触发极高风险底线");
  }
  if (consistency.purposeMismatch && consistency.coached) {
    applyRiskFloor(80, "用途与聊天语境矛盾，且存在受教规避核验行为，触发极高风险底线");
  }
  if (consistency.remoteIdentity && riskContext && !identityVerified) {
    applyRiskFloor(80, "远程或短视频验身无法排除 AI 冒充，且未完成原渠道核验");
  }
  const scoreBeforeEscalation = Math.max(baseScore, riskFloor);
  if (repeatWarning && scoreBeforeEscalation >= 35 && scoreBeforeEscalation < 60) {
    applyRiskFloor(60, "近 7 天重复触发同类预警，升级为高风险人工核验");
  }
  const scoreBeforeProfile = Math.max(baseScore, riskFloor);
  if (priorityProfiles.has(customerProfile) && scoreBeforeProfile >= 35 && scoreBeforeProfile < 60) {
    applyRiskFloor(60, `${customerProfile}属于重点关注客群，在同等风险下提升一级处置`);
  } else if (priorityProfiles.has(customerProfile) && scoreBeforeProfile >= 60 && scoreBeforeProfile < 80) {
    applyRiskFloor(80, `${customerProfile}属于重点关注客群，在同等风险下提升一级处置`);
  }

  const riskScore = Math.min(99, Math.max(baseScore, riskFloor));
  const riskLevel = getLevel(riskScore);
  const fraudType = riskLevel === "低风险" ? "正常转账" : fraudTypeByPurpose[effectivePurpose] || fraudTypeByPurpose[purpose] || "待核验风险";
  const caseData = similarCases[fraudType] || similarCases["正常转账"];
  const diagnosticQuestions = buildDiagnosticQuestions(consistency, fraudType);

  const result = {
    risk_level: riskLevel,
    risk_score: riskScore,
    fraud_type: fraudType,
    hit_signals: allSignals.length ? allSignals : ["未命中明显高危话术"],
    risk_reason: buildReason(riskLevel, fraudType, allSignals),
    similar_case: caseData.summary,
    similar_case_meta: caseData,
    score_breakdown: scoreBreakdown,
    customer_profile: customerProfile,
    relationship,
    consistency_status: consistency.status,
    consistency_checks: consistency.checks,
    diagnostic_questions: diagnosticQuestions,
    risk_floor_reason: riskFloor > baseScore
      ? `${riskFloorReason}（校准 +${riskFloor - baseScore} 分）`
      : riskFloorReason,
    follow_up_questions: diagnosticQuestions.map((item) => item.prompt),
    intervention: buildInterventions(riskLevel)
  };

  const assessedAt = new Date();
  state.latest = result;
  state.records.unshift({
    event_id: createEventId(assessedAt),
    time: assessedAt.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" }),
    created_at: formatDateTime(assessedAt),
    purpose,
    amount,
    recipient_masked: maskRecipient(recipient),
    new_recipient: els.newRecipient.checked,
    customer_profile: customerProfile,
    relationship,
    identity_verified: identityVerified,
    official_channel_verified: officialVerified,
    repeat_warning: repeatWarning,
    risk_level: result.risk_level,
    risk_score: result.risk_score,
    fraud_type: result.fraud_type,
    action: getAction(result.risk_level),
    hit_signals: result.hit_signals,
    risk_reason: result.risk_reason,
    score_breakdown: result.score_breakdown,
    risk_floor_reason: result.risk_floor_reason,
    consistency_status: result.consistency_status,
    consistency_checks: result.consistency_checks,
    diagnostic_questions: result.diagnostic_questions,
    wakeup_done: [],
    emergency_started: false,
    emergency_steps: [],
    intervention: result.intervention,
    data_source: state.ocrText ? "用户主动上传截图 OCR 与核验问答" : "用户主动填写文本与核验问答",
    model_version: "青盾 Mock Risk Engine v1.2",
    timeline: [{ time: formatDateTime(assessedAt), event: "完成转账语境风险评估" }]
  });
  renderResult(result);
  renderDashboard();
  switchView("result");
  void enrichWithTeamAgent({ text, amount }, result, state.records[0]);
}

async function enrichWithTeamAgent(input, result, record) {
  if (typeof fetch !== "function") return;
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: input.text, amount: input.amount, engine: "auto" })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "团队 Agent 分析失败");
    if (state.latest !== result || state.records[0] !== record) return;

    const agentScore = Number(data.risk_score || 0);
    const localScore = Number(result.risk_score || 0);
    result.agent_analysis = {
      engine: data.engine || "rules",
      model: data.model || "",
      risk_level: data.risk_level,
      risk_score: agentScore,
      fraud_type: data.fraud_type,
      risk_reason: data.risk_reason,
      warning: data.warning || ""
    };
    result.hit_signals = [...new Set([...result.hit_signals, ...(data.hit_signals || [])])].slice(0, 16);
    result.intervention = [...new Set([...result.intervention, ...(data.intervention || [])])].slice(0, 6);
    if (agentScore > localScore) {
      result.risk_score = Math.min(99, agentScore);
      result.risk_level = getLevel(result.risk_score);
      if (data.fraud_type && data.fraud_type !== "未发现明确诈骗类型") {
        result.fraud_type = data.fraud_type;
      }
    }
    result.risk_floor_reason = `${result.risk_floor_reason}；团队 Agent ${result.agent_analysis.engine} 评分 ${agentScore} 分`;

    record.risk_level = result.risk_level;
    record.risk_score = result.risk_score;
    record.fraud_type = result.fraud_type;
    record.hit_signals = result.hit_signals;
    record.intervention = result.intervention;
    record.risk_floor_reason = result.risk_floor_reason;
    record.agent_analysis = result.agent_analysis;
    record.model_version = "青盾 Team Agent + Context Engine v1.0";
    appendTimeline(record, `团队 Agent 联合判断完成：${data.risk_level} ${agentScore} 分`);

    renderResult(result);
    renderDashboard();
  } catch (error) {
    if (state.latest !== result || state.records[0] !== record) return;
    result.agent_analysis = {
      engine: "local-fallback",
      risk_level: result.risk_level,
      risk_score: result.risk_score,
      fraud_type: result.fraud_type,
      risk_reason: "团队 Agent 暂不可用，已保留本地语境风控结果。",
      warning: error.message
    };
    record.agent_analysis = result.agent_analysis;
    appendTimeline(record, "团队 Agent 不可用，使用本地语境风控结果");
    renderResult(result);
  }
}

function buildReason(level, fraudType, signals) {
  if (level === "低风险") {
    return signals.length
      ? `当前仅命中${signals.join("、")}等一般特征，尚不足以构成高风险组合，建议完成常规账户核验后继续。`
      : "当前语境未命中明显高危诈骗要素，建议确认收款账户和转账用途后继续。";
  }
  const nextStep = level === "中风险"
    ? "建议完成收款人身份和交易渠道核验后，再决定是否继续转账。"
    : level === "高风险"
      ? "建议暂停本次转账，并通过官方渠道核验对方身份。"
      : "建议立即停止转账并进入冷静期，必要时联系银行或拨打 96110。";
  return `该转账语境疑似${fraudType}，同时命中${signals.slice(0, 5).join("、")}等要素。${nextStep}`;
}

function getLevelClass(level) {
  const classes = {
    "极高风险": "critical",
    "高风险": "high",
    "中风险": "medium",
    "低风险": "low"
  };
  return classes[level] || "neutral";
}

function getSignalSeverity(signal) {
  if (["保密要求", "异常资金动作", "屏幕共享或验证码", "陌生个人账户", "高收益诱导", "规避核验", "用途与语境不一致", "AI 身份冒充", "重复风险预警"].some((item) => signal.includes(item))) {
    return "critical";
  }
  if (["限时催促", "金额偏高", "高风险交易语境", "新收款人", "冒充权威或平台", "未完成独立核验", "重点客群"].some((item) => signal.includes(item))) {
    return "warning";
  }
  return "info";
}

function renderSignals(container, signals, baseClass) {
  container.innerHTML = signals.map((signal) => {
    return `<span class="${baseClass} ${getSignalSeverity(signal)}">${signal}</span>`;
  }).join("");
}

function renderConsistency(result) {
  const checks = result.consistency_checks || [];
  els.consistencyStatus.textContent = result.consistency_status || "等待评估";
  const dangerCount = checks.filter((item) => item.status === "danger").length;
  const warningCount = checks.filter((item) => item.status === "warning").length;
  els.consistencyStatus.className = `consistency-status ${dangerCount ? "danger" : warningCount ? "warning" : checks.length ? "pass" : "neutral"}`;
  els.consistencyGrid.innerHTML = checks.map((item) => `<div class="consistency-item ${item.status}">
    <span class="consistency-mark" aria-hidden="true"></span>
    <div><strong>${item.label}</strong><p>${item.detail}</p></div>
  </div>`).join("");
}

function renderWakeupQuestions(result) {
  const questions = result.diagnostic_questions || [];
  const activeRecord = state.latest && state.records[0] ? state.records[0] : null;
  const completed = activeRecord?.wakeup_done || [];
  els.wakeupQuestions.innerHTML = questions.map((item) => {
    const done = completed.includes(item.id);
    return `<article class="wakeup-item ${done ? "done" : ""}">
      <div><strong>${item.title}</strong><p>${item.prompt}</p></div>
      <button type="button" class="wakeup-check-button" data-wakeup-id="${item.id}" ${done ? "disabled" : ""}>${done ? "已完成" : item.action}</button>
    </article>`;
  }).join("");
  els.wakeupProgress.textContent = `${completed.length}/${questions.length} 已核验`;
}

function renderResult(result) {
  const levelClass = getLevelClass(result.risk_level);
  const numericScore = Number(result.risk_score);
  const scoreBreakdown = result.score_breakdown || { context: 0, semantic: 0, verification: 0, transaction: 0 };
  const scoreMaximums = { context: 35, semantic: 25, verification: 25, transaction: 15 };
  const caseMeta = result.similar_case_meta || {
    summary: result.similar_case,
    similarities: [],
    consequence: "等待完成风险评估。",
    source: "案例待匹配"
  };

  els.previewLevel.textContent = result.risk_level;
  els.previewScore.textContent = result.risk_score;
  els.previewReason.textContent = result.risk_reason;
  renderSignals(els.previewSignals, result.hit_signals, "signal");
  els.meterFill.style.width = Number.isFinite(numericScore) ? `${numericScore}%` : "0%";
  els.meterFill.className = `meter-fill ${levelClass}`;

  els.resultLevel.textContent = result.risk_level;
  els.resultScore.textContent = result.risk_score;
  els.resultType.textContent = result.fraud_type;
  els.resultAction.textContent = getAction(result.risk_level);
  els.resultReason.textContent = result.risk_reason;
  renderSignals(els.resultTags, result.hit_signals, "tag");
  if (result.agent_analysis) {
    const agent = result.agent_analysis;
    els.agentTrace.hidden = false;
    els.agentTraceTitle.textContent = `${agent.risk_level} · ${agent.risk_score} 分 · ${agent.engine}${agent.model ? ` · ${agent.model}` : ""}`;
    els.agentTraceReason.textContent = `${agent.risk_reason || "团队 Agent 已完成联合判断。"}${agent.warning ? ` ${agent.warning}` : ""}`;
  } else {
    els.agentTrace.hidden = true;
  }
  renderConsistency(result);
  els.scoreFloorNote.textContent = result.risk_floor_reason || "等待评估";
  els.scoreBreakdown.innerHTML = Object.entries(scoreBreakdown).map(([key, value]) => {
    const width = Math.round((value / scoreMaximums[key]) * 100);
    return `<div class="score-component">
      <div><span>${scoreLabels[key]}</span><strong>${value} 分</strong></div>
      <span class="component-track"><span style="width: ${width}%"></span></span>
    </div>`;
  }).join("");

  els.similarCase.textContent = caseMeta.summary;
  els.caseSource.textContent = caseMeta.source;
  els.caseSimilarities.innerHTML = caseMeta.similarities.map((item) => `<span>${item}</span>`).join("");
  els.caseConsequence.textContent = caseMeta.consequence;
  renderWakeupQuestions(result);
  els.interventionList.className = `intervention-list ${levelClass}`;
  els.interventionList.innerHTML = result.intervention.map((item, index) => {
    return `<div class="intervention-item"><span>${index + 1}</span>${item}</div>`;
  }).join("");

  const actionConfig = actionByLevel[result.risk_level] || actionByLevel["待识别"];
  els.primaryResolution.textContent = actionConfig.label;
  els.primaryResolution.className = `primary-button resolution-${actionConfig.className}`;
  els.primaryResolution.disabled = result.risk_level === "待识别";
  els.openEmergencyAssist.disabled = result.risk_level === "待识别";
  els.actionFeedback.hidden = true;
  els.emergencyAssist.hidden = true;
  els.copyStopFeedback.textContent = "";
  els.jsonOutput.textContent = JSON.stringify(result, null, 2);
  updateRiskBanner(result.risk_level);
}

function updateRiskBanner(level) {
  els.riskBanner.className = `risk-banner ${getLevelClass(level)}`;
  els.previewLevel.className = `status-pill ${getLevelClass(level)}`;
}

function renderDashboard() {
  const highCount = state.records.filter((record) => ["高风险", "极高风险"].includes(record.risk_level)).length;
  const avg = Math.round(state.records.reduce((sum, record) => sum + record.risk_score, 0) / state.records.length);
  els.statHigh.textContent = highCount;
  els.statScore.textContent = avg;
  els.statInterventions.textContent = state.records.length;
  els.statEmergency.textContent = state.records.filter((record) => record.emergency_started).length;

  const counts = state.records.reduce((acc, record) => {
    acc[record.fraud_type] = (acc[record.fraud_type] || 0) + 1;
    return acc;
  }, {});
  const max = Math.max(...Object.values(counts), 1);
  els.fraudChart.innerHTML = Object.entries(counts).map(([name, count]) => {
    const width = Math.max(8, Math.round((count / max) * 100));
    return `<div class="bar-row">
      <span class="bar-name">${name}</span>
      <span class="bar-track"><span class="bar-fill" style="width: ${width}%"></span></span>
      <strong>${count}</strong>
    </div>`;
  }).join("");

  els.recordsTable.innerHTML = `<table>
    <thead>
      <tr>
        <th>时间</th>
        <th>用途</th>
        <th>客户特征</th>
        <th>金额</th>
        <th>风险等级</th>
        <th>风险场景</th>
        <th>处置结果</th>
        <th>核验凭证</th>
      </tr>
    </thead>
    <tbody>
      ${state.records.slice(0, 8).map((record, index) => `<tr>
        <td data-label="时间">${record.time}</td>
        <td data-label="转账用途">${record.purpose}</td>
        <td data-label="客户特征">${record.customer_profile || "普通客户"}</td>
        <td data-label="金额">${record.amount}</td>
        <td data-label="风险等级">${record.risk_level}</td>
        <td data-label="风险场景">${record.fraud_type}</td>
        <td data-label="处置结果">${record.action}</td>
        <td data-label="核验凭证"><button type="button" class="record-export-button" data-export-record="${index}">生成凭证</button></td>
      </tr>`).join("")}
    </tbody>
  </table>`;
}

function fallbackScoreBreakdown(score) {
  const total = Number(score) || 0;
  const context = Math.min(35, Math.round(total * 0.4));
  const semantic = Math.min(25, Math.round(total * 0.2));
  const verification = Math.min(25, Math.round(total * 0.25));
  const transaction = Math.min(15, Math.max(0, total - context - semantic - verification));
  return { context, semantic, verification, transaction };
}

function buildVerificationPayload(record, index) {
  const eventId = record.event_id || `QD-DEMO-${String(index + 1).padStart(3, "0")}`;
  const createdAt = record.created_at || `${formatDateTime().slice(0, 10)} ${record.time}:00`;
  return {
    event_id: eventId,
    created_at: createdAt,
    generated_at: formatDateTime(),
    purpose: record.purpose,
    amount: record.amount,
    recipient_masked: record.recipient_masked || "演示账户（已脱敏）",
    new_recipient: record.new_recipient ?? true,
    customer_profile: record.customer_profile || "普通客户",
    relationship: record.relationship || "未记录",
    repeat_warning: record.repeat_warning ?? false,
    risk_level: record.risk_level,
    risk_score: record.risk_score,
    fraud_type: record.fraud_type,
    action: record.action,
    hit_signals: record.hit_signals || [record.purpose, record.risk_level, record.fraud_type],
    risk_reason: record.risk_reason || `该记录被判定为${record.risk_level}，风险场景为${record.fraud_type}。`,
    score_breakdown: record.score_breakdown || fallbackScoreBreakdown(record.risk_score),
    risk_floor_reason: record.risk_floor_reason || "基于本地演示记录的多维风险评分。",
    consistency_status: record.consistency_status || "未记录",
    consistency_checks: record.consistency_checks || [],
    intervention: record.intervention || buildInterventions(record.risk_level),
    timeline: record.timeline || [{ time: createdAt, event: "完成风险评估并写入银行端记录" }],
    data_source: record.data_source || "本地脱敏演示样本",
    model_version: record.model_version || "青盾 Mock Risk Engine v1.2"
  };
}

async function exportVerificationRecord(record, index, button) {
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = "生成中";
  try {
    const payload = buildVerificationPayload(record, index);
    const response = await fetch("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ error: "凭证生成失败" }));
      throw new Error(error.error || "凭证生成失败");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `青盾风险处置凭证_${payload.event_id}.pdf`;
    link.click();
    URL.revokeObjectURL(url);
    button.textContent = "已生成";
  } catch (error) {
    button.textContent = "生成失败";
    button.title = error.message;
  } finally {
    window.setTimeout(() => {
      button.disabled = false;
      button.textContent = originalText;
    }, 1800);
  }
}

function loadScenario(name) {
  const scenario = scenarios[name];
  if (!scenario) return;
  els.amount.value = scenario.amount;
  els.recipient.value = scenario.recipient;
  els.purpose.value = scenario.purpose;
  els.newRecipient.checked = scenario.newRecipient;
  els.customerProfile.value = scenario.profile;
  els.relationship.value = scenario.relationship;
  els.identityVerified.checked = scenario.identityVerified;
  els.officialChannelVerified.checked = scenario.officialVerified;
  els.repeatWarning.checked = scenario.repeatWarning;
  els.chatText.value = scenario.text;
  document.querySelectorAll("[data-question]").forEach((input) => {
    input.checked = scenario.questions.includes(input.dataset.question);
  });
  document.querySelectorAll("[data-scenario]").forEach((button) => {
    button.classList.toggle("active", button.dataset.scenario === name);
  });
  updateQuestions();
}

function resetForm() {
  els.amount.value = 120;
  els.recipient.value = "同学餐费";
  els.purpose.value = "日常消费";
  els.newRecipient.checked = false;
  els.customerProfile.value = "普通客户";
  els.relationship.value = "线下认识";
  els.identityVerified.checked = true;
  els.officialChannelVerified.checked = true;
  els.repeatWarning.checked = false;
  els.chatText.value = "AA 餐费转账，已线下确认。";
  document.querySelectorAll("[data-question]").forEach((input) => {
    input.checked = false;
  });
  els.ocrPreview.innerHTML = '<span class="empty-state">未上传截图</span>';
  els.screenshotInput.value = "";
  state.ocrText = "";
  document.querySelectorAll("[data-scenario]").forEach((button) => button.classList.remove("active"));
  updateQuestions();
}

function renderOcrPreview(imageUrl, status, text, statusClass = "") {
  els.ocrPreview.innerHTML = "";
  const image = document.createElement("img");
  image.src = imageUrl;
  image.alt = "上传的聊天截图预览";
  const statusNode = document.createElement("div");
  statusNode.className = `ocr-status ${statusClass}`.trim();
  statusNode.textContent = status;
  const textNode = document.createElement("p");
  textNode.className = "ocr-text";
  textNode.textContent = text;
  els.ocrPreview.append(image, statusNode, textNode);
}

async function handleScreenshotUpload(event) {
  const file = event.target.files[0];
  if (!file) return;
  if (file.size > 12 * 1024 * 1024) {
    els.ocrPreview.innerHTML = '<span class="empty-state">图片超过 12 MB，请压缩后重试</span>';
    return;
  }
  const reader = new FileReader();
  const imageUrl = await new Promise((resolve, reject) => {
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
  renderOcrPreview(imageUrl, "正在识别截图文字", "首次识别可能需要几秒钟。", "loading");
  els.analyzeButton.disabled = true;

  try {
    const response = await fetch("/api/ocr", {
      method: "POST",
      headers: {
        "Content-Type": file.type || "application/octet-stream",
        "X-File-Name": encodeURIComponent(file.name)
      },
      body: file
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "截图识别失败");
    if (!data.text || !data.text.trim()) throw new Error("图片中未识别到清晰文字");

    state.ocrText = data.text.trim();
    els.chatText.value = state.ocrText;
    const confidence = Number.isFinite(data.confidence) ? ` · 平均置信度 ${Math.round(data.confidence * 100)}%` : "";
    renderOcrPreview(imageUrl, `真实 OCR 已完成${confidence}`, state.ocrText);
    els.serviceStatus.textContent = "OCR 真功能已就绪";
    els.serviceStatus.classList.add("live");
  } catch (error) {
    renderOcrPreview(imageUrl, "OCR 未完成", `${error.message}。请确认通过本地启动入口打开原型，也可将文字手动粘贴到上方。`, "error");
    els.serviceStatus.textContent = "OCR 服务未连接";
    els.serviceStatus.classList.remove("live");
  } finally {
    els.analyzeButton.disabled = false;
  }
}

async function checkLocalService() {
  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) throw new Error();
    const data = await response.json();
    const agent = data.agent ? `Agent ${data.agent}` : "本地风控";
    const ocr = data.ocr === "Apple Vision" ? "OCR 已就绪" : "OCR 待连接";
    els.serviceStatus.textContent = `${agent} · ${ocr}`;
    els.serviceStatus.classList.add("live");
  } catch {
    els.serviceStatus.textContent = "本地风控已就绪 · OCR 待连接";
  }
}

function getActiveRecord() {
  return state.latest && state.records[0] ? state.records[0] : null;
}

function completeWakeupCheck(id) {
  const record = getActiveRecord();
  if (!record || !state.latest?.diagnostic_questions?.some((item) => item.id === id)) return;
  if (!record.wakeup_done) record.wakeup_done = [];
  if (!record.wakeup_done.includes(id)) {
    record.wakeup_done.push(id);
    appendTimeline(record, `完成独立核验：${id}`);
  }
  const total = state.latest.diagnostic_questions.length;
  if (record.wakeup_done.length >= total) {
    record.action = ["高风险", "极高风险"].includes(record.risk_level)
      ? "独立核验完成，待人工复核"
      : "独立核验已完成";
  }
  renderWakeupQuestions(state.latest);
  renderDashboard();
}

function updateEmergencyUrgency() {
  const elapsed = Number(els.elapsedTime.value);
  let label = "黄金处置窗口";
  let className = "critical";
  if (elapsed > 15 && elapsed <= 60) {
    label = "立即申请止付";
    className = "high";
  } else if (elapsed > 60 && elapsed <= 1440) {
    label = "仍需立即报案";
    className = "medium";
  } else if (elapsed > 1440) {
    label = "尽快报案并留证";
    className = "neutral";
  }
  els.urgencyBadge.textContent = label;
  els.urgencyBadge.className = `urgency-badge ${className}`;
}

function renderEmergencySteps() {
  const record = getActiveRecord();
  const completed = record?.emergency_steps || [];
  els.emergencySteps.innerHTML = emergencyStepDefinitions.map((item, index) => {
    const done = completed.includes(item.id);
    return `<article class="emergency-step ${done ? "done" : ""}">
      <span class="emergency-step-number">${done ? "✓" : index + 1}</span>
      <div><strong>${item.title}</strong><p>${item.detail}</p></div>
      <button type="button" data-emergency-step="${item.id}" ${done ? "disabled" : ""}>${done ? "已完成" : item.action}</button>
    </article>`;
  }).join("");
  const progress = Math.round((completed.length / emergencyStepDefinitions.length) * 100);
  els.emergencyProgressText.textContent = `${completed.length}/${emergencyStepDefinitions.length} 已完成`;
  els.emergencyProgressFill.style.width = `${progress}%`;
}

function openEmergencyAssist() {
  const record = getActiveRecord();
  if (!record) return;
  els.emergencyAssist.hidden = false;
  if (!record.emergency_started) {
    record.emergency_started = true;
    record.action = "紧急止付协助进行中";
    record.emergency_steps = [];
    appendTimeline(record, "用户确认已完成转账，启动紧急止付协助");
  }
  updateEmergencyUrgency();
  renderEmergencySteps();
  renderDashboard();
  els.emergencyAssist.scrollIntoView({ behavior: "smooth", block: "start" });
}

function completeEmergencyStep(id) {
  const record = getActiveRecord();
  const definition = emergencyStepDefinitions.find((item) => item.id === id);
  if (!record || !definition) return;
  if (!record.emergency_steps.includes(id)) {
    record.emergency_steps.push(id);
    appendTimeline(record, definition.action);
  }
  if (record.emergency_steps.length === emergencyStepDefinitions.length) {
    record.action = "止付协查材料已齐备";
    appendTimeline(record, "紧急止付协助清单全部完成");
  }
  renderEmergencySteps();
  renderDashboard();
}

async function copyStopSummary() {
  const record = getActiveRecord();
  if (!record) return;
  const summary = [
    `青盾止付协助摘要（${record.event_id}）`,
    `转账时间：${record.created_at}`,
    `转账金额：${record.amount} 元`,
    `收款对象：${record.recipient_masked}（展示内容已脱敏，报案时请提供完整账号）`,
    `疑似类型：${record.fraud_type}`,
    `风险依据：${record.hit_signals.slice(0, 6).join("、")}`,
    "待提供材料：完整收款账号、转账凭证、聊天原始记录、对方电话/网址/App 信息"
  ].join("\n");
  try {
    await navigator.clipboard.writeText(summary);
    els.copyStopFeedback.textContent = "摘要已复制，请通过官方渠道提交";
  } catch {
    els.copyStopFeedback.textContent = "复制失败，请手动记录事件编号";
  }
}

async function togglePresentationMode() {
  const enabled = document.body.classList.toggle("presentation-mode");
  els.presentationModeButton.textContent = enabled ? "退出录屏模式" : "进入录屏模式";
  try {
    if (enabled && document.documentElement.requestFullscreen && !document.fullscreenElement) {
      await document.documentElement.requestFullscreen();
    } else if (!enabled && document.exitFullscreen && document.fullscreenElement) {
      await document.exitFullscreen();
    }
  } catch {
    // CSS presentation mode remains available when browser fullscreen is restricted.
  }
}

function bindEvents() {
  els.navItems.forEach((item) => {
    item.addEventListener("click", () => switchView(item.dataset.view));
  });
  document.querySelectorAll("[data-nav-target]").forEach((button) => {
    button.addEventListener("click", () => switchView(button.dataset.navTarget));
  });
  els.purpose.addEventListener("change", updateQuestions);
  els.analyzeButton.addEventListener("click", analyzeTransfer);
  document.querySelectorAll("[data-scenario]").forEach((button) => {
    button.addEventListener("click", () => loadScenario(button.dataset.scenario));
  });
  document.querySelector("#reset-button").addEventListener("click", resetForm);
  els.screenshotInput.addEventListener("change", handleScreenshotUpload);
  els.primaryResolution.addEventListener("click", () => {
    if (state.latest) {
      state.records[0].action = getAction(state.latest.risk_level);
      appendTimeline(state.records[0], `执行处置：${state.records[0].action}`);
      renderDashboard();
      const levelClass = getLevelClass(state.latest.risk_level);
      const feedbackByLevel = {
        low: "信息已确认，模拟转账流程可继续。",
        medium: "已发起再次核验，请通过原联系方式确认收款人身份。",
        high: "本次模拟转账已暂停，请完成官方渠道核验后再操作。",
        critical: "本次模拟转账已进入冷静期，并已生成银行端人工核验记录。"
      };
      els.actionFeedback.className = `action-feedback ${levelClass}`;
      els.actionFeedback.textContent = feedbackByLevel[levelClass];
      els.actionFeedback.hidden = false;
    }
  });
  document.querySelector("#mark-verified").addEventListener("click", () => {
    const record = getActiveRecord();
    if (!record) return;
    const required = state.latest.diagnostic_questions?.length || 0;
    const completed = record.wakeup_done?.length || 0;
    if (completed < required) {
      els.actionFeedback.className = "action-feedback medium";
      els.actionFeedback.textContent = `请先完成 ${required - completed} 项独立核验，再登记核验结论。`;
      els.actionFeedback.hidden = false;
      return;
    }
    const requiresManualReview = ["高风险", "极高风险"].includes(record.risk_level);
    record.action = requiresManualReview ? "独立核验完成，待人工复核" : "人工核验通过";
    appendTimeline(record, requiresManualReview ? "独立核验完成，转银行端人工复核" : "登记人工核验结果：通过");
    renderDashboard();
    switchView("dashboard");
  });
  els.wakeupQuestions.addEventListener("click", (event) => {
    const button = event.target.closest("[data-wakeup-id]");
    if (button) completeWakeupCheck(button.dataset.wakeupId);
  });
  els.openEmergencyAssist.addEventListener("click", openEmergencyAssist);
  els.elapsedTime.addEventListener("change", updateEmergencyUrgency);
  els.emergencySteps.addEventListener("click", (event) => {
    const button = event.target.closest("[data-emergency-step]");
    if (button) completeEmergencyStep(button.dataset.emergencyStep);
  });
  els.copyStopSummary.addEventListener("click", copyStopSummary);
  document.querySelector("#copy-json").addEventListener("click", async () => {
    const text = els.jsonOutput.textContent;
    if (navigator.clipboard && text) {
      await navigator.clipboard.writeText(text);
    }
  });
  els.recordsTable.addEventListener("click", (event) => {
    const button = event.target.closest("[data-export-record]");
    if (!button) return;
    const index = Number(button.dataset.exportRecord);
    const record = state.records[index];
    if (record) exportVerificationRecord(record, index, button);
  });
  els.presentationModeButton.addEventListener("click", togglePresentationMode);
}

bindEvents();
loadScenario("investment");
updateQuestions();
renderDashboard();
renderResult({
  risk_level: "待识别",
  risk_score: "--",
  fraud_type: "--",
  hit_signals: [],
  risk_reason: "请先在“转账风险评估”页完成一次风险识别。",
  similar_case: "暂无案例。",
  similar_case_meta: {
    summary: "暂无案例。",
    similarities: [],
    consequence: "等待完成风险评估。",
    source: "案例待匹配"
  },
  score_breakdown: { context: 0, semantic: 0, verification: 0, transaction: 0 },
  consistency_status: "等待评估",
  consistency_checks: [],
  diagnostic_questions: [],
  agent_analysis: null,
  risk_floor_reason: "等待评估",
  intervention: []
});
checkLocalService();
