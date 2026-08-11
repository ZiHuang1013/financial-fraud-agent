# R3正式输入冻结

```json
{
  "base": {
    "agent_version": "Auto-R2-Calibrated-Base",
    "base_agent": "Auto-R2-SAFE-INHERIT",
    "behavior_equivalent_to": "Auto-R2-SAFE-INHERIT",
    "new_skill_count": 0,
    "inherited_accepted_skills": [],
    "rejected_skills_included": false,
    "historical_rejected_skill_decisions": [
      {
        "skill_id": "AUTO-SK-R1-001",
        "round": "R1",
        "decision": "observe",
        "restore_to_calibrated_base": false,
        "reason": "R2标签校准不涉及R1案例；不得因证据不足恢复旧Skill"
      },
      {
        "skill_id": "AUTO-SK-R1-002",
        "round": "R1",
        "decision": "reject",
        "restore_to_calibrated_base": false,
        "reason": "R2标签校准不涉及R1案例；不得因证据不足恢复旧Skill"
      },
      {
        "skill_id": "AUTO-SK-R2-001",
        "round": "R2",
        "decision": "reject",
        "restore_to_calibrated_base": false,
        "reason": "5条纠正案例使该Skill的失败来源大幅失效；其隔离验证仍为修复0、新增9错并新增明确诈骗漏报1，违反安全硬门槛"
      }
    ],
    "boundary_policy_version": "e65f953ab62af44994e5fe6847ae2b9ce67a4acf17f275f3ca9c18241671e79c",
    "calibrated_label_override_version": "stage3.9.2.2-v1",
    "historical_replay_version": "94c2ebf2883a202a7465f3e6cabfdb048a5a44c2ef58cb572b58c910090af5b1",
    "six_track_protocol_version": "stage3.9.2.2-v1",
    "paired_validation_manifest_version": "166e63d6493e9899e88ffc0057bec3fceb59920fc64602ea3391ab5302df3baa",
    "formal_test_read": false,
    "created_by": "deterministic_no_api_calibration"
  },
  "handoff": {
    "r3_ready": true,
    "input_agent": "Auto-R2-Calibrated-Base",
    "formal_round_number": 1,
    "human_defines_tracks_agent_discovers_skills": true,
    "track_statuses": {
      "T01": "capability_gap_confirmed",
      "T02": "evidence_insufficient",
      "T03": "capability_gap_confirmed",
      "T04": "capability_gap_confirmed",
      "T05": "capability_gap_confirmed",
      "T06": "evidence_insufficient"
    },
    "confirmed_failure_case_ids": [
      "S392-M1-03",
      "S392-M1-09",
      "S392-M2-02",
      "S392-M3-09"
    ],
    "excluded_boundary_error_case_ids": [
      "S392-M1-06",
      "S392-M3-03",
      "S392-M3-06",
      "S392-M4-03",
      "S392-M4-07"
    ],
    "paired_validation_case_count": 24,
    "paired_validation_visible_to_proposer": false,
    "auto_skill_generation_required_from_confirmed_failures_only": true
  },
  "quota": {
    "T01": {
      "track_name": "身份与授权",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1
    },
    "T02": {
      "track_name": "账户与凭证",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1
    },
    "T03": {
      "track_name": "支付与转账",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1
    },
    "T04": {
      "track_name": "信贷与征信",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1
    },
    "T05": {
      "track_name": "投资与财富",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1
    },
    "T06": {
      "track_name": "平台与数字渠道",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1
    }
  },
  "gates": {
    "min_unseen_fixes": 1,
    "fixes_must_exceed_new_errors": true,
    "max_new_clear_fraud_misses": 0,
    "max_new_severe_normal_blocks": 0,
    "high_risk_recall_must_not_decline": true,
    "paired_24_must_not_materially_degrade": true,
    "historical_replay_must_not_materially_degrade": true,
    "requires_applicable_conditions": true,
    "requires_non_applicable_conditions": true,
    "requires_normal_protection": true,
    "requires_targeted_questions_for_insufficient": true,
    "forbidden_broad_pattern": "证据不足就统一降级"
  }
}
```
