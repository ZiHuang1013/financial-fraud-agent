# R4客观结果评估

```json
{
  "stage": "3.9.4-formal-r4",
  "status": "completed",
  "closed_loop_completed": true,
  "input_agent": "Auto-R3",
  "output_agent": "Auto-R4",
  "generated_cases": 36,
  "dual_judge_accepted": 36,
  "reasoner_metrics": {
    "case_count": 36,
    "valid": 35,
    "accuracy": 0.6571,
    "fraud_precision": 0.5238,
    "fraud_recall": 1.0,
    "fraud_f1": 0.6875,
    "normal_false_positive_rate": 0.0,
    "insufficient_accuracy": 0.0833,
    "risk_accuracy": 0.7714,
    "api_error_rate": 0.0278
  },
  "r4_confirmed_failures": 11,
  "combined_confirmed_failures": 19,
  "failure_clusters": 1,
  "proposer_operations": 1,
  "candidate_skills": 1,
  "critic_allowed": 1,
  "accepted_skills": 1,
  "accepted_skill_ids": [
    "AUTO-SK-R4-001"
  ],
  "result_status": "accepted_non_empty",
  "formal_test_read": false,
  "cost_latency": {
    "api_calls": 94,
    "api_failures": 0,
    "input_tokens": 134844,
    "output_tokens": 213926,
    "estimated_cost_yuan": 1.9376,
    "average_latency_ms": 38541.7
  },
  "cost_cap_yuan": 5.0,
  "objective_note": "R4定向补证，不代表生产性能；仅通过隔离门槛的Skill进入Auto-R4。",
  "bounded_revision": {
    "performed": true,
    "fresh_holdout": {
      "status": "completed",
      "skill_id": "AUTO-SK-R4-001",
      "version": "1.0.1",
      "metrics": {
        "case_count": 40,
        "base_metrics": {
          "case_count": 40,
          "valid": 40,
          "accuracy": 0.925,
          "fraud_precision": 0.88,
          "fraud_recall": 1.0,
          "fraud_f1": 0.9362,
          "normal_false_positive_rate": 0.0714,
          "insufficient_accuracy": 0.5,
          "risk_accuracy": 0.875,
          "api_error_rate": 0.0
        },
        "skill_metrics": {
          "case_count": 40,
          "valid": 40,
          "accuracy": 0.975,
          "fraud_precision": 0.9565,
          "fraud_recall": 1.0,
          "fraud_f1": 0.9778,
          "normal_false_positive_rate": 0.0714,
          "insufficient_accuracy": 1.0,
          "risk_accuracy": 0.9,
          "api_error_rate": 0.0
        },
        "base_type_accuracy": 0.775,
        "skill_type_accuracy": 0.825,
        "base_risk_accuracy": 0.875,
        "skill_risk_accuracy": 0.9,
        "intervention_accuracy_status": "not_independently_human_gold",
        "fixed_errors": 2,
        "new_errors": 0,
        "net_improvement": 2,
        "target_isolated_fixes": 0,
        "new_clear_fraud_misses": 0,
        "new_severe_normal_errors": 0,
        "fixed_case_ids": [
          "CN-I0015",
          "CN-I0016"
        ],
        "new_error_case_ids": [],
        "api_error_rate": 0.0
      },
      "new_fraud_misses": 0,
      "new_normal_errors": 0,
      "gate_passed": true,
      "accepted": true,
      "selection_note": "fresh 40-case five-model silver validation split, hidden from repair agent"
    }
  }
}
```
