# 阶段3.5报告

{
  "stage": "3.5",
  "status": "completed",
  "real_llm_challenger": true,
  "challenger_models": [
    "qwen3.5-plus"
  ],
  "candidate_count": 90,
  "accepted_count": 70,
  "rejected_count": 20,
  "disputed_count": 0,
  "confirmed_new_errors": 12,
  "existing_cluster_matches": 11,
  "new_cluster_candidates": 1,
  "coverage": {
    "directions": {
      "boundary": 8,
      "normal_protection": 9,
      "hard_risk": 8,
      "multi_turn": 10,
      "customer_service": 5,
      "investment_rebate": 8,
      "loan_credit": 8,
      "phishing_takeover": 5,
      "platform_trade": 9
    },
    "labels": {
      "insufficient": 18,
      "fraud": 34,
      "normal": 18
    },
    "difficulty": {
      "Hard": 37,
      "Standard": 26,
      "Easy": 7
    },
    "multi_turn": 28
  },
  "comparison": {
    "blueprint_candidates": 181,
    "blueprint_accepted": 150,
    "challenger_candidates": 90,
    "challenger_accepted": 70,
    "challenger_hard_rate": 0.5286,
    "challenger_solver_error_rate": 0.1714,
    "interpretation": "Challenger适合压力测试和发现错误；蓝图适合受控均衡，不能仅按通过率断言谁更好。"
  },
  "cost": {
    "api_calls": 34,
    "api_failures": 0,
    "input_tokens": 32703,
    "output_tokens": 140039,
    "estimated_cost_yuan": 0.797741,
    "average_latency_ms": 70414.8
  },
  "new_skill_created": false
}
