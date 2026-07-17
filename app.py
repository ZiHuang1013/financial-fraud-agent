import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from src.detector import FraudDetector, LLMFraudDetector

HTML = Path("web/index.html").read_bytes()
rules, llm = FraudDetector(), LLMFraudDetector()

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/status":
            return self.send_json({"llm_configured": llm.configured, "model": llm.model})
        if self.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(HTML))); self.end_headers(); self.wfile.write(HTML); return
        self.send_error(404)

    def do_POST(self):
        if self.path != "/api/analyze": return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(size).decode("utf-8"))
            text, amount = str(data.get("text", "")).strip(), float(data.get("amount", 0) or 0)
            if not text: return self.send_json({"error": "请输入待分析内容"}, 400)
            engine, warning = data.get("engine", "auto"), ""
            if engine in {"auto", "llm"} and llm.configured:
                try: result = llm.analyze(text, amount)
                except Exception as exc:
                    if engine == "llm": raise
                    result, warning = rules.analyze(text, amount), f"模型调用失败，已回退规则模式：{exc}"
            else:
                result = rules.analyze(text, amount)
                if engine == "auto" and not llm.configured: warning = "尚未配置 API Key，当前使用规则模式"
            output = result.to_dict(); output["warning"] = warning; self.send_json(output)
        except Exception as exc: self.send_json({"error": str(exc)}, 500)

    def log_message(self, format, *args): pass

if __name__ == "__main__":
    print("青盾 Demo 已启动：http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
