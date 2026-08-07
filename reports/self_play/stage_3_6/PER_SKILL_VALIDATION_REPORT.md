# PER SKILL VALIDATION REPORT

```json
{
  "development": {
    "base": {
      "case_count": 47,
      "valid_count": 47,
      "accuracy": 0.8511,
      "macro_f1": 0.751,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8298,
      "improved": 0,
      "regressed": 0,
      "net_improvement": 0,
      "improved_case_ids": [],
      "regressed_case_ids": [],
      "api_error_rate": 0.0,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "sk002": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.8478,
      "macro_f1": 0.6742,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8261,
      "improved": 2,
      "regressed": 3,
      "net_improvement": -1,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-06-005"
      ],
      "regressed_case_ids": [
        "S36-T-05-003",
        "S36-T-06-003",
        "S36-U-02-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010"
      ]
    },
    "old_007": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.913,
      "macro_f1": 0.8701,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8043,
      "improved": 5,
      "regressed": 3,
      "net_improvement": 2,
      "improved_case_ids": [
        "S36-T-01-003",
        "S36-T-01-006",
        "S36-T-03-003",
        "S36-T-03-006",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-06-003",
        "S36-U-02-006",
        "S36-U-01-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 3,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "revised_007": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.9348,
      "macro_f1": 0.9087,
      "fraud_recall": 0.96,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 0.9767,
      "risk_level_accuracy": 0.8043,
      "improved": 5,
      "regressed": 2,
      "net_improvement": 3,
      "improved_case_ids": [
        "S36-T-01-006",
        "S36-T-03-003",
        "S36-T-03-006",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-01-008",
        "S36-U-02-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_error_count": 4,
      "source_error_repair_count": 0,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "old_008": {
      "case_count": 47,
      "valid_count": 47,
      "accuracy": 0.8936,
      "macro_f1": 0.8224,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 0.9762,
      "risk_level_accuracy": 0.8511,
      "improved": 3,
      "regressed": 1,
      "net_improvement": 2,
      "improved_case_ids": [
        "S36-T-01-003",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-05-003"
      ],
      "api_error_rate": 0.0,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "revised_or_merged_008": {
      "case_count": 47,
      "valid_count": 44,
      "accuracy": 0.9318,
      "macro_f1": 0.8988,
      "fraud_recall": 0.96,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.7955,
      "improved": 6,
      "regressed": 5,
      "net_improvement": 1,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-01-003",
        "S36-T-01-006",
        "S36-T-03-003",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-01-008",
        "S36-T-02-004",
        "S36-T-03-008",
        "S36-T-05-005",
        "S36-T-06-003"
      ],
      "api_error_rate": 0.0638,
      "development_passed": false
    },
    "skill_combination": {
      "case_count": 47,
      "valid_count": 47,
      "accuracy": 0.8511,
      "macro_f1": 0.7247,
      "fraud_recall": 0.9615,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8085,
      "improved": 2,
      "regressed": 2,
      "net_improvement": 0,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-06-005"
      ],
      "regressed_case_ids": [
        "S36-T-03-001",
        "S36-T-06-003"
      ],
      "api_error_rate": 0.0,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 1,
      "source_fixed_case_ids": [
        "S35-02-001"
      ]
    },
    "all_skills": {
      "case_count": 47,
      "valid_count": 46,
      "accuracy": 0.8913,
      "macro_f1": 0.7947,
      "fraud_recall": 1.0,
      "normal_false_positive_rate": 0.0,
      "fraud_type_accuracy": 1.0,
      "risk_level_accuracy": 0.8261,
      "improved": 3,
      "regressed": 2,
      "net_improvement": 1,
      "improved_case_ids": [
        "S36-T-01-002",
        "S36-T-06-005",
        "S36-T-06-006"
      ],
      "regressed_case_ids": [
        "S36-T-06-003",
        "S36-U-02-006"
      ],
      "api_error_rate": 0.0213,
      "development_passed": false,
      "source_total": 6,
      "source_fixed": 4,
      "source_fixed_case_ids": [
        "S35-02-001",
        "S35-04-007",
        "S35-04-010",
        "S35-05-003"
      ]
    }
  },
  "source_errors": {
    "base": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "sk002": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010"
      ]
    },
    "old_007": {
      "source_total": 6,
      "source_fixed": 3,
      "source_fixed_case_ids": [
        "S35-02-009",
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "revised_007": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-010",
        "S35-05-003"
      ]
    },
    "old_008": {
      "source_total": 6,
      "source_fixed": 2,
      "source_fixed_case_ids": [
        "S35-04-004",
        "S35-02-009"
      ]
    },
    "skill_combination": {
      "source_total": 6,
      "source_fixed": 1,
      "source_fixed_case_ids": [
        "S35-02-001"
      ]
    },
    "all_skills": {
      "source_total": 6,
      "source_fixed": 4,
      "source_fixed_case_ids": [
        "S35-02-001",
        "S35-04-007",
        "S35-04-010",
        "S35-05-003"
      ]
    }
  }
}
```
