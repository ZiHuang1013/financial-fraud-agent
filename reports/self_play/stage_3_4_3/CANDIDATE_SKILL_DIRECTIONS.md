# 候选Skill方向

[
  {
    "candidate_direction_id": "DIR-SK-001",
    "source_cluster_ids": [
      "ERR-CLUSTER-001"
    ],
    "working_title": "false insufficient",
    "problem_to_solve": "模型在3条不同案例中重复出现false_insufficient",
    "minimum_supporting_cases": 3,
    "positive_cases": [],
    "negative_boundary_cases": [],
    "normal_protection_cases": [
      "S342-B-0054",
      "S342-D-0131",
      "S342-E-0162"
    ],
    "insufficient_protection_cases": [],
    "expected_behavior_change": "减少false_insufficient类重复错误",
    "known_risks": [
      "案例表述较相似时可能记忆模板",
      "规则过宽可能伤害正常或信息不足案例"
    ],
    "recommended_for_stage_3_4_4": true
  },
  {
    "candidate_direction_id": "DIR-SK-002",
    "source_cluster_ids": [
      "ERR-CLUSTER-002"
    ],
    "working_title": "insufficient boundary failure",
    "problem_to_solve": "模型在19条不同案例中重复出现insufficient_boundary_failure",
    "minimum_supporting_cases": 19,
    "positive_cases": [],
    "negative_boundary_cases": [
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
      "S342-E-0173",
      "S342-E-0175",
      "S342-E-0176"
    ],
    "normal_protection_cases": [
      "S342-E-0166"
    ],
    "insufficient_protection_cases": [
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
      "S342-E-0173",
      "S342-E-0175",
      "S342-E-0176"
    ],
    "expected_behavior_change": "减少insufficient_boundary_failure类重复错误",
    "known_risks": [
      "案例表述较相似时可能记忆模板",
      "规则过宽可能伤害正常或信息不足案例"
    ],
    "recommended_for_stage_3_4_4": true
  }
]

优先级建议：先开发“信息不足三分类边界”，因为它覆盖19条确认错误；再开发“充分正常证据保护”，覆盖3条跨课程案例。二手交易诈骗子类型仅1条，先补充案例，不提取Skill。
