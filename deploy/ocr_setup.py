"""Fetch only pinned wheels. The actual install runs offline in the pinned server image."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

root = Path(sys.argv[1]).resolve()
cache = root / "wheels"
cache.mkdir(exist_ok=True)
lock = Path("deploy/ocr.lock").resolve()
packages = root / "packages"
packages.mkdir(exist_ok=True)
for line in lock.read_text().splitlines():
    spec, expected = line.split(" --hash=sha256:")
    name, version = spec.split("==")
    found = False
    for path in cache.glob(name.replace("-", "_") + "-" + version + "-*.whl"):
        if hashlib.sha256(path.read_bytes()).hexdigest() == expected:
            found = True
            break
    if found:
        continue
    if "--offline" in sys.argv:
        sys.exit(f"Missing verified wheel for {spec}")
    print("Downloading", spec, flush=True)
    with urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60) as response:
        files = json.load(response)["urls"]
    wheel = next(f for f in files if f["digests"]["sha256"] == expected)
    with urlopen(wheel["url"], timeout=120) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        sys.exit(f"Checksum mismatch for {spec}")
    (cache / Path(wheel["filename"]).name).write_bytes(data)

if "--in-container" in sys.argv:
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "--no-index",
                    "--no-compile", "--no-deps", "--only-binary=:all:", "--require-hashes",
                    "--upgrade", "--find-links=" + str(cache), "--target=" + str(packages),
                    "-r", str(lock)], check=True)
    sys.exit(0)

image = next(s.split()[1] for s in Path("compose.patch.yaml").read_text().splitlines()
             if s.strip().startswith("image:"))
import os
subprocess.run(["docker", "run", "--pull", "never", "--rm", "--network", "none",
                "--user", f"{os.getuid()}:{os.getgid()}", "--cpus", "1", "--memory", "1g",
                "-v", f"{cache}:/wheels:ro", "-v", f"{lock}:/ocr.lock:ro",
                "-v", f"{packages}:/packages", "--entrypoint", "python3", image,
                "-m", "pip", "install", "--no-cache-dir", "--no-index", "--no-compile",
                "--no-deps", "--only-binary=:all:", "--require-hashes", "--upgrade",
                "--find-links=/wheels", "--target=/packages", "-r", "/ocr.lock"], check=True)
