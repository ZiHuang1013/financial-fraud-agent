# STAGE 3 6 REPORT

```json
{
  "stage": "3.6",
  "status": "completed",
  "review_basis": "five_model_consensus",
  "frozen_error_count": 6,
  "models_by_role": {
    "skill_critic": [
      "gpt-5.4-mini-2026-03-17"
    ],
    "judge_secondary": [
      "deepseek-v4-pro"
    ],
    "skill_extractor": [
      "gpt-5.4-mini-2026-03-17"
    ],
    "judge_primary": [
      "gpt-5.4-mini-2026-03-17"
    ],
    "solver": [
      "deepseek-v4-pro"
    ],
    "adjudicator": [
      "deepseek-v4-pro"
    ],
    "challenger": [
      "qwen3.5-plus"
    ]
  },
  "generated": {
    "targeted": 48,
    "untargeted": 18
  },
  "local_rejected": 15,
  "accepted_count": 47,
  "rejected_count": 4,
  "judge_disagreements": 2,
  "coverage": {
    "labels": {
      "fraud": 26,
      "normal": 13,
      "insufficient": 8
    },
    "difficulty": {
      "Hard": 23,
      "Standard": 18,
      "Easy": 6
    },
    "multi_turn": 18,
    "targeted_accepted": 33,
    "untargeted_accepted": 14
  },
  "confirmed_round2_errors": 7,
  "error_disputes": 0,
  "error_clusters": [
    {
      "cluster_id": "R2-ERR-001",
      "signature": "normal|insufficient|将正常银行验证码短信误判为信息不足/可疑诈骗",
      "case_ids": [
        "S36-T-01-002"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-002",
      "signature": "insufficient|normal|把明显的风险咨询场景错误归为正常",
      "case_ids": [
        "S36-T-01-003"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-003",
      "signature": "insufficient|normal|将疑似中奖诈骗咨询误判为正常",
      "case_ids": [
        "S36-T-01-006"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-004",
      "signature": "insufficient|fraud|把未发生损失、已挂断的可疑电话直接定为贷款诈骗",
      "case_ids": [
        "S36-T-03-003"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-005",
      "signature": "insufficient|fraud|把普通提额短信且未点击链接的场景直接判为钓鱼诈骗",
      "case_ids": [
        "S36-T-03-006"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-006",
      "signature": "normal|insufficient|把正常亲属转账交费消息误判为信息不足",
      "case_ids": [
        "S36-T-06-005"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-007",
      "signature": "insufficient|fraud|仅凭兼职引流到公众号就判定为刷单返利诈骗",
      "case_ids": [
        "S36-T-06-006"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    }
  ],
  "skill_metrics": {
    "base": {
      "case_count": 47,
      "valid_count": 47,
      "accuracy": 0.8511,
      "macro_f1": 0.751,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8298,
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "api_error_rate": 0.0,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "sk002": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.8478,
      "macro_f1": 0.6742,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8261,
      "improved": 2,
      "regressed": 3,
      "net_improvement": -1,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-06-005"
      ],
      "regressed_case_ids": [
        "S36-T-05-003",
        "S36-T-06-003",
        "S36-U-02-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010"
      ]
    },
    "old_007": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.913,
      "macro_f1": 0.8701,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8043,
      "improved": 5,
      "regressed": 3,
      "net_improvement": 2,
      "improved_case_ids": [
        "S36-T-01-003",
        "S36-T-01-006",
        "S36-T-03-003",
        "S36-T-03-006",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-06-003",
        "S36-U-02-006",
        "S36-U-01-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 3,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "revised_007": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.9348,
      "macro_f1": 0.9087,
      "fraud_recall": 0.96,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 0.9767,
      "risk_level_accuracy": 0.8043,
      "improved": 5,
      "regressed": 2,
      "net_improvement": 3,
      "improved_case_ids": [
        "S36-T-01-006",
        "S36-T-03-003",
        "S36-T-03-006",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-01-008",
        "S36-U-02-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_error_count": 4,
      "source_error_repair_count": 0,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "old_008": {
      "case_count": 47,
      "valid_count": 47,
      "accuracy": 0.8936,
      "macro_f1": 0.8224,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 0.9762,
      "risk_level_accuracy": 0.8511,
      "improved": 3,
      "regressed": 1,
      "net_improvement": 2,
      "improved_case_ids": [
        "S36-T-01-003",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-05-003"
      ],
      "api_error_rate": 0.0,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "revised_or_merged_008": {
      "case_count": 47,
      "valid_count": 44,
      "accuracy": 0.9318,
      "macro_f1": 0.8988,
      "fraud_recall": 0.96,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.7955,
      "improved": 6,
      "regressed": 5,
      "net_improvement": 1,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-01-003",
        "S36-T-01-006",
        "S36-T-03-003",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-01-008",
        "S36-T-02-004",
        "S36-T-03-008",
        "S36-T-05-005",
        "S36-T-06-003"
      ],
      "api_error_rate": 0.0638,
      "development_passed": false
    },
    "skill_combination": {
      "case_count": 47,
      "valid_count": 47,
      "accuracy": 0.8511,
      "macro_f1": 0.7247,
      "fraud_recall": 0.9615,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8085,
      "improved": 2,
      "regressed": 2,
      "net_improvement": 0,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-06-005"
      ],
      "regressed_case_ids": [
        "S36-T-03-001",
        "S36-T-06-003"
      ],
      "api_error_rate": 0.0,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 1,
      "source_fixed_case_ids": [
        "S35-02-001"
      ]
    },
    "all_skills": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.8913,
      "macro_f1": 0.7947,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8261,
      "improved": 3,
      "regressed": 2,
      "net_improvement": 1,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-06-003",
        "S36-U-02-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 4,
      "source_fixed_case_ids": [
        "S35-02-001",
        "S35-04-007",
        "S35-04-010",
        "S35-05-003"
      ]
    }
  },
  "targeted_vs_control": {
    "targeted_generated": 48,
    "control_generated": 18,
    "targeted_accepted": 33,
    "control_accepted": 14,
    "targeted_confirmed_errors": 7,
    "control_confirmed_errors": 0,
    "targeted_errors_per_10": 2.121,
    "control_errors_per_10": 0.0
  },
  "candidate_008_decision": "merge_into_007",
  "new_candidate_skills": 0,
  "decision": {
    "candidate_007": "revise",
    "candidate_008": "merge_into_007",
    "new_candidates": 0,
    "accepted_skill_created": false,
    "recommend_stage37": false
  },
  "cost": {
    "api_calls": 95,
    "api_failures": 0,
    "input_tokens": 166817,
    "output_tokens": 259071,
    "estimated_cost_yuan": 2.061148,
    "average_latency_ms": 46886.0,
    "p95_latency_ms": 117353
  },
  "formal_test_read": false,
  "old_validation_run": false,
  "old_holdout_read": false,
  "sk002_modified": false,
  "accepted_skill_created": false,
  "source_error_repair_metrics": {
    "base": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "sk002": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010"
      ]
    },
    "old_007": {
      "source_total": 6,
      "source_fixed": 3,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "revised_007": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "old_008": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "skill_combination": {
      "source_total": 6,
      "source_fixed": 1,
      "source_fixed_case_ids": [
        "S35-02-001"
      ]
    },
    "all_skills": {
      "source_total": 6,
      "source_fixed": 4,
      "source_fixed_case_ids": [
        "S35-02-001",
        "S35-04-007",
        "S35-04-010",
        "S35-05-003"
      ]
    }
  },
  "professional_conclusion": "定向Challenger有效发现错误，但修订007未优于旧007修复来源错误，并产生回退及诈骗召回下降；先做3.6.2修订，不进入3.7。"
}
```
