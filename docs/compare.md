# Choosing a starting point · 如何选择项目

This guide summarizes documentation reviewed on 2026-12-31. There was no shared benchmark across projects. Follow the links for version-specific details.

以下依据 2026-12-31 整理的项目资料，按使用场景列出部分能力。各项目没有使用统一硬件、模型和题库做横向测试。

| Project / 项目 | When to explore it / 适用场景 |
|---|---|
| [AdaptiveGraphRAG](tour.md) | Check directed paths, retrieval branches and passages in local KAG answers. 在本机核对 KAG 检索分支、关系方向和文档片段。 |
| [Microsoft GraphRAG](https://microsoft.github.io/graphrag/query/overview/) | Explore community reports and local or global queries. 研究语料主题、社区报告与局部或全局查询。 |
| [LightRAG](https://github.com/HKUDS/LightRAG) | Explore hybrid retrieval, references and a Web UI. 体验混合检索、引用和可视化服务。 |
| [OpenSPG/KAG](https://github.com/OpenSPG/KAG) | Use the upstream framework for domain modeling and hybrid reasoning. 直接使用上游的专业知识建模和混合推理框架。 |
| [Neo4j GraphRAG for Python](https://neo4j.com/docs/neo4j-graphrag-python/current/user_guide_rag.html) | Compose retrievers in a Python application. 在已有 Python 应用中组合向量、混合或 Cypher 检索。 |
| [RAGFlow](https://github.com/infiniflow/ragflow) | Investigate parsing, knowledge extraction and cited answers. 评估文档解析、知识抽取和带引用问答。 |

AdaptiveGraphRAG depends on a pinned KAG build, several local services and two model tags. The Chinese console targets one trusted user. [Recorded experiments](../benchmarks/README.md) compare historical settings within this project.

AdaptiveGraphRAG 依赖固定 KAG 构建、多项本机服务和两个模型标签。中文工作台仅面向可信本机单用户。[历史实验](../benchmarks/report.zh-CN.md)只比较项目内部方案。
