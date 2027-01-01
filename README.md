# <img src="docs/assets/mark.svg" width="36" alt=""> AdaptiveGraphRAG

[English](#english) · [中文](#中文) · [安装指南](docs/quickstart.md) · [Setup](docs/quickstart.en.md) · [Changelog](CHANGELOG.md)

![v0.1.0-rc.2 · Linux x86-64 · Docker Compose v2 · Apache-2.0](docs/assets/status.svg)

**Trace an answer across documents.** Build a local knowledge graph, follow directed relationships and check the passages behind an answer.

**从回答追到原文。** 在本机把文档构建成知识图谱，沿有向关系核对跨文档问题的答案。

![AdaptiveGraphRAG · The harbor workbench shows a ship, its dock and the port district with two sources · 港区示例工作台](docs/assets/harbor.png)

## English

### Recommended hardware

For one user on Linux x86-64 with RC2's default Docker setup, in order of impact. These are recommendations, not tested minimums.

| Priority | Recommended | If resources are limited |
|---|---|---|
| 1. RAM | **32 GB** | At 16 GB, other apps may leave too little memory. Swapping can slow queries or the model may fail to load. |
| 2. CPU | **6 cores / 12 threads**, e.g. Ryzen 5 5600X | Slower CPUs take longer to build graphs and answer questions. Managed Ollama is capped at 3 CPUs. |
| 3. Storage | **25 GB free on SSD** to start | Allow extra space for documents and indexes. Full disks can interrupt downloads or indexing. |

**GPU optional.** The frozen RC2 archive uses CPU inference by default. In the development checkout, `./start --device auto` tries NVIDIA GPU 0 and falls back to CPU. Choose `--device gpu` to require GPU offload or `--device cpu` to disable it. [Setup and measurements](docs/acceleration.md).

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

### 推荐配置

适用于 Linux x86-64 单用户、RC2 默认 Docker 部署。按对日常使用的影响从高到低排列，以下为建议值，未实测最低配置。

| 优先级 | 推荐配置 | 配置不足的影响 |
|---|---|---|
| 1. 内存 | **32 GB** | 16 GB 机器同时运行其他应用时，可能因频繁使用交换空间而变慢，甚至无法加载模型。 |
| 2. 处理器 | **6 核 12 线程**，如 Ryzen 5 5600X | 处理器较慢会延长建图和问答时间。托管的 Ollama 最多使用相当于 3 个逻辑核的算力。 |
| 3. 存储 | **SSD 预留 25 GB 可用空间** | 文档和索引需额外空间。磁盘空间不足时，下载或建库可能中断。 |

**独立显卡可选。** 冻结的 RC2 压缩包默认使用 CPU。开发版 `./start --device auto` 优先尝试 NVIDIA GPU 0，失败后回退 CPU。可用 `--device gpu` 强制显卡加速或 `--device cpu` 仅用处理器。[设置与实测](docs/acceleration.md)。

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

## Evidence and limits · 实验与局限

| Historical policy / 历史方案 | Runs / 次数 | Mean pipeline time / 平均耗时 | Embedding requests / 向量请求 | Expected edges / 预期边命中 |
|---|---:|---:|---:|---:|
| P0-B | 36 | 2.85 s | 120 | 58/58 |
| P0-C | 36 | 1.14 s | 58 | 58/58 |

Two runs over 18 synthetic Chinese questions. Generation settings also changed. Document-only retrieval matched all 18 core targets. These results cannot establish a general accuracy gain or rank frameworks.

以上是 18 道虚构中文问题的两轮历史记录，生成策略也有变化。纯文档组同样命中全部 18 个核心目标。结果不能证明通用准确率提升，也不用于跨项目排名。

## Roadmap · 后续计划

Planned work includes entity disambiguation, alias merging, cross-document relation completion, conflict detection and claim-level provenance. These capabilities remain outside RC2.

[后续计划](docs/post-upload.md)包括实体消歧、同义实体合并、跨文档关系补全、冲突检测和逐条断言溯源。RC2 暂未提供这些能力。

[Contribute / 参与开发](CONTRIBUTING.md) · [Offline checks / 离线检查](docs/checks.md) · [Security / 安全说明](SECURITY.md) · [Apache-2.0](LICENSE) · [NOTICE](NOTICE) · [组件说明](docs/licenses.md)
