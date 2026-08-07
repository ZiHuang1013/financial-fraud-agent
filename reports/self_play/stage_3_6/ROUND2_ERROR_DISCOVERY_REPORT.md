# ROUND2 ERROR DISCOVERY REPORT

```json
{
  "confirmed": 7,
  "clusters": [
    {
      "cluster_id": "R2-ERR-001",
      "signature": "normal|insufficient|将正常银行验证码短信误判为信息不足/可疑诈骗",
      "case_ids": [
        "S36-T-01-002"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-002",
      "signature": "insufficient|normal|把明显的风险咨询场景错误归为正常",
      "case_ids": [
        "S36-T-01-003"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-003",
      "signature": "insufficient|normal|将疑似中奖诈骗咨询误判为正常",
      "case_ids": [
        "S36-T-01-006"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-004",
      "signature": "insufficient|fraud|把未发生损失、已挂断的可疑电话直接定为贷款诈骗",
      "case_ids": [
        "S36-T-03-003"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-005",
      "signature": "insufficient|fraud|把普通提额短信且未点击链接的场景直接判为钓鱼诈骗",
      "case_ids": [
        "S36-T-03-006"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-006",
      "signature": "normal|insufficient|把正常亲属转账交费消息误判为信息不足",
      "case_ids": [
        "S36-T-06-005"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    },
    {
      "cluster_id": "R2-ERR-007",
      "signature": "insufficient|fraud|仅凭兼职引流到公众号就判定为刷单返利诈骗",
      "case_ids": [
        "S36-T-06-006"
      ],
      "count": 1,
      "human_or_dual_judge_confirmed": true,
      "skill_candidate_eligible": false
    }
  ]
}
```
