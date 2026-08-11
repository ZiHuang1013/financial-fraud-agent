# Router与Agent冻结报告

```json
{
  "release_id": "router-agent-v1",
  "status": "FROZEN_FOR_PLATFORM_INTEGRATION",
  "frozen_at": "2026-08-11T15:26:15+0800",
  "git_baseline_commit": "a3483d317e5c49ca456e5ff6c28ace2d35699348",
  "files": [
    {
      "path": "data/self_play/v9/stage_3_9_4_formal_r4/candidate_skill_v1.0.1.json",
      "sha256": "df1e90fa362955bccc302d2a12ad9496478293508889ce2fe9c77ac7c749ed65"
    },
    {
      "path": "src/router/auto_skill_router.py",
      "sha256": "3a208c798129bc7a2ec53b86cdadeb08773add2ddf0c8a100d3e1ad62a714b55"
    },
    {
      "path": "data/self_play/v9/stage_3_10_router_auto/router_contract.json",
      "sha256": "8abf2fc84ee86142f5dcab2c05da7a5a6d4c8a3041f926edc9b3e68f1212ab97"
    },
    {
      "path": "data/self_play/v9/stage_3_10_router_auto/router_auto_snapshot.json",
      "sha256": "00b5fd07f320443e78cd4bdc37ca1f51d454624db2fd18cb37e5c0e140532c68"
    },
    {
      "path": "prompts/sandbox_agent_system.txt",
      "sha256": "c3071417164c47b10b11a3d173c2ee6fc1982af8f5676c4522ec9d91f03ab7f5"
    },
    {
      "path": "src/sandbox_agent.py",
      "sha256": "18e2e4184ef3f3e8ec758b2c33ca9b2b22700dd0e8b2ebaa68a65af4b231f899"
    }
  ],
  "allowed_changes": [
    "HTML/CSS",
    "display_copy",
    "development_demo_cases",
    "non_algorithmic_error_messages"
  ],
  "forbidden_changes": [
    "Auto-Skill content",
    "router rules or priority",
    "classification boundary",
    "formal test labels",
    "acceptance gates"
  ],
  "formal_test_read": false,
  "rollback_target": "Auto-Best-no-skill"
}
```
