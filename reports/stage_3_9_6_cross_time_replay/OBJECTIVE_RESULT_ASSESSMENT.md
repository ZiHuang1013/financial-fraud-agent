# Cross-Time Replay 客观结果评估

## 最终结论（三次逐案例多数票）

本阶段没有生成或人工修改任何Skill，而是在111条统一Replay案例上比较校准起点、Auto-R3、Auto-R4、Auto-R5及Expert-Seed参考基线。由于第一次结果与R4/R5历史验证方向冲突，按协议追加两次同设置重复回放，以三次逐案例多数票作为稳定性结论。

`AUTO-SK-R4-001@1.0.1` 是有效但有明确适用边界的Skill：它把总准确率从94.59%提高到96.40%，信息不足准确率从78.95%提高到100%，风险等级准确率从72.07%提高到78.38%，正常误报率保持2.70%；但诈骗召回率从100%下降到96.36%，把 `CN-F0050` 和 `CN-F0083` 两条诈骗案例判成信息不足。因此它未通过“全局无条件加载”的金融安全门槛。

最终 `Auto-Best` 默认采用 `Auto-R2-Calibrated-Base`，不全局注入Skill；`AUTO-SK-R4-001@1.0.1` 不被删除，而是作为3.10路由器的正式候选，仅在证据不足边界场景按需加载。这个结果说明路由器不是包装功能，而是解决Skill局部有效、全局可能干扰的必要机制。

三次稳定性详细指标见 `STABILITY_CHECK.md`。本阶段正式封存测试集未读取。

本阶段未生成或修改Skill，只在统一回放集上选择稳定版本。

```json
{
  "stage": "3.9.6-cross-time-replay",
  "status": "completed",
  "replay_case_count": 111,
  "selected_source_version": "Auto-R2-Calibrated-Base",
  "auto_best_active_skill_ids": [],
  "metrics": {
    "Auto-R2-Calibrated-Base": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.982,
        "fraud_precision": 0.9649,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9821,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 0.9474,
        "risk_accuracy": 0.7297,
        "api_error_rate": 0.0,
        "type_accuracy": 0.973
      },
      "paired_24": {
        "case_count": 24,
        "valid": 24,
        "accuracy": 1.0,
        "fraud_precision": 1.0,
        "fraud_recall": 1.0,
        "fraud_f1": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.3333,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9583
      },
      "r4_fresh_holdout": {
        "case_count": 40,
        "valid": 40,
        "accuracy": 0.975,
        "fraud_precision": 0.9565,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9778,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.775,
        "api_error_rate": 0.0,
        "type_accuracy": 0.975
      },
      "r5_final_holdout": {
        "case_count": 47,
        "valid": 47,
        "accuracy": 0.9787,
        "fraud_precision": 0.9615,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9804,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.8571,
        "risk_accuracy": 0.8936,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9787
      }
    },
    "Auto-R3": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.982,
        "fraud_precision": 0.9649,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9821,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 0.9474,
        "risk_accuracy": 0.7297,
        "api_error_rate": 0.0,
        "type_accuracy": 0.973
      },
      "paired_24": {
        "case_count": 24,
        "valid": 24,
        "accuracy": 1.0,
        "fraud_precision": 1.0,
        "fraud_recall": 1.0,
        "fraud_f1": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.3333,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9583
      },
      "r4_fresh_holdout": {
        "case_count": 40,
        "valid": 40,
        "accuracy": 0.975,
        "fraud_precision": 0.9565,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9778,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.775,
        "api_error_rate": 0.0,
        "type_accuracy": 0.975
      },
      "r5_final_holdout": {
        "case_count": 47,
        "valid": 47,
        "accuracy": 0.9787,
        "fraud_precision": 0.9615,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9804,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 0.8571,
        "risk_accuracy": 0.8936,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9787
      }
    },
    "Auto-R4": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.9459,
        "fraud_precision": 0.9811,
        "fraud_recall": 0.9455,
        "fraud_f1": 0.963,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.7748,
        "api_error_rate": 0.0,
        "type_accuracy": 0.8468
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
        "accuracy": 0.9,
        "fraud_precision": 0.9524,
        "fraud_recall": 0.9091,
        "fraud_f1": 0.9302,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.875,
        "api_error_rate": 0.0,
        "type_accuracy": 0.65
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
        "accuracy": 0.9459,
        "fraud_precision": 0.9811,
        "fraud_recall": 0.9455,
        "fraud_f1": 0.963,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.7748,
        "api_error_rate": 0.0,
        "type_accuracy": 0.8468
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
        "accuracy": 0.9,
        "fraud_precision": 0.9524,
        "fraud_recall": 0.9091,
        "fraud_f1": 0.9302,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.875,
        "api_error_rate": 0.0,
        "type_accuracy": 0.65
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
    "Expert-Seed-reference": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.982,
        "fraud_precision": 1.0,
        "fraud_recall": 0.9818,
        "fraud_f1": 0.9908,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.7838,
        "api_error_rate": 0.0,
        "type_accuracy": 0.973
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
        "risk_accuracy": 0.3333,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9167
      },
      "r4_fresh_holdout": {
        "case_count": 40,
        "valid": 40,
        "accuracy": 0.975,
        "fraud_precision": 1.0,
        "fraud_recall": 0.9545,
        "fraud_f1": 0.9767,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.925,
        "api_error_rate": 0.0,
        "type_accuracy": 0.975
      },
      "r5_final_holdout": {
        "case_count": 47,
        "valid": 47,
        "accuracy": 1.0,
        "fraud_precision": 1.0,
        "fraud_recall": 1.0,
        "fraud_f1": 1.0,
        "normal_false_positive_rate": 0.0,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.8936,
        "api_error_rate": 0.0,
        "type_accuracy": 1.0
      }
    }
  },
  "selection": {
    "auto_r4_safety_gate": false,
    "base_score": 0.9804,
    "auto_r4_score": 0.9593,
    "tie_policy": "prefer earliest truly improved version; Auto-R5 is behavior-equivalent to Auto-R4"
  },
  "cost_latency": {
    "api_calls": 58,
    "api_failures": 0,
    "input_tokens": 93294,
    "output_tokens": 142533,
    "estimated_cost_yuan": 1.1351,
    "average_latency_ms": 54196.9
  },
  "cost_cap_yuan": 4.0,
  "formal_test_read": false,
  "next_stage": "3.10-router-auto"
}
```
