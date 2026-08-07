# STAGE 3 6 2 REPORT

```json
{
  "stage": "3.6.2",
  "status": "completed",
  "revision_case_count": 24,
  "metrics": {
    "base": {
      "accuracy": 0.6957,
      "macro_f1": 0.647,
      "fraud_recall": 0.9091,
      "normal_false_positive_rate": 0.1667,
      "insufficient_accuracy": 0.3333,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.7391,
      "source_fixed": 1,
      "source_fixed_case_ids": [
        "S35-02-009"
      ],
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "api_error_rate": 0.0417
    },
    "old_007": {
      "accuracy": 0.5833,
      "macro_f1": 0.5718,
      "fraud_recall": 0.6364,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.4286,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.625,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-010",
        "S35-05-003"
      ],
      "improved": 2,
      "regressed": 4,
      "net_improvement": -2,
      "improved_case_ids": [
        "S35-04-010",
        "S35-05-003"
      ],
      "regressed_case_ids": [
        "S35-02-009",
        "S36-T-01-008",
        "S36-T-01-004",
        "S36-T-02-004"
      ],
      "api_error_rate": 0.0
    },
    "compact_007": {
      "accuracy": 0.913,
      "macro_f1": 0.9062,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.8571,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.7391,
      "source_fixed": 4,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009",
        "S35-04-010",
        "S35-05-003"
      ],
      "improved": 6,
      "regressed": 1,
      "net_improvement": 5,
      "improved_case_ids": [
        "S35-04-004",
        "S35-04-010",
        "S35-05-003",
        "S36-T-01-002",
        "S36-T-01-006",
        "S36-T-03-003"
      ],
      "regressed_case_ids": [
        "S36-U-02-006"
      ],
      "api_error_rate": 0.0417
    }
  },
  "decision": "development_passed",
  "accepted_skill_created": false,
  "cost": {
    "api_calls": 12,
    "api_failures": 0,
    "input_tokens": 16344,
    "output_tokens": 36110,
    "estimated_cost_yuan": 0.265692,
    "average_latency_ms": 55901.1
  },
  "data_isolation": {
    "formal_test_read": false,
    "old_validation_run": false,
    "holdout_read": false
  }
}
```
