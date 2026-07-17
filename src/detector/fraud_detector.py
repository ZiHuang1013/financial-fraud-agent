from collections import defaultdict
from .rules import RULES
from .schemas import FraudAnalysis

class FraudDetector:
    """透明规则基线，也是大模型不可用时的安全回退。"""
    def analyze(self, text: str, amount: float = 0) -> FraudAnalysis:
        normalized = text.strip().lower()
        type_scores: dict[str, int] = defaultdict(int)
        risk_score, signals = 0, []
        for rule in RULES:
            if any(k.lower() in normalized for k in rule["keywords"]):
                risk_score += rule["weight"]
                if rule["fraud_type"]:
                    type_scores[rule["fraud_type"]] += rule["weight"]
                signals.append(rule["signal"])
        if amount >= 5000:
            risk_score += 12
            signals.append("转账金额较高")
        fraud_type = max(type_scores, key=type_scores.get) if type_scores else "未发现明确诈骗类型"
        risk_score = min(risk_score, 100)
        level = "高风险" if risk_score >= 50 else "中风险" if risk_score >= 25 else "低风险"
        signals = list(dict.fromkeys(signals))
        questions = [] if level == "低风险" else ["你是否通过官方渠道核实过对方身份？", "对方是否催促你立即转账、保密或共享屏幕？"]
        intervention = ["通过官方渠道再次核实"]
        if level == "高风险":
            intervention = ["立即停止转账和屏幕共享", "保存聊天及转账证据", "通过官方渠道核实", "必要时拨打 96110"]
        elif level == "中风险":
            intervention = ["暂缓转账", "完成身份和交易目的核验"]
        reason = "命中：" + "；".join(signals) if signals else "当前文本未命中基础规则，但不代表交易一定安全。"
        return FraudAnalysis(level, risk_score, fraud_type, signals, reason,
            follow_up_questions=questions, intervention=intervention,
            manual_review=(level == "高风险" or (level != "低风险" and not type_scores)))
