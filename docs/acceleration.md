# Inference devices · 推理设备

[Home / 首页](../README.md) · [Setup](quickstart.en.md) · [安装](quickstart.md)

## Linux x86-64 · Development checkout

The frozen RC1 and RC2 archives predate this option. Use the new desktop launcher in a separate directory. Finish active tasks and run `./stop` before changing modes. Choose **one** command.

| Command | Managed Ollama |
|---|---|
| `./start --device auto` | Default for new instances. Try NVIDIA GPU 0. If detection, startup or chat offload fails, retry on CPU. |
| `./start --device gpu` | Require positive GPU memory use for the default chat model after generation. Partial offload counts. No silent CPU fallback. |
| `./start --device cpu` | Skip GPU discovery and hide GPUs from managed Ollama. |

The launcher remembers the policy per instance, including desktop double-clicks. Auto rechecks on each start. Run `./start doctor` to detect a candidate, then `./start status` after startup to see actual model placement. Reopen **模型配置** to refresh the Web view. Idle models can unload. GPU mode covers Ollama inference. OCR, indexing and graph traversal continue to use CPU.

The preferred route is NVIDIA Container Toolkit. If Docker cannot provide GPU 0, compatible native Linux hosts may use the [narrow device mapping](../compose.cuda.yaml) with three read-only driver libraries from one of `/usr/lib/x86_64-linux-gnu`, `/usr/lib64` or `/usr/lib`. Run `./start devices` for a download-free preview. The launcher never installs drivers or restarts Docker. Only the model container receives device access. Other vendors and multi-GPU scheduling are untested. A first CUDA load can take longer than CPU startup.

For an existing service, start a fresh instance with `./start --ollama http://127.0.0.1:11434 --device auto`. The endpoint owns device selection. Forced modes check the default chat model through `/api/ps` after warmup and fail on unknown or incompatible placement. The launcher never reconfigures or stops the external service. Changing the chat model in the UI does not force a new allocation policy on that service.

## 中文说明

此功能仅适用于 RC2 之后的开发版。请在单独目录运行。首次启动或双击默认自动选择，之后记住该实例的选择。切换前等任务完成并执行 `./stop`，再任选一项。

| 命令 | 托管模式的行为 |
|---|---|
| `./start --device auto` | 每次启动探测 NVIDIA 0 号卡。未检出、启动失败或默认对话模型未使用显存时，改用 CPU。 |
| `./start --device gpu` | 预热后要求默认对话模型使用显存，允许部分卸载到显卡。未确认时报告失败，不静默切回 CPU。 |
| `./start --device cpu` | 跳过显卡探测，托管模型仅用 CPU。 |

使用 `./start doctor` 检查候选设备。启动后用 `./start status` 或重新打开工作台「模型配置」查看对话和向量模型的实际驻留情况。空闲卸载后可能显示未知。GPU 用于 Ollama 推理，OCR、建索引和图遍历仍使用 CPU。

优先使用 Docker 的 NVIDIA 支持。若不可用，兼容的 Linux 主机可将 0 号显卡、控制与 UVM 设备传给模型容器，并只读挂载三份驱动库。依次检查 `/usr/lib/x86_64-linux-gnu`、`/usr/lib64`、`/usr/lib`，要求三份库位于同一目录。可运行 `./start devices` 预检，无需下载。启动器不会安装驱动或重启 Docker。首次加载 CUDA 可能较慢。显存紧张时先结束不需要的显卡任务，或切换到 CPU。其他品牌显卡和多卡调度未验证。

外部模式首次运行 `./start --ollama http://127.0.0.1:11434 --device auto`。实际设备由已有服务决定。显式指定 gpu 或 cpu 时，启动器在预热后检查默认对话模型的显存占用，不符合或无法确认即提示失败。不会修改或停止已有服务。

## Reproduce · 复验

Use two fresh directories with the same read-only model cache, one at a time. On each copy set `DEVICE=cpu` or `DEVICE=gpu`. Use the same free port. The browser test needs Node.js, Playwright and Chromium. Run only on disposable instances as the test imports a collection.

准备两个全新目录，顺序测试，使用相同的只读模型缓存和空闲端口。第一份设置 `DEVICE=cpu`，第二份改为 `DEVICE=gpu`。浏览器测试需要 Node.js、Playwright 和 Chromium。请用独立测试实例。

```bash
set -e
DEVICE=cpu
export AGRAG_INSTANCE="eval$DEVICE" WEB_PORT=18951
./start --device "$DEVICE" --offline --models "$HOME/.ollama/models" --port "$WEB_PORT" --no-browser
./start audit
./start status
node tests/welcome.cjs
REPEAT_SAMPLE=1 node tests/welcome.cjs
project=$(head -1 ".runtime/docker-$AGRAG_INSTANCE/stack.env" | cut -c2-)
docker exec -i "$project-server-1" python3 -B - < tests/model_benchmark.py
./stop
```


## Local measurements · 同机实测

2027-01-01 · Linux x86-64 · Ryzen 5 5600X · 32 GB RAM · GeForce RTX 3080 10 GB · Ollama 0.40.25

Both runs used the same read-only model cache, `qwen3.5:9b-q4_K_M` (56671c2ab938) and `qwen3-embedding:0.6b` (ac6da0dfba84). Each managed model container had the same 3 CPU and 9 GiB RAM limits and 4096 context. The GPU run used native NVIDIA device mapping.

两组均从空白实例启动，复用相同镜像和只读权重。模型容器的 CPU、内存和上下文限制相同。GPU 组使用原生设备映射。问题为「星澜号停靠的码头位于哪个港区？」。

| Measurement / 指标 | CPU | GPU |
|---|---:|---:|
| Startup to ready / 启动到就绪（秒） | 76 | 147 |
| First question / 首次问答（秒） | 57.82 | 7.16 |
| Repeat question / 重复问答（秒） | 22.66 | 3.88 |
| Startup + first question / 启动与首次问答耗时之和（秒） | 133.82 | 154.16 |
| Median generation / 生成速度中位数（tokens/s） | 3.64 | 97.73 |
| Median direct request / 直连模型耗时中位数（秒） | 14.123 | 0.561 |

**Reading the numbers.** Both browser runs per device returned 芦湾港区, 青石码头 and two sources. App timings exclude startup and downloads. Repeats can reuse cached prompts. Direct inference supplies both passages in the prompt, skips retrieval, uses seed 42 and temperature 0, and takes the median of three requests after one warmup. Tokens/s measures decoding only. The first CUDA load adds overhead. These are observations on one machine and one question.

**如何解读。** 两组各用浏览器提问两次，均查到青石码头和芦湾港区，返回 arrival.md、harbor.md 两份来源。问答采用应用报告的耗时，不含启动、下载。重复提问可能命中缓存。纯模型测试直接提供两份资料，不经过检索，固定种子 42、温度 0，预热一次后取三次中位数。每秒生成量只统计解码。首次 CUDA 加载有额外开销。单机单题的结果不能推算所有文档、问题或显卡的收益。

On this run Ollama reported 100% GPU for both models (5338 MiB chat, 1163 MiB embeddings). The CPU baseline used the same model container CPU quota, not the entire workstation. The Docker NVIDIA reservation path was checked through Compose configuration and policy tests only. Automatic CPU fallback was tested with simulated failures.

本机 Ollama 两个模型均报告 100% GPU，对话模型 5338 MiB，向量模型 1163 MiB。CPU 对照组使用项目原有容器配额，未使用整机全部算力。标准 Docker NVIDIA 接口仅通过配置解析和策略测试。自动回退场景使用模拟故障验证。
