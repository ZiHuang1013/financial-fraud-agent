from __future__ import annotations

MODELS = [
    {"slot": 1, "family": "openai", "requested_model": "gpt-5.5"},
    {"slot": 2, "family": "anthropic", "requested_model": "claude-opus-5"},
    {"slot": 3, "family": "google", "requested_model": "gemini-3.1-pro-preview"},
    {"slot": 4, "family": "alibaba", "requested_model": "qwen3-max"},
    {"slot": 5, "family": "deepseek", "requested_model": "deepseek-v4-pro"},
]

# Conservative experiment-only estimates, not vendor billing statements.
PRICE_YUAN_PER_1K = {
    "openai": (0.006, 0.036), "anthropic": (0.012, 0.060),
    "google": (0.006, 0.030), "alibaba": (0.002, 0.010), "deepseek": (0.003, 0.006),
}

def selection_plan() -> dict:
    return {"selection_basis": "strongest_available_from_five_distinct_families",
            "models": MODELS, "returned_model_must_be_unique": True,
            "fallback_policy": "different family and real successful API response only"}
