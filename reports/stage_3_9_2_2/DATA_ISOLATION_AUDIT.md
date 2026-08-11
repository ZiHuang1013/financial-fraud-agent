# 数据隔离审计

```json
{
  "discovery": {
    "challenger": true,
    "reasoner": true,
    "judge": true,
    "proposer_only_if_confirmed_failure": true
  },
  "skill_generation": {
    "allowed_content": "双Error Judge确认的真实错误及其分析"
  },
  "isolated_validation": {
    "reasoner": true,
    "judge": true,
    "challenger": false,
    "proposer": false,
    "generator": false,
    "skill_generation": false
  },
  "historical_replay": {
    "validation_only": true,
    "bulk_skill_generation": false
  },
  "formal_test": {
    "body_read": false,
    "run_before_final_freeze": false
  },
  "paired_24": {
    "allowed_for_challenger": false,
    "allowed_for_reasoner_validation": true,
    "allowed_for_judge_validation": true,
    "allowed_for_proposer": false,
    "allowed_for_generator": false,
    "allowed_for_skill_generation": false,
    "formal_test": false
  }
}
```
