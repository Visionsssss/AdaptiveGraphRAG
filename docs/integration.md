# OpenSPG 接入与隔离

如需从零运行独立演示，请先看[隔离部署指南](isolated.md)。下文说明手动接入方式。

## 版本边界

验证环境为 Python 3.10.16、openspg-kag 0.8.0.20250703.2020 和 [Compose 补丁](../compose.patch.yaml)中按 SHA-256 固定的 OpenSPG server 镜像。镜像由上游提供，本仓库不分发镜像。测试只需要 server 镜像。完整问答还需要独立的 OpenSPG 服务栈、Neo4j 5、聊天模型与向量模型。

[compose.test.yaml](../compose.test.yaml) 仅定义断网测试容器。compose.patch.yaml 是 server 服务的覆盖配置，不能单独启动完整服务。它替换镜像和十个只读文件挂载。其他镜像的 Python 路径或 KAG 接口可能不同。

## 在新建的演示环境中试用

1. 为演示准备独立的上游 Compose 工程，使用独立数据库、存储卷、端口和凭据。检查固定容器名及外部卷，不能只依赖项目名称隔离。不要直接覆盖已有部署。
2. 将本仓库的 integrations 目录及 compose.patch.yaml 复制到演示工程的基础 compose.yaml 旁。Compose 相对路径按第一份配置所在目录解析。确认服务名为 server，基础镜像与补丁版本兼容，挂载目标没有冲突。
3. 在演示工程内用下列命令校验合并配置。命令只检查配置，不启动服务。确认无误后，按上游部署流程使用相同的两份配置启动演示环境。

   ```sh
   docker compose -p agrag-demo -f compose.yaml -f compose.patch.yaml config -q
   ```

4. 在 OpenSPG 创建两个独立知识库，配置模型，分别导入 examples 中的 Markdown，选择混合索引构建。检查业务实体与关系是否成功抽取。应用编排选择 KAG Model 问答并绑定对应知识库。
5. 使用 benchmarks/cases.json 中的问题，先检查第 7 题的四条边及方向，再检查第 9 题未知设备的拒答和第 11 题的制度引用。查看原生分支实际返回的子图，避免把规划候选或重复展示当作独立命中。

## 调优与回退

[.env.example](../.env.example) 仅列出检索参数默认值，不含连接配置。优先从默认值开始。

| 参数 | 默认值 | 含义 |
|---|---:|---|
| KAG_ADAPTIVE_RETRIEVAL | 1 | 设为 0 关闭按需调度，仍保留其他补丁 |
| KAG_INDEPENDENT_FR | 1 | 开放抽取独立规划，两个图分支仍共用数据库 |
| KAG_FR_SEMANTIC | 1 | 开放抽取对多候选使用向量辅助排序 |
| KAG_GRAPH_MAX_HOPS | 4 | 最大遍历深度，范围 1–8 |
| KAG_GRAPH_FANOUT | 32 | 每节点邻居上限，范围 4–100 |
| KAG_GRAPH_BEAM | 48 | 每层保留路径上限，范围 4–128 |
| KAG_GRAPH_CANDIDATES | 24 | 交给模型的候选上限，范围 4–80 |
| KAG_METADATA_TTL | 30 | 索引描述缓存秒数，设为 0 禁用 |

Neo4j 原生查找使用业务标签上的 id、name 单属性 RANGE 索引及覆盖这些标签和两个字段的 cjk 全文索引。缺少就绪索引时可能走较慢的回退查询。native_lookup.install 会写入数据库结构，问答与单元测试不会自动执行该维护操作。高连接度截断、同名实体和缺边均可能影响结果。文档非空但相关性低时不会自动触发补检。

完整回退时在演示工程中移除覆盖配置，按原基础配置重建演示 server。不要删除卷。该操作不会删除另行创建的数据库索引。
