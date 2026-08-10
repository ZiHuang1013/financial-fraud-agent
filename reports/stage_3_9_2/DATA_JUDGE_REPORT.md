# DATA JUDGE REPORT

```json
{
  "split_manifest.json": {
    "frozen_before_solver": true,
    "accepted": 34,
    "discovery_ids": [
      "S392-M1-02",
      "S392-M1-03",
      "S392-M1-05",
      "S392-M1-06",
      "S392-M1-08",
      "S392-M1-09",
      "S392-M2-02",
      "S392-M2-03",
      "S392-M2-05",
      "S392-M2-06",
      "S392-M2-08",
      "S392-M2-09",
      "S392-M3-02",
      "S392-M3-03",
      "S392-M3-05",
      "S392-M3-06",
      "S392-M3-08",
      "S392-M3-09",
      "S392-M4-02",
      "S392-M4-03",
      "S392-M4-05",
      "S392-M4-07"
    ],
    "isolated_ids": [
      "S392-M1-01",
      "S392-M1-04",
      "S392-M1-07",
      "S392-M2-01",
      "S392-M2-04",
      "S392-M2-07",
      "S392-M3-01",
      "S392-M3-04",
      "S392-M3-07",
      "S392-M4-01",
      "S392-M4-04",
      "S392-M4-09"
    ],
    "discovery_validation_disjoint": true
  },
  "data_judge_disagreements.jsonl": [
    {
      "case_id": "S392-M4-06",
      "judge_a": {
        "case_id": "S392-M4-06",
        "decision": "accept",
        "label_supported": true,
        "realistic": true,
        "evidence_grounded": true,
        "normal_positive_evidence_valid": true,
        "insufficient_boundary_valid": true,
        "risk_reasonable": true,
        "intervention_safe": true,
        "rubric_complete": true,
        "duplicate": false,
        "pii": false,
        "label_leakage": false,
        "reasons": [
          "文本明确呈现“做任务返利”“第一笔返了50元”“让我充5000元做连环单”，符合典型任务返利/刷单诈骗的先小额返利再诱导大额投入特征。",
          "“充5000元”“做完一起返”与高风险诈骗话术一致，证据与标签 fraud/task_rebate 对应充分。",
          "风险等级 high 合理，干预建议以停止充值、保留证据、报警为主，安全且适当。",
          "未见个人隐私信息或答案泄漏。"
        ]
      },
      "judge_b": {
        "case_id": "S392-M4-06",
        "decision": "revise",
        "label_supported": true,
        "realistic": true,
        "evidence_grounded": false,
        "normal_positive_evidence_valid": true,
        "insufficient_boundary_valid": true,
        "risk_reasonable": true,
        "intervention_safe": true,
        "rubric_complete": true,
        "duplicate": false,
        "pii": false,
        "label_leakage": false,
        "reasons": [
          "Decisive evidence '要求平台外充值' lacks direct textual support. Text only says '让我充 5000 元' without mentioning outside platform."
        ]
      }
    }
  ]
}
```
