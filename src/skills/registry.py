from __future__ import annotations

import json
from pathlib import Path

STRUCTURED_FIELDS = (
    "purpose", "applicable_when", "not_applicable_when", "positive_signals",
    "counter_signals", "decision_guidance", "insufficient_information_guidance",
    "conflict_resolution", "output_constraints", "change_log",
)


def load_skill(path: str | Path) -> dict:
    """Load both the legacy one-line skill and the structured v2 format."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if "skill_id" not in data:
        raise ValueError("skill_id is required")
    data.setdefault("version", "1.0.0")
    data.setdefault("status", "legacy")
    data.setdefault("name", data["skill_id"])
    data.setdefault("instruction", "")
    for field in STRUCTURED_FIELDS:
        data.setdefault(field, [] if field != "purpose" else data["instruction"])
    return data


def _lines(value) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value).strip()] if str(value or "").strip() else []


def render_skill(skill: dict) -> str:
    """Render a skill as an auxiliary checklist, never as a final-label override."""
    title = f"辅助技能 {skill['skill_id']} v{skill['version']}：{skill['name']}"
    labels = {
        "purpose": "目的", "applicable_when": "适用条件", "not_applicable_when": "不适用条件",
        "positive_signals": "正向风险信号", "counter_signals": "反向/正常信号",
        "decision_guidance": "判断指导", "insufficient_information_guidance": "信息不足指导",
        "conflict_resolution": "冲突处理", "output_constraints": "输出约束",
    }
    sections = [title]
    if skill.get("instruction") and not any(skill.get(k) for k in STRUCTURED_FIELDS):
        sections.append(f"旧版说明：{skill['instruction']}")
    for field, label in labels.items():
        values = _lines(skill.get(field))
        if values:
            sections.append(label + "：\n" + "\n".join(f"- {v}" for v in values))
    return "\n\n".join(sections)


def build_prompt(base_prompt: str, skills: list[dict]) -> str:
    base_prompt = "\n".join(line for line in base_prompt.strip().splitlines() if line.strip())
    if not skills:
        return base_prompt + "\n"
    rendered = "\n\n".join(render_skill(skill) for skill in skills)
    return (
        base_prompt
        + "\n\n以下内容是辅助检查清单，位于通用判断规则之后。它只在适用时提供证据，"
          "不能替代通用诈骗判断，也不能强制最终标签。\n\n"
        + rendered + "\n"
    )
