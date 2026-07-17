"""V1网页入口：在原Demo的大模型提示词中加载已验证技能。"""
import json
from pathlib import Path
import app
from src.evolution.v1_loop import format_skills
from src.evolution.v1_strict import TAXONOMY

skill_store = json.loads(Path("data/skills.json").read_text(encoding="utf-8"))
verified = [skill for skill in skill_store.get("skills", []) if skill.get("status") == "verified"]
app.llm.prompt += "\n\n" + TAXONOMY + "\n\n" + format_skills(verified)

if __name__ == "__main__":
    print(f"青盾 V1 Demo 已启动：http://127.0.0.1:8000（已加载 {len(verified)} 条验证技能）")
    app.ThreadingHTTPServer(("127.0.0.1", 8000), app.Handler).serve_forever()
