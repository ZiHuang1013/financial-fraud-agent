from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.detector.llm_client import load_dotenv

from .config import DATA_ROOT
from .storage import read_jsonl, write_jsonl


def parse_object(content: str) -> dict:
    cleaned = (content or "").strip().replace("```json", "").replace("```", "").strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("json_object_not_found")
    return json.loads(cleaned[start:end + 1])


class AgentAPI:
    def __init__(self, config: dict, prompt_version: str):
        self.config = config
        self.prompt_version = prompt_version
        self.audit_file = DATA_ROOT / "audit" / "api_calls.jsonl"

    def _existing(self, request_id: str) -> dict | None:
        for row in read_jsonl(self.audit_file):
            if row.get("request_id") == request_id and row.get("parse_status") == "valid":
                return row
        return None

    def call(self, role: str, system_prompt: str, payload: dict, resume: bool = True) -> dict:
        cfg = self.config["models"][role]
        payload_text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        request_id = hashlib.sha256(
            f"{self.prompt_version}|{role}|{cfg['model']}|{system_prompt}|{payload_text}".encode()
        ).hexdigest()[:24]
        if resume and (cached := self._existing(request_id)):
            return cached
        load_dotenv()
        key = os.getenv(cfg["api_key_env"], "")
        if not key:
            raise RuntimeError(f'missing_api_key_env:{cfg["api_key_env"]}')
        base = os.getenv(cfg["base_url_env"], "https://api.chatanywhere.tech/v1").rstrip("/")
        body = {
            "model": cfg["model"],
            "messages": [{"role": "system", "content": system_prompt},
                         {"role": "user", "content": payload_text}],
            "temperature": cfg["temperature"],
            "max_tokens": cfg["max_tokens"],
        }
        last_error, raw_content, latency_ms = "", "", 0
        for attempt in range(cfg["retry_count"]):
            started = time.perf_counter()
            try:
                req = Request(
                    base + "/chat/completions",
                    data=json.dumps(body, ensure_ascii=False).encode(),
                    headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                             "X-Request-ID": request_id},
                    method="POST",
                )
                with urlopen(req, timeout=cfg["timeout"]) as response:
                    raw = json.loads(response.read().decode("utf-8"), strict=False)
                message = raw["choices"][0]["message"]
                raw_content = message.get("content") or message.get("reasoning_content") or ""
                parsed = parse_object(raw_content)
                usage = raw.get("usage", {})
                input_tokens = int(usage.get("prompt_tokens", 0) or 0)
                output_tokens = int(usage.get("completion_tokens", 0) or 0)
                result = {
                    "run_id": str(uuid.uuid4()), "request_id": request_id, "task_id": payload.get("task_id", role),
                    "agent_role": role, "provider": cfg["provider"], "requested_model": cfg["model"],
                    "returned_model": raw.get("model", ""), "prompt_version": self.prompt_version,
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "temperature": cfg["temperature"],
                    "raw_response": raw_content, "parsed_response": parsed, "parse_status": "valid",
                    "retry_count": attempt, "latency_ms": round((time.perf_counter()-started)*1000),
                    "input_tokens": input_tokens, "output_tokens": output_tokens,
                    "estimated_cost": round(
                        input_tokens/1000*cfg["input_price_yuan_per_1k"]
                        + output_tokens/1000*cfg["output_price_yuan_per_1k"], 6
                    ),
                    "error_type": "",
                }
                rows = [x for x in read_jsonl(self.audit_file) if x.get("request_id") != request_id]
                write_jsonl(self.audit_file, rows + [result])
                return result
            except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
                latency_ms = round((time.perf_counter()-started)*1000)
                last_error = f"{type(exc).__name__}:{exc}"
                if attempt + 1 < cfg["retry_count"]:
                    time.sleep(min(2 ** attempt, 8))
        failure = {
            "run_id": str(uuid.uuid4()), "request_id": request_id, "task_id": payload.get("task_id", role),
            "agent_role": role, "provider": cfg["provider"], "requested_model": cfg["model"],
            "returned_model": "", "prompt_version": self.prompt_version,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "temperature": cfg["temperature"],
            "raw_response": raw_content, "parsed_response": None, "parse_status": "failed",
            "retry_count": cfg["retry_count"], "latency_ms": latency_ms, "input_tokens": 0,
            "output_tokens": 0, "estimated_cost": 0, "error_type": last_error or "unknown",
        }
        rows = [x for x in read_jsonl(self.audit_file) if x.get("request_id") != request_id]
        write_jsonl(self.audit_file, rows + [failure])
        return failure

