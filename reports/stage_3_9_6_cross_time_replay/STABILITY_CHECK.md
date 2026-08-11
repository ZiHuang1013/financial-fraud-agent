# Cross-Time Replay 三次稳定性检查

```json
{
  "selection": {
    "auto_r4_safety_gate": false,
    "base_score": 0.9441,
    "auto_r4_score": 0.9711,
    "tie_policy": "prefer earliest truly improved version; Auto-R5 is behavior-equivalent to Auto-R4"
  },
  "snapshot": {
    "agent_version": "Auto-Best",
    "selected_source_version": "Auto-R2-Calibrated-Base",
    "default_active_skill_ids": [],
    "available_router_candidate_skill_ids": [
      "AUTO-SK-R4-001@1.0.1"
    ],
    "selection_stage": "3.9.6-cross-time-replay-stability",
    "formal_test_read": false,
    "router_ready": true,
    "rollback_target": "Auto-R2-Calibrated-Base",
    "created_at": "2026-08-11T14:47:22+0800"
  },
  "metrics": {
    "Auto-R2-Calibrated-Base": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.9459,
        "fraud_precision": 0.9167,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9565,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 0.7895,
        "risk_accuracy": 0.7207,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9369
      },
      "paired_24": {
        "case_count": 24,
        "valid": 24,
        "accuracy": 0.9167,
        "fraud_precision": 0.8889,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9412,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.875,
        "risk_accuracy": 0.2917,
        "api_error_rate": 0.0,
        "type_accuracy": 0.875
      },
      "r4_fresh_holdout": {
        "case_count": 40,
        "valid": 40,
        "accuracy": 0.95,
        "fraud_precision": 0.9167,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9565,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 0.75,
        "risk_accuracy": 0.775,
        "api_error_rate": 0.0,
        "type_accuracy": 0.95
      },
      "r5_final_holdout": {
        "case_count": 47,
        "valid": 47,
        "accuracy": 0.9574,
        "fraud_precision": 0.9259,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9615,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.7143,
        "risk_accuracy": 0.8936,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9574
      }
    },
    "Auto-R3": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.9459,
        "fraud_precision": 0.9167,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9565,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 0.7895,
        "risk_accuracy": 0.7207,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9369
      },
      "paired_24": {
        "case_count": 24,
        "valid": 24,
        "accuracy": 0.9167,
        "fraud_precision": 0.8889,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9412,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.875,
        "risk_accuracy": 0.2917,
        "api_error_rate": 0.0,
        "type_accuracy": 0.875
      },
      "r4_fresh_holdout": {
        "case_count": 40,
        "valid": 40,
        "accuracy": 0.95,
        "fraud_precision": 0.9167,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9565,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 0.75,
        "risk_accuracy": 0.775,
        "api_error_rate": 0.0,
        "type_accuracy": 0.95
      },
      "r5_final_holdout": {
        "case_count": 47,
        "valid": 47,
        "accuracy": 0.9574,
        "fraud_precision": 0.9259,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9615,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.7143,
        "risk_accuracy": 0.8936,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9574
      }
    },
    "Auto-R4": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.964,
        "fraud_precision": 0.9815,
        "fraud_recall": 0.9636,
        "fraud_f1": 0.9725,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.7838,
        "api_error_rate": 0.0,
        "type_accuracy": 0.8649
      },
      "paired_24": {
        "case_count": 24,
        "valid": 24,
        "accuracy": 0.9583,
        "fraud_precision": 1.0,
        "fraud_recall": 1.0,
        "fraud_f1": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.375,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9167
      },
      "r4_fresh_holdout": {
        "case_count": 40,
        "valid": 40,
        "accuracy": 0.95,
        "fraud_precision": 0.9545,
        "fraud_recall": 0.9545,
        "fraud_f1": 0.9545,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.9,
        "api_error_rate": 0.0,
        "type_accuracy": 0.7
      },
      "r5_final_holdout": {
        "case_count": 47,
        "valid": 47,
        "accuracy": 0.9787,
        "fraud_precision": 1.0,
        "fraud_recall": 0.96,
        "fraud_f1": 0.9796,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.8936,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9787
      }
    },
    "Auto-R5": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.964,
        "fraud_precision": 0.9815,
        "fraud_recall": 0.9636,
        "fraud_f1": 0.9725,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.7838,
        "api_error_rate": 0.0,
        "type_accuracy": 0.8649
      },
      "paired_24": {
        "case_count": 24,
        "valid": 24,
        "accuracy": 0.9583,
        "fraud_precision": 1.0,
        "fraud_recall": 1.0,
        "fraud_f1": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.375,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9167
      },
      "r4_fresh_holdout": {
        "case_count": 40,
        "valid": 40,
        "accuracy": 0.95,
        "fraud_precision": 0.9545,
        "fraud_recall": 0.9545,
        "fraud_f1": 0.9545,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.9,
        "api_error_rate": 0.0,
        "type_accuracy": 0.7
      },
      "r5_final_holdout": {
        "case_count": 47,
        "valid": 47,
        "accuracy": 0.9787,
        "fraud_precision": 1.0,
        "fraud_recall": 0.96,
        "fraud_f1": 0.9796,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.8936,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9787
      }
    }
  }
}
```
