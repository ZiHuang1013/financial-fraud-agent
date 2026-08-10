# ISOLATED VALIDATION REPORT

```json
{
  "per_skill_metrics.json": [
    {
      "case_count": 36,
      "base_metrics": {
        "case_count": 36,
        "valid": 36,
        "accuracy": 1.0,
        "fraud_precision": 1.0,
        "fraud_recall": 1.0,
        "fraud_f1": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.8056,
        "api_error_rate": 0.0
      },
      "skill_metrics": {
        "case_count": 36,
        "valid": 36,
        "accuracy": 0.75,
        "fraud_precision": 1.0,
        "fraud_recall": 0.4706,
        "fraud_f1": 0.64,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.8611,
        "api_error_rate": 0.0
      },
      "base_type_accuracy": 0.9722,
      "skill_type_accuracy": 0.75,
      "base_risk_accuracy": 0.8056,
      "skill_risk_accuracy": 0.8611,
      "intervention_accuracy_status": "not_independently_human_gold",
      "fixed_errors": 0,
      "new_errors": 9,
      "net_improvement": -9,
      "target_isolated_fixes": 0,
      "new_clear_fraud_misses": 1,
      "new_severe_normal_errors": 0,
      "fixed_case_ids": [],
      "new_error_case_ids": [
        "S392-M1-01",
        "S392-M1-04",
        "S392-M1-07",
        "S392-M2-01",
        "S392-M2-04",
        "S392-M2-07",
        "S392-M3-01",
        "S392-M4-01",
        "R2VAL-hard_fraud-CN-F0039"
      ],
      "api_error_rate": 0.0,
      "skill_id": "AUTO-SK-R2-001",
      "isolated_gate_passed": false,
      "historical_replay": {
        "status": "not_run_due_to_isolated_gate_failure"
      },
      "skill_manager_decision": "observe_or_reject"
    }
  ]
}
```
