from __future__ import annotations

import json
import mimetypes
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from src.detector import FraudDetector, LLMFraudDetector
from web.qingdun.server import (
    MAX_IMAGE_BYTES,
    MAX_REPORT_BYTES,
    OCR_BINARY,
    REPORT_SCRIPT,
    ensure_ocr_binary,
    find_report_python,
)


ROOT = Path(__file__).resolve().parent
LEGACY_HTML = ROOT / "web" / "index.html"
QINGDUN_ROOT = ROOT / "web" / "qingdun"
rules, llm = FraudDetector(), LLMFraudDetector()
_ocr_error = ""


def ensure_ocr_ready() -> bool:
    global _ocr_error
    if sys.platform != "darwin":
        _ocr_error = "真实 OCR 当前仅支持 macOS Apple Vision"
        return False
    try:
        ensure_ocr_binary()
        _ocr_error = ""
        return True
    except (OSError, subprocess.SubprocessError) as error:
        _ocr_error = str(error)
        return False


class Handler(BaseHTTPRequestHandler):
    server_version = "QingDunTeamDemo/1.0"

    def send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path) -> None:
        try:
            resolved = path.resolve(strict=True)
        except FileNotFoundError:
            self.send_error(404)
            return
        if resolved != LEGACY_HTML.resolve() and QINGDUN_ROOT.resolve() not in resolved.parents:
            self.send_error(403)
            return
        body = resolved.read_bytes()
        content_type = mimetypes.guess_type(resolved.name)[0] or "application/octet-stream"
        if resolved.suffix in {".html", ".css", ".js"}:
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/status":
            self.send_json({"llm_configured": llm.configured, "model": llm.model})
            return
        if path == "/api/health":
            ocr_ready = ensure_ocr_ready()
            self.send_json({
                "status": "ok",
                "agent": "llm" if llm.configured else "rules",
                "ocr": "Apple Vision" if ocr_ready else "unavailable",
                "ocr_error": _ocr_error,
                "report_pdf": True,
                "offline_rules": True,
            })
            return
        if path == "/":
            self.send_file(LEGACY_HTML)
            return
        if path == "/qingdun":
            self.send_response(302)
            self.send_header("Location", "/qingdun/")
            self.end_headers()
            return
        if path.startswith("/qingdun/"):
            relative = path.removeprefix("/qingdun/") or "index.html"
            if relative not in {"index.html", "styles.css", "app.js"}:
                self.send_error(404)
                return
            self.send_file(QINGDUN_ROOT / relative)
            return
        self.send_error(404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/analyze":
            self.handle_analyze()
            return
        if path == "/api/ocr":
            self.handle_ocr()
            return
        if path == "/api/report":
            self.handle_report()
            return
        self.send_error(404)

    def read_json(self, maximum: int = MAX_REPORT_BYTES) -> dict:
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise ValueError("请求长度无效") from error
        if size <= 0:
            raise ValueError("请求内容为空")
        if size > maximum:
            raise ValueError("请求内容过大")
        payload = json.loads(self.rfile.read(size).decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("请求内容须为 JSON 对象")
        return payload

    def handle_analyze(self) -> None:
        try:
            data = self.read_json()
            text = str(data.get("text", "")).strip()
            amount = float(data.get("amount", 0) or 0)
            if not text:
                self.send_json({"error": "请输入待分析内容"}, 400)
                return
            engine = data.get("engine", "auto")
            warning = ""
            if engine in {"auto", "llm"} and llm.configured:
                try:
                    result = llm.analyze(text, amount)
                except Exception as error:
                    if engine == "llm":
                        raise
                    result = rules.analyze(text, amount)
                    warning = f"模型调用失败，已回退规则模式：{error}"
            else:
                result = rules.analyze(text, amount)
                if engine == "auto" and not llm.configured:
                    warning = "尚未配置 API Key，当前使用规则模式"
            output = result.to_dict()
            output["warning"] = warning
            self.send_json(output)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self.send_json({"error": str(error)}, 400)
        except Exception as error:
            self.send_json({"error": str(error)}, 500)

    def handle_ocr(self) -> None:
        if not ensure_ocr_ready():
            self.send_json({"error": _ocr_error}, 501)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if size <= 0:
            self.send_json({"error": "没有收到图片"}, 400)
            return
        if size > MAX_IMAGE_BYTES:
            self.send_json({"error": "图片超过 12 MB"}, 413)
            return
        suffix_by_type = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/heic": ".heic",
            "image/tiff": ".tiff",
            "image/webp": ".webp",
        }
        content_type = self.headers.get("Content-Type", "").split(";")[0].lower()
        suffix = suffix_by_type.get(content_type, ".img")
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as image_file:
                image_file.write(self.rfile.read(size))
                temp_path = image_file.name
            completed = subprocess.run(
                [str(OCR_BINARY), temp_path],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            payload = json.loads(completed.stdout.strip())
            if completed.returncode != 0 or "error" in payload:
                self.send_json({"error": payload.get("error", "截图识别失败")}, 422)
                return
            self.send_json(payload)
        except subprocess.TimeoutExpired:
            self.send_json({"error": "截图识别超时，请换用更清晰或更小的图片"}, 504)
        except (OSError, RuntimeError, json.JSONDecodeError) as error:
            self.send_json({"error": str(error)}, 500)
        finally:
            if temp_path:
                try:
                    os.unlink(temp_path)
                except FileNotFoundError:
                    pass

    def handle_report(self) -> None:
        try:
            payload = self.read_json()
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self.send_json({"error": str(error)}, 400)
            return
        required = ["event_id", "risk_level", "risk_score", "fraud_type", "action"]
        if any(not payload.get(field) and payload.get(field) != 0 for field in required):
            self.send_json({"error": "风险记录缺少必要字段"}, 422)
            return
        payload["generated_at"] = payload.get("generated_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            completed = subprocess.run(
                [find_report_python(), str(REPORT_SCRIPT)],
                input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                capture_output=True,
                timeout=30,
                check=False,
            )
        except subprocess.TimeoutExpired:
            self.send_json({"error": "核验凭证生成超时"}, 504)
            return
        if completed.returncode != 0 or not completed.stdout.startswith(b"%PDF"):
            error = completed.stderr.decode("utf-8", errors="replace").strip() or "PDF 生成器不可用"
            self.send_json({"error": error}, 500)
            return
        event_id = "".join(character for character in str(payload["event_id"]) if character.isalnum() or character in "-_")
        body = completed.stdout
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Disposition", f'attachment; filename="qingdun-verification-{event_id or "record"}.pdf"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        print(f"[青盾团队服务] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    print("青盾团队 Demo 已启动：http://127.0.0.1:8000")
    print("手机银行原型入口：http://127.0.0.1:8000/qingdun/")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
