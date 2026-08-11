import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from src.sandbox_agent import SandboxAgent

HTML = Path("web/index.html").read_bytes()
agent = SandboxAgent()

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/status":
            return self.send_json({"llm_configured": agent.configured, "model": agent.model, "agent_version":"Router-Auto","router_version":"router-auto-v1"})
        if self.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(HTML))); self.end_headers(); self.wfile.write(HTML); return
        self.send_error(404)

    def do_POST(self):
        if self.path != "/api/analyze": return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(size).decode("utf-8"))
            text = str(data.get("text", "")).strip()
            if not text: return self.send_json({"error": "请输入待分析内容"}, 400)
            self.send_json(agent.analyze(data))
        except Exception as exc: self.send_json({"error": str(exc)}, 500)

    def log_message(self, format, *args): pass

if __name__ == "__main__":
    print("青盾交易前反诈业务沙箱已启动：http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
