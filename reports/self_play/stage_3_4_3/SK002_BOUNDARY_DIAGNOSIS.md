# SK002边界诊断

{
  "base": {
    "count": 30,
    "valid_outputs": 30,
    "accuracy": 0.6333,
    "fraud_precision": 0.625,
    "fraud_recall": 1.0,
    "fraud_f1": 0.7692,
    "normal_accuracy": 0.9,
    "insufficient_accuracy": 0.0,
    "false_positive_rate": 0.3,
    "false_negative_rate": 0.0,
    "false_normal": 4,
    "fraud_type_accuracy": 0.6333,
    "risk_level_accuracy": 0.8,
    "evidence_grounding_rate": 1.0,
    "multi_turn_accuracy": 0.6667,
    "single_turn_accuracy": 0.625,
    "api_errors": 0,
    "parse_errors": 0
  },
  "sk002": {
    "count": 30,
    "valid_outputs": 30,
    "accuracy": 0.8,
    "fraud_precision": 1.0,
    "fraud_recall": 1.0,
    "fraud_f1": 1.0,
    "normal_accuracy": 1.0,
    "insufficient_accuracy": 0.4,
    "false_positive_rate": 0.0,
    "false_negative_rate": 0.0,
    "false_normal": 6,
    "fraud_type_accuracy": 0.8,
    "risk_level_accuracy": 0.7333,
    "evidence_grounding_rate": 1.0,
    "multi_turn_accuracy": 0.6667,
    "single_turn_accuracy": 0.8333,
    "api_errors": 0,
    "parse_errors": 0
  },
  "both_correct": 19,
  "improved": 3,
  "both_wrong": 8,
  "net_improvement": 3,
  "base_false_normal": 4,
  "sk002_false_normal": 6
}

结论：SK002有局部收益，但副作用仍在。它消除了课程D中把信息不足直接判成诈骗的部分过激判断，却把其中一些案例进一步推成normal，所以false normal从4条增至6条。后续应先做按需路由和边界保护，不能对全部案例无条件注入。
