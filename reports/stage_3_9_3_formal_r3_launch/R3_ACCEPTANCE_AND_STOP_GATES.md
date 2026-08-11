# R3 ACCEPTANCE AND STOP GATES

```json
{
  "acceptance": {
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
    "forbidden_broad_pattern": "证据不足就统一降级",
    "paired_validation_must_not_materially_degrade": true,
    "applicable_conditions_required": true,
    "non_applicable_conditions_required": true,
    "normal_business_protection_required": true,
    "targeted_questions_for_insufficient_required": true,
    "source_lineage_required": true,
    "independent_critic_required": true,
    "rollback_target_required": true,
    "gates_must_not_be_lowered_to_force_skill": true
  },
  "stop": {
    "max_candidate_skills": 3,
    "max_revisions_per_candidate": 1,
    "conditions": [
      "API费用达到本轮上限",
      "连续接口失败达到阈值",
      "正式测试泄漏风险",
      "24条隔离验证数据泄漏",
      "输入Agent或冻结文件哈希变化",
      "六赛道配额未满足",
      "双Judge协议被绕过",
      "候选Skill出现明确诈骗漏报",
      "工作树出现无关或不可解释修改"
    ],
    "no_reliable_cluster_may_yield_zero_skill": true,
    "do_not_expand_data_to_chase_skill_count": true
  }
}
```
