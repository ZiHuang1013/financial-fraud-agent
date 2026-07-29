# 数据清单

```json
{
  "canonical_source": "data/reviews/five_model_pilot/silver_final_174.jsonl",
  "canonical_case_count": 174,
  "unique_case_ids": 174,
  "text_exact_duplicates": 0,
  "near_duplicate_pairs": 0,
  "labels": {
    "fraud": 97,
    "insufficient": 18,
    "normal": 59
  },
  "fraud_types": {
    "phishing_or_account_takeover": 11,
    "ai_impersonation": 11,
    "fake_investment": 12,
    "ticket_game_virtual_goods": 34,
    "loan_or_credit": 11,
    "impersonated_customer_service": 12,
    "insufficient": 18,
    "normal": 59,
    "impersonated_acquaintance_or_leader": 6
  },
  "source_types": {
    "real_case_reconstructed": 40,
    "synthetic": 62,
    "manual_constructed": 16,
    "normal_official_process": 56
  },
  "authenticity_levels": {
    "C": 40,
    "D": 134
  },
  "human_review_status": {
    "pending": 140,
    "disputed": 34
  },
  "recommended_splits": {
    "skill_discovery": 94,
    "needs_review": 34,
    "development": 46
  },
  "traceable_source_metadata": 160,
  "human_gold_confirmed": 0,
  "sealed_evaluation_eligible_now": 0,
  "historical_numbers": {
    "200": "第一版完整数据：110 fraud、70 normal、20 insufficient，含40条封存test。",
    "174": "排除40条封存test后，以160条dev/validation与14条SK002专项案例的并集形成银标签数据。",
    "50_pilot": "五模型多数投票质量门控子集；不是总数据量。",
    "50_v1": "更早的独立人工合成V1工程数据；与五模型50条pilot不是同一概念。",
    "176": "当前仓库没有找到可审计的176条版本或报告，不能确认；视为历史口头记录/计数误差，不能作为数据版本。"
  }
}
```
