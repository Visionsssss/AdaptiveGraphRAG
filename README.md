# <img src="docs/assets/mark.svg" width="36" alt=""> AdaptiveGraphRAG

[English](#english) · [中文](#中文) · [安装指南](docs/quickstart.md) · [Setup](docs/quickstart.en.md) · [Changelog](CHANGELOG.md)

![v0.1.0-rc.3 · Linux x86-64 · Docker Compose v2 · Apache-2.0](docs/assets/status.svg)

**Trace an answer across documents.** Build a local knowledge graph, follow directed relationships and check the passages behind an answer.

**从回答追到原文。** 在本机把文档构建成知识图谱，沿有向关系核对跨文档问题的答案。

![AdaptiveGraphRAG · The harbor workbench shows a ship, its dock and the port district with two sources · 港区示例工作台](docs/assets/harbor.png)

## English

[Download RC3 and SHA256SUMS](https://github.com/Visionsssss/AdaptiveGraphRAG/releases/tag/v0.1.0-rc.3) · [What changed](CHANGELOG.md)

Extract RC3 into a new folder. Keep older installations and their data separate. There is no automatic migration.

### Recommended hardware

For one user on Linux x86-64 with RC3's default Docker setup, in order of impact. These are recommendations, not tested minimums.

| Priority | Recommended | If resources are limited |
|---|---|---|
| 1. RAM | **32 GB** | At 16 GB, other apps may leave too little memory. Swapping can slow queries or the model may fail to load. |
| 2. CPU | **6 cores / 12 threads**, e.g. Ryzen 5 5600X | Slower CPUs take longer to build graphs and answer questions. Managed Ollama is capped at 3 CPUs. |
| 3. Storage | **25 GB free on SSD** to start | Allow extra space for documents and indexes. Full disks can interrupt downloads or indexing. |

### Optional GPU acceleration

**RC3 automatically tries NVIDIA GPU 0 only** on Linux x86-64 with managed Ollama. Double-click `Start.desktop` or run `./start` on first use. If startup cannot confirm chat model offload, auto mode retries on CPU. AMD and Intel users can connect a compatible host Ollama service (see below). GPU acceleration covers model inference. OCR and graph traversal run on CPU.

- **Compatibility.** [Ollama lists](https://docs.ollama.com/gpu) CUDA compute capability 5.0 or higher and NVIDIA driver 550 or newer. Compute capabilities 5.0 and 5.2 require driver 570 or newer. The model container must also have GPU access.
- **Recommended VRAM.** Allow **8 GB or more** for the default models. This is a planning estimate. Other applications and longer contexts can reduce available headroom. With less free VRAM, inference may use both CPU and GPU.
- **Tested hardware.** We tested only the **GeForce RTX 3080 10 GB**. [Our benchmark](docs/acceleration.md) recorded 5,338 MiB for chat and 1,163 MiB for embeddings.

**Check acceleration in the project directory** (RC3 commands are unavailable in RC2).

| When | Command | What to check |
|---|---|---|
| Before startup | `./start devices` | Preview GPU availability without downloading models. Container support remains unverified until the Ollama image is cached. |
| Immediately after a question | `./start status` | Check each loaded model for **GPU** and nonzero VRAM. Partial offload counts. A candidate backend of `gpu` or `cuda` alone does not confirm use. |

You can also reopen **模型配置** to check placement. To switch, finish active jobs and run `./stop`. Choose `./start --device gpu` (fails without verified chat offload), `./start --device cpu` or `./start --device auto`. The instance remembers your choice.

<details>
<summary>NVIDIA still running on CPU?</summary>

1. Run `nvidia-smi` and check GPU 0 and free VRAM. If unavailable, install or update your distribution’s NVIDIA driver and check [Ollama compatibility](https://docs.ollama.com/gpu).
2. Skip this step if offload works. Otherwise follow [NVIDIA’s guide](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) to add the package repository and install NVIDIA Container Toolkit. These commands assume Ubuntu/Debian with that repository, system-wide Docker Engine and systemd. **Schedule downtime first. Restarting Docker can interrupt other containers.** For rootless Docker follow NVIDIA’s separate instructions.

```bash
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

3. Run `./stop`, then `./start --device gpu` and `./start status`. Free VRAM or switch to auto if needed. The launcher never installs drivers or restarts Docker.

</details>

<details>
<summary>Existing Ollama, AMD, Intel or other GPUs</summary>

Managed mode does not configure other vendors. Check [Ollama hardware support](https://docs.ollama.com/gpu) first. With your host Ollama running, use a separate instance and an unused port such as 8766.

```bash
ollama pull qwen3.5:9b-q4_K_M
ollama pull qwen3-embedding:0.6b
AGRAG_INSTANCE=external ./start --ollama http://127.0.0.1:11434 --port 8766 --device auto
```

Check PROCESSOR in `ollama ps` after a question. The existing service selects the device. Forced modes only verify placement. Use `AGRAG_INSTANCE=external ./start` and `AGRAG_INSTANCE=external ./stop` thereafter. Stopping the project leaves host Ollama running.

</details>

[Setup and measurements](docs/acceleration.md)

### Try the two-document example

**Which port district does the ship dock in?** [The arrival record](examples/welcome/arrival.md) identifies the dock. [The harbor record](examples/welcome/harbor.md) identifies its district. The **harbor** collection lets you check both steps in the graph.

1. On **Linux x86-64**, start local Docker Engine with Compose v2. Extract the release archive into a writable folder. The Web UI is in Chinese. [English walkthrough with translated controls](docs/quickstart.en.md).
2. Double-click **Start.desktop** or run `./start`. First use downloads container images and about 7 GB of model weights. The launcher prepares the sample and asks your browser to open the [local console](http://127.0.0.1:8765).
3. In **harbor**, send **星澜号停靠的码头位于哪个港区？** Look for **星澜号 → 青石码头 → 芦湾港区** and both source files. Double-click **Stop.desktop** or run `./stop` to retain data and stop.

Already running Ollama? On first launch use `./start --ollama http://127.0.0.1:11434` with [both required tags](docs/quickstart.en.md). For scanned PDFs and images, use `./start --ocr`. Keep the unauthenticated console on a trusted single-user machine.

### Build your own graph

Import Markdown, PDF or Word DOCX files. Follow extraction and indexing progress, inspect a node, and ask a question. Compare the cited passages with the relationship direction. In the [worked example](docs/tour.md), a registration and an announcement identify the organizer of a sailing competition.

AdaptiveGraphRAG extends [OpenSPG/KAG](docs/integration.md) with retrieval planning and directed path checks. Neo4j stores graph relationships. Ollama provides local inference. A retrieved passage may support only part of a generated answer.

[Architecture and screenshots](docs/tour.md) · [Project comparison](docs/compare.md) · [Recorded experiments](benchmarks/README.md) · [Verification](docs/verification.md)

## 中文

[下载 RC3 和 SHA256SUMS](https://github.com/Visionsssss/AdaptiveGraphRAG/releases/tag/v0.1.0-rc.3) · [版本更新说明](CHANGELOG.md)

请将 RC3 解压到新目录，保留旧版目录和数据。此版本不会自动迁移知识库。

### 推荐配置

适用于 Linux x86-64 单用户、RC3 默认 Docker 部署。按对日常使用的影响从高到低排列，以下为建议值，未实测最低配置。

| 优先级 | 推荐配置 | 配置不足的影响 |
|---|---|---|
| 1. 内存 | **32 GB** | 16 GB 机器同时运行其他应用时，可能因频繁使用交换空间而变慢，甚至无法加载模型。 |
| 2. 处理器 | **6 核 12 线程**，如 Ryzen 5 5600X | 处理器较慢会延长建图和问答时间。托管的 Ollama 最多使用相当于 3 个逻辑核的算力。 |
| 3. 存储 | **SSD 预留 25 GB 可用空间** | 文档和索引需额外空间。磁盘空间不足时，下载或建库可能中断。 |

### GPU 加速（可选）

**RC3 的 GPU 自动加速仅尝试 NVIDIA 0 号显卡**，适用于 Linux x86-64 上由项目托管的 Ollama。首次双击 `Start.desktop` 或运行 `./start` 即可。启动时若无法确认对话模型使用了显存，自动模式会改用 CPU 重试。AMD、Intel 用户可按下方说明接入兼容的本机 Ollama 服务。GPU 加速用于模型推理，OCR 和图遍历仍使用 CPU。

- **兼容条件**　按 [Ollama 官方说明](https://docs.ollama.com/gpu)，CUDA 计算能力须达到 5.0，NVIDIA 驱动版本须达到 550。其中，计算能力为 5.0 或 5.2 的显卡需要 570 或更高版本的驱动。模型容器还须能访问显卡。
- **推荐显存**　默认模型建议配备 **8 GB 或以上显存**，这是估算值。其他程序占用显存或上下文较长时，可能需要更多显存。可用显存较少时，模型可能由 CPU 和 GPU 共同运行。
- **实测型号**　目前仅在 **GeForce RTX 3080 10 GB** 上完成实机验证。[本次实测](docs/acceleration.md)中，对话模型占用 5,338 MiB 显存，向量模型占用 1,163 MiB。

**在项目目录中检查加速状态**（以下命令从 RC3 起提供）。

| 检查时机 | 命令 | 如何判断 |
|---|---|---|
| 启动前 | `./start devices` | 无需下载模型即可预检显卡。若尚未缓存 Ollama 镜像，容器能否使用显卡仍待验证。 |
| 提问后立即检查 | `./start status` | 查看各模型是否显示 **GPU** 且显存用量大于零。部分模型层使用显存也算加速。仅看到候选后端 `gpu` 或 `cuda` 还不能确认加速。 |

也可重新打开「模型配置」查看。切换时先等任务结束并运行 `./stop`。再选 `./start --device gpu`（要求对话模型使用显存，失败会报错）、`./start --device cpu` 或 `./start --device auto`。实例记住选择。

<details>
<summary>NVIDIA 显卡仍走 CPU 时如何配置</summary>

1. 运行 `nvidia-smi`，确认 0 号卡可见且有空闲显存。失败时先按发行版说明安装或更新 NVIDIA 驱动，并核对 [Ollama 支持列表](https://docs.ollama.com/gpu)。
2. 若自动模式已经用上 GPU，可跳过此步。否则按 [NVIDIA 官方指南](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) 配置软件源并安装 NVIDIA Container Toolkit。以下命令仅适用于已添加官方源的 Ubuntu/Debian、系统级 Docker Engine 和 systemd。**重启 Docker 可能中断其他容器，请安排维护时间。** Rootless Docker 请按官方专节操作。

```bash
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

3. 在项目目录执行 `./stop`，再运行 `./start --device gpu` 和 `./start status`。显存不足可关闭占用显存的程序或切回自动模式。启动器不会自行安装驱动或重启 Docker。

</details>

<details>
<summary>已有 Ollama，或使用 AMD、Intel 等其他显卡</summary>

托管版不自动配置其他品牌。先按 [Ollama 显卡文档](https://docs.ollama.com/gpu) 确认本机后端支持，再在本机 Ollama 服务运行时执行以下命令。示例使用独立实例和空闲端口 8766，避免改动原实例。

```bash
ollama pull qwen3.5:9b-q4_K_M
ollama pull qwen3-embedding:0.6b
AGRAG_INSTANCE=external ./start --ollama http://127.0.0.1:11434 --port 8766 --device auto
```

提问后用 `ollama ps` 查看 PROCESSOR 列。设备由已有服务决定，强制模式仅校验结果。以后使用 `AGRAG_INSTANCE=external ./start` 和 `AGRAG_INSTANCE=external ./stop`，停止项目会保留已有 Ollama 服务。

</details>

[加速原理与同题实测](docs/acceleration.md)

### 用两份文档验证一次回答

**星澜号停靠的码头位于哪个港区？** [到港记录](examples/welcome/arrival.md)写了船停靠的码头，[港区资料](examples/welcome/harbor.md)写了码头所属的港区。点开工作台中的关系，可以分别核对这两步。

1. 在 **Linux x86-64** 上启动本机 Docker Engine 和 Compose v2，将发布包解压到可写目录。[查看中文安装教程](docs/quickstart.md)。
2. 双击 **Start.desktop** 或运行 `./start`。首次联网下载镜像和约 7 GB 模型，准备好示例库后会请求打开[本机工作台](http://127.0.0.1:8765)。
3. 选择 **harbor**，点击并发送上面的问题。核对 **星澜号 → 青石码头 → 芦湾港区** 和两份原文。双击 **Stop.desktop** 或执行 `./stop`，数据会保留。

已有 Ollama 时，先按教程准备两个模型，首次运行 `./start --ollama http://127.0.0.1:11434`。扫描 PDF 和图片请用 `./start --ocr`。工作台没有登录功能，仅供可信本机单用户使用。

### 构建自己的知识库

上传 Markdown、PDF 或 Word DOCX，观察抽取和索引进度。点击节点查看有向关系，提问后对照原文检查答案。[图文演示](docs/tour.md)用报名登记和赛事公告查出比赛主办方。

项目在 [OpenSPG/KAG](docs/integration.md) 上扩展检索分支选择和有向路径核验，使用 Neo4j 存储图关系，由 Ollama 提供本地推理。命中原文并不保证回答中的每句话都有依据。

[中文详细说明](README.zh-CN.md) · [架构与截图](docs/tour.md) · [项目对比](docs/compare.md) · [实验报告](benchmarks/report.zh-CN.md) · [验证记录](docs/verification.md)


## Roadmap · 后续计划

**Reusing Neo4j paths.** The planner already reads directed relationships from Neo4j. We plan to compare three approaches on the same questions and graph snapshot: reuse the selected paths directly, verify every hop through KAG’s native retrievers, or verify only when needed. We’ll measure database calls, latency, complete path matches and answer quality. A second lookup in the same graph cannot establish whether a fact agrees with the source document.

Planned work includes entity disambiguation, alias merging, cross-document relation completion, conflict detection and claim-level provenance. These capabilities remain outside RC3.

**复用 Neo4j 规划路径。** 规划器已经从 Neo4j 读取了有向关系。我们计划用同一份图谱快照和同一组问题，对比直接复用选中路径、通过 KAG 原生检索器逐跳核验、仅在必要时核验三种方案。通过统计数据库查询次数、响应耗时、完整路径命中率和回答质量，判断哪些重复查询可以省去。在同一图谱中复查关系，仍无法确认事实是否符合原文。

[后续计划](docs/post-upload.md)包括实体消歧、同义实体合并、跨文档关系补全、冲突检测和逐条断言溯源。RC3 暂未提供这些能力。

[Contribute / 参与开发](CONTRIBUTING.md) · [Offline checks / 离线检查](docs/checks.md) · [Security / 安全说明](SECURITY.md) · [Apache-2.0](LICENSE) · [NOTICE](NOTICE) · [组件说明](docs/licenses.md)
