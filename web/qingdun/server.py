from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
OCR_SOURCE = ROOT / "ocr.m"
OCR_BINARY = ROOT / "bin" / "qingdun-ocr"
MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_REPORT_BYTES = 128 * 1024
REPORT_SCRIPT = ROOT / "report_generator.py"


def find_report_python() -> str:
    candidates = [
        os.environ.get("QINGDUN_PDF_PYTHON"),
        str(Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"),
        sys.executable,
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return sys.executable


def ensure_ocr_binary() -> None:
    needs_build = not OCR_BINARY.exists() or OCR_BINARY.stat().st_mtime < OCR_SOURCE.stat().st_mtime
    if not needs_build:
        return
    OCR_BINARY.parent.mkdir(exist_ok=True)
    build_environment = os.environ.copy()
    build_environment["CLANG_MODULE_CACHE_PATH"] = str(OCR_BINARY.parent / "module-cache")
    subprocess.run(
        [
            "/usr/bin/clang",
            str(OCR_SOURCE),
            "-fobjc-arc",
            "-fblocks",
            "-framework",
            "Foundation",
            "-framework",
            "CoreGraphics",
            "-framework",
            "Vision",
            "-framework",
            "ImageIO",
            "-o",
            str(OCR_BINARY),
        ],
        check=True,
        cwd=ROOT,
        env=build_environment,
    )


class QingDunHandler(SimpleHTTPRequestHandler):
    server_version = "QingDunPrototype/1.2"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format: str, *args) -> None:
        print(f"[青盾] {self.address_string()} - {format % args}")

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/api/health":
            self.send_json(200, {"status": "ok", "ocr": "Apple Vision", "report_pdf": True, "offline": True})
            return
        super().do_GET()

    def handle_report(self) -> None:
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0
        if content_length <= 0:
            self.send_json(400, {"error": "没有收到风险记录"})
            return
        if content_length > MAX_REPORT_BYTES:
            self.send_json(413, {"error": "风险记录内容过大"})
            return

        raw_payload = self.rfile.read(content_length)
        try:
            payload = json.loads(raw_payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "风险记录格式无效"})
            return

        required = ["event_id", "risk_level", "risk_score", "fraud_type", "action"]
        if any(not payload.get(field) and payload.get(field) != 0 for field in required):
            self.send_json(422, {"error": "风险记录缺少必要字段"})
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
            self.send_json(504, {"error": "核验凭证生成超时"})
            return

        if completed.returncode != 0 or not completed.stdout.startswith(b"%PDF"):
            error = completed.stderr.decode("utf-8", errors="replace").strip() or "PDF 生成器不可用"
            self.send_json(500, {"error": error})
            return

        event_id = "".join(character for character in str(payload["event_id"]) if character.isalnum() or character in "-_")
        filename = f"qingdun-verification-{event_id or 'record'}.pdf"
        body = completed.stdout
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/report":
            self.handle_report()
            return
        if path != "/api/ocr":
            self.send_json(404, {"error": "接口不存在"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0
        if content_length <= 0:
            self.send_json(400, {"error": "没有收到图片"})
            return
        if content_length > MAX_IMAGE_BYTES:
            self.send_json(413, {"error": "图片超过 12 MB"})
            return

        content_type = self.headers.get("Content-Type", "")
        suffix_by_type = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/heic": ".heic",
            "image/tiff": ".tiff",
            "image/webp": ".webp",
        }
        suffix = suffix_by_type.get(content_type.split(";")[0].lower(), ".img")
        image_bytes = self.rfile.read(content_length)
        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as image_file:
                image_file.write(image_bytes)
                temp_path = image_file.name
            completed = subprocess.run(
                [str(OCR_BINARY), temp_path],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            raw_output = completed.stdout.strip()
            if not raw_output:
                raise RuntimeError(completed.stderr.strip() or "OCR 没有返回结果")
            payload = json.loads(raw_output)
            if completed.returncode != 0 or "error" in payload:
                self.send_json(422, {"error": payload.get("error", "截图识别失败")})
                return
            self.send_json(200, payload)
        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "截图识别超时，请换用更清晰或更小的图片"})
        except (RuntimeError, json.JSONDecodeError) as error:
            self.send_json(500, {"error": str(error)})
        finally:
            if temp_path:
                try:
                    os.unlink(temp_path)
                except FileNotFoundError:
                    pass


def main() -> None:
    ensure_ocr_binary()
    server = ThreadingHTTPServer(("127.0.0.1", 8765), QingDunHandler)
    print("青盾原型已启动：http://127.0.0.1:8765")
    print("按 Control+C 可停止。截图仅在本机临时处理，识别后立即删除。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n青盾原型已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
