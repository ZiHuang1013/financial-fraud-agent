# ROUND NAMING UPDATE

```json
{
  "version": "formal-round-mapping-v1",
  "historical_rounds": {
    "R1": {
      "role": "pilot",
      "agent": "Auto-R1-SAFE-EMPTY",
      "formal_round": false,
      "directory": "stage_3_9_1"
    },
    "R2": {
      "role": "pilot",
      "agent": "Auto-R2-SAFE-INHERIT",
      "formal_round": false,
      "directory": "stage_3_9_2"
    }
  },
  "calibrated_start": {
    "agent": "Auto-R2-Calibrated-Base",
    "new_skill_count": 0
  },
  "formal_rounds": {
    "R3": {
      "formal_round_index": 1,
      "input_agent": "Auto-R2-Calibrated-Base",
      "output_agent": "Auto-R3",
      "directory": "stage_3_9_3_formal_r3"
    },
    "R4": {
      "formal_round_index": 2,
      "input_agent": "Auto-R3",
      "output_agent": "Auto-R4",
      "directory": "stage_3_9_4_formal_r4"
    },
    "R5": {
      "formal_round_index": 3,
      "input_agent": "Auto-R4",
      "output_agent": "Auto-R5",
      "directory": "stage_3_9_5_formal_r5"
    }
  },
  "selection": {
    "method": "cross_time_replay",
    "output_agent": "Auto-Best",
    "directory": "stage_3_9_6_cross_time_replay"
  },
  "router": {
    "input_agent": "Auto-Best",
    "output_agent": "Router-Auto",
    "directory": "stage_3_10_router_auto"
  },
  "product": {
    "input_agent": "Router-Auto",
    "output_agent": "Full Agent"
  }
}
```
