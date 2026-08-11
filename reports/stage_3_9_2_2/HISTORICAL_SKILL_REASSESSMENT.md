# 历史候选Skill复判

```json
[
  {
    "skill_id": "AUTO-SK-R1-001",
    "round": "R1",
    "original_decision": "rejected_or_observed",
    "original_fixed_errors": 6,
    "calibrated_fixed_errors": 6,
    "original_new_errors": 4,
    "calibrated_new_errors": 4,
    "affected_by_boundary_correction": false,
    "new_clear_fraud_misses": 3,
    "new_severe_normal_errors": 0,
    "paired_24_validation": "not_run_historical_evidence_insufficient",
    "calibrated_decision": "observe",
    "reason": "R2标签校准不涉及R1案例；不得因证据不足恢复旧Skill"
  },
  {
    "skill_id": "AUTO-SK-R1-002",
    "round": "R1",
    "original_decision": "rejected_or_observed",
    "original_fixed_errors": 0,
    "calibrated_fixed_errors": 0,
    "original_new_errors": 0,
    "calibrated_new_errors": 0,
    "affected_by_boundary_correction": false,
    "new_clear_fraud_misses": 0,
    "new_severe_normal_errors": 0,
    "paired_24_validation": "not_run_historical_evidence_insufficient",
    "calibrated_decision": "reject",
    "reason": "R2标签校准不涉及R1案例；不得因证据不足恢复旧Skill"
  },
  {
    "skill_id": "AUTO-SK-R2-001",
    "round": "R2",
    "original_decision": "observe_or_reject",
    "original_fixed_errors": 0,
    "calibrated_fixed_errors": 0,
    "original_new_errors": 9,
    "calibrated_new_errors": 9,
    "affected_by_boundary_correction": true,
    "affected_source_case_ids": [
      "S392-M1-06",
      "S392-M3-03",
      "S392-M3-06",
      "S392-M4-03",
      "S392-M4-07"
    ],
    "invalidated_source_count": 5,
    "new_clear_fraud_misses": 1,
    "new_severe_normal_errors": 0,
    "paired_24_validation": "not_run_historical_evidence_insufficient",
    "calibrated_decision": "reject",
    "reason": "5条纠正案例使该Skill的失败来源大幅失效；其隔离验证仍为修复0、新增9错并新增明确诈骗漏报1，违反安全硬门槛"
  }
]
```
