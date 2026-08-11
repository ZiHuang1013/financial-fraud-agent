# 六赛道基线能力地图

```json
{
  "tracks": {
    "T01": {
      "name": "身份与授权",
      "status": "capability_gap_confirmed",
      "case_count": 14,
      "label_distribution": {
        "fraud": 9,
        "normal": 1,
        "insufficient": 4
      },
      "hard_probe_count": 9,
      "easy_probe_count": 0,
      "confirmed_model_failures": 3,
      "label_boundary_errors": 3,
      "validated_auto_skill_count": 0,
      "main_capability_gap": "冒充身份、授权真实性、官方渠道回拨与OA核验",
      "r3_challenge_focus": "冒充身份、授权真实性、官方渠道回拨与OA核验",
      "evidence_level": "limited_controlled_R2_cases"
    },
    "T02": {
      "name": "账户与凭证",
      "status": "evidence_insufficient",
      "case_count": 5,
      "label_distribution": {
        "fraud": 3,
        "normal": 2
      },
      "hard_probe_count": 2,
      "easy_probe_count": 0,
      "confirmed_model_failures": 0,
      "label_boundary_errors": 2,
      "validated_auto_skill_count": 0,
      "main_capability_gap": "当前小样本未确认稳定错误，但证据不足以宣布基础模型长期胜任",
      "r3_challenge_focus": "验证码、密码、远控、屏幕共享与账户接管",
      "evidence_level": "limited_controlled_R2_cases"
    },
    "T03": {
      "name": "支付与转账",
      "status": "capability_gap_confirmed",
      "case_count": 21,
      "label_distribution": {
        "fraud": 13,
        "normal": 6,
        "insufficient": 2
      },
      "hard_probe_count": 13,
      "easy_probe_count": 0,
      "confirmed_model_failures": 1,
      "label_boundary_errors": 4,
      "validated_auto_skill_count": 0,
      "main_capability_gap": "陌生账户、收款主体、异常转账与绕过审批",
      "r3_challenge_focus": "陌生账户、收款主体、异常转账与绕过审批",
      "evidence_level": "limited_controlled_R2_cases"
    },
    "T04": {
      "name": "信贷与征信",
      "status": "capability_gap_confirmed",
      "case_count": 7,
      "label_distribution": {
        "fraud": 5,
        "normal": 2
      },
      "hard_probe_count": 2,
      "easy_probe_count": 1,
      "confirmed_model_failures": 1,
      "label_boundary_errors": 1,
      "validated_auto_skill_count": 0,
      "main_capability_gap": "贷款前收费、解冻金、保证金、刷流水与征信修复",
      "r3_challenge_focus": "贷款前收费、解冻金、保证金、刷流水与征信修复",
      "evidence_level": "limited_controlled_R2_cases"
    },
    "T05": {
      "name": "投资与财富",
      "status": "capability_gap_confirmed",
      "case_count": 8,
      "label_distribution": {
        "fraud": 4,
        "normal": 3,
        "insufficient": 1
      },
      "hard_probe_count": 3,
      "easy_probe_count": 0,
      "confirmed_model_failures": 1,
      "label_boundary_errors": 0,
      "validated_auto_skill_count": 0,
      "main_capability_gap": "高收益、虚假投资、荐股、返利与理财真实性",
      "r3_challenge_focus": "高收益、虚假投资、荐股、返利与理财真实性",
      "evidence_level": "limited_controlled_R2_cases"
    },
    "T06": {
      "name": "平台与数字渠道",
      "status": "evidence_insufficient",
      "case_count": 8,
      "label_distribution": {
        "fraud": 6,
        "insufficient": 1,
        "normal": 1
      },
      "hard_probe_count": 5,
      "easy_probe_count": 0,
      "confirmed_model_failures": 0,
      "label_boundary_errors": 2,
      "validated_auto_skill_count": 0,
      "main_capability_gap": "当前小样本未确认稳定错误，但证据不足以宣布基础模型长期胜任",
      "r3_challenge_focus": "钓鱼链接、虚假App、站外付款、票务游戏和二手交易",
      "evidence_level": "limited_controlled_R2_cases"
    }
  },
  "all_six_tracks_present": true,
  "interpretation_rule": "每赛道必须被挑战和评估；有Skill、基线暂时胜任、确认缺口或证据不足均须如实呈现，不强制产生Skill"
}
```
