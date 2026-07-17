import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from .schemas import FraudAnalysis

def load_dotenv(path: str = ".env") -> None:
    file = Path(path)
    if file.exists():
        for raw in file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

class LLMFraudDetector:
    def __init__(self) -> None:
        load_dotenv()
        self.api_key = os.getenv("CHATANYWHERE_API_KEY", "")
        self.base_url = os.getenv("CHATANYWHERE_BASE_URL", "https://api.chatanywhere.tech/v1").rstrip("/")
        self.model = os.getenv("CHATANYWHERE_MODEL", "deepseek-v3.2")
        self.timeout = int(os.getenv("LLM_TIMEOUT_SECONDS", "60"))
        self.prompt = Path("prompts/fraud_detector_system.txt").read_text(encoding="utf-8")

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def analyze(self, text: str, amount: float = 0) -> FraudAnalysis:
        if not self.configured:
            raise RuntimeError("尚未在 .env 中配置 CHATANYWHERE_API_KEY")
        payload = {"model": self.model, "messages": [
            {"role": "system", "content": self.prompt},
            {"role": "user", "content": f"交易金额：{amount:.2f} 元\n待分析内容：{text}"}],
            "temperature": 0.1, "max_tokens": 900,
            "response_format": {"type": "json_object"}}
        request = Request(f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError) as exc:
            raise RuntimeError(f"模型接口调用失败：{exc}") from exc
        content = raw["choices"][0]["message"]["content"].strip()
        if content.startswith("```"):
            content = content.replace("```json", "", 1).replace("```", "").strip()
        data = json.loads(content)
        score = max(0, min(100, int(data.get("risk_score", 0))))
        level = data.get("risk_level", "中风险")
        if level not in {"低风险", "中风险", "高风险"}:
            level = "高风险" if score >= 70 else "中风险" if score >= 30 else "低风险"
        return FraudAnalysis(level, score, str(data.get("fraud_type", "未发现明确诈骗类型")),
            list(data.get("hit_signals", []))[:8], str(data.get("risk_reason", "")),
            follow_up_questions=list(data.get("follow_up_questions", []))[:3],
            intervention=list(data.get("intervention", []))[:6],
            manual_review=bool(data.get("manual_review", level == "高风险")),
            engine="llm", model=self.model, usage=raw.get("usage", {}))
