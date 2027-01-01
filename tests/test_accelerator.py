"""Run policy and isolation checks without Docker or NVIDIA hardware."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deploy"))
from accelerator import placement, verify
from desktop_audit import check_devices


class Selection(unittest.TestCase):
    def policy(self, device, mode="managed", toolkit=False, native=False):
        code = """
        set -eu
        source deploy/select-device
        die() { exit 12; }
        docker() { echo probe >&2; "$toolkit"; }
        native_cuda() { "$native"; }
        select_device
        echo "$backend"
        """
        return subprocess.run(["bash", "-c", code], cwd=ROOT, text=True, capture_output=True,
                              env=dict(os.environ, mode=mode, device=device, ollama="test",
                                       toolkit=str(toolkit).lower(), native=str(native).lower()))

    def test_driver_search(self):
        for path in ("/usr/lib/x86_64-linux-gnu", "/usr/lib64", "/usr/lib", "/tmp"):
            r = subprocess.run(["bash", "-c", """
                source deploy/select-device
                driver_dir_ready() { [[ $1 == "$wanted" ]]; }
                find_driver_dir && echo "$AGR_DRIVER_DIR"
            """], cwd=ROOT, text=True, capture_output=True, env=dict(os.environ, wanted=path))
            self.assertEqual(r.returncode == 0, path != "/tmp")
            if r.returncode == 0:
                self.assertEqual(r.stdout.strip(), path)

    def test_auto(self):
        for toolkit, native, expected in [(True, True, "gpu"), (False, True, "cuda"),
                                           (False, False, "cpu")]:
            r = self.policy("auto", toolkit=toolkit, native=native)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(r.stdout.splitlines()[-1], expected)

    def test_gpu_required(self):
        self.assertEqual(self.policy("gpu").returncode, 12)

    def test_cpu_and_existing_service(self):
        self.assertEqual(self.policy("cpu", toolkit=True).stdout.strip(), "cpu")
        for device in ("auto", "cpu", "gpu"):
            self.assertEqual(self.policy(device, mode="external").stdout.strip(), "external")

    def test_invalid_mode(self):
        r = subprocess.run([str(ROOT / "start"), "--device", "tpu"],
                           text=True, capture_output=True,
                           env=dict(os.environ, AGRAG_INSTANCE="testbaddevice"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Invalid device", r.stderr)

    def test_startup_retry_and_saved_mode(self):
        # Stand in for Docker to simulate a driver failing after discovery.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for f in ["start", "compose.managed.yaml",
                      "compose.patch.yaml", "compose.isolated.yaml", "deploy/select-device"]:
                (root / f).parent.mkdir(exist_ok=True)
                shutil.copy2(ROOT / f, root / f)
            state = root / ".runtime/docker-test"
            state.mkdir(parents=True)
            (state / "stack.env").write_text("#agrag-0123456789abcdef\n")
            (state / "configuration").write_text("8765\n\n\n")
            (state / "models").mkdir()
            docker = root / "docker"
            docker.write_text(r"""#!/bin/bash
echo "$*" >> calls
case "$*" in
  'context inspect'*) echo unix:///test ;;
  'image inspect'*) exit "${MISSING_IMAGE:-0}" ;;
  *warmup.py\ gpu) exit 1 ;;
  *'network inspect'*) echo true ;;
  *'ps -q --status running') echo example ;;
esac
""")
            docker.chmod(0o755)
            env = dict(os.environ, AGRAG_INSTANCE="test", PATH=folder+":"+os.environ["PATH"],
                       DOCKER_HOST="unix:///test")
            before = (state / "configuration").read_bytes()
            check = subprocess.run([str(root / "start"), "devices"], env=env,
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn("Candidate: gpu", check.stdout)
            self.assertEqual(before, (state / "configuration").read_bytes())
            self.assertNotIn(" pull ", (root / "calls").read_text())
            (root / "calls").write_text("")
            fresh = subprocess.run([str(root / "start"), "devices"], env=dict(env, MISSING_IMAGE="1"),
                                   capture_output=True, text=True)
            self.assertEqual(fresh.returncode, 0, fresh.stderr)
            self.assertIn("unverified", fresh.stdout)
            self.assertNotIn("Candidate:", fresh.stdout)
            self.assertFalse(any(line.startswith(("pull ", "run ")) for line in
                                 (root / "calls").read_text().splitlines()))
            for dev in ("auto", "gpu", "cpu"):
                (root / "calls").write_text("")
                flags = [] if dev == "auto" else ["--device", dev]
                r = subprocess.run([str(root / "start"), "--no-sample", "--no-web", *flags],
                                   capture_output=True, text=True, env=env)
                self.assertEqual(r.returncode == 0, dev != "gpu", r.stderr)
                calls = (root / "calls").read_text()
                self.assertEqual("warmup.py gpu" in calls, dev != "cpu")
                self.assertEqual("warmup.py cpu" in calls, dev != "gpu")
                self.assertEqual("--gpus" in calls, dev != "cpu")
                self.assertEqual((state / "configuration").read_text().splitlines()[3], dev)


class Placement(unittest.TestCase):
    def test_report(self):
        rows = [{"name": "embed", "size_vram": 8}, {"model": "chat", "size_vram": 0}]
        self.assertEqual(placement(rows, "chat"), ("cpu", 0))
        self.assertEqual(placement(rows, "embed"), ("gpu", 8))
        self.assertEqual(placement(rows, "other"), ("unknown", None))
        with redirect_stdout(StringIO()):
            for target, expected in [("other", "cpu"), ("chat", "gpu"), ("embed", "cpu")]:
                with self.assertRaises(RuntimeError):
                    verify(rows, target, expected)

    def test_restricted_devices(self):
        host = dict(Privileged=False, DeviceRequests=[], Devices=[
            dict(PathOnHost=d, PathInContainer=d, CgroupPermissions="rw")
            for d in ("/dev/nvidia0", "/dev/nvidiactl", "/dev/nvidia-uvm")])
        check_devices(host, "models", "managed", "cuda")
        for name, mode, backend in [("server", "managed", "cuda"),
                                    ("models", "managed", "cpu"), ("models", "external", "cuda")]:
            with self.assertRaises(SystemExit):
                check_devices(host, name, mode, backend)
        host["Devices"][0]["PathOnHost"] = "/dev/nvidia1"
        with self.assertRaises(SystemExit):
            check_devices(host, "models", "managed", "cuda")
        host.update(Devices=[], DeviceRequests=[dict(Driver="nvidia", DeviceIDs=["0"],
                                                     Capabilities=[["gpu"]])])
        check_devices(host, "models", "managed", "gpu")
        host["DeviceRequests"][0]["DeviceIDs"] = ["0", "1"]
        with self.assertRaises(SystemExit):
            check_devices(host, "models", "managed", "gpu")


if __name__ == "__main__":
    unittest.main()
