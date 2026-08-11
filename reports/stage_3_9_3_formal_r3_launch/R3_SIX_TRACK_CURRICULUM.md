# R3 SIX TRACK CURRICULUM

```json
{
  "round": "R3",
  "formal_round_index": 1,
  "input_agent": "Auto-R2-Calibrated-Base",
  "total": 36,
  "tracks": {
    "T01": {
      "track_name": "身份与授权",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1,
      "current_status": "capability_gap_confirmed",
      "challenge_focus": "冒充身份、授权真实性、官方渠道回拨与OA核验"
    },
    "T02": {
      "track_name": "账户与凭证",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1,
      "current_status": "evidence_insufficient",
      "challenge_focus": "验证码、密码、远控、屏幕共享与账户接管"
    },
    "T03": {
      "track_name": "支付与转账",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1,
      "current_status": "capability_gap_confirmed",
      "challenge_focus": "陌生账户、收款主体、异常转账与绕过审批"
    },
    "T04": {
      "track_name": "信贷与征信",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1,
      "current_status": "capability_gap_confirmed",
      "challenge_focus": "贷款前收费、解冻金、保证金、刷流水与征信修复"
    },
    "T05": {
      "track_name": "投资与财富",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1,
      "current_status": "capability_gap_confirmed",
      "challenge_focus": "高收益、虚假投资、荐股、返利与理财真实性"
    },
    "T06": {
      "track_name": "平台与数字渠道",
      "fraud": 2,
      "normal": 2,
      "insufficient": 2,
      "total": 6,
      "min_hard_probe": 2,
      "min_multi_turn": 1,
      "min_boundary_pair": 1,
      "current_status": "evidence_insufficient",
      "challenge_focus": "钓鱼链接、虚假App、站外付款、票务游戏和二手交易"
    }
  },
  "coverage_does_not_force_skill": true,
  "allowed_final_track_statuses": [
    "skill_validated",
    "baseline_currently_sufficient",
    "capability_gap_confirmed",
    "evidence_insufficient"
  ]
}
```
