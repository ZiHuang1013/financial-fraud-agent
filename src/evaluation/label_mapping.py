RISK_MAP = {"low": "低风险", "medium": "中风险", "high": "高风险"}
TYPE_MAP = {
    "impersonated_customer_service": "冒充客服诈骗",
    "fake_investment": "虚假投资理财诈骗",
    "task_rebate": "刷单返利诈骗",
    "impersonated_acquaintance_or_leader": "冒充熟人或领导诈骗",
    "impersonated_law_enforcement": "公检法诈骗",
    "loan_or_credit": "贷款或征信诈骗",
    "phishing_or_account_takeover": "钓鱼或账户盗用",
    "ticket_game_virtual_goods": "票务或游戏交易诈骗",
    "romance_or_trust_fraud": "婚恋交友诈骗",
    "ai_impersonation": "AI冒充诈骗",
    "other_fraud": "其他诈骗",
    "normal": "正常交易",
    "insufficient": "信息不足",
}
TYPE_ALIASES = {
    **{v: v for v in TYPE_MAP.values()},
    "冒充客服": "冒充客服诈骗", "虚假投资": "虚假投资理财诈骗", "投资理财诈骗": "虚假投资理财诈骗",
    "冒充领导诈骗": "冒充熟人或领导诈骗", "冒充熟人诈骗": "冒充熟人或领导诈骗",
    "贷款诈骗": "贷款或征信诈骗", "征信诈骗": "贷款或征信诈骗",
    "钓鱼诈骗": "钓鱼或账户盗用", "账户盗用": "钓鱼或账户盗用",
    "票务诈骗": "票务或游戏交易诈骗", "游戏交易诈骗": "票务或游戏交易诈骗",
    "婚恋交友及长期信任诈骗": "婚恋交友诈骗", "杀猪盘": "婚恋交友诈骗",
    "AI换脸或拟声冒充": "AI冒充诈骗", "AI换脸诈骗": "AI冒充诈骗",
    "未发现明确诈骗类型": "信息不足",
}


def normalize_type(value: str) -> str:
    value = str(value or "").strip()
    return TYPE_MAP.get(value, TYPE_ALIASES.get(value, "其他诈骗" if value else "信息不足"))


def label_from_result(risk_level: str, fraud_type: str, explicit: str = "") -> str:
    explicit = str(explicit or "").strip().lower()
    if explicit in {"fraud", "normal", "insufficient"}:
        return explicit
    normalized_type = normalize_type(fraud_type)
    if normalized_type == "正常交易": return "normal"
    if normalized_type == "信息不足": return "insufficient"
    return "fraud" if risk_level in {"中风险", "高风险"} else "normal"

