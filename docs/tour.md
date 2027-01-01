# From files to an answer · 从文档到回答

[Home / 首页](../README.md) · [Setup](quickstart.en.md) · [安装](quickstart.md)

## Architecture · 系统架构

```mermaid
flowchart TD
  A["Markdown · PDF · DOCX · Images / 图片"] --> B["Parse + optional OCR / 解析与可选 OCR"]
  B --> C["Extract relations and embed / 关系抽取与向量化"]
  C --> D[("Neo4j · Graph / 图谱")]
  C --> E["Source passages + index / 片段与索引"]
  Q["Question / 提问"] --> P["OpenSPG/KAG · Retrieval planner / 检索规划"]
  P --> G["Graph retrieval / 图检索"]
  D --> G
  G --> H["Check directed paths / 核验有向路径"]
  P --> R["Document retrieval / 文档检索"]
  E --> R
  H --> F["Combine evidence / 合并证据"]
  R --> F
  F --> O["Answer + passages / 回答与来源"]
```

The planner can choose different branches per query. Ollama handles extraction, embeddings and generation through a managed container or an existing local service. [Integration details](integration.md).

检索分支按问题选择。抽取、向量化和生成由托管的 Ollama 容器或已有本机服务提供。上图展示逻辑流程，各步骤可能在同一服务内运行。

## 1. Build · 建库

Create two UTF-8 Markdown files with these sentences. Select **新建知识库** (New collection), enter a fresh ID such as `saildemo` and upload both files. Wait for indexing to finish.

分别保存以下两份 Markdown 文件，在「新建知识库」中填写未用过的标识，一次上传两个文件，等待索引完成。

| File / 文件 | Text / 正文 |
|---|---|
| registration.md | 银帆队参加松林杯帆船赛。 |
| organizer.md | 湖滨体育中心主办松林杯帆船赛。 |

![Three nodes after indexing / 建库完成后的三个节点](assets/graph.png)

## 2. Read the arrows · 读懂关系方向

Both arrows point to the event. The team participates in the race. The center organizes it. To reach the organizer, follow the second relationship in reverse while preserving its original meaning.

两条箭头都指向赛事。先从银帆队找到比赛，再逆着「主办」关系找到主办单位。图中保存的事实仍是「湖滨体育中心主办松林杯帆船赛」。

## 3. Ask · 核对来源

Send **银帆队参加的比赛由哪个机构主办？** (Who organizes the race entered by the Silver Sail team?) Look for **湖滨体育中心** and both filenames. Model wording and graph layout may vary.

核对回答中的「湖滨体育中心」。报名登记证明参赛关系，赛事公告证明主办关系。若只检索到前一份，主办方就缺少直接依据。截图来自隔离测试，库名由测试生成。

![Answer, both filenames and the directed relationships / 回答、两份来源与有向关系](assets/answer.png)

[Web controls / 工作台操作](web.md) · [Browser test / 浏览器测试](../tests/web_e2e.cjs)
