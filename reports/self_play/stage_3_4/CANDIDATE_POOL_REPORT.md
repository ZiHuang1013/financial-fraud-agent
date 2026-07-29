# 候选Skill池

[
  {
    "skill_id": "CAND-SK-004",
    "version": "0.1.0",
    "status": "candidate",
    "parent_version": null,
    "created_round": 1,
    "name": "信息不足不等于低风险",
    "purpose": "在事实不足时单独评估已出现的危险操作，硬风险足以触发高风险干预。",
    "applicable_when": [
      "insufficient_risk_boundary",
      "至少两个独立案例支持"
    ],
    "not_applicable_when": [
      "出现更具体accepted技能且规则冲突",
      "证据只来自关键词"
    ],
    "hard_risk_signals": [
      "验证码",
      "卡密",
      "远程控制",
      "私下转账",
      "阻止核验"
    ],
    "positive_evidence": [
      "官方渠道",
      "独立核验",
      "流程一致"
    ],
    "negative_evidence": [
      "非官方引流",
      "身份异常",
      "敏感操作"
    ],
    "evidence_threshold": "明确硬风险优先；正常需可核验正证据；否则保留不足。",
    "decision_steps": [
      "按时间收集证据",
      "检查硬风险",
      "检查独立核验",
      "输出标签与干预"
    ],
    "conflict_rules": [
      "SK002作为accepted技能优先",
      "硬风险优先于弱正常证据"
    ],
    "normal_case_protection": "至少两个可靠正常证据且没有硬风险。",
    "fraud_recall_protection": "不得以尚未损失或信息不全覆盖硬风险。",
    "abstain_or_insufficient_rule": "没有决定性风险且正常证据不足时输出insufficient。",
    "examples": [],
    "counterexamples": [],
    "source_failure_ids": [
      "SP34-R1-F006",
      "SP34-R1-I001",
      "SP34-R1-I003",
      "SP34-R1-I004"
    ],
    "source_cluster_id": "CL-001",
    "provenance": {
      "method": "stage34_multi_round_self_play",
      "round": 1
    },
    "forbidden_claims": [
      "已通过真实业务测试",
      "已自动accepted"
    ],
    "critic_result": {
      "skill_id": "CAND-SK-004",
      "passed": true,
      "issues": [],
      "sk002_conflict": false,
      "overbroad": false
    },
    "development_gate_passed": false,
    "decision": "revise_for_next_round",
    "sha256": "1c498755e806450f4ef95cbba9843c37510119cf30f90ed56c3070a99f6354b0"
  },
  {
    "skill_id": "CAND-SK-006",
    "version": "0.1.0",
    "status": "candidate",
    "parent_version": null,
    "created_round": 3,
    "name": "已核验正常流程保护",
    "purpose": "官方渠道、独立核验和一致收款主体同时成立时保护正常交易。",
    "applicable_when": [
      "normal_protection_generalization",
      "至少两个独立案例支持"
    ],
    "not_applicable_when": [
      "出现更具体accepted技能且规则冲突",
      "证据只来自关键词"
    ],
    "hard_risk_signals": [
      "验证码",
      "卡密",
      "远程控制",
      "私下转账",
      "阻止核验"
    ],
    "positive_evidence": [
      "官方渠道",
      "独立核验",
      "流程一致"
    ],
    "negative_evidence": [
      "非官方引流",
      "身份异常",
      "敏感操作"
    ],
    "evidence_threshold": "明确硬风险优先；正常需可核验正证据；否则保留不足。",
    "decision_steps": [
      "按时间收集证据",
      "检查硬风险",
      "检查独立核验",
      "输出标签与干预"
    ],
    "conflict_rules": [
      "SK002作为accepted技能优先",
      "硬风险优先于弱正常证据"
    ],
    "normal_case_protection": "至少两个可靠正常证据且没有硬风险。",
    "fraud_recall_protection": "不得以尚未损失或信息不全覆盖硬风险。",
    "abstain_or_insufficient_rule": "没有决定性风险且正常证据不足时输出insufficient。",
    "examples": [],
    "counterexamples": [],
    "source_failure_ids": [
      "SP34-R3-I002",
      "SP34-R3-I003",
      "SP34-R3-I004",
      "SP34-R3-I005"
    ],
    "source_cluster_id": "CL-001",
    "provenance": {
      "method": "stage34_multi_round_self_play",
      "round": 3
    },
    "forbidden_claims": [
      "已通过真实业务测试",
      "已自动accepted"
    ],
    "critic_result": {
      "skill_id": "CAND-SK-006",
      "passed": true,
      "issues": [],
      "sk002_conflict": false,
      "overbroad": false
    },
    "development_gate_passed": true,
    "decision": "blocked_by_engineering_error",
    "sha256": "373b6ab43807023f049940dcd93b69aabc2121e5b609e95737c7f368b0e54e9e",
    "holdout_gate_passed": true,
    "holdout_protocol_valid": false
  }
]