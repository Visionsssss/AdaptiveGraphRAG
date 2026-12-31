"""Fetch the two immutable model snapshots. Only publish a manifest after verified blobs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

SNAPSHOTS = {
    "qwen3-embedding:0.6b": "ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d",
    "qwen3.5:9b-q4_K_M": "56671c2ab9385f9cfcb404638e32cd62d88e3501d44822208363c010179a3c90",
}
ROOT = Path("/weights")


class Registry(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urlparse(newurl)
        if (dest.scheme != "https" or dest.port not in (None, 443) or dest.username
                or not re.fullmatch(r"(registry\.ollama\.ai|[a-f0-9]{32}\.r2\.cloudflarestorage\.com)",
                                    dest.hostname or "")):
            raise ValueError("Unexpected registry origin")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(base, layer):
    sha = layer["digest"].removeprefix("sha256:")
    size = layer["size"]
    if not re.fullmatch("[a-f0-9]{64}", sha) or size <= 0:
        raise ValueError("Invalid model manifest")
    dest = ROOT / "blobs" / ("sha256-" + sha)
    dest.parent.mkdir(exist_ok=True)
    if dest.exists() and dest.stat().st_size == size and checksum(dest) == sha:
        return
    part = dest.with_suffix(".partial")
    offset = part.stat().st_size if part.exists() else 0
    if offset > size:
        part.unlink()
        offset = 0
    print(f"  {sha[:12]} · {size / 2**20:.1f} MiB", flush=True)
    def download(start):
        end = min(size, start + chunk) - 1
        req = Request(base + "blobs/sha256:" + sha, headers={"Range": f"bytes={start}-{end}"})
        for attempt in range(4):
            try:
                with build_opener(Registry).open(req, timeout=120) as response:
                    if response.status == 206:
                        if response.getheader("Content-Range") != f"bytes {start}-{end}/{size}":
                            raise ValueError("Unexpected model range")
                    elif not (response.status == 200 and start == 0 and end == size - 1):
                        raise ValueError("Registry does not support ranges")
                    block = response.read(end - start + 2)
                    if len(block) != end - start + 1:
                        raise OSError("Short download")
                return block
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)

    chunk = 32 * 2**20
    # Bounded batches keep temporary memory independent of the model size.
    with ThreadPoolExecutor(max_workers=4) as pool:
        while offset < size:
            starts = range(offset, min(size, offset + 4 * chunk), chunk)
            for block in pool.map(download, starts):
                with part.open("ab") as out:
                    out.write(block)
                offset += len(block)
                print(f"  {offset * 100 // size}%", flush=True)
    if checksum(part) != sha:
        part.unlink()
        raise ValueError("Model checksum mismatch")
    part.replace(dest)


def install(tag):
    name, version = tag.split(":")
    base = "https://registry.ollama.ai/v2/library/" + name + "/"
    opener = build_opener(Registry)
    with opener.open(base + "manifests/" + version, timeout=60) as response:
        data = response.read(65536)
    if hashlib.sha256(data).hexdigest() != SNAPSHOTS[tag]:
        raise ValueError("Snapshot changed")
    print("Ollama · " + tag, flush=True)
    manifest = json.loads(data)
    for layer in [manifest["config"], *manifest["layers"]]:
        fetch(base, layer)
    target = ROOT / "manifests/registry.ollama.ai/library" / name / version
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".tmp")
    temp.write_bytes(data)
    temp.replace(target)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        try:
            install(name)
        except (OSError, ValueError, KeyError) as exc:
            print("Download error:", type(exc).__name__, str(exc) if type(exc) is ValueError else "")
            sys.exit(1)
