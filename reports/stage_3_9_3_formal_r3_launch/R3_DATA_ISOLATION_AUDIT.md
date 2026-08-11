# R3 DATA ISOLATION AUDIT

```json
{
  "discovery": {
    "challenger_visible": true,
    "reasoner_visible": true,
    "data_judge_visible": true,
    "proposer_only_after_dual_error_confirmation": true
  },
  "skill_generation": {
    "allowed": [
      "dual_confirmed_failures",
      "failure_analysis"
    ],
    "disputed_cases_allowed": false
  },
  "isolated_validation": {
    "proposer_visible": false,
    "generator_visible": false,
    "allowed_for_skill_generation": false
  },
  "paired_boundary_validation": {
    "case_count": 24,
    "challenger_visible": false,
    "proposer_visible": false,
    "generator_visible": false,
    "reasoner_validation_visible": true,
    "validation_judge_visible": true,
    "allowed_for_skill_generation": false
  },
  "historical_replay": {
    "validation_only": true,
    "bulk_skill_generation": false
  },
  "formal_test": {
    "body_read": false,
    "challenger_visible": false,
    "proposer_visible": false,
    "generator_visible": false,
    "run_allowed": false
  }
}
```
