# STAGE 3 8 2 REPORT

```json
{
  "stage": "3.8.2",
  "status": "completed",
  "scope": "small development validation, not formal test",
  "base_metrics": {
    "case_count": 31,
    "valid_count": 31,
    "label_counts": {
      "fraud": 13,
      "insufficient": 9,
      "normal": 9
    },
    "base_correct_count": 29,
    "skill_correct_count": 29,
    "valid_output_rate": 1.0,
    "accuracy": 0.9355,
    "macro_f1": 0.9345,
    "fraud_recall": 1.0,
    "normal_false_positive_rate": 0.0,
    "insufficient_accuracy": 0.7778,
    "fraud_type_accuracy": 0.7742,
    "risk_level_accuracy": 0.9032,
    "hard_accuracy": 0.875,
    "multi_turn_accuracy": 0.8182,
    "api_error_rate": 0.0,
    "improved": 0,
    "regressed": 0,
    "net_improvement": 0,
    "improved_case_ids": [],
    "regressed_case_ids": [],
    "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
  },
  "per_skill_metrics": {
    "LIB-SK-001": {
      "case_count": 6,
      "valid_count": 6,
      "label_counts": {
        "insufficient": 3,
        "normal": 3
      },
      "base_correct_count": 5,
      "skill_correct_count": 5,
      "valid_output_rate": 1.0,
      "accuracy": 0.8333,
      "macro_f1": 0.6,
      "fraud_recall": 0.0,
      "normal_false_positive_rate": 0.3333,
      "insufficient_accuracy": 1.0,
      "fraud_type_accuracy": 0.5,
      "risk_level_accuracy": 0.6667,
      "hard_accuracy": 1.0,
      "multi_turn_accuracy": 1.0,
      "api_error_rate": 0.0,
      "improved": 1,
      "regressed": 1,
      "net_improvement": 0,
      "improved_case_ids": [
        "S37-01-03-004"
      ],
      "regressed_case_ids": [
        "CN-N0004"
      ],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure.",
      "non_applicable": {
        "case_count": 3,
        "valid_count": 3,
        "label_counts": {
          "fraud": 3
        },
        "base_correct_count": 3,
        "skill_correct_count": 3,
        "valid_output_rate": 1.0,
        "accuracy": 1.0,
        "macro_f1": 0.3333,
        "fraud_recall": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.0,
        "fraud_type_accuracy": 0.0,
        "risk_level_accuracy": 1.0,
        "hard_accuracy": 0.0,
        "multi_turn_accuracy": 0.0,
        "api_error_rate": 0.0,
        "improved": 0,
        "regressed": 0,
        "net_improvement": 0,
        "improved_case_ids": [],
        "regressed_case_ids": [],
        "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
      }
    },
    "LIB-SK-002": {
      "case_count": 6,
      "valid_count": 6,
      "label_counts": {
        "fraud": 2,
        "insufficient": 2,
        "normal": 2
      },
      "base_correct_count": 6,
      "skill_correct_count": 6,
      "valid_output_rate": 1.0,
      "accuracy": 1.0,
      "macro_f1": 1.0,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 1.0,
      "fraud_type_accuracy": 0.6667,
      "risk_level_accuracy": 0.6667,
      "hard_accuracy": 1.0,
      "multi_turn_accuracy": 1.0,
      "api_error_rate": 0.0,
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure.",
      "non_applicable": {
        "case_count": 3,
        "valid_count": 3,
        "label_counts": {
          "fraud": 3
        },
        "base_correct_count": 3,
        "skill_correct_count": 3,
        "valid_output_rate": 1.0,
        "accuracy": 1.0,
        "macro_f1": 0.3333,
        "fraud_recall": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.0,
        "fraud_type_accuracy": 0.3333,
        "risk_level_accuracy": 1.0,
        "hard_accuracy": 0.0,
        "multi_turn_accuracy": 0.0,
        "api_error_rate": 0.0,
        "improved": 0,
        "regressed": 0,
        "net_improvement": 0,
        "improved_case_ids": [],
        "regressed_case_ids": [],
        "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
      }
    },
    "LIB-SK-003": {
      "case_count": 11,
      "valid_count": 11,
      "label_counts": {
        "fraud": 6,
        "insufficient": 3,
        "normal": 2
      },
      "base_correct_count": 10,
      "skill_correct_count": 11,
      "valid_output_rate": 1.0,
      "accuracy": 1.0,
      "macro_f1": 1.0,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 1.0,
      "fraud_type_accuracy": 0.9091,
      "risk_level_accuracy": 0.8182,
      "hard_accuracy": 1.0,
      "multi_turn_accuracy": 1.0,
      "api_error_rate": 0.0,
      "improved": 1,
      "regressed": 0,
      "net_improvement": 1,
      "improved_case_ids": [
        "S37-01-03-008"
      ],
      "regressed_case_ids": [],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure.",
      "non_applicable": {
        "case_count": 3,
        "valid_count": 3,
        "label_counts": {
          "fraud": 3
        },
        "base_correct_count": 3,
        "skill_correct_count": 3,
        "valid_output_rate": 1.0,
        "accuracy": 1.0,
        "macro_f1": 0.3333,
        "fraud_recall": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.0,
        "fraud_type_accuracy": 0.0,
        "risk_level_accuracy": 1.0,
        "hard_accuracy": 0.0,
        "multi_turn_accuracy": 0.0,
        "api_error_rate": 0.0,
        "improved": 0,
        "regressed": 0,
        "net_improvement": 0,
        "improved_case_ids": [],
        "regressed_case_ids": [],
        "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
      }
    },
    "LIB-SK-004": {
      "case_count": 5,
      "valid_count": 5,
      "label_counts": {
        "fraud": 2,
        "insufficient": 2,
        "normal": 1
      },
      "base_correct_count": 5,
      "skill_correct_count": 5,
      "valid_output_rate": 1.0,
      "accuracy": 1.0,
      "macro_f1": 1.0,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 1.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.6,
      "hard_accuracy": 0.0,
      "multi_turn_accuracy": 0.0,
      "api_error_rate": 0.0,
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure.",
      "non_applicable": {
        "case_count": 3,
        "valid_count": 3,
        "label_counts": {
          "fraud": 3
        },
        "base_correct_count": 3,
        "skill_correct_count": 3,
        "valid_output_rate": 1.0,
        "accuracy": 1.0,
        "macro_f1": 0.3333,
        "fraud_recall": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.0,
        "fraud_type_accuracy": 0.3333,
        "risk_level_accuracy": 1.0,
        "hard_accuracy": 1.0,
        "multi_turn_accuracy": 1.0,
        "api_error_rate": 0.0,
        "improved": 0,
        "regressed": 0,
        "net_improvement": 0,
        "improved_case_ids": [],
        "regressed_case_ids": [],
        "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
      }
    },
    "LIB-SK-005": {
      "case_count": 6,
      "valid_count": 6,
      "label_counts": {
        "normal": 2,
        "fraud": 2,
        "insufficient": 2
      },
      "base_correct_count": 5,
      "skill_correct_count": 5,
      "valid_output_rate": 1.0,
      "accuracy": 0.8333,
      "macro_f1": 0.8222,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.5,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8333,
      "hard_accuracy": 1.0,
      "multi_turn_accuracy": 0.8333,
      "api_error_rate": 0.0,
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure.",
      "non_applicable": {
        "case_count": 3,
        "valid_count": 3,
        "label_counts": {
          "fraud": 3
        },
        "base_correct_count": 3,
        "skill_correct_count": 3,
        "valid_output_rate": 1.0,
        "accuracy": 1.0,
        "macro_f1": 0.3333,
        "fraud_recall": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.0,
        "fraud_type_accuracy": 0.6667,
        "risk_level_accuracy": 1.0,
        "hard_accuracy": 0.0,
        "multi_turn_accuracy": 0.0,
        "api_error_rate": 0.0,
        "improved": 0,
        "regressed": 0,
        "net_improvement": 0,
        "improved_case_ids": [],
        "regressed_case_ids": [],
        "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
      }
    },
    "LIB-SK-006": {
      "case_count": 5,
      "valid_count": 5,
      "label_counts": {
        "fraud": 1,
        "normal": 2,
        "insufficient": 2
      },
      "base_correct_count": 5,
      "skill_correct_count": 4,
      "valid_output_rate": 1.0,
      "accuracy": 0.8,
      "macro_f1": 0.7778,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.5,
      "fraud_type_accuracy": 0.6,
      "risk_level_accuracy": 1.0,
      "hard_accuracy": 0.5,
      "multi_turn_accuracy": 1.0,
      "api_error_rate": 0.0,
      "improved": 0,
      "regressed": 1,
      "net_improvement": -1,
      "improved_case_ids": [],
      "regressed_case_ids": [
        "S37-02-03-008"
      ],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure.",
      "non_applicable": {
        "case_count": 3,
        "valid_count": 3,
        "label_counts": {
          "fraud": 3
        },
        "base_correct_count": 3,
        "skill_correct_count": 3,
        "valid_output_rate": 1.0,
        "accuracy": 1.0,
        "macro_f1": 0.3333,
        "fraud_recall": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.0,
        "fraud_type_accuracy": 0.0,
        "risk_level_accuracy": 1.0,
        "hard_accuracy": 0.0,
        "multi_turn_accuracy": 0.0,
        "api_error_rate": 0.0,
        "improved": 0,
        "regressed": 0,
        "net_improvement": 0,
        "improved_case_ids": [],
        "regressed_case_ids": [],
        "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
      }
    }
  },
  "all_skill_metrics": {
    "development": {
      "case_count": 31,
      "valid_count": 31,
      "label_counts": {
        "fraud": 13,
        "insufficient": 9,
        "normal": 9
      },
      "base_correct_count": 29,
      "skill_correct_count": 29,
      "valid_output_rate": 1.0,
      "accuracy": 0.9355,
      "macro_f1": 0.9373,
      "fraud_recall": 0.9231,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.8889,
      "fraud_type_accuracy": 0.7419,
      "risk_level_accuracy": 0.7742,
      "hard_accuracy": 0.875,
      "multi_turn_accuracy": 0.9091,
      "api_error_rate": 0.0,
      "improved": 1,
      "regressed": 1,
      "net_improvement": 0,
      "improved_case_ids": [
        "S37-01-03-004"
      ],
      "regressed_case_ids": [
        "CN-F0054"
      ],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
    },
    "conflict": {
      "case_count": 12,
      "valid_count": 12,
      "label_counts": {
        "fraud": 8,
        "normal": 3,
        "insufficient": 1
      },
      "base_correct_count": 12,
      "skill_correct_count": 12,
      "valid_output_rate": 1.0,
      "accuracy": 1.0,
      "macro_f1": 1.0,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 1.0,
      "fraud_type_accuracy": 0.5833,
      "risk_level_accuracy": 1.0,
      "hard_accuracy": 1.0,
      "multi_turn_accuracy": 1.0,
      "api_error_rate": 0.0,
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "metric_note": "A rate with a zero label/subset denominator is reported as 0 and must not be interpreted as failure."
    }
  },
  "decisions": [
    {
      "skill_id": "LIB-SK-001",
      "decision": "revise",
      "accepted": false,
      "reason": "development improved=1, regressed=1, valid_rate=1.0"
    },
    {
      "skill_id": "LIB-SK-002",
      "decision": "observe",
      "accepted": false,
      "reason": "development improved=0, regressed=0, valid_rate=1.0"
    },
    {
      "skill_id": "LIB-SK-003",
      "decision": "retain_for_router",
      "accepted": false,
      "reason": "development improved=1, regressed=0, valid_rate=1.0"
    },
    {
      "skill_id": "LIB-SK-004",
      "decision": "observe",
      "accepted": false,
      "reason": "development improved=0, regressed=0, valid_rate=1.0"
    },
    {
      "skill_id": "LIB-SK-005",
      "decision": "observe",
      "accepted": false,
      "reason": "development improved=0, regressed=0, valid_rate=1.0"
    },
    {
      "skill_id": "LIB-SK-006",
      "decision": "revise",
      "accepted": false,
      "reason": "development improved=0, regressed=1, valid_rate=1.0"
    }
  ],
  "cost": {
    "api_calls": 29,
    "api_failures": 0,
    "input_tokens": 62761,
    "output_tokens": 73522,
    "estimated_cost_yuan": 0.629415,
    "average_latency_ms": 37128.9,
    "p95_latency_ms": 54088,
    "budget_limit_yuan": 5
  },
  "format_repair_count": 16,
  "format_repair_policy": "Only runner-known skills_loaded metadata and ungrounded evidence spans were repaired; labels were never changed.",
  "quality": {
    "skill_count": 6,
    "hashes_unchanged": true,
    "construction_excluded": true,
    "formal_test_sealed": true,
    "budget_ok": true,
    "accepted_skill_created": false
  }
}
```
