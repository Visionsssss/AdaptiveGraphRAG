"""Offline regression tests for the launcher, with disposable files only."""
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deploy"))
import first_run as setup


class FirstRun(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_missing_and_malformed(self):
        self.assertEqual(setup.missing(self.root), list(setup.TAGS))
        for tag in setup.TAGS:
            path = self.root / "manifests/registry.ollama.ai/library" / tag.replace(":", "/")
            path.parent.mkdir(parents=True)
            path.write_text("invalid")
        self.assertEqual(setup.missing(self.root), list(setup.TAGS))

    def test_truncated_layer(self):
        tag = setup.TAGS[0]
        path = self.root / "manifests/registry.ollama.ai/library" / tag.replace(":", "/")
        path.parent.mkdir(parents=True)
        item = {"digest": "sha256:" + "a" * 64, "size": 3}
        path.write_text(json.dumps({"config": item, "layers": [item]}))
        blob = self.root / "blobs" / item["digest"].replace(":", "-")
        blob.parent.mkdir()
        blob.write_bytes(b"abc")
        self.assertNotIn(tag, setup.missing(self.root))
        blob.write_bytes(b"ab")
        self.assertIn(tag, setup.missing(self.root))

    def test_instance_paths_survive_environment_change(self):
        (self.root / "stack.env").write_text("AGR_BIN='/one'\nAGR_CACHE='/two'\n")
        with patch.dict(os.environ, AGRAG_DIST="/other", AGRAG_MODELS="/other"):
            self.assertEqual(setup.paths(self.root), (Path("/one"), Path("/two")))

    def test_missing_wheels_without_writes(self):
        self.assertIn("rapidocr-onnxruntime==1.4.4", setup.missing_wheels(self.root))
        self.assertFalse((self.root / "wheels").exists())

    def test_port_in_use(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            sock.listen()
            with self.assertRaisesRegex(setup.Problem, "--port"):
                setup.check_port(sock.getsockname()[1])

    def test_reject_remote_before_docker_command(self):
        with patch.dict(os.environ, {"DOCKER_HOST": "ssh://example.org"}, clear=True), \
                patch.object(setup, "run") as run:
            with self.assertRaises(setup.Problem):
                setup.check_docker()
            run.assert_not_called()

    def test_no_private_stderr_in_errors(self):
        with self.assertRaises(setup.Problem) as error:
            setup.run([sys.executable, "-c", "import sys;sys.exit('private details')"], "hint")
        self.assertEqual(str(error.exception), "hint")


if __name__ == "__main__":
    unittest.main()
