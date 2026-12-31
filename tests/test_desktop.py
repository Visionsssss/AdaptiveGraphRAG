"""Offline launcher policy and snapshot integrity tests. No Docker daemon needed."""
from hashlib import sha256
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from deploy import weights


class Desktop(unittest.TestCase):
    def reject(self, *args, reason):
        result = subprocess.run([str(BASE / "start"), *args], capture_output=True, text=True,
                                env=dict(os.environ, AGRAG_INSTANCE="testinvalidrc2"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(reason, result.stderr)

    def test_endpoint(self):
        for url in ("https://127.0.0.1:11434", "http://example.org:11434", "http://127.0.0.1:80/x"):
            self.reject("--ollama", url, reason="Use http://127.0.0.1:PORT")

    def test_conflict(self):
        self.reject("--ollama", "http://127.0.0.1:8765", reason="conflicting")
        self.reject("--models", "/cache", "--ollama", "http://127.0.0.1:1", reason="cannot be combined")

    def test_port(self):
        for port in ("0", "65536", "1.2", "0080"):
            self.reject("--port", port, reason="Invalid Web port")

    def test_redirect(self):
        with self.assertRaises(ValueError):
            weights.Registry().redirect_request(None, None, 302, "", {}, "https://example.org/model")

    def test_snapshot_change(self):
        with patch.object(weights, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(b"{}")
            with self.assertRaisesRegex(ValueError, "Snapshot changed"):
                weights.install(next(iter(weights.SNAPSHOTS)))

    def test_resume_and_integrity(self):
        data = b"example"
        digest = sha256(data).hexdigest()
        layer = {"digest": "sha256:" + digest, "size": len(data)}
        with tempfile.TemporaryDirectory() as root, patch.object(weights, "ROOT", Path(root)), \
                patch.object(weights, "build_opener") as opener:
            target = Path(root) / "blobs" / ("sha256-" + digest)
            target.parent.mkdir()
            part = target.with_suffix(".partial")
            for body in (b"xxxx", data[3:]):
                part.write_bytes(data[:3])
                reply = io.BytesIO(body)
                reply.status = 206
                reply.getheader = lambda _: "bytes 3-6/7"
                opener.return_value.open.return_value = reply
                if body == b"xxxx":
                    with self.assertRaisesRegex(ValueError, "checksum"):
                        weights.fetch("https://registry.ollama.ai/", layer)
                    self.assertFalse(target.exists())
                else:
                    weights.fetch("https://registry.ollama.ai/", layer)
                    self.assertEqual(target.read_bytes(), data)
                self.assertFalse(part.exists())
                req = opener.return_value.open.call_args.args[0]
                self.assertEqual(req.get_header("Range"), "bytes=3-6")


if __name__ == "__main__":
    unittest.main()
