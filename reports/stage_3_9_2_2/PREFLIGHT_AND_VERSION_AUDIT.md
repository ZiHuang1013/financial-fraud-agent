# 预检与版本审计

```json
{
  "input_hashes": {
    "auto_r1_snapshot": {
      "path": "data/self_play/v9/stage_3_9_1_1/auto_r1_snapshot.json",
      "sha256": "10de7bfe1b0b82215f9fd2ca617c6b151a97cb68d2f8dbf0c63fcf0785c432dd"
    },
    "auto_r2_snapshot": {
      "path": "data/self_play/v9/stage_3_9_2/auto_r2_snapshot.json",
      "sha256": "ddd3d6aed70f62eb6e1ee6b0092507cf7ae9a018a7f5bd19e0e9b09124ae73c5"
    },
    "r1_metrics": {
      "path": "data/self_play/v9/stage_3_9_1/run_manifest.json",
      "sha256": "af03d6459322ed3625c5096d7a91475bcafd3de6da7f3cbc8c6e33080dd0639f"
    },
    "r1_candidates": {
      "path": "data/self_play/v9/stage_3_9_1/skill_proposal/candidate_auto_skills.jsonl",
      "sha256": "e1ac5a671f9316bd4942ca68c1239404debfe71001395610415d5c972429bd13"
    },
    "r2_predictions_summary": {
      "path": "data/self_play/v9/stage_3_9_2/solver_summary.json",
      "sha256": "0671ddeb3b82ef81c42928651fd642d7412dc5da0dca555385686a27ce374481"
    },
    "r2_cases_and_labels": {
      "path": "data/self_play/v9/stage_3_9_2/accepted_cases.jsonl",
      "sha256": "60d04beb138317ef22124551ea47f7ef32702c450f9df540359420ee1c8dccbb"
    },
    "r2_candidates": {
      "path": "data/self_play/v9/stage_3_9_2/candidate_skills.jsonl",
      "sha256": "912192a156fbb9058472d7ede3e0b84820da30454b75ec8db0fc98e1918ce85e"
    },
    "boundary_policy": {
      "path": "configs/stage_3_9_2_1/fraud_boundary_policy.yaml",
      "sha256": "e65f953ab62af44994e5fe6847ae2b9ce67a4acf17f275f3ca9c18241671e79c"
    },
    "calibrated_decisions": {
      "path": "data/self_play/v9/stage_3_9_2_1/calibrated_failure_decisions.jsonl",
      "sha256": "438770920877448361852318fc414bb0154be910fe15d0ef86f333ba0f4e15b5"
    },
    "paired_validation_manifest": {
      "path": "data/self_play/v9/stage_3_9_2_1/r3_paired_validation_manifest.json",
      "sha256": "166e63d6493e9899e88ffc0057bec3fceb59920fc64602ea3391ab5302df3baa"
    },
    "formal_test_seal_manifest": {
      "path": "data/self_play/v1/manifests/frozen_test_manifest.json",
      "sha256": "2462dcd3a814ce2de25e8944d80c7ee5b5f2d0cda049f1b9afecc0597b854edb"
    }
  },
  "auto_r2": "Auto-R2-SAFE-INHERIT",
  "calibration": {
    "stage": "3.9.2.1",
    "status": "completed",
    "is_self_evolution_round": false,
    "input_agent": "Auto-R2-SAFE-INHERIT",
    "output_agent": "Auto-R2-SAFE-INHERIT",
    "auto_skill_generated": false,
    "r2_original_unchanged": true,
    "reviewed_failures": 9,
    "confirmed_model_failures": 4,
    "label_boundary_errors": 5,
    "unresolved": 0,
    "paired_families": 8,
    "paired_cases": 24,
    "r3_status": "R3_PAIRED_VALIDATION_READY",
    "formal_test_read": false,
    "cost_latency": {
      "api_calls": 18,
      "api_failures": 3,
      "input_tokens": 86047,
      "output_tokens": 86284,
      "estimated_cost_yuan": 1.089728,
      "average_latency_ms": 83160.5,
      "p95_latency_ms": 194010
    },
    "cost_limit_exceeded_after_completion": false,
    "finalized_without_additional_api_calls": true
  },
  "formal_test_body_read": false,
  "secrets_committed": false
}
```
