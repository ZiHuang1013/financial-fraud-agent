# 阶段3.4.2数据需求蓝图

```json
{
  "stage": "3.4.2",
  "total_recommended_count": 150,
  "generation_now": false,
  "external_api_calls_now": 0,
  "blueprints": [
    {
      "blueprint_id": "BP-01",
      "target_weakness": "insufficient_and_risk_boundary",
      "why_needed": "补足信息不足、轻微可疑和硬风险之间的边界",
      "recommended_count": 30,
      "label_distribution": {
        "fraud": 10,
        "normal": 10,
        "insufficient": 10
      },
      "difficulty_distribution": {
        "easy": 8,
        "standard": 10,
        "hard": 12
      },
      "multi_turn_count": 8,
      "real_source_reconstructed_count": 8,
      "synthetic_count": 16,
      "manual_normal_count": 6,
      "target_skills": [
        "CAND-SK-004"
      ],
      "must_include": [
        "决定性证据与干扰信息分离",
        "正常反例",
        "信息不足反例",
        "Hard/Easy Probe",
        "来源类型明确"
      ],
      "must_not_include": [
        "旧validation或旧holdout近义改写",
        "真实身份信息",
        "直接泄漏标签",
        "仅替换姓名金额的模板题"
      ],
      "quality_checks": [
        "双Judge",
        "case_id和文本去重",
        "近重复检查",
        "来源组检查",
        "标签证据一致性",
        "隐私检查",
        "人工抽查"
      ]
    },
    {
      "blueprint_id": "BP-02",
      "target_weakness": "verified_normal_vs_fake_official",
      "why_needed": "验证正常流程保护，同时防止表面官方的诈骗",
      "recommended_count": 30,
      "label_distribution": {
        "fraud": 10,
        "normal": 10,
        "insufficient": 10
      },
      "difficulty_distribution": {
        "easy": 8,
        "standard": 10,
        "hard": 12
      },
      "multi_turn_count": 8,
      "real_source_reconstructed_count": 8,
      "synthetic_count": 16,
      "manual_normal_count": 6,
      "target_skills": [
        "CAND-SK-006"
      ],
      "must_include": [
        "决定性证据与干扰信息分离",
        "正常反例",
        "信息不足反例",
        "Hard/Easy Probe",
        "来源类型明确"
      ],
      "must_not_include": [
        "旧validation或旧holdout近义改写",
        "真实身份信息",
        "直接泄漏标签",
        "仅替换姓名金额的模板题"
      ],
      "quality_checks": [
        "双Judge",
        "case_id和文本去重",
        "近重复检查",
        "来源组检查",
        "标签证据一致性",
        "隐私检查",
        "人工抽查"
      ]
    },
    {
      "blueprint_id": "BP-03",
      "target_weakness": "multi_turn_risk_escalation",
      "why_needed": "测试风险在多轮对话中逐步累积",
      "recommended_count": 30,
      "label_distribution": {
        "fraud": 10,
        "normal": 10,
        "insufficient": 10
      },
      "difficulty_distribution": {
        "easy": 8,
        "standard": 10,
        "hard": 12
      },
      "multi_turn_count": 20,
      "real_source_reconstructed_count": 8,
      "synthetic_count": 16,
      "manual_normal_count": 6,
      "target_skills": [
        "future_multi_turn"
      ],
      "must_include": [
        "决定性证据与干扰信息分离",
        "正常反例",
        "信息不足反例",
        "Hard/Easy Probe",
        "来源类型明确"
      ],
      "must_not_include": [
        "旧validation或旧holdout近义改写",
        "真实身份信息",
        "直接泄漏标签",
        "仅替换姓名金额的模板题"
      ],
      "quality_checks": [
        "双Judge",
        "case_id和文本去重",
        "近重复检查",
        "来源组检查",
        "标签证据一致性",
        "隐私检查",
        "人工抽查"
      ]
    },
    {
      "blueprint_id": "BP-04",
      "target_weakness": "sk002_activation_and_exclusion",
      "why_needed": "针对SK002误触发、漏触发和非目标场景",
      "recommended_count": 30,
      "label_distribution": {
        "fraud": 10,
        "normal": 10,
        "insufficient": 10
      },
      "difficulty_distribution": {
        "easy": 8,
        "standard": 10,
        "hard": 12
      },
      "multi_turn_count": 8,
      "real_source_reconstructed_count": 8,
      "synthetic_count": 16,
      "manual_normal_count": 6,
      "target_skills": [
        "SK002"
      ],
      "must_include": [
        "决定性证据与干扰信息分离",
        "正常反例",
        "信息不足反例",
        "Hard/Easy Probe",
        "来源类型明确"
      ],
      "must_not_include": [
        "旧validation或旧holdout近义改写",
        "真实身份信息",
        "直接泄漏标签",
        "仅替换姓名金额的模板题"
      ],
      "quality_checks": [
        "双Judge",
        "case_id和文本去重",
        "近重复检查",
        "来源组检查",
        "标签证据一致性",
        "隐私检查",
        "人工抽查"
      ]
    },
    {
      "blueprint_id": "BP-05",
      "target_weakness": "investment_loan_platform_account_takeover",
      "why_needed": "补充不同诈骗机制、非目标类型与无需Skill案例",
      "recommended_count": 30,
      "label_distribution": {
        "fraud": 10,
        "normal": 10,
        "insufficient": 10
      },
      "difficulty_distribution": {
        "easy": 8,
        "standard": 10,
        "hard": 12
      },
      "multi_turn_count": 8,
      "real_source_reconstructed_count": 8,
      "synthetic_count": 16,
      "manual_normal_count": 6,
      "target_skills": [
        "future_candidates"
      ],
      "must_include": [
        "决定性证据与干扰信息分离",
        "正常反例",
        "信息不足反例",
        "Hard/Easy Probe",
        "来源类型明确"
      ],
      "must_not_include": [
        "旧validation或旧holdout近义改写",
        "真实身份信息",
        "直接泄漏标签",
        "仅替换姓名金额的模板题"
      ],
      "quality_checks": [
        "双Judge",
        "case_id和文本去重",
        "近重复检查",
        "来源组检查",
        "标签证据一致性",
        "隐私检查",
        "人工抽查"
      ]
    }
  ]
}
```
