"""Single-user bootstrap. Never connect to a host Ollama daemon."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys

STACK = "deploy/stack"
TAGS = ("qwen3.5:9b-q4_K_M", "qwen3-embedding:0.6b")
IMAGES = list(dict.fromkeys(line.split()[1] for file in ("compose.patch.yaml", "compose.isolated.yaml")
                            for line in Path(file).read_text().splitlines() if line.strip().startswith("image:")))


class Problem(Exception):
    pass


def run(args, hint, timeout=30):
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=timeout, text=True)
    except (OSError, subprocess.TimeoutExpired):
        raise Problem(hint) from None
    if p.returncode:
        raise Problem(hint)
    return p.stdout.strip()


def missing(cache):
    result = []
    for tag in TAGS:
        manifest = cache / "manifests/registry.ollama.ai/library" / tag.replace(":", "/")
        try:
            data = json.loads(manifest.read_text())
            if not data["layers"]:
                raise ValueError
            for layer in [data["config"], *data["layers"]]:
                digest = layer["digest"]
                if not re.fullmatch("sha256:[0-9a-f]{64}", digest):
                    raise ValueError
                blob = cache / "blobs" / digest.replace(":", "-")
                if not blob.is_file() or blob.stat().st_size != layer["size"]:
                    raise ValueError
        except (KeyError, TypeError, ValueError, OSError):
            result.append(tag)
    return result


def paths(state):
    env = state / "stack.env"
    if env.exists():
        settings = {}
        for line in env.read_text().splitlines():
            key, _, val = line.partition("=")
            if key in ("AGR_BIN", "AGR_CACHE"):
                settings[key] = Path(val.strip("'"))
        if len(settings) != 2:
            raise Problem("实例配置不完整，请保留原目录，改用新实例名。")
        return settings["AGR_BIN"], settings["AGR_CACHE"]
    default = Path(shutil.which("ollama") or "/missing/bin/ollama").resolve().parent.parent
    dist = Path(os.getenv("AGRAG_DIST", default)).resolve()
    local = state / "models"
    default_cache = local if local.exists() else Path.home() / ".ollama/models"
    return dist, Path(os.getenv("AGRAG_MODELS", default_cache)).resolve()


def check_docker():
    hint = "需要本机 Docker Engine 和 Compose v2，请检查 docker info、套接字权限和 docker compose version。"
    host = os.getenv("DOCKER_HOST")
    if not host or os.getenv("DOCKER_CONTEXT"):
        host = run(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], hint)
    if not host.startswith("unix://"):
        raise Problem("仅支持本机 Unix 套接字，请检查 DOCKER_HOST、DOCKER_CONTEXT。")
    version = run(["docker", "compose", "version", "--short"], hint)
    if not re.match(r"v?[2-9]\.", version):
        raise Problem(hint)
    run(["docker", "info", "--format", "{{.ServerVersion}}"], hint)
    print("[通过] Docker 与 Compose", version)


def check_port(port):
    try:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("127.0.0.1", port))
    except OSError:
        raise Problem(f"端口 {port} 无法绑定，请改用 ./start --port 8766 等空闲端口。") from None


def missing_wheels(state):
    absent = []
    for line in Path("deploy/ocr.lock").read_text().splitlines():
        spec, expected = line.split(" --hash=sha256:")
        name, version = spec.split("==")
        pattern = name.replace("-", "_") + "-" + version + "-*.whl"
        if not any(hashlib.sha256(path.read_bytes()).hexdigest() == expected
                   for path in (state / "wheels").glob(pattern)):
            absent.append(spec)
    return absent


def prepare(args, state):
    errors = []
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        errors.append("需要 Linux x86-64。")
    for name in ("bash", "sha256sum", "mktemp", "head", "cut", "unlink"):
        if not shutil.which(name):
            errors.append("缺少命令 " + name + "，请安装 Bash 和 GNU coreutils。")
    parent = next(path for path in (state, state.parent, Path(".")) if path.exists())
    if not os.access(STACK, os.X_OK) or not parent.is_dir() or not os.access(parent, os.W_OK):
        errors.append("检查仓库写权限及 deploy/stack 执行权限。")
    free = shutil.disk_usage(".").free // 2**30
    print(f"[环境] {platform.system()} {platform.machine()} · Python {platform.python_version()} · 可用磁盘 {free} GiB")
    if free < 1:
        errors.append("可用磁盘不足 1 GiB，请先释放空间。")
    if Path("/proc/meminfo").exists():
        match = re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())
        if match and int(match[1]) < 16 * 1024**2:
            print("[提示] 可用内存不足 16 GiB，模型加载可能失败。")
    absent = []
    try:
        check_docker()
        for image in IMAGES:
            if subprocess.run(["docker", "image", "inspect", image], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode:
                absent.append(image)
        print(f"[镜像] 已缓存 {len(IMAGES)-len(absent)}/{len(IMAGES)}")
        if absent and (args.offline or args.action == "doctor"):
            errors.append("缺少固定镜像，请联网运行 ./start 或导入相同摘要的镜像。")
    except Problem as e:
        errors.append(str(e))
    if not args.no_web:
        try:
            check_port(args.port)
        except Problem as e:
            errors.append(str(e))
    dist, cache = paths(state)
    if not os.access(dist / "bin/ollama", os.X_OK) or not (dist / "lib/ollama").is_dir():
        errors.append("缺少 Ollama，请安装 Linux 发行包并设置 AGRAG_DIST 指向含 bin/ollama 和 lib/ollama 的目录。")
    if any(c in str(path) for path in (dist, cache, state.resolve()) for c in ("'", "\n", ":", ",")):
        errors.append("请使用不含单引号、换行、冒号和逗号的部署路径。")
    need = missing(cache)
    if need:
        print("[缺失或大小异常]", ", ".join(need))
        if args.action == "doctor" or not args.download_models or (
                (state / "stack.env").exists() and cache != (state / "models").resolve()):
            errors.append("请补全 AGRAG_MODELS 缓存，或在新实例使用 ./start --download-models。")
        elif free < 9:
            errors.append("独立下载模型需要至少 9 GiB 可用磁盘。")
    else:
        print("[通过] 模型清单与文件大小", *TAGS)
    if args.ocr:
        if (state / "packages/rapidocr_onnxruntime").is_dir():
            print("[OCR] 已安装")
        elif args.offline:
            absent_wheels = missing_wheels(state)
            if absent_wheels:
                errors.append(f"离线 OCR 缺少校验通过的安装包，请放入 {state}/wheels：" + ", ".join(absent_wheels))
            else:
                print("[OCR] 离线安装包已校验")
        else:
            print("[OCR] 启动时将按锁定版本安装，缺少的包从 PyPI 获取。")
    if errors:
        raise Problem("\n".join(errors))
    if args.action == "doctor":
        return
    for image in absent:
        print("[下载镜像]", image.split("@")[0])
        run(["docker", "pull", image], "镜像下载失败，请检查仓库连通性及 Docker 磁盘空间。", 1800)
    if need:
        cache = (state / "models").absolute()
        if cache.is_symlink():
            raise Problem("拒绝向软链接模型目录写入。")
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        print("[下载模型] 使用临时容器，可能需要数分钟。")
        run(["docker", "run", "--rm", "--pull", "never", "--user", f"{os.getuid()}:{os.getgid()}",
             "--cpus", "2", "--memory", "2g", "-e", "HOME=/tmp", "-e", "OLLAMA_MODELS=/weights",
             "-e", "OLLAMA_HOST=127.0.0.1:11434", "-e", "OLLAMA_NOPRUNE=1",
             "-v", f"{dist}:/opt/ollama:ro", "-v", f"{cache}:/weights",
             "-v", f"{Path('deploy/fetch_models.sh').resolve()}:/fetch.sh:ro",
             "--entrypoint", "/bin/sh", IMAGES[0], "/fetch.sh", *TAGS],
            "模型下载失败，请检查网络、磁盘和模型标签，再次运行可复用已下载文件。", None)
        if missing(cache):
            raise Problem("模型缓存不完整，请检查网络与磁盘后重试。")
    os.environ.update(AGRAG_DIST=str(dist), AGRAG_MODELS=str(cache))


def main():
    cli = argparse.ArgumentParser(description="本地知识工作台 · 首次安装和启动")
    cli.add_argument("action", choices=("up", "doctor", "stop"), nargs="?", default="up")
    cli.add_argument("--port", type=int, default=8765, help="本机 Web 端口")
    cli.add_argument("--no-web", action="store_true", help="完成部署后退出，保留后台服务")
    cli.add_argument("--no-sample", action="store_true", help="跳过示例库")
    cli.add_argument("--ocr", action="store_true", help="安装本地 OCR 组件")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--offline", action="store_true", help="禁止下载")
    group.add_argument("--download-models", action="store_true", help="缺模型时下载到实例专用目录")
    args = cli.parse_args()
    name = os.environ.setdefault("AGRAG_INSTANCE", "quickstart")
    if not re.fullmatch("[a-z][a-z0-9_-]{0,31}", name) or not 1 <= args.port <= 65535:
        cli.error("实例名应为小写字母开头的 1–32 位小写字母、数字、下划线或短横线，端口为 1–65535。")
    state = Path(".runtime") / name
    if state.is_symlink() or state.parent.is_symlink():
        raise Problem("实例目录不可为符号链接。")
    print("[实例]", name)
    if args.action == "stop":
        check_docker()
        if (state / "stack.env").exists():
            run([STACK, "stop"], "停止失败，请检查实例状态。", 180)
        print("已停止，保留实例数据。")
        return
    prepare(args, state)
    if args.action == "doctor":
        if (state / "stack.env").exists():
            run([STACK, "check"], "已有实例配置无效，请检查文件权限和 Compose 配置。")
            print(run([STACK, "status"], "无法读取实例状态。"))
        print("预检完成，未启动或安装服务。")
        return
    if not (state / "stack.env").exists():
        run([STACK, "init"], "实例初始化失败，请检查目录权限和模型路径。")
    run([STACK, "check"], "Compose 配置无效，请检查路径和 Compose 版本。")
    if args.ocr and not (state / "packages/rapidocr_onnxruntime").is_dir():
        print("[安装] 本地 OCR")
        run([STACK, "ocr-setup"] + (["--offline"] if args.offline else []),
            "OCR 安装失败，请检查 PyPI 网络或实例 wheels 目录与 deploy/ocr.lock。", 1200)
    print("[启动] 等待五个独立容器就绪…")
    run([STACK, "up"], "容器未就绪，请用 ./start doctor --no-web 检查状态、内存和磁盘。", 420)
    print(run([STACK, "audit"], "隔离检查未通过，请停止此实例，核对挂载、端口及网络。"))
    print("[初始化] 检查 1024 维向量与本地生成模型…")
    print(run([STACK, "warmup"], "模型推理失败，请检查可用内存、Ollama 版本和权重完整性。", 420))
    if not args.no_sample:
        print("[示例] 导入或复用 harbor 知识库…")
        result = run([STACK, "import", "harbor", "examples/welcome/arrival.md", "examples/welcome/harbor.md"],
                     "示例导入失败，请检查模型和内存。若 harbor 已被占用，可用 --no-sample 跳过。", 1200)
        summary = json.loads(result.splitlines()[-1])
        print(f"harbor · {summary['entities']} 个实体，{len(summary['relations'])} 条关系")
        print("试问：星澜号停靠的码头位于哪个港区？")
    print("停止后台服务：在相同环境下执行 ./start stop")
    if not args.no_web:
        print("等待工作台启动，按 Ctrl+C 结束前台进程。")
        os.execv(STACK, [STACK, "web", str(args.port)])


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    try:
        main()
    except BrokenPipeError:
        sys.stdout = None
        sys.exit(1)
    except (Problem, OSError, ValueError) as exc:
        print("[未完成]", exc if isinstance(exc, Problem) else "请检查目录权限、配置及服务返回格式。",
              file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
