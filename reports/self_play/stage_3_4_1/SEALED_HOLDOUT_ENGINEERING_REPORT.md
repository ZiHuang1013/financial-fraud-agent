# Sealed Holdout工程报告

```json
{
  "dataset_id": "stage34-cand-sk006-holdout",
  "dataset_version": "1.0.0",
  "dataset_sha256": "18e00c09263a76996e169ac95ae52b5db7e89ae3d95749acdf9baa9806d433ee",
  "purpose": "historical_candidate_shadow_holdout",
  "candidate_id": "CAND-SK-006",
  "candidate_version": "0.1.0",
  "skill_sha256": "373b6ab43807023f049940dcd93b69aabc2121e5b609e95737c7f368b0e54e9e",
  "prompt_sha256": "db6ad4fc3c17237854f17abf960de97b0d2ec9470b1d7e2eecc01ad087d974e0",
  "schema_sha256": "c6809c49beb37cd33651565cdf1b3e014379f35375c36eaa3d9b0a3379958bbe",
  "created_at": "",
  "sealed_at": "",
  "access_state": "blocked",
  "first_access_at": "2026-07-27T23:40:53+08:00",
  "access_attempt_count": 2,
  "successful_access_count": 1,
  "run_id": "historical-stage34",
  "request_ids": [
    "8c42ffd9580edc475b990f08",
    "3fe5601aeb92df9236de0f8a",
    "d143fd85790bd8227a12f9b2",
    "2c09b1ed1f90493289a35d64"
  ],
  "result_sha256": "9d6696c82381bed38599f002bb7c25f7bc75bf16fd5002fc1ccd8c337afbfaae",
  "engineering_error": true,
  "protocol_valid": false,
  "decision": "blocked_by_engineering_error",
  "notes": [
    "首次访问的模型结果已保留。",
    "后续发生第二次访问尝试并产生2个沙箱网络工程错误。",
    "不得重置为sealed，不得再次运行该Holdout。"
  ]
}
```
