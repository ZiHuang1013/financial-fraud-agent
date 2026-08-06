def extraction_allowed(cluster: dict) -> bool:
    return cluster.get("count", 0) >= 3 and cluster.get("human_or_dual_judge_confirmed", False) and not cluster.get("engineering_error", False)


def candidate_status() -> str:
    return "candidate"
