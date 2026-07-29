# 质量审计

结构、本地隐私、标签泄漏、双Judge和配额审计均已执行。

```json
{
  "status": "completed",
  "generated_candidates": 181,
  "local_rejected": 0,
  "primary_passed": 181,
  "secondary_reviewed": 181,
  "judge_agreement_rate": 0.9834,
  "adjudicated": 6,
  "accepted": 150,
  "rejected": 28,
  "disputed": 3,
  "curricula": {
    "A": 30,
    "B": 30,
    "C": 30,
    "D": 30,
    "E": 30
  },
  "labels": {
    "fraud": 50,
    "normal": 50,
    "insufficient": 50
  },
  "difficulty": {
    "easy": 50,
    "standard": 49,
    "hard": 51
  },
  "multi_turn": 51,
  "distractor": 150,
  "construction_type": {
    "real_case_reconstructed": 36,
    "controlled_synthetic": 89,
    "manual_constructed": 25
  },
  "api_calls": 83,
  "api_failures": 0,
  "input_tokens": 88254,
  "output_tokens": 212962,
  "estimated_cost_yuan": 1.7193,
  "average_latency_ms": 46376.5,
  "p95_latency_ms": 105043
}
```
