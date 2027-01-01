"""Loopback-only console for a single trusted local user."""
import base64
import binascii
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from threading import BoundedSemaphore, Lock, Thread
import time

from readers import FORMATS, MAX_BYTES

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = os.getenv("AGR_DESKTOP") == "1"
STACK = [sys.executable, "-B", str(Path(__file__).with_name("console_task.py"))] if DESKTOP else [str(ROOT / "deploy/stack")]
WEB = ROOT / "web"
STATE = ROOT / os.environ.get("AGR_RUNTIME", ".runtime")
PREFS = STATE / "web-config.json"
LOCK = Lock()
UPLOAD = BoundedSemaphore(1)
JOB = {}
ASSETS = {"/": ("index.html", "text/html"), "/ui.js": ("ui.js", "application/javascript"),
          "/ui.css": ("ui.css", "text/css")}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def stack(args, config=None):
    env = os.environ.copy()
    if config:
        env.update(AGR_WEB="1", AGR_CHAT=config["chat"], AGR_TEMP=str(config["temperature"]),
                   AGR_HOPS=str(config["hops"]), KAG_GRAPH_MAX_HOPS=str(config["hops"]))
    result = None
    with subprocess.Popen([*STACK, *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          cwd=ROOT, env=env, text=True) as proc:
        for line in proc.stdout:
            if line.startswith("PROGRESS "):
                _, stage, done, total = line.split()
                with LOCK:
                    JOB.update(stage=stage, done=int(done), total=int(total))
            elif line.startswith("{"):
                result = json.loads(line)
            elif "Collection already exists" in line:
                error = "当前库已存在，请换一个知识库标识。"
            elif "OCR" in line and ("Error:" in line or "unavailable" in line):
                error = "未识别到文字，请检查图片质量、空白页和 OCR 安装。"
            elif "encrypted PDF" in line:
                error = "请先解密 PDF。"
    if proc.returncode or result is None:
        raise ValueError(locals().get("error", "处理失败。请检查文件格式、服务状态及模型配置。"))
    return result


def validate_config(data, inventory):
    require(data.get("chat") in inventory["chats"], "请选择已安装的模型。")
    require(type(data.get("hops")) is int and 1 <= data["hops"] <= 8, "检索深度应为 1 至 8。")
    require(type(data.get("temperature")) in (int, float) and 0 <= data["temperature"] <= 1,
            "温度应为 0 至 1。")
    return {k: data[k] for k in ("chat", "temperature", "hops")}


def save_files(folder, files):
    require(isinstance(files, list) and 1 <= len(files) <= 32, "请选择 1 至 32 个文件。")
    paths, size = [], 0
    for item in files:
        require(isinstance(item, dict) and isinstance(item.get("name"), str)
                and isinstance(item.get("data"), str), "无效文件。")
        name = item["name"]
        require(name == Path(name).name and name.isprintable() and len(name.encode()) <= 240
                and not name.startswith(".") and not any(x in name for x in "/\\")
                and Path(name).suffix.lower() in FORMATS, "文件名或格式不支持。")
        path = folder / name
        require(not path.exists(), "请勿上传同名文件。")
        raw = base64.b64decode(item["data"], validate=True)
        size += len(raw)
        require(0 < len(raw) <= MAX_BYTES and size <= 3 * MAX_BYTES, "文件为空或超过大小限制。")
        path.write_bytes(raw)
        paths.append(str(path))
    return paths


def worker(action, key, data, config):
    try:
        if action == "import":
            with tempfile.TemporaryDirectory(dir=STATE) as tmp:
                files = save_files(Path(tmp), data["files"])
                result = stack(["import", key, *files], config)
        else:
            result = stack(["ask", key, data["question"]], config)
            result["question"] = data["question"]
        with LOCK:
            if key not in INVENTORY["collections"]:
                INVENTORY["collections"].append(key)
            JOB.update(finished=time.time(), status="done", result=result, stage="done")
    except Exception as exc:
        with LOCK:
            detail = str(exc) if type(exc) is ValueError else "处理失败，请检查文件或本地服务。"
            JOB.update(finished=time.time(), status="error", message=detail)


def dispatch(action, data):
    global CONFIG
    if action == "device":
        if not DESKTOP:
            return {}
        from accelerator import loaded, placement
        try:
            rows = loaded()
            result = {}
            for name in [*INVENTORY["chats"], INVENTORY["embedding"]]:
                kind, size = placement(rows, name)
                if size is not None:
                    result[name] = {"device": kind, "mib": size // 2**20}
            return result
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return {}
    if action == "state":
        with LOCK:
            return {**INVENTORY, "config": CONFIG, "job": JOB.copy()}
    if action == "config":
        updated = validate_config(data, INVENTORY)
        with LOCK:
            temp = PREFS.with_suffix(".tmp")
            temp.write_text(json.dumps(updated))
            temp.replace(PREFS)
            CONFIG = updated
        return updated
    key = data.get("key", "")
    require(re.fullmatch("[a-z][a-z0-9]{0,19}", key), "库标识应以小写字母开头，仅含小写字母和数字，最多 20 位。")
    if action == "inspect":
        require(key in INVENTORY["collections"], "未知知识库。")
        return stack(["inspect", key])
    require(action in ("ask", "import"), "请求无效。")
    if action == "ask":
        q = data["question"]
        require(isinstance(q, str) and 0 < len(q.strip()) <= 800 and "\x00" not in q, "问题应为 1 至 800 个字符。")
        require(key in INVENTORY["collections"], "请先构建知识库。")
    with LOCK:
        require(JOB.get("status") != "running", "当前有任务正在运行，请稍后再试。")
        JOB.clear()
        JOB.update(id=str(time.time_ns()), status="running", key=key, action=action,
                   stage="upload" if action == "import" else "ask", started=time.time(),
                   question=data.get("question", ""))
        Thread(target=worker, args=(action, key, data, CONFIG.copy()), daemon=True).start()
        return JOB.copy()


class Handler(BaseHTTPRequestHandler):
    timeout = 30
    server_version = "AdaptiveGraphRAG"
    sys_version = ""

    def send(self, status, raw, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address or self.path not in ASSETS:
            return self.send(404, b"{}")
        file, mime = ASSETS[self.path]
        self.send(200, (WEB / file).read_bytes(), mime)

    def do_POST(self):
        if (self.headers.get("Host") != self.server.address or
                self.headers.get("Origin") != "http://" + self.server.address or
                self.headers.get_content_type() != "application/json" or
                not self.path.startswith("/api/")):
            return self.send(403, b"{}")
        upload = self.path == "/api/import"
        if upload and not UPLOAD.acquire(blocking=False):
            return self.send(409, b'{"error":"Upload in progress"}')
        try:
            require(len(self.headers.get_all("Content-Length", [])) == 1
                    and "Transfer-Encoding" not in self.headers, "无效请求长度。")
            length = int(self.headers["Content-Length"])
            limit = 65 * 1024 * 1024 if upload else 16 * 1024
            require(0 < length <= limit, "请求体过大。")
            raw = self.rfile.read(length)
            require(len(raw) == length, "请求不完整。")
            data = json.loads(raw)
            del raw
            require(isinstance(data, dict), "无效请求。")
            out = dispatch(self.path[5:], data)
            self.send(200, json.dumps(out, ensure_ascii=False).encode())
        except (TypeError, KeyError, ValueError, RecursionError, binascii.Error, OSError) as exc:
            msg = str(exc) if type(exc) is ValueError else "请求无效或服务不可用。"
            self.send(400, json.dumps({"error": msg}).encode())

        finally:
            if upload:
                UPLOAD.release()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    os.umask(0o077)
    INVENTORY = stack(["inventory"])
    CONFIG = dict(chat=INVENTORY["default"], temperature=0, hops=4)
    if PREFS.exists():
        try:
            CONFIG = validate_config(json.loads(PREFS.read_text()), INVENTORY)
        except ValueError:
            print("Saved model unavailable. Using local defaults.")
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    httpd = ThreadingHTTPServer(("0.0.0.0" if DESKTOP else "127.0.0.1", int(sys.argv[1])), Handler)
    httpd.address = "127.0.0.1:" + (os.environ["AGR_PORT"] if DESKTOP else str(httpd.server_port))
    print("http://" + httpd.address, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        if JOB.get("status") == "running":
            print("Waiting for current job to finish…")
            while JOB["status"] == "running":
                time.sleep(1)
        httpd.server_close()
