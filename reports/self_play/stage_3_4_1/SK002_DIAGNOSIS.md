# SK002专项诊断

```json
{
  "total": 54,
  "counts": {
    "unchanged_correct": 38,
    "unchanged_wrong": 10,
    "regressed": 6
  },
  "by_label": {
    "fraud": {
      "unchanged_correct": 18
    },
    "normal": {
      "unchanged_correct": 18
    },
    "insufficient": {
      "unchanged_wrong": 10,
      "unchanged_correct": 2,
      "regressed": 6
    }
  },
  "by_round": {
    "1": {
      "unchanged_correct": 14,
      "unchanged_wrong": 4
    },
    "2": {
      "unchanged_correct": 12,
      "unchanged_wrong": 2,
      "regressed": 4
    },
    "3": {
      "unchanged_correct": 12,
      "regressed": 2,
      "unchanged_wrong": 4
    }
  },
  "by_probe": {
    "easy": {
      "unchanged_correct": 19,
      "unchanged_wrong": 5,
      "regressed": 3
    },
    "hard": {
      "unchanged_correct": 19,
      "unchanged_wrong": 5,
      "regressed": 3
    }
  },
  "transitions": {
    "fraud->fraud": 18,
    "normal->normal": 28,
    "insufficient->insufficient": 2,
    "insufficient->normal": 6
  },
  "changed_answer_count": 6,
  "changed_answer_rate": 0.1111,
  "base_accuracy": 0.8148,
  "sk002_accuracy": 0.7037,
  "base_type_accuracy": 0.7778,
  "sk002_type_accuracy": 0.7037,
  "base_risk_accuracy": 0.7407,
  "sk002_risk_accuracy": 0.6852,
  "api_or_schema_errors": 0,
  "recommended_activation": [
    "冒充熟人、领导、同事、亲友且身份真实性存在疑点",
    "身份异常与紧急转账、陌生收款主体组合出现",
    "阻止独立核验，或索要验证码、卡密、远程控制、共享屏幕"
  ],
  "recommended_exclusion": [
    "普通客服退款、投资、贷款、票务等无熟人或领导冒充特征的场景",
    "已经通过官方渠道独立核验且没有硬风险的正常流程",
    "只有初步接触、尚无资金或敏感操作的信息不足场景"
  ],
  "recommendation": "保持SK002文件不变，但停止无条件注入，未来交给Router限域激活。"
}
```
