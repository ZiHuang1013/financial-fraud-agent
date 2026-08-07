# ROUND2 PLANNER REPORT

```json
{
  "round_id": "SELF-EVO-R2",
  "review_basis": "five_model_consensus",
  "frozen_error_count": 6,
  "priority_clusters": [
    {
      "cluster_id": "ERR-CLUSTER-001",
      "case_count": 4,
      "root_cause": "把模糊风险提示过早判为诈骗",
      "generation_priority": "high"
    }
  ],
  "root_causes": [
    "风险词过度反应",
    "信息不足边界失守"
  ],
  "skill_actions": [
    {
      "skill_id": "CAND-SK-007",
      "action": "revise"
    },
    {
      "skill_id": "CAND-SK-008",
      "action": "merge_into_007"
    }
  ],
  "targeted_generation_plan": {
    "count": 48
  },
  "control_generation_plan": {
    "count": 18
  },
  "stop_conditions": [
    "budget_90_percent"
  ]
}
```
