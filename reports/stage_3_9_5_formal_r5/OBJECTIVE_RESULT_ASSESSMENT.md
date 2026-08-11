# R5 客观结果评估

## 白话结论

R5 的完整自进化流程已经跑通，但本轮自动提出的新 Skill 没有通过独立留出集，因此没有进入正式技能库。系统按预先冻结的规则回退并保留 Auto-R4，避免“为了增加 Skill 数量而让模型变差”。这属于有效的受控进化结果，而不是接口中断或流程失败。

## 关键发现

- Challenger 生成 36 条新压力案例，覆盖 6 条银行业务赛道；双 Data Judge 最终接受 36 条。
- Auto-R4 相比无 Skill：准确率由 83.33% 提升到 94.29%，诈骗 F1 由 80.00% 提升到 92.31%，信息不足识别率由 58.33% 提升到 91.67%。
- Auto-R4 在压力集上修复 4 条、引入 1 条新错误，净改善 3 条；诈骗召回率保持 100%。其中一次批量返回缺项使接口错误率为 2.78%，不能把它解释为分类错误。
- R5 自动提出并生成 1 个候选 Skill。它在 47 条校准集上达到 100% 三分类准确率，但在另一组完全独立的 47 条留出集上把诈骗召回率从 80% 降至 52%，新增 8 条诈骗漏判，因此被严格拒绝。
- Auto-R5 的有效行为等同 Auto-R4，正式保留 `AUTO-SK-R4-001@1.0.1`。正式封存测试集未被读取。
- 本轮共 97 次 API 调用，接口失败 0 次，估算费用 2.1954 元。

## 专业判断

这一结果说明现有 Auto-R4 Skill 确实能改善三分类边界，但继续把边界规则写得更强会过度偏向“信息不足”，从而漏掉已经存在明确诈骗结构的案例。R5 的拒绝机制成功拦住了这种过拟合。下一步不应继续针对同一候选反复修改，而应进入 Cross-Time Replay，在统一回放集上比较校准起点、Auto-R3、Auto-R4 和 Auto-R5，并选出 Auto-Best；随后再开发 Skill 路由器。

## 机器可核验摘要

```json
{
  "stage": "3.9.5-formal-r5",
  "status": "completed",
  "closed_loop_completed": true,
  "input_agent": "Auto-R4",
  "output_agent": "Auto-R5",
  "generated_cases": 36,
  "dual_judge_accepted": 36,
  "no_skill_metrics": {
    "case_count": 36,
    "valid": 36,
    "accuracy": 0.8333,
    "fraud_precision": 0.6667,
    "fraud_recall": 1.0,
    "fraud_f1": 0.8,
    "normal_false_positive_rate": 0.0833,
    "insufficient_accuracy": 0.5833,
    "risk_accuracy": 0.8611,
    "api_error_rate": 0.0
  },
  "auto_r4_metrics": {
    "case_count": 36,
    "valid": 35,
    "accuracy": 0.9429,
    "fraud_precision": 0.8571,
    "fraud_recall": 1.0,
    "fraud_f1": 0.9231,
    "normal_false_positive_rate": 0.0909,
    "insufficient_accuracy": 0.9167,
    "risk_accuracy": 0.8571,
    "api_error_rate": 0.0278
  },
  "auto_r4_stress_comparison": {
    "case_count": 36,
    "base_metrics": {
      "case_count": 36,
      "valid": 36,
      "accuracy": 0.8333,
      "fraud_precision": 0.6667,
      "fraud_recall": 1.0,
      "fraud_f1": 0.8,
      "normal_false_positive_rate": 0.0833,
      "insufficient_accuracy": 0.5833,
      "risk_accuracy": 0.8611,
      "api_error_rate": 0.0
    },
    "skill_metrics": {
      "case_count": 36,
      "valid": 35,
      "accuracy": 0.9429,
      "fraud_precision": 0.8571,
      "fraud_recall": 1.0,
      "fraud_f1": 0.9231,
      "normal_false_positive_rate": 0.0909,
      "insufficient_accuracy": 0.9167,
      "risk_accuracy": 0.8571,
      "api_error_rate": 0.0278
    },
    "base_type_accuracy": 0.0,
    "skill_type_accuracy": 0.0,
    "base_risk_accuracy": 0.8611,
    "skill_risk_accuracy": 0.8611,
    "intervention_accuracy_status": "not_independently_human_gold",
    "fixed_errors": 4,
    "new_errors": 1,
    "net_improvement": 3,
    "target_isolated_fixes": 0,
    "new_clear_fraud_misses": 0,
    "new_severe_normal_errors": 1,
    "fixed_case_ids": [
      "FR5-T01-02",
      "FR5-T02-02",
      "FR5-T02-06",
      "FR5-T06-06"
    ],
    "new_error_case_ids": [
      "FR5-T02-04"
    ],
    "api_error_rate": 0.027777777777777776
  },
  "r5_confirmed_failures": 1,
  "combined_confirmed_failures": 20,
  "failure_clusters": 1,
  "proposer_operations": 1,
  "candidate_skills": 1,
  "critic_allowed": 1,
  "accepted_new_skills": 0,
  "active_skill_ids": [
    "AUTO-SK-R4-001@1.0.1"
  ],
  "result_status": "safe_inherit_auto_r4",
  "formal_test_read": false,
  "cost_latency": {
    "api_calls": 97,
    "api_failures": 0,
    "input_tokens": 191033,
    "output_tokens": 239798,
    "estimated_cost_yuan": 2.1954,
    "average_latency_ms": 42988.2
  },
  "cost_cap_yuan": 5.0,
  "objective_note": "R5为正式第三轮受控实验；Cross-Time Replay前不宣称Auto-R5必然最优。"
}
```
