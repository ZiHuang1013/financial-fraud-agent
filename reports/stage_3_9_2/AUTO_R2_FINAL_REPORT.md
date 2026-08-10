# AUTO R2 FINAL REPORT

```json
{
  "run_manifest.json": {
    "stage": "3.9.2",
    "status": "completed",
    "closed_loop_completed": true,
    "input_agent": "Auto-R1-SAFE-EMPTY",
    "generated_cases": 36,
    "local_valid": 35,
    "dual_judge_accepted": 34,
    "discovery_cases": 22,
    "isolated_cases": 12,
    "data_judge_disagreements": 1,
    "confirmed_failures": 9,
    "error_judge_disagreements": 1,
    "failure_clusters": 2,
    "eligible_clusters": 1,
    "proposals": 1,
    "candidate_skills": 1,
    "critic_allowed_validation": 1,
    "accepted_skills": 0,
    "auto_r2_version": "Auto-R2-SAFE-INHERIT",
    "auto_r2_non_empty": false,
    "formal_test_read": false,
    "expert_seed_loaded": false,
    "historical_replay": {
      "case_count": 58,
      "base_metrics": {
        "case_count": 58,
        "valid": 57,
        "accuracy": 0.8421,
        "fraud_precision": 0.6786,
        "fraud_recall": 1.0,
        "fraud_f1": 0.8085,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.4,
        "risk_accuracy": 0.9123,
        "api_error_rate": 0.0172
      },
      "skill_metrics": {
        "case_count": 58,
        "valid": 57,
        "accuracy": 0.8421,
        "fraud_precision": 0.6786,
        "fraud_recall": 1.0,
        "fraud_f1": 0.8085,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.4,
        "risk_accuracy": 0.9123,
        "api_error_rate": 0.0172
      },
      "base_type_accuracy": 0.8621,
      "skill_type_accuracy": 0.8621,
      "base_risk_accuracy": 0.9138,
      "skill_risk_accuracy": 0.9138,
      "intervention_accuracy_status": "not_independently_human_gold",
      "fixed_errors": 0,
      "new_errors": 0,
      "net_improvement": 0,
      "target_isolated_fixes": 0,
      "new_clear_fraud_misses": 0,
      "new_severe_normal_errors": 0,
      "fixed_case_ids": [],
      "new_error_case_ids": [],
      "api_error_rate": 0.017241379310344827
    },
    "cost_latency": {
      "api_calls": 107,
      "api_failures": 0,
      "input_tokens": 142074,
      "output_tokens": 196579,
      "estimated_cost_yuan": 1.946774,
      "average_latency_ms": 33542.6,
      "p95_latency_ms": 89669
    },
    "r3_ready": true,
    "limitations": [
      "受控小样本实验",
      "Challenger合成题用于弱点发现而非生产性能证明",
      "干预合理率尚无独立人工金标"
    ]
  },
  "auto_r2_snapshot.json": {
    "agent_version": "Auto-R2-SAFE-INHERIT",
    "parent_agent_version": "Auto-R1-SAFE-EMPTY",
    "accepted_skill_ids": [],
    "observed_skill_ids": [
      "AUTO-SK-R2-001@1.0.0"
    ],
    "input_agent_behavior_equivalent_to": "Base",
    "behavior_equivalent_to": "Auto-R1-SAFE-EMPTY",
    "rollback_target": "Auto-R1-SAFE-EMPTY",
    "skill_versions": {
      "AUTO-SK-R2-001": "1.0.0"
    },
    "metrics": {
      "case_count": 58,
      "base_metrics": {
        "case_count": 58,
        "valid": 57,
        "accuracy": 0.8421,
        "fraud_precision": 0.6786,
        "fraud_recall": 1.0,
        "fraud_f1": 0.8085,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.4,
        "risk_accuracy": 0.9123,
        "api_error_rate": 0.0172
      },
      "skill_metrics": {
        "case_count": 58,
        "valid": 57,
        "accuracy": 0.8421,
        "fraud_precision": 0.6786,
        "fraud_recall": 1.0,
        "fraud_f1": 0.8085,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.4,
        "risk_accuracy": 0.9123,
        "api_error_rate": 0.0172
      },
      "base_type_accuracy": 0.8621,
      "skill_type_accuracy": 0.8621,
      "base_risk_accuracy": 0.9138,
      "skill_risk_accuracy": 0.9138,
      "intervention_accuracy_status": "not_independently_human_gold",
      "fixed_errors": 0,
      "new_errors": 0,
      "net_improvement": 0,
      "target_isolated_fixes": 0,
      "new_clear_fraud_misses": 0,
      "new_severe_normal_errors": 0,
      "fixed_case_ids": [],
      "new_error_case_ids": [],
      "api_error_rate": 0.017241379310344827
    },
    "result_status": "safe_inherit",
    "prompt_version": "stage3.9.2-v1",
    "created_at": "2026-08-10T20:45:52+0800"
  }
}
```
