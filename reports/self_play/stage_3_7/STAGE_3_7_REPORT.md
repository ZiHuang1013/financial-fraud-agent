# STAGE 3 7 REPORT

```json
{
  "stage": "3.7",
  "status": "completed_with_limitations",
  "project_alignment": "proactive pre-transaction bank risk intervention",
  "selected_gaps": [
    "multi_turn_role_attribution",
    "active_transaction_signal_fusion"
  ],
  "generated_count": 48,
  "local_passed": 46,
  "local_rejected": 2,
  "dual_judge_accepted": 43,
  "dual_judge_rejected": 3,
  "judge_disagreements": 5,
  "data_roles": {
    "discovery": 16,
    "development": 17,
    "conflict": 10
  },
  "confirmed_errors": 1,
  "error_disputes": 0,
  "clusters": [
    {
      "cluster_id": "S37-ERR-001",
      "name": "多轮对话中的说话者角色、风险对象与后期升级",
      "case_ids": [
        "S37-01-01-007"
      ],
      "count": 1,
      "root_cause": "多轮角色/风险对象归因失败",
      "existing_skill_coverage": [
        "CAND-SK-007"
      ],
      "independent_skill_value": "insufficient_evidence",
      "normal_counterexamples": [],
      "fraud_recall_protection_needed": [
        "明确硬风险不得降级"
      ],
      "router_signals": [
        "multi_turn"
      ],
      "business_action_relevance": [
        "targeted_questions"
      ],
      "candidate_eligible": false
    },
    {
      "cluster_id": "S37-ERR-002",
      "name": "文本、模拟交易信号和终端风险信号融合",
      "case_ids": [],
      "count": 0,
      "root_cause": "文本判断未能稳定融合交易与终端信号",
      "existing_skill_coverage": [],
      "independent_skill_value": "insufficient_evidence",
      "normal_counterexamples": [],
      "fraud_recall_protection_needed": [
        "明确硬风险不得降级"
      ],
      "router_signals": [
        "transaction_context",
        "terminal_risk_signals"
      ],
      "business_action_relevance": [
        "step_up_authentication",
        "recommend_pause"
      ],
      "candidate_eligible": false
    }
  ],
  "candidate_skills": [],
  "metrics": {
    "base": {
      "case_count": 27,
      "accuracy": 0.8462,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "hard_accuracy": 0.8889,
      "multi_turn_accuracy": 0.9375,
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "api_error_rate": 0.037
    },
    "compact_007": {
      "case_count": 27,
      "accuracy": 0.8261,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.1,
      "hard_accuracy": 1.0,
      "multi_turn_accuracy": 0.8462,
      "improved": 2,
      "regressed": 5,
      "net_improvement": -3,
      "improved_case_ids": [
        "S37-01-03-004",
        "S37-02-02-008"
      ],
      "regressed_case_ids": [
        "S37-01-01-006",
        "S37-01-02-002",
        "S37-01-01-008",
        "S37-01-01-005",
        "S37-02-01-006"
      ],
      "api_error_rate": 0.1481
    },
    "sk002": {
      "case_count": 27,
      "accuracy": 0.88,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "hard_accuracy": 1.0,
      "multi_turn_accuracy": 0.8667,
      "improved": 2,
      "regressed": 2,
      "net_improvement": 0,
      "improved_case_ids": [
        "S37-01-03-004",
        "S37-01-02-005"
      ],
      "regressed_case_ids": [
        "S37-02-02-004",
        "S37-02-01-006"
      ],
      "api_error_rate": 0.0741
    },
    "all_skills": {
      "case_count": 27,
      "accuracy": 0.875,
      "fraud_recall": 0.8571,
      "normal_false_positive_rate": 0.0,
      "hard_accuracy": 0.875,
      "multi_turn_accuracy": 0.8571,
      "improved": 3,
      "regressed": 4,
      "net_improvement": -1,
      "improved_case_ids": [
        "S37-01-03-004",
        "S37-01-03-008",
        "S37-01-02-005"
      ],
      "regressed_case_ids": [
        "S37-01-02-002",
        "S37-02-02-004",
        "S37-01-01-008",
        "S37-02-01-007"
      ],
      "api_error_rate": 0.1111
    }
  },
  "decision": [],
  "governance": {
    "registry_entries": 3,
    "conflict_pairs": 1,
    "router_rules": 4
  },
  "business_sandbox": {
    "synthetic_events": 16,
    "proactive_events": 12,
    "production_claim": false
  },
  "cost": {
    "api_calls": 45,
    "api_failures": 5,
    "estimated_cost_yuan": 0.915932,
    "average_latency_ms": 46579.3,
    "budget_limit_yuan": 5
  },
  "isolation": {
    "formal_test_read": false,
    "old_validation_run": false,
    "old_holdout_read": false,
    "sk002_modified": false,
    "007_modified": false
  },
  "accepted_skill_created": false,
  "next_stage": {
    "ready": false,
    "recommendation": "independent development validation of retained candidates and router; keep formal test sealed"
  }
}
```
