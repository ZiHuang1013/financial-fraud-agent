from __future__ import annotations

from .config import PROMPT_ROOT


def load_prompt(role: str) -> str:
    names = {
        "challenger": "challenger_system.txt",
        "corruptor": "corruptor_system.txt",
        "solver_base": "solver_base_system.txt",
        "solver_skill": "solver_skill_system.txt",
        "judge": "judge_system.txt",
        "skill_extractor": "skill_extractor_system.txt",
    }
    return (PROMPT_ROOT / names[role]).read_text(encoding="utf-8")
