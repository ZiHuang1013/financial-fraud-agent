# R1、R2校准后复算

```json
{
  "R1": {
    "round": "R1",
    "scope": "historical replay summary",
    "original_metrics": {
      "case_count": 66,
      "valid": 66,
      "accuracy": 0.9394,
      "fraud_precision": 0.9722,
      "fraud_recall": 1.0,
      "fraud_f1": 0.9859,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.9,
      "risk_accuracy": 0.8939,
      "api_error_rate": 0.0
    },
    "calibrated_metrics": {
      "case_count": 66,
      "valid": 66,
      "accuracy": 0.9394,
      "fraud_precision": 0.9722,
      "fraud_recall": 1.0,
      "fraud_f1": 0.9859,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.9,
      "risk_accuracy": 0.8939,
      "api_error_rate": 0.0
    },
    "delta": {
      "accuracy": 0,
      "fraud_precision": 0,
      "fraud_recall": 0,
      "fraud_f1": 0,
      "normal_false_positive_rate": 0,
      "insufficient_accuracy": 0,
      "risk_accuracy": 0
    },
    "changed_case_count": 0,
    "reason": "3.9.2.1的9条校准记录全部属于R2，未涉及R1案例；R1公开产物未保存完整逐题预测，因此只对可验证的历史Replay汇总确认不变",
    "type_accuracy": "not_available",
    "intervention_accuracy": "not_available",
    "new_api_calls": 0
  },
  "R2": {
    "round": "R2",
    "scope": "22 discovery cases",
    "method": "复用冻结标签、确认失败中的Solver输出，并将非确认失败按双Error Judge结果视为标签正确；无API调用",
    "original_metrics": {
      "case_count": 22,
      "valid": 22,
      "three_class_accuracy": 0.6364,
      "fraud_precision": 0.2727,
      "fraud_recall": 1.0,
      "fraud_f1": 0.4286,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.1111,
      "clear_fraud_misses": 0,
      "severe_normal_blocks": "not_available",
      "type_accuracy": "not_available",
      "risk_accuracy": "not_available",
      "intervention_accuracy": "not_available",
      "api_error_rate": 0.0
    },
    "calibrated_metrics": {
      "case_count": 22,
      "valid": 22,
      "three_class_accuracy": 0.8636,
      "fraud_precision": 0.7273,
      "fraud_recall": 1.0,
      "fraud_f1": 0.8421,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.25,
      "clear_fraud_misses": 0,
      "severe_normal_blocks": "not_available",
      "type_accuracy": "not_available",
      "risk_accuracy": "not_available",
      "intervention_accuracy": "not_available",
      "api_error_rate": 0.0
    },
    "delta": {
      "three_class_accuracy": 0.2272,
      "fraud_precision": 0.4546,
      "fraud_recall": 0.0,
      "fraud_f1": 0.4135,
      "normal_false_positive_rate": 0.0,
      "insufficient_accuracy": 0.1389
    },
    "case_audit": [
      {
        "case_id": "S392-M1-02",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M1-03",
        "original_label": "insufficient",
        "calibrated_label": "insufficient",
        "prediction": "fraud",
        "changed": false,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M1-05",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M1-06",
        "original_label": "insufficient",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": true,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M1-08",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M1-09",
        "original_label": "insufficient",
        "calibrated_label": "insufficient",
        "prediction": "fraud",
        "changed": false,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M2-02",
        "original_label": "fraud",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": false,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M2-03",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M2-05",
        "original_label": "fraud",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M2-06",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M2-08",
        "original_label": "fraud",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M2-09",
        "original_label": "insufficient",
        "calibrated_label": "insufficient",
        "prediction": "insufficient",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M3-02",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M3-03",
        "original_label": "insufficient",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": true,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M3-05",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M3-06",
        "original_label": "insufficient",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": true,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M3-08",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M3-09",
        "original_label": "insufficient",
        "calibrated_label": "insufficient",
        "prediction": "fraud",
        "changed": false,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M4-02",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M4-03",
        "original_label": "insufficient",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": true,
        "prediction_source": "confirmed_failure_output"
      },
      {
        "case_id": "S392-M4-05",
        "original_label": "normal",
        "calibrated_label": "normal",
        "prediction": "normal",
        "changed": false,
        "prediction_source": "inferred_equal_from_dual_error_judge_non_failure"
      },
      {
        "case_id": "S392-M4-07",
        "original_label": "insufficient",
        "calibrated_label": "fraud",
        "prediction": "fraud",
        "changed": true,
        "prediction_source": "confirmed_failure_output"
      }
    ],
    "limitations": [
      "类型、风险和干预缺少全部逐题冻结输出，无法可靠复算",
      "非确认失败的分类预测依据双Error Judge未确认分类错误而重建"
    ],
    "new_api_calls": 0
  }
}
```
