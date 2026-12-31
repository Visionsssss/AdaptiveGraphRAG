# 从文件自动构建知识库

> RC2 桌面版请按[首次安装](quickstart.md)操作，使用 `./start` 或 `./start --ocr`。本文的 deploy/stack 命令仅用于旧版独立实例。桌面版的设置和原始文件包保存在工作台专属卷中。

本流程使用独立的 OpenSPG 项目与 Neo4j 库，导入一次后可以多次问答。解析、向量化、抽取与检索在 Docker 内运行。宿主机只打包命令中列出的文件，不会把输入目录挂载到容器。

## 第一次使用

先按[隔离部署指南](isolated.md)准备 Docker、Ollama 发行包、模型缓存及四个固定镜像。在项目根目录运行以下命令。若之前已经初始化过 documents 实例，跳过 init。每次打开终端后都要设置实例名。

```bash
export AGRAG_INSTANCE=documents
deploy/stack init
deploy/stack check
# 本地缺少镜像时才运行 deploy/stack pull
deploy/stack up
deploy/stack audit
deploy/stack test
deploy/stack import museum examples/museum/catalog.md examples/museum/notice.pdf examples/museum/directory.docx
deploy/stack inspect museum
deploy/stack ask museum '绯潮螺标本参加的展览由哪家机构主办？该机构的馆长是谁？'
deploy/stack stop
```

不设置 AGRAG_INSTANCE 时沿用原演示实例。每个命名实例在 .runtime 下单独保存配置，拥有独立的随机 Compose 项目名、网络、凭据及卷。不同实例不要共用配置目录。stop 保留数据，destroy 会清空选中实例的所有库。

## 导入自己的资料

在实例启动后，使用新的库标识，例如 `deploy/stack import study01 '/path/项目说明.md' '/path/会议记录.docx'`。标识以小写英文字母开头，只能包含小写英文字母和数字，最长 20 个字符。路径相对于启动命令时的工作目录。同一批文件不能重名。

| 输入 | 保留的内容 | 限制 |
|---|---|---|
| Markdown | UTF-8 正文、标题、列表、表格、代码块及链接文字 | 不下载链接或图片，不渲染 HTML |
| PDF | 逐页读取文本层，无文字页自动调用[本地 OCR](ocr.md) | 扫描件需先安装 OCR 依赖。加密、空白及识别失败的页面会报错 |
| 图片 | PNG、JPEG、WebP、BMP、TIFF 本地文字识别 | 不分析图片中的非文字内容 |
| Word | .docx 正文段落与顶层表格，按出现顺序读取 | 首行当作表头。未解析旧版 .doc、图片、文本框、批注与页眉页脚 |

单批最多 32 个文件，单文件不超过 16 MiB，总计不超过 48 MiB，Word 解压后上限 64 MiB。每个片段最长 650 个字符，优先在换行、句末或空格切分，单批上限 256 个片段。长文档按片段逐个调用模型，CPU 处理时间随片段数增长。

## 系统做了什么

1. 将文件名与内容打包送入本实例的 MinIO，读回时核对 SHA-256。文件内容不进入 Git。请只处理有权使用的可信文档。MinIO 会保留提交的包，包括后续被解析或库名检查拒绝的输入。
2. 通过镜像内 markdown-it-py、pypdf 和 python-docx 解析。模型仅看到当前片段，不接收评测答案。Qwen 按 JSON 结构抽取候选三元组。两端实体名和关系词都必须在片段内出现，关系标识受字符限制，程序不会执行模型生成的查询。
3. 对同名节点和相同有向边去重，保留各边对应的全部片段编号。向量化片段正文、标题和实体，事务写入 Neo4j，等待索引就绪。没有有效关系的片段仍可用于文档检索。原文词匹配无法保证关系语义、否定和方向都正确。同名异义、跨片段指代和改写后的关系仍可能导致误合并或漏抽取。
4. 用 inspect 查看有向边与出处。ask 走 KAG 原生检索与回答链路。edges 为已核验边，native 为各原生分支的核验结果，sources 按生成阶段的片段顺序列出标题。返回片段不等于回答逐条引用，需结合 answer 中的引用标记复核。

同一标识重复导入相同文件名与内容将复用已有图谱。更换文件、改名或更新内容后请用新标识，系统不会覆盖旧库。单个库只接受整批快照，未实现增量更新。若导入中途失败，可使用相同输入重试。

## 回归验证

[跨文件验证报告](museum-verification.md)列出了新资料、抽取方向和测试范围。

- 在仓库根目录执行 `python3 benchmarks/museum.py`，仅复核[已记录结果](../benchmarks/museum-results.json)。
- 实例启动后执行 `python3 benchmarks/museum.py --live museum02`，选择尚未使用的标识可从空库重建。它会真实调用模型，并验证三个文件的关系出处、同一原生分支的完整路径及五个问题的回答。模型生成有随机性，关键字判分不能替代逐句审查。
- `deploy/stack test` 在运行中的隔离容器执行原有 5 项检查和 9 项文档测试及 7 项 OCR 相关测试（未安装 OCR 时跳过 6 项），无需调用模型。
