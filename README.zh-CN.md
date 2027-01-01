# AdaptiveGraphRAG

**v0.1.0-rc.3 · 预发布候选版**　[English](README.md#english) · [图文演示](docs/tour.md) · [项目对比](docs/compare.md) · [首次安装](docs/quickstart.md) · [实验报告](benchmarks/report.zh-CN.md) · [安全说明](SECURITY.md) · [更新记录](CHANGELOG.md)

从本地文档构建知识图谱，用 OpenSPG/KAG 和 Neo4j 5 跟踪跨文档问答的检索路径。工作台同时展示回答、关系方向和原文位置。

![两份文档通过青石码头关联，回答指向芦湾港区](docs/assets/harbor.png)

[下载 RC3 和 SHA256SUMS](https://github.com/Visionsssss/AdaptiveGraphRAG/releases/tag/v0.1.0-rc.3) · [版本更新说明](CHANGELOG.md)

请将 RC3 解压到新目录，保留旧版目录和数据。此版本不会自动迁移知识库。

## 推荐配置

适用于 Linux x86-64 单用户、RC3 默认 Docker 部署。按对日常使用的影响从高到低排列，以下为建议值，未实测最低配置。

| 优先级 | 推荐配置 | 配置不足的影响 |
|---|---|---|
| 1. 内存 | **32 GB** | 16 GB 机器同时运行其他应用时，可能因频繁使用交换空间而变慢，甚至无法加载模型。 |
| 2. 处理器 | **6 核 12 线程**，如 Ryzen 5 5600X | 处理器较慢会延长建图和问答时间。托管的 Ollama 最多使用相当于 3 个逻辑核的算力。 |
| 3. 存储 | **SSD 预留 25 GB 可用空间** | 文档和索引需额外空间。磁盘空间不足时，下载或建库可能中断。 |

### GPU 加速（可选）

**RC3 首次双击 Start.desktop 或运行 `./start` 即可自动选卡。** 冻结的 RC2 压缩包不含以下设备命令。Linux x86-64 托管版尝试 NVIDIA 0 号卡，不限定 3080 型号。驱动、Ollama 和可用显存共同决定能否加速。自动模式在启动时无法确认对话模型使用显存就回退 CPU。加速范围是模型推理，OCR 和图遍历仍用 CPU。

- 启动前可运行 `./start devices`，无需下载模型。未缓存 Ollama 镜像时，容器支持情况仍待验证。
- 提问后立即运行 `./start status`，或重新打开「模型配置」。看对应模型的 **GPU 和显存用量**，仅看到候选后端 `gpu` 或 `cuda` 还不能确认加速。部分模型层使用显存也算 GPU 模式。
- 切换时先等任务结束并运行 `./stop`。再选 `./start --device gpu`（要求对话模型使用显存，失败会报错）、`./start --device cpu` 或 `./start --device auto`。实例记住选择。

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

## 第一次使用

在 Linux x86-64 上安装并启动本机 Docker Engine 和 Compose v2。解压后双击 **Start.desktop**，或在项目目录运行 `./start`。首次启动自动下载镜像和两个模型，准备示例并请求打开[本机工作台](http://127.0.0.1:8765)。无需另装 Python 或 Ollama。

选择 **harbor**，发送「星澜号停靠的码头位于哪个港区？」。核对青石码头、芦湾港区及两个文件来源。双击 **Stop.desktop** 或运行 `./stop` 保留数据并停止。仅限可信本机单用户。

已有本机 Ollama？首次运行 `./start --ollama http://127.0.0.1:11434`。详见[安装、模型准备、OCR 与排错](docs/quickstart.md)。

## 文档如何变成回答

```mermaid
flowchart LR
  A[文档与扫描件] --> B[解析与可选 OCR]
  B --> C[关系抽取与向量化]
  C --> D[(Neo4j 图谱和片段)]
  E[提问] --> F[KAG 检索选路]
  D --> F
  F --> G[有向路径核验和文档检索]
  G --> H[本地生成与来源展示]
```

[工作台操作](docs/web.md) · [本地 OCR](docs/ocr.md) · [接入指南](docs/integration.md) · [许可证核查](docs/licenses.md) · [发布检查单](docs/release.md)

## 自动导入 Markdown、PDF、图片和 Word

[文档构建指南](docs/documents.md)介绍如何从自己的文件建库。支持 UTF-8 Markdown、文字或扫描 PDF、图片和 .docx 正文及表格。模型抽取有向关系并保留来源，建库与提问分开运行。普通用户直接在工作台上传。以下 deploy/stack 命令仅用于旧版独立 CLI 实例，与桌面版数据分开。

```bash
export AGRAG_INSTANCE=documents
deploy/stack import museum examples/museum/*
deploy/stack inspect museum
deploy/stack ask museum '绯潮螺标本参加的展览由哪家机构主办？该机构的馆长是谁？'
```

## 旧版 CLI 从空库验证完整问答

查看[独立部署指南](docs/isolated.md)。首次使用需准备固定镜像、Linux Ollama 发行包和两个模型。执行 `deploy/stack init` 后，用 `deploy/stack up` 启动五个隔离服务，`deploy/stack verify` 自动导入运维台账并检查四跳关系、纯文档回答和未知设备拒答。完成后用 `deploy/stack stop` 释放计算资源。

演示用规则解析固定台账，实际调用向量模型、OpenSPG、Neo4j、KAG 检索与聊天模型。此命令仅验证固定台账流程。Web 流程另有浏览器测试。

## 用一个问题理解路径核验

“星弧采集器所在园区由哪个服务站保障？” 来自[虚构设备台账](examples/operations.md)。

```text
星弧采集器 ─安装于→ 银杉机柜 ─位于→ 白鹭机房 ─隶属于→ 云岬园区
蓝湾服务站 ─保障→ 云岬园区
```

最后一步需要沿“保障”关系反向查找。只有提出候选路径的分支核实全部有向边，系统才将其作为完整路径合并。若两个分支分别只查到一半，系统不会拼出一条未经完整核验的路径。路径核验能确认图中有这些关系，仍需核查源文档及抽取质量。

## 快速验证

在仓库根目录执行以下命令。第一条只用 Python 3.10+ 标准库，无需 Docker、模型或数据库。

```sh
python3 benchmarks/check.py
```

如需运行 36 项 KAG 测试，使用 Docker Compose v2。首次拉取需要访问镜像仓库，本地已有对应镜像时可跳过第一行。临时容器不联网，测试结束后自动删除。

```sh
docker compose -f compose.test.yaml pull tests
docker compose -f compose.test.yaml run --rm --no-deps --pull never tests
```

## 怎么读实验结果

在[人力资源](examples/hr.md)和[设备运维](examples/operations.md)两套虚构语料上，18 道题各测两轮。相比前一版 P0-B，P0-C 平均管线耗时从 2.85 秒降至 1.14 秒，向量请求从 120 次降至 58 次，两版都命中 58/58 条预期有向关系条次。

纯文档组也命中 18/18 个核心目标。该结果不能证明图谱提高答案准确率。生成策略也有变化，耗时差异不能全部归因于路由。详见[数据口径](benchmarks/README.md)。

## 代码入口

| 文件 | 用途 |
|---|---|
| [graph_planner.py](integrations/openspg/graph_planner.py) | 候选遍历、分支选择、核验合并及文档补检 |
| [native_hops.py](integrations/openspg/native_hops.py) | 通过 KAG 原生接口逐跳查询 |
| [native_lookup.py](integrations/openspg/native_lookup.py) | Neo4j 实体索引发现和维护 |
| [retrieval_perf.py](integrations/openspg/retrieval_perf.py) | 请求内向量复用、实体缓存和模型适配 |
| [tests](tests/test_graph_planner.py) | 隔离单元测试 |

当前版本依赖固定的 OpenSPG 镜像及其内部接口。接入前请先看[版本和部署边界](docs/integration.md)。代码沿用 [Apache-2.0](LICENSE)，上游来源见 [NOTICE](NOTICE)。
