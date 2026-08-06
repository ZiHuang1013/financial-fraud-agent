DECISIONS = {"pass_for_development", "revise", "merge_recommended", "keep_observation", "reject"}


def validate_decision(value: str) -> bool:
    return value in DECISIONS
