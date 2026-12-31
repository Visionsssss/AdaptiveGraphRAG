# 从空库运行隔离演示

> RC2 桌面版请按[首次安装](quickstart.md)操作，使用 `./start` 或 `./start --ocr`。本文的 deploy/stack 命令仅用于旧版独立实例。桌面版的设置和原始文件包保存在工作台专属卷中。

这条路径面向 Linux x86-64 上的单机验证。它在 Docker 内启动 OpenSPG、MySQL、Neo4j、MinIO 和独立的 Ollama CPU 进程。无需已有知识库、历史应用 ID、宿主机模型服务或 API 密钥。默认使用命令行，容器不向宿主机发布端口。可选的[知识工作台](web.md)由宿主机进程单独监听回环地址。

下文的 run 和 verify 使用固定资产台账。导入其他文件并调用模型抽取关系，请看[通用文档构建](documents.md)。

## 准备

- 本机 Docker Engine、Compose v2、Bash 和 Python 3.10+。本次验证使用 Compose 2.40.3。Docker 上下文应指向当前机器，以便正确挂载文件。
- 本地 Ollama Linux 发行目录，内含 bin/ollama 和 lib/ollama。测试版本 0.40.25。使用标准 Ollama 模型目录，预先备好 qwen3.5:9b-q4_K_M 和 qwen3-embedding:0.6b。镜像与模型均由使用者按各自许可获取。
- 模型容器限 3 核和 9 GiB，其他四个容器共限 5 核和 7.5 GiB。建议在可用内存充足时运行。CPU 生成可能每题需要几分钟。只读挂载会让容器能读取该模型目录，建议使用专门的模型缓存，勿将主目录设为模型目录。
- 四个镜像均按摘要固定，见 [compose.isolated.yaml](../compose.isolated.yaml) 与 [compose.patch.yaml](../compose.patch.yaml)。已缓存镜像可离线运行。首次拉取镜像需要访问对应仓库。

## 首次启动

在仓库根目录执行。默认根据 PATH 中的 ollama 解析发行目录，模型目录为 ~/.ollama/models。若路径不同，可在 init 前设置 AGRAG_DIST 和 AGRAG_MODELS，两个值均为绝对目录。

```bash
deploy/stack init
deploy/stack check
# 仅当本机没有所需的固定镜像时执行下一行
deploy/stack pull
deploy/stack up
deploy/stack audit
deploy/stack test
deploy/stack verify
```

init 生成随机项目名和三组独立凭据，写到 Git 忽略的 .runtime/。仅初始化一次。不要复制该目录到另一份仓库，也不要共享展开的 Compose 配置或原始服务日志。up 只使用本地镜像，等待服务就绪。audit 校验运行中的五个容器、内网、端口、设备、卷和资源限制。verify 和 run 在执行前也会做这项检查。

test 运行台账和文档导入检查。参见[本次空库验证记录](verification.md)。

## 验证内容

1. 将[资产台账](../examples/operations.md)写入 MinIO 后读回，逐字节核对。通过 OpenSPG ProjectClient 在 MySQL 中登记 AgragDemo 项目，由 OpenSPG 创建 Neo4j 项目库和默认 Schema。
2. 演示导入器按段落切分台账，按文中的四类句式解析关系，生成 9 个片段、10 个实体和 8 条有向边。它调用独立向量模型生成 1024 维向量，写入 Neo4j 并等待向量、全文和属性索引就绪。该过程仅支持随附台账，不检验任意文本的自动关系抽取。
3. 调用镜像内 KAG 的 do_qa_pipeline、kag_thinker_pipeline 和 kag_hybrid_index。保留检索、逐跳核验、文档引用和模型生成，只在本地收集报告事件，不写回 Web 问答历史。测试用例文件在建库完成后才加载。
4. 依次执行第 7、12、9 题。第 7 题要求完整匹配四条有向关系，且同一原生分支核验四条边。第 12 题应回答“铭牌全称”。第 9 题应拒答。三题都要求生成阶段拿到文档。每题输出一行 JSON，最后出现 OK 3 且命令退出码为 0 才算通过。核心词判分不能替代人工核查。

## 自定义问题和生命周期

```bash
deploy/stack run '流光采集器安装在哪个机柜？'
deploy/stack status
deploy/stack stop
# 保留原来的演示数据，再次启动
deploy/stack up
```

run 和 verify 都会重新上传同一份台账并按 ID 合并，避免重复建点。自定义问题只输出结果，不适用固定题库的答案检查。此演示仅用于虚构数据。修改台账后应使用全新卷，以免保留已删除的关系。

**清空演示数据**时才运行 `deploy/stack destroy`。它会删除本项目的容器、内网和卷，保留 .runtime/ 配置与宿主机模型。之后可直接 up 从空库重建。要保留演示库时只使用 stop。

## 故障定位

- 初始化报告缺少模型时，检查模型目录中 manifests 与 blobs 是否完整，以及标签的大小写。准备好文件后重新运行 init。
- up 超时先查看 status。若资源不足，停止该演示再调整本项目的限制。不要停止其他项目来腾出资源。
- 若模型或镜像不同，先检查版本和 SDK 路径。模型输出有随机性，核对 JSON 中的 route、edges、native、documents 和 answer。路由记录来自规划阶段，最终关系以核验后的 edges 为准。
- 接入另一个 OpenSPG 部署时另见[集成说明](integration.md)。本演示不接入已有库。
