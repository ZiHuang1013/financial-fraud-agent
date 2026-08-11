# R3客观结果评估

{
  "stage": "3.9.3-formal-r3",
  "status": "completed",
  "closed_loop_completed": true,
  "input_agent": "Auto-R2-Calibrated-Base",
  "output_agent": "Auto-R3",
  "generated_cases": 36,
  "dual_judge_accepted": 36,
  "reasoner_metrics": {
    "case_count": 36,
    "valid": 35,
    "accuracy": 0.8,
    "fraud_precision": 0.6111,
    "fraud_recall": 1.0,
    "fraud_f1": 0.7586,
    "normal_false_positive_rate": 0.0,
    "insufficient_accuracy": 0.4167,
    "risk_accuracy": 0.8286,
    "api_error_rate": 0.0278
  },
  "confirmed_failures": 8,
  "failure_clusters": 2,
  "proposals": 2,
  "candidate_skills": 0,
  "critic_allowed": 0,
  "accepted_skills": 0,
  "track_metrics": {
    "T01": {
      "accepted_cases": 6,
      "label_distribution": {
        "fraud": 2,
        "normal": 2,
        "insufficient": 2
      },
      "confirmed_failures": 1,
      "accepted_skill_ids": [],
      "status": "capability_gap_confirmed",
      "scope_note": "仅代表本轮受控样本"
    },
    "T02": {
      "accepted_cases": 6,
      "label_distribution": {
        "fraud": 2,
        "normal": 2,
        "insufficient": 2
      },
      "confirmed_failures": 1,
      "accepted_skill_ids": [],
      "status": "capability_gap_confirmed",
      "scope_note": "仅代表本轮受控样本"
    },
    "T03": {
      "accepted_cases": 6,
      "label_distribution": {
        "fraud": 2,
        "normal": 2,
        "insufficient": 2
      },
      "confirmed_failures": 1,
      "accepted_skill_ids": [],
      "status": "capability_gap_confirmed",
      "scope_note": "仅代表本轮受控样本"
    },
    "T04": {
      "accepted_cases": 6,
      "label_distribution": {
        "fraud": 2,
        "normal": 2,
        "insufficient": 2
      },
      "confirmed_failures": 1,
      "accepted_skill_ids": [],
      "status": "capability_gap_confirmed",
      "scope_note": "仅代表本轮受控样本"
    },
    "T05": {
      "accepted_cases": 6,
      "label_distribution": {
        "fraud": 2,
        "normal": 2,
        "insufficient": 2
      },
      "confirmed_failures": 2,
      "accepted_skill_ids": [],
      "status": "capability_gap_confirmed",
      "scope_note": "仅代表本轮受控样本"
    },
    "T06": {
      "accepted_cases": 6,
      "label_distribution": {
        "fraud": 2,
        "normal": 2,
        "insufficient": 2
      },
      "confirmed_failures": 2,
      "accepted_skill_ids": [],
      "status": "capability_gap_confirmed",
      "scope_note": "仅代表本轮受控样本"
    }
  },
  "formal_test_read": false,
  "cost_latency": {
    "api_calls": 69,
    "api_failures": 0,
    "input_tokens": 97871,
    "output_tokens": 143482,
    "estimated_cost_yuan": 1.4253,
    "average_latency_ms": 34795.1,
    "p95_latency_ms": 104100
  },
  "cost_cap_yuan": 5.0,
  "limitations": [
    "受控合成小样本不能代表生产总体性能",
    "赛道覆盖不强制每赛道产生Skill",
    "正式测试集尚未使用"
  ]
}

本轮为受控小样本自进化实验，证明流程与候选规则的局部收益，不代表生产环境总体性能。未通过门槛的Skill不进入Auto-R3。
