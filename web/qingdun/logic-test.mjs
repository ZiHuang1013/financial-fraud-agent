import fs from "node:fs";
import vm from "node:vm";

class ClassList {
  constructor() {
    this.values = new Set();
  }

  add(...items) {
    items.forEach((item) => this.values.add(item));
  }

  remove(...items) {
    items.forEach((item) => this.values.delete(item));
  }

  toggle(item, force) {
    const enabled = force === undefined ? !this.values.has(item) : force;
    if (enabled) this.values.add(item);
    else this.values.delete(item);
    return enabled;
  }
}

class Element {
  constructor(id = "") {
    this.id = id;
    this.value = "";
    this.checked = false;
    this.textContent = "";
    this.innerHTML = "";
    this.className = "";
    this.disabled = false;
    this.dataset = {};
    this.style = {};
    this.classList = new ClassList();
  }
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

const ids = [
  "purpose", "question-block", "amount", "recipient", "new-recipient", "chat-text",
  "customer-profile", "relationship", "identity-verified", "official-channel-verified", "repeat-warning",
  "screenshot-input", "ocr-preview", "service-status", "analyze-button", "preview-level",
  "preview-score", "preview-reason", "preview-signals", "meter-fill", "result-level",
  "result-score", "result-type", "result-action", "result-reason", "result-tags",
  "agent-trace", "agent-trace-title", "agent-trace-reason",
  "consistency-status", "consistency-grid", "wakeup-questions", "wakeup-progress",
  "score-breakdown", "score-floor-note", "risk-banner", "similar-case", "case-source",
  "case-similarities", "case-consequence", "intervention-list", "primary-resolution",
  "action-feedback", "open-emergency-assist", "emergency-assist", "elapsed-time", "urgency-badge",
  "emergency-steps", "emergency-progress-text", "emergency-progress-fill", "copy-stop-summary", "copy-stop-feedback",
  "presentation-mode-button", "json-output", "stat-high", "stat-score", "stat-interventions", "stat-emergency",
  "fraud-chart", "records-table"
];
const elements = Object.fromEntries(ids.map((id) => [id, new Element(id)]));
const questions = ["urgency", "secrecy", "prepay", "coaching", "remote"].map((name) => {
  const element = new Element(name);
  element.dataset.question = name;
  return element;
});
const navItems = ["workflow", "result", "dashboard", "interface"].map((name) => {
  const element = new Element();
  element.dataset.view = name;
  return element;
});
const views = ["workflow", "result", "dashboard", "interface"].map((name) => new Element(`${name}-view`));

const document = {
  body: new Element("body"),
  documentElement: new Element("html"),
  querySelector(selector) {
    if (selector.startsWith("#")) return elements[selector.slice(1)] || new Element();
    return new Element();
  },
  querySelectorAll(selector) {
    if (selector === ".nav-item") return navItems;
    if (selector === ".view") return views;
    if (selector === "[data-question]") return questions;
    if (selector === "[data-question]:checked") return questions.filter((item) => item.checked);
    return [];
  }
};

const source = fs.readFileSync(new URL("./app.js", import.meta.url), "utf8").replace(/bindEvents\(\);[\s\S]*$/, "");
const context = vm.createContext({ document, console, Date, Math, Number, Set, Array, Object, JSON });
vm.runInContext(source, context);

function analyze({
  amount,
  recipient,
  purpose,
  newRecipient,
  text,
  checkedQuestions = [],
  customerProfile = "普通客户",
  relationship = "线下认识",
  identityVerified = false,
  officialVerified = false,
  repeatWarning = false
}) {
  elements.amount.value = amount;
  elements.recipient.value = recipient;
  elements.purpose.value = purpose;
  elements["new-recipient"].checked = newRecipient;
  elements["customer-profile"].value = customerProfile;
  elements.relationship.value = relationship;
  elements["identity-verified"].checked = identityVerified;
  elements["official-channel-verified"].checked = officialVerified;
  elements["repeat-warning"].checked = repeatWarning;
  elements["chat-text"].value = text;
  questions.forEach((question) => {
    question.checked = checkedQuestions.includes(question.dataset.question);
  });
  vm.runInContext("analyzeTransfer()", context);
  return vm.runInContext("state.latest", context);
}

const normal = analyze({
  amount: 86,
  recipient: "同学餐费",
  purpose: "日常消费",
  newRecipient: false,
  text: "今晚聚餐 AA 餐费，已经当面确认收款人姓名和金额。",
  identityVerified: true,
  officialVerified: true
});
assert(normal.risk_level === "低风险" && normal.fraud_type === "正常转账", "正常转账场景判定失败");
assert(elements["primary-resolution"].textContent === "确认信息并继续", "低风险处置按钮不正确");

const floorCase = analyze({
  amount: 3680,
  recipient: "首次使用的已知账户",
  purpose: "投资理财",
  newRecipient: true,
  text: "通过正规渠道向本人账户转入资金。"
});
assert(floorCase.risk_level === "中风险" && floorCase.risk_score >= 35, "风险底线未生效");
assert(floorCase.fraud_type === "虚假投资诈骗" && floorCase.risk_floor_reason.includes("校准"), "风险底线解释不正确");

const refund = analyze({
  amount: 980,
  recipient: "平台退款专员提供的个人账户",
  purpose: "客服退款",
  newRecipient: true,
  text: "客服说会员误扣费，需要马上共享屏幕，再向安全账户转账认证。",
  checkedQuestions: ["urgency", "prepay"]
});
assert(refund.risk_level === "极高风险" && refund.fraud_type === "冒充客服退款诈骗", "极高风险场景判定失败");
assert(Object.keys(refund.score_breakdown).length === 4, "评分构成不完整");
assert(refund.similar_case_meta.source.includes("QD-003"), "脱敏案例匹配失败");
assert(elements["primary-resolution"].textContent === "进入冷静期", "极高风险处置按钮不正确");

const coached = analyze({
  amount: 50000,
  recipient: "网上合伙人提供的个人账户",
  purpose: "日常消费",
  newRecipient: true,
  relationship: "网络陌生人",
  repeatWarning: true,
  text: "这是稳赚的网络超市投资，银行问用途就说进货，不要说投资，也不要告诉家人。",
  checkedQuestions: ["urgency", "secrecy", "coaching"]
});
assert(coached.risk_level === "极高风险" && coached.fraud_type === "虚假投资诈骗", "用途伪装场景未被识别");
assert(coached.consistency_status === "发现多项矛盾", "跨来源一致性核验未发现用途矛盾");
assert(coached.consistency_checks.some((item) => item.key === "coaching" && item.status === "danger"), "受教规避核验信号未进入一致性结果");

const priorityProfile = analyze({
  amount: 680,
  recipient: "首次使用的票务账户",
  purpose: "票务演出",
  newRecipient: true,
  customerProfile: "在校学生",
  relationship: "网络陌生人",
  text: "购买演唱会门票，等待对方出票。"
});
assert(priorityProfile.risk_level === "高风险" && priorityProfile.risk_floor_reason.includes("重点关注客群"), "重点客群未按规则提升一级处置");

const aiImpersonation = analyze({
  amount: 20000,
  recipient: "哥哥提供的新个人账户",
  purpose: "亲友借款",
  newRecipient: true,
  relationship: "新社交账号",
  text: "哥哥用新账号发来十秒视频通话，说急用钱，要求马上转账。",
  checkedQuestions: ["urgency", "remote"]
});
assert(aiImpersonation.risk_level === "极高风险" && aiImpersonation.fraud_type === "冒充熟人诈骗", "AI 冒充亲友场景未触发极高风险");
assert(aiImpersonation.consistency_checks.some((item) => item.key === "identity" && item.status === "danger"), "AI 冒充未触发原渠道身份核验");

console.log(JSON.stringify({ normal, floorCase, refund, coached, priorityProfile, aiImpersonation }, null, 2));
