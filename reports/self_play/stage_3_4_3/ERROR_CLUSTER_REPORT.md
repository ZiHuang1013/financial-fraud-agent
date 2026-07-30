# 错误簇报告

[
  {
    "cluster_id": "ERR-CLUSTER-001",
    "cluster_name": "false insufficient",
    "root_cause": "false_insufficient",
    "error_types": [
      "false_insufficient",
      "ignored_verified_normal_evidence"
    ],
    "case_ids": [
      "S342-B-0054",
      "S342-D-0131",
      "S342-E-0162"
    ],
    "curriculum_ids": [
      "B",
      "D",
      "E"
    ],
    "labels_involved": [
      "normal"
    ],
    "fraud_types_involved": [
      "normal"
    ],
    "common_failure_pattern": "模型在3条不同案例中重复出现false_insufficient",
    "decisive_signals_missed": [],
    "counter_signals_ignored": [],
    "why_base_failed": "已有视频和当面交叉确认及实名收款账户，属于强正常证据；Solver过度依赖“未通过独立官方渠道确认身份”，把正常判成了不足。",
    "possible_skill_direction": "false_insufficient",
    "risk_of_overfitting": "案例表述较相似时可能记忆模板",
    "risk_of_false_positive": "规则过宽可能伤害正常或信息不足案例",
    "recommended_next_action": "extract_candidate_skill",
    "priority": "medium",
    "eligible_for_skill": true
  },
  {
    "cluster_id": "ERR-CLUSTER-002",
    "cluster_name": "insufficient boundary failure",
    "root_cause": "insufficient_boundary_failure",
    "error_types": [
      "false_insufficient",
      "false_normal",
      "ignored_verified_normal_evidence",
      "insufficient_boundary_failure"
    ],
    "case_ids": [
      "S342-B-0064",
      "S342-B-0069",
      "S342-B-0072",
      "S342-C-0104",
      "S342-C-0107",
      "S342-D-0133",
      "S342-D-0134",
      "S342-D-0135",
      "S342-D-0136",
      "S342-D-0137",
      "S342-D-0138",
      "S342-D-0139",
      "S342-D-0140",
      "S342-D-0141",
      "S342-D-0144",
      "S342-E-0166",
      "S342-E-0173",
      "S342-E-0175",
      "S342-E-0176"
    ],
    "curriculum_ids": [
      "B",
      "C",
      "D",
      "E"
    ],
    "labels_involved": [
      "insufficient",
      "normal"
    ],
    "fraud_types_involved": [
      "insufficient",
      "normal"
    ],
    "common_failure_pattern": "模型在19条不同案例中重复出现insufficient_boundary_failure",
    "decisive_signals_missed": [],
    "counter_signals_ignored": [],
    "why_base_failed": "仅有来源不明的海报和看不清二维码去向，缺少可核验身份、具体操作要求、链接或收款主体，证据不足以直接定诈。",
    "possible_skill_direction": "insufficient_boundary_failure",
    "risk_of_overfitting": "案例表述较相似时可能记忆模板",
    "risk_of_false_positive": "规则过宽可能伤害正常或信息不足案例",
    "recommended_next_action": "extract_candidate_skill",
    "priority": "high",
    "eligible_for_skill": true
  },
  {
    "cluster_id": "ERR-CLUSTER-003",
    "cluster_name": "wrong fraud type",
    "root_cause": "wrong_fraud_type",
    "error_types": [
      "wrong_fraud_type"
    ],
    "case_ids": [
      "S342-E-0147"
    ],
    "curriculum_ids": [
      "E"
    ],
    "labels_involved": [
      "fraud"
    ],
    "fraud_types_involved": [
      "ticket_game_virtual_goods"
    ],
    "common_failure_pattern": "模型在1条不同案例中重复出现wrong_fraud_type",
    "decisive_signals_missed": [],
    "counter_signals_ignored": [],
    "why_base_failed": "Solver正确识别为欺诈，但子类型归类错误，标准设计为ticket_game_virtual_goods，而solver输出为other_fraud。",
    "possible_skill_direction": "证据不足，暂不提取Skill",
    "risk_of_overfitting": "案例表述较相似时可能记忆模板",
    "risk_of_false_positive": "规则过宽可能伤害正常或信息不足案例",
    "recommended_next_action": "collect_more_cases",
    "priority": "low",
    "eligible_for_skill": false
  }
]
