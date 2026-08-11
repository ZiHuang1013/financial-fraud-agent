# Router-Auto 客观结果评估

## 白话结论

路由器开发成功。它不是新的聊天平台，而是Agent后台的Skill分诊模块：先检查输入中有没有明确硬风险、可靠正常闭环或关键事实缺失，再决定是否加载 `AUTO-SK-R4-001@1.0.1`。

在111条冻结Replay案例的三次多数票输出上：

- 不加载Skill：准确率94.59%，诈骗召回100%，信息不足准确率78.95%；
- 全局加载Skill：准确率96.40%，但诈骗召回降至96.36%；
- 按需加载Skill：准确率98.20%，诈骗召回保持100%，信息不足准确率达到100%。

按需加载保持正常误报率2.70%不变，风险等级准确率由72.07%提升到76.58%。路由器在111条案例中加载25条（22.52%），修复 `CN-I0009`、`CN-I0013`、`R3PV-F08-I` 和 `SK2-D013` 4条边界错误，没有相对不加载版本引入新的三分类错误，并成功避免全局加载产生的 `CN-F0050`、`CN-F0083` 两条诈骗漏判。

## 专业边界

这是开发Replay上的离线路由选择结果：路由器复用了同一批三次多数票的“无Skill”和“全局Skill”输出，根据路由决定组合结果，因此没有新增API费用和随机波动。它证明路由策略在开发数据上可行，但还不是最终泛化结论。正式封存测试集仍未读取；下一步应冻结路由代码与阈值，然后只运行一次正式测试。

路由器输出完整命中信号、禁止加载原因和审计说明，最大加载数为1。生成式模型仍不能单独执行冻结账户等高风险动作。

```json
{
  "stage": "3.10-router-auto",
  "status": "completed",
  "case_count": 111,
  "three_arm_metrics": {
    "no_skill": {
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
    "all_skill": {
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
    "routed_skill": {
      "overall": {
        "case_count": 111,
        "valid": 111,
        "accuracy": 0.982,
        "fraud_precision": 0.9821,
        "fraud_recall": 1.0,
        "fraud_f1": 0.991,
        "normal_false_positive_rate": 0.027,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.7658,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9459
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
        "accuracy": 0.975,
        "fraud_precision": 0.9565,
        "fraud_recall": 1.0,
        "fraud_f1": 0.9778,
        "normal_false_positive_rate": 0.0714,
        "insufficient_accuracy": 1.0,
        "risk_accuracy": 0.85,
        "api_error_rate": 0.0,
        "type_accuracy": 0.9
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
  "router_gate_passed": true,
  "load_count": 25,
  "load_rate": 0.2252,
  "reason_counts": {
    "hard_risk_priority": 35,
    "missing_decisive_facts": 25,
    "default_safe_no_route": 51
  },
  "new_api_calls": 0,
  "formal_test_read": false,
  "next_stage": "freeze_and_run_formal_test_once"
}
```
