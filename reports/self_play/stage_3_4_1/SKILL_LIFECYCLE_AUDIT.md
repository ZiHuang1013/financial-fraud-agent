# Skill生命周期审计

```json
{
  "skills": [
    {
      "skill_id": "SK002",
      "version": "2.0.0",
      "status": "accepted",
      "registry_status_source": "stage34 candidate_registry",
      "file_metadata_status": "candidate",
      "metadata_inconsistency": true,
      "path": "data/skills/SK002_v2.json",
      "sha256": "ad3f83a35dad7d8f86bd43cc212f5a16488d4c7875a74ad42c166dac5f362dc7",
      "default_loaded_in_stage34": true,
      "route_tags": [
        "impersonation",
        "verification",
        "hard_risk"
      ],
      "known_risk": "无条件加载会干扰normal/insufficient边界；本阶段不修改正式文件。",
      "recommendation": "accepted状态保持，但未来由Router限域激活；另行修复文件元数据状态不一致。"
    },
    {
      "skill_id": "CAND-SK-003",
      "version": "0.2.0",
      "status": "candidate",
      "decision": "revise_for_next_round",
      "default_loaded": false,
      "old_holdout_reusable": false
    },
    {
      "skill_id": "CAND-SK-004",
      "version": "0.1.0",
      "status": "candidate",
      "development_gate_passed": false,
      "decision": "revise_for_next_round",
      "holdout_allowed": false,
      "default_loaded": false,
      "recommendation": "先审查与SK002重叠；更适合作为子规则或Router边界，暂不扩展。"
    },
    {
      "skill_id": "CAND-SK-006",
      "version": "0.1.0",
      "status": "candidate",
      "development_gate_passed": true,
      "holdout_gate_first_result": true,
      "holdout_protocol_valid": false,
      "decision": "blocked_by_engineering_error",
      "default_loaded": false,
      "old_holdout_reusable": false,
      "recommendation": "如继续必须创建0.2.0并使用全新独立Holdout。"
    }
  ],
  "accepted_skills": [
    "SK002"
  ],
  "new_or_promoted_in_stage341": []
}
```
