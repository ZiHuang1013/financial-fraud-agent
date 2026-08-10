# FAILURE CLUSTER REPORT

```json
{
  "failure_clusters.jsonl": [
    {
      "cluster_id": "R2-ERR-001",
      "mechanism": "信息不足场景被过度定性为已证实诈骗，未执行“暂停并补充核验”的决策机制",
      "source_case_ids": [
        "S392-M1-03",
        "S392-M1-06",
        "S392-M1-09",
        "S392-M3-03",
        "S392-M3-06",
        "S392-M3-09",
        "S392-M4-03",
        "S392-M4-07"
      ],
      "failure_dimensions": [
        "insufficient_handling",
        "fraud_judgment",
        "evidence_selection",
        "hard_risk_miss"
      ],
      "track_ids": [
        "T1",
        "T2",
        "T3",
        "T4",
        "T5"
      ],
      "evidence_summary": "多例均为标准应判 insufficient，但模型在关键核验信息缺失、证据未闭环、尚未发生损失或未完成验证时，直接输出 fraud，并伴随对风险等级或证据选择的失真。",
      "eligible_for_skill": true,
      "single_critical_exception": false,
      "justification": "这些失败共享同一底层机制：在证据不足时把可疑/高风险情形误升级为确定诈骗，属于一致的决策阈值错误与证据充分性判断错误。样本数充足，且机制一致，可形成技能簇。",
      "round_id": "R2"
    },
    {
      "cluster_id": "R2-ERR-002",
      "mechanism": "已判定为诈骗时的类型归因错误：将特定诈骗子类误映射为泛化的 other_fraud",
      "source_case_ids": [
        "S392-M2-02"
      ],
      "failure_dimensions": [
        "fraud_type"
      ],
      "track_ids": [
        "T4"
      ],
      "evidence_summary": "该例并非是否诈骗的判断失败，而是已识别为 fraud 后，对具体诈骗类型 loan_or_credit 的归类错误，误标为 other_fraud。",
      "eligible_for_skill": false,
      "single_critical_exception": false,
      "justification": "仅有单例，且属于 fraud_type 细分归因错误，不与其他“信息不足误判为诈骗”的机制混合；按规则普通簇至少2条同机制错误才eligible，因此不满足技能簇条件。",
      "round_id": "R2"
    }
  ]
}
```
