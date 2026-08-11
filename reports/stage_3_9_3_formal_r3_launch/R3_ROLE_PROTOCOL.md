# R3 ROLE PROTOCOL

```json
{
  "round": "R3",
  "formal_round_index": 1,
  "complete_closed_loop_required": true,
  "roles": [
    {
      "role": "Human Protocol Owner",
      "duties": [
        "定义六赛道、安全边界和验收门槛",
        "不编写Auto Skill内容"
      ]
    },
    {
      "role": "Challenger",
      "input_agent": "Auto-R2-Calibrated-Base",
      "duties": [
        "按六赛道冻结配额生成Probe与Rubric",
        "不得读取24条隔离验证题或正式测试正文"
      ]
    },
    {
      "role": "Data Judge A/B",
      "independent": true,
      "duties": [
        "独立审核题目、标签、证据、现实性和边界",
        "双方均通过才进入发现集",
        "争议题不得直接用于Skill生成"
      ]
    },
    {
      "role": "Reasoner",
      "agent": "Auto-R2-Calibrated-Base",
      "rejected_skills_loaded": false,
      "outputs": [
        "fraud_judgment",
        "transaction_risk",
        "recommended_intervention",
        "evidence",
        "missing_information",
        "follow_up_questions"
      ]
    },
    {
      "role": "Error Judge A/B",
      "independent": true,
      "duties": [
        "排除坏题、标签争议、API错误和表达差异",
        "双方确认失败才进入聚类"
      ]
    },
    {
      "role": "Failure Clusterer",
      "cluster_key": "banking_track + root_cause",
      "surface_fraud_type_only_forbidden": true,
      "insufficient_cluster_action": "observe"
    },
    {
      "role": "Skill Proposer",
      "visible_data": [
        "confirmed_failures",
        "failure_analysis"
      ],
      "hidden_data": [
        "paired_boundary_validation",
        "formal_test"
      ],
      "operations": [
        "add",
        "revise",
        "split",
        "merge",
        "observe",
        "reject"
      ]
    },
    {
      "role": "Skill Generator",
      "duties": [
        "生成结构化候选Skill并保存来源、模型、提示词和版本",
        "不得自行宣布有效"
      ],
      "validation_visible": false
    },
    {
      "role": "Skill Critic",
      "checks": [
        "过度概括",
        "关键词过拟合",
        "正常误伤",
        "诈骗漏报",
        "边界模糊",
        "权限越界",
        "重复Skill"
      ]
    },
    {
      "role": "Validation Agent",
      "datasets": [
        "unseen_fraud",
        "unseen_normal",
        "unseen_insufficient",
        "paired_24",
        "historical_replay"
      ],
      "outputs": [
        "fixed_errors",
        "new_errors",
        "safety_gates"
      ]
    },
    {
      "role": "Skill Manager",
      "decisions": [
        "accept",
        "revise",
        "observe",
        "reject"
      ],
      "rollback_required": true,
      "failed_skill_enters_auto_r3": false
    }
  ]
}
```
