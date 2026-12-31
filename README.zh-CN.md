# AdaptiveGraphRAG

**v0.1.0-rc.1 · 本地候选版**　[English](README.md) · [首次安装](docs/quickstart.md) · [实验报告](benchmarks/report.zh-CN.md) · [安全说明](SECURITY.md) · [更新记录](CHANGELOG.md)

从本地文档构建知识图谱，用 OpenSPG/KAG 和 Neo4j 5 跟踪跨文档问答的检索路径。工作台同时展示回答、关系方向和原文位置。

![两份文档通过青石码头关联，回答指向芦湾港区](docs/assets/harbor.png)

## 第一次使用

准备 Linux x86-64、Python 3.10+、Bash、本机 Docker Compose v2 和 Ollama Linux 发行包。已缓存两套模型时执行以下命令。需要获取权重时，用 `./start --download-models` 替换第二行。

```bash
./start doctor
./start
```

打开 [本机工作台](http://127.0.0.1:8765)，在 harbor 中点击并发送「星澜号停靠的码头位于哪个港区？」。从两份资料应能找到青石码头和芦湾港区。结束时按 Ctrl+C，再运行 `./start stop`。工作台仅供可信本机单用户使用。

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

[文档构建指南](docs/documents.md)介绍如何从自己的文件建库。支持 UTF-8 Markdown、文字或扫描 PDF、图片和 .docx 正文及表格。模型抽取有向关系并保留来源，建库与提问分开运行。下面的命令用于已启动的 documents 实例。

```bash
export AGRAG_INSTANCE=documents
deploy/stack import museum examples/museum/*
deploy/stack inspect museum
deploy/stack ask museum '绯潮螺标本参加的展览由哪家机构主办？该机构的馆长是谁？'
```

## 从空库验证完整问答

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
