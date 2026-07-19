import json
import subprocess
import unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import app


class IntegratedAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def get(self, path):
        with urlopen(f"{self.base_url}{path}", timeout=10) as response:
            return response.status, response.headers, response.read()

    def post(self, path, payload):
        request = Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=20) as response:
            return response.status, response.headers, response.read()

    def test_both_frontends_are_served(self):
        status, _, legacy = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("金融欺诈识别", legacy.decode("utf-8"))

        status, _, qingdun = self.get("/qingdun/")
        self.assertEqual(status, 200)
        self.assertIn("青盾转账安全助手", qingdun.decode("utf-8"))

        status, headers, script = self.get("/qingdun/app.js?v=test")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers.get_content_type())
        self.assertIn("enrichWithTeamAgent", script.decode("utf-8"))

    def test_health_endpoint_reports_local_capabilities(self):
        with patch.object(app, "ensure_ocr_ready", return_value=False):
            status, _, body = self.get("/api/health")
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertTrue(payload["offline_rules"])
        self.assertTrue(payload["report_pdf"])

    def test_team_agent_endpoint_returns_structured_result(self):
        status, headers, body = self.post(
            "/api/analyze",
            {"text": "内部消息稳赚，要求立刻转账且不要告诉家人", "amount": 10000, "engine": "rules"},
        )
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), "application/json")
        self.assertIn(payload["risk_level"], {"低风险", "中风险", "高风险", "极高风险"})
        self.assertIsInstance(payload["hit_signals"], list)

    def test_report_endpoint_returns_pdf(self):
        report_python = app.find_report_python()
        probe = subprocess.run(
            [report_python, "-c", "import reportlab"],
            capture_output=True,
            check=False,
        )
        if probe.returncode != 0:
            self.skipTest("当前 Python 环境未安装 reportlab")

        status, headers, body = self.post(
            "/api/report",
            {
                "event_id": "QD-TEST-001",
                "risk_level": "高风险",
                "risk_score": 86,
                "fraud_type": "虚假投资诈骗",
                "action": "暂停转账",
                "purpose": "投资理财",
                "amount": 3680,
                "recipient_masked": "陌生个人账户",
                "hit_signals": ["高收益承诺", "催促转账"],
                "risk_reason": "测试风险记录。",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), "application/pdf")
        self.assertTrue(body.startswith(b"%PDF"))

    def test_qingdun_does_not_expose_backend_files(self):
        with self.assertRaises(HTTPError) as context:
            self.get("/qingdun/server.py")
        self.assertEqual(context.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
