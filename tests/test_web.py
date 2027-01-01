"""Host-only boundary checks. No Docker service or model required."""
import http.client
import json
from pathlib import Path
import sys
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deploy"))
import web_server as web


class WebTests(unittest.TestCase):
    def test_upload(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in ("../x.md", "foo\\bar.md", ".env", "x.exe", "/test.md", "x\n.md"):
                with self.assertRaises(ValueError):
                    web.save_files(folder, [{"name": name, "data": "YQ=="}])
            item = {"name": "新资料.md", "data": "YQ=="}
            self.assertEqual(Path(web.save_files(folder, [item])[0]).read_bytes(), b"a")
            with self.assertRaises(ValueError):
                web.save_files(folder, [item])
            with self.assertRaises(ValueError):
                web.save_files(folder, [item] * 33)

    def test_config(self):
        config = dict(chat="demo", temperature=0, hops=3)
        inventory = {"chats": ["demo"]}
        self.assertEqual(web.validate_config(config, inventory), config)
        for change in (dict(chat="external"), dict(temperature=1.1), dict(hops=True), dict(hops=9)):
            with self.assertRaises(ValueError):
                web.validate_config({**config, **change}, inventory)

    def test_device_visibility(self):
        import accelerator
        inventory = {"chats": ["chat"], "embedding": "embed"}
        rows = [{"name": "unrelated", "size_vram": 12}, {"name": "chat", "size_vram": 2**21},
                {"name": "embed", "size_vram": 0}]
        with patch.object(web, "DESKTOP", True), patch.object(web, "INVENTORY", inventory, create=True):
            with patch.object(accelerator, "loaded", return_value=rows):
                self.assertEqual(web.dispatch("device", {}), {
                    "chat": {"device": "gpu", "mib": 2}, "embed": {"device": "cpu", "mib": 0}})
            with patch.object(accelerator, "loaded", side_effect=OSError()):
                self.assertEqual(web.dispatch("device", {}), {})

    def test_busy(self):
        with patch.dict(web.JOB, status="running"):
            with self.assertRaisesRegex(ValueError, "正在运行"):
                web.dispatch("import", {"key": "example"})

    def test_http_boundary(self):
        with web.ThreadingHTTPServer(("127.0.0.1", 0), web.Handler) as server:
            host, port = server.server_address
            server.address = f"{host}:{port}"
            thread = Thread(target=server.serve_forever)
            thread.start()
            try:
                def request(path, **headers):
                    conn = http.client.HTTPConnection(host, port, timeout=3)
                    try:
                        conn.request("POST", path, json.dumps({}), {
                            "Origin": "http://" + server.address,
                            "Content-Type": "application/json", **headers})
                        return conn.getresponse().status
                    finally:
                        conn.close()

                self.assertEqual(request("/api/config", Origin="https://example.org"), 403)
                self.assertEqual(request("/api/config", Host="example.org"), 403)
                self.assertEqual(request("/api/config", **{"Content-Type": "text/plain"}), 403)
                self.assertEqual(request("/api/ask"), 400)
                self.assertEqual(request("/api/state", **{"Content-Length": "20000"}), 400)
                with web.UPLOAD:
                    self.assertEqual(request("/api/import"), 409)
                conn = http.client.HTTPConnection(host, port, timeout=3)
                conn.request("GET", "/")
                response = conn.getresponse()
                self.assertEqual(response.status, 200)
                self.assertNotIn("unsafe-inline", response.getheader("Content-Security-Policy"))
                self.assertEqual(response.getheader("Referrer-Policy"), "no-referrer")
                response.read()
                conn.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
